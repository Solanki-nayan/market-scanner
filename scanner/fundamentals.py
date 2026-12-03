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

KEEP = ["returnOnEquity", "returnOnAssets", "debtToEquity", "revenueGrowth", "earningsGrowth",
        "profitMargins", "trailingPE", "priceToBook", "pegRatio", "operatingCashflow", "freeCashflow",
        "sector", "marketCap"]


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


def _is_financial(info: dict) -> bool:
    sec = f"{info.get('sector', '')} {info.get('industry', '')}".lower()
    return any(w in sec for w in ("financial", "bank", "finance", "insurance", "nbfc"))


def score_fundamentals(info: dict) -> dict:
    """Two models. Non-financial: ROE, ROCE, debt, interest cover, growth (CAGR where available), margin, cash flow,
    valuation (P/E, PEG). Financial (banks, NBFCs, insurers): ROE, ROA, growth, P/B, P/E; debt, ROCE, interest cover
    and operating cash flow are meaningless for them and are not used. Missing metrics are skipped, not scored as 0."""
    g = lambda k: _num(info, k)
    roe, roa, de = g("returnOnEquity"), g("returnOnAssets"), g("debtToEquity")
    rg, eg, pm = g("revenueGrowth"), g("earningsGrowth"), g("profitMargins")
    pe, pb, peg = g("trailingPE"), g("priceToBook"), g("pegRatio")
    roce, icov = g("roce"), g("interest_cover")
    rcagr, pcagr = g("revenue_cagr"), g("profit_cagr")
    ocf, fcf = g("operatingCashflow"), g("freeCashflow")
    financial = _is_financial(info)
    growth_r = rcagr if rcagr is not None else rg
    growth_e = pcagr if pcagr is not None else eg
    gl = "CAGR" if rcagr is not None else "growth"

    def pct(v, label):
        return f"{label} {v * 100:.0f}%" if v is not None else ""

    def val_pe():
        if pe is None:
            return None, ""
        if pe <= 0:
            return 0.0, "loss-making"
        return _tier_low(pe, [(25, 1), (40, .6), (60, .3)]), f"P/E {pe:.0f}"

    parts = []  # (weight, points or None, label)
    if financial:
        parts.append((30, None if roe is None else _tier_high(roe, [(0.16, 1), (0.12, .75), (0.08, .4)]), pct(roe, "ROE")))
        parts.append((15, None if roa is None else _tier_high(roa, [(0.015, 1), (0.01, .6), (0.005, .3)]), pct(roa, "ROA")))
        parts.append((15, None if growth_r is None else _tier_high(growth_r, [(0.15, 1), (0.08, .7), (0.03, .3)]),
                      pct(growth_r, f"Revenue {gl}")))
        parts.append((20, None if growth_e is None else _tier_high(growth_e, [(0.15, 1), (0.08, .7), (0.0, .3)]),
                      pct(growth_e, f"Earnings {gl}")))
        parts.append((10, None if pb is None else _tier_low(pb, [(2.5, 1), (4, .6), (6, .3)]),
                      f"P/B {pb:.1f}" if pb is not None else ""))
        pts, lbl = val_pe()
        parts.append((10, pts, lbl))
    else:
        parts.append((20, None if roe is None else _tier_high(roe, [(0.20, 1), (0.15, .75), (0.10, .4)]), pct(roe, "ROE")))
        parts.append((15, None if roce is None else _tier_high(roce, [(0.20, 1), (0.15, .75), (0.10, .4)]), pct(roce, "ROCE")))
        parts.append((10, None if de is None else _tier_low(de, [(30, 1), (70, .75), (120, .4)]),
                      f"D/E {de / 100:.2f}" if de is not None else ""))
        parts.append((5, None if icov is None else _tier_high(icov, [(8, 1), (4, .7), (2, .3)]),
                      f"Interest cover {icov:.0f}x" if icov is not None else ""))
        parts.append((12, None if growth_r is None else _tier_high(growth_r, [(0.15, 1), (0.08, .7), (0.03, .3)]),
                      pct(growth_r, f"Revenue {gl}")))
        parts.append((13, None if growth_e is None else _tier_high(growth_e, [(0.15, 1), (0.08, .7), (0.0, .3)]),
                      pct(growth_e, f"Earnings {gl}")))
        parts.append((5, None if pm is None else _tier_high(pm, [(0.15, 1), (0.08, .6), (0.04, .3)]), pct(pm, "Margin")))
        cf = None if ocf is None else (0.0 if ocf <= 0 else (1.0 if (fcf is not None and fcf > 0) else 0.6))
        parts.append((10, cf, "" if cf is None else ("cash flow positive" if cf > 0 else "operating cash outflow")))
        pts, lbl = val_pe()
        if peg is not None and peg > 0 and pts is not None:
            pts = (pts + _tier_low(peg, [(1.0, 1), (2.0, .6), (3.0, .3)])) / 2.0
            lbl += f" · PEG {peg:.1f}"
        parts.append((10, pts, lbl))

    avail = [(w, p, lbl) for (w, p, lbl) in parts if p is not None]
    if len(avail) < 4:
        return {"score": None, "coverage": len(avail), "summary": "not enough data", "model": "financial" if financial else "general"}
    total_w = sum(w for w, _, _ in avail)
    score = sum(w * p for w, p, _ in avail) / total_w * 100.0
    return {"score": round(score, 1), "coverage": len(avail), "model": "financial" if financial else "general",
            "summary": " · ".join(lbl for _, _, lbl in avail if lbl)}


