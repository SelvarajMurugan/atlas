"""Create a self-contained offline viewer from a generated synthetic V4 snapshot."""
import argparse,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def export(snapshot,output):
    obj=json.loads(Path(snapshot).read_text());assert obj['v4']['mode']=='SYNTHETIC_ONLY'
    ui=ROOT/'frontend/public/v4';html=(ui/'index.html').read_text();css=(ui/'style.css').read_text();js=(ui/'app.js').read_text();payload=json.dumps(obj,ensure_ascii=True,separators=(',',':')).replace('<','\\u003c')
    html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+css+'</style>').replace('<script src="app.js" defer></script>','<script id="embedded-snapshot" type="application/json">'+payload+'</script><script>'+js+'</script>');Path(output).write_text(html,encoding='utf-8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('snapshot');p.add_argument('output');a=p.parse_args();export(a.snapshot,a.output)
