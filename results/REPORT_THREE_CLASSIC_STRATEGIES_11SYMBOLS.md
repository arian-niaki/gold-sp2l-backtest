# Three Classic Strategies from the Screenshots: 11 Symbols, 5 Years, Plain and Filtered

**Phase 1 of Arian's request.** He sent three strategy screenshots and asked: backtest the three strategies exactly on the 11 symbols over 5 years, once plain (exact screenshot rules) and once with a set of filters (selected on IS only, every variant reported on the holdout). Same data, costs, splits and gates as the earlier studies. The screenshots are 2016-2026 tick-data backtests with their own numbers (win rate, profit factor); this report never claims those numbers and reports only what our 5 years of 1-minute bid data give.

## 0. Scope, data, assumptions and headline

- **Data:** Dukascopy 1-minute bid, 2021-01-01..2025-12-30, 11 symbols (NDXUSD, DJIUSD, SPXUSD, DAXEUR, EURUSD, XAUUSD, XAGUSD, BRNUSD, ETHUSD, LTCUSD, DSHUSD). UTC days starting 00:00 UTC.
- **Costs:** half spread per side, 4.20 USD/lot round trip commission on FX and metals (zero on indices, oil and crypto), swap 0.015% of notional per calendar day held.
- **Split:** IS 2021-01-01..2024-06-30, holdout 2024-07-01..2025-12-30. Trades are classified by exit day (when the P&L is booked). 4-fold walk-forward: 2022H2, 2023H1, 2023H2, 2024H1. Gates: ROBUST / PROMISING / WEAK with the repo definitions (IS prop-valid, OOS net > 0, OOS trades >= 30, OOS prop pass, WF >= 3/4, neighbour stability, Monte Carlo P12 <= 0.50).
- **Prop checks:** 5% daily loss from day-start balance, 12% total drawdown, worst day, max DD, worst month, losing months, crypto weekend flat.
- **Discipline:** every variant was fixed before the holdout was looked at. Per symbol and filter family the variant is chosen on IS only (same rule as the six-indicator study). OOS is evaluated once per variant and every variant is reported, passing or failing. The improvement bar is the same as the NY-box filter study: IS valid and IS net > 0; OOS net >= base; OOS PF >= base; OOS trades >= 30; OOS max DD <= base; OOS worst day <= base; OOS prop pass; WF >= 3/4; neighbour stability; MC P12 <= 0.50. `real improvement` = passes the full bar and changes at least one OOS outcome.
- **Rows:** 33 plain rows (3 strategies x 11 symbols) + 594 filter rows (54 variants x 11 symbols) = 627 rows in `results/three_classic_strategies/filter_matrix.csv`.

### Assumptions that change the screenshot rules

| # | Screenshot says | What this study does |
|---|---|---|
| 1 | Server time (01:00-06:00 / 09:05 / 18:00 / 22:55) | Broker server time is not in the data. The base takes **server time = UTC** (00:00 UTC day start). The 03:00-06:00 and 22:55 times are stated in UTC; the other server locations are tested as filter variants. |
| 2 | 15:55 New York | 15:55 **America/New_York with DST** (19:55 or 20:55 UTC). Signal and fill at the close of the 15:55 ET 1-minute bar, plus half spread. Days without a 15:55 ET bar are skipped (11 of 1,298 NDXUSD days). |
| 3 | Today's range (IBS) | Base: from 00:00 UTC to the 15:55 ET bar. Variants: range from 00:00 New York time and from the 09:30 ET cash open. |
| 4 | No stop, no target (IBS and Turnaround) | No stop and no target, as shown. Sizing cannot use a stop, so the risk unit is **1 x the previous completed day's daily ATR14**: units = $100 / ATR14(prev day), leverage capped at the symbol limit (100x indices/FX/metals/oil, 10x crypto). Realised R = PnL / $100, not clipped. Leverage (notional / $10,000) is reported for every strategy. |
| 5 | Range breakout stop = other side | Units = $100 / stop distance, the repo's standard 1% risk sizing. |
| 6 | Breakout fills | Buy stop at range high, sell stop at range low, first break fills. If a bar opens beyond the level, fill at the open. If both sides are touched in the same 1-minute bar, the side nearer the bar open fills. Stop is checked from the next bar; gaps beyond the stop fill at the open. |
| 7 | Out 18:00 / Sell Tuesday 22:55 | Close of the last 1-minute bar before 18:00 UTC / Tuesday 22:55 UTC. For symbols whose market is already closed at that time (US indices close before 22:55 UTC), this is the last bar of Tuesday's session. If Tuesday is not a trading day, the next trading day's close is used. |
| 8 | Monday from 09:05, first time under the 40-day average | 40-day SMA of the previous 40 completed daily closes (no look-ahead). Base fill: limit at the SMA when a Monday 1-minute bar trades below it (`touch`), filled at the SMA or the bar open if it gaps below. Variants: first 1-minute or 5-minute close below the SMA. Start = first bar at or after 09:05 UTC Monday. Monday must be a trading day. |
| 9 | Crypto weekend rule | Crypto is flat over the weekend: no entries on Friday, Saturday or Sunday, and any open IBS position is closed at the Friday 15:55 ET check. Range breakout is intraday; Turnaround Tuesday enters Monday and exits Tuesday, so the rule does not touch it. |
| 10 | Screenshot symbols | The screenshots show NDXUSD, USDJPY and DAXEUR. USDJPY is not one of the 11 symbols, so the identical range-breakout rules are run on the 11. NDXUSD and DAXEUR are included. |
| 11 | Screenshot results | Claimed win rates / profit factors (e.g. IBS 71% and PF 2.30, Range breakout +26.8% and PF 1.21, Turnaround 64% and PF 1.82) are 2016-2026 tick-data results. Our data is 5 years of 1-minute bid; the numbers differ and are reported as measured, not matched. |
| 12 | Stale zero-range windows | No artificial minimum-range filter was added. A window of flat 1-minute bars (e.g. NDXUSD 2025-11-28, 180 bars at one price in 06:00-09:00 UTC) gives a near-zero range and stop; with the 100x leverage cap that single trade is about -8R. |

### Headline

- **Plain versions (best symbol per strategy):** IBS on SPXUSD is WEAK (OOS 5.25% net, 27 trades, below the 30-trade gate); range breakout has no IS-valid symbol (all 11 FAIL_PROP); Turnaround on DSHUSD is the only plain row above WEAK (PROMISING, OOS 1.61%).
- **Plain versions (pooled over 11 symbols, OOS, 1% risk):** IBS 19.33% net, 283 trades, PF 1.21; range breakout -96.71% net, 4650 trades, PF 0.94; Turnaround 10.76% net, 393 trades, PF 1.09. At 0.05% risk: IBS 0.96%, range breakout -12.35%, Turnaround 0.57%.
- **Filters:** 11 of 594 filter rows pass the full improvement bar with a real OOS change (11 bar passes in total): IBS 7 rows on 2 symbols (DJIUSD, SPXUSD); range breakout 0 rows; Turnaround 4 rows on 2 symbols (DAXEUR, DSHUSD). The IS-chosen best filter passes in 0 of 33 symbols; the IS-chosen variant of each family passes in 4 of 275 symbol-family pairs.
- **Verdict:** Turnaround Tuesday has a small edge after costs on the US indices and crypto (positive on 8 of 11 symbols OOS, but tiny: median about +0.1% at 0.05% risk). IBS has a weak positive tilt on US indices (best plain symbol WEAK, pooled OOS positive but prop-fail at 1% because a no-stop multi-day hold gives a 15.5% worst day) and gives no gate-passing plain symbol. Range breakout has no edge on these 11 symbols in these 5 years: pooled OOS -96.71% and 11 of 11 symbols FAIL_PROP. No filter survives OOS for range breakout. Two IBS symbols and two Turnaround symbols reach ROBUST with a filter, but the IS-selected best filter failed OOS in all 33 symbols, so these are single-cell findings, not a rule to trust.

## 1. Strategy 1: Internal Bar Strength (screenshot 1, shown on Nasdaq 100)

| Item | Implementation |
|---|---|
| Rules as shown | "15:55 New York: where is price in today's range? 0 = the low, 1 = the high. Below 0.10: buy. Sell at a later 15:55 check above 0.5. No stop, no target." |
| IBS | (close - low of day) / (high of day - low of day), using today's range up to the 15:55 ET bar. Base day start 00:00 UTC. |
| Entry | Long at the close of the 15:55 ET bar when IBS < 0.10 and flat. |
| Exit | At any later day's 15:55 ET check when IBS > 0.50, at the close. Can be held over several days. Long only. No stop and no target. |
| Sizing | $100 risk budget / previous completed day's daily ATR14; leverage capped per symbol. |
| Crypto | Flat over the weekend: no Friday/Saturday/Sunday entries, and an open position is closed at the Friday 15:55 ET check. |

### Plain results, 11 symbols (1% risk; 0.05% columns scaled from the same trades)

| Symbol | IS tr | IS net % | IS PF | IS WR % | IS DD % | IS worst day % | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS worst day % | 0.05% OOS net % | 0.05% OOS DD % | WF fixed | Stability % | MC P12 | Lev avg / max | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| NDXUSD | 94 | 13.42% | 1.543 | 63.8 | 3.82% | 3.51% | 25 | 5.79% | 1.715 | 60.0 | 5.33% | 2.68% | 0.29% | 0.27% | 3/4 | 100.0 | 0.003 | 0.65 / 1.0 | WEAK |
| DJIUSD | 79 | 5.97% | 1.262 | 63.3 | 5.06% | 2.72% | 30 | 3.68% | 1.299 | 86.7 | 6.70% | 5.07% | 0.20% | 0.34% | 4/4 | 66.7 | 0.119 | 0.92 / 1.1 | FAIL_PROP_OOS |
| SPXUSD | 86 | 18.81% | 1.863 | 67.4 | 5.05% | 3.04% | 27 | 5.25% | 1.649 | 74.1 | 4.76% | 3.44% | 0.26% | 0.24% | 4/4 | 100.0 | 0.004 | 0.96 / 1.5 | WEAK |
| DAXEUR | 56 | -2.79% | 0.838 | 58.9 | 7.62% | 2.31% | 23 | -1.65% | 0.837 | 56.5 | 5.37% | 3.95% | -0.08% | 0.27% | 2/4 | 100.0 | 0.052 | 0.85 / 1.1 | FAIL_IS |
| EURUSD | 91 | -5.34% | 0.811 | 53.8 | 13.07% | 4.03% | 29 | 4.69% | 1.767 | 62.1 | 1.87% | 1.87% | 0.23% | 0.09% | 3/4 | 100.0 | 0.000 | 1.67 / 2.5 | FAIL_PROP |
| XAUUSD | 75 | -6.75% | 0.766 | 58.7 | 9.84% | 6.87% | 20 | 4.06% | 2.166 | 60.0 | 1.93% | 1.46% | 0.20% | 0.10% | 2/4 | 66.7 | 0.000 | 0.71 / 1.0 | FAIL_PROP |
| XAGUSD | 78 | -11.73% | 0.625 | 51.3 | 14.86% | 3.09% | 23 | -2.51% | 0.708 | 56.5 | 5.12% | 2.67% | -0.12% | 0.26% | 2/4 | 66.7 | 0.016 | 0.40 / 0.5 | FAIL_PROP |
| BRNUSD | 79 | 8.32% | 1.447 | 64.6 | 8.08% | 3.93% | 31 | -4.25% | 0.630 | 54.8 | 4.97% | 2.40% | -0.21% | 0.25% | 1/4 | 0.0 | 0.069 | 0.44 / 0.6 | FAIL_PROP_OOS |
| ETHUSD | 37 | -8.52% | 0.421 | 32.4 | 9.52% | 2.41% | 25 | -1.96% | 0.819 | 56.0 | 3.74% | 2.77% | -0.09% | 0.19% | 2/4 | 66.7 | 0.038 | 0.19 / 0.3 | FAIL_IS |
| LTCUSD | 35 | -4.64% | 0.611 | 57.1 | 7.78% | 2.45% | 23 | 3.52% | 1.534 | 69.6 | 4.29% | 4.29% | 0.18% | 0.21% | 3/4 | 100.0 | 0.015 | 0.16 / 0.3 | FAIL_IS |
| DSHUSD | 35 | -2.92% | 0.732 | 54.3 | 7.04% | 2.33% | 27 | 1.85% | 1.381 | 51.9 | 1.43% | 0.70% | 0.09% | 0.07% | 1/4 | 33.3 | 0.000 | 0.12 / 0.3 | FAIL_IS |

