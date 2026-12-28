# NY First-15-Minute Box + 1m FVG: New Filters Tested on the 10 Gate-Passing Cells, 11 Symbols

**Follow-up to `results/REPORT_SIX_INDICATOR_STRATEGIES_11SYMBOLS.md` (commit `8739039`). Arian asked: on the ROBUST and PROMISING configs, add new filters from trading knowledge and backtest whether the result gets better. This report takes the 10 gate-passing cells (8 ROBUST, 2 PROMISING) with their exact six-study configs, adds 10 filter families with 33 fixed variants (29 entry filters, 4 exit rules), selects on IS only, checks the holdout once per variant and reports every variant, passing or failing. Same data, costs, splits and gates as the repo.**

## 0. Scope, discipline and headline

- **Cells:** the 10 NY-box cells that passed the gates in the six-indicator study: ROBUST DAXEUR 3m/5m/15m, NDXUSD 3m/5m/15m, DJIUSD 15m, BRNUSD 15m; PROMISING LTCUSD 15m, XAUUSD 15m. Each keeps its exact six-study config (section 1). Nothing else in the strategy changes.
- **Filters:** 10 families, 33 variants (section 2). Each rule is a simple condition with 1-2 parameters, stated in words and numbers. Every variant was fixed before the holdout was looked at.
- **Rows tested:** 10 base rows + 330 filter rows (10 cells x 33 variants) = 340 rows, all in `results/nybox_filters/nybox_filters_matrix.csv` with IS and OOS numbers. OOS is reported for every variant, winners and failures.
- **Selection:** per cell and filter family the variant is chosen on IS only (2021-01-01..2024-06-30), with the same rule as the six-indicator study. The holdout 2024-07-01..2025-12-30 is used once per variant, for reporting and for the improvement test.
- **Headline:** 30 of 330 filter rows pass the full improvement bar with a real OOS change; 4 more pass the bar only because the filter changes nothing on OOS (no-op). The IS-chosen variant of each family passes in 13 of 100 cell-family pairs (bar: 16). The single best filter chosen on IS passes in 3 of 10 cells; in 6 cells another filter passes while the IS-best fails.
- **Pooled over the 10 cells, OOS, 1% risk:** base 195.47% net; best-on-IS filter selection 162.13%; best passing filter per cell 149.13%. At 0.05% risk: base 5.73%, best-on-IS 5.08%, best passing 4.82%. Filtering removed trades that were worth more than the trades it removed: the aggregate OOS return is lower, not higher.
- **Plain verdict:** the filter set does not give a reliable improvement. A small number of single filters hold OOS on single cells (mostly time-of-day cutoffs, breakeven/trail exits, the VWAP side, the ADX >= 20 regime and the no-new-entry-after-15:00 rule), but the gain is small (median about +1 to +3 pp OOS net), the IS-selected best filter fails OOS in 7 of 10 cells, and the pooled portfolio earns less than the unfiltered base. What holds up is listed in section 6; the rest is IS luck.

## 1. Base cells and method

Base cells, exact six-study configs and numbers. `WF six` is the walk-forward of the six-indicator study (in-fold config choice), `WF fixed` is the same base rule tested unchanged in the four 6-month fold windows (2022H2, 2023H1, 2023H2, 2024H1). OOS figures are at 1% risk unless marked 0.05%.

| Cell | Gate | Base config (six study) | IS tr | IS net % | IS PF | IS DD % | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS worst day % | WF six | WF fixed | Stability (six) | MC P12 | 0.05% OOS net % | 0.05% OOS DD % |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BRNUSD_15m | ROBUST | `min_gap_atr=0.1;stop=box_opposite;buffer=0.1;tp=box_height` | 684 | 68.83% | 1.404 | 7.60% | 312 | 19.60% | 1.332 | 65.4 | 5.64% | 1.19% | 3/4 | 3/4 | 85.7% | 0.007 | 0.92% | 0.29% |
| DAXEUR_3m | ROBUST | `min_gap_atr=0.0;stop=box_opposite;buffer=0.1;tp=1:2` | 876 | 164.32% | 1.278 | 9.30% | 377 | 95.23% | 1.529 | 54.6 | 7.74% | 1.09% | 4/4 | 4/4 | 100.0% | 0.162 | 3.50% | 0.40% |
| DAXEUR_5m | ROBUST | `min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=box_height` | 855 | 88.43% | 1.268 | 9.37% | 369 | 100.13% | 1.858 | 68.8 | 5.84% | 1.07% | 4/4 | 4/4 | 100.0% | 0.000 | 3.57% | 0.30% |
| DAXEUR_15m | ROBUST | `min_gap_atr=0.0;stop=box_opposite;buffer=0.1;tp=box_height` | 708 | 78.07% | 1.471 | 5.84% | 317 | 58.42% | 2.102 | 70.3 | 2.96% | 1.05% | 3/4 | 3/4 | 100.0% | 0.000 | 2.35% | 0.15% |
| DJIUSD_15m | ROBUST | `min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=box_height` | 715 | 46.59% | 1.227 | 9.67% | 304 | 25.80% | 1.377 | 60.2 | 6.24% | 1.05% | 3/4 | 3/4 | 100.0% | 0.015 | 1.18% | 0.32% |
| NDXUSD_3m | ROBUST | `min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=1:3` | 884 | 343.02% | 1.462 | 7.12% | 379 | 71.57% | 1.402 | 54.1 | 10.31% | 1.04% | 3/4 | 4/4 | 100.0% | 0.262 | 2.84% | 0.54% |
| NDXUSD_5m | ROBUST | `min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=1:3` | 865 | 323.54% | 1.500 | 8.51% | 372 | 50.97% | 1.340 | 55.4 | 10.81% | 1.04% | 4/4 | 4/4 | 100.0% | 0.232 | 2.16% | 0.57% |
| NDXUSD_15m | ROBUST | `min_gap_atr=0.1;stop=gap_far;buffer=0.1;tp=1:2` | 705 | 1,146.99% | 1.591 | 8.44% | 294 | 200.73% | 1.756 | 51.7 | 10.07% | 1.36% | 3/4 | 4/4 | 85.7% | 0.137 | 5.81% | 0.53% |
| LTCUSD_15m | PROMISING | `min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=box_height` | 1045 | 98.78% | 1.250 | 10.64% | 435 | 77.52% | 1.761 | 75.4 | 6.07% | 1.40% | 2/4 | 2/4 | 100.0% | 0.002 | 2.95% | 0.31% |
| XAUUSD_15m | PROMISING | `min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=box_height` | 698 | 40.72% | 1.289 | 7.01% | 302 | 23.86% | 1.439 | 58.3 | 3.64% | 1.09% | 2/4 | 3/4 | 85.7% | 0.002 | 1.09% | 0.18% |

**Method (identical to the six-indicator study; see its section 1 for the full text):**

- **Data and costs:** Dukascopy 1-minute bid bars, 2021-01-01..2025-12-30, 24-hour UTC days; half spread per side, 4.20 USD/lot round-trip commission on FX/metals, zero on indices/oil/crypto, 0.015%/day swap; 1% of 10,000 USD risked between entry and stop, fractional units, compounded; stop checked before target inside a bar; flat at the session-end bar at the latest. 0.05% risk is a re-compounded curve from the same trade R list (`pnl = R x 0.0005 x live equity`).
- **Split:** IS 2021-01-01..2024-06-30 (picks every variant and every selection); holdout (OOS) 2024-07-01..2025-12-30.
- **Filter application (no look-ahead):** the entry signal is unchanged. The detector is a line-for-line copy of the six-study NY-box detector plus four metadata fields per candidate (signal bar, gap far side, box high, box low); the base run reproduces the six-study trades exactly (R arrays equal to 0.0, trade counts, IS/OOS net, PF, DD and worst day equal; all 10 checks pass). Entry filters only block candidates. Every feature uses data closed before the entry bar k: the last closed 1H/4H/15m bar at or before the entry-bar open, the close of bar k-1 for VWAP, the signal bar m (closed before the fill bar), the box (closed at 09:45 ET at the latest), the previous UTC day's levels, or the daily open. Session and clock filters use New York time with DST (`America/New_York`). Missing indicator values: a directional condition fails (conservative); a 'skip if extreme' condition keeps the bar when its history is too short.
- **Entry filter mechanics:** block the candidate; the base simulator then runs on the remaining candidates (one per day, skipped if the previous trade is still open). Exit filters change only the exit. Stop that is active at a bar open is checked first; breakeven/trailing stop updates use the bar high/low and apply from the next bar; the time stop closes at the close of the bar X bars after the entry bar if neither stop nor target was hit by then.
- **IS selection (per cell and family, IS only):** highest `score_prop = net% - 3*max(0,DD-8) - 3*max(0,worstday-4)` among IS-valid variants (>=30 IS trades, final equity > 0, max DD < 12%, worst day < 5%, zero 5%-breach days); if none valid, the best with >=30 IS trades; if none, the best by trades. The 'best filter on IS' is the same rule across all families of that cell.
- **Gate label of a filter row (same definitions as the six study):** `ROBUST` = IS-valid, IS net > 0, OOS net > 0, OOS trades >= 30, OOS prop pass, walk-forward >= 3 of 4 fold windows positive with the fixed rule, family-stable, MC P12 <= 0.50; `PROMISING` = the same OOS conditions with walk-forward >= 2 or stable; otherwise `WEAK`, `FAIL_OOS`, `FAIL_PROP_OOS`, `FAIL_IS`, `FAIL_PROP`.
- **Walk-forward for a filter (fixed rule):** the same four anchored 6-month test windows as the six study (2022H2, 2023H1, 2023H2, 2024H1); a fold counts when the fixed filtered rule has positive net and at least 1 trade in the test window. In-fold re-selection over {base} + all entry filters is also reported (section 4).
- **Neighbour stability for a filter:** all variants of the same family (at least 2); stable when >= 60% are positive on IS and >= 60% positive on OOS (net > 0 and trades > 0) and the filtered variant's own OOS net is positive.
- **Monte Carlo:** 1,000 bootstrap resamples of the OOS trade R list at 1% risk, same seed as the six study for that cell (cell seed + 77); P12 = share of resamples with max DD >= 12%.
- **Improvement bar (all must hold):** IS-valid and IS net > 0; OOS net >= base OOS net; OOS PF >= base OOS PF; OOS trades >= 30; OOS max DD <= base OOS max DD; OOS worst day <= base OOS worst day; OOS prop pass (net > 0, DD < 12%, worst day < 5%, zero breach days); walk-forward >= 3 of 4; family-stable; MC P12 <= 0.50. **Real improvement** = bar passed AND the filter changes at least one OOS trade outcome (blocked trades > 0, or the OOS net/PF/DD changes; otherwise it is a no-op). `PASS` in the tables means real improvement.

## 2. Filters tried: rules in words and numbers

All 33 variants. `time_60m` is 4 bars on 15m, 12 bars on 5m and 20 bars on 3m; `time_120m` is 8/24/40 bars.

