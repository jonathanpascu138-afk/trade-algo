"""Training, Chef, Risikomanagerin und das gemeinsame Konto."""
import numpy as np
import pytest

from office_market import make_panel
from quantoffice.account import Desk, run_account
from quantoffice.boss import allocate, team_leverage
from quantoffice.engine import sharpe, simulate
from quantoffice.panel import Takt
from quantoffice.pipeline import assemble
from quantoffice.training import pick, quarter_starts, train
from quantoffice.workers import Worker, by_key


def fake_worker(**kw):
    """Hält immer `x` von Coin 1. Ohne Skalierung, damit man nachrechnen kann."""
    def fn(t, x):
        W = np.zeros(t.close.shape)
        W[:, 1] = x
        return W
    return Worker("fake", "Fake", "Test", "-", ("-", "-"), 24, 0, fn, dict(x=[0.1, 0.2, 0.3, 0.4, 0.5, -0.1, -0.2, -0.3]),
                  scaled=False, band=0.0, start="2023-04-01", **kw)


# ---------- Training ----------
def test_quartale_beginnen_am_ersten():
    days = np.arange("2023-01-01", "2024-02-01", dtype="datetime64[D]")
    q = quarter_starts(days, "2023-04-01")
    assert [str(x) for x in q] == ["2023-04-01", "2023-07-01", "2023-10-01", "2024-01-01"]


def test_auswahl_nimmt_die_besten_und_kennt_nur_die_vergangenheit():
    rng = np.random.default_rng(0)
    daily = rng.normal(0, 0.01, (20, 500)) + np.linspace(-0.001, 0.002, 20)[:, None]
    chosen, sr = pick(daily, 300)
    assert len(chosen) == 10 and set(chosen) == set(np.argsort(-sharpe(daily[:, :300]))[:10])
    daily2 = daily.copy()
    daily2[:, 300:] = rng.normal(0, 0.05, (20, 200))
    assert (pick(daily2, 300)[0] == chosen).all()


def test_training_mischt_die_gewaehlten_varianten_und_handelt_erst_nach_dem_start():
    p = make_panel(days=600, n=4, seed=2, btc=True)
    tr = train(fake_worker(), p)
    k0 = int(np.flatnonzero(tr.days == np.datetime64("2023-04-01"))[0])
    assert (tr.W[:k0] == 0).all()
    start, chosen, _ = tr.quarters[0]
    assert str(start) == "2023-04-01"
    x = np.mean([tr.variants[i]["x"] for i in chosen])
    assert np.allclose(tr.W[k0, 1], x)
    assert np.allclose(tr.returns[:k0], 0) and tr.returns[k0:].std() > 0
    assert len(tr.returns) == len(tr.days) == tr.daily.shape[1]


# ---------- Chef ----------
def records(seed=0, days=900):
    rng = np.random.default_rng(seed)
    F = rng.normal(0, 0.01, (days, 6))
    F[:, 0] += 0.0012                      # gut
    F[:, 1] = F[:, 0] + rng.normal(0, 0.002, days)   # Kopie von 0
    F[:, 2] += 0.0012                      # gut, unabhängig
    F[:, 3] -= 0.0015                      # schlecht
    F[:, 4:] += 0.0010
    return np.datetime64("2022-01-01") + np.arange(days), F


START = np.zeros(6, int)


def test_chef_verteilt_und_deckelt():
    days, F = records()
    A, _ = allocate(F, days, START)
    assert A.shape == F.shape and (A >= 0).all()
    assert np.allclose(A[400:].sum(1), 1) and A.max() <= 0.30 + 1e-9
    nur_zwei = F.copy()
    nur_zwei[:, 2:] = -np.abs(F[:, 2:])
    A, _ = allocate(nur_zwei, days, START)
    assert np.allclose(A[-1, :2], 0.30)                    # Rest bleibt lieber Bargeld


def test_wer_im_schnitt_verliert_sitzt_auf_der_bank():
    days, F = records()
    A, noten = allocate(F, days, START)
    assert (A[-200:, 3] == 0).all() and noten[-1, 3] < 0
    assert (A[-1, [0, 1, 2, 4, 5]] > 0).all()


def test_doppelgaenger_teilen_sich_ein_budget():
    days, F = records()
    A, _ = allocate(F, days, START)
    assert A[-1, 0] < 0.85 * A[-1, 2] and A[-1, 1] < 0.85 * A[-1, 2]


def test_chef_kennt_die_zukunft_nicht():
    """Der "Tag" einer Figur, die um 23 Uhr entscheidet, endet erst am nächsten Tag um 23 Uhr. Am Monatsersten
    um 0 Uhr ist also der Vortag noch offen und darf keine Rolle spielen."""
    days, F = records()
    k = int(np.flatnonzero(days == np.datetime64("2023-06-01"))[0])
    A, _ = allocate(F, days, START)
    F2 = F.copy()
    F2[k - 1:] *= -3
    B, _ = allocate(F2, days, START)
    assert np.allclose(A[:k + 1], B[:k + 1]) and not np.allclose(A[k + 40:], B[k + 40:])
    L, M = team_leverage(F, A), team_leverage(F2, B)
    assert np.allclose(L[:k + 1], M[:k + 1])


def test_leere_jahre_machen_das_team_nicht_uebermuetig():
    days, F = records()
    A = np.full(F.shape, 1 / 6)
    A[:500] = 0                                            # noch niemand hat Budget
    L = team_leverage(F, A)
    assert np.isclose(L[500], L[0]) and L[500] < 3


