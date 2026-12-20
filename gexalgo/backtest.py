"""Bar-für-Bar-Backtest der GEX-Wall-Strategie auf 1-Minuten-Kerzen.

Regeln (konservativ, kein Look-Ahead):
- Pro Tag gelten die Walls des letzten Snapshots VOR 09:30 ET.
- Short-Limit = Call Wall - entry_offset, Stop = Call Wall + stop_beyond.
  Long-Limit = Put Wall + entry_offset, Stop = Put Wall - stop_beyond.
- Ein Limit gilt nur, wenn der Kurs vorher auf der richtigen Seite lag
  (Schluss der Vorkerze unter dem Short-Limit bzw. über dem Long-Limit).
- Fill erst, wenn der Kurs das Limit um fill_through_ticks durchhandelt.
- In der Fill-Kerze zählt nur der Stop, nicht das Ziel. Treffen Stop und Ziel
  in derselben Kerze, gewinnt der Stop.
- Max. eine Position gleichzeitig, flat um flatten_at, Tagesverlust-Limit.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
import math

import pandas as pd

from .config import Instrument, PropConfig, StrategyConfig


@dataclass
class Trade:
    date: object
    side: str
    wall: float
    entry_ts: object
    entry: float
    stop: float
    target: float
    contracts: int
    exit_ts: object = None
    exit: float = float("nan")
    reason: str = ""
    pnl_points: float = 0.0
    pnl_usd: float = 0.0
    r: float = 0.0


def _contracts(risk_pts: float, inst: Instrument, prop: PropConfig) -> int:
    if prop.risk_per_trade_usd <= 0:
        return prop.contracts
    n = math.floor(prop.risk_per_trade_usd / (risk_pts * inst.point_value))
    return max(0, min(n, prop.max_contracts))


def _orders_for_day(row, s: StrategyConfig) -> list[dict]:
    orders = []
    if s.trade_call_wall:
        w = row["nq_call_wall"]
        e, st = w - s.entry_offset, w + s.stop_beyond
        tg = e - (s.rr * (st - e) if s.rr > 0 else s.target_points)
        orders.append(dict(side="short", wall=w, entry=e, stop=st, target=tg, live=True))
    if s.trade_put_wall:
        w = row["nq_put_wall"]
        e, st = w + s.entry_offset, w - s.stop_beyond
        tg = e + (s.rr * (e - st) if s.rr > 0 else s.target_points)
        orders.append(dict(side="long", wall=w, entry=e, stop=st, target=tg, live=True))
    return orders


def _close(t: Trade, ts, price: float, reason: str, inst: Instrument) -> Trade:
    t.exit_ts, t.exit, t.reason = ts, price, reason
    d = 1 if t.side == "long" else -1
    t.pnl_points = d * (price - t.entry)
    t.pnl_usd = t.pnl_points * inst.point_value * t.contracts - inst.commission_rt * t.contracts
    t.r = t.pnl_points / abs(t.entry - t.stop)
    return t


def run(bars: pd.DataFrame, levels: pd.DataFrame, s: StrategyConfig = StrategyConfig(),
        inst: Instrument = Instrument(), prop: PropConfig = PropConfig()) -> list[Trade]:
    """levels muss nq_call_wall / nq_put_wall enthalten (siehe data.attach_basis)."""
    trades: list[Trade] = []
    tick = inst.tick_size
    thru, slip = s.fill_through_ticks * tick, s.stop_slippage_ticks * tick
    t0, t1, tflat = (pd.Timestamp(x).time() for x in (s.entry_start, s.entry_end, s.flatten_at))

    for day, dbars in bars.groupby(bars.index.date):
        open_ts = pd.Timestamp(day).tz_localize(bars.index.tz) + pd.Timedelta(hours=9, minutes=30)
        prior = levels[levels.index < open_ts]
        if prior.empty or (open_ts - prior.index[-1]) > pd.Timedelta(days=4):
            continue
        orders = _orders_for_day(prior.iloc[-1], s)
        rth = dbars[(dbars.index.time >= pd.Timestamp("09:30").time()) & (dbars.index.time <= tflat)]
        if rth.empty:
            continue
        pos: Trade | None = None
        day_pnl, n_trades = 0.0, 0
        prev_close = rth["close"].iloc[0]

        for ts, b in rth.iterrows():
            tm = ts.time()
            # --- offene Position managen ---
            if pos is not None:
                if pos.side == "long":
                    if b.low <= pos.stop:
                        pos = _close(pos, ts, min(pos.stop, b.open) - slip, "stop", inst)
                    elif b.high >= pos.target:
                        pos = _close(pos, ts, max(pos.target, b.open), "target", inst)
                else:
                    if b.high >= pos.stop:
                        pos = _close(pos, ts, max(pos.stop, b.open) + slip, "stop", inst)
                    elif b.low <= pos.target:
                        pos = _close(pos, ts, min(pos.target, b.open), "target", inst)
                if pos is not None and pos.exit_ts is None and tm >= tflat:
                    pos = _close(pos, ts, b.close, "flatten", inst)
                if pos is not None and pos.exit_ts is not None:
                    trades.append(pos)
                    day_pnl += pos.pnl_usd
                    if pos.reason == "stop" and s.one_try_per_wall:
                        for o in orders:
                            if o["side"] == pos.side:
                                o["live"] = False
                    pos = None
                prev_close = b.close
                continue

            # --- neue Einstiege ---
            can = (t0 <= tm < t1 and n_trades < s.max_trades_per_day and day_pnl > -prop.daily_loss_limit)
            if can:
                for o in orders:
                    if not o["live"]:
                        continue
                    if o["side"] == "short" and prev_close < o["entry"] and b.high >= o["entry"] + thru:
                        fill = max(o["entry"], b.open)
                    elif o["side"] == "long" and prev_close > o["entry"] and b.low <= o["entry"] - thru:
                        fill = min(o["entry"], b.open)
                    else:
                        continue
                    # Stop/Ziel bleiben an der Wall verankert, auch bei Gap-Fill
                    if (o["side"] == "short" and fill >= o["stop"]) or (o["side"] == "long" and fill <= o["stop"]):
                        continue
                    n = _contracts(abs(o["entry"] - o["stop"]), inst, prop)
                    if n == 0:
                        continue
                    pos = Trade(day, o["side"], o["wall"], ts, fill, o["stop"], o["target"], n)
                    n_trades += 1
                    # Stop schon in der Fill-Kerze getroffen? (konservativ)
                    hit = b.high >= pos.stop if pos.side == "short" else b.low <= pos.stop
                    if hit:
                        pos = _close(pos, ts, pos.stop + (slip if pos.side == "short" else -slip), "stop", inst)
                        trades.append(pos)
                        day_pnl += pos.pnl_usd
                        if s.one_try_per_wall:
                            o["live"] = False
                        pos = None
                    break
            prev_close = b.close

        if pos is not None:  # Daten enden vor flatten_at
            last_ts, last = rth.index[-1], rth.iloc[-1]
            trades.append(_close(pos, last_ts, last.close, "flatten", inst))
    return trades


def trades_frame(trades: list[Trade]) -> pd.DataFrame:
    return pd.DataFrame([asdict(t) for t in trades])


def prop_sim(trades: pd.DataFrame, prop: PropConfig) -> dict:
    """Spielt die Trades gegen die Prop-Regeln: Trailing-Drawdown (End-of-Day) und Profit-Ziel."""
    bal, peak_eod = prop.start_balance, prop.start_balance
    out = {"blown_on": None, "target_hit_on": None}
    if trades.empty:
        return out
    for day, g in trades.groupby("date"):
        for pnl in g["pnl_usd"]:
            bal += pnl
            if bal <= peak_eod - prop.max_loss_trailing and out["blown_on"] is None:
                out["blown_on"] = day
        if out["target_hit_on"] is None and out["blown_on"] is None and bal - prop.start_balance >= prop.profit_target:
            out["target_hit_on"] = day
        # Topstep-Logik: Trailing stoppt, sobald es den Startsaldo erreicht
        peak_eod = min(max(peak_eod, bal), prop.start_balance + prop.max_loss_trailing)
    return out


def stats(trades: pd.DataFrame, prop: PropConfig) -> dict:
    if trades.empty:
        return {"trades": 0}
    pnl = trades["pnl_usd"]
    wins, losses = pnl[pnl > 0], pnl[pnl <= 0]
    equity = prop.start_balance + pnl.cumsum()
    dd = (equity.cummax() - equity).max()
    daily = trades.groupby("date")["pnl_usd"].sum()
    res = {
        "trades": len(trades),
        "days_traded": len(daily),
        "winrate_%": round(100 * len(wins) / len(trades), 1),
        "profit_factor": round(wins.sum() / -losses.sum(), 2) if losses.sum() < 0 else float("inf"),
        "net_usd": round(pnl.sum(), 2),
        "avg_trade_usd": round(pnl.mean(), 2),
        "avg_r": round(trades["r"].mean(), 3),
        "max_dd_usd": round(dd, 2),
        "worst_day_usd": round(daily.min(), 2),
        "best_day_usd": round(daily.max(), 2),
        "long_net": round(trades.loc[trades.side == "long", "pnl_usd"].sum(), 2),
        "short_net": round(trades.loc[trades.side == "short", "pnl_usd"].sum(), 2),
        "exits": trades["reason"].value_counts().to_dict(),
    }
    res.update(prop_sim(trades, prop))
    return res
