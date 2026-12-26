import asyncio,os,math,secrets,copy,time
import feed_health
import owner,portfolio,dashboard,scanner,intelligence,research,news
from app import *
from market import regular_day, paper_quote
from indicators import RULES, agreement
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
statefile=Path(os.getenv('STATE_DIRECTORY','.'))/'pulse.json'
state=json.loads(statefile.read_text()) if statefile.exists() else dict(phase='Idle',events=[],enabled=False)
guard=threading.RLock()
last_cycle=None
alert_checks={}
def commit(event='',**changes):
    with guard:save(event,changes)
def save(event,changes):
    new={**state,**changes}
    if event:new['events']=([datetime.now(ist).isoformat(timespec='seconds')+' '+event]+state['events'])[:100]
    tmp=statefile.with_suffix('.tmp')
    tmp.write_text(json.dumps(new))
    os.replace(tmp,statefile)
    state.update(new)

def activity(uid,event):
    with guard:
        item=dict(actor=uid,time=datetime.now(ist).isoformat(timespec='seconds'),event=event)
        commit(activity=[item]+state.get('activity',[])[:199])


async def check_alerts(clock=lambda:datetime.now(ist)):
    now=clock()
    if not regular_day(now.date()) or not '09:15'<=now.strftime('%H:%M')<'15:30':return
    with guard:
        pending={u:[r for r in rules if not r.get('fired')]
                 for u,rules in state.get('marketAlerts',{}).items()}
    symbols={r['symbol'] for rows in pending.values() for r in rows}
    if not symbols:return
    limit=asyncio.Semaphore(3)
    async def quote(symbol):
        async with limit:
            try:return await asyncio.to_thread(public_quote,symbol)
            except Exception:return None
    async def run_symbol(symbol):
        q=await quote(symbol)
        with guard:
            current=state.get('marketAlerts',{})
            changed={}
            for uid,rows in pending.items():
                ids={r['id'] for r in rows if r['symbol']==symbol}
                if not ids:continue
                active=current.get(uid,[])
                matching=[r for r in active if r['id'] in ids]
                checked=clock()
                for rule in matching:
                    alert_checks[rule['id']]=dict(checked=checked.isoformat(timespec='seconds'),
                        observed=intelligence.observed(rule,q,checked))
                results=intelligence.evaluate_rules(matching,{symbol:q},checked)
                hits={r['id']:r for r in results if r.get('fired')}
                if hits:changed[uid]=[hits.get(r['id'],r) for r in active]
            if changed:commit(marketAlerts={**current,**changed})
    await asyncio.gather(*(run_symbol(symbol) for symbol in symbols))


async def alert_loop():
    while True:
        try:await check_alerts()
        except Exception:print('Market alert evaluation failed',flush=True)
        await asyncio.sleep(30)


def paise(amount):
    return round(amount*100)


def budget(state, day):
    """Shared paper losses, including exits beyond the journal retention window."""
    cap=state.get('dailyCap',500)
    saved=state.get('lossBook',{})
    if saved.get('day')==day:
        used=saved['used']
        unknown=saved['unknown']
    else:
        rows=[r['gross'] for r in state.get('journal',[]) if r['exit']['time'][:10]==day]
        used=sum(max(0,-paise(v)) for v in rows if v is not None)
        unknown=None in rows
    return dict(day=day,cap=cap,used=used/100,unknown=unknown,
                remaining=0 if unknown else max(0,paise(cap)-used)/100)


