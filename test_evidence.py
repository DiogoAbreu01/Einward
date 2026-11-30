import unittest,tempfile,hashlib,json, pathlib
from unittest.mock import patch
import evidence_tools as e, einward as w
class EvidenceTests(unittest.TestCase):
    def item(self,name,text):return {'name':name,'text':text,'sha256':hashlib.sha256(text.encode()).hexdigest()}
    def test_csv(self):
        x=e.evidence([self.item('a.csv','name,value\nA,2\nB,4\n')])[0]
        self.assertEqual(x['rows'],2);self.assertEqual(x['numeric']['value']['mean'],3)
    def test_json(self):
        self.assertEqual(e.evidence([self.item('a.json','[1,2]')])[0]['items'],2)
        self.assertIn('parse_error',e.evidence([self.item('a.json','[')])[0])
    def test_python(self):
        self.assertFalse(e.evidence([self.item('a.py','def broken(')])[0]['python_syntax'])
    def test_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=chr(96)*3; out=f+'python\nprint(1)\n'+f
            j={'id':'a'*32,'goal':'Python code','team':'developer','steps':[{'text':out,'sha256':hashlib.sha256(out.encode()).hexdigest()}]}
            a=e.deliver(pathlib.Path(tmp),j)
            self.assertEqual(len(a),3);self.assertTrue((pathlib.Path(tmp)/('a'*32)/'artifact-01.py').exists())
            self.assertTrue(all(x['passed'] for x in e.validate(j)['checks']))
    def test_missing_artifact(self):
        j={'team':'developer','goal':'Python code','steps':[{'text':'No code','sha256':hashlib.sha256(b'No code').hexdigest()}]}
        self.assertFalse(e.validate(j)['checks'][-1]['passed'])
    def test_tamper(self):
        j={'team':'universal','goal':'x','steps':[{'text':'x','sha256':'fake'}]}
        self.assertFalse(e.validate(j)['checks'][0]['passed'])
    def test_budget(self):
        with patch.object(w,'memory',return_value={'free_gib':5,'total_gib':16}), patch.object(w,'ollama',return_value={'models':[]}):
            with self.assertRaises(RuntimeError):w.allowed_model('large',[{'name':'large','bytes':5*2**30}],'eco')
    def test_resident(self):
        with patch.object(w,'memory',return_value={'free_gib':3,'total_gib':16}), patch.object(w,'ollama',return_value={'models':[{'name':'large','context_length':2048}]}):
            self.assertEqual(w.allowed_model('large',[{'name':'large','bytes':4*2**30}],'eco')['name'],'large')
            with self.assertRaises(RuntimeError):w.allowed_model('large',[{'name':'large','bytes':4*2**30}],'deep')
    def test_invalid_profile(self):
        with self.assertRaises(ValueError): w.make_job('developer','x','local','invalid')
if __name__=='__main__':unittest.main()
