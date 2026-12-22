"""Das Team: Wer handelt was, wie oft, mit welcher Idee, und was wird im Training ausprobiert?

Jede Figur ist eine Funktion (Takt, Einstellungen) -> Zielgewichte (Zeit x Coins). Sie darf nur die
Wissens-Felder des Takts benutzen; tests/test_office_workers.py prüft das für jede einzeln.
`grid` ist das Trainingsraster: Alle Kombinationen werden durchgerechnet, siehe training.py.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from functools import partial
from typing import Callable

import numpy as np

from .panel import Takt
from .signals import (beta_to_btc, btc_col, change, channel_state, coin_vol, ewm, lag, log_returns, long_short, once,
                      per_coin, rank, risk_scaled, rolling_max, rolling_sum, smooth)


@dataclass(frozen=True)
class Worker:
    key: str
    name: str
    job: str                 # Berufsbezeichnung auf dem Schild
    idea: str                # Warum sollte das Geld bringen?
    source: tuple            # (Titel, Link) der Studie dahinter
    step: int                # entscheidet alle `step` Stunden ...
    offset: int              # ... ab dieser Stunde (UTC)
    fn: Callable
    grid: dict
    labels: dict = field(default_factory=dict)      # Einstellungen in Alltagssprache
    scaled: bool = True      # auf 20 % Jahresschwankung einstellen?
    band: float = 0.10       # Umschichtungen unter 10 % der Position auslassen
    market: str = "perp"     # "pair" = Coin kaufen und gleich viel Perp leerverkaufen
    urgent: bool = False     # True: sofort zum Marktpreis handeln statt geduldig mit Limit-Order
    start: str = "2022-01-01"    # Beginn der Probezeit; davor nur Training

    def targets(self, t: Takt, **params) -> np.ndarray:
        W = self.fn(t, **params)
        if self.scaled:
            return risk_scaled(W, t)
        return np.where(t.pair_ok if self.market == "pair" else t.tradable, W, 0.0)


def variants(w: Worker) -> list[dict]:
    return [dict(zip(w.grid, c)) for c in itertools.product(*w.grid.values())]


# ---------- Trend ----------
def trend(t, tage, form, seite):
    long_only = seite == "long"
    if form == "kanal":
        s = channel_state(t.close, round(tage * t.per_day), long_only)
    else:
        s = np.clip(change(t, tage) / (coin_vol(t) * np.sqrt(tage)), -1.5, 1.5) / 1.5
        s = np.maximum(s, 0) if long_only else s
    return per_coin(np.nan_to_num(s), t)


def breakout(t, tage, volumen, stopp, seite):
    """Ausbruch über das Hoch der letzten Tage, Stopp wird im Abstand von `stopp` Tagesschwankungen nachgezogen."""
    v = coin_vol(t)
    n = round(tage * t.per_day)
    hi = lag(rolling_max(np.nan_to_num(t.high, nan=-np.inf), n), 1)
    lo = lag(-rolling_max(np.nan_to_num(-t.low, nan=-np.inf), n), 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        extra = rolling_sum(t.qvol, t.per_day) / (rolling_sum(t.qvol, 20 * t.per_day) / 20)
    K, N = t.close.shape
    out, cur, best = np.zeros((K, N)), np.zeros(N), np.full(N, np.nan)
    for k in range(n + 1, K):
        c = t.close[k]
        ok = t.tradable[k] & np.isfinite(v[k])
        dist = stopp * v[k] * c
        best = np.where(cur > 0, np.maximum(best, c), np.where(cur < 0, np.minimum(best, c), c))
        leave = ((cur > 0) & (c < best - dist)) | ((cur < 0) & (c > best + dist)) | ~ok
        cur = np.where(leave, 0.0, cur)
        go = ok & (extra[k] >= volumen)
        up, dn = go & (c > hi[k]), go & (c < lo[k])
        new = np.where(up, 1.0, np.where(dn & (seite != "long"), -1.0, cur))
        best = np.where(new != cur, c, best)
        cur = new
        out[k] = cur
    return per_coin(out, t)


# ---------- Vergleich der Coins untereinander ----------
@once
def own_move(t: Takt) -> np.ndarray:
    """Was ein Coin je Schritt aus eigener Kraft macht: Kursbewegung ohne den Anteil, den Bitcoin vorgibt."""
    r = np.nan_to_num(log_returns(t))
    return r - lag(beta_to_btc(t), 1) * r[:, [btc_col(t)]]


@once
def own_trend(t: Takt, tage: int) -> np.ndarray:
    """Eigene Bewegung über `tage` Tage, geteilt durch die eigene Schwankung."""
    e, n = own_move(t), round(tage * t.per_day)
    with np.errstate(invalid="ignore", divide="ignore"):
        return rolling_sum(e, n) / np.sqrt(rolling_sum(e * e, n))


@once
def buyer_share(t: Takt, tage: int) -> np.ndarray:
    """Welcher Anteil des Umsatzes kam von eiligen Käufern, die sofort zum Marktpreis zugegriffen haben?"""
    n = round(tage * t.per_day)
    return rolling_sum(t.tbuy, n) / np.maximum(rolling_sum(t.qvol, n), 1)


def place(x, t):
    """Platz in der Rangliste von -0,5 bis +0,5. Ohne Messwert: Mitte. So lassen sich zwei Ranglisten addieren."""
    return np.nan_to_num(rank(x, t.tradable & np.isfinite(coin_vol(t))))


def known_since(t, tage):
    return np.isfinite(lag(t.close, round(tage * t.per_day)))


@once
def supported_trend(t, tage):
    """Trend aus eigener Kraft PLUS Anteil der eiligen Käufer."""
    return np.where(known_since(t, tage), place(own_trend(t, tage), t) + place(buyer_share(t, tage), t), np.nan)


@once
def quiet_trend(t, tage):
    """Trend aus eigener Kraft MINUS Andrang der Privatanleger."""
    with np.errstate(invalid="ignore", divide="ignore"):
        crowd = ewm(np.log(t.crowd["accounts"]), 3 * t.per_day)
    return np.where(known_since(t, tage), place(own_trend(t, tage), t) - place(crowd, t), np.nan)


@once
def cheap_buyers(t, tage):
    """Viele eilige Käufer, aber niedriger Zins: Die Käufe kommen nicht von überhitzten Hebel-Wetten."""
    return np.where(known_since(t, tage), place(buyer_share(t, tage), t) - place(rolling_sum(t.funding_seen, round(tage * t.per_day)), t), np.nan)


@once
def unnoticed_buyers(t, tage):
    """Viele eilige Käufer, aber der Kurs hat noch nicht reagiert."""
    e = rolling_sum(own_move(t), round(tage * t.per_day)) / coin_vol(t)
    return np.where(known_since(t, tage), place(buyer_share(t, tage), t) - place(e, t), np.nan)


@once
def wildness(t, tage):
    """Eigene Schwankung über `tage` Tage, ohne Bitcoins Einfluss."""
    return np.sqrt(rolling_sum(own_move(t) ** 2, round(tage * t.per_day)))


@once
def calm_bought(t, tage):
    return np.where(known_since(t, tage), place(buyer_share(t, 30), t) - place(wildness(t, tage), t), np.nan)


def _ranked(score, t, tage, anteil, glatt):
    return smooth(long_short(score(t, tage), t, anteil), glatt, t)


def ranking(score):
    """Aus einer Messung eine Strategie machen: oben kaufen, unten leerverkaufen, langsam umbauen."""
    return partial(_ranked, score)


def carry(t, tage, anteil, glatt):
    return smooth(long_short(-rolling_sum(t.funding_seen, round(tage * t.per_day)), t, anteil), glatt, t)


def against_crowd(t, wer, tage, anteil, glatt):
    """Coins leerverkaufen, bei denen besonders viele Konten long sind, und die unbeliebten kaufen."""
    with np.errstate(invalid="ignore", divide="ignore"):
        x = np.log(t.crowd["accounts" if wer == "alle" else "top_accounts"])
    return smooth(long_short(-ewm(x, tage / 2 * t.per_day), t, anteil), glatt, t)


@once
def crowdedness(t: Takt) -> np.ndarray:
    """Offene Wetten (Open Interest) im Verhältnis zum üblichen Umsatz des Coins, logarithmisch."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.log(t.crowd["oi"]) - np.log(np.maximum(t.adv, 1))


