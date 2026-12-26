"""Offline dashboard regressions. No market connection or account required."""
from datetime import datetime,timedelta
from unittest.mock import patch
from dashboard import schedule, summarize, paper_summary, index_data, IST
import dashboard as d

fri=datetime(2026,12,18,15,30,tzinfo=IST)
assert schedule(fri)['until']==int(datetime(2026,12,21,9,15,tzinfo=IST).timestamp())
assert not schedule(fri+timedelta(days=1))['inside']
assert schedule(fri-timedelta(seconds=1))['inside']
assert schedule(fri.replace(hour=9,minute=15))['inside']
assert not schedule(fri.replace(hour=9,minute=14))['inside']
def notice(month,day):
    return ' '.join(schedule(datetime(2027,month,day,10,tzinfo=IST))['notices'])
assert 'Republic Day' in ' '.join(schedule(fri.replace(day=26))['notices'])
assert 'Tuesday, 2027-01-26 · Republic Day' in notice(1,26)
assert 'Wednesday, 2027-03-10' in notice(1,27)
assert 'Market closed' in notice(1,26) and 'Holiday today' in notice(1,26)
assert '27 Jan, 09:15 IST' in notice(1,26)
assert 'Regular session scheduled' in notice(1,27)
assert 'Upcoming · RBI' in notice(1,27) and 'Scheduled now · RBI' in notice(2,5)
assert 'RBI' not in notice(2,6) and 'Muhurat' in notice(10,29)
now=int(fri.timestamp())
def sample(value,age=0):return dict(price=value,previous=100,stamp=now-age)
data=dict(zip(d.SYMBOLS[-6:],[sample(99),sample(101),sample(100),sample(107,181),sample(102,180),dict(sample(50),failed=True)]))
result=summarize(data,now)
assert [r['price'] for r in result['gainers']]==[102,101]
assert [r['price'] for r in result['losers']]==[99]
assert result['unchanged']==result['failures']==1
assert not summarize({},now)['gainers']
raw=dict(meta=dict(symbol='^NSEI',exchangeName='NSI',currency='INR',regularMarketTime=now,previousClose=100,regularMarketPrice=101),
         timestamp=[now-86400,now-120,now-60,now],indicators={'quote':[dict(close=[1,None,100,101])]})
assert index_data('^NSEI',raw,now)['points']==[[now-60,100],[now,101]]
for bad in ('^BSESN','^NSEBANK'):
    try:index_data(bad,raw,now)
    except ValueError:pass
    else:raise AssertionError('wrong index accepted')
with patch.object(d,'read_symbol',side_effect=TimeoutError),patch.object(d,'samples',{'^NSEI':sample(101)}):
    d.collect('^NSEI')
    assert d.samples['^NSEI']['failed'] and d.samples['^NSEI']['price']==101
def trade(t,v):return {'exit':{'time':t.isoformat()},'gross':v}
state=dict(journal=[trade(fri,15),trade(fri,-5),trade(fri,None),trade(fri-timedelta(days=1),99)],phase='Open',live=False,price=95,fill=100,config=dict(quantity=3),checked=fri.isoformat())
assert paper_summary(state,fri)==dict(closed=2,unpriced=1,gross=10,open=True,value=285,unrealized=-15)
assert paper_summary(state,fri+timedelta(seconds=31))['value'] is None
assert paper_summary(dict(state,live=True),fri)['unrealized'] is None
assert paper_summary({},fri)['gross']==0
print('PASS time boundaries, quote integrity, stale and failed feeds, breadth, daily gross and open exposure')
