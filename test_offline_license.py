import unittest,json,datetime,uuid
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
import offline_license as l
class LicenseTests(unittest.TestCase):
    def setUp(self):
        self.key=Ed25519PrivateKey.generate()
        self.public=l.b64(self.key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw))
        self.p={'schema':1,'product':'Einward','license_id':uuid.uuid4().hex,'teams':['developer','data'],'issued':'2026-01-01','expires':'2026-12-31'}
        self.today=datetime.date(2026,6,1)
    def document(self):return {'payload':self.p.copy(),'signature':l.b64(self.key.sign(l.payload(self.p)))}
    def test_permissions(self):
        p=l.verify(json.dumps(self.document()),self.public,self.today)
        self.assertTrue(l.permitted(p,['developer','data']))
        self.assertFalse(l.permitted(p,['developer','research']))
        self.assertFalse(l.permitted(p,[]))
    def test_tamper(self):
        doc=self.document();doc['payload']['teams']=['developer','data','research']
        with self.assertRaises(ValueError):l.verify(json.dumps(doc),self.public,self.today)
    def test_wrong_key(self):
        pub=l.b64(Ed25519PrivateKey.generate().public_key().public_bytes(Encoding.Raw,PublicFormat.Raw))
        with self.assertRaises(ValueError):l.verify(json.dumps(self.document()),pub,self.today)
    def test_dates(self):
        for day in [datetime.date(2025,12,31),datetime.date(2027,1,1)]:
            with self.assertRaises(ValueError):l.verify(json.dumps(self.document()),self.public,day)
    def test_duplicate(self):
        with self.assertRaises(ValueError):l.verify('{"payload":{},"payload":{},"signature":"bad"}',self.public,self.today)
    def test_all_teams(self):
        self.p['teams']=sorted(l.TEAMS);p=l.verify(json.dumps(self.document()),self.public,self.today)
        self.assertTrue(l.permitted(p,l.TEAMS))
    def test_invalid_team(self):
        self.p['teams']=['unknown']
        with self.assertRaises(ValueError):self.document()
    def test_no_expiry(self):
        self.p['expires']=None;self.assertTrue(l.verify(json.dumps(self.document()),self.public,datetime.date(2099,1,1)))
if __name__=='__main__':unittest.main()
