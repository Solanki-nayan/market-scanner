"""Thesis check on OPEN positions: has anything broken the reason we entered?

Two levels, rule-based and free:

    EXIT   severe negative news (fraud, probe, regulator action, default, auditor exit, rating downgrade, ...),
           a GSM surveillance listing, or a technical trend break (a close below the 20-EMA AND below the lowest low
           of the last 10 sessions, on at least 1.2x average volume).
           The paper portfolio sells at the NEXT session's open (exit reason THESIS); the person is alerted.
    WATCH  milder warnings: negative headline (weak results, broker downgrade or target cut, management exit, ...),
           ASM listing, results due within 3 sessions, high promoter pledge, close below the 20/50-EMA, heavy selling
           day, gap down. Alert only: the trade stays open and its stop still applies.

News is read by keyword rules, so it can misfire: every alert carries the headline and link so it can be judged.
The check runs with each evening scan (it cannot be real-time) and every source fails soft.
Whether early exits actually help is unproven: THESIS exits are tracked separately so they can be compared with
holding to the stop or target once enough trades have closed.
"""
from __future__ import annotations

import dataclasses
from datetime import date
from pathlib import Path
from typing import Callable, Optional

import numpy as np
import pandas as pd

from . import conviction
from . import indicators as ind
from .config import Config

EXIT, WATCH, OK = "EXIT", "WATCH", "OK"
TACTICAL = ("SWING", "SHORT", "MID")


def _num(x) -> Optional[float]:
    try:
        v = float(x)
        return v if np.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def _reason(rid: str, level: str, detail: str, **extra) -> dict:
    return {"id": rid, "level": level, "detail": detail, **extra}


def news_reasons(item: Optional[dict], cfg: Config) -> list:
    """Fresh negative headlines for one stock (item = newsintel result)."""
    if not item or not item.get("checked"):
        return []
    out = []
    for level, impact, rid, word in ((EXIT, "severe_negative", "news_severe", "Severe negative news"),
                                     (WATCH, "negative", "news_negative", "Negative news")):
        for it in item.get("items", []):
            age = _num(it.get("age_days"))
            if it.get("impact") == impact and age is not None and age <= cfg.thesis_news_days:
                labs = ", ".join(list(it.get("labels", []))[:2])
                out.append(_reason(rid, level, f"{word}{' (' + labs + ')' if labs else ''}: {str(it.get('title', ''))[:140]}",
                                   title=it.get("title", ""), source=it.get("source", ""), link=it.get("link", ""), age_days=age))
                break
    return out


def technical_reasons(style: str, d: pd.DataFrame, cfg: Config) -> list:
    """Trend-break and selling signals from the daily candles (`d` must carry the indicator columns)."""
    if d is None or len(d) < 60:
        return []
    r, prev = d.iloc[-1], d.iloc[-2]
    close, pc = _num(r["Close"]), _num(prev["Close"])
    if not close or not pc:
        return []
    ema20, ema50, ema200 = _num(r.get("ema20")), _num(r.get("ema50")), _num(r.get("ema200"))
    va = _num(r.get("vol_avg20"))
    vr = (float(r["Volume"]) / va) if va else None
    out = []
    if style in TACTICAL:
        low_n = _num(d["Low"].iloc[-(cfg.thesis_lookback_low + 1):-1].min())
        if ema20 and low_n and close < ema20 and close < low_n and vr is not None and vr >= cfg.thesis_exit_vol_ratio:
            out.append(_reason("trend_break", EXIT, f"Trend break: closed ₹{close:,.2f}, below the 20-EMA (₹{ema20:,.2f}) and the "
                                                    f"{cfg.thesis_lookback_low}-session low (₹{low_n:,.2f}) on {vr:.1f}x volume"))
        else:
            ref, name = (ema20, "20-EMA") if style == "SWING" else (ema50, "50-EMA")
            if ref and close < ref:
                out.append(_reason("below_ema", WATCH, f"Closed ₹{close:,.2f}, below the {name} (₹{ref:,.2f})"))
    elif style == "LONG" and ema200 and close < ema200:
        out.append(_reason("below_200ema", WATCH, f"Closed ₹{close:,.2f}, below the 200-EMA (₹{ema200:,.2f})"))
    chg = (close / pc - 1) * 100.0
    if chg <= -3.0 and vr is not None and vr >= 1.5:
        out.append(_reason("heavy_selling", WATCH, f"Heavy selling: {chg:+.1f}% on {vr:.1f}x volume"))
    op = _num(r.get("Open"))
    if op and (op / pc - 1) * 100.0 <= -3.0:
        out.append(_reason("gap_down", WATCH, f"Gapped down {(op / pc - 1) * 100:+.1f}% at the open"))
    return out


