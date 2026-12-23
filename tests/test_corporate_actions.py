import sys, types
from datetime import date
import pandas as pd


def test_fetch_splits_filters_recent(monkeypatch):
    sp = pd.Series([20.0, 2.0], index=pd.to_datetime(["2026-12-23", "2020-01-01"]))
    fake = types.SimpleNamespace(Ticker=lambda t: types.SimpleNamespace(splits=sp))
    monkeypatch.setitem(sys.modules, "yfinance", fake)
    from scanner.corporate_actions import fetch_splits
    out = fetch_splits(["BOSCHLTD"], today=date(2026, 12, 23))
    assert out == {"BOSCHLTD": [{"date": "2026-12-23", "ratio": 20.0}]}
