# Backtest report

Universe: 491 stocks · 2024-12-10 to 2026-12-10 · costs 0.30% per round trip

**Read this first:** the universe is today's Nifty 500 (survivorship bias flatters the numbers), LONG ideas cannot be backtested, MID is evaluated on weekly closes, and same-day signals are correlated. Use this to find setups that do NOT work, not as proof that one does.

## Variant: base
Signals 1248 · not taken (gap) 38 · unfinished 110 · blocked by market filter 7832 · cooldown 3255 · blocked by sector filter 300

### Per setup (net of costs)
- **20-day breakout**: 66 trades · win 39% · avg -0.05R · PF 0.92 · maxDD -14.5R · hold 10d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4535 trades · win 37% · avg -0.13R · PF 0.79 · maxDD -675.3R · hold 11d → _no edge / negative_
- **Momentum leader**: 898 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -67.1R · hold 37d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 136 trades · win 31% · avg +0.03R · PF 1.06 · maxDD -13.8R · hold 85d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 25 trades · win 24% · avg -0.37R · PF 0.51 · maxDD -14.5R · hold 9d | second 41 trades · win 49% · avg +0.15R · PF 1.31 · maxDD -4.9R · hold 10d
- Any uptrend stock (baseline): first 2321 trades · win 37% · avg -0.14R · PF 0.77 · maxDD -349.9R · hold 12d | second 2214 trades · win 37% · avg -0.12R · PF 0.81 · maxDD -376.9R · hold 11d
- Momentum leader: first 428 trades · win 44% · avg +0.06R · PF 1.13 · maxDD -36.0R · hold 40d | second 470 trades · win 36% · avg -0.09R · PF 0.86 · maxDD -67.1R · hold 35d
- Weekly breakout (Stage 2): first 34 trades · win 38% · avg +0.24R · PF 1.67 · maxDD -4.5R · hold 97d | second 102 trades · win 28% · avg -0.04R · PF 0.90 · maxDD -13.8R · hold 81d

### By market state
- MID / BULL: 91 trades · win 27% · avg +0.06R · PF 1.14 · maxDD -8.9R · hold 82d
- MID / NEUTRAL: 45 trades · win 38% · avg -0.04R · PF 0.91 · maxDD -7.3R · hold 91d
- SHORT / BULL: 898 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -67.1R · hold 37d
- SWING / BULL: 51 trades · win 39% · avg -0.04R · PF 0.93 · maxDD -12.2R · hold 10d
- SWING / NEUTRAL: 15 trades · win 40% · avg -0.06R · PF 0.90 · maxDD -4.3R · hold 8d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.09R (n=46) | mid score: avg +0.01R (n=45) | high score: avg -0.03R (n=45)
- SHORT: low score: avg -0.11R (n=300) | mid score: avg -0.00R (n=299) | high score: avg +0.06R (n=299)
- SWING: low score: avg -0.30R (n=22) | mid score: avg -0.08R (n=22) | high score: avg +0.24R (n=22)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.10R (n=367) | mid: avg +0.03R (n=366) | high: avg +0.04R (n=367)
- acc20: low: avg +0.03R (n=367) | mid: avg -0.10R (n=366) | high: avg +0.03R (n=367)
- bbw_ratio: low: avg +0.02R (n=367) | mid: avg -0.05R (n=366) | high: avg -0.01R (n=367)
- obv_trend: low: avg -0.06R (n=367) | mid: avg +0.05R (n=366) | high: avg -0.02R (n=367)
- sector_rank: low: avg -0.06R (n=367) | mid: avg -0.02R (n=366) | high: avg +0.05R (n=366)
- ret63: low: avg -0.15R (n=367) | mid: avg +0.05R (n=366) | high: avg +0.06R (n=367)

### All signals vs only the top 3 per day by score
- MID: all 136 trades · win 31% · avg +0.03R · PF 1.06 · maxDD -13.8R · hold 85d | top3 95 trades · win 29% · avg -0.01R · PF 0.98 · maxDD -13.3R · hold 87d
- SHORT: all 898 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -67.1R · hold 37d | top3 425 trades · win 43% · avg +0.04R · PF 1.07 · maxDD -36.8R · hold 36d
- SWING: all 66 trades · win 39% · avg -0.05R · PF 0.92 · maxDD -14.5R · hold 10d | top3 66 trades · win 39% · avg -0.05R · PF 0.92 · maxDD -13.7R · hold 10d

## Variant: tight_targets
Signals 1246 · not taken (gap) 37 · unfinished 107 · blocked by market filter 7852 · cooldown 3253 · blocked by sector filter 299

