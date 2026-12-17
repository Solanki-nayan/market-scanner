"""Accuracy-first paper portfolio.

Purpose: measure how good the predictions are, not to simulate a limited account. So there is NO cash limit and NO cap on
the number of positions: every idea the scanner issues is bought at its recorded fill and sold at its recorded exit
(stop, target or time limit). Every trade gets the SAME rupee amount (cfg.per_trade_amount), so profit and loss differ only
because the prediction was right or wrong and by how far, which is exactly what the R:R and win rate show.

Two groups are reported separately (same rules): TRADE (SWING/SHORT/MID) and INVEST (LONG).
Deterministic: replayed from the tracker history on every scan.
"""
from __future__ import annotations

import math
from collections import defaultdict

import pandas as pd

LABEL = {"TRADE": "Trading", "INVEST": "Investing"}


def sleeve_of(style: str) -> str:
    return "INVEST" if style == "LONG" else "TRADE"


def _qty(amount: float, price: float) -> int:
    return max(1, math.floor(amount / price)) if price and price > 0 else 0


def build(df: pd.DataFrame, prices: dict, cfg, asof: str) -> dict:
    amount = float(cfg.per_trade_amount)
    half = cfg.round_trip_cost_pct / 200
    if df is None or df.empty:
        return {"asof": asof, "sleeves": {}, "alloc": {}, "rules": {"per_trade_amount": amount, "cost_pct": cfg.round_trip_cost_pct}}
    st = df["status"].astype(str)
    taken = df[(st == "OPEN") | st.str.startswith("CLOSED")]
    taken = taken[taken["fill_date"].astype(str).str.len() >= 10]

    closes: dict[str, pd.Series] = {}

    def close_on(sym, day):
        s = closes.get(sym)
        if s is None:
            p = prices.get(sym)
            s = p["Close"].copy() if p is not None and len(p) else pd.Series(dtype=float)
            s.index = [i.date().isoformat() for i in s.index]
            closes[sym] = s = s[~s.index.duplicated(keep="last")]
        if s.empty or not (s.index <= day).any():
            return None
        return float(s.loc[:day].iloc[-1])

    alloc: dict[str, dict] = {}
    rows = []                                # per taken trade: sleeve, qty, fill, exit?, pnl at asof
    for _, r in taken.iterrows():
        sid, sl = r["signal_id"], sleeve_of(r["style"])
        fill = float(r["fill_price"])
        q = _qty(amount, fill)
        closed = st[r.name].startswith("CLOSED") and pd.notna(r.get("exit_price"))
        ex = float(r["exit_price"]) if closed else (close_on(r["symbol"], asof) or fill)
        pnl = q * (ex - fill) - q * fill * half - (q * ex * half if closed else 0.0)
        alloc[sid] = {"sleeve": sl, "taken": True, "qty": q, "cost": round(q * fill, 2), "pnl": round(pnl, 2) if closed else None}
        rows.append({"sid": sid, "sleeve": sl, "sym": r["symbol"], "fill_date": str(r["fill_date"])[:10],
                     "exit_date": str(r["exit_date"])[:10] if closed else None, "qty": q, "fill": fill, "ex": ex,
                     "closed": closed, "pnl": pnl, "r": float(r["r_net"]) if closed and pd.notna(r.get("r_net")) else None})
    for _, r in df[st == "PENDING"].iterrows():
        q = _qty(amount, float(r["entry"]))
        alloc[r["signal_id"]] = {"sleeve": sleeve_of(r["style"]), "taken": True, "qty": q, "cost": round(q * float(r["entry"]), 2), "planned": True}

    # daily cumulative profit curve per sleeve
    ref = max((p for p in prices.values() if p is not None and len(p)), key=len, default=None)
    first = min((x["fill_date"] for x in rows), default=None)
    days = sorted({d.date().isoformat() for d in ref.index if first and d.date().isoformat() >= first and d.date().isoformat() <= asof}) if ref is not None else []
    curve = {"TRADE": [], "INVEST": []}
    for day in days:
        tot = defaultdict(float)
        for x in rows:
            if x["fill_date"] > day:
                continue
            if x["closed"] and x["exit_date"] <= day:
                tot[x["sleeve"]] += x["pnl"]
            else:
                px = close_on(x["sym"], day) or x["fill"]
                tot[x["sleeve"]] += x["qty"] * (px - x["fill"]) - x["qty"] * x["fill"] * half
        for sl in curve:
            curve[sl].append([day, round(tot[sl], 2)])

    sleeves = {}
    for sl in ("TRADE", "INVEST"):
        mine = [x for x in rows if x["sleeve"] == sl]
        cl, op = [x for x in mine if x["closed"]], [x for x in mine if not x["closed"]]
        wins = [x for x in cl if x["pnl"] > 0]
        rs = [x["r"] for x in cl if x["r"] is not None]
        rw = [x for x in rs if x > 0]
        rl = [x for x in rs if x <= 0]
        deployed = sum(x["qty"] * x["fill"] for x in op)
        realised = sum(x["pnl"] for x in cl)
        unreal = sum(x["pnl"] for x in op)
        sleeves[sl] = {
            "label": LABEL[sl], "trades": len(mine), "open": len(op), "closed": len(cl), "wins": len(wins),
            "win_rate": round(len(wins) / len(cl) * 100, 1) if cl else None,
            "avg_r": round(sum(rs) / len(rs), 3) if rs else None,
            "avg_win_r": round(sum(rw) / len(rw), 2) if rw else None, "avg_loss_r": round(sum(rl) / len(rl), 2) if rl else None,
            "open_in_profit": sum(1 for x in op if x["pnl"] > 0),
            "realised": round(realised, 2), "unrealised": round(unreal, 2), "total_pnl": round(realised + unreal, 2),
            "deployed": round(deployed, 2), "invested_total": round(sum(x["qty"] * x["fill"] for x in mine), 2),
            "return_on_invested_pct": round((realised + unreal) / sum(x["qty"] * x["fill"] for x in mine) * 100, 2) if mine else None,
            "curve": curve[sl][-260:],
        }
    return {"asof": asof, "sleeves": sleeves, "alloc": alloc,
            "rules": {"per_trade_amount": amount, "cost_pct": cfg.round_trip_cost_pct}}
