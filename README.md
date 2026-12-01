# Market Scanner (free, NSE, daily candles)

Scans the Nifty 500 after the close, finds rule-based setups for **swing, short-term, mid-term and
long-term** holding periods, and sends entry / stop / target to your Telegram. Every signal is logged and
replayed against later prices, so you see the real hit rate before risking money.

**Cost: ₹0.** GitHub Actions (free tier), Yahoo Finance via `yfinance`, NSE's public Nifty 500 list,
Google News / Economic Times RSS, Telegram Bot API. No paid API anywhere.

**Skipped on purpose:** intraday and index options. Free data for them is delayed or blocked, so any
signal would be unreliable.

> This is a rules-based screen, not a prediction engine and not investment advice. Most retail
> rule-based systems have little or no edge after costs. Trust the track record the tool builds,
> not the individual signal.

## What it does

| Style | Setup | Hold |
|---|---|---|
| SWING | 20-day breakout on 1.5x volume; pullback to rising 20-EMA with reversal candle | days to ~3 weeks |
| SHORT | Relative-strength leader (top 20% of universe) near 52-week high | weeks |
| MID | Weekly Stage-2 trend + fresh 10-week breakout | months |
| LONG | Above rising 200-DMA + fundamentals score >= 60 (ROE, debt, growth, margin, P/E) | years, buy in tranches |

Safety rules built in:
- **Market filter:** Nifty below its 200-EMA switches off swing/short/mid signals. Neutral market: only high-score setups, position size halved.
- **Entry realism:** signal comes after the close, assumed fill is next open; if it opens above the "skip" level the trade is void.
- **Stops are never moved by the tool.** Gap-downs are booked at the open (worse than the stop).
- **News layer:** keyword scan of Google News headlines per signal; flags words like probe/fraud/default. Crude, a warning light only.
- **Costs** (0.30% round trip by default) are subtracted in the track record.

## Setup (about 10 minutes)

1. **Create a GitHub repo** (private is fine) and upload everything in this folder, including the `.github` folder.
2. **Get your Telegram chat id:** open your bot in Telegram, press Start, send "hi". Then open
   `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates` in a browser and copy the number after `"chat":{"id":`.
   (Or run `python -m scanner.main chatid` locally.)
3. In the repo: **Settings > Secrets and variables > Actions**
   - Secrets: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
   - Variables (optional): `CAPITAL` (default 100000), `RISK_PCT` (default 1, percent of capital risked per trade)
4. **Settings > Actions > General > Workflow permissions:** choose *Read and write permissions* (needed to save the log).
5. **Actions tab > market-scanner > Run workflow**, tick `demo`, run. You should get a Telegram message
   marked DEMO. That proves the pipeline and Telegram work.
6. Run it again with `demo` unticked and mode `scan`. This is the first real scan.

After that it runs by itself on weekdays: morning brief at about 08:43 IST, evening scan at about 16:47 IST (GitHub may run them late).

## Using it

- Morning message: global cues, entries to consider at today's open, status of open signals.
- Evening message: new signals by style, each with entry, stop, target, R:R, a sample position size, reasons, news tag.
- Take only trades you understand. Skip any trade whose open is above the "skip if opens above" price.
- **Do not judge the system until 30+ signals have closed** (the message reminds you). Paper trade it for 4-6 weeks first.
- Add your own stocks, one symbol per line, in `data/watchlist.txt`.
- Tune rules in `scanner/config.py` (liquidity floor, ATR limit, min R:R, signals per style).

## Nothing arrived in Telegram?

1. The run now **fails (red X)** with "Telegram is not configured" if a secret is empty. Open the failed run to read it.
2. Secrets must be under **Settings > Secrets and variables > Actions > Secrets** (not the Variables tab), named exactly
   `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`, with no quotes or spaces.
3. You must have pressed **Start** in your bot's chat before it can message you.
4. Once fixed, run the workflow with mode **`resend`**: it sends the last saved report (`reports/latest.md`) to
   Telegram without re-scanning. (Re-running `scan` for the same trading day does nothing on purpose, so it
   never issues a second, different set of signals.)

## Also post to a Telegram channel (optional)

1. Create the channel in Telegram, then open it > **Administrators** > add your bot as an admin with permission to **post messages**.
2. Get the channel id. Public channel: use `@yourchannelname`. Private channel: post anything in the channel, then open
   `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates` and copy the number that starts with `-100` from `"chat":{"id":`.
3. Add a repository secret named `TELEGRAM_CHANNEL_ID` with that value.
4. Run the workflow with mode `resend` to test. Every message now goes to your private chat **and** the channel.
   If one of them fails (for example the bot is not an admin), the other still receives it and the run shows the error.

**Before sharing signals with other people:** in India, giving specific buy/sell levels to an audience can fall under SEBI's
Research Analyst / Investment Adviser rules, and SEBI has acted against unregistered Telegram channels. A disclaimer line does not
by itself make it exempt. Check the current SEBI rules, or keep the channel private to yourself.

## Run locally (optional)

```bash
pip install -r requirements-dev.txt
python -m pytest                              # 39 tests, no internet needed
python -m scanner.main scan --demo --dry-run  # offline pipeline test with fake data
python -m scanner.main scan --dry-run         # real data, print only, no log changes
python -m scanner.main stats                  # track record so far
```

## Known limits (read these)

- **Yahoo data is unofficial.** It can be late, wrong or rate-limited. The tool aborts and tells you if under 60% of stocks download, and warns when the last candle looks a day old (e.g. market holiday).
- **Fundamentals from Yahoo are patchy for Indian stocks.** Stocks with fewer than 4 usable metrics are not issued as long-term ideas.
- **GitHub cron can run 5-30 minutes late.** Irrelevant for daily candles.
- GitHub pauses scheduled workflows after 60 days with no repo activity; the bot's daily log commits normally keep it alive. If alerts stop, open the Actions tab and re-enable it.
- Survivorship bias: the Nifty 500 list is today's list, so there is no historical backtest here. The forward track record is the only honest test.
- No tax, brokerage-slab or circuit-limit modelling beyond the flat cost assumption.

## Files

```
scanner/        config, universe, data, indicators, strategies, fundamentals, news, tracker, report, telegram, main, demo
data/           signals_log.csv (created on first run), fundamentals cache, watchlist.txt, fallback stock list
reports/        latest.md (last evening report)
tests/          39 unit and pipeline tests
.github/workflows/scan.yml   the schedule
```
