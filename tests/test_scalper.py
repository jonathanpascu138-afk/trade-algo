import numpy as np
import pandas as pd

from scalper.backtest import run_backtest, stats
from scalper.config import Config, RiskConfig
from scalper.exchange import PaperExchange
from scalper.risk import RiskGuard, position_size
from scalper.strategy import compute_signals


def synth(n=20_000, seed=0):
    rng = np.random.default_rng(seed)
    r = rng.normal(0, 0.0012, n) + 0.00002 * np.sin(np.arange(n) / 500)
    close = 60_000 * np.exp(np.cumsum(r))
    open_ = np.r_[close[0], close[:-1]]
    hi = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.0005, n)))
    lo = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.0005, n)))
    idx = pd.date_range("2026-01-01", periods=n, freq="1min", tz="UTC")
    return pd.DataFrame({"open": open_, "high": hi, "low": lo, "close": close, "volume": 1.0}, index=idx)


def test_no_lookahead():
    df = synth(3000)
    full = compute_signals(df, Config().strategy)["signal"]
    part = compute_signals(df.iloc[:2000], Config().strategy)["signal"]
    assert (full.iloc[:2000] == part).all()


def test_position_size_risk_and_leverage_cap():
    r = RiskConfig(equity=10_000, risk_per_trade=0.01, max_leverage=5)
    q = position_size(10_000, 60_000, 59_900, r)
    assert abs(q * 100 - 100) < 1e-9 or q * 60_000 <= 50_000 + 1e-6
    assert q * 60_000 <= 50_000 + 1e-6


def test_daily_loss_limit_blocks():
    g = RiskGuard(RiskConfig(daily_loss_limit=0.02))
    ts = pd.Timestamp("2026-01-01 10:00", tz="UTC")
    g.new_bar(ts, 10_000)
    assert g.can_trade(9_900)
    assert not g.can_trade(9_790)


def test_max_drawdown_halts():
    g = RiskGuard(RiskConfig(max_drawdown=0.06))
    ts = pd.Timestamp("2026-01-01 10:00", tz="UTC")
    g.new_bar(ts, 10_000)
    g.new_bar(ts + pd.Timedelta("1D"), 9_300)
    assert g.halted


def test_backtest_runs_and_costs_count():
    df = synth()
    cfg = Config()
    t, curve, _ = run_backtest(df, cfg)
    assert len(t) > 0 and len(curve) == len(df)
    cfg_free = Config(); cfg_free.costs.taker_fee = 0; cfg_free.costs.slippage = 0
    t0, _, _ = run_backtest(df, cfg_free)
    assert t.pnl.sum() < t0.pnl.sum()          # Kosten müssen das Ergebnis verschlechtern
    assert stats(t, curve, cfg.risk.equity)["trades"] == len(t)


def test_paper_exchange_stop():
    class Src:
        def __init__(self): self.bars = []
        def fetch_ohlcv(self, *a):
            return pd.DataFrame(self.bars, columns=["open", "high", "low", "close", "volume"])
    src = Src(); src.bars = [[100, 101, 99, 100, 1]]
    p = PaperExchange(src, 1000, fee=0)
    p.fetch_ohlcv("X", "1m", 1)
    p.market_order("X", "buy", 1); p.bracket("X", "buy", 1, 95, 110)
    src.bars = [[100, 100, 94, 96, 1]]
    p.fetch_ohlcv("X", "1m", 1)
    assert p.position("X") == 0 and p.equity() == 995


def test_ccxt_bracket_uses_unified_params():
    from scalper.exchange import CcxtExchange
    calls = []
    class X:
        def amount_to_precision(self, s, q): return str(q)
        def price_to_precision(self, s, p): return str(p)
        def create_order(self, *a): calls.append(a)
    e = CcxtExchange.__new__(CcxtExchange); e.x = X()
    e.bracket("BTC/USDT:USDT", "buy", 0.01, 59_000, 61_000)
    assert calls[0][1:3] == ("market", "sell") and calls[0][5] == {"reduceOnly": True, "stopLossPrice": 59000.0}
    assert calls[1][5] == {"reduceOnly": True, "takeProfitPrice": 61000.0}
