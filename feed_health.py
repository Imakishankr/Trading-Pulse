"""Read-only data monitor. No execution routes and no broker fallback."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from statistics import median
from urllib.request import Request, urlopen
import json
import logging
import math
import os
import queue
import sqlite3
import time

from market import IST, in_session, regular_day, positive

PROBES = {'NSE:TCS': ('TCS.NS','NSI'), 'BSE:TCS': ('TCS.BO','BSE')}
latest = {'status':'Starting recorder','rows':[]}
events = queue.Queue(maxsize=5000)
stream = {'status':'Disabled','disconnects':0,'dropped':0}


def setup(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS samples(
      instrument TEXT, received INTEGER, stamp INTEGER, age INTEGER, status TEXT,
      PRIMARY KEY(instrument,received));
    CREATE TABLE IF NOT EXISTS bars(
      instrument TEXT, stamp INTEGER, o REAL,h REAL,l REAL,c REAL,v REAL,
      PRIMARY KEY(instrument,stamp));
    CREATE TABLE IF NOT EXISTS daily(
      instrument TEXT, day TEXT, raw_close REAL, adjusted_close REAL,
      PRIMARY KEY(instrument,day));
    CREATE TABLE IF NOT EXISTS actions(
      instrument TEXT, kind TEXT, event_id TEXT, stamp INTEGER, raw TEXT,
      PRIMARY KEY(instrument,kind,event_id));
    CREATE TABLE IF NOT EXISTS stream_bars(
      instrument TEXT, minute INTEGER, first REAL, high REAL, low REAL, last REAL,
      trade_time INTEGER, PRIMARY KEY(instrument,minute));
    """)


def fetch(key, interval, span):
    symbol,exchange = PROBES[key]
    url = ('https://query1.finance.yahoo.com/v8/finance/chart/'+symbol+
           '?interval='+interval+'&range='+span+'&events=div%2Csplits')
    with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=8) as source:
        data = json.load(source)['chart']['result'][0]
    check(key, data)
    return data


def check(key,data):
    meta = data['meta']
    if (meta['symbol'],meta['exchangeName'])!=PROBES[key] or meta['currency']!='INR':
        raise ValueError('Instrument mismatch')


def archive(db,key,data,now,daily=False):
    check(key,data)
    quotes = data['indicators']['quote'][0]
    adjusted = (data['indicators'].get('adjclose') or [{}])[0].get('adjclose') or []
    today = datetime.fromtimestamp(now,IST).date()
    rows = []
    for i,t in enumerate(data.get('timestamp') or []):
        dt = datetime.fromtimestamp(t,IST)
        if daily:
            close = quotes['close'][i]
            if dt.date()<today and positive(close):
                adj = adjusted[i] if i<len(adjusted) else None
                rows.append((key,str(dt.date()),close,adj if positive(adj) else None))
        elif (t%60==0 and t+60<=now and in_session(dt) and
              (dt.date()<today or t+60<=data['meta']['regularMarketTime'])):
            o,h,l,c,v = [quotes[k][i] for k in ('open','high','low','close','volume')]
            if (all(positive(x) for x in (o,h,l,c)) and l<=min(o,c)<=max(o,c)<=h
                    and isinstance(v,(int,float)) and math.isfinite(v) and v>=0):
                rows.append((key,t,o,h,l,c,v))
    with db:
        if not daily:
            db.executemany('INSERT OR IGNORE INTO bars VALUES(?,?,?,?,?,?,?)',rows)
            return
        db.executemany('INSERT OR REPLACE INTO daily VALUES(?,?,?,?)',rows)
        for kind,entries in (data.get('events') or {}).items():
            for ident,event in entries.items():
                db.execute('INSERT OR REPLACE INTO actions VALUES(?,?,?,?,?)',
                           (key,kind,ident,event['date'],json.dumps(event,allow_nan=False)))


