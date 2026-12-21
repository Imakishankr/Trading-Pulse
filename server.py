import asyncio,os,math,secrets,copy
from app import *
from market import paper_quote
from indicators import RULES, agreement
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
statefile=Path(os.getenv('STATE_DIRECTORY','.'))/'pulse.json'
state=json.loads(statefile.read_text()) if statefile.exists() else dict(phase='Idle',events=[],enabled=False)
guard=threading.RLock()
def commit(event='',**changes):
    with guard:save(event,changes)
def save(event,changes):
    new={**state,**changes}
    if event:new['events']=([datetime.now(ist).isoformat(timespec='seconds')+' '+event]+state['events'])[:100]
    tmp=statefile.with_suffix('.tmp')
    tmp.write_text(json.dumps(new))
    os.replace(tmp,statefile)
    state.update(new)

def validate(d):
    if not re.fullmatch(r'(NSE|BSE):[A-Z0-9&-]{1,20}',d['symbol']):raise ValueError()
    x={'symbol':d['symbol'],'quantity':int(str(d['quantity']))}
    for n in ['entry','stop','limit','target']:
        v=float(d[n])
        if not math.isfinite(v) or round(v,2)!=v:raise ValueError()
        x[n]=v
    if not (0<x['stop']<x['entry']<=x['limit']<x['target'] and 1<=x['quantity']<=100 and x['quantity']*x['limit']<=10000 and (x['limit']-x['stop'])*x['quantity']<=200):raise ValueError()
    rules=d.get('rules',[])
    if not isinstance(rules,list) or any(r not in RULES for r in rules) or len(set(rules))!=len(rules):
        raise ValueError()
    if rules:
        if d.get('mode')!='public':raise ValueError()
        x['rules']=rules
    return x

def armed():
    return os.environ.get('ARM_DATE')==str(datetime.now(ist).date())
class Web(Handler):
    def valid(self):
        return self.headers.get('Host') in ('127.0.0.1:8770','localhost:8770','127.0.0.1:8771')
    def do_GET(self):
        if not self.valid():return self.send_error(403)
        if self.path in ('/','/state'):
            with guard:
                raw=(root/'desk.html').read_bytes() if self.path=='/' else json.dumps(dict(state,armed=armed())).encode()
            self.send_response(200)
            self.send_header('Content-Type',('text/html' if self.path=='/' else 'application/json')+'; charset=utf-8')
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Frame-Options','DENY')
            self.end_headers()
            self.wfile.write(raw)
        else:
            if self.path=='/charts':self.path='/'
            super().do_GET()
    def do_POST(self):
        if not self.valid() or self.path!='/strategy' or self.headers.get('Origin')!='http://'+self.headers['Host'] or self.headers.get('X-Pulse')!='1':return self.send_error(403)
        try:
            n=int(self.headers['Content-Length'])
            if not 0<n<4096:raise ValueError()
            d=json.loads(self.rfile.read(n))
            with guard:
                if d.get('action')=='halt':
                    commit('Halt requested',enabled=False)
                else:
                    if state['phase'] not in ('Idle','Closed','Waiting') or state['enabled']:raise ValueError()
                    x=validate(d)
                    if d['mode'] not in ('live','paper','public'):raise ValueError()
                    live=d['mode']=='live'
                    today=str(datetime.now(ist).date())
                    if live and (not armed() or state.get('used')==today or not x['symbol'].startswith('NSE:')):raise ValueError()
                    commit('Started '+('LIVE ' if live else 'paper ')+x['symbol'],config=x,public=d["mode"]=="public",fill=None,indicator=None,exitPending=False,live=live,enabled=True,phase='Waiting',checked=None,tag='pulse'+secrets.token_hex(6),day=today,price=None,error='',parent=None)
        except (KeyError,TypeError,ValueError,OverflowError):return self.send_error(400)
        self.send_response(204);self.end_headers()

async def tick(call,now):
    with guard:
        s=state.copy()
    phase=s['phase']
    if phase in ('Idle','Closed') or (phase=='Waiting' and not s['enabled']):return
    x=s['config'];tag=s['tag'];live=s['live']
    clock=now.strftime('%H:%M')
    expired=str(now.date())!=s['day']
    if phase=='Waiting' and (expired or clock>='15:00'):
        commit('Entry window ended',enabled=False,phase='Closed');return
    if phase=='Waiting' and (now.weekday()>4 or clock<'09:16'):return
    public=not live and s.get('public',False)
    if public:
        try:q=await asyncio.to_thread(paper_quote,x['symbol'])
        except Exception:q={'price':None}
    else:q=await call('inspect_market',symbol=x['symbol'],tag=tag)
    p=q['price']
    rules=x.get('rules',[])
    vote=agreement(q.get('analysis',{}),rules) if public and p and rules else 0
    with guard:
        if state['tag']!=tag:return
        state.update(price=p,checked=now.isoformat(timespec='seconds'),error='' if p else ('Paper paused. Public quote unavailable or older than 30 seconds.' if public else 'No recent trade'))
        if rules:
            state['indicator']={1:'BUY',0:'WAIT',-1:'SELL'}[vote]
        halt=not state['enabled'] or clock>='15:10' or expired
        if phase=='Waiting':
            if rules and vote!=1:return
            if halt or not p or not x['entry']<=p<=x['limit']:return
            if not live:
                commit('Paper buy '+str(p),phase='Open',fill=p);return
            if not armed():return
            commit('Submitting cover order',phase='Submitting',used=s['day'])
        elif not live:
            if public and expired:
                commit('Paper session expired without a confirmed exit price. P&L unavailable.',phase='Closed',enabled=False)
                return
            if p and (halt or p<=x['stop'] or p>=x['target'] or vote==-1):
                reason='halt/time' if halt else 'stop' if p<=x['stop'] else 'target' if p>=x['target'] else 'indicator'
                commit('Paper sell '+str(p)+' ('+reason+')'+' P&L '+str(round((p-s['fill'])*x['quantity'],2)),phase='Closed',enabled=False)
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

async def run():
    params=StdioServerParameters(command=sys.executable,args=[str(root/'bridge.py')],env=dict(os.environ))
    async with stdio_client(params) as (r,w),ClientSession(r,w) as client:
        await client.initialize()
        async def call(name,**args):
            result=await asyncio.wait_for(client.call_tool(name,args),30)
            if result.isError:raise RuntimeError()
            value=result.content[0].text
            return json.loads(value) if name=='inspect_market' else value
        while True:
            try:await tick(call,datetime.now(ist))
            except Exception:
                with guard:state['error']='Kite or MCP error. Check login, quotes and orders in Kite.'
            await asyncio.sleep(6)
if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',8770),Web)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    asyncio.run(run())
