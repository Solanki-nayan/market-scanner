"""Command line entry point.

    python -m scanner.main scan      [--dry-run] [--demo] [--no-news] [--force] [--log PATH]
    python -m scanner.main morning   [--dry-run] [--demo] [--no-news] [--force] [--log PATH]
    python -m scanner.main stats     [--log PATH]
    python -m scanner.main resend    (send reports/latest.md to Telegram again)
    python -m scanner.main chatid
    python -m scanner.backtest       (historical replay of the rules; see README)

How the schedule stays reliable (GitHub cron is best-effort, so nothing here trusts a single run):
- Several triggers per session. Each one first checks data/state.json and exits quietly if that session is done.
- A scan only runs on COMPLETE data (see data.check_freshness). Otherwise it exits and a later trigger retries.
- If the evening scan never completed, the next morning run does a catch-up scan before the market opens.
- Only the last evening trigger (and manual runs) send a "no data" notice, so you are told without being spammed.
"""
from __future__ import annotations

import argparse
import sys
import traceback
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from . import catalyst, conviction, data, demo, disclosed, events, fundamentals, news, newsintel, report, segments, strategies, telegram, thesis
from .config import DATA_DIR, REPORTS_DIR, Config
from .data import DataError, ist_now
from .state import State
from .tracker import Tracker
from .universe import load_scan_universe, load_universe

NOT_CONFIGURED = (
    "[error] Telegram is not configured: TELEGRAM_BOT_TOKEN and/or TELEGRAM_CHAT_ID is empty.\n"
    "In GitHub: Settings > Secrets and variables > Actions > the 'Secrets' tab (not 'Variables'), and the names "
    "must match exactly. Use --dry-run to print results without Telegram."
)


# ---------------------------------------------------------------- helpers
def _data_date(prices: dict) -> str:
    dates = pd.Series([df.index[-1] for df in prices.values()])
    return dates.mode().iloc[0].date().isoformat()


def _log_path(args, cfg: Config) -> Path:
    if args.log:
        return Path(args.log)
    return DATA_DIR / "demo_signals_log.csv" if args.demo else cfg.signals_log


def _state_path(args, cfg: Config) -> Path:
    if args.log:  # keep tests / experiments from touching the real state file
        return Path(args.log).with_suffix(".state.json")
    return DATA_DIR / "demo_state.json" if args.demo else cfg.state_file


def _write_latest(messages: list) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    text = "\n\n".join(telegram.strip_html(m) for m in messages)
    (REPORTS_DIR / "latest.md").write_text(text + "\n", encoding="utf-8")


def _notice(args, cfg: Config, text: str) -> None:
    telegram.send_messages([text], cfg, dry_run=args.dry_run)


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


