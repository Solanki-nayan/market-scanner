# Backtest report

Universe: 491 stocks · 2024-12-10 to 2026-12-10 · costs 0.30% per round trip

**Read this first:** the universe is today's Nifty 500 (survivorship bias flatters the numbers), LONG ideas cannot be backtested, MID is evaluated on weekly closes, and same-day signals are correlated. Use this to find setups that do NOT work, not as proof that one does.

## Variant: base
Signals 1247 · not taken (gap) 38 · unfinished 111 · blocked by market filter 7834 · cooldown 3255 · blocked by sector filter 300

### Per setup (net of costs)
- **20-day breakout**: 65 trades · win 40% · avg -0.03R · PF 0.95 · maxDD -14.5R · hold 10d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4534 trades · win 37% · avg -0.13R · PF 0.79 · maxDD -675.3R · hold 11d → _no edge / negative_
- **Momentum leader**: 897 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -66.1R · hold 37d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 136 trades · win 31% · avg +0.03R · PF 1.06 · maxDD -13.8R · hold 85d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 25 trades · win 24% · avg -0.37R · PF 0.51 · maxDD -14.5R · hold 9d | second 40 trades · win 50% · avg +0.18R · PF 1.38 · maxDD -4.9R · hold 10d
- Any uptrend stock (baseline): first 2321 trades · win 37% · avg -0.14R · PF 0.77 · maxDD -349.9R · hold 12d | second 2213 trades · win 37% · avg -0.12R · PF 0.81 · maxDD -376.9R · hold 11d
- Momentum leader: first 428 trades · win 44% · avg +0.06R · PF 1.13 · maxDD -36.0R · hold 40d | second 469 trades · win 36% · avg -0.09R · PF 0.86 · maxDD -66.1R · hold 35d
- Weekly breakout (Stage 2): first 34 trades · win 38% · avg +0.24R · PF 1.67 · maxDD -4.5R · hold 97d | second 102 trades · win 28% · avg -0.04R · PF 0.90 · maxDD -13.8R · hold 81d

### By market state
- MID / BULL: 91 trades · win 27% · avg +0.06R · PF 1.14 · maxDD -8.9R · hold 82d
- MID / NEUTRAL: 45 trades · win 38% · avg -0.04R · PF 0.91 · maxDD -7.3R · hold 91d
- SHORT / BULL: 897 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -66.1R · hold 37d
- SWING / BULL: 50 trades · win 40% · avg -0.02R · PF 0.96 · maxDD -12.2R · hold 10d
- SWING / NEUTRAL: 15 trades · win 40% · avg -0.06R · PF 0.90 · maxDD -4.3R · hold 8d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.09R (n=46) | mid score: avg +0.01R (n=45) | high score: avg -0.03R (n=45)
- SHORT: low score: avg -0.11R (n=299) | mid score: avg +0.00R (n=299) | high score: avg +0.06R (n=299)
- SWING: low score: avg -0.30R (n=22) | mid score: avg -0.04R (n=21) | high score: avg +0.24R (n=22)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.09R (n=366) | mid: avg +0.02R (n=366) | high: avg +0.04R (n=366)
- acc20: low: avg +0.03R (n=366) | mid: avg -0.09R (n=366) | high: avg +0.02R (n=366)
- bbw_ratio: low: avg +0.02R (n=366) | mid: avg -0.04R (n=366) | high: avg -0.02R (n=366)
- obv_trend: low: avg -0.06R (n=366) | mid: avg +0.05R (n=366) | high: avg -0.02R (n=366)
- sector_rank: low: avg -0.06R (n=366) | mid: avg -0.02R (n=365) | high: avg +0.05R (n=366)
- ret63: low: avg -0.15R (n=366) | mid: avg +0.06R (n=366) | high: avg +0.06R (n=366)

### All signals vs only the top 3 per day by score
- MID: all 136 trades · win 31% · avg +0.03R · PF 1.06 · maxDD -13.8R · hold 85d | top3 95 trades · win 29% · avg -0.01R · PF 0.98 · maxDD -13.3R · hold 87d
- SHORT: all 897 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -66.1R · hold 37d | top3 424 trades · win 43% · avg +0.04R · PF 1.07 · maxDD -35.8R · hold 37d
- SWING: all 65 trades · win 40% · avg -0.03R · PF 0.95 · maxDD -14.5R · hold 10d | top3 65 trades · win 40% · avg -0.03R · PF 0.95 · maxDD -13.7R · hold 10d

## Variant: tight_targets
Signals 1245 · not taken (gap) 37 · unfinished 108 · blocked by market filter 7854 · cooldown 3253 · blocked by sector filter 299

