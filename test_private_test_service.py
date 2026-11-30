import unittest,tempfile,secrets,json,time,hmac,hashlib,threading,http.client
from pathlib import Path
from unittest.mock import Mock,patch
try:import stripe
except ImportError:raise unittest.SkipTest("Install commerce-requirements.txt")
import stripe_test_adapter as a,license_admin as admin
from activation import Activation
from private_test_service import LocalServer,RateLimit
class ServiceTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        pw=b'ephemeral-integration-test-only';key,self.pub=admin.generate(pw)
        self.secret='whsec_'+secrets.token_hex(32)
        cat={k:{'price_id':'price_'+k,'amount':100,'currency':'brl'} for k in a.SKU}
        self.mock=Mock();self.api=self.mock.v1.checkout.sessions
        self.sid='cs_test_LocalIntegration123'
        self.api.create.return_value={'id':self.sid,'url':'https://checkout.stripe.com/c/pay/test','livemode':False}
        with patch.object(a,'test_client',return_value=self.mock):
            self.adapter=a.Checkout(self.root/'test.db','sk_test_placeholder',self.secret,cat,key,pw,self.pub)
        self.admin=secrets.token_urlsafe(32);self.server=LocalServer(self.adapter,self.admin)
        self.thread=threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':.02},daemon=True);self.thread.start()
        self.addCleanup(self.stop)
    def stop(self):
        self.server.shutdown();self.server.server_close();self.thread.join(2)
    def post(self,path,payload,token=None,signature=None,extra=None):
        headers={'Content-Type':'application/json'}
        if token:headers['Authorization']='Bearer '+token
        if signature:headers['Stripe-Signature']=signature
        headers.update(extra or {})
        c=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=5)
        try:
            c.request('POST',path,payload if isinstance(payload,bytes) else json.dumps(payload).encode(),headers)
            r=c.getresponse();self.assertEqual(r.getheader('Cache-Control'),'no-store');return r.status,json.loads(r.read())
        finally:c.close()
    def order(self,sku='developer'):
        status,data=self.post('/test/orders',{'sku':sku},self.admin);self.assertEqual(status,201)
        return data
    def event(self,order,paid=True):
        self.api.retrieve.return_value={'livemode':False,'id':self.sid,'mode':'payment','client_reference_id':order['order_id'],'payment_status':'paid' if paid else 'unpaid','status':'complete','amount_total':100,'currency':'brl','payment_intent':'pi_Synthetic'}
        self.mock.v1.payment_intents.retrieve.return_value={'id':'pi_Synthetic','livemode':False,'status':'succeeded','amount_received':100,'currency':'brl','latest_charge':'ch_Synthetic'}
        self.mock.v1.charges.retrieve.return_value={'id':'ch_Synthetic','livemode':False,'payment_intent':'pi_Synthetic','paid':True,'captured':True,'amount':100,'currency':'brl','amount_refunded':0,'refunded':False}
        self.api.line_items.list.return_value={'has_more':False,'data':[{'quantity':1,'price':{'id':'price_developer'},'amount_total':100}]}
        raw=json.dumps({'id':'evt_local','object':'event','type':'checkout.session.completed','livemode':False,'data':{'object':{'id':self.sid}}}).encode()
        ts=int(time.time());sig=hmac.new(self.secret.encode(),str(ts).encode()+b'.'+raw,hashlib.sha256).hexdigest()
        return self.post('/test/webhook',raw,signature=f't={ts},v1={sig}')
    def test_end_to_end(self):
        order=self.order();claim={'order_id':order['order_id']};token=order['claim_token']
        self.assertEqual(self.post('/test/claim',claim,token),(202,{'state':'pending'}))
        self.assertEqual(self.event(order,False),(200,{'state':'pending'}))
        self.assertEqual(self.event(order),(200,{'state':'fulfilled'}))
        self.assertEqual(self.event(order),(200,{'state':'already_fulfilled'}))
        status,data=self.post('/test/claim',claim,token);self.assertEqual(status,200)
        self.assertEqual(self.post('/test/claim',claim,token),(200,data))
        p=self.root/'customer-test.json';p.write_text(json.dumps(data['license']),encoding='utf-8')
        activation=Activation(self.root,self.pub);activation.activate(p);activation.require(['developer'])
        with self.assertRaises(PermissionError):activation.require(['research'])
        self.assertEqual(activation.status()['mode'],'activated')
        with self.adapter.connect() as c:stored=c.execute('SELECT claim_hash FROM stripe_test_orders').fetchone()[0]
        self.assertEqual(stored,hashlib.sha256(token.encode()).hexdigest());self.assertNotEqual(stored,token)
    def test_recovery_rotation(self):
        order=self.order();claim={'order_id':order['order_id']}
        old=order['claim_token'];backup=order['recovery_token']
        self.assertEqual(self.post('/test/recover',claim,backup)[0],403)
        self.event(order)
        _,before=self.post('/test/claim',claim,old)
        status,rotated=self.post('/test/recover',claim,backup);self.assertEqual(status,200)
        self.assertEqual(self.post('/test/claim',claim,old)[0],403)
        self.assertEqual(self.post('/test/recover',claim,backup)[0],403)
        self.assertEqual(self.post('/test/claim',claim,rotated['claim_token']),(200,before))
        self.assertNotEqual(rotated['recovery_token'],backup)
        with self.adapter.connect() as c:
            hashes=c.execute('SELECT claim_hash,recovery_hash FROM stripe_test_orders').fetchone()
        self.assertEqual(hashes,tuple(hashlib.sha256(rotated[k].encode()).hexdigest() for k in ('claim_token','recovery_token')))
    def test_concurrent_recovery_single_winner(self):
        from concurrent.futures import ThreadPoolExecutor
        order=self.order();self.event(order)
        def attempt():
            try:return self.adapter.recover(order['order_id'],order['recovery_token'])
            except PermissionError:return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda _:attempt(),range(2)))
        self.assertEqual(sum(x is not None for x in results),1)
    def test_rate_limit(self):
        clock=[0.]
        self.server.limits['/test/claim']=RateLimit(2,60,lambda:clock[0])
        for _ in range(2):self.assertEqual(self.post('/test/claim',{},self.admin)[0],400)
        self.assertEqual(self.post('/test/claim',{},self.admin)[0],429)
        clock[0]=60
        self.assertEqual(self.post('/test/claim',{},self.admin)[0],400)
    def test_wrong_recovery(self):
        order=self.order();self.event(order)
        self.assertEqual(self.post('/test/recover',{'order_id':order['order_id']},order['claim_token'])[0],403)
    def test_refund_blocks_redelivery(self):
        order=self.order();self.event(order);claim={'order_id':order['order_id']}
        self.assertEqual(self.post('/test/claim',claim,order['claim_token'])[0],200)
        self.mock.v1.charges.retrieve.return_value.update(amount_refunded=100,refunded=True)
        self.assertEqual(self.post('/test/reconcile-refund',claim,order['claim_token'])[0],403)
        self.assertEqual(self.post('/test/reconcile-refund',claim,self.admin),(200,{'state':'refunded','amount_refunded':100}))
        self.assertEqual(self.post('/test/claim',claim,order['claim_token'])[0],403)
        self.assertEqual(self.post('/test/recover',claim,order['recovery_token'])[0],403)
    def test_wrong_claim(self):
        order=self.order();self.event(order)
        self.assertEqual(self.post('/test/claim',{'order_id':order['order_id']},secrets.token_urlsafe(32))[0],403)
        self.assertEqual(self.post('/test/claim',{'order_id':'0'*32},order['claim_token'])[0],403)
    def test_admin_and_origin(self):
        self.assertEqual(self.post('/test/orders',{'sku':'developer'},secrets.token_urlsafe(32))[0],403)
        self.assertEqual(self.post('/test/orders',{'sku':'developer'},self.admin,extra={'Origin':'https://example.invalid'})[0],403)
        self.assertEqual(self.post('/test/orders',{'sku':'developer'},self.admin,extra={'Host':'evil.invalid'})[0],403)
        self.api.create.assert_not_called()
    def test_bad_event(self):
        self.assertEqual(self.post('/test/webhook',{},signature='invalid')[0],403)
        self.api.retrieve.assert_not_called()
    def test_invalid_sku(self):
        self.assertEqual(self.post('/test/orders',{'sku':'not-a-team'},self.admin)[0],400)
        self.api.create.assert_not_called()
if __name__=='__main__':unittest.main()
