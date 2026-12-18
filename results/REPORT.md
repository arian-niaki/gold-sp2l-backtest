# Fibo Retracement (Fibonacci Pullback) Backtest — 11 Symbols x 6 Variants

**Period:** 2021-01-01 to 2025-12-30 (60 months, 5-minute bars)  
**In-sample:** 2021-01-01 to 2024-06-30  
**Holdout:** 2024-07-01 to 2025-12-31  
**Data:** Dukascopy 5-minute bid candles  
**Account:** $10,000 per symbol and variant, risk-based sizing  
**Costs:** spread + $4.20 round-turn commission on FX/metals + 0.015%/calendar day swap  

## Verdict

**No symbol and no variant is profitable after costs.** 0 of 66 symbol-variant combinations have positive net return, 0 have profit factor above 1.00, 0 are positive in-sample and 0 are positive in the holdout.

The least negative combination is **DJIUSD V2** (divergence / simple target / allow overlap): net **-58.8%**, 518 trades, win rate 80.5%, profit factor **0.63**, max drawdown 63.3%, 22 positive / 38 losing months, in-sample -45.9%, holdout -23.9%.

The highest profit factor is **DJIUSD V4** at **0.69** (net -99.9%, 2563 trades, win rate 73.2%).  
The lowest profit factor is **XAGUSD V2** at **0.20**: net -90.2%, 507 trades, win rate 56.2%, 5 positive / 55 losing months. 21 of 66 combinations finish at about -100.0%, so the largest loss is effectively a tie at the account floor.

### Best and worst by symbol (net %)

| Symbol | Least-bad variant | Net % | PF | Most-negative variant | Net % | PF |
|---|---:|---:|---:|---|---:|---:|
| NDXUSD | V2 | -78.0% | 0.58 | V6 | -100.0% | 0.49 |
| DJIUSD | V2 | -58.8% | 0.63 | V6 | -100.0% | 0.67 |
| ETHUSD | V5 | -91.8% | 0.41 | V6 | -100.0% | 0.53 |
| BRNUSD | V5 | -68.5% | 0.52 | V6 | -100.0% | 0.40 |
| XAUUSD | V2 | -69.4% | 0.52 | V6 | -100.0% | 0.55 |
| SPXUSD | V2 | -77.4% | 0.56 | V6 | -100.0% | 0.46 |
| DAXEUR | V2 | -66.8% | 0.60 | V6 | -100.0% | 0.59 |
| XAGUSD | V5 | -89.8% | 0.26 | V6 | -100.0% | 0.29 |
| DSHUSD | V2 | -66.4% | 0.49 | V6 | -100.0% | 0.55 |
| LTCUSD | V2 | -69.8% | 0.59 | V6 | -100.0% | 0.64 |
| EURUSD | V2 | -88.9% | 0.31 | V6 | -100.0% | 0.39 |

## Why every variant loses

The strategy wins most trades, but the payoff is negatively skewed:

- When only entry 1 fills, a win is +0.272R (target 0) and a hard-stop close is at least -0.598R.
- When both entries fill, the simple target is +0.266R on the combined position, while a stop close at -0.87 is at least -1.102R. The dual target keeps the same negative skew.
- The stop is triggered by a **candle close** beyond -0.87, not by an intrabar touch. Candle-close overshoot makes the average loss much larger than 1R.
- Win rates are about 54-82% (most 70-83%), which is close to or below the break-even rate this payoff needs (about 80% for simple target with no costs, higher with costs and overshoot).
- Spreads and commissions are charged on every leg. On short 5-minute swings the spread alone is a large fraction of the 1R risk, especially on XAGUSD and EURUSD.

### Variant aggregates across the 11 symbols

