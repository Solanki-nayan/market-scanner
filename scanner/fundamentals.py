"""Free fundamentals screen for the long-term list (Yahoo data via yfinance; patchy for Indian stocks).

Only the few best uptrend candidates are looked up, and results are cached in data/ so most runs
need no network calls here. Missing metrics are skipped (not scored as zero); fewer than 4 available
metrics means "not enough data" and the stock is not issued as a long-term idea.
"""
from __future__ import annotations

import json
import math
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Callable, Optional

from .config import Config

KEEP = ["returnOnEquity", "debtToEquity", "revenueGrowth", "earningsGrowth",
        "profitMargins", "trailingPE", "sector", "marketCap"]


def _num(info: dict, key: str) -> Optional[float]:
    try:
        v = float(info.get(key))
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) else v


def _tier_high(value: float, tiers: list) -> float:
    """tiers = [(threshold, points)] best first; value >= threshold earns the points."""
    for thr, pts in tiers:
        if value >= thr:
            return pts
    return 0.0


def _tier_low(value: float, tiers: list) -> float:
    for thr, pts in tiers:
        if value <= thr:
            return pts
    return 0.0


def score_fundamentals(info: dict) -> dict:
    roe, de = _num(info, "returnOnEquity"), _num(info, "debtToEquity")
    rg, eg = _num(info, "revenueGrowth"), _num(info, "earningsGrowth")
    pm, pe = _num(info, "profitMargins"), _num(info, "trailingPE")
    financial = "financial" in str(info.get("sector", "")).lower()  # debt/equity is meaningless for banks/NBFCs

    parts = []  # (weight, points or None, label)
    parts.append((25, None if roe is None else _tier_high(roe, [(0.20, 1), (0.15, .75), (0.10, .4)]),
                  f"ROE {roe * 100:.0f}%" if roe is not None else ""))
    parts.append((15, None if (de is None or financial) else _tier_low(de, [(30, 1), (70, .75), (120, .4)]),
                  f"D/E {de / 100:.2f}" if de is not None and not financial else ""))
    parts.append((20, None if rg is None else _tier_high(rg, [(0.15, 1), (0.08, .7), (0.03, .3)]),
                  f"Revenue {rg * 100:+.0f}%" if rg is not None else ""))
    parts.append((20, None if eg is None else _tier_high(eg, [(0.15, 1), (0.08, .7), (0.0, .3)]),
                  f"Earnings {eg * 100:+.0f}%" if eg is not None else ""))
    parts.append((10, None if pm is None else _tier_high(pm, [(0.15, 1), (0.08, .6), (0.04, .3)]),
                  f"Margin {pm * 100:.0f}%" if pm is not None else ""))
    if pe is None:
        parts.append((10, None, ""))
    elif pe <= 0:
        parts.append((10, 0.0, "loss-making"))
    else:
        parts.append((10, _tier_low(pe, [(25, 1), (40, .6), (60, .3)]), f"P/E {pe:.0f}"))

    avail = [(w, p, lbl) for (w, p, lbl) in parts if p is not None]
    if len(avail) < 4:
        return {"score": None, "coverage": len(avail), "summary": "not enough data"}
    total_w = sum(w for w, _, _ in avail)
    score = sum(w * p for w, p, _ in avail) / total_w * 100.0
    return {"score": round(score, 1), "coverage": len(avail),
            "summary": " · ".join(lbl for _, _, lbl in avail if lbl)}


def _fetch_yf(ticker: str) -> dict:
    import yfinance as yf

    info = yf.Ticker(ticker).info or {}
    return {k: info.get(k) for k in KEEP if info.get(k) is not None}


def _safe_fetch(fetch: Callable[[str], dict], ticker: str) -> dict:
    for _ in range(2):
        try:
            return fetch(ticker) or {}
        except Exception as exc:
            print(f"[fundamentals] {ticker}: {exc}")
    return {}


def _load_cache(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _fresh(entry: dict, today: date, ttl_days: int) -> bool:
    try:
        age = (today - date.fromisoformat(entry["fetched"])).days
    except Exception:
        return False
    return age <= (ttl_days if entry.get("info") else 7)  # retry empty lookups sooner


def get_fundamentals(items: list, cfg: Config, fetcher: Optional[Callable[[str], dict]] = None,
                     cache_path: Optional[Path] = None, today: Optional[date] = None) -> dict:
    """items = [(symbol, ticker)] -> {symbol: {score, coverage, summary}}"""
    cache_path = cache_path or cfg.fund_cache
    today = today or date.today()
    cache = _load_cache(cache_path)
    out, todo = {}, []
    for sym, ticker in items:
        entry = cache.get(sym)
        if entry and _fresh(entry, today, cfg.fund_cache_days):
            out[sym] = score_fundamentals(entry["info"])
        else:
            todo.append((sym, ticker))

    if todo:
        fetch = fetcher or _fetch_yf
        with ThreadPoolExecutor(max_workers=4) as ex:
            results = list(ex.map(lambda st: _safe_fetch(fetch, st[1]), todo))
        for (sym, _), info in zip(todo, results):
            cache[sym] = {"fetched": today.isoformat(), "info": info}
            out[sym] = score_fundamentals(info)
        try:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(json.dumps(cache, indent=1, sort_keys=True), encoding="utf-8")
        except OSError as exc:
            print(f"[fundamentals] could not write cache: {exc}")
    return out