### Per setup (net of costs)
- **20-day breakout**: 73 trades · win 49% · avg +0.08R · PF 1.17 · maxDD -6.8R · hold 8d → _marginal - could be noise_
- **Any uptrend stock (baseline)**: 4564 trades · win 43% · avg -0.11R · PF 0.81 · maxDD -594.4R · hold 9d → _no edge / negative_
- **Momentum leader**: 898 trades · win 41% · avg -0.00R · PF 1.00 · maxDD -56.8R · hold 35d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 129 trades · win 31% · avg +0.05R · PF 1.12 · maxDD -7.8R · hold 79d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 30 trades · win 40% · avg -0.03R · PF 0.95 · maxDD -6.8R · hold 7d | second 43 trades · win 56% · avg +0.16R · PF 1.37 · maxDD -4.0R · hold 8d
- Any uptrend stock (baseline): first 2335 trades · win 42% · avg -0.11R · PF 0.81 · maxDD -293.2R · hold 9d | second 2229 trades · win 43% · avg -0.11R · PF 0.82 · maxDD -333.2R · hold 9d
- Momentum leader: first 435 trades · win 45% · avg +0.08R · PF 1.17 · maxDD -31.6R · hold 38d | second 463 trades · win 38% · avg -0.08R · PF 0.87 · maxDD -55.6R · hold 32d
- Weekly breakout (Stage 2): first 31 trades · win 35% · avg +0.16R · PF 1.44 · maxDD -4.5R · hold 88d | second 98 trades · win 30% · avg +0.02R · PF 1.04 · maxDD -7.8R · hold 76d

### By market state
- MID / BULL: 91 trades · win 29% · avg +0.06R · PF 1.14 · maxDD -7.8R · hold 76d
- MID / NEUTRAL: 38 trades · win 37% · avg +0.04R · PF 1.09 · maxDD -4.8R · hold 87d
- SHORT / BULL: 898 trades · win 41% · avg -0.00R · PF 1.00 · maxDD -56.8R · hold 35d
- SWING / BULL: 56 trades · win 48% · avg +0.04R · PF 1.08 · maxDD -10.6R · hold 8d
- SWING / NEUTRAL: 17 trades · win 53% · avg +0.22R · PF 1.45 · maxDD -3.3R · hold 7d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.08R (n=43) | mid score: avg -0.08R (n=43) | high score: avg +0.16R (n=43)
- SHORT: low score: avg -0.10R (n=300) | mid score: avg +0.01R (n=299) | high score: avg +0.08R (n=299)
- SWING: low score: avg -0.06R (n=25) | mid score: avg +0.16R (n=24) | high score: avg +0.15R (n=24)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.08R (n=367) | mid: avg +0.07R (n=366) | high: avg +0.04R (n=367)
- acc20: low: avg +0.04R (n=367) | mid: avg -0.07R (n=366) | high: avg +0.06R (n=367)
- bbw_ratio: low: avg +0.04R (n=367) | mid: avg +0.01R (n=366) | high: avg -0.02R (n=367)
- obv_trend: low: avg -0.03R (n=367) | mid: avg +0.07R (n=366) | high: avg -0.01R (n=367)
- sector_rank: low: avg +0.01R (n=367) | mid: avg -0.03R (n=366) | high: avg +0.05R (n=366)
- ret63: low: avg -0.14R (n=367) | mid: avg +0.08R (n=366) | high: avg +0.09R (n=367)

### All signals vs only the top 3 per day by score
- MID: all 129 trades · win 31% · avg +0.05R · PF 1.12 · maxDD -7.8R · hold 79d | top3 88 trades · win 30% · avg -0.01R · PF 0.98 · maxDD -9.0R · hold 79d
- SHORT: all 898 trades · win 41% · avg -0.00R · PF 1.00 · maxDD -56.8R · hold 35d | top3 425 trades · win 44% · avg +0.06R · PF 1.11 · maxDD -36.3R · hold 34d
- SWING: all 73 trades · win 49% · avg +0.08R · PF 1.17 · maxDD -6.8R · hold 8d | top3 73 trades · win 49% · avg +0.08R · PF 1.17 · maxDD -7.9R · hold 8d

## Variant: wide_targets
Signals 1258 · not taken (gap) 39 · unfinished 113 · blocked by market filter 7833 · cooldown 3256 · blocked by sector filter 304

### Per setup (net of costs)
- **20-day breakout**: 70 trades · win 41% · avg +0.05R · PF 1.09 · maxDD -16.6R · hold 11d → _marginal - could be noise_
- **Any uptrend stock (baseline)**: 4519 trades · win 35% · avg -0.14R · PF 0.79 · maxDD -692.0R · hold 12d → _no edge / negative_
- **Momentum leader**: 897 trades · win 39% · avg -0.01R · PF 0.99 · maxDD -70.2R · hold 39d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 139 trades · win 32% · avg +0.04R · PF 1.10 · maxDD -13.9R · hold 91d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 29 trades · win 28% · avg -0.37R · PF 0.49 · maxDD -16.6R · hold 10d | second 41 trades · win 51% · avg +0.35R · PF 1.76 · maxDD -4.9R · hold 12d
- Any uptrend stock (baseline): first 2309 trades · win 35% · avg -0.15R · PF 0.76 · maxDD -374.3R · hold 13d | second 2210 trades · win 35% · avg -0.12R · PF 0.81 · maxDD -390.7R · hold 12d
- Momentum leader: first 416 trades · win 44% · avg +0.09R · PF 1.18 · maxDD -40.7R · hold 42d | second 481 trades · win 35% · avg -0.09R · PF 0.86 · maxDD -70.2R · hold 37d
- Weekly breakout (Stage 2): first 36 trades · win 39% · avg +0.28R · PF 1.80 · maxDD -4.5R · hold 108d | second 103 trades · win 29% · avg -0.04R · PF 0.90 · maxDD -13.9R · hold 85d

