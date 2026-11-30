import unittest,tempfile,pathlib,zipfile,hashlib
from setup_windows import extract_verified
class SetupTests(unittest.TestCase):
    def make(self,root,files):
        p=root/'test.zip'
        with zipfile.ZipFile(p,'w') as z:
            for name,data in files:z.writestr(name,data)
        return p,hashlib.sha256(p.read_bytes()).hexdigest()
    def test_valid(self):
        with tempfile.TemporaryDirectory() as t:
            r=pathlib.Path(t);p,h=self.make(r,[('Einward/Einward.exe',b'test')]);extract_verified(p,r/'out',h);self.assertTrue((r/'out/Einward/Einward.exe').exists())
    def test_traversal(self):
        with tempfile.TemporaryDirectory() as t:
            r=pathlib.Path(t);p,h=self.make(r,[('../outside',b'x')])
            with self.assertRaises(ValueError):extract_verified(p,r/'out',h)
            self.assertFalse((r/'outside').exists())
    def test_hash(self):
        with tempfile.TemporaryDirectory() as t:
            r=pathlib.Path(t);p,h=self.make(r,[('Einward/Einward.exe',b'x')])
            with self.assertRaises(ValueError):extract_verified(p,r/'out','bad')
    def test_no_exe(self):
        with tempfile.TemporaryDirectory() as t:
            r=pathlib.Path(t);p,h=self.make(r,[('Einward/README.md',b'x')])
            with self.assertRaises(ValueError):extract_verified(p,r/'out',h)
if __name__=='__main__':unittest.main()
