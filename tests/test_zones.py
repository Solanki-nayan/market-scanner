import numpy as np
import pandas as pd

from scanner import demo, zones


def _frame(rows, start="2025-01-01"):
    idx = pd.bdate_range(start, periods=len(rows))
    return pd.DataFrame(rows, columns=["Open", "High", "Low", "Close", "Volume"], index=idx)


def _uptrend(n=100, p0=100.0):
    rows, p = [], p0
    for i in range(n):                     # steady climb with large-bodied candles
        o = p; c = p + 1.5; rows.append([o, c + 0.2, o - 0.2, c, 1e6]); p = c   # strong-bodied candles, so they are NOT base candles
    return rows, p


def test_demand_zone_created_then_target_hit():
    rows, p = _uptrend()
    for _ in range(2):                                           # two tiny base candles
        rows.append([p, p + 1.0, p - 1.0, p + 0.1, 1e6])
    rows.append([p, p + 6.0, p - 0.2, p + 5.8, 1e6])             # strong departure up, closes above the base
    top = p + 0.1                                               # body high of the base (max(open, close) of base candles)
    rows.append([p + 5.8, p + 6.0, p + 5.0, p + 5.5, 1e6])       # quiet candle, still above the zone
    rows.append([p + 5.5, p + 5.6, top - 0.1, top + 0.2, 1e6])   # price drops into the zone: first test (entry)
    for k in range(1, 12):                                       # then rallies far above the target
        rows.append([top + k, top + k + 2.0, top + k - 0.2, top + k + 1.8, 1e6])
    df = _frame(rows)
    trades, active = zones.replay(df)
    d = [t for t in trades if t["side"] == "DEMAND"]
    assert d, "a demand trade should have been recorded"
    assert d[0]["reason"] == "TARGET" and d[0]["r_net"] > 1.0
    assert not active or all(z["side"] != "DEMAND" or z["bot"] < z["top"] for z in active)


def test_stop_when_price_breaks_below_zone():
    rows, p = _uptrend()
    for _ in range(2):
        rows.append([p, p + 1.0, p - 1.0, p + 0.1, 1e6])
    rows.append([p, p + 6.0, p - 0.2, p + 5.8, 1e6])
    rows.append([p + 5.8, p + 6.0, p + 5.0, p + 5.5, 1e6])
    rows.append([p + 5.5, p + 5.6, p + 0.0, p + 0.1, 1e6])       # drops into the zone
    rows.append([p, p + 0.2, p - 3.0, p - 2.5, 1e6])             # then through the bottom
    df = _frame(rows + [[p - 2.5, p - 2.0, p - 3.0, p - 2.6, 1e6]] * 3)
    trades, _ = zones.replay(df)
    d = [t for t in trades if t["side"] == "DEMAND"]
    assert d and d[0]["reason"] == "STOP" and d[0]["r_net"] < -0.9


def test_no_lookahead_zone_not_testable_on_its_own_candle():
    rows, p = _uptrend()
    for _ in range(2):
        rows.append([p, p + 1.0, p - 1.0, p + 0.1, 1e6])
    rows.append([p, p + 6.0, p - 0.2, p + 5.8, 1e6])             # the candle that creates the zone dips to p - 0.2 (inside the zone)
    df = _frame(rows)
    trades, active = zones.replay(df)
    assert trades == [] and any(z["side"] == "DEMAND" and not z["tested"] for z in active)


def test_short_or_flat_history_is_safe():
    assert zones.replay(_frame([[1, 1, 1, 1, 1]] * 10)) == ([], [])
    flat = _frame([[100, 100, 100, 100, 0]] * 120)
    assert zones.replay(flat)[0] == []


def test_study_runs_on_demo_universe():
    uni = demo.universe()
    prices, bench = demo.load_market(uni)
    text, trades = zones.study(prices, bench, window_days=2000)
    assert "Supply / demand zones" in text and "Verdict" in text
    if not trades.empty:
        assert set(trades["side"]) <= {"DEMAND", "SUPPLY"} and trades["r_net"].notna().all()