def paper_config(x,d,remaining,cash=10000):
    risk=paise(x['limit'])-paise(x['stop'])
    available=min(20000,paise(remaining))
    if 'budget' in d:
        amount=float(d['budget'])
        if not math.isfinite(amount) or not 0<amount<=200 or round(amount,2)!=amount:raise ValueError()
        available=min(available,paise(amount))
        size=min(100,min(1000000,paise(cash))//paise(x['limit']),available//risk)
        if size!=x['quantity']:raise ValueError()
        x['budget']=amount
    if risk*x['quantity']>available:raise ValueError()
    if 'trail' in d:
        distance=float(d['trail'])
        if not math.isfinite(distance) or not 0<distance<=x['entry'] or round(distance,2)!=distance:raise ValueError()
        x['trail']=distance
    return x


def alert(now,message,account):
    return ([dict(time=now.isoformat(timespec='seconds'),message=message)]+account.get('alerts',[]))[:12]


def validate(d):
    if not re.fullmatch(r'(NSE|BSE):[A-Z0-9&-]{1,20}',d['symbol']):raise ValueError()
    x={'symbol':d['symbol'],'quantity':int(str(d['quantity']))}
    for n in ['entry','stop','limit','target']:
        v=float(d[n])
        if not math.isfinite(v) or round(v,2)!=v:raise ValueError()
        x[n]=v
    if not (0<x['stop']<x['entry']<=x['limit']<x['target'] and 1<=x['quantity']<=100 and x['quantity']*paise(x['limit'])<=1000000 and (paise(x['limit'])-paise(x['stop']))*x['quantity']<=20000):raise ValueError()
    rules=d.get('rules',[])
    if not isinstance(rules,list) or any(r not in RULES for r in rules) or len(set(rules))!=len(rules):
        raise ValueError()
    if rules:
        if d.get('mode')!='public':raise ValueError()
        x['rules']=rules
    return x

START_CASH=100000
MAX_POSITIONS=10


def account_for(uid):
    book=state.get('accounts',{}).get(uid)
    if book is None:
        # Pre-v0.9 records have no user identity. Keep them with the owner.
        book={k:state[k] for k in ('journal','lossBook','alerts') if uid=='@owner' and k in state}
    return dict(book,positions=dict(book.get('positions',{})),dailyCap=state.get('dailyCap',500))


def store_account(uid,book):
    commit(accounts={**state.get('accounts',{}),uid:book})


def reserved(cfg):
    return (paise(cfg['limit'])-paise(cfg['stop']))*cfg['quantity']


def funds(book,day):
    risk=budget(book,day)
    cash=START_CASH*100+book.get('realized',0)
    held=invested=exposure=0
    for pos in book['positions'].values():
        cfg=pos['config']
        exposure+=reserved(cfg)
        if pos['phase']=='Open':invested+=paise(pos['fill'])*cfg['quantity']
        else:held+=paise(cfg['limit'])*cfg['quantity']
    risk.update(reserved=exposure/100,remaining=max(0,paise(risk['remaining'])-exposure)/100,
                cash=(cash-held-invested)/100,held=held/100,invested=invested/100)
    return risk


def order_paper(uid,d,now):
    book=account_for(uid)
    positions=book['positions']
    if d.get('action')=='halt':
        pid=d['id']
        pos=positions[pid]
        if pos['phase']=='Waiting':
            del positions[pid]
            book['alerts']=alert(now,pos['config']['symbol']+' · Entry cancelled',book)
        else:
            positions[pid]=dict(pos,enabled=False)
    else:
        if d.get('mode') not in ('public','paper') or d.get('action'):raise ValueError()
        if len(positions)>=MAX_POSITIONS:raise ValueError()
        cfg=validate(d)
        day=str(now.date())
        risk=funds(book,day)
        if paise(cfg['limit'])*cfg['quantity']>paise(risk['cash']):raise ValueError()
        paper_config(cfg,d,risk['remaining'],risk['cash'])
        pid=secrets.token_hex(12)
        positions[pid]=dict(tag=pid,config=cfg,public=d['mode']=='public',live=False,
                            enabled=True,phase='Waiting',day=day,price=None,fill=None,
                            checked=None,error='',created=now.isoformat(timespec='seconds'))
    store_account(uid,book)


def account_view(uid,rights,now):
    admin='admin' in rights
    book=account_for(uid)
    result=dict(phase='Idle',enabled=False,armed=False,error='',events=[],
                revision=str(state.get('revision',0))+'-'+str(book.get('revision',0)),
                cycleAge=None if last_cycle is None else int(time.monotonic()-last_cycle))
    if admin:
        result.update(armed=armed(),events=state.get('events',[]))
        if state.get('live'):
            for k in ('phase','enabled','live','price','checked','config','error','fill','tag'):
                if k in state:result[k]=state[k]
    result['marketAlerts']=[dict(rule,**alert_checks.get(rule['id'],{}))
                            for rule in state.get('marketAlerts',{}).get(uid,[])]
    if admin:result.update(activity=state.get('activity',[]),sessions=owner.session_counts())
    if 'paper' not in rights:return result
    risk=funds(book,str(now.date()))
    positions=[]
    pnl=0
    missing=False
    for pos in book['positions'].values():
        item=pos.copy()
        price=pos.get('price')
        if not pos.get('checked') or not 0<=(now-datetime.fromisoformat(pos['checked'])).total_seconds()<=30:
            price=None
        item.update(price=price,pnl=None)
        if pos['phase']=='Open':
            if price is None:missing=True
            else:
                gain=(paise(price)-paise(pos['fill']))*pos['config']['quantity']
                item['pnl']=gain/100
                pnl+=gain
        positions.append(item)
    opened=sum(p['phase']=='Open' for p in positions)
    paper=dashboard.paper_summary(book,now)
    capital=START_CASH+book.get('realized',0)/100
    paper.update(trades=book.get('trades',0),wins=book.get('wins',0),unresolved=book.get('unresolved',0),
                 open=opened,waiting=len(positions)-opened,unrealized=None if missing else pnl/100,
                 value=None if missing else round(risk['invested']+pnl/100,2),
                 starting=START_CASH,realized=book.get('realized',0)/100,
                 equity=None if missing else round(capital+pnl/100,2),maxPositions=MAX_POSITIONS)
    result.update(risk=risk,paper=paper,positions=positions,alerts=book.get('alerts',[]))
    return result


def armed():
    return os.environ.get('ARM_DATE')==str(datetime.now(ist).date())
def page(public=False):
    market=(root/'overview.html').read_text(encoding='utf8')
    template=(root/('viewer.html' if public else 'desk.html')).read_text(encoding='utf8')
    before,content=template.split('<!--overview-->')
    summary,after=content.split('<!--end-overview-->')
    return (before+market.replace('<!--summary-->',summary)+after).encode()

class Web(Handler):
    def valid(self):
        return self.headers.get('Host') in ('127.0.0.1:8770','localhost:8770','127.0.0.1:8771')
    def reply(self,status,body=b'',kind='application/json',cookie=None):
        self.send_response(status)
        if status==200 and self.path in ('/overview','/scanner','/view/data','/dashboard.js','/dashboard.css','/portal.js','/scanner.js','/view/app.js','/view/app.css'):
            body=self.market_body(body)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Length',str(len(body)))
        if cookie is not None:
            self.send_header('Set-Cookie',f'pulse_session={cookie}; Path=/; HttpOnly; SameSite=Strict; Max-Age={owner.TTL if cookie else 0}')
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if not self.valid():return self.send_error(403)
        uid,rights=owner.identity(self.headers.get('Cookie',''))
        admin='admin' in rights
        if self.headers.get('X-Wifi') and not rights and self.path!='/':return self.reply(401)
        if self.path=='/users':
            if not admin:return self.reply(403)
            return self.reply(200,json.dumps(owner.manage()).encode())
        if self.path=='/view':
            return self.reply(200,page(True),'text/html')
        if self.path=='/view/data':
            snap=dashboard.overview()
            fields=('context','indices','sectors','total','advancing','declining','unchanged','gainers','losers',
                    'symbols','failures','loaded','loading','finished','now','schedule')
            return self.reply(200,json.dumps({k:snap[k] for k in fields},allow_nan=False).encode())
        if self.path in ('/view/app.js','/view/app.css'):
            css=self.path.endswith('.css')
            return self.reply(200,(root/('dashboard.css' if css else 'dashboard.js')).read_bytes(),
                              'text/css' if css else 'text/javascript')
        if self.path in ('/','/state','/portfolio','/scanner','/scanner.js','/portal.js','/overview','/dashboard.js','/dashboard.css') or self.path.startswith('/replay/'):
            signed=rights
            if self.path=='/':
                return self.reply(200,page().replace(b'<!--rights-->',b'<script>window.rights='+json.dumps(rights).encode()+b'</script>') if signed else (root/'signin.html').read_bytes(),'text/html')
            if not signed:return self.reply(401)
            if self.path in ('/scanner','/scanner.js') and 'scanner' not in rights:return self.reply(403)
            if self.path=='/overview' and 'dashboard' not in rights:return self.reply(403)
            if self.path=='/scanner':
                scan=scanner.snapshot()
                observer=research.latest
                if scan.get('version') and observer.get('serial'):
                    scan['version']+='-'+observer['serial']
                if scan.get('version') and self.headers.get('X-Pulse-Scan')==scan['version']:
                    scan.pop('rows')
                    scan.pop('tracker',None)
                else:
                    scan['research']=observer
                return self.reply(200,json.dumps(scan,allow_nan=False,separators=(',',':')).encode())
            if self.path=='/overview':
                return self.reply(200,json.dumps(dict(dashboard.overview(),quality=feed_health.latest,
                    news=news.snapshot(int(time.time()))),allow_nan=False).encode())
            if self.path in ('/dashboard.css','/dashboard.js','/scanner.js'):
                files={'/dashboard.css':'dashboard.css','/dashboard.js':'dashboard.js','/scanner.js':'scanner.js'}
                return self.reply(200,(root/files[self.path]).read_bytes(),'text/css' if self.path.endswith('css') else 'text/javascript')
            if self.path=='/portal.js':return self.reply(200,(root/'portal.js').read_bytes(),'text/javascript')
            if self.path.startswith('/replay/'):
                if not re.fullmatch(r'/replay/[A-Z0-9&-]{1,20}[.](NS|BO)',self.path):return self.reply(400)
                try:result=portfolio.replay(public_quote(self.path[8:]))
                except Exception:return self.reply(503)
            else:
                with guard:
                    if self.path=='/portfolio':
                        result=dict(lists=state.get('lists',portfolio.DEFAULT) if 'watchlists' in rights else {},
                                    journal=account_for(uid).get('journal',[]) if 'journal' in rights else [])
                    else:
                        result=account_view(uid,rights,datetime.now(ist))
            return self.reply(200,json.dumps(result).encode())
        if self.path=='/charts':self.path='/'
        super().do_GET()
    def do_POST(self):
        if not self.valid() or self.path not in ('/alerts','/login','/logout','/strategy','/watchlist','/users') or self.headers.get('Origin')!='http://'+self.headers['Host'] or self.headers.get('X-Pulse')!='1':return self.send_error(403)
        try:
            n=int(self.headers['Content-Length'])
            if not 0<n<4096:raise ValueError()
            d=json.loads(self.rfile.read(n))
            if not isinstance(d,dict):return self.reply(400)
            if self.path=='/login':
                if not owner.account.exists():return self.reply(503)
                try:token=owner.login(d['name'],d['password'])
                except TimeoutError:return self.reply(429)
                if not token:return self.reply(401)
                actor,_=owner.identity('pulse_session='+token)
                activity(actor,'Signed in')
                return self.reply(204,cookie=token)
            uid,rights=owner.identity(self.headers.get('Cookie',''),self.path=='/logout')
            if not rights:return self.reply(401)
            if self.path=='/users':
                if 'admin' not in rights:return self.reply(403)
                with guard:
                    if not owner.session(self.headers.get('Cookie','')):return self.reply(401)
                    records=owner.manage(d)
                    if not d['enabled'] or 'paper' not in d['rights']:
                        book=account_for(d['name'])
                        if book['positions']:
                            book['positions']={pid:dict(pos,enabled=False) for pid,pos in book['positions'].items()
                                               if pos['phase']=='Open'}
                            store_account(d['name'],book)
                    if not d['enabled']:
                        rules=state.get('marketAlerts',{})
                        if d['name'] in rules:
                            commit(marketAlerts={k:v for k,v in rules.items() if k!=d['name']})
                            for rule in rules[d['name']]:alert_checks.pop(rule['id'],None)
                    activity(uid,('Created ' if d['action']=='create' else 'Updated ' if d['enabled'] else 'Disabled ')+d['name'])
                return self.reply(200,json.dumps(records).encode())
            if self.path=='/logout':
                activity(uid,'Signed out')
                return self.reply(204,cookie='')
            with guard:
                if owner.identity(self.headers.get('Cookie',''))!=(uid,rights):return self.reply(401)
                if self.path=='/alerts':
                    rules=state.get('marketAlerts',{})
                    changed=intelligence.change(rules.get(uid,[]),d)
                    commit(marketAlerts={**rules,uid:changed})
                    if d['action']=='remove':alert_checks.pop(d['id'],None)
                    activity(uid,'Created alert' if d['action']=='create' else 'Removed alert')
                    return self.reply(204)
                if self.path=='/watchlist':
                    if 'watchlists' not in rights:return self.reply(403)
                    lists=portfolio.change_list(state.get('lists',portfolio.DEFAULT),d)
                    commit(lists=lists,revision=state.get('revision',0)+1)
                    activity(uid,'Edited watchlist')
                    return self.reply(204)
                if d.get('action')=='dailyCap':
                    if 'admin' not in rights:return self.reply(403)
                    cap=int(str(d['cap']))
                    if any(b.get('positions') for b in state.get('accounts',{}).values()):raise ValueError()
                    if not 1<=cap<=10000 or state['enabled'] or state['phase'] not in ('Idle','Closed','Waiting'):raise ValueError()
                    commit('Paper daily cap changed',dailyCap=cap)
                    activity(uid,'Changed daily risk limit')
                    return self.reply(204)
                if d.get('action')=='halt' and 'id' in d:
                    if 'paper' not in rights:return self.reply(403)
                    order_paper(uid,d,datetime.now(ist))
                    activity(uid,'Requested paper halt')
                elif d.get('action')=='halt':
                    if 'admin' not in rights or not state.get('live') or not d.get('tag') or d['tag']!=state.get('tag'):
                        return self.reply(403)
                    commit('Halt requested',enabled=False)
                elif d.get('mode')=='live':
                    if 'admin' not in rights:return self.reply(403)
                    if state['phase'] not in ('Idle','Closed','Waiting') or state['enabled']:raise ValueError()
                    x=validate(d)
                    today=str(datetime.now(ist).date())
                    if 'budget' in d or 'trail' in d:raise ValueError()
                    if not armed() or state.get('used')==today or not x['symbol'].startswith('NSE:'):raise ValueError()
                    commit('Started LIVE '+x['symbol'],highWater=None,activeStop=None,config=x,public=False,fill=None,entryInfo=None,indicator=None,exitPending=False,live=True,enabled=True,phase='Waiting',checked=None,tag='pulse'+secrets.token_hex(6),day=today,price=None,error='',parent=None)
                else:
                    if 'paper' not in rights or (d.get('mode')!='public' and 'admin' not in rights):return self.reply(403)
                    order_paper(uid,d,datetime.now(ist))
                    activity(uid,'Submitted paper strategy')
        except (KeyError,TypeError,ValueError,OverflowError):return self.send_error(400)
        self.send_response(204);self.end_headers()

def finish(s,now,p,q,reason,account,write):
    row=portfolio.closed_trade(s,now,p,q,reason)
    message=f"Paper sell {p} ({reason}) P&L {row['gross']}" if p else 'Expired. No verified exit price.'
    risk=budget(account,str(now.date()))
    loss=paise(risk['used'])+max(0,-paise(row['gross'] or 0))
    book=dict(day=risk['day'],used=loss,unknown=risk['unknown'] or row['gross'] is None)
    row['activeStop']=s.get('activeStop') or s['config']['stop']
    row['highWater']=s.get('highWater')
    updates={}
    if s.get('public'):
        suffix=' · Paper entries locked' if book['unknown'] or loss>=paise(risk['cap']) else ''
        updates['alerts']=alert(now,s['config']['symbol']+' · '+message+suffix,account)
    row['id']=s['tag']
    write(message,trades=account.get('trades',0)+int(row['gross'] is not None),
           wins=account.get('wins',0)+int((row['gross'] or 0)>0),
           unresolved=account.get('unresolved',0)+int(row['gross'] is None),realized=account.get('realized',0)+paise(row['gross'] or 0),lossBook=book,**updates,phase='Closed',enabled=False,journal=([row]+account.get('journal',[]))[:500],
           revision=account.get('revision',0)+1)

async def tick(call,now,slot=None,clock_fn=None):
    def current():
        if slot is None:return state
        uid,pid=slot
        return state.get('accounts',{}).get(uid,{}).get('positions',{}).get(pid)

    def write(message='',**changes):
        if slot is None:return commit(message,**changes)
        uid,pid=slot
        with guard:
            pos=current()
            if not pos:return
            book=account_for(uid)
            for field in ('journal','lossBook','alerts','revision','realized','trades','wins','unresolved'):
                if field in changes:book[field]=changes.pop(field)
            if changes.get('phase')=='Closed':
                del book['positions'][pid]
                if message in ('Entry window ended','Daily paper loss budget exceeded','Insufficient virtual cash'):
                    book['alerts']=alert(now,pos['config']['symbol']+' · '+message,book)
            else:book['positions'][pid]=dict(pos,**changes)
            store_account(uid,book)

    with guard:
        pos=current()
        if not pos:return
        s=pos.copy()
        if slot and s.get('live'):raise ValueError('Invalid paper position')
    phase=s['phase']
    if phase in ('Idle','Closed') or (phase=='Waiting' and not s['enabled']):return
    x=s['config'];tag=s['tag'];live=s['live']
    clock=now.strftime('%H:%M')
    expired=str(now.date())!=s['day']
    if phase=='Waiting' and (expired or clock>='15:00'):
        write('Entry window ended',enabled=False,phase='Closed');return
    if phase=='Waiting' and (not regular_day(now.date()) or clock<'09:16'):return
    public=not live and s.get('public',False)
    if slot and expired:
        q={'price':None}
    elif public:
        try:q=await asyncio.to_thread(paper_quote,x['symbol'])
        except Exception:q={'price':None}
    else:q=await call('inspect_market',symbol=x['symbol'],tag=tag)
    if slot and not expired:
        # Recheck the entry cutoff after a slow network request.
        now=clock_fn() if clock_fn else now
        clock=now.strftime('%H:%M')
        expired=str(now.date())!=s['day']
        if phase=='Waiting' and (expired or clock>='15:00'):
            write('Entry window ended',enabled=False,phase='Closed')
            return
    p=q['price']
    rules=x.get('rules',[])
    vote=agreement(q.get('analysis',{}),rules) if public and p and rules else 0
    with guard:
        pos=current()
        if not pos or pos['tag']!=tag or pos['phase']!=phase:return
        account=state if slot is None else account_for(slot[0])
        pos.update(price=p,checked=now.isoformat(timespec='seconds'),error='' if p else ('Paper paused. Public quote unavailable or older than 30 seconds.' if public else 'No recent trade'))
        if rules:
            pos['indicator']={1:'BUY',0:'WAIT',-1:'SELL'}[vote]
        halt=not pos['enabled'] or clock>='15:10' or expired
        if phase=='Waiting':
            if rules and vote!=1:return
            if halt or not p or not x['entry']<=p<=x['limit']:return
            if not live:
                risk=budget(account,str(now.date()))
                required=reserved(x)
                if slot:required=sum(reserved(t['config']) for t in account['positions'].values())
                if slot and funds(account,str(now.date()))['cash']<0:
                    write('Insufficient virtual cash',enabled=False,phase='Closed')
                    return
                if required>paise(risk['remaining']):
                    write('Daily paper loss budget exceeded',enabled=False,phase='Closed')
                    return
                stop=max(x['stop'],round(p-x['trail'],2)) if x.get('trail') else x['stop']
                updates=dict(alerts=alert(now,x['symbol']+' · Paper buy '+str(p),account)) if public else {}
                write('Paper buy '+str(p),phase='Open',fill=p,highWater=p,activeStop=stop,
                       entryInfo=portfolio.record(now,p,q,rules),**updates)
                return
            if not armed():return
            commit('Submitting cover order',phase='Submitting',used=s['day'])
        elif not live:
            if (public or slot) and expired:
                finish(s,now,None,q,'expired',account,write)
                return
            if not p:return
            stop=s.get('activeStop') or x['stop']
            if x.get('trail') and p>(s.get('highWater') or s['fill']):
                stop=max(stop,round(p-x['trail'],2))
                s.update(highWater=p,activeStop=stop)
                write(highWater=p,activeStop=stop)
            if halt or p<=stop or p>=x['target'] or vote==-1:
                if not pos['enabled']:reason='manual'
                elif halt:reason='time'
                elif p<=stop:reason='trailing stop' if stop>x['stop'] else 'stop'
                elif p>=x['target']:reason='target'
                else:reason='indicator'
                finish(s,now,p,q,reason,account,write)
            return
        else:
            parent=next((o for o in q['orders'] if o['tag']==tag and o['transaction_type']=='BUY'),None)
            if not parent or expired:
                state['error']='Reconcile in Kite immediately. No automatic retry.';return
            oid=parent['order_id']
            children=[o for o in q['orders'] if o['parent_order_id']==oid]
            if (parent['status'] in ('REJECTED','CANCELLED') and not parent['filled_quantity']) or (parent['status']=='COMPLETE' and sum(o['filled_quantity'] for o in children if o['transaction_type']=='SELL')==x['quantity']):
                commit('Broker reports closed or unfilled',phase='Closed',enabled=False);return
            if phase=='Exiting':
                state['error']='Exit pending. Check Kite now.';return
            if parent['status']=='COMPLETE' and not any(o['status']=='TRIGGER PENDING' for o in children):
                state['error']='Stop not confirmed. Check Kite now.';return
            if parent['status']!='COMPLETE' and parent['filled_quantity']:
                state['error']='Partial fill. Manage directly in Kite.';return
            if not (halt or (not p and parent['status']=='OPEN') or (p and (p>=x['target'] or p<=x['stop']))):
                if phase!='Open' and parent['status']=='COMPLETE':commit('Fill and stop confirmed',phase='Open')
                return
            commit('Exit requested',phase='Exiting')
    if phase=='Waiting':
        oid=await call('cover_buy',tag=tag,**{k:v for k,v in x.items() if k!='target'})
        commit('Broker acknowledgement '+oid,phase='Pending',parent=oid)
    else:await call('close_cover',parent=oid,tag=tag)

async def paper_cycle(call,clock=lambda:datetime.now(ist)):
    with guard:
        jobs=[(uid,pid) for uid,b in state.get('accounts',{}).items() for pid in b.get('positions',{})]
    pool=asyncio.Semaphore(6)
    broker=asyncio.Semaphore(1)
    async def process(slot):
        async with pool:
            try:
                uid,pid=slot
                with guard:
                    pos=state.get('accounts',{}).get(uid,{}).get('positions',{}).get(pid)
                    if not pos:return
                if pos['public']:await tick(call,clock(),slot,clock)
                else:
                    async with broker:await tick(call,clock(),slot,clock)
            except Exception:
                with guard:
                    pos=state.get('accounts',{}).get(uid,{}).get('positions',{}).get(pid)
                    if pos:pos.update(price=None,error='Paper quote or processing error')
    await asyncio.gather(*(process(job) for job in jobs))


async def paper_loop(call):
    while True:
        await paper_cycle(call)
        await asyncio.sleep(6)


async def run():
    global last_cycle
    params=StdioServerParameters(command=sys.executable,args=[str(root/'bridge.py')],env=dict(os.environ))
    async with stdio_client(params) as (r,w),ClientSession(r,w) as client:
        await client.initialize()
        async def call(name,**args):
            result=await asyncio.wait_for(client.call_tool(name,args),30)
            if result.isError:raise RuntimeError()
            value=result.content[0].text
            return json.loads(value) if name=='inspect_market' else value
        worker=asyncio.create_task(paper_loop(call))
        alerts_worker=asyncio.create_task(alert_loop())
        while True:
            try:await tick(call,datetime.now(ist))
            except Exception:
                with guard:state['error']='Kite or MCP error. Check login, quotes and orders in Kite.'
            last_cycle=time.monotonic()
            await asyncio.sleep(6)
if __name__=='__main__':
    news.start()
    scanner.start_tracker(statefile.parent)
    server=ThreadingHTTPServer(('127.0.0.1',8770),Web)
    threading.Thread(target=feed_health.run,args=(statefile.parent,),daemon=True).start()
    threading.Thread(target=research.run,args=(statefile.parent,),daemon=True).start()
    threading.Thread(target=server.serve_forever,daemon=True).start()
    asyncio.run(run())
