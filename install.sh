#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
test -s snapshot.js || python3 app.py --snapshot
apt-get update
apt-get install -y python3-venv
id pulse >/dev/null 2>&1 || useradd -r -s /usr/sbin/nologin pulse
install -d /opt/pulse
install -m 644 VERSION overview.html viewer.html intelligence.py research.py feed_health.py news.py tracker.py scanner.py scanner.js dashboard.py dashboard.js dashboard.css owner.py portfolio.py portal.js signin.html indicators.py market.py panel.js prices.js login.py app.py bridge.py server.py index.html desk.html snapshot.js requirements.txt /opt/pulse/
python3 -m venv /opt/pulse/env
/opt/pulse/env/bin/pip install -r requirements.txt
if [ ! -e /etc/pulse.env ]; then
  install -m 600 /dev/null /etc/pulse.env
  printf 'KITE_KEY=\nKITE_USER=\nKITE_TOKEN=\nARM_DATE=\n' >/etc/pulse.env
fi
install -m 644 pulse.service /etc/systemd/system/
systemctl daemon-reload
install -d -o pulse -g pulse -m 700 /var/lib/pulse
if [ ! -f /var/lib/pulse/owner.json ]; then
  runuser -u pulse -- env STATE_DIRECTORY=/var/lib/pulse /opt/pulse/env/bin/python /opt/pulse/owner.py
fi
systemctl enable pulse
systemctl restart pulse
