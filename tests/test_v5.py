import unittest, tempfile, shutil, json, sys, hashlib, hmac, time, threading
from pathlib import Path
from dataclasses import replace
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'integrations/github'))
from v5.providers import LocalProvider,GitHubProvider,Repository,Revision,digest,classify
from v5.analyzers import Registry,py_analyze
from v5.engine import Engine,Store,project,traverse
from v5.intelligence import ExplanationEngine,ApprovedChatTransport,SyntheticTelemetry
from v5.cli import run_loop
from github_pilot import Pilot,PilotError
from test_github_pilot import Fake,COMMIT
class V5Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.base=Path(cls.tmp.name);cls.root=cls.base/'repos';shutil.copytree(ROOT/'v5/fixtures',cls.root);cls.store=Store(cls.base/'state.sqlite');cls.engine=Engine(LocalProvider(cls.root),cls.store);cls.initial=cls.engine.reconcile()
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def copied(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);root=Path(t.name)/'repos';shutil.copytree(ROOT/'v5/fixtures',root);store=Store(Path(t.name)/'db');engine=Engine(LocalProvider(root),store);return root,store,engine
 def test_inventory_language_framework(self):
  r={x['name']:x for x in self.initial['repositories']};self.assertEqual(len(r),5);self.assertIn('React',r['customer-web']['frameworks']);self.assertIn('FastAPI',r['orders-api']['frameworks']);self.assertIn('Flask',r['fulfilment-worker']['frameworks']);self.assertIn('Spring Boot',r['billing-api']['frameworks']);self.assertEqual(r['unknown-engine']['languages'],['Rust']);self.assertEqual(r['unknown-engine']['status'],'PARTIAL');self.assertEqual(r['unknown-engine']['unsupported'],1)
 def test_automatic_generic_journey(self):
  labels={j['label'] for j in self.initial['journeys']};self.assertTrue({'/orders','POST /orders','POST /fulfil','POST /billing/invoice'}<=labels);self.assertTrue(all(j['status']=='CANDIDATE' for j in self.initial['journeys']));self.assertFalse(any('signin' in j['label'].lower() for j in self.initial['journeys']))
 def test_multi_stack_edges(self):
  e=[x for x in self.initial['edges'] if x['type']=='POTENTIAL_HTTP_CALL'];self.assertEqual(len(e),3);self.assertTrue(all(x['status']=='CANDIDATE' for x in e));self.assertTrue(all(len(x['evidence'])==2 for x in e))
 def test_evidence_integrity(self):
  for n in self.initial['nodes']:
   if 'evidence' not in n:continue
   e=n['evidence'];raw=(self.root/e['repoId'].split(':',1)[1]/e['path']).read_bytes();self.assertEqual(digest(raw),e['sha256']);self.assertTrue(1<=e['line']<=len(raw.splitlines())+1)
 def test_cache_restart(self):
  s=Engine(LocalProvider(self.root),Store(self.store.path)).reconcile();self.assertEqual(s['stats']['parsed'],0);self.assertEqual(s['stats']['reused'],10);self.assertEqual(s['version'],self.initial['version'])
 def test_new_repo_change_remove(self):
  root,store,e=self.copied();a=e.reconcile();new=root/'new-service';new.mkdir();f=new/'app.py';f.write_text('@app.get("/new")\ndef new(): pass\n');b=e.reconcile();self.assertEqual(b['stats']['repositories'],6);self.assertEqual(b['stats']['parsed'],1);self.assertEqual(b['stats']['reused'],10);self.assertTrue(any(j['label']=='GET /new' for j in b['journeys']));f.write_text('@app.get("/updated")\ndef new(): pass\n');c=e.reconcile();self.assertEqual(c['stats']['parsed'],1);self.assertTrue(any(j['label']=='GET /updated' for j in c['journeys']));self.assertFalse(any(j['label']=='GET /new' for j in c['journeys']));shutil.rmtree(new);d=e.reconcile();self.assertEqual(a['version'],d['version']);self.assertNotIn('local:new-service',json.dumps(d));
  with store.connect() as db:self.assertFalse(db.execute("SELECT 1 FROM cache WHERE repo='local:new-service'").fetchone())
 def test_ambiguity_and_recovery(self):
  root,store,e=self.copied();e.reconcile();d=root/'duplicate';d.mkdir();(d/'x.py').write_text('@app.post("/orders")\ndef duplicate(): pass');s=e.reconcile();self.assertTrue(any(w['status']=='AMBIGUOUS' for w in s['warnings']));self.assertEqual(len([x for x in s['edges'] if x['type']=='POTENTIAL_HTTP_CALL']),2);shutil.rmtree(d);self.assertEqual(len([x for x in e.reconcile()['edges'] if x['type']=='POTENTIAL_HTTP_CALL']),3)
 def test_provider_failure_fails_closed(self):
  root,store,e=self.copied();e.reconcile();shutil.rmtree(root);self.assertRaises(OSError,e.reconcile);self.assertRaises(RuntimeError,store.snapshot)
 def test_per_repo_failure_no_stale_facts(self):
  root,store,e=self.copied();e.reconcile();original=e.provider.acquire
  def fail(r):
   if r.name=='orders-api':raise RuntimeError('offline')
   return original(r)
  e.provider.acquire=fail;s=e.reconcile();r=next(r for r in s['repositories'] if r['name']=='orders-api');self.assertEqual(r['status'],'UNAVAILABLE');self.assertFalse(any(n['repoId']==r['id'] and n['kind']!='REPOSITORY' for n in s['nodes']))
 def test_archived_no_active_facts(self):
  root,store,e=self.copied();e.reconcile();original=e.provider.inventory;e.provider.inventory=lambda:[replace(r,archived=True) if r.name=='orders-api' else r for r in original()];s=e.reconcile();self.assertEqual(next(r for r in s['repositories'] if r['name']=='orders-api')['status'],'ARCHIVED');self.assertFalse(any(j['repoId']=='local:orders-api' for j in s['journeys']))
 def test_secret_files_excluded(self):
  root,_,e=self.copied()
  (root/'orders-api'/'secret.py').write_text('TOP_SECRET="never"',encoding='utf-8')
  snapshot=json.dumps(e.reconcile())
  self.assertNotIn('secret.py',snapshot)
  self.assertNotIn('TOP_SECRET',snapshot)
 def test_symlink_excluded(self):
  root,_,e=self.copied()
  target=root.parent/'outside.py'
  target.write_text('@app.get("/outside")\ndef outside(): pass\n',encoding='utf-8')
  try:
   (root/'orders-api'/'link.py').symlink_to(target)
  except OSError as error:
   if getattr(error,'winerror',None)==1314:
    self.skipTest('Windows account cannot create symlinks')
   raise
  snapshot=json.dumps(e.reconcile())
  self.assertNotIn('link.py',snapshot)
  self.assertNotIn('GET /outside',snapshot)
 def test_malformed_syntax_retry(self):
  root,store,e=self.copied();p=root/'orders-api'/'broken.py';p.write_text('def invalid(');s=e.reconcile();self.assertEqual(next(r for r in s['repositories'] if r['name']=='orders-api')['failed'],1);self.assertGreaterEqual(e.reconcile()['stats']['parsed'],1);p.write_text('def valid(): pass');self.assertEqual(next(r for r in e.reconcile()['repositories'] if r['name']=='orders-api')['failed'],0)
 def test_python_comments_and_dynamic(self):
  a=py_analyze('def a():\n  # requests.post("/fake")\n  x="requests.post(\\"/fake\\")"\n  return requests.post(target)\n','.py');self.assertFalse(any('fake' in x['label'] for x in a));self.assertTrue(any(x['status']=='UNRESOLVED' for x in a if 'status' in x))
 def test_approved_grants(self):
  v=project(self.initial,['local:orders-api']);self.assertEqual(len(v['repositories']),1);self.assertTrue(all(n['repoId']=='local:orders-api' for n in v['nodes']));self.assertTrue(all(e['repoIds']==['local:orders-api'] for e in v['edges']));self.assertNotIn('customer-web',json.dumps(v));self.assertNotIn('fulfilment-worker',json.dumps(v));self.assertNotIn('billing-api',json.dumps(v));self.assertFalse(v['warnings']);self.assertEqual(project(self.initial,[])['nodes'],[])
 def test_incoming_outgoing(self):
  e=next(e for e in self.initial['edges'] if e['type']=='POTENTIAL_HTTP_CALL');i=traverse(self.initial,e['target'],'incoming',1);o=traverse(self.initial,e['source'],'outgoing',1);self.assertIn(e['source'],[n['id'] for n in i['nodes']]);self.assertIn(e['target'],[n['id'] for n in o['nodes']]);self.assertEqual(o['playbackKind'],'EXPLORATION');self.assertTrue(o['frames']);self.assertRaises(ValueError,traverse,self.initial,e['source'],'both',99);self.assertRaises(KeyError,traverse,project(self.initial,[]),e['source'])
 def test_webhook_signature_dedup(self):
  root,store,e=self.copied();e.reconcile();raw=b'{"installation":{"id":1}}';secret=b'synthetic';sig='sha256='+hmac.new(secret,raw,hashlib.sha256).hexdigest();self.assertRaises(ValueError,store.webhook,raw,'bad','d','push',secret,1);self.assertRaises(ValueError,store.webhook,raw,sig,'d','push',secret,2);self.assertEqual(store.webhook(raw,sig,'d','push',secret,1),'QUEUED');self.assertEqual(store.webhook(raw,sig,'d','push',secret,1),'DUPLICATE');self.assertTrue(store.dirty());e.reconcile();self.assertFalse(store.dirty())
 def test_webhook_event_loop(self):
  root,store,e=self.copied();e.reconcile();stop=threading.Event();th=threading.Thread(target=run_loop,args=(e,60,stop));th.start()
  try:
   time.sleep(1);new=root/'new';new.mkdir();(new/'x.py').write_text('def x(): pass');raw=b'{"installation":{"id":1}}';sig='sha256='+hmac.new(b'secret',raw,hashlib.sha256).hexdigest();store.webhook(raw,sig,'new-event','repository',b'secret',1);end=time.monotonic()+10
   while time.monotonic()<end and store.snapshot()['stats']['repositories']!=6:time.sleep(.1)
   self.assertEqual(store.snapshot()['stats']['repositories'],6);self.assertFalse(store.dirty())
  finally:stop.set();th.join(15)
 def test_ai_bilingual_and_grants(self):
  v=project(self.initial,['local:orders-api']);n=v['journeys'][0]['root'];a=ExplanationEngine();self.assertIn('발견된',a.explain(v,[n],'business','ko')['answer']);self.assertEqual(a.explain(v,[n])['mode'],'DETERMINISTIC');self.assertRaises(KeyError,a.explain,v,['not-allowed'])
 def test_model_adapter_and_citations(self):
  view=project(self.initial,['local:orders-api']);n=view['journeys'][0]['root'];calls=[]
  class Model:
   def complete(self,m):calls.append(m);return {'answer':'Candidate only','citations':[n]}
  a=ExplanationEngine(Model()).explain(view,[n],'director','ko');self.assertEqual(a['mode'],'AI_GENERATED_UNVERIFIED');self.assertEqual(a['citations'],[n]);self.assertNotIn('fulfilment-worker',json.dumps(calls));self.assertIn('Korean',json.dumps(calls));self.assertNotIn('sha256',json.dumps(calls))
  class Bad:
   def complete(self,m):return {'answer':'wrong','citations':['unknown']}
  self.assertEqual(ExplanationEngine(Bad()).explain(view,[n])['mode'],'DETERMINISTIC')
 def test_model_url_allowlist(self):
  for u in ('http://gateway.test/chat','https://evil.test/chat','https://gateway.test/chat?key=x','https://u:p@gateway.test/chat'):
   self.assertRaises(ValueError,ApprovedChatTransport,u,'https://gateway.test','model','key')
 def test_github_adapter_commit_and_automatic_inventory(self):
  f=Fake();f.rows=f.rows[:1];p=Pilot(f,'demo','123',lambda:'signed');g=GitHubProvider(p);r=g.inventory()[0];v=g.acquire(r);self.assertEqual(v.version,COMMIT);self.assertEqual(v.version_kind,'GIT_COMMIT');self.assertIn('src/A.java',v.files);self.assertTrue(all(x[2]=='scope-[1]' for x in f.calls if x[1].startswith('/repos/')));self.assertEqual(r.id,'github:demo:1');f.truncated=True;self.assertRaises(PilotError,g.acquire,r)
 def test_github_blob_tampering(self):
  f=Fake();f.rows=f.rows[:1];g=GitHubProvider(Pilot(f,'demo','123',lambda:'signed'));r=g.inventory()[0];f.raw=b'X'+f.raw[1:];self.assertRaises(PilotError,g.acquire,r)
 def test_restricted_scope_and_revocation_event(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);store=Store(Path(t.name)/'db');f=Fake();f.rows=f.rows[:1];g=GitHubProvider(Pilot(f,'demo','123',lambda:'signed'));e=Engine(g,store,mode='RESTRICTED_PILOT_METADATA');s=e.reconcile();self.assertEqual(len(s['repositories']),1);raw=b'{"installation":{"id":123}}';sig='sha256='+hmac.new(b'k',raw,hashlib.sha256).hexdigest();store.webhook(raw,sig,'remove','installation_repositories',b'k',123);self.assertRaises(RuntimeError,store.snapshot);f.rows=[];s=e.reconcile();self.assertEqual(s['nodes'],[]);self.assertEqual(store.snapshot()['repositories'],[]);self.assertRaises(ValueError,Engine,g,store)
 def test_telemetry_and_real_execution_disabled(self):
  self.assertFalse(self.initial['realApiExecution']);self.assertEqual(SyntheticTelemetry([{'spanId':'x'}]).observations()[0]['mode'],'SYNTHETIC_REPLAY')
if __name__=='__main__':unittest.main()
