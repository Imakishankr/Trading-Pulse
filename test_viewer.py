"""Exercise the read-only market page without any external requests."""
import time
from playwright.sync_api import sync_playwright
import server,dashboard
from pathlib import Path

stamp=int(time.time())
quotes={s:dict(price=101,previous=100,stamp=stamp,points=[[stamp-60,100],[stamp,101]]) for s in dashboard.SYMBOLS}
fixture=dict(dashboard.summarize(quotes,stamp),now=stamp,loading=False,finished=stamp,schedule=dict(inside=True,until=stamp+3600))
def handle(route):
    url=route.request.url.split(':8780',1)[1]
    if url=='/':return route.fulfill(body=server.page(True),content_type='text/html')
    if url=='/view/data':return route.fulfill(json=fixture)
    if url=='/charts':return route.fulfill(body='Charts',content_type='text/html')
    files={'/prices.js':'prices.js','/view/app.js':'dashboard.js','/view/app.css':'dashboard.css'}
    if url not in files:return route.abort()
    route.fulfill(path=Path(files[url]))
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    for w in (360,390,768,1440):
        page=browser.new_page(viewport=dict(width=w,height=900),has_touch=w<800)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.route('**/*',handle)
        page.goto('http://127.0.0.1:8780/')
        page.wait_for_selector('.move',timeout=4000)
        assert page.locator('.bench').count()==3
        assert not page.locator('#paper,#ticketBox,#journal,#watch').count()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),w
        page.click('#theme')
        page.click('#compareIndex')
        assert page.locator('#plot circle').count()==3
        page.locator('.move').first.click()
        page.wait_for_url('**/charts#RELIANCE.NS',timeout=3000)
        assert not errors,errors
        page.close()
    browser.close()
print('PASS shared view at four widths, theme, comparison, mover links and private controls absent')
