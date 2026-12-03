# Backtest report

Universe: 491 stocks · 2024-12-02 to 2026-12-02 · costs 0.30% per round trip

**Read this first:** the universe is today's Nifty 500 (survivorship bias flatters the numbers), LONG ideas cannot be backtested, MID is evaluated on weekly closes, and same-day signals are correlated. Use this to find setups that do NOT work, not as proof that one does.

## Variant: base
Signals 1220 · not taken (gap) 37 · unfinished 75 · blocked by market filter 7854 · cooldown 3224 · blocked by sector filter 303

### Per setup (net of costs)
- **20-day breakout**: 64 trades · win 38% · avg -0.07R · PF 0.89 · maxDD -14.5R · hold 10d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4545 trades · win 36% · avg -0.13R · PF 0.80 · maxDD -645.7R · hold 11d → _no edge / negative_
- **Momentum leader**: 902 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -64.4R · hold 38d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 142 trades · win 30% · avg +0.01R · PF 1.03 · maxDD -13.8R · hold 83d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 25 trades · win 20% · avg -0.44R · PF 0.42 · maxDD -14.5R · hold 9d | second 39 trades · win 49% · avg +0.17R · PF 1.35 · maxDD -4.9R · hold 10d
- Any uptrend stock (baseline): first 2357 trades · win 37% · avg -0.10R · PF 0.85 · maxDD -304.4R · hold 12d | second 2188 trades · win 36% · avg -0.16R · PF 0.76 · maxDD -394.6R · hold 11d
- Momentum leader: first 401 trades · win 44% · avg +0.06R · PF 1.12 · maxDD -42.3R · hold 41d | second 501 trades · win 36% · avg -0.08R · PF 0.86 · maxDD -64.4R · hold 35d
- Weekly breakout (Stage 2): first 37 trades · win 35% · avg +0.12R · PF 1.27 · maxDD -5.6R · hold 87d | second 105 trades · win 29% · avg -0.02R · PF 0.94 · maxDD -13.8R · hold 82d

### By market state
- MID / BULL: 97 trades · win 27% · avg +0.04R · PF 1.08 · maxDD -8.9R · hold 80d
- MID / NEUTRAL: 45 trades · win 38% · avg -0.04R · PF 0.91 · maxDD -7.3R · hold 91d
- SHORT / BULL: 902 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -64.4R · hold 38d
- SWING / BULL: 50 trades · win 38% · avg -0.05R · PF 0.91 · maxDD -12.2R · hold 11d
- SWING / NEUTRAL: 14 trades · win 36% · avg -0.12R · PF 0.83 · maxDD -4.3R · hold 7d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.11R (n=48) | mid score: avg -0.05R (n=47) | high score: avg -0.03R (n=47)
- SHORT: low score: avg -0.11R (n=301) | mid score: avg +0.02R (n=300) | high score: avg +0.03R (n=301)
- SWING: low score: avg -0.30R (n=22) | mid score: avg -0.12R (n=21) | high score: avg +0.23R (n=21)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.12R (n=370) | mid: avg +0.02R (n=369) | high: avg +0.05R (n=369)
- acc20: low: avg +0.02R (n=370) | mid: avg -0.10R (n=369) | high: avg +0.03R (n=369)
- bbw_ratio: low: avg +0.01R (n=370) | mid: avg -0.08R (n=369) | high: avg +0.01R (n=369)
- obv_trend: low: avg -0.07R (n=370) | mid: avg +0.03R (n=369) | high: avg -0.01R (n=369)
- sector_rank: low: avg -0.05R (n=369) | mid: avg -0.04R (n=369) | high: avg +0.04R (n=369)
- ret63: low: avg -0.16R (n=370) | mid: avg +0.02R (n=369) | high: avg +0.09R (n=369)

