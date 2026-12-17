"""Central settings. Edit values here, or override the money settings with env vars
(CAPITAL, RISK_PCT) / GitHub repository variables."""
from __future__ import annotations

import os
import math
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
REPORTS_DIR = ROOT / "reports"

STYLES = ("SWING", "SHORT", "MID", "LONG")


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
        return value if math.isfinite(value) else default
    except ValueError:
        return default


@dataclass
class Config:
    # ---- your money (used only for the illustrative position-size line) ----
    capital: float = field(default_factory=lambda: _env_float("CAPITAL", 100_000.0))
    risk_pct_per_trade: float = field(default_factory=lambda: _env_float("RISK_PCT", 1.0))
    same_day_fill: bool = True              # paper trades are bought on the signal day at the entry (close) price instead of waiting for the next open
    per_trade_amount: float = field(default_factory=lambda: _env_float("PER_TRADE_AMOUNT", 10_000.0))   # accuracy test: EVERY paper trade buys this many rupees, no cash or position limit
    invest_position_pct: float = 10.0       # Investing account: equal-weight, each LONG holding = this % of capital (so at most ~10 holdings)
    max_position_pct: float = 20.0          # one position never above this % of capital
    neutral_regime_risk_factor: float = 0.5  # halve risk when the market filter is NEUTRAL
    round_trip_cost_pct: float = 0.30       # brokerage+taxes+slippage assumption for the track record

    # ---- basic quality filters ----
    min_price: float = 50.0
    min_turnover_cr: float = 5.0            # 20-day average traded value, in INR crore
    min_bars: int = 230                     # need ~1 year of candles (200-DMA etc.)
    max_atr_pct: float = 6.0                # skip stocks whose daily range is wilder than this
    # A scan should not silently treat a heavily incomplete universe as representative.
    # Override with MIN_DATA_COVERAGE (0.0-1.0) for environments with known Yahoo limits.
    min_data_coverage: float = field(default_factory=lambda: min(1.0, max(0.0, _env_float("MIN_DATA_COVERAGE", 0.80))))

    # ---- signal rules ----
    min_rr: float = 1.8
    neutral_min_score: float = 75.0         # in a NEUTRAL market only high-score setups pass
    long_candidates: int = 40               # how many uptrend stocks get a fundamentals check
    long_min_fund_score: float = 60.0
    # Fewer, better, more spread-out ideas: caps per style, for all tactical styles together, and per sector.
    max_signals: dict = field(default_factory=lambda: {"SWING": 3, "SHORT": 3, "MID": 2, "LONG": 3})
    max_tactical_total: int = 8             # SWING + SHORT + MID together
    max_open_positions: int = 0             # 0 = no cap. If set, open + pending ideas never exceed it (paper-trade logs fill up fast, so keep 0 while collecting results)
    breakeven_r: float | None = None        # exit rule to TEST in the backtest (variants): stop moves to entry after +this many R
    earnings_warn_days: int = 7             # warn when results are due within this many days
    max_per_sector: int = 2                 # per sector within tactical ideas, and again within LONG ideas
    max_hold: dict = field(default_factory=lambda: {"SWING": 15, "SHORT": 40, "MID": 120, "LONG": 500})
    cooldown_days: dict = field(default_factory=lambda: {"SWING": 7, "SHORT": 14, "MID": 30, "LONG": 60})

    # ---- exits: multiples of ATR / of the initial risk (scanner.backtest --grid compares variants) ----
    swing_stop_atr: float = 1.5
    swing_target_atr: float = 3.0
    pullback_target_r: float = 2.0
    short_target_r: float = 2.5
    mid_target_r: float = 2.5
    trail_lookback: int = 50                # MID: stop trails the lowest low of the last N sessions (~10 weeks)

    # ---- extra quality filters (each can be switched off; the backtest `no_extra_filters` variant compares) ----
    use_extra_filters: bool = True
    min_adx_trend: float = 20.0             # pullback / momentum setups need a real trend (ADX)
    squeeze_max_ratio: float = 1.0          # breakout: bandwidth must have dipped below its 120d median in the last 10 sessions
    max_failed_breakouts: int = 0           # breakout: skip if it recently failed above the same level
    min_sector_rank: float = 30.0           # tactical ideas need a sector ranked above this percentile (0-100)
    require_beat_sector: bool = True        # ... and the stock's 3m return must beat its sector's median

    # ---- decided from the real 2-year backtest (reports/backtest.md, Dec 2026) ----
    enable_pullback: bool = False           # pullback-to-20-EMA lost money in BOTH halves (-0.15R, 816 trades), worse than a random uptrend stock
    short_only_in_bull: bool = True         # momentum leaders: -0.14R in NEUTRAL markets vs 0.00R in BULL (confirm on live log)

    # ---- market filter ----
    vix_high: float = 22.0                  # India VIX above this counts against the market state
    vix_extreme: float = 28.0               # ... and above this cuts position size further
    vix_risk_factor: float = 0.75
    sector_min_stocks: int = 3              # a sector needs this many stocks to be ranked
    breadth_min_pct50: float = 35.0         # BULL is downgraded to NEUTRAL if fewer % of stocks are above their 50-EMA

    # ---- data readiness gate (a scan only runs on complete data) ----
    # Among successfully downloaded symbols, this share must have the same latest session.
    partial_fresh_share: float = 0.60       # manual / last-attempt runs may scan with this share of stocks fresh (the rest are left out and the report says so)
    min_fresh_share: float = field(default_factory=lambda: min(1.0, max(0.0, _env_float("MIN_FRESH_SHARE", 0.95))))

    # ---- news (free: Google News RSS + keyword scoring; warning only, never changes the score) ----
    use_news: bool = True
    news_lookback: str = "3d"

    # ---- data ----
    history_period: str = "3y"
    batch_size: int = 80
    fund_cache_days: int = 30

    # ---- files ----
    signals_log: Path = DATA_DIR / "signals_log.csv"
    fund_cache: Path = DATA_DIR / "fundamentals_cache.json"
    universe_cache: Path = DATA_DIR / "universe_cache.csv"
    universe_fallback: Path = DATA_DIR / "universe_fallback.csv"
    watchlist: Path = DATA_DIR / "watchlist.txt"
    state_file: Path = DATA_DIR / "state.json"
    holidays_file: Path = DATA_DIR / "holidays.txt"   # optional: one YYYY-MM-DD per line (NSE trading holidays)

    @property
    def final_attempt(self) -> bool:
        """Set by the workflow on the last evening trigger and on manual runs: only then send a 'no data' notice."""
        return os.getenv("SCAN_FINAL", "").strip() == "1"

    @property
    def manual(self) -> bool:
        return os.getenv("SCAN_MANUAL", "").strip() == "1"

    @property
    def telegram_token(self) -> str:
        return os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

    @property
    def telegram_chat_id(self) -> str:
        return os.getenv("TELEGRAM_CHAT_ID", "").strip()

    @property
    def telegram_channel_id(self) -> str:
        return os.getenv("TELEGRAM_CHANNEL_ID", "").strip()

    @property
    def telegram_targets(self) -> list:
        """Where messages go: your private chat and/or a channel (either may be left empty)."""
        ids = [self.telegram_chat_id, self.telegram_channel_id]
        return [i for i in dict.fromkeys(ids) if i]
