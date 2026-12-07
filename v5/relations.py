"""Additional evidence dimensions. All resolution runs inside the caller's scope."""
from collections import defaultdict, deque
import re
import ast
import json
from pathlib import PurePosixPath

SQL = re.compile(r'(?i)\b(from|join|update|insert\s+into|delete\s+from|merge\s+into)\s+([a-z_]\w*(?:\.[a-z_]\w*)?)\b')


def dimensions(path, text):
    p = PurePosixPath(path)
    facts = []

    def add(kind, label, line, **extra):
        if isinstance(label, str) and re.fullmatch(r'[\w@./:$-]{1,160}',label):
            facts.append(dict(kind=kind,label=label,line=line,status='CANDIDATE',**extra))

    def sql(s, offset, owner=None):
        clean = re.sub(r"(?s)/\*.*?\*/|--[^\n]*|'(?:''|[^'])*'",lambda m:re.sub('[^\n]',' ',m[0]),s)
        # Only direct single-source INSERT SELECT projections preserve column order.
        ident=r'[A-Za-z_]\w*'
        table=ident+r'(?:\.'+ident+r')?'
        for statement in re.finditer(r'[^;]+',clean):
            m=re.fullmatch(rf'\s*insert\s+into\s+({table})\s*\(([^()]*)\)\s*select\s+([^()]+?)\s+from\s+({table})\s*',statement[0],re.I)
            if not m:continue
            left,right=([v.strip() for v in part.split(',')] for part in (m[2],m[3]))
            if len(left)!=len(right) or len(left)>100 or not all(re.fullmatch(ident,v) for v in left+right):continue
            if len(set(x.casefold() for x in left))!=len(left):continue
            line=offset+clean.count('\n',0,statement.start()+m.start(1))
            for dest,src in zip(left,right):
                add('COLUMN_FLOW',m[4]+'.'+src,line,owner=owner,sourceTable=m[4],targetTable=m[1],targetColumn=dest)
        for m in SQL.finditer(clean):
            verb = 'READS' if m[1].lower() in ('from','join') else 'WRITES'
            add(verb,m[2],offset+clean.count('\n',0,m.start()),owner=owner)

    if p.name == 'package.json':
        obj=json.loads(text)
        for group in ['dependencies','devDependencies']:
            for name in obj.get(group,{}):
                add('PACKAGE',name,1,dimension=group)
    if p.name == 'requirements.txt':
        for i,line in enumerate(text.splitlines(),1):
            match=re.match(r'^([\w.-]+)\s*(?:[<>=!~;\[]|$)',line)
            if match:add('PACKAGE',match[1],i)
    if p.suffix=='.sql':
        sql(text,1)
    if p.suffix=='.py':
        from .analyzers import scoped_walk
        tree=ast.parse(text)
        for fn in ast.walk(tree):
            if isinstance(fn,(ast.Import,ast.ImportFrom)):
                for alias in fn.names:
                    add('IMPORT',getattr(fn,'module',None) or alias.name,fn.lineno)
            if not isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
            types={a.arg:a.annotation.id for a in fn.args.args if isinstance(a.annotation,ast.Name)}
            if fn.name.startswith('test_'):add('TEST',fn.name,fn.lineno,owner=fn.name)
            for dec in fn.decorator_list:
                d=dec.func if isinstance(dec,ast.Call) else dec
                name=getattr(d,'id',getattr(d,'attr',''))
                if name in {'login_required','permission_required','requires_auth'}:
                    add('ACCESS_CHECK',name,dec.lineno,owner=fn.name)
            for call in scoped_walk(fn):
                if not isinstance(call,ast.Call):continue
                method=call.func
                if isinstance(method,ast.Name):
                    add('CALL_SITE',method.id,call.lineno,owner=fn.name)
                elif isinstance(method,ast.Attribute):
                    if method.attr in ('execute','executemany') and call.args and isinstance(call.args[0],ast.Constant) and isinstance(call.args[0].value,str):
                        sql(call.args[0].value,call.lineno,fn.name)
                    if isinstance(method.value,ast.Name) and method.value.id in types:
                        add('CALL_SITE',types[method.value.id]+'.'+method.attr,call.lineno,owner=fn.name)
    return facts[:2000]


def relationships(view):
    nodes={n['id']:n for n in view['nodes']}
    symbols=defaultdict(list)
    tables=defaultdict(list)
    repos={r['id']:r['name'] for r in view['repositories']}
    for n in nodes.values():
        if n['kind']=='SYMBOL':symbols[n['repoId'],n['label']].append(n)
        if n['kind']=='DATA_RESOURCE':tables[n['label'].casefold()].append(n)
    links=[]
    unresolved=[]
    for n in nodes.values():
        kind=n['kind']
        if kind=='COLUMN_FLOW':
            inputs=tables[n['sourceTable'].casefold()]
            outputs=tables[n['targetTable'].casefold()]
            if len(inputs)!=1 or len(outputs)!=1:
                unresolved.append(dict(id=n['id'],reason='AMBIGUOUS' if max(len(inputs),len(outputs))>1 else 'UNRESOLVED'))
                continue
            a,b=inputs[0],outputs[0]
            links.append(dict(source=b['id'],target=a['id'],type='COLUMN_DEPENDENCY',status='CANDIDATE',
                              evidenceId=n['id'],caller=repos[b['repoId']],destination=repos[a['repoId']],
                              label=n['label']+' → '+n['targetTable']+'.'+n['targetColumn']))
            continue
        if kind=='CALL_SITE':
            candidates=symbols[n['repoId'],n['label']]
        elif kind in ('READS','WRITES'):
            candidates=tables[n['label'].casefold()]
        else:continue
        if len(candidates)!=1:
            unresolved.append(dict(id=n['id'],reason='AMBIGUOUS' if candidates else 'UNRESOLVED'))
            continue
        target=candidates[0]
        links.append(dict(source=n['id'],target=target['id'],type=kind,status='CANDIDATE',
                          caller=repos[n['repoId']],destination=repos[target['repoId']],label=n['label']))
    return links,unresolved


def impact(view,links,repo_id,direction):
    if direction not in ('upstream','downstream'):raise ValueError
    owners={n['id']:n['repoId'] for n in view['nodes']}
    if repo_id not in set(owners.values()):raise ValueError
    adjacency=defaultdict(list)
    for e in [*view['edges'],*links]:
        a,b=owners[e['source']],owners[e['target']]
        if a==b:continue
        if direction=='upstream':a,b=b,a
        adjacency[a].append((b,e))
    seen={repo_id}
    queue=deque([(repo_id,0)])
    result=[]
    while queue:
        repo,depth=queue.popleft()
        for target,edge in adjacency[repo]:
            if target in seen:continue
            if depth>=8 or len(seen)>=100:return result,True
            seen.add(target)
            result.append(dict(repo=target,via=repo,depth=depth+1,kind=edge['type'],
                               source=edge['source'],target=edge['target']))
            queue.append((target,depth+1))
    return result,False
