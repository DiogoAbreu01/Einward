"""Controlled small-model mmap benchmark. No pagefile changes."""
import subprocess,time,json,sys,hashlib
from pathlib import Path
import einward as e
from memory_planner import inspect_gguf
def run(exe,model,outdir,gpu=0):
    outdir.mkdir(exist_ok=True,parents=True)
    m=e.memory()
    if m['free_gib']<5.5 or not inspect_gguf(model,m['free_gib'],m['total_gib'])['eligible']:raise RuntimeError('Preflight blocked')
    if e.ollama('ps').get('models'):raise RuntimeError('Unload other model first')
    args=[str(exe),'-m',str(model),'-lm','mmap','-ngl',str(gpu),'-c','512','-n','48','-t','4','--no-warmup','--single-turn','--simple-io','--no-display-prompt','--temp','0','--reasoning','off','--reasoning-budget','0','-p','/no_think\nReply with exactly the word READY.']
    start=time.monotonic(); samples=[]; reason='normal'
    with (outdir/'stdout.txt').open('wb') as o,(outdir/'stderr.txt').open('wb') as err:
        p=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=o,stderr=err,cwd=exe.parent,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            while p.poll() is None:
                f=e.memory()['free_gib'];samples.append(f)
                if f<2.5 or time.monotonic()-start>90:
                    reason='memory guard' if f<2.5 else 'timeout';p.terminate();break
                time.sleep(.15)
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill();p.wait()
        finally:
            if p.poll() is None:p.kill();p.wait()
    text=(outdir/'stdout.txt').read_text(encoding='utf-8',errors='replace')
    log=(outdir/'stderr.txt').read_text(encoding='utf-8',errors='replace')
    result={'backend':'llama.cpp','gpu_layers':gpu,'load_mode':'mmap','elapsed_s':round(time.monotonic()-start,2),'initial_free_gib':m['free_gib'],'min_sampled_free_gib':min(samples,default=m['free_gib']),'exit_code':p.returncode,'stop_reason':reason,'ready_in_output':any(line.strip()=='READY' for line in text.splitlines()),'thinking_disabled':True,'output_tail':text[-1000:],'log_tail':log[-2500:]}
    (outdir/'result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=True),flush=True)
    return result
if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),Path(sys.argv[3]),int(sys.argv[4]))
