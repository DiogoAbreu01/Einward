import unittest,tempfile,hashlib
from pathlib import Path
from unittest.mock import patch
import role_router as r,einward as e
class RouterTests(unittest.TestCase):
    def test_invalid(self):
        for x in [{'other':'local'},{'planner':'remote-cloud'},{'editor':False}]:
            with self.assertRaises(ValueError):r.validate(x)
    def test_installed(self):
        with self.assertRaises(ValueError):r.validate({'planner':'missing'},[{'name':'local'}])
    def test_switch(self):
        calls=[];resident=['a']
        def api(path,body=None,**kw):
            calls.append((path,body))
            if path=='generate':resident.clear();return {}
            return {'models':[{'name':n} for n in resident]}
        s=r.Sequential(api,lambda *a:None,lambda:[],lambda model,*a:model)
        self.assertEqual(s('a','role','x','x','eco'),'a')
        self.assertEqual(s('a','role','x','x','eco'),'a')
        self.assertEqual(s('b','role','x','x','eco'),'b')
        self.assertEqual(s.switches,1);self.assertEqual(calls[0],('generate',{'model':'a','keep_alive':0}))
    def test_cancel(self):
        s=r.Sequential(None,None,None,None,lambda:True)
        with self.assertRaises(RuntimeError):s('a','x','x','x','eco')
    def test_mission_models(self):
        with tempfile.TemporaryDirectory() as t,patch.object(e,'DATA',Path(t)),patch.object(e,'ART',Path(t)):
            j=e.make_job('universal','write a summary','default','eco',role_models={'planner':'a','reviewer':'b'})
            def gen(model,*args):
                out='summary';return {'text':out,'sha256':hashlib.sha256(out.encode()).hexdigest(),'tokens':1,'seconds':.1}
            e.execute(j,gen)
            self.assertEqual([s['model'] for s in j['steps']],['a','default','b','default'])
if __name__=='__main__':unittest.main()
