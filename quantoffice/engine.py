"""Rechenmaschine: Zielgewichte rein, ehrliche Rendite raus.

Zeitbezug (hier darf nichts verrutschen)
  W[k]     Zielgewicht, entschieden mit Wissen BIS zum Zeitpunkt T_k, gehandelt zum Kurs bei T_k
  ret[k]   Kursrendite von T_k bis T_{k+1}
  fund[k]  Funding, das eine Long-Position der Größe 1 zwischen T_k und T_{k+1} zahlt
  cost[k]  Gebühr + Slippage pro gehandeltem Dollar bei T_k
Gewichte sind Anteile am Konto (1.0 = 100 % long, -0.5 = 50 % short).
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import NormalDist

import numpy as np

DAYS_PER_YEAR = 365
_N = NormalDist()


@dataclass
class Result:
    net: np.ndarray        # Rendite pro Schritt nach allen Kosten
    cost: np.ndarray       # bezahlte Gebühren + Slippage
    funding: np.ndarray    # erhaltenes (+) oder gezahltes (-) Funding
    turnover: np.ndarray   # gehandeltes Volumen als Vielfaches des Kontos
    held: np.ndarray       # tatsächlich gehaltene Gewichte nach dem Handel


def simulate(W, ret, fund, cost, band: float = 0.0) -> Result:
    """W hat die Form (Schritte, Coins) oder (Varianten, Schritte, Coins).

    band: Umschichtungen, die weniger als diesen Anteil der Position ausmachen, werden
    ausgelassen (spart Gebühren). Ein- und Ausstiege und Richtungswechsel laufen immer.
    """
    single = W.ndim == 2
    W = W[None] if single else W
    P, K, N = W.shape
    net, paid, funding, turnover = (np.zeros((P, K)) for _ in range(4))
    held = np.zeros_like(W)
    cur = np.zeros((P, N))
    alive = np.ones(P, dtype=bool)

    for k in range(K):
        tgt = np.where(alive[:, None], W[:, k], 0.0)
        if band > 0:
            small = np.abs(tgt - cur) <= band * np.maximum(np.abs(tgt), np.abs(cur))
            new = np.where(small & (tgt * cur > 0), cur, tgt)
        else:
            new = tgt
        trade = np.abs(new - cur)
        turnover[:, k] = trade.sum(1)
        paid[:, k] = trade @ cost[k]
        funding[:, k] = -(new @ fund[k])
        n = new @ ret[k] + funding[:, k] - paid[:, k]
        bust = alive & (n <= -1)
        n[bust] = -1.0
        n[~alive] = 0.0
        alive &= ~bust
        net[:, k] = n
        held[:, k] = new
        cur = np.where(alive[:, None], new * (1 + ret[k]) / np.maximum(1 + n, 1e-9)[:, None], 0.0)

    r = Result(net, paid, funding, turnover, held)
    if single:
        r = Result(*(getattr(r, f)[0] for f in ("net", "cost", "funding", "turnover", "held")))
    return r


def to_daily(net: np.ndarray, per_day: int) -> np.ndarray:
    """Renditen eines feineren Takts zu Tagesrenditen verketten (letzte Achse = Zeit)."""
    if per_day == 1:
        return net
    k = net.shape[-1] // per_day * per_day
    return np.prod(1 + net[..., :k].reshape(*net.shape[:-1], -1, per_day), axis=-1) - 1


def sharpe(daily: np.ndarray, axis: int = -1):
    """Rendite pro Risiko, auf ein Jahr gerechnet. 0 = nichts, 1 = gut, 2 = sehr gut."""
    sd = daily.std(axis=axis)
    out = np.divide(daily.mean(axis=axis), sd, out=np.zeros_like(sd), where=sd > 1e-12) * np.sqrt(DAYS_PER_YEAR)
    return float(out) if np.ndim(out) == 0 else out


def drawdown(daily: np.ndarray) -> np.ndarray:
    """Abstand zum bisherigen Höchststand, 0 bis -1."""
    eq = np.cumprod(1 + daily)
    return eq / np.maximum.accumulate(np.maximum(eq, 1.0)) - 1


def stats(daily: np.ndarray) -> dict:
    n = len(daily)
    if n == 0:
        return {"days": 0}
    total = float(np.prod(1 + daily) - 1)
    sr = sharpe(daily)
    return {
        "days": n,
        "total": total,
        "cagr": float((1 + total) ** (DAYS_PER_YEAR / n) - 1) if total > -1 else -1.0,
        "vol": float(daily.std() * np.sqrt(DAYS_PER_YEAR)),
        "sharpe": sr,
        "max_dd": float(drawdown(daily).min()),
        "t": float(sr * np.sqrt(n / DAYS_PER_YEAR)),
        "best_day": float(daily.max()),
        "worst_day": float(daily.min()),
        "pos_days": float((daily > 0).mean()),
    }


def deflated_sharpe(daily: np.ndarray, trial_sharpes) -> float:
    """Wahrscheinlichkeit, dass das Ergebnis Können ist und nicht das Glück des Ausprobierens.

    Deflated Sharpe Ratio nach Bailey & López de Prado (2014): Wer viele Varianten testet, findet
    immer eine, die gut aussieht. Verglichen wird deshalb mit dem besten Ergebnis, das bei so
    vielen Versuchen schon durch Zufall zu erwarten wäre. trial_sharpes sind Jahreswerte.
    """
    x = np.asarray(daily, dtype=float)
    sd = x.std()
    if len(x) < 3 or sd < 1e-12:
        return 0.0
    sr = x.mean() / sd
    z = (x - x.mean()) / sd
    skew, kurt = (z ** 3).mean(), (z ** 4).mean()
    trials = np.asarray(trial_sharpes, dtype=float) / np.sqrt(DAYS_PER_YEAR)
    n, g = len(trials), 0.5772156649
    luck = 0.0
    if n > 1:
        luck = trials.std() * ((1 - g) * _N.inv_cdf(1 - 1 / n) + g * _N.inv_cdf(1 - 1 / (n * np.e)))
    denom = np.sqrt(max(1e-12, 1 - skew * sr + (kurt - 1) / 4 * sr ** 2))
    return float(_N.cdf((sr - luck) * np.sqrt(len(x) - 1) / denom))