def event_reasons(symbol: str, fin: Optional[dict], surveillance: Optional[dict], asof: date, cfg: Config) -> list:
    out = []
    if surveillance:
        sym = symbol.upper()
        if sym in surveillance.get("GSM", set()):
            out.append(_reason("surveillance", EXIT, "On the NSE GSM (graded surveillance) list"))
        elif sym in surveillance.get("ASM", set()):
            out.append(_reason("surveillance", WATCH, "On the NSE ASM (additional surveillance) list"))
    rd = conviction._date((fin or {}).get("next_results"))
    if rd is not None and rd >= asof:
        n = int(np.busday_count(asof.isoformat(), rd.isoformat()))
        if n <= cfg.thesis_results_watch_sessions:
            out.append(_reason("results_soon", WATCH, f"Results due {rd.isoformat()} ({n} sessions away): the stock can gap either way"))
    pl = _num((fin or {}).get("pledge_pct"))
    if pl is not None and pl > cfg.hc_max_pledge_pct:
        out.append(_reason("pledge", WATCH, f"{pl:.0f}% of the promoter holding is pledged"))
    return out


def evaluate(row: dict, d: pd.DataFrame, item: Optional[dict], fin: Optional[dict], surveillance: Optional[dict],
             asof: date, cfg: Config) -> dict:
    """One open position -> {level, reasons}. Never raises for one bad input."""
    reasons = []
    for fn in (lambda: news_reasons(item, cfg), lambda: technical_reasons(row["style"], d, cfg),
               lambda: event_reasons(row["symbol"], fin, surveillance, asof, cfg)):
        try:
            reasons += fn()
        except Exception as exc:
            print(f"[thesis] {row.get('symbol')}: one check failed ({exc})")
    level = EXIT if any(r["level"] == EXIT for r in reasons) else WATCH if reasons else OK
    reasons.sort(key=lambda r: 0 if r["level"] == EXIT else 1)
    return {"level": level, "reasons": reasons}


def summary_text(flag: dict) -> str:
    """One line stored in the tracker log for an EXIT."""
    top = [r["detail"] for r in flag["reasons"] if r["level"] == EXIT][:2]
    return "; ".join(top)


def run(tracker, prices: dict, cfg: Config, asof: str, state, *, fin_cache: Path, news_cache: Path, names: Optional[dict] = None,
        use_news: bool = True, dry_run: bool = False, fetch_inputs: Optional[Callable] = None) -> dict:
    """Check every open position. EXIT-level ones are flagged in the tracker (sold at the next open). Returns
    {'flags': [every position with a WATCH/EXIT reason today], 'new': [flags not alerted before]}.
    Fail-soft: any problem returns what it has and never stops the scan."""
    res = {"flags": [], "new": [], "checked": 0}
    try:
        act = tracker.active()
        act = act[(act["status"] == "OPEN") & act["fill_date"].astype(str).str.len().ge(10)]
        if act.empty:
            return res
        symbols = list(dict.fromkeys(act["symbol"].tolist()))
        cfg2 = dataclasses.replace(cfg, hc_news_max_symbols=cfg.thesis_news_max, hc_news_budget_s=cfg.thesis_news_budget_s)
        try:
            inp = (fetch_inputs or conviction.fetch_inputs)(cfg2, asof, {}, symbols, fin_cache, names=names or {}, use_news=use_news,
                                                            news_cache_path=news_cache)
        except Exception as exc:
            print(f"[thesis] extra data unavailable ({exc}); using price rules only")
            inp = conviction.Inputs(asof=asof, regime={})
        seen = state.data.get("thesis_alerted") if isinstance(state.data.get("thesis_alerted"), dict) else {}
        asof_d = conviction._date(asof) or date.today()
        for idx, row in act.iterrows():
            sym = row["symbol"]
            d = prices.get(sym)
            if d is None or d.empty:
                continue
            res["checked"] += 1
            if isinstance(row.get("thesis_date"), str) and len(row["thesis_date"]) >= 10:
                continue                                    # already flagged: it is sold at the next open
            flag = evaluate(row.to_dict(), ind.add_indicators(d), inp.news.get(sym), inp.fin.get(sym), inp.surveillance, asof_d, cfg)
            if flag["level"] == OK:
                continue
            last, fill = _num(d["Close"].iloc[-1]), _num(row["fill_price"])
            flag.update(signal_id=row["signal_id"], symbol=sym, name=row.get("name", ""), style=row["style"],
                        pnl_pct=round((last / fill - 1) * 100, 1) if last and fill else None, asof=asof)
            res["flags"].append(flag)
            ids = sorted(r["id"] + ":" + r["level"] for r in flag["reasons"])
            before = set(seen.get(row["signal_id"], []))
            if set(ids) - before:
                res["new"].append(flag)
            seen[row["signal_id"]] = sorted(before | set(ids))
            if flag["level"] == EXIT and not dry_run:
                tracker.flag_thesis(idx, asof, summary_text(flag))
        if not dry_run:
            live = set(tracker.df["signal_id"][tracker.df["status"].isin(["OPEN", "PENDING"])])
            state.set("thesis_alerted", {k: v for k, v in seen.items() if k in live})
    except Exception as exc:
        print(f"[thesis] check skipped: {exc}")
    res["flags"].sort(key=lambda f: 0 if f["level"] == EXIT else 1)
    return res
