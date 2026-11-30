"""Synthetic two-model mission using sequential Ollama routing."""
import json,time
import einward as e,role_router as r
def main():
    a='qwen3:1.7b';b='qwen3.5:2b-q4_K_M'
    spec={'function':'add','cases':[{'args':[2,3],'expected':5},{'args':[-4,3],'expected':-1},{'args':[0,0],'expected':0}]}
    j=e.make_job('developer','Return exactly one Python fenced block implementing add(a,b) with one arithmetic return.',b,'eco',arithmetic_spec=spec,role_models={'planner':a,'specialist':b,'reviewer':a,'editor':b})
    seq=r.Sequential(e.ollama,e.allowed_model,e.models,e.generate,lambda:j.get('cancel',False))
    start=time.monotonic();e.execute(j,seq)
    result={'status':j['status'],'models':[s['model'] for s in j['steps']],'switches':seq.switches,'elapsed_seconds':round(time.monotonic()-start,2),'output':j['steps'][-1]['text'] if j['steps'] else '', 'checks':j.get('verification'),'error':j.get('error')}
    e.atomic(e.ROOT/'audit-role-routing-v010.json',result);print(json.dumps(result,ensure_ascii=True),flush=True)
if __name__=='__main__':main()
