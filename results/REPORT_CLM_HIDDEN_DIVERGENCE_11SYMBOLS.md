# CLM Checklist (Structure -> Liquidity Sweep -> Hidden RSI Divergence -> Inside Bar / Engulfing -> TP) on 11 Symbols x 5 Entry Timeframes

**Historical backtest of the Instagram checklist `heis.edris`, 2026-12-27, made fully rule-based. 1-minute Dukascopy bid data, 2021-01-01..2025-12-30, 11 symbols, entry TFs 1m, 3m, 5m, 15m and 1h, both directions, same costs as the earlier studies.**

## 0. Scope and honesty statement

Every step of the reel is fixed as a numeric rule (section 1). The search tries the reasonable alternatives Arian asked for: 3 bias rules, 3 liquidity references, RSI 14/21, divergence window 16/32 bars, Inside Bar / Engulfing / either, confirmation on the entry TF or on 15m, expiry 6/12 bars, stop at sweep low / confirmation low, 6 take-profit rules and both / long-only / short-only. Nothing is hidden: all 55 cells and all fixed-base variant rows are in the CSV files.

**Headline.** 55 cells (11 symbols x 5 entry TFs) were evaluated, each with 120 candidate configs (19 fixed one-factor-at-a-time variants + a deterministic seeded random sample from the 11-dimension grid). Verdicts: **ROBUST 2, PROMISING 2, WEAK 11, FAIL_PROP_OOS 16, FAIL_IS 12, FAIL_PROP 12**. Two ROBUST cells exist (DAXEUR 5m and SPXUSD 5m) and both passed the gates honestly, but the strategy family as a whole shows **no broad edge**: the fixed-base matrix is strongly negative (74/1045 rows positive OOS, median OOS net -35.70%), the 55 selected configs lose money OOS after costs (sum -253.44% vs gross 24.99%), and pooled at 0.05% risk the non-failing cells make 12.50% in 5 years with Monte Carlo P12 0.995. The two ROBUST cells are the only part worth a forward test.

## 1. Strategy definition (objective rules)

All bars are full 24-hour UTC bars in UTC days (day boundary 00:00 UTC), non-crypto Monday-Friday, crypto all days. Signal on bar close, entry at the open of the next entry-TF bar after the confirmation candle closes. One position per symbol; an entry is skipped if the previous trade is still open; stop is checked before target inside a bar; every position is closed at the close of the last bar of the UTC day (same convention as the other reports, so no trade is held overnight).

| Step | Rule as implemented | Alternatives tested |
|---|---|---|
| 1 Market structure (bias) | Higher TF = entry TF x4: 1m/3m/5m -> 15m, 15m -> 1H, 1H -> 4H. Only the last COMPLETED higher-TF candle is used. `swing_structure`: last two confirmed swing highs and lows (swing length 8): HH & HL = long bias, LH & LL = short bias. `ema50`: close above / below EMA50. `bos_close`: close above last confirmed swing high / below last confirmed swing low. Inside the entry bar's own TF, trades are only taken in the bias direction. | `swing_structure`, `ema50`, `bos_close` |
| 2 Liquidity level | High/low of the previous COMPLETED candle of the reference TF: `prev_15m_hl` (previous 15m candle), `prev_4h_hl` (previous 4H candle), `prev_day_hl` (previous trading day). A candle that has not closed yet at the entry bar open is never used. | `prev_15m_hl`, `prev_4h_hl`, `prev_day_hl` |
| 3 Liquidity sweep | Sweep bar wicks beyond the level and closes back inside: long `low < level_low and close > level_low`, short `high > level_high and close < level_high`. The sweep extreme is that bar's low/high. | both directions (also tested long-only / short-only) |
| 3 Hidden RSI divergence | RSI (Wilder) on the entry TF, period 14 or 21. Long: sweep low is higher than the lowest low of the prior window [b - div_win, b - 3] AND RSI at the sweep bar is lower than RSI at that prior low bar (by > 0.5 RSI point). Short mirror: sweep high lower than prior highest high in the window and RSI higher. div_win = 16 or 32 entry-TF bars, gap 3 bars so the prior extreme is a separate swing. | RSI(14), RSI(21); div_win 16, 32 |
| 4 Entry trigger | After the sweep bar, scan the next 6 or 12 bars. Inside bar: `high <= prev high and low >= prev low`. Bullish engulfing: `close > open`, previous bar bearish, `close >= prev open`, `open <= prev close` (mirror for short). `either` = both accepted. Confirmation is checked on the entry TF bars (`entry_tf`) or on 15m bars (`15m`); for 15m confirmation the entry is at the first entry-TF bar open at/after the 15m confirmation close. The setup is cancelled if any bar in the scan closes beyond the sweep extreme. Entry is at the next bar open with half-spread. | inside_bar, engulfing, either; entry_tf, 15m; expiry 6, 12 bars |
| 5 Stop | `sweep_low` = sweep extreme -/+ 0.05 x ATR14 (ATR at sweep bar); `conf_low` = confirmation candle low/high -/+ 0.05 x ATR14. | sweep_low, conf_low |
| 5 Take profit | `RR3` = 3R fixed; `prev_15m_hl` = previous completed 15m candle high (long) / low (short) at the entry bar; `prev_swing_hl` = last confirmed swing high/low on the entry TF (swing length 8); `nearest_of_3` = nearest valid of RR3 / prev 15m / prev swing; `partial_1R_then_RR3` = 50% at 1R, stop to breakeven, rest at RR3; `partial_1R_then_nearest` = 50% at 1R, rest at nearest valid. A level target must be at least 0.5R from entry, otherwise it is ignored and RR3 is used. | 6 take-profit modes |

