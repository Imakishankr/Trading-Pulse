from datetime import datetime, timedelta
from unittest.mock import patch
import scanner as s
from pathlib import Path

assert len(set(s.SYMBOLS)) == len(s.SYMBOLS) == 50
start = datetime(2026,12,22,9,15,tzinfo=s.IST)
now = int((start+timedelta(minutes=175)).timestamp())


def quote(sign=1):
    bars=[]
    for i in range(176):
        price=1000+sign*i*i/100
        bars.append([(start+timedelta(minutes=i)).strftime('%H:%M'),price,price+.1,
                     price-.1,price,200 if i==174 else 100])
    bars[-1][4]=10
    return dict(minutes=bars,stamp=now,price=10)


for sign in (1,-1):
    q=quote(sign)
    q.update(previous=1000,volume=12345,high=1304,low=680)
    r=s.analyze(q)
    assert r['close']==q['minutes'][174][4] and r['volume']==12345
    assert r['ceiling']==max(b[2] for b in q['minutes'][154:174])
    assert r['floor']==min(b[3] for b in q['minutes'][154:174])
    assert r['change']==-99 and r['previous']==1000
    assert r['direction']==sign and r['strength']==8 and r['unusual']
    assert r['event']==('Breakout' if sign==1 else 'Breakdown')
    assert [f['closed'] for f in r['frames']]==['12:09','12:05']
    q['minutes'].pop(20)
    assert not s.analyze(q)['ready']
    q['minutes'].pop(-2)
    assert not s.analyze(q)['event']
q=quote()
for b in q['minutes']:b[5]=0
assert s.analyze(q)['ratio'] is None and not s.analyze(q)['ready']


def fake(symbol):
    if symbol=='B.NS':raise TimeoutError()
    return dict(quote(),cached=symbol=='C.NS')


def fast_quote(sign=1):
    bars = []
    for i in range(21):
        p = 100 + sign*i*.1
        bars.append([(start+timedelta(minutes=i)).strftime('%H:%M'),
                     p-sign*.05, p+.06, p-.06, p, 200 if i==20 else 100])
    return dict(minutes=bars, stamp=int(start.timestamp())+21*60, price=p)


for sign in (1,-1):
    fast = fast_quote(sign)
    result = s.analyze(fast)
    m = result['mover']
    assert not result['ready'] and m['side']==('BUY' if sign==1 else 'SELL'), m
    assert sign*(m['entry']-m['stop'])>0 and abs(m['target']-m['entry']-2*sign*m['risk'])<1e-6
    assert s.analyze(dict(fast,price=100))['mover']['side']=='WAIT'
    assert m['risk'] >= m['atr']
    spike=fast_quote(sign)
    for i in (18,19):
        spike['minutes'][i][1:5]=spike['minutes'][17][1:5]
    assert 'Isolated spike' in s.analyze(spike)['mover']['reason']
    late=fast_quote(sign)
    late['stamp']+=149*60
    for i,b in enumerate(late['minutes']):
        b[0]=(start+timedelta(minutes=149+i)).strftime('%H:%M')
    assert 'missing candles' in s.analyze(late)['mover']['reason']
    fast['minutes'].append(['09:36',20,22,18,19,300000])
    assert s.analyze(fast)['mover']==m
    fast['minutes'][20][5]=199
    assert 'Volume' in s.analyze(fast)['mover']['reason']
    fast['minutes'].pop(9)
    assert s.analyze(fast)['mover']['side']=='WAIT'

fast = fast_quote()
fast['stamp']+=55
fresh = s.analyze(fast)
with patch.object(s,'_rows',{'ABC':dict(fresh,symbol='ABC')}), patch.object(s,'_busy',True), \
     patch.object(s.time,'time',return_value=fast['stamp']) as clock:
    first=s.snapshot()
    assert first['rows'][0]['mover']['side']=='BUY'
    clock.return_value+=5
    later=s.snapshot()
    assert later['version']!=first['version'] and later['rows'][0]['recent']
    assert 'entry' not in later['rows'][0]['mover']
    clock.return_value-=5
    s._rows['ABC']['cached']=True
    assert s.snapshot()['rows'][0]['mover']['side']=='WAIT'


with patch.object(s,'SYMBOLS',['A','B','C']),patch.object(s,'public_quote',fake),patch.object(s.time,'time',return_value=now) as clock:
    s.batch()
    snap=s.snapshot()
    assert snap['done']==3 and [r['score'] for r in snap['rows']]==[8,0,0]
    clock.return_value+=31
    stale=s.snapshot()
    assert stale['version']!=snap['version']
    assert all(not r['score'] for r in stale['rows'])
    assert stale['version']==s.snapshot()['version']

guard=Path('upgrade.sh').read_text().split("<<'PY'")[1].split('\nPY')[0]
guard=guard[guard.index('cancelled_paper'):]
for changes,expected in [({},True),({'enabled':True},False),({'armed':True},False),
                         ({'phase':'Open'},False),({'live':True},False),({'fill':100},False),({'accounts':{'user':{'positions':{'id':{}}}}},False)]:
    state=dict(phase='Waiting',enabled=False,armed=False,live=False)
    state.update(changes)
    try:exec(guard,{'s':state})
    except SystemExit:assert not expected
    else:assert expected
print('PASS scanner, completed candles, ranking, stale and failed quotes, upgrade guard')
