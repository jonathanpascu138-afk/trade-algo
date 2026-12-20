"""Trend-Pullback-Scalper.

Idee: Im 1m-Chart nur in Richtung des übergeordneten Trends handeln
(Preis über/unter EMA200 und VWAP), Einstieg nach einem kurzen Pullback
(RSI überverkauft/überkauft), sobald das Momentum wieder dreht
(schnelle EMA kreuzt zurück bzw. Kerze schließt in Trendrichtung).
Stop/Ziel ATR-basiert, Chance-Risiko 1 : 1.67, plus Zeit-Stop.

Signal wird auf dem GESCHLOSSENEN Bar berechnet, Einstieg zum Open des
nächsten Bars -> kein Look-Ahead.
"""
import pandas as pd

from .config import StrategyConfig
from .indicators import atr, ema, rsi, session_vwap


def compute_signals(df: pd.DataFrame, c: StrategyConfig) -> pd.DataFrame:
    out = df.copy()
    out["ema_f"] = ema(out["close"], c.ema_fast)
    out["ema_s"] = ema(out["close"], c.ema_slow)
    out["ema_t"] = ema(out["close"], c.ema_trend)
    out["rsi"] = rsi(out["close"], c.rsi_len)
    out["atr"] = atr(out, c.atr_len)
    out["vwap"] = session_vwap(out)
    atr_pct = out["atr"] / out["close"]

    vol_ok = (atr_pct > c.min_atr_pct) & (atr_pct < c.max_atr_pct)
    session_ok = out.index.hour.isin(c.session_hours_utc)

    up = (out["close"] > out["ema_t"]) & (out["close"] > out["vwap"]) & (out["ema_s"] > out["ema_t"])
    dn = (out["close"] < out["ema_t"]) & (out["close"] < out["vwap"]) & (out["ema_s"] < out["ema_t"])

    # Pullback in den letzten 3 Bars, dann Momentum-Dreh auf dem aktuellen Bar
    was_oversold = out["rsi"].rolling(3).min() < c.rsi_long_max
    was_overbought = out["rsi"].rolling(3).max() > c.rsi_short_min
    turn_up = (out["close"] > out["ema_f"]) & (out["close"] > out["open"]) & (out["close"].shift() <= out["ema_f"].shift())
    turn_dn = (out["close"] < out["ema_f"]) & (out["close"] < out["open"]) & (out["close"].shift() >= out["ema_f"].shift())

    warm = pd.Series(range(len(out)), index=out.index) >= c.ema_trend
    base = vol_ok & session_ok & warm
    out["signal"] = 0
    out.loc[base & up & was_oversold & turn_up, "signal"] = 1
    out.loc[base & dn & was_overbought & turn_dn, "signal"] = -1
    return out
