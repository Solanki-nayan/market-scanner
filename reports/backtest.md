# Backtest report

Universe: 335 stocks · 2024-12-29 to 2026-12-29 · costs 0.30% per round trip

**Read this first:** the universe is today's Nifty 500 (survivorship bias flatters the numbers), LONG ideas cannot be backtested, MID is evaluated on weekly closes, and same-day signals are correlated. Use this to find setups that do NOT work, not as proof that one does.

## Variant: base
Signals 914 · not taken (gap) 29 · unfinished 141 · blocked by market filter 5151 · cooldown 2452 · blocked by sector filter 201

### Per setup (net of costs)
- **20-day breakout**: 45 trades · win 36% · avg -0.10R · PF 0.84 · maxDD -13.3R · hold 9d → _no edge / negative_
- **Any uptrend stock (baseline)**: 2979 trades · win 39% · avg -0.07R · PF 0.89 · maxDD -320.7R · hold 12d → _no edge / negative_
- **Momentum leader**: 598 trades · win 39% · avg -0.06R · PF 0.89 · maxDD -77.3R · hold 38d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 101 trades · win 28% · avg -0.06R · PF 0.87 · maxDD -12.5R · hold 83d → _no edge / negative_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 18 trades · win 17% · avg -0.47R · PF 0.39 · maxDD -11.8R · hold 8d | second 27 trades · win 48% · avg +0.15R · PF 1.31 · maxDD -3.1R · hold 9d
- Any uptrend stock (baseline): first 1516 trades · win 39% · avg -0.08R · PF 0.86 · maxDD -207.5R · hold 12d | second 1463 trades · win 39% · avg -0.05R · PF 0.92 · maxDD -194.6R · hold 11d
- Momentum leader: first 295 trades · win 44% · avg +0.01R · PF 1.03 · maxDD -38.1R · hold 41d | second 303 trades · win 35% · avg -0.13R · PF 0.79 · maxDD -68.7R · hold 35d
- Weekly breakout (Stage 2): first 31 trades · win 32% · avg +0.01R · PF 1.03 · maxDD -8.8R · hold 94d | second 70 trades · win 26% · avg -0.09R · PF 0.82 · maxDD -11.5R · hold 78d

### By market state
- MID / BULL: 72 trades · win 25% · avg -0.03R · PF 0.93 · maxDD -9.2R · hold 78d
- MID / NEUTRAL: 29 trades · win 34% · avg -0.12R · PF 0.73 · maxDD -4.5R · hold 94d
- SHORT / BULL: 598 trades · win 39% · avg -0.06R · PF 0.89 · maxDD -77.3R · hold 38d
- SWING / BULL: 36 trades · win 39% · avg -0.04R · PF 0.92 · maxDD -10.7R · hold 9d
- SWING / NEUTRAL: 9 trades · win 22% · avg -0.31R · PF 0.59 · maxDD -4.8R · hold 7d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.00R (n=34) | mid score: avg -0.17R (n=33) | high score: avg -0.00R (n=34)
- SHORT: low score: avg -0.14R (n=200) | mid score: avg +0.05R (n=199) | high score: avg -0.09R (n=199)
- SWING: low score: avg -0.17R (n=15) | mid score: avg -0.04R (n=15) | high score: avg -0.08R (n=15)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.16R (n=248) | mid: avg -0.06R (n=248) | high: avg +0.04R (n=248)
- acc20: low: avg -0.06R (n=248) | mid: avg -0.16R (n=248) | high: avg +0.03R (n=248)
- bbw_ratio: low: avg -0.07R (n=248) | mid: avg -0.09R (n=248) | high: avg -0.03R (n=248)
- obv_trend: low: avg -0.13R (n=248) | mid: avg -0.07R (n=248) | high: avg +0.01R (n=248)
- sector_rank: low: avg -0.08R (n=248) | mid: avg -0.02R (n=248) | high: avg -0.09R (n=248)
- ret63: low: avg -0.21R (n=248) | mid: avg +0.02R (n=248) | high: avg +0.01R (n=248)

### All signals vs only the top 3 per day by score
- MID: all 101 trades · win 28% · avg -0.06R · PF 0.87 · maxDD -12.5R · hold 83d | top3 76 trades · win 26% · avg -0.07R · PF 0.84 · maxDD -12.4R · hold 85d
- SHORT: all 598 trades · win 39% · avg -0.06R · PF 0.89 · maxDD -77.3R · hold 38d | top3 364 trades · win 42% · avg -0.01R · PF 0.98 · maxDD -46.1R · hold 38d
- SWING: all 45 trades · win 36% · avg -0.10R · PF 0.84 · maxDD -13.3R · hold 9d | top3 45 trades · win 36% · avg -0.10R · PF 0.84 · maxDD -13.3R · hold 9d

## Variant: tight_targets
Signals 910 · not taken (gap) 28 · unfinished 135 · blocked by market filter 5165 · cooldown 2452 · blocked by sector filter 200

