# SWEEP -> BOS -> FVG / Fibonacci Variants on 11 Symbols x 4 Timeframes

**Variant A (independent optional FVG and Fibonacci filters, step chains, Fibonacci entry/exit styles) and Variant B (forward-test of the 5 best observed cells with longer OOS, monthly expanding walk-forward and a 6-month frozen paper simulation).**

## 0. Scope and honesty statement

This is a historical backtest of one rule-based setup family. The numbers are **not a guarantee of future or monthly profit**. Variant A extends `python/sweep_bos_fvg_fib/engine.py` in `python/sweep_bos_fvg_fib_variants/engine.py`; the old FVG+Fib overlap chain is kept unchanged and was verified to reproduce the base engine exactly on DAXEUR 5m (54 IS trades, 3.217% net in both engines). Variant B uses the exact frozen `best_cfg` values from the previous study. Every cell is reported; no failed cell is hidden.

**Headline.** **Variant A:** 110 cells were evaluated (44 single-timeframe + 66 multi-timeframe). ROBUST 0, PROMISING 2, WEAK 9. **Variant B:** the longer OOS (2023-2025), the 36 monthly expanding-window folds and the 6-month frozen paper window do not turn any of the five cells into a real edge.

## 1. Data, costs, split, sizing, session calendar, DSHUSD flag

- Data: Dukascopy 1-minute bid, 2021-01-01..2025-12-30; 11 symbols (NDXUSD, DJIUSD, SPXUSD, DAXEUR, EURUSD, XAUUSD, XAGUSD, BRNUSD, ETHUSD, LTCUSD, DSHUSD); timeframes 1m, 3m, 5m, 15m plus 6 MTF pairs (15>1, 15>3, 15>5, 5>1, 5>3, 3>1).
- Bars: full **24-hour UTC raw data in UTC days**; day boundary **00:00 UTC**; non-crypto Monday-Friday, crypto all days. Signal on bar close, entry at next bar open, one position at a time, stop checked before target inside a bar, no look-ahead.
- Variant A split and gates are identical to the previous study: IS 2021-01-01..2024-06-28, locked OOS 2024-07-01..2025-12-30; IS-only selection; 4-fold anchored walk-forward with refit; 1,000-resample Monte Carlo on OOS trade R (P12 breach, P8/P10 target); one-at-a-time neighbour stability; prop limits 5% daily loss and 12% total drawdown on $10,000 at 1% fractional risk. ROBUST/PROMISING/WEAK use the same definitions as the previous report.
- Costs: same as confirmed by Arian and inherited from the repo (`scalp_engine.BY_SYMBOL`): spread per side (half spread per side) plus **4.20 USD/lot flat round-trip commission on FX and metals** (EURUSD, XAUUSD, XAGUSD) and **zero commission on indices, oil and crypto** (NDXUSD, DJIUSD, SPXUSD, DAXEUR, BRNUSD, ETHUSD, LTCUSD, DSHUSD), plus 0.015%/day swap; realised R clipped to +/-8R.
- **DSHUSD flag:** DSHUSD is not a symbol whose real broker contract I can verify. The study keeps the repo assumption in `orb_11sym_engine.py` / `scalp_engine.py`: spread 0.03 price units, commission 0, lot_size 1.0, leverage 10, crypto 24/7 UTC with the weekend rule. If Arian's real DSHUSD contract differs (tick value, lot size, spread or trading hours), the DSHUSD rows must be re-run; the other 10 symbols are unchanged per Arian's confirmation.

## 2. Variant A design

### 2.1 Step chains (same sweep and BOS logic as before)

| Stage | Chain | What is required before entry |
|---:|---|---|
| 1 | `sweep_bos` | sweep, then BOS close; market entry at next bar open |
| 2 | `sweep_bos_fvg` | sweep, BOS, FVG gap formed after BOS, retest into the gap |
| 3 | `sweep_bos_fvg_fib` | old chain: sweep, BOS, FVG gap, retest into gap that overlaps the Fib zone |
| 4 | `sweep_bos_fib` | sweep, BOS, retest into the Fib zone only (no FVG needed) |
| 5 | `sweep_bos_fvg_or_fib` | sweep, BOS; retest touches the FVG gap **OR** the Fib zone |
| 6 | `sweep_fvg_only` | sweep, then FVG gap in the reversal direction (BOS not required), retest into gap |
| 7 | `sweep_fib_only` | sweep, then impulse extreme up to `bos_max` bars, retest into its Fib zone (BOS not required) |

Sweep, invalidation (0.25 ATR beyond sweep extreme), FVG definition, retest window, stop/target logic, direction, level source and filters are unchanged from the base engine. Stage 0 `sweep_only` exists in the code as a reference only and is not part of the Variant A tables.

### 2.2 Fibonacci entry/exit styles

Retracement is measured from the BOS/impulse extreme back toward the sweep extreme over the impulse leg `leg = |bos_ext - sweep_ext|`. For a long: level(f) = bos_ext - f*leg; for a short: bos_ext + f*leg.

| Code | Style | Entry | Stop | Target | Exit rule |
|---:|---|---|---|---|---|
| 0 | `zone_ATR` | retest into 0.618-0.786 zone (or selected 0.500-0.786 / 0.618-0.886) | sweep extreme or 1.5/2.0 ATR (config) | RR 1.0/1.5/2.0/3.0 or trailing/time/session (config) | existing engine exits |
| 1 | `retr0.618_tp0_stop0.87` | 0.618 retracement | 0.87 retracement | 0.0 (BOS extreme) | fixed stop/target or day end |
| 2 | `retr0.618_tp0.414_stop0.87` | 0.618 retracement | 0.87 retracement | 0.414 retracement | fixed stop/target or day end |
| 3 | `retr0.786_tp0_stop0.87` | 0.786 retracement | 0.87 retracement | 0.0 (BOS extreme) | fixed stop/target or day end |
| 4 | `retr0.786_tp0.414_stop0.87` | 0.786 retracement | 0.87 retracement | 0.414 retracement | fixed stop/target or day end |

For stages 3 and 5 with style 1-4 the FVG must still form (stage 3/5), but entry is at the single fixed Fib retracement level, not at the overlap zone. Styles 1-4 apply to Fib stages 3, 4, 5, 7; stages 1, 2, 6 have no Fib and always use style 0.

### 2.3 Search size and fixed-base matrix

- Fixed-base matrix: 23 configs per cell on identical base parameters (`sweep_len 8`, `sweep_window 6`, `bos_max 12`, `fvg_max 16`, `retest_max 30`, `fib 0.618-0.786`, `stop sweep_extreme`, `exit RR2.0`, `direction both`, `sweep_levels swing`, `filter none`): stages 1-7 with style 0, plus stages 3/4/5/7 with styles 1-4. This matrix is run on all 110 cells.
- IS-only search per cell: fixed all-chain/all-style base configs plus deterministic seeded random sample from the variant grid — 44 single cells x 60 configs, 66 MTF cells x 40 configs (minimum 30 IS trades for gate folds, same ranking and gate as before).

## 3. Variant A results

### 3.1 Fixed-base step chains (all 110 cells)

| Chain | IS trades | OOS trades | IS net sum % | OOS net sum % | IS pos cells | OOS pos cells | IS PF median | OOS PF median | OOS net median % | OOS prop pass cells |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 sweep_bos | 95,042 | 38,361 | -6,506.14% | -3,755.76% | 8/110 | 22/110 | 0.689 | 0.731 | -22.06% | 19 |
| 2 sweep_bos_fvg | 72,641 | 29,590 | -5,687.91% | -3,543.51% | 7/110 | 9/110 | 0.703 | 0.680 | -17.92% | 9 |
| 3 sweep_bos_fvg_fib | 10,893 | 4,233 | -2,785.48% | -1,656.97% | 19/110 | 25/110 | 0.517 | 0.523 | -6.61% | 25 |
| 4 sweep_bos_fib | 62,871 | 24,678 | -6,837.80% | -4,640.58% | 4/110 | 14/110 | 0.487 | 0.503 | -32.82% | 14 |
| 5 sweep_bos_fvg_or_fib | 73,460 | 29,868 | -5,700.72% | -3,580.65% | 7/110 | 10/110 | 0.711 | 0.688 | -17.81% | 10 |
| 6 sweep_fvg_only | 207,184 | 83,318 | -8,550.34% | -6,877.35% | 3/110 | 4/110 | 0.555 | 0.543 | -80.46% | 4 |
| 7 sweep_fib_only | 254,087 | 102,201 | -10,449.87% | -9,227.98% | 0/110 | 0/110 | 0.227 | 0.195 | -99.06% | 0 |

All 110 cells per chain: OOS net sum is strongly negative for every chain, including the independent FVG and Fib chains. Adding BOS and FVG changes trade counts but does not make the aggregate positive after costs. Full per-cell rows are in `variant_a_fixed_matrix.csv`.

### 3.2 Fibonacci entry/exit style comparison

Style comparison across the four Fib chains (3, 4, 5, 7) and all 110 cells, fixed base parameters:

| Fib style | Rows | IS trades | OOS trades | IS net sum % | OOS net sum % | IS pos | OOS pos | IS PF median | OOS PF median | OOS net median % | OOS net mean % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| zone_ATR | 440 | 401,311 | 160,980 | -25,773.87% | -19,106.18% | 30/440 | 49/440 | 0.455 | 0.457 | -35.30% | -43.42% |
| retr0.618_tp0_stop0.87 | 440 | 470,728 | 186,628 | -31,622.72% | -24,874.38% | 9/440 | 17/440 | 0.293 | 0.266 | -62.77% | -56.53% |
| retr0.618_tp0.414_stop0.87 | 440 | 475,510 | 188,423 | -32,966.29% | -26,648.93% | 1/440 | 8/440 | 0.116 | 0.087 | -69.17% | -60.57% |
| retr0.786_tp0_stop0.87 | 440 | 400,922 | 158,823 | -32,934.14% | -26,159.78% | 6/440 | 13/440 | 0.248 | 0.226 | -66.64% | -59.45% |
| retr0.786_tp0.414_stop0.87 | 440 | 402,664 | 159,427 | -33,587.76% | -27,492.90% | 6/440 | 9/440 | 0.148 | 0.116 | -73.62% | -62.48% |

