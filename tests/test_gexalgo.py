import pandas as pd
import pytest

from gexalgo import backtest as bt
from gexalgo.config import Instrument, PropConfig, StrategyConfig
from gexalgo.data import TZ, attach_basis
from gexalgo.gex import chain_to_frame, gex_profile, levels_from_profile, parse_occ
from gexalgo.synthetic import make

INST = Instrument(point_value=20, tick_size=0.25, commission_rt=0)
S = StrategyConfig(entry_offset=5, stop_beyond=15, rr=2, fill_through_ticks=0, stop_slippage_ticks=0,
                   entry_start="09:30")


def day(prices, date="2026-03-02"):
    """prices: Liste (high, low, close) ab 09:30, open = voriger close."""
    idx = pd.date_range(pd.Timestamp(date, tz=TZ) + pd.Timedelta(hours=9, minutes=30), periods=len(prices), freq="1min")
    rows, prev = [], prices[0][2]
    for h, l, c in prices:
        rows.append((prev, h, l, c))
        prev = c
    return pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx)


def lv(call=20100, put=19900, date="2026-03-02"):
    t = pd.Timestamp(date, tz=TZ) - pd.Timedelta(hours=8)
    return pd.DataFrame({"call_wall": [call], "put_wall": [put], "nq_call_wall": [call], "nq_put_wall": [put]},
                        index=[t])


def run(bars, levels, s=S):
    return bt.trades_frame(bt.run(bars, levels, s, INST, PropConfig()))


def test_short_at_call_wall_hits_target():
    # Short-Limit 20095, Stop 20115, Ziel 20095 - 2*20 = 20055
    b = day([(20000, 19990, 20000), (20096, 20000, 20090), (20090, 20050, 20052)])
    t = run(b, lv())
    assert len(t) == 1 and t.side[0] == "short" and t.reason[0] == "target"
    assert t.entry[0] == 20095 and t.exit[0] == 20055 and t.pnl_usd[0] == 40 * 20


def test_stop_wins_when_stop_and_target_in_same_bar():
    b = day([(20000, 19990, 20000), (20096, 20000, 20090), (20120, 20050, 20100)])
    t = run(b, lv())
    assert t.reason[0] == "stop" and t.exit[0] == 20115 and t.r[0] == pytest.approx(-1)


def test_stop_in_fill_bar_counts():
    b = day([(20000, 19990, 20000), (20120, 20000, 20110)])
    t = run(b, lv())
    assert t.reason[0] == "stop"


def test_long_at_put_wall_and_flatten():
    s = StrategyConfig(**{**S.__dict__, "flatten_at": "09:33"})
    b = day([(20000, 19990, 20000), (20000, 19904, 19910), (19920, 19906, 19915), (19930, 19910, 19925)])
    t = run(b, lv(), s)
    assert t.side[0] == "long" and t.entry[0] == 19905 and t.reason[0] == "flatten" and t.exit[0] == 19925


def test_no_fill_if_price_already_beyond_entry():
    # Kurs eröffnet schon über dem Short-Limit -> kein Short, bis er wieder darunter war
    b = day([(20101, 20098, 20100), (20105, 20098, 20100)])
    assert run(b, lv()).empty


def test_fill_through_ticks():
    s = StrategyConfig(**{**S.__dict__, "fill_through_ticks": 2})
    b = day([(20000, 19990, 20000), (20095.25, 20000, 20090)])  # nur 1 Tick durch
    assert run(b, lv(), s).empty


def test_levels_after_open_are_not_used():
    b = day([(20000, 19990, 20000), (20096, 20000, 20090)])
    late = lv()
    late.index = [pd.Timestamp("2026-03-02 10:00", tz=TZ)]
    assert run(b, late).empty


def test_one_try_per_wall():
    b = day([(20000, 19990, 20000), (20120, 20000, 20000), (20096, 19990, 20000)])
    t = run(b, lv())
    assert len(t) == 1


def test_attach_basis_from_spot():
    bars = day([(20000, 19990, 20000)] * 3)
    levels = pd.DataFrame({"call_wall": [20000.0], "put_wall": [19500.0], "spot": [19900.0]},
                          index=[bars.index[-1] + pd.Timedelta(minutes=1)])
    out = attach_basis(levels, bars)
    assert out.nq_call_wall.iloc[0] == 20100 and out.nq_put_wall.iloc[0] == 19600