| # | Family | Variant | Kind | Rule (words) | Numbers / parameters |
|---:|---|---|---|---|---|
| 1 | htf_trend | `h1_above_ema50` | entry | Long only if the last closed 1H close is above the 1H EMA50; short only if it is below. | `tf=1H;ema=50;rule=price_vs_ema` |
| 2 | htf_trend | `h4_above_ema200` | entry | Long only if the last closed 4H close is above the 4H EMA200; short only if it is below. | `tf=4H;ema=200;rule=price_vs_ema` |
| 3 | htf_trend | `h1_ema50_slope` | entry | Long only if the 1H EMA50 is higher than 3 closed 1H bars earlier; short only if it is lower. | `tf=1H;ema=50;slope_lag=3` |
| 4 | vwap_side | `ny_vwap` | entry | Long only if the close of the bar before entry is above the New York session VWAP (from 09:30 ET); short only if it is below. | `session=ny_open_0930ET` |
| 5 | vwap_side | `utc_vwap` | entry | Long only if the close of the bar before entry is above the 00:00 UTC session VWAP; short only if it is below. | `session=00utc` |
| 6 | box_size | `box_mid50_w20` | entry | Trade only when the box range is between the 25th and 75th percentile of the box ranges of the previous 20 sessions. | `window=20;sessions;lo_q=0.25;hi_q=0.75` |
| 7 | box_size | `box_mid50_w60` | entry | Trade only when the box range is between the 25th and 75th percentile of the box ranges of the previous 60 sessions. | `window=60;sessions;lo_q=0.25;hi_q=0.75` |
| 8 | fvg_quality | `disp_body_0.5` | entry | FVG bar body (absolute close minus open) must be at least 0.5 x ATR14 of the entry TF at the signal bar. | `measure=signal_body;min=0.5xATR` |
| 9 | fvg_quality | `disp_body_0.75` | entry | FVG bar body (absolute close minus open) must be at least 0.75 x ATR14 of the entry TF at the signal bar. | `measure=signal_body;min=0.75xATR` |
| 10 | fvg_quality | `gap_0.5atr` | entry | FVG gap must be at least 0.5 x ATR14 of the entry TF at the signal bar. | `measure=gap;min=0.5xATR` |
| 11 | fvg_quality | `break_0.25atr` | entry | Breakout close must be beyond the box edge by at least 0.25 x ATR14 at the signal bar. | `measure=break_close;min=0.25xATR` |
| 12 | fvg_quality | `break_0.5atr` | entry | Breakout close must be beyond the box edge by at least 0.5 x ATR14 at the signal bar. | `measure=break_close;min=0.5xATR` |
| 13 | dow | `no_fri` | entry | Skip trades on Friday. | `weekday=Fri` |
| 14 | dow | `no_mon` | entry | Skip trades on Monday. | `weekday=Mon` |
| 15 | dow | `no_fri_mon` | entry | Skip trades on Friday and Monday. | `weekday=Fri,Mon` |
| 16 | dow | `gap_day_0.25` | entry | Skip the first session after a break of 2 or more calendar days when its open is 0.25 x daily ATR14 or more away from the previous session close. | `after_break_ge=2d;open_gap_min=0.25xATR14d` |
| 17 | regime | `adx15_ge20` | entry | Trade only when 15m ADX(14) at the last closed 15m bar before entry is 20 or more. | `adx14_15m>=20` |
| 18 | regime | `adx15_ge25` | entry | Trade only when 15m ADX(14) at the last closed 15m bar before entry is 25 or more. | `adx14_15m>=25` |
| 19 | regime | `adx15_lt20` | entry | Trade only when 15m ADX(14) at the last closed 15m bar before entry is below 20. | `adx14_15m<20` |
| 20 | regime | `atr_prev_lt_q75` | entry | Trade only when the previous day's daily ATR14 is below its 75th percentile of the 60 sessions before that day. | `daily_ATR14_prev<q75_60d` |
| 21 | confluence | `room_pdh_0.5` | entry | Long only if the previous-day high is at least 0.5 x ATR15 above the fill; short only if the previous-day low is at least 0.5 x ATR15 below the fill. | `side=prev_day_HL;room_min=0.5xATR15` |
| 22 | confluence | `room_pdh_1.0` | entry | Long only if the previous-day high is at least 1.0 x ATR15 above the fill; short only if the previous-day low is at least 1.0 x ATR15 below the fill. | `side=prev_day_HL;room_min=1.0xATR15` |
| 23 | confluence | `break_pdh` | entry | Long only if the signal bar close is above the previous-day high; short only if it is below the previous-day low. | `side=prev_day_HL;rule=close_beyond` |
| 24 | confluence | `prev_open_side` | entry | Long only if the fill is above the previous-day open; short only if the fill is below it. | `side=prev_day_open` |
| 25 | confluence | `round_room_0.5` | entry | Long only if the next round number above the fill is at least 0.5 x ATR15 away; short only if the next round number below is at least 0.5 x ATR15 away. | `side=round_number;room_min=0.5xATR15;step=symbol_round_step` |
| 26 | time | `before_1400` | entry | Take only entries whose entry bar starts before 14:00 ET. | `entry_bar_start<14:00ET` |
| 27 | time | `before_1500` | entry | Take only entries whose entry bar starts before 15:00 ET (skip new entries in the last hour). | `entry_bar_start<15:00ET` |
| 28 | cost_guard | `costR_le_0.05` | entry | Skip when the round-trip cost (spread + commission) is more than 0.05R of the stop distance. | `max_cost_R=0.05` |
| 29 | cost_guard | `costR_le_0.08` | entry | Skip when the round-trip cost (spread + commission) is more than 0.08R of the stop distance. | `max_cost_R=0.08` |
| 30 | exit | `be_0.5R` | exit | After a bar reaches +0.5R favourable, move the stop to the entry price from the next bar on. | `trigger=0.5R;stop=entry` |
| 31 | exit | `trail_1R` | exit | After a bar reaches +1R favourable, trail the stop 1R behind the best high/low (never worse than entry). | `trigger=1R;distance=1R;stop>=entry` |
| 32 | exit | `time_60m` | exit | Close at the close of the bar 60 minutes after the entry bar (4 bars on this TF) if neither stop nor target was hit. | `max_minutes=60;bars=4` |
| 33 | exit | `time_120m` | exit | Close at the close of the bar 120 minutes after the entry bar (8 bars on this TF) if neither stop nor target was hit. | `max_minutes=120;bars=8` |

**What was dropped from Arian's list and why:**

- **Item 5, volume (breakout candle tick volume >= 1.5x the 20-bar average): dropped.** The Dukascopy files have no volume column. The only proxy in the repo is the number of 1-minute rows inside a bar; it is constant in practice (mean / standard deviation: NDXUSD 15m 15.00 / 0.05, DAXEUR 5m 5.00 / 0.02, XAUUSD 15m 15.00 / 0.03, LTCUSD 15m 14.99 / 0.25), so a volume filter cannot separate bars. The FVG body-displacement filter covers 'strong breakout bar' instead.
- **Item 9, 'only the first trade of the day': dropped.** The base NY-box detector already emits at most one setup per day per symbol, so the rule is identical to the base (no-op by construction). The other two time rules (before 14:00 ET, before 15:00 ET) are tested.
- **Item 10, opening range vs recent average: merged into box size.** The first-15-minute box is the opening range of the NY session; the box-size percentile filter (box_mid50) is the same idea measured against the previous 20/60 sessions.
- Everything else in the list maps to a family: 1 trend, 2 VWAP, 3 box size, 4 FVG quality, 6 day of week / weekend gap, 7 ADX and ATR percentile, 8 previous-day high/low, previous-day open and round numbers, 9 time, 11 cost guard, 12 exit rules.

## 3. Results by filter family

Each subsection shows (a) the variant chosen on IS for that family in each of the 10 cells with its IS and OOS numbers and whether it passes the bar, and (b) the variant-level aggregate over the 10 cells (every variant, including failures; the full per-cell IS/OOS matrix of all 33 variants is in Appendix A and B and in the CSV).

### 1. Higher-timeframe trend alignment (Arian item 1)

Variants: 3. IS-chosen variant passes the bar in 0 of 10 cells (real improvement 0); over all variant rows 1 of 30 pass with a real OOS change (1 pass the bar including no-ops). Mean OOS net change of the IS-chosen variant: -27.14 pp.

| Cell | IS-chosen variant | IS net % (tr) | IS PF | OOS net % | Base OOS % | Δ net pp | OOS PF | Base PF | OOS DD % | Base DD % | WF | Stab % | MC P12 | Gate | Bar |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| BRNUSD_15m | `h1_above_ema50` | 67.35% (492) | 1.704 | 12.44% | 19.60% | -7.16 | 1.309 | 1.332 | 5.17% | 5.64% | 3/4 | 100% | 0.008 | ROBUST | NET,PF |
| DAXEUR_3m | `h4_above_ema200` | 59.92% (471) | 1.264 | 40.15% | 95.23% | -55.08 | 1.495 | 1.529 | 10.73% | 7.74% | 4/4 | 100% | 0.091 | ROBUST | NET,PF,DD |
| DAXEUR_5m | `h1_above_ema50` | 57.63% (564) | 1.304 | 52.68% | 100.13% | -47.45 | 1.795 | 1.858 | 6.52% | 5.84% | 4/4 | 100% | 0.000 | ROBUST | NET,PF,DD |
| DAXEUR_15m | `h4_above_ema200` | 44.99% (387) | 1.571 | 24.16% | 58.42% | -34.26 | 1.862 | 2.102 | 2.73% | 2.96% | 4/4 | 100% | 0.000 | ROBUST | NET,PF |
| DJIUSD_15m | `h1_ema50_slope` | 34.81% (486) | 1.299 | 24.46% | 25.80% | -1.33 | 1.652 | 1.377 | 5.32% | 6.24% | 4/4 | 100% | 0.000 | ROBUST | NET |
| NDXUSD_3m | `h1_above_ema50` | 215.62% (580) | 1.598 | 49.74% | 71.57% | -21.83 | 1.459 | 1.402 | 7.49% | 10.31% | 4/4 | 100% | 0.130 | ROBUST | NET |
| NDXUSD_5m | `h4_above_ema200` | 160.08% (470) | 1.622 | 36.83% | 50.97% | -14.14 | 1.496 | 1.340 | 6.94% | 10.81% | 4/4 | 100% | 0.055 | ROBUST | NET |
| NDXUSD_15m | `h1_above_ema50` | 618.71% (557) | 1.614 | 165.32% | 200.73% | -35.40 | 1.850 | 1.756 | 9.57% | 10.07% | 4/4 | 100% | 0.076 | ROBUST | NET |
| LTCUSD_15m | `h1_above_ema50` | 60.93% (692) | 1.294 | 29.96% | 77.52% | -47.56 | 1.431 | 1.761 | 4.23% | 6.07% | 2/4 | 100% | 0.011 | PROMISING | NET,PF,WF |
| XAUUSD_15m | `h4_above_ema200` | 46.94% (386) | 1.720 | 16.70% | 23.86% | -7.15 | 1.590 | 1.439 | 2.32% | 3.64% | 4/4 | 100% | 0.000 | ROBUST | NET |

| Variant | Cells OOS changed | Cells OOS net >= base | Cells OOS PF >= base | Cells IS net >= base | Cells PASS | Median OOS Δ net pp | Mean OOS net % | Mean IS net % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `h1_above_ema50` | 10/10 | 1/10 | 5/10 | 0/10 | 1/10 | -21.23 | 48.05% | 135.62% |
| `h4_above_ema200` | 10/10 | 0/10 | 6/10 | 1/10 | 0/10 | -34.68 | 33.97% | 101.37% |
| `h1_ema50_slope` | 10/10 | 0/10 | 7/10 | 0/10 | 0/10 | -26.87 | 47.63% | 111.25% |

**Read:** Trend alignment cuts many trades and lowers OOS net on 9 of 10 cells (mean selected OOS change -27.14 pp). Only DJIUSD 15m with the 1H EMA50 rule passes. Not worth keeping.

### 2. Session VWAP side (Arian item 2)

Variants: 2. IS-chosen variant passes the bar in 2 of 10 cells (real improvement 2); over all variant rows 4 of 20 pass with a real OOS change (4 pass the bar including no-ops). Mean OOS net change of the IS-chosen variant: -4.54 pp.

| Cell | IS-chosen variant | IS net % (tr) | IS PF | OOS net % | Base OOS % | Δ net pp | OOS PF | Base PF | OOS DD % | Base DD % | WF | Stab % | MC P12 | Gate | Bar |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| BRNUSD_15m | `ny_vwap` | 67.07% (661) | 1.408 | 21.51% | 19.60% | +1.91 | 1.385 | 1.332 | 5.64% | 5.64% | 3/4 | 100% | 0.007 | ROBUST | PASS |
| DAXEUR_3m | `ny_vwap` | 136.10% (828) | 1.264 | 89.86% | 95.23% | -5.37 | 1.535 | 1.529 | 7.74% | 7.74% | 4/4 | 100% | 0.134 | ROBUST | NET |
| DAXEUR_5m | `ny_vwap` | 73.96% (816) | 1.245 | 91.55% | 100.13% | -8.58 | 1.835 | 1.858 | 5.84% | 5.84% | 4/4 | 100% | 0.001 | ROBUST | NET,PF |
| DAXEUR_15m | `ny_vwap` | 71.27% (678) | 1.463 | 56.14% | 58.42% | -2.28 | 2.103 | 2.102 | 3.34% | 2.96% | 3/4 | 100% | 0.000 | ROBUST | NET,DD |
| DJIUSD_15m | `ny_vwap` | 50.27% (679) | 1.261 | 25.09% | 25.80% | -0.71 | 1.374 | 1.377 | 6.08% | 6.24% | 4/4 | 100% | 0.026 | ROBUST | NET,PF |
| NDXUSD_3m | `ny_vwap` | 326.31% (822) | 1.488 | 63.63% | 71.57% | -7.95 | 1.388 | 1.402 | 9.59% | 10.31% | 4/4 | 100% | 0.254 | ROBUST | NET,PF |
| NDXUSD_5m | `ny_vwap` | 319.71% (807) | 1.537 | 53.51% | 50.97% | +2.55 | 1.376 | 1.340 | 11.13% | 10.81% | 4/4 | 100% | 0.227 | ROBUST | DD |
| NDXUSD_15m | `ny_vwap` | 1,071.65% (673) | 1.595 | 204.91% | 200.73% | +4.18 | 1.787 | 1.756 | 10.07% | 10.07% | 4/4 | 100% | 0.119 | ROBUST | PASS |
| LTCUSD_15m | `utc_vwap` | 86.00% (837) | 1.311 | 53.27% | 77.52% | -24.25 | 1.664 | 1.761 | 5.23% | 6.07% | 2/4 | 100% | 0.002 | PROMISING | NET,PF,WF |
| XAUUSD_15m | `utc_vwap` | 40.10% (599) | 1.341 | 18.98% | 23.86% | -4.87 | 1.402 | 1.439 | 2.71% | 3.64% | 3/4 | 100% | 0.005 | ROBUST | NET,PF |

