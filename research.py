"""Pulse research only. Never imports an order client or reads account state."""
from collections import Counter, defaultdict
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from statistics import mean
import json
import logging
import math
import sqlite3
import time

from market import regular_day, IST, public_quote
from scanner import SYMBOLS, analyze, minute

VERSION = 'R1'
GROUPS = {
    'Banks': 'AXISBANK HDFCBANK ICICIBANK KOTAKBANK SBIN',
    'Finance': 'BAJFINANCE BAJAJFINSV BSE HDFCLIFE JIOFIN SBILIFE SHRIRAMFIN',
    'Technology': 'HCLTECH INFY TCS TECHM',
    'Auto': 'BAJAJ-AUTO EICHERMOT M&M MARUTI TMPV',
    'Health': 'APOLLOHOSP CIPLA DRREDDY MAXHEALTH SUNPHARMA',
    'Metals': 'HINDALCO JSWSTEEL TATASTEEL',
    'Consumer': 'HINDUNILVR ITC NESTLEIND TATACONSUM TITAN TRENT ASIANPAINT',
    'Energy': 'NTPC ONGC POWERGRID RELIANCE COALINDIA',
    'Industrials': 'ADANIENT BEL GRASIM LT ULTRACEMCO',
    'Transport': 'ADANIPORTS INDIGO',
    'Communication': 'BHARTIARTL ETERNAL',
}
GROUP = {s: name for name, symbols in GROUPS.items() for s in symbols.split()}
latest = {'status': 'Waiting for the first checkpoint', 'picks': [], 'records': []}


def change(last, first):
    return 100 * (last / first - 1)


def completed(q, at):
    stamp = datetime.fromtimestamp(q['stamp'], IST)
    if stamp.date() != at.date() or q.get('cached') or stamp < at:
        return None
    end = at.hour * 60 + at.minute
    bars = {minute(b[0]): b for b in q['minutes'] if 555 <= minute(b[0]) < end}
    if any(i not in bars for i in range(555, end)):
        return None
    ordered = [bars[i] for i in sorted(bars)]
    if len(ordered) < 170:
        return None
    if any(not all(math.isfinite(x) for x in b[1:]) or b[5] < 0 or
           not 0 < b[3] <= min(b[1], b[4]) <= max(b[1], b[4]) <= b[2] for b in ordered):
        return None
    price = ordered[-1][4]
    report = analyze(dict(minutes=ordered, price=price, stamp=at.timestamp()))
    if not report['ready']:
        return None
    prior = ordered[-61:-1]
    return dict(stamp=q['stamp'], price=price, moves=[change(price, ordered[-w][1]) for w in (5,15,60)],
                session=change(price, ordered[0][1]), volume=report['ratio'],
                votes=report['strength'] if report['direction']==1 else 0,
                support=min(b[3] for b in prior), resistance=max(b[2] for b in prior))


def daily_move(bars, at):
    past = [b for b in bars if b[0] < at.date().isoformat()]
    if len(past)<21 or (at.date()-datetime.fromisoformat(past[-1][0]).date()).days>5:
        return None
    return change(past[-1][4], past[-21][4])


def decide(features, daily, now):
    rows = {s:r for s,r in features.items() if r and -2 <= now-r['stamp'] <= 30}
    reasons = Counter()
    reasons['Missing, stale or incomplete'] = len(features)-len(rows)
    breadth = sum(r['session']>0 for r in rows.values()) / len(rows) if rows else 0
    regime = ('Insufficient coverage' if len(rows)<20 else 'Rising' if breadth>=.60
              else 'Falling' if breadth<=.40 else 'Mixed')
    market = mean(r['session'] for r in rows.values()) if rows else 0
    picks = []
    for s,r in rows.items():
        peers = [v['session'] for k,v in rows.items() if k!=s and GROUP[k]==GROUP[s]]
        edge = mean(peers)-market if peers else None
        daily20 = daily.get(s)
        if regime!='Rising': why='Market filter'
        elif daily20 is None: why='Daily history unavailable'
        elif daily20<=0 or min(r['moves'])<=0: why='Timeframes disagree'
        elif edge is None or edge<=0: why='Weak or missing peers'
        elif r['votes']<6: why='Insufficient votes'
        elif r['volume'] is None or r['volume']<1.5: why='Low relative volume'
        elif r['price']<=r['resistance']: why='Below breakout'
        else:
            picks.append(dict(r, symbol=s, group=GROUP[s], spread=edge, daily=daily20))
            continue
        reasons[why]+=1
    picks.sort(key=lambda r:(-r['votes'],-r['volume'],r['symbol']))
    return dict(regime=regime, ready=len(rows), breadth=breadth, picks=picks, reasons=dict(reasons))