Chain x Fib style matrix (OOS net sum % / OOS positive cells, 110 cells each):

| Chain | zone_ATR | retr0.618_tp0_stop0.87 | retr0.618_tp0.414_stop0.87 | retr0.786_tp0_stop0.87 | retr0.786_tp0.414_stop0.87 |
|---|---:|---:|---:|---:|---:|
| sweep_bos_fvg_fib | -1,656.97% / 25/110 | -4,898.60% / 6/110 | -5,168.36% / 4/110 | -5,356.03% / 5/110 | -5,387.34% / 4/110 |
| sweep_bos_fib | -4,640.58% / 14/110 | -5,594.94% / 7/110 | -5,942.34% / 4/110 | -6,241.25% / 4/110 | -6,261.76% / 5/110 |
| sweep_bos_fvg_or_fib | -3,580.65% / 10/110 | -4,642.99% / 4/110 | -6,080.96% / 0/110 | -4,684.09% / 4/110 | -6,103.94% / 0/110 |
| sweep_fib_only | -9,227.98% / 0/110 | -9,737.85% / 0/110 | -9,457.28% / 0/110 | -9,878.41% / 0/110 | -9,739.86% / 0/110 |

### 3.3 Which combination is least bad, and is any combination positive after costs?

- **Least bad aggregate combination (by OOS net sum, all 110 cells):** `sweep_bos_fvg_fib` + `zone_ATR` — OOS net sum -1,656.97%, OOS net median -6.61%, 25/110 cells positive OOS, OOS PF median 0.523.
- **Least bad aggregate combination (by OOS net median):** `sweep_bos_fvg_fib` + `zone_ATR` — OOS net median -6.61%, OOS net sum -1,656.97%, 25/110 cells positive OOS.
- **Any combination positive after costs?** At the aggregate level, **no**: the best OOS net sum among all 20 chain x Fib-style combinations is -1,656.97%. At single-cell level, 131 of 2530 fixed-base rows are positive OOS and 70 are positive IS; the single most positive fixed-base row is NDXUSD MTF 15m>5m `sweep_bos_fib` + `retr0.786_tp0_stop0.87` with IS -18.64% (23 trades) and OOS 20.45% (12 trades, PF 4.13). These are isolated cells, not a repeatable combination.
- Most positive fixed-base IS row: NDXUSD MTF 15m>1m `sweep_bos_fvg_fib` + `retr0.786_tp0.414_stop0.87` IS 18.34% (15 trades), OOS 1.29% (11 trades).
- The 0.87-stop / 0/0.414-TP retracement styles have far more trades than the old overlap chain but worse aggregate PF: the fixed 0.87 stop and 0/0.414 target do not create a positive expectancy after costs. The ATR-based zone style (0) has the least-bad aggregate result and still loses money overall.

### 3.4 IS-only searched cells and gate verdicts (Variant A)

Verdict counts across all 110 Variant A cells: `{'PROMISING': 2, 'WEAK': 9, 'FAIL_PROP_OOS': 16, 'FAIL_IS': 38, 'FAIL_PROP': 45}`. Single-timeframe: 44 cells; multi-timeframe: 66 cells. ROBUST 0, PROMISING 2, WEAK 9.

Best searched config chain distribution: `sweep_bos_fvg_or_fib` 23, `sweep_fvg_only` 22, `sweep_bos_fvg` 20, `sweep_bos` 15, `sweep_bos_fib` 14, `sweep_bos_fvg_fib` 13, `sweep_fib_only` 3.

Best searched config Fib-style distribution: `zone_ATR` 96, `retr0.618_tp0_stop0.87` 10, `retr0.618_tp0.414_stop0.87` 2, `retr0.786_tp0_stop0.87` 1, `retr0.786_tp0.414_stop0.87` 1.

Top 20 searched cells by verdict tier then OOS net % (full 110 in `variant_a_cells.csv`):

| Variant | Symbol | Cell | Verdict | Chain | Fib style | IS net % | IS tr | OOS net % | OOS PF | OOS tr | OOS DD % | WF pos/4 | Stability | MC P12 | Flags |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| single_tf | LTCUSD | SINGLE 15m | PROMISING | sweep_fvg_only | zone_ATR | 25.68% | 46 | 5.07% | 1.28 | 30 | 10.74% | 1 | 88% | 0.054 | WF_LT_2_OF_4 |
| multi_tf | LTCUSD | MTF 15m>3m | PROMISING | sweep_bos | zone_ATR | 0.58% | 46 | 4.37% | 1.22 | 44 | 3.68% | 2 | 67% | 0.026 | none |
| multi_tf | NDXUSD | MTF 15m>3m | WEAK | sweep_bos_fib | zone_ATR | 9.56% | 31 | 10.98% | 3.15 | 14 | 3.15% | 1 | 89% | 0.000 | OOS_TRADES_LT_30;WF_LT_2_OF_4 |
| multi_tf | NDXUSD | MTF 15m>1m | WEAK | sweep_bos_fib | zone_ATR | 7.22% | 32 | 10.52% | 2.76 | 15 | 3.14% | 1 | 87% | 0.000 | OOS_TRADES_LT_30;WF_LT_2_OF_4 |
| multi_tf | NDXUSD | MTF 15m>5m | WEAK | sweep_bos_fib | zone_ATR | 10.44% | 31 | 7.92% | 2.33 | 14 | 3.14% | 2 | 80% | 0.000 | OOS_TRADES_LT_30 |
| single_tf | NDXUSD | SINGLE 3m | WEAK | sweep_fvg_only | zone_ATR | 0.89% | 42 | 6.88% | 2.34 | 18 | 2.20% | 1 | 79% | 0.000 | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 |
| multi_tf | DAXEUR | MTF 5m>3m | WEAK | sweep_bos_fvg_fib | zone_ATR | 2.14% | 54 | 6.74% | 1.53 | 24 | 3.24% | 1 | 67% | 0.010 | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 |
| single_tf | SPXUSD | SINGLE 5m | WEAK | sweep_fvg_only | zone_ATR | 0.26% | 37 | 3.48% | 1.54 | 11 | 2.25% | 2 | 69% | 0.000 | OOS_TRADES_LT_30 |
| single_tf | DAXEUR | SINGLE 15m | WEAK | sweep_fvg_only | zone_ATR | 7.12% | 58 | 1.44% | 1.14 | 28 | 3.49% | 1 | 57% | 0.007 | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 |
| single_tf | EURUSD | SINGLE 15m | WEAK | sweep_bos | zone_ATR | 3.95% | 34 | 1.26% | 1.48 | 7 | 1.53% | 2 | 62% | 0.000 | OOS_TRADES_LT_30 |
| single_tf | LTCUSD | SINGLE 3m | WEAK | sweep_bos | zone_ATR | 17.91% | 56 | 0.49% | 1.04 | 22 | 3.64% | 3 | 79% | 0.021 | OOS_TRADES_LT_30 |
| single_tf | DAXEUR | SINGLE 5m | FAIL_PROP_OOS | sweep_bos_fib | zone_ATR | 6.94% | 44 | -0.86% | 0.90 | 13 | 3.13% | 2 | 15% | 0.004 | OOS_PROP_FAIL;OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS |
| single_tf | XAUUSD | SINGLE 5m | FAIL_PROP_OOS | sweep_fvg_only | zone_ATR | 12.43% | 34 | -1.25% | 0.81 | 9 | 3.35% | 1 | 38% | 0.000 | OOS_PROP_FAIL;OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 |
| single_tf | DSHUSD | SINGLE 5m | FAIL_PROP_OOS | sweep_fvg_only | zone_ATR | 7.14% | 30 | -1.32% | 0.73 | 7 | 3.46% | 0 | 33% | 0.000 | OOS_PROP_FAIL;OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 |
| multi_tf | DJIUSD | MTF 15m>3m | FAIL_PROP_OOS | sweep_bos_fvg_or_fib | zone_ATR | 10.90% | 49 | -2.25% | 0.84 | 22 | 6.81% | 1 | 24% | 0.090 | OOS_PROP_FAIL;OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 |
| multi_tf | DJIUSD | MTF 15m>5m | FAIL_PROP_OOS | sweep_bos_fvg_or_fib | zone_ATR | 11.48% | 49 | -2.64% | 0.81 | 22 | 7.14% | 2 | 24% | 0.094 | OOS_PROP_FAIL;OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS |
| single_tf | XAGUSD | SINGLE 3m | FAIL_PROP_OOS | sweep_bos_fvg | zone_ATR | 3.88% | 32 | -3.78% | 0.42 | 8 | 4.00% | 0 | 7% | 0.000 | OOS_PROP_FAIL;OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 |
| single_tf | DJIUSD | SINGLE 1m | FAIL_PROP_OOS | sweep_bos_fvg | zone_ATR | 9.08% | 30 | -4.41% | 0.55 | 12 | 4.77% | 0 | 12% | 0.060 | OOS_PROP_FAIL;OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 |
| single_tf | EURUSD | SINGLE 3m | FAIL_PROP_OOS | sweep_fvg_only | zone_ATR | 0.99% | 34 | -5.19% | 0.51 | 10 | 8.13% | 1 | 12% | 0.115 | OOS_PROP_FAIL;OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 |
| multi_tf | ETHUSD | MTF 3m>1m | FAIL_PROP_OOS | sweep_fvg_only | zone_ATR | 3.46% | 39 | -7.39% | 0.41 | 15 | 7.39% | 1 | 10% | 0.155 | OOS_PROP_FAIL;OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 |

