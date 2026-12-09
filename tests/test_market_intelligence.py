import json

import pandas as pd

from scanner import market_intelligence as mi
from scanner.market_intelligence import _find_records, _normalise_flow


def test_find_records_extracts_daily_rows():
    payload = {"data": [{"date": "2026-12-08", "fii_net": 1200, "dii_net": -300}]}
    assert _find_records(payload) == payload["data"]


def test_normalise_flow_supports_net_fields():
    row = {"date": "2026-12-08", "fii_net": "1,234.50", "dii_net": "-456.25"}
    assert _normalise_flow(row) == {
        "date": "2026-12-08", "fii_net_cr": 1234.5, "dii_net_cr": -456.25, "status": "reported"
    }


def test_normalise_flow_can_calculate_net_from_gross():
    row = {"trade_date": "08-12-2026", "fpi_buy": "1000", "fpi_sell": "750",
           "dii_purchase": "900", "dii_sales": "1100"}
    result = _normalise_flow(row)
    assert result["fii_net_cr"] == 250
    assert result["dii_net_cr"] == -200


def test_normalise_flow_rejects_rows_without_flow_values():
    assert _normalise_flow({"date": "2026-12-08", "note": "pending"}) is None


def test_build_liquidity_universe_sorts_by_average_turnover(tmp_path, monkeypatch):
    master = pd.DataFrame({"symbol": ["AAA", "BBB", "CCC"], "name": ["A", "B", "C"], "sector": ["IT", "Bank", "Auto"], "ticker": ["AAA.NS", "BBB.NS", "CCC.NS"]})
    monkeypatch.setattr(mi, "_read_equity_master", lambda: master.copy())
    monkeypatch.setattr(mi, "_sector_map", lambda: {})
    monkeypatch.setattr(mi, "_fetch_liquidity", lambda tickers: {
        "AAA.NS": {"avg_turnover_cr": 10.0, "avg_volume": 1000},
        "BBB.NS": {"avg_turnover_cr": 30.0, "avg_volume": 2000},
        "CCC.NS": {"avg_turnover_cr": 20.0, "avg_volume": 1500},
    })
    monkeypatch.setattr(mi, "ROOT", tmp_path)
    monkeypatch.setattr(mi, "DATA_DIR", tmp_path / "data")
    result = mi.build_liquidity_universe(limit=2)
    assert result["count"] == 2
    assert [x["symbol"] for x in result["stocks"]] == ["BBB", "CCC"]
    assert result["status"] == "ready"
    assert (tmp_path / "docs" / "market-universe.json").exists()
    assert (tmp_path / "data" / "market-universe.csv").exists()


def test_partial_liquidity_refresh_preserves_previous_complete_universe(tmp_path, monkeypatch):
    old_stocks = [{"symbol": f"S{i}", "avg_turnover_cr": 1.0} for i in range(3)]
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "market-universe.json").write_text(json.dumps({"stocks": old_stocks, "count": 3, "status": "ready"}))
    master = pd.DataFrame({"symbol": ["AAA"], "name": ["A"], "sector": ["IT"], "ticker": ["AAA.NS"]})
    monkeypatch.setattr(mi, "_read_equity_master", lambda: master.copy())
    monkeypatch.setattr(mi, "_sector_map", lambda: {})
    monkeypatch.setattr(mi, "_fetch_liquidity", lambda tickers: {"AAA.NS": {"avg_turnover_cr": 10.0, "avg_volume": 1000}})
    monkeypatch.setattr(mi, "ROOT", tmp_path)
    monkeypatch.setattr(mi, "DATA_DIR", tmp_path / "data")
    result = mi.build_liquidity_universe(limit=3)
    assert result["count"] == 3
    assert result["stocks"] == old_stocks
    assert "last_check_warning" in result
