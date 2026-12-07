import base64,json,sys,unittest,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'integrations/github'))
from github_pilot import Pilot,PilotError,Http,git_blob_sha,parse_source,app_jwt,match_candidates,route_hash
from unittest.mock import patch
COMMIT='a'*40;TREE='b'*40
SRC=b'@RestController @RequestMapping("/api") class A { @PostMapping("/signin") void login(){ } }'
BLOB=git_blob_sha(SRC)

def repo(i,name,branch='main'):
    return {'id':i,'name':name,'full_name':'demo/'+name,'owner':{'login':'demo'},'default_branch':branch,'archived':False,'language':'Java'}
class Fake:
    def __init__(self):
        self.calls=[];self.rows=[repo(1,'one','release/v1'),repo(2,'two')];self.tree=[{'path':'src/A.java','type':'blob','mode':'100644','size':len(SRC),'sha':BLOB},{'path':'private.link','type':'blob','mode':'120000','size':10,'sha':'d'*40},{'path':'submodule','type':'commit','mode':'160000','sha':'e'*40},{'path':'application.yml','type':'blob','mode':'100644','size':4,'sha':'f'*40}];self.truncated=False;self.raw=SRC;self.permissions={'contents':'read','metadata':'read'}
    def request(self,method,path,token,body=None):
        self.calls.append((method,path,token,body))
        if path=='/app/installations/123':return {'id':123,'account':{'login':'demo','type':'Organization'},'suspended_at':None}
        if method=='POST':return {'permissions':self.permissions,'token':'scope-'+str(body.get('repository_ids','all'))}
        if path.startswith('/installation/repositories'):return {'total_count':len(self.rows),'repositories':self.rows}
        if path=='/repos/demo/one':return self.rows[0]
        if path=='/repos/demo/one/commits/release%2Fv1':return {'sha':COMMIT,'commit':{'tree':{'sha':TREE}}}
        if path=='/repos/demo/one/git/trees/'+TREE+'?recursive=1':return {'sha':TREE,'truncated':self.truncated,'tree':self.tree}
        if path=='/repos/demo/one/git/blobs/'+BLOB:return {'sha':BLOB,'size':len(SRC),'encoding':'base64','content':base64.b64encode(self.raw).decode()}
        raise AssertionError(path)
class Tests(unittest.TestCase):
    def setUp(self):self.http=Fake();self.p=Pilot(self.http,'demo','123',lambda:'signed')
    def test_inventory_and_pinned_source(self):
        a=self.p.run([1]);r=a['scans'][0];self.assertEqual(len(a['inventory']),2);self.assertEqual(r['commit'],COMMIT);self.assertEqual(r['parsedCount'],1);self.assertEqual(r['sourceFiles'][0]['methods'][0]['name'],'login');self.assertTrue(r['sourceFiles'][0]['methods'][0]['endpointDetected']);self.assertEqual(r['configurationPaths'],['application.yml']);self.assertEqual(r['excludedCounts']['nonRegular'],2);self.assertNotIn('class A',json.dumps(a));self.assertNotIn('scope-',json.dumps(a));self.assertTrue(all(c[2]=='scope-[1]' for c in self.http.calls if c[1].startswith('/repos/')));self.assertEqual(sum('/git/blobs/' in c[1] for c in self.http.calls),1)
    def test_inventory_only(self):
        a=self.p.run([]);self.assertEqual(len(a['inventory']),2);self.assertEqual(a['scans'],[]);self.assertFalse(any(c[1].startswith('/repos/') for c in self.http.calls))
    def test_overprivileged_token(self):
        self.http.permissions['issues']='write';self.assertRaises(PilotError,self.p.run,[])
    def test_wrong_org(self):
        self.http.rows[0]['owner']['login']='wrong';self.assertRaises(PilotError,self.p.run,[])
    def test_unknown_id(self):self.assertRaises(PilotError,self.p.run,[3])
    def test_truncated_tree(self):self.http.truncated=True;self.assertRaises(PilotError,self.p.run,[1])
    def test_blob_tampering(self):self.http.raw=b'X'+SRC[1:];self.assertRaises(PilotError,self.p.run,[1])
    def test_unsafe_path(self):self.http.tree[0]['path']='../A.java';self.assertRaises(PilotError,self.p.run,[1])
    def test_byte_cap(self):self.assertRaises(PilotError,Pilot(self.http,'demo','123',lambda:'signed',max_bytes=1).run,[1])
    def test_duplicate_path(self):self.http.tree.append(dict(self.http.tree[0]));self.assertRaises(PilotError,self.p.run,[1])
    def test_duplicate_repo(self):self.http.rows.append(self.http.rows[0]);self.assertRaises(PilotError,self.p.run,[])
    def test_api_base_validation(self):
        for url in ('http://example.org','https://user:pass@example.org','https://example.org?token=x','https://example.org/other'):
            self.assertRaises(PilotError,Http,url)
    def test_class_route(self):self.assertEqual(parse_source(SRC.decode(),'.java')['methods'][0]['route'],'/api/signin')
    def test_dynamic_class_route_unresolved(self):self.assertIsNone(parse_source('@RequestMapping(PREFIX) class A { @PostMapping("/signin") void login(){} }','.java')['methods'][0]['route'])
    def test_candidate_resolution(self):
        report=self.p.run([1]);report['scans'].append({'id':2,'commit':'c'*40,'sourceFiles':[{'path':'ui.ts','blobSha':'d'*40,'methods':[{'name':'signIn','startLine':1,'outgoing':[{'verb':'POST','routeHash':route_hash('/api/signin'),'line':2}]}]}]})
        mapping={'serviceAliases':{'bff':[1]},'frontendTargets':{'2':'bff'}}
        result=match_candidates(report,mapping);self.assertEqual(result[0]['status'],'CANDIDATE');self.assertEqual(result[0]['targets'][0]['method'],'login')
        self.assertEqual(match_candidates(report,{})[0]['status'],'UNRESOLVED')
        report['scans'][0]['sourceFiles'].append(dict(report['scans'][0]['sourceFiles'][0],path='src/B.java'))
        self.assertEqual(match_candidates(report,mapping)[0]['status'],'AMBIGUOUS')
    def test_jwt_signature(self):
        from cryptography.hazmat.primitives.asymmetric import rsa,padding
        from cryptography.hazmat.primitives import hashes,serialization
        key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'key.pem';p.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.TraditionalOpenSSL,serialization.NoEncryption()));parts=app_jwt('123',p).split('.');sig=base64.urlsafe_b64decode(parts[2]+'='*(-len(parts[2])%4));key.public_key().verify(sig,'.'.join(parts[:2]).encode(),padding.PKCS1v15(),hashes.SHA256());claims=json.loads(base64.urlsafe_b64decode(parts[1]+'='*(-len(parts[1])%4)));self.assertEqual(claims['iss'],'123');self.assertLessEqual(claims['exp']-claims['iat'],600)
if __name__=='__main__':unittest.main()
