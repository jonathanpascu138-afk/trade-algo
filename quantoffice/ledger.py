"""Das Kassenbuch: aus dem Teamkonto werden einzelne Orders und Trades.

Rechnet jede Stunde jeder Figur Coin für Coin nach. Die Summe aller Trades plus der kleinen Reste muss
genau den Gewinn aus account.py ergeben, tests/test_office_ledger.py prüft das.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .account import Account
from .panel import SPOT_COST, Panel, Takt


@dataclass
class Book:
    """Eine Figur, alles in Dollar, Form (Stunden, Coins)."""
    value: np.ndarray      # gehaltene Position in dieser Stunde, + = Kauf, - = Leerverkauf
    order: np.ndarray      # Order zu Beginn der Stunde
    earned: np.ndarray     # Kursgewinn und Funding dieser Stunde
    fund: np.ndarray       # davon Funding
    paid: np.ndarray       # Gebühren und Slippage


@dataclass
class Trade:
    coin: int
    side: int
    start: int             # erste Stunde
    end: int               # Stunde des Ausstiegs, oder Zahl der Stunden, wenn noch offen
    open: bool
    pnl: float
    cost: float
    funding: float
    size: float            # größte Position
    steps: list = field(default_factory=list)     # [(Stunde, Position danach, Gewinn bis dahin, Order), ...]


def _orders(B: np.ndarray, growth: np.ndarray, net: np.ndarray):
    """Was wurde gehandelt? Position jetzt minus das, was die Kursbewegung aus der alten gemacht hat."""
    prev = np.zeros_like(B)
    prev[1:] = B[:-1] * (1 + growth[:-1]) / (1 + net[:-1, None])
    diff = B - prev
    diff[np.abs(diff) <= 1e-4 * np.maximum(np.abs(B), np.abs(prev)) + 1e-10] = 0.0      # Rundung, keine Order
    return diff


def books(desks: list, p: Panel, acc: Account, capital: float):
    """Kassenbuch jeder Figur. Ergebnis: Coin-Nummern und eine Liste von Book in Reihenfolge der desks."""
    t = Takt(p, 1, 0)
    coins = np.flatnonzero(np.abs(acc.books).max((0, 1)) > 0)
    ret, fund, unit, unit_now = (x[:, coins] for x in (t.ret, t.fund, t.cost, t.cost_market))
    spot = t.spot_ret[:, coins] if p.spot is not None else np.zeros_like(ret)
    dollars = np.concatenate([[1.0], acc.equity[:-1]])[:, None] * capital
    legs = []
    total, net_order = np.zeros(ret.shape), np.zeros(ret.shape)
    for i, d in enumerate(desks):
        B = acc.books[:, i][:, coins].astype(float)
        diff = _orders(B, spot if d.pair else ret, acc.net)
        perp, perp_diff = B, diff
        if d.pair:                                     # B ist die Kassaseite, der Perp läuft als Spiegelbild mit
            perp, perp_diff, cur = np.zeros_like(B), np.zeros_like(B), np.zeros(B.shape[1])
            for h in range(len(B)):
                perp[h] = np.where(diff[h] != 0, -B[h], cur)
                perp_diff[h] = np.where(diff[h] != 0, perp[h] - cur, 0.0)
                cur = perp[h] * (1 + ret[h]) / (1 + acc.net[h])
        total += np.abs(perp_diff)
        net_order += perp_diff
        legs.append((B, diff, perp, perp_diff))
    share = np.divide(np.abs(net_order), total, out=np.zeros_like(total), where=total > 1e-15)    # Emil verrechnet
    out = []
    for d, (B, diff, perp, perp_diff) in zip(desks, legs):
        paid = np.abs(perp_diff) * (unit_now if d.urgent else unit) * share + (np.abs(diff) * SPOT_COST if d.pair else 0.0)
        f = -perp * fund
        earned = perp * ret + f + (B * spot if d.pair else 0.0)
        out.append(Book(B * dollars, diff * dollars, earned * dollars, f * dollars, paid * dollars))
    return coins, out


def trades(b: Book, enter: float, leave: float):
    """Vom Einstieg bis zum Ausstieg: Ein Trade beginnt, wenn die Position `enter` Dollar erreicht, und endet,
    wenn sie unter `leave` fällt oder die Richtung wechselt. Ergebnis: Trades und der Gewinn der kleinen Reste."""
    T, M = b.value.shape
    state, cur = np.zeros((T, M), dtype=np.int8), np.zeros(M, dtype=np.int8)
    for h in range(T):
        side, size = np.sign(b.value[h]).astype(np.int8), np.abs(b.value[h])
        cur = np.where((cur != 0) & (side == cur) & (size >= leave), cur, np.where(size >= enter, side, 0)).astype(np.int8)
        state[h] = cur
    out = []
    for m in np.flatnonzero(np.abs(state).any(0)):
        s = state[:, m]
        edge = np.flatnonzero(np.diff(np.concatenate([[0], s, [0]]).astype(int)))
        for a, z in zip(edge[:-1], edge[1:]):
            if s[a] == 0:
                continue
            exit_cost = exit_order = 0.0
            if z < T and b.order[z, m] != 0:           # Kosten des Ausstiegs; bei Richtungswechsel nur der alte Teil
                before = b.value[z, m] - b.order[z, m]
                part = min(1.0, abs(before) / abs(b.order[z, m])) if s[z] else 1.0
                exit_cost, exit_order = b.paid[z, m] * part, b.order[z, m] * part
            entry_cost = b.paid[a, m]
            if a and s[a - 1]:                         # Einstieg durch Richtungswechsel: der neue Teil
                before = b.value[a, m] - b.order[a, m]
                entry_cost *= 1 - min(1.0, abs(before) / max(abs(b.order[a, m]), 1e-12))
            cost = np.concatenate([[entry_cost], b.paid[a + 1:z, m]])
            path = np.cumsum(b.earned[a:z, m] - cost)
            steps = [(int(h), abs(float(b.value[h, m])), float(path[h - a - 1] if h > a else 0.0) - float(cost[h - a]), float(b.order[h, m]))
                     for h in np.flatnonzero(b.order[a:z, m]) + a]
            if not steps or steps[0][0] != a:          # Position ist ohne Order über die Schwelle gewachsen
                steps.insert(0, (int(a), abs(float(b.value[a, m])), 0.0, 0.0))
            if exit_order:
                steps.append((int(z), 0.0, float(path[-1]) - exit_cost, float(exit_order)))
            out.append(Trade(int(m), int(s[a]), int(a), int(z), bool(z == T), float(path[-1]) - exit_cost, float(cost.sum()) + exit_cost,
                             float(b.fund[a:z, m].sum()), float(np.abs(b.value[a:z, m]).max()), steps))
    out.sort(key=lambda x: (x.start, x.end))
    rest = float((b.earned - b.paid).sum()) - sum(x.pnl for x in out)
    return out, rest
