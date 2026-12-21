import server as s, tempfile,asyncio,os
from pathlib import Path
from datetime import datetime
async def test():
    cfg=s.validate(dict(symbol='NSE:TCS',quantity=1,entry=100,limit=101,stop=98,target=105))
    now=datetime(2026,12,21,10,tzinfo=s.ist)
    q=dict(price=100,orders=[])
    calls=[]
    async def call(n,**kw):
        calls.append(n)
        if n=='inspect_market':return q
        if n=='cover_buy':return '42'
    def reset(live):
        s.state.clear()
        s.state.update(config=cfg,phase='Waiting',events=[],enabled=True,tag='xyz',day=str(now.date()),live=live)
    for p in [97,106]:
        reset(False)
        q['price']=100
        await s.tick(call,now)
        assert s.state['phase']=='Open'
        q['price']=p
        await s.tick(call,now)
        assert s.state['phase']=='Closed'
    s.armed=lambda:True
    reset(True)
    q['price']=100
    await s.tick(call,now)
    await s.tick(call,now)
    assert calls.count('cover_buy')==1 and 'Reconcile' in s.state['error']
    q['orders']=[dict(tag='xyz',order_id='42',parent_order_id=None,status='COMPLETE',transaction_type='BUY',filled_quantity=1),dict(tag=None,parent_order_id='42',status='TRIGGER PENDING',transaction_type='SELL',filled_quantity=0)]
    await s.tick(call,now)
    assert s.state['phase']=='Open'
    q['price']=106
    await s.tick(call,now)
    await s.tick(call,now)
    assert calls.count('close_cover')==1
    q['orders'][1].update(status='COMPLETE',filled_quantity=1)
    await s.tick(call,now)
    assert s.state['phase']=='Closed'
    params=s.StdioServerParameters(command=s.sys.executable,args=[str(s.root/'bridge.py')],env={})
    async with s.stdio_client(params) as (r,w),s.ClientSession(r,w) as c:
        await c.initialize()
        assert {x.name for x in (await c.list_tools()).tools}=={'inspect_market','cover_buy','close_cover'}
        result=await c.call_tool('cover_buy',dict(symbol='BSE:TCS',quantity=1,limit=101,entry=100,stop=98,tag='xyz'))
        assert result.isError
    print('PASS paper stops, targets, live mock lifecycle, duplicate prevention, MCP handshake and disarmed order rejection')
with tempfile.TemporaryDirectory() as d:
    s.statefile=Path(d)/'test.json'
    asyncio.run(test())
