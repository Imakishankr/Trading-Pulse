"""No broker, network or production account needed."""
import asyncio,json,tempfile
from datetime import datetime,timedelta
from pathlib import Path
from unittest.mock import patch
import server as s
from intelligence import IST,change,market_context,evaluate_rules

report=dict(advancing=6,declining=4,unchanged=0,indices=[dict(pct=1,age=10)],
            sectors=[dict(name='A',pct=-1,age=180),dict(name='B',pct=2,age=10),
                     dict(name='old',pct=4,age=181),dict(name='bad',pct=8,age=0,failed=True)])
result=market_context(report)
assert result['score']==20 and result['label']=='Positive'
assert [v['spread'] for v in result['sectors']]==[1,-2]
assert market_context(dict(report,advancing=1))['score'] is None
assert market_context(dict(report,advancing=4,declining=6))['label']=='Negative'
assert market_context(dict(report,advancing=5,declining=5))['label']=='Mixed'
assert not market_context(dict(report,indices=[dict(pct=1,age=181)]))['sectors']
now=datetime(2026,12,23,10,tzinfo=IST)
data=dict(action='create',symbol='TCS.BO',field='price',op='gte',threshold=100)
rules=change([],data)
for invalid in ({},{'symbol':'../TCS.BO'},{'threshold':'nan'},{'field':'rsi','threshold':101},
                {'field':'unknown'},{'op':'bad'},{'action':'remove','id':'wrong'}):
    try:change(rules,dict(data,**invalid))
    except ValueError:pass
    else:raise AssertionError(invalid)
q=dict(price=100,stamp=now.timestamp(),symbol='TCS.BO',
       analysis=dict(current=True,values=dict(ema=[99,100],rsi=32,macd=-0.5,vwap=105)))
for bad in [None,dict(q,cached=True),dict(q,stamp=q['stamp']-31),dict(q,symbol='TCS.NS'),dict(q,price=99)]:
    assert evaluate_rules(rules,{'TCS.BO':bad},now)==rules
for field,value in [('rsi',32),('macd',-0.5),('ema',-1),('vwap',105)]:
    rule=change([],dict(data,op='lte',field=field,threshold=value))
    assert evaluate_rules(rule,{'TCS.BO':q},now)[0]['value']==value
    assert evaluate_rules(rule,{'TCS.BO':dict(q,analysis=dict(current=False))},now)==rule
with tempfile.TemporaryDirectory() as tmp:
    s.statefile=Path(tmp)/'pulse.json'
    s.state=dict(marketAlerts={'alice':rules,'bob':change([],data)})
    with patch('server.public_quote',return_value=dict(q,cached=True)):
        asyncio.run(s.check_alerts(lambda:now))
        check=s.account_view('alice',('dashboard',),now)['marketAlerts'][0]
        assert check['observed'] is None and check['checked'] and not check['fired']
    with patch('server.public_quote',return_value=q) as fetch:
        asyncio.run(s.check_alerts(lambda:now))
        s.state=json.loads(s.statefile.read_text())
        asyncio.run(s.check_alerts(lambda:now+timedelta(seconds=5)))
        assert fetch.call_count==1
        assert all(r[0]['fired'] for r in s.state['marketAlerts'].values())
    s.state=dict(marketAlerts={'alice':rules})
    def concurrent_remove(symbol):
        with s.guard:s.state['marketAlerts']['alice']=[]
        return q
    with patch('server.public_quote',side_effect=concurrent_remove):
        asyncio.run(s.check_alerts(lambda:now))
        assert s.state['marketAlerts']['alice']==[]
print('PASS coverage, relative strength, alert boundaries, stale prices, shared fetch, restart and removal')
