"""Historical replay of the LIVE rules on free Yahoo data: does each setup have an edge after costs?

    python -m scanner.backtest [--years 2] [--max-stocks N] [--grid] [--send] [--demo]

What it does
- Re-runs the same signal functions (scanner.strategies) on every past session, in order, using only data that
  was available on that session (indicators are causal; relative-strength ranks, breadth and the Nifty regime are
  recomputed per date).
- Replays each signal with the SAME fill / stop / target / trailing / cost rules as the live tracker (tracker.simulate).
- Reports win rate, average R after costs, profit factor and drawdown per setup, by market regime, by half of the
  period (a basic overfitting check), by score bucket, and against a plain "any uptrend stock" baseline.
- --grid repeats the run with different stop/target multiples so you can compare payoff structures.

Honest limits (printed in the report too)
- Survivorship bias: the universe is TODAY's Nifty 500, so delisted / failed stocks are missing. Results are
  flattered; treat them as an upper bound and as a filter for bad ideas, not as proof of a good one.
- LONG (fundamentals) cannot be backtested: Yahoo has no point-in-time fundamentals. MID is evaluated on weekly closes.
- Many signals on the same day are correlated (they share the market); the trade count overstates independence.
"""
from __future__ import annotations

import argparse
import dataclasses
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from . import data, demo, indicators as ind, strategies as S, telegram, zones as zones_mod
from .config import ROOT, Config, REPORTS_DIR
from .tracker import simulate
from .universe import load_universe

OUT_DIR = ROOT / "backtest_out"
STYLE_ORDER = ("SWING", "SHORT", "MID")

VARIANTS = {
    "base": {},
    "tight_targets": dict(swing_target_atr=2.0, pullback_target_r=1.5, short_target_r=2.0, mid_target_r=2.0, min_rr=1.2),
    "wide_targets": dict(swing_target_atr=4.0, pullback_target_r=3.0, short_target_r=3.5, mid_target_r=3.5, min_rr=1.2),
    "tight_stop": dict(swing_stop_atr=1.0, min_rr=1.2),
    "wide_stop": dict(swing_stop_atr=2.0, min_rr=1.2),
    # the same rules WITHOUT the ADX / squeeze / failed-breakout / resistance / sector filters: shows what they add
    "no_extra_filters": dict(use_extra_filters=False),
    # exit ideas: stop moves to the entry price after +1R / +1.5R (compare with base in BOTH halves before adopting)
    "breakeven_1r": dict(breakeven_r=1.0),
    "breakeven_1_5r": dict(breakeven_r=1.5),
    # the rules as they were before the Dec 2026 backtest decisions (pullback on, SHORT allowed in NEUTRAL markets)
    "old_rules": dict(enable_pullback=True, short_only_in_bull=False),
}
FEATURES = ("adx", "acc20", "bbw_ratio", "obv_trend", "room_r", "sector_rank", "ret63")


