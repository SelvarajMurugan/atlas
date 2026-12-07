import argparse, json, os, shutil, sys, threading, time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs
from .providers import LocalProvider,GitHubProvider,ROOT
from .engine import Store,Engine,dump,project
from .intelligence import ExplanationEngine,ApprovedChatTransport
from .source_connections import SourceConnections
from .public_github import PublicLookupError, public_repositories
from .flows import describe
from .workspace import action,page as workspace_page
from .execution import SyntheticExecution
from .signin import SignInLab,evidence as signin_evidence

def demo_page(path, active, theme):
    links = (
        ('/', 'Repository Intelligence'),
        ('/workspace', 'Intelligence workspace'),
        ('/samsung-account', 'Samsung Account'),
        ('/sign-in', 'Sign In & API Explorer'),
        ('/settings/sources', 'Settings'),
    )
    navigation = ''.join(
        f'<a href="{url}"' + (' aria-current="page"' if url == active else '') + f'>{label}</a>'
        for url, label in links
    )
    brand = """
    <a class="atlas-brand" href="/">
      <svg class="atlas-logo" aria-hidden="true" viewBox="0 0 48 48">
        <rect width="48" height="48" rx="12" fill="#263c70"/>
        <path d="M12 34 24 13l12 21M17 27h14" fill="none" stroke="#edf2ff"
              stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="24" cy="13" r="3.5" fill="#b6c6ff"/>
        <circle cx="12" cy="34" r="3" fill="#84e4cb"/>
        <circle cx="36" cy="34" r="3" fill="#84e4cb"/>
      </svg>
      <span>Engineering Atlas</span>
    </a>
    """
    note = (
        '<p class="atlas-view-note">Samsung Account sample snapshot · Local API simulation</p>'
        if active == '/sign-in' else ''
    )
    html = path.read_text(encoding='utf-8')
    if active=='/':
        html=html.replace('<h1>Repository Intelligence</h1>','<h1>Repository Intelligence</h1><a href="/workspace#journeys">Start here · Explore an organization and its journeys →</a>')
    help_text={
        'Repository inventory':'Select an indexed repository to see its files and analysis coverage.',
        'Candidate journeys':'These routes and event consumers are candidate starting points. Verify them against source and traces.',
        'Source hierarchy':'Provider, organization, repository, file and selected entity.',
        'Relationship explorer':'Choose direction and depth, then select a node or play the visible relationships.',
        'Service architecture':'These cross-repository links are inferred from matching code evidence.',
        'Execution scenarios':'Compare illustrative samples with inferred source paths.',
        'Public GitHub repositories':'Anonymous search returns public metadata only. No private code is fetched.',
        'Private repository access':'Use an approved GitHub App and corporate identity. Never paste an access token here.',
        'Simulated GitHub installation':'Select bundled sample repositories to see scope changes safely.',
        'Connection status':'Review the last scan and repository scope before opening the workspace.'
    }
    for label,tip in help_text.items():
        html=html.replace('>'+label+'</h2>', '>'+label+' <span tabindex="0" title="'+tip+'" aria-label="'+tip+'">ⓘ</span></h2>')
    page_class = {'/sign-in': 'atlas-sign-in', '/settings/sources': 'atlas-settings'}.get(
        active, 'atlas-intelligence'
    )
    html = html.replace('</head>', f'<style>{theme}</style></head>', 1)
    html = html.replace(
        '<body>', f'<body class="{page_class}"><div class="atlas-bar">{brand}'
        f'<nav class="atlas-navigation" aria-label="Atlas views">{navigation}</nav></div>{note}', 1
    )
    return html.encode('utf-8')

def run_loop(engine,interval,stop):
    last=0
    while not stop.is_set():
        if time.monotonic()-last>=interval or engine.store.dirty():
            try:engine.reconcile()
            except Exception:
                # Avoid retry storm; the next periodic pass will recover.
                last=time.monotonic();stop.wait(interval);continue
            last=time.monotonic()
        stop.wait(min(0.5,interval))
