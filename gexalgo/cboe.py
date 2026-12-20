"""NDX-Optionskette (kostenlos, 15 Min verzögert) von Cboe laden und GEX-Walls speichern.

Täglich nach Handelsschluss laufen lassen (z. B. 16:30 ET), dann baut sich eine
Level-Historie für den Backtest auf:
    python -m gexalgo.cboe --out data/gex_levels.csv
Die Walls sind NDX-Strikes. Die Basis (NQ minus NDX) berechnet der Backtest aus
deinen NQ-Kerzen zum Zeitpunkt des Snapshots.
"""
import argparse
import json
import os
import urllib.request

import pandas as pd

from .gex import chain_to_frame, gex_profile, levels_from_profile

URL = "https://cdn.cboe.com/api/global/delayed_quotes/options/{sym}.json"


def fetch_chain(symbol: str = "_NDX") -> dict:
    req = urllib.request.Request(URL.format(sym=symbol), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["data"]


def snapshot(symbol: str = "_NDX", max_dte: int = 45) -> dict:
    data = fetch_chain(symbol)
    spot = float(data["current_price"])
    asof = pd.Timestamp.now(tz="America/New_York")
    prof = gex_profile(chain_to_frame(data["options"]), spot, asof, max_dte=max_dte)
    lv = levels_from_profile(prof, spot)
    return {"ts": asof.isoformat(), "spot": spot, "call_wall": lv.call_wall, "put_wall": lv.put_wall,
            "zero_gamma": lv.zero_gamma, "total_gex": lv.total_gex}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol", default="_NDX")
    ap.add_argument("--max-dte", type=int, default=45)
    ap.add_argument("--out", default="data/gex_levels.csv")
    a = ap.parse_args()
    row = snapshot(a.symbol, a.max_dte)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    pd.DataFrame([row]).to_csv(a.out, mode="a", header=not os.path.exists(a.out), index=False)
    print(row)


if __name__ == "__main__":
    main()