Costs (same as the earlier studies, from `scalp_engine.BY_SYMBOL`): half spread per side, **4.20 USD/lot round-trip commission on FX and metals** (EURUSD, XAUUSD, XAGUSD), zero commission on indices, oil and crypto, 0.015%/day swap; realised R clipped to +/-8R. Risk in the standard run is 1% of $10,000 equity per trade (`RISK_BUDGET = 100 USD`); the 0.05% numbers are recomputed from the per-trade R list (section 4.6).

## 2. Split, walk-forward, gates and 0.05% method

- **Split:** IS 2021-01-01..2024-06-30, locked holdout (OOS) 2024-07-01..2025-12-30 (trading days of each symbol: 1277 IS days, 548 calendar days OOS). Only IS data is used to pick the best config per cell.
- **Search per cell:** 19 fixed one-factor-at-a-time variants from the base config plus deterministic seeded random configs up to 120. Base config: `swing_structure` bias, `prev_15m_hl` liquidity, RSI14, div_win 32, `either` confirmation on the entry TF, expiry 12, `sweep_low` stop, 0.05 ATR buffer, `RR3`, both directions.
- **Best config per cell:** the IS-valid config (>= 30 IS trades, final equity > 0, prop limits pass: max DD < 12%, worst day < 5%, zero 5%-breach days) with the highest `score_prop = net% - 3*max(0, DD-8) - 3*max(0, worstday-4)`; if none is IS-valid, the best with >= 30 trades.
- **Walk-forward:** 4 anchored folds (train 2021-01..YYYY-MM, test 6 months: 2022H2, 2023H1, 2023H2, 2024H1). In each fold the best IS-valid config with >= 30 train trades is picked on train data only and applied to the next 6 months; a fold is positive if test net > 0.
- **Monte Carlo:** 1,000 bootstrap resamples of the OOS trade R sequence at 1% risk; P12 = share of resamples with max drawdown >= 12%. (The gate convention is 1% risk; at 0.05% risk the same R sequence cannot reach 12% drawdown.)
- **Neighbour stability:** every one-factor neighbour of the chosen config (16-18 configs: other bias, liquidity, RSI, window, confirmation, confirmation TF, expiry, stop, TP, direction); stable when >= 60% of neighbours are positive IS and >= 60% positive OOS, with positive OOS net.
- **Prop checks** (same as before): 5% daily loss from day-start equity, 12% total loss from initial balance on the day-end equity curve, AUM day-end; `prop_pass` = trades > 0, net > 0, max DD < 12%, worst day < 5%, zero breach days.
- **Gate labels:**
  - `ROBUST`: IS-valid AND IS net > 0 AND OOS net > 0 AND OOS trades >= 30 AND OOS prop pass AND walk-forward positive in >= 3 of 4 folds AND stable neighbours AND MC P12 <= 0.50.
  - `PROMISING`: the same OOS conditions AND (walk-forward >= 2 of 4 OR stable neighbours), but not ROBUST.
  - `WEAK`: IS-valid and OOS net > 0 with >= 30 OOS trades and OOS prop pass, but fails both the walk-forward and stability conditions.
  - `FAIL_PROP_OOS` = OOS prop fail; `FAIL_OOS` = OOS net <= 0 (fewer than 30 trades or negative); `FAIL_IS` = IS-valid config exists but IS net <= 0 or IS prop fail; `FAIL_PROP` = no IS-valid config with >= 30 trades (or none at all); `NO_VALID_CONFIG` = nothing valid.
