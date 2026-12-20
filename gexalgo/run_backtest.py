"""Backtest starten.

  # mit echten Daten
  python -m gexalgo.run_backtest --bars data/nq_1m.csv --levels data/gex/levels.csv
  # Demo mit künstlichen Daten
  python -m gexalgo.run_backtest --demo
  # Parameter-Raster
  python -m gexalgo.run_backtest --bars ... --levels ... --grid
"""
from __future__ import annotations

import argparse
import itertools
import json

import pandas as pd

from . import backtest as bt
from .config import MNQ, Instrument, PropConfig, StrategyConfig
from .data import attach_basis, load_bars, load_levels


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bars")
    ap.add_argument("--levels", default="data/gex/levels.csv")
    ap.add_argument("--levels-in", choices=["ndx", "nq"], default="ndx",
                    help="ndx = Walls sind NDX-Strikes (Standard), nq = schon in NQ-Preisen")
    ap.add_argument("--tz", default="America/New_York", help="Zeitzone der CSV, falls ohne Angabe")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--micro", action="store_true", help="MNQ statt NQ")
    ap.add_argument("--entry-offset", type=float, default=StrategyConfig.entry_offset)
    ap.add_argument("--stop", type=float, default=StrategyConfig.stop_beyond)
    ap.add_argument("--rr", type=float, default=StrategyConfig.rr)
    ap.add_argument("--contracts", type=int, default=PropConfig.contracts)
    ap.add_argument("--grid", action="store_true")
    ap.add_argument("--out", default="data/gex_trades.csv")
    a = ap.parse_args()

    if a.demo:
        from .synthetic import make
        bars, levels = make()
    else:
        if not a.bars:
            ap.error("--bars angeben (oder --demo)")
        bars, levels = load_bars(a.bars, a.tz), load_levels(a.levels, a.tz)
    levels = attach_basis(levels, bars, "nq" if a.demo else a.levels_in)
    inst = MNQ if a.micro else Instrument()
    prop = PropConfig(contracts=a.contracts)
    print(f"Kerzen: {len(bars)} ({bars.index[0]} – {bars.index[-1]}), Level-Snapshots: {len(levels)}")

    if a.grid:
        rows = []
        for off, stop, rr in itertools.product([0, 5, 10, 20], [10, 15, 25, 40], [1, 1.5, 2, 3]):
            s = StrategyConfig(entry_offset=off, stop_beyond=stop, rr=rr)
            st = bt.stats(bt.trades_frame(bt.run(bars, levels, s, inst, prop)), prop)
            rows.append({"offset": off, "stop": stop, "rr": rr, **{k: st.get(k) for k in
                         ("trades", "winrate_%", "profit_factor", "net_usd", "max_dd_usd", "blown_on")}})
        print(pd.DataFrame(rows).sort_values("net_usd", ascending=False).head(15).to_string(index=False))
        print("\nAchtung: Das beste Raster-Ergebnis ist fast immer überangepasst. "
              "Auf einem Zeitraum wählen, auf einem anderen prüfen.")
        return

    s = StrategyConfig(entry_offset=a.entry_offset, stop_beyond=a.stop, rr=a.rr)
    tr = bt.trades_frame(bt.run(bars, levels, s, inst, prop))
    print(json.dumps(bt.stats(tr, prop), indent=2, default=str, ensure_ascii=False))
    if not tr.empty:
        import os
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        tr.to_csv(a.out, index=False)
        print(f"Trades gespeichert: {a.out}")


if __name__ == "__main__":
    main()
