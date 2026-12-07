from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Protocol
import hashlib, re, base64, os, stat, sys
ROOT=Path(__file__).resolve().parents[1]
LANG={'.java':'Java','.js':'JavaScript','.jsx':'JavaScript','.ts':'TypeScript','.tsx':'TypeScript','.py':'Python','.go':'Go','.rs':'Rust','.cs':'C#','.kt':'Kotlin','.swift':'Swift','.cpp':'C++','.c':'C','.rb':'Ruby','.php':'PHP','.scala':'Scala','.proto':'Protobuf','.sql':'SQL','.vue':'Vue','.dart':'Dart','.sh':'Shell'}
MANIFESTS={'pom.xml','build.gradle','build.gradle.kts','package.json','pyproject.toml','requirements.txt','go.mod','Cargo.toml','Chart.yaml','Dockerfile','openapi.json','openapi.yaml','openapi.yml','web.xml','composer.json','Gemfile','pubspec.yaml','Makefile'}
EXCLUDED={'.git','node_modules','vendor','target','build','dist','coverage','.next','__pycache__','.state','generated','secrets','secret'}
MAX_FILE=500_000
MAX_FILES=500
MAX_BYTES=20_000_000
@dataclass(frozen=True)
class Repository:
    id:str; name:str; archived:bool=False; branch:str='default'; provider:str='local'
@dataclass(frozen=True)
class Revision:
    repository:Repository; version:str; files:dict[str,bytes]; skipped:int=0; version_kind:str='CONTENT_DIGEST'; unsupported:int=0
class Provider(Protocol):
    def inventory(self)->list[Repository]: ...
    def acquire(self,repo:Repository)->Revision: ...
def digest(raw):return hashlib.sha256(raw).hexdigest()
def safe_path(p):
    return isinstance(p,str) and 0<len(p)<=4096 and not p.startswith('/') and '\\' not in p and not any(ord(c)<32 for c in p) and all(x not in ('','.','..') for x in p.split('/'))
def classify(p):
    path=PurePosixPath(p); name=path.name.lower()
    if any(x.lower() in EXCLUDED or x.startswith('.') for x in path.parts) or any(s in name for s in ('secret','credential','password','private-key','private_key','token-key')) or path.suffix.lower() in {'.pem','.key','.p12','.jks'}:return 'EXCLUDED'
    if path.name in MANIFESTS or path.suffix.lower()=='.csproj':return 'MANIFEST'
    if path.suffix.lower() in LANG:return 'SOURCE'
    return 'UNSUPPORTED'

