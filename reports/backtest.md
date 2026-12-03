# Backtest report

Universe: 491 stocks · 2024-12-02 to 2026-12-02 · costs 0.30% per round trip

**Read this first:** the universe is today's Nifty 500 (survivorship bias flatters the numbers), LONG ideas cannot be backtested, MID is evaluated on weekly closes, and same-day signals are correlated. Use this to find setups that do NOT work, not as proof that one does.

## Variant: base
Signals 2563 · not taken (gap) 83 · unfinished 114 · blocked by market filter 6438 · cooldown 5660 · blocked by sector filter 640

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
- SHORT: all 1352 trades · win 38% · avg -0.06R · PF 0.89 · maxDD -161.3R · hold 36d | top3 700 trades · win 41% · avg -0.02R · PF 0.96 · maxDD -64.9R · hold 37d
- SWING: all 872 trades · win 35% · avg -0.14R · PF 0.79 · maxDD -145.7R · hold 8d | top3 534 trades · win 35% · avg -0.14R · PF 0.79 · maxDD -93.7R · hold 8d

## Variant: tight_targets
Signals 2452 · not taken (gap) 82 · unfinished 109 · blocked by market filter 6663 · cooldown 5576 · blocked by sector filter 625

### Per setup (net of costs)
- **20-day breakout**: 64 trades · win 48% · avg +0.05R · PF 1.10 · maxDD -8.1R · hold 7d → _marginal - could be noise_
- **Any uptrend stock (baseline)**: 4571 trades · win 42% · avg -0.12R · PF 0.80 · maxDD -635.2R · hold 9d → _no edge / negative_
- **Momentum leader**: 1350 trades · win 40% · avg -0.04R · PF 0.93 · maxDD -145.0R · hold 34d → _no edge / negative_
- **Pullback to 20-EMA**: 712 trades · win 38% · avg -0.19R · PF 0.72 · maxDD -139.8R · hold 7d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 135 trades · win 31% · avg +0.05R · PF 1.12 · maxDD -7.8R · hold 77d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 26 trades · win 38% · avg -0.07R · PF 0.88 · maxDD -8.1R · hold 7d | second 38 trades · win 55% · avg +0.14R · PF 1.30 · maxDD -5.1R · hold 8d
- Any uptrend stock (baseline): first 2357 trades · win 42% · avg -0.10R · PF 0.83 · maxDD -316.0R · hold 9d | second 2214 trades · win 42% · avg -0.14R · PF 0.77 · maxDD -365.0R · hold 9d
- Momentum leader: first 651 trades · win 39% · avg -0.09R · PF 0.84 · maxDD -145.0R · hold 35d | second 699 trades · win 41% · avg +0.01R · PF 1.02 · maxDD -61.9R · hold 33d
- Pullback to 20-EMA: first 333 trades · win 38% · avg -0.16R · PF 0.77 · maxDD -59.0R · hold 7d | second 379 trades · win 38% · avg -0.21R · PF 0.68 · maxDD -85.4R · hold 7d
- Weekly breakout (Stage 2): first 35 trades · win 37% · avg +0.16R · PF 1.39 · maxDD -5.5R · hold 77d | second 100 trades · win 29% · avg +0.01R · PF 1.03 · maxDD -7.8R · hold 77d