### Per setup (net of costs)
- **20-day breakout**: 49 trades · win 41% · avg -0.13R · PF 0.77 · maxDD -13.7R · hold 7d → _no edge / negative_
- **Any uptrend stock (baseline)**: 2993 trades · win 44% · avg -0.06R · PF 0.89 · maxDD -295.3R · hold 9d → _no edge / negative_
- **Momentum leader**: 602 trades · win 40% · avg -0.04R · PF 0.92 · maxDD -76.7R · hold 36d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 96 trades · win 29% · avg +0.01R · PF 1.02 · maxDD -8.2R · hold 78d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 21 trades · win 29% · avg -0.39R · PF 0.41 · maxDD -11.6R · hold 8d | second 28 trades · win 50% · avg +0.07R · PF 1.14 · maxDD -2.2R · hold 6d
- Any uptrend stock (baseline): first 1516 trades · win 44% · avg -0.07R · PF 0.88 · maxDD -175.3R · hold 9d | second 1477 trades · win 44% · avg -0.05R · PF 0.90 · maxDD -173.5R · hold 9d
- Momentum leader: first 295 trades · win 44% · avg +0.04R · PF 1.07 · maxDD -37.6R · hold 38d | second 307 trades · win 36% · avg -0.12R · PF 0.80 · maxDD -60.3R · hold 33d
- Weekly breakout (Stage 2): first 29 trades · win 34% · avg +0.15R · PF 1.40 · maxDD -8.2R · hold 90d | second 67 trades · win 27% · avg -0.05R · PF 0.89 · maxDD -7.8R · hold 73d

### By market state
- MID / BULL: 72 trades · win 26% · avg -0.02R · PF 0.95 · maxDD -9.1R · hold 73d
- MID / NEUTRAL: 24 trades · win 38% · avg +0.10R · PF 1.25 · maxDD -3.0R · hold 95d
- SHORT / BULL: 602 trades · win 40% · avg -0.04R · PF 0.92 · maxDD -76.7R · hold 36d
- SWING / BULL: 39 trades · win 44% · avg -0.05R · PF 0.90 · maxDD -11.0R · hold 7d
- SWING / NEUTRAL: 10 trades · win 30% · avg -0.42R · PF 0.40 · maxDD -4.8R · hold 8d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.04R (n=32) | mid score: avg -0.08R (n=32) | high score: avg +0.07R (n=32)
- SHORT: low score: avg -0.11R (n=201) | mid score: avg +0.02R (n=200) | high score: avg -0.05R (n=201)
- SWING: low score: avg -0.02R (n=17) | mid score: avg -0.10R (n=16) | high score: avg -0.28R (n=16)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.16R (n=249) | mid: avg -0.01R (n=249) | high: avg +0.04R (n=249)
- acc20: low: avg -0.04R (n=249) | mid: avg -0.13R (n=249) | high: avg +0.04R (n=249)
- bbw_ratio: low: avg -0.09R (n=249) | mid: avg -0.04R (n=249) | high: avg -0.00R (n=249)
- obv_trend: low: avg -0.10R (n=249) | mid: avg -0.03R (n=249) | high: avg -0.00R (n=249)
- sector_rank: low: avg -0.06R (n=249) | mid: avg -0.03R (n=249) | high: avg -0.05R (n=249)
- ret63: low: avg -0.17R (n=249) | mid: avg +0.02R (n=249) | high: avg +0.02R (n=249)

### All signals vs only the top 3 per day by score
- MID: all 96 trades · win 29% · avg +0.01R · PF 1.02 · maxDD -8.2R · hold 78d | top3 71 trades · win 28% · avg -0.04R · PF 0.90 · maxDD -10.5R · hold 81d
- SHORT: all 602 trades · win 40% · avg -0.04R · PF 0.92 · maxDD -76.7R · hold 36d | top3 365 trades · win 42% · avg +0.00R · PF 1.01 · maxDD -45.9R · hold 35d
- SWING: all 49 trades · win 41% · avg -0.13R · PF 0.77 · maxDD -13.7R · hold 7d | top3 49 trades · win 41% · avg -0.13R · PF 0.77 · maxDD -13.7R · hold 7d

## Variant: wide_targets
Signals 922 · not taken (gap) 30 · unfinished 142 · blocked by market filter 5149 · cooldown 2452 · blocked by sector filter 204

### Per setup (net of costs)
- **20-day breakout**: 47 trades · win 36% · avg -0.04R · PF 0.94 · maxDD -13.9R · hold 10d → _no edge / negative_
- **Any uptrend stock (baseline)**: 2971 trades · win 37% · avg -0.07R · PF 0.89 · maxDD -329.6R · hold 13d → _no edge / negative_
- **Momentum leader**: 598 trades · win 39% · avg -0.06R · PF 0.89 · maxDD -76.3R · hold 39d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 105 trades · win 28% · avg -0.11R · PF 0.75 · maxDD -18.9R · hold 88d → _no edge / negative_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 21 trades · win 24% · avg -0.35R · PF 0.51 · maxDD -12.8R · hold 9d | second 26 trades · win 46% · avg +0.21R · PF 1.42 · maxDD -3.1R · hold 10d
- Any uptrend stock (baseline): first 1498 trades · win 38% · avg -0.08R · PF 0.86 · maxDD -206.3R · hold 13d | second 1473 trades · win 37% · avg -0.05R · PF 0.91 · maxDD -210.9R · hold 13d
- Momentum leader: first 295 trades · win 44% · avg -0.00R · PF 1.00 · maxDD -39.8R · hold 42d | second 303 trades · win 34% · avg -0.12R · PF 0.81 · maxDD -74.1R · hold 37d
- Weekly breakout (Stage 2): first 33 trades · win 33% · avg +0.05R · PF 1.12 · maxDD -7.8R · hold 101d | second 72 trades · win 25% · avg -0.18R · PF 0.61 · maxDD -17.1R · hold 82d

