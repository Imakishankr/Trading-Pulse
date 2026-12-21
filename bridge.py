import os, math, time, json
from datetime import datetime, timezone,timedelta
from mcp.server.fastmcp import FastMCP
from kiteconnect import KiteConnect
api=FastMCP('Pulse Kite')
IST=timezone(timedelta(hours=5,minutes=30))
def broker():
    k=KiteConnect(api_key=os.environ['KITE_KEY'],access_token=os.environ['KITE_TOKEN'],timeout=6)
    if k.profile()['user_id']!=os.environ['KITE_USER']: raise ValueError('Account mismatch')
    return k

def quote(k,s):
    q=k.quote(s)[s]
    stamp=q['last_trade_time']
    age=time.time()-stamp.replace(tzinfo=IST).timestamp()
    if not -2<=age<=30: raise ValueError('Stale trade')
    return float(q['last_price'])

@api.tool()
def inspect_market(symbol:str,tag:str)->str:
    k=broker()
    orders=[{x:o.get(x) for x in ('order_id','parent_order_id','status','filled_quantity','tag','transaction_type','tradingsymbol','variety')} for o in k.orders() if o['tradingsymbol']==symbol.split(':')[1]]
    try: price=quote(k,symbol)
    except Exception: price=None
    return json.dumps(dict(price=price,orders=orders))

@api.tool()
def cover_buy(symbol:str,quantity:int,limit:float,stop:float,entry:float,tag:str)->str:
    now=datetime.now(IST)
    if not (os.getenv('ARM_DATE')==str(now.date()) and now.weekday()<5 and '09:16'<=now.strftime('%H:%M')<'15:00'):raise ValueError('Disarmed')
    ex,s=symbol.split(':')
    if ex!='NSE' or not 1<=quantity<=100 or not 0<stop<entry<=limit or limit*quantity>10000 or (limit-stop)*quantity>200:raise ValueError('Limits')
    k=broker()
    if any(o['tag']==tag or o['tradingsymbol']==s for o in k.orders()):raise ValueError('Existing order')
    if any(p['tradingsymbol']==s and p['quantity'] for p in k.positions()['net']):raise ValueError('Existing position')
    if not entry<=quote(k,symbol)<=limit:raise ValueError('Moved')
    return str(k.place_order(variety='co',exchange=ex,tradingsymbol=s,transaction_type='BUY',quantity=quantity,product='MIS',order_type='LIMIT',price=limit,trigger_price=stop,validity='DAY',tag=tag))

@api.tool()
def close_cover(parent:str,tag:str)->str:
    k=broker()
    orders=k.orders()
    p=next(o for o in orders if o['order_id']==parent and o['tag']==tag and o['variety']=='co' and o['transaction_type']=='BUY')
    if p['status']=='OPEN' and not p['filled_quantity']:
        return str(k.cancel_order('co',parent))
    if p['status']!='COMPLETE':raise ValueError('Check partial order')
    child=next(o for o in orders if o['parent_order_id']==parent and o['transaction_type']=='SELL' and o['status']=='TRIGGER PENDING')
    return str(k.exit_order('co',child['order_id'],parent_order_id=parent))

if __name__=='__main__':api.run(transport='stdio')
