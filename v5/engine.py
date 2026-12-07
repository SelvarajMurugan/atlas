from pathlib import Path
import sqlite3, json, hashlib, hmac, time, re, threading, os
from collections import defaultdict, deque
from contextlib import closing, contextmanager
from .providers import digest
from .operations import claim,Busy
from .analyzers import Registry,detect,VERSION

def identifier(*args):return digest(json.dumps(args,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())[:32]
def dump(obj):return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))
class Store:
    def __init__(self,path):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True);self.lock=threading.RLock()
        # Process umask set by CLI; never accept a private state path inside web roots.
        with self.connect() as db:db.executescript('''CREATE TABLE IF NOT EXISTS sync_history (at REAL, outcome TEXT, changed INTEGER, duration REAL); CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY,value TEXT NOT NULL); CREATE TABLE IF NOT EXISTS cache (repo TEXT,path TEXT,hash TEXT,version TEXT,facts TEXT NOT NULL,PRIMARY KEY(repo,path,hash,version)); CREATE TABLE IF NOT EXISTS events (delivery TEXT PRIMARY KEY,received REAL NOT NULL,processed INTEGER NOT NULL DEFAULT 0);''')
    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path, timeout=20)) as db, db:
            yield db
    def put(self,db,k,v):db.execute('INSERT INTO state(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(k,dump(v)))
    def read(self,k,default=None):
        with self.connect() as db:
            row=db.execute('SELECT value FROM state WHERE key=?',(k,)).fetchone();return json.loads(row[0]) if row else default
    def snapshot(self):
        # One database read transaction, fail closed if health missing or stale.
        with self.connect() as db:
            values={k:json.loads(v) for k,v in db.execute("SELECT key,value FROM state WHERE key IN ('health','snapshot')")}
        if values.get('health',{}).get('ok') is not True:raise RuntimeError('Knowledge unavailable: inventory not verified')
        if values['snapshot']['mode']!='SYNTHETIC' and time.time()-values['health']['at']>900:raise RuntimeError('Knowledge unavailable: permission freshness expired')
        return values['snapshot']
    def record(self, db, outcome, changed=0, duration=0):
        db.execute('INSERT INTO sync_history VALUES(?,?,?,?)', (time.time(), outcome, changed, duration))
        db.execute('DELETE FROM sync_history WHERE rowid NOT IN (SELECT rowid FROM sync_history ORDER BY rowid DESC LIMIT 100)')

    def history(self):
        with self.connect() as db:
            return [dict(zip(('at','outcome','changed','duration'), row)) for row in db.execute(
                'SELECT * FROM sync_history ORDER BY rowid DESC LIMIT 10')]

    def fail(self):
        with self.connect() as db:
            self.put(db,'health',{'ok':False,'at':time.time()})
            self.record(db, 'FAILED')
    def dirty(self):
        with self.connect() as db:return bool(db.execute('SELECT 1 FROM events WHERE processed=0 LIMIT 1').fetchone())
    def webhook(self,raw,signature,delivery,event,secret,installation):
        if not isinstance(raw,bytes) or len(raw)>1_000_000 or not secret or not isinstance(signature,str) or not isinstance(delivery,str) or not re.fullmatch(r'[A-Za-z0-9-]{1,100}',delivery):raise ValueError('invalid webhook')
        expected='sha256='+hmac.new(secret,raw,hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected,signature):raise ValueError('invalid webhook signature')
        obj=json.loads(raw)
        if str(obj.get('installation',{}).get('id'))!=str(installation):raise ValueError('wrong installation')
        if event not in {'repository','installation_repositories','installation','push'}:return 'IGNORED'
        # Only event IDs and time persisted, not untrusted payload.
        with self.connect() as db:
            c=db.execute('INSERT OR IGNORE INTO events(delivery,received) VALUES(?,?)',(delivery,time.time()))
            if c.rowcount:
                mode=db.execute("SELECT value FROM state WHERE key='mode'").fetchone()
                if mode and json.loads(mode[0])!='SYNTHETIC':self.put(db,'health',{'ok':False,'at':time.time()})
            return 'QUEUED' if c.rowcount else 'DUPLICATE'

class Engine:
    def __init__(self,provider,store,registry=None,mode='SYNTHETIC'):
        self.provider=provider;self.store=store;self.registry=registry or Registry();self.mode=mode
        prev=store.read('mode')
        if prev and prev!=mode:raise ValueError('Cannot reuse demo database in restricted mode')
        scope=getattr(provider,'scope',None)
        prevscope=store.read('scope')
        if prevscope is not None and prevscope!=scope:raise ValueError('Cannot reuse database across provider scopes')
        with store.connect() as db:
            store.put(db,'mode',mode);store.put(db,'scope',scope)
    def reconcile(self):
        with self.store.lock, claim(self.store) as (verify,renew):
            try:return self._reconcile(verify,renew)
            except Busy:raise
            except Exception:
                with self.store.connect() as db:
                    db.execute('BEGIN IMMEDIATE')
                    verify(db)
                    self.store.put(db,'health',{'ok':False,'at':time.time()})
                    self.store.record(db,'FAILED')
                raise
    def _reconcile(self,verify,renew):
        started=time.time()
        # Capture pending events before inventory; any later delivery remains pending.
        with self.store.connect() as db:
            events=[r[0] for r in db.execute('SELECT delivery FROM events WHERE processed=0')]
            oldcache={(r,p,h,v):json.loads(f) for r,p,h,v,f in db.execute('SELECT repo,path,hash,version,facts FROM cache')}
        repos=self.provider.inventory()
        if len(repos)>50000 or len({r.id for r in repos})!=len(repos):raise ValueError('Invalid authoritative inventory')
        newcache={};rows=[];nodes=[];edges=[];warnings=[];parsed=reused=0
        def add_node(repo,kind,label,key,evidence=None,**attrs):
            n={'id':identifier(repo.id,kind,key),'repoId':repo.id,'kind':kind,'label':label,'status':'SOURCE' if evidence else 'INVENTORY',**attrs}
            if evidence:n['evidence']=evidence
            nodes.append(n);return n
        def add_edge(a,b,kind,status='STRUCTURAL'):
            e={'id':identifier(a['id'],b['id'],kind),'source':a['id'],'target':b['id'],'type':kind,'status':status,'repoIds':sorted({a['repoId'],b['repoId']}),'evidence':[x['evidence'] for x in (a,b) if 'evidence' in x]};edges.append(e)
        renewed=time.monotonic()
        for repo in repos:
            if time.monotonic()-renewed>60:
                renew()
                renewed=time.monotonic()
            root=add_node(repo,'REPOSITORY',repo.name,repo.id)
            row={'id':repo.id,'name':repo.name,'provider':repo.provider,'branch':repo.branch,'status':'ARCHIVED' if repo.archived else 'UNAVAILABLE','languages':[],'frameworks':[],'files':0,'unsupported':0,'failed':0,'skipped':0};rows.append(row)
            if repo.archived:continue
            try:revision=self.provider.acquire(repo)
            except Exception:continue
            row.update(detect(revision.files));row.update({'version':revision.version,'versionKind':revision.version_kind,'files':len(revision.files),'skipped':revision.skipped,'unclassified':revision.unsupported,'status':'INDEXED'})
            for path,raw in sorted(revision.files.items()):
                h=digest(raw);key=(repo.id,path,h,VERSION);info=oldcache.get(key)
                if info is None:info=self.registry.parse(path,raw);parsed+=1
                else:reused+=1
                # Failures are retried at next reconciliation, not permanently cached.
                if info['status']!='FAILED':newcache[key]=info
                if info['status']=='UNSUPPORTED':row['unsupported']+=1
                if info['status']=='FAILED':row['failed']+=1
                ev={'repoId':repo.id,'revision':revision.version,'versionKind':revision.version_kind,'path':path,'sha256':h,'line':1}
                fnode=add_node(repo,'FILE',path,path,ev,analysisStatus=info['status']);add_edge(root,fnode,'CONTAINS')
                symbols=defaultdict(list);pending=[]
                for i,f in enumerate(info['facts']):
                    attrs={k:v for k,v in f.items() if k not in {'kind','label','line','owner'}}
                    n=add_node(repo,f['kind'],f['label'],(path,f['label'],i),{**ev,'line':f['line']},**attrs);add_edge(fnode,n,'DECLARES')
                    if f['kind']=='SYMBOL':symbols[f['label']].append(n)
                    elif f.get('owner'):pending.append((f['owner'],n))
                for owner,n in pending:
                    if len(symbols[owner])==1:
                        sym=symbols[owner][0]
                        if n['kind'] in {'ENDPOINT','EVENT_CONSUMER'}:add_edge(n,sym,'POTENTIAL_HANDLER','CANDIDATE')
                        else:add_edge(sym,n,'HAS_FACT','CANDIDATE')
            if row['failed'] or row['unsupported'] or row['skipped'] or row['unclassified']:row['status']='PARTIAL'
        # Recheck full inventory before publishing restricted metadata.
        if self.mode!='SYNTHETIC':
            final=self.provider.inventory()
            if set(final)!=set(repos):raise RuntimeError('Inventory changed during reconciliation')
        catalog=defaultdict(list)
        consumers=defaultdict(list)
        for n in nodes:
            if n['kind']=='ENDPOINT':catalog[(n.get('verb'),n.get('path'))].append(n)
            if n['kind']=='EVENT_CONSUMER' and n.get('topic'):consumers[n['topic']].append(n)
        for n in nodes:
            if n['kind']=='HTTP_CALL':
                destinations = catalog[(n.get('verb'),n.get('path'))]
                edge_kind = 'POTENTIAL_HTTP_CALL'
            elif n['kind']=='EVENT_PUBLISH':
                destinations = consumers[n['topic']]
                edge_kind = 'POTENTIAL_EVENT_DELIVERY'
            else:
                continue
            matches = [target for target in destinations if target['repoId'] != n['repoId']]
            # A declaration and a unique implementation in the same repository
            # describe one possible endpoint. Never merge across repositories.
            if edge_kind=='POTENTIAL_HTTP_CALL' and len(matches)==2 and matches[0]['repoId']==matches[1]['repoId']:
                declarations=[t for t in matches if t.get('contract') is not None and t['status']=='DECLARED']
                implementations=[t for t in matches if t['status']!='DECLARED']
                if len(declarations)==len(implementations)==1:
                    implementations[0]['contract']=declarations[0]['contract']
                    implementations[0]['contractEvidence']=declarations[0]['evidence']
                    matches=implementations
            # A literal path or topic alone cannot establish service or broker identity.
            if len(matches)==1:add_edge(n,matches[0],edge_kind,'CANDIDATE')
            else:warnings.append({'nodeId':n['id'],'repoId':n['repoId'],'status':'AMBIGUOUS' if matches else 'UNRESOLVED','message':'Destination not uniquely established'})
        journeys=[{'id':identifier('journey',n['id']),'root':n['id'],'repoId':n['repoId'],'label':n['label'],'status':'CANDIDATE','entryKind':n['kind']} for n in nodes if n['kind'] in {'UI_ROUTE','ENDPOINT','EVENT_CONSUMER'}]
        snapshot={'mode':self.mode,'repositories':rows,'nodes':nodes,'edges':edges,'journeys':journeys,'warnings':warnings,'stats':{'parsed':parsed,'reused':reused,'repositories':len(rows),'nodes':len(nodes),'edges':len(edges),'journeys':len(journeys)},'createdAt':time.time(),'realApiExecution':False}
        snapshot['version']=identifier(rows,nodes,edges,journeys,warnings)
        with self.store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            verify(db)
            previous = db.execute("SELECT value FROM state WHERE key='snapshot'").fetchone()
            prior = json.loads(previous[0]) if previous else {}
            if (prior.get('version') != snapshot['version'] or events or self.mode != 'SYNTHETIC'
                    or not db.execute("SELECT 1 FROM sync_history LIMIT 1").fetchone()
                    or db.execute("SELECT outcome FROM sync_history ORDER BY rowid DESC LIMIT 1").fetchone()[0] == 'FAILED'):
                before = {r['id']:r for r in prior.get('repositories', [])}
                after = {r['id']:r for r in rows}
                changed = sum(before.get(i) != after.get(i) for i in before.keys() | after.keys())
                outcome = 'PARTIAL' if any(r['status'] in ('PARTIAL','UNAVAILABLE') for r in rows) else 'INDEXED'
                self.store.record(db, outcome, changed, time.time()-started)
            db.execute('DELETE FROM cache');db.executemany('INSERT INTO cache VALUES(?,?,?,?,?)',[(r,p,h,v,dump(f)) for (r,p,h,v),f in newcache.items()]);self.store.put(db,'snapshot',snapshot);db.executemany('UPDATE events SET processed=1 WHERE delivery=?',[(i,) for i in events]);pending=db.execute('SELECT 1 FROM events WHERE processed=0 LIMIT 1').fetchone();self.store.put(db,'health',{'ok':self.mode=='SYNTHETIC' or not pending,'at':time.time(),'duration':time.time()-started})
        return snapshot

def project(snapshot,grants):
    """Filter before all traversal, counts, explanations. Grant set resolved externally."""
    allowed=set(grants);nodes=[n for n in snapshot['nodes'] if n['repoId'] in allowed];ids={n['id'] for n in nodes};edges=[e for e in snapshot['edges'] if e['source'] in ids and e['target'] in ids and set(e['repoIds'])<=allowed and all(x['repoId'] in allowed for x in e['evidence'])];repos=[r for r in snapshot['repositories'] if r['id'] in allowed];journeys=[j for j in snapshot['journeys'] if j['root'] in ids]
    # Do not surface global ambiguity, version hash, counts, cache hit rates or timing in restricted projections.
    return {'mode':snapshot['mode'],'repositories':repos,'nodes':nodes,'edges':edges,'journeys':journeys,'warnings':[],'version':identifier(repos,nodes,edges,journeys),'stats':{'repositories':len(repos),'nodes':len(nodes),'edges':len(edges),'journeys':len(journeys)},'realApiExecution':False}
def traverse(view,root,direction='both',depth=2,limit=100):
    if direction not in {'incoming','outgoing','both'} or type(depth)!=int or not 0<=depth<=8 or type(limit)!=int or not 1<=limit<=500:raise ValueError('Invalid traversal bounds')
    nodes={n['id']:n for n in view['nodes']}
    if root not in nodes:raise KeyError('Entity unavailable')
    adj=defaultdict(list)
    for e in view['edges']:
        if direction!='incoming':adj[e['source']].append((e['target'],e))
        if direction!='outgoing':adj[e['target']].append((e['source'],e))
    seen={root};order=[root];found={};q=deque([(root,0)])
    while q:
        n,d=q.popleft()
        if d==depth:continue
        for t,e in adj[n]:
            if t not in seen:
                if len(seen)>=limit:continue
                seen.add(t);order.append(t);q.append((t,d+1))
            found[e['id']]=e
    return {'root':root,'nodes':[nodes[n] for n in order],'edges':list(found.values()),'playbackKind':'EXPLORATION','frames':[{'edgeId':e['id'],'source':e['source'],'target':e['target'],'kind':'EXPLORATION','status':e['status']} for e in found.values()]}