### By market state
- MID / BULL: 90 trades · win 28% · avg +0.04R · PF 1.10 · maxDD -12.2R · hold 89d
- MID / NEUTRAL: 49 trades · win 39% · avg +0.04R · PF 1.10 · maxDD -5.1R · hold 95d
- SHORT / BULL: 897 trades · win 39% · avg -0.01R · PF 0.99 · maxDD -70.2R · hold 39d
- SWING / BULL: 53 trades · win 40% · avg +0.05R · PF 1.09 · maxDD -13.6R · hold 11d
- SWING / NEUTRAL: 17 trades · win 47% · avg +0.06R · PF 1.11 · maxDD -5.4R · hold 11d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.08R (n=47) | mid score: avg +0.09R (n=46) | high score: avg -0.05R (n=46)
- SHORT: low score: avg -0.10R (n=299) | mid score: avg +0.02R (n=299) | high score: avg +0.06R (n=299)
- SWING: low score: avg -0.04R (n=24) | mid score: avg -0.12R (n=23) | high score: avg +0.32R (n=23)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.04R (n=369) | mid: avg +0.02R (n=368) | high: avg +0.03R (n=369)
- acc20: low: avg +0.04R (n=369) | mid: avg -0.09R (n=368) | high: avg +0.06R (n=369)
- bbw_ratio: low: avg +0.05R (n=369) | mid: avg -0.02R (n=368) | high: avg -0.02R (n=369)
- obv_trend: low: avg -0.05R (n=369) | mid: avg +0.06R (n=368) | high: avg +0.01R (n=369)
- sector_rank: low: avg -0.03R (n=369) | mid: avg -0.05R (n=368) | high: avg +0.09R (n=368)
- ret63: low: avg -0.14R (n=369) | mid: avg +0.07R (n=368) | high: avg +0.08R (n=369)

### All signals vs only the top 3 per day by score
- MID: all 139 trades · win 32% · avg +0.04R · PF 1.10 · maxDD -13.9R · hold 91d | top3 96 trades · win 31% · avg -0.03R · PF 0.92 · maxDD -16.6R · hold 94d
- SHORT: all 897 trades · win 39% · avg -0.01R · PF 0.99 · maxDD -70.2R · hold 39d | top3 424 trades · win 42% · avg +0.06R · PF 1.10 · maxDD -35.4R · hold 39d
- SWING: all 70 trades · win 41% · avg +0.05R · PF 1.09 · maxDD -16.6R · hold 11d | top3 70 trades · win 41% · avg +0.05R · PF 1.09 · maxDD -16.0R · hold 11d

## Variant: tight_stop
Signals 1269 · not taken (gap) 38 · unfinished 112 · blocked by market filter 7847 · cooldown 3255 · blocked by sector filter 310

### Per setup (net of costs)
- **20-day breakout**: 86 trades · win 36% · avg -0.20R · PF 0.75 · maxDD -25.9R · hold 6d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4546 trades · win 28% · avg -0.16R · PF 0.80 · maxDD -798.4R · hold 8d → _no edge / negative_
- **Momentum leader**: 897 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -66.1R · hold 37d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 136 trades · win 31% · avg +0.03R · PF 1.06 · maxDD -13.8R · hold 85d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 33 trades · win 24% · avg -0.63R · PF 0.41 · maxDD -25.3R · hold 6d | second 53 trades · win 43% · avg +0.07R · PF 1.11 · maxDD -8.2R · hold 6d
- Any uptrend stock (baseline): first 2328 trades · win 28% · avg -0.12R · PF 0.85 · maxDD -365.1R · hold 9d | second 2218 trades · win 28% · avg -0.20R · PF 0.75 · maxDD -523.5R · hold 8d
- Momentum leader: first 435 trades · win 44% · avg +0.06R · PF 1.12 · maxDD -36.0R · hold 40d | second 462 trades · win 36% · avg -0.09R · PF 0.86 · maxDD -66.1R · hold 35d
- Weekly breakout (Stage 2): first 34 trades · win 38% · avg +0.24R · PF 1.67 · maxDD -4.5R · hold 97d | second 102 trades · win 28% · avg -0.04R · PF 0.90 · maxDD -13.8R · hold 81d

### By market state
- MID / BULL: 91 trades · win 27% · avg +0.06R · PF 1.14 · maxDD -8.9R · hold 82d
- MID / NEUTRAL: 45 trades · win 38% · avg -0.04R · PF 0.91 · maxDD -7.3R · hold 91d
- SHORT / BULL: 897 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -66.1R · hold 37d
- SWING / BULL: 62 trades · win 37% · avg -0.11R · PF 0.84 · maxDD -18.8R · hold 6d
- SWING / NEUTRAL: 24 trades · win 33% · avg -0.44R · PF 0.59 · maxDD -15.9R · hold 6d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.09R (n=46) | mid score: avg +0.01R (n=45) | high score: avg -0.03R (n=45)
- SHORT: low score: avg -0.11R (n=299) | mid score: avg +0.00R (n=299) | high score: avg +0.06R (n=299)
- SWING: low score: avg -0.25R (n=29) | mid score: avg -0.29R (n=28) | high score: avg -0.05R (n=29)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.13R (n=373) | mid: avg +0.03R (n=373) | high: avg +0.02R (n=373)
- acc20: low: avg +0.05R (n=373) | mid: avg -0.11R (n=373) | high: avg -0.02R (n=373)
- bbw_ratio: low: avg +0.01R (n=373) | mid: avg -0.09R (n=373) | high: avg +0.00R (n=373)
- obv_trend: low: avg -0.07R (n=373) | mid: avg +0.03R (n=373) | high: avg -0.03R (n=373)
- sector_rank: low: avg -0.07R (n=373) | mid: avg -0.03R (n=372) | high: avg +0.03R (n=373)
- ret63: low: avg -0.15R (n=373) | mid: avg +0.04R (n=373) | high: avg +0.03R (n=373)

