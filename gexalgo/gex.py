"""Gamma Exposure aus einer Optionskette berechnen.

Konvention (wie bei den gängigen GEX-Anbietern): Dealer sind Calls short
an Kunden verkauft -> Call-Gamma positiv, Put-Gamma negativ gezählt.
GEX pro Strike in $ pro 1 %-Bewegung = gamma * OI * 100 * spot^2 * 0.01.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd

_OCC = re.compile(r"^(?P<root>[A-Z]+)(?P<exp>\d{6})(?P<cp>[CP])(?P<strike>\d{8})$")


def parse_occ(symbol: str):
    m = _OCC.match(symbol)
    if not m:
        return None
    return (m["root"], pd.to_datetime(m["exp"], format="%y%m%d"), m["cp"], int(m["strike"]) / 1000)


@dataclass
class GexLevels:
    spot: float
    call_wall: float
    put_wall: float
    zero_gamma: float
    total_gex: float


def chain_to_frame(options: list[dict], extra: tuple = ()) -> pd.DataFrame:
    rows = []
    for o in options:
        p = parse_occ(o.get("option", ""))
        if not p:
            continue
        root, exp, cp, strike = p
        r = {"root": root, "expiry": exp, "cp": cp, "strike": strike,
             "gamma": float(o.get("gamma") or 0), "oi": float(o.get("open_interest") or 0)}
        for k in extra:
            r[k] = o.get(k)
        rows.append(r)
    return pd.DataFrame(rows)


def gex_profile(chain: pd.DataFrame, spot: float, asof: pd.Timestamp | None = None,
                max_dte: int = 45, strike_range: float = 0.10) -> pd.DataFrame:
    """GEX pro Strike. Filtert Verfall <= max_dte Tage und Strikes +/- strike_range um Spot."""
    df = chain.copy()
    if asof is not None and max_dte is not None:
        dte = (df["expiry"] - asof.normalize().tz_localize(None)).dt.days
        df = df[(dte >= 0) & (dte <= max_dte)]
    df = df[(df["strike"] >= spot * (1 - strike_range)) & (df["strike"] <= spot * (1 + strike_range))]
    sign = df["cp"].map({"C": 1.0, "P": -1.0})
    df = df.assign(gex=sign * df["gamma"] * df["oi"] * 100 * spot ** 2 * 0.01)
    prof = df.pivot_table(index="strike", columns="cp", values="gex", aggfunc="sum", fill_value=0.0)
    for c in ("C", "P"):
        if c not in prof:
            prof[c] = 0.0
    prof["net"] = prof["C"] + prof["P"]
    return prof.sort_index()


def levels_from_profile(prof: pd.DataFrame, spot: float) -> GexLevels:
    above, below = prof[prof.index >= spot], prof[prof.index <= spot]
    ca = (above if len(above) else prof)["C"]
    pb = (below if len(below) else prof)["P"]
    call_wall = float(ca.idxmax()) if (ca > 0).any() else float("nan")
    put_wall = float(pb.idxmin()) if (pb < 0).any() else float("nan")
    # Zero Gamma (vereinfacht): Strike, an dem die kumulierte Netto-GEX das Vorzeichen wechselt
    cum = prof["net"].cumsum()
    flips = cum[(cum.shift() < 0) & (cum >= 0) | (cum.shift() > 0) & (cum <= 0)]
    zero = float(min(flips.index, key=lambda k: abs(k - spot))) if len(flips) else float("nan")
    return GexLevels(spot, call_wall, put_wall, zero, float(prof["net"].sum()))
