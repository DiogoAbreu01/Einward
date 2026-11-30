"""Bounded arithmetic verification, NOT a general Python sandbox."""
import ast,operator,math,json,re
OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.FloorDiv:operator.floordiv,ast.Mod:operator.mod}
def num(v):
    if type(v) not in (int,float) or abs(v)>1e12 or not math.isfinite(v):raise ValueError('Numeric value outside allowed bounds.')
    return v
def evaluate(n,env):
    if isinstance(n,ast.Constant):return num(n.value)
    if isinstance(n,ast.Name) and n.id in env:return num(env[n.id])
    if isinstance(n,ast.BinOp) and type(n.op) in OPS:return num(OPS[type(n.op)](evaluate(n.left,env),evaluate(n.right,env)))
    if isinstance(n,ast.UnaryOp) and type(n.op) in (ast.UAdd,ast.USub):return num(evaluate(n.operand,env)*(1 if isinstance(n.op,ast.UAdd) else -1))
    raise ValueError('Unsupported expression. No code executed.')
def verify(source,spec):
    if len(source)>8192:raise ValueError('Source too long.')
    tree=ast.parse(source)
    if len(list(ast.walk(tree)))>160 or len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef):raise ValueError('Only one simple function is supported.')
    f=tree.body[0];a=f.args
    if f.name!=spec['function'] or f.decorator_list or f.returns or a.posonlyargs or a.kwonlyargs or a.vararg or a.kwarg or a.defaults or any(x.annotation for x in a.args) or len(f.body)!=1 or not isinstance(f.body[0],ast.Return) or len(a.args)>8:raise ValueError('Only a single arithmetic return without decorators, annotations or defaults is allowed.')
    rows=[]
    for case in spec['cases']:
        try:
            if len(case['args'])!=len(a.args):raise ValueError('Argument count mismatch.')
            actual=evaluate(f.body[0].value,dict(zip([x.arg for x in a.args],case['args'])))
            expected=num(case['expected']); ok=math.isclose(actual,expected,rel_tol=1e-9,abs_tol=1e-9)
            rows.append({'args':case['args'],'expected':expected,'actual':actual,'passed':ok})
        except (ValueError,ZeroDivisionError,OverflowError,TypeError) as ex:rows.append({'args':case['args'],'expected':case['expected'],'passed':False,'error':str(ex)})
    return rows
def parse_spec(raw):
    if not raw.strip():return None
    if len(raw)>4096:raise ValueError('Test spec too long.')
    obj=json.loads(raw)
    if not isinstance(obj,dict) or not isinstance(obj.get('function'),str) or not obj['function'].isidentifier() or not isinstance(obj.get('cases'),list) or not 1<=len(obj['cases'])<=20:raise ValueError('Provide function and 1–20 cases.')
    for c in obj['cases']:
        if not isinstance(c,dict) or not isinstance(c.get('args'),list) or len(c['args'])>8 or 'expected' not in c:raise ValueError('Invalid test case.')
        for n in c['args']+[c['expected']]:num(n)
    return obj
def check_output(text,spec):
    f=chr(96)*3; blocks=re.findall(f+r'(?:python|py)[ \t]*\n(.*?)'+f,text,re.S|re.I)
    if len(blocks)!=1:return {'passed':False,'cases':[],'error':'Exactly one fenced Python block required.'}
    try:
        rows=verify(blocks[0],spec);return {'passed':all(x['passed'] for x in rows),'cases':rows}
    except (SyntaxError,ValueError,KeyError,TypeError,RecursionError) as ex:return {'passed':False,'cases':[],'error':str(ex)}

def normalize_delivery(result,spec):
    # Never extract fragments, remove prose, or change source code.
    raw=result['text'];source=raw.strip()
    if not source or chr(96)*3 in source or result.get('truncated'):return result
    try:rows=verify(source,spec)
    except (SyntaxError,ValueError,KeyError,TypeError,RecursionError):return result
    if not rows or not all(x['passed'] for x in rows):return result
    import hashlib
    out=chr(96)*3+'python\n'+source+'\n'+chr(96)*3
    return dict(result,text=out,sha256=hashlib.sha256(out.encode()).hexdigest(),raw_model_output=raw,raw_model_sha256=hashlib.sha256(raw.encode()).hexdigest(),format_normalization='validated Python fence only')
