"""Live synthetic demo browser acceptance, no network except loopback."""
import os,sys,tempfile,subprocess,time,urllib.request,shutil,json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
def run(screenshot=None):
 with tempfile.TemporaryDirectory() as temp:
  p=Path(temp);state=p/'demo.sqlite';workspace=p/'demo-workspace';port=18766;url=f'http://127.0.0.1:{port}';proc=subprocess.Popen([sys.executable,'-m','v5.cli','demo','--state',str(state),'--port',str(port),'--interval','2'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  checks=[];errors=[];requests=[]
  try:
   end=time.time()+25
   while time.time()<end:
    try:
     with urllib.request.urlopen(url+'/snapshot',timeout=2) as r:s=json.load(r)
     break
    except OSError:time.sleep(.2)
   else:raise RuntimeError('Demo server failed to start')
   with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append(r.url));
    # Browser policy blocks direct localhost navigation here. Bridge actual HTTP responses
    # through Playwright while loading exact HTML; independently exercise HTTP endpoints.
    def read_snapshot():
     with urllib.request.urlopen(url+'/snapshot',timeout=4) as r:return json.load(r)
    page.expose_function('atlasReadSnapshot',read_snapshot)
    with urllib.request.urlopen(url+'/',timeout=4) as r:html=r.read().decode()
    page.set_content(html.replace("let r=await fetch('/snapshot',{cache:'no-store'});if(!r.ok)throw Error();data=await r.json();","data=await window.atlasReadSnapshot();"));page.get_by_text('● Reconciled',exact=True).wait_for();assert page.locator('#repos button').count()==5;assert 'Rust' in page.locator('#repos').inner_text();checks.append('Five repositories and unsupported stack visible')
    j=next(j for j in s['journeys'] if j['label']=='POST /orders');page.locator('#root').select_option(j['root']);page.locator('#direction').select_option('incoming');assert 'HTTP_CALL' in page.locator('#rows').inner_text();page.locator('#direction').select_option('outgoing');assert 'SYMBOL' in page.locator('#rows').inner_text();checks.append('Incoming/outgoing graph projections')
    page.locator('#play').click();page.wait_for_timeout(350);assert page.locator('.edge.active').count()==1;page.locator('#pause').click();page.locator('#reset').click();assert page.locator('.edge.active').count()==0;page.locator('#reduce').check();assert page.locator('body.reduce').count()==1;checks.append('Playback/pause/reset and reduced motion')
    page.locator('#role').select_option('business');assert 'customer-functionality' in page.locator('#explanation').inner_text();page.locator('#lang').select_option('ko');assert '발견된' in page.locator('#explanation').inner_text();page.locator('#lang').select_option('en');page.locator('#role').select_option('engineering');checks.append('Role and bilingual explanation controls')
    page.locator('#direction').select_option('both');assert 'sha256' in page.locator('#evidence').inner_text();checks.append('Source evidence inspector')
    if screenshot:page.screenshot(path=screenshot,full_page=False)
    new=workspace/'auto-new';new.mkdir();(new/'app.py').write_text('@app.get("/auto")\ndef auto(): pass\n');page.get_by_role('button',name='auto-new',exact=False).wait_for(timeout=15000);assert page.locator('#repos button').count()==6;page.get_by_role('button',name='GET /auto',exact=False).wait_for();checks.append('Automatic repository onboarding and journey discovery')
    (new/'app.py').write_text('@app.get("/changed")\ndef auto(): pass\n');page.get_by_role('button',name='GET /changed',exact=False).wait_for(timeout=15000);assert page.get_by_role('button',name='GET /auto',exact=False).count()==0;checks.append('Automatic source update without rescan button')
    shutil.rmtree(new);page.get_by_role('button',name='auto-new',exact=False).wait_for(state='detached',timeout=15000);assert page.locator('#repos button').count()==5;checks.append('Automatic removal and UI refresh')
    page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2');checks.append('Mobile-width layout')
    assert not errors,errors;assert not any(x.startswith(('http://','https://')) for x in requests),requests;checks.append('No external browser network requests or page errors');b.close()
  finally:
   proc.terminate();proc.wait(timeout=10)
 for c in checks:print('PASS',c)
 print(f'{len(checks)}/{len(checks)} V5 browser checks passed')
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else None)