def open_bets(t, tage, vergleich, anteil, glatt):
    """Wo sich mehr offene Wetten stauen als sonst, ist der Coin überlaufen."""
    x = crowdedness(t)
    return smooth(long_short(-ewm(x - ewm(x, vergleich * t.per_day), tage / 2 * t.per_day), t, anteil), glatt, t)


def buyers(t, tage, anteil, glatt):
    """Den aktiven Käufern folgen: Bei welchem Anteil des Umsatzes hat der Käufer sofort zum Marktpreis zugegriffen?"""
    return smooth(long_short(buyer_share(t, tage), t, anteil), glatt, t)


@once
def hours_flow(t: Takt, first: int):
    """Aufaddierter Umsatz und Käufe eiliger Käufer, gezählt nur in den acht Stunden ab `first` Uhr UTC.
    Zeile h = Wissen zu Beginn der Stunde h."""
    p = t.panel
    inside = ((p.hours.astype("datetime64[h]").astype(int) - first) % 24 < 8)[:, None]
    zero = np.zeros((1, len(t.syms)))
    return tuple(np.vstack([zero, np.cumsum(np.nan_to_num(np.asarray(x, dtype=float)) * inside, 0)]) for x in (p.qvol, p.tbuy))


@once
def session_share(t: Takt, first: int, tage: int) -> np.ndarray:
    volume, bought = (c[t.t] - c[np.maximum(t.t - tage * 24, 0)] for c in hours_flow(t, first))
    return bought / np.maximum(volume, 1)