def sample(db,key,data,now):
    stamp = age = None
    status = 'unavailable'
    if data is not None:
        check(key,data)
        meta = data['meta']
        stamp = int(meta['regularMarketTime'])
        age = now-stamp
        last = db.execute('SELECT stamp FROM samples WHERE instrument=? AND status=? ORDER BY received DESC LIMIT 1',
                          (key,'fresh')).fetchone()
        if not positive(meta.get('regularMarketPrice')) or age < -2:
            status = 'invalid'
        elif last and stamp<last[0]:
            status = 'reordered'
        elif age>30:
            status = 'stale'
        else:
            status = 'fresh'
        if status in ('fresh','stale'):
            archive(db,key,data,now)
    with db:
        db.execute('INSERT OR IGNORE INTO samples VALUES(?,?,?,?,?)',(key,now,stamp,age,status))
    return status


def bounds(day):
    return int(datetime(day.year,day.month,day.day,9,15,tzinfo=IST).timestamp())


def report(db,key,now):
    today = datetime.fromtimestamp(now,IST).date()
    day = today
    if now<bounds(day):
        day -= timedelta(days=1)
    while not regular_day(day):
        day -= timedelta(days=1)
    start = bounds(day)
    minutes = min(375,max(0,(now-start)//60))
    end = start+375*60
    rows = db.execute('SELECT received,age,status FROM samples WHERE instrument=? AND received>=? AND received<? ORDER BY received',
                      (key,start,end)).fetchall()
    ages = sorted(max(0,a) for _,a,status in rows if status in ('fresh','stale'))
    bars = db.execute('SELECT count(*) FROM bars WHERE instrument=? AND stamp>=? AND stamp<?',
                      (key,start,start+minutes*60)).fetchone()[0]
    first = bounds(today-timedelta(days=365))
    counts = [db.execute('SELECT count(*) FROM '+table+' WHERE instrument=? AND stamp>=? AND stamp<?',
                         (key,first,bounds(today))).fetchone()[0] for table in ('bars','actions')]
    daily = db.execute('SELECT count(*),count(adjusted_close) FROM daily WHERE instrument=? AND day>=? AND day<?',
                       (key,str(today-timedelta(days=365)),str(today))).fetchone()
    slots = len({(t-start)//30 for t,_,_ in rows})
    stream_count,stream_last=db.execute('SELECT count(*),max(trade_time) FROM stream_bars WHERE instrument=? AND minute>=? AND minute<?',
                                        (key,start,end)).fetchone()
    return dict(fresh=sum(s=='fresh' for _,_,s in rows),streamBars=stream_count,streamLast=stream_last,instrument=key,day=str(day),slots=slots,full=slots==750 and now>=end,
                median=median(ages) if ages else None,p95=ages[math.ceil(.95*len(ages))-1] if ages else None,
                stale=sum(s=='stale' for _,_,s in rows), errors=sum(s not in ('fresh','stale') for _,_,s in rows),
                failures=sum(s=='unavailable' and (i==0 or rows[i-1][2]!='unavailable') for i,(_,_,s) in enumerate(rows)),
                missing=minutes-bars,expected=minutes,minuteBars=counts[0],actions=counts[1],
                raw=daily[0],adjusted=daily[1],last=rows[-1][2] if rows else 'No samples',
                sampled=rows[-1][0] if rows else None)


def stream_tick(db,key,tick,tokens,now):
    """A separate sampled price series. Do not infer volume or trades within one second."""
    if key not in PROBES or key not in tokens or tick.get('instrument_token')!=tokens[key]:
        return False
    price = tick.get('last_price')
    dt = tick.get('last_trade_time')
    if not isinstance(dt,datetime) or not positive(price):
        return False
    stamp = int(dt.timestamp())
    if not -2<=now-stamp<=30 or not in_session(datetime.fromtimestamp(stamp,IST)):
        return False
    previous = db.execute('SELECT trade_time FROM stream_bars WHERE instrument=? ORDER BY minute DESC LIMIT 1',
                          (key,)).fetchone()
    if previous and stamp<=previous[0]:
        return False
    with db:
        db.execute("""INSERT INTO stream_bars VALUES(?,?,?,?,?,?,?)
        ON CONFLICT(instrument,minute) DO UPDATE SET high=max(high,excluded.high),
        low=min(low,excluded.low),last=excluded.last,trade_time=excluded.trade_time""",
                   (key,stamp//60*60,price,price,price,price,stamp))
    return True


def start_stream():
    if os.getenv('PULSE_KITE_MONITOR')!='1':
        return None
    from kiteconnect import KiteConnect,KiteTicker
    api = KiteConnect(api_key=os.environ['KITE_KEY'],access_token=os.environ['KITE_TOKEN'])
    if api.profile()['user_id']!=os.environ['KITE_USER']:
        raise ValueError('Account mismatch')
    tokens = {}
    for key in PROBES:
        exchange,symbol=key.split(':')
        matches = [x['instrument_token'] for x in api.instruments(exchange)
                   if x['exchange']==x['segment']==exchange and x['tradingsymbol']==symbol and x['instrument_type']=='EQ']
        if len(matches)!=1:
            raise ValueError('Token mismatch')
        tokens[key]=matches[0]
    reverse={v:k for k,v in tokens.items()}
    if len(reverse)!=len(tokens):
        raise ValueError('Duplicate token')
    ws=KiteTicker(os.environ['KITE_KEY'],os.environ['KITE_TOKEN'])
    def connected(client,response):
        client.subscribe(list(reverse))
        client.set_mode(client.MODE_FULL,list(reverse))
        stream['status']='Connected'
    def closed(client,code,reason):
        stream['disconnects']+=1
        stream['status']='Disconnected'
    def received(client,ticks):
        for tick in ticks:
            key=reverse.get(tick.get('instrument_token'))
            if key:
                try:
                    events.put_nowait((key,tick,tokens,int(time.time())))
                except queue.Full:
                    stream['dropped']+=1
    ws.on_connect,ws.on_close,ws.on_ticks=connected,closed,received
    stream['status']='Connecting'
    ws.connect(threaded=True)
    return ws


def run(folder):
    global latest
    try:
        socket = start_stream()
    except Exception:
        stream['status']='Unavailable · check entitlement and session'
    while True:
        try:
            with closing(sqlite3.connect(Path(folder)/'feed-health.sqlite3')) as db, ThreadPoolExecutor(2) as pool:
                setup(db)
                loaded, retry = {}, {}
                slot = None
                previous_day = None
                previous = {}
                while True:
                    now=int(time.time())
                    dt=datetime.fromtimestamp(now,IST)
                    if slot!=now//30:
                        slot=now//30
                        if in_session(dt):
                            jobs={k:pool.submit(fetch,k,'1m','1d') for k in PROBES}
                            for k,job in jobs.items():
                                try:
                                    sample(db,k,job.result(),int(time.time()))
                                except Exception:
                                    sample(db,k,None,int(time.time()))
                        if not in_session(dt):
                            for k in PROBES:
                                for interval,span in [('1m','5d'),('1d','1y')]:
                                    period=(dt.date(),dt.hour>=16)
                                    if loaded.get((k,interval))==period or retry.get((k,interval),0)>now:
                                        continue
                                    try:
                                        archive(db,k,fetch(k,interval,span),now,interval=='1d')
                                        loaded[k,interval]=period
                                        retry.pop((k,interval),None)
                                    except Exception:
                                        retry[k,interval]=now+1800
                        if in_session(dt) and previous_day!=dt.date():
                            prior=bounds(dt.date())-1
                            previous={k:report(db,k,prior) for k in PROBES}
                            previous_day=dt.date()
                        latest=dict(prior=previous if in_session(dt) else {},status='Recording' if in_session(dt) else 'Outside regular session',
                                    now=now,retries=len(retry),stream=dict(stream),rows=[report(db,k,now) for k in PROBES])
                    try:
                        event=events.get(timeout=1)
                    except queue.Empty:
                        continue
                    if not stream_tick(db,*event):
                        stream['dropped']+=1
        except Exception:
            logging.exception('Feed health recorder paused')
            latest=dict(status='Recorder unavailable',rows=[])
            time.sleep(30)