| Variant | Rule set | Trades | Avg net % | Avg PF | Avg win % | Net P/L ($) | Gross before costs ($) | Spread ($) | Commission ($) | Swap ($) | Avg max DD % | Positive months |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V1 | no-div / simple target / block until close | 29,689 | -99.9% | 0.49 | 75.4% | -$109,875 | -$42,187 | $61,712 | $3,865 | $2,111 | 99.9% | 64 / 660 |
| V2 | divergence / simple target / allow overlap | 5,622 | -75.1% | 0.49 | 75.8% | -$82,657 | -$34,446 | $44,462 | $2,202 | $1,548 | 76.6% | 200 / 660 |
| V3 | no-div / simple target / allow overlap | 37,034 | -100.0% | 0.48 | 75.1% | -$109,987 | -$45,145 | $59,062 | $3,736 | $2,044 | 100.0% | 57 / 660 |
| V4 | no-div / dual target / block until close | 29,505 | -99.9% | 0.52 | 70.5% | -$109,886 | -$43,223 | $60,602 | $3,730 | $2,331 | 99.9% | 62 / 660 |
| V5 | divergence / dual target / allow overlap | 5,622 | -76.5% | 0.51 | 69.5% | -$84,171 | -$36,410 | $44,014 | $2,151 | $1,596 | 77.9% | 201 / 660 |
| V6 | no-div / dual target / allow overlap | 37,034 | -100.0% | 0.51 | 70.0% | -$109,990 | -$45,799 | $58,388 | $3,590 | $2,212 | 100.0% | 57 / 660 |

Notes: Net P/L is the sum over 11 separate $10,000 accounts. Gross before costs adds spread, commission and swap back to net P/L. Gross is negative for every variant, so the result is not caused by costs alone; costs make the loss much larger.

### Robustness check on swing size (XAUUSD, V1, after costs)

The brief does not define a numeric swing size. A sensitivity check with different fractal lookbacks and minimum swing filters keeps the sign negative:

| Pivot lookback (bars each side) | Min swing (x ATR14) | Signals | Trades | Win % | PF | Net % |
|---:|---:|---:|---:|---:|---:|---:|
| 12 | 2 | 3,593 | 2,920 | 79.8 | 0.51 | -99.84 |
| 12 | 4 | 3,064 | 2,507 | 81.5 | 0.56 | -99.2 |
| 24 | 2 | 1,779 | 1,490 | 82.1 | 0.70 | -87.4 |
| 24 | 4 | 1,756 | 1,471 | 82.2 | 0.70 | -87.6 |
| 48 | 4 | 855 | 719 | 79.4 | 0.65 | -71.6 |
| 96 | 4 | 485 | 395 | 78.0 | 0.67 | -49.2 |

## Full results: all 66 symbol-variant combinations

Net and DD are percentages of the initial $10,000 account. "Months" is positive/losing months out of 60. Long and short columns show trade count and net P/L in USD. IS = in-sample (Jan 2021-Jun 2024), OOS = holdout (Jul 2024-Dec 2025).

