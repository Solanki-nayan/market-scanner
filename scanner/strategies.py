"""Rule-based setups for every holding period. Long-only, daily candles, no predictions:
each rule either fires or it does not, and every signal carries an entry, stop and target.

SWING  (days to ~3 weeks)  : 20-day breakout on volume; pullback to the 20-EMA in an uptrend
SHORT  (weeks)             : relative-strength momentum leader near its 52-week high
MID    (months)            : weekly Stage-2 trend + fresh 10-week breakout
LONG   (years)             : rising 200-DMA trend filter + fundamentals score (see fundamentals.py)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import pandas as pd

from . import indicators as ind
from .config import Config

TICK = 0.05


def tick(x: float) -> float:
    return round(round(x / TICK) * TICK, 2)


@dataclass
class Signal:
    symbol: str
    name: str
    style: str
    setup: str
    issue_date: str
    entry: float
    stop: float
    target: float
    chase_limit: float
    max_hold: int
    score: float
    reasons: list = field(default_factory=list)
    news_tag: str = ""
    news_flags: list = field(default_factory=list)
    headlines: list = field(default_factory=list)

    @property
    def risk(self) -> float:
        return self.entry - self.stop

    @property
    def rr(self) -> float:
        return (self.target - self.entry) / self.risk if self.risk > 0 else 0.0


@dataclass
class Context:
    regime: dict
    bench_ret63: float
    bench_ret126: float
    rs_rank: dict  # symbol -> 0..100 percentile of blended 3m/6m return


# ----------------------------------------------------------------- helpers
BASE_COLS = ["Close", "ema20", "ema50", "ema200", "sma200", "rsi", "atr", "vol_avg20", "turnover20"]


def _basic_ok(r: pd.Series, cfg: Config) -> bool:
    if any(pd.isna(r[c]) for c in BASE_COLS):
        return False
    if r["Close"] < cfg.min_price:
        return False
    if r["turnover20"] < cfg.min_turnover_cr * 1e7:
        return False
    if r["atr"] / r["Close"] * 100.0 > cfg.max_atr_pct:
        return False
    return True


def _score(rs_rank: float, vol_ratio: float, rr: float) -> float:
    """0-100 ranking aid (NOT a probability): base 40 + relative strength + volume + reward:risk."""
    return round(min(100.0, 40.0 + 0.25 * rs_rank + 5.0 * min(max(vol_ratio, 0.0), 3.0) + 20.0 * min(rr, 3.0) / 3.0), 1)


def _build(sym, name, style, setup, d, entry, stop, target, rs, vol_ratio, reasons, cfg) -> Optional[Signal]:
    entry, stop, target = tick(entry), tick(stop), tick(target)
    if not (0 < stop < entry < target):
        return None
    rr = (target - entry) / (entry - stop)
    if rr < cfg.min_rr:
        return None
    atr = float(d["atr"].iloc[-1])
    return Signal(
        symbol=sym, name=name, style=style, setup=setup,
        issue_date=d.index[-1].date().isoformat(),
        entry=entry, stop=stop, target=target,
        chase_limit=tick(entry + 0.5 * atr),
        max_hold=cfg.max_hold[style],
        score=_score(rs, vol_ratio, rr),
        reasons=reasons,
    )


# ------------------------------------------------------------------ regime
def market_regime(bench: pd.DataFrame | None) -> dict:
    if bench is None or len(bench) < 210:
        return {"state": "UNKNOWN", "close": None, "ema50": None, "ema200": None}
    c = bench["Close"]
    e50, e200, last = float(ind.ema(c, 50).iloc[-1]), float(ind.ema(c, 200).iloc[-1]), float(c.iloc[-1])
    if last > e50 and e50 > e200:
        state = "BULL"
    elif last > e200:
        state = "NEUTRAL"
    else:
        state = "BEAR"
    return {"state": state, "close": last, "ema50": e50, "ema200": e200}


def apply_regime(signals: list, regime: dict, cfg: Config) -> tuple[list, int]:
    """Market filter: BEAR switches off SWING/SHORT/MID; NEUTRAL keeps only high-score ones."""
    state, kept, dropped = regime["state"], [], 0
    for s in signals:
        if s.style == "LONG":
            kept.append(s)
        elif state == "BEAR":
            dropped += 1
        elif state in ("NEUTRAL", "UNKNOWN") and s.score < cfg.neutral_min_score:
            dropped += 1
        else:
            kept.append(s)
    return kept, dropped


# ------------------------------------------------------------------- SWING
def swing_breakout(sym, name, d, w, ctx: Context, cfg: Config) -> Optional[Signal]:
    if len(d) < cfg.min_bars:
        return None
    r, p = d.iloc[-1], d.iloc[-2]
    if not _basic_ok(r, cfg) or pd.isna(r["hh20_prev"]) or pd.isna(p["hh20_prev"]) or r["vol_avg20"] <= 0:
        return None
    rng = r["High"] - r["Low"]
    close_pos = (r["Close"] - r["Low"]) / rng if rng > 0 else 0.0
    vol_ratio = r["Volume"] / r["vol_avg20"]

    fresh = r["Close"] > r["hh20_prev"] and p["Close"] <= p["hh20_prev"]
    if not (fresh and r["Close"] > r["ema50"] > r["ema200"]):
        return None
    if vol_ratio < 1.5 or close_pos < 0.7 or not (55 <= r["rsi"] <= 78):
        return None
    if r["Close"] - r["hh20_prev"] > 1.0 * r["atr"]:  # already stretched: do not chase
        return None

    entry, atr = r["Close"], r["atr"]
    reasons = [
        f"Closed above the 20-day high on {vol_ratio:.1f}x average volume",
        f"Uptrend intact (above 50-EMA, 50-EMA above 200-EMA); RSI {r['rsi']:.0f}",
    ]
    return _build(sym, name, "SWING", "20-day breakout", d, entry, entry - 1.5 * atr, entry + 3.0 * atr,
                  ctx.rs_rank.get(sym, 50.0), vol_ratio, reasons, cfg)


def swing_pullback(sym, name, d, w, ctx: Context, cfg: Config) -> Optional[Signal]:
    if len(d) < cfg.min_bars:
        return None
    r, p = d.iloc[-1], d.iloc[-2]
    if not _basic_ok(r, cfg) or pd.isna(r["sma200_slope"]) or pd.isna(p["rsi"]) or r["vol_avg20"] <= 0:
        return None
    if not (r["ema20"] > r["ema50"] > r["ema200"] and r["Close"] > r["ema50"] and r["sma200_slope"] > 0):
        return None
    low3 = float(d["Low"].iloc[-3:].min())
    if not (low3 <= r["ema20"] * 1.01 and low3 >= r["ema50"] - 0.5 * r["atr"]):
        return None
    if not (r["Close"] > r["Open"] and r["Close"] > p["Close"] and r["rsi"] > p["rsi"] and 40 <= r["rsi"] <= 60):
        return None

    entry, atr = r["Close"], r["atr"]
    swing_low = float(d["Low"].iloc[-5:].min())
    stop = swing_low - 0.25 * atr
    risk = entry - stop
    if not (0.8 * atr <= risk <= 3.0 * atr) or risk / entry > 0.08:
        return None
    resistance = float(d["High"].iloc[-21:-1].max())
    if resistance - entry < 1.0 * risk:  # not enough room back to the recent high
        return None
    reasons = [
        "Pullback to the rising 20-EMA inside a confirmed uptrend, then a bullish reversal candle",
        f"RSI {r['rsi']:.0f} and turning up; recent high {resistance:,.2f} gives room",
    ]
    return _build(sym, name, "SWING", "Pullback to 20-EMA", d, entry, stop, entry + 2.0 * risk,
                  ctx.rs_rank.get(sym, 50.0), r["Volume"] / r["vol_avg20"], reasons, cfg)


# ------------------------------------------------------------------- SHORT
def short_term_momentum(sym, name, d, w, ctx: Context, cfg: Config) -> Optional[Signal]:
    if len(d) < cfg.min_bars:
        return None
    r = d.iloc[-1]
    if not _basic_ok(r, cfg) or any(pd.isna(r[c]) for c in ("ema100", "high252", "ret63")):
        return None
    rs = ctx.rs_rank.get(sym, 0.0)
    if rs < 80 or r["ret63"] - ctx.bench_ret63 < 0.05:
        return None
    if not (r["Close"] > r["ema50"] > r["ema100"] and r["Close"] > r["ema200"]):
        return None
    if r["Close"] < 0.90 * r["high252"] or not (55 <= r["rsi"] <= 75):
        return None
    if r["Close"] - r["ema20"] > 2.0 * r["atr"]:  # extended above the 20-EMA: wait
        return None

    entry, atr = r["Close"], r["atr"]
    stop = min(max(entry - 3.0 * atr, r["ema50"] - 0.5 * atr), entry - 1.5 * atr)
    risk = entry - stop
    reasons = [
        f"Relative-strength leader: top {100 - rs:.0f}% of the universe; 3-month return "
        f"{r['ret63'] * 100:+.0f}% vs Nifty {ctx.bench_ret63 * 100:+.0f}%",
        f"Within {(1 - r['Close'] / r['high252']) * 100:.0f}% of the 52-week high; above 50/100/200-EMA; RSI {r['rsi']:.0f}",
    ]
    return _build(sym, name, "SHORT", "Momentum leader", d, entry, stop, entry + 2.5 * risk,
                  rs, r["Volume"] / r["vol_avg20"], reasons, cfg)


# --------------------------------------------------------------------- MID
def mid_term_stage2(sym, name, d, w, ctx: Context, cfg: Config) -> Optional[Signal]:
    if w is None or len(w) < 45 or len(d) < cfg.min_bars:
        return None
    r = d.iloc[-1]
    if not _basic_ok(r, cfg):
        return None
    wr, wp = w.iloc[-1], w.iloc[-2]
    need = ["sma30", "ema10", "rsi", "atr", "hh10_prev", "ll10", "sma30_slope"]
    if any(pd.isna(wr[c]) for c in need) or pd.isna(wp["hh10_prev"]):
        return None
    c = float(r["Close"])
    if not (c > wr["sma30"] and wr["sma30_slope"] > 0 and wr["ema10"] > wr["sma30"]):
        return None
    if not (50 <= wr["rsi"] <= 75):
        return None
    if pd.isna(r["ret126"]) or r["ret126"] <= ctx.bench_ret126 or pd.isna(r["high252"]) or c < 0.85 * r["high252"]:
        return None
    if not (c > wr["hh10_prev"] and wp["Close"] <= wp["hh10_prev"]):  # fresh 10-week breakout only
        return None

    risk = max(c - (max(wr["ll10"], wr["sma30"]) - 0.5 * wr["atr"]), wr["atr"])
    if risk / c > 0.15:  # stop would be too far away to be a sensible trade
        return None
    reasons = [
        "Weekly Stage-2 trend: price above a rising 30-week average, 10-week EMA above it",
        f"Fresh break above the 10-week high; 6-month return {r['ret126'] * 100:+.0f}% vs Nifty "
        f"{ctx.bench_ret126 * 100:+.0f}%; weekly RSI {wr['rsi']:.0f}",
        "Trail the stop under the 10-week low as it rises",
    ]
    return _build(sym, name, "MID", "Weekly breakout (Stage 2)", d, c, c - risk, c + 2.5 * risk,
                  ctx.rs_rank.get(sym, 50.0), r["Volume"] / r["vol_avg20"], reasons, cfg)


# -------------------------------------------------------------------- LONG
def long_term_candidate(sym, name, d, ctx: Context, cfg: Config) -> Optional[dict]:
    """Trend/health filter only; fundamentals are checked afterwards for the best candidates."""
    if len(d) < cfg.min_bars:
        return None
    r = d.iloc[-1]
    if not _basic_ok(r, cfg) or pd.isna(r["sma200_slope"]) or pd.isna(r["high252"]):
        return None
    if not (r["Close"] > r["sma200"] and r["sma200_slope"] > 0):
        return None
    if r["Close"] > 1.35 * r["sma200"]:  # too extended above the long-term average
        return None
    if r["Close"] < 0.70 * r["high252"]:  # deep drawdown: broken, not a quality compounder
        return None
    return {
        "symbol": sym, "name": name, "close": float(r["Close"]), "sma200": float(r["sma200"]),
        "atr": float(r["atr"]), "rs": float(ctx.rs_rank.get(sym, 50.0)),
        "date": d.index[-1].date().isoformat(),
    }


def long_term_signal(cand: dict, fund: Optional[dict], cfg: Config) -> Optional[Signal]:
    if not fund or fund.get("score") is None or fund["score"] < cfg.long_min_fund_score:
        return None
    entry, sma200 = cand["close"], cand["sma200"]
    stop = max(sma200 * 0.93, entry * 0.78)
    risk = entry - stop
    target = entry * (1.0 + max(0.30, 3.0 * risk / entry))
    entry, stop, target = tick(entry), tick(stop), tick(target)
    if not (0 < stop < entry < target):
        return None
    reasons = [
        f"Fundamentals {fund['score']:.0f}/100 ({fund['coverage']} metrics): {fund['summary']}",
        f"Price {(cand['close'] / sma200 - 1) * 100:.0f}% above a rising 200-DMA",
        "Build the position in 2-3 tranches (e.g. now and on dips toward the 50-DMA); review quarterly",
    ]
    return Signal(
        symbol=cand["symbol"], name=cand["name"], style="LONG", setup="Quality + long-term uptrend",
        issue_date=cand["date"], entry=entry, stop=stop, target=target,
        chase_limit=tick(entry + 0.5 * cand["atr"]), max_hold=cfg.max_hold["LONG"],
        score=round(min(100.0, 0.6 * fund["score"] + 0.4 * cand["rs"]), 1), reasons=reasons,
    )


# ------------------------------------------------------------------ driver
SIGNAL_FUNCS = (swing_breakout, swing_pullback, short_term_momentum, mid_term_stage2)


def scan_universe(prices: dict, names: dict, bench, regime: dict, cfg: Config):
    """Returns (signals, long_term_candidates, context, n_scanned)."""
    ready = {}
    for sym, df in prices.items():
        if len(df) < cfg.min_bars:
            continue
        try:
            ready[sym] = ind.add_indicators(df)
        except Exception as exc:
            print(f"[scan] indicators failed for {sym}: {exc}")

    blend = {}
    for sym, d in ready.items():
        a, b = d["ret63"].iloc[-1], d["ret126"].iloc[-1]
        if pd.notna(a) and pd.notna(b):
            blend[sym] = 0.5 * float(a) + 0.5 * float(b)
    ranks = (pd.Series(blend).rank(pct=True) * 100.0).to_dict() if blend else {}

    b63 = b126 = 0.0
    if bench is not None and len(bench) > 130:
        bc = bench["Close"]
        b63, b126 = float(bc.pct_change(63).iloc[-1]), float(bc.pct_change(126).iloc[-1])
    ctx = Context(regime=regime, bench_ret63=b63, bench_ret126=b126, rs_rank=ranks)

    signals, cands = [], []
    for sym, d in ready.items():
        name = names.get(sym, sym)
        try:
            w = ind.add_weekly_indicators(ind.to_weekly(prices[sym]))
        except Exception:
            w = None
        for fn in SIGNAL_FUNCS:
            try:
                s = fn(sym, name, d, w, ctx, cfg)
            except Exception as exc:
                print(f"[scan] {fn.__name__} failed for {sym}: {exc}")
                continue
            if s:
                signals.append(s)
        try:
            c = long_term_candidate(sym, name, d, ctx, cfg)
        except Exception:
            c = None
        if c:
            cands.append(c)
    return signals, cands, ctx, len(ready)


def pick_top(signals: list, cfg: Config) -> list:
    """Best setup per (symbol, style), then the top-N per style by score."""
    best: dict = {}
    for s in signals:
        key = (s.symbol, s.style)
        if key not in best or s.score > best[key].score:
            best[key] = s
    by_style: dict = {}
    for s in best.values():
        by_style.setdefault(s.style, []).append(s)
    out = []
    for style, lst in by_style.items():
        lst.sort(key=lambda x: x.score, reverse=True)
        out += lst[: cfg.max_signals.get(style, 5)]
    return out
