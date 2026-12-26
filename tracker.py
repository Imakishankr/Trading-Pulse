"""Forward-only paper outcomes for scanner signals. Prices are integer paise."""
from contextlib import closing
import math
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS signals(
 symbol TEXT, side TEXT, minute INTEGER, seen INTEGER, reference INTEGER,
 stop INTEGER, target INTEGER, state TEXT, entry INTEGER, exit INTEGER,
 cursor INTEGER, gross INTEGER, cost INTEGER, net INTEGER,
 PRIMARY KEY(symbol,side,minute));
CREATE INDEX IF NOT EXISTS pending ON signals(state,symbol);
CREATE INDEX IF NOT EXISTS timeline ON signals(minute DESC);
"""


def initialize(path):
    with closing(sqlite3.connect(path)) as db:
        db.executescript(SCHEMA)


def local_minute(stamp):
    return (stamp // 60 + 330) % 1440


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
        CASE WHEN exit IS NOT NULL OR state='Ambiguous' THEN (cursor-1)*60 END
        FROM signals ORDER BY minute DESC,seen DESC,symbol,side LIMIT 100""").fetchall()
    return dict(stats=stats,records=records)