def setup(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS checks(
      version TEXT, checkpoint INTEGER, payload TEXT, PRIMARY KEY(version,checkpoint));
    CREATE TABLE IF NOT EXISTS signals(
      version TEXT, symbol TEXT, day TEXT, checkpoint INTEGER, evidence TEXT,
      state TEXT DEFAULT 'pending', buy REAL, sell REAL,
      PRIMARY KEY(version,symbol,day));
    """)


def record(db, at, report):
    t = int(at.timestamp())
    with db:
        inserted = db.execute('INSERT OR IGNORE INTO checks VALUES(?,?,?)',
                              (VERSION,t,json.dumps(report,allow_nan=False)))
        if not inserted.rowcount:
            return
        for item in report['picks']:
            db.execute('INSERT OR IGNORE INTO signals(version,symbol,day,checkpoint,evidence) VALUES(?,?,?,?,?)',
                       (VERSION,item['symbol'],str(at.date()),t,json.dumps(item,allow_nan=False)))


def resolve(db, now, fetch):
    pending = db.execute("SELECT symbol,checkpoint,day FROM signals WHERE version=? AND state='pending' AND checkpoint<=?",
                         (VERSION,now-32*60)).fetchall()
    for symbol,t,day in pending:
        prices = None
        if str(datetime.fromtimestamp(now,IST).date())==day:
            try:
                q = fetch(symbol+'.NS')
                if (not q.get('cached') and t+32*60<=q['stamp']<=now+2
                        and str(datetime.fromtimestamp(q['stamp'],IST).date())==day):
                    opens = {b[0]:b[1] for b in q['minutes']}
                    prices = [opens[datetime.fromtimestamp(t+i*60,IST).strftime('%H:%M')] for i in (1,31)]
                    if not all(math.isfinite(x) and x>0 for x in prices):
                        prices = None
            except Exception:
                prices = None
        if prices or now>=t+3600:
            with db:
                db.execute("UPDATE signals SET state=?,buy=?,sell=? WHERE version=? AND symbol=? AND day=? AND state='pending'",
                           ('priced' if prices else 'unpriced',*(prices or (None,None)),VERSION,symbol,day))


def performance(pairs, bps):
    rate = bps/10000
    returns = [change(sell*(1-rate),buy*(1+rate)) for buy,sell in pairs]
    gains = [x for x in returns if x>0]
    losses = [x for x in returns if x<0]
    return dict(n=len(returns), wins=len(gains), avg=mean(returns) if returns else None,
                gain=mean(gains) if gains else None, loss=mean(losses) if losses else None,
                factor=sum(gains)/-sum(losses) if losses else None)


def summary(db):
    rows = db.execute('SELECT symbol,checkpoint,state,buy,sell FROM signals WHERE version=? ORDER BY checkpoint DESC,symbol',
                      (VERSION,)).fetchall()
    daily = defaultdict(list)
    for _,stamp,state,buy,sell in rows:
        if state=='priced':
            daily[str(datetime.fromtimestamp(stamp,IST).date())].append((buy,sell))
    checks = db.execute('SELECT count(*) FROM checks WHERE version=?',(VERSION,)).fetchone()[0]
    return dict(serial=str(time.time_ns()),version=VERSION, checks=checks, sessions=len(daily), states=dict(Counter(r[2] for r in rows)),
                records=rows[:10], grouped=[daily[d] for d in sorted(daily)])


def safe(fn, arg):
    try:
        return fn(arg)
    except Exception:
        return None


def collect(symbol, at):
    return completed(public_quote(symbol+'.NS'),at)


def run(folder):
    global latest
    from app import fetch
    cache = {}
    last = None
    last_resolution = -1
    while True:
        try:
            with closing(sqlite3.connect(Path(folder)/'research.sqlite3')) as db:
                setup(db)
                latest = dict(summary(db), status='Waiting for 12:05–14:30 IST checkpoints',picks=[])
                saved = db.execute('SELECT checkpoint,payload FROM checks WHERE version=? ORDER BY checkpoint DESC LIMIT 1',
                                   (VERSION,)).fetchone()
                if saved:
                    last = datetime.fromtimestamp(saved[0],IST)
                    latest = dict(json.loads(saved[1]),**summary(db),status='Checkpoint',stamp=saved[0])
                else:
                    last = None
                while True:
                    now = datetime.now(IST)
                    at = now.replace(minute=now.minute//5*5,second=0,microsecond=0)
                    age = (now-at).total_seconds()
                    session = regular_day(at.date()) and '12:05'<=at.strftime('%H:%M')<='14:30'
                    if regular_day(now.date()) and '11:50'<=now.strftime('%H:%M')<'14:31' and cache.get('day')!=now.date():
                        def daily(s):
                            return daily_move(fetch(s+'.NS')['bars'],at)
                        with ThreadPoolExecutor(3) as pool:
                            cache = dict(zip(SYMBOLS,pool.map(lambda s:safe(daily,s),SYMBOLS)))
                        cache['day']=now.date()
                        continue
                    if session and at!=last and 20<=age<45:
                        last = at
                        with ThreadPoolExecutor(3) as pool:
                            features = dict(zip(SYMBOLS,pool.map(lambda s:safe(lambda x:collect(x,at),s),SYMBOLS)))
                        checked = time.time()
                        report = decide(features,cache,checked)
                        if checked>=at.timestamp()+60:
                            report.update(picks=[],regime='Late batch',reasons={'Late batch':len(SYMBOLS)})
                        prior = {x[0] for x in db.execute('SELECT symbol FROM signals WHERE version=? AND day=?',
                                                          (VERSION,str(at.date())))}
                        for pick in report['picks']:
                            pick['repeat'] = pick['symbol'] in prior
                        record(db,at,report)
                        latest = dict(report,**summary(db),status='Checkpoint',stamp=int(at.timestamp()))
                    if int(time.time())//60!=last_resolution and db.execute("SELECT 1 FROM signals WHERE state='pending' AND version=? AND checkpoint<=?",
                                  (VERSION,time.time()-1920)).fetchone():
                        last_resolution = int(time.time())//60
                        resolve(db,time.time(),public_quote)
                        latest = dict(latest,**summary(db))
                    time.sleep(5)
        except Exception:
            logging.exception('Research observer paused')
            latest = dict(serial=str(time.time_ns()),status='Observer unavailable', picks=[],records=[])
            time.sleep(60)