| Variant | Cells OOS changed | Cells OOS net >= base | Cells OOS PF >= base | Cells IS net >= base | Cells PASS | Median OOS Δ net pp | Mean OOS net % | Mean IS net % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `ny_vwap` | 10/10 | 4/10 | 6/10 | 1/10 | 3/10 | -1.49 | 70.10% | 224.25% |
| `utc_vwap` | 10/10 | 2/10 | 4/10 | 0/10 | 1/10 | -13.08 | 57.08% | 186.93% |

**Read:** The most consistent family: 4 of 20 variant rows pass and the IS-chosen variant passes in 2 of 10 cells (BRNUSD 15m, XAUUSD 15m). The gains are small (+0.3 to +1.9 pp).

### 3. Box size (Arian items 3 and 10)

Variants: 2. IS-chosen variant passes the bar in 0 of 10 cells (real improvement 0); over all variant rows 0 of 20 pass with a real OOS change (0 pass the bar including no-ops). Mean OOS net change of the IS-chosen variant: -45.39 pp.

| Cell | IS-chosen variant | IS net % (tr) | IS PF | OOS net % | Base OOS % | Δ net pp | OOS PF | Base PF | OOS DD % | Base DD % | WF | Stab % | MC P12 | Gate | Bar |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| BRNUSD_15m | `box_mid50_w20` | 39.48% (349) | 1.534 | 7.44% | 19.60% | -12.16 | 1.234 | 1.332 | 4.32% | 5.64% | 3/4 | 100% | 0.013 | ROBUST | NET,PF |
| DAXEUR_3m | `box_mid50_w20` | 61.40% (454) | 1.250 | 45.50% | 95.23% | -49.73 | 1.629 | 1.529 | 5.40% | 7.74% | 2/4 | 100% | 0.031 | FAIL_PROP | IS,NET,WF |
| DAXEUR_5m | `box_mid50_w20` | 32.95% (443) | 1.220 | 24.82% | 100.13% | -75.31 | 1.515 | 1.858 | 6.48% | 5.84% | 2/4 | 100% | 0.003 | PROMISING | NET,PF,DD,WF |
| DAXEUR_15m | `box_mid50_w60` | 42.93% (341) | 1.656 | 25.05% | 58.42% | -33.37 | 2.092 | 2.102 | 2.98% | 2.96% | 4/4 | 100% | 0.000 | ROBUST | NET,PF,DD |
| DJIUSD_15m | `box_mid50_w60` | 24.80% (373) | 1.249 | 7.35% | 25.80% | -18.45 | 1.228 | 1.377 | 4.47% | 6.24% | 3/4 | 100% | 0.017 | ROBUST | NET,PF |
| NDXUSD_3m | `box_mid50_w60` | 147.08% (444) | 1.598 | 28.68% | 71.57% | -42.89 | 1.404 | 1.402 | 10.44% | 10.31% | 4/4 | 100% | 0.127 | ROBUST | NET,DD |
| NDXUSD_5m | `box_mid50_w20` | 122.88% (430) | 1.594 | 26.34% | 50.97% | -24.63 | 1.407 | 1.340 | 7.35% | 10.81% | 4/4 | 100% | 0.088 | ROBUST | NET |
| NDXUSD_15m | `box_mid50_w20` | 365.79% (349) | 1.848 | 62.67% | 200.73% | -138.06 | 1.641 | 1.756 | 10.25% | 10.07% | 4/4 | 100% | 0.083 | ROBUST | NET,PF,DD |
| LTCUSD_15m | `box_mid50_w20` | 72.42% (528) | 1.479 | 35.23% | 77.52% | -42.29 | 1.716 | 1.761 | 5.87% | 6.07% | 4/4 | 100% | 0.000 | ROBUST | NET,PF |
| XAUUSD_15m | `box_mid50_w60` | 17.65% (353) | 1.266 | 6.86% | 23.86% | -16.99 | 1.255 | 1.439 | 5.12% | 3.64% | 3/4 | 100% | 0.010 | ROBUST | NET,PF,DD |

| Variant | Cells OOS changed | Cells OOS net >= base | Cells OOS PF >= base | Cells IS net >= base | Cells PASS | Median OOS Δ net pp | Mean OOS net % | Mean IS net % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `box_mid50_w20` | 10/10 | 0/10 | 4/10 | 0/10 | 0/10 | -34.61 | 28.68% | 91.14% |
| `box_mid50_w60` | 10/10 | 0/10 | 4/10 | 0/10 | 0/10 | -38.13 | 26.44% | 82.51% |

**Read:** No row passes (0/20). Removing small or large box days removes winners: the IS-chosen variant lowers OOS net in all 10 cells (mean -45.39 pp). Not worth keeping.

### 4. FVG quality and breakout displacement (Arian item 4)

Variants: 5. IS-chosen variant passes the bar in 2 of 10 cells (real improvement 2); over all variant rows 3 of 50 pass with a real OOS change (3 pass the bar including no-ops). Mean OOS net change of the IS-chosen variant: -2.60 pp.

| Cell | IS-chosen variant | IS net % (tr) | IS PF | OOS net % | Base OOS % | Δ net pp | OOS PF | Base PF | OOS DD % | Base DD % | WF | Stab % | MC P12 | Gate | Bar |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| BRNUSD_15m | `break_0.25atr` | 65.85% (671) | 1.411 | 15.72% | 19.60% | -3.88 | 1.280 | 1.332 | 5.64% | 5.64% | 3/4 | 100% | 0.025 | ROBUST | NET,PF |
| DAXEUR_3m | `break_0.25atr` | 151.00% (852) | 1.273 | 92.38% | 95.23% | -2.85 | 1.539 | 1.529 | 7.74% | 7.74% | 4/4 | 100% | 0.142 | ROBUST | NET |
| DAXEUR_5m | `break_0.25atr` | 78.96% (823) | 1.256 | 91.12% | 100.13% | -9.02 | 1.832 | 1.858 | 5.84% | 5.84% | 4/4 | 100% | 0.001 | ROBUST | NET,PF |
| DAXEUR_15m | `break_0.25atr` | 68.67% (683) | 1.443 | 54.65% | 58.42% | -3.77 | 2.085 | 2.102 | 2.96% | 2.96% | 3/4 | 100% | 0.000 | ROBUST | NET,PF |
| DJIUSD_15m | `break_0.25atr` | 40.18% (686) | 1.210 | 25.73% | 25.80% | -0.07 | 1.396 | 1.377 | 6.24% | 6.24% | 3/4 | 100% | 0.006 | ROBUST | NET |
| NDXUSD_3m | `break_0.5atr` | 299.30% (804) | 1.473 | 77.44% | 71.57% | +5.87 | 1.520 | 1.402 | 9.17% | 10.31% | 4/4 | 100% | 0.125 | ROBUST | PASS |
| NDXUSD_5m | `break_0.25atr` | 267.07% (840) | 1.468 | 40.90% | 50.97% | -10.07 | 1.296 | 1.340 | 11.23% | 10.81% | 4/4 | 100% | 0.260 | ROBUST | NET,PF,DD |
| NDXUSD_15m | `break_0.25atr` | 990.86% (688) | 1.580 | 207.92% | 200.73% | +7.19 | 1.786 | 1.756 | 10.07% | 10.07% | 4/4 | 100% | 0.117 | ROBUST | PASS |
| LTCUSD_15m | `break_0.5atr` | 102.54% (921) | 1.365 | 74.90% | 77.52% | -2.62 | 2.051 | 1.761 | 4.08% | 6.07% | 3/4 | 100% | 0.000 | ROBUST | NET |
| XAUUSD_15m | `break_0.25atr` | 36.74% (667) | 1.286 | 17.03% | 23.86% | -6.83 | 1.351 | 1.439 | 3.12% | 3.64% | 3/4 | 100% | 0.006 | ROBUST | NET,PF |

| Variant | Cells OOS changed | Cells OOS net >= base | Cells OOS PF >= base | Cells IS net >= base | Cells PASS | Median OOS Δ net pp | Mean OOS net % | Mean IS net % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `disp_body_0.5` | 10/10 | 0/10 | 5/10 | 0/10 | 0/10 | -42.98 | 22.80% | 63.49% |
| `disp_body_0.75` | 10/10 | 0/10 | 6/10 | 0/10 | 0/10 | -45.84 | 14.97% | 32.37% |
| `gap_0.5atr` | 10/10 | 0/10 | 5/10 | 0/10 | 0/10 | -40.91 | 17.41% | 57.02% |
| `break_0.25atr` | 10/10 | 2/10 | 5/10 | 0/10 | 2/10 | -3.31 | 69.74% | 208.93% |
| `break_0.5atr` | 10/10 | 2/10 | 4/10 | 1/10 | 1/10 | -8.46 | 63.26% | 182.81% |

**Read:** Only the breakout-close distance beyond the box edge passes, on NDXUSD 3m (break >= 0.5 ATR: +5.87 pp; >= 0.25 ATR: +3.74 pp) and NDXUSD 15m (break >= 0.25 ATR: +7.19 pp). Body displacement and gap >= 0.5 ATR pass nowhere.

### 5. Day of week and first session after a weekend gap (Arian item 6)

Variants: 4. IS-chosen variant passes the bar in 2 of 10 cells (real improvement 2); over all variant rows 3 of 40 pass with a real OOS change (3 pass the bar including no-ops). Mean OOS net change of the IS-chosen variant: -3.12 pp.

| Cell | IS-chosen variant | IS net % (tr) | IS PF | OOS net % | Base OOS % | Δ net pp | OOS PF | Base PF | OOS DD % | Base DD % | WF | Stab % | MC P12 | Gate | Bar |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| BRNUSD_15m | `gap_day_0.25` | 63.05% (650) | 1.399 | 21.25% | 19.60% | +1.65 | 1.394 | 1.332 | 5.90% | 5.64% | 3/4 | 100% | 0.004 | ROBUST | DD |
| DAXEUR_3m | `gap_day_0.25` | 150.58% (846) | 1.272 | 89.05% | 95.23% | -6.18 | 1.511 | 1.529 | 7.74% | 7.74% | 4/4 | 100% | 0.174 | ROBUST | NET,PF |
| DAXEUR_5m | `no_mon` | 82.61% (684) | 1.330 | 67.40% | 100.13% | -32.73 | 1.772 | 1.858 | 7.55% | 5.84% | 4/4 | 100% | 0.002 | ROBUST | NET,PF,DD |
| DAXEUR_15m | `gap_day_0.25` | 71.80% (684) | 1.450 | 54.89% | 58.42% | -3.53 | 2.081 | 2.102 | 2.93% | 2.96% | 3/4 | 100% | 0.000 | ROBUST | NET,PF |
| DJIUSD_15m | `no_mon` | 42.57% (571) | 1.262 | 25.07% | 25.80% | -0.72 | 1.451 | 1.377 | 6.25% | 6.24% | 4/4 | 100% | 0.004 | ROBUST | NET,DD |
| NDXUSD_3m | `gap_day_0.25` | 334.08% (860) | 1.471 | 70.03% | 71.57% | -1.55 | 1.420 | 1.402 | 10.52% | 10.31% | 4/4 | 100% | 0.209 | ROBUST | NET,DD |
| NDXUSD_5m | `gap_day_0.25` | 314.10% (843) | 1.510 | 52.29% | 50.97% | +1.33 | 1.377 | 1.340 | 10.81% | 10.81% | 4/4 | 100% | 0.189 | ROBUST | PASS |
| NDXUSD_15m | `gap_day_0.25` | 1,189.35% (685) | 1.619 | 212.06% | 200.73% | +11.33 | 1.858 | 1.756 | 10.07% | 10.07% | 4/4 | 100% | 0.089 | ROBUST | PASS |
| LTCUSD_15m | `gap_day_0.25` | 98.78% (1045) | 1.250 | 77.52% | 77.52% | 0.00 | 1.761 | 1.761 | 6.07% | 6.07% | 2/4 | 100% | 0.002 | PROMISING | WF |
| XAUUSD_15m | `gap_day_0.25` | 37.67% (679) | 1.280 | 23.04% | 23.86% | -0.82 | 1.439 | 1.439 | 3.64% | 3.64% | 3/4 | 100% | 0.001 | ROBUST | NET |

