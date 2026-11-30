import unittest,json,tempfile,pathlib,hashlib
from unittest.mock import patch
import arithmetic_verifier as a,einward as e
class ArithmeticTests(unittest.TestCase):
    def setUp(self):self.spec=a.parse_spec('{"function":"add","cases":[{"args":[2,3],"expected":5},{"args":[-2,2],"expected":0},{"args":[0,0],"expected":0}]}')
    def test_correct(self):self.assertTrue(all(x['passed'] for x in a.verify('def add(a,b):\n return a+b',self.spec)))
    def test_wrong(self):self.assertFalse(all(x['passed'] for x in a.verify('def add(a,b):\n return a-b',self.spec)))
    def test_no_calls(self):self.assertFalse(all(x['passed'] for x in a.verify('def add(a,b):\n return abs(a+b)',self.spec)))
    def test_no_import(self):
        with self.assertRaises(ValueError):a.verify('import os\ndef add(a,b):\n return a+b',self.spec)
    def test_no_decorator(self):
        with self.assertRaises(ValueError):a.verify('@print\ndef add(a,b):\n return a+b',self.spec)
    def test_no_default(self):
        with self.assertRaises(ValueError):a.verify('def add(a,b=1):\n return a+b',self.spec)
    def test_no_exponent(self):self.assertFalse(a.verify('def add(a,b):\n return a**b',self.spec)[0]['passed'])
    def test_no_nonfinite(self):
        with self.assertRaises(ValueError):a.parse_spec('{"function":"f","cases":[{"args":[NaN],"expected":1}]}')
    def test_integrated(self):
        with tempfile.TemporaryDirectory() as t,patch.object(e,'DATA',pathlib.Path(t)),patch.object(e,'ART',pathlib.Path(t)):
            j=e.make_job('developer','Write add Python','local','eco',arithmetic_spec=self.spec)
            f=chr(96)*3; out=f+'python\ndef add(a,b):\n return a+b\n'+f
            e.execute(j,lambda *args:{'text':out,'tokens':1,'seconds':.1,'sha256':hashlib.sha256(out.encode()).hexdigest()})
            self.assertTrue(next(c for c in j['verification']['checks'] if c['check']=='Arithmetic behavior tests')['passed'])

class NormalizeTests(unittest.TestCase):
    def test_wrap_verified(self):
        import arithmetic_verifier as a,hashlib
        spec={'function':'area','cases':[{'args':[3,7],'expected':21},{'args':[0,9],'expected':0}]}
        raw='def area(a,b):\n    return a*b'
        r={'text':raw,'sha256':hashlib.sha256(raw.encode()).hexdigest()}
        n=a.normalize_delivery(r,spec)
        self.assertTrue(a.check_output(n['text'],spec)['passed'])
        self.assertEqual(n['raw_model_output'],raw)
        self.assertEqual(n['raw_model_sha256'],r['sha256'])
        for bad in ['Explanation: '+raw,'def area(a,b):\n    return a+b','import os\n'+raw]:
            self.assertEqual(a.normalize_delivery({'text':bad},spec),{'text':bad})
        self.assertEqual(a.normalize_delivery(dict(r,truncated=True),spec),dict(r,truncated=True))

if __name__=='__main__':unittest.main()
