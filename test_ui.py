"""Day 4 offline strategy calculations and chart interactions."""
from datetime import date, timedelta
from pathlib import Path
import json
from playwright.sync_api import sync_playwright

def read(name):
    return Path(name).read_text(encoding='utf8')

bars=[]
for i in range(200):
    p=100+abs(i%60-30)
    bars.append([str(date(2024,1,1)+timedelta(days=i)),p,p+1,p-1,p,1000])
seed={s:dict(name=s,bars=bars,at=1700000000) for s in ('RELIANCE.NS','TCS.BO')}
html=read('index.html').replace('<script src="prices.js"></script>','<script>'+read('prices.js')+'\n'+read('panel.js')+'</script>')
html=html.replace('<script src="snapshot.js"></script>','<script>window.seed='+json.dumps(seed)+'</script>')
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    for width in (390,1440):
        page=browser.new_page(viewport=dict(width=width,height=900))
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.set_content(html)
        assert not errors,errors
        assert page.locator('#compareRows tr').count()==4
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        assert 'Support' in page.inner_text('#levels') and 'Resistance' in page.inner_text('#levels')
        page.evaluate("""()=>{
          const b=[0,10,11,4,11]
          if(!candlePatterns(null,[0,10,15,9,9]).includes('Shooting star shape'))throw Error('star')
          if(!candlePatterns([0,10,16,3,14],[1,14,15,5,9]).includes('Bearish engulfing'))throw Error('bear')
          if(!candlePatterns([0,10,16,3,14],[1,14,15,5,9]).includes('Inside bar'))throw Error('inside')
          if(candlePatterns(null,[0,10,10,10,10]).length)throw Error('flat')
          if(!candlePatterns(null,b).includes('Hammer shape'))throw Error('hammer')
          if(!candlePatterns(null,[0,10,12,9,10]).includes('Doji'))throw Error('doji')
          if(!candlePatterns([0,11,12,8,9],[1,8,13,7,12]).includes('Bullish engulfing'))throw Error('engulfing')
          study([...Array(20).fill(['d',10,12,9,10]),['z',10,50,1,20]])
          if(!levels.textContent.includes('12.00')||!patternInfo.textContent.includes('Above resistance'))throw Error('levels')
        }""")
        page.select_option('#rankBy','dd')
        assert 'lowest drawdown' in page.inner_text('#rankInfo')
        page.select_option('#rankBy','win')
        page.click('#compareRows button',timeout=3000)
        assert page.locator('#compareRows tr').first.get_attribute('class')=='selected'
        page.select_option('#windowSize','63')
        page.click('#walk summary')
        assert page.locator('#walkRows tr').count()==1
        page.fill('#trailPct','10')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        page.fill('#trailPct','0')
        assert '63 sessions' in page.inner_text('#sample')
        page.select_option('#mode',index=3)
        page.fill('#fees','2')
        page.fill('#units','2')
        with page.expect_download(timeout=4000) as event:
            page.click('#download')
        assert 'End of test' in event.value.path().read_text(encoding='utf8')
        page.fill('#cash','0')
        assert not page.is_visible('#results')
        page.fill('#cash','1')
        assert '63 entries skipped' in page.inner_text('#caption')
        page.evaluate("""()=>{
          const bars=[['a',999,0,0,1],['b',100,0,0,90],['c',120,0,0,20]]
          const p={cash:1000,units:2,fees:1,slip:100}
          const opt={cash:1000,units:1,fees:0,slip:0,trailPct:10}
          const days=[['a',100,100,100,100],['b',100,120,95,115],['c',105,110,102,108]]
          const gap=replayDaily(days,[1,1,1],1,opt)
          if(gap.net!==5||gap.trades[0][7]!=='Trailing gap')throw Error('Trailing lookahead')
          days[2][1]=110
          if(replayDaily(days,[1,1,1],1,opt).net!==8)throw Error('Stop price')
          days[1][3]=89
          if(replayDaily(days,[1,0,0],1,opt).net!==-10)throw Error('Entry stop')
          const series=Array.from({length:85},(_,i)=>[String(i),100,110,99,105])
          const on=series.map(()=>1),off=series.map(()=>0)
          const fold=()=>walkForward(series,[on,off,off,on],1,opt)
          const first=fold()
          if(first.length!==2||first[0].id!==0||first[0].dates!=='43 – 63'||first[1].dates!=='64 – 84')throw Error('Fold boundaries')
          series[43]=['43',50,60,49,59]
          if(fold()[0].train!==first[0].train||fold()[0].net===first[0].net)throw Error('Holdout leakage')
          if(walkForward(series,[off,off,off,on],1,opt)[0].count||walkForward(series,[on,on,on,on],23,opt).length)throw Error('Insufficient data')
          const x=replayDaily(bars,[1,-1,1],1,p)
          if(Math.abs(x.net-33.6)>1e-8||x.gross!==40||x.dd!==2.3||x.trades[0][2]!==101)throw Error(JSON.stringify(x))
          const z=replayDaily(bars,[0,0,1],1,p)
          if(z.net||z.trades.length||z.dd)throw Error('Lookahead')
          const b=Array.from({length:20},()=>['d',10,11,9,10])
          b.push(['e',10,14,8,12],['f',10,12,6,7])
          if(dailySignals(b,2).slice(-2).join()!=='1,-1')throw Error('Range')
          key='TCS.BO';exchange='BO';render()
        }""")
        assert 'TCS.BO' in page.inner_text('#sample')
        assert not errors,errors
        page.close()
    page=browser.new_page()
    def respond(route):
        url=route.request.url
        if '/quote/' in url:route.fulfill(json=seed[url.split('/')[-1]])
        elif '/charts' in url:route.fulfill(content_type='text/html',body=html)
        else:route.fulfill(status=503)
    page.route('**/*',respond)
    page.goto('https://pulse.test/charts#lab')
    page.wait_for_function("document.getElementById('sample').textContent.includes('Fetched history')",timeout=4000)
    browser.close()
print('PASS strategy comparisons, fills, costs, drawdown, limits, CSV, NSE/BSE and mobile layout')