### 3.5 Walk-forward, Monte Carlo and neighbour stability (Variant A)

4-fold anchored walk-forward with refit: 260 fold rows across 65 cells; 3 cells had >=3/4 positive test folds; mean positive folds per cell 0.98/4. 2826 neighbour-stability rows stored in `variant_a_stability_neighbors.csv`; MC P12 breach probability is in `variant_a_cells.csv`. Gates are identical to the previous study.

## 4. Variant B: forward-test of the 5 best observed cells

Cells (exact frozen `best_cfg` from `results/sweep_bos_fvg_fib/all_cells.csv`): SINGLE 5m DAXEUR, SINGLE 3m DSHUSD, SINGLE 5m DSHUSD, SINGLE 3m DJIUSD, MTF 5m>3m DAXEUR. Parameters were selected on the old IS (2021-01-01..2024-06-28) and are frozen; no parameter is re-fitted on the new windows.

### 4.1 Continuous split: IS 2021-2022 vs OOS 2023-2025

| Symbol | Cell | IS tr | IS net % | IS PF | IS DD % | IS worst day % | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS worst day % | OOS prop | Old OOS 24-25 net % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DAXEUR | SINGLE 5m | 31 | 8.60% | 1.62 | 2.78% | 1.26 | 47 | 22.99% | 2.06 | 55.3% | 4.75% | 1.15 | True | 4.73% |
| DAXEUR | MTF 5m>3m | 31 | 8.72% | 1.51 | 4.41% | 1.43 | 47 | 8.37% | 1.31 | 44.7% | 5.24% | 2.22 | True | 1.62% |
| DJIUSD | SINGLE 3m | 12 | 0.81% | 1.16 | 2.48% | 1.19 | 42 | 1.01% | 1.04 | 38.1% | 7.35% | 2.41 | True | 1.80% |
| DSHUSD | SINGLE 3m | 23 | 7.23% | 1.45 | 8.43% | 2.06 | 18 | 7.77% | 1.55 | 44.4% | 6.12% | 1.63 | True | 2.67% |
| DSHUSD | SINGLE 5m | 22 | -6.37% | 0.64 | 8.95% | 2.17 | 31 | 25.94% | 2.76 | 67.7% | 5.50% | 2.64 | True | 2.65% |

Old IS 2021-2024-06 and old OOS 2024-07..2025-12 values for the same five cells:

| Symbol | Cell | Old IS net % | Old IS tr | Old OOS net % | Old OOS tr | Old WF pos/4 | Old stability | Old verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DAXEUR | SINGLE 5m | 27.53% | 54 | 4.73% | 24 | 1 | 69% | WEAK |
| DAXEUR | MTF 5m>3m | 15.95% | 54 | 1.62% | 24 | 1 | 57% | WEAK |
| DJIUSD | SINGLE 3m | 0.03% | 30 | 1.80% | 24 | 2 | 40% | WEAK |
| DSHUSD | SINGLE 3m | 12.56% | 32 | 2.67% | 9 | 2 | 67% | WEAK |
| DSHUSD | SINGLE 5m | 14.87% | 37 | 2.65% | 16 | 2 | 43% | WEAK |

### 4.2 Monthly expanding-window walk-forward (36 folds per cell, 2023-01..2025-12)

Parameters stay frozen; the training window expands from 2021-01-01 to the day before each test month and the test month is the next month. Per-fold rows (trades, net %, PF, max DD %, worst day %) are in `variant_b_walkforward_folds.csv` and reproduced in Appendix A.

| Symbol | Cell | Folds | Positive months | Negative months | Zero months | Mean month % | Median month % | Worst month % | Best month % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DAXEUR | SINGLE 5m | 36 | 15 | 11 | 10 | 0.59% | 0.00% | -2.14% | 4.32% |
| DAXEUR | MTF 5m>3m | 36 | 11 | 15 | 10 | 0.24% | 0.00% | -2.33% | 3.91% |
| DJIUSD | SINGLE 3m | 36 | 11 | 15 | 10 | 0.04% | 0.00% | -3.27% | 6.15% |
| DSHUSD | SINGLE 3m | 36 | 6 | 6 | 24 | 0.22% | 0.00% | -3.03% | 5.29% |
| DSHUSD | SINGLE 5m | 36 | 15 | 5 | 16 | 0.65% | 0.00% | -2.64% | 3.90% |

Across all five cells there are 180 fold-months: 58 positive and 122 zero/negative. Per-cell fold metrics are in the summary above.

### 4.3 Paper-style forward simulation, last 6 months (2025-07-01..2025-12-30, frozen params)

| Symbol | Cell | Trades | Net % | PF | WR % | Max DD % | Worst day % | Avg daily USD | Prop pass | Best month % | Worst month % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DAXEUR | SINGLE 5m | 8 | 4.67% | 2.49 | 50.0% | 1.92% | 1.15 | 3.57 | True | 3.93% | -1.12% |
| DAXEUR | MTF 5m>3m | 8 | 1.95% | 1.49 | 50.0% | 2.78% | 1.18 | 1.49 | True | 3.91% | -2.33% |
| DJIUSD | SINGLE 3m | 7 | 0.15% | 1.05 | 57.1% | 2.43% | 1.76 | 0.12 | True | 2.74% | -2.43% |
| DSHUSD | SINGLE 3m | 1 | -1.05% | 0.00 | 0.0% | 1.05% | 1.05 | -0.58 | False | -1.05% | -1.05% |
| DSHUSD | SINGLE 5m | 4 | 5.46% | 19.50 | 75.0% | 0.29% | 0.29 | 2.98 | True | 3.39% | 2.00% |

Paper trades are in `variant_b_paper_trades.csv` (equity compounds 1% risk per trade from $10,000).

### 4.4 Plain answer: real edge or noise?

- OOS 2023-2025 continuous net %: DAXEUR SINGLE 5m 22.99% (47 tr); DAXEUR MTF 5m>3m 8.37% (47 tr); DJIUSD SINGLE 3m 1.01% (42 tr); DSHUSD SINGLE 3m 7.77% (18 tr); DSHUSD SINGLE 5m 25.94% (31 tr).
- Cells positive and prop-passing on the 2023-2025 continuous OOS: 5/5. Monthly folds positive: 58/180. Paper 6-month windows positive: 4/5.
- **What the longer OOS shows:** OOS 2023-2025 is positive for all five cells and prop-consistent, PF 1.04-2.76. IS 2021-2022 is also positive for 4/5 cells (DSHUSD 5m is -6.37%). The 6-month frozen paper window is positive for 4/5 cells. However, the 36 monthly folds are positive only 58/180 times: 52 negative months and 70 zero-trade months. Trade counts are small (18-47 OOS trades per cell), and these five cells were the top of 110 cells from the earlier study.
- **Verdict: not a validated edge; treat as noise / small-sample candidates.** More OOS data does give a longer positive window for all five cells, so it does not simply destroy them, but month-by-month consistency is weak (only 32.2% of folds positive) and one cell fails the 2021-2022 IS period. This is not enough to call a real edge and none of these five cells should be traded live.

## 5. Files

- `results/REPORT_SWEEP_BOS_FVG_FIB_VARIANTS_11SYMBOLS.md` — this report.
- `results/sweep_bos_fvg_fib_variants/variant_a_fixed_matrix.csv` — 23 fixed-base chain/style configs x 110 cells.
- `results/sweep_bos_fvg_fib_variants/variant_a_chain_summary.csv` — chain x Fib-style aggregates.
- `results/sweep_bos_fvg_fib_variants/variant_a_fib_style_summary.csv` — Fib style aggregates.
- `results/sweep_bos_fvg_fib_variants/variant_a_chain_style_summary.csv` — chain x style matrix.
- `results/sweep_bos_fvg_fib_variants/variant_a_cells.csv` — best searched config per cell + gate.
- `results/sweep_bos_fvg_fib_variants/variant_a_top_cells.csv`, `variant_a_walkforward_folds.csv`, `variant_a_stability_neighbors.csv`.
- `results/sweep_bos_fvg_fib_variants/variant_b_continuous.csv`, `variant_b_walkforward_folds.csv`, `variant_b_paper_6m.csv`, `variant_b_paper_trades.csv`, `variant_b_summary.csv`.
- `results/sweep_bos_fvg_fib_variants/_state/variant_a/*.json`, `_state/variant_b/*.json` — per-cell state saved as each cell completes (fixed matrix, best config, trades, folds, neighbours).
- Code: `python/sweep_bos_fvg_fib_variants/engine.py`, `run_a.py`, `run_b.py`, `make_report.py`.

## 6. Appendix A: Variant B per-fold metrics (all 180 fold-months)