### By market state
- MID / BULL: 72 trades · win 25% · avg -0.10R · PF 0.77 · maxDD -13.5R · hold 86d
- MID / NEUTRAL: 33 trades · win 33% · avg -0.13R · PF 0.72 · maxDD -6.1R · hold 92d
- SHORT / BULL: 598 trades · win 39% · avg -0.06R · PF 0.89 · maxDD -76.3R · hold 39d
- SWING / BULL: 37 trades · win 38% · avg -0.01R · PF 0.98 · maxDD -11.2R · hold 10d
- SWING / NEUTRAL: 10 trades · win 30% · avg -0.14R · PF 0.80 · maxDD -4.8R · hold 8d

### Does a higher score help? (terciles within each style)
- MID: low score: avg -0.15R (n=35) | mid score: avg -0.10R (n=35) | high score: avg -0.08R (n=35)
- SHORT: low score: avg -0.14R (n=200) | mid score: avg +0.06R (n=199) | high score: avg -0.10R (n=199)
- SWING: low score: avg -0.44R (n=16) | mid score: avg +0.33R (n=15) | high score: avg +0.02R (n=16)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.14R (n=250) | mid: avg -0.12R (n=250) | high: avg +0.06R (n=250)
- acc20: low: avg -0.07R (n=250) | mid: avg -0.18R (n=250) | high: avg +0.05R (n=250)
- bbw_ratio: low: avg -0.07R (n=250) | mid: avg -0.12R (n=250) | high: avg -0.02R (n=250)
- obv_trend: low: avg -0.18R (n=250) | mid: avg -0.09R (n=250) | high: avg +0.06R (n=250)
- sector_rank: low: avg -0.07R (n=250) | mid: avg -0.05R (n=250) | high: avg -0.07R (n=250)
- ret63: low: avg -0.25R (n=250) | mid: avg +0.03R (n=250) | high: avg +0.01R (n=250)

### All signals vs only the top 3 per day by score
- MID: all 105 trades · win 28% · avg -0.11R · PF 0.75 · maxDD -18.9R · hold 88d | top3 80 trades · win 26% · avg -0.15R · PF 0.66 · maxDD -19.6R · hold 90d
- SHORT: all 598 trades · win 39% · avg -0.06R · PF 0.89 · maxDD -76.3R · hold 39d | top3 364 trades · win 41% · avg -0.02R · PF 0.96 · maxDD -49.6R · hold 40d
- SWING: all 47 trades · win 36% · avg -0.04R · PF 0.94 · maxDD -13.9R · hold 10d | top3 47 trades · win 36% · avg -0.04R · PF 0.94 · maxDD -13.9R · hold 10d

## Variant: tight_stop
Signals 931 · not taken (gap) 29 · unfinished 140 · blocked by market filter 5162 · cooldown 2452 · blocked by sector filter 208

### Per setup (net of costs)
- **20-day breakout**: 63 trades · win 37% · avg -0.16R · PF 0.79 · maxDD -21.8R · hold 6d → _no edge / negative_
- **Any uptrend stock (baseline)**: 2998 trades · win 29% · avg -0.14R · PF 0.83 · maxDD -490.7R · hold 8d → _no edge / negative_
- **Momentum leader**: 598 trades · win 39% · avg -0.06R · PF 0.89 · maxDD -77.3R · hold 38d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 101 trades · win 28% · avg -0.06R · PF 0.87 · maxDD -12.5R · hold 83d → _no edge / negative_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 23 trades · win 13% · avg -0.83R · PF 0.25 · maxDD -20.7R · hold 5d | second 40 trades · win 50% · avg +0.23R · PF 1.39 · maxDD -5.8R · hold 6d
- Any uptrend stock (baseline): first 1524 trades · win 30% · avg -0.13R · PF 0.83 · maxDD -252.9R · hold 9d | second 1474 trades · win 29% · avg -0.14R · PF 0.82 · maxDD -319.7R · hold 8d
- Momentum leader: first 295 trades · win 44% · avg +0.01R · PF 1.03 · maxDD -38.1R · hold 41d | second 303 trades · win 35% · avg -0.13R · PF 0.79 · maxDD -68.7R · hold 35d
- Weekly breakout (Stage 2): first 31 trades · win 32% · avg +0.01R · PF 1.03 · maxDD -8.8R · hold 94d | second 70 trades · win 26% · avg -0.09R · PF 0.82 · maxDD -11.5R · hold 78d

### By market state
- MID / BULL: 72 trades · win 25% · avg -0.03R · PF 0.93 · maxDD -9.2R · hold 78d
- MID / NEUTRAL: 29 trades · win 34% · avg -0.12R · PF 0.73 · maxDD -4.5R · hold 94d
- SHORT / BULL: 598 trades · win 39% · avg -0.06R · PF 0.89 · maxDD -77.3R · hold 38d
- SWING / BULL: 48 trades · win 42% · avg -0.01R · PF 0.98 · maxDD -14.6R · hold 6d
- SWING / NEUTRAL: 15 trades · win 20% · avg -0.63R · PF 0.43 · maxDD -12.5R · hold 5d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.00R (n=34) | mid score: avg -0.17R (n=33) | high score: avg -0.00R (n=34)
- SHORT: low score: avg -0.14R (n=200) | mid score: avg +0.05R (n=199) | high score: avg -0.09R (n=199)
- SWING: low score: avg -0.20R (n=21) | mid score: avg -0.34R (n=21) | high score: avg +0.05R (n=21)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.16R (n=254) | mid: avg -0.07R (n=254) | high: avg +0.04R (n=254)
- acc20: low: avg -0.07R (n=254) | mid: avg -0.15R (n=254) | high: avg +0.01R (n=254)
- bbw_ratio: low: avg -0.10R (n=254) | mid: avg -0.08R (n=254) | high: avg -0.02R (n=254)
- obv_trend: low: avg -0.17R (n=254) | mid: avg -0.07R (n=254) | high: avg +0.03R (n=254)
- sector_rank: low: avg -0.09R (n=254) | mid: avg -0.00R (n=254) | high: avg -0.10R (n=254)
- ret63: low: avg -0.19R (n=254) | mid: avg +0.00R (n=254) | high: avg -0.01R (n=254)

