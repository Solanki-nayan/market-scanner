import dataclasses

import numpy as np
import pandas as pd

from scanner import backtest as bt, demo, disclosed, fundamentals as F, indicators as ind, report, strategies as S
from scanner.config import Config
from scanner.tracker import Tracker

CFG = Config()
OFF = dataclasses.replace(CFG, use_extra_filters=False)
PB = dataclasses.replace(CFG, enable_pullback=True)
PB_OFF = dataclasses.replace(PB, use_extra_filters=False)
BENCH = demo.bench_series()


def _ctx(sym="X", rs=90.0, state="BULL"):
    return S.Context(regime={"state": state}, bench_ret63=0.0, bench_ret126=0.0, rs_rank={sym: rs})


def _prep(df):
    return ind.add_indicators(df)


# ---------------------------------------------------------------- indicators
def test_adx_high_in_trend_low_in_chop():
    n = 300
    idx = pd.bdate_range("2024-01-01", periods=n)
    up = pd.Series(np.linspace(100, 220, n), index=idx)
    trend = pd.DataFrame({"Open": up, "High": up * 1.01, "Low": up * 0.99, "Close": up, "Volume": 1e6})
    chop_c = pd.Series(100 + 2 * np.sin(np.arange(n) / 2.0), index=idx)
    chop = pd.DataFrame({"Open": chop_c, "High": chop_c * 1.01, "Low": chop_c * 0.99, "Close": chop_c, "Volume": 1e6})
    assert ind.adx(trend).iloc[-1] > 40
    assert ind.adx(chop).iloc[-1] < 20
    assert 0 <= ind.adx(trend).dropna().min() and ind.adx(trend).max() <= 100


def test_pivots_have_no_lookahead():
    d = demo.breakout_series(5)
    full = ind.pivot_highs(d["High"])
    cut = ind.pivot_highs(d["High"].iloc[:-10])
    # a pivot found with data cut at T must equal the one found later (confirmed pivots never change)
    common = cut.dropna().index
    assert (full.loc[common] == cut.loc[common]).all()
    assert full.iloc[-3:].isna().all()          # the last k bars can never be a confirmed pivot


def test_failed_breakout_counter():
    d = _prep(demo.trend_series(3, 0.001))
    d = d.copy()
    i = len(d) - 4
    d.iloc[i, d.columns.get_loc("High")] = d["hh20_prev"].iloc[i] * 1.01
    d.iloc[i, d.columns.get_loc("Close")] = d["hh20_prev"].iloc[i] * 0.995
    assert ind.failed_breakouts(d) >= 1


# -------------------------------------------------------------------- filters
def test_breakout_rejected_when_it_recently_failed():
    d = _prep(demo.breakout_series(5))
    assert S.swing_breakout("X", "X", d, None, _ctx(), CFG) is not None
    d2 = d.copy()
    i = len(d2) - 4
    d2.iloc[i, d2.columns.get_loc("High")] = d2["hh20_prev"].iloc[i] * 1.01
    d2.iloc[i, d2.columns.get_loc("Close")] = d2["hh20_prev"].iloc[i] * 0.99
    assert S.swing_breakout("X", "X", d2, None, _ctx(), CFG) is None
    assert S.swing_breakout("X", "X", d2, None, _ctx(), OFF) is not None   # only the extra filter removed it


def test_breakout_needs_a_prior_squeeze():
    d = _prep(demo.breakout_series(5)).copy()
    d.iloc[-1, d.columns.get_loc("bbw_min10")] = 1.6
    assert S.swing_breakout("X", "X", d, None, _ctx(), CFG) is None
    assert S.swing_breakout("X", "X", d, None, _ctx(), OFF) is not None


def test_pullback_and_momentum_need_real_trend_adx():
    d = _prep(demo.pullback_series(5)).copy()
    assert S.swing_pullback("X", "X", d, None, _ctx(), PB) is not None
    assert S.swing_pullback("X", "X", d, None, _ctx(), CFG) is None            # switched off by default
    d.iloc[-1, d.columns.get_loc("adx")] = 12.0
    assert S.swing_pullback("X", "X", d, None, _ctx(), PB) is None
    assert S.swing_pullback("X", "X", d, None, _ctx(), PB_OFF) is not None
    m = _prep(demo.momentum_series(4)).copy()
    m.iloc[-1, m.columns.get_loc("adx")] = 12.0
    assert S.short_term_momentum("X", "X", m, None, _ctx(rs=90), CFG) is None


def test_target_is_capped_below_overhead_resistance_or_rejected():
    d = _prep(demo.breakout_series(5))
    sig = S.swing_breakout("X", "X", d, None, _ctx(), CFG)
    res = ind.nearest_resistance(d, sig.entry)
    if res is not None:
        assert sig.target <= res
    assert sig.rr >= CFG.min_rr
    assert "adx" in sig.feat and "bbw_ratio" in sig.feat and "acc20" in sig.feat


