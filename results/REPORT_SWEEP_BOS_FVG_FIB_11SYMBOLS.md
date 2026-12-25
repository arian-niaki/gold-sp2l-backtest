# SWEEP -> BOS -> FVG -> Fibonacci Golden Pocket on 11 Symbols x 4 Timeframes

**One standalone strategy, four steps in strict order. Stage A edge check, Stage C IS-only search, full validation gate, step ablation, filters, and multi-timeframe variants.**

## 0. Scope and honesty statement

This is a **single rule-based strategy**, not the SMC desk from the agent-teams study and not a live LLM or GitHub agent stack. The four steps (liquidity sweep, break of structure, fair value gap, Fibonacci golden pocket) are implemented from scratch in `python/sweep_bos_fvg_fib/engine.py`. The numbers are historical backtests, **not a guarantee of future or monthly profit**. Every cell is reported, including `NO_VALID_CONFIG`, `FAIL_PROP`, `FAIL_IS`, `FAIL_PROP_OOS` and `WEAK`; no failed cell is hidden.

**Headline:** 110 cells were evaluated (44 single-timeframe + 66 multi-timeframe). **0 ROBUST and 0 PROMISING cells passed the full gate.** There are **7 WEAK cells** (positive OOS with prop pass, but fewer than 30 OOS trades). Verdict counts: {'WEAK': 7, 'FAIL_PROP_OOS': 15, 'FAIL_IS': 26, 'FAIL_PROP': 36, 'NO_VALID_CONFIG': 26}. **The strict four-step sequence has no validated edge after costs.** The sweep-only baseline is already negative, and the Fibonacci overlap removes about 85% of the trades without creating a positive edge. This is stated plainly because that is what the numbers show.

## 1. Data, costs, split, sizing, session calendar

- Data: Dukascopy 1-minute bid, 2021-01-01..2025-12-30; 11 symbols (NDXUSD, DJIUSD, SPXUSD, DAXEUR, EURUSD, XAUUSD, XAGUSD, BRNUSD, ETHUSD, LTCUSD, DSHUSD).
- Bars for this study use the **full 24-hour raw data in UTC days** (non-crypto: Monday-Friday; crypto: all days) so that the requested London, New York open, New York PM, own-session and crypto-weekend filters are real and testable. This differs from the earlier ET-session-only agent-teams bars and is stated explicitly.
- In-sample (IS): 2021-01-01..2024-06-28 (last IS session day; split at 2024-07-01). Locked holdout (OOS): 2024-07-01..2025-12-30. No holdout value was used for parameter, stage, filter or variant selection.
- Sizing: 1% risk per trade, fractional. Prop gate: 5% daily loss limit and 12% total drawdown limit on a $10,000 account.
- Costs: inherited repo costs (half spread per side plus commission per unit and 0.015%/day swap); realised R is clipped to **+/-8R**. Signal on close of bar `b`, entry at open of the next bar; one position at a time; stop checked before target inside a bar. No look-ahead.
- The crypto weekend rule (no Saturday/Sunday UTC entries) is **enforced in every cell**; the `crypto_weekend` filter row therefore equals `none`.

## 2. The four-step setup, invalidation, stops, targets and variants

### 2.1 Exact base sequence (strict order)

1. **SWEEP.** A liquidity level is taken out and price closes back inside within `sweep_window` N bars. Base levels are the recent swing extreme over `sweep_len` L bars (short: a high above the prior swing high; long: a low below the prior swing low). Level sources can be swing only, session high/low + previous-day high/low, or all levels combined. The takeout extreme is the sweep extreme.
2. **BOS.** Within `bos_max` bars after the sweep close, price closes beyond the last opposing swing point before the sweep (short: close below the prior swing low; long: close above the prior swing high). The BOS extreme is the lowest low (short) or highest high (long) from the sweep bar to the BOS bar.
3. **FVG.** After the BOS, within `fvg_max` bars, a three-bar imbalance forms in the reversal direction: short `low[b-2] > high[b]`, long `high[b-2] < low[b]`. The FVG zone is `[high[b], low[b-2]]` for shorts and `[high[b-2], low[b]]` for longs. **Entry is a retest into the gap**, not a market entry at the BOS: a later bar must touch the entry zone; entry is at the open of the following bar.
4. **FIB.** The entry zone must also overlap the Fibonacci golden pocket of the impulse leg from sweep extreme to BOS extreme. For shorts the retracement zone is `bos_extreme + 0.618..0.786 * (sweep_extreme - bos_extreme)`; for longs it is `bos_extreme - 0.786..0.618 * (bos_extreme - sweep_extreme)`. Base pocket is 0.618-0.786; widened variants are 0.500-0.786 and 0.618-0.886. A retest outside the pocket is skipped.

**Invalidation:** before entry, a bar trading 0.25 ATR beyond the sweep extreme cancels the setup. **Stop:** sweep extreme +/-0.05 ATR (`sweep_extreme`), or 1.5/2.0 ATR from entry (`atr1.5`, `atr2.0`). **Targets/exits:** RR 1.0, 1.5, 2.0, 3.0, `trailing2ATR`, `time16` (exit at close after 16 bars), or `session_close` (exit at the last bar of the UTC day).

### 2.2 Variants and filters

- **Step ablation (fixed base parameters, all 44 single-TF cells):** sweep only; sweep+BOS; sweep+BOS+FVG; sweep+BOS+FVG+FIB (base).
- **Fib pockets:** 0.618-0.786 (base), 0.500-0.786, 0.618-0.886.
- **Direction:** both, long-only, short-only.
- **Filters:** none; VWAP; key levels (session high/low, previous-day high/low, VWAP, round numbers); previous daily candle direction; previous daily body size >=0.35 daily ATR14; London 07:00-12:00 UTC; New York open 12:00-15:00 UTC; New York PM 15:00-21:00 UTC; own local session; ATR14/ATR20 ratio in [0.7,1.6]; day-range position; previous-day high/low; crypto weekend (always enforced).