### All signals vs only the top 3 per day by score
- MID: all 142 trades · win 30% · avg +0.01R · PF 1.03 · maxDD -13.8R · hold 83d | top3 98 trades · win 29% · avg -0.03R · PF 0.93 · maxDD -13.3R · hold 86d
- SHORT: all 902 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -64.4R · hold 38d | top3 432 trades · win 42% · avg +0.03R · PF 1.05 · maxDD -34.6R · hold 37d
- SWING: all 64 trades · win 38% · avg -0.07R · PF 0.89 · maxDD -14.5R · hold 10d | top3 64 trades · win 38% · avg -0.07R · PF 0.89 · maxDD -13.7R · hold 10d

## Variant: tight_targets
Signals 1216 · not taken (gap) 36 · unfinished 72 · blocked by market filter 7874 · cooldown 3223 · blocked by sector filter 303

### Per setup (net of costs)
- **20-day breakout**: 71 trades · win 48% · avg +0.05R · PF 1.11 · maxDD -6.8R · hold 8d → _marginal - could be noise_
- **Any uptrend stock (baseline)**: 4571 trades · win 42% · avg -0.12R · PF 0.80 · maxDD -635.2R · hold 9d → _no edge / negative_
- **Momentum leader**: 902 trades · win 41% · avg -0.00R · PF 0.99 · maxDD -56.5R · hold 35d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 135 trades · win 31% · avg +0.05R · PF 1.12 · maxDD -7.8R · hold 77d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 30 trades · win 40% · avg -0.04R · PF 0.94 · maxDD -6.8R · hold 7d | second 41 trades · win 54% · avg +0.12R · PF 1.26 · maxDD -4.0R · hold 8d
- Any uptrend stock (baseline): first 2370 trades · win 42% · avg -0.10R · PF 0.83 · maxDD -316.0R · hold 9d | second 2201 trades · win 42% · avg -0.14R · PF 0.77 · maxDD -364.8R · hold 9d
- Momentum leader: first 401 trades · win 45% · avg +0.09R · PF 1.19 · maxDD -35.4R · hold 38d | second 501 trades · win 38% · avg -0.08R · PF 0.86 · maxDD -55.4R · hold 33d
- Weekly breakout (Stage 2): first 37 trades · win 35% · avg +0.14R · PF 1.35 · maxDD -5.5R · hold 79d | second 98 trades · win 30% · avg +0.02R · PF 1.04 · maxDD -7.8R · hold 76d

### By market state
- MID / BULL: 97 trades · win 29% · avg +0.06R · PF 1.13 · maxDD -7.8R · hold 73d
- MID / NEUTRAL: 38 trades · win 37% · avg +0.04R · PF 1.09 · maxDD -4.8R · hold 87d
- SHORT / BULL: 902 trades · win 41% · avg -0.00R · PF 0.99 · maxDD -56.5R · hold 35d
- SWING / BULL: 54 trades · win 46% · avg +0.00R · PF 1.00 · maxDD -10.6R · hold 8d
- SWING / NEUTRAL: 17 trades · win 53% · avg +0.22R · PF 1.45 · maxDD -3.3R · hold 7d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.07R (n=45) | mid score: avg -0.07R (n=45) | high score: avg +0.16R (n=45)
- SHORT: low score: avg -0.10R (n=301) | mid score: avg +0.03R (n=300) | high score: avg +0.06R (n=301)
- SWING: low score: avg -0.11R (n=24) | mid score: avg +0.11R (n=23) | high score: avg +0.15R (n=24)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.10R (n=370) | mid: avg +0.06R (n=369) | high: avg +0.05R (n=369)
- acc20: low: avg +0.03R (n=370) | mid: avg -0.07R (n=369) | high: avg +0.05R (n=369)
- bbw_ratio: low: avg +0.03R (n=370) | mid: avg -0.02R (n=369) | high: avg +0.01R (n=369)
- obv_trend: low: avg -0.05R (n=370) | mid: avg +0.07R (n=369) | high: avg -0.00R (n=369)
- sector_rank: low: avg +0.03R (n=369) | mid: avg -0.04R (n=369) | high: avg +0.03R (n=369)
- ret63: low: avg -0.14R (n=370) | mid: avg +0.05R (n=369) | high: avg +0.11R (n=369)

