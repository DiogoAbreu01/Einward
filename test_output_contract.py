import unittest,json,tempfile,hashlib
from pathlib import Path
from unittest.mock import patch
import output_contract as c,einward as e
class ContractTests(unittest.TestCase):
    def test_finance(self):
        self.assertEqual(c.financial({'unit_cost':'40','unit_price':'100','quantity':5}),{'receita':500,'custo_total':200,'lucro_bruto':300,'margem_percentual':60})
        self.assertEqual(c.financial({'unit_cost':'125','unit_price':'100','quantity':2})['margem_percentual'],-25)
        self.assertEqual(c.financial({'unit_cost':'0.10','unit_price':'0.30','quantity':3})['receita'],.9)
    def test_invalid_finance(self):
        for val in [0,-1,'NaN',True]:
            with self.assertRaises(ValueError):c.financial({'unit_cost':2,'unit_price':val,'quantity':1})
    def test_exact_keys(self):
        s={'json_fields':{'linha':'integer','valido':'boolean'}}
        self.assertTrue(all(x['passed'] for x in c.checks('{"linha":2,"valido":false}',s)))
        for bad in ['{"line":2,"valido":false}','{"linha":true,"valido":false}','{"linha":2,"linha":3,"valido":false}','{"linha":2,"valido":false,"extra":1}']:
            self.assertFalse(all(x['passed'] for x in c.checks(bad,s)))
    def test_nonfinite(self):
        for x in ['{"x":NaN}','{"x":1e999}']:
            with self.assertRaises(ValueError):c.parse_output(x)
    def test_words(self):
        s={'max_words':3,'required_words':['privacidade'],'single_line':True}
        self.assertTrue(all(x['passed'] for x in c.checks('Privacidade em casa',s)))
        self.assertFalse(all(x['passed'] for x in c.checks('Sem privacidadeiro',s)))
        self.assertFalse(all(x['passed'] for x in c.checks('Privacidade em sua casa',s)))
    def test_infer_different_inputs(self):
        g='Um produto custa R$ 25 e é vendido por R$ 80; são vendidas 9 unidades. Sem outros custos. Retorne somente JSON com chaves receita, custo_total, lucro_bruto, margem_percentual, todos valores numéricos.'
        s=c.infer(g,'business');self.assertEqual(c.financial(s['finance'])['receita'],720)
        self.assertEqual(c.financial(s['finance'])['margem_percentual'],68.75)
        self.assertNotIn('finance',c.infer(g.replace('Sem outros custos.','Com custos adicionais.'),'business'))
    def test_plain_text(self):
        self.assertFalse(c.checks('{"slogan":"Privacidade local"}',{'plain_text':True})[0]['passed'])
        self.assertTrue(c.checks('Privacidade local',{'plain_text':True})[0]['passed'])
    def test_internal_envelope(self):
        x='{"text":"Privacidade local"}'
        result=c.unwrap_text({'text':x,'sha256':hashlib.sha256(x.encode()).hexdigest()})
        self.assertEqual(result['text'],'Privacidade local')
        self.assertEqual(result['raw_model_output'],x)
        self.assertEqual(result['sha256'],hashlib.sha256(result['text'].encode()).hexdigest())
        self.assertEqual(c.unwrap_text({'text':'{"text":"hi","other":1}'})['text'],'{"text":"hi","other":1}')
    def test_schema(self):
        s=c.schema({'json_fields':{'ordem':'array'}})
        self.assertEqual(s['required'],['ordem']);self.assertFalse(s['additionalProperties'])
    def test_renderer(self):
        with tempfile.TemporaryDirectory() as t,patch.object(e,'DATA',Path(t)),patch.object(e,'ART',Path(t)):
            spec={'json_fields':{k:'number' for k in c.FIN_FIELDS},'finance':{'unit_cost':70,'unit_price':100,'quantity':2}}
            j=e.make_job('business','Compute explicit gross margin','local','eco',output_contract=spec)
            def gen(*args):
                x='{"margem_percentual":100}';return {'text':x,'sha256':hashlib.sha256(x.encode()).hexdigest(),'tokens':1,'seconds':.1}
            e.execute(j,gen)
            self.assertEqual(j['status'],'completed')
            self.assertEqual(j['steps'][-1]['model'],'decimal arithmetic')
            self.assertEqual(json.loads((e.ART/j['id']/'delivery.json').read_text())['margem_percentual'],30)
            self.assertTrue((e.ART/j['id']/'financial-evidence.json').exists())
if __name__=='__main__':unittest.main()
