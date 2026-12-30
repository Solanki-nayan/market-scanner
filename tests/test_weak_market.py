import pandas as pd
from types import SimpleNamespace as NS
from scanner import strategies as S
from scanner.config import Config
from scanner.tracker import Tracker, simulate


def sig(style="SWING", score=80, rs=92, r63=0.12, beats=1.0):
    return NS(style=style, score=score, feat={"rs_rank": rs, "ret63": r63, "beats_sector": beats}, reasons=[])


def test_bear_blocks_ordinary_but_lets_leaders_through():
    cfg = Config()
    ordinary, leader = sig(rs=60, r63=0.01), sig()
    kept, dropped = S.apply_regime([ordinary, leader], {"state": "BEAR"}, cfg)
    assert kept == [leader] and dropped == 1 and leader.feat["weak_mkt_leader"] == 1.0
    assert any("smaller position" in r for r in leader.reasons)


def test_leader_needs_all_conditions():
    cfg = Config()
    assert not S.is_weak_market_leader(sig(r63=-0.02), cfg)          # not up in absolute terms
    assert not S.is_weak_market_leader(sig(beats=0.0), cfg)          # lagging its sector
    assert not S.is_weak_market_leader(sig(score=60), cfg)


def test_bull_untouched_and_backtest_rule_unchanged():
    cfg = Config()
    assert S.regime_blocks("SWING", 80, "BEAR", cfg) is True          # no leader flag: old rule exactly
    kept, _ = S.apply_regime([sig(rs=50, r63=0)], {"state": "BULL"}, cfg)
    assert len(kept) == 1


def test_fading_signs_downgrade_signal():
    up = pd.Series([100 + i * 0.5 for i in range(60)])
    assert S.fading_signs(up, 70, 13) == []
    down = pd.concat([up, pd.Series([up.iloc[-1] * (1 - 0.012 * i) for i in range(1, 8)])], ignore_index=True)
    assert len(S.fading_signs(down, 30, 13)) >= 2


def test_market_exit_sells_next_open_with_reason(tmp_path):
    idx = pd.bdate_range("2026-12-01", periods=8)
    df = pd.DataFrame({"Open": [100.0] * 8, "High": [101.0] * 8, "Low": [99.0] * 8, "Close": [100.0] * 8, "Volume": [1e6] * 8}, index=idx)
    t = Tracker(tmp_path / "log.csv")
    t.df = pd.DataFrame([{"signal_id": "x", "symbol": "ABC", "style": "SWING", "status": "OPEN", "issue_date": "2026-12-01", "fill_date": "2026-12-02",
                          "entry": 100.0, "stop": 95.0, "target": 120.0, "chase_limit": 103.0, "max_hold": 30, "fill_price": 100.0}]).reindex(columns=t.df.columns)
    for c in ("thesis_date", "thesis"):
        t.df[c] = t.df[c].astype(object)
    assert t.exit_all_open("2026-12-04", "market stayed BEAR for 7 days") == 1
    row = t.df.iloc[0].to_dict()
    out = simulate(row, df[df.index > pd.Timestamp("2026-12-01")], 0.3)
    assert out["exit_reason"] == "MARKET" and out["exit_date"] == "2026-12-07"


def _reg(state, oks):
    return {"state": state, "close": 25000.0, "ema50": 25500.0, "ema200": 24500.0,
            "conditions": [{"ok": o} for o in oks]}


def test_confidence_bull_bear_neutral():
    r = S.add_confidence(_reg("BULL", [True] * 9 + [False]))
    assert r["confidence"] == 90 and r["confidence_label"] == "High" and r["state"] == "BULL"
    r = S.add_confidence(_reg("BULL", [True] * 5 + [False] * 4))
    assert r["confidence"] == 56 and r["confidence_label"] == "Medium"
    r = S.add_confidence(_reg("BEAR", [False] * 8 + [True] * 2))
    assert r["confidence"] == 80
    r = S.add_confidence(_reg("NEUTRAL", [True] * 5 + [False] * 5))
    assert r["confidence"] == 100
    assert "200-EMA" in r["flip_note"]


def test_confidence_counts_extras_and_never_changes_state():
    base = _reg("BULL", [True] * 4)
    r = S.add_confidence(base, [{"key": "m", "label": "Midcap 100 index above its 50-EMA", "ok": False}])
    assert r["confidence"] == 80 and r["state"] == "BULL" and len(r["extra_conditions"]) == 1
    assert S.add_confidence({"state": "UNKNOWN", "conditions": []}).get("confidence") is None
