#!/usr/bin/env python3
"""Isolated, opt-in GitHub App pilot. Never publishes private source to demo Atlas."""
import argparse, base64, hashlib, json, os, re, sys, time, subprocess, urllib.parse, urllib.request, urllib.error
from pathlib import Path, PurePosixPath
from collections import Counter, defaultdict
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'workers'))
from atlas_resolver import parse_source, atomic_json
SHA=re.compile(r'[0-9a-f]{40}')
NAME=re.compile(r'[A-Za-z0-9_.-]{1,100}')
SOURCE={'.java','.ts','.tsx','.js','.jsx'}
EXCLUDE={'.git','node_modules','target','build','dist','vendor','generated','.next','coverage'}
class PilotError(RuntimeError): pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw): return None

def require(v,msg):
    if not v: raise PilotError(msg)
def sha(v):
    require(isinstance(v,str) and SHA.fullmatch(v),'Invalid Git object SHA');return v
def segment(v): return urllib.parse.quote(str(v),safe='')
def b64(v): return base64.urlsafe_b64encode(v).rstrip(b'=').decode('ascii')
def git_blob_sha(raw): return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()

def app_jwt(app_id,keyfile):
    # Accept GitHub-issued PKCS#1 or converted PKCS#8 PEM; credentials stay in process.
    from cryptography.hazmat.primitives import serialization, hashes
    from cryptography.hazmat.primitives.asymmetric import padding, rsa
    key=serialization.load_pem_private_key(Path(keyfile).read_bytes(),password=None)
    require(isinstance(key,rsa.RSAPrivateKey) and key.key_size>=2048,'Invalid RSA App key')
    now=int(time.time()); h=b64(b'{"alg":"RS256","typ":"JWT"}');p=b64(json.dumps({'iat':now-60,'exp':now+540,'iss':app_id},separators=(',',':')).encode());msg=h+'.'+p
    return msg+'.'+b64(key.sign(msg.encode(),padding.PKCS1v15(),hashes.SHA256()))

class Http:
    def __init__(self,base):
        u=urllib.parse.urlsplit(base)
        require(u.scheme=='https' and u.hostname and not (u.username or u.password or u.query or u.fragment) and u.path in ('','/','/api/v3','/api/v3/'),'Use an approved HTTPS GitHub API base (public or /api/v3)')
        self.base=base.rstrip('/');self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    def request(self,method,path,token,body=None):
        require(path.startswith('/') and not path.startswith('//'),'Invalid API path')
        data=json.dumps(body).encode() if body is not None else None
        headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'Atlas-Isolated-Pilot/3.0'}
        if data is not None:headers['Content-Type']='application/json'
        for attempt in range(3 if method=='GET' else 1):
            req=urllib.request.Request(self.base+path,data=data,method=method,headers=headers)
            try:
                with self.opener.open(req,timeout=30) as response:
                    raw=response.read(8_000_001);require(len(raw)<=8_000_000,'API response size limit');return json.loads(raw)
            except urllib.error.HTTPError as e:
                code=e.code;retry=e.headers.get('Retry-After');remaining=e.headers.get('X-RateLimit-Remaining');e.close()
                if attempt<2 and method=='GET' and (code in (429,502,503,504) or code==403 and (retry or remaining=='0')):
                    if remaining=='0' and not retry:raise PilotError('GitHub rate limit exhausted; rerun after reset') from None
                    try:delay=int(retry or 2**attempt)
                    except ValueError:delay=31
                    if delay<=30:time.sleep(max(1,delay));continue
                raise PilotError('GitHub API request failed (HTTP '+str(code)+')') from None
            except (urllib.error.URLError,TimeoutError,OSError,ValueError):raise PilotError('GitHub API transport or response failure') from None
        raise PilotError('GitHub API retry limit')

