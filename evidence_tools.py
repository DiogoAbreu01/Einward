import ast,csv,hashlib,io,json,re,statistics,math
from pathlib import Path
MAX_SOURCE=65536
def evidence(items):
    facts=[]
    for item in items:
        text=item['text']; suffix=Path(item['name']).suffix.lower()
        f={'file':item['name'],'sha256':item['sha256'],'characters':len(text),'truncated':item.get('truncated',False)}
        if suffix=='.csv':
            try:
                rows=list(csv.DictReader(io.StringIO(text)))
                f['rows']=len(rows); f['columns']=list(rows[0]) if rows else []
                nums={}
                for c in f['columns'][:30]:
                    vals=[]
                    for r in rows:
                        try:
                            v=float(r[c])
                            if abs(v)!=float('inf') and v==v: vals.append(v)
                        except (TypeError,ValueError,KeyError): pass
                    if vals:
                        try:
                            total=math.fsum(vals); avg=statistics.mean(vals)
                            if not math.isfinite(total) or not math.isfinite(avg):raise OverflowError('Nonfinite aggregate')
                            nums[c]={'count':len(vals),'sum':total,'mean':avg,'min':min(vals),'max':max(vals)}
                        except (ValueError,OverflowError):f['parse_error']='Nonfinite aggregate in column '+str(c)
                f['numeric']=nums
            except (csv.Error,ValueError,OverflowError) as ex:f['parse_error']=str(ex)
        elif suffix=='.json':
            try:
                o=json.loads(text); f['json_type']=type(o).__name__;f['items']=len(o) if isinstance(o,(list,dict)) else None
            except ValueError:f['parse_error']='Invalid or truncated JSON'
        elif suffix=='.py':
            try:ast.parse(text);f['python_syntax']=True
            except SyntaxError as ex:f['python_syntax']=False;f['syntax_diagnostic']={'message':ex.msg,'line':ex.lineno,'column':ex.offset}
            except ValueError as ex:f['python_syntax']=False;f['syntax_diagnostic']={'message':str(ex)}
        facts.append(f)
    return facts
def deliver(root,job):
    dest=root/job['id'];dest.mkdir(exist_ok=True)
    out=job['steps'][-1]['text']; files=[]
    def put(name,text):
        p=dest/name;p.write_text(text,encoding='utf-8');files.append({'name':name,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    put('delivery.md',out)
    fence=chr(96)*3
    extensions={'python':'py','py':'py','javascript':'js','js':'js','json':'json','csv':'csv','html':'html','sql':'sql','text':'txt','markdown':'md'}
    for i,(lang,code) in enumerate(re.findall(fence+r'([a-zA-Z0-9_-]*)[ \t]*\n(.*?)'+fence,out,re.S)[:12],1):
        put('artifact-%02d.%s'%(i,extensions.get(lang.lower(),'txt')),code)
    put('evidence.json',json.dumps(job.get('evidence',[]),ensure_ascii=False,indent=2,allow_nan=False))
    return files
def validate(job):
    out=job['steps'][-1]['text']; checks=[]
    def add(name,ok,scope):checks.append({'check':name,'passed':bool(ok),'scope':scope})
    add('Output integrity',all(hashlib.sha256(x['text'].encode()).hexdigest()==x['sha256'] for x in job['steps']),'SHA-256, not correctness')
    fence=chr(96)*3
    blocks=re.findall(fence+r'(?:python|py)[ \t]*\n(.*?)'+fence,out,re.S|re.I)
    for i,code in enumerate(blocks):
        try:ast.parse(code);ok=True
        except (SyntaxError,ValueError):ok=False
        add('Python syntax '+str(i+1),ok,'Static parse only; not executed')
    if job.get('team')=='developer' and re.search(r'\b(python|código|codigo|code|function|função)\b',job['goal'],re.I):
        add('Concrete artifact present',bool(re.search(fence+r'[^\n]*\n',out)),'Presence of fenced artifact, not semantic quality')
    for f in job.get('evidence',[]):
        if 'parse_error' in f:add('Input '+f['file'],False,f['parse_error']);checks[-1]['category']='input_finding'
        if 'python_syntax' in f:add('Input syntax '+f['file'],f['python_syntax'],'Static parse only');checks[-1]['category']='input_finding'
    return {'checks':checks,'quality':'requires_human_review','note':'No generated code executed. Model review is not independent proof.'}
