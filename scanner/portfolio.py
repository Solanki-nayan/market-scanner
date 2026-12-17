"""Autopilot paper portfolio.

The tracker records every idea the scanner issues. This module replays that history with REAL capital limits so the
results are what a disciplined account would have produced: two independent virtual accounts, equal in size,
run entirely by the system (no manual buying or selling):

  TRADE  : SWING / SHORT / MID ideas, sized by risk (risk % of capital per trade, max position % of capital)
  INVEST : LONG ideas, equal-weight holdings (invest_position_pct of capital each)

An idea is bought at its recorded fill price on its fill date if the account has cash, otherwise it is
"not taken (no cash)". It is sold on the recorded exit (stop, target or time). Ideas that were not taken stay in the
tracker for signal-quality statistics but are not part of the account's profit or loss. Deterministic: the same
tracker history always gives the same account, so nothing extra has to be stored.
"""
from __future__ import annotations

import math
from collections import defaultdict

import pandas as pd

SLEEVES = {"TRADE": ("SWING", "SHORT", "MID"), "INVEST": ("LONG",)}
LABEL = {"TRADE": "Trading", "INVEST": "Investing"}


def sleeve_of(style: str) -> str:
    return "INVEST" if style == "LONG" else "TRADE"


def _qty(sleeve: str, cap: float, price: float, stop: float, cash: float, cfg) -> int:
    if not (price and price > 0):
        return 0
    if sleeve == "INVEST":
        q = math.floor(cap * cfg.invest_position_pct / 100 / price)
    else:
        risk = price - stop
        if not (risk and risk > 0):
            return 0
        q = min(math.floor(cap * cfg.risk_pct_per_trade / 100 / risk), math.floor(cap * cfg.max_position_pct / 100 / price))
    unit = price * (1 + cfg.round_trip_cost_pct / 200)
    return max(0, min(q, math.floor(cash / unit)))


