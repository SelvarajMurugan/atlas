import React,{useEffect,useState} from 'react'
import {Help} from './JourneyGuide'

type Source={repo:string,file:string,line:number,sha:string,code:string}
type Hop={source:string,target:string,path:string,caller:string,handler:string,responses:string[]}
type Catalog={sources:Record<string,Source>,routes:Hop[],version:string}
type Step={source:string,target:string,kind:string,label:string,method?:string}
type Run={trace:string,code:number,outcome:string,session:boolean,audit:number,challenge?:string,steps:Step[]}
const presets=[
 ['success','Successful sign-in','Issue a sample session and record the sign-in.'],
 ['invalid','Invalid credentials','Stop at the identity check. No token or success event.'],
 ['mfa','MFA challenge','Approve, reject or expire a sample second factor.'],
 ['retry','Audit retry','Fail the first delivery and test duplicate handling.']
]
const services=[['Web','UI.handleSubmit'],['Gateway','Gateway'],['Account BFF','AuthController.signIn'],['Identity','IdentityService.authenticate'],['Accounts DB','AccountRepository.findByIdentifier'],['Token service','TokenService.issue'],['Event queue','AuthEventProducer.publish'],['Audit','AuditConsumer.onEvent']]
export default function SamsungAccount(){
 const [catalog,save]=useState<Catalog>(),[issue,warn]=useState(''),[run,result]=useState<Run>()
 const [mode,choose]=useState('success'),[busy,wait]=useState(false),[position,seek]=useState(0)
 const [play,animate]=useState(false),[method,inspect]=useState('UI.handleSubmit'),[speed,pace]=useState(1000)
 const [reduce,motion]=useState(matchMedia('(prefers-reduced-motion: reduce)').matches)
 const [ko,language]=useState(false)
 const step=run?.steps[position]
 const evidence=catalog?.sources[method]
 useEffect(()=>{document.title='Samsung Account · Engineering Atlas'
 fetch('/api/demo/signin',{cache:'no-store'}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(save).catch(()=>warn('Source verification failed. Refresh after restoring the original sample files.'))},[])
 function jump(i:number){seek(i);inspect(run?.steps[i]?.method||'')}
 useEffect(()=>{if(!play||!run||reduce)return
 if(position>=run.steps.length-1){animate(false);return}
 const t=setTimeout(()=>jump(position+1),speed)
 return()=>clearTimeout(t)},[play,position,run,speed,reduce])
 async function send(decision?:string){
   if(!catalog||busy)return
   wait(true);animate(false);warn('')
   try{
    const body=decision?{challenge:run?.challenge,decision}:{scenario:mode}
    const res=await fetch('/api/demo/signin',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...body,version:catalog.version}),signal:AbortSignal.timeout(9000)})
    if(!res.ok)throw Error()
    const next:Run=await res.json()
    const start=decision?run?.steps.length||0:0
    result(next);seek(start);inspect(next.steps[start]?.method||'')
   }catch{result(undefined);warn('The run is unavailable or the challenge expired. Start a new sign-in.')}
   finally{wait(false)}
 }
 const message=run?.session?(ko?'로그인이 완료되고 감사 기록이 저장되었습니다.':'The local session was created and one audit event was recorded.'):run?.challenge?(ko?'추가 인증이 필요합니다. 아직 세션이 없습니다.':'A second factor is required. No session has been created.'):(ko?'로그인이 중단되었습니다. 세션이나 성공 이벤트가 없습니다.':'Sign-in stopped before session creation or publication of a success event.')
 return <><header><div className="row"><svg width="36" height="36" viewBox="0 0 36 36" aria-hidden="true"><rect width="36" height="36" rx="9" fill="#294579"/><path d="M8 26 18 8l10 18M12 20h12" fill="none" stroke="#fff" strokeWidth="2.5"/><circle cx="18" cy="8" r="3" fill="#85ead2"/></svg><strong>Engineering Atlas</strong></div><nav><a href="/workspace">Intelligence workspace</a><b>Samsung Account</b><a href="/sign-in">API Explorer</a><a href="/settings/sources">Settings</a></nav></header>
 <main className={'samsung '+(reduce?'reduce':'')}>
 <div className="overline">Samsung Account · Local reference journey</div>
 <div className="row split"><h1>Follow a sign-in</h1><span className="badge">Sample accounts only</span></div>
 <p className="sub">Explore five example repositories. No Samsung account, password, OTP or live service is used.</p>
 {issue&&<p className="warn" role="alert">{issue}</p>}
 <div className="grid">
 <section className="card"><h2>1 · Choose a scenario <Help text="The action runs a local simulation. Select a preset instead of entering personal data."/></h2>
 <div className="case-grid">{presets.map(([key,title,detail])=><button className="case" key={key} disabled={busy} aria-pressed={mode===key} onClick={()=>{choose(key);result(undefined);animate(false);inspect('UI.handleSubmit');warn('')}}><b>{title}</b><small>{detail}</small></button>)}</div>
 <button className="primary" disabled={!catalog||busy} onClick={()=>send()}>{busy?'Running…':run?'Run again':'Sign in'}</button>
 {run?.challenge&&<div className="answer"><h3>Second factor · two-minute window</h3><div className="row">{['approve','reject','expire'].map(d=><button key={d} disabled={busy} onClick={()=>send(d)}>{d==='approve'?'Approve sample MFA':d==='reject'?'Reject':'Expire'}</button>)}</div></div>}
 </section>
 <section className="card"><div className="row split"><h2>2 · Check the outcome <Help text="These values come from this run’s in-memory records. No reusable access token is generated."/></h2><button onClick={()=>language(!ko)}>{ko?'English':'한국어'}</button></div>
 <div className="answer" role="status"><div className="overline">{run?'Local result · '+run.code:'Ready to run'}</div><h2>{run?.outcome||'Waiting for sign-in'}</h2><p>{run?message:'Choose a scenario and select Sign in. You can then replay the calls and inspect their evidence.'}</p></div>
 <div className="row split line"><span>Session marker</span><b>{run?run.session?'Created · 5 min':'None':'—'}</b></div>
 <div className="row split line"><span>Audit records</span><b>{run?run.audit:'—'}</b></div>
 <small>{run?'Local run '+run.trace.slice(0,12):'No request submitted'} · Datadog unverified</small></section>
 <section className="card wide"><h2>3 · Trace the service path <Help text="Hover or focus a service to inspect its example source. The path below replays the selected local run, not production telemetry."/></h2>
 <div className="service-map">{services.map(([s,m])=><button className="service" key={s} title={'Inspect '+m} aria-pressed={!!step&&(step.source===s||step.target===s)} onMouseEnter={()=>inspect(m)} onFocus={()=>inspect(m)} onClick={()=>{animate(false);inspect(m)}}>{s}</button>)}</div>
 {run&&<p className="line"><b>Observed in this simulation</b> · {run.steps.filter(s=>s.kind==='REQUEST').length} request steps · {run.steps.filter(s=>s.kind==='ERROR').length} errors · {run.steps.filter(s=>s.kind==='RETRY').length} retries</p>}
 <p className="sub">The identity service reads Accounts DB, requests a token only after approval, then publishes to the audit consumer. Database and event work branch from Identity.</p>
 {step&&run&&<>
 <div className="flow"><span className="active">{step.source}</span>{step.source!==step.target?<><i className={play?'hot':''}/><span>{step.target}</span></>:<span>Local operation · {step.kind}</span>}</div>
 <div className="row"><button disabled={reduce} className="primary" onClick={()=>{if(position===run.steps.length-1)jump(0);animate(!play)}}>{play?'Pause':'Play'}</button>
 <button disabled={!position} onClick={()=>{animate(false);jump(position-1)}}>Back</button><button disabled={position===run.steps.length-1} onClick={()=>{animate(false);jump(position+1)}}>Next</button><button onClick={()=>{animate(false);jump(0)}}>Reset</button>
 <select aria-label="Playback speed" value={speed} onChange={e=>pace(+e.target.value)}><option value="1800">Slow</option><option value="1000">Normal</option><option value="450">Fast</option></select><label><input type="checkbox" checked={reduce} onChange={e=>{motion(e.target.checked);animate(false)}}/> Reduce motion</label></div>
 <p className="line" aria-live="polite">Step {position+1} of {run.steps.length} · {step.kind} · {step.label}</p></>}
 <div className="grid"><div className="list">{run?run.steps.map((f,i)=><button key={i} className="trace-line" aria-pressed={position===i} onClick={()=>{animate(false);jump(i)}}><small>{i+1} · {f.kind} · {f.source} → {f.target}</small>{f.label}</button>):<p>Select a service to inspect source before running.</p>}</div>
 <div id="signin-evidence" className="answer"><h3>Evidence · {evidence?method:'Simulator only'}</h3>
 {evidence?<><small>{evidence.repo}/{evidence.file} · line {evidence.line} · SHA-256 {evidence.sha.slice(0,12)}</small><pre>{evidence.code}</pre></>:<p>This step is supplied by the local simulator. The example source does not establish this behavior.</p>}
 </div></div></section>
 <section className="card wide"><div className="row split"><h2>4 · Inspect API contracts <Help text="Select the caller or handler to inspect the supporting source. Declared responses differ from simulated outcomes."/></h2><a href="/sign-in">Open full API Explorer ↗</a></div>
 {catalog?.routes.map(h=><div key={h.path} className="line"><b>POST {h.path}</b> · {h.source} → {h.target} · Declared responses {h.responses.join(', ')}<div className="row">{[h.caller,h.handler].map(m=><button className="cite" key={m} onClick={()=>{inspect(m);animate(false);document.getElementById('signin-evidence')?.scrollIntoView({block:'center'})}}>{m}</button>)}</div></div>)}
 </section>
 <section className="card wide"><h2>5 · What has been verified? <Help text="A source hash proves the bundled sample matches the indexed file. Only an approved deployed trace can verify live behavior."/></h2>
 <p><b>Sample source</b> · Button binding, gateway rule, identity checks, database lookup, MFA challenge, synthetic token and event handlers.</p>
 <p><b>Local simulator</b> · Second-factor decisions, session expiry, SQLite operations, event delivery and retry. These steps are not Samsung production code.</p>
 <p className="warn"><b>Enterprise validation pending</b> · Approved repositories, deployment versions, known QA outcomes and a correlated Datadog trace.</p>
 <small>Snapshot {catalog?.version||'unavailable'} · {catalog?Object.keys(catalog.sources).length:0} source anchors</small></section>
 </div></main></>
}
