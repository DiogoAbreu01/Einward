"""Portuguese acceptance tasks with independent, explicit scoring.
One small task per team: not a commercial certification."""
import json,time,re,tempfile,hashlib
from pathlib import Path
from unittest.mock import patch
import einward as e, arithmetic_verifier as a
def parse_object(s):
    s=s.strip();f=chr(96)*3
    if s.startswith(f+'json') and s.endswith(f):s=s[len(f)+4:-len(f)].strip()
    x=json.loads(s)
    if not isinstance(x,dict):raise ValueError('JSON object required')
    return x
def exact(s,expected):
    return json.dumps(parse_object(s),sort_keys=True,ensure_ascii=False)==json.dumps(expected,sort_keys=True,ensure_ascii=False)
SPEC={'function':'dobro','cases':[{'args':[5],'expected':10},{'args':[-3],'expected':-6},{'args':[0],'expected':0}]}
CASES=[
 ('developer','Implemente em Python uma função dobro(x) que retorna o dobro de x. Entregue apenas um bloco de código Python.',[],None),
 ('research','Classifique o cenário: 20 voluntários escolheram livremente entre dois tratamentos e depois tiveram os resultados medidos. Sem sorteio, sem intervenção do pesquisador. Retorne somente JSON com chaves desenho (observacional ou experimental), randomizado (booleano), causalidade_comprovada (booleano).',[],{'desenho':'observacional','randomizado':False,'causalidade_comprovada':False}),
 ('business','Um produto custa R$ 40 e é vendido por R$ 100; são vendidas 5 unidades. Sem outros custos. Retorne somente JSON com chaves receita, custo_total, lucro_bruto, margem_percentual, todos valores numéricos.',[],{'receita':500,'custo_total':200,'lucro_bruto':300,'margem_percentual':60}),
 ('creator','Crie um slogan em português de até 8 palavras para um aplicativo local. Deve conter a palavra privacidade. Não prometa segurança absoluta. Retorne somente o slogan.',[],None),
 ('auditor','Analise o arquivo Python anexado. Retorne somente JSON com chaves sintaxe_valida (booleano) e linha (número inteiro da linha do erro encontrado pelo parser).',['broken.py'],{'sintaxe_valida':False,'linha':2}),
 ('data','Calcule os dados da coluna valor no CSV anexado. Retorne somente JSON com chaves quantidade, soma, media, minimo, maximo, todos números.',['sample.csv'],{'quantidade':4,'soma':20,'media':5,'minimo':2,'maximo':8}),
 ('universal','Ordene as atividades conforme as dependências: revisar depende de escrever; publicar depende de revisar; escrever não depende de outra atividade. Retorne somente JSON com chave ordem contendo a lista de nomes. Não acrescente atividades.',[],{'ordem':['escrever','revisar','publicar']})
]
def score(team,out,expected):
    if team=='developer':return a.check_output(out,SPEC)['passed']
    if team=='creator':
        return 1<=len(out.split())<=8 and bool(re.search(r'\bprivacidade\b',out,re.I)) and '\n' not in out.strip() and not any(x in out for x in ('{','}','[',']',chr(96)*3)) and not re.search(r'100%|absolut[ao]|garantid[ao]|invulner|impossível',out,re.I)
    # Compare numeric values without conflating booleans with integers.
    obj=parse_object(out)
    if set(obj)!=set(expected):return False
    for k,v in expected.items():
        got=obj[k]
        if type(v) is int:
            if type(got) not in (int,float) or got!=v:return False
        elif type(got)!=type(v) or got!=v:return False
    return True
def run(model):
    results=[]
    original=e.ROOT
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);work=root/'workspace';data=root/'missions';art=root/'deliveries'
        for p in (work,data,art):p.mkdir()
        (work/'broken.py').write_text('x = 1\nprint(\n',encoding='utf-8')
        (work/'sample.csv').write_text('valor\n2\n4\n6\n8\n',encoding='utf-8')
        with patch.object(e,'ROOT',root),patch.object(e,'WORK',work),patch.object(e,'DATA',data),patch.object(e,'ART',art):
            for team,goal,files,expected in CASES:
                start=time.monotonic();r={'team':team,'passed':False}
                try:
                    e.allowed_model(model,e.models(),'eco')
                    j=e.make_job(team,goal,model,'eco',files,arithmetic_spec=SPEC if team=='developer' else None)
                    e.execute(j);out=j['steps'][-1]['text'] if j['steps'] else ''
                    r.update(status=j['status'],output=out,expected=expected,quality=j.get('verification',{}).get('quality'),error=j.get('error'))
                    try:r['passed']=j['status']=='completed' and r['quality']!='needs_revision' and score(team,out,expected)
                    except (ValueError,TypeError,KeyError):r['scoring_error']='Output does not match expected structure.'
                except Exception as ex:r['error']=str(ex)
                r['seconds']=round(time.monotonic()-start,2);results.append(r)
                print(json.dumps(r,ensure_ascii=True),flush=True)
                e.atomic(original/('audit-acceptance-v013-'+model.replace(':','-').replace('/','-')+'.json'),results)
    print('SUMMARY',sum(x['passed'] for x in results),'/',len(results),flush=True)
if __name__=='__main__':
    import sys
    run(sys.argv[1] if len(sys.argv)>1 else 'qwen3.5:2b-q4_K_M')