### All signals vs only the top 3 per day by score
- MID: all 136 trades · win 31% · avg +0.03R · PF 1.06 · maxDD -13.8R · hold 85d | top3 95 trades · win 29% · avg -0.01R · PF 0.98 · maxDD -13.3R · hold 87d
- SHORT: all 897 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -66.1R · hold 37d | top3 424 trades · win 43% · avg +0.04R · PF 1.07 · maxDD -35.8R · hold 37d
- SWING: all 86 trades · win 36% · avg -0.20R · PF 0.75 · maxDD -25.9R · hold 6d | top3 86 trades · win 36% · avg -0.20R · PF 0.75 · maxDD -25.9R · hold 6d

## Variant: wide_stop
Signals 1247 · not taken (gap) 37 · unfinished 111 · blocked by market filter 7836 · cooldown 3255 · blocked by sector filter 300

### Per setup (net of costs)
- **20-day breakout**: 66 trades · win 41% · avg -0.06R · PF 0.87 · maxDD -12.4R · hold 11d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4517 trades · win 42% · avg -0.09R · PF 0.82 · maxDD -497.6R · hold 14d → _no edge / negative_
- **Momentum leader**: 897 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -66.1R · hold 37d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 136 trades · win 31% · avg +0.03R · PF 1.06 · maxDD -13.8R · hold 85d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 24 trades · win 25% · avg -0.31R · PF 0.49 · maxDD -12.4R · hold 10d | second 42 trades · win 50% · avg +0.08R · PF 1.20 · maxDD -5.3R · hold 12d
- Any uptrend stock (baseline): first 2311 trades · win 42% · avg -0.10R · PF 0.80 · maxDD -273.4R · hold 14d | second 2206 trades · win 43% · avg -0.08R · PF 0.84 · maxDD -285.9R · hold 13d
- Momentum leader: first 416 trades · win 45% · avg +0.07R · PF 1.14 · maxDD -36.0R · hold 40d | second 481 trades · win 36% · avg -0.09R · PF 0.86 · maxDD -66.1R · hold 35d
- Weekly breakout (Stage 2): first 34 trades · win 38% · avg +0.24R · PF 1.67 · maxDD -4.5R · hold 97d | second 102 trades · win 28% · avg -0.04R · PF 0.90 · maxDD -13.8R · hold 81d

### By market state
- MID / BULL: 91 trades · win 27% · avg +0.06R · PF 1.14 · maxDD -8.9R · hold 82d
- MID / NEUTRAL: 45 trades · win 38% · avg -0.04R · PF 0.91 · maxDD -7.3R · hold 91d
- SHORT / BULL: 897 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -66.1R · hold 37d
- SWING / BULL: 50 trades · win 42% · avg -0.05R · PF 0.90 · maxDD -11.8R · hold 12d
- SWING / NEUTRAL: 16 trades · win 38% · avg -0.10R · PF 0.81 · maxDD -3.6R · hold 10d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.09R (n=46) | mid score: avg +0.01R (n=45) | high score: avg -0.03R (n=45)
- SHORT: low score: avg -0.11R (n=299) | mid score: avg +0.00R (n=299) | high score: avg +0.06R (n=299)
- SWING: low score: avg -0.32R (n=22) | mid score: avg -0.07R (n=22) | high score: avg +0.21R (n=22)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.10R (n=367) | mid: avg +0.03R (n=366) | high: avg +0.03R (n=366)
- acc20: low: avg +0.02R (n=367) | mid: avg -0.09R (n=366) | high: avg +0.02R (n=366)
- bbw_ratio: low: avg +0.02R (n=367) | mid: avg -0.05R (n=366) | high: avg -0.02R (n=366)
- obv_trend: low: avg -0.07R (n=367) | mid: avg +0.04R (n=366) | high: avg -0.02R (n=366)
- sector_rank: low: avg -0.06R (n=366) | mid: avg -0.03R (n=366) | high: avg +0.05R (n=366)
- ret63: low: avg -0.15R (n=367) | mid: avg +0.06R (n=366) | high: avg +0.06R (n=366)

### All signals vs only the top 3 per day by score
- MID: all 136 trades · win 31% · avg +0.03R · PF 1.06 · maxDD -13.8R · hold 85d | top3 95 trades · win 29% · avg -0.01R · PF 0.98 · maxDD -13.3R · hold 87d
- SHORT: all 897 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -66.1R · hold 37d | top3 424 trades · win 43% · avg +0.04R · PF 1.07 · maxDD -35.8R · hold 37d
- SWING: all 66 trades · win 41% · avg -0.06R · PF 0.87 · maxDD -12.4R · hold 11d | top3 66 trades · win 41% · avg -0.06R · PF 0.87 · maxDD -12.4R · hold 11d

## Variant: no_extra_filters
Signals 2249 · not taken (gap) 81 · unfinished 153 · blocked by market filter 10349 · cooldown 4183 · blocked by sector filter 0

