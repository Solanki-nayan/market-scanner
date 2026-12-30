"""Market data from Yahoo Finance via yfinance (free, unofficial, end-of-day quality).

yfinance is imported lazily so unit tests and --demo mode work without it installed.
"""
from __future__ import annotations

import time
from datetime import date, datetime, time as dtime, timedelta
from pathlib import Path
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


def load_holidays(path) -> set:
    """Optional file of NSE trading holidays, one YYYY-MM-DD per line ('#' comments allowed)."""
    out = set()
    p = Path(path)
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            tok = line.split("#", 1)[0].strip()
            try:
                out.add(date.fromisoformat(tok))
            except ValueError:
                continue
    return out


def expected_session(now: datetime | None = None, holidays: set | None = None) -> date:
    """The latest trading session whose daily candle should be final at `now` (IST).

    Weekday after 15:45 -> today; otherwise the previous weekday (weekends and listed holidays skipped).
    """
    now = now or ist_now()
    holidays = holidays or set()
    d = now.date()
    if d.weekday() >= 5 or d in holidays or now.time() < dtime(15, 45):
        d -= timedelta(days=1)
    while d.weekday() >= 5 or d in holidays:
        d -= timedelta(days=1)
    return d


def check_freshness(prices: dict, bench: pd.DataFrame | None, expected: date, min_share: float,
                    partial_share: float | None = None) -> dict:
    """Is the downloaded data complete enough to scan? Returns a dict with ok / reason / data_date / stale list.

    Rules: the stocks' most common latest-candle date must be the expected session, Nifty must have that same
    candle, and at least `min_share` of the downloaded stocks must have it. Stocks lagging behind are returned
    in `stale` so the scan can exclude them instead of using a day-old price.
    """
    if not prices:
        return {"ok": False, "reason": "no price data downloaded", "data_date": None, "stale": [], "fresh": 0, "total": 0}
    last = pd.Series({sym: df.index[-1].date() for sym, df in prices.items()})
    data_date = last.mode().iloc[0]
    stale = sorted(last.index[last != data_date])
    fresh, total = int((last == data_date).sum()), len(last)
    bench_date = bench.index[-1].date() if bench is not None and len(bench) else None
    out = {"ok": True, "reason": "", "data_date": data_date.isoformat(), "stale": stale, "fresh": fresh,
           "total": total, "bench_date": bench_date.isoformat() if bench_date else None}
    if data_date < expected:
        out.update(ok=False, reason=f"latest candle is {data_date:%d %b} but {expected:%d %b} is expected "
                                    "(Yahoo has not published it yet, or the market was closed)")
    elif bench_date is None or bench_date != data_date:
        out.update(ok=False, reason=f"Nifty's latest candle ({bench_date}) does not match the stocks' ({data_date})")
    elif fresh / total < min_share:
        if partial_share is not None and fresh / total >= partial_share:
            out["partial"] = True          # scan only the stocks that have the candle; the report says how many were left out
        else:
            out.update(ok=False, reason=f"only {fresh}/{total} stocks have the {data_date:%d %b} candle "
                                        f"(need {min_share:.0%})")
    return out


SPLIT_RATIOS = (1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 100)


def adjust_splits(df: pd.DataFrame) -> pd.DataFrame:
    """Yahoo sometimes serves the post-split candle before it re-adjusts the older ones (ex-date day).
    NSE price bands never allow a one-day move that big, so a >40% close-to-close drop is an unadjusted
    split / bonus: divide every earlier price by the snapped ratio (volume multiplied) so levels stay comparable."""
    if df is None or len(df) < 3:
        return df
    close = df["Close"].astype(float)
    r = (close / close.shift(1)).iloc[1:]
    hits = r[(r < 0.6) | (r > 1.8)]
    if hits.empty:
        return df
    out = df.copy()
    for ts, ratio in hits.items():
        f = (1.0 / ratio) if ratio < 1 else ratio          # >1 means "prices fell by f" (split); reverse split inverted below
        snap = min(SPLIT_RATIOS, key=lambda x: abs(x / f - 1))
        if abs(snap / f - 1) > 0.12:
            if f < 2.5:
                continue                                    # ambiguous, leave alone
            snap = round(f, 2)
        mult = 1.0 / snap if ratio < 1 else snap            # split: shrink history; reverse split: grow it
        before = out.index < ts
        for c in ("Open", "High", "Low", "Close"):
            out.loc[before, c] = out.loc[before, c] * mult
        out.loc[before, "Volume"] = out.loc[before, "Volume"] / mult
    return out


def _clean(df: pd.DataFrame | None) -> pd.DataFrame | None:
    if df is None or df.empty or not all(c in df.columns for c in OHLCV):
        return None
    out = df[OHLCV].dropna(subset=["Open", "High", "Low", "Close"]).copy()
    out = out[~out.index.duplicated(keep="last")].sort_index()
    out.index = pd.to_datetime(out.index).tz_localize(None)
    out["Volume"] = out["Volume"].fillna(0.0)
    out = adjust_splits(out)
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


