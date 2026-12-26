"""Shared NSE scan and paper outcome observer. No broker access."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from functools import lru_cache
from contextlib import closing
from threading import Lock, Thread
import math
import secrets
import sqlite3
import logging
import tracker
import news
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


@lru_cache(maxsize=512)
def minute(label):
    h, m = map(int, label.split(':'))
    return h * 60 + m


def momentum(row, bars, end, one):
    """Paper scenarios only. Compare completed closes, then veto on quote drift."""
    wait = dict(side='WAIT', reason='Need 21 consecutive closed minutes')
    window = [bars.get(i) for i in range(end-21, end)]
    if not all(window):
        return wait
    if any(not all(math.isfinite(x) and x > 0 for x in b[1:6])
           or not b[3] <= min(b[1], b[4]) <= max(b[1], b[4]) <= b[2]
           for b in window):
        return dict(wait, reason='Missing volume or invalid candle')
    price, close = row['price'], row['close']
    atr = one.get('atr')
    if not atr or not math.isfinite(atr) or atr <= 0 or not math.isfinite(price) or price <= 0:
        return dict(wait, reason='Price or volatility unavailable')
    move = close - window[-4][4]
    speed = abs(move) / atr
    wait.update(move=round(100*move/window[-4][4], 3), speed=round(speed, 3), atr=atr)
    sign = 1 if move > 0 else -1
    level = row['ceiling'] if sign > 0 else row['floor']
    if speed < 1.5:
        return dict(wait, reason='3-minute move below 1.5 ATR')
    if sign*(close-level) <= 0:
        return dict(wait, reason='No close beyond the 20-minute range')
    if row['ratio'] < 2:
        return dict(wait, reason='Volume below 2× the prior average')
    if sum(sign*(b[4]-a[4]) > 0 for a,b in zip(window[-4:],window[-3:])) < 2:
        return dict(wait, reason='Isolated spike · need two supporting closes in three')
    if any(one['votes'].get(k) != sign for k in ('ema', 'vwap')):
        return dict(wait, reason='EMA and VWAP do not confirm')
    if end >= 725 and not row['ready']:
        return dict(wait, reason='Longer scan missing candles or volume')
    if row['ready'] and row['direction'] != sign:
        return dict(wait, reason='Longer scan does not confirm')
    if sign*(price-level) <= 0 or abs(price-close) > atr*.5:
        return dict(wait, reason='Quote reversed or moved too far')
    # Stop beyond the broken level, with at least one ATR of room.
    risk = max(atr, sign*(close-level) + .25*atr)
    entry = round(close, 2)
    risk = math.ceil(risk*100-1e-9)/100
    stop = round(entry-sign*risk, 2)
    target = round(entry+2*(entry-stop), 2)
    if risk > 2*atr or min(entry, stop, target) <= 0 or entry == stop:
        return dict(wait, reason='Excessive extension or invalid risk levels')
    return dict(wait, side='BUY' if sign > 0 else 'SELL',
                reason=row['event']+' · 2× volume or more · EMA and VWAP agree',
                entry=entry, stop=stop, target=target, risk=round(abs(entry-stop), 2))


def analyze(q):
    dt = datetime.fromtimestamp(q['stamp'], IST)
    end = min(930, dt.hour * 60 + dt.minute)
    bars = {t: b for b in q['minutes'] if 555 <= (t := minute(b[0])) < end}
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
    row['mover'] = momentum(row, bars, end, one)
    return row


_lock = Lock()
_rows = {}
_generation = secrets.token_hex(8)
_done = 0
_busy = False
_next = 0
_ledger = None
_report = None
_serial = 0


def session(now):
    dt = datetime.fromtimestamp(now, IST)
    return regular_day(dt.date()) and 555 <= dt.hour*60+dt.minute < 930


def fresh(r, now):
    return bool(r.get('stamp') and not r['cached'] and 0 <= now-r['stamp'] <= 30
                and now//60 == r['stamp']//60)


def publish(db, now, model=None):
    global _report, _serial
    with db:
        tracker.expire(db, now)
        data = tracker.report(db)
        data['model'] = model or tracker.learn(db,now)
        data['comparison'] = tracker.comparison(db)
    with _lock:
        _report = dict(data, updated=now)
        _serial += 1


def unavailable():
    global _report, _serial
    logging.exception('Paper outcome ledger unavailable')
    with _lock:
        _report = None
        _serial += 1


def start_tracker(folder):
    global _ledger
    _ledger = folder/'outcomes.sqlite3'
    def observe():
        while True:
            try:
                if _report is None:
                    tracker.initialize(_ledger)
                    with closing(sqlite3.connect(_ledger)) as db:
                        publish(db, int(time.time()))
                now = int(time.time())
                dt = datetime.fromtimestamp(now, IST)
                clock = tracker.local_minute(now)
                pending = (_report or {}).get('stats',{}).get('All',{}).get('Pending',0)
                if regular_day(dt.date()) and (576 <= clock < 930 or pending and 930 <= clock < 960):
                    snapshot()
                elif pending and clock >= 960 and not _busy:
                    with closing(sqlite3.connect(_ledger)) as db:
                        publish(db, now)
            except Exception:
                unavailable()
            time.sleep(5)
    Thread(target=observe, daemon=True).start()


def batch():
    global _busy, _next, _done
    db = None
    try:
        if _ledger is not None:
            db = sqlite3.connect(_ledger)
            with db:
                tracker.expire(db, int(time.time()))
                model = tracker.learn(db,int(time.time()))
        with ThreadPoolExecutor(max_workers=3) as pool:
            jobs = {pool.submit(public_quote, s+'.NS'): s for s in SYMBOLS}
            for job in as_completed(jobs):
                symbol = jobs[job]
                try:
                    quote = job.result()
                    result = analyze(quote)
                except Exception:
                    result = {}
                if db is not None and result:
                    now = int(time.time())
                    try:
                        with db:
                            tracker.settle(db, symbol, quote, now)
                            if not session(now) or not fresh(result,now):
                                result['mover'] = dict(side='WAIT',reason='Need a fresh quote in the current minute')
                            elif result['mover']['side'] != 'WAIT':
                                events,tones,_ = news.index(now)
                                result['mover'] = tracker.screen(db,symbol,result['mover'],now,model,
                                    events.get('*') or events.get(symbol,''),tones.get(symbol))
                    except Exception:
                        result['mover'] = dict(side='WAIT',reason='Tracking unavailable')
                        unavailable()
                with _lock:
                    _done += 1
                    _rows[symbol] = dict(symbol=symbol, **result)
        if db is not None:
            publish(db, int(time.time()),model)
    except Exception:
        unavailable()
    finally:
        if db is not None:
            db.close()
        with _lock:
            _busy = False
            _next = time.monotonic() + 30


def snapshot():
    global _busy, _done, _generation
    now = int(time.time())
    trading = session(now)
    with _lock:
        if not _busy and time.monotonic() >= _next:
            _busy = True
            _generation = secrets.token_hex(8)
            _done = 0
            Thread(target=batch, daemon=True).start()
        rows = [r.copy() for r in _rows.values()]
        busy, done, generation = _busy, _done, _generation
        report, serial = _report, _serial
    events,tones,revision = news.index(now)
    for r in rows:
        r['sentiment'] = tones.get(r['symbol'],news.NO_NEWS)
        r['recent'] = bool(trading and r.get('stamp') and not r['cached'] and 0 <= now-r['stamp'] <= 30)
        r['score'] = r.get('strength', 0) if r['recent'] else 0
        if not r['recent'] or now//60 != r['stamp']//60:
            r['mover'] = dict(side='WAIT', reason='Need a fresh quote in the current minute')
        elif r.get('mover',{}).get('side') in ('BUY','SELL'):
            # A new filing may arrive between scans. Preserve the first ledger decision.
            event = events.get('*') or events.get(r['symbol'])
            if event:
                r['mover'] = dict(side='WAIT',withheld=True,reason='News · '+event+' · 30-minute event risk window')
            elif news.conflict(r['mover']['side'],r['sentiment']):
                r['mover'] = dict(side='WAIT',withheld=True,reason='New filing sentiment conflicts with '+r['mover']['side'])
    rows.sort(key=lambda r: (-r['score'], -int(r['recent']), r['symbol']))
    # A completion replaces one row. Freshness can also change between completions.
    fresh=','.join(r['symbol'] for r in rows if r['recent'])
    version=f'{generation}-{done}-{now//60}-{fresh}-{serial}-{revision}'
    return dict(now=now, done=done, busy=busy, total=len(SYMBOLS), rows=rows,version=version,tracker=report)
