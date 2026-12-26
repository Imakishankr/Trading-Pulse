'use strict'
;(()=>{
const viewer=document.documentElement.hasAttribute('data-viewer')
const $=id=>document.getElementById(id)
const node=(tag,text='',cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n}
const fmt=n=>Number.isFinite(n)?n.toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2}):'—'
const pct=n=>Number.isFinite(n)?(n>0?'+':'')+fmt(n)+'%':'—'
const tone=n=>n>0?'up':n<0?'down':'muted'
const ts=(t,day=false)=>new Date(t*1000).toLocaleString('en-GB',{timeZone:'Asia/Kolkata',hour:'2-digit',minute:'2-digit',hour12:false,...(day?{day:'2-digit',month:'short'}:{})})
const pad=n=>String(n).padStart(2,'0')
let data=null, offset=0, selected=0, multiple=false, span=0, activeSector=0, busy=false, connected=false, feedError=false, timer
const now=()=>Math.floor(Date.now()/1000)+offset
const status=r=>!r.stamp?'Unavailable':(r.failed?'Cached · ':'')+ts(r.stamp,true)+' · '+(now()-r.stamp>30?'Delayed':'Recent')
const icons=['M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z','M5 3h14v18l-7-5-7 5z','M4 7h16M4 17h16M9 4v6M15 14v6','M4 3h16v18H4z M8 8h8 M8 12h8 M8 16h4','M6 3h14v18H6z M3 7h5 M3 12h5 M3 17h5','M3 3v18h18 M6 16l5-7 4 3 6-8','M2 12h5l3-9 4 18 3-9h5','M3 9V3h6 M15 3h6v6 M3 15v6h6 M15 21h6v-6 M3 12h18','M3 20h18 M5 17V9 M12 17V4 M19 17v-5','M3 7h18v13H3z M8 7V4h8v3 M3 12h18 M11 11v3h2v-3','M4 17h16l-2-4V9a6 6 0 0 0-12 0v4z M10 20h4']
const links=[...document.querySelectorAll('#links a')]
links.forEach((link,i)=>link.insertAdjacentHTML('afterbegin','<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"><path d="'+icons[i]+'"/></svg>'))
function route(){
 if(viewer){plot();return}
 const requested=location.hash.slice(1)||'overview'
 const id=window.deskRoute?window.deskRoute(requested):requested
 const view=id==='alerts'?'alerts':id==='positions'?'positions':id==='scanner'?'scanner':id==='system'?'system':id==='journal'?'ledger':['watch','ticketBox','strategyPanel'].includes(id)?'desk':'overview'
 for(const name of ['alerts','positions','scanner','system','ledger','desk','overview'])$(name).hidden=name!==view
 $('hours').hidden=view!=='desk'
 $('title').textContent=({alerts:'Market alerts',positions:'My portfolio',scanner:'Stock scanner',overview:'Market overview',ledger:'Trade journal',desk:'Trading desk',system:'System health'})[view]
 links.forEach(a=>a.classList.toggle('active',a.hash==='#'+id))
 if(view==='desk'&&id!=='watch')$(id).scrollIntoView()
 else window.scrollTo(0,0)
 if(view==='overview')plot()
}
function theme(light){
 document.documentElement.classList.toggle('light',light)
 $('theme').textContent=light?'Dark theme':'Light theme'
}
try{theme(localStorage.getItem('pulseTheme')==='light')}catch{}
$('theme').onclick=()=>{
 const light=!document.documentElement.classList.contains('light')
 theme(light);try{localStorage.setItem('pulseTheme',light?'light':'dark')}catch{}
}
function metrics(id,rows){
 $(id).replaceChildren(...rows.map(([label,text,cls])=>{
  const box=node('div',label);box.append(node('strong',text,cls||''));return box
 }))
}
function connection(ok){
 connected=ok
 if(viewer){
  $('health').textContent=ok?'●  Feed connected':'●  Feed unavailable'
  $('health').className=ok?'good':'bad'
  $('warning').hidden=ok
  $('warning').textContent='Cannot update the market feed. Displayed values may be stale.'
  return
 }
 $('health').textContent=ok?'●  Server connected':'●  Server offline'
 $('health').className=ok?'good':'bad'
 $('warning').hidden=ok&&!feedError
 $('warning').textContent=!ok?'Connection lost. Figures may be stale. Verify the tunnel and service before trading.':'Overview refresh failed. Last known values may be stale.'
 if(!ok){$('engine').textContent='No heartbeat · Reconnect to verify strategy status';$('start').disabled=true;$('halt').disabled=true}
}
window.addEventListener('pulseOffline',()=>connection(false))
window.addEventListener('pulseState',e=>{
 const s=e.detail,p=s.paper
 $('engine').textContent=s.cycleAge==null?'Waiting for first strategy cycle':('Last strategy cycle · '+s.cycleAge+'s ago'+(s.cycleAge>45?' · Check service logs':'')+(s.error?' · '+s.error:''))
 $('engine').className=s.cycleAge>45||s.error?'warn':'muted'
 if(!connected)summary()
 connection(true)
 if(!p)return
 metrics('paper',[['Realized today',money(p.gross),tone(p.gross)],['Unrealized',money(p.unrealized),tone(p.unrealized)],['Position value',money(p.value)],['Priced exits today',String(p.closed)]])
 $('paperNote').textContent=(p.open||0)+' open · '+(p.waiting||0)+' waiting · Gross before costs'
 $('positionLink').href='#positions';$('positionLink').textContent='My portfolio →'
 if(s.positions&&s.risk){
  const r=s.risk
  metrics('capitalStats',[['Equity',money(p.equity)],['Available cash',money(r.cash)],['Orders reserved',money(r.held)],['Invested at cost',money(r.invested)]])
  metrics('performanceStats',[['Realized',money(p.realized),tone(p.realized)],['Unrealized',money(p.unrealized),tone(p.unrealized)],['Total return',p.equity==null?'—':pct(100*(p.equity/p.starting-1))],['Win rate · '+p.trades+' exits',p.trades?(100*p.wins/p.trades).toFixed(1)+'%':'—']])
  $('accountNote').textContent='Starting cash '+money(p.starting)+' · Risk available '+money(r.remaining)+' of '+money(r.cap)+' today · Since portfolio launch'+(p.equity==null?' · Waiting for current prices':'')+(p.unresolved?' · '+p.unresolved+' unpriced exits excluded':'')
  $('portfolioLink').textContent='My portfolio · '+s.positions.length+' active · '+money(r.cash)+' available →'
  $('holdingCount').textContent='Active trades · '+s.positions.length+' / '+p.maxPositions
 }
 $('armed').textContent=s.armed?'Live enabled':'Live locked'
 $('armed').className=s.armed?'bad':'good'
})
function tick(){
 if(document.hidden)return
 const t=now(),d=new Date(t*1000)
 $('localTime').textContent=d.toLocaleString('en-GB',{timeZone:'Asia/Kolkata',weekday:'short',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false}).toUpperCase()+' IST'
 if(!data)return
 const left=Math.max(0,data.schedule.until-t)
 if(!left&&$('marketNotices'))$('marketNotices').hidden=true
 $('session').textContent=left?(data.schedule.inside?'Scheduled close in ':'Next scheduled open in ')+[Math.floor(left/3600),Math.floor(left%3600/60),left%60].map(pad).join(':'):'Updating schedule…'
}
const paint=['var(--mint)','var(--blue)','var(--gold)']
function path(points,x,y){return points.map(([t,p],i)=>(i?'L':'M')+x(t).toFixed(2)+' '+y(p).toFixed(2)).join(' ')}
function benchmarks(){
 $('benchmarks').replaceChildren(...data.indices.map((r,i)=>{
  const btn=node('button',r.name,'bench'+(i===selected&&!multiple?' selected':''))
  btn.append(node('strong',fmt(r.price)),node('span',pct(r.pct),tone(r.pct)),node('small','  '+status(r)))
  btn.onclick=()=>{selected=i;multiple=false;benchmarks();plot()}
  if(r.points?.length>1){
   const points=r.points,vals=points.map(a=>a[1]),min=Math.min(...vals),max=Math.max(...vals)
   const line=path(points,t=>98*(t-points[0][0])/(points.at(-1)[0]-points[0][0]||1),v=>37-34*(v-min)/(max-min||1))
   btn.insertAdjacentHTML('beforeend','<svg viewBox="0 0 100 40" class="'+tone(r.pct)+'"><path d="'+line+'" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>')
  }
  return btn
 }))
}
function plot(){
 if(!data||$('overview').hidden)return
 $('compareIndex').classList.toggle('subtle',!multiple);$('focus').classList.toggle('subtle',multiple)
 const box=$('plot'),target=data.indices[selected]
 $('plotTitle').textContent=multiple?'Change vs previous close':target.name+' · Intraday'
 const source=(multiple?data.indices:[target]).filter(q=>q.points?.length)
 box.replaceChildren();$('cursor').textContent='';$('chartDate').textContent=''
 if(!source.length){box.textContent='No intraday data available.';return}
 const end=Math.max(...source.map(q=>q.stamp)),day=ts(end,true).slice(0,6)
 const series=source.map(q=>({name:q.name,points:q.points.filter(([t])=>ts(t,true).slice(0,6)===day&&(!span||t>=end-span*60)).map(([t,p])=>[t,multiple?(p/q.previous-1)*100:p]),color:multiple?paint[data.indices.indexOf(q)]:q.pct<0?'var(--red)':'var(--mint)'})).filter(s=>s.points.length)
 const all=series.flatMap(s=>s.points),start=Math.min(...all.map(v=>v[0])),values=all.map(v=>v[1])
 const lo=Math.min(...values),hi=Math.max(...values),padY=(hi-lo||1)*.08
 const W=Math.max(240,box.clientWidth),width=W-82,x=t=>6+width*(t-start)/(end-start||1),y=p=>10+200*(hi+padY-p)/(hi-lo+2*padY)
 $('chartDate').textContent=day+' · IST'
 const label=v=>multiple?pct(v):fmt(v)
 let svg='<svg role="img" aria-label="Session price chart" viewBox="0 0 '+W+' 244" style="font:11px system-ui;fill:var(--dim)">'
 for(let i=0;i<=4;i++){
  const v=lo+(hi-lo)*i/4,yy=y(v)
  if(hi!==lo||i===2)svg+='<path stroke="var(--line)" d="M6 '+yy+'h'+width+'"/><text x="'+(width+12)+'" y="'+(yy+4)+'">'+label(v)+'</text>'
  if(i% (width<290?2:1)===0)svg+='<text x="'+(6+width*i/4)+'" y="235" text-anchor="'+(i?'middle':'start')+'">'+ts(start+(end-start)*i/4)+'</text>'
 }
 for(const s of series){
  const d=path(s.points,x,y),last=s.points.at(-1)
  if(!multiple)svg+='<defs><linearGradient id="fade" x2="0" y2="1"><stop stop-color="'+s.color+'" stop-opacity=".22"/><stop offset="1" stop-color="'+s.color+'" stop-opacity="0"/></linearGradient></defs><path fill="url(#fade)" d="'+d+' L'+x(last[0])+' 210 L6 210 Z"/>'
  svg+='<path d="'+d+'" stroke="'+s.color+'" stroke-width="2" fill="none"/><circle r="3" fill="'+s.color+'" cx="'+x(last[0])+'" cy="'+y(last[1])+'"/>'
 }
 box.innerHTML=svg+'<path id="crosshair" stroke="var(--dim)" stroke-dasharray="3 3"/></svg>'
 function inspect(t){
  $('cursor').replaceChildren(...series.map(s=>{
   const pt=t==null?s.points.at(-1):s.points.findLast(p=>p[0]<=t)
   const labelText=pt&&(t==null||t-pt[0]<90)?ts(pt[0])+'  '+label(pt[1]):'—'
   const text=node('span',s.name+'  '+labelText+'    ');text.style.cssText='display:inline-block;margin-right:14px;color:'+s.color;return text
  }))
 }
 inspect(null)
 box.onpointermove=e=>{const xx=Math.min(width,Math.max(0,e.clientX-box.getBoundingClientRect().left-6));$('crosshair').setAttribute('d','M'+(6+xx)+' 6V210');inspect(start+(end-start)*xx/width)}
 box.onpointerleave=()=>{$('crosshair')?.removeAttribute('d');inspect(null)}
}
function marketWire(feed){
 const box=$('marketWire')
 if(!box||viewer)return
 box.hidden=false
 const items=feed?.items||[],sources=feed?.sources||[]
 const health=$('wireHealth')
 health.textContent=sources.length?sources.filter(x=>x.ok).length+' / '+sources.length+' feeds current · IST':'Feeds unavailable'
 const key=JSON.stringify(feed||null)
 if(box.wireKey===key)return
 box.wireKey=key
 $('wireSources').replaceChildren(...sources.map(x=>node('span',x.source+' · '+(x.ok?'Checked ':'Delayed · last success ')+(x.checked?ts(x.checked,true):'—'))))
 for(const id of ['wireLead','wireList','wireMore'])$(id).replaceChildren()
 if(!items.length){$('wireLead').append(node('p','Waiting for dated headlines. Calendar notices are separate.'));return}
 const lead=items.find(x=>x.breaking)||items.find(x=>x.source==='ET'&&now()-x.stamp<10800)||items[0]
 const ordered=[lead]
 for(const x of items)if(!ordered.some(i=>i.source===x.source))ordered.push(x)
 for(const x of items)if(!ordered.includes(x))ordered.push(x)
 ordered.forEach((x,i)=>{
  const a=node('a')
  a.href=x.link;a.target='_blank';a.rel='noopener noreferrer';a.referrerPolicy='no-referrer'
  const tag=node('small')
  if(x.breaking)tag.append(node('b','BREAKING','wireFlash'))
  tag.append([x.source,x.symbol,x.tone,x.event,ts(x.stamp,true)].filter(Boolean).join(' · '))
  a.append(tag,node(i?'span':'strong',x.title))
  $(i===0?'wireLead':i<4?'wireList':'wireMore').append(a)
 })
}
function render(){
 const d=data
 marketWire(d.news)
 const notices=$('marketNotices'),lines=d.schedule.notices||[]
 if(notices){
  if(notices.dataset.key!==JSON.stringify(lines)){
   notices.dataset.key=JSON.stringify(lines)
   notices.replaceChildren(...lines.map((line,i)=>node(i?'span':'strong',line)))
  }
  notices.hidden=!lines.length
 }
 tick();benchmarks();plot()
 $('feed').textContent=d.loading?'Updating · '+d.loaded+'/'+d.sources:'Last scan '+ts(d.finished)+' IST'+(d.failures?' · '+d.failures+' failed':'')
 if(!viewer)$('build').textContent='Pulse v'+d.version
 function describe(){const r=d.sectors[activeSector];$('sectorInfo').textContent=r.name+' · '+fmt(r.price)+' · '+status(r)}
 $('sectors').replaceChildren(...d.sectors.map((r,i)=>{
  const b=node('button',r.name)
  b.append(node('strong',pct(r.pct),tone(r.pct)))
  if(Number.isFinite(r.pct)&&!r.failed)b.style.background='color-mix(in srgb,var('+(r.pct>=0?'--mint':'--red')+') '+Math.min(33,8+Math.abs(r.pct)*12)+'%,var(--soft))'
  if(r.failed||now()-r.stamp>180)b.append(node('small',r.failed?'Cached / failed':'Delayed'))
  b.onclick=()=>{activeSector=i;describe()};return b
 }));describe()
 const context=d.context
 const mood=$('mood'),relative=$('relative')
 if(mood&&relative){
  const score=context?.score
  mood.replaceChildren(node('strong',context?.label||'Waiting for coverage',tone(score)))
  if(Number.isFinite(score)){
   mood.append(node('span',(score>0?'+':'')+score+' / 100 · '+context.count+' recent','muted'))
   const meter=document.createElement('meter')
   meter.min=-100;meter.max=100;meter.value=score;meter.setAttribute('aria-label','Breadth score')
   mood.append(meter)
  }
  relative.replaceChildren(...(context?.sectors||[]).map((r,i)=>{
   const row=node('div','','flex')
   row.append(node('span',(i+1)+' · '+r.name),node('small',pct(r.change)),node('b',(r.spread>0?'+':'')+fmt(r.spread),tone(r.spread)))
   return row
  }))
  if(!relative.childElementCount)relative.textContent='Waiting for recent benchmark and sector quotes.'
 }
 const n=d.advancing+d.declining+d.unchanged
 $('coverage').textContent=n+' / '+d.total+' NSE · ≤3 min at scan'
 const strip=node('div','','breadthbar')
 for(const [value,color] of [[d.advancing,'var(--mint)'],[d.unchanged,'var(--dim)'],[d.declining,'var(--red)']]){
  const part=node('div');part.style.cssText='background:'+color+';width:'+100*value/(n||1)+'%';strip.append(part)
 }
 $('breadth').replaceChildren(strip,node('span',n?d.advancing+' advancing   ·   '+d.unchanged+' flat   ·   '+d.declining+' declining':'No recent sample. Delayed and failed quotes excluded.','muted'))
 $('sample').textContent=d.symbols.join(' · ')
 for(const [id,rows] of [['winners',d.gainers],['losers',d.losers]]){
  $(id).replaceChildren(...rows.map(r=>{
   const b=node('button',r.name,'move');b.append(node('small',money(r.price)),node('b',pct(r.pct),tone(r.pct)))
   b.title='Load '+r.name+' · '+status(r)
   b.onclick=()=>{if(viewer||window.rights&&!rights.includes('paper')){location.href='/charts#'+encodeURIComponent(r.name+'.NS');return}
    if(ticket.entry.value&&!confirm('Replace the draft ticket with '+r.name+'?'))return
    $('exchange').value='NSE';$('stock').value=r.name;changeStock();location.hash='strategyPanel'}
   return b
  }))
  if(!rows.length)$(id).append(node('small','No qualifying stocks'))
 }
 if(viewer){
  $('publicFeeds').replaceChildren(...d.indices.map(r=>{
   const row=node('div','','flex');row.append(node('b',r.name),node('small',status(r)));return row
  }));return
 }
 metrics('vitals',[['Service uptime',Math.floor(d.uptime/3600)+'h '+Math.floor(d.uptime%3600/60)+'m'],['Version',d.version],['Sources checked',d.loaded+' / '+d.sources],['Failed sources',String(d.failures),d.failures?'warn':'good']])
 $('feeds').replaceChildren(...[...d.indices,...d.sectors].map(r=>{const row=node('div',r.name);row.append(node('span',status(r),r.failed||!r.stamp||now()-r.stamp>30?'warn':'good'));return row}))
}
function qualityPanel(q){
 if(viewer||!$('exchangeProbes'))return
 const area=$('exchangeProbes')
 area.replaceChildren()
 const stream=q?.stream
 $('qualitySession').textContent=q?[q.status,q.now?'Updated '+ts(q.now,true)+' IST':'','Public · Yahoo Finance',
  q.retries?'History retry pending':'',stream?'Kite · '+stream.status+' · '+stream.disconnects+' disconnects · '+stream.dropped+' discarded since restart':''].filter(Boolean).join('  /  '):'Recorder unavailable'
 for(const r of q?.rows||[]){
  const card=node('article')
  const age=x=>x==null?'—':x+'s'
  const line=(name,value,cls='')=>{
   const row=node('div',name,'probeLine')
   row.append(node('strong',value,cls));card.append(row)
  }
  card.append(node('strong',r.instrument+' · '+r.day),node('p',r.full?'All polling slots recorded':r.slots?'Partial session':'No live samples'))
  line('Last sample',r.sampled?r.last+' · '+ts(r.sampled)+' IST':'—',r.last==='fresh'?'good':'muted')
  line('Polling slots',r.slots+' / 750')
  line('Fresh samples',String(r.fresh??0))
  line('Age · median / p95',age(r.median)+' / '+age(r.p95),r.p95>30?'warn':'')
  line('Stale / errors',r.stale+' / '+r.errors,r.stale||r.errors?'warn':'')
  line('Outage episodes',r.failures)
  line('Minutes missing',r.missing+' / '+r.expected,r.missing?'warn':'')
  const prior=q.prior?.[r.instrument]
  if(prior){
   card.append(node('p','Previous session · '+prior.day))
   line('Polling slots',prior.slots+' / 750')
   line('Age · median / p95',age(prior.median)+' / '+age(prior.p95))
   line('Stale / errors / gaps',prior.stale+' / '+prior.errors+' / '+prior.missing)
  }
  card.append(node('p','Previous 365 days'))
  line('Minute bars',r.minuteBars.toLocaleString('en-IN'))
  line('Daily · raw / adjusted',r.raw+' / '+r.adjusted)
  line('Corporate actions',r.actions)
  if(r.streamBars)line('Kite sampled bars · '+r.day,r.streamBars)
  area.append(card)
 }
}
async function load(){
 if(document.hidden||(!viewer&&$('overview').hidden&&$('system').hidden)||busy||window.rights&&!rights.includes('dashboard'))return
 clearTimeout(timer);busy=true
 try{
  const r=await fetch(viewer?'/view/data':'/overview',{signal:AbortSignal.timeout(7000)})
  if(r.status===401){location.replace('/');return}
  if(!r.ok)throw Error()
  const d=await r.json()
  if(!Array.isArray(d.indices))throw Error()
  qualityPanel(d.quality)
  offset=d.now-Math.floor(Date.now()/1000);data=d;feedError=false;render()
 }catch{qualityPanel(null);marketWire(null);feedError=true;$('feed').textContent='Feed unavailable';if($('marketNotices'))$('marketNotices').hidden=true}
 finally{busy=false;connection(viewer?!feedError:connected);timer=setTimeout(load,data?.loading?2000:15000)}
}
$('focus').onclick=()=>{multiple=false;benchmarksIfReady()}
$('compareIndex').onclick=()=>{multiple=true;benchmarksIfReady()}
function benchmarksIfReady(){if(data){benchmarks();plot()}}
$('zoom').onclick=e=>{if(e.target.dataset.min!=null){span=+e.target.dataset.min;for(const b of $('zoom').querySelectorAll('button'))b.classList.toggle('chosen',+b.dataset.min===span);plot()}}
$('reload').onclick=load
function resumeOverview(){
 clearTimeout(timer)
 if(!document.hidden&&(viewer||!$('overview').hidden||!$('system').hidden))load()
}
document.addEventListener('visibilitychange',resumeOverview)
window.addEventListener('hashchange',()=>{route();resumeOverview()});window.addEventListener('resize',plot)
route();tick();setInterval(tick,1000);load()
})()
