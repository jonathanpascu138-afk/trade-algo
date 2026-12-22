"""Bausteine für die Strategien. Zeile k jeder Matrix = Wissen zum Entscheidungszeitpunkt T_k."""
from __future__ import annotations

from functools import wraps

import numpy as np

from .panel import Takt

TARGET_VOL = 0.20      # jede Figur wird auf 20 % Schwankung pro Jahr eingestellt, damit man sie vergleichen kann
MAX_GROSS = 3.0        # Summe aller Positionen höchstens das 3-Fache des Kontos
BTC = "BTCUSDT"


def once(fn):
    """Ergebnis pro Takt merken. Viele Varianten brauchen dieselben teuren Zwischenwerte."""
    @wraps(fn)
    def wrapper(t, *args):
        key = (fn.__name__, args)
        if key not in t.cache:
            t.cache[key] = fn(t, *args)
        return t.cache[key]
    return wrapper


# ---------- Rechnen auf Matrizen (Zeit x Coins) ----------
def lag(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full_like(x, np.nan, dtype=float)
    if n < len(x):
        out[n:] = x[:-n] if n else x
    return out


def rolling_sum(x: np.ndarray, n: int) -> np.ndarray:
    c = np.vstack([np.zeros((1, x.shape[1])), np.cumsum(np.nan_to_num(x), 0)])
    out = np.full_like(x, np.nan, dtype=float)
    out[n - 1:] = c[n:] - c[:-n]
    return out


def rolling_max(x: np.ndarray, n: int) -> np.ndarray:
    v = np.lib.stride_tricks.sliding_window_view(x, n, axis=0)
    out = np.full_like(x, np.nan, dtype=float)
    out[n - 1:] = v.max(-1)
    return out


def ewm(x: np.ndarray, halflife: float) -> np.ndarray:
    """Gleitender Mittelwert, der Neueres stärker gewichtet. NaN hält den alten Wert."""
    a = 1 - 0.5 ** (1 / halflife)
    out = np.full_like(x, np.nan, dtype=float)
    s = np.full(x.shape[1:], np.nan)
    for k in range(len(x)):
        v = x[k]
        s = np.where(np.isnan(s), v, np.where(np.isnan(v), s, s + a * (v - s)))
        out[k] = s
    return out


def rank(x: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Rang im Vergleich der Coins, von -0.5 (schwächster) bis +0.5 (stärkster). Rest NaN."""
    ok = mask & np.isfinite(x)
    y = np.where(ok, x, np.inf)
    order = np.argsort(np.argsort(y, axis=1, kind="stable"), axis=1, kind="stable").astype(float)
    n = ok.sum(1, keepdims=True)
    return np.where(ok & (n > 1), order / np.maximum(n - 1, 1) - 0.5, np.nan)


# ---------- Eigenschaften der Coins ----------
def btc_col(t: Takt) -> int:
    return t.syms.index(BTC)


def change(t: Takt, days: float, skip: float = 0) -> np.ndarray:
    """Kursänderung über die letzten `days` Tage, optional ohne die letzten `skip` Tage."""
    n, s = round(days * t.per_day), round(skip * t.per_day)
    return lag(t.close, s) / lag(t.close, n + s) - 1


@once
def log_returns(t: Takt) -> np.ndarray:
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.log(t.close / lag(t.close, 1))


@once
def coin_vol(t: Takt, halflife_days: float = 20) -> np.ndarray:
    """Erwartete Tagesschwankung jedes Coins (0.04 = 4 % pro Tag), mindestens 20 Tage Historie."""
    v = np.sqrt(ewm(log_returns(t) ** 2, halflife_days * t.per_day) * t.per_day)
    v[~np.isfinite(lag(t.close, 20 * t.per_day))] = np.nan
    return np.maximum(v, 0.005)


@once
def beta_to_btc(t: Takt, halflife_days: float = 30) -> np.ndarray:
    """Wie stark bewegt sich ein Coin, wenn Bitcoin sich um 1 % bewegt? Vorsichtig zur 1 gezogen."""
    r = np.nan_to_num(log_returns(t))
    b = r[:, [btc_col(t)]]
    cov = ewm(r * b, halflife_days * t.per_day)
    var = ewm(b * b, halflife_days * t.per_day)
    beta = np.nan_to_num(cov / np.maximum(var, 1e-10), nan=1.0)
    return np.clip(0.3 + 0.7 * beta, 0.2, 2.5)


# ---------- vom Signal zur Position ----------
def hedge(W: np.ndarray, t: Takt) -> np.ndarray:
    """Mit Bitcoin gegensteuern, bis die Richtung des Gesamtmarkts keine Rolle mehr spielt."""
    j = btc_col(t)
    beta = beta_to_btc(t).copy()
    beta[:, j] = 1.0
    W = W.copy()
    W[:, j] -= (W * beta).sum(1)
    return W


def long_short(score: np.ndarray, t: Takt, share: float, hedged: bool = True) -> np.ndarray:
    """Oberste `share` der Rangliste kaufen, unterste leerverkaufen, jeder Coin mit gleichem Risiko.
    Danach mit Bitcoin abgesichert. Es zählt nur der Unterschied zwischen den Coins."""
    v = coin_vol(t)
    r = rank(score, t.tradable & np.isfinite(v))
    side = np.where(r >= 0.5 - share, 1.0, 0.0) - np.where(r <= -0.5 + share, 1.0, 0.0)
    raw = np.nan_to_num(side / v)
    gross = np.abs(raw).sum(1, keepdims=True)
    enough = np.isfinite(r).sum(1, keepdims=True) >= 8
    W = np.where(enough & (gross > 0), raw / np.maximum(gross, 1e-12), 0.0)
    return hedge(W, t) if hedged else W


def per_coin(state: np.ndarray, t: Takt, vol: np.ndarray | None = None) -> np.ndarray:
    """Jeder Coin für sich: Signal geteilt durch Schwankung, gleichmäßig aufs Universum verteilt."""
    v = coin_vol(t) if vol is None else vol
    n = np.maximum(t.tradable.sum(1, keepdims=True), 1)
    return np.nan_to_num(np.where(t.tradable, state / v, 0.0) / n)


def smooth(W: np.ndarray, days: float, t: Takt) -> np.ndarray:
    """Positionen über mehrere Tage auf- und abbauen, das spart Gebühren."""
    steps = days * t.per_day
    if steps <= 1:
        return W
    a = 2 / (steps + 1)
    out = np.empty_like(W)
    s = np.zeros(W.shape[1])
    for k in range(len(W)):
        s = s + a * (W[k] - s)
        out[k] = s
    return out


def channel_state(price: np.ndarray, n: int, long_only: bool) -> np.ndarray:
    """Kanal-Trend: Einstieg an einem neuen Hoch (Tief) der letzten n Schritte, Ausstieg an der
    Kanalmitte, die als Stopp nur nachgezogen, nie gelockert wird. +1 long, -1 short, 0 draußen."""
    hi = rolling_max(np.nan_to_num(price, nan=-np.inf), n)
    lo = -rolling_max(np.nan_to_num(-price, nan=-np.inf), n)
    with np.errstate(invalid="ignore"):
        mid = (hi + lo) / 2
    K, N = price.shape
    out, stop, cur = np.zeros((K, N)), np.full(N, np.nan), np.zeros(N)
    for k in range(n, K):
        c = price[k]
        ok = np.isfinite(mid[k]) & np.isfinite(c) & np.isfinite(price[k - n])
        up, dn = ok & (c >= hi[k]), ok & (c <= lo[k])
        stop = np.where(cur > 0, np.maximum(stop, mid[k]), np.where(cur < 0, np.minimum(stop, mid[k]), mid[k]))
        leave = ((cur > 0) & (c <= stop)) | ((cur < 0) & (c >= stop)) | ~ok
        cur = np.where(leave, 0.0, cur)
        cur = np.where(up, 1.0, np.where(dn, 0.0 if long_only else -1.0, cur))
        stop = np.where((cur != 0) & (up | dn), mid[k], stop)
        out[k] = cur
    return out


def risk_scaled(W: np.ndarray, t: Takt, target: float = TARGET_VOL, halflife_days: float = 30) -> np.ndarray:
    """Positionen so skalieren, dass die Strategie etwa `target` pro Jahr schwankt.
    Gemessen wird nur an Renditen, die zum Zeitpunkt der Entscheidung schon feststehen."""
    W = np.where(t.tradable, W, 0.0)
    r = (W * (t.ret - t.fund)).sum(1)
    a = 1 - 0.5 ** (1 / (halflife_days * t.per_day))
    warm = 20 * t.per_day
    scale = np.zeros(len(W))
    var, n, year = 0.0, 0, 365 * t.per_day
    gross = np.abs(W).sum(1)
    for k in range(len(W)):
        if n >= warm:
            scale[k] = target / max(np.sqrt(var * year), 0.02)
        active = gross[k] > 0
        if active or n:                               # r[k] steht erst NACH der Entscheidung k fest
            n += 1
            w = max(a, 1 / n)
            var += w * (r[k] ** 2 - var)
    with np.errstate(invalid="ignore", divide="ignore"):
        cap = np.where(gross > 0, MAX_GROSS / gross, 0.0)
    return W * np.minimum(scale, cap)[:, None]
