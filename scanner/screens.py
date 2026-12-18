"""Simple daily screens for the dashboard: near 52-week high/low, breakouts, volume spikes.

Descriptive only (never scored, never traded automatically). Uses the daily candles the scan already holds;
delivery % is attached when NSE's free bhavcopy is available.
"""
from __future__ import annotations

import pandas as pd

MIN_BARS = 60
MIN_TURNOVER_CR = 5.0      # ignore illiquid names


def _row(sym, sector, close, prev, hi, lo, vr, turn, deliv, breakout):
    return {"symbol": sym, "sector": sector or None, "close": round(close, 2), "chg_pct": round((close / prev - 1) * 100, 2),
            "high52": round(hi, 2), "low52": round(lo, 2), "from_high_pct": round((close / hi - 1) * 100, 2),
            "from_low_pct": round((close / lo - 1) * 100, 2), "vol_ratio": round(vr, 2), "turnover_cr": round(turn, 1),
            "deliv_pct": None if deliv is None else round(deliv, 1), "breakout": bool(breakout)}


def breadth(prices: dict, days: int = 10) -> dict:
    """Green vs red stocks per session over the liquid universe, plus the share above their moving averages."""
    ups = {}
    above = {"20": [0, 0], "50": [0, 0], "200": [0, 0]}
    for sym, df in prices.items():
        try:
            if df is None or len(df) < 30:
                continue
            c = df["Close"].astype(float)
            if float((c.iloc[-21:-1] * df["Volume"].astype(float).iloc[-21:-1]).mean()) / 1e7 < MIN_TURNOVER_CR:
                continue
            ch = c.pct_change().tail(days)
            for d, v in ch.items():
                if pd.notna(v):
                    k = d.date().isoformat()
                    row = ups.setdefault(k, [0, 0, 0])
                    row[0 if v > 0.0005 else 1 if v < -0.0005 else 2] += 1
            for n in (20, 50, 200):
                if len(c) >= n:
                    above[str(n)][1] += 1
                    above[str(n)][0] += float(c.iloc[-1]) > float(c.rolling(n).mean().iloc[-1])
        except Exception:
            continue
    hist = [[d, v[0], v[1], v[2]] for d, v in sorted(ups.items())][-days:]
    return {"hist": hist, "above": {k: round(a / b * 100, 1) if b else None for k, (a, b) in above.items()}}


def build(prices: dict, sectors: dict | None = None, deliv: dict | None = None, asof: str = "") -> dict:
    sectors, deliv = sectors or {}, deliv or {}
    rows = []
    base = {}   # per-stock reference levels so the page can recompute the screens from live quotes
    for sym, df in prices.items():
        try:
            if df is None or len(df) < MIN_BARS:
                continue
            d = df.tail(253)
            close, prev = float(d["Close"].iloc[-1]), float(d["Close"].iloc[-2])
            vol = d["Volume"].astype(float)
            avg_v = float(vol.iloc[-21:-1].mean())
            turn = float((d["Close"].iloc[-21:-1] * vol.iloc[-21:-1]).mean()) / 1e7
            if not (close > 0 and prev > 0 and avg_v > 0) or turn < MIN_TURNOVER_CR:
                continue
            hi, lo = float(d["High"].max()), float(d["Low"].min())
            prior_hi = float(d["High"].iloc[:-1].max())
            rows.append(_row(sym, sectors.get(sym), close, prev, hi, lo, float(vol.iloc[-1]) / avg_v, turn,
                             deliv.get(sym), close >= prior_hi))
            dv = deliv.get(sym)
            cl = df["Close"].astype(float)
            mas = [round(float(cl.tail(n).mean()), 2) if len(cl) >= n else None for n in (20, 50, 200)]
            base[sym] = [round(hi, 2), round(prior_hi, 2), round(lo, 2), int(avg_v), round(close, 2), round(prev, 2),
                         None if dv is None else round(dv, 1)] + mas
        except Exception:
            continue
    near_high = sorted((r for r in rows if r["from_high_pct"] >= -2.0), key=lambda r: (-r["breakout"], -r["from_high_pct"]))[:40]
    near_low = sorted((r for r in rows if r["from_low_pct"] <= 2.0), key=lambda r: r["from_low_pct"])[:25]
    spikes = sorted((r for r in rows if r["vol_ratio"] >= 2.0), key=lambda r: -r["vol_ratio"])[:30]
    return {"asof": asof, "breadth": breadth(prices), "universe": len(rows), "near_high": near_high, "near_low": near_low, "vol_spikes": spikes,
            "has_delivery": bool(deliv), "base": base}