- **0.05% risk method:** per-trade R is unchanged (stop logic, costs, and spread are proportional to position size and R is a per-unit-risk return). The 0.05% equity curve is rebuilt chronologically from the saved trade R list: `pnl = R x 0.0005 x live equity`, compounded from $10,000, keeping only trades that start at/after the previous exit in the pool (one position in the pool at a time, same rule as `router.simulate_single`). All figures at 1% are a footnote for comparison only.

## 3. Results: verdicts and searched cells

Verdict counts across the 55 cells: `FAIL_IS` 12, `FAIL_PROP` 12, `FAIL_PROP_OOS` 16, `PROMISING` 2, `ROBUST` 2, `WEAK` 11. Cells with >= 30 IS trades: 55/55; cells with IS-valid configs: 43/55.

Top 20 cells (ranked by verdict tier, then OOS net %; full 55 rows in `clm_cells.csv`):

| Symbol | TF | Verdict | IS net | IS tr | IS PF | OOS net | OOS tr | OOS PF | OOS DD | WF pos/4 | Stability | MC P12 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DAXEUR | 5m | ROBUST | 30.23% | 113 | 1.40148 | 13.22% | 40 | 1.51886 | 9.83% | 4/4 | 89% | 0.089 |
| SPXUSD | 5m | ROBUST | 14.94% | 113 | 1.255908 | 8.80% | 51 | 1.377487 | 9.21% | 3/4 | 61% | 0.042 |
| DAXEUR | 15m | PROMISING | 22.12% | 172 | 1.20729 | 17.84% | 70 | 1.357216 | 8.12% | 2/4 | 72% | 0.304 |
| NDXUSD | 3m | PROMISING | 4.88% | 69 | 1.159169 | 0.77% | 32 | 1.064356 | 3.41% | 2/4 | 50% | 0.014 |
| DAXEUR | 1m | WEAK | 2.38% | 73 | 1.067477 | 7.67% | 26 | 1.690105 | 4.09% | 3/4 | 78% | 0.006 |
| DJIUSD | 1m | WEAK | 8.93% | 34 | 1.835813 | 5.71% | 11 | 3.634758 | 1.10% | 1/4 | 78% | 0.0 |
| NDXUSD | 5m | WEAK | 11.39% | 46 | 1.311214 | 5.63% | 24 | 1.282418 | 7.86% | 1/4 | 28% | 0.197 |
| XAUUSD | 1m | WEAK | 0.00% | 30 | 1.000156 | 4.36% | 11 | 1.600324 | 4.38% | 0/4 | 44% | 0.0 |
| SPXUSD | 1h | WEAK | 4.67% | 31 | 1.340429 | 3.50% | 13 | 1.477447 | 3.29% | 2/4 | 44% | 0.009 |
| DJIUSD | 15m | WEAK | 10.07% | 86 | 1.166188 | 2.58% | 44 | 1.08942 | 6.91% | 1/4 | 44% | 0.262 |
| DSHUSD | 1m | WEAK | 36.41% | 77 | 1.77193 | 1.82% | 21 | 1.194096 | 2.68% | 3/4 | 44% | 0.005 |
| DAXEUR | 1h | WEAK | 14.76% | 41 | 1.782748 | 1.36% | 15 | 1.138607 | 4.62% | 2/4 | 33% | 0.016 |
| DSHUSD | 3m | WEAK | 14.95% | 33 | 1.767205 | 1.14% | 6 | 1.277618 | 3.00% | 1/4 | 50% | 0.0 |
| EURUSD | 15m | WEAK | 10.32% | 31 | 1.833902 | 1.09% | 13 | 1.164533 | 3.35% | 2/4 | 50% | 0.0 |
| BRNUSD | 15m | WEAK | 5.02% | 32 | 1.222778 | 0.75% | 11 | 1.098979 | 2.72% | 1/4 | 33% | 0.002 |
| DAXEUR | 3m | FAIL_PROP_OOS | 7.84% | 104 | 1.123596 | -0.41% | 39 | 0.985058 | 10.44% | 2/4 | 33% | 0.346 |
| NDXUSD | 1h | FAIL_PROP_OOS | 3.93% | 30 | 1.226322 | -0.45% | 4 | 0.650255 | 1.03% | 1/4 | 39% | 0.0 |
| SPXUSD | 3m | FAIL_PROP_OOS | 4.58% | 40 | 1.188172 | -0.57% | 19 | 0.952644 | 8.34% | 0/4 | 22% | 0.051 |
| EURUSD | 1m | FAIL_PROP_OOS | 6.33% | 33 | 1.35199 | -0.62% | 10 | 0.898811 | 3.09% | 0/4 | 22% | 0.001 |
| LTCUSD | 3m | FAIL_PROP_OOS | 15.13% | 129 | 1.165905 | -2.09% | 58 | 0.954218 | 16.56% | 2/4 | 22% | 0.57 |