## 3. Stage A: does the base setup have any edge before optimization?

Stage A uses the fixed base config (`len8, window6, bos12, fvg16, retest30, fib 0.618-0.786, sweep stop, RR2, both directions, swing levels, no extra filter`) on IS only, both gross (zero costs) and net. **Gross IS net sum across 44 cells: -319.1%; net IS net sum: -1,713.5%.** 32 of 44 cells have at least 30 IS trades; 2 cells meet the weak Stage-A edge marker (>=30 trades, net>0, PF>1): DAXEUR 5m (3.22% net, 54 trades, PF 1.10), LTCUSD 5m (6.43% net, 79 trades, PF 1.12). The other cells either have fewer than 30 trades or negative net, so Stage A does **not** show a reliable edge before optimization.

Full 44-cell Stage A gross/net table with PF, WR and max DD is in `stage_a_base.csv`. Cells with at least 30 IS trades and positive net (base): DAXEUR 5m (3.22%, 54 trades, PF 1.10), LTCUSD 5m (6.43%, 79 trades, PF 1.12). The remaining cells are negative or have fewer than 30 trades.

## 4. Step-by-step ablation (what each step adds and costs)

All rows use the fixed base parameters above across the 44 single-timeframe cells. `IS net sum %` and `OOS net sum %` are sums of per-cell percentage returns, not a portfolio return. OOS is shown for information only and never used for selection.

| Stage | IS trades | OOS trades | IS net sum % | OOS net sum % | IS positive cells | OOS positive cells | Median IS PF | Cells with IS trades |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| sweep_only | 304422 | 123516 | -4161.37 | -3763.45 | 0/44 | 0/44 | 0.484 | 44/44 |
| sweep_bos | 63178 | 25495 | -3151.18 | -2124.51 | 2/44 | 4/44 | 0.692 | 44/44 |
| sweep_bos_fvg | 49826 | 20286 | -2884.97 | -2041.67 | 2/44 | 2/44 | 0.669 | 44/44 |
| sweep_bos_fvg_fib | 7652 | 2984 | -1713.47 | -1126.04 | 5/44 | 9/44 | 0.439 | 44/44 |

**Reading the ablation:** sweep-only has 304422 IS trades and a median PF of 0.484. Adding BOS removes 241244 trades (79.2%) and raises median PF to 0.692. Adding FVG removes another 13352 trades and leaves median PF at 0.669. Adding the Fibonacci overlap removes 42174 trades (84.6% of the FVG stage) and lowers median PF to 0.439. Every stage has negative IS and OOS net sums. The sweep is already negative; BOS improves quality but does not create an edge; FVG adds little; the Fibonacci overlap is the main trade-count killer. Costs make the loss larger (Stage A gross sum is still negative), so costs are not the only problem.

## 5. Filter table

Each row applies one filter to the fixed base four-step setup across the 44 single-timeframe cells. OOS is shown for information only.

| Filter | IS trades | OOS trades | IS net sum % | OOS net sum % | IS positive cells | OOS positive cells | Median IS PF |
|---|---:|---:|---:|---:|---:|---:|---:|
| none | 7652 | 2984 | -1713.47 | -1126.04 | 5/44 | 9/44 | 0.439 |
| vwap | 3582 | 1421 | -1190.64 | -703.07 | 4/44 | 2/44 | 0.425 |
| key_levels | 3532 | 1255 | -1046.48 | -535.26 | 6/44 | 10/44 | 0.553 |
| prev_day_dir | 3675 | 1482 | -1212.46 | -733.02 | 6/44 | 8/44 | 0.456 |
| prev_day_body | 3790 | 1501 | -1325.46 | -747.52 | 5/44 | 8/44 | 0.403 |
| london_open | 1594 | 591 | -668.01 | -309.79 | 5/44 | 9/44 | 0.517 |
| ny_open | 951 | 404 | -390.81 | -228.36 | 9/44 | 8/44 | 0.484 |
| ny_pm | 1520 | 569 | -629.51 | -286.15 | 9/44 | 11/44 | 0.442 |
| own_session | 4348 | 1523 | -957.25 | -538.65 | 6/44 | 10/44 | 0.504 |
| atr_ratio | 7214 | 2858 | -1665.84 | -1104.49 | 4/44 | 10/44 | 0.445 |
| day_range_pos | 3777 | 1442 | -1253.48 | -702.53 | 4/44 | 11/44 | 0.454 |
| prev_day_hl | 1211 | 467 | -636.90 | -280.55 | 5/44 | 12/44 | 0.425 |
| crypto_weekend | 7652 | 2984 | -1713.47 | -1126.04 | 5/44 | 9/44 | 0.439 |

No filter turns the base setup positive. The least-negative IS sum is `ny_open` (-390.81% IS, median PF 0.484); `key_levels` has the best median PF among the filters but is still negative. Session filters cut trades sharply (London, NY open, NY PM) without producing a positive edge.

## 6. Stage C: IS-only search and full validation gate

**Search method:** for every cell, a deterministic seeded random sample from the full discrete structural grid plus fixed base/fib/direction/stop/exit variants. Grid size: 8845200 combinations. Search configs per cell: 180 for single-timeframe cells (44 cells) and 100 for multi-timeframe cells (66 cells). Seed = `20261225 + symbol_index*1000 + timeframe_index*10` (single) or `+500+pair_index*17` (MTF). A config enters the candidate pool only with at least 30 IS trades. The chosen config is the highest prop-aware score (`net_pct - 3*max(0,DD-8) - 3*max(0,daily_loss-4)`) among IS-valid configs; if none is IS-valid, the best net config with >=30 IS trades is shown and marked failed.

