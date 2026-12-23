import pandas as pd
from scanner.data import adjust_splits


def _frame(closes):
    idx = pd.bdate_range("2026-12-01", periods=len(closes))
    return pd.DataFrame({"Open": closes, "High": [c * 1.01 for c in closes], "Low": [c * 0.99 for c in closes],
                         "Close": closes, "Volume": [1000.0] * len(closes)}, index=idx)


def test_unadjusted_split_plus_bonus_is_rescaled():
    df = adjust_splits(_frame([35000, 35200, 34800, 1750, 1760]))        # 1:5 split + 3:1 bonus = 20x
    assert abs(df["Close"].iloc[0] - 1750) < 1
    assert df["Close"].iloc[3] == 1750 and df["Volume"].iloc[0] == 20000


def test_normal_moves_untouched():
    f = _frame([100, 90, 81, 73, 80])                                    # 10% daily drops are real
    assert adjust_splits(f).equals(f)


def test_no_false_stop_after_adjustment():
    from scanner.tracker import simulate
    df = adjust_splits(_frame([35000, 35200, 34800, 1750, 1760]))
    sig = {"stop": 1700.0, "target": 1900.0, "chase_limit": 1800.0, "max_hold": 10, "fill_price": 1750.0, "fill_date": "2026-12-03"}
    out = simulate(sig, df.iloc[3:], 0.3)
    assert out["status"] in ("OPEN", "INVALID") or out["status"] != "CLOSED_STOP"