### Per setup (net of costs)
- **20-day breakout**: 74 trades · win 49% · avg +0.07R · PF 1.13 · maxDD -6.8R · hold 8d → _marginal - could be noise_
- **Any uptrend stock (baseline)**: 4567 trades · win 43% · avg -0.11R · PF 0.81 · maxDD -594.4R · hold 9d → _no edge / negative_
- **Momentum leader**: 899 trades · win 41% · avg -0.00R · PF 1.00 · maxDD -57.8R · hold 35d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 129 trades · win 31% · avg +0.05R · PF 1.12 · maxDD -7.8R · hold 79d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 30 trades · win 40% · avg -0.03R · PF 0.95 · maxDD -6.8R · hold 7d | second 44 trades · win 55% · avg +0.13R · PF 1.30 · maxDD -4.0R · hold 8d
- Any uptrend stock (baseline): first 2335 trades · win 42% · avg -0.11R · PF 0.81 · maxDD -293.2R · hold 9d | second 2232 trades · win 43% · avg -0.11R · PF 0.82 · maxDD -333.2R · hold 9d
- Momentum leader: first 435 trades · win 45% · avg +0.08R · PF 1.17 · maxDD -31.6R · hold 38d | second 464 trades · win 38% · avg -0.08R · PF 0.86 · maxDD -56.7R · hold 32d
- Weekly breakout (Stage 2): first 31 trades · win 35% · avg +0.16R · PF 1.44 · maxDD -4.5R · hold 88d | second 98 trades · win 30% · avg +0.02R · PF 1.04 · maxDD -7.8R · hold 76d

### By market state
- MID / BULL: 91 trades · win 29% · avg +0.06R · PF 1.14 · maxDD -7.8R · hold 76d
- MID / NEUTRAL: 38 trades · win 37% · avg +0.04R · PF 1.09 · maxDD -4.8R · hold 87d
- SHORT / BULL: 899 trades · win 41% · avg -0.00R · PF 1.00 · maxDD -57.8R · hold 35d
- SWING / BULL: 57 trades · win 47% · avg +0.02R · PF 1.04 · maxDD -10.6R · hold 8d
- SWING / NEUTRAL: 17 trades · win 53% · avg +0.22R · PF 1.45 · maxDD -3.3R · hold 7d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.08R (n=43) | mid score: avg -0.08R (n=43) | high score: avg +0.16R (n=43)
- SHORT: low score: avg -0.10R (n=300) | mid score: avg +0.01R (n=299) | high score: avg +0.08R (n=300)
- SWING: low score: avg -0.06R (n=25) | mid score: avg +0.07R (n=24) | high score: avg +0.20R (n=25)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.09R (n=368) | mid: avg +0.08R (n=367) | high: avg +0.04R (n=367)
- acc20: low: avg +0.04R (n=368) | mid: avg -0.07R (n=367) | high: avg +0.06R (n=367)
- bbw_ratio: low: avg +0.04R (n=368) | mid: avg +0.01R (n=367) | high: avg -0.02R (n=367)
- obv_trend: low: avg -0.03R (n=368) | mid: avg +0.07R (n=367) | high: avg -0.01R (n=367)
- sector_rank: low: avg +0.01R (n=367) | mid: avg -0.03R (n=367) | high: avg +0.05R (n=367)
- ret63: low: avg -0.14R (n=368) | mid: avg +0.07R (n=367) | high: avg +0.09R (n=367)

### All signals vs only the top 3 per day by score
- MID: all 129 trades · win 31% · avg +0.05R · PF 1.12 · maxDD -7.8R · hold 79d | top3 88 trades · win 30% · avg -0.01R · PF 0.98 · maxDD -9.0R · hold 79d
- SHORT: all 899 trades · win 41% · avg -0.00R · PF 1.00 · maxDD -57.8R · hold 35d | top3 426 trades · win 44% · avg +0.06R · PF 1.11 · maxDD -37.1R · hold 34d
- SWING: all 74 trades · win 49% · avg +0.07R · PF 1.13 · maxDD -6.8R · hold 8d | top3 74 trades · win 49% · avg +0.07R · PF 1.13 · maxDD -7.9R · hold 8d

## Variant: wide_targets
Signals 1259 · not taken (gap) 39 · unfinished 112 · blocked by market filter 7831 · cooldown 3256 · blocked by sector filter 304

### Per setup (net of costs)
- **20-day breakout**: 71 trades · win 41% · avg +0.04R · PF 1.06 · maxDD -16.6R · hold 11d → _marginal - could be noise_
- **Any uptrend stock (baseline)**: 4520 trades · win 35% · avg -0.14R · PF 0.79 · maxDD -692.0R · hold 12d → _no edge / negative_
- **Momentum leader**: 898 trades · win 39% · avg -0.01R · PF 0.99 · maxDD -71.3R · hold 39d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 139 trades · win 32% · avg +0.04R · PF 1.10 · maxDD -13.9R · hold 91d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 29 trades · win 28% · avg -0.37R · PF 0.49 · maxDD -16.6R · hold 10d | second 42 trades · win 50% · avg +0.32R · PF 1.67 · maxDD -4.9R · hold 12d
- Any uptrend stock (baseline): first 2309 trades · win 35% · avg -0.15R · PF 0.76 · maxDD -374.3R · hold 13d | second 2211 trades · win 35% · avg -0.12R · PF 0.81 · maxDD -390.7R · hold 12d
- Momentum leader: first 416 trades · win 44% · avg +0.09R · PF 1.18 · maxDD -40.7R · hold 42d | second 482 trades · win 35% · avg -0.09R · PF 0.85 · maxDD -71.3R · hold 37d
- Weekly breakout (Stage 2): first 36 trades · win 39% · avg +0.28R · PF 1.80 · maxDD -4.5R · hold 108d | second 103 trades · win 29% · avg -0.04R · PF 0.90 · maxDD -13.9R · hold 85d

