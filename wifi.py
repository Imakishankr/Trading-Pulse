"""Authenticated HTTPS portal over a loopback SSH tunnel."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.client import HTTPConnection, HTTPException
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path
import ssl, re, json, os

ROOT=Path(__file__).resolve().parent
GET=set('/ /users /state /overview /portfolio /scanner /scanner.js /dashboard.js /dashboard.css /portal.js /charts /symbols/NSE /symbols/BSE /symbols/lookup /snapshot.js /prices.js'.split())
POST=set('/alerts /login /logout /strategy /watchlist /users'.split())


def session_header(path, status, value):
    # Only accept Pulse's exact login and logout contract.
    if status!=204 or path not in ('/login','/logout'):
        return None
    attrs='; Path=/; HttpOnly; SameSite=Strict; Max-Age='
    if path=='/logout':
        return 'pulse_session='+attrs+'0; Secure' if value=='pulse_session='+attrs+'0' else None
    token=value.partition(';')[0].removeprefix('pulse_session=')
    if re.fullmatch(r'[a-zA-Z0-9_-]{43}',token) and value=='pulse_session='+token+attrs+'28800':
        return 'pulse_session='+token+attrs+'28800; Secure'
    return None


class Portal(BaseHTTPRequestHandler):
    def do_GET(self):
        srv=self.server
        if self.command=='GET' and self.path=='/view':self.path='/'
        if IPv4Address(self.client_address[0]) not in srv.allowed or self.headers.get('Host')!=srv.host:
            return self.send_error(403)
        headers={'Host':'127.0.0.1:8771','X-Wifi':'1','Cookie':self.headers.get('Cookie','')}
        headers['Accept-Encoding']=self.headers.get('Accept-Encoding','identity')
        if self.path=='/symbols/lookup':
            headers['X-Pulse-Query']=self.headers.get('X-Pulse-Query','')
        if self.path=='/scanner' and self.headers.get('X-Pulse-Scan'):
            headers['X-Pulse-Scan']=self.headers['X-Pulse-Scan'][:1024]
        body=None
        if self.command=='POST':
            if (self.path not in POST or self.headers.get('Origin')!='https://'+srv.host
                or self.headers.get('X-Pulse')!='1' or self.headers.get('Transfer-Encoding')):
                return self.send_error(403)
            try:n=int(self.headers.get('Content-Length','0'))
            except ValueError:return self.send_error(400)
            if not 0<n<4096:return self.send_error(400)
            body=self.rfile.read(n)
            headers.update({'Origin':'http://127.0.0.1:8771','X-Pulse':'1'})
        elif self.path not in GET and not re.fullmatch(r'/(market|quote|replay)/[A-Z0-9&-]{1,24}[.](NS|BO)',self.path):
            return self.send_error(404)
        c=HTTPConnection('127.0.0.1',srv.upstream,timeout=17)
        try:
            c.request(self.command,self.path,body,headers)
            res=c.getresponse()
            data=res.read(12000001)
            if len(data)>12000000:return self.send_error(502)
            cookie=session_header(self.path,res.status,res.getheader('Set-Cookie') or '')
            if self.path in ('/login','/logout') and res.status==204 and not cookie:
                return self.send_error(502)
            self.send_response(res.status)
            self.send_header('Vary','Accept-Encoding')
            if res.getheader('Content-Encoding')=='gzip':
                self.send_header('Content-Encoding','gzip')
            mime='application/json'
            if res.status==200:
                if self.path in ('/','/charts'):mime='text/html'
                elif self.path.endswith('.css'):mime='text/css'
                elif self.path.endswith('.js'):mime='text/javascript'
            self.send_header('Content-Type',mime+'; charset=utf-8')
            if cookie:self.send_header('Set-Cookie',cookie)
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Frame-Options','DENY')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except (OSError,HTTPException):self.send_error(503)
        finally:c.close()

    do_POST=do_GET


class SecureServer(ThreadingHTTPServer):
    def process_request_thread(self,request,address):
        request.settimeout(18)
        try:
            with self.context.wrap_socket(request,server_side=True) as secure:
                super().process_request_thread(secure,address)
        except OSError:request.close()


if __name__=='__main__':
    settings=json.loads((ROOT/'mobile.local.json').read_text(encoding='utf-8-sig'))
    host=str(IPv4Address(settings['host']))
    folder=Path(os.environ.get('LOCALAPPDATA',Path.home()))/'PulseTLS'
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(folder/'portal.crt',folder/'portal.key')
    with SecureServer((host,8780),Portal) as srv:
        srv.allowed=IPv4Network(settings['subnet'])
        srv.host=host+':8780'
        srv.upstream=8771
        srv.context=ctx
        print('Pulse portal https://'+srv.host)
        srv.serve_forever()