def test_gex_walls():
    assert parse_occ("NDX261218C20000000")[2:] == ("C", 20000.0)
    opts = [
        {"option": "NDX270115C21000000", "gamma": 0.001, "open_interest": 5000},
        {"option": "NDX270115C20800000", "gamma": 0.001, "open_interest": 1000},
        {"option": "NDX270115P19500000", "gamma": 0.001, "open_interest": 6000},
        {"option": "NDX270115P19800000", "gamma": 0.001, "open_interest": 500},
    ]
    prof = gex_profile(chain_to_frame(opts), 20000, pd.Timestamp("2026-12-20"))
    lv_ = levels_from_profile(prof, 20000)
    assert lv_.call_wall == 21000 and lv_.put_wall == 19500


def test_prop_sim_trailing_drawdown():
    tr = pd.DataFrame({"date": [1, 2, 3], "pnl_usd": [1500.0, -1000.0, -1100.0]})
    res = bt.prop_sim(tr, PropConfig(start_balance=50000, max_loss_trailing=2000))
    assert res["blown_on"] == 3   # Hoch 51500 -> Grenze 49500, Saldo 49400


def test_demo_runs_and_reverting_market_profits():
    bars, levels = make(days=40, revert=4.0)
    levels = attach_basis(levels, bars, "nq")
    tr = bt.trades_frame(bt.run(bars, levels, StrategyConfig(), Instrument(), PropConfig()))
    assert len(tr) > 10 and tr.pnl_usd.sum() > 0


def test_collect_and_rebuild(tmp_path, monkeypatch):
    from gexalgo import cboe
    from gexalgo.rebuild_levels import rebuild
    now = pd.Timestamp("2026-12-18 16:40", tz=TZ)
    monkeypatch.setattr(cboe.pd.Timestamp, "now", staticmethod(lambda tz=None: now))
    fake = {"current_price": 20000, "options": [
        {"option": "NDX270115C21000000", "gamma": 0.001, "open_interest": 5000, "iv": 0.2},
        {"option": "NDX261224C20500000", "gamma": 0.002, "open_interest": 4000, "iv": 0.2},
        {"option": "NDX270115P19500000", "gamma": 0.001, "open_interest": 6000, "iv": 0.2},
    ]}
    monkeypatch.setattr(cboe, "fetch_chain", lambda symbol="_NDX": fake)
    row = cboe.collect(outdir=str(tmp_path))
    assert row["spot"] == 20000 and row["put_wall"] == 19500
    assert cboe.collect(outdir=str(tmp_path)) is None           # kein Doppel am selben Tag
    assert len(pd.read_csv(tmp_path / "levels.csv")) == 1
    re7 = rebuild(str(tmp_path / "chains"), max_dte=7)          # nur der Verfall am 24.12.
    assert re7.call_wall[0] == 20500


def test_basis_uses_bar_before_close_for_evening_snapshot():
    idx = pd.date_range(pd.Timestamp("2026-03-02 15:58", tz=TZ), periods=40, freq="1min")
    bars = pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 20100.0}, index=idx)
    bars.loc[bars.index >= pd.Timestamp("2026-03-02 16:00", tz=TZ), "close"] = 20150.0
    levels = pd.DataFrame({"call_wall": [20000.0], "put_wall": [19500.0], "spot": [20000.0]},
                          index=[pd.Timestamp("2026-03-02 16:35", tz=TZ)])
    assert attach_basis(levels, bars).basis.iloc[0] == 100


def test_tv_levels(tmp_path):
    from gexalgo.tv_levels import lines, trading_day
    assert str(trading_day(pd.Timestamp("2026-12-18 16:40", tz=TZ)).date()) == "2026-12-21"  # Fr abends -> Mo
    assert str(trading_day(pd.Timestamp("2026-12-21 08:00", tz=TZ)).date()) == "2026-12-21"
    f = tmp_path / "l.csv"
    pd.DataFrame({"ts": ["2026-12-17T16:40:00-05:00", "2026-12-18T16:40:00-05:00"],
                  "call_wall": [21600.0, 21700.0], "put_wall": [20900.0, 21000.0],
                  "zero_gamma": [21200.0, float("nan")]}).to_csv(f, index=False)
    assert lines(str(f)) == ["2026-12-18,21600,20900,21200", "2026-12-21,21700,21000"]


