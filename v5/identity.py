"""Trust only an explicitly pinned mutual TLS proxy plus a signed access token."""
import base64
import hashlib
import json
import time
import re
from pathlib import Path


def decode(s):
    if not re.fullmatch('[A-Za-z0-9_-]+',s):raise ValueError
    return base64.urlsafe_b64decode(s+'='*(-len(s)%4))


def unique(pairs):
    obj=dict(pairs)
    if len(obj)!=len(pairs):raise ValueError
    return obj


def principal(config,fingerprint,authorization,now=None,entitlements=None):
    if 'sso' not in config:return fingerprint
    cfg=config['sso']
    if fingerprint!=cfg['proxy_sha256'] or not isinstance(authorization,str) or len(authorization)>12000 or not authorization.startswith('Bearer '):
        raise PermissionError
    try:
        from cryptography.hazmat.primitives import hashes,serialization
        from cryptography.hazmat.primitives.asymmetric import padding,rsa
        a,b,c=authorization[7:].split('.')
        header=json.loads(decode(a),object_pairs_hook=unique)
        if header.get('alg')!='RS256' or header.get('typ')!='at+jwt' or set(header)-{'alg','typ','kid'}:raise ValueError
        path=Path(cfg['keys'][header['kid']])
        if not path.is_absolute():raise ValueError
        key=serialization.load_pem_public_key(path.read_bytes())
        if not isinstance(key,rsa.RSAPublicKey) or key.key_size<2048:raise ValueError
        key.verify(decode(c),(a+'.'+b).encode('ascii'),padding.PKCS1v15(),hashes.SHA256())
        claims=json.loads(decode(b),object_pairs_hook=unique)
        now=time.time() if now is None else now
        if claims['iss']!=cfg['issuer'] or not claims['iss'].startswith('https://') or claims['aud']!=cfg['audience']:raise ValueError
        for k in ('sub','client_id','jti'):
            if not isinstance(claims[k],str) or not claims[k]:raise ValueError
        if claims['client_id']!=cfg['client_id'] or 'atlas.read' not in claims['scope'].split():raise ValueError
        if any(type(claims[k]) is not int for k in ('iat','exp')) or type(claims.get('nbf',0)) is not int:raise ValueError
        if not claims['iat']<=now<claims['exp'] or claims['exp']-claims['iat']>900 or claims.get('nbf',0)>now:raise ValueError
        if claims['jti'] in cfg.get('revoked',[]):raise ValueError
        if entitlements is not None:
            permissions=claims['atlas_repositories']
            if not isinstance(permissions,dict):raise ValueError
            for org,ids in permissions.items():
                if not isinstance(ids,list) or any(type(rid) is not int or rid<1 for rid in ids):raise ValueError
                entitlements[org]=set(ids)
        return 'sso:'+hashlib.sha256((claims['iss']+'\0'+claims['sub']).encode()).hexdigest()
    except Exception:
        raise PermissionError from None
