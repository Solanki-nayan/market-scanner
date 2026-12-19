"""Thesis check on open positions: EXIT / WATCH rules, the next-open THESIS exit in the tracker, alert de-duplication, fail-soft."""
from datetime import date

import pandas as pd
import pytest

from scanner import conviction as cv
from scanner import demo, report, thesis
from scanner import indicators as ind
from scanner.config import Config
from scanner.state import State
from scanner.tracker import Tracker, simulate

ASOF = "2026-12-18"
CFG = Config()


@pytest.fixture()
def frame():
    return ind.add_indicators(demo.breakout_series(1))


def weak_close(d, close_mult=0.90, vol_mult=2.0):
    """Last candle closes well below the 20-EMA and the prior 10-session low on heavy volume."""
    x = d.copy()
    prior_low = float(x["Low"].iloc[-11:-1].min())
    c = min(prior_low, float(x["ema20"].iloc[-1])) * close_mult
    x.iloc[-1, x.columns.get_loc("Close")] = c
    x.iloc[-1, x.columns.get_loc("Low")] = c * 0.995
    x.iloc[-1, x.columns.get_loc("Volume")] = float(x["vol_avg20"].iloc[-1]) * vol_mult
    return x


def item(impact, age=0.5, title="Company hit by probe", checked=True):
    return {"checked": checked, "items": [{"impact": impact, "age_days": age, "title": title, "link": "https://x.test/a",
                                           "source": "ET", "labels": ["probe"]}]}


# ------------------------------------------------------------------ rules
def test_severe_news_is_exit_negative_is_watch():
    r = thesis.news_reasons(item("severe_negative"), CFG)
    assert [x["level"] for x in r] == [thesis.EXIT] and r[0]["link"] == "https://x.test/a"
    assert [x["level"] for x in thesis.news_reasons(item("negative"), CFG)] == [thesis.WATCH]


def test_old_or_unchecked_news_is_ignored():
    assert thesis.news_reasons(item("severe_negative", age=5.0), CFG) == []
    assert thesis.news_reasons(item("severe_negative", checked=False), CFG) == []
    assert thesis.news_reasons(None, CFG) == []
    assert thesis.news_reasons(item("strong_positive"), CFG) == []


def test_trend_break_on_volume_is_exit(frame):
    x = ind.add_indicators(weak_close(frame))
    r = thesis.technical_reasons("SWING", x, CFG)
    assert any(z["id"] == "trend_break" and z["level"] == thesis.EXIT for z in r)


def test_trend_break_needs_volume(frame):
    x = ind.add_indicators(weak_close(frame, vol_mult=0.5))
    r = thesis.technical_reasons("SWING", x, CFG)
    assert not any(z["level"] == thesis.EXIT for z in r)


def test_healthy_trend_gives_no_reason(frame):
    assert [z for z in thesis.technical_reasons("SWING", frame, CFG) if z["id"] in ("trend_break", "below_ema")] == []


def test_long_term_positions_only_watch_below_200ema(frame):
    x = ind.add_indicators(weak_close(frame))
    r = thesis.technical_reasons("LONG", x, CFG)
    assert not any(z["level"] == thesis.EXIT for z in r)


def test_events():
    sv = {"ASM": {"AAA"}, "GSM": {"BBB"}}
    asof = date(2026, 12, 18)
    assert thesis.event_reasons("AAA", None, sv, asof, CFG)[0]["level"] == thesis.WATCH
    assert thesis.event_reasons("BBB", None, sv, asof, CFG)[0]["level"] == thesis.EXIT
    soon = thesis.event_reasons("CCC", {"next_results": "2026-12-22", "pledge_pct": 40}, None, asof, CFG)
    assert {z["id"] for z in soon} == {"results_soon", "pledge"} and all(z["level"] == thesis.WATCH for z in soon)
    assert thesis.event_reasons("CCC", {"next_results": "2027-03-01", "pledge_pct": 0}, {"ASM": set(), "GSM": set()}, asof, CFG) == []


def test_evaluate_levels_and_failsoft(frame):
    row = {"symbol": "AAA", "style": "SWING"}
    assert thesis.evaluate(row, frame, None, None, None, date(2026, 12, 18), CFG)["level"] in (thesis.OK, thesis.WATCH)
    assert thesis.evaluate(row, frame, item("severe_negative"), None, None, date(2026, 12, 18), CFG)["level"] == thesis.EXIT
    assert thesis.evaluate(row, None, item("negative"), None, None, date(2026, 12, 18), CFG)["level"] == thesis.WATCH


# ------------------------------------------------------------------ tracker: sold at the NEXT open
def _bars(rows, start="2026-12-14"):
    idx = pd.bdate_range(start, periods=len(rows))
    return pd.DataFrame(rows, columns=["Open", "High", "Low", "Close", "Volume"], index=idx)


def _sig(**kw):
    s = {"stop": 90.0, "target": 130.0, "chase_limit": 101.0, "max_hold": 15, "entry": 100.0, "fill_price": 100.0,
         "fill_date": "2026-12-14", "issue_date": "2026-12-11", "thesis_date": ""}
    s.update(kw)
    return s


def test_thesis_exit_at_next_open():
    later = _bars([(100, 104, 99, 103, 1e6), (103, 105, 101, 104, 1e6), (98, 99, 96, 97, 1e6), (95, 96, 94, 95, 1e6)])
    out = simulate(_sig(thesis_date="2026-12-15"), later, 0.3)         # flagged after the 15 Dec close -> sold at the 16 Dec open
    assert out["status"] == "CLOSED_THESIS" and out["exit_reason"] == "THESIS"
    assert out["exit_date"] == "2026-12-16" and out["exit_price"] == 98.0
    assert out["r_net"] < 0


