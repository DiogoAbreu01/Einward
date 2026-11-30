"""Small, synthetic acceptance suite. No private data, no benchmark claims beyond these cases."""
import json,re,time,hashlib,csv,io
from pathlib import Path
import einward as e
MODEL='qwen3.5:2b-q4_K_M'
def run():
    (e.WORK/'release06-data.csv').write_text('category,value\nA,2.1\nB,3\nA,0.2\n',encoding='utf-8')
    (e.WORK/'release06-broken.py').write_text('def broken(\n',encoding='utf-8')
    spec={'function':'add','cases':[{'args':[2,3],'expected':5},{'args':[-4,3],'expected':-1},{'args':[0,0],'expected':0}]}
    cases=[
        ('developer','Return only one Python fenced block defining add(a,b) with a single arithmetic return.',[],[],spec,[]),
        ('research','In English, write a hypothetical evaluation plan with three short numbered steps. Include baseline, held-out test set, and accuracy. Do not invent numerical measurements.',[],['baseline','held-out','accuracy'],None,[]),
        ('business','Write one sentence giving hypothetical cost $10, price $20, and gross margin 50%.',[],['50%','margin'],None,[]),
        ('creator','Write one English tagline with at most 15 words for local AI. Include privacy.',[],['privacy'],None,[]),
        ('auditor','Report the attached Python syntax error in one sentence, based on the parser diagnostic.',['release06-broken.py'],['syntax error'],None,[]),
        ('data','Report the total and number of groups in the computed authorized tool result.',['release06-data.csv'],['5.3','2'],None,[{'op':'csv_group_sum','source':0,'group':'category','column':'value'}]),
        ('universal','Write a three-step numbered checklist for desk organization. No other text.',[],['checklist'],None,[])]
    results=[]
    for team,goal,files,criteria,arith,plan in cases:
        print('START',team,flush=True); start=time.monotonic()
        try:
            e.allowed_model(MODEL,e.models(),'eco')
            j=e.make_job(team,goal,MODEL,'eco',files,criteria,arith,plan);e.execute(j)
            out=j['steps'][-1]['text'] if j['steps'] else ''
            checks=j.get('verification',{}).get('checks',[])
            basic=j['status']=='completed' and bool(checks) and all(c['passed'] or c.get('category')=='input_finding' for c in checks)
            extra=False
            if team=='developer':extra=any(c['check']=='Arithmetic behavior tests' and c['passed'] for c in checks)
            if team=='research':extra=bool(re.search(r'(?m)^\s*1[.)]',out) and re.search(r'(?m)^\s*3[.)]',out)) and not re.search(r'\b\d+[.,]\d+|\d+\s*(?:\\)?%',out)
            if team=='business':extra=all(x in out for x in ('$10','$20','50%')) and len(out.split())<40
            if team=='creator':extra=len(out.split())<=15
            if team=='auditor':extra='(' in out and bool(re.search(r'never closed|not closed|unclosed|missing.*(?:closing|parenthesis)|unmatched',out,re.I))
            if team=='data':
                data=(e.ART/j['id']/'tool-01.csv').read_text(encoding='utf-8')
                extra=list(csv.DictReader(io.StringIO(data)))==[{'group':'A','sum':'2.3'},{'group':'B','sum':'3'}] and bool(re.search(r'\b5[.,]3\b',out))
            if team=='universal':extra=len(re.findall(r'(?m)^\s*[1-3][.)]',out))==3 and len(out.split())<=100
            r={'team':team,'status':j['status'],'accepted':bool(basic and extra),'basic':basic,'extra':extra,'seconds':round(time.monotonic()-start,2),'id':j['id'],'output':out,'checks':checks,'error':j.get('error')}
        except Exception as ex:r={'team':team,'status':'error','accepted':False,'error':str(ex)}
        results.append(r);print(json.dumps(r,ensure_ascii=True),flush=True)
        e.atomic(e.ROOT/'audit-v06.json',results)
    print('SUMMARY',sum(r['accepted'] for r in results),'/',len(results),flush=True)
if __name__=='__main__':run()
