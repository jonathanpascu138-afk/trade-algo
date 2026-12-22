"""Stundenkerzen + Funding aller Coins als Matrix, und der Takt, in dem entschieden wird.

  python -m quantoffice.panel          # Matrix aus den geladenen Dateien bauen
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .data import SPOT_TOP
from .universe import ROOT, ever_in_universe, monthly_universe

# Zwei Arten zu handeln, Kosten pro gehandeltem Dollar je nach Tagesumsatz des Coins
#   eilig:     sofort zum Marktpreis = 0,05 % Gebühr (Binance Taker) + Slippage
#   geduldig:  eine Stunde lang mit Limit-Order warten, was offen bleibt am Ende zum Marktpreis. An den echten
#              Stundenkerzen 2022-2025 gemessen: 0,040-0,050 % inklusive davongelaufener Kurse, hier aufgerundet.
FEE = 0.0005
SPOT_COST = 0.0012                                          # Kassamarkt: 0,1 % Gebühr + 0,02 % Slippage
MARKET = ((2e9, FEE + 0.0001), (3e8, FEE + 0.0003), (0.0, FEE + 0.0006))      # ab Tagesumsatz in $
PATIENT = ((2e9, 0.00045), (3e8, 0.0005), (0.0, 0.00055))
FIELDS = ("open", "high", "low", "close", "qvol", "tbuy", "fund")
CROWD = ("oi", "top_accounts", "top_positions", "accounts")   # Positionierung, siehe data.METRICS
DIR = ROOT / "panel"


@dataclass
class Panel:
    hours: np.ndarray      # (T,) Beginn der Stunde, UTC
    syms: list
    open: np.ndarray       # (T, N), NaN = nicht gelistet
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    qvol: np.ndarray       # Umsatz in $
    tbuy: np.ndarray       # davon aktive Käufer (Taker Buy) in $
    fund: np.ndarray       # Funding, fällig zu Beginn der Stunde
    member: np.ndarray     # (T, N) im Handelsuniversum des Monats?
    crowd: dict | None = None    # Positionierung der Marktteilnehmer, Stand am ENDE der Stunde
    spot: np.ndarray | None = None    # (T+1, N) Kassamarkt-Kurs zu Beginn der Stunde, NaN = nicht handelbar
    large: np.ndarray | None = None   # (T, N) unter den 20 größten Coins des Monats?
    macro: dict | None = None         # {"SPX": (Tage, Schlusskurse), ...} aus New York
    end: int | None = None            # so viele Stunden sind wirklich vorbei; danach nur aufgefüllt bis Tagesende (live.py)
    fixed: int | None = None          # davon aus dem Archiv, der Rest ist vorläufig

    def rows(self, a: int, b: int) -> "Panel":
        """Ausschnitt von Stunde a bis vor Stunde b."""
        crowd = {f: x[a:b] for f, x in self.crowd.items()} if self.crowd else None
        return Panel(self.hours[a:b], self.syms, *(getattr(self, f)[a:b] for f in FIELDS), self.member[a:b], crowd,
                     None if self.spot is None else self.spot[a:b + 1], None if self.large is None else self.large[a:b], self.macro)

    def until(self, day: str) -> "Panel":
        """Alles nach diesem Tag abschneiden. So bleibt das Prüfungsjahr beim Training unsichtbar."""
        return self.rows(0, int(np.searchsorted(self.hours, np.datetime64(day, "D") + np.timedelta64(1, "D"))))


def _ffill(a: np.ndarray) -> np.ndarray:
    idx = np.where(np.isfinite(a), np.arange(len(a))[:, None], 0)
    np.maximum.accumulate(idx, axis=0, out=idx)
    return np.take_along_axis(a, idx, axis=0)


class Takt:
    """Der Markt aus Sicht eines Händlers, der alle `step` Stunden entscheidet.

    Zeile k beschreibt die Entscheidung zum Zeitpunkt T_k = Beginn der Stunde t[k].
    Wissen (bis T_k): close, high, low, qvol, tbuy, funding_seen, cost, tradable
    Ergebnis (nach T_k, nur für die Abrechnung): ret, fund
    """

    def __init__(self, p: Panel, step: int = 24, offset: int = 0):
        T, N = p.close.shape
        self.panel, self.step, self.offset, self.per_day = p, step, offset, 24 // step
        self.cache: dict = {}
        self.syms = p.syms
        self.t = t = np.arange(offset, T, step)
        self.time = p.hours[t]
        last = np.maximum(t - 1, 0)
        first = np.maximum(t - step, 0)

        # --- Wissen bis T_k ---
        closes = _ffill(p.close)
        self.close = closes[last]
        self.close[t == 0] = np.nan
        hi, lo = np.where(np.isfinite(p.high), p.high, -np.inf), np.where(np.isfinite(p.low), p.low, np.inf)
        self.high = np.stack([hi[a:b].max(0) if b > a else np.full(N, -np.inf) for a, b in zip(first, t)])
        self.low = np.stack([lo[a:b].min(0) if b > a else np.full(N, np.inf) for a, b in zip(first, t)])
        self.high[~np.isfinite(self.high)] = np.nan
        self.low[~np.isfinite(self.low)] = np.nan
        cum = {f: np.vstack([np.zeros((1, N)), np.cumsum(np.nan_to_num(getattr(p, f).astype(float)), 0)])
               for f in ("qvol", "tbuy", "fund")}
        self.qvol = cum["qvol"][t] - cum["qvol"][first]
        self.tbuy = cum["tbuy"][t] - cum["tbuy"][first]
        # Funding bis einschließlich T_k: die Rate um Punkt T_k ist dann schon bekannt
        upto = np.minimum(t + 1, T)
        self.funding_seen = cum["fund"][upto] - cum["fund"][np.maximum(upto - step, 0)]
        # Positionierung: eine Stunde Sicherheitsabstand, weil Binance sie leicht verzögert veröffentlicht
        self.crowd = {f: np.where((t >= 2)[:, None], x[np.maximum(t - 2, 0)], np.nan).astype(float)
                      for f, x in (p.crowd or {}).items()}
        month_ago = np.maximum(t - 30 * 24, 0)
        adv = (cum["qvol"][t] - cum["qvol"][month_ago]) / np.maximum((t - month_ago) / 24, 1)[:, None]
        self.adv = adv
        self.cost, self.cost_market = (np.select([adv >= level for level, _ in table], [c for _, c in table])
                                       for table in (PATIENT, MARKET))

        # --- handelbar zum Zeitpunkt T_k ---
        listed = np.isfinite(p.open[t])
        busy = cum["qvol"][t] > cum["qvol"][np.maximum(t - 24, 0)]     # ohne Umsatz seit einem Tag: Markt steht still
        self.tradable = listed & p.member[t] & np.isfinite(self.close) & busy

        # --- Abrechnung nach T_k ---
        price = np.where(np.isfinite(p.open), p.open, closes)          # nach Delisting: letzter Kurs
        nxt = np.append(t[1:], T)
        end = np.vstack([price, closes[-1:]])[nxt]
        # Stirbt der Coin im Schritt, zählt sein letzter Schlusskurs
        end = np.where(np.isfinite(np.vstack([p.open, closes[-1:]])[nxt]), end, closes[np.minimum(nxt, T) - 1])
        with np.errstate(invalid="ignore", divide="ignore"):
            self.ret = np.where(listed, end / p.open[t] - 1, 0.0)
        self.ret = np.nan_to_num(self.ret)
        self.fund = np.where(listed, cum["fund"][np.minimum(nxt + 1, T)] - cum["fund"][t + 1], 0.0)

        # --- Kassamarkt für die Zins-Strategie ---
        if p.spot is not None:
            self.pair_ok = self.tradable & p.large[t] & np.isfinite(p.spot[t])        # Wissen
            self.pair_cost = self.cost + SPOT_COST                                    # beide Seiten zusammen
            known = _ffill(p.spot)
            with np.errstate(invalid="ignore", divide="ignore"):
                self.spot_ret = np.nan_to_num(np.where(np.isfinite(p.spot[t]), known[nxt] / known[t] - 1, 0.0))

    def __len__(self):
        return len(self.t)

    def wall_street(self, name: str):
        """Schlusskurse aus New York und zu jeder Entscheidung die Nummer des letzten schon bekannten Tages.
        Die US-Börse schließt um 20 oder 21 Uhr UTC; ab 23 Uhr UTC gilt der Tagesschluss hier als bekannt."""
        days, close = self.panel.macro[name]
        known = days.astype("datetime64[h]") + np.timedelta64(23, "h")
        return close, np.searchsorted(known, self.time, side="right") - 1


def build(until: str | None = None) -> None:
    """Dateien aus data/office zu einer Matrix zusammenbauen und zwischenspeichern."""
    syms = ever_in_universe()
    raw = {s: np.load(ROOT / "1h" / f"{s}.npz") for s in syms}
    fund = {s: np.load(ROOT / "funding" / f"{s}.npz") for s in syms if (ROOT / "funding" / f"{s}.npz").exists()}
    # Bis zum letzten vollen Tag, für den es auch Funding und eine Coin-Liste gibt
    universe = monthly_universe()
    known = (np.datetime64(max(universe), "M") + np.timedelta64(1, "M")).astype("datetime64[ms]").astype(int) - 3_600_000
    end = min(max(int(z["ts"][-1]) for z in raw.values()), max(int(z["ts"][-1]) for z in fund.values()) + 8 * 3_600_000, int(known))
    h0 = int(np.datetime64("2020-01-01T00", "h").astype(int))
    T = end // 3_600_000 - h0 + 1
    T = T // 24 * 24
    N = len(syms)
    DIR.mkdir(parents=True, exist_ok=True)
    a = {f: np.full((T, N), np.nan if f in ("open", "high", "low", "close") else 0.0, dtype=np.float32) for f in FIELDS}
    for j, s in enumerate(syms):
        h = raw[s]["ts"] // 3_600_000 - h0
        ok = (h >= 0) & (h < T)
        for f in FIELDS[:-1]:
            a[f][h[ok], j] = raw[s][f][ok]
        if s in fund:
            h = np.round(fund[s]["ts"] / 3_600_000).astype(int) - h0
            ok = (h >= 0) & (h < T)
            np.add.at(a["fund"][:, j], h[ok], fund[s]["rate"][ok].astype(np.float32))
    # Kurze Lücken (Börsenausfall) mit dem letzten Kurs füllen, solange der Coin danach weiterhandelt
    for j in range(N):
        seen = np.flatnonzero(np.isfinite(a["close"][:, j]))
        if not len(seen):
            continue
        span = slice(seen[0], seen[-1] + 1)
        gap = ~np.isfinite(a["close"][span, j])
        if gap.any():
            filled = _ffill(a["close"][span, j][:, None])[:, 0]
            for f in ("open", "high", "low", "close"):
                a[f][span, j] = np.where(gap, filled, a[f][span, j])
    hours = np.datetime64("2020-01-01T00", "h") + np.arange(T).astype("timedelta64[h]")
    member, large = np.zeros((T, N), dtype=bool), np.zeros((T, N), dtype=bool)
    months = hours.astype("datetime64[M]").astype(str)
    col = {s: j for j, s in enumerate(syms)}
    for m, members in universe.items():                         # sortiert nach Umsatz, größter zuerst
        rows = np.flatnonzero(months == m)
        if len(rows):
            member[np.ix_(rows, [col[s] for s in members])] = True
            large[np.ix_(rows, [col[s] for s in members[:SPOT_TOP]])] = True
    spot = np.full((T + 1, N), np.nan, dtype=np.float32)
    for j, s in enumerate(syms):
        file = ROOT / "spot" / f"{s}.npz"
        if file.exists():
            z = np.load(file)
            h = z["ts"] // 3_600_000 - h0
            ok = (h >= 0) & (h < T)
            if ok.any():
                span = slice(h[ok][0], h[ok][-1] + 1)
                spot[h[ok], j] = z["open"][ok]
                spot[span, j] = _ffill(spot[span, j][:, None])[:, 0]       # kurze Börsenausfälle
                spot[span.stop, j] = z["close"][ok][-1]
    for f in FIELDS:
        np.save(DIR / f"{f}.npy", a[f])
    for i, f in enumerate(CROWD):
        x = np.full((T, N), np.nan, dtype=np.float32)
        for j, s in enumerate(syms):
            file = ROOT / "metrics" / f"{s}.npz"
            if file.exists():
                z = np.load(file)
                rows = ((z["day"].astype("datetime64[h]") - hours[0]).astype(int)[:, None] + np.arange(24)).ravel()
                ok = (rows >= 0) & (rows < T)
                x[rows[ok], j] = z["x"][:, :, i].ravel()[ok]
        x[x <= 0] = np.nan
        np.save(DIR / f"crowd_{f}.npy", x)
    np.save(DIR / "member.npy", member)
    np.save(DIR / "large.npy", large)
    np.save(DIR / "spot.npy", spot)
    np.save(DIR / "hours.npy", hours)
    np.save(DIR / "end.npy", np.array([T, T]))
    (DIR / "syms.txt").write_text("\n".join(syms), encoding="utf-8")
    print(f"Matrix: {T} Stunden x {N} Coins, bis {hours[-1]}")


def load(until: str | None = None) -> Panel:
    """Matrix öffnen. Die Dateien werden nur eingeblendet (mmap), mehrere Prozesse teilen sich den Speicher."""
    def arr(name):
        return np.load(DIR / f"{name}.npy", mmap_mode="r")
    syms = (DIR / "syms.txt").read_text(encoding="utf-8").split("\n")
    macro = {f.stem: (np.load(f)["day"], np.load(f)["close"]) for f in sorted((ROOT / "cboe").glob("*.npz"))}
    p = Panel(arr("hours"), syms, *(arr(f) for f in FIELDS), arr("member"), {f: arr(f"crowd_{f}") for f in CROWD},
              arr("spot"), arr("large"), macro, *(int(x) for x in np.load(DIR / "end.npy")))
    return p.until(until) if until else p


if __name__ == "__main__":
    build()
