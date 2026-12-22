'use strict'
;(()=>{
 const node=(tag,text='',cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n}
 const opened=new Set()
 let rows=[],busy=false,next,received=0
 const active=()=>location.hash==='#scanner'&&!document.hidden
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
   head.append(node('b',(recent&&r.score?r.score+'/8 · ':'')+trend(r),recent&&r.direction?(r.direction>0?'up':'down'):'muted'))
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
  actions.append(add)
  if(r.recent&&r.direction===1&&r.score){
   const paper=node('button','Paper review')
   paper.onclick=()=>{if(active()&&r.stamp+30>=received+(performance.now()-loaded)/1000)review(r.symbol);else poll()}
   actions.append(paper)
  }
  box.append(actions)
  return box
 }
 function draw(){
  const filter=el('scanFilter').value,query=el('scanSearch').value.trim().toUpperCase()
  const matches=rows.filter(r=>r.symbol.includes(query)&&(
   filter==='All stocks'||filter===trend(r)||filter===r.event||
   (filter==='Volume ≥ 2×'&&r.unusual)||(filter==='Ranked'&&r.score)))
  el('scanCount').textContent=matches.length+' shown · '+rows.filter(r=>r.score).length+' ranked'
  el('scanRows').replaceChildren(...matches.map(card))
 }
 let loaded=0,lastData
 async function poll(){
  clearTimeout(next)
  if(!active()||busy)return
  busy=true
  try{
   const res=await fetch('/scanner',{signal:AbortSignal.timeout(6000)})
   if(res.status===401){location.replace('/');return}
   if(!res.ok)throw Error()
   const data=await res.json()
   const key=JSON.stringify(data.rows)
   rows=data.rows;received=data.now;loaded=performance.now()
   el('scanStatus').textContent=(data.busy?'Scanning ':'Checked ')+data.done+'/'+data.total+' · '+date(received)+' IST'
   if(key!==lastData){draw();lastData=key}
  }catch{
   lastData=null;rows=[];draw();el('scanStatus').textContent='Scan unavailable · retrying'
  }finally{busy=false;if(active())next=setTimeout(poll,3000)}
 }
 el('scanSearch').oninput=draw
 el('scanFilter').onchange=draw
 addEventListener('hashchange',poll)
 document.addEventListener('visibilitychange',poll)
 poll()
})()
