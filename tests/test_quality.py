"""Accuracy features: de-duplication, sector caps, breadth, corporate-action rescale, trailing stop, alpha, news."""
import numpy as np
import pandas as pd
import pytest

from scanner import demo, indicators as ind, news, strategies as S
from scanner.config import Config
from scanner.strategies import Signal
from scanner.tracker import Tracker, simulate

CFG = Config()


def sig(symbol, style="SWING", score=80.0, entry=100.0):
    return Signal(symbol=symbol, name=symbol, style=style, setup=f"{style} setup", issue_date="2026-01-02", entry=entry,
                  stop=entry * 0.95, target=entry * 1.1, chase_limit=entry * 1.02, max_hold=10, score=score)


# ---------------------------------------------------------------- pick_top
def test_one_tactical_idea_per_stock_with_also_list():
    picked = S.pick_top([sig("AAA", "SWING", 90), sig("AAA", "SHORT", 85), sig("AAA", "MID", 70),
                         sig("BBB", "SHORT", 80)], CFG)
    tactical = {s.symbol: s for s in picked}
    assert len(picked) == 2 and tactical["AAA"].style == "SWING" and tactical["AAA"].also == ["MID", "SHORT"]
    assert tactical["BBB"].also == []


def test_long_idea_is_kept_separately_but_flagged():
    picked = S.pick_top([sig("AAA", "SWING", 90), sig("AAA", "LONG", 88)], CFG)
    assert sorted(s.style for s in picked) == ["LONG", "SWING"]
    assert all(s.also for s in picked)


def test_sector_and_total_caps():
    sectors = {f"S{i}": ("Banks" if i < 5 else f"Sector{i}") for i in range(12)}
    sigs = [sig(f"S{i}", "SWING", 95 - i) for i in range(12)]
    import dataclasses
    capped = dataclasses.replace(CFG, max_per_sector=2, max_signals={"SWING": 3, "SHORT": 3, "MID": 3, "LONG": 3})
    picked = S.pick_top(sigs, capped, sectors)
    assert sum(1 for s in picked if sectors[s.symbol] == "Banks") == 2   # max 2 banks when the cap is set
    assert len(picked) <= 3
    assert len(S.pick_top(sigs, CFG, sectors)) == 12                      # default: no cap at all
    cfg = Config()
    cfg.max_signals = {"SWING": 20, "SHORT": 20, "MID": 20, "LONG": 20}
    cfg.max_tactical_total = 5
    assert len(S.pick_top(sigs, cfg, {})) == 5                                            # total tactical cap
    assert S.pick_top(sigs, cfg, {})[0].score == 95                                       # best first


def test_pick_top_empty_sector_means_no_cap():
    sigs = [sig(f"S{i}", "SWING", 90 - i) for i in range(3)]
    assert len(S.pick_top(sigs, CFG, {})) == 3


# ---------------------------------------------------------- regime / breadth
def test_breadth_downgrades_bull_to_neutral_only_when_weak():
    assert S.classify_regime(110, 105, 100, pct50=60) == "BULL"
    assert S.classify_regime(110, 105, 100, pct50=20) == "NEUTRAL"      # strong index, weak breadth
    assert S.classify_regime(110, 105, 100, pct50=None) == "BULL"
    assert S.classify_regime(95, 105, 100, pct50=10) == "BEAR"          # below the 200-EMA stays BEAR
    assert S.classify_regime(102, 105, 100, pct50=80) == "NEUTRAL"


def test_compute_breadth_counts_new_highs_and_lows():
    ready = {}
    for i in range(60):
        d = ind.add_indicators(demo.trend_series(100 + i, drift=0.0008 if i < 40 else -0.0008))
        ready[f"S{i}"] = d
    b = S.compute_breadth(ready)
    assert b["n"] == 60 and 0 <= b["pct50"] <= 100 and 0 <= b["pct200"] <= 100
    assert b["highs"] >= 0 and b["lows"] >= 0
    assert S.compute_breadth({k: ready[k] for k in list(ready)[:10]}) is None   # too few stocks to call it breadth


def test_scan_universe_sets_breadth_and_logs_features():
    uni = demo.universe()
    prices, bench = demo.load_market(uni)
    sigs, _c, ctx, _n = S.scan_universe(prices, dict(zip(uni.symbol, uni.name)), bench, S.market_regime(bench), CFG)
    assert ctx.regime["breadth"] and ctx.regime["breadth"]["n"] > 40
    s = next(x for x in sigs if x.style != "LONG")
    assert {"rs_rank", "vol_ratio", "rsi", "atr_pct", "regime", "breadth_pct"} <= set(s.feat)


# ------------------------------------------------------------- tracker
def bars(rows, start="2026-01-05"):
    idx = pd.bdate_range(start, periods=len(rows))
    return pd.DataFrame(rows, columns=["Open", "High", "Low", "Close"], index=idx).assign(Volume=1e6)


def test_corporate_action_rescales_levels_instead_of_fake_stop(tmp_path):
    t = Tracker(tmp_path / "log.csv", 0.0)
    t.add([sig("SPLIT")])                                            # logged at ~100, stop 95, target 110
    d = bars([(20, 20.5, 19.5, 20),                                  # issue day, now shown split-adjusted (1:5)
              (20.2, 20.6, 19.9, 20.4), (20.4, 21.0, 20.3, 20.9)], start="2026-01-02")
    t.update({"SPLIT": d})
    row = t.df.iloc[0]
    assert row["status"] == "OPEN" and row["fill_price"] == pytest.approx(20.2)
    assert row["stop"] == pytest.approx(19.0) and row["target"] == pytest.approx(22.0) and row["entry"] == pytest.approx(20.0)
    assert "rescaled" in row["notes"]
    t.update({"SPLIT": d})                                           # idempotent: no second rescale
    assert t.df.iloc[0]["stop"] == pytest.approx(19.0)


