"""New synthetic acceptance cases distinct from the v0.13 regression set."""
import json,time,tempfile,re
from pathlib import Path
from unittest.mock import patch
import einward as e,output_contract as c,arithmetic_verifier as a
SPEC={'function':'area','cases':[{'args':[3,7],'expected':21},{'args':[0,9],'expected':0},{'args':[2.5,4],'expected':10}]}
CASES=[
('developer','Implemente a função Python area(largura, altura) que calcula a área de um retângulo. Retorne apenas um bloco Python.',[],None),
('research','Uma equipe divide participantes por sorteio em dois grupos, atribui uma intervenção a um e placebo ao outro. Classifique o desenho (observacional ou experimental), randomizado (booleano) e se há grupo de controle (booleano). Retorne somente JSON com chaves desenho (observacional ou experimental), randomizado (booleano) e controle (booleano).',[],{'desenho':'experimental','randomizado':True,'controle':True}),
('business','Um produto custa R$ 90 e é vendido por R$ 75; são vendidas 8 unidades. Sem outros custos. Retorne somente JSON com chaves receita, custo_total, lucro_bruto, margem_percentual, todos valores numéricos.',[],{'receita':600,'custo_total':720,'lucro_bruto':-120,'margem_percentual':-20}),
('creator','Crie um slogan em português de até 6 palavras sobre organização de estudos. Deve conter a palavra foco. Retorne somente o slogan.',[],None),
('auditor','Analise o arquivo Python anexado. Retorne somente JSON com chaves sintaxe_valida (booleano) e linha (número inteiro da linha do erro encontrado pelo parser).',['new-broken.py'],{'sintaxe_valida':False,'linha':4}),
('data','Calcule as estatísticas da coluna saldo no CSV anexado. Retorne somente JSON com chaves quantidade, soma, media, minimo, maximo, todos números.',['new-sample.csv'],{'quantidade':5,'soma':10,'media':2,'minimo':-6,'maximo':10}),
('universal','Ordene as atividades conforme as dependências: enviar depende de conferir; conferir depende de montar; montar depende de coletar; coletar não depende de outra atividade. Retorne somente JSON com chave ordem contendo a lista de nomes. Não acrescente atividades.',[],{'ordem':['coletar','montar','conferir','enviar']})]
def score(team,out,expected):
    if team=='developer':return a.check_output(out,SPEC)['passed']
    if team=='creator':return 1<=len(out.split())<=6 and bool(re.search(r'\bfoco\b',out,re.I)) and '\n' not in out.strip() and not any(x in out for x in ('{','}','[',']',chr(96)*3))
    obj=c.parse_output(out)
    if set(obj)!=set(expected):return False
    return all(type(obj[k]) in (int,float) and obj[k]==v if type(v) is int else type(obj[k])==type(v) and obj[k]==v for k,v in expected.items())
def run(model='qwen3.5:2b-q4_K_M'):
    original=e.ROOT;rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);work=root/'workspace';data=root/'missions';art=root/'deliveries'
        for p in (work,data,art):p.mkdir()
        (work/'new-broken.py').write_text('a=1\nb=2\nc=3\nif a > b\n    print(c)\n',encoding='utf-8')
        (work/'new-sample.csv').write_text('saldo\n-6\n0\n2\n4\n10\n',encoding='utf-8')
        with patch.object(e,'ROOT',root),patch.object(e,'WORK',work),patch.object(e,'DATA',data),patch.object(e,'ART',art):
            for team,goal,files,expected in CASES:
                start=time.monotonic();r={'team':team,'passed':False}
                try:
                    e.allowed_model(model,e.models(),'eco')
                    j=e.make_job(team,goal,model,'eco',files,arithmetic_spec=SPEC if team=='developer' else None)
                    e.execute(j);out=j['steps'][-1]['text'] if j['steps'] else ''
                    r.update(status=j['status'],output=out,expected=expected,quality=j.get('verification',{}).get('quality'),error=j.get('error'))
                    try:r['passed']=j['status']=='completed' and r['quality']!='needs_revision' and score(team,out,expected)
                    except (ValueError,TypeError,KeyError):r['scoring_error']='Output does not match expected structure'
                except Exception as ex:r['error']=str(ex)
                r['seconds']=round(time.monotonic()-start,2);rows.append(r);print(json.dumps(r,ensure_ascii=True),flush=True)
                e.atomic(original/'audit-unseen-v014.json',rows)
    print('SUMMARY',sum(x['passed'] for x in rows),'/',len(rows),flush=True)
if __name__=='__main__':run()
