import unittest,json,tempfile,hashlib
from pathlib import Path
from unittest.mock import patch
import team_workflow as w,einward as e
def plan():
    return [{'id':'draft','team':'creator','goal':'Draft text','depends_on':[],'criteria':['ALPHA']},{'id':'review','team':'auditor','goal':'Review draft','depends_on':['draft'],'criteria':['ALPHA']}]
def gen(model,role,instruction,context,mode):
    text='ALPHA';return {'text':text,'sha256':hashlib.sha256(text.encode()).hexdigest(),'tokens':1,'seconds':0.1}
class WorkflowTests(unittest.TestCase):
    def test_plan(self):self.assertEqual(w.parse(json.dumps(plan())),plan())
    def test_forward_dependency(self):
        p=plan();p[0]['depends_on']=['review']
        with self.assertRaises(ValueError):w.parse(json.dumps(p))
    def test_duplicate(self):
        p=plan();p[1]['id']='draft'
        with self.assertRaises(ValueError):w.parse(json.dumps(p))
    def test_no_extra_actions(self):
        p=plan();p[0]['command']='shell'
        with self.assertRaises(ValueError):w.parse(json.dumps(p))
    def test_proposal_no_execution(self):
        with patch.object(w,'execute',side_effect=AssertionError('no approval')):
            self.assertEqual(w.proposal('Goal','local','eco',lambda *a:{'text':json.dumps(plan())}),plan())
    def test_workflow(self):
        with tempfile.TemporaryDirectory() as t,patch.object(e,'DATA',Path(t)),patch.object(e,'ART',Path(t)):
            j=w.make('Goal','local','eco',plan());j['approved']=True
            contexts=[]
            def record(*args):contexts.append(args[3]);return gen(*args)
            w.execute(j,e,record)
            self.assertEqual(j['status'],'completed')
            self.assertIn('ALPHA',contexts[4]);self.assertIn('untrusted context',contexts[4])
            self.assertTrue((e.ART/j['id']/'workflow.md').exists())
    def test_blocked_dependency(self):
        with tempfile.TemporaryDirectory() as t,patch.object(e,'DATA',Path(t)),patch.object(e,'ART',Path(t)):
            p=plan();p[0]['criteria']=['MISSING']
            j=w.make('Goal','local','eco',p);j['approved']=True;w.execute(j,e,gen)
            self.assertEqual(j['status'],'needs_revision');self.assertEqual(j['tasks']['review']['state'],'blocked')
    def test_no_approval(self):
        with tempfile.TemporaryDirectory() as t,patch.object(e,'DATA',Path(t)),patch.object(e,'ART',Path(t)):
            j=w.make('Goal','local','eco',plan());w.execute(j,e,lambda *a: self.fail('Executed without approval'))
            self.assertEqual(j['status'],'failed');self.assertEqual(j['tasks'],{})
    def test_cancel(self):
        with tempfile.TemporaryDirectory() as t,patch.object(e,'DATA',Path(t)),patch.object(e,'ART',Path(t)):
            j=w.make('Goal','local','eco',plan());j['approved']=True;j['cancel']=True;w.execute(j,e,gen)
            self.assertEqual(j['status'],'cancelled')
if __name__=='__main__':unittest.main()