def refresh_stale(raw: dict[str, pd.DataFrame], tickers: list[str], budget_s: float = 420.0, expected: date | None = None) -> dict[str, pd.DataFrame]:
    """Yahoo's big batch downloads sometimes leave a day's candle empty for a third of the stocks (the row is missing
    even though the candle exists, and the next day's row can be present). Find the latest COMPLETE session, re-ask for
    the stocks that lack it (small batches, then one by one) and fill the missing rows in."""
    import collections
    import yfinance as yf

    if not raw:
        return raw
    now = ist_now()
    seen = collections.Counter(d for df in raw.values() for d in {x.date() for x in df.index[-5:]})
    live_day = now.date() if now.time() < dtime(15, 45) else None             # today's bar is still forming
    full = [d for d, n in seen.items() if d != live_day and n >= 0.5 * len(raw)]
    # Yahoo publishes a session's candles gradually, so the expected session may be present for well under half of the
    # stocks yet. Then it is still the target: re-ask for exactly those stocks instead of settling for the older day.
    partial = expected is not None and expected != live_day and seen.get(expected, 0) >= max(3, 0.03 * len(raw))
    if not full and not partial:
        return raw
    target = expected if partial else max(full)
    has = lambda t: t in raw and target in {x.date() for x in raw[t].index[-5:]}
    stale = [t for t in tickers if not has(t)]
    if not stale:
        return raw
    start, fixed = time.time(), 0

    def merge(t: str, new: pd.DataFrame | None) -> bool:
        if new is None or new.empty:
            return False
        old = raw.get(t)
        if old is None:
            raw[t] = new
            return True
        add = new[~new.index.isin(old.index)]
        if add.empty:
            return False
        raw[t] = pd.concat([old, add]).sort_index()
        return True

    for i in range(0, len(stale), 25):
        if time.time() - start > budget_s:
            break
        chunk = stale[i:i + 25]
        try:
            got = _normalize(yf.download(chunk, period="1mo", interval="1d", group_by="ticker", auto_adjust=True,
                                         threads=True, progress=False), chunk)
        except Exception as exc:
            print(f"[data] refresh batch failed: {exc}")
            got = {}
        for t, df in got.items():
            fixed += merge(t, df)
        time.sleep(0.5)
    for t in [t for t in stale if not has(t)]:
        if time.time() - start > budget_s:
            break
        try:
            fixed += merge(t, _clean(yf.Ticker(t).history(period="1mo", interval="1d", auto_adjust=True)))
        except Exception:
            pass
        time.sleep(0.3)
    still = len([t for t in stale if not has(t)])
    for t in [t for t in stale if not has(t)][:3]:                    # diagnostics: what does Yahoo actually hold for them?
        print(f"[data]   still missing {t}: last candles " + ", ".join(f"{x:%d %b}" for x in raw[t].index[-3:]) if t in raw else f"[data]   still missing {t}: no data")
    print(f"[data] stale-candle refresh for {target:%d %b}: {len(stale)} stocks lacked it, {len(stale) - still} fixed, {still} still missing")
    return raw


def load_market(universe: pd.DataFrame, cfg: Config) -> tuple[dict[str, pd.DataFrame], pd.DataFrame | None]:
    """Returns ({symbol: candles}, nifty_candles). Raises DataError if coverage is too low."""
    tickers = list(universe["ticker"])
    t2s = dict(zip(universe["ticker"], universe["symbol"]))
    now = ist_now()

    raw = fetch_history(tickers, cfg.history_period, cfg.batch_size)
    raw = refresh_stale(raw, tickers, expected=expected_session(now))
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


INDEX_TREND = (("^CNXMIDCAP", "Midcap 100"), ("^CNXSMALLCAP", "Smallcap 100"))


def load_index_trend() -> list:
    """Is the midcap / smallcap INDEX itself above its 50-EMA? (fail-soft: an index Yahoo lacks is simply left out.)
    Display and confidence only: it does not change the BULL / NEUTRAL / BEAR label."""
    out = []
    try:
        raw = fetch_history([t for t, _ in INDEX_TREND], "1y", 1, retries=1)
    except Exception as exc:
        print(f"[data] index trend unavailable: {exc}")
        return out
    for t, label in INDEX_TREND:
        df = raw.get(t)
        if df is None or len(df) < 60:
            continue
        c = df["Close"].astype(float)
        last, e50 = float(c.iloc[-1]), float(c.ewm(span=50, adjust=False).mean().iloc[-1])
        out.append({"key": "ix50_" + t.strip("^"), "label": f"{label} index above its 50-EMA", "ok": bool(last > e50), "detail": f"{last:,.0f} vs {e50:,.0f}"})
    return out


def load_vix() -> float | None:
    """Latest India VIX close (fail-soft: None if Yahoo has no usable value)."""
    try:
        raw = fetch_history(["^INDIAVIX"], "1mo", 1, retries=1)
        df = raw.get("^INDIAVIX")
        if df is None or df.empty:
            return None
        v = float(df["Close"].iloc[-1])
        return v if 3.0 < v < 100.0 else None
    except Exception as exc:
        print(f"[data] India VIX unavailable: {exc}")
        return None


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
