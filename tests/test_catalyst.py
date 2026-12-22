"""News-catalyst lane: strict by design. Tests never touch the network."""
import json

import numpy as np
import pandas as pd
import pytest

from scanner import catalyst, export
from scanner import conviction as cv
from scanner import indicators as ind
from scanner.config import Config
from scanner.portfolio import by_tag

ASOF = "2026-12-18"
BULL = {"state": "BULL", "level": "STRONG_BULL", "breadth": {"pct50": 62.0}}
FIN = {"q_revenue_yoy": 24.0, "q_profit_yoy": 31.0, "profitMargins": 0.14, "returnOnEquity": 0.18, "debtToEquity": 30.0,
       "pledge_pct": 0.0, "promoter_pct": 52.0, "next_results": "2027-02-05", "sector": "Industrials"}
GOOD_NEWS = {"checked": True, "impact": "strong_positive", "flags": [], "sources_ok": 3, "sources_total": 3,
             "items": [{"title": "AAA bags Rs 900 crore order from Railways", "source": "Economic Times", "age_days": 0.4,
                        "link": "http://x", "impact": "strong_positive", "labels": ["order win"]}]}


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def blocked(*a, **k):
        raise RuntimeError("network disabled in tests")
    monkeypatch.setattr("requests.Session.get", blocked)
    monkeypatch.setattr("requests.get", blocked)
    monkeypatch.setattr(cv.ind, "nearest_resistance", lambda d, p, *a, **k: None)


def series(move_pct=5.0, vol_mult=3.0, close_pos=0.9, n=120, base=100.0):
    """Quiet drift, then one strong up day on heavy volume."""
    idx = pd.bdate_range(end=ASOF, periods=n)
    rng = np.random.default_rng(3)
    c = base + np.cumsum(rng.normal(0.05, 0.4, n))
    o, h, l = c.copy(), c + 0.6, c - 0.6
    v = np.full(n, 2_000_000.0)
    prev = c[-2]
    c[-1] = prev * (1 + move_pct / 100)
    o[-1] = prev * 1.003                                   # small gap only: the 5% gap veto must not fire
    l[-1] = prev * 0.998
    h[-1] = l[-1] + (c[-1] - l[-1]) / close_pos
    v[-1] = 2_000_000.0 * vol_mult
    return pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c, "Volume": v}, index=idx)


def inputs(sym="AAA", news=GOOD_NEWS, delivery=62.0, **over):
    kw = dict(asof=ASOF, regime=BULL, fin={sym: dict(FIN)}, deals=[], delivery={sym: delivery},
              surveillance={"ASM": set(), "GSM": set(), "all": set()}, news={sym: news} if news is not None else {})
    kw.update(over)
    return cv.Inputs(**kw)


def run(prices, inp, regime=BULL, slots=1, cfg=None):
    cfg = cfg or Config()
    return catalyst.run_lane(cfg, ASOF, prices, regime, lambda syms: inp, {s: s for s in prices}, {s: "Industrials" for s in prices}, slots=slots)


def test_find_movers_filters_and_ranks():
    cfg = Config()
    ok, weak_vol, small, big = series(5, 3), series(5, 1.2), series(1.5, 3), series(25, 3)
    got = catalyst.find_movers({"OK": ok, "WV": weak_vol, "SM": small, "BIG": big}, cfg)
    assert [m["symbol"] for m in got] == ["OK"] and got[0]["move_pct"] > 4.5 and got[0]["vol_ratio"] > 2.5
    assert catalyst.find_movers({"OK": ok}, cfg, exclude={"OK"}) == []                    # already an idea: not repeated
    assert catalyst.find_movers({"W": series(5, 3, close_pos=0.4)}, cfg) == []            # weak close is rejected


def test_good_catalyst_qualifies_and_is_tagged():
    out = run({"AAA": series()}, inputs())
    assert [s.symbol for s in out["ideas"]] == ["AAA"], out["summary"]
    s = out["ideas"][0]
    assert s.hc_tag == "CATALYST" and s.style == "SWING" and s.setup == "News catalyst"
    assert s.stop < s.entry < s.target and s.rr >= 2.0 and (s.entry - s.stop) / s.entry < 0.12
    ev = s.evidence
    assert ev["qualifies"] and ev["tier"] == "CATALYST" and ev["pillars"]["news"]["status"] == cv.GREEN
    assert "News catalyst" in ev["narrative"]["why_this"] and any("priced it in" in w for w in ev["narrative"]["what_could_go_wrong"])
    json.dumps(export._clean(ev), allow_nan=False)


@pytest.mark.parametrize("news,why", [
    (None, "nothing to evaluate"),
    ({"checked": False}, "not checked"),
    ({**GOOD_NEWS, "impact": "mild_positive"}, "not strong positive"),
    ({**GOOD_NEWS, "impact": "neutral"}, "not strong positive"),
    ({**GOOD_NEWS, "items": [dict(GOOD_NEWS["items"][0], age_days=3.0)]}, "old"),
    ({**GOOD_NEWS, "impact": "severe_negative", "flags": ["fraud"]}, "not strong positive"),
])
def test_news_must_be_strong_fresh_and_present(news, why):
    out = run({"AAA": series()}, inputs(news=news))
    assert out["ideas"] == []


