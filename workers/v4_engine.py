"""V4 additive synthetic intelligence catalogue; no network or execution of fixture code."""
import copy, hashlib, json, os, subprocess
from pathlib import Path
from atlas_resolver import ROOT, digest
VERSION='atlas-v4.0.0'
VERBS={'get','post','put','patch','delete','head','options','trace'}
def fingerprint(obj):return digest(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False))
def parse(text, suffix):
    cmd=['java','-cp',str(ROOT/'workers/java/classes'),'JavaFacts'] if suffix=='.java' else ['node',str(ROOT/'workers/v4/ts_facts.cjs'),suffix]
    env={k:os.environ[k] for k in ('PATH','NODE_PATH','JAVA_HOME','LANG','LC_ALL','SYSTEMROOT') if k in os.environ}
    # Docker worker dependencies reside in a sibling directory; no fixture module resolution.
    env['NODE_PATH']=os.pathsep.join(filter(None,[str(ROOT/'workers/typescript/node_modules'),env.get('NODE_PATH')]))
    p=subprocess.run(cmd,input=text.encode('utf-8'),capture_output=True,timeout=20,env=env,check=True)
    return json.loads(p.stdout)
def ev(key,source,line=1,end=None):
    repo,path=key.split('/',1);return dict(repo=repo,path=path,startLine=line,endLine=end or line,sha256=source['sha256'],commit=source.get('commit'))
def simple(t):return t.rsplit('.',1)[-1]
def schema(t,repo,classes):
    primitive={'String':'string','boolean':'boolean','Boolean':'boolean','int':'integer','Integer':'integer','long':'integer','Long':'integer','double':'number','Double':'number'}
    if t in primitive:return {'type':primitive[t]}
    candidates=[c for c in classes if c['repo']==repo and c['name']==simple(t) and c['kind']=='RECORD']
    if len(candidates)==1:return {'type':'object','properties':{f['name']:({'type':primitive[f['type']]} if f['type'] in primitive else {'x-atlas-unknown-type':f['type']}) for f in candidates[0]['fields']}}
    return {'x-atlas-unknown-type':t}
def gateway_match(rules,verb,path,service):
    return [r for r in rules if r['method']==verb and r['externalPath']==path and r['targetService']==service]
def contract_diff(old,new):
    a={x['id']:x for x in old};b={x['id']:x for x in new};result=[]
    for k in sorted(a.keys()|b.keys()):
        if k not in a:result.append({'id':k,'kind':'ADDED','risks':[]});continue
        if k not in b:result.append({'id':k,'kind':'REMOVED','risks':['Operation removed']});continue
        if a[k]['hash']==b[k]['hash']:continue
        before,after=a[k]['contract'],b[k]['contract'];risks=[]
        def body(o):return o.get('requestBody',{}).get('content',{}).get('application/json',{}).get('schema',{})
        x,y=body(before),body(after)
        if set(y.get('required',[]))-set(x.get('required',[])):risks.append('New required request field')
        if set(x.get('properties',{}))-set(y.get('properties',{})):risks.append('Request field removed')
        if set(before.get('responses',{}))-set(after.get('responses',{})):risks.append('Response status removed')
        result.append({'id':k,'kind':'CHANGED','risks':risks or ['Review contract change']})
    return result

