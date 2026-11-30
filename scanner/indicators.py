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


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    c, v = d["Close"], d["Volume"]
    for n in (20, 50, 100, 200):
        d[f"ema{n}"] = ema(c, n)
    d["sma200"] = sma(c, 200)
    d["rsi"] = rsi(c, 14)
    d["atr"] = atr(d, 14)
    d["vol_avg20"] = v.rolling(20).mean()
    d["turnover20"] = (c * v).rolling(20).mean()
    d["hh20_prev"] = d["High"].rolling(20).max().shift(1)  # highest high of the PREVIOUS 20 sessions
    d["high252"] = d["High"].rolling(252, min_periods=200).max()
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
