"""Synthetic inventory measurement. Run as python -m tests.scale_release or with PYTHONPATH set."""
import tempfile
import time
from pathlib import Path
from v5.engine import Engine,Store
from v5.providers import Repository,Revision
from v5.insights import explore


class Provider:
    def inventory(self):
        return [Repository(str(i),str(i)) for i in range(self.count)]

    def acquire(self,repo):
        code=f'@app.get("/a{repo.id}")\ndef read(): return requests.get("https://test/a{int(repo.id)+1}")'
        return Revision(repo,'sample',{'app.py':code.encode()})


if __name__=='__main__':
    for count in (50,500,5000):
        with tempfile.TemporaryDirectory() as temp:
            provider=Provider()
            provider.count=count
            engine=Engine(provider,Store(Path(temp)/'data.sqlite'))
            start=time.perf_counter()
            first=engine.reconcile()
            cold=time.perf_counter()-start
            start=time.perf_counter()
            view=engine.reconcile()
            warm=time.perf_counter()-start
            assert first['version']==view['version'] and view['stats']['reused']==count
            start=time.perf_counter()
            result=explore(view,dict(repository='0',direction='downstream'))
            assert len(result['impact'])==8 and result['limited']
            print(count,'repos',len(view['nodes']),'nodes',round(cold,3),'cold seconds',round(warm,3),'warm seconds',round(time.perf_counter()-start,3),'impact seconds',flush=True)