**Gate:** locked holdout; 4-fold anchored walk-forward with refit of config choice on each train part; 1,000-resample Monte Carlo on OOS trade R with P(12% DD breach), P(net>=8%), P(net>=10%); one-at-a-time parameter stability across neighbours (stable = >=3 neighbours, >=60% positive IS, >=60% positive OOS, OOS net>0). `ROBUST` requires IS net>0, OOS net>0, >=30 OOS trades, OOS prop pass, WF >=3/4, stable and MC P12 <=50%; `PROMISING` requires the same OOS conditions with WF >=2/4 or stable, but not ROBUST. `WEAK` has positive OOS and OOS prop pass but fails trade count or WF/stability.

**Single-timeframe result:** {'FAIL_IS': 11, 'FAIL_PROP': 12, 'FAIL_PROP_OOS': 9, 'WEAK': 5, 'NO_VALID_CONFIG': 7}. **Multi-timeframe result:** {'FAIL_PROP': 24, 'FAIL_IS': 15, 'FAIL_PROP_OOS': 6, 'WEAK': 2, 'NO_VALID_CONFIG': 19}.

### 6.1 All 44 single-timeframe cells

| Symbol | TF | Verdict | IS net % | IS trades | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS trades | OOS avg daily $ | Best/worst month % | OOS prop | WF | MC P12 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|
| BRNUSD | 1m | FAIL_IS | -4.95 | 34 | -12.50 | 0.41 | 22.2% | 12.50 | 18 | -3.22 | 7.18% / -4.64% | no | 2/4 | 0.733 |
| BRNUSD | 3m | FAIL_PROP | -8.07 | 35 | -10.92 | 0.17 | 28.6% | 11.69 | 14 | -2.81 | 4.92% / -3.84% | no | 0/4 | 0.449 |
| BRNUSD | 5m | FAIL_IS | -6.92 | 34 | -2.07 | 0.61 | 27.3% | 4.22 | 11 | -0.53 | 2.78% / -3.06% | no | 1/4 | 0.000 |
| BRNUSD | 15m | FAIL_PROP | -9.44 | 38 | -9.69 | 0.25 | 13.3% | 9.69 | 15 | -2.50 | 2.28% / -3.24% | no | 0/4 | 0.313 |
| DAXEUR | 1m | FAIL_IS | -3.73 | 61 | -6.20 | 0.74 | 27.0% | 11.18 | 37 | -1.59 | 6.83% / -3.24% | no | 2/4 | 0.543 |
| DAXEUR | 3m | FAIL_PROP_OOS | 2.08 | 33 | -0.64 | 0.89 | 42.9% | 3.86 | 14 | -0.16 | 10.98% / -2.31% | no | 2/4 | 0.000 |
| DAXEUR | 5m | WEAK | 27.53 | 54 | 4.73 | 1.37 | 37.5% | 4.75 | 24 | 1.21 | 5.29% / -2.34% | yes | 1/4 | 0.014 |
| DAXEUR | 15m | NO_VALID_CONFIG | -12.66 | 29 | 2.94 | 1.29 | 45.5% | 5.10 | 22 | 0.75 | 4.55% / -2.07% | yes | 0/4 | 0.003 |
| DJIUSD | 1m | FAIL_PROP_OOS | 2.04 | 37 | -5.33 | 0.55 | 20.0% | 8.12 | 20 | -1.36 | 3.85% / -2.56% | no | 0/4 | 0.114 |
| DJIUSD | 3m | WEAK | 0.03 | 30 | 1.80 | 1.13 | 41.7% | 7.35 | 24 | 0.46 | 6.15% / -3.27% | yes | 2/4 | 0.120 |
| DJIUSD | 5m | FAIL_PROP_OOS | 5.72 | 35 | -11.44 | 0.44 | 13.0% | 13.75 | 23 | -2.93 | 6.04% / -2.98% | no | 3/4 | 0.705 |
| DJIUSD | 15m | NO_VALID_CONFIG | -2.47 | 16 | 2.10 | 2.94 | 80.0% | 1.05 | 5 | 0.54 | 3.10% / -1.50% | yes | 0/4 | 0.000 |
| DSHUSD | 1m | FAIL_PROP_OOS | 13.27 | 80 | -28.62 | 0.18 | 16.1% | 29.50 | 31 | -5.68 | 4.70% / -7.07% | no | 2/4 | 1.000 |
| DSHUSD | 3m | WEAK | 12.56 | 32 | 2.67 | 1.37 | 44.4% | 4.45 | 9 | 0.53 | 9.23% / -3.03% | yes | 2/4 | 0.006 |
| DSHUSD | 5m | WEAK | 14.87 | 37 | 2.65 | 1.27 | 50.0% | 5.50 | 16 | 0.53 | 3.90% / -3.08% | yes | 2/4 | 0.010 |
| DSHUSD | 15m | FAIL_PROP_OOS | 10.37 | 40 | -10.48 | 0.03 | 13.3% | 10.53 | 15 | -2.08 | 3.55% / -2.91% | no | 2/4 | 0.221 |
| ETHUSD | 1m | FAIL_IS | -7.89 | 34 | -7.40 | 0.39 | 23.1% | 8.03 | 13 | -1.35 | 1.87% / -3.56% | no | 0/4 | 0.165 |
| ETHUSD | 3m | FAIL_IS | -3.87 | 39 | -0.49 | 0.97 | 27.8% | 5.63 | 18 | -0.09 | 8.01% / -2.98% | no | 0/4 | 0.098 |
| ETHUSD | 5m | FAIL_IS | -3.56 | 34 | -1.40 | 0.72 | 50.0% | 2.83 | 8 | -0.26 | 2.65% / -4.42% | no | 0/4 | 0.000 |
| ETHUSD | 15m | FAIL_IS | -9.64 | 30 | 1.12 | 1.41 | 50.0% | 1.62 | 6 | 0.20 | 3.89% / -2.30% | yes | 1/4 | 0.000 |
| EURUSD | 1m | FAIL_PROP | -17.89 | 46 | -8.97 | 0.35 | 42.1% | 8.97 | 19 | -2.29 | 2.08% / -4.84% | no | 0/4 | 0.264 |
| EURUSD | 3m | FAIL_PROP | -5.31 | 42 | -7.90 | 0.48 | 31.2% | 8.99 | 16 | -2.02 | 5.84% / -4.34% | no | 0/4 | 0.376 |
| EURUSD | 5m | FAIL_PROP | -16.44 | 31 | -11.93 | 0.26 | 25.0% | 14.22 | 16 | -3.04 | 2.83% / -3.95% | no | 0/4 | 0.617 |
| EURUSD | 15m | NO_VALID_CONFIG | -5.65 | 28 | 3.85 | 4.25 | 50.0% | 1.13 | 2 | 0.98 | 7.25% / -2.32% | yes | 0/4 | 0.000 |
| LTCUSD | 1m | FAIL_PROP_OOS | 7.25 | 56 | -5.91 | 0.40 | 35.7% | 5.91 | 14 | -1.08 | 3.83% / -4.29% | no | 1/4 | 0.032 |
| LTCUSD | 3m | FAIL_PROP_OOS | 13.01 | 55 | -0.07 | 1.00 | 42.9% | 7.56 | 28 | -0.01 | 5.44% / -3.34% | no | 1/4 | 0.118 |
| LTCUSD | 5m | FAIL_PROP_OOS | 25.78 | 43 | -9.42 | 0.57 | 24.0% | 11.92 | 25 | -1.72 | 5.37% / -3.73% | no | 1/4 | 0.551 |
| LTCUSD | 15m | FAIL_IS | -2.54 | 40 | -4.29 | 0.70 | 36.4% | 8.15 | 22 | -0.78 | 3.55% / -2.66% | no | 0/4 | 0.129 |
| NDXUSD | 1m | FAIL_IS | -7.47 | 30 | -0.44 | 0.87 | 33.3% | 2.04 | 9 | -0.11 | 3.88% / -2.07% | no | 1/4 | 0.000 |
| NDXUSD | 3m | FAIL_PROP_OOS | 0.13 | 62 | -0.20 | 0.98 | 40.0% | 5.28 | 30 | -0.05 | 8.84% / -2.90% | no | 1/4 | 0.011 |
| NDXUSD | 5m | FAIL_IS | -4.30 | 40 | 7.76 | 3.80 | 58.3% | 1.25 | 12 | 1.98 | 4.46% / -2.33% | yes | 2/4 | 0.000 |
| NDXUSD | 15m | NO_VALID_CONFIG | 0.05 | 26 | -3.60 | 0.00 | 0.0% | 3.60 | 4 | -0.92 | 6.49% / -8.00% | no | 0/4 | 0.000 |
| SPXUSD | 1m | FAIL_PROP | -12.18 | 69 | 4.51 | 1.47 | 52.6% | 4.62 | 19 | 1.15 | 4.31% / -4.07% | yes | 0/4 | 0.004 |
| SPXUSD | 3m | WEAK | 7.37 | 36 | 1.09 | 1.09 | 42.1% | 5.91 | 19 | 0.28 | 4.19% / -3.49% | yes | 1/4 | 0.030 |
| SPXUSD | 5m | FAIL_IS | -4.45 | 37 | -2.93 | 0.52 | 33.3% | 3.21 | 9 | -0.75 | 6.66% / -3.25% | no | 1/4 | 0.000 |
| SPXUSD | 15m | NO_VALID_CONFIG | -5.32 | 20 | 2.38 | 1.71 | 50.0% | 2.23 | 6 | 0.61 | 1.97% / -3.58% | yes | 0/4 | 0.000 |
| XAGUSD | 1m | FAIL_PROP | -17.61 | 31 | -2.72 | 0.00 | 0.0% | 2.72 | 2 | -0.70 | 2.40% / -3.37% | no | 0/4 | 0.000 |
| XAGUSD | 3m | FAIL_PROP | -19.76 | 31 | -0.87 | 0.62 | 50.0% | 1.61 | 4 | -0.22 | 0.75% / -4.36% | no | 0/4 | 0.000 |
| XAGUSD | 5m | FAIL_PROP | -16.37 | 30 | -1.79 | 0.23 | 33.3% | 2.34 | 3 | -0.46 | 1.54% / -3.14% | no | 0/4 | 0.000 |
| XAGUSD | 15m | NO_VALID_CONFIG | -13.46 | 20 | -2.92 | 0.00 | 0.0% | 2.92 | 2 | -0.75 | 1.77% / -2.91% | no | 0/4 | 0.000 |
| XAUUSD | 1m | FAIL_PROP | -13.31 | 31 | -9.72 | 0.45 | 20.0% | 14.44 | 15 | -2.49 | 2.77% / -5.27% | no | 0/4 | 0.536 |
| XAUUSD | 3m | FAIL_PROP | -6.76 | 54 | 3.15 | 1.52 | 45.5% | 5.01 | 11 | 0.81 | 2.54% / -3.48% | yes | 0/4 | 0.000 |
| XAUUSD | 5m | FAIL_PROP | -13.21 | 42 | -1.27 | 0.83 | 53.8% | 6.38 | 13 | -0.33 | 1.86% / -9.28% | no | 0/4 | 0.004 |
| XAUUSD | 15m | NO_VALID_CONFIG | -8.77 | 8 | -1.07 | 0.00 | 0.0% | 1.07 | 1 | -0.27 | -1.07% / -2.30% | no | 0/4 | 0.000 |

