#!/bin/bash
set -euo pipefail
trap 'echo "Upgrade failed on line $LINENO" >&2' ERR
echo 'Checking strategy and service configuration'
cd "$(dirname "$0")"
if [ ! -f /var/lib/pulse/owner.json ]; then
    install -m 644 owner.py /opt/pulse/owner.py
    runuser -u pulse -- env STATE_DIRECTORY=/var/lib/pulse /opt/pulse/env/bin/python /opt/pulse/owner.py
fi
python3 - <<'PY'
from pathlib import Path
from datetime import datetime,timezone,timedelta
import json
p=Path('/var/lib/pulse/pulse.json')
s=json.loads(p.read_text()) if p.exists() else dict(enabled=False,phase='Idle')
day=str(datetime.now(timezone(timedelta(hours=5,minutes=30))).date())
s['armed']=any(line.startswith('ARM_DATE=') and day in line for line in Path('/etc/pulse.env').read_text().splitlines())
cancelled_paper = (s['phase']=='Waiting' and s.get('live') is False
                   and s.get('fill') is None and not s.get('parent') and not s.get('exitPending'))
if any(b.get('positions') for b in s.get('accounts',{}).values()):
    raise SystemExit('Close or cancel all paper positions before upgrade')
if s['armed'] or s['enabled'] or (s['phase'] not in ('Idle','Closed') and not cancelled_paper):
    raise SystemExit('Stop and reconcile strategies before upgrade')
PY
cmp requirements.txt /opt/pulse/requirements.txt || { echo 'Dependency change requires a reviewed install'; exit 1; }
cmp pulse.service /etc/systemd/system/pulse.service || { echo 'Service change requires a reviewed install'; exit 1; }
backup=$(mktemp -d /opt/pulse-backup-XXXXXX)
for f in VERSION overview.html viewer.html intelligence.py research.py feed_health.py news.py tracker.py scanner.py scanner.js dashboard.py dashboard.js dashboard.css owner.py portfolio.py portal.js signin.html indicators.py market.py panel.js prices.js app.py server.py desk.html index.html bridge.py login.py; do
    if test -f "/opt/pulse/$f"; then cp "/opt/pulse/$f" "$backup/"; fi
done
echo "Backup $backup"
install -m 644 VERSION overview.html viewer.html intelligence.py research.py feed_health.py news.py tracker.py scanner.py scanner.js dashboard.py dashboard.js dashboard.css owner.py portfolio.py portal.js signin.html indicators.py bridge.py login.py market.py panel.js prices.js app.py server.py desk.html index.html /opt/pulse/
systemctl restart pulse
sleep 5
systemctl is-active pulse
curl -fsS http://127.0.0.1:8770/ | grep -q 'Sign in'
echo
echo 'Upgrade installed. Refresh the Pulse dashboard.'