| Symbol | Var | Net % | Trades | Win % | PF | Max DD % | +Months | -Months | Long tr | Long P/L $ | Long win % | Short tr | Short P/L $ | Short win % | IS % | OOS % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| NDXUSD | V1 | -99.79 | 2617 | 80.2 | 0.48 | 99.8 | 10 | 50 | 1240 | -4491.83 | 80.0 | 1377 | -5487.34 | 80.4 | -99.04 | -78.26 |
| NDXUSD | V2 | -78.01 | 538 | 79.4 | 0.58 | 79.4 | 15 | 45 | 240 | -963.84 | 81.3 | 298 | -6837.65 | 77.9 | -49.81 | -56.20 |
| NDXUSD | V3 | -99.98 | 3332 | 79.9 | 0.46 | 100.0 | 7 | 53 | 1570 | -4088.10 | 80.2 | 1762 | -5910.13 | 79.6 | -99.85 | -87.99 |
| NDXUSD | V4 | -99.84 | 2595 | 71.5 | 0.50 | 99.8 | 7 | 53 | 1227 | -4252.25 | 72.0 | 1368 | -5732.13 | 71.1 | -99.25 | -79.26 |
| NDXUSD | V5 | -78.81 | 538 | 69.9 | 0.60 | 80.3 | 16 | 44 | 240 | -894.72 | 71.3 | 298 | -6986.75 | 68.8 | -51.80 | -56.04 |
| NDXUSD | V6 | -99.99 | 3332 | 71.3 | 0.49 | 100.0 | 6 | 54 | 1570 | -3836.50 | 71.9 | 1762 | -6162.24 | 70.8 | -99.89 | -88.91 |
| DJIUSD | V1 | -99.84 | 2574 | 80.1 | 0.66 | 99.8 | 6 | 54 | 1226 | -3694.32 | 81.1 | 1348 | -6289.41 | 79.3 | -96.49 | -95.37 |
| DJIUSD | V2 | -58.84 | 518 | 80.5 | 0.63 | 63.3 | 22 | 38 | 228 | -441.14 | 84.6 | 290 | -5443.36 | 77.2 | -45.94 | -23.87 |
| DJIUSD | V3 | -99.99 | 3173 | 79.4 | 0.64 | 100.0 | 5 | 55 | 1483 | -3485.08 | 80.0 | 1690 | -6514.25 | 78.9 | -99.24 | -99.12 |
| DJIUSD | V4 | -99.88 | 2563 | 73.2 | 0.69 | 99.9 | 9 | 51 | 1219 | -3568.19 | 75.7 | 1344 | -6420.20 | 70.9 | -97.16 | -95.92 |
| DJIUSD | V5 | -60.25 | 518 | 72.0 | 0.66 | 64.0 | 23 | 37 | 228 | -453.72 | 75.4 | 290 | -5571.09 | 69.3 | -45.82 | -26.63 |
| DJIUSD | V6 | -100.00 | 3173 | 72.7 | 0.67 | 100.0 | 6 | 54 | 1483 | -3446.19 | 74.6 | 1690 | -6553.33 | 71.0 | -99.39 | -99.20 |
| ETHUSD | V1 | -100.00 | 3129 | 74.0 | 0.49 | 100.0 | 4 | 56 | 1549 | -3343.42 | 76.4 | 1580 | -6656.55 | 71.6 | -100.00 | -91.61 |
| ETHUSD | V2 | -92.15 | 519 | 72.4 | 0.37 | 92.9 | 14 | 46 | 258 | -3832.81 | 76.0 | 261 | -5381.71 | 69.0 | -81.96 | -56.45 |
| ETHUSD | V3 | -100.00 | 4030 | 73.9 | 0.49 | 100.0 | 4 | 56 | 1966 | -3097.58 | 75.9 | 2064 | -6902.42 | 72.0 | -100.00 | -98.53 |
| ETHUSD | V4 | -100.00 | 3108 | 69.0 | 0.52 | 100.0 | 3 | 57 | 1535 | -3637.55 | 70.9 | 1573 | -6362.42 | 67.1 | -100.00 | -91.55 |
| ETHUSD | V5 | -91.81 | 519 | 65.9 | 0.41 | 92.8 | 14 | 46 | 258 | -3781.91 | 67.1 | 261 | -5399.31 | 64.8 | -81.21 | -56.43 |
| ETHUSD | V6 | -100.00 | 4030 | 68.2 | 0.53 | 100.0 | 4 | 56 | 1966 | -3211.47 | 69.7 | 2064 | -6788.53 | 66.9 | -100.00 | -98.82 |
| BRNUSD | V1 | -99.96 | 2416 | 74.5 | 0.40 | 100.0 | 4 | 56 | 1203 | -4627.18 | 75.9 | 1213 | -5369.02 | 73.1 | -99.17 | -95.44 |
| BRNUSD | V2 | -68.81 | 467 | 75.8 | 0.49 | 69.3 | 22 | 38 | 202 | -2434.20 | 79.7 | 265 | -4446.61 | 72.8 | -60.58 | -20.87 |
| BRNUSD | V3 | -99.99 | 2934 | 74.1 | 0.36 | 100.0 | 4 | 56 | 1424 | -4328.04 | 75.8 | 1510 | -5671.43 | 72.5 | -99.80 | -97.37 |
| BRNUSD | V4 | -99.97 | 2404 | 70.0 | 0.45 | 100.0 | 2 | 58 | 1200 | -4395.39 | 71.6 | 1204 | -5601.50 | 68.5 | -99.27 | -95.74 |
| BRNUSD | V5 | -68.46 | 467 | 71.3 | 0.52 | 68.9 | 22 | 38 | 202 | -2185.31 | 75.7 | 265 | -4660.32 | 67.9 | -62.00 | -16.99 |
| BRNUSD | V6 | -100.00 | 2934 | 69.9 | 0.40 | 100.0 | 3 | 57 | 1424 | -4032.35 | 71.5 | 1510 | -5967.20 | 68.4 | -99.82 | -97.51 |
| XAUUSD | V1 | -99.84 | 2920 | 79.8 | 0.51 | 99.9 | 11 | 49 | 1432 | -4505.21 | 82.3 | 1488 | -5478.78 | 77.4 | -99.39 | -73.84 |
| XAUUSD | V2 | -69.42 | 534 | 80.3 | 0.52 | 69.6 | 20 | 40 | 241 | -3341.24 | 80.1 | 293 | -3600.61 | 80.5 | -58.61 | -26.11 |
| XAUUSD | V3 | -99.97 | 3593 | 79.7 | 0.50 | 100.0 | 5 | 55 | 1753 | -4950.78 | 81.8 | 1840 | -5045.75 | 77.8 | -99.80 | -82.45 |
| XAUUSD | V4 | -99.88 | 2906 | 73.1 | 0.57 | 99.9 | 9 | 51 | 1427 | -4462.20 | 76.1 | 1479 | -5525.87 | 70.3 | -99.45 | -78.46 |
| XAUUSD | V5 | -73.33 | 534 | 71.9 | 0.53 | 73.5 | 21 | 39 | 241 | -3325.94 | 73.9 | 293 | -4006.98 | 70.3 | -61.37 | -30.96 |
| XAUUSD | V6 | -99.98 | 3593 | 73.0 | 0.55 | 100.0 | 5 | 55 | 1753 | -4960.59 | 75.8 | 1840 | -5037.09 | 70.4 | -99.84 | -85.23 |
| SPXUSD | V1 | -99.94 | 2509 | 77.0 | 0.48 | 99.9 | 3 | 57 | 1154 | -3842.70 | 78.2 | 1355 | -6151.68 | 76.0 | -99.62 | -85.31 |
| SPXUSD | V2 | -77.39 | 573 | 77.7 | 0.56 | 79.1 | 16 | 44 | 248 | -3451.75 | 79.4 | 325 | -4287.29 | 76.3 | -64.81 | -35.76 |
| SPXUSD | V3 | -100.00 | 3150 | 76.5 | 0.44 | 100.0 | 2 | 58 | 1421 | -3852.36 | 77.6 | 1729 | -6147.17 | 75.6 | -99.92 | -94.51 |
| SPXUSD | V4 | -99.95 | 2487 | 71.1 | 0.49 | 100.0 | 3 | 57 | 1140 | -3835.79 | 72.6 | 1347 | -6159.14 | 69.8 | -99.63 | -86.21 |
| SPXUSD | V5 | -77.43 | 573 | 70.7 | 0.58 | 79.1 | 16 | 44 | 248 | -3935.39 | 70.2 | 325 | -3807.82 | 71.1 | -64.96 | -35.59 |
| SPXUSD | V6 | -100.00 | 3150 | 70.5 | 0.46 | 100.0 | 2 | 58 | 1421 | -3865.13 | 71.6 | 1729 | -6134.50 | 69.7 | -99.92 | -95.14 |
| DAXEUR | V1 | -99.41 | 2647 | 80.7 | 0.59 | 99.4 | 10 | 50 | 1226 | -4226.86 | 83.4 | 1421 | -5713.71 | 78.3 | -97.44 | -76.81 |
| DAXEUR | V2 | -66.76 | 552 | 80.6 | 0.60 | 70.1 | 28 | 32 | 252 | -2285.03 | 79.8 | 300 | -4390.49 | 81.3 | -57.61 | -21.58 |
| DAXEUR | V3 | -99.94 | 3333 | 80.3 | 0.58 | 99.9 | 12 | 48 | 1524 | -4040.12 | 82.6 | 1809 | -5953.80 | 78.3 | -99.56 | -86.18 |
| DAXEUR | V4 | -99.36 | 2627 | 72.2 | 0.61 | 99.4 | 10 | 50 | 1215 | -4158.36 | 74.4 | 1412 | -5777.91 | 70.3 | -97.48 | -74.74 |
| DAXEUR | V5 | -70.27 | 552 | 70.1 | 0.60 | 74.0 | 29 | 31 | 252 | -2624.18 | 68.3 | 300 | -4403.21 | 71.7 | -62.25 | -21.26 |
| DAXEUR | V6 | -99.95 | 3333 | 71.3 | 0.59 | 100.0 | 14 | 46 | 1524 | -4041.03 | 73.2 | 1809 | -5953.56 | 69.8 | -99.63 | -85.26 |
| XAGUSD | V1 | -100.00 | 2717 | 54.3 | 0.22 | 100.0 | 0 | 60 | 1350 | -5663.43 | 54.4 | 1367 | -4336.56 | 54.1 | -100.00 | -95.70 |
| XAGUSD | V2 | -90.15 | 507 | 56.2 | 0.20 | 90.2 | 5 | 55 | 235 | -4205.19 | 56.2 | 272 | -4809.93 | 56.3 | -83.88 | -38.90 |
| XAGUSD | V3 | -100.00 | 3393 | 54.1 | 0.24 | 100.0 | 0 | 60 | 1670 | -5686.42 | 54.0 | 1723 | -4313.58 | 54.1 | -100.00 | -98.32 |
| XAGUSD | V4 | -100.00 | 2694 | 58.6 | 0.26 | 100.0 | 0 | 60 | 1338 | -5343.57 | 59.8 | 1356 | -4656.42 | 57.4 | -100.00 | -95.14 |
| XAGUSD | V5 | -89.81 | 507 | 62.3 | 0.26 | 89.8 | 6 | 54 | 235 | -3633.23 | 63.8 | 272 | -5348.12 | 61.0 | -83.26 | -39.15 |
| XAGUSD | V6 | -100.00 | 3393 | 58.4 | 0.29 | 100.0 | 0 | 60 | 1670 | -5335.26 | 59.6 | 1723 | -4664.74 | 57.3 | -100.00 | -98.17 |
| DSHUSD | V1 | -100.00 | 2081 | 77.5 | 0.55 | 100.0 | 4 | 56 | 1202 | -5810.55 | 77.5 | 879 | -4189.45 | 77.4 | -100.00 | -93.15 |
| DSHUSD | V2 | -66.37 | 374 | 78.9 | 0.49 | 67.0 | 21 | 31 | 183 | -2213.40 | 80.9 | 191 | -4423.44 | 77.0 | -51.59 | -30.53 |
| DSHUSD | V3 | -100.00 | 2586 | 77.5 | 0.56 | 100.0 | 6 | 54 | 1454 | -4812.27 | 77.2 | 1132 | -5187.73 | 77.9 | -100.00 | -96.24 |
| DSHUSD | V4 | -100.00 | 2071 | 72.6 | 0.58 | 100.0 | 6 | 54 | 1198 | -5953.01 | 74.5 | 873 | -4046.99 | 70.1 | -100.00 | -91.62 |
| DSHUSD | V5 | -68.04 | 374 | 69.3 | 0.52 | 68.8 | 21 | 31 | 183 | -2046.76 | 73.8 | 191 | -4757.03 | 64.9 | -51.40 | -34.24 |
| DSHUSD | V6 | -100.00 | 2586 | 72.0 | 0.55 | 100.0 | 5 | 55 | 1454 | -4185.09 | 73.9 | 1132 | -5814.91 | 69.5 | -100.00 | -95.56 |
| LTCUSD | V1 | -99.98 | 3301 | 81.1 | 0.61 | 100.0 | 9 | 51 | 1678 | -5200.26 | 81.6 | 1623 | -4797.56 | 80.5 | -99.93 | -68.52 |
| LTCUSD | V2 | -69.76 | 568 | 82.2 | 0.59 | 72.2 | 22 | 38 | 281 | -3576.65 | 82.9 | 287 | -3399.44 | 81.5 | -57.62 | -28.64 |
| LTCUSD | V3 | -100.00 | 4120 | 81.0 | 0.63 | 100.0 | 9 | 51 | 2083 | -4556.63 | 81.6 | 2037 | -5443.22 | 80.5 | -99.99 | -80.36 |
| LTCUSD | V4 | -99.98 | 3283 | 74.5 | 0.64 | 100.0 | 10 | 50 | 1670 | -5215.38 | 75.3 | 1613 | -4782.50 | 73.7 | -99.92 | -72.00 |
| LTCUSD | V5 | -74.33 | 568 | 72.0 | 0.58 | 76.5 | 20 | 40 | 281 | -3579.33 | 74.7 | 287 | -3854.00 | 69.3 | -63.28 | -30.10 |
| LTCUSD | V6 | -100.00 | 4120 | 74.1 | 0.64 | 100.0 | 10 | 50 | 2083 | -4750.82 | 74.9 | 2037 | -5249.05 | 73.2 | -99.99 | -82.08 |
| EURUSD | V1 | -99.99 | 2778 | 70.7 | 0.40 | 100.0 | 3 | 57 | 1418 | -6021.36 | 72.1 | 1360 | -3977.95 | 69.3 | -99.86 | -95.07 |
| EURUSD | V2 | -88.91 | 472 | 69.9 | 0.31 | 89.5 | 15 | 45 | 227 | -3512.12 | 71.8 | 245 | -5378.98 | 68.2 | -81.82 | -39.01 |
| EURUSD | V3 | -100.00 | 3390 | 69.9 | 0.38 | 100.0 | 3 | 57 | 1708 | -6249.50 | 71.4 | 1682 | -3750.48 | 68.3 | -99.99 | -97.33 |
| EURUSD | V4 | -100.00 | 2767 | 69.5 | 0.42 | 100.0 | 3 | 57 | 1411 | -5811.83 | 70.0 | 1356 | -4187.71 | 69.0 | -99.90 | -95.39 |
| EURUSD | V5 | -89.16 | 472 | 68.9 | 0.34 | 89.8 | 13 | 47 | 227 | -3717.23 | 70.5 | 245 | -5198.52 | 67.3 | -81.90 | -40.09 |
| EURUSD | V6 | -100.00 | 3390 | 68.8 | 0.39 | 100.0 | 2 | 58 | 1708 | -6067.61 | 69.7 | 1682 | -3932.37 | 68.0 | -99.99 | -97.49 |