Note: best/worst month is the full 2021-2025 trade equity chain. `OOS prop` is the 5% daily / 12% total gate. `WF` is positive folds out of 4. The full per-cell columns (IS PF/WR/DD/avg daily, OOS P8/P10, stability %, stable flag, flags) are in `single_tf_cells.csv`.

### 6.2 WEAK cells (the only positive-OOS outcomes)

| Variant | Cell | Symbol | Verdict | IS net % | IS trades | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS trades | OOS avg daily $ | WF | MC P12 | Stable | Flags |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| single_tf | SINGLE 5m | DAXEUR | WEAK | 27.53 | 54 | 4.73 | 1.37 | 37.5% | 4.75 | 24 | 1.21 | 1/4 | 0.014 | yes | OOS_TRADES_LT_30;WF_LT_2_OF_4 |
| single_tf | SINGLE 3m | DSHUSD | WEAK | 12.56 | 32 | 2.67 | 1.37 | 44.4% | 4.45 | 9 | 0.53 | 2/4 | 0.006 | yes | OOS_TRADES_LT_30 |
| single_tf | SINGLE 5m | DSHUSD | WEAK | 14.87 | 37 | 2.65 | 1.27 | 50.0% | 5.50 | 16 | 0.53 | 2/4 | 0.010 | no | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS |
| single_tf | SINGLE 3m | DJIUSD | WEAK | 0.03 | 30 | 1.80 | 1.13 | 41.7% | 7.35 | 24 | 0.46 | 2/4 | 0.120 | no | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS |
| single_tf | SINGLE 3m | SPXUSD | WEAK | 7.37 | 36 | 1.09 | 1.09 | 42.1% | 5.91 | 19 | 0.28 | 1/4 | 0.030 | no | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 |
| single_tf | SINGLE 5m | DSHUSD | WEAK | 14.87 | 37 | 2.65 | 1.27 | 50.0% | 5.50 | 16 | 0.53 | 2/4 | 0.010 | no | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS |
| multi_tf | MTF 5m>3m | DAXEUR | WEAK | 15.95 | 54 | 1.62 | 1.12 | 37.5% | 4.90 | 24 | 0.41 | 1/4 | 0.035 | no | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 |
| multi_tf | MTF 5m>1m | DAXEUR | WEAK | 2.44 | 35 | 0.33 | 1.11 | 58.3% | 2.17 | 12 | 0.08 | 0/4 | 0.000 | no | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 |

