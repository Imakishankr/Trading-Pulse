from unittest.mock import patch
from market import parse, paper_quote
import time,asyncio,tempfile,server
from pathlib import Path
from datetime import datetime
now=int(time.time())
r={'meta':dict(symbol='ABC.BO',currency='INR',exchangeName='BSE',regularMarketTime=now,regularMarketPrice=101,previousClose=99),'indicators':{'quote':[dict(open=[99],high=[102],low=[98],close=[101],volume=[100])]},'timestamp':[now]}
q=parse('ABC.BO',r,now)
assert q['minutes'][0][4]==101 and q['previous']==99
try:parse('ABC.NS',r,now)
except ValueError:pass
else:raise AssertionError()
with patch('market.public_quote',return_value=q) as load:
    assert paper_quote('BSE:ABC')['price']==101
    load.assert_called_with('ABC.BO')
    q['cached']=True
    assert paper_quote('BSE:ABC')['price'] is None
    q['cached']=False
    q['stamp']-=900
    assert paper_quote('BSE:ABC')['price'] is None
async def no_order(*args,**kwargs):raise AssertionError('Broker called')
with tempfile.TemporaryDirectory() as d:
    server.statefile=Path(d)/'state.json'
    server.state=dict(config=dict(symbol='BSE:ABC',entry=100,limit=102,target=105,stop=98,quantity=1),day='2026-12-21',phase='Waiting',live=False,public=True,tag='mock',enabled=True,events=[])
    for price,phase in [(None,'Waiting'),(101,'Open'),(None,'Open'),(97,'Closed')]:
        with patch('server.paper_quote',return_value=dict(price=price)):
            asyncio.run(server.tick(no_order,datetime(2026,12,21,10,tzinfo=server.ist)))
            assert server.state['phase']==phase
print('PASS exchange matching, stale data, cached prices and isolated public paper fills')