# ------------------------------------------------------------------- scan
def run_scan(args, cfg: Config, catchup: bool = False) -> int:
    if not args.dry_run and not telegram.is_configured(cfg):
        print(NOT_CONFIGURED)
        return 1
    live = not args.demo
    now = ist_now()
    holidays = data.load_holidays(cfg.holidays_file)
    expected = data.expected_session(now, holidays)
    state = State(_state_path(args, cfg))
    speak = cfg.final_attempt or cfg.manual or catchup   # only these runs may send a "nothing happened" notice

    if live and not args.dry_run and not args.force and state.get("last_scan_data_date") >= expected.isoformat():
        print(f"[scan] session {expected} is already scanned (state file). Nothing to do.")
        if cfg.manual:
            _notice(args, cfg, f"ℹ️ The scan for {report._date(expected.isoformat())} was already completed. "
                               "Use the 'force' option only if you really want to run it again.")
        return 0

    if args.demo:
        universe, source = demo.universe(), "synthetic demo data, not real"
        prices, bench = demo.load_market(universe)
    else:
        universe, source = load_scan_universe(cfg, load_universe)
        try:
            prices, bench = data.load_market(universe, cfg)
        except DataError as exc:
            if speak:
                raise
            print(f"[scan] data download failed ({exc}); a later trigger will retry.")
            return 0

    # ---- data readiness gate: never scan half-published data
    if live:
        gate = data.check_freshness(prices, bench, expected, cfg.min_fresh_share,
                                     cfg.partial_fresh_share if (cfg.manual or cfg.final_attempt) else None)
        universe_coverage = gate["total"] / max(1, len(universe))
        print(f"[scan] now={now:%Y-%m-%d %H:%M} IST · expected session {expected} · latest-candle date {gate['data_date']}"
              f" · fresh {gate['fresh']}/{gate['total']} downloaded ({gate['fresh'] / max(1, len(universe)):.1%} of universe)"
              f" · universe coverage {gate['total']}/{len(universe)} ({universe_coverage:.1%})"
              f" · Nifty last candle {gate.get('bench_date')}")
        if gate.get("partial"):
            print(f"[scan] PARTIAL SCAN: {gate['fresh']}/{gate['total']} stocks have the candle; the rest are left out.")
        if not gate["ok"]:
            print(f"[scan] NOT READY: {gate['reason']}")
            if speak:
                _notice(args, cfg, f"⚠️ <b>Scan did not run</b> for {report._date(expected.isoformat())}: "
                                   f"{report.esc(gate['reason'])}.\n"
                                   + ("This was the last scheduled attempt today. It may be a market holiday; "
                                      "otherwise run the workflow manually later." if cfg.final_attempt else
                                      "No further catch-up is attempted today." if catchup else
                                      "Another attempt follows at the next scheduled time."))
            return 0
        data_date, stale = gate["data_date"], set(gate["stale"])
        fresh_prices = {s: df for s, df in prices.items() if s not in stale}
    else:
        data_date, stale, fresh_prices = _data_date(prices), set(), prices

    names = dict(zip(universe["symbol"], universe["name"]))
    sectors = dict(zip(universe["symbol"], universe["sector"])) if "sector" in universe else {}
    t_of = dict(zip(universe["symbol"], universe["ticker"]))

    tracker = Tracker(_log_path(args, cfg), cfg.round_trip_cost_pct, cfg.trail_lookback, cfg.breakeven_r, cfg.same_day_fill)
    tracker.update(prices, bench)

    # Same candle already issued (e.g. first run after upgrading, before a state file existed): do not issue a second set.
    if not args.dry_run and not args.force and (tracker.df["issue_date"] == data_date).any():
        print(f"[scan] signals for {data_date} were already issued; nothing new to send.")
        tracker.save()
        state.set("last_scan_data_date", data_date)
        state.save()
        if cfg.manual:
            _notice(args, cfg, f"ℹ️ Signals for {report._date(data_date)} were already sent. No new signals.")
        return 0

    vix = None if args.demo else data.load_vix()
    seg_map, seg_source = ({}, "") if args.demo else segments.load_segments(universe, cfg)
    regime = strategies.market_regime(bench)
    signals, cands, ctx, n_scanned = strategies.scan_universe(fresh_prices, names, bench, regime, cfg, sectors, vix, seg_map)
    regime = ctx.regime
    try:
        strategies.add_confidence(regime, [] if args.demo else data.load_index_trend())
    except Exception as exc:                      # display only: never let it break a scan
        print(f"[regime] confidence skipped: {exc}")
    n_cands_all = len(cands)

    signals = [s_ for s_ in signals if s_.style in cfg.enabled_styles]          # mid / long-term are paused
    if "LONG" not in cfg.enabled_styles:
        cands = []
    # long-term: fundamentals only for the strongest uptrend stocks that are not already logged
    cands = [c for c in cands if not tracker.is_blocked(c["symbol"], "LONG", data_date, cfg.cooldown_days["LONG"])]
    cands.sort(key=lambda c: c["rs"], reverse=True)
    cands = cands[: cfg.long_candidates]
    long_info = {"candidates": n_cands_all, "checked": 0, "passed": 0}
    if cands:
        funds = fundamentals.get_fundamentals(
            [(c["symbol"], t_of[c["symbol"]]) for c in cands], cfg,
            fetcher=demo.fake_info if args.demo else None,
            cache_path=(DATA_DIR / "demo_fund_cache.json") if args.demo else None,
        )
        long_info["checked"] = sum(1 for c in cands if funds.get(c["symbol"]))
        for c in cands:
            sig = strategies.long_term_signal(c, funds.get(c["symbol"]), cfg)
            if sig:
                signals.append(sig)
                long_info["passed"] += 1

    fresh = [s for s in signals if not tracker.is_blocked(s.symbol, s.style, data_date, cfg.cooldown_days[s.style])]
    kept, suppressed = strategies.apply_regime(fresh, regime, cfg)
    kept_regime = list(kept)
    n_regime_kept = len(kept)
    kept = [s for s in kept if strategies.sector_ok(s, ctx, cfg)]
    sector_blocked = n_regime_kept - len(kept)
    picked = strategies.pick_top(kept, cfg, sectors)
    funnel = strategies.build_funnel(ctx, signals, fresh, kept_regime, kept, picked, long_info)
    watch = strategies.pick_watch([w for w in ctx.watch if not tracker.is_blocked(w["symbol"], "SWING", data_date, cfg.cooldown_days["SWING"])],
                                  picked, cfg, sectors, regime.get("state", "UNKNOWN"))
    slots = max(0, cfg.max_open_positions - len(tracker.active())) if cfg.max_open_positions > 0 else len(picked)   # optional portfolio cap
    if len(picked) > slots:
        print(f"[scan] open-position cap: {len(tracker.active())} active, keeping {slots} of {len(picked)} new ideas")
        picked = sorted(picked, key=lambda x: -x.score)[:slots]
    _deliv = {}

    def _delivery():
        """NSE delivery % for the signal day, fetched at most once per scan (None = unavailable)."""
        if "d" not in _deliv:
            _deliv["d"] = None if args.demo else disclosed.fetch_delivery(date.fromisoformat(data_date))
        return _deliv["d"]

    hc_summary, news_map = {}, {}
    if cfg.hc_enabled:             # high-conviction layer: evidence for every candidate, at most hc_max_per_day ideas (zero is fine)
        try:
            hc_cands = conviction.best_per_symbol(kept, picked)
            for c_ in hc_cands:
                c_.sector = c_.sector or sectors.get(c_.symbol, "")
            hc_inputs = conviction.fetch_inputs(cfg, data_date, regime, [c_.symbol for c_ in hc_cands], DATA_DIR / "financials_cache.json",
                                                demo=args.demo, delivery=_delivery() if hc_cands else None, names=names,
                                                use_news=cfg.use_news and not args.no_news, news_cache_path=DATA_DIR / "news_cache.json")
            news_map = hc_inputs.news
            hc_summary = conviction.run_layer(cfg, data_date, hc_cands, fresh_prices, hc_inputs)
            have = {s_.symbol for s_ in picked}
            for s_ in [c_ for c_ in hc_cands if c_.hc_tag == "HC"]:
                if s_.symbol in have:
                    continue
                if cfg.max_open_positions > 0 and len(picked) >= slots:      # the optional portfolio cap still rules
                    s_.hc_tag = ""
                    print(f"[hc] {s_.symbol} qualifies but the open-position cap is full: not issued")
                    continue
                picked.append(s_)
            print(f"[hc] {hc_summary['headline']}: {hc_summary['candidates']} candidates, {hc_summary['technical_pass']} pass the "
                  f"technical pillar, {hc_summary['vetoed']} vetoed" + (f" -> {', '.join(hc_summary['ideas'])}" if hc_summary["ideas"] else ""))
        except Exception as exc:
            print(f"[hc] layer skipped: {exc}")
            hc_summary = {}
    if cfg.hc_enabled and cfg.cat_enabled and not args.demo:     # news-catalyst lane: strict, separate tracking, shares the daily cap
        try:
            n_hc = sum(1 for s_ in picked if getattr(s_, "hc_tag", "") == "HC")
            have = {s_.symbol for s_ in picked}

            def _cat_inputs(symbols):
                return conviction.fetch_inputs(cfg, data_date, regime, symbols, DATA_DIR / "financials_cache.json", demo=False,
                                               delivery=_delivery(), names=names, use_news=cfg.use_news and not args.no_news,
                                               news_cache_path=DATA_DIR / "news_cache.json")

            lane = catalyst.run_lane(cfg, data_date, fresh_prices, regime, _cat_inputs, names, sectors, exclude=have,
                                     slots=max(0, cfg.hc_max_per_day - n_hc))
            for s_ in lane["ideas"]:
                if cfg.max_open_positions > 0 and len(picked) >= slots:
                    print(f"[catalyst] {s_.symbol} qualifies but the open-position cap is full: not issued")
                    continue
                picked.append(s_)
            if hc_summary is not None:
                hc_summary["catalyst"] = lane["summary"]
                if lane["ideas"]:
                    hc_summary["ideas"] = list(hc_summary.get("ideas", [])) + [s_.symbol for s_ in lane["ideas"]]
                    hc_summary["selected"] = len(hc_summary["ideas"])
                    hc_summary["headline"] = f"{hc_summary['selected']} high-conviction idea{'s' if hc_summary['selected'] != 1 else ''} today"
            sm = lane["summary"]
            print(f"[catalyst] {sm['movers']} strong movers, news answered for {sm['news_checked']}"
                  + (f" -> {', '.join(sm['qualified'])}" if sm["qualified"] else " -> none qualify" + (f" ({sm['note']})" if sm["note"] else "")))
        except Exception as exc:
            print(f"[catalyst] lane skipped: {exc}")
    if picked and not args.demo:
        for s_ in picked:       # results-date warning (fail-soft; shown, never scored)
            warn = events.earnings_warning(s_.symbol, date.fromisoformat(data_date), cfg.earnings_warn_days)
            if warn:
                s_.news_flags.append(warn)
    if picked and not args.demo:   # DISCLOSED data, logged and shown but never scored
        deliv = _delivery()
        for s_ in picked:
            if deliv and s_.symbol in deliv:
                s_.feat["deliv_pct"] = round(deliv[s_.symbol], 1)

    headlines = {}
    if cfg.use_news and not args.no_news and not args.demo:
        if picked:
            covered = newsintel.tag_from_intel(picked, news_map)          # richer result already fetched for the candidates
            news.tag_signals([s_ for s_ in picked if s_ not in covered], cfg)   # old Google-only tagger for the rest
        headlines = news.market_headlines(6)

    warnings = []
    if catchup:
        warnings.append("Catch-up scan: the evening scan did not complete earlier, so this is run now, before the "
                        "open. Entries are valid for today's open.")
    if stale:
        warnings.append(f"{len(stale)} stock(s) did not have the {report._date(data_date)} candle yet and were left "
                        "out of this scan.")
    if source.startswith(("built-in", "cached")) or "unavailable" in source:
        warnings.append(f"Universe: {source}.")
    if seg_map and "proxy" in seg_source:
        warnings.append(f"Market-cap segments for breadth: {seg_source}.")
    if not (regime.get("breadth") or {}).get("segments"):
        warnings.append("Segment-wise breadth is not available today (no segment had enough stocks), so the market "
                        "condition uses overall breadth only.")
    if stale:
        warnings.append(f"Market condition and ranks are based on the {len(fresh_prices)} stocks that had the candle "
                        f"({len(fresh_prices) / max(1, len(universe)):.0%} of the universe).")
    if args.demo:
        warnings.append("DEMO MODE: synthetic prices, results mean nothing.")

    thesis_res = {"flags": [], "new": []}
    if cfg.thesis_enabled and not args.demo:       # has anything broken the reason for an OPEN trade? (alert + sell at the next open)
        thesis_res = thesis.run(tracker, prices, cfg, data_date, state, fin_cache=DATA_DIR / "financials_cache.json",
                                news_cache=DATA_DIR / "news_cache.json", names=names, use_news=cfg.use_news and not args.no_news,
                                dry_run=args.dry_run)
        ex_ = sum(1 for f_ in thesis_res["flags"] if f_["level"] == "EXIT")
        print(f"[thesis] {thesis_res.get('checked', 0)} open positions checked: {ex_} exit, {len(thesis_res['flags']) - ex_} watch, "
              f"{len(thesis_res['new'])} new alert(s)")

    bear_note = _bear_timer(cfg, regime, state, tracker, data_date, args)
    if bear_note:
        warnings.append(bear_note)

    if not args.dry_run:
        tracker.add(picked)

    run = report.ScanRun(
        data_date=data_date, regime=regime, signals=picked, suppressed=suppressed + sector_blocked,
        sector_blocked=sector_blocked, stats=tracker.stats(),
        universe_source=source, n_scanned=n_scanned, n_universe=len(universe), headlines=headlines,
        warnings=warnings, funnel=funnel, watch=watch, hc=({} if args.demo else hc_summary),
    )
    messages = report.build_scan_messages(run, cfg)
    tmsg = report.build_thesis_message(thesis_res["new"])
    if tmsg:
        messages.append(tmsg)
    telegram.send_messages(messages, cfg, dry_run=args.dry_run)
    if not args.dry_run:
        # saved only after delivery: if Telegram fails, a rerun can still issue the alerts
        tracker.save()
        state.set("last_scan_data_date", data_date)
        state.set("last_scan_at", now.isoformat(timespec="minutes"))
        state.set("breadth", regime.get("breadth"))
        state.save()
        if not args.demo:
            _write_latest(messages)
            _write_dashboard(cfg, data_date, now, regime, picked, tracker, fresh_prices, ctx, sectors, args.demo, funnel, watch, hc_summary, thesis_res.get("flags", []))
    return 0