Gate-passing cells (ROBUST / PROMISING) and their exact parameters:

| Symbol | TF | Verdict | Config |
|---|---|---|---|
| DAXEUR | 5m | ROBUST | ema50 / prev_15m_hl / RSI14 win16 / engulfing on 15m exp6 / sweep_low buf0.05 / RR3 / short_only |
| SPXUSD | 5m | ROBUST | bos_close / prev_15m_hl / RSI21 win16 / engulfing on 15m exp12 / sweep_low buf0.05 / prev_15m_hl / both |
| DAXEUR | 15m | PROMISING | ema50 / prev_15m_hl / RSI14 win16 / inside_bar on 15m exp12 / sweep_low buf0.05 / RR3 / long_only |
| NDXUSD | 3m | PROMISING | swing_structure / prev_15m_hl / RSI14 win32 / engulfing on 15m exp6 / sweep_low buf0.05 / partial_1R_then_nearest / long_only |

## 4. Fixed-base variant sensitivity (all 55 cells, identical base parameters otherwise)

Fixed-base matrix: 19 configs x 55 cells = 1045 rows. Totals: IS 553,410 trades, OOS 236,766 trades; IS net sum -65,315.94% (median -72.39%), OOS net sum -45,474.74% (median -35.70%); positive IS 31/1045, positive OOS 74/1045. The base parameters lose money heavily; this is the honest baseline before any per-cell IS search.

| Step | Alternative | Rows | IS tr | OOS tr | IS mean % | OOS mean % | OOS median % | IS/OOS pos rows | OOS PF med |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| bias | bos_close | 55 | 34137 | 14877 | -71.99% | -48.31% | -46.16% | 0/3 | 0.608935 |
| bias | ema50 | 55 | 75004 | 31672 | -83.87% | -63.17% | -75.51% | 0/3 | 0.593723 |
| bias | swing_structure | 935 | 444269 | 190217 | -60.69% | -42.08% | -33.91% | 31/68 | 0.556933 |
| liq | prev_15m_hl | 935 | 546608 | 233949 | -67.45% | -47.34% | -46.06% | 17/54 | 0.569461 |
| liq | prev_4h_hl | 55 | 5547 | 2305 | -31.65% | -17.40% | -11.71% | 5/5 | 0.538951 |
| liq | prev_day_hl | 55 | 1255 | 512 | -9.18% | -4.62% | -2.73% | 9/15 | 0.525724 |
| rsi | 14 | 990 | 522805 | 223647 | -62.23% | -43.35% | -35.43% | 31/72 | 0.566604 |
| rsi | 21 | 55 | 30605 | 13119 | -67.43% | -46.48% | -44.06% | 0/2 | 0.593534 |
| div_win | 16 | 55 | 23331 | 10045 | -65.04% | -43.25% | -48.95% | 2/3 | 0.540612 |
| div_win | 32 | 990 | 530079 | 226721 | -62.36% | -43.53% | -35.36% | 29/71 | 0.568737 |
| conf | either | 935 | 505523 | 216519 | -63.19% | -44.33% | -36.99% | 23/62 | 0.56119 |
| conf | engulfing | 55 | 16152 | 6636 | -44.21% | -23.89% | -11.10% | 7/9 | 0.660411 |
| conf | inside_bar | 55 | 31735 | 13611 | -69.08% | -49.26% | -54.14% | 1/3 | 0.57181 |
| conf_tf | 15m | 55 | 19620 | 8408 | -54.68% | -33.84% | -30.35% | 1/3 | 0.607071 |
| conf_tf | entry_tf | 990 | 533790 | 228358 | -62.94% | -44.05% | -36.56% | 30/71 | 0.563359 |
| expiry | 6 | 55 | 32296 | 13743 | -69.85% | -48.89% | -54.51% | 0/2 | 0.595107 |
| expiry | 12 | 990 | 521114 | 223023 | -62.10% | -43.22% | -35.43% | 31/72 | 0.563856 |
| stop | conf_low | 55 | 37936 | 16291 | -84.23% | -68.59% | -81.15% | 0/0 | 0.442758 |
| stop | sweep_low | 990 | 515474 | 220475 | -61.30% | -42.12% | -33.90% | 31/74 | 0.572909 |
| tp | RR3 | 770 | 376733 | 160783 | -58.99% | -40.47% | -30.95% | 31/65 | 0.57535 |
| tp | nearest_of_3 | 55 | 35560 | 15305 | -72.38% | -51.38% | -52.38% | 0/2 | 0.571672 |
| tp | partial_1R_then_RR3 | 55 | 35582 | 15309 | -73.87% | -54.02% | -59.84% | 0/1 | 0.471491 |
| tp | partial_1R_then_nearest | 55 | 35788 | 15419 | -73.54% | -53.88% | -61.26% | 0/1 | 0.484656 |
| tp | prev_15m_hl | 55 | 34944 | 14995 | -70.11% | -49.96% | -49.87% | 0/2 | 0.579565 |
| tp | prev_swing_hl | 55 | 34803 | 14955 | -71.78% | -51.00% | -53.01% | 0/3 | 0.599318 |
| dir | both | 935 | 518843 | 221981 | -63.72% | -44.55% | -36.99% | 25/60 | 0.564151 |
| dir | long_only | 55 | 19157 | 8503 | -57.65% | -41.38% | -38.67% | 2/3 | 0.489121 |
| dir | short_only | 55 | 15410 | 6282 | -46.72% | -28.12% | -15.06% | 4/11 | 0.635398 |