# --------------------------------------------------------------------- regime
def test_five_levels_and_state_is_never_looser_than_the_gate():
    assert S.regime_level(110, 105, 100, pct50=70, vix=14)[0] == "STRONG_BULL"
    assert S.regime_level(110, 105, 100, pct50=50, vix=14)[0] == "BULL"
    assert S.regime_level(110, 105, 100, pct50=30, vix=25)[0] == "SIDEWAYS"
    assert S.regime_level(98, 105, 100, pct50=30)[0] in ("BEAR", "STRONG_BEAR")
    assert S.regime_level(90, 100, 105, pct50=15, vix=30)[0] == "STRONG_BEAR"
    rng = np.random.default_rng(1)
    for _ in range(300):
        c, e50, e200 = rng.uniform(80, 120, 3)
        p, v = rng.uniform(0, 100), rng.choice([None, 12.0, 30.0])
        st, lv, _ = S.regime_state(c, e50, e200, p, v)
        gate = S.classify_regime(c, e50, e200, p)
        assert S._STATE_ORDER[st] <= S._STATE_ORDER[gate]
        assert S._STATE_ORDER[st] <= S._STATE_ORDER[S.LEVEL_TO_STATE[lv]]


def test_high_vix_downgrades_and_cuts_risk():
    c = BENCH["Close"]
    base = S.market_regime(BENCH, {"pct50": 55.0, "pct200": 60, "highs": 1, "lows": 1, "n": 100}, 35.0, vix=14.0)
    scared = S.market_regime(BENCH, {"pct50": 55.0, "pct200": 60, "highs": 1, "lows": 1, "n": 100}, 35.0, vix=31.0)
    assert S._STATE_ORDER[scared["state"]] <= S._STATE_ORDER[base["state"]]
    assert S.risk_multiplier({"state": "BULL", "vix": 31.0}, CFG, "SWING") == CFG.vix_risk_factor
    assert S.risk_multiplier({"state": "BULL", "vix": 15.0}, CFG, "SWING") == 1.0
    assert S.risk_multiplier({"state": "NEUTRAL", "vix": 15.0}, CFG, "SWING") == CFG.neutral_regime_risk_factor
    assert S.risk_multiplier({"state": "BEAR", "vix": 40.0}, CFG, "LONG") == 1.0


# -------------------------------------------------------------------- sectors
def _sector_frames(n_days=8):
    idx = pd.bdate_range("2025-01-01", periods=n_days)
    syms, sectors, data = [], {}, {}
    rng = np.random.default_rng(0)
    for k, strength in enumerate([0.04, 0.02, 0.0, -0.02, -0.04]):
        for j in range(4):
            s = f"S{k}{j}"
            sectors[s] = f"Sec{k}"
            data[s] = strength + rng.normal(0, 0.001, n_days)
    df = pd.DataFrame(data, index=idx)
    return {w: df for w in S.SECTOR_WEIGHTS}, sectors


def test_sector_ranking_orders_sectors_and_needs_enough_stocks():
    rets, sectors = _sector_frames()
    comp, med = S.sector_strength(rets, sectors, 3)
    last = comp.iloc[-1]
    assert last["Sec0"] > last["Sec2"] > last["Sec4"]
    assert 0 <= last.min() and last.max() <= 100
    sectors2 = dict(sectors)
    for s in list(sectors2)[:17]:
        sectors2[s] = f"Tiny{s}"          # many sectors with 1 stock each -> cannot rank
    assert S.sector_strength(rets, sectors2, 3)[0] is None


def test_sector_ok_filters_weak_sector_and_laggards():
    rets, sectors = _sector_frames()
    comp, med = S.sector_strength(rets, sectors, 3)
    ctx = _ctx()
    ctx.sector_of = {"A": "Sec0", "B": "Sec4", "C": "Sec0", "U": ""}
    ctx.sector_rank = comp.iloc[-1].to_dict()
    ctx.sector_ret63 = med.iloc[-1].to_dict()

    def sig(sym, ret63, style="SWING"):
        return S.Signal(symbol=sym, name=sym, style=style, setup="t", issue_date="2025-01-01", entry=10, stop=9,
                        target=13, chase_limit=10.2, max_hold=5, score=80, feat={"ret63": ret63})
    assert S.sector_ok(sig("A", 0.20), ctx, CFG)                       # strong sector, beats its median
    assert not S.sector_ok(sig("B", 0.20), ctx, CFG)                   # weakest sector
    assert not S.sector_ok(sig("C", -0.10), ctx, CFG)                  # strong sector but lags it
    assert S.sector_ok(sig("U", -0.10), ctx, CFG)                      # unknown sector: no information, passes
    assert S.sector_ok(sig("B", 0.2, "LONG"), ctx, CFG)                # LONG is not sector-filtered
    assert S.sector_ok(sig("B", 0.2), ctx, OFF)
    summary = S.sector_summary(ctx)
    assert summary == {} or summary["leading"][0][0] == "Sec0"


