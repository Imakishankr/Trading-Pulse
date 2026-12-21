#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python3 - <<'PY'
from urllib.request import urlopen
import json
s=json.load(urlopen('http://127.0.0.1:8770/state',timeout=5))
if s['armed'] or s['enabled'] or s['phase'] not in ('Idle','Closed'):
    raise SystemExit('Stop and reconcile strategies before upgrade')
PY
cmp requirements.txt /opt/pulse/requirements.txt || { echo 'Dependency change requires a reviewed install'; exit 1; }
cmp pulse.service /etc/systemd/system/pulse.service || { echo 'Service change requires a reviewed install'; exit 1; }
backup=$(mktemp -d /opt/pulse-backup-XXXXXX)
for f in VERSION indicators.py market.py panel.js prices.js app.py server.py desk.html index.html bridge.py login.py; do
    if test -f "/opt/pulse/$f"; then cp "/opt/pulse/$f" "$backup/"; fi
done
echo "Backup $backup"
install -m 644 VERSION indicators.py bridge.py login.py market.py panel.js prices.js app.py server.py desk.html index.html /opt/pulse/
systemctl restart pulse
sleep 5
systemctl is-active pulse
curl -fsS http://127.0.0.1:8770/state
echo
echo 'Upgrade installed. Refresh the Pulse dashboard.'
