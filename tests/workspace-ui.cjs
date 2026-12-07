const assert=require('node:assert/strict')
const {JSDOM,VirtualConsole}=require('jsdom')
const base='http://127.0.0.1:8766'
async function main(){
 const errors=[],vc=new VirtualConsole().on('jsdomError',e=>errors.push(e.message))
 const result=await fetch(base+'/workspace')
 assert.equal(result.status,200)
 let down=false
 const dom=new JSDOM(await result.text(),{url:base+'/workspace',runScripts:'dangerously',virtualConsole:vc,beforeParse(w){
  w.matchMedia=()=>({matches:false})
  w.fetch=(path,options)=>{
   const url=new URL(path,base)
   assert.equal(url.origin,base)
   if(down)return Promise.reject(new Error('offline'))
   return fetch(url,{...options,headers:{...options.headers,Origin:base}})
  }
 }})
 const w=dom.window,d=w.document
 const text=()=>d.body.innerText||d.getElementById('atlas').textContent
 const wait=async f=>{for(let i=0;i<140;i++){if(errors.length)throw Error(errors.join());if(f())return;await new Promise(r=>setTimeout(r,50))}throw Error(text().slice(0,650))}
 const button=name=>[...d.querySelectorAll('button')].find(b=>b.textContent===name)
 const change=(el,value)=>{el.value=value;el.dispatchEvent(new w.Event('change',{bubbles:true}))}
 try{
  await wait(()=>button('Explain'))
  assert.equal(d.querySelectorAll('.metric').length,4)
  const [role,lang]=d.querySelectorAll('select')
  for(const option of role.options){change(role,option.value);await new Promise(r=>setTimeout(r,30));assert.equal(role.value,option.value)}
  change(lang,'ko')
  await new Promise(r=>setTimeout(r,80))
  button('Explain').click()
  await wait(()=>text().includes('발견된'))
  assert.ok(d.querySelector('.answer button'))
  d.querySelector('.answer button').click()
  button('What does it use?').click()
  await wait(()=>text().includes('No resolved links')||text().includes('POTENTIAL HTTP'))
  const seq=d.querySelector('[aria-label="Sequence"]')
  assert.ok(seq.options.length>=6)
  button('Next').click()
  await wait(()=>text().includes('Step 2'))
  button('Reset').click()
  await wait(()=>text().includes('Step 1'))
  button('Play').click()
  await wait(()=>button('Pause'))
  button('Pause').click()
  down=true
  await wait(()=>text().includes('Access or inventory unavailable'))
  assert.equal(d.querySelectorAll('.metric,.answer').length,0)
  assert.deepEqual(errors,[])
  console.log('PASS · React roles, Korean answer, citations, dependency direction, step/reset/play/pause, withdrawal')
 }finally{w.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
