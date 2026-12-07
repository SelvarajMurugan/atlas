import datetime as dt
import http.client
import ipaddress
import json
from pathlib import Path
import ssl
import tempfile
import threading
import time
import unittest

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from v5.engine import Engine, Store, project
from v5.providers import Repository, Revision
from v5.flows import describe
from v5.private_view import build


class Sample:
    def __init__(self, org, count=3):
        self.org, self.count = org, count
        self.scope = f'github:{org}:123:https://api.github.test'

    def inventory(self):
        return [Repository(f'github:{self.org}:{i}', f'{self.org}-service-{i}', provider='github')
                for i in range(1, self.count+1)]

    def acquire(self, repo):
        i = int(repo.id.split(':')[-1])
        code = f'@app.get("/r{i}")\ndef run(): return requests.get("https://test/r{i+1}")'
        return Revision(repo, '1', {'app.py': code.encode(), 'tables.sql': b"-- CREATE TABLE secret (\nCREATE TABLE sales.orders (id int)"})


def issue(folder, name, issuer=None):
    key = ec.generate_private_key(ec.SECP256R1())
    subject = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, name)])
    now = dt.datetime.now(dt.timezone.utc)
    issuer_name, signer = (issuer[0].subject, issuer[1]) if issuer else (subject, key)
    builder = (x509.CertificateBuilder().subject_name(subject).issuer_name(issuer_name)
               .public_key(key.public_key()).serial_number(x509.random_serial_number())
               .not_valid_before(now-dt.timedelta(minutes=1)).not_valid_after(now+dt.timedelta(hours=1))
               .add_extension(x509.BasicConstraints(ca=not issuer, path_length=None), critical=True))
    if name == 'server':
        builder = builder.add_extension(x509.SubjectAlternativeName(
            [x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]), critical=False)
    cert = builder.sign(signer, hashes.SHA256())
    pem, private = folder/(name+'.pem'), folder/(name+'.key')
    pem.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    private.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                         serialization.NoEncryption()))
    return cert, key, pem, private


class Readiness(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def scan(self, org, count=3):
        engine = Engine(Sample(org, count), Store(self.folder/(org+'.sqlite')), mode='RESTRICTED_PILOT_METADATA')
        engine.reconcile()
        return engine

    def test_generated_paths_database_and_scope(self):
        engine = self.scan('north')
        snapshot = engine.store.snapshot()
        view = describe(snapshot)
        self.assertEqual([len(p['frames']) for p in view['candidatePaths']], [2,1])
        self.assertEqual({n['label'] for n in view['nodes'] if n['kind']=='DATA_RESOURCE'}, {'sales.orders'})
        filtered = describe(project(snapshot, ['github:north:1','github:north:3']))
        self.assertFalse(filtered['architecture'] or filtered['candidatePaths'])
        engine.provider.count = 4
        engine.reconcile()
        self.assertEqual(engine.store.history()[0]['changed'], 1)
        engine.provider.count = 1
        engine.reconcile()
        self.assertFalse(describe(engine.store.snapshot())['candidatePaths'])
        self.assertEqual(engine.store.history()[0]['changed'], 3)

    def test_loopback_certificate_isolation_switch_revocation_and_freshness(self):
        ca = issue(self.folder,'ca')
        server = issue(self.folder,'server',ca)
        alice, bob = [issue(self.folder,n,ca) for n in ('alice','bob')]
        policy = self.folder/'grants.json'
        engines = {org:self.scan(org) for org in ('north','south')}
        expiry = int(time.time())+300
        a,b = [c[0].fingerprint(hashes.SHA256()).hex() for c in (alice,bob)]
        config = {'sources':{org:{'state':str(e.store.path),'scope':e.provider.scope} for org,e in engines.items()},
                  'viewers':{a:{'expires':expiry,'repositories':{'north':[1,2],'south':[3]}},
                             b:{'expires':expiry,'repositories':{'north':[3]}}}}
        def save():
            policy.write_text(json.dumps(config))
        save()
        httpd = build(policy, server[2], server[3], ca[2], 0)
        thread = threading.Thread(target=httpd.serve_forever,daemon=True)
        thread.start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)

        def get(client, path='/snapshot', body=None, authorization=None):
            ctx = ssl.create_default_context(cafile=str(ca[2]))
            if client:
                ctx.load_cert_chain(*client[2:])
            conn = http.client.HTTPSConnection(*httpd.server_address, context=ctx, timeout=4)
            try:
                headers={}
                if authorization:headers['Authorization']=authorization
                if body is not None:
                    headers.update({'Content-Type':'application/json','X-Atlas-Request':'workspace'})
                    conn.request('POST',path,json.dumps(body),headers)
                else:conn.request('GET',path,headers=headers)
                r = conn.getresponse()
                self.assertEqual(r.getheader('Cache-Control'),'no-store')
                return r.status, r.read().decode()
            finally:
                conn.close()
        with self.assertRaises((OSError,http.client.HTTPException)):
            get(None)
        self.assertIn('data-restricted="true"',get(alice,'/')[1])
        self.assertEqual(json.loads(get(bob,'/organizations')[1]),['north'])
        self.assertEqual(get(bob,'/snapshot?org=south')[0],403)
        self.assertEqual(get(alice,'/snapshot?org=south')[0],200)
        self.assertNotIn('north-service-3',get(alice)[1])
        self.assertEqual(len(json.loads(get(alice)[1])['architecture']),1)
        self.assertNotIn('north-service-1',get(bob)[1])
        self.assertIn('data-restricted="true"',get(alice,'/workspace')[1])
        alice_view=json.loads(get(alice)[1])
        body=dict(operation='explain',root=alice_view['journeys'][0]['root'],version=alice_view['version'])
        self.assertEqual(get(alice,'/api/workspace',body)[0],200)
        self.assertEqual(get(bob,'/api/workspace',body)[0],403)
        self.assertEqual(get(alice,'/api/workspace',dict(body,operation='impact',repository='github:north:3'))[0],403)
        config['viewers'][a]['repositories']['north'] = [2]
        save()
        self.assertFalse(json.loads(get(alice)[1])['architecture'])
        self.assertEqual(get(alice,'/api/workspace',body)[0],403)
        config['viewers'][a]['expires'] = 1
        save()
        self.assertEqual(get(alice)[0],403)
        store = engines['north'].store
        with store.connect() as db:
            store.put(db,'health',{'at':time.time()-901,'ok':True})
        self.assertEqual(get(bob)[0],403)
        engines['north'].reconcile()
        config['sources']['north']['scope'] += ':selected=1'
        save()
        self.assertEqual(get(bob)[0],403)
        policy.write_text('{}')
        self.assertEqual(get(bob)[0],403)

    def test_incremental_load(self):
        start = time.monotonic()
        engine = self.scan('load',250)
        cold = time.monotonic()-start
        start = time.monotonic()
        snap = engine.reconcile()
        warm = time.monotonic()-start
        self.assertEqual(snap['stats']['reused'],500)
        self.assertEqual(len(describe(snap)['architecture']),249)
        print(f'250 synthetic repos / 500 files, cold {cold:.3f}s, repeat {warm:.3f}s, all facts reused')
