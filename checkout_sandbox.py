"""LOCAL TEST HARNESS ONLY. No provider, network, live price, or production issuer.
Demonstrates authenticated simulated confirmation, exact amount/currency match,
idempotent license fulfillment and atomic persistence. Not a real webhook handler."""
import json,hmac,hashlib,sqlite3,uuid,re,datetime
from contextlib import contextmanager
import license_admin as admin
import offline_license as lic
class Sandbox:
    def __init__(self,db,secret,encrypted_test_key,password,public_key):
        if not isinstance(secret,bytes) or len(secret)<32:raise ValueError('Use an ephemeral test secret')
        self.db=db;self.secret=secret;self.key=encrypted_test_key;self.password=password;self.public_key=public_key
        with self.connect() as c:
            c.execute('CREATE TABLE IF NOT EXISTS sandbox_orders(id TEXT PRIMARY KEY, teams TEXT NOT NULL, amount INTEGER NOT NULL, currency TEXT NOT NULL, license TEXT, event TEXT UNIQUE)')
    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.db,timeout=10)
        try:
            with c:yield c
        finally:c.close()
    def order(self,teams,amount,currency='BRL'):
        if not isinstance(teams,list) or not teams or any(not isinstance(x,str) or x not in lic.TEAMS for x in teams) or len(set(teams))!=len(teams):raise ValueError('Invalid product selection')
        if type(amount) is not int or not 1<=amount<=100000000 or currency not in ('BRL','USD','EUR'):raise ValueError('Invalid synthetic amount')
        ident=uuid.uuid4().hex
        with self.connect() as c:c.execute('INSERT INTO sandbox_orders VALUES(?,?,?,?,NULL,NULL)',(ident,json.dumps(sorted(teams)),amount,currency))
        return ident
    def signature(self,body):
        return hmac.new(self.secret,body,hashlib.sha256).hexdigest()
    def confirm(self,body,signature):
        if not isinstance(body,bytes) or len(body)>4096 or not isinstance(signature,str) or not hmac.compare_digest(self.signature(body),signature):raise ValueError('Invalid sandbox confirmation signature')
        p=json.loads(body,object_pairs_hook=lic.unique)
        if not isinstance(p,dict) or set(p)!={'mode','event_id','order_id','status','amount','currency'} or p['mode']!='synthetic-test' or p['status']!='paid':raise ValueError('Not a paid synthetic confirmation')
        for k in ('event_id','order_id'):
            if not isinstance(p[k],str) or not re.fullmatch('[a-f0-9]{32}',p[k]):raise ValueError('Invalid identifier')
        if type(p['amount']) is not int:raise ValueError('Invalid amount type')
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute('SELECT teams,amount,currency,license,event FROM sandbox_orders WHERE id=?',(p['order_id'],)).fetchone()
            if not row or row[1]!=p['amount'] or row[2]!=p['currency']:raise ValueError('Order or payment mismatch')
            if row[3]:
                if row[4]!=p['event_id']:raise ValueError('Order already fulfilled by different event')
                return row[3]
            if c.execute('SELECT id FROM sandbox_orders WHERE event=?',(p['event_id'],)).fetchone():raise ValueError('Event already used')
            doc=admin.issue(self.key,self.password,json.loads(row[0]))
            lic.verify(doc,self.public_key)
            c.execute('UPDATE sandbox_orders SET license=?,event=? WHERE id=?',(doc,p['event_id'],p['order_id']))
            return doc