def session(t, ab, tage, anteil, glatt):
    """Coins kaufen, bei denen während der amerikanischen Handelszeit eilige Käufer zugreifen, und die anderen leerverkaufen."""
    return smooth(long_short(np.where(known_since(t, tage), session_share(t, ab, tage), np.nan), t, anteil), glatt, t)


# ---------- Bitcoin und Ethereum ----------
MAJORS = ("BTCUSDT", "ETHUSDT")


@once
def three_votes(t: Takt, schnitt: int, trend: int, tage: int):
    """Drei Stimmen je Coin: eigener Trend, S&P 500 über seinem Durchschnitt, mehr eilige Käufer als üblich."""
    spx, i = t.wall_street("SPX")
    c = np.concatenate([[0], np.cumsum(spx)])
    mean = (c[i + 1] - c[np.maximum(i + 1 - schnitt, 0)]) / np.minimum(i + 1, schnitt)
    cols = [t.syms.index(s) for s in MAJORS if s in t.syms]
    with np.errstate(invalid="ignore"):
        up = (t.close > lag(t.close, round(trend * t.per_day)))[:, cols]
        keen = (buyer_share(t, tage) > buyer_share(t, 90))[:, cols]
    return cols, up, np.repeat((spx[i] > mean)[:, None], len(cols), 1), keen


def wall_street(t, schnitt, trend, tage):
    """Der eigene Trend zählt doppelt. Sind alle dafür: voll kaufen. Alle dagegen: voll leerverkaufen. Dazwischen weniger."""
    cols, up, good, keen = three_votes(t, schnitt, trend, tage)
    s = np.where(up, 0.5, -0.5) + np.where(good, 0.25, -0.25) + np.where(keen, 0.25, -0.25)
    W = np.zeros(t.close.shape)
    W[:, cols] = np.nan_to_num(s / coin_vol(t)[:, cols]) / len(MAJORS)
    return W


