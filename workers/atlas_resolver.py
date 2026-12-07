#!/usr/bin/env python3
"""Local-only synthetic engineering atlas. Bounded pattern scanner, no repo code execution."""
import argparse, hashlib, json, os, subprocess, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
VERSION='enterprise-ast-3.0.0'
WORKERS=ROOT/'workers'
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def load(p): return json.loads(p.read_text())
def line(s,i): return s.count('\n',0,i)+1

def parse_source(s, ext):
    if ext == '.java':
        cmd=['java','-cp',str(WORKERS/'java/classes'),'JavaAst']
    else:
        cmd=['node',str(WORKERS/'typescript/analyze.cjs'),ext]
    # The analyzers parse source on stdin, never execute checked-out code.
    # Inherit only the narrow runtime environment, not integration credentials.
    env={k:os.environ[k] for k in ('PATH','NODE_PATH','LANG','LC_ALL','JAVA_HOME','SYSTEMROOT') if k in os.environ}
    r=subprocess.run(cmd,input=s.encode('utf-8'),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20,env=env,check=False)
    if r.returncode: raise RuntimeError(f'{ext} analyzer failed ({r.returncode}); inspect source and analyzer setup locally')
    result=json.loads(r.stdout)
    # Javac and TypeScript offsets are UTF-16; translate to Python code points.
    if any(ord(c)>0xffff for c in s):
        offsets=[]
        for i,c in enumerate(s): offsets.extend([i]*(2 if ord(c)>0xffff else 1))
        offsets.append(len(s))
        def fix(obj):
            if isinstance(obj,list):
                for x in obj:fix(x)
            elif isinstance(obj,dict):
                for k,v in obj.items():
                    if k in {'start','end','bodyStart','bodyEnd','annotationStart','tableOffset','offset'} and isinstance(v,int) and 0<=v<len(offsets):obj[k]=offsets[v]
                    else:fix(v)
        fix(result)
    return result

