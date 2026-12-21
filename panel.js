/* The desk and the read-only relay use the same session report. */
function setupPanel({desk=false,apply=()=>{},reset=()=>{}}={}){
 const root=document.getElementById('strategyPanel')
 const find=id=>root.querySelector('#'+id)
 const definitions={
  breakout:['Breakout 20 / 10','Above prior 20 highs with EMA trend and VWAP. Exit below prior 10 lows or on bearish EMA.','21 bars + volume'],
  ema:['EMA 9 / 21','Fast above slow buys, below sells.','21 bars'],
  rsi:['RSI 14','Above 55 buys, below 45 sells.','15 bars'],
  macd:['MACD 12 / 26 / 9','Positive histogram buys, negative sells.','34 bars'],
  vwap:['Session VWAP','Close above VWAP buys, below sells.','Needs volume']
 }
 const css=document.createElement('style')
 css.textContent=`
 #strategyPanel{background:#101a28;color:#eef4ff;border:1px solid #2b3b50;border-radius:16px;padding:20px;margin:16px 0;font:14px system-ui;font-variant-numeric:tabular-nums}
 #strategyPanel *{box-sizing:border-box}
 #strategyPanel .line{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
 #strategyPanel .label{font-size:12px;color:#aabbd1;line-height:1.6}
 #strategyPanel h2{font-size:19px;margin:0 0 4px}
 #strategyPanel .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:9px;margin:14px 0}
 #strategyPanel .rule{background:#111e2f;display:flex;flex-direction:column;align-items:stretch;gap:5px;padding:12px;border:1px solid #2d4056;border-radius:11px;cursor:pointer;font-size:13px;color:#e8ecf4;line-height:1.4}
 #strategyPanel .rule:has(:checked){border-color:#47cfab;background:#112e30}
 #strategyPanel .rule input{width:auto;margin:0 7px 0 0;accent-color:#42e1b0}
 #strategyPanel .reading{font-weight:600;font-size:15px;overflow-wrap:anywhere}
 #strategyPanel .badge{font-size:13px;font-weight:700;padding:7px 11px;border-radius:8px;background:#1e2b40;letter-spacing:.06em}
 #strategyPanel [data-v="1"]{color:#42e1b0} #strategyPanel [data-v="-1"]{color:#ff8192}
 #strategyPanel [data-v="0"]{color:#ffcb83}
 #strategyPanel select{width:100%;margin-top:5px;color:white;font:14px system-ui;padding:10px;background:#1b293b;border:1px solid #384861;border-radius:9px}
 #strategyPanel .level{padding:10px 12px;background:#0a131f;border-radius:9px}
 #strategyPanel .level span{display:block;font-size:18px;font-weight:600;margin-top:3px}
 #strategyPanel .advice{margin:8px 0;line-height:1.55;color:#ccd8e7}
 #strategyPanel button{width:auto;font:600 14px system-ui;padding:10px 16px;border-radius:9px;background:#42e1b0;border:0;color:#0d1a24;cursor:pointer}
 #strategyPanel button:disabled{opacity:.45;cursor:default}
 @media(max-width:580px){#strategyPanel{padding:12px}#strategyPanel .grid{grid-template-columns:repeat(2,minmax(0,1fr))}#strategyPanel .rule{padding:9px}#strategyPanel .level span{font-size:16px}}
 `
 document.head.append(css)
 root.innerHTML=`
 <div class=line><div><h2>Strategy panel</h2><div class=label id=barTime></div></div><span class=badge id=decision>WAIT</span></div>
 <label class=label>Strategy preset<select id=preset>
 <option value=breakout>Breakout + trend · 20 / 10</option><option value="ema,rsi" selected>Trend + RSI</option><option value="macd,vwap">MACD + VWAP</option><option value="">Custom combination</option>
 </select></label>
 <div class=grid>${Object.entries(definitions).map(([id,[title,hint]])=>`
 <label class=rule><span><input type=checkbox value="${id}" ${['ema','rsi'].includes(id)?'checked':''}>${title}</span>
 <span class=reading id="reading-${id}">—</span><span id="vote-${id}"></span><span class=label>${hint}</span></label>`).join('')}</div>
 <div id=explain class=advice aria-live=polite></div>
 <div class=grid>
 <label class=label>Stop method<select id=stopMethod><option value=atr>1.5 × ATR (14)</option><option value=low>5-bar low</option><option value=pct>1% below entry</option></select></label>
 <label class=label>Target distance<select id=multiple><option value=1>1 × risk</option><option value=1.5>1.5 × risk</option><option value=2 selected>2 × risk</option><option value=3>3 × risk</option></select></label>
 </div>
 <div class=grid>${['Buy from','Buy limit','Stop-loss','Sell target'].map((t,i)=>`<div class=level><div class=label>${t}</div><span id="level${i}" data-v="${[1,1,-1,1][i]}">—</span></div>`).join('')}</div>
 <div class=line><div id=cost class=label></div>${desk?'<button type=button id=copyPlan>Apply to paper ticket</button>':''}</div>
 <div class=label style="margin-top:8px">Illustrative long plan · Limit is 0.1% above the reference entry. Risk uses the limit. Sell exits a long position. ${desk?'Review the ticket before starting.':'Read-only preview. No orders.'}</div>`
 let symbol='',lastPlan=null
 const selected=()=>[...root.querySelectorAll('input:checked')].map(c=>c.value)
 function render(s){
  symbol=s
  const q=prices[s],a=q?.analysis,keys=selected(),fresh=!!recent(q),ready=fresh&&a?.current
  const vals=a?.values||{},votes=a?.votes||{}
  find('barTime').textContent=(s?s.replace('.NS',' · NSE').replace('.BO',' · BSE'):'Choose a stock')+' · '+(a?.closed?q.day+' · '+a.closed+' IST · 1 min · '+a.count+' closed bars':'Waiting for completed 1-minute candles')
  for(const [id,[,,warm]] of Object.entries(definitions)){
   const v=vals[id],vote=find('vote-'+id)
   find('reading-'+id).textContent=Array.isArray(v)?v.map(x=>x.toFixed(2)).join(' / '):v==null?'—':v.toFixed(id==='macd'?4:2)
   vote.dataset.v=votes[id]??0
   vote.textContent=v==null?warm:({1:'Bullish',0:'Neutral','-1':'Bearish'})[votes[id]]
  }
  let result=0,why=''
  if(!keys.length)why='Choose at least one indicator.'
  else if(!q)why='No public quote yet.'
  else if(!fresh)why='Quote '+ageLabel(q)+'. Analysis only. Paper fills require a fresh quote within 30 seconds.'
  else if(!a?.current)why='Waiting for a completed candle from the preceding minute.'
  else if(keys.some(k=>votes[k]==null))why='Waiting for enough bars or volume for every selected indicator.'
  else if(keys.every(k=>votes[k]===1)){result=1;why='All selected indicators are bullish. Entry also requires a price inside the buy range.'}
  else if(keys.every(k=>votes[k]===-1)){result=-1;why='All selected indicators are bearish. Exit an existing long position. No short entry.'}
  else why='Selected indicators are mixed or neutral. Wait for agreement.'
  if(keys.length===1&&keys[0]==='breakout'&&ready&&vals.breakout){
   why+=' Prior high '+money(vals.breakout[0])+' · Prior low '+money(vals.breakout[1])+'.'
  }
  find('decision').dataset.v=result
  find('decision').textContent=({1:'BUY',0:'WAIT','-1':'SELL'})[result]
  find('explain').textContent=why
  const entry=Math.round((q?.price||0)*100),limit=entry+Math.ceil(entry*.001)
  const method=find('stopMethod').value
  const stop=method==='atr'?entry-Math.ceil(150*a?.atr):method==='low'?Math.round(100*a?.low):Math.floor(entry*.99)
  const risk=limit-stop,target=limit+Math.ceil(risk*Number(find('multiple').value))
  const valid=stop>0&&stop<entry
  const levels=[entry,limit,stop,target].map(x=>x/100)
  levels.forEach((x,i)=>find('level'+i).textContent=valid?money(x):'—')
  find('cost').textContent=valid?'Example only · Risk per share '+money(risk/100)+' · Target gain '+money((target-limit)/100):'Stop unavailable. Try another method or wait for more bars.'
  lastPlan=null
  if(desk){
   if(valid&&ready&&keys.length&&keys.every(k=>votes[k]!=null))lastPlan={symbol:s,levels,rules:keys}
   find('copyPlan').disabled=!lastPlan
  }
 }
 root.onchange=e=>{
  const preset=find('preset')
  if(e.target===preset&&preset.value){
   for(const c of root.querySelectorAll('input'))c.checked=preset.value.split(',').includes(c.value)
  }else if(e.target.type==='checkbox')preset.value=''
  reset();render(symbol)
  root.dispatchEvent(new CustomEvent('rulesChanged',{detail:selected()}))
 }
 if(desk)find('copyPlan').onclick=()=>{render(symbol);if(lastPlan)apply(lastPlan)}
 return render
}
