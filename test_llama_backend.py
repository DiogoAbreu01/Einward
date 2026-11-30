import unittest,tempfile,pathlib,struct
from unittest.mock import patch
from llama_backend import LocalBackend
class BackendTests(unittest.TestCase):
    def paths(self,t):
        p=pathlib.Path(t);exe=p/'llama-server.exe';exe.write_bytes(b'not executed');model=p/'test.gguf';model.write_bytes(b'GGUF'+struct.pack('<IQQ',3,1,1));return exe,model
    def test_preflight(self):
        with tempfile.TemporaryDirectory() as t:
            exe,model=self.paths(t);b=LocalBackend(exe,model,lambda:{'free_gib':2,'total_gib':16})
            with patch('llama_backend.subprocess.Popen') as spawn:
                with self.assertRaises(RuntimeError):b.start()
                spawn.assert_not_called()
    def test_cancel_before_launch(self):
        with tempfile.TemporaryDirectory() as t:
            exe,model=self.paths(t);b=LocalBackend(exe,model,lambda:{'free_gib':7,'total_gib':16},cancel=lambda:True)
            with patch('llama_backend.subprocess.Popen') as spawn:
                with self.assertRaises(RuntimeError):b.start()
                spawn.assert_not_called()
    def test_invalid_runtime(self):
        with tempfile.TemporaryDirectory() as t:
            exe,model=self.paths(t)
            with self.assertRaises(ValueError):LocalBackend(model,model,lambda:{})
    def test_invalid_context(self):
        with tempfile.TemporaryDirectory() as t:
            exe,model=self.paths(t)
            with self.assertRaises(ValueError):LocalBackend(exe,model,lambda:{},ctx=999999)
    def test_close_unstarted(self):
        with tempfile.TemporaryDirectory() as t:
            exe,model=self.paths(t);b=LocalBackend(exe,model,lambda:{})
            b.close();self.assertTrue(b.closed.is_set())
    def test_private_key(self):
        with tempfile.TemporaryDirectory() as t:
            exe,model=self.paths(t);a=LocalBackend(exe,model,lambda:{});b=LocalBackend(exe,model,lambda:{})
            self.assertNotEqual(a.key,b.key)
if __name__=='__main__':unittest.main()
