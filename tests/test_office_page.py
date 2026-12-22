"""Seite und Rechenkern: Was das Büro anzeigt, muss zu den Zahlen aus Python passen."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from quantoffice import page

DATA = Path(__file__).parent.parent / "office" / "data.json"
pytestmark = pytest.mark.skipif(not DATA.exists(), reason="office/data.json fehlt, erst python -m quantoffice.export")


@pytest.fixture(scope="module")
def data():
    return json.loads(DATA.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def antworten():
    """Fragen an web/model.js, beantwortet von Node."""
    if not shutil.which("node"):
        pytest.skip("Node fehlt")
    code = """
      const M = require(process.argv[1]).load(JSON.parse(require('fs').readFileSync(process.argv[2])));
      const days = [...Array(Math.ceil(M.T / 24))].map((_, i) => Math.min(M.T, (i + 1) * 24));      // der letzte Tag darf angefangen sein
      console.log(JSON.stringify({ equity: days.map(h => M.equity(h)), bitcoin: M.bitcoin(M.T), sami: [...Array(M.sami.end)].map((_, i) => M.sami.equity(i + 0.999)),
        workers: M.workers.map(w => ({ key: w.key, pnl: M.pnl(w, M.T), bench: days.map(h => M.benched(w, h - 1)),
          closed: M.closed(w, M.T).reduce((s, t) => s + t.pnl, 0), open: M.open(w, M.T).reduce((s, x) => s + x.pnl, 0),
          gap: w.trades.length ? Math.max(...days.filter((_, i) => i % 9 === 0).map(h => Math.abs(M.started(w, h).reduce((s, t) => s + M.live(t, h).pnl, 0) - M.pnl(w, h)))) : 0 })),
        times: [M.time(0), M.time(24 * 200), M.long(0)], brake: M.D.ruth.brake.map(([h]) => M.brake(h + 1)),
        decides: M.workers.map(w => [100, 24 * 200, M.T].map(h => [M.hours(w, h), M.time(M.next(w, h))])),
        recent: (r => ({ gain: r.gain, rate: r.rate, orders: r.orders, best: r.best.sum, worst: r.worst.sum }))(M.recent(M.T)),
        idle: (() => { const D = JSON.parse(require('fs').readFileSync(process.argv[2])); D.boss.alloc = D.boss.alloc.map(a => a.map(() => 0));      // alle auf der Ersatzbank
          const X = require(process.argv[1]).load(D), r = X.recent(X.T); return [X.workers.every(w => X.benched(w, X.T)), r.best.w.name, r.worst.w.name]; })() }));"""
    out = subprocess.run(["node", "-e", code, str(page.WEB / "model.js"), str(DATA)], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_konto_ist_die_summe_der_figuren(data, antworten):
    equity = np.cumsum(data["team"]["equity"])
    assert np.allclose(antworten["equity"][:len(equity) // 24], equity[23::24], atol=1) and abs(antworten["equity"][-1] - equity[-1]) <= 1
    assert antworten["equity"][-1] / 100_000 - 1 == pytest.approx(data["team"]["exam"]["total"], abs=1e-4)
    assert sum(w["pnl"] for w in antworten["workers"]) == pytest.approx(equity[-1] - 100_000, abs=20)
    assert antworten["bitcoin"] - 1 == pytest.approx(data["team"]["bitcoin"], abs=1e-3)


def test_trades_und_reste_ergeben_den_beitrag(data, antworten):
    for w, a in zip(data["workers"], antworten["workers"]):
        assert w["key"] == a["key"]
        total, rest = (sum(w["practice"]), w["practice_rest"]) if "practice_count" in w else (a["pnl"], w["rest"])      # Ersatzbank: Übungskonto
        assert a["closed"] + a["open"] + rest == pytest.approx(total, abs=3 + 0.06 * max(len(w["trades"]), 400)), w["name"]
        assert a["gap"] < 1500, w["name"]          # unterwegs fehlen nur die Kleinstpositionen unter 200 $, bei Mira bis 1.039 $


def test_ersatzbank_folgt_dem_budget(data, antworten):
    months = data["boss"]["months"]
    for i, a in enumerate(antworten["workers"]):
        for day in (3, 100, 200, 260, 330):
            month = str(np.datetime64("2026-01-01") + np.timedelta64(day, "D"))[:7]
            assert a["bench"][day] == (data["boss"]["alloc"][months.index(month)][i] == 0)


def test_samis_trades_erklaeren_sein_konto(data, antworten):
    """Die Seite rechnet sein Konto aus den Trades, der Scalper führt es selbst: Beides muss Stunde für Stunde passen."""
    assert np.allclose(antworten["sami"], np.cumsum(data["sami"]["equity"]), atol=1)


def test_uhr_zeigt_deutsche_zeit(antworten):
    assert antworten["times"] == ["01:00", "02:00", "Donnerstag, 1. Januar 2026"]


def test_entscheidungszeiten_stimmen_in_sommer_und_winter(data, antworten):
    for w, moments in zip(data["workers"], antworten["decides"]):
        assert w["step"] == 1 or all(at in said.split(", ") for said, at in moments), w["key"]
        assert w["step"] == 1 or moments[0][0] != moments[1][0]                 # im Sommer eine Stunde später


def test_letzte_24_stunden(data, antworten):
    r, day, account = antworten["recent"], [sum(w["pnl"][-24:]) for w in data["workers"]], np.cumsum(data["team"]["equity"])
    assert r["gain"] == pytest.approx(sum(day), abs=3) and r["best"] == max(day) and r["worst"] == min(day) and r["orders"] > 0
    assert r["rate"] == pytest.approx(account[-1] / account[-25] - 1, rel=0.01)


def test_seite_startet_auch_wenn_alle_auf_der_ersatzbank_sitzen(data, antworten):
    benched, best, worst = antworten["idle"]
    assert benched and {best, worst} <= {w["name"] for w in data["workers"]}


def test_bremse(data, antworten):
    assert antworten["brake"] == [after for _, _, after in data["ruth"]["brake"]]


def test_eine_datei_enthaelt_alles(data):
    html = page.build(DATA.read_text(encoding="utf-8"))
    assert not re.search(r'<script src=|href="style\.css"', html)
    box = re.search(r'<script type="application/json" id="data">(.*?)</script>', html, re.S)
    assert json.loads(box[1]) == data
    assert html.index('id="data"') < html.index("window.OFFICE = ")
    assert html.count("<script") - html.count("<script>") == 1 and len(re.findall(r"</script>", html)) == html.count("<script")
    for f in page.WEB.glob("*.js"):
        assert f'src="{f.name}"' in (page.WEB / "index.html").read_text(encoding="utf-8")


def test_ladebalken_kennt_die_groesse():
    said = int(re.search(r"/\*BYTES\*/(\d+)", (page.WEB / "index.html").read_text(encoding="utf-8"))[1])
    assert said == pytest.approx(DATA.stat().st_size, rel=0.05)
