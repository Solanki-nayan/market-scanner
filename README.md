# Market Scanner (free sources, daily strategies + intraday market intelligence)

The rule-based strategy scanner scans a **liquidity-ranked universe of up to 2,000 NSE stocks** (plus the Nifty 500 and your
watchlist) for swing, short-term, mid-term and long-term setups. A separate market-intelligence module builds a daily liquidity-ranked universe of up to 2,000 NSE EQ stocks,
shows intraday gainers/losers in the dashboard, and tracks daily FII/DII cash-market flows.

**Cost target: Rs 0.** GitHub Actions, Yahoo Finance via `yfinance`, NSE security master, NSE CM Market MCP quotes,
FII Markets' free API, Google News / Economic Times RSS and Telegram Bot API. Free sources are best-effort and can
rate-limit, delay or change their schemas; coverage and freshness are displayed instead of being assumed.

> A rules-based screen, not a prediction engine and not investment advice. Most retail rule-based systems have little or no
> edge after costs. Trust the **track record and the backtest**, not any single signal.

## When it runs (all IST, weekdays)

| Time | What | If it is not ready |
|---|---|---|
| 08:11, 08:41, 09:01 | **Morning brief**: global cues, entries to consider at the open, open-signal status | the first one that runs sends it; the others exit in seconds |
| 18:07, 19:07, 20:17, 21:37 | **Evening scan** | each runs only when ALL the day's candles are published; otherwise a later trigger retries |

Why several triggers: GitHub's cron is **best-effort** (runs can start late or be skipped; no free scheduler can promise
otherwise). So reliability is built into the program, not trusted to one timer:

1. **Data gate.** A scan runs only if the stocks' newest candle is the expected session, Nifty has the same candle, and at
   least **80%** of stocks have it (the last evening trigger and manual runs accept **70%**; it was 95% for the old 500-stock
   universe). Override with `MIN_FRESH_SHARE` / `PARTIAL_FRESH_SHARE`. Stragglers are excluded (never scanned on a day-old price).
2. **Idempotent.** `data/state.json` records what is done, so extra triggers cost a few seconds and never duplicate alerts.
3. **Catch-up.** If the evening scan never completed, the next morning's run does it first, before the open, so the entries
   are still actionable.
4. **You are told.** The last evening trigger sends "Scan did not run: <reason>" (it may just be a market holiday);
   a crash sends a failure notice; the morning brief warns if the previous scan is missing. Failed runs also turn red.
5. Add NSE holidays (one `YYYY-MM-DD` per line) to `data/holidays.txt` to silence the holiday notices.

Optional extra insurance (free): an external timer such as cron-job.org can call the workflow too. Create a fine-grained
GitHub token with *Actions: read and write* on this repo, then POST to
`https://api.github.com/repos/<you>/<repo>/actions/workflows/scan.yml/dispatches` with header
`Authorization: Bearer <token>` and body `{"ref":"main","inputs":{"mode":"scan","quiet":"true"}}`.
GitHub also pauses schedules on **public** repos after 60 days without repo activity; the bot's daily commits normally prevent that.

## What it does

| Style | Setup | Hold |
|---|---|---|
| SWING | 20-day breakout on 1.5x volume (pullback to the 20-EMA exists but is switched off) | days to ~3 weeks |
| SHORT | Relative-strength leader (top 20% of the universe) near its 52-week high | weeks |
| MID | Weekly Stage-2 trend + fresh 10-week breakout; **trailing stop** under the 10-week low | months |
| LONG | Above rising 200-DMA + fundamentals score >= 60 (ROE, debt, growth, margin, P/E) | years, in tranches |

Accuracy and safety features:
- **Market condition (5 levels)**: strong bullish / bullish / sideways / bearish / strong bearish. The statement is built from a
  **checklist of true/false conditions that is printed in every report and on the dashboard** (up to 10): Nifty above its
  **20**/50/200-EMA, 50-EMA above 200-EMA, **breadth above the 50-EMA for large, mid and small caps separately**, short-term
  breadth (above the 20-EMA), advancers vs decliners, India VIX below 22. A points score picks the level, and the label is then
  **capped by the checklist**: bullish needs 60%+ of the conditions met (strong bullish 80%+), bearish needs 60%+ failed.
  So a label can no longer say "bullish" while most conditions fail. Large / mid / small = NSE Nifty 100 / Midcap 150 /
  Smallcap 250 lists (cached), or a liquidity-rank proxy (top 100 / 101-250 / rest) if they cannot be downloaded; the report
  says which. Breadth, relative-strength ranks and sector strength use only stocks above the price/turnover floor, so the
  illiquid tail of the 2,000 universe cannot distort them. (The backtest keeps the original 3-part score: it has no segment data.) It also shows advancers/decliners,
  new highs vs lows and sector breadth. The market filter is the **more cautious** of the trend gate and this reading, so VIX and
  breadth can only tighten it. Bear market switches off swing/short/mid; sideways keeps only score >= 75 and halves risk;
  VIX above 28 cuts risk by a further 25%.
