"""Local model resource manager. No remote inference or OS swap changes."""
import json,urllib.request,shutil,os
import local_http
CATALOG={
'qwen3:1.7b':(1.5,8,'Nano'),
'qwen3.5:2b-q4_K_M':(2.0,8,'Lite'),
'qwen3.5:4b-q4_K_M':(3.4,16,'Core'),
'qwen3.5:9b':(7.0,24,'Plus'),
'qwen3:14b':(10.0,32,'Pro')}
def recommended(available,free_gib):
    safe=[x for x in available if 0<x.get('bytes',0)<=max(0,free_gib-2.5)*2**30]
    return max(safe,key=lambda x:x['bytes'])['name'] if safe else None
def pull(name,notify,cancel=lambda:False):
    if name not in CATALOG:raise ValueError('Modelo fora do catálogo.')
    root=os.environ.get('OLLAMA_MODELS') or os.path.join(os.path.expanduser('~'),'.ollama','models')
    path=root
    while not os.path.exists(path):
        parent=os.path.dirname(path)
        if parent==path:break
        path=parent
    if shutil.disk_usage(path).free < (CATALOG[name][0]+2)*2**30:raise RuntimeError('Espaço insuficiente para download.')
    with local_http.open_local('pull',{'model':name,'stream':True},timeout=120) as res:
        while True:
            line=res.readline(65537)
            if not line:break
            if len(line)>65536:raise ValueError('Model status exceeds limit')
            if cancel():return False
            x=json.loads(line)
            if x.get('error'):raise RuntimeError(x['error'])
            notify(x.get('status',''),x.get('completed',0),x.get('total',0))
            if x.get('status')=='success':return True
    raise RuntimeError('Download interrompido antes da confirmação.')