### By market state
- MID / BULL: 90 trades · win 28% · avg +0.04R · PF 1.10 · maxDD -12.2R · hold 89d
- MID / NEUTRAL: 49 trades · win 39% · avg +0.04R · PF 1.10 · maxDD -5.1R · hold 95d
- SHORT / BULL: 898 trades · win 39% · avg -0.01R · PF 0.99 · maxDD -71.3R · hold 39d
- SWING / BULL: 54 trades · win 39% · avg +0.03R · PF 1.05 · maxDD -13.6R · hold 11d
- SWING / NEUTRAL: 17 trades · win 47% · avg +0.06R · PF 1.11 · maxDD -5.4R · hold 11d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.08R (n=47) | mid score: avg +0.09R (n=46) | high score: avg -0.05R (n=46)
- SHORT: low score: avg -0.09R (n=300) | mid score: avg +0.01R (n=299) | high score: avg +0.05R (n=299)
- SWING: low score: avg -0.04R (n=24) | mid score: avg -0.12R (n=23) | high score: avg +0.26R (n=24)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.04R (n=370) | mid: avg +0.02R (n=369) | high: avg +0.03R (n=369)
- acc20: low: avg +0.04R (n=370) | mid: avg -0.09R (n=369) | high: avg +0.06R (n=369)
- bbw_ratio: low: avg +0.05R (n=370) | mid: avg -0.03R (n=369) | high: avg -0.02R (n=369)
- obv_trend: low: avg -0.06R (n=370) | mid: avg +0.05R (n=369) | high: avg +0.01R (n=369)
- sector_rank: low: avg -0.03R (n=369) | mid: avg -0.05R (n=369) | high: avg +0.09R (n=369)
- ret63: low: avg -0.15R (n=370) | mid: avg +0.07R (n=369) | high: avg +0.08R (n=369)

### All signals vs only the top 3 per day by score
- MID: all 139 trades · win 32% · avg +0.04R · PF 1.10 · maxDD -13.9R · hold 91d | top3 96 trades · win 31% · avg -0.03R · PF 0.92 · maxDD -16.6R · hold 94d
- SHORT: all 898 trades · win 39% · avg -0.01R · PF 0.99 · maxDD -71.3R · hold 39d | top3 425 trades · win 42% · avg +0.05R · PF 1.10 · maxDD -36.5R · hold 39d
- SWING: all 71 trades · win 41% · avg +0.04R · PF 1.06 · maxDD -16.6R · hold 11d | top3 71 trades · win 41% · avg +0.04R · PF 1.06 · maxDD -16.0R · hold 11d

## Variant: tight_stop
Signals 1270 · not taken (gap) 38 · unfinished 111 · blocked by market filter 7845 · cooldown 3255 · blocked by sector filter 310

### Per setup (net of costs)
- **20-day breakout**: 87 trades · win 36% · avg -0.21R · PF 0.74 · maxDD -26.3R · hold 6d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4547 trades · win 28% · avg -0.16R · PF 0.80 · maxDD -798.4R · hold 8d → _no edge / negative_
- **Momentum leader**: 898 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -67.1R · hold 37d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 136 trades · win 31% · avg +0.03R · PF 1.06 · maxDD -13.8R · hold 85d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 33 trades · win 24% · avg -0.63R · PF 0.41 · maxDD -25.3R · hold 6d | second 54 trades · win 43% · avg +0.05R · PF 1.08 · maxDD -8.2R · hold 6d
- Any uptrend stock (baseline): first 2328 trades · win 28% · avg -0.12R · PF 0.85 · maxDD -365.1R · hold 9d | second 2219 trades · win 28% · avg -0.20R · PF 0.75 · maxDD -523.5R · hold 8d
- Momentum leader: first 435 trades · win 44% · avg +0.06R · PF 1.12 · maxDD -36.0R · hold 40d | second 463 trades · win 36% · avg -0.09R · PF 0.85 · maxDD -67.1R · hold 35d
- Weekly breakout (Stage 2): first 34 trades · win 38% · avg +0.24R · PF 1.67 · maxDD -4.5R · hold 97d | second 102 trades · win 28% · avg -0.04R · PF 0.90 · maxDD -13.8R · hold 81d

