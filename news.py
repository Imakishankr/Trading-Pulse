"""Bounded public RSS reader. No credentials, article downloads or order calls."""
from datetime import datetime
from email.utils import parsedate_to_datetime
from html import unescape
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree import ElementTree
from threading import Thread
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
            symbol = NAMES.get(issuer(title),'') if filing else ''
            event = category(source,title,body)
            if filing and body:
                detail = body.split('|SUBJECT:')[-1].strip()
                title = title+' — '+detail[:135]+('…' if len(detail)>135 else '')
            row = dict(source=source,stamp=stamp,link=link,title=title,event=event,symbol=symbol)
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


def risk(symbol, now):
    for source in ('RBI','NSE','BSE'):
        last,items,_ = state.get(source,(0,[],False))
        for item in items:
            if (source=='RBI' or item['symbol']==symbol) and active(item,now,last):
                return source+' '+item['event']
    return ''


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
