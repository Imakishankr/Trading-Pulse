"""Offline news rules, privacy and signal integration checks."""
from datetime import datetime
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sqlite3

import news
import scanner
import tracker

assert set(news.NAMES.values())==set(scanner.SYMBOLS)
now=int(datetime(2026,12,22,10,0,tzinfo=news.IST).timestamp())


def sample(title='Infosys Limited',body='Quarterly financial results',source='NSE',
           date='22-Dec-2026 10:00:00',url=None):
    link=url or news.FEEDS[source]
    item=f'<item><title>{title}</title><description>{body}</description><link>{link}</link><pubDate>{date}</pubDate></item>'
    return news.parse(source,('<rss><channel>'+item*2+'</channel></rss>').encode(),now)


assert len(sample())==1
assert sample()[0]['symbol']=='INFY'
assert sample('Infosys Consulting Ltd')[0]['symbol']==''
assert sample('Larsen &amp; Toubro Ltd. (500510)',source='BSE')[0]['symbol']=='LT'
assert not sample(body='Trading window for financial results')[0]['event']
assert not sample(source='ET')[0]['event']
assert news.timestamp('Tue, 22 Dec 2026 04:30:00 +0000')==now
assert news.timestamp('Tue, 22 Dec 2026 10:00:00')==now
for opts in [dict(date='22-Dec-2026 10:05:00'),dict(date='18-Dec-2026 10:00:00'),
             dict(url='javascript:alert(1)'),dict(url='https://nsearchives.nseindia.com@invalid.example/'),
             dict(url='https://example.org/test'),dict(date='invalid')]:
    try: sample(**opts)
    except ValueError: pass
    else: raise AssertionError(opts)
for raw in [b'<!DOCTYPE rss><rss/>',b'x'*(news.LIMIT+1)]:
    try: news.parse('NSE',raw,now)
    except ValueError: pass
    else: raise AssertionError('Invalid feed accepted')

with patch.object(news,'state',{'NSE':(now,sample(),True)}):
    assert news.risk('INFY',now)=='NSE Results'
    with patch.object(scanner,'_busy',True),patch.object(scanner.time,'time',return_value=now), \
         patch.object(scanner,'_rows',{'INFY':dict(symbol='INFY',cached=False,stamp=now,mover=dict(side='BUY'))}):
        held=scanner.snapshot()
        assert held['rows'][0]['mover']['side']=='WAIT'
        with patch.object(news,'state',{}):
            base=scanner.snapshot()
            assert base['version']!=held['version'] and base['rows'][0]['mover']['side']=='BUY'
    assert not news.risk('TCS',now)
    assert news.snapshot(now)['items'][0]['breaking']
    assert not news.risk('INFY',now+601)
    news.state['NSE']=(now+1700,sample(),True)
    assert news.risk('INFY',now+1799) and not news.risk('INFY',now+1800)
    news.state['RBI']=(now,sample('Monetary Policy Statement',source='RBI'),True)
    assert news.risk('TCS',now)=='RBI Policy'
    news.state['RBI']=(now,news.state['RBI'][1],False)
    assert not any(i['breaking'] for i in news.snapshot(now)['items'])
    assert news.risk('TCS',now)=='RBI Policy'

with TemporaryDirectory() as temp:
    path=Path(temp)/'test.sqlite3'
    tracker.initialize(path)
    with closing(sqlite3.connect(path)) as db:
        model=tracker.learn(db,now)
        for side in ['BUY','SELL']:
            m=dict(side=side,entry=100,stop=99 if side=='BUY' else 101,target=102 if side=='BUY' else 98)
            held=tracker.screen(db,'TEST',m,now,model,'BSE Results')
            assert held['side']=='WAIT' and held['withheld'] and 'entry' not in held
            assert tracker.screen(db,'TEST',m,now,model)['side']=='WAIT'
            assert tracker.screen(db,'OTHER',m,now,model)==m
        assert sum(r['total'] for r in tracker.comparison(db) if r['group']=='News hold')==2
        assert tracker.report(db)['stats']['All']['total']==4
print('PASS news parsing, issuer matching, stale and unsafe inputs, hold and shadow tracking')
