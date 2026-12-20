"""Bar-für-Bar-Backtest mit Gebühren, Slippage und Prop-Risikoregeln.

Konservativ: Treffen Stop und Ziel im selben Bar, wird der Stop gewertet.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import Config
from .risk import RiskGuard, position_size
from .strategy import compute_signals


@dataclass
class Trade:
    entry_time: pd.Timestamp
    exit_time: pd.Timestamp
    side: int
    entry: float
    exit: float
    qty: float
    pnl: float
    reason: str


def run_backtest(df: pd.DataFrame, cfg: Config):
    s, rc, cc = cfg.strategy, cfg.risk, cfg.costs
    d = compute_signals(df, s)
    o, h, l, c = (d[k].to_numpy() for k in ("open", "high", "low", "close"))
    sig, a = d["signal"].to_numpy(), d["atr"].to_numpy()
    idx = d.index

    equity, guard = rc.equity, RiskGuard(rc)
    pos = None
    trades, curve = [], np.empty(len(d))
    fee, slip = cc.taker_fee, cc.slippage

    for i in range(len(d)):
        guard.new_bar(idx[i], equity)
        if pos is not None:
            side, entry, qty, sl, tp, t0, bars = pos
            hit_sl = l[i] <= sl if side == 1 else h[i] >= sl
            hit_tp = h[i] >= tp if side == 1 else l[i] <= tp
            px, why = None, None
            if hit_sl:
                px, why = (min(o[i], sl) if side == 1 else max(o[i], sl)), "SL"
            elif hit_tp:
                px, why = tp, "TP"
            elif bars + 1 >= s.max_bars_in_trade or guard.halted:
                px, why = c[i], "TIME" if not guard.halted else "HALT"
            if px is not None:
                px *= (1 - slip * side)
                pnl = side * (px - entry) * qty - fee * qty * (entry + px)
                equity += pnl
                trades.append(Trade(t0, idx[i], side, entry, px, qty, pnl, why))
                guard.on_trade_closed(pnl)
                pos = None
            else:
                pos[6] = bars + 1
        # Signal von Bar i-1 -> Einstieg zum Open von Bar i
        if pos is None and i > 0 and sig[i - 1] != 0 and guard.can_trade(equity):
            side = int(sig[i - 1])
            entry = o[i] * (1 + slip * side)
            sl = entry - side * s.sl_atr * a[i - 1]
            tp = entry + side * s.tp_atr * a[i - 1]
            qty = position_size(equity, entry, sl, rc)
            if qty > 0:
                pos = [side, entry, qty, sl, tp, idx[i], 0]
                # Stop schon im Einstiegsbar möglich
                if (l[i] <= sl if side == 1 else h[i] >= sl):
                    px = sl * (1 - slip * side)
                    pnl = side * (px - entry) * qty - fee * qty * (entry + px)
                    equity += pnl
                    trades.append(Trade(idx[i], idx[i], side, entry, px, qty, pnl, "SL"))
                    guard.on_trade_closed(pnl)
                    pos = None
        curve[i] = equity
    return pd.DataFrame([t.__dict__ for t in trades]), pd.Series(curve, index=idx), guard


def stats(trades: pd.DataFrame, curve: pd.Series, start_equity: float) -> dict:
    if trades.empty:
        return {"trades": 0}
    wins = trades[trades.pnl > 0]
    losses = trades[trades.pnl <= 0]
    dd = (curve / curve.cummax() - 1).min()
    daily = curve.resample("D").last().pct_change().dropna()
    sharpe = daily.mean() / daily.std() * np.sqrt(365) if daily.std() > 0 else 0.0
    return {
        "trades": len(trades),
        "winrate_%": round(100 * len(wins) / len(trades), 1),
        "profit_factor": round(wins.pnl.sum() / -losses.pnl.sum(), 2) if len(losses) and losses.pnl.sum() < 0 else float("inf"),
        "net_pnl": round(trades.pnl.sum(), 2),
        "return_%": round(100 * (curve.iloc[-1] / start_equity - 1), 2),
        "max_dd_%": round(100 * dd, 2),
        "sharpe_daily": round(sharpe, 2),
        "avg_trade": round(trades.pnl.mean(), 2),
        "exits": trades.reason.value_counts().to_dict(),
    }