class Pilot:
    def __init__(self,http,org,installation,signer,max_files=300,max_bytes=20_000_000):
        require(NAME.fullmatch(org) and org not in ('.','..') and str(installation).isdigit(),'Invalid organization or installation ID')
        require(1<=max_files<=2000 and 1<=max_bytes<=100_000_000,'Invalid acquisition limits')
        self.http=http;self.org=org;self.installation=str(installation);self.signer=signer;self.max_files=max_files;self.max_bytes=max_bytes
    def verify_installation(self):
        installation = self.http.request('GET', '/app/installations/' + self.installation, self.signer())
        require(isinstance(installation, dict), 'Malformed installation response')
        account = installation.get('account')
        require(
            str(installation.get('id')) == self.installation
            and isinstance(account, dict) and account.get('type') == 'Organization'
            and isinstance(account.get('login'), str) and account['login'].casefold() == self.org.casefold()
            and 'suspended_at' in installation
            and installation.get('suspended_at') is None,
            'Installation is unavailable or does not match the configured organization',
        )
    def token(self,repo_ids=None):
        body={'permissions':{'contents':'read','metadata':'read'}}
        if repo_ids is not None:body['repository_ids']=repo_ids
        out=self.http.request('POST','/app/installations/'+self.installation+'/access_tokens',self.signer(),body)
        perms=out.get('permissions',{})
        require(perms.get('contents')=='read' and perms.get('metadata')=='read' and set(perms)<= {'contents','metadata'},'Unexpected installation token permissions')
        token=out.get('token');require(isinstance(token,str) and token and '\n' not in token and '\r' not in token,'Missing installation token');return token
    def get(self,path,token):return self.http.request('GET',path,token)
    def inventory(self,token):
        byid={};total=None
        for page in range(1,501):
            data=self.get('/installation/repositories?per_page=100&page='+str(page),token);n=data.get('total_count');rows=data.get('repositories')
            require(type(n)==int and 0<=n<=50000 and isinstance(rows,list) and len(rows)<=100,'Malformed inventory')
            if total is None:total=n
            require(n==total,'Inventory changed during pagination; retry')
            for row in rows:
                rid=row.get('id');name=row.get('name');owner=row.get('owner',{}).get('login');branch=row.get('default_branch')
                require(type(rid)==int and rid>0 and rid not in byid and isinstance(name,str) and NAME.fullmatch(name) and name not in ('.','..') and isinstance(owner,str) and owner.casefold()==self.org.casefold(),'Unexpected or duplicate repository identity')
                require(isinstance(branch,str) and branch and len(branch)<=1024,'Missing default branch')
                require(row.get('full_name','').casefold()==(self.org+'/'+name).casefold(),'Unexpected repository full name')
                byid[rid]={'id':rid,'name':name,'defaultBranch':branch,'archived':bool(row.get('archived')),'language':row.get('language'),'fullName':self.org+'/'+name}
            if len(byid)==total:return list(byid.values())
            require(len(rows)==100 and len(byid)<total,'Incomplete inventory')
        raise PilotError('Inventory page limit')
    def acquire(self,repo,token):
        base='/repos/'+segment(self.org)+'/'+segment(repo['name']);current=self.get(base,token)
        require(current.get('id')==repo['id'] and current.get('full_name','').casefold()==repo['fullName'].casefold(),'Repository identity changed')
        commit=self.get(base+'/commits/'+segment(repo['defaultBranch']),token);commit_sha=sha(commit.get('sha'));tree_sha=sha(commit.get('commit',{}).get('tree',{}).get('sha'))
        tree=self.get(base+'/git/trees/'+tree_sha+'?recursive=1',token)
        require(tree.get('sha')==tree_sha and tree.get('truncated') is False and isinstance(tree.get('tree'),list),'Incomplete or inconsistent Git tree; refusing partial scan')
        files=[];paths=set();counts=Counter();total=0;config_paths=[]
        for row in tree['tree']:
            p=row.get('path');require(isinstance(p,str) and p and len(p)<=4096 and not p.startswith('/') and '\\' not in p and all(x not in ('','.','..') for x in p.split('/')) and not any(ord(c)<32 for c in p),'Unsafe Git tree path')
            require(p not in paths,'Duplicate Git tree path');paths.add(p)
            mode=row.get('mode');kind=row.get('type');path=PurePosixPath(p)
            if kind=='tree':continue
            if kind!='blob' or mode not in ('100644','100755'):counts['nonRegular']+=1;continue
            if any(x in EXCLUDE for x in path.parts):counts['excluded']+=1;continue
            if path.name in ('pom.xml','build.gradle','build.gradle.kts','package.json','web.xml') or path.name.startswith(('application.','application-')):config_paths.append(p)
            if path.suffix not in SOURCE:counts['notSource']+=1;continue
            n=row.get('size');require(type(n)==int and n>=0,'Invalid blob size')
            if n>500_000:counts['tooLarge']+=1;continue
            total+=n;require(len(files)<self.max_files and total<=self.max_bytes,'Selected repository exceeds acquisition cap; narrow or raise approved bounds')
            files.append((p,sha(row.get('sha')),n))
        results=[]
        for p,blob_sha,n in sorted(files):
            blob=self.get(base+'/git/blobs/'+blob_sha,token)
            require(blob.get('sha')==blob_sha and blob.get('encoding')=='base64' and blob.get('size')==n and isinstance(blob.get('content'),str),'Inconsistent blob metadata')
            try:raw=base64.b64decode(''.join(blob['content'].split()),validate=True)
            except ValueError:raise PilotError('Invalid blob encoding') from None
            require(len(raw)==n and git_blob_sha(raw)==blob_sha,'Blob content integrity mismatch')
            evidence={'path':p,'commit':commit_sha,'blobSha':blob_sha,'sha256':hashlib.sha256(raw).hexdigest()}
            try:text=raw.decode('utf-8');parsed=parse_source(text,PurePosixPath(p).suffix)
            except (UnicodeError,RuntimeError,ValueError,TimeoutError, OSError, subprocess.TimeoutExpired):
                results.append({**evidence,'status':'UNSUPPORTED_OR_FAILED'});continue
            # No raw source, arbitrary arguments, guard expressions or snippets persisted.
            methods=[]
            for m in parsed.get('methods',[]):
                method={'name':m['name'],'startLine':text.count('\n',0,m['start'])+1,'endLine':text.count('\n',0,m['end'])+1,'callCount':len(m.get('calls',[])),'endpointDetected':bool(m.get('route')),'kafkaListenerDetected':bool(m.get('listener'))}
                route=m.get('route');verb=m.get('verb')
                if literal_route(route) and verb:
                    method['http']={'verb':verb,'routeHash':route_hash(route),'role':'CLIENT' if parsed.get('client') else 'ENDPOINT'}
                    if parsed.get('client') and NAME.fullmatch(parsed['client']):method['http']['targetAlias']=parsed['client']
                if PurePosixPath(p).suffix!='.java':
                    method['outgoing']=[{'verb':c['name'].upper(),'routeHash':route_hash(c['argument']),'line':text.count('\n',0,c['offset'])+1} for c in m.get('calls',[]) if c.get('receiver')=='api' and c['name'] in ('get','post','put','delete','patch') and literal_route(c.get('argument'))]
                methods.append(method)
            results.append({**evidence,'status':'PARSED','class':parsed.get('class'),'methods':methods,'uiActionCount':len(parsed.get('buttons',[])),'tableDetected':bool(parsed.get('table')),'httpClientDetected':bool(parsed.get('client'))})
        return {**repo,'commit':commit_sha,'treeSha':tree_sha,'configurationPaths':sorted(config_paths),'excludedCounts':dict(counts),'sourceFiles':results,'parsedCount':sum(x['status']=='PARSED' for x in results),'selectedCount':len(files),'bytes':total,'coverage':'BOUNDED_SYNTAX_DISCOVERY'}
    def run(self,ids):
        self.verify_installation()
        inventory=self.inventory(self.token());byid={r['id']:r for r in inventory};require(len(set(ids))==len(ids) and all(i in byid for i in ids),'Selected repository ID not authorized or duplicate');require(len(ids)<=10,'Pilot limited to 10 explicitly selected repositories')
        scans=[]
        for i in ids:
            require(not byid[i]['archived'],'Archived repository not eligible for pilot')
            # Narrow installation token to this repository only. Refresh per repo.
            token=self.token([i]);scans.append(self.acquire(byid[i],token))
        # Reconcile access before releasing the report. This cannot substitute for ongoing ACL enforcement.
        final=self.inventory(self.token());require({r['id']:r['fullName'] for r in final}=={r['id']:r['fullName'] for r in inventory},'Installation access changed during run; discard report')
        return {'dataMode':'RESTRICTED_PILOT_METADATA','inventory':inventory,'scans':scans,'limitations':['No raw source stored; names and paths are still sensitive.','Bounded syntax discovery, not verified full call graphs.','No publication to demo database or UI.','No runtime or AI calls.','Only installation access checked, not individual engineer ACL.']}