### All signals vs only the top 3 per day by score
- MID: all 101 trades · win 28% · avg -0.06R · PF 0.87 · maxDD -12.5R · hold 83d | top3 76 trades · win 26% · avg -0.07R · PF 0.84 · maxDD -12.4R · hold 85d
- SHORT: all 598 trades · win 39% · avg -0.06R · PF 0.89 · maxDD -77.3R · hold 38d | top3 364 trades · win 42% · avg -0.01R · PF 0.98 · maxDD -46.1R · hold 38d
- SWING: all 63 trades · win 37% · avg -0.16R · PF 0.79 · maxDD -21.8R · hold 6d | top3 63 trades · win 37% · avg -0.16R · PF 0.79 · maxDD -21.8R · hold 6d

## Variant: wide_stop
Signals 914 · not taken (gap) 28 · unfinished 141 · blocked by market filter 5153 · cooldown 2452 · blocked by sector filter 201

### Per setup (net of costs)
- **20-day breakout**: 46 trades · win 35% · avg -0.16R · PF 0.71 · maxDD -12.6R · hold 10d → _no edge / negative_
- **Any uptrend stock (baseline)**: 2962 trades · win 43% · avg -0.06R · PF 0.88 · maxDD -296.5R · hold 14d → _no edge / negative_
- **Momentum leader**: 598 trades · win 39% · avg -0.06R · PF 0.89 · maxDD -77.3R · hold 38d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 101 trades · win 28% · avg -0.06R · PF 0.87 · maxDD -12.5R · hold 83d → _no edge / negative_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 18 trades · win 17% · avg -0.41R · PF 0.35 · maxDD -10.4R · hold 11d | second 28 trades · win 46% · avg +0.01R · PF 1.02 · maxDD -4.7R · hold 10d
- Any uptrend stock (baseline): first 1501 trades · win 44% · avg -0.07R · PF 0.87 · maxDD -174.4R · hold 14d | second 1461 trades · win 43% · avg -0.06R · PF 0.89 · maxDD -188.8R · hold 14d
- Momentum leader: first 295 trades · win 44% · avg +0.01R · PF 1.03 · maxDD -38.1R · hold 41d | second 303 trades · win 35% · avg -0.13R · PF 0.79 · maxDD -68.7R · hold 35d
- Weekly breakout (Stage 2): first 31 trades · win 32% · avg +0.01R · PF 1.03 · maxDD -8.8R · hold 94d | second 70 trades · win 26% · avg -0.09R · PF 0.82 · maxDD -11.5R · hold 78d

### By market state
- MID / BULL: 72 trades · win 25% · avg -0.03R · PF 0.93 · maxDD -9.2R · hold 78d
- MID / NEUTRAL: 29 trades · win 34% · avg -0.12R · PF 0.73 · maxDD -4.5R · hold 94d
- SHORT / BULL: 598 trades · win 39% · avg -0.06R · PF 0.89 · maxDD -77.3R · hold 38d
- SWING / BULL: 36 trades · win 39% · avg -0.09R · PF 0.81 · maxDD -9.4R · hold 11d
- SWING / NEUTRAL: 10 trades · win 20% · avg -0.39R · PF 0.44 · maxDD -4.9R · hold 8d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.00R (n=34) | mid score: avg -0.17R (n=33) | high score: avg -0.00R (n=34)
- SHORT: low score: avg -0.14R (n=200) | mid score: avg +0.05R (n=199) | high score: avg -0.09R (n=199)
- SWING: low score: avg -0.30R (n=16) | mid score: avg -0.02R (n=15) | high score: avg -0.13R (n=15)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.17R (n=249) | mid: avg -0.05R (n=248) | high: avg +0.03R (n=248)
- acc20: low: avg -0.07R (n=249) | mid: avg -0.15R (n=248) | high: avg +0.03R (n=248)
- bbw_ratio: low: avg -0.07R (n=249) | mid: avg -0.10R (n=248) | high: avg -0.03R (n=248)
- obv_trend: low: avg -0.13R (n=249) | mid: avg -0.07R (n=248) | high: avg +0.01R (n=248)
- sector_rank: low: avg -0.08R (n=249) | mid: avg -0.04R (n=248) | high: avg -0.08R (n=248)
- ret63: low: avg -0.21R (n=249) | mid: avg +0.01R (n=248) | high: avg +0.01R (n=248)

### All signals vs only the top 3 per day by score
- MID: all 101 trades · win 28% · avg -0.06R · PF 0.87 · maxDD -12.5R · hold 83d | top3 76 trades · win 26% · avg -0.07R · PF 0.84 · maxDD -12.4R · hold 85d
- SHORT: all 598 trades · win 39% · avg -0.06R · PF 0.89 · maxDD -77.3R · hold 38d | top3 364 trades · win 42% · avg -0.01R · PF 0.98 · maxDD -46.1R · hold 38d
- SWING: all 46 trades · win 35% · avg -0.16R · PF 0.71 · maxDD -12.6R · hold 10d | top3 46 trades · win 35% · avg -0.16R · PF 0.71 · maxDD -12.6R · hold 10d