def _row(df, *names):
    """First matching row of a yfinance statement as a Series ordered oldest -> newest (NaN dropped)."""
    if df is None or getattr(df, "empty", True):
        return None
    for n in names:
        if n in df.index:
            s = df.loc[n].dropna()
            if len(s):
                return s.sort_index().astype(float)
    return None


def _cagr(series) -> Optional[float]:
    if series is None or len(series) < 3:
        return None
    first, last, n = float(series.iloc[0]), float(series.iloc[-1]), len(series) - 1
    if first <= 0 or last <= 0:
        return None
    return (last / first) ** (1.0 / n) - 1.0


def statement_metrics(fin, bal) -> dict:
    """ROCE, interest cover and multi-year CAGRs from annual statements (any may be missing)."""
    out = {}
    try:
        ebit = _row(fin, "EBIT", "Operating Income")
        interest = _row(fin, "Interest Expense", "Interest Expense Non Operating")
        assets = _row(bal, "Total Assets")
        cur_liab = _row(bal, "Current Liabilities", "Total Current Liabilities")
        if ebit is not None and assets is not None and cur_liab is not None:
            cap = float(assets.iloc[-1]) - float(cur_liab.iloc[-1])
            if cap > 0:
                out["roce"] = float(ebit.iloc[-1]) / cap
        if ebit is not None and interest is not None and abs(float(interest.iloc[-1])) > 0:
            out["interest_cover"] = float(ebit.iloc[-1]) / abs(float(interest.iloc[-1]))
        rc, pc = _cagr(_row(fin, "Total Revenue", "Operating Revenue")), _cagr(_row(fin, "Net Income"))
        if rc is not None:
            out["revenue_cagr"] = rc
        if pc is not None:
            out["profit_cagr"] = pc
    except Exception as exc:
        print(f"[fundamentals] statement metrics failed: {exc}")
    return out


def _fetch_yf(ticker: str) -> dict:
    import yfinance as yf

    t = yf.Ticker(ticker)
    info = t.info or {}
    out = {k: info.get(k) for k in KEEP + ["industry"] if info.get(k) is not None}
    try:
        out.update(statement_metrics(t.financials, t.balance_sheet))
    except Exception as exc:
        print(f"[fundamentals] {ticker}: statements unavailable ({exc})")
    return out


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
