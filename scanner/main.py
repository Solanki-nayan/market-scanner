"""Command line entry point.

    python -m scanner.main scan      [--dry-run] [--demo] [--no-news] [--log PATH]
    python -m scanner.main morning   [--dry-run] [--demo] [--no-news] [--log PATH]
    python -m scanner.main stats     [--log PATH]
    python -m scanner.main chatid
"""
from __future__ import annotations

import argparse
import sys
import traceback
from datetime import datetime
from pathlib import Path

import pandas as pd

from . import data, demo, fundamentals, news, report, strategies, telegram
from .config import DATA_DIR, REPORTS_DIR, Config
from .data import DataError, ist_now
from .tracker import Tracker
from .universe import load_universe


# ---------------------------------------------------------------- helpers
def _data_date(prices: dict) -> str:
    dates = pd.Series([df.index[-1] for df in prices.values()])
    return dates.mode().iloc[0].date().isoformat()


def _stale_note(data_date: str, now: datetime):
    d = datetime.fromisoformat(data_date).date()
    if now.weekday() < 5 and now.hour >= 16 and d < now.date():
        return (f"Latest candle is {d:%d %b}. Today may be a market holiday, or Yahoo has not published "
                "today's data yet; treat levels as one session old.")
    return None


def _log_path(args, cfg: Config) -> Path:
    if args.log:
        return Path(args.log)
    return DATA_DIR / "demo_signals_log.csv" if args.demo else cfg.signals_log


def _write_latest(messages: list) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    text = "\n\n".join(telegram.strip_html(m) for m in messages)
    (REPORTS_DIR / "latest.md").write_text(text + "\n", encoding="utf-8")


# ------------------------------------------------------------------- scan
NOT_CONFIGURED = (
    "[error] Telegram is not configured: TELEGRAM_BOT_TOKEN and/or TELEGRAM_CHAT_ID is empty.\n"
    "In GitHub: Settings > Secrets and variables > Actions > the 'Secrets' tab (not 'Variables'), and the names "
    "must match exactly. Use --dry-run to print results without Telegram."
)


def run_resend(args, cfg: Config) -> int:
    """Send reports/latest.md (the last evening report) to Telegram again."""
    path = REPORTS_DIR / "latest.md"
    if not path.exists():
        print("[resend] reports/latest.md not found: run a scan first.")
        return 1
    if not telegram.is_configured(cfg):
        print(NOT_CONFIGURED)
        return 1
    n = telegram.send_plain(path.read_text(encoding="utf-8"), cfg)
    print(f"[resend] sent {n} message(s).")
    return 0


def run_scan(args, cfg: Config) -> int:
    if not args.dry_run and not telegram.is_configured(cfg):
        print(NOT_CONFIGURED)
        return 1
    now = ist_now()
    if args.demo:
        universe, source = demo.universe(), "synthetic demo data, not real"
        prices, bench = demo.load_market(universe)
    else:
        universe, source = load_universe(cfg)
        prices, bench = data.load_market(universe, cfg)

    names = dict(zip(universe["symbol"], universe["name"]))
    t_of = dict(zip(universe["symbol"], universe["ticker"]))
    data_date = _data_date(prices)
    last_dates = pd.Series([df.index[-1].date().isoformat() for df in prices.values()]).value_counts().head(3)
    print(f"[scan] now={now:%Y-%m-%d %H:%M} IST · latest-candle dates across stocks: {last_dates.to_dict()}"
          f" · Nifty last candle: {bench.index[-1].date() if bench is not None and len(bench) else 'n/a'}")

    tracker = Tracker(_log_path(args, cfg), cfg.round_trip_cost_pct)
    tracker.update(prices)

    # Same candle already scanned and logged: do not issue a second, different set of alerts.
    if not args.dry_run and (tracker.df["issue_date"] == data_date).any():
        print(f"[scan] signals for {data_date} were already issued; nothing new to send.")
        tracker.save()
        telegram.send_messages([
            f"ℹ️ <b>Scan skipped</b> - the latest daily candle is {report._date(data_date)} and its signals were "
            "already sent. This happens on a market holiday, before Yahoo publishes the new candle, or when a "
            "delayed scheduled run repeats an earlier scan. No new signals."
        ], cfg)
        return 0

    regime = strategies.market_regime(bench)
    signals, cands, _ctx, n_scanned = strategies.scan_universe(prices, names, bench, regime, cfg)

    # long-term: fundamentals only for the strongest uptrend stocks that are not already logged
    cands = [c for c in cands if not tracker.is_blocked(c["symbol"], "LONG", data_date, cfg.cooldown_days["LONG"])]
    cands.sort(key=lambda c: c["rs"], reverse=True)
    cands = cands[: cfg.long_candidates]
    if cands:
        funds = fundamentals.get_fundamentals(
            [(c["symbol"], t_of[c["symbol"]]) for c in cands], cfg,
            fetcher=demo.fake_info if args.demo else None,
            cache_path=(DATA_DIR / "demo_fund_cache.json") if args.demo else None,
        )
        for c in cands:
            sig = strategies.long_term_signal(c, funds.get(c["symbol"]), cfg)
            if sig:
                signals.append(sig)

    fresh = [s for s in signals if not tracker.is_blocked(s.symbol, s.style, data_date, cfg.cooldown_days[s.style])]
    kept, suppressed = strategies.apply_regime(fresh, regime, cfg)
    picked = strategies.pick_top(kept, cfg)

    headlines = {}
    if cfg.use_news and not args.no_news and not args.demo:
        if picked:
            news.tag_signals(picked, cfg)
        headlines = news.market_headlines(6)

    warnings = []
    stale = _stale_note(data_date, now)
    if stale:
        warnings.append(stale)
    if source.startswith(("built-in", "cached")):
        warnings.append(f"Universe: {source}.")
    if args.demo:
        warnings.append("DEMO MODE: synthetic prices, results mean nothing.")

    if not args.dry_run:
        tracker.add(picked)

    run = report.ScanRun(
        data_date=data_date, regime=regime, signals=picked, suppressed=suppressed, stats=tracker.stats(),
        universe_source=source, n_scanned=n_scanned, n_universe=len(universe), headlines=headlines,
        warnings=warnings,
    )
    messages = report.build_scan_messages(run, cfg)
    telegram.send_messages(messages, cfg, dry_run=args.dry_run)
    if not args.dry_run:
        tracker.save()  # saved only after delivery: if Telegram fails, a rerun can still issue the alerts
    if not args.dry_run and not args.demo:
        _write_latest(messages)
    return 0


