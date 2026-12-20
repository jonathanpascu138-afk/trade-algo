"""Zeilen für den TradingView-Indikator aus data/gex/levels.csv erzeugen.

    python -m gexalgo.tv_levels            # alle Tage (für Rückblick im Chart)
    python -m gexalgo.tv_levels --last 1   # nur die Levels für den nächsten Handelstag

Format je Zeile: Handelstag,CallWall,PutWall,ZeroGamma (NDX-Strikes).
Handelstag = der Tag, an dem die Levels gelten: bei einem Snapshot nach 16:00 ET der nächste Werktag.
"""
from __future__ import annotations

import argparse
import math

import pandas as pd
from pandas.tseries.offsets import BDay

TZ = "America/New_York"


def trading_day(ts: pd.Timestamp) -> pd.Timestamp:
    ts = ts.tz_convert(TZ) if ts.tzinfo else ts.tz_localize(TZ)
    d = pd.Timestamp(ts.date())
    if ts.hour >= 16 or d.weekday() >= 5:
        d = d + BDay(1)
    return d


def tv_line(row) -> str:
    z = row.get("zero_gamma")
    z = "" if z is None or (isinstance(z, float) and math.isnan(z)) else f"{z:g}"
    return f"{trading_day(pd.Timestamp(row['ts'])).date()},{row['call_wall']:g},{row['put_wall']:g},{z}".rstrip(",")


def lines(path: str, last: int = 0) -> list[str]:
    df = pd.read_csv(path)
    out = {}
    for _, r in df.iterrows():
        ln = tv_line(r)
        out[ln.split(",")[0]] = ln   # pro Handelstag gilt der letzte Snapshot
    res = list(out.values())
    return res[-last:] if last else res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--levels", default="data/gex/levels.csv")
    ap.add_argument("--last", type=int, default=0)
    a = ap.parse_args()
    print(";".join(lines(a.levels, a.last)))


if __name__ == "__main__":
    main()
