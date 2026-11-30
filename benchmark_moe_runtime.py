"""One-off guarded MoE cache trial, not an application admission override."""
import subprocess,time,json,sys
from pathlib import Path
import einward as e
import gguf_directory as directory
from win_job import Job
def run(exe,model,outdir):
    exe,model,outdir=Path(exe).resolve(),Path(model).resolve(),Path(outdir)
    outdir.mkdir(parents=True,exist_ok=True)
    initial=e.memory()
    if initial['free_gib']<6 or initial.get('commit_available_gib',0)<7:raise RuntimeError('Insufficient initial RAM/commit for experimental trial')
    if e.ollama('ps').get('models'):raise RuntimeError('Ollama must be idle')
    info=directory.inspect(model)
    if info['architecture']!='qwen35moe' or info['weights_file_gib']>10 or info['other_span_gib']>2:raise RuntimeError('Not the bounded experimental model profile')
    devices=subprocess.run([str(exe),'--list-devices'],capture_output=True,text=True,timeout=15,cwd=exe.parent)
    import re
    free=re.search(r'Vulkan0:.*\((\d+) MiB,\s*(\d+) MiB free\)',devices.stdout+devices.stderr)
    if not free or int(free[2])<6000:raise RuntimeError('Insufficient detected Vulkan VRAM')
    args=[str(exe),'-m',str(model),'-lm','mmap','-lzm','on','--no-repack','--cpu-moe','--moe-cache-mib','256','--moe-cache-cpu-share','0.5','-ngl','99','--fit','off','-c','512','-b','32','-ub','16','-n','12','-t','4','--no-warmup','--single-turn','--simple-io','--no-display-prompt','--temp','0','--reasoning','off','--reasoning-budget','0','-p','Reply with exactly READY.']
    start=time.monotonic();samples=[];reason='normal'
    with (outdir/'stdout.txt').open('wb') as o,(outdir/'stderr.txt').open('wb') as err,Job() as job:
        p=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=o,stderr=err,cwd=exe.parent,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            job.assign(p)
            while p.poll() is None:
                m=e.memory();samples.append((m['free_gib'],m['commit_available_gib']))
                if m['free_gib']<2.5 or m['commit_available_gib']<2.5 or time.monotonic()-start>65:
                    reason='memory/commit guard' if min(samples[-1])<2.5 else 'timeout';p.terminate();break
                time.sleep(.1)
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill();p.wait()
        finally:
            if p.poll() is None:p.kill();p.wait()
    txt=(outdir/'stdout.txt').read_text(encoding='utf-8',errors='replace')
    log=(outdir/'stderr.txt').read_text(encoding='utf-8',errors='replace')
    result={'initial':initial,'min_free_gib':min((x[0] for x in samples),default=initial['free_gib']),'min_commit_gib':min((x[1] for x in samples),default=initial['commit_available_gib']),'seconds':round(time.monotonic()-start,2),'exit_code':p.returncode,'stop_reason':reason,'ready':any(x.strip()=='READY' for x in txt.splitlines()),'stdout_tail':txt[-1500:],'stderr_tail':log[-2500:],'cache_mib_requested':256,'offload_requested':True,'note':'Single experimental run; not a validated production profile.'}
    (outdir/'result.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,ensure_ascii=True),flush=True)
if __name__=='__main__':run(*sys.argv[1:])
