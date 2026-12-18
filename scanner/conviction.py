"""High-conviction layer: FEWER but better-evidenced ideas, on top of the existing signals.

A stock is scored on independent pillars and EVERY pillar is recorded in the signal's `evidence`, so that later we can
study which ones actually predict wins:

    technical     the existing setup (score, relative strength, volume, no overextension, room to resistance, R:R)
    fundamentals  growth, margins, debt, ROE, promoter holding / pledge, latest quarter YoY (scanner/financials.py)
    money_flow    bulk/block deals, delivery %, sustained volume, sector strength, market regime and breadth
    news          fresh headlines classified by keyword rules (scanner/newsintel.py, added in phase 2)
    + VETOES      results soon, severe negative news, promoter pledge, ASM/GSM or circuit stocks, stretched gap,
                  illiquid, stop too wide

A stock is a HIGH-CONVICTION idea only if: no veto, technical pillar green, at least `hc_min_other_pillars` of the other
pillars clearly supportive (green), and reward:risk >= hc_min_rr. At most `hc_max_per_day` per day; ZERO is a normal,
honestly shown result. Missing data is "unknown" and never counts as support.

Rule-based and free. It does NOT predict or promise a win rate: the backtest of the underlying rules shows roughly
0R after costs, and this layer stays unproven until enough paper trades have closed (see README).
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Callable, Optional

import numpy as np
import pandas as pd

from . import indicators as ind
from .config import Config

SCHEMA = 1
GREEN, AMBER, RED, GREY = "green", "amber", "red", "grey"
SUPPORT, AGAINST, NEUTRAL, UNKNOWN = "support", "against", "neutral", "unknown"
PILLARS = ("technical", "fundamentals", "money_flow", "news")
OTHER = ("fundamentals", "money_flow", "news")
PILLAR_LABEL = {"technical": "Technical", "fundamentals": "Fundamentals", "money_flow": "Money flow", "news": "News"}
TACTICAL = ("SWING", "SHORT", "MID")
INST_WORDS = ("MUTUAL FUND", "INSURANCE", "ASSURANCE", "PENSION", "PROVIDENT", "TRUSTEE")
ROOT = Path(__file__).resolve().parent.parent
DEALS_PATH = ROOT / "docs" / "deals.json"
HONESTY = ("A rule-based screen, not a prediction. The backtest of the underlying rules shows roughly 0R after costs; "
           "this layer is unproven until enough paper trades have closed.")


# ---------------------------------------------------------------- small helpers
def _num(x) -> Optional[float]:
    try:
        v = float(x)
        return None if math.isnan(v) or math.isinf(v) else v
    except (TypeError, ValueError):
        return None


def _date(x) -> Optional[date]:
    try:
        if isinstance(x, datetime):
            return x.date()
        if isinstance(x, date):
            return x
        return datetime.fromisoformat(str(x)[:10]).date()
    except Exception:
        return None


def _inr(x: float) -> str:
    return f"₹{x:,.2f}"


def _lc1(text: str) -> str:
    """Lower-case only the first letter (keeps '1.5R', 'ASM / GSM' intact when a label is used mid-sentence)."""
    return text[:1].lower() + text[1:]


def chk(cid: str, label: str, verdict: str, value=None, detail: str = "", **extra) -> dict:
    """One line of evidence. verdict: support | against | neutral | unknown (unknown never counts for or against)."""
    out = {"id": cid, "label": label, "verdict": verdict, "value": value, "detail": detail}
    out.update(extra)
    return out


def pillar(checks: list, min_known: int, note: str = "") -> dict:
    """Generic pillar status from its checks: green = clearly supportive with nothing against it; red = against;
    grey = too little data to say; amber = in between."""
    known = [c for c in checks if c["verdict"] != UNKNOWN]
    sup = sum(1 for c in known if c["verdict"] == SUPPORT)
    ag = sum(1 for c in known if c["verdict"] == AGAINST)
    if len(known) < min_known:
        status = GREY
    elif ag >= 2 or ag > sup:
        status = RED
    elif ag == 0 and sup >= max(min_known, math.ceil(0.6 * len(known))):
        status = GREEN
    else:
        status = AMBER
    score = round((sup - ag) / len(known), 2) if known else 0.0
    return {"status": status, "score": score, "supports": sup, "against": ag, "known": len(known),
            "checks": checks, "note": note}


# ------------------------------------------------------------------- inputs
@dataclass
class Inputs:
    """Everything the layer needs besides the price frames. `None` / empty means 'could not be fetched'."""
    asof: str
    regime: dict = field(default_factory=dict)
    fin: dict = field(default_factory=dict)            # symbol -> financials dict (scanner/financials.py)
    deals: Optional[list] = None                        # bulk/block rows (docs/deals.json); None = file unavailable
    delivery: Optional[dict] = None                     # symbol -> delivery % for the signal day; None = unavailable
    surveillance: Optional[dict] = None                 # {'ASM': set, 'GSM': set, 'all': set}; None = unavailable
    news: dict = field(default_factory=dict)            # symbol -> news result (phase 2); empty = not checked


def load_deals(path: Optional[Path] = None) -> Optional[list]:
    try:
        js = json.loads(Path(path or DEALS_PATH).read_text(encoding="utf-8"))
        rows = js.get("rows") if isinstance(js, dict) else js
        return rows if isinstance(rows, list) else None
    except Exception as exc:
        print(f"[hc] deals file unavailable: {exc}")
        return None


def deals_summary(rows: Optional[list], symbol: str, asof: date, days: int = 7) -> Optional[dict]:
    """Bulk/block deals for one stock over the last `days` calendar days. NSE lists a block deal under both 'bulk' and
    'block', so identical rows are counted once. Returns None when the file is unavailable."""
    if rows is None:
        return None
    seen, buy, sell, inst_buy, n = set(), 0.0, 0.0, 0.0, 0
    for r in rows:
        if str(r.get("symbol", "")).upper() != symbol.upper():
            continue
        try:
            d = datetime.strptime(str(r.get("date", "")).title(), "%d-%b-%Y").date()
        except Exception:
            d = None
        if d is not None and not (asof - timedelta(days=days) <= d <= asof + timedelta(days=1)):
            continue
        key = (str(r.get("client")), str(r.get("side")), r.get("qty"), r.get("price"), str(r.get("date")))
        if key in seen:
            continue
        seen.add(key)
        v = _num(r.get("value_cr")) or 0.0
        n += 1
        if str(r.get("side", "")).upper().startswith("B"):
            buy += v
            if any(w in str(r.get("client", "")).upper() for w in INST_WORDS):
                inst_buy += v
        else:
            sell += v
    return {"n": n, "buy_cr": round(buy, 1), "sell_cr": round(sell, 1), "net_cr": round(buy - sell, 1),
            "inst_buy_cr": round(inst_buy, 1)}


# ------------------------------------------------------------- price-based checks
def circuit_proxy(d: pd.DataFrame, days: int = 5, tol: float = 0.35) -> Optional[str]:
    """PROXY (inferred from price, not exchange data): a session in the last `days` that closed at its high/low after a
    move of about 5%, 10% or 20% looks like a circuit-limit day. Returns a description or None."""
    x = d.tail(days + 1)
    if len(x) < 2:
        return None
    for i in range(1, len(x)):
        c, prev = float(x["Close"].iloc[i]), float(x["Close"].iloc[i - 1])
        if prev <= 0:
            continue
        ch = (c / prev - 1) * 100.0
        up = ch > 0 and c >= float(x["High"].iloc[i]) * 0.9995
        dn = ch < 0 and c <= float(x["Low"].iloc[i]) * 1.0005
        if (up or dn) and any(abs(abs(ch) - b) <= tol for b in (5.0, 10.0, 20.0)):
            return f"{x.index[i].date().isoformat()}: closed at its {'high' if up else 'low'} after {ch:+.1f}%"
    return None


def gap_today_pct(d: pd.DataFrame) -> Optional[float]:
    try:
        return (float(d["Open"].iloc[-1]) / float(d["Close"].iloc[-2]) - 1) * 100.0
    except Exception:
        return None


# --------------------------------------------------------------- the pillars
def technical_pillar(sig, d: pd.DataFrame, cfg: Config) -> dict:
    """The existing setup, held to a stricter standard. `hard` checks must all pass for green."""
    r = d.iloc[-1]
    close, atr = float(r["Close"]), float(r["atr"])
    f = sig.feat
    cs = []

    def add(cid, label, ok, value, detail, hard=True):
        cs.append(chk(cid, label, UNKNOWN if ok is None else (SUPPORT if ok else AGAINST), value, detail, hard=hard))

    add("score", f"Setup score at least {cfg.hc_min_score:.0f}", sig.score >= cfg.hc_min_score, round(sig.score, 1),
        f"setup score {sig.score:.0f}/100")
    rs = _num(f.get("rs_rank"))
    add("rs_rank", f"Relative strength in the top {100 - cfg.hc_min_rs_rank:.0f}%",
        None if rs is None else rs >= cfg.hc_min_rs_rank, rs,
        "relative-strength rank unknown" if rs is None else f"relative-strength rank {rs:.0f}/100 (3m/6m return vs the universe)")
    vr = _num(f.get("vol_ratio"))
    add("volume", f"Signal-day volume at least {cfg.hc_min_vol_ratio:.1f}x average",
        None if vr is None else vr >= cfg.hc_min_vol_ratio, vr,
        "volume ratio unknown" if vr is None else f"volume {vr:.1f}x its 20-day average")
    rsi = _num(r.get("rsi"))
    ext = (close - float(r["ema20"])) / atr if atr > 0 and pd.notna(r.get("ema20")) else None
    ok_ext = None if (rsi is None or ext is None) else (rsi <= cfg.hc_max_rsi and ext <= cfg.hc_max_ext_atr)
    add("extension", "Not overextended", ok_ext, None if ext is None else round(ext, 2),
        "extension unknown" if ext is None else f"RSI {rsi:.0f}, {ext:.1f} ATR above the 20-EMA "
        f"(limits {cfg.hc_max_rsi:.0f} and {cfg.hc_max_ext_atr:.1f})")
    res = ind.nearest_resistance(d, sig.entry)
    if res is None:
        cs.append(chk("room", "Room to the next resistance", SUPPORT, None, "no overhead swing high in the last year", hard=True))
    else:
        room = (res - sig.entry) / sig.risk if sig.risk > 0 else 0.0
        add("room", f"At least {cfg.hc_min_room_r:.1f}R to the next resistance", room >= cfg.hc_min_room_r, round(room, 2),
            f"{room:.1f}R to the swing high at {_inr(res)}")
    add("rr", f"Reward:risk at least {cfg.hc_min_rr:.1f}", sig.rr >= cfg.hc_min_rr, round(sig.rr, 2),
        f"reward:risk {sig.rr:.2f}")
    adx = _num(f.get("adx"))
    add("adx", "Real trend (ADX 20+)", None if adx is None else adx >= 20, adx,
        "ADX unknown" if adx is None else f"ADX {adx:.0f}", hard=False)

    hard = [c for c in cs if c.get("hard")]
    if any(c["verdict"] == AGAINST for c in hard):
        status = RED
    elif any(c["verdict"] == UNKNOWN for c in hard):
        status = AMBER
    else:
        status = GREEN
    sup = sum(1 for c in cs if c["verdict"] == SUPPORT)
    known = sum(1 for c in cs if c["verdict"] != UNKNOWN)
    return {"status": status, "score": round(sup / known, 2) if known else 0.0, "supports": sup,
            "against": sum(1 for c in cs if c["verdict"] == AGAINST), "known": known, "checks": cs, "note": ""}


def fundamentals_pillar(fin: Optional[dict], cfg: Config) -> dict:
    if not fin:
        return pillar([], 4, "no financial data for this stock (Yahoo has none or the fetch failed)")
    cs = []
    qy = _num(fin.get("q_revenue_yoy"))
    src = "latest quarter"
    if qy is None and _num(fin.get("revenueGrowth")) is not None:
        qy, src = _num(fin["revenueGrowth"]) * 100.0, "Yahoo revenue growth"
    cs.append(chk("q_revenue", "Revenue growth (latest quarter YoY)",
                  UNKNOWN if qy is None else SUPPORT if qy >= 10 else AGAINST if qy < 0 else NEUTRAL,
                  None if qy is None else round(qy, 1),
                  "revenue growth unknown" if qy is None else f"revenue {qy:+.0f}% YoY ({src})"))
    py = _num(fin.get("q_profit_yoy"))
    src = "latest quarter"
    if py is None and _num(fin.get("earningsGrowth")) is not None:
        py, src = _num(fin["earningsGrowth"]) * 100.0, "Yahoo earnings growth"
    cs.append(chk("q_profit", "Profit growth (latest quarter YoY)",
                  UNKNOWN if py is None else SUPPORT if py >= 15 else AGAINST if py < 0 else NEUTRAL,
                  None if py is None else round(py, 1),
                  "profit growth unknown (or loss in the base quarter)" if py is None else f"profit {py:+.0f}% YoY ({src})"))
    pm = _num(fin.get("profitMargins"))
    cs.append(chk("margin", "Net profit margin", UNKNOWN if pm is None else SUPPORT if pm >= 0.08 else AGAINST if pm < 0 else NEUTRAL,
                  None if pm is None else round(pm * 100, 1), "margin unknown" if pm is None else f"net margin {pm * 100:.1f}%"))
    roe = _num(fin.get("returnOnEquity"))
    cs.append(chk("roe", "Return on equity", UNKNOWN if roe is None else SUPPORT if roe >= 0.12 else AGAINST if roe < 0.05 else NEUTRAL,
                  None if roe is None else round(roe * 100, 1), "ROE unknown" if roe is None else f"ROE {roe * 100:.0f}%"))
    de = _num(fin.get("debtToEquity"))
    if str(fin.get("sector", "")) == "Financial Services":
        cs.append(chk("debt", "Debt to equity", UNKNOWN, None, "not meaningful for lenders"))
    else:
        cs.append(chk("debt", "Debt to equity", UNKNOWN if de is None else SUPPORT if de <= 100 else AGAINST if de > 200 else NEUTRAL,
                      None if de is None else round(de / 100, 2), "debt unknown" if de is None else f"debt/equity {de / 100:.2f}x"))
    pl, pr = _num(fin.get("pledge_pct")), _num(fin.get("promoter_pct"))
    if pl is None and pr is None:
        cs.append(chk("promoter", "Promoter holding and pledge", UNKNOWN, None, "promoter data unavailable"))
    else:
        v = UNKNOWN if pl is None else SUPPORT if pl <= 5 else AGAINST if pl > cfg.hc_max_pledge_pct else NEUTRAL
        txt = (f"promoters hold {pr:.0f}%" if pr is not None else "promoter holding unknown") + \
              (f", {pl:.0f}% of it pledged" if pl is not None else ", pledge unknown")
        cs.append(chk("promoter", "Promoter holding and pledge", v, pl if pl is not None else pr, txt))
    return pillar(cs, 4)


def money_flow_pillar(sig, d: pd.DataFrame, deals: Optional[dict], delivery: Optional[dict], regime: dict, cfg: Config) -> dict:
    """Stock-specific flow (deals, delivery, sustained volume) plus the shared backdrop (sector, market). The shared items
    alone can never make this pillar green: at least one stock-specific item must support."""
    cs = []
    # bulk / block deals
    if deals is None:
        cs.append(chk("deals", "Bulk / block deals", UNKNOWN, None, "deals file unavailable", specific=True))
    elif deals["n"] == 0:
        cs.append(chk("deals", "Bulk / block deals", NEUTRAL, 0, "no bulk or block deals in the last 7 days", specific=True))
    elif deals["inst_buy_cr"] >= cfg.hc_deal_inst_buy_cr and deals["net_cr"] >= 0:
        cs.append(chk("deals", "Bulk / block deals", SUPPORT, deals["net_cr"],
                      f"institutional-looking buyers took ₹{deals['inst_buy_cr']:.0f} cr; net ₹{deals['net_cr']:+.0f} cr", specific=True))
    elif deals["net_cr"] <= -cfg.hc_deal_net_sell_cr:
        cs.append(chk("deals", "Bulk / block deals", AGAINST, deals["net_cr"],
                      f"net selling ₹{-deals['net_cr']:.0f} cr in bulk/block deals", specific=True))
    else:
        cs.append(chk("deals", "Bulk / block deals", NEUTRAL, deals["net_cr"],
                      f"deals present but not decisive (bought ₹{deals['buy_cr']:.0f} cr, sold ₹{deals['sell_cr']:.0f} cr)", specific=True))
    # delivery %
    dv = None if delivery is None else _num(delivery.get(sig.symbol))
    cs.append(chk("delivery", "Delivery %", UNKNOWN if dv is None else SUPPORT if dv >= 50 else AGAINST if dv < 30 else NEUTRAL,
                  None if dv is None else round(dv, 1),
                  "delivery % unavailable (NSE file not reachable or symbol missing)" if dv is None
                  else f"{dv:.0f}% of traded shares were taken for delivery (NSE, disclosed)", specific=True))
    # sustained volume: the last 5 sessions against the 20-day average (the signal-day spike is already in the technical pillar)
    try:
        v5 = float(d["Volume"].iloc[-5:].mean()) / float(d["vol_avg20"].iloc[-1])
    except Exception:
        v5 = None
    cs.append(chk("volume_trend", "Sustained volume (5 days vs 20-day average)",
                  UNKNOWN if v5 is None else SUPPORT if v5 >= 1.3 else AGAINST if v5 < 0.8 else NEUTRAL,
                  None if v5 is None else round(v5, 2), "volume trend unknown" if v5 is None else f"5-day volume {v5:.1f}x the 20-day average",
                  specific=True))
    # sector
    rank, beats = _num(sig.feat.get("sector_rank")), sig.feat.get("beats_sector")
    if rank is None:
        cs.append(chk("sector", "Sector strength", UNKNOWN, None, "sector strength unknown"))
    else:
        v = SUPPORT if rank >= 60 and beats != 0.0 else AGAINST if rank < 40 or beats == 0.0 else NEUTRAL
        cs.append(chk("sector", "Sector strength", v, rank,
                      f"sector strength {rank:.0f}/100" + (", stock beats its sector" if beats == 1.0 else ", stock lags its sector" if beats == 0.0 else "")))
    # market regime and breadth
    state = regime.get("state", "UNKNOWN")
    br = (regime.get("breadth") or {}).get("pct50")
    if state == "UNKNOWN":
        cs.append(chk("market", "Market regime and breadth", UNKNOWN, None, "market condition unknown"))
    else:
        v = SUPPORT if state == "BULL" and (br is None or br >= 50) else AGAINST if state == "BEAR" or (br is not None and br < 35) else NEUTRAL
        cs.append(chk("market", "Market regime and breadth", v, br,
                      f"market {state.lower()}" + (f", {br:.0f}% of stocks above their 50-EMA" if br is not None else "")))
    out = pillar(cs, 3)
    if out["status"] == GREEN and not any(c.get("specific") and c["verdict"] == SUPPORT for c in cs):
        out["status"] = AMBER
        out["note"] = "only sector and market support it; no stock-specific flow evidence"
    return out


NEWS_STATUS = {"strong_positive": GREEN, "mild_positive": AMBER, "neutral": AMBER, "negative": RED, "severe_negative": RED}


def news_pillar(item: Optional[dict]) -> dict:
    """item (phase 2): {'checked': bool, 'impact': strong_positive|mild_positive|neutral|negative|severe_negative,
    'items': [{'title','source','age_days','link','impact'}], 'sources_ok': int}."""
    if not item or not item.get("checked"):
        return {"status": GREY, "score": 0.0, "supports": 0, "against": 0, "known": 0, "checks": [], "headlines": [],
                "note": "news not checked"}
    impact = item.get("impact", "neutral")
    items = list(item.get("items", []))
    status = NEWS_STATUS.get(impact, AMBER)
    if not items:
        return {"status": GREY, "score": 0.0, "supports": 0, "against": 0, "known": 0, "checks": [], "headlines": [],
                "note": "no recent headlines found"}
    verdict = SUPPORT if status == GREEN else AGAINST if status == RED else NEUTRAL
    top = items[0]
    why = f" [{', '.join(top['labels'][:2])}]" if top.get("labels") else ""
    cs = [chk("news", "Fresh headline impact", verdict, impact,
              f"{impact.replace('_', ' ')}{why}: {top.get('title', '')[:110]} ({top.get('source', '?')}, {top.get('age_days', '?')}d old)")]
    note = ""
    if item.get("sources_total") and item.get("sources_ok", 0) < item["sources_total"]:
        note = f"{item.get('sources_ok', 0)} of {item['sources_total']} news sources answered"
    return {"status": status, "score": 1.0 if status == GREEN else -1.0 if status == RED else 0.0,
            "supports": int(verdict == SUPPORT), "against": int(verdict == AGAINST), "known": 1, "checks": cs,
            "headlines": items[:3], "note": note}


# ------------------------------------------------------------------ vetoes
def _veto(vid: str, label: str, triggered: bool, checked: bool, detail: str) -> dict:
    return {"id": vid, "label": label, "triggered": bool(triggered), "checked": bool(checked), "detail": detail}


def vetoes(sig, d: pd.DataFrame, fin: Optional[dict], inputs: Inputs, cfg: Config) -> list:
    asof = _date(inputs.asof) or date.today()
    out = []
    # results / board meeting soon
    rd = _date((fin or {}).get("next_results"))
    if rd is None:
        out.append(_veto("results", "Results or board meeting within ~5 sessions", False, False,
                         "no results date found: check the NSE board-meeting calendar before entering"))
    elif rd < asof:
        out.append(_veto("results", "Results or board meeting within ~5 sessions", False, False,
                         f"the last known results date ({rd.isoformat()}) is in the past: next date unknown"))
    else:
        n = int(np.busday_count(asof.isoformat(), rd.isoformat()))
        out.append(_veto("results", "Results or board meeting within ~5 sessions", n <= cfg.hc_results_veto_sessions, True,
                         f"results due {rd.isoformat()} ({n} sessions away)"))
    # severe negative news
    nw = inputs.news.get(sig.symbol)
    if nw and nw.get("checked"):
        bad = nw.get("impact") == "severe_negative"
        words = ", ".join(nw.get("flags", [])[:4])
        out.append(_veto("news", "Severe negative news", bad, True, f"severe negative news ({words})" if bad else "no severe negative headline"))
    else:
        flags = [f for f in sig.news_flags if f]
        out.append(_veto("news", "Severe negative news", bool(flags), bool(flags),
                         f"red-flag words in headlines: {', '.join(flags)}" if flags else "news not checked"))
    # promoter pledge
    pl = _num((fin or {}).get("pledge_pct"))
    out.append(_veto("pledge", f"Promoter pledge above {cfg.hc_max_pledge_pct:.0f}%",
                     pl is not None and pl > cfg.hc_max_pledge_pct, pl is not None,
                     "promoter pledge unknown" if pl is None else f"{pl:.0f}% of the promoter holding is pledged"))
    # ASM / GSM
    sv = inputs.surveillance
    if sv is None:
        out.append(_veto("surveillance", "On the ASM / GSM surveillance list", False, False, "NSE lists could not be fetched: not checked"))
    else:
        hit = [k for k in ("ASM", "GSM") if sig.symbol.upper() in sv.get(k, set())]
        out.append(_veto("surveillance", "On the ASM / GSM surveillance list", bool(hit), True,
                         f"listed under {' and '.join(hit)}" if hit else "not on the lists" + (" (one list was unavailable)" if sv.get("partial") else "")))
    # circuit-limit proxy
    cp = circuit_proxy(d)
    out.append(_veto("circuit", "Circuit-limit stock (inferred from price)", cp is not None, True, cp or "no circuit-like session in the last 5"))
    # stretched gap on the signal day
    gp = gap_today_pct(d)
    out.append(_veto("gap", f"Gap-up above {cfg.hc_max_gap_pct:.0f}% on the signal day", gp is not None and gp >= cfg.hc_max_gap_pct,
                     gp is not None, "gap unknown" if gp is None else f"opened {gp:+.1f}% from the previous close"))
    # liquidity
    t20 = _num(d["turnover20"].iloc[-1]) if "turnover20" in d else None
    out.append(_veto("illiquid", f"20-day traded value below ₹{cfg.hc_min_turnover_cr:.0f} cr",
                     t20 is not None and t20 < cfg.hc_min_turnover_cr * 1e7, t20 is not None,
                     "turnover unknown" if t20 is None else f"20-day average traded value ₹{t20 / 1e7:.0f} cr"))
    # stop width
    sp = sig.risk / sig.entry * 100.0 if sig.entry > 0 else None
    out.append(_veto("stop", f"Stop wider than {cfg.hc_max_stop_pct:.0f}%", sp is not None and sp > cfg.hc_max_stop_pct, sp is not None,
                     "stop width unknown" if sp is None else f"stop is {sp:.1f}% below the entry"))
    return out


# ---------------------------------------------------------------- evidence
def pillar_str(ev: dict) -> str:
    """Compact log string, e.g. 'T=g F=g M=a N=-' (g green, a amber, r red, - no data)."""
    code = {GREEN: "g", AMBER: "a", RED: "r", GREY: "-"}
    return " ".join(f"{k[0].upper()}={code.get(ev['pillars'][p]['status'], '-')}" for k, p in
                    (("T", "technical"), ("F", "fundamentals"), ("M", "money_flow"), ("N", "news")))


def evaluate(sig, d: pd.DataFrame, inputs: Inputs, cfg: Config) -> dict:
    """Full evidence object for one signal. `d` must carry the indicator columns (indicators.add_indicators)."""
    fin = inputs.fin.get(sig.symbol)
    asof = _date(inputs.asof) or date.today()
    pil = {
        "technical": technical_pillar(sig, d, cfg),
        "fundamentals": fundamentals_pillar(fin, cfg),
        "money_flow": money_flow_pillar(sig, d, deals_summary(inputs.deals, sig.symbol, asof), inputs.delivery, inputs.regime, cfg),
        "news": news_pillar(inputs.news.get(sig.symbol)),
    }
    vs = vetoes(sig, d, fin, inputs, cfg)
    hit = [v for v in vs if v["triggered"]]
    others_green = [p for p in OTHER if pil[p]["status"] == GREEN]
    tech_ok = pil["technical"]["status"] == GREEN
    qualifies = (not hit) and tech_ok and len(others_green) >= cfg.hc_min_other_pillars and sig.rr >= cfg.hc_min_rr
    blocked = [f"veto: {_lc1(v['label'])} ({v['detail']})" for v in hit]
    if not tech_ok:
        bad = [_lc1(c["label"]) for c in pil["technical"]["checks"] if c.get("hard") and c["verdict"] != SUPPORT]
        blocked.append("technical pillar " + pil["technical"]["status"] + (": " + ", ".join(bad[:3]) if bad else ""))
    if len(others_green) < cfg.hc_min_other_pillars:
        have = ", ".join(f"{_lc1(PILLAR_LABEL[p])} {pil[p]['status']}" for p in OTHER)
        blocked.append(f"only {len(others_green)} of {cfg.hc_min_other_pillars} other pillars clearly supportive ({have})")
    greens = [p for p in PILLARS if pil[p]["status"] == GREEN]
    ev = {
        "schema": SCHEMA, "asof": inputs.asof, "style": sig.style, "setup": sig.setup,
        "pillars": pil, "vetoes": vs, "veto_hit": [v["id"] for v in hit],
        "unchecked": [v["id"] for v in vs if not v["checked"]],
        "agree": len(greens), "agreeing": greens,
        "strength": round(sum(pil[p]["score"] for p in greens), 2),
        "rr": round(sig.rr, 2), "qualifies": bool(qualifies), "blocked_by": blocked, "tier": "STANDARD",
    }
    ev["pillar_str"] = pillar_str(ev)
    ev["narrative"] = narrative(sig, ev, cfg)
    return ev


def narrative(sig, ev: dict, cfg: Config) -> dict:
    """Plain-language why-this / why-now / what-could-go-wrong, assembled from the evidence (no free text from outside)."""
    pil = ev["pillars"]

    def supports(p, n):
        return [c["detail"] for c in pil[p]["checks"] if c["verdict"] == SUPPORT and c.get("detail")][:n]

    why = [f"{sig.setup} ({sig.style.lower()}): " + "; ".join(supports("technical", 3))]
    if pil["fundamentals"]["status"] == GREEN:
        why.append("Fundamentals: " + "; ".join(supports("fundamentals", 3)))
    if pil["money_flow"]["status"] == GREEN:
        why.append("Money flow: " + "; ".join(supports("money_flow", 3)))
    if pil["news"]["status"] == GREEN:
        why.append("News: " + "; ".join(supports("news", 1)))
    risk_pct = sig.risk / sig.entry * 100.0 if sig.entry else 0.0
    now = (f"The setup triggered on the {ev['asof']} close. Entry is the next open (skip it if it opens above {_inr(sig.chase_limit)}); "
           f"stop {_inr(sig.stop)} ({risk_pct:.1f}% below), target {_inr(sig.target)}, reward:risk {sig.rr:.1f}.")
    wrong = [f"A stop-out loses about {risk_pct:.1f}% before costs; one idea can easily fail on its own."]
    for p in OTHER:
        if pil[p]["status"] in (AMBER, RED, GREY):
            lab = PILLAR_LABEL[p]
            weak = [c["detail"] for c in pil[p]["checks"] if c["verdict"] in (AGAINST, UNKNOWN) and c.get("detail")][:2]
            wrong.append(f"{lab} is {pil[p]['status']}" + (": " + "; ".join(weak) if weak else (f": {pil[p]['note']}" if pil[p].get("note") else "")) + ".")
    for v in ev["vetoes"]:
        if not v["checked"]:
            wrong.append(f"Not checked - {_lc1(v['label'])}: {v['detail']}.")
    wrong.append(HONESTY)
    return {"why_this": " ".join(why), "why_now": now, "what_could_go_wrong": wrong}


# --------------------------------------------------------------- selection
def select(evaluated: list, cfg: Config) -> tuple:
    """evaluated = [(signal, evidence)]. Returns (ideas, blocked): the qualifying ideas (best first, capped per day and per
    sector) and the strongest NON-qualifying candidates with the reasons they were stopped."""
    ok = [(s, e) for s, e in evaluated if e["qualifies"]]
    ok.sort(key=lambda se: (se[1]["agree"], se[1]["strength"], se[0].score), reverse=True)
    ideas, per_sector = [], {}
    for s, e in ok:
        if len(ideas) >= cfg.hc_max_per_day:
            e["blocked_by"].append(f"daily cap of {cfg.hc_max_per_day} reached")
            continue
        sec = s.sector or ""
        if sec and per_sector.get(sec, 0) >= cfg.hc_max_per_sector:
            e["blocked_by"].append(f"sector cap ({cfg.hc_max_per_sector} per sector)")
            continue
        per_sector[sec] = per_sector.get(sec, 0) + 1
        ideas.append(s)
    chosen = {id(s) for s in ideas}
    rest = [(s, e) for s, e in evaluated if id(s) not in chosen]
    rest.sort(key=lambda se: (se[1]["pillars"]["technical"]["status"] == GREEN, se[1]["agree"], se[1]["strength"], se[0].score), reverse=True)
    blocked = [{"symbol": s.symbol, "style": s.style, "setup": s.setup, "score": round(s.score, 1), "agree": e["agree"],
                "pillar_str": e["pillar_str"], "reasons": e["blocked_by"] or ["did not qualify"]} for s, e in rest[:5]]
    return ideas, blocked


def run_layer(cfg: Config, asof: str, cands: list, prices: dict, inputs: Inputs, n_signals_total: int = 0) -> dict:
    """Evaluate the candidate signals, pick the high-conviction ideas (tagging them 'HC'), and build the summary shown on the
    dashboard. Never raises for a single bad stock."""
    evaluated = []
    for sig in cands:
        d = prices.get(sig.symbol)
        if d is None or len(d) < 60:
            continue
        try:
            ev = evaluate(sig, ind.add_indicators(d), inputs, cfg)
        except Exception as exc:
            print(f"[hc] {sig.symbol}: evaluation failed ({exc})")
            continue
        sig.evidence = ev
        evaluated.append((sig, ev))
    ideas, blocked = select(evaluated, cfg)
    for s in ideas:
        s.hc_tag = "HC"
        s.evidence["tier"] = "HC"
    n_veto = sum(1 for _, e in evaluated if e["veto_hit"])
    n_tech = sum(1 for _, e in evaluated if e["pillars"]["technical"]["status"] == GREEN)
    if ideas:
        headline = f"{len(ideas)} high-conviction idea{'s' if len(ideas) != 1 else ''} today"
    else:
        headline = "No high-conviction idea today"
    data_used = {
        "financials": sum(1 for s, _ in evaluated if inputs.fin.get(s.symbol)), "deals_file": inputs.deals is not None,
        "delivery": inputs.delivery is not None, "surveillance_lists": inputs.surveillance is not None,
        "news": bool(inputs.news),
    }
    return {
        "schema": SCHEMA, "asof": asof, "headline": headline, "ideas": [s.symbol for s in ideas],
        "candidates": len(evaluated), "technical_pass": n_tech, "vetoed": n_veto, "selected": len(ideas),
        "max_per_day": cfg.hc_max_per_day, "blocked": blocked, "data_used": data_used,
        "rules": {"min_other_pillars": cfg.hc_min_other_pillars, "min_rr": cfg.hc_min_rr, "max_per_day": cfg.hc_max_per_day},
        "honesty": HONESTY,
    }


def best_per_symbol(signals: list, preferred: Optional[list] = None) -> list:
    """One candidate per stock (SWING/SHORT/MID share the same entry): the already-picked signal if there is one,
    otherwise the highest score."""
    best: dict = {}
    for s in preferred or []:
        if s.style in TACTICAL:
            best[s.symbol] = s
    for s in sorted((x for x in signals if x.style in TACTICAL), key=lambda x: -x.score):
        best.setdefault(s.symbol, s)
    return list(best.values())


def fetch_inputs(cfg: Config, asof: str, regime: dict, symbols: list, cache_path: Path, *, demo: bool = False,
                 delivery: Optional[dict] = None, fin_fetch: Optional[Callable] = None, deals_path: Optional[Path] = None,
                 surveillance_fetch: Optional[Callable] = None, names: Optional[dict] = None, use_news: bool = False,
                 news_cache_path: Optional[Path] = None, news_collect: Optional[Callable] = None, nse=None) -> Inputs:
    """Gather the data for the candidates. Every source is fail-soft: a failure leaves that source 'unavailable'
    (unknown), it never stops the scan and never counts as support."""
    inp = Inputs(asof=asof, regime=regime, delivery=delivery)
    if demo or not symbols:
        return inp
    try:
        from . import financials
        pay = financials.build(symbols, cache_path, None, _date(asof), fetch=fin_fetch, budget_s=cfg.hc_fin_budget_s)
        inp.fin = pay.get("stocks", {})
    except Exception as exc:
        print(f"[hc] financials unavailable: {exc}")
    inp.deals = load_deals(deals_path)
    try:
        from . import surveillance
        inp.surveillance = (surveillance_fetch or surveillance.fetch_lists)()
    except Exception as exc:
        print(f"[hc] surveillance lists unavailable: {exc}")
    try:
        from . import newsintel
        nse = nse if nse is not None else newsintel.NseClient()
        got = newsintel.enrich_results_dates(inp.fin, symbols, nse, _date(asof) or date.today())   # better 'results soon' veto
        if got:
            print(f"[hc] NSE board-meeting calendar gave a results date for {got} stock(s)")
        if use_news:
            entries = [{"symbol": sy, "name": (names or {}).get(sy, sy),
                        "mcap_cr": ((_num(inp.fin.get(sy, {}).get("marketCap")) or 0.0) / 1e7) or None} for sy in symbols]
            inp.news = (news_collect or newsintel.collect)(entries, cfg, news_cache_path, nse=nse)
    except Exception as exc:
        print(f"[hc] news layer unavailable: {exc}")
    return inp