def serve_demo(engine,workspace,port,interval):
    if engine.mode!='SYNTHETIC':raise ValueError('Private UI prohibited')
    theme = (ROOT/'v5/atlas-theme.css').read_text(encoding='utf-8')
    pages = {
        '/sample/orders': (ROOT/'v5/sample-orders.html').read_bytes(),
        '/': demo_page(ROOT/'v5/viewer.html', '/', theme),
        '/sign-in': demo_page(ROOT/'demo/v4-offline.html', '/sign-in', theme),
        '/settings/sources': demo_page(ROOT/'v5/source-settings.html', '/settings/sources', theme),
    }
    source_state = engine.store.path.with_name(engine.store.path.stem + '-sources.sqlite')
    sources = SourceConnections(source_state, ROOT/'v5/fixtures')
    lab=SignInLab()
    execution = SyntheticExecution(ROOT/'v5/fixtures')
    engine.reconcile();stop=threading.Event();thread=threading.Thread(target=run_loop,args=(engine,interval,stop),daemon=True);thread.start()
    source_thread = threading.Thread(target=run_loop, args=(sources.engine, max(interval,15), stop), daemon=True)
    source_thread.start()
    class Handler(BaseHTTPRequestHandler):
        def parse_request(self):
            if not super().parse_request():
                return False
            if self.headers.get('Host') not in {f'localhost:{port}', f'127.0.0.1:{port}'}:
                self.send_error(403)
                return False
            return True

        def do_GET(self):
            path, _, query = self.path.partition('?')
            if path == '/api/public/github/repositories':
                try:
                    if len(query) > 256:
                        raise ValueError
                    args = parse_qs(query, strict_parsing=True, max_num_fields=2)
                    if set(args) - {'organization', 'page'} or any(len(v) != 1 for v in args.values()):
                        raise ValueError
                    result = public_repositories(args.get('organization', [''])[0], args.get('page', ['1'])[0])
                except ValueError:
                    self.send_json(400, {'error': 'Enter a GitHub organization and a valid page.'})
                except PublicLookupError as error:
                    self.send_json(error.status, {'error': str(error)})
                else:
                    self.send_json(200, result)
                return
            if path=='/api/demo/signin':
                try:self.send_json(200,signin_evidence())
                except (KeyError,ValueError,OSError,TypeError,StopIteration):
                    self.send_json(503,{'error':'Sample source verification failed.'})
                return
            if path in ('/workspace','/samsung-account'):
                self.send_data(200,'text/html; charset=utf-8',workspace_page().encode())
                return
            if path in pages:
                data=pages[path];typ='text/html; charset=utf-8'
            elif self.path=='/snapshot':
                try:snapshot=engine.store.snapshot()
                except RuntimeError:self.send_error(503);return
                self.send_json(200, {**describe(snapshot), 'history': (engine.store if self.path == '/snapshot' else sources.store).history(), 'syntheticScenarios': execution.scenarios(snapshot)})
                return
            elif self.path == '/api/demo/source-connection':
                self.send_json(200, sources.status())
                return
            elif self.path == '/api/demo/installation-snapshot':
                try:
                    with sources.store.lock:
                        snapshot = sources.store.snapshot()
                except RuntimeError:
                    self.send_json(503, {'error': 'The simulated installation inventory is unavailable.'})
                    return
                self.send_json(200, {**describe(snapshot), 'history': (engine.store if self.path == '/snapshot' else sources.store).history(), 'syntheticScenarios': execution.scenarios(snapshot)})
                return
            else:self.send_error(404);return
            self.send_data(200, typ, data)

        def do_POST(self):
            if self.path not in ('/api/demo/source-connection','/api/workspace','/api/demo/signin'):
                self.send_error(404)
                return
            allowed_origins = {f'http://{host}:{port}' for host in ('127.0.0.1', 'localhost')}
            if self.headers.get('Origin') not in allowed_origins:
                self.send_json(403, {'error': 'Use the local Atlas settings page.'})
                return
            if self.headers.get_content_type() != 'application/json':
                self.send_json(415, {'error': 'Expected JSON.'})
                return
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if not 0 < size <= 4096:
                    raise ValueError
                payload = json.loads(self.rfile.read(size))
            except (ValueError, RecursionError):
                self.send_json(400, {'error': 'Invalid request body.'})
                return
            try:
                if self.path=='/api/demo/signin':
                    try:
                        snapshot=signin_evidence()
                        if not isinstance(payload,dict) or payload.pop('version',None)!=snapshot['version']:raise ValueError
                        result=lab.execute(payload)
                    except (ValueError,TypeError,KeyError,OSError,StopIteration):
                        self.send_json(409,{'error':'Sample changed or challenge invalid. Start a new run.'})
                        return
                    self.send_json(200,result)
                    return
                if self.path=='/api/workspace':
                    if not isinstance(payload,dict):raise ValueError('Invalid request')
                    store=sources.store if payload.get('installation') is True else engine.store
                    try:
                        snapshot=store.snapshot()
                        result=action(snapshot,payload)
                        if snapshot['version']!=store.snapshot()['version']:raise ValueError
                    except (KeyError,TypeError,ValueError,RuntimeError):
                        self.send_json(409,{'error':'Refresh the authorized view.'})
                        return
                    self.send_json(200,result)
                    return
                status = sources.update(payload)
            except ValueError as error:
                self.send_json(400, {'error': str(error)})
                return
            self.send_json(200, status)

        def send_json(self, status, value):
            self.send_data(status, 'application/json; charset=utf-8', dump(value).encode())

        def send_data(self, status, content_type, data):
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src data:; base-uri 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(data)
        def log_message(self,*a):pass
    httpd=ThreadingHTTPServer(('127.0.0.1',port),Handler);print(f'Synthetic demo http://127.0.0.1:{port}; editable synthetic workspace {workspace}',flush=True)
    try:httpd.serve_forever()
    except KeyboardInterrupt:pass
    finally:stop.set();httpd.server_close();thread.join(timeout=5);source_thread.join(timeout=5);lab.close()
