import tempfile, subprocess,re
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    for page in ('','charts'):
        r=subprocess.run([r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe','--headless','--disable-gpu','--no-first-run','--user-data-dir='+d,'--virtual-time-budget=5500','--dump-dom','http://127.0.0.1:8771/'+page],capture_output=True,timeout=35)
        html=r.stdout.decode('utf8','replace')
        print(page, re.findall(r'<div class="venue"><small>([^<]*)</small><div><strong>([^<]*)',html),re.findall(r'<small id="source">([^<]*)',html))
        if page:
            assert html.count('class="venue"')==2 and 'NaN%' not in html and '1-minute bars' in html
        else:assert 'Sign in to your desk' in html and 'id="ticketBox"' not in html
