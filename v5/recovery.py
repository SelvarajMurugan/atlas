"""Bounded encrypted snapshots. Restores always require a new reconciliation."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAGIC=b'ATLAS-DB-1'
LIMIT=128*1024*1024


def validate(db):
    if db.execute('PRAGMA integrity_check').fetchone()!=('ok',):raise ValueError
    fields={k:json.loads(v) for k,v in db.execute("SELECT key,value FROM state WHERE key IN ('mode','scope')")}
    if fields['mode'] not in ('SYNTHETIC','RESTRICTED_PILOT_METADATA') or not fields['scope']:raise ValueError
    if fields['mode']=='RESTRICTED_PILOT_METADATA' and not fields['scope'].startswith('github:'):raise ValueError
    return fields


def backup(state,destination,key):
    if len(key)!=32:raise ValueError
    with closing(sqlite3.connect(Path(state).resolve().as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(':memory:')) as copy:
        if src.execute('PRAGMA page_count').fetchone()[0]*src.execute('PRAGMA page_size').fetchone()[0]>LIMIT:raise ValueError
        src.backup(copy)
        validate(copy)
        raw=copy.serialize()
    if len(raw)>LIMIT:raise ValueError
    nonce=os.urandom(12)
    encrypted=MAGIC+nonce+AESGCM(key).encrypt(nonce,raw,MAGIC)
    with os.fdopen(os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as f:
        f.write(encrypted)
        f.flush()
        os.fsync(f.fileno())


def restore(archive,destination,key,expected_scope):
    if len(key)!=32:raise ValueError
    with open(archive,'rb') as f:raw=f.read(LIMIT+100)
    if len(raw)>LIMIT+len(MAGIC)+28 or not raw.startswith(MAGIC):raise ValueError
    offset=len(MAGIC)
    plain=AESGCM(key).decrypt(raw[offset:offset+12],raw[offset+12:],MAGIC)
    with closing(sqlite3.connect(':memory:')) as db:
        db.deserialize(plain)
        if validate(db)['scope']!=expected_scope:raise PermissionError
        with db:
            db.execute("DELETE FROM state WHERE key IN ('snapshot','health')")
            db.execute("INSERT INTO state VALUES('health',?)",(json.dumps({'ok':False}),))
            db.execute('DROP TABLE IF EXISTS writer')
            db.execute('DELETE FROM cache')
        db.execute('VACUUM')
        os.close(os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600))
        with closing(sqlite3.connect(destination)) as out:
            db.backup(out)
            validate(out)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('operation',choices=('backup','restore'))
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--key-file',required=True,type=Path)
    parser.add_argument('--expected-scope')
    args=parser.parse_args()
    os.umask(0o077)
    try:
        with args.key_file.open('rb') as f:key=f.read(33)
        if args.operation=='backup':backup(args.source,args.output,key)
        else:restore(args.source,args.output,key,args.expected_scope)
    except Exception:
        parser.exit(1,'Recovery operation failed. Check key, scope, limits and output location.\n')
    print('Encrypted backup verified for writing.' if args.operation=='backup' else 'Restored offline. Reconcile before use.')
