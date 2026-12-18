"""News-catalyst lane (phase 3 of the high-conviction layer).

A stock OUTSIDE the normal technical setups can qualify when there is strong, fresh, credible positive news AND the price,
volume, money flow and risk checks all confirm it. This is deliberately strict: most days it finds nothing, and it never
issues more than `cat_max_per_day` ideas. News is a clue, not proof; headlines are classified by keyword rules (newsintel).

Catalyst ideas carry the SWING style (same 15-session hold and sleeve) and are tagged hc_tag == "CATALYST", so the tracker and
the paper portfolio can report them separately from the rest.
"""
from __future__ import annotations

from typing import Optional

import pandas as pd

from . import conviction as cv
from . import indicators as ind
from . import strategies
from .config import Config

TAG = "CATALYST"
STYLE = "SWING"
SETUP = "News catalyst"


def find_movers(prices: dict, cfg: Config, exclude=()) -> list:
    """Cheap first pass over the whole universe: stocks that moved up on heavy volume and closed strong today.
    Returns at most `hc_news_max_symbols` dicts, best first. No news is fetched here."""
    out = []
    skip = set(exclude)
    for sym, d in prices.items():
        if sym in skip or d is None or len(d) < 60:
            continue
        try:
            r, p = d.iloc[-1], d.iloc[-2]
            close, prev = float(r["Close"]), float(p["Close"])
            if prev <= 0 or close < cfg.min_price:
                continue
            move = (close / prev - 1.0) * 100.0
            if not (cfg.cat_min_move_pct <= move <= cfg.cat_max_move_pct):
                continue
            vol20 = float(d["Volume"].iloc[-21:-1].mean())
            if vol20 <= 0:
                continue
            vr = float(r["Volume"]) / vol20
            if vr < cfg.cat_min_vol_ratio:
                continue
            if vol20 * close < cfg.hc_min_turnover_cr * 1e7:
                continue
            rng = float(r["High"]) - float(r["Low"])
            pos = (close - float(r["Low"])) / rng if rng > 0 else 0.0
            if pos < cfg.cat_min_close_pos:
                continue
            out.append({"symbol": sym, "move_pct": round(move, 2), "vol_ratio": round(vr, 2), "close_pos": round(pos, 2)})
        except Exception:
            continue
    out.sort(key=lambda x: x["vol_ratio"] * x["move_pct"], reverse=True)
    return out[: cfg.hc_news_max_symbols]


def build_signal(sym: str, name: str, d: pd.DataFrame, mv: dict, news_item: Optional[dict], cfg: Config):
    """Entry = the signal-day close (filled at the next open with the usual skip level). Stop under the day's low, never more
    than cat_stop_atr ATRs away. Target a fixed multiple of the risk. None when the numbers do not work."""
    r = d.iloc[-1]
    atr = float(r["atr"]) if pd.notna(r.get("atr")) else 0.0
    if atr <= 0:
        return None
    entry = float(r["Close"])
    stop = max(float(r["Low"]) - 0.25 * atr, entry - cfg.cat_stop_atr * atr)
    risk = entry - stop
    if risk <= 0:
        return None
    top = ((news_item or {}).get("items") or [{}])[0]
    reasons = [f"Strong positive news: {top.get('title', '')[:140]} ({top.get('source', '?')})",
               f"Price confirms: {mv['move_pct']:+.1f}% on {mv['vol_ratio']:.1f}x volume, closed in the top {100 - mv['close_pos'] * 100:.0f}% of the day's range"]
    sig = strategies._build(sym, name, STYLE, SETUP, d, entry, stop, entry + cfg.cat_target_r * risk, 50.0, mv["vol_ratio"], reasons, cfg, None)
    if sig is not None:
        sig.hc_tag = TAG
    return sig


def confirm_pillar(mv: dict, cfg: Config) -> dict:
    cs = [
        cv.chk("move", f"Up {cfg.cat_min_move_pct:.0f}% to {cfg.cat_max_move_pct:.0f}% on the day", cv.SUPPORT, mv["move_pct"], f"{mv['move_pct']:+.1f}% today", hard=True),
        cv.chk("volume", f"Volume at least {cfg.cat_min_vol_ratio:.0f}x average", cv.SUPPORT, mv["vol_ratio"], f"volume {mv['vol_ratio']:.1f}x its 20-day average", hard=True),
        cv.chk("close", "Closed strong", cv.SUPPORT, mv["close_pos"], f"closed in the top {100 - mv['close_pos'] * 100:.0f}% of the day's range", hard=True),
    ]
    return cv.pillar(cs, 3)


def news_ok(item: Optional[dict], cfg: Config) -> tuple:
    """(ok, reason). Needs strong positive impact from the classifier and a headline fresh enough."""
    if not item or not item.get("checked"):
        return False, "news not checked"
    if item.get("impact") != "strong_positive":
        return False, f"news impact is {str(item.get('impact', 'unknown')).replace('_', ' ')}, not strong positive"
    items = item.get("items") or []
    if not items:
        return False, "no headline"
    age = items[0].get("age_days")
    if age is not None and age > cfg.cat_max_news_age_days:
        return False, f"newest headline is {age}d old (limit {cfg.cat_max_news_age_days:g}d)"
    return True, ""


def _pre_spike(d: pd.DataFrame) -> pd.DataFrame:
    """The sustained-volume check compares the last 5 sessions with the 20-day average. On a catalyst day that average already
    contains the spike, which would dilute it, so compare against the average of the 20 sessions BEFORE the signal day."""
    d2 = d.copy()
    d2.loc[d2.index[-1], "vol_avg20"] = float(d["Volume"].iloc[-21:-1].mean())
    return d2


