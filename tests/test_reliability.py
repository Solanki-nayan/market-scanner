"""Schedule / data-readiness / catch-up behaviour, exercised end to end with synthetic candles."""
from datetime import date, datetime

import pandas as pd
import pytest
import yaml

from scanner import data, demo, fundamentals, main, news
from scanner.config import ROOT, Config
from scanner.state import State

IST = data.IST


def at(y, m, d, h, mi):
    return datetime(y, m, d, h, mi, tzinfo=IST)


# ------------------------------------------------------------ expected session
def test_expected_session():
    assert data.expected_session(at(2026, 11, 30, 10, 0)) == date(2026, 11, 27)   # Mon morning -> Fri
    assert data.expected_session(at(2026, 11, 30, 15, 44)) == date(2026, 11, 27)  # candle not final yet
    assert data.expected_session(at(2026, 11, 30, 16, 0)) == date(2026, 11, 30)   # Mon evening -> Mon
    assert data.expected_session(at(2026, 12, 1, 8, 30)) == date(2026, 11, 30)    # Tue morning -> Mon
    assert data.expected_session(at(2026, 12, 5, 12, 0)) == date(2026, 12, 4)     # Saturday -> Fri
    assert data.expected_session(at(2026, 12, 6, 20, 0)) == date(2026, 12, 4)     # Sunday -> Fri
    hol = {date(2026, 11, 30)}                                                    # listed holiday is skipped
    assert data.expected_session(at(2026, 12, 1, 8, 30), hol) == date(2026, 11, 27)
    assert data.expected_session(at(2026, 11, 30, 19, 0), hol) == date(2026, 11, 27)


def test_load_holidays(tmp_path):
    p = tmp_path / "h.txt"
    p.write_text("# NSE\n2026-12-25  # Christmas\nnot a date\n2026-01-26\n", encoding="utf-8")
    assert data.load_holidays(p) == {date(2026, 12, 25), date(2026, 1, 26)}
    assert data.load_holidays(tmp_path / "missing.txt") == set()


# ------------------------------------------------------------------- gate
def _market(drop_last_for=0):
    uni = demo.universe()
    prices, bench = demo.load_market(uni)
    syms = list(prices)
    for s in syms[:drop_last_for]:
        prices[s] = prices[s].iloc[:-1]       # this stock's newest candle has not been published yet
    return uni, prices, bench


def test_freshness_gate_cases():
    _, prices, bench = _market()
    exp = prices[next(iter(prices))].index[-1].date()
    g = data.check_freshness(prices, bench, exp, 0.95)
    assert g["ok"] and g["stale"] == [] and g["data_date"] == exp.isoformat()

    _, prices, bench = _market(drop_last_for=1)                      # 1 of 45 stale = 97.8% fresh
    g = data.check_freshness(prices, bench, exp, 0.95)
    assert g["ok"] and len(g["stale"]) == 1

    _, prices, bench = _market(drop_last_for=10)                     # 35 of 45 fresh = 78%
    g = data.check_freshness(prices, bench, exp, 0.95)
    assert not g["ok"] and "35/45" in g["reason"]

    _, prices, bench = _market()
    g = data.check_freshness(prices, bench, exp + pd.Timedelta(days=1), 0.95)   # newer session expected
    assert not g["ok"] and "expected" in g["reason"]

    g = data.check_freshness(prices, bench.iloc[:-1], exp, 0.95)                # Nifty lags the stocks
    assert not g["ok"] and "Nifty" in g["reason"]
    assert not data.check_freshness({}, bench, exp, 0.95)["ok"]


def test_state_roundtrip_and_corruption(tmp_path):
    p = tmp_path / "s.json"
    s = State(p)
    assert s.get("x") == "" and s.get("x", "d") == "d"
    s.set("last_scan_data_date", "2026-12-01")
    s.save()
    assert State(p).get("last_scan_data_date") == "2026-12-01"
    p.write_text("{not json", encoding="utf-8")
    assert State(p).data == {}


# ------------------------------------------------------ live flow, no network
@pytest.fixture
def live(monkeypatch, tmp_path, fake_telegram):
    """Patch every network touchpoint; returns a helper to set the fake clock and the published candles."""
    ctx = {}
    uni, prices, bench = _market()
    last = prices[next(iter(prices))].index[-1]
    ctx.update(uni=uni, prices=prices, bench=bench, last=last, sent=fake_telegram,
               log=str(tmp_path / "log.csv"), state=tmp_path / "log.state.json")

    monkeypatch.setattr(main, "load_universe", lambda cfg: (ctx["uni"], "test universe"))
    monkeypatch.setattr(data, "load_market", lambda u, cfg: (ctx["prices"], ctx["bench"]))
    monkeypatch.setattr(data, "load_symbols", lambda syms, cfg: {s: ctx["prices"][s] for s in syms if s in ctx["prices"]})
    monkeypatch.setattr(data, "load_bench", lambda cfg: ctx["bench"])
    monkeypatch.setattr(data, "global_cues", lambda: [("S&P 500", 5000.0, 0.5)])
    monkeypatch.setattr(fundamentals, "_fetch_yf", demo.fake_info)
    monkeypatch.setattr(news, "market_headlines", lambda n=6: {"items": [], "tone": "neutral", "score": 0, "flags": []})
    monkeypatch.setattr(news, "tag_signals", lambda sigs, cfg: None)
    monkeypatch.setattr(main.report, "DISCLAIMER", "DISC")

    def clock(h, mi, day_offset=0):
        d = ctx["last"].date() + pd.Timedelta(days=day_offset)
        monkeypatch.setattr(main, "ist_now", lambda: at(d.year, d.month, d.day, h, mi))

    ctx["clock"] = clock
    ctx["run"] = lambda *a: main.main(list(a) + ["--log", ctx["log"]])
    return ctx