def test_wer_noch_nicht_angefangen_hat_bekommt_nichts():
    days, F = records()
    A, _ = allocate(F, days, np.array([0, 0, 0, 0, 0, 400]))
    assert (A[:396, 5] == 0).all() and A[-1, 5] > 0


# ---------- Gemeinsames Konto ----------
def desk(W, t, **kw):
    return Desk(key=kw.pop("key", "a"), hours=t.t, W=W, band=kw.pop("band", 0.0), pair=kw.pop("pair", False))


def test_eine_figur_allein_ergibt_dasselbe_wie_die_rechenmaschine():
    p = make_panel(days=30, n=5, seed=1, btc=True)
    t = Takt(p, 1, 0)
    W = np.random.default_rng(0).normal(0, 0.05, (len(t), 5))
    acc = run_account([desk(W, t)], p, np.ones((30, 1)), brake=None, coin_cap=None, gross_cap=None)
    r = simulate(W, t.ret, t.fund, t.cost)
    assert np.allclose(acc.net, r.net)
    assert np.allclose(acc.cost.sum(1), r.cost)
    assert np.allclose(acc.funding.sum(1), r.funding)


def test_gegenlaeufige_orders_werden_verrechnet():
    p = make_panel(days=30, n=5, seed=1, btc=True)
    t = Takt(p, 24, 0)
    W = np.zeros((len(t), 5))
    W[:, 2] = 0.4
    acc = run_account([desk(W, t), desk(-W, t, key="b")], p, np.ones((30, 2)), brake=None, coin_cap=None, gross_cap=None)
    assert acc.cost[0].sum() == 0 and acc.saved[0] > 0
    assert np.allclose(acc.equity, 1, atol=2e-3)


def test_beitraege_der_figuren_ergeben_zusammen_das_team():
    p = make_panel(days=60, n=5, seed=5, btc=True)
    ta, tb, tc = Takt(p, 24, 1), Takt(p, 4, 0), Takt(p, 8, 0)
    rng = np.random.default_rng(1)
    desks = [desk(rng.normal(0, 0.2, (len(ta), 5)), ta), desk(rng.normal(0, 0.1, (len(tb), 5)), tb, key="b", band=0.1),
             desk(np.full((len(tc), 5), 0.1), tc, key="c", pair=True)]
    acc = run_account(desks, p, np.full((60, 3), 0.5))
    assert np.allclose(acc.pnl.sum(1), acc.net)
    assert np.allclose(acc.equity[-1], np.prod(1 + acc.net))


def test_paar_aus_kasse_und_perp_hat_kaum_kursrisiko():
    p = make_panel(days=60, n=5, seed=5, btc=True)
    t = Takt(p, 8, 0)
    W = np.full((len(t), 5), 0.2)
    acc = run_account([desk(W, t, pair=True, band=0.25)], p, np.ones((60, 1)))
    allein = run_account([desk(W, t, band=0.25)], p, np.ones((60, 1)), coin_cap=None, gross_cap=None)
    assert acc.net.std() < 0.1 * allein.net.std()
    assert acc.funding.sum() > 0


def test_risikomanagerin_bremst_nach_verlusten():
    p = make_panel(days=60, n=3, seed=5, btc=True)
    for f in ("open", "high", "low", "close"):                # Coin 1 verliert jeden Tag 1,5 %
        getattr(p, f)[:, 1] = 100 * 0.985 ** (np.arange(60 * 24) / 24)
    t = Takt(p, 24, 0)
    W = np.zeros((len(t), 3))
    W[:, 1] = 0.8
    frei = run_account([desk(W, t)], p, np.ones((60, 1)), brake=None, coin_cap=None)
    zahm = run_account([desk(W, t)], p, np.ones((60, 1)), brake=(0.05, 0.20, 0.25), coin_cap=None)
    assert zahm.brake.min() < 0.6 and zahm.brake[0] == 1
    assert zahm.equity[-1] > frei.equity[-1]


def test_kein_coin_wird_zu_gross():
    p = make_panel(days=30, n=4, seed=5, btc=True)
    t = Takt(p, 24, 0)
    W = np.zeros((len(t), 4))
    W[:, 1] = 0.9
    acc = run_account([desk(W, t)], p, np.ones((30, 1)), coin_cap=0.25)
    assert np.abs(acc.positions[:, 1]).max() < 0.25 * 1.06
    assert len(acc.events) > 0


# ---------- alles zusammen ----------
def test_ablauf_von_daten_bis_teamkonto():
    p = make_panel(days=500, n=12, seed=8, btc=True, crowd=True)
    p.hours = p.hours - np.timedelta64(365, "D").astype("timedelta64[h]")          # ab 2021, Probezeit ab 2022
    p.macro = {k: (d - np.timedelta64(365, "D"), c) for k, (d, c) in p.macro.items()}
    o = assemble(p, {k: train(by_key(k), p) for k in ("trend", "zins", "funding")})
    assert o.alloc.shape == (500, 3) and (o.alloc[:365] == 0).all()
    assert set(np.unique(o.alloc[:, 1])) <= {0.0, 0.5}
    acc = o.team_account("2022-01-01")
    assert len(acc.net) == 135 * 24
    assert np.allclose(acc.pnl.sum(1), acc.net)
    solo = o.solo_account("trend", "2022-01-01")
    k = o.trainings["trend"]
    tag = np.prod(1 + solo.net.reshape(-1, 24), 1) - 1
    assert np.corrcoef(tag, k.returns[365:])[0, 1] > 0.999                         # zwei Rechenwege, ein Ergebnis
