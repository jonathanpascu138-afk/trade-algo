#!/usr/bin/env bash
# Startet den Bot auf einem Bybit-Demo-Konto und startet ihn bei Absturz neu.
cd "$(dirname "$0")"
set -a; source .env; set +a
while true; do
  python -m scalper.bot --exchange bybit --demo
  echo "Bot beendet, Neustart in 30 s"; sleep 30
done
