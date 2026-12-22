"""Seite und Rechenkern: Das Büro zeigt nur das Demo-Konto, und zwar genau das, was die Börse gemeldet hat."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from quantoffice import export, page

DATA = Path(__file__).parent.parent / "office" / "data.json"
pytestmark = pytest.mark.skipif(not DATA.exists(), reason="office/data.json fehlt, erst python -m quantoffice.export")
DEMO = {"at": "2026-12-22T23:15Z", "currency": "EUR", "balance": 998.72, "deposit": 999.95, "profit": -1.23,
        "positions": [["PEPEUSD", -3230000, 4.06e-06, 4.061e-06, 0], ["BTCUSD", -0.0008, 48618.3, 48427.35, 0.14], ["XRPUSD", 11, 0.788, 0.78, -0.07]],
        "orders": [["TAOUSD", 0, -1, 200.0, "abgelehnt: LONG_ONLY"]],
        "log": [["2026-12-22T23:09Z", "XRPUSD", 11, 0.788], ["2026-12-22T23:07Z", "BTCUSD", -0.0008, 48618.3], ["2026-12-22T23:05Z", "BTCUSD", 0.0008, 48600.0]]}


@pytest.fixture(scope="module")
def full():
    return json.loads(DATA.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def data(full):
    d = export.now(full)
    d["workers"][0]["holds"] = [["1000PEPE", -1, "a"], ["BTC", -1, "b"], ["SOL", 1, "c"]]
    d["workers"][1]["holds"] = [["BTC", 1, "d"], ["XRP", 1, "e"]]
    for w in d["workers"][2:]:
        w["holds"] = []
    return d


def ask(data, code, tmp_path_factory):
    if not shutil.which("node"):
        pytest.skip("Node fehlt")
    file = tmp_path_factory.mktemp("seite") / "d.json"
    file.write_text(json.dumps(data), encoding="utf-8")
    start = "const M = require(process.argv[1]).load(JSON.parse(require('fs').readFileSync(process.argv[2])));"
    out = subprocess.run(["node", "-e", start + f"console.log(JSON.stringify({code}))", str(page.WEB / "model.js"), str(file)], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


@pytest.fixture(scope="module")
def antworten(data, tmp_path_factory):
    return ask({**data, "demo": DEMO}, """{
      positions: M.positions.map(q => [q.coin, q.side, q.gain, q.who.map(w => w.i)]), bets: M.bets(M.workers[0]).map(q => [q.coin, q.why]), missing: M.missing(M.workers[0]).map(o => o.coin),
      gain: M.gain(M.workers[0]), replay: M.replay.map(o => [o.coin, o.n, o.who.map(w => w.i)]), last: M.last, cash: [M.cash(998.72), M.cash(-1.23, true), M.cash(0.14, true), M.cash(-0.001, true)],
      times: ['2026-12-22T23:15Z', '2026-07-01T10:00Z'].map(t => M.time(new Date(t))), day: M.long(new Date('2026-12-22T23:15Z')),
      runs: ['2026-12-22T23:05Z', '2026-12-22T23:08Z', '2026-12-22T20:00Z', '2026-12-23T03:06Z'].map(t => [M.nextRun(new Date(t)), M.running(new Date(t))]),
      hours: M.workers.map(w => ['2026-01-05T12:00Z', '2026-07-05T12:00Z'].map(t => M.hours(w, new Date(t)))) }""", tmp_path_factory)


def test_positionen_kommen_unveraendert_vom_demo_konto(antworten):
    assert antworten["positions"] == [["BTC", -1, 0.14, [0]], ["PEPE", -1, 0, [0]], ["XRP", 1, -0.07, [1]]]      # die größte zuerst


def test_jede_figur_sieht_nur_ihre_eigenen_wetten(antworten):
    assert antworten["bets"] == [["BTC", "b"], ["PEPE", "a"]] and antworten["missing"] == ["SOL"] and antworten["gain"] == pytest.approx(0.14)


def test_vorgespielt_werden_nur_echte_orders_mit_passender_figur(antworten):
    assert antworten["replay"] == [["BTC", 0.0008, [1]], ["BTC", -0.0008, [0]], ["XRP", 11, [1]]]
    assert antworten["last"] == [{"coin": "TAO", "from": 0, "to": -1, "why": "abgelehnt: LONG_ONLY"}]


def test_geld_in_der_waehrung_des_kontos(antworten):
    assert [x.replace("\xa0", " ") for x in antworten["cash"]] == ["998,72 €", "−1,23 €", "+0,14 €", "0,00 €"]


def test_uhr_zeigt_deutsche_zeit(antworten):
    assert antworten["times"] == ["00:15", "12:00"] and antworten["day"] == "Mittwoch, 23. Dezember 2026"
    assert antworten["runs"] == [["00:07", False], ["04:07", True], ["00:07", False], ["04:07", False]]


def test_entscheidungszeiten_im_sommer_eine_stunde_spaeter(data, antworten):
    for w, (winter, summer) in zip(data["workers"], antworten["hours"]):
        shift = [", ".join(f"{h:02d}:00" for h in sorted((k + z) % 24 for k in range(w["offset"], 24, w["step"]))) for z in (1, 2)]
        assert [winter, summer] == (["jede Stunde"] * 2 if w["step"] == 1 else shift), w["key"]


def test_seite_geht_auch_ohne_demo_konto(data, tmp_path_factory):
    assert ask(data, "[M.positions, M.replay, M.workers.map(w => M.bets(w).length)]", tmp_path_factory) == [[], [], [0] * len(data["workers"])]


def test_daten_enthalten_keine_simulation_mehr(full):
    d = export.now(full)
    assert set(d) == {"meta", "workers", "brake", "deniz"} and len(json.dumps(d)) < 100_000
    assert not {"trades", "pnl", "practice", "history", "years", "stats"} & set(d["workers"][0])
    for w, old, a in zip(d["workers"], full["workers"], full["boss"]["alloc"][-1]):
        assert len(w["holds"]) == (sum(bool(t[4]) for t in old["trades"]) if a and not old["pair"] else 0), w["name"]


def test_eine_datei_enthaelt_alles(data):
    html = page.build(json.dumps(data))
    assert not re.search(r'<script src=|href="style\.css"', html) and "100.000" not in html
    box = re.search(r'<script type="application/json" id="data">(.*?)</script>', html, re.S)
    assert json.loads(box[1]) == data
    assert html.index('id="data"') < html.index("window.OFFICE = ")
    assert html.count("<script") - html.count("<script>") == 1 and len(re.findall(r"</script>", html)) == html.count("<script")
    for f in page.WEB.glob("*.js"):
        assert f'src="{f.name}"' in (page.WEB / "index.html").read_text(encoding="utf-8")
