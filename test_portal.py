"""End-to-end authenticated HTTP tests with temporary state and no broker/network calls."""
import tempfile,secrets,json,threading,asyncio,time
from pathlib import Path
from datetime import datetime,timedelta
from http.client import HTTPConnection
from unittest.mock import patch
import owner,server as s,portfolio
from indicators import IST,evaluate

with tempfile.TemporaryDirectory() as d, s.ThreadingHTTPServer(('127.0.0.1',0),s.Web) as http:
    s.statefile=Path(d)/'pulse.json'
    owner.account=Path(d)/'owner.json'
    s.state=dict(phase='Idle',events=[],enabled=False)
    threading.Thread(target=http.serve_forever,daemon=True).start()
    cookie=''
    def call(url,status=200,data=None):
        global cookie
        c=HTTPConnection(*http.server_address)
        h={'Host':'127.0.0.1:8771','Origin':'http://127.0.0.1:8771','Cookie':cookie,'X-Pulse':'1'}
        c.request('GET' if data is None else 'POST',url,None if data is None else json.dumps(data),h)
        r=c.getresponse()
        b=r.read()
        if r.getheader('Set-Cookie'):
            cookie=r.getheader('Set-Cookie').split(';')[0]
        assert r.status==status,(url,r.status,status)
        c.close()
        return b
    assert b'Sign in' in call('/')
    viewer=call('/view')
    assert b'benchmarks' in viewer and b'Paper account' not in viewer and b'ticketBox' not in viewer
    with patch('dashboard.last_start',int(time.time())):
        public=json.loads(call('/view/data'))
        assert 'indices' in public and not {'paper','journal','lists','version','uptime','armed','events'} & public.keys()
    assert b'benchmarks' in call('/view/app.js') and b'#rail' in call('/view/app.css')
    for url in ('/scanner','/scanner.js','/overview','/dashboard.js','/dashboard.css','/portfolio','/state','/portal.js','/replay/ABC.NS'):call(url,401)
    for url in ('/watchlist','/strategy'):call(url,401,{})
    call('/login',503,{})
    creds=dict(name='tester',password=secrets.token_urlsafe(22))
    owner.provision(**creds)
    assert creds['password'] not in owner.account.read_text()
    call('/login',401,dict(name='tester',password='bad'))
    call('/login',204,creds)
    assert b'Watchlists' in call('/')
    assert b'benchmarks' in call('/dashboard.js') and b'#rail' in call('/dashboard.css')
    with patch('dashboard.last_start',int(time.time())):
        assert len(json.loads(call('/overview'))['indices'])==3
    assert json.loads(call('/state'))['paper']['gross']==0
    call('/watchlist',204,dict(action='create',name='Growth'))
    add=dict(action='add',name='Growth',symbol='NSE:ABC')
    call('/watchlist',204,add)
    call('/watchlist',400,add)
    assert json.loads(call('/portfolio'))['lists']['Growth']==['NSE:ABC']
    start=datetime(2026,12,21,9,15,tzinfo=IST)
    bars=[]
    for i in range(50):
        p=100+i if i<30 else 155-i
        bars.append([(start+timedelta(minutes=i)).strftime('%H:%M'),p,p+.1,p-.1,p,100])
    q=dict(day='2026-12-21',stamp=(start+timedelta(minutes=50)).timestamp(),minutes=bars)
    with patch('server.public_quote',return_value=q):
        runs=json.loads(call('/replay/ABC.NS'))['runs']
        trade=runs['Breakout + trend']['trades'][0]
        assert trade['entry']=='09:36' and trade['buy']==121
        assert trade['exit']>trade['entry']
    assert evaluate(q)['votes']['breakout']==-1
    cfg=dict(symbol='NSE:ABC',mode='public',quantity=2,entry=120,limit=122,stop=117,target=130,rules=['breakout'])
    call('/strategy',204,cfg)
    s.state['day']='2026-12-21'
    for p,v in [(121,1),(115,0)]:
        with patch('server.paper_quote',return_value=dict(price=p,analysis=dict(current=True,votes={'breakout':v}))):
            asyncio.run(s.tick(None,start+timedelta(minutes=55)))
    row=json.loads(call('/portfolio'))['journal'][0]
    assert row['gross']==-12 and row['reason']=='stop' and row['multiple']==-1.5
    assert json.loads(s.statefile.read_text())['journal'][0]==row
    token=cookie
    call('/logout',204,{})
    cookie=token
    call('/state',401)
    for _ in range(5): call('/login',401,dict(name='tester',password='bad'))
    call('/login',429,creds)
    http.shutdown()
print('PASS private endpoints, login, logout, throttling, lists, breakout replay, stop gap and ledger')