# ------------------------------------------------------------------ prepare
class Prepared:
    """Everything that does not depend on the exit variant, computed once."""

    def __init__(self, prices: dict, bench: pd.DataFrame, cfg: Config, sectors: dict | None = None):
        self.cfg = cfg
        self.raw = {s: df for s, df in prices.items() if len(df) >= cfg.min_bars}
        self.daily = {s: ind.add_indicators(df) for s, df in self.raw.items()}
        self.weekly = {s: ind.add_weekly_indicators(ind.to_weekly(df)) for s, df in self.raw.items()}
        self.bench = bench
        self.trail = {s: df["Low"].rolling(cfg.trail_lookback).min().shift(1) for s, df in self.raw.items()}

        blend = pd.DataFrame({s: 0.5 * d["ret63"] + 0.5 * d["ret126"] for s, d in self.daily.items()})
        self.rs = blend.rank(axis=1, pct=True) * 100.0
        above = pd.DataFrame({s: (d["Close"] > d["ema50"]).astype(float).where(d["ema50"].notna())
                              for s, d in self.daily.items()})
        count = above.notna().sum(axis=1)
        self.pct50 = (above.mean(axis=1) * 100.0).where(count >= S.MIN_BREADTH_N)

        bc = bench["Close"]
        e50, e200 = ind.ema(bc, 50), ind.ema(bc, 200)
        pct50 = self.pct50.reindex(bc.index)
        states, levels = [], []
        for c_, a_, b_, p_ in zip(bc.to_numpy(), e50.to_numpy(), e200.to_numpy(), pct50.to_numpy()):
            if np.isnan(b_):
                states.append("UNKNOWN")
                levels.append("UNKNOWN")
                continue
            st, lv, _sc = S.regime_state(float(c_), float(a_), float(b_), None if np.isnan(p_) else float(p_),
                                         None, cfg.breadth_min_pct50, cfg.vix_high)   # India VIX history is not used here
            states.append(st)
            levels.append(lv)
        self.regime = pd.Series(states, index=bc.index)
        self.level = pd.Series(levels, index=bc.index)

        self.sector_of, self.sector_comp, self.sector_med63 = {}, None, None
        if sectors:
            self.sector_of = {s_: sectors[s_] for s_ in self.daily if sectors.get(s_)}
            rets = {w: pd.DataFrame({s_: d["Close"].pct_change(w) for s_, d in self.daily.items()})
                    for w in S.SECTOR_WEIGHTS}
            self.sector_comp, self.sector_med63 = S.sector_strength(rets, self.sector_of, cfg.sector_min_stocks)
        self.b63, self.b126 = bc.pct_change(63), bc.pct_change(126)

        idx = bc.index
        nxt_week = pd.Series(idx[1:].isocalendar().week.values, index=idx[:-1])
        cur_week = pd.Series(idx.isocalendar().week.values, index=idx)
        self.week_end = pd.Series(True, index=idx)
        self.week_end.iloc[:-1] = (cur_week.iloc[:-1] != nxt_week).values


def _masks(prep: Prepared, sym: str, cfg: Config) -> dict:
    """Cheap vectorised necessary conditions, each strictly weaker than the matching signal function."""
    d = prep.daily[sym]
    c = d["Close"]
    basic = (c >= cfg.min_price) & (d["turnover20"] >= cfg.min_turnover_cr * 1e7) & \
            ((d["atr"] / c * 100.0) <= cfg.max_atr_pct) & d[S.BASE_COLS].notna().all(axis=1)
    rs = prep.rs[sym].reindex(d.index)
    b126 = prep.b126.reindex(d.index)
    we = prep.week_end.reindex(d.index).fillna(False).astype(bool)
    return {
        "bo": basic & (c > d["hh20_prev"]) & (c.shift(1) <= d["hh20_prev"].shift(1)) & (d["Volume"] >= 1.5 * d["vol_avg20"]),
        "pb": basic & (d["ema20"] > d["ema50"]) & (d["ema50"] > d["ema200"]) & (c > d["ema50"]) & (c > d["Open"]),
        "mom": basic & (rs >= 80) & (c > d["ema50"]) & (d["ema50"] > d["ema100"]) & (c > d["ema200"]) & d["rsi"].between(55, 75),
        "mid": basic & we & (d["ret126"] > b126) & (c >= 0.85 * d["high252"]),
        "base": basic,
    }


FUNCS = {
    "bo": ("SWING", S.swing_breakout),
    "pb": ("SWING", S.swing_pullback),
    "mom": ("SHORT", S.short_term_momentum),
    "mid": ("MID", S.mid_term_stage2),
}


