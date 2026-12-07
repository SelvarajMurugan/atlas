"""Read-only telemetry. Normalize before returning data to the UI."""
from datetime import datetime
import json
import re
import os
from urllib.request import Request,build_opener,ProxyHandler
from .intelligence import NoRedirect

SITES={'datadoghq.com','us3.datadoghq.com','us5.datadoghq.com','datadoghq.eu',
       'ap1.datadoghq.com','ap2.datadoghq.com','uk1.datadoghq.com'}
IDENTIFIER=re.compile(r'[A-Za-z0-9_.-]{1,100}')


class Datadog:
    def __init__(self,site,environment,services,api_key,app_key):
        if site not in SITES or not IDENTIFIER.fullmatch(environment) or not api_key or not app_key:raise ValueError
        if not 1<=len(services)<=40 or any(not IDENTIFIER.fullmatch(s) for s in services):raise ValueError
        self.url='https://api.'+site+'/api/v2/spans/events/search'
        self.headers={'DD-API-KEY':api_key,'DD-APPLICATION-KEY':app_key,'Content-Type':'application/json'}
        self.query='env:'+environment+' ('+' OR '.join('service:'+s for s in services)+')'
        self.opener=build_opener(ProxyHandler({}),NoRedirect())
        self.partial=False

    def observations(self):
        result=[]
        cursor=None
        for _ in range(3):
            page={'limit':100}
            if cursor:page['cursor']=cursor
            body={'filter':{'from':'now-15m','to':'now','query':self.query},'page':page,'sort':'-timestamp'}
            req=Request(self.url,json.dumps(body).encode(),self.headers,method='POST')
            with self.opener.open(req,timeout=6) as r:raw=r.read(2_000_001)
            if len(raw)>2_000_000:raise ValueError
            payload=json.loads(raw)
            meta=payload.get('meta',{})
            if meta.get('warnings') or meta.get('status','done')!='done':self.partial=True
            if not isinstance(payload['data'],list) or len(payload['data'])>100:raise ValueError
            for entry in payload['data']:
                row=entry['attributes']
                custom=row.get('attributes',{})
                row={k:row.get(k) for k in ('trace_id','span_id','parent_id','service','start_timestamp','end_timestamp','env','version','resource_name','status','tags')}
                tags=row.pop('tags') or []
                versions={tag[8:] for tag in tags if isinstance(tag,str) and tag.startswith('version:')}
                if row['version']:versions.add(row['version'])
                row['version']=next(iter(versions)) if len(versions)==1 else None
                row['failed']=row.pop('status')=='error' or custom.get('error') in (1,True,'true')
                row['async']=custom.get('span.kind') in ('consumer','producer')
                result.append(row)
            cursor=meta.get('page',{}).get('after')
            if not cursor:break
            if not isinstance(cursor,str) or len(cursor)>4096:raise ValueError
        self.partial |= bool(cursor)
        return result


def instant(s):
    t=datetime.fromisoformat(s.replace('Z','+00:00'))
    if t.tzinfo is None:raise ValueError
    return t.timestamp()


def check_signin(spans,profile,services):
    # Follow actual parent identifiers. Never splice together different trace branches.
    hops=profile.get('hops',[])
    if not 1<=len(hops)<=12:raise ValueError
    if any(h['from'] not in services or h['to'] not in services for h in hops):
        return {'status':'UNAVAILABLE'}
    if any(hops[i]['to']!=hops[i+1]['from'] for i in range(len(hops)-1)):raise ValueError
    complete=set()
    best=0
    for key in spans:
        chain=[]
        while key in spans:
            span=spans[key]
            parent_id=(key[0],span['parent'])
            parent=spans.get(parent_id)
            if parent and parent['alias']!=span['alias']:
                chain.append((parent['alias'],span['alias'],span['operation']))
            key=parent_id
        if key[1]!='0':continue
        matched=0
        for edge in reversed(chain):
            h=hops[matched]
            if edge==(h['from'],h['to'],h['operation']) and edge[2]!='Unmatched operation':
                matched+=1
                best=max(best,matched)
                if matched==len(hops):
                    complete.add(key[0])
                    break
            else:
                matched=int(edge==(hops[0]['from'],hops[0]['to'],hops[0]['operation']) and edge[2]!='Unmatched operation')
                best=max(best,matched)
        # Only a chain matching every configured operation contributes a trace.
    return dict(status='MATCHED' if complete else 'INCOMPLETE',matchedTraces=len(complete),matchedHops=best,expected=len(hops))


def normalize(provider,view,services,environment,profile=None):
    repos={r['id']:r for r in view['repositories']}
    endpoints={(n['repoId'],n['label']) for n in view['nodes'] if n['kind']=='ENDPOINT'}
    spans={}
    missing=0
    for row in provider.observations():
        name=row['service']
        if name not in services or row['env']!=environment:continue
        rid=services[name]
        repo=repos.get(rid)
        if not repo:continue
        if not repo.get('version') or row.get('version')!=repo['version']:
            missing+=1
            continue
        trace,sid,parent=row['trace_id'],row['span_id'],row.get('parent_id')
        if not all(isinstance(i,str) and re.fullmatch('[0-9a-fA-F]{1,32}',i) for i in (trace,sid,parent)) or sid=='0':raise ValueError
        key=(trace,sid)
        if key in spans:raise ValueError
        start,end=instant(row['start_timestamp']),instant(row['end_timestamp'])
        if not 0<=end-start<=86400:raise ValueError
        resource=row.get('resource_name')
        route=resource if (rid,resource) in endpoints else None
        spans[key]=dict(parent=parent,alias=name,service=repo['name'],at=start,ms=round((end-start)*1000,2),
                        operation=route or 'Unmatched operation',failed=row.get('failed') is True,
                        asynchronous=row.get('async') is True)
    traces={}
    for key,span in spans.items():
        trace,sid=key
        seen=set()
        cur=key
        while cur in spans:
            if cur in seen:raise ValueError
            seen.add(cur)
            cur=(trace,spans[cur]['parent'])
        if cur[1]!='0':
            missing+=1
            continue
        parent=spans.get((trace,span['parent']))
        if parent and parent['at']>span['at']:raise ValueError
        if parent:
            traces.setdefault(trace,[]).append(dict(start=parent['service'],end=span['service'],
                kind='ASYNC' if span['asynchronous'] else 'REQUEST',label=span['operation'],
                at=span['at'],ms=span['ms']))
            if not span['asynchronous'] or span['failed']:
                traces[trace].append(dict(start=span['service'],end=parent['service'],
                    kind='ERROR' if span['failed'] else 'RESPONSE',label=span['operation'],
                    at=span['at']+span['ms']/1000,ms=span['ms']))
    extra={'signin':check_signin(spans,profile,services)} if profile else {}
    return dict(**extra,mode='OBSERVED',unresolved=missing,partial=bool(missing or getattr(provider,'partial',False)),
                traces=[sorted(frames,key=lambda f:f['at']) for frames in traces.values()])


def live(view,config):
    if os.getenv('ATLAS_DD_APPROVED')!='yes' or not config:return dict(mode='DISABLED',traces=[])
    allowed={r['id'] for r in view['repositories']}
    mapping={name:rid for name,rid in config['services'].items() if rid in allowed}
    if not mapping:return dict(mode='UNMAPPED',traces=[])
    provider=Datadog(config['site'],config['environment'],mapping,os.environ['ATLAS_DD_API_KEY'],os.environ['ATLAS_DD_APP_KEY'])
    return normalize(provider,view,mapping,config['environment'],config.get('signin'))
