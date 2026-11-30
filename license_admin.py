"""Separate administrator CLI. Never bundled in the consumer app.
Key creation is explicit and requires a password; no production keys created by tests."""
import argparse,datetime,getpass,json,uuid
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat,PrivateFormat,BestAvailableEncryption,load_pem_private_key
import offline_license as l
def generate(password):
    if not isinstance(password,bytes) or len(password)<16:raise ValueError('Passphrase must be at least 16 bytes')
    k=Ed25519PrivateKey.generate()
    return k.private_bytes(Encoding.PEM,PrivateFormat.PKCS8,BestAvailableEncryption(password)),l.b64(k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw))
def issue(key_data,password,teams,expires=None,issued=None):
    k=load_pem_private_key(key_data,password=password)
    if not isinstance(k,Ed25519PrivateKey):raise ValueError('Wrong key type')
    p={'schema':1,'product':'Einward','license_id':uuid.uuid4().hex,'teams':sorted(teams),'issued':issued or datetime.datetime.now(datetime.timezone.utc).date().isoformat(),'expires':expires}
    return json.dumps({'payload':p,'signature':l.b64(k.sign(l.payload(p)))},indent=2)
def outside_repo(path):
    p=Path(path).expanduser().resolve()
    root=Path(__file__).resolve().parent
    if p==root or root in p.parents:raise ValueError('Store keys and customer licenses outside the source repository.')
    return p
def exclusive(path,data):
    with path.open('xb') as f:f.write(data)
def main():
    ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='cmd',required=True)
    gen=sub.add_parser('keygen');gen.add_argument('--key',required=True)
    iss=sub.add_parser('issue');iss.add_argument('--key',required=True);iss.add_argument('--out',required=True);iss.add_argument('--teams',nargs='+',choices=sorted(l.TEAMS),required=True);iss.add_argument('--expires')
    args=ap.parse_args();path=outside_repo(args.key)
    pw=getpass.getpass('Private key passphrase: ').encode()
    if args.cmd=='keygen':
        if pw!=getpass.getpass('Confirm passphrase: ').encode():raise ValueError('Passphrases differ')
        pem,pub=generate(pw);exclusive(path,pem);print('Public verification key:',pub)
    else:
        dest=outside_repo(args.out)
        with path.open('rb') as f:key=f.read(16385)
        if len(key)>16384:raise ValueError('Key too large')
        doc=issue(key,pw,args.teams,args.expires);exclusive(dest,doc.encode());print('License written:',dest)
if __name__=='__main__':main()
