"""Deterministic observation and settlement tests. No broker or internet."""
from datetime import datetime,timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3

import research as r
from validate_research import validate

at=datetime(2026,12,22,12,10,tzinfo=r.IST)
start=at.replace(hour=9,minute=15)
stamp=int(at.timestamp())
bars=[]
for i in range(176):
    p=100+i*i/100
    bars.append([(start+timedelta(minutes=i)).strftime('%H:%M'),p,p+.1,p-.1,p,200 if i==174 else 100])
q=dict(stamp=stamp+1,minutes=bars)
f=r.completed(q,at)
assert f and f['volume']==2 and f['votes']==8 and min(f['moves'])>0
bars[-1][4]=0
assert r.completed(q,at)==f
assert not r.completed(dict(q,minutes=bars[1:]),at)
assert not r.completed(dict(q,cached=True),at)
assert not r.completed(dict(q,stamp=stamp-1),at)
daily=[[(at.date()-timedelta(days=21-i)).isoformat(),100,110,99,100+i,10] for i in range(22)]
assert round(r.daily_move(daily,at),4)==20
assert set(r.GROUP)==set(r.SYMBOLS)
rows={s:dict(f,session=2 if r.GROUP[s]=='Banks' else 1) for s in r.SYMBOLS}
trend={s:1 for s in rows}
result=r.decide(rows,trend,stamp+10)
assert {x['symbol'] for x in result['picks']}==set(r.GROUPS['Banks'].split())
assert not r.decide(rows,trend,stamp+32)['picks']
assert not r.decide(rows,{},stamp+10)['picks']
assert not r.decide(dict(list(rows.items())[:19]),trend,stamp+10)['picks']
assert not r.decide({s:dict(v,session=-1) for s,v in rows.items()},trend,stamp+10)['picks']
for change in (dict(votes=5),dict(moves=[1,-1,1]),dict(volume=1.49),dict(resistance=f['price'])):
    assert not r.decide({s:dict(v,**change) for s,v in rows.items()},trend,stamp+10)['picks']
with TemporaryDirectory() as folder:
    path=Path(folder)/'test.db'
    db=sqlite3.connect(path)
    r.setup(db)
    r.record(db,at,result)
    r.record(db,at,result)
    r.record(db,at+timedelta(minutes=5),result)
    db.close()
    db=sqlite3.connect(path)
    assert r.summary(db)['states']=={'pending':5} and r.summary(db)['checks']==2
    def price(s):
        if s.startswith('AXIS'):raise TimeoutError()
        return dict(stamp=stamp+1920,minutes=[['12:11',100],['12:41',101]])
    r.resolve(db,stamp+1919,price)
    assert not r.summary(db)['grouped']
    r.resolve(db,stamp+1921,price)
    assert r.summary(db)['states']=={'pending':1,'priced':4}
    r.resolve(db,stamp+3601,price)
    report=r.summary(db)
    assert report['states']=={'unpriced':1,'priced':4} and report['sessions']==1
    assert r.performance(report['grouped'][0],5)['wins']==4
    db.close()
assert r.performance([(100,100.05)],5)['wins']==0
assert r.performance([],5)['avg'] is None
test=validate({'TCS':(daily,{})},at.date()+timedelta(days=1))
assert test['dailyDiagnostic']['costs'][0]['n']==1 and not test['R1']['days']
print('PASS completed windows, trend, peers, volume, filters, restart, settlement, costs and separate horizons')

# Exercise the real observer loop against a fixed market clock, without production files.
from unittest.mock import patch
class Clock(datetime):
    @classmethod
    def now(cls,tz=None):
        return at+timedelta(seconds=22)


class StopObserver(BaseException):
    pass


def stop(delay):
    assert delay==5
    raise StopObserver()


with TemporaryDirectory() as folder, patch.object(r,'datetime',Clock), patch('app.fetch',return_value={'bars':daily}), patch.object(r,'collect',side_effect=lambda s,t:rows[s]), patch.object(r.time,'time',return_value=stamp+22), patch.object(r.time,'sleep',side_effect=stop):
    for _ in range(2):
        try:r.run(folder)
        except StopObserver:pass
        assert r.latest['checks']==1 and r.latest['states']=={'pending':5}
        assert r.latest['ready']==50 and r.latest['stamp']==stamp
print('PASS background checkpoint collection and duplicate prevention across process restarts')
