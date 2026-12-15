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
