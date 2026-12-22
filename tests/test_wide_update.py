"""2,000-stock universe, 80%/70% freshness, evidence-based market condition (20-EMA + segment breadth),
3-per-type caps, swing diagnostics, next-open fills with migration, and the Rs 9,000-11,000 paper-trade band."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from scanner import data, demo, main, portfolio, report, segments, universe
from scanner import indicators as ind
from scanner import strategies as S
from scanner.config import Config
from scanner.strategies import Signal
from scanner.tracker import Tracker

ROOT = Path(__file__).resolve().parent.parent


# ------------------------------------------------------------------ config + freshness gate
def test_new_defaults():
    c = Config()
    assert c.min_fresh_share == pytest.approx(0.80) and c.partial_fresh_share == pytest.approx(0.70)
    assert c.same_day_fill is False
    assert c.max_signals["SWING"] >= 999 and c.max_tactical_total >= 999 and c.hc_max_per_day >= 999    # no caps
    assert c.enabled_styles == ("SWING", "SHORT")
    assert c.per_trade_amount == 10000 and c.per_trade_band_pct == 10


def _prices(n_fresh, n_stale, last="2026-12-16", prev="2026-12-15"):
    idx_f = pd.bdate_range(end=last, periods=5)
    idx_s = pd.bdate_range(end=prev, periods=5)
    mk = lambda idx: pd.DataFrame({"Open": 1.0, "High": 1.0, "Low": 1.0, "Close": 1.0, "Volume": 1.0}, index=idx)
    p = {f"F{i}": mk(idx_f) for i in range(n_fresh)}
    p.update({f"S{i}": mk(idx_s) for i in range(n_stale)})
    return p, mk(idx_f)


def test_freshness_gate_80_scheduled_70_last_attempt():
    cfg = Config()
    exp = pd.Timestamp("2026-12-16").date()
    prices, bench = _prices(78, 22)                       # 78% have today's candle
    assert not data.check_freshness(prices, bench, exp, cfg.min_fresh_share)["ok"]             # scheduled run: needs 80%
    g = data.check_freshness(prices, bench, exp, cfg.min_fresh_share, cfg.partial_fresh_share)  # final attempt: 70% is enough
    assert g["ok"] and g["partial"]
    prices, bench = _prices(82, 18)
    assert data.check_freshness(prices, bench, exp, cfg.min_fresh_share)["ok"]
    prices, bench = _prices(65, 35)
    assert not data.check_freshness(prices, bench, exp, cfg.min_fresh_share, cfg.partial_fresh_share)["ok"]


# ------------------------------------------------------------------ universe
def _base(n=120):
    return pd.DataFrame({"symbol": [f"N{i}" for i in range(n)], "name": [f"Nifty {i}" for i in range(n)],
                         "sector": ["Banks"] * n, "ticker": [f"N{i}.NS" for i in range(n)]})


def _write_wide(path, n=800):
    pd.DataFrame({"symbol": [f"W{i}" for i in range(n)] + ["N0"], "name": ["w"] * (n + 1), "sector": [""] * n + ["Unclassified"],
                  "ticker": [""] * (n + 1), "avg_turnover_cr": np.linspace(900, 6, n + 1),
                  "liquidity_rank": range(1, n + 2)}).to_csv(path, index=False)


def test_scan_universe_is_wide_and_keeps_nifty500(tmp_path):
    cfg = Config()
    cfg.market_universe = tmp_path / "mu.csv"
    _write_wide(cfg.market_universe)
    uni, src = universe.load_scan_universe(cfg, lambda c: (_base(), "base"))
    assert len(uni) == 801 + 119                                  # wide list + the Nifty names it did not contain
    assert uni["symbol"].is_unique and (uni["ticker"] == uni["symbol"] + ".NS").all()
    assert uni.loc[uni.symbol == "N0", "sector"].iloc[0] == "Banks"            # sector filled from the Nifty list
    assert "liquidity-ranked" in src


def test_scan_universe_falls_back_when_file_missing_or_tiny(tmp_path):
    cfg = Config()
    cfg.market_universe = tmp_path / "missing.csv"
    uni, src = universe.load_scan_universe(cfg, lambda c: (_base(), "base"))
    assert len(uni) == 120 and "unavailable" in src
    _write_wide(cfg.market_universe, n=50)
    assert len(universe.load_scan_universe(cfg, lambda c: (_base(), "base"))[0]) == 120
    cfg.wide_universe = False
    _write_wide(cfg.market_universe)
    assert len(universe.load_scan_universe(cfg, lambda c: (_base(), "base"))[0]) == 120   # SCAN_UNIVERSE=nifty500


def test_real_market_universe_file_has_what_the_loader_needs():
    wide = pd.read_csv(ROOT / "data" / "market-universe.csv")
    assert len(wide) >= 1500 and {"symbol", "liquidity_rank"} <= set(wide.columns)


# ------------------------------------------------------------------ segments
def test_segments_proxy_by_liquidity_rank(tmp_path):
    cfg = Config()
    cfg.segments_cache = tmp_path / "seg.csv"
    uni = pd.DataFrame({"symbol": [f"X{i}" for i in range(400)], "liquidity_rank": range(1, 401)})
    seg, src = segments.load_segments(uni, cfg)              # conftest blocks the network
    assert "proxy" in src
    assert seg["X0"] == "LARGE" and seg["X99"] == "LARGE" and seg["X100"] == "MID" and seg["X249"] == "MID" and seg["X250"] == "SMALL"


def test_segments_from_nse_lists_then_cache(tmp_path, monkeypatch):
    cfg = Config()
    cfg.segments_cache = tmp_path / "seg.csv"
    lists = {segments.INDEX_LISTS["LARGE"]: [f"L{i}" for i in range(100)],
             segments.INDEX_LISTS["MID"]: [f"M{i}" for i in range(150)],
             segments.INDEX_LISTS["SMALL"]: [f"S{i}" for i in range(250)]}
    monkeypatch.setattr(segments, "fetch_index_list", lambda url: lists[url])
    uni = pd.DataFrame({"symbol": ["L1", "M1", "S1", "Z9"]})
    seg, src = segments.load_segments(uni, cfg)
    assert seg == {"L1": "LARGE", "M1": "MID", "S1": "SMALL", "Z9": "SMALL"} and "NSE" in src and cfg.segments_cache.exists()

    def boom(url):
        raise RuntimeError("blocked")
    monkeypatch.setattr(segments, "fetch_index_list", boom)
    seg, src = segments.load_segments(uni, cfg)              # download blocked: last good lists are reused
    assert seg["M1"] == "MID" and "cached" in src


# ------------------------------------------------------------------ breadth by segment
def _ready(n, up_share):
    out = {}
    for i in range(n):
        out[f"S{i}"] = ind.add_indicators(demo.trend_series(100 + i, drift=0.0008 if i < n * up_share else -0.0008))
    return out


def test_breadth_by_segment_and_20ema():
    ready = _ready(90, 0.5)
    seg = {s: ("LARGE" if i < 30 else "MID" if i < 60 else "SMALL") for i, s in enumerate(ready)}
    b = S.compute_breadth(ready, seg, min_segment=20)
    assert set(b["segments"]) == {"LARGE", "MID", "SMALL"} and b["segments"]["LARGE"]["n"] == 30
    assert all(0 <= v["pct20"] <= 100 and 0 <= v["pct50"] <= 100 for v in b["segments"].values()) and 0 <= b["pct20"] <= 100
    small = S.compute_breadth(ready, {s: ("LARGE" if i < 70 else "MID") for i, s in enumerate(ready)}, min_segment=25)
    assert set(small["segments"]) == {"LARGE"}                # MID has only 20 stocks: not reported on a handful of names
    assert "segments" not in S.compute_breadth(ready)


# ------------------------------------------------------------------ the market statement follows the conditions met
def _bench(tail):
    close = np.concatenate([np.linspace(100, 150, 250), np.linspace(150, tail, 8)])
    return pd.DataFrame({"Close": close}, index=pd.bdate_range(end="2026-12-16", periods=len(close)))


BREADTH_MIXED = {"pct20": 34.0, "pct50": 46.0, "pct200": 47.0, "highs": 11, "lows": 13, "n": 296, "adv": 80, "dec": 216,
                 "segments": {"LARGE": {"n": 100, "pct20": 40.0, "pct50": 52.0, "pct200": 60.0, "adv": 30, "dec": 70},
                              "MID": {"n": 80, "pct20": 33.0, "pct50": 41.0, "pct200": 45.0, "adv": 20, "dec": 60},
                              "SMALL": {"n": 116, "pct20": 28.0, "pct50": 33.0, "pct200": 40.0, "adv": 30, "dec": 86}}}


def test_old_score_said_bullish_new_statement_is_sideways():
    bench = _bench(148.0)                                    # Nifty still above 50/200-EMA but below its 20-EMA
    c = bench["Close"]
    assert float(c.iloc[-1]) < float(ind.ema(c, 20).iloc[-1]) and float(c.iloc[-1]) > float(ind.ema(c, 50).iloc[-1])
    old = S.regime_level(float(c.iloc[-1]), float(ind.ema(c, 50).iloc[-1]), float(ind.ema(c, 200).iloc[-1]), pct50=46.0, vix=14.8)
    assert old[0] == "BULL"                                  # the 3-part score alone would have said bullish
    r = S.market_regime(bench, BREADTH_MIXED, 35.0, vix=14.8)
    assert r["level"] == "SIDEWAYS" and r["state"] == "NEUTRAL"
    assert (r["met"], r["total"]) == (5, 10)
    ok = {x["key"]: x["ok"] for x in r["conditions"]}
    assert ok["n20"] is False and ok["n50"] and ok["n200"] and ok["b50_LARGE"] and not ok["b50_MID"] and not ok["b50_SMALL"]
    assert ok["b20"] is False and ok["ad"] is False and ok["vix"] is True
    line = report._regime_line(r)
    assert "NEUTRAL" in line and "5 of 10 conditions met" in line and "❌ Nifty above its 20-EMA" in line
    assert "Large 52% / 40%" in line and "Small 33% / 28%" in line and "BULLISH" not in line


def test_strong_conditions_give_bullish_and_weak_give_bearish():
    good = {"pct20": 75.0, "pct50": 72.0, "pct200": 70.0, "highs": 40, "lows": 2, "n": 300, "adv": 220, "dec": 80,
            "segments": {k: {"n": 100, "pct20": 75.0, "pct50": 72.0, "pct200": 70.0, "adv": 70, "dec": 30} for k in ("LARGE", "MID", "SMALL")}}
    r = S.market_regime(_bench(158.0), good, 35.0, vix=13.0)
    assert r["level"] in ("BULL", "STRONG_BULL") and r["state"] == "BULL" and r["met"] == r["total"] == 10
    assert "BULLISH" in report._regime_line(r)
    down = np.concatenate([np.linspace(150, 100, 250), np.linspace(100, 80, 8)])
    bench = pd.DataFrame({"Close": down}, index=pd.bdate_range(end="2026-12-16", periods=len(down)))
    bad = {"pct20": 10.0, "pct50": 12.0, "pct200": 15.0, "highs": 1, "lows": 80, "n": 300, "adv": 40, "dec": 250,
           "segments": {k: {"n": 100, "pct20": 10.0, "pct50": 12.0, "pct200": 15.0, "adv": 10, "dec": 80} for k in ("LARGE", "MID", "SMALL")}}
    r = S.market_regime(bench, bad, 35.0, vix=26.0)
    assert r["state"] == "BEAR" and r["level"] in ("BEAR", "STRONG_BEAR") and r["met"] <= 2


def test_label_is_capped_by_the_checklist():
    assert S.align_level("STRONG_BULL", 9, 10) == "STRONG_BULL"
    assert S.align_level("STRONG_BULL", 7, 10) == "BULL"
    assert S.align_level("BULL", 5, 10) == "SIDEWAYS"
    assert S.align_level("BEAR", 7, 10) == "SIDEWAYS"
    assert S.align_level("STRONG_BEAR", 3, 10) == "BEAR"
    assert S.align_level("BULL", 1, 4) == "BULL"             # too few known conditions: no cap


def test_regime_level_is_unchanged_without_the_new_inputs():
    assert S.regime_level(110, 105, 100, pct50=70, vix=14)[0] == "STRONG_BULL"
    assert S.regime_level(110, 105, 100, pct50=70, vix=14, e20=108, pct20=70)[0] == "STRONG_BULL"
    assert S.regime_level(110, 105, 100, pct50=50, vix=14, e20=112, pct20=20)[1] == S.regime_level(110, 105, 100, pct50=50, vix=14)[1] - 2


# ------------------------------------------------------------------ 3 per type, swing diagnostics, watch
def _sig(symbol, style, score, issue="2026-12-16"):
    return Signal(symbol, symbol, style, "x", issue, 100.0, 95.0, 110.0, 102.0, 15, score)


def test_three_ideas_of_each_type():
    sigs = [_sig(f"{st}{i}", st, 90 - i) for st in ("SWING", "SHORT", "MID", "LONG") for i in range(6)]
    import dataclasses
    top = S.pick_top(sigs, dataclasses.replace(Config(), max_signals={"SWING": 3, "SHORT": 3, "MID": 3, "LONG": 3}, max_tactical_total=9), {})
    for st in ("SWING", "SHORT", "MID", "LONG"):
        assert sum(1 for s in top if s.style == st) == 3
    assert len(top) == 12
    assert len(S.pick_top(sigs, Config(), {})) == 24                      # default: no cap, everything that passed


def test_swing_funnel_counts_are_a_funnel():
    uni = demo.universe()
    prices, bench = demo.load_market(uni)
    cfg = Config()
    _sigs, _c, ctx, n = S.scan_universe(prices, dict(zip(uni.symbol, uni.name)), bench, S.market_regime(bench), cfg)
    counts = [ctx.diag["SWING"].get(k, 0) for k, _l in S.SWING_STAGES]
    assert counts[0] > 0 and all(a >= b for a, b in zip(counts, counts[1:]))
    assert ctx.diag["_universe"]["ready"] == n
    f = S.build_funnel(ctx, _sigs, _sigs, _sigs, _sigs, [], {"candidates": 3, "checked": 2, "passed": 1})
    assert [s[0] for s in f["SWING"]["stages"]] == [k for k, _l in S.SWING_STAGES] and f["LONG"]["candidates"] == 3


def test_why_block_names_the_rule_that_stopped_everything():
    f = {"stages": [["eligible", "passed the filters", 800], ["uptrend", "in an uptrend (close > 50-EMA)", 300],
                    ["breakout", "closed above the 20-day high today", 0]],
         "signals": 0, "after_cooldown": 0, "after_market": 0, "after_sector": 0, "picked": 0}
    t = report._why_block("SWING", f, 0, 3)
    assert "800 passed the filters → 300 in an uptrend → 0 closed above the 20-day high today" in t and "Nothing got past" in t
    f2 = {"stages": [["eligible", "e", 5]], "signals": 4, "after_cooldown": 3, "after_market": 1, "after_sector": 1, "picked": 0}
    t2 = report._why_block("SHORT", f2, 0, 3)
    assert "1 in cooldown" in t2 and "2 held back by the market filter" in t2


def test_swing_watch_fills_only_the_empty_slots():
    cfg = Config()
    watch = [{"symbol": f"W{i}", "score": 90 - i} for i in range(6)]
    assert [w["symbol"] for w in S.pick_watch(watch, [], cfg)] == ["W0", "W1", "W2"]
    two = [_sig("A", "SWING", 80), _sig("B", "SWING", 79)]
    assert len(S.pick_watch(watch, two, cfg)) == 1                                  # 2 real signals + 1 watch = 3 lines
    assert S.pick_watch(watch, [_sig(f"A{i}", "SWING", 80) for i in range(3)], cfg) == []
    assert S.pick_watch(watch, [], cfg, state="BEAR") == []
    assert [w["symbol"] for w in S.pick_watch(watch, [_sig("W0", "SHORT", 80)], cfg)] == ["W1", "W2", "W3"]   # already picked elsewhere


def test_watch_is_display_only_and_never_logged(tmp_path, fake_telegram):
    log = tmp_path / "log.csv"
    assert main.main(["scan", "--demo", "--no-news", "--log", str(log)]) == 0
    text = "\n".join(fake_telegram)
    assert "Why fewer than 3 per type" in text and "SWING WATCH" in text
    logged = pd.read_csv(log)
    assert (logged["status"] == "PENDING").all()                                              # next-open: nothing is filled on the issue day


def test_short_is_not_red_anywhere():
    assert report.STYLE_META["SHORT"][0] != "🔴" and report.STYLE_META["SHORT"][1] == "SHORT TERM"
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert ".badge.SHORT{background:#e5484d22" not in html and "badge.SHORT" in html


# ------------------------------------------------------------------ next-open fills + migration
def _bars(rows, start="2026-01-05"):
    idx = pd.bdate_range(start, periods=len(rows))
    return pd.DataFrame(rows, columns=["Open", "High", "Low", "Close"], index=idx).assign(Volume=1e6)


BARS = _bars([(100, 100.5, 99.5, 100),            # issue day
              (101, 103, 100, 102),               # next open 101 (below the 102 skip level)
              (102, 111, 101, 110)])              # target 110 hit


def test_same_day_log_is_migrated_to_the_real_next_open_rule(tmp_path):
    path = tmp_path / "log.csv"
    old = Tracker(path, 0.0, same_day=True)
    old.add([_sig("AAA", "SWING", 80, "2026-01-05")])
    old.update({"AAA": BARS})
    old.save()
    row = old.df.iloc[0]
    assert row["fill_date"] == "2026-01-05" and row["fill_price"] == 100.0 and row["r_gross"] == pytest.approx(2.0)   # the unrealistic fill

    t = Tracker(path, 0.0, same_day=False)
    changed = t.update({"AAA": BARS})
    row = t.df.iloc[0]
    assert changed >= 1 and row["status"] == "CLOSED_TARGET"
    assert row["fill_date"] == "2026-01-06" and row["fill_price"] == 101.0                    # next session's OPEN
    assert row["r_gross"] == pytest.approx((110 - 101) / (101 - 95)) and "re-filled" in row["notes"]
    assert t.migrate_to_next_open() == 0                                                      # idempotent
    t.update({"AAA": BARS})
    assert t.df.iloc[0]["fill_price"] == 101.0


def test_migration_puts_a_just_issued_trade_back_to_pending_and_skips_gaps(tmp_path):
    path = tmp_path / "log.csv"
    old = Tracker(path, 0.0, same_day=True)
    old.add([_sig("AAA", "SWING", 80, "2026-01-05")])
    old.update({"AAA": BARS.iloc[:1]})
    old.save()
    assert old.df.iloc[0]["status"] == "OPEN"
    t = Tracker(path, 0.0, same_day=False)
    t.update({"AAA": BARS.iloc[:1]})                          # issued today: nothing has traded yet
    assert t.df.iloc[0]["status"] == "PENDING" and pd.isna(t.df.iloc[0]["fill_price"])
    gap = _bars([(100, 100.5, 99.5, 100), (106, 107, 105, 106)])          # opens above the 102 skip level
    t.update({"AAA": gap})
    assert t.df.iloc[0]["status"] == "INVALID"


def test_same_day_mode_is_still_available_and_not_migrated(tmp_path):
    t = Tracker(tmp_path / "log.csv", 0.0, same_day=True)
    t.add([_sig("AAA", "SWING", 80, "2026-01-05")])
    t.update({"AAA": BARS})
    assert t.migrate_to_next_open() == 0 and t.df.iloc[0]["fill_price"] == 100.0


# ------------------------------------------------------------------ paper-trade amount band
@pytest.mark.parametrize("price,qty", [(100.0, 100), (2662.0, 4), (2050.1, 5), (1126.6, 9), (430.0, 23), (51.0, 196), (5400.0, 2), (3333.0, 3)])
def test_paper_trade_amount_lands_in_the_band(price, qty):
    q = portfolio._qty(10000, price, 10)
    assert q == qty and 9000 <= q * price <= 11000 and portfolio.in_band(q, price, 10000, 10)


def test_expensive_stock_is_still_bought_as_one_share_and_flagged():
    assert portfolio._qty(10000, 25460.0, 10) == 1 and not portfolio.in_band(1, 25460.0, 10000, 10)
    assert portfolio._qty(10000, 7000.0, 10) == 1                 # one share 7,000 (below the band) beats two at 14,000
    assert portfolio._qty(10000, 0.0, 10) == 0


def test_portfolio_reports_band_and_oversized():
    cfg = Config()
    cols = ["signal_id", "symbol", "style", "status", "fill_date", "fill_price", "exit_date", "exit_price", "stop", "entry", "score", "r_net"]
    rows = [["a", "A", "SWING", "OPEN", "2026-12-01", 2662.0, None, None, 2400.0, 2662.0, 70, None],
            ["b", "B", "SHORT", "OPEN", "2026-12-01", 25460.0, None, None, 23000.0, 25460.0, 70, None]]
    idx = pd.bdate_range("2026-12-01", periods=5)
    px = lambda v: pd.DataFrame({"Open": v, "High": v, "Low": v, "Close": v, "Volume": 1e6}, index=idx)
    pf = portfolio.build(pd.DataFrame(rows, columns=cols), {"A": px(2662.0), "B": px(25460.0)}, cfg, "2026-12-05")
    assert pf["rules"]["per_trade_min"] == 9000 and pf["rules"]["per_trade_max"] == 11000 and pf["rules"]["oversized"] == 1
    assert pf["alloc"]["a"]["qty"] == 4 and pf["alloc"]["a"]["in_band"] is True
    assert pf["alloc"]["b"]["qty"] == 1 and pf["alloc"]["b"]["in_band"] is False