All seven WEAK cells fail the 30-OOS-trade minimum and most fail walk-forward; none meets the full gate. They are research candidates only, not validated edges.

## 7. Multi-timeframe variant: HTF structure, LTF retest entry

Pairs: 15m>1m, 15m>3m, 15m>5m, 5m>1m, 5m>3m, 3m>1m (structure TF > entry TF). Sweep, BOS and the FVG / Fibonacci zone are detected on the higher-timeframe bars; the retest into the zone and the entry/exit simulation are taken on the lower-timeframe bars. Same costs, split, prop gate, 100-config seeded search per cell, and gate as the single-TF cells.

| Pair | Cells | ROBUST | PROMISING | WEAK | FAIL_PROP | FAIL_IS | FAIL_PROP_OOS | NO_VALID | IS trades | OOS trades | IS net sum % | OOS net sum % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 15m>1m | 11 | 0 | 0 | 0 | 3 | 1 | 0 | 7 | 285 | 95 | -98.17 | -41.54 |
| 15m>3m | 11 | 0 | 0 | 0 | 4 | 2 | 0 | 5 | 332 | 130 | -87.59 | -55.97 |
| 15m>5m | 11 | 0 | 0 | 0 | 1 | 3 | 0 | 7 | 268 | 102 | -54.12 | -30.73 |
| 5m>1m | 11 | 0 | 0 | 1 | 4 | 6 | 0 | 0 | 436 | 179 | -125.51 | -81.14 |
| 5m>3m | 11 | 0 | 0 | 1 | 5 | 2 | 3 | 0 | 535 | 187 | -55.60 | -63.58 |
| 3m>1m | 11 | 0 | 0 | 0 | 7 | 1 | 3 | 0 | 485 | 207 | -96.29 | -62.09 |

### 7.1 Multi-timeframe positive-OOS cells

The full 66-row per-cell MTF table (IS/OOS net %, PF, WR, max DD, trades, avg daily $, best/worst month, prop, WF, MC, stability, flags) is in `mtf_cells.csv`. The only MTF cells with positive OOS are:

| Pair | Symbol | Verdict | IS net % | IS trades | OOS net % | OOS trades | OOS prop | WF | MC P12 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|
| 5m>1m | DAXEUR | WEAK | 2.44 | 35 | 0.33 | 12 | yes | 0/4 | 0.000 |
| 5m>3m | DAXEUR | WEAK | 15.95 | 54 | 1.62 | 24 | yes | 1/4 | 0.035 |

Best MTF cell: **MTF 5m>3m DAXEUR — WEAK**, IS 15.95% (54 trades), OOS 1.62% (24 trades), OOS PF 1.12, WF 1/4, MC P12 0.035. It does not pass the 30-OOS-trade minimum, so it is WEAK only. MTF does not rescue the sequence.

