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


@pytest.fixture(autouse=True)
def eigener_ordner(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "ROOT", tmp_path)
    yield
    data._close()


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


def test_grundzins_kommt_aus_den_echten_zahlungen():
    """BNB hat bei Binance keinen Grundzins. Ohne Aufschlag ist die Zahlung dort null und nicht 0,01 %."""
    usual = np.array([1e-4, 1e-4, 3e-5, 0.0, 1e-4])
    assert data.base_interest(usual, 8) == 1e-4 and data.base_interest(usual / 2, 4) == 1e-4
    assert data.base_interest(np.array([0.0, 0.0, 1e-4, -2e-5]), 8) == 0 and data.base_interest(np.array([2e-5, 3e-5]), 8) == 1e-4
    ts = np.arange(8 * 60) * 60_000
    assert data.funding_from_premium(ts, np.full(len(ts), 1e-4), np.array([8 * HOUR]), 8, 0.0)[0] == pytest.approx(0)
    assert data.funding_from_premium(ts, np.full(len(ts), 9e-4), np.array([8 * HOUR]), 8, 0.0)[0] == pytest.approx(4e-4)


def test_coinliste_fuer_den_naechsten_monat(monkeypatch):
    days = np.arange(np.datetime64("2026-08-01"), np.datetime64("2026-12-01"))
    volume = np.tile([3.0, 2.0, 1.0], (len(days), 1))
    monkeypatch.setattr(universe, "load_daily", lambda until=None: (days, ["A", "B", "C"], volume, volume))
    u = universe.monthly_universe(2)
    assert max(u) == "2026-12" and u["2026-12"] == ["A", "B"]


def test_vorlaeufige_coinliste_wenn_nur_der_letzte_tag_fehlt(monkeypatch):
    """Am Monatsersten um 4 Uhr liegt der Vortag noch nicht im Archiv. Dann zählen die 29 Tage, die da sind."""
    def bis(ende):
        days = np.arange(np.datetime64("2026-08-01"), np.datetime64(ende) + np.timedelta64(1, "D"))
        volume = np.tile([3.0, 2.0, 1.0], (len(days), 1))
        volume[-10:, 2] = 0.5
        monkeypatch.setattr(universe, "load_daily", lambda until=None: (days, ["A", "B", "C"], volume, volume))
        return universe.monthly_universe(2)
    assert bis("2026-12-30")["2027-01"] == ["A", "B"]
    assert max(bis("2026-12-24")) == "2026-12"               # eine Woche zu wenig: noch keine Liste


@pytest.fixture
def archiv(tmp_path, monkeypatch):
    """Sechs Coins mit Monatsdateien bis November, danach nur einzelne Tage. Im Dezember zieht F an allen vorbei."""
    monkeypatch.setattr(data, "ROOT", tmp_path)
    monkeypatch.setattr(universe, "ROOT", tmp_path)
    monkeypatch.setattr(data, "SAMPLE_DAYS", 2)
    monkeypatch.setattr(data, "CANDIDATES", 3)
    coins = {f"{c}USDT": 10.0 * (i + 1) for i, c in enumerate("ABCDEF")}
    for s, v in coins.items():
        ts = np.arange(ms("2026-08-01"), ms("2026-12-01"), DAY)
        data._store(tmp_path / "1d" / f"{s}.npz", {"ts": ts, **{f: np.full(len(ts), 1.0) for f in ("open", "high", "low", "close", "tbuy")}, "qvol": np.full(len(ts), v)})
    asked, last = [], ["2026-12-31"]

    def answer(key):
        asked.append(key)
        s, day = key.split("/")[5], key[-14:-4]
        if "/1d/" not in key or day > last[0]:
            return None
        volume = {"AUSDT": 99.0, "FUSDT": 0.0}.get(s, coins[s])
        return np.array([[str(ms(day)), "1", "1", "1", "1", "5", "0", str(volume), "9", "1", "1", "0"]])
    monkeypatch.setattr(data, "_fetch_zip", answer)
    monkeypatch.setattr(data, "today", lambda: np.datetime64("2027-01-01"))
    return tmp_path, asked, last


def test_neue_coinliste_aus_tagesdateien(archiv):
    """Die Monatsdateien kommen erst Tage nach dem Monatsersten. Die neue Liste darf darauf nicht warten."""
    folder, asked, _ = archiv
    assert max(universe.monthly_universe(2)) == "2026-12"
    data.fill_ranking()
    assert universe.monthly_universe(2)["2027-01"] == ["AUSDT", "EUSDT"]
    assert universe.monthly_universe(2)["2026-12"] == ["FUSDT", "EUSDT"]
    assert len(asked) == len(set(asked)) == 6 * 2 + 3 * 29                # Stichtage für alle, der Rest nur für die Vorauswahl
    ts = lambda s: np.load(folder / "1d" / f"{s}.npz")["ts"]
    assert ts("AUSDT")[-1] == ms("2026-12-31") and len(ts("AUSDT")) == 153
    assert ts("BUSDT")[-1] == ms("2026-11-30")                             # Bruchstücke werden nicht gespeichert


def test_neue_coinliste_vor_dem_letzten_tag(archiv):
    folder, asked, last = archiv
    dead = np.arange(ms("2022-01-01"), ms("2022-05-13"), DAY)               # pleite seit 2022, mit geschlossener Lücke
    data._store(folder / "1d" / "LUNAUSDT.npz", {f: dead if f == "ts" else np.ones(len(dead)) for f in ("ts", "open", "high", "low", "close", "qvol", "tbuy")}, daily=True)
    last[0] = "2026-12-30"
    data.fill_ranking()
    assert universe.monthly_universe(2)["2027-01"] == ["AUSDT", "EUSDT"] and not any("LUNA" in k for k in asked)
    last[0], n = "2026-12-31", len(asked)                                   # nächster Lauf: der letzte Tag ist da
    data.fill_ranking()
    assert np.load(folder / "1d" / "AUSDT.npz")["ts"][-1] == ms("2026-12-31") and len(asked) > n


