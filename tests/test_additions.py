from datetime import date

import pandas as pd

from scanner import events, main
from scanner.tracker import simulate


def _bars(rows, start="2026-01-02"):
    idx = pd.bdate_range(start, periods=len(rows))
    return pd.DataFrame(rows, columns=["Open", "High", "Low", "Close"], index=idx).assign(Volume=1000)


SIG = {"stop": 90.0, "target": 130.0, "chase_limit": 101.0, "max_hold": 20}


def test_breakeven_moves_stop_to_entry_after_1r_from_next_candle():
    # fill 100, risk 10. Day 1 reaches +1R (110) -> stop moves to 100 from day 2. Day 2 falls to 99 -> stopped at 100.
    bars = _bars([(100, 110, 99.5, 108), (108, 109, 99, 100), (100, 101, 95, 96)])
    plain = simulate(SIG, bars, 0.0)
    be = simulate(SIG, bars, 0.0, be_r=1.0)
    assert be["status"] == "CLOSED_STOP" and be["exit_price"] == 100.0 and be["r_net"] == 0.0
    # without breakeven the same path is still running (stop at 90)
    assert plain.get("status") == "OPEN"


def test_breakeven_does_not_apply_on_the_same_candle_and_is_off_by_default():
    bars = _bars([(100, 110, 99, 105)])          # touches +1R and falls to 99 in one candle: stop (90) is untouched
    assert simulate(SIG, bars, 0.0, be_r=1.0)["status"] == "OPEN"
    gap = _bars([(100, 110, 99.5, 108), (98, 99, 97, 98)])      # next day gaps below entry: exits at the open (98), worse than 0R
    out = simulate(SIG, gap, 0.0, be_r=1.0)
    assert out["exit_price"] == 98.0 and out["r_net"] < 0


def test_earnings_warning_inside_and_outside_the_window_and_failsoft():
    today = date(2026, 12, 9)
    cal = lambda t: {"Earnings Date": [date(2026, 12, 12)]}
    w = events.earnings_warning("ABC", today, 7, cal)
    assert w and "2026-12-12" in w and "3d" in w
    assert events.earnings_warning("ABC", today, 2, cal) is None                      # beyond the window
    assert events.next_earnings("ABC", today, lambda t: {"Earnings Date": [date(2026, 11, 1)]}) is None   # already past
    assert events.next_earnings("ABC", today, lambda t: {}) is None
    assert events.next_earnings("ABC", today, lambda t: None) is None

    def boom(t):
        raise RuntimeError("yahoo down")
    assert events.earnings_warning("ABC", today, 7, boom) is None
    ts = lambda t: {"Earnings Date": [pd.Timestamp("2026-12-10")]}                       # pandas timestamps work too
    assert "1d" in events.earnings_warning("ABC", today, 7, ts)


def test_open_position_cap_limits_new_ideas(tmp_path, monkeypatch, capsys):
    import dataclasses
    orig = main.Config
    log = str(tmp_path / "log.csv")
    monkeypatch.setattr(main, "Config", lambda: dataclasses.replace(orig(), max_open_positions=1))
    main.main(["scan", "--demo", "--log", log])                       # first scan fills the single slot
    capsys.readouterr()
    main.main(["scan", "--demo", "--dry-run", "--log", log])
    assert "open-position cap" in capsys.readouterr().out
    monkeypatch.setattr(main, "Config", lambda: dataclasses.replace(orig(), max_open_positions=0))   # 0 = no cap
    main.main(["scan", "--demo", "--dry-run", "--log", log])
    assert "open-position cap" not in capsys.readouterr().out


