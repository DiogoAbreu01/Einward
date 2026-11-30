"""Explicit output contracts, conservative prompt hints and exact gross-margin arithmetic."""
import json,re,math
from decimal import Decimal,InvalidOperation,localcontext
TYPES=('string','number','integer','boolean','array','object','any')
FIN_FIELDS=('receita','custo_total','lucro_bruto','margem_percentual')
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('Duplicate JSON key: '+k)
        d[k]=v
    return d
def invalid_constant(x):raise ValueError('Nonfinite JSON constant')
def read_json(raw):
    if len(raw)>65536:raise ValueError('JSON exceeds limit')
    def finite_float(x):
        v=float(x)
        if not math.isfinite(v):raise ValueError('Nonfinite JSON number')
        return v
    return json.loads(raw,object_pairs_hook=unique,parse_constant=invalid_constant,parse_float=finite_float)
def parse_output(raw):
    s=raw.strip();f=chr(96)*3
    if s.startswith(f+'json') and s.endswith(f):s=s[len(f)+4:-len(f)].strip()
    obj=read_json(s)
    if not isinstance(obj,dict):raise ValueError('Expected a JSON object')
    return obj
def validate(spec):
    if spec is None:return {}
    if not isinstance(spec,dict) or set(spec)-{'json_fields','max_words','required_words','single_line','plain_text','finance'}:raise ValueError('Unsupported contract')
    fields=spec.get('json_fields',{})
    if not isinstance(fields,dict) or len(fields)>20 or any(not isinstance(k,str) or not 1<=len(k)<=64 or v not in TYPES for k,v in fields.items()):raise ValueError('Invalid JSON fields')
    if 'max_words' in spec and (type(spec['max_words']) is not int or not 1<=spec['max_words']<=1000):raise ValueError('Invalid word limit')
    words=spec.get('required_words',[])
    if not isinstance(words,list) or len(words)>12 or any(not isinstance(x,str) or not 1<=len(x)<=60 for x in words):raise ValueError('Invalid required words')
    for key in ('single_line','plain_text'):
        if key in spec and type(spec[key]) is not bool:raise ValueError('Invalid text format flag')
    if 'finance' in spec:
        financial(spec['finance'])
        if set(fields)!=set(FIN_FIELDS) or any(v not in ('number','any') for v in fields.values()):raise ValueError('Finance requires the four numeric output fields.')
    return spec
def financial(s):
    if not isinstance(s,dict) or set(s)!={'unit_cost','unit_price','quantity'}:raise ValueError('Finance needs unit_cost, unit_price, quantity')
    def money(v):
        if type(v) not in (str,int,float) or len(str(v))>40:raise ValueError('Invalid financial input')
        try:x=Decimal(str(v))
        except InvalidOperation:raise ValueError('Invalid financial number')
        if not x.is_finite() or x<0 or x>Decimal('1e9') or x.as_tuple().exponent < -6:raise ValueError('Financial value out of range')
        return x
    c,p,q=(money(s[k]) for k in ('unit_cost','unit_price','quantity'))
    if q!=q.to_integral_value() or q==0 or p==0:raise ValueError('Positive price and integer quantity required')
    with localcontext() as ctx:
        ctx.prec=40
        rev=p*q;cost=c*q;profit=rev-cost; margin=(profit/rev*100).quantize(Decimal('.000001'))
    def n(x):return int(x) if x==x.to_integral_value() else float(x)
    return dict(zip(FIN_FIELDS,map(n,(rev,cost,profit,margin))))
