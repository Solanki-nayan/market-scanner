"""Market data from Yahoo Finance via yfinance (free, unofficial, end-of-day quality).

yfinance is imported lazily so unit tests and --demo mode work without it installed.
"""
from __future__ import annotations

import time
from datetime import datetime, time as dtime
from zoneinfo import ZoneInfo

import pandas as pd

from .config import Config

IST = ZoneInfo("Asia/Kolkata")
OHLCV = ["Open", "High", "Low", "Close", "Volume"]
BENCH_TICKER = "^NSEI"

CUES = [
    ("S&P 500", "^GSPC"),
    ("Nasdaq", "^IXIC"),
    ("Nikkei 225", "^N225"),
    ("Brent crude", "BZ=F"),
    ("USD/INR", "INR=X"),
    ("India VIX", "^INDIAVIX"),
]


class DataError(RuntimeError):
    """Raised when market data could not be fetched well enough to trust a scan."""


def ist_now() -> datetime:
    return datetime.now(IST)


def _clean(df: pd.DataFrame | None) -> pd.DataFrame | None:
    if df is None or df.empty or not all(c in df.columns for c in OHLCV):
        return None
    out = df[OHLCV].dropna(subset=["Open", "High", "Low", "Close"]).copy()
    out = out[~out.index.duplicated(keep="last")].sort_index()
    out.index = pd.to_datetime(out.index).tz_localize(None)
    out["Volume"] = out["Volume"].fillna(0.0)
    return out if len(out) else None


def _normalize(raw: pd.DataFrame | None, tickers: list[str]) -> dict[str, pd.DataFrame]:
    """Turn whatever shape yf.download returned into {ticker: OHLCV frame}."""
    result: dict[str, pd.DataFrame] = {}
    if raw is None or raw.empty:
        return result
    if isinstance(raw.columns, pd.MultiIndex):
        lvl0 = set(raw.columns.get_level_values(0))
        ticker_level = 0 if any(t in lvl0 for t in tickers) else 1
        for t in tickers:
            try:
                sub = raw.xs(t, axis=1, level=ticker_level)
            except KeyError:
                continue
            cleaned = _clean(sub)
            if cleaned is not None:
                result[t] = cleaned
    elif len(tickers) == 1:
        cleaned = _clean(raw)
        if cleaned is not None:
            result[tickers[0]] = cleaned
    return result


def drop_partial_bar(df: pd.DataFrame | None, now: datetime | None = None) -> pd.DataFrame | None:
    """If the last candle is today's and the market has not closed, it is incomplete: drop it."""
    now = now or ist_now()
    if df is None or df.empty:
        return df
    if df.index[-1].date() == now.date() and now.time() < dtime(15, 45):
        return df.iloc[:-1]
    return df


def fetch_history(
    tickers: list[str], period: str = "3y", batch_size: int = 80, retries: int = 2
) -> dict[str, pd.DataFrame]:
    import yfinance as yf

    out: dict[str, pd.DataFrame] = {}
    for i in range(0, len(tickers), batch_size):
        chunk = tickers[i : i + batch_size]
        got: dict[str, pd.DataFrame] = {}
        for attempt in range(retries + 1):
            try:
                raw = yf.download(
                    chunk, period=period, interval="1d", group_by="ticker",
                    auto_adjust=True, threads=True, progress=False,
                )
                got = _normalize(raw, chunk)
                if got:
                    break
            except Exception as exc:
                print(f"[data] batch {i // batch_size + 1} attempt {attempt + 1} failed: {exc}")
            time.sleep(3 * (attempt + 1))
        print(f"[data] batch {i // batch_size + 1}: {len(got)}/{len(chunk)} tickers")
        out.update(got)
        time.sleep(1.0)
    return out


def load_market(universe: pd.DataFrame, cfg: Config) -> tuple[dict[str, pd.DataFrame], pd.DataFrame | None]:
    """Returns ({symbol: candles}, nifty_candles). Raises DataError if coverage is too low."""
    tickers = list(universe["ticker"])
    t2s = dict(zip(universe["ticker"], universe["symbol"]))
    now = ist_now()

    raw = fetch_history(tickers, cfg.history_period, cfg.batch_size)
    prices: dict[str, pd.DataFrame] = {}
    for t, df in raw.items():
        df = drop_partial_bar(df, now)
        if df is not None and len(df) >= 30:
            prices[t2s[t]] = df

    coverage = len(prices) / max(1, len(tickers))
    if coverage < cfg.min_data_coverage:
        raise DataError(
            f"only {len(prices)}/{len(tickers)} tickers downloaded ({coverage:.0%}). "
            "Yahoo may be rate-limiting this server; try again later."
        )

    bench_raw = fetch_history([BENCH_TICKER], cfg.history_period, 1)
    bench = drop_partial_bar(bench_raw.get(BENCH_TICKER), now)
    return prices, bench


def load_symbols(symbols: list[str], cfg: Config) -> dict[str, pd.DataFrame]:
    """Candles for specific NSE symbols only (used by the morning brief)."""
    if not symbols:
        return {}
    now = ist_now()
    raw = fetch_history([f"{s}.NS" for s in symbols], cfg.history_period, cfg.batch_size)
    out = {}
    for t, df in raw.items():
        df = drop_partial_bar(df, now)
        if df is not None and len(df):
            out[t[:-3]] = df
    return out


def load_bench(cfg: Config) -> pd.DataFrame | None:
    raw = fetch_history([BENCH_TICKER], cfg.history_period, 1)
    return drop_partial_bar(raw.get(BENCH_TICKER))


def global_cues() -> list[tuple[str, float, float]]:
    """[(label, last_close, pct_change_vs_previous_close)] for a few global markers."""
    import yfinance as yf

    out = []
    for label, ticker in CUES:
        try:
            raw = yf.download(ticker, period="10d", interval="1d", auto_adjust=True, progress=False)
            df = _normalize(raw, [ticker]).get(ticker)
            if df is None or len(df) < 2:
                continue
            last, prev = float(df["Close"].iloc[-1]), float(df["Close"].iloc[-2])
            out.append((label, last, (last / prev - 1.0) * 100.0))
        except Exception as exc:
            print(f"[cues] {label} failed: {exc}")
    return out
