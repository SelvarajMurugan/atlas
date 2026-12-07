"""Read a bounded OTLP JSON export from a trusted local collector."""
from datetime import datetime,timezone
import json
import re
import time
from pathlib import Path
from .providers import redirects_path


def resource_fields(items):
    result={}
    for item in items:
        k=item['key']
        if k in ('service.name','service.version','deployment.environment.name','deployment.environment'):
            if k in result:raise ValueError
            value=item['value']['stringValue']
            if not isinstance(value,str):raise ValueError
            result[k]=value
    return result


def identifier(value,size):
    if not isinstance(value,str) or not re.fullmatch('[0-9a-fA-F]{'+str(size)+'}',value) or not int(value,16):
        raise ValueError
    return value.lower()


def timestamp(value):
    if not isinstance(value,str) or not re.fullmatch('[0-9]{1,19}',value):raise ValueError
    return datetime.fromtimestamp(int(value)/1e9,tz=timezone.utc).isoformat()


class OTLPFile:
    def __init__(self,path,services,environment):
        self.path=Path(path)
        self.services=services
        self.environment=environment
        self.partial=False

    def observations(self):
        p=self.path
        if not p.is_absolute() or p.suffix.lower()!='.json' or not p.is_file() or redirects_path(p.lstat()):raise ValueError
        if not 0<=time.time()-p.stat().st_mtime<=900:raise ValueError
        with p.open('rb') as f:
            raw=f.read(4000001)
        if len(raw)>4000000:raise ValueError
        result=[]
        for resource in json.loads(raw)['resourceSpans']:
            fields=resource_fields(resource['resource']['attributes'])
            name=fields.get('service.name')
            env=fields.get('deployment.environment.name',fields.get('deployment.environment'))
            if name not in self.services or env!=self.environment:continue
            for scope in resource['scopeSpans']:
                for span in scope['spans']:
                    if len(result)>=300:
                        self.partial=True
                        return result
                    parent=span.get('parentSpanId')
                    start,end=span['startTimeUnixNano'],span['endTimeUnixNano']
                    a,b=timestamp(start),timestamp(end)
                    if int(end)<int(start):raise ValueError
                    result.append(dict(trace_id=identifier(span['traceId'],32),span_id=identifier(span['spanId'],16),
                        parent_id=identifier(parent,16) if parent else '0',service=name,env=env,
                        version=fields.get('service.version'),start_timestamp=a,end_timestamp=b,
                        resource_name=span.get('name'),failed=span.get('status',{}).get('code')==2,
                        **{'async':span.get('kind') in (4,5)}))
        return result