| Variant | Cells OOS changed | Cells OOS net >= base | Cells OOS PF >= base | Cells IS net >= base | Cells PASS | Median OOS Δ net pp | Mean OOS net % | Mean IS net % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `no_fri` | 10/10 | 0/10 | 4/10 | 0/10 | 0/10 | -12.72 | 52.54% | 137.28% |
| `no_mon` | 10/10 | 0/10 | 7/10 | 0/10 | 0/10 | -3.32 | 57.38% | 165.43% |
| `no_fri_mon` | 10/10 | 0/10 | 5/10 | 0/10 | 0/10 | -19.82 | 39.87% | 88.57% |
| `gap_day_0.25` | 9/10 | 5/10 | 7/10 | 2/10 | 3/10 | -0.41 | 71.89% | 237.55% |

**Read:** Skipping Friday or Monday hurts. Only skipping the first session after a break when its open gaps >= 0.25 daily ATR passes, on NDXUSD 5m (+1.33 pp), NDXUSD 15m (+11.33 pp) and DJIUSD 15m (+1.04 pp).

### 6. Market regime: 15m ADX(14) and previous-day ATR (Arian item 7)

Variants: 4. IS-chosen variant passes the bar in 2 of 10 cells (real improvement 2); over all variant rows 2 of 40 pass with a real OOS change (2 pass the bar including no-ops). Mean OOS net change of the IS-chosen variant: -13.73 pp.

| Cell | IS-chosen variant | IS net % (tr) | IS PF | OOS net % | Base OOS % | Δ net pp | OOS PF | Base PF | OOS DD % | Base DD % | WF | Stab % | MC P12 | Gate | Bar |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| BRNUSD_15m | `adx15_ge20` | 54.53% (524) | 1.492 | 10.26% | 19.60% | -9.34 | 1.242 | 1.332 | 4.16% | 5.64% | 4/4 | 100% | 0.018 | ROBUST | NET,PF |
| DAXEUR_3m | `adx15_ge20` | 185.72% (623) | 1.466 | 69.13% | 95.23% | -26.10 | 1.613 | 1.529 | 5.15% | 7.74% | 3/4 | 100% | 0.077 | ROBUST | NET |
| DAXEUR_5m | `adx15_ge20` | 64.65% (592) | 1.305 | 67.65% | 100.13% | -32.48 | 1.965 | 1.858 | 3.16% | 5.84% | 3/4 | 100% | 0.001 | ROBUST | NET |
| DAXEUR_15m | `atr_prev_lt_q75` | 50.89% (520) | 1.454 | 36.05% | 58.42% | -22.37 | 2.126 | 2.102 | 2.96% | 2.96% | 4/4 | 100% | 0.000 | ROBUST | NET |
| DJIUSD_15m | `adx15_ge20` | 41.08% (606) | 1.249 | 26.86% | 25.80% | +1.07 | 1.500 | 1.377 | 5.33% | 6.24% | 4/4 | 75% | 0.002 | ROBUST | PASS |
| NDXUSD_3m | `adx15_ge20` | 301.82% (701) | 1.587 | 81.47% | 71.57% | +9.90 | 1.587 | 1.402 | 7.65% | 10.31% | 4/4 | 75% | 0.076 | ROBUST | PASS |
| NDXUSD_5m | `adx15_ge20` | 257.99% (706) | 1.588 | 50.22% | 50.97% | -0.75 | 1.420 | 1.340 | 9.67% | 10.81% | 4/4 | 100% | 0.148 | ROBUST | NET |
| NDXUSD_15m | `adx15_ge20` | 838.95% (601) | 1.661 | 180.10% | 200.73% | -20.63 | 1.869 | 1.756 | 9.82% | 10.07% | 4/4 | 100% | 0.079 | ROBUST | NET |
| LTCUSD_15m | `adx15_ge20` | 50.63% (779) | 1.222 | 43.66% | 77.52% | -33.86 | 1.729 | 1.761 | 4.28% | 6.07% | 2/4 | 100% | 0.002 | PROMISING | NET,PF,WF |
| XAUUSD_15m | `adx15_ge20` | 45.56% (546) | 1.453 | 21.07% | 23.86% | -2.79 | 1.614 | 1.439 | 2.16% | 3.64% | 3/4 | 100% | 0.001 | ROBUST | NET |

| Variant | Cells OOS changed | Cells OOS net >= base | Cells OOS PF >= base | Cells IS net >= base | Cells PASS | Median OOS Δ net pp | Mean OOS net % | Mean IS net % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `adx15_ge20` | 10/10 | 2/10 | 8/10 | 2/10 | 2/10 | -12.89 | 59.24% | 188.20% |
| `adx15_ge25` | 10/10 | 0/10 | 8/10 | 0/10 | 0/10 | -18.29 | 44.82% | 107.88% |
| `adx15_lt20` | 10/10 | 0/10 | 2/10 | 0/10 | 0/10 | -52.21 | 8.23% | 13.63% |
| `atr_prev_lt_q75` | 10/10 | 0/10 | 3/10 | 0/10 | 0/10 | -35.63 | 34.86% | 134.56% |

**Read:** ADX(14) >= 20 on 15m passes on NDXUSD 3m (+9.90 pp) and DJIUSD 15m (+1.07 pp); ADX < 20 and the previous-day ATR percentile filter pass nowhere. Overall this family lowers OOS net on average (mean -13.73 pp).

### 7. Confluence: previous-day high/low, previous-day open, round numbers (Arian item 8)

Variants: 5. IS-chosen variant passes the bar in 0 of 10 cells (real improvement 0); over all variant rows 0 of 50 pass with a real OOS change (0 pass the bar including no-ops). Mean OOS net change of the IS-chosen variant: -19.20 pp.

| Cell | IS-chosen variant | IS net % (tr) | IS PF | OOS net % | Base OOS % | Δ net pp | OOS PF | Base PF | OOS DD % | Base DD % | WF | Stab % | MC P12 | Gate | Bar |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| BRNUSD_15m | `round_room_0.5` | 55.02% (582) | 1.405 | 17.66% | 19.60% | -1.94 | 1.348 | 1.332 | 5.64% | 5.64% | 3/4 | 100% | 0.006 | ROBUST | NET |
| DAXEUR_3m | `room_pdh_0.5` | 115.96% (557) | 1.362 | 69.17% | 95.23% | -26.05 | 1.653 | 1.529 | 5.25% | 7.74% | 3/4 | 100% | 0.047 | ROBUST | NET |
| DAXEUR_5m | `room_pdh_0.5` | 59.65% (529) | 1.334 | 46.27% | 100.13% | -53.86 | 1.751 | 1.858 | 4.83% | 5.84% | 4/4 | 100% | 0.001 | ROBUST | NET,PF |
| DAXEUR_15m | `room_pdh_0.5` | 48.39% (422) | 1.533 | 37.82% | 58.42% | -20.59 | 2.384 | 2.102 | 3.23% | 2.96% | 3/4 | 100% | 0.000 | ROBUST | NET,DD |
| DJIUSD_15m | `round_room_0.5` | 40.57% (518) | 1.291 | 18.10% | 25.80% | -7.70 | 1.399 | 1.377 | 6.76% | 6.24% | 4/4 | 100% | 0.006 | ROBUST | NET,DD |
| NDXUSD_3m | `round_room_0.5` | 259.41% (750) | 1.439 | 54.22% | 71.57% | -17.36 | 1.395 | 1.402 | 8.97% | 10.31% | 4/4 | 100% | 0.167 | ROBUST | NET,PF |
| NDXUSD_5m | `round_room_0.5` | 222.10% (734) | 1.476 | 37.54% | 50.97% | -13.43 | 1.308 | 1.340 | 12.12% | 10.81% | 4/4 | 100% | 0.208 | FAIL_PROP_OOS | NET,PF,DD,PROP |
| NDXUSD_15m | `round_room_0.5` | 782.96% (575) | 1.661 | 166.11% | 200.73% | -34.62 | 1.915 | 1.756 | 7.23% | 10.07% | 4/4 | 100% | 0.052 | ROBUST | NET |
| LTCUSD_15m | `round_room_0.5` | 88.45% (963) | 1.254 | 69.94% | 77.52% | -7.58 | 1.724 | 1.761 | 6.45% | 6.07% | 2/4 | 100% | 0.004 | PROMISING | NET,PF,DD,WF |
| XAUUSD_15m | `prev_open_side` | 31.19% (446) | 1.409 | 15.00% | 23.86% | -8.85 | 1.423 | 1.439 | 3.11% | 3.64% | 4/4 | 100% | 0.002 | ROBUST | NET,PF |

| Variant | Cells OOS changed | Cells OOS net >= base | Cells OOS PF >= base | Cells IS net >= base | Cells PASS | Median OOS Δ net pp | Mean OOS net % | Mean IS net % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `room_pdh_0.5` | 10/10 | 0/10 | 3/10 | 0/10 | 0/10 | -23.32 | 35.84% | 87.44% |
| `room_pdh_1.0` | 10/10 | 0/10 | 3/10 | 0/10 | 0/10 | -29.00 | 31.31% | 80.15% |
| `break_pdh` | 10/10 | 0/10 | 8/10 | 0/10 | 0/10 | -41.07 | 27.84% | 60.92% |
| `prev_open_side` | 10/10 | 0/10 | 5/10 | 0/10 | 0/10 | -31.59 | 40.89% | 115.19% |
| `round_room_0.5` | 10/10 | 0/10 | 4/10 | 0/10 | 0/10 | -17.26 | 50.41% | 164.89% |

**Read:** No row passes (0/50). Room to the previous-day high/low, breaking the previous-day level, the previous-day open side and round numbers all lower OOS net (mean -19.20 pp). Not worth keeping.

### 8. Time of day (Arian item 9)

Variants: 2. IS-chosen variant passes the bar in 1 of 10 cells (real improvement 1); over all variant rows 4 of 20 pass with a real OOS change (4 pass the bar including no-ops). Mean OOS net change of the IS-chosen variant: -3.30 pp.

| Cell | IS-chosen variant | IS net % (tr) | IS PF | OOS net % | Base OOS % | Δ net pp | OOS PF | Base PF | OOS DD % | Base DD % | WF | Stab % | MC P12 | Gate | Bar |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| BRNUSD_15m | `before_1500` | 69.41% (648) | 1.414 | 22.83% | 19.60% | +3.23 | 1.403 | 1.332 | 4.46% | 5.64% | 3/4 | 100% | 0.006 | ROBUST | PASS |
| DAXEUR_3m | `before_1500` | 167.76% (860) | 1.283 | 94.17% | 95.23% | -1.06 | 1.525 | 1.529 | 7.74% | 7.74% | 4/4 | 100% | 0.174 | ROBUST | NET,PF |
| DAXEUR_5m | `before_1500` | 82.29% (830) | 1.257 | 99.04% | 100.13% | -1.09 | 1.852 | 1.858 | 5.84% | 5.84% | 4/4 | 100% | 0.000 | ROBUST | NET,PF |
| DAXEUR_15m | `before_1500` | 69.45% (636) | 1.456 | 56.61% | 58.42% | -1.81 | 2.151 | 2.102 | 3.08% | 2.96% | 3/4 | 100% | 0.000 | ROBUST | NET,DD |
| DJIUSD_15m | `before_1500` | 38.81% (619) | 1.205 | 19.36% | 25.80% | -6.44 | 1.294 | 1.377 | 6.71% | 6.24% | 3/4 | 100% | 0.033 | ROBUST | NET,PF,DD |
| NDXUSD_3m | `before_1500` | 334.23% (864) | 1.462 | 69.11% | 71.57% | -2.47 | 1.390 | 1.402 | 10.31% | 10.31% | 4/4 | 100% | 0.276 | ROBUST | NET,PF |
| NDXUSD_5m | `before_1500` | 306.39% (832) | 1.500 | 50.08% | 50.97% | -0.89 | 1.337 | 1.340 | 11.27% | 10.81% | 4/4 | 100% | 0.240 | ROBUST | NET,PF,DD |
| NDXUSD_15m | `before_1500` | 943.83% (642) | 1.647 | 195.66% | 200.73% | -5.07 | 1.842 | 1.756 | 10.07% | 10.07% | 4/4 | 100% | 0.092 | ROBUST | NET |
| LTCUSD_15m | `before_1500` | 89.94% (956) | 1.244 | 69.40% | 77.52% | -8.11 | 1.722 | 1.761 | 6.39% | 6.07% | 2/4 | 100% | 0.009 | PROMISING | NET,PF,DD,WF |
| XAUUSD_15m | `before_1400` | 50.35% (546) | 1.422 | 14.55% | 23.86% | -9.31 | 1.302 | 1.439 | 3.38% | 3.64% | 3/4 | 100% | 0.018 | ROBUST | NET,PF |