# ------------------------------------------------------------------ collect
def collect(prep: Prepared, cfg: Config, window_days: int | None = None, prefilter: bool = True,
            baseline: bool = True) -> tuple[pd.DataFrame, dict]:
    """Walk through history and return (trades, counters). `prefilter=False` evaluates every function on every
    candidate day (slow; used by the tests to prove the prefilter loses nothing)."""
    bench_idx = prep.bench.index
    last_ok = bench_idx[-2]            # a signal needs at least the next session to fill
    first = bench_idx[0]
    if window_days:
        first = max(first, bench_idx[-1] - pd.Timedelta(days=window_days))
    pos = {t: k for k, t in enumerate(bench_idx)}

    events = []  # (date, order, sym, key, i)
    for sym, d in prep.daily.items():
        masks = _masks(prep, sym, cfg)
        idx = d.index
        valid = (np.arange(len(idx)) >= cfg.min_bars - 1) & (idx >= first) & (idx <= last_ok)
        for key in ("bo", "pb", "mom", "mid"):
            m = (masks["base"] if not prefilter else masks[key]).to_numpy() & valid
            if not prefilter and key == "mid":
                m = m & prep.week_end.reindex(idx).fillna(False).to_numpy().astype(bool)
            for i in np.flatnonzero(m):
                events.append((idx[i], list(FUNCS).index(key), sym, key, int(i)))
    events.sort(key=lambda e: (e[0], e[1], e[2]))

    trades, last_issue, ctx_cache = [], {}, {}
    counters = {"signals": 0, "not_taken": 0, "unfinished": 0, "regime_blocked": 0, "cooldown_blocked": 0,
                "sector_blocked": 0}
    for t, _o, sym, key, i in events:
        state = prep.regime.get(t, "UNKNOWN")
        style, fn = FUNCS[key]
        if t not in ctx_cache:
            ctx_cache[t] = S.Context(
                regime={"state": state, "level": prep.level.get(t, ""), "breadth": None},
                bench_ret63=float(prep.b63.get(t, 0.0) or 0.0), bench_ret126=float(prep.b126.get(t, 0.0) or 0.0),
                rs_rank=prep.rs.loc[t].dropna().to_dict() if t in prep.rs.index else {})
            if prep.sector_comp is not None and t in prep.sector_comp.index:
                ctx_cache[t].sector_of = prep.sector_of
                ctx_cache[t].sector_rank = prep.sector_comp.loc[t].dropna().to_dict()
                ctx_cache[t].sector_ret63 = prep.sector_med63.loc[t].dropna().to_dict()
        d = prep.daily[sym].iloc[: i + 1]
        w = prep.weekly[sym].loc[: t + pd.Timedelta(days=(4 - t.weekday()) % 7)] if key == "mid" else None
        sig = fn(sym, sym, d, w, ctx_cache[t], cfg)
        if sig is None:
            continue
        if S.regime_blocks(style, sig.score, state, cfg):
            counters["regime_blocked"] += 1      # a real signal that the market filter switched off
            continue
        if not S.sector_ok(sig, ctx_cache[t], cfg):
            counters["sector_blocked"] += 1
            continue
        lk = (sym, style)
        if lk in last_issue and (t - last_issue[lk]).days < cfg.cooldown_days[style]:
            counters["cooldown_blocked"] += 1
            continue
        last_issue[lk] = t
        counters["signals"] += 1
        res = _replay(prep, sym, i, sig, cfg)
        if res is None:
            counters["unfinished"] += 1
            continue
        if res == "INVALID":
            counters["not_taken"] += 1
            continue
        trades.append({"date": t, "symbol": sym, "style": style, "setup": sig.setup, "regime": state,
                       "score": sig.score, "rs_rank": sig.feat.get("rs_rank"),
                       **{f: sig.feat.get(f) for f in FEATURES}, **res})

    if baseline:
        for sym, d in prep.daily.items():
            m = (_masks(prep, sym, cfg)["base"] & (d["Close"] > d["ema50"]) & (d["ema50"] > d["ema200"])).to_numpy()
            idx = d.index
            valid = (np.arange(len(idx)) >= cfg.min_bars - 1) & (idx >= first) & (idx <= last_ok)
            for i in np.flatnonzero(m & valid)[::10]:
                t = idx[i]
                if prep.regime.get(t, "UNKNOWN") == "BEAR":
                    continue
                r = d.iloc[i]
                entry, atr = float(r["Close"]), float(r["atr"])
                fake = S.Signal(symbol=sym, name=sym, style="BASELINE", setup="Any uptrend stock (baseline)",
                                issue_date=t.date().isoformat(), entry=S.tick(entry),
                                stop=S.tick(entry - cfg.swing_stop_atr * atr),
                                target=S.tick(entry + cfg.swing_target_atr * atr),
                                chase_limit=S.tick(entry + 0.5 * atr), max_hold=cfg.max_hold["SWING"], score=0.0)
                res = _replay(prep, sym, int(i), fake, cfg)
                if isinstance(res, dict):
                    trades.append({"date": t, "symbol": sym, "style": "BASELINE", "setup": fake.setup,
                                   "regime": prep.regime.get(t, "UNKNOWN"), "score": 0.0, "rs_rank": None, **res})
    df = pd.DataFrame(trades)
    return df, counters


