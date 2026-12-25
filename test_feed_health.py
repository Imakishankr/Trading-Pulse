"""Offline replay of cash-session coverage, provider failures and stream restarts."""
from datetime import datetime,timedelta
from unittest.mock import patch,MagicMock
import sqlite3
import os
import feed_health as f
from dashboard import schedule

db=sqlite3.connect(':memory:')
f.setup(db)
day=datetime(2026,12,24,9,15,tzinfo=f.IST)
t=int(day.timestamp())
holiday=day+timedelta(days=1)
assert not schedule(holiday)['inside']
assert schedule(holiday)['until']==int((day+timedelta(days=4)).timestamp())
assert not f.in_session(datetime(2027,1,26,12,tzinfo=f.IST))
assert f.in_session(day) and not f.in_session(day.replace(hour=15,minute=30))
key='NSE:TCS'
data=dict(meta=dict(symbol='TCS.NS',currency='INR',exchangeName='NSI',regularMarketPrice=101,regularMarketTime=t+180),
          timestamp=[t,t+120,t+180],indicators={'quote':[dict(open=[100]*3,high=[105]*3,low=[97]*3,close=[101]*3,volume=[80]*3)],
          'adjclose':[dict(adjclose=[98]*3)]},events={'dividends':{'a':dict(date=t,amount=2)}})
for _ in range(2):
    f.archive(db,key,data,t+181)
    f.archive(db,key,data,t+86400,True)
assert db.execute('SELECT raw_close,adjusted_close FROM daily').fetchall()==[(101,98)]
assert db.execute('SELECT count(*) FROM actions').fetchone()[0]==1
assert db.execute('SELECT count(*) FROM bars').fetchone()[0]==2
assert f.report(db,key,t+180)['missing']==1
try:f.sample(db,'BSE:TCS',data,t+180)
except ValueError:pass
else:raise AssertionError('exchange mismatch')
assert f.sample(db,key,data,t+170)=='invalid'
assert f.sample(db,key,data,t+180)=='fresh'
assert f.sample(db,key,data,t+210)=='fresh'
assert f.sample(db,key,data,t+211)=='stale'
data['meta']['regularMarketTime']=t+120
assert f.sample(db,key,data,t+212)=='reordered'
for offset in (240,270):f.sample(db,key,None,t+offset)
r=f.report(db,key,t+300)
assert (r['median'],r['p95'],r['stale'],r['failures'],r['errors'])==(30,31,1,1,4)
assert not r['full']
for i in range(750):
    f.sample(db,'BSE:TCS',None,t+i*30)
r=f.report(db,'BSE:TCS',t+375*60)
assert r['fresh']==0 and r['full'] and r['slots']==750 and r['median'] is None and r['failures']==1
assert not f.report(db,key,t+86400)['full']
assert f.report(db,key,t+4*86400-1)['day']=='2026-12-24'
assert f.report(db,key,t+300)['fresh']==2
tokens={key:42,'BSE:TCS':43}
def tick(offset,value,token=42):
    return dict(instrument_token=token,last_trade_time=day+timedelta(seconds=offset),last_price=value)
for offset,value,expected in [(1,100,True),(1,100,False),(4,105,True),(3,102,False),(55,99,True),(61,101,True)]:
    assert f.stream_tick(db,key,tick(offset,value),tokens,t+offset)==expected
assert not f.stream_tick(db,key,tick(65,100,43),tokens,t+65)
assert not f.stream_tick(db,key,tick(70,99),tokens,t+101)
assert not f.stream_tick(db,key,tick(105,99),tokens,t+101)
assert db.execute('SELECT first,high,low,last FROM stream_bars ORDER BY minute').fetchall()==[(100,105,99,99),(101,101,101,101)]
with patch.dict(os.environ,{},clear=True):
    assert f.start_stream() is None
with patch.dict(os.environ,dict(PULSE_KITE_MONITOR='1',KITE_KEY='mock',KITE_TOKEN='mock',KITE_USER='test')),patch('kiteconnect.KiteConnect') as kc,patch('kiteconnect.KiteTicker') as kt:
    kc.return_value.profile.return_value={'user_id':'test'}
    kc.return_value.instruments.side_effect=lambda e:[dict(exchange=e,segment=e,tradingsymbol='TCS',instrument_type='EQ',instrument_token=tokens[e+':TCS'])]
    client=f.start_stream()
    client.on_connect(client,None)
    client.on_ticks(client,[tick(65,104)])
    client.on_close(client,1006,'simulated')
    client.on_connect(client,None)
    client.on_ticks(client,[tick(65,104),tick(70,106)])
    assert client.subscribe.call_count==2 and f.stream['disconnects']==1
    with patch('feed_health.time.time',return_value=t+71):
        while not f.events.empty():
            k,q,ids,_=f.events.get()
            f.stream_tick(db,k,q,ids,t+71)
    assert db.execute('SELECT first,high,last FROM stream_bars WHERE minute=?',(t+60,)).fetchall()==[(101,106,106)]
    kc.return_value.place_order.assert_not_called()
db.close()
print('PASS calendar, complete and partial coverage, stale/error counts, OHLC, actions and Kite reconnect replay')
