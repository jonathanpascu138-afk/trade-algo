"""python -m scalper.run_backtest BTCUSDT 2026-01 2026-02 ... [--fee 0.0005]

Teilt die Daten 60/40 in In-Sample und Out-of-Sample. Nur das OOS-Ergebnis zählt.
"""
import argparse
import json

from .backtest import run_backtest, stats
from .config import Config
from .data import download


def main():
    p = argparse.ArgumentParser()
    p.add_argument("symbol")
    p.add_argument("months", nargs="+")
    p.add_argument("--fee", type=float, default=None)
    a = p.parse_args()
    cfg = Config()
    if a.fee is not None:
        cfg.costs.taker_fee = a.fee
    df = download(a.symbol, a.months)
    cut = df.index[int(len(df) * 0.6)]
    for name, part in (("IN-SAMPLE", df[:cut]), ("OUT-OF-SAMPLE", df[cut:])):
        t, curve, g = run_backtest(part, cfg)
        print(name, part.index[0].date(), "->", part.index[-1].date())
        print(json.dumps(stats(t, curve, cfg.risk.equity), indent=2, default=str))
        for r in g.reasons:
            print("  ", r)


if __name__ == "__main__":
    main()
