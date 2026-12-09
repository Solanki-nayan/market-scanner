"""Upcoming-results warning. Yahoo's earnings dates for Indian stocks are patchy, so this is a fail-soft WARNING
(shown with the signal, never part of the score): a stock reporting inside the holding window can gap through a stop."""
from __future__ import annotations

from datetime import date, datetime
from typing import Optional


def _to_date(x) -> Optional[date]:
    try:
        if hasattr(x, "date") and callable(x.date):
            return x.date()
        if isinstance(x, date):
            return x
        return datetime.fromisoformat(str(x)[:10]).date()
    except Exception:
        return None


def next_earnings(symbol: str, today: date, fetch=None) -> Optional[date]:
    """First known results date on/after `today`, or None. `fetch(ticker)` may return a calendar dict/DataFrame."""
    try:
        if fetch is None:
            import yfinance as yf
            fetch = lambda t: yf.Ticker(t).calendar
        cal = fetch(f"{symbol}.NS")
        if cal is None:
            return None
        raw = cal.get("Earnings Date") if hasattr(cal, "get") else None
        if raw is None and hasattr(cal, "loc"):
            try:
                raw = list(cal.loc["Earnings Date"])
            except Exception:
                raw = None
        if raw is None:
            return None
        if not isinstance(raw, (list, tuple)):
            raw = [raw]
        days = sorted(d for d in (_to_date(r) for r in raw) if d is not None and d >= today)
        return days[0] if days else None
    except Exception as exc:
        print(f"[events] results date unavailable for {symbol}: {exc}")
        return None


def earnings_warning(symbol: str, today: date, within_days: int, fetch=None) -> Optional[str]:
    d = next_earnings(symbol, today, fetch)
    if d is None:
        return None
    n = (d - today).days
    if n > within_days:
        return None
    return f"results due {d.isoformat()} ({n}d): gap risk, consider waiting"