## 8. Best 5 cells overall with their exact rules

Rank order: verdict tier first (`ROBUST > PROMISING > WEAK > FAIL_PROP_OOS > ...`), then OOS net. **Important:** no cell passed the full gate; the five below are the best observed cells, all `WEAK` or failed, and must not be read as validated edges.

### 1. SINGLE 5m — DAXEUR — `WEAK`

- Numbers: IS net **27.53%** (54 trades), OOS net **4.73%** (24 trades), OOS PF **1.37**, OOS WR **37.5%**, OOS max DD **4.75%**, OOS avg daily **$1.21**, best/worst month **5.29% / -2.34%**. OOS prop pass **yes**, WF **1/4**, MC P12 **0.014**, P8 **0.334**, P10 **0.248**, stability **69.0%**, stable **yes**, flags `OOS_TRADES_LT_30;WF_LT_2_OF_4`.
- Exact config: `stage=sweep_bos_fvg_fib;sweep_len=8;sweep_window=6;bos_max=12;fvg_max=16;retest_max=30;fib=0.618-0.786;stop=atr2.0;exit=RR2.0;direction=both;sweep_levels=swing;filter=none`.
- Interpreted: stage `sweep_bos_fvg_fib`; sweep length 8, sweep window 6, BOS max 12, FVG max 16, retest max 30; fib pocket `0.618-0.786`; stop `atr2.0`; exit `RR2.0`; direction `both`; sweep levels `swing`; filter `none`; structure TF `5m`, entry TF `5m`.

### 2. SINGLE 3m — DSHUSD — `WEAK`

- Numbers: IS net **12.56%** (32 trades), OOS net **2.67%** (9 trades), OOS PF **1.37**, OOS WR **44.4%**, OOS max DD **4.45%**, OOS avg daily **$0.53**, best/worst month **9.23% / -3.03%**. OOS prop pass **yes**, WF **2/4**, MC P12 **0.006**, P8 **0.160**, P10 **0.155**, stability **66.7%**, stable **yes**, flags `OOS_TRADES_LT_30`.
- Exact config: `stage=sweep_bos_fvg_fib;sweep_len=5;sweep_window=6;bos_max=30;fvg_max=16;retest_max=90;fib=0.500-0.786;stop=atr1.5;exit=RR3.0;direction=short_only;sweep_levels=session_prior;filter=atr_ratio`.
- Interpreted: stage `sweep_bos_fvg_fib`; sweep length 5, sweep window 6, BOS max 30, FVG max 16, retest max 90; fib pocket `0.500-0.786`; stop `atr1.5`; exit `RR3.0`; direction `short_only`; sweep levels `session_prior`; filter `atr_ratio`; structure TF `3m`, entry TF `3m`.

### 3. SINGLE 5m — DSHUSD — `WEAK`

- Numbers: IS net **14.87%** (37 trades), OOS net **2.65%** (16 trades), OOS PF **1.27**, OOS WR **50.0%**, OOS max DD **5.50%**, OOS avg daily **$0.53**, best/worst month **3.90% / -3.08%**. OOS prop pass **yes**, WF **2/4**, MC P12 **0.010**, P8 **0.195**, P10 **0.110**, stability **42.9%**, stable **no**, flags `OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS`.
- Exact config: `stage=sweep_bos_fvg_fib;sweep_len=8;sweep_window=6;bos_max=30;fvg_max=48;retest_max=8;fib=0.500-0.786;stop=sweep_extreme;exit=RR2.0;direction=short_only;sweep_levels=swing;filter=prev_day_hl`.
- Interpreted: stage `sweep_bos_fvg_fib`; sweep length 8, sweep window 6, BOS max 30, FVG max 48, retest max 8; fib pocket `0.500-0.786`; stop `sweep_extreme`; exit `RR2.0`; direction `short_only`; sweep levels `swing`; filter `prev_day_hl`; structure TF `5m`, entry TF `5m`.

### 4. SINGLE 3m — DJIUSD — `WEAK`

- Numbers: IS net **0.03%** (30 trades), OOS net **1.80%** (24 trades), OOS PF **1.13**, OOS WR **41.7%**, OOS max DD **7.35%**, OOS avg daily **$0.46**, best/worst month **6.15% / -3.27%**. OOS prop pass **yes**, WF **2/4**, MC P12 **0.120**, P8 **0.226**, P10 **0.180**, stability **40.5%**, stable **no**, flags `OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS`.
- Exact config: `stage=sweep_bos_fvg_fib;sweep_len=12;sweep_window=3;bos_max=12;fvg_max=16;retest_max=30;fib=0.618-0.786;stop=sweep_extreme;exit=trailing2ATR;direction=both;sweep_levels=swing;filter=crypto_weekend`.
- Interpreted: stage `sweep_bos_fvg_fib`; sweep length 12, sweep window 3, BOS max 12, FVG max 16, retest max 30; fib pocket `0.618-0.786`; stop `sweep_extreme`; exit `trailing2ATR`; direction `both`; sweep levels `swing`; filter `crypto_weekend`; structure TF `3m`, entry TF `3m`.

### 5. MTF 5m>3m — DAXEUR — `WEAK`

