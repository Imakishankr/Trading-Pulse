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
            if result.status!=200:return self.send_error(502)
            body=result.read(3000001)
            if len(body)>3000000:return self.send_error(502)
            self.send_response(200)
            self.send_header('Content-Type',result.getheader('Content-Type'))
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
