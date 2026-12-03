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
    news_events: list = field(default_factory=list)   # split / bonus / record-date words found in headlines
    headlines: list = field(default_factory=list)
    sector: str = ""
    also: list = field(default_factory=list)          # other styles this stock also qualifies for
    feat: dict = field(default_factory=dict)          # why it fired (logged for later analysis)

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
    sector_of: dict = field(default_factory=dict)      # symbol -> sector name
    sector_rank: dict = field(default_factory=dict)    # sector -> 0..100 composite strength (1w/1m/3m/6m)
    sector_ret63: dict = field(default_factory=dict)   # sector -> median 3-month return of its stocks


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


def _build(sym, name, style, setup, d, entry, stop, target, rs, vol_ratio, reasons, cfg, ctx=None) -> Optional[Signal]:
    entry, stop, target = tick(entry), tick(stop), tick(target)
    if not (0 < stop < entry < target):
        return None
    rr = (target - entry) / (entry - stop)
    if rr < cfg.min_rr:
        return None
    last = d.iloc[-1]
    atr = float(last["atr"])
    sig = Signal(
        symbol=sym, name=name, style=style, setup=setup,
        issue_date=d.index[-1].date().isoformat(),
        entry=entry, stop=stop, target=target,
        chase_limit=tick(entry + 0.5 * atr),
        max_hold=cfg.max_hold[style],
        score=_score(rs, vol_ratio, rr),
        reasons=reasons,
    )
    sig.feat = {"rs_rank": round(float(rs), 1), "vol_ratio": round(float(vol_ratio), 2),
                "rsi": round(float(last["rsi"]), 1), "atr_pct": round(atr / float(last["Close"]) * 100.0, 2)}
    for col, nd in (("adx", 1), ("acc20", 3), ("bbw_ratio", 2), ("obv_trend", 3), ("bear_div", 0), ("ret63", 4)):
        v = last.get(col) if hasattr(last, "get") else None
        if v is not None and pd.notna(v):
            sig.feat[col] = round(float(v), nd)
    if ctx is not None:
        sig.feat["regime"] = ctx.regime.get("state", "")
        sig.feat["regime_level"] = ctx.regime.get("level", "")
        b = ctx.regime.get("breadth")
        sig.feat["breadth_pct"] = round(b["pct50"], 1) if b else None
    return sig


# ------------------------------------------------------------------ regime
def classify_regime(close: float, e50: float, e200: float, pct50: Optional[float] = None,
                    min_pct50: float = 35.0) -> str:
    """Nifty trend gate (BULL / NEUTRAL / BEAR), with BULL downgraded to NEUTRAL when breadth is weak."""
    if close > e50 and e50 > e200:
        state = "BULL"
    elif close > e200:
        state = "NEUTRAL"
    else:
        state = "BEAR"
    if state == "BULL" and pct50 is not None and pct50 < min_pct50:
        state = "NEUTRAL"
    return state


LEVELS = ("STRONG_BULL", "BULL", "SIDEWAYS", "BEAR", "STRONG_BEAR")
LEVEL_TO_STATE = {"STRONG_BULL": "BULL", "BULL": "BULL", "SIDEWAYS": "NEUTRAL", "BEAR": "BEAR", "STRONG_BEAR": "BEAR"}
_STATE_ORDER = {"BULL": 2, "NEUTRAL": 1, "BEAR": 0}


def regime_level(close: float, e50: float, e200: float, pct50: Optional[float] = None,
                 vix: Optional[float] = None, vix_high: float = 22.0) -> tuple:
    """Five-level market condition from a transparent points score (no fitted weights):
    Nifty trend -2..+2, breadth -2..+1, India VIX -1..0. Returns (level, score)."""
    t = int(close > e50) + int(e50 > e200) + int(close > e200)
    score = {3: 2, 2: 1, 1: -1, 0: -2}[t]
    if pct50 is not None:
        score += 1 if pct50 >= 60 else (-2 if pct50 < 25 else (-1 if pct50 < 40 else 0))
    if vix is not None and vix > vix_high:
        score -= 1
    level = ("STRONG_BULL" if score >= 3 else "BULL" if score >= 1 else "SIDEWAYS" if score > -1
             else "BEAR" if score > -3 else "STRONG_BEAR")
    return level, score


def regime_state(close: float, e50: float, e200: float, pct50: Optional[float] = None, vix: Optional[float] = None,
                 min_pct50: float = 35.0, vix_high: float = 22.0) -> tuple:
    """(state, level, score). The filter state is the MORE CAUTIOUS of the trend gate and the five-level reading,
    so adding VIX / breadth can only make the filter stricter, never looser. Used live and in the backtest."""
    gate = classify_regime(close, e50, e200, pct50, min_pct50)
    level, score = regime_level(close, e50, e200, pct50, vix, vix_high)
    other = LEVEL_TO_STATE[level]
    state = gate if _STATE_ORDER[gate] <= _STATE_ORDER[other] else other
    return state, level, score


