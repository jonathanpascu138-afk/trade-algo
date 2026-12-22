"""Kassenbuch: Jeder Dollar aus dem Teamkonto muss in genau einem Trade oder in den Resten landen."""
import numpy as np
import pytest

from office_market import make_panel
from quantoffice.account import Desk, run_account
from quantoffice.ledger import Book, books, trades

CAPITAL = 100_000


@pytest.fixture(scope="module")
def konto():
    p = make_panel(days=60, n=6, seed=3)
    p.spot = np.vstack([p.open, p.close[-1:]]) * (1 + 0.0005 * np.sin(np.arange(len(p.open) + 1))[:, None])
    p.large = np.ones_like(p.member)
    rng = np.random.default_rng(1)
    T = len(p.hours)
    hours = np.arange(0, T, 24)
    flip = np.where(rng.random((len(hours), 6)) < 0.3, 0.0, rng.normal(0, 0.15, (len(hours), 6)))
    desks = [Desk("a", hours, flip),
             Desk("b", hours + 0, -0.5 * flip, urgent=True),
             Desk("c", np.arange(5, T, 8), rng.normal(0, 0.05, (len(np.arange(5, T, 8)), 6)), band=0.0),
             Desk("z", hours, np.abs(flip) * 0.5, band=0.25, pair=True)]
    acc = run_account(desks, p, np.ones((T // 24, 4)), keep_books=True)
    return desks, p, acc


def test_kassenbuch_stimmt_mit_dem_konto_ueberein(konto):
    desks, p, acc = konto
    _, bs = books(desks, p, acc, CAPITAL)
    dollars = np.concatenate([[1.0], acc.equity[:-1]]) * CAPITAL
    for i, b in enumerate(bs):
        assert np.allclose((b.earned - b.paid).sum(1), acc.pnl[:, i] * dollars, atol=0.02)
        assert np.allclose(b.paid.sum(1), acc.cost[:, i] * dollars, atol=0.02)
        assert np.allclose(b.fund.sum(1), acc.funding[:, i] * dollars, atol=0.02)


def test_trades_und_reste_ergeben_den_gewinn(konto):
    desks, p, acc = konto
    _, bs = books(desks, p, acc, CAPITAL)
    for i, b in enumerate(bs):
        ts, rest = trades(b, 500, 100)
        assert len(ts) > 5
        assert sum(t.pnl for t in ts) + rest == pytest.approx((b.earned - b.paid).sum(), abs=1e-6)
        assert abs(rest) < 0.1 * sum(abs(t.pnl) for t in ts)
        for t in ts:
            assert t.start < t.end and t.side in (-1, 1) and t.size >= 500
            assert t.steps[0][0] == t.start
            if not t.open and t.steps[-1][1] == 0:
                assert t.steps[-1][2] == pytest.approx(t.pnl)


def test_richtungswechsel_sind_zwei_trades():
    v = np.array([[0.], [1000.], [1000.], [-500.], [-500.], [0.]])
    order = np.array([[0.], [1000.], [0.], [-1500.], [0.], [500.]])
    earned = np.array([[0.], [10.], [20.], [-5.], [15.], [0.]])
    paid = np.array([[0.], [1.], [0.], [1.5], [0.], [0.5]])
    ts, rest = trades(Book(v, order, earned, np.zeros_like(v), paid), 100, 50)
    assert [(t.side, t.start, t.end) for t in ts] == [(1, 1, 3), (-1, 3, 5)]
    assert ts[0].pnl == pytest.approx(30 - 1 - 1.0)        # Ausstieg: 1000 der 1500 Dollar
    assert ts[1].pnl == pytest.approx(10 - 0.5 - 0.5)
    assert rest == pytest.approx(0)