### Per setup (net of costs)
- **20-day breakout**: 720 trades · win 37% · avg -0.10R · PF 0.84 · maxDD -83.2R · hold 11d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4534 trades · win 37% · avg -0.13R · PF 0.79 · maxDD -675.3R · hold 11d → _no edge / negative_
- **Momentum leader**: 1113 trades · win 39% · avg -0.03R · PF 0.95 · maxDD -110.5R · hold 36d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 182 trades · win 30% · avg -0.01R · PF 0.98 · maxDD -20.6R · hold 82d → _no edge / negative_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 332 trades · win 38% · avg -0.12R · PF 0.80 · maxDD -56.5R · hold 12d | second 388 trades · win 37% · avg -0.08R · PF 0.87 · maxDD -58.3R · hold 10d
- Any uptrend stock (baseline): first 2335 trades · win 37% · avg -0.14R · PF 0.77 · maxDD -349.9R · hold 12d | second 2199 trades · win 37% · avg -0.12R · PF 0.81 · maxDD -376.9R · hold 11d
- Momentum leader: first 514 trades · win 44% · avg +0.09R · PF 1.18 · maxDD -42.1R · hold 40d | second 599 trades · win 34% · avg -0.13R · PF 0.80 · maxDD -110.5R · hold 33d
- Weekly breakout (Stage 2): first 58 trades · win 33% · avg +0.13R · PF 1.32 · maxDD -6.7R · hold 91d | second 124 trades · win 28% · avg -0.07R · PF 0.85 · maxDD -20.6R · hold 78d

### By market state
- MID / BULL: 126 trades · win 28% · avg +0.00R · PF 1.01 · maxDD -12.9R · hold 80d
- MID / NEUTRAL: 56 trades · win 34% · avg -0.03R · PF 0.93 · maxDD -11.8R · hold 86d
- SHORT / BULL: 1113 trades · win 39% · avg -0.03R · PF 0.95 · maxDD -110.5R · hold 36d
- SWING / BULL: 498 trades · win 37% · avg -0.10R · PF 0.83 · maxDD -65.5R · hold 11d
- SWING / NEUTRAL: 222 trades · win 37% · avg -0.09R · PF 0.86 · maxDD -43.4R · hold 11d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.01R (n=61) | mid score: avg +0.02R (n=60) | high score: avg -0.04R (n=61)
- SHORT: low score: avg -0.08R (n=371) | mid score: avg +0.03R (n=371) | high score: avg -0.03R (n=371)
- SWING: low score: avg -0.14R (n=240) | mid score: avg -0.23R (n=240) | high score: avg +0.07R (n=240)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.06R (n=672) | mid: avg -0.14R (n=671) | high: avg +0.05R (n=672)
- acc20: low: avg -0.01R (n=672) | mid: avg -0.08R (n=671) | high: avg -0.06R (n=672)
- bbw_ratio: low: avg -0.01R (n=672) | mid: avg -0.11R (n=671) | high: avg -0.04R (n=672)
- obv_trend: low: avg -0.07R (n=672) | mid: avg -0.07R (n=671) | high: avg -0.02R (n=672)
- ret63: low: avg -0.21R (n=672) | mid: avg -0.00R (n=671) | high: avg +0.05R (n=672)

### All signals vs only the top 3 per day by score
- MID: all 182 trades · win 30% · avg -0.01R · PF 0.98 · maxDD -20.6R · hold 82d | top3 106 trades · win 28% · avg -0.06R · PF 0.87 · maxDD -15.9R · hold 84d
- SHORT: all 1113 trades · win 39% · avg -0.03R · PF 0.95 · maxDD -110.5R · hold 36d | top3 435 trades · win 42% · avg +0.05R · PF 1.09 · maxDD -48.0R · hold 35d
- SWING: all 720 trades · win 37% · avg -0.10R · PF 0.84 · maxDD -83.2R · hold 11d | top3 523 trades · win 39% · avg -0.04R · PF 0.93 · maxDD -38.4R · hold 10d

## Variant: breakeven_1r
Signals 1247 · not taken (gap) 38 · unfinished 109 · blocked by market filter 7834 · cooldown 3255 · blocked by sector filter 300

### Per setup (net of costs)
- **20-day breakout**: 65 trades · win 31% · avg -0.05R · PF 0.90 · maxDD -13.9R · hold 9d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4542 trades · win 30% · avg -0.13R · PF 0.76 · maxDD -673.7R · hold 10d → _no edge / negative_
- **Momentum leader**: 899 trades · win 32% · avg -0.02R · PF 0.95 · maxDD -66.6R · hold 34d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 136 trades · win 28% · avg +0.03R · PF 1.07 · maxDD -13.7R · hold 81d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 25 trades · win 12% · avg -0.46R · PF 0.31 · maxDD -12.2R · hold 8d | second 40 trades · win 42% · avg +0.21R · PF 1.49 · maxDD -3.9R · hold 10d
- Any uptrend stock (baseline): first 2321 trades · win 30% · avg -0.13R · PF 0.77 · maxDD -326.1R · hold 10d | second 2221 trades · win 29% · avg -0.13R · PF 0.76 · maxDD -373.4R · hold 10d
- Momentum leader: first 428 trades · win 36% · avg +0.03R · PF 1.07 · maxDD -29.6R · hold 38d | second 471 trades · win 28% · avg -0.08R · PF 0.85 · maxDD -66.6R · hold 32d
- Weekly breakout (Stage 2): first 34 trades · win 38% · avg +0.24R · PF 1.67 · maxDD -4.5R · hold 97d | second 102 trades · win 25% · avg -0.04R · PF 0.89 · maxDD -13.7R · hold 75d

