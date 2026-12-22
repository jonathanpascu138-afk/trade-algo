"""Live-Stunden und gepackte Historie, ohne Netz."""
from pathlib import Path

import numpy as np
import pytest

from quantoffice import data, live, pack, panel, universe

W = live.OVERLAP


def market(hours, seed=1, price=100.0):
    r = np.random.default_rng(seed).normal(0, 0.01, hours)
    close = price * np.exp(np.cumsum(r))
    o = np.concatenate([[price], close[:-1]])
    return np.stack([o, np.maximum(o, close) * 1.002, np.minimum(o, close) * 0.998, close, np.full(hours, 1e6), np.full(hours, 5e5)], 1)


def test_bruecke_folgt_dem_kassamarkt():
    spot = market(W + 10)
    perp = spot * [1000, 1000, 1000, 1000, 4, 4.8]               # wie 1000PEPE: tausendfacher Kurs, mehr Umsatz
    out = live.bridge(perp[:W], spot, 10)
    assert np.allclose(out[:, :4], perp[W:, :4])
    assert np.allclose(out[:, 4], 4e6) and np.allclose(out[:, 5], 2.4e6)


def test_bruecke_ueber_stunden_ohne_handel():
    spot = market(W + 4)
    spot[W + 1] = np.nan
    out = live.bridge(spot[:W].copy(), spot, 4)
    assert np.allclose(out[1, :4], out[0, 3]) and out[1, 4] == 0 and np.isfinite(out).all()


def test_fremder_oder_kaputter_markt_wird_nicht_benutzt():
    spot = market(W + 5)
    assert live.bridge(market(W, seed=2), spot, 5) is None       # gleicher Name, anderer Coin
    stale = spot.copy()
    stale[-1] = np.nan                                           # keine Kurse mehr
    assert live.bridge(spot[:W], stale, 5) is None


def test_namen_am_kassamarkt():
    assert [live.spot_name(s) for s in ("1000PEPEUSDT", "BTCUSDT", "1000000MOGUSDT")] == ["PEPEUSDT", "BTCUSDT", "MOGUSDT"]


@pytest.fixture
def matrix(tmp_path, monkeypatch):
    """Zehn Tage Archiv mit zwei Coins, B hat keinen Kassamarkt."""
    monkeypatch.setattr(live, "DIR", tmp_path)
    T, first = 240, int(np.datetime64("2026-12-01T00", "h").astype(int))
    m = market(T + 30)
    for i, f in enumerate(("open", "high", "low", "close", "qvol", "tbuy")):
        np.save(tmp_path / f"{f}.npy", np.repeat(m[:T, [i]], 2, 1).astype(np.float32))
    for f in ("fund", *(f"crowd_{c}" for c in panel.CROWD)):
        np.save(tmp_path / f"{f}.npy", np.arange(T * 2, dtype=np.float32).reshape(T, 2))
    for f in ("member", "large"):
        np.save(tmp_path / f"{f}.npy", np.ones((T, 2), dtype=bool))
    np.save(tmp_path / "spot.npy", np.ones((T + 1, 2), dtype=np.float32))
    np.save(tmp_path / "hours.npy", np.datetime64("2026-12-01T00", "h") + np.arange(T))
    (tmp_path / "syms.txt").write_text("BTCUSDT\nBUSDT")
    monkeypatch.setattr(live, "candles", lambda s, a, b: m[a - first:b - first].copy() if s == "BTCUSDT" else None)
    return tmp_path, first, m


def test_anhaengen_fuellt_den_tag_auf(matrix):
    folder, first, m = matrix
    got = live.append(now=first + 253)
    a = {f.stem: np.load(f) for f in folder.glob("*.npy")}
    assert got == {"hours": 13, "coins": 1, "missing": ["B"]} and a["end"].tolist() == [253, 240]
    assert all(len(a[f]) == 264 for f in ("open", "close", "fund", "member", "crowd_oi", "hours")) and len(a["spot"]) == 265
    assert np.allclose(a["close"][240:253, 0], m[240:253, 3], rtol=1e-5)
    assert np.allclose(a["open"][253:], a["close"][252])                            # Rest des Tages: Kurs steht
    assert np.allclose(a["close"][240:, 1], m[239, 3], rtol=1e-5)                   # ohne Kassamarkt: letzter Kurs
    assert np.allclose(a["fund"][240:253], a["fund"][216:229]) and not a["fund"][253:].any()
    assert (a["crowd_oi"][240:] == a["crowd_oi"][239]).all()


def test_am_monatsersten_gilt_die_neue_coinliste(matrix, monkeypatch):
    folder, first, _ = matrix
    hours = np.datetime64("2026-12-22T00", "h") + np.arange(240)                  # Archiv endet am 31. Dezember
    np.save(folder / "hours.npy", hours)
    start = int(hours[0].astype(int))
    monkeypatch.setattr(live, "candles", lambda s, a, b: market(b - a) if s == "BTCUSDT" else None)
    monkeypatch.setattr(live, "SAME", 99)
    monkeypatch.setattr(live, "monthly_universe", lambda: {"2026-12": ["BTCUSDT", "BUSDT"], "2027-01": ["BUSDT"]})
    got = live.append(now=start + 245)
    member, large = np.load(folder / "member.npy"), np.load(folder / "large.npy")
    assert member[:240].all() and not member[240:, 0].any() and member[240:, 1].all() and (large == member).all()
    assert got["missing"] == ["B"] and got["coins"] == 0


