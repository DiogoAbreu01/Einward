import unittest,tempfile,json,uuid,secrets
from pathlib import Path
import checkout_sandbox as s,license_admin as a,offline_license as l
class CheckoutTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.password=b'ephemeral-test-only-password';key,self.pub=a.generate(self.password)
        self.s=s.Sandbox(Path(t.name)/'sandbox.db',secrets.token_bytes(32),key,self.password,self.pub)
        self.order=self.s.order(['developer','data'],100,'BRL')
        self.event={'mode':'synthetic-test','event_id':uuid.uuid4().hex,'order_id':self.order,'status':'paid','amount':100,'currency':'BRL'}
    def confirm(self,event=None,signature=None):
        body=json.dumps(event or self.event).encode()
        return self.s.confirm(body,self.s.signature(body) if signature is None else signature)
    def test_fulfillment(self):
        doc=self.confirm();p=l.verify(doc,self.pub)
        self.assertTrue(l.permitted(p,['developer','data']));self.assertFalse(l.permitted(p,['research']))
        self.assertEqual(doc,self.confirm())
    def test_invalid_signature(self):
        with self.assertRaises(ValueError):self.confirm(signature='invalid')
    def test_amount(self):
        with self.assertRaises(ValueError):self.confirm(dict(self.event,amount=101))
    def test_currency(self):
        with self.assertRaises(ValueError):self.confirm(dict(self.event,currency='USD'))
    def test_unpaid(self):
        with self.assertRaises(ValueError):self.confirm(dict(self.event,status='pending'))
    def test_live_rejected(self):
        with self.assertRaises(ValueError):self.confirm(dict(self.event,mode='live'))
    def test_duplicate_different_order(self):
        self.confirm();other=self.s.order(['research'],100)
        with self.assertRaises(ValueError):self.confirm(dict(self.event,order_id=other))
    def test_second_event(self):
        self.confirm()
        with self.assertRaises(ValueError):self.confirm(dict(self.event,event_id=uuid.uuid4().hex))
    def test_invalid_product(self):
        with self.assertRaises(ValueError):self.s.order(['fake'],100)
if __name__=='__main__':unittest.main()
