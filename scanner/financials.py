"""Financial snapshot, results date and holding pattern for the stocks the scanner tracks (signals + paper positions).

Free sources only: Yahoo (yfinance) for statements, ratios and the results date; NSE's shareholding pages for promoter
holding and pledge when they are reachable. Everything is fail-soft: a missing field is simply left out, and nothing is
ever estimated. Written to docs/financials.json for the dashboard."""
from __future__ import annotations

import json
import math
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Callable, Optional

ROOT = Path(__file__).resolve().parent.parent
MAX_AGE_DAYS = 3
MAX_SYMBOLS = 150
CR = 1e7


def _f(x) -> Optional[float]:
    try:
        v = float(x)
        return None if math.isnan(v) or math.isinf(v) else v
    except (TypeError, ValueError):
        return None


def _series(df, *names, n: int = 5) -> list:
    """[[label, value in Rs crore], ...] oldest -> newest for the first matching statement row."""
    if df is None or getattr(df, "empty", True):
        return []
    for name in names:
        if name in df.index:
            s = df.loc[name].dropna()
            if len(s):
                s = s.sort_index().tail(n)
                return [[str(i)[:10], round(float(v) / CR, 1)] for i, v in s.items()]
    return []


def _yoy(rows: list, lag: int) -> Optional[float]:
    if len(rows) > lag and rows[-1 - lag][1] not in (0, None) and rows[-1 - lag][1] > 0:
        return round((rows[-1][1] / rows[-1 - lag][1] - 1) * 100, 1)
    return None


def _results_date(cal, today: date) -> Optional[str]:
    from .events import _to_date
    try:
        raw = cal.get("Earnings Date") if hasattr(cal, "get") else None
        if raw is None:
            return None
        raw = raw if isinstance(raw, (list, tuple)) else [raw]
        days = sorted(d for d in (_to_date(r) for r in raw) if d is not None and d >= today)
        return days[0].isoformat() if days else None
    except Exception:
        return None


def fetch_yahoo(symbol: str, today: date) -> dict:
    import yfinance as yf
    t = yf.Ticker(f"{symbol}.NS")
    info = t.info or {}
    out = {k: _f(info.get(k)) for k in ("trailingPE", "priceToBook", "returnOnEquity", "returnOnAssets", "debtToEquity",
                                       "profitMargins", "operatingMargins", "revenueGrowth", "earningsGrowth", "marketCap",
                                       "dividendYield", "heldPercentInsiders", "heldPercentInstitutions")}
    out = {k: v for k, v in out.items() if v is not None}
    for k in ("sector", "industry"):
        if info.get(k):
            out[k] = info[k]
    try:
        out["annual_revenue"] = _series(t.financials, "Total Revenue", "Operating Revenue", n=4)
        out["annual_profit"] = _series(t.financials, "Net Income", n=4)
        out["q_revenue"] = _series(t.quarterly_financials, "Total Revenue", "Operating Revenue", n=6)
        out["q_profit"] = _series(t.quarterly_financials, "Net Income", n=6)
        out["q_revenue_yoy"] = _yoy(out["q_revenue"], 4) if len(out["q_revenue"]) > 4 else None
        out["q_profit_yoy"] = _yoy(out["q_profit"], 4) if len(out["q_profit"]) > 4 else None
    except Exception as exc:
        print(f"[financials] {symbol}: statements unavailable ({exc})")
    try:
        out["next_results"] = _results_date(t.calendar, today)
    except Exception:
        out["next_results"] = None
    return {k: v for k, v in out.items() if v not in (None, [])}


