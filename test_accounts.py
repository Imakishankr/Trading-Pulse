"""Deterministic account, concurrency and upgrade compatibility checks."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta
import asyncio,json,tempfile
from pathlib import Path
from unittest.mock import patch
import server as s

now=datetime(2026,12,23,11,tzinfo=s.ist)
base=dict(mode='public',symbol='NSE:ABC',entry=99,limit=100,stop=98,target=110,quantity=10)
def place(user,**changes):
    with s.guard:s.order_paper(user,{**base,**changes},now)
def view(user):
    return s.account_view(user,('paper','journal'),now)
def reject(user,**changes):
    try:place(user,**changes)
    except (ValueError,KeyError):return
    raise AssertionError('Invalid order accepted')
def cycle(prices):
    with patch('server.paper_quote',side_effect=lambda symbol:dict(price=prices.get(symbol))):
        asyncio.run(s.paper_cycle(None,lambda:now))
def halt(user,pid):
    s.order_paper(user,dict(action='halt',id=pid),now)

with tempfile.TemporaryDirectory() as tmp:
    s.statefile=Path(tmp)/'pulse.json'
    old=dict(exit=dict(time=now.isoformat()),gross=-25)
    s.state=dict(phase='Idle',enabled=False,events=[],journal=[old])
    assert s.account_for('@owner')['journal']==[old]
    assert view('alice')['paper']['gross']==0 and view('@owner')['risk']['used']==25
    place('alice',trail=2)
    place('alice',symbol='BSE:DEF')
    place('bob',target=103)
    a,b=view('alice'),view('bob')
    assert a['risk']['cash']==98000 and a['risk']['held']==2000 and a['risk']['reserved']==40
    assert b['risk']['cash']==99000 and b['risk']['remaining']==480
    first,second=[p['tag'] for p in a['positions']]
    reject('bob',action='halt',id=first)
    cycle({'NSE:ABC':99,'BSE:DEF':100})
    assert view('alice')['paper']['open']==2
    assert view('alice')['risk']['invested']==1990
    cycle({'NSE:ABC':105})
    assert view('bob')['paper']['realized']==60 and not view('bob')['positions']
    assert view('alice')['paper']['equity'] is None
    s.state=json.loads(s.statefile.read_text())
    assert view('alice')['positions'][0]['activeStop']==103
    cycle({'NSE:ABC':102,'BSE:DEF':101})
    a=view('alice')
    assert a['paper']['equity']==100040 and a['paper']['realized']==30
    assert len(a['positions'])==1 and a['positions'][0]['tag']==second
    halt('alice',second)
    cycle({})
    assert not view('alice')['positions'][0]['enabled']
    cycle({'BSE:DEF':97})
    assert view('alice')['risk']['cash']==100000 and view('alice')['risk']['used']==30
    assert view('bob')['risk']['used']==0 and view('alice')['paper']['wins']==1
    assert len(s.account_for('alice')['journal'])==2
    assert s.account_for('@owner')['journal']==[old]
    def race(_):
        try:place('parallel',quantity=100)
        except ValueError:return 0
        return 1
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(race,range(16)))==2
    assert view('parallel')['risk']['remaining']==100
    for i in range(10):place('slots',stop=99-0.01,quantity=1)
    reject('slots')
    s.state['accounts']['poor']=dict(realized=-9995000)
    reject('poor',quantity=1)
    # Separate equal-symbol trades have independent exits.
    place('twins',target=101)
    place('twins',target=110)
    cycle({'NSE:ABC':100})
    cycle({'NSE:ABC':102})
    assert view('twins')['paper']['open']==1 and view('twins')['paper']['realized']==20
    assert view('twins')['positions'][0]['config']['target']==110
    place('cutoff')
    pid=view('cutoff')['positions'][0]['tag']
    with patch('server.paper_quote',return_value=dict(price=100)):
        asyncio.run(s.tick(None,now,('cutoff',pid),lambda:now.replace(hour=15)))
    assert not view('cutoff')['positions']
    assert not s.account_for('cutoff').get('journal')
    place('race')
    pid=view('race')['positions'][0]['tag']
    def cancel_during_quote(symbol):
        with s.guard:halt('race',pid)
        return dict(price=100)
    with patch('server.paper_quote',side_effect=cancel_during_quote):
        asyncio.run(s.tick(None,now,('race',pid)))
    assert not view('race')['positions'] and view('race')['risk']['held']==0
    assert not s.account_for('race').get('journal')
print('PASS independent accounts, concurrent reservations, partial portfolio exits, stale quotes, recovery and cancellation races')
