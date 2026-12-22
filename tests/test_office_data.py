"""Tägliches Nachladen: angefangene Monate, Funding nach Formel, Coin-Liste für den nächsten Monat."""
import numpy as np
import pytest

from quantoffice import data, hourly, universe

HOUR = data.HOUR
DAY = 24 * HOUR


def ms(day):
    return int(np.datetime64(day, "ms").astype(int))


def save(path, first, hours, value=1.0):
    data._store(path, {"ts": ms(first) + np.arange(hours) * HOUR, "x": np.full(hours, value)})


def test_angefangener_monat_zaehlt_nicht_als_geladen(tmp_path):
    f = tmp_path / "a.npz"
    save(f, "2026-11-01", 30 * 24)
    assert data._have_until(f) == "2026-11"
    save(f, "2026-12-01", 5 * 24)
    assert data._have_until(f) == "2026-11"
    assert data._open_days(f, "2026-12-07") == ["2026-12-06", "2026-12-07"]
    assert data._open_days(f, "2026-12-07", lead=1) == ["2026-12-05", "2026-12-06", "2026-12-07"]
    save(f, "2026-12-06", 26 * 24)
    assert data._have_until(f) == "2026-12"
    assert data._open_days(tmp_path / "fehlt.npz", "2026-12-07") == []
    assert data._open_days(f, "2028-12-07") == []            # seit zwei Jahren nichts Neues: eingestellt


def test_monatsdatei_ersetzt_die_geschaetzten_werte(tmp_path):
    f = tmp_path / "a.npz"
    save(f, "2026-12-01", 48, value=1.0)
    save(f, "2026-12-01", 24, value=2.0)
    z = np.load(f)
    assert len(z["ts"]) == 48 and (z["x"][:24] == 2).all() and (z["x"][24:] == 1).all()


def test_funding_nach_formel():
    ts = np.arange(16 * 60) * 60_000
    rate = lambda p, hours=8: data.funding_from_premium(ts, np.full(len(ts), p), np.array([hours * HOUR]), hours)[0]
    assert rate(0.0) == pytest.approx(1e-4)                  # ohne Aufschlag bleibt der Zins
    assert rate(3e-3) == pytest.approx(3e-3 - 5e-4)
    assert rate(-3e-3) == pytest.approx(-3e-3 + 5e-4)
    assert rate(0.0, 4) == pytest.approx(5e-5)               # halbe Zeit, halber Zins
    assert np.isnan(data.funding_from_premium(ts, np.zeros(len(ts)), np.array([40 * HOUR]), 8)[0])


def test_funding_kennt_nur_minuten_vor_der_zahlung():
    ts, x = np.arange(16 * 60) * 60_000, np.zeros(16 * 60)
    x[8 * 60:] = 1.0
    assert data.funding_from_premium(ts, x, np.array([8 * HOUR]), 8)[0] == pytest.approx(1e-4)


def test_coinliste_fuer_den_naechsten_monat(monkeypatch):
    days = np.arange(np.datetime64("2026-08-01"), np.datetime64("2026-12-01"))
    volume = np.tile([3.0, 2.0, 1.0], (len(days), 1))
    monkeypatch.setattr(universe, "load_daily", lambda until=None: (days, ["A", "B", "C"], volume, volume))
    u = universe.monthly_universe(2)
    assert max(u) == "2026-12" and u["2026-12"] == ["A", "B"]


def test_taeglicher_lauf_stoppt_bei_falschen_daten():
    day = lambda total: {"meta": {"from": "2026-01-01", "hours": 336 * 24}, "team": {"equity": [total] + [0] * (336 * 24 - 1), "live": {"days": 2}}}
    hourly.check(day(hourly.KNOWN[1]))
    with pytest.raises(SystemExit):
        hourly.check(day(100_000))