## Variant: no_extra_filters
Signals 1601 · not taken (gap) 55 · unfinished 165 · blocked by market filter 6969 · cooldown 3135 · blocked by sector filter 0

### Per setup (net of costs)
- **20-day breakout**: 487 trades · win 38% · avg -0.09R · PF 0.86 · maxDD -57.4R · hold 11d → _no edge / negative_
- **Any uptrend stock (baseline)**: 2979 trades · win 39% · avg -0.07R · PF 0.89 · maxDD -320.7R · hold 12d → _no edge / negative_
- **Momentum leader**: 770 trades · win 38% · avg -0.08R · PF 0.86 · maxDD -119.1R · hold 36d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 124 trades · win 29% · avg -0.06R · PF 0.86 · maxDD -19.5R · hold 83d → _no edge / negative_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 231 trades · win 37% · avg -0.14R · PF 0.77 · maxDD -39.0R · hold 11d | second 256 trades · win 39% · avg -0.04R · PF 0.93 · maxDD -44.9R · hold 10d
- Any uptrend stock (baseline): first 1529 trades · win 39% · avg -0.08R · PF 0.87 · maxDD -207.5R · hold 12d | second 1450 trades · win 39% · avg -0.05R · PF 0.91 · maxDD -194.6R · hold 11d
- Momentum leader: first 368 trades · win 44% · avg +0.05R · PF 1.09 · maxDD -41.0R · hold 39d | second 402 trades · win 32% · avg -0.20R · PF 0.70 · maxDD -108.0R · hold 33d
- Weekly breakout (Stage 2): first 42 trades · win 38% · avg +0.06R · PF 1.16 · maxDD -11.3R · hold 98d | second 82 trades · win 24% · avg -0.13R · PF 0.73 · maxDD -16.2R · hold 75d

### By market state
- MID / BULL: 87 trades · win 26% · avg -0.04R · PF 0.91 · maxDD -11.5R · hold 78d
- MID / NEUTRAL: 37 trades · win 35% · avg -0.12R · PF 0.74 · maxDD -8.0R · hold 93d
- SHORT / BULL: 770 trades · win 38% · avg -0.08R · PF 0.86 · maxDD -119.1R · hold 36d
- SWING / BULL: 352 trades · win 37% · avg -0.10R · PF 0.85 · maxDD -52.1R · hold 10d
- SWING / NEUTRAL: 135 trades · win 41% · avg -0.07R · PF 0.89 · maxDD -27.6R · hold 12d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.04R (n=42) | mid score: avg -0.19R (n=41) | high score: avg -0.05R (n=41)
- SHORT: low score: avg -0.12R (n=257) | mid score: avg +0.02R (n=256) | high score: avg -0.16R (n=257)
- SWING: low score: avg -0.10R (n=163) | mid score: avg -0.22R (n=162) | high score: avg +0.06R (n=162)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.10R (n=461) | mid: avg -0.15R (n=460) | high: avg +0.00R (n=460)
- acc20: low: avg -0.08R (n=461) | mid: avg -0.10R (n=460) | high: avg -0.07R (n=460)
- bbw_ratio: low: avg -0.13R (n=461) | mid: avg -0.09R (n=460) | high: avg -0.03R (n=460)
- obv_trend: low: avg -0.10R (n=461) | mid: avg -0.09R (n=460) | high: avg -0.05R (n=460)
- ret63: low: avg -0.17R (n=461) | mid: avg -0.06R (n=460) | high: avg -0.02R (n=460)

### All signals vs only the top 3 per day by score
- MID: all 124 trades · win 29% · avg -0.06R · PF 0.86 · maxDD -19.5R · hold 83d | top3 87 trades · win 28% · avg -0.08R · PF 0.83 · maxDD -18.2R · hold 85d
- SHORT: all 770 trades · win 38% · avg -0.08R · PF 0.86 · maxDD -119.1R · hold 36d | top3 390 trades · win 38% · avg -0.08R · PF 0.86 · maxDD -66.2R · hold 35d
- SWING: all 487 trades · win 38% · avg -0.09R · PF 0.86 · maxDD -57.4R · hold 11d | top3 407 trades · win 39% · avg -0.08R · PF 0.87 · maxDD -49.6R · hold 11d

## Variant: breakeven_1r
Signals 914 · not taken (gap) 29 · unfinished 131 · blocked by market filter 5151 · cooldown 2452 · blocked by sector filter 201

### Per setup (net of costs)
- **20-day breakout**: 46 trades · win 28% · avg -0.08R · PF 0.85 · maxDD -11.3R · hold 8d → _no edge / negative_
- **Any uptrend stock (baseline)**: 2989 trades · win 31% · avg -0.08R · PF 0.86 · maxDD -319.5R · hold 11d → _no edge / negative_
- **Momentum leader**: 605 trades · win 31% · avg -0.06R · PF 0.88 · maxDD -74.0R · hold 35d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 103 trades · win 24% · avg -0.07R · PF 0.83 · maxDD -14.2R · hold 77d → _no edge / negative_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 18 trades · win 11% · avg -0.46R · PF 0.29 · maxDD -9.7R · hold 7d | second 28 trades · win 39% · avg +0.16R · PF 1.37 · maxDD -3.2R · hold 8d
- Any uptrend stock (baseline): first 1516 trades · win 31% · avg -0.09R · PF 0.83 · maxDD -196.7R · hold 11d | second 1473 trades · win 31% · avg -0.06R · PF 0.89 · maxDD -189.8R · hold 10d
- Momentum leader: first 295 trades · win 36% · avg -0.02R · PF 0.96 · maxDD -42.3R · hold 38d | second 310 trades · win 26% · avg -0.10R · PF 0.80 · maxDD -58.3R · hold 31d
- Weekly breakout (Stage 2): first 31 trades · win 32% · avg +0.01R · PF 1.03 · maxDD -8.8R · hold 94d | second 72 trades · win 21% · avg -0.11R · PF 0.75 · maxDD -13.2R · hold 70d

