import os,sys,subprocess,time,tempfile,json
from pathlib import Path
from win_job import Job
def owner(marker):
    j=Job();p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)']);j.assign(p);Path(marker).write_text(str(p.pid));time.sleep(60)
def test():
    with tempfile.TemporaryDirectory() as t:
        marker=Path(t)/'pid';p=subprocess.Popen([sys.executable,__file__,'owner',str(marker)])
        try:
            for _ in range(100):
                if marker.exists():break
                time.sleep(.05)
            child=int(marker.read_text())
            import ctypes
            k=ctypes.WinDLL('kernel32',use_last_error=True);k.OpenProcess.restype=ctypes.c_void_p;k.OpenProcess.argtypes=[ctypes.c_uint,ctypes.c_int,ctypes.c_uint];k.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_uint];k.CloseHandle.argtypes=[ctypes.c_void_p]
            h=k.OpenProcess(0x100000,False,child)
            if not h:raise RuntimeError('No child handle')
            try:p.kill();p.wait(timeout=5);assert k.WaitForSingleObject(h,5000)==0;print('FORCED PARENT TERMINATION: CHILD EXITED')
            finally:k.CloseHandle(h)
        finally:
            if p.poll() is None:p.kill();p.wait()
if __name__=='__main__':
    if len(sys.argv)>1:owner(sys.argv[2])
    else:test()