def test_without_flag_nothing_changes_and_stop_still_wins():
    later = _bars([(100, 104, 99, 103, 1e6), (103, 105, 101, 104, 1e6), (98, 99, 96, 97, 1e6)])
    assert simulate(_sig(), later, 0.3)["status"] == "OPEN"
    gap = _bars([(100, 104, 99, 103, 1e6), (85, 86, 84, 85, 1e6)])
    out = simulate(_sig(thesis_date="2026-12-14"), gap, 0.3)         # flagged on 14 Dec: the 15 Dec open (85) is the exit
    assert out["exit_reason"] == "THESIS" and out["exit_price"] == 85.0


def test_flag_not_yet_due_keeps_position_open():
    later = _bars([(100, 104, 99, 103, 1e6), (103, 105, 101, 104, 1e6)])
    assert simulate(_sig(thesis_date="2026-12-15"), later, 0.3)["status"] == "OPEN"     # no session after the flag yet


# ------------------------------------------------------------------ run(): flags, alerts once, fail-soft
def _tracker(tmp_path, frame):
    row = {"signal_id": "AAA-1", "symbol": "AAA", "name": "Alpha Ltd", "style": "SWING", "status": "OPEN", "fill_date": "2026-12-15",
           "fill_price": float(frame["Close"].iloc[-3]), "stop": 1.0, "target": 1e6, "issue_date": "2026-12-12",
           "chase_limit": 1e6, "max_hold": 15, "entry": 1.0}
    pd.DataFrame([row]).to_csv(tmp_path / "log.csv", index=False)
    return Tracker(tmp_path / "log.csv")


def _fetch(news):
    def f(cfg, asof, regime, symbols, cache, **kw):
        return cv.Inputs(asof=asof, regime={}, news=news)
    return f


def test_run_flags_exit_marks_tracker_and_alerts_once(tmp_path, frame):
    t, st = _tracker(tmp_path, frame), State(tmp_path / "state.json")
    prices = {"AAA": frame}
    r1 = thesis.run(t, prices, CFG, ASOF, st, fin_cache=tmp_path / "f.json", news_cache=tmp_path / "n.json",
                    fetch_inputs=_fetch({"AAA": item("severe_negative")}))
    assert [f["level"] for f in r1["flags"]] == ["EXIT"] and len(r1["new"]) == 1
    assert t.df.at[0, "thesis_date"] == ASOF and "probe" in t.df.at[0, "thesis"].lower()
    r2 = thesis.run(t, prices, CFG, ASOF, st, fin_cache=tmp_path / "f.json", news_cache=tmp_path / "n.json",
                    fetch_inputs=_fetch({"AAA": item("severe_negative")}))
    assert r2["new"] == []                                              # already flagged: no second alert


def test_run_watch_alerts_once_per_new_reason(tmp_path, frame):
    t, st = _tracker(tmp_path, frame), State(tmp_path / "state.json")
    kw = dict(fin_cache=tmp_path / "f.json", news_cache=tmp_path / "n.json")
    r1 = thesis.run(t, {"AAA": frame}, CFG, ASOF, st, fetch_inputs=_fetch({"AAA": item("negative")}), **kw)
    assert r1["flags"][0]["level"] == "WATCH" and len(r1["new"]) == 1
    assert not (isinstance(t.df.at[0, "thesis_date"], str) and t.df.at[0, "thesis_date"])      # WATCH never closes the trade
    r2 = thesis.run(t, {"AAA": frame}, CFG, ASOF, st, fetch_inputs=_fetch({"AAA": item("negative")}), **kw)
    assert len(r2["flags"]) == 1 and r2["new"] == []                    # still shown, not re-sent


def test_run_dry_run_does_not_flag(tmp_path, frame):
    t, st = _tracker(tmp_path, frame), State(tmp_path / "state.json")
    thesis.run(t, {"AAA": frame}, CFG, ASOF, st, fin_cache=tmp_path / "f.json", news_cache=tmp_path / "n.json", dry_run=True,
               fetch_inputs=_fetch({"AAA": item("severe_negative")}))
    assert not (isinstance(t.df.at[0, "thesis_date"], str) and t.df.at[0, "thesis_date"])


def test_run_survives_data_source_failure(tmp_path, frame):
    t, st = _tracker(tmp_path, frame), State(tmp_path / "state.json")

    def boom(*a, **k):
        raise RuntimeError("everything is down")
    r = thesis.run(t, {"AAA": weak_close(frame)}, CFG, ASOF, st, fin_cache=tmp_path / "f.json", news_cache=tmp_path / "n.json", fetch_inputs=boom)
    assert r["checked"] == 1                                            # price rules still run
    assert thesis.run(Tracker(tmp_path / "empty.csv"), {}, CFG, ASOF, st, fin_cache=tmp_path / "f.json", news_cache=tmp_path / "n.json")["flags"] == []


# ------------------------------------------------------------------ Telegram text
def test_message_has_reason_link_and_disclaimer():
    flags = [{"level": "EXIT", "symbol": "AAA", "style": "SWING", "pnl_pct": -2.5, "reasons": [
                 {"id": "news_severe", "level": "EXIT", "detail": "Severe news: probe", "link": "https://x.test/a"}]},
             {"level": "WATCH", "symbol": "BBB", "style": "MID", "pnl_pct": 4.0, "reasons": [
                 {"id": "below_ema", "level": "WATCH", "detail": "Closed below the 50-EMA"}]}]
    m = report.build_thesis_message(flags)
    assert "EXIT" in m and "WATCH" in m and "https://x.test/a" in m and "next open" in m and "can be wrong" in m
    assert report.build_thesis_message([]) is None
