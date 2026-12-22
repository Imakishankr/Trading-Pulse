"""Local preflight against actual public data, using an isolated account. No broker loop."""
import tempfile,threading,secrets,sys
sys.stdout.reconfigure(encoding="utf8")
from pathlib import Path
from playwright.sync_api import sync_playwright
import owner,server

class Local(server.Web):
    def valid(self):
        return self.headers.get('Host')=='127.0.0.1:'+str(self.server.server_port)
    def log_message(self,*args):pass

with tempfile.TemporaryDirectory() as tmp,server.ThreadingHTTPServer(('127.0.0.1',0),Local) as http,sync_playwright() as pw:
    owner.account=Path(tmp)/'owner.json'
    server.statefile=Path(tmp)/'pulse.json'
    server.state=dict(phase='Idle',events=[],enabled=False)
    password=secrets.token_urlsafe(24)
    owner.provision('tester',password)
    threading.Thread(target=http.serve_forever,daemon=True).start()
    browser=pw.chromium.launch()
    page=browser.new_page(viewport={'width':1360,'height':940})
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto('http://127.0.0.1:'+str(http.server_port))
    page.fill('input[name=name]','tester')
    page.fill('input[type=password]',password)
    page.click('button')
    page.wait_for_function("document.querySelector('#feed')?.textContent.startsWith('Last scan')",timeout=80000)
    print(page.locator('#overview').inner_text()[:700],errors)
    Path('dist').mkdir(exist_ok=True)
    page.screenshot(path='dist/day2-check.png')
    page.click('#compareIndex')
    page.click('#theme')
    page.set_viewport_size({'width':390,'height':844})
    page.wait_for_timeout(250)
    page.screenshot(path='dist/day2-narrow.png')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    for dst in ['system','watch','strategyPanel','ticketBox','journal','overview']:
        page.click('#links a[href="#'+dst+'"]')
        page.wait_for_selector('#'+dst,state='visible')
    page.click('#logout')
    page.wait_for_selector('input[type=password]')
    assert not errors,errors
    browser.close()
    http.shutdown()
    print('PASS sign-in, quotes, navigation and sign-out')
