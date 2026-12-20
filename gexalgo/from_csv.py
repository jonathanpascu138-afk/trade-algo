"""Walls aus der CSV-Datei der Cboe-Webseite berechnen (Weg A, von Hand heruntergeladen).

1. Im Browser: https://www.cboe.com/delayed_quotes/ndx/quote_table
   Options Range = All, Expiration = All, dann "Download CSV".
2. Im Terminal:  python -m gexalgo.from_csv
   (nimmt automatisch die neueste Cboe-Datei aus ~/Downloads, oder Pfad angeben)

Format der Datei (Cboe "quotedata"):
  Zeile 1: Name, "Last: 21345.67", ...
  Zeile 2: "Date: December 18, 2026 at 4:15 PM EST", ...
  Zeile 3: Expiration Date,Calls,Last Sale,Net,Bid,Ask,Volume,IV,Delta,Gamma,Open Interest,Strike,
           Puts,Last Sale,Net,Bid,Ask,Volume,IV,Delta,Gamma,Open Interest
"""
from __future__ import annotations

import argparse
import csv
import glob
import os
import re

import pandas as pd

from .cboe import TZ, save_snapshot
from .gex import gex_profile, levels_from_profile, parse_occ


def _num(x) -> float:
    try:
        return float(str(x).replace(",", "").strip())
    except ValueError:
        return float("nan")


def parse_quotedata(path: str) -> tuple[pd.DataFrame, float, pd.Timestamp]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    head = ",".join(rows[0] + rows[1])
    m = re.search(r"Last:\s*([\d,\.]+)", head)
    if not m:
        raise ValueError("Kein 'Last:'-Kurs im Dateikopf – ist das die Cboe-Datei (quotedata)?")
    spot = _num(m.group(1))
    m = re.search(r"Date:\s*([A-Za-z]+ \d{1,2},\s*\d{4})(?: at (\d{1,2}:\d{2} [AP]M))?", head)
    if m:
        asof = pd.Timestamp(f"{m.group(1)} {m.group(2) or '4:15 PM'}").tz_localize(TZ)
    else:
        asof = pd.Timestamp.now(tz=TZ)
    hdr_i = next((i for i, r in enumerate(rows[:15]) if any(c.strip().lower() == "strike" for c in r)), None)
    if hdr_i is None:
        raise ValueError(f"Keine Kopfzeile mit 'Strike' gefunden. Erste Zeilen: {rows[:4]}")
    hdr = [h.strip().lower() for h in rows[hdr_i]]
    gi = [i for i, h in enumerate(hdr) if h == "gamma"]
    oi = [i for i, h in enumerate(hdr) if h in ("open interest", "int", "oi", "open int")]
    si = hdr.index("strike")
    ei = next((i for i, h in enumerate(hdr) if h.startswith("expiration")), None)
    if len(gi) != 2 or len(oi) != 2:
        raise ValueError(f"Spalten Gamma/Open Interest nicht je zweimal gefunden. Kopfzeile: {rows[hdr_i]}")
    out = []
    for r in rows[hdr_i + 1:]:
        if len(r) <= max(gi + oi + [si]):
            continue
        exp = pd.to_datetime(r[ei].strip(), errors="coerce") if ei is not None else pd.NaT
        if pd.isna(exp):
            # Verfall aus dem Optionssymbol (z. B. NDXP261221C27810000) lesen
            sym = next((parse_occ(c.strip()) for c in r if parse_occ(c.strip())), None)
            exp = sym[1] if sym else pd.NaT
        if pd.isna(exp):
            continue
        sk = re.search(r"(\d[\d,]*\.?\d*)\s*$", r[si].strip())     # "NDXP 27810.00" oder "27810.00"
        if not sk:
            continue
        k = _num(sk.group(1))
        for cp, g, o in (("C", gi[0], oi[0]), ("P", gi[1], oi[1])):
            out.append({"root": "NDX", "expiry": exp, "cp": cp, "strike": k,
                        "gamma": _num(r[g]) if r[g].strip() else 0.0, "oi": _num(r[o]) if r[o].strip() else 0.0})
    if not out:
        raise ValueError(f"Keine Optionszeilen erkannt. Kopfzeile: {rows[hdr_i]}, erste Zeile: {rows[hdr_i + 1:hdr_i + 2]}")
    chain = pd.DataFrame(out).dropna(subset=["strike"])
    # Cboe listet NDX und NDXP (PM-Settlement) mit gleichen Strikes -> pro Strike summieren
    chain = chain.groupby(["root", "expiry", "cp", "strike"], as_index=False)[["gamma", "oi"]].agg(
        {"gamma": "mean", "oi": "sum"})
    return chain, spot, asof


