import gzip
import json, re, time, threading, webbrowser, sys, math
from pathlib import Path
from urllib.request import Request,urlopen
from datetime import datetime,timezone,timedelta
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
root=Path(__file__).resolve().parent
ist=timezone(timedelta(hours=5,minutes=30))
symbols=['RELIANCE.NS', 'TCS.NS', 'HDFCBANK.NS', 'INFY.NS', 'ICICIBANK.NS', 'SBIN.NS', 'ITC.NS', 'BHARTIARTL.NS', 'LT.NS', 'AXISBANK.NS', 'TCS.BO', 'BHARTIARTL.BO', 'AXISBANK.BO', 'WIPRO.BO', 'MARUTI.BO', 'POWERGRID.BO', 'NTPC.BO', 'HCLTECH.BO', 'COALINDIA.BO', 'ULTRACEMCO.BO', 'TECHM.BO', 'ADANIPORTS.BO']
lock=threading.Lock()
cache={}
history_locks=[threading.Lock() for _ in range(64)]
def fetch(s):
    # Concurrent chart tabs share a single download on cache misses.
    with history_locks[hash(s)%len(history_locks)]:
        return history(s)

def history(s):
    with lock:
        if s in cache and time.time()-cache[s][0]<270:return cache[s][1]
    req=Request('https://query1.finance.yahoo.com/v8/finance/chart/'+s+'?range=2y&interval=1d',headers={'User-Agent':'Mozilla/5.0'})
    with urlopen(req,timeout=12) as f:r=json.load(f)['chart']['result'][0]
    m=r['meta']
    if m['currency']!='INR' or m['symbol']!=s:raise ValueError(s)
    q=r['indicators']['quote'][0]
    rows={}
    for i,t in enumerate(r['timestamp']):
        vals=[q[k][i] for k in ['open','high','low','close']]
        if all(x and math.isfinite(x) and x>0 for x in vals):
            rows[datetime.fromtimestamp(t,ist).date().isoformat()]=[round(x,2) for x in vals]+[q['volume'][i] or 0]
    if len(rows)<60:raise ValueError(s)
    data=dict(name=m.get('longName') or s,bars=[[d,*rows[d]] for d in sorted(rows)[-250:]],at=int(time.time()))
    with lock:
        if len(cache)>=512 and s not in cache:cache.pop(next(iter(cache)))
        cache[s]=(time.time(),data)
    return data
from market import public_quote
class Handler(BaseHTTPRequestHandler):
    def market_body(self,body):
        """Compress public market data and assets only. Keep private responses separate."""
        self.send_header('Vary','Accept-Encoding')
        if len(body)<1024:return body
        for coding in self.headers.get('Accept-Encoding','').lower().split(','):
            token,*params=coding.strip().split(';')
            if token.strip()!='gzip':continue
            if params:
                try:
                    if not 0<float(params[0].strip().removeprefix('q='))<=1:return body
                except ValueError:return body
            compressed=gzip.compress(body,compresslevel=2)
            if len(compressed)<len(body):
                self.send_header('Content-Encoding','gzip')
                return compressed
        return body

    def do_GET(self):
        if self.path in ['/','/snapshot.js','/prices.js']:
            body=(root/('index.html' if self.path=='/' else self.path[1:])).read_bytes()
            if self.path=='/prices.js':
                body+=b'\n'+(root/'panel.js').read_bytes()
            mime='text/html' if self.path=='/' else 'text/javascript'
        elif re.fullmatch(r'/market/[A-Z0-9&-]{1,24}[.](NS|BO)',self.path):
            try:body=json.dumps(dict(public_quote(self.path[8:]),serverTime=int(time.time())),allow_nan=False).encode()
            except Exception:return self.send_error(503)
            mime='application/json'
        elif re.fullmatch(r'/quote/[A-Z0-9&-]{1,24}\.(NS|BO)',self.path):
            try:body=json.dumps(fetch(self.path[7:])).encode()
            except Exception:return self.send_error(503)
            mime='application/json'
        else:return self.send_error(404)
        self.send_response(200)
        body=self.market_body(body)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(body)
if __name__=='__main__':
    if '--snapshot' in sys.argv:
        def get(s):
            try:
                x=fetch(s);print(s,x['bars'][-1][:5]);return s,x
            except Exception as e:print(s,e);return s,None
        with ThreadPoolExecutor(4) as pool:
            data={s:x for s,x in pool.map(get,symbols) if x}
        if not any(s.endswith('.BO') for s in data) or 'RELIANCE.NS' not in data:
            raise SystemExit('Incomplete starter data. Retry --snapshot when both exchanges are reachable.')
        (root/'snapshot.js').write_text('window.seed='+json.dumps(data)+';',encoding='utf8')
    else:
        if not (root/'snapshot.js').exists():raise SystemExit('Run python app.py --snapshot first')
        server=ThreadingHTTPServer(('127.0.0.1',8765),Handler)
        print('Keep this window open for automatic updates. http://127.0.0.1:8765')
        webbrowser.open('http://127.0.0.1:8765')
        server.serve_forever()
