#!/usr/bin/env python3
"""Run against local synthetic Compose stack AFTER successful build. Requires no third-party modules."""
import json,sys,time,urllib.request,urllib.parse,urllib.error
base=(sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8080').rstrip('/')
def req(path,method='GET',data=None):
    b=json.dumps(data).encode() if data is not None else None
    r=urllib.request.Request(base+'/api/v1'+path,data=b,headers={'Content-Type':'application/json','Accept':'application/json'},method=method)
    with urllib.request.urlopen(r,timeout=20) as resp:return json.load(resp)
def scan():
    job=req('/scans','POST',{});assert job['status']=='QUEUED';
    for _ in range(125):
        state=req('/scans/'+job['id']);status=state['status'];
        if status=='READY':return req('/snapshots/'+job['id'])
        if status=='FAILED':raise RuntimeError(state)
        time.sleep(2)
    raise RuntimeError('Scan status timeout')
status=req('/status');assert status['mode']=='SYNTHETIC_DEMO' and status['privateSourceScanningEnabled'] is False
first=scan();s=first['snapshot'];assert s['dataMode']=='SYNTHETIC';assert s['stats']['repositories']==5 and s['stats']['nodes']==22 and s['stats']['edges']==20
assert {k:len(v['steps']) for k,v in s['variants'].items()}=={'success':33,'failure':23,'mfa':23,'async':6}
assert req('/snapshots/latest')['runId']==first['runId']
node=s['root'];neighbors=req('/snapshots/'+first['runId']+'/neighbors?nodeId='+urllib.parse.quote(node,safe=''));assert any('handleSubmit' in n['label'] for n in neighbors)
assert req('/assistant/query','POST',{'runId':first['runId'],'nodeId':node})['mode']=='DETERMINISTIC_EVIDENCE'
assert req('/runtime/observations')['mode']=='SYNTHETIC_REPLAY'
assert len(req('/repositories'))==5 and req('/journeys/signin/graph')['snapshotId']==s['snapshotId']
second=scan();assert second['runId']!=first['runId'];assert second['snapshot']['snapshotId']==s['snapshotId'];assert second['snapshot']['stats']['filesReused']==15 and second['snapshot']['stats']['filesParsed']==0
assert req('/snapshots/'+first['runId'])['snapshot']['snapshotId']==s['snapshotId']
print('PASS: API, scan jobs, PostgreSQL publication/history, Neo4j neighbors, deterministic explanation, runtime labelling and persistent parser reuse (running stack).')
