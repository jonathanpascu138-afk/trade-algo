"""Künstliche NQ-Kerzen + GEX-Level, nur um den Ablauf zu testen.
Die Ergebnisse darauf sagen NICHTS über die echte Strategie."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .data import TZ


def make(days: int = 60, start: float = 21_000.0, seed: int = 1, revert: float = 0.0):
    """revert > 0 lässt den Kurs an den Walls abprallen (zum Testen der Logik)."""
    rng = np.random.default_rng(seed)
    bars, levels, px = [], [], start
    for d in pd.bdate_range("2026-01-05", periods=days):
        call = round((px * 1.006) / 50) * 50
        put = round((px * 0.994) / 50) * 50
        levels.append({"ts": pd.Timestamp(d, tz=TZ) - pd.Timedelta(hours=7, minutes=30),  # Vortag 16:30
                       "call_wall": call, "put_wall": put, "basis": 0.0})
        for ts in pd.date_range(pd.Timestamp(d, tz=TZ) + pd.Timedelta(hours=9, minutes=30), periods=390, freq="1min"):
            step = rng.normal(0, 6.0)
            if revert:
                if px > call - 10:
                    step -= revert
                elif px < put + 10:
                    step += revert
            o, c = px, px + step
            h, l = max(o, c) + abs(rng.normal(0, 2)), min(o, c) - abs(rng.normal(0, 2))
            bars.append((ts, o, h, l, c))
            px = c
    b = pd.DataFrame(bars, columns=["ts", "open", "high", "low", "close"]).set_index("ts")
    return b, pd.DataFrame(levels).set_index("ts")
