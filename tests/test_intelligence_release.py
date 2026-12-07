import base64
import datetime
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from v5.engine import Store,Engine,project
from v5.providers import LocalProvider
from v5.insights import explain,explore
from v5.runtime import Datadog,normalize
from v5.intelligence import ApprovedChatTransport
from v5.identity import principal
from v5.workspace import action,page


class Release(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name)
        root=self.folder/'code'
        for name,file,code in [
            ('front','ui.py','@app.get("/buy")\ndef buy(): return requests.post("https://example.test/pay")'),
            ('pay','pay.py','@app.post("/pay")\n@login_required\ndef pay():\n db.execute("INSERT INTO billing.orders VALUES (?)")\n return receipt()\ndef receipt(): pass'),
            ('db','schema.sql','CREATE TABLE billing.orders (id int);')]:
            d=root/name
            d.mkdir(parents=True)
            (d/file).write_text(code)
        self.engine=Engine(LocalProvider(root),Store(self.folder/'state'))
        self.view=self.engine.reconcile()
        self.root=next(j['root'] for j in self.view['journeys'] if j['label']=='POST /pay')

    def test_lineage_and_transitive_change(self):
        up=explore(self.view,{'repository':'local:db'})
        self.assertEqual([r['repo'] for r in up['impact']],['local:pay','local:front'])
        self.assertEqual({r['type'] for r in up['relations']},{'WRITES','CALL_SITE'})
        self.assertIn('ACCESS_CHECK',{n['kind'] for n in self.view['nodes']})
        down=explore(self.view,dict(repository='local:front',direction='downstream'))
        self.assertEqual([r['repo'] for r in down['impact']],['local:pay','local:db'])
        scoped=project(self.view,['local:front','local:db'])
        self.assertEqual(explore(scoped,{'repository':'local:db'})['impact'],[])
        with self.assertRaises(ValueError):explain(scoped,{'root':self.root})

    def test_bilingual_transport_citations_and_denials(self):
        transport=ApprovedChatTransport('https://model.invalid/chat','https://model.invalid','test','fake')
        view=project(self.view,['local:pay'])
        for lang,phrase in [('ko','결제 후보'),('en','Possible payment')]:
            def open_response(req,timeout):
                prompt=json.loads(req.data)['messages']
                evidence=json.loads(prompt[1]['content'])
                self.assertTrue(evidence['relationships'])
                for token in ['front','api_key','example.test','INSERT INTO','/buy']:
                    self.assertNotIn(token,prompt[1]['content'])
                item=dict(answer=phrase,purpose=phrase,citations=[self.root])
                return io.BytesIO(json.dumps({'choices':[{'message':{'content':json.dumps(item)}}]}).encode())
            with patch.object(transport.opener,'open',side_effect=open_response):
                out=explain(view,dict(root=self.root,language=lang),transport)
                self.assertEqual(out['mode'],'AI_GENERATED_UNVERIFIED')
                self.assertEqual(out['answer'],phrase)
            with patch.object(transport,'complete',return_value=dict(answer=phrase,purpose=phrase,citations=['denied'])):
                out=explain(view,dict(root=self.root,language=lang),transport)
                self.assertEqual(out['mode'],'DETERMINISTIC_FALLBACK')
        with patch.object(transport,'complete',side_effect=TimeoutError):
            self.assertEqual(explain(view,dict(root=self.root),transport)['mode'],'DETERMINISTIC_FALLBACK')
        self.assertEqual(explain(view,dict(root=self.root,query='xyzabc'))['citations'],[])

    def test_signed_access_token_expiry_and_revocation(self):
        key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        path=self.folder/'verify.pem'
        path.write_bytes(key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))
        cfg={'sso':dict(proxy_sha256='proxy',keys={'k':str(path)},issuer='https://auth.invalid',audience='atlas',client_id='app')}
        def sign(**kw):
            def enc(x):return base64.urlsafe_b64encode(x).decode().rstrip('=')
            claims=dict(iss='https://auth.invalid',sub='alice',aud='atlas',iat=100,exp=300,scope='atlas.read',client_id='app',jti='token')
            claims.update(kw)
            msg='.'.join(enc(json.dumps(obj).encode()) for obj in [dict(alg='RS256',kid='k',typ='at+jwt'),claims])
            return 'Bearer '+msg+'.'+enc(key.sign(msg.encode(),padding.PKCS1v15(),hashes.SHA256()))
        token=sign()
        self.assertTrue(principal(cfg,'proxy',token,200).startswith('sso:'))
        for bad in [sign(aud='other'),sign(exp=200),sign(iss='https://other'),sign(nbf=201),sign(scope='x'),token+'x',None]:
            with self.assertRaises(PermissionError):principal(cfg,'proxy',bad,200)
        with self.assertRaises(PermissionError):principal(cfg,'unknown',token,200)
        from v5.private_view import grants
        import time
        key_id=principal(cfg,'proxy',token,200)
        cfg['viewers']={key_id:dict(expires=int(time.time())+120,repositories={'north':[1,2]})}
        cfg['sources']={'north':dict(scope='github:north:123:https://api.github.com')}
        policy=self.folder/'policy.json'
        policy.write_text(json.dumps(cfg))
        now=int(time.time())
        fresh=sign(iat=now-1,exp=now+60,atlas_repositories={'north':[2,3]})
        self.assertEqual(grants(policy,'proxy',fresh)['north'][1],{'github:north:2'})
        with self.assertRaises(PermissionError):grants(policy,'proxy',sign(iat=now-1,exp=now+60,atlas_repositories={}))
        with self.assertRaises(PermissionError):grants(policy,'proxy',sign(iat=now-1,exp=now+60))
        cfg['sso']['revoked']=['token']
        with self.assertRaises(PermissionError):principal(cfg,'proxy',token,200)

    def test_datadog_query_parent_matching_and_redaction(self):
        mapping={'web':'local:front','api':'local:pay'}
        versions={r['id']:r['version'] for r in self.view['repositories']}
        provider=Datadog('datadoghq.eu','test',mapping,'fake','fake')
        def row(service,sid,parent):
            return dict(service=service,span_id=sid,parent_id=parent,trace_id='123',env='test',
                        resource_name='POST /pay' if service=='api' else 'GET /buy',
                        tags=['version:'+versions[mapping[service]]],attributes={'error':1,'customer':'secret'},
                        start_timestamp='2026-01-01T00:00:00Z',end_timestamp='2026-01-01T00:00:01Z')
        rows=[row('web','1','0'),row('api','2','1')]
        def read(req,timeout):
            self.assertEqual(req.full_url,'https://api.datadoghq.eu/api/v2/spans/events/search')
            self.assertIn('env:test',json.loads(req.data)['filter']['query'])
            return io.BytesIO(json.dumps({'data':[{'attributes':r} for r in rows]}).encode())
        with patch.object(provider.opener,'open',side_effect=read):
            run=lambda:normalize(provider,self.view,mapping,'test')
            result=run()
            self.assertEqual([f['kind'] for f in result['traces'][0]],['REQUEST','ERROR'])
            self.assertNotIn('secret',json.dumps(result))
            rows[1]['attributes']={'span.kind':'consumer'}
            self.assertEqual(run()['traces'][0][0]['kind'],'ASYNC')
            rows[1]['parent_id']='3'
            self.assertEqual(run()['unresolved'],1)
            rows[1]['parent_id']='2'
            with self.assertRaises(ValueError):run()
            rows[1]['tags']=['version:stale']
            self.assertEqual(run()['traces'],[])
            rows.append(rows[0])
            with self.assertRaises(ValueError):run()
        with self.assertRaises(ValueError):Datadog('evil.invalid','test',mapping,'k','a')

    def test_worker_crash_fencing(self):
        from v5.operations import claim,Busy,health
        store=self.engine.store
        with claim(store) as (old,_):
            with self.assertRaises(Busy):self.engine.reconcile()
            with store.connect() as db:db.execute('UPDATE writer SET deadline=0')
            with claim(store):
                with store.connect() as db:
                    with self.assertRaises(Busy):old(db)
        self.engine.reconcile()
        self.assertTrue(health(store.path)['ready'])
        store.fail()
        self.assertFalse(health(store.path)['ready'])
        self.engine.reconcile()
        self.assertTrue(health(store.path)['ready'])

    def test_bound_method_resolution(self):
        from v5.analyzers import Registry
        parser=Registry()
        for path,code,expected in [
            ('a.ts',b'class Pay { send() {} } function run(p: Pay) { p.send(); }','Pay.send'),
            ('a.py',b'class Pay:\n def send(self): pass\ndef run(p: Pay): p.send()','Pay.send'),
            ('a.java',b'class A { Pay p; void run() { p.send(); } }','Pay.send')]:
            with self.subTest(path=path):
                facts=parser.parse(path,code)['facts']
                self.assertIn(expected,[f['label'] for f in facts if f['kind']=='CALL_SITE'])

    def test_version_and_egress_boundary(self):
        body=dict(version=self.view['version'],root=self.root,operation='explain')
        with patch.object(ApprovedChatTransport,'from_environment',side_effect=AssertionError):
            self.assertEqual(action(self.view,body)['mode'],'DETERMINISTIC')
        with self.assertRaises(ValueError):action(self.view,dict(body,version='old'))
        self.assertEqual(action(self.view,dict(body,operation='runtime'))['mode'],'DISABLED')
        self.assertIn('data-restricted="true"',page(True))
