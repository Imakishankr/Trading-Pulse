#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
test -s snapshot.js || python3 app.py --snapshot
apt-get update
apt-get install -y python3-venv
id pulse >/dev/null 2>&1 || useradd -r -s /usr/sbin/nologin pulse
install -d /opt/pulse
install -m 644 VERSION indicators.py market.py panel.js prices.js login.py app.py bridge.py server.py index.html desk.html snapshot.js requirements.txt /opt/pulse/
python3 -m venv /opt/pulse/env
/opt/pulse/env/bin/pip install -r requirements.txt
if [ ! -e /etc/pulse.env ]; then
  install -m 600 /dev/null /etc/pulse.env
  printf 'KITE_KEY=\nKITE_USER=\nKITE_TOKEN=\nARM_DATE=\n' >/etc/pulse.env
fi
install -m 644 pulse.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable pulse
systemctl restart pulse
