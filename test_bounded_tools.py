import unittest,json,tempfile,pathlib,hashlib
from unittest.mock import patch
import bounded_tools as b,einward as e
class ToolTests(unittest.TestCase):
    def item(self,name,text):return {'name':name,'text':text,'sha256':hashlib.sha256(text.encode()).hexdigest()}
    def test_group(self):
        r=b.execute([{'op':'csv_group_sum','source':0,'group':'category','column':'value'}],[self.item('x.csv','category,value\nA,2.1\nB,3\nA,0.2\n')])[0]
        self.assertEqual(r['summary'],{'groups':2,'total':'5.3'});self.assertIn('A,2.3',r['content'])
    def test_filter(self):
        r=b.execute([{'op':'csv_filter','source':0,'column':'value','comparison':'gt','value':'2'}],[self.item('x.csv','name,value\na,1\nb,3\n')])[0]
        self.assertEqual(r['summary']['rows'],1);self.assertIn('b,3',r['content'])
    def test_formula(self):
        r=b.csv_out(['=header','value'],[{'=header':'@cmd','value':'-2.5'}])
        self.assertIn("'=header",r);self.assertIn("'@cmd",r);self.assertIn(',-2.5',r)
    def test_forbidden(self):
        with self.assertRaises(ValueError):b.parse_plan('[{"op":"shell","source":0}]')
    def test_extra_field(self):
        with self.assertRaises(ValueError):b.parse_plan('[{"op":"json_keys","source":0,"path":"../secret"}]')
    def test_source(self):
        with self.assertRaises(ValueError):b.execute([{'op':'text_lines','source':1}],[self.item('x.txt','hello')])
    def test_json(self):
        r=b.execute([{'op':'json_keys','source':0}],[self.item('x.json','{"z":1,"a":2}')])[0];self.assertEqual(json.loads(r['content']),['a','z'])
    def test_lines(self):
        r=b.execute([{'op':'text_lines','source':0}],[self.item('x.txt','a\n\nb\n')])[0];self.assertEqual(r['summary']['nonempty'],2)
    def test_malformed(self):
        with self.assertRaises(ValueError):b.table('a,b\n1,2,3')
    def test_proposal(self):
        items=[self.item('x.csv','category,value\nA,2\n')]
        proposed=[{'op':'csv_group_sum','source':0,'group':'category','column':'value'}]
        self.assertEqual(b.propose('sum by category',items,'local','eco',lambda *a:{'text':json.dumps(proposed)}),proposed)
    def test_proposal_invalid(self):
        items=[self.item('x.csv','category,value\nA,2\n')]
        for plan in [[{'op':'shell','source':0}],[{'op':'csv_select','source':0,'columns':['missing']}],[{'op':'json_keys','source':0}]]:
            with self.assertRaises(ValueError):b.propose('test',items,'local','eco',lambda *a:{'text':json.dumps(plan)})
    def test_plan_does_not_execute(self):
        items=[self.item('x.csv','category,value\nA,2\n')]
        with patch.object(b,'execute',side_effect=AssertionError('Not authorized')):
            self.assertEqual(b.propose('test',items,'local','eco',lambda *a:{'text':'[]'}),[])
    def test_integration(self):
        with tempfile.TemporaryDirectory() as t,patch.object(e,'WORK',pathlib.Path(t)),patch.object(e,'DATA',pathlib.Path(t)),patch.object(e,'ART',pathlib.Path(t)):
            (e.WORK/'x.csv').write_text('category,value\nA,2\nA,3\n')
            j=e.make_job('data','Summarize','local','eco',['x.csv'],tool_plan=[{'op':'csv_group_sum','source':0,'group':'category','column':'value'}])
            out='Summary';e.execute(j,lambda *a:{'text':out,'sha256':hashlib.sha256(out.encode()).hexdigest(),'tokens':1,'seconds':.1})
            self.assertEqual(j['status'],'completed');self.assertIn('A,5',(e.ART/j['id']/'tool-01.csv').read_text())
if __name__=='__main__':unittest.main()