### All signals vs only the top 3 per day by score
- MID: all 135 trades · win 31% · avg +0.05R · PF 1.12 · maxDD -7.8R · hold 77d | top3 91 trades · win 30% · avg -0.00R · PF 0.99 · maxDD -9.0R · hold 78d
- SHORT: all 902 trades · win 41% · avg -0.00R · PF 0.99 · maxDD -56.5R · hold 35d | top3 432 trades · win 44% · avg +0.05R · PF 1.10 · maxDD -36.3R · hold 34d
- SWING: all 71 trades · win 48% · avg +0.05R · PF 1.11 · maxDD -6.8R · hold 8d | top3 71 trades · win 48% · avg +0.05R · PF 1.11 · maxDD -7.9R · hold 8d

## Variant: wide_targets
Signals 1230 · not taken (gap) 38 · unfinished 75 · blocked by market filter 7853 · cooldown 3225 · blocked by sector filter 308

### Per setup (net of costs)
- **20-day breakout**: 70 trades · win 40% · avg +0.04R · PF 1.07 · maxDD -16.6R · hold 11d → _marginal - could be noise_
- **Any uptrend stock (baseline)**: 4527 trades · win 35% · avg -0.14R · PF 0.79 · maxDD -658.2R · hold 12d → _no edge / negative_
- **Momentum leader**: 902 trades · win 39% · avg -0.01R · PF 0.98 · maxDD -69.1R · hold 40d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 145 trades · win 31% · avg +0.03R · PF 1.08 · maxDD -13.9R · hold 89d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 30 trades · win 27% · avg -0.36R · PF 0.49 · maxDD -16.6R · hold 10d | second 40 trades · win 50% · avg +0.34R · PF 1.72 · maxDD -4.9R · hold 12d
- Any uptrend stock (baseline): first 2334 trades · win 35% · avg -0.10R · PF 0.84 · maxDD -311.8R · hold 13d | second 2193 trades · win 34% · avg -0.17R · PF 0.75 · maxDD -408.0R · hold 12d
- Momentum leader: first 401 trades · win 44% · avg +0.08R · PF 1.17 · maxDD -44.7R · hold 42d | second 501 trades · win 35% · avg -0.09R · PF 0.86 · maxDD -69.1R · hold 38d
- Weekly breakout (Stage 2): first 38 trades · win 37% · avg +0.22R · PF 1.52 · maxDD -5.5R · hold 97d | second 107 trades · win 29% · avg -0.03R · PF 0.92 · maxDD -13.9R · hold 87d

### By market state
- MID / BULL: 96 trades · win 27% · avg +0.03R · PF 1.07 · maxDD -12.2R · hold 87d
- MID / NEUTRAL: 49 trades · win 39% · avg +0.04R · PF 1.10 · maxDD -5.1R · hold 95d
- SHORT / BULL: 902 trades · win 39% · avg -0.01R · PF 0.98 · maxDD -69.1R · hold 40d
- SWING / BULL: 54 trades · win 39% · avg +0.05R · PF 1.09 · maxDD -13.6R · hold 11d
- SWING / NEUTRAL: 16 trades · win 44% · avg +0.02R · PF 1.04 · maxDD -5.4R · hold 10d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.09R (n=49) | mid score: avg +0.06R (n=48) | high score: avg -0.05R (n=48)
- SHORT: low score: avg -0.09R (n=301) | mid score: avg +0.02R (n=300) | high score: avg +0.03R (n=301)
- SWING: low score: avg -0.11R (n=24) | mid score: avg -0.12R (n=23) | high score: avg +0.37R (n=23)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.08R (n=373) | mid: avg +0.03R (n=372) | high: avg +0.05R (n=372)
- acc20: low: avg +0.03R (n=373) | mid: avg -0.09R (n=372) | high: avg +0.06R (n=372)
- bbw_ratio: low: avg +0.04R (n=373) | mid: avg -0.06R (n=372) | high: avg +0.01R (n=372)
- obv_trend: low: avg -0.06R (n=373) | mid: avg +0.04R (n=372) | high: avg +0.02R (n=372)
- sector_rank: low: avg -0.02R (n=372) | mid: avg -0.05R (n=372) | high: avg +0.07R (n=372)
- ret63: low: avg -0.15R (n=373) | mid: avg +0.04R (n=372) | high: avg +0.10R (n=372)