# ---------- Zinsen ohne Kursrisiko ----------
def basis(t, tage, ein, aus, plaetze):
    """Coin kaufen, gleich viel Perp leerverkaufen, Funding kassieren."""
    jahr = rolling_sum(t.funding_seen, round(tage * t.per_day)) / tage * 365
    a = np.where(t.pair_ok, np.nan_to_num(jahr, nan=-1.0), -1.0)
    on = np.zeros(a.shape[1], dtype=bool)
    W = np.zeros(a.shape)
    for k in range(len(a)):
        on = (on & (a[k] > aus)) | (a[k] > ein)
        pick = np.flatnonzero(on)
        pick = pick[np.argsort(-a[k, pick], kind="stable")][:plaetze]
        W[k, pick] = 1 / max(len(pick), 4)
    return W


# ---------- lernendes Modell ----------
@once
def features(t: Takt):
    """Merkmale als Rang je Tag. Der Rang macht das Modell unempfindlich gegen Ausreißer."""
    v, day = coin_vol(t), t.per_day
    with np.errstate(invalid="ignore", divide="ignore"):
        r = t.close / lag(t.close, 1) - 1
        buyers = 2 * t.tbuy / np.maximum(t.qvol, 1) - 1
        usual = ewm(buyers, 60 * day)
        volume = {n: rolling_sum(t.qvol, n * day) / n for n in (3, 14, 60)}
        F = {f"Trend {d} Tage": change(t, d) / v for d in (1, 3, 7, 14, 30, 60, 90)}
        F.update({f"Funding {d} Tage": rolling_sum(t.funding_seen, d * day) for d in (1, 7, 30)})
        F["Schwankung"] = v
        F["Größter Tagessprung"] = rolling_max(np.nan_to_num(r), 30 * day)
        F["Abhängigkeit von Bitcoin"] = beta_to_btc(t)
        F["Kaufdruck 1 Tag"] = buyers - usual
        F["Kaufdruck 1 Woche"] = ewm(buyers, 3 * day) - usual
        F["Kaufdruck 1 Monat"] = ewm(buyers, 15 * day)
        F["Umsatz 3 Tage"] = np.log(volume[3] / volume[60])
        F["Umsatz 2 Wochen"] = np.log(volume[14] / volume[60])
        F["Größe"] = np.log(np.maximum(t.adv, 1))
        F["Alter"] = np.minimum(np.cumsum(np.isfinite(t.close), 0) / day, 1000.0)
        F["Abstand zum Hoch"] = t.close / rolling_max(np.nan_to_num(t.close, nan=-np.inf), 60 * day)
        F["Tagesspanne"] = np.log(t.high / t.low) / v
        F["Privatanleger long"] = ewm(np.log(t.crowd["accounts"]), day)
        F["Große Konten long"] = ewm(np.log(t.crowd["top_accounts"]), day)
        F["Große Positionen long"] = ewm(np.log(t.crowd["top_positions"]), day)
        F["Offene Wetten"] = ewm(crowdedness(t) - ewm(crowdedness(t), 60 * day), 2 * day)
        F.update({f"Eilige Käufer {d} Tage": buyer_share(t, d) for d in (14, 30, 60)})
        F.update({f"Eilige Käufer zur US-Zeit {d} Tage": session_share(t, 14, d) for d in (14, 30)})
        F.update({f"Eigener Trend {d} Tage": own_trend(t, d) for d in (14, 30, 60)})
    X = np.stack([rank(x, t.tradable) for x in F.values()], -1)
    return list(F), np.nan_to_num(X), t.tradable & np.isfinite(v)