### Pooled 11 symbols at 1% and 0.05% risk

| Scope | Window | Risk % | Trades | Net % | PF | WR % | Max DD % | Worst day % | Worst month % | Losing months | MC P12 | Prop pass |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| base | IS | 1.0 | 745 | -0.79% | 0.996 | 58.5 | 38.32% | 11.08% | -15.17% | 19 | 0.963 | False |
| base | IS | 0.05 | 745 | 0.10% | 1.009 | 58.5 | 2.33% | 0.58% | -0.81% | 18 | 0.963 | True |
| base | OOS | 1.0 | 283 | 19.33% | 1.214 | 62.9 | 17.02% | 15.48% | -13.75% | 6 | 0.538 | False |
| base | OOS | 0.05 | 283 | 0.96% | 1.212 | 62.9 | 0.90% | 0.82% | -0.72% | 6 | 0.538 | True |
| base | FULL | 1.0 | 1028 | 18.39% | 1.061 | 59.7 | 38.32% | 15.48% | -15.17% | 25 | 0.982 | False |
| base | FULL | 0.05 | 1028 | 1.06% | 1.066 | 59.7 | 2.33% | 0.82% | -0.81% | 24 | 0.982 | True |
| best_on_is | IS | 1.0 | 835 | 128.08% | 1.437 | 59.0 | 15.85% | 9.94% | -12.85% | 11 | 0.405 | False |
| best_on_is | IS | 0.05 | 835 | 4.34% | 1.416 | 59.0 | 0.84% | 0.52% | -0.68% | 11 | 0.405 | True |
| best_on_is | OOS | 1.0 | 313 | 19.99% | 1.197 | 59.7 | 11.49% | 6.72% | -4.61% | 8 | 0.520 | False |
| best_on_is | OOS | 0.05 | 313 | 0.98% | 1.196 | 59.7 | 0.59% | 0.34% | -0.23% | 8 | 0.520 | True |
| best_on_is | FULL | 1.0 | 1148 | 173.68% | 1.331 | 59.2 | 15.85% | 9.94% | -12.85% | 19 | 0.682 | False |
| best_on_is | FULL | 0.05 | 1148 | 5.37% | 1.343 | 59.2 | 0.84% | 0.52% | -0.68% | 19 | 0.682 | True |
| best_passing | IS | 1.0 | 167 | 26.65% | 1.578 | 64.7 | 9.60% | 5.68% | -6.65% | 11 | 0.052 | False |
| best_passing | IS | 0.05 | 167 | 1.22% | 1.553 | 64.7 | 0.50% | 0.29% | -0.34% | 10 | 0.052 | True |
| best_passing | OOS | 1.0 | 62 | 16.01% | 1.834 | 82.3 | 7.52% | 7.29% | -7.29% | 4 | 0.042 | False |
| best_passing | OOS | 0.05 | 62 | 0.76% | 1.853 | 82.3 | 0.38% | 0.37% | -0.37% | 4 | 0.042 | True |
| best_passing | FULL | 1.0 | 229 | 46.93% | 1.667 | 69.4 | 9.60% | 7.29% | -7.29% | 15 | 0.121 | False |
| best_passing | FULL | 0.05 | 229 | 1.99% | 1.640 | 69.4 | 0.50% | 0.37% | -0.37% | 14 | 0.121 | True |

### Filter families (IS-selected variant per symbol, aggregated)

| Family | Variants | IS-chosen real passes (of 11 symbols) | Selected OOS net >= base | Variant rows | Rows OOS > 0 | Rows real pass | Rows OOS net >= base | Mean selected OOS delta pp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| entry_threshold | 3 | 0 | 8 | 33 | 24 | 1 | 21 | +0.67 |
| exit_threshold | 2 | 0 | 7 | 22 | 15 | 0 | 14 | +1.52 |
| day_range_start | 2 | 1 | 7 | 22 | 13 | 1 | 15 | +1.04 |
| max_hold | 3 | 1 | 9 | 33 | 21 | 2 | 23 | +0.15 |
| atr_stop | 3 | 1 | 5 | 33 | 21 | 3 | 15 | -0.42 |
| take_profit | 3 | 0 | 7 | 33 | 21 | 0 | 25 | -0.05 |
| trend_filter | 2 | 0 | 8 | 22 | 14 | 0 | 14 | +0.32 |
| short_mirror | 1 | 0 | 2 | 11 | 2 | 0 | 2 | -4.19 |

### All variants (aggregated over the 11 symbols)

| Family | Variant | Parameters | Symbols OOS > 0 | Symbols OOS net >= base | Real passes | Median OOS delta pp | Mean IS net % | Mean OOS net % |
|---|---|---|---:|---:|---:|---:|---:|---:|
| entry_threshold | `entry_0.05` | `entry_th=0.05` | 6/11 | 6/11 | 0 | +0.19 | 2.49 | 1.31 |
| entry_threshold | `entry_0.15` | `entry_th=0.15` | 9/11 | 6/11 | 1 | +2.00 | 0.35 | 2.82 |
| entry_threshold | `entry_0.20` | `entry_th=0.20` | 9/11 | 9/11 | 0 | +3.57 | -1.10 | 5.31 |
| exit_threshold | `exit_0.4` | `exit_th=0.40` | 7/11 | 5/11 | 0 | -0.03 | 0.35 | 1.82 |
| exit_threshold | `exit_0.6` | `exit_th=0.60` | 8/11 | 9/11 | 0 | +1.99 | 1.38 | 3.73 |
| day_range_start | `range_from_0000ET` | `range_start=ny_midnight` | 6/11 | 8/11 | 0 | +0.50 | 0.25 | 1.97 |
| day_range_start | `range_from_0930ET` | `range_start=ny_open` | 7/11 | 7/11 | 1 | +2.30 | 3.28 | 3.31 |
| max_hold | `hold_2d` | `max_hold=2` | 7/11 | 3/11 | 1 | -0.79 | -0.63 | 0.95 |
| max_hold | `hold_5d` | `max_hold=5` | 7/11 | 10/11 | 1 | 0.00 | -0.01 | 1.94 |
| max_hold | `hold_10d` | `max_hold=10` | 7/11 | 10/11 | 0 | 0.00 | 0.35 | 1.57 |
| atr_stop | `stop_1.5atr` | `initial_stop=1.5xATR14d_prev` | 7/11 | 4/11 | 1 | -0.23 | -1.69 | 1.55 |
| atr_stop | `stop_2atr` | `initial_stop=2.0xATR14d_prev` | 7/11 | 5/11 | 1 | -0.37 | -1.40 | 0.86 |
| atr_stop | `stop_3atr` | `initial_stop=3.0xATR14d_prev` | 7/11 | 6/11 | 1 | 0.00 | -0.80 | 1.11 |
| take_profit | `tp_1atr` | `target=1.0xATR14d_prev` | 7/11 | 4/11 | 0 | -0.27 | 0.05 | 1.32 |
| take_profit | `tp_2atr` | `target=2.0xATR14d_prev` | 7/11 | 10/11 | 0 | 0.00 | 0.27 | 1.71 |
| take_profit | `tp_3atr` | `target=3.0xATR14d_prev` | 7/11 | 11/11 | 0 | 0.00 | 0.47 | 1.68 |
| trend_filter | `above_sma200` | `daily_close_prev>SMA200_prev` | 7/11 | 7/11 | 0 | 0.00 | 0.65 | 2.06 |
| trend_filter | `above_sma50` | `daily_close_prev>SMA50_prev` | 7/11 | 7/11 | 0 | +0.40 | 2.23 | 1.51 |
| short_mirror | `short_ibs` | `entry=IBS>0.90;exit=IBS<0.50;short_only` | 2/11 | 2/11 | 0 | -5.11 | -4.26 | -2.51 |

### Best filter chosen on IS per symbol

| Symbol | Best filter on IS | IS net % | OOS net % base -> chosen | OOS PF base -> chosen | Result | Fail reasons |
|---|---|---:|---:|---:|---|---|
| NDXUSD | `entry_threshold:entry_0.20` | 16.85% | 5.79% -> 9.37% | 1.72 -> 1.63 | FAIL | PF,DD |
| DJIUSD | `entry_threshold:entry_0.05` | 11.29% | 3.68% -> -3.73% | 1.30 -> 0.68 | FAIL | TR,NET,PF,DD,PROP,STAB |
| SPXUSD | `exit_threshold:exit_0.6` | 19.92% | 5.25% -> 10.46% | 1.65 -> 3.14 | FAIL | TR |
| DAXEUR | `exit_threshold:exit_0.6` | 2.32% | -1.65% -> 0.33% | 0.84 -> 1.04 | FAIL | TR,STAB |
| EURUSD | `trend_filter:above_sma200` | 4.88% | 4.69% -> 5.42% | 1.77 -> 2.52 | FAIL | TR |
| XAUUSD | `trend_filter:above_sma200` | -3.32% | 4.06% -> 4.06% | 2.17 -> 2.17 | FAIL | IS,TR,WF,STAB |
| XAGUSD | `day_range_start:range_from_0930ET` | 0.39% | -2.51% -> 0.11% | 0.71 -> 1.01 | FAIL | TR,STAB |
| BRNUSD | `take_profit:tp_1atr` | 9.59% | -4.25% -> -4.52% | 0.63 -> 0.61 | FAIL | NET,PF,DD,PROP,WF,STAB |
| ETHUSD | `entry_threshold:entry_0.15` | 4.11% | -1.96% -> 0.04% | 0.82 -> 1.00 | FAIL | DD |
| LTCUSD | `short_mirror:short_ibs` | 17.28% | 3.52% -> -1.59% | 1.53 -> 0.81 | FAIL | TR,NET,PF,DD,PROP,STAB |
| DSHUSD | `short_mirror:short_ibs` | 4.95% | 1.85% -> -0.38% | 1.38 -> 0.96 | FAIL | TR,NET,PF,DD,WD,PROP,STAB |

IS-chosen family variants that pass the full bar: DJIUSD `atr_stop:stop_3atr` (OOS 3.68% -> 5.66%, ROBUST), DJIUSD `max_hold:hold_5d` (OOS 3.68% -> 6.77%, ROBUST), SPXUSD `day_range_start:range_from_0930ET` (OOS 5.25% -> 8.65%, ROBUST).

### Filters that pass the full improvement bar on the holdout

| Symbol | Filter | IS net % | IS DD % | OOS net % base -> filter | OOS PF base -> filter | OOS DD % base -> filter | OOS worst day % base -> filter | OOS trades base -> filter | 0.05% OOS net % base -> filter | WF | MC P12 | Gate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| DJIUSD | `atr_stop:stop_1.5atr` | 1.80% | 8.71% | 3.68% -> 5.71% | 1.30 -> 1.55 | 6.70% -> 4.31% | 5.07% -> 1.94% | 30 -> 32 | 3.77% -> 0.29% | 4/4 | 0.001 | ROBUST |
| DJIUSD | `atr_stop:stop_2atr` | 2.67% | 4.89% | 3.68% -> 5.16% | 1.30 -> 1.47 | 6.70% -> 5.88% | 5.07% -> 2.13% | 30 -> 32 | 3.74% -> 0.26% | 3/4 | 0.014 | ROBUST |
| DJIUSD | `atr_stop:stop_3atr` | 2.83% | 5.42% | 3.68% -> 5.66% | 1.30 -> 1.53 | 6.70% -> 4.44% | 5.07% -> 3.21% | 30 -> 31 | 3.77% -> 0.29% | 3/4 | 0.031 | ROBUST |
| DJIUSD | `max_hold:hold_2d` | 3.64% | 4.45% | 3.68% -> 6.71% | 1.30 -> 1.74 | 6.70% -> 3.99% | 5.07% -> 3.99% | 30 -> 31 | 3.82% -> 0.33% | 3/4 | 0.013 | ROBUST |
| DJIUSD | `max_hold:hold_5d` | 6.64% | 4.52% | 3.68% -> 6.77% | 1.30 -> 1.71 | 6.70% -> 3.99% | 5.07% -> 3.99% | 30 -> 30 | 3.82% -> 0.34% | 4/4 | 0.013 | ROBUST |
| SPXUSD | `day_range_start:range_from_0930ET` | 18.76% | 5.73% | 5.25% -> 8.65% | 1.65 -> 1.95 | 4.76% -> 3.81% | 3.44% -> 3.44% | 27 -> 32 | 5.41% -> 0.42% | 4/4 | 0.011 | ROBUST |
| SPXUSD | `entry_threshold:entry_0.15` | 12.59% | 6.75% | 5.25% -> 9.76% | 1.65 -> 1.95 | 4.76% -> 3.56% | 3.44% -> 3.44% | 27 -> 36 | 5.46% -> 0.48% | 3/4 | 0.002 | ROBUST |