### By market state
- MID / BULL: 91 trades · win 25% · avg +0.05R · PF 1.12 · maxDD -9.3R · hold 79d
- MID / NEUTRAL: 45 trades · win 33% · avg -0.01R · PF 0.98 · maxDD -6.0R · hold 85d
- SHORT / BULL: 899 trades · win 32% · avg -0.02R · PF 0.95 · maxDD -66.6R · hold 34d
- SWING / BULL: 50 trades · win 32% · avg +0.01R · PF 1.02 · maxDD -9.6R · hold 10d
- SWING / NEUTRAL: 15 trades · win 27% · avg -0.24R · PF 0.64 · maxDD -6.3R · hold 7d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.14R (n=46) | mid score: avg -0.03R (n=45) | high score: avg -0.04R (n=45)
- SHORT: low score: avg -0.12R (n=300) | mid score: avg -0.02R (n=299) | high score: avg +0.06R (n=300)
- SWING: low score: avg -0.23R (n=22) | mid score: avg -0.14R (n=21) | high score: avg +0.21R (n=22)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.06R (n=367) | mid: avg +0.03R (n=366) | high: avg -0.03R (n=367)
- acc20: low: avg +0.05R (n=367) | mid: avg -0.09R (n=366) | high: avg -0.02R (n=367)
- bbw_ratio: low: avg +0.00R (n=367) | mid: avg -0.03R (n=366) | high: avg -0.03R (n=367)
- obv_trend: low: avg -0.00R (n=367) | mid: avg +0.03R (n=366) | high: avg -0.08R (n=367)
- sector_rank: low: avg -0.06R (n=367) | mid: avg -0.01R (n=366) | high: avg +0.02R (n=366)
- ret63: low: avg -0.13R (n=367) | mid: avg +0.04R (n=366) | high: avg +0.03R (n=367)

### All signals vs only the top 3 per day by score
- MID: all 136 trades · win 28% · avg +0.03R · PF 1.07 · maxDD -13.7R · hold 81d | top3 95 trades · win 26% · avg -0.01R · PF 0.97 · maxDD -13.6R · hold 82d
- SHORT: all 899 trades · win 32% · avg -0.02R · PF 0.95 · maxDD -66.6R · hold 34d | top3 426 trades · win 35% · avg +0.02R · PF 1.05 · maxDD -35.5R · hold 34d
- SWING: all 65 trades · win 31% · avg -0.05R · PF 0.90 · maxDD -13.9R · hold 9d | top3 65 trades · win 31% · avg -0.05R · PF 0.90 · maxDD -13.9R · hold 9d

## Variant: breakeven_1_5r
Signals 1247 · not taken (gap) 38 · unfinished 111 · blocked by market filter 7834 · cooldown 3255 · blocked by sector filter 300

### Per setup (net of costs)
- **20-day breakout**: 65 trades · win 38% · avg -0.01R · PF 0.98 · maxDD -13.0R · hold 10d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4534 trades · win 35% · avg -0.13R · PF 0.78 · maxDD -686.7R · hold 11d → _no edge / negative_
- **Momentum leader**: 897 trades · win 36% · avg -0.02R · PF 0.97 · maxDD -67.4R · hold 36d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 136 trades · win 29% · avg +0.02R · PF 1.04 · maxDD -15.2R · hold 84d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 25 trades · win 24% · avg -0.31R · PF 0.55 · maxDD -13.0R · hold 9d | second 40 trades · win 48% · avg +0.18R · PF 1.38 · maxDD -4.9R · hold 10d
- Any uptrend stock (baseline): first 2321 trades · win 35% · avg -0.14R · PF 0.77 · maxDD -342.9R · hold 11d | second 2213 trades · win 35% · avg -0.13R · PF 0.79 · maxDD -371.4R · hold 11d
- Momentum leader: first 428 trades · win 40% · avg +0.05R · PF 1.11 · maxDD -32.9R · hold 39d | second 469 trades · win 32% · avg -0.08R · PF 0.86 · maxDD -67.4R · hold 33d
- Weekly breakout (Stage 2): first 34 trades · win 38% · avg +0.24R · PF 1.67 · maxDD -4.5R · hold 97d | second 102 trades · win 26% · avg -0.06R · PF 0.87 · maxDD -15.2R · hold 80d

### By market state
- MID / BULL: 91 trades · win 26% · avg +0.03R · PF 1.08 · maxDD -10.4R · hold 81d
- MID / NEUTRAL: 45 trades · win 36% · avg -0.02R · PF 0.96 · maxDD -6.4R · hold 90d
- SHORT / BULL: 897 trades · win 36% · avg -0.02R · PF 0.97 · maxDD -67.4R · hold 36d
- SWING / BULL: 50 trades · win 38% · avg +0.01R · PF 1.01 · maxDD -10.7R · hold 10d
- SWING / NEUTRAL: 15 trades · win 40% · avg -0.06R · PF 0.90 · maxDD -4.3R · hold 8d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.10R (n=46) | mid score: avg -0.02R (n=45) | high score: avg -0.03R (n=45)
- SHORT: low score: avg -0.11R (n=299) | mid score: avg -0.01R (n=299) | high score: avg +0.06R (n=299)
- SWING: low score: avg -0.30R (n=22) | mid score: avg -0.04R (n=21) | high score: avg +0.31R (n=22)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.07R (n=366) | mid: avg +0.02R (n=366) | high: avg +0.01R (n=366)
- acc20: low: avg +0.03R (n=366) | mid: avg -0.09R (n=366) | high: avg +0.02R (n=366)
- bbw_ratio: low: avg +0.01R (n=366) | mid: avg -0.03R (n=366) | high: avg -0.02R (n=366)
- obv_trend: low: avg -0.04R (n=366) | mid: avg +0.04R (n=366) | high: avg -0.04R (n=366)
- sector_rank: low: avg -0.06R (n=366) | mid: avg -0.00R (n=365) | high: avg +0.03R (n=366)
- ret63: low: avg -0.15R (n=366) | mid: avg +0.07R (n=366) | high: avg +0.05R (n=366)

