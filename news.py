"""Bounded public RSS reader. No credentials, article downloads or order calls."""
from datetime import datetime
from email.utils import parsedate_to_datetime
from html import unescape
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree import ElementTree
from threading import Thread, Lock
import re
import time

from indicators import IST

FEEDS = {
    'NSE':'https://nsearchives.nseindia.com/content/RSS/Online_announcements.xml',
    'BSE':'https://www.bseindia.com/data/xml/announcements.xml',
    'RBI':'https://www.rbi.org.in/pressreleases_rss.xml',
    'ET':'https://economictimes.indiatimes.com/markets/stocks/rssfeeds/2146842.cms',
}
HOSTS = {k:{urlsplit(v).hostname} for k,v in FEEDS.items()}
HOSTS['NSE'].update(('nsearchives.nseindia.in','www.nseindia.com'))
LIMIT = 1536*1024
# Exact issuer names from the NSE index list. Never infer from a substring.
ISSUERS = """ADANIENT Adani Enterprises
ADANIPORTS Adani Ports and Special Economic Zone
APOLLOHOSP Apollo Hospitals Enterprise
ASIANPAINT Asian Paints
AXISBANK Axis Bank
BSE BSE
BAJAJ-AUTO Bajaj Auto
BAJFINANCE Bajaj Finance
BAJAJFINSV Bajaj Finserv
BEL Bharat Electronics
BHARTIARTL Bharti Airtel
CIPLA Cipla
COALINDIA Coal India
DRREDDY Dr Reddys Laboratories
EICHERMOT Eicher Motors
ETERNAL Eternal
GRASIM Grasim Industries
HCLTECH HCL Technologies
HDFCBANK HDFC Bank
HDFCLIFE HDFC Life Insurance Company
HINDALCO Hindalco Industries
HINDUNILVR Hindustan Unilever
ICICIBANK ICICI Bank
ITC ITC
INFY Infosys
INDIGO InterGlobe Aviation
JSWSTEEL JSW Steel
JIOFIN Jio Financial Services
KOTAKBANK Kotak Mahindra Bank
LT Larsen and Toubro
M&M Mahindra and Mahindra
MARUTI Maruti Suzuki India
MAXHEALTH Max Healthcare Institute
NTPC NTPC
NESTLEIND Nestle India
ONGC Oil and Natural Gas Corporation
POWERGRID Power Grid Corporation of India
RELIANCE Reliance Industries
SBILIFE SBI Life Insurance Company
SHRIRAMFIN Shriram Finance
SBIN State Bank of India
SUNPHARMA Sun Pharmaceutical Industries
TCS Tata Consultancy Services
TATACONSUM Tata Consumer Products
TMPV Tata Motors Passenger Vehicles
TATASTEEL Tata Steel
TECHM Tech Mahindra
TITAN Titan Company
TRENT Trent
ULTRACEMCO UltraTech Cement"""


def issuer(title):
    name = re.sub(r'\s*\(\d{6}\)\s*$','',title.lower())
    name = re.sub(r'\b(limited|ltd)\.?\s*$','',name)
    return re.sub(r'[^a-z0-9]','',name.replace('&','and'))


NAMES = {issuer(name):symbol for symbol,name in
         (line.split(' ',1) for line in ISSUERS.splitlines())}
RULES = [
    ('Results', r'\b(financial results|quarterly results|earnings release)\b'),
    ('Corporate action', r'\b(buy[- ]?back|stock split|bonus issue|rights issue|open offer)\b'),
    ('Deal', r'\b(acquisition|merger|demerger|divestment|amalgamation)\b'),
    ('Credit risk', r'\b(insolvency|payment default|default on payment|rating downgrade)\b'),
    ('Regulatory', r'\b(regulatory action|imposition of penalty|fraud|suspension of trading)\b'),
    ('Order', r'\b(award of order|receipt of order|order win|bagging of orders)\b'),
]
state = {}

# Match a single named subject in media headlines. Never trade on a ticker substring.
ALIASES = {name.lower():sym for sym,name in
           (line.split(' ',1) for line in ISSUERS.splitlines())
           if ' ' in name or name in ('Infosys','Cipla','ITC','NTPC')}
