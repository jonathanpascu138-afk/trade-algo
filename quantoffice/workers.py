"""Das Team: Wer handelt was, wie oft, mit welcher Idee, und was wird im Training ausprobiert?

Jede Figur ist eine Funktion (Takt, Einstellungen) -> Zielgewichte (Zeit x Coins). Sie darf nur die
Wissens-Felder des Takts benutzen; tests/test_office_workers.py prüft das für jede einzeln.
`grid` ist das Trainingsraster: Alle Kombinationen werden durchgerechnet, siehe training.py.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from .panel import Takt
from .signals import (beta_to_btc, btc_col, change, channel_state, coin_vol, ewm, hedge, lag, log_returns, long_short,
                      once, per_coin, rank, risk_scaled, rolling_max, rolling_sum, smooth)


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


def rotation(t, tage, form, neigung, glatt):
    """Trend jedes Coins GEGEN Bitcoin. neigung=0: nur Unterschiede zwischen den Coins,
    1: auch mitnehmen, wenn alle Altcoins zusammen besser oder schlechter als Bitcoin laufen."""
    rel = t.close / t.close[:, [btc_col(t)]]
    with np.errstate(invalid="ignore", divide="ignore"):
        rv = np.sqrt(ewm(np.log(rel / lag(rel, 1)) ** 2, 20 * t.per_day) * t.per_day)
        n = round(tage * t.per_day)
        if form == "kanal":
            s = channel_state(rel, n, long_only=False)
        else:
            s = np.clip((rel / lag(rel, n) - 1) / (rv * np.sqrt(tage)), -1.5, 1.5) / 1.5
    s = np.nan_to_num(np.where(np.isfinite(rv) & (rv > 0.003), s, 0.0))
    W = smooth(per_coin(s, t, np.maximum(rv, 0.01)), glatt, t)
    if neigung < 1:
        mean = W.sum(1, keepdims=True) / np.maximum(t.tradable.sum(1, keepdims=True), 1)
        W = W - (1 - neigung) * np.where(t.tradable, mean, 0.0)
    return hedge(W, t)


# ---------- Vergleich der Coins untereinander ----------
def momentum(t, tage, auslassen, anteil, glatt):
    return smooth(long_short(change(t, tage, auslassen) / coin_vol(t), t, anteil), glatt, t)


def carry(t, tage, anteil, glatt):
    return smooth(long_short(-rolling_sum(t.funding_seen, round(tage * t.per_day)), t, anteil), glatt, t)


def calm(t, tage, mass, anteil, glatt):
    """Ruhige Coins gegen wilde. Gemessen wird nur das Eigenleben eines Coins, nicht was Bitcoin vorgibt."""
    n = round(tage * t.per_day)
    if mass == "eigen":
        r = np.nan_to_num(log_returns(t))
        x = np.sqrt(rolling_sum((r - beta_to_btc(t) * r[:, [btc_col(t)]]) ** 2, n))
    else:
        with np.errstate(invalid="ignore", divide="ignore"):
            x = rolling_sum(np.nan_to_num(np.log(t.high / t.low)), n)
    return smooth(long_short(np.where(np.isfinite(lag(t.close, n)), -x, np.nan), t, anteil), glatt, t)


AT_LEAST = 5            # so viele Neulinge müssen es sein, sonst hängt alles an einzelnen Coins


def newcomers(t, tage, glatt):
    """Echte Neulinge leerverkaufen, Alteingesessene (mindestens ein Jahr) kaufen. Bei zu wenigen Neulingen passiert nichts."""
    age, v = np.cumsum(np.isfinite(t.close), 0) / t.per_day, coin_vol(t)
    ok = t.tradable & np.isfinite(v)
    new, old = ok & (age < tage), ok & (age >= max(tage, 365))

    def side(who):
        x = np.nan_to_num(np.where(who, 1 / v, 0.0))
        return x / np.maximum(x.sum(1, keepdims=True), 1e-12)
    enough = np.minimum(new.sum(1, keepdims=True), old.sum(1, keepdims=True)) >= AT_LEAST
    return smooth(hedge((side(old) - side(new)) * enough, t), glatt, t)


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
    n = round(tage * t.per_day)
    return smooth(long_short(rolling_sum(t.tbuy, n) / np.maximum(rolling_sum(t.qvol, n), 1), t, anteil), glatt, t)


@once
def hours_only(t: Takt, first: int) -> np.ndarray:
    """Aufaddierte Kursbewegung jedes Coins, gezählt nur in den acht Stunden ab `first` Uhr UTC. Zeile h = Wissen zu Beginn der Stunde h."""
    p = t.panel
    inside = (p.hours.astype("datetime64[h]").astype(int) - first) % 24 < 8
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.nan_to_num(np.log(np.asarray(p.close, dtype=float) / np.asarray(p.open, dtype=float)))
    return np.vstack([np.zeros((1, r.shape[1])), np.cumsum(r * inside[:, None], 0)])


def session(t, ab, tage, anteil, glatt):
    """Coins kaufen, die während der amerikanischen Handelszeit steigen, und leerverkaufen, was dann fällt."""
    c = hours_only(t, ab)
    x = c[t.t] - c[np.maximum(t.t - tage * 24, 0)]
    x = np.where(np.isfinite(lag(t.close, round(tage * t.per_day))), x, np.nan) / coin_vol(t)
    return smooth(long_short(x, t, anteil), glatt, t)


# ---------- Ereignisse ----------
def dip(t, tage, sigma, halten, filter):
    """Nach einem ungewöhnlich scharfen Absturz kaufen. Feste Größe: 0,5 % Kontorisiko pro Tag und Coin."""
    v = coin_vol(t)
    z = change(t, tage) / (lag(v, round(tage * t.per_day)) * np.sqrt(tage))
    hit = z < -sigma
    if filter == "coin":
        hit &= t.close > lag(t.close, 60 * t.per_day)
    elif filter == "btc":
        b = t.close[:, [btc_col(t)]]
        hit &= b > lag(b, 60 * t.per_day)
    on = rolling_sum(np.where(hit & t.tradable, 1.0, 0.0), round(halten * t.per_day)) > 0
    W = np.nan_to_num(np.where(on, 0.005 / v, 0.0))
    return W * np.minimum(1, 2 / np.maximum(W.sum(1, keepdims=True), 1e-9))


def wall_street(t, schnitt, vix, trend, coins):
    """Bitcoin (und Ethereum) nur kaufen, wenn die Stimmung an der Wall Street stimmt."""
    spx, i = t.wall_street("SPX")
    c = np.concatenate([[0], np.cumsum(spx)])
    mean = (c[i + 1] - c[np.maximum(i + 1 - schnitt, 0)]) / np.minimum(i + 1, schnitt)
    (v1, a), (v3, b) = t.wall_street("VIX"), t.wall_street("VIX3M")
    calm_market = (spx[i] > mean) & (v1[a] / v3[b] < vix)          # VIX unter VIX3M = keine akute Angst
    cols = [t.syms.index(s) for s in coins.split("+") if s in t.syms]
    s = np.repeat(calm_market[:, None], len(cols), 1)
    if trend:
        s = s & (t.close[:, cols] > lag(t.close, trend * t.per_day)[:, cols])
    W = np.zeros(t.close.shape)
    W[:, cols] = np.nan_to_num(s / coin_vol(t)[:, cols]) / len(cols)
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
_VIX = ("The VIX Futures Basis: Evidence and Trading Strategies", "https://mdpi.com/1911-8074/12/3/113")
_CROWD = ("Binance-Daten: Long/Short-Verhältnis der Konten", "https://data.binance.vision/?prefix=data/futures/um/daily/metrics/")
_HOUR = ("Quantpedia: The Seasonality of Bitcoin", "https://quantpedia.com/the-seasonality-of-bitcoin/")
_FLOW = ("Binance-Daten: Taker-Käufe je Stundenkerze", "https://data.binance.vision/?prefix=data/futures/um/monthly/klines/")

_L = dict(tage="Blick zurück (Tage)", form="Messart", seite="Richtung", volumen="Mindest-Volumen (x normal)",
          stopp="Stopp-Abstand (Tagesschwankungen)", neigung="Altcoin-Neigung", glatt="Umbauzeit (Tage)",
          auslassen="Letzte Tage auslassen", anteil="Anteil je Seite", mass="Messgröße", ab="Handelszeit ab",
          sigma="Absturz ab (Schwankungen)", halten="Haltedauer (Tage)", filter="Marktfilter",
          ein="Einstieg ab Zins p. a.", aus="Ausstieg unter Zins p. a.",
          plaetze="Höchstens Coins", wer="Welche Konten", vergleich="Üblich = Schnitt über (Tage)", schnitt="S&P-Durchschnitt (Tage)", vix="Angst-Grenze (VIX/VIX3M)",
          trend="Eigener Trend (Tage)", coins="Coins", vorschau="Vorhersage (Tage)", gedaechtnis="Gedächtnis (Tage)", strenge="Vorsicht beim Lernen")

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
    Worker("absturz", "Theo", "Crash-Käufer",
           "Bei Panik verkaufen viele auf einmal, auch weil Hebel-Positionen zwangsweise geschlossen werden. "
           "Theo kauft dann und verkauft wenige Tage später.",
           _LIU, 8, 0, dip,
           dict(tage=[2, 3, 5], sigma=[2, 2.5, 3], halten=[1, 3, 5], filter=["ohne", "coin", "btc"]), _L, scaled=False, urgent=True),
    Worker("wallstreet", "Viktor", "Wall-Street-Beobachter",
           "Kryptokurse hängen an der Stimmung der großen Börsen. Viktor kauft Bitcoin und Ethereum nur, wenn der S&P 500 "
           "über seinem Durchschnitt liegt und die Angst (VIX) nicht akut ist.",
           _VIX, 24, 23, wall_street,
           dict(schnitt=[50, 100, 200], vix=[0.95, 1.0, 9.0], trend=[0, 30, 60], coins=["BTCUSDT", "BTCUSDT+ETHUSDT"]), _L),
    Worker("rotation", "Romy", "Rotations-Händlerin",
           "Mal läuft Bitcoin besser, mal laufen es einzelne Altcoins. Romy kauft, was gegen Bitcoin steigt, und "
           "verkauft leer, was gegen Bitcoin fällt.",
           _LIU, 24, 6, rotation,
           dict(tage=[10, 20, 30, 45, 60, 90], form=["kanal", "rendite"], neigung=[1, 0.5, 0], glatt=[3, 7, 14]), _L),
    Worker("momentum", "Kenji", "Momentum-Händler",
           "Die stärksten Coins der letzten Wochen bleiben oft noch eine Weile vorn, die schwächsten hinten. "
           "Kenji kauft die einen und verkauft die anderen leer.",
           _LIU, 24, 1, momentum,
           dict(tage=[14, 21, 30, 45, 60, 90], auslassen=[0, 1], anteil=[0.2, 0.35, 0.5], glatt=[3, 7, 14]), _L),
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
           "Adas Modell lernt jeden Monat neu, welche von 26 Merkmalen zuletzt gute von schlechten Coins getrennt haben, "
           "und stellt danach die Rangliste auf.",
           _LIU, 24, 7, machine,
           dict(vorschau=[3, 7, 14], gedaechtnis=[365, 730, 3000], strenge=[1], anteil=[0.2, 0.35], glatt=[3, 7, 14]), _L),
    Worker("neulinge", "Noah", "Neulings-Skeptiker",
           "Frisch gelistete Coins starten mit viel Werbung und verlieren danach oft. Noah setzt auf Bewährtes gegen Neues.",
           _LIU, 24, 5, newcomers,
           dict(tage=[120, 180, 270, 365], glatt=[5, 14]), _L),
    Worker("ruhe", "Carla", "Ruhepol",
           "Wilde Coins sind wie Lotterielose: beliebt und deshalb zu teuer. Carla kauft die ruhigen und verkauft die wilden leer.",
           _MAX, 24, 2, calm,
           dict(tage=[60, 90, 180], mass=["eigen", "spanne"], anteil=[0.2, 0.35, 0.5], glatt=[7, 14]), _L),
    Worker("umkehr", "Olga", "Käufer-Beobachterin",
           "Wer es eilig hat, kauft sofort zum Marktpreis. Sind das bei einem Coin wochenlang mehr als bei anderen, sammelt dort "
           "jemand ein. Olga geht mit.",
           _FLOW, 24, 4, buyers,
           dict(tage=[7, 14, 30, 60], anteil=[0.2, 0.35, 0.5], glatt=[3, 7, 14]), _L),
    Worker("uhrzeit", "Nils", "Uhrzeit-Händler",
           "Wenn New York handelt, ist das große Geld wach. Nils kauft Coins, die in diesen Stunden steigen. Was nachts "
           "passiert, ist ihm egal.",
           _HOUR, 24, 0, session,
           dict(ab=[12, 14, 16], tage=[14, 30, 60, 90], anteil=[0.2, 0.35], glatt=[3, 7]), _L),
]


def by_key(key: str) -> Worker:
    return next(w for w in TEAM if w.key == key)
