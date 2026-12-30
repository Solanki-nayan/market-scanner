"""Outcome tracker: every signal the scanner sends is logged, then replayed against later daily
candles so you can see the REAL hit rate (net of costs) before risking money.

Rules (deliberately conservative):
- A signal is issued after the close of day D. The assumed fill is the OPEN of the next session.
- If that open is above the "skip if opens above" level, or already beyond the stop/target, the
  signal is INVALID (not taken) and excluded from the stats.
- If a single candle touches both stop and target, the STOP is assumed to have hit first.
- Gap-downs through the stop exit at the open (worse than the stop); gap-ups through the target
  exit at the open (better than the target).
- After max_hold sessions without a stop/target, exit at that day's close (TIME).
- Net R subtracts round_trip_cost_pct of the fill price.
- MID signals use a trailing stop (lowest low of the last `trail_lookback` sessions, only ever raised), matching the
  advice in the alert. SWING / SHORT / LONG keep their fixed stop.
- Levels are re-scaled automatically when Yahoo re-adjusts history for a split / bonus / dividend, so a corporate
  action cannot create a fake stop-out.
- THESIS exit: if the thesis check (scanner/thesis.py) flags an open position after a close, the paper trade is sold at
  the NEXT session's open (exit reason THESIS) unless its stop or target was hit first.
- Each closed trade also records its return vs the Nifty over the same days (alpha).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

STR_COLS = ["signal_id", "issue_date", "symbol", "name", "style", "setup", "status",
            "fill_date", "exit_date", "exit_reason", "notes", "regime", "regime_level", "sector", "news_tag", "also",
            "hc_tag", "pillars", "thesis_date", "thesis"]
NUM_COLS = ["entry", "stop", "target", "chase_limit", "max_hold", "score",
            "fill_price", "exit_price", "r_gross", "r_net",
            "rs_rank", "vol_ratio", "rsi", "atr_pct", "breadth_pct",
            "bench_ret_pct", "stock_ret_pct", "alpha_pct",
            "adx", "acc20", "bbw_ratio", "obv_trend", "bear_div", "room_r", "sector_rank", "beats_sector", "deliv_pct",
            "hc_agree", "hc_strength"]
FEATURE_COLS = ["adx", "acc20", "bbw_ratio", "obv_trend", "bear_div", "room_r", "sector_rank", "beats_sector", "deliv_pct"]
COLUMNS = STR_COLS + NUM_COLS
OPEN_STATES = {"PENDING", "OPEN"}


def _empty() -> pd.DataFrame:
    data = {c: pd.Series(dtype=object) for c in STR_COLS}
    data.update({c: pd.Series(dtype="float64") for c in NUM_COLS})
    return pd.DataFrame(data)[COLUMNS]


def simulate(sig: dict, later: pd.DataFrame, cost_pct: float, trail: pd.Series | None = None,
             be_r: float | None = None, prefilled: bool = False) -> dict:
    """Replay one signal over candles AFTER its issue date. Returns the fields to update.

    `trail` (optional, indexed by date) is a stop level that may only ratchet upwards.
    `be_r` (optional) moves the stop to the fill price once a candle reaches +be_r R; it applies from the NEXT candle."""
    bars = list(later.itertuples())
    if not bars:
        return {}
    stop, target = float(sig["stop"]), float(sig["target"])
    chase, max_hold = float(sig["chase_limit"]), int(sig["max_hold"])

    first = bars[0]
    if prefilled:                      # same-day buy: filled at the entry on the issue date; exits are checked from the next candle
        fill, fill_date = float(sig["fill_price"]), str(sig["fill_date"])[:10]
    else:
        fill = float(first.Open)
        fill_date = first.Index.date().isoformat()
    if not prefilled and (fill > chase or fill <= stop or fill >= target):
        return {"status": "INVALID", "fill_date": fill_date,
                "exit_reason": "not taken: open outside the entry window"}

    td = sig.get("thesis_date")
    thesis_day = td[:10] if isinstance(td, str) and len(td) >= 10 else ""      # thesis broke after this day's close: sell at the next open
    out = {"status": "OPEN", "fill_date": fill_date, "fill_price": fill}
    risk = fill - stop
    cur_stop = stop
    for i, b in enumerate(bars, start=1):
        exit_price = reason = None
        if trail is not None:
            t = trail.get(b.Index)
            if t is not None and not pd.isna(t) and float(t) > cur_stop:
                cur_stop = float(t)
        if thesis_day and b.Index.date().isoformat() > thesis_day and b.Index.date().isoformat() > fill_date:
            exit_price, reason = float(b.Open), ("MARKET" if str(sig.get("thesis") or "").startswith("MARKET") else "THESIS")
        elif b.Low <= cur_stop:                  # stop wins if both are touched in one candle
            exit_price, reason = min(cur_stop, float(b.Open)), "STOP"
        elif b.High >= target:
            exit_price, reason = max(target, float(b.Open)), "TARGET"
        elif i >= max_hold:
            exit_price, reason = float(b.Close), "TIME"
        if reason:
            r_gross = (exit_price - fill) / risk
            r_net = r_gross - (fill * cost_pct / 100.0) / risk
            out.update({
                "status": f"CLOSED_{reason}", "exit_date": b.Index.date().isoformat(),
                "exit_price": exit_price, "exit_reason": reason,
                "r_gross": round(r_gross, 3), "r_net": round(r_net, 3),
            })
            break
        if be_r is not None and cur_stop < fill and b.High >= fill + be_r * risk:
            cur_stop = fill
    return out


class Tracker:
    def __init__(self, path, cost_pct: float = 0.30, trail_lookback: int = 50, be_r: float | None = None,
                 same_day: bool = False):
        self.same_day = same_day
        self.path = Path(path)
        self.cost_pct = cost_pct
        self.trail_lookback = trail_lookback
        self.be_r = be_r
        self.df = self._load()

    def _load(self) -> pd.DataFrame:
        if not self.path.exists():
            return _empty()
        df = pd.read_csv(self.path, dtype={c: object for c in STR_COLS})
        for c in COLUMNS:
            if c not in df.columns:
                df[c] = pd.Series(dtype=object if c in STR_COLS else "float64")
        for c in NUM_COLS:
            df[c] = pd.to_numeric(df[c], errors="coerce")
        return df[COLUMNS]

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.df.to_csv(self.path, index=False)

    # ---------------------------------------------------------------- queries
    def is_blocked(self, symbol: str, style: str, today: str, cooldown_days: int) -> bool:
        sub = self.df[(self.df["symbol"] == symbol) & (self.df["style"] == style)]
        if sub.empty:
            return False
        if sub["status"].isin(OPEN_STATES).any():
            return True
        last = pd.to_datetime(sub["issue_date"]).max()
        return (pd.Timestamp(today) - last).days < cooldown_days

    def flag_thesis(self, idx, day: str, text: str) -> None:
        """Mark an open position whose thesis broke: the paper trade is sold at the next session's open (exit reason THESIS)."""
        cur = self.df.at[idx, "thesis_date"]
        if isinstance(cur, str) and len(cur) >= 10:
            return
        self.df.at[idx, "thesis_date"] = day
        self.df.at[idx, "thesis"] = text[:300]

    def exit_all_open(self, day: str, text: str) -> int:
        """Market stayed BEAR past the grace period: sell every open position at the next session's open (exit reason MARKET)."""
        n = 0
        for idx in self.df.index[self.df["status"] == "OPEN"]:
            cur = self.df.at[idx, "thesis_date"]
            if isinstance(cur, str) and len(cur) >= 10:
                continue
            self.df.at[idx, "thesis_date"] = day
            self.df.at[idx, "thesis"] = "MARKET: " + text[:280]
            n += 1
        return n

    def active(self) -> pd.DataFrame:
        return self.df[self.df["status"].isin(OPEN_STATES)]

    def active_symbols(self) -> list:
        return sorted(self.active()["symbol"].unique().tolist())

    # --------------------------------------------------------------- mutation
    def add(self, signals: list) -> None:
        rows = []
        for s in signals:
            sid = f"{s.issue_date}-{s.symbol}-{s.style}"
            if sid in set(self.df["signal_id"]):
                continue
            rows.append({
                "signal_id": sid, "issue_date": s.issue_date, "symbol": s.symbol, "name": s.name,
                "style": s.style, "setup": s.setup, "entry": s.entry, "stop": s.stop, "target": s.target,
                "chase_limit": s.chase_limit, "max_hold": s.max_hold, "score": s.score,
                "status": "PENDING",
                "notes": "; ".join(list(s.news_flags) + [f"event: {e}" for e in s.news_events]),
                "regime": s.feat.get("regime", ""), "sector": s.sector, "news_tag": s.news_tag,
                "also": ",".join(s.also), "rs_rank": s.feat.get("rs_rank"), "vol_ratio": s.feat.get("vol_ratio"),
                "rsi": s.feat.get("rsi"), "atr_pct": s.feat.get("atr_pct"), "breadth_pct": s.feat.get("breadth_pct"),
                "regime_level": s.feat.get("regime_level", ""),
                **{c: s.feat.get(c) for c in FEATURE_COLS},
                "hc_tag": getattr(s, "hc_tag", "") or "",
                "pillars": (getattr(s, "evidence", None) or {}).get("pillar_str", ""),
                "hc_agree": (getattr(s, "evidence", None) or {}).get("agree"),
                "hc_strength": (getattr(s, "evidence", None) or {}).get("strength"),
            })
        if rows:
            new = pd.DataFrame(rows).reindex(columns=COLUMNS)
            self.df = new if self.df.empty else pd.concat([self.df, new], ignore_index=True)
            for c in STR_COLS:  # empty text columns must stay text, or update() cannot write dates into them
                self.df[c] = self.df[c].astype(object)
            for c in NUM_COLS:
                self.df[c] = pd.to_numeric(self.df[c], errors="coerce")

    def _rescale(self, idx, d: pd.DataFrame) -> None:
        """If Yahoo re-adjusted history (split / bonus / dividend), the stored levels no longer match the candles.
        Compare the issue-day close in today's data with the entry we logged and scale all levels by the ratio."""
        row = self.df.loc[idx]
        issue = pd.Timestamp(row["issue_date"])
        if issue not in d.index or not row["entry"] > 0:
            return
        ratio = float(d.at[issue, "Close"]) / float(row["entry"])
        if abs(ratio - 1.0) <= 0.005 or not (0.005 < ratio < 200):
            return
        for col in ("entry", "stop", "target", "chase_limit", "fill_price"):
            if pd.notna(row[col]):
                self.df.at[idx, col] = round(float(row[col]) * ratio, 2)
        old = row["notes"] if isinstance(row["notes"], str) else ""
        note = f"levels rescaled x{ratio:.3f} (split/bonus/dividend adjustment)"
        self.df.at[idx, "notes"] = f"{old}; {note}" if old else note

    def _alpha(self, idx, bench: pd.DataFrame) -> None:
        row = self.df.loc[idx]
        try:
            b0 = float(bench.at[pd.Timestamp(row["fill_date"]), "Open"])
            b1 = float(bench.at[pd.Timestamp(row["exit_date"]), "Close"])
        except (KeyError, TypeError, ValueError):
            return
        if not (b0 > 0 and row["fill_price"] > 0):
            return
        s_ret = (float(row["exit_price"]) / float(row["fill_price"]) - 1.0) * 100.0
        b_ret = (b1 / b0 - 1.0) * 100.0
        self.df.at[idx, "bench_ret_pct"] = round(b_ret, 3)
        self.df.at[idx, "stock_ret_pct"] = round(s_ret, 3)
        self.df.at[idx, "alpha_pct"] = round(s_ret - b_ret, 3)

    RESET_COLS = ["fill_date", "fill_price", "exit_date", "exit_price", "exit_reason", "r_gross", "r_net",
                  "bench_ret_pct", "stock_ret_pct", "alpha_pct"]

    def migrate_to_next_open(self) -> int:
        """One-time repair for logs written in the old same-day-fill mode (bought at the signal-day close, which an
        evening alert cannot trade). In next-open mode a fill can never be dated on the issue day, so every such row is put
        back to PENDING with its fill / exit fields cleared; update() then replays it from the candles with the real rule
        (fill at the next open, skipped above the 'skip' level, stop wins ties, costs deducted). Idempotent."""
        if self.same_day or self.df.empty:
            return 0
        st = self.df["status"].astype(str)
        mask = (st.isin(["OPEN"]) | st.str.startswith("CLOSED")) & self.df["fill_date"].notna() \
            & (self.df["fill_date"].astype(str).str[:10] == self.df["issue_date"].astype(str).str[:10])
        n = int(mask.sum())
        if n:
            for c in self.RESET_COLS:
                self.df.loc[mask, c] = pd.NA if c in STR_COLS else float("nan")
            self.df.loc[mask, "status"] = "PENDING"
            note = "re-filled at the next open (was same-day close fill)"
            old = self.df.loc[mask, "notes"].fillna("").astype(str)
            self.df.loc[mask, "notes"] = [f"{o}; {note}" if o else note for o in old]
        return n

    def update(self, prices: dict, bench: pd.DataFrame | None = None) -> int:
        """Replay all unfinished signals against the latest candles. Returns how many changed."""
        changed = self.migrate_to_next_open()
        for idx in self.df.index[self.df["status"].isin(OPEN_STATES)]:
            row = self.df.loc[idx]
            d = prices.get(row["symbol"])
            if d is None or d.empty:
                continue
            self._rescale(idx, d)
            row = self.df.loc[idx]
            pre = False
            if self.same_day and (row["status"] == "PENDING" or (pd.notna(row["fill_date"]) and row["fill_date"] == row["issue_date"])):
                if row["status"] == "PENDING":                      # buy on the signal day at the entry price
                    self.df.at[idx, "status"] = "OPEN"
                    self.df.at[idx, "fill_date"] = row["issue_date"]
                    self.df.at[idx, "fill_price"] = float(row["entry"])
                    changed += 1
                    row = self.df.loc[idx]
                pre = True
            later = d[d.index > pd.Timestamp(row["issue_date"])]
            if later.empty:
                continue
            trail = d["Low"].rolling(self.trail_lookback).min().shift(1) if row["style"] == "MID" else None
            upd = simulate(row.to_dict(), later, self.cost_pct, trail, self.be_r, prefilled=pre)
            for col, val in upd.items():
                self.df.at[idx, col] = val
            if upd.get("status") != row["status"]:
                changed += 1
            if str(upd.get("status", "")).startswith("CLOSED") and bench is not None:
                self._alpha(idx, bench)
        if bench is not None:  # back-fill alpha for trades closed before it was tracked
            for idx in self.df.index[self.df["status"].astype(str).str.startswith("CLOSED") & self.df["alpha_pct"].isna()]:
                self._alpha(idx, bench)
        return changed

    # ------------------------------------------------------------------ stats
    def stats(self) -> dict:
        df = self.df
        closed = df[df["status"].astype(str).str.startswith("CLOSED")]

        def summarize(sub: pd.DataFrame) -> dict:
            n = len(sub)
            if n == 0:
                return {"closed": 0, "win_rate": None, "avg_r": None, "total_r": 0.0}
            r = sub["r_net"].astype(float)
            return {"closed": n, "win_rate": float((r > 0).mean() * 100), "avg_r": float(r.mean()),
                    "total_r": float(r.sum())}

        al = closed["alpha_pct"].dropna().astype(float)
        alpha = {"n": len(al), "avg": float(al.mean()) if len(al) else None,
                 "beat_pct": float((al > 0).mean() * 100) if len(al) else None}
        return {
            "by_style": {st: summarize(closed[closed["style"] == st]) for st in ("SWING", "SHORT", "MID", "LONG")},
            "total": summarize(closed),
            "alpha": alpha,
            "pending": int((df["status"] == "PENDING").sum()),
            "open": int((df["status"] == "OPEN").sum()),
            "invalid": int((df["status"] == "INVALID").sum()),
        }
