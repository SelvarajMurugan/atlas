// Run with jsdom 26 on NODE_PATH and the local reference app on port 8766.
const assert = require('node:assert/strict');
const {JSDOM, VirtualConsole} = require('jsdom');
const base='http://127.0.0.1:8766';
const errors=[];
const vc=new VirtualConsole().on('jsdomError',e=>errors.push(e.message));
async function open(path) {
  const res=await fetch(base+path);
  assert.equal(res.status,200);
  let down=false;
  const dom=new JSDOM(await res.text(),{
    url:base+path,runScripts:'dangerously',virtualConsole:vc,
    beforeParse(w){
      w.fetch=(path,options)=>{
        const url=new URL(path,base);
        assert.equal(url.origin,base);
        return down?Promise.reject(Error('offline')):fetch(url,options);
      };
      w.matchMedia=()=>({matches:false});
      w.HTMLElement.prototype.scrollIntoView=()=>{};
    }
  });
  const w=dom.window, get=id=>w.document.getElementById(id);
  try{
    for(let i=0;i<60&&!errors.length;i++){
      if(path==='/'?get('repos').children.length:get('status').textContent!=='Checking…')break;
      await new Promise(r=>setTimeout(r,100));
    }
    assert.deepEqual(errors,[]);
    if(path==='/'){
      assert.equal(get('repos').children.length,5);
      assert.match(get('journeys').textContent,/Suggested purpose/);
      get('filter-repos').value='orders-api';
      get('filter-repos').dispatchEvent(new w.Event('input'));
      assert.equal([...get('repos').children].filter(x=>x.style.display!=='none').length,1);
      assert.equal(get('services').children.length,3);
      assert.ok(get('history').children.length);
      const choice=get('replay-choice');
      choice.value=[...choice.options].find(x=>x.text.includes('3 hops')).value;
      choice.dispatchEvent(new w.Event('change'));
      assert.equal(get('sequence').querySelectorAll('polygon').length,3);
      get('replay-next').click();
      assert.match(get('replay-current').textContent,/2 of 3/);
      get('replay-frames').querySelector('button').click();
      assert.match(get('evidence').textContent,/sha256/);
      down=true;
      await new Promise(r=>setTimeout(r,2500));
      for(const id of ['sequence','services','history','repos','evidence','replay-frames'])
        assert.equal(get(id).textContent,'',id);
      console.log('PASS: filter, inferred purpose, history, service links, three-hop SVG, step, evidence and stale data withdrawal');
    }else{
      assert.notEqual(get('status').textContent,'Checking…');
      assert.equal(get('organization').value,'atlas-sandbox');
      console.log('PASS: settings and simulated organization loaded');
    }
    assert.deepEqual(errors,[]);
  }finally{w.close()}
}
open('/').then(()=>open('/settings/sources')).catch(e=>{console.error(e);process.exitCode=1});
