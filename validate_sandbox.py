import json,time
import docker_verifier as v,einward as e
from pathlib import Path
def run():
    a=v.check_engine()
    code="def check():\n import os\n return [os.getuid(),os.path.exists('/run/docker.sock'),any(line.split()[1]=='00000000' for line in open('/proc/net/route').read().splitlines()[1:] if line.split())]"
    r=v.run_case(a,code,'check',{'args':[],'expected':[65534,False,False]});print('ISOLATION',json.dumps(r),flush=True)
    assert r['passed']
    r=v.run_case(a,"def check():\n while True: pass",'check',{'args':[],'expected':None},seconds=3);print('TIME LIMIT',json.dumps(r),flush=True);assert not r['passed']
    n='qwen3.5:2b-q4_K_M';e.allowed_model(n,e.models(),'eco')
    spec={'function':'reverse','cases':[{'args':['abc'],'expected':'cba'},{'args':[[]],'expected':[]},{'args':[[1,2,3]],'expected':[3,2,1]}]}
    j=e.make_job('developer','Return exactly one Python fenced block implementing reverse(x) for strings and lists, with no other text.',n,'eco',sandbox_spec=spec);j['sandbox_approved']=True
    e.execute(j)
    result={'status':j['status'],'checks':j.get('verification'),'output':j['steps'][-1]['text'] if j['steps'] else None,'error':j.get('error')}
    e.atomic(e.ROOT/'audit-sandbox-v08.json',result);print('MISSION',json.dumps(result,ensure_ascii=True),flush=True)
if __name__=='__main__':run()