Reading of the step table (fixed other parameters = base):

- **Bias:** all three bias rules lose on aggregate; `swing_structure` is the least bad (OOS median -33.9% vs -46.2% `bos_close` and -75.5% `ema50`).
- **Liquidity:** `prev_day_hl` is the least bad (OOS median -2.7%), then `prev_4h_hl` (-11.7%), then `prev_15m_hl` (-46.1%). Note that `prev_15m_hl` is what the gate-passing cells selected after the IS search, so the aggregate and the searched cells disagree; the base with `prev_15m_hl` had very many trades and loses on costs.
- **RSI / window:** RSI14 and window 32 are the base; RSI21 and window 16 are not better in the aggregate (medians -44.1% and -49.0%).
- **Confirmation:** engulfing is far less bad than inside bar (OOS median -11.1% vs -54.1%); either is in between (-37.0%). Confirmation on 15m is less bad than on the entry TF (-30.4% vs -36.6%).
- **Expiry / stop:** 12 bars and sweep-low stop are better than 6 bars and confirmation-low stop (conf_low OOS median -81.2%, PF 0.44).
- **Take profit (which exit is least bad):** `RR3` (OOS median -30.9%, PF 0.575, 65/770 OOS positive) is the least bad; then `prev_15m_hl` (-49.9%), `prev_swing_hl` (-53.0%), `nearest_of_3` (-51.4%), `partial_1R_then_RR3` (-59.8%), `partial_1R_then_nearest` (-61.3%). No exit rule makes the base positive on aggregate.
- **Direction:** short-only is less bad than long-only and both at the fixed base (medians -15.1% vs -38.7% vs -37.0%).

Entry timeframe summary (searched cells, all 11 symbols each):

| TF | Cells | IS tr | OOS tr | IS mean % | OOS mean % | OOS median % | IS/OOS pos cells | OOS PF med | OOS prop pass | Best OOS cell |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 15m | 11 | 671 | 271 | 6.78% | -2.65% | -5.20% | 8/4 | 0.62393 | 4 | DAXEUR 15m (17.84%) |
| 1h | 11 | 524 | 194 | 5.13% | -6.02% | -6.42% | 7/2 | 0.500928 | 2 | SPXUSD 1h (3.50%) |
| 1m | 11 | 576 | 202 | 5.87% | -2.73% | -0.62% | 8/5 | 0.898811 | 5 | DAXEUR 1m (7.67%) |
| 3m | 11 | 636 | 285 | -1.02% | -5.71% | -6.86% | 5/2 | 0.67545 | 2 | DSHUSD 3m (1.14%) |
| 5m | 11 | 1125 | 500 | 52.39% | -5.94% | -4.33% | 5/4 | 0.803914 | 4 | DAXEUR 5m (13.22%) |

