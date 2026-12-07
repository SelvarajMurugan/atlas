from pathlib import PurePosixPath
from typing import Protocol
import ast,json,re,sys
from .providers import LANG, classify, ROOT
VERSION='atlas-semantic-5'
VERBS={'GET','POST','PUT','PATCH','DELETE','HEAD','OPTIONS'}
TOPIC = re.compile(r'[\w.-]{1,160}')
def route(p):
    # Avoid URLs, query values and dynamic expressions in persisted facts.
    return p if isinstance(p,str) and re.fullmatch(r'/[A-Za-z0-9_/.{}:-]{0,240}',p) else None
def fact(kind,label,line,**kwargs):return {'kind':kind,'label':str(label)[:240],'line':max(1,int(line)),**kwargs}
class Analyzer(Protocol):
    def __call__(self,text:str,suffix:str)->list[dict]:...
def detect(files):
    languages=set();frameworks=set();manifests=[]
    needles={'spring-boot':'Spring Boot','react':'React','angular':'Angular','vue':'Vue','fastapi':'FastAPI','flask':'Flask','django':'Django','express':'Express','nestjs':'NestJS','aspnet':'ASP.NET','kubernetes':'Kubernetes','terraform':'Terraform'}
    for p,raw in files.items():
        path=PurePosixPath(p)
        if path.suffix.lower() in LANG:languages.add(LANG[path.suffix.lower()])
        if classify(p)=='MANIFEST':
            manifests.append(p);text=raw.decode('utf-8-sig','replace').lower()
            for needle,name in needles.items():
                if re.search(r'(?<![\w])'+re.escape(needle)+r'(?![\w])',text):frameworks.add(name)
            if path.name=='Chart.yaml':frameworks.add('Helm')
            if path.name=='Dockerfile':frameworks.add('Docker')
    return {'languages':sorted(languages),'frameworks':sorted(frameworks),'manifests':sorted(manifests)}
def literal(node):return node.value if isinstance(node,ast.Constant) and isinstance(node.value,str) else None
def scoped_walk(root):
    stack=list(ast.iter_child_nodes(root))
    while stack:
        n=stack.pop()
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.Lambda,ast.ClassDef)):continue
        yield n
        stack.extend(ast.iter_child_nodes(n))
def py_analyze(text,suffix):
    from urllib.parse import urlsplit
    tree=ast.parse(text);out=[]
    for n in ast.walk(tree):
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
            out.append(fact('SYMBOL',n.name,n.lineno))
            for d in n.decorator_list:
                if isinstance(d,ast.Call) and isinstance(d.func,ast.Attribute) and d.func.attr.upper() in VERBS and d.args:
                    p=route(literal(d.args[0]));
                    if p:out.append(fact('ENDPOINT',d.func.attr.upper()+' '+p,d.lineno,verb=d.func.attr.upper(),path=p,owner=n.name,status='CANDIDATE'))
                    else:out.append(fact('UNRESOLVED','Dynamic route',d.lineno,status='UNRESOLVED'))
            # Only supported requests/httpx receiver, avoid claiming arbitrary methods are HTTP.
            for c in scoped_walk(n):
                if isinstance(c,ast.Call) and isinstance(c.func,ast.Attribute) and isinstance(c.func.value,ast.Name) and c.func.value.id in {'requests','httpx'} and c.func.attr.upper() in VERBS and c.args:
                    p = literal(c.args[0])
                    try:
                        p = route(urlsplit(p).path) if p else None
                    except ValueError:
                        p = None
                    if p:out.append(fact('HTTP_CALL',c.func.attr.upper()+' '+p,c.lineno,verb=c.func.attr.upper(),path=p,owner=n.name,status='CANDIDATE'))
                    else:out.append(fact('UNRESOLVED','Dynamic HTTP target',c.lineno,owner=n.name,status='UNRESOLVED'))
    return out
def sql_resources(text, suffix):
    # Only simple unquoted DDL. Skip comments, strings and quoted identifiers.
    masked = re.sub(r"(?s)/\*.*?\*/|--[^\n]*|'(?:''|[^'])*'|\"[^\"]*\"",
                    lambda m: re.sub(r'[^\n]', ' ', m[0]), text)
    return [fact('DATA_RESOURCE', m[1], masked.count('\n',0,m.start())+1, status='CANDIDATE')
            for m in re.finditer(r'(?i)\bcreate\s+table\s+(?:if\s+not\s+exists\s+)?([a-z_]\w*(?:\.[a-z_]\w*)?)\s*\(', masked)]