### By market state
- MID / BULL: 97 trades · win 29% · avg +0.06R · PF 1.13 · maxDD -7.8R · hold 73d
- MID / NEUTRAL: 38 trades · win 37% · avg +0.04R · PF 1.09 · maxDD -4.8R · hold 87d
- SHORT / BULL: 785 trades · win 42% · avg +0.03R · PF 1.05 · maxDD -46.4R · hold 35d
- SHORT / NEUTRAL: 563 trades · win 37% · avg -0.13R · PF 0.79 · maxDD -116.6R · hold 32d
- SHORT / UNKNOWN: 2 trades · win 0% · avg -1.33R · PF 0.00 · maxDD -1.6R · hold 32d
- SWING / BULL: 594 trades · win 36% · avg -0.23R · PF 0.67 · maxDD -152.9R · hold 7d
- SWING / NEUTRAL: 182 trades · win 48% · avg +0.03R · PF 1.06 · maxDD -19.9R · hold 7d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.07R (n=45) | mid score: avg -0.07R (n=45) | high score: avg +0.16R (n=45)
- SHORT: low score: avg -0.15R (n=450) | mid score: avg +0.01R (n=450) | high score: avg +0.01R (n=450)
- SWING: low score: avg -0.30R (n=259) | mid score: avg -0.15R (n=258) | high score: avg -0.05R (n=259)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.16R (n=754) | mid: avg -0.09R (n=753) | high: avg +0.02R (n=754)
- acc20: low: avg -0.12R (n=754) | mid: avg -0.03R (n=753) | high: avg -0.07R (n=754)
- bbw_ratio: low: avg -0.11R (n=754) | mid: avg -0.06R (n=753) | high: avg -0.06R (n=754)
- obv_trend: low: avg -0.07R (n=754) | mid: avg -0.13R (n=753) | high: avg -0.04R (n=754)
- room_r: low: avg -0.19R (n=239) | mid: avg -0.17R (n=239) | high: avg -0.19R (n=239)
- sector_rank: low: avg -0.08R (n=752) | mid: avg -0.11R (n=751) | high: avg -0.04R (n=752)
- ret63: low: avg -0.21R (n=754) | mid: avg -0.00R (n=753) | high: avg -0.02R (n=754)

### All signals vs only the top 3 per day by score
- MID: all 135 trades · win 31% · avg +0.05R · PF 1.12 · maxDD -7.8R · hold 77d | top3 91 trades · win 30% · avg -0.00R · PF 0.99 · maxDD -9.0R · hold 78d
- SHORT: all 1350 trades · win 40% · avg -0.04R · PF 0.93 · maxDD -145.0R · hold 34d | top3 699 trades · win 42% · avg +0.02R · PF 1.03 · maxDD -56.6R · hold 34d
- SWING: all 776 trades · win 39% · avg -0.17R · PF 0.75 · maxDD -141.4R · hold 7d | top3 494 trades · win 40% · avg -0.15R · PF 0.76 · maxDD -82.1R · hold 7d

## Variant: wide_targets
Signals 2641 · not taken (gap) 87 · unfinished 118 · blocked by market filter 6287 · cooldown 5707 · blocked by sector filter 681

### Per setup (net of costs)
- **20-day breakout**: 61 trades · win 41% · avg +0.01R · PF 1.01 · maxDD -17.8R · hold 11d → _marginal - could be noise_
- **Any uptrend stock (baseline)**: 4527 trades · win 35% · avg -0.14R · PF 0.79 · maxDD -658.2R · hold 12d → _no edge / negative_
- **Momentum leader**: 1351 trades · win 38% · avg -0.06R · PF 0.90 · maxDD -169.4R · hold 38d → _no edge / negative_
- **Pullback to 20-EMA**: 879 trades · win 30% · avg -0.15R · PF 0.80 · maxDD -151.9R · hold 9d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 145 trades · win 31% · avg +0.03R · PF 1.08 · maxDD -13.9R · hold 89d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 26 trades · win 27% · avg -0.36R · PF 0.50 · maxDD -15.6R · hold 10d | second 35 trades · win 51% · avg +0.28R · PF 1.59 · maxDD -4.9R · hold 12d
- Any uptrend stock (baseline): first 2334 trades · win 35% · avg -0.10R · PF 0.84 · maxDD -311.8R · hold 13d | second 2193 trades · win 34% · avg -0.17R · PF 0.75 · maxDD -408.0R · hold 12d
- Momentum leader: first 649 trades · win 37% · avg -0.13R · PF 0.77 · maxDD -169.4R · hold 38d | second 702 trades · win 38% · avg +0.01R · PF 1.02 · maxDD -80.7R · hold 37d
- Pullback to 20-EMA: first 420 trades · win 26% · avg -0.23R · PF 0.70 · maxDD -109.8R · hold 9d | second 459 trades · win 33% · avg -0.08R · PF 0.89 · maxDD -68.7R · hold 10d
- Weekly breakout (Stage 2): first 38 trades · win 37% · avg +0.22R · PF 1.52 · maxDD -5.5R · hold 97d | second 107 trades · win 29% · avg -0.03R · PF 0.92 · maxDD -13.9R · hold 87d

