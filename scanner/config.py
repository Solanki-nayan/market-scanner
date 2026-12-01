"""Central settings. Edit values here, or override the money settings with env vars
(CAPITAL, RISK_PCT) / GitHub repository variables."""
from __future__ import annotations

import os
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
        return float(raw)
    except ValueError:
        return default


@dataclass
class Config:
    # ---- your money (used only for the illustrative position-size line) ----
    capital: float = field(default_factory=lambda: _env_float("CAPITAL", 100_000.0))
    risk_pct_per_trade: float = field(default_factory=lambda: _env_float("RISK_PCT", 1.0))
    max_position_pct: float = 20.0          # one position never above this % of capital
    neutral_regime_risk_factor: float = 0.5  # halve risk when the market filter is NEUTRAL
    round_trip_cost_pct: float = 0.30       # brokerage+taxes+slippage assumption for the track record

    # ---- basic quality filters ----
    min_price: float = 50.0
    min_turnover_cr: float = 5.0            # 20-day average traded value, in INR crore
    min_bars: int = 230                     # need ~1 year of candles (200-DMA etc.)
    max_atr_pct: float = 6.0                # skip stocks whose daily range is wilder than this
    min_data_coverage: float = 0.60         # abort if less than 60% of the universe downloads

    # ---- signal rules ----
    min_rr: float = 1.8
    neutral_min_score: float = 75.0         # in a NEUTRAL market only high-score setups pass
    long_candidates: int = 40               # how many uptrend stocks get a fundamentals check
    long_min_fund_score: float = 60.0
    max_signals: dict = field(default_factory=lambda: {"SWING": 5, "SHORT": 5, "MID": 4, "LONG": 4})
    max_hold: dict = field(default_factory=lambda: {"SWING": 15, "SHORT": 40, "MID": 120, "LONG": 500})
    cooldown_days: dict = field(default_factory=lambda: {"SWING": 7, "SHORT": 14, "MID": 30, "LONG": 60})

    # ---- news (free: Google News RSS + keyword scoring) ----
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
