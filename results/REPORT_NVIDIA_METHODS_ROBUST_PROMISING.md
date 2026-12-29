# NVIDIA Repo Methods on All ROBUST and PROMISING Versions

**Method adapted from two NVIDIA repos, not the repo code, applied to every ROBUST and PROMISING cell in this repository: (1) the closed-loop signal-discovery workflow from `quantitative-signal-discovery-agent` (feature library -> candidate signals -> mean Rank IC + p-value screen -> multiple-testing control -> filters tested OOS), and (2) the Mean-CVaR / Mean-Variance portfolio optimisation from `portfolio-optimization` (local scipy HiGHS LP / SLSQP, walk-forward rebalancing). Same data, costs, splits and gates as the repo reports.**

## 0. Scope and honesty statement

- **The two NVIDIA repos were not run.** `quantitative-signal-discovery-agent` is an NVIDIA GPU/AI blueprint that needs `NVIDIA_API_KEY`, an LLM endpoint and yfinance S&P 500 data; `portfolio-optimization` needs an NVIDIA GPU (H100), cuOpt and RAPIDS cuML. This environment has no GPU, no NVIDIA API key, no cuOpt and no RAPIDS. **No result below comes from repo code.** Each method was re-implemented in Python (`python/nvidia_methods/`) on the repo's own Dukascopy 1-minute data and stored trade lists: "method adapted from repo X, not the repo code".
- **What each adaptation keeps from the repo method:** the discovery repo's closed loop (a fixed catalogue of 26 features/operators, forward-return targets, mean Rank IC with p-values, accept/reject with a multiple-testing penalty, then translate accepted signals into trading rules and validate out of sample) without an LLM; the portfolio repo's two optimisation problems (Mean-CVaR as a linear programme over historical scenarios, Mean-Variance quadratic programme) with long-only weights summing to one, per-asset caps and walk-forward rebalancing.
- **Data and split:** Dukascopy 1-minute bid, 2021-01-01..2025-12-30, 11 symbols (NDXUSD, DJIUSD, SPXUSD, DAXEUR, EURUSD, XAUUSD, XAGUSD, BRNUSD, ETHUSD, LTCUSD, DSHUSD). IS 2021-01-01..2024-06-30, holdout 2024-07-01..2025-12-30. Costs (half spread per side, 4.20 USD/lot round turn on FX/metals, 0.015%/day swap, no commission on the rest) are already inside the stored trade `r` of every cell; no trade is re-simulated and no cost is added twice.
- **What is new:** only the feature catalogue and the weight vectors. The 102 cells keep their existing entries, exits, stops, targets and sizing rules.

## 1. Inventory of ROBUST and PROMISING versions

| Source study | ROBUST | PROMISING | Total |
|---|---:|---:|---:|
| Master list `results/master_prop_ready_strategies.csv` (Trend-Pullback, ORB 11-symbol MULTITF, Multi-Agent reference, Multi-Agent capped +-8R, Primitive Discovery, OR Momentum, Agent Teams) | 13 | 58 | 71 |
| CLM hidden divergence (`results/clm_hidden_divergence/clm_top_cells.csv`) | 2 | 2 | 4 |
| Six-indicator NY-box (`results/six_indicator_strategies/six_cells.csv`; the 8 ROBUST + 2 PROMISING cells) | 8 | 2 | 10 |
| NY-box filters that passed OOS (`results/nybox_filters/nybox_filters_selected.csv`, role = best_passing) | 8 | 1 | 9 |
| Three classic strategies (`results/three_classic_strategies/selected.csv`, gate rows) + Turnaround DSHUSD rsi14_lt50 pass | 8 | 3 | 11 |
| **Total** | 39 | 66 | 105 |

Master-list breakdown:

| Master-list strategy | ROBUST | PROMISING | Total |
|---|---:|---:|---:|
| Trend-Pullback | 4 | 15 | 19 |
| Multi-Agent reference | 3 | 10 | 13 |
| ORB 11-symbol MULTITF | 2 | 6 | 8 |
| Multi-Agent capped +/-8R | 1 | 5 | 6 |
| Agent Teams PRICE_ACTION_SMC | 0 | 6 | 6 |
| Agent Teams META | 1 | 4 | 5 |
| Agent Teams BREAKOUT | 2 | 3 | 5 |
| Primitive Discovery | 0 | 3 | 3 |
| Agent Teams MOMENTUM | 0 | 3 | 3 |
| OR Momentum | 0 | 2 | 2 |
| Agent Teams TREND | 0 | 1 | 1 |

- **Inventory count: 105 ROBUST/PROMISING cells (39 ROBUST, 66 PROMISING). 102 are used in the tests; 3 are listed but excluded (see below).**
- Hooper stacked dip (`results/hooper_stacked_dip/plain_per_symbol.csv`, `variants.csv`): 0 ROBUST and 0 PROMISING rows (best plain row DAXEUR is WEAK; 0 of 396 variant rows pass). Nothing to add from that study.
- **Excluded, 3 cells:** Primitive Discovery NDXUSD 5m, DAXEUR 5m, ETHUSD 5m (PROMISING, master list). Their stored trade list `results/multiagent_modes/trades_discovery/{sym}_5m_full.csv` is stale: it stops at 2025-02-20 and has 73 OOS trades for NDXUSD 5m while the study row (and `discovery_top_cells.csv`) reports 123 OOS trades for the final config. No other trade list exists for the final config, so these 3 cells are not tested.
- **Three-classic scope:** `selected.csv` has 10 gate-passing rows (7 ROBUST + 3 PROMISING) and the report lists one more full-bar pass (DSHUSD Turnaround `rsi_atr_filter:rsi14_lt50`, ROBUST). All 11 are included (the rsi14_lt50 trades are rebuilt from the base trade list with the published rule `daily_RSI14_prev < 50` and match the report: 43 OOS trades, +5.94%). The `filter_matrix.csv` of that study lists 37 gate-labelled rows in total (26 ROBUST, 11 PROMISING, many filter x symbol pairs); the trade lists of the other variants were not stored by that study, so they cannot be scored here without re-simulating. `stop_loss:stop_2atr` DSHUSD ROBUST is one of them and is not included.
- Dedupe: no cell_id is duplicated. The master list already merged the identical capped Multi-Agent rerun rows. Cells from different studies that trade the same symbol/timeframe are kept separate (different configs).
- Trade lists: 101 of 102 used cells rebuild the study OOS net within 0.6 pp by compounding the stored trades (1 outlier: ORM_DAXEUR_5m, fixed 10-contract cell whose study reports the additive sum of `pnl / 10000`; +93.06%). All trade counts match. Costs, entries and exits are already inside the stored trades; nothing was re-simulated.

