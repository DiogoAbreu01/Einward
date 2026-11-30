import unittest,tempfile,pathlib,json
from unittest.mock import patch
import einward as e, workflow_quality as q,model_manager as m
class QualityTests(unittest.TestCase):
    def test_goal_preserved(self):
        j=e.make_job('developer','Write function alpha','local','eco',criteria=['alpha'])
        j['steps']=[{'role':'plan','text':'x'*10000},{'role':'draft','text':'ACTUAL DRAFT'+'y'*10000},{'role':'review','text':'review'}]
        text=q.context_for(j,3,4300);self.assertIn(j['goal'],text);self.assertIn('ACTUAL DRAFT',text);self.assertLessEqual(len(text),4300)
    def test_length_rejected(self):
        with self.assertRaises(ValueError):e.make_job('developer','x'*5000,'local','eco')
    def test_literal(self):
        j=e.make_job('data','sum','local','eco',criteria=['sum 6','mean 3']);j['steps']=[{'text':'SUM 6','truncated':True}]
        self.assertEqual([c['passed'] for c in q.checks(j)],[True,False,False])
    def test_evidence_report(self):
        r=q.evidence_report([{'file':'bad.py','sha256':'abc','characters':12,'python_syntax':False}])
        self.assertIn('INVALID (syntax error)',r)
    def test_recommendation(self):
        models=[{'name':'small','bytes':2*2**30},{'name':'large','bytes':5*2**30}]
        self.assertEqual(m.recommended(models,6),'small');self.assertIsNone(m.recommended(models,3))
    def test_recover(self):
        with tempfile.TemporaryDirectory() as t,patch.object(e,'DATA',pathlib.Path(t)):
            j=e.make_job('universal','x','local','eco');j['status']='running';e.save(j);e.recover_interrupted()
            self.assertEqual(json.loads((e.DATA/(j['id']+'.json')).read_text())['status'],'interrupted')
    def test_unlisted_model(self):
        with self.assertRaises(ValueError):m.pull('not-approved',lambda *a:None)
if __name__=='__main__':unittest.main()