| Symbol | Cell | Month | Trades | Net % | PF | Max DD % | Worst day % | Prop pass |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DAXEUR | SINGLE 5m | 2023-01 | 1 | -1.09% | 0.00 | 1.09% | 1.09 | False |
| DAXEUR | SINGLE 5m | 2023-02 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | SINGLE 5m | 2023-03 | 2 | 2.04% | 999.00 | 0.00% | 0.00 | True |
| DAXEUR | SINGLE 5m | 2023-04 | 3 | -0.70% | 0.35 | 1.08% | 1.08 | False |
| DAXEUR | SINGLE 5m | 2023-05 | 2 | 0.82% | 1.78 | 1.05% | 1.05 | True |
| DAXEUR | SINGLE 5m | 2023-06 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | SINGLE 5m | 2023-07 | 3 | 0.91% | 1.85 | 1.06% | 0.00 | True |
| DAXEUR | SINGLE 5m | 2023-08 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | SINGLE 5m | 2023-09 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | SINGLE 5m | 2023-10 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | SINGLE 5m | 2023-11 | 1 | 1.91% | 999.00 | 0.00% | 0.00 | True |
| DAXEUR | SINGLE 5m | 2023-12 | 3 | 4.32% | 999.00 | 0.00% | 0.00 | True |
| DAXEUR | SINGLE 5m | 2024-01 | 3 | 2.53% | 3.26 | 1.12% | 1.12 | True |
| DAXEUR | SINGLE 5m | 2024-02 | 1 | -1.11% | 0.00 | 1.11% | 1.11 | False |
| DAXEUR | SINGLE 5m | 2024-03 | 1 | 1.01% | 999.00 | 0.00% | 0.00 | True |
| DAXEUR | SINGLE 5m | 2024-04 | 2 | 3.82% | 999.00 | 0.00% | 0.00 | True |
| DAXEUR | SINGLE 5m | 2024-05 | 1 | 1.90% | 999.00 | 0.00% | 0.00 | True |
| DAXEUR | SINGLE 5m | 2024-06 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | SINGLE 5m | 2024-07 | 1 | -1.09% | 0.00 | 1.09% | 1.09 | False |
| DAXEUR | SINGLE 5m | 2024-08 | 1 | -1.11% | 0.00 | 1.11% | 1.11 | False |
| DAXEUR | SINGLE 5m | 2024-09 | 1 | 1.92% | 999.00 | 0.00% | 0.00 | True |
| DAXEUR | SINGLE 5m | 2024-10 | 1 | -1.11% | 0.00 | 1.11% | 1.11 | False |
| DAXEUR | SINGLE 5m | 2024-11 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | SINGLE 5m | 2024-12 | 3 | 3.42% | 8.34 | 0.46% | 0.46 | True |
| DAXEUR | SINGLE 5m | 2025-01 | 2 | 0.75% | 1.66 | 1.10% | 0.00 | True |
| DAXEUR | SINGLE 5m | 2025-02 | 2 | -0.33% | 0.00 | 0.33% | 0.23 | False |
| DAXEUR | SINGLE 5m | 2025-03 | 3 | -0.14% | 0.93 | 2.08% | 1.07 | False |
| DAXEUR | SINGLE 5m | 2025-04 | 2 | -2.14% | 0.00 | 2.14% | 1.09 | False |
| DAXEUR | SINGLE 5m | 2025-05 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | SINGLE 5m | 2025-06 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | SINGLE 5m | 2025-07 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | SINGLE 5m | 2025-08 | 1 | -1.12% | 0.00 | 1.12% | 1.12 | False |
| DAXEUR | SINGLE 5m | 2025-09 | 2 | 3.93% | 999.00 | 0.00% | 0.00 | True |
| DAXEUR | SINGLE 5m | 2025-10 | 2 | 0.71% | 1.61 | 1.15% | 1.15 | True |
| DAXEUR | SINGLE 5m | 2025-11 | 2 | -0.78% | 0.00 | 0.78% | 0.75 | False |
| DAXEUR | SINGLE 5m | 2025-12 | 1 | 1.93% | 999.00 | 0.00% | 0.00 | True |
| DAXEUR | MTF 5m>3m | 2023-01 | 1 | -1.11% | 0.00 | 1.11% | 1.11 | False |
| DAXEUR | MTF 5m>3m | 2023-02 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | MTF 5m>3m | 2023-03 | 2 | 2.21% | 999.00 | 0.00% | 0.00 | True |
| DAXEUR | MTF 5m>3m | 2023-04 | 2 | -0.92% | 0.16 | 1.09% | 1.09 | False |
| DAXEUR | MTF 5m>3m | 2023-05 | 2 | -2.19% | 0.00 | 2.19% | 1.14 | False |
| DAXEUR | MTF 5m>3m | 2023-06 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | MTF 5m>3m | 2023-07 | 3 | -0.56% | 0.75 | 2.22% | 2.22 | False |
| DAXEUR | MTF 5m>3m | 2023-08 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | MTF 5m>3m | 2023-09 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | MTF 5m>3m | 2023-10 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | MTF 5m>3m | 2023-11 | 2 | 0.81% | 1.76 | 1.06% | 1.06 | True |
| DAXEUR | MTF 5m>3m | 2023-12 | 3 | 2.64% | 3.25 | 1.15% | 1.15 | True |
| DAXEUR | MTF 5m>3m | 2024-01 | 3 | 2.37% | 3.09 | 1.14% | 1.14 | True |
| DAXEUR | MTF 5m>3m | 2024-02 | 1 | -1.14% | 0.00 | 1.14% | 1.14 | False |
| DAXEUR | MTF 5m>3m | 2024-03 | 1 | 1.92% | 999.00 | 0.00% | 0.00 | True |
| DAXEUR | MTF 5m>3m | 2024-04 | 2 | 3.77% | 999.00 | 0.00% | 0.00 | True |
| DAXEUR | MTF 5m>3m | 2024-05 | 1 | -1.13% | 0.00 | 1.13% | 1.13 | False |
| DAXEUR | MTF 5m>3m | 2024-06 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | MTF 5m>3m | 2024-07 | 1 | -1.11% | 0.00 | 1.11% | 1.11 | False |
| DAXEUR | MTF 5m>3m | 2024-08 | 1 | -1.13% | 0.00 | 1.13% | 1.13 | False |
| DAXEUR | MTF 5m>3m | 2024-09 | 1 | 1.91% | 999.00 | 0.00% | 0.00 | True |
| DAXEUR | MTF 5m>3m | 2024-10 | 1 | -1.15% | 0.00 | 1.15% | 1.15 | False |
| DAXEUR | MTF 5m>3m | 2024-11 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | MTF 5m>3m | 2024-12 | 3 | 3.28% | 6.56 | 0.58% | 0.58 | True |
| DAXEUR | MTF 5m>3m | 2025-01 | 2 | 0.66% | 1.56 | 1.15% | 0.00 | True |
| DAXEUR | MTF 5m>3m | 2025-02 | 2 | -0.30% | 0.00 | 0.30% | 0.22 | False |
| DAXEUR | MTF 5m>3m | 2025-03 | 3 | -0.19% | 0.91 | 2.12% | 1.10 | False |
| DAXEUR | MTF 5m>3m | 2025-04 | 2 | -2.19% | 0.00 | 2.19% | 1.13 | False |
| DAXEUR | MTF 5m>3m | 2025-05 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | MTF 5m>3m | 2025-06 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | MTF 5m>3m | 2025-07 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DAXEUR | MTF 5m>3m | 2025-08 | 1 | -1.16% | 0.00 | 1.16% | 1.16 | False |
| DAXEUR | MTF 5m>3m | 2025-09 | 2 | 3.91% | 999.00 | 0.00% | 0.00 | True |
| DAXEUR | MTF 5m>3m | 2025-10 | 2 | -2.33% | 0.00 | 2.33% | 1.18 | False |
| DAXEUR | MTF 5m>3m | 2025-11 | 2 | -0.27% | 0.41 | 0.46% | 0.46 | False |
| DAXEUR | MTF 5m>3m | 2025-12 | 1 | 1.91% | 999.00 | 0.00% | 0.00 | True |
| DJIUSD | SINGLE 3m | 2023-01 | 1 | -1.38% | 0.00 | 1.38% | 1.38 | False |
| DJIUSD | SINGLE 3m | 2023-02 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DJIUSD | SINGLE 3m | 2023-03 | 2 | 0.73% | 1.50 | 1.45% | 1.45 | True |
| DJIUSD | SINGLE 3m | 2023-04 | 1 | -1.68% | 0.00 | 1.68% | 1.68 | False |
| DJIUSD | SINGLE 3m | 2023-05 | 2 | 0.63% | 2.83 | 0.34% | 0.34 | True |
| DJIUSD | SINGLE 3m | 2023-06 | 2 | 0.35% | 1.21 | 1.66% | 1.66 | True |
| DJIUSD | SINGLE 3m | 2023-07 | 2 | -1.05% | 0.00 | 1.05% | 0.71 | False |
| DJIUSD | SINGLE 3m | 2023-08 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DJIUSD | SINGLE 3m | 2023-09 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DJIUSD | SINGLE 3m | 2023-10 | 1 | -1.13% | 0.00 | 1.13% | 1.13 | False |
| DJIUSD | SINGLE 3m | 2023-11 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DJIUSD | SINGLE 3m | 2023-12 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DJIUSD | SINGLE 3m | 2024-01 | 1 | 2.62% | 999.00 | 0.00% | 0.00 | True |
| DJIUSD | SINGLE 3m | 2024-02 | 3 | -3.27% | 0.00 | 3.27% | 1.96 | False |
| DJIUSD | SINGLE 3m | 2024-03 | 1 | -0.64% | 0.00 | 0.64% | 0.64 | False |
| DJIUSD | SINGLE 3m | 2024-04 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DJIUSD | SINGLE 3m | 2024-05 | 2 | 4.28% | 999.00 | 0.00% | 0.00 | True |
| DJIUSD | SINGLE 3m | 2024-06 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DJIUSD | SINGLE 3m | 2024-07 | 2 | 0.72% | 1.68 | 1.04% | 1.04 | True |
| DJIUSD | SINGLE 3m | 2024-08 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DJIUSD | SINGLE 3m | 2024-09 | 1 | 2.26% | 999.00 | 0.00% | 0.00 | True |
| DJIUSD | SINGLE 3m | 2024-10 | 2 | -0.87% | 0.43 | 1.51% | 1.51 | False |
| DJIUSD | SINGLE 3m | 2024-11 | 1 | -2.41% | 0.00 | 2.41% | 2.41 | False |
| DJIUSD | SINGLE 3m | 2024-12 | 1 | -0.71% | 0.00 | 0.71% | 0.71 | False |
| DJIUSD | SINGLE 3m | 2025-01 | 1 | 0.13% | 999.00 | 0.00% | 0.00 | True |
| DJIUSD | SINGLE 3m | 2025-02 | 1 | -0.60% | 0.00 | 0.60% | 0.60 | False |
| DJIUSD | SINGLE 3m | 2025-03 | 1 | -1.35% | 0.00 | 1.35% | 1.35 | False |
| DJIUSD | SINGLE 3m | 2025-04 | 2 | -0.06% | 0.89 | 0.52% | 0.52 | False |
| DJIUSD | SINGLE 3m | 2025-05 | 3 | 6.15% | 4.60 | 1.71% | 1.26 | True |
| DJIUSD | SINGLE 3m | 2025-06 | 2 | -1.37% | 0.00 | 1.37% | 1.23 | False |
| DJIUSD | SINGLE 3m | 2025-07 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DJIUSD | SINGLE 3m | 2025-08 | 1 | -0.26% | 0.00 | 0.26% | 0.26 | False |
| DJIUSD | SINGLE 3m | 2025-09 | 2 | 2.74% | 999.00 | 0.00% | 0.00 | True |
| DJIUSD | SINGLE 3m | 2025-10 | 1 | 0.17% | 999.00 | 0.00% | 0.00 | True |
| DJIUSD | SINGLE 3m | 2025-11 | 3 | -2.43% | 0.01 | 2.43% | 1.76 | False |
| DJIUSD | SINGLE 3m | 2025-12 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2023-01 | 1 | -1.14% | 0.00 | 1.14% | 1.14 | False |
| DSHUSD | SINGLE 3m | 2023-02 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2023-03 | 1 | 2.95% | 999.00 | 0.00% | 0.00 | True |
| DSHUSD | SINGLE 3m | 2023-04 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2023-05 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2023-06 | 1 | -1.35% | 0.00 | 1.35% | 1.35 | False |
| DSHUSD | SINGLE 3m | 2023-07 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2023-08 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2023-09 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2023-10 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2023-11 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2023-12 | 3 | 4.08% | 3.97 | 1.34% | 0.00 | True |
| DSHUSD | SINGLE 3m | 2024-01 | 1 | 2.90% | 999.00 | 0.00% | 0.00 | True |
| DSHUSD | SINGLE 3m | 2024-02 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2024-03 | 2 | -2.38% | 0.00 | 2.38% | 1.20 | False |
| DSHUSD | SINGLE 3m | 2024-04 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2024-05 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2024-06 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2024-07 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2024-08 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2024-09 | 2 | 0.66% | 1.40 | 1.63% | 1.63 | True |
| DSHUSD | SINGLE 3m | 2024-10 | 2 | -3.03% | 0.00 | 3.03% | 1.55 | False |
| DSHUSD | SINGLE 3m | 2024-11 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2024-12 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2025-01 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2025-02 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2025-03 | 1 | -1.46% | 0.00 | 1.46% | 1.46 | False |
| DSHUSD | SINGLE 3m | 2025-04 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2025-05 | 2 | 5.29% | 999.00 | 0.00% | 0.00 | True |
| DSHUSD | SINGLE 3m | 2025-06 | 1 | 2.47% | 999.00 | 0.00% | 0.00 | True |
| DSHUSD | SINGLE 3m | 2025-07 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2025-08 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2025-09 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2025-10 | 1 | -1.05% | 0.00 | 1.05% | 1.05 | False |
| DSHUSD | SINGLE 3m | 2025-11 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 3m | 2025-12 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 5m | 2023-01 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 5m | 2023-02 | 1 | 1.67% | 999.00 | 0.00% | 0.00 | True |
| DSHUSD | SINGLE 5m | 2023-03 | 1 | 1.95% | 999.00 | 0.00% | 0.00 | True |
| DSHUSD | SINGLE 5m | 2023-04 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 5m | 2023-05 | 1 | 1.66% | 999.00 | 0.00% | 0.00 | True |
| DSHUSD | SINGLE 5m | 2023-06 | 1 | 1.91% | 999.00 | 0.00% | 0.00 | True |
| DSHUSD | SINGLE 5m | 2023-07 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 5m | 2023-08 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 5m | 2023-09 | 1 | -1.31% | 0.00 | 1.31% | 1.31 | False |
| DSHUSD | SINGLE 5m | 2023-10 | 2 | 3.64% | 999.00 | 0.00% | 0.00 | True |
| DSHUSD | SINGLE 5m | 2023-11 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 5m | 2023-12 | 1 | 1.86% | 999.00 | 0.00% | 0.00 | True |
| DSHUSD | SINGLE 5m | 2024-01 | 1 | 1.84% | 999.00 | 0.00% | 0.00 | True |
| DSHUSD | SINGLE 5m | 2024-02 | 2 | 3.49% | 999.00 | 0.00% | 0.00 | True |
| DSHUSD | SINGLE 5m | 2024-03 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 5m | 2024-04 | 3 | 2.29% | 2.87 | 1.18% | 1.18 | True |
| DSHUSD | SINGLE 5m | 2024-05 | 1 | 1.73% | 999.00 | 0.00% | 0.00 | True |
| DSHUSD | SINGLE 5m | 2024-06 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 5m | 2024-07 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 5m | 2024-08 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 5m | 2024-09 | 2 | 1.21% | 999.00 | 0.00% | 0.00 | True |
| DSHUSD | SINGLE 5m | 2024-10 | 2 | -2.64% | 0.00 | 2.64% | 2.64 | False |
| DSHUSD | SINGLE 5m | 2024-11 | 2 | 0.32% | 1.23 | 1.36% | 1.36 | True |
| DSHUSD | SINGLE 5m | 2024-12 | 2 | 3.90% | 999.00 | 0.00% | 0.00 | True |
| DSHUSD | SINGLE 5m | 2025-01 | 1 | -1.11% | 0.00 | 1.11% | 1.11 | False |
| DSHUSD | SINGLE 5m | 2025-02 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 5m | 2025-03 | 1 | -1.81% | 0.00 | 1.81% | 1.81 | False |
| DSHUSD | SINGLE 5m | 2025-04 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 5m | 2025-05 | 2 | -2.40% | 0.00 | 2.40% | 1.24 | False |
| DSHUSD | SINGLE 5m | 2025-06 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 5m | 2025-07 | 3 | 3.39% | 12.50 | 0.29% | 0.29 | True |
| DSHUSD | SINGLE 5m | 2025-08 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 5m | 2025-09 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 5m | 2025-10 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |
| DSHUSD | SINGLE 5m | 2025-11 | 1 | 2.00% | 999.00 | 0.00% | 0.00 | True |
| DSHUSD | SINGLE 5m | 2025-12 | 0 | 0.00% | 0.00 | 0.00% | 0.00 | False |