### All signals vs only the top 3 per day by score
- MID: all 145 trades · win 31% · avg +0.03R · PF 1.08 · maxDD -13.9R · hold 89d | top3 99 trades · win 30% · avg -0.05R · PF 0.88 · maxDD -16.6R · hold 93d
- SHORT: all 902 trades · win 39% · avg -0.01R · PF 0.98 · maxDD -69.1R · hold 40d | top3 432 trades · win 42% · avg +0.05R · PF 1.09 · maxDD -34.8R · hold 39d
- SWING: all 70 trades · win 40% · avg +0.04R · PF 1.07 · maxDD -16.6R · hold 11d | top3 70 trades · win 40% · avg +0.04R · PF 1.07 · maxDD -16.0R · hold 11d

## Variant: tight_stop
Signals 1241 · not taken (gap) 37 · unfinished 75 · blocked by market filter 7867 · cooldown 3224 · blocked by sector filter 314

### Per setup (net of costs)
- **20-day breakout**: 85 trades · win 34% · avg -0.24R · PF 0.70 · maxDD -25.9R · hold 6d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4561 trades · win 28% · avg -0.13R · PF 0.84 · maxDD -679.2R · hold 8d → _no edge / negative_
- **Momentum leader**: 902 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -64.4R · hold 38d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 142 trades · win 30% · avg +0.01R · PF 1.03 · maxDD -13.8R · hold 83d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 33 trades · win 21% · avg -0.70R · PF 0.35 · maxDD -25.3R · hold 6d | second 52 trades · win 42% · avg +0.05R · PF 1.08 · maxDD -8.2R · hold 7d
- Any uptrend stock (baseline): first 2358 trades · win 29% · avg -0.14R · PF 0.82 · maxDD -429.8R · hold 9d | second 2203 trades · win 27% · avg -0.12R · PF 0.85 · maxDD -435.4R · hold 8d
- Momentum leader: first 401 trades · win 44% · avg +0.06R · PF 1.12 · maxDD -42.3R · hold 41d | second 501 trades · win 36% · avg -0.08R · PF 0.86 · maxDD -64.4R · hold 35d
- Weekly breakout (Stage 2): first 40 trades · win 35% · avg +0.16R · PF 1.39 · maxDD -5.6R · hold 89d | second 102 trades · win 28% · avg -0.04R · PF 0.90 · maxDD -13.8R · hold 81d

### By market state
- MID / BULL: 97 trades · win 27% · avg +0.04R · PF 1.08 · maxDD -8.9R · hold 80d
- MID / NEUTRAL: 45 trades · win 38% · avg -0.04R · PF 0.91 · maxDD -7.3R · hold 91d
- SHORT / BULL: 902 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -64.4R · hold 38d
- SWING / BULL: 61 trades · win 34% · avg -0.16R · PF 0.77 · maxDD -18.8R · hold 7d
- SWING / NEUTRAL: 24 trades · win 33% · avg -0.44R · PF 0.59 · maxDD -15.9R · hold 6d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.11R (n=48) | mid score: avg -0.05R (n=47) | high score: avg -0.03R (n=47)
- SHORT: low score: avg -0.11R (n=301) | mid score: avg +0.02R (n=300) | high score: avg +0.03R (n=301)
- SWING: low score: avg -0.22R (n=29) | mid score: avg -0.41R (n=28) | high score: avg -0.09R (n=28)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.14R (n=377) | mid: avg -0.01R (n=376) | high: avg +0.06R (n=376)
- acc20: low: avg +0.03R (n=377) | mid: avg -0.12R (n=376) | high: avg -0.01R (n=376)
- bbw_ratio: low: avg -0.00R (n=377) | mid: avg -0.10R (n=376) | high: avg +0.00R (n=376)
- obv_trend: low: avg -0.09R (n=377) | mid: avg +0.01R (n=376) | high: avg -0.02R (n=376)
- sector_rank: low: avg -0.06R (n=376) | mid: avg -0.05R (n=376) | high: avg +0.02R (n=376)
- ret63: low: avg -0.16R (n=377) | mid: avg +0.02R (n=376) | high: avg +0.05R (n=376)

