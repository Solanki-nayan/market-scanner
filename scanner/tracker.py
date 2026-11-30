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
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

STR_COLS = ["signal_id", "issue_date", "symbol", "name", "style", "setup", "status",
            "fill_date", "exit_date", "exit_reason", "notes"]
NUM_COLS = ["entry", "stop", "target", "chase_limit", "max_hold", "score",
            "fill_price", "exit_price", "r_gross", "r_net"]
COLUMNS = STR_COLS + NUM_COLS
OPEN_STATES = {"PENDING", "OPEN"}


def _empty() -> pd.DataFrame:
    data = {c: pd.Series(dtype=object) for c in STR_COLS}
    data.update({c: pd.Series(dtype="float64") for c in NUM_COLS})
    return pd.DataFrame(data)[COLUMNS]


def simulate(sig: dict, later: pd.DataFrame, cost_pct: float) -> dict:
    """Replay one signal over candles AFTER its issue date. Returns the fields to update."""
    bars = list(later.itertuples())
    if not bars:
        return {}
    stop, target = float(sig["stop"]), float(sig["target"])
    chase, max_hold = float(sig["chase_limit"]), int(sig["max_hold"])

    first = bars[0]
    fill = float(first.Open)
    fill_date = first.Index.date().isoformat()
    if fill > chase or fill <= stop or fill >= target:
        return {"status": "INVALID", "fill_date": fill_date,
                "exit_reason": "not taken: open outside the entry window"}

    out = {"status": "OPEN", "fill_date": fill_date, "fill_price": fill}
    risk = fill - stop
    for i, b in enumerate(bars, start=1):
        exit_price = reason = None
        if b.Low <= stop:                      # stop wins if both are touched in one candle
            exit_price, reason = min(stop, float(b.Open)), "STOP"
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
    return out


class Tracker:
    def __init__(self, path, cost_pct: float = 0.30):
        self.path = Path(path)
        self.cost_pct = cost_pct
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
                "status": "PENDING", "notes": "; ".join(s.news_flags),
            })
        if rows:
            new = pd.DataFrame(rows).reindex(columns=COLUMNS)
            self.df = new if self.df.empty else pd.concat([self.df, new], ignore_index=True)

    def update(self, prices: dict) -> int:
        """Replay all unfinished signals against the latest candles. Returns how many changed."""
        changed = 0
        for idx in self.df.index[self.df["status"].isin(OPEN_STATES)]:
            row = self.df.loc[idx]
            d = prices.get(row["symbol"])
            if d is None or d.empty:
                continue
            later = d[d.index > pd.Timestamp(row["issue_date"])]
            if later.empty:
                continue
            upd = simulate(row.to_dict(), later, self.cost_pct)
            for col, val in upd.items():
                self.df.at[idx, col] = val
            if upd.get("status") != row["status"]:
                changed += 1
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

        return {
            "by_style": {st: summarize(closed[closed["style"] == st]) for st in ("SWING", "SHORT", "MID", "LONG")},
            "total": summarize(closed),
            "pending": int((df["status"] == "PENDING").sum()),
            "open": int((df["status"] == "OPEN").sum()),
            "invalid": int((df["status"] == "INVALID").sum()),
        }