| Variant | Cells OOS changed | Cells OOS net >= base | Cells OOS PF >= base | Cells IS net >= base | Cells PASS | Median OOS Δ net pp | Mean OOS net % | Mean IS net % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `before_1400` | 10/10 | 3/10 | 6/10 | 2/10 | 3/10 | -4.48 | 61.83% | 162.07% |
| `before_1500` | 10/10 | 1/10 | 3/10 | 3/10 | 1/10 | -1.62 | 69.87% | 214.85% |

**Read:** Both cutoffs pass on several cells (BRNUSD 15m, DAXEUR 5m, NDXUSD 5m; gains +0.16 to +3.23 pp) and the IS-chosen cutoff passes in 1 of 10 cells. Weak but harmless to test on the cells where it passes.

### 9. Cost guard: expected cost in R (Arian item 11)

Variants: 2. IS-chosen variant passes the bar in 3 of 10 cells (real improvement 1); over all variant rows 4 of 20 pass with a real OOS change (6 pass the bar including no-ops). Mean OOS net change of the IS-chosen variant: -16.55 pp.

| Cell | IS-chosen variant | IS net % (tr) | IS PF | OOS net % | Base OOS % | Δ net pp | OOS PF | Base PF | OOS DD % | Base DD % | WF | Stab % | MC P12 | Gate | Bar |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| BRNUSD_15m | `costR_le_0.08` | 54.26% (584) | 1.439 | 9.96% | 19.60% | -9.64 | 1.374 | 1.332 | 2.56% | 5.64% | 4/4 | 100% | 0.003 | ROBUST | NET |
| DAXEUR_3m | `costR_le_0.08` | 161.43% (852) | 1.280 | 97.46% | 95.23% | +2.23 | 1.539 | 1.529 | 7.74% | 7.74% | 4/4 | 100% | 0.158 | ROBUST | PASS |
| DAXEUR_5m | `costR_le_0.08` | 80.75% (830) | 1.259 | 97.70% | 100.13% | -2.43 | 1.845 | 1.858 | 5.84% | 5.84% | 4/4 | 100% | 0.000 | ROBUST | NET,PF |
| DAXEUR_15m | `costR_le_0.08` | 74.90% (701) | 1.469 | 55.22% | 58.42% | -3.20 | 2.058 | 2.102 | 2.96% | 2.96% | 3/4 | 100% | 0.000 | ROBUST | NET,PF |
| DJIUSD_15m | `costR_le_0.08` | 47.28% (704) | 1.232 | 25.27% | 25.80% | -0.52 | 1.370 | 1.377 | 6.24% | 6.24% | 3/4 | 100% | 0.026 | ROBUST | NET,PF |
| NDXUSD_3m | `costR_le_0.08` | 332.44% (875) | 1.460 | 71.57% | 71.57% | 0.00 | 1.402 | 1.402 | 10.31% | 10.31% | 4/4 | 100% | 0.262 | ROBUST | no-op |
| NDXUSD_5m | `costR_le_0.08` | 314.39% (859) | 1.495 | 50.97% | 50.97% | 0.00 | 1.340 | 1.340 | 10.81% | 10.81% | 4/4 | 100% | 0.232 | ROBUST | no-op |
| NDXUSD_15m | `costR_le_0.08` | 220.15% (397) | 1.548 | 77.47% | 200.73% | -123.26 | 1.603 | 1.756 | 9.51% | 10.07% | 3/4 | 100% | 0.153 | ROBUST | NET,PF |
| LTCUSD_15m | `costR_le_0.08` | 136.15% (745) | 1.667 | 51.12% | 77.52% | -26.40 | 1.727 | 1.761 | 5.43% | 6.07% | 4/4 | 100% | 0.003 | ROBUST | NET,PF |
| XAUUSD_15m | `costR_le_0.08` | 34.39% (634) | 1.291 | 21.59% | 23.86% | -2.27 | 1.413 | 1.439 | 3.64% | 3.64% | 3/4 | 100% | 0.003 | ROBUST | NET,PF |

| Variant | Cells OOS changed | Cells OOS net >= base | Cells OOS PF >= base | Cells IS net >= base | Cells PASS | Median OOS Δ net pp | Mean OOS net % | Mean IS net % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `costR_le_0.05` | 10/10 | 3/10 | 7/10 | 0/10 | 3/10 | -4.18 | 49.76% | 113.52% |
| `costR_le_0.08` | 8/10 | 3/10 | 4/10 | 2/10 | 1/10 | -2.35 | 55.83% | 145.61% |

**Read:** costR <= 0.08 passes on DAXEUR 3m (+2.23 pp) and is a no-op on two cells; costR <= 0.05 passes on three cells by +0.34 to +0.83 pp. The effect is small because the base configs already avoid the worst cost-to-stop days.

### 10. Exit-side rules: breakeven, trailing, time stop (Arian item 12)

Variants: 4. IS-chosen variant passes the bar in 4 of 10 cells (real improvement 3); over all variant rows 9 of 40 pass with a real OOS change (11 pass the bar including no-ops). Mean OOS net change of the IS-chosen variant: -4.32 pp.

| Cell | IS-chosen variant | IS net % (tr) | IS PF | OOS net % | Base OOS % | Δ net pp | OOS PF | Base PF | OOS DD % | Base DD % | WF | Stab % | MC P12 | Gate | Bar |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| BRNUSD_15m | `trail_1R` | 67.14% (684) | 1.397 | 19.60% | 19.60% | 0.00 | 1.332 | 1.332 | 5.64% | 5.64% | 3/4 | 100% | 0.007 | ROBUST | no-op |
| DAXEUR_3m | `be_0.5R` | 172.01% (876) | 1.394 | 70.61% | 95.23% | -24.62 | 1.698 | 1.529 | 5.15% | 7.74% | 4/4 | 100% | 0.053 | ROBUST | NET |
| DAXEUR_5m | `be_0.5R` | 104.45% (855) | 1.377 | 75.99% | 100.13% | -24.14 | 1.962 | 1.858 | 4.02% | 5.84% | 4/4 | 100% | 0.000 | ROBUST | NET |
| DAXEUR_15m | `be_0.5R` | 81.79% (708) | 1.554 | 57.06% | 58.42% | -1.36 | 2.317 | 2.102 | 2.96% | 2.96% | 3/4 | 100% | 0.000 | ROBUST | NET |
| DJIUSD_15m | `be_0.5R` | 57.82% (715) | 1.325 | 31.41% | 25.80% | +5.61 | 1.576 | 1.377 | 4.33% | 6.24% | 4/4 | 100% | 0.001 | ROBUST | PASS |
| NDXUSD_3m | `trail_1R` | 277.51% (884) | 1.457 | 77.25% | 71.57% | +5.68 | 1.484 | 1.402 | 10.25% | 10.31% | 4/4 | 100% | 0.113 | ROBUST | PASS |
| NDXUSD_5m | `trail_1R` | 341.01% (865) | 1.537 | 42.23% | 50.97% | -8.74 | 1.319 | 1.340 | 11.26% | 10.81% | 4/4 | 100% | 0.157 | ROBUST | NET,PF,DD |
| NDXUSD_15m | `time_120m` | 1,017.91% (705) | 1.580 | 199.19% | 200.73% | -1.54 | 1.800 | 1.756 | 10.63% | 10.07% | 4/4 | 100% | 0.120 | ROBUST | NET,DD |
| LTCUSD_15m | `trail_1R` | 101.43% (1045) | 1.256 | 81.86% | 77.52% | +4.34 | 1.822 | 1.761 | 6.07% | 6.07% | 2/4 | 100% | 0.001 | PROMISING | WF |
| XAUUSD_15m | `trail_1R` | 40.72% (698) | 1.289 | 25.39% | 23.86% | +1.53 | 1.477 | 1.439 | 3.64% | 3.64% | 3/4 | 100% | 0.002 | ROBUST | PASS |

| Variant | Cells OOS changed | Cells OOS net >= base | Cells OOS PF >= base | Cells IS net >= base | Cells PASS | Median OOS Δ net pp | Mean OOS net % | Mean IS net % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `be_0.5R` | 10/10 | 3/10 | 9/10 | 4/10 | 3/10 | -3.55 | 57.97% | 174.93% |
| `trail_1R` | 8/10 | 8/10 | 7/10 | 5/10 | 3/10 | +0.77 | 64.44% | 191.77% |
| `time_60m` | 10/10 | 2/10 | 8/10 | 1/10 | 2/10 | -16.44 | 57.44% | 143.95% |
| `time_120m` | 10/10 | 2/10 | 6/10 | 0/10 | 1/10 | -5.23 | 65.87% | 167.52% |

**Read:** The most productive family per row (9 of 40 real passes, 11 bar passes including 2 no-ops): breakeven at 0.5R and the 60-minute time stop do the work. trail_1R is identical to the base when the target is closer than 1R (BRNUSD 15m, DJIUSD 15m) and is marked as a no-op there.

## 4. Selection honesty: the IS-best filter and what happened on the holdout

Per cell: the best filter chosen on IS across all 33 variants, whether it passes on the holdout, and the best filter that does pass (if any). `WF re-select` is the walk-forward with in-fold re-selection over {base} + all 29 entry filters (each fold picks on train, tests the next 6 months); its 4 fold picks are listed.

| Cell | Base OOS % | IS-best filter | IS net % (base) | OOS net % | Δ pp | IS-best passes? | Best passing filter | OOS net % | Δ pp | WF re-select | Fold picks (4) |
|---|---:|---|---:|---:|---:|---|---|---:|---:|---:|---|
| BRNUSD_15m | 19.60% | `time:before_1500` | 69.41% (68.83%) | 22.83% | +3.23 | PASS | `time:before_1500` | 22.83% | +3.23 | 3/4 | time:before_1400(13%), vwap_side:ny_vwap(4%), time:before_1400(7%), base:base(-3%) |
| DAXEUR_3m | 95.23% | `regime:adx15_ge20` | 185.72% (164.32%) | 69.13% | -26.10 | no: NET | `cost_guard:costR_le_0.08` | 97.46% | +2.23 | 3/4 | cost_guard:costR_le_0.05(13%), regime:adx15_ge20(14%), regime:adx15_ge20(-7%), time:before_1500(16%) |
| DAXEUR_5m | 100.13% | `exit:be_0.5R` | 104.45% (88.43%) | 75.99% | -24.14 | no: NET | `time:before_1400` | 102.50% | +2.37 | 4/4 | base:base(9%), base:base(12%), base:base(8%), base:base(3%) |
| DAXEUR_15m | 58.42% | `exit:be_0.5R` | 81.79% (78.07%) | 57.06% | -1.36 | no: NET | `exit:trail_1R` | 60.10% | +1.68 | 3/4 | base:base(5%), base:base(16%), base:base(15%), base:base(-1%) |
| DJIUSD_15m | 25.80% | `exit:be_0.5R` | 57.82% (46.59%) | 31.41% | +5.61 | PASS | `exit:be_0.5R` | 31.41% | +5.61 | 3/4 | cost_guard:costR_le_0.05(14%), cost_guard:costR_le_0.05(-3%), cost_guard:costR_le_0.08(4%), dow:no_mon(1%) |
| NDXUSD_3m | 71.57% | `time:before_1500` | 334.23% (343.02%) | 69.11% | -2.47 | no: NET,PF | `cost_guard:costR_le_0.05` | 72.09% | +0.51 | 4/4 | fvg_quality:break_0.25atr(20%), fvg_quality:break_0.25atr(34%), fvg_quality:break_0.25atr(11%), base:base(23%) |
| NDXUSD_5m | 50.97% | `exit:trail_1R` | 341.01% (323.54%) | 42.23% | -8.74 | no: NET,PF,DD | `dow:gap_day_0.25` | 52.29% | +1.33 | 4/4 | vwap_side:ny_vwap(38%), vwap_side:ny_vwap(23%), base:base(13%), base:base(22%) |
| NDXUSD_15m | 200.73% | `dow:gap_day_0.25` | 1,189.35% (1,146.99%) | 212.06% | +11.33 | PASS | `dow:gap_day_0.25` | 212.06% | +11.33 | 4/4 | dow:gap_day_0.25(59%), dow:gap_day_0.25(69%), dow:gap_day_0.25(43%), dow:gap_day_0.25(8%) |
| LTCUSD_15m | 77.52% | `cost_guard:costR_le_0.08` | 136.15% (98.78%) | 51.12% | -26.40 | no: NET,PF | - | - | - | 3/4 | base:base(2%), base:base(-2%), cost_guard:costR_le_0.08(1%), cost_guard:costR_le_0.08(12%) |
| XAUUSD_15m | 23.86% | `time:before_1400` | 50.35% (40.72%) | 14.55% | -9.31 | no: NET,PF | `exit:trail_1R` | 25.39% | +1.53 | 3/4 | htf_trend:h4_above_ema200(6%), htf_trend:h4_above_ema200(6%), time:before_1500(7%), time:before_1400(-2%) |

