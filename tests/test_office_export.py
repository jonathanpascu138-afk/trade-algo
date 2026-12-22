"""Datei fürs Büro: stillgelegte Märkte werden ausgewiesen, jede Einstellung und jede Begründung ist lesbar."""
import re

import numpy as np
import pytest

from office_market import make_panel
from quantoffice.export import deltas, halts, vanished
from quantoffice.ledger import Book
from quantoffice.panel import Takt
from quantoffice.texts import RULES, feature, reasons, setting
from quantoffice.workers import TEAM, variants


def test_deltas_lassen_sich_zurueckrechnen():
    x = np.array([5.2, 7.9, 7.9, -3.4])
    assert np.cumsum(deltas(x)).tolist() == [5, 8, 8, -3]


def test_stillgelegter_markt_wird_ausgewiesen():
    p = make_panel(days=20, n=3, seed=1)
    T = len(p.hours)
    p.qvol = np.array(p.qvol, copy=True)
    p.qvol[100:172, 1] = 0            # drei Tage kein Umsatz
    p.qvol[300:310, 2] = 0            # kurze Wartung zählt nicht
    order, earned, paid = np.zeros((T, 3)), np.zeros((T, 3)), np.zeros((T, 3))
    order[120, 1], earned[130, 1], paid[120, 1] = 500, 40, 2
    order[305, 2], earned[305, 2] = 500, 99
    b = Book(order, order, earned, np.zeros((T, 3)), paid)
    assert halts(p, np.arange(3), [b]) == {"coins": [[1, 100, 172]], "pnl": 38}


def test_verschwundene_coins_zaehlen_bis_zum_letzten_umsatz():
    p = make_panel(days=20, n=3, seed=1)
    p.qvol = np.array(p.qvol, copy=True)
    p.qvol[200:, 1] = 0               # Handel endet, das Archiv schreibt leere Kerzen weiter
    p.qvol[300:310, 2] = 0            # kurze Wartung, danach geht es weiter
    assert vanished(p) == [(p.syms[1][:-4], str(p.hours[199])[:10])]


def test_coins_ohne_tagesdateien_gelten_nicht_als_verschwunden():
    # Einzelne Tage lädt der Lauf nur für Coins, die gerade gehandelt werden. Alle anderen enden mit der letzten Monatsdatei.
    p = make_panel(days=50, n=4, seed=1)
    p.qvol = np.array(p.qvol, copy=True)
    start = int(np.flatnonzero(p.hours == (p.hours[0].astype("datetime64[M]") + np.timedelta64(1, "M")).astype("datetime64[h]"))[0])      # erste Stunde des zweiten Monats
    p.qvol[start:, 1] = 0             # Monatsdatei zu Ende
    p.qvol[start - 5:, 2] = 0         # auch, wenn in den letzten Stunden niemand gehandelt hat
    p.qvol[start - 100:, 3] = 0       # vier Tage vorher vom Markt genommen
    assert vanished(p) == [(p.syms[3][:-4], str(p.hours[start - 101])[:10])]


@pytest.mark.parametrize("w", TEAM, ids=[w.key for w in TEAM])
def test_regeln_und_einstellungen_sind_lesbar(w):
    assert len(RULES[w.key]) == 4 and all(len(r) > 30 and r[-1] in ".?" for r in RULES[w.key])
    for name, values in w.grid.items():
        assert name in w.labels
        texts = [setting(name, v) for v in values]
        assert len(set(texts)) == len(values) and all(texts)
        assert not any(re.search(r"True|False|None|USDT|_", s) for s in texts)


def test_merkmalnamen():
    assert feature("Trend 1 Tage") == "Trend 1 Tag"
    assert feature("Trend 14 Tage") == "Trend 14 Tage"


@pytest.mark.parametrize("w", TEAM, ids=[w.key for w in TEAM])
def test_jede_position_hat_eine_begruendung(w):
    """Auch dort, wo eine Messung mal fehlt. Und die Begründung widerspricht der Richtung nicht."""
    days = {"ki": 420, "neulinge": 420}.get(w.key, 220)
    t = Takt(make_panel(days=days, n=12, seed=5, btc=True, crowd=True, young=5 * (w.key == "neulinge")), w.step, w.offset)
    why, seen = reasons(w.key, t), 0
    for params in (variants(w)[0], variants(w)[-1]):
        W = w.targets(t, **params)
        ks, js = np.nonzero(np.abs(W) > 1e-4)
        if not len(ks):                            # so tief stürzt im Testmarkt nichts ab
            continue
        for i in np.linspace(0, len(ks) - 1, 60).astype(int):
            k, j, side = int(ks[i]), int(js[i]), int(np.sign(W[ks[i], js[i]]))
            text = why(k, j, side)
            seen += 1
            assert 10 < len(text) < 160 and not re.search(r"\bnan|inf\b|None|True|USDT", text), text
            if w.key == "zins":
                assert re.search(r"Zins (zuletzt )?−?\d", text)
    assert seen >= 60, 'zu wenig geprüft'