## Cost specification used

All prices are treated as mid prices. Half the spread is charged on entry and half on exit of every leg. Commission is $4.20 per lot round turn on EURUSD, XAUUSD and XAGUSD only. Indices, Brent and crypto have zero commission. Swap/financing is 0.015% of open notional per calendar day in both directions, including weekends. Crypto is capped at 1:10 leverage per position and weekend candles are removed.

| Symbol | Dukascopy file | Spread (price units) | Commission / lot round turn | Lot size | Leverage cap | Weekend bars |
|---|---|---:|---:|---:|---:|---|
| NDXUSD | usatechidxusd | 1.5 | $0 | - | none | n/a |
| DJIUSD | usa30idxusd | 4 | $0 | - | none | n/a |
| ETHUSD | ethusd | 1.5 | $0 | - | 1:10 | removed |
| BRNUSD | brentcmdusd | 0.04 | $0 | - | none | n/a |
| XAUUSD | xauusd | 0.3 | $4.20 | 100 | none | n/a |
| SPXUSD | usa500idxusd | 0.6 | $0 | - | none | n/a |
| DAXEUR | deuidxeur | 1.5 | $0 | - | none | n/a |
| XAGUSD | xagusd | 0.03 | $4.20 | 5000 | none | n/a |
| DSHUSD | dshusd | 0.03 | $0 | - | 1:10 | removed |
| LTCUSD | ltcusd | 0.06 | $0 | - | 1:10 | removed |
| EURUSD | eurusd | 0.00012 | $4.20 | 100000 | none | n/a |