- Numbers: IS net **15.95%** (54 trades), OOS net **1.62%** (24 trades), OOS PF **1.12**, OOS WR **37.5%**, OOS max DD **4.90%**, OOS avg daily **$0.41**, best/worst month **6.48% / -2.33%**. OOS prop pass **yes**, WF **1/4**, MC P12 **0.035**, P8 **0.147**, P10 **0.095**, stability **57.1%**, stable **no**, flags `OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4`.
- Exact config: `stage=sweep_bos_fvg_fib;sweep_len=8;sweep_window=6;bos_max=12;fvg_max=16;retest_max=30;fib=0.618-0.786;stop=atr2.0;exit=RR2.0;direction=both;sweep_levels=swing;filter=none`.
- Interpreted: stage `sweep_bos_fvg_fib`; sweep length 8, sweep window 6, BOS max 12, FVG max 16, retest max 30; fib pocket `0.618-0.786`; stop `atr2.0`; exit `RR2.0`; direction `both`; sweep levels `swing`; filter `none`; structure TF `5m`, entry TF `3m`.
- MTF execution: sweep, BOS, FVG and Fibonacci zone are found on the higher timeframe; the retest into the gap/pocket zone and the entry, stop, target and time/session exit are taken on the lower timeframe.

## 9. Equity and drawdown charts for the top 5 cells

Charts chain the realised trade R values at 1% risk (`equity *= 1 + 0.01*R`, starting at $10,000) from the stored trade list, with the locked holdout start marked. They are trade-by-trade, not mark-to-market.

**#1 SINGLE 5m DAXEUR** — WEAK; OOS net 4.73%, OOS max DD 4.75%.

![SINGLE 5m DAXEUR equity and drawdown](sweep_bos_fvg_fib/charts/top_1_SINGLE_5m_DAXEUR_equity_dd.png)

**#2 SINGLE 3m DSHUSD** — WEAK; OOS net 2.67%, OOS max DD 4.45%.

![SINGLE 3m DSHUSD equity and drawdown](sweep_bos_fvg_fib/charts/top_2_SINGLE_3m_DSHUSD_equity_dd.png)

**#3 SINGLE 5m DSHUSD** — WEAK; OOS net 2.65%, OOS max DD 5.50%.

![SINGLE 5m DSHUSD equity and drawdown](sweep_bos_fvg_fib/charts/top_3_SINGLE_5m_DSHUSD_equity_dd.png)

**#4 SINGLE 3m DJIUSD** — WEAK; OOS net 1.80%, OOS max DD 7.35%.

![SINGLE 3m DJIUSD equity and drawdown](sweep_bos_fvg_fib/charts/top_4_SINGLE_3m_DJIUSD_equity_dd.png)

**#5 MTF 5m>3m DAXEUR** — WEAK; OOS net 1.62%, OOS max DD 4.90%.

![MTF 5m>3m DAXEUR equity and drawdown](sweep_bos_fvg_fib/charts/top_5_MTF_5mto3m_DAXEUR_equity_dd.png)

## 10. What the numbers say

- **No validated edge.** 0 ROBUST, 0 PROMISING, 7 WEAK out of 110 cells. 26 cells are `NO_VALID_CONFIG`, 36 `FAIL_PROP` (no IS-valid config), and the rest fail IS or OOS. No cell passes the full gate.
- **Which step kills it:** sweep-only is already negative (IS net sum -4161.37%, median PF 0.484). BOS cuts trades by about 79% and raises median PF to 0.692 but stays negative. FVG changes little. Fibonacci overlap removes about 85% of the remaining trades and does not create a positive edge (median PF 0.439). So the sequence has no edge at any step; the golden-pocket intersection is the main frequency killer, not the creator of edge.
- **Costs:** Stage A base gross IS sum is -319.06% and net IS sum is -1713.47%. Costs make the loss much worse, but the gross result is also negative, so the problem is not only costs.
- **Filters:** none of the 13 filters turns the fixed base setup positive. London, NY open and NY PM cut trade count without adding a positive edge; key levels has the best median PF (still <0.6).
- **MTF:** 66 MTF cells produce two WEAK cells; none passes the gate. Higher-timeframe structure plus lower-timeframe retest does not fix the negative base edge.
- **Overfitting verdict:** the sequence fails out-of-sample; there is no evidence of a stable, prop-compliant edge. The apparent positive IS flukes (for example some DSHUSD/LTCUSD/DAXEUR cells) fail on holdout or have too few trades; do not treat them as production candidates. No monthly profit guarantee is made.

## 11. Files and reproducibility

- Code: `python/sweep_bos_fvg_fib/engine.py` (standalone four-step state machine, entry simulator, filters, MTF mapping), `run_study.py` (Stage A, ablation, filters, Stage C, gate, CSVs), `make_report.py` (this report and charts).
- CSVs in `results/sweep_bos_fvg_fib/`: `stage_a_base.csv`, `step_ablation_cells.csv`, `step_ablation_summary.csv`, `filter_cells.csv`, `filter_summary.csv`, `single_tf_cells.csv`, `mtf_cells.csv`, `all_cells.csv`, `top_cells.csv`, `top5_cells.csv`, `walkforward_folds.csv`, `stability_neighbors.csv`; per-cell JSON state with trades in `_state/`.
- Reproduce: `python3 python/sweep_bos_fvg_fib/run_study.py --workers 3 --force`, then `python3 python/sweep_bos_fvg_fib/make_report.py`.

---

## خلاصه فارسی (Persian summary)

این مطالعه یک استراتژی واحد و مبتنی بر قواعد است که چهار مرحله را دقیقاً به ترتیب اجرا می‌کند: ۱) جاروب نقدینگی (SWEEP) با بسته‌شدن دوباره داخل محدوده در پنجره N، ۲) شکست ساختار (BOS) در جهت برگشت، ۳) شکاف ارزش منصفانه (FVG) و ورود روی ری‌تست شکاف، ۴) فیلتر جیب طلایی فیبوناچی 0.618 تا 0.786 روی ساقهٔ حرکت از سقف/کف جاروب تا انتهای BOS. این پیاده‌سازی مستقل است و منطق میز SMC قبلی را بازاستفاده نمی‌کند؛ عامل LLM یا GitHub agent زنده‌ای اجرا نشده و هیچ تضمین سود ماهانه‌ای وجود ندارد.

