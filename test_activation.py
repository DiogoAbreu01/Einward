import tempfile,unittest,json,datetime,uuid
from pathlib import Path
from unittest.mock import patch
from activation import Activation
import offline_license as l,license_admin as admin,einward as e,team_workflow as w
from cryptography.hazmat.primitives.serialization import load_pem_private_key
class ActivationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.password=b'temporary-test-password'
        self.pem,self.pub=admin.generate(self.password)
        self.doc=admin.issue(self.pem,self.password,['developer','data'])
        self.file=self.root/'sample.json';self.file.write_text(self.doc,encoding='utf-8')
    def test_beta_unlocked(self):
        a=Activation(self.root);self.assertEqual(a.status()['mode'],'beta');a.require(l.TEAMS)
        with self.assertRaises(ValueError):a.activate(self.file)
    def test_activation(self):
        a=Activation(self.root,self.pub);self.assertEqual(a.status()['mode'],'inactive')
        with self.assertRaises(PermissionError):a.require(['developer'])
        a.activate(self.file);self.assertEqual(a.status()['mode'],'activated')
        a.require(['developer','data'])
        with self.assertRaises(PermissionError):a.require(['research'])
        a.deactivate();self.assertEqual(a.status()['mode'],'inactive')
    def test_tamper(self):
        a=Activation(self.root,self.pub);a.activate(self.file)
        original=a.path.read_bytes()
        doc=json.loads(self.doc);doc['payload']['teams'].append('research');self.file.write_text(json.dumps(doc))
        with self.assertRaises(ValueError):a.activate(self.file)
        self.assertEqual(a.path.read_bytes(),original)
        a.path.write_text(json.dumps(doc));self.assertEqual(a.status()['mode'],'invalid')
    def test_encrypted_key(self):
        self.assertIn(b'ENCRYPTED PRIVATE KEY',self.pem)
        with self.assertRaises(ValueError):load_pem_private_key(self.pem,b'wrong-password')
        with self.assertRaises(ValueError):admin.generate(b'too-short')
    def test_exclusive_write(self):
        with self.assertRaises(FileExistsError):admin.exclusive(self.file,b'new')
    def test_core_gate(self):
        a=Activation(self.root,self.pub);a.activate(self.file)
        with patch.object(e,'DATA',self.root),patch.object(e,'ART',self.root),patch.object(e,'Activation',lambda _:a):
            j=e.make_job('research','Write a plan','local','eco')
            e.execute(j,lambda *args:self.fail('Unauthorized generation'))
            self.assertEqual(j['status'],'failed');self.assertIn('not activated',j['error'])
    def test_workflow_gate(self):
        a=Activation(self.root,self.pub);a.activate(self.file)
        plan=[{'id':'a','team':'developer','goal':'Draft','depends_on':[],'criteria':[]},{'id':'b','team':'research','goal':'Review','depends_on':['a'],'criteria':[]}]
        with patch.object(e,'DATA',self.root),patch.object(e,'ART',self.root),patch('activation.Activation',lambda _:a):
            j=w.make('Draft and review','local','eco',plan);j['approved']=True
            w.execute(j,e,lambda *args:self.fail('Unauthorized workflow'))
            self.assertEqual(j['status'],'failed');self.assertEqual(j['tasks'],{})
if __name__=='__main__':unittest.main()