@once
def future_rank(t: Takt, days: int) -> np.ndarray:
    """Lernziel: Rang der Rendite der nächsten `days` Tage, bereinigt um Bitcoin. Zeile k ist erst
    bei T_{k+n} bekannt; learn() verwendet sie auch erst dann."""
    n = days * t.per_day
    lr = np.log1p(np.maximum(t.ret, -0.99)) - t.fund
    c = np.vstack([np.zeros((1, lr.shape[1])), np.cumsum(lr, 0)])
    y = np.full_like(lr, np.nan)
    if n <= len(lr):
        y[:len(lr) - n + 1] = c[n:] - c[:-n]
    return rank(y - beta_to_btc(t) * y[:, [btc_col(t)]], t.tradable)


@once
def learn(t: Takt, days: int, window: int, strength: float):
    """Alle 30 Tage neu lernen (Ridge-Regression), nur aus Beispielen, deren Ausgang schon feststeht."""
    _, X, ok = features(t)
    K, N, F = X.shape
    y, n = future_rank(t, days), days * t.per_day
    use = ok & np.isfinite(y)
    Xu, yu = np.where(use[..., None], X, 0.0), np.where(use, y, 0.0)
    G = np.cumsum(np.einsum("kni,knj->kij", Xu, Xu), 0)
    g = np.cumsum(np.einsum("kni,kn->ki", Xu, yu), 0)
    c = np.cumsum(use.sum(1))
    score, weights = np.full((K, N), np.nan), []
    every, win = 30 * t.per_day, window * t.per_day
    for k0 in range(365 * t.per_day, K, every):
        last = k0 - n                                  # jüngstes Beispiel, dessen Ausgang bei T_k0 feststeht
        first = max(0, last - win)
        m = max(c[last] - c[first], 1)
        w = np.linalg.solve((G[last] - G[first]) / m + strength / 12 * np.eye(F), (g[last] - g[first]) / m)
        weights.append((k0, w))
        score[k0:k0 + every] = X[k0:k0 + every] @ w
    return np.where(ok, score, np.nan), weights


def machine(t, vorschau, gedaechtnis, strenge, anteil, glatt):
    score, _ = learn(t, vorschau, gedaechtnis, strenge)
    return smooth(long_short(score, t, anteil), glatt, t)


# ---------- die Belegschaft ----------
_LIU = ("Liu, Tsyvinski, Wu: Common Risk Factors in Cryptocurrency", "https://www.nber.org/papers/w25882.pdf")
_TREND = ("Zarattini u. a.: Catching Crypto Trends", "https://concretumgroup.com/catching-crypto-trends-a-tactical-approach-for-bitcoin-and-altcoins/")
_CARRY = ("BIS Working Paper 1087: Crypto Carry", "https://www.bis.org/publ/work1087.pdf")
_PERP = ("He, Manela u. a.: Fundamentals of Perpetual Futures", "https://arxiv.org/pdf/2212.06888v5")
_MAX = ("MAX-Effekt bei Kryptowährungen", "https://link.springer.com/10.1186/s40854-021-00291-9")
_CROWD = ("Binance-Daten: Long/Short-Verhältnis der Konten", "https://data.binance.vision/?prefix=data/futures/um/daily/metrics/")
_HOUR = ("Quantpedia: The Seasonality of Bitcoin", "https://quantpedia.com/the-seasonality-of-bitcoin/")
_FLOW = ("Binance-Daten: Taker-Käufe je Stundenkerze", "https://data.binance.vision/?prefix=data/futures/um/monthly/klines/")

_L = dict(tage="Blick zurück (Tage)", form="Messart", seite="Richtung", volumen="Mindest-Volumen (x normal)",
          stopp="Stopp-Abstand (Tagesschwankungen)", glatt="Umbauzeit (Tage)", anteil="Anteil je Seite", ab="Handelszeit ab",
          ein="Einstieg ab Zins p. a.", aus="Ausstieg unter Zins p. a.",
          plaetze="Höchstens Coins", wer="Welche Konten", vergleich="Üblich = Schnitt über (Tage)", schnitt="S&P-Durchschnitt (Tage)",
          trend="Eigener Trend (Tage)", vorschau="Vorhersage (Tage)", gedaechtnis="Gedächtnis (Tage)", strenge="Vorsicht beim Lernen")

