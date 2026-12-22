"""Alles zusammen: Figuren trainieren, Budget verteilen, gemeinsam handeln.

Der Ablauf kennt keinen Unterschied zwischen Probezeit und Prüfung: dieselben Regeln laufen einfach
weiter. Das Prüfungsjahr 2026 wird erst geöffnet, wenn der Code eingefroren und eingecheckt ist.
"""
from __future__ import annotations

import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

import numpy as np

from .account import Account, Desk, run_account
from .boss import PAIR_SHARE, allocate, team_leverage
from .panel import Panel, load
from .training import Training, train
from .workers import TEAM, by_key

START = "2022-01-01"          # Beginn der Probezeit
EXAM = "2026-01-01"           # Beginn des Prüfungsjahrs


@dataclass
class Office:
    panel: Panel
    days: np.ndarray
    trainings: dict           # key -> Training
    keys: list
    budget: np.ndarray        # (Tage, Figuren) Anteil am Risiko-Budget
    grades: np.ndarray        # (Monate, Figuren) Noten beim Chef
    leverage: np.ndarray      # (Tage,) Hebel des Teams
    alloc: np.ndarray         # (Tage, Figuren) Budget x Hebel, bei Zita fester Anteil

    def desks(self, first_hour: int, last_hour: int, keys=None) -> list:
        out = []
        for k in keys or self.keys:
            tr = self.trainings[k]
            m = (tr.hours >= first_hour) & (tr.hours < last_hour)
            w = tr.worker
            out.append(Desk(k, tr.hours[m] - first_hour, tr.W[m], w.band, w.market == "pair", w.urgent))
        return out

    def hours(self, start: str, end: str | None = None):
        a = int(np.searchsorted(self.panel.hours, np.datetime64(start)))
        b = (self.panel.end or len(self.panel.hours)) if end is None else int(np.searchsorted(self.panel.hours, np.datetime64(end) + np.timedelta64(1, "D")))
        return a, b

    def team_account(self, start: str, end: str | None = None, **kw) -> Account:
        a, b = self.hours(start, end)
        return run_account(self.desks(a, b), self.panel.rows(a, b), self.alloc[a // 24:-(-b // 24)], **kw)

    def solo_account(self, key: str, start: str, end: str | None = None, **kw) -> Account:
        """Übungskonto einer einzelnen Figur: ihre Strategie allein, ohne Budget und ohne Risikomanagerin."""
        a, b = self.hours(start, end)
        return run_account(self.desks(a, b, [key]), self.panel.rows(a, b), np.ones((-(-(b - a) // 24), 1)),
                           brake=None, coin_cap=None, gross_cap=None, **kw)


def _train(args) -> Training:
    key, until = args
    t0 = time.time()
    tr = train(by_key(key), load(until))
    tr.W = tr.W.astype(np.float32)
    print(f"  {tr.worker.name:8s} {len(tr.variants):3d} Varianten in {time.time() - t0:3.0f} s", flush=True)
    return tr


def run(until: str | None = None, keys=None, processes: int = 4) -> Office:
    keys = keys or [w.key for w in TEAM]
    slow_first = sorted(keys, key=lambda k: -len(by_key(k).grid) * 24 / by_key(k).step)
    with ProcessPoolExecutor(processes) as pool:
        done = dict(zip(slow_first, pool.map(_train, [(k, until) for k in slow_first])))
    return assemble(load(until), {k: done[k] for k in keys})


def assemble(panel: Panel, trainings: dict) -> Office:
    keys = list(trainings)
    days = trainings[keys[0]].days
    F = np.array([trainings[k].daily.mean(0) for k in keys]).T
    R = np.array([trainings[k].returns for k in keys]).T
    first = np.array([int(np.searchsorted(days, np.datetime64(by_key(k).start))) for k in keys])
    pair = np.array([by_key(k).market == "pair" for k in keys])
    budget, grades = np.zeros_like(R), None
    free = np.flatnonzero(~pair)
    budget[:, free], g = allocate(F[:, free], days, first[free])
    grades = np.zeros((len(g), len(keys)))
    grades[:, free] = g
    leverage = team_leverage(R[:, free], budget[:, free])
    alloc = budget * leverage[:, None]
    for i in np.flatnonzero(pair):                     # Zinsgeschäft: eigener Topf, kein Kursrisiko
        on, g = allocate(F[:, [i]], days, first[[i]], cap=1.0)
        grades[:, i] = g[:, 0]
        alloc[:, i] = on[:, 0] * PAIR_SHARE
    return Office(panel, days, trainings, keys, budget, grades, leverage, alloc)
