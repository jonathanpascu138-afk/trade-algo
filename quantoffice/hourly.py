"""Der automatische Lauf, alle vier Stunden: neue Kurse holen, alle Figuren weiterlernen lassen, das Büro neu bauen.

  python -m quantoffice.hourly         # ein paar Minuten, auch auf einem frischen Rechner

Bis gestern kommen die Kurse aus dem Archiv, die Stunden seither sind vorläufig (live.py).
An den Regeln ändert sich dabei nichts. Jede Variante übt mit jeder neuen Stunde weiter, Ada lernt alle 30 Tage neu,
der Chef verteilt am Monatsersten das Budget, und jedes Quartal gibt es neue Zeugnisse.
Ergebnis: office/live/ mit allen Dateien der Seite.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import numpy as np

from . import broker, data, export, live, pack, page, panel
from .pipeline import run

SITE = Path("office/live")
KNOWN = ("2026-11-30", 143_298)      # Kontostand, den jeder Lauf wieder treffen muss. Sonst stimmt etwas mit den Daten nicht


def check(d: dict) -> None:
    hours = (int((np.datetime64(KNOWN[0]) - np.datetime64(d["meta"]["from"])).astype(int)) + 1) * 24
    then = sum(d["team"]["equity"][:hours])
    if abs(then / KNOWN[1] - 1) > 0.005:
        raise SystemExit(f"FEHLER: Kontostand am {KNOWN[0]} ist {then} $ statt {KNOWN[1]} $. Die Seite wird nicht erneuert.")
    if then != KNOWN[1]:
        print(f"HINWEIS: Kontostand am {KNOWN[0]} ist {then} $ statt {KNOWN[1]} $. Die Vergangenheit hat sich verändert.", flush=True)
    if len(d["team"]["equity"]) != d["meta"]["hours"] or not d["team"]["live"]:
        raise SystemExit("FEHLER: Es fehlen Tage. Die Seite wird nicht erneuert.")


def site(d: dict) -> None:
    text = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
    shutil.rmtree(SITE, ignore_errors=True)
    shutil.copytree(page.WEB, SITE)
    (SITE / "data.json").write_text(text, encoding="utf-8")
    index = SITE / "index.html"
    size = len(text.encode())
    index.write_text(re.sub(r"/\*BYTES\*/\d+", f"/*BYTES*/{size}", index.read_text(encoding="utf-8")), encoding="utf-8")


def main() -> None:
    pack.unpack()
    data.main()
    panel.build()
    got = live.append()
    print(f"Live: {got['hours']} Stunden, {got['coins']} von {got['coins'] + len(got['missing'])} Coins; ohne Live-Kurs: {', '.join(got['missing']) or 'keiner'}", flush=True)
    broker.TARGETS.unlink(missing_ok=True)
    office = run()
    d = export.build(office)
    d["meta"]["no_live"] = got["missing"]
    check(d)
    site(export.now(d))
    broker.TARGETS.write_text(json.dumps(broker.targets(office)), encoding="utf-8")       # erst nach der Prüfung: für das Demo-Konto
    test, money = d["team"]["live"], sum(d["team"]["equity"])
    until = np.datetime64(d["meta"]["from"], "h") + np.timedelta64(d["meta"]["hours"], "h")
    best = sorted(((sum(w["pnl"][-24:]), w["name"]) for w in d["workers"]), reverse=True)
    print(f"FERTIG bis {until}:00 UTC: Konto {money} $, seit 1. Dezember {100 * test['total']:+.1f} % "
          f"(Bitcoin {100 * test['bitcoin']:+.1f} %, {test['days']} Tage), letzte 24 Stunden vorn {best[0][1]} {best[0][0]:+d} $, "
          f"hinten {best[-1][1]} {best[-1][0]:+d} $")


if __name__ == "__main__":
    main()