## 2. Method 1a: closed-loop signal discovery - feature library and IC screen (IS only)

**Feature/operator catalogue (26 features, all computed on 1-minute bars with data up to the close of bar t):**

| Group | Features | Definition |
|---|---|---|
| Candle shape | `ibs`, `body_frac`, `upper_wick_frac`, `lower_wick_frac` | IBS = (close-low)/(high-low); body and wick fractions of the 1-minute bar |
| Location vs VWAP / range | `vwap_z`, `range_pos_60` | distance from the UTC-day cumulative typical-price VWAP in 1m ATR14 units; position of close in the trailing 60-bar high-low range |
| Volatility / activity | `atr_z_240`, `tick_z`, `spike_flag` | ATR14 z-score over 240 bars; active-minute count in the last 15 bars z-scored over 1440 bars (the data has no volume column, so tick-volume is proxied by active minutes); 1-bar return beyond 3 standard deviations of the last 240 bars |
| Oscillators | `rsi14`, `adx14` | RSI(14) and ADX(14) on 1-minute highs/lows/closes |
| Time | `tod_sin`, `tod_cos`, `dow` | UTC minute of day (sin/cos), UTC weekday |
| Daily / weekly levels | `gap_prev_close`, `gap_flag`, `dist_pdh`, `dist_pdl`, `dist_pwh`, `dist_pwl` | open vs previous UTC-day close in bps; gap flag (gap > 0.5 previous-day ATR); close vs previous day / previous week high / low in previous-day ATR units |
| Trend / momentum | `ema_slope`, `mom_1`, `mom_5`, `mom_15`, `mom_30`, `mom_60` | EMA20 10-bar slope in ATR units; return over k bars in ATR units |

**IC design:** for the four fixed horizons (1, 5, 15, 30 bars) the Spearman Rank IC is computed on the 1-minute bars of each IS day, then averaged across days; the p-value is a two-sided t-test across days (days are the independent unit, so overlapping 1-minute bars do not inflate t). For `hold_to_close` the horizon is one observation per day (bar at one third of the day, return from that bar to the UTC-day close) and the IC is a Spearman across IS days: a per-bar rank IC against "remaining return to close" is mechanically -1 for price-level features and is not used. 1,430 tests in total (11 symbols x 26 features x 5 horizons). Acceptance: |IC| >= 0.02 and p <= 0.05, plus Benjamini-Hochberg (and Bonferroni as a check) over all tests.

| Horizon | Tests | Finite p | abs(IC) >= 0.02 | Nominal p <= 0.05 | BH q <= 0.05 |
|---|---:|---:|---:|---:|---:|
| 1m | 286 | 275 | 155 | 155 | 155 |
| 5m | 286 | 275 | 167 | 167 | 167 |
| 15m | 286 | 275 | 154 | 154 | 154 |
| 30m | 286 | 275 | 157 | 157 | 157 |
| hold_to_close | 286 | 286 | 144 | 21 | 17 |

**Result:** 1430 tests, 1386 with a finite p-value (44 rows had fewer than 30 usable days and no test; features: dow 15m, dow 1m, dow 30m, dow 5m). |IC| >= 0.02: 777; p <= 0.05: 919; nominal acceptance (|IC| >= 0.02 and p <= 0.05): 654; **after Benjamini-Hochberg q <= 0.05: 650**; Bonferroni: 637. The largest |mean IC| is 0.289. The p-values are tiny because the t-test is across ~1,000 days with small day-to-day IC variance, so the |IC| >= 0.02 floor is the binding screen. Many accepted tests are the same economic signal: `dist_pdh`, `dist_pdl`, `dist_pwh`, `dist_pwl` are identical within a day (they differ only by a constant), and momentum/oscillator features are correlated. The closed loop therefore keeps them as separate candidates but they are not independent discoveries.

Accepted tests per symbol:

| Symbol | Tests | Accepted (BH, abs(IC) >= 0.02) | Share |
|---|---:|---:|---:|
| NDXUSD | 130 | 50 | 38% |
| DJIUSD | 130 | 55 | 42% |
| SPXUSD | 130 | 57 | 44% |
| DAXEUR | 130 | 53 | 41% |
| EURUSD | 130 | 59 | 45% |
| XAUUSD | 130 | 58 | 45% |
| XAGUSD | 130 | 72 | 55% |
| BRNUSD | 130 | 54 | 42% |
| ETHUSD | 130 | 50 | 38% |
| LTCUSD | 130 | 72 | 55% |
| DSHUSD | 130 | 70 | 54% |

Top 15 tests by |mean Rank IC|:

| Symbol | Feature | Horizon | Mean daily Rank IC | t | p | BH q | Days | Accepted |
|---|---|---|---:|---:|---:|---:|---:|---|
| DSHUSD | `dow` | hold_to_close | -0.2885 | -10.7 | 1.28e-25 | 2.77e-25 | 1262 | yes |
| DSHUSD | `dist_pdl` | hold_to_close | -0.2740 | -10.1 | 6.06e-23 | 1.26e-22 | 1249 | yes |
| LTCUSD | `dist_pdh` | 30m | -0.2615 | -85.2 | 0.00e+00 | 0.00e+00 | 1263 | yes |
| LTCUSD | `dist_pdl` | 30m | -0.2615 | -85.2 | 0.00e+00 | 0.00e+00 | 1263 | yes |
| LTCUSD | `dist_pwh` | 30m | -0.2615 | -85.2 | 0.00e+00 | 0.00e+00 | 1263 | yes |
| LTCUSD | `dist_pwl` | 30m | -0.2615 | -85.2 | 0.00e+00 | 0.00e+00 | 1263 | yes |
| DSHUSD | `dist_pdh` | 30m | -0.2529 | -80.1 | 0.00e+00 | 0.00e+00 | 1261 | yes |
| DSHUSD | `dist_pdl` | 30m | -0.2529 | -80.1 | 0.00e+00 | 0.00e+00 | 1261 | yes |
| DSHUSD | `dist_pwh` | 30m | -0.2529 | -80.1 | 0.00e+00 | 0.00e+00 | 1261 | yes |
| DSHUSD | `dist_pwl` | 30m | -0.2529 | -80.1 | 0.00e+00 | 0.00e+00 | 1261 | yes |
| LTCUSD | `gap_prev_close` | 30m | -0.2523 | -84.5 | 0.00e+00 | 0.00e+00 | 1276 | yes |
| ETHUSD | `dist_pdh` | 30m | -0.2460 | -79.7 | 0.00e+00 | 0.00e+00 | 1263 | yes |
| ETHUSD | `dist_pdl` | 30m | -0.2460 | -79.7 | 0.00e+00 | 0.00e+00 | 1263 | yes |
| ETHUSD | `dist_pwh` | 30m | -0.2460 | -79.7 | 0.00e+00 | 0.00e+00 | 1263 | yes |
| ETHUSD | `dist_pwl` | 30m | -0.2460 | -79.7 | 0.00e+00 | 0.00e+00 | 1263 | yes |

