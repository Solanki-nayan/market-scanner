"""Indicators in plain pandas/numpy (no TA-Lib, so it installs anywhere)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False, min_periods=n).mean()


def sma(s: pd.Series, n: int) -> pd.Series:
    return s.rolling(n).mean()


def rsi(close: pd.Series, n: int = 14) -> pd.Series:
    """Wilder RSI."""
    delta = close.diff()
    up = delta.clip(lower=0.0)
    down = -delta.clip(upper=0.0)
    avg_up = up.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
    avg_dn = down.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
    rs = avg_up / avg_dn.replace(0.0, np.nan)
    out = 100.0 - 100.0 / (1.0 + rs)
    out = out.where(~((avg_dn == 0) & (avg_up > 0)), 100.0)
    out = out.where(~((avg_dn == 0) & (avg_up == 0)), 50.0)
    return out


def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    """Wilder Average True Range."""
    prev_close = df["Close"].shift(1)
    tr = pd.concat(
        [df["High"] - df["Low"], (df["High"] - prev_close).abs(), (df["Low"] - prev_close).abs()],
        axis=1,
    ).max(axis=1)
    return tr.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()


def adx(df: pd.DataFrame, n: int = 14) -> pd.Series:
    """Wilder ADX: trend strength regardless of direction (below ~20 = no real trend)."""
    up = df["High"].diff()
    dn = -df["Low"].diff()
    plus_dm = pd.Series(np.where((up > dn) & (up > 0), up, 0.0), index=df.index)
    minus_dm = pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0), index=df.index)
    prev_close = df["Close"].shift(1)
    tr = pd.concat([df["High"] - df["Low"], (df["High"] - prev_close).abs(), (df["Low"] - prev_close).abs()],
                   axis=1).max(axis=1)
    a = 1.0 / n
    atr_w = tr.ewm(alpha=a, adjust=False, min_periods=n).mean()
    pdi = 100.0 * plus_dm.ewm(alpha=a, adjust=False, min_periods=n).mean() / atr_w
    mdi = 100.0 * minus_dm.ewm(alpha=a, adjust=False, min_periods=n).mean() / atr_w
    dx = 100.0 * (pdi - mdi).abs() / (pdi + mdi).replace(0.0, np.nan)
    return dx.ewm(alpha=a, adjust=False, min_periods=n).mean()


def pivot_highs(high: pd.Series, k: int = 3) -> pd.Series:
    """Confirmed swing highs: a bar whose High is the maximum of the k bars either side. A pivot only becomes
    known k bars later, so the last k bars never contain one (no look-ahead)."""
    win = 2 * k + 1
    is_max = high.rolling(win, center=True).max() == high
    return high.where(is_max)


def nearest_resistance(d: pd.DataFrame, price: float, lookback: int = 250, k: int = 3) -> float | None:
    """Closest confirmed swing high above `price` within the lookback, or None (open sky / all-time high)."""
    h = d["High"].iloc[-lookback:]
    piv = pivot_highs(h, k).dropna()
    above = piv[piv > price * 1.003]
    return float(above.min()) if len(above) else None


def failed_breakouts(d: pd.DataFrame, bars: int = 10) -> int:
    """How many of the last `bars` sessions (before today) poked above the prior 20-day high but closed back below it."""
    x = d.iloc[-bars - 1:-1]
    return int(((x["High"] > x["hh20_prev"]) & (x["Close"] < x["hh20_prev"])).sum())


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    c, v = d["Close"], d["Volume"]
    d["adx"] = adx(d, 14)
    # Bollinger bandwidth relative to its own 120-day median: < 1 means the stock has been coiling
    mid = c.rolling(20).mean()
    bbw = 4.0 * c.rolling(20).std() / mid
    d["bbw_ratio"] = bbw / bbw.rolling(120, min_periods=60).median()
    d["bbw_min10"] = d["bbw_ratio"].rolling(10).min().shift(1)   # tightest reading in the 10 sessions BEFORE today
    # accumulation / distribution: volume-weighted close location over 20 sessions, in [-1, 1]
    rng = (d["High"] - d["Low"]).replace(0.0, np.nan)
    clv = ((c - d["Low"]) - (d["High"] - c)) / rng
    d["acc20"] = (clv.fillna(0.0) * v).rolling(20).sum() / v.rolling(20).sum().replace(0.0, np.nan)
    sign = np.sign(c.diff()).fillna(0.0)
    obv = (sign * v).cumsum()
    d["obv_trend"] = (obv - obv.shift(20)) / v.rolling(20).sum().replace(0.0, np.nan)
    # bearish divergence (log only): price above its level 20 bars ago while RSI is lower
    r14 = rsi(c, 14)
    d["bear_div"] = ((c > c.shift(20)) & (c >= c.rolling(20).max()) & (r14 < r14.shift(20) - 3)).astype(float)
    for n in (20, 50, 100, 200):
        d[f"ema{n}"] = ema(c, n)
    d["sma200"] = sma(c, 200)
    d["rsi"] = rsi(c, 14)
    d["atr"] = atr(d, 14)
    d["vol_avg20"] = v.rolling(20).mean()
    d["turnover20"] = (c * v).rolling(20).mean()
    d["hh20_prev"] = d["High"].rolling(20).max().shift(1)  # highest high of the PREVIOUS 20 sessions
    d["high252"] = d["High"].rolling(252, min_periods=200).max()
    d["low252"] = d["Low"].rolling(252, min_periods=200).min()
    d["ret63"] = c.pct_change(63)
    d["ret126"] = c.pct_change(126)
    d["sma200_slope"] = d["sma200"] - d["sma200"].shift(20)
    return d


def to_weekly(df: pd.DataFrame) -> pd.DataFrame:
    agg = {"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"}
    return df.resample("W-FRI").agg(agg).dropna(subset=["Close"])


def add_weekly_indicators(w: pd.DataFrame) -> pd.DataFrame:
    w = w.copy()
    c = w["Close"]
    w["sma30"] = sma(c, 30)
    w["ema10"] = ema(c, 10)
    w["rsi"] = rsi(c, 14)
    w["atr"] = atr(w, 14)
    w["hh10_prev"] = w["High"].rolling(10).max().shift(1)
    w["ll10"] = w["Low"].rolling(10).min()
    w["sma30_slope"] = w["sma30"] - w["sma30"].shift(4)
    return w
