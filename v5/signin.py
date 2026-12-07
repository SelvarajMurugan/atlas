"""Local-only execution lab. Never accepts credentials or issues a usable login."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import secrets
import sqlite3
import threading
import time
from .providers import ROOT


def evidence(root=ROOT):
    snapshot=json.loads((root/'demo/v4-snapshot.json').read_text(encoding='utf8'))
    if snapshot['dataMode']!='SYNTHETIC' or snapshot['v4']['mode']!='SYNTHETIC_ONLY':
        raise ValueError
    sources={}
    def anchor(ev,extra=False):
        path=ev['path'].removeprefix('atlas-v4/') if extra else ev['path']
        base=root/('v4-fixtures' if extra else 'sample-repositories')
        f=base/ev['repo']/path
        if not f.resolve().is_relative_to(base.resolve()):raise ValueError
        raw=f.read_bytes()
        if sha256(raw).hexdigest()!=ev['sha256']:raise ValueError
        lines=raw.decode('utf8').splitlines()
        start,end=ev['startLine'],ev['endLine']
        if not 1<=start<=end<=len(lines):raise ValueError
        return dict(repo=ev['repo'],file=path,line=start,sha=ev['sha256'],code='\n'.join(lines[start-1:end]))
    for node in snapshot['nodes']:
        sources[node['label']]=anchor(node['evidence'])
    sources['Gateway']=anchor(snapshot['v4']['gatewayRules'][0]['evidence'],True)
    routes=[]
    for hop in snapshot['v4']['httpHops']:
        op=next(o for o in snapshot['v4']['operations'] if o['nodeId']==hop['target'])
        if op['path']!=hop['incomingPath'] or op['verb']!=hop['verb']:raise ValueError
        routes.append(dict(source=hop['sourceService'],target=hop['targetService'],path=op['path'],verb=op['verb'],
                           caller=hop['source'].split(':',1)[1],handler=op['method'],
                           responses=list(op['contract']['responses'])))
    routes.sort(key=lambda x:['web','bff','identity'].index(x['source']))
    return dict(sources=sources,routes=routes,version=snapshot['snapshotId'])


class SignInLab:
    def __init__(self,clock=time.monotonic):
        self.clock=clock
        self.lock=threading.RLock()
        self.db=sqlite3.connect(':memory:',check_same_thread=False)
        self.db.executescript("""
          CREATE TABLE accounts(id TEXT PRIMARY KEY,valid INTEGER,mfa INTEGER);
          INSERT INTO accounts VALUES ('success',1,0),('invalid',0,0),('mfa',1,1),('retry',1,0);
          CREATE TABLE challenges(id TEXT PRIMARY KEY,expires REAL,steps TEXT);
          CREATE TABLE sessions(id TEXT PRIMARY KEY,expires REAL);
          CREATE TABLE outbox(id TEXT PRIMARY KEY,delivered INTEGER DEFAULT 0);
          CREATE TABLE audit(id TEXT PRIMARY KEY);
        """)
        self.worker=ThreadPoolExecutor(max_workers=1,thread_name_prefix='sample-audit')

    def close(self):
        self.worker.shutdown(wait=True)
        self.db.close()

    def consume(self,run,inject_failure=False):
        if inject_failure:raise ConnectionError('Synthetic delivery failure')
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO audit SELECT id FROM outbox WHERE id=?',(run,))
            self.db.execute('UPDATE outbox SET delivered=1 WHERE id=?',(run,))

    def execute(self,payload):
        with self.lock:
            if not isinstance(payload,dict):raise ValueError
            scenario=payload.get('scenario')
            initial=set(payload)=={'scenario'} and scenario in ('success','invalid','mfa','retry')
            resume=set(payload)=={'challenge','decision'} and payload['decision'] in ('approve','reject','expire')
            if not initial and not resume:raise ValueError
            now=self.clock()
            with self.db:
                self.db.execute('DELETE FROM challenges WHERE expires<=?',(now,))
                self.db.execute('DELETE FROM sessions WHERE expires<=?',(now,))
                self.db.execute('DELETE FROM audit WHERE id NOT IN (SELECT id FROM sessions)')
                self.db.execute('DELETE FROM outbox WHERE delivered=1 AND id NOT IN (SELECT id FROM sessions)')
            run=secrets.token_hex(12)
            steps=[]
            def step(src,dst,kind,text,method=None):
                steps.append(dict(source=src,target=dst,kind=kind,label=text,method=method))
            def finish(outcome,code,challenge=None):
                issued=bool(self.db.execute('SELECT 1 FROM sessions WHERE id=?',(run,)).fetchone())
                count=self.db.execute('SELECT count(*) FROM audit WHERE id=?',(run,)).fetchone()[0]
                result=dict(mode='LOCAL_SIMULATION',trace=run,outcome=outcome,code=code,steps=steps,
                            session=issued,audit=count,challenge=challenge)
                return result
            if initial:
                step('Customer','Web','ACTION','Select Sign In','Sign In')
                step('Web','Gateway','REQUEST','POST /api/auth/signin','UI.signIn')
                step('Gateway','Account BFF','REQUEST','Route to the account API','Gateway')
                step('Account BFF','Identity','REQUEST','POST /internal/authenticate','IdentityClient.authenticate')
                valid,mfa=self.db.execute('SELECT valid,mfa FROM accounts WHERE id=?',(scenario,)).fetchone()
                step('Identity','Accounts DB','READ','Read the sample account','AccountRepository.findByIdentifier')
                step('Accounts DB','Identity','RESPONSE','Account record returned','accounts')
                step('Identity','Identity','CHECK','Evaluate account validity and MFA policy','IdentityService.authenticate')
                if not valid:
                    step('Identity','Account BFF','ERROR','Invalid credentials','LoginResponseFactory.invalidCredentials')
                    step('Account BFF','Web','ERROR','401 · Sign-in denied')
                    return finish('Invalid credentials',401)
                if mfa:
                    step('Identity','Web','CHALLENGE','Additional verification required','LoginResponseFactory.challengeRequired')
                    with self.db:
                        self.db.execute('INSERT INTO challenges VALUES(?,?,?)',(run,now+120,json.dumps(steps)))
                        self.db.execute('DELETE FROM challenges WHERE rowid NOT IN (SELECT rowid FROM challenges ORDER BY rowid DESC LIMIT 128)')
                    return finish('MFA required',202,run)
            else:
                run=payload['challenge']
                if not isinstance(run,str) or len(run)!=24:raise ValueError
                with self.db:
                    row=self.db.execute('SELECT steps FROM challenges WHERE id=?',(run,)).fetchone()
                    if not row:raise ValueError
                    self.db.execute('DELETE FROM challenges WHERE id=?',(run,))
                steps=json.loads(row[0])
                decision=payload['decision']
                if decision!='approve':
                    reason='MFA expired' if decision=='expire' else 'MFA rejected'
                    step('Web','Identity','ERROR',reason)
                    step('Identity','Web','ERROR','Verification stopped')
                    return finish(reason,410 if decision=='expire' else 401)
                step('Web','Identity','CHECK','Sample second factor approved')
            step('Identity','Token service','REQUEST','POST /internal/token','TokenClient.issue')
            with self.db:
                self.db.execute('INSERT INTO sessions VALUES(?,?)',(run,now+300))
                self.db.execute('INSERT INTO outbox(id) VALUES(?)',(run,))
            step('Token service','Identity','RESPONSE','Synthetic token issued','TokenService.issue')
            step('Identity','Session store','WRITE','Create a five-minute local session marker')
            step('Identity','Event queue','ASYNC','Publish demo.auth.completed','AuthEventProducer.publish')
            step('Identity','Account BFF','RESPONSE','Return successful result','LoginResponseFactory.success')
            step('Account BFF','Web','RESPONSE','200 · Signed in','UI.setAuth')
            try:
                self.worker.submit(self.consume,run,scenario=='retry').result()
            except ConnectionError:
                step('Event queue','Audit','ERROR','Injected first delivery failure')
                step('Event queue','Audit','RETRY','Retry the same event ID')
                self.worker.submit(self.consume,run).result()
                self.worker.submit(self.consume,run).result()
            step('Event queue','Audit','ASYNC','Consume the completion event','AuditConsumer.onEvent')
            step('Audit','Audit','WRITE','One audit record committed','AuditService.record')
            return finish('Signed in',200)