def build(df: pd.DataFrame, prices: dict, cfg, asof: str) -> dict:
    cap = {"TRADE": float(cfg.capital), "INVEST": float(cfg.capital)}
    half = cfg.round_trip_cost_pct / 200
    cash = dict(cap)
    realised = defaultdict(float)
    held: dict[str, dict] = {}          # signal_id -> {sleeve, qty, fill, symbol}
    alloc: dict[str, dict] = {}
    n_closed = defaultdict(int)
    n_win = defaultdict(int)
    if df is None or df.empty:
        return {"asof": asof, "sleeves": {}, "alloc": {}}

    taken_rows = df[df["status"].astype(str).isin({"OPEN"}) | df["status"].astype(str).str.startswith("CLOSED")]
    taken_rows = taken_rows[taken_rows["fill_date"].astype(str).str.len() >= 10].copy()
    entries = defaultdict(list)
    exits = defaultdict(list)
    for _, r in taken_rows.iterrows():
        entries[str(r["fill_date"])[:10]].append(r)
        if str(r["status"]).startswith("CLOSED") and isinstance(r.get("exit_date"), str) and len(r["exit_date"]) >= 10:
            exits[r["exit_date"][:10]].append(r)

    # timeline of trading days
    ref = max((p for p in prices.values() if p is not None and len(p)), key=len, default=None)
    days = sorted({*entries, *exits} | ({d.date().isoformat() for d in ref.index} if ref is not None else set()))
    first = min(entries) if entries else None
    days = [d for d in days if first and d >= first and d <= asof]
    close_cache: dict[str, pd.Series] = {}

    def close_on(sym: str, day: str):
        s = close_cache.get(sym)
        if s is None:
            p = prices.get(sym)
            s = p["Close"].copy() if p is not None and len(p) else pd.Series(dtype=float)
            s.index = [i.date().isoformat() for i in s.index]
            s = s[~s.index.duplicated(keep="last")]
            close_cache[sym] = s
        if s.empty:
            return None
        try:
            return float(s.loc[:day].iloc[-1]) if (s.index <= day).any() else None
        except Exception:
            return None

    curve = {"TRADE": [], "INVEST": []}
    for day in days:
        for r in exits.get(day, []):                                   # sell first
            sid = r["signal_id"]
            h = held.pop(sid, None)
            if not h:
                continue
            ex = float(r["exit_price"])
            cash[h["sleeve"]] += h["qty"] * ex * (1 - half)
            pnl = h["qty"] * (ex - h["fill"]) - h["qty"] * h["fill"] * half - h["qty"] * ex * half
            realised[h["sleeve"]] += pnl
            n_closed[h["sleeve"]] += 1
            n_win[h["sleeve"]] += pnl > 0
            alloc[sid]["pnl"] = round(pnl, 2)
        for r in sorted(entries.get(day, []), key=lambda x: -(x["score"] if pd.notna(x["score"]) else 0)):   # then buy, best score first
            sid, sl = r["signal_id"], sleeve_of(r["style"])
            fill = float(r["fill_price"])
            q = _qty(sl, cap[sl], fill, float(r["stop"]) if pd.notna(r["stop"]) else 0.0, cash[sl], cfg)
            if q < 1:
                alloc[sid] = {"sleeve": sl, "taken": False, "qty": 0, "reason": "no cash"}
                continue
            cost = q * fill * (1 + half)
            cash[sl] -= cost
            held[sid] = {"sleeve": sl, "qty": q, "fill": fill, "symbol": r["symbol"]}
            alloc[sid] = {"sleeve": sl, "taken": True, "qty": q, "cost": round(cost, 2)}
        for sl in curve:
            mv = sum(h["qty"] * (close_on(h["symbol"], day) or h["fill"]) for h in held.values() if h["sleeve"] == sl)
            curve[sl].append([day, round(cash[sl] + mv, 2)])

    # projection for ideas waiting for the next open
    proj = {s: cash[s] for s in cash}
    pend = df[df["status"].astype(str) == "PENDING"].sort_values("score", ascending=False)
    for _, r in pend.iterrows():
        sid, sl = r["signal_id"], sleeve_of(r["style"])
        px = float(r["entry"])
        q = _qty(sl, cap[sl], px, float(r["stop"]), proj[sl], cfg)
        if q < 1:
            alloc[sid] = {"sleeve": sl, "taken": False, "qty": 0, "reason": "no cash", "planned": True}
        else:
            proj[sl] -= q * px * (1 + half)
            alloc[sid] = {"sleeve": sl, "taken": True, "qty": q, "cost": round(q * px, 2), "planned": True}

    sleeves = {}
    for sl in cap:
        mine = [(sid, h) for sid, h in held.items() if h["sleeve"] == sl]
        mv = unreal = 0.0
        for sid, h in mine:
            px = close_on(h["symbol"], asof) or h["fill"]
            mv += h["qty"] * px
            unreal += h["qty"] * (px - h["fill"]) - h["qty"] * h["fill"] * half
        eq = cash[sl] + mv
        nc = n_closed[sl]
        sleeves[sl] = {
            "label": LABEL[sl], "capital": cap[sl], "cash": round(cash[sl], 2), "invested": round(mv, 2), "equity": round(eq, 2),
            "return_pct": round((eq / cap[sl] - 1) * 100, 2), "realised": round(realised[sl], 2), "unrealised": round(unreal, 2),
            "open": len(mine), "closed": nc, "win_rate": round(n_win[sl] / nc * 100, 1) if nc else None,
            "not_taken": sum(1 for a in alloc.values() if a["sleeve"] == sl and not a["taken"] and not a.get("planned")),
            "queued": sum(1 for a in alloc.values() if a["sleeve"] == sl and a["taken"] and a.get("planned")),
            "curve": curve[sl][-260:],
        }
    return {"asof": asof, "sleeves": sleeves, "alloc": alloc,
            "rules": {"trade_risk_pct": cfg.risk_pct_per_trade, "max_position_pct": cfg.max_position_pct,
                      "invest_position_pct": cfg.invest_position_pct, "cost_pct": cfg.round_trip_cost_pct}}