def _bear_timer(cfg, regime, state, tracker, data_date: str, args) -> str:
    """Wait up to `bear_exit_days` for a BEAR market to turn; if it has not, sell all open positions at the next open.
    BEAR flickering to NEUTRAL for fewer than 3 days does not reset the clock. Returns a one-line note for the report."""
    if not cfg.bear_exit_enabled or args.demo:
        return ""
    today = date.fromisoformat(data_date)
    since, last = state.get("bear_since"), state.get("bear_last")
    if regime.get("state") == "BEAR":
        if not since:
            since = data_date
            state.set("bear_since", since)
        state.set("bear_last", data_date)
        days = (today - date.fromisoformat(since)).days
        regime["bear_days"] = days
        regime["bear_exit_in"] = max(0, cfg.bear_exit_days - days)
        if days >= cfg.bear_exit_days:
            n = 0 if args.dry_run else tracker.exit_all_open(data_date, f"market stayed BEAR for {days} days (since {since})")
            if n:
                return f"Market has been BEAR for {days} days: {n} open position(s) will be sold at the next open."
            return ""
        return f"Market is BEAR (day {days} of {cfg.bear_exit_days}). Open positions are sold at the next open if it is still BEAR after {cfg.bear_exit_days} days."
    if since and last and (today - date.fromisoformat(last)).days >= 3:
        state.set("bear_since", "")
    return ""


