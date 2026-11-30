"""Stripe TEST MODE adapter for a future private service.
No HTTP endpoint, live keys, production prices or production issuer.
Never expose this module as a public service without independent review."""
import json,sqlite3,uuid,re,secrets,hashlib,hmac
from contextlib import contextmanager
from urllib.parse import urlsplit
import stripe
import offline_license as lic
import license_admin as admin
SITE='https://diogoabreu01.github.io/Einward/'
SKU={t:[t] for t in sorted(lic.TEAMS)}
SKU['all']=sorted(lic.TEAMS)
def mapping(obj):
    return obj if isinstance(obj,dict) else obj.to_dict()
def test_client(key):
    if not isinstance(key,str) or not key.startswith('sk_test_'):raise ValueError('Stripe test secret key required')
    return stripe.StripeClient(key)
def validate_catalog(catalog):
    if not isinstance(catalog,dict) or set(catalog)!=set(SKU):raise ValueError('Eight test price mappings required')
    seen=set()
    for p in catalog.values():
        if not isinstance(p,dict) or set(p)!={'price_id','amount','currency'}:raise ValueError('Invalid test price mapping')
        if not isinstance(p['price_id'],str) or not re.fullmatch(r'price_[A-Za-z0-9]+',p['price_id']) or p['price_id'] in seen:raise ValueError('Invalid or duplicate price ID')
        if type(p['amount']) is not int or not 1<=p['amount']<=100000000 or p['currency'] not in ('brl','usd','eur'):raise ValueError('Invalid test price')
        seen.add(p['price_id'])
    return json.loads(json.dumps(catalog))
