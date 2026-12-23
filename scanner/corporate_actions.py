"""Splits and bonus issues for the stocks we hold, read from Yahoo's split history (a bonus 3:1 is recorded as a 4:1 split,
so 1:5 split + 3:1 bonus on the same day arrives as a single x20 ratio). Written to data.json so the site can show
post-split quantity / price even before every price feed has caught up."""
from __future__ import annotations

from datetime import date, timedelta


def fetch_splits(symbols: list[str], days: int = 45, today: date | None = None) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    try:
        import yfinance as yf
    except Exception:
        return out
    cutoff = (today or date.today()) - timedelta(days=days)
    for sym in sorted(set(symbols)):
        try:
            sp = yf.Ticker(f"{sym}.NS").splits
        except Exception:
            continue
        if sp is None or len(sp) == 0:
            continue
        rows = []
        for ts, ratio in sp.items():
            d = ts.date() if hasattr(ts, "date") else ts
            if d >= cutoff and ratio and float(ratio) > 0 and abs(float(ratio) - 1) > 0.01:
                rows.append({"date": d.isoformat(), "ratio": round(float(ratio), 4)})
        if rows:
            out[sym] = rows
    return out