All five timeframes are negative on average OOS. 1h and 3m are the worst; 1m and 15m lose least; 5m has the two ROBUST cells. The 1h timeframe (added because Arian asked if it is useful) has the weakest aggregate.

### 4.1 Walk-forward folds of the four gate-passing cells

| Symbol | TF | Fold | Test start | Test end | Test net % | Test tr | Test PF | Positive |
|---|---|---:|---|---|---:|---:|---:|---|
| DAXEUR | 15m | 1 | 2022-07-01 | 2022-12-31 | -5.90% | 12 | 0.512863 | no |
| DAXEUR | 15m | 2 | 2023-01-01 | 2023-06-30 | -2.70% | 4 | 0.143989 | no |
| DAXEUR | 15m | 3 | 2023-07-01 | 2023-12-31 | 3.13% | 4 | 15.47865 | yes |
| DAXEUR | 15m | 4 | 2024-01-01 | 2024-06-30 | 0.26% | 4 | 1.259397 | yes |
| DAXEUR | 5m | 1 | 2022-07-01 | 2022-12-31 | 6.59% | 21 | 1.499197 | yes |
| DAXEUR | 5m | 2 | 2023-01-01 | 2023-06-30 | 4.25% | 17 | 1.390128 | yes |
| DAXEUR | 5m | 3 | 2023-07-01 | 2023-12-31 | 3.13% | 18 | 1.296134 | yes |
| DAXEUR | 5m | 4 | 2024-01-01 | 2024-06-30 | 4.20% | 10 | 1.994604 | yes |
| NDXUSD | 3m | 1 | 2022-07-01 | 2022-12-31 | -0.80% | 4 | 0.635121 | no |
| NDXUSD | 3m | 2 | 2023-01-01 | 2023-06-30 | -5.17% | 33 | 0.776238 | no |
| NDXUSD | 3m | 3 | 2023-07-01 | 2023-12-31 | 0.23% | 12 | 1.041098 | yes |
| NDXUSD | 3m | 4 | 2024-01-01 | 2024-06-30 | 0.34% | 10 | 1.075308 | yes |
| SPXUSD | 5m | 1 | 2022-07-01 | 2022-12-31 | 5.77% | 17 | 1.66327 | yes |
| SPXUSD | 5m | 2 | 2023-01-01 | 2023-06-30 | 2.01% | 18 | 1.26289 | yes |
| SPXUSD | 5m | 3 | 2023-07-01 | 2023-12-31 | 2.83% | 13 | 1.513489 | yes |
| SPXUSD | 5m | 4 | 2024-01-01 | 2024-06-30 | -1.98% | 14 | 0.695006 | no |

Both ROBUST cells pass mostly on OOS strength and neighbour stability: DAXEUR 5m is positive in 4/4 folds (aggregate 19.40%), SPXUSD 5m in 3/4 (8.75%). DAXEUR 15m is PROMISING only on stability because its folds are weaker (aggregate -5.33%); NDXUSD 3m is PROMISING but flagged unstable.

### 4.2 Cost check: does the edge survive costs?

Each cell's selected config was re-run with normal costs and with zero costs (spread = 0, commission = 0; swap is already negligible because trades close the same UTC day). Across the 55 selected configs: gross IS sum 2,235.17%, gross OOS sum 24.99%; after costs IS sum 760.60%, OOS sum -253.44%. Positive OOS cells: 27/55 gross, 17/55 after costs. **So the selected configs have almost no gross OOS edge (+25.0% summed across 55 cells) and costs turn it negative.** Even the two ROBUST cells lose about a third of their edge to costs (table below), because DAXEUR, SPXUSD and NDXUSD have wide spreads relative to a 5m sweep stop.

| Symbol | TF | Verdict | IS net % | IS tr | IS PF | IS DD % | WF | Stability | MC P12 | OOS net % | OOS tr | OOS PF | OOS DD % | OOS gross % |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DAXEUR | 5m | ROBUST | 30.23% | 113 | 1.40148 | 7.52% | 4/4 | 89% | 0.089 | 13.22% | 40 | 1.51886 | 9.83% | 20.13% |
| SPXUSD | 5m | ROBUST | 14.94% | 113 | 1.255908 | 10.34% | 3/4 | 61% | 0.042 | 8.80% | 51 | 1.377487 | 9.21% | 13.73% |
| DAXEUR | 15m | PROMISING | 22.12% | 172 | 1.20729 | 11.17% | 2/4 | 72% | 0.304 | 17.84% | 70 | 1.357216 | 8.12% | 24.35% |
| NDXUSD | 3m | PROMISING | 4.88% | 69 | 1.159169 | 8.23% | 2/4 | 50% | 0.014 | 0.77% | 32 | 1.064356 | 3.41% | 2.59% |