### All signals vs only the top 3 per day by score
- MID: all 136 trades · win 29% · avg +0.02R · PF 1.04 · maxDD -15.2R · hold 84d | top3 95 trades · win 28% · avg -0.01R · PF 0.98 · maxDD -13.2R · hold 86d
- SHORT: all 897 trades · win 36% · avg -0.02R · PF 0.97 · maxDD -67.4R · hold 36d | top3 424 trades · win 39% · avg +0.03R · PF 1.05 · maxDD -39.5R · hold 36d
- SWING: all 65 trades · win 38% · avg -0.01R · PF 0.98 · maxDD -13.0R · hold 10d | top3 65 trades · win 38% · avg -0.01R · PF 0.98 · maxDD -12.2R · hold 10d

## Variant: old_rules
Signals 2596 · not taken (gap) 83 · unfinished 165 · blocked by market filter 6437 · cooldown 5685 · blocked by sector filter 641

### Per setup (net of costs)
- **20-day breakout**: 56 trades · win 41% · avg -0.04R · PF 0.93 · maxDD -13.4R · hold 10d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4534 trades · win 37% · avg -0.13R · PF 0.79 · maxDD -675.3R · hold 11d → _no edge / negative_
- **Momentum leader**: 1339 trades · win 39% · avg -0.06R · PF 0.90 · maxDD -148.0R · hold 36d → _no edge / negative_
- **Pullback to 20-EMA**: 817 trades · win 35% · avg -0.14R · PF 0.79 · maxDD -137.0R · hold 8d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 136 trades · win 31% · avg +0.03R · PF 1.06 · maxDD -13.8R · hold 85d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 21 trades · win 24% · avg -0.38R · PF 0.53 · maxDD -13.4R · hold 8d | second 35 trades · win 51% · avg +0.15R · PF 1.32 · maxDD -4.9R · hold 11d
- Any uptrend stock (baseline): first 2321 trades · win 37% · avg -0.14R · PF 0.77 · maxDD -349.9R · hold 12d | second 2213 trades · win 37% · avg -0.12R · PF 0.81 · maxDD -376.9R · hold 11d
- Momentum leader: first 656 trades · win 38% · avg -0.10R · PF 0.82 · maxDD -148.0R · hold 37d | second 683 trades · win 39% · avg -0.01R · PF 0.98 · maxDD -77.0R · hold 35d
- Pullback to 20-EMA: first 387 trades · win 31% · avg -0.21R · PF 0.72 · maxDD -83.4R · hold 8d | second 430 trades · win 38% · avg -0.09R · PF 0.87 · maxDD -61.9R · hold 8d
- Weekly breakout (Stage 2): first 34 trades · win 38% · avg +0.24R · PF 1.67 · maxDD -4.5R · hold 97d | second 102 trades · win 28% · avg -0.04R · PF 0.90 · maxDD -13.8R · hold 81d

### By market state
- MID / BULL: 91 trades · win 27% · avg +0.06R · PF 1.14 · maxDD -8.9R · hold 82d
- MID / NEUTRAL: 45 trades · win 38% · avg -0.04R · PF 0.91 · maxDD -7.3R · hold 91d
- SHORT / BULL: 789 trades · win 40% · avg -0.00R · PF 1.00 · maxDD -57.8R · hold 37d
- SHORT / NEUTRAL: 547 trades · win 36% · avg -0.13R · PF 0.79 · maxDD -113.1R · hold 34d
- SHORT / UNKNOWN: 3 trades · win 0% · avg -1.24R · PF 0.00 · maxDD -2.7R · hold 40d
- SWING / BULL: 583 trades · win 31% · avg -0.23R · PF 0.69 · maxDD -154.8R · hold 8d
- SWING / NEUTRAL: 290 trades · win 42% · avg +0.04R · PF 1.07 · maxDD -39.4R · hold 9d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.09R (n=46) | mid score: avg +0.01R (n=45) | high score: avg -0.03R (n=45)
- SHORT: low score: avg -0.16R (n=447) | mid score: avg -0.03R (n=446) | high score: avg +0.02R (n=446)
- SWING: low score: avg -0.25R (n=291) | mid score: avg -0.06R (n=291) | high score: avg -0.10R (n=291)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.14R (n=783) | mid: avg -0.11R (n=782) | high: avg +0.00R (n=783)
- acc20: low: avg -0.12R (n=783) | mid: avg -0.04R (n=782) | high: avg -0.08R (n=783)
- bbw_ratio: low: avg -0.10R (n=783) | mid: avg -0.07R (n=782) | high: avg -0.07R (n=783)
- obv_trend: low: avg -0.03R (n=783) | mid: avg -0.13R (n=782) | high: avg -0.08R (n=783)
- room_r: low: avg -0.18R (n=272) | mid: avg -0.10R (n=271) | high: avg -0.14R (n=272)
- sector_rank: low: avg -0.09R (n=781) | mid: avg -0.14R (n=780) | high: avg -0.01R (n=781)
- ret63: low: avg -0.15R (n=783) | mid: avg -0.01R (n=782) | high: avg -0.08R (n=783)

