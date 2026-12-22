"""Demo-Konto: richtige Größen, keine doppelten Orders, nie eine andere Adresse als die Demo."""
import json
from datetime import datetime, timedelta, timezone

import pytest
import requests

from quantoffice import broker

M = lambda mid, **k: {"mid": mid, "spread": 0.001, "open": True, "min": 0.01, "step": 0.01, "max": 1e6, **k}


def test_groesse_und_buendel_coins():
    orders, left = broker.plan({"BTCUSDT": [0.4, 50_000.0], "1000PEPEUSDT": [-0.2, 0.004]},
                               {"BTCUSD": M(50_000, min=0.0001, step=0.0001), "PEPEUSD": M(0.000004, min=1000, step=1000, max=1e12)}, {}, 1000)
    assert not left
    assert dict((e, g) for e, _, g in orders) == {"BTCUSD": 0.004, "PEPEUSD": -25_000_000}


def test_falscher_coin_kleiner_betrag_und_geschlossener_markt():
    coins = {"LITUSDT": [0.2, 1.5], "XUSDT": [0.2, 1.0], "SOLUSDT": [0.0001, 60.0], "ETHUSDT": [0.2, 1500.0]}
    orders, left = broker.plan(coins, {"LITUSD": M(0.029), "SOLUSD": M(60), "ETHUSD": M(1500, open=False)}, {"LITUSD": 5.0}, 1000)
    assert orders == [] and left == {"LITUSDT": "Kurs passt nicht", "XUSDT": "kein Markt", "SOLUSDT": "zu klein", "ETHUSD": "Markt zu"}


def test_band_abbau_zuerst_und_schliessen():
    coins = {"AUSDT": [0.2, 10.0], "BUSDT": [0.2, 10.0], "CUSDT": [0.2, 10.0]}
    held = {"AUSD": 9.5, "BUSD": 20.0, "DUSD": 3.0}
    orders, _ = broker.plan(coins, {e: M(10) for e in ("AUSD", "BUSD", "CUSD", "DUSD")}, held, 1000)
    assert orders == [("BUSD", 20.0, 10.0), ("DUSD", 3.0, 0.0), ("CUSD", 0.0, 10.0)]


def test_hebel_begrenzt():
    coins = {f"{c}USDT": [2.0, 10.0] for c in "ABC"}
    orders, _ = broker.plan(coins, {f"{c}USD": M(10) for c in "ABC"}, {}, 1000)
    assert sum(abs(g) * 10 for *_, g in orders) <= 1500


def test_teure_coins_nur_abbauen():
    coins = {f"{c}USDT": [w, 10.0] for c, w in {"A": 0.2, "B": 0.4, "C": 0.2, "D": -0.2}.items()}
    held = {"BUSD": 5.0, "CUSD": 40.0, "DUSD": 7.0, "EUSD": 2.0}
    orders, left = broker.plan(coins, {f"{c}USD": M(10, spread=0.05) for c in "ABCDE"}, held, 1000)
    assert orders == [("CUSD", 40.0, 10.0), ("DUSD", 7.0, 0.0), ("EUSD", 2.0, 0.0)]
    assert set(left) == {"AUSD", "BUSD", "DUSD"}


def test_nur_kaufen_erlaubt():
    m = M(10, long_only=True)
    orders, left = broker.plan({"AUSDT": [-0.2, 10.0], "BUSDT": [-0.2, 10.0], "CUSDT": [0.2, 10.0]}, {"AUSD": m, "BUSD": m, "CUSD": m}, {"BUSD": 3.0}, 1000)
    assert orders == [("BUSD", 3.0, 0.0), ("CUSD", 0.0, 10.0)] and set(left) == {"AUSD", "BUSD"}


class Bank:
    """Nachbau des Demo-Kontos ohne Gegenpositionen."""
    headers: dict

    def __init__(self, size=0.0, reject=False, down=False, long_only=False):
        self.long_only, self.no = long_only, False
        self.size, self.reject, self.down, self.headers, self.urls, self.posts = size, reject, down, {}, [], 0

    def request(self, method, url, timeout, params=None, json=None):
        path = url.removeprefix(broker.DEMO)
        self.urls.append(url)
        r = requests.Response()
        r.status_code, r.headers = 200, {"CST": "a", "X-SECURITY-TOKEN": "b"}
        rules = {"minDealSize": {"value": 0.01}, "minSizeIncrement": {"value": 0.01}, "maxDealSize": {"value": 1e6}}
        sol = {"instrument": {"epic": "SOLUSD"}, "dealingRules": rules, "snapshot": {"bid": 99.9, "offer": 100.1, "marketStatus": "TRADEABLE"}}
        body = {}
        if path == "/accounts":
            body = {"accounts": [{"preferred": True, "currency": "EUR", "balance": {"balance": 1000.0, "deposit": 1000.0, "profitLoss": 0.0}}]}
        elif path == "/accounts/preferences":
            body = {"hedgingMode": False}
        elif path == "/markets/EURUSD":
            body = {"snapshot": {"bid": 1.1, "offer": 1.1}}
        elif path == "/markets":
            body = {"marketDetails": [sol]} if params else {"markets": [{"epic": "SOLUSD", "instrumentType": "CRYPTOCURRENCIES"}, {"epic": "GOLD", "instrumentType": "COMMODITIES"}]}
        elif path.startswith("/confirms"):
            body = {"dealStatus": "REJECTED", "rejectReason": "RISK_CHECK"} if self.reject else {"dealStatus": "REJECTED", "rejectReason": "LONG_ONLY"} if self.no else {"dealStatus": "ACCEPTED"}
        elif method == "POST" and path == "/positions":
            self.posts += 1
            if self.down:
                raise requests.ConnectionError
            self.no = self.long_only and json["direction"] == "SELL"
            if not self.reject and not self.no:
                self.size += json["size"] * (1 if json["direction"] == "BUY" else -1)
            body = {"dealReference": "x"}
        elif method == "DELETE":
            self.size, self.no, body = 0.0, False, {"dealReference": "x"}
        elif path == "/history/activity":
            body = {"activities": [{"epic": "SOLUSD", "date": "2026-12-22T23:10:00.0", "dateUTC": "2026-12-22T22:10:00.0", "status": "ACCEPTED",
                                    "details": {"size": 2.2, "direction": "SELL", "level": 100.0}}, {"epic": "GOLD", "status": "ACCEPTED"},
                                   {"epic": "SOLUSD", "date": "2026-12-22T23:10:00.0", "status": "ACCEPTED", "details": {"size": 2.2, "direction": "SELL", "level": 0}}]}
        elif path == "/positions":
            gold = {"position": {"dealId": "g", "size": 1, "direction": "BUY"}, "market": {"epic": "GOLD"}}
            mine = {"position": {"dealId": "d", "size": abs(self.size), "direction": "BUY" if self.size > 0 else "SELL", "level": 98.0, "upl": 1.5},
                    "market": {"epic": "SOLUSD", "bid": 99.9, "offer": 100.1}}
            body = {"positions": [gold] + ([mine] if self.size else [])}
        r._content = __import__("json").dumps(body).encode()
        return r


