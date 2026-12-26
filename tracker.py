"""Forward-only paper outcomes for scanner signals. Prices are integer paise."""
from contextlib import closing
import math
import sqlite3
from news import NO_NEWS, conflict

SCHEMA = """
CREATE TABLE IF NOT EXISTS signals(
 symbol TEXT, side TEXT, minute INTEGER, seen INTEGER, reference INTEGER,
 stop INTEGER, target INTEGER, state TEXT, entry INTEGER, exit INTEGER,
 cursor INTEGER, gross INTEGER, cost INTEGER, net INTEGER,
 PRIMARY KEY(symbol,side,minute));
CREATE INDEX IF NOT EXISTS pending ON signals(state,symbol);
CREATE INDEX IF NOT EXISTS timeline ON signals(minute DESC);
CREATE TABLE IF NOT EXISTS decisions(
 symbol TEXT, side TEXT, minute INTEGER, decision TEXT, samples INTEGER,
 wins INTEGER, days INTEGER, mean_bps REAL, PRIMARY KEY(symbol,side,minute));
CREATE TABLE IF NOT EXISTS tones(
 symbol TEXT, side TEXT, minute INTEGER, label TEXT, official INTEGER,
 PRIMARY KEY(symbol,side,minute));
"""


def initialize(path):
    with closing(sqlite3.connect(path)) as db:
        db.executescript(SCHEMA)