Accepted (BH) tests per feature:

| Feature | Accepted tests (of 55) | Feature | Accepted tests (of 55) |
|---|---:|---|---:|
| ibs | 18 | dist_pwl | 45 |
| vwap_z | 44 | ema_slope | 43 |
| atr_z_240 | 2 | range_pos_60 | 41 |
| rsi14 | 35 | spike_flag | 9 |
| adx14 | 3 | gap_flag | 5 |
| tick_z | 0 | mom_1 | 25 |
| tod_sin | 0 | mom_5 | 42 |
| tod_cos | 0 | mom_15 | 43 |
| dow | 1 | mom_30 | 43 |
| gap_prev_close | 44 | mom_60 | 44 |
| dist_pdh | 45 | body_frac | 17 |
| dist_pdl | 45 | upper_wick_frac | 5 |
| dist_pwh | 45 | lower_wick_frac | 6 |

## 3. Method 1b: accepted features as filters - OOS test against the repo bar

**Rule (nothing tuned on OOS):** for each cell, each accepted feature of its symbol (best horizon by |IC|), direction = sign of the IC, threshold = IS median of the feature at the cell's IS entry bars. A trade is kept if the feature, read on the last closed 1-minute bar at or before the entry timestamp, is in the favourable half of its IS entry distribution. The same threshold is then applied to the OOS trades.

