"""Die Rechenmaschine des Quant-Büros: Rendite, Kosten, Funding, Umschichtung."""
import numpy as np
import pytest

from quantoffice.engine import deflated_sharpe, sharpe, simulate, stats


def arr(*rows):
    return np.array(rows, dtype=float)


def zeros_like(a):
    return np.zeros_like(a)


def test_long_verdient_die_rendite_ohne_kosten():
    ret = np.full((5, 1), 0.01)
    r = simulate(np.ones((5, 1)), ret, zeros_like(ret), zeros_like(ret))
    assert np.allclose(r.net, 0.01)
    assert np.isclose(np.prod(1 + r.net), 1.01 ** 5)


def test_short_verdient_bei_fallenden_kursen():
    ret = arr([-0.02], [0.03])
    r = simulate(-np.ones((2, 1)), ret, zeros_like(ret), zeros_like(ret))
    assert np.allclose(r.net, [0.02, -0.03])


def test_einstieg_kostet_genau_einmal_wenn_sich_nichts_bewegt():
    ret = np.zeros((4, 1))
    r = simulate(np.full((4, 1), 0.5), ret, ret, np.full((4, 1), 0.001))
    # Rest unter 1e-6: Nach der Gebühr ist das Konto kleiner, dieselbe Position wiegt minimal mehr
    assert np.allclose(r.cost, [0.0005, 0, 0, 0], atol=1e-6)
    assert np.allclose(r.net, [-0.0005, 0, 0, 0], atol=1e-6)


def test_drehen_von_long_auf_short_kostet_doppelt():
    ret = np.zeros((2, 1))
    r = simulate(arr([1.0], [-1.0]), ret, ret, np.full((2, 1), 0.001))
    assert np.allclose(r.turnover, [1.0, 1.0 + 1 / 0.999])
    assert np.allclose(r.cost, r.turnover * 0.001)


def test_umschichtung_rechnet_mit_dem_weitergelaufenen_gewicht():
    # 50 % in A und B. A steigt 20 %, B bleibt: Konto +10 %, A wiegt danach 0.6/1.1
    ret = arr([0.2, 0.0], [0.0, 0.0])
    r = simulate(np.full((2, 2), 0.5), ret, zeros_like(ret), zeros_like(ret))
    drift_a, drift_b = 0.6 / 1.1, 0.5 / 1.1
    assert np.isclose(r.turnover[1], abs(0.5 - drift_a) + abs(0.5 - drift_b))


def test_long_zahlt_positives_funding_und_short_bekommt_es():
    ret = np.zeros((1, 1))
    fund = np.full((1, 1), 0.0003)
    lang = simulate(np.ones((1, 1)), ret, fund, zeros_like(ret))
    kurz = simulate(-np.ones((1, 1)), ret, fund, zeros_like(ret))
    assert np.isclose(lang.net[0], -0.0003) and np.isclose(lang.funding[0], -0.0003)
    assert np.isclose(kurz.net[0], 0.0003)


def test_band_ueberspringt_kleine_umschichtungen():
    ret = np.zeros((3, 1))
    ziel = arr([1.0], [1.05], [1.30])
    r = simulate(ziel, ret, ret, ret, band=0.1)
    assert np.allclose(r.held[:, 0], [1.0, 1.0, 1.30])
    assert np.allclose(r.turnover, [1.0, 0.0, 0.30])


def test_ausstieg_wird_trotz_band_immer_ausgefuehrt():
    ret = np.zeros((2, 1))
    r = simulate(arr([0.05], [0.0]), ret, ret, ret, band=0.1)
    assert r.held[1, 0] == 0.0


def test_neuer_einstieg_wird_trotz_band_ausgefuehrt():
    ret = np.zeros((2, 1))
    r = simulate(arr([0.0], [0.05]), ret, ret, ret, band=0.1)
    assert r.held[1, 0] == 0.05


def test_stapel_liefert_dasselbe_wie_einzeln():
    rng = np.random.default_rng(0)
    W = rng.normal(0, 0.3, (4, 50, 6))
    ret, fund = rng.normal(0, 0.03, (50, 6)), rng.normal(0, 1e-4, (50, 6))
    cost = np.full((50, 6), 0.0008)
    alle = simulate(W, ret, fund, cost, band=0.05)
    for p in range(4):
        einzeln = simulate(W[p], ret, fund, cost, band=0.05)
        assert np.allclose(alle.net[p], einzeln.net)
        assert np.allclose(alle.held[p], einzeln.held)


def test_kosten_machen_es_immer_schlechter():
    rng = np.random.default_rng(1)
    W, ret = rng.normal(0, 0.3, (80, 5)), rng.normal(0, 0.03, (80, 5))
    frei = simulate(W, ret, zeros_like(ret), zeros_like(ret))
    teuer = simulate(W, ret, zeros_like(ret), np.full_like(ret, 0.001))
    assert teuer.net.sum() < frei.net.sum()


def test_pleite_bleibt_pleite():
    ret = arr([-0.6], [0.5])
    r = simulate(np.full((2, 1), 2.0), ret, zeros_like(ret), zeros_like(ret))
    assert r.net[0] == -1.0 and r.net[1] == 0.0


def test_sharpe_und_kennzahlen():
    taeglich = np.array([0.01, -0.005] * 100)
    assert np.isclose(sharpe(taeglich), taeglich.mean() / taeglich.std() * np.sqrt(365))
    s = stats(np.array([0.10, -0.50, 0.20]))
    assert np.isclose(s["max_dd"], -0.50)
    assert np.isclose(s["total"], 1.1 * 0.5 * 1.2 - 1)


def test_sharpe_ohne_bewegung_ist_null():
    assert sharpe(np.zeros(50)) == 0.0


def test_deflated_sharpe_straft_vieles_probieren():
    rng = np.random.default_rng(3)
    r = rng.normal(0.0008, 0.01, 730)
    einer, viele = deflated_sharpe(r, [0.0]), deflated_sharpe(r, rng.normal(0, 0.8, 200))
    assert 0 <= viele < einer <= 1


@pytest.mark.parametrize("seed", range(3))
def test_zufall_besteht_den_test_nicht(seed):
    """Bestes von 200 Zufallssystemen sieht gut aus, der Test entlarvt es."""
    rng = np.random.default_rng(seed)
    R = rng.normal(0, 0.01, (200, 730))
    srs = np.array([sharpe(x) for x in R])
    bester = R[srs.argmax()]
    assert srs.max() > 1.0
    assert deflated_sharpe(bester, srs) < 0.95
