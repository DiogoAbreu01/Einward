"""Loopback-only checkout service for controlled integration tests.
Not a public or production web server. No TLS, accounts or live payment mode.
Pass an explicitly configured test adapter; no secrets are loaded implicitly."""
import json,re,hmac,secrets
from http.server import HTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlsplit
import stripe
class LocalServer(HTTPServer):
    def __init__(self,adapter,admin_token,port=0):
        if not isinstance(admin_token,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',admin_token):raise ValueError('Use a random 32-byte admin token')
        self.adapter=adapter;self.admin_token=admin_token
        super().__init__(('127.0.0.1',port),Handler)
    def get_request(self):
        sock,addr=super().get_request();sock.settimeout(10);return sock,addr
class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.0'
    def log_message(self,*args):pass # never log tokens, event bodies or URLs
    def reply(self,status,data):
        out=json.dumps(data,ensure_ascii=True,separators=(',',':')).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(out)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Connection','close')
        self.end_headers();self.wfile.write(out);self.close_connection=True
    def token(self):
        h=self.headers.get_all('Authorization') or []
        if len(h)!=1:raise PermissionError('Denied')
        m=re.fullmatch(r'Bearer ([A-Za-z0-9_-]{43})',h[0])
        if not m:raise PermissionError('Denied')
        return m[1]
    def body(self):
        if self.headers.get('Transfer-Encoding') is not None:raise ValueError('Unsupported encoding')
        headers=self.headers.get_all('Content-Length') or []
        if len(headers)!=1 or not re.fullmatch(r'[0-9]{1,6}',headers[0]):raise ValueError('Invalid length')
        n=int(headers[0])
        if not 1<=n<=262144:raise ValueError('Invalid length')
        if self.headers.get_content_type()!='application/json':raise ValueError('JSON required')
        b=self.rfile.read(n)
        if len(b)!=n:raise ValueError('Incomplete body')
        return b
    def do_GET(self):self.reply(405,{'error':'POST required'})
    def do_POST(self):
        try:
            expected='127.0.0.1:'+str(self.server.server_port)
            if self.headers.get_all('Host')!=[expected] or self.headers.get('Origin') is not None:raise PermissionError('Loopback clients only')
            if self.path not in ('/test/orders','/test/webhook','/test/claim'):self.reply(404,{'error':'Not found'});return
            if self.path=='/test/orders':
                if not hmac.compare_digest(self.token(),self.server.admin_token):raise PermissionError('Denied')
                data=json.loads(self.body())
                if not isinstance(data,dict) or set(data)!={'sku'}:raise ValueError('Invalid order')
                ident,token=self.server.adapter.new_claim_order(data['sku'])
                url=self.server.adapter.create_session(ident)
                self.reply(201,{'order_id':ident,'claim_token':token,'checkout_url':url,'mode':'test'})
            elif self.path=='/test/webhook':
                sig=self.headers.get_all('Stripe-Signature') or []
                if len(sig)!=1:raise PermissionError('Denied')
                state=self.server.adapter.handle(self.body(),sig[0])
                self.reply(200,{'state':state})
            else:
                token=self.token();data=json.loads(self.body())
                if not isinstance(data,dict) or set(data)!={'order_id'}:raise ValueError('Invalid claim')
                doc=self.server.adapter.claim(data['order_id'],token)
                self.reply(200 if doc else 202,{'state':'fulfilled','license':json.loads(doc)} if doc else {'state':'pending'})
        except (PermissionError,stripe.SignatureVerificationError):self.reply(403,{'error':'Denied'})
        except (ValueError,KeyError,TypeError,UnicodeError):self.reply(400,{'error':'Invalid request'})
        except Exception:self.reply(503,{'error':'Test service unavailable'})
