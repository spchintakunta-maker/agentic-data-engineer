"""Deterministic, bounded checks over synthetic in-memory fixtures only."""
import json
import copy
import sqlite3
import time
from contextlib import closing
from collections import Counter

MAX_ROWS=10000

def rows_ok(rows):
    if not isinstance(rows,list) or len(rows)>MAX_ROWS or not all(isinstance(r,dict) for r in rows):
        raise ValueError('Expected at most 10000 object rows')
    if len(json.dumps(rows))>2_000_000: raise ValueError('Fixture exceeds 2 MB')

def profile(rows):
    rows_ok(rows)
    fields=sorted({k for r in rows for k in r})
    return {'rows':len(rows),'scope':'supplied fixture only','columns':{k:{'nulls':sum(r.get(k) is None for r in rows),'distinct':len({json.dumps(r.get(k),sort_keys=True) for r in rows})} for k in fields}}

def validate(rows,keys=None,required=None,references=None):
    rows_ok(rows); results=[]
    if keys:
        c=Counter(tuple(json.dumps(r.get(k),sort_keys=True) for k in keys) for r in rows)
        results.append({'check':'uniqueness','passed':all(n==1 for n in c.values()),'duplicates':sum(n-1 for n in c.values())})
    for k in required or []: results.append({'check':'required:'+k,'passed':all(k in r and r[k] is not None for r in rows)})
    for field,values in (references or {}).items():
        results.append({'check':'reference:'+field,'passed':all(r.get(field) in values for r in rows)})
    return {'status':'passed' if results and all(c['passed'] for c in results) else 'failed' if results else 'blocked','checks':results,'scope':'supplied fixture only'}

def guarded(db,write=False):
    deadline=time.monotonic()+2
    db.set_progress_handler(lambda: int(time.monotonic()>deadline),1000)
    denied={sqlite3.SQLITE_ATTACH,sqlite3.SQLITE_DETACH,sqlite3.SQLITE_PRAGMA}
    if not write: denied.update({sqlite3.SQLITE_INSERT,sqlite3.SQLITE_UPDATE,sqlite3.SQLITE_DELETE,sqlite3.SQLITE_CREATE_TABLE,sqlite3.SQLITE_DROP_TABLE,sqlite3.SQLITE_ALTER_TABLE})
    def auth(action,a,b,c,d):
        if action in denied or (action==sqlite3.SQLITE_FUNCTION and (b or '').lower() in ('load_extension','writefile','readfile')): return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK
    db.set_authorizer(auth)

def sql_fixture(sql,rows):
    rows_ok(rows)
    if not rows: return {'status':'blocked','reason':'Supply nonempty fixture rows'}
    cols=list(rows[0])
    if not all(k.replace('_','').isalnum() and not k[0].isdigit() for k in cols): raise ValueError('Invalid column name')
    with closing(sqlite3.connect(':memory:')) as db:
        db.execute('CREATE TABLE fixture ('+','.join('"'+k+'"' for k in cols)+')')
        db.executemany('INSERT INTO fixture VALUES ('+','.join('?' for _ in cols)+')',[[r.get(k) for k in cols] for r in rows])
        guarded(db)
        cursor=db.execute(sql); data=cursor.fetchmany(1001)
        return {'columns':[c[0] for c in cursor.description],'rows':data[:1000],'truncated':len(data)>1000,'dialect':'sqlite','scope':'synthetic in-memory fixture'}

UPSERT='''INSERT INTO target(id, day, amount, version, deleted)
SELECT id,day,amount,version,deleted FROM incoming WHERE true
ON CONFLICT(id) DO UPDATE SET day=excluded.day, amount=excluded.amount,
version=excluded.version, deleted=excluded.deleted WHERE excluded.version>target.version'''

def incremental_suite(candidate_sql=None):
    """Executes a candidate single SQL statement against an explicit fixed CDC contract."""
    sql=candidate_sql or UPSERT
    db=sqlite3.connect(':memory:')
    for table in ('incoming','target'):
        db.execute(f'CREATE TABLE {table}(id INTEGER PRIMARY KEY, day TEXT NOT NULL, amount INTEGER NOT NULL, version INTEGER NOT NULL, deleted INTEGER NOT NULL)')
    checks=[]
    def snapshot(): return [tuple(r) for r in db.execute('SELECT * FROM target ORDER BY id')]
    def load(batch,fail=False):
        db.execute('DELETE FROM incoming'); db.executemany('INSERT INTO incoming VALUES(?,?,?,?,?)',batch); db.commit()
        try:
            db.execute('BEGIN'); guarded(db,True); db.execute(sql)
            db.set_authorizer(None); db.set_progress_handler(None,0)
            if fail: raise RuntimeError('injected failure before commit')
            db.commit()
        except Exception:
            db.set_authorizer(None); db.set_progress_handler(None,0); db.rollback(); raise
    def check(name,expected):
        actual=snapshot(); checks.append({'check':name,'passed':actual==expected,'expected':copy.deepcopy(expected),'actual':actual})
    base=[(1,'2026-01-01',10,1,0),(2,'2026-01-02',20,1,0)]
    try:
        load(base); check('initial load',base)
        load(base); check('identical rerun',base)
        load([(3,'2026-01-03',30,1,0)]); check('new partition and preserved history',base+[(3,'2026-01-03',30,1,0)])
        load([(1,'2026-01-01',15,2,0),(4,'2026-01-01',40,1,0)])
        expected=[(1,'2026-01-01',15,2,0),base[1],(3,'2026-01-03',30,1,0),(4,'2026-01-01',40,1,0)]
        check('late arrival and historical update',expected)
        load([(1,'2026-01-09',999,2,1)]); check('equal version cannot mutate payload or partition',expected)
        load([(1,'2026-01-01',10,1,0)]); check('older version cannot overwrite newer',expected)
        load([(2,'2026-01-02',20,2,1)])
        expected[1]=(2,'2026-01-02',20,2,1); check('delete tombstone',expected)
        load([(2,'2026-01-02',20,1,0)]); check('stale replay cannot resurrect tombstone',expected)
        try: load([(5,'2026-01-04',50,1,0)],fail=True)
        except RuntimeError: pass
        check('partial failure rollback',expected)
        load([(5,'2026-01-04',50,1,0)]); expected+=[(5,'2026-01-04',50,1,0)]; check('recovery',expected)
        load(base); check('historical backfill preserves newer records',expected)
    except (sqlite3.Error,ValueError) as exc:
        checks.append({'check':'candidate execution','passed':False,'error':str(exc)})
    finally: db.close()
    return {'status':'passed' if all(c['passed'] for c in checks) else 'failed','checks':checks,'candidate':sql,'scope':'SQLite synthetic CDC fixture; day column models logical partitions, not physical warehouse partitions','contract':'Latest strictly greater version wins per id; equal versions are immutable; deletes retain tombstones.'}