### All signals vs only the top 3 per day by score
- MID: all 142 trades · win 30% · avg +0.01R · PF 1.03 · maxDD -13.8R · hold 83d | top3 98 trades · win 29% · avg -0.03R · PF 0.93 · maxDD -13.3R · hold 86d
- SHORT: all 902 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -64.4R · hold 38d | top3 432 trades · win 42% · avg +0.03R · PF 1.05 · maxDD -34.6R · hold 37d
- SWING: all 85 trades · win 34% · avg -0.24R · PF 0.70 · maxDD -25.9R · hold 6d | top3 85 trades · win 34% · avg -0.24R · PF 0.70 · maxDD -25.9R · hold 6d

## Variant: wide_stop
Signals 1220 · not taken (gap) 36 · unfinished 75 · blocked by market filter 7856 · cooldown 3224 · blocked by sector filter 303

### Per setup (net of costs)
- **20-day breakout**: 65 trades · win 38% · avg -0.09R · PF 0.82 · maxDD -12.4R · hold 11d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4522 trades · win 42% · avg -0.09R · PF 0.83 · maxDD -461.6R · hold 14d → _no edge / negative_
- **Momentum leader**: 902 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -64.4R · hold 38d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 142 trades · win 30% · avg +0.01R · PF 1.03 · maxDD -13.8R · hold 83d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 25 trades · win 24% · avg -0.30R · PF 0.49 · maxDD -12.4R · hold 11d | second 40 trades · win 48% · avg +0.05R · PF 1.10 · maxDD -5.3R · hold 12d
- Any uptrend stock (baseline): first 2335 trades · win 42% · avg -0.07R · PF 0.86 · maxDD -245.9R · hold 14d | second 2187 trades · win 41% · avg -0.10R · PF 0.80 · maxDD -298.7R · hold 13d
- Momentum leader: first 401 trades · win 44% · avg +0.06R · PF 1.12 · maxDD -42.3R · hold 41d | second 501 trades · win 36% · avg -0.08R · PF 0.86 · maxDD -64.4R · hold 35d
- Weekly breakout (Stage 2): first 37 trades · win 35% · avg +0.12R · PF 1.27 · maxDD -5.6R · hold 87d | second 105 trades · win 29% · avg -0.02R · PF 0.94 · maxDD -13.8R · hold 82d

