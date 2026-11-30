#!/bin/bash
set -euo pipefail
[[ $EUID -eq 0 ]] || exit 1
SRC=$(cd "$(dirname "$0")/.." && pwd)
DEST=/mnt/data/hydroponics-v3
[[ ! -e "$DEST/config.json" ]] || { echo 'Existing v3: back up and update manually'; exit 1; }
apt update
apt install -y python3-flask python3-waitress python3-serial python3-paho-mqtt python3-openpyxl
id hydroponics >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin hydroponics
usermod -aG dialout hydroponics
mkdir -p "$DEST" /mnt/data/hydroponics-v3-state
cp -a "$SRC/." "$DEST/"
chown -R root:root "$DEST"
chmod -R a+rX "$DEST"
chown hydroponics:hydroponics /mnt/data/hydroponics-v3-state
chmod 750 /mnt/data/hydroponics-v3-state
install -m 644 "$DEST/deploy/hydroponics-v3.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable hydroponics-v3
# Explicit start after checking old port usage.
echo 'Check port 8080, then systemctl start hydroponics-v3'