### By market state
- MID / BULL: 91 trades · win 27% · avg +0.06R · PF 1.14 · maxDD -8.9R · hold 82d
- MID / NEUTRAL: 45 trades · win 38% · avg -0.04R · PF 0.91 · maxDD -7.3R · hold 91d
- SHORT / BULL: 898 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -67.1R · hold 37d
- SWING / BULL: 63 trades · win 37% · avg -0.12R · PF 0.82 · maxDD -18.8R · hold 6d
- SWING / NEUTRAL: 24 trades · win 33% · avg -0.44R · PF 0.59 · maxDD -15.9R · hold 6d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.09R (n=46) | mid score: avg +0.01R (n=45) | high score: avg -0.03R (n=45)
- SHORT: low score: avg -0.11R (n=300) | mid score: avg -0.00R (n=299) | high score: avg +0.06R (n=299)
- SWING: low score: avg -0.25R (n=29) | mid score: avg -0.32R (n=29) | high score: avg -0.05R (n=29)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.13R (n=374) | mid: avg +0.03R (n=373) | high: avg +0.02R (n=374)
- acc20: low: avg +0.05R (n=374) | mid: avg -0.11R (n=373) | high: avg -0.02R (n=374)
- bbw_ratio: low: avg +0.01R (n=374) | mid: avg -0.09R (n=373) | high: avg +0.00R (n=374)
- obv_trend: low: avg -0.08R (n=374) | mid: avg +0.03R (n=373) | high: avg -0.03R (n=374)
- sector_rank: low: avg -0.07R (n=374) | mid: avg -0.03R (n=373) | high: avg +0.03R (n=373)
- ret63: low: avg -0.15R (n=374) | mid: avg +0.04R (n=373) | high: avg +0.03R (n=374)

### All signals vs only the top 3 per day by score
- MID: all 136 trades · win 31% · avg +0.03R · PF 1.06 · maxDD -13.8R · hold 85d | top3 95 trades · win 29% · avg -0.01R · PF 0.98 · maxDD -13.3R · hold 87d
- SHORT: all 898 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -67.1R · hold 37d | top3 425 trades · win 43% · avg +0.04R · PF 1.07 · maxDD -36.8R · hold 36d
- SWING: all 87 trades · win 36% · avg -0.21R · PF 0.74 · maxDD -26.3R · hold 6d | top3 87 trades · win 36% · avg -0.21R · PF 0.74 · maxDD -26.3R · hold 6d

## Variant: wide_stop
Signals 1248 · not taken (gap) 37 · unfinished 110 · blocked by market filter 7834 · cooldown 3255 · blocked by sector filter 300

### Per setup (net of costs)
- **20-day breakout**: 67 trades · win 40% · avg -0.08R · PF 0.85 · maxDD -12.4R · hold 11d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4518 trades · win 42% · avg -0.09R · PF 0.82 · maxDD -497.6R · hold 14d → _no edge / negative_
- **Momentum leader**: 898 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -67.1R · hold 37d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 136 trades · win 31% · avg +0.03R · PF 1.06 · maxDD -13.8R · hold 85d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 24 trades · win 25% · avg -0.31R · PF 0.49 · maxDD -12.4R · hold 10d | second 43 trades · win 49% · avg +0.06R · PF 1.13 · maxDD -5.3R · hold 12d
- Any uptrend stock (baseline): first 2311 trades · win 42% · avg -0.10R · PF 0.80 · maxDD -273.4R · hold 14d | second 2207 trades · win 43% · avg -0.08R · PF 0.84 · maxDD -285.9R · hold 13d
- Momentum leader: first 416 trades · win 45% · avg +0.07R · PF 1.14 · maxDD -36.0R · hold 40d | second 482 trades · win 36% · avg -0.09R · PF 0.86 · maxDD -67.1R · hold 35d
- Weekly breakout (Stage 2): first 34 trades · win 38% · avg +0.24R · PF 1.67 · maxDD -4.5R · hold 97d | second 102 trades · win 28% · avg -0.04R · PF 0.90 · maxDD -13.8R · hold 81d

### By market state
- MID / BULL: 91 trades · win 27% · avg +0.06R · PF 1.14 · maxDD -8.9R · hold 82d
- MID / NEUTRAL: 45 trades · win 38% · avg -0.04R · PF 0.91 · maxDD -7.3R · hold 91d
- SHORT / BULL: 898 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -67.1R · hold 37d
- SWING / BULL: 51 trades · win 41% · avg -0.07R · PF 0.86 · maxDD -12.1R · hold 12d
- SWING / NEUTRAL: 16 trades · win 38% · avg -0.10R · PF 0.81 · maxDD -3.6R · hold 10d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.09R (n=46) | mid score: avg +0.01R (n=45) | high score: avg -0.03R (n=45)
- SHORT: low score: avg -0.11R (n=300) | mid score: avg -0.00R (n=299) | high score: avg +0.06R (n=299)
- SWING: low score: avg -0.35R (n=23) | mid score: avg -0.07R (n=22) | high score: avg +0.21R (n=22)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.11R (n=367) | mid: avg +0.03R (n=367) | high: avg +0.03R (n=367)
- acc20: low: avg +0.02R (n=367) | mid: avg -0.10R (n=367) | high: avg +0.03R (n=367)
- bbw_ratio: low: avg +0.02R (n=367) | mid: avg -0.05R (n=367) | high: avg -0.02R (n=367)
- obv_trend: low: avg -0.07R (n=367) | mid: avg +0.04R (n=367) | high: avg -0.02R (n=367)
- sector_rank: low: avg -0.06R (n=367) | mid: avg -0.03R (n=366) | high: avg +0.05R (n=367)
- ret63: low: avg -0.15R (n=367) | mid: avg +0.04R (n=367) | high: avg +0.06R (n=367)