### By market state
- MID / BULL: 96 trades · win 27% · avg +0.03R · PF 1.07 · maxDD -12.2R · hold 87d
- MID / NEUTRAL: 49 trades · win 39% · avg +0.04R · PF 1.10 · maxDD -5.1R · hold 95d
- SHORT / BULL: 785 trades · win 39% · avg +0.01R · PF 1.01 · maxDD -54.4R · hold 40d
- SHORT / NEUTRAL: 563 trades · win 35% · avg -0.14R · PF 0.77 · maxDD -132.0R · hold 35d
- SHORT / UNKNOWN: 3 trades · win 0% · avg -1.24R · PF 0.00 · maxDD -2.7R · hold 40d
- SWING / BULL: 583 trades · win 29% · avg -0.19R · PF 0.75 · maxDD -145.7R · hold 9d
- SWING / NEUTRAL: 357 trades · win 34% · avg -0.06R · PF 0.91 · maxDD -69.6R · hold 10d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.09R (n=49) | mid score: avg +0.06R (n=48) | high score: avg -0.05R (n=48)
- SHORT: low score: avg -0.14R (n=451) | mid score: avg -0.05R (n=450) | high score: avg +0.01R (n=450)
- SWING: low score: avg -0.26R (n=314) | mid score: avg -0.10R (n=313) | high score: avg -0.07R (n=313)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.11R (n=812) | mid: avg -0.14R (n=812) | high: avg -0.01R (n=812)
- acc20: low: avg -0.12R (n=812) | mid: avg -0.08R (n=812) | high: avg -0.05R (n=812)
- bbw_ratio: low: avg -0.11R (n=812) | mid: avg -0.09R (n=812) | high: avg -0.05R (n=812)
- obv_trend: low: avg -0.03R (n=812) | mid: avg -0.14R (n=812) | high: avg -0.09R (n=812)
- room_r: low: avg -0.19R (n=294) | mid: avg -0.08R (n=294) | high: avg -0.17R (n=294)
- sector_rank: low: avg -0.11R (n=810) | mid: avg -0.12R (n=810) | high: avg -0.02R (n=810)
- ret63: low: avg -0.19R (n=812) | mid: avg +0.02R (n=812) | high: avg -0.08R (n=812)

### All signals vs only the top 3 per day by score
- MID: all 145 trades · win 31% · avg +0.03R · PF 1.08 · maxDD -13.9R · hold 89d | top3 99 trades · win 30% · avg -0.05R · PF 0.88 · maxDD -16.6R · hold 93d
- SHORT: all 1351 trades · win 38% · avg -0.06R · PF 0.90 · maxDD -169.4R · hold 38d | top3 700 trades · win 40% · avg -0.02R · PF 0.97 · maxDD -64.9R · hold 38d
- SWING: all 940 trades · win 31% · avg -0.14R · PF 0.81 · maxDD -155.1R · hold 10d | top3 545 trades · win 32% · avg -0.12R · PF 0.83 · maxDD -105.6R · hold 10d

## Variant: tight_stop
Signals 2584 · not taken (gap) 83 · unfinished 114 · blocked by market filter 6451 · cooldown 5660 · blocked by sector filter 651

