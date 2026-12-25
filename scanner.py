"""Owner-only NSE scan. One shared batch on demand, no broker access."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from threading import Lock, Thread
import math
import secrets
import time

from indicators import evaluate, IST
from market import regular_day, public_quote

# https://archives.nseindia.com/content/indices/ind_nifty50list.csv 2026-12-22
SYMBOLS = """ADANIENT ADANIPORTS APOLLOHOSP ASIANPAINT AXISBANK BSE BAJAJ-AUTO
BAJFINANCE BAJAJFINSV BEL BHARTIARTL CIPLA COALINDIA DRREDDY EICHERMOT ETERNAL
GRASIM HCLTECH HDFCBANK HDFCLIFE HINDALCO HINDUNILVR ICICIBANK ITC INFY INDIGO
JSWSTEEL JIOFIN KOTAKBANK LT M&M MARUTI MAXHEALTH NTPC NESTLEIND ONGC POWERGRID
RELIANCE SBILIFE SHRIRAMFIN SBIN SUNPHARMA TCS TATACONSUM TMPV TATASTEEL TECHM
TITAN TRENT ULTRACEMCO""".split()
RULES = ('ema', 'rsi', 'macd', 'vwap')


def minute(label):
    h, m = map(int, label.split(':'))
    return h * 60 + m


def analyze(q):
    dt = datetime.fromtimestamp(q['stamp'], IST)
    end = min(930, dt.hour * 60 + dt.minute)
    bars = {minute(b[0]): b for b in q['minutes'] if 555 <= minute(b[0]) < end}
    ordered = [bars[i] for i in sorted(bars)]
    one = evaluate(dict(stamp=q['stamp'], minutes=ordered))
    buckets = []
    for start in range(555, end - 4, 5):
        group = [bars[i] for i in range(start, start + 5) if i in bars]
        if len(group) == 5:
            buckets.append([group[0][0], group[0][1], max(b[2] for b in group),
                            min(b[3] for b in group), group[-1][4], sum(b[5] for b in group)])
    five = evaluate(dict(stamp=q['stamp'], minutes=buckets))
    complete = (len(buckets) >= 34 and minute(buckets[-34][0]) == end // 5 * 5 - 170
                and all(i in bars for i in range(end-34, end)))
    event, ratio = '', None
    ceiling = floor = None
    if all(i in bars for i in range(end-21, end)):
        prior, last = ordered[-21:-1], ordered[-1]
        ceiling = max(b[2] for b in prior)
        floor = min(b[3] for b in prior)
        if last[4] > ceiling:
            event = 'Breakout'
        elif last[4] < floor:
            event = 'Breakdown'
        baseline = sum(b[5] for b in prior)
        if baseline > 0:
            ratio = last[5] * 20 / baseline
    votes = [r['votes'] for r in (one, five)]
    totals = [sum(v.get(k, 0) for k in RULES) for v in votes]
    ready = complete and all(k in v for v in votes for k in RULES)
    direction = 0
    if ready and totals[0] * totals[1] > 0 and min(map(abs, totals)) >= 2:
        direction = 1 if totals[0] > 0 else -1
    strength = sum(v[k] == direction for k in RULES for v in votes) if direction else 0
    previous = q.get('previous')
    change = 100*(q['price']/previous-1) if previous and previous>0 else None
    row = dict(previous=previous, change=change, high=q.get('high'), low=q.get('low'),
               volume=q.get('volume'), ceiling=ceiling, floor=floor,
               close=ordered[-1][4] if ordered else None, price=q['price'], stamp=q['stamp'], cached=bool(q.get('cached')),
               event=event, ratio=ratio, unusual=ratio is not None and ratio >= 2,
               ready=ready, direction=direction, strength=strength,
               frames=[dict(closed=r['closed'], values=r['values'], votes=r['votes'])
                       for r in (one, five)])
    if not all(math.isfinite(x) and x >= 0 for x in [b[5] for b in ordered]):
        raise ValueError('Invalid volume')
    return row


_lock = Lock()
_rows = {}
_generation = secrets.token_hex(8)
_done = 0
_busy = False
_next = 0


def batch():
    global _busy, _next, _done
    try:
        with ThreadPoolExecutor(max_workers=3) as pool:
            jobs = {pool.submit(public_quote, s+'.NS'): s for s in SYMBOLS}
            for job in as_completed(jobs):
                symbol = jobs[job]
                try:
                    result = analyze(job.result())
                except Exception:
                    result = {}
                with _lock:
                    _done += 1
                    _rows[symbol] = dict(symbol=symbol, **result)
    finally:
        with _lock:
            _busy = False
            _next = time.monotonic() + 30


def snapshot():
    global _busy, _done, _generation
    now = int(time.time())
    dt = datetime.fromtimestamp(now, IST)
    with _lock:
        if not _busy and time.monotonic() >= _next:
            _busy = True
            _generation = secrets.token_hex(8)
            _done = 0
            Thread(target=batch, daemon=True).start()
        rows = [r.copy() for r in _rows.values()]
        busy, done, generation = _busy, _done, _generation
    for r in rows:
        r['recent'] = bool(r.get('stamp') and not r['cached'] and -2 <= now-r['stamp'] <= 30
                           and regular_day(dt.date()) and '09:15' <= dt.strftime('%H:%M') < '15:30')
        r['score'] = r.get('strength', 0) if r['recent'] else 0
    rows.sort(key=lambda r: (-r['score'], -int(r['recent']), r['symbol']))
    # A completion replaces one row. Freshness can also change between completions.
    fresh=','.join(r['symbol'] for r in rows if r['recent'])
    version=f'{generation}-{done}-{fresh}'
    return dict(now=now, done=done, busy=busy, total=len(SYMBOLS), rows=rows,version=version)
