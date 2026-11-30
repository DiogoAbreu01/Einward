import einward as e, json,time,ast,re,hashlib
from pathlib import Path
root=Path(__file__).parent
(e.WORK/'beta-demo.csv').write_text('name,value\nA,2\nB,4\n',encoding='utf-8')
(e.WORK/'beta-invalid.py').write_text('def broken(\n',encoding='utf-8')
cases=[
('developer','Write only Python fenced code: def add(a,b) returning a+b.',['def add','return a'],[]),
('research','Write three short steps for a hypothetical classifier comparison. Include baseline and accuracy.',['baseline','accuracy'],[]),
('business','Write one sentence: hypothetical cost $10, price $20, gross margin 50%.',['50%','margin'],[]),
('creator','Write one English tagline of at most 15 words for local AI; include privacy.',['privacy'],[]),
('auditor','Report the attached Python syntax error in one sentence.',['syntax error'],['beta-invalid.py']),
('data','Report only sum 6 and mean 3 for the attached value column.',['6','3'],['beta-demo.csv']),
('universal','Write exactly three short numbered steps for desk organization. Include checklist.',['checklist'],[])]
rows=[]
for team,goal,criteria,files in cases:
    print('START',team,flush=True)
    try:
        name='qwen3.5:2b-q4_K_M'; e.allowed_model(name,e.models(),'eco')
        j=e.make_job(team,goal,name,'eco',files,criteria);e.execute(j)
        out=j['steps'][-1]['text'] if j['steps'] else ''
        ok=j['status']=='completed' and all(x.casefold() in out.casefold() for x in criteria) and not j['steps'][-1].get('truncated',False)
        if team=='developer':
            f=chr(96)*3;m=re.search(f+r'python\s*\n(.*?)'+f,out,re.S)
            try:
                tree=ast.parse(m.group(1));fn=tree.body[0];ok=ok and isinstance(fn,ast.FunctionDef) and fn.name=='add' and isinstance(fn.body[0],ast.Return) and isinstance(fn.body[0].value,ast.BinOp) and isinstance(fn.body[0].value.op,ast.Add)
            except Exception:ok=False
        if team=='creator':ok=ok and len(out.split())<=15
        if team=='auditor':ok=ok and not any(w in out.lower() for w in ['no syntax error','syntactically valid','no error','valid syntax']) and not j['evidence'][0]['python_syntax']
        if team=='data':ok=ok and bool(re.search(r'sum.{0,20}\b6\b',out,re.I)) and bool(re.search(r'mean.{0,20}\b3\b',out,re.I))
        r={'team':team,'id':j['id'],'status':j['status'],'accepted':bool(ok),'seconds':round(j.get('finished',time.time())-j['created'],2),'output':out,'checks':j.get('verification'),'error':j.get('error')}
    except Exception as ex:r={'team':team,'status':'error','accepted':False,'error':str(ex)}
    rows.append(r);print(json.dumps(r,ensure_ascii=True),flush=True)
    (root/'audit-v04.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
print('SUMMARY',sum(x['accepted'] for x in rows),'/',len(rows),flush=True)