def test_money_flow_and_vetoes_block():
    assert run({"AAA": series()}, inputs(delivery=22.0))["ideas"] == []                  # low delivery: money flow not green
    assert run({"AAA": series()}, inputs(delivery=None))["ideas"] == []                  # unknown is never support
    bad = dict(FIN, pledge_pct=45.0)
    out = run({"AAA": series()}, inputs(fin={"AAA": bad}))
    assert out["ideas"] == [] and any("pledge" in r for b in out["summary"]["blocked"] for r in b["reasons"])
    soon = dict(FIN, next_results="2026-12-22")
    assert run({"AAA": series()}, inputs(fin={"AAA": soon}))["ideas"] == []              # results in 2 sessions
    sv = {"ASM": {"AAA"}, "GSM": set(), "all": {"AAA"}}
    assert run({"AAA": series()}, inputs(surveillance=sv))["ideas"] == []


def test_bear_market_switches_the_lane_off_and_cap_applies():
    out = run({"AAA": series()}, inputs(regime={"state": "BEAR"}), regime={"state": "BEAR"})
    assert out["ideas"] == [] and "bearish" in out["summary"]["note"]
    assert run({"AAA": series()}, inputs(), slots=0)["ideas"] == []                       # no room left under the daily cap
    prices = {"AAA": series(5, 3), "BBB": series(6, 4)}
    inp = inputs(news=None, fin={"AAA": dict(FIN), "BBB": dict(FIN)})
    inp.delivery = {"AAA": 60.0, "BBB": 65.0}
    inp.news = {"AAA": GOOD_NEWS, "BBB": {**GOOD_NEWS, "items": [dict(GOOD_NEWS["items"][0], title="BBB wins big order")]}}
    out = run(prices, inp, slots=3)
    assert len(out["ideas"]) == 2                                                         # no cap by default: both pass
    import dataclasses
    assert len(run(prices, inp, slots=3, cfg=dataclasses.replace(Config(), cat_max_per_day=1))["ideas"]) == 1


def test_by_tag_reports_each_group_separately():
    rows = [{"tag": "CATALYST", "sleeve": "TRADE", "closed": True, "pnl": 50.0, "r": 1.2},
            {"tag": "CATALYST", "sleeve": "TRADE", "closed": True, "pnl": -30.0, "r": -1.0},
            {"tag": "CATALYST", "sleeve": "TRADE", "closed": False, "pnl": 5.0, "r": None},
            {"tag": "", "sleeve": "TRADE", "closed": True, "pnl": 10.0, "r": 0.4},
            {"tag": "HC", "sleeve": "TRADE", "closed": False, "pnl": 0.0, "r": None}]
    g = by_tag(rows)
    assert g["CATALYST"]["closed"] == 2 and g["CATALYST"]["win_rate"] == 50.0 and g["CATALYST"]["open"] == 1
    assert g["CATALYST"]["avg_r"] == pytest.approx(0.1) and g["OTHER"]["wins"] == 1 and g["HC"]["win_rate"] is None


# ------------------------------------------------------------------ Telegram format
def _stats():
    import tempfile
    from pathlib import Path
    from scanner.tracker import Tracker
    return Tracker(Path(tempfile.mkdtemp()) / "log.csv").stats()


def _run_msgs(signals, hc, cfg=None):
    from scanner import report
    run = report.ScanRun(data_date=ASOF, regime={"state": "BULL", "level": "STRONG_BULL", "breadth": {"pct50": 60.0, "pct200": 55.0, "highs": 20, "lows": 5}},
                         signals=signals, suppressed=0, stats=_stats(), universe_source="test", n_scanned=10, n_universe=10, hc=hc)
    return "\n".join(report.build_scan_messages(run, cfg or Config()))


def _sigs():
    out = run({"AAA": series()}, inputs())
    cat = out["ideas"][0]
    plain = catalyst.build_signal("BBB", "BBB", ind.add_indicators(series()), {"move_pct": 5.0, "vol_ratio": 3.0, "close_pos": 0.9}, GOOD_NEWS, Config())
    plain.hc_tag = ""
    return cat, plain


def test_telegram_strict_mode_shows_only_tagged_ideas_with_evidence():
    cat, plain = _sigs()
    txt = _run_msgs([cat, plain], {"headline": "1 high-conviction idea today", "ideas": ["AAA"]})
    assert "AAA" in txt and "NEWS CATALYST" in txt and "T=g" in txt and "Economic Times" in txt and "Risk:" in txt
    assert "BBB" not in txt and "1 ordinary setup" in txt


def test_telegram_strict_mode_with_no_idea_says_so_and_lists_misses():
    txt = _run_msgs([], {"headline": "No high-conviction idea today", "ideas": [], "blocked": [
        {"symbol": "ZZZ", "pillar_str": "T=g F=- M=a N=-", "reasons": ["veto: results due in 2 sessions"]}],
        "catalyst": {"note": "no stock moved up strongly on heavy volume with a strong close", "blocked": []}})
    assert "none today" in txt and "ZZZ" in txt and "results due" in txt and "News-catalyst lane" in txt


def test_telegram_legacy_format_when_the_layer_did_not_run():
    cat, plain = _sigs()
    txt = _run_msgs([cat, plain], {})
    assert "AAA" in txt and "BBB" in txt                                                  # unchanged behaviour without the layer
