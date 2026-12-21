import asyncio, tempfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from indicators import evaluate, agreement, IST, RULES
import server

def snapshot(slope=1, count=45, volume=100):
    start=datetime(2026,12,21,9,15,tzinfo=IST)
    bars=[]
    for i in range(count):
        p=100+slope*(i/10)**2
        bars.append([(start+timedelta(minutes=i)).strftime('%H:%M'),p,p+1,p-1,p,volume])
    return dict(stamp=(start+timedelta(minutes=count)).timestamp(),minutes=bars)

up=evaluate(snapshot(2))
down=evaluate(snapshot(-1))
assert agreement(up,RULES)==1 and agreement(down,RULES)==-1
assert up['values']['rsi']==100 and down['values']['rsi']==0
flat=evaluate(snapshot(0))
assert flat['atr']==2 and flat['values']['rsi']==50 and not any(flat['votes'].values())
assert 'macd' not in evaluate(snapshot(count=33))['votes']
assert 'vwap' not in evaluate(snapshot(volume=0))['votes']
q=snapshot(2)
q['minutes'].append(['10:00',1,1,1,1,500000])
assert evaluate(q)==up
q['minutes'].pop(-2)
assert agreement(evaluate(q),RULES)==0
assert agreement(dict(current=True,votes=dict(ema=1,rsi=-1)),['ema','rsi'])==0
data=dict(symbol='NSE:ABC',entry=99,limit=101,stop=97,target=105,quantity=1,rules=['ema','rsi'])
for mode,rules in [('live',['ema']),('paper',['ema']),('public',['bad']),('public',['ema','ema'])]:
    try:server.validate(dict(data,mode=mode,rules=rules))
    except ValueError:pass
    else:raise AssertionError('Invalid rules accepted')

async def never(*args,**kwargs):
    raise AssertionError('Unexpected broker activity')

def step(price,analysis,phase):
    with patch('server.paper_quote',return_value=dict(price=price,analysis=analysis)):
        asyncio.run(server.tick(never,datetime(2026,12,21,10,tzinfo=IST)))
    assert server.state['phase']==phase,server.state

with tempfile.TemporaryDirectory() as d:
    server.statefile=Path(d)/'test.json'
    for p,report,reason in [(100,down,'indicator'),(95,flat,'stop'),(107,up,'target')]:
        server.state=dict(config=server.validate(dict(data,mode='public')),day='2026-12-21',phase='Waiting',live=False,public=True,tag='test',enabled=True,events=[])
        step(100,flat,'Waiting')
        step(100,down,'Waiting')
        step(None,up,'Waiting')
        step(102,up,'Waiting')
        step(100,up,'Open')
        step(None,down,'Open')
        step(100,flat,'Open')
        step(p,report,'Closed')
        assert '('+reason+')' in server.state['events'][0]
print('PASS closed candles, warm-up, indicator agreement, buy band, delayed data and all paper exit paths')