## 7. Appendix B: Variant A fixed-base rows with positive OOS (all rows)

| Symbol | Cell | Variant | Chain | Fib style | IS net % | IS tr | OOS net % | OOS tr | OOS PF | OOS DD % | OOS prop |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| NDXUSD | MTF 15m>5m | multi_tf | sweep_bos_fib | retr0.786_tp0_stop0.87 | -18.64% | 23 | 20.45% | 12 | 4.13 | 4.01% | True |
| NDXUSD | MTF 15m>5m | multi_tf | sweep_bos_fib | retr0.786_tp0.414_stop0.87 | -9.83% | 23 | 19.89% | 12 | 5.63 | 1.39% | True |
| SPXUSD | MTF 15m>3m | multi_tf | sweep_bos_fvg_or_fib | zone_ATR | -22.53% | 73 | 16.66% | 42 | 1.69 | 5.63% | True |
| SPXUSD | MTF 15m>1m | multi_tf | sweep_bos_fvg_or_fib | zone_ATR | -26.78% | 73 | 16.61% | 42 | 1.69 | 5.63% | True |
| NDXUSD | MTF 15m>5m | multi_tf | sweep_bos_fib | retr0.618_tp0_stop0.87 | -11.11% | 31 | 15.21% | 14 | 3.18 | 3.22% | True |
| SPXUSD | MTF 15m>5m | multi_tf | sweep_bos_fvg_or_fib | zone_ATR | -16.68% | 72 | 14.93% | 42 | 1.60 | 5.73% | True |
| SPXUSD | MTF 15m>3m | multi_tf | sweep_bos_fvg | zone_ATR | -22.50% | 70 | 14.41% | 41 | 1.59 | 5.63% | True |
| SPXUSD | MTF 15m>1m | multi_tf | sweep_bos_fvg | zone_ATR | -24.49% | 70 | 14.36% | 41 | 1.59 | 5.63% | True |
| NDXUSD | MTF 15m>5m | multi_tf | sweep_bos_fvg_fib | retr0.786_tp0.414_stop0.87 | -1.67% | 13 | 14.35% | 10 | 4.55 | 1.34% | True |
| SPXUSD | MTF 15m>5m | multi_tf | sweep_bos_fvg | zone_ATR | -17.01% | 69 | 12.71% | 41 | 1.51 | 5.73% | True |
| NDXUSD | MTF 15m>5m | multi_tf | sweep_bos_fvg_fib | retr0.786_tp0_stop0.87 | -9.24% | 13 | 11.58% | 10 | 2.93 | 4.01% | True |
| NDXUSD | MTF 15m>1m | multi_tf | sweep_bos_fib | retr0.618_tp0_stop0.87 | -8.63% | 32 | 11.42% | 15 | 2.47 | 3.23% | True |
| NDXUSD | MTF 15m>3m | multi_tf | sweep_bos_fib | zone_ATR | 9.56% | 31 | 10.98% | 14 | 3.15 | 3.15% | True |
| NDXUSD | MTF 15m>1m | multi_tf | sweep_bos_fib | retr0.786_tp0_stop0.87 | 8.41% | 26 | 10.89% | 13 | 1.67 | 5.31% | False |
| NDXUSD | MTF 15m>1m | multi_tf | sweep_bos_fib | zone_ATR | 7.22% | 32 | 10.52% | 15 | 2.76 | 3.14% | True |
| SPXUSD | MTF 15m>1m | multi_tf | sweep_bos | zone_ATR | -29.82% | 113 | 9.70% | 54 | 1.31 | 5.17% | True |
| SPXUSD | MTF 15m>3m | multi_tf | sweep_bos | zone_ATR | -30.45% | 114 | 9.70% | 54 | 1.31 | 5.17% | True |
| SPXUSD | MTF 15m>5m | multi_tf | sweep_bos | zone_ATR | -30.41% | 114 | 9.70% | 54 | 1.31 | 5.17% | True |
| NDXUSD | MTF 15m>3m | multi_tf | sweep_bos_fib | retr0.618_tp0_stop0.87 | 2.54% | 31 | 9.57% | 14 | 2.38 | 3.25% | True |
| NDXUSD | MTF 15m>1m | multi_tf | sweep_bos_fvg_fib | retr0.618_tp0_stop0.87 | 4.75% | 20 | 8.85% | 12 | 2.37 | 3.23% | True |
| SPXUSD | SINGLE 15m | single_tf | sweep_bos_fvg_or_fib | zone_ATR | -25.75% | 70 | 8.67% | 41 | 1.35 | 5.81% | True |
| NDXUSD | MTF 15m>5m | multi_tf | sweep_bos_fvg_fib | retr0.618_tp0_stop0.87 | 1.89% | 19 | 8.52% | 13 | 2.31 | 3.22% | True |
| SPXUSD | SINGLE 15m | single_tf | sweep_bos | zone_ATR | -31.61% | 112 | 8.40% | 54 | 1.26 | 5.71% | True |
| NDXUSD | MTF 15m>5m | multi_tf | sweep_bos_fib | zone_ATR | 10.44% | 31 | 7.92% | 14 | 2.33 | 3.14% | True |
| DJIUSD | SINGLE 15m | single_tf | sweep_bos_fib | retr0.618_tp0_stop0.87 | -20.62% | 35 | 7.79% | 24 | 1.57 | 3.41% | True |
| DJIUSD | MTF 15m>1m | multi_tf | sweep_bos_fib | retr0.618_tp0_stop0.87 | -17.42% | 41 | 7.55% | 29 | 1.37 | 2.76% | True |
| NDXUSD | MTF 15m>3m | multi_tf | sweep_bos_fvg_fib | retr0.618_tp0_stop0.87 | 13.66% | 20 | 7.43% | 12 | 2.15 | 3.25% | True |
| NDXUSD | MTF 15m>3m | multi_tf | sweep_bos_fib | retr0.786_tp0.414_stop0.87 | 13.61% | 24 | 7.42% | 12 | 1.58 | 6.41% | False |
| DJIUSD | SINGLE 15m | single_tf | sweep_bos_fib | zone_ATR | -8.29% | 35 | 7.26% | 24 | 1.56 | 3.29% | True |
| NDXUSD | MTF 15m>3m | multi_tf | sweep_bos_fib | retr0.786_tp0_stop0.87 | 0.20% | 24 | 6.99% | 12 | 1.48 | 8.78% | False |
| NDXUSD | MTF 15m>1m | multi_tf | sweep_bos_fib | retr0.786_tp0.414_stop0.87 | 18.13% | 26 | 6.97% | 13 | 1.51 | 5.31% | False |
| DAXEUR | MTF 5m>1m | multi_tf | sweep_bos_fvg_fib | zone_ATR | -6.05% | 64 | 6.95% | 24 | 1.56 | 3.27% | True |
| NDXUSD | SINGLE 15m | single_tf | sweep_fvg_only | zone_ATR | -17.72% | 77 | 6.93% | 29 | 1.46 | 4.51% | True |
| DAXEUR | MTF 5m>3m | multi_tf | sweep_bos_fvg_fib | zone_ATR | 2.14% | 54 | 6.74% | 24 | 1.53 | 3.24% | True |
| SPXUSD | SINGLE 15m | single_tf | sweep_bos_fvg | zone_ATR | -22.28% | 66 | 6.57% | 40 | 1.26 | 5.81% | True |
| NDXUSD | MTF 15m>1m | multi_tf | sweep_bos | zone_ATR | -4.60% | 50 | 6.31% | 28 | 1.62 | 3.61% | True |
| NDXUSD | MTF 15m>3m | multi_tf | sweep_bos | zone_ATR | -4.60% | 50 | 6.31% | 28 | 1.62 | 3.61% | True |
| NDXUSD | MTF 15m>5m | multi_tf | sweep_bos | zone_ATR | -4.60% | 50 | 6.31% | 28 | 1.62 | 3.61% | True |
| NDXUSD | SINGLE 15m | single_tf | sweep_bos | zone_ATR | -4.10% | 49 | 6.31% | 28 | 1.62 | 3.61% | True |
| DAXEUR | MTF 15m>1m | multi_tf | sweep_bos_fvg | zone_ATR | -7.22% | 57 | 6.26% | 31 | 1.42 | 4.06% | True |
| SPXUSD | SINGLE 15m | single_tf | sweep_bos_fib | zone_ATR | -27.46% | 66 | 5.52% | 29 | 1.32 | 7.01% | True |
| NDXUSD | SINGLE 15m | single_tf | sweep_bos_fib | zone_ATR | 15.34% | 28 | 5.47% | 14 | 1.73 | 3.27% | True |
| NDXUSD | MTF 3m>1m | multi_tf | sweep_bos | zone_ATR | -71.87% | 568 | 5.45% | 221 | 1.04 | 15.63% | False |
| XAUUSD | SINGLE 5m | single_tf | sweep_bos_fvg | zone_ATR | -82.26% | 512 | 5.28% | 180 | 1.06 | 10.97% | True |
| NDXUSD | MTF 15m>5m | multi_tf | sweep_bos_fib | retr0.618_tp0.414_stop0.87 | -12.92% | 31 | 5.06% | 14 | 2.05 | 2.02% | True |
| NDXUSD | SINGLE 15m | single_tf | sweep_bos_fib | retr0.786_tp0_stop0.87 | -0.59% | 20 | 5.02% | 11 | 1.68 | 4.52% | True |
| DAXEUR | SINGLE 5m | single_tf | sweep_bos_fvg_fib | zone_ATR | 3.22% | 54 | 4.91% | 24 | 1.38 | 3.43% | True |
| NDXUSD | SINGLE 3m | single_tf | sweep_bos | zone_ATR | -74.07% | 568 | 4.89% | 221 | 1.04 | 15.50% | False |
| NDXUSD | MTF 15m>5m | multi_tf | sweep_fvg_only | zone_ATR | -22.30% | 81 | 4.79% | 31 | 1.27 | 4.37% | True |
| EURUSD | MTF 15m>1m | multi_tf | sweep_bos_fib | zone_ATR | -26.54% | 69 | 4.54% | 16 | 1.50 | 5.09% | True |
| LTCUSD | MTF 5m>3m | multi_tf | sweep_bos | zone_ATR | -73.73% | 774 | 4.50% | 361 | 1.02 | 21.22% | False |
| NDXUSD | SINGLE 15m | single_tf | sweep_bos_fib | retr0.618_tp0_stop0.87 | 16.67% | 28 | 4.24% | 14 | 1.34 | 9.41% | False |
| DJIUSD | MTF 15m>1m | multi_tf | sweep_bos_fvg_fib | retr0.618_tp0_stop0.87 | -12.17% | 30 | 4.14% | 18 | 1.34 | 5.87% | True |
| DAXEUR | MTF 15m>1m | multi_tf | sweep_bos_fvg_fib | retr0.786_tp0_stop0.87 | -28.59% | 30 | 4.12% | 17 | 1.21 | 9.84% | False |
| NDXUSD | SINGLE 15m | single_tf | sweep_bos_fib | retr0.786_tp0.414_stop0.87 | 13.69% | 20 | 4.07% | 11 | 1.63 | 3.13% | True |
| DJIUSD | SINGLE 15m | single_tf | sweep_bos_fvg_fib | zone_ATR | -4.33% | 9 | 3.96% | 2 | 999.00 | 0.00% | True |
| DJIUSD | MTF 15m>5m | multi_tf | sweep_bos_fvg_fib | zone_ATR | -1.90% | 9 | 3.96% | 2 | 999.00 | 0.00% | True |
| DJIUSD | MTF 15m>3m | multi_tf | sweep_bos_fvg_fib | zone_ATR | 1.47% | 9 | 3.96% | 2 | 999.00 | 0.00% | True |
| DJIUSD | MTF 15m>1m | multi_tf | sweep_bos_fvg_fib | zone_ATR | 0.02% | 10 | 3.92% | 2 | 999.00 | 0.00% | True |
| SPXUSD | MTF 15m>1m | multi_tf | sweep_bos_fvg_fib | retr0.618_tp0.414_stop0.87 | -21.26% | 53 | 3.46% | 22 | 1.43 | 4.53% | True |
| DAXEUR | MTF 15m>1m | multi_tf | sweep_bos_fvg_or_fib | zone_ATR | -4.09% | 57 | 3.41% | 31 | 1.22 | 4.06% | True |
| DAXEUR | MTF 15m>3m | multi_tf | sweep_bos_fvg_or_fib | zone_ATR | -7.00% | 56 | 3.19% | 31 | 1.20 | 4.08% | True |
| DJIUSD | MTF 15m>3m | multi_tf | sweep_bos_fib | zone_ATR | -2.65% | 40 | 3.04% | 29 | 1.16 | 6.41% | True |
| DJIUSD | MTF 15m>1m | multi_tf | sweep_bos_fib | zone_ATR | -3.83% | 41 | 3.03% | 29 | 1.17 | 3.62% | True |
| SPXUSD | MTF 15m>1m | multi_tf | sweep_bos_fib | retr0.618_tp0.414_stop0.87 | -34.92% | 73 | 2.92% | 33 | 1.23 | 7.77% | True |
| SPXUSD | MTF 15m>5m | multi_tf | sweep_bos_fvg_fib | zone_ATR | -6.22% | 10 | 2.78% | 3 | 3.65 | 1.05% | True |
| SPXUSD | MTF 15m>1m | multi_tf | sweep_bos_fvg_fib | zone_ATR | -6.18% | 10 | 2.76% | 3 | 3.66 | 1.04% | True |
| SPXUSD | SINGLE 15m | single_tf | sweep_bos_fvg_fib | zone_ATR | -4.85% | 9 | 2.75% | 3 | 3.56 | 1.08% | True |
| SPXUSD | MTF 15m>3m | multi_tf | sweep_bos_fvg_fib | zone_ATR | -6.03% | 10 | 2.74% | 3 | 3.63 | 1.04% | True |
| DJIUSD | MTF 15m>5m | multi_tf | sweep_bos_fvg_fib | retr0.618_tp0_stop0.87 | -17.71% | 28 | 2.71% | 17 | 1.24 | 3.63% | True |
| EURUSD | MTF 15m>1m | multi_tf | sweep_bos_fib | retr0.618_tp0_stop0.87 | -28.76% | 70 | 2.67% | 16 | 1.23 | 5.92% | True |
| EURUSD | SINGLE 15m | single_tf | sweep_bos | zone_ATR | -17.47% | 115 | 2.58% | 33 | 1.16 | 3.45% | True |
| EURUSD | MTF 15m>1m | multi_tf | sweep_bos | zone_ATR | -17.57% | 117 | 2.53% | 34 | 1.16 | 3.45% | True |
| EURUSD | MTF 15m>3m | multi_tf | sweep_bos | zone_ATR | -17.57% | 117 | 2.53% | 34 | 1.16 | 3.45% | True |
| EURUSD | MTF 15m>5m | multi_tf | sweep_bos | zone_ATR | -17.57% | 117 | 2.43% | 34 | 1.15 | 3.45% | True |
| NDXUSD | MTF 15m>1m | multi_tf | sweep_bos_fib | retr0.618_tp0.414_stop0.87 | -13.65% | 32 | 2.41% | 15 | 1.44 | 2.18% | True |
| NDXUSD | MTF 5m>1m | multi_tf | sweep_bos_fvg_or_fib | zone_ATR | -40.08% | 207 | 2.20% | 84 | 1.05 | 6.01% | True |
| DJIUSD | MTF 15m>5m | multi_tf | sweep_fvg_only | zone_ATR | -3.36% | 119 | 2.12% | 58 | 1.06 | 6.70% | True |
| DAXEUR | MTF 15m>5m | multi_tf | sweep_bos_fvg_or_fib | zone_ATR | -5.56% | 56 | 2.11% | 31 | 1.13 | 4.21% | True |
| DAXEUR | MTF 15m>3m | multi_tf | sweep_bos_fvg | zone_ATR | -7.88% | 56 | 2.03% | 31 | 1.12 | 4.48% | True |
| NDXUSD | SINGLE 15m | single_tf | sweep_bos_fvg_fib | zone_ATR | 0.32% | 3 | 1.96% | 1 | 999.00 | 0.00% | True |
| DJIUSD | MTF 15m>1m | multi_tf | sweep_bos | zone_ATR | 15.27% | 72 | 1.78% | 46 | 1.08 | 6.16% | True |
| DJIUSD | MTF 15m>3m | multi_tf | sweep_bos | zone_ATR | 15.27% | 72 | 1.78% | 46 | 1.08 | 6.16% | True |
| DJIUSD | MTF 15m>5m | multi_tf | sweep_bos | zone_ATR | 15.27% | 72 | 1.78% | 46 | 1.08 | 6.16% | True |
| EURUSD | SINGLE 15m | single_tf | sweep_bos_fvg_fib | zone_ATR | 4.42% | 11 | 1.70% | 1 | 999.00 | 0.00% | True |
| DAXEUR | SINGLE 15m | single_tf | sweep_bos_fvg_fib | retr0.786_tp0_stop0.87 | -30.64% | 19 | 1.66% | 11 | 1.18 | 4.71% | True |
| NDXUSD | MTF 15m>1m | multi_tf | sweep_bos_fvg_fib | retr0.618_tp0.414_stop0.87 | -6.20% | 20 | 1.59% | 12 | 1.37 | 1.70% | True |
| DAXEUR | MTF 15m>1m | multi_tf | sweep_bos_fvg_fib | zone_ATR | 2.98% | 9 | 1.54% | 6 | 1.64 | 1.28% | True |
| DAXEUR | SINGLE 15m | single_tf | sweep_bos_fvg_fib | zone_ATR | -3.06% | 9 | 1.54% | 3 | 4.57 | 0.42% | True |
| ETHUSD | MTF 15m>3m | multi_tf | sweep_bos_fib | zone_ATR | -25.40% | 71 | 1.48% | 18 | 1.13 | 3.67% | True |
| ETHUSD | MTF 15m>1m | multi_tf | sweep_bos_fib | zone_ATR | -28.51% | 71 | 1.47% | 18 | 1.13 | 3.67% | True |
| NDXUSD | MTF 15m>1m | multi_tf | sweep_bos_fvg_fib | retr0.786_tp0_stop0.87 | 16.04% | 15 | 1.42% | 11 | 1.09 | 5.31% | False |
| DJIUSD | MTF 15m>3m | multi_tf | sweep_bos_fvg_fib | retr0.618_tp0_stop0.87 | -11.48% | 29 | 1.39% | 18 | 1.11 | 7.10% | True |
| DSHUSD | SINGLE 15m | single_tf | sweep_bos_fvg_fib | zone_ATR | 1.24% | 13 | 1.38% | 9 | 1.25 | 2.47% | True |
| ETHUSD | MTF 15m>5m | multi_tf | sweep_bos_fib | zone_ATR | -30.14% | 70 | 1.36% | 18 | 1.12 | 3.77% | True |
| SPXUSD | MTF 15m>1m | multi_tf | sweep_bos_fib | zone_ATR | -30.78% | 73 | 1.34% | 33 | 1.06 | 9.15% | True |
| NDXUSD | SINGLE 15m | single_tf | sweep_bos_fvg_or_fib | retr0.618_tp0_stop0.87 | 4.36% | 25 | 1.29% | 17 | 1.29 | 3.13% | True |
| NDXUSD | SINGLE 15m | single_tf | sweep_bos_fvg_or_fib | retr0.786_tp0_stop0.87 | 4.36% | 25 | 1.29% | 17 | 1.29 | 3.13% | True |
| NDXUSD | MTF 15m>1m | multi_tf | sweep_bos_fvg_fib | retr0.786_tp0.414_stop0.87 | 18.34% | 15 | 1.29% | 11 | 1.10 | 5.31% | False |
| NDXUSD | MTF 15m>3m | multi_tf | sweep_bos_fib | retr0.618_tp0.414_stop0.87 | -5.03% | 31 | 1.28% | 14 | 1.27 | 1.71% | True |
| NDXUSD | MTF 5m>3m | multi_tf | sweep_bos_fvg_or_fib | zone_ATR | -44.33% | 198 | 1.27% | 84 | 1.03 | 6.36% | True |
| SPXUSD | MTF 15m>1m | multi_tf | sweep_bos_fib | retr0.786_tp0.414_stop0.87 | -44.73% | 69 | 1.17% | 28 | 1.04 | 12.83% | False |
| NDXUSD | MTF 15m>3m | multi_tf | sweep_fvg_only | zone_ATR | -24.75% | 82 | 0.96% | 32 | 1.05 | 6.83% | True |
| ETHUSD | MTF 5m>3m | multi_tf | sweep_bos_fvg_fib | zone_ATR | -27.24% | 70 | 0.96% | 14 | 1.10 | 3.82% | True |
| NDXUSD | MTF 15m>5m | multi_tf | sweep_bos_fvg_or_fib | retr0.618_tp0_stop0.87 | -2.64% | 28 | 0.94% | 18 | 1.35 | 1.11% | True |
| NDXUSD | MTF 15m>5m | multi_tf | sweep_bos_fvg_or_fib | retr0.786_tp0_stop0.87 | -2.64% | 28 | 0.94% | 18 | 1.35 | 1.11% | True |
| NDXUSD | MTF 15m>1m | multi_tf | sweep_bos_fvg_fib | zone_ATR | 3.86% | 4 | 0.90% | 2 | 1.87 | 1.03% | True |
| ETHUSD | SINGLE 15m | single_tf | sweep_bos_fvg_fib | retr0.786_tp0.414_stop0.87 | -17.48% | 28 | 0.89% | 8 | 1.14 | 5.08% | True |
| DJIUSD | MTF 15m>5m | multi_tf | sweep_bos_fvg_fib | retr0.786_tp0_stop0.87 | -19.92% | 22 | 0.89% | 13 | 1.07 | 8.13% | True |
| NDXUSD | MTF 15m>3m | multi_tf | sweep_bos_fvg_fib | retr0.618_tp0.414_stop0.87 | -0.57% | 20 | 0.88% | 12 | 1.20 | 1.71% | True |
| NDXUSD | MTF 15m>5m | multi_tf | sweep_bos_fvg_fib | zone_ATR | -0.71% | 4 | 0.86% | 2 | 1.81 | 1.06% | True |
| NDXUSD | MTF 15m>3m | multi_tf | sweep_bos_fvg_fib | zone_ATR | 1.69% | 4 | 0.86% | 2 | 1.80 | 1.07% | True |
| NDXUSD | MTF 5m>1m | multi_tf | sweep_bos | zone_ATR | -61.22% | 368 | 0.79% | 129 | 1.01 | 9.82% | True |
| DJIUSD | MTF 5m>3m | multi_tf | sweep_bos_fvg_fib | zone_ATR | -18.81% | 36 | 0.77% | 20 | 1.06 | 4.78% | True |
| ETHUSD | MTF 15m>5m | multi_tf | sweep_bos_fvg_fib | zone_ATR | -6.12% | 16 | 0.72% | 2 | 1.61 | 1.18% | True |
| ETHUSD | SINGLE 15m | single_tf | sweep_bos_fvg_fib | zone_ATR | -7.00% | 16 | 0.72% | 2 | 1.61 | 1.18% | True |
| NDXUSD | MTF 15m>3m | multi_tf | sweep_bos_fvg_or_fib | retr0.618_tp0_stop0.87 | 2.54% | 28 | 0.65% | 19 | 1.22 | 1.23% | True |
| NDXUSD | MTF 15m>3m | multi_tf | sweep_bos_fvg_or_fib | retr0.786_tp0_stop0.87 | 2.54% | 28 | 0.65% | 19 | 1.22 | 1.23% | True |
| NDXUSD | MTF 15m>5m | multi_tf | sweep_bos_fvg_fib | retr0.618_tp0.414_stop0.87 | -5.69% | 19 | 0.60% | 13 | 1.13 | 2.02% | True |
| NDXUSD | SINGLE 15m | single_tf | sweep_bos_fvg_fib | retr0.786_tp0.414_stop0.87 | 4.21% | 11 | 0.52% | 9 | 1.09 | 3.13% | True |
| NDXUSD | MTF 5m>1m | multi_tf | sweep_bos_fvg | zone_ATR | -39.97% | 202 | 0.39% | 83 | 1.01 | 6.01% | True |
| SPXUSD | MTF 15m>3m | multi_tf | sweep_bos_fib | zone_ATR | -30.02% | 72 | 0.30% | 32 | 1.01 | 9.01% | True |
| NDXUSD | MTF 15m>1m | multi_tf | sweep_bos_fvg_or_fib | retr0.618_tp0_stop0.87 | -0.34% | 29 | 0.26% | 19 | 1.08 | 1.05% | True |
| NDXUSD | MTF 15m>1m | multi_tf | sweep_bos_fvg_or_fib | retr0.786_tp0_stop0.87 | -0.34% | 29 | 0.26% | 19 | 1.08 | 1.05% | True |
| DAXEUR | MTF 15m>3m | multi_tf | sweep_bos | zone_ATR | 4.91% | 98 | 0.19% | 47 | 1.01 | 6.82% | True |
| DAXEUR | MTF 15m>5m | multi_tf | sweep_bos | zone_ATR | 5.93% | 98 | 0.19% | 47 | 1.01 | 6.82% | True |
| EURUSD | MTF 15m>1m | multi_tf | sweep_bos_fvg_fib | zone_ATR | 4.38% | 11 | 0.19% | 2 | 1.14 | 1.29% | True |
| DAXEUR | MTF 15m>1m | multi_tf | sweep_bos | zone_ATR | 4.88% | 98 | 0.11% | 47 | 1.00 | 6.90% | True |
| EURUSD | MTF 15m>3m | multi_tf | sweep_bos_fvg | zone_ATR | -10.59% | 75 | 0.10% | 23 | 1.01 | 4.37% | True |
| EURUSD | MTF 15m>3m | multi_tf | sweep_bos_fvg_or_fib | zone_ATR | -10.00% | 76 | 0.03% | 23 | 1.00 | 4.37% | True |
| DJIUSD | SINGLE 5m | single_tf | sweep_bos_fvg_fib | zone_ATR | -12.90% | 32 | 0.03% | 20 | 1.00 | 5.70% | True |