- The IS-best filter passes the full bar in **3 of 10 cells** and fails on the holdout in 7. In 6 of those failing cells a different filter passes — a filter that the IS selection did not pick.
- In-fold re-selection over {base} + entry filters is positive in 3 or 4 of 4 folds in every cell, but it often picks the base or a near-base rule; it does not show that the filter menu adds value.
- 328 of 330 filter rows are positive OOS (the base edge is strong) and 325 rows change at least one OOS outcome; only 30 beat the base on the full bar. Appendix B shows the OOS net of every variant on every cell.

## 5. Pooled results at 1% and 0.05% risk (10 cells together)

Chronological pool of the 10 cells, skipping a trade whose entry is before the previous exit in the pool (same pooling rule as the six study). `base_10` = the 10 base configs; `best_on_is_10` = the 10 IS-chosen best filters; `best_passing_10` = per cell the best filter that passes the bar (LTCUSD uses its IS-best because no filter passes there).

| Scope | Window | Risk % | Trades | Net % | PF | WR % | Max DD % | Worst day % | Worst month % | Losing months | MC P12 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| base_10 | oos | 1.0 | 878 | 195.47% | 1.413 | 61.7 | 8.69% | 3.13% | -4.81% | 3 | 0.283 |
| base_10 | oos | 0.05 | 878 | 5.73% | 1.447 | 61.7 | 0.45% | 0.16% | -0.24% | 3 | 0.283 |
| base_10 | is | 1.0 | 2027 | 552.97% | 1.230 | 59.0 | 16.38% | 3.26% | -6.20% | 11 | 0.842 |
| base_10 | is | 0.05 | 2027 | 10.26% | 1.308 | 59.0 | 0.88% | 0.16% | -0.31% | 11 | 0.842 |
| base_10 | full | 1.0 | 2905 | 1,829.33% | 1.333 | 59.8 | 16.38% | 3.26% | -6.20% | 14 | 0.878 |
| base_10 | full | 0.05 | 2905 | 16.58% | 1.349 | 59.8 | 0.88% | 0.16% | -0.31% | 14 | 0.878 |
| best_on_is_10 | oos | 1.0 | 822 | 162.13% | 1.426 | 60.1 | 7.94% | 3.03% | -2.31% | 2 | 0.256 |
| best_on_is_10 | oos | 0.05 | 822 | 5.08% | 1.448 | 60.1 | 0.40% | 0.15% | -0.11% | 2 | 0.256 |
| best_on_is_10 | is | 1.0 | 1909 | 1,188.80% | 1.406 | 59.5 | 10.49% | 3.15% | -2.91% | 7 | 0.438 |
| best_on_is_10 | is | 0.05 | 1909 | 14.04% | 1.484 | 59.5 | 0.54% | 0.16% | -0.14% | 6 | 0.438 |
| best_on_is_10 | full | 1.0 | 2731 | 3,278.39% | 1.418 | 59.6 | 10.49% | 3.15% | -2.91% | 9 | 0.589 |
| best_on_is_10 | full | 0.05 | 2731 | 19.83% | 1.473 | 59.6 | 0.54% | 0.16% | -0.14% | 8 | 0.589 |
| best_passing_10 | oos | 1.0 | 717 | 149.13% | 1.384 | 57.5 | 7.86% | 3.03% | -4.29% | 2 | 0.312 |
| best_passing_10 | oos | 0.05 | 717 | 4.82% | 1.427 | 57.5 | 0.41% | 0.15% | -0.21% | 2 | 0.312 |
| best_passing_10 | is | 1.0 | 1619 | 526.27% | 1.307 | 56.0 | 11.27% | 3.26% | -5.07% | 9 | 0.766 |
| best_passing_10 | is | 0.05 | 1619 | 9.99% | 1.356 | 56.0 | 0.58% | 0.16% | -0.25% | 8 | 0.766 |
| best_passing_10 | full | 1.0 | 2336 | 1,460.24% | 1.352 | 56.5 | 11.27% | 3.26% | -5.07% | 11 | 0.828 |
| best_passing_10 | full | 0.05 | 2336 | 15.29% | 1.378 | 56.5 | 0.58% | 0.16% | -0.25% | 10 | 0.828 |

- At 0.05% risk on the holdout the base 10 cells make 5.73% with 0.45% max DD and 0.16% worst day; the IS-chosen filters make 5.08% and the best passing filters 4.82%. The filters do not raise the portfolio result: they cut trades from the strongest cells (for example the XAUUSD 15m IS-best filter lowers its 0.05% OOS return from 1.09% to 0.70% in exchange for a lower DD from 0.18% to 0.17%).
- At 1% risk on the holdout: base 195.47%, IS-chosen filters 162.13%, best passing 149.13%. The difference partly comes from compounding: more trades in the base list.

## 6. Final table per cell: base vs best filter, and which filters hold up OOS

For each cell the 'best filter' column is the best filter that passes the full improvement bar with a real OOS change (picked on IS among the passing filters); if no filter passes, it is the IS-best filter. Full numbers at 1% risk unless marked 0.05%.

| Cell | Base OOS tr | Base OOS net % | Base PF | Base DD % | Base WD % | Base MC P12 | Best filter | Filter OOS tr | OOS net % | Δ net pp | OOS PF | OOS WR % | OOS DD % | OOS WD % | WF | MC P12 | Gate | 0.05% OOS net % (base → filter) | 0.05% OOS DD % (base → filter) | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|---|
| BRNUSD_15m | 312 | 19.60% | 1.332 | 5.64% | 1.19% | 0.007 | `time:before_1500` | 292 | 22.83% | +3.23 | 1.403 | 68.5 | 4.46% | 1.19% | 3/4 | 0.006 | ROBUST | 0.92% → 1.05% | 0.29% → 0.23% | real improvement, +3.23 pp OOS net, PF +0.071 |
| DAXEUR_3m | 377 | 95.23% | 1.529 | 7.74% | 1.09% | 0.162 | `cost_guard:costR_le_0.08` | 375 | 97.46% | +2.23 | 1.539 | 54.9 | 7.74% | 1.07% | 4/4 | 0.158 | ROBUST | 3.50% → 3.56% | 0.40% → 0.40% | real improvement, +2.23 pp OOS net, PF +0.010 (IS-best `regime:adx15_ge20` failed: NET) |
| DAXEUR_5m | 369 | 100.13% | 1.858 | 5.84% | 1.07% | 0.000 | `time:before_1400` | 352 | 102.50% | +2.37 | 1.912 | 69.6 | 5.45% | 1.07% | 4/4 | 0.000 | ROBUST | 3.57% → 3.63% | 0.30% → 0.28% | real improvement, +2.37 pp OOS net, PF +0.054 (IS-best `exit:be_0.5R` failed: NET) |
| DAXEUR_15m | 317 | 58.42% | 2.102 | 2.96% | 1.05% | 0.000 | `exit:trail_1R` | 317 | 60.10% | +1.68 | 2.156 | 70.7 | 2.96% | 1.05% | 3/4 | 0.000 | ROBUST | 2.35% → 2.40% | 0.15% → 0.15% | real improvement, +1.68 pp OOS net, PF +0.053 (IS-best `exit:be_0.5R` failed: NET) |
| DJIUSD_15m | 304 | 25.80% | 1.377 | 6.24% | 1.05% | 0.015 | `exit:be_0.5R` | 304 | 31.41% | +5.61 | 1.576 | 54.6 | 4.33% | 1.04% | 4/4 | 0.001 | ROBUST | 1.18% → 1.39% | 0.32% → 0.22% | real improvement, +5.61 pp OOS net, PF +0.199 |
| NDXUSD_3m | 379 | 71.57% | 1.402 | 10.31% | 1.04% | 0.262 | `cost_guard:costR_le_0.05` | 377 | 72.09% | +0.51 | 1.405 | 54.1 | 10.31% | 1.04% | 4/4 | 0.257 | ROBUST | 2.84% → 2.85% | 0.54% → 0.54% | real improvement, +0.51 pp OOS net, PF +0.003 (IS-best `time:before_1500` failed: NET,PF) |
| NDXUSD_5m | 372 | 50.97% | 1.340 | 10.81% | 1.04% | 0.232 | `dow:gap_day_0.25` | 348 | 52.29% | +1.33 | 1.377 | 55.5 | 10.81% | 1.04% | 4/4 | 0.189 | ROBUST | 2.16% → 2.20% | 0.57% → 0.57% | real improvement, +1.33 pp OOS net, PF +0.037 (IS-best `exit:trail_1R` failed: NET,PF,DD) |
| NDXUSD_15m | 294 | 200.73% | 1.756 | 10.07% | 1.36% | 0.137 | `dow:gap_day_0.25` | 277 | 212.06% | +11.33 | 1.858 | 53.1 | 10.07% | 1.36% | 4/4 | 0.089 | ROBUST | 5.81% → 6.00% | 0.53% → 0.53% | real improvement, +11.33 pp OOS net, PF +0.102 |
| LTCUSD_15m | 435 | 77.52% | 1.761 | 6.07% | 1.40% | 0.002 | `cost_guard:costR_le_0.08` | 333 | 51.12% | -26.40 | 1.727 | 73.6 | 5.43% | 1.08% | 4/4 | 0.003 | ROBUST | 2.95% → 2.11% | 0.31% → 0.28% | no: IS-best filter loses OOS (-26.40 pp); IS luck only |
| XAUUSD_15m | 302 | 23.86% | 1.439 | 3.64% | 1.09% | 0.002 | `exit:trail_1R` | 302 | 25.39% | +1.53 | 1.477 | 58.6 | 3.64% | 1.09% | 3/4 | 0.002 | ROBUST | 1.09% → 1.16% | 0.18% → 0.18% | real improvement, +1.53 pp OOS net, PF +0.038 (IS-best `time:before_1400` failed: NET,PF) |

**Filters that hold up OOS (all real passes, by cell):**

| Cell | Filters passing the bar (Δ OOS net pp) |
|---|---|
| BRNUSD_15m | `exit:time_120m` (+3.42); `time:before_1500` (+3.23); `exit:time_60m` (+2.67); `vwap_side:ny_vwap` (+1.91); `vwap_side:utc_vwap` (+1.44); `time:before_1400` (+0.16) |
| DAXEUR_3m | `cost_guard:costR_le_0.08` (+2.23) |
| DAXEUR_5m | `time:before_1400` (+2.37) |
| DAXEUR_15m | `exit:trail_1R` (+1.68) |
| DJIUSD_15m | `exit:be_0.5R` (+5.61); `exit:time_60m` (+4.32); `htf_trend:h1_above_ema50` (+1.29); `regime:adx15_ge20` (+1.07); `dow:gap_day_0.25` (+1.04); `cost_guard:costR_le_0.05` (+0.83) |
| NDXUSD_3m | `regime:adx15_ge20` (+9.90); `fvg_quality:break_0.5atr` (+5.87); `exit:trail_1R` (+5.68); `fvg_quality:break_0.25atr` (+3.74); `exit:be_0.5R` (+2.10); `cost_guard:costR_le_0.05` (+0.51) |
| NDXUSD_5m | `time:before_1400` (+1.72); `dow:gap_day_0.25` (+1.33); `cost_guard:costR_le_0.05` (+0.34) |
| NDXUSD_15m | `dow:gap_day_0.25` (+11.33); `fvg_quality:break_0.25atr` (+7.19); `vwap_side:ny_vwap` (+4.18) |
| LTCUSD_15m | none |
| XAUUSD_15m | `exit:trail_1R` (+1.53); `vwap_side:ny_vwap` (+0.27); `exit:be_0.5R` (+0.18) |