def test_keine_abfrage_wenn_die_monatsdateien_da_sind(archiv, monkeypatch):
    _, asked, _ = archiv
    monkeypatch.setattr(data, "today", lambda: np.datetime64("2026-12-22"))
    data.fill_ranking()
    assert not asked


def test_luecken_in_monatsdateien_werden_geschlossen(tmp_path, monkeypatch):
    """Ein fehlender Tag kommt aus der Tagesdatei. Eine lange Lücke ist echt: Der Coin war nicht handelbar."""
    monkeypatch.setattr(data, "ROOT", tmp_path)
    days = [d for d in range(60) if d not in (5, 6, *range(20, 45))]
    ts = ms("2022-02-01") + np.array(days) * DAY
    fields = ("open", "high", "low", "close", "qvol", "tbuy")
    data._store(tmp_path / "1d" / "A.npz", {"ts": ts, **{f: np.ones(len(ts)) for f in fields}})
    asked = []

    def answer(key):
        asked.append(key[-14:-4])
        return None if asked[-1] == "2022-02-07" else np.array([[str(ms(asked[-1])), "1", "1", "1", "2", "5", "0", "7", "9", "1", "1", "0"]])
    monkeypatch.setattr(data, "_fetch_zip", answer)
    assert data.fill_gaps("A", "1d") == 1 and sorted(asked) == ["2022-02-06", "2022-02-07"]
    z = np.load(tmp_path / "1d" / "A.npz")
    assert len(z["ts"]) == len(days) + 1 and z["qvol"][5] == 7 and z["close"][5] == 2
    assert data._have_until(tmp_path / "1d" / "A.npz") == "2022-03"


def test_was_im_paket_steht_wird_nie_wieder_geladen(tmp_path, monkeypatch):
    """Binance schreibt alte Dateien manchmal neu. Jeder Lauf beginnt auf einem frischen Rechner und hätte dann eine andere Vergangenheit."""
    days = np.delete(np.arange(41), [30, 31])                               # 1. April bis 11. Mai 2022: Lücke im Archiv, danach eingestellt
    fields = ("open", "high", "low", "close", "qvol", "tbuy")
    f = tmp_path / "1d" / "A.npz"
    data._store(f, {"ts": ms("2022-04-01") + days * DAY, **{k: np.ones(len(days)) for k in fields}})
    asked = []

    def answer(key):
        asked.append(key.rsplit("-1d-")[1][:-4])
        return np.array([[str(ms(asked[-1][:7]) + d * DAY), "1", "1", "1", "2", "5", "0", "7", "9", "1", "1", "0"] for d in range(31) if d != 5])
    monkeypatch.setattr(data, "_fetch_zip", answer)
    monkeypatch.setattr(data, "_listing", lambda *a, **k: [f"A-1d-{m}.zip" for m in ("2022-04", "2022-05", "2026-12")])
    (tmp_path / "frozen.txt").write_text("2026-11")
    data.fetch_klines("A", "1d")
    assert sorted(asked) == ["2026-12", "2026-12-06"]                       # nur der neue Monat und dessen eigene Lücke
    asked.clear()
    f.unlink()                                                              # ein Coin, der nicht im Paket ist, wird ganz geladen
    data.fetch_klines("A", "1d")
    assert {"2022-04", "2022-05", "2022-05-06", "2026-12", "2026-12-06"} <= set(asked)


def test_monatsdatei_ersetzt_auch_einen_voll_geladenen_monat(tmp_path):
    f = tmp_path / "a.npz"
    save(f, "2026-11-01", 30 * 24)
    data._store(f, {"ts": ms("2026-12-01") + np.arange(31 * 24) * HOUR, "x": np.zeros(31 * 24)}, daily=True)
    assert data._have_until(f) == "2026-11"                  # alle Tage da, aber nur geschätzt
    assert data._open_days(f, "2026-12-31") == [] and data._open_days(f, "2027-01-01") == ["2027-01-01"]
    save(f, "2026-12-01", 31 * 24)
    assert data._have_until(f) == "2026-12"


def test_letzter_tag_wartet_auf_jeden_coin(monkeypatch):
    """Das Archiv füllt sich Coin für Coin. Fehlt einer noch, gilt der Tag davor. Wer schon länger fehlt, ist eingestellt."""
    late = {"B": "2026-12-20", "C": "2026-12-05"}
    monkeypatch.setattr(data, "_exists", lambda key: key[-14:-4] <= late.get(key.split("/")[5], "2026-12-21"))
    monkeypatch.setattr(data, "today", lambda: np.datetime64("2026-12-22"))
    assert data.newest_day({"2026-12": ["A", "C", "D", "E"]}) == "2026-12-21"
    assert data.newest_day({"2026-12": ["A", "B", "C", "D", "E"]}) == "2026-12-20"


def test_taeglicher_lauf_stoppt_bei_falschen_daten(capsys):
    day = lambda total: {"meta": {"from": "2026-01-01", "hours": 336 * 24}, "team": {"equity": [total] + [0] * (336 * 24 - 1), "live": {"days": 2}}}
    hourly.check(day(hourly.KNOWN[1]))
    assert not capsys.readouterr().out
    hourly.check(day(hourly.KNOWN[1] + 24))
    assert "HINWEIS" in capsys.readouterr().out                             # kleine Abweichung: Seite erneuern, aber nicht verschweigen
    with pytest.raises(SystemExit):
        hourly.check(day(100_000))