def _replay(prep: Prepared, sym: str, i: int, sig, cfg: Config):
    """-> dict of results, 'INVALID' (open outside the entry window) or None (data ended before it resolved)."""
    raw = prep.raw[sym]
    later = raw.iloc[i + 1: i + 1 + sig.max_hold + 2]
    if later.empty:
        return None
    sd = {"stop": sig.stop, "target": sig.target, "chase_limit": sig.chase_limit, "max_hold": sig.max_hold}
    res = simulate(sd, later, cfg.round_trip_cost_pct, prep.trail[sym] if sig.style == "MID" else None, cfg.breakeven_r)
    status = res.get("status", "")
    if status == "INVALID":
        return "INVALID"
    if not status.startswith("CLOSED"):
        return None
    hold = (pd.Timestamp(res["exit_date"]) - pd.Timestamp(res["fill_date"])).days
    return {"r_net": res["r_net"], "r_gross": res["r_gross"], "exit_reason": res["exit_reason"], "hold_days": hold}


# ------------------------------------------------------------------ analyse
def summarize(df: pd.DataFrame) -> dict:
    if df is None or df.empty:
        return {"n": 0}
    r = df["r_net"].astype(float)
    wins, losses = r[r > 0].sum(), -r[r < 0].sum()
    cum = r.iloc[np.argsort(df["date"].to_numpy(), kind="stable")].cumsum()
    return {"n": len(r), "win": float((r > 0).mean() * 100), "avg_r": float(r.mean()), "median_r": float(r.median()),
            "pf": float(wins / losses) if losses > 0 else float("inf"), "total_r": float(r.sum()),
            "max_dd_r": float((cum - cum.cummax()).min()), "hold": float(df["hold_days"].mean())}


def verdict(s: dict, min_n: int = 30) -> str:
    if s.get("n", 0) < min_n:
        return "too few trades to judge"
    if s["avg_r"] > 0.10 and s["pf"] >= 1.2:
        return "positive edge in this sample"
    if s["avg_r"] > 0:
        return "marginal - could be noise"
    return "no edge / negative"


def top_per_day(df: pd.DataFrame, n: int = 3) -> pd.DataFrame:
    if df.empty:
        return df
    return df.sort_values(["date", "score"], ascending=[True, False]).groupby(["date", "style"]).head(n)


