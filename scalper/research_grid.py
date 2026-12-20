import glob, itertools, sys
import pandas as pd

from scalper.data import load_csv
from scalper.backtest import run_backtest, stats
from scalper.config import Config

df = pd.concat(load_csv(f) for f in sorted(glob.glob("data/*.csv"))).sort_index()
def rs(tf):
    if tf == "1min": return df
    return df.resample(tf).agg({"open":"first","high":"max","low":"min","close":"last","volume":"sum"}).dropna()
cut = df.index[int(len(df)*0.6)]
rows=[]
for tf in ["1min","5min","15min"]:
    d = rs(tf)
    for fee, slip in [(0,0),(0.0005,0.0001),(0.0002,0.00005)]:
        for sl, tp in [(1.5,2.5),(1.0,3.0),(2.0,2.0)]:
            c = Config(); c.risk.max_drawdown=1; c.risk.daily_loss_limit=1
            c.costs.taker_fee=fee; c.costs.slippage=slip
            c.strategy.sl_atr, c.strategy.tp_atr = sl, tp
            c.strategy.min_atr_pct = 0.0008 if tf=="1min" else 0.0015 if tf=="5min" else 0.003
            c.strategy.max_atr_pct = 0.02
            for name, part in (("IS", d[:cut]), ("OOS", d[cut:])):
                t, cv, _ = run_backtest(part, c)
                s = stats(t, cv, c.risk.equity)
                rows.append(dict(tf=tf, fee=fee, sl=sl, tp=tp, part=name, n=s.get("trades",0), pf=s.get("profit_factor"), ret=s.get("return_%"), dd=s.get("max_dd_%")))
r = pd.DataFrame(rows)
print(r.pivot_table(index=["tf","fee","sl","tp"], columns="part", values=["n","pf","ret"]).to_string())