داده‌ها همان دادهٔ ۱ دقیقه‌ای Dukascopy است (۱۱ نماد، ۲۰۲۱-۰۱-۰۱ تا ۲۰۲۵-۱۲-۳۰) اما برای قابل‌آزمون‌بودن فیلترهای سشن لندن/نیویورک/سشن خود نماد، میله‌ها روی دادهٔ ۲۴ ساعته در روزهای UTC ساخته شده‌اند (کریپتو همهٔ روزها با قاعدهٔ ممنوعیت شنبه/یکشنبه). تقسیم IS تا ۲۰۲۴-۰۶-۲۸ و هلداوت قفل‌شده از ۲۰۲۴-۰۷-۰۱، ریسک ۱٪ کسری، گیت پراپ ۵٪ روزانه/۱۲٪ کل، هزینه‌ها و سقف ±8R مانند قبل است.

نتیجهٔ کلی: از 110 خانه (۴۴ تک‌تایم‌فریم + ۶۶ مولتی‌تایم‌فریم)، **0 خانه ROBUST و 0 خانه PROMISING** وجود دارد؛ یعنی **هیچ خانه‌ای گیت کامل را پاس نکرد**. 7 خانه WEAK است (سود OOS مثبت و پاس پراپ ولی کمتر از ۳۰ معاملهٔ OOS). شمارش احکام: {'WEAK': 7, 'FAIL_PROP_OOS': 15, 'FAIL_IS': 26, 'FAIL_PROP': 36, 'NO_VALID_CONFIG': 26}. **دنبالهٔ چهارمرحله‌ای پس از هزینه‌ها هیچ لبهٔ معتبری ندارد.**

Stage A (تنظیمات پایه، فقط IS): جمع سود ناخالص ۴۴ خانه -319.06٪ و جمع سود خالص -1713.47٪ است؛ 32 خانه حداقل ۳۰ معاملهٔ IS دارند و فقط 2 خانه نشانهٔ ضعیف لبه دارند. پس لبه حتی پیش از هزینه‌ها هم وجود ندارد.

آبلیشن مرحله‌به‌مرحله (۴۴ خانه، پارامترهای ثابت): فقط SWEEP با 304422 معاملهٔ IS و PF میانهٔ 0.484 زیان‌ده است. افزودن BOS حدود ۷۹٪ معاملات را حذف می‌کند و PF میانه را به 0.692 می‌رساند ولی هنوز منفی است. FVG تغییر کمی می‌دهد. افزودن جیب طلایی فیبوناچی حدود ۸۵٪ معاملات باقی‌مانده را حذف می‌کند و PF میانه را به 0.439 می‌رساند. هیچ مرحله‌ای جمع OOS مثبت ندارد (SWEEP -3763.45٪، BOS -2124.51٪، FVG -2041.67٪، FIB -1126.04٪). بنابراین مشکل فقط هزینه نیست؛ خود دنباله لبه ندارد و مرحلهٔ فیبوناچی بیشترین کاهش تعداد معاملات را ایجاد می‌کند.

فیلترها: هیچ‌یک از ۱۳ فیلتر تنظیمات پایه را مثبت نمی‌کند. فیلترهای سشن لندن/نیویورک تعداد معاملات را کم می‌کنند ولی سود پایدار نمی‌سازند؛ key_levels بهترین PF میانه را دارد (هنوز زیر ۰٫۶).

بهترین خانه‌ها (همه WEAK و بدون پاس گیت): SINGLE 5m DAXEUR با IS 27.53% (54 معامله) و OOS 4.73% (24 معامله، PF 1.37)، و چند خانهٔ WEAK دیگر در DSHUSD و DJIUSD و یک خانهٔ MTF در DAXEUR. همه به‌دلیل کمتر از ۳۰ معاملهٔ OOS یا ضعف واک‌فوروارد پاس نشده‌اند.

نتیجهٔ مولتی‌تایم‌فریم: ۶۶ خانه بررسی شد؛ فقط دو خانه WEAK و هیچ خانهٔ ROBUST/PROMISING وجود ندارد. ساختار در تایم‌فریم بالاتر و ورود ری‌تست در تایم‌فریم پایین‌تر لبهٔ منفی را جبران نمی‌کند.

حکم بیش‌برازش: شواهد نشان می‌دهد دنبالهٔ چهارمرحله‌ای در دادهٔ خارج از نمونه لبهٔ پایدار ندارد؛ سودهای مثبت IS در برخی خانه‌ها در هلداوت از بین می‌روند یا تعداد معاملهٔ کافی ندارند. این‌ها نامزدهای پژوهشی هستند نه سیگنال معاملاتی. برای قدم بعدی از آریان لازم است: تأیید دادهٔ ۲۴ ساعته و تقویم سشن موردنظر (چون در تسک قبلی تقویم ET استفاده شده بود)، تأیید مشخصات دقیق نمادها به‌ویژه DSHUSD و هزینه‌های واقعی بروکر، اندازهٔ سرمایه و محدودیت‌های واقعی پراپ، و تصمیم دربارهٔ این‌که آیا می‌خواهد نسخهٔ تعدیل‌شدهٔ این چهار مرحله (مثلاً بدون شرط هم‌پوشانی کامل FVG و جیب طلایی) یا تست فوروارد جداگانه ساخته شود.
