import json,sys,copy,unittest,tempfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'workers'))
from atlas_resolver import Scanner,digest
from v4_engine import enrich,parse,sequence,contract_diff,gateway_match
class V4Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.s=Scanner().scan();cls.cache={}
  def cached(text,suffix):
   k=(text,suffix)
   if k not in cls.cache:cls.cache[k]=parse(text,suffix)
   return cls.cache[k]
  cls.cached=staticmethod(cached);cls.v=enrich(cls.s,parse_fn=cls.cached);cls.full={**cls.s,'v4':cls.v};cls.nodes={n['id']:n for n in cls.s['nodes']};cls.ops={o['service']:o for o in cls.v['operations']}
 def test_ui_route(self):
  r=self.v['uiRoutes'][0];self.assertEqual((r['path'],r['component'],r['componentStatus']),('/signin','SignInPage','SOURCE_MATCH'))
 def test_navigation_redux(self):
  self.assertTrue(any(x['path']=='/signin' for x in self.v['navigation']));self.assertTrue(any(x['kind']=='createAsyncThunk' for x in self.v['redux']));self.assertTrue(any(x['kind']=='dispatch' for x in self.v['redux']))
 def test_route_chain(self):
  self.assertEqual({(h['sourceService'],h['targetService'],h['verb'],h['outgoingPath'],h['incomingPath']) for h in self.v['httpHops']},{('web','bff','POST','/api/auth/signin','/api/auth/signin'),('bff','identity','POST','/internal/authenticate','/internal/authenticate'),('identity','token','POST','/internal/token','/internal/token')});self.assertEqual(next(h for h in self.v['httpHops'] if h['sourceService']=='web')['gatewayStatus'],'DECLARED_GATEWAY')
 def test_gateway_rewrite_and_ambiguity(self):
  g=gateway_match(self.v['gatewayRules'],'POST','/account/api/auth/signin','bff');self.assertEqual(len(g),1);self.assertEqual(g[0]['targetPath'],'/api/auth/signin');self.assertEqual(len(gateway_match(g+g,'POST','/account/api/auth/signin','bff')),2);self.assertFalse(gateway_match(g,'GET','/account/api/auth/signin','bff'))
 def test_duplicate_gateway_marked(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d)/'fixtures';shutil.copytree(ROOT/'v4-fixtures',root);p=root/'demo-account-web/gateway.json';o=json.loads(p.read_text());o['rules'].append(o['rules'][0]);p.write_text(json.dumps(o));v=enrich(self.s,fixture_root=root,parse_fn=self.cached);self.assertEqual(next(h for h in v['httpHops'] if h['sourceService']=='web')['gatewayStatus'],'AMBIGUOUS_GATEWAY')
 def test_contract_import_and_generation(self):
  self.assertEqual(self.ops['bff']['provenance'],'DECLARED_OPENAPI');self.assertIn('200',self.ops['bff']['contract']['responses']);self.assertEqual(self.ops['identity']['provenance'],'GENERATED_CANDIDATE');self.assertEqual(set(self.ops['identity']['contract']['responses']),{'default'});self.assertNotIn('requestBody',self.ops['identity']['contract']);self.assertIn('identifier',self.ops['identity']['dto']['parameters'][0]['schemaHint']['properties']);self.assertEqual(self.v['specs']['bff']['openapi'],'3.0.3')
 def test_remote_ref_rejection(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d)/'fixtures';shutil.copytree(ROOT/'v4-fixtures',root);p=root/'demo-account-bff/openapi.json';o=json.loads(p.read_text());o['paths']['/api/auth/signin']['post']['requestBody']={'$ref':'https://example.test/schema'};p.write_text(json.dumps(o));
   with self.assertRaises(ValueError):enrich(self.s,fixture_root=root,parse_fn=self.cached)
 def test_contract_change_from_source(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d)/'fixtures';shutil.copytree(ROOT/'v4-fixtures',root);p=root/'demo-account-bff/openapi.json';o=json.loads(p.read_text());body=o['paths']['/api/auth/signin']['post']['requestBody']['content']['application/json']['schema'];body['properties']['version']={'type':'integer'};body['required'].append('version');p.write_text(json.dumps(o));v=enrich(self.s,self.full,root,self.cached);self.assertTrue(v['hasPriorContracts']);self.assertNotEqual(v['versionId'],self.v['versionId']);self.assertEqual(v['contractChanges'][0]['kind'],'CHANGED');self.assertIn('New required request field',v['contractChanges'][0]['risks'])
 def test_diff_removed(self):self.assertEqual(contract_diff(self.v['operations'],[]) [0]['kind'],'REMOVED')
 def test_service_workspaces(self):
  self.assertEqual(len(self.v['services']),5);self.assertNotIn('audit',self.ops);self.assertNotIn('web',self.ops);identity=next(x for x in self.v['services'] if x['id']=='identity');self.assertTrue(identity['incoming']);self.assertTrue(identity['outgoing']);self.assertTrue(all(x in self.nodes for x in identity['nodes']))
 def test_db_kafka(self):
  identity=next(x for x in self.v['services'] if x['id']=='identity');audit=next(x for x in self.v['services'] if x['id']=='audit');ed={e['id']:e for e in self.s['edges']};self.assertTrue({'READS','PUBLISHES'}<={ed[i]['type'] for i in identity['dataEdges']});self.assertIn('CONSUMED_BY',{ed[i]['type'] for i in audit['dataEdges']})
 def test_sequences(self):
  target=self.ops['identity']['nodeId'];labels=lambda variant:[self.nodes[x['nodeId']]['label'] for x in sequence(self.s,target,variant) if not x['derived']];self.assertIn('TokenService.issue',labels('success'));self.assertNotIn('TokenService.issue',labels('failure'));self.assertNotIn('TokenService.issue',labels('mfa'));self.assertNotIn('AuditConsumer.onEvent',labels('success'));self.assertEqual(sequence(self.s,self.ops['token']['nodeId'],'failure'),[])
 def test_mapping(self):
  self.assertEqual({(m['sourceField'],m['targetField'],m['operation']) for m in self.v['fieldMappings']},{('email','identifier','RENAME'),('password','credential','RENAME'),(None,'clientType','ENRICH_LITERAL')});self.assertTrue(all(m['status']=='CANDIDATE' for m in self.v['fieldMappings']))
 def test_semantic_overloads(self):
  x=[m for m in self.v['semanticCalls'] if m['caller'].startswith('PolicyCaller.')];self.assertEqual(x[0]['targets'],['DemoPolicy.validate(String)']);self.assertEqual(x[0]['status'],'CANDIDATE');self.assertEqual(x[1]['status'],'AMBIGUOUS');self.assertEqual(len(x[1]['targets']),2)
 def test_servlet(self):self.assertEqual((self.v['servlets'][0]['verb'],self.v['servlets'][0]['path']),('POST','/legacy/account'))
 def test_dynamic_route_unresolved(self):
  x=parse('function r(){return <Route path={p} element={<A/>}/>;}','.tsx');self.assertEqual(x['routes'][0]['status'],'UNRESOLVED');self.assertIsNone(x['routes'][0]['path'])
 def test_comments_strings(self):
  x=parse('class A { B b; void f(){ /* b.fake(); */ String s="b.fake()"; b.real(); } }','.java');self.assertEqual([c['name'] for c in x[0]['methods'][0]['calls']],['real'])
  x=parse('function x(){/* api.get("/fake"); */ api.get("/real");}','.ts');self.assertEqual([c['path'] for c in x['apiCalls']],['/real'])
 def test_evidence(self):
  sources={**self.s['sources'],**self.v['extraSources']};count=0
  def check(x):
   nonlocal count
   if isinstance(x,dict):
    if {'repo','path','sha256','startLine','endLine'}<=x.keys():
     src=sources[x['repo']+'/'+x['path']];self.assertEqual(digest(src['text']),x['sha256']);self.assertGreaterEqual(x['startLine'],1);self.assertLessEqual(x['endLine'],len(src['text'].splitlines())+1);count+=1
    else:
     for v in x.values():check(v)
   elif isinstance(x,list):
    for v in x:check(v)
  check(self.v);self.assertGreater(count,40)
 def test_mode_no_real_execution(self):
  self.assertFalse(self.v['realApiExecution']);self.assertEqual(self.v['mode'],'SYNTHETIC_ONLY');
  with self.assertRaises(ValueError):enrich({**self.s,'dataMode':'PRIVATE'})
 def test_graph_projection_follows_change(self):
  with tempfile.TemporaryDirectory() as d:
   base=Path(d)/'repos';shutil.copytree(ROOT/'sample-repositories',base);p=base/'demo-identity-service/src/IdentityService.java';p.write_text(p.read_text().replace('private final LoginResponseFactory response;','private final LoginResponseFactory response;\n private final AddedService addedService;').replace('Token token = tokenClient.issue(account);','addedService.check();\n Token token = tokenClient.issue(account);'));(p.parent/'AddedService.java').write_text('class AddedService { void check() {} }');snap=Scanner(base).scan();v=enrich(snap,parse_fn=self.cached);service=next(s for s in v['services'] if s['id']=='identity');self.assertTrue(any('AddedService.check' in id for id in service['nodes']))
if __name__=='__main__':unittest.main()