### Per setup (net of costs)
- **20-day breakout**: 77 trades · win 35% · avg -0.25R · PF 0.69 · maxDD -25.1R · hold 6d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4561 trades · win 28% · avg -0.13R · PF 0.84 · maxDD -679.2R · hold 8d → _no edge / negative_
- **Momentum leader**: 1352 trades · win 38% · avg -0.06R · PF 0.89 · maxDD -161.3R · hold 36d → _no edge / negative_
- **Pullback to 20-EMA**: 816 trades · win 34% · avg -0.15R · PF 0.78 · maxDD -140.9R · hold 8d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 142 trades · win 30% · avg +0.01R · PF 1.03 · maxDD -13.8R · hold 83d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 29 trades · win 21% · avg -0.72R · PF 0.35 · maxDD -24.2R · hold 5d | second 48 trades · win 44% · avg +0.03R · PF 1.04 · maxDD -8.9R · hold 7d
- Any uptrend stock (baseline): first 2358 trades · win 29% · avg -0.14R · PF 0.82 · maxDD -429.8R · hold 9d | second 2203 trades · win 27% · avg -0.12R · PF 0.85 · maxDD -435.4R · hold 8d
- Momentum leader: first 659 trades · win 37% · avg -0.13R · PF 0.78 · maxDD -161.3R · hold 37d | second 693 trades · win 39% · avg +0.00R · PF 1.00 · maxDD -77.0R · hold 35d
- Pullback to 20-EMA: first 383 trades · win 31% · avg -0.20R · PF 0.72 · maxDD -87.4R · hold 8d | second 433 trades · win 37% · avg -0.11R · PF 0.84 · maxDD -63.9R · hold 8d
- Weekly breakout (Stage 2): first 40 trades · win 35% · avg +0.16R · PF 1.39 · maxDD -5.6R · hold 89d | second 102 trades · win 28% · avg -0.04R · PF 0.90 · maxDD -13.8R · hold 81d

### By market state
- MID / BULL: 97 trades · win 27% · avg +0.04R · PF 1.08 · maxDD -8.9R · hold 80d
- MID / NEUTRAL: 45 trades · win 38% · avg -0.04R · PF 0.91 · maxDD -7.3R · hold 91d
- SHORT / BULL: 785 trades · win 40% · avg -0.00R · PF 1.00 · maxDD -57.7R · hold 38d
- SHORT / NEUTRAL: 564 trades · win 36% · avg -0.14R · PF 0.77 · maxDD -125.4R · hold 34d
- SHORT / UNKNOWN: 3 trades · win 0% · avg -1.24R · PF 0.00 · maxDD -2.7R · hold 40d
- SWING / BULL: 597 trades · win 31% · avg -0.24R · PF 0.68 · maxDD -163.4R · hold 8d
- SWING / NEUTRAL: 296 trades · win 42% · avg -0.00R · PF 1.00 · maxDD -46.2R · hold 8d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.11R (n=48) | mid score: avg -0.05R (n=47) | high score: avg -0.03R (n=47)
- SHORT: low score: avg -0.17R (n=451) | mid score: avg -0.04R (n=450) | high score: avg +0.02R (n=451)
- SWING: low score: avg -0.24R (n=298) | mid score: avg -0.09R (n=297) | high score: avg -0.16R (n=298)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.16R (n=796) | mid: avg -0.13R (n=795) | high: avg +0.00R (n=796)
- acc20: low: avg -0.11R (n=796) | mid: avg -0.07R (n=795) | high: avg -0.10R (n=796)
- bbw_ratio: low: avg -0.12R (n=796) | mid: avg -0.09R (n=795) | high: avg -0.07R (n=796)
- obv_trend: low: avg -0.05R (n=796) | mid: avg -0.15R (n=795) | high: avg -0.09R (n=796)
- room_r: low: avg -0.19R (n=278) | mid: avg -0.11R (n=278) | high: avg -0.16R (n=278)
- sector_rank: low: avg -0.10R (n=794) | mid: avg -0.14R (n=793) | high: avg -0.03R (n=794)
- ret63: low: avg -0.16R (n=796) | mid: avg -0.02R (n=795) | high: avg -0.10R (n=796)

