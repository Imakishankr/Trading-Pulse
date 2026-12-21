"""Read-only Yahoo Finance snapshots. Never used to submit broker orders."""
from datetime import datetime, timedelta, timezone
import json, time, math, threading
from urllib.request import Request,urlopen
from indicators import evaluate

IST=timezone(timedelta(hours=5, minutes=30))
cache={}
locks=[threading.Lock() for _ in range(64)]
def positive(x):
    return isinstance(x,(int,float)) and math.isfinite(x) and x>0

def parse(symbol,r,now):
    m=r['meta']
    if m['symbol']!=symbol or m['currency']!='INR' or m['exchangeName']!=('NSI' if symbol.endswith('.NS') else 'BSE'):
        raise ValueError('Exchange mismatch')
    stamp=int(m['regularMarketTime'])
    if stamp>now+2 or not positive(m['regularMarketPrice']):raise ValueError('Invalid trade')
    day=datetime.fromtimestamp(stamp,IST).date()
    q=r['indicators']['quote'][0]
    bars={}
    for i,t in enumerate(r.get('timestamp') or []):
        dt=datetime.fromtimestamp(t,IST)
        if dt.date()!=day or t>stamp:continue
        vals=[q[k][i] for k in ('open','high','low','close')]
        if not all(map(positive,vals)):continue
        minute=dt.strftime('%H:%M')
        o,h,l,c=[round(v,2) for v in vals]
        v=q['volume'][i] or 0
        if minute in bars:
            _,o,hi,lo,_,old=bars[minute]
            h,l,v=max(h,hi),min(l,lo),max(old,v)
        bars[minute]=[minute,o,h,l,c,v]
    def number(field):
        x=m.get(field)
        return x if positive(x) else None
    return dict(symbol=symbol,stamp=stamp,day=str(day),price=m['regularMarketPrice'],
        previous=number('previousClose') or number('chartPreviousClose'),
        high=number('regularMarketDayHigh'),low=number('regularMarketDayLow'),
        volume=number('regularMarketVolume'),minutes=list(bars.values()),fetched=int(now))

def public_quote(symbol):
    with locks[hash(symbol)%len(locks)]:
        old=cache.get(symbol)
        if old and time.time()-old['fetched']<14:return old.copy()
        try:
            req=Request('https://query1.finance.yahoo.com/v8/finance/chart/'+symbol+'?interval=1m&range=1d',headers={'User-Agent':'Mozilla/5.0'})
            with urlopen(req,timeout=8) as f:r=json.load(f)['chart']['result'][0]
            result=parse(symbol,r,time.time())
            result['analysis']=evaluate(result)
            if old and result['stamp']<old['stamp']:raise ValueError('Regressed')
            if len(cache)>=512:cache.pop(next(iter(cache)),None)
            cache[symbol]=result
            return result.copy()
        except Exception:
            if old:return dict(old,cached=True)
            raise

def paper_quote(symbol):
    ex,name=symbol.split(':')
    q=public_quote(name+{'NSE':'.NS','BSE':'.BO'}[ex])
    age=time.time()-q['stamp']
    return dict(price=q['price'] if not q.get('cached') and -2<=age<=30 else None,stamp=q['stamp'],analysis=q.get('analysis',{}))
