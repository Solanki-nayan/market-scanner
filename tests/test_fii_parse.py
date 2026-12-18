from scanner.market_intelligence import normalise_rows


def test_long_format_nse_style():
    rows = [{"category": "DII", "date": "15-Dec-2026", "buyValue": "100", "sellValue": "60", "netValue": "40"},
            {"category": "FII/FPI *", "date": "15-Dec-2026", "buyValue": "1", "sellValue": "11", "netValue": "-10"}]
    out = normalise_rows(rows)
    assert out == [{"date": "2026-12-15", "fii_net_cr": -10.0, "dii_net_cr": 40.0, "status": "reported"}]


def test_nested_wide_does_not_collide():
    out = normalise_rows([{"date": "2026-12-15", "fii": {"net": -5, "buy": 1, "sell": 6}, "dii": {"net": 7}}])
    assert out[0]["fii_net_cr"] == -5 and out[0]["dii_net_cr"] == 7


def test_buy_sell_fallback():
    out = normalise_rows([{"date": "2026-12-15", "fiiBuy": 10, "fiiSell": 4, "diiBuy": 5, "diiSell": 9}])
    assert out[0]["fii_net_cr"] == 6 and out[0]["dii_net_cr"] == -4


def test_deals_parser_and_screens():
    import numpy as np
    import pandas as pd
    from scanner.market_intelligence import parse_deals
    from scanner import screens
    csv = ("Date,Symbol,Security Name,Client Name,Buy/Sell,Quantity Traded,Trade Price / Wght. Avg. Price,Remarks\n"
           "15-DEC-2026,ABC,ABC Ltd,XYZ FUND,BUY,1000000,250.5,-\n")
    r = parse_deals(csv, "bulk")
    assert r and r[0]["symbol"] == "ABC" and r[0]["side"] == "BUY" and abs(r[0]["value_cr"] - 25.05) < 0.01
    idx = pd.bdate_range("2026-01-01", periods=120)
    close = np.linspace(100, 150, 120)
    close[-1] = 156.0
    df = pd.DataFrame({"Open": close, "High": close * 1.005, "Low": close * 0.99, "Close": close, "Volume": [1e6] * 119 + [3e6]}, index=idx)
    out = screens.build({"AAA": df}, {"AAA": "Tech"}, {"AAA": 61.0}, "2026-06-15")
    assert out["near_high"][0]["symbol"] == "AAA" and out["near_high"][0]["breakout"] is True
    assert out["vol_spikes"][0]["vol_ratio"] > 2 and out["vol_spikes"][0]["deliv_pct"] == 61.0

    # live-screens baseline: per-stock reference levels for the page to recompute from live quotes
    b = out["base"]["AAA"]
    assert len(b) == 10 and b[7] is not None and b[9] is None and b[0] >= b[1] and b[2] <= b[0] and b[3] == 1000000 and b[6] == 61.0