def infer(goal,team):
    """Only explicit recognizable instructions; ambiguous requests need manual contract."""
    spec={}
    m=re.search(r'\bJSON\s+com\s+chaves?\s+([^\n.;]+)',goal,re.I)
    if m:
        phrase=m[1]
        allnum=bool(re.search(r'todos\s+(?:valores\s+)?n[uú]m[eé]r',phrase,re.I))
        phrase=re.split(r',\s*todos\b',phrase,flags=re.I)[0]
        phrase=re.sub(r'\s+contendo\b.*$','',phrase,flags=re.I)
        fields={}
        for x in re.split(r',\s*|\s+e\s+',phrase):
            k=re.fullmatch(r'\s*([A-Za-z_][A-Za-z_0-9]*)(?:\s*\(([^)]*)\))?\s*',x)
            if not k:fields={};break
            hint=(k[2] or '').casefold()
            fields[k[1]]='boolean' if 'boolean' in hint else 'integer' if 'inteiro' in hint else 'number' if allnum else 'string' if ' ou ' in hint else 'any'
        if fields:
            if len(fields)==1 and 'contendo a lista' in m[1].casefold():fields[next(iter(fields))]='array'
            spec['json_fields']=fields
    m=re.search(r'\bat[eé]\s+(\d{1,3})\s+palavras\b',goal,re.I)
    if m:spec['max_words']=int(m[1])
    m=re.search(r'\b(?:conter|inclua)\s+(?:a\s+palavra\s+)?([A-Za-zÀ-ÿ]+)\s*[.;]',goal,re.I)
    if m:spec['required_words']=[m[1]]
    if team=='creator' and re.search(r'\b(?:somente|apenas)\s+o\s+slogan\b',goal,re.I):spec['single_line']=True;spec['plain_text']=True
    # Narrow grammar: explicitly stated unit cost, sale price, quantity and no other costs.
    if team=='business' and set(spec.get('json_fields',{}))==set(FIN_FIELDS) and re.search(r'\bsem outros custos\b',goal,re.I):
        m=re.search(r'\bcusta\s+R\$\s*(\d+(?:[.,]\d{1,2})?)\s+e\s+[ée]\s+vendido\s+por\s+R\$\s*(\d+(?:[.,]\d{1,2})?)\s*;\s*s[aã]o\s+vendidas\s+(\d+)\s+unidades\b',goal,re.I)
        if m:spec['finance']={'unit_cost':m[1].replace(',','.'),'unit_price':m[2].replace(',','.'),'quantity':int(m[3])}
    try:return validate(spec)
    except ValueError:
        spec.pop('finance',None)
        try:return validate(spec)
        except ValueError:return {}
def matches(v,kind):
    if kind=='any':return True
    if kind=='number':return type(v) in (int,float) and abs(v)<=1e20 and math.isfinite(v)
    return type(v) is {'integer':int,'string':str,'boolean':bool,'array':list,'object':dict}[kind]
def checks(out,spec):
    rows=[]
    def add(name,ok,scope):rows.append({'check':name,'passed':bool(ok),'scope':scope})
    fields=spec.get('json_fields')
    obj=None
    if fields:
        try:obj=parse_output(out)
        except (ValueError,RecursionError):pass
        add('JSON exact keys and types: '+json.dumps(fields,ensure_ascii=False),obj is not None and set(obj)==set(fields) and all(matches(obj[k],v) for k,v in fields.items()),'Exact field names and primitive types; no semantic guarantee')
    if spec.get('max_words'):add('Maximum '+str(spec['max_words'])+' words',0<len(out.split())<=spec['max_words'],'Whitespace-separated words')
    if spec.get('single_line'):add('Single line only','\n' not in out.strip(),'Format only')
    if spec.get('plain_text'):add('Plain text only',bool(out.strip()) and not any(x in out for x in ('{','}','[',']',chr(96)*3)),'Rejects JSON wrappers and fenced blocks')
    for word in spec.get('required_words',[]):add('Required word: '+word,bool(re.search(r'(?<!\w)'+re.escape(word)+r'(?!\w)',out,re.I)),'Whole-word literal')
    if 'finance' in spec and set(fields or {})==set(FIN_FIELDS):
        expected=financial(spec['finance'])
        add('Financial values match computed evidence',obj is not None and set(obj)==set(expected) and all(matches(obj[k],'number') and obj[k]==v for k,v in expected.items()),'Gross margin = gross profit / revenue; explicit unit inputs')
    return rows

def schema(spec):
    fields=spec.get('json_fields')
    if not fields:return None
    return {'type':'object','properties':{k:({} if t=='any' else {'type':t}) for k,t in fields.items()},'required':list(fields),'additionalProperties':False}

def describe(spec):
    lines=[]
    if spec.get('json_fields'):lines.append('Exact JSON fields and types: '+json.dumps(spec['json_fields'],ensure_ascii=False)+'. Never translate the field names.')
    if spec.get('plain_text'):lines.append('Return the requested text itself, not a JSON object, not metadata, not a code block.')
    if spec.get('single_line'):lines.append('One line only.')
    if spec.get('max_words'):lines.append('At most '+str(spec['max_words'])+' words.')
    if spec.get('required_words'):lines.append('Include these exact words: '+', '.join(spec['required_words'])+'.')
    return ' '.join(lines)
def text_envelope_schema():
    return {'type':'object','properties':{'text':{'type':'string'}},'required':['text'],'additionalProperties':False}
def unwrap_text(result):
    # Preserve the original model output for audit; only unwrap a strict internal envelope.
    try:
        obj=parse_output(result['text'])
        if set(obj)!={'text'} or not isinstance(obj['text'],str) or not obj['text'].strip():return result
    except (ValueError,RecursionError):return result
    import hashlib
    raw=result['text'];out=obj['text'].strip()
    return dict(result,raw_model_output=raw,raw_model_sha256=hashlib.sha256(raw.encode()).hexdigest(),text=out,sha256=hashlib.sha256(out.encode()).hexdigest())