def evaluate(sig, d: pd.DataFrame, mv: dict, inputs: cv.Inputs, cfg: Config) -> dict:
    """Evidence object in the same shape as conviction.evaluate, with the technical slot used for price confirmation."""
    fin = inputs.fin.get(sig.symbol)
    asof = cv._date(inputs.asof)
    pil = {
        "technical": confirm_pillar(mv, cfg),
        "fundamentals": cv.fundamentals_pillar(fin, cfg),
        "money_flow": cv.money_flow_pillar(sig, _pre_spike(d), cv.deals_summary(inputs.deals, sig.symbol, asof) if asof else None, inputs.delivery, inputs.regime, cfg),
        "news": cv.news_pillar(inputs.news.get(sig.symbol)),
    }
    vs = cv.vetoes(sig, d, fin, inputs, cfg)
    hit = [v for v in vs if v["triggered"]]
    n_ok, n_why = news_ok(inputs.news.get(sig.symbol), cfg)
    blocked = [f"veto: {cv._lc1(v['label'])} ({v['detail']})" for v in hit]
    if not n_ok:
        blocked.append(n_why)
    if pil["money_flow"]["status"] != cv.GREEN:
        blocked.append(f"money flow is {pil['money_flow']['status']}: needs a clearly supportive delivery / deals reading")
    if pil["fundamentals"]["status"] == cv.RED:
        blocked.append("fundamentals are red")
    if sig.rr < cfg.hc_min_rr:
        blocked.append(f"reward:risk {sig.rr:.2f} below {cfg.hc_min_rr:.1f}")
    qualifies = not blocked
    greens = [p for p in cv.PILLARS if pil[p]["status"] == cv.GREEN]
    ev = {"schema": cv.SCHEMA, "asof": inputs.asof, "style": sig.style, "setup": sig.setup, "pillars": pil, "vetoes": vs,
          "veto_hit": [v["id"] for v in hit], "unchecked": [v["id"] for v in vs if not v["checked"]], "agree": len(greens),
          "agreeing": greens, "strength": round(sum(pil[p]["score"] for p in greens), 2), "rr": round(sig.rr, 2),
          "qualifies": bool(qualifies), "blocked_by": blocked, "tier": TAG, "lane": "news catalyst",
          "move": mv}
    ev["pillar_str"] = cv.pillar_str(ev)
    nar = cv.narrative(sig, ev, cfg)
    top = (inputs.news.get(sig.symbol, {}).get("items") or [{}])[0]
    nar["why_this"] = (f"News catalyst: {top.get('title', '')[:140]} ({top.get('source', '?')}, {top.get('age_days', '?')}d old). "
                       f"Price confirms with {mv['move_pct']:+.1f}% on {mv['vol_ratio']:.1f}x volume and a strong close.")
    nar["what_could_go_wrong"].insert(1, "News is a clue, not proof: the market may already have priced it in, and a catalyst move can fade within days.")
    ev["narrative"] = nar
    return ev


def run_lane(cfg: Config, asof: str, prices: dict, regime: dict, inputs_for, names: dict, sectors: dict, exclude=(), slots: int = 1) -> dict:
    """Whole lane. `inputs_for(symbols)` returns a conviction.Inputs for those symbols (financials, deals, delivery, news).
    Returns {'ideas': [Signal], 'summary': {...}}. Never raises for one stock."""
    summary = {"enabled": True, "movers": 0, "news_checked": 0, "qualified": [], "blocked": [], "note": ""}
    if (regime or {}).get("state") == "BEAR":
        summary["note"] = "market condition is bearish: the catalyst lane is off"
        return {"ideas": [], "summary": summary}
    movers = find_movers(prices, cfg, exclude)
    summary["movers"] = len(movers)
    if not movers:
        summary["note"] = "no stock moved up strongly on heavy volume with a strong close"
        return {"ideas": [], "summary": summary}
    inputs = inputs_for([m["symbol"] for m in movers])
    summary["news_checked"] = sum(1 for m in movers if (inputs.news.get(m["symbol"]) or {}).get("checked"))
    evaluated = []
    for mv in movers:
        sym = mv["symbol"]
        item = inputs.news.get(sym)
        if news_ok(item, cfg)[0] is False and not (item and item.get("checked")):
            continue                      # no news answer at all: nothing to evaluate (silence is never read as support)
        try:
            d = ind.add_indicators(prices[sym])
            sig = build_signal(sym, names.get(sym, sym), d, mv, item, cfg)
            if sig is None:
                continue
            sig.sector = sectors.get(sym, "")
            ev = evaluate(sig, d, mv, inputs, cfg)
            sig.evidence = ev
            evaluated.append((sig, ev))
        except Exception as exc:
            print(f"[catalyst] {sym}: evaluation failed ({exc})")
    ok = sorted([(s, e) for s, e in evaluated if e["qualifies"]], key=lambda se: (se[1]["strength"], se[0].feat.get("vol_ratio", 0)), reverse=True)
    ideas = []
    for s, e in ok:
        if len(ideas) >= min(cfg.cat_max_per_day, max(0, slots)):
            e["blocked_by"].append("daily cap reached")
            continue
        ideas.append(s)
    chosen = {id(s) for s in ideas}
    summary["qualified"] = [s.symbol for s in ideas]
    rest = [(s, e) for s, e in evaluated if id(s) not in chosen]
    rest.sort(key=lambda se: (se[1]["agree"], se[1]["strength"]), reverse=True)
    summary["blocked"] = [{"symbol": s.symbol, "move_pct": e["move"]["move_pct"], "pillar_str": e["pillar_str"],
                           "reasons": e["blocked_by"] or ["did not qualify"]} for s, e in rest[:5]]
    return {"ideas": ideas, "summary": summary}
