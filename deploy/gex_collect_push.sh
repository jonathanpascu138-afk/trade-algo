#!/bin/bash
# Sammelt die GEX-Daten (Cboe) und lädt sie in den Branch "gex-data" hoch.
# Von dort liest die tägliche Claude-Aufgabe die Levels und schickt dir die Nachricht.
# Läuft automatisch über launchd (siehe gex_setup_mac.sh). Von Hand testen:
#   bash ~/trade-algo/deploy/gex_collect_push.sh --force
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
WT="$(dirname "$REPO")/trade-algo-gexdata"
PY="$REPO/.venv/bin/python"
echo "=== $(date) ==="

if [ ! -d "$WT" ]; then
  if git -C "$REPO" fetch -q origin gex-data 2>/dev/null; then
    git -C "$REPO" worktree add -B gex-data "$WT" origin/gex-data
  else
    git -C "$REPO" worktree add --detach "$WT"
    git -C "$WT" checkout -q --orphan gex-data
    git -C "$WT" rm -rq --cached .
    find "$WT" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
  fi
else
  git -C "$WT" pull -q origin gex-data 2>/dev/null || true
fi

cd "$REPO"
"$PY" -m gexalgo.cboe --outdir "$WT/data/gex" "$@"

git -C "$WT" add data/gex
if git -C "$WT" diff --cached --quiet; then
  echo "Nichts Neues zum Hochladen."
else
  git -C "$WT" commit -q -m "GEX-Daten $(date +%F)"
  git -C "$WT" push -q -u origin gex-data
  echo "Hochgeladen nach Branch gex-data."
fi
