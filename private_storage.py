"""Windows user-scope DPAPI for private app data; exports are explicitly plaintext."""
import ctypes,os,sys,re,stat,tempfile,hashlib,json,base64
from ctypes import wintypes
from pathlib import Path
ENABLED=bool(getattr(sys,'frozen',False))
MAGIC=b'EINWARD-DPAPI-1\x00'
MAX_PRIVATE=16*1024*1024
class Blob(ctypes.Structure):
    _fields_=[('cbData',wintypes.DWORD),('pbData',ctypes.POINTER(ctypes.c_ubyte))]
def transform(data,protect):
    if os.name!='nt':raise RuntimeError('Windows DPAPI required')
    if not isinstance(data,bytes) or len(data)>MAX_PRIVATE+(0 if protect else 65536):raise ValueError('Private data too large')
    crypt=ctypes.WinDLL('crypt32',use_last_error=True);kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    buf=(ctypes.c_ubyte*len(data)).from_buffer_copy(data);src=Blob(len(data),buf);out=Blob()
    func=crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    func.argtypes=[ctypes.POINTER(Blob),wintypes.LPCWSTR if protect else ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(Blob)]
    func.restype=wintypes.BOOL
    kernel.LocalFree.argtypes=[ctypes.c_void_p];kernel.LocalFree.restype=ctypes.c_void_p
    if not func(ctypes.byref(src),None,None,None,None,1,ctypes.byref(out)):raise OSError(ctypes.get_last_error(),'DPAPI operation failed')
    try:return ctypes.string_at(out.pbData,out.cbData)
    finally:kernel.LocalFree(ctypes.cast(out.pbData,ctypes.c_void_p))
def wrap(raw):return MAGIC+transform(raw,True) if ENABLED else raw
def unwrap(raw):
    if raw.startswith(MAGIC):return transform(raw[len(MAGIC):],False)
    return raw
def reparse(p):
    try:
        s=Path(p).lstat()
        return stat.S_ISLNK(s.st_mode) or bool(getattr(s,'st_file_attributes',0)&0x400)
    except FileNotFoundError:return False
def leaf(root,name):
    root=Path(root)
    if not isinstance(name,str) or not 1<=len(name)<=200 or name in ('.','..') or re.search(r'[\\/:*?"<>|\x00-\x1f]',name) or name.endswith((' ','.')) or re.fullmatch(r'(?i)(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\..*)?',name):raise ValueError('Unsafe filename')
    p=root/name
    if reparse(root) or reparse(p) or p.resolve().parent!=root.resolve():raise ValueError('Unsafe storage path')
    return p
def job_id(value):
    if not isinstance(value,str) or not re.fullmatch(r'[a-f0-9]{32}',value):raise ValueError('Invalid mission identifier')
    return value
def job_file(root,ident,suffix):return leaf(root,job_id(ident)+suffix)
def job_dir(root,ident):
    p=leaf(root,job_id(ident));p.mkdir(exist_ok=True)
    if not p.is_dir() or reparse(p):raise ValueError('Unsafe delivery directory')
    return p
def write(path,raw,private=True):
    path=Path(path);leaf(path.parent,path.name)
    if len(raw)>MAX_PRIVATE:raise ValueError('Data exceeds limit')
    data=wrap(raw) if private else raw
    fd,tmp=tempfile.mkstemp(prefix='.einward-',suffix='.tmp',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        if private and ENABLED and unwrap(Path(tmp).read_bytes())!=raw:raise ValueError('Encryption verification failed')
        leaf(path.parent,path.name);os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def read(path,limit=MAX_PRIVATE):
    path=Path(path);leaf(path.parent,path.name)
    with path.open('rb') as f:raw=f.read(limit+65536+1)
    if len(raw)>limit+65536:raise ValueError('Private file too large')
    data=unwrap(raw)
    if len(data)>limit:raise ValueError('Private file too large')
    return data
def text(path,content):write(path,content.encode('utf-8'))
def json_write(path,obj):text(path,json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False))
def load_job(path):
    p=Path(path);ident=job_id(p.stem)
    if p.suffix!='.json':raise ValueError('Invalid history filename')
    obj=json.loads(read(p).decode('utf-8'))
    if not isinstance(obj,dict) or obj.get('id')!=ident or not isinstance(obj.get('goal'),str) or len(obj['goal'])>8000 or obj.get('team') not in ('developer','research','business','creator','auditor','data','universal','workflow') or obj.get('status') not in ('queued','running','completed','failed','cancelled','interrupted','needs_revision'):raise ValueError('Invalid history record')
    return obj
def artifact(folder,name,content):
    raw=content.encode('utf-8');text(leaf(folder,name),content)
    return {'name':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def note_encode(value):
    if not ENABLED:return value
    return 'dpapi1:'+base64.b64encode(transform(value.encode('utf-8'),True)).decode('ascii')
def note_decode(value):
    if value.startswith('dpapi1:'):return transform(base64.b64decode(value[7:],validate=True),False).decode('utf-8')
    return value
def migrate_file(p):
    if not ENABLED:return False
    p=Path(p);leaf(p.parent,p.name)
    with p.open('rb') as f:head=f.read(len(MAGIC))
    if head==MAGIC:return False
    raw=read(p);write(p,raw);return True
def migrate_tree(root):
    """Explicit user action. Preserve all content, skip unsafe entries, report failures."""
    count=0;fail=0
    for folder in ('missions','workspace','deliveries'):
        base=Path(root)/folder
        if reparse(base):fail+=1;continue
        for p in base.iterdir():
            try:
                if reparse(p):raise ValueError('Reparse point')
                if folder=='deliveries' and p.is_dir():
                    job_id(p.name)
                    for f in p.iterdir():
                        if f.is_file() and not reparse(f):count+=migrate_file(f)
                        else:fail+=1
                elif p.is_file() and folder!='deliveries':count+=migrate_file(p)
            except (OSError,ValueError,RuntimeError):fail+=1
    return count,fail