### By market state
- MID / BULL: 97 trades · win 27% · avg +0.04R · PF 1.08 · maxDD -8.9R · hold 80d
- MID / NEUTRAL: 45 trades · win 38% · avg -0.04R · PF 0.91 · maxDD -7.3R · hold 91d
- SHORT / BULL: 902 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -64.4R · hold 38d
- SWING / BULL: 50 trades · win 40% · avg -0.07R · PF 0.85 · maxDD -11.8R · hold 12d
- SWING / NEUTRAL: 15 trades · win 33% · avg -0.14R · PF 0.74 · maxDD -3.6R · hold 9d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.11R (n=48) | mid score: avg -0.05R (n=47) | high score: avg -0.03R (n=47)
- SHORT: low score: avg -0.11R (n=301) | mid score: avg +0.02R (n=300) | high score: avg +0.03R (n=301)
- SWING: low score: avg -0.32R (n=22) | mid score: avg -0.10R (n=21) | high score: avg +0.16R (n=22)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.13R (n=370) | mid: avg +0.03R (n=369) | high: avg +0.05R (n=370)
- acc20: low: avg +0.02R (n=370) | mid: avg -0.10R (n=369) | high: avg +0.03R (n=370)
- bbw_ratio: low: avg +0.01R (n=370) | mid: avg -0.08R (n=369) | high: avg +0.01R (n=370)
- obv_trend: low: avg -0.07R (n=370) | mid: avg +0.03R (n=369) | high: avg -0.01R (n=370)
- sector_rank: low: avg -0.05R (n=370) | mid: avg -0.04R (n=369) | high: avg +0.04R (n=369)
- ret63: low: avg -0.16R (n=370) | mid: avg +0.02R (n=369) | high: avg +0.08R (n=370)

### All signals vs only the top 3 per day by score
- MID: all 142 trades · win 30% · avg +0.01R · PF 1.03 · maxDD -13.8R · hold 83d | top3 98 trades · win 29% · avg -0.03R · PF 0.93 · maxDD -13.3R · hold 86d
- SHORT: all 902 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -64.4R · hold 38d | top3 432 trades · win 42% · avg +0.03R · PF 1.05 · maxDD -34.6R · hold 37d
- SWING: all 65 trades · win 38% · avg -0.09R · PF 0.82 · maxDD -12.4R · hold 11d | top3 65 trades · win 38% · avg -0.09R · PF 0.82 · maxDD -12.4R · hold 11d

## Variant: no_extra_filters
Signals 2243 · not taken (gap) 80 · unfinished 117 · blocked by market filter 10388 · cooldown 4198 · blocked by sector filter 0

### Per setup (net of costs)
- **20-day breakout**: 732 trades · win 36% · avg -0.12R · PF 0.81 · maxDD -98.7R · hold 11d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4545 trades · win 36% · avg -0.13R · PF 0.80 · maxDD -645.7R · hold 11d → _no edge / negative_
- **Momentum leader**: 1124 trades · win 38% · avg -0.03R · PF 0.95 · maxDD -109.5R · hold 36d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 190 trades · win 29% · avg -0.03R · PF 0.94 · maxDD -20.6R · hold 81d → _no edge / negative_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 352 trades · win 36% · avg -0.16R · PF 0.75 · maxDD -72.0R · hold 12d | second 380 trades · win 36% · avg -0.10R · PF 0.85 · maxDD -58.3R · hold 10d
- Any uptrend stock (baseline): first 2388 trades · win 37% · avg -0.10R · PF 0.84 · maxDD -304.4R · hold 12d | second 2157 trades · win 36% · avg -0.15R · PF 0.76 · maxDD -384.3R · hold 11d
- Momentum leader: first 480 trades · win 45% · avg +0.10R · PF 1.21 · maxDD -44.3R · hold 40d | second 644 trades · win 34% · avg -0.13R · PF 0.80 · maxDD -109.5R · hold 34d
- Weekly breakout (Stage 2): first 66 trades · win 30% · avg +0.06R · PF 1.13 · maxDD -9.8R · hold 86d | second 124 trades · win 28% · avg -0.07R · PF 0.85 · maxDD -20.6R · hold 78d