## Assumptions and interpretation of the PDF

The PDF describes the idea but does not give exact code-level rules. The workspace did not contain the earlier `gold-sp2l-backtest` files, so this is a standalone implementation from the brief. The following standard readings were used:

1. **Swing detection:** fractal pivots with 12 bars (1 hour) on each side. A swing is the leg between an alternating swing low and swing high. A higher high without a new swing low, or a lower low without a new swing high, adjusts the swing to the new extreme. A swing must be at least 2 x ATR(14) at the pivot; otherwise it is treated as a base/noise and skipped.
2. **Fibonacci orientation:** 0 is the end of the swing (swing high for a short setup, swing low for a long setup) and 1 is the start of the swing. Extension levels are negative beyond 0: entry 1 = -0.272, entry 2 = -0.618, target 2 = -0.414, target 1 = 0, stop = -0.87. Retracement 0.382 and cancel 0.786 sit between 0 and 1.
3. **38% retracement condition:** after the swing is confirmed, price must retrace at least 38.2% of the swing before entry 1 can trigger. A swing that is exceeded before a 38.2% retracement is invalid and is adjusted to the next swing. If price reaches 0.786 retracement before entry 1, the pending setup is cancelled.
4. **Entry fills:** entry 1 and entry 2 are resting orders. Entry 1 triggers when price trades into -0.272; entry 2 triggers when price trades into -0.618. Entry 2 size is 2 x entry 1 size (total 3 units if both fill). If price gaps through entry 1, the fill is at the bar open; entry 2 is filled at its level. Entry is not allowed on or before the pivot confirmation bar, so there is no look-ahead.
5. **Simple target:** if only entry 1 fills, all units exit at 0. If entry 2 also fills, all units exit at -0.414.
6. **Dual target:** if only entry 1 fills, all units exit at 0. If entry 2 fills, 50% of total units exit at -0.414. After that first half exits, the stop for the remainder moves to a candle close beyond -0.618, and the remaining 50% exits at -0.272.
7. **Stop exit:** exit at the candle close when a short closes at or above -0.87, or a long closes at or below -0.87. The same close rule is used for the moved stop at -0.618 in the dual variant. There is no intrabar stop at the level. This follows the PDF wording "close of candle above/below -0.87".
8. **Intrabar ambiguity:** if entry 2 and the first target are both inside the same candle, entry 2 is assumed to fill and the target is not assumed to hit in that same candle. If the first and second dual targets are both inside the same candle, only the first half exits in that candle. No target is assumed on the entry-1 candle. If a target and a stop-close happen in the same candle, the target is taken first and the stop applies to the remainder at the close. These rules avoid optimistic path assumptions.
9. **Divergence (V2 and V5):** RSI(14) with Wilder smoothing on closes. A short signal needs regular bearish divergence: the swing high is higher than the previous swing high, while RSI at the new high is lower. A long signal needs regular bullish divergence: the swing low is lower than the previous swing low, while RSI at the new low is higher. Divergence is measured at the swing pivot. No previous same-type swing means no divergence.
10. **Position blocking:** in V1 and V4 a new position is skipped if any position is open at the start of the entry bar. In V2, V3, V5 and V6 all signals are taken and positions may overlap. Each overlapping position is sized independently at 1% risk.
11. **Sizing:** each symbol-variant starts with $10,000. Entry 1 size risks 1% of current equity from entry 1 to the -0.87 stop. Entry 2 is 2 x entry 1 size, so a full stop with both entries risks about 1.10R before overshoot. Crypto notional is capped at 10 x equity. Other symbols have no leverage cap.
12. **Costs:** spread is taken from a standard cost table (EURUSD 1.2 pips, XAUUSD $0.30, XAGUSD $0.03, index spreads 0.6-4.0 points, Brent $0.04, ETH $1.50, LTC $0.06, DSH $0.03). Commission is $4.20 per lot round turn on EURUSD, XAUUSD and XAGUSD. Swap is 0.015% of notional per calendar day. The earlier repo cost file was not available, so the EURUSD cost spec was added here (1.2 pips + $4.20/lot).
13. **Account and statistics:** one independent $10,000 account per symbol-variant, no portfolio netting. Open positions at the end are closed at the final bar close and count as trades. Max drawdown is peak-to-trough on the mark-to-market equity curve. Profit factor is gross winning trade P/L divided by gross losing trade P/L after costs. Monthly counts use the 60 full calendar months Jan 2021-Dec 2025; a flat month is neither positive nor losing.

