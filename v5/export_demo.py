"""Produce offline synthetic HTML from a real V5 scan. No live network or AI."""
import argparse,tempfile,json
from pathlib import Path
from .providers import ROOT,LocalProvider
from .flows import describe
from .engine import Store,Engine
from .execution import SyntheticExecution
def export(output):
    with tempfile.TemporaryDirectory() as t:
        snap=Engine(LocalProvider(ROOT/'v5/fixtures'),Store(Path(t)/'state.sqlite')).reconcile()
    scenarios = SyntheticExecution(ROOT/'v5/fixtures').scenarios(snap)
    data=json.dumps({**describe(snap), 'syntheticScenarios': scenarios},ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    html=(ROOT/'v5/viewer.html').read_text(encoding='utf-8')
    html=html.replace('Automatically reconciled synthetic repositories.','Offline synthetic snapshot. Run the local V5 demo server for automatic repository discovery and refresh.').replace('Connecting</span>','Offline snapshot</span>')
    old="let r=await fetch('/snapshot',{cache:'no-store'});if(!r.ok)throw Error();data=await r.json();"
    assert old in html
    html=html.replace(old,'data='+data+';').replace("'● Reconciled'","'● Offline snapshot'").replace('finally{setTimeout(poll,2000)}','finally{}')
    html=html.replace('new URLSearchParams(location.search)', 'new URLSearchParams()')
    html=html.replace('<nav aria-label="Repository sources">', '<nav aria-label="Repository sources" hidden>')
    Path(output).write_text(html,encoding='utf-8');return snap
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(export(a.output)['stats']))
