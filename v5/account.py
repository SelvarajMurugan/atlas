"""Intersect an approved viewer's GitHub App user access with Atlas grants."""
from pathlib import Path
import re
from integrations.github.github_pilot import Http


def github_scope(account,scopes,client=None):
    base=account.get('api','https://api.github.com').rstrip('/')
    client=client or Http(base)
    file=Path(account['tokenFile'])
    if not file.is_absolute() or file.is_symlink():raise PermissionError
    with file.open('r',encoding='ascii') as f:token=f.read(4097).strip()
    if not re.fullmatch(r'[A-Za-z0-9_.-]{10,4096}',token):raise PermissionError
    def get(path):return client.request('GET',path,token)
    user=get('/user')
    if type(user.get('id')) is not int or user['id']!=account['id'] or not re.fullmatch(r'[A-Za-z0-9-]{1,39}',user['login']):raise PermissionError

    def pages(path,key):
        found={}
        total=None
        for page in range(1,501):
            obj=get(path+'?per_page=100&page='+str(page))
            count=obj['total_count']
            if type(count) is not int or not 0<=count<=50000 or (total is not None and count!=total):raise PermissionError
            total=count
            rows=obj[key]
            if not isinstance(rows,list) or len(rows)>100:raise PermissionError
            for row in rows:
                rid=row['id']
                if type(rid) is not int or rid<=0 or rid in found:raise PermissionError
                found[rid]=row
            if len(found)==total:return found
            if len(rows)<100:raise PermissionError
        raise PermissionError

    installations=pages('/user/installations','installations')
    result={}
    for org,(source,allowed) in scopes.items():
        _,name,sid,endpoint=source['scope'].split(':',3)
        if name!=org or endpoint.split(':selected=')[0]!=base:continue
        installation=installations.get(int(sid))
        if not installation or installation.get('suspended_at') is not None:continue
        owner=installation['account']
        if owner['type']!='Organization' or owner['login'].casefold()!=org:continue
        repos=pages('/user/installations/'+str(int(sid))+'/repositories','repositories')
        ids={f'github:{org}:{rid}' for rid,r in repos.items() if r['owner']['login'].casefold()==org and r.get('permissions',{}).get('pull') is True}
        if ids&allowed:result[org]=(source,ids&allowed)
    return user['login'],result