class Checkout:
    def __init__(self,db,key,webhook_secret,catalog,issuer_key,password,issuer_public):
        self.client=test_client(key)
        if not isinstance(webhook_secret,str) or not webhook_secret.startswith('whsec_'):raise ValueError('Test webhook secret required')
        self.secret=webhook_secret;self.catalog=validate_catalog(catalog);self.db=db
        self.issuer_key=issuer_key;self.password=password;self.public=issuer_public
        with self.connect() as c:
            c.execute('CREATE TABLE IF NOT EXISTS stripe_test_orders(id TEXT PRIMARY KEY, sku TEXT NOT NULL, price TEXT NOT NULL, amount INTEGER NOT NULL, currency TEXT NOT NULL, session TEXT UNIQUE, license TEXT)')
            columns={r[1] for r in c.execute('PRAGMA table_info(stripe_test_orders)')}
            if 'claim_hash' not in columns:c.execute('ALTER TABLE stripe_test_orders ADD COLUMN claim_hash TEXT')
            if 'recovery_hash' not in columns:c.execute('ALTER TABLE stripe_test_orders ADD COLUMN recovery_hash TEXT')
            if 'refund_amount' not in columns:c.execute('ALTER TABLE stripe_test_orders ADD COLUMN refund_amount INTEGER NOT NULL DEFAULT 0')
    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.db,timeout=10)
        try:
            with c:yield c
        finally:c.close()
    def new_order(self,sku):
        if sku not in SKU:raise ValueError('Unknown SKU')
        p=self.catalog[sku];ident=uuid.uuid4().hex
        with self.connect() as c:c.execute('INSERT INTO stripe_test_orders(id,sku,price,amount,currency,session,license) VALUES(?,?,?,?,?,NULL,NULL)',(ident,sku,p['price_id'],p['amount'],p['currency']))
        return ident
    def new_claim_order(self,sku):
        if not isinstance(sku,str) or sku not in SKU:raise ValueError('Unknown SKU')
        p=self.catalog[sku];ident=uuid.uuid4().hex;token=secrets.token_urlsafe(32)
        digest=hashlib.sha256(token.encode('ascii')).hexdigest()
        with self.connect() as c:
            c.execute('INSERT INTO stripe_test_orders(id,sku,price,amount,currency,claim_hash) VALUES(?,?,?,?,?,?)',(ident,sku,p['price_id'],p['amount'],p['currency'],digest))
        return ident,token
    def new_recoverable_order(self,sku):
        if not isinstance(sku,str) or sku not in SKU:raise ValueError('Unknown SKU')
        p=self.catalog[sku];ident=uuid.uuid4().hex
        token,recovery=secrets.token_urlsafe(32),secrets.token_urlsafe(32)
        digest=lambda x:hashlib.sha256(x.encode('ascii')).hexdigest()
        with self.connect() as c:
            c.execute('INSERT INTO stripe_test_orders(id,sku,price,amount,currency,claim_hash,recovery_hash) VALUES(?,?,?,?,?,?,?)',(ident,sku,p['price_id'],p['amount'],p['currency'],digest(token),digest(recovery)))
        return ident,token,recovery
    def recover(self,ident,recovery):
        if not isinstance(ident,str) or not re.fullmatch(r'[a-f0-9]{32}',ident) or not isinstance(recovery,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',recovery):raise PermissionError('Recovery denied')
        digest=lambda x:hashlib.sha256(x.encode('ascii')).hexdigest()
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute('SELECT recovery_hash,license,refund_amount FROM stripe_test_orders WHERE id=?',(ident,)).fetchone()
            if not row or not row[0] or not hmac.compare_digest(row[0],digest(recovery)) or not row[1] or row[2]>0:raise PermissionError('Recovery denied')
            lic.verify(row[1],self.public)
            token,new_recovery=secrets.token_urlsafe(32),secrets.token_urlsafe(32)
            c.execute('UPDATE stripe_test_orders SET claim_hash=?,recovery_hash=? WHERE id=?',(digest(token),digest(new_recovery),ident))
        return token,new_recovery
    def claim(self,ident,token):
        if not isinstance(ident,str) or not re.fullmatch(r'[a-f0-9]{32}',ident) or not isinstance(token,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',token):raise PermissionError('Claim denied')
        digest=hashlib.sha256(token.encode('ascii')).hexdigest()
        with self.connect() as c:
            row=c.execute('SELECT claim_hash,license,refund_amount FROM stripe_test_orders WHERE id=?',(ident,)).fetchone()
        if not row or not row[0] or not hmac.compare_digest(row[0],digest):raise PermissionError('Claim denied')
        if row[2]>0:raise PermissionError('Claim denied')
        if not row[1]:return None
        lic.verify(row[1],self.public)
        return row[1]
    def create_session(self,ident):
        with self.connect() as c:row=c.execute('SELECT sku,price,amount,currency,session FROM stripe_test_orders WHERE id=?',(ident,)).fetchone()
        if row is None or row[4]:raise ValueError('Unknown order or session already assigned')
        s=self.client.v1.checkout.sessions.create({'mode':'payment','payment_method_types':['card'],'line_items':[{'price':row[1],'quantity':1}],'client_reference_id':ident,'success_url':SITE+'?checkout=test-complete','cancel_url':SITE+'?checkout=test-cancelled'},options={'idempotency_key':'einward-test-'+ident})
        s=mapping(s);sid=s.get('id','');url=s.get('url','')
        if s.get('livemode') is not False or not re.fullmatch(r'cs_test_[A-Za-z0-9]+',sid):raise ValueError('Not a test session')
        u=urlsplit(url)
        if u.scheme!='https' or u.netloc!='checkout.stripe.com':raise ValueError('Unexpected checkout URL')
        with self.connect() as c:
            if c.execute('UPDATE stripe_test_orders SET session=? WHERE id=? AND session IS NULL',(sid,ident)).rowcount!=1:raise ValueError('Session already assigned')
        return url
    def verified_refund(self,s,amount,currency):
        pi=s.get('payment_intent')
        if not isinstance(pi,str) or not re.fullmatch(r'pi_[A-Za-z0-9]+',pi):raise ValueError('Missing payment intent')
        intent=mapping(self.client.v1.payment_intents.retrieve(pi))
        ch=intent.get('latest_charge')
        if intent.get('livemode') is not False or intent.get('id')!=pi or intent.get('status')!='succeeded' or intent.get('amount_received')!=amount or intent.get('currency')!=currency or not isinstance(ch,str) or not re.fullmatch(r'ch_[A-Za-z0-9]+',ch):raise ValueError('Payment intent mismatch')
        charge=mapping(self.client.v1.charges.retrieve(ch))
        r=charge.get('amount_refunded')
        if charge.get('livemode') is not False or charge.get('id')!=ch or charge.get('payment_intent')!=pi or charge.get('paid') is not True or charge.get('captured') is not True or charge.get('amount')!=amount or charge.get('currency')!=currency or type(r) is not int or not 0<=r<=amount:raise ValueError('Charge mismatch')
        if charge.get('refunded') is not (r==amount):raise ValueError('Refund state mismatch')
        return r
    def reconcile_refund(self,ident):
        if not isinstance(ident,str) or not re.fullmatch(r'[a-f0-9]{32}',ident):raise ValueError('Invalid order')
        with self.connect() as c:row=c.execute('SELECT session,amount,currency FROM stripe_test_orders WHERE id=?',(ident,)).fetchone()
        if not row or not row[0]:raise ValueError('Unknown session')
        sid,amount,currency=row
        s=mapping(self.client.v1.checkout.sessions.retrieve(sid))
        if s.get('livemode') is not False or s.get('id')!=sid or s.get('mode')!='payment' or s.get('client_reference_id')!=ident or s.get('amount_total')!=amount or s.get('currency')!=currency:raise ValueError('Session mismatch')
        if s.get('payment_status')!='paid' or s.get('status')!='complete':return {'state':'pending'}
        refund=self.verified_refund(s,amount,currency)
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            c.execute('UPDATE stripe_test_orders SET refund_amount=max(refund_amount,?) WHERE id=?',(refund,ident))
            refund=c.execute('SELECT refund_amount FROM stripe_test_orders WHERE id=?',(ident,)).fetchone()[0]
        return {'state':'refunded' if refund==amount else 'partial_review' if refund else 'no_refund','amount_refunded':refund}
    def handle(self,raw,signature):
        if not isinstance(raw,bytes) or len(raw)>262144:raise ValueError('Invalid event body')
        event=mapping(stripe.Webhook.construct_event(raw,signature,self.secret,tolerance=300))
        if event.get('livemode') is not False:raise ValueError('Live events forbidden')
        if event.get('type') not in ('checkout.session.completed','checkout.session.async_payment_succeeded'):return 'ignored'
        sid=event['data']['object']['id']
        if not isinstance(sid,str) or not re.fullmatch(r'cs_test_[A-Za-z0-9]+',sid):raise ValueError('Not a test session')
        with self.connect() as c:row=c.execute('SELECT id,sku,price,amount,currency FROM stripe_test_orders WHERE session=?',(sid,)).fetchone()
        if row is None:raise ValueError('Unknown session')
        ident,sku,price,amount,currency=row
        # Independently retrieve state from Stripe, not browser or event-supplied payment fields.
        s=mapping(self.client.v1.checkout.sessions.retrieve(sid))
        if s.get('livemode') is not False or s.get('id')!=sid or s.get('mode')!='payment' or s.get('client_reference_id')!=ident:raise ValueError('Session mismatch')
        if s.get('payment_status')!='paid' or s.get('status')!='complete':return 'pending'
        if s.get('amount_total')!=amount or s.get('currency')!=currency:raise ValueError('Payment amount/currency mismatch')
        items=mapping(self.client.v1.checkout.sessions.line_items.list(sid,{'limit':2}))
        data=items.get('data',[])
        if items.get('has_more') is not False or len(data)!=1 or data[0].get('quantity')!=1 or (data[0].get('price') or {}).get('id')!=price or data[0].get('amount_total')!=amount:raise ValueError('Line item mismatch')
        refund=self.verified_refund(s,amount,currency)
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            c.execute('UPDATE stripe_test_orders SET refund_amount=max(refund_amount,?) WHERE id=?',(refund,ident))
            previous,refund=c.execute('SELECT license,refund_amount FROM stripe_test_orders WHERE id=?',(ident,)).fetchone()
            if refund:return 'refunded' if refund==amount else 'partial_review'
            if previous:return 'already_fulfilled'
            doc=admin.issue(self.issuer_key,self.password,SKU[sku])
            lic.verify(doc,self.public)
            c.execute('UPDATE stripe_test_orders SET license=? WHERE id=?',(doc,ident))
        # No license material in webhook response; separate authenticated claim.
        return 'fulfilled'
