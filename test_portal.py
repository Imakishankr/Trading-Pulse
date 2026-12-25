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
    import wifi
    attrs='; Path=/; HttpOnly; SameSite=Strict; Max-Age='
    valid='pulse_session='+'a'*43+attrs+'28800'
    assert wifi.session_header('/login',204,valid)==valid+'; Secure'
    assert not wifi.session_header('/login',204,valid+'; Domain=example.org')
    assert not wifi.session_header('/overview',200,valid)
    assert not wifi.session_header('/login',204,'')
    assert wifi.session_header('/logout',204,'pulse_session='+attrs+'0').endswith('0; Secure')
    with s.ThreadingHTTPServer(('127.0.0.1',0),wifi.Portal) as relay:
        relay.allowed=wifi.IPv4Network('127.0.0.0/8')
        relay.host='localhost:8780'
        relay.upstream=http.server_port
        threading.Thread(target=relay.serve_forever,daemon=True).start()
        def remote(path,status,data=None,origin='https://localhost:8780',cookie=''):
            c=HTTPConnection(*relay.server_address)
            c.request('POST' if data else 'GET',path,json.dumps(data) if data else None,
                      {'Host':relay.host,'Origin':origin,'X-Pulse':'1','Cookie':cookie})
            response=c.getresponse()
            response.read()
            assert response.status==status,(path,response.status)
            c.close()
            return response.getheader('Set-Cookie')
        remote('/charts',401)
        remote('/symbols/lookup',401)
        remote('/symbols/NSE',401)
        remote('/symbols/BSE',401)
        remote('/alerts',401,dict(action='create'))
        remote('/login',403,{'x':1},'https://other.invalid')
        remote('/view/data',404)
        remote('/',200)
        owner.provision('remote','temporary-only-test')
        session=remote('/login',204,dict(name='remote',password='temporary-only-test'))
        assert '; Secure' in session
        remote('/users',200,cookie=session.split(';')[0])
        import gzip
        def transfer(path,encoding,token='',query=''):
            c=HTTPConnection(*relay.server_address)
            c.request('GET',path,headers={'Host':relay.host,'Cookie':session.split(';')[0],
                      'Accept-Encoding':encoding,'X-Pulse-Scan':token,'X-Pulse-Query':query})
            res=c.getresponse()
            body=res.read()
            assert res.status==200 and len(body)==int(res.getheader('Content-Length'))
            c.close()
            return res.getheader('Content-Encoding'),body
        with patch('app.lookup',return_value=[['TCS','Tata Consultancy']]) as lookup:
            assert json.loads(transfer('/symbols/lookup','identity',query='tata con')[1])[0][0]=='TCS'
            lookup.assert_called_once_with('tata con')
        with patch('app.directory',return_value=b'[]'):
            for ex in ('NSE','BSE'):
                assert transfer('/symbols/'+ex,'identity')[1]==b'[]'
        for url in ['/charts','/dashboard.js','/prices.js']:
            enc,body=transfer(url,'br, gzip')
            plain,original=transfer(url,'gzip;q=0')
            assert enc=='gzip' and not plain and gzip.decompress(body)==original
            assert len(body)<len(original)
        assert not transfer('/state','gzip')[0]
        with patch('scanner.snapshot',side_effect=lambda:dict(rows=[dict(symbol='INFY')],version='v1',now=42)):
            assert json.loads(transfer('/scanner','identity')[1])['rows']
            assert 'rows' not in json.loads(transfer('/scanner','identity','v1')[1])
            assert json.loads(transfer('/scanner','identity','old')[1])['rows']
            with patch('research.latest',dict(serial='R42',checks=2,picks=[])):
                payload=json.loads(transfer('/scanner','identity','v1')[1])
                assert payload['research']['checks']==2 and payload['version']=='v1-R42'
                compact=json.loads(transfer('/scanner','identity','v1-R42')[1])
                assert 'research' not in compact and 'rows' not in compact
        relay.shutdown()
        owner.account.unlink()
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
        result=json.loads(call('/replay/ABC.NS'))
        assert result['votes'] and len(result['frames'])==3
        runs=result['runs']
        trade=runs['Breakout + trend']['trades'][0]
        assert trade['entry']=='09:36' and trade['buy']==121
        assert trade['exit']>trade['entry']
    assert evaluate(q)['votes']['breakout']==-1
    cfg=dict(symbol='NSE:ABC',mode='public',quantity=2,entry=120,limit=122,stop=117,target=130,rules=['breakout'])
    call('/strategy',400,dict(action='dailyCap',cap=0))
    call('/strategy',204,dict(action='dailyCap',cap=9))
    assert json.loads(call('/state'))['risk']['remaining']==9
    call('/strategy',400,cfg)
    call('/strategy',204,dict(action='dailyCap',cap=500))
    call('/strategy',400,dict(cfg,budget=100))
    call('/strategy',400,dict(cfg,trail=-1))
    call('/strategy',204,cfg)
    call('/strategy',400,dict(action='dailyCap',cap=100))
    admin_trade=json.loads(call('/state'))['positions'][0]['tag']
    s.state['accounts']['@owner']['positions'][admin_trade]['day']='2026-12-21'
    for p,v in [(121,1),(115,0)]:
        with patch('server.paper_quote',return_value=dict(price=p,analysis=dict(current=True,votes={'breakout':v}))):
            asyncio.run(s.paper_cycle(None,lambda:start+timedelta(minutes=55)))
    row=json.loads(call('/portfolio'))['journal'][0]
    assert row['gross']==-12 and row['reason']=='stop' and row['multiple']==-1.5
    assert json.loads(s.statefile.read_text())['accounts']['@owner']['journal'][0]==row
    admin=cookie
    rule=dict(action='create',symbol='TCS.NS',field='rsi',op='lte',threshold=35)
    call('/alerts',204,rule)
    call('/alerts',400,rule)
    info=json.loads(call('/state'))
    alert_id=info['marketAlerts'][0]['id']
    assert info['sessions']['tester']==1 and info['activity'][0]['event']=='Created alert'
    assert creds['password'] not in str(info['activity'])
    member=dict(name='member',password=secrets.token_urlsafe(20))
    payload=dict(**member,rights=['scanner'],enabled=True,action='create')
    assert member['password'].encode() not in call('/users',200,payload)
    call('/users',400,dict(payload,name='tester'))
    call('/users',400,dict(payload,name='bad',rights=['admin']))
    call('/login',204,member)
    guest=cookie
    public=json.loads(call('/state'))
    assert not public['marketAlerts'] and 'activity' not in public and 'sessions' not in public
    call('/alerts',400,dict(action='remove',id=alert_id))
    call('/alerts',204,rule)
    call('/users',403)
    call('/users',403,payload)
    call('/overview',403)
    call('/strategy',403,cfg)
    call('/watchlist',403,add)
    assert json.loads(call('/portfolio'))==dict(lists={},journal=[])
    assert not {'config','alerts','risk','lossBook'} & json.loads(call('/state')).keys()
    cookie=admin
    call('/users',200,dict(payload,action='update',rights=['paper']))
    cookie=guest
    call('/state',401)
    call('/login',204,member)
    call('/scanner',403)
    call('/strategy',403,dict(action='dailyCap',cap=999))
    assert 'risk' in json.loads(call('/state'))
    call('/strategy',403,dict(cfg,mode='live'))
    call('/strategy',204,dict(cfg,uid='@owner'))
    member_id=json.loads(call('/state'))['positions'][0]['tag']
    member_session=cookie
    cookie=admin
    assert not json.loads(call('/state'))['positions']
    call('/strategy',400,dict(action='halt',id=member_id))
    call('/strategy',204,dict(cfg,symbol='NSE:PRIVATE'))
    owner_id=json.loads(call('/state'))['positions'][0]['tag']
    cookie=member_session
    assert b'PRIVATE' not in call('/state') and b'accounts' not in call('/state')
    call('/strategy',400,dict(action='halt',id=owner_id))
    s.state['live']=True
    call('/strategy',403,dict(action='halt'))
    s.state['live']=False
    call('/strategy',204,dict(action='halt',id=member_id))
    assert not json.loads(call('/state'))['positions']
    cookie=admin
    call('/users',200,dict(payload,action='update',rights=['paper','journal']))
    call('/login',204,member)
    assert json.loads(call('/portfolio'))['journal']==[]
    call('/strategy',204,cfg)
    ticket=json.loads(call('/state'))['positions'][0]['tag']
    s.state['accounts']['member']['positions'][ticket]['day']='2026-12-21'
    with patch('server.paper_quote',return_value=dict(price=121,analysis=dict(current=True,votes={'breakout':1}))):
        asyncio.run(s.tick(None,start+timedelta(minutes=55),('member',ticket)))
    assert json.loads(call('/state'))['positions'][0]['phase']=='Open'
    call('/strategy',204,cfg)
    cookie=admin
    call('/users',200,dict(payload,action='update',enabled=False))
    remaining=s.account_for('member')['positions']
    assert list(remaining)==[ticket] and not remaining[ticket]['enabled']
    with patch('server.paper_quote',return_value=dict(price=122)):
        asyncio.run(s.tick(None,start+timedelta(minutes=56),('member',ticket)))
    assert s.account_for('member')['journal'][0]['reason']=='manual'
    assert not s.account_for('member')['positions']
    call('/login',401,member)
    owner.attempts.clear()
    token=cookie
    call('/logout',204,{})
    cookie=token
    call('/state',401)
    for _ in range(5): call('/login',401,dict(name='tester',password='bad'))
    call('/login',429,creds)
    http.shutdown()
from portfolio import momentum
sample=[[(start+timedelta(minutes=i)).strftime('%H:%M'),0,0,0,100+i,0] for i in range(76)]
frames=momentum(sample,'10:30')
assert [f['change'] for f in frames]==[round(400/170,4),round(2000/154,4),round(6000/114,4)]
assert momentum(sample,'10:29')[2]['change'] is None
assert momentum(sample[1:],'10:30')[2]['change'] is None
assert momentum(sample[:-1],'10:30')==frames
print('PASS private endpoints, login, logout, throttling, lists, breakout replay, stop gap and ledger')
