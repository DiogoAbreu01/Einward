"""Opt-in Docker tests for generated Python, limited to official pinned image.
No host mounts, no network, non-root, constrained resources. Not a proof against
container escapes or malicious code that intentionally forges results."""
import json,re,subprocess,tempfile,time,uuid,os,math,shutil,threading
from pathlib import Path
IMAGE='python@sha256:7fbad8e4652eae0186429a6f26cf5b23e27e8c6fd7ac4d0cfd7a6988cdeea1e1'
HOST='npipe:////./pipe/dockerDesktopLinuxEngine'
LIMIT=65536
HARNESS="""import json,sys
p=json.load(sys.stdin)
ns={}
exec(compile(p['code'],'<generated>','exec'),ns,ns)
out=ns[p['function']](*p['args'])
print(json.dumps(out,allow_nan=False,ensure_ascii=True))
"""
def json_value(v,depth=0):
    if depth>8:raise ValueError('Value nesting too deep')
    if v is None or type(v) in (bool,str,int,float):
        if isinstance(v,str) and len(v)>4096:raise ValueError('String too long')
        if type(v) in (int,float) and (abs(v)>1e12 or not math.isfinite(v)):raise ValueError('Invalid number')
    elif isinstance(v,list) and len(v)<=100:
        for x in v:json_value(x,depth+1)
    elif isinstance(v,dict) and len(v)<=100:
        for k,x in v.items():json_value(k,depth+1);json_value(x,depth+1)
    else:raise ValueError('Unsupported JSON value')
def parse_spec(raw):
    if not raw.strip():return None
    if len(raw)>8192:raise ValueError('Test spec too long')
    x=json.loads(raw)
    if not isinstance(x,dict) or set(x)!={'function','cases'} or not isinstance(x['function'],str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,63}',x['function']) or not isinstance(x['cases'],list) or not 1<=len(x['cases'])<=8:raise ValueError('Expected function and 1-8 cases')
    for c in x['cases']:
        if not isinstance(c,dict) or set(c)!={'args','expected'} or not isinstance(c['args'],list) or len(c['args'])>8:raise ValueError('Invalid case')
        json_value(c['args']);json_value(c['expected'])
    return x
def docker_args():
    exe=Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'Docker'/'Docker'/'resources'/'bin'/'docker.exe'
    if not exe.is_file():raise RuntimeError('Docker Desktop CLI not installed')
    return [str(exe),'--host',HOST]
def env():
    e=dict(os.environ);e.pop('DOCKER_CONTEXT',None);e.pop('DOCKER_HOST',None);return e
def flags(name):
    return ['run','--rm','--interactive','--pull=never','--name',name,'--network=none','--read-only','--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=16m','--cap-drop=ALL','--security-opt=no-new-privileges','--pids-limit=32','--memory=128m','--memory-swap=128m','--cpus=0.5','--user=65534:65534','--log-driver=none',IMAGE,'python','-I','-B','-c',HARNESS]
def check_engine():
    args=docker_args()
    r=subprocess.run(args+['info','--format','{{.OSType}}'],capture_output=True,text=True,timeout=12,env=env(),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if r.returncode or r.stdout.strip()!='linux':raise RuntimeError('Local Docker Desktop Linux engine unavailable')
    r=subprocess.run(args+['image','inspect',IMAGE,'--format','{{.Id}}'],capture_output=True,text=True,timeout=12,env=env(),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if r.returncode or not re.fullmatch(r'sha256:[a-f0-9]{64}',r.stdout.strip()):raise RuntimeError('Pinned local Python image unavailable')
    return args
def read_prefix(path,n):
    with path.open('rb') as f:return f.read(n)
def run_case(args,code,fn,case,cancel=lambda:False,seconds=12):
    name='einward-test-'+uuid.uuid4().hex
    cf=getattr(subprocess,'CREATE_NO_WINDOW',0)
    payload=json.dumps({'code':code,'function':fn,'args':case['args']},ensure_ascii=True).encode()
    if len(payload)>65536:return {'passed':False,'error':'Input limit','expected':case['expected']}
    p=None;reason=None;out=bytearray();err=bytearray();overflow=threading.Event();lock=threading.Lock();threads=[]
    def drain(stream,dest):
        try:
            while True:
                chunk=stream.read1(4096)
                if not chunk:break
                with lock:
                    remaining=LIMIT-len(out)-len(err)
                    dest.extend(chunk[:max(0,remaining)])
                    if len(chunk)>remaining:overflow.set();break
        except OSError:overflow.set()
    def send():
        try:p.stdin.write(payload);p.stdin.flush()
        except (OSError,ValueError):pass
        finally:p.stdin.close()
    try:
        p=subprocess.Popen(args+flags(name),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env(),creationflags=cf)
        threads=[threading.Thread(target=drain,args=(p.stdout,out),daemon=True),threading.Thread(target=drain,args=(p.stderr,err),daemon=True),threading.Thread(target=send,daemon=True)]
        for t in threads:t.start()
        start=time.monotonic()
        while p.poll() is None:
            if cancel() or time.monotonic()-start>seconds or overflow.is_set():
                reason='cancelled' if cancel() else 'time/output limit';break
            time.sleep(.05)
    finally:
        if p is not None:
            if p.poll() is None:p.terminate()
            try:p.wait(timeout=3)
            except subprocess.TimeoutExpired:p.kill();p.wait()
            for t in threads:t.join(2)
            if any(t.is_alive() for t in threads):reason='pipe cleanup unconfirmed'
            else:
                p.stdout.close();p.stderr.close()
            try:
                cleanup=subprocess.run(args+['rm','-f',name],capture_output=True,text=True,timeout=8,env=env(),creationflags=cf)
                if cleanup.returncode and 'no such container' not in cleanup.stderr.lower():reason='container cleanup unconfirmed'
            except (OSError,subprocess.TimeoutExpired):reason='container cleanup unconfirmed'
    if reason or p.returncode or overflow.is_set():return {'passed':False,'error':reason or 'Container failed or output limit','expected':case['expected'],'stderr':bytes(err[:800]).decode('utf-8','replace')}
    try:
        actual=json.loads(bytes(out).decode('utf-8'));json_value(actual)
        return {'passed':json.dumps(actual,sort_keys=True,ensure_ascii=False)==json.dumps(case['expected'],sort_keys=True,ensure_ascii=False),'actual':actual,'expected':case['expected']}
    except (ValueError,UnicodeError,RecursionError):return {'passed':False,'error':'Expected one bounded JSON result','expected':case['expected']}
def verify(text,spec,cancel=lambda:False):
    spec=parse_spec(json.dumps(spec))
    f=chr(96)*3;blocks=re.findall(f+r'(?:python|py)[ \t]*\n(.*?)'+f,text,re.S|re.I)
    if len(blocks)!=1 or len(blocks[0])>8192:return {'passed':False,'cases':[],'error':'One Python block of at most 8192 characters required'}
    try:args=check_engine()
    except Exception as ex:return {'passed':False,'cases':[],'error':str(ex)}
    rows=[]
    for case in spec['cases']:
        if cancel():return {'passed':False,'cases':rows,'error':'Cancelled'}
        rows.append(run_case(args,blocks[0],spec['function'],case,cancel))
    return {'passed':all(r['passed'] for r in rows),'cases':rows,'image':IMAGE}
