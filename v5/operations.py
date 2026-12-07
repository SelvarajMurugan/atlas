"""Per-installation job fencing and operator-only metrics. No repository identifiers."""
from contextlib import contextmanager
import argparse
import json
import sqlite3
import time
import uuid
from pathlib import Path
from contextlib import closing


class Busy(RuntimeError):
    pass


@contextmanager
def claim(store,ttl=1800):
    token=uuid.uuid4().hex
    with store.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS writer(job INTEGER PRIMARY KEY,token TEXT,deadline REAL)')
        now=time.time()
        if db.execute('SELECT 1 FROM writer WHERE job=1 AND deadline>?',(now,)).fetchone():
            raise Busy('A scan is already running')
        db.execute('INSERT OR REPLACE INTO writer VALUES(1,?,?)',(token,now+ttl))
    def verify(db):
        if not db.execute('SELECT 1 FROM writer WHERE job=1 AND token=? AND deadline>?',(token,time.time())).fetchone():
            raise Busy('Scan lease lost')
    def renew():
        with store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            verify(db)
            db.execute('UPDATE writer SET deadline=? WHERE job=1',(time.time()+ttl,))
    try:
        yield verify,renew
    finally:
        with store.connect() as db:
            db.execute('DELETE FROM writer WHERE job=1 AND token=?',(token,))


def health(path):
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        db.execute('BEGIN')
        rows={k:json.loads(v) for k,v in db.execute("SELECT key,value FROM state WHERE key IN ('mode','health')")}
        count,oldest=db.execute('SELECT count(*),min(received) FROM events WHERE processed=0').fetchone()
        status=rows.get('health',{})
        age=round(time.time()-status['at'],2) if 'at' in status else None
        ok=status.get('ok') is True and age is not None and 0<=age<900 and not count
        return dict(ready=ok,ageSeconds=age,pending=count,oldestSeconds=round(time.time()-oldest,2) if oldest else 0,
                    scanSeconds=status.get('duration'),cachedFiles=db.execute('SELECT count(*) FROM cache').fetchone()[0])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('state',type=Path)
    try:
        result=health(parser.parse_args().state)
    except (OSError,sqlite3.Error,ValueError,TypeError):
        result={'ready':False}
    print(json.dumps(result))
    raise SystemExit(0 if result['ready'] else 1)