def literal_route(route):
    # Exact literal path matching only; reject templates, query strings, dynamic expressions.
    return isinstance(route,str) and re.fullmatch(r'/[A-Za-z0-9/_\-.]*',route) is not None

def route_hash(route):return hashlib.sha256(route.encode()).hexdigest()

def match_candidates(report, mapping):
    require(isinstance(mapping,dict) and set(mapping)<= {'serviceAliases','frontendTargets'},'Invalid mapping keys')
    aliases=mapping.get('serviceAliases',{});front=mapping.get('frontendTargets',{})
    require(isinstance(aliases,dict) and isinstance(front,dict),'Invalid service mapping')
    valid_ids={str(s['id']) for s in report['scans']}
    require(all(isinstance(k,str) and NAME.fullmatch(k) and isinstance(v,list) and v and len(set(v))==len(v) and all(type(i)==int and str(i) in valid_ids for i in v) for k,v in aliases.items()),'Service alias mapping must refer to selected repository IDs')
    require(all(k in valid_ids and isinstance(v,str) and v in aliases for k,v in front.items()),'Invalid frontend target mapping')
    endpoints=defaultdict(list);outgoing=[]
    for scan in report['scans']:
        for file in scan['sourceFiles']:
            for method in file.get('methods',[]):
                ev={'repoId':scan['id'],'commit':scan['commit'],'path':file['path'],'blobSha':file['blobSha'],'method':method['name'],'line':method['startLine']}
                h=method.get('http',{})
                if h.get('role')=='ENDPOINT':endpoints[(scan['id'],h['verb'],h['routeHash'])].append(ev)
                if h.get('role')=='CLIENT':outgoing.append((ev,h.get('targetAlias'),h['verb'],h['routeHash']))
                for call in method.get('outgoing',[]):outgoing.append(({**ev,'line':call['line']},front.get(str(scan['id'])),call['verb'],call['routeHash']))
    results=[]
    for ev,alias,verb,h in outgoing:
        targets=[t for rid in aliases.get(alias,[]) for t in endpoints.get((rid,verb,h),[])]
        results.append({'source':ev,'verb':verb,'routeHash':h,'status':'CANDIDATE' if len(targets)==1 else 'AMBIGUOUS' if targets else 'UNRESOLVED','targets':targets,'basis':'Explicit service alias + exact literal path hash + HTTP verb; requires service-owner and runtime review'})
    return results

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--api-base',default=os.getenv('ATLAS_GITHUB_API_BASE','https://api.github.com'));parser.add_argument('--org',default=os.getenv('ATLAS_GITHUB_ORG'));parser.add_argument('--app-id',default=os.getenv('ATLAS_GITHUB_APP_ID'));parser.add_argument('--installation-id',default=os.getenv('ATLAS_GITHUB_INSTALLATION_ID'));parser.add_argument('--key-file',default=os.getenv('ATLAS_GITHUB_PRIVATE_KEY_FILE'));parser.add_argument('--repo-id',type=int,action='append',default=[]);parser.add_argument('--max-files',type=int,default=300);parser.add_argument('--max-bytes',type=int,default=20_000_000);parser.add_argument('--mapping',type=Path,help='Approved service-alias mapping JSON');parser.add_argument('--output',type=Path,required=True);parser.add_argument('--acknowledge-restricted-pilot',action='store_true');a=parser.parse_args()
    try:
        require(a.acknowledge_restricted_pilot,'Explicit approval acknowledgement required');require(a.org and a.app_id and a.app_id.isdigit() and a.installation_id and a.key_file,'Missing App configuration');require(not a.output.exists(),'Output already exists; choose a new restricted report path');os.umask(0o077)
        pilot=Pilot(Http(a.api_base),a.org,a.installation_id,lambda:app_jwt(a.app_id,a.key_file),a.max_files,a.max_bytes);result=pilot.run(a.repo_id);result['relationshipCandidates']=match_candidates(result,json.loads(a.mapping.read_text()) if a.mapping else {});atomic_json(a.output,result)
        print('Restricted report written; repositories inventoried:',len(result['inventory']),'selected scans:',len(result['scans']))
    except Exception as e:
        print('Pilot failed: '+(str(e) if isinstance(e,PilotError) else type(e).__name__),file=sys.stderr);return 1
    return 0
if __name__=='__main__':sys.exit(main())