def test_evening_scan_runs_once_then_retriggers_are_silent(live):
    live["clock"](18, 7)
    assert live["run"]("scan") == 0
    n_msgs = len(live["sent"])
    assert n_msgs > 0 and any("Evening scan" in m for m in live["sent"])
    assert State(live["state"]).get("last_scan_data_date") == live["last"].date().isoformat()
    assert len(pd.read_csv(live["log"])) > 0

    live["clock"](19, 7)                                     # a later trigger: session already done
    assert live["run"]("scan") == 0
    assert len(live["sent"]) == n_msgs                      # nothing new sent


def test_incomplete_data_does_not_scan_and_only_last_attempt_speaks(live, monkeypatch):
    for s in list(live["prices"])[:25]:                      # more than half of the stocks lack today's candle (below even the partial-scan floor)
        live["prices"][s] = live["prices"][s].iloc[:-1]
    live["clock"](18, 7)
    assert live["run"]("scan") == 0
    assert live["sent"] == []                                # early attempt: silent, a later trigger retries
    assert not live["state"].exists()

    monkeypatch.setenv("SCAN_FINAL", "1")
    live["clock"](21, 37)
    assert live["run"]("scan") == 0
    assert len(live["sent"]) == 1 and "Scan did not run" in live["sent"][0] and "last scheduled attempt" in live["sent"][0]
    assert not live["state"].exists()                        # still not marked as done


def test_few_stale_stocks_are_excluded_not_trusted(live):
    stale = list(live["prices"])[:1]
    live["prices"][stale[0]] = live["prices"][stale[0]].iloc[:-1]
    live["clock"](18, 7)
    assert live["run"]("scan") == 0
    text = "\n".join(live["sent"])
    assert "left out of this scan" in text
    logged = pd.read_csv(live["log"])
    assert stale[0] not in set(logged["symbol"])             # no signal built on a day-old price
    assert set(logged["issue_date"]) == {live["last"].date().isoformat()}


def test_morning_runs_catchup_scan_when_evening_was_missed(live):
    live["clock"](8, 11, day_offset=1)                       # next morning, no evening scan ever completed
    assert live["run"]("morning") == 0
    text = "\n".join(live["sent"])
    assert "Catch-up scan" in text and "Morning brief" in text
    assert State(live["state"]).get("last_scan_data_date") == live["last"].date().isoformat()
    assert State(live["state"]).get("last_morning_date")

    n = len(live["sent"])
    live["clock"](8, 41, day_offset=1)                       # second morning trigger: silent
    assert live["run"]("morning") == 0
    assert len(live["sent"]) == n


def test_morning_after_normal_evening_does_not_rescan(live):
    live["clock"](18, 7)
    live["run"]("scan")
    live["sent"].clear()
    live["clock"](8, 11, day_offset=1)
    assert live["run"]("morning") == 0
    text = "\n".join(live["sent"])
    assert "Morning brief" in text and "Catch-up" not in text   # same-day fills: nothing is waiting for the open any more


def test_manual_rerun_is_told_why_nothing_happens(live, monkeypatch):
    live["clock"](18, 7)
    live["run"]("scan")
    live["sent"].clear()
    monkeypatch.setenv("SCAN_MANUAL", "1")
    assert live["run"]("scan") == 0
    assert len(live["sent"]) == 1 and "already completed" in live["sent"][0]


# ------------------------------------------------------------------ workflow
def test_workflow_schedule_covers_before_open_and_after_close():
    wf = yaml.safe_load((ROOT / ".github" / "workflows" / "scan.yml").read_text(encoding="utf-8"))
    crons = [c["cron"] for c in (wf.get(True) or wf.get("on"))["schedule"]]
    text = (ROOT / ".github" / "workflows" / "scan.yml").read_text(encoding="utf-8")
    def expand(f, lo, hi):
        out = set()
        for part in f.split(","):
            if "-" in part:
                x, y = part.split("-"); out.update(range(int(x), int(y) + 1))
            else:
                out.add(int(part))
        return sorted(out)
    morning, evening, slots = [], [], []
    for c in crons:
        f = c.split()
        assert f[4] == "1-5" and f'"{c}"' in text
        for hr in expand(f[1], 0, 23):
            for mi in expand(f[0], 0, 59):
                assert mi != 0, "avoid the top of the hour: GitHub delays those runs most"
                ist = (hr * 60 + mi + 330) % (24 * 60)
                (morning if ist < 12 * 60 else evening).append(ist)
                slots.append((hr * 60 + mi, c))
    assert len(morning) >= 6 and all(7 * 60 <= m <= 9 * 60 + 10 for m in morning)      # before the 09:15 open
    assert len(evening) >= 20 and all(m >= 17 * 60 and m <= 22 * 60 for m in evening)  # long after the 15:30 close
    for grp in (sorted(morning), sorted(evening)):                                     # retries every <= 10 minutes
        assert all(b - a <= 10 for a, b in zip(grp, grp[1:]))
    last = max(slots)[1]
    assert last == "13 16 * * 1-5" and 'if [ "$SCHED" = "13 16 * * 1-5" ]' in text      # final-attempt flag matches