**What holds OOS (IBS):** only on two US index symbols. DJIUSD: limiting the hold to 2 or 5 trading days or adding a 1.5/2/3 ATR stop lifts OOS net from 3.68% to 5.16-6.77%, lowers OOS DD from 6.70% to 3.99-5.88% and raises PF from 1.30 to 1.47-1.74, with 30-32 OOS trades. SPXUSD: a 0.15 entry threshold (OOS 5.25% -> 9.76%, 27 -> 36 trades) and the 09:30 ET range start (5.25% -> 8.65%, 27 -> 32 trades). Everything else fails: the short mirror is negative in 9 of 11 symbols, ATR take-profit and the 200-day/50-day trend filters pass nowhere, and the 0.05/0.15/0.20 thresholds mostly just change trade count.

**Verdict (IBS):** a weak positive tilt on US indices, not a reliable strategy. The plain rule has a positive pooled OOS return (+19.33% at 1% over 283 trades, PF 1.21, WR 62.9%) but fails the prop gate at 1% because a no-stop multi-day hold gives a 15.48% worst day, and on single symbols OOS trades are 20-31 (below the 30-trade gate in 9 of 11). At 0.05% risk the pooled OOS is +0.96% in 18 months with DD 0.90% and MC P12 0.538. A hold limit or an ATR stop is the sensible variant (it caps the overnight gap risk), but the IS-selected best filter failed on all 11 symbols; the passing filters are a different variant of the same idea.

## 2. Strategy 2: Range breakout 03:00-06:00 (screenshot 2, shown on USDJPY)