def analyse(trades: pd.DataFrame) -> dict:
    out = {"setups": {}, "regime": {}, "halves": {}, "score": {}, "top3": {}, "features": {}}
    if trades.empty:
        return out
    live = trades[trades["style"] != "BASELINE"]
    for setup, g in trades.groupby("setup"):
        out["setups"][setup] = summarize(g)
    for (style, regime), g in live.groupby(["style", "regime"]):
        out["regime"][f"{style} / {regime}"] = summarize(g)
    mid_date = trades["date"].sort_values().iloc[len(trades) // 2]
    for setup, g in trades.groupby("setup"):
        out["halves"][setup] = (summarize(g[g["date"] < mid_date]), summarize(g[g["date"] >= mid_date]))
    for style, g in live.groupby("style"):
        if len(g) >= 30:
            q = pd.qcut(g["score"].rank(method="first"), 3, labels=["low score", "mid score", "high score"])
            out["score"][style] = {lab: summarize(g[q == lab]) for lab in ("low score", "mid score", "high score")}
        out["top3"][style] = (summarize(g), summarize(top_per_day(g, 3)))
    for f in FEATURES:   # does a higher value of this feature go with better trades? (terciles, all live setups)
        if f in live.columns and live[f].notna().sum() >= 60:
            g = live[live[f].notna()]
            try:
                q = pd.qcut(g[f].rank(method="first"), 3, labels=["low", "mid", "high"])
            except ValueError:
                continue
            out["features"][f] = {lab: summarize(g[q == lab]) for lab in ("low", "mid", "high")}
    return out


def _fmt(s: dict) -> str:
    if not s.get("n"):
        return "no trades"
    pf = "inf" if s["pf"] == float("inf") else f"{s['pf']:.2f}"
    return (f"{s['n']} trades · win {s['win']:.0f}% · avg {s['avg_r']:+.2f}R · PF {pf} · "
            f"maxDD {s['max_dd_r']:.1f}R · hold {s['hold']:.0f}d")


def build_report(results: dict, meta: dict) -> str:
    lines = ["# Backtest report", "",
             f"Universe: {meta['n_stocks']} stocks · {meta['start']} to {meta['end']} · costs {meta['cost']:.2f}% per round trip",
             "", "**Read this first:** the universe is today's Nifty 500 (survivorship bias flatters the numbers), LONG ideas "
             "cannot be backtested, MID is evaluated on weekly closes, and same-day signals are correlated. "
             "Use this to find setups that do NOT work, not as proof that one does.", ""]
    for name, (trades, counters, an) in results.items():
        lines += [f"## Variant: {name}", f"Signals {counters['signals']} · not taken (gap) {counters['not_taken']} · "
                  f"unfinished {counters['unfinished']} · blocked by market filter {counters['regime_blocked']} · "
                  f"cooldown {counters['cooldown_blocked']} · blocked by sector filter {counters.get('sector_blocked', 0)}",
                  "", "### Per setup (net of costs)"]
        for setup, s in an["setups"].items():
            lines.append(f"- **{setup}**: {_fmt(s)} → _{verdict(s)}_")
        if an["halves"]:
            lines += ["", "### First half vs second half of the period (an edge that only exists in one half is suspect)"]
            for setup, (a, b) in an["halves"].items():
                lines.append(f"- {setup}: first {_fmt(a)} | second {_fmt(b)}")
        if an["regime"]:
            lines += ["", "### By market state"]
            lines += [f"- {k}: {_fmt(s)}" for k, s in an["regime"].items()]
        if an["score"]:
            lines += ["", "### Does a higher score help? (terciles within each style)"]
            for style, d in an["score"].items():
                lines.append(f"- {style}: " + " | ".join(f"{lab}: avg {s['avg_r']:+.2f}R (n={s['n']})" for lab, s in d.items()))
        if an.get("features"):
            lines += ["", "### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)"]
            for f, d in an["features"].items():
                lines.append(f"- {f}: " + " | ".join(f"{lab}: avg {s['avg_r']:+.2f}R (n={s['n']})" for lab, s in d.items()))
        if an["top3"]:
            lines += ["", "### All signals vs only the top 3 per day by score"]
            for style, (a, b) in an["top3"].items():
                lines.append(f"- {style}: all {_fmt(a)} | top3 {_fmt(b)}")
        lines.append("")
    if len(results) > 1:
        lines += ["## Variant comparison (average R net, all live setups, first half | second half)"]
        for name, (trades, _c, _a) in results.items():
            live = trades[trades["style"] != "BASELINE"] if not trades.empty else trades
            if live.empty:
                lines.append(f"- {name}: no trades")
                continue
            md = live["date"].sort_values().iloc[len(live) // 2]
            a, b = summarize(live[live["date"] < md]), summarize(live[live["date"] >= md])
            lines.append(f"- {name}: overall {summarize(live)['avg_r']:+.3f}R ({len(live)} trades) | "
                         f"{a.get('avg_r', float('nan')):+.3f}R | {b.get('avg_r', float('nan')):+.3f}R")
        lines += ["", "Pick a variant only if it beats `base` in BOTH halves; otherwise the difference is probably noise."]
    return "\n".join(lines) + "\n"


def short_message(results: dict) -> str:
    trades, counters, an = results["base"]
    lines = ["📊 Backtest summary (base rules, net of costs, survivorship-biased)"]
    for setup, s in an["setups"].items():
        lines.append(f"{setup}: {_fmt(s)} → {verdict(s)}")
    lines.append("Full report: reports/backtest.md in your repo.")
    return "\n".join(lines)


# ---------------------------------------------------------------------- cli
def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="scanner.backtest", description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--years", type=float, default=2.0, help="how many years of history to test (default 2)")
    p.add_argument("--max-stocks", type=int, default=0, help="limit the universe (faster test run)")
    p.add_argument("--grid", action="store_true", help="also test other stop/target multiples")
    p.add_argument("--send", action="store_true", help="send the summary to Telegram")
    p.add_argument("--demo", action="store_true", help="synthetic data (offline test)")
    a = p.parse_args(argv)
    cfg = Config()

    if a.demo:
        uni = demo.universe()
        prices, bench = demo.load_market(uni)
    else:
        uni, _src = load_universe(cfg)
        if a.max_stocks:
            uni = uni.head(a.max_stocks)
        raw = data.fetch_history(list(uni["ticker"]) + [data.BENCH_TICKER], period="6y", batch_size=cfg.batch_size)
        t2s = dict(zip(uni["ticker"], uni["symbol"]))
        prices = {t2s[t]: data.drop_partial_bar(df) for t, df in raw.items() if t in t2s}
        bench = data.drop_partial_bar(raw.get(data.BENCH_TICKER))
        if bench is None or len(prices) < 50:
            print("[backtest] not enough data downloaded (Yahoo rate limit?). Try again later.")
            return 1

    sectors = dict(zip(uni["symbol"], uni["sector"])) if "sector" in uni.columns else None
    prep = Prepared(prices, bench, cfg, sectors)
    window = int(a.years * 365)
    variants = VARIANTS if a.grid else {"base": {}}
    results = {}
    for name, over in variants.items():
        vcfg = dataclasses.replace(cfg, **over)
        trades, counters = collect(prep, vcfg, window_days=window)
        results[name] = (trades, counters, analyse(trades))
        print(f"[backtest] {name}: {len(trades)} trades")

    meta = {"n_stocks": len(prep.daily), "start": str((prep.bench.index[-1] - pd.Timedelta(days=window)).date()),
            "end": str(prep.bench.index[-1].date()), "cost": cfg.round_trip_cost_pct}
    text = build_report(results, meta)
    zone_trades = None
    try:      # supply/demand zone study: fail-soft, never blocks the main backtest
        zone_text, zone_trades = zones_mod.study(prices, bench, window_days=window)
        text += "\n" + zone_text
    except Exception as exc:
        print(f"[backtest] zone study failed: {exc}")
    print(text)
    if not a.demo:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        (REPORTS_DIR / "backtest.md").write_text(text, encoding="utf-8")
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        for name, (trades, _c, _a) in results.items():
            trades.to_csv(OUT_DIR / f"trades_{name}.csv", index=False)
        if zone_trades is not None and not zone_trades.empty:
            zone_trades.to_csv(OUT_DIR / "trades_zones.csv", index=False)
    if a.send and telegram.is_configured(cfg):
        telegram.send_plain(short_message(results), cfg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