## خلاصهٔ فارسی

این گزارش نتیجهٔ دو نسخه از مطالعهٔ SWEEP → BOS → FVG → فیبوناچی است: نسخهٔ الف با فیلترهای مستقل و اختیاری FVG و فیبوناچی، زنجیره‌های مرحله‌ای مختلف و سبک‌های ورود/خروج فیبوناچی؛ و نسخهٔ ب با تست فوروارد پنج خانهٔ بهترین نتیجهٔ مطالعهٔ قبلی روی دادهٔ خارج از نمونهٔ طولانی‌تر، واک‌فوروارد ماهانه و شبیه‌سازی کاغذی شش‌ماهه با پارامترهای ثابت. همهٔ اعداد تاریخی هستند و تضمین سود آینده یا ماهانه نیستند. قواعد هزینه، دادهٔ ۲۴ ساعته با مرز روز ۰۰:۰۰ UTC، تقسیم داده و گیت‌ها دقیقاً مانند مطالعهٔ قبلی است. فرض قرارداد DSHUSD همان فرض ریپو است (اسپرد ۰٫۰۳، کمیسیون صفر، اندازهٔ لات ۱، اهرم ۱۰، کریپتوی ۲۴ ساعته) و چون مشخصات واقعی قرارداد DSHUSD را نمی‌دانم در گزارش علامت‌گذاری شده است.

