"""Chromium offline desk test with no network, broker or order submissions."""
import tempfile,pathlib
from playwright.sync_api import sync_playwright
read=lambda f:pathlib.Path(f).read_text(encoding='utf8')
template=read('desk.html').replace('<!--rights-->','<script>window.rights=["admin","dashboard","paper","watchlists","journal","scanner"]</script>')
before,content=template.split('<!--overview-->')
summary,after=content.split('<!--end-overview-->')
html=(before+read('overview.html').replace('<!--summary-->',summary)+after).replace('<script src="/prices.js"></script>',"""<script>
window.onerror=(m,u,l)=>document.title='ERROR '+m+' '+l;
window.fetch=async path=>({ok:true,json:async()=>path==='/portfolio'?{lists:{Core:['NSE:RELIANCE']},journal:[]}:path==='/state'?{phase:'Idle',events:[],activity:[{actor:'tester',event:'Signed in',time:'2026-12-23T10:00:00'}],sessions:{tester:1},armed:false,risk:{day:'2026-12-23',cap:500,remaining:500,used:0}}:
{symbol:path.split('/').pop(),price:100,previous:99,stamp:10000,serverTime:10000,day:'2026-12-21',
analysis:{current:true,closed:'09:59',count:45,values:{ema:[100,99],rsi:58,macd:0.1,vwap:99.7},votes:{ema:1,rsi:1,macd:1,vwap:1},atr:1,low:98}}})
</script><script>"""+read('prices.js')+'\n'+read('panel.js')+'</script>')
html=html.replace('<script src="/portal.js"></script>','<script>'+read('portal.js')+'</script>')
html=html.replace('<link rel="stylesheet" href="/dashboard.css">','<style>'+read('dashboard.css')+'</style>')
html=html.replace('<script src="/scanner.js"></script>', '<script>'+read('scanner.js')+'</script>')
fixture="""<script>
const orig=window.fetch
const row={name:'Index',price:103,previous:100,pct:3,stamp:10000,points:[[9500,101],[9600,99],[10000,103]]}
window.fetch=async p=>p==='/overview'?{ok:true,json:async()=>({quality:{status:'Outside regular session',rows:['NSE:TCS','BSE:TCS'].map(instrument=>({instrument,day:'2026-12-24',slots:2,full:false,median:14,p95:900,stale:1,errors:0,failures:0,missing:3,expected:375,minuteBars:1819,actions:4,raw:244,adjusted:244,last:'stale',sampled:10000}))},context:{score:60,label:'Positive',count:20,sectors:[{name:'IT',change:3,spread:1}]},indices:[row,{...row,name:'Bank'},{...row,name:'Sensex'}],sectors:Array(6).fill(row),now:10000,finished:10000,news:{sources:[{source:'NSE',ok:true,checked:9999}],items:[{source:'NSE',symbol:'TEST',event:'Results',breaking:true,stamp:9998,title:'Example earnings <em>report</em>',link:'https://nsearchives.nseindia.com/sample.pdf'}]},schedule:{inside:true,until:12000,notices:['Scheduled session','Next holiday · Republic Day','Upcoming · RBI']},version:'test',sources:28,loaded:28,failures:0,advancing:1,declining:0,unchanged:0,total:20,symbols:['TCS'],gainers:[{...row,name:'TCS'}],losers:[],uptime:50})}:orig(p)
</script>"""
html=html.replace('<script src="/dashboard.js"></script>',fixture+'<script>'+read('dashboard.js')+'</script>')
html+="""<script>
// Seed the two quotes for the synchronous panel assertions below.
getPrice('RELIANCE.NS');getPrice('RELIANCE.BO')
setTimeout(()=>{
 function check(ok,why){if(!ok)throw Error(why)}
 check(document.querySelectorAll('.bench').length===3,'benchmarks')
 check(el('sectors').children.length===6,'sectors')
 check(document.documentElement.scrollWidth<=innerWidth+1,'overflow '+document.documentElement.scrollWidth)
 el('compareIndex').click()
 check(el('plot').querySelectorAll('circle').length===3,'comparison')
 el('zoom').querySelector('button').click()
 el('theme').click()
 check(document.documentElement.classList.contains('light'),'light')
 el('theme').click()
 if(location.search==='?preview'){document.title='PASS panel';return}
 el('winners').firstChild.click()
 window.dispatchEvent(new Event('hashchange'))
 check(el('stock').value==='TCS'&&!el('desk').hidden,'mover')
 el('stock').value='RELIANCE';changeStock()
 window.dispatchEvent(new Event('pulseOffline'))
 check(!el('warning').hidden&&el('start').disabled,'offline warning')
 window.dispatchEvent(new CustomEvent('pulseState',{detail:{cycleAge:1,armed:false,paper:{gross:45,closed:2}}}))
 check(el('warning').hidden&&el('paper').textContent.includes('45.00'),'paper summary')
 check(el('decision').textContent==='BUY','decision')
 el('copyPlan').click()
 check(ticket.entry.value==100&&ticket.stop.value==98.5&&ticket.target.value==103.3,'levels')
 el('sizing').value='auto';el('sizeRisk').value=33;summary()
 el('riskSlices').querySelector('button').click()
 check(+el('sizeRisk').value===Math.min(200,Math.floor(Math.round(riskState.remaining*100)*.1)/100),'risk shortcut')
 el('sizeRisk').value=33;summary()
 check(ticket.quantity.readOnly&&ticket.quantity.value==20,'automatic share sizing')
 window.dispatchEvent(new CustomEvent('pulseState',{detail:{risk:{day:'2026-12-23',cap:500,remaining:1,used:499},events:[]}}))
 check(el('start').disabled&&ticket.quantity.value==0,'daily budget')
 window.dispatchEvent(new CustomEvent('pulseState',{detail:{risk:{day:'2026-12-23',cap:500,remaining:500,used:0},alerts:[{time:'2026-12-23T10:00:00',message:'Paper entry'}]}}))
 check(el('riskAlert').textContent.includes('Paper entry'),'paper alert')
 el('sizing').value='manual';summary()
 check(ticket.mode.value==='public'&&el('live').disabled&&!el('start').disabled,'paper lock')
 el('stopMethod').value='pct';el('stopMethod').dispatchEvent(new Event('change',{bubbles:true}))
 check(!ticket.entry.value,'clear on switch')
 el('copyPlan').click()
 check(ticket.stop.value==99,'percent')
 el('exchange').value='BSE';el('exchange').onchange()
 check(!ticket.target.value&&field.value==='BSE:RELIANCE','switch exchange')
 prices['RELIANCE.BO'].serverTime+=901;paintPanel('RELIANCE.BO')
 check(el('copyPlan').disabled&&el('decision').textContent==='WAIT','delayed BSE')
 check(el('tiles').children.length===1,'tiles')
 el('preset').value='breakout';el('preset').dispatchEvent(new Event('change',{bubbles:true}))
 check(document.querySelector('input[value=breakout]').checked&&document.querySelectorAll('#strategyPanel input:checked').length===1,'preset')
 document.title='PASS panel'
},500)
</script>"""

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d, sync_playwright() as pw:
    file=pathlib.Path(d)/'test.html'
    file.write_text(html,encoding='utf8')
    browser=pw.chromium.launch()
    for width in [1440,1024,768,390]:
        page=browser.new_page(viewport=dict(width=width,height=960))
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(file.as_uri())
        page.wait_for_timeout(800)
        assert page.title()=='PASS panel' and not errors,(width,page.title(),errors)
        page.evaluate("location.hash='system'")
        page.wait_for_selector('#exchangeProbes article',timeout=4000)
        assert 'BSE:TCS' in page.inner_text('#exchangeProbes') and '14s / 900s' in page.inner_text('#exchangeProbes')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        page.evaluate("location.hash='overview'")
        page.evaluate("""async()=>{
         const orig=window.fetch
         const seen=[]
         window.fetch=(p,o)=>{seen.push(p);return orig(p,o)}
         Object.defineProperty(document,'hidden',{configurable:true,value:true})
         document.dispatchEvent(new Event('visibilitychange'))
         await sync()
         if(seen.length)throw Error('hidden desk request')
         delete document.hidden
         document.dispatchEvent(new Event('visibilitychange'))
         if(!seen.includes('/state'))throw Error('missing resume check')
         window.fetch=orig
        }""")
        page.evaluate("window.realFetch=window.fetch;window.fetch=async(p,o)=>({ok:true,json:async()=>[]})")
        page.click('#manageUsers',timeout=3000)
        assert page.locator('#grants input').count()==5
        page.click('#monitor summary')
        assert 'tester' in page.inner_text('#activityRows')
        page.click('#closeUsers')
        assert 'Republic Day' in page.inner_text('#marketNotices')
        assert 'BREAKING' in page.inner_text('#marketWire')
        assert 'Example earnings' in page.inner_text('#wireLead') and not page.locator('#wireLead em').count()
        assert page.locator('#wireLead a').get_attribute('rel')=='noopener noreferrer'
        assert 'Positive' in page.locator('#mood').text_content()
        assert 'IT' in page.locator('#relative').text_content()
        page.evaluate("window.fetch=window.realFetch")
        page.evaluate("""()=>{
         const old=window.fetch
         window.fetch=async(p,options)=>{
          if(p==='/scanner')return {ok:true,json:async()=>({now:10000,total:50,done:1,
           tracker:{updated:10000,model:{'BUY early':{samples:60,total:62,days:12,decision:'Withheld',wins:11,mean:-14}},comparison:[{side:'BUY',group:'Withheld',total:3,priced:2,wins:1,net:80}],stats:{All:{total:3,priced:2,wins:1,Target:1,Stop:1,Ambiguous:1,net:80,gross:100,cost:20}},
            records:[['TEST','BUY',9990,'Target',10000,9900,10200,10000,10200,190,10200]]},
           research:{stamp:9990,regime:'Rising',ready:45,breadth:.7,picks:[{symbol:'TEST',group:'Banks',price:100,votes:7,moves:[1,2,3],daily:5,spread:.3,volume:2,support:96,resistance:99}],
           records:[['TEST',9990,'priced',100,100.15]],grouped:[[[100,100.15]]],checks:1,sessions:1},rows:[
           {symbol:'INFY',stamp:10000,price:102,frames:[],direction:1,score:7,ready:true,recent:true,event:'Breakout',
            sentiment:{label:'Positive',count:1,source:'NSE',official:true,title:'Quarterly profit rose',stamp:9950},
            mover:{side:'BUY',speed:2.1,move:1.2,atr:1,entry:102,stop:101,target:104,risk:1,reason:'Breakout'}}]})}
          if(p==='/watchlist')window.saved=JSON.parse(options.body)
          return old(p,options)
         }
         location.hash='scanner'
        }""")
        page.wait_for_selector('.scanStock',timeout=3000)
        assert 'News · Positive' in page.inner_text('.scanStock')
        page.select_option('#scanFilter',label='Negative')
        assert not page.locator('.scanStock').count()
        page.select_option('#scanFilter',label='Positive')
        assert page.locator('.scanStock').count()==1
        page.select_option('#scanFilter',label='All stocks')
        assert 'BUY early · Withheld' in page.inner_text('#learningRows')
        assert '50.0% net wins' in page.locator('#learningCompare').text_content()
        assert '50.0%' in page.inner_text('#outcomeStats') and '₹0.80' in page.inner_text('#outcomeStats')
        assert 'Ambiguous 1' in page.inner_text('#outcomeCoverage')
        page.click('#outcomePanel > details:has(#outcomeRows) > summary')
        assert 'TEST BUY' in page.inner_text('#outcomeRows')
        page.select_option('#outcomeSide',value='SELL')
        assert 'No signals' in page.inner_text('#outcomeStatus')
        page.select_option('#outcomeSide',value='All')
        assert 'INFY · BUY' in page.inner_text('#moverLeaders')
        page.click('#moverLeaders button')
        assert 'Stop loss' in page.inner_text('.scanExtra')
        page.click('.scanToggle')
        page.click('#moverTools [data-mode=SELL]')
        assert not page.locator('.scanStock').count()
        page.click('#moverTools [data-mode=BUY]')
        assert page.locator('.scanStock').count()==1
        page.click('#moverTools [data-mode="All stocks"]')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        assert 'unavailable' in page.inner_text('#regime')
        page.click('#researchPanel > summary')
        assert 'Rising' in page.inner_text('#researchStatus')
        assert 'TEST' in page.inner_text('#researchPicks')
        assert '1 / 1' in page.inner_text('#qualityStats')
        page.fill('#costSlip','10')
        assert '0 / 1' in page.inner_text('#qualityStats')
        page.fill('#costSlip','-1')
        assert 'Enter costs' in page.inner_text('#qualityStatus')
        page.fill('#costSlip','2')
        page.click('#showPicks')
        assert 'INFY 7/8' in page.inner_text('#leaders')
        assert page.locator('.scanStock').count()==1
        page.select_option('#scanFilter',label='Breakdown')
        assert not page.locator('.scanStock').count()
        page.get_by_text('Clear filters',exact=True).click(timeout=3000)
        assert page.locator('.scanStock').count()==1
        assert page.evaluate("window.fetchBackup=window.fetch;true")
        page.evaluate('''()=>{
         const rows=Array.from({length:21},(_,i)=>({symbol:'TEST'+i,frames:[0,1].map(k=>({closed:'12:05',values:{ema:[100,98],rsi:61.25,macd:.2,vwap:101},votes:i<12?{ema:1,rsi:1,vwap:1,macd:-1}:{ema:-1,rsi:-1,vwap:-1,macd:1}})),stamp:10000,price:100+i,
          change:i-5,ratio:1+i/10,volume:500000,low:98,high:125,previous:100,event:i===20?'Breakout':'',
          recent:i<20,ready:true,score:i===0?5:i===10?8:6,direction:i<12||i===20?1:-1}))
         window.fetch=async()=>({ok:true,json:async()=>({now:10000,total:50,done:21,rows})})
         window.dispatchEvent(new Event('hashchange'))
        }''')
        page.wait_for_function("el('regime').textContent==='Bullish breadth'",timeout=3000)
        assert '20 ready' in page.inner_text('#breadthDetail')
        page.click('#showPicks')
        assert page.locator('.scanStock').count()==11
        page.click('#researchPanel > summary')
        page.select_option('#scanFilter',label='All stocks')
        page.select_option('#scanSort',value='price')
        assert page.locator('.scanToggle').first.inner_text()=='TEST19'
        page.click('#sortDirection')
        assert page.locator('.scanToggle').first.inner_text()=='TEST0'
        page.locator('.scanToggle').first.click()
        assert 'MACD' in page.locator('.scanExtra').first.inner_text()
        page.click('#expandScan')
        assert page.locator('.scanExtra:visible').count()==21
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        page.click('#expandScan')
        assert not page.locator('.scanExtra:visible').count()
        page.select_option('#scanFilter',label='Breakout')
        assert not page.locator('.scanStock').count()
        page.select_option('#scanFilter',label='High agreement')
        assert page.locator('.scanToggle').all_text_contents()==['TEST10']
        page.select_option('#scanFilter',label='All stocks')
        page.check('#scanFresh')
        assert page.locator('.scanStock').count()==20
        page.select_option('#scanFilter',label='Delayed / unavailable')
        assert not page.is_checked('#scanFresh')
        assert page.locator('.scanToggle').all_text_contents()==['TEST20']
        page.select_option('#scanFilter',label='All stocks')
        page.evaluate('''() => {
         window.fetch=async()=>({ok:true,json:async()=>({now:22800,total:50,done:1,rows:[
           {symbol:'INFY',stamp:22800,price:102,frames:[],ready:false,score:0,recent:true}]})})
         window.dispatchEvent(new Event('hashchange'))
        }''')
        page.get_by_text('Warming up',exact=True).wait_for(timeout=3000)
        assert 'No qualifying' in page.inner_text('#leaders')
        assert '12:05 IST' in page.locator('#scanner').inner_text()
        page.evaluate("window.fetch=window.fetchBackup;window.dispatchEvent(new Event('hashchange'))")
        page.get_by_text('Paper review',exact=True).wait_for(timeout=3000)
        page.select_option('#scanFilter',label='Ranked')
        page.get_by_text('+ Watchlist',exact=True).click(timeout=3000)
        assert page.evaluate('window.saved.symbol')=='NSE:INFY'
        page.get_by_text('Paper review',exact=True).click(timeout=3000)
        page.wait_for_selector('#strategyPanel',timeout=3000)
        assert page.evaluate("ticket.mode.value==='public'&&field.value==='NSE:INFY'&&el('preset').value==='ema,rsi'")
        page.evaluate("""()=>{
          const old=window.fetch
          const trade={buy:100,sell:103,pnl:3,entry:'10:15',exit:'10:25',reason:'Target'}
          const frames=[1,5,15].map(width=>({width,through:'10:30',change:1}))
          const runs={Idle:{trades:[]},Slow:{trades:[trade,trade]},Fast:{trades:[{...trade,sell:105,pnl:5}]}}
          window.fetch=async(u,o)=>u.startsWith('/replay/')?{ok:true,json:async()=>({frames,runs,votes:{ema:1,rsi:-1,vwap:0},bars:75,day:'2026-12-23',minute:'10:30'})}:old(u,o)
        }""")
        page.click('#compare',timeout=3000)
        page.wait_for_selector('#rankings summary',timeout=3000)
        assert '1 bullish / 1 bearish / 1 neutral' in page.inner_text('#voteSummary')
        assert 'All three' in page.inner_text('#alignment')
        assert page.locator('#rankings summary').first.inner_text().startswith('Slow')
        page.fill('#replayFee','2')
        page.fill('#replaySlip','100')
        top=page.locator('#rankings summary').first.inner_text()
        assert top.startswith('Fast') and '1.05' in top and '-' in top,top
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        page.fill('#replayFee','-1')
        assert 'valid costs' in page.inner_text('#rankings')
        page.wait_for_function("!el('copyPlan').disabled",timeout=4000)
        page.evaluate("""()=>{
          location.hash='ticketBox'
          const orig=window.fetch
          window.fetch=(path,opt)=>{if(path==='/strategy'){
            window.requested=JSON.parse(opt.body)
            return Promise.resolve({ok:true,status:204})
          }return orig(path,opt)}
          el('copyPlan').click()
        }""")
        page.wait_for_selector('#ticketBox',timeout=3000)
        page.select_option('#sizing','auto')
        page.fill('#sizeRisk','66')
        page.fill('#trail','1.25')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        page.click('#start',timeout=3000)
        assert page.evaluate("requested.mode==='public'&&requested.budget==='66'&&requested.trail==='1.25'&&requested.quantity>0")
        page.wait_for_selector('#positions',timeout=3000)
        page.evaluate("""()=>{
          const old=window.fetch
          const pos={tag:'first123',phase:'Open',enabled:true,public:true,fill:100,price:102,activeStop:99,highWater:103,pnl:4,config:{symbol:'NSE:INFY',quantity:2,target:106,stop:98,entry:100,limit:101}}
          const pending={...pos,tag:'second456',phase:'Waiting',fill:null}
          const row={config:pos.config,id:pos.tag,entry:{time:'2026-12-23T09:20:00',price:100},exit:{time:'2026-12-23T10:10:00',price:102},source:'Public',gross:4,reason:'manual',multiple:1}
          const data={phase:'Idle',events:[],revision:3,positions:[pos,pending],paper:{starting:100000,realized:4,open:1,waiting:1,trades:1,wins:1,equity:100008,unrealized:4},risk:{day:'2026-12-23',cap:500,remaining:488,used:0,reserved:12,held:202,invested:200,cash:99602}}
          window.fetch=async(p,opt)=>p==='/state'?{ok:true,json:async()=>data}:p==='/portfolio'?{ok:true,json:async()=>({lists:{Core:[]},journal:[row,{...row,gross:-3},{...row,gross:-2},{...row,gross:7}]})}:old(p,opt)
          window.confirm=()=>true
          return refresh()
        }""")
        assert '100.0%' in page.inner_text('#exposure') and '200' in page.inner_text('#exposure')
        page.evaluate('''async()=>{
          const state=await (await fetch('/state')).json()
          const [pos]=state.positions
          const add=(symbol,quantity)=>({...pos,config:{...pos.config,symbol,quantity}})
          await updatePortfolio({...state,positions:[...state.positions,add('BSE:INFY',1),add('NSE:TCS',1)]})
          if(!el('exposure').textContent.includes('75.0%')||el('exposure').querySelectorAll('progress').length!==2)throw Error('Exposure')
          await updatePortfolio(state)
        }''')
        assert page.locator('.holding').count()==2
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        page.select_option('#holdingFilter',label='Waiting')
        assert page.locator('.holding').count()==1
        page.get_by_text('Cancel entry',exact=True).click(timeout=3000)
        assert page.evaluate("requested.action==='halt'&&requested.id==='second456'")
        page.select_option('#holdingFilter',label='Open')
        page.get_by_text('Exit position',exact=True).click(timeout=3000)
        assert page.evaluate("requested.id==='first123'")
        page.evaluate("location.hash='journal'")
        with page.expect_download(timeout=4000) as download:
            page.click('#exportJournal',timeout=3000)
        assert '2/4 wins' in page.inner_text('#performance')
        risks=page.locator('#metrics strong').all_text_contents()
        assert '5.00' in risks[4] and '1.00' in risks[5] and risks[6]=='2',risks
        csv=download.value.path().read_text(encoding='utf8')
        assert 'NSE:INFY' in csv and 'first123' in csv
        page.evaluate("""()=>{
          location.hash='alerts'
          const old=window.fetch
          window.fetch=async (url,opts)=>{
           if(url==='/alerts'){window.alertData=JSON.parse(opts.body);return {ok:true,status:204}}
           if(url==='/state')return {ok:true,json:async()=>({events:[],phase:'Idle',marketAlerts:window.alertData?.action==='create'?[{...window.alertData,id:'xyz',value:40,fired:'2026-12-23T10:00:00'}]:[]})}
           return old(url,opts)
          }
        }""")
        page.fill('#alertTicker','infy')
        page.select_option('#alertField','rsi')
        page.fill('#alertThreshold','35')
        page.click('#createAlert')
        page.wait_for_selector('#hitNotice',timeout=3000)
        assert 'INFY.NS' in page.inner_text('#hitNotice')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        page.click('#ruleList button')
        assert page.evaluate("alertData.id==='xyz'&&alertData.action==='remove'")
        assert not errors,errors
        page.close()
    browser.close()
    print('PASS dashboard at 4 widths, chart switch, theme, mover, stop methods, exchange change and paper ticket')