def test_zero_dte_window_filters():
    opts = [{"option": "NDX261218C21000000", "gamma": 0.001, "open_interest": 100},
            {"option": "NDX270115C20500000", "gamma": 0.001, "open_interest": 9000}]
    prof = gex_profile(chain_to_frame(opts), 20000, pd.Timestamp("2026-12-18"), max_dte=0)
    assert list(prof.index) == [21000]


def test_from_csv_cboe_quotedata(tmp_path):
    from gexalgo.from_csv import parse_quotedata
    from gexalgo.cboe import save_snapshot
    hdr = ("Expiration Date,Calls,Last Sale,Net,Bid,Ask,Volume,IV,Delta,Gamma,Open Interest,Strike,"
           "Puts,Last Sale,Net,Bid,Ask,Volume,IV,Delta,Gamma,Open Interest")
    def row(exp, k, cg, coi, pg, poi, root="NDX"):
        return (f"{exp},{root}270115C{int(k*1000):08d},1,0,1,1,0,0.2,0.5,{cg},{coi},{k:.2f},"
                f"{root}270115P{int(k*1000):08d},1,0,1,1,0,0.2,-0.5,{pg},{poi}")
    lines = ['NASDAQ 100 INDEX,"Last: 20,000.50",Change: 10',
             'Date: December 18, 2026 at 4:15 PM EST,Bid: 0,Ask: 0',
             hdr,
             row("Fri Jan 15 2027", 21000, 0.001, 5000, 0.0005, 10),
             row("Fri Jan 15 2027", 21000, 0.001, 1000, 0.0005, 10, root="NDXP"),
             row("Fri Jan 15 2027", 19500, 0.0005, 10, 0.001, 6000),
             row("Fri Jan 15 2027", 20500, 0.0005, 100, 0.0005, 100)]
    f = tmp_path / "ndx_quotedata.csv"
    f.write_text("\n".join(lines))
    chain, spot, asof = parse_quotedata(str(f))
    assert spot == 20000.5 and str(asof) == "2026-12-18 16:15:00-05:00"
    assert chain[(chain.strike == 21000) & (chain.cp == "C")].oi.iloc[0] == 6000   # NDX + NDXP
    row_ = save_snapshot(chain, spot, asof, str(tmp_path / "gex"))
    assert row_["call_wall"] == 21000 and row_["put_wall"] == 19500


def test_from_csv_new_format_with_root_in_strike(tmp_path):
    from gexalgo.from_csv import parse_quotedata
    lines = ['Nasdaq 100,Last: 27830.10', 'Date: December 18, 2026 at 4:15 PM EST',
             "Expiration Date,Calls,Last,Net,Bid,Ask,Vol,IV,Delta,Gamma,Int,Strike,"
             "Puts,Last,Net,Bid,Ask,Vol,IV,Delta,Gamma,Int",
             "Mon Dec 21 2026,NDXP261221C27850000,117,60,113,131,51,0.13,0.47,0.0013,11,NDXP 27850.00,"
             "NDXP261221P27850000,168,-404,118,136,81,0.12,-0.52,0.0013,0"]
    f = tmp_path / "quotedata.csv"
    f.write_text("\n".join(lines))
    chain, spot, _ = parse_quotedata(str(f))
    assert spot == 27830.10 and list(chain.strike.unique()) == [27850.0]
    assert chain[chain.cp == "C"].oi.iloc[0] == 11


def test_newest_download_by_content(tmp_path, monkeypatch):
    import os, time
    from gexalgo import from_csv
    d = tmp_path / "Downloads"; d.mkdir()
    (d / "ndx_options.csv").write_text("Name,Last: 1\nDate: x\nExpiration Date,Calls,Gamma,Int,Strike\n")
    time.sleep(0.01)
    (d / "andere.csv").write_text("a,b\n1,2\n")
    monkeypatch.setattr(os.path, "expanduser", lambda p: p.replace("~", str(tmp_path)))
    assert from_csv.newest_download().endswith("ndx_options.csv")


def test_next_opex():
    from gexalgo.from_csv import next_opex
    assert str(next_opex(pd.Timestamp("2026-12-19")).date()) == "2027-01-15"
    assert str(next_opex(pd.Timestamp("2026-12-01")).date()) == "2026-12-18"