### By market state
- MID / BULL: 72 trades · win 22% · avg -0.06R · PF 0.85 · maxDD -11.6R · hold 74d
- MID / NEUTRAL: 31 trades · win 29% · avg -0.09R · PF 0.77 · maxDD -3.9R · hold 85d
- SHORT / BULL: 605 trades · win 31% · avg -0.06R · PF 0.88 · maxDD -74.0R · hold 35d
- SWING / BULL: 37 trades · win 30% · avg -0.03R · PF 0.94 · maxDD -8.7R · hold 9d
- SWING / NEUTRAL: 9 trades · win 22% · avg -0.30R · PF 0.61 · maxDD -4.7R · hold 6d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.00R (n=35) | mid score: avg -0.21R (n=34) | high score: avg -0.01R (n=34)
- SHORT: low score: avg -0.12R (n=202) | mid score: avg -0.00R (n=201) | high score: avg -0.07R (n=202)
- SWING: low score: avg -0.04R (n=16) | mid score: avg -0.19R (n=15) | high score: avg -0.03R (n=15)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.11R (n=252) | mid: avg -0.03R (n=251) | high: avg -0.05R (n=251)
- acc20: low: avg -0.07R (n=252) | mid: avg -0.10R (n=251) | high: avg -0.02R (n=251)
- bbw_ratio: low: avg -0.09R (n=252) | mid: avg -0.06R (n=251) | high: avg -0.03R (n=251)
- obv_trend: low: avg -0.05R (n=252) | mid: avg -0.07R (n=251) | high: avg -0.07R (n=251)
- sector_rank: low: avg -0.09R (n=252) | mid: avg +0.00R (n=251) | high: avg -0.10R (n=251)
- ret63: low: avg -0.16R (n=252) | mid: avg +0.00R (n=251) | high: avg -0.03R (n=251)

### All signals vs only the top 3 per day by score
- MID: all 103 trades · win 24% · avg -0.07R · PF 0.83 · maxDD -14.2R · hold 77d | top3 78 trades · win 23% · avg -0.07R · PF 0.83 · maxDD -12.6R · hold 79d
- SHORT: all 605 trades · win 31% · avg -0.06R · PF 0.88 · maxDD -74.0R · hold 35d | top3 367 trades · win 34% · avg -0.01R · PF 0.97 · maxDD -38.4R · hold 35d
- SWING: all 46 trades · win 28% · avg -0.08R · PF 0.85 · maxDD -11.3R · hold 8d | top3 46 trades · win 28% · avg -0.08R · PF 0.85 · maxDD -11.3R · hold 8d

## Variant: breakeven_1_5r
Signals 914 · not taken (gap) 29 · unfinished 140 · blocked by market filter 5151 · cooldown 2452 · blocked by sector filter 201

### Per setup (net of costs)
- **20-day breakout**: 45 trades · win 33% · avg -0.08R · PF 0.87 · maxDD -12.3R · hold 9d → _no edge / negative_
- **Any uptrend stock (baseline)**: 2982 trades · win 37% · avg -0.07R · PF 0.88 · maxDD -330.3R · hold 11d → _no edge / negative_
- **Momentum leader**: 599 trades · win 36% · avg -0.06R · PF 0.88 · maxDD -76.0R · hold 37d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 101 trades · win 26% · avg -0.08R · PF 0.82 · maxDD -14.9R · hold 81d → _no edge / negative_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 18 trades · win 17% · avg -0.42R · PF 0.42 · maxDD -10.8R · hold 8d | second 27 trades · win 44% · avg +0.15R · PF 1.30 · maxDD -3.2R · hold 9d
- Any uptrend stock (baseline): first 1516 trades · win 37% · avg -0.09R · PF 0.85 · maxDD -205.1R · hold 11d | second 1466 trades · win 36% · avg -0.06R · PF 0.91 · maxDD -199.4R · hold 11d
- Momentum leader: first 295 trades · win 40% · avg +0.00R · PF 1.00 · maxDD -37.4R · hold 40d | second 304 trades · win 31% · avg -0.13R · PF 0.79 · maxDD -67.0R · hold 34d
- Weekly breakout (Stage 2): first 31 trades · win 32% · avg +0.01R · PF 1.03 · maxDD -8.8R · hold 94d | second 70 trades · win 23% · avg -0.12R · PF 0.74 · maxDD -13.9R · hold 75d

