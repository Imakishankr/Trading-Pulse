"""Read-only public chart relay. No account, strategy, state or order endpoints."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from http.client import HTTPConnection
from ipaddress import IPv4Address,IPv4Network
import re,json
from pathlib import Path
config=Path(__file__).with_name('mobile.local.json')
settings=json.loads(config.read_text(encoding='utf-8-sig')) if config.exists() else {}

HOST=str(IPv4Address(settings.get('host','127.0.0.1')))
PORT=8780
def compatibility(path):
    """Serve public market data on Windows when an older VM lacks /view."""
    root=Path(__file__).resolve().parent
    if path=='/view/data':
        import dashboard
        snap=dashboard.overview()
        fields=('indices','sectors','total','advancing','declining','unchanged','gainers','losers',
                'symbols','failures','loaded','loading','finished','now','schedule')
        return json.dumps({k:snap[k] for k in fields},allow_nan=False).encode(),'application/json'
    if path=='/view':
        template=(root/'viewer.html').read_text(encoding='utf8')
        before,content=template.split('<!--overview-->')
        summary,after=content.split('<!--end-overview-->')
        market=(root/'overview.html').read_text(encoding='utf8')
        return (before+market.replace('<!--summary-->',summary)+after).encode(),'text/html; charset=utf-8'
    file,kind={'/view/app.js':('dashboard.js','text/javascript'),'/view/app.css':('dashboard.css','text/css')}[path]
    return (root/file).read_bytes(),kind+'; charset=utf-8'

class Charts(BaseHTTPRequestHandler):
    def do_GET(self):
        if IPv4Address(self.client_address[0]) not in self.server.allowed or self.headers.get('Host')!=f'{HOST}:{PORT}':
            return self.send_error(403)
        path='/view' if self.path=='/' else self.path
        if path not in ('/view','/view/data','/view/app.js','/view/app.css','/charts','/snapshot.js','/prices.js') and not re.fullmatch(r'/(market|quote)/[A-Z0-9&-]{1,24}[.](NS|BO)',path):
            return self.send_error(404)
        c=HTTPConnection('127.0.0.1',8771,timeout=17)
        try:
            c.request('GET',path)
            result=c.getresponse()
            if result.status==404 and path.startswith('/view'):
                body,kind=compatibility(path)
            elif result.status==200:
                body=result.read(3000001)
                kind=result.getheader('Content-Type')
                if path=='/charts' and b'backHome' not in body:
                    body=Path(__file__).with_name('index.html').read_bytes()
            else:return self.send_error(502)
            if len(body)>3000000:return self.send_error(502)
            self.send_response(200)
            self.send_header('Content-Type',kind)
            self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Frame-Options','DENY')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.end_headers()
            self.wfile.write(body)
        except OSError:self.send_error(503,'Check the Pulse SSH tunnel on Windows')
        finally:c.close()

if __name__=='__main__':
    with ThreadingHTTPServer((HOST,PORT),Charts) as srv:
        srv.allowed=IPv4Network(settings.get('subnet','127.0.0.1/32'))
        print(f'Public charts only at http://{HOST}:{PORT} for {srv.allowed}')
        srv.serve_forever()
