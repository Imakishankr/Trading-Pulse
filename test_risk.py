"""Offline risk lifecycle tests. Never connect to a broker."""
import asyncio
import json
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch
import server as s

now=datetime(2026,12,23,11,tzinfo=s.ist)
day=str(now.date())
base=dict(symbol='NSE:TCS',quantity=10,entry=100,limit=101,stop=98,target=115,mode='public')


def configured(remaining=500,**changes):
    data={**base,**changes}
    return s.paper_config(s.validate(data),data,remaining)


def reject(**changes):
    try:configured(**changes)
    except ValueError:return
    raise AssertionError(changes)


assert configured(budget=30,trail=1)['quantity']==10
assert configured(budget=200,quantity=66)['quantity']==66
assert configured(budget=200,quantity=99,stop=99.9)['quantity']==99
assert configured(budget=200,quantity=100,limit=100,stop=99.9)['quantity']==100
for bad in (0,-1,100.01,'nan','inf',1.001):reject(trail=bad)
for bad in (0,29,33,201,'nan','inf',30.001):reject(budget=bad)
reject(remaining=29.99)
reject(quantity=67)
assert configured(remaining=30,budget=50)['quantity']==10


def tick(price,when=now):
    with patch('server.paper_quote',return_value=dict(price=price)):
        asyncio.run(s.tick(None,when))


def reset():
    s.state.clear()
    s.state.update(day=day,tag='mock',phase='Waiting',public=True,live=False,enabled=True,
                   events=[],dailyCap=30,config=configured(trail=2))


with tempfile.TemporaryDirectory() as tmp:
    s.statefile=Path(tmp)/'pulse.json'
    reset()
    tick(100)
    assert s.state['activeStop']==98 and len(s.state['alerts'])==1
    tick(108)
    assert s.state['activeStop']==106
    s.state=json.loads(s.statefile.read_text())
    tick(None)
    tick(107)
    assert s.state['phase']=='Open' and s.state['activeStop']==106
    tick(105)
    row=s.state['journal'][0]
    assert row['reason']=='trailing stop' and row['gross']==50 and row['highWater']==108
    assert row['activeStop']==106 and row['config']['stop']==98
    assert s.budget(s.state,day)['remaining']==30
    reset()
    tick(100)
    tick(95)
    assert s.state['journal'][0]['gross']==-50
    assert s.budget(s.state,day)['remaining']==0 and 'locked' in s.state['alerts'][0]['message']
    s.state['journal']=[]
    assert s.budget(s.state,day)['used']==50
    assert s.budget(s.state,'2026-12-24')['remaining']==30
    s.state.update(phase='Waiting',enabled=True)
    tick(100)
    assert s.state['phase']=='Closed' and not s.state['enabled']
    reset()
    tick(100)
    tick(None,now+timedelta(days=1))
    assert s.budget(s.state,'2026-12-24')['unknown']
    assert s.budget(s.state,'2026-12-24')['remaining']==0
    rows=[dict(exit=dict(time=now.isoformat()),gross=p) for p in (50,-10,-5)]
    assert s.budget(dict(journal=rows),day)['remaining']==485
print('PASS sizing, caps, gap fills, monotonic trailing stops, restart, alerts, stale prices and IST reset')
