#!/usr/bin/env bash
# Einmalig auf einem Ubuntu/Debian-Server ausführen (als root):
#   curl -fsSL https://raw.githubusercontent.com/... | bash   ODER   bash deploy/setup_server.sh
# Danach läuft der Bot als systemd-Dienst: startet beim Booten, Neustart bei Absturz.
set -euo pipefail
REPO=https://github.com/jonathanpascu138-afk/trade-algo.git
BRANCH=claude/dreamy-cori-i17vm5
DIR=/opt/trade-algo

apt-get update -y && apt-get install -y git python3 python3-venv
id -u trader &>/dev/null || useradd --system --create-home --shell /usr/sbin/nologin trader

if [ -d "$DIR/.git" ]; then git -C "$DIR" pull --ff-only; else git clone -b "$BRANCH" "$REPO" "$DIR"; fi
python3 -m venv "$DIR/.venv"
"$DIR/.venv/bin/pip" install -q -r "$DIR/requirements.txt"

if [ ! -f "$DIR/.env" ]; then
  read -rp "Demo API-Key: " KEY </dev/tty
  read -rsp "Demo API-Secret: " SECRET </dev/tty; echo
  printf 'EX_KEY=%s\nEX_SECRET=%s\n' "$KEY" "$SECRET" > "$DIR/.env"
fi
chmod 600 "$DIR/.env"
chown -R trader:trader "$DIR"

cp "$DIR/deploy/trade-algo.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now trade-algo
echo "Fertig. Status: systemctl status trade-algo | Log: journalctl -u trade-algo -f"