### All signals vs only the top 3 per day by score
- MID: all 142 trades · win 30% · avg +0.01R · PF 1.03 · maxDD -13.8R · hold 83d | top3 98 trades · win 29% · avg -0.03R · PF 0.93 · maxDD -13.3R · hold 86d
- SHORT: all 1352 trades · win 38% · avg -0.06R · PF 0.89 · maxDD -161.3R · hold 36d | top3 700 trades · win 41% · avg -0.02R · PF 0.96 · maxDD -64.9R · hold 37d
- SWING: all 893 trades · win 34% · avg -0.16R · PF 0.77 · maxDD -162.7R · hold 8d | top3 545 trades · win 35% · avg -0.16R · PF 0.77 · maxDD -107.5R · hold 8d

## Variant: wide_stop
Signals 2563 · not taken (gap) 82 · unfinished 114 · blocked by market filter 6440 · cooldown 5660 · blocked by sector filter 640

### Per setup (net of costs)
- **20-day breakout**: 57 trades · win 40% · avg -0.09R · PF 0.82 · maxDD -11.9R · hold 11d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4522 trades · win 42% · avg -0.09R · PF 0.83 · maxDD -461.6R · hold 14d → _no edge / negative_
- **Momentum leader**: 1352 trades · win 38% · avg -0.06R · PF 0.89 · maxDD -161.3R · hold 36d → _no edge / negative_
- **Pullback to 20-EMA**: 816 trades · win 34% · avg -0.15R · PF 0.78 · maxDD -140.9R · hold 8d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 142 trades · win 30% · avg +0.01R · PF 1.03 · maxDD -13.8R · hold 83d → _marginal - could be noise_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 21 trades · win 24% · avg -0.33R · PF 0.48 · maxDD -11.3R · hold 10d | second 36 trades · win 50% · avg +0.05R · PF 1.12 · maxDD -5.3R · hold 12d
- Any uptrend stock (baseline): first 2335 trades · win 42% · avg -0.07R · PF 0.86 · maxDD -245.9R · hold 14d | second 2187 trades · win 41% · avg -0.10R · PF 0.80 · maxDD -298.7R · hold 13d
- Momentum leader: first 649 trades · win 38% · avg -0.13R · PF 0.77 · maxDD -161.3R · hold 37d | second 703 trades · win 39% · avg +0.00R · PF 1.00 · maxDD -77.0R · hold 35d
- Pullback to 20-EMA: first 380 trades · win 31% · avg -0.20R · PF 0.72 · maxDD -87.4R · hold 8d | second 436 trades · win 37% · avg -0.10R · PF 0.84 · maxDD -66.0R · hold 8d
- Weekly breakout (Stage 2): first 37 trades · win 35% · avg +0.12R · PF 1.27 · maxDD -5.6R · hold 87d | second 105 trades · win 29% · avg -0.02R · PF 0.94 · maxDD -13.8R · hold 82d

