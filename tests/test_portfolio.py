import pandas as pd

from scanner import portfolio
from scanner.config import Config


def _df(rows):
    cols = ["signal_id", "symbol", "style", "status", "fill_date", "fill_price", "exit_date", "exit_price", "stop", "entry", "score"]
    return pd.DataFrame(rows, columns=cols)


def _prices(sym, start="2026-12-01", n=10, px=100.0):
    idx = pd.bdate_range(start, periods=n)
    return {sym: pd.DataFrame({"Open": px, "High": px, "Low": px, "Close": px, "Volume": 1e6}, index=idx)}


def test_cash_limits_and_pnl():
    cfg = Config()
    cfg.capital = 100000.0
    df = _df([
        ["a", "AAA", "SHORT", "CLOSED_TARGET", "2026-12-01", 100.0, "2026-12-03", 110.0, 90.0, 100.0, 80],
        ["b", "BBB", "LONG", "OPEN", "2026-12-01", 100.0, None, None, 50.0, 100.0, 70],
        ["c", "CCC", "LONG", "PENDING", None, None, None, None, 50.0, 100.0, 60],
    ])
    prices = {**_prices("AAA"), **_prices("BBB"), **_prices("CCC")}
    pf = portfolio.build(df, prices, cfg, "2026-12-10")
    a = pf["alloc"]
    assert a["a"]["taken"] and a["a"]["qty"] == 100          # 1% of 100k risk / Rs 10 per share
    assert a["a"]["pnl"] > 900                               # ~ +Rs 1000 minus costs
    assert a["b"]["qty"] == 100                              # 10% of 100k at Rs 100
    s = pf["sleeves"]
    assert s["TRADE"]["closed"] == 1 and s["INVEST"]["open"] == 1
    assert s["INVEST"]["equity"] < 100000 + 1 and s["INVEST"]["cash"] >= 0


def test_not_taken_when_no_cash():
    cfg = Config()
    cfg.capital = 1000.0
    df = _df([["a", "AAA", "LONG", "OPEN", "2026-12-01", 500.0, None, None, 400.0, 500.0, 70],
              ["b", "BBB", "LONG", "OPEN", "2026-12-01", 450.0, None, None, 400.0, 450.0, 60]])
    pf = portfolio.build(df, {**_prices("AAA"), **_prices("BBB")}, cfg, "2026-12-10")
    assert not pf["alloc"]["a"]["taken"] and pf["alloc"]["a"]["reason"] == "no cash"   # 10% of Rs 1000 < one share
