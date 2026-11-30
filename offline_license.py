"""Offline entitlement prototype. No production key or enforcement in the beta."""
import base64,datetime,json,re,uuid
from pathlib import Path
TEAMS=frozenset(('developer','research','business','creator','auditor','data','universal'))
def b64(raw):return base64.urlsafe_b64encode(raw).decode('ascii').rstrip('=')
def decode(s,n):
    if not isinstance(s,str) or not re.fullmatch(r'[A-Za-z0-9_-]+',s) or len(s)>n*2:raise ValueError('Invalid encoding')
    data=base64.urlsafe_b64decode(s+'='*(-len(s)%4))
    if len(data)!=n or b64(data)!=s:raise ValueError('Invalid encoding length')
    return data
def unique(pairs):
    obj={}
    for k,v in pairs:
        if k in obj:raise ValueError('Duplicate field')
        obj[k]=v
    return obj
def payload(p):
    if not isinstance(p,dict) or set(p)!={'schema','product','license_id','teams','issued','expires'}:raise ValueError('Invalid license fields')
    if type(p['schema']) is not int or p['schema']!=1 or p['product']!='Einward':raise ValueError('Invalid product')
    if not isinstance(p['license_id'],str) or not re.fullmatch(r'[a-f0-9]{32}',p['license_id']):raise ValueError('Invalid license ID')
    teams=p['teams']
    if not isinstance(teams,list) or not 1<=len(teams)<=7 or any(not isinstance(t,str) or t not in TEAMS for t in teams) or len(set(teams))!=len(teams):raise ValueError('Invalid team list')
    def date(v):
        if not isinstance(v,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',v):raise ValueError('Invalid date')
        return datetime.date.fromisoformat(v)
    issued=date(p['issued']);expires=date(p['expires']) if p['expires'] is not None else None
    if expires and expires<issued:raise ValueError('Invalid expiration')
    return json.dumps(p,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode('ascii')
def verify(raw,public_key,now=None):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.exceptions import InvalidSignature
    if not isinstance(raw,str) or len(raw)>8192:raise ValueError('Invalid license size')
    doc=json.loads(raw,object_pairs_hook=unique)
    if not isinstance(doc,dict) or set(doc)!={'payload','signature'}:raise ValueError('Invalid license document')
    p=doc['payload'];encoded=payload(p)
    try:Ed25519PublicKey.from_public_bytes(decode(public_key,32)).verify(decode(doc['signature'],64),encoded)
    except InvalidSignature as ex:raise ValueError('Invalid signature') from ex
    today=now or datetime.datetime.now(datetime.timezone.utc).date()
    if today<datetime.date.fromisoformat(p['issued']):raise ValueError('License not yet valid')
    if p['expires'] is not None and today>datetime.date.fromisoformat(p['expires']):raise ValueError('License expired')
    return dict(p)
def permitted(license,teams):
    if not isinstance(teams,(list,tuple,set,frozenset)) or not teams:return False
    return all(isinstance(t,str) and t in TEAMS and t in license['teams'] for t in teams)
def self_test():
    """Ephemeral test key exists only in this process, never written to disk."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
    key=Ed25519PrivateKey.generate();pub=b64(key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw))
    p={'schema':1,'product':'Einward','license_id':uuid.uuid4().hex,'teams':['developer','data'],'issued':'2026-01-01','expires':'2099-12-31'}
    doc={'payload':p,'signature':b64(key.sign(payload(p)))}
    valid=verify(json.dumps(doc),pub)
    assert permitted(valid,['developer','data']) and not permitted(valid,['research'])
    p['teams'].append('research')
    try:verify(json.dumps(doc),pub)
    except ValueError:return {'signature':'valid','unauthorized_team':'blocked','tampering':'rejected','mode':'prototype only'}
    raise AssertionError('Tampering accepted')
