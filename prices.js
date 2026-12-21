const prices={}, requests={}, errors=new Set()
const money=n=>Number.isFinite(n)?'₹'+n.toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2}):'—'
const tradeTime=q=>new Date(q.stamp*1000).toLocaleString('en-GB',{timeZone:'Asia/Kolkata',day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false})+' IST'
const age=q=>Math.max(0,Math.floor(q.serverTime-q.stamp+(Date.now()-q.received)/1000))
const ageLabel=q=>{let a=age(q);return (q.cached||errors.has(q.symbol)?'Cached · ':'')+(a<60?a+'s':a<3600?Math.floor(a/60)+'m':a<86400?Math.floor(a/3600)+'h':Math.floor(a/86400)+'d')+' ago'}
const recent=q=>q&&!q.cached&&!errors.has(q.symbol)&&age(q)<=30
const percent=q=>q.previous?100*(q.price/q.previous-1):null
async function getPrice(s){
 if(requests[s])return requests[s]
 if(prices[s]&&Date.now()-prices[s].received<13000)return
 requests[s]=(async()=>{
  try{
   const res=await fetch('/market/'+s,{signal:AbortSignal.timeout(11000)})
   if(!res.ok)throw Error()
   const q=await res.json()
   if(q.symbol!==s||!Number.isFinite(q.price)||q.stamp<(prices[s]?.stamp||0))throw Error()
   prices[s]={...q,received:Date.now()};errors.delete(s)
  }catch{errors.add(s)}finally{delete requests[s]}
 })()
 return requests[s]
}
function showPair(name){
 const box=document.getElementById('pair')
 box.replaceChildren(...['NS','BO'].map(ex=>{
  const s=name+'.'+ex,q=prices[s],card=document.createElement('div')
  card.className='venue'
  const d=q?percent(q):null
  card.innerHTML='<small></small><div><strong></strong> <span></span></div><small></small><div class="depth"></div>'
  const [label,time]=card.querySelectorAll('small')
  label.textContent=(ex==='NS'?'NSE':'BSE')+' · '+name
  card.querySelector('strong').textContent=q?money(q.price):'—'
  const ch=card.querySelector('span')
  if(q){
   ch.textContent=d==null?'':(d>0?'+':'')+d.toFixed(2)+'%'
   ch.style.color=d>=0?'#42e1b0':'#ff8192'
   time.textContent=tradeTime(q)+' · '+ageLabel(q)
   time.style.color=recent(q)?'#b3c5da':'#ffc070'
   card.querySelector('.depth').textContent='Low '+money(q.low)+'   /   High '+money(q.high)+'  ·  Vol '+(q.volume?.toLocaleString('en-IN')??'—')
  }else time.textContent=errors.has(s)?'Price unavailable':'Checking…'
  return card
 }))
}
async function pairPrices(name){
 if(!/^[A-Z0-9&-]{1,24}$/.test(name))return
 await Promise.all(['NS','BO'].map(ex=>getPrice(name+'.'+ex)))
}