### All signals vs only the top 3 per day by score
- MID: all 136 trades · win 31% · avg +0.03R · PF 1.06 · maxDD -13.8R · hold 85d | top3 95 trades · win 29% · avg -0.01R · PF 0.98 · maxDD -13.3R · hold 87d
- SHORT: all 898 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -67.1R · hold 37d | top3 425 trades · win 43% · avg +0.04R · PF 1.07 · maxDD -36.8R · hold 36d
- SWING: all 67 trades · win 40% · avg -0.08R · PF 0.85 · maxDD -12.4R · hold 11d | top3 67 trades · win 40% · avg -0.08R · PF 0.85 · maxDD -12.4R · hold 11d

## Variant: no_extra_filters
Signals 2249 · not taken (gap) 81 · unfinished 150 · blocked by market filter 10349 · cooldown 4183 · blocked by sector filter 0

### Per setup (net of costs)
- **20-day breakout**: 722 trades · win 37% · avg -0.10R · PF 0.84 · maxDD -83.2R · hold 11d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4535 trades · win 37% · avg -0.13R · PF 0.79 · maxDD -675.3R · hold 11d → _no edge / negative_
- **Momentum leader**: 1114 trades · win 39% · avg -0.03R · PF 0.95 · maxDD -111.3R · hold 36d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 182 trades · win 30% · avg -0.01R · PF 0.98 · maxDD -20.6R · hold 82d → _no edge / negative_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 336 trades · win 38% · avg -0.12R · PF 0.81 · maxDD -56.5R · hold 12d | second 386 trades · win 37% · avg -0.08R · PF 0.87 · maxDD -58.3R · hold 10d
- Any uptrend stock (baseline): first 2358 trades · win 37% · avg -0.14R · PF 0.77 · maxDD -349.9R · hold 12d | second 2177 trades · win 37% · avg -0.12R · PF 0.81 · maxDD -376.9R · hold 11d
- Momentum leader: first 516 trades · win 44% · avg +0.09R · PF 1.19 · maxDD -42.1R · hold 40d | second 598 trades · win 34% · avg -0.13R · PF 0.80 · maxDD -111.3R · hold 33d
- Weekly breakout (Stage 2): first 65 trades · win 29% · avg +0.05R · PF 1.12 · maxDD -7.6R · hold 90d | second 117 trades · win 30% · avg -0.04R · PF 0.91 · maxDD -20.6R · hold 78d

### By market state
- MID / BULL: 126 trades · win 28% · avg +0.00R · PF 1.01 · maxDD -12.9R · hold 80d
- MID / NEUTRAL: 56 trades · win 34% · avg -0.03R · PF 0.93 · maxDD -11.8R · hold 86d
- SHORT / BULL: 1114 trades · win 39% · avg -0.03R · PF 0.95 · maxDD -111.3R · hold 36d
- SWING / BULL: 498 trades · win 37% · avg -0.10R · PF 0.83 · maxDD -65.5R · hold 11d
- SWING / NEUTRAL: 224 trades · win 38% · avg -0.09R · PF 0.87 · maxDD -43.4R · hold 11d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.01R (n=61) | mid score: avg +0.02R (n=60) | high score: avg -0.04R (n=61)
- SHORT: low score: avg -0.08R (n=372) | mid score: avg +0.03R (n=371) | high score: avg -0.03R (n=371)
- SWING: low score: avg -0.14R (n=241) | mid score: avg -0.24R (n=240) | high score: avg +0.08R (n=241)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.06R (n=673) | mid: avg -0.14R (n=672) | high: avg +0.04R (n=673)
- acc20: low: avg -0.01R (n=673) | mid: avg -0.08R (n=672) | high: avg -0.06R (n=673)
- bbw_ratio: low: avg -0.01R (n=673) | mid: avg -0.10R (n=672) | high: avg -0.04R (n=673)
- obv_trend: low: avg -0.07R (n=673) | mid: avg -0.07R (n=672) | high: avg -0.02R (n=673)
- ret63: low: avg -0.20R (n=673) | mid: avg -0.00R (n=672) | high: avg +0.05R (n=673)

### All signals vs only the top 3 per day by score
- MID: all 182 trades · win 30% · avg -0.01R · PF 0.98 · maxDD -20.6R · hold 82d | top3 106 trades · win 28% · avg -0.06R · PF 0.87 · maxDD -15.9R · hold 84d
- SHORT: all 1114 trades · win 39% · avg -0.03R · PF 0.95 · maxDD -111.3R · hold 36d | top3 436 trades · win 42% · avg +0.05R · PF 1.08 · maxDD -48.0R · hold 35d
- SWING: all 722 trades · win 37% · avg -0.10R · PF 0.84 · maxDD -83.2R · hold 11d | top3 525 trades · win 39% · avg -0.04R · PF 0.94 · maxDD -38.4R · hold 10d

## Variant: breakeven_1r
Signals 1248 · not taken (gap) 38 · unfinished 109 · blocked by market filter 7832 · cooldown 3255 · blocked by sector filter 300