def _looks_like_chain(path: str) -> bool:
    try:
        with open(path, encoding="utf-8-sig", errors="ignore") as f:
            head = "".join(f.readline() for _ in range(15)).lower()
        return "strike" in head and "gamma" in head
    except OSError:
        return False


def newest_download() -> str:
    """Neueste CSV in ~/Downloads, die eine Optionstabelle mit Strike und Gamma enthält (Name egal)."""
    files = sorted(glob.glob(os.path.expanduser("~/Downloads/*.csv")), key=os.path.getmtime, reverse=True)
    for f in files[:30]:
        if _looks_like_chain(f):
            return f
    names = ", ".join(os.path.basename(f) for f in files[:5]) or "keine CSV-Dateien"
    raise SystemExit("Keine Cboe-Optionstabelle (CSV mit 'Strike' und 'Gamma') in ~/Downloads gefunden.\n"
                     f"Neueste CSV-Dateien dort: {names}\n"
                     "Pfad direkt angeben:  .venv/bin/python -m gexalgo.from_csv /pfad/zur/datei.csv")


def next_opex(asof: pd.Timestamp) -> pd.Timestamp:
    """Nächster monatlicher Verfall (3. Freitag) ab dem Stand-Datum."""
    d = pd.Timestamp(asof.date())
    for add in range(0, 3):
        m = (d + pd.DateOffset(months=add)).replace(day=1)
        days = pd.date_range(m, periods=28, freq="D")
        third_fri = days[days.weekday == 4][2]
        if third_fri >= d:
            return third_fri
    return d


def _row(label, lv, basis):
    cells = [lv.call_wall, lv.put_wall, lv.zero_gamma]
    txt = f"{label:<22}" + "".join(f"{c:>12,.0f}" for c in cells)
    if basis is not None:
        txt += "   | NQ:" + "".join(f"{c + basis:>10,.2f}" for c in cells)
    return txt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="?")
    ap.add_argument("--outdir", default="data/gex")
    ap.add_argument("--max-dte", type=int, default=45)
    ap.add_argument("--nq", type=float, help="NQ-Kurs zum selben Zeitpunkt -> Walls zusätzlich in NQ-Preisen")
    ap.add_argument("--force", action="store_true", help="Tag überschreiben/doppelt speichern")
    a = ap.parse_args()
    path = a.csv or newest_download()
    chain, spot, asof = parse_quotedata(path)
    basis = a.nq - spot if a.nq else None
    print(f"Datei: {path}\nStand: {asof}  NDX: {spot:,.2f}  Optionen: {len(chain):,}  OI gesamt: {chain['oi'].sum():,.0f}")
    if basis is not None:
        print(f"NQ: {a.nq:,.2f}  -> Basis NQ-NDX: {basis:+,.2f}")
    print(f"\n{'Verfälle':<22}{'Call Wall':>12}{'Put Wall':>12}{'Zero Gamma':>12}")
    for label, dte in (("0DTE", 0), ("bis 7 Tage", 7), ("bis 45 Tage (Std.)", 45), ("alle", 3650)):
        prof = gex_profile(chain, spot, asof, max_dte=dte)
        if not prof.empty:
            print(_row(label, levels_from_profile(prof, spot), basis))
    opex = next_opex(asof)
    oc = chain[chain["expiry"] == opex]
    if not oc.empty:
        prof = gex_profile(oc, spot, None, strike_range=0.15)
        print(_row(f"nur Opex {opex.date()}", levels_from_profile(prof, spot), basis))
        for col, title in (("C", "Calls"), ("P", "Puts")):
            top = prof[col].abs().sort_values(ascending=False).head(3)
            top = top[top > 0]
            fmt = (lambda k: f"{k:,.0f}" + (f" (NQ {k + basis:,.2f})" if basis is not None else ""))
            print(f"  Opex stärkste {title} (ohne Spot-Filter): " + ", ".join(fmt(k) for k in top.index))
    print()
    save_snapshot(chain, spot, asof, a.outdir, a.max_dte, force=a.force)


if __name__ == "__main__":
    main()