def local_minute(stamp):
    return (stamp // 60 + 330) % 1440


def cohort(side, stamp):
    return side + (' early' if local_minute(stamp) < 725 else ' late')


def learn(db, now):
    """Only prior dates. One observation per symbol, direction, period and day."""
    today = now//60 - local_minute(now)
    groups = {s+' '+p: {} for s in ('BUY','SELL') for p in ('early','late')}
    for symbol,side,minute,entry,net in db.execute("""
        SELECT symbol,side,minute,entry,net FROM signals
        WHERE minute>=? AND minute<? ORDER BY minute,symbol""",(today-90*1440,today)):
        day = (minute+330)//1440
        value = 10000*net/entry if entry and net is not None else None
        groups[cohort(side,minute*60)].setdefault((day,symbol),value)
    result = {}
    for key,group in groups.items():
        priced = [(day,v) for (day,_),v in group.items() if v is not None]
        days = sorted({day for day,_ in priced})
        n = len(priced)
        wins = sum(v>0 for _,v in priced)
        avg = sum(v for _,v in priced)/n if n else None
        decision = 'Learning'
        if n>=60 and len(days)>=10 and n>=.8*len(group):
            # Wilson upper bound is a conservative screen, not a forecast.
            p, z = wins/n, 1.96
            upper = (p+z*z/(2*n)+z*math.sqrt((p*(1-p)+z*z/(4*n))/n))/(1+z*z/n)
            mid = days[len(days)//2]
            losses = all(sum(v for d,v in priced if (d<mid)==first)<0
                         for first in (True,False))
            decision = 'Withheld' if upper<.5 and losses else 'Pass'
        result[key] = dict(decision=decision,samples=n,wins=wins,days=len(days),
                           total=len(group),mean=round(avg,2) if n else None)
    return result


def screen(db, symbol, mover, now, model, event='', tone=None):
    # Keep the raw forecast for counterfactual scoring, even if withheld.
    record(db,symbol,mover,now)
    key = cohort(mover['side'],now)
    rule = model[key]
    identity = symbol,mover['side'],now//60
    tone = tone or NO_NEWS
    decision = rule['decision']
    if event:
        decision='News · '+event
    elif decision!='Withheld' and conflict(mover['side'],tone):
        decision='Sentiment · '+tone['label']
    db.execute('INSERT OR IGNORE INTO tones VALUES (?,?,?,?,?)',
               (*identity,tone['label'],int(tone['official'])))
    db.execute('INSERT OR IGNORE INTO decisions VALUES (?,?,?,?,?,?,?,?)',
               (*identity,decision,rule['samples'],rule['wins'],rule['days'],rule['mean']))
    decision,n,wins = db.execute("""SELECT decision,samples,wins FROM decisions
        WHERE symbol=? AND side=? AND minute=?""",identity).fetchone()
    if decision.startswith('News · ') or event:
        label = decision if decision.startswith('News · ') else 'News · '+event
        return dict(side='WAIT',withheld=True,reason=label+' · 30-minute event risk window')
    if decision=='Withheld':
        return dict(side='WAIT', withheld=True, reason=f'{key} withheld · {wins}/{n} prior net wins and losses in both periods')
    if decision.startswith('Sentiment · ') or conflict(mover['side'],tone):
        label=decision if decision.startswith('Sentiment · ') else 'Sentiment · '+tone['label']
        return dict(side='WAIT',withheld=True,reason=label+' filing conflicts with '+mover['side'])
    return mover


def comparison(db):
    return [dict(side=side,group=group,total=count,priced=priced,wins=wins or 0,net=net)
            for side,group,count,priced,wins,net in db.execute("""
        SELECT side, CASE WHEN decision LIKE 'News · %' THEN 'News hold'
        WHEN decision LIKE 'Sentiment · %' THEN 'Sentiment hold'
        WHEN decision='Withheld' THEN 'Withheld' ELSE 'Shown' END,
        count(*),count(net),sum(net>0),sum(net) FROM decisions
        JOIN signals USING(symbol,side,minute) GROUP BY 1,2 ORDER BY 1,2""")]


def record(db, symbol, mover, now):
    """One immutable forecast per symbol, direction and observed minute."""
    minute = now // 60
    state = 'Pending' if local_minute(now) < 928 else 'Too late'
    db.execute("""INSERT OR IGNORE INTO signals
        (symbol,side,minute,seen,reference,stop,target,state,cursor)
        VALUES(?,?,?,?,?,?,?,?,?)""",
        (symbol, mover['side'], minute, now, *(round(mover[k]*100)
         for k in ('entry','stop','target')), state, minute+1))


def outcome(side, stop, target, entry, bar, last):
    op, high, low, close = bar
    buy = side == 'BUY'
    if entry is None:
        if not min(stop,target) < op < max(stop,target):
            return 'No fill', None, None
        entry = op
    # An opening gap has known ordering. Never improve a limit target.
    if (op <= stop if buy else op >= stop):
        return 'Stop', entry, op
    if (op >= target if buy else op <= target):
        return 'Target', entry, target
    hit_stop = low <= stop if buy else high >= stop
    hit_target = high >= target if buy else low <= target
    if hit_stop and hit_target:
        return 'Ambiguous', entry, None
    if hit_stop:
        return 'Stop', entry, stop
    if hit_target:
        return 'Target', entry, target
    return ('Timed', entry, close) if last else ('Pending', entry, None)


def settle(db, symbol, quote, now):
    if quote.get('cached') or quote['stamp'] > now+2:
        return
    pending = db.execute("""SELECT rowid,side,minute,stop,target,entry,cursor FROM signals
        WHERE state='Pending' AND symbol=?""", (symbol,)).fetchall()
    if not pending:
        return
    stamp = int(quote['stamp'])
    day = stamp//60 - local_minute(stamp)
    end = min(stamp//60, now//60, day+930)
    bars = {b[0]: b for b in quote['minutes']}
    for rowid,side,start,stop,target,entry,cursor in pending:
        if start < day or cursor >= end:
            continue
        limit = min(start+15, day+929)
        state, price = 'Pending', None
        old = cursor
        while cursor < end and cursor <= limit:
            hh,mm = divmod(cursor-day,60)
            b = bars.get(f'{hh:02}:{mm:02}')
            if not b or len(b)<6 or not all(math.isfinite(x) and x>0 for x in b[1:6]):
                break
            op,high,low,close = [round(x*100) for x in b[1:5]]
            if not 0 < low <= min(op,close) <= max(op,close) <= high:
                break
            state,entry,price = outcome(side,stop,target,entry,(op,high,low,close),cursor==limit)
            cursor += 1
            if state != 'Pending':
                break
        if cursor == old:
            continue
        gross = cost = net = None
        if price is not None:
            gross = (price-entry)*(1 if side=='BUY' else -1)
            cost = ((entry+price)*5+5000)//10000
            net = gross-cost
        db.execute("""UPDATE signals SET state=?,entry=?,exit=?,cursor=?,gross=?,cost=?,net=?
            WHERE rowid=?""",(state,entry,price,cursor,gross,cost,net,rowid))


def expire(db, now):
    # Allow late bars to arrive, but never settle across sessions.
    db.execute("""UPDATE signals SET state='Missing' WHERE state='Pending'
        AND (minute+46<=? OR (minute+330)/1440 < (?+330)/1440
        OR ((?+330)%1440>=960 AND (minute+330)%1440<930))""",
        (now//60,now//60,now//60))


def report(db):
    stats = {}
    for side,state,n,wins,gross,cost,net in db.execute("""SELECT side,state,count(*),
            sum(net>0),sum(gross),sum(cost),sum(net) FROM signals GROUP BY side,state"""):
        for key in ('All',side):
            item = stats.setdefault(key,dict(total=0,priced=0,wins=0,gross=0,cost=0,net=0))
            item[state] = item.get(state,0)+n
            item['total'] += n
            if net is not None:
                item['priced'] += n
                item['wins'] += wins
                item['gross'] += gross
                item['cost'] += cost
                item['net'] += net
    records = db.execute("""SELECT symbol,side,seen,state,reference,stop,target,entry,exit,net,
        CASE WHEN exit IS NOT NULL OR state='Ambiguous' THEN (cursor-1)*60 END,label,decision
        FROM signals LEFT JOIN decisions USING(symbol,side,minute)
        LEFT JOIN tones USING(symbol,side,minute)
        ORDER BY minute DESC,seen DESC,symbol,side LIMIT 100""").fetchall()
    return dict(stats=stats,records=records)
