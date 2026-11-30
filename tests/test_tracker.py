import pandas as pd
import pytest

from scanner.strategies import Signal
from scanner.tracker import Tracker, simulate

SIG = {"stop": 95.0, "target": 110.0, "chase_limit": 102.0, "max_hold": 5}


def bars(rows, start="2026-01-05"):
    idx = pd.bdate_range(start, periods=len(rows))
    return pd.DataFrame(rows, columns=["Open", "High", "Low", "Close"], index=idx).assign(Volume=1e6)


def test_target_hit_net_r_includes_costs():
    later = bars([(100, 103, 99, 102), (102, 111, 101, 110)])
    out = simulate(SIG, later, cost_pct=0.30)
    assert out["status"] == "CLOSED_TARGET" and out["fill_price"] == 100
    assert out["r_gross"] == 2.0                          # (110-100)/(100-95)
    assert out["r_net"] == pytest.approx(2.0 - 0.3 / 5)   # 0.30% of 100 = 0.30 = 0.06R


def test_stop_hit():
    later = bars([(100, 101, 94, 96)])
    out = simulate(SIG, later, 0.0)
    assert out["status"] == "CLOSED_STOP" and out["exit_price"] == 95 and out["r_gross"] == -1.0


def test_same_candle_touching_both_counts_as_stop():
    later = bars([(100, 112, 94, 100)])
    assert simulate(SIG, later, 0.0)["status"] == "CLOSED_STOP"


def test_gap_down_through_stop_exits_at_open():
    later = bars([(100, 101, 99, 100), (90, 92, 89, 91)])
    out = simulate(SIG, later, 0.0)
    assert out["status"] == "CLOSED_STOP" and out["exit_price"] == 90 and out["r_gross"] == -2.0


def test_gap_up_through_target_exits_at_open():
    later = bars([(100, 101, 99, 100), (115, 118, 114, 117)])
    out = simulate(SIG, later, 0.0)
    assert out["exit_price"] == 115 and out["status"] == "CLOSED_TARGET"


def test_gap_above_chase_limit_is_not_taken():
    out = simulate(SIG, bars([(104, 106, 103, 105)]), 0.0)
    assert out["status"] == "INVALID" and "fill_price" not in out


def test_time_exit_and_still_open():
    flat = [(100, 101, 99, 100)] * 5
    out = simulate(SIG, bars(flat), 0.0)
    assert out["status"] == "CLOSED_TIME" and out["r_gross"] == 0.0
    still = simulate(SIG, bars(flat[:3]), 0.0)
    assert still["status"] == "OPEN"


def test_replay_is_idempotent():
    later = bars([(100, 103, 99, 102), (102, 111, 101, 110), (110, 120, 108, 118)])
    assert simulate(SIG, later, 0.3) == simulate(SIG, later, 0.3)


def _signal(symbol="AAA", style="SWING", issue="2026-01-02"):
    return Signal(symbol=symbol, name=symbol, style=style, setup="t", issue_date=issue, entry=100.0,
                  stop=95.0, target=110.0, chase_limit=102.0, max_hold=5, score=80.0, news_flags=["probe"])


def test_tracker_roundtrip_update_stats_and_cooldown(tmp_path):
    path = tmp_path / "log.csv"
    t = Tracker(path, cost_pct=0.0)
    t.add([_signal("AAA"), _signal("BBB")])
    t.add([_signal("AAA")])                      # same id again: ignored
    assert len(t.df) == 2 and set(t.df["status"]) == {"PENDING"}
    t.save()

    t = Tracker(path, cost_pct=0.0)              # reload from disk
    assert len(t.df) == 2
    prices = {
        "AAA": bars([(100, 103, 99, 102), (102, 111, 101, 110)], start="2026-01-05"),  # target
        "BBB": bars([(100, 101, 94, 96)], start="2026-01-05"),                         # stop
    }
    assert t.update(prices) == 2
    s = t.stats()
    assert s["total"]["closed"] == 2 and s["total"]["win_rate"] == 50.0
    assert s["total"]["avg_r"] == pytest.approx(0.5)  # (+2R and -1R) / 2
    assert s["pending"] == 0 and s["open"] == 0
    assert t.update(prices) == 0                 # nothing left to change

    assert t.is_blocked("AAA", "SWING", "2026-01-08", cooldown_days=7)       # inside cooldown
    assert not t.is_blocked("AAA", "SWING", "2026-02-20", cooldown_days=7)   # cooldown passed
    assert not t.is_blocked("AAA", "SHORT", "2026-01-08", cooldown_days=7)   # other style is free
    assert t.df.loc[t.df.symbol == "AAA", "notes"].iloc[0] == "probe"


def test_open_signal_blocks_until_closed(tmp_path):
    t = Tracker(tmp_path / "log.csv", 0.0)
    t.add([_signal("AAA", issue="2025-01-01")])
    assert t.is_blocked("AAA", "SWING", "2026-06-01", cooldown_days=7)  # still PENDING, however old