**Worth a demo forward test at 0.05% risk?** The base 10 cells are already candidates. From the filter study, the cleanest additions are the ones that were chosen on IS and still pass the bar (no OOS cherry-picking):

| Cell | Filter chosen on IS | OOS net % 1% (base → filter) | 0.05% OOS net % (base → filter) | 0.05% OOS DD % (base → filter) | 0.05% OOS worst day % (base → filter) | WF | MC P12 |
|---|---|---|---:|---:|---:|---:|---:|
| BRNUSD_15m | `time:before_1500` | 19.60% → 22.83% | 0.92% → 1.05% | 0.29% → 0.23% | 0.06% → 0.06% | 3/4 | 0.006 |
| DAXEUR_3m | `cost_guard:costR_le_0.08` | 95.23% → 97.46% | 3.50% → 3.56% | 0.40% → 0.40% | 0.05% → 0.05% | 4/4 | 0.158 |
| DJIUSD_15m | `exit:be_0.5R` | 25.80% → 31.41% | 1.18% → 1.39% | 0.32% → 0.22% | 0.05% → 0.05% | 4/4 | 0.001 |
| NDXUSD_3m | `regime:adx15_ge20` | 71.57% → 81.47% | 2.84% → 3.10% | 0.54% → 0.39% | 0.05% → 0.05% | 4/4 | 0.076 |
| NDXUSD_5m | `dow:gap_day_0.25` | 50.97% → 52.29% | 2.16% → 2.20% | 0.57% → 0.57% | 0.05% → 0.05% | 4/4 | 0.189 |
| NDXUSD_15m | `dow:gap_day_0.25` | 200.73% → 212.06% | 5.81% → 6.00% | 0.53% → 0.53% | 0.07% → 0.07% | 4/4 | 0.089 |
| XAUUSD_15m | `exit:trail_1R` | 23.86% → 25.39% | 1.09% → 1.16% | 0.18% → 0.18% | 0.05% → 0.05% | 3/4 | 0.002 |

- **Recommended for a 0.05% demo forward test:** the rows in this table, side by side with the unfiltered base. They are the only filtered versions whose rule was picked on IS and held up on the holdout. They raise the 0.05% OOS return by +0.041 to +0.269 pp over 2.5 years, with equal or lower 0.05% max DD. The strongest are NDXUSD 15m + skip weekend-gap day, DJIUSD 15m + breakeven at 0.5R and NDXUSD 3m + ADX >= 20.
- **Not recommended as replacements:** DAXEUR_5m, DAXEUR_15m, LTCUSD_15m — no IS-chosen filter passed the bar there; LTCUSD 15m has no passing filter at all. Keep the base config. DAXEUR 5m (`time:before_1400`) and DAXEUR 15m (`exit:trail_1R`) have passing filters that the IS selection did not pick, so they are not recommended on this evidence.
- The aggregate view is the honest bottom line: the filtered versions do not beat the unfiltered 10-cell pool OOS (section 5). Treat the filters as small optional adjustments to test on demo, not as an edge upgrade.

## 7. Files

- `results/nybox_filters/nybox_filters_matrix.csv` — every row: 10 base + 330 filter rows (cell, family, variant, params, rule, IS trades/net/PF/WR/DD/worst day, OOS trades/net/PF/WR/DD/worst day, OOS 0.05% net/DD/worst day/PF, IS 0.05%, fold nets/trades, WF fixed, WF re-select, stability, MC P12, gate label, pass bar, fail reasons, blocked trades, base columns and deltas).
- `nybox_filters_selected.csv` — per cell: base, best-on-IS filter, best passing filter with full columns. `nybox_filters_folds.csv` — the 4 fold windows for those rows.
- `nybox_filters_family_summary.csv` — per family: IS-chosen pass counts, row-level pass counts, positive counts, mean/median OOS deltas.
- `nybox_filters_variants.csv` — the 33 variants: rule, params, cells with OOS net/PF >= base, real passes, median/mean OOS delta, mean IS/OOS net.
- `nybox_filters_pooled.csv` — pooled 1% and 0.05% curves for base / best-on-IS / best-passing, OOS, IS and full period.
- State: `results/nybox_filters/_state/cell_<SYM>_<TF>.json` per cell (complete flag, base reproduction check, all rows, fold details, in-fold picks, trade cache) plus `_RUNNING.json` and `_ALL_DONE.json`. A stopped run resumes from the per-cell files.
- Code: `python/nybox_filters/engine2.py` (candidate metadata detector, filtered simulator, HTF/VWAP/ADX/box features), `study.py` (variants, evaluation, gates, assembly; `--cell`, `--force`, `--assemble-only`, `--workers`), `make_report.py`. Reproduce: `PYTHONPATH=python python3 python/nybox_filters/study.py --workers 4` then `PYTHONPATH=python python3 python/nybox_filters/make_report.py`.

## 8. خلاصهٔ فارسی

- **کاری که شد:** روی ۱۰ سلول NY box که در گزارش شش‌اندیکاتور از گیت‌ها گذشته بودند (۸ سلول ROBUST و ۲ سلول PROMISING) با همان کانفیگ دقیق، ۱۰ خانواده فیلتر و ۳۳ نسخهٔ فیلتر تست شد (۲۹ فیلتر ورودی و ۴ قاعدهٔ خروجی). انتخاب هر فیلتر فقط روی بازهٔ IS (۲۰۲۱-۰۱-۰۱ تا ۲۰۲۴-۰۶-۳۰) انجام شد و OOS (۲۰۲۴-۰۷-۰۱ تا ۲۰۲۵-۱۲-۳۰) برای هر ۳۳ نسخه یک بار بررسی و کامل گزارش شد؛ ۳۴۰ ردیف در CSV ماتریس فیلترهاست.
- **نتیجهٔ کلی:** از ۳۳۰ ردیف فیلتر، ۳۰ ردیف با تغییر واقعی در OOS نوار بهبود کامل را رد کردند و ۴ ردیف دیگر فقط چون فیلتر هیچ چیزی را در OOS عوض نمی‌کرد («بی‌اثر») رد شدند. نسخهٔ انتخابی IS هر خانواده در ۱۳ جفت از ۱۰۰ (سلول × خانواده) رد شد. بهترین فیلتر انتخابی IS فقط در ۳ سلول از ۱۰ سلول در OOS جواب داد و در ۶ سلول فیلتر دیگری جواب داد که انتخاب IS نبود. یعنی انتخاب IS فیلترها در ۷ سلول از ۱۰ سلول شکست خورد.
- **استخر ۱۰ سلول با هم، OOS:** ریسک ۱٪: پایه ۱۹۵٫۴۷%، فیلترهای انتخابی IS ۱۶۲٫۱۳%، بهترین فیلترهای جواب‌داده ۱۴۹٫۱۳%؛ ریسک ۰٫۰۵٪: پایه ۵٫۷۳%، IS ۵٫۰۸%، جواب‌داده ۴٫۸۲%. فیلترها معاملاتی را حذف کردند که ارزششان از سودی که از حذف ضررها به دست آمد بیشتر بود؛ پس در کل بازده کمتر شد نه بیشتر.
- **فیلترهایی که در OOS جواب دادند (کم و کوچک):** کنار گذاشتن روزهای بعد از گپ آخر هفته (NDXUSD ۱۵m با +۱۱٫۳۳ واحد درصد، NDXUSD ۵m با +۱٫۳۳، DJIUSD ۱۵m با +۱٫۰۴)، جابه‌جایی استاپ به نقطهٔ ورود بعد از ۰٫۵R (DJIUSD ۱۵m با +۵٫۶۱) و استاپ زمانی ۶۰/۱۲۰ دقیقه (BRNUSD ۱۵m با +۲٫۶۷ و +۳٫۴۲)، ADX(۱۴) ۱۵ دقیقه‌ای ≥ ۲۰ (NDXUSD ۳m با +۹٫۹۰ و DJIUSD ۱۵m با +۱٫۰۷)، فاصلهٔ کلوز از لبهٔ باکس (NDXUSD ۳m با +۵٫۸۷ و ۱۵m با +۷٫۱۹)، سمت VWAP (BRNUSD ۱۵m با +۱٫۹۱ و XAUUSD ۱۵m با +۰٫۲۷)، محدودیت زمان ورود قبل از ۱۴:۰۰/۱۵:۰۰ ET (BRNUSD ۱۵m با +۳٫۲۳، DAXEUR ۵m با +۲٫۳۷، NDXUSD ۵m با +۱٫۷۲) و گارد هزینه (DAXEUR ۳m با +۲٫۲۳).
- **فیلترهایی که ضرر دادند:** هم‌راستایی روند ۱H/۴H، فیلتر اندازهٔ باکس (میانهٔ تغییر OOS منفی ۴۵٫۳۹ واحد درصد)، سطح روز قبل، اوپن روز قبل و اعداد رُند (میانگین منفی ۱۹٫۲۰)، حجم (به‌خاطر نبود دادهٔ حجم حذف شد)، «اولین معاملهٔ روز» (از قبل در قاعدهٔ پایه هست، حذف شد) و «رنج بازگشایی نسبت به میانگین» (همان اندازهٔ باکس، ادغام شد).
- **پیشنهاد برای فوروارد تست روی دمو با ریسک ۰٫۰۵٪:** فقط نسخه‌هایی که انتخاب IS بودند و در OOS هم رد شدند، در کنار نسخهٔ پایه: NDXUSD ۱۵m با حذف روز گپ (بازده OOS ۰٫۰۵٪ از ۵٫۸۱% به ۶٫۰۰%)، DJIUSD ۱۵m با انتقال استاپ به نقطهٔ ورود در ۰٫۵R (از ۱٫۱۸% به ۱٫۳۹% و حداکثر افت از ۰٫۳۲% به ۰٫۲۲%)، BRNUSD ۱۵m با ممنوعیت ورود بعد از ۱۵:۰۰ ET (از ۰٫۹۲% به ۱٫۰۵%)، NDXUSD ۳m با ADX ≥ ۲۰ (از ۲٫۸۴% به ۳٫۱۰%)، XAUUSD ۱۵m با تریل ۱R (از ۱٫۰۹% به ۱٫۱۶%) و DAXEUR ۳m با گارد هزینهٔ ۰٫۰۸R (از ۳٫۵۰% به ۳٫۵۶%). برای DAXEUR ۵m، DAXEUR ۱۵m و LTCUSD هیچ فیلتر انتخابی IS جواب نداد؛ پایه بماند.
- **حکم صریح:** این مجموعه فیلتر «بهبود واقعی» کلی نمی‌دهد؛ چند فیلتر منفرد کوچک روی چند سلول در OOS جواب می‌دهند، ولی انتخاب IS نمی‌تواند آن‌ها را تشخیص دهد (۷ سلول از ۱۰). پس فیلترها را جایگزین استراتژی پایه نکنید؛ در حد تنظیم اختیاری برای دمو و کنار نسخهٔ پایه تست شوند.

## Appendix A. Every variant on every cell: IS net % (1% risk)

