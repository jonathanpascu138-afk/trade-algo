"""Der Chef verteilt am Monatsersten das Risiko-Budget und legt fest, wie groß das Team handelt.

Seine Regeln sind absichtlich schlicht. Ausprobiert in der Probezeit 2022-2025: Je mehr er den
Gewinnern der letzten Monate hinterherlief, desto schlechter wurde das Team.
  1. Bestanden?  Eine Idee zählt nur, wenn der Durchschnitt ALLER ihrer Varianten bisher nach Kosten
                 Geld verdient hat. Der Durchschnitt lügt nicht, die schönste Variante schon.
  2. Gerecht:    Wer bestanden hat, bekommt gleich viel Risiko.
  3. Vielfalt:   Wer dasselbe macht wie ein Kollege, teilt sich das Budget mit ihm.
  Alle anderen sitzen auf der Ersatzbank und üben weiter, bis ihr Durchschnitt wieder positiv ist.
"""
from __future__ import annotations

import numpy as np

from .engine import sharpe

CAP = 0.30                 # höchstens 30 % des Risikos für eine Figur
PASS = 0.0                 # Mindestnote (Sharpe), um mitspielen zu dürfen
CORR_DAYS, CORR_SHRINK = 365, 0.5
DELAY = 1                  # der Vortag zählt noch nicht: Bei Figuren, die abends entscheiden, läuft er noch
TARGET = 0.20              # angepeilte Schwankung des Teamkontos pro Jahr. In der Probezeit 2022-2025 brachte
                           # mehr als 20 % nichts mehr ein, weil Ruths Bremse dann ständig greift
PAIR_SHARE = 0.50          # Zinsgeschäft ohne Kursrisiko: höchstens die Hälfte des Kontos


def grade(f: np.ndarray) -> float:
    """Note einer Idee: Sharpe des Durchschnitts aller Varianten seit ihrem ersten Handelstag."""
    active = np.flatnonzero(f)
    return sharpe(f[active[0]:]) if len(active) else 0.0


def month_starts(days: np.ndarray) -> np.ndarray:
    m = days.astype("datetime64[M]")
    return np.flatnonzero(np.r_[True, m[1:] != m[:-1]])


def allocate(F: np.ndarray, days: np.ndarray, first: np.ndarray, cap: float = CAP):
    """F (Tage x Figuren): täglicher Durchschnitt aller Varianten. first: erster Probetag jeder Figur.
    Ergebnis: Anteile am Risiko-Budget (Tage x Figuren) und die Noten (Monate x Figuren)."""
    D, I = F.shape
    out, begin = np.zeros((D, I)), month_starts(days)
    grades = np.zeros((len(begin), I))
    for j, k in enumerate(begin):
        known = max(k - DELAY, 0)
        grades[j] = [grade(F[:known, i]) for i in range(I)]
        a = np.flatnonzero((grades[j] > PASS) & (first <= k))
        if not len(a):
            continue
        past = F[max(0, known - CORR_DAYS):known][:, a]
        sd = past.std(0)
        z = (past - past.mean(0)) / np.where(sd > 0, sd, 1)
        C = CORR_SHRINK * np.eye(len(a)) + (1 - CORR_SHRINK) * (z.T @ z / len(past))
        x = np.maximum(np.linalg.solve(C + np.diag((sd == 0) * (1 - CORR_SHRINK)), np.ones(len(a))), 0)
        x /= x.sum()
        for _ in range(len(a)):                                # Deckel; der Überschuss geht an die anderen
            free = x < cap
            if (x <= cap + 1e-12).all() or not free.any():
                break
            x = np.minimum(x, cap)
            x[free] *= (1 - cap * (~free).sum()) / x[free].sum()
        out[k:begin[j + 1] if j + 1 < len(begin) else D, a] = np.minimum(x, cap)
    return out, grades


def team_leverage(R: np.ndarray, A: np.ndarray, target: float = TARGET, halflife: float = 40, most: float = 3.0) -> np.ndarray:
    """Wie groß darf das Team insgesamt handeln, damit das Konto etwa `target` pro Jahr schwankt?
    Zeile k nutzt nur abgeschlossene Tage, und nur solche, an denen überhaupt jemand Budget hatte."""
    r, on = (R * A).sum(1), A.sum(1) > 0
    a = 1 - 0.5 ** (1 / halflife)
    out, var = np.zeros(len(r)), 0.08 ** 2 / 365               # Startannahme: 8 % Schwankung ohne Hebel
    for k in range(len(r)):
        j = k - 1 - DELAY
        if j >= 0 and on[j]:
            var += a * (r[j] ** 2 - var)
        out[k] = min(most, target / max(np.sqrt(var * 365), 0.01))
    return out