### By market state
- MID / BULL: 134 trades · win 27% · avg -0.02R · PF 0.95 · maxDD -12.9R · hold 78d
- MID / NEUTRAL: 56 trades · win 34% · avg -0.03R · PF 0.93 · maxDD -11.8R · hold 86d
- SHORT / BULL: 1124 trades · win 38% · avg -0.03R · PF 0.95 · maxDD -109.5R · hold 36d
- SWING / BULL: 519 trades · win 36% · avg -0.14R · PF 0.78 · maxDD -71.9R · hold 11d
- SWING / NEUTRAL: 213 trades · win 36% · avg -0.09R · PF 0.87 · maxDD -43.4R · hold 10d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.00R (n=64) | mid score: avg -0.02R (n=63) | high score: avg -0.06R (n=63)
- SHORT: low score: avg -0.09R (n=375) | mid score: avg +0.04R (n=374) | high score: avg -0.04R (n=375)
- SWING: low score: avg -0.15R (n=244) | mid score: avg -0.27R (n=244) | high score: avg +0.05R (n=244)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.09R (n=682) | mid: avg -0.14R (n=682) | high: avg +0.05R (n=682)
- acc20: low: avg -0.03R (n=682) | mid: avg -0.10R (n=682) | high: avg -0.06R (n=682)
- bbw_ratio: low: avg -0.02R (n=682) | mid: avg -0.13R (n=682) | high: avg -0.04R (n=682)
- obv_trend: low: avg -0.07R (n=682) | mid: avg -0.11R (n=682) | high: avg -0.01R (n=682)
- ret63: low: avg -0.22R (n=682) | mid: avg -0.02R (n=682) | high: avg +0.06R (n=682)

### All signals vs only the top 3 per day by score
- MID: all 190 trades · win 29% · avg -0.03R · PF 0.94 · maxDD -20.6R · hold 81d | top3 109 trades · win 28% · avg -0.08R · PF 0.83 · maxDD -15.9R · hold 83d
- SHORT: all 1124 trades · win 38% · avg -0.03R · PF 0.95 · maxDD -109.5R · hold 36d | top3 439 trades · win 42% · avg +0.05R · PF 1.09 · maxDD -48.0R · hold 35d
- SWING: all 732 trades · win 36% · avg -0.12R · PF 0.81 · maxDD -98.7R · hold 11d | top3 525 trades · win 38% · avg -0.06R · PF 0.91 · maxDD -39.1R · hold 10d

## Variant: old_rules
Signals 2564 · not taken (gap) 84 · unfinished 114 · blocked by market filter 6439 · cooldown 5660 · blocked by sector filter 640

### Per setup (net of costs)
- **20-day breakout**: 56 trades · win 39% · avg -0.06R · PF 0.90 · maxDD -13.4R · hold 10d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4545 trades · win 36% · avg -0.13R · PF 0.80 · maxDD -645.7R · hold 11d → _no edge / negative_
- **Momentum leader**: 1352 trades · win 38% · avg -0.06R · PF 0.89 · maxDD -161.3R · hold 36d → _no edge / negative_
- **Pullback to 20-EMA**: 816 trades · win 34% · avg -0.15R · PF 0.78 · maxDD -140.9R · hold 8d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 142 trades · win 30% · avg +0.01R · PF 1.03 · maxDD -13.8R · hold 83d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 21 trades · win 19% · avg -0.45R · PF 0.43 · maxDD -13.4R · hold 8d | second 35 trades · win 51% · avg +0.18R · PF 1.37 · maxDD -4.9R · hold 11d
- Any uptrend stock (baseline): first 2357 trades · win 37% · avg -0.10R · PF 0.85 · maxDD -304.4R · hold 12d | second 2188 trades · win 36% · avg -0.16R · PF 0.76 · maxDD -394.6R · hold 11d
- Momentum leader: first 653 trades · win 38% · avg -0.13R · PF 0.77 · maxDD -161.3R · hold 37d | second 699 trades · win 39% · avg +0.00R · PF 1.00 · maxDD -77.0R · hold 35d
- Pullback to 20-EMA: first 380 trades · win 31% · avg -0.20R · PF 0.72 · maxDD -87.4R · hold 8d | second 436 trades · win 37% · avg -0.10R · PF 0.84 · maxDD -66.0R · hold 8d
- Weekly breakout (Stage 2): first 37 trades · win 35% · avg +0.12R · PF 1.27 · maxDD -5.6R · hold 87d | second 105 trades · win 29% · avg -0.02R · PF 0.94 · maxDD -13.8R · hold 82d

