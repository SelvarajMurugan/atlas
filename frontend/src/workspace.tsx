import SamsungAccount from './SamsungAccount'
import JourneyGuide,{Help,type GuideData} from './JourneyGuide'
import React,{useEffect,useState,useRef} from 'react'
import {createRoot} from 'react-dom/client'

type Entity={id:string,kind:string,label:string,repoId:string,evidence?:{path:string,line:number,revision:string}}
type Frame={start?:string,end?:string,kind:string,label:string,ms?:number}
type Scenario={title:string,frames:Frame[]}
type Repo={id:string,name:string,status:string,languages:string[],frameworks:string[]}
type Snapshot=GuideData & {createdAt?:number,organization?:string,version:string,repositories:Repo[],nodes:Entity[],journeys:{root:string,label:string}[],architecture:unknown[],candidatePaths:Scenario[],syntheticScenarios?:Scenario[]}
type Analysis={impact:{repo:string,via:string,kind:string,depth:number,source:string}[],relations:{evidenceId?:string,source:string,target:string,type:string,label:string,caller:string,destination:string}[],limited:boolean,unresolved:unknown[]}
type Answer={answer:string,purpose?:string,mode:string,citations:string[]}
type Runtime={signin?:{status:string,matchedTraces:number,matchedHops:number,expected:number},mode:string,traces:Frame[][],partial?:boolean,unresolved?:number}
const restricted=document.body.dataset.restricted==='true'
const params=new URLSearchParams(location.search)
const installation=!restricted&&params.get('source')==='installation'
const org=params.get('org')
const suffix=restricted&&org?'?org='+encodeURIComponent(org):''
const home='/'+(installation?'?source=installation':suffix)
const roles={engineering:'Developer',lead:'Engineering lead',architect:'Architect',business:'Product owner',manager:'Program manager',qa:'Quality engineer',director:'Director'}
type Role=keyof typeof roles
const group=(xs:string[])=>Array.from(new Set(xs))
function Playback({items,initial=0}:{items:Scenario[],initial?:number}){
 const [index,pick]=useState(initial),[step,move]=useState(0),[playing,play]=useState(false)
 const [reduce,toggle]=useState(window.matchMedia('(prefers-reduced-motion: reduce)').matches)
 const [speed,pace]=useState(1250)
 const scenario=items[index]||items[0],frames=scenario?.frames||[],frame=frames[step]
 useEffect(()=>{if(!playing||reduce)return
   if(step>=frames.length-1){play(false);return}
   const id=setTimeout(()=>move(step+1),speed);return()=>clearTimeout(id)
 },[playing,step,speed,reduce,frames.length])
 if(!frame)return <p>No linked path in this scope.</p>
 const list=group(frames.flatMap(f=>[f.start,f.end]).filter((n):n is string=>!!n))
 return <div className={reduce?'reduce':''}>
 <div className="controls"><label className="grow">Sequence<select aria-label="Sequence" value={index} onChange={e=>{pick(+e.target.value);move(0);play(false)}}>{items.map((s,i)=><option key={i} value={i}>{s.title}</option>)}</select></label>
 <label>Speed<select value={speed} onChange={e=>pace(+e.target.value)}><option value="2200">Slow</option><option value="1250">Normal</option><option value="600">Fast</option></select></label>
 <label><input type="checkbox" checked={reduce} onChange={e=>{toggle(e.target.checked);play(false)}}/> Reduce motion</label></div>
 <div className="row"><button className="primary" disabled={reduce||frames.length<2} onClick={()=>{if(step===frames.length-1)move(0);play(!playing)}}>{playing?'Pause':'Play'}</button>
 <button disabled={!step} onClick={()=>{move(step-1);play(false)}}>Back</button><button disabled={step===frames.length-1} onClick={()=>{move(step+1);play(false)}}>Next</button><button onClick={()=>{move(0);play(false)}}>Reset</button>
 <small aria-live="polite">Step {step+1} of {frames.length} · {frame.kind}</small></div>
 <div className="flow">{frame.start&&frame.end?<><span className="active">{frame.start}</span><i className={playing?'hot':''}/><span>{frame.end}</span></>:<span className="active">{frame.label}</span>}</div>
 <div className="list">{frames.map((f,i)=><div key={i} className={'step '+f.kind.toLowerCase()+(step===i?' active':'')} aria-current={step===i?'step':undefined}><b>{f.kind}</b><span>{f.label}{f.ms!=null?' · '+f.ms+' ms':''}</span></div>)}</div>
 <small>{list.length>0?list.length+' participating repositories · ':''}Playback speed is illustrative. Candidate paths are inferred from code.</small></div>
}

