"""Non-invasive hardware budget and GGUF preflight. Does not modify swap."""
from pathlib import Path
import shutil,struct
GIB=2**30
PROFILES=[('Nano',8,2),('Lite',16,4),('Core',24,8),('Plus',32,14),('Pro',64,32),('Ultra',128,70)]
def plan(total,free,model_bytes,context=2048):
    weights=model_bytes/GIB
    reserve=2.5
    # This is a conservative disk-size heuristic, not a tensor allocation prediction.
    context_margin=max(.5,context/4096)
    available=max(0,free-reserve-context_margin)
    return {'weights_gib':round(weights,2),'reserve_gib':reserve,'context_margin_gib':context_margin,'available_gib':round(available,2),'eligible':weights<=available,'note':'Weight file size is not peak RAM/VRAM. Benchmark before use.'}
def inspect_gguf(path,free,total,context=2048):
    p=Path(path)
    with p.open('rb') as f:
        header=f.read(24)
    if len(header)!=24 or header[:4]!=b'GGUF':raise ValueError('Invalid GGUF header')
    version,tensors,metadata=struct.unpack('<IQQ',header[4:])
    if version not in (2,3):raise ValueError('Unsupported GGUF version')
    out=plan(total,free,p.stat().st_size,context)
    out.update({'name':p.name,'version':version,'tensors':tensors,'metadata_entries':metadata,'disk_free_gib':round(shutil.disk_usage(p.parent).free/GIB,2)})
    return out