def redirects_path(metadata):
    return stat.S_ISLNK(metadata.st_mode) or bool(
        getattr(metadata, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )

class LocalProvider:
    """Synthetic directories only. Skip symlinks and Windows reparse points."""
    def __init__(self,root,max_files=MAX_FILES,max_bytes=MAX_BYTES):
        root = Path(root)
        if redirects_path(root.lstat()):
            raise ValueError('Workspace cannot redirect to another path')
        self.root=root.resolve(strict=True);self.scope='local:'+str(self.root);self.max_files=max_files;self.max_bytes=max_bytes
    def inventory(self):
        repos = []
        if redirects_path(self.root.lstat()):
            raise ValueError('Workspace cannot redirect to another path')
        for path in sorted(self.root.iterdir()):
            if path.name.startswith('.'):
                continue
            metadata = path.lstat()
            if stat.S_ISDIR(metadata.st_mode) and not redirects_path(metadata):
                repos.append(Repository('local:'+path.name, path.name))
        return repos
    def acquire(self,repo):
        if repo.provider!='local' or repo.id!='local:'+repo.name or not safe_path(repo.name) or Path(repo.name).name!=repo.name:raise ValueError('invalid local repo')
        root=self.root/repo.name
        metadata = root.lstat()
        if redirects_path(metadata) or not stat.S_ISDIR(metadata.st_mode):raise ValueError('repository unavailable')
        files={};skipped=unsupported=total=0
        def fail_walk(error):
            raise error
        for directory, subdirs, names in os.walk(root, onerror=fail_walk, followlinks=False):
            folder = Path(directory)
            subdirs.sort()
            for name in subdirs[:]:
                if redirects_path((folder/name).lstat()):
                    subdirs.remove(name)
                    skipped += 1
            for name in sorted(names):
                path = folder/name
                metadata = path.lstat()
                if redirects_path(metadata) or not stat.S_ISREG(metadata.st_mode):
                    skipped += 1
                    continue
                rel = path.relative_to(root).as_posix()
                k = classify(rel)
                if k=='UNSUPPORTED':unsupported+=1;continue
                if k=='EXCLUDED' or metadata.st_size>MAX_FILE:skipped+=1;continue
                with path.open('rb') as f:raw=f.read(MAX_FILE+1)
                if len(raw)>MAX_FILE:skipped+=1;continue
                total+=len(raw)
                if len(files)>=self.max_files or total>self.max_bytes:raise ValueError('acquisition cap exceeded')
                files[rel]=raw
        version=digest(''.join(f'{p}\0{digest(b)}\n' for p,b in sorted(files.items())).encode())
        return Revision(repo,version,files,skipped,'CONTENT_DIGEST',unsupported)
class GitHubProvider:
    """Restricted adapter using V3 approved App client, never executes repo code."""
    def __init__(self, pilot, repository_ids=None):
        self.pilot = pilot
        self.rows = {}
        self.repository_ids = None if repository_ids is None else frozenset(repository_ids)
        self.scope = 'github:' + pilot.org.casefold() + ':' + str(pilot.installation) + ':' + str(getattr(pilot.http, 'base', 'mock'))
        if self.repository_ids is not None:
            self.scope += ':selected=' + ','.join(map(str, sorted(self.repository_ids)))
    def inventory(self):
        self.rows = {}
        self.pilot.verify_installation()
        rows = self.pilot.inventory(self.pilot.token())
        self.rows = {
            f'github:{self.pilot.org.casefold()}:{row["id"]}': row for row in rows
            if self.repository_ids is None or row['id'] in self.repository_ids
        }
        return [Repository(k,r['name'],r['archived'],r['defaultBranch'],'github') for k,r in sorted(self.rows.items())]
    def acquire(self,repo):
        sys.path.insert(0,str(ROOT/'integrations/github'))
        from github_pilot import sha, segment, git_blob_sha, require
        r=self.rows[repo.id]; token=self.pilot.token([r['id']]);get=lambda p:self.pilot.get(p,token)
        base='/repos/'+segment(self.pilot.org)+'/'+segment(r['name']);meta=get(base)
        require(meta.get('id')==r['id'] and meta.get('full_name','').casefold()==r['fullName'].casefold(),'Repository identity mismatch')
        c=get(base+'/commits/'+segment(repo.branch));commit=sha(c.get('sha'));tree_sha=sha(c.get('commit',{}).get('tree',{}).get('sha'));tree=get(base+'/git/trees/'+tree_sha+'?recursive=1')
        require(tree.get('sha')==tree_sha and tree.get('truncated') is False and isinstance(tree.get('tree'),list),'Incomplete Git tree')
        files={};paths=set();total=skipped=unsupported=0;selected=[]
        for row in tree['tree']:
            p=row.get('path');require(safe_path(p) and p not in paths,'Unsafe or duplicate path');paths.add(p)
            if row.get('type')=='tree':continue
            if row.get('type')!='blob' or row.get('mode') not in ('100644','100755'):skipped+=1;continue
            k=classify(p)
            if k=='UNSUPPORTED':unsupported+=1;continue
            if k=='EXCLUDED':skipped+=1;continue
            n=row.get('size');require(type(n)==int and n>=0,'Invalid blob size')
            if n>MAX_FILE:skipped+=1;continue
            total+=n;require(len(selected)<self.pilot.max_files and total<=self.pilot.max_bytes,'Acquisition cap exceeded');selected.append((p,sha(row.get('sha')),n))
        for p,h,n in selected:
            b=get(base+'/git/blobs/'+h);require(b.get('sha')==h and b.get('encoding')=='base64' and b.get('size')==n and isinstance(b.get('content'),str),'Malformed blob')
            raw=base64.b64decode(''.join(b['content'].split()),validate=True);require(len(raw)==n and git_blob_sha(raw)==h,'Blob integrity mismatch');files[p]=raw
        return Revision(repo,commit,files,skipped,'GIT_COMMIT',unsupported)
