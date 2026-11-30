import unittest,tempfile,pathlib,json,hashlib,os,threading,urllib.request,urllib.error
from http.server import HTTPServer,BaseHTTPRequestHandler
from unittest.mock import patch
import einward as e,private_storage as v,local_http as net,activation as a
from team_memory import Memory
class Hardening(unittest.TestCase):
    def test_invalid_paths(self):
        with tempfile.TemporaryDirectory() as t:
            r=pathlib.Path(t)
            for x in ('../other','a:b','CON.txt','foo.','foo ','a\\b','/x','..'):
                with self.assertRaises(ValueError):v.leaf(r,x)
            for x in ('../out','a'*31,'A'*32,None):
                with self.assertRaises(ValueError):v.job_file(r,x,'.json')
    def test_recovery_escape_and_mismatch(self):
        with tempfile.TemporaryDirectory() as t:
            r=pathlib.Path(t);d=r/'missions';d.mkdir()
            for name,ident in [('a'*32,'../outside'),('b'*32,'c'*32)]:
                (d/(name+'.json')).write_text(json.dumps({'id':ident,'status':'running','goal':'test','team':'developer'}))
            with patch.object(e,'DATA',d):e.recover_interrupted()
            self.assertFalse((r/'outside.json').exists());self.assertFalse((d/('c'*32+'.json')).exists())
            self.assertEqual(len(list(d.iterdir())),2)
    def test_valid_recovery(self):
        with tempfile.TemporaryDirectory() as t,patch.object(e,'DATA',pathlib.Path(t)):
            j=e.make_job('data','test','local','eco');j['status']='running';e.save(j);e.recover_interrupted()
            self.assertEqual(v.load_job(v.job_file(e.DATA,j['id'],'.json'))['status'],'interrupted')
    def test_large_read(self):
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t)/'a.txt';p.write_bytes(b'x'*65537)
            with self.assertRaises(ValueError):v.read(p,65536)
    def test_commercial_fails_closed(self):
        with patch.object(a,'BUILD_CHANNEL','commercial'):
            with self.assertRaises(RuntimeError):a.Activation('.')
    def test_endpoint_allowlist(self):
        with self.assertRaises(ValueError):net.open_local('../other')
    def test_no_redirect_or_proxy(self):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_GET(self):
                self.send_response(302);self.send_header('Location','http://127.0.0.1:1/blocked');self.end_headers()
        srv=HTTPServer(('127.0.0.1',0),Handler);th=threading.Thread(target=srv.serve_forever,daemon=True);th.start()
        request=urllib.request.Request
        def fake(url,*args,**kwargs):return request(url.replace('127.0.0.1:11434','127.0.0.1:'+str(srv.server_port)),*args,**kwargs)
        try:
            with patch.object(net.urllib.request,'Request',fake),patch.dict(os.environ,{'http_proxy':'http://127.0.0.1:1','HTTP_PROXY':'http://127.0.0.1:1','no_proxy':'','NO_PROXY':''}):
                with self.assertRaises(urllib.error.HTTPError) as ex:net.json_local('tags')
                self.assertEqual(ex.exception.code,302);ex.exception.close()
        finally:srv.shutdown();srv.server_close();th.join(2)
    @unittest.skipUnless(os.name=='nt','Windows DPAPI only')
    def test_real_dpapi_roundtrip_and_tamper(self):
        with tempfile.TemporaryDirectory() as t,patch.object(v,'ENABLED',True):
            p=pathlib.Path(t)/'file.txt';marker=b'SYNTHETIC_PRIVATE_CONTENT_a9c281'
            v.write(p,marker);cipher=p.read_bytes()
            self.assertTrue(cipher.startswith(v.MAGIC));self.assertNotIn(marker,cipher);self.assertEqual(v.read(p),marker)
            tampered=bytearray(cipher);tampered[-1]^=1;p.write_bytes(tampered)
            with self.assertRaises(OSError):v.read(p)
    @unittest.skipUnless(os.name=='nt','Windows DPAPI only')
    def test_protected_full_mission(self):
        with tempfile.TemporaryDirectory() as t,patch.object(v,'ENABLED',True):
            r=pathlib.Path(t);dirs=[r/k for k in ('missions','workspace','deliveries')]
            for d in dirs:d.mkdir()
            marker='SYNTHETIC_PRIVATE_MISSION_a9c281'
            with patch.object(e,'ROOT',r),patch.object(e,'DATA',dirs[0]),patch.object(e,'WORK',dirs[1]),patch.object(e,'ART',dirs[2]):
                v.text(dirs[1]/'a.txt',marker)
                m=Memory(r/'team-memory.sqlite3');note=m.add('data','Private title',marker)
                j=e.make_job('data',marker,'local','eco',['a.txt'],memory_ids=[note])
                def gen(*args):return {'text':marker,'sha256':hashlib.sha256(marker.encode()).hexdigest(),'tokens':1,'seconds':0.01}
                e.execute(j,gen);self.assertEqual(j['status'],'completed')
                self.assertEqual(v.load_job(v.job_file(e.DATA,j['id'],'.json'))['goal'],marker)
                self.assertEqual(m.list('data')[0]['body'],marker)
                for item in j['artifacts']:
                    p=e.ART/j['id']/item['name'];self.assertEqual(hashlib.sha256(v.read(p)).hexdigest(),item['sha256'])
                for p in r.rglob('*'):
                    if p.is_file():self.assertNotIn(marker.encode(),p.read_bytes(),p.name)
    @unittest.skipUnless(os.name=='nt','Windows DPAPI only')
    def test_migrate_legacy(self):
        with tempfile.TemporaryDirectory() as t:
            r=pathlib.Path(t);p=r/'old.txt';p.write_bytes(b'old marker')
            m=Memory(r/'memo.db');i=m.add('data','legacy','legacy synthetic marker')
            with patch.object(v,'ENABLED',True):
                self.assertTrue(v.migrate_file(p));self.assertFalse(v.migrate_file(p));self.assertEqual(v.read(p),b'old marker')
                self.assertEqual(m.migrate(),1);self.assertEqual(m.migrate(),0)
                self.assertEqual(m.selected('data',[i])[0]['body'],'legacy synthetic marker')
                self.assertNotIn(b'legacy synthetic marker',(r/'memo.db').read_bytes())
if __name__=='__main__':unittest.main()
