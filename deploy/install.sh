#!/bin/bash
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo 'Run as root'; exit 1; }
SRC=$(cd "$(dirname "$0")/.." && pwd)
DEST=/mnt/data/hydroponics
if [[ "$SRC" != "$DEST" && -e "$DEST/config.json" ]]; then
 echo "Existing project at $DEST; back up and update manually."; exit 1
fi
apt update
apt install -y python3 python3-flask python3-waitress python3-paho-mqtt mosquitto-clients
id hydroponics >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin hydroponics
mkdir -p "$DEST"
if [[ "$SRC" != "$DEST" ]]; then cp -a "$SRC/." "$DEST/"; fi
chown -R root:root "$DEST"
chmod -R a+rX "$DEST"
install -m 644 "$DEST/deploy/hydroponics.service" /etc/systemd/system/hydroponics.service
systemctl daemon-reload
systemctl enable --now hydroponics.service
systemctl status hydroponics.service --no-pager
