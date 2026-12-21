"""Training: jede Figur probiert im Übungskonto alle Varianten ihrer Strategie durch.

Ablauf pro Figur
  1. Jede Variante aus dem Raster läuft einmal durch die gesamte Historie, mit allen Kosten.
  2. Zu Beginn jedes Quartals kommen die Zeugnisse auf den Tisch: Die bessere Hälfte der Varianten,
     gemessen NUR am Jahr davor, handelt im nächsten Quartal gemeinsam. So eine breite Mischung ist
     verlässlicher als die eine Variante, die zufällig am besten aussah. (Ausprobiert: "nur die besten
     10 %" war in der Probezeit 2022-2025 klar schlechter.)
  3. Was dabei herauskommt, ist die Probezeit. Nur sie zählt beim Chef.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .engine import Result, sharpe, simulate, to_daily
from .panel import Panel, Takt
from .workers import Worker, risk_scaled, variants

TOP_SHARE = 0.5
LOOK_BACK = 365               # Tage, die ins Zeugnis eingehen
MIN_CHOSEN = 5
CHUNK_CELLS = 60_000_000      # so viele Zellen gleichzeitig rechnen, hält den Speicher klein


@dataclass
class Training:
    worker: Worker
    variants: list            # alle ausprobierten Einstellungen
    days: np.ndarray          # Kalendertage
    daily: np.ndarray         # (Varianten, Tage) Übungsrendite jeder Variante
    quarters: list            # [(Quartalsbeginn, gewählte Varianten, Zeugnis aller Varianten), ...]
    hours: np.ndarray         # Entscheidungszeitpunkte als Stundenindex
    W: np.ndarray             # Zielgewichte der gewählten Mischung, vor dem Start 0
    result: Result
    returns: np.ndarray       # (Tage,) Rendite in der Probezeit


def quarter_starts(days: np.ndarray, start: str) -> np.ndarray:
    month = days.astype("datetime64[M]")
    first = days == month.astype("datetime64[D]")
    return days[first & (month.astype(int) % 3 == 0) & (days >= np.datetime64(start))]


def pick(daily: np.ndarray, k: int):
    """Zeugnis aller Varianten aus dem Jahr vor Tag k, und die bessere Hälfte davon."""
    past = daily[:, max(0, k - LOOK_BACK):k]
    active = np.flatnonzero(np.abs(past).sum(0) > 0)
    sr = sharpe(past[:, active[0]:]) if len(active) else np.zeros(len(daily))
    n = min(len(daily), max(MIN_CHOSEN, round(TOP_SHARE * len(daily))))
    return np.argsort(-sr, kind="stable")[:n], sr


def arrays(w: Worker, t: Takt):
    """Rendite, Funding und Kosten, wie sie für diese Figur gelten."""
    if w.market == "pair":                 # long Kasse, short Perp: Kurs hebt sich auf, Funding kommt rein
        return t.spot_ret - t.ret, -t.fund, t.pair_cost
    return t.ret, t.fund, t.cost_market if w.urgent else t.cost


def train(w: Worker, p: Panel) -> Training:
    t = Takt(p, w.step, w.offset)
    todo = variants(w)
    ret, fund, cost = arrays(w, t)
    size = max(1, CHUNK_CELLS // ret.size)
    W, daily = [], []
    for i in range(0, len(todo), size):
        block = np.stack([w.targets(t, **v).astype(np.float32) for v in todo[i:i + size]])
        daily.append(to_daily(simulate(block.astype(float), ret, fund, cost, w.band).net, t.per_day))
        W.append(block)
    W, daily = np.concatenate(W), np.concatenate(daily)
    days = p.hours[::24].astype("datetime64[D]")[:daily.shape[1]]

    mix = np.zeros(ret.shape)
    quarters = []
    starts = quarter_starts(days, w.start)
    for q, start in enumerate(starts):
        k = int(np.searchsorted(days, start))
        chosen, sr = pick(daily, k)
        rows = slice(k * t.per_day, int(np.searchsorted(days, starts[q + 1])) * t.per_day if q + 1 < len(starts) else len(t))
        mix[rows] = W[chosen][:, rows].mean(0)
        quarters.append((start, chosen, sr))
    if w.scaled:                           # Mischungen schwanken weniger als ihre Teile: wieder auf 20 % einstellen
        mix = risk_scaled(mix, t)
    result = simulate(mix, ret, fund, cost, w.band)
    return Training(w, todo, days, daily, quarters, t.t, mix, result, to_daily(result.net, t.per_day))
