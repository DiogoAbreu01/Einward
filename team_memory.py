"""User-approved, local team memory. No automatic ingestion of model output."""
import sqlite3,re,time,uuid,hashlib
from contextlib import contextmanager
from pathlib import Path
class Memory:
    def __init__(self,path):
        self.path=Path(path)
        with self.connect() as c:
            c.execute("CREATE TABLE IF NOT EXISTS notes(id TEXT PRIMARY KEY,team TEXT NOT NULL,title TEXT NOT NULL,body TEXT NOT NULL,created REAL NOT NULL,sha256 TEXT NOT NULL)")
    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.path,timeout=5)
        try:
            with c:yield c
        finally:c.close()
    def add(self,team,title,body):
        title=title.strip();body=body.strip()
        if not team or not 1<=len(title)<=100 or not 1<=len(body)<=3000:raise ValueError('Invalid memory note')
        ident=uuid.uuid4().hex;digest=hashlib.sha256(body.encode()).hexdigest()
        with self.connect() as c:
            if c.execute('SELECT count(*) FROM notes').fetchone()[0]>=500:raise ValueError('Memory limit: 500 notes')
            c.execute('INSERT INTO notes VALUES(?,?,?,?,?,?)',(ident,team,title,body,time.time(),digest))
        return ident
    def list(self,team):
        with self.connect() as c:
            c.row_factory=sqlite3.Row
            return [dict(r) for r in c.execute('SELECT * FROM notes WHERE team=? ORDER BY created DESC',(team,))]
    def delete(self,team,ident):
        with self.connect() as c:return c.execute('DELETE FROM notes WHERE team=? AND id=?',(team,ident)).rowcount==1
    def search(self,team,query,limit=3):
        tokens=set(re.findall(r'\w{3,}',query.casefold()))
        ranked=[]
        for r in self.list(team):
            words=set(re.findall(r'\w{3,}',(r['title']+' '+r['body']).casefold()))
            score=len(tokens&words)
            if score:ranked.append((score,r['created'],r))
        return [r for _,_,r in sorted(ranked,key=lambda x:(x[0],x[1]),reverse=True)[:max(0,min(5,limit))]]
    def selected(self,team,ids):
        if not isinstance(ids,list) or len(ids)>3 or len(set(ids))!=len(ids):raise ValueError('Select at most three notes')
        byid={r['id']:r for r in self.list(team)}
        if any(i not in byid for i in ids):raise ValueError('Memory not found in this team')
        return [byid[i] for i in ids]