@pytest.fixture
def ziel(tmp_path, monkeypatch):
    monkeypatch.setattr(broker, "TARGETS", tmp_path / "t.json")
    monkeypatch.setattr(broker.time, "sleep", lambda s: None)
    monkeypatch.setenv("CAPITAL_EMAIL", "a@b.c")
    monkeypatch.setenv("CAPITAL_PASSWORT", "geheim-1")

    def write(w, minutes=5):
        at = datetime.now(timezone.utc) - timedelta(minutes=minutes)
        broker.TARGETS.write_text(json.dumps({"at": at.isoformat(), "coins": {"SOLUSDT": [w, 100.0]} if w else {}}))
    return write


@pytest.mark.parametrize("start,w,end", [(0, 0.4, 2.2), (6.0, 0.4, 2.2), (-3.0, 0.4, 2.2), (1.0, -0.4, -2.2), (2.2, 0, 0)])
def test_konto_landet_auf_dem_ziel(ziel, start, w, end, capsys):
    ziel(w)
    bank = Bank(start)
    assert broker.main(True, broker.Capital(bank, 0)) == 0
    assert bank.size == pytest.approx(end)
    n = bank.posts
    broker.main(True, broker.Capital(bank, 0))                 # zweiter Lauf: nichts mehr zu tun
    assert bank.posts == n
    assert all(u.startswith("https://demo-api-capital.backend-capital.com/") for u in bank.urls)
    assert "geheim" not in capsys.readouterr().out


def test_pruefen_handelt_nicht(ziel):
    ziel(0.4)
    bank = Bank(1.0)
    broker.main(False, broker.Capital(bank, 0))
    assert bank.size == 1.0 and bank.posts == 0


def test_order_wird_bei_stoerung_nie_wiederholt(ziel, capsys):
    ziel(0.4)
    bank = Bank(down=True)
    assert broker.main(True, broker.Capital(bank, 0)) == 1 and bank.posts == 1
    bank = Bank(reject=True)
    assert broker.main(True, broker.Capital(bank, 0)) == 1
    assert "RISK_CHECK" in capsys.readouterr().out


def test_alte_ziele_werden_nicht_gehandelt(ziel):
    ziel(0.4, minutes=200)
    with pytest.raises(broker.BrokerError, match="Minuten alt"):
        broker.main(True, broker.Capital(Bank(), 0))


def test_buero_zeigt_das_demo_konto(ziel, tmp_path, monkeypatch):
    from quantoffice import hourly
    monkeypatch.setattr(hourly, "SITE", tmp_path / "live")
    hourly.site({"team": 1})
    ziel(-0.4)
    broker.main(True, broker.Capital(Bank(1.0), 0))
    d = json.loads((tmp_path / "live" / "data.json").read_text())
    assert d["team"] == 1 and d["demo"]["positions"] == [["SOLUSD", -2.2, 98.0, 100.1, 1.5]]
    assert d["demo"]["orders"] == [["SOLUSD", 1.0, -2.2, 100.0, ""]] and d["demo"]["log"][0] == ["2026-12-22T22:10Z", "SOLUSD", -2.2, 100.0]
    assert len(d["demo"]["log"]) == len({tuple(x) for x in d["demo"]["log"]}) * 7      # sieben Tagesabfragen, je eine echte Order
    size = (tmp_path / "live" / "data.json").stat().st_size
    assert f"/*BYTES*/{size}" in (tmp_path / "live" / "index.html").read_text()


def test_teilverkauf_wo_nur_kaufen_geht(ziel):
    ziel(0.4)
    bank = Bank(6.0, long_only=True)
    assert broker.main(True, broker.Capital(bank, 0)) == 0 and round(bank.size, 6) == 2.2
