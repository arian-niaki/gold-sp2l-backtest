# Hooper Algo Stacked Dip (Buy the Dip in a Stacked Daily Uptrend): 11 Symbols, 5 Years, Plain and Filtered

**Phase 1 of Arian's request.** The strategy card is from the Instagram reel of hooper.algo.fxx (13 Oct 2026): buy the dip in a stacked daily uptrend only when price pulls back with a bearish daily candle, buy stop above that candle's high, stop below its low, 2R target, cancel if the low breaks first. Every rule is coded on daily bars derived from the repo's 1-minute Dukascopy bid data, entries/exits are simulated on 1-minute bars, same costs, split, gates and prop checks as the earlier reports. Phase 2 (the NVIDIA repositories applied on these results) is a separate later request and is not in this report.

## 0. Scope, data, assumptions and headline

- **Data:** Dukascopy 1-minute bid, 2021-01-01..2025-12-30, 11 symbols (NDXUSD, DJIUSD, SPXUSD, DAXEUR, EURUSD, XAUUSD, XAGUSD, BRNUSD, ETHUSD, LTCUSD, DSHUSD). UTC days starting 00:00 UTC. Daily OHLC built from the same 1-minute bars.
- **Costs:** half spread per side, 4.20 USD/lot round trip commission on FX and metals (zero on indices, oil and crypto), swap 0.015% of notional per calendar night held.
- **Sizing:** risk budget 100 USD (1% of 10,000) / R where R = |entry - stop|, leverage capped per symbol (100x indices/FX/metals/oil, 10x crypto). The 0.05% risk columns scale the same trades to 5 USD risk per trade.
- **Split:** IS 2021-01-01..2024-06-30, holdout 2024-07-01..2025-12-30. Trades are classified by exit day (when the P&L is booked). 4-fold walk-forward: 2022H2, 2023H1, 2023H2, 2024H1. Gates: ROBUST / PROMISING / WEAK / FAIL_* with the repo definitions (IS prop-valid, OOS net > 0, OOS trades >= 30, OOS prop pass, WF >= 3/4, neighbour stability, Monte Carlo P12 <= 0.50).
- **Prop checks:** 5% daily loss from day-start balance, 12% total drawdown, worst day, max DD, worst month, losing months, crypto flat Fri-Sun, leverage caps, and the SGB under-30-seconds rule: profit from trades held under 30 seconds must be <= 20% of the stage target (20% of 8% of 10,000 = 160 USD). Under-30-second profit was 0 USD in IS and 0 USD in OOS for the base on every symbol.
- **Discipline:** every variant was fixed before the holdout was looked at. Per symbol and filter family the variant is chosen on IS only. OOS is evaluated once per variant and every variant is reported, passing or failing. Improvement bar (same as the NY-box filter study): IS valid and IS net > 0; OOS net >= base; OOS PF >= base; OOS trades >= 30; OOS max DD <= base; OOS worst day <= base; OOS prop pass; WF >= 3/4; neighbour stability; MC P12 <= 0.50. `real improvement` = passes the full bar and changes at least one OOS outcome.
- **Rows:** 11 plain rows + 396 filter rows (36 variants x 11 symbols) = 407 rows in `results/hooper_stacked_dip/filter_matrix.csv`.

### Rules as implemented

