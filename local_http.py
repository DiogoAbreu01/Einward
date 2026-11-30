"""Direct, bounded loopback HTTP. No proxies or redirects."""
import json,urllib.request
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def open_local(path,body=None,timeout=8):
    if path not in ('tags','ps','chat','generate','pull','show'):raise ValueError('Unsupported local endpoint')
    req=urllib.request.Request('http://127.0.0.1:11434/api/'+path,data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json'})
    return urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(req,timeout=timeout)
def json_local(path,body=None,timeout=8):
    with open_local(path,body,timeout) as r:raw=r.read(4*1024*1024+1)
    if len(raw)>4*1024*1024:raise ValueError('Local response exceeds limit')
    return json.loads(raw)
