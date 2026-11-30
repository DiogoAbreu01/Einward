"""Synthetic live mission using explicitly supplied local llama.cpp paths."""
import sys,time,json
from pathlib import Path
import einward as e
from llama_backend import LocalBackend
def run(exe,model):
    if e.ollama('ps').get('models'):raise RuntimeError('Unload other model first')
    spec={'function':'add','cases':[{'args':[2,3],'expected':5},{'args':[-4,3],'expected':-1},{'args':[0,0],'expected':0}]}
    j=e.make_job('developer','Return only one fenced Python block: def add(a,b) returning a+b.',Path(model).name,'eco',arithmetic_spec=spec)
    j['backend']='llama.cpp';b=LocalBackend(exe,model,e.memory,2048,0,lambda:j.get('cancel',False))
    started=time.monotonic()
    with b:e.execute(j,b.generate)
    r={'status':j['status'],'stages':len(j['steps']),'seconds':round(time.monotonic()-started,2),'min_free_gib':min(b.samples,default=None),'process_exited':b.p.poll() is not None,'output':j['steps'][-1]['text'] if j['steps'] else '', 'verification':j.get('verification'),'error':j.get('error')}
    e.atomic(e.ROOT/'audit-gguf-v07.json',r);print(json.dumps(r,ensure_ascii=True),flush=True)
if __name__=='__main__':run(*sys.argv[1:])