### Per setup (net of costs)
- **20-day breakout**: 66 trades · win 30% · avg -0.06R · PF 0.88 · maxDD -13.9R · hold 9d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4543 trades · win 30% · avg -0.13R · PF 0.77 · maxDD -668.5R · hold 10d → _no edge / negative_
- **Momentum leader**: 899 trades · win 32% · avg -0.02R · PF 0.95 · maxDD -66.6R · hold 34d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 136 trades · win 28% · avg +0.03R · PF 1.07 · maxDD -13.7R · hold 81d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 25 trades · win 12% · avg -0.46R · PF 0.31 · maxDD -12.2R · hold 8d | second 41 trades · win 41% · avg +0.18R · PF 1.40 · maxDD -3.9R · hold 10d
- Any uptrend stock (baseline): first 2321 trades · win 30% · avg -0.13R · PF 0.77 · maxDD -321.7R · hold 10d | second 2222 trades · win 29% · avg -0.13R · PF 0.76 · maxDD -372.6R · hold 10d
- Momentum leader: first 428 trades · win 36% · avg +0.03R · PF 1.07 · maxDD -29.6R · hold 38d | second 471 trades · win 28% · avg -0.08R · PF 0.85 · maxDD -66.6R · hold 32d
- Weekly breakout (Stage 2): first 34 trades · win 38% · avg +0.24R · PF 1.67 · maxDD -4.5R · hold 97d | second 102 trades · win 25% · avg -0.04R · PF 0.89 · maxDD -13.7R · hold 75d

### By market state
- MID / BULL: 91 trades · win 25% · avg +0.05R · PF 1.12 · maxDD -9.3R · hold 79d
- MID / NEUTRAL: 45 trades · win 33% · avg -0.01R · PF 0.98 · maxDD -6.0R · hold 85d
- SHORT / BULL: 899 trades · win 32% · avg -0.02R · PF 0.95 · maxDD -66.6R · hold 34d
- SWING / BULL: 51 trades · win 31% · avg -0.01R · PF 0.97 · maxDD -9.6R · hold 10d
- SWING / NEUTRAL: 15 trades · win 27% · avg -0.24R · PF 0.64 · maxDD -6.3R · hold 7d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.14R (n=46) | mid score: avg -0.03R (n=45) | high score: avg -0.04R (n=45)
- SHORT: low score: avg -0.12R (n=300) | mid score: avg -0.02R (n=299) | high score: avg +0.06R (n=300)
- SWING: low score: avg -0.23R (n=22) | mid score: avg -0.18R (n=22) | high score: avg +0.21R (n=22)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.06R (n=367) | mid: avg +0.03R (n=367) | high: avg -0.03R (n=367)
- acc20: low: avg +0.05R (n=367) | mid: avg -0.09R (n=367) | high: avg -0.02R (n=367)
- bbw_ratio: low: avg +0.00R (n=367) | mid: avg -0.03R (n=367) | high: avg -0.03R (n=367)
- obv_trend: low: avg -0.00R (n=367) | mid: avg +0.03R (n=367) | high: avg -0.09R (n=367)
- sector_rank: low: avg -0.06R (n=367) | mid: avg -0.01R (n=366) | high: avg +0.01R (n=367)
- ret63: low: avg -0.13R (n=367) | mid: avg +0.04R (n=367) | high: avg +0.03R (n=367)

### All signals vs only the top 3 per day by score
- MID: all 136 trades · win 28% · avg +0.03R · PF 1.07 · maxDD -13.7R · hold 81d | top3 95 trades · win 26% · avg -0.01R · PF 0.97 · maxDD -13.6R · hold 82d
- SHORT: all 899 trades · win 32% · avg -0.02R · PF 0.95 · maxDD -66.6R · hold 34d | top3 426 trades · win 35% · avg +0.02R · PF 1.05 · maxDD -35.5R · hold 34d
- SWING: all 66 trades · win 30% · avg -0.06R · PF 0.88 · maxDD -13.9R · hold 9d | top3 66 trades · win 30% · avg -0.06R · PF 0.88 · maxDD -13.9R · hold 9d

## Variant: breakeven_1_5r
Signals 1248 · not taken (gap) 38 · unfinished 110 · blocked by market filter 7832 · cooldown 3255 · blocked by sector filter 300

### Per setup (net of costs)
- **20-day breakout**: 66 trades · win 38% · avg -0.03R · PF 0.96 · maxDD -13.0R · hold 10d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4535 trades · win 35% · avg -0.13R · PF 0.78 · maxDD -686.7R · hold 11d → _no edge / negative_
- **Momentum leader**: 898 trades · win 36% · avg -0.02R · PF 0.97 · maxDD -68.4R · hold 36d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 136 trades · win 29% · avg +0.02R · PF 1.04 · maxDD -15.2R · hold 84d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 25 trades · win 24% · avg -0.31R · PF 0.55 · maxDD -13.0R · hold 9d | second 41 trades · win 46% · avg +0.15R · PF 1.31 · maxDD -4.9R · hold 10d
- Any uptrend stock (baseline): first 2321 trades · win 35% · avg -0.14R · PF 0.77 · maxDD -342.9R · hold 11d | second 2214 trades · win 35% · avg -0.13R · PF 0.79 · maxDD -371.4R · hold 11d
- Momentum leader: first 428 trades · win 40% · avg +0.05R · PF 1.11 · maxDD -32.9R · hold 39d | second 470 trades · win 32% · avg -0.08R · PF 0.86 · maxDD -68.4R · hold 33d
- Weekly breakout (Stage 2): first 34 trades · win 38% · avg +0.24R · PF 1.67 · maxDD -4.5R · hold 97d | second 102 trades · win 26% · avg -0.06R · PF 0.87 · maxDD -15.2R · hold 80d

