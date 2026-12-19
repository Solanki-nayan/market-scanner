"""Builds the Telegram messages (HTML) for the evening scan and the morning brief."""
from __future__ import annotations
from typing import Optional

import html
from dataclasses import dataclass, field
from datetime import datetime

from .config import Config
from . import portfolio

STYLE_META = {
    "SWING": ("🟢", "SWING", "hold ~3-15 sessions"),
    "SHORT": ("🔵", "SHORT TERM", "hold ~2-8 weeks"),
    "MID": ("🟣", "MID TERM", "hold ~2-6 months, trail the stop"),
    "LONG": ("🟠", "LONG TERM", "hold 1-2+ years, buy in tranches"),
}

REGIME_TEXT = {
    "BULL": "🟢 <b>Market filter: BULLISH</b> - most trend and breadth conditions are met. All setups active.",
    "NEUTRAL": "🟡 <b>Market filter: NEUTRAL</b> - conditions are mixed (see the checklist). Only setups scoring "
               f"75+ are shown, short-term momentum is off and position size is halved.",
    "BEAR": "🔴 <b>Market filter: BEARISH</b> - Nifty is below its 200-EMA or most trend and breadth conditions are failing. "
            "Swing/short/mid setups are switched off; only long-term ideas shown.",
    "UNKNOWN": "⚪ <b>Market filter: UNKNOWN</b> - Nifty data unavailable; treated as neutral.",
}

DISCLAIMER = ("<i>Rule-based screen on delayed Yahoo data, not investment advice and not a prediction. "
              "Levels are references; verify on your own chart and size positions you can afford to lose.</i>")


@dataclass
class ScanRun:
    data_date: str
    regime: dict
    signals: list
    suppressed: int
    stats: dict
    universe_source: str
    n_scanned: int
    n_universe: int
    headlines: dict = field(default_factory=dict)
    warnings: list = field(default_factory=list)
    sector_blocked: int = 0
    funnel: dict = field(default_factory=dict)      # why each style produced what it did (strategies.build_funnel)
    watch: list = field(default_factory=list)       # display-only near-breakout swing names
    hc: dict = field(default_factory=dict)          # high-conviction layer summary (empty = layer did not run)


@dataclass
class MorningRun:
    data_date: str
    regime: dict
    cues: list
    headlines: dict
    pending: list       # list of dict rows (signals awaiting their first session)
    open_rows: list     # list of dict rows with live status
    stats: dict
    warnings: list = field(default_factory=list)


def esc(x) -> str:
    return html.escape(str(x), quote=False)


def inr(x: float) -> str:
    return f"₹{x:,.2f}"


def _date(iso: str) -> str:
    try:
        return datetime.fromisoformat(iso).strftime("%d %b %Y")
    except ValueError:
        return iso