def test_refresh_stale_fills_a_missing_middle_day(monkeypatch):
    import types
    import numpy as np
    import pandas as pd
    from scanner import data

    idx = pd.bdate_range("2026-11-02", periods=20)               # the last day is "today": still forming, must be ignored
    full = pd.DataFrame({"Open": 1.0, "High": 2.0, "Low": 0.5, "Close": 1.5, "Volume": 10.0}, index=idx)
    gap = full.drop(idx[18])                                     # BBB: the previous session (idx[18]) is missing, today's row exists
    raw = {f"S{i}.NS": full.copy() for i in range(4)} | {"BBB.NS": gap}
    monkeypatch.setattr(data, "ist_now", lambda: pd.Timestamp(idx[19]).to_pydatetime().replace(hour=12))

    def fake_download(chunk, **kw):
        cols = pd.MultiIndex.from_product([chunk, ["Open", "High", "Low", "Close", "Volume"]])
        return pd.DataFrame(np.tile(full.to_numpy(), (1, len(chunk))), index=full.index, columns=cols)

    monkeypatch.setitem(__import__("sys").modules, "yfinance", types.SimpleNamespace(download=fake_download, Ticker=lambda t: types.SimpleNamespace(history=lambda **k: full)))
    out = data.refresh_stale(raw, list(raw))
    assert idx[18] in out["BBB.NS"].index and out["BBB.NS"].index.is_monotonic_increasing and out["BBB.NS"].index.is_unique
    assert len(out["BBB.NS"]) == 20


def test_partial_scan_allowed_only_when_requested():
    import pandas as pd
    from datetime import date
    from scanner import data

    idx_new, idx_old = pd.bdate_range("2026-12-01", "2026-12-10"), pd.bdate_range("2026-12-01", "2026-12-09")
    mk = lambda i: pd.DataFrame({"Open": 1.0, "High": 2.0, "Low": 0.5, "Close": 1.5, "Volume": 1.0}, index=i)
    prices = {f"A{i}": mk(idx_new) for i in range(65)} | {f"B{i}": mk(idx_old) for i in range(35)}
    bench = mk(idx_new)
    strict = data.check_freshness(prices, bench, date(2026, 12, 10), 0.95)
    assert not strict["ok"] and "need 95%" in strict["reason"]
    part = data.check_freshness(prices, bench, date(2026, 12, 10), 0.95, 0.6)
    assert part["ok"] and part.get("partial") and len(part["stale"]) == 35
    assert not data.check_freshness(prices, bench, date(2026, 12, 10), 0.95, 0.8)["ok"]


def test_refresh_targets_expected_session_even_when_few_stocks_have_it(monkeypatch):
    import types
    import numpy as np
    import pandas as pd
    from datetime import date
    from scanner import data

    idx = pd.bdate_range("2026-11-02", periods=21)               # idx[20] = the expected session; idx[19] = the day before
    full = pd.DataFrame({"Open": 1.0, "High": 2.0, "Low": 0.5, "Close": 1.5, "Volume": 10.0}, index=idx)
    old = full.iloc[:20]                                         # these stocks have not got the expected session yet
    raw = {f"A{i}.NS": full.copy() for i in range(3)} | {f"B{i}.NS": old.copy() for i in range(7)}    # only 30% have it
    monkeypatch.setattr(data, "ist_now", lambda: pd.Timestamp(idx[20]).to_pydatetime().replace(hour=18))
    monkeypatch.setattr(data, "dtime", data.dtime)

    def fake_download(chunk, **kw):
        cols = pd.MultiIndex.from_product([chunk, ["Open", "High", "Low", "Close", "Volume"]])
        return pd.DataFrame(np.tile(full.to_numpy(), (1, len(chunk))), index=full.index, columns=cols)

    monkeypatch.setitem(__import__("sys").modules, "yfinance", types.SimpleNamespace(download=fake_download, Ticker=lambda t: types.SimpleNamespace(history=lambda **k: full)))
    out = data.refresh_stale(raw, list(raw), expected=idx[20].date())
    assert all(idx[20] in df.index for df in out.values())


def test_telegram_messages_are_split_under_the_length_limit():
    from scanner import telegram
    text = "\n".join(f"<b>line {i}</b> " + "x" * 90 for i in range(200))        # ~20k characters
    parts = telegram.split_message(text)
    assert len(parts) > 1 and all(len(p) <= 3900 for p in parts) and "\n".join(parts) == text
    assert telegram.split_message("short") == ["short"]
    assert all(len(p) <= 3900 for p in telegram.split_message("y" * 9000))


def test_expectation_lean_rules():
    from scanner.financials import expectation
    assert expectation(None, None, 0, 0, None, None) is None
    assert expectation(25, 12, 4, 4, 1.8, 20)["lean"] == "GOOD"
    assert expectation(-10, -3, 0, 4, 3.8, 9)["lean"] == "WEAK"
    assert expectation(8, 5, 2, 4, 2.8, 5)["lean"] == "OK"
