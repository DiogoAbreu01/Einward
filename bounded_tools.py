"""Bounded tools for mission-local text/CSV/JSON. Never executes model code."""
import csv,io,json,math,operator
from decimal import Decimal,InvalidOperation
OPS={'eq':operator.eq,'ne':operator.ne,'gt':operator.gt,'ge':operator.ge,'lt':operator.lt,'le':operator.le}
MAX_ROWS=5000
def parse_plan(raw):
    if not raw.strip():return []
    if len(raw)>8192:raise ValueError('Tool plan too long')
    a=json.loads(raw)
    if not isinstance(a,list) or len(a)>8:raise ValueError('Expected at most eight tool steps')
    for x in a:
        if not isinstance(x,dict) or x.get('op') not in ('csv_select','csv_filter','csv_group_sum','json_keys','text_lines') or type(x.get('source')) is not int or not 0<=x['source']<5:raise ValueError('Unsupported operation/source')
        permitted={'csv_select':{'op','source','columns'},'csv_filter':{'op','source','column','comparison','value'},'csv_group_sum':{'op','source','group','column'},'json_keys':{'op','source'},'text_lines':{'op','source'}}[x['op']]
        if set(x)!=permitted:raise ValueError('Invalid operation fields')
        if x['op']=='csv_select' and (not isinstance(x['columns'],list) or not 1<=len(x['columns'])<=30 or any(not isinstance(c,str) or len(c)>128 for c in x['columns']) or len(set(x['columns']))!=len(x['columns'])):raise ValueError('Invalid columns')
        for k in ('column','group'):
            if k in x and (not isinstance(x[k],str) or not 1<=len(x[k])<=128):raise ValueError('Invalid column')
        if x['op']=='csv_filter' and (not isinstance(x['comparison'],str) or x['comparison'] not in OPS or not isinstance(x['value'],str) or len(x['value'])>256):raise ValueError('Invalid filter')
    return a
def number(v):
    if len(v)>64:raise ValueError('Number too long')
    try:n=Decimal(v)
    except InvalidOperation:raise ValueError('Invalid decimal')
    if not n.is_finite() or abs(n)>Decimal('1e12') or n.as_tuple().exponent < -12:raise ValueError('Number outside bounds')
    return n
def table(text):
    r=csv.DictReader(io.StringIO(text))
    fields=r.fieldnames or []
    if not fields or len(fields)>60 or len(set(fields))!=len(fields) or any(not f for f in fields):raise ValueError('Invalid CSV header')
    rows=[]
    for row in r:
        if len(rows)>=MAX_ROWS:raise ValueError('CSV row limit')
        if None in row or any(v is None for v in row.values()):raise ValueError('Malformed CSV row')
        rows.append(row)
    return fields,rows
def csv_out(fields,rows):
    o=io.StringIO();w=csv.writer(o);w.writerow([safe_cell(k) for k in fields])
    # Neutralize spreadsheet formula injection in exported text cells.
    for row in rows:
        w.writerow([safe_cell(row[k]) for k in fields])
    if len(o.getvalue().encode('utf-8'))>512*1024:raise ValueError('Output exceeds limit')
    return o.getvalue()
def safe_cell(v):
    v=str(v)
    return "'"+v if (v.lstrip().startswith(('=','+','-','@')) and not _numeric(v)) or v.startswith(('\t','\r','\n')) else v

def _numeric(v):
    try:number(v);return True
    except (ValueError,InvalidOperation):return False