def test_ohne_neue_stunde_passiert_nichts(matrix):
    folder, first, _ = matrix
    assert live.append(now=first + 240)["hours"] == 0
    assert len(np.load(folder / "close.npy")) == 240


def test_nur_fertige_kerzen(monkeypatch):
    asked = {}

    def answer(path, **kw):
        asked.update(kw)
        return [[h * live.HOUR, "1", "2", "0.5", "1.5", "9", 0, "10", 5, "1", "6"] for h in range(100, 103)]
    monkeypatch.setattr(live, "_json", answer)
    out = live.candles("X", 100, 103)
    assert asked["endTime"] == 103 * live.HOUR - 1 and out.tolist() == [[1, 2, 0.5, 1.5, 10, 6]] * 3


def test_kurzer_aussetzer_wird_wiederholt(monkeypatch):
    class Answer:
        def __init__(self, code):
            self.status_code = code

        def json(self):
            return {"serverTime": 7}
    codes = [503, 429, 200]
    monkeypatch.setattr(live, "_session", lambda: type("S", (), {"get": lambda self, *a, **k: Answer(codes.pop(0))})())
    monkeypatch.setattr(live.time, "sleep", lambda s: None)
    assert live._json("time") == {"serverTime": 7} and not codes
    codes += [400]
    assert live._json("klines") is None                          # dieses Paar gibt es nicht


def test_historie_packen_und_entpacken(tmp_path, monkeypatch):
    raw, store = tmp_path / "raw", tmp_path / "store"
    monkeypatch.setattr(pack, "ROOT", raw)
    monkeypatch.setattr(pack, "STORE", store)
    for k in pack.KINDS:
        (raw / k).mkdir(parents=True)
    store.mkdir()
    m, ts = np.round(market(48, price=0.0123), 7), np.datetime64("2026-11-30", "ms").astype(int) + np.arange(48) * pack.HOUR
    np.savez(raw / "1h" / "A.npz", ts=ts, **dict(zip(("open", "high", "low", "close", "qvol", "tbuy"), m.T)))
    end = int(np.datetime64("2026-12-01").astype(int))
    assert pack._pack_part(("1h", 0, [raw / "1h" / "A.npz"], end)) > 0
    monkeypatch.setattr(pack, "ROOT", tmp_path / "neu")
    assert pack._unpack_part(store / "1h-0.xz") == 1
    z = np.load(tmp_path / "neu" / "1h" / "A.npz")
    assert len(z["ts"]) == 24                                    # nur der volle Monat davor
    assert all(np.allclose(z[f], m[:24, i], rtol=1e-12) for i, f in enumerate(pack.OHLC))
    assert np.allclose(z["qvol"], 1e6, rtol=1e-4) and np.allclose(z["tbuy"], 5e5, rtol=1e-4)


def test_paket_ist_vollstaendig_und_friert_die_vergangenheit_ein(tmp_path, monkeypatch):
    """Fehlt im Paket ein alter Tag, holt ihn jeder Lauf neu, und die Vergangenheit ändert sich mit dem Archiv."""
    raw, store, fresh = tmp_path / "raw", tmp_path / "store", tmp_path / "neu"
    need = {"A": ["2026-11-29", "2026-11-30"], "B": ["2026-11-30"]}
    monkeypatch.setattr(pack, "ROOT", raw)
    monkeypatch.setattr(pack, "STORE", store)
    monkeypatch.setattr(pack, "metric_days", lambda newest: need if newest == "2026-11-30" else {})
    for k in pack.KINDS:
        (raw / k).mkdir(parents=True)
    save = lambda s, days: np.savez(raw / "metrics" / f"{s}.npz", day=np.array(days), x=np.full((len(days), 24, 5), 1.5, np.float32))
    save("A", ["2026-11-29", "2026-11-30", "2026-12-01"])
    with pytest.raises(SystemExit, match="fehlen 1 "):
        pack.pack("2026-12-01")
    assert not store.exists()                                    # das alte Paket bleibt, wie es war
    save("B", ["2026-11-30"])
    pack.pack("2026-12-01")
    monkeypatch.setattr(pack, "ROOT", fresh)
    assert pack.unpack() and (fresh / "frozen.txt").read_text() == "2026-11"
    assert np.load(fresh / "metrics" / "A.npz")["day"].tolist() == need["A"]


def test_frischer_rechner_braucht_keine_alten_dateien(tmp_path, monkeypatch):
    """Das echte Paket muss für seine Monate alles enthalten, was der Lauf braucht."""
    store = Path(pack.__file__).parent / "history"
    for m in (pack, data, universe):
        monkeypatch.setattr(m, "ROOT", tmp_path)
    for f in (store / "1d-0.xz", *store.glob("metrics-*.xz")):
        pack._unpack_part(f)
    after = np.datetime64((store / "frozen.txt").read_text(), "M") + np.timedelta64(1, "M")
    assert len(data.metric_days()) > 200 and pack._missing(f"{after}-01") == 0
