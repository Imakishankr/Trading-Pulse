'use strict'
;(()=>{
 let lists={},journal=[],revision=-1,loading=false,watchBusy=false,comparisonId=0
 const node=(tag,text,cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n}
 const color=n=>n>0?'good':n<0?'bad':'muted'
 const key=s=>s.split(':')[1]+(s.startsWith('NSE:')?'.NS':'.BO')
 const choice=()=>el('listName').value
 const selectedRules=()=>[...document.querySelectorAll('#strategyPanel input:checked')].map(c=>c.value)
 const rulesText=cfg=>(cfg.rules?.join(' + ')||'Price band').toUpperCase()
 const timeText=t=>t?t.slice(0,19).replace('T',' ')+' IST':'Unavailable'
 const selectedList=()=>Object.hasOwn(lists,choice())?lists[choice()]:[]
 function evidence(e){
  return Object.entries(e?.values||{}).map(([id,v])=>id.toUpperCase()+' '+(Array.isArray(v)?v.join(' / '):v??'—')+' '+({1:'↑',0:'·','-1':'↓'}[e.votes?.[id]]||'')).join(' · ')
 }
 async function request(path,data){
  const res=await fetch(path,data?{method:'POST',headers:{'X-Pulse':'1'},body:JSON.stringify(data)}:{})
  if(res.status===401){location.replace('/');throw Error('Sign in again')}
  if(!res.ok)throw Error('Request failed')
  return res.status===204?null:res.json()
 }
 const fields={price:'Price ₹',rsi:'RSI 14',ema:'EMA spread',macd:'MACD histogram',vwap:'VWAP ₹'}
 let previousRules='',audit=[]
 function drawActivity(){
  const query=el('activitySearch').value.trim().toLowerCase()
  const rows=audit.filter(a=>(a.actor+' '+a.event).toLowerCase().includes(query))
  el('activityRows').replaceChildren(...rows.map(a=>{
   const item=node('div','','activityItem')
   item.append(node('strong',a.actor==='@owner'?'Owner':a.actor),node('span',a.event),node('small',timeText(a.time),'muted'))
   return item
  }))
  if(!rows.length)el('activityRows').textContent='No matching events.'
 }
 el('activitySearch').oninput=drawActivity
 async function changeAlert(data){
  const msg=el('alertFeedback')
  el('createAlert').disabled=true
  try{
   await request('/alerts',data)
   msg.textContent=data.action==='remove'?'Alert removed.':'Alert saved. Waiting for a qualifying sample.'
   await refresh()
  }catch{msg.textContent='Could not save. Check the ticker, threshold, duplicate rules and 20-alert limit.'}
  finally{el('createAlert').disabled=false}
 }
 el('alertForm').onsubmit=e=>{
  e.preventDefault()
  changeAlert({action:'create',symbol:el('alertTicker').value.trim().toUpperCase()+'.'+el('alertExchange').value,
   field:el('alertField').value,op:el('alertOp').value,threshold:el('alertThreshold').valueAsNumber})
 }
 function updateIntelligence(s){
  if(s.activity){
   const summary=Object.entries(s.sessions||{}).map(([user,n])=>user+' ('+n+')')
   el('sessionsInfo').textContent='Valid sessions · '+(summary.join(', ')||'None')
   if(JSON.stringify(s.activity)!==JSON.stringify(audit)){audit=s.activity;drawActivity()}
  }
  const rules=s.marketAlerts||[],signature=JSON.stringify(rules)
  if(signature===previousRules)return
  previousRules=signature
  const fired=rules.filter(r=>r.fired).sort((a,b)=>b.fired.localeCompare(a.fired))
  const notice=el('hitNotice')
  notice.hidden=!fired.length
  notice.textContent=fired.length?fired.length+' triggered · '+fired[0].symbol+' · '+fields[fired[0].field]+' '+fired[0].value+' · '+timeText(fired[0].fired)+' →':''
  el('alertHeading').textContent='My alerts · '+rules.length+' / 20'
  el('ruleList').replaceChildren(...[...fired,...rules.filter(r=>!r.fired)].map(r=>{
   const box=node('div','','alertRow'),remove=node('button','Remove','subtle')
   const latest=r.checked?(r.observed==null?'No usable sample':'Last value '+r.observed)+' · '+timeText(r.checked):'Awaiting first check'
   box.append(node('strong',r.symbol),node('span',fields[r.field]+(r.op==='gte'?' ≥ ':' ≤ ')+r.threshold),
    node('small',r.fired?'Triggered at '+r.value+' · '+timeText(r.fired):latest,r.fired?'up':'muted'),remove)
   remove.onclick=()=>changeAlert({action:'remove',id:r.id})
   return box
  }))
  if(!rules.length)el('ruleList').textContent='No alerts yet. Choose a ticker and threshold above.'
 }
 window.addEventListener('pulseState',e=>updateIntelligence(e.detail))
 el('logout').onclick=async()=>{
  try{await request('/logout',{});location.replace('/')}catch{el('watchMsg').textContent='Sign-out failed. Check your connection.'}
 }
 function signal(q){
  const rules=selectedRules(),a=q?.analysis
  if(!recent(q)||!a?.current||!rules.length)return 'WAIT'
  if(rules.every(k=>a.votes[k]===1))return 'BUY'
  if(rules.every(k=>a.votes[k]===-1))return 'SELL'
  return 'WAIT'
 }
 function drawTiles(){
  const box=el('tiles')
  box.replaceChildren()
  for(const s of selectedList()){
   const q=prices[key(s)],tile=node('div','','tile'+(s===field.value?' active':''))
   const pick=node('button',s),remove=node('button','×','remove')
   remove.setAttribute('aria-label','Remove '+s)
   pick.append(node('strong',q?money(q.price):'—'),node('small',q?ageLabel(q):errors.has(key(s))?'Unavailable':'Checking…'))
   const v=signal(q)
   pick.append(node('span',v,v==='BUY'?'good':v==='SELL'?'bad':'warn'))
   pick.onclick=()=>{
    const [ex,ticker]=s.split(':')
    el('exchange').value=ex;el('stock').value=ticker;changeStock();drawTiles()
   }
   remove.onclick=()=>modify('remove',choice(),s)
   tile.append(pick,remove);box.append(tile)
  }
  if(!selectedList().length)box.append(node('span','Select an exchange and ticker below, then save the stock.','muted'))
 }
 const watching=()=>deskVisible()&&!el('watch').hidden
 async function scan(){
  drawTiles()
  if(watchBusy||!watching())return
  watchBusy=true
  try{
   const queue=selectedList().map(key)
   await Promise.all([0,1].map(async()=>{while(queue.length&&watching())await getPrice(queue.shift())}))
  }finally{watchBusy=false;drawTiles()}
 }
 function paintJournal(){
  const rows=journal.filter(t=>!el('filter').value||el('filter').value===t.config.symbol)
  el('exportJournal').disabled=!rows.length
  el('exportJournal').onclick=()=>{
   const lines=[['Trade','Stock','Source','Quantity','Entry IST','Buy INR','Exit IST','Sell INR','Gross INR','Initial stop','Final stop','Reason']]
   for(const t of rows)lines.push([t.id||'Legacy',t.config.symbol,t.source,t.config.quantity,t.entry.time,t.entry.price,t.exit.time,t.exit.price,t.gross,t.config.stop,t.activeStop??t.config.stop,t.reason])
   const csv=lines.map(line=>line.map(x=>'"'+String(x??'').replaceAll('"','""')+'"').join(',')).join('\r\n')
   const a=document.createElement('a')
   a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}))
   a.download='pulse-paper-journal.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
  }
  const valid=rows.filter(t=>Number.isFinite(t.gross)),sum=valid.reduce((a,t)=>a+t.gross,0)
  const stats=[['Priced exits',String(valid.length)],['Gross P&L',valid.length?money(sum):'—'],['Win rate',valid.length?(valid.filter(t=>t.gross>0).length/valid.length*100).toFixed(1)+'%':'—'],['Average trade',valid.length?money(sum/valid.length):'—']]
  el('metrics').replaceChildren(...stats.map(([name,value])=>{const card=node('div',name);card.append(node('strong',value));return card}))
  const box=el('history');box.replaceChildren()
  if(!rows.length)box.append(node('p','No closed paper trades yet. Completed trades will appear here with their entry and exit reasons.'))
  for(const t of rows){
   const cfg=t.config,detail=node('details',''),title=node('summary',cfg.symbol+(t.id?' · '+t.id.slice(-6):' · Legacy')+' · '+t.exit.time.slice(0,10)+' · '+t.reason+' · ')
   title.append(node('strong',t.gross==null?'Unpriced':money(t.gross)+' · '+t.multiple+'R',color(t.gross)))
   detail.append(title,node('p',t.source+' · '+cfg.quantity+' shares · '+rulesText(cfg)+' · Initial risk '+money(t.risk)),
    node('p','Entry · '+timeText(t.entry.time)+' · '+money(t.entry.price)+' inside '+money(cfg.entry)+' – '+money(cfg.limit)+'. '+evidence(t.entry)),
    node('p','Exit · '+timeText(t.exit.time)+' · '+money(t.exit.price)+' · '+t.reason+'. Initial stop '+money(cfg.stop)+' · Final stop '+money(t.activeStop??cfg.stop)+' · Target '+money(cfg.target)+'. '+evidence(t.exit)))
   if(t.gross!=null){
    const change=100*(t.exit.price/t.entry.price-1)
    const mins=t.entry.time?Math.floor((Date.parse(t.exit.time)-Date.parse(t.entry.time))/60000):null
    const stop=t.activeStop??cfg.stop
    const gap=['stop','trailing stop'].includes(t.reason)&&t.exit.price<stop?' · Below stop by '+money((stop-t.exit.price)*cfg.quantity):''
    detail.append(node('p','Return '+change.toFixed(2)+'%'+(mins!=null?' · Held '+mins+' min':'')+' · Gross '+money(t.gross)+gap,'muted'))
   }
   box.append(detail)
  }
 }
 async function load(preferred){
  const result=await request('/portfolio')
  const name=preferred||choice(),filter=el('filter').value
  lists=result.lists;journal=result.journal
  el('listName').replaceChildren(...Object.keys(lists).map(n=>new Option(n,n)))
  if(Object.hasOwn(lists,name))el('listName').value=name
  el('deleteList').disabled=Object.keys(lists).length<2
  const symbols=[...new Set(journal.map(t=>t.config.symbol))]
  el('filter').replaceChildren(new Option('All stocks',''),...symbols.map(s=>new Option(s,s)))
  if(symbols.includes(filter))el('filter').value=filter
  paintJournal();scan()
 }
 async function modify(action,name,symbol){
  try{
   await request('/watchlist',{action,name,symbol})
   el('watchMsg').textContent=''
   await load(name)
   return true
  }catch{el('watchMsg').textContent='Check the ticker or list name. Up to 8 lists and 20 unique stocks per list.'}
 }
 window.saveScanStock=(name,symbol)=>modify('add',name,'NSE:'+symbol)
 el('listName').onchange=scan
 el('filter').onchange=paintJournal
 el('newList').onclick=()=>{
  const name=prompt('Watchlist name · 1–28 letters, digits, spaces, underscores or hyphens')?.trim()
  if(name)modify('create',name)
 }
 el('addStock').onclick=()=>modify('add',choice(),field.value)
 el('deleteList').onclick=()=>{if(confirm('Delete watchlist '+choice()+'?'))modify('delete',choice())}
 el('stock').addEventListener('input',drawTiles)
 el('exchange').addEventListener('change',drawTiles)
 el('strategyPanel').addEventListener('rulesChanged',drawTiles)
 function resumeWatch(){if(watching())scan()}
 setInterval(resumeWatch,30000)
 setInterval(()=>{if(watching())drawTiles()},5000)
 window.addEventListener('hashchange',()=>setTimeout(resumeWatch,0))
 document.addEventListener('visibilitychange',resumeWatch)
 let holdings=[]
 function drawHoldings(){
  const filter=el('holdingFilter').value,box=el('holdingRows')
  const rows=holdings.filter(t=>filter==='All'||t.phase===filter)
  const cards=rows.map(t=>{
   const cfg=t.config,open=t.phase==='Open',card=node('article','','holding')
   const head=node('div','','flex'),button=node('button',open?(t.enabled?'Exit position':'Exit pending'):'Cancel entry','subtle')
   button.disabled=!t.enabled
   button.onclick=()=>{
    if(!confirm(button.textContent+' for '+cfg.quantity+' '+cfg.symbol+' · '+t.tag.slice(-6)+'?'))return
    button.disabled=true
    send({action:'halt',id:t.tag})
   }
   head.append(node('strong',cfg.symbol+' × '+cfg.quantity),node('span',t.phase,open?'up':'muted'),button)
   card.append(head,node('small',(t.public?'Public':'Kite paper')+' · '+t.tag.slice(-6)+' · '+timeText(t.created),'muted'))
   card.append(node('p',open?'Fill '+money(t.fill)+' · High '+money(t.highWater):'Entry '+money(cfg.entry)+' – '+money(cfg.limit)))
   card.append(node('p','Stop '+money(t.activeStop??cfg.stop)+' · Target '+money(cfg.target)))
   card.append(node('p','Last '+money(t.price)+(open?' · P&L '+money(t.pnl):' · '+(t.indicator||'Waiting')),color(t.pnl)))
   card.append(node('small',t.error||rulesText(cfg)+' · '+timeText(t.checked),t.error?'warn':'muted'))
   return card
  })
  box.replaceChildren(...cards)
  if(!cards.length)box.append(node('p',holdings.length?'No trades match this status.':'No active paper trades. Start a strategy from Trade ticket.','muted'))
 }
 el('holdingFilter').onchange=drawHoldings
 let holdingKey=''
 window.updatePortfolio=async s=>{
  const current=JSON.stringify(s.positions||[])
  if(current!==holdingKey){holdingKey=current;holdings=s.positions||[];drawHoldings()}
  const open=s.phase==='Open'&&!s.live,box=el('openAnalysis')
  box.textContent=''
  if(open){
   const cfg=s.config
   box.textContent='Entry '+timeText(s.entryInfo?.time)+' · '+rulesText(cfg)+' · '+evidence(s.entryInfo)+' · Open gross P&L '+money(s.price?(s.price-s.fill)*cfg.quantity:null)
  }
  el('halt').textContent=open?'Exit paper position':s.phase==='Waiting'?'Cancel waiting strategy':'Stop strategy & request exit'
  el('halt').disabled=['Idle','Closed'].includes(s.phase)||!s.enabled
  if(!loading&&revision!==(s.revision??0)){
   loading=true
   try{await load();revision=s.revision??0}catch{el('watchMsg').textContent='Could not load watchlists.'}finally{loading=false}
  }
 }
 el('compare').onclick=async()=>{
  const id=++comparisonId,s=marketKey(),box=el('review')
  box.hidden=false;box.textContent='Replaying completed candles…'
  if(!s){box.textContent='Choose a valid stock first.';return}
  try{
   const report=await request('/replay/'+s)
   if(id!==comparisonId||marketKey()!==s)return
   box.replaceChildren(node('h3',field.value+' · '+report.day+' · '+report.bars+' complete bars'))
   box.append(node('p','One-session replay · 1 share · Next bar open · 1.5 × ATR stop · 2R target. No entry band, charges or slippage. Open positions excluded from gross results. A single session cannot establish a winner.','muted'))
   for(const [name,run] of Object.entries(report.runs)){
    const d=node('details',''),n=run.trades.length,total=run.trades.reduce((a,t)=>a+t.pnl,0)
    d.append(node('summary',name+' · '+n+' closed · '+(n?money(total):'—')+(run.position?' · 1 open':'')))
    for(const t of run.trades)d.append(node('p',t.entry+' buy '+money(t.buy)+' → '+t.exit+' sell '+money(t.sell)+' · '+t.reason+' · '+money(t.pnl),color(t.pnl)))
    if(run.position)d.append(node('p','Open since '+run.position.entry+' at '+money(run.position.buy)))
    if(!n&&!run.position)d.append(node('p','No qualifying entry in the available data.'))
    box.append(d)
   }
  }catch{if(id===comparisonId)box.textContent='Session replay unavailable. Check the symbol or try again.'}
 }
})()
