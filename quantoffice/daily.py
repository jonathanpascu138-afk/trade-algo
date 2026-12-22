"""Der tägliche Lauf: neue Kurse holen, alle Figuren weiterlernen lassen, das Büro neu bauen.

  python -m quantoffice.daily          # erster Lauf etwa 30 Minuten, danach ein paar Minuten

An den Regeln ändert sich dabei nichts. Jede Variante übt mit dem neuen Tag weiter, Ada lernt alle 30 Tage neu,
der Chef verteilt am Monatsersten das Budget, und jedes Quartal gibt es neue Zeugnisse.
Ergebnis: office/live/ mit allen Dateien der Seite.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import numpy as np

from . import data, export, page, panel
from .pipeline import run

SITE = Path("office/live")
KNOWN = ("2026-11-30", 117_759)      # Kontostand, den jeder Lauf wieder treffen muss. Sonst stimmt etwas mit den Daten nicht


def check(d: dict) -> None:
    hours = (int((np.datetime64(KNOWN[0]) - np.datetime64(d["meta"]["from"])).astype(int)) + 1) * 24
    then = sum(d["team"]["equity"][:hours])
    if abs(then / KNOWN[1] - 1) > 0.005:
        raise SystemExit(f"FEHLER: Kontostand am {KNOWN[0]} ist {then} $ statt {KNOWN[1]} $. Die Seite wird nicht erneuert.")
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
    data.main()
    panel.build()
    d = export.build(run())
    check(d)
    site(d)
    live, money = d["team"]["live"], sum(d["team"]["equity"])
    best = sorted(((sum(w["pnl"][-24:]), w["name"]) for w in d["workers"]), reverse=True)
    print(f"FERTIG bis {d['meta']['to']}: Konto {money} $, seit 1. Dezember {100 * live['total']:+.1f} % "
          f"(Bitcoin {100 * live['bitcoin']:+.1f} %, {live['days']} Tage), am letzten Tag vorn {best[0][1]} {best[0][0]:+d} $, "
          f"hinten {best[-1][1]} {best[-1][0]:+d} $")


if __name__ == "__main__":
    main()
