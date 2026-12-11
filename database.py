import sqlite3, json, os
from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing
from validator import check

DEFAULT_DB=Path(os.getenv('IDP_DB','data/documents.db'))

def connect(path=DEFAULT_DB):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(path,timeout=10); c.row_factory=sqlite3.Row
    c.execute('''CREATE TABLE IF NOT EXISTS documents (
       id INTEGER PRIMARY KEY, digest TEXT NOT NULL UNIQUE, business_key TEXT NOT NULL UNIQUE,
       filename TEXT NOT NULL, engine TEXT NOT NULL, reviewer TEXT NOT NULL,
       approved_at TEXT NOT NULL, payload TEXT NOT NULL)''')
    return c

def business_key(doc):
    return json.dumps([doc.document_type,doc.vendor.casefold().strip(),doc.number.casefold().strip()],ensure_ascii=False)

def save(result,reviewer,path=DEFAULT_DB):
    if not reviewer.strip(): raise ValueError('Reviewer name required.')
    if not result.document or check(result.document,result.text): raise ValueError('Document has unresolved validation issues.')
    doc=result.document
    try:
        with closing(connect(path)) as c, c:
            cur=c.execute('INSERT INTO documents(digest,business_key,filename,engine,reviewer,approved_at,payload) VALUES(?,?,?,?,?,?,?)',
                (result.digest,business_key(doc),result.filename,result.engine,reviewer.strip(),datetime.now(timezone.utc).isoformat(),doc.model_dump_json()))
            return cur.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError('Duplicate file or vendor/document number already approved.') from None

def records(path=DEFAULT_DB):
    with closing(connect(path)) as c:
        return [dict(id=r['id'],filename=r['filename'],engine=r['engine'],reviewer=r['reviewer'],approved_at=r['approved_at'],**json.loads(r['payload'])) for r in c.execute('SELECT * FROM documents ORDER BY id DESC')]