## Files

- `results/summary.csv` — all 66 rows with every metric (committed).
- `results/monthly_returns.csv` — monthly return and equity for every symbol-variant (60 months each; generated locally by `npm run backtest`).
- `results/summary.json` — machine-readable summary and signal counts (generated locally by `npm run backtest`).
- `src/config.mjs`, `src/engine.mjs` — rules, costs and simulation engine.
- `scripts/run_backtest.mjs`, `scripts/download_data.sh` — reproducibility.

## خلاصه فارسی

نتیجه کلی: **هیچ‌کدام از ۱۱ نماد و هیچ‌کدام از ۶ حالت استراتژی بعد از هزینه‌ها سودده نبودند.** 66 ترکیب بررسی شد؛ صفر ترکیب بازده مثبت، صفر ترکیب Profit Factor بالای ۱، صفر ترکیب در بازه In-Sample مثبت و صفر ترکیب در Holdout مثبت داشت.

بهترین حالت از نظر کمترین ضرر: **DJIUSD V2** با بازده **-58.8%**، 518 معامله، وین‌ریت 80.5%، Profit Factor 0.63، حداکثر افت سرمایه 63.3% و 22 ماه مثبت در برابر 38 ماه منفی؛ In-Sample -45.9% و Holdout -23.9%.  
بالاترین Profit Factor متعلق به **DJIUSD V4** با 0.69 است (بازده -99.9%).  
کمترین Profit Factor متعلق به **XAGUSD V2** با 0.20 است (بازده -90.2%، 507 معامله، وین‌ریت 56.2%). 21 ترکیب از 66 ترکیب تقریباً به -۱۰۰٪ رسیده‌اند، پس بدترین ضرر عملاً در کف حساب برابر است.

