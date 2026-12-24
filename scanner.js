'use strict'
;(()=>{
 const node=(tag,text='',cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n}
 const opened=new Set()
 const feedback=node('p','','muted')
 el('scanCount').parentElement.after(feedback)
 const minuteIST=t=>Math.floor((t+19800)/60)%1440
 function explain(){
  const recent=rows.filter(r=>r.recent)
  const missing=rows.filter(r=>!r.stamp).length
  const summary=recent.length+' recent · '+(rows.length-recent.length-missing)+' delayed or cached · '+missing+' unavailable'
  if(!rows.length)return 'Waiting for public quotes…'
  if(!recent.length)return summary+'. Rankings need quotes within 30 seconds during market hours.'
  const ready=recent.filter(r=>r.ready)
  if(!ready.length&&minuteIST(received)<725){
   const count=Math.max(0,Math.floor((minuteIST(received)-555)/5))
   return summary+'. Warming up · '+count+' of 34 five-minute intervals elapsed. Rankings start at 12:05 IST at the earliest. Range and volume filters work earlier.'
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
 function card(r){
  const box=node('section','','card scanStock')
  const head=node('div','','scanTools')
  head.append(node('strong',r.symbol),node('b',r.price?money(r.price):'Unavailable'))
  box.append(head)
  if(r.stamp){
   const recent=r.recent&&r.stamp+30>=received
   head.append(node('b',(recent&&r.score?r.score+'/8 · ':'')+(r.recent&&!r.ready&&minuteIST(received)<725?'Warming up':trend(r)),recent&&r.direction?(r.direction>0?'up':'down'):'muted'))
   box.append(node('small',(recent?'Recent':r.cached?'Cached':'Delayed / closed')+' · '+date(r.stamp)+' IST','muted'))
   const detail=node('details')
   detail.open=opened.has(r.symbol)
   detail.ontoggle=()=>{if(detail.isConnected)detail.open?opened.add(r.symbol):opened.delete(r.symbol)}
   detail.append(node('summary',(r.event||'No range signal')+' · '+(r.ratio==null?'Volume unavailable':(r.unusual?'High volume ':'Volume ')+r.ratio.toFixed(2)+'×')))
   r.frames.forEach(({closed,values,votes},i)=>{
    detail.append(node('b',(i?'5m':'1m')+' · '+(closed||'—')))
    for(const k of ['ema','rsi','macd','vwap']){
     const v=values[k]
     detail.append(node('div',k.toUpperCase()+' '+(Array.isArray(v)?v.join(' / '):v??'—')+' '+({1:'↑','-1':'↓',0:'·'}[votes[k]]||'')))
    }
   })
   box.append(detail)
  }
  const actions=node('div','','scanTools'),add=node('button','+ Watchlist','subtle'),list=el('listName').value
  add.title='Save to '+list
  add.disabled=!list
  add.onclick=async()=>{
   add.disabled=true
   el('scanMsg').textContent=await window.saveScanStock(list,r.symbol)?r.symbol+' saved to '+list:'Could not save. Check the watchlist capacity and connection.'
   add.disabled=false
  }
  if(!window.rights||rights.includes('watchlists'))actions.append(add)
  if((!window.rights||rights.includes('paper'))&&r.recent&&r.direction===1&&r.score){
   const paper=node('button','Paper review')
   paper.onclick=()=>{if(active()&&r.stamp+30>=received+(performance.now()-loaded)/1000)review(r.symbol);else poll()}
   actions.append(paper)
  }
  box.append(actions)
  return box
 }
 const qualified=r=>r.recent&&r.ready&&r.direction===1&&r.score>=6
 function discovery(){
  const ready=rows.filter(r=>r.recent&&r.ready)
  const n=ready.length,up=ready.filter(r=>r.direction===1).length,down=ready.filter(r=>r.direction===-1).length
  el('regime').textContent=n<20?'Regime unavailable':up>=n*.6?'Bullish breadth':down>=n*.6?'Bearish breadth':'Mixed breadth'
  el('breadthDetail').textContent=n+' ready · '+up+' bullish · '+down+' bearish · '+(n-up-down)+' mixed'
  const picks=rows.filter(qualified)
  el('showPicks').textContent='Shortlist ('+picks.length+')'
  el('leaders').textContent=picks.slice(0,5).map(r=>r.symbol+' '+r.score+'/8').join(' · ')||'No qualifying stocks'
 }
 el('showPicks').onclick=()=>{el('scanFilter').value='Shortlist';el('scanSearch').value='';draw()}
 function draw(){
  discovery()
  const filter=el('scanFilter').value,query=el('scanSearch').value.trim().toUpperCase()
  const matches=rows.filter(r=>r.symbol.includes(query)&&(
   filter==='All stocks'||(filter==='Shortlist'&&qualified(r))||filter===trend(r)||filter===r.event||
   (filter==='Volume ≥ 2×'&&r.unusual)||(filter==='Ranked'&&r.score)))
  el('scanCount').textContent=matches.length+' shown · '+rows.filter(r=>r.score).length+' ranked'
  feedback.textContent=explain()
  const cards=matches.map(card)
  if(!cards.length&&rows.length){
   const reset=node('button','Clear filters','subtle')
   reset.onclick=()=>{el('scanFilter').selectedIndex=0;el('scanSearch').value='';draw()}
   const empty=node('section','No matching stocks. ','card')
   empty.append(reset);cards.push(empty)
  }
  el('scanRows').replaceChildren(...cards)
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
 let loaded=0,lastData,version
 async function poll(){
  clearTimeout(next)
  if(!active()||busy)return
  busy=true
  try{
   const res=await fetch('/scanner',{headers:version?{'X-Pulse-Scan':version}:{},signal:AbortSignal.timeout(6000)})
   if(res.status===401){location.replace('/');return}
   if(!res.ok)throw Error()
   const data=await res.json()
   if(Array.isArray(data.rows)){rows=data.rows;version=data.version;showResearch(data.research)}
   else if(!version||version!==data.version)throw Error()
   const key=version||JSON.stringify(rows)
   received=data.now;loaded=performance.now()
   el('scanStatus').textContent=(data.busy?'Scanning ':'Checked ')+data.done+'/'+data.total+' · '+date(received)+' IST'
   const viewKey=key+el('listName').value+Math.floor(received/300)
   if(viewKey!==lastData){draw();lastData=viewKey}
  }catch{
   lastData=null;version=null;rows=[];showResearch(null);draw();el('scanStatus').textContent='Scan unavailable · retrying'
  }finally{busy=false;if(active())next=setTimeout(poll,3000)}
 }
 el('scanSearch').oninput=draw
 el('scanFilter').onchange=draw
 addEventListener('hashchange',poll)
 document.addEventListener('visibilitychange',poll)
 poll()
})()
