"""Single owner, provisioned only from the VM console. Sessions expire on restart."""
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

def login(name,password):
    if not isinstance(name,str) or not isinstance(password,str) or len(password)>128:return None
    with lock:
        now=time.monotonic()
        attempts[:]=[t for t in attempts if now-t<60]
        if len(attempts)>=5:raise TimeoutError()
        attempts.append(now)
        if not account.exists():return None
        user=json.loads(account.read_text())
        if not secrets.compare_digest(derive(password,user['salt']),user['digest']) or user['name']!=name:
            return None
        attempts.clear()
        for token,exp in list(sessions.items()):
            if exp<=now:del sessions[token]
        if len(sessions)>=8:sessions.pop(next(iter(sessions)))
        token=secrets.token_urlsafe(32)
        sessions[token]=now+TTL
        return token

def session(header,logout=False):
    try:
        token=SimpleCookie(header)['pulse_session'].value
    except (CookieError,KeyError,ValueError):return False
    with lock:
        expiry=sessions.pop(token,0) if logout else sessions.get(token,0)
        return expiry>time.monotonic()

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
