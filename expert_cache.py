"""Bounded LRU byte-block cache experiment on real expert tensor spans.
Synthetic access pattern; not expert routing, not an inference runtime."""
import collections,hashlib,random,time,json,sys
from pathlib import Path
import gguf_directory as g
BLOCK=1024*1024
class Cache:
    def __init__(self,fp,capacity):
        if not 0<=capacity<=128:raise ValueError('Invalid cache capacity')
        self.fp=fp;self.capacity=capacity;self.blocks=collections.OrderedDict();self.hits=0;self.read_bytes=0;self.misses=0
    def get(self,offset):
        if offset in self.blocks:
            self.hits+=1;self.blocks.move_to_end(offset);return self.blocks[offset]
        self.misses+=1;self.fp.seek(offset);b=self.fp.read(BLOCK)
        if len(b)!=BLOCK:raise ValueError('Short block')
        self.read_bytes+=len(b)
        if self.capacity:
            if len(self.blocks)>=self.capacity:self.blocks.popitem(last=False)
            self.blocks[offset]=b
        return b
def trace(path):
    spans=g.inspect(path,True)['expert_spans'];rng=random.Random(42)
    blocks=[o+(n//2//BLOCK)*BLOCK for o,n in spans if n>=2*BLOCK]
    if len(blocks)<16:raise ValueError('Insufficient expert tensor spans')
    hot=rng.sample(blocks,16);cold=[o for o in blocks if o not in hot]
    return [rng.choice(hot if rng.random()<.8 or not cold else cold) for _ in range(192)]
def run(path,offsets,cap):
    start=time.perf_counter();digest=hashlib.sha256()
    with Path(path).open('rb') as f:
        c=Cache(f,cap)
        for offset in offsets:digest.update(c.get(offset))
    return {'capacity_mib':cap,'hits':c.hits,'misses':c.misses,'application_read_mib':c.read_bytes//BLOCK,'seconds':round(time.perf_counter()-start,3),'digest':digest.hexdigest()}
def benchmark(path):
    offsets=trace(path);a=run(path,offsets,0);b=run(path,offsets,32)
    if a['digest']!=b['digest']:raise RuntimeError('Cache integrity mismatch')
    return {'pattern':'synthetic seeded 80% hot-set access; 192 1-MiB reads; OS cache uncontrolled','baseline':a,'lru':b,'same_bytes':True,'note':'No inference, no GPU cache or expert dispatch; physical disk reads not measured.'}
if __name__=='__main__':
    r=benchmark(sys.argv[1]);print(json.dumps(r,indent=2));Path('audit-moe-cache-v09.json').write_text(json.dumps(r,indent=2))