### By market state
- MID / BULL: 97 trades · win 27% · avg +0.04R · PF 1.08 · maxDD -8.9R · hold 80d
- MID / NEUTRAL: 45 trades · win 38% · avg -0.04R · PF 0.91 · maxDD -7.3R · hold 91d
- SHORT / BULL: 785 trades · win 40% · avg -0.00R · PF 1.00 · maxDD -57.7R · hold 38d
- SHORT / NEUTRAL: 564 trades · win 36% · avg -0.14R · PF 0.77 · maxDD -125.4R · hold 34d
- SHORT / UNKNOWN: 3 trades · win 0% · avg -1.24R · PF 0.00 · maxDD -2.7R · hold 40d
- SWING / BULL: 586 trades · win 31% · avg -0.23R · PF 0.68 · maxDD -157.3R · hold 8d
- SWING / NEUTRAL: 287 trades · win 42% · avg +0.03R · PF 1.05 · maxDD -36.9R · hold 9d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.11R (n=48) | mid score: avg -0.05R (n=47) | high score: avg -0.03R (n=47)
- SHORT: low score: avg -0.17R (n=451) | mid score: avg -0.04R (n=450) | high score: avg +0.02R (n=451)
- SWING: low score: avg -0.24R (n=291) | mid score: avg -0.09R (n=291) | high score: avg -0.11R (n=291)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.16R (n=789) | mid: avg -0.11R (n=789) | high: avg +0.00R (n=789)
- acc20: low: avg -0.12R (n=789) | mid: avg -0.06R (n=789) | high: avg -0.08R (n=789)
- bbw_ratio: low: avg -0.11R (n=789) | mid: avg -0.08R (n=789) | high: avg -0.08R (n=789)
- obv_trend: low: avg -0.04R (n=789) | mid: avg -0.14R (n=789) | high: avg -0.09R (n=789)
- room_r: low: avg -0.19R (n=271) | mid: avg -0.11R (n=271) | high: avg -0.15R (n=271)
- sector_rank: low: avg -0.10R (n=787) | mid: avg -0.14R (n=787) | high: avg -0.02R (n=787)
- ret63: low: avg -0.16R (n=789) | mid: avg -0.03R (n=789) | high: avg -0.08R (n=789)

### All signals vs only the top 3 per day by score
- MID: all 142 trades · win 30% · avg +0.01R · PF 1.03 · maxDD -13.8R · hold 83d | top3 98 trades · win 29% · avg -0.03R · PF 0.93 · maxDD -13.3R · hold 86d
- SHORT: all 1352 trades · win 38% · avg -0.06R · PF 0.89 · maxDD -161.3R · hold 36d | top3 700 trades · win 41% · avg -0.02R · PF 0.96 · maxDD -64.9R · hold 37d
- SWING: all 873 trades · win 35% · avg -0.15R · PF 0.79 · maxDD -146.7R · hold 8d | top3 535 trades · win 36% · avg -0.14R · PF 0.80 · maxDD -89.7R · hold 8d

## Variant: no_extra_filters
Signals 4396 · not taken (gap) 155 · unfinished 171 · blocked by market filter 9068 · cooldown 7721 · blocked by sector filter 0

### Per setup (net of costs)
- **20-day breakout**: 678 trades · win 35% · avg -0.15R · PF 0.77 · maxDD -112.5R · hold 11d → _no edge / negative_
- **Any uptrend stock (baseline)**: 4545 trades · win 36% · avg -0.13R · PF 0.80 · maxDD -645.7R · hold 11d → _no edge / negative_
- **Momentum leader**: 1707 trades · win 37% · avg -0.07R · PF 0.88 · maxDD -187.4R · hold 34d → _no edge / negative_
- **Pullback to 20-EMA**: 1495 trades · win 35% · avg -0.15R · PF 0.78 · maxDD -282.4R · hold 8d → _no edge / negative_
- **Weekly breakout (Stage 2)**: 190 trades · win 29% · avg -0.03R · PF 0.94 · maxDD -20.6R · hold 81d → _no edge / negative_

### First half vs second half of the period (an edge that only exists in one half is suspect)
- 20-day breakout: first 326 trades · win 36% · avg -0.19R · PF 0.71 · maxDD -77.1R · hold 12d | second 352 trades · win 35% · avg -0.12R · PF 0.82 · maxDD -60.0R · hold 10d
- Any uptrend stock (baseline): first 2357 trades · win 37% · avg -0.10R · PF 0.85 · maxDD -304.4R · hold 12d | second 2188 trades · win 36% · avg -0.16R · PF 0.76 · maxDD -394.6R · hold 11d
- Momentum leader: first 811 trades · win 38% · avg -0.08R · PF 0.87 · maxDD -187.4R · hold 36d | second 896 trades · win 36% · avg -0.07R · PF 0.89 · maxDD -145.4R · hold 33d
- Pullback to 20-EMA: first 724 trades · win 32% · avg -0.20R · PF 0.72 · maxDD -163.5R · hold 8d | second 771 trades · win 37% · avg -0.11R · PF 0.84 · maxDD -134.6R · hold 8d
- Weekly breakout (Stage 2): first 62 trades · win 31% · avg +0.03R · PF 1.08 · maxDD -9.8R · hold 84d | second 128 trades · win 28% · avg -0.05R · PF 0.88 · maxDD -20.6R · hold 79d

