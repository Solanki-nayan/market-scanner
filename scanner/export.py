"""Writes docs/data.json: everything the phone dashboard needs from the last scan (signals, open positions, market
condition, sectors, track record, recent candles). Live prices are NOT stored here: the page fetches those itself.
Fail-soft by design: a dashboard problem must never stop the scan or its Telegram alert."""
from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

CANDLES = 130   # sessions of history stored per stock (about 6 months)
INDEX_QUOTES = {"^NSEI": "Nifty 50", "^NSEBANK": "Bank Nifty", "^CNXMIDCAP": "Midcap 100", "NIFTYMIDCAP150.NS": "Midcap 150",
                "^NSEMDCP50": "Midcap 50", "NIFTY_MID_SELECT.NS": "Midcap Select", "^CNXSMALLCAP": "Smallcap 100",
                "NIFTYSMLCAP250.NS": "Smallcap 250", "NIFTYSMLCAP50.NS": "Smallcap 50", "NIFTY_MIDSML_400.NS": "MidSmall 400",
                "^INDIAVIX": "India VIX", "^CNXIT": "Nifty IT", "^CNXAUTO": "Nifty Auto", "^CNXPHARMA": "Nifty Pharma",
                "^CNXFMCG": "Nifty FMCG", "^CNXMETAL": "Nifty Metal", "^CNXENERGY": "Nifty Energy", "^CNXREALTY": "Nifty Realty"}


def _clean(o):
    """Make any structure JSON-safe: NaN/inf -> None, numpy/pandas scalars -> python."""
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, set)):
        return [_clean(v) for v in o]
    if hasattr(o, "item") and not isinstance(o, (str, bytes)):
        try:
            o = o.item()
        except Exception:
            return str(o)
    if isinstance(o, float):
        return None if (math.isnan(o) or math.isinf(o)) else o
    if isinstance(o, (str, int, bool)) or o is None:
        return o
    return str(o)


def _candles(df: pd.DataFrame | None) -> list:
    if df is None or df.empty:
        return []
    d = df.tail(CANDLES)
    return [[i.date().isoformat(), round(float(r.Open), 2), round(float(r.High), 2), round(float(r.Low), 2),
             round(float(r.Close), 2), int(r.Volume)] for i, r in zip(d.index, d.itertuples())]


def _signal(s) -> dict:
    return {"symbol": s.symbol, "name": s.name, "style": s.style, "setup": s.setup, "issue_date": s.issue_date,
            "entry": s.entry, "stop": s.stop, "target": s.target, "chase_limit": s.chase_limit,
            "max_hold": s.max_hold, "score": s.score, "rr": round(s.rr, 2) if hasattr(s, "rr") else None,
            "sector": s.sector, "reasons": list(s.reasons), "also": list(s.also), "news_tag": s.news_tag,
            "flags": list(s.news_flags) + [f"event: {e}" for e in s.news_events],
            "feat": dict(s.feat), "hc_tag": getattr(s, "hc_tag", ""), "evidence": getattr(s, "evidence", {}) or {}}


def _rows(df: pd.DataFrame, cols: list) -> list:
    return [{c: r[c] for c in cols if c in df.columns} for _, r in df.iterrows()]


OPEN_COLS = ["signal_id", "symbol", "name", "style", "setup", "status", "issue_date", "fill_date", "fill_price",
             "entry", "stop", "target", "chase_limit", "max_hold", "score", "sector", "thesis_date", "thesis"]
CLOSED_COLS = ["signal_id", "symbol", "name", "style", "setup", "status", "issue_date", "fill_date", "exit_date",
               "entry", "stop", "target", "fill_price", "exit_price", "exit_reason", "r_gross", "r_net", "alpha_pct", "sector", "thesis"]


def build(cfg, data_date: str, generated_at: str, regime: dict, signals: list, tracker, prices: dict,
          ctx=None, screens: dict | None = None) -> dict:
    from . import portfolio
    try:
        pf = portfolio.build(tracker.df, prices, cfg, data_date)
    except Exception as exc:                      # the dashboard must never break the scan
        print(f"[dashboard] portfolio skipped: {exc}")
        pf = {}
    open_df = tracker.active()
    closed = tracker.df[tracker.df["status"].astype(str).str.startswith("CLOSED")]
    closed = closed.sort_values("exit_date")
    symbols = sorted({s.symbol for s in signals} | set(open_df["symbol"]))
    sectors = []
    if ctx is not None and ctx.sector_rank:
        sectors = sorted(({"sector": k, "strength": round(float(v), 1),
                           "ret63_pct": (round(float(ctx.sector_ret63[k]) * 100, 2) if k in ctx.sector_ret63 else None)}
                          for k, v in ctx.sector_rank.items()), key=lambda x: -x["strength"])
    r = {k: v for k, v in regime.items() if k not in ("sectors",)}
    out = {
        "schema": 1, "generated_at": generated_at, "data_date": data_date,
        "capital": cfg.capital, "risk_pct": cfg.risk_pct_per_trade,
        "max_open_positions": getattr(cfg, "max_open_positions", None),
        "regime": r, "sector_summary": regime.get("sectors") or {}, "sectors": sectors,
        "signals": [_signal(s) for s in signals],
        "positions": _rows(open_df, OPEN_COLS), "closed": _rows(closed, CLOSED_COLS),
        "stats": tracker.stats(),
        "candles": {s: _candles(prices.get(s)) for s in symbols},
        "quote_symbols": {s: f"{s}.NS" for s in symbols},
        "indices": INDEX_QUOTES,
        "screens": screens or {},
        "portfolio": pf,
    }
    return _clean(out)


def write(path, payload: dict) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    tmp.replace(p)
    return p