def test_backtest_and_live_sector_paths_agree():
    """The live scan feeds a one-row frame, the backtest the full history: the last row must be identical."""
    rets, sectors = _sector_frames(40)
    full, med_full = S.sector_strength(rets, sectors, 3)
    one, med_one = S.sector_strength({w: f.tail(1) for w, f in rets.items()}, sectors, 3)
    pd.testing.assert_series_equal(full.iloc[-1], one.iloc[-1], check_names=False)
    pd.testing.assert_series_equal(med_full.iloc[-1], med_one.iloc[-1], check_names=False)


# --------------------------------------------------------------- fundamentals
GOOD = {"returnOnEquity": 0.22, "debtToEquity": 20, "revenueGrowth": 0.16, "earningsGrowth": 0.2,
        "profitMargins": 0.18, "trailingPE": 22, "sector": "Technology"}


def test_financial_companies_use_their_own_model():
    bank = {"returnOnEquity": 0.17, "returnOnAssets": 0.017, "debtToEquity": 900, "revenueGrowth": 0.14,
            "earningsGrowth": 0.18, "priceToBook": 2.0, "trailingPE": 15, "sector": "Financial Services"}
    r = F.score_fundamentals(bank)
    assert r["model"] == "financial" and r["score"] >= 60
    assert "D/E" not in r["summary"] and "ROA" in r["summary"] and "P/B" in r["summary"]
    # the same sky-high leverage ruins a non-financial company
    industrial = dict(bank, sector="Industrials")
    assert F.score_fundamentals(industrial)["score"] < r["score"]


def test_general_model_uses_roce_cover_cashflow_and_cagr():
    rich = dict(GOOD, roce=0.25, interest_cover=12, revenue_cagr=0.18, profit_cagr=0.2, operatingCashflow=5e9,
                freeCashflow=2e9, pegRatio=0.9)
    poor = dict(GOOD, roce=0.04, interest_cover=1.2, revenue_cagr=0.01, profit_cagr=-0.0, operatingCashflow=-1e9)
    a, b = F.score_fundamentals(rich), F.score_fundamentals(poor)
    assert a["model"] == "general" and a["score"] > b["score"]
    assert "ROCE" in a["summary"] and "CAGR" in a["summary"] and "cash flow positive" in a["summary"]
    assert "operating cash outflow" in b["summary"]


def test_old_cache_entries_without_new_fields_still_score():
    assert F.score_fundamentals(GOOD)["score"] >= 60
    assert F.score_fundamentals({"returnOnEquity": 0.2})["score"] is None


def test_statement_metrics_from_yahoo_style_frames():
    cols = pd.to_datetime(["2025-03-31", "2024-03-31", "2023-03-31", "2022-03-31"])
    fin = pd.DataFrame({cols[0]: [1500.0, 300.0, 30.0, 200.0], cols[1]: [1300.0, 260.0, 28.0, 170.0],
                        cols[2]: [1150.0, 230.0, 25.0, 150.0], cols[3]: [1000.0, 200.0, 20.0, 120.0]},
                       index=["Total Revenue", "EBIT", "Interest Expense", "Net Income"])
    bal = pd.DataFrame({cols[0]: [2000.0, 500.0]}, index=["Total Assets", "Current Liabilities"])
    m = F.statement_metrics(fin, bal)
    assert abs(m["roce"] - 300 / 1500) < 1e-9 and abs(m["interest_cover"] - 10.0) < 1e-9
    assert abs(m["revenue_cagr"] - ((1500 / 1000) ** (1 / 3) - 1)) < 1e-9
    assert F.statement_metrics(None, None) == {}


# ------------------------------------------------------------------ disclosed
def test_delivery_parser_and_failsoft():
    text = ("SYMBOL, SERIES, DATE1, DELIV_PER\nAAA, EQ, 02-Dec-2026, 61.5\nBBB, BE, 02-Dec-2026, 90\n"
            "CCC, EQ, 02-Dec-2026, -\n")
    assert disclosed.parse_delivery(text) == {"AAA": 61.5}
    assert disclosed.parse_delivery("junk,columns\n1,2") == {}
    from datetime import date
    assert disclosed.fetch_delivery(date(2026, 12, 2), getter=lambda url: text) == {"AAA": 61.5}
    assert disclosed.fetch_delivery(date(2026, 12, 2), getter=lambda url: None) is None

    def boom(url):
        raise RuntimeError("blocked")
    assert disclosed.fetch_delivery(date(2026, 12, 2), getter=boom) is None


