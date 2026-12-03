"""Builds the Telegram messages (HTML) for the evening scan and the morning brief."""
from __future__ import annotations

import html
from dataclasses import dataclass, field
from datetime import datetime

from .config import Config

STYLE_META = {
    "SWING": ("🟢", "SWING", "hold ~3-15 sessions"),
    "SHORT": ("🔵", "SHORT TERM", "hold ~2-8 weeks"),
    "MID": ("🟣", "MID TERM", "hold ~2-6 months, trail the stop"),
    "LONG": ("🟠", "LONG TERM", "hold 1-2+ years, buy in tranches"),
}

REGIME_TEXT = {
    "BULL": "🟢 <b>Market filter: BULLISH</b> - Nifty above its 50 and 200 EMA. All setups active.",
    "NEUTRAL": "🟡 <b>Market filter: NEUTRAL</b> - Nifty above the 200 EMA but below the 50 EMA. "
               "Only top-score swing/short/mid setups shown; position size halved.",
    "BEAR": "🔴 <b>Market filter: BEARISH</b> - Nifty below its 200 EMA. Swing/short/mid setups are switched off; "
            "only long-term ideas shown.",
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


def _regime_line(regime: dict) -> str:
    line = REGIME_TEXT.get(regime["state"], REGIME_TEXT["UNKNOWN"])
    if regime.get("level") in LEVEL_TEXT:
        line += f"\nMarket condition: <b>{LEVEL_TEXT[regime['level']]}</b> (Nifty trend + breadth + India VIX)"
    if regime.get("close"):
        line += f"\nNifty {regime['close']:,.0f} · 50-EMA {regime['ema50']:,.0f} · 200-EMA {regime['ema200']:,.0f}"
    b = regime.get("breadth")
    if b:
        line += (f"\nBreadth: {b['pct50']:.0f}% of stocks above their 50-EMA, {b['pct200']:.0f}% above their 200-EMA · "
                 f"{b['highs']} new 52-week highs vs {b['lows']} lows")
        if b.get("adv") is not None and (b["adv"] + b["dec"]) > 0:
            line += f"\nAdvancers/decliners today: {b['adv']}/{b['dec']}"
        if regime["state"] == "NEUTRAL" and regime.get("close") and regime["close"] > regime["ema50"] > regime["ema200"]:
            line += "\n⚠️ Nifty looks strong but breadth is weak, so the filter is held at NEUTRAL."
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


def build_scan_messages(run: ScanRun, cfg: Config) -> list:
    state = run.regime["state"]
    blocks = [
        f"📊 <b>Evening scan</b> - data as of {_date(run.data_date)} close\n"
        f"Scanned {run.n_scanned} of {run.n_universe} stocks ({esc(run.universe_source)})\n\n{_regime_line(run.regime)}"
    ]
    for w in run.warnings:
        blocks.append(f"ℹ️ {esc(w)}")

    if run.signals:
        for style, (icon, label, hold) in STYLE_META.items():
            sigs = sorted((s for s in run.signals if s.style == style), key=lambda x: x.score, reverse=True)
            if not sigs:
                continue
            body = "\n\n".join(_fmt_signal(i, s, cfg, state, run.regime.get('vix')) for i, s in enumerate(sigs, 1))
            blocks.append(f"{icon} <b>{label}</b> ({hold})\n\n{body}")
    else:
        blocks.append("No setups passed the filters today. That is normal: most days have very few, "
                      "and no trade is a valid position.")
    if run.suppressed:
        blocks.append(f"{run.suppressed} setup(s) were held back by the market filter or quality score.")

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
