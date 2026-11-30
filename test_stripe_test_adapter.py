import unittest,tempfile,secrets,json,time,hmac,hashlib
from pathlib import Path
from unittest.mock import Mock,patch
try:
    import stripe
except ImportError:raise unittest.SkipTest("Install commerce-requirements.txt for Stripe adapter tests")
import stripe_test_adapter as a
import license_admin as admin,offline_license as l
class StripeTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.password=b'temporary-only-test-password'
        key,pub=admin.generate(self.password);self.pub=pub
        self.secret='whsec_'+secrets.token_hex(32)
        cat={k:{'price_id':'price_'+k,'amount':100,'currency':'brl'} for k in a.SKU}
        self.mock=Mock();self.api=self.mock.v1.checkout.sessions
        with patch.object(a,'test_client',return_value=self.mock):
            self.s=a.Checkout(Path(t.name)/'test.db','sk_test_placeholder',self.secret,cat,key,self.password,pub)
        self.ident=self.s.new_order('developer');self.sid='cs_test_Synthetic123'
        self.api.create.return_value={'id':self.sid,'url':'https://checkout.stripe.com/c/pay/test','livemode':False}
        self.s.create_session(self.ident)
        self.session={'livemode':False,'id':self.sid,'mode':'payment','client_reference_id':self.ident,'payment_status':'paid','status':'complete','amount_total':100,'currency':'brl','payment_intent':'pi_Synthetic'}
        self.api.retrieve.return_value=self.session
        self.mock.v1.payment_intents.retrieve.return_value={'id':'pi_Synthetic','livemode':False,'status':'succeeded','amount_received':100,'currency':'brl','latest_charge':'ch_Synthetic'}
        self.mock.v1.charges.retrieve.return_value={'id':'ch_Synthetic','livemode':False,'payment_intent':'pi_Synthetic','paid':True,'captured':True,'amount':100,'currency':'brl','amount_refunded':0,'refunded':False}
        self.api.line_items.list.return_value={'has_more':False,'data':[{'quantity':1,'price':{'id':'price_developer'},'amount_total':100}]}
        self.event={'id':'evt_synthetic','object':'event','type':'checkout.session.completed','livemode':False,'data':{'object':{'id':self.sid,'payment_status':'paid'}}}
    def signed(self,event=None,old=0):
        raw=json.dumps(event or self.event).encode();ts=int(time.time())-old
        sig=hmac.new(self.secret.encode(),str(ts).encode()+b'.'+raw,hashlib.sha256).hexdigest()
        return raw,f't={ts},v1={sig}'
    def handle(self):return self.s.handle(*self.signed())
    def test_sdk_methods(self):
        c=a.test_client("sk_test_placeholder")
        self.assertTrue(callable(c.v1.checkout.sessions.create))
        self.assertTrue(callable(c.v1.checkout.sessions.retrieve))
        self.assertTrue(callable(c.v1.checkout.sessions.line_items.list))
    def test_checkout_params(self):
        self.assertEqual(self.api.create.call_args.args[0]['line_items'],[{'price':'price_developer','quantity':1}])
        self.assertEqual(self.api.create.call_args.kwargs['options']['idempotency_key'],'einward-test-'+self.ident)
    def test_fulfillment(self):
        self.assertEqual(self.handle(),'fulfilled');self.assertEqual(self.handle(),'already_fulfilled')
        with self.s.connect() as c:doc=c.execute('SELECT license FROM stripe_test_orders WHERE id=?',(self.ident,)).fetchone()[0]
        self.assertEqual(l.verify(doc,self.pub)['teams'],['developer'])
    def test_sdk_objects(self):
        self.api.retrieve.return_value=stripe.StripeObject.construct_from(self.session,None)
        self.api.line_items.list.return_value=stripe.StripeObject.construct_from(self.api.line_items.list.return_value,None)
        self.assertEqual(self.handle(),'fulfilled')
    def test_invalid_signature(self):
        raw,_=self.signed()
        with self.assertRaises(stripe.SignatureVerificationError):self.s.handle(raw,'t=1,v1=bad')
        self.api.retrieve.assert_not_called()
    def test_old_signature(self):
        with self.assertRaises(stripe.SignatureVerificationError):self.s.handle(*self.signed(old=601))
    def test_live_key(self):
        with self.assertRaises(ValueError):a.test_client('sk_live_placeholder')
    def test_live_event(self):
        with self.assertRaises(ValueError):self.s.handle(*self.signed(dict(self.event,livemode=True)))
    def test_live_session(self):
        self.session['livemode']=True
        with self.assertRaises(ValueError):self.handle()
    def test_pending(self):
        self.session['payment_status']='unpaid';self.assertEqual(self.handle(),'pending')
    def test_refunded_before_fulfillment(self):
        self.mock.v1.charges.retrieve.return_value.update(amount_refunded=100,refunded=True)
        self.assertEqual(self.handle(),'refunded')
        with self.s.connect() as c:self.assertIsNone(c.execute('SELECT license FROM stripe_test_orders').fetchone()[0])
    def test_partial_review(self):
        self.mock.v1.charges.retrieve.return_value.update(amount_refunded=25)
        self.assertEqual(self.handle(),'partial_review')
        self.assertEqual(self.s.reconcile_refund(self.ident),{'state':'partial_review','amount_refunded':25})
    def test_refund_mismatch(self):
        self.mock.v1.charges.retrieve.return_value.update(payment_intent='pi_Other')
        with self.assertRaises(ValueError):self.handle()
    def test_refund_monotonic(self):
        self.mock.v1.charges.retrieve.return_value.update(amount_refunded=100,refunded=True)
        self.assertEqual(self.s.reconcile_refund(self.ident)['state'],'refunded')
        self.mock.v1.charges.retrieve.return_value.update(amount_refunded=0,refunded=False)
        self.assertEqual(self.handle(),'refunded')
    def test_wrong_amount(self):
        self.session['amount_total']=101
        with self.assertRaises(ValueError):self.handle()
    def test_wrong_currency(self):
        self.session['currency']='usd'
        with self.assertRaises(ValueError):self.handle()
    def test_wrong_item(self):
        self.api.line_items.list.return_value['data'][0]['price']['id']='price_all'
        with self.assertRaises(ValueError):self.handle()
    def test_wrong_reference(self):
        self.session['client_reference_id']='different'
        with self.assertRaises(ValueError):self.handle()
    def test_unknown_session(self):
        event=dict(self.event,data={'object':{'id':'cs_test_Unknown'}})
        with self.assertRaises(ValueError):self.s.handle(*self.signed(event))
if __name__=='__main__':unittest.main()
