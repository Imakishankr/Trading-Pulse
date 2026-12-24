"""Manual, read-only public-history validation. Run outside the trading service."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from urllib.request import Request, urlopen
from collections import defaultdict
import json
import math
from research import IST, SYMBOLS, completed, daily_move, decide, performance


def history(s, interval, span, today):
    url = f'https://query1.finance.yahoo.com/v8/finance/chart/{s}.NS?interval={interval}&range={span}'
    with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=10) as f:
        result = json.load(f)['chart']['result'][0]
    m = result['meta']
    if (m['symbol'], m['exchangeName'], m['currency']) != (s+'.NS', 'NSI', 'INR'):
        raise ValueError('Unexpected instrument')
    q = result['indicators']['quote'][0]
    days = defaultdict(dict)
    for i,ts in enumerate(result['timestamp']):
        dt = datetime.fromtimestamp(ts,IST)
        minute = dt.hour*60+dt.minute
        if dt.date()>=today or (interval=='1m' and (dt.second or not 555<=minute<930)):
            continue
        values = [q[k][i] for k in ('open','high','low','close','volume')]
        if not all(isinstance(x,(float,int)) and math.isfinite(x) for x in values):
            continue
        o,h,l,c,v = values
        if 0<l<=min(o,c)<=max(o,c)<=h and v>=0:
            days[dt.date()][minute]=[dt.strftime('%H:%M'),*[round(x,2) for x in values]]
    return days


def load(s,today):
    daily, minutes = [], {}
    try:
        data = history(s,'1d','2y',today)
        daily = [[str(day),*list(data[day].values())[-1][1:]] for day in sorted(data)]
        minutes = history(s,'1m','5d',today)
    except Exception as exc:
        print(s,type(exc).__name__)
    return daily,minutes


def results(byday):
    pairs = [p for day in sorted(byday) for p in byday[day]]
    equity = peak = 1
    drawdown = 0
    for day in sorted(byday):
        if byday[day]:
            equity *= 1+performance(byday[day],5)['avg']/100
            peak = max(equity,peak)
            drawdown = max(drawdown,100*(1-equity/peak))
    return dict(days=len(byday),maxDrawdownPct=drawdown,
                costs={bps:performance(pairs,bps) for bps in (0,5,10)})


def validate(data,today):
    # Daily diagnostic is a separate horizon. Never mix with R1 or its live register.
    proxy,base,actual = defaultdict(list),defaultdict(list),defaultdict(list)
    dates = set()
    for bars,minutes in data.values():
        dates.update(minutes)
        for i in range(21,len(bars)):
            when,o,_,_,c,_=bars[i]
            if when<str(today-timedelta(days=365)) or when>=str(today):
                continue
            base[when].append((o,c))
            if bars[i-1][4]>max(bars[i-6][4],bars[i-21][4]):
                proxy[when].append((o,c))
    lost = eligible = 0
    for day in sorted(dates):
        seen = set()
        for t in range(725,871,5):
            at = datetime(day.year,day.month,day.day,t//60,t%60,tzinfo=IST)
            daily,features = {},{}
            for s,(bars,minutes) in data.items():
                session = minutes.get(day,{})
                daily[s] = daily_move(bars,at)
                # Synthetic availability at checkpoint. Only finished minutes are supplied.
                q = dict(stamp=at.timestamp(),minutes=[b for k,b in session.items() if k<t])
                features[s] = completed(q,at)
            report = decide(features,daily,at.timestamp())
            eligible += report['ready']>=20
            for item in report['picks']:
                s = item['symbol']
                if s in seen:
                    continue
                seen.add(s)
                bars = data[s][1][day]
                if t+1 in bars and t+31 in bars:
                    actual[str(day)].append((bars[t+1][1],bars[t+31][1]))
                else:
                    lost += 1
    return dict(asOf=str(today), dailySymbols=sum(bool(x) for x,_ in data.values()),
                minuteSymbols=sum(bool(y) for _,y in data.values()),sessions=sorted(map(str,dates)),
                coveredCheckpoints=eligible,unpriced=lost,R1=results(actual),
                dailyDiagnostic=results(proxy),dailyBaseline=results(base))


if __name__=='__main__':
    today = datetime.now(IST).date()
    with ThreadPoolExecutor(3) as pool:
        data = dict(zip(SYMBOLS,pool.map(lambda symbol:load(symbol,today),SYMBOLS)))
    print(json.dumps(validate(data,today),allow_nan=False))