### By market state
- MID / BULL: 72 trades · win 24% · avg -0.06R · PF 0.86 · maxDD -11.5R · hold 77d
- MID / NEUTRAL: 29 trades · win 31% · avg -0.12R · PF 0.73 · maxDD -4.6R · hold 92d
- SHORT / BULL: 599 trades · win 36% · avg -0.06R · PF 0.88 · maxDD -76.0R · hold 37d
- SWING / BULL: 36 trades · win 36% · avg -0.02R · PF 0.97 · maxDD -9.7R · hold 9d
- SWING / NEUTRAL: 9 trades · win 22% · avg -0.31R · PF 0.59 · maxDD -4.8R · hold 7d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.01R (n=34) | mid score: avg -0.24R (n=33) | high score: avg -0.01R (n=34)
- SHORT: low score: avg -0.14R (n=200) | mid score: avg +0.03R (n=199) | high score: avg -0.09R (n=200)
- SWING: low score: avg -0.17R (n=15) | mid score: avg -0.05R (n=15) | high score: avg -0.01R (n=15)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.15R (n=249) | mid: avg -0.06R (n=248) | high: avg +0.01R (n=248)
- acc20: low: avg -0.07R (n=249) | mid: avg -0.14R (n=248) | high: avg +0.01R (n=248)
- bbw_ratio: low: avg -0.10R (n=249) | mid: avg -0.07R (n=248) | high: avg -0.04R (n=248)
- obv_trend: low: avg -0.11R (n=249) | mid: avg -0.07R (n=248) | high: avg -0.02R (n=248)
- sector_rank: low: avg -0.08R (n=249) | mid: avg -0.02R (n=248) | high: avg -0.10R (n=248)
- ret63: low: avg -0.20R (n=249) | mid: avg +0.01R (n=248) | high: avg -0.01R (n=248)

### All signals vs only the top 3 per day by score
- MID: all 101 trades · win 26% · avg -0.08R · PF 0.82 · maxDD -14.9R · hold 81d | top3 76 trades · win 25% · avg -0.07R · PF 0.84 · maxDD -12.3R · hold 84d
- SHORT: all 599 trades · win 36% · avg -0.06R · PF 0.88 · maxDD -76.0R · hold 37d | top3 365 trades · win 39% · avg -0.02R · PF 0.96 · maxDD -46.2R · hold 37d
- SWING: all 45 trades · win 33% · avg -0.08R · PF 0.87 · maxDD -12.3R · hold 9d | top3 45 trades · win 33% · avg -0.08R · PF 0.87 · maxDD -12.3R · hold 9d

## Variant: old_rules
Signals 1803 · not taken (gap) 63 · unfinished 179 · blocked by market filter 4385 · cooldown 4006 · blocked by sector filter 435

### Per setup (net of costs)
- **20-day breakout**: 39 trades · win 36% · avg -0.13R · PF 0.79 · maxDD -12.3R · hold 9d → _no edge / negative_
- **Any uptrend stock (baseline)**: 2979 trades · win 39% · avg -0.07R · PF 0.89 · maxDD -320.7R · hold 12d → _no edge / negative_
- **Momentum leader**: 870 trades · win 40% · avg -0.06R · PF 0.89 · maxDD -64.9R · hold 36d → _no edge / negative_
- **Pullback to 20-EMA**: 551 trades · win 34% · avg -0.17R · PF 0.76 · maxDD -100.9R · hold 9d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 101 trades · win 28% · avg -0.06R · PF 0.87 · maxDD -12.5R · hold 83d → _no edge / negative_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 15 trades · win 20% · avg -0.41R · PF 0.46 · maxDD -10.5R · hold 8d | second 24 trades · win 46% · avg +0.05R · PF 1.09 · maxDD -4.3R · hold 10d
- Any uptrend stock (baseline): first 1529 trades · win 39% · avg -0.08R · PF 0.87 · maxDD -207.5R · hold 12d | second 1450 trades · win 39% · avg -0.05R · PF 0.91 · maxDD -194.6R · hold 11d
- Momentum leader: first 429 trades · win 41% · avg -0.08R · PF 0.85 · maxDD -58.4R · hold 38d | second 441 trades · win 39% · avg -0.04R · PF 0.93 · maxDD -57.4R · hold 35d
- Pullback to 20-EMA: first 265 trades · win 28% · avg -0.27R · PF 0.64 · maxDD -83.2R · hold 9d | second 286 trades · win 39% · avg -0.07R · PF 0.89 · maxDD -34.5R · hold 9d
- Weekly breakout (Stage 2): first 31 trades · win 32% · avg +0.01R · PF 1.03 · maxDD -8.8R · hold 94d | second 70 trades · win 26% · avg -0.09R · PF 0.82 · maxDD -11.5R · hold 78d

### By market state
- MID / BULL: 72 trades · win 25% · avg -0.03R · PF 0.93 · maxDD -9.2R · hold 78d
- MID / NEUTRAL: 29 trades · win 34% · avg -0.12R · PF 0.73 · maxDD -4.5R · hold 94d
- SHORT / BULL: 523 trades · win 40% · avg -0.05R · PF 0.90 · maxDD -69.0R · hold 37d
- SHORT / NEUTRAL: 344 trades · win 40% · avg -0.06R · PF 0.89 · maxDD -54.2R · hold 35d
- SHORT / UNKNOWN: 3 trades · win 0% · avg -1.24R · PF 0.00 · maxDD -2.7R · hold 40d
- SWING / BULL: 411 trades · win 30% · avg -0.26R · PF 0.65 · maxDD -128.6R · hold 8d
- SWING / NEUTRAL: 179 trades · win 44% · avg +0.05R · PF 1.08 · maxDD -26.0R · hold 9d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.00R (n=34) | mid score: avg -0.17R (n=33) | high score: avg -0.00R (n=34)
- SHORT: low score: avg -0.16R (n=290) | mid score: avg +0.03R (n=290) | high score: avg -0.06R (n=290)
- SWING: low score: avg -0.32R (n=197) | mid score: avg +0.03R (n=196) | high score: avg -0.20R (n=197)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.13R (n=521) | mid: avg -0.13R (n=520) | high: avg -0.04R (n=520)
- acc20: low: avg -0.20R (n=521) | mid: avg -0.09R (n=520) | high: avg -0.01R (n=520)
- bbw_ratio: low: avg -0.15R (n=521) | mid: avg -0.10R (n=520) | high: avg -0.05R (n=520)
- obv_trend: low: avg -0.09R (n=521) | mid: avg -0.16R (n=520) | high: avg -0.05R (n=520)
- room_r: low: avg -0.16R (n=183) | mid: avg -0.10R (n=182) | high: avg -0.23R (n=182)
- sector_rank: low: avg -0.13R (n=521) | mid: avg -0.10R (n=520) | high: avg -0.07R (n=520)
- ret63: low: avg -0.18R (n=521) | mid: avg +0.04R (n=520) | high: avg -0.16R (n=520)