MIN_BREADTH_N = 30   # fewer stocks than this is not a meaningful market-breadth reading


def compute_breadth(ready: dict) -> Optional[dict]:
    """Share of stocks above their 50/200-EMA, new 52-week highs vs lows, and advancers vs decliners today."""
    n = a50 = a200 = highs = lows = adv = dec = 0
    for d in ready.values():
        r = d.iloc[-1]
        if pd.isna(r["ema50"]) or pd.isna(r["ema200"]):
            continue
        n += 1
        a50 += int(r["Close"] > r["ema50"])
        a200 += int(r["Close"] > r["ema200"])
        highs += int(pd.notna(r["high252"]) and r["High"] >= r["high252"])
        lows += int(pd.notna(r["low252"]) and r["Low"] <= r["low252"])
        if len(d) > 1:
            prev = float(d["Close"].iloc[-2])
            adv += int(r["Close"] > prev)
            dec += int(r["Close"] < prev)
    if n < MIN_BREADTH_N:
        return None
    return {"pct50": a50 / n * 100.0, "pct200": a200 / n * 100.0, "highs": highs, "lows": lows, "n": n,
            "adv": adv, "dec": dec}


def market_regime(bench: pd.DataFrame | None, breadth: Optional[dict] = None, min_pct50: float = 35.0,
                  vix: Optional[float] = None, vix_high: float = 22.0) -> dict:
    if bench is None or len(bench) < 210:
        return {"state": "UNKNOWN", "level": "UNKNOWN", "close": None, "ema50": None, "ema200": None,
                "breadth": breadth, "vix": vix}
    c = bench["Close"]
    e50, e200, last = float(ind.ema(c, 50).iloc[-1]), float(ind.ema(c, 200).iloc[-1]), float(c.iloc[-1])
    state, level, score = regime_state(last, e50, e200, breadth["pct50"] if breadth else None, vix, min_pct50, vix_high)
    return {"state": state, "level": level, "score": score, "close": last, "ema50": e50, "ema200": e200,
            "breadth": breadth, "vix": vix}


def risk_multiplier(regime: dict, cfg: Config, style: str) -> float:
    """Position-risk multiplier: halved in a NEUTRAL/unknown market for tactical styles, cut further when VIX is extreme."""
    if style == "LONG":
        return 1.0
    f = cfg.neutral_regime_risk_factor if regime.get("state") in ("NEUTRAL", "UNKNOWN") else 1.0
    vix = regime.get("vix")
    if vix is not None and vix > cfg.vix_extreme:
        f *= cfg.vix_risk_factor
    return f


# ------------------------------------------------------------------ sectors
SECTOR_WEIGHTS = {5: 0.15, 21: 0.25, 63: 0.35, 126: 0.25}   # 1 week, 1 month, 3 months, 6 months


def sector_strength(rets: dict, sectors: dict, min_stocks: int = 3):
    """rets = {window_days: DataFrame(dates x symbols of returns)}. Returns (composite, median_ret63), both
    DataFrames (dates x sectors), or (None, None) when there are too few sectors to rank.
    Composite = weighted average of each sector's percentile rank on the four windows (median return of its stocks)."""
    base = rets[63]
    sec = pd.Series({c: sectors.get(c) for c in base.columns}).dropna()
    sec = sec[sec.astype(str) != ""]
    counts = sec.value_counts()
    keep = counts[counts >= min_stocks].index
    sec = sec[sec.isin(keep)]
    if len(keep) < 4:
        return None, None
    composite, med63 = None, None
    for w, wt in SECTOR_WEIGHTS.items():
        g = rets[w][sec.index].T.groupby(sec.values).median().T
        part = wt * g.rank(axis=1, pct=True) * 100.0
        composite = part if composite is None else composite + part
        if w == 63:
            med63 = g
    return composite, med63


def sector_ok(sig, ctx: "Context", cfg: Config) -> bool:
    """Tactical ideas must sit in a sector that is not among the weakest, and the stock must beat its sector's
    median 3-month return. Unknown sectors pass (no information, no filter)."""
    if not cfg.use_extra_filters or sig.style == "LONG":
        return True
    sec = ctx.sector_of.get(sig.symbol)
    if not sec or sec not in ctx.sector_rank or pd.isna(ctx.sector_rank[sec]):
        return True
    rank = float(ctx.sector_rank[sec])
    sig.feat["sector_rank"] = round(rank, 1)
    med, r63 = ctx.sector_ret63.get(sec), sig.feat.get("ret63")
    beats = None
    if med is not None and not pd.isna(med) and r63 is not None:
        beats = r63 >= float(med)
        sig.feat["beats_sector"] = 1.0 if beats else 0.0
    if rank < cfg.min_sector_rank:
        return False
    if cfg.require_beat_sector and beats is False:
        return False
    return True