Prop checks for the four gate-passing cells at 1% risk (from `clm_cells.csv`): all four pass IS and OOS prop limits (max DD < 12%, worst day < 5%, no 5% breach day). Worst OOS drawdown is 9.83% (DAXEUR 5m) and worst OOS month is -5.71%. At 0.05% risk the same curves scale to about 1/20 of these drawdowns.

### 4.3 Pooled and best-cell results at 0.05% risk (and 1% footnote)

The pool is one chronological trade list per scope (all trades of the cells in that scope, skipping trades that start before the previous exit in the pool). `MC P12` is the gate-convention Monte Carlo at 1% risk per trade on the pooled OOS R list (it does not change with risk scaling).

| Scope | Risk | Trades | Net % | PF | Win rate | Max DD | Worst day | MC P12 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| All 55 cells (selected configs) | 0.05% | 3374 | -1.20% | 0.989781 | 42.26% | 12.55% | 0.60% | 1.0 |
| All 55 cells (selected configs) | 1% | 3374 | -50.17% | 0.990442 | 42.26% | 93.91% | 11.58% | 1.0 |
| WEAK + PROMISING + ROBUST cells | 0.05% | 1194 | 12.50% | 1.36123 | 48.41% | 0.88% | 0.24% | 0.995 |
| WEAK + PROMISING + ROBUST cells | 1% | 1194 | 812.99% | 1.380554 | 48.41% | 16.48% | 4.75% | 0.995 |
| ROBUST + PROMISING cells | 0.05% | 620 | 5.31% | 1.301484 | 46.29% | 1.05% | 0.18% | 0.964 |
| ROBUST + PROMISING cells | 1% | 620 | 162.41% | 1.316999 | 46.29% | 19.17% | 3.65% | 0.964 |
| ROBUST cells only | 0.05% | 312 | 3.24% | 1.387624 | 46.15% | 0.70% | 0.12% | 0.672 |
| ROBUST cells only | 1% | 312 | 82.80% | 1.377455 | 46.15% | 13.25% | 2.32% | 0.672 |

At Arian's actual risk of 0.05%: all 55 cells together lose 1.20% in 5 years; the non-failing cells (WEAK+ROBUST+PROMISING) make 12.50% with max DD 0.88% and worst day 0.24%; ROBUST+PROMISING together make 5.31% (DD 1.05%); the two ROBUST cells alone make 3.24% in 5 years. Even the best cell alone (DAXEUR 5m, OOS 13.22% at 1% risk) is about +0.66% over 18 months at 0.05% risk. This is far below any SGB stage target (8%/10% and 4%/5%) and far below the 5% daily / 12% total limits being reached at all.

## 5. Verdict

- **Does the CLM checklist show an edge?** As a strategy family, **no broad edge**. The fixed-base matrix is negative on every step alternative; the 55 IS-searched configs are near zero before costs (OOS gross sum 24.99%) and negative after costs (OOS sum -253.44%); pooled at 0.05% risk the non-failing cells make 12.50% over 5 years with MC P12 0.995. 6,600 configs were tried, so 2 ROBUST cells is about what data-mining luck can produce.
- **What survives:** one narrow pattern — `prev_15m_hl` liquidity sweep + hidden RSI divergence + **Engulfing confirmation on 15m** + sweep-low stop + RR3 / prev-15m TP. Both ROBUST cells (DAXEUR 5m and SPXUSD 5m) share it, and the fixed-base table agrees that engulfing and 15m confirmation are the least bad confirmation options. It is **not** a validated edge yet; it is the only candidate worth a forward test.
- **Does the edge survive costs?** For the family, no. For the two ROBUST cells, costs take about a third of the return but they remain positive after costs (gross OOS 20.13% vs 13.22% DAXEUR 5m; 13.73% vs 8.80% SPXUSD 5m).
- **Practical view for Arian:** at 0.05% risk the expected profit is too small to matter for an SGB account. Do not raise risk to 1% on the basis of these cells: the OOS max drawdown is already 8-10% at 1% risk, above the 8% comfort zone and close to the 12% total limit. If the checklist is wanted, forward-test only the 2 ROBUST cells on demo for 2-3 months with the exact configs in section 3 and the 0.05% risk.