function Desk({data}:{data:Snapshot}){
 const [role,setRole]=useState<Role>('engineering'),[lang,setLang]=useState('en')
 const [flow,setFlow]=useState({index:0,tick:0})
 const [filter,filterBy]=useState('')
 const [root,select]=useState(data.guide?.services.find(s=>s.routes.length)?.routes[0].id||data.journeys[0]?.root||data.nodes[0]?.id)
 const selected=data.nodes.find(n=>n.id===root)
 const [question,ask]=useState(''),[answer,setAnswer]=useState<Answer>(),[error,fail]=useState('')
 const [direction,setDirection]=useState('upstream'),[analysis,analyze]=useState<Analysis>(),[runtime,observe]=useState<Runtime>()
 const [waiting,wait]=useState(false),[busy,load]=useState(false)
 const [citation,inspect]=useState<Entity>()
 const serial=useRef(0)
 const names=React.useMemo(()=>new Map(data.repositories.map(r=>[r.id,r.name])),[data])
 const repo=(id:string)=>names.get(id)
 const filtered=React.useMemo(()=>{
   const q=filter.toLowerCase().trim()
   return q?data.nodes.filter(n=>(names.get(n.repoId)+' '+n.kind+' '+n.label).toLowerCase().includes(q)):data.nodes
 },[filter,data,names])
 const visible=filtered.slice(0,150)
 if(selected&&!visible.includes(selected))visible.unshift(selected)
 const kinds=(...types:string[])=>data.nodes.filter(n=>types.includes(n.kind))
 const incomplete=data.repositories.filter(r=>r.status!=='INDEXED')
 const metrics:Record<Role,[string,number][]>={
 engineering:[['Symbols',kinds('SYMBOL').length],['API operations',kinds('ENDPOINT').length]],
 lead:[['Partial or unavailable',incomplete.length],['Test signals',kinds('TEST').length]],
 architect:[['Event endpoints',kinds('EVENT_PUBLISH','EVENT_CONSUMER').length],['Data resources',kinds('DATA_RESOURCE').length]],
 business:[['Candidate journeys',data.journeys.length],['Customer pages',kinds('UI_ROUTE').length]],
 manager:[['Indexed',data.repositories.length-incomplete.length],['Review needed',incomplete.length]],
 qa:[['Test signals',kinds('TEST').length],['Sample scenarios',data.syntheticScenarios?.length||0]],
 director:[['Indexed coverage',Math.round(100*(data.repositories.length-incomplete.length)/Math.max(1,data.repositories.length))],['Technology languages',group(data.repositories.flatMap(r=>r.languages)).length]]}
 const focus={engineering:'Inspect source and call sites',lead:'Prioritize dependency reviews',architect:'Review service boundaries and data ownership',business:'Explore customer journeys',manager:'Coordinate change across teams',qa:'Plan regression coverage',director:'Review portfolio coverage and risk'}
 async function run(operation:string){
   const res=await fetch('/api/workspace'+suffix,{method:'POST',headers:{'Content-Type':'application/json','X-Atlas-Request':'workspace'},body:JSON.stringify({operation,version:data.version,installation,role,language:lang,root,query:question,repository:selected?.repoId,direction}),signal:AbortSignal.timeout(24000)})
   if(!res.ok)throw Error()
   const result=await res.json()
   if(result.version!==data.version)throw Error()
   return result
 }
 useEffect(()=>{serial.current++;setAnswer(undefined);inspect(undefined);wait(false);fail('')},[root,role,lang,question])
 useEffect(()=>{let live=true;analyze(undefined)
   if(selected)run('impact').then(r=>{if(live)analyze(r)}).catch(()=>{if(live)fail('Impact analysis unavailable.')})
   return()=>{live=false}
 },[selected?.repoId,direction])
 async function explain(){
   const request=++serial.current;wait(true);setAnswer(undefined);fail('')
   try{const r=await run('explain');if(request===serial.current)setAnswer(r)}
   catch{if(request===serial.current)fail('Evidence changed or became unavailable. Refresh and retry.')}
   finally{if(request===serial.current)wait(false)}
 }
 async function traces(){
   load(true);observe(undefined)
   try{observe(await run('runtime'))}catch{observe({mode:'UNAVAILABLE',traces:[]})}finally{load(false)}
 }
 const sample=(s:Scenario)=>({...s,title:'Sample · '+s.title,frames:s.frames.map(f=>{
   const [start,end]=f.label.split(' → ')
   return end?{...f,start,end}:f
 })})
 const items=[...(runtime?.traces||[]).map((frames,i)=>({title:'Observed trace '+(i+1),frames})),...data.candidatePaths,...(data.syntheticScenarios||[]).map(sample)]
 const evidence=citation||selected
 return <>
 <div className="row split"><div><div className="overline">{restricted?'Restricted · '+data.organization:installation?'Simulated GitHub · atlas-sandbox':'Local sample workspace'}</div><h1>{focus[role]} <Help text="Your perspective changes the dashboard and explanation style. It never grants access. Metrics describe only the visible repositories."/></h1></div>
 <div className="controls"><label>Perspective<select value={role} onChange={e=>setRole(e.target.value as Role)}>{Object.entries(roles).map(([key,name])=><option key={key} value={key}>{name}</option>)}</select></label>
 <label>Explanation<select value={lang} onChange={e=>setLang(e.target.value)}><option value="en">English</option><option value="ko">한국어</option></select></label></div></div>
 <div className="metrics">{[['Repositories',data.repositories.length],['Service links',data.architecture.length],...metrics[role]].map(([key,v])=><div className="metric" key={key}><small>{key}</small><b>{v}{key==='Indexed coverage'?'%':''}</b></div>)}</div>
 <JourneyGuide observations={runtime?.traces.flat()||[]} data={data} restricted={restricted} installation={installation} select={select} pickFlow={index=>setFlow({index:index+(runtime?.traces.length||0),tick:flow.tick+1})}/>
 {!selected?<p>No indexed repositories in this scope.</p>:<div className="grid">
 <section id="knowledge" className="card"><div className="overline">01 / Knowledge</div><h2>Explore a business function <Help text="Choose an entity or enter a search term. Explain retrieves nearby permitted facts. Select a citation to see the file and revision."/></h2>
 <label>Filter by repository, type or name<input type="search" className="entity-filter" value={filter} onChange={e=>filterBy(e.target.value)} placeholder="Find a service or method"/></label>
 <small>{filtered.length} matches{filtered.length>150?' · First 150 shown. Refine to see more.':''}</small>
 <label className="entity-label">Journey or entity<select value={root} onChange={e=>select(e.target.value)}>{visible.map(n=><option key={n.id} value={n.id}>{repo(n.repoId)} · {n.label} · {n.kind}</option>)}</select></label>
 <form className="controls" onSubmit={e=>{e.preventDefault();explain()}}><input className="grow" aria-label="Search evidence" placeholder="Optional keyword, e.g. invoice" maxLength={200} value={question} onChange={e=>ask(e.target.value)}/><button className="primary" disabled={waiting}>{waiting?'Checking…':'Explain'}</button></form>
 <small>Search stays local. Only an approved model can receive selected graph metadata.</small>
 {error&&<p role="alert" className="warn">{error}</p>}
 {answer&&<div className="answer" role="status"><small>{answer.mode.replaceAll('_',' ')}</small><h3>{answer.purpose}</h3><p>{answer.answer}</p>{answer.citations.map((id,i)=><button className="cite" key={id} onClick={()=>inspect(data.nodes.find(n=>n.id===id))}>[{i+1}] {data.nodes.find(n=>n.id===id)?.label}</button>)}</div>}
 <div className="line"><b>{repo(evidence?.repoId||'')} · {evidence?.label}</b><br/><small>{evidence?.evidence?evidence.evidence.path+' · line '+evidence.evidence.line+' · '+evidence.evidence.revision.slice(0,12):'Inventory evidence'}</small></div>
 </section>
 <section className="card" id="impact"><div className="overline">02 / Dependencies</div><h2>Change impact · {repo(selected.repoId)} <Help text="Upstream shows potential callers affected by a change. Downstream shows dependencies. The number is distance in links."/></h2>
 <div className="row">{['upstream','downstream'].map(d=><button key={d} aria-pressed={direction===d} onClick={()=>setDirection(d)}>{d==='upstream'?'Who depends on this?':'What does it use?'}</button>)}</div>
 <div className="list">{analysis?.impact.map(i=><div className="line" key={i.repo}><b>{i.depth} · {repo(i.repo)}</b> via {repo(i.via)}<br/><small>{i.kind.replaceAll('_',' ')}</small></div>)}</div>
 {analysis&&!analysis.impact.length&&<p>No resolved links in this direction.</p>}
 <p className="sub">Potential impact from source evidence. Missing links may reflect incomplete coverage.</p>{analysis?.limited&&<small>Showing bounded results.</small>}</section>
 <section id="playback" className="card wide"><div className="row split"><div><div className="overline">03 / Playback</div><h2>Service flows <Help text="Choose a code candidate, illustrative sample or authorized trace. Play and step through the flow. Reduced motion keeps manual controls."/></h2></div>
 <div className="row">{restricted&&<button disabled={busy} onClick={traces}>{busy?'Loading…':'Load recent traces'}</button>}<span className="badge">{runtime?.mode||(restricted?'On demand':'Sample and source only')}</span></div></div>
 {runtime&&<p>{runtime.traces.length} trace paths · {runtime.unresolved||0} unresolved spans {runtime.partial?'· Partial results':''} · Retained spans may be sampled.</p>}
 {runtime?.signin&&<p className="answer">Sign-in correlation · {runtime.signin.status==='UNAVAILABLE'?'Unavailable for this scope':runtime.signin.matchedTraces+' matching traces · '+runtime.signin.matchedHops+' of '+runtime.signin.expected+' consecutive HTTP hops. This confirms only observed calls, not sign-in success.'}</p>}
 <Playback key={String(flow.tick)+JSON.stringify(runtime||null)} initial={flow.index<items.length?flow.index:0} items={items}/></section>
 <section className="card"><div className="overline">04 / Lineage</div><h2>Data and code dependencies <Help text="Source and target column names indicate direct SQL copies. Packages, calls, access checks and data resources are code signals."/></h2>
 <div className="list">{analysis?.relations.map(r=><div key={r.evidenceId||r.source} className="line"><button onClick={()=>{select(r.evidenceId||r.source);document.querySelector("main")?.scrollIntoView()}}>{r.caller} → {r.destination}</button> {r.type} · {r.label}</div>)}
 {kinds('IMPORT','PACKAGE','ACCESS_CHECK','TEST','DATA_RESOURCE','EVENT_CONSUMER','EVENT_PUBLISH').map(n=><div key={n.id} className="line"><button className="cite" onClick={()=>select(n.id)}>{n.label}</button> {n.kind} · {repo(n.repoId)}</div>)}</div>
 <small>{analysis?.unresolved.length||0} unresolved code or table references · Candidate matches only</small></section>
 <section className="card"><div className="overline">05 / Coverage</div><h2>Repository health <Help text="Indexed means the selected files were processed. Partial means at least one item was skipped, failed or unsupported."/></h2><div className="list">{data.repositories.map(r=><div key={r.id} className="line"><b>{r.name}</b> · <span className={r.status==='INDEXED'?'':'warn'}>{r.status}</span><br/><small>{[...r.languages,...r.frameworks].join(' · ')||'Unknown stack'}</small></div>)}</div></section>
 </div>}</>
}
const stages=[
 ['V6','AI intelligence','Graph retrieval, bilingual explanations and citation validation','Approved gateway and independent English/Korean review'],
 ['V7','Relationship intelligence','Typed calls, direct SQL column mappings and change impact','Validate service and schema identity on authorized systems'],
 ['V8','Stakeholder workspace','Seven perspectives, search, playback and Samsung Account sign-in','Stakeholder and assistive technology acceptance'],
 ['V9','Runtime intelligence','Datadog request tests, OpenTelemetry files and same-trace sign-in correlation','Real telemetry and deployment mapping'],
 ['V10','Enterprise readiness','Signed identity checks, scope enforcement and recovery controls','Corporate identity, multi-host failover and deployment sign-off']
]
function Progress({data}:{data:Snapshot}){
 const [open,toggle]=useState(location.hash==='#progress')
 const count=data.repositories.filter(r=>r.status==='INDEXED').length
 return <section className="progress" id="progress" aria-label="Implementation status">
  <div className="row split"><div><b>Implementation status</b> <Help text="Stage descriptions reflect the latest release review. The repository count and scan time come from your current inventory."/> · {restricted?'Authorized view':'Local build'} <small> · {count} of {data.repositories.length} repositories fully indexed</small></div>
  <button aria-expanded={open} aria-controls="phases" onClick={()=>toggle(!open)}>{open?'Hide stages':'View stages'} · V6–V10</button></div>
  <div hidden={!open} id="phases">
   <p className="sub">Release record · 6 Dec 2026 · Enterprise acceptance pending. Inventory refreshes every four seconds.</p>
   {data.createdAt&&<p>Latest scan · {new Date(data.createdAt*1000).toLocaleString()}</p>}
   {stages.map(([id,title,done,pending])=><article className="stage" key={id}>
    <strong>{id} · {title}</strong><div><small>Completed locally</small>{done}</div><div><small className="warn">Pending verification</small>{pending}</div>
   </article>)}
  </div>
 </section>
}
function App(){
 const [data,set]=useState<Snapshot>(),[status,message]=useState('Checking access…')
 useEffect(()=>{if(data&&location.hash==='#journeys')document.getElementById('journeys')?.scrollIntoView()},[!!data])
 useEffect(()=>{let running=true,timer:number
 async function refresh(){
 try{
 const response=await fetch(installation?'/api/demo/installation-snapshot':'/snapshot'+suffix,{cache:'no-store',signal:AbortSignal.timeout(7000)})
 if(!response.ok){
   if(response.status===403&&running){set(undefined);message('Access unavailable. Sign in again with your corporate account or ask the organization administrator to verify your repository grants.');return}
   throw Error()
 }
 const next=await response.json()
 if(running)set(old=>old&&old.version===next.version&&old?.createdAt===next.createdAt&&JSON.stringify(old.account)===JSON.stringify(next.account)&&JSON.stringify(old.serviceUrls)===JSON.stringify(next.serviceUrls)?old:next)
 }catch{if(running){set(undefined);message('Access or inventory unavailable. Checking again…')}}
 finally{if(running)timer=window.setTimeout(refresh,4000)}
 }
 refresh();return()=>{running=false;clearTimeout(timer)}
 },[])
 return <><header><div className="row"><svg width="36" height="36" viewBox="0 0 36 36" aria-hidden="true"><rect width="36" height="36" rx="9" fill="#294579"/><path d="M8 26 18 8l10 18M12 20h12" fill="none" stroke="#fff" strokeWidth="2.5"/><circle cx="18" cy="8" r="3" fill="#85ead2"/></svg><strong>Engineering Atlas</strong></div>
 <nav><a href={home}>Repository Intelligence</a><b>Intelligence workspace</b>{!restricted&&<><a href="/samsung-account">Samsung Account</a><a href="/sign-in">Sign In &amp; API Explorer</a><a href="/settings/sources">Settings</a></>}</nav></header>
 <main>{data?<><Progress data={data}/>{!restricted&&!installation&&<div className="progress row split"><div><b>Samsung Account · Sign-in walkthrough</b><br/><small>Follow an example customer through identity checks, MFA, session creation and audit delivery.</small></div><a href="/samsung-account">Open sign-in journey →</a></div>}<Desk key={data.version+JSON.stringify(data.account||null)} data={data}/></>:<p role="status">{status}</p>}</main></>
}
const app=createRoot(document.getElementById('atlas')!)
app.render(!restricted&&location.pathname==='/samsung-account'?<SamsungAccount/>:<App/>)
if(restricted){
 window.addEventListener('pagehide',()=>app.unmount())
 window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
}