- **Sector intelligence**: NSE industry groups ranked on 1-week/1-month/3-month/6-month median returns (weights 15/25/35/25).
  The message lists leading and weakening sectors. Swing/short/mid ideas are dropped if their sector is in the bottom 30% or the stock
  lags its sector's 3-month median; unknown sectors pass.
- **Extra setup filters** (all switchable in `config.py`, all tested by the backtest `no_extra_filters` variant):
  ADX >= 20 for pullback and momentum setups (a real trend); breakouts need a prior volatility squeeze (Bollinger bandwidth below
  its 120-day median in the last 10 sessions), no failed breakout of the same level in the last 10 sessions, and the target is
  capped just under the nearest overhead swing high (no room = no signal). Pullback keeps its 2R target; room to resistance is only logged.
- **Fundamentals** now use two models: non-financial (ROE, ROCE, debt, interest cover, revenue/profit CAGR, margin, cash flow,
  P/E and PEG) and financial (ROE, ROA, growth, P/B, P/E; no debt/ROCE/cash-flow). Missing items are skipped, and fewer than 4 usable
  metrics means no LONG idea. Yahoo is patchy for Indian companies, so coverage varies.
- **Logged only, not scored** (kept to see if they ever earn a place): accumulation/distribution, OBV trend, Bollinger squeeze ratio,
  bearish RSI divergence, room to resistance, sector strength, and **delivery %** from NSE's daily file. Delivery % is the one
  item of **disclosed** exchange data and is labelled as such; everything else in "Context" is **inferred from price**. If NSE blocks
  the download or publishes late, the field is simply missing and the scan carries on.
- **One idea per stock**: if a stock qualifies for several tactical styles you get one alert ("Also qualifies as ...").
  Caps: **at most 3 of each type** (SWING, SHORT TERM, MID TERM, LONG TERM), 9 tactical in total, max 2 per sector.
- **Why fewer than 3?** Whenever a type has fewer than 3 ideas the report prints a funnel, e.g. "800 eligible → 300 in an
  uptrend → 6 breakouts today → 0 on 1.5x volume. Nothing got past: volume", plus signals lost to cooldown, market filter,
  sector filter or caps. Strict swing rules fire roughly once a week (65 trades in the 2-year backtest), which is why swing is
  often empty. When SWING has fewer than 3, up to the missing number of **SWING WATCH** names are shown: uptrend stocks 0-3%
  below their 20-day high with good relative strength, with the trigger price. They are **not signals, never logged and never
  counted in the track record**.
- **Colours**: SHORT TERM is buy-side (a shorter holding period, not short selling), so it is teal, never red.
- **Realistic fills**: signal after the close, fill at the **next session's open** (`same_day_fill = False`, now the real default and the same rule the backtest uses), void if it opens above the "skip" level; gap-downs
  book at the open; a candle touching both stop and target counts as a stop; costs (0.30%) are subtracted.
- **Corporate actions**: if Yahoo re-adjusts history for a split/bonus/dividend, logged levels are rescaled automatically
  (no fake stop-outs). Headlines mentioning split / bonus / record date add a visible warning.
- **News is a warning, not a score**: red-flag words (probe, fraud, default...) are shown, but headlines never change the score
  (there is no evidence yet that they predict anything; the tone is logged so you can test that later).
- **Everything is logged** with each signal (relative strength, volume, RSI, volatility, market state, breadth, sector, news tag),
  and every closed trade records its return **vs Nifty** (alpha). That is how the system can be validated and tuned honestly.