def test_small_price_differences_do_not_rescale(tmp_path):
    t = Tracker(tmp_path / "log.csv", 0.0)
    t.add([sig("OK")])
    d = bars([(100.1, 100.5, 99.5, 100.2), (100, 103, 99, 102), (102, 111, 101, 110)], start="2026-01-02")
    t.update({"OK": d})
    assert t.df.iloc[0]["stop"] == 95.0 and "rescaled" not in str(t.df.iloc[0]["notes"])


def test_trailing_stop_ratchets_up_and_never_down():
    later = bars([(100, 103, 99, 102), (106, 112, 105.5, 110), (110, 111, 104, 105)])
    trail = pd.Series([90.0, 105.0, 98.0], index=later.index)       # last value lower: must NOT loosen the stop
    sd = {"stop": 90.0, "target": 200.0, "chase_limit": 102.0, "max_hold": 20}
    out = simulate(sd, later, 0.0, trail)
    assert out["status"] == "CLOSED_STOP" and out["exit_price"] == 105.0 and out["r_gross"] == pytest.approx(0.5)
    assert simulate(sd, later, 0.0, None)["status"] == "OPEN"        # without trailing it would still be open


def test_mid_signals_use_trailing_stop_in_the_tracker(tmp_path):
    t = Tracker(tmp_path / "log.csv", 0.0, trail_lookback=3)
    s = sig("MIDX", "MID")
    s.stop, s.target, s.max_hold = 80.0, 200.0, 50
    t.add([s])
    rows = [(100, 101, 99, 100), (100, 103, 99, 102), (102, 112, 101, 111), (111, 120, 110, 119),
            (119, 121, 117, 120), (120, 121, 100, 101)]
    d = bars(rows, start="2026-01-02")
    t.update({"MIDX": d})
    row = t.df.iloc[0]
    assert row["status"] == "CLOSED_STOP" and row["exit_price"] > 80.0   # trailed up, so the loss is far smaller than the fixed stop
    assert row["r_net"] > -1.0


def test_alpha_vs_benchmark_and_stats(tmp_path):
    t = Tracker(tmp_path / "log.csv", 0.0)
    t.add([sig("WIN")])
    d = bars([(100, 101, 99, 100), (100, 103, 99, 102), (102, 111, 101, 110)], start="2026-01-02")
    bench = bars([(1000, 1005, 995, 1000), (1000, 1010, 998, 1005), (1005, 1030, 1000, 1020)], start="2026-01-02")
    t.update({"WIN": d}, bench)
    r = t.df.iloc[0]
    assert r["status"] == "CLOSED_TARGET"
    assert r["stock_ret_pct"] == pytest.approx(10.0) and r["bench_ret_pct"] == pytest.approx(2.0)
    assert r["alpha_pct"] == pytest.approx(8.0)
    al = t.stats()["alpha"]
    assert al["n"] == 1 and al["avg"] == pytest.approx(8.0) and al["beat_pct"] == 100.0


def test_logged_features_survive_save_and_reload(tmp_path):
    s = sig("FEAT")
    s.feat = {"rs_rank": 91.5, "vol_ratio": 2.1, "rsi": 61.0, "atr_pct": 2.2, "regime": "BULL", "breadth_pct": 55.0}
    s.sector, s.also, s.news_tag, s.news_events = "Banks", ["SHORT"], "positive", ["stock split"]
    t = Tracker(tmp_path / "log.csv", 0.0)
    t.add([s])
    t.save()
    r = Tracker(tmp_path / "log.csv", 0.0).df.iloc[0]
    assert (r["regime"], r["sector"], r["also"], r["news_tag"]) == ("BULL", "Banks", "SHORT", "positive")
    assert r["rs_rank"] == 91.5 and r["breadth_pct"] == 55.0 and "event: stock split" in r["notes"]


def test_old_log_without_new_columns_still_loads(tmp_path):
    old = pd.DataFrame([{"signal_id": "x", "issue_date": "2026-01-02", "symbol": "OLD", "name": "Old", "style": "SWING",
                         "setup": "t", "status": "OPEN", "entry": 100, "stop": 95, "target": 110, "chase_limit": 102,
                         "max_hold": 10, "score": 80, "fill_date": "2026-01-05", "fill_price": 100.0}])
    old.to_csv(tmp_path / "log.csv", index=False)
    t = Tracker(tmp_path / "log.csv", 0.0)
    assert len(t.df) == 1 and "alpha_pct" in t.df.columns and t.stats()["open"] == 1


# ------------------------------------------------------------------ news
def test_news_is_warning_only_and_finds_corporate_events(monkeypatch):
    titles = ["Bosch announces stock split and bonus issue; record date fixed", "Shares surge on strong results"]
    assert news.find_events(titles) == ["stock split", "bonus issue", "record date"]
    s = sig("NEWS", score=80.0)
    monkeypatch.setattr(news, "google_news", lambda q, n=8: [{"title": t, "source": "x", "link": ""} for t in titles])
    monkeypatch.setattr(news.time, "sleep", lambda s: None)
    news.tag_signals([s], CFG)
    assert s.score == 80.0                                   # the score is never changed by headlines
    assert "stock split" in s.news_events and s.news_tag in ("positive", "neutral", "negative")