### By market state
- MID / BULL: 91 trades · win 26% · avg +0.03R · PF 1.08 · maxDD -10.4R · hold 81d
- MID / NEUTRAL: 45 trades · win 36% · avg -0.02R · PF 0.96 · maxDD -6.4R · hold 90d
- SHORT / BULL: 898 trades · win 36% · avg -0.02R · PF 0.97 · maxDD -68.4R · hold 36d
- SWING / BULL: 51 trades · win 37% · avg -0.01R · PF 0.97 · maxDD -10.7R · hold 10d
- SWING / NEUTRAL: 15 trades · win 40% · avg -0.06R · PF 0.90 · maxDD -4.3R · hold 8d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.10R (n=46) | mid score: avg -0.02R (n=45) | high score: avg -0.03R (n=45)
- SHORT: low score: avg -0.11R (n=300) | mid score: avg -0.01R (n=299) | high score: avg +0.06R (n=299)
- SWING: low score: avg -0.30R (n=22) | mid score: avg -0.09R (n=22) | high score: avg +0.31R (n=22)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.08R (n=367) | mid: avg +0.03R (n=366) | high: avg +0.01R (n=367)
- acc20: low: avg +0.03R (n=367) | mid: avg -0.10R (n=366) | high: avg +0.03R (n=367)
- bbw_ratio: low: avg +0.01R (n=367) | mid: avg -0.03R (n=366) | high: avg -0.02R (n=367)
- obv_trend: low: avg -0.04R (n=367) | mid: avg +0.04R (n=366) | high: avg -0.04R (n=367)
- sector_rank: low: avg -0.06R (n=367) | mid: avg -0.01R (n=366) | high: avg +0.03R (n=366)
- ret63: low: avg -0.15R (n=367) | mid: avg +0.06R (n=366) | high: avg +0.05R (n=367)

### All signals vs only the top 3 per day by score
- MID: all 136 trades · win 29% · avg +0.02R · PF 1.04 · maxDD -15.2R · hold 84d | top3 95 trades · win 28% · avg -0.01R · PF 0.98 · maxDD -13.2R · hold 86d
- SHORT: all 898 trades · win 36% · avg -0.02R · PF 0.97 · maxDD -68.4R · hold 36d | top3 425 trades · win 39% · avg +0.03R · PF 1.05 · maxDD -40.5R · hold 35d
- SWING: all 66 trades · win 38% · avg -0.03R · PF 0.96 · maxDD -13.0R · hold 10d | top3 66 trades · win 38% · avg -0.03R · PF 0.96 · maxDD -12.2R · hold 10d

## Variant: old_rules
Signals 2595 · not taken (gap) 83 · unfinished 164 · blocked by market filter 6436 · cooldown 5685 · blocked by sector filter 641

### Per setup (net of costs)
- **20-day breakout**: 57 trades · win 40% · avg -0.06R · PF 0.90 · maxDD -13.4R · hold 10d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4535 trades · win 37% · avg -0.13R · PF 0.79 · maxDD -675.3R · hold 11d → _no edge / negative_
- **Momentum leader**: 1339 trades · win 39% · avg -0.06R · PF 0.90 · maxDD -146.9R · hold 36d → _no edge / negative_
- **Pullback to 20-EMA**: 816 trades · win 35% · avg -0.14R · PF 0.79 · maxDD -136.5R · hold 8d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 136 trades · win 31% · avg +0.03R · PF 1.06 · maxDD -13.8R · hold 85d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 21 trades · win 24% · avg -0.38R · PF 0.53 · maxDD -13.4R · hold 8d | second 36 trades · win 50% · avg +0.12R · PF 1.25 · maxDD -4.9R · hold 11d
- Any uptrend stock (baseline): first 2321 trades · win 37% · avg -0.14R · PF 0.77 · maxDD -349.9R · hold 12d | second 2214 trades · win 37% · avg -0.12R · PF 0.81 · maxDD -376.9R · hold 11d
- Momentum leader: first 655 trades · win 38% · avg -0.10R · PF 0.82 · maxDD -146.9R · hold 37d | second 684 trades · win 39% · avg -0.01R · PF 0.98 · maxDD -77.0R · hold 35d
- Pullback to 20-EMA: first 386 trades · win 31% · avg -0.20R · PF 0.72 · maxDD -82.9R · hold 8d | second 430 trades · win 38% · avg -0.09R · PF 0.87 · maxDD -61.9R · hold 8d
- Weekly breakout (Stage 2): first 34 trades · win 38% · avg +0.24R · PF 1.67 · maxDD -4.5R · hold 97d | second 102 trades · win 28% · avg -0.04R · PF 0.90 · maxDD -13.8R · hold 81d

