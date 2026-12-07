import type {Published,ScanJob,Neighbor,Explanation} from './types';
export class ApiError extends Error {constructor(public status:number){super(`Request failed (${status})`);}}
export async function request<T>(path:string,token:string,init:RequestInit={}):Promise<T>{
  const headers=new Headers(init.headers);headers.set('Accept','application/json');if(token)headers.set('Authorization',`Bearer ${token}`);
  if(init.body)headers.set('Content-Type','application/json');
  const response=await fetch(`/api/v1${path}`,{...init,headers,cache:'no-store'});if(!response.ok)throw new ApiError(response.status);return response.json() as Promise<T>;
}
export const latest=(token:string)=>request<Published>('/snapshots/latest',token);
export const startScan=(token:string)=>request<ScanJob>('/scans',token,{method:'POST',body:'{}'});
export const scanJob=(id:string,token:string)=>request<ScanJob>(`/scans/${encodeURIComponent(id)}`,token);
export const neighbors=(run:string,node:string,token:string)=>request<Neighbor[]>(`/snapshots/${encodeURIComponent(run)}/neighbors?nodeId=${encodeURIComponent(node)}`,token);
export const explain=(run:string,id:string,token:string)=>request<Explanation>('/assistant/query',token,{method:'POST',body:JSON.stringify({runId:run,nodeId:id})});
