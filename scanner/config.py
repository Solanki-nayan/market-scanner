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
    same_day_fill: bool = False             # False (default, matches the README and the backtest): a signal is filled at the NEXT session's open and skipped if it opens above the "skip" level. True = legacy "bought at the signal-day close", which nobody can actually trade after an evening alert
    per_trade_amount: float = field(default_factory=lambda: _env_float("PER_TRADE_AMOUNT", 10_000.0))   # accuracy test: every paper trade buys about this many rupees (no cash or position limit)
    per_trade_band_pct: float = field(default_factory=lambda: _env_float("PER_TRADE_BAND_PCT", 10.0))   # ... but whole shares only, so the amount may land anywhere in target +/- this % (9,000 - 11,000 for 10,000)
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
    # (0.70 because the wide 2,000-stock universe contains names Yahoo has no usable history for)
    min_data_coverage: float = field(default_factory=lambda: min(1.0, max(0.0, _env_float("MIN_DATA_COVERAGE", 0.70))))

    # ---- scan universe ----
    # True: scan the liquidity-ranked NSE universe built daily by scanner.market_intelligence (data/market-universe.csv,
    # up to 2,000 stocks) plus the Nifty 500 and your watchlist. False (or SCAN_UNIVERSE=nifty500): Nifty 500 only.
    wide_universe: bool = field(default_factory=lambda: os.getenv("SCAN_UNIVERSE", "").strip().lower() != "nifty500")
    scan_universe_size: int = 2000
    # Market-cap segments used for breadth: NSE Nifty 100 / Midcap 150 / Smallcap 250 lists when they can be downloaded,
    # otherwise a proxy from the liquidity rank (top 100 = large, 101-250 = mid, rest = small).
    segment_proxy_large: int = 100
    segment_proxy_mid: int = 250
    min_segment_stocks: int = 20            # a segment needs this many eligible stocks to be reported

    # ---- signal rules ----
    min_rr: float = 1.8
    neutral_min_score: float = 75.0         # in a NEUTRAL market only high-score setups pass
    long_candidates: int = 40               # how many uptrend stocks get a fundamentals check
    long_min_fund_score: float = 60.0
    # Fewer, better, more spread-out ideas: caps per style, for all tactical styles together, and per sector.
    # Which idea types are generated. Mid- and long-term are paused (existing positions keep being tracked to their exit).
    enabled_styles: tuple = field(default_factory=lambda: tuple(x.strip().upper() for x in os.environ.get("ENABLED_STYLES", "SWING,SHORT").split(",") if x.strip()))
    # No count caps: every idea that passes the rules is shown (the limits below are just "very large").
    max_signals: dict = field(default_factory=lambda: {"SWING": 999, "SHORT": 999, "MID": 999, "LONG": 999})
    max_tactical_total: int = 999
    swing_watch_max: int = 3                # display-only "near breakout" names shown when fewer than 3 SWING signals fire (never logged or tracked)
    max_open_positions: int = 0             # 0 = no cap. If set, open + pending ideas never exceed it (paper-trade logs fill up fast, so keep 0 while collecting results)
    breakeven_r: float | None = None        # exit rule to TEST in the backtest (variants): stop moves to entry after +this many R
    earnings_warn_days: int = 7             # warn when results are due within this many days
    max_per_sector: int = 999               # no sector cap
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

    # ---- weak-market handling ----
    weak_market_leaders: bool = True        # in BEAR / NEUTRAL still allow stocks that clearly outperform the market (relative-strength leaders)
    leader_rs_min: float = 85.0             # RS percentile (3m/6m blend) a leader must have
    leader_min_ret63: float = 0.05          # ...and it must be UP at least this much over 3 months despite the market
    leader_min_score: float = 70.0
    fade_warning: bool = True               # downgrade BULL to NEUTRAL early when Nifty/breadth roll over, instead of waiting for BEAR
    bear_exit_enabled: bool = True          # if the market stays BEAR this many days, sell open positions at the next open
    bear_exit_days: int = 7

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
    partial_fresh_share: float = field(default_factory=lambda: min(1.0, max(0.0, _env_float("PARTIAL_FRESH_SHARE", 0.70))))   # manual / last-attempt runs may scan with this share of stocks fresh (the rest are left out and the report says so)
    min_fresh_share: float = field(default_factory=lambda: min(1.0, max(0.0, _env_float("MIN_FRESH_SHARE", 0.80))))          # scheduled runs need this share (was 95% for the 500-stock universe)

    # ---- news (free: Google News RSS + keyword scoring; warning only, never changes the score) ----
    use_news: bool = True
    news_lookback: str = "3d"

    # ---- high-conviction layer (scanner/conviction.py): strict, rule-based, free; fewer ideas, zero is fine ----
    # These are fixed a-priori numbers, NOT tuned on backtest results. Nothing here promises a win rate.
    hc_enabled: bool = True
    hc_max_per_day: int = 999               # no cap: every idea that passes all the checks is shown
    hc_max_per_sector: int = 999
    hc_min_other_pillars: int = 2           # besides a passing technical pillar, this many of fundamentals / money flow / news must be clearly supportive
    hc_min_rr: float = 2.0
    hc_min_score: float = 70.0              # existing 0-100 setup score
    hc_min_rs_rank: float = 75.0            # relative-strength percentile
    hc_min_vol_ratio: float = 1.5           # signal-day volume vs 20-day average
    hc_max_rsi: float = 75.0
    hc_max_ext_atr: float = 3.0             # (close - 20-EMA) / ATR: above this the move is stretched
    hc_min_room_r: float = 1.5              # R-multiples of room to the next swing high (open sky passes)
    hc_min_turnover_cr: float = 10.0        # veto below this 20-day average traded value (stricter than min_turnover_cr)
    hc_max_stop_pct: float = 12.0           # veto when the stop is wider than this % of the entry
    hc_results_veto_sessions: int = 5       # veto when a known results / board-meeting date is within this many sessions
    hc_max_pledge_pct: float = 20.0         # veto when promoters have pledged more than this % of their holding
    hc_max_gap_pct: float = 5.0             # veto when the signal day itself gapped up more than this % (already chasing)
    hc_deal_inst_buy_cr: float = 10.0       # money flow: institutional-looking buyers in bulk/block deals, Rs crore
    hc_deal_net_sell_cr: float = 25.0       # money flow: net selling above this in bulk/block deals counts against
    hc_fin_budget_s: int = 240              # seconds the financials fetch may use for the candidates
    # thesis check on open positions (scanner/thesis.py)
    thesis_enabled: bool = True
    thesis_news_days: float = 2.0               # only headlines this fresh count
    thesis_news_max: int = 80                   # open positions that get a news lookup (cached 5h)
    thesis_news_budget_s: float = 300.0
    thesis_exit_vol_ratio: float = 1.2          # trend-break close needs at least this volume vs average
    thesis_lookback_low: int = 10               # ... and a close below the lowest low of this many prior sessions
    thesis_results_watch_sessions: int = 3
    hc_news_max_symbols: int = 40           # news is fetched for candidates only, never the whole universe
    hc_news_cache_hours: float = 5.0        # the retry triggers and the morning run reuse a fresh fetch (data/news_cache.json)
    hc_news_budget_s: int = 240             # seconds the news fetch may use in total
    cat_enabled: bool = True                # news-catalyst lane (scanner/catalyst.py): strict, usually finds nothing
    cat_min_move_pct: float = 3.0           # up at least this % on the signal day
    cat_max_move_pct: float = 12.0          # ... and not more than this (chasing / circuit territory)
    cat_min_vol_ratio: float = 2.0          # volume vs 20-day average
    cat_min_close_pos: float = 0.7          # close in the top 30% of the day's range
    cat_max_news_age_days: float = 2.0      # the strong positive headline must be this fresh
    cat_stop_atr: float = 2.5               # stop at most this many ATRs below the entry (else the day's low - 0.25 ATR)
    cat_target_r: float = 2.5               # target = entry + this many R
    cat_max_per_day: int = 999              # no cap on catalyst ideas
    telegram_hc_only: bool = True           # evening Telegram lists only high-conviction ideas (the rest stay in the log and dashboard)

    # ---- data ----
    history_period: str = "3y"
    batch_size: int = 80
    fund_cache_days: int = 30

    # ---- files ----
    signals_log: Path = DATA_DIR / "signals_log.csv"
    fund_cache: Path = DATA_DIR / "fundamentals_cache.json"
    universe_cache: Path = DATA_DIR / "universe_cache.csv"
    market_universe: Path = DATA_DIR / "market-universe.csv"     # built by scanner.market_intelligence (workflow: market-intelligence)
    segments_cache: Path = DATA_DIR / "segments_cache.csv"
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