def sector_summary(ctx: "Context", top: int = 3) -> dict:
    items = sorted(((k, v) for k, v in ctx.sector_rank.items() if not pd.isna(v)), key=lambda kv: kv[1], reverse=True)
    if len(items) < 6:
        return {}
    return {"leading": items[:top], "weakening": list(reversed(items[-top:]))}


def regime_blocks(style: str, score: float, state: str, cfg: Config) -> bool:
    """True if the market filter switches this signal off. One rule, used live and in the backtest."""
    if style == "LONG":
        return False
    if state == "BEAR":
        return True
    if state in ("NEUTRAL", "UNKNOWN"):
        if score < cfg.neutral_min_score:
            return True
        if style == "SHORT" and cfg.short_only_in_bull:
            return True
    return False


def apply_regime(signals: list, regime: dict, cfg: Config) -> tuple[list, int]:
    """Market filter: BEAR switches off SWING/SHORT/MID; NEUTRAL keeps only high-score ones (and no SHORT)."""
    kept, dropped = [], 0
    for s in signals:
        if regime_blocks(s.style, s.score, regime["state"], cfg):
            dropped += 1
        else:
            kept.append(s)
    return kept, dropped


def _cap_target(d: pd.DataFrame, entry: float, target: float, atr: float, cfg: Config):
    """Swing targets stop just under the nearest overhead swing high (supply). If that leaves less than min_rr of room
    the signal is rejected later by _build. Returns (target, resistance or None)."""
    if not cfg.use_extra_filters:
        return target, None
    res = ind.nearest_resistance(d, entry)
    if res is not None and res - 0.1 * atr < target:
        target = res - 0.1 * atr
    return target, res


def _note_room(sig: Optional[Signal], res: Optional[float]) -> Optional[Signal]:
    if sig is not None and res is not None and sig.risk > 0:
        sig.feat["room_r"] = round((res - sig.entry) / sig.risk, 2)
    return sig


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
    if cfg.use_extra_filters:
        if pd.notna(r["bbw_min10"]) and r["bbw_min10"] > cfg.squeeze_max_ratio:   # no prior base / coil
            return None
        if ind.failed_breakouts(d) > cfg.max_failed_breakouts:                     # same level failed recently
            return None

    entry, atr = r["Close"], r["atr"]
    stop = entry - cfg.swing_stop_atr * atr
    target = entry + cfg.swing_target_atr * atr
    reasons = [
        f"Closed above the 20-day high on {vol_ratio:.1f}x average volume",
        f"Uptrend intact (above 50-EMA, 50-EMA above 200-EMA); RSI {r['rsi']:.0f}",
    ]
    target, res = _cap_target(d, entry, target, atr, cfg)
    sig = _build(sym, name, "SWING", "20-day breakout", d, entry, stop, target,
                 ctx.rs_rank.get(sym, 50.0), vol_ratio, reasons, cfg, ctx)
    return _note_room(sig, res)


def swing_pullback(sym, name, d, w, ctx: Context, cfg: Config) -> Optional[Signal]:
    if not cfg.enable_pullback or len(d) < cfg.min_bars:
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
    if cfg.use_extra_filters and pd.notna(r["adx"]) and r["adx"] < cfg.min_adx_trend:   # no real trend: a dip, not a pullback
        return None
    reasons = [
        "Pullback to the rising 20-EMA inside a confirmed uptrend, then a bullish reversal candle",
        f"RSI {r['rsi']:.0f} and turning up; recent high {resistance:,.2f} gives room",
    ]
    # the pullback target is the classic 2R; the nearest overhead swing high is logged (room_r) rather than enforced,
    # because a pullback by definition sits under the recent high and capping at it would remove almost every one
    res = ind.nearest_resistance(d, entry) if cfg.use_extra_filters else None
    sig = _build(sym, name, "SWING", "Pullback to 20-EMA", d, entry, stop, entry + cfg.pullback_target_r * risk,
                 ctx.rs_rank.get(sym, 50.0), r["Volume"] / r["vol_avg20"], reasons, cfg, ctx)
    return _note_room(sig, res)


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
    if cfg.use_extra_filters and pd.notna(r["adx"]) and r["adx"] < cfg.min_adx_trend:
        return None

    entry, atr = r["Close"], r["atr"]
    stop = min(max(entry - 3.0 * atr, r["ema50"] - 0.5 * atr), entry - 1.5 * atr)
    risk = entry - stop
    reasons = [
        f"Relative-strength leader: top {100 - rs:.0f}% of the universe; 3-month return "
        f"{r['ret63'] * 100:+.0f}% vs Nifty {ctx.bench_ret63 * 100:+.0f}%",
        f"Within {(1 - r['Close'] / r['high252']) * 100:.0f}% of the 52-week high; above 50/100/200-EMA; RSI {r['rsi']:.0f}",
    ]
    return _build(sym, name, "SHORT", "Momentum leader", d, entry, stop, entry + cfg.short_target_r * risk,
                  rs, r["Volume"] / r["vol_avg20"], reasons, cfg, ctx)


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
    return _build(sym, name, "MID", "Weekly breakout (Stage 2)", d, c, c - risk, c + cfg.mid_target_r * risk,
                  ctx.rs_rank.get(sym, 50.0), r["Volume"] / r["vol_avg20"], reasons, cfg, ctx)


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


