import pandas as pd

from scanner.tracker import simulate


def _bars(rows):
    idx = pd.bdate_range("2026-12-02", periods=len(rows))
    return pd.DataFrame(rows, columns=["Open", "High", "Low", "Close"], index=idx)


def test_prefilled_same_day_target_and_stop():
    sig = {"stop": 90.0, "target": 120.0, "chase_limit": 101.0, "max_hold": 10, "fill_price": 100.0, "fill_date": "2026-12-01"}
    out = simulate(sig, _bars([[102, 105, 99, 104], [104, 121, 103, 118]]), 0.3, prefilled=True)
    assert out["status"] == "CLOSED_TARGET" and out["fill_price"] == 100.0 and out["fill_date"] == "2026-12-01"
    # a gap far above the skip level would be INVALID in next-open mode, but a same-day buy is already done
    out = simulate(sig, _bars([[130, 131, 125, 128]]), 0.3, prefilled=True)
    assert out["status"].startswith("CLOSED")
    out = simulate(sig, _bars([[95, 96, 85, 88]]), 0.3, prefilled=True)
    assert out["status"] == "CLOSED_STOP" and out["exit_price"] == 90.0
