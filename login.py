from getpass import getpass
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from kiteconnect import KiteConnect
import os,re
os.umask(0o077)
path=Path('/etc/pulse.env')
key=input('Kite Connect API key: ').strip()
user=input('Expected Kite user ID: ').strip()
kite=KiteConnect(api_key=key)
print('Open in your browser and sign in:',kite.login_url())
redirect=getpass('Paste the redirected URL here (hidden): ')
token=parse_qs(urlparse(redirect).query)['request_token'][0]
session=kite.generate_session(token,api_secret=getpass('API secret (hidden): '))
if session['user_id']!=user:raise SystemExit('Account mismatch')
access=session['access_token']
if not all(re.fullmatch('[A-Za-z0-9_-]+',v) for v in (key,user,access)):raise SystemExit('Unexpected credential format')
temp=path.with_suffix('.new')
temp.write_text(f'KITE_KEY={key}\nKITE_USER={user}\nKITE_TOKEN={access}\nARM_DATE=\n')
os.replace(temp,path)
print('Session saved with live entries locked. Restart pulse to apply.')