## Paper-trade amount (about Rs 10,000, whole shares)
Every paper trade buys **about** `PER_TRADE_AMOUNT` (Rs 10,000), not exactly: shares are whole, so the quantity is chosen to land
as close to 10,000 as possible inside **Rs 9,000 - 11,000** (`PER_TRADE_BAND_PCT`, default 10). A stock whose single share costs
more than the band is still bought as **1 share** so every pick can be verified after the close; it is flagged ("one share
costs more than the band") and counted as "oversized" on the dashboard. Each signal shows `Paper-trade check: N sh ≈ Rs X`.

## Market intelligence

This is separate from the Nifty 500 strategy engine: the daily strategy universe and its backtest remain unchanged.

- **Liquidity universe:** `scanner.market_intelligence` downloads the NSE EQ security master, estimates 20-session
  average traded value (`close × volume`) using Yahoo Finance daily candles, and publishes up to 2,000 eligible stocks
  ranked by average turnover. The daily GitHub workflow writes `docs/market-universe.json` and
  `data/market-universe.csv`. If a refresh is incomplete, an existing complete 2,000-stock file is preserved.
- **Intraday gainers/losers:** the Market dashboard requests bulk quotes for the published universe through the
  Cloudflare Worker and NSE's `get_bulk_quote` MCP tool (50 symbols per call). It ranks the received quotes by change
  from previous close and displays up to 20 gainers and 20 losers, sector median movement and time-adjusted relative
  volume. It refreshes while the Market tab is open (5-minute browser interval). The quote provider documents a
  roughly 1–3 minute delay; this is not a tick feed. Some securities may be missing and are shown in the coverage count.
- **Possible move explanations:** rules identify unusual volume, sector-aligned movement and relative outperformance /
  underperformance. These are correlations, not verified causes. The UI does not invent a news catalyst; it says when
  no verified catalyst is attached. Sector may show `Unclassified` where the source does not provide an industry.
- **FII/DII:** the workflow retries the free FII Markets daily endpoint after market close and publishes
  `docs/fii-dii.json`. It displays daily net flows and 5-session cumulative net flows, with source attribution.
  These are daily cash-market flows, not live institutional orders; provisional figures may be revised.

### Enable the market-intelligence workflow

1. Deploy the updated `worker/worker.js` to the same Cloudflare Worker URL already configured in `docs/config.js`.
2. Commit the new `.github/workflows/market-intelligence.yml` and `scanner/market_intelligence.py` files to the default
   branch. GitHub Actions needs `contents: write` workflow permission to publish the JSON/CSV files.
3. In GitHub Actions, run **market-intelligence** manually with `refresh` once. The scheduled job rebuilds the liquidity
   universe at 07:30 IST and retries FII/DII data at 18:45, 19:45, 20:45 and 21:45 IST on weekdays.
4. Open the dashboard's **Market** tab. It loads the latest published universe and FII/DII file, then requests bulk
   intraday quotes from the Worker. No GitHub access-token or dashboard token code was changed.

**Data-use limitation:** NSE describes its MCP market data as delayed by approximately 1–3 minutes and for
informational/learning purposes, not real-time trading, investment advice or commercial products. Do not use this
intraday panel as an execution feed or as an automated trading trigger. Free-source availability is not guaranteed.

Run manually:

```bash
python -m scanner.market_intelligence refresh --limit 2000
python -m scanner.market_intelligence universe --limit 2000
python -m scanner.market_intelligence flows
```

## Universe
The scan reads `data/market-universe.csv` (up to 2,000 liquidity-ranked NSE stocks, rebuilt at 07:30 IST by the
**market-intelligence** workflow) and adds the Nifty 500 and your watchlist. Run **market-intelligence** once (mode `refresh`)
before the first scan; if the file is missing the scan falls back to the Nifty 500 and says so. `SCAN_UNIVERSE=nifty500`
switches back. The 2,000 scan needs more Yahoo downloads (about 25 batches), so expect a longer run (well inside the 60-minute
limit). The download-coverage guard is now 70% (`MIN_DATA_COVERAGE`) because some listed names have no Yahoo history.
The **backtest still uses the Nifty 500**, so its numbers describe the old universe.

## Setup (about 10 minutes)

1. Create a GitHub repo and upload everything in this folder, including the hidden `.github` folder.
2. **Settings > Secrets and variables > Actions > Secrets**: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
   (optional `TELEGRAM_CHANNEL_ID`). Optional **Variables**: `CAPITAL` (default 100000), `RISK_PCT` (default 1).
3. **Settings > Actions > General > Workflow permissions**: Read and write.
4. **Actions > market-scanner > Run workflow**, mode `scan`, tick `demo`: you should get a message marked DEMO.
5. Run again with `demo` unticked. After that everything is automatic.

### Upgrading from an older version
Upload the new files over the old ones (keep your `data/signals_log.csv` and `data/watchlist.txt`). The first run creates
`data/state.json`. **This version also repairs the log automatically**: any trade recorded as bought at the signal-day close
(old same-day mode) is re-played with the next-open rule (some may become "not taken" if the open was above the skip level).
The log shipped with this version had no such rows, so nothing changes there; the fix stops new ones from being created. The schedule files (`.github/workflows`) are unchanged. If your log has signals that were built from a stale (previous-day) candle, delete those rows once:
they fill retroactively at a price you could not have traded.

## Manual runs (Actions > Run workflow)

| Mode | Use |
|---|---|
| `scan` / `morning` | run now (tells you if the session was already done; `force` runs it again) |
| `resend` | send the last saved evening report to Telegram again |
| `backtest` | replay the rules on ~2 years of history (see below); sends a summary and saves `reports/backtest.md` |

## Backtest: prove it before you trust it

`python -m scanner.backtest --years 2 --grid --send` (or the workflow mode `backtest`; takes several minutes).
It re-runs the exact live rules on every past session using only data available then, with the live fill/stop/cost rules, and
reports per setup: trades, win rate, average R after costs, profit factor, drawdown; by market state; **first half vs second
half** (an edge present in only one half is suspect); whether a **higher score actually helps**; top-3-per-day vs all; and a
feature check (do ADX, squeeze, accumulation, sector strength actually separate good trades from bad?), and a plain "any uptrend stock" baseline to show whether the trigger adds anything. `--grid` also tests tighter/wider stops and targets.

How to use the result: **drop or retune setups with no edge; change an exit variant only if it beats `base` in both halves.**
Limits: today's Nifty 500 list (survivorship bias flatters results), LONG cannot be backtested (no point-in-time fundamentals),
MID is tested on weekly closes, same-day signals are correlated. It can show a setup does NOT work; it cannot prove one will.

## Reading a signal

Entry is the last close; **skip it if the stock opens above the "skip if it opens above" price**. Size shown is an
illustration from your `CAPITAL` and `RISK_PCT`. Score is a ranking aid, not a probability. Do not judge the system before ~30
closed signals (the message reminds you); paper trade 4-6 weeks first.

## More stocks / your own stocks

- Default universe = Nifty 500 (Nifty 100 + Midcap 150 + Smallcap 250). Add the Nifty Microcap 250 or any NSE constituents CSV
  (needs a `Symbol` column; an `Industry` column enables the sector cap) as `data/extra_<name>.csv`.
- A few symbols: `data/watchlist.txt`, one per line.
- Filters (`scanner/config.py`): price >= Rs 50, 20-day turnover >= Rs 5 crore, daily ATR <= 6% of price. Many micro caps fail
  these on purpose; loosening them adds slippage and circuit-limit risk that this tool does not model.

## Troubleshooting

- **Nothing arrived**: open the latest run > *Run scanner* step. `NOT READY: ...` = data incomplete, a later trigger retries.
  `Telegram is not configured` = secrets missing/misnamed (they must be under *Secrets*, not *Variables*; press Start in the bot).
- **Run it now**: Actions > Run workflow > mode `scan`. `resend` re-sends the last report.
- The `[scan] now=...` log line shows the time, expected session, how many stocks have the newest candle, and Nifty's last candle.

## Run locally

```bash
pip install -r requirements-dev.txt
python -m pytest                                  # 140+ tests (network calls are fail-soft)
python -m scanner.main scan --demo --dry-run      # offline pipeline test on synthetic data
python -m scanner.main scan --dry-run             # real data, print only
python -m scanner.backtest --demo --years 1       # offline backtest smoke test
```

## What the first real backtest said (2 years, Nifty 500, net of 0.30% costs)

No setup showed a reliable edge. A random uptrend stock with the same stop/target lost -0.13R per trade; momentum leaders -0.06R;
the filtered 20-day breakout -0.06R (only 56 trades, too few to judge); weekly Stage-2 breakout +0.01R (noise); pullback -0.15R
(negative in both halves, worse than random). Decisions taken from it: **pullback is switched off** (`enable_pullback`), and
**momentum leaders only fire in BULL markets** (`short_only_in_bull`; NEUTRAL was -0.14R over 564 trades). The extra filters cut
breakouts from 678 trades at -0.15R to 56 at -0.06R and lifted the overall average from -0.114R to -0.088R, but did not beat
`no_extra_filters` in both halves, so they are unproven. Higher ADX and higher sector rank were the only features that looked
better in the high bucket. Treat signals as a shortlist to study, not as trades to size up, until the live log says otherwise. The
`old_rules` variant in the backtest reproduces the rules before these decisions.

## Not included (on purpose)

MACD / extra SMAs / Supertrend / MFI (they repeat what the trend and momentum rules already measure), VWAP (needs intraday data),
order blocks / fair value gaps / liquidity sweeps (subjective, not testable), and promoter transactions,
pledged shares (no free source that is proven to work from GitHub's servers). Add one only if you can show it
helps in the backtest or the track record.

## Known limits

- The new filters and the five-level condition were chosen on reasoning, not tuned on your data. Run the `backtest` mode and compare
  `base` with `no_extra_filters` (in BOTH halves) before trusting them. The backtest does not use India VIX history.

- Yahoo data is unofficial and can lag or fail; the gate protects scans but cannot make Yahoo faster.
- GitHub schedules are best-effort; the design above makes a missed day unlikely, not impossible.
- Fundamentals from Yahoo are patchy for Indian stocks (fewer than 4 usable metrics = no LONG idea).
- LONG ideas keep a fixed stop (22% wide); MID uses a trailing stop; no tax, brokerage-slab or circuit-limit modelling.
- If you share signals with other people: in India, specific buy/sell levels for an audience can fall under SEBI's Research
  Analyst / Investment Adviser rules. Check the current rules first.

## High-conviction layer and news-catalyst lane (strict, optional)

Besides the ordinary setups, the scan runs a strict filter (`scanner/conviction.py`, `scanner/catalyst.py`, `scanner/newsintel.py`):

- **Four pillars** per candidate: technical (the existing setup, held to a higher standard), fundamentals (financials, pledge), money flow
  (bulk/block deals, delivery %, volume, sector, market) and news (free RSS + NSE announcements, keyword-classified). Every check is
  stored in the idea's `evidence` (visible in the dashboard sheet and in `docs/data.json`).
- **Vetoes** stop an idea outright: results or board meeting within about 5 sessions, severe negative news, high promoter pledge, ASM/GSM
  list, circuit-limit stock, a gap already above 5%, thin liquidity, a stop wider than 12%. A source that could not be reached is shown as
  "not checked"; silence is never read as good news.
- An idea needs a passing technical pillar, at least two of the other three pillars clearly supportive, no veto and reward:risk of 2 or more.
  At most 3 per day (`hc_max_per_day`). **Zero is a valid, expected result.**
- **News-catalyst lane** (`cat_*` settings): a stock outside the normal setups can qualify only with strong, fresh, credible positive news
  AND a 3-12% move on 2x+ volume with a strong close AND supportive delivery/deals AND no veto AND R:R of 2+. Off in a bearish market,
  at most 1 per day. Tagged `CATALYST`, carried as a SWING trade.
- Telegram sends only these ideas (`telegram_hc_only`); ordinary setups stay logged for paper tracking. The paper portfolio reports
  HC, CATALYST and all other ideas separately (`portfolio.by_tag`, shown on the Portfolio tab).

**Honesty:** these are rules, not a forecast. Price/technical parts can be backtested; news, deals and flows cannot (no free history), so
they are judged only by forward paper trading. Compare the groups only after about 30 closed trades each. No win rate is promised.

## Thesis check on open positions (alert + early exit)

After every evening scan, each OPEN position is checked again for anything that breaks the reason we bought it. Free and rule-based:

- **EXIT** (alert on Telegram, red "Thesis broken" tag on the dashboard, and the paper portfolio sells at the NEXT open, exit reason `THESIS`): severe negative news (fraud, probe, regulator action, default, auditor exit, rating downgrade, ...), a GSM surveillance listing, or a trend break (a close below the 20-EMA and the 10-session low on at least 1.2x volume; swing, short and mid trades only).
- **WATCH** (alert only, the trade stays open and its stop still applies): a negative headline (weak results, broker downgrade or target cut, management exit), ASM listing, results due within 3 sessions, high promoter pledge, a close below the 20/50-EMA, a heavy selling day, a gap down.

Limits, stated plainly: it runs once per scan, not in real time; news is read by keyword rules so it can misfire (every alert shows the headline and link); broker comments are only caught when a headline says so. Whether early exits help is unproven: `THESIS` exits are logged separately so they can be compared with holding to the stop or target after about 30 closed trades. Switch off with `thesis_enabled = False` in `scanner/config.py`.
