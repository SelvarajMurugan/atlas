from .insights import explain,explore
from .intelligence import ApprovedChatTransport
from .runtime import live,normalize
from .otlp import OTLPFile
import os
from .providers import ROOT
import threading

slots=threading.BoundedSemaphore(6)


def page(restricted=False):
    folder=ROOT/'v5'
    template=(folder/'workspace.html').read_text(encoding='utf8')
    return template.replace('RESTRICTED_FLAG',str(restricted).lower()).replace(
        '/* ATLAS STYLE */',(folder/'workspace.css').read_text(encoding='utf8')).replace(
        '/* ATLAS APP */',(folder/'workspace.js').read_text(encoding='utf8').replace('</script','<\\/script'))


def action(view,body,source=None):
    if not isinstance(body,dict) or body.get('version')!=view['version']:raise ValueError
    if not slots.acquire(blocking=False):raise RuntimeError
    try:
        op=body['operation']
        if op=='impact':return explore(view,body)
        if op=='explain':
            model=None
            if source and source.get('allowAI') is True:
                try:
                    model=ApprovedChatTransport.from_environment()
                except (ValueError,KeyError):
                    model=None
            return explain(view,body,model)
        if op=='runtime':
            try:
                config=(source or {}).get('otlp')
                if config is not None:
                    if os.getenv('ATLAS_OTLP_APPROVED')!='yes':
                        return dict(mode='DISABLED',traces=[],version=view['version'])
                    allowed={r['id'] for r in view['repositories']}
                    mapping={k:v for k,v in config['services'].items() if v in allowed}
                    if not mapping:return dict(mode='UNMAPPED',traces=[],version=view['version'])
                    provider=OTLPFile(config['path'],mapping,config['environment'])
                    result=normalize(provider,view,mapping,config['environment'],config.get('signin'))
                    return dict(result,mode='OTLP_EXPORT',version=view['version'])
                return dict(live(view,(source or {}).get('datadog')),version=view['version'])
            except Exception:return dict(mode='UNAVAILABLE',traces=[],version=view['version'])
        raise ValueError
    finally:
        slots.release()
