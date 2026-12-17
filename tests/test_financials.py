import json
from datetime import date

import pandas as pd

from scanner import financials


def test_series_and_yoy():
    cols = pd.to_datetime(["2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31", "2026-03-31", "2026-06-30"])
    df = pd.DataFrame([[100e7, 110e7, 120e7, 130e7, 150e7, 165e7]], index=["Total Revenue"], columns=cols)
    s = financials._series(df, "Total Revenue", n=6)
    assert s[-1] == ["2026-06-30", 165.0] and len(s) == 6
    assert financials._yoy(s, 4) == 50.0                        # 165 vs 110


def test_build_caches_and_survives_failures(tmp_path):
    calls = []

    def fake(sym, today):
        calls.append(sym)
        if sym == "BAD":
            raise RuntimeError("boom")
        return {"trailingPE": 20.0, "next_results": "2026-12-30", "annual_revenue": [["2025-03-31", 10.0]]}

    out = tmp_path / "f.json"
    p = financials.build(["AAA", "BAD"], tmp_path / "c.json", out, date(2026, 12, 17), fetch=fake, nse=False)
    assert "AAA" in p["stocks"] and "BAD" not in p["stocks"] and p["stocks"]["AAA"]["next_results"] == "2026-12-30"
    financials.build(["AAA"], tmp_path / "c.json", out, date(2026, 12, 18), fetch=fake, nse=False)
    assert calls.count("AAA") == 1                               # cached for 3 days
    assert json.loads(out.read_text())["stocks"]["AAA"]["trailingPE"] == 20.0


def test_nse_pct_finder():
    assert financials._find_pct({"data": [{"pr_and_prgrp": "54.2", "x": 1}]}, "pr", "prgrp") == 54.2
