"""Controlled integration from mTLS and signed claims to graph and provider boundaries."""
import base64
import hashlib
import http.client
import io
import json
import os
import ssl
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import padding,rsa
from test_phase_readiness import issue,Sample
from v5.engine import Engine,Store
from v5.private_view import build


class ProtectedWorkspace(unittest.TestCase):
    def test_reader_to_both_providers_and_inflight_denial(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder=Path(temp.name)
        ca=issue(folder,'ca')
        proxy=issue(folder,'proxy',ca)
        server=issue(folder,'server',ca)
        key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        pub=folder/'public.pem'
        pub.write_bytes(key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))
        engine=Engine(Sample('north'),Store(folder/'db.sqlite'),mode='RESTRICTED_PILOT_METADATA')
        engine.reconcile()
        now=int(time.time())
        issuer='https://id.invalid'
        subject='sso:'+hashlib.sha256((issuer+'\0alice').encode()).hexdigest()
        cfg=dict(sso=dict(proxy_sha256=proxy[0].fingerprint(hashes.SHA256()).hex(),issuer=issuer,
                          audience='atlas',client_id='gateway',keys={'k':str(pub)}),
                 sources={'north':dict(state=str(engine.store.path),scope=engine.provider.scope,allowAI=True,
                     datadog=dict(site='datadoghq.com',environment='qa',services={'web':'github:north:1','pay':'github:north:2','hidden':'github:north:3'}))},
                 viewers={subject:dict(expires=now+300,repositories={'north':[1,2,3]})})
        policy=folder/'policy.json'
        policy.write_text(json.dumps(cfg))
        def encode(x):return base64.urlsafe_b64encode(x).decode().rstrip('=')
        claims=dict(iss=issuer,sub='alice',aud='atlas',client_id='gateway',jti='sample',scope='atlas.read',
                    iat=now,exp=now+180,atlas_repositories={'north':[1,2]})
        msg='.'.join(encode(json.dumps(x).encode()) for x in [dict(alg='RS256',kid='k',typ='at+jwt'),claims])
        auth='Bearer '+msg+'.'+encode(key.sign(msg.encode(),padding.PKCS1v15(),hashes.SHA256()))
        httpd=build(policy,server[2],server[3],ca[2],0)
        threading.Thread(target=httpd.serve_forever,daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        ctx=ssl.create_default_context(cafile=str(ca[2]))
        ctx.load_cert_chain(*proxy[2:])
        def request(body=None,token=auth):
            conn=http.client.HTTPSConnection(*httpd.server_address,context=ctx,timeout=10)
            try:
                headers={'Authorization':token,'X-Atlas-Request':'workspace','Content-Type':'application/json'}
                if body is None:conn.request('GET','/snapshot',headers=headers)
                else:conn.request('POST','/api/workspace',json.dumps(body),headers)
                res=conn.getresponse()
                return res.status,json.loads(res.read())
            finally:conn.close()
        self.assertEqual(request(token='Bearer invalid')[0],403)
        status,view=request()
        self.assertEqual(status,200)
        self.assertEqual(len(view['repositories']),2)
        self.assertNotIn('north-service-3',json.dumps(view))
        query=dict(operation='explain',root=view['journeys'][0]['root'],version=view['version'],language='ko')
        revoke=False
        def receive(_,req,timeout):
            payload=json.loads(req.data)
            if req.full_url=='https://model.invalid/chat':
                if revoke:
                    cfg['viewers'].clear()
                    policy.write_text(json.dumps(cfg))
                evidence=json.loads(payload['messages'][1]['content'])
                self.assertTrue(evidence['relationships'])
                item=dict(answer='주문 처리 후보',purpose='주문',citations=[query['root']])
                result={'choices':[{'message':{'content':json.dumps(item)}}]}
            else:
                self.assertEqual(req.full_url,'https://api.datadoghq.com/api/v2/spans/events/search')
                self.assertNotIn('hidden',payload['filter']['query'])
                result={'data':[dict(attributes=dict(env='qa',version='1',service=name,trace_id='2',
                    span_id=str(i+1),parent_id=str(i),start_timestamp='2026-10-10T00:00:00Z',
                    end_timestamp='2026-10-10T00:00:01Z',resource_name='GET /r2',attributes={'customer':'excluded'}))
                    for i,name in enumerate(['web','pay'])]}
            return io.BytesIO(json.dumps(result).encode())
        with patch.dict(os.environ,ATLAS_V5_AI_APPROVED='yes',ATLAS_V5_AI_URL='https://model.invalid/chat',
                        ATLAS_V5_AI_ORIGIN='https://model.invalid',ATLAS_V5_AI_KEY='fake',ATLAS_V5_AI_MODEL='test',
                        ATLAS_DD_APPROVED='yes',ATLAS_DD_API_KEY='fake',ATLAS_DD_APP_KEY='fake'),\
             patch('urllib.request.OpenerDirector.open',new=receive):
            self.assertEqual(request(query)[1]['answer'],'주문 처리 후보')
            result=request(dict(query,operation='runtime'))[1]
            self.assertEqual([r['kind'] for r in result['traces'][0]],['REQUEST','RESPONSE'])
            self.assertNotIn('excluded',json.dumps(result))
            revoke=True
            self.assertEqual(request(query),(403,{}))
            self.assertEqual(request(),(403,{}))
