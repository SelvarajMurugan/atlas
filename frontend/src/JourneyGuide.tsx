import React,{useState} from 'react'
type Anchor={id:string,repo:string,label:string,file:string,line:number,method?:string}
type Service={id:string,name:string,roles:string[],routes:Anchor[]}
type Link={id:string,caller:Anchor,target:Anchor,kind:string,verb?:string,path?:string,contractEvidence?:{path:string},contract?:{headers:string[],responses:string[],bearer:boolean,jsonBody:boolean}}
export type GuideData={account?:{identity:string,organizations:string[]},organization?:string,serviceUrls?:Record<string,string>,guide?:{services:Service[],connections:Link[]},candidatePaths:{frames:{source?:string,target?:string}[]}[],syntheticScenarios?:unknown[]}

export function Help({text}:{text:string}){
 return <span className="help" tabIndex={0} aria-label={text}>?<span role="tooltip">{text}</span></span>
}
function Evidence({anchor,go}:{anchor:Anchor,go:(id:string)=>void}){
 return <button className="cite" onClick={()=>go(anchor.id)}>{anchor.method||'Handler unknown'} · {anchor.file}:{anchor.line}</button>
}
function Contract({link,base,sample}:{link:Link,base?:string,sample:boolean}){
 const contract=link.contract
 const [bearer,set]=useState(false)
 const path=link.path||''
 const demo=sample&&path==='/orders'&&link.verb==='POST'
 return <div className="answer" data-testid="contract">
 <h3>Request and response <Help text="A local preview only. Declared header names and response codes come from OpenAPI when available. No request leaves the page."/></h3>
 <code>{link.verb} {base||''}{path}</code>
 {!base&&<p className="warn">Deployment host unknown · Relative route only</p>}
 <p>{contract?'OpenAPI · '+(link.contractEvidence?.path||'declaration'):'Suggested headers · No matched OpenAPI declaration'}</p>
 <pre>{['Accept: application/json',...(contract?.jsonBody||demo?['Content-Type: application/json']:[]),...(contract?.headers||[]).filter(n=>!['authorization','accept','content-type'].includes(n.toLowerCase())).map(n=>n+': <value>'),...(bearer||contract?.bearer?['Authorization: Bearer <masked>']:[])].join('\n')}</pre>
 <label>Bearer token · test placeholder only<input type="password" autoComplete="off" className="entity-filter" maxLength={128} placeholder="Use a dummy value only" onInput={e=>set(Boolean(e.currentTarget.value))} onBlur={e=>{e.currentTarget.value='';set(false)}}/></label>
 <small>Cleared on blur. Never enter a GitHub token or a real credential. No network submission.</small>
 <p>Response · {contract?.responses.length?'Declared '+contract.responses.join(', '):demo?'Illustrative 202 Accepted':'Unknown · No recorded response or contract'}</p>
 {demo&&<pre>{JSON.stringify({orderId:'SAMPLE-001',status:'accepted'},null,2)}</pre>}
 </div>
}
export default function JourneyGuide({data,restricted,installation,select,pickFlow,observations}:{observations:{start?:string,end?:string,kind:string,label:string}[],data:GuideData,restricted:boolean,installation:boolean,select:(id:string)=>void,pickFlow:(n:number)=>void}){
 const services=data.guide?.services||[],links=data.guide?.connections||[]
 const byId=new Map(services.map(s=>[s.id,s]))
 const start=services.find(s=>s.routes.length)||services.find(s=>s.roles.includes('API'))||services[0]
 const [current,focus]=useState(start?.id)
 const [choice,choose]=useState<string>()
 const [route,entry]=useState(start?.id)
 const active=byId.get(current)||start,origin=byId.get(route)||start
 const account=data.account
 const org=data.organization||(installation?'atlas-sandbox':'Local samples')
 const sample=!restricted&&!!data.syntheticScenarios?.length
 const incoming=links.filter(l=>l.target.repo===active?.id)
 const outgoing=links.filter(l=>l.caller.repo===active?.id)
 const selected=[...incoming,...outgoing].find(l=>l.id===choice)||outgoing[0]||incoming[0]
 const observed=selected&&selected.kind==='HTTP'&&observations.filter(f=>f.kind==='REQUEST'&&f.start===byId.get(selected.caller.repo)?.name&&f.end===byId.get(selected.target.repo)?.name&&f.label===selected.caller.label).length
 const name=(id:string)=>byId.get(id)?.name||'Unavailable'
 function go(id:string){select(id);document.getElementById('knowledge')?.scrollIntoView({block:'start'})}
 const paths=data.candidatePaths.map((s,i)=>({s,i})).filter(p=>links.some(l=>l.caller.id===p.s.frames[0]?.source&&l.caller.repo===origin?.id))
 const info=(l:Link)=>l.kind==='HTTP'?l.verb+' '+(data.serviceUrls?.[l.target.repo]||'')+l.path:'Event · '+l.caller.label
 function edges(items:Link[],before:boolean){
  return <div><h3>{before?'Incoming':'Outgoing'} · {items.length}</h3>{items.length===0&&<small>No visible matches</small>}{items.map(l=><button key={l.id} className="connection" aria-pressed={selected?.id===l.id} onClick={()=>{choose(l.id);select(l.target.id)}}><b>{name(l.caller.repo)} → {name(l.target.repo)}</b><br/>{info(l)}<br/><small>{l.caller.method||'Unknown caller'} → {l.target.method||'Unknown handler'}</small></button>)}</div>
 }
 return <section id="journeys" className="card guide">
 <div className="row split"><div><div className="overline">Your organization</div><h2>{org} <Help text="GitHub organizations own repositories. Atlas displays only repositories permitted for your account and this source."/></h2></div><span className="badge" title="The sample guest is separate from a corporate identity.">{account?.identity||'Guest · Sample data'}</span></div>
 <p>{restricted?'Your visible GitHub organizations and indexed repositories are filtered by current grants.':'You are exploring a local example. No personal GitHub account is connected.'}</p>
 <nav>{restricted?account?.organizations.map(n=><a key={n} href={'/workspace?org='+encodeURIComponent(n)}>{n}</a>):<><a href="/workspace">Local samples</a><a href="/workspace?source=installation">Simulated organization</a><a href="/settings/sources">Find a GitHub organization</a><a href="/settings/sources#private-heading">Private access</a></>}</nav>
 <details className="line"><summary>Why is an organization or repository missing?</summary><p>Public lookup lists public metadata only. For private code, sign in through your approved corporate Atlas gateway. Ask the repository owner for read access and the organization administrator to include it in the GitHub App installation. Atlas cannot reveal whether an inaccessible repository exists.</p></details>
 {!active?<p>No indexed repositories here. {installation&&<a href="/settings/sources">Select sample repositories in Settings.</a>}</p>:<>
 <h3>1 · Choose a starting point <Help text="UI routes indicate possible entry pages. HTTP endpoints and event consumers can also start a journey. A framework alone does not prove a page."/></h3>
 <div className="row">{services.filter(s=>s.routes.length||s.roles.some(r=>['API','Event consumer'].includes(r))).map(s=><button key={s.id} aria-pressed={origin.id===s.id} onClick={()=>{entry(s.id);focus(s.id);choose(undefined);const id=s.routes[0]?.id||links.find(l=>l.target.repo===s.id)?.target.id;if(id)select(id)}}>{s.name} · {s.roles.join(' / ')}</button>)}</div>
 {origin.routes.map(r=><p className="line" key={r.id}>Browser route <b>{r.label}</b> · <Evidence anchor={r} go={go}/> {sample&&r.label==='/orders'&&origin.name==='customer-web'?<a href="/sample/orders">Open sample Orders page ↗</a>:data.serviceUrls?.[origin.id]?<a href={data.serviceUrls[origin.id]+r.label} target="_blank" rel="noopener noreferrer">Open approved application ↗</a>:<small>Deployment URL unknown</small>}</p>)}
 {origin.routes.length>0&&<p className="warn">The UI route and outgoing calls share a repository. A specific click-to-handler link still needs evidence.</p>}
 {origin.routes.length===0&&<p className="sub">This entry starts at a service. No browser route is established for this repository.</p>}
 {paths.length===0&&<p>No visible cross-service path starts here. Check incoming calls or choose another entry.</p>}
 {paths.filter(p=>p.s.frames.length>0).slice(0,10).map(({s,i})=>{const chain=s.frames.map(f=>links.find(l=>l.caller.id===f.source&&l.target.id===f.target)).filter((l):l is Link=>!!l);if(!chain.length)return null
 return <div className="line" key={i}><b>Candidate journey · </b>{[origin.name,...chain.map(l=>name(l.target.repo))].join(' → ')} <button className="cite" onClick={()=>{pickFlow(i);document.getElementById('playback')?.scrollIntoView()}}>View sequence</button>
 <div className="path-map" aria-label="Connected architecture">{[origin.id,...chain.map(l=>l.target.repo)].map((rid,k)=><React.Fragment key={k}>
 {k>0&&<span className="path-link">{info(chain[k-1])} →</span>}
 <button aria-pressed={active.id===rid} onFocus={()=>focus(rid)} onMouseEnter={()=>focus(rid)} onClick={()=>{focus(rid);choose(chain[Math.max(0,k-1)].id);select(k===0?chain[0].caller.id:chain[k-1].target.id)}}>{name(rid)}</button>
 </React.Fragment>)}</div></div>})}
 <h3>2 · Explore the architecture <Help text="Hover, focus or tap a service to see incoming and outgoing code references. Counts represent unique visible links, not traffic volume."/></h3>
 <div className="row">{services.map(s=><button key={s.id} className="service" title={s.name+" · "+links.filter(l=>l.target.repo===s.id).length+" incoming · "+links.filter(l=>l.caller.repo===s.id).length+" outgoing"} aria-pressed={active.id===s.id} onMouseEnter={()=>focus(s.id)} onFocus={()=>focus(s.id)} onClick={()=>{focus(s.id);choose(undefined);const l=links.find(l=>l.target.repo===s.id)||links.find(l=>l.caller.repo===s.id);if(l)select(l.target.repo===s.id?l.target.id:l.caller.id)}}><b>{s.name}</b><br/><small>{s.roles.join(' · ')}</small></button>)}</div>
 <p className="line"><b>{active.name}</b> · {incoming.length} incoming · {outgoing.length} outgoing · Counts are source links · <a href="#impact" onClick={()=>{const id=incoming[0]?.target.id||outgoing[0]?.caller.id;if(id)select(id)}}>Review change impact</a></p>
 <div className="grid">{edges(incoming,true)}{edges(outgoing,false)}</div>
 {selected&&<><h3>3 · Inspect the selected connection <Help text="Caller and handler locations come from source. A matching path does not verify host routing, authentication or a real request."/></h3>
 <div className="row"><Evidence anchor={selected.caller} go={go}/>→<Evidence anchor={selected.target} go={go}/></div>
 <p className="sub">{info(selected)} · {selected.kind==='HTTP'?'Unique method and route match':'Unique topic match'} · {observed?observed+' matching request spans in loaded traces. UI click unverified.':'Runtime unverified'}</p>
 {selected.kind==='HTTP'&&<details open key={selected.id}><summary>API preview · No live request</summary><Contract link={selected} base={data.serviceUrls?.[selected.target.repo]} sample={sample}/></details>}</>}
 </>}
 </section>
}
