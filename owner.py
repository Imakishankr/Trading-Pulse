"""Console owner and delegated accounts. Sessions expire on restart."""
from pathlib import Path
from http.cookies import SimpleCookie, CookieError
import os, hashlib, json, secrets, time, threading, getpass, re

account=Path(os.getenv('STATE_DIRECTORY','.'))/'owner.json'
lock=threading.Lock()
sessions={}
attempts=[]
TTL=8*3600

def derive(password,salt):
    return hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()

def provision(name,password):
    if not re.fullmatch(r'[a-zA-Z0-9_.-]{2,32}',name) or not 15<=len(password)<=128:
        raise ValueError('Use a 2-32 character username and a 15-128 character passphrase.')
    salt=secrets.token_hex(16)
    payload=dict(name=name,salt=salt,digest=derive(password,salt))
    tmp=account.with_suffix('.tmp')
    with open(tmp,'x',encoding='utf8') as f:
        os.chmod(tmp,0o600)
        json.dump(payload,f)
    os.replace(tmp,account)
    sessions.clear()

RIGHTS=('dashboard','scanner','watchlists','journal','paper')

def users():
    file=account.with_name('users.json')
    return json.loads(file.read_text()) if file.exists() else {}

def manage(d=None):
    with lock:
        records=users()
        if d is not None:
            name=d['name']
            rights=d['rights']
            if (not isinstance(name,str) or not re.fullmatch('[a-z0-9_.-]{2,32}',name)
                or name==json.loads(account.read_text())['name'].lower()
                or not isinstance(rights,list) or any(k not in RIGHTS for k in rights)
                or type(d['enabled']) is not bool or not rights):raise ValueError()
            if d['action']=='create':
                if name in records or len(records)>=50:raise ValueError()
                records[name]={}
            elif d['action']!='update' or name not in records:raise ValueError()
            password=d.get('password','')
            if password or not records[name]:
                if not isinstance(password,str) or not 15<=len(password)<=128:raise ValueError()
                salt=secrets.token_hex(16)
                records[name].update(salt=salt,digest=derive(password,salt))
            records[name].update(rights=sorted(set(rights)),enabled=d['enabled'])
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w',dir=account.parent,delete=False) as tmp:
                json.dump(records,tmp)
            os.replace(tmp.name,account.with_name('users.json'))
            for token,entry in list(sessions.items()):
                if entry[1]==name:del sessions[token]
        return [dict(name=n,rights=u['rights'],enabled=u['enabled']) for n,u in records.items()]

def login(name,password):
    if not isinstance(name,str) or not isinstance(password,str) or len(password)>128:return None
    with lock:
        now=time.monotonic()
        attempts[:]=[(t,u) for t,u in attempts if now-t<60]
        if len(attempts)>=50 or sum(u==name for t,u in attempts)>=5:raise TimeoutError()
        attempts.append((now,name))
        if not account.exists():return None
        user=json.loads(account.read_text())
        admin=user['name']==name
        if not admin:user=users().get(name)
        if not user or not user.get('enabled',True) or not secrets.compare_digest(derive(password,user['salt']),user['digest']):
            return None
        attempts.pop()
        for token,exp in list(sessions.items()):
            if exp[0]<=now:del sessions[token]
        if len(sessions)>=128:sessions.pop(next(iter(sessions)))
        token=secrets.token_urlsafe(32)
        sessions[token]=(now+TTL,name,('admin',*RIGHTS) if admin else tuple(user['rights']))
        return token

def identity(header,logout=False):
    try:
        token=SimpleCookie(header)['pulse_session'].value
    except (CookieError,KeyError,ValueError):return None,()
    with lock:
        expiry=sessions.pop(token,0) if logout else sessions.get(token,0)
        if not expiry or expiry[0]<=time.monotonic():return None,()
        return ('@owner' if 'admin' in expiry[2] else expiry[1]),expiry[2]

def session_counts():
    from collections import Counter
    with lock:
        now=time.monotonic()
        return dict(Counter(name for expiry,name,_ in sessions.values() if expiry>now))


def session(header,logout=False):
    return identity(header,logout)[1]

if __name__=='__main__':
    print('Create the private Pulse portal login. This is separate from Ubuntu and Kite.')
    while True:
        name=input('Portal username [pulse]: ').strip() or 'pulse'
        password=getpass.getpass('New portal passphrase (15 to 128 characters): ')
        if password!=getpass.getpass('Repeat portal passphrase: '):
            print('Passphrases differ. Try again.')
            continue
        try:provision(name,password)
        except ValueError as exc:
            print(exc)
            continue
        print('Portal login saved. Restart Pulse to clear existing sessions.')
        break
