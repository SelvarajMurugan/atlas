import type {Snapshot,Variant,Component} from './types';
import {Position,type Node,type Edge} from '@xyflow/react';
export const layers=['web','bff','identity','token','audit'];
export function layer(n:Component){return n.type==='DB_TABLE'?'data':n.type==='KAFKA_TOPIC'?'events':n.service;}
export function flow(s:Snapshot,v:Variant,active:string,edgeId:string|null,full:boolean):{nodes:Node[];edges:Edge[]}{
 const ids=new Set(v.steps.map(x=>x.nodeId));const edgesUsed=new Set(v.steps.map(x=>x.edgeId));const rows=new Map<string,number>();
 const lanes=[...layers,'data','events'];const visible=s.nodes.filter(n=>full||ids.has(n.id));
 const present=new Set(visible.map(n=>n.id));
 const nodes=visible.map(n=>{const l=layer(n);const index=lanes.includes(l)?lanes.indexOf(l):lanes.length;const r=rows.get(l)||0;rows.set(l,r+1);
 return {id:n.id,position:{x:index*220,y:r*91},data:{label:`${n.label}\n${n.type.replaceAll('_',' ').toLowerCase()}`},className:`atlas-node ${l} ${active===n.id?'is-active':''}`,style:{width:194,whiteSpace:'pre-line'},sourcePosition:Position.Right,targetPosition:Position.Left} as Node;});
 const edges=s.edges.filter(e=>present.has(e.source)&&present.has(e.target)&&(full||edgesUsed.has(e.id))).map(e=>({id:e.id,source:e.source,target:e.target,label:e.type.toLowerCase().replaceAll('_',' '),animated:e.id===edgeId||e.type==='PUBLISHES'||e.type==='CONSUMED_BY',style:{stroke:e.id===edgeId?'#7ce7ff':e.type==='PUBLISHES'||e.type==='CONSUMED_BY'?'#e9ba78':'#597995',strokeWidth:e.id===edgeId?3:1.5,strokeDasharray:e.type==='PUBLISHES'||e.type==='CONSUMED_BY'?'6 4':undefined},labelStyle:{fill:'#b2c7d9',fontSize:10},labelBgStyle:{fill:'#0c1828',fillOpacity:0.93}}));
 return {nodes,edges};
}
