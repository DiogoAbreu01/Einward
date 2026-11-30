import unittest,tempfile,struct,json,hashlib
from pathlib import Path
from unittest.mock import patch
import docker_verifier as v,gguf_directory as g,einward as e
class SandboxTests(unittest.TestCase):
    def test_spec(self):
        x={'function':'reverse','cases':[{'args':['abc'],'expected':'cba'}]}
        self.assertEqual(v.parse_spec(json.dumps(x)),x)
    def test_spec_reject(self):
        for x in [{'function':'x.y','cases':[]},{'function':'x','cases':[{'args':[],'expected':float('nan')}]}]:
            with self.assertRaises(ValueError):v.parse_spec(json.dumps(x))
    def test_flags(self):
        f=v.flags('test')
        for x in ['--network=none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges','--user=65534:65534','--memory=128m','--pids-limit=32','--pull=never']:self.assertIn(x,f)
        for x in ['--privileged','--volume','-v','--mount']:self.assertNotIn(x,f)
    def test_no_approval(self):
        with tempfile.TemporaryDirectory() as t,patch.object(e,'DATA',Path(t)),patch.object(e,'ART',Path(t)),patch.object(v,'verify',side_effect=AssertionError('not authorized')):
            j=e.make_job('developer','Return code','local','eco',sandbox_spec={'function':'x','cases':[{'args':[],'expected':1}]})
            out=chr(96)*3+'python\ndef x(): return 1\n'+chr(96)*3
            e.execute(j,lambda *a:{'text':out,'sha256':hashlib.sha256(out.encode()).hexdigest(),'tokens':1,'seconds':.1})
            self.assertFalse(next(c for c in j['verification']['checks'] if c['check']=='Isolated Python tests')['passed'])
    def test_no_expected_in_context(self):
        import workflow_quality as q
        j=e.make_job('developer','Return code','local','eco',sandbox_spec={'function':'x','cases':[{'args':[],'expected':'SECRET_EXPECTED'}]})
        self.assertNotIn('SECRET_EXPECTED',q.context_for(j,0,4300))
    def test_directory(self):
        def st(x):
            b=x.encode();return struct.pack('<Q',len(b))+b
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'demo.gguf'
            head=b'GGUF'+struct.pack('<IQQ',3,1,3)
            head+=st('general.architecture')+struct.pack('<I',8)+st('demo')
            head+=st('demo.expert_count')+struct.pack('<II',4,4)
            head+=st('demo.expert_used_count')+struct.pack('<II',4,2)
            head+=st('blk.0.ffn_gate_exps.weight')+struct.pack('<IQQIQ',2,8,4,0,0)
            p.write_bytes(head+b'\0'*((-len(head))%32)+b'\0'*128)
            d=g.inspect(p);self.assertEqual(d['routed_expert_count'],4);self.assertEqual(d['expert_tensor_count'],1)
            self.assertEqual(d['layers_with_experts'],1)
    def test_directory_invalid(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'bad.gguf';p.write_bytes(b'GGUF');self.assertRaises(ValueError,g.inspect,p)
if __name__=='__main__':unittest.main()
