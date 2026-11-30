import unittest,tempfile,pathlib,hashlib
from unittest.mock import patch
from team_memory import Memory
import einward as e,workflow_quality as q,expert_cache as cache
class MemoryTests(unittest.TestCase):
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t)/'memo.db';m=Memory(p);i=m.add('developer','Style','Use Python.')
            self.assertEqual(Memory(p).selected('developer',[i])[0]['body'],'Use Python.')
    def test_team_boundary(self):
        with tempfile.TemporaryDirectory() as t:
            m=Memory(pathlib.Path(t)/'memo.db');i=m.add('research','Notes','Private research')
            self.assertEqual(m.list('developer'),[])
            with self.assertRaises(ValueError):m.selected('developer',[i])
            self.assertFalse(m.delete('developer',i))
    def test_delete(self):
        with tempfile.TemporaryDirectory() as t:
            m=Memory(pathlib.Path(t)/'memo.db');i=m.add('data','Note','values')
            self.assertTrue(m.delete('data',i));self.assertEqual(m.list('data'),[])
    def test_opt_in_context(self):
        with tempfile.TemporaryDirectory() as t,patch.object(e,'ROOT',pathlib.Path(t)):
            m=Memory(e.ROOT/'team-memory.sqlite3');i=m.add('developer','Style','MEMORY_SELECTED_MARKER')
            j=e.make_job('developer','Write a function','local','eco')
            self.assertNotIn('MEMORY_SELECTED_MARKER',q.context_for(j,0,4300))
            j=e.make_job('developer','Write a function','local','eco',memory_ids=[i])
            self.assertIn('MEMORY_SELECTED_MARKER',q.context_for(j,0,4300))
    def test_selection_limit(self):
        with tempfile.TemporaryDirectory() as t:
            m=Memory(pathlib.Path(t)/'memo.db')
            with self.assertRaises(ValueError):m.selected('data',['1','2','3','4'])
    def test_cache(self):
        import io
        with patch.object(cache,'BLOCK',4):
            c=cache.Cache(io.BytesIO(b'abcdefghijkl'),1)
            self.assertEqual(c.get(0),b'abcd');self.assertEqual(c.get(0),b'abcd')
            self.assertEqual(c.get(4),b'efgh');self.assertEqual(c.get(0),b'abcd')
            self.assertEqual((c.hits,c.misses,c.read_bytes),(1,3,12))
if __name__=='__main__':unittest.main()
