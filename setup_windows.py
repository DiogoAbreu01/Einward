"""Per-user installer for the native Windows beta; no administrator rights."""
import os,sys,zipfile,shutil,hashlib,json,subprocess,tempfile
from pathlib import Path
VERSION='0.16.0-beta'
ASSETS=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))
def extract_verified(archive,dest,expected):
    archive=Path(archive);dest=Path(dest).resolve()
    if hashlib.sha256(archive.read_bytes()).hexdigest().lower()!=expected.lower():raise ValueError('Package checksum mismatch.')
    with zipfile.ZipFile(archive) as z:
        if len(z.infolist())>10000:raise ValueError('Too many archive members')
        if sum(i.file_size for i in z.infolist())>250*1024*1024:raise ValueError('Package exceeds size limit.')
        seen=set()
        for i in z.infolist():
            p=Path(i.filename)
            if p.is_absolute() or '..' in p.parts or any(':' in x for x in p.parts) or (i.external_attr>>16)&0o170000==0o120000:raise ValueError('Unsafe archive member.')
            resolved=(dest/p).resolve()
            if not resolved.is_relative_to(dest):raise ValueError('Archive path escape.')
            name=str(resolved).casefold()
            if name in seen or any(x.endswith((' ','.')) for x in p.parts):raise ValueError('Duplicate or ambiguous archive path.')
            seen.add(name)
        if z.testzip() is not None:raise ValueError('Package CRC failed.')
        z.extractall(dest)
    if not (dest/'Einward'/'Einward.exe').is_file():raise ValueError('Executable missing.')
def install(base,shortcut=True):
    base=Path(base);base.mkdir(parents=True,exist_ok=True)
    target=base/('app-'+VERSION)
    if target.exists():raise FileExistsError('Version already installed; use the existing application.')
    stage=Path(tempfile.mkdtemp(prefix='setup-',dir=base))
    try:
        manifest=json.loads((ASSETS/'payload.json').read_text(encoding='utf-8'))
        extract_verified(ASSETS/'payload.zip',stage,manifest['sha256'])
        (stage/'Einward').rename(target)
    finally:shutil.rmtree(stage,ignore_errors=True)
    exe=target/'Einward.exe'
    if shortcut:
        env=dict(os.environ,EINWARD_EXE=str(exe))
        cmd="$w=New-Object -ComObject WScript.Shell; $p=Join-Path ([Environment]::GetFolderPath('Desktop')) 'Einward.lnk'; $s=$w.CreateShortcut($p); $s.TargetPath=$env:EINWARD_EXE; $s.WorkingDirectory=(Split-Path $env:EINWARD_EXE); $s.Save()"
        subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',cmd],env=env,check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=30)
    return exe
def main():
    if len(sys.argv)==3 and sys.argv[1]=='--test-install':
        install(Path(sys.argv[2]),False);return
    import tkinter as tk
    from tkinter import messagebox
    root=tk.Tk();root.title('Einward Setup');root.geometry('540x300');root.configure(bg='#0B1020');root.resizable(False,False)
    tk.Label(root,text='E I N W A R D',fg='#78B7FF',bg='#0B1020',font=('Segoe UI Semibold',24)).pack(pady=(25,10))
    tk.Label(root,text='Instalação local • Windows x64\nSem permissões de administrador.\nOllama e modelos não estão incluídos.',fg='#F1F5F9',bg='#0B1020',font=('Segoe UI',12),justify='center').pack(pady=12)
    def go():
        try:
            exe=install(Path(os.environ['LOCALAPPDATA'])/'Einward')
            messagebox.showinfo('Einward','Instalação concluída. Atalho criado na área de trabalho.')
            if messagebox.askyesno('Einward','Abrir aplicativo agora?'):os.startfile(str(exe))
            root.destroy()
        except Exception as ex:messagebox.showerror('Einward',str(ex))
    tk.Button(root,text='INSTALAR EINWARD',command=go,bg='#78B7FF',fg='#0B1020',relief='flat',font=('Segoe UI Semibold',12),padx=20,pady=10).pack(pady=12)
    root.mainloop()
if __name__=='__main__':main()
