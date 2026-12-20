"""NDX-Optionskette (kostenlos, 15 Min verzögert) von Cboe laden und speichern.

Einmal pro Handelstag nach 16:15 ET laufen lassen:
    python -m gexalgo.cboe
Speichert
  data/gex/chains/YYYY-MM-DD.csv.gz  – Kette pro Strike (Gamma, OI, IV), um Walls später
                                       mit anderen Einstellungen neu zu berechnen
  data/gex/levels.csv                – Call Wall, Put Wall, Zero Gamma, Spot (für den Backtest)
Die Walls sind NDX-Strikes. Die Basis (NQ minus NDX) berechnet der Backtest aus den NQ-Kerzen.
"""
from __future__ import annotations

import argparse
import json
import os
import urllib.request

import pandas as pd

from .gex import chain_to_frame, gex_profile, levels_from_profile

URL = "https://cdn.cboe.com/api/global/delayed_quotes/options/{sym}.json"
TZ = "America/New_York"


def fetch_chain(symbol: str = "_NDX") -> dict:
    req = urllib.request.Request(URL.format(sym=symbol), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["data"]


def spot_of(data: dict) -> float:
    for k in ("current_price", "close", "prev_day_close"):
        if data.get(k):
            return float(data[k])
    raise KeyError(f"Kein Spot-Kurs in der Antwort, Felder: {sorted(data)[:20]}")


def levels_row(chain: pd.DataFrame, spot: float, asof: pd.Timestamp, max_dte: int = 45) -> dict:
    lv = levels_from_profile(gex_profile(chain, spot, asof, max_dte=max_dte), spot)
    return {"ts": asof.isoformat(), "spot": spot, "call_wall": lv.call_wall, "put_wall": lv.put_wall,
            "zero_gamma": lv.zero_gamma, "total_gex": lv.total_gex, "max_dte": max_dte}


def append_row(path: str, row: dict):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    pd.DataFrame([row]).to_csv(path, mode="a", header=not os.path.exists(path), index=False)


def save_snapshot(chain: pd.DataFrame, spot: float, asof: pd.Timestamp, outdir: str = "data/gex",
                  max_dte: int = 45, keep_dte: int = 90, keep_range: float = 0.20, force: bool = False) -> dict | None:
    """Kette archivieren und Walls an levels.csv anhängen (einmal pro Handelstag)."""
    chain_path = os.path.join(outdir, "chains", f"{asof.date()}.csv.gz")
    if os.path.exists(chain_path) and not force:
        print(f"Für {asof.date()} schon gespeichert: {chain_path}")
        return None
    if chain.empty:
        raise RuntimeError("Optionskette leer")
    dte = (chain["expiry"] - asof.normalize().tz_localize(None)).dt.days
    keep = chain[(dte >= 0) & (dte <= keep_dte) & (chain["strike"].between(spot * (1 - keep_range), spot * (1 + keep_range)))]
    os.makedirs(os.path.dirname(chain_path), exist_ok=True)
    keep.assign(spot=spot, ts=asof.isoformat()).to_csv(chain_path, index=False, compression="gzip")
    row = levels_row(chain, spot, asof, max_dte)
    append_row(os.path.join(outdir, "levels.csv"), row)
    print(row)
    from .tv_levels import tv_line
    print(f"\nFür TradingView (in das Feld 'Levels' des Indikators einfügen):\n{tv_line(row)}")
    return row


def collect(symbol="_NDX", outdir="data/gex", max_dte=45, force=False) -> dict | None:
    asof = pd.Timestamp.now(tz=TZ)
    if asof.weekday() >= 5 and not force:
        print("Wochenende – nichts zu tun.")
        return None
    data = fetch_chain(symbol)
    chain = chain_to_frame(data["options"], extra=("iv", "delta", "volume"))
    return save_snapshot(chain, spot_of(data), asof, outdir, max_dte, force=force)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol", default="_NDX")
    ap.add_argument("--outdir", default="data/gex")
    ap.add_argument("--max-dte", type=int, default=45, help="Verfälle bis so viele Tage für die Walls")
    ap.add_argument("--force", action="store_true", help="auch am Wochenende / doppelt sammeln")
    a = ap.parse_args()
    collect(a.symbol, a.outdir, a.max_dte, force=a.force)


if __name__ == "__main__":
    main()