def enrich(snapshot, previous=None, fixture_root=ROOT/'v4-fixtures', parse_fn=parse):
    if snapshot.get('dataMode')!='SYNTHETIC':raise ValueError('V4 demo accepts synthetic snapshots only')
    base_sources=snapshot['sources'];sources=dict(base_sources);repos={r['name']:r['service'] for r in snapshot['repos']};warnings=[]
    for repo in sorted(repos):
        directory=Path(fixture_root)/repo
        if directory.is_symlink() or not directory.exists():continue
        for p in sorted(directory.iterdir()):
            if not p.is_file() or p.is_symlink() or p.suffix not in ('.java','.tsx','.ts','.json') or p.stat().st_size>500000:continue
            text=p.read_text(encoding='utf-8');sources[repo+'/atlas-v4/'+p.name]={'text':text,'sha256':digest(text),'commit':None}
    classes=[];routes=[];navigation=[];redux=[];calls=[];rules=[];declared={};servlets=[]
    for key,src in sorted(sources.items()):
        repo,path=key.split('/',1);service=repos[repo];suffix=Path(path).suffix
        if suffix=='.java':
            for c in parse_fn(src['text'],suffix):
                c={**c,'repo':repo,'service':service,'sourceKey':key,'evidence':ev(key,src,c['line'])};classes.append(c)
                if c['servlet']:
                    for m in c['methods']:
                        if m['name'] in ('doGet','doPost','doPut','doDelete','doPatch'):servlets.append({'service':service,'verb':m['name'][2:].upper(),'path':c['servlet'],'method':c['name']+'.'+m['name'],'status':'CANDIDATE_SERVLET','evidence':ev(key,src,m['line'],m['endLine'])})
        elif suffix in ('.tsx','.ts','.js','.jsx'):
            x=parse_fn(src['text'],suffix)
            for name,dest in [('routes',routes),('navigation',navigation),('redux',redux),('apiCalls',calls)]:
                for item in x[name]:dest.append({**item,'repo':repo,'service':service,'evidence':ev(key,src,item['line'])})
        elif path=='atlas-v4/gateway.json':
            cfg=json.loads(src['text'])
            for r in cfg.get('rules',[]):
                if r.get('targetService') not in repos.values() or not all(isinstance(r.get(k),str) and r[k].startswith('/') for k in ('externalPath','targetPath')) or r.get('method','').lower() not in VERBS:raise ValueError('Invalid synthetic gateway rule')
                rules.append({**r,'environment':cfg['environment'],'evidence':ev(key,src),'status':'DECLARED_CONFIG'})
        elif path=='atlas-v4/openapi.json':
            obj=json.loads(src['text'])
            if not obj.get('openapi','').startswith('3.') or not isinstance(obj.get('paths'),dict):raise ValueError('Expected OpenAPI 3 JSON')
            # Do not dereference or permit remote references; unsupported references reject the fixture.
            def reject(o):
                if isinstance(o,dict):
                    if '$ref' in o:raise ValueError('OpenAPI references unsupported in V4 pilot')
                    for v in o.values():reject(v)
                elif isinstance(o,list):
                    for v in o:reject(v)
            reject(obj)
            for path_,ops in obj['paths'].items():
                for verb,op in ops.items():
                    if verb not in VERBS:continue
                    if not isinstance(op,dict) or not isinstance(op.get('responses'),dict) or not op['responses']:raise ValueError('Invalid operation')
                    k=(service,verb.upper(),path_)
                    if k in declared:raise ValueError('Duplicate declared operation')
                    # Allowlist documentation fields, no servers/examples/security tokens.
                    declared[k]=({k:copy.deepcopy(op[k]) for k in ('summary','description','parameters','requestBody','responses','deprecated') if k in op},ev(key,src))
    for r in routes:
        r['componentMatches']=[n['id'] for n in snapshot['nodes'] if n['repo']==r['repo'] and n['label']=='UI.'+str(r['component'])]
        r['componentStatus']='SOURCE_MATCH' if len(r['componentMatches'])==1 else 'UNRESOLVED'
    nodes={n['id']:n for n in snapshot['nodes']};edges=snapshot['edges'];hops=[]
    for e in edges:
        if e['type']!='HTTP_CALL':continue
        a,b=nodes[e['source']],nodes[e['target']];verb=b.get('verb');path=b.get('route');outpath=a.get('route')
        if not outpath:
            matches=[c for c in calls if c['repo']==a['repo'] and a['label']=='UI.'+str(c['handler']) and c['line']==e['evidence']['startLine'] and c['verb']==verb]
            outpath=matches[0]['path'] if len(matches)==1 else None
        gm=gateway_match(rules,verb,outpath,b['service']) if outpath else []
        state='AMBIGUOUS_GATEWAY' if len(gm)>1 else 'DECLARED_GATEWAY' if len(gm)==1 and gm[0]['targetPath']==path else 'GATEWAY_MISMATCH' if gm else 'DIRECT_STATIC' if outpath else 'UNRESOLVED'
        hops.append({'id':e['id'],'source':a['id'],'target':b['id'],'sourceService':a['service'],'targetService':b['service'],'verb':verb,'outgoingPath':outpath,'incomingPath':path,'gatewayStatus':state,'gateway':gm[0] if state=='DECLARED_GATEWAY' else None,'evidence':e['evidence'],'targetEvidence':b['evidence']})
    # Candidate method binding and field transformations: conservative and separate from V3 graph.
    semantic=[];mappings=[]
    for c in classes:
        repo=c['repo'];key=c['sourceKey'];src=sources[key];fields={f['name']:f['type'] for f in c['fields']}
        for m in c['methods']:
            signature=c['qualifiedName']+'.'+m['name']+'('+','.join(p['type'] for p in m['parameters'])+')'
            params={p['name']:p['type'] for p in m['parameters']}
            for call in m['calls']:
                recv=call['receiver'];typ=fields.get(recv) or params.get(recv) if recv is not None else c['qualifiedName']
                if not typ:continue
                candidates=[x for x in classes if x['repo']==repo and (x['qualifiedName']==typ or x['name']==typ)]
                if len(candidates)==1 and candidates[0]['kind']=='INTERFACE':
                    impl=[x for x in classes if x['repo']==repo and typ in x['implements']]
                    if impl:candidates=impl
                opts=[(x,method) for x in candidates for method in x['methods'] if method['name']==call['name'] and len(method['parameters'])==len(call['argTypes']) and all(a is None or a==p['type'] for a,p in zip(call['argTypes'],method['parameters']))]
                targets=[x['qualifiedName']+'.'+method['name']+'('+','.join(p['type'] for p in method['parameters'])+')' for x,method in opts]
                semantic.append({'repo':repo,'service':c['service'],'caller':signature,'call':call['name'],'receiverType':typ,'status':'CANDIDATE' if len(opts)==1 else 'AMBIGUOUS' if opts else 'UNRESOLVED','targets':targets,'targetEvidence':[ev(x['sourceKey'],sources[x['sourceKey']],method['line'],method['endLine']) for x,method in opts],'evidence':ev(key,src,call['line'])})
            for con in m['constructors']:
                ts=[x for x in classes if x['repo']==repo and x['name']==con['target'] and x['kind']=='RECORD']
                if len(ts)!=1 or len(ts[0]['fields'])!=len(con['inputs']):continue
                for target,input_ in zip(ts[0]['fields'],con['inputs']):
                    source_type=params.get(input_.get('receiver')) or fields.get(input_.get('receiver'));source_field=input_.get('field');ok=any(x['repo']==repo and x['name']==source_type and any(f['name']==source_field for f in x['fields']) for x in classes)
                    status='CANDIDATE' if (input_['kind']=='LITERAL' or ok) else 'UNRESOLVED'
                    mappings.append({'service':c['service'],'mapper':signature,'sourceType':source_type,'sourceField':source_field,'targetType':ts[0]['name'],'targetField':target['name'],'operation':'ENRICH_LITERAL' if input_['kind']=='LITERAL' else 'RENAME' if ok and source_field!=target['name'] else 'COPY' if ok else 'UNKNOWN','status':status,'evidence':ev(key,src,con['line']),'targetEvidence':ts[0]['evidence']})
    operations=[];specs={};used=set();endpoint_counts={}
    for n in nodes.values():
        if n['type']=='CONTROLLER' and n.get('route'):endpoint_counts[(n['service'],n['verb'],n['route'])]=endpoint_counts.get((n['service'],n['verb'],n['route']),0)+1
    for n in nodes.values():
        if n['type']!='CONTROLLER' or not n.get('route'):continue
        k=(n['service'],n['verb'],n['route'])
        if endpoint_counts[k]!=1:warnings.append('Ambiguous operation: '+str(k));continue
        cname,mname=n['label'].split('.',1);matches=[(c,m) for c in classes if c['repo']==n['repo'] and c['name']==cname and c['sourceKey']==n['repo']+'/'+n['evidence']['path'] for m in c['methods'] if m['name']==mname];contract={'summary':n['label'],'responses':{'default':{'description':'Response status/schema not established by static analysis'}}};dto=None;dto_evidence=[]
        if len(matches)==1:
            c,m=matches[0];dto={'parameters':[{**p,'schemaHint':schema(p['type'],n['repo'],classes)} for p in m['parameters']],'returnType':m['returnType'],'returnSchemaHint':schema(m['returnType'],n['repo'],classes)}
            for p in m['parameters']:
                if 'RequestBody' in p['annotations']:
                    contract['requestBody']={'content':{'application/json':{'schema':schema(p['type'],n['repo'],classes)}}}
            dto_evidence=[x['evidence'] for x in classes if x['repo']==n['repo'] and x['name'] in [m['returnType']]+[p['type'] for p in m['parameters']]]
        provenance='GENERATED_CANDIDATE';ce=n['evidence']
        if k in declared:contract,ce=declared[k];used.add(k);provenance='DECLARED_OPENAPI'
        opid='|'.join(k);op={'id':opid,'nodeId':n['id'],'service':n['service'],'verb':n['verb'],'path':n['route'],'method':n['label'],'contract':contract,'hash':fingerprint(contract),'provenance':provenance,'evidence':ce,'endpointEvidence':n['evidence'],'dto':dto,'dtoEvidence':dto_evidence};operations.append(op)
        spec=specs.setdefault(n['service'],{'openapi':'3.0.3','info':{'title':'Atlas synthetic '+n['service'],'version':'4.0.0'},'paths':{}});spec['paths'].setdefault(n['route'],{})[n['verb'].lower()]={**contract,'x-atlas-provenance':provenance}
    for k in declared.keys()-used:warnings.append('Declared operation without unique source endpoint: '+str(k))
    services=[]
    for repo,service in repos.items():
        own={n['id'] for n in nodes.values() if n['repo']==repo};es=[e for e in edges if e['source'] in own or e['target'] in own];ids=own|{e[k] for e in es for k in ('source','target')}
        services.append({'id':service,'repo':repo,'nodes':sorted(ids),'ownNodes':sorted(own),'edgeIds':[e['id'] for e in es],'incoming':[e['id'] for e in es if e['target'] in own and e['source'] not in own],'outgoing':[e['id'] for e in es if e['source'] in own and e['target'] not in own],'dataEdges':[e['id'] for e in es if e['type'] in ('READS','WRITES','PUBLISHES','CONSUMED_BY')]})
    return {'version':VERSION,'mode':'SYNTHETIC_ONLY','versionId':fingerprint([VERSION,snapshot['snapshotId'],[(k,v['sha256']) for k,v in sorted(sources.items())]])[:24],'extraSources':{k:v for k,v in sources.items() if k not in base_sources},'services':services,'uiRoutes':routes,'navigation':navigation,'redux':redux,'apiCalls':calls,'httpHops':hops,'gatewayRules':rules,'servlets':servlets,'operations':operations,'specs':specs,'semanticCalls':semantic,'fieldMappings':mappings,'contractChanges':contract_diff(previous['v4']['operations'],operations) if previous and 'v4' in previous else [],'hasPriorContracts':bool(previous and 'v4' in previous),'warnings':warnings,'realApiExecution':False}

def sequence(snapshot,node_id,variant):
    """Activation subtree, preserving incoming entry, derived returns and async separation."""
    steps=snapshot['variants'][variant]['steps'];start=next((i for i,s in enumerate(steps) if s['nodeId']==node_id and not s['derived']),None)
    if start is None:return []
    d=steps[start]['depth'];end=start+1
    while end<len(steps) and (steps[end]['depth']>d or (steps[end]['depth']==d and steps[end]['derived'] and steps[end]['nodeId']==node_id)):end+=1
    return steps[start:end]
