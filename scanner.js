'use strict'
;(()=>{
 const node=(tag,text='',cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n}
 const opened=new Set()
 const feedback=node('p','','muted scanFeedback')
 el('scanCount').parentElement.after(feedback)
 const minuteIST=t=>Math.floor((t+19800)/60)%1440
 function explain(){
  const recent=rows.filter(r=>r.recent)
  const missing=rows.filter(r=>!r.stamp).length
  const late=rows.length-recent.length-missing
  const summary=recent.length+' recent'+(late?' · '+late+' delayed or cached':'')+(missing?' · '+missing+' unavailable':'')
  if(!rows.length)return 'Waiting for public quotes…'
  if(!recent.length)return summary+'. Rankings need quotes within 30 seconds during market hours.'
  const ready=recent.filter(r=>r.ready)
  if(!ready.length&&minuteIST(received)<725){
   const count=Math.max(0,Math.floor((minuteIST(received)-555)/5))
   return summary+' · Warming up '+count+'/34 · Earliest ranking 12:05 IST.'
  }
  if(!ready.length)return summary+'. Waiting for 34 consecutive candles on both timeframes and valid volume.'
  return summary+' · '+ready.length+' ready'+(ready.some(r=>r.score)?'':'. No recent stocks agree across both timeframes.')
 }
 let rows=[],busy=false,next,received=0
 const active=()=>(window.deskRoute?deskRoute(location.hash.slice(1)):location.hash.slice(1))==='scanner'&&!document.hidden
 const date=t=>new Date(t*1000).toLocaleString('en-GB',{timeZone:'Asia/Kolkata',day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false})
 const trend=r=>r.direction>0?'Bullish':r.direction<0?'Bearish':r.ready?'Mixed':'Incomplete'
 function review(symbol){
  if(['entry','limit','stop','target'].some(k=>ticket[k].value)&&!confirm('Replace the current ticket draft with a new paper review?'))return
  el('exchange').value='NSE'
  el('stock').value=symbol
  changeStock()
  el('preset').value='ema,rsi'
  el('preset').dispatchEvent(new Event('change',{bubbles:true}))
  location.hash='strategyPanel'
 }
 const columns=[['Stock','symbol'],['Price','price'],['Day %','change'],['Trend · votes','score'],['1m / 5m'],['Rel. volume','ratio'],['Range'],['Quote IST','stamp'],['Actions']]
 let ascending=false,expanded=false
 const finite=Number.isFinite
 for(const label of ['Fast movers','BUY','SELL','WAIT','Positive','Negative','Neutral','No coverage'])el('scanFilter').add(new Option(label))
 el('scanSort').add(new Option('3m speed · ATR','speed'))
 const mover=r=>r.recent&&r.mover?r.mover:{side:'WAIT',reason:'Fresh data unavailable'}
 const moveText=m=>finite(m.speed)?(m.move>0?'+':'')+m.move.toFixed(2)+'% · '+m.speed.toFixed(2)+' ATR':''
 function movers(){
  const ranked=rows.filter(r=>finite(mover(r).speed)).sort((a,b)=>b.mover.speed-a.mover.speed)
  const picks=ranked.filter(r=>r.mover.side!=='WAIT')
  el('moverCount').textContent=ranked.length+' measured · '+picks.length+' setups'
  const box=el('moverLeaders')
  box.replaceChildren()
  for(const r of picks.slice(0,3)){
   const m=r.mover,btn=node('button','','subtle')
   btn.append(node('strong',r.symbol+' · '+m.side,m.side==='BUY'?'up':'down'),
    node('span',moveText(m)),node('small','Entry '+cash(m.entry)+' · Stop '+cash(m.stop)+' · Target '+cash(m.target)))
   btn.onclick=()=>{
    el('scanSearch').value=r.symbol
    el('scanFilter').value='All stocks'
    expanded?opened.delete(r.symbol):opened.add(r.symbol)
    draw()
    el('scanInfo-'+r.symbol)?.closest('tr')?.previousElementSibling?.scrollIntoView({block:'center'})
   }
   box.append(btn)
  }
  if(!picks.length)box.append(node('span',ranked.length?'WAIT · No move passed all checks.':'WAIT · Need fresh quotes and 21 consecutive closed minutes.','muted'))
 }
 for(const btn of el('moverTools').children)btn.onclick=()=>{
  el('scanFilter').value=btn.dataset.mode
  el('scanSearch').value=''
  el('scanFresh').checked=false
  el('scanSort').value=btn.dataset.mode==='All stocks'?'score':'speed'
  ascending=false
  draw()
 }
 const cash=x=>finite(x)?money(x):'—'
 const shade=x=>x>0?'up':x<0?'down':'muted'
 const fastTime=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Kolkata',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false})
 function frameLabel(f){
  const votes=['ema','rsi','macd','vwap'].map(k=>f?.votes?.[k])
  if(!votes.every(finite))return '—'
  const total=votes.reduce((sum,x)=>sum+x,0)
  return total>=2?'↑':total<=-2?'↓':'·'
 }
 function detailFor(r){
  const section=node('div','','scanDetail')
  const m=mover(r)
  section.append(node('strong','Paper · '+m.side+' · '+m.reason))
  const tone=r.sentiment
  if(tone?.count){
   section.append(node('strong','News · '+tone.label+' · '+(tone.mixed?'Mixed reports':tone.official?'Exchange evidence':'Context only')),
    node('span',tone.source+' · '+date(tone.stamp)+' IST · '+tone.title))
  }else section.append(node('span','No matched stock news in the last 6 hours.'))
  if(finite(m.speed))section.append(node('span','3m '+moveText(m)+' · ATR(14) '+cash(m.atr)))
  if(m.side!=='WAIT')section.append(node('span','Entry '+cash(m.entry)+' · Stop loss '+cash(m.stop)+' · Target '+cash(m.target)+' · Risk/share '+cash(m.risk)))
  const market=node('div','','scanFacts')
  const facts=[['Previous close',cash(r.previous)],['Day low / high',cash(r.low)+' / '+cash(r.high)],
   ['Day volume',finite(r.volume)?r.volume.toLocaleString('en-IN'):'—'],['1m close',cash(r.close)],
   ['Prior 20m low / high',cash(r.floor)+' / '+cash(r.ceiling)],['Last trade IST',r.stamp?date(r.stamp):'Unavailable']]
  for(const [label,value] of facts){
   const fact=node('div');fact.append(node('small',label),node('strong',value));market.append(fact)
  }
  section.append(market)
  for(const [i,f] of (r.frames||[]).entries()){
   const line=node('div','','indicatorLine')
   line.append(node('strong',(i?'5m':'1m')+' · '+(f.closed||'—')))
   for(const k of ['ema','rsi','macd','vwap']){
    const value=f.values[k],vote=f.votes[k]
    const cell=node('div')
    cell.append(node('small',k==='ema'?'EMA 9 / 21':k==='macd'?'MACD hist.':k.toUpperCase()),
      node('span',(Array.isArray(value)?value.join(' / '):value??'—')+' '+({1:'↑','-1':'↓',0:'·'}[vote]||''),r.recent?shade(vote):'muted'))
    line.append(cell)
   }
   section.append(line)
  }
  if(!r.recent||!r.ready)section.append(node('small',!r.recent?'No active signal. Readings are historical or unavailable.':'Incomplete candles or volume. Ranking withheld.'))
  return section
 }
 function card(r){
  const tr=node('tr','','scanStock')
  function cell(value,cls=''){
   const td=node('td','',cls)
   td.dataset.label=columns[tr.children.length][0]
   td.append(value)
   tr.append(td)
   return td
  }
  const toggle=node('button',r.symbol,'scanToggle')
  toggle.dataset.focus=r.symbol
  const detail=node('tr','','scanExtra'),body=node('td')
  body.colSpan=columns.length;detail.append(body)
  body.id='scanInfo-'+r.symbol
  toggle.setAttribute('aria-controls',body.id)
  function show(on){
   detail.hidden=!on
   toggle.setAttribute('aria-expanded',String(on))
   if(on&&!body.firstChild)body.append(detailFor(r))
  }
  show(expanded?!opened.has(r.symbol):opened.has(r.symbol))
  toggle.onclick=()=>{
   if(opened.has(r.symbol))opened.delete(r.symbol);else opened.add(r.symbol)
   show(detail.hidden)
  }
  const stock=cell(toggle),m=mover(r)
  stock.append(node('small',m.side+(finite(m.speed)?' · '+m.speed.toFixed(2)+' ATR':''),m.side==='WAIT'?'muted':m.side==='BUY'?'up':'down'))
  if(m.side!=='WAIT')stock.append(node('small','Stop '+cash(m.stop)))
  const tone=r.sentiment?.label||'No coverage'
  stock.append(node('small','News · '+tone,tone==='Positive'?'up':tone==='Negative'?'down':'muted'))
  cell(cash(r.price),'numeric')
  cell(finite(r.change)?(r.change>0?'+':'')+r.change.toFixed(2)+'%':'—','numeric '+shade(r.change))
  const status=!r.stamp?'Unavailable':r.cached?'Cached':!r.recent?'Delayed / closed':!r.ready&&minuteIST(received)<725?'Warming up':trend(r)
  const signal=cell(node('strong',status,r.recent?shade(r.direction):'muted'))
  signal.append(node('small',r.recent&&r.score?r.score+'/8 votes':'Unranked'))
  const frames=r.frames||[]
  const frameCell=cell(r.recent?[0,1].map(i=>frameLabel(frames[i])).join(' / '):'—','frameVotes')
  frameCell.append(node('small','RSI '+[0,1].map(i=>frames[i]?.values?.rsi?.toFixed(1)??'—').join(' / ')))
  cell(finite(r.ratio)?r.ratio.toFixed(2)+'×':'—',r.recent&&r.unusual?'warn':'')
  cell(r.event||'—',r.recent&&r.event?shade(r.event==='Breakout'?1:-1):'muted')
  const stamp=cell(r.stamp?fastTime.format(r.stamp*1000):'—')
  if(r.stamp)stamp.append(node('small',r.recent?'Recent':date(r.stamp).slice(0,6)))
  const actions=node('div','','scanTools'),add=node('button','+ Watchlist','subtle'),list=el('listName').value
  add.title='Save to '+list
  add.disabled=!list
  add.onclick=async()=>{
   add.disabled=true
   el('scanMsg').textContent=await window.saveScanStock(list,r.symbol)?r.symbol+' saved to '+list:'Could not save. Check the watchlist capacity and connection.'
   add.disabled=false
  }
  if(!window.rights||rights.includes('watchlists'))actions.append(add)
  if((!window.rights||rights.includes('paper'))&&r.recent&&!m.withheld&&r.direction===1&&r.score){
   const paper=node('button','Paper review')
   paper.onclick=()=>{if(active()&&r.stamp+30>=received+(performance.now()-loaded)/1000)review(r.symbol);else poll()}
   actions.append(paper)
  }
  for(const btn of actions.children)btn.dataset.focus=r.symbol+'-'+btn.textContent
  cell(actions)
  return [tr,detail]
 }
 const qualified=r=>r.recent&&r.ready&&r.direction===1&&r.score>=6
 function discovery(){
  const ready=rows.filter(r=>r.recent&&r.ready)
  const n=ready.length,up=ready.filter(r=>r.direction===1).length,down=ready.filter(r=>r.direction===-1).length
  el('regime').textContent=n<20?'Regime unavailable':up>=n*.6?'Bullish breadth':down>=n*.6?'Bearish breadth':'Mixed breadth'
  el('breadthDetail').textContent=n+' ready · '+up+' bullish · '+down+' bearish · '+(n-up-down)+' mixed'
  const picks=rows.filter(qualified)
  el('showPicks').textContent='Shortlist ('+picks.length+')'
  el('leaders').textContent=picks.slice(0,3).map(r=>r.symbol+' '+r.score+'/8').join(' · ')||'No qualifying stocks'
 }
 el('showPicks').onclick=()=>{el('scanFilter').value='Shortlist';el('scanSearch').value='';draw()}
 function draw(){
  movers()
  discovery()
  const filter=el('scanFilter').value,query=el('scanSearch').value.trim().toUpperCase()
  const sort=el('scanSort').value
  const matches=rows.filter(r=>r.symbol.includes(query)&&(!el('scanFresh').checked||r.recent)&&(
   filter==='All stocks'||filter===(r.sentiment?.label||'No coverage')||(filter==='Delayed / unavailable'&&!r.recent)||r.recent&&(
   (filter==='Fast movers'&&mover(r).speed>=1.5)||filter===mover(r).side||
   (filter==='Shortlist'&&qualified(r))||filter===trend(r)||filter===r.event||
   (filter==='High agreement'&&r.ready&&r.score>=7&&r.ratio>=1.5)||
   (filter==='Volume ≥ 2×'&&r.unusual)||(filter==='Ranked'&&r.score))))
  matches.sort((a,b)=>{
   if(!!a.recent!==!!b.recent)return a.recent?-1:1
   const x=sort==='speed'?mover(a).speed:a[sort],y=sort==='speed'?mover(b).speed:b[sort]
   if(x==null||y==null)return x==null&&y==null?a.symbol.localeCompare(b.symbol):x==null?1:-1
   return (ascending?1:-1)*(sort==='symbol'?x.localeCompare(y):x-y)||a.symbol.localeCompare(b.symbol)
  })
  el('scanCount').textContent=matches.length+' shown · '+rows.filter(r=>r.score&&r.recent).length+' ranked'
  feedback.textContent=explain()
  const host=el('scanRows'),focus=host.contains(document.activeElement)?document.activeElement.dataset.focus:null
  const table=node('table'),head=node('thead'),headers=node('tr'),body=node('tbody')
  for(const [label,key] of columns){
   const th=node('th')
   th.scope='col'
   if(key){
    const button=node('button',label+(sort===key?(ascending?' ↑':' ↓'):''),'scanHeader')
    button.dataset.focus='sort-'+key
    button.onclick=()=>{ascending=sort===key?!ascending:key==='symbol';el('scanSort').value=key;draw()}
    th.append(button)
    if(sort===key)th.setAttribute('aria-sort',ascending?'ascending':'descending')
   }else th.textContent=label
   headers.append(th)
  }
  head.append(headers);table.append(head,body)
  for(const r of matches)body.append(...card(r))
  el('sortDirection').textContent=ascending?'Ascending':'Descending'
  if(matches.length){
   host.replaceChildren(table)
   if(focus)[...host.querySelectorAll('[data-focus]')].find(b=>b.dataset.focus===focus)?.focus({preventScroll:true})
  }else{
   const reset=node('button','Clear filters','subtle')
   reset.onclick=()=>{el('scanFilter').selectedIndex=0;el('scanSearch').value='';el('scanFresh').checked=false;draw()}
   host.replaceChildren(node('p',rows.length?'No matching stocks.':'Waiting for quotes…'))
   if(rows.length)host.append(reset)
  }
 }
 el('scanFresh').onchange=()=>{
  if(el('scanFresh').checked&&el('scanFilter').value==='Delayed / unavailable')el('scanFilter').selectedIndex=0
  draw()
 }
 el('scanSort').onchange=()=>{ascending=el('scanSort').value==='symbol';draw()}
 el('sortDirection').onclick=()=>{ascending=!ascending;draw()}
 el('expandScan').onclick=()=>{
  expanded=!expanded;opened.clear()
  el('expandScan').textContent=expanded?'Collapse details':'Show all details'
  draw()
 }
 let research
 const percentMove=x=>Number.isFinite(x)?x.toFixed(2)+'%':'—'
 function performancePanel(){
  const input=[...el('costModel').querySelectorAll('input')]
  const box=el('qualityStats')
  box.replaceChildren()
  el('researchRecords').replaceChildren()
  if(input.some(x=>!x.checkValidity())){
   el('qualityStatus').textContent='Enter costs between 0 and 100 basis points per component.'
   return
  }
  const bps=input.reduce((a,x)=>a+x.valueAsNumber,0)
  const rate=bps/10000
  const pnl=([buy,sell])=>100*(sell*(1-rate)/(buy*(1+rate))-1)
  const days=(research?.grouped||[]).map(day=>day.map(pnl))
  const returns=days.flat()
  const n=returns.length,win=returns.filter(x=>x>0),loss=returns.filter(x=>x<0)
  const sum=a=>a.reduce((x,y)=>x+y,0)
  const avg=a=>a.length?sum(a)/a.length:null
  let equity=1,peak=1,dd=0
  const dailyWin=days.map(day=>day.filter(x=>x>0).length*100/day.length)
  for(const day of days){
   equity*=1+avg(day)/100
   peak=Math.max(peak,equity)
   dd=Math.max(dd,100*(1-equity/peak))
  }
  const states=research?.states||{}
  el('qualityStatus').textContent=(research?.checks||0)+' checkpoints · '+(research?.sessions||0)+' priced days · '+(states.pending||0)+' pending · '+(states.unpriced||0)+' unpriced · '+bps.toFixed(1)+' bps per side. '+(n<1000?'Insufficient forward evidence.':'Review results on unseen sessions.')+' No verified accuracy.'
  const stats=[['Wins',win.length+' / '+n],['Win rate',n?percentMove(100*win.length/n):'—'],
   ['Mean return',percentMove(avg(returns))],['Mean gain',percentMove(avg(win))],['Mean loss',percentMove(avg(loss))],
   ['Daily drawdown',n?percentMove(dd):'—'],
   ['Worst day win rate',days.length?percentMove(Math.min(...dailyWin)):'—'],
   ['Profit factor',loss.length?(sum(win)/-sum(loss)).toFixed(2):'—']]
  for(const [name,value] of stats){
   const card=node('div',name);card.append(node('strong',value));box.append(card)
  }
  const records=el('researchRecords')
  records.replaceChildren()
  for(const [symbol,t,state,buy,sell] of research?.records||[]){
   const result=state==='priced'?money(buy)+' → '+money(sell)+' · '+percentMove(pnl([buy,sell])):state
   records.append(node('p',date(t)+' · '+symbol+' · '+result))
  }
  if(!records.childElementCount)records.textContent='No observations yet.'
 }
 el('costModel').oninput=performancePanel
 function showResearch(data){
  research=data
  const picks=el('researchPicks')
  picks.replaceChildren()
  el('researchSkips').textContent=Object.entries(data?.reasons||{}).map(([k,v])=>k+' '+v).join(' · ')
  if(!data?.stamp)el('researchStatus').textContent=data?.status||'Observer unavailable'
  else{
   el('researchStatus').textContent='Last sample · '+date(data.stamp)+' IST · '+data.regime+' · '+data.ready+' complete · '+percentMove(data.breadth*100)+' advancing · '+data.picks.length+' matches'
   for(const r of data.picks){
    const d=node('details')
    d.append(node('summary',r.symbol+' · '+r.group+' · '+money(r.price)+' · '+r.votes+'/8 votes'+(r.repeat?' · already tracked':'')))
    d.append(node('p','5m / 15m / 60m / 20 sessions · '+[...r.moves,r.daily].map(percentMove).join(' / ')),
     node('p','Peer lead '+r.spread.toFixed(2)+' pp · Volume '+r.volume.toFixed(2)+'× · Prior hour support '+money(r.support)+' · Resistance '+money(r.resistance)))
    picks.append(d)
   }
  }
  performancePanel()
 }
 function learning(data){
  const box=el('learningRows'),compare=el('learningCompare')
  box.replaceChildren();compare.replaceChildren()
  const groups=Object.entries(data?.model||{})
  const blocked=groups.filter(([,v])=>v.decision==='Withheld').length
  el('learningStatus').textContent=!groups.length?'Learning history unavailable':
   'Prior 90 calendar days · '+blocked+' of 4 groups withheld · Learning keeps the base rules active'
  for(const [key,v] of groups){
   const card=node('div')
   card.append(node('strong',key+' · '+v.decision,v.decision==='Withheld'?'warn':''),
    node('small',v.samples+'/'+v.total+' priced · '+v.days+' sessions'),
    node('small',v.samples?v.wins+' net wins · Mean '+v.mean+' bps':'No priced history yet'))
   box.append(card)
  }
  for(const r of data?.comparison||[]){
   compare.append(node('p',r.side+' · '+r.group+' · '+r.priced+'/'+r.total+' priced · '+
    (r.priced?(100*r.wins/r.priced).toFixed(1)+'% net wins · ₹'+(r.net/100).toFixed(2):'Awaiting results')))
  }
  if(!compare.childElementCount)compare.textContent='No decisions recorded since activation.'
 }
 let ledger
 function outcomes(data){
  if(data&&ledger&&data.updated===ledger.updated&&el('outcomeSide').value===el('outcomePanel').dataset.side)return
  ledger=data
  learning(data)
  const side=el('outcomeSide').value,stats=el('outcomeStats'),history=el('outcomeRows')
  el('outcomePanel').dataset.side=side
  stats.replaceChildren();history.replaceChildren()
  el('outcomeCoverage').textContent=''
  const s=data?.stats?.[side]
  el('outcomeStatus').textContent=!data?'Tracker unavailable · results withheld':
   'All raw setups including withheld · '+date(data.updated)+' IST · '+(s?s.total+' signals · '+s.priced+' priced':'No signals yet')
  if(!s)return
  const price=n=>finite(n)?'₹'+(n/100).toFixed(2):'—'
  const rate=n=>s.priced?(100*n/s.priced).toFixed(1)+'%':'—'
  const metrics=[['Target hits',s.Target||0],['Stop hits',s.Stop||0],['Timed exits',s.Timed||0],
   ['Target rate',rate(s.Target||0)],['Net win rate',rate(s.wins)],['Net P&L',s.priced?price(s.net):'—']]
  for(const [label,value] of metrics){
   const tile=node('div',label);tile.append(node('strong',String(value)));stats.append(tile)
  }
  el('outcomeCoverage').textContent=(s.priced?'Gross '+price(s.gross)+' · Costs '+price(s.cost)+' · '+s.wins+' net wins · ':'')+
   ['Pending','Ambiguous','Missing','No fill','Too late'].map(k=>k+' '+(s[k]||0)).join(' · ')
  for(const [symbol,d,t,state,ref,stop,target,entry,exit,net,bar,tone,decision] of data.records){
   if(side!=='All'&&side!==d)continue
   const item=node('details')
   item.append(node('summary',date(t)+' · '+symbol+' '+d+' · '+(decision||'Before filter')+(tone?' · '+tone:'')+' · '+state+' · '+price(net)),
    node('p','Reference '+price(ref)+' · Entry '+price(entry)+' · Stop '+price(stop)+' · Target '+price(target)+
     ' · Exit '+price(exit)+(bar?' · Outcome bar '+date(bar)+' IST':'')))
   history.append(item)
  }
  if(!history.childElementCount)history.textContent='No matching signals among the latest 100.'
 }
 el('outcomeSide').onchange=()=>outcomes(ledger)
 let loaded=0,lastData,version,expiry
 function expireRows(){
  clearTimeout(expiry)
  const now=received+(performance.now()-loaded)/1000
  let delay=Infinity,changed=false
  for(const r of rows){
   if(!r.recent)continue
   const rollover=(Math.floor(r.stamp/60)+1)*60
   if(r.mover&&now>=rollover){r.mover=null;changed=true}
   if(r.mover)delay=Math.min(delay,rollover-now)
   if(now>r.stamp+30){r.recent=false;r.score=0;changed=true}
   else delay=Math.min(delay,r.stamp+30-now)
  }
  if(changed){lastData=null;draw()}
  if(Number.isFinite(delay))expiry=setTimeout(expireRows,Math.ceil(delay*1000)+20)
 }
 async function poll(){
  clearTimeout(next)
  if(!active()||busy)return
  busy=true
  const requested=performance.now()
  try{
   const res=await fetch('/scanner',{headers:version?{'X-Pulse-Scan':version}:{},signal:AbortSignal.timeout(6000)})
   if(res.status===401){location.replace('/');return}
   if(!res.ok)throw Error()
   const data=await res.json()
   if(Array.isArray(data.rows)){rows=data.rows;version=data.version;showResearch(data.research);outcomes(data.tracker)}
   else if(!version||version!==data.version)throw Error()
   const key=version||JSON.stringify(rows)
   received=data.now;loaded=requested
   el('scanStatus').textContent=(data.busy?'Scanning ':'Checked ')+data.done+'/'+data.total+' · '+date(received)+' IST'
   const viewKey=key+el('listName').value+Math.floor(received/300)
   if(viewKey!==lastData){draw();lastData=viewKey}
   expireRows()
  }catch{
   lastData=null;version=null;rows=[];showResearch(null);outcomes(null);draw();el('scanStatus').textContent='Scan unavailable · retrying'
  }finally{busy=false;if(active())next=setTimeout(poll,3000)}
 }
 el('scanSearch').oninput=draw
 el('scanFilter').onchange=()=>{
  if(el('scanFilter').value==='Delayed / unavailable')el('scanFresh').checked=false
  draw()
 }
 addEventListener('hashchange',poll)
 document.addEventListener('visibilitychange',poll)
 poll()
})()
