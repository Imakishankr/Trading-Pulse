"""Scenario comparisons on completed bars, plus the persistent paper ledger."""
from indicators import evaluate, agreement, IST
from datetime import datetime
import re, math

PRESETS={'Breakout + trend':['breakout'],'Trend + RSI':['ema','rsi'],'MACD + VWAP':['macd','vwap']}
DEFAULT={'Core':['NSE:RELIANCE','NSE:TCS','NSE:INFY','BSE:TCS']}

def change_list(lists,d):
    name=d.get('name','')
    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 _-]{0,27}',name):raise ValueError()
    output={k:list(v) for k,v in lists.items()}
    action=d['action']
    if action=='create':
        if name in output or len(output)>=8:raise ValueError()
        output[name]=[]
    elif action=='delete':
        if len(output)<=1 or name not in output:raise ValueError()
        del output[name]
    else:
        symbol=d['symbol']
        if not re.fullmatch(r'(NSE|BSE):[A-Z0-9&-]{1,20}',symbol):raise ValueError()
        items=output[name]
        if action=='add' and len(items)<20 and symbol not in items:items.append(symbol)
        elif action=='remove':items.remove(symbol)
        else:raise ValueError()
    return output

def record(now,p,q,rules):
    info=q.get('analysis',{})
    return dict(time=now.isoformat(timespec='seconds'),price=p,stamp=q.get('stamp'),
                bar=info.get('closed'),values={k:info.get('values',{}).get(k) for k in rules},
                votes={k:info.get('votes',{}).get(k) for k in rules})

def closed_trade(s,now,p,q,reason):
    cfg=s['config']
    risk=(s['fill']-cfg['stop'])*cfg['quantity']
    gross=round((p-s['fill'])*cfg['quantity'],2) if p else None
    entry=s.get('entryInfo') or dict(time=None,price=s['fill'],values={})
    return dict(config=cfg,entry=entry,exit=record(now,p,q,cfg.get('rules',[])),
                reason=reason,gross=gross,risk=round(risk,2),
                multiple=round(gross/risk,2) if gross is not None and risk>0 else None,
                source='Public' if s.get('public') else 'Kite paper')

def momentum(bars, minute):
    """Compare five completed, contiguous candles per session-aligned interval."""
    def offset(t):
        return int(t[:2])*60 + int(t[3:]) - 555

    prices = {offset(b[0]): b[4] for b in bars}
    frames = []
    for width in (1, 5, 15):
        end = min(375, offset(minute)) // width * width
        start = end - 5 * width
        value = None
        if start >= 0 and all(prices.get(i, 0) > 0 for i in range(start, end)):
            closes = [prices[i] for i in range(start + width - 1, end, width)]
            value = round(100 * (closes[-1] / closes[0] - 1), 4)
        frames.append(dict(width=width, change=value,
                           through='%02d:%02d' % divmod(555 + end, 60) if value is not None else None))
    return frames


def replay(q):
    """One share, signal at close, fill at next open, one position per preset."""
    minute=datetime.fromtimestamp(q['stamp'],IST).strftime('%H:%M')
    bars=[b for b in q['minutes'] if '09:15'<=b[0]<min(minute,'15:30')]
    runs={name:dict(trades=[],position=None) for name in PRESETS}
    for i in range(21,len(bars)):
        t,o,h,l,c,_=bars[i]
        when=datetime.fromisoformat(q['day']+'T'+t).replace(tzinfo=IST)
        a=evaluate(dict(stamp=when.timestamp(),minutes=bars[:i]))
        for name,rules in PRESETS.items():
            run=runs[name]
            vote=agreement(a,rules)
            pos=run['position']
            if not pos and vote==1 and t<'15:00' and a.get('atr',0)>0:
                risk=math.ceil(a['atr']*150)/100
                if risk>=o:continue
                pos=run['position']=dict(entry=t,buy=o,stop=round(o-risk,2),target=round(o+2*risk,2))
            if not pos:continue
            stop,target=pos['stop'],pos['target']
            if o<=stop:price,reason=o,'Gap through stop'
            elif o>=target:price,reason=o,'Target at open'
            elif t>='15:10' or vote==-1:price,reason=o,'Time' if t>='15:10' else 'Signal'
            elif l<=stop:price,reason=stop,'Stop'
            elif h>=target:price,reason=target,'Target'
            else:continue
            run['trades'].append(dict(**pos,exit=t,sell=price,reason=reason,pnl=round(price-pos['buy'],2)))
            run['position']=None
    analysis = evaluate(q)
    return dict(day=q['day'], bars=len(bars), runs=runs, minute=minute,
                frames=momentum(bars, minute),
                votes=analysis['votes'] if analysis['current'] else {})
