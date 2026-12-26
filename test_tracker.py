"""Synthetic, deterministic forward accounting checks. No live quotes or accounts."""
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from contextlib import closing
import sqlite3
import tracker as t
import scanner as s

base = int(datetime(2026,12,22,10,0,tzinfo=s.IST).timestamp())
buy = dict(side='BUY',entry=100,stop=99,target=102)
sell = dict(side='SELL',entry=100,stop=101,target=98)
flat = [100,100.5,99.5,100]
def feed(db,sym,bars,at=base,cached=False):
    values=[]
    for n,bar in enumerate(bars,1):
        if bar:
            values.append([datetime.fromtimestamp(at+n*60,s.IST).strftime('%H:%M'),*bar,100])
    now=at+len(bars)*60
    t.settle(db,sym,dict(stamp=now,minutes=values,cached=cached),now)

with TemporaryDirectory() as tmp:
    path=Path(tmp)/'ledger.sqlite3'
    t.initialize(path)
    with closing(sqlite3.connect(path)) as db, db:
        assert not t.report(db)['stats']
        for sym,m in [('A',buy),('B',sell),('C',buy),('D',sell),('E',buy),('F',sell),('G',buy),('H',buy)]:
            t.record(db,sym,m,base+5)
            t.record(db,sym,dict(m,target=200),base+35)
        feed(db,'A',[[100,102,100,101]])
        feed(db,'B',[[100,100,98,99],flat],cached=True)
        assert t.report(db)['stats']['All']['Pending']==8
        feed(db,'A',[[100,102,100,101],flat])
        feed(db,'B',[[100,100,98,99],flat])
        feed(db,'C',[flat,[98,99,97,98],flat])
        feed(db,'D',[[100,102,97,99],flat])
        feed(db,'E',[[103,104,101,103],flat])
        feed(db,'F',[flat]*16)
        feed(db,'G',[None,[100,103,100,101],flat])
        feed(db,'H',[flat,flat])
    t.initialize(path)
    with closing(sqlite3.connect(path)) as db, db:
        feed(db,'H',[[100,105,100,104],[100,101,98,100],flat])
        stats=t.report(db)['stats']
        a=stats['All']
        assert a==dict(total=8,priced=5,wins=2,gross=100,cost=50,net=50,Target=2,
                       Stop=2,Ambiguous=1,Pending=1,Timed=1,**{'No fill':1}),a
        assert stats['BUY']['net']==-130 and stats['SELL']['net']==180
        assert t.outcome('SELL',101,98,100,(103,104,98,99),False)==('Stop',100,103)
        assert t.outcome('BUY',99,102,100,(103,104,98,99),False)==('Target',100,102)
        t.expire(db,base+46*60)
        assert t.report(db)['stats']['All']['Missing']==1
        late=base+327*60
        t.record(db,'A',buy,late)
        t.record(db,'B',sell,late+60)
        feed(db,'A',[flat,flat,flat],late)
        assert t.report(db)['stats']['All']['Timed']==2
        assert t.report(db)['stats']['All']['Too late']==1
        t.record(db,'Z',buy,late)
        t.expire(db,base+86400)
        assert t.report(db)['stats']['All']['Missing']==2
        assert db.execute('pragma integrity_check').fetchone()==('ok',)
    # Full shared scan: no duplicate recording, fallback or stale signals.
    path=Path(tmp)/'batch.sqlite3'
    t.initialize(path)
    def fetch(symbol):
        return dict(stamp=base-40 if symbol=='OLD.NS' else base, cached=symbol=='CACHE.NS',
                    price=100,minutes=[])
    def analyze(q):
        return dict(stamp=q['stamp'],cached=q['cached'],mover=buy.copy())
    with patch.object(s,'_ledger',path),patch.object(s,'SYMBOLS',['OK','CACHE','OLD']), \
         patch.object(s,'public_quote',fetch),patch.object(s,'analyze',analyze), \
         patch.object(s.time,'time',return_value=base+1):
        s.batch()
        s.batch()
        snap=s.snapshot()
        assert snap['tracker']['stats']['All']['total']==1
        assert snap['tracker']['records'][0][0]=='OK'
        assert sum(r['mover']['side']=='BUY' for r in snap['rows'])==1

    # Upgrade an existing ledger without rewriting forecasts or applying decisions retroactively.
    path=Path(tmp)/'legacy.sqlite3'
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript(t.SCHEMA.split('CREATE TABLE IF NOT EXISTS decisions')[0])
        for day in range(1,11):
            for i in range(6):
                when=base-day*86400
                name='TEST'+str(i)
                t.record(db,name,buy,when)
                t.record(db,name,buy,when+60)
                t.record(db,name,sell,when)
        db.execute("""UPDATE signals SET state='Stop',entry=10000,gross=-100,cost=10,net=-110 WHERE side='BUY'""")
        db.execute("""UPDATE signals SET state='Target',entry=10000,gross=200,cost=10,net=190 WHERE side='SELL'""")
    t.initialize(path)
    with closing(sqlite3.connect(path)) as db, db:
        assert not t.comparison(db)
        model=t.learn(db,base)
        assert model['BUY early']['samples']==60
        assert model['BUY early']['decision']=='Withheld'
        assert model['SELL early']['decision']=='Pass'
        assert model['BUY late']['decision']=='Learning'
        assert t.learn(db,base-86400)['BUY early']['decision']=='Learning'
        assert t.learn(db,base+91*86400)['BUY early']['samples']==0
        hidden=t.screen(db,'EXAMPLE',buy,base,model)
        assert hidden['side']=='WAIT' and 'entry' not in hidden and hidden['withheld']
        feed(db,'EXAMPLE',[[100,102,100,101],flat])
        assert t.learn(db,base)==model
        assert t.comparison(db)==[dict(side='BUY',group='Withheld',total=1,priced=1,wins=1,net=190)]
        assert t.report(db)['records'][0][-1]=='Withheld'
        db.execute("UPDATE signals SET net=100 WHERE side='BUY' AND minute>=?",(base//60-5*1440,))
        assert t.learn(db,base)['BUY early']['decision']=='Pass'
        assert t.screen(db,'EXAMPLE',buy,base,t.learn(db,base))['side']=='WAIT'
        db.execute("UPDATE signals SET net=NULL WHERE side='SELL' AND symbol IN ('TEST1','TEST2')")
        assert t.learn(db,base)['SELL early']['decision']=='Learning'

print('PASS ledger, prior-only learning, independent groups, recovery and withheld scoring')
