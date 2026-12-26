"""Build a release from the committed Git tree, excluding untracked machine state."""
import hashlib, pathlib, re, subprocess, tarfile
root=pathlib.Path(__file__).resolve().parent
def git(*args):
    return subprocess.check_output(['git',*args],cwd=root).decode().strip()
if git('status','--porcelain','--untracked-files=no'):
    raise SystemExit('Commit tracked changes before packaging.')
version=git('show','HEAD:VERSION')
if not re.fullmatch(r'\d+\.\d+\.\d+',version):raise SystemExit('Invalid VERSION')
out=root/'dist'
out.mkdir(exist_ok=True)
archive=out/f'pulse-{version}.tar.gz'
git('archive','--format=tar.gz','--output='+str(archive),'HEAD')
with tarfile.open(archive) as pkg:
    names=set(pkg.getnames())
    required={'viewer.html','overview.html','wifi.py','wifi_cert.py','intelligence.py','research.py','feed_health.py','news.py','tracker.py','scanner.py','scanner.js','dashboard.py','dashboard.js','dashboard.css','app.py','owner.py','signin.html','portfolio.py','portal.js','market.py','indicators.py','panel.js','prices.js','server.py','login.py','bridge.py','requirements.txt',
              'pulse.service','install.sh','upgrade.sh','desk.html','index.html','VERSION','mobile_charts.py'}
    assert required<=names,required-names
    assert not names.intersection({'owner.json','users.json','pulse.json','mobile.local.json','snapshot.js','pulse.env','.env'})
digest=hashlib.sha256(archive.read_bytes()).hexdigest()
(out/(archive.name+'.sha256')).write_bytes(f'{digest}  {archive.name}\n'.encode())
print(archive.name,git('rev-parse','HEAD'),digest)
