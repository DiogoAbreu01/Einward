"""Sequential, explicitly assigned local models; no cloud models or parallel loading."""
import time
ROLES=('planner','specialist','reviewer','editor')
def validate(mapping,available=None):
    if mapping is None:return {}
    if not isinstance(mapping,dict) or set(mapping)-set(ROLES):raise ValueError('Invalid role mapping.')
    if any(not isinstance(v,str) or not v or len(v)>200 or 'cloud' in v.lower() for v in mapping.values()):raise ValueError('Only local models are permitted.')
    if available is not None:
        names={m['name'] for m in available}
        if not set(mapping.values())<=names:raise ValueError('Role model not installed locally.')
    return dict(mapping)
class Sequential:
    def __init__(self,api,admit,available,generate,cancel=lambda:False):
        self.api=api;self.admit=admit;self.available=available;self.generate=generate;self.cancel=cancel;self.previous=None;self.switches=0
    def __call__(self,model,role,instruction,context,mode):
        if self.cancel():raise RuntimeError('Cancelled')
        if self.previous and self.previous!=model:
            # Release only the prior model used by this mission.
            self.api('generate',{'model':self.previous,'keep_alive':0},timeout=30)
            until=time.monotonic()+15
            while any(m.get('name')==self.previous or m.get('model')==self.previous for m in self.api('ps').get('models',[])):
                if self.cancel():raise RuntimeError('Cancelled')
                if time.monotonic()>until:raise RuntimeError('Previous model did not unload.')
                time.sleep(.2)
            self.switches+=1
        self.admit(model,self.available(),mode)
        self.previous=model
        return self.generate(model,role,instruction,context,mode)