## 6. Files

- `results/clm_hidden_divergence/clm_cells.csv` — all 55 cells: verdict, best config, IS/OOS metrics, WF, stability, MC, flags, best/worst month.
- `clm_top_cells.csv` — top 20 cells. `clm_fixed_matrix.csv` — 1,045 fixed-base variant rows. `clm_step_summary.csv` — step sensitivity. `clm_tf_summary.csv` — entry TF summary.
- `clm_walkforward_folds.csv`, `clm_stability_neighbors.csv` — folds and neighbour rows of the chosen configs.
- `clm_cost_check.csv` — normal-cost vs zero-cost run of every selected config.
- `clm_pooled.csv` — pooled 0.05% and 1% risk tables.
- Code: `python/clm_hidden_divergence/{engine,run_study,cost_check,make_report}.py`; per-cell state in `results/clm_hidden_divergence/_state/`.

## 7. خلاصهٔ فارسی

این گزارش چک‌لیست CLM اینستاگرام (ساختار بازار، نقدینگی کندل قبل، شکار نقدینگی با واگرایی مخفی RSI، تأیید Inside Bar یا Engulfing، و حد سود) را روی ۱۱ نماد، دادهٔ یک‌دقیقه‌ای ۵ ساله (۲۰۲۱ تا ۲۰۲۵) و پنج تایم‌فریم ورود (۱، ۳، ۵، ۱۵ دقیقه و ۱ ساعته) تست کرده است. همهٔ قدم‌ها با پارامتر عددی مشخص شده‌اند و گزینه‌های جایگزین هر قدم تست شد.

- **نتیجهٔ کلی:** از ۵۵ سلول، ۲ سلول ROBUST (DAXEUR ۵m و SPXUSD ۵m)، ۲ سلول PROMISING (DAXEUR ۱۵m و NDXUSD ۳m)، ۱۱ سلول WEAK و بقیه ناموفق بودند. ولی این راهبرد به‌طور کلی لبهٔ قابل‌اتکا ندارد.
- **ماتریس پایه (ثابت):** در ۱۰۴۵ ردیف، جمع بازده OOS برابر -۴۵,۴۷۴٫۷۴% و میانهٔ آن -۳۵٫۷۰% است؛ فقط ۷۴ ردیف از ۱۰۴۵ در OOS مثبت شد.
- **هزینه‌ها:** جمع بازده OOS کانفیگ‌های انتخابی بدون هزینه ۲۴٫۹۹% بود و با هزینه -۲۵۳٫۴۴% شد؛ یعنی لبهٔ خام تقریباً صفر است و هزینه آن را منفی می‌کند.
- **کم‌بدترین خروج:** از بین شش حالت حد سود، RR ثابت ۱:۳ کم‌بدترین بود (میانهٔ OOS منفی ۳۰٫۹٪ در برابر منفی ۴۹٫۹٪ کندل ۱۵ دقیقه، منفی ۵۳٫۰٪ سوئینگ قبلی، منفی ۵۱٫۴٪ نزدیک‌ترین و حدود منفی ۶۰٪ برای خروج پله‌ای در ۱R). تأیید Engulfing روی ۱۵ دقیقه و استاپ زیر کف شکار، کم‌بدترین ترکیب بود.
- **ریسک ۰٫۰۵٪ (ریسک واقعی آریان):** همهٔ ۵۵ سلول با هم -۱٫۲۰% در ۵ سال می‌دهند. سلول‌های غیرناموفق ۱۲٫۵۰% با حداکثر افت ۰٫۸۸% و بدترین روز ۰٫۲۴%؛ سلول‌های ROBUST و PROMISING با هم ۵٫۳۱%؛ دو سلول ROBUST به‌تنهایی ۳٫۲۴%. این عددها به هدف‌های مرحله‌ای SGB (۸٪ و ۱۰٪ و ۴٪ و ۵٪) نمی‌رسند و سود آن‌ها برای حساب واقعی ناچیز است.
- **پیشنهاد:** فقط دو سلول ROBUST را با همان پارامترهای بخش ۳ و با ریسک ۰٫۰۵٪ به‌صورت فوروارد تست کنید؛ ریسک را به ۱٪ بالا نبرید، چون حداکثر افت OOS در ریسک ۱٪ حدود ۹٫۸۳% است.
