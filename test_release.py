import unittest,tempfile,pathlib,hashlib,struct
from unittest.mock import patch
import einward as e, memory_planner as mp, evidence_tools as ev
class ReleaseTests(unittest.TestCase):
    def result(self,text):return {'text':text,'sha256':hashlib.sha256(text.encode()).hexdigest(),'tokens':1,'seconds':0.01,'truncated':False}
    def test_repair(self):
        with tempfile.TemporaryDirectory() as t,patch.object(e,'DATA',pathlib.Path(t)),patch.object(e,'ART',pathlib.Path(t)):
            j=e.make_job('creator','tagline','local','eco',criteria=['privacy'])
            seq=iter(['plan','draft','review','Your data stays yours.','Privacy stays with you.'])
            e.execute(j,lambda *a:self.result(next(seq)))
            self.assertEqual(j['status'],'completed');self.assertEqual(len(j['steps']),5);self.assertTrue(j['repair_attempt']['accepted'])
            self.assertEqual(j['verification']['quality'],'requires_human_review')
    def test_failed_repair(self):
        with tempfile.TemporaryDirectory() as t,patch.object(e,'DATA',pathlib.Path(t)),patch.object(e,'ART',pathlib.Path(t)):
            j=e.make_job('creator','tagline','local','eco',criteria=['privacy']);e.execute(j,lambda *a:self.result('missing'))
            self.assertEqual(len(j['steps']),4);self.assertFalse(j['repair_attempt']['accepted']);self.assertEqual(j['verification']['quality'],'needs_revision')
    def test_research_numbers(self):
        import workflow_quality as q
        j=e.make_job('research','Plan a classifier study with 80% training','local','eco')
        j['steps']=[self.result('Training: 80%. Accuracy: 0.92.')]
        self.assertFalse(q.checks(j)[0]['passed'])
        j['steps']=[self.result('Training: 80%. Measure accuracy later.')]
        self.assertTrue(q.checks(j)[0]['passed'])
    def test_latex_percentage(self):
        import workflow_quality as q
        j=e.make_job('research','Plan a classifier study','local','eco'); j['steps']=[self.result('Accuracy: $0'+chr(92)+'%$.')]
        self.assertFalse(q.checks(j)[0]['passed'])
    def test_repair_sees_final(self):
        import workflow_quality as q
        j=e.make_job('creator','tagline','local','eco')
        j['steps']=[dict(self.result(x),role='agent') for x in ['plan','draft','review','FINAL TO REPAIR']]
        self.assertIn('FINAL TO REPAIR',q.context_for(j,4,4300))
    def test_gguf(self):
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t)/'demo.gguf';p.write_bytes(b'GGUF'+struct.pack('<IQQ',3,12,5))
            self.assertEqual(mp.inspect_gguf(p,6,16)['tensors'],12)
            p.write_bytes(b'no');self.assertRaises(ValueError,mp.inspect_gguf,p,6,16)
    def test_large_blocked(self):self.assertFalse(mp.plan(16,7,12*2**30)['eligible'])
    def test_diagnostic(self):
        f=ev.evidence([{'name':'bad.py','text':'def broken(','sha256':'a'}])[0]
        self.assertFalse(f['python_syntax']);self.assertIn('message',f['syntax_diagnostic'])
    def test_overflow(self):
        f=ev.evidence([{'name':'a.csv','text':'x\n1e308\n1e308\n','sha256':'a'}])[0];self.assertIn('parse_error',f)
if __name__=='__main__':unittest.main()