def v4_analyze(text,suffix):
    sys.path.insert(0,str(ROOT/'workers'))
    from atlas_resolver import parse_source
    x=parse_source(text,suffix);out=[];ln=lambda off:text.count('\n',0,off)+1
    for declaration in x.get('typedMethods',[]):
        out.append(fact('SYMBOL',declaration['label'],ln(declaration['start'])))
    for m in x.get('methods',[]):
        name=(x.get('class') or '')+'.'+m['name'];name=name.lstrip('.');out.append(fact('SYMBOL',name,ln(m['start'])))
        p=route(m.get('route'));verb=m.get('verb')
        if p and verb in VERBS:out.append(fact('HTTP_CALL' if x.get('client') else 'ENDPOINT',verb+' '+p,ln(m['start']),verb=verb,path=p,owner=name,status='CANDIDATE'))
        if m.get('listener') and TOPIC.fullmatch(str(m['listener'])):
            out.append(fact('EVENT_CONSUMER',m['listener'],ln(m['start']),owner=name,topic=m['listener'],status='CANDIDATE'))
        for c in m.get('calls',[]):
            p=route(c.get('argument'));verb=c.get('name','').upper()
            if p and verb in VERBS and c.get('receiver')=='api':out.append(fact('HTTP_CALL',verb+' '+p,ln(c['offset']),verb=verb,path=p,owner=name,status='CANDIDATE'))
            topic = c.get('argument')
            if (suffix == '.java' and c.get('name') == 'send'
                    and x.get('fields', {}).get(c.get('receiver')) == 'KafkaTemplate'
                    and isinstance(topic, str) and TOPIC.fullmatch(topic)):
                out.append(fact('EVENT_PUBLISH',topic,ln(c['offset']),owner=name,topic=topic,status='CANDIDATE'))
            receiver=c.get('receiver')
            target=c.get('receiverType') or x.get('fields',{}).get(receiver)
            if not receiver and suffix in {'.tsx','.ts','.jsx','.js'} and c.get('name'):
                out.append(fact('CALL_SITE','UI.'+c['name'],ln(c['offset']),owner=name,status='CANDIDATE'))
            if isinstance(target,str) and re.fullmatch(r'[A-Za-z_$][\w$]*',target) and c.get('name'):
                out.append(fact('CALL_SITE',target+'.'+c['name'],ln(c['offset']),owner=name,status='CANDIDATE'))
    if x.get('table') and re.fullmatch(r'[\w.]{1,160}',x['table']):out.append(fact('DATA_RESOURCE',x['table'],ln(x.get('tableOffset',0))))
    if suffix in {'.tsx','.jsx','.ts','.js'}:
        from v4_engine import parse
        for r in parse(text,suffix).get('routes',[]):
            p=route(r.get('path'))
            if p:out.append(fact('UI_ROUTE',p,ln(r.get('offset',0)),path=p,status='CANDIDATE'))
    return out
def openapi(text,suffix):
    obj=json.loads(text);out=[]
    if not str(obj.get('openapi','')).startswith('3.'):raise ValueError('unsupported OpenAPI version')
    for p,ops in obj.get('paths',{}).items():
        if not route(p) or not isinstance(ops,dict):continue
        for v,o in ops.items():
            if v.upper() in VERBS and isinstance(o,dict):
                params=ops.get('parameters',[])+o.get('parameters',[])
                headers=sorted({x['name'] for x in params if isinstance(x,dict) and x.get('in')=='header'
                                and re.fullmatch(r'[A-Za-z][A-Za-z0-9-]{0,80}',str(x.get('name',''))) and x.get('name')})[:20]
                schemes=obj.get('components',{}).get('securitySchemes',{})
                security=o.get('security',obj.get('security',[]))
                bearer=any(str(schemes.get(key,{}).get('scheme','')).lower()=='bearer' for rule in security for key in rule)
                codes=[str(k) for k in o.get('responses',{}) if re.fullmatch(r'[1-5]\d\d|default',str(k))]
                contract=dict(headers=headers,bearer=bearer,responses=codes[:20],
                              jsonBody='application/json' in o.get('requestBody',{}).get('content',{}))
                out.append(fact('ENDPOINT',v.upper()+' '+p,1,verb=v.upper(),path=p,status='DECLARED',precision='FILE_ONLY',contract=contract))
    return out
class Registry:
    def __init__(self):self.adapters={'.sql':sql_resources,'.py':py_analyze,**{s:v4_analyze for s in ('.java','.js','.jsx','.ts','.tsx')}}
    def register(self,suffix,analyzer):self.adapters[suffix]=analyzer
    def parse(self,path,raw):
        p=PurePosixPath(path);suffix=p.suffix.lower();fn=openapi if p.name=='openapi.json' else self.adapters.get(suffix)
        from .relations import dimensions
        if not fn and p.name in ('requirements.txt','package.json'):
            try:return {'status':'MANIFEST','facts':dimensions(path,raw.decode('utf-8-sig'))}
            except Exception:return {'status':'FAILED','facts':[]}
        if not fn:return {'status':'MANIFEST' if classify(path)=='MANIFEST' and p.name not in {'openapi.yaml','openapi.yml'} else 'UNSUPPORTED','facts':[]}
        try:
            text=raw.decode('utf-8-sig')
            facts=fn(text,suffix)
            if suffix=='.py' and fn is py_analyze:
                for cls in ast.walk(ast.parse(text)):
                    if isinstance(cls,ast.ClassDef):
                        for method in cls.body:
                            if isinstance(method,(ast.FunctionDef,ast.AsyncFunctionDef)):
                                facts.append(fact('SYMBOL',cls.name+'.'+method.name,method.lineno))
            return {'status':'PARSED','facts':facts+dimensions(path,text)}
        except Exception:return {'status':'FAILED','facts':[]}
