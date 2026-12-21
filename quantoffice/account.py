"""Das gemeinsame Konto: alle Figuren handeln Stunde für Stunde über denselben Orderdesk.

Emil (Orderdesk) verrechnet gegenläufige Orders derselben Stunde, bevor etwas an die Börse geht.
Ruth (Risiko) bremst nach Verlusten, begrenzt jeden einzelnen Coin und den Hebel des ganzen Teams.
Alle Größen sind Anteile am Teamkonto.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .panel import SPOT_COST, Panel, Takt

BRAKE = (0.08, 0.20, 0.33)         # ab 8 % Rückgang bremsen, bei 20 % nur noch ein Drittel der Größe
COIN_CAP = 0.25                    # höchstens 25 % des Kontos in einem Altcoin
BIG = {"BTCUSDT": 1.0, "ETHUSDT": 0.5}
GROSS_CAP = 3.0                    # alle Positionen zusammen höchstens das 3-Fache des Kontos


@dataclass
class Desk:
    """Schreibtisch einer Figur: wann entscheidet sie, welche Zielgewichte hat sie?"""
    key: str
    hours: np.ndarray              # Stundenindex jeder Entscheidung, bezogen auf das Panel
    W: np.ndarray
    band: float = 0.10
    pair: bool = False             # True: Coin am Kassamarkt kaufen und Perp leerverkaufen
    urgent: bool = False           # True: handelt sofort zum Marktpreis


@dataclass
class Account:
    net: np.ndarray                # Rendite des Teams je Stunde
    equity: np.ndarray             # Kontostand am Ende jeder Stunde, Start = 1
    pnl: np.ndarray                # (Stunden, Figuren) Beitrag jeder Figur, Kosten schon abgezogen
    cost: np.ndarray               # (Stunden, Figuren) Gebühren und Slippage
    funding: np.ndarray            # (Stunden, Figuren) Funding, + erhalten
    saved: np.ndarray              # durch Verrechnen gesparte Kosten
    gross: np.ndarray              # Summe aller Positionen ohne Vorzeichen
    brake: np.ndarray              # Bremse der Risikomanagerin, 1 = freie Fahrt
    positions: np.ndarray          # (Stunden, Coins) Netto-Position des Teams in Perps
    books: np.ndarray              # (Stunden, Figuren, Coins) Position jeder Figur, float32
    events: list = field(default_factory=list)      # (Stunde, Art, Coin, vorher, nachher)


def run_account(desks: list, p: Panel, alloc: np.ndarray, brake=BRAKE, coin_cap=COIN_CAP, gross_cap=GROSS_CAP,
                keep_books: bool = False) -> Account:
    """alloc (Tage, Figuren): Faktor, mit dem die Zielgewichte jeder Figur aufs Teamkonto übertragen werden."""
    t = Takt(p, 1, 0)
    T, N, I = len(t), len(p.syms), len(desks)
    due: list = [[] for _ in range(T)]
    for i, d in enumerate(desks):
        for k, h in enumerate(d.hours):
            due[h].append((i, k))
    cap = None if coin_cap is None else np.array([BIG.get(s, coin_cap) for s in p.syms])
    urgent = np.array([d.urgent for d in desks])[:, None]
    book, spot = np.zeros((I, N)), np.zeros((I, N))
    out = Account(np.zeros(T), np.zeros(T), *(np.zeros((T, I)) for _ in range(3)), np.zeros(T), np.zeros(T), np.ones(T),
                  np.zeros((T, N), dtype=np.float32), np.zeros((T, I, N) if keep_books else (0, I, N), dtype=np.float32))
    eq, top, b = 1.0, 1.0, 1.0
    hot = np.zeros(N, dtype=bool)
    for h in range(T):
        if h % 24 == 0 and brake:
            lo, hi, least = brake
            dd = 1 - eq / top
            new_b = float(np.clip(1 - (dd - lo) / (hi - lo) * (1 - least), least, 1))
            if abs(new_b - b) >= 0.05 or (new_b == 1) != (b == 1):
                out.events.append((h, "bremse", None, b, new_b))
                b = new_b
        out.brake[h] = b
        new, new_spot = book.copy(), spot.copy()
        for i, k in due[h]:
            d = desks[i]
            tgt = d.W[k] * alloc[h // 24, i] * b
            cur = spot[i] if d.pair else book[i]
            if d.band > 0:
                small = np.abs(tgt - cur) <= d.band * np.maximum(np.abs(tgt), np.abs(cur))
                keep = small & (tgt * cur > 0)
            else:
                keep = np.zeros(N, dtype=bool)
            if d.pair:
                new_spot[i] = np.where(keep, spot[i], tgt)
                new[i] = np.where(keep, book[i], -tgt)
            else:
                new[i] = np.where(keep, book[i], tgt)
        # --- Risikoprüfung vor dem Handel ---
        if cap is not None and (due[h] or hot.any()):
            free = np.array([not d.pair for d in desks])
            net = new[free].sum(0)                                   # Zins-Paare sind kursneutral und zählen nicht
            over = np.abs(net) > cap * 1.05
            for n in np.flatnonzero(over):
                new[free, n] *= cap[n] / abs(net[n])
                out.events.append((h, "coin", p.syms[n], float(net[n]), float(np.sign(net[n]) * cap[n])))
        if gross_cap is not None and due[h]:
            g = np.abs(new.sum(0)).sum()
            if g > gross_cap * 1.02:
                f = gross_cap / g
                new *= f
                new_spot *= f
                out.events.append((h, "hebel", None, float(g), gross_cap))
        # --- Handel, Gegenläufiges wird verrechnet ---
        diff, diff_spot = new - book, np.abs(new_spot - spot)
        single = np.abs(diff)
        total = single.sum(0)
        net_trade = np.abs(diff.sum(0))
        share = np.divide(net_trade, total, out=np.zeros(N), where=total > 1e-15)
        price_paid = single * np.where(urgent, t.cost_market[h], t.cost[h])
        paid = (price_paid * share).sum(1) + diff_spot.sum(1) * SPOT_COST
        out.saved[h] = (price_paid * (1 - share)).sum()
        # --- eine Stunde halten ---
        fund = -(new @ t.fund[h])
        price = new @ t.ret[h] + (new_spot @ t.spot_ret[h] if p.spot is not None else 0.0)
        pnl = price + fund - paid
        n = max(float(pnl.sum()), -1.0)
        out.net[h], out.pnl[h], out.cost[h], out.funding[h] = n, pnl, paid, fund
        out.positions[h], out.gross[h] = new.sum(0), np.abs(new.sum(0)).sum() + np.abs(new_spot).sum()
        if keep_books:
            out.books[h] = np.where(np.array([d.pair for d in desks])[:, None], new_spot, new)
        eq *= 1 + n
        top = max(top, eq)
        out.equity[h] = eq
        if eq <= 0:
            break
        book = new * (1 + t.ret[h]) / (1 + n)
        spot = new_spot * (1 + t.spot_ret[h]) / (1 + n) if p.spot is not None else new_spot
        hot = np.abs(book.sum(0)) > (cap if cap is not None else np.inf)
    return out