### By market state
- MID / BULL: 134 trades · win 27% · avg -0.02R · PF 0.95 · maxDD -12.9R · hold 78d
- MID / NEUTRAL: 56 trades · win 34% · avg -0.03R · PF 0.93 · maxDD -11.8R · hold 86d
- SHORT / BULL: 965 trades · win 39% · avg -0.00R · PF 0.99 · maxDD -83.7R · hold 36d
- SHORT / NEUTRAL: 737 trades · win 35% · avg -0.16R · PF 0.75 · maxDD -157.4R · hold 32d
- SHORT / UNKNOWN: 5 trades · win 0% · avg -1.06R · PF 0.00 · maxDD -4.3R · hold 31d
- SWING / BULL: 1525 trades · win 33% · avg -0.21R · PF 0.70 · maxDD -326.7R · hold 9d
- SWING / NEUTRAL: 648 trades · win 39% · avg -0.02R · PF 0.96 · maxDD -92.3R · hold 9d

### Does a higher score help? (terciles within each style)
- MID: low score: avg +0.00R (n=64) | mid score: avg -0.02R (n=63) | high score: avg -0.06R (n=63)
- SHORT: low score: avg -0.13R (n=569) | mid score: avg -0.05R (n=569) | high score: avg -0.04R (n=569)
- SWING: low score: avg -0.25R (n=725) | mid score: avg -0.13R (n=724) | high score: avg -0.08R (n=724)

### Do the extra features separate good trades from bad? (terciles; use only if high and low differ in BOTH halves)
- adx: low: avg -0.14R (n=1357) | mid: avg -0.16R (n=1356) | high: avg -0.04R (n=1357)
- acc20: low: avg -0.12R (n=1357) | mid: avg -0.08R (n=1356) | high: avg -0.14R (n=1357)
- bbw_ratio: low: avg -0.15R (n=1357) | mid: avg -0.07R (n=1356) | high: avg -0.13R (n=1357)
- obv_trend: low: avg -0.05R (n=1357) | mid: avg -0.16R (n=1356) | high: avg -0.13R (n=1357)
- ret63: low: avg -0.23R (n=1357) | mid: avg -0.07R (n=1356) | high: avg -0.04R (n=1357)

### All signals vs only the top 3 per day by score
- MID: all 190 trades · win 29% · avg -0.03R · PF 0.94 · maxDD -20.6R · hold 81d | top3 109 trades · win 28% · avg -0.08R · PF 0.83 · maxDD -15.9R · hold 83d
- SHORT: all 1707 trades · win 37% · avg -0.07R · PF 0.88 · maxDD -187.4R · hold 34d | top3 721 trades · win 41% · avg +0.00R · PF 1.00 · maxDD -62.6R · hold 35d
- SWING: all 2173 trades · win 35% · avg -0.15R · PF 0.78 · maxDD -386.1R · hold 9d | top3 753 trades · win 39% · avg -0.04R · PF 0.93 · maxDD -57.0R · hold 10d

## Variant comparison (average R net, all live setups, first half | second half)
- base: overall -0.088R (2366 trades) | -0.162R | -0.015R
- tight_targets: overall -0.078R (2261 trades) | -0.112R | -0.044R
- wide_targets: overall -0.085R (2436 trades) | -0.165R | -0.006R
- tight_stop: overall -0.094R (2387 trades) | -0.168R | -0.021R
- wide_stop: overall -0.089R (2367 trades) | -0.160R | -0.018R
- no_extra_filters: overall -0.114R (4070 trades) | -0.139R | -0.089R

Pick a variant only if it beats `base` in BOTH halves; otherwise the difference is probably noise.
