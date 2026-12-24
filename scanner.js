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
   if(Array.isArray(data.rows)){rows=data.rows;version=data.version}
   else if(!version||version!==data.version)throw Error()
   const key=version||JSON.stringify(rows)
   received=data.now;loaded=performance.now()
   el('scanStatus').textContent=(data.busy?'Scanning ':'Checked ')+data.done+'/'+data.total+' · '+date(received)+' IST'
   const viewKey=key+el('listName').value+Math.floor(received/300)
   if(viewKey!==lastData){draw();lastData=viewKey}
  }catch{
   lastData=null;version=null;rows=[];draw();el('scanStatus').textContent='Scan unavailable · retrying'
  }finally{busy=false;if(active())next=setTimeout(poll,3000)}
 }
 el('scanSearch').oninput=draw
 el('scanFilter').onchange=draw
 addEventListener('hashchange',poll)
 document.addEventListener('visibilitychange',poll)
 poll()
})()
