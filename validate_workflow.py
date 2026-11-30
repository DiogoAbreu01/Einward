import json,time
import einward as e,team_workflow as w,role_router as r
def main():
    n='qwen3.5:2b-q4_K_M';e.allowed_model(n,e.models(),'eco')
    plan=[{'id':'tagline','team':'creator','goal':'Return one short English tagline for a private local AI tool. Include the exact phrase LOCAL PRIVACY.','depends_on':[],'criteria':['LOCAL PRIVACY']},{'id':'review','team':'auditor','goal':'Review the prior tagline and quote it exactly. Include the phrase LOCAL PRIVACY. State one limitation.','depends_on':['tagline'],'criteria':['LOCAL PRIVACY']}]
    j=w.make('Create and review a local AI tagline.',n,'eco',plan);j['approved']=True
    seq=r.Sequential(e.ollama,e.allowed_model,e.models,e.generate,lambda:j.get('cancel',False))
    started=time.monotonic();w.execute(j,e,seq)
    result={'status':j['status'],'tasks':j['tasks'],'seconds':round(time.monotonic()-started,2),'error':j.get('error'),'artifacts':j.get('artifacts')}
    e.atomic(e.ROOT/'audit-workflow-v011.json',result);print(json.dumps(result,ensure_ascii=True),flush=True)
if __name__=='__main__':main()
