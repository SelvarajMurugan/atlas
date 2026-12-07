import json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'workers'))
from atlas_resolver import Scanner, parse_source, digest, atomic_json

class WorkerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scanner=Scanner();cls.data=cls.scanner.scan();cls.names={n['id']:n['label'] for n in cls.data['nodes']}
    def labels(self,variant):return [self.names[x['nodeId']] for x in self.data['variants'][variant]['steps'] if not x['derived']]
    def test_inventory(self):
        self.assertEqual(self.data['stats'],{'filesParsed':15,'filesReused':0,'files':15,'repositories':5,'nodes':22,'edges':20});self.assertEqual(self.data['warnings'],[])
    def test_reference_edges(self):
        actual={(self.names[e['source']],e['type'],self.names[e['target']]) for e in self.data['edges']}
        expected={('Sign In','BINDS','UI.handleSubmit'),('UI.handleSubmit','INVOKES','UI.signIn'),('UI.signIn','HTTP_CALL','AuthController.signIn'),('AuthController.signIn','INVOKES','AuthService.signIn'),('AuthService.signIn','INVOKES','IdentityClient.authenticate'),('IdentityClient.authenticate','HTTP_CALL','IdentityController.authenticate'),('IdentityController.authenticate','INVOKES','IdentityService.authenticate'),('IdentityService.authenticate','INVOKES','AccountRepository.findByIdentifier'),('AccountRepository.findByIdentifier','READS','accounts'),('IdentityService.authenticate','INVOKES','LoginResponseFactory.invalidCredentials'),('IdentityService.authenticate','INVOKES','LoginResponseFactory.challengeRequired'),('IdentityService.authenticate','INVOKES','TokenClient.issue'),('TokenClient.issue','HTTP_CALL','TokenController.issue'),('TokenController.issue','INVOKES','TokenService.issue'),('IdentityService.authenticate','INVOKES','AuthEventProducer.publish'),('AuthEventProducer.publish','PUBLISHES','demo.auth.completed'),('demo.auth.completed','CONSUMED_BY','AuditConsumer.onEvent'),('AuditConsumer.onEvent','INVOKES','AuditService.record'),('IdentityService.authenticate','INVOKES','LoginResponseFactory.success'),('UI.handleSubmit','INVOKES','UI.setAuth')}
        self.assertEqual(actual,expected)
    def test_success(self):
        p=self.labels('success');self.assertIn('accounts',p);self.assertIn('TokenService.issue',p);self.assertIn('demo.auth.completed',p);self.assertIn('LoginResponseFactory.success',p);self.assertEqual(p[-1],'UI.setAuth');self.assertNotIn('AuditConsumer.onEvent',p)
    def test_failure_and_mfa(self):
        for k,outcome in [('failure','LoginResponseFactory.invalidCredentials'),('mfa','LoginResponseFactory.challengeRequired')]:
            p=self.labels(k);self.assertIn(outcome,p);self.assertNotIn('TokenService.issue',p);self.assertNotIn('demo.auth.completed',p);self.assertEqual(p[-1],'UI.setAuth')
    def test_async(self):self.assertEqual(self.labels('async'),['AuthEventProducer.publish','demo.auth.completed','AuditConsumer.onEvent','AuditService.record'])
    def test_evidence(self):
        for item in self.data['nodes']+self.data['edges']:
            e=item['evidence'];s=self.data['sources'][e['repo']+'/'+e['path']]['text'];self.assertEqual(digest(s),e['sha256']);self.assertGreaterEqual(e['startLine'],1);self.assertGreaterEqual(e['endLine'],e['startLine']);self.assertLessEqual(e['endLine'],len(s.splitlines())+1)
        for e in self.data['edges']:self.assertIn(e['source'],self.names);self.assertIn(e['target'],self.names)
    def test_cached_repeat(self):
        a=self.scanner.scan();self.assertEqual(a['stats']['filesParsed'],0);self.assertEqual(a['stats']['filesReused'],15);self.assertEqual(a['snapshotId'],self.data['snapshotId']);self.assertFalse(a['delta']['addedEdges'])
    def test_cli_persistent_cache(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);cache=d/'cache.json';before=d/'before.json';after=d/'after.json'
            self.scanner.persist_cache(cache);atomic_json(before,self.data)
            subprocess.run([sys.executable,str(ROOT/'workers/atlas_resolver.py'),'--cache',str(cache),'--previous',str(before),'--output',str(after)],check=True,timeout=40)
            a=json.loads(after.read_text());self.assertEqual(a['stats']['filesParsed'],0);self.assertEqual(a['stats']['filesReused'],15);self.assertEqual(a['snapshotId'],self.data['snapshotId']);self.assertFalse(a['delta']['baseline'])
    def copy_fixture(self,dir):
        base=Path(dir)/'repos';shutil.copytree(ROOT/'sample-repositories',base);sc=Scanner(base);sc.cache=dict(self.scanner.cache);return base,sc
    def test_policy_change_revert(self):
        with tempfile.TemporaryDirectory() as d:
            base,sc=self.copy_fixture(d);before=sc.scan();root=base/'demo-identity-service/src';p=root/'IdentityService.java';original=p.read_text();policy=root/'PolicyService.java';policy.write_text('class PolicyService { public void validate(Account a) {} }\n');p.write_text(original.replace('private final LoginResponseFactory response;','private final LoginResponseFactory response;\n  private final PolicyService policyService;').replace('Token token = tokenClient.issue(account);','policyService.validate(account);\n    Token token = tokenClient.issue(account);'))
            changed=sc.scan();self.assertEqual(changed['stats']['nodes'],23);self.assertEqual(changed['stats']['edges'],21);self.assertEqual(changed['stats']['filesParsed'],2);self.assertEqual(changed['stats']['filesReused'],14);self.assertNotEqual(before['snapshotId'],changed['snapshotId']);self.assertTrue(any('PolicyService.validate' in n['id'] for n in changed['nodes']))
            p.write_text(original);policy.unlink();restored=sc.scan();self.assertEqual(before['snapshotId'],restored['snapshotId']);self.assertEqual({e['id'] for e in before['edges']},{e['id'] for e in restored['edges']})
    def test_ambiguous_route(self):
        with tempfile.TemporaryDirectory() as d:
            base,sc=self.copy_fixture(d);(base/'demo-identity-service/src/Duplicate.java').write_text('@RestController class Duplicate { @PostMapping("/internal/authenticate") public LoginResponse authenticate(LoginRequest request) {return null;} }')
            result=sc.scan();self.assertTrue(any('Unresolved HTTP_CALL' in w for w in result['warnings']));self.assertFalse(any(e['source'].endswith('IdentityClient.authenticate') and e['type']=='HTTP_CALL' for e in result['edges']))
    def test_java_comments_strings_not_calls(self):
        code='class A { private B b; void f() { // b.fake();\n String s="b.fake()"; b.real(); } }';x=parse_source(code,'.java');calls=x['methods'][0]['calls'];self.assertEqual([c['name'] for c in calls],['real'])
    def test_ts_comments_strings_not_calls(self):
        code='function signIn(){ // api.post("/fake");\n const s="api.post(\\"/fake\\")"; return api.post("/real",{}); }';x=parse_source(code,'.ts');self.assertEqual([c['argument'] for c in x['methods'][0]['calls']],['/real'])
    def test_invalid_syntax_fails(self):
        for ext,code in [('.java','class A { void x( {'),('.ts','function x( {')]:
            with self.assertRaises(RuntimeError):parse_source(code,ext)
    def test_unicode_offsets(self):
        code='// 😀\nclass A { private B b; void f(){b.real();} }';x=parse_source(code,'.java');a=x['methods'][0]['calls'][0]['offset'];self.assertTrue(code[a:].startswith('b.real()'))
    def test_runtime_label(self):self.assertEqual(self.data['runtime']['mode'],'SYNTHETIC_REPLAY');self.assertEqual(self.data['dataMode'],'SYNTHETIC')
if __name__=='__main__':unittest.main()