def _write_dashboard(cfg, data_date, now, regime, picked, tracker, prices, ctx, sectors=None, demo=False,
                     funnel=None, watch=None, hc=None, thesis_flags=None) -> None:
    """Phone dashboard data (docs/data.json). Never allowed to break the scan."""
    try:
        from . import export, screens
        scr = {}
        try:
            deliv = None if demo else disclosed.fetch_delivery(date.fromisoformat(data_date))
            scr = screens.build(prices, sectors, deliv, data_date)
        except Exception as exc:
            print(f"[dashboard] screens skipped: {exc}")
        payload = export.build(cfg, data_date, now.isoformat(timespec="minutes"), regime, picked, tracker, prices, ctx, scr)
        payload["funnel"] = export._clean(funnel or {})
        payload["swing_watch"] = export._clean(watch or [])
        payload["high_conviction"] = export._clean(hc or {})
        payload["thesis"] = export._clean({f["signal_id"]: {"level": f["level"], "reasons": f["reasons"]} for f in (thesis_flags or [])})
        try:
            from . import corporate_actions
            ca = corporate_actions.fetch_splits([p["symbol"] for p in payload.get("positions", [])]) if not demo else {}
            if ca:
                payload["corp_actions"] = export._clean(ca)
        except Exception as exc:
            print(f"[dashboard] corporate actions skipped: {exc}")
        export.write(Path(DATA_DIR).parent / "docs" / "data.json", payload)
    except Exception as exc:
        print(f"[dashboard] could not write docs/data.json: {exc}")


