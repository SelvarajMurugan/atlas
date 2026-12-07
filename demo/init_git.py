"""Optional: turn synthetic fixture directories into local Git repositories (writes only demo dirs)."""
from pathlib import Path
import subprocess, os
base=Path(__file__).resolve().parents[1]/'sample-repositories'
env={**os.environ,'GIT_AUTHOR_DATE':'2026-01-01T00:00:00Z','GIT_COMMITTER_DATE':'2026-01-01T00:00:00Z'}
for p in sorted(base.iterdir()):
    if not p.is_dir() or (p/'.git').exists():continue
    def git(*args):return subprocess.run(['git','-C',str(p),*args],check=True,env=env,stdout=subprocess.DEVNULL)
    git('init','-b','main');git('add','atlas-service.json','src');git('-c','user.name=Atlas Demo','-c','user.email=atlas@example.invalid','commit','-m','Synthetic baseline')
    print('Initialised synthetic local Git repository:',p.name)
