"""Walls aus den gespeicherten Ketten neu berechnen, z. B. mit anderem Verfalls-Fenster:
    python -m gexalgo.rebuild_levels --max-dte 7 --out data/gex/levels_dte7.csv
"""
from __future__ import annotations

import argparse
import glob
import os

import pandas as pd

from .cboe import levels_row


def rebuild(chain_dir: str, max_dte: int) -> pd.DataFrame:
    rows = []
    for f in sorted(glob.glob(os.path.join(chain_dir, "*.csv.gz"))):
        c = pd.read_csv(f, parse_dates=["expiry"])
        asof = pd.Timestamp(c["ts"].iloc[0])
        rows.append(levels_row(c, float(c["spot"].iloc[0]), asof, max_dte))
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chains", default="data/gex/chains")
    ap.add_argument("--max-dte", type=int, default=45)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    df = rebuild(a.chains, a.max_dte)
    df.to_csv(a.out, index=False)
    print(f"{len(df)} Tage -> {a.out}")


if __name__ == "__main__":
    main()