| Step | Implementation |
|---|---|
| 1. Trend stack | Daily EMA3 > EMA7 > EMA50 on daily closes, computed **including Candle 1 close** (Candle 1 is closed at the moment the setup is evaluated, so its close is part of the stack). EMA seeded with the first close of the sample; setups need at least 56 daily bars of history. |
| 2. Volatility | Standard **Wilder ATR(14)** on daily true range. Base "flat or falling": ATR[t] <= ATR[t-1]. Variant: strict ATR[t] < ATR[t-1]. Variant: filter off. |
| 3. Pullback | Candle 1 = last completed daily candle (day di-1, 00:00 UTC boundaries); bearish when close < open. |
| 4. Trap | The order is placed at **01:00 UTC** of day di (first 1m bar at/after 01:00). Buy stop = Candle 1 high + buffer. Base buffer = **1 tick/point** ("just above the high"; tick table below). Variants: 0, 0.05 x ATR, 0.1 x ATR. |
| 5. Cancel | If any 1m bar before the fill trades to or below Candle 1 low, the order is cancelled. If one bar touches both the cancel level and the entry level, the **cancel wins** (conservative). |
| 6. Fill | Stop fill at the level; if the bar opens beyond the level, fill at the open. No fill on the bar that places the order before 01:00; the 01:00 bar itself can fill. |
| 7. Stop | Base: Candle 1 low exactly. Variants: low - 0.05 x ATR, low - 0.1 x ATR. R = fill - stop; units = 100 / R capped by leverage. |
| 8. Target | Base: fill + 2R. Variants: 1R, 1.5R, 3R, partial 1R + runner 2R (half at 1R, stop to breakeven on the runner, rest at 2R). |
| 9. Breakeven | Variant: stop moved to entry after price reaches +1R; applies from the bar after the bar that reached +1R. |
| 10. Time stop | Variants: exit at the close of the first 1m bar at/after 4, 8 or 12 hours in the trade. |
| 11. Expiry | Base: end of day (24:00 UTC of the entry day di). Variants: 01:00+2h, 01:00+4h, end of the next day. |
| 12. Hard horizon | Any position still open is closed at the last 1m bar of the next trading day after the entry day (entry_day+1 in the data's trading-day index; for non-crypto symbols the next trading day can be Monday after a Friday entry). This is only a backstop; with base end-of-day expiry most trades end earlier. |
| 13. Frequency | Long only (base). One order/trade at a time per symbol. A new day's setup is only placed at 01:00 UTC if flat and with no live order at that moment; if the previous day's order is still pending (next-day expiry variant), the new day has no setup. No pyramiding. |
| 14. Crypto weekend | Base on: no new setups on Friday, Saturday, Sunday for ETHUSD/LTCUSD/DSHUSD; a live order is cancelled at Friday end and any open crypto position is closed at the last bar of Friday (23:59 UTC). Variant: rule off. |
| 15. Ties / gaps | Inside a 1m bar the stop is checked before the target; a gap through stop or target fills at the open. |
| 16. Short mirror | Separate labelled variant: EMA3 < EMA7 < EMA50, ATR flat or falling, bullish Candle 1, sell stop 1 tick below Candle 1 low, stop 1 tick above Candle 1 high, target 2R, same expiry, costs and rules. |

Tick/point used for the 1-tick buffer: NDXUSD 1.0, DJIUSD 1.0, SPXUSD 1.0, DAXEUR 1.0, EURUSD 1e-05, XAUUSD 0.01, XAGUSD 0.001, BRNUSD 0.01, ETHUSD 0.01, LTCUSD 0.01, DSHUSD 0.0001.

### Assumptions that extend or interpret the card

| # | Card says | What this study does |
|---|---|---|
| 1 | Daily trend stack EMA 3 > 7 > 50 | Measured on daily closes including Candle 1 close (Candle 1 is complete when the setup is evaluated). EMA seeded with the first sample close. |
| 2 | ATR (standard 14) flat or falling | Standard Wilder ATR(14) on daily true range; base ATR[t] <= ATR[t-1], strict < tested as a variant, off tested as a variant. |
| 3 | Candle 1 is the last closed daily | Day di-1 on the repo's 00:00 UTC boundaries. For non-crypto symbols days are the trading days present in the data (no weekend daily bars). |
| 4 | 1 hour after rollover | 01:00 UTC; the order is placed at the first 1m bar at/after 01:00 and can fill on that same bar. |
| 5 | Buy stop just above Candle 1 high | Base buffer = 1 tick/point (table above); variants 0, 0.05 x ATR, 0.1 x ATR. |
| 6 | Cancel if the low breaks | Any 1m low <= Candle 1 low before the fill cancels; if the same bar touches both entry and cancel, the cancel wins (a conservative reading of "cancel if the low breaks"). |
| 7 | SL just below its low | Base SL = Candle 1 low exactly (the card's chart shows the stop at the low); variants add 0.05 or 0.1 x ATR below the low. |
| 8 | Target 2R | 2R from the fill price (R = fill - stop). 1R, 1.5R, 3R and partial 1R + runner 2R tested. |
| 9 | One trade per day, flat after exit | At most one order/trade per symbol per day; no new entry while a position or a pending order is live. |
| 10 | Hard horizon | Not in the card: positions that never hit stop/target/time stop are closed at the last bar of the next trading day (backstop). |
| 11 | Card result | The reel card shows no backtest numbers; nothing is claimed from the video. |

### Headline

- **Plain, best symbol on IS:** DAXEUR — IS 1.24% (40 trades, valid=True), OOS 12.50% (17 trades, PF 3.88, DD 1.03%), gate **WEAK**. Plain gate labels across the 11 symbols: FAIL_IS 2, FAIL_PROP 7, FAIL_PROP_OOS 1, WEAK 1.
- **Plain, pooled 11 symbols:** OOS at 1% risk 35.34% net, 161 trades, PF 1.530, WR 52.8%, max DD 8.31%, worst day 2.73%; at 0.05% risk 1.57% net, DD 0.42%, worst day 0.14%. IS at 1%: -10.52% (281 trades). Full 5 years at 1%: 21.10% (442 trades); at 0.05%: 1.09%.
- **Variants:** 0 of 396 filter rows pass the full improvement bar with a real OOS change (0 bar passes in total), on 0 of 11 symbols (none). The IS-chosen best filter passes on 0 of 11 symbols; the IS-chosen variant of each family passes on 0 of 176 symbol-family pairs. Short mirror: OOS net positive on 4 of 11 symbols.
- **Verdict:** base rule is positive on 8 of 11 symbols OOS and pooled OOS after costs is 35.34% at 1% risk (1.57% at 0.05%), but the same rule is negative in IS (-10.52% at 1%, PF 0.92, DD 18.07%, prop fail). The setup is rare, so the 30-trade gate fails on 10 of 11 plain symbols and no variant passes the improvement bar. The positive OOS is regime-dependent (2024H2-2025 trend pullbacks), not a stable edge.

## 1. Plain rule: 11 symbols

### Plain results (1% risk; 0.05% columns scaled from the same trades)

| Symbol | IS tr | IS net % | IS PF | IS WR % | IS DD % | IS worst day % | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS worst day % | 0.05% OOS net % | 0.05% OOS DD % | WF fixed | Stability % | MC P12 | Lev avg / max | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| NDXUSD | 39 | 0.70% | 1.039 | 46.2 | 6.58% | 1.29% | 23 | -2.65% | 0.758 | 43.5 | 5.04% | 1.03% | -0.13% | 0.26% | 1/4 | 0.0 | 0.018 | 1.19 / 4.3 | FAIL_PROP_OOS |
| DJIUSD | 34 | -7.64% | 0.524 | 38.2 | 7.98% | 1.15% | 18 | 0.22% | 1.029 | 55.6 | 2.20% | 1.07% | 0.02% | 0.11% | 0/4 | 0.0 | 0.002 | 1.35 / 2.0 | FAIL_IS |
| SPXUSD | 50 | -6.12% | 0.758 | 46.0 | 10.76% | 1.16% | 16 | 0.84% | 1.124 | 43.8 | 3.13% | 1.05% | 0.05% | 0.16% | 1/4 | 25.0 | 0.000 | 1.68 / 4.4 | FAIL_IS |
| DAXEUR | 40 | 1.24% | 1.069 | 42.5 | 4.26% | 1.04% | 17 | 12.50% | 3.880 | 76.5 | 1.03% | 1.03% | 0.60% | 0.05% | 4/4 | 100.0 | 0.000 | 1.42 / 4.2 | WEAK |
| EURUSD | 15 | -5.43% | 0.306 | 46.7 | 5.77% | 1.09% | 21 | 6.65% | 2.435 | 52.4 | 2.41% | 1.04% | 0.33% | 0.12% | 1/4 | 100.0 | 0.000 | 2.11 / 3.9 | FAIL_PROP |
| XAUUSD | 20 | 10.11% | 2.603 | 65.0 | 2.33% | 1.10% | 27 | 2.21% | 1.191 | 44.4 | 5.64% | 1.07% | 0.12% | 0.29% | 4/4 | 50.0 | 0.006 | 1.00 / 2.0 | FAIL_PROP |
| XAGUSD | 21 | 9.59% | 2.459 | 66.7 | 3.49% | 1.10% | 21 | 11.24% | 2.490 | 57.1 | 5.09% | 1.09% | 0.54% | 0.26% | 4/4 | 100.0 | 0.000 | 0.58 / 0.9 | FAIL_PROP |
| BRNUSD | 20 | -0.98% | 0.887 | 50.0 | 3.21% | 1.06% | 1 | -0.78% | 0.000 | 0.0 | 0.78% | 0.78% | -0.04% | 0.04% | 2/4 | 0.0 | 0.000 | 0.37 / 0.4 | FAIL_PROP |
| ETHUSD | 17 | -6.72% | 0.458 | 23.5 | 9.97% | 1.04% | 9 | 1.40% | 1.404 | 55.6 | 2.48% | 1.03% | 0.07% | 0.12% | 0/4 | 75.0 | 0.000 | 0.29 / 0.5 | FAIL_PROP |
| LTCUSD | 21 | -6.74% | 0.470 | 28.6 | 8.56% | 1.04% | 6 | 2.31% | 3.273 | 83.3 | 1.01% | 1.01% | 0.12% | 0.05% | 0/4 | 100.0 | 0.000 | 0.27 / 0.3 | FAIL_PROP |
| DSHUSD | 4 | 2.97% | 3.910 | 75.0 | 1.00% | 1.00% | 2 | -2.05% | 0.000 | 0.0 | 2.05% | 1.03% | -0.10% | 0.10% | 1/4 | 0.0 | 0.000 | 0.21 / 0.2 | FAIL_PROP |

### Pooled 11 symbols at 1% and 0.05% risk

| Scope | Window | Risk % | Trades | Net % | PF | WR % | Max DD % | Worst day % | Worst month % | Losing months | MC P12 | Prop pass |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| base | IS | 1.0 | 281 | -10.52% | 0.921 | 45.6 | 18.07% | 3.37% | -6.99% | 20 | 0.932 | False |
| base | IS | 0.05 | 281 | -0.48% | 0.928 | 45.6 | 0.95% | 0.17% | -0.36% | 20 | 0.932 | False |
| base | OOS | 1.0 | 161 | 35.34% | 1.530 | 52.8 | 8.31% | 2.73% | -2.84% | 6 | 0.082 | True |
| base | OOS | 0.05 | 161 | 1.57% | 1.521 | 52.8 | 0.42% | 0.14% | -0.14% | 6 | 0.082 | True |
| base | FULL | 1.0 | 442 | 21.10% | 1.109 | 48.2 | 18.84% | 3.37% | -6.99% | 26 | 0.866 | False |
| base | FULL | 0.05 | 442 | 1.09% | 1.112 | 48.2 | 0.98% | 0.17% | -0.36% | 26 | 0.866 | True |
| best_on_is | IS | 1.0 | 347 | 10.47% | 1.069 | 48.4 | 15.04% | 3.07% | -4.74% | 20 | 0.739 | False |
| best_on_is | IS | 0.05 | 347 | 0.58% | 1.085 | 48.4 | 0.79% | 0.16% | -0.24% | 20 | 0.739 | True |
| best_on_is | OOS | 1.0 | 189 | 29.16% | 1.455 | 53.4 | 12.91% | 3.05% | -4.10% | 7 | 0.098 | False |
| best_on_is | OOS | 0.05 | 189 | 1.33% | 1.441 | 53.4 | 0.68% | 0.15% | -0.21% | 7 | 0.098 | True |
| best_on_is | FULL | 1.0 | 536 | 42.69% | 1.192 | 50.2 | 15.04% | 3.07% | -4.74% | 27 | 0.723 | False |
| best_on_is | FULL | 0.05 | 536 | 1.92% | 1.194 | 50.2 | 0.79% | 0.16% | -0.24% | 27 | 0.723 | True |

### Gate labels of the plain rule

| Gate | Count | Symbols |
|---|---:|---|
| FAIL_IS | 2 | DJIUSD, SPXUSD |
| FAIL_PROP | 7 | EURUSD, XAUUSD, XAGUSD, BRNUSD, ETHUSD, LTCUSD, DSHUSD |
| FAIL_PROP_OOS | 1 | NDXUSD |
| WEAK | 1 | DAXEUR |

## 2. Variants: filter families

### Filter families (IS-selected variant per symbol, aggregated over the 11 symbols)

| Family | Variants | IS-chosen real passes (of 11 symbols) | Selected OOS net >= base | Variant rows | Rows OOS > 0 | Rows real pass | Rows OOS net >= base | Mean selected OOS delta pp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| atr_mode | 2 | 0 | 3 | 22 | 16 | 0 | 14 | -0.33 |
| ema_stack | 2 | 0 | 4 | 22 | 12 | 0 | 11 | -0.19 |
| body_size | 4 | 0 | 10 | 44 | 19 | 0 | 25 | -0.31 |
| pullback_depth | 2 | 0 | 8 | 22 | 11 | 0 | 11 | -0.25 |
| entry_distance | 3 | 0 | 7 | 33 | 19 | 0 | 16 | -0.48 |
| follow_through | 1 | 0 | 9 | 11 | 8 | 0 | 9 | -0.05 |
| buffer | 3 | 0 | 8 | 33 | 23 | 0 | 18 | -0.14 |
| expiry | 3 | 0 | 9 | 33 | 19 | 0 | 16 | +0.10 |
| target | 4 | 0 | 5 | 44 | 22 | 0 | 14 | -0.66 |
| stop_buffer | 2 | 0 | 2 | 22 | 15 | 0 | 6 | -0.51 |
| breakeven | 1 | 0 | 5 | 11 | 7 | 0 | 5 | -0.51 |
| time_stop | 3 | 0 | 5 | 33 | 23 | 0 | 15 | -1.83 |
| day_of_week | 2 | 0 | 6 | 22 | 14 | 0 | 12 | -0.16 |
| gap_filter | 2 | 0 | 4 | 22 | 9 | 0 | 8 | -2.33 |
| crypto_weekend | 1 | 0 | 8 | 11 | 8 | 0 | 8 | -0.15 |
| short_mirror | 1 | 0 | 2 | 11 | 4 | 0 | 2 | -3.58 |

### Best variant chosen on IS per symbol

| Symbol | Best variant on IS | IS net % | OOS net % base -> chosen | OOS PF base -> chosen | Result | Fail reasons |
|---|---|---:|---:|---:|---|---|
| NDXUSD | `time_stop:time_stop_4h` | 5.00% | -2.65% -> 2.56% | 0.76 -> 1.75 | FAIL | TR |
| DJIUSD | `time_stop:time_stop_4h` | 0.04% | 0.22% -> 1.14% | 1.03 -> 1.28 | FAIL | TR,WF,STAB |
| SPXUSD | `ema_stack:stack_8_21_50` | 2.90% | 0.84% -> -1.43% | 1.12 -> 0.83 | FAIL | TR,NET,PF,DD,PROP,WF,STAB |
| DAXEUR | `buffer:buffer_0.1atr` | 4.11% | 12.50% -> 8.94% | 3.88 -> 3.81 | FAIL | TR,NET,PF |
| EURUSD | `short_mirror:short_stacked_dip` | 10.34% | 6.65% -> -2.95% | 2.43 -> 0.50 | FAIL | IS,TR,NET,PF,DD,WD,PROP,WF,STAB |
| XAUUSD | `atr_mode:atr_off` | 8.16% | 2.21% -> 3.66% | 1.19 -> 1.26 | FAIL | IS,DD |
| XAGUSD | `atr_mode:atr_off` | 10.50% | 11.24% -> 9.59% | 2.49 -> 2.05 | FAIL | IS,NET,PF,DD |
| BRNUSD | `atr_mode:atr_off` | -1.77% | -0.78% -> -1.31% | 0.00 -> 0.30 | FAIL | IS,TR,NET,DD,WD,PROP,WF,STAB |
| ETHUSD | `crypto_weekend:crypto_weekend_off` | -10.31% | 1.40% -> 0.51% | 1.40 -> 1.07 | FAIL | IS,TR,NET,PF,DD,WF,STAB |
| LTCUSD | `crypto_weekend:crypto_weekend_off` | -4.51% | 2.31% -> 2.22% | 3.27 -> 1.76 | FAIL | IS,TR,NET,PF,DD,WF,STAB |
| DSHUSD | `short_mirror:short_stacked_dip` | -11.51% | -2.05% -> 3.75% | 0.00 -> 8.46 | FAIL | IS,TR,WF,STAB |

### Variants that pass the full improvement bar on the holdout (real OOS change)

No row passes.

### All variants (aggregated over the 11 symbols)

| Family | Variant | Parameters | Symbols OOS > 0 | Symbols OOS net >= base | Real passes | Median OOS delta pp | Mean IS net % | Mean OOS net % |
|---|---|---|---:|---:|---:|---:|---:|---:|
| atr_mode | `atr_strict_lt` | `ATR14[t]<ATR14[t-1]` | 8/11 | 11/11 | 0 | 0.00 | -0.82 | 2.90 |
| atr_mode | `atr_off` | `ATR_filter=off` | 8/11 | 3/11 | 0 | -0.53 | -1.38 | 2.67 |
| ema_stack | `stack_5_13_50` | `EMA=5/13/50` | 6/11 | 6/11 | 0 | 0.00 | -0.76 | 2.67 |
| ema_stack | `stack_8_21_50` | `EMA=8/21/50` | 6/11 | 5/11 | 0 | -0.33 | -0.92 | 2.90 |
| body_size | `body_ge_0.3atr` | `abs(close-open)>=0.3xATR14` | 2/11 | 3/11 | 0 | -1.83 | -0.25 | -0.02 |
| body_size | `body_ge_0.5atr` | `abs(close-open)>=0.5xATR14` | 1/11 | 3/11 | 0 | -1.40 | 0.21 | -0.01 |
| body_size | `body_le_0.3atr` | `abs(close-open)<=0.3xATR14` | 8/11 | 9/11 | 0 | +0.44 | -0.53 | 2.90 |
| body_size | `body_le_0.5atr` | `abs(close-open)<=0.5xATR14` | 8/11 | 10/11 | 0 | 0.00 | -1.02 | 2.90 |
| pullback_depth | `low_above_ema50` | `C1_low>EMA50` | 8/11 | 8/11 | 0 | 0.00 | -1.16 | 2.65 |
| pullback_depth | `low_touches_ema50` | `C1_low<=EMA50` | 3/11 | 3/11 | 0 | -1.20 | 0.34 | 0.24 |
| entry_distance | `level_le_ema7_1atr` | `level-EMA7<=1.0xATR14` | 7/11 | 7/11 | 0 | 0.00 | -1.07 | 2.95 |
| entry_distance | `level_gt_ema7_1atr` | `level-EMA7>1.0xATR14` | 4/11 | 4/11 | 0 | -1.97 | 0.19 | -0.08 |
| entry_distance | `level_le_ema50_3atr` | `level-EMA50<=3.0xATR14` | 8/11 | 5/11 | 0 | -0.41 | -1.13 | 2.27 |
| follow_through | `prev_day_stacked` | `stack(day t-2)=true` | 8/11 | 9/11 | 0 | 0.00 | -0.75 | 2.85 |
| buffer | `buffer_0` | `level=C1_high` | 7/11 | 9/11 | 0 | +0.01 | -0.79 | 2.85 |
| buffer | `buffer_0.05atr` | `level=C1_high+0.05xATR14` | 8/11 | 4/11 | 0 | -0.12 | -1.12 | 2.55 |
| buffer | `buffer_0.1atr` | `level=C1_high+0.1xATR14` | 8/11 | 5/11 | 0 | -0.66 | -0.91 | 2.30 |
| expiry | `expiry_2h` | `expiry=01:00+2h` | 6/11 | 4/11 | 0 | -2.26 | -2.29 | 0.41 |
| expiry | `expiry_4h` | `expiry=01:00+4h` | 6/11 | 3/11 | 0 | -1.89 | -2.54 | 0.90 |
| expiry | `expiry_nextday` | `expiry=end_of_next_day` | 7/11 | 9/11 | 0 | 0.00 | -0.78 | 3.00 |
| target | `target_1R` | `target=1R` | 5/11 | 4/11 | 0 | -1.67 | -1.29 | 1.00 |
| target | `target_1.5R` | `target=1.5R` | 6/11 | 2/11 | 0 | -1.04 | -1.39 | 1.68 |
| target | `target_3R` | `target=3R` | 7/11 | 6/11 | 0 | 0.00 | -1.19 | 3.02 |
| target | `partial_1R_runner2R` | `partial@1R+runner@2R` | 4/11 | 2/11 | 0 | -2.43 | -3.79 | 0.09 |
| stop_buffer | `stop_low_minus_0.05atr` | `SL=C1_low-0.05xATR14` | 8/11 | 3/11 | 0 | -0.12 | -1.10 | 2.58 |
| stop_buffer | `stop_low_minus_0.1atr` | `SL=C1_low-0.1xATR14` | 7/11 | 3/11 | 0 | -0.25 | -1.09 | 2.44 |
| breakeven | `be_after_1R` | `stop->entry@+1R` | 7/11 | 5/11 | 0 | -0.36 | -0.48 | 2.39 |
| time_stop | `time_stop_4h` | `exit=entry+4h` | 7/11 | 5/11 | 0 | -2.06 | 0.99 | 0.51 |
| time_stop | `time_stop_8h` | `exit=entry+8h` | 9/11 | 5/11 | 0 | -0.00 | 0.04 | 1.14 |
| time_stop | `time_stop_12h` | `exit=entry+12h` | 7/11 | 5/11 | 0 | -2.47 | -0.62 | 1.33 |
| day_of_week | `skip_monday` | `skip_dow=Mon` | 8/11 | 7/11 | 0 | 0.00 | 0.68 | 3.28 |
| day_of_week | `skip_friday` | `skip_dow=Fri` | 6/11 | 5/11 | 0 | -1.03 | -2.17 | 1.74 |
| gap_filter | `gap_gt_0.1atr` | `abs(open_C1-close_C2)>0.1xATR14` | 6/11 | 4/11 | 0 | -0.31 | 0.27 | 0.57 |
| gap_filter | `gap_down_0.1atr` | `open_C1-close_C2<-0.1xATR14` | 3/11 | 4/11 | 0 | -0.31 | -0.14 | 0.35 |
| crypto_weekend | `crypto_weekend_off` | `crypto_weekend=off` | 8/11 | 8/11 | 0 | 0.00 | -0.91 | 2.75 |
| short_mirror | `short_stacked_dip` | `side=short;stacked_down;bullish_C1;2R` | 4/11 | 2/11 | 0 | -2.03 | -0.09 | -0.68 |

## 3. Final table and verdict

| Version | Symbol / pool | IS tr | IS net % | OOS tr | OOS net % | PF (IS / OOS) | WR % (IS / OOS) | Max DD % (IS / OOS) | Worst day % (IS / OOS) | MC P12 | Gate / pooled prop | 0.05% OOS net % / DD % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| Plain | DAXEUR (best on IS) | 40 | 1.24% | 17 | 12.50% | 1.07 / 3.88 | 42.5 / 76.5 | 4.26% / 1.03% | 1.04% / 1.03% | 0.000 | WEAK | 0.60% / 0.05% |
| Plain | pooled 11 | 281 | -10.52% | 161 | 35.34% | 0.92 / 1.53 | 45.6 / 52.8 | 18.07% / 8.31% | 3.37% / 2.73% | 0.082 | prop pass | 1.57% / 0.42% |
| Best variant on IS | pooled 11 | 347 | 10.47% | 189 | 29.16% | 1.07 / 1.46 | 48.4 / 53.4 | 15.04% / 12.91% | 3.07% / 3.05% | 0.098 | prop fail | 1.33% / 0.68% |
| Short mirror (variant) | mean of 11 symbols | - | -0.09% | - | -0.68% | - | - | - | - | - | 4/11 symbols OOS positive; no single pooled curve | - |

### Plain verdict on edge after costs

- **Plain rule on the 11 symbols:** OOS is positive on 8 of 11 symbols and negative on 3; IS is positive and prop-valid on 2 of 11. Pooled OOS after costs: 35.34% at 1% risk (161 trades, PF 1.530, WR 52.8%, max DD 8.31%, worst day 2.73%), 1.57% at 0.05% risk (DD 0.42%, worst day 0.14%).
- **Does it pass the prop gates?** Pooled OOS at 1% risk: prop pass (worst day 2.73%, max DD 8.31%). Plain gate labels: FAIL_IS 2, FAIL_PROP 7, FAIL_PROP_OOS 1, WEAK 1.
- **Variants that survive OOS:** none. No variant passes the full improvement bar with a real OOS change on any symbol.
- **Is the IS selection trustworthy?** The IS-chosen best filter passes on 0 of 11 symbols; the IS-chosen variant of each family passes on 0 of 176 symbol-family pairs. 
- **Why almost nothing passes the bar:** the setup is rare. The base fires about 281 times in 3.5 years of IS and 161 times in 18 months of OOS across all 11 symbols together, i.e. roughly 1-4 trades per symbol per year. Of 396 variant rows, 392 have fewer than 30 OOS trades, 297 have fewer than 30 IS trades and only 95 are IS prop-valid (IS trades >= 30, IS DD < 12%, IS worst day < 5%, no 5% day). The trade-count gate alone blocks almost every variant on every symbol.
- **IS vs OOS:** pooled IS at 1% risk is -10.52% (281 trades, PF 0.92, WR 45.6%, DD 18.07%, worst day 3.37% -> prop fail), pooled OOS is 35.34% (161 trades, PF 1.53, WR 52.8%, DD 8.31%, worst day 2.73% -> prop pass at 1% and 0.05%). The positive OOS comes mainly from 2024H2-2025 trend-pullback regimes (DAXEUR OOS +12.50% on 17 trades, XAGUSD +11.24% on 21, EURUSD +6.65% on 21, XAUUSD +2.21% on 27); the same rule lost money in IS on 7 of 11 symbols. This is regime dependence, not a stable edge.
- **Short mirror:** OOS positive on 4 of 11 symbols, mean IS net -0.09% and mean OOS net -0.68% (see variants table).
- **Which variants look least bad (mean over 11 symbols, OOS):** `skip_monday` 3.28% (8/11 positive, median delta 0.00 pp); `target_3R` 3.02% (7/11 positive, median delta 0.00 pp); `expiry_nextday` 3.00% (7/11 positive, median delta 0.00 pp); `level_le_ema7_1atr` 2.95% (7/11 positive, median delta 0.00 pp); `body_le_0.5atr` 2.90% (8/11 positive, median delta 0.00 pp). Worst: `short_stacked_dip` -0.68%; `level_gt_ema7_1atr` -0.08%; `body_ge_0.3atr` -0.02%.

### Limitations

- 1-minute bid data only: stop/target/cancel checks use 1-minute highs/lows; the order of events inside one minute is unknown (cancel wins over fill, stop wins over target).
- Ticks on the buy stop and stops at the exact low can fill on a 1-minute wick that would not have been tradeable in reality; the 1-tick buffer is only a small protection.
- Non-crypto daily bars are the trading days present in the data; "next day" means the next trading day, so a Friday entry's horizon can be Monday's close.
- Crypto weekend rule removes Friday setups and closes positions at Friday end; the variant "crypto_weekend_off" shows the difference.
- The card has no backtest numbers; no win rate or PF from the reel is claimed.

## 4. Files and reproduce

- `results/hooper_stacked_dip/plain_per_symbol.csv` — 11 plain rows with all IS/OOS numbers, 0.05% scaled numbers, WF, stability, MC, gate, leverage.
- `results/hooper_stacked_dip/filter_matrix.csv` — every row: 11 plain + 396 filter rows (strategy, symbol, family, variant, params, rule, IS and OOS metrics, 0.05% columns, leverage, fold nets/trades, WF fixed, stability, MC P12, gate, improvement pass, fail reasons, blocked trades, base columns and deltas).
- `results/hooper_stacked_dip/selected.csv` — per symbol: base, best-on-IS variant, best passing variant. `folds.csv` — 4 fold windows for those rows plus the in-fold re-selection count.
- `results/hooper_stacked_dip/family_summary.csv` — per family: IS-chosen pass counts, row-level pass counts, positive counts, mean selected OOS delta.
- `results/hooper_stacked_dip/variants.csv` — every variant: rule, params, symbols OOS positive / >= base, real passes, median/mean OOS delta, mean IS/OOS net.
- `results/hooper_stacked_dip/pooled.csv` — pooled 1% and 0.05% curves for base / best-on-IS / best-passing, IS, OOS and full period, with MC P12 and prop pass.
- State: `results/hooper_stacked_dip/_state/state_stacked_dip_<symbol>.json` per symbol (complete flag, rows, selected, trade cache), `stacked_dip_DONE.json` and `_ALL_DONE.json`; `run.log`. A stopped run resumes from the state files.
- Code: `python/hooper_stacked_dip/engine.py` (daily context, signal, 1m simulation, metric simulation), `study.py` (variants, evaluation, gates, assembly; `--workers`, `--force`, `--assemble-only`, `--symbol`), `make_report.py`. Reproduce: `PYTHONPATH=python python3 python/hooper_stacked_dip/study.py --workers 4` then `PYTHONPATH=python python3 python/hooper_stacked_dip/make_report.py`.

## 5. خلاصهٔ فارسی

- **کاری که شد:** استراتژی کارت اینستاگرام hooper.algo.fxx (۱۳ اکتبر ۲۰۲۶) به کد تبدیل شد و روی همان ۱۱ نماد و ۵ سال (۲۰۲۱-۰۱-۰۱ تا ۲۰۲۵-۱۲-۳۰) با دادهٔ ۱ دقیقه‌ای بید، همان هزینه‌ها، همان تقسیم IS/OOS و همان گیت‌های گزارش‌های قبلی بک‌تست شد: قواعد روزانه از کندل‌های روزانهٔ ساخته‌شده از دادهٔ ۱ دقیقه‌ای (مرز ۰۰:۰۰ UTC) گرفته می‌شود و ورود/خروج روی کندل‌های ۱ دقیقه‌ای شبیه‌سازی شد. ۳۶ نسخه فیلتر/تغییر تست شد (۱۱ ردیف پایه + ۳۹۶ ردیف فیلتر = ۴۰۷ ردیف در ماتریس). یک بار ساده و یک بار با فیلترها، انتخاب فیلتر فقط روی IS.
- **قواعد پایه:** استک روزانه EMA۳ > EMA۷ > EMA۵۰ (با احتساب کلوز کندل ۱)، ATR استاندارد وایلدر ۱۴ روزه «تخت یا نزولی» (ATR[t] <= ATR[t-۱])، کندل ۱ نزولی (کلوز < اوپن)، سفارش خرید استاپ در ۰۱:۰۰ UTC یک تیک/پوینت بالای سقف کندل ۱، حد ضرر روی کف کندل ۱، تارگت ۲R، ابطال اگر قیمت قبل از پر شدن به کف کندل ۱ برسد، انقضای سفارش تا پایان روز؛ فقط لانگ، حداکثر یک معامله در روز، بدون هرم‌سازی؛ کریپتو جمعه تا یکشنبه فلت.
- **نتیجهٔ ساده (بدون فیلتر):** استخر ۱۱ نماد در OOS با ریسک ۱٪ بازده ۳۵٫۳۴% با ۱۶۱ معامله، PF ۱٫۵۳، وین‌ریت ۵۲٫۸%، حداکثر افت ۸٫۳۱%، بدترین روز ۲٫۷۳% (گیت پراپ: قبول); با ریسک ۰٫۰۵٪ بازده ۱٫۵۷% و افت ۰٫۴۲%. در IS با ریسک ۱٪: -۱۰٫۵۲% با ۲۸۱ معامله. در ۵ سال کامل: ۲۱٫۱۰% (ریسک ۱٪) و ۱٫۰۹% (ریسک ۰٫۰۵٪).
- **برچسب گیت نمادهای ساده:** FAIL_IS ۲ نماد، FAIL_PROP ۷ نماد، FAIL_PROP_OOS ۱ نماد، WEAK ۱ نماد. بهترین نماد ساده روی IS: DAXEUR با IS ۱٫۲۴% و OOS ۱۲٫۵۰% (۱۷ معامله) و برچسب WEAK. در OOS ساده روی ۸ نماد از ۱۱ نماد مثبت است.
- **فیلترها:** از ۳۹۶ ردیف فیلتر، ۰ ردیف با تغییر واقعی OOS نوار بهبود کامل را رد کرد (۰ قبولی نوار) روی ۰ نماد (هیچ). بهترین فیلتر انتخابی IS روی ۰ از ۱۱ نماد جواب داد و نسخهٔ انتخابی IS هر خانواده روی ۰ جفت از ۱۷۶ جفت (نماد × خانواده) جواب داد.
- **آینهٔ شورت:** در OOS روی ۴ نماد از ۱۱ نماد مثبت است (میانگین بازده OOS -۰٫۶۸%).
- **حکم صریح:** نسخهٔ ساده در استخر ۱۱ نماد در OOS ۳۵٫۳۴% (ریسک ۱٪) و ۱٫۵۷% (ریسک ۰٫۰۵٪) است؛ لبهٔ کوچکی بعد از هزینه وجود دارد ولی پایدار و قابل اتکا نیست و گیت‌های پراپ را روی نمادها رد نمی‌کند. برای فاز ۲ (اجرای روش‌های ریپوهای انویدیا) این نتیجه به‌عنوان ورودی ذخیره شده است.

## Appendix A. Every variant on every symbol: IS net % (1% risk)

| Variant | NDXUSD | DJIUSD | SPXUSD | DAXEUR | EURUSD | XAUUSD | XAGUSD | BRNUSD | ETHUSD | LTCUSD | DSHUSD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `atr_mode:atr_strict_lt` | 0.7 | -7.6 | -6.1 | 1.2 | -5.4 | 10.1 | 9.6 | -1.0 | -6.7 | -6.7 | 3.0 |
| `atr_mode:atr_off` | 1.4 | -7.7 | -6.1 | 1.6 | -5.6 | 8.2 | 10.5 | -1.8 | -7.8 | -4.7 | -3.2 |
| `ema_stack:stack_5_13_50` | 0.3 | -9.6 | 1.2 | -3.1 | -5.9 | 13.4 | 9.8 | -0.7 | -7.7 | -8.1 | 1.9 |
| `ema_stack:stack_8_21_50` | 0.0 | -11.1 | 2.9 | -2.5 | -8.2 | 16.3 | 6.6 | 0.2 | -6.9 | -8.5 | 1.0 |
| `body_size:body_ge_0.3atr` | 1.0 | -0.3 | 3.8 | -1.2 | -0.5 | 2.7 | -3.5 | 0.5 | -4.2 | -1.0 | 0.0 |
| `body_size:body_ge_0.5atr` | 0.2 | 0.2 | 1.3 | 0.0 | 0.9 | 0.6 | 0.0 | 0.0 | -1.0 | 0.2 | 0.0 |
| `body_size:body_le_0.3atr` | -0.3 | -7.4 | -9.6 | 2.5 | -5.0 | 7.2 | 13.6 | -1.5 | -2.6 | -5.8 | 3.0 |
| `body_size:body_le_0.5atr` | 0.5 | -7.8 | -7.3 | 1.2 | -6.3 | 9.4 | 9.6 | -1.0 | -5.8 | -6.9 | 3.0 |
| `pullback_depth:low_above_ema50` | -2.6 | -7.6 | -6.1 | -0.4 | -5.4 | 8.9 | 10.8 | -0.7 | -5.8 | -6.8 | 3.0 |
| `pullback_depth:low_touches_ema50` | 3.4 | 0.0 | 0.0 | 1.6 | 0.0 | 1.1 | -1.1 | -0.3 | -1.0 | 0.0 | 0.0 |
| `entry_distance:level_le_ema7_1atr` | 3.2 | -4.6 | -6.4 | -1.7 | -4.8 | 4.1 | 4.7 | -0.2 | -4.8 | -4.3 | 3.0 |
| `entry_distance:level_gt_ema7_1atr` | -2.4 | -3.2 | 0.3 | 3.0 | -0.7 | 5.8 | 4.7 | -0.8 | -2.0 | -2.6 | 0.0 |
| `entry_distance:level_le_ema50_3atr` | -1.6 | -4.9 | -4.6 | -0.2 | -1.8 | 2.1 | 5.4 | -0.4 | -3.7 | -5.7 | 3.0 |
| `follow_through:prev_day_stacked` | 0.4 | -7.6 | -3.8 | -0.1 | -5.4 | 10.1 | 8.8 | 0.1 | -6.8 | -6.7 | 3.0 |
| `buffer:buffer_0` | 0.9 | -7.6 | -4.3 | 0.5 | -5.4 | 10.1 | 8.5 | -0.9 | -6.7 | -6.7 | 3.0 |
| `buffer:buffer_0.05atr` | 3.7 | -5.2 | -6.8 | 4.1 | -6.0 | 8.6 | 6.1 | -2.4 | -7.2 | -7.2 | -0.1 |
| `buffer:buffer_0.1atr` | 3.6 | -4.9 | -7.6 | 4.1 | -3.4 | 4.1 | 5.7 | -1.3 | -2.7 | -7.5 | -0.2 |
| `expiry:expiry_2h` | -2.1 | -5.1 | -2.3 | -4.0 | -2.1 | 0.6 | -0.7 | -2.1 | -3.0 | -5.2 | 0.9 |
| `expiry:expiry_4h` | -2.1 | -5.1 | -2.3 | -3.2 | -3.7 | 0.6 | -0.7 | -2.1 | -4.0 | -6.2 | 0.9 |
| `expiry:expiry_nextday` | 3.5 | -8.5 | -5.7 | 0.9 | -3.9 | 6.2 | 9.3 | 0.1 | -6.7 | -6.7 | 3.0 |
| `target:target_1R` | 2.1 | -6.8 | -6.5 | -4.5 | -3.8 | 7.0 | 6.7 | -0.3 | -6.4 | -2.9 | 0.9 |
| `target:target_1.5R` | 2.4 | -6.2 | -7.1 | -1.1 | -5.4 | 8.1 | 7.6 | -0.6 | -7.3 | -7.6 | 2.0 |
| `target:target_3R` | 1.7 | -6.8 | -9.3 | 3.2 | -5.4 | 7.9 | 8.9 | -1.8 | -6.3 | -4.9 | -0.3 |
| `target:partial_1R_runner2R` | -2.6 | -9.9 | -9.8 | -3.5 | -6.1 | 3.4 | 4.4 | -3.2 | -8.4 | -8.0 | 1.9 |
| `stop_buffer:stop_low_minus_0.05atr` | 0.7 | -2.7 | -8.1 | 1.3 | -5.5 | 10.3 | 7.1 | -1.9 | -6.5 | -6.8 | -0.1 |
| `stop_buffer:stop_low_minus_0.1atr` | 0.6 | -1.8 | -6.8 | 3.6 | -4.9 | 6.5 | 6.4 | -2.1 | -6.7 | -6.8 | -0.0 |
| `breakeven:be_after_1R` | 2.7 | -7.7 | -4.2 | 1.2 | -5.8 | 10.5 | 9.8 | -0.4 | -6.9 | -7.6 | 3.0 |
| `time_stop:time_stop_4h` | 5.0 | 0.0 | 0.2 | 2.1 | -0.6 | 1.9 | -0.3 | 0.4 | -2.7 | 2.0 | 2.9 |
| `time_stop:time_stop_8h` | 2.1 | -4.2 | -7.4 | 3.4 | -3.4 | 4.9 | 3.2 | 1.2 | -3.2 | 0.6 | 3.0 |
| `time_stop:time_stop_12h` | 0.6 | -6.6 | -8.6 | 0.7 | -4.5 | 6.3 | 5.5 | 2.1 | -4.1 | -1.0 | 2.7 |
| `day_of_week:skip_monday` | 1.4 | -4.5 | -3.0 | -1.9 | -1.8 | 12.3 | 10.8 | 1.4 | -2.6 | -4.7 | 0.0 |
| `day_of_week:skip_friday` | -3.9 | -10.4 | -4.9 | 1.4 | -5.4 | 5.8 | 7.0 | -2.9 | -6.7 | -6.7 | 3.0 |
| `gap_filter:gap_gt_0.1atr` | 0.9 | -1.4 | -0.4 | -3.1 | 1.3 | 0.0 | 1.6 | 2.1 | 0.0 | 0.0 | 2.0 |
| `gap_filter:gap_down_0.1atr` | 0.0 | -1.1 | -1.0 | -2.0 | 0.4 | 0.0 | 0.3 | 2.0 | 0.0 | 0.0 | 0.0 |
| `crypto_weekend:crypto_weekend_off` | 0.7 | -7.6 | -6.1 | 1.2 | -5.4 | 10.1 | 9.6 | -1.0 | -10.3 | -4.5 | 3.3 |
| `short_mirror:short_stacked_dip` | 2.6 | -1.8 | 0.2 | -2.9 | 10.3 | 1.0 | -0.4 | -0.4 | -0.2 | 1.9 | -11.5 |

## Appendix B. Every variant on every symbol: OOS net % (1% risk; `*` = passes the full improvement bar with a real OOS change)

| Variant | NDXUSD | DJIUSD | SPXUSD | DAXEUR | EURUSD | XAUUSD | XAGUSD | BRNUSD | ETHUSD | LTCUSD | DSHUSD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `atr_mode:atr_strict_lt` | -2.6 | 0.2 | 0.8 | 12.5 | 6.7 | 2.2 | 11.2 | -0.8 | 1.4 | 2.3 | -2.0 |
| `atr_mode:atr_off` | -2.9 | 1.3 | 0.4 | 11.6 | 5.8 | 3.7 | 9.6 | -1.3 | 0.9 | 4.0 | -3.6 |
| `ema_stack:stack_5_13_50` | -2.6 | -1.7 | -1.4 | 8.9 | 8.3 | 2.4 | 15.0 | -0.8 | 3.4 | 2.0 | -4.1 |
| `ema_stack:stack_8_21_50` | -2.4 | -2.3 | -1.4 | 10.3 | 6.3 | 4.8 | 16.2 | -2.1 | 3.4 | 3.3 | -4.1 |
| `body_size:body_ge_0.3atr` | -0.9 | -0.8 | 0.0 | 4.3 | 2.1 | -2.8 | -1.0 | -0.8 | -0.4 | 0.0 | 0.0 |
| `body_size:body_ge_0.5atr` | 0.0 | 0.0 | 0.0 | 1.1 | -0.4 | 0.0 | 0.0 | -0.8 | 0.0 | 0.0 | 0.0 |
| `body_size:body_le_0.3atr` | -1.8 | 1.1 | 0.8 | 7.8 | 4.4 | 5.1 | 12.4 | 0.0 | 1.8 | 2.3 | -2.0 |
| `body_size:body_le_0.5atr` | -2.6 | 0.2 | 0.8 | 11.3 | 7.1 | 2.2 | 11.2 | 0.0 | 1.4 | 2.3 | -2.0 |
| `pullback_depth:low_above_ema50` | -2.6 | 0.2 | 0.9 | 10.8 | 6.8 | 1.2 | 11.2 | -0.8 | 1.4 | 2.0 | -2.0 |
| `pullback_depth:low_touches_ema50` | 0.0 | 0.0 | -0.1 | 1.5 | -0.1 | 1.0 | 0.0 | 0.0 | 0.0 | 0.3 | 0.0 |
| `entry_distance:level_le_ema7_1atr` | -0.6 | 2.4 | 2.0 | 12.0 | 7.0 | 1.9 | 7.3 | -0.8 | -0.1 | 2.3 | -1.0 |
| `entry_distance:level_gt_ema7_1atr` | -2.1 | -2.2 | -1.1 | 0.4 | -0.4 | 0.3 | 3.7 | 0.0 | 1.5 | 0.0 | -1.0 |
| `entry_distance:level_le_ema50_3atr` | -3.1 | 2.6 | 0.2 | 10.6 | 5.8 | 7.4 | 1.4 | -0.8 | 0.4 | 2.3 | -2.0 |
| `follow_through:prev_day_stacked` | -2.6 | 0.2 | 0.8 | 12.5 | 6.1 | 2.2 | 11.2 | -0.8 | 1.4 | 2.3 | -2.0 |
| `buffer:buffer_0` | -2.6 | 0.2 | -0.1 | 12.6 | 6.7 | 2.2 | 11.3 | -0.8 | 1.4 | 2.4 | -2.0 |
| `buffer:buffer_0.05atr` | -1.3 | 1.6 | 1.5 | 9.1 | 6.5 | 0.6 | 10.3 | -0.8 | 1.0 | 1.5 | -2.0 |
| `buffer:buffer_0.1atr` | 0.1 | 2.0 | 1.5 | 8.9 | 3.6 | 0.2 | 10.4 | 0.0 | 0.7 | -0.2 | -2.0 |
| `expiry:expiry_2h` | 1.0 | -2.0 | 1.7 | 1.0 | -1.8 | -0.9 | 6.2 | 0.0 | 1.4 | 0.0 | -2.0 |
| `expiry:expiry_4h` | 3.0 | -2.0 | 0.7 | 4.5 | -1.3 | -0.9 | 6.2 | 0.0 | 1.4 | 0.4 | -2.0 |
| `expiry:expiry_nextday` | -2.4 | 0.3 | -1.2 | 13.0 | 6.7 | 4.9 | 10.9 | -0.8 | 1.4 | 2.3 | -2.0 |
| `target:target_1R` | -1.1 | -1.8 | -0.8 | 6.8 | 4.3 | -0.1 | 3.1 | -0.8 | 0.4 | 3.0 | -2.0 |
| `target:target_1.5R` | -3.9 | -1.2 | -0.2 | 10.4 | 6.1 | 0.3 | 7.2 | -0.8 | 0.9 | 1.8 | -2.0 |
| `target:target_3R` | -1.5 | -0.1 | 2.6 | 13.1 | 6.6 | 0.7 | 11.0 | -0.8 | 1.7 | 1.9 | -2.0 |
| `target:partial_1R_runner2R` | -5.1 | -2.3 | -1.3 | 5.4 | 3.6 | -1.0 | 3.4 | -0.8 | -0.3 | 1.5 | -2.0 |
| `stop_buffer:stop_low_minus_0.05atr` | -2.8 | 0.1 | 1.8 | 10.8 | 6.5 | 0.8 | 10.6 | -0.7 | 1.3 | 2.2 | -2.0 |
| `stop_buffer:stop_low_minus_0.1atr` | -3.0 | -1.1 | 1.6 | 10.1 | 6.4 | 3.2 | 9.7 | -0.7 | 1.2 | 1.6 | -2.1 |
| `breakeven:be_after_1R` | -3.5 | -1.0 | 1.2 | 11.2 | 6.7 | 3.0 | 8.6 | -0.8 | 0.9 | 2.0 | -2.0 |
| `time_stop:time_stop_4h` | 2.6 | 1.1 | 2.1 | 0.8 | -0.2 | 0.2 | 0.6 | 0.0 | -1.0 | -0.7 | -0.0 |
| `time_stop:time_stop_8h` | 0.4 | 1.7 | 3.9 | 2.6 | 0.5 | 2.2 | 4.2 | 0.0 | -1.9 | -1.1 | 0.1 |
| `time_stop:time_stop_12h` | 2.9 | 2.0 | 4.0 | 3.0 | 1.5 | -0.3 | 5.4 | 0.0 | -2.5 | -0.8 | -0.6 |
| `day_of_week:skip_monday` | -2.5 | 3.3 | 0.8 | 12.0 | 4.7 | 1.4 | 12.5 | -0.8 | 2.4 | 2.3 | 0.0 |
| `day_of_week:skip_friday` | -3.7 | -3.1 | -1.1 | 9.2 | 5.0 | 3.2 | 7.9 | 0.0 | 1.4 | 2.3 | -2.0 |
| `gap_filter:gap_gt_0.1atr` | -0.3 | 0.2 | 1.2 | 0.0 | 0.5 | 1.9 | 2.8 | 0.0 | 0.0 | 0.0 | 0.0 |
| `gap_filter:gap_down_0.1atr` | 0.7 | 0.0 | 1.2 | 0.0 | 0.0 | 1.9 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| `crypto_weekend:crypto_weekend_off` | -2.6 | 0.2 | 0.8 | 12.5 | 6.7 | 2.2 | 11.2 | -0.8 | 0.5 | 2.2 | -2.7 |
| `short_mirror:short_stacked_dip` | -2.6 | 0.0 | -1.2 | 1.0 | -3.0 | -1.0 | 0.9 | -2.7 | 0.4 | -3.0 | 3.7 |