علت اصلی ضرر: بردها معمولاً حدود ۰.۲۷R هستند، اما استاپ با **بسته شدن کندل** بالای ۰.۸۷- اجرا می‌شود و به‌خاطر فاصله کندل تا سطح استاپ، میانگین ضرر خیلی بیشتر از ۱R می‌شود. وین‌ریت ۷۰ تا ۸۳ درصد است ولی برای این نسبت سود به ضرر کافی نیست. حتی قبل از اسپرد و کمیسیون هم جمع سود خالص همه حالت‌ها منفی است؛ هزینه‌ها ضرر را بزرگ‌تر می‌کنند. XAGUSD و EURUSD به‌خاطر نسبت اسپرد به دامنه نوسان کوچک، بدترین نتیجه را دارند.

مفروضات مهم: پیوت فرکتال ۱۲ کندلی در هر طرف، حداقل دامنه سوینگ ۲ برابر ATR(14)، الزام اصلاح حداقل ۳۸.۲٪ قبل از ورود، لغو سفارش با رسیدن به ۰.۷۸۶، ورود اول در ۰.۲۷۲- و ورود دوم در ۰.۶۱۸- با دو برابر حجم، تارگت ساده ۰ و ۰.۴۱۴-، تارگت دوگانه ۵۰٪ در ۰.۴۱۴- و ۵۰٪ در ۰.۲۷۲- با انتقال استاپ به کلوز بالای ۰.۶۱۸-، استاپ کلوز بالای/زیر ۰.۸۷-، واگرایی RSI(14) معمولی، ریسک ۱٪ در هر معامله روی حساب ۱۰ هزار دلاری، اسپرد نیمه در ورود و نیمه در خروج، کمیسیون ۴.۲۰ دلار رفت‌وبرگشت برای فارکس/فلزات، و سواپ ۰.۰۱۵٪ روزانه. در کندل‌هایی که هم ورود دوم و هم تارگت لمس می‌شود، فرض محافظه‌کارانه این است که اول ورود دوم فعال شود و تارگت همان کندل لحاظ نشود.