| Item | Implementation |
|---|---|
| Rules as shown | "1 Range 03:00-06:00 server time. 2 Buy high break, sell low break. 3 Stop: other side. Out 18:00." |
| Range | High and low of the 03:00-06:00 UTC one-minute bars of the same UTC day (at least 30 bars needed). |
| Entry | From 06:00 UTC, a buy stop at the range high and a sell stop at the range low; the first break fills. One trade per day per symbol. |
| Stop | The other side of the range. Checked on every bar after the entry bar; a gap beyond the stop fills at the open. |
| Exit | At the close of the last bar before 18:00 UTC if still open. |
| Sizing | $100 risk budget / stop distance (the repo's standard 1% risk sizing). |

### Plain results, 11 symbols (1% risk; 0.05% columns scaled from the same trades)

| Symbol | IS tr | IS net % | IS PF | IS WR % | IS DD % | IS worst day % | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS worst day % | 0.05% OOS net % | 0.05% OOS DD % | WF fixed | Stability % | MC P12 | Lev avg / max | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| NDXUSD | 901 | -24.05% | 0.966 | 20.1 | 54.19% | 1.20% | 387 | -5.56% | 0.985 | 22.7 | 47.72% | 1.14% | 0.21% | 3.06% | 2/4 | 66.7 | 1.000 | 4.89 / 18.3 | FAIL_PROP |
| DJIUSD | 901 | -84.69% | 0.834 | 18.9 | 87.68% | 1.41% | 387 | -51.13% | 0.806 | 18.6 | 55.18% | 1.20% | -3.07% | 3.52% | 0/4 | 33.3 | 1.000 | 8.21 / 23.1 | FAIL_PROP |
| SPXUSD | 901 | -68.03% | 0.866 | 21.2 | 69.15% | 6.79% | 388 | -23.11% | 0.935 | 21.1 | 54.31% | 1.47% | -0.80% | 3.65% | 0/4 | 33.3 | 1.000 | 7.20 / 100.0 | FAIL_PROP |
| DAXEUR | 898 | -12.93% | 0.983 | 25.9 | 54.27% | 1.31% | 388 | 34.82% | 1.087 | 29.6 | 31.65% | 1.18% | 1.92% | 1.83% | 1/4 | 100.0 | 1.000 | 4.63 / 24.3 | FAIL_PROP |
| EURUSD | 908 | -59.46% | 0.912 | 25.7 | 72.81% | 1.52% | 391 | -21.20% | 0.929 | 28.4 | 29.02% | 1.41% | -0.82% | 1.67% | 0/4 | 0.0 | 1.000 | 9.27 / 29.4 | FAIL_PROP |
| XAUUSD | 900 | -40.56% | 0.912 | 27.9 | 69.12% | 1.26% | 388 | -9.65% | 0.960 | 35.6 | 31.67% | 1.10% | -0.26% | 1.71% | 2/4 | 33.3 | 0.997 | 2.93 / 7.5 | FAIL_PROP |
| XAGUSD | 900 | -93.34% | 0.670 | 25.3 | 94.39% | 1.72% | 387 | -47.69% | 0.724 | 32.3 | 55.81% | 1.37% | -2.96% | 3.83% | 0/4 | 0.0 | 1.000 | 1.60 / 4.2 | FAIL_PROP |
| BRNUSD | 901 | -84.96% | 0.845 | 21.0 | 89.35% | 1.42% | 388 | -40.20% | 0.863 | 23.5 | 48.07% | 1.48% | -2.07% | 2.94% | 0/4 | 0.0 | 1.000 | 2.80 / 7.4 | FAIL_PROP |
| ETHUSD | 1259 | 73.39% | 1.055 | 38.5 | 45.68% | 1.59% | 547 | 73.16% | 1.168 | 41.3 | 21.39% | 1.19% | 3.12% | 1.19% | 2/4 | 100.0 | 0.980 | 0.93 / 3.4 | FAIL_PROP |
| LTCUSD | 1264 | -74.00% | 0.896 | 35.7 | 84.29% | 2.20% | 545 | -59.62% | 0.701 | 36.0 | 62.87% | 1.43% | -4.24% | 4.65% | 0/4 | 0.0 | 1.000 | 0.66 / 2.2 | FAIL_PROP |
| DSHUSD | 1237 | -98.65% | 0.789 | 31.9 | 98.92% | 19.84% | 454 | -55.89% | 0.664 | 37.2 | 63.11% | 2.65% | -3.86% | 4.77% | 0/4 | 0.0 | 1.000 | 0.52 / 2.0 | FAIL_PROP |

### Pooled 11 symbols at 1% and 0.05% risk

| Scope | Window | Risk % | Trades | Net % | PF | WR % | Max DD % | Worst day % | Worst month % | Losing months | MC P12 | Prop pass |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| base | IS | 1.0 | 10970 | -100.00% | 0.971 | 27.4 | 100.00% | 25.72% | -70.32% | 30 | 1.000 | False |
| base | IS | 0.05 | 10970 | -46.12% | 0.874 | 27.4 | 49.15% | 1.37% | -5.78% | 29 | 1.000 | False |
| base | OOS | 1.0 | 4650 | -96.71% | 0.937 | 30.4 | 98.17% | 11.57% | -42.54% | 12 | 1.000 | False |
| base | OOS | 0.05 | 4650 | -12.35% | 0.922 | 30.4 | 15.22% | 0.61% | -2.58% | 12 | 1.000 | False |
| base | FULL | 1.0 | 15620 | -100.00% | 0.971 | 28.3 | 100.00% | 25.72% | -70.32% | 42 | 1.000 | False |
| base | FULL | 0.05 | 15620 | -52.77% | 0.883 | 28.3 | 55.75% | 1.37% | -5.78% | 41 | 1.000 | False |
| best_on_is | IS | 1.0 | 11276 | -94.12% | 0.997 | 36.4 | 99.66% | 29.34% | -54.38% | 24 | 1.000 | False |
| best_on_is | IS | 0.05 | 11276 | -6.28% | 0.983 | 36.4 | 21.20% | 1.56% | -3.62% | 22 | 1.000 | False |
| best_on_is | OOS | 1.0 | 4761 | -60.06% | 0.973 | 36.4 | 77.35% | 16.10% | -40.65% | 11 | 1.000 | False |
| best_on_is | OOS | 0.05 | 4761 | -1.77% | 0.987 | 36.4 | 6.13% | 0.85% | -2.48% | 9 | 1.000 | False |
| best_on_is | FULL | 1.0 | 16037 | -97.65% | 0.997 | 36.4 | 99.86% | 29.34% | -54.38% | 35 | 1.000 | False |
| best_on_is | FULL | 0.05 | 16037 | -7.94% | 0.984 | 36.4 | 23.38% | 1.56% | -3.62% | 31 | 1.000 | False |

### Filter families (IS-selected variant per symbol, aggregated)

| Family | Variants | IS-chosen real passes (of 11 symbols) | Selected OOS net >= base | Variant rows | Rows OOS > 0 | Rows real pass | Rows OOS net >= base | Mean selected OOS delta pp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| window | 3 | 0 | 7 | 33 | 11 | 0 | 19 | +21.29 |
| break_buffer | 1 | 0 | 6 | 11 | 3 | 0 | 6 | +2.18 |
| stop_rule | 2 | 0 | 2 | 22 | 4 | 0 | 4 | -14.40 |
| exit_time | 2 | 0 | 4 | 22 | 5 | 0 | 10 | -1.27 |
| trend_filter | 2 | 0 | 9 | 22 | 9 | 0 | 18 | +15.67 |
| range_size | 2 | 0 | 9 | 22 | 4 | 0 | 17 | +1.42 |
| prev_day | 1 | 0 | 3 | 11 | 2 | 0 | 3 | -4.39 |
| reentry | 1 | 0 | 4 | 11 | 3 | 0 | 4 | +3.09 |
| entry_delay | 2 | 0 | 6 | 22 | 5 | 0 | 11 | +0.02 |

### All variants (aggregated over the 11 symbols)

| Family | Variant | Parameters | Symbols OOS > 0 | Symbols OOS net >= base | Real passes | Median OOS delta pp | Mean IS net % | Mean OOS net % |
|---|---|---|---:|---:|---:|---:|---:|---:|
| window | `window_0200_0500` | `window=02:00-05:00UTC` | 3/11 | 6/11 | 0 | +5.25 | -41.66 | -6.80 |
| window | `window_0600_0900` | `window=06:00-09:00UTC` | 5/11 | 7/11 | 0 | +9.91 | -6.94 | -4.34 |
| window | `window_0700_1000` | `window=07:00-10:00UTC` | 3/11 | 6/11 | 0 | +4.07 | -25.05 | -14.26 |
| break_buffer | `buffer_0.1atr15` | `break_buffer=0.1xATR15m` | 3/11 | 6/11 | 0 | +1.99 | -46.23 | -16.55 |
| stop_rule | `stop_half_range` | `stop=half_range` | 2/11 | 2/11 | 0 | -13.06 | -73.70 | -33.01 |
| stop_rule | `stop_1atr15` | `stop=1.0xATR15m` | 2/11 | 2/11 | 0 | -36.59 | -88.23 | -42.34 |
| exit_time | `exit_1500utc` | `exit=15:00UTC` | 3/11 | 4/11 | 0 | -0.36 | -54.72 | -22.66 |
| exit_time | `exit_2100utc` | `exit=21:00UTC` | 2/11 | 6/11 | 0 | +1.15 | -47.21 | -18.66 |
| trend_filter | `above_ema200_15m` | `tf=15m;ema=200;side=with_trend` | 5/11 | 9/11 | 0 | +24.92 | -43.73 | 0.12 |
| trend_filter | `above_daily_open` | `level_vs=day_open_00UTC` | 4/11 | 9/11 | 0 | +10.50 | -55.97 | -0.58 |
| range_size | `min_range_1atr15` | `range>=1.0xATR15m` | 2/11 | 11/11 | 0 | 0.00 | -51.50 | -18.63 |
| range_size | `max_range_4atr15` | `range<=4.0xATR15m` | 2/11 | 6/11 | 0 | +1.41 | -48.05 | -19.20 |
| prev_day | `skip_after_big_day` | `prev_day_range>=2.0x_avg20` | 2/11 | 3/11 | 0 | -4.48 | -47.53 | -23.12 |
| reentry | `max_2_trades` | `max_trades_per_day=2` | 3/11 | 4/11 | 0 | -3.25 | -57.01 | -15.64 |
| entry_delay | `delay_5min` | `delay=5min` | 2/11 | 5/11 | 0 | -0.07 | -44.96 | -19.19 |
| entry_delay | `delay_15min` | `delay=15min` | 3/11 | 6/11 | 0 | +0.98 | -43.82 | -18.07 |

### Best filter chosen on IS per symbol

| Symbol | Best filter on IS | IS net % | OOS net % base -> chosen | OOS PF base -> chosen | Result | Fail reasons |
|---|---|---:|---:|---:|---|---|
| NDXUSD | `window:window_0600_0900` | 101.36% | -5.56% -> 50.44% | 0.99 -> 1.15 | FAIL | IS,WD,PROP,MC |
| DJIUSD | `window:window_0700_1000` | -11.70% | -51.13% -> -12.21% | 0.81 -> 0.95 | FAIL | IS,WD,PROP,WF,STAB,MC |
| SPXUSD | `window:window_0600_0900` | 104.05% | -23.11% -> 16.09% | 0.94 -> 1.06 | FAIL | IS,PROP,WF,STAB,MC |
| DAXEUR | `reentry:max_2_trades` | 58.13% | 34.82% -> 129.94% | 1.09 -> 1.15 | FAIL | IS,WD,PROP,WF,MC |
| EURUSD | `window:window_0600_0900` | 20.62% | -21.20% -> -28.51% | 0.93 -> 0.80 | FAIL | IS,NET,PF,DD,PROP,WF,STAB,MC |
| XAUUSD | `window:window_0200_0500` | 19.02% | -9.65% -> 5.85% | 0.96 -> 1.02 | FAIL | IS,WD,PROP,STAB,MC |
| XAGUSD | `window:window_0700_1000` | -86.29% | -47.69% -> -51.50% | 0.72 -> 0.66 | FAIL | IS,NET,PF,DD,WD,PROP,WF,STAB,MC |
| BRNUSD | `window:window_0700_1000` | 6.74% | -40.20% -> -12.24% | 0.86 -> 0.93 | FAIL | IS,PROP,STAB,MC |
| ETHUSD | `range_size:max_range_4atr15` | 104.33% | 73.16% -> 61.52% | 1.17 -> 1.17 | FAIL | IS,NET,PROP,WF,MC |
| LTCUSD | `break_buffer:buffer_0.1atr15` | -39.33% | -59.62% -> -49.53% | 0.70 -> 0.75 | FAIL | IS,PROP,WF,STAB,MC |
| DSHUSD | `break_buffer:buffer_0.1atr15` | -96.06% | -55.89% -> -56.87% | 0.66 -> 0.65 | FAIL | IS,NET,PF,PROP,WF,STAB,MC |

The IS-chosen variant of every family failed on the holdout.

### Filters that pass the full improvement bar on the holdout

No row passes.

**What holds OOS (range breakout):** nothing. All 11 symbols fail the IS prop checks (IS max DD 45-99%, IS worst day up to 19.84%) and OOS PF is 0.66-1.17. The only positive plain OOS results are DAXEUR (+34.82%) and ETHUSD (+73.16%), and both fail IS validity, OOS worst day and MC (P12 1.000). No filter row passes the bar on any symbol: the window alternatives, the 0.1 ATR break buffer, the 0.5-range/1-ATR stops, the 15:00/21:00 exits, the 15m EMA200 and daily-open trend filters, the range-size filters, the skip-after-big-day filter, re-entry and the 5/15-minute delays all fail the same gates.

**Verdict (range breakout):** no edge after costs on these 11 symbols in 2021-2025. The pooled OOS return is -96.71% at 1% risk (-12.35% at 0.05%, PF 0.92) over 4,650 trades. The strategy is built for USDJPY in the London morning, which is not in the 11 symbols, and the 03:00-06:00 UTC window is a thin after-hours window for the US indices. The screenshot's +26.8% and PF 1.21 are not reproduced and are not claimed.

## 3. Strategy 3: Turnaround Tuesday (screenshot 3, shown on DAX 40)

| Item | Implementation |
|---|---|
| Rules as shown | "Monday, from 09:05 server time: buy the first time price is under its 40-day average. Sell Tuesday at 22:55. No stop, no target." |
| 40-day average | SMA(40) of the previous 40 completed daily closes (no look-ahead). |
| Entry | On a Monday, from 09:05 UTC: base is a limit fill at the SMA the first time a 1-minute bar trades below it (fill at the SMA, or the bar open if it gaps below). Only if Monday is a trading day. |
| Exit | Close of the last bar before Tuesday 22:55 UTC (for cash indices that is the Tuesday session close). No stop and no target. |
| Sizing | $100 risk budget / previous completed day's daily ATR14; leverage capped per symbol. |

### Plain results, 11 symbols (1% risk; 0.05% columns scaled from the same trades)

| Symbol | IS tr | IS net % | IS PF | IS WR % | IS DD % | IS worst day % | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS worst day % | 0.05% OOS net % | 0.05% OOS DD % | WF fixed | Stability % | MC P12 | Lev avg / max | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| NDXUSD | 72 | 4.06% | 1.171 | 48.6 | 4.98% | 2.36% | 25 | 2.90% | 1.391 | 64.0 | 3.75% | 1.31% | 0.15% | 0.19% | 4/4 | 100.0 | 0.000 | 0.47 / 0.8 | WEAK |
| DJIUSD | 75 | -0.81% | 0.967 | 50.7 | 7.46% | 2.14% | 24 | 6.82% | 2.001 | 66.7 | 3.54% | 2.17% | 0.34% | 0.18% | 1/4 | 100.0 | 0.000 | 0.72 / 1.1 | FAIL_IS |
| SPXUSD | 66 | 3.19% | 1.136 | 51.5 | 4.79% | 1.81% | 23 | 2.46% | 1.295 | 65.2 | 4.11% | 2.18% | 0.13% | 0.21% | 2/4 | 100.0 | 0.001 | 0.64 / 1.1 | WEAK |
| DAXEUR | 76 | 7.57% | 1.339 | 53.9 | 4.88% | 1.67% | 25 | 1.07% | 1.133 | 72.0 | 3.48% | 1.90% | 0.06% | 0.17% | 3/4 | 100.0 | 0.004 | 0.71 / 1.1 | WEAK |
| EURUSD | 116 | -10.77% | 0.718 | 46.6 | 13.16% | 1.97% | 34 | -1.24% | 0.865 | 47.1 | 4.26% | 1.21% | -0.06% | 0.22% | 1/4 | 75.0 | 0.000 | 1.61 / 2.7 | FAIL_PROP |
| XAUUSD | 92 | -11.61% | 0.626 | 50.0 | 12.79% | 2.14% | 18 | 0.96% | 1.202 | 61.1 | 1.90% | 1.90% | 0.05% | 0.10% | 1/4 | 50.0 | 0.000 | 0.70 / 0.9 | FAIL_PROP |
| XAGUSD | 98 | -17.70% | 0.467 | 41.8 | 18.25% | 2.49% | 27 | 3.00% | 1.548 | 55.6 | 1.63% | 1.03% | 0.15% | 0.08% | 0/4 | 100.0 | 0.000 | 0.38 / 0.6 | FAIL_PROP |
| BRNUSD | 89 | 6.46% | 1.193 | 57.3 | 6.45% | 2.65% | 63 | -3.09% | 0.852 | 54.0 | 4.96% | 2.04% | -0.15% | 0.25% | 2/4 | 0.0 | 0.119 | 0.40 / 0.6 | FAIL_PROP_OOS |
| ETHUSD | 101 | 14.39% | 1.510 | 56.4 | 4.40% | 1.46% | 51 | -5.63% | 0.684 | 39.2 | 7.46% | 2.94% | -0.28% | 0.38% | 3/4 | 25.0 | 0.218 | 0.18 / 0.3 | FAIL_PROP_OOS |
| LTCUSD | 104 | -2.71% | 0.906 | 51.9 | 7.36% | 1.95% | 52 | 1.95% | 1.160 | 57.7 | 2.60% | 1.68% | 0.10% | 0.13% | 2/4 | 50.0 | 0.007 | 0.17 / 0.3 | FAIL_IS |
| DSHUSD | 132 | 30.54% | 2.446 | 65.2 | 4.39% | 1.58% | 51 | 1.61% | 1.120 | 52.9 | 4.75% | 2.64% | 0.09% | 0.24% | 4/4 | 50.0 | 0.008 | 0.15 / 0.3 | PROMISING |

### Pooled 11 symbols at 1% and 0.05% risk

| Scope | Window | Risk % | Trades | Net % | PF | WR % | Max DD % | Worst day % | Worst month % | Losing months | MC P12 | Prop pass |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| base | IS | 1.0 | 1021 | 15.03% | 1.050 | 52.6 | 35.55% | 10.07% | -14.43% | 18 | 0.952 | False |
| base | IS | 0.05 | 1021 | 0.86% | 1.056 | 52.6 | 2.15% | 0.53% | -0.77% | 17 | 0.952 | True |
| base | OOS | 1.0 | 393 | 10.76% | 1.088 | 55.5 | 18.94% | 9.21% | -11.66% | 6 | 0.552 | False |
| base | OOS | 0.05 | 393 | 0.57% | 1.100 | 55.5 | 1.04% | 0.48% | -0.61% | 6 | 0.552 | True |
| base | FULL | 1.0 | 1414 | 27.41% | 1.062 | 53.4 | 35.55% | 10.07% | -14.43% | 24 | 0.983 | False |
| base | FULL | 0.05 | 1414 | 1.43% | 1.068 | 53.4 | 2.15% | 0.53% | -0.77% | 23 | 0.983 | True |
| best_on_is | IS | 1.0 | 978 | 217.42% | 1.573 | 55.6 | 21.90% | 3.96% | -9.77% | 10 | 0.091 | False |
| best_on_is | IS | 0.05 | 978 | 6.09% | 1.545 | 55.6 | 1.22% | 0.20% | -0.51% | 10 | 0.091 | True |
| best_on_is | OOS | 1.0 | 376 | 29.34% | 1.249 | 51.9 | 16.56% | 3.54% | -8.27% | 6 | 0.292 | False |
| best_on_is | OOS | 0.05 | 376 | 1.36% | 1.265 | 51.9 | 0.90% | 0.18% | -0.43% | 6 | 0.292 | True |
| best_on_is | FULL | 1.0 | 1354 | 310.55% | 1.412 | 54.6 | 21.90% | 3.96% | -9.77% | 16 | 0.273 | False |
| best_on_is | FULL | 0.05 | 1354 | 7.53% | 1.453 | 54.6 | 1.22% | 0.20% | -0.51% | 16 | 0.273 | True |
| best_passing | IS | 1.0 | 212 | 38.50% | 1.793 | 60.8 | 5.31% | 2.32% | -2.25% | 13 | 0.008 | True |
| best_passing | IS | 0.05 | 212 | 1.67% | 1.733 | 60.8 | 0.27% | 0.12% | -0.11% | 13 | 0.008 | True |
| best_passing | OOS | 1.0 | 88 | 5.43% | 1.219 | 59.1 | 5.10% | 2.64% | -3.37% | 9 | 0.037 | True |
| best_passing | OOS | 0.05 | 88 | 0.28% | 1.232 | 59.1 | 0.26% | 0.13% | -0.17% | 9 | 0.037 | True |
| best_passing | FULL | 1.0 | 300 | 46.03% | 1.555 | 60.3 | 5.31% | 2.64% | -3.37% | 22 | 0.041 | True |
| best_passing | FULL | 0.05 | 300 | 1.95% | 1.558 | 60.3 | 0.27% | 0.13% | -0.17% | 22 | 0.041 | True |

### Filter families (IS-selected variant per symbol, aggregated)

| Family | Variants | IS-chosen real passes (of 11 symbols) | Selected OOS net >= base | Variant rows | Rows OOS > 0 | Rows real pass | Rows OOS net >= base | Mean selected OOS delta pp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| sma_length | 4 | 0 | 5 | 44 | 30 | 1 | 19 | +0.08 |
| entry_fill | 2 | 0 | 4 | 22 | 16 | 0 | 9 | -0.31 |
| entry_start | 2 | 0 | 6 | 22 | 17 | 1 | 13 | +0.20 |
| exit_time | 2 | 0 | 5 | 22 | 15 | 0 | 13 | +1.31 |
| trend_filter | 2 | 0 | 4 | 22 | 8 | 0 | 8 | -1.20 |
| rsi_atr_filter | 3 | 1 | 6 | 33 | 20 | 1 | 14 | +0.60 |
| stop_loss | 3 | 0 | 6 | 33 | 22 | 1 | 13 | -0.56 |
| short_mirror | 1 | 0 | 4 | 11 | 4 | 0 | 4 | -2.81 |

### All variants (aggregated over the 11 symbols)

| Family | Variant | Parameters | Symbols OOS > 0 | Symbols OOS net >= base | Real passes | Median OOS delta pp | Mean IS net % | Mean OOS net % |
|---|---|---|---:|---:|---:|---:|---:|---:|
| sma_length | `sma_20` | `sma_len=20` | 8/11 | 7/11 | 1 | +0.95 | 3.72 | 1.89 |
| sma_length | `sma_50` | `sma_len=50` | 8/11 | 7/11 | 0 | +0.46 | 3.09 | 0.90 |
| sma_length | `sma_100` | `sma_len=100` | 7/11 | 3/11 | 0 | -1.37 | 1.33 | -0.55 |
| sma_length | `sma_200` | `sma_len=200` | 7/11 | 2/11 | 0 | -0.96 | -0.36 | 0.15 |
| entry_fill | `close_below_1m` | `fill=first_1m_close_below` | 8/11 | 4/11 | 0 | -0.04 | 2.68 | 0.58 |
| entry_fill | `close_below_5m` | `fill=first_5m_close_below` | 8/11 | 5/11 | 0 | -0.10 | 1.29 | 0.71 |
| entry_start | `start_1000` | `entry_start=10:00UTC` | 8/11 | 7/11 | 1 | +0.07 | 2.87 | 1.21 |
| entry_start | `start_1100` | `entry_start=11:00UTC` | 9/11 | 6/11 | 0 | +0.05 | 2.65 | 1.23 |
| exit_time | `exit_monday_close` | `exit=monday_last_bar` | 6/11 | 4/11 | 0 | -0.36 | 6.53 | 0.78 |
| exit_time | `exit_wednesday_2255` | `exit=wednesday_22:55UTC` | 9/11 | 9/11 | 0 | +6.06 | 5.99 | 6.23 |
| trend_filter | `daily_above_sma200` | `daily_close_prev>SMA200_prev` | 6/11 | 5/11 | 0 | -0.43 | 1.30 | 0.14 |
| trend_filter | `sma40_rising` | `SMA40_prev>lag1` | 2/11 | 3/11 | 0 | -1.88 | 2.44 | -0.67 |
| rsi_atr_filter | `rsi14_lt35` | `daily_RSI14_prev<35` | 7/11 | 4/11 | 0 | -0.71 | 1.45 | 0.55 |
| rsi_atr_filter | `rsi14_lt50` | `daily_RSI14_prev<50` | 9/11 | 6/11 | 1 | +0.30 | -1.33 | 1.58 |
| rsi_atr_filter | `atr_gt_1.2x_avg20` | `daily_ATR14_prev>1.2x_avg20` | 4/11 | 4/11 | 0 | -2.12 | 2.55 | -0.25 |
| stop_loss | `stop_1.5atr` | `stop=1.5xATR14d_prev` | 8/11 | 3/11 | 0 | -0.19 | 1.26 | 0.63 |
| stop_loss | `stop_2atr` | `stop=2.0xATR14d_prev` | 8/11 | 7/11 | 1 | 0.00 | 1.22 | 0.94 |
| stop_loss | `max_loss_0.5atr` | `stop=0.5xATR14d_prev` | 6/11 | 3/11 | 0 | -1.87 | -1.01 | -1.10 |
| short_mirror | `short_turnaround` | `side=short_only;level=SMA40` | 4/11 | 4/11 | 0 | -8.00 | -1.04 | -1.83 |

### Best filter chosen on IS per symbol

| Symbol | Best filter on IS | IS net % | OOS net % base -> chosen | OOS PF base -> chosen | Result | Fail reasons |
|---|---|---:|---:|---:|---|---|
| NDXUSD | `exit_time:exit_monday_close` | 8.48% | 2.90% -> 3.01% | 1.39 -> 1.56 | FAIL | TR,WD |
| DJIUSD | `exit_time:exit_monday_close` | 8.33% | 6.82% -> 3.85% | 2.00 -> 1.81 | FAIL | TR,NET,PF |
| SPXUSD | `exit_time:exit_wednesday_2255` | 8.33% | 2.46% -> 12.68% | 1.29 -> 2.47 | FAIL | TR,WF |
| DAXEUR | `exit_time:exit_wednesday_2255` | 16.24% | 1.07% -> 7.19% | 1.13 -> 1.88 | FAIL | TR,DD,WD |
| EURUSD | `exit_time:exit_monday_close` | 3.34% | -1.24% -> -1.67% | 0.86 -> 0.77 | FAIL | NET,PF,PROP,STAB |
| XAUUSD | `sma_length:sma_200` | -2.28% | 0.96% -> 0.00% | 1.20 -> 0.00 | FAIL | IS,TR,NET,PF,PROP,WF,STAB,MC |
| XAGUSD | `exit_time:exit_monday_close` | -7.11% | 3.00% -> -1.06% | 1.55 -> 0.81 | FAIL | IS,TR,NET,PF,DD,WD,PROP,WF,STAB |
| BRNUSD | `stop_loss:max_loss_0.5atr` | 16.49% | -3.09% -> -3.09% | 0.85 -> 0.82 | FAIL | PF,PROP,STAB |
| ETHUSD | `exit_time:exit_wednesday_2255` | 24.56% | -5.63% -> 0.44% | 0.68 -> 1.02 | FAIL | STAB |
| LTCUSD | `entry_start:start_1100` | 1.50% | 1.95% -> 1.87% | 1.16 -> 1.16 | FAIL | NET,DD |
| DSHUSD | `sma_length:sma_20` | 55.27% | 1.61% -> 3.76% | 1.12 -> 1.30 | FAIL | STAB |

IS-chosen family variants that pass the full bar: DSHUSD `rsi_atr_filter:rsi14_lt50` (OOS 1.61% -> 5.94%, ROBUST).

### Filters that pass the full improvement bar on the holdout

| Symbol | Filter | IS net % | IS DD % | OOS net % base -> filter | OOS PF base -> filter | OOS DD % base -> filter | OOS worst day % base -> filter | OOS trades base -> filter | 0.05% OOS net % base -> filter | WF | MC P12 | Gate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| DAXEUR | `sma_length:sma_20` | 6.75% | 3.51% | 1.07% -> 3.39% | 1.13 -> 1.30 | 3.48% -> 3.19% | 1.90% -> 1.90% | 25 -> 37 | 1.18% -> 0.17% | 3/4 | 0.005 | ROBUST |
| DSHUSD | `entry_start:start_1000` | 29.74% | 3.59% | 1.61% -> 1.98% | 1.12 -> 1.15 | 4.75% -> 4.66% | 2.64% -> 2.64% | 51 -> 51 | 1.63% -> 0.10% | 4/4 | 0.007 | ROBUST |
| DSHUSD | `rsi_atr_filter:rsi14_lt50` | 3.88% | 3.33% | 1.61% -> 5.94% | 1.12 -> 1.74 | 4.75% -> 1.76% | 2.64% -> 1.25% | 51 -> 43 | 1.82% -> 0.29% | 4/4 | 0.000 | ROBUST |
| DSHUSD | `stop_loss:stop_2atr` | 29.29% | 4.90% | 1.61% -> 2.03% | 1.12 -> 1.16 | 4.75% -> 4.36% | 2.64% -> 2.04% | 51 -> 51 | 1.63% -> 0.11% | 4/4 | 0.006 | ROBUST |

**What holds OOS (Turnaround):** DAXEUR with the 20-day SMA (OOS 1.07% -> 3.39%, 25 -> 37 trades, PF 1.13 -> 1.30, DD 3.48% -> 3.19%, ROBUST) and DSHUSD with a previous-day RSI(14) below 50 (OOS 1.61% -> 5.94%, PF 1.12 -> 1.74, DD 4.75% -> 1.76%, ROBUST), a 10:00 UTC start (1.61% -> 1.98%) or a 2 ATR stop (1.61% -> 2.03%). The short mirror, the SMA200/rising-SMA trend filters and the close-below-SMA fills pass nowhere. The remaining symbols either have fewer than 30 OOS trades (18-27), negative IS, or negative OOS.

**Verdict (Turnaround):** a small edge after costs on US indices and crypto. Plain is positive on 8 of 11 symbols OOS and pooled OOS is +10.76% at 1% (+0.57% at 0.05%, PF 1.09-1.10), but at 1% the pooled worst day (10.07% IS, 9.21% OOS) fails the prop gate; DSHUSD is the only plain PROMISING symbol. The effect per trade is tiny (0.05% risk: about +0.1% to +0.3% net per symbol over 18 months) and IS was negative on 5 of 11 symbols, so it is a thin, unstable edge, not a strong one.

## 4. Final table: the three strategies

Plain rows: best symbol is chosen on IS only (highest IS score among IS-valid plain rows; range breakout has no IS-valid plain row, so the least-negative IS row is shown and marked). Pooled rows combine the 11 symbols (every trade risks the same % of one $10,000 account; overlapping symbols allowed). `Gate` is the repo gate label for the single symbol or the pooled prop result at 1% risk.

| Strategy | Version | Symbol / pool | IS tr | IS net % | OOS tr | OOS net % | PF (IS / OOS) | WR % (IS / OOS) | Max DD % (IS / OOS) | Worst day % (IS / OOS) | MC P12 | Gate / pooled prop | 0.05% OOS net % / DD % |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| ibs | Plain (screenshot rules) | SPXUSD | 86 | 18.81% | 27 | 5.25% | 1.86 / 1.65 | 67.4 / 74.1 | 5.05% / 4.76% | 3.04% / 3.44% | 0.004 | WEAK | 0.26% / 0.24% |
| ibs | Plain | pooled 11 | 745 | -0.79% | 283 | 19.33% | 1.00 / 1.21 | 58.5 / 62.9 | 38.32% / 17.02% | 11.08% / 15.48% | 0.538 | prop fail | 0.96% / 0.90% |
| ibs | Best filter on IS | pooled 11 | 835 | 128.08% | 313 | 19.99% | 1.44 / 1.20 | 59.0 / 59.7 | 15.85% / 11.49% | 9.94% / 6.72% | 0.520 | prop fail | 0.98% / 0.59% |
| ibs | Best passing filter per symbol | pooled 11 | 167 | 26.65% | 62 | 16.01% | 1.58 / 1.83 | 64.7 / 82.3 | 9.60% / 7.52% | 5.68% / 7.29% | 0.042 | prop fail | 0.76% / 0.38% |
| range_breakout | Plain (screenshot rules) | ETHUSD (no IS-valid symbol) | 1259 | 73.39% | 547 | 73.16% | 1.06 / 1.17 | 38.5 / 41.3 | 45.68% / 21.39% | 1.59% / 1.19% | 0.980 | FAIL_PROP | 3.12% / 1.19% |
| range_breakout | Plain | pooled 11 | 10970 | -100.00% | 4650 | -96.71% | 0.97 / 0.94 | 27.4 / 30.4 | 100.00% / 98.17% | 25.72% / 11.57% | 1.000 | prop fail | -12.35% / 15.22% |
| range_breakout | Best filter on IS | pooled 11 | 11276 | -94.12% | 4761 | -60.06% | 1.00 / 0.97 | 36.4 / 36.4 | 99.66% / 77.35% | 29.34% / 16.10% | 1.000 | prop fail | -1.77% / 6.13% |
| turnaround | Plain (screenshot rules) | DSHUSD | 132 | 30.54% | 51 | 1.61% | 2.45 / 1.12 | 65.2 / 52.9 | 4.39% / 4.75% | 1.58% / 2.64% | 0.008 | PROMISING | 0.09% / 0.24% |
| turnaround | Plain | pooled 11 | 1021 | 15.03% | 393 | 10.76% | 1.05 / 1.09 | 52.6 / 55.5 | 35.55% / 18.94% | 10.07% / 9.21% | 0.552 | prop fail | 0.57% / 1.04% |
| turnaround | Best filter on IS | pooled 11 | 978 | 217.42% | 376 | 29.34% | 1.57 / 1.25 | 55.6 / 51.9 | 21.90% / 16.56% | 3.96% / 3.54% | 0.292 | prop fail | 1.36% / 0.90% |
| turnaround | Best passing filter per symbol | pooled 11 | 212 | 38.50% | 88 | 5.43% | 1.79 / 1.22 | 60.8 / 59.1 | 5.31% / 5.10% | 2.32% / 2.64% | 0.037 | prop pass | 0.28% / 0.26% |

### Does the plain or the filtered version pass?

| Strategy | Plain gate result (11 symbols) | Filtered: symbols with a real passing filter | Best passing filter per symbol |
|---|---|---|---|
| ibs | FAIL_IS: 4 (DAXEUR, ETHUSD, LTCUSD, DSHUSD), FAIL_PROP: 3 (EURUSD, XAUUSD, XAGUSD), FAIL_PROP_OOS: 2 (DJIUSD, BRNUSD), WEAK: 2 (NDXUSD, SPXUSD) | DJIUSD, SPXUSD (2/11) | DJIUSD `max_hold:hold_5d` -> ROBUST (OOS 6.77%); SPXUSD `day_range_start:range_from_0930ET` -> ROBUST (OOS 8.65%) |
| range_breakout | FAIL_PROP: 11 (NDXUSD, DJIUSD, SPXUSD, DAXEUR, EURUSD, XAUUSD, XAGUSD, BRNUSD, ETHUSD, LTCUSD, DSHUSD) | none (0/11) | none |
| turnaround | FAIL_IS: 2 (DJIUSD, LTCUSD), FAIL_PROP: 3 (EURUSD, XAUUSD, XAGUSD), FAIL_PROP_OOS: 2 (BRNUSD, ETHUSD), PROMISING: 1 (DSHUSD), WEAK: 3 (NDXUSD, SPXUSD, DAXEUR) | DAXEUR, DSHUSD (2/11) | DAXEUR `sma_length:sma_20` -> ROBUST (OOS 3.39%); DSHUSD `entry_start:start_1000` -> ROBUST (OOS 1.98%) |

### Plain verdict on edge after costs

- **IBS:** a weak edge on US indices, not enough for a prop account at 1% risk. Pooled OOS +19.33% at 1% (283 trades, PF 1.21, WR 62.9%) and +0.96% at 0.05% (DD 0.90%, worst day 0.82%), but the no-stop multi-day hold fails the 5% daily-loss rule at 1% risk (worst day 15.48%) and most single symbols have fewer than 30 OOS trades. The best symbol on IS (SPXUSD) is WEAK on OOS. Filters that hold OOS: DJIUSD max-hold 2/5 days or a 1.5-3 ATR stop, SPXUSD entry threshold 0.15 or 09:30 ET range start. None of these was the IS-chosen best filter.
- **Range breakout:** no edge after costs on the 11 symbols. All 11 plain rows fail the IS prop gate; pooled OOS -96.71% at 1% and -12.35% at 0.05% over 4,650 trades (PF 0.92-0.94). No filter survives OOS. The screenshot's symbol (USDJPY) is not in the 11.
- **Turnaround Tuesday:** a small edge on US indices and crypto. Plain pooled OOS +10.76% at 1% (PF 1.09) and +0.57% at 0.05% (DD 1.04%, worst day 0.48%); 8 of 11 symbols positive OOS but 5 of 11 negative IS, and DSHUSD is the only plain PROMISING row. Filters that hold OOS: DAXEUR 20-day SMA (ROBUST, OOS 1.07% -> 3.39%), DSHUSD RSI(14) < 50 (ROBUST, 1.61% -> 5.94%), 10:00 UTC start and 2 ATR stop. The IS-chosen best filter failed on all 11 symbols; the two ROBUST filtered symbols are exceptions, not a reliable selection rule.

### Which filters survive OOS (all strategies)

- **IBS:** max hold 2 or 5 days, initial ATR stop 1.5/2/3 x daily ATR14 (DJIUSD); entry threshold 0.15 and range from 09:30 ET (SPXUSD).
- **Range breakout:** none.
- **Turnaround:** 20-day SMA (DAXEUR); RSI(14) of the previous day < 50, entry start 10:00 UTC, stop 2 x daily ATR14 (DSHUSD).
- **Don't keep:** IBS short mirror, ATR take-profit, 200/50-day SMA trend filters; range breakout window/buffer/stop/exit/trend/size/prev-day/re-entry/delay variants; Turnaround short mirror, trend filters, close-below-SMA fills. These are negative or fail the gates almost everywhere.

### Limitations

- 1-minute bid data only: stops and targets are checked on 1-minute highs/lows; intrabar order inside a minute is unknown (stop wins ties). No volume column exists.
- Server time is taken as UTC because the broker server clock is not in the data; a GMT+2/+3 server would shift the range breakout window and the Turnaround times by 2-3 hours.
- The screenshots' 2016-2026 tick backtests and their win rates/profit factors are not reproducible on 5 years of 1-minute bid; nothing in this report claims them.
- No-stop strategies use 1 x daily ATR14 as the risk unit. Realised R is not clipped, so a stale zero-range window (range breakout) or an overnight gap (IBS) can produce large single-trade R.

## 5. Files and reproduce

- `results/three_classic_strategies/plain_per_symbol.csv` — 33 plain rows (one per strategy and symbol) with all IS/OOS numbers, 0.05% scaled numbers, WF, stability, MC, gate, leverage.
- `results/three_classic_strategies/filter_matrix.csv` — every row: 33 plain + 594 filter rows (strategy, symbol, family, variant, params, rule, IS trades/net/PF/WR/DD/worst day, OOS trades/net/PF/WR/DD/worst day/worst month/losing months, 0.05% columns, leverage, fold nets/trades, WF fixed, stability, MC P12, gate, improvement pass, fail reasons, blocked trades, base columns and deltas).
- `results/three_classic_strategies/selected.csv` — per strategy and symbol: base, best-on-IS filter, best passing filter. `folds.csv` — 4 fold windows for those rows plus the in-fold re-selection count.
- `results/three_classic_strategies/family_summary.csv` — per strategy and family: IS-chosen pass counts, row-level pass counts, positive counts, mean selected OOS delta.
- `results/three_classic_strategies/variants.csv` — every variant: rule, params, symbols OOS positive / >= base, real passes, median/mean OOS delta, mean IS/OOS net.
- `results/three_classic_strategies/pooled.csv` — pooled 1% and 0.05% curves for base / best-on-IS / best-passing, IS, OOS and full period.
- State: `results/three_classic_strategies/_state/state_<strategy>_<symbol>.json` per strategy and symbol (complete flag, rows, selected, trade cache), `<strategy>_DONE.json` and `_ALL_DONE.json`. A stopped run resumes from the state files.
- Code: `python/three_classic_strategies/engine.py` (data, trade builders, metric simulation), `study.py` (variants, evaluation, gates, assembly; `--workers`, `--force`, `--assemble-only`, `--symbol`), `make_report.py`. Reproduce: `PYTHONPATH=python python3 python/three_classic_strategies/study.py --workers 4` then `PYTHONPATH=python python3 python/three_classic_strategies/make_report.py`.

## 6. خلاصهٔ فارسی

- **کاری که شد:** هر ۳ استراتژی اسکرین‌شات‌ها دقیقاً روی ۱۱ نماد و ۵ سال (۲۰۲۱-۰۱-۰۱ تا ۲۰۲۵-۱۲-۳۰) با همان دادهٔ ۱ دقیقه‌ای بید، همان هزینه‌ها، همان تقسیم IS/OOS و همان گیت‌های گزارش‌های قبلی بک‌تست شد: یک بار ساده بدون فیلتر و یک بار با ۵۴ نسخه فیلتر (۳۳ ردیف پایه + ۵۹۴ ردیف فیلتر = ۶۲۷ ردیف در CSV ماتریس).
- **فرض‌های مهم:** «ساعت سرور» در اسکرین‌شات‌ها برابر UTC گرفته شد (شروع روز ۰۰:۰۰ UTC)؛ ۱۵:۵۵ نیویورک با ساعت تابستانی ET است؛ چون دو استراتژی IBS و Turnaround استاپ ندارند، واحد ریسک ۱ برابر ATR۱۴ روز قبل است و ۱۰۰ دلار ریسک روی ۱۰٬۰۰۰ دلار؛ اهرم هر نماد سقف دارد (۱۰۰ برابر برای شاخص/فارکس/فلز/نفت و ۱۰ برابر برای کریپتو) و اهرم استفاده‌شده گزارش شده؛ کریپتو آخر هفته پوزیشن باز ندارد؛ چون USDJPY در ۱۱ نماد نیست، قواعد دقیق Range Breakout روی همان ۱۱ نماد اجرا شد؛ اعداد وین‌ریت و PF اسکرین‌شات‌ها (که بک‌تست ۲۰۱۶ تا ۲۰۲۶ تیک‌دیتاست) بازتولید نمی‌شود و ادعا نمی‌شود.
- **IBS (نماد اسکرین‌شات NDXUSD):** پایه روی NDXUSD: IS بازده ۱۳٫۴۲% و OOS ۵٫۷۹% با ۲۵ معامله (PF ۱٫۷۲، وین‌ریت ۶۰%، حداکثر افت ۵٫۳۳%، بدترین روز ۲٫۶۸%) و برچسب WEAK چون تعداد معامله‌های OOS کمتر از ۳۰ است. بهترین نماد ساده روی IS یعنی SPXUSD در OOS بازده ۵٫۲۵% و WEAK است. استخر ۱۱ نماد در OOS با ریسک ۱٪: بازده ۱۹٫۳۳% با ۲۸۳ معامله، PF ۱٫۲۱، بدترین روز ۱۵٫۴۸% (گیت پراپ رد)؛ با ریسک ۰٫۰۵٪ بازده ۰٫۹۶% و افت ۰٫۹۰%. از ۱۱ نماد ساده، هیچ نمادی ROBUST یا PROMISING نشد (۴ نماد IS مثبت).
- **Range Breakout:** هیچ‌کدام از ۱۱ نماد حتی در IS گیت پراپ را رد نکرد (FAIL_PROP در هر ۱۱)؛ استخر ۱۱ نماد در OOS با ریسک ۱٪ بازده -۹۶٫۷۱% و با ریسک ۰٫۰۵٪ بازده -۱۲٫۳۵% با ۴۶۵۰ معامله و PF ۰٫۹۴ دارد. هیچ فیلتری در OOS جواب نداد. پس روی این ۱۱ نماد در این ۵ سال هیچ لبه‌ای بعد از هزینه ندارد؛ نتیجهٔ USDJPY اسکرین‌شات بازتولید نمی‌شود و USDJPY در ۱۱ نماد نیست.
- **Turnaround Tuesday (نماد اسکرین‌شات DAXEUR):** پایه DAXEUR: IS بازده ۷٫۵۷% و OOS ۱٫۰۷% با ۲۵ معامله و WEAK (تعداد معامله‌های OOS کمتر از ۳۰)؛ بهترین نماد ساده روی IS یعنی DSHUSD: IS ۳۰٫۵۴% و OOS ۱٫۶۱% با ۵۱ معامله، PF ۱٫۱۲ و تنها نماد ساده با برچسب PROMISING. استخر ۱۱ نماد در OOS با ریسک ۱٪: بازده ۱۰٫۷۶% با ۳۹۳ معامله و PF ۱٫۰۹، بدترین روز ۹٫۲۱% (گیت پراپ در ۱٪ رد)؛ با ریسک ۰٫۰۵٪ بازده ۰٫۵۷% و افت ۱٫۰۴%. ساده در OOS روی ۸ نماد از ۱۱ نماد مثبت است ولی ۵ نماد در IS منفی‌اند؛ لبه کوچک و ناپایدار است.
- **فیلترهایی که در OOS جواب دادند (۱۱ ردیف از ۵۹۴ ردیف فیلتر، همه با تغییر واقعی OOS):** IBS روی DJIUSD با محدودیت نگهداری ۲ یا ۵ روز یا استاپ ATR ۱٫۵/۲/۳ برابر (بازده OOS از ۳٫۶۸% به ۵٫۱۶ تا ۶٫۷۷% و افت از ۶٫۷۰% به ۳٫۹۹ تا ۵٫۸۸%) و روی SPXUSD با آستانهٔ ورود ۰٫۱۵ (از ۵٫۲۵% به ۹٫۷۶% با ۳۶ معامله) یا محاسبهٔ رنج از ۰۹:۳۰ ET (از ۵٫۲۵% به ۸٫۶۵%)؛ Turnaround روی DAXEUR با میانگین متحرک ۲۰ روزه (از ۱٫۰۷% به ۳٫۳۹%، ROBUST) و روی DSHUSD با RSI۱۴ روز قبل زیر ۵۰ (از ۱٫۶۱% به ۵٫۹۴%، PF ۱٫۷۴، ROBUST)، شروع ۱۰:۰۰ UTC یا استاپ ۲ ATR. Range Breakout هیچ.
- **انتخاب IS قابل اعتماد نبود:** بهترین فیلتر انتخابی IS در OOS جواب نداد (۰ از ۳۳ نماد؛ شکست در هر ۳۳ نماد) و نسخهٔ انتخابی IS هر خانواده فقط در ۴ جفت از ۲۷۵ جفت (نماد × خانواده) جواب داد. یعنی فیلترهای جواب‌داده معمولاً همان فیلتری نبودند که IS انتخاب کرده بود.
- **حکم صریح:** از این سه استراتژی، فقط Turnaround Tuesday لبهٔ کوچکی بعد از هزینه دارد و آن هم روی شاخص‌های آمریکا و کریپتو با اعداد خیلی کوچک (در ریسک ۰٫۰۵٪ حدود ۰٫۱ تا ۰٫۳ درصد در هر نماد در ۱۸ ماه). IBS تمایل ضعیفی روی شاخص‌های آمریکا دارد ولی در ریسک ۱٪ با بدترین روز ۱۵٫۵٪ گیت پراپ را رد می‌کند و در ۰٫۰۵٪ بازده استخر فقط ۰٫۹۶٪ است؛ نسخهٔ دارای استاپ یا محدودیت نگهداری منطقی‌تر است. Range Breakout روی این ۱۱ نماد لبه ندارد. در نتیجه: برای فاز ۲ این سه استراتژی پایهٔ قابل اتکایی برای بهبود نیستند؛ فقط Turnaround و IBS روی چند نماد خاص ارزش بررسی دارند.

## Appendix A. Every variant on every symbol: IS net % (1% risk)

**ibs**

| Variant | NDXUSD | DJIUSD | SPXUSD | DAXEUR | EURUSD | XAUUSD | XAGUSD | BRNUSD | ETHUSD | LTCUSD | DSHUSD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `entry_threshold:entry_0.05` | 11.9 | 11.3 | 15.6 | -1.8 | -4.4 | -0.3 | -3.8 | 5.8 | -3.4 | 0.8 | -4.1 |
| `entry_threshold:entry_0.15` | 14.8 | 10.0 | 12.6 | -15.8 | -14.4 | 1.1 | -19.4 | 8.2 | 4.1 | 4.6 | -2.0 |
| `entry_threshold:entry_0.20` | 16.8 | 5.7 | 9.7 | -17.3 | -17.0 | -6.6 | -20.2 | 9.7 | 2.6 | 9.9 | -5.5 |
| `exit_threshold:exit_0.4` | 9.5 | 7.9 | 17.9 | -2.2 | -7.3 | -4.8 | -8.1 | 4.9 | -7.4 | -5.6 | -1.2 |
| `exit_threshold:exit_0.6` | 15.8 | 4.2 | 19.9 | 2.3 | -3.6 | -4.7 | -10.1 | 7.5 | -8.3 | -7.4 | -0.4 |
| `day_range_start:range_from_0000ET` | 12.7 | 5.0 | 18.6 | -2.3 | -7.1 | -8.3 | -10.4 | 7.9 | -7.2 | -4.5 | -1.7 |
| `day_range_start:range_from_0930ET` | 10.2 | 7.2 | 18.8 | 1.8 | -10.5 | -0.8 | 0.4 | 6.7 | -1.3 | 4.0 | -0.2 |
| `max_hold:hold_2d` | 6.6 | 3.6 | 14.2 | -4.1 | -6.0 | -5.1 | -8.6 | 7.1 | -8.9 | -4.6 | -1.3 |
| `max_hold:hold_5d` | 13.3 | 6.6 | 18.6 | -2.8 | -6.0 | -9.1 | -13.0 | 8.3 | -8.5 | -4.6 | -2.9 |
| `max_hold:hold_10d` | 13.4 | 6.0 | 18.8 | -2.8 | -5.3 | -6.8 | -11.7 | 8.3 | -8.5 | -4.6 | -2.9 |
| `atr_stop:stop_1.5atr` | 4.4 | 1.8 | 12.0 | -11.5 | -3.7 | -6.0 | -7.2 | 7.9 | -9.3 | -4.3 | -2.6 |
| `atr_stop:stop_2atr` | 9.6 | 2.7 | 13.8 | -7.1 | -6.9 | -6.8 | -8.8 | 8.3 | -10.1 | -7.2 | -2.6 |
| `atr_stop:stop_3atr` | 13.3 | 2.8 | 16.0 | -5.5 | -6.0 | -5.6 | -14.8 | 8.8 | -9.1 | -5.2 | -3.6 |
| `take_profit:tp_1atr` | 11.7 | 6.9 | 17.2 | -1.2 | -5.9 | -9.2 | -11.7 | 9.6 | -8.5 | -5.4 | -3.0 |
| `take_profit:tp_2atr` | 12.9 | 6.0 | 18.5 | -1.9 | -5.3 | -7.7 | -11.7 | 8.3 | -8.5 | -4.6 | -2.9 |
| `take_profit:tp_3atr` | 13.4 | 6.0 | 18.8 | -1.4 | -5.3 | -6.8 | -11.7 | 8.3 | -8.5 | -4.6 | -2.9 |
| `trend_filter:above_sma200` | 5.5 | 6.8 | 10.7 | -0.4 | 4.9 | -3.3 | -6.4 | -1.6 | -5.0 | -2.2 | -1.7 |
| `trend_filter:above_sma50` | 13.0 | 5.0 | 19.9 | -3.6 | 1.1 | -4.1 | -9.4 | 6.6 | -4.4 | -2.4 | 2.9 |
| `short_mirror:short_ibs` | -5.1 | -9.4 | -11.9 | -18.2 | 3.2 | -6.9 | -4.2 | -10.3 | -6.2 | 17.3 | 4.9 |

**range_breakout**

| Variant | NDXUSD | DJIUSD | SPXUSD | DAXEUR | EURUSD | XAUUSD | XAGUSD | BRNUSD | ETHUSD | LTCUSD | DSHUSD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `window:window_0200_0500` | -9.3 | -74.4 | -63.7 | -36.2 | -67.6 | 19.0 | -92.2 | -77.8 | 97.7 | -56.7 | -97.2 |
| `window:window_0600_0900` | 101.4 | -12.5 | 104.0 | 35.1 | 20.6 | -50.3 | -86.6 | -9.0 | 5.6 | -86.3 | -98.3 |
| `window:window_0700_1000` | 42.0 | -11.7 | 46.9 | 22.2 | -12.4 | -50.1 | -86.3 | 6.7 | -41.8 | -92.0 | -99.0 |
| `break_buffer:buffer_0.1atr15` | -27.5 | -77.2 | -63.1 | -3.1 | -61.8 | -37.5 | -91.8 | -84.1 | 72.9 | -39.3 | -96.1 |
| `stop_rule:stop_half_range` | -33.2 | -97.8 | -91.9 | 4.3 | -94.5 | -89.1 | -98.6 | -93.2 | -20.6 | -96.2 | -100.0 |
| `stop_rule:stop_1atr15` | -81.9 | -97.3 | -93.9 | -75.3 | -97.9 | -97.5 | -100.0 | -98.2 | -29.4 | -99.1 | -100.0 |
| `exit_time:exit_1500utc` | -33.4 | -72.6 | -63.8 | -34.5 | -67.2 | -24.9 | -94.5 | -80.9 | 49.3 | -81.1 | -98.1 |
| `exit_time:exit_2100utc` | 27.3 | -83.8 | -61.7 | -1.2 | -53.1 | -38.7 | -93.9 | -86.9 | 51.8 | -80.2 | -98.8 |
| `trend_filter:above_ema200_15m` | 31.7 | -78.6 | -20.8 | 5.9 | -58.5 | -27.7 | -91.3 | -86.0 | 21.9 | -78.5 | -99.2 |
| `trend_filter:above_daily_open` | 31.1 | -92.8 | -42.0 | -41.6 | -65.2 | -59.5 | -91.1 | -76.5 | -11.9 | -67.3 | -99.0 |
| `range_size:min_range_1atr15` | -24.1 | -84.7 | -68.0 | -12.9 | -59.5 | -40.6 | -93.3 | -85.0 | 73.4 | -74.0 | -97.8 |
| `range_size:max_range_4atr15` | -18.9 | -85.0 | -61.8 | -24.8 | -51.8 | -49.9 | -89.5 | -87.2 | 104.3 | -66.7 | -97.3 |
| `prev_day:skip_after_big_day` | -7.0 | -80.8 | -63.6 | -8.5 | -60.3 | -46.4 | -93.0 | -84.1 | 94.1 | -74.7 | -98.6 |
| `reentry:max_2_trades` | -23.6 | -93.2 | -77.8 | 58.1 | -76.4 | -70.4 | -99.3 | -95.5 | 44.4 | -93.5 | -99.9 |
| `entry_delay:delay_5min` | -2.5 | -80.2 | -60.8 | -6.0 | -53.3 | -23.5 | -92.6 | -85.2 | 79.3 | -71.3 | -98.6 |
| `entry_delay:delay_15min` | 0.1 | -76.1 | -57.8 | 2.0 | -59.4 | -34.2 | -91.1 | -83.6 | 87.9 | -71.2 | -98.6 |

**turnaround**

| Variant | NDXUSD | DJIUSD | SPXUSD | DAXEUR | EURUSD | XAUUSD | XAGUSD | BRNUSD | ETHUSD | LTCUSD | DSHUSD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `sma_length:sma_20` | 5.0 | 2.5 | 2.8 | 6.8 | -12.9 | -5.3 | -19.2 | 2.3 | 3.0 | 0.7 | 55.3 |
| `sma_length:sma_50` | 5.6 | 4.5 | 8.1 | 10.2 | -12.5 | -9.2 | -15.5 | 3.2 | 15.1 | -2.5 | 27.0 |
| `sma_length:sma_100` | 3.7 | 8.0 | 4.5 | 4.9 | -14.5 | -5.0 | -14.7 | 1.2 | 15.5 | -0.5 | 11.5 |
| `sma_length:sma_200` | 0.6 | 5.2 | -0.4 | 5.1 | -9.6 | -2.3 | -10.2 | 2.1 | 3.3 | -8.6 | 10.9 |
| `entry_fill:close_below_1m` | 3.9 | -0.7 | 3.2 | 7.3 | -10.9 | -11.3 | -17.3 | 6.3 | 15.2 | -1.1 | 34.9 |
| `entry_fill:close_below_5m` | 3.6 | -0.7 | 3.3 | 7.0 | -10.9 | -11.5 | -17.3 | 5.0 | 14.6 | -0.4 | 21.3 |
| `entry_start:start_1000` | 4.4 | 0.1 | 2.9 | 7.3 | -9.4 | -10.5 | -16.8 | 6.2 | 17.2 | 0.2 | 29.7 |
| `entry_start:start_1100` | 4.5 | -0.9 | 2.5 | 7.2 | -11.9 | -10.4 | -16.4 | 5.3 | 16.3 | 1.5 | 31.5 |
| `exit_time:exit_monday_close` | 8.5 | 8.3 | 6.7 | 4.8 | 3.3 | -3.4 | -7.1 | 10.5 | 6.0 | -3.8 | 38.0 |
| `exit_time:exit_wednesday_2255` | 4.1 | 0.1 | 8.3 | 16.2 | -9.3 | -7.1 | -8.2 | 4.9 | 24.6 | -4.3 | 36.4 |
| `trend_filter:daily_above_sma200` | 8.0 | -2.1 | 0.5 | 5.1 | -1.7 | -6.8 | -9.6 | -0.4 | 8.1 | 1.2 | 12.1 |
| `trend_filter:sma40_rising` | 4.4 | -5.1 | -2.6 | 0.9 | -1.7 | -4.0 | 0.8 | 8.8 | 6.6 | 3.4 | 15.4 |
| `rsi_atr_filter:rsi14_lt35` | 4.6 | -0.4 | 1.9 | 4.5 | 1.5 | -1.2 | -5.7 | 5.0 | 2.4 | 2.2 | 1.1 |
| `rsi_atr_filter:rsi14_lt50` | 7.5 | -1.5 | 4.9 | 5.9 | -13.3 | -6.4 | -15.0 | 1.5 | 3.3 | -5.6 | 3.9 |
| `rsi_atr_filter:atr_gt_1.2x_avg20` | 2.7 | 5.9 | 7.3 | 4.6 | 1.5 | -1.1 | -0.0 | -0.5 | 3.8 | 3.5 | 0.4 |
| `stop_loss:stop_1.5atr` | 3.5 | -3.4 | 0.0 | 6.7 | -10.3 | -9.9 | -17.3 | 9.5 | 7.2 | -2.1 | 29.9 |
| `stop_loss:stop_2atr` | 2.3 | -2.4 | 1.8 | 4.9 | -10.8 | -11.5 | -17.4 | 6.3 | 14.4 | -3.4 | 29.3 |
| `stop_loss:max_loss_0.5atr` | 5.0 | -2.1 | -0.3 | 0.5 | -7.5 | -7.5 | -14.4 | 16.5 | 10.5 | -5.3 | -6.5 |
| `short_mirror:short_turnaround` | -4.8 | -0.8 | -3.5 | -1.4 | 1.1 | -6.5 | -4.0 | -6.1 | -5.4 | 5.9 | 14.0 |

## Appendix B. Every variant on every symbol: OOS net % (1% risk; `*` = passes the full improvement bar with a real OOS change)

**ibs**

| Variant | NDXUSD | DJIUSD | SPXUSD | DAXEUR | EURUSD | XAUUSD | XAGUSD | BRNUSD | ETHUSD | LTCUSD | DSHUSD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `entry_threshold:entry_0.05` | 7.3 | -3.7 | 11.5 | 1.9 | 2.2 | -0.6 | -2.2 | -4.1 | -0.7 | 1.9 | 0.9 |
| `entry_threshold:entry_0.15` | 8.9 | 1.9 | 9.8* | 2.4 | 3.7 | 6.6 | 0.2 | -4.3 | 0.0 | 2.7 | -0.9 |
| `entry_threshold:entry_0.20` | 9.4 | 2.0 | 9.7 | 9.1 | 9.9 | 6.8 | 3.7 | -3.8 | 8.1 | 4.6 | -1.1 |
| `exit_threshold:exit_0.4` | 5.8 | 5.6 | 5.9 | -3.6 | 8.1 | 5.8 | -3.7 | -4.5 | -3.5 | 2.3 | 1.8 |
| `exit_threshold:exit_0.6` | 10.2 | 7.7 | 10.5 | 0.3 | 8.2 | 4.8 | -2.7 | -2.0 | -2.0 | 4.4 | 1.5 |
| `day_range_start:range_from_0000ET` | 6.4 | 3.5 | 5.2 | -3.1 | 6.8 | 4.7 | -1.9 | -3.8 | -1.9 | 6.7 | -1.0 |
| `day_range_start:range_from_0930ET` | 7.1 | -0.4 | 8.7* | 7.9 | 10.9 | 7.2 | 0.1 | -2.0 | -4.7 | 3.2 | -1.6 |
| `max_hold:hold_2d` | 5.5 | 6.7* | 3.6 | -3.9 | 0.5 | 5.6 | -4.5 | -5.0 | -2.3 | 2.5 | 1.9 |
| `max_hold:hold_5d` | 5.8 | 6.8* | 5.2 | -1.7 | 4.5 | 4.1 | -2.5 | -4.3 | -2.0 | 3.5 | 1.8 |
| `max_hold:hold_10d` | 5.8 | 2.5 | 5.2 | -1.7 | 4.7 | 4.1 | -2.5 | -4.3 | -2.0 | 3.5 | 1.8 |
| `atr_stop:stop_1.5atr` | 5.5 | 5.7* | 4.6 | -3.3 | 4.9 | 4.0 | -2.8 | -7.6 | -2.2 | 6.5 | 1.8 |
| `atr_stop:stop_2atr` | 3.8 | 5.2* | 2.0 | -5.3 | 4.3 | 4.1 | -1.9 | -6.1 | -4.3 | 6.0 | 1.8 |
| `atr_stop:stop_3atr` | 4.3 | 5.7* | 3.4 | -5.1 | 4.7 | 4.1 | -2.9 | -4.3 | -4.4 | 4.9 | 1.8 |
| `take_profit:tp_1atr` | 4.6 | 4.9 | 5.9 | -1.7 | 4.8 | 2.1 | -3.1 | -4.5 | -3.0 | 2.6 | 1.9 |
| `take_profit:tp_2atr` | 5.9 | 3.7 | 5.4 | -1.7 | 4.9 | 4.0 | -2.5 | -4.3 | -2.0 | 3.5 | 1.8 |
| `take_profit:tp_3atr` | 5.8 | 3.7 | 5.2 | -1.7 | 4.7 | 4.1 | -2.5 | -4.3 | -2.0 | 3.5 | 1.8 |
| `trend_filter:above_sma200` | 8.5 | 6.5 | 9.0 | -2.3 | 5.4 | 4.1 | -2.5 | -5.2 | -5.2 | 4.0 | 0.4 |
| `trend_filter:above_sma50` | 5.5 | 4.1 | 5.5 | 1.1 | 5.3 | 0.8 | -2.1 | -3.9 | -0.9 | 2.6 | -1.5 |
| `short_mirror:short_ibs` | 6.8 | -3.1 | -1.0 | -6.3 | -4.4 | -12.2 | -10.8 | 12.2 | -6.7 | -1.6 | -0.4 |

**range_breakout**

| Variant | NDXUSD | DJIUSD | SPXUSD | DAXEUR | EURUSD | XAUUSD | XAGUSD | BRNUSD | ETHUSD | LTCUSD | DSHUSD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `window:window_0200_0500` | -11.9 | -41.1 | -17.9 | 98.8 | -37.8 | 5.9 | -51.2 | -8.3 | 122.9 | -63.1 | -71.1 |
| `window:window_0600_0900` | 50.4 | 9.4 | 16.1 | 71.4 | -28.5 | -12.2 | -44.2 | -21.8 | 25.3 | -67.7 | -46.0 |
| `window:window_0700_1000` | 23.1 | -12.2 | -5.8 | 44.0 | -24.5 | -5.6 | -51.5 | -12.2 | 12.1 | -61.6 | -62.6 |
| `break_buffer:buffer_0.1atr15` | 6.5 | -51.2 | -18.1 | 25.9 | -23.2 | -11.7 | -45.7 | -34.6 | 76.4 | -49.5 | -56.9 |
| `stop_rule:stop_half_range` | -18.6 | -61.7 | -9.0 | 45.6 | -58.5 | -10.6 | -68.6 | -60.6 | 60.1 | -90.2 | -91.0 |
| `stop_rule:stop_1atr15` | 27.0 | -63.0 | -40.1 | 80.2 | -79.6 | -19.2 | -89.4 | -83.9 | -3.8 | -96.2 | -97.6 |
| `exit_time:exit_1500utc` | 2.7 | -42.0 | -23.5 | 42.9 | -38.5 | -15.3 | -55.8 | -40.3 | 39.6 | -67.7 | -51.4 |
| `exit_time:exit_2100utc` | -22.8 | -45.9 | -39.2 | 15.8 | -16.9 | -6.5 | -51.8 | -27.0 | 105.6 | -61.9 | -54.7 |
| `trend_filter:above_ema200_15m` | 21.9 | -12.3 | 14.6 | 82.2 | -15.1 | 15.3 | -20.5 | -35.0 | 54.2 | -61.7 | -42.3 |
| `trend_filter:above_daily_open` | 71.1 | -35.9 | -11.0 | 78.4 | -31.1 | 36.4 | -37.7 | -53.6 | 80.2 | -57.7 | -45.4 |
| `range_size:min_range_1atr15` | -5.6 | -51.1 | -22.0 | 34.8 | -21.2 | -9.6 | -47.7 | -40.2 | 73.2 | -59.6 | -55.9 |
| `range_size:max_range_4atr15` | -11.7 | -49.7 | -17.9 | 33.4 | -15.8 | -28.9 | -44.6 | -41.7 | 61.5 | -50.7 | -45.2 |
| `prev_day:skip_after_big_day` | -11.2 | -55.6 | -29.2 | 24.1 | -27.3 | -8.3 | -52.0 | -43.0 | 49.0 | -50.6 | -50.3 |
| `reentry:max_2_trades` | 21.7 | -42.9 | -18.4 | 129.9 | -54.0 | -10.0 | -62.1 | -47.4 | 69.9 | -80.8 | -78.0 |
| `entry_delay:delay_5min` | -2.7 | -47.1 | -23.9 | 21.4 | -21.3 | -10.2 | -42.1 | -38.4 | 68.7 | -60.1 | -55.5 |
| `entry_delay:delay_15min` | -16.3 | -45.5 | -36.1 | 46.2 | -23.1 | 0.7 | -38.5 | -28.4 | 58.2 | -58.6 | -57.3 |

**turnaround**

| Variant | NDXUSD | DJIUSD | SPXUSD | DAXEUR | EURUSD | XAUUSD | XAGUSD | BRNUSD | ETHUSD | LTCUSD | DSHUSD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `sma_length:sma_20` | 3.6 | 4.5 | 5.5 | 3.4* | 3.0 | -1.1 | 1.4 | -5.9 | -0.0 | 2.9 | 3.8 |
| `sma_length:sma_50` | 2.6 | 2.8 | 5.0 | 2.3 | -0.2 | 1.0 | 1.9 | -6.1 | -4.5 | 3.1 | 2.1 |
| `sma_length:sma_100` | 4.1 | 5.8 | 0.4 | 0.9 | 1.2 | 1.1 | 0.5 | -8.0 | -7.0 | -3.6 | -1.5 |
| `sma_length:sma_200` | 2.2 | 5.4 | 1.5 | 0.6 | 2.0 | 0.0 | 0.5 | -6.2 | 3.3 | -3.6 | -4.0 |
| `entry_fill:close_below_1m` | 2.9 | 4.4 | 2.4 | 1.3 | -1.1 | 1.1 | 2.2 | -3.0 | -5.8 | 0.5 | 1.5 |
| `entry_fill:close_below_5m` | 3.3 | 4.6 | 2.9 | 1.4 | -1.4 | 1.3 | 2.3 | -3.9 | -5.4 | 1.1 | 1.5 |
| `entry_start:start_1000` | 3.0 | 6.5 | 2.2 | 2.0 | -0.5 | 0.7 | 3.3 | -3.1 | -4.8 | 2.0 | 2.0* |
| `entry_start:start_1100` | 3.0 | 6.1 | 2.3 | 2.2 | 0.3 | 1.0 | 3.3 | -3.6 | -4.4 | 1.9 | 1.4 |
| `exit_time:exit_monday_close` | 3.0 | 3.9 | 2.4 | 2.2 | -1.7 | -0.6 | -1.1 | 1.6 | -1.0 | -1.5 | 1.3 |
| `exit_time:exit_wednesday_2255` | 8.5 | 17.1 | 12.7 | 7.2 | -8.9 | 3.9 | 5.9 | -5.5 | 0.4 | 12.6 | 14.7 |
| `trend_filter:daily_above_sma200` | 1.6 | 1.3 | -0.1 | 0.6 | -1.8 | 1.0 | 4.1 | 0.0 | -5.5 | -1.6 | 2.0 |
| `trend_filter:sma40_rising` | -1.4 | 2.4 | -2.7 | -0.2 | -0.1 | -0.9 | -0.2 | -2.3 | -0.1 | 0.1 | -1.9 |
| `rsi_atr_filter:rsi14_lt35` | -0.3 | 2.6 | -0.7 | 0.3 | 0.3 | 1.1 | -0.5 | -1.9 | 2.6 | 1.2 | 1.4 |
| `rsi_atr_filter:rsi14_lt50` | 0.4 | 4.0 | 0.2 | 1.4 | -0.1 | 0.4 | 2.3 | 0.8 | -3.5 | 5.6 | 5.9* |
| `rsi_atr_filter:atr_gt_1.2x_avg20` | 0.8 | -1.4 | 0.1 | 1.5 | -0.1 | -1.2 | -0.6 | 0.2 | -1.4 | -0.1 | -0.5 |
| `stop_loss:stop_1.5atr` | 0.8 | 7.1 | 2.0 | 1.7 | -1.2 | 0.8 | 2.2 | -3.8 | -5.8 | 1.9 | 1.3 |
| `stop_loss:stop_2atr` | 2.2 | 7.0 | 2.6 | 0.7 | -1.2 | 0.8 | 3.0 | -3.1 | -4.9 | 1.2 | 2.0* |
| `stop_loss:max_loss_0.5atr` | 3.6 | 4.7 | 0.1 | 0.0 | -5.4 | 1.1 | 1.1 | -3.1 | -6.7 | -4.9 | -2.7 |
| `short_mirror:short_turnaround` | -5.3 | -2.1 | -7.0 | -6.9 | -2.8 | -13.2 | -11.3 | 7.0 | 2.3 | 7.2 | 11.9 |