def _publish_prelim_regime(regime: dict, as_of: str) -> None:
    """The morning brief reads Nifty up to the latest close; the dashboard only learns that after a full stock scan,
    which can lag (the data provider publishes late). Keep the site and Telegram on the same reading: store the
    newer regime beside the scan's own. The next full scan rewrites data.json and clears it."""
    try:
        import json
        from . import export
        path = Path(DATA_DIR).parent / "docs" / "data.json"
        if not path.exists():
            return
        payload = json.loads(path.read_text(encoding="utf-8"))
        if str(payload.get("data_date", "")) >= as_of:
            payload.pop("regime_prelim", None)
        else:
            payload["regime_prelim"] = export._clean({**regime, "as_of": as_of})
        export.write(path, payload)
    except Exception as exc:
        print(f"[morning] could not publish the preliminary regime: {exc}")


# ---------------------------------------------------------------- morning
def run_morning(args, cfg: Config) -> int:
    if not args.dry_run and not telegram.is_configured(cfg):
        print(NOT_CONFIGURED)
        return 1
    live = not args.demo
    now = ist_now()
    today = now.date().isoformat()
    state = State(_state_path(args, cfg))

    if live and not args.dry_run and not args.force and state.get("last_morning_date") == today:
        print(f"[morning] brief for {today} already sent. Nothing to do.")
        if cfg.manual:
            _notice(args, cfg, "ℹ️ Today's morning brief was already sent. Use 'force' to send it again.")
        return 0

    holidays = data.load_holidays(cfg.holidays_file)
    expected = data.expected_session(now, holidays)
    warnings = []

    # Catch-up: if the last evening scan never completed, run it now (data for `expected` is final, and the
    # market has not opened yet, so the entries are still actionable).
    if live and not args.dry_run and state.get("last_scan_data_date") < expected.isoformat():
        if state.get("catchup_tried_for") != expected.isoformat():
            print(f"[morning] no completed scan for {expected}: running a catch-up scan first")
            state.set("catchup_tried_for", expected.isoformat())
            state.save()
            rc = run_scan(args, cfg, catchup=True)
            if rc != 0:
                return rc
            state = State(_state_path(args, cfg))
        if state.get("last_scan_data_date") < expected.isoformat():
            warnings.append(f"The evening scan for {report._date(expected.isoformat())} could not be completed "
                            "(data not available or market holiday). No new signals were issued for that session.")

    tracker = Tracker(_log_path(args, cfg), cfg.round_trip_cost_pct, cfg.trail_lookback, cfg.breakeven_r, cfg.same_day_fill)
    symbols = tracker.active_symbols()

    if args.demo:
        prices, bench = demo.load_market(demo.universe())
        cues = [("S&P 500 (demo)", 5400.0, 0.4), ("Brent crude (demo)", 80.0, -0.8)]
    else:
        prices = data.load_symbols(symbols, cfg)
        bench = data.load_bench(cfg)
        cues = data.global_cues()

    tracker.update(prices, bench)
    regime = strategies.market_regime(bench, (State(_state_path(args, cfg)).data.get("breadth")),
                                      cfg.breadth_min_pct50, None if args.demo else data.load_vix(), cfg.vix_high)
    ref = bench if bench is not None else (next(iter(prices.values())) if prices else None)
    data_date = ref.index[-1].date().isoformat() if ref is not None and len(ref) else "n/a"
    if not args.demo and not args.dry_run:
        _publish_prelim_regime(regime, data_date)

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

    if args.demo:
        warnings.append("DEMO MODE: synthetic data.")
    if live and now.hour * 60 + now.minute >= 9 * 60 + 15:
        warnings.append("This brief was delayed past the 09:15 open: entries below may already have moved.")
    run = report.MorningRun(
        data_date=data_date, regime=regime, cues=cues, headlines=headlines, pending=pending,
        open_rows=open_rows, stats=tracker.stats(), warnings=warnings,
    )
    messages = report.build_morning_messages(run, cfg)
    telegram.send_messages(messages, cfg, dry_run=args.dry_run)
    if not args.dry_run:
        tracker.save()
        state = State(_state_path(args, cfg))   # re-read: the catch-up scan may have updated it
        state.set("last_morning_date", today)
        state.save()
    return 0


# ------------------------------------------------------------ small tools
def run_stats(args, cfg: Config) -> int:
    t = Tracker(_log_path(args, cfg), cfg.round_trip_cost_pct, cfg.trail_lookback, cfg.breakeven_r, cfg.same_day_fill)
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
        sp.add_argument("--force", action="store_true", help="run even if this session was already done")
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