def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description='Engineering Atlas standalone reference foundation');p.add_argument('mode',choices=['demo','once','watch','github','github-watch','webhook']);p.add_argument('--root',type=Path,default=ROOT/'v5/fixtures');p.add_argument('--state',type=Path,required=True);p.add_argument('--interval',type=float,default=15);p.add_argument('--port',type=int,default=8766);p.add_argument('--acknowledge-restricted-pilot',action='store_true');p.add_argument('--output',type=Path);p.add_argument('--explain',action='store_true');p.add_argument('--language',choices=['en','ko'],default='en');p.add_argument('--body',type=Path);p.add_argument('--signature');p.add_argument('--delivery');p.add_argument('--event')
    scope = p.add_mutually_exclusive_group()
    scope.add_argument('--repository-id', type=int, action='append', help='Approved repository ID; repeat to select several')
    scope.add_argument('--all-authorized-repositories', action='store_true', help='Explicitly select the entire installation scope')
    a = p.parse_args()
    if a.interval<1 or a.interval>86400:p.error('interval must be 1–86400 seconds')
    if not a.mode.startswith('github') and (a.repository_id or a.all_authorized_repositories):
        p.error('Repository scope options require github or github-watch')
    mode='SYNTHETIC'
    if a.mode=='webhook':
        if not a.state.is_file():p.error('Initialize restricted state first')
        store=Store(a.state)
        if store.read('mode')!='RESTRICTED_PILOT_METADATA':p.error('Webhook bridge requires restricted state')
        installation=os.environ['ATLAS_GITHUB_INSTALLATION_ID'];secret=os.environ['ATLAS_V5_WEBHOOK_SECRET'].encode()
        scope=store.read('scope','')
        if not isinstance(scope,str) or not scope.startswith('github:'+os.environ['ATLAS_GITHUB_ORG'].casefold()+':'+installation+':'):p.error('Installation does not match state')
        if a.body:
            with a.body.open('rb') as f:raw=f.read(1000001)
        else:raw=sys.stdin.buffer.read(1000001)
        print(store.webhook(raw,a.signature,a.delivery,a.event,secret,installation));return
    if a.mode.startswith('github'):
        if not a.acknowledge_restricted_pilot:p.error('Approved restricted pilot acknowledgement required')
        if not a.repository_id and not a.all_authorized_repositories:
            p.error('Specify approved --repository-id values or explicitly select --all-authorized-repositories')
        if a.repository_id and (any(value <= 0 for value in a.repository_id)
                                or len(a.repository_id) != len(set(a.repository_id))):
            p.error('Repository IDs must be positive and distinct')
        if a.interval<60 and a.mode=='github-watch':p.error('GitHub interval at least 60 seconds; use 300 recommended')
        sys.path.insert(0,str(ROOT/'integrations/github'));from github_pilot import Pilot,Http,app_jwt
        org,app,installation,key=(os.environ[k] for k in ('ATLAS_GITHUB_ORG','ATLAS_GITHUB_APP_ID','ATLAS_GITHUB_INSTALLATION_ID','ATLAS_GITHUB_PRIVATE_KEY_FILE'))
        pilot = Pilot(Http(os.getenv('ATLAS_GITHUB_API_BASE','https://api.github.com')),org,installation,lambda:app_jwt(app,key))
        provider = GitHubProvider(pilot, a.repository_id)
        mode='RESTRICTED_PILOT_METADATA'
    elif a.mode=='demo':
        workspace=a.state.parent/(a.state.stem+'-workspace');a.state.parent.mkdir(parents=True,exist_ok=True)
        if not workspace.exists():shutil.copytree(ROOT/'v5/fixtures',workspace)
        # Only bundled synthetic workspace; never accepts --root for demo.
        provider=LocalProvider(workspace)
    else:provider=LocalProvider(a.root)
    engine=Engine(provider,Store(a.state),mode=mode)
    if a.mode=='demo':return serve_demo(engine,workspace,a.port,a.interval)
    if a.mode in {'watch','github-watch'}:
        stop=threading.Event()
        try:run_loop(engine,a.interval,stop)
        except KeyboardInterrupt:stop.set()
        return
    snap=engine.reconcile()
    if mode!='SYNTHETIC':snap=engine.store.snapshot()
    if a.explain:
        # Operator CLI only; approved model optional; default no network. No arbitrary raw input.
        transport = ApprovedChatTransport.from_environment() if mode == 'SYNTHETIC' else None
        view=project(snap,[r['id'] for r in snap['repositories']]);ids=[j['root'] for j in view['journeys']][:10];snap['explanation']=ExplanationEngine(transport).explain(view,ids,'business',a.language)
    if a.output:
        with a.output.open('x',encoding='utf-8') as f:f.write(dump(snap))
    print(json.dumps(snap['stats']))
if __name__=='__main__':
    try:main()
    except (ValueError,RuntimeError,KeyError,OSError) as e:print('Atlas V5 operation failed: '+type(e).__name__,file=sys.stderr);sys.exit(1)
