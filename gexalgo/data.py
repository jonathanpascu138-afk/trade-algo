"""NQ-Kerzen und GEX-Level aus CSV laden."""
from __future__ import annotations

import pandas as pd

TZ = "America/New_York"


def _norm_cols(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [str(c).strip().lower() for c in df.columns]
    return df


def load_bars(path: str, tz: str = TZ) -> pd.DataFrame:
    """1-Minuten-Kerzen. Akzeptiert Spalten wie time/datetime/timestamp oder date+time,
    dazu open/high/low/close (Groß-/Kleinschreibung egal). Zeitzone ohne Angabe = tz."""
    df = _norm_cols(pd.read_csv(path))
    if "date" in df and "time" in df:
        ts = pd.to_datetime(df["date"].astype(str) + " " + df["time"].astype(str))
    else:
        col = next(c for c in ("datetime", "timestamp", "time", "date", "ts") if c in df)
        ts = pd.to_datetime(df[col], utc=False)
    ts = pd.DatetimeIndex(ts)
    ts = ts.tz_localize(tz) if ts.tz is None else ts.tz_convert(TZ)
    out = df[["open", "high", "low", "close"]].astype(float)
    out.index = ts.tz_convert(TZ)
    return out.sort_index()[~out.index.duplicated()]


def load_levels(path: str, tz: str = TZ) -> pd.DataFrame:
    """GEX-Level. Pflicht: ts (oder date), call_wall, put_wall.
    Optional: spot (NDX-Kurs beim Snapshot) oder basis (NQ minus NDX)."""
    df = _norm_cols(pd.read_csv(path))
    col = "ts" if "ts" in df else "date"
    ts = pd.DatetimeIndex(pd.to_datetime(df[col]))
    if ts.tz is None:
        ts = ts.tz_localize(tz)
    df.index = ts.tz_convert(TZ)
    return df.drop(columns=[col]).sort_index()


def attach_basis(levels: pd.DataFrame, bars: pd.DataFrame, levels_in: str = "ndx",
                 max_gap: str = "24h") -> pd.DataFrame:
    """Rechnet die Walls in NQ-Preise um: NQ-Wall = NDX-Wall + Basis.
    Basis = NQ-Schlusskurs der letzten Kerze vor dem Snapshot (spätestens 16:00) minus NDX-Spot."""
    lv = levels.copy()
    if levels_in == "nq":
        lv["basis"] = 0.0
    elif "basis" not in lv:
        if "spot" not in lv:
            raise ValueError("Level-CSV braucht 'spot' oder 'basis' (oder --levels-in nq)")
        # Der NDX-Spot eines Abend-Snapshots ist der Schluss um 16:00 -> NQ-Kerze vor 16:00 nehmen
        close16 = lv.index.normalize() + pd.Timedelta(hours=16)
        lookup = lv.index.where(lv.index < close16, close16 - pd.Timedelta(seconds=1))
        nq = pd.merge_asof(pd.DataFrame({"t": lookup}), pd.DataFrame({"t": bars.index, "nq": bars["close"].values}),
                           on="t", direction="backward", tolerance=pd.Timedelta(max_gap))["nq"].values
        lv["basis"] = pd.Series(nq - lv["spot"].values, index=lv.index).ffill()
    lv["nq_call_wall"] = lv["call_wall"] + lv["basis"]
    lv["nq_put_wall"] = lv["put_wall"] + lv["basis"]
    return lv.dropna(subset=["nq_call_wall", "nq_put_wall"])