def scan_universe(prices: dict, names: dict, bench, regime: dict, cfg: Config, sectors: Optional[dict] = None,
                  vix: Optional[float] = None):
    """Returns (signals, long_term_candidates, context, n_scanned)."""
    ready = {}
    for sym, df in prices.items():
        if len(df) < cfg.min_bars:
            continue
        try:
            ready[sym] = ind.add_indicators(df)
        except Exception as exc:
            print(f"[scan] indicators failed for {sym}: {exc}")

    breadth = compute_breadth(ready)
    if bench is not None and len(bench) >= 210:
        regime = market_regime(bench, breadth, cfg.breadth_min_pct50, vix, cfg.vix_high)
    else:
        regime = dict(regime, breadth=breadth, vix=vix)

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
    if sectors:
        ctx.sector_of = {s_: sectors[s_] for s_ in ready if sectors.get(s_)}
        rets = {w: pd.DataFrame({s_: [float(d["Close"].iloc[-1] / d["Close"].iloc[-1 - w] - 1.0)]
                                 for s_, d in ready.items() if len(d) > w}) for w in SECTOR_WEIGHTS}
        comp, med63 = sector_strength(rets, ctx.sector_of, cfg.sector_min_stocks)
        if comp is not None:
            ctx.sector_rank = comp.iloc[-1].dropna().to_dict()
            ctx.sector_ret63 = med63.iloc[-1].dropna().to_dict()
            up = [v for v in ctx.sector_ret63.values() if v > 0]
            regime["sector_breadth"] = len(up) / max(1, len(ctx.sector_ret63)) * 100.0
            regime["sectors"] = sector_summary(ctx)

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


TACTICAL = ("SWING", "SHORT", "MID")


def pick_top(signals: list, cfg: Config, sectors: Optional[dict] = None) -> list:
    """Choose what to send.

    1. Best setup per (symbol, style).
    2. One tactical idea per stock (SWING/SHORT/MID share the same entry, so counting them twice would double
       the exposure and the track record): the highest score wins, the others are listed in `also`.
    3. Caps: per style, total tactical, and per sector (LONG has its own sector cap).
    """
    sectors = sectors or {}
    best: dict = {}
    for s in signals:
        key = (s.symbol, s.style)
        if key not in best or s.score > best[key].score:
            best[key] = s
    styles_of: dict = {}
    for s in best.values():
        styles_of.setdefault(s.symbol, set()).add(s.style)

    tactical = sorted((s for s in best.values() if s.style in TACTICAL), key=lambda x: x.score, reverse=True)
    longs = sorted((s for s in best.values() if s.style == "LONG"), key=lambda x: x.score, reverse=True)

    out, per_style, per_sector, seen = [], {}, {}, set()
    for s in tactical:
        sector = sectors.get(s.symbol, "")
        if s.symbol in seen:
            continue
        if len([o for o in out if o.style in TACTICAL]) >= cfg.max_tactical_total:
            break
        if per_style.get(s.style, 0) >= cfg.max_signals.get(s.style, 3):
            continue
        if sector and per_sector.get(("T", sector), 0) >= cfg.max_per_sector:
            continue
        seen.add(s.symbol)
        per_style[s.style] = per_style.get(s.style, 0) + 1
        if sector:
            per_sector[("T", sector)] = per_sector.get(("T", sector), 0) + 1
        s.sector = sector
        out.append(s)
    for s in longs:
        sector = sectors.get(s.symbol, "")
        if per_style.get("LONG", 0) >= cfg.max_signals.get("LONG", 3):
            break
        if sector and per_sector.get(("L", sector), 0) >= cfg.max_per_sector:
            continue
        per_style["LONG"] = per_style.get("LONG", 0) + 1
        if sector:
            per_sector[("L", sector)] = per_sector.get(("L", sector), 0) + 1
        s.sector = sector
        out.append(s)
    for s in out:
        s.also = sorted(styles_of.get(s.symbol, set()) - {s.style})
    return out
