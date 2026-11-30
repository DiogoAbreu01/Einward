import unittest, tempfile, pathlib, json, os
from unittest.mock import patch
import einward as e
class Tests(unittest.TestCase):
    def test_all_teams(self):
        with tempfile.TemporaryDirectory() as t, patch.object(e,'DATA',pathlib.Path(t)), patch.object(e,'ART',pathlib.Path(t)):
            for team in e.TEAMS:
                j=e.make_job(team,'test goal','local','eco')
                e.execute(j,lambda *a:dict(text='test output',tokens=3,seconds=.1,sha256='mock'))
                self.assertEqual(j['status'],'completed')
                self.assertEqual(len(j['steps']),4)
                self.assertTrue((e.DATA/(j['id']+'.md')).exists())
                self.assertEqual(json.loads((e.DATA/(j['id']+'.json')).read_text())['status'],'completed')
    def test_invalid(self):
        for team,goal,mode in [('bad','x','eco'),('developer','','eco'),('data','x','bad')]:
            with self.assertRaises(ValueError): e.make_job(team,goal,'local',mode)
    def test_traversal(self):
        with self.assertRaises(ValueError): e.inputs(['../secret.txt'])
    def test_cancel(self):
        with tempfile.TemporaryDirectory() as t, patch.object(e,'DATA',pathlib.Path(t)), patch.object(e,'ART',pathlib.Path(t)):
            j=e.make_job('data','test','local','eco'); j['cancel']=True
            e.execute(j,lambda *a:self.fail('called')); self.assertEqual(j['status'],'cancelled')
    def test_failure(self):
        with tempfile.TemporaryDirectory() as t, patch.object(e,'DATA',pathlib.Path(t)), patch.object(e,'ART',pathlib.Path(t)):
            j=e.make_job('data','test','local','eco')
            def fail(*a): raise RuntimeError('simulated failure')
            e.execute(j,fail); self.assertEqual(j['status'],'failed'); self.assertIn('simulated',j['error'])
    def test_model_allowlist(self):
        with self.assertRaises(ValueError): e.allowed_model('remote',[],'eco')
    def test_memory_guard(self):
        with patch.object(e,'memory',return_value={'free_gib':1,'total_gib':16}):
            with self.assertRaises(RuntimeError): e.allowed_model('local',[{'name':'local','bytes':1}],'eco')
    def test_context(self):
        with tempfile.TemporaryDirectory() as t, patch.object(e,'WORK',pathlib.Path(t)):
            (e.WORK/'a.txt').write_text('evidence')
            self.assertEqual(e.inputs(['a.txt'])[0]['text'],'evidence')
            self.assertEqual(len(e.inputs(['a.txt'])[0]['sha256']),64)
if __name__=='__main__':unittest.main(verbosity=2)
