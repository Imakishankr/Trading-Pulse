"""Private dashboard data. No broker calls or changes to order state."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
import json
import math
import threading
import time

from intelligence import market_context
from market import HOLIDAYS, regular_day, IST, public_quote, positive

BENCHMARKS = {'NIFTY 50': '^NSEI', 'NIFTY Bank': '^NSEBANK', 'SENSEX': '^BSESN'}
SECTORS = {'IT': '^CNXIT', 'Auto': '^CNXAUTO', 'Pharma': '^CNXPHARMA',
           'Metal': '^CNXMETAL', 'FMCG': '^CNXFMCG', 'Bank': '^NSEBANK'}
STOCKS = 'RELIANCE TCS HDFCBANK INFY ICICIBANK SBIN ITC BHARTIARTL LT AXISBANK WIPRO MARUTI POWERGRID NTPC HCLTECH COALINDIA ULTRACEMCO TECHM ADANIPORTS SUNPHARMA'.split()
SYMBOLS = list(dict.fromkeys([*BENCHMARKS.values(), *SECTORS.values(), *(s+'.NS' for s in STOCKS)]))
VERSION = Path(__file__).with_name('VERSION').read_text().strip()
started = time.monotonic()
lock = threading.Lock()
samples = {}
busy = False
last_start = last_finish = 0


HOLIDAY_NAMES = {
    '2026-12-25':'Christmas', '2027-01-26':'Republic Day', '2027-03-10':'Id-Ul-Fitr',
    '2027-03-22':'Holi', '2027-03-26':'Good Friday', '2027-04-14':'Ambedkar Jayanti',
    '2027-04-15':'Ram Navami', '2027-04-19':'Mahavir Jayanti', '2027-05-17':'Bakri Id',
    '2027-06-16':'Muharram', '2027-10-29':'Diwali · check Muhurat timings separately'}
# Inclusive IST dates. Only verified scheduled notices, never trading inputs.
EVENTS = [('2027-02-03','2027-02-05','RBI monetary policy meeting')]


def notices(now, inside, boundary):
    today = now.date().isoformat()
    status = 'Regular session scheduled' if inside else 'Market closed · regular session'
    when = 'Closes' if inside else 'Next scheduled open'
    lines = [f'{status} · {when} {boundary:%a %d %b, %H:%M} IST']
    if boundary.year > 2027:
        lines = ['Calendar needs updating · confirm trading hours with NSE']
    holiday = min((d for d in HOLIDAYS if d >= today),default=None)
    if holiday:
        prefix = 'Holiday today' if holiday == today else 'Next holiday'
        weekday = datetime.fromisoformat(holiday).strftime('%A')
        lines.append(f'{prefix} · {weekday}, {holiday} · {HOLIDAY_NAMES.get(holiday,"NSE cash market")}')
    for start,end,title in EVENTS:
        if today <= end and start <= (now+timedelta(days=45)).date().isoformat():
            lines.append(('Upcoming' if today<start else 'Scheduled now')+
                         f' · {title} · {start} to {end}')
    return lines


def schedule(now):
    """Regular weekday hours only. No exchange-open assertion."""
    opening = now.replace(hour=9, minute=15, second=0, microsecond=0)
    closing = opening.replace(hour=15, minute=30)
    inside = regular_day(now.date()) and opening <= now < closing
    if not inside:
        if now >= closing:
            opening += timedelta(days=1)
        while not regular_day(opening.date()):
            opening += timedelta(days=1)
    boundary = closing if inside else opening
    return dict(inside=inside, until=int(boundary.timestamp()), notices=notices(now,inside,boundary))


def index_data(symbol, result, now):
    m = result['meta']
    exchange = 'BSE' if symbol == '^BSESN' else 'NSI'
    if (m['symbol'], m['exchangeName'], m['currency']) != (symbol, exchange, 'INR'):
        raise ValueError('Wrong index')
    stamp = int(m['regularMarketTime'])
    day = datetime.fromtimestamp(stamp, IST).date()
    prev = m.get('previousClose') or m.get('chartPreviousClose')
    price = m['regularMarketPrice']
    if not positive(prev) or not positive(price) or stamp > now + 2:
        raise ValueError('Invalid quote')
    closes = result['indicators']['quote'][0]['close']
    points = [[t, round(c, 2)] for t,c in zip(result.get('timestamp') or [], closes)
              if positive(c) and t < stamp and datetime.fromtimestamp(t, IST).date() == day]
    points.append([stamp, price])
    return dict(price=price, previous=prev, stamp=stamp, points=points)


def read_symbol(symbol):
    if symbol.startswith('^'):
        url = 'https://query1.finance.yahoo.com/v8/finance/chart/'+quote(symbol)+'?interval=1m&range=1d'
        with urlopen(Request(url, headers={'User-Agent':'Mozilla/5.0'}), timeout=6) as stream:
            return index_data(symbol, json.load(stream)['chart']['result'][0], time.time())
    q = public_quote(symbol)
    if q.get('cached') or not positive(q.get('previous')):
        raise ValueError('Missing current quote')
    return {k:q[k] for k in ('price','stamp','previous')}


def collect(symbol):
    try:
        row = read_symbol(symbol)
        with lock:
            if samples.get(symbol, {}).get('stamp', 0) <= row['stamp']:
                samples[symbol] = row
                return
    except Exception:
        pass
    with lock:
        samples[symbol] = dict(samples.get(symbol, {}), failed=True)


def refresh():
    global busy, last_finish
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(collect, SYMBOLS))
    finally:
        with lock:
            last_finish = int(time.time())
            busy = False


def summarize(data, now):
    def entry(label, symbol):
        row = data.get(symbol, {})
        out = dict(name=label, **row)
        if 'stamp' in row:
            out['pct'] = round(100*(row['price']/row['previous']-1), 4)
            out['age'] = max(0, now-row['stamp'])
        return out
    indices = [entry(n,s) for n,s in BENCHMARKS.items()]
    sectors = [entry(n,s) for n,s in SECTORS.items()]
    stocks = [entry(s,s+'.NS') for s in STOCKS]
    ranked = [r for r in stocks if not r.get('failed') and r.get('age',math.inf)<=180]
    ranked.sort(key=lambda r:r['pct'], reverse=True)
    adv = [r for r in ranked if r['pct']>0]
    dec = [r for r in reversed(ranked) if r['pct']<0]
    return dict(indices=indices, sectors=sectors, total=len(stocks), advancing=len(adv),
                declining=len(dec), unchanged=len(ranked)-len(adv)-len(dec),
                gainers=adv[:5], losers=dec[:5], symbols=STOCKS,
                failures=sum(bool(v.get('failed')) for v in data.values()), loaded=len(data))


def overview():
    global busy, last_start
    now = int(time.time())
    with lock:
        if not busy and now-last_start>=60:
            busy = True
            last_start = now
            threading.Thread(target=refresh, daemon=True).start()
        data, loading, finished = samples.copy(), busy, last_finish
    report=summarize(data,now)
    return dict(report,context=market_context(report), loading=loading, finished=finished, now=now,
                schedule=schedule(datetime.fromtimestamp(now,IST)), version=VERSION,
                uptime=int(time.monotonic()-started), sources=len(SYMBOLS))


def paper_summary(state, now):
    day = str(now.date())
    rows = [r for r in state.get('journal',[]) if r['exit']['time'][:10]==day]
    priced = [r['gross'] for r in rows if r['gross'] is not None]
    active = state.get('phase')=='Open' and not state.get('live')
    value = unrealized = None
    if active and state.get('price') and state.get('checked') and state.get('fill'):
        age = (now-datetime.fromisoformat(state['checked'])).total_seconds()
        if 0 <= age <= 30 and not state.get('error'):
            qty = state['config']['quantity']
            value = round(state['price']*qty,2)
            unrealized = round((state['price']-state['fill'])*qty,2)
    return dict(closed=len(priced), unpriced=len(rows)-len(priced), gross=round(sum(priced),2),
                open=active, value=value, unrealized=unrealized)