### All signals vs only the top 3 per day by score
- MID: all 101 trades · win 28% · avg -0.06R · PF 0.87 · maxDD -12.5R · hold 83d | top3 76 trades · win 26% · avg -0.07R · PF 0.84 · maxDD -12.4R · hold 85d
- SHORT: all 870 trades · win 40% · avg -0.06R · PF 0.89 · maxDD -64.9R · hold 36d | top3 570 trades · win 39% · avg -0.07R · PF 0.88 · maxDD -49.4R · hold 36d
- SWING: all 590 trades · win 34% · avg -0.16R · PF 0.76 · maxDD -109.6R · hold 9d | top3 435 trades · win 35% · avg -0.14R · PF 0.79 · maxDD -66.0R · hold 9d

## Variant comparison (average R net, all live setups, first half | second half)
- base: overall -0.061R (744 trades) | +0.021R | -0.142R
- tight_targets: overall -0.043R (747 trades) | +0.040R | -0.125R
- wide_targets: overall -0.067R (750 trades) | +0.002R | -0.136R
- tight_stop: overall -0.067R (762 trades) | +0.007R | -0.141R
- wide_stop: overall -0.065R (745 trades) | +0.024R | -0.152R
- no_extra_filters: overall -0.083R (1381 trades) | +0.012R | -0.177R
- breakeven_1r: overall -0.064R (754 trades) | +0.004R | -0.132R
- breakeven_1_5r: overall -0.067R (745 trades) | +0.014R | -0.147R
- old_rules: overall -0.100R (1561 trades) | -0.119R | -0.081R

Pick a variant only if it beats `base` in BOTH halves; otherwise the difference is probably noise.

## Supply / demand zones (daily candles)

Rules: 6 base candles max, departure >= 1.1 ATR, trend filter on, target 2.0R of zone height, time-out 40 sessions, costs 0.3% round trip. Entry = limit at the zone edge (open if gapped in).
Break-even on a random walk with a 1:2 bracket is a ~33% win rate before costs, so a real edge shows as avg R clearly above 0 in BOTH halves.

### Demand zones (long: tradeable in cash)
- all: 2611 trades | win 33% | avg -121.249R net | target 32% / stop 67% / time-out 1% | held 3 sessions
- first half: 1305 trades | win 33% | avg -0.180R net | target 33% / stop 67% / time-out 1% | held 4 sessions
- second half: 1306 trades | win 32% | avg -242.225R net | target 32% / stop 68% / time-out 1% | held 3 sessions
- score < 55: 147 trades | win 31% | avg -0.136R net | target 31% / stop 66% / time-out 3% | held 8 sessions
- score 55-69: 1174 trades | win 34% | avg -0.179R net | target 33% / stop 66% / time-out 1% | held 4 sessions
- score 70+: 1290 trades | win 32% | avg -245.234R net | target 32% / stop 68% / time-out 0% | held 3 sessions
- zone height < 1 ATR: 1899 trades | win 33% | avg -166.680R net | target 33% / stop 67% / time-out 0% | held 2 sessions
- zone height 1-2 ATR: 674 trades | win 33% | avg -0.072R net | target 31% / stop 67% / time-out 2% | held 6 sessions
- zone height > 2 ATR: 38 trades | win 29% | avg -0.195R net | target 21% / stop 55% / time-out 24% | held 22 sessions

### Supply zones (short: information only, not tradeable in delivery)
- all: 2443 trades | win 31% | avg -0.278R net | target 30% / stop 69% / time-out 0% | held 3 sessions
- first half: 1217 trades | win 31% | avg -0.264R net | target 30% / stop 69% / time-out 1% | held 4 sessions
- second half: 1226 trades | win 30% | avg -0.292R net | target 30% / stop 70% / time-out 0% | held 3 sessions
- score < 55: 162 trades | win 28% | avg -0.311R net | target 27% / stop 72% / time-out 2% | held 10 sessions
- score 55-69: 1344 trades | win 31% | avg -0.256R net | target 30% / stop 69% / time-out 0% | held 3 sessions
- score 70+: 937 trades | win 31% | avg -0.304R net | target 31% / stop 69% / time-out 0% | held 2 sessions
- zone height < 1 ATR: 1738 trades | win 30% | avg -0.322R net | target 30% / stop 70% / time-out 0% | held 2 sessions
- zone height 1-2 ATR: 675 trades | win 31% | avg -0.175R net | target 30% / stop 68% / time-out 1% | held 7 sessions
- zone height > 2 ATR: 30 trades | win 37% | avg -0.041R net | target 30% / stop 63% / time-out 7% | held 16 sessions

**Verdict (demand zones, long side):** Demand zones do NOT beat costs on this data: do not add them as a trading setup.

Caveats: survivorship bias (today's index members), daily data only, zones overlap in time so trades are not independent.