ALIASES.update({'tcs':'TCS','sbi':'SBIN','hcltech':'HCLTECH','larsen & toubro':'LT',
                'mahindra & mahindra':'M&M','ongc':'ONGC','bajaj auto':'BAJAJ-AUTO'})
SUBJECT = re.compile(r'(?<!\w)(?:'+'|'.join(map(re.escape,sorted(ALIASES,key=len,reverse=True)))+r')(?!\w)',re.I)
UP = re.compile(r'\b(?:(?:profit|earnings|revenue|sales) (?:rise[sn]?|rose|grow[sn]?|grew|jump(?:s|ed)?|surge[sd]?|increase[sd]?|up|double[sd]?)|(?:wins?|secures?|bags?|won) (?:a |an |new )*(?:contract|order)|credit rating (?:upgrade[d]?|raised)|rating upgrade|raises guidance|order win)\b',re.I)
DOWN = re.compile(r'\b(?:(?:profit|earnings|revenue|sales) (?:fall[sn]?|fell|drop(?:s|ped)?|decline[sd]?|down|plunge[sd]?)|(?:posts?|reports?) (?:a )?net loss|credit rating (?:downgrade[d]?|lowered)|rating downgrade|cuts guidance|payment default|imposition of penalty|penalty imposed|order cancellation)\b',re.I)
UNCERTAIN = re.compile(r'\b(?:not|no|never|denies|denial|without|may|might|could|would|expected|expects?|forecast|likely|rumou?rs?|proposed|clarification|reversal|reversed|withdrawn|trading window|newspaper)\b|\?',re.I)


def subject(headline):
    matches = list(SUBJECT.finditer(headline))
    if len(matches)==1 and matches[0].start()==0:
        return ALIASES[matches[0].group().lower()]
    return ''


def classify(text):
    if UNCERTAIN.search(text):
        return 'Neutral'
    up,down = UP.search(text),DOWN.search(text)
    if bool(up)==bool(down):
        return 'Neutral'
    return 'Positive' if up else 'Negative'


def category(source, title, body):
    if source == 'RBI':
        if re.search(r'monetary policy (statement|resolution)|resolution of the monetary policy committee|change in (the )?(repo rate|cash reserve ratio)',title,re.I):
            return 'Policy'
    elif source in ('NSE','BSE'):
        if re.search(r'trading window|newspaper|meeting of (the )?board .*scheduled|intimation of board meeting|investor (meet|presentation)',body,re.I):
            return ''
        for label,pattern in RULES:
            if re.search(pattern,body,re.I):
                return label
    return ''


def timestamp(value):
    try:
        dt = datetime.strptime(value,'%d-%b-%Y %H:%M:%S')
    except ValueError:
        dt = parsedate_to_datetime(value)
    return int((dt if dt.tzinfo else dt.replace(tzinfo=IST)).timestamp())


def clean(value):
    return ' '.join(re.sub(r'<[^>]*>',' ',unescape(value or '')).split())


def parse(source, raw, now):
    if len(raw)>LIMIT or b'\0' in raw or re.search(br'<!DOCTYPE|<!ENTITY',raw,re.I):
        raise ValueError('Invalid feed')
    result = {}
    for item in ElementTree.fromstring(raw).findall('./channel/item')[:300]:
        try:
            stamp = timestamp(item.findtext('pubDate','').strip())
            link = item.findtext('link','').strip()
            url = urlsplit(link)
            if (url.scheme!='https' or url.netloc.lower() not in HOSTS[source]
                    or '\\' in link or len(link)>800 or not 0<=now-stamp<=3*86400):
                continue
            title = clean(item.findtext('title'))[:180]
            if not title:
                continue
            filing = source in ('BSE','NSE')
            body = clean(item.findtext('description'))[:500] if filing else ''
            symbol = NAMES.get(issuer(title),'') if filing else subject(title) if source=='ET' else ''
            tone = classify(body if filing else title) if symbol else ''
            event = category(source,title,body)
            if filing and body:
                detail = body.split('|SUBJECT:')[-1].strip()
                title = title+' — '+detail[:135]+('…' if len(detail)>135 else '')
            row = dict(source=source,stamp=stamp,link=link,title=title,event=event,symbol=symbol,tone=tone)
            if link not in result or result[link]['stamp']<stamp:
                result[link]=row
        except (ValueError,OverflowError,TypeError,IndexError):
            continue
    if not result:
        raise ValueError('No usable dated headlines')
    return list(result.values())


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