### All signals vs only the top 3 per day by score
- MID: all 136 trades · win 31% · avg +0.03R · PF 1.06 · maxDD -13.8R · hold 85d | top3 95 trades · win 29% · avg -0.01R · PF 0.98 · maxDD -13.3R · hold 87d
- SHORT: all 1339 trades · win 39% · avg -0.06R · PF 0.90 · maxDD -148.0R · hold 36d | top3 689 trades · win 41% · avg -0.01R · PF 0.98 · maxDD -58.1R · hold 36d
- SWING: all 873 trades · win 35% · avg -0.14R · PF 0.80 · maxDD -143.4R · hold 8d | top3 535 trades · win 36% · avg -0.13R · PF 0.81 · maxDD -87.5R · hold 8d

## Variant comparison (average R net, all live setups, first half | second half)
- base: overall -0.011R (1098 trades) | +0.031R | -0.053R
- tight_targets: overall +0.011R (1100 trades) | +0.065R | -0.044R
- wide_targets: overall +0.003R (1106 trades) | +0.054R | -0.047R
- tight_stop: overall -0.025R (1119 trades) | +0.013R | -0.062R
- wide_stop: overall -0.013R (1099 trades) | +0.036R | -0.062R
- no_extra_filters: overall -0.052R (2015 trades) | -0.005R | -0.098R
- breakeven_1r: overall -0.020R (1100 trades) | +0.013R | -0.052R
- breakeven_1_5r: overall -0.012R (1098 trades) | +0.032R | -0.056R
- old_rules: overall -0.082R (2348 trades) | -0.142R | -0.023R

Pick a variant only if it beats `base` in BOTH halves; otherwise the difference is probably noise.

## Supply / demand zones (daily candles)

Rules: 6 base candles max, departure >= 1.1 ATR, trend filter on, target 2.0R of zone height, time-out 40 sessions, costs 0.3% round trip. Entry = limit at the zone edge (open if gapped in).
Break-even on a random walk with a 1:2 bracket is a ~33% win rate before costs, so a real edge shows as avg R clearly above 0 in BOTH halves.

### Demand zones (long: tradeable in cash)
- all: 3762 trades | win 32% | avg -84.202R net | target 32% / stop 68% / time-out 1% | held 4 sessions
- first half: 1868 trades | win 31% | avg -0.227R net | target 31% / stop 68% / time-out 1% | held 4 sessions
- second half: 1894 trades | win 33% | avg -167.025R net | target 33% / stop 67% / time-out 1% | held 3 sessions
- score < 55: 209 trades | win 33% | avg +0.223R net | target 32% / stop 65% / time-out 3% | held 8 sessions
- score 55-69: 1727 trades | win 33% | avg -0.200R net | target 32% / stop 67% / time-out 1% | held 4 sessions
- score 70+: 1826 trades | win 32% | avg -173.313R net | target 32% / stop 68% / time-out 0% | held 3 sessions
- zone height < 1 ATR: 2693 trades | win 32% | avg -117.608R net | target 32% / stop 68% / time-out 0% | held 2 sessions
- zone height 1-2 ATR: 1007 trades | win 33% | avg -0.059R net | target 32% / stop 66% / time-out 1% | held 7 sessions
- zone height > 2 ATR: 62 trades | win 34% | avg +0.141R net | target 26% / stop 55% / time-out 19% | held 19 sessions

### Supply zones (short: information only, not tradeable in delivery)
- all: 3619 trades | win 30% | avg -0.278R net | target 30% / stop 69% / time-out 1% | held 4 sessions
- first half: 1806 trades | win 31% | avg -0.257R net | target 30% / stop 69% / time-out 1% | held 4 sessions
- second half: 1813 trades | win 30% | avg -0.299R net | target 30% / stop 70% / time-out 0% | held 3 sessions
- score < 55: 226 trades | win 27% | avg -0.324R net | target 26% / stop 72% / time-out 2% | held 9 sessions
- score 55-69: 2016 trades | win 30% | avg -0.276R net | target 30% / stop 70% / time-out 1% | held 3 sessions
- score 70+: 1377 trades | win 32% | avg -0.274R net | target 31% / stop 68% / time-out 1% | held 3 sessions
- zone height < 1 ATR: 2571 trades | win 31% | avg -0.301R net | target 31% / stop 69% / time-out 0% | held 2 sessions
- zone height 1-2 ATR: 1002 trades | win 30% | avg -0.226R net | target 28% / stop 70% / time-out 2% | held 7 sessions
- zone height > 2 ATR: 46 trades | win 33% | avg -0.115R net | target 28% / stop 65% / time-out 7% | held 16 sessions

**Verdict (demand zones, long side):** Demand zones do NOT beat costs on this data: do not add them as a trading setup.

Caveats: survivorship bias (today's index members), daily data only, zones overlap in time so trades are not independent.
