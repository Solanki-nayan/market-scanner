import dataclasses

import pandas as pd

from scanner import backtest as bt, demo
from scanner.config import Config

CFG = Config()


def _prep():
    uni = demo.universe()
    prices, bench = demo.load_market(uni)
    return bt.Prepared(prices, bench, CFG)


def _key(df):
    return sorted(zip(df["date"].astype(str), df["symbol"], df["style"], df["setup"], df["r_net"].round(6)))


def test_prefilter_loses_no_signals_versus_brute_force():
    prep = _prep()
    fast, c1 = bt.collect(prep, CFG, window_days=70, prefilter=True, baseline=False)
    slow, c2 = bt.collect(prep, CFG, window_days=70, prefilter=False, baseline=False)
    assert len(fast) > 0, "the demo market must produce some trades for this test to mean anything"
    assert _key(fast) == _key(slow)
    assert c1 == c2


def test_trades_use_only_past_data_and_valid_fields():
    prep = _prep()
    trades, counters = bt.collect(prep, CFG, window_days=200)
    live = trades[trades["style"] != "BASELINE"]
    assert not live.empty and counters["signals"] >= len(live)
    assert set(trades["style"]) <= {"SWING", "SHORT", "MID", "BASELINE"}
    assert trades["r_net"].notna().all() and trades["hold_days"].ge(0).all()
    assert (trades["regime"] != "BEAR").all()                      # market filter respected
    last = prep.bench.index[-1]
    assert (trades["date"] < last).all()                           # nothing issued on the final candle (no fill possible)


def test_summary_verdict_and_analysis():
    prep = _prep()
    trades, _ = bt.collect(prep, CFG, window_days=300)
    an = bt.analyse(trades)
    assert an["setups"] and an["halves"] and an["regime"]
    s = bt.summarize(trades[trades["style"] == "SHORT"])
    assert s["n"] > 0 and 0 <= s["win"] <= 100 and s["max_dd_r"] <= 0
    assert bt.verdict({"n": 10}) == "too few trades to judge"
    assert bt.verdict({"n": 50, "avg_r": 0.3, "pf": 1.6}) == "positive edge in this sample"
    assert bt.verdict({"n": 50, "avg_r": 0.03, "pf": 1.05}) == "marginal - could be noise"
    assert bt.verdict({"n": 50, "avg_r": -0.2, "pf": 0.7}) == "no edge / negative"
    assert bt.summarize(pd.DataFrame())["n"] == 0


def test_variants_change_payoffs_not_entries():
    prep = _prep()
    base, _ = bt.collect(prep, CFG, window_days=150, baseline=False)
    wide = dataclasses.replace(CFG, **bt.VARIANTS["wide_targets"])
    other, _ = bt.collect(prep, wide, window_days=150, baseline=False)
    assert not base.empty and not other.empty
    assert base["r_net"].round(4).tolist() != other["r_net"].round(4).tolist()


def test_cli_demo_runs_and_report_has_the_warnings(capsys):
    assert bt.main(["--demo", "--years", "1", "--grid"]) == 0
    out = capsys.readouterr().out
    assert "survivorship" in out.lower() and "Variant comparison" in out and "tight_stop" in out
    assert "BOTH halves" in out