TEAM = [
    Worker("trend", "Mira", "Trendfolgerin",
           "Große Kursbewegungen laufen oft länger, als man denkt. Mira springt auf und bleibt, bis der Trend bricht.",
           _TREND, 24, 0, trend,
           dict(tage=[10, 20, 30, 45, 60, 90, 120], form=["kanal", "rendite"], seite=["beide", "long"]), _L),
    Worker("ausbruch", "Bruno", "Ausbruch-Händler",
           "Steigt ein Coin mit viel Volumen über sein altes Hoch, ziehen andere nach. Bruno ist alle vier Stunden zur Stelle "
           "und sichert Gewinne mit einem Stopp, der mitwandert.",
           _TREND, 4, 0, breakout,
           dict(tage=[3, 5, 10, 20], volumen=[0, 1.5], stopp=[2, 3, 5], seite=["beide", "long"]), _L, urgent=True),
    Worker("wallstreet", "Viktor", "Wall-Street-Beobachter",
           "Kryptokurse hängen an der Stimmung der großen Börsen. Viktor lässt abstimmen: Trend, S&P 500 und eilige Käufer. "
           "Je einiger sie sind, desto mehr Bitcoin und Ethereum kauft oder leerverkauft er.",
           _TREND, 24, 23, wall_street,
           dict(schnitt=[50, 100, 200], trend=[30, 60, 90], tage=[7, 14, 30]), _L),
    Worker("rotation", "Romy", "Rotations-Händlerin",
           "Ein Trend hält länger, solange die breite Masse ihn noch nicht entdeckt hat. Romy kauft Coins, die aus eigener "
           "Kraft steigen und bei denen noch wenige Privatanleger dabei sind.",
           _CROWD, 24, 6, ranking(quiet_trend),
           dict(tage=[14, 30, 60, 90], anteil=[0.2, 0.35, 0.5], glatt=[3, 7, 14]), _L),
    Worker("momentum", "Kenji", "Momentum-Händler",
           "Starke Coins bleiben oft noch eine Weile stark, wenn echte Käufer dahinterstehen. Kenji kauft Coins, die aus eigener "
           "Kraft steigen und bei denen es die Käufer eilig haben.",
           _LIU, 24, 1, ranking(supported_trend),
           dict(tage=[14, 30, 60, 90], anteil=[0.2, 0.35, 0.5], glatt=[3, 7, 14]), _L),
    Worker("funding", "Frieda", "Funding-Händlerin",
           "Wollen alle denselben Coin mit Hebel kaufen, zahlen sie dafür Zinsen (Funding). Frieda stellt sich auf die "
           "Gegenseite und lässt sich bezahlen.",
           _PERP, 24, 8, carry,
           dict(tage=[3, 7, 14, 30], anteil=[0.2, 0.35, 0.5], glatt=[3, 7, 14]), _L),
    Worker("zins", "Zita", "Zins-Sammlerin",
           "Coin kaufen und gleich viel per Terminkontrakt leerverkaufen: Der Kurs ist dann egal, übrig bleibt der Zins. "
           "Wenig Risiko, dafür nur Geld, wenn andere mit Hebel gierig sind.",
           _CARRY, 8, 0, basis,
           dict(tage=[14, 30], ein=[0.10, 0.15, 0.20], aus=[0.0, 0.03], plaetze=[8, 20]), _L, scaled=False, band=0.25, market="pair"),
    Worker("schnaeppchen", "Jonas", "Schnäppchenjäger",
           "Manchmal wird ein Coin eifrig gekauft, und der Kurs hat es noch nicht gemerkt. Jonas kauft, bevor er nachzieht.",
           _FLOW, 24, 1, ranking(unnoticed_buyers),
           dict(tage=[7, 14, 30, 60], anteil=[0.2, 0.35, 0.5], glatt=[3, 7, 14]), _L),
    Worker("masse", "Gustav", "Gegen-den-Strom-Händler",
           "Binance zeigt, wie viele Privatanleger bei jedem Coin auf steigende Kurse setzen. Wo fast alle long sind, "
           "ist kaum noch jemand da, der kaufen könnte. Gustav stellt sich dagegen.",
           _CROWD, 24, 9, against_crowd,
           dict(wer=["alle", "top"], tage=[1, 3, 7, 14], anteil=[0.2, 0.35, 0.5], glatt=[3, 7, 14]), _L, start="2023-01-01"),
    Worker("wetten", "Dora", "Wetten-Zählerin",
           "Dora zählt die offenen Wetten. Stauen sich bei einem Coin viel mehr als sonst, reicht ein kleiner Schreck und "
           "alle wollen gleichzeitig raus. Sie setzt auf die Coins, die gerade nicht überlaufen sind.",
           _PERP, 24, 10, open_bets,
           dict(tage=[1, 3, 7, 14], vergleich=[30, 60, 90], anteil=[0.2, 0.35, 0.5], glatt=[3, 7, 14]), _L, start="2023-01-01"),
    Worker("ki", "Ada", "KI-Forscherin",
           "Adas Modell lernt jeden Monat neu, welche von 34 Merkmalen zuletzt gute von schlechten Coins getrennt haben, "
           "und stellt danach die Rangliste auf.",
           _LIU, 24, 7, machine,
           dict(vorschau=[3, 7, 14], gedaechtnis=[365, 730, 3000], strenge=[1], anteil=[0.2, 0.35], glatt=[3, 7, 14]), _L),
    Worker("doppel", "Pia", "Doppelprüferin",
           "Viele Käufer sind gut, überhitzte Wetten sind schlecht. Am Zins sieht man den Unterschied. Pia kauft, wo viele "
           "eilig kaufen und der Zins trotzdem niedrig ist.",
           _PERP, 24, 1, ranking(cheap_buyers),
           dict(tage=[7, 14, 30, 60], anteil=[0.2, 0.35, 0.5], glatt=[3, 7, 14]), _L),
    Worker("ruhe", "Carla", "Ruhepol",
           "Wilde Coins sind wie Lotterielose: beliebt und deshalb zu teuer. Carla kauft ruhige Coins, bei denen schon eilige "
           "Käufer zugreifen, und verkauft wilde ohne Käufer leer.",
           _MAX, 24, 2, ranking(calm_bought),
           dict(tage=[30, 60, 90, 180], anteil=[0.2, 0.35, 0.5], glatt=[3, 7, 14]), _L),
    Worker("umkehr", "Olga", "Käufer-Beobachterin",
           "Wer es eilig hat, kauft sofort zum Marktpreis. Sind das bei einem Coin wochenlang mehr als bei anderen, sammelt dort "
           "jemand ein. Olga geht mit.",
           _FLOW, 24, 4, buyers,
           dict(tage=[7, 14, 30, 60], anteil=[0.2, 0.35, 0.5], glatt=[3, 7, 14]), _L),
    Worker("uhrzeit", "Nils", "Uhrzeit-Händler",
           "Wenn New York handelt, ist das große Geld wach. Nils kauft Coins, bei denen es die Käufer in diesen Stunden eilig "
           "haben. Was nachts passiert, ist ihm egal.",
           _HOUR, 24, 0, session,
           dict(ab=[12, 14, 16], tage=[14, 30, 60], anteil=[0.2, 0.35], glatt=[3, 7]), _L),
]


def by_key(key: str) -> Worker:
    return next(w for w in TEAM if w.key == key)