### By market state
- MID / BULL: 91 trades · win 27% · avg +0.06R · PF 1.14 · maxDD -8.9R · hold 82d
- MID / NEUTRAL: 45 trades · win 38% · avg -0.04R · PF 0.91 · maxDD -7.3R · hold 91d
- SHORT / BULL: 790 trades · win 40% · avg -0.00R · PF 0.99 · maxDD -58.8R · hold 37d
- SHORT / NEUTRAL: 546 trades · win 36% · avg -0.13R · PF 0.79 · maxDD -112.0R · hold 34d
- SHORT / UNKNOWN: 3 trades · win 0% · avg -1.24R · PF 0.00 · maxDD -2.7R · hold 40d
- SWING / BULL: 584 trades · win 31% · avg -0.23R · PF 0.69 · maxDD -155.8R · hold 8d
- SWING / NEUTRAL: 289 trades · win 43% · avg +0.05R · PF 1.07 · maxDD -38.3R · hold 9d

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
- SHORT: all 1339 trades · win 39% · avg -0.06R · PF 0.90 · maxDD -146.9R · hold 36d | top3 690 trades · win 41% · avg -0.01R · PF 0.97 · maxDD -59.1R · hold 36d
- SWING: all 873 trades · win 35% · avg -0.14R · PF 0.80 · maxDD -144.4R · hold 8d | top3 534 trades · win 36% · avg -0.13R · PF 0.81 · maxDD -86.5R · hold 8d

## Variant comparison (average R net, all live setups, first half | second half)
- base: overall -0.013R (1100 trades) | +0.033R | -0.060R
- tight_targets: overall +0.009R (1102 trades) | +0.066R | -0.049R
- wide_targets: overall +0.001R (1108 trades) | +0.054R | -0.051R
- tight_stop: overall -0.026R (1121 trades) | +0.013R | -0.065R
- wide_stop: overall -0.015R (1101 trades) | +0.038R | -0.068R
- no_extra_filters: overall -0.052R (2018 trades) | -0.002R | -0.101R
- breakeven_1r: overall -0.021R (1101 trades) | +0.013R | -0.054R
- breakeven_1_5r: overall -0.014R (1100 trades) | +0.034R | -0.062R
- old_rules: overall -0.082R (2348 trades) | -0.142R | -0.022R

Pick a variant only if it beats `base` in BOTH halves; otherwise the difference is probably noise.

## Supply / demand zones (daily candles)

Rules: 6 base candles max, departure >= 1.1 ATR, trend filter on, target 2.0R of zone height, time-out 40 sessions, costs 0.3% round trip. Entry = limit at the zone edge (open if gapped in).
Break-even on a random walk with a 1:2 bracket is a ~33% win rate before costs, so a real edge shows as avg R clearly above 0 in BOTH halves.

### Demand zones (long: tradeable in cash)
- all: 3759 trades | win 32% | avg -84.268R net | target 32% / stop 67% / time-out 1% | held 4 sessions
- first half: 1865 trades | win 31% | avg -0.226R net | target 31% / stop 68% / time-out 1% | held 4 sessions
- second half: 1894 trades | win 33% | avg -167.023R net | target 33% / stop 67% / time-out 1% | held 3 sessions
- score < 55: 209 trades | win 33% | avg +0.223R net | target 32% / stop 65% / time-out 3% | held 8 sessions
- score 55-69: 1725 trades | win 33% | avg -0.198R net | target 32% / stop 67% / time-out 1% | held 4 sessions
- score 70+: 1825 trades | win 32% | avg -173.407R net | target 32% / stop 68% / time-out 0% | held 3 sessions
- zone height < 1 ATR: 2691 trades | win 32% | avg -117.693R net | target 32% / stop 68% / time-out 0% | held 2 sessions
- zone height 1-2 ATR: 1006 trades | win 33% | avg -0.058R net | target 32% / stop 66% / time-out 1% | held 7 sessions
- zone height > 2 ATR: 62 trades | win 34% | avg +0.141R net | target 26% / stop 55% / time-out 19% | held 19 sessions

### Supply zones (short: information only, not tradeable in delivery)
- all: 3619 trades | win 30% | avg -0.278R net | target 30% / stop 69% / time-out 1% | held 4 sessions
- first half: 1805 trades | win 31% | avg -0.257R net | target 30% / stop 69% / time-out 1% | held 4 sessions
- second half: 1814 trades | win 30% | avg -0.299R net | target 30% / stop 70% / time-out 0% | held 3 sessions
- score < 55: 226 trades | win 27% | avg -0.324R net | target 26% / stop 72% / time-out 2% | held 9 sessions
- score 55-69: 2017 trades | win 30% | avg -0.276R net | target 29% / stop 70% / time-out 1% | held 3 sessions
- score 70+: 1376 trades | win 32% | avg -0.273R net | target 31% / stop 68% / time-out 1% | held 3 sessions
- zone height < 1 ATR: 2571 trades | win 31% | avg -0.301R net | target 31% / stop 69% / time-out 0% | held 2 sessions
- zone height 1-2 ATR: 1002 trades | win 30% | avg -0.226R net | target 28% / stop 70% / time-out 2% | held 7 sessions
- zone height > 2 ATR: 46 trades | win 33% | avg -0.115R net | target 28% / stop 65% / time-out 7% | held 16 sessions

**Verdict (demand zones, long side):** Demand zones do NOT beat costs on this data: do not add them as a trading setup.

Caveats: survivorship bias (today's index members), daily data only, zones overlap in time so trades are not independent.
