#!/bin/bash
# Einrichtung auf dem Mac – ein Befehl im Terminal:
#   curl -fsSL https://raw.githubusercontent.com/jonathanpascu138-afk/trade-algo/claude/pensive-sagan-ftlljh/deploy/gex_setup_mac.sh | bash
# Macht: Repo nach ~/trade-algo holen, Python-Umgebung anlegen, GitHub-Anmeldung prüfen,
# tägliche Aufgabe (Mo–Fr 22:45) einrichten und einmal testen.
set -euo pipefail
BRANCH="claude/pensive-sagan-ftlljh"
REPO="$HOME/trade-algo"
LABEL="com.trade-algo.gex"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

echo "1/5  Werkzeuge prüfen ..."
if ! xcode-select -p >/dev/null 2>&1; then
  echo "     Git/Python fehlen. Es öffnet sich ein Fenster: 'Installieren' klicken, warten,"
  echo "     danach diesen Befehl noch einmal ausführen."
  xcode-select --install || true
  exit 1
fi

echo "2/5  Repo holen nach $REPO ..."
if [ -d "$REPO/.git" ]; then
  git -C "$REPO" fetch -q origin "$BRANCH"
  git -C "$REPO" checkout -q "$BRANCH"
  git -C "$REPO" pull -q origin "$BRANCH"
else
  git clone -q -b "$BRANCH" https://github.com/jonathanpascu138-afk/trade-algo.git "$REPO"
fi

echo "3/5  Python-Umgebung anlegen ..."
[ -x "$REPO/.venv/bin/python" ] || python3 -m venv "$REPO/.venv"
"$REPO/.venv/bin/pip" install -q --upgrade pip
"$REPO/.venv/bin/pip" install -q "pandas>=2.1" "numpy>=1.26"

echo "4/5  GitHub-Anmeldung prüfen (zum Hochladen der Daten) ..."
if ! git -C "$REPO" push --dry-run -q origin "HEAD:refs/heads/gex-login-test" >/dev/null 2>&1; then
  echo
  echo "     Dein Mac darf noch nicht zu GitHub hochladen. So geht's (einmalig):"
  echo "     a) Im Browser: https://github.com/settings/tokens?type=beta -> 'Generate new token'"
  echo "        Repository access: nur 'trade-algo', Permissions: Contents = Read and write."
  echo "     b) Im Terminal:  cd ~/trade-algo && git push origin HEAD:refs/heads/gex-login-test"
  echo "        Benutzername: dein GitHub-Name, Passwort: den Token einfügen."
  echo "        Danach: git push origin --delete gex-login-test"
  echo "     c) Diesen Einrichtungs-Befehl noch einmal ausführen."
  exit 1
fi

echo "5/5  Tägliche Aufgabe einrichten (Mo–Fr 22:45) ..."
mkdir -p "$HOME/Library/LaunchAgents" "$REPO/data"
{
  echo '<?xml version="1.0" encoding="UTF-8"?>'
  echo '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">'
  echo '<plist version="1.0"><dict>'
  echo "  <key>Label</key><string>$LABEL</string>"
  echo "  <key>ProgramArguments</key><array><string>/bin/bash</string><string>$REPO/deploy/gex_collect_push.sh</string></array>"
  echo '  <key>StartCalendarInterval</key><array>'
  for d in 1 2 3 4 5; do
    echo "    <dict><key>Weekday</key><integer>$d</integer><key>Hour</key><integer>22</integer><key>Minute</key><integer>45</integer></dict>"
  done
  echo '  </array>'
  echo "  <key>StandardOutPath</key><string>$REPO/data/gex_collect.log</string>"
  echo "  <key>StandardErrorPath</key><string>$REPO/data/gex_collect.log</string>"
  echo '</dict></plist>'
} > "$PLIST"
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"

echo
echo "Test-Lauf ..."
bash "$REPO/deploy/gex_collect_push.sh" --force
echo
echo "Fertig. Der Mac sammelt Mo–Fr um 22:45 (schläft er, holt er es beim Aufwachen nach)."
echo "Log ansehen: cat ~/trade-algo/data/gex_collect.log"
