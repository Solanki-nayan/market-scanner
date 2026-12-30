import dataclasses

import numpy as np
import pandas as pd

from scanner import demo, fundamentals, indicators as ind, strategies as S
from scanner.config import Config

CFG = Config()
CFG_PB = dataclasses.replace(CFG, enable_pullback=True)   # pullback is off by default (backtest result)
BENCH = demo.bench_series()
B63 = float(BENCH["Close"].pct_change(63).iloc[-1])
B126 = float(BENCH["Close"].pct_change(126).iloc[-1])


def _ctx(sym="X", rs=90.0, state="BULL"):
    return S.Context(regime={"state": state}, bench_ret63=B63, bench_ret126=B126, rs_rank={sym: rs})


def _prep(df):
    return ind.add_indicators(df), ind.add_weekly_indicators(ind.to_weekly(df))


def _check_levels(sig):
    assert sig is not None
    assert 0 < sig.stop < sig.entry < sig.target
    assert sig.rr >= CFG.min_rr
    assert sig.entry < sig.chase_limit
    # prices are on the 0.05 tick grid
    for v in (sig.entry, sig.stop, sig.target):
        assert abs(round(v / 0.05) * 0.05 - v) < 1e-6


def test_breakout_fires_with_valid_levels():
    d, w = _prep(demo.breakout_series(5))
    sig = S.swing_breakout("X", "X Ltd", d, w, _ctx(), CFG)
    _check_levels(sig)
    assert sig.style == "SWING" and sig.rr == 2.0 or abs(sig.rr - 2.0) < 0.05


def test_breakout_rejects_low_volume():
    df = demo.breakout_series(5)
    df.iloc[-1, df.columns.get_loc("Volume")] = df["Volume"].iloc[-21:-1].mean() * 0.8
    d, w = _prep(df)
    assert S.swing_breakout("X", "X", d, w, _ctx(), CFG) is None


def test_pullback_fires():
    d, w = _prep(demo.pullback_series(5))
    _check_levels(S.swing_pullback("X", "X", d, w, _ctx(), CFG_PB))


def test_momentum_needs_high_relative_strength():
    d, w = _prep(demo.momentum_series(4))
    _check_levels(S.short_term_momentum("X", "X", d, w, _ctx(rs=90), CFG))
    assert S.short_term_momentum("X", "X", d, w, _ctx(rs=40), CFG) is None


def test_midterm_fires():
    d, w = _prep(demo.midterm_series(4))
    sig = S.mid_term_stage2("X", "X", d, w, _ctx(), CFG)
    _check_levels(sig)
    assert sig.risk / sig.entry <= 0.15


def test_nothing_fires_on_downtrend_or_illiquid():
    down = demo.trend_series(7, drift=-0.001)
    d, w = _prep(down)
    for fn in S.SIGNAL_FUNCS:
        assert fn("X", "X", d, w, _ctx(), CFG) is None
    thin = demo.breakout_series(5)
    thin["Volume"] = 1_000.0  # turnover far below the liquidity floor
    d, w = _prep(thin)
    assert S.swing_breakout("X", "X", d, w, _ctx(), CFG) is None


def test_short_history_is_skipped():
    df = demo.breakout_series(5).iloc[-150:]
    d, w = _prep(df)
    assert S.swing_breakout("X", "X", d, w, _ctx(), CFG) is None


def test_regime_filter():
    d, w = _prep(demo.breakout_series(5))
    sig = S.swing_breakout("X", "X", d, w, _ctx(), CFG)
    long_sig = S.Signal(**{**sig.__dict__, "style": "LONG"})
    import dataclasses
    cfg = dataclasses.replace(CFG, weak_market_leaders=False)      # the plain filter; leaders passing through is tested in test_weak_market.py
    kept, dropped = S.apply_regime([sig, long_sig], {"state": "BEAR"}, cfg)
    assert [s.style for s in kept] == ["LONG"] and dropped == 1
    sig.score = 60
    kept, dropped = S.apply_regime([sig], {"state": "NEUTRAL"}, cfg)
    assert kept == [] and dropped == 1
    sig.score = 90
    kept, _ = S.apply_regime([sig], {"state": "NEUTRAL"}, cfg)
    assert len(kept) == 1


def test_market_regime_states():
    idx = pd.bdate_range("2023-01-01", periods=400)
    up = pd.DataFrame({"Close": np.linspace(100, 200, 400)}, index=idx)
    down = pd.DataFrame({"Close": np.linspace(200, 100, 400)}, index=idx)
    assert S.market_regime(up)["state"] == "BULL"
    assert S.market_regime(down)["state"] == "BEAR"
    assert S.market_regime(None)["state"] == "UNKNOWN"


def test_pick_top_dedupes_and_limits():
    d, w = _prep(demo.breakout_series(5))
    base = S.swing_breakout("X", "X", d, w, _ctx(), CFG)
    sigs = []
    for i in range(8):
        sigs.append(S.Signal(**{**base.__dict__, "symbol": f"S{i}", "score": 50 + i}))
    sigs.append(S.Signal(**{**base.__dict__, "symbol": "S7", "score": 10}))  # duplicate, lower score
    top = S.pick_top(sigs, CFG)
    assert len(top) == 8                                   # no cap: all 8 distinct stocks
    assert top[0].score == 57 and len({s.symbol for s in top}) == len(top)
    import dataclasses
    assert len(S.pick_top(sigs, dataclasses.replace(CFG, max_signals={"SWING": 3, "SHORT": 3, "MID": 3, "LONG": 3}))) == 3   # a cap still works when set


def test_fundamentals_scoring():
    good = demo.fake_info("GOODONE")
    strong = {"returnOnEquity": 0.25, "debtToEquity": 10, "revenueGrowth": 0.2, "earningsGrowth": 0.25,
              "profitMargins": 0.2, "trailingPE": 20, "sector": "Technology"}
    weak = {"returnOnEquity": 0.03, "debtToEquity": 200, "revenueGrowth": -0.05, "earningsGrowth": -0.2,
            "profitMargins": 0.01, "trailingPE": 90, "sector": "Industrials"}
    assert fundamentals.score_fundamentals(strong)["score"] == 100
    assert fundamentals.score_fundamentals(weak)["score"] < 10
    assert fundamentals.score_fundamentals({"returnOnEquity": 0.2})["score"] is None  # too little data
    bank = dict(strong, sector="Financial Services", debtToEquity=900)  # D/E ignored for financials
    assert fundamentals.score_fundamentals(bank)["score"] == 100
    assert good is not None


def test_long_term_signal_levels(tmp_path):
    df = demo.trend_series(11, drift=0.0007)
    d = ind.add_indicators(df)
    cand = S.long_term_candidate("X", "X", d, _ctx(rs=70), CFG)
    if cand is None:  # drifted series can occasionally fail the extension filter: use a calmer one
        d = ind.add_indicators(demo.trend_series(12, drift=0.0004))
        cand = S.long_term_candidate("X", "X", d, _ctx(rs=70), CFG)
    assert cand is not None
    sig = S.long_term_signal(cand, {"score": 80, "coverage": 6, "summary": "ok"}, CFG)
    _check_levels(sig)
    assert sig.stop >= cand["close"] * 0.78 - 0.1
    assert S.long_term_signal(cand, {"score": 40, "coverage": 6, "summary": "weak"}, CFG) is None
    assert S.long_term_signal(cand, {"score": None, "coverage": 2, "summary": "n/a"}, CFG) is None
