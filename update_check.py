"""Explicit opt-in update check. Never downloads or executes an installer."""
import json,re,urllib.request,urllib.error
API='https://api.github.com/repos/DiogoAbreu01/Einward/releases?per_page=30'
BASE='https://github.com/DiogoAbreu01/Einward/releases/tag/'
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def version(s):
    m=re.fullmatch(r'v?(\d{1,4})\.(\d{1,4})\.(\d{1,4})(-beta)?',s)
    if not m:raise ValueError('Invalid version')
    return (*map(int,m.groups()[:3]),0 if m[4] else 1)
def select(releases,current,allow_beta=True):
    if not isinstance(releases,list):raise ValueError('Invalid release list')
    items=[]
    for r in releases:
        if not isinstance(r,dict) or r.get('draft') is not False:continue
        tag=r.get('tag_name')
        if not isinstance(tag,str):continue
        try:v=version(tag)
        except ValueError:continue
        if not tag.startswith('v') or (not allow_beta and (r.get('prerelease') or v[-1]==0)):continue
        if v<=version(current):continue
        filename='EinwardSetup-'+tag[1:]+'.exe'
        assets=r.get('assets',[])
        if not isinstance(assets,list):continue
        asset=next((a for a in assets if isinstance(a,dict) and a.get('name')==filename and a.get('state')=='uploaded'),None)
        if not asset:continue
        digest=asset.get('digest','')
        if not isinstance(digest,str) or not re.fullmatch(r'sha256:[0-9a-f]{64}',digest):digest=None
        items.append((v,{'tag':tag,'url':BASE+tag,'digest':digest,'prerelease':bool(r.get('prerelease'))}))
    return max(items,key=lambda x:x[0])[1] if items else None
def check(current):
    req=urllib.request.Request(API,headers={'Accept':'application/vnd.github+json','User-Agent':'Einward-Update-Check'})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=12) as response:
        data=response.read(2*1024*1024+1)
    if len(data)>2*1024*1024:raise ValueError('Release response too large')
    return select(json.loads(data),current,allow_beta=current.endswith('-beta'))
