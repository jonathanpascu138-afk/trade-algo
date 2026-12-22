"""Die Stunden seit dem letzten Archivtag: Live-Kurse vom Kassamarkt an die Matrix anhängen.

Binance legt die Kurse der Perps erst am nächsten Vormittag ins Archiv, und die Live-Schnittstelle der Perps ist
nicht überall erreichbar. Der offene Datenserver für den Kassamarkt (data-api.binance.vision) liefert dagegen jede
Stunde Kerzen. Beide Märkte laufen fast gleich, deshalb wird der letzte bekannte Perp-Kurs mit der Bewegung am
Kassamarkt fortgeschrieben. Alles hier ist VORLÄUFIG und wird durch die echten Perp-Kurse ersetzt, sobald sie da sind.

  Coin ohne passenden Kassamarkt   Kurs bleibt stehen, bis das Archiv kommt
  Funding                          wie zur selben Stunde am Vortag
  Positionierung                   letzter bekannter Stand
  Neuer Monat                      ab dem Monatsersten gilt die neue Coin-Liste, genau wie im Archiv
  Rest des laufenden Tages         wird aufgefüllt, damit die Rechnung ganze Tage hat, und beim Export abgeschnitten
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import requests

from .data import SPOT_TOP, _session
from .panel import CROWD, DIR, _ffill
from .universe import monthly_universe

API = "https://data-api.binance.vision/api/v3/"
HOUR = 3_600_000
OVERLAP = 7 * 24                 # so viele Stunden vor dem Archivende werden beide Märkte verglichen
SAME = 0.03                      # so weit darf das Verhältnis Perp zu Kasse dort schwanken. Sonst ist es ein anderer Coin oder ein kaputter Markt


def spot_name(perp: str) -> str:
    """1000PEPEUSDT handelt am Kassamarkt als PEPEUSDT."""
    for pre in ("1000000", "1000"):
        if perp.startswith(pre):
            return perp[len(pre):]
    return perp


def _json(path: str, **params):
    for k in range(6):
        try:
            r = _session().get(API + path, params=params, timeout=30)
            if r.status_code == 400:                     # dieses Paar gibt es dort nicht
                return None
            if r.status_code == 200:
                return r.json()
        except requests.RequestException:
            pass
        time.sleep(min(20, 1.5 ** k))
    raise RuntimeError(f"Live-Kurse nicht erreichbar: {path}")


def candles(sym: str, start: int, stop: int) -> np.ndarray | None:
    """Fertige Stundenkerzen: (Stunden, [open, high, low, close, qvol, tbuy]), fehlende Stunden NaN. Zeiten in Stunden seit 1970."""
    out, at = np.full((stop - start, 6), np.nan), start
    while at < stop:
        rows = _json("klines", symbol=sym, interval="1h", startTime=at * HOUR, endTime=stop * HOUR - 1, limit=1000)
        if not rows:
            break
        for x in rows:
            out[int(x[0]) // HOUR - start] = [float(x[i]) for i in (1, 2, 3, 4, 7, 10)]
        at = int(rows[-1][0]) // HOUR + 1
    return out if np.isfinite(out[:, 3]).any() else None


def bridge(perp: np.ndarray, spot: np.ndarray, new: int) -> np.ndarray | None:
    """Perp-Kerzen für die neuen Stunden. perp: (OVERLAP, 6) echte Kerzen, spot: (OVERLAP + new, 6) vom Kassamarkt."""
    old, live = spot[:-new], spot[-new:]
    with np.errstate(invalid="ignore", divide="ignore"):
        gap = np.log(perp[:, 3] / old[:, 3])
    ok = np.isfinite(gap)
    if ok.sum() < 0.9 * len(gap) or not ok[-1] or not np.isfinite(live[-1, 3]) or np.abs(gap[ok] - np.median(gap[ok])).max() > SAME:
        return None
    out = live.copy()
    out[:, 4:] = np.nan_to_num(out[:, 4:])
    last = old[-1, 3]
    for k in range(new):                                 # Stunde ohne Handel: Kurs bleibt stehen
        if np.isfinite(out[k, 3]):
            last = out[k, 3]
        else:
            out[k, :4] = last
    out[:, :4] *= np.exp(gap[-1])
    seen = np.nan_to_num(old[:, 4:])
    size = perp[:, 4].sum() / max(seen[:, 0].sum(), 1.0)
    shift = perp[:, 5].sum() / max(perp[:, 4].sum(), 1.0) - seen[:, 1].sum() / max(seen[:, 0].sum(), 1.0)
    share = np.clip(out[:, 5] / np.maximum(out[:, 4], 1.0) + shift, 0, 1)
    out[:, 4] *= size
    out[:, 5] = out[:, 4] * share
    return out


def append(now: int | None = None, workers: int = 12) -> dict:
    """Matrix in data/office/panel bis zur letzten fertigen Stunde verlängern. now: Stunden seit 1970 (für Tests)."""
    def arr(name):
        return np.load(DIR / f"{name}.npy")
    hours, syms = arr("hours"), (DIR / "syms.txt").read_text(encoding="utf-8").split("\n")
    first = int(hours[0].astype("datetime64[h]").astype(int))
    T = len(hours)
    if now is None:
        now = int(_json("time")["serverTime"]) // HOUR
    new = first + T
    fresh = now - new
    if fresh <= 0:
        return {"hours": 0, "coins": 0, "missing": []}
    total = -(-(T + fresh) // 24) * 24                   # auf ganze Tage aufrunden
    more = total - T
    names = ("open", "high", "low", "close", "qvol", "tbuy")
    a = {f: arr(f) for f in names}
    active = np.flatnonzero(np.isfinite(a["close"][-1]))
    btc = syms.index("BTCUSDT")

    def fetch(j):
        return candles(spot_name(syms[j]), new - OVERLAP, now)
    with ThreadPoolExecutor(workers) as ex:
        got = dict(zip(active.tolist(), ex.map(fetch, active.tolist())))
    tail = {f: np.full((more, len(syms)), np.nan if f in names[:4] else 0.0, dtype=np.float32) for f in names}
    live = []
    for j in active.tolist():
        old = np.stack([a[f][-OVERLAP:, j] for f in names], 1).astype(float)
        rows = None if got[j] is None else bridge(old, got[j], fresh)
        if rows is not None:
            live.append(j)
        block = np.empty((more, 6))
        block[:, :4] = old[-1, 3] if rows is None else rows[-1, 3]
        block[:, 4:] = old[-24:, 4:][np.arange(more) % 24]           # Umsatz wie am Vortag
        if rows is not None:
            block[:fresh] = rows
        for i, f in enumerate(names):
            tail[f][:, j] = block[:, i]
    if btc not in live:
        raise SystemExit("FEHLER: Für Bitcoin gibt es gerade keine Live-Kurse. Die Seite wird nicht erneuert.")
    for f in names:
        np.save(DIR / f"{f}.npy", np.vstack([a[f], tail[f]]))
    fund = arr("fund")
    paid = fund[-24:][np.arange(more) % 24]
    paid[fresh:] = 0
    np.save(DIR / "fund.npy", np.vstack([fund, paid]))
    months = (hours[0] + np.arange(T, total).astype("timedelta64[h]")).astype("datetime64[M]")
    lists = monthly_universe() if (months != hours[-1].astype("datetime64[M]")).any() else {}
    for f, top in (("member", None), ("large", SPOT_TOP)):
        x = arr(f)
        rows = np.repeat(x[-1:], more, 0)
        for m in np.unique(months[months != hours[-1].astype("datetime64[M]")]):
            if str(m) in lists:
                rows[months == m] = np.isin(syms, lists[str(m)][:top])
        np.save(DIR / f"{f}.npy", np.vstack([x, rows]))
        if f == "member":
            now_in = rows[fresh - 1]
    for f in CROWD:
        x = arr(f"crowd_{f}")
        np.save(DIR / f"crowd_{f}.npy", np.vstack([x, np.repeat(_ffill(x[-48:])[-1:], more, 0)]))
    s = arr("spot")                                      # eine Zeile mehr als Stunden: Kurs zu Beginn jeder Stunde
    add = np.repeat(s[-1:], more, 0)
    for j in live:
        if np.isfinite(s[-1, j]):
            close = _ffill(got[j][-fresh:, 3][:, None])[:, 0]
            add[:fresh, j] = np.where(np.isfinite(close), close, s[-1, j])
            add[fresh:, j] = add[fresh - 1, j]
    np.save(DIR / "spot.npy", np.vstack([s, add]))
    np.save(DIR / "hours.npy", hours[0] + np.arange(total).astype("timedelta64[h]"))
    np.save(DIR / "end.npy", np.array([T + fresh, T]))
    traded = [j for j in active.tolist() if now_in[j]]
    return {"hours": fresh, "coins": len([j for j in traded if j in live]), "missing": [syms[j][:-4] for j in traded if j not in live]}
