"""Repeatable Chromium request counts with a fixed 22-stock feed and simulated time."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date,timedelta
from pathlib import Path
from unittest.mock import patch
import json
from playwright.sync_api import sync_playwright
import app

def read(path):
    return Path(path).read_text(encoding='utf8')

bars=[[str(date(2024,1,1)+timedelta(days=i)),100,105,97,101,2500] for i in range(200)]
series=dict(name='Test stock',bars=bars,at=1700000000)
seed={name:series for name in app.symbols}
files={'charts':read('index.html'),'prices.js':read('prices.js')+'\n'+read('panel.js'),
       'snapshot.js':'window.seed='+json.dumps(seed)+';'}
calls=Counter()
def respond(route):
    path=route.request.url.split('pulse.test/')[-1]
    calls[path]+=1
    if path in files:
        route.fulfill(content_type='text/html' if path=='charts' else 'text/javascript',body=files[path])
    elif path.startswith('quote/'):
        route.fulfill(json=series)
    elif path.startswith('market/'):
        route.fulfill(json=dict(symbol=path[7:],price=100,previous=99,stamp=10000,serverTime=10000,minutes=[]))
    else:route.abort()

with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page()
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.route('**/*',respond)
    page.add_init_script("""window.intervals=[]
    window.setInterval=(fn,ms)=>intervals.push({fn,ms})
    window.hiddenTest=false
    Object.defineProperty(document,'hidden',{get:()=>window.hiddenTest})
    window.setVisibility=value=>{hiddenTest=value;document.dispatchEvent(new Event('visibilitychange'))}
    """)
    page.goto('https://pulse.test/charts',wait_until='networkidle')
    history=sum(count for key,count in calls.items() if key.startswith('quote/'))
    print('Initial history requests',history)
    assert history==1,calls
    before=sum(calls.values())
    page.evaluate("""async()=>{
      const old=Date.now()
      Date.now=()=>old+310000
      setVisibility(true)
      for(const timer of intervals)await timer.fn()
    }""")
    hidden=sum(calls.values())
    page.wait_for_timeout(200)
    assert sum(calls.values())==hidden==before
    page.evaluate('setVisibility(false)')
    page.wait_for_function("document.querySelector('#status').textContent.includes('Auto')")
    page.wait_for_load_state('networkidle')
    assert calls['quote/RELIANCE.NS']==2 and calls['market/RELIANCE.NS']==2,calls
    page.evaluate("""()=>{key='TCS.NS';render();return Promise.all([refresh(),refresh()])}""")
    assert calls['quote/TCS.NS']==1
    assert page.evaluate("analyze(data[key].bars)===analyze(data[key].bars)")
    assert not errors,errors
    browser.close()

# Exercise the actual miss path with an isolated provider response.
payload={'chart':{'result':[dict(meta=dict(currency='INR',symbol='TEST.NS'),
    timestamp=[1700000000+i*86400 for i in range(80)],
    indicators=dict(quote=[{k:[100]*80 for k in ('open','high','low','close','volume')}]))]}}
import io,time
def provider(*args,**kwargs):
    time.sleep(.05)
    return io.BytesIO(json.dumps(payload).encode())
with patch('app.urlopen',side_effect=provider) as mock:
    with ThreadPoolExecutor(8) as pool:
        results=list(pool.map(app.fetch,['TEST.NS']*8))
    assert mock.call_count==1 and all(x==results[0] for x in results)
print('PASS hidden tab pause, visible recovery, history deduplication and indicator reuse')