### By market state
- MID / BULL: 97 trades · win 27% · avg +0.04R · PF 1.08 · maxDD -8.9R · hold 80d
- MID / NEUTRAL: 45 trades · win 38% · avg -0.04R · PF 0.91 · maxDD -7.3R · hold 91d
- SHORT / BULL: 785 trades · win 40% · avg -0.00R · PF 1.00 · maxDD -57.7R · hold 38d
- SHORT / NEUTRAL: 564 trades · win 36% · avg -0.14R · PF 0.77 · maxDD -125.4R · hold 34d
- SHORT / UNKNOWN: 3 trades · win 0% · avg -1.24R · PF 0.00 · maxDD -2.7R · hold 40d
- SWING / BULL: 586 trades · win 31% · avg -0.23R · PF 0.68 · maxDD -154.8R · hold 8d
- SWING / NEUTRAL: 286 trades · win 42% · avg +0.03R · PF 1.05 · maxDD -38.3R · hold 8d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.11R (n=48) | mid score: avg -0.05R (n=47) | high score: avg -0.03R (n=47)
- SHORT: low score: avg -0.17R (n=451) | mid score: avg -0.04R (n=450) | high score: avg +0.02R (n=451)
- SWING: low score: avg -0.24R (n=291) | mid score: avg -0.09R (n=290) | high score: avg -0.10R (n=291)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.15R (n=789) | mid: avg -0.12R (n=788) | high: avg +0.01R (n=789)
- acc20: low: avg -0.12R (n=789) | mid: avg -0.06R (n=788) | high: avg -0.08R (n=789)
- bbw_ratio: low: avg -0.11R (n=789) | mid: avg -0.08R (n=788) | high: avg -0.08R (n=789)
- obv_trend: low: avg -0.04R (n=789) | mid: avg -0.14R (n=788) | high: avg -0.09R (n=789)
- room_r: low: avg -0.19R (n=271) | mid: avg -0.11R (n=271) | high: avg -0.15R (n=271)
- sector_rank: low: avg -0.10R (n=787) | mid: avg -0.14R (n=786) | high: avg -0.02R (n=787)
- ret63: low: avg -0.16R (n=789) | mid: avg -0.02R (n=788) | high: avg -0.08R (n=789)

### All signals vs only the top 3 per day by score
- MID: all 142 trades · win 30% · avg +0.01R · PF 1.03 · maxDD -13.8R · hold 83d | top3 98 trades · win 29% · avg -0.03R · PF 0.93 · maxDD -13.3R · hold 86d
- SHORT: all 1352 trades · win 38% · avg -0.06R · PF 0.89 · maxDD -161.3R · hold 36d | top3 700 trades · win 41% · avg -0.02R · PF 0.96 · maxDD -64.7R · hold 37d
- SWING: all 872 trades · win 35% · avg -0.14R · PF 0.79 · maxDD -145.7R · hold 8d | top3 534 trades · win 35% · avg -0.14R · PF 0.79 · maxDD -93.7R · hold 8d

## Variant comparison (average R net, all live setups, first half | second half)
- base: overall -0.018R (1108 trades) | +0.017R | -0.053R
- tight_targets: overall +0.006R (1108 trades) | +0.062R | -0.050R
- wide_targets: overall -0.002R (1117 trades) | +0.055R | -0.055R
- tight_stop: overall -0.032R (1129 trades) | -0.004R | -0.059R
- wide_stop: overall -0.019R (1109 trades) | +0.022R | -0.061R
- no_extra_filters: overall -0.063R (2046 trades) | -0.019R | -0.106R
- old_rules: overall -0.088R (2366 trades) | -0.162R | -0.015R

Pick a variant only if it beats `base` in BOTH halves; otherwise the difference is probably noise.