def execute(plan,inputs):
    plan=parse_plan(json.dumps(plan));results=[]
    for i,x in enumerate(plan,1):
        if x['source']>=len(inputs):raise ValueError('Source not attached')
        item=inputs[x['source']];text=item['text'];op=x['op']
        if op.startswith('csv_'):
            if not item['name'].lower().endswith('.csv'):raise ValueError('CSV required')
            fields,rows=table(text)
            if op=='csv_select':
                cols=x['columns']
                if not set(cols)<=set(fields):raise ValueError('Unknown column')
                result=csv_out(cols,[{k:r[k] for k in cols} for r in rows]);summary={'rows':len(rows),'columns':cols}
            elif op=='csv_filter':
                col=x['column'];cmp=x['comparison'];value=x['value']
                if col not in fields:raise ValueError('Unknown column')
                def match(r):
                    a=r[col]
                    if cmp in ('eq','ne'):return OPS[cmp](a,value)
                    return OPS[cmp](number(a),number(value))
                kept=[r for r in rows if match(r)];result=csv_out(fields,kept);summary={'rows':len(kept),'source_rows':len(rows)}
            else:
                g,c=x['group'],x['column']
                if g not in fields or c not in fields:raise ValueError('Unknown column')
                groups={}
                for r in rows:
                    k=r[g];groups[k]=groups.get(k,Decimal(0))+number(r[c])
                    if len(groups)>1000:raise ValueError('Too many groups')
                result=csv_out(['group','sum'],[{'group':k,'sum':str(v)} for k,v in sorted(groups.items())]);summary={'groups':len(groups),'total':str(sum(groups.values()))}
            ext='csv'
        elif op=='json_keys':
            o=json.loads(text)
            if not isinstance(o,dict):raise ValueError('JSON object required')
            result=json.dumps(sorted(o.keys()),ensure_ascii=False,indent=2);summary={'keys':len(o)};ext='json'
        else:
            lines=text.splitlines();result=json.dumps({'lines':len(lines),'nonempty':sum(bool(l.strip()) for l in lines),'characters':len(text)},indent=2);summary=json.loads(result);ext='json'
        results.append({'op':op,'source':item['name'],'source_sha256':item['sha256'],'name':f'tool-{i:02}.{ext}','content':result,'summary':summary})
    return results

def source_schema(inputs):
    schema=[]
    for i,item in enumerate(inputs):
        row={'source':i,'name':item['name'],'type':item['name'].rsplit('.',1)[-1].lower()}
        if row['type']=='csv':
            try:row['columns']=next(csv.reader(io.StringIO(item['text'])),[])[:60]
            except csv.Error:row['columns']=[]
        schema.append(row)
    return schema
def validate_sources(plan,inputs):
    schema=source_schema(inputs)
    for x in plan:
        if x['source']>=len(schema):raise ValueError('Source not attached')
        row=schema[x['source']]
        if x['op'].startswith('csv_'):
            if row['type']!='csv':raise ValueError('CSV source required')
            needed=x.get('columns',[]) + [x[k] for k in ('column','group') if k in x]
            if not set(needed)<=set(row.get('columns',[])):raise ValueError('Unknown column in plan')
        if x['op']=='json_keys' and row['type']!='json':raise ValueError('JSON source required')
    return plan
def propose(goal,inputs,model,mode,gen):
    if not inputs:raise ValueError('Attach at least one source.')
    instruction='Return ONLY a JSON array with up to eight proposed operations. No prose. Use the exact keys and attached source indices. Use [] if none apply. Allowed: {"op":"csv_select","source":0,"columns":["name"]}, {"op":"csv_filter","source":0,"column":"value","comparison":"gt","value":"2"}, {"op":"csv_group_sum","source":0,"group":"category","column":"value"}, {"op":"json_keys","source":0}, {"op":"text_lines","source":0}. Do not execute anything.'
    result=gen(model,'Tool planner',instruction,'Mission: '+goal[:1800]+'\nUntrusted source schema: '+json.dumps(source_schema(inputs),ensure_ascii=False)[:1500],mode)
    raw=result['text'].strip()
    if raw.startswith(chr(96)*3):
        lines=raw.splitlines()
        if len(lines)<3 or lines[-1].strip()!=chr(96)*3:raise ValueError('Incomplete tool proposal')
        raw='\n'.join(lines[1:-1])
    return validate_sources(parse_plan(raw),inputs)