def fetch(source):
    req = Request(FEEDS[source],headers={'User-Agent':'Pulse/1.4 RSS Reader'})
    with build_opener(NoRedirect).open(req,timeout=7) as response:
        return parse(source,response.read(LIMIT+1),int(time.time()))


def refresh(source):
    while True:
        try:
            items = fetch(source)
            now = int(time.time())
            # Retain recent releases even if a busy feed rolls them off its front page.
            prior = state.get(source,(0,[],False))[1]
            merged = {i['link']:i for i in prior+items if now-i['stamp']<=3*86400}
            state[source] = now,sorted(merged.values(),key=lambda i:-i['stamp'])[:500],True
        except Exception:
            last,items,_ = state.get(source,(0,[],False))
            state[source] = last,items,False
        time.sleep(120 if source in ('NSE','BSE') else 300)


def start():
    for source in FEEDS:
        Thread(target=refresh,args=(source,),daemon=True).start()


def active(item, now, last):
    return bool(item['event'] and 0<=now-last<=600 and 0<=now-item['stamp']<1800)


_lock = Lock()
_cached = None
EMPTY = (0,(),False)
NO_NEWS = dict(label='No coverage',official=False,count=0)


def index(now):
    """Share a single per-symbol index until a feed changes or a time gate expires."""
    global _cached
    with _lock:
        feeds = tuple(state.get(src,EMPTY) for src in FEEDS)
        if (_cached and _cached[0]<=now<_cached[1] and
                all(a is b for a,b in zip(feeds,_cached[2]))):
            return _cached[3]
        expiry = now+601
        events,by_symbol = {},{}
        for src,(last,items,ok) in zip(FEEDS,feeds):
            if not 0<=now-last<=600:
                continue
            expiry=min(expiry,last+601)
            for item in items:
                sym,stamp=item['symbol'],item['stamp']
                if (src=='RBI' or sym) and active(item,now,last):
                    expiry=min(expiry,stamp+1800)
                    events.setdefault('*' if src=='RBI' else sym,src+' '+item['event'])
                if not ok or not sym or not 0<=now-stamp<21600:
                    continue
                expiry=min(expiry,stamp+21600)
                by_symbol.setdefault(sym,[]).append(item)
        tones={}
        for sym,items in by_symbol.items():
            directional=[i for i in items if i['tone']!='Neutral']
            labels={i['tone'] for i in directional}
            label=next(iter(labels)) if len(labels)==1 else 'Neutral'
            official=label!='Neutral' and any(i['source'] in ('BSE','NSE') for i in directional)
            evidence=[i for i in directional if i['source'] in ('BSE','NSE')] if official else directional or items
            lead=max(evidence,key=lambda i:i['stamp'])
            tones[sym]=dict(label=label,official=official,count=len(items),mixed=len(labels)>1,
                            source=lead['source'],stamp=lead['stamp'],title=lead['title'])
        version=1 if not _cached else _cached[3][2]+1
        _cached=now,expiry,feeds,(events,tones,version)
        return _cached[3]


def risk(symbol, now):
    events=index(now)[0]
    return events.get('*') or events.get(symbol,'')


def conflict(side, tone):
    return tone['official'] and (side,tone['label']) in (('BUY','Negative'),('SELL','Positive'))


def snapshot(now):
    headlines,health = [],[]
    for source in FEEDS:
        last,items,ok = state.get(source,(0,[],False))
        fresh = ok and 0<=now-last<=600
        health.append(dict(source=source,checked=last,ok=fresh))
        valid = [i for i in items if 0<=now-i['stamp']<=3*86400]
        ranked = sorted(valid,key=lambda i:(not active(i,now,last),-i['stamp']))
        headlines.extend(dict(i,breaking=fresh and active(i,now,last)) for i in ranked[:6])
    return dict(sources=health,items=sorted(headlines,key=lambda i:(not i['breaking'],-i['stamp'])))
