import subprocess,tempfile,pathlib
p=pathlib.Path('check.html')
p.write_text(pathlib.Path('index.html').read_text(encoding='utf-8').replace('<script src=', '''<script>window.onerror=(m,u,l)=>document.title=m+l</script><script src=''').replace('</script></html>',"""for(const s of Object.keys(data)){key=s;exchange=s.split('.')[1];render();if(document.body.innerText.includes('NaN'))throw Error()}
$('ranges').lastChild.click();$('mode').selectedIndex=1;render();
simulate(Array.from({length:54},(_,i)=>[i,i,0,0,i]),Array.from({length:54},(_,i)=>i===50?1:-1))
document.title=$('stats').textContent+$('log').textContent; if($('stats').innerText.includes('1.00')&&$('log').textContent.includes('51'))document.title='PASS'+Object.keys(data).length
</script></html>"""),encoding='utf8')
try:
 with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    r=subprocess.run([r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe','--headless','--disable-gpu','--no-first-run','--user-data-dir='+d,'--dump-dom',p.resolve().as_uri()],capture_output=True,timeout=20)
    print(r.stdout[:320],r.stderr[-250:])
finally:p.unlink()
