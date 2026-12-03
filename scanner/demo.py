"""Synthetic market data so the full pipeline can be exercised offline:
    python -m scanner.main scan --demo --dry-run
Nothing here is real. The builders below are also used by the unit tests.
"""
from __future__ import annotations

import hashlib
from datetime import datetime

import numpy as np
import pandas as pd

from .data import IST

N_DAYS = 760


def _index(n: int) -> pd.DatetimeIndex:
    end = pd.Timestamp(datetime.now(IST).date()) - pd.Timedelta(days=1)
    while end.weekday() >= 5:
        end -= pd.Timedelta(days=1)
    return pd.bdate_range(end=end, periods=n)


def _walk(rng, n, drift, vol, start):
    return start * np.exp(np.cumsum(rng.normal(drift, vol, n)))


def _frame(close, rng, idx, vol_base=1_200_000, intraday=0.008) -> pd.DataFrame:
    n = len(close)
    prev = np.concatenate([[close[0]], close[:-1]])
    open_ = prev * (1 + rng.normal(0, 0.002, n))
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, intraday, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, intraday, n)))
    vol = vol_base * rng.lognormal(0, 0.25, n)
    return pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close, "Volume": vol}, index=idx)


def _append(df, when, open_, close, vol_mult) -> pd.DataFrame:
    row = pd.DataFrame(
        {"Open": [open_], "High": [max(open_, close) * 1.002], "Low": [min(open_, close) * 0.998],
         "Close": [close], "Volume": [df["Volume"].iloc[-20:].mean() * vol_mult]},
        index=[when],
    )
    return pd.concat([df, row])


# --------------------------------------------------------------- engineered setups
def trend_series(seed: int, drift: float, vol: float = 0.011, start: float = 300.0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = _index(N_DAYS)
    return _frame(_walk(rng, len(idx), drift, vol, start), rng, idx)


def breakout_series(seed: int = 1) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = _index(N_DAYS)
    n_base = len(idx) - 1
    up = _walk(rng, n_base - 30, 0.0012, 0.010, 300)
    cons = up[-1] * (1 + 0.012 * np.sin(np.arange(30) / 3.0) + rng.normal(0, 0.002, 30))
    df = _frame(np.concatenate([up, cons]), rng, idx[:n_base])
    hh = df["High"].iloc[-20:].max()
    return _append(df, idx[-1], hh * 0.999, hh * 1.008, 2.5)


def pullback_series(seed: int = 2) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = _index(N_DAYS)
    n_base = len(idx) - 1
    up = _walk(rng, n_base - 4, 0.0015, 0.008, 200)
    dip = up[-1] * np.cumprod(1 + np.array([-0.010, -0.010, -0.008, -0.002]))
    df = _frame(np.concatenate([up, dip]), rng, idx[:n_base])
    last = df["Close"].iloc[-1]
    return _append(df, idx[-1], last * 0.998, last * 1.012, 1.0)


def momentum_series(seed: int = 3) -> pd.DataFrame:
    return trend_series(seed, drift=0.0016, vol=0.009, start=250.0)


def midterm_series(seed: int = 4) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = _index(N_DAYS)
    n_base = len(idx) - 1
    up = _walk(rng, n_base - 50, 0.0012, 0.009, 250)
    cons = up[-1] * (1 + 0.015 * np.sin(np.arange(50) / 5.0) + rng.normal(0, 0.002, 50))
    df = _frame(np.concatenate([up, cons]), rng, idx[:n_base])
    hh = df["High"].iloc[-50:].max()
    return _append(df, idx[-1], hh * 0.999, hh * 1.010, 2.0)


def bench_series(seed: int = 99) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = _index(N_DAYS)
    close = _walk(rng, len(idx), 0.0004, 0.006, 20000.0)
    df = _frame(close, rng, idx, vol_base=0, intraday=0.004)
    df["Volume"] = 0.0
    return df


# ------------------------------------------------------------------- demo market
def universe() -> pd.DataFrame:
    rows = [("DEMOBRK1", "Demo Breakout One"), ("DEMOBRK2", "Demo Breakout Two"),
            ("DEMOPB1", "Demo Pullback One"), ("DEMOPB2", "Demo Pullback Two"),
            ("DEMOMOM1", "Demo Momentum One"), ("DEMOMOM2", "Demo Momentum Two"),
            ("DEMOMID1", "Demo Midterm One"), ("DEMOMID2", "Demo Midterm Two")]
    rows += [(f"DEMOUP{i:02d}", f"Demo Uptrend {i:02d}") for i in range(1, 21)]
    rows += [(f"DEMOFLAT{i:02d}", f"Demo Flat {i:02d}") for i in range(1, 11)]
    rows += [(f"DEMODOWN{i:02d}", f"Demo Downtrend {i:02d}") for i in range(1, 8)]
    df = pd.DataFrame(rows, columns=["symbol", "name"])
    df["sector"] = [f"Demo Sector {i % 6}" for i in range(len(df))]  # exercises the per-sector cap
    df["ticker"] = df["symbol"] + ".NS"
    return df


def load_market(uni: pd.DataFrame, cfg=None):
    prices = {}
    for sym in uni["symbol"]:
        seed = int(hashlib.md5(sym.encode()).hexdigest()[:6], 16)
        if sym.startswith("DEMOBRK"):
            df = breakout_series(seed)
        elif sym.startswith("DEMOPB"):
            df = pullback_series(seed)
        elif sym.startswith("DEMOMOM"):
            df = momentum_series(seed)
        elif sym.startswith("DEMOMID"):
            df = midterm_series(seed)
        elif sym.startswith("DEMOUP"):
            df = trend_series(seed, drift=0.0004 + (seed % 7) * 0.0001)
        elif sym.startswith("DEMOFLAT"):
            df = trend_series(seed, drift=0.0)
        else:
            df = trend_series(seed, drift=-0.0006)
        prices[sym] = df
    return prices, bench_series()


def fake_info(ticker: str) -> dict:
    """Deterministic fake fundamentals for --demo."""
    good = int(hashlib.md5(ticker.encode()).hexdigest(), 16) % 3 != 0
    return {
        "returnOnEquity": 0.22 if good else 0.06, "debtToEquity": 25.0 if good else 160.0,
        "revenueGrowth": 0.16 if good else 0.01, "earningsGrowth": 0.19 if good else -0.05,
        "profitMargins": 0.17 if good else 0.03, "trailingPE": 24.0 if good else 70.0,
        "sector": "Technology",
    }