**Pass bar (same as the repo's filter-improvement bar):** at least 30 OOS trades; OOS net higher than the base cell; OOS PF not lower; OOS max DD not worse; OOS worst day not worse; 4-fold walk-forward (2022H1, 2022H2, 2023H1, 2023H2, fixed split of the repo six-indicator study) at least 3/4 positive; neighbour stability (the filter also beats the base OOS net at thresholds set at the IS 40th and 60th percentiles); bootstrap MC P12 not higher than base; and IS net not lower than base. MC P12 = share of 2,000 bootstrap resamples of the OOS trade list with max drawdown >= 12%.

**Totals:** 1659 filter tests on 100 cells. OOS net up: 286 rows; OOS net up with >= 30 OOS trades: 197 rows on 45 cells; **rows that pass the full bar: 8 on 4 cells.**

| Bar criterion | Rows that pass this criterion (of 1659) |
|---|---:|
| OOS_NET_NOT_UP | 286 |
| OOS_PF_NOT_UP | 780 |
| OOS_TRADES_LT_30 | 1155 |
| OOS_DD_WORSE | 1233 |
| OOS_WD_WORSE | 1657 |
| WF_LT_3 | 1209 |
| NEIGHBOUR_UNSTABLE | 187 |
| MC_P12_WORSE | 1413 |
| IS_NET_LOWER | 83 |
| **All criteria (pass_bar)** | 8 |

**Filters that pass the full bar OOS:**

| Cell | Gate | Feature | Horizon | IC | Dir | Base OOS tr | Base OOS net % | Base PF | Base DD % | Base WD % | Filt OOS tr | Filt OOS net % | Filt PF | Filt DD % | Filt WD % | WF | MC P12 base -> filt | IS net % base -> filt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AT-BREAKOUT_NDXUSD_1m | ROBUST | `mom_30` | 30m | -0.058 | low | 124 | 3.68 | 1.13 | 5.33 | -1.00 | 59 | 12.86 | 2.03 | 3.88 | -1.00 | 3 | 0.066 -> 0.001 | 35.8 -> 40.8 |
| AT-BREAKOUT_NDXUSD_1m | ROBUST | `mom_15` | 30m | -0.041 | low | 124 | 3.68 | 1.13 | 5.33 | -1.00 | 58 | 11.69 | 1.92 | 2.83 | -1.00 | 3 | 0.066 -> 0.000 | 35.8 -> 39.8 |
| AT-BREAKOUT_NDXUSD_1m | ROBUST | `mom_5` | 5m | -0.033 | low | 124 | 3.68 | 1.13 | 5.33 | -1.00 | 59 | 9.46 | 1.70 | 3.71 | -1.00 | 3 | 0.066 -> 0.001 | 35.8 -> 41.2 |
| AT-BREAKOUT_NDXUSD_1m | ROBUST | `rsi14` | 30m | -0.022 | low | 124 | 3.68 | 1.13 | 5.33 | -1.00 | 64 | 12.60 | 1.87 | 3.70 | -1.00 | 3 | 0.066 -> 0.001 | 35.8 -> 41.4 |
| MAref_NDXUSD_1m | ROBUST | `dist_pdh` | 30m | -0.158 | low | 73 | 2.75 | 1.09 | 8.05 | -1.03 | 30 | 14.77 | 2.25 | 2.62 | -1.03 | 4 | 0.339 -> 0.001 | 72.9 -> 74.4 |
| CLM_DAXEUR_15m | PROMISING | `ema_slope` | 30m | -0.060 | low | 70 | 17.84 | 1.38 | 8.12 | -3.37 | 38 | 31.28 | 2.40 | 3.52 | -3.37 | 3 | 0.317 -> 0.019 | 43.9 -> 49.2 |
| TP_LTCUSD_15m_et | PROMISING | `mom_1` | 1m | -0.096 | low | 334 | 2.36 | 1.06 | 8.30 | -0.68 | 244 | 8.16 | 1.28 | 4.61 | -0.68 | 3 | 0.025 -> 0.000 | 23.1 -> 23.8 |
| TP_LTCUSD_15m_et | PROMISING | `body_frac` | 1m | -0.088 | low | 334 | 2.36 | 1.06 | 8.30 | -0.68 | 285 | 6.10 | 1.17 | 4.62 | -0.68 | 3 | 0.025 -> 0.002 | 23.1 -> 23.6 |

**Largest OOS net gains among tests with >= 30 OOS trades (failed rows, to show why they fail):**

| Cell | Feature | Horizon | Base OOS net % | Filt OOS net % | Delta pp | Filt OOS tr | WF | Fail reasons |
|---|---|---|---|---|---|---|---|---|
| MAref_NDXUSD_1m | `vwap_z` | 30m | 2.75 | 17.98 | +15.23 | 38 | 3 | IS_NET_LOWER |
| CLM_DAXEUR_15m | `mom_60` | 30m | 17.84 | 32.89 | +15.06 | 42 | 2 | WF_LT_3;IS_NET_LOWER |
| CLM_DAXEUR_15m | `ema_slope` | 30m | 17.84 | 31.28 | +13.45 | 38 | 3 |  |
| TP_DAXEUR_15m_own | `ibs` | 1m | 24.38 | 36.84 | +12.47 | 43 | 3 | IS_NET_LOWER |
| MAref_NDXUSD_1m | `dist_pdh` | 30m | 2.75 | 14.77 | +12.03 | 30 | 4 |  |
| TP_NDXUSD_5m_et | `mom_30` | 30m | 22.17 | 33.67 | +11.50 | 42 | 3 | NEIGHBOUR_UNSTABLE;IS_NET_LOWER |
| AT-BREAKOUT_NDXUSD_1m | `dist_pdh` | 30m | 3.68 | 15.08 | +11.39 | 57 | 1 | WF_LT_3;IS_NET_LOWER |
| ORB_NDXUSD_1m | `rsi14` | 30m | 7.06 | 17.76 | +10.71 | 49 | 2 | WF_LT_3;IS_NET_LOWER |
| ORB_DAXEUR_3m | `mom_1` | 1m | 3.97 | 13.78 | +9.81 | 51 | 4 | IS_NET_LOWER |
| TP_SPXUSD_15m_et | `mom_15` | 30m | 6.72 | 16.24 | +9.52 | 71 | 3 | IS_NET_LOWER |
| AT-BREAKOUT_NDXUSD_1m | `mom_30` | 30m | 3.68 | 12.86 | +9.18 | 59 | 3 |  |
| TP_NDXUSD_5m_et | `range_pos_60` | 30m | 22.17 | 31.25 | +9.07 | 40 | 4 | IS_NET_LOWER |

**Reading:** the strongest filters are mean-reversion confirmations on the fast index cells: "do not enter when the short-term momentum is already against the setup" (`mom_30`, `mom_15`, `mom_5`, `rsi14` low-direction on AT-BREAKOUT_NDXUSD_1m; `dist_pdh` low-direction on MAref_NDXUSD_1m), "low EMA slope" on CLM_DAXEUR_15m and "small 1-bar momentum / bearish body" on TP_LTCUSD_15m_et. They roughly double or triple OOS net and cut drawdown in half, but almost always cut the trade count in about half and lower IS net (IS_NET_LOWER appears in 1576 rows of 1659; the IS filter was never part of the IC decision). In 4 cells out of 102 the improvement survives every check; the other 96 cells have no filter that passes.

## 4. Method 2: Mean-CVaR and Mean-Variance portfolio over all 102 cells

**Construction:** daily P&L series of each of the 102 used cells from its stored trade list (48,831 trades in total, 14,610 OOS; 1,756 dates with at least one trade; 1,235 IS-trading days and 521 OOS-trading days). A trade's daily P&L is `r x risk` in % of the cell's own equity: at risk 1% the series of every cell rebuilds the repo OOS net (median difference 0.000 pp; one outlier ORM_DAXEUR_5m, fixed 10-contract cell, +42.7 pp because its study adds `pnl/10000` instead of compounding). The 0.05% series is the 1% series x 0.05 (risk sizing is linear; costs scale with size; no leverage cap binds at these levels). Portfolio daily return = sum over cells of weight x cell daily return, compounded daily.
**Optimisers and constraints:** Mean-CVaR with the Rockafellar-Uryasev linear programme (HiGHS via `scipy.optimize.linprog`), CVaR at alpha = 0.95 on daily scenarios from the trailing window (up to 756 trading days, minimum 126), objective `max mean.w - lambda x CVaR` (lambda 0.5 base, lambda 0.05 as a return-seeking variant). Mean-Variance: `max mean.w - gamma/2 x w'Cov w`, gamma = 1, SLSQP. Constraints for both: long-only, sum of weights = 1, per-cell cap 0.25 or 0.34, no leverage. Cells need at least 10 trading days with trades in the trailing window to be eligible. Rebalancing walk-forward monthly or quarterly on the first trading day of the month/quarter, using only data strictly before the rebalance date; first rebalance 2022-01 (48 monthly, 16 quarterly rebalances). The weights and the trailing windows use no OOS data.
**Risk convention:** "risk 1%" means each cell's own trade risks 1% of its sleeve; a cell with weight w therefore risks w x 1% of the portfolio per trade. "Flat risk, 0.05% per trade" is different: all 102 cells trade the same account, each trade risking 0.05% of it (weights sum to 102, not 1). That is the way the repo's portfolio Set A / Set B merged trades on one account, so it is the like-for-like comparison with those sets.

### 4.1 OOS 2024-07-01..2025-12-30, risk 0.05% per sleeve (portfolio weights sum to 1)

| Portfolio | Risk | Net % | Max DD % | Worst day % | Worst month % | Losing months | PF | Prop pass |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Equal weight, all 102 cells (static) | 0.05% | 0.89 | 0.04 | -0.011 | -0.005 | 1/18 | 2.54 | pass |
| Equal weight, eligible cells, monthly | 0.05% | 0.89 | 0.04 | -0.011 | -0.005 | 1/18 | 2.54 | pass |
| Mean-CVaR, lam 0.5, cap 0.25, monthly | 0.05% | 0.35 | 0.05 | -0.018 | -0.013 | 1/18 | 1.86 | pass |
| Mean-CVaR, lam 0.5, cap 0.34, monthly | 0.05% | 0.33 | 0.05 | -0.018 | -0.013 | 1/18 | 1.80 | pass |
| Mean-CVaR, lam 0.5, cap 0.25, quarterly | 0.05% | 0.39 | 0.04 | -0.018 | -0.013 | 1/18 | 2.04 | pass |
| Mean-CVaR, lam 0.05, cap 0.25, monthly | 0.05% | 3.57 | 0.34 | -0.061 | -0.202 | 1/18 | 1.89 | pass |
| Mean-CVaR, lam 0.05, cap 0.34, monthly | 0.05% | 4.10 | 0.38 | -0.058 | -0.187 | 2/18 | 1.84 | pass |
| Mean-Variance, gamma 1, cap 0.25, monthly | 0.05% | 1.49 | 0.11 | -0.025 | -0.054 | 1/18 | 2.18 | pass |
| Mean-Variance, gamma 1, cap 0.34, monthly | 0.05% | 1.45 | 0.11 | -0.025 | -0.056 | 1/18 | 2.17 | pass |
| Mean-Variance, gamma 1, cap 0.25, quarterly | 0.05% | 1.40 | 0.10 | -0.022 | -0.052 | 1/18 | 2.15 | pass |
| Top-10 by IS Sharpe, equal weight, monthly | 0.05% | 1.71 | 0.12 | -0.033 | -0.029 | 1/18 | 2.08 | pass |
| Top-20 by IS CVaR, equal weight, monthly | 0.05% | 0.16 | 0.04 | -0.018 | -0.016 | 5/18 | 1.52 | pass |
| Best single cell by IS Sharpe, monthly | 0.05% | 0.09 | 0.15 | -0.052 | -0.008 | 8/18 | 1.23 | pass |

### 4.2 OOS 2024-07-01..2025-12-30, risk 1% per sleeve

| Portfolio | Risk | Net % | Max DD % | Worst day % | Worst month % | Losing months | PF | Prop pass |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Equal weight, all 102 cells (static) | 1% | 19.25 | 0.78 | -0.225 | -0.108 | 1/18 | 2.54 | pass |
| Equal weight, eligible cells, monthly | 1% | 19.25 | 0.78 | -0.225 | -0.108 | 1/18 | 2.54 | pass |
| Mean-CVaR, lam 0.5, cap 0.25, monthly | 1% | 7.23 | 0.93 | -0.364 | -0.255 | 1/18 | 1.86 | pass |
| Mean-CVaR, lam 0.5, cap 0.34, monthly | 1% | 6.70 | 0.93 | -0.364 | -0.255 | 1/18 | 1.80 | pass |
| Mean-CVaR, lam 0.5, cap 0.25, quarterly | 1% | 7.97 | 0.87 | -0.364 | -0.255 | 1/18 | 2.04 | pass |
| Mean-CVaR, lam 0.05, cap 0.25, monthly | 1% | 99.86 | 6.67 | -1.224 | -4.008 | 1/18 | 1.89 | pass |
| Mean-CVaR, lam 0.05, cap 0.34, monthly | 1% | 120.57 | 7.30 | -1.149 | -3.728 | 2/18 | 1.84 | pass |
| Mean-Variance, gamma 1, cap 0.25, monthly | 1% | 34.17 | 2.18 | -0.493 | -1.076 | 1/18 | 2.18 | pass |
| Mean-Variance, gamma 1, cap 0.34, monthly | 1% | 33.28 | 2.15 | -0.493 | -1.111 | 1/18 | 2.17 | pass |
| Mean-Variance, gamma 1, cap 0.25, quarterly | 1% | 31.78 | 2.06 | -0.447 | -1.034 | 1/18 | 2.15 | pass |
| Top-10 by IS Sharpe, equal weight, monthly | 1% | 40.04 | 2.31 | -0.660 | -0.592 | 1/18 | 2.08 | pass |
| Top-20 by IS CVaR, equal weight, monthly | 1% | 3.26 | 0.86 | -0.366 | -0.328 | 5/18 | 1.52 | pass |
| Best single cell by IS Sharpe, monthly | 1% | 1.74 | 2.89 | -1.034 | -0.167 | 8/18 | 1.23 | pass |

### 4.3 OOS with flat risk on one account (weights sum to 102)

| Portfolio | Risk | Net % | Max DD % | Worst day % | Worst month % | Losing months | PF | Prop pass |
|---|---|---:|---:|---:|---:|---:|---:|---|
| All 102 cells, flat risk per trade on one account | 0.05% flat | 143.80 | 3.91 | -1.149 | -0.588 | 1/18 | 2.54 | pass |
| All 102 cells, flat risk per trade on one account | 1% flat | 286551297.25 | 57.35 | -22.982 | -25.352 | 1/18 | 2.54 | FAIL |

### 4.4 Full period 2021-01..2025-12, risk 0.05% (and the repo portfolio sets, quoted)

| Portfolio | Risk | Net % | Max DD % | Worst day % | Worst month % | Losing months | PF | Prop pass |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Equal weight, all 102 cells (static) | 0.05% | 3.46 | 0.04 | -0.016 | -0.005 | 1/60 | 2.77 | pass |
| Equal weight, eligible cells, monthly | 0.05% | 3.46 | 0.04 | -0.016 | -0.005 | 1/60 | 2.78 | pass |
| Mean-CVaR, lam 0.5, cap 0.25, monthly | 0.05% | 2.81 | 0.05 | -0.020 | -0.013 | 1/60 | 2.99 | pass |
| Mean-CVaR, lam 0.5, cap 0.34, monthly | 0.05% | 2.78 | 0.05 | -0.020 | -0.013 | 1/60 | 2.97 | pass |
| Mean-CVaR, lam 0.5, cap 0.25, quarterly | 0.05% | 2.73 | 0.04 | -0.020 | -0.013 | 1/60 | 2.99 | pass |
| Mean-CVaR, lam 0.05, cap 0.25, monthly | 0.05% | 10.91 | 0.34 | -0.092 | -0.202 | 4/60 | 1.92 | pass |
| Mean-CVaR, lam 0.05, cap 0.34, monthly | 0.05% | 12.80 | 0.38 | -0.097 | -0.187 | 6/60 | 1.87 | pass |
| Mean-Variance, gamma 1, cap 0.25, monthly | 0.05% | 5.67 | 0.11 | -0.033 | -0.054 | 1/60 | 2.40 | pass |
| Mean-Variance, gamma 1, cap 0.34, monthly | 0.05% | 5.70 | 0.11 | -0.033 | -0.056 | 1/60 | 2.40 | pass |
| Mean-Variance, gamma 1, cap 0.25, quarterly | 0.05% | 5.30 | 0.10 | -0.032 | -0.052 | 1/60 | 2.29 | pass |
| Top-10 by IS Sharpe, equal weight, monthly | 0.05% | 7.56 | 0.16 | -0.046 | -0.029 | 2/60 | 2.21 | pass |
| Top-20 by IS CVaR, equal weight, monthly | 0.05% | 1.60 | 0.04 | -0.019 | -0.022 | 11/60 | 2.42 | pass |
| Best single cell by IS Sharpe, monthly | 0.05% | 8.35 | 0.44 | -0.063 | -0.166 | 10/60 | 1.95 | pass |
| All 102 cells, flat risk per trade on one account | 0.05% flat | 3015.03 | 3.91 | -1.601 | -0.588 | 1/60 | 2.77 | pass |
| Repo portfolio Set A (quoted) | 0.05% flat | 32.15 | 1.15 | -0.259 | -0.380 | 14/60 | 1.55 | pass |
| Repo portfolio Set B (quoted) | 0.05% flat | 36.47 | 0.70 | -0.258 | -0.360 | 11/60 | 1.56 | pass |

### 4.5 Holdings diagnostics (from `weight_timeseries.csv`)

| Portfolio | Rebalances | Avg cells held | Avg max weight | Top 3 names in last 3 rebalances (avg weight) |
|---|---:|---:|---:|---|
| Mean-CVaR, lam 0.5, cap 0.25, monthly | 48 | 41.8 | 0.148 | TP_DSHUSD_1m_et (0.23), TP_DSHUSD_15m_et (0.19), AT-PRICE_ACTION_SMC_LTCUSD_5m (0.06) |
| Mean-CVaR, lam 0.5, cap 0.34, monthly | 48 | 41.7 | 0.163 | TP_DSHUSD_1m_et (0.29), TP_DSHUSD_15m_et (0.16), AT-PRICE_ACTION_SMC_LTCUSD_5m (0.05) |
| Mean-CVaR, lam 0.5, cap 0.25, quarterly | 16 | 42.1 | 0.150 | TP_DSHUSD_1m_et (0.25), TP_DSHUSD_15m_et (0.12), TP_DSHUSD_3m_et (0.06) |
| Mean-CVaR, lam 0.05, cap 0.25, monthly | 48 | 6.0 | 0.250 | SIX_NDXUSD_15m (0.25), NYF_NDXUSD_15m (0.25), NYF_NDXUSD_3m (0.15) |
| Mean-CVaR, lam 0.05, cap 0.34, monthly | 48 | 5.2 | 0.340 | SIX_NDXUSD_15m (0.34), NYF_NDXUSD_15m (0.34), NYF_NDXUSD_3m (0.09) |
| Mean-Variance, gamma 1, cap 0.25, monthly | 48 | 20.1 | 0.231 | NYF_DAXEUR_5m (0.21), TP_DSHUSD_1m_et (0.17), NYF_NDXUSD_15m (0.13) |
| Mean-Variance, gamma 1, cap 0.34, monthly | 48 | 19.3 | 0.283 | NYF_DAXEUR_5m (0.20), TP_DSHUSD_1m_et (0.20), NYF_NDXUSD_15m (0.13) |
| Mean-Variance, gamma 1, cap 0.25, quarterly | 16 | 20.0 | 0.233 | TP_DSHUSD_1m_et (0.25), NYF_NDXUSD_15m (0.13), NYF_DAXEUR_5m (0.13) |
| Top-10 by IS Sharpe, equal weight, monthly | 48 | 10.0 | 0.100 | TP_DSHUSD_1m_et (0.10), TP_DSHUSD_15m_et (0.10), SIX_DAXEUR_5m (0.10) |
| Top-20 by IS CVaR, equal weight, monthly | 48 | 20.0 | 0.050 | TP_DSHUSD_5m_et (0.05), TP_DSHUSD_1m_et (0.05), AT-META_DSHUSD_15m (0.05) |

**Reading of the portfolio results:**
- **Equal weight across all 102 cells** is the hardest baseline: OOS at 0.05% +0.89% (1%: +19.25%), max DD 0.039% (1%: 0.78%), one losing month of 18, PF 2.54. Diversification over 102 low-correlation cells keeps the drawdown very small.
- **Mean-CVaR at lambda 0.5** gives the lowest return (OOS 0.05%: +0.35% / +0.33%; 1%: +7.23% / +6.70%) and does **not** lower the drawdown below equal weight (0.047% vs 0.039% at 0.05%; 0.93% vs 0.78% at 1%). With a risk term that dominates the mean, the LP loads on the quietest, least-traded cells (Trend-Pullback DSHUSD 1m/15m get 0.19-0.29 of the book). Lowering the risk weight (lambda 0.05) turns it into a return maximiser: OOS 0.05% +3.57% (cap 0.25) and +4.10% (cap 0.34), 1% +99.9% / +120.6%, DD 0.34% / 0.38%, but it holds only 5-6 cells and the cap binds on the NY-box NDXUSD/DAXEUR cells (avg max weight 0.25/0.34). That is concentrated leverage on the same handful of winners, not a new edge.
- **Mean-Variance (gamma 1)** sits in between: OOS 0.05% +1.49% (cap 0.25), 1% +34.17%, DD 0.11% / 2.18%, about 20 cells held, cap binds on NYF_DAXEUR_5m and TP_DSHUSD_1m_et (avg max weight 0.23). Monthly and quarterly rebalancing differ by little (1%: 34.17% vs 31.78%); cap 0.25 vs 0.34 changes almost nothing for Mean-Variance (1%: 34.17% vs 33.28%) but raises the low-lambda CVaR books (1%: 99.9% vs 120.6%; 0.05%: 3.57% vs 4.10%) because the cap binds at 0.34 on the top cells.
- **Reduced subsets do not cut drawdown more than equal weight.** Top-10 by IS Sharpe (equal weight, monthly) has the highest OOS return after the low-lambda CVaR books (OOS 1%: +40.04%, 0.05%: +1.71%) with a higher DD (2.31% / 0.12%); Top-20 by IS CVaR has DD 0.86% / 0.043% and only +3.26% / +0.16% with 5 losing months of 18. The best single cell by IS Sharpe (reselecting monthly) gives +1.74% OOS at 1% with DD 2.89% and 8 losing months: single-cell selection on IS does not carry over.
- **Versus the repo portfolio Set A / Set B** (full period, 0.05% per trade on one account: Set A +32.15%, DD 1.15%, 14 losing months of 60, PF 1.546; Set B +36.47%, DD 0.70%, 11 losing months, PF 1.558): the flat-risk all-102 book gives OOS (18 months) +143.80% with DD 3.91%, worst day -1.15%, 1 losing month of 18, and full period +3,015% with DD 3.91%. On the equal-weight (sum of weights = 1) basis the 5-year numbers are +3.46% at 0.05% and +97.32% at 1% with DD 0.039% / 0.78% and 1 losing month of 60. So trading all cells together does beat A/B by a wide margin in this backtest, but with ~4x the drawdown at flat risk and with the OOS P&L concentrated in a few NY-box cells (top OOS contributors at 1% risk: NYF_NDXUSD_15m +116.7R, SIX_NDXUSD_15m +113.1R, ORM_DAXEUR_5m +93.1R, NYF_DAXEUR_5m +71.3R, SIX_DAXEUR_5m +70.2R). Treat the size of the number as a selection result (102 cells chosen from earlier IS searches), not a forecast.
- **Prop compliance:** every weighted portfolio passes the SGB loss rules (worst day > -5%, max DD < 12%) at both 0.05% and 1% risk because its per-trade account risk is w x 1%. The flat-risk all-102 book at 1% per trade fails at 1% (worst day -22.98%, DD 57.35%) and passes at 0.05% per trade (worst day -1.60%, DD 3.91%). At 0.05% the best returns are far below any 8%/10% stage target in 18 months except the concentrated low-lambda CVaR (+4.10%) and the flat-risk books; at 1% the concentrated books reach the target range only with multi-percent drawdowns and heavy concentration.

## 5. Limitations

- The two NVIDIA repos were not executed; these are local re-implementations of their methods. No LLM was used for hypothesis generation; the feature catalogue is fixed and hand-written, so the "closed loop" stops after one discovery -> filter -> OOS cycle, not an iterative agent loop.
- The 102 cells were themselves selected on earlier IS searches (tens of thousands of configurations in the underlying studies). The inventory and the daily P&L series inherit that selection; only the IC screen, the filter thresholds and the portfolio weights are new fits, and those use IS data only.
- Feature ICs are small (|IC| from 0.02 up to about 0.17). Overlapping features (`dist_*`, momentum family) are not independent tests; the BH count overstates the number of distinct signals.
- Filter thresholds are the IS median at the cell's entry bars (one fixed rule, no tuning). This deliberately removes half of the IS trades, which is why IS net falls in most rows; a rule chosen to keep more trades might do better on IS but would need its own selection.
- The portfolio walk-forward covers 2022-01..2025-12; the IS part of that walk-forward uses cells whose configuration was chosen with data through 2024-06, so only the OOS columns (2024-07..2025-12) are clean out-of-sample. The 0.05% series is the 1% series x 0.05; this assumes no leverage cap binds (true for these cells at 0.05%) and treats ORM_DAXEUR_5m like the others even though its stored P&L is a fixed 10-contract series.
- Flat-risk portfolios (weights sum to 102) are shown only for the comparison with Set A / Set B and are not a prop-account recommendation.
- Three Primitive Discovery cells are excluded (stale trade list); the three-classic filter-matrix variants without stored trade lists are not tested (see section 1).

## 6. خلاصهٔ فارسی

- **هدف:** دو روش ریپوهای انویدیا روی همهٔ نسخه‌های ROBUST و PROMISING اجرا شد: (۱) «کشف سیگنال» با کتابخانهٔ ویژگی و غربال Rank IC، (۲) «بهینه‌سازی پرتفوی» با Mean-CVaR و Mean-Variance. هر دو ریپو در این محیط اجرا نشدند (نه GPU هست، نه کلید NVIDIA_API_KEY)؛ روش‌ها به‌صورت محلی در پایتون روی دادهٔ خودمان پیاده شد — «روش برگرفته از ریپو، نه کد ریپو».
- **فهرست نسخه‌ها:** ۱۰۵ خانهٔ ROBUST/PROMISING از ۵ منبع (لیست مادر ۷۱، CLM ۴، شش‌اندیکاتور NY-box ۱۰، فیلترهای NY-box که در OOS قبول شدند ۹، سه‌استراتژی کلاسیک ۱۱؛ از hooper هیچ). ۱۰۲ خانه در تست‌ها استفاده شد؛ ۳ خانهٔ Primitive Discovery حذف شد چون فایل معاملات ذخیره‌شده کهنه است (تا ۲۰۲۵-۰۲-۲۰ و ۷۳ معاملهٔ OOS در برابر ۱۲۳ معاملهٔ گزارش).
- **غربال ویژگی‌ها (فقط IS):** ۱٬۴۳۰ آزمون (۱۱ نماد × ۲۶ ویژگی × ۵ افق)، ۱٬۳۸۶ آزمون p معتبر داشت؛ ۷۷۷ آزمون |IC| ≥ ۰٫۰۲ داشت؛ ۹۱۹ آزمون p ≤ ۰٫۰۵؛ ۶۵۴ آزمون هم‌زمان |IC| ≥ ۰٫۰۲ و p ≤ ۰٫۰۵؛ پس از جریمهٔ BH، ۶۵۰ آزمون ماند و با بونفرونی ۶۳۷. ICها کوچک‌اند (از ۰٫۰۲ تا حدود ۰٫۱۷) و چند ویژگی هم‌خط (dist_pdh/pdl/pwh/pwl) نتایج تکراری می‌سازند.
- **فیلترها روی OOS:** ۱٬۶۵۹ آزمون فیلتر روی ۱۰۰ خانه (۱٬۶۵۹ ردیف). در ۲۸۶ ردیف بازده OOS بالا رفت و در ۱۹۷ ردیف با حداقل ۳۰ معاملهٔ OOS. فقط ۸ ردیف نوار کامل را رد کرد، در ۴ خانه: AT-BREAKOUT_NDXUSD_1m (چهار ویژگی mom_30، mom_15، mom_5، rsi14)، MAref_NDXUSD_1m (dist_pdh)، CLM_DAXEUR_15m (ema_slope) و TP_LTCUSD_15m_et (mom_1، body_frac). شرط غالبِ رد، «IS_NET_LOWER» و «NEIGHBOUR_UNSTABLE» بود: فیلتر نیمی از معاملات IS را حذف می‌کند و بازده IS تقریباً همیشه پایین می‌آید.
- **پرتفوی:** از معاملات ذخیره‌شدهٔ ۱۰۲ خانه، سری روزانهٔ سود و زیان ساخته شد (۴۸٬۸۳۱ معامله، ۱۴٬۶۱۰ معامله در OOS، ۱٬۷۵۶ روز). بازده OOS (۲۰۲۴-۰۷ تا ۲۰۲۵-۱۲) با ریسک ۰٫۰۵٪:

| پرتفوی | بازده OOS ٪ (۰٫۰۵٪) | حداکثر افت ٪ | بدترین روز ٪ | بدترین ماه ٪ | ماه‌های منفی | PF | بازده OOS ٪ (۱٪) | افت ٪ (۱٪) | قبولی پراپ (۱٪) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| وزن برابر همهٔ ۱۰۲ خانه (درون‌نمونه‌ای نیست؛ وزن ثابت) | ۰٫۸۹ | ۰٫۰۳۹ | -۰٫۰۱۱ | -۰٫۰۰۵ | ۱ از ۱۸ | ۲٫۵۴ | ۱۹٫۲۵ | ۰٫۷۸ | قبول |
| Mean-CVaR، لامبدا ۰٫۵، سقف ۰٫۲۵، ماهانه | ۰٫۳۵ | ۰٫۰۴۶ | -۰٫۰۱۸ | -۰٫۰۱۳ | ۱ از ۱۸ | ۱٫۸۶ | ۷٫۲۳ | ۰٫۹۳ | قبول |
| Mean-CVaR، لامبدا ۰٫۰۵، سقف ۰٫۳۴، ماهانه | ۴٫۱۰ | ۰٫۳۷۷ | -۰٫۰۵۸ | -۰٫۱۸۷ | ۲ از ۱۸ | ۱٫۸۴ | ۱۲۰٫۵۷ | ۷٫۳۰ | قبول |
| Mean-Variance، گاما ۱، سقف ۰٫۲۵، ماهانه | ۱٫۴۹ | ۰٫۱۱۰ | -۰٫۰۲۵ | -۰٫۰۵۴ | ۱ از ۱۸ | ۲٫۱۸ | ۳۴٫۱۷ | ۲٫۱۸ | قبول |
| بهترین ۱۰ خانه بر اساس شارپ IS، وزن برابر | ۱٫۷۱ | ۰٫۱۱۶ | -۰٫۰۳۳ | -۰٫۰۲۹ | ۱ از ۱۸ | ۲٫۰۸ | ۴۰٫۰۴ | ۲٫۳۱ | قبول |
| بهترین ۲۰ خانه بر اساس CVaR در IS، وزن برابر | ۰٫۱۶ | ۰٫۰۴۳ | -۰٫۰۱۸ | -۰٫۰۱۶ | ۵ از ۱۸ | ۱٫۵۲ | ۳٫۲۶ | ۰٫۸۶ | قبول |
| بهترین خانهٔ تکی بر اساس شارپ IS | ۰٫۰۹ | ۰٫۱۴۶ | -۰٫۰۵۲ | -۰٫۰۰۸ | ۸ از ۱۸ | ۱٫۲۳ | ۱٫۷۴ | ۲٫۸۹ | قبول |

- **مقایسه با ست‌های A/B ریپو:** ست A در ۵ سال با ریسک ۰٫۰۵٪ بازده ۳۲٫۱۵٪ و افت ۱٫۱۵٪ داشت، ست B بازده ۳۶٫۴۷٪ و افت ۰٫۷۰٪. پرتفوی وزن‌برابر ۱۰۲ خانه با همان ریسک هر واحد (۰٫۰۵٪ از سهم خودش) در ۵ سال ۳٫۴۶٪ و افت ۰٫۰۳۹٪ داد؛ اگر همهٔ ۱۰۲ خانه روی یک حساب هر معامله ۰٫۰۵٪ ریسک کنند، OOS بازده ۱۴۳٫۸۰٪ با افت ۳٫۹۱٪ و ۵ سال ۳٬۰۱۵٪ با افت ۳٫۹۱٪. یعنی «همهٔ خانه‌ها با هم» در این بک‌تست از A/B خیلی بیشتر می‌دهد، ولی بخش بزرگ سود OOS از چند خانهٔ NY-box (NDXUSD/DAXEUR) می‌آید و افت هم چند برابر A/B است.
- **کدام وزن‌دهی بیشترین اثر را داشت:** Mean-CVaR با لامبدای ۰٫۰۵ (ریسک‌گریزی کم) بازده را بیشتر از همه بالا برد (OOS ۱٪: ۱۲۰٫۵۷٪ در برابر ۱۹٫۲۵٪ وزن‌برابر؛ ۰٫۰۵٪: ۴٫۱۰٪ در برابر ۰٫۸۹٪) ولی چون سقف ۰٫۳۴ روی ۵ خانه فعال می‌شود عملاً اهرم روی همان چند برندهٔ NY-box است. Mean-Variance با گاما ۱ بازده ۳۴٫۱۷٪ (۱٪) و افت ۲٫۱۸٪ داد. Mean-CVaR با لامبدای ۰٫۵ بدترین بازده را داشت (۷٫۲۳٪) چون روی خانه‌های کم‌نوسان و کم‌معامله (DSHUSD) می‌نشیند. **هیچ وزنی افت را کمتر از وزن‌برابر همهٔ خانه‌ها نکرد** (کمترین افت: وزن‌برابر ۰٫۷۸٪ در ۱٪؛ زیرمجموعهٔ ۲۰ خانهٔ کم‌ریسک افت ۰٫۸۶٪ و بازده ۳٫۲۶٪). زیرمجموعهٔ «بهترین ۱۰ شارپ» افت را کم نکرد (۲٫۳۱٪) و بازده را به ۴۰٫۰۴٪ رساند.
- **حکم صریح:** از این دو روش چیز واقعی و پایداری به مجموعهٔ ROBUST/PROMISING اضافه نمی‌شود. غربال IC تعداد زیادی سیگنال کوچک پیدا می‌کند (۶۵۰ آزمون از ۱۴۳۰ پس از BH) ولی وقتی به فیلتر معاملات تبدیل می‌شوند فقط ۸ ردیف در ۴ خانه از ۱٬۶۵۹ آزمون نوار کامل را رد می‌کند و همان‌ها هم با حذف نیمی از معاملات IS همراه‌اند و در چند خانهٔ معدود متمرکزند. بهینه‌سازی پرتفوی فقط وزن‌دهی مجدد همان خانه‌هاست: بازده را می‌توان بالا برد (Mean-Variance یا CVaR کم‌ریسک‌گریز) ولی به قیمت تمرکز و افت بیشتر؛ کم‌کردن افت نسبت به وزن‌برابر ساده اتفاق نیفتاد. پیام اصلی همان پیام گزارش‌های قبلی است: سود OOS از چند خانهٔ NY-box و رژیم ۲۰۲۴–۲۰۲۵ می‌آید، نه از یک لبهٔ پراکنده.

## Appendix: output files

- `results/nvidia_methods/inventory.csv`: all 105 ROBUST/PROMISING cells with source, gate, config, reported vs rebuilt OOS net and the `used` flag.
- `results/nvidia_methods/feature_ic.csv`: all 1,430 feature x horizon tests per symbol (mean daily Rank IC, t, p, BH q, Bonferroni p, n days, accepted flags).
- `results/nvidia_methods/filter_results_oos.csv`: all 1,659 filter tests with base vs filtered IS/OOS metrics, WF folds, neighbour check, MC P12 and pass/fail reasons.
- `results/nvidia_methods/weight_timeseries.csv`: every nonzero weight at every rebalance date for each optimised portfolio.
- `results/nvidia_methods/portfolio_comparison.csv`: every portfolio at 1% and 0.05%, IS / OOS / full, plus the quoted repo Sets A and B.
- `results/nvidia_methods/_state/`: resumable state (inventory, per-symbol IC results, filter summary, cell trade cache, portfolio summary).

