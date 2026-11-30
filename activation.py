"""Activation service. Public beta remains unlocked; commercial trust anchor is unset."""
import json,os,tempfile
from pathlib import Path
import offline_license as lic
# Set only in a separately reviewed commercial build. Never load a user-supplied trust anchor.
ISSUER_PUBLIC_KEY=None
BUILD_CHANNEL="beta"
def read_bounded(path):
    with Path(path).open('rb') as f:raw=f.read(8193)
    if len(raw)>8192:raise ValueError('License file exceeds limit.')
    return raw.decode('utf-8')
class Activation:
    def __init__(self,root,public_key=ISSUER_PUBLIC_KEY):
        self.path=Path(root)/'activation.json';self.key=public_key
        if BUILD_CHANNEL!='beta' and self.key is None:raise RuntimeError('Commercial build requires trusted issuer')
    def status(self):
        if self.key is None:return {'mode':'beta','teams':sorted(lic.TEAMS),'expires':None}
        if not self.path.exists():return {'mode':'inactive','teams':[],'expires':None}
        try:p=lic.verify(read_bounded(self.path),self.key)
        except (ValueError,OSError,UnicodeError):return {'mode':'invalid','teams':[],'expires':None}
        return {'mode':'activated','teams':p['teams'],'expires':p['expires'],'license_id':p['license_id']}
    def require(self,teams):
        status=self.status()
        if not lic.permitted(status,teams):raise PermissionError('Team not activated.')
    def activate(self,source):
        if self.key is None:raise ValueError('No commercial issuer configured in this beta.')
        raw=read_bounded(source);p=lic.verify(raw,self.key)
        fd,tmp=tempfile.mkstemp(prefix='activation-',suffix='.tmp',dir=self.path.parent)
        try:
            with os.fdopen(fd,'w',encoding='utf-8') as f:f.write(raw);f.flush();os.fsync(f.fileno())
            os.replace(tmp,self.path)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
        return p
    def deactivate(self):
        self.path.unlink(missing_ok=True)
