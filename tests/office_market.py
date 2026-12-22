"""Künstlicher Markt für die Tests des Quant-Büros."""
import numpy as np

from quantoffice.panel import CROWD, Panel


def make_panel(days=120, n=6, seed=0, dead_after=None, btc=False, crowd=False, young=0):
    """Stündliche Kerzen, Funding alle 8 Stunden, auf Wunsch mit Bitcoin als erstem Coin."""
    rng = np.random.default_rng(seed)
    T = days * 24
    r = rng.normal(0, 0.006, (T, n))
    if btc:                                         # gemeinsamer Marktfaktor, damit Beta etwas bedeutet
        r[:, 1:] = 0.8 * r[:, [0]] * rng.uniform(0.5, 1.8, n - 1) + 0.7 * r[:, 1:]
        r[5::24] += 0.0015                          # eine verlässlich gute Stunde am Tag
    close = 100 * np.exp(np.cumsum(r, 0))
    open_ = np.vstack([np.full((1, n), 100.0), close[:-1]])
    high = np.maximum(open_, close) * 1.002
    low = np.minimum(open_, close) * 0.998
    qvol = rng.uniform(1e7, 5e7, (T, n)) * np.repeat(rng.lognormal(0, 0.6, (days, n)), 24, axis=0)
    tbuy = qvol * rng.uniform(0.4, 0.6, (T, n))
    fund = np.zeros((T, n))
    fund[::8] = rng.uniform(-1e-4, 4e-4, n) + rng.normal(0, 1e-4, (len(range(0, T, 8)), n))
    if dead_after is not None:
        for a in (open_, high, low, close):
            a[dead_after:, 0] = np.nan
        qvol[dead_after:, 0] = tbuy[dead_after:, 0] = fund[dead_after:, 0] = 0
    for j in range(n - young, n):                   # erst 80 Tage vor Schluss gelistet
        for a in (open_, high, low, close):
            a[:(days - 80) * 24, j] = np.nan
        qvol[:(days - 80) * 24, j] = tbuy[:(days - 80) * 24, j] = fund[:(days - 80) * 24, j] = 0
    hours = np.datetime64("2022-01-01T00", "h") + np.arange(T)
    member = np.ones((T, n), dtype=bool)
    syms = [f"C{i}USDT" for i in range(n)]
    if btc:
        syms[0] = "BTCUSDT"
    stimmung = {f: np.exp(np.cumsum(rng.normal(0, 0.02, (T, n)), 0)) for f in CROWD} if crowd else None
    spot = np.vstack([open_, close[-1:]]) * (1 + rng.normal(0, 1e-4, (T + 1, n)))
    tage = np.arange(np.datetime64("2021-01-01"), np.datetime64("2022-01-01") + np.timedelta64(days, "D"))
    macro = {"SPX": (tage, 4000 * np.exp(np.cumsum(rng.normal(3e-4, 0.01, len(tage))))),
             "VIX": (tage, rng.uniform(15, 25, len(tage))), "VIX3M": (tage, rng.uniform(18, 28, len(tage)))}
    return Panel(hours, syms, open_, high, low, close, qvol, tbuy, fund, member, stimmung, spot, member.copy(), macro)


def scramble_after(p, cut, price_known=False, seed=9):
    """Alles ab Stunde `cut` verfälschen. Wer davon etwas merkt, hat in die Zukunft geschaut.

    price_known: Der Kurs genau zum Zeitpunkt `cut` bleibt echt. Zu ihm wird gerade gehandelt."""
    rng = np.random.default_rng(seed)
    for f in ("open", "high", "low", "close", "qvol", "tbuy", "fund"):
        x = getattr(p, f)
        # die Funding-Rate, die um Punkt T_k fällig ist, steht um T_k schon fest
        ab = cut + (f == "fund" or (f == "open" and price_known))
        x[ab:] = x[ab:] * rng.uniform(-1 if f == "fund" else 0.5, 1.5, x[ab:].shape)
    ab = cut + price_known
    p.spot[ab:] *= rng.uniform(0.5, 1.5, p.spot[ab:].shape)
    for days, close in (p.macro or {}).values():       # der Handelstag, der gerade läuft, ist noch nicht vorbei
        neu = days.astype("datetime64[h]") + np.timedelta64(23, "h") > p.hours[0] + np.timedelta64(cut, "h")
        close[neu] *= rng.uniform(0.8, 1.2, neu.sum())
    for x in (p.crowd or {}).values():
        x[cut - 1:] *= rng.uniform(0.5, 1.5, x[cut - 1:].shape)     # auch die letzte Stunde ist noch unbekannt
    return p