**نسخهٔ الف:** ۱۱۰ خانه بررسی شد (۴۴ تک‌تایم‌فریم و ۶۶ مولتی‌تایم‌فریم). شمارش احکام: {'PROMISING': ۲, 'WEAK': ۹, 'FAIL_PROP_OOS': ۱۶, 'FAIL_IS': ۳۸, 'FAIL_PROP': ۴۵}؛ یعنی ۰ خانه ROBUST، ۲ خانه PROMISING و ۹ خانه WEAK. هیچ زنجیره یا سبک فیبوناچی لبهٔ مثبت پایدار پس از هزینه‌ها نساخت. در ماتریس پایهٔ ثابت، ۱۳۱ ردیف از ۲۵۳۰ ردیف در OOS مثبت شدند، اما جمع OOS همهٔ ترکیب‌ها منفی است. کم‌بدترین ترکیب از نظر جمع OOS: زنجیرهٔ sweep_bos_fvg_fib با سبک zone_ATR با جمع OOS برابر -۱,۶۵۶.۹۷% و ۲۵ خانهٔ مثبت از ۱۱۰ خانه. کم‌بدترین از نظر میانهٔ OOS: sweep_bos_fvg_fib با zone_ATR با میانهٔ -۶.۶۱%. بهترین خانهٔ تکی در ماتریس پایه: NDXUSD MTF ۱۵m>۵m با زنجیرهٔ sweep_bos_fib و سبک retr۰.۷۸۶_tp۰_stop۰.۸۷، IS برابر -۱۸.۶۴% (۲۳ معامله) و OOS برابر ۲۰.۴۵% (۱۲ معامله). این‌ها خانه‌های پراکنده‌اند، نه یک ترکیب تکرارپذیر.

