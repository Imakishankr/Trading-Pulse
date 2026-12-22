from mobile_charts import *
from threading import Thread
from unittest.mock import patch,MagicMock
upstream=MagicMock()
upstream.getresponse.return_value.status=200
upstream.getresponse.return_value.read.return_value=b'public'
upstream.getresponse.return_value.getheader.return_value='text/plain'
relay=patch('mobile_charts.HTTPConnection',return_value=upstream)
relay.start()
with ThreadingHTTPServer(('127.0.0.1',0),Charts) as s:
    s.allowed=IPv4Network('127.0.0.0/8')
    Thread(target=s.serve_forever,daemon=True).start()
    def check(path,expected,method='GET'):
        c=HTTPConnection(*s.server_address)
        c.request(method,path,headers={'Host':f'{HOST}:{PORT}'})
        r=c.getresponse()
        assert r.status==expected,(path,r.status)
        r.read()
        c.close()
    check('/',200)
    assert upstream.request.call_args.args==('GET','/view')
    for path in ('/view','/view/data','/view/app.css','/view/app.js','/charts'):check(path,200)
    check('/view/../state',404)
    check('/view/data',501,'POST')
    check('/market/TCS.BO',200)
    check('/state',404)
    check('/overview',404)
    check('/dashboard.js',404)
    check('/portfolio',404)
    check('/scanner',404)
    check('/scanner.js',404)
    check('/login',501,'POST')
    check('/portal.js',404)
    check('/strategy',501,'POST')
    check('/market/../state',404)
    upstream.getresponse.return_value.status=404
    with patch('dashboard.last_start',__import__('time').time()):
        for route in ('/','/view/data','/view/app.js','/view/app.css'):check(route,200)
    check('/state',404)
    s.allowed=set()
    check('/',403)
    s.shutdown()
    assert upstream.request.call_count==11
    relay.stop()
    print('PASS')