def size_position(s, cfg: Config, state: str, vix=None) -> tuple:
    risk_ps = s.entry - s.stop
    if risk_ps <= 0:
        return 0, 0.0, 0.0
    factor = cfg.neutral_regime_risk_factor if state in ("NEUTRAL", "UNKNOWN") and s.style != "LONG" else 1.0
    if vix is not None and vix > cfg.vix_extreme and s.style != "LONG":
        factor *= cfg.vix_risk_factor
    budget = cfg.capital * cfg.risk_pct_per_trade / 100.0 * factor
    qty = int(budget // risk_ps)
    qty = max(0, min(qty, int((cfg.capital * cfg.max_position_pct / 100.0) // s.entry)))
    return qty, qty * s.entry, qty * risk_ps


LEVEL_TEXT = {"STRONG_BULL": "strong bullish", "BULL": "bullish", "SIDEWAYS": "sideways", "BEAR": "bearish",
              "STRONG_BEAR": "strong bearish"}


SEG_NAME = {"LARGE": "Large", "MID": "Mid", "SMALL": "Small"}


def _regime_line(regime: dict) -> str:
    line = REGIME_TEXT.get(regime["state"], REGIME_TEXT["UNKNOWN"])
    conds = regime.get("conditions") or []
    if regime.get("level") in LEVEL_TEXT:
        if conds:
            line += (f"\nMarket condition: <b>{LEVEL_TEXT[regime['level']]}</b> - "
                     f"{regime.get('met', 0)} of {regime.get('total', 0)} conditions met")
        else:
            line += f"\nMarket condition: <b>{LEVEL_TEXT[regime['level']]}</b> (Nifty trend + breadth + India VIX)"
    if regime.get("close"):
        e20 = regime.get("ema20")
        line += (f"\nNifty {regime['close']:,.0f} · " + (f"20-EMA {e20:,.0f} · " if e20 else "")
                 + f"50-EMA {regime['ema50']:,.0f} · 200-EMA {regime['ema200']:,.0f}")
    for c in conds:
        line += f"\n{'✅' if c['ok'] else '❌'} {esc(c['label'])}" + (f" ({esc(c['detail'])})" if c.get("detail") else "")
    b = regime.get("breadth")
    if b:
        line += (f"\nBreadth (all stocks): {b['pct50']:.0f}% above 50-EMA"
                 + (f", {b['pct20']:.0f}% above 20-EMA" if b.get("pct20") is not None else "")
                 + f", {b['pct200']:.0f}% above 200-EMA · {b['highs']} new 52-week highs vs {b['lows']} lows")
        segs = b.get("segments") or {}
        if segs:
            line += "\nBy segment (above 50-EMA / 20-EMA): " + " · ".join(
                f"{SEG_NAME[k]} {v['pct50']:.0f}% / {v['pct20']:.0f}%" for k, v in segs.items() if k in SEG_NAME)
        if not conds and b.get("adv") is not None and (b["adv"] + b["dec"]) > 0:
            line += f"\nAdvancers/decliners today: {b['adv']}/{b['dec']}"
        if regime["state"] == "NEUTRAL" and regime.get("close") and regime["close"] > regime["ema50"] > regime["ema200"]:
            line += "\n⚠️ Nifty's trend is up, but breadth or short-term conditions are not supportive, so the filter is held at NEUTRAL."
    vix = regime.get("vix")
    if vix is not None:
        line += f"\nIndia VIX {vix:.1f}" + (" · elevated, position size cut further" if vix > 28 else
                                            " · elevated" if vix > 22 else "")
    if regime.get("sector_breadth") is not None:
        line += f"\nSector breadth: {regime['sector_breadth']:.0f}% of sectors have a positive 3-month return"
    sec = regime.get("sectors") or {}
    if sec:
        line += ("\nLeading sectors: " + esc(", ".join(f"{n} ({v:.0f})" for n, v in sec["leading"]))
                 + "\nWeakening sectors: " + esc(", ".join(f"{n} ({v:.0f})" for n, v in sec["weakening"])))
    return line


def _fmt_signal(i: int, s, cfg: Config, state: str, vix=None) -> str:
    qty, cap, risk_amt = size_position(s, cfg, state, vix)
    lines = [
        f"<b>{i}. {esc(s.symbol)}</b> · {esc(s.setup)} · score {s.score:.0f}"
        + (f" · {esc(s.sector)}" if s.sector else ""),
        f"Entry ≈ {inr(s.entry)} (skip if it opens above {inr(s.chase_limit)})",
        f"Stop {inr(s.stop)} (-{s.risk / s.entry * 100:.1f}%) · Target {inr(s.target)} "
        f"(+{(s.target / s.entry - 1) * 100:.1f}%) · R:R {s.rr:.1f}",
        (f"Size ≈ {qty} sh (~{inr(cap)}, risking {inr(risk_amt)})" if qty > 0
         else "Size: stop is too wide for your per-trade risk setting"),
    ]
    pq = portfolio._qty(cfg.per_trade_amount, s.entry, cfg.per_trade_band_pct)
    if pq > 0:
        ok = portfolio.in_band(pq, s.entry, cfg.per_trade_amount, cfg.per_trade_band_pct)
        lines.append(f"Paper-trade check: {pq} sh ≈ {inr(pq * s.entry)} bought at the next open (target ₹{cfg.per_trade_amount:,.0f} ± "
                     f"{cfg.per_trade_band_pct:.0f}%)" + ("" if ok else " - one share costs more than the band, bought as 1 share"))
    lines += [f"• {esc(r)}" for r in s.reasons]
    extra = []
    if s.feat.get("adx") is not None:
        extra.append(f"ADX {s.feat['adx']:.0f}")
    if s.feat.get("sector_rank") is not None:
        extra.append(f"sector strength {s.feat['sector_rank']:.0f}/100" + (", beating its sector" if s.feat.get("beats_sector") else ""))
    if s.feat.get("room_r") is not None:
        extra.append(f"{s.feat['room_r']:.1f}R to next resistance")
    if extra:
        lines.append("Context (inferred from price): " + " · ".join(extra))
    if s.feat.get("deliv_pct") is not None:
        lines.append(f"Delivery (NSE, disclosed): {s.feat['deliv_pct']:.0f}% of traded shares")
    if s.feat.get("bear_div"):
        lines.append("⚠️ Bearish RSI divergence: price at a 20-day high while RSI is lower than 20 sessions ago")
    if s.also:
        lines.append(f"Also qualifies as: {esc(', '.join(s.also))} (same stock, counted once - do not double the position)")
    if s.news_tag:
        icon = {"positive": "🟢", "negative": "🔴"}.get(s.news_tag, "⚪")
        lines.append(f"News: {icon} {esc(s.news_tag)}")
        for h in s.headlines[:1]:
            lines.append(f"  “{esc(h['title'][:110])}”")
    if s.news_flags:
        lines.append(f"⚠️ <b>News risk words:</b> {esc(', '.join(s.news_flags))} - read the headlines before acting")
    if s.news_events:
        lines.append(f"ℹ️ <b>Corporate event in headlines:</b> {esc(', '.join(s.news_events))} - price levels may jump or "
                     "be re-adjusted; check the ex-date before entering")
    return "\n".join(lines)


def _fmt_evidence(s) -> str:
    """Evidence lines for a high-conviction / catalyst idea: pillars, why, the headline behind it, the main risk, what was not checked."""
    ev = getattr(s, "evidence", None) or {}
    if not ev:
        return ""
    nar = ev.get("narrative") or {}
    tier = "📰 NEWS CATALYST" if getattr(s, "hc_tag", "") == "CATALYST" else "🎯 HIGH CONVICTION"
    out = [f"<b>{tier}</b> · pillars {esc(ev.get('pillar_str', ''))} (T technical, F fundamentals, M money flow, N news · g green, a amber, r red, - no data)"]
    if nar.get("why_this"):
        out.append("Why: " + esc(nar["why_this"][:420]))
    for h in ((ev.get("pillars", {}).get("news") or {}).get("headlines") or [])[:2]:
        out.append(f"  “{esc(str(h.get('title', ''))[:110])}” ({esc(h.get('source', '?'))}, {h.get('age_days', '?')}d old)")
    wrong = nar.get("what_could_go_wrong") or []
    if wrong:
        out.append("Risk: " + esc(wrong[0]))
    if ev.get("unchecked"):
        out.append("Not checked: " + esc(", ".join(ev["unchecked"])) + " - check these yourself")
    return "\n".join(out)


def _hc_none_block(run) -> str:
    """Shown when no idea qualified: says so plainly and lists the closest misses with the reason each was stopped."""
    hc = run.hc or {}
    lines = ["🎯 <b>High-conviction ideas: none today.</b> That is by design: most days nothing passes every check, and no trade is a valid position."]
    near = list(hc.get("blocked") or [])[:3] + list(((hc.get("catalyst") or {}).get("blocked")) or [])[:2]
    if near:
        lines.append("Closest misses (not trade ideas):")
        for b in near:
            lines.append(f"• {esc(b['symbol'])} {esc(b.get('pillar_str', ''))}: {esc('; '.join(b.get('reasons', [])[:2])[:200])}")
    note = (hc.get("catalyst") or {}).get("note")
    if note:
        lines.append(f"News-catalyst lane: {esc(note)}.")
    return "\n".join(lines)


def _fmt_watch(i: int, w: dict) -> str:
    return "\n".join([
        f"<b>{i}. {esc(w['symbol'])}</b>" + (f" · {esc(w['sector'])}" if w.get("sector") else ""),
        f"Trigger: close above {inr(w['trigger'])} (its 20-day high) on 1.5x+ volume · now {inr(w['close'])} ({w['gap_pct']:.1f}% below)",
        f"If it triggers: stop ≈ {inr(w['stop'])} · target ≈ {inr(w['target'])} (reference levels)",
        f"RSI {w['rsi']:.0f} · relative-strength rank {w['rs_rank']:.0f} · ADX {w['adx']:.0f}",
    ])


STYLE_LABEL = {"SWING": "SWING", "SHORT": "SHORT TERM", "MID": "MID TERM", "LONG": "LONG TERM"}


def _why_block(style: str, f: dict, picked: int, cap: int) -> str | None:
    """A short, honest explanation of why a style has fewer than `cap` ideas today."""
    if not f:
        return None
    head = f"🔎 <b>{STYLE_LABEL[style]}: {picked} of {cap}</b> - "
    if style == "LONG":
        if not f.get("candidates"):
            return head + "no stock passed the long-term trend filter today."
        return head + (f"{f['candidates']} uptrend candidates, {f.get('checked', 0)} had their fundamentals checked, "
                       f"{f.get('passed', 0)} scored 60+ ({f.get('signals', 0)} signal(s), {f.get('after_cooldown', 0)} after cooldown).")
    stages = f.get("stages") or []
    if not stages or not any(c for _k, _l, c in stages):
        return head + "no stock reached the first rule (see the data coverage line above)."
    parts, stop_label = [], None
    for _key, label, count in stages:
        parts.append(f"{count} {label.split(' (')[0]}")
        if count == 0:
            stop_label = label
            break
    txt = head + " → ".join(parts) + "."
    if stop_label:
        txt += f" Nothing got past: {stop_label}."
    lost = []
    if f.get("signals", 0) > f.get("after_cooldown", 0):
        lost.append(f"{f['signals'] - f['after_cooldown']} in cooldown / already open")
    if f.get("after_cooldown", 0) > f.get("after_market", 0):
        lost.append(f"{f['after_cooldown'] - f['after_market']} held back by the market filter")
    if f.get("after_market", 0) > f.get("after_sector", 0):
        lost.append(f"{f['after_market'] - f['after_sector']} dropped by the sector filter")
    if f.get("after_sector", 0) > f.get("picked", 0):
        lost.append(f"{f['after_sector'] - f['picked']} cut by the caps (one idea per stock, max per sector)")
    if lost:
        txt += " Signals lost after the rules: " + "; ".join(lost) + "."
    return txt


def _stats_block(stats: dict, cfg: Config) -> str:
    lines = [f"📈 <b>Track record</b> (closed signals, net of ~{cfg.round_trip_cost_pct:.2f}% costs)"]
    any_closed = False
    for style, meta in STYLE_META.items():
        st = stats["by_style"].get(style, {"closed": 0})
        if st["closed"]:
            any_closed = True
            lines.append(f"{meta[1]}: {st['closed']} closed · win {st['win_rate']:.0f}% · avg {st['avg_r']:+.2f}R")
    tot = stats["total"]
    if any_closed:
        lines.append(f"<b>All: {tot['closed']} closed · win {tot['win_rate']:.0f}% · avg {tot['avg_r']:+.2f}R · "
                     f"total {tot['total_r']:+.1f}R</b>")
        al = stats.get("alpha")
        if al and al["n"]:
            lines.append(f"vs Nifty over the same holding days: avg {al['avg']:+.1f}% · beat the index in "
                         f"{al['beat_pct']:.0f}% of trades")
        if tot["closed"] < 30:
            lines.append("<i>Fewer than 30 closed signals: far too few to judge the system. Keep logging.</i>")
    else:
        lines.append("No closed signals yet. Results build up as signals hit their stop, target or time limit.")
    lines.append(f"Waiting to fill: {stats['pending']} · Open: {stats['open']} · Not taken (gapped): {stats['invalid']}")
    return "\n".join(lines)


def _chunk(blocks: list, limit: int = 3800) -> list:
    msgs, cur = [], ""
    for b in blocks:
        b = b if len(b) <= limit else b[: limit - 4] + " ..."
        if cur and len(cur) + len(b) + 2 > limit:
            msgs.append(cur)
            cur = b
        else:
            cur = f"{cur}\n\n{b}" if cur else b
    if cur:
        msgs.append(cur)
    return msgs


def build_thesis_message(flags: list) -> Optional[str]:
    """Telegram text for open positions whose thesis broke (EXIT) or is under watch (WATCH). None if nothing to say."""
    if not flags:
        return None
    ex = [f for f in flags if f["level"] == "EXIT"]
    wt = [f for f in flags if f["level"] != "EXIT"]

    def block(f) -> str:
        pnl = f.get("pnl_pct")
        head = f"<b>{esc(f['symbol'])}</b> ({esc(STYLE_LABEL.get(f['style'], f['style']).title())}" + (f", {pnl:+.1f}% since entry" if pnl is not None else "") + ")"
        lines = []
        for r in f["reasons"][:3]:
            lines.append("• " + esc(r["detail"]) + (f' (<a href="{esc(r["link"])}">read</a>)' if r.get("link") else ""))
        return head + "\n" + "\n".join(lines)

    parts = ["⚠️ <b>Thesis check on open positions</b>"]
    if ex:
        parts.append("🔴 <b>EXIT: the reason for the trade looks broken</b>\n" + "\n\n".join(block(f) for f in ex) +
                     "\nThe paper portfolio sells at the next open. If you hold it with real money, decide yourself: your stop still applies.")
    if wt:
        parts.append("🟡 <b>WATCH: warning signs, trade stays open</b>\n" + "\n\n".join(block(f) for f in wt))
    parts.append("<i>Rule-based, from headlines and daily candles: it can be wrong. Open the link and the chart before acting.</i>")
    return "\n\n".join(parts)


def build_scan_messages(run: ScanRun, cfg: Config) -> list:
    state = run.regime["state"]
    blocks = [
        f"📊 <b>Evening scan</b> - data as of {_date(run.data_date)} close\n"
        f"Scanned {run.n_scanned} of {run.n_universe} stocks ({esc(run.universe_source)})\n\n{_regime_line(run.regime)}"
    ]
    for w in run.warnings:
        blocks.append(f"ℹ️ {esc(w)}")

    hc_only = bool(run.hc) and getattr(cfg, "telegram_hc_only", False)
    if hc_only:                      # strict mode: only the high-conviction / catalyst ideas are sent; the rest stay in the log and dashboard
        shown = sorted((s for s in run.signals if getattr(s, "hc_tag", "")), key=lambda x: (x.hc_tag != "HC", -x.score))
        if shown:
            body = "\n\n".join(_fmt_signal(i, s, cfg, state, run.regime.get('vix')) + "\n" + _fmt_evidence(s) for i, s in enumerate(shown, 1))
            blocks.append(f"🎯 <b>HIGH-CONVICTION IDEAS</b> ({len(shown)} today, at most {cfg.hc_max_per_day})\n\n{body}")
        else:
            blocks.append(_hc_none_block(run))
        n_other = sum(1 for s in run.signals if not getattr(s, "hc_tag", ""))
        if n_other:
            blocks.append(f"ℹ️ {n_other} ordinary setup(s) were logged for paper tracking only. See the dashboard (Ideas) for them.")
    elif run.signals:
        for style, (icon, label, hold) in STYLE_META.items():
            sigs = sorted((s for s in run.signals if s.style == style), key=lambda x: x.score, reverse=True)
            if not sigs:
                continue
            body = "\n\n".join(_fmt_signal(i, s, cfg, state, run.regime.get('vix')) for i, s in enumerate(sigs, 1))
            blocks.append(f"{icon} <b>{label}</b> ({hold})\n\n{body}")
    else:
        blocks.append("No setups passed the filters today. That is normal: most days have very few, "
                      "and no trade is a valid position.")
    if run.watch and not hc_only:
        w_lines = [f"👀 <b>SWING WATCH</b> (NOT signals: near a breakout, not triggered yet; never logged or tracked)"]
        w_lines += [_fmt_watch(i, w) for i, w in enumerate(run.watch, 1)]
        w_lines.append("<i>Act only if the trigger happens on a later close. If it does not, ignore it.</i>")
        blocks.append("\n\n".join(w_lines))
    if run.suppressed:
        blocks.append(f"{run.suppressed} setup(s) were held back by the market filter or quality score.")
    why = []
    for style in (() if hc_only else ("SWING", "SHORT", "MID", "LONG")):
        n = sum(1 for s in run.signals if s.style == style)
        cap = cfg.max_signals.get(style, 3)
        if n < cap:
            t = _why_block(style, (run.funnel or {}).get(style), n, cap)
            if t:
                why.append(t)
    if why:
        blocks.append("<b>Why fewer than 3 per type</b> (rules applied in order)\n" + "\n".join(why))

    if run.headlines.get("items"):
        hl = run.headlines
        lines = [f"📰 <b>Market headlines</b> (keyword tone: {esc(hl['tone'])})"]
        lines += [f"• {esc(i['title'][:120])}" for i in hl["items"][:5]]
        if hl.get("flags"):
            lines.append(f"⚠️ Risk words in headlines: {esc(', '.join(hl['flags']))}")
        blocks.append("\n".join(lines))

    blocks.append(_stats_block(run.stats, cfg))
    blocks.append(DISCLAIMER)
    return _chunk(blocks)


def build_morning_messages(run: MorningRun, cfg: Config) -> list:
    blocks = [f"🌅 <b>Morning brief</b> - last close {_date(run.data_date)}\n\n{_regime_line(run.regime)}"]
    for w in run.warnings:
        blocks.append(f"ℹ️ {esc(w)}")

    if run.cues:
        lines = ["🌍 <b>Global cues</b> (last close vs previous)"]
        for label, last, chg in run.cues:
            lines.append(f"{esc(label)}: {last:,.2f} ({chg:+.2f}%)")
        blocks.append("\n".join(lines))

    if run.pending:
        lines = ["🎯 <b>Entries to consider at today's open</b> (from last evening)"]
        for r in run.pending:
            lines.append(
                f"<b>{esc(r['symbol'])}</b> ({esc(r['style'])}) · entry ≈ {inr(r['entry'])} · "
                f"skip if open &gt; {inr(r['chase_limit'])} · stop {inr(r['stop'])} · target {inr(r['target'])}"
            )
        lines.append("<i>If it opens above the skip level, or already below the stop, pass: the trade is not valid anymore.</i>")
        blocks.append("\n".join(lines))
    else:
        blocks.append("🎯 No pending entries from last evening.")

    if run.open_rows:
        lines = ["📌 <b>Open signals</b> (as of last close)"]
        for r in run.open_rows:
            lines.append(
                f"<b>{esc(r['symbol'])}</b> ({esc(r['style'])}) · filled {inr(r['fill_price'])} · now {inr(r['last'])} "
                f"({r['pnl_pct']:+.1f}%) · stop {inr(r['stop'])} ({r['to_stop_pct']:+.1f}%) · "
                f"target {inr(r['target'])} ({r['to_target_pct']:+.1f}%) · day {r['day']}/{r['max_hold']}"
            )
        blocks.append("\n".join(lines))

    if run.headlines.get("items"):
        hl = run.headlines
        lines = [f"📰 <b>Headlines</b> (keyword tone: {esc(hl['tone'])})"]
        lines += [f"• {esc(i['title'][:120])}" for i in hl["items"][:6]]
        if hl.get("flags"):
            lines.append(f"⚠️ Risk words in headlines: {esc(', '.join(hl['flags']))}")
        blocks.append("\n".join(lines))

    blocks.append(_stats_block(run.stats, cfg))
    blocks.append(DISCLAIMER)
    return _chunk(blocks)