سبک‌های ورود در ۰٫۶۱۸ یا ۰٫۷۸۶ با حد ضرر ۰٫۸۷ و حد سود ۰٫۰ یا ۰٫۴۱۴ معاملات بیشتری از زنجیرهٔ هم‌پوشانی قدیمی می‌سازند، ولی PF جمعی بدتری دارند؛ حد ضرر ثابت ۰٫۸۷ و اهداف ۰٫۰ و ۰٫۴۱۴ انتظار مثبتی پس از هزینه نمی‌سازند. سبک ناحیه‌ای با ریسک ATR (سبک صفر) کم‌بدترین نتیجهٔ جمعی را دارد و باز هم در مجموع زیان‌ده است. پس هیچ ترکیبی پس از هزینه‌ها به‌طور سیستماتیک مثبت نشد.

**نسخهٔ ب:** پنج خانهٔ SINGLE ۵m DAXEUR، SINGLE ۳m DSHUSD، SINGLE ۵m DSHUSD، SINGLE ۳m DJIUSD و MTF ۵m>۳m DAXEUR با همان پارامترهای ثابت قبلی آزمایش شدند. در تقسیم پیوسته با IS سال‌های ۲۰۲۱ تا ۲۰۲۲ و OOS سال‌های ۲۰۲۳ تا ۲۰۲۵، تعداد خانه‌های مثبت و پاس‌کنندهٔ پراپ در OOS برابر ۵ از ۵ است. در واک‌فوروارد ماهانهٔ توسعه‌ای (۳۶ ماه برای هر خانه، جمعاً ۱۸۰ ماه-فولد)، ۵۸ فولد مثبت است. در شبیه‌سازی کاغذی شش ماه آخر (۲۰۲۵-۰۷-۰۱ تا ۲۰۲۵-۱۲-۳۰) با پارامترهای ثابت، ۴ خانه از ۵ خانه مثبت است.

**حکم نسخهٔ ب: نویز، نه لبه.** دادهٔ خارج از نمونهٔ طولانی‌تر، واک‌فوروارد ماهانه و شبیه‌سازی کاغذی شش‌ماهه هیچ‌یک از این پنج خانه را به لبهٔ واقعی تبدیل نکردند؛ نتیجه نشان می‌دهد سودهای مثبت OOS قبلی (۲۰۲۴-۰۷ تا ۲۰۲۵-۱۲) نمونهٔ کوچک و نویز بوده‌اند. هیچ‌یک از این پنج خانه برای معاملهٔ زنده توصیه نمی‌شود.

**آنچه از آریان لازم است:** تأیید مشخصات دقیق قرارداد DSHUSD (اسپرد، اندازهٔ لات، ارزش تیک، کمیسیون و ساعات معاملاتی) چون تنها نمادی است که فرض ریپو برایش تأیید نشده؛ و تصمیم دربارهٔ این‌که آیا با وجود این نتایج منفی، ادامهٔ تحقیق روی این خانوادهٔ راهبردها لازم است یا خیر.