| Variant | BRNUSD_15m | DAXEUR_3m | DAXEUR_5m | DAXEUR_15m | DJIUSD_15m | NDXUSD_3m | NDXUSD_5m | NDXUSD_15m | LTCUSD_15m | XAUUSD_15m |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `htf_trend:h1_above_ema50` | 67.3 | 61.9 | 57.6 | 44.4 | 34.5 | 215.6 | 157.5 | 618.7 | 60.9 | 37.7 |
| `htf_trend:h4_above_ema200` | 38.1 | 59.9 | 44.5 | 45.0 | 21.1 | 211.3 | 160.1 | 349.5 | 37.3 | 46.9 |
| `htf_trend:h1_ema50_slope` | 56.0 | 56.1 | 46.2 | 38.4 | 34.8 | 173.0 | 133.1 | 498.3 | 41.8 | 34.9 |
| `vwap_side:ny_vwap` | 67.1 | 136.1 | 74.0 | 71.3 | 50.3 | 326.3 | 319.7 | 1,071.7 | 87.5 | 38.7 |
| `vwap_side:utc_vwap` | 64.8 | 95.3 | 32.3 | 51.5 | 33.8 | 261.5 | 223.5 | 980.4 | 86.0 | 40.1 |
| `box_size:box_mid50_w20` | 39.5 | 61.4 | 32.9 | 41.7 | 22.9 | 135.6 | 122.9 | 365.8 | 72.4 | 16.3 |
| `box_size:box_mid50_w60` | 13.2 | 39.2 | 21.9 | 42.9 | 24.8 | 147.1 | 92.1 | 360.7 | 65.6 | 17.6 |
| `fvg_quality:disp_body_0.5` | 42.6 | 49.9 | 32.0 | 19.4 | 13.3 | 87.0 | 93.2 | 228.8 | 55.9 | 12.9 |
| `fvg_quality:disp_body_0.75` | 21.7 | 47.2 | 21.2 | 1.1 | 14.1 | 52.2 | 33.0 | 98.0 | 26.1 | 9.2 |
| `fvg_quality:gap_0.5atr` | 16.3 | 43.1 | 23.8 | 19.0 | 24.3 | 121.6 | 147.1 | 157.3 | 7.4 | 10.4 |
| `fvg_quality:break_0.25atr` | 65.8 | 151.0 | 79.0 | 68.7 | 40.2 | 298.8 | 267.1 | 990.9 | 91.2 | 36.7 |
| `fvg_quality:break_0.5atr` | 58.6 | 145.4 | 67.9 | 61.3 | 32.7 | 299.3 | 201.9 | 827.0 | 102.5 | 31.5 |
| `dow:no_fri` | 35.6 | 76.2 | 53.0 | 54.2 | 20.5 | 168.8 | 167.9 | 683.2 | 80.6 | 32.8 |
| `dow:no_mon` | 59.3 | 132.9 | 82.6 | 60.7 | 42.6 | 281.6 | 283.7 | 611.7 | 64.9 | 34.4 |
| `dow:no_fri_mon` | 27.9 | 55.2 | 48.3 | 39.2 | 17.2 | 131.5 | 142.7 | 347.0 | 49.9 | 26.8 |
| `dow:gap_day_0.25` | 63.0 | 150.6 | 74.9 | 71.8 | 41.2 | 334.1 | 314.1 | 1,189.3 | 98.8 | 37.7 |
| `regime:adx15_ge20` | 54.5 | 185.7 | 64.6 | 41.1 | 41.1 | 301.8 | 258.0 | 839.0 | 50.6 | 45.6 |
| `regime:adx15_ge25` | 26.2 | 72.7 | 45.0 | 15.7 | 39.9 | 178.9 | 172.7 | 465.3 | 26.1 | 36.2 |
| `regime:adx15_lt20` | 9.3 | -7.5 | 14.4 | 26.2 | 3.9 | 10.3 | 18.3 | 32.8 | 32.0 | -3.3 |
| `regime:atr_prev_lt_q75` | 41.5 | 116.6 | 59.5 | 50.9 | 36.3 | 231.7 | 222.7 | 499.4 | 63.9 | 23.1 |
| `confluence:room_pdh_0.5` | 38.6 | 116.0 | 59.7 | 48.4 | 13.9 | 117.3 | 109.5 | 288.0 | 71.5 | 11.6 |
| `confluence:room_pdh_1.0` | 32.5 | 112.8 | 51.4 | 44.9 | 13.3 | 107.9 | 95.2 | 257.0 | 73.6 | 12.9 |
| `confluence:break_pdh` | 24.5 | 16.9 | 24.1 | 23.9 | 29.9 | 98.2 | 121.6 | 223.8 | 19.2 | 27.1 |
| `confluence:prev_open_side` | 49.9 | 78.9 | 33.8 | 36.0 | 39.8 | 223.0 | 172.2 | 436.4 | 50.7 | 31.2 |
| `confluence:round_room_0.5` | 55.0 | 90.6 | 55.9 | 30.9 | 40.6 | 259.4 | 222.1 | 783.0 | 88.5 | 23.0 |
| `time:before_1400` | 69.0 | 162.7 | 69.3 | 61.0 | 30.4 | 278.1 | 278.7 | 543.2 | 78.1 | 50.3 |
| `time:before_1500` | 69.4 | 167.8 | 82.3 | 69.5 | 38.8 | 334.2 | 306.4 | 943.8 | 89.9 | 46.4 |
| `cost_guard:costR_le_0.05` | 40.8 | 140.3 | 57.9 | 69.7 | 41.8 | 330.0 | 298.4 | 55.5 | 86.9 | 14.0 |
| `cost_guard:costR_le_0.08` | 54.3 | 161.4 | 80.8 | 74.9 | 47.3 | 332.4 | 314.4 | 220.2 | 136.2 | 34.4 |
| `exit:be_0.5R` | 63.8 | 172.0 | 104.5 | 81.8 | 57.8 | 227.6 | 216.1 | 706.3 | 89.3 | 30.2 |
| `exit:trail_1R` | 67.1 | 139.1 | 86.5 | 78.1 | 46.9 | 277.5 | 341.0 | 739.3 | 101.4 | 40.7 |
| `exit:time_60m` | 37.1 | 51.5 | 70.6 | 62.4 | 49.1 | 66.8 | 72.8 | 950.0 | 65.0 | 14.1 |
| `exit:time_120m` | 57.6 | 79.3 | 80.8 | 56.0 | 40.7 | 138.7 | 96.4 | 1,017.9 | 80.7 | 27.0 |

## Appendix B. Every variant on every cell: OOS net % (1% risk; `*` = real improvement pass)

| Variant | BRNUSD_15m | DAXEUR_3m | DAXEUR_5m | DAXEUR_15m | DJIUSD_15m | NDXUSD_3m | NDXUSD_5m | NDXUSD_15m | LTCUSD_15m | XAUUSD_15m |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `htf_trend:h1_above_ema50` | 12.4 | 59.8 | 52.7 | 39.9 | 27.1* | 49.7 | 30.3 | 165.3 | 30.0 | 13.2 |
| `htf_trend:h4_above_ema200` | 4.2 | 40.1 | 37.2 | 24.2 | 14.7 | 36.5 | 36.8 | 95.3 | 34.0 | 16.7 |
| `htf_trend:h1_ema50_slope` | 17.6 | 60.1 | 53.4 | 34.6 | 24.5 | 38.1 | 21.0 | 179.1 | 31.3 | 16.7 |
| `vwap_side:ny_vwap` | 21.5* | 89.9 | 91.5 | 56.1 | 25.1 | 63.6 | 53.5 | 204.9* | 70.7 | 24.1* |
| `vwap_side:utc_vwap` | 21.0* | 52.6 | 62.5 | 44.6 | 33.0 | 59.2 | 32.9 | 192.7 | 53.3 | 19.0 |
| `box_size:box_mid50_w20` | 7.4 | 45.5 | 24.8 | 20.9 | 8.6 | 39.9 | 26.3 | 62.7 | 35.2 | 15.4 |
| `box_size:box_mid50_w60` | 10.0 | 27.3 | 31.6 | 25.0 | 7.4 | 28.7 | 29.2 | 70.4 | 28.1 | 6.9 |
| `fvg_quality:disp_body_0.5` | 14.5 | 15.5 | 45.8 | 20.0 | 18.1 | 24.0 | 0.1 | 42.8 | 44.9 | 2.4 |
| `fvg_quality:disp_body_0.75` | 8.5 | 12.2 | 17.4 | 13.0 | 12.8 | 25.3 | 7.6 | 20.9 | 29.2 | 2.7 |
| `fvg_quality:gap_0.5atr` | 9.4 | 9.0 | 19.9 | 20.0 | 5.4 | 26.2 | 16.7 | 27.0 | 34.1 | 6.4 |
| `fvg_quality:break_0.25atr` | 15.7 | 92.4 | 91.1 | 54.7 | 25.7 | 75.3* | 40.9 | 207.9* | 76.6 | 17.0 |
| `fvg_quality:break_0.5atr` | 15.4 | 76.1 | 88.4 | 48.0 | 26.8 | 77.4* | 37.4 | 170.9 | 74.9 | 17.4 |
| `dow:no_fri` | 12.7 | 59.1 | 84.8 | 45.2 | 16.3 | 59.3 | 39.9 | 137.4 | 54.4 | 16.2 |
| `dow:no_mon` | 17.8 | 69.9 | 67.4 | 46.9 | 25.1 | 67.7 | 48.2 | 133.3 | 76.2 | 21.4 |
| `dow:no_fri_mon` | 11.0 | 38.5 | 54.5 | 34.6 | 15.7 | 55.7 | 37.4 | 84.1 | 53.2 | 13.9 |
| `dow:gap_day_0.25` | 21.3 | 89.0 | 91.9 | 54.9 | 26.8* | 70.0 | 52.3* | 212.1* | 77.5 | 23.0 |
| `regime:adx15_ge20` | 10.3 | 69.1 | 67.6 | 42.0 | 26.9* | 81.5* | 50.2 | 180.1 | 43.7 | 21.1 |
| `regime:adx15_ge25` | 8.1 | 38.5 | 44.7 | 33.3 | 24.7 | 69.4 | 39.5 | 151.7 | 24.4 | 13.9 |
| `regime:adx15_lt20` | 8.5 | 15.4 | 19.4 | 11.6 | -0.8 | -5.5 | 0.5 | 7.4 | 23.6 | 2.3 |
| `regime:atr_prev_lt_q75` | 10.0 | 62.1 | 59.0 | 36.0 | 10.8 | 24.9 | 10.1 | 83.9 | 39.4 | 12.3 |
| `confluence:room_pdh_0.5` | 5.1 | 69.2 | 46.3 | 37.8 | 8.2 | 38.3 | 24.9 | 60.4 | 57.1 | 11.1 |
| `confluence:room_pdh_1.0` | 4.6 | 54.1 | 40.5 | 29.5 | 10.4 | 28.5 | 21.9 | 57.5 | 54.3 | 11.8 |
| `confluence:break_pdh` | 14.2 | 11.7 | 36.7 | 16.6 | 18.3 | 31.3 | 23.6 | 96.2 | 18.5 | 11.3 |
| `confluence:prev_open_side` | 14.0 | 68.9 | 57.1 | 40.3 | 21.4 | 27.9 | 14.1 | 112.5 | 37.6 | 15.0 |
| `confluence:round_room_0.5` | 17.7 | 58.8 | 50.5 | 24.5 | 18.1 | 54.2 | 37.5 | 166.1 | 69.9 | 6.7 |
| `time:before_1400` | 19.8* | 90.4 | 102.5* | 52.0 | 21.7 | 70.1 | 52.7* | 130.5 | 64.1 | 14.5 |
| `time:before_1500` | 22.8* | 94.2 | 99.0 | 56.6 | 19.4 | 69.1 | 50.1 | 195.7 | 69.4 | 22.4 |
| `cost_guard:costR_le_0.05` | 5.4 | 90.7 | 95.6 | 54.6 | 26.6* | 72.1* | 51.3* | 47.4 | 31.4 | 22.5 |
| `cost_guard:costR_le_0.08` | 10.0 | 97.5* | 97.7 | 55.2 | 25.3 | 71.6 | 51.0 | 77.5 | 51.1 | 21.6 |
| `exit:be_0.5R` | 15.6 | 70.6 | 76.0 | 57.1 | 31.4* | 73.7* | 47.9 | 111.7 | 71.7 | 24.0* |
| `exit:trail_1R` | 19.6 | 97.3 | 100.1 | 60.1* | 25.8 | 77.3* | 42.2 | 114.7 | 81.9 | 25.4* |
| `exit:time_60m` | 22.3* | 63.4 | 84.0 | 36.1 | 30.1* | 45.3 | 37.3 | 176.3 | 60.8 | 18.7 |
| `exit:time_120m` | 23.0* | 66.1 | 94.0 | 47.1 | 33.5 | 69.0 | 40.8 | 199.2 | 66.4 | 19.5 |

(OOS net % of the base rows: BRNUSD_15m 19.60%; DAXEUR_3m 95.23%; DAXEUR_5m 100.13%; DAXEUR_15m 58.42%; DJIUSD_15m 25.80%; NDXUSD_3m 71.57%; NDXUSD_5m 50.97%; NDXUSD_15m 200.73%; LTCUSD_15m 77.52%; XAUUSD_15m 23.86%.)