def atomic_json(path, data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.tmp-')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as out:json.dump(data,out,ensure_ascii=False,separators=(',',':'))
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

class Scanner:
    def __init__(self,base=ROOT/'sample-repositories',scenario_file=ROOT/'demo/scenarios.json'):
        self.base=Path(base);self.config=load(scenario_file);self.cache={};self.previous=None
    def restore(self,cache_file,previous_file):
        if cache_file and Path(cache_file).is_file():
            cached=load(Path(cache_file))
            if cached.get('version')==VERSION:self.cache={tuple(row['key']):row['syntax'] for row in cached['records']}
        if previous_file and Path(previous_file).is_file():
            prev=load(Path(previous_file))
            if prev.get('scannerVersion')==VERSION:self.previous=prev
    def persist_cache(self,cache_file):
        if cache_file:atomic_json(cache_file,{'version':VERSION,'records':[{'key':list(k),'syntax':v} for k,v in self.cache.items()]})
    def scan(self):
        nodes={};edges={};sources={};warnings=[];files=[];repos=[];newcache={};reused=0;parsed=0
        methods={};endpoints={};tables={};listeners=[];clients=[];buttons=[];configs={}
        def evidence(f,a,b=None):
            return {'repo':f['repo'],'path':f['path'],'startLine':line(f['text'],a),'endLine':line(f['text'],b if b is not None else a),'sha256':f['hash'],'commit':f['commit']}
        def node(id,kind,label,f,a,b=None,**kw):
            if id not in nodes:nodes[id]={'id':id,'type':kind,'label':label,'repo':f['repo'],'service':f['service'],'evidence':evidence(f,a,b),**kw}
            return id
        def edge(src,dst,kind,f,a,guard=None,order=None,**kw):
            key=digest('|'.join((src,dst,kind,str(a),str(guard))))[:20]
            edges[key]={'id':key,'source':src,'target':dst,'type':kind,'guard':guard,'order':a if order is None else order,'resolution':'SOURCE_RESOLVED','evidence':evidence(f,a),**kw}
        for directory in sorted(self.base.iterdir()):
            if not directory.is_dir() or directory.is_symlink():continue
            cp=directory/'atlas-service.json'
            if not cp.is_file() or cp.is_symlink():warnings.append('No service configuration: '+directory.name);continue
            cfg=load(cp);repo=directory.name;service=cfg['serviceId'];configs[repo]=cfg
            commit=None
            if (directory/'.git').exists():
                try:
                    head=subprocess.check_output(['git','-C',str(directory),'rev-parse','HEAD'],stderr=subprocess.DEVNULL,text=True,timeout=3).strip()
                    dirty=subprocess.check_output(['git','-C',str(directory),'status','--porcelain'],stderr=subprocess.DEVNULL,text=True,timeout=3).strip()
                    commit=None if dirty else head
                except Exception:pass
            count=0
            for p in sorted(directory.rglob('*')):
                if not p.is_file() or p.is_symlink() or any(x in ('.git','node_modules','target','build') for x in p.relative_to(directory).parts):continue
                if p.suffix not in ('.java','.ts','.tsx','.js','.jsx'):continue
                if p.stat().st_size>500000:warnings.append('Skipped large file '+str(p.name));continue
                s=p.read_text(encoding='utf-8');path=p.relative_to(directory).as_posix();h=digest(s);key=(repo,path,h,VERSION)
                if key in self.cache:syntax=self.cache[key];reused+=1
                else:syntax=parse_source(s,p.suffix);parsed+=1
                newcache[key]=syntax;f={'repo':repo,'service':service,'path':path,'text':s,'hash':h,'commit':commit,'syntax':syntax,'config':cfg};files.append(f);sources[repo+'/'+path]={'text':s,'sha256':h,'commit':commit};count+=1
            repos.append({'name':repo,'service':service,'files':count,'commit':commit,'configHash':digest(cp.read_text())})
        self.cache=newcache
        # Pass 1: symbols and exact endpoint catalogue.
        for f in files:
            x=f['syntax'];repo=f['repo'];cls=x['class'];prefix=repo+':'+cls
            if x['table']:
                tableId='db:'+str(f['config']['database'])+':'+x['table'];tables[(repo,cls)]=node(tableId,'DB_TABLE',x['table'],f,x['tableOffset'],database=f['config']['database'])
            for m in x['methods']:
                mid=prefix+'.'+m['name'];m={**m,'id':mid};kind='HTTP_CLIENT' if x['client'] and m['route'] else 'CONTROLLER' if m['route'] else 'KAFKA_CONSUMER' if m['listener'] else 'FRONTEND_METHOD' if cls=='UI' else 'METHOD'
                if (repo,cls,m['name']) in methods:raise RuntimeError('Duplicate symbol in bounded resolver: '+repo+':'+cls+'.'+m['name'])
                node(mid,kind,cls+'.'+m['name'],f,m.get('annotationStart',m['start']),m['end'],route=m['route'],verb=m['verb'],topic=m['listener'])
                methods[(repo,cls,m['name'])]=(f,m)
                if m['route']:
                    if x['client']:clients.append((f,m,x['client']))
                    else:endpoints.setdefault((f['service'],m['verb'],m['route']),[]).append(mid)
                if m['listener']:listeners.append((f,m))
            for b in x['buttons']:
                bid=node(repo+':button:'+b['label'],'UI_ACTION',b['label'],f,b['start'],b['end']);buttons.append((f,b,bid))
        def route_to(service,verb,path):
            v=endpoints.get((service,verb,path),[]);return v[0] if len(v)==1 else None
        def resolve_or_warn(src,target,f,offset,kind='CALLS',guard=None):
            if target:edge(src,target,kind,f,offset,guard)
            else:warnings.append(f'Unresolved {kind}: {src} at {f["path"]}:{line(f["text"],offset)}')
        for f,b,bid in buttons:
            t=methods.get((f['repo'],'UI',b['handler']));resolve_or_warn(bid,t[1]['id'] if t else None,f,b['start'],'BINDS')
        for f,m,target_service in clients:
            resolve_or_warn(m['id'],route_to(target_service,m['verb'],m['route']),f,m['annotationStart'],'HTTP_CALL')
        # Pass 2: calls and guarded branch boundaries.
        for (repo,cls,name),(f,m) in methods.items():
            s=f['text'];x=f['syntax'];mid=m['id'];guards=[{**g,'line':line(s,g['start'])} for g in m.get('guards',[])]
            if guards:nodes[mid]['guards']=guards
            def guard_at(a):return next((g['condition'] for g in guards if g['start']<=a<=g['end']),None)
            if x['repositoryEntity']:
                table=tables.get((repo,x['repositoryEntity']));resolve_or_warn(mid,table,f,m['start'],'READS' if name.startswith(('find','get','read')) else 'WRITES')
            for c in m.get('calls',[]):
                receiver,called,a,arg=c['receiver'],c['name'],c['offset'],c.get('argument');g=guard_at(a)
                if cls=='UI':
                    if receiver=='api' and called in ('get','post','put','delete','patch'):
                        resolve_or_warn(mid,route_to(f['config']['apiService'],called.upper(),arg) if isinstance(arg,str) else None,f,a,'HTTP_CALL',g)
                    elif receiver is None:
                        t=methods.get((repo,'UI',called))
                        if t:edge(mid,t[1]['id'],'INVOKES',f,a,g)
                else:
                    field=x['fields'].get(receiver)
                    if receiver=='kafka' and called=='send':
                        if isinstance(arg,str):
                            tid='kafka:'+f['config']['kafkaCluster']+':'+arg;node(tid,'KAFKA_TOPIC',arg,f,a,cluster=f['config']['kafkaCluster']);edge(mid,tid,'PUBLISHES',f,a,g)
                        else:warnings.append('Unresolved dynamic Kafka topic: '+mid)
                    elif field:
                        t=methods.get((repo,field,called));resolve_or_warn(mid,t[1]['id'] if t else None,f,a,'INVOKES',g)
        for f,m in listeners:
            tid='kafka:'+f['config']['kafkaCluster']+':'+m['listener'];node(tid,'KAFKA_TOPIC',m['listener'],f,m['annotationStart'],cluster=f['config']['kafkaCluster']);edge(tid,m['id'],'CONSUMED_BY',f,m['annotationStart'])
        # Scenario projection: order by lexical callsite, skip non-selected branches and stop after early return.
        outgoing={}
        for e in edges.values():outgoing.setdefault(e['source'],[]).append(e)
        for es in outgoing.values():es.sort(key=lambda e:e['order'])
        def walk(root,choices,asyncmode=False):
            result=[];seen=set()
            def visit(n,stack,via=None):
                if n in stack or len(stack)>24 or len(result)>200:return
                result.append({'nodeId':n,'kind':'ENTER' if not via else via['type'],'edgeId':via['id'] if via else None,'depth':len(stack),'derived':False})
                for e in outgoing.get(n,[]):
                    if e['type']=='CONSUMED_BY' and not asyncmode:continue
                    if e['guard'] and choices.get(e['guard']) is not True:continue
                    if any(g['earlyReturn'] and choices.get(g['condition']) is True and e['order']>g['end'] for g in nodes[n].get('guards',[])):continue
                    visit(e['target'],stack+[n],e)
                    if e['type']!='CONSUMED_BY':result.append({'nodeId':n,'kind':'RETURN','edgeId':e['id'],'depth':len(stack),'derived':True})
            if root:visit(root,[])
            return result
        root=next((b[2] for b in buttons if b[1]['label']==self.config['rootLabel']),None)
        variants={k:{'label':v['label'],'guards':v['guards'],'steps':walk(root,v['guards'])} for k,v in self.config['variants'].items()}
        # Async starts from the producer, with its topic and subscriber; independent from UI response.
        publishers=[e['source'] for e in edges.values() if e['type']=='PUBLISHES']
        variants['async']={'label':'Asynchronous event processing','guards':{},'steps':walk(publishers[0] if publishers else None,{},True)}
        snap=digest(json.dumps([VERSION,self.config]+[(r['name'],r['configHash'],r['commit']) for r in repos]+[(k,v['sha256']) for k,v in sorted(sources.items())],sort_keys=True))[:24]
        old=self.previous;oldn={n['id']:n for n in old['nodes']} if old else {};olde={e['id']:e for e in old['edges']} if old else {}
        delta={'addedNodes':sorted(set(nodes)-set(oldn)),'removedNodes':sorted(set(oldn)-set(nodes)),'addedEdges':sorted(set(edges)-set(olde)),'removedEdges':sorted(set(olde)-set(edges)),'changedNodes':sorted(k for k in set(nodes)&set(oldn) if nodes[k]!=oldn[k]),'baseline':old is None}
        data={'snapshotId':snap,'dataMode':'SYNTHETIC','scannerVersion':VERSION,'repos':repos,'nodes':list(nodes.values()),'edges':list(edges.values()),'sources':sources,'variants':variants,'root':root,'warnings':warnings,'stats':{'filesParsed':parsed,'filesReused':reused,'files':len(files),'repositories':len(repos),'nodes':len(nodes),'edges':len(edges)},'delta':delta,'runtime':load(ROOT/'demo/runtime.json'),'limitations':['Java and TypeScript AST extraction; bounded transitional fixture resolver, not a production call graph.','Scenario guards selected by demo configuration; returns derived from traversal.','Runtime replay is synthetic and not matched to a deployed commit.','This worker scans synthetic fixture sources only. No live Datadog, LLM or real Samsung repository evidence.']}
        self.previous=data;return data

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Synthetic AST worker; no repo code execution')
    parser.add_argument('--v4',action='store_true',help='Add synthetic V4 intelligence catalogue');parser.add_argument('--cache',type=Path);parser.add_argument('--previous',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();scanner=Scanner();scanner.restore(args.cache,args.previous);prior=scanner.previous;data=scanner.scan();scanner.persist_cache(args.cache)
    if args.v4:
        from v4_engine import enrich
        data['v4']=enrich(data,prior)
    atomic_json(args.output,data)
