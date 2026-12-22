"""Strategien der Figuren: marktneutral wo versprochen, und nie ein Blick in die Zukunft."""
import pickle

import numpy as np
import pytest

from office_market import make_panel, scramble_after
from quantoffice import signals as sg
from quantoffice.panel import Takt
from quantoffice.workers import TEAM, by_key, three_votes, variants


def quick_params(w):
    """Erste und letzte Variante aus dem Trainingsraster, damit alle Zweige drankommen."""
    v = variants(w)
    return [v[0], v[-1]]


# ---------- Bausteine ----------
def test_long_short_hat_gleiches_risiko_und_keine_bitcoin_richtung():
    t = Takt(make_panel(days=90, n=12, btc=True), 24, 0)
    v, b = sg.coin_vol(t), sg.beta_to_btc(t)
    W = sg.long_short(sg.change(t, 20), t, 0.25, hedged=False)
    k = -1
    risk = np.abs(W[k]) * v[k]
    assert (W[k] > 0).sum() == 3 and (W[k] < 0).sum() == 3
    assert np.allclose(risk[W[k] != 0], risk[W[k] != 0][0])
    H = sg.long_short(sg.change(t, 20), t, 0.25, hedged=True)
    beta = b[k].copy()
    beta[0] = 1
    assert abs((H[k] * beta).sum()) < 1e-9


def test_unter_acht_coins_wird_nicht_gegeneinander_gehandelt():
    t = Takt(make_panel(days=60, n=6, btc=True), 24, 0)
    assert (sg.long_short(sg.change(t, 20), t, 0.25) == 0).all()


def test_kanal_steigt_am_hoch_ein_und_an_der_mitte_aus():
    p = make_panel(days=60, n=1)
    weg = np.concatenate([np.full(30, 100.0), np.linspace(101, 130, 15), np.linspace(128, 100, 15)])
    for f in ("open", "high", "low", "close"):
        getattr(p, f)[:] = np.repeat(weg, 24)[:, None]
    t = Takt(p, 24, 0)
    s = sg.channel_state(t.close, 10, long_only=True)[:, 0]
    assert s[29] == 0 or s[29] == 1            # flacher Markt: gleiches Hoch zählt als Hoch
    assert (s[33:46] == 1).all()               # Anstieg: dabei
    assert s[-1] == 0                          # nach dem Absturz: draußen


# ---------- jede Figur ----------
@pytest.mark.parametrize("w", TEAM, ids=[w.key for w in TEAM])
def test_keine_figur_kennt_die_zukunft(w):
    before = {"ki": 420, "ruhe": 240}.get(w.key, 160)       # so viele Tage Historie braucht die langsamste Variante
    days, cut = before + 40, before * 24
    a = make_panel(days=days, n=12, seed=3, btc=True, crowd=True)
    b = scramble_after(make_panel(days=days, n=12, seed=3, btc=True, crowd=True), cut, price_known=True)
    ta, tb = Takt(a, w.step, w.offset), Takt(b, w.step, w.offset)
    k = int(np.searchsorted(ta.t, cut, side="right")) - 1
    for params in quick_params(w):
        Wa, Wb = w.targets(ta, **params), w.targets(tb, **params)
        assert Wa.shape == (len(ta), 12)
        assert np.isfinite(Wa).all()
        assert np.allclose(Wa[:k + 1], Wb[:k + 1], atol=1e-7), params
        assert not np.allclose(Wa[k + 1:], Wb[k + 1:]), "Störung hatte keinen Effekt, Test ist blind"


@pytest.mark.parametrize("w", TEAM, ids=[w.key for w in TEAM])
def test_nur_handelbare_coins(w):
    days = 100 if w.key != "ki" else 420
    p = make_panel(days=days, n=12, seed=4, btc=True, crowd=True)
    p.member[:, 5] = False
    p.member[days * 12:, 7] = False
    t = Takt(p, w.step, w.offset)
    for params in quick_params(w):
        W = w.targets(t, **params)
        assert (W[:, 5] == 0).all()
        assert (W[~t.tradable] == 0).all()


def test_viktor_ist_voll_dabei_wenn_alle_stimmen_einig_sind():
    w = by_key("wallstreet")
    t = Takt(make_panel(days=200, n=12, seed=3, btc=True), w.step, w.offset)
    cols, *yes = three_votes(t, 50, 30, 14)
    s = (w.fn(t, schnitt=50, trend=30, tage=14) * sg.coin_vol(t))[120:, cols[0]] * 2
    up, good, keen = (v[120:, 0] for v in yes)
    assert np.allclose(s[up & good & keen], 1) and np.allclose(s[~up & ~good & ~keen], -1)
    assert np.allclose(s[up & ~good & ~keen], 0) and len({round(x, 2) for x in s}) >= 4


def test_stillstehender_markt_wird_nicht_gehandelt():
    p = make_panel(days=60, n=12, seed=3, btc=True)
    p.qvol[50 * 24:, 4] = 0
    t = Takt(p, 24, 0)
    assert t.tradable[50, 4] and not t.tradable[51:, 4].any()


@pytest.mark.parametrize("w", TEAM, ids=[w.key for w in TEAM])
def test_figur_laesst_sich_an_andere_prozesse_schicken(w):
    assert pickle.loads(pickle.dumps(w)).key == w.key          # pipeline.run trainiert in mehreren Prozessen


def test_jede_figur_ist_vollstaendig_beschrieben():
    assert len({w.key for w in TEAM}) == len(TEAM) and len({w.name for w in TEAM}) == len(TEAM)
    for w in TEAM:
        assert w.job and w.idea and w.source and len(variants(w)) >= 4
        assert by_key(w.key) is w
