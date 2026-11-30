"""Read GGUF metadata and tensor directory without mapping or allocating weights."""
import struct,os,math
from pathlib import Path
FIXED={0:1,1:1,2:2,3:2,4:4,5:4,6:4,7:1,10:8,11:8,12:8}
class Reader:
    def __init__(self,f,size):self.f=f;self.size=size
    def read(self,n):
        if n<0 or n>self.size-self.f.tell():raise ValueError('Truncated GGUF')
        b=self.f.read(n)
        if len(b)!=n:raise ValueError('Truncated GGUF')
        return b
    def skip(self,n):
        if n<0 or n>self.size-self.f.tell():raise ValueError('Invalid GGUF span')
        self.f.seek(n,1)
    def u32(self):return struct.unpack('<I',self.read(4))[0]
    def u64(self):return struct.unpack('<Q',self.read(8))[0]
    def string(self,retain=True):
        n=self.u64()
        if n>64*1024*1024:raise ValueError('GGUF string exceeds bound')
        if not retain:self.skip(n);return None
        if n>65536:raise ValueError('GGUF key exceeds bound')
        return self.read(n).decode('utf-8','strict')
    def value(self,t,retain=False):
        if t in FIXED:
            n=FIXED[t]
            if not retain:self.skip(n);return None
            return struct.unpack({0:'<B',1:'<b',2:'<H',3:'<h',4:'<I',5:'<i',6:'<f',7:'<?',10:'<Q',11:'<q',12:'<d'}[t],self.read(n))[0]
        if t==8:return self.string(retain)
        if t==9:
            subtype=self.u32();n=self.u64()
            if n>5_000_000:raise ValueError('GGUF array exceeds bound')
            if subtype in FIXED:self.skip(n*FIXED[subtype])
            elif subtype==8:
                for _ in range(n):self.string(False)
            else:raise ValueError('Unsupported GGUF array type')
            return None
        raise ValueError('Unsupported GGUF metadata type')
def inspect(path,include_spans=False):
    p=Path(path);size=p.stat().st_size
    with p.open('rb') as f:
        r=Reader(f,size)
        if r.read(4)!=b'GGUF' or r.u32() not in (2,3):raise ValueError('Unsupported GGUF')
        nt,nm=r.u64(),r.u64()
        if nt>100000 or nm>100000:raise ValueError('GGUF directory exceeds bound')
        meta={}
        for _ in range(nm):
            k=r.string();t=r.u32()
            keep=k in ('general.architecture','general.alignment') or k.endswith(('.expert_count','.expert_used_count','.block_count'))
            v=r.value(t,keep)
            if keep:meta[k]=v
        tensors=[]
        for _ in range(nt):
            name=r.string();nd=r.u32()
            if not 1<=nd<=4:raise ValueError('Invalid tensor dimension count')
            dims=[r.u64() for _ in range(nd)]
            typ,offset=r.u32(),r.u64()
            tensors.append((offset,name,dims,typ))
        alignment=meta.get('general.alignment',32)
        if type(alignment)!=int or not 1<=alignment<=4096 or alignment&(alignment-1):raise ValueError('Invalid alignment')
        start=(f.tell()+alignment-1)//alignment*alignment
    tensors.sort();payload=size-start
    if payload<0 or any(x[0]>=payload for x in tensors):raise ValueError('Invalid tensor offset')
    arch=meta.get('general.architecture','unknown');count=meta.get(arch+'.expert_count',0);active=meta.get(arch+'.expert_used_count',0)
    expert_bytes=0;expert_tensors=0;by_layer={};spans=[]
    for i,(off,name,dims,typ) in enumerate(tensors):
        span=(tensors[i+1][0] if i+1<len(tensors) else payload)-off
        if span<=0:raise ValueError('Invalid overlapping directory offsets')
        # llama.cpp packed routed experts use *_exps tensors with expert count as an axis.
        if '_exps.' in name and count and dims[-1]==count:
            expert_bytes+=span;expert_tensors+=1
            if include_spans:spans.append((start+off,span))
            layer=name.split('.')[1] if name.startswith('blk.') else 'other'
            by_layer[layer]=by_layer.get(layer,0)+span
    result={'architecture':arch,'weights_file_gib':round(size/2**30,3),'tensor_count':nt,'routed_expert_count':count,'active_experts':active,'expert_tensor_count':expert_tensors,'expert_tensor_span_gib':round(expert_bytes/2**30,3),'other_span_gib':round((payload-expert_bytes)/2**30,3),'estimated_one_expert_all_layers_mib':round(expert_bytes/count/2**20,2) if count else None,'max_one_expert_layer_mib':round(max(by_layer.values(),default=0)/count/2**20,2) if count else None,'layers_with_experts':len(by_layer),'note':'Directory offset spans include alignment; estimates only. Not measured resident memory or runtime cache hit rate.'}
    if include_spans:result['expert_spans']=spans
    return result