# --------------------------------------------------------------------------- NSE promoter holding / pledge (best effort)
def _find_pct(obj, *needles) -> Optional[float]:
    """Walk a JSON structure and return the first numeric value whose key contains all needles."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            lk = str(k).lower().replace("_", "")
            if all(n in lk for n in needles) and _f(v) is not None:
                return _f(v)
        for v in obj.values():
            r = _find_pct(v, *needles)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _find_pct(v, *needles)
            if r is not None:
                return r
    return None


def fetch_nse_holding(sess, symbol: str) -> dict:
    h = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36", "Accept": "application/json",
         "Referer": "https://www.nseindia.com/companies-listing/corporate-filings-shareholding-pattern"}
    out = {}
    r = sess.get(f"https://www.nseindia.com/api/corporate-share-holdings-master?index=equities&symbol={symbol}", headers=h, timeout=15)
    r.raise_for_status()
    js = r.json()
    rows = js if isinstance(js, list) else (js.get("data") if isinstance(js, dict) else None) or []
    if rows:
        latest = sorted(rows, key=lambda x: str(x.get("date", "")))[-1] if isinstance(rows[0], dict) else rows[-1]
        p = _find_pct(latest, "pr", "prgrp") or _find_pct(latest, "promoter")
        if p is not None:
            out["promoter_pct"] = round(p, 2)
        if isinstance(latest, dict) and latest.get("date"):
            out["holding_date"] = str(latest["date"])
    try:
        r2 = sess.get(f"https://www.nseindia.com/api/corporate-pledgedata?index=equities&symbol={symbol}", headers=h, timeout=15)
        if r2.ok:
            pl = _find_pct(r2.json(), "promoter", "pledge") or _find_pct(r2.json(), "perc", "shares")
            if pl is not None:
                out["pledge_pct"] = round(pl, 2)
    except Exception:
        pass
    return out


def tracked_symbols(data_json: Path) -> list:
    try:
        d = json.loads(Path(data_json).read_text(encoding="utf-8"))
    except Exception:
        return []
    syms = [s["symbol"] for s in d.get("signals", [])] + [p["symbol"] for p in d.get("positions", [])]
    return list(dict.fromkeys(syms))[:MAX_SYMBOLS]


def build(symbols: list, cache_path: Path, out_path: Path, today: Optional[date] = None,
          fetch: Optional[Callable] = None, nse: bool = True, budget_s: int = 900) -> dict:
    today = today or date.today()
    fetch = fetch or fetch_yahoo
    cache = {}
    if Path(cache_path).exists():
        try:
            cache = json.loads(Path(cache_path).read_text(encoding="utf-8"))
        except Exception:
            cache = {}
    stale = [s for s in symbols if s not in cache or (today - date.fromisoformat(cache[s].get("asof", "2000-01-01"))).days >= MAX_AGE_DAYS]
    t0 = time.time()

    def one(sym):
        if time.time() - t0 > budget_s:
            return sym, None
        try:
            return sym, fetch(sym, today)
        except Exception as exc:
            print(f"[financials] {sym}: {exc}")
            return sym, None

    with ThreadPoolExecutor(max_workers=4) as ex:
        for sym, data in ex.map(one, stale):
            if data:
                old = cache.get(sym, {}).get("data", {})
                cache[sym] = {"asof": today.isoformat(), "data": {**{k: v for k, v in old.items() if k in ("promoter_pct", "pledge_pct", "holding_date")}, **data}}
    if nse and stale:
        try:
            import requests
            s = requests.Session()
            s.get("https://www.nseindia.com/", headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
            fails = 0
            for sym in stale:
                if fails >= 3 or time.time() - t0 > budget_s:
                    break
                try:
                    got = fetch_nse_holding(s, sym)
                    if got and sym in cache:
                        cache[sym]["data"].update(got)
                    fails = 0
                except Exception:
                    fails += 1
                time.sleep(0.4)
        except Exception as exc:
            print(f"[financials] NSE holding skipped: {exc}")
    Path(cache_path).parent.mkdir(parents=True, exist_ok=True)
    Path(cache_path).write_text(json.dumps(cache, separators=(",", ":")), encoding="utf-8")
    payload = {"schema": 1, "generated_at": datetime.utcnow().isoformat(timespec="minutes") + "Z",
               "source": "Yahoo Finance (statements, ratios, results date); NSE shareholding pages when reachable",
               "stocks": {s: cache[s]["data"] | {"asof": cache[s]["asof"]} for s in symbols if s in cache}}
    if out_path is not None:     # None = refresh the cache and return the data without touching docs/financials.json
        Path(out_path).write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    print(f"[financials] {len(payload['stocks'])}/{len(symbols)} stocks written ({len(stale)} refreshed)")
    return payload