# ------------------------------------------------------- logging and report
def _signal():
    d = _prep(demo.breakout_series(5))
    s = S.swing_breakout("X", "X Ltd", d, None, _ctx(), CFG)
    s.sector = "Tech"
    s.feat.update({"sector_rank": 80.0, "beats_sector": 1.0, "deliv_pct": 58.0, "regime_level": "BULL"})
    return s


def test_new_features_are_logged_and_old_logs_still_load(tmp_path):
    p = tmp_path / "log.csv"
    pd.DataFrame({"signal_id": ["old-1"], "issue_date": ["2025-01-01"], "symbol": ["OLD"], "style": ["SWING"],
                  "status": ["PENDING"], "entry": [10.0], "stop": [9.0], "target": [12.0], "chase_limit": [10.2],
                  "max_hold": [10]}).to_csv(p, index=False)
    t = Tracker(p)
    t.add([_signal()])
    t.save()
    t2 = Tracker(p)
    row = t2.df[t2.df["symbol"] == "X"].iloc[0]
    assert row["adx"] > 0 and row["sector_rank"] == 80.0 and row["deliv_pct"] == 58.0 and row["regime_level"] == "BULL"
    assert len(t2.df) == 2


def test_report_shows_condition_vix_sectors_and_labels_disclosed_vs_inferred():
    s = _signal()
    regime = {"state": "BULL", "level": "STRONG_BULL", "close": 100.0, "ema50": 95.0, "ema200": 90.0, "vix": 30.0,
              "breadth": {"pct50": 60, "pct200": 65, "highs": 4, "lows": 1, "n": 100, "adv": 70, "dec": 30},
              "sector_breadth": 70.0,
              "sectors": {"leading": [("IT", 90.0)], "weakening": [("Realty", 10.0)]}}
    run = report.ScanRun(data_date="2026-12-02", regime=regime, signals=[s], suppressed=0, stats=Tracker(
        "/nonexistent/x.csv").stats(), universe_source="t", n_scanned=1, n_universe=1)
    text = "\n".join(report.build_scan_messages(run, CFG))
    assert "strong bullish" in text and "India VIX 30.0" in text and "Advancers/decliners today: 70/30" in text
    assert "Leading sectors: IT (90)" in text and "Weakening sectors: Realty (10)" in text
    assert "Context (inferred from price)" in text and "Delivery (NSE, disclosed): 58%" in text
    # extreme VIX shrinks the illustrative position
    wide = dataclasses.replace(CFG, max_position_pct=100.0)   # so the 20%-of-capital cap does not hide the effect
    q_calm = report.size_position(s, wide, "BULL", vix=15.0)[0]
    q_scared = report.size_position(s, wide, "BULL", vix=31.0)[0]
    assert q_scared < q_calm


# ------------------------------------------------------------------- backtest
def test_backtest_with_sectors_filters_and_variant_comparison():
    uni = demo.universe()
    prices, bench = demo.load_market(uni)
    sectors = dict(zip(uni["symbol"], uni["sector"]))
    prep = bt.Prepared(prices, bench, CFG, sectors)
    assert prep.sector_comp is not None
    on, c_on = bt.collect(prep, CFG, window_days=400, baseline=False)
    off, c_off = bt.collect(prep, OFF, window_days=400, baseline=False)
    assert c_off["sector_blocked"] == 0
    assert len(off) >= len(on)                    # filters only ever remove signals
    assert "no_extra_filters" in bt.VARIANTS
    if len(on):
        an = bt.analyse(on)
        assert isinstance(an["features"], dict)


def test_regime_rules_from_the_backtest():
    assert S.regime_blocks("SWING", 90, "BEAR", CFG) and not S.regime_blocks("LONG", 10, "BEAR", CFG)
    assert S.regime_blocks("SWING", 70, "NEUTRAL", CFG) and not S.regime_blocks("SWING", 80, "NEUTRAL", CFG)
    assert S.regime_blocks("SHORT", 95, "NEUTRAL", CFG)                       # momentum leaders only in BULL markets
    assert not S.regime_blocks("SHORT", 95, "NEUTRAL", dataclasses.replace(CFG, short_only_in_bull=False))
    assert not S.regime_blocks("SHORT", 50, "BULL", CFG)
    sigs = [S.Signal(symbol=x, name=x, style=st, setup="t", issue_date="2026-01-01", entry=10, stop=9, target=13,
                     chase_limit=10.2, max_hold=5, score=90) for x, st in (("A", "SHORT"), ("B", "SWING"), ("C", "MID"))]
    kept, dropped = S.apply_regime(sigs, {"state": "NEUTRAL"}, CFG)
    assert sorted(s.symbol for s in kept) == ["B", "C"] and dropped == 1