# ---------------------------------------------------------------- morning
def run_morning(args, cfg: Config) -> int:
    if not args.dry_run and not telegram.is_configured(cfg):
        print(NOT_CONFIGURED)
        return 1
    now = ist_now()
    tracker = Tracker(_log_path(args, cfg), cfg.round_trip_cost_pct)
    symbols = tracker.active_symbols()

    if args.demo:
        prices, bench = demo.load_market(demo.universe())
        cues = [("S&P 500 (demo)", 5400.0, 0.4), ("Brent crude (demo)", 80.0, -0.8)]
    else:
        prices = data.load_symbols(symbols, cfg)
        bench = data.load_bench(cfg)
        cues = data.global_cues()

    tracker.update(prices)
    regime = strategies.market_regime(bench)
    ref = bench if bench is not None else (next(iter(prices.values())) if prices else None)
    data_date = ref.index[-1].date().isoformat() if ref is not None and len(ref) else "n/a"

    pending, open_rows = [], []
    for _, row in tracker.active().iterrows():
        if row["status"] == "PENDING":
            pending.append(row.to_dict())
            continue
        d = prices.get(row["symbol"])
        if d is None or d.empty:
            continue
        last = float(d["Close"].iloc[-1])
        fill = float(row["fill_price"])
        day = int((d.index >= pd.Timestamp(row["fill_date"])).sum())
        open_rows.append({
            "symbol": row["symbol"], "style": row["style"], "fill_price": fill, "last": last,
            "stop": float(row["stop"]), "target": float(row["target"]),
            "pnl_pct": (last / fill - 1) * 100, "to_stop_pct": (float(row["stop"]) / last - 1) * 100,
            "to_target_pct": (float(row["target"]) / last - 1) * 100,
            "day": day, "max_hold": int(row["max_hold"]),
        })

    headlines = {}
    if cfg.use_news and not args.no_news and not args.demo:
        headlines = news.market_headlines(6)

    warnings = ["DEMO MODE: synthetic data."] if args.demo else []
    run = report.MorningRun(
        data_date=data_date, regime=regime, cues=cues, headlines=headlines, pending=pending,
        open_rows=open_rows, stats=tracker.stats(), warnings=warnings,
    )
    if not args.dry_run:
        tracker.save()
    messages = report.build_morning_messages(run, cfg)
    telegram.send_messages(messages, cfg, dry_run=args.dry_run)
    return 0


# ------------------------------------------------------------ small tools
def run_stats(args, cfg: Config) -> int:
    t = Tracker(_log_path(args, cfg), cfg.round_trip_cost_pct)
    print(telegram.strip_html(report._stats_block(t.stats(), cfg)))
    return 0


def _alert(args, cfg: Config, text: str) -> None:
    if args.dry_run or getattr(args, "demo", False):
        return
    try:
        telegram.send_messages([text], cfg)
    except Exception as exc:  # never mask the original error
        print(f"[alert] could not send failure notice: {exc}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="scanner", description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("scan", "morning", "stats", "resend"):
        sp = sub.add_parser(name)
        sp.add_argument("--dry-run", action="store_true", help="print only: no Telegram, no log changes")
        sp.add_argument("--demo", action="store_true", help="use synthetic data (offline test)")
        sp.add_argument("--no-news", action="store_true", help="skip the news layer")
        sp.add_argument("--log", help="path of the signals log CSV (default: data/signals_log.csv)")
    sub.add_parser("chatid")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    cfg = Config()
    try:
        if args.cmd == "scan":
            return run_scan(args, cfg)
        if args.cmd == "morning":
            return run_morning(args, cfg)
        if args.cmd == "stats":
            return run_stats(args, cfg)
        if args.cmd == "resend":
            return run_resend(args, cfg)
        telegram.print_chat_ids(cfg)
        return 0
    except DataError as exc:
        print(f"[error] {exc}")
        _alert(args, cfg, f"⚠️ <b>Scanner could not run</b>\n{report.esc(exc)}")
        return 1
    except Exception:
        tb = traceback.format_exc()
        print(tb)
        _alert(args, cfg, "⚠️ <b>Scanner crashed</b>\n<pre>" + report.esc(tb[-700:]) + "</pre>")
        return 1


if __name__ == "__main__":
    sys.exit(main())
