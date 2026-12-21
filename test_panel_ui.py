"""Windows Edge offline desk test with no network, broker or order submissions."""
import subprocess,tempfile,pathlib
read=lambda f:pathlib.Path(f).read_text(encoding='utf8')
html=read('desk.html').replace('<script src="/prices.js"></script>',"""<script>
window.onerror=(m,u,l)=>document.title='ERROR '+m+' '+l;
window.fetch=async path=>({ok:true,json:async()=>path==='/portfolio'?{lists:{Core:['NSE:RELIANCE']},journal:[]}:path==='/state'?{phase:'Idle',events:[],armed:false}:
{symbol:path.split('/').pop(),price:100,previous:99,stamp:10000,serverTime:10000,day:'2026-12-21',
analysis:{current:true,closed:'09:59',count:45,values:{ema:[100,99],rsi:58,macd:0.1,vwap:99.7},votes:{ema:1,rsi:1,macd:1,vwap:1},atr:1,low:98}}})
</script><script>"""+read('prices.js')+'\n'+read('panel.js')+'</script>')
html=html.replace('<script src="/portal.js"></script>','<script>'+read('portal.js')+'</script>')
html+="""<script>
setTimeout(()=>{
 function check(ok,why){if(!ok)throw Error(why)}
 check(el('decision').textContent==='BUY','decision')
 el('copyPlan').click()
 check(ticket.entry.value==100&&ticket.stop.value==98.5&&ticket.target.value==103.3,'levels')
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
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    file=pathlib.Path(d)/'test.html'
    file.write_text(html,encoding='utf8')
    r=subprocess.run([r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe','--headless','--disable-gpu','--no-first-run','--user-data-dir='+d,'--virtual-time-budget=1000','--dump-dom',file.as_uri()],capture_output=True,timeout=30)
    assert b'<title>PASS panel</title>' in r.stdout, r.stdout[:360]
    print('PASS panel, stop methods, exchange change, delayed quote and paper ticket')
