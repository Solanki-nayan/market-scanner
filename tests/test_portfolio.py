import pandas as pd

from scanner import portfolio
from scanner.config import Config


def _df(rows):
    cols = ["signal_id", "symbol", "style", "status", "fill_date", "fill_price", "exit_date", "exit_price", "stop", "entry", "score", "r_net"]
    return pd.DataFrame(rows, columns=cols)


def _prices(sym, start="2026-12-01", n=10, px=100.0):
    idx = pd.bdate_range(start, periods=n)
    return {sym: pd.DataFrame({"Open": px, "High": px, "Low": px, "Close": px, "Volume": 1e6}, index=idx)}


def test_equal_amount_no_limits():
    cfg = Config()
    cfg.per_trade_amount = 10000.0
    rows = [[f"s{i}", f"S{i}", "SHORT", "OPEN", "2026-12-01", 100.0, None, None, 90.0, 100.0, 70, None] for i in range(200)]   # 200 positions at once
    rows.append(["w", "W", "LONG", "CLOSED_TARGET", "2026-12-01", 200.0, "2026-12-03", 220.0, 180.0, 200.0, 80, 0.95])
    rows.append(["p", "P", "SWING", "PENDING", None, None, None, None, 90.0, 100.0, 60, None])
    prices = {**{f"S{i}": _prices(f"S{i}")[f"S{i}"] for i in range(200)}, **_prices("W", px=220.0), **_prices("P")}
    pf = portfolio.build(_df(rows), prices, cfg, "2026-12-10")
    assert all(pf["alloc"][f"s{i}"]["taken"] and pf["alloc"][f"s{i}"]["qty"] == 100 for i in range(200))   # nothing is skipped
    assert pf["alloc"]["w"]["qty"] == 50 and pf["alloc"]["w"]["pnl"] > 900                              # equal ~Rs 10,000 each
    assert pf["alloc"]["p"]["planned"] and pf["alloc"]["p"]["qty"] == 100
    s = pf["sleeves"]
    assert s["TRADE"]["open"] == 200 and s["INVEST"]["closed"] == 1 and s["INVEST"]["win_rate"] == 100.0
    assert s["TRADE"]["total_pnl"] < 0                                                                 # only costs were paid at flat prices


def test_empty_history():
    assert portfolio.build(_df([]), {}, Config(), "2026-12-10")["sleeves"] == {}
