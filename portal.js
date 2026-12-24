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
 function performanceByRules(valid){
  const box=el('performance'),groups=new Map()
  box.replaceChildren()
  if(!valid.length)return
  for(const t of valid){
   const key=rulesText({...t.config,rules:[...(t.config.rules||[])].sort()})
   if(!groups.has(key))groups.set(key,{name:key,n:0,wins:0,gross:0})
   const g=groups.get(key)
   g.n++;g.wins+=Number(t.gross>0);g.gross+=Math.round(t.gross*100)
  }
  box.append(node('h3','Gross results by entry rules'))
  for(const g of [...groups.values()].sort((a,b)=>b.gross-a.gross)){
   const line=node('p',g.name+' · '+g.wins+'/'+g.n+' wins · ')
   line.append(node('strong',money(g.gross/100),color(g.gross)),node('small',' · '+money(g.gross/100/g.n)+' per trade'))
   box.append(line)
  }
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
  performanceByRules(valid)
  const stats=[['Priced exits',String(valid.length)],['Gross P&L',valid.length?money(sum):'—'],['Win rate',valid.length?(valid.filter(t=>t.gross>0).length/valid.length*100).toFixed(1)+'%':'—'],['Average trade',valid.length?money(sum/valid.length):'—']]
  let peak=0,balance=0,drawdown=0,losses=0,streak=0
  for(const t of [...valid].reverse()){
   balance+=Math.round(t.gross*100)
   peak=Math.max(peak,balance)
   drawdown=Math.max(drawdown,peak-balance)
   losses=t.gross<0?losses+1:0
   streak=Math.max(streak,losses)
  }
  stats.push(['Max drawdown',valid.length?money(drawdown/100):'—'],
   ['Below peak',valid.length?money((peak-balance)/100):'—'],
   ['Longest loss streak',valid.length?String(streak):'—'],['Unpriced exits',String(rows.length-valid.length)])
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
 function concentration(){
  const box=el('exposure'),weights=new Map()
  box.replaceChildren()
  let total=0
  for(const t of holdings){
   if(t.phase!=='Open')continue
   const ticker=t.config.symbol.split(':').pop()
   const cost=Math.round(t.fill*100)*t.config.quantity
   if(!Number.isFinite(cost)||cost<=0){box.textContent='Exposure unavailable · missing fill';return}
   weights.set(ticker,(weights.get(ticker)||0)+cost)
   total+=cost
  }
  if(!total)return
  box.append(node('h3','Open exposure · '+money(total/100)),
   node('small','Share of entry cost across open positions. Matching NSE and BSE tickers are combined. Cash and pending entries excluded.'))
  for(const [ticker,cost] of [...weights].sort((a,b)=>b[1]-a[1])){
   const line=node('p',ticker+' · '+money(cost/100)+' · '+(100*cost/total).toFixed(1)+'% ')
   const bar=node('progress','')
   bar.max=total;bar.value=cost;bar.setAttribute('aria-label',ticker+' share of open cost')
   bar.style.cssText='width:100%;accent-color:#36c89c'
   line.append(bar);box.append(line)
  }
 }
 function drawHoldings(){
  concentration()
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
 function rankRuns(runs){
  const box=el('rankings'),fee=el('replayFee'),slip=el('replaySlip')
  if([fee,slip].some(x=>!x.value||!x.validity.valid)){
   box.textContent='Enter valid costs in both fields or use zero.'
   return
  }
  const ranked=Object.entries(runs).map(([name,run])=>{
   const trades=run.trades.map(t=>{
    const cost=2*fee.valueAsNumber+(t.buy+t.sell)*slip.valueAsNumber/10000
    return {...t,net:Math.round((t.pnl-cost)*100)}
   })
   return {name,position:run.position,trades,total:trades.reduce((a,t)=>a+t.net,0)}
  }).sort((a,b)=>Number(!!b.trades.length)-Number(!!a.trades.length)||b.total-a.total)
  box.replaceChildren()
  for(const {name,trades,position,total} of ranked){
   const d=node('details',''),n=trades.length
   const title=node('summary',name+' · '+n+' closed'+(position?' · 1 open':''))
   if(n){
    title.append(node('strong',' · Net '+money(total/100),color(total)))
    d.append(title,node('p','Gross '+money(trades.reduce((a,t)=>a+t.pnl,0))+' · Net wins '+trades.filter(t=>t.net>0).length+'/'+n+' · Average net '+money(total/100/n)))
   }else d.append(title,node('p','No closed trades to rank.'))
   for(const t of trades)d.append(node('p',t.entry+' buy '+money(t.buy)+' → '+t.exit+' sell '+money(t.sell)+' · '+t.reason+' · Net '+money(t.net/100),color(t.net)))
   if(position)d.append(node('p','Open since '+position.entry+' at '+money(position.buy)))
   box.append(d)
  }
 }
 el('compare').onclick=async()=>{
  const id=++comparisonId,s=marketKey(),box=el('review'),heading=el('sessionTitle')
  box.hidden=false
  for(const key of ['frames','alignment','rankings','voteSummary','voteDetails'])el(key).replaceChildren()
  el('replayFee').oninput=el('replaySlip').oninput=null
  heading.textContent='Replaying completed candles…'
  if(!s){heading.textContent='Choose a valid stock first.';return}
  try{
   const report=await request('/replay/'+s)
   if(id!==comparisonId||marketKey()!==s)return
   heading.textContent=s+' · '+report.day+' · '+report.minute+' IST · '+report.bars+' complete bars'
   const votes=Object.values(report.votes||{})
   const count=v=>votes.filter(x=>x===v).length
   el('voteSummary').textContent=votes.length?
    'Indicator votes · '+count(1)+' bullish / '+count(-1)+' bearish / '+count(0)+' neutral':'Indicator votes unavailable'
   el('voteDetails').textContent=['ema','rsi','macd','vwap','breakout'].map(k=>
    k.toUpperCase()+' '+({1:'bullish',0:'neutral','-1':'bearish'}[report.votes?.[k]]||'unavailable')).join(' · ')
   const available=report.frames.filter(f=>Number.isFinite(f.change))
   const rising=available.filter(f=>f.change>0).length
   const falling=available.filter(f=>f.change<0).length
   el('alignment').textContent=available.length<3?'Incomplete coverage · '+available.length+'/3 intervals available':
    rising===3?'All three intervals rising':falling===3?'All three intervals falling':'Mixed or flat momentum'
   for(const f of report.frames){
    const card=node('div',f.width+' min'+(f.through?' · '+f.through:''))
    card.append(node('strong',f.change==null?'Unavailable':f.change.toFixed(4)+'%',color(f.change)))
    el('frames').append(card)
   }
   el('replayFee').oninput=el('replaySlip').oninput=()=>rankRuns(report.runs)
   rankRuns(report.runs)
  }catch{if(id===comparisonId)heading.textContent='Session replay unavailable. Check the symbol or try again.'}
 }
})()
