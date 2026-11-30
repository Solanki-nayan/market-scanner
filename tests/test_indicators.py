import numpy as np
import pandas as pd

from scanner import indicators as ind


def _frame(close):
    close = np.asarray(close, dtype=float)
    idx = pd.bdate_range("2024-01-01", periods=len(close))
    return pd.DataFrame({"Open": close, "High": close * 1.01, "Low": close * 0.99, "Close": close,
                         "Volume": 1_000_000.0}, index=idx)


def test_rsi_extremes():
    up = pd.Series(np.arange(1, 60, dtype=float))
    flat = pd.Series(np.full(60, 100.0))
    down = pd.Series(np.arange(60, 1, -1, dtype=float))
    assert ind.rsi(up).iloc[-1] > 99
    assert ind.rsi(flat).iloc[-1] == 50
    assert ind.rsi(down).iloc[-1] < 1


def test_rsi_bounded():
    rng = np.random.default_rng(0)
    r = ind.rsi(pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.02, 500))))).dropna()
    assert r.between(0, 100).all()


def test_atr_matches_constant_range():
    df = _frame(np.full(80, 100.0))  # high-low is always 2% of price = 2.0
    assert abs(ind.atr(df).iloc[-1] - 2.0) < 1e-6


def test_ema_needs_warmup():
    s = pd.Series(np.arange(100, dtype=float))
    e = ind.ema(s, 50)
    assert e.iloc[:49].isna().all() and pd.notna(e.iloc[49])


def test_add_indicators_columns_and_prev_high_is_shifted():
    df = _frame(100 + np.arange(300) * 0.1)
    d = ind.add_indicators(df)
    for col in ["ema20", "ema50", "ema200", "sma200", "rsi", "atr", "hh20_prev", "high252", "ret63", "turnover20"]:
        assert col in d.columns
    # hh20_prev on the last row must equal the max High of the 20 rows BEFORE it (excludes today)
    assert d["hh20_prev"].iloc[-1] == df["High"].iloc[-21:-1].max()


def test_weekly_resample():
    df = _frame(100 + np.arange(300) * 0.1)
    w = ind.add_weekly_indicators(ind.to_weekly(df))
    assert len(w) < len(df) / 4
    assert w["sma30"].notna().iloc[-1]
