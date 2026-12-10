"""Supply / demand zones on daily candles: a faithful Python port of the "Verified Supply Demand Zones" TradingView indicator,
plus an honest study of whether trading those zones has any edge on this universe.

A zone is born when a run of small "base" candles is followed by one strong candle that closes beyond the base
(up = demand zone, down = supply zone). The zone is "tested" the first time price re-enters it; from then on a trade is
open: the stop is the far edge of the zone, the target is `rr` zone-heights beyond the near edge (same as the indicator's
scoreboard). A zone that closes through its far edge is broken and removed.

Differences from the indicator, all to make the numbers honest rather than flattering:
  * entry is a limit order at the zone edge, or the open if the stock gaps into the zone (no free fill at a better price);
  * the stop is checked on the entry candle too, the target is not (order of prices inside a candle is unknown);
  * round-trip costs are deducted; a trade not resolved after `max_hold` sessions is closed at that close;
  * R is measured from the real fill, so a gap-in has a smaller R than the textbook 2R.
Break-even for a 1:2 bracket on a random walk is a 33% win rate before costs, so an edge means expectancy above 0.
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class ZoneParams:
    max_base: int = 6          # max base candles
    base_pct: float = 0.6      # base: max body / range
    leg_atr: float = 1.1       # departure: min range (x ATR)
    leg_body: float = 0.5      # departure: min body / range
    bos_len: int = 5           # structure break lookback
    max_width: float = 3.0     # max zone height (x ATR)
    min_score: int = 40
    rr: float = 2.0
    max_zones: int = 80
    use_trend: bool = True
    trend_len: int = 50
    max_hold: int = 40         # sessions before an unresolved trade is closed at the close
    cost_pct: float = 0.30     # round trip, % of the fill price


def _rma(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full(len(x), np.nan)
    if len(x) < n:
        return out
    out[n - 1] = np.nanmean(x[:n])
    for i in range(n, len(x)):
        out[i] = (out[i - 1] * (n - 1) + x[i]) / n
    return out


def _ema(x: np.ndarray, n: int) -> np.ndarray:
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def _prep(df: pd.DataFrame, p: ZoneParams):
    o, h, l, c = (df[k].to_numpy(float) for k in ("Open", "High", "Low", "Close"))
    pc = np.concatenate([[np.nan], c[:-1]])
    tr = np.maximum.reduce([h - l, np.abs(h - pc), np.abs(l - pc)])
    tr[0] = h[0] - l[0]
    atr = _rma(tr, 14)
    ema = _ema(c, p.trend_len)
    hh = pd.Series(h).rolling(p.bos_len).max().to_numpy()
    ll = pd.Series(l).rolling(p.bos_len).min().to_numpy()
    return o, h, l, c, atr, ema, hh, ll


def replay(df: pd.DataFrame, p: ZoneParams | None = None, since: int = 0):
    """Walk the candles once, exactly like the indicator does bar by bar.
    Returns (trades, active_zones). `since` = first bar index whose trades are recorded."""
    p = p or ZoneParams()
    n_bars = len(df)
    if n_bars < 80:
        return [], []
    o, h, l, c, atr, ema, hh, ll = _prep(df, p)
    rng, body = h - l, np.abs(c - o)
    is_base = (rng <= 0) | ((body <= p.base_pct * rng) & (rng <= 1.2 * atr))
    dates = df.index
    zones: list[dict] = []
    trades: list[dict] = []

    def close_trade(z, i, exit_price, reason):
        fill, risk = z["fill"], z["fill"] - z["bot"] if z["demand"] else z["top"] - z["fill"]
        if risk <= 0:
            return
        gross = (exit_price - fill) if z["demand"] else (fill - exit_price)
        r_net = gross / risk - (fill * p.cost_pct / 100.0) / risk
        if z["entry_i"] >= since:
            trades.append({"date": dates[z["entry_i"]], "exit_date": dates[i], "side": "DEMAND" if z["demand"] else "SUPPLY",
                           "score": z["score"], "fill": round(fill, 2), "stop": round(z["bot"] if z["demand"] else z["top"], 2),
                           "exit": round(exit_price, 2), "reason": reason, "r_net": round(r_net, 3), "held": i - z["entry_i"],
                           "height_atr": round(z["h"] / z["atr"], 2) if z["atr"] else None})

    for i in range(51, n_bars):
        # ---- update existing zones (born on an earlier bar)
        for z in list(zones):
            just_entered = False
            if z["state"] == 0 and ((l[i] <= z["top"]) if z["demand"] else (h[i] >= z["bot"])):
                z["state"], just_entered, z["entry_i"] = 1, True, i
                z["fill"] = min(o[i], z["top"]) if z["demand"] else max(o[i], z["bot"])
            if z["state"] == 1:
                hgt = z["top"] - z["bot"]
                stop_hit = (l[i] < z["bot"]) if z["demand"] else (h[i] > z["top"])
                tgt_px = z["top"] + p.rr * hgt if z["demand"] else z["bot"] - p.rr * hgt
                tgt_hit = (not just_entered) and ((h[i] >= tgt_px) if z["demand"] else (l[i] <= tgt_px))
                if stop_hit:
                    px = z["bot"] if z["demand"] else z["top"]
                    px = min(px, o[i]) if (z["demand"] and not just_entered and o[i] < px) else px     # gap through the stop
                    px = max(px, o[i]) if (not z["demand"] and not just_entered and o[i] > px) else px
                    z["state"] = 2; close_trade(z, i, px, "STOP")
                elif tgt_hit:
                    z["state"] = 2; close_trade(z, i, tgt_px, "TARGET")
                elif i - z["entry_i"] >= p.max_hold:
                    z["state"] = 2; close_trade(z, i, c[i], "TIME")
            broken = (c[i] < z["bot"]) if z["demand"] else (c[i] > z["top"])
            if broken or z["state"] == 2:
                zones.remove(z)

        # ---- detect a new zone on this (closed) candle
        a1 = atr[i - 1]
        if np.isnan(a1) or np.isnan(atr[i]) or rng[i] <= 0:
            continue
        k = 0
        while k < p.max_base and i - 1 - k >= 0 and is_base[i - 1 - k]:
            k += 1
        n = k
        if n == 0 or not (rng[i] >= p.leg_atr * a1 and body[i] >= p.leg_body * rng[i]):
            continue
        base = slice(i - n, i)
        base_high, base_low = h[base].max(), l[base].min()
        body_high, body_low = np.maximum(o[base], c[base]).max(), np.minimum(o[base], c[base]).min()
        up = c[i] > o[i] and c[i] > base_high and c[i] > hh[i - 1]
        down = c[i] < o[i] and c[i] < base_low and c[i] < ll[i - 1]
        if p.use_trend:
            up = up and c[i] > ema[i] and ema[i] > ema[i - 5]
            down = down and c[i] < ema[i] and ema[i] < ema[i - 5]
        if not (up or down):
            continue
        top = body_high if up else max(base_high, h[i])
        bot = min(base_low, l[i]) if up else body_low
        hgt = top - bot
        score = int(round(min(35.0, 35.0 * (rng[i] / a1) / 2.5) + (25.0 if n <= 2 else 18.0 if n <= 4 else 10.0) + 10.0 + 20.0 * body[i] / rng[i]))
        overlap = any(z["demand"] == up and top >= z["bot"] and bot <= z["top"] for z in zones)
        if hgt > 0 and hgt <= p.max_width * a1 and score >= p.min_score and not overlap:
            zones.append({"top": top, "bot": bot, "demand": up, "born": i, "score": score, "state": 0, "h": hgt, "atr": a1, "entry_i": None, "fill": None})
            if len(zones) > p.max_zones:
                zones.pop(0)
    active = [{"side": "DEMAND" if z["demand"] else "SUPPLY", "top": round(z["top"], 2), "bot": round(z["bot"], 2), "score": z["score"],
               "born": str(dates[z["born"]].date()), "tested": z["state"] >= 1} for z in zones]
    return trades, active


# ---------------------------------------------------------------------- study
def _stats(t: pd.DataFrame) -> dict:
    if t.empty:
        return {"n": 0}
    return {"n": len(t), "win": float((t["r_net"] > 0).mean() * 100), "avg_r": float(t["r_net"].mean()),
            "target": float((t["reason"] == "TARGET").mean() * 100), "stop": float((t["reason"] == "STOP").mean() * 100),
            "time": float((t["reason"] == "TIME").mean() * 100), "held": float(t["held"].mean())}


def _line(name: str, s: dict) -> str:
    if not s.get("n"):
        return f"- {name}: no trades"
    return (f"- {name}: {s['n']} trades | win {s['win']:.0f}% | avg {s['avg_r']:+.3f}R net | target {s['target']:.0f}% / stop {s['stop']:.0f}% / "
            f"time-out {s['time']:.0f}% | held {s['held']:.0f} sessions")


def study(prices: dict, bench: pd.DataFrame | None, window_days: int = 730, params: ZoneParams | None = None, min_bars: int = 250):
    """Replay every stock and summarise. Returns (markdown, trades DataFrame)."""
    p = params or ZoneParams()
    rows = []
    first = None
    for sym, df in prices.items():
        if len(df) < min_bars:
            continue
        cut = df.index[-1] - pd.Timedelta(days=window_days)
        since = int(df.index.searchsorted(cut))
        tr, _ = replay(df, p, since=since)
        for t in tr:
            t["symbol"] = sym
        rows += tr
    trades = pd.DataFrame(rows)
    out = ["## Supply / demand zones (daily candles)", "",
           f"Rules: {p.max_base} base candles max, departure >= {p.leg_atr} ATR, trend filter {'on' if p.use_trend else 'off'}, target {p.rr}R of zone height, "
           f"time-out {p.max_hold} sessions, costs {p.cost_pct}% round trip. Entry = limit at the zone edge (open if gapped in).",
           "Break-even on a random walk with a 1:2 bracket is a ~33% win rate before costs, so a real edge shows as avg R clearly above 0 in BOTH halves.", ""]
    if trades.empty:
        return "\n".join(out + ["No zone trades in the window."]) + "\n", trades
    trades = trades.sort_values("date").reset_index(drop=True)
    for side, label in (("DEMAND", "Demand zones (long: tradeable in cash)"), ("SUPPLY", "Supply zones (short: information only, not tradeable in delivery)")):
        t = trades[trades["side"] == side]
        out.append(f"### {label}")
        out.append(_line("all", _stats(t)))
        if not t.empty:
            md = t["date"].iloc[len(t) // 2]
            out.append(_line("first half", _stats(t[t["date"] < md])))
            out.append(_line("second half", _stats(t[t["date"] >= md])))
            for lo, hi, nm in ((0, 55, "score < 55"), (55, 70, "score 55-69"), (70, 101, "score 70+")):
                out.append(_line(nm, _stats(t[(t["score"] >= lo) & (t["score"] < hi)])))
            for lo, hi, nm in ((0, 1.0, "zone height < 1 ATR"), (1.0, 2.0, "zone height 1-2 ATR"), (2.0, 99, "zone height > 2 ATR")):
                out.append(_line(nm, _stats(t[(t["height_atr"] >= lo) & (t["height_atr"] < hi)])))
        out.append("")
    d = trades[trades["side"] == "DEMAND"]
    verdict = "Not enough trades to judge."
    if len(d) >= 100:
        md = d["date"].iloc[len(d) // 2]
        a, b = _stats(d[d["date"] < md]), _stats(d[d["date"] >= md])
        if a.get("n", 0) and b.get("n", 0) and a["avg_r"] > 0.05 and b["avg_r"] > 0.05:
            verdict = "Demand zones show a positive net edge in BOTH halves: worth adding as a setup (still paper-trade first)."
        elif d["r_net"].mean() <= 0:
            verdict = "Demand zones do NOT beat costs on this data: do not add them as a trading setup."
        else:
            verdict = "Mixed: positive overall but not in both halves. Treat as noise; do not add yet."
    out += ["**Verdict (demand zones, long side):** " + verdict, "",
            "Caveats: survivorship bias (today's index members), daily data only, zones overlap in time so trades are not independent."]
    return "\n".join(out) + "\n", trades


def nearest_demand(df: pd.DataFrame, p: ZoneParams | None = None) -> dict | None:
    """Active demand zone closest below the last close (for showing support next to a signal), or None."""
    _, active = replay(df, p)
    last = float(df["Close"].iloc[-1])
    below = [z for z in active if z["side"] == "DEMAND" and z["top"] <= last * 1.0001]
    return min(below, key=lambda z: last - z["top"]) if below else None
