"""Datenmatrix und Entscheidungstakt: nichts darf aus der Zukunft kommen."""
import numpy as np
import pytest

from quantoffice import universe
from quantoffice.panel import Takt

from office_market import make_panel, scramble_after


def test_rendite_laeuft_von_eroeffnung_zu_eroeffnung():
    p = make_panel()
    t = Takt(p, step=24)
    assert np.allclose(t.ret[3], p.open[96] / p.open[72] - 1)


def test_letzter_schritt_endet_am_letzten_schlusskurs():
    p = make_panel(days=10)
    t = Takt(p, step=24)
    assert np.allclose(t.ret[-1], p.close[-1] / p.open[216] - 1)


def test_funding_zaehlt_nur_was_waehrend_des_haltens_faellig_wird():
    p = make_panel()
    t = Takt(p, step=24)
    # gehalten ab Stunde 24: fällig um 32, 40 und 48 Uhr, NICHT das Funding von Stunde 24 selbst
    assert np.allclose(t.fund[1], p.fund[32] + p.fund[40] + p.fund[48])


def test_schlusskurs_im_takt_ist_der_letzte_vor_der_entscheidung():
    p = make_panel()
    t = Takt(p, step=24, offset=5)
    assert t.t[0] == 5
    assert np.allclose(t.close[2], p.close[5 + 48 - 1])


def test_delisting_beendet_die_position_zum_letzten_kurs():
    p = make_panel(days=30, dead_after=250)       # stirbt mitten am 11. Tag
    t = Takt(p, step=24)
    assert np.isclose(t.ret[10, 0], p.close[249, 0] / p.open[240, 0] - 1)
    assert (t.ret[11:, 0] == 0).all()
    assert not t.tradable[11:, 0].any() and t.tradable[10, 0]


@pytest.mark.parametrize("step,offset", [(24, 0), (24, 7), (8, 0), (4, 2)])
def test_nichts_im_takt_kennt_die_zukunft(step, offset):
    cut = 60 * 24
    a, b = make_panel(seed=1), scramble_after(make_panel(seed=1), cut)
    ta, tb = Takt(a, step, offset), Takt(b, step, offset)
    k = int(np.searchsorted(ta.t, cut, side="right")) - 1      # letzte Entscheidung bis zum Schnitt
    for name in ("close", "high", "low", "qvol", "tbuy", "funding_seen", "cost"):
        assert np.allclose(getattr(ta, name)[:k + 1], getattr(tb, name)[:k + 1], equal_nan=True), name


def test_universum_kennt_die_zukunft_nicht(monkeypatch):
    days = np.arange("2022-01-01", "2022-07-01", dtype="datetime64[D]")
    rng = np.random.default_rng(0)
    syms = [f"C{i}USDT" for i in range(8)]
    vol = rng.uniform(1, 2, (len(days), 8)) * np.arange(1, 9)
    close = np.ones_like(vol)
    monkeypatch.setattr(universe, "load_daily", lambda until=None: (days, syms, close, vol))
    vorher = universe.monthly_universe(3)
    vol2 = vol.copy()
    vol2[days >= np.datetime64("2022-05-01")] = rng.uniform(1, 99, vol2[days >= np.datetime64("2022-05-01")].shape)
    monkeypatch.setattr(universe, "load_daily", lambda until=None: (days, syms, close, vol2))
    nachher = universe.monthly_universe(3)
    assert vorher["2022-05"] == nachher["2022-05"]
    assert set(vorher["2022-05"]) == {"C7USDT", "C6USDT", "C5USDT"}
    assert vorher["2022-04"] == nachher["2022-04"]
    assert "2022-02" not in vorher                 # zu wenig Historie


def test_aktien_und_stablecoins_sind_draussen():
    assert universe.is_crypto("BTCUSDT") and universe.is_crypto("1000PEPEUSDT")
    for s in ("USDCUSDT", "NVDAUSDT", "XAUUSDT", "BTCDOMUSDT", "PAXGUSDT", "SPYUSDT"):
        assert not universe.is_crypto(s)
