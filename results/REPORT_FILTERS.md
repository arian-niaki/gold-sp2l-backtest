# Fibo Pullback — Filters, R:R Models and Weekly Auto-Optimization

**Period:** 2021-01-01 to 2025-12-30 · 5-minute Dukascopy bid data · 11 symbols  
**In-sample (IS):** 2021-01-01 to 2024-06-30 · **Holdout:** 2024-07-01 to 2025-12-31  
**Costs and engine:** same as the first report — half spread on entry and exit, $4.20/lot round turn on EURUSD/XAUUSD/XAGUSD, 0.015% notional swap per calendar day, crypto 1:10 cap and no weekend bars.  
**Account:** one independent $10,000 account per symbol and case, 1% risk from entry 1 to the -0.87 stop.  
**Selection:** every filter, R:R case, combination and weekly pool was ranked on **in-sample data only**. The holdout is reported next to it and was not used to pick a case.

## Verdict

- **No filter, R:R case or combination makes the strategy profitable across the 11 symbols.** 312 distinct configurations on 11 symbols (3,454 full backtest rows), plus 1,078 weekly candidate runs.
- **Exit model and lot ratio were a large part of the problem.** A fixed 1R–3R target with a 1:1 lot ratio roughly halves the pooled loss in R terms versus the original simple-0 target at 1:2 (V2: -518R vs -1,138R in-sample). The -0.414 all-units target is the worst. Even the best R:R model is still negative in aggregate.
- **Filters did not add a broad edge.** Every single filter is negative in aggregate on both bases. The least-small positive single filter is LTCUSD V2 with `ny_open_only`: 118 trades, IS +4.76%, holdout +2.18%, PF 1.21.
- **Weekly refit does not create a general edge.** Pool averages: plain fib rolling net -193.2% vs fallback -145.7%; best-filtered steering -120.9% vs a single IS-picked candidate at -19.6%; R:R pool -286.8% vs fallback -145.7%. Only NDXUSD (R:R pool) is positive in both periods.
- **13 symbol-config pairs are positive in both IS and holdout with at least 50 IS and 25 holdout trades** (162 of 3,454 rows are positive in both, including small samples). Standouts: DJIUSD V2 fixed_3R close (1:1, 1:2, 1:3; 518 trades, PF 1.05–1.08), SPXUSD V4 `ny_open_only + divergence` fixed_3R hard 1:1 (112 trades, PF 1.50), DAXEUR V4 `reaction_candle` fixed_1.5R hard 1:1 (355 trades, PF 1.08). These are isolated symbol cases found among hundreds of alternatives: hypotheses for forward testing, not a proven edge.
- **Overfitting warning:** with 312 alternatives, 162 both-positive rows is not evidence of a broad edge. Many positives have 2–20 holdout trades; trade counts are shown in every table.

## 1. Method and look-ahead control

- Entries and levels are unchanged: 12-bar fractal pivots, minimum swing 2 × ATR(14), at least 38.2% retracement, entry 1 at -0.272, entry 2 at -0.618, cancel 0.786, stop -0.87, targets 0 / -0.414. V2 and V4 are the bases (least-bad cases of the first run: V2 -58.84% on DJIUSD; V4 highest PF 0.69).
- **Filter timing:** entry 1 is a resting order and fills intrabar at -0.272 on the trigger candle. All close-based features (EMA, RSI, MACD, ADX, ATR, ATR percentile, FVG) are read from the **previous completed candle**, and retracement depth excludes the trigger candle. An earlier draft used the trigger candle close and showed a false positive; that look-ahead was removed before the results below.
- **`skip_impulse_through`** needs the trigger candle close, so it is only executable with a bar-close entry, not a resting limit. It is kept for completeness; it does not help.
- **Exit models:** `simple_0` (target 0 if entry 1 only, -0.414 after entry 2), `simple_414` (all units at -0.414), `fixed_1R`/`fixed_1_5R`/`fixed_2R`/`fixed_3R` (single target at entry-1 fill ± k × entry-1-to-stop distance), `dual` (50% at -0.414, 50% at -0.272, moved stop at -0.618 close).
- **Stop models:** `close` (exit at candle close beyond -0.87) and `hard` (limit at -0.87 intrabar; gap fills at open). With `hard`, if stop and target are both in the same candle, the stop is assumed first (conservative).
- **Lot ratios:** entry 2 size = 1, 2 or 3 × entry 1 size. No target on the entry-1 candle or on the entry-2 fill candle.
- **Weekly accounting:** additive fixed risk (1R = $100 on $10,000, so net % = sum of R). The full-simulation tables use the original compounding engine.

## 2. Filter menu

| # | Filter ID | Group | Definition |
|---:|---|---|---|
| 1 | `trend_ema200_m15` | HTF trend | Close aligned with EMA200 on M15 (above for long, below for short) |
| 2 | `trend_ema50_m15` | HTF trend | Close aligned with EMA50 on M15 |
| 3 | `trend_ema200_h1` | HTF trend | Close aligned with EMA200 on H1 |
| 4 | `trend_ema50_h1` | HTF trend | Close aligned with EMA50 on H1 |
| 5 | `rsi_side` | Momentum | RSI(14) above 50 for long, below 50 for short |
| 6 | `rsi_turn` | Momentum | RSI(14) rising for long, falling for short vs previous bar |
| 7 | `macd_hist` | Momentum | MACD(12,26,9) histogram positive for long, negative for short |
| 8 | `adx_ge20` | Momentum | ADX(14) at least 20 |
| 9 | `adx_ge25` | Momentum | ADX(14) at least 25 |
| 10 | `atr_band_25_90` | Volatility | ATR(14) percentile in [25, 90] of trailing 30 days |
| 11 | `swing_ge3atr` | Volatility | Swing leg at least 3 x ATR(14) |
| 12 | `swing_ge4atr` | Volatility | Swing leg at least 4 x ATR(14) |
| 13 | `london_only` | Time (UTC) | Entry between 07:00 and 16:00 UTC |
| 14 | `ny_open_only` | Time (UTC) | Entry between 13:30 and 17:00 UTC |
| 15 | `skip_asia` | Time (UTC) | No entry between 00:00 and 07:00 UTC |
| 16 | `avoid_session_edges` | Time (UTC) | Skip first 15 min after 07:00/13:30 and last 15 min before 21:00 UTC |
| 17 | `skip_monday` | Time (UTC) | No entry on Monday |
| 18 | `skip_friday` | Time (UTC) | No entry on Friday |
| 19 | `retrace_ge50` | Level quality | Retracement before entry at least 50% of the swing |
| 20 | `retrace_ge618` | Level quality | Retracement before entry at least 61.8% of the swing |
| 21 | `bars_since_swing_le288` | Level quality | Entry within 288 bars (1 day) of the swing pivot |
| 22 | `bars_since_swing_le576` | Level quality | Entry within 576 bars (2 days) of the swing pivot |
| 23 | `reaction_candle` | Level quality | Reaction candle at the retracement bar (closes against the pullback with a wick) |
| 24 | `divergence` | Divergence | RSI(14) regular pivot divergence at the swing |
| 25 | `skip_impulse_through` | Price action | Bar-close veto: skip if the trigger bar is a strong impulse (>=1.2 ATR, body >=60%) closing through entry 1 |
| 26 | `require_fvg` | Price action | Fair value gap / imbalance in trade direction in the last 8 bars |

## 3. Single filter results

Pooled across 11 symbols (avg net % per $10,000 account; R sums are the better comparison because losses near -100% hit the floor). `+IS` = symbols positive in-sample; `both` = positive in both periods.

### V2 single filters (divergence, simple target, overlap)

| Filter | Group | IS avg % | Holdout avg % | IS sum R | Holdout sum R | +IS/11 | Both | Trades |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `trend_ema50_m15` | HTF trend | -2.8 | -1.0 | -31 | -11 | 5 | 3 | 98 |
| `rsi_side` | Momentum | -6.1 | -5.6 | -71 | -63 | 0 | 0 | 188 |
| `reaction_candle` | Level quality | -14.7 | -6.3 | -173 | -71 | 0 | 0 | 618 |
| `trend_ema200_m15` | HTF trend | -16.0 | -7.0 | -191 | -79 | 0 | 0 | 828 |
| `trend_ema50_h1` | HTF trend | -16.2 | -7.1 | -196 | -80 | 0 | 0 | 823 |
| `rsi_turn` | Momentum | -15.9 | -8.5 | -200 | -99 | 2 | 0 | 965 |
| `ny_open_only` | Time (UTC) | -17.7 | -5.1 | -217 | -57 | 1 | 1 | 1,048 |
| `macd_hist` | Momentum | -20.9 | -12.3 | -251 | -144 | 0 | 0 | 855 |
| `trend_ema200_h1` | HTF trend | -24.8 | -10.0 | -314 | -115 | 0 | 0 | 1,727 |
| `require_fvg` | Price action | -26.5 | -14.1 | -348 | -168 | 0 | 0 | 1,471 |
| `skip_impulse_through` | Price action | -25.5 | -10.6 | -349 | -119 | 0 | 0 | 3,570 |
| `adx_ge25` | Momentum | -28.6 | -6.5 | -378 | -73 | 0 | 0 | 2,277 |
| `retrace_ge618` | Level quality | -41.3 | -17.6 | -599 | -211 | 0 | 0 | 2,513 |
| `london_only` | Time (UTC) | -42.4 | -20.8 | -610 | -255 | 0 | 0 | 2,897 |
| `adx_ge20` | Momentum | -43.4 | -17.0 | -647 | -205 | 0 | 0 | 3,560 |
| `skip_asia` | Time (UTC) | -50.7 | -25.1 | -776 | -319 | 0 | 0 | 4,021 |
| `atr_band_25_90` | Volatility | -49.8 | -27.4 | -801 | -352 | 0 | 0 | 4,190 |
| `skip_monday` | Time (UTC) | -49.9 | -24.1 | -805 | -305 | 0 | 0 | 4,469 |
| `retrace_ge50` | Level quality | -52.8 | -27.7 | -876 | -356 | 0 | 0 | 4,215 |
| `skip_friday` | Time (UTC) | -56.8 | -26.8 | -944 | -338 | 0 | 0 | 4,484 |
| `swing_ge4atr` | Volatility | -58.4 | -32.6 | -1007 | -436 | 0 | 0 | 5,323 |
| `avoid_session_edges` | Time (UTC) | -57.9 | -30.5 | -1017 | -406 | 0 | 0 | 5,186 |
| `swing_ge3atr` | Volatility | -61.9 | -34.5 | -1106 | -465 | 0 | 0 | 5,578 |
| `bars_since_swing_le288` | Level quality | -61.9 | -33.8 | -1107 | -455 | 0 | 0 | 5,354 |
| `bars_since_swing_le576` | Level quality | -62.8 | -34.1 | -1133 | -460 | 0 | 0 | 5,569 |
| `none` | baseline | -63.1 | -34.4 | -1138 | -465 | 0 | 0 | 5,622 |
| `divergence` | Divergence | -63.1 | -34.4 | -1138 | -465 | 0 | 0 | 5,622 |

### V4 single filters (no divergence, dual target, block)

| Filter | Group | IS avg % | Holdout avg % | IS sum R | Holdout sum R | +IS/11 | Both | Trades |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `ny_open_only` | Time (UTC) | -56.7 | -25.1 | -970 | -317 | 0 | 0 | 5,140 |
| `divergence` | Divergence | -60.1 | -32.4 | -1050 | -428 | 0 | 0 | 5,195 |
| `rsi_side` | Momentum | -48.2 | -31.4 | -1070 | -421 | 1 | 0 | 1,286 |
| `reaction_candle` | Level quality | -61.1 | -27.3 | -1136 | -354 | 0 | 0 | 3,923 |
| `trend_ema50_m15` | HTF trend | -75.1 | -44.4 | -1789 | -661 | 0 | 0 | 4,499 |
| `macd_hist` | Momentum | -70.6 | -38.6 | -1828 | -533 | 0 | 0 | 4,546 |
| `rsi_turn` | Momentum | -76.9 | -42.4 | -2035 | -632 | 0 | 0 | 5,854 |
| `skip_impulse_through` | Price action | -74.2 | -46.5 | -2240 | -725 | 0 | 0 | 20,521 |
| `adx_ge25` | Momentum | -78.0 | -43.8 | -2399 | -629 | 0 | 0 | 11,231 |
| `require_fvg` | Price action | -83.9 | -49.5 | -2672 | -765 | 0 | 0 | 8,617 |
| `trend_ema50_h1` | HTF trend | -87.6 | -57.7 | -2754 | -943 | 0 | 0 | 9,933 |
| `trend_ema200_m15` | HTF trend | -87.8 | -57.9 | -2767 | -950 | 0 | 0 | 9,941 |
| `london_only` | Time (UTC) | -90.4 | -56.8 | -2826 | -950 | 0 | 0 | 14,241 |
| `trend_ema200_h1` | HTF trend | -91.0 | -61.0 | -3287 | -1062 | 0 | 0 | 12,890 |
| `adx_ge20` | Momentum | -92.0 | -62.2 | -3778 | -1073 | 0 | 0 | 17,660 |
| `retrace_ge618` | Level quality | -95.5 | -74.3 | -4134 | -1538 | 0 | 0 | 15,100 |
| `atr_band_25_90` | Volatility | -95.7 | -74.8 | -4153 | -1560 | 0 | 0 | 21,130 |
| `skip_asia` | Time (UTC) | -95.6 | -72.9 | -4595 | -1504 | 0 | 0 | 20,588 |
| `swing_ge4atr` | Volatility | -98.2 | -80.6 | -5508 | -1833 | 0 | 0 | 25,840 |
| `skip_monday` | Time (UTC) | -98.2 | -77.7 | -5633 | -1741 | 0 | 0 | 24,011 |
| `skip_friday` | Time (UTC) | -98.4 | -78.0 | -5713 | -1775 | 0 | 0 | 23,922 |
| `retrace_ge50` | Level quality | -98.3 | -83.1 | -5918 | -2039 | 0 | 0 | 23,591 |
| `avoid_session_edges` | Time (UTC) | -99.0 | -85.4 | -6680 | -2227 | 0 | 0 | 27,710 |
| `swing_ge3atr` | Volatility | -99.1 | -86.1 | -6807 | -2272 | 0 | 0 | 28,756 |
| `none` | baseline | -99.3 | -86.9 | -7248 | -2364 | 0 | 0 | 29,505 |
| `bars_since_swing_le576` | Level quality | -99.3 | -87.8 | -7368 | -2470 | 0 | 0 | 29,748 |
| `bars_since_swing_le288` | Level quality | -99.3 | -87.4 | -7432 | -2461 | 0 | 0 | 29,214 |

**Per-symbol baseline vs best single filter (chosen on IS, ≥30 IS trades):**

| Symbol | Base | Baseline IS % | Baseline OOS % | Best single filter | Its IS % | Its OOS % | IS/OOS trades |
|---|---|---:|---:|---|---:|---:|---:|
| NDXUSD | V2 | -49.8% | -56.2% | `rsi_turn` | +8.8% | -5.5% | 69/33 |
| DJIUSD | V2 | -45.9% | -23.9% | `rsi_turn` | +8.1% | -7.0% | 64/22 |
| ETHUSD | V2 | -82.0% | -56.5% | `rsi_turn` | -15.7% | -28.3% | 44/36 |
| BRNUSD | V2 | -60.6% | -20.9% | `trend_ema200_m15` | -6.2% | -4.8% | 42/28 |
| XAUUSD | V2 | -58.6% | -26.1% | `reaction_candle` | -3.6% | -3.9% | 42/19 |
| SPXUSD | V2 | -64.8% | -35.8% | `ny_open_only` | -6.5% | -9.1% | 77/47 |
| DAXEUR | V2 | -57.6% | -21.6% | `rsi_turn` | -5.0% | -3.1% | 71/33 |
| XAGUSD | V2 | -83.9% | -38.9% | `reaction_candle` | -17.9% | -12.3% | 50/21 |
| DSHUSD | V2 | -51.6% | -30.5% | `adx_ge25` | -3.4% | -5.3% | 71/77 |
| LTCUSD | V2 | -57.6% | -28.6% | `ny_open_only` | +4.8% | +2.2% | 78/40 |
| EURUSD | V2 | -81.8% | -39.0% | `trend_ema200_m15` | -16.3% | -12.0% | 50/24 |
| NDXUSD | V4 | -99.3% | -79.3% | `reaction_candle` | -39.3% | -30.3% | 253/126 |
| DJIUSD | V4 | -97.2% | -95.9% | `skip_impulse_through` | -32.0% | -32.4% | 1223/554 |
| ETHUSD | V4 | -100.0% | -91.5% | `rsi_side` | -57.5% | -31.9% | 69/29 |
| BRNUSD | V4 | -99.3% | -95.7% | `rsi_side` | -22.9% | -32.1% | 53/23 |
| XAUUSD | V4 | -99.5% | -78.5% | `rsi_side` | -42.9% | -2.3% | 61/30 |
| SPXUSD | V4 | -99.6% | -86.2% | `rsi_side` | -52.5% | -56.0% | 71/24 |
| DAXEUR | V4 | -97.5% | -74.7% | `rsi_side` | +10.0% | -21.8% | 71/42 |
| XAGUSD | V4 | -100.0% | -95.1% | `ny_open_only` | -61.7% | -31.4% | 234/113 |
| DSHUSD | V4 | -100.0% | -91.6% | `skip_impulse_through` | -27.7% | -44.5% | 818/563 |
| LTCUSD | V4 | -99.9% | -72.0% | `reaction_candle` | -47.3% | +7.0% | 205/85 |
| EURUSD | V4 | -99.9% | -95.4% | `rsi_side` | -28.3% | -25.4% | 62/31 |

## 4. R:R variants

**Pooled by exit model (all stops and ratios):**

| Base | Exit model | IS avg % | Holdout avg % | IS sum R | Holdout sum R | +IS/11 | Both | Trades IS |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| V2 | `fixed_2R` | -52.1 | -39.6 | -5431 | -2971 | 9 | 0 | 22,920 |
| V2 | `fixed_1_5R` | -48.8 | -32.6 | -5519 | -2500 | 9 | 0 | 22,920 |
| V2 | `fixed_1R` | -56.1 | -38.2 | -6038 | -3152 | 6 | 0 | 22,920 |
| V2 | `fixed_3R` | -46.8 | -33.5 | -6173 | -2750 | 9 | 3 | 22,920 |
| V2 | `simple_0` | -62.2 | -33.1 | -6816 | -2695 | 0 | 0 | 22,920 |
| V2 | `dual` | -63.4 | -34.0 | -6981 | -2782 | 0 | 0 | 22,920 |
| V2 | `simple_414` | -78.8 | -49.7 | -10540 | -4551 | 0 | 0 | 22,920 |
| V4 | `fixed_3R` | -88.4 | -40.6 | -25691 | -4362 | 0 | 0 | 50,321 |
| V4 | `fixed_2R` | -97.3 | -69.8 | -30858 | -7732 | 0 | 0 | 69,213 |
| V4 | `fixed_1_5R` | -97.6 | -69.9 | -31795 | -8301 | 0 | 0 | 80,540 |
| V4 | `fixed_1R` | -97.7 | -72.3 | -33603 | -9616 | 0 | 0 | 95,038 |
| V4 | `simple_0` | -98.8 | -83.1 | -40837 | -13596 | 0 | 0 | 124,266 |
| V4 | `dual` | -98.9 | -83.6 | -40900 | -13725 | 0 | 0 | 123,531 |
| V4 | `simple_414` | -100.0 | -98.2 | -68644 | -27566 | 0 | 0 | 139,443 |

**Pooled by stop model / lot ratio:**

| Base | Stop | IS sum R | Holdout sum R | Both | Trades IS |
|---|---|---:|---:|---:|---:|
| V2 | `close` | -22561 | -11135 | 3 | 80,220 |
| V2 | `hard` | -24937 | -10266 | 0 | 80,220 |
| V4 | `hard` | -126043 | -41679 | 0 | 344,630 |
| V4 | `close` | -146285 | -43219 | 0 | 337,722 |

| Base | Entry-2 ratio | IS sum R | Holdout sum R | Both | Trades IS |
|---|---|---:|---:|---:|---:|
| V2 | 1:1 | -11942 | -5311 | 1 | 53,480 |
| V2 | 1:2 | -15838 | -7145 | 1 | 53,480 |
| V2 | 1:3 | -19718 | -8946 | 1 | 53,480 |
| V4 | 1:1 | -69557 | -21966 | 0 | 227,551 |
| V4 | 1:2 | -91648 | -28353 | 0 | 227,591 |
| V4 | 1:3 | -111124 | -34579 | 0 | 227,210 |

**Reading:** simple-0 at 1:2 and simple_414 are the worst exits; fixed 1R–3R targets with 1:1 sizing are the best family; larger lot ratios (1:2, 1:3) make the negative skew worse in every exit family. Best pooled R:R case on IS: V2 `fixed_1_5R / close / 1:1` (-518R vs baseline -1,138R; holdout -296R vs -465R), V4 `fixed_3R / hard / 1:1` (-2,497R vs baseline -7,248R; holdout -517R vs -2,364R). Both still negative.

**Per-symbol R:R results for key cases:**

| Symbol | Base | Case | IS % | Holdout % | Trades IS/OOS | PF | Max DD % | +Months / -Months |
|---|---|---|---:|---:|---:|---:|---:|---:|
| NDXUSD | V2 | `simple_0 / close / 1:2` | -49.8% | -56.2% | 368/170 | 0.58 | 79.4 | 15 / 45 |
| NDXUSD | V2 | `simple_414 / close / 1:2` | -74.3% | -52.9% | 368/170 | 0.07 | 87.9 | 0 / 60 |
| NDXUSD | V2 | `fixed_1_5R / close / 1:1` | +35.5% | -52.0% | 368/170 | 0.96 | 65.7 | 26 / 34 |
| NDXUSD | V2 | `fixed_3R / close / 1:1` | +103.9% | -44.3% | 368/170 | 1.01 | 64.8 | 32 / 28 |
| NDXUSD | V2 | `fixed_3R / close / 1:3` | +240.0% | -66.2% | 368/170 | 1.01 | 85.7 | 28 / 32 |
| DJIUSD | V2 | `simple_0 / close / 1:2` | -45.9% | -23.9% | 372/146 | 0.63 | 63.3 | 22 / 38 |
| DJIUSD | V2 | `simple_414 / close / 1:2` | -74.9% | -46.0% | 372/146 | 0.05 | 87.0 | 0 / 60 |
| DJIUSD | V2 | `fixed_1_5R / close / 1:1` | +31.1% | -9.9% | 372/146 | 1.02 | 38.9 | 37 / 23 |
| DJIUSD | V2 | `fixed_3R / close / 1:1` | +82.3% | +17.1% | 372/146 | 1.08 | 53.5 | 33 / 27 |
| DJIUSD | V2 | `fixed_3R / close / 1:3` | +141.4% | +27.9% | 372/146 | 1.05 | 73.5 | 34 / 26 |
| ETHUSD | V2 | `simple_0 / close / 1:2` | -82.0% | -56.5% | 343/176 | 0.37 | 92.9 | 14 / 46 |
| ETHUSD | V2 | `simple_414 / close / 1:2` | -86.5% | -60.6% | 343/176 | 0.03 | 94.7 | 0 / 60 |
| ETHUSD | V2 | `fixed_1_5R / close / 1:1` | -75.0% | -34.3% | 343/176 | 0.74 | 85.4 | 22 / 38 |
| ETHUSD | V2 | `fixed_3R / close / 1:1` | -90.0% | -32.3% | 343/176 | 0.65 | 95.4 | 16 / 44 |
| ETHUSD | V2 | `fixed_3R / close / 1:3` | -98.9% | -60.7% | 343/176 | 0.62 | 99.8 | 17 / 43 |
| BRNUSD | V2 | `simple_0 / close / 1:2` | -60.6% | -20.9% | 317/150 | 0.49 | 69.3 | 22 / 38 |
| BRNUSD | V2 | `simple_414 / close / 1:2` | -76.2% | -45.0% | 317/150 | 0.03 | 86.9 | 1 / 59 |
| BRNUSD | V2 | `fixed_1_5R / close / 1:1` | -53.3% | -37.9% | 317/150 | 0.77 | 73.0 | 25 / 35 |
| BRNUSD | V2 | `fixed_3R / close / 1:1` | -48.5% | -40.4% | 317/150 | 0.85 | 73.7 | 28 / 32 |
| BRNUSD | V2 | `fixed_3R / close / 1:3` | -79.4% | -73.0% | 317/150 | 0.80 | 95.0 | 26 / 34 |
| XAUUSD | V2 | `simple_0 / close / 1:2` | -58.6% | -26.1% | 371/163 | 0.52 | 69.6 | 20 / 40 |
| XAUUSD | V2 | `simple_414 / close / 1:2` | -83.5% | -53.5% | 371/163 | 0.02 | 92.3 | 0 / 60 |
| XAUUSD | V2 | `fixed_1_5R / close / 1:1` | -28.8% | -13.5% | 371/163 | 0.92 | 51.7 | 27 / 33 |
| XAUUSD | V2 | `fixed_3R / close / 1:1` | -69.6% | -13.8% | 371/163 | 0.78 | 76.2 | 25 / 35 |
| XAUUSD | V2 | `fixed_3R / close / 1:3` | -93.5% | -52.6% | 371/163 | 0.64 | 97.4 | 26 / 34 |
| SPXUSD | V2 | `simple_0 / close / 1:2` | -64.8% | -35.8% | 390/183 | 0.56 | 79.1 | 16 / 44 |
| SPXUSD | V2 | `simple_414 / close / 1:2` | -77.4% | -51.5% | 390/183 | 0.12 | 89.2 | 3 / 57 |
| SPXUSD | V2 | `fixed_1_5R / close / 1:1` | -40.5% | +3.7% | 390/183 | 0.92 | 61.7 | 25 / 35 |
| SPXUSD | V2 | `fixed_3R / close / 1:1` | -33.2% | +41.4% | 390/183 | 0.99 | 60.9 | 29 / 31 |
| SPXUSD | V2 | `fixed_3R / close / 1:3` | -75.3% | +56.9% | 390/183 | 0.92 | 91.4 | 27 / 33 |
| DAXEUR | V2 | `simple_0 / close / 1:2` | -57.6% | -21.6% | 369/183 | 0.60 | 70.1 | 28 / 32 |
| DAXEUR | V2 | `simple_414 / close / 1:2` | -76.1% | -42.0% | 369/183 | 0.08 | 86.2 | 1 / 59 |
| DAXEUR | V2 | `fixed_1_5R / close / 1:1` | -57.2% | +1.7% | 369/183 | 0.85 | 69.8 | 21 / 39 |
| DAXEUR | V2 | `fixed_3R / close / 1:1` | -43.5% | -65.9% | 369/183 | 0.85 | 85.7 | 19 / 41 |
| DAXEUR | V2 | `fixed_3R / close / 1:3` | -81.5% | -87.2% | 369/183 | 0.84 | 98.5 | 17 / 43 |
| XAGUSD | V2 | `simple_0 / close / 1:2` | -83.9% | -38.9% | 369/138 | 0.20 | 90.2 | 5 / 55 |
| XAGUSD | V2 | `simple_414 / close / 1:2` | -89.7% | -44.6% | 369/138 | 0.00 | 94.3 | 0 / 60 |
| XAGUSD | V2 | `fixed_1_5R / close / 1:1` | -58.5% | -38.1% | 369/138 | 0.81 | 78.9 | 19 / 41 |
| XAGUSD | V2 | `fixed_3R / close / 1:1` | -64.6% | -9.0% | 369/138 | 0.86 | 77.3 | 22 / 38 |
| XAGUSD | V2 | `fixed_3R / close / 1:3` | -87.8% | -23.0% | 369/138 | 0.85 | 94.3 | 23 / 37 |
| DSHUSD | V2 | `simple_0 / close / 1:2` | -51.6% | -30.5% | 217/157 | 0.49 | 67.0 | 21 / 31 |
| DSHUSD | V2 | `simple_414 / close / 1:2` | -60.6% | -44.1% | 217/157 | 0.11 | 78.0 | 6 / 46 |
| DSHUSD | V2 | `fixed_1_5R / close / 1:1` | +22.6% | -31.6% | 217/157 | 0.95 | 51.7 | 27 / 26 |
| DSHUSD | V2 | `fixed_3R / close / 1:1` | -75.5% | -32.6% | 217/157 | 0.68 | 87.4 | 21 / 32 |
| DSHUSD | V2 | `fixed_3R / close / 1:3` | -96.3% | -59.7% | 217/157 | 0.59 | 98.9 | 20 / 33 |
| LTCUSD | V2 | `simple_0 / close / 1:2` | -57.6% | -28.6% | 368/200 | 0.59 | 72.2 | 22 / 38 |
| LTCUSD | V2 | `simple_414 / close / 1:2` | -79.4% | -60.1% | 368/200 | 0.06 | 91.8 | 1 / 59 |
| LTCUSD | V2 | `fixed_1_5R / close / 1:1` | -67.5% | -39.6% | 368/200 | 0.77 | 84.7 | 23 / 37 |
| LTCUSD | V2 | `fixed_3R / close / 1:1` | -81.8% | -57.5% | 368/200 | 0.78 | 95.3 | 22 / 38 |
| LTCUSD | V2 | `fixed_3R / close / 1:3` | -98.7% | -83.5% | 368/200 | 0.76 | 99.9 | 20 / 40 |
| EURUSD | V2 | `simple_0 / close / 1:2` | -81.8% | -39.0% | 336/136 | 0.31 | 89.5 | 15 / 45 |
| EURUSD | V2 | `simple_414 / close / 1:2` | -87.0% | -50.9% | 336/136 | 0.01 | 93.6 | 0 / 60 |
| EURUSD | V2 | `fixed_1_5R / close / 1:1` | -73.7% | -25.4% | 336/136 | 0.69 | 81.5 | 23 / 37 |
| EURUSD | V2 | `fixed_3R / close / 1:1` | -64.7% | -56.5% | 336/136 | 0.75 | 86.8 | 22 / 38 |
| EURUSD | V2 | `fixed_3R / close / 1:3` | -91.4% | -83.6% | 336/136 | 0.67 | 98.9 | 18 / 42 |
| NDXUSD | V4 | `dual / close / 1:2` | -99.3% | -79.3% | 1821/774 | 0.50 | 99.9 | 7 / 53 |
| NDXUSD | V4 | `simple_414 / close / 1:2` | -100.0% | -97.3% | 2112/903 | 0.06 | 100.0 | 0 / 60 |
| NDXUSD | V4 | `fixed_2R / close / 1:1` | -88.8% | -53.9% | 1115/448 | 0.80 | 95.3 | 19 / 41 |
| NDXUSD | V4 | `fixed_3R / close / 1:1` | -79.9% | +66.5% | 902/370 | 0.89 | 84.8 | 20 / 40 |
| NDXUSD | V4 | `fixed_3R / hard / 1:1` | -70.2% | +117.4% | 940/373 | 0.95 | 78.7 | 27 / 33 |
| DJIUSD | V4 | `dual / close / 1:2` | -97.2% | -95.9% | 1785/778 | 0.69 | 99.9 | 9 / 51 |
| DJIUSD | V4 | `simple_414 / close / 1:2` | -100.0% | -99.3% | 2009/890 | 0.05 | 100.0 | 0 / 60 |
| DJIUSD | V4 | `fixed_2R / close / 1:1` | -96.3% | -73.9% | 1009/458 | 0.81 | 99.3 | 18 / 42 |
| DJIUSD | V4 | `fixed_3R / close / 1:1` | -96.2% | -64.0% | 811/346 | 0.77 | 99.0 | 16 / 44 |
| DJIUSD | V4 | `fixed_3R / hard / 1:1` | -98.3% | -42.2% | 874/362 | 0.70 | 99.2 | 13 / 47 |
| ETHUSD | V4 | `dual / close / 1:2` | -100.0% | -91.5% | 2270/838 | 0.52 | 100.0 | 3 / 57 |
| ETHUSD | V4 | `simple_414 / close / 1:2` | -100.0% | -99.1% | 2553/1074 | 0.05 | 100.0 | 0 / 60 |
| ETHUSD | V4 | `fixed_2R / close / 1:1` | -98.1% | -76.3% | 1112/372 | 0.80 | 99.6 | 17 / 43 |
| ETHUSD | V4 | `fixed_3R / close / 1:1` | -99.0% | -78.2% | 768/259 | 0.68 | 99.8 | 17 / 43 |
| ETHUSD | V4 | `fixed_3R / hard / 1:1` | -97.8% | -73.8% | 881/276 | 0.73 | 99.5 | 17 / 43 |
| BRNUSD | V4 | `dual / close / 1:2` | -99.3% | -95.7% | 1663/741 | 0.45 | 100.0 | 2 / 58 |
| BRNUSD | V4 | `simple_414 / close / 1:2` | -100.0% | -98.8% | 1871/825 | 0.02 | 100.0 | 0 / 60 |
| BRNUSD | V4 | `fixed_2R / close / 1:1` | -97.0% | -60.9% | 972/387 | 0.61 | 99.1 | 15 / 45 |
| BRNUSD | V4 | `fixed_3R / close / 1:1` | -92.5% | -69.5% | 680/278 | 0.62 | 98.3 | 24 / 36 |
| BRNUSD | V4 | `fixed_3R / hard / 1:1` | -88.9% | -66.3% | 721/293 | 0.66 | 96.9 | 21 / 39 |
| XAUUSD | V4 | `dual / close / 1:2` | -99.5% | -78.5% | 2002/904 | 0.57 | 99.9 | 9 / 51 |
| XAUUSD | V4 | `simple_414 / close / 1:2` | -100.0% | -97.7% | 2250/1011 | 0.03 | 100.0 | 0 / 60 |
| XAUUSD | V4 | `fixed_2R / close / 1:1` | -91.0% | -35.6% | 1117/511 | 0.85 | 96.2 | 21 / 39 |
| XAUUSD | V4 | `fixed_3R / close / 1:1` | -88.7% | -31.0% | 905/388 | 0.83 | 95.1 | 22 / 38 |
| XAUUSD | V4 | `fixed_3R / hard / 1:1` | -80.7% | -51.8% | 952/410 | 0.85 | 93.0 | 23 / 37 |
| SPXUSD | V4 | `dual / close / 1:2` | -99.6% | -86.2% | 1759/728 | 0.49 | 100.0 | 3 / 57 |
| SPXUSD | V4 | `simple_414 / close / 1:2` | -100.0% | -98.3% | 2031/861 | 0.02 | 100.0 | 0 / 60 |
| SPXUSD | V4 | `fixed_2R / close / 1:1` | -93.0% | -31.0% | 1088/411 | 0.81 | 96.2 | 21 / 39 |
| SPXUSD | V4 | `fixed_3R / close / 1:1` | -91.6% | -21.4% | 895/276 | 0.80 | 95.4 | 22 / 38 |
| SPXUSD | V4 | `fixed_3R / hard / 1:1` | -94.1% | -45.7% | 953/291 | 0.76 | 97.7 | 20 / 40 |
| DAXEUR | V4 | `dual / close / 1:2` | -97.5% | -74.7% | 1808/819 | 0.61 | 99.4 | 10 / 50 |
| DAXEUR | V4 | `simple_414 / close / 1:2` | -100.0% | -95.9% | 2095/929 | 0.05 | 100.0 | 0 / 60 |
| DAXEUR | V4 | `fixed_2R / close / 1:1` | -89.8% | -86.5% | 1034/469 | 0.85 | 99.0 | 16 / 44 |
| DAXEUR | V4 | `fixed_3R / close / 1:1` | -89.2% | -70.8% | 837/372 | 0.87 | 98.2 | 20 / 40 |
| DAXEUR | V4 | `fixed_3R / hard / 1:1` | -80.7% | -48.4% | 891/388 | 0.88 | 93.7 | 25 / 35 |
| XAGUSD | V4 | `dual / close / 1:2` | -100.0% | -95.1% | 1920/774 | 0.26 | 100.0 | 0 / 60 |
| XAGUSD | V4 | `simple_414 / close / 1:2` | -100.0% | -99.4% | 2173/890 | 0.01 | 100.0 | 0 / 60 |
| XAGUSD | V4 | `fixed_2R / close / 1:1` | -97.7% | -50.7% | 964/425 | 0.80 | 99.2 | 18 / 42 |
| XAGUSD | V4 | `fixed_3R / close / 1:1` | -96.4% | -8.8% | 747/339 | 0.78 | 98.1 | 21 / 39 |
| XAGUSD | V4 | `fixed_3R / hard / 1:1` | -99.3% | -26.5% | 827/362 | 0.62 | 99.5 | 15 / 45 |
| DSHUSD | V4 | `dual / close / 1:2` | -100.0% | -91.6% | 1274/797 | 0.58 | 100.0 | 6 / 54 |
| DSHUSD | V4 | `simple_414 / close / 1:2` | -100.0% | -98.1% | 1402/916 | 0.05 | 100.0 | 0 / 60 |
| DSHUSD | V4 | `fixed_2R / close / 1:1` | -100.0% | -38.3% | 725/304 | 0.73 | 100.0 | 17 / 43 |
| DSHUSD | V4 | `fixed_3R / close / 1:1` | -100.0% | -55.9% | 552/235 | 0.82 | 100.0 | 19 / 41 |
| DSHUSD | V4 | `fixed_3R / hard / 1:1` | -96.7% | -49.0% | 579/245 | 0.82 | 98.7 | 24 / 36 |
| LTCUSD | V4 | `dual / close / 1:2` | -99.9% | -72.0% | 2309/974 | 0.64 | 100.0 | 10 / 50 |
| LTCUSD | V4 | `simple_414 / close / 1:2` | -100.0% | -99.0% | 2575/1113 | 0.04 | 100.0 | 0 / 60 |
| LTCUSD | V4 | `fixed_2R / close / 1:1` | -98.5% | -53.8% | 1009/461 | 0.82 | 99.6 | 17 / 43 |
| LTCUSD | V4 | `fixed_3R / close / 1:1` | -12.8% | -0.0% | 93/0 | 0.89 | 26.3 | 30 / 30 |
| LTCUSD | V4 | `fixed_3R / hard / 1:1` | -6.1% | -0.0% | 102/0 | 0.94 | 20.5 | 31 / 29 |
| EURUSD | V4 | `dual / close / 1:2` | -99.9% | -95.4% | 1929/838 | 0.42 | 100.0 | 3 / 57 |
| EURUSD | V4 | `simple_414 / close / 1:2` | -100.0% | -99.1% | 2143/947 | 0.01 | 100.0 | 0 / 60 |
| EURUSD | V4 | `fixed_2R / close / 1:1` | -97.2% | -81.4% | 1157/429 | 0.76 | 99.5 | 14 / 46 |
| EURUSD | V4 | `fixed_3R / close / 1:1` | -97.9% | -71.6% | 928/316 | 0.71 | 99.5 | 16 / 44 |
| EURUSD | V4 | `fixed_3R / hard / 1:1` | -92.6% | -68.5% | 964/344 | 0.75 | 97.8 | 18 / 42 |

The full 924-row grid (42 cases × 2 bases × 11 symbols, all metrics) is generated in `results/rr_grid.csv`.

## 5. Filter combinations and filter × R:R tests

Selection used IS only: top 6 single filters per base (by IS sum R) were combined into all pairs and triples (35 per base), tested on the original exit, with the top 3 IS R:R cases per base, and the combos crossed with the top R:R case.

- V2: top filters `trend_ema50_m15`, `rsi_side`, `reaction_candle`, `trend_ema200_m15`, `trend_ema50_h1`, `rsi_turn`; top R:R cases `V2|fixed_1_5R|close|1:1`, `V2|fixed_2R|close|1:1`, `V2|fixed_1R|close|1:1`.
- V4: top filters `ny_open_only`, `divergence`, `rsi_side`, `reaction_candle`, `trend_ema50_m15`, `macd_hist`; top R:R cases `V4|fixed_3R|hard|1:1`, `V4|fixed_2R|hard|1:1`, `V4|fixed_1_5R|hard|1:1`.

**Best configurations on pooled IS (≥300 IS trades, ranked by IS sum R):**

| Base | Filter set | R:R case | IS avg % | Holdout avg % | IS sum R | Holdout sum R | +IS/11 | Both | Trades IS |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| V2 | `rsi_turn` | `V2 / fixed_2R / close / 1:1` | 1.8 | -9.2 | 17 | -101 | 6 | 1 | 667 |
| V2 | `rsi_turn` | `V2 / fixed_1_5R / close / 1:1` | 1.3 | -8.1 | 9 | -90 | 3 | 0 | 667 |
| V4 | `ny_open_only+divergence` | `V4 / fixed_3R / hard / 1:1` | -2.7 | -2.9 | -29 | -32 | 4 | 2 | 651 |
| V2 | `rsi_turn` | `V2 / fixed_1R / close / 1:1` | -3.8 | -10.2 | -42 | -117 | 4 | 0 | 667 |
| V4 | `divergence+reaction_candle` | `V4 / fixed_3R / hard / 1:1` | -7.4 | -5.5 | -85 | -67 | 4 | 2 | 400 |
| V2 | `trend_ema200_m15` | `V2 / fixed_1R / close / 1:1` | -7.7 | -6.0 | -90 | -68 | 2 | 0 | 561 |
| V2 | `trend_ema200_m15` | `V2 / fixed_1_5R / close / 1:1` | -7.5 | -7.7 | -90 | -87 | 4 | 1 | 561 |
| V2 | `trend_ema50_h1` | `V2 / fixed_1R / close / 1:1` | -8.0 | -6.1 | -93 | -69 | 2 | 0 | 559 |
| V2 | `trend_ema200_m15+trend_ema50_h1` | `V2 / fixed_1_5R / close / 1:1` | -7.9 | -8.0 | -93 | -90 | 4 | 1 | 557 |
| V2 | `trend_ema50_h1` | `V2 / fixed_1_5R / close / 1:1` | -7.9 | -8.0 | -95 | -90 | 4 | 1 | 559 |
| V4 | `ny_open_only+reaction_candle` | `V4 / fixed_3R / hard / 1:1` | -9.1 | -3.5 | -100 | -37 | 3 | 0 | 416 |
| V4 | `divergence+macd_hist` | `V4 / fixed_3R / hard / 1:1` | -9.0 | -9.0 | -103 | -110 | 2 | 0 | 535 |

**Pooled combos on the original exit (≥500 IS trades):** V2 `trend_ema200_m15 + trend_ema50_h1` -192.5R IS / -80.1R OOS (557 IS trades); V4 `ny_open_only + divergence` -210.0R / -61.0R (676 IS trades); V4 `divergence + macd_hist` -222.6R / -136.2R (542 IS trades). None positive in aggregate.

## 6. Net-positive in BOTH in-sample and holdout

Of 3,454 full backtest rows, 532 are positive IS, 528 positive in holdout, 162 positive in both. With minimum sample rule (≥50 IS and ≥25 holdout trades), **13** remain:

| Symbol | Case | Source | IS % | Holdout % | Trades IS/OOS | Total | Win % | PF | Max DD % | +Months / -Months |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DJIUSD | `V2 / fixed_3R / close / 1:3` | R:R grid | +141.4% | +27.9% | 372/146 | 518 | 33.2 | 1.05 | 73.5 | 34 / 26 |
| DJIUSD | `V2 / fixed_3R / close / 1:2` | R:R grid | +118.7% | +24.8% | 372/146 | 518 | 33.2 | 1.07 | 64.4 | 34 / 26 |
| DJIUSD | `V2 / fixed_3R / close / 1:1` | R:R grid | +82.3% | +17.1% | 372/146 | 518 | 33.2 | 1.08 | 53.5 | 33 / 27 |
| SPXUSD | `V4  /  ny_open_only+divergence  /  V4 / fixed_3R / hard / 1:1` | combo | +28.5% | +31.0% | 68/44 | 112 | 37.5 | 1.50 | 23.8 | 26 / 26 |
| DAXEUR | `V4  /  reaction_candle  /  V4 / fixed_1_5R / hard / 1:1` | combo | +16.1% | +9.7% | 246/109 | 355 | 45.1 | 1.08 | 25.0 | 33 / 27 |
| SPXUSD | `V2  /  trend_ema200_m15  /  V2 / fixed_2R / close / 1:1` | combo | +12.8% | +0.1% | 52/25 | 77 | 46.8 | 1.13 | 18.9 | 21 / 24 |
| SPXUSD | `V2  /  trend_ema50_h1  /  V2 / fixed_2R / close / 1:1` | combo | +10.7% | +0.1% | 51/25 | 76 | 46.1 | 1.11 | 18.9 | 20 / 24 |
| LTCUSD | `V2  /  ny_open_only` | filter | +4.8% | +2.2% | 78/40 | 118 | 89.8 | 1.21 | 5.8 | 39 / 11 |
| SPXUSD | `V2  /  rsi_turn  /  V2 / fixed_2R / close / 1:1` | combo | +4.3% | +7.0% | 70/29 | 99 | 46.5 | 1.10 | 16.5 | 21 / 26 |
| SPXUSD | `V2  /  trend_ema200_m15  /  V2 / fixed_1_5R / close / 1:1` | combo | +2.6% | +9.6% | 52/25 | 77 | 53.2 | 1.15 | 20.7 | 22 / 23 |
| DAXEUR | `V4  /  reaction_candle  /  V4 / fixed_2R / hard / 1:1` | combo | +2.3% | +26.9% | 242/107 | 349 | 38.1 | 1.09 | 37.6 | 30 / 30 |
| SPXUSD | `V2  /  trend_ema50_h1  /  V2 / fixed_1_5R / close / 1:1` | combo | +1.1% | +9.6% | 51/25 | 76 | 52.6 | 1.13 | 20.7 | 21 / 23 |
| SPXUSD | `V2  /  trend_ema200_m15+trend_ema50_h1  /  V2 / fixed_1_5R / close / 1:1` | combo | +1.1% | +9.6% | 51/25 | 76 | 52.6 | 1.13 | 20.7 | 21 / 23 |

- DJIUSD V2 `fixed_3R / close` (1:1, 1:2, 1:3) is the only unfiltered case with a large sample (518 trades). Win rate ~33%, so profit comes from a few large winners; max DD 53–74%.
- SPXUSD V4 `ny_open_only + divergence` fixed_3R hard 1:1 has the highest PF (1.50) but only 112 trades (44 in holdout) and emerged among 1,936 combination rows and 84 R:R cases.
- DAXEUR V4 `reaction_candle` fixed_1.5R hard 1:1 has 355 trades but PF 1.08.
- LTCUSD V2 `ny_open_only` is the only positive single filter (118 trades, PF 1.21, 39 positive months), one of 572 single-filter symbol tests.
- **Small-sample positives (149 rows)** often have 2–12 holdout trades, e.g. BRNUSD V2 `trend_ema200_m15 + trend_ema50_h1 + rsi_turn` fixed_1.5R close 1:1 (10/2 trades, IS +18.0%, holdout +6.9%) or XAGUSD V4 `ny_open_only + rsi_side` fixed_3R hard 1:1 (12/2 trades, IS +17.9%, holdout +4.4%). Not tradeable evidence. Full lists are generated in `results/filters_single.csv`, `results/rr_grid.csv` and `results/filter_combos.csv`.

## 7. Weekly auto-optimization (rolling refit, no lookahead)

Each Monday 00:00 UTC the best candidate on the trailing 26 closed weeks is chosen by total R (minimum 10 trailing trades), then trades the next week. If no candidate qualifies, the fallback is the plain baseline. Benchmarks: the single best candidate on the whole IS period (no refit), and the fallback (plain baseline).

| Pool | Candidates | What is refitted |
|---|---:|---|
| A — plain fib | 6 | V1–V6 with original exits (simple for V1–V3, dual for V4–V6), close stop, 1:2 |
| B — best filtered fib | 8 | V2/V4 × {no filter, `trend_ema200_m15+trend_ema50_h1`, `ny_open_only+divergence`, `divergence+macd_hist`} on original exits |
| C — best R:R variant | 84 | V2/V4 × 7 exits × close/hard × 1:1/1:2/1:3 |

**Pool summary (average across 11 symbols, additive 1% accounting):**

| Pool | Roll IS % | Roll holdout % | Roll net % | Fallback net % | Static IS-best net % | Static holdout % | Refit gain holdout (pp) | Refit gain vs fallback net (pp) | +Both | Avg switches | Avg DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A plain fib | -146.4 | -46.8 | -193.2 | -145.7 | -145.6 | -43.1 | -3.7 | -47.5 | 0/11 | 21.8 | 100.0 |
| B best filtered fib | -91.4 | -29.4 | -120.9 | -145.7 | -19.6 | -8.8 | -20.6 | 24.9 | 0/11 | 48.2 | 84.4 |
| C best R:R | -229.3 | -57.5 | -286.8 | -145.7 | -21.5 | -27.3 | -30.2 | -141.1 | 1/11 | 82.0 | 97.7 |

**How much comes from refitting:** rolling holdout minus static-IS-best holdout is negative in every pool (A -3.7 pp, B -20.6 pp, C -30.2 pp). Pool B beats its fallback (rolling -120.9% vs -145.7%) but a single IS-picked candidate is far better (-19.6% net, -8.8% holdout average): the gain is from choosing one filtered setting, not from weekly switching. Pool C refit is worse than simply trading the baseline (-286.8% vs -145.7%) and has the most unstable choices.

**Parameter stability (share of symbol-weeks chosen):**

- **A plain fib:** 6 distinct candidates chosen; top shares: `V2` 51.1%, `V5` 44.8%, `V4` 2.0%, `V6` 0.8%, `V1` 0.8%, `V3` 0.7%.
- **B best filtered fib:** 8 distinct candidates chosen; top shares: `V2|none` 34.5%, `V2|ny_open_only+divergence` 18.6%, `V4|trend_ema200_m15+trend_ema50_h1` 13.4%, `V2|trend_ema200_m15+trend_ema50_h1` 10.1%, `V4|ny_open_only+divergence` 9.8%, `V4|divergence+macd_hist` 6.9%.
- **C best R:R:** 53 distinct candidates chosen; top shares: `V2|fixed_3R|close|1:3` 16.0%, `V2|fixed_1_5R|close|1:3` 7.4%, `V4|fixed_3R|hard|1:3` 6.0%, `V4|fixed_3R|close|1:3` 5.6%, `V2|fixed_3R|hard|1:3` 5.5%, `V2|fixed_2R|close|1:3` 4.3%.

Pool A mainly toggles V2/V5; Pool B stays unfiltered V2 about a third of the time; Pool C spreads over 53 of 84 candidates. That instability is why refitting does not generalise.

### Weekly refit — per symbol and pool

#### Pool A — plain fib

| Symbol | Roll IS % | Roll OOS % | Roll net % | Trades | Win % | PF | DD % | +M / -M | +W / -W | Switches | Modal (share) | Static best (OOS %) | Fallback net % | Refit gain OOS (pp) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|
| NDXUSD | -86.9 | -76.6 | -163.6 | 598 | 75.6 | 0.54 | 100.0 | 12/48 | 138/89 | 26 | `V2` (55%) | `V2` (-79.4%) | -144.4 | 2.8 |
| DJIUSD | -68.8 | -28.3 | -97.1 | 584 | 75.7 | 0.64 | 100.0 | 23/37 | 134/85 | 22 | `V5` (54%) | `V5` (-29.9%) | -85.4 | 1.7 |
| ETHUSD | -167.8 | -89.2 | -256.9 | 589 | 69.9 | 0.40 | 100.0 | 13/47 | 118/113 | 25 | `V5` (57%) | `V5` (-80.2%) | -246.8 | -9.0 |
| BRNUSD | -112.0 | -17.2 | -129.2 | 501 | 74.1 | 0.51 | 100.0 | 22/38 | 138/76 | 12 | `V5` (52%) | `V2` (-22.2%) | -112.6 | 5.0 |
| XAUUSD | -94.1 | -30.9 | -125.0 | 564 | 77.5 | 0.57 | 100.0 | 20/40 | 138/86 | 17 | `V2` (69%) | `V2` (-28.7%) | -113.7 | -2.2 |
| SPXUSD | -114.7 | -41.9 | -156.6 | 606 | 73.9 | 0.56 | 100.0 | 15/45 | 128/99 | 14 | `V2` (53%) | `V5` (-42.0%) | -140.9 | 0.2 |
| DAXEUR | -127.6 | -33.2 | -160.8 | 727 | 75.7 | 0.60 | 100.0 | 23/37 | 133/93 | 22 | `V2` (64%) | `V2` (-23.0%) | -101.7 | -10.2 |
| XAGUSD | -198.0 | -50.5 | -248.4 | 548 | 59.5 | 0.25 | 100.0 | 6/54 | 104/116 | 34 | `V5` (61%) | `V5` (-48.6%) | -226.5 | -1.9 |
| DSHUSD | -379.4 | -39.0 | -418.3 | 624 | 76.0 | 0.37 | 100.0 | 19/37 | 109/80 | 29 | `V2` (46%) | `V5` (-40.3%) | -104.1 | 1.4 |
| LTCUSD | -99.9 | -60.7 | -160.6 | 697 | 77.2 | 0.57 | 100.0 | 20/40 | 133/95 | 26 | `V2` (73%) | `V2` (-32.0%) | -115.3 | -28.8 |
| EURUSD | -161.6 | -47.5 | -209.1 | 500 | 69.6 | 0.35 | 100.0 | 13/47 | 128/97 | 13 | `V5` (66%) | `V2` (-47.4%) | -211.7 | -0.1 |

#### Pool B — best filtered fib

| Symbol | Roll IS % | Roll OOS % | Roll net % | Trades | Win % | PF | DD % | +M / -M | +W / -W | Switches | Modal (share) | Static best (OOS %) | Fallback net % | Refit gain OOS (pp) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|
| NDXUSD | -33.3 | -2.0 | -35.3 | 200 | 81.0 | 0.66 | 40.6 | 28/23 | 76/34 | 58 | `V4 / divergence+macd_hist` (29%) | `V4 / divergence+macd_hist` (-19.3%) | -144.4 | 17.3 |
| DJIUSD | -37.8 | -20.1 | -57.9 | 398 | 78.6 | 0.68 | 61.7 | 27/30 | 108/55 | 42 | `V2 / none` (39%) | `V4 / divergence+macd_hist` (-7.0%) | -85.4 | -13.0 |
| ETHUSD | -115.4 | -32.4 | -147.8 | 344 | 70.3 | 0.40 | 100.0 | 13/40 | 74/74 | 50 | `V2 / none` (33%) | `V4 / divergence+macd_hist` (-21.3%) | -246.8 | -11.0 |
| BRNUSD | -69.9 | -15.1 | -85.1 | 337 | 74.8 | 0.52 | 86.7 | 23/34 | 91/54 | 44 | `V2 / none` (33%) | `V2 / trend_ema200_m15+trend_ema50_h1` (-4.8%) | -112.6 | -10.4 |
| XAUUSD | -87.3 | -26.4 | -113.7 | 425 | 76.7 | 0.51 | 100.0 | 26/33 | 97/62 | 50 | `V2 / none` (41%) | `V2 / ny_open_only+divergence` (-1.1%) | -113.7 | -25.3 |
| SPXUSD | -37.3 | -32.4 | -69.7 | 269 | 75.1 | 0.57 | 72.0 | 21/28 | 75/45 | 66 | `V2 / none` (25%) | `V2 / ny_open_only+divergence` (-9.2%) | -140.9 | -23.2 |
| DAXEUR | -129.2 | -17.8 | -147.0 | 483 | 75.2 | 0.52 | 100.0 | 23/27 | 94/69 | 35 | `V2 / none` (35%) | `V4 / divergence+macd_hist` (-3.9%) | -101.7 | -13.9 |
| XAGUSD | -100.3 | -46.5 | -146.7 | 386 | 58.0 | 0.27 | 100.0 | 9/45 | 75/87 | 37 | `V2 / none` (53%) | `V4 / ny_open_only+divergence` (-5.9%) | -226.5 | -40.6 |
| DSHUSD | -214.4 | -28.4 | -242.8 | 354 | 77.4 | 0.36 | 100.0 | 25/26 | 88/49 | 38 | `V2 / none` (37%) | `V2 / trend_ema200_m15+trend_ema50_h1` (-14.4%) | -104.1 | -14.0 |
| LTCUSD | -34.2 | -31.1 | -65.3 | 331 | 75.2 | 0.62 | 67.9 | 25/29 | 79/50 | 61 | `V2 / ny_open_only+divergence` (44%) | `V2 / ny_open_only+divergence` (2.3%) | -115.3 | -33.4 |
| EURUSD | -146.7 | -71.7 | -218.3 | 472 | 68.4 | 0.29 | 100.0 | 21/37 | 102/82 | 49 | `V2 / none` (53%) | `V2 / trend_ema200_m15+trend_ema50_h1` (-12.6%) | -211.7 | -59.1 |

#### Pool C — best R:R variant

| Symbol | Roll IS % | Roll OOS % | Roll net % | Trades | Win % | PF | DD % | +M / -M | +W / -W | Switches | Modal (share) | Static best (OOS %) | Fallback net % | Refit gain OOS (pp) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|
| NDXUSD | 24.7 | 50.7 | 75.4 | 895 | 32.7 | 1.04 | 74.9 | 28/30 | 110/121 | 71 | `V2 / fixed_3R / close / 1:3` (32%) | `V2 / fixed_3R / close / 1:3` (-75.0%) | -144.4 | 125.7 |
| DJIUSD | -130.3 | -59.7 | -190.0 | 605 | 37.4 | 0.84 | 100.0 | 27/33 | 92/132 | 73 | `V2 / fixed_3R / close / 1:3` (44%) | `V2 / fixed_3R / close / 1:3` (59.8%) | -85.4 | -119.5 |
| ETHUSD | -320.9 | -103.8 | -424.7 | 657 | 34.2 | 0.61 | 100.0 | 11/48 | 64/162 | 87 | `V2 / fixed_2R / hard / 1:1` (11%) | `V2 / simple_0 / hard / 1:1` (-51.7%) | -246.8 | -52.0 |
| BRNUSD | -114.0 | -122.2 | -236.2 | 627 | 37.8 | 0.75 | 100.0 | 18/42 | 87/133 | 85 | `V2 / fixed_3R / close / 1:3` (20%) | `V2 / fixed_3R / close / 1:1` (-40.3%) | -112.6 | -82.0 |
| XAUUSD | -284.0 | -57.6 | -341.6 | 915 | 39.2 | 0.77 | 100.0 | 26/34 | 96/137 | 91 | `V2 / fixed_1_5R / close / 1:3` (15%) | `V2 / fixed_1_5R / close / 1:1` (-10.3%) | -113.7 | -47.3 |
| SPXUSD | -354.2 | 41.5 | -312.7 | 777 | 39.6 | 0.76 | 100.0 | 21/39 | 89/142 | 83 | `V2 / fixed_3R / close / 1:3` (23%) | `V2 / fixed_3R / close / 1:1` (47.2%) | -140.9 | -5.7 |
| DAXEUR | -322.7 | -37.7 | -360.4 | 944 | 33.9 | 0.78 | 100.0 | 18/42 | 93/146 | 101 | `V4 / fixed_3R / hard / 1:3` (14%) | `V2 / fixed_3R / hard / 1:1` (-52.5%) | -101.7 | 14.8 |
| XAGUSD | -288.8 | -105.5 | -394.4 | 671 | 36.7 | 0.71 | 100.0 | 14/46 | 81/147 | 86 | `V2 / fixed_3R / close / 1:3` (25%) | `V2 / fixed_1_5R / close / 1:1` (-44.4%) | -226.5 | -61.2 |
| DSHUSD | -212.8 | -68.6 | -281.4 | 1092 | 22.8 | 0.76 | 100.0 | 21/35 | 66/125 | 53 | `V2 / fixed_2R / close / 1:3` (17%) | `V2 / fixed_1_5R / close / 1:3` (-77.2%) | -104.1 | 8.6 |
| LTCUSD | -265.0 | -70.8 | -335.7 | 897 | 53.0 | 0.68 | 100.0 | 18/42 | 100/127 | 91 | `V2 / simple_0 / close / 1:1` (10%) | `V4 / fixed_3R / hard / 1:1` (0.0%) | -115.3 | -70.8 |
| EURUSD | -254.3 | -98.7 | -353.0 | 681 | 42.7 | 0.68 | 100.0 | 19/41 | 108/123 | 81 | `V2 / fixed_3R / hard / 1:3` (13%) | `V2 / fixed_3R / hard / 1:1` (-55.6%) | -211.7 | -43.1 |

**Positive in both periods under weekly refit:**

| Symbol | Pool | Rolling IS % | Rolling OOS % | Net % | Trades | Win % | PF | DD % | +Months / -Months | +Weeks / -Weeks | Switches | Modal (share) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| NDXUSD | C_best_rr | 24.7 | 50.7 | 75.4 | 895 | 32.7 | 1.04 | 74.9 | 28/30 (2 flat) | 110/121 | 71 | `V2 / fixed_3R / close / 1:3` (32%) |

Only NDXUSD (Pool C) is positive in both periods. Static IS-best gives two both-positive cases: DJIUSD Pool C `V2|fixed_3R|close|1:3` (IS +163.9%, OOS +59.8%, net +223.7%) and LTCUSD Pool B `V2|ny_open_only+divergence` (IS +5.0%, OOS +2.3%). Static uses the whole IS to pick the candidate, so it is selection-biased; it also shows the gain comes from the choice, not from rolling refits.

## 8. Overall verdict

1. **The exit model mattered but is not the whole problem.** Moving from a -0.414 target with 1:2 scaling to a fixed 1.5R–3R target with 1:1 ratio cuts the pooled loss by about half and makes DJIUSD V2 positive in both periods. The strategy is still negative across the 11-symbol set: the entry has no reliable edge after costs and the close stop produces frequent oversized losses.
2. **Filters alone do not fix it.** No single filter is positive in aggregate on either base. Combinations produce 155 both-positive rows out of 1,936, but almost all are single-symbol small-sample results; 13 rows pass the 50/25 trade test and only a handful of ideas stand out.
3. **Weekly automatic refitting does not work on average.** It churns parameters and underperforms both the fallback and a single IS-selected candidate in the holdout. The one positive rolling symbol (NDXUSD) is not enough for live use.
4. **Recommendation:** do not deploy as a general 11-symbol strategy. If one idea deserves forward testing, test DJIUSD V2 fixed 3R with 1:1 sizing and SPXUSD V4 `ny_open_only + divergence` fixed 3R hard stop on a demo account for 3–6 months. Treat the current positives as hypotheses that survived many tests.

## 9. Files and reproduce

```bash
node scripts/run_filters.mjs        # 594 rows -> results/filters_single.csv
node scripts/run_rr.mjs             # 924 rows -> results/rr_grid.csv
node scripts/run_combos.mjs         # 1,936 rows -> results/filter_combos.csv + combos_selection.json
node scripts/run_weekly.mjs         # 33 rows -> results/weekly_refit.csv, weekly_choices.csv, weekly_stability.csv
node scripts/make_report_filters.mjs  # -> results/REPORT_FILTERS.md
```

| File | Contents |
|---|---|
| `results/REPORT_FILTERS.md` | This report |
| `results/filters_single.csv` | All 594 single-filter rows (generated by script) |
| `results/rr_grid.csv` | All 924 R:R grid rows (generated by script) |
| `results/filter_combos.csv` | All 1,936 combination rows (generated by script) |
| `results/weekly_refit.csv`, `weekly_choices.csv`, `weekly_stability.csv` | Weekly refit summaries and per-week choices (generated by script) |
| `results/combos_selection.json` | IS-selected filter sets and R:R cases for the combination tests (committed) |
| `src/indicators.mjs`, `src/filters.mjs`, `src/sim2.mjs`, `src/weekly.mjs`, `src/pipeline.mjs`, `src/csv.mjs` | Indicators, features, filter menu, R:R simulator, rolling refit |
| `scripts/run_filters.mjs`, `run_rr.mjs`, `run_combos.mjs`, `run_weekly.mjs`, `make_report_filters.mjs` | Pipeline |
| `results/REPORT.md`, `results/summary.csv` | First-stage baseline report and 66-row summary |

**Alternatives tested:** 52 single-filter configs (26 filters × 2 bases), 84 R:R configs (7 exits × 2 stops × 3 ratios × 2 bases), 176 filter-combination configs; total 312 distinct full-backtest configurations on 11 symbols (3,454 full-simulation rows). Weekly pools added 1,078 candidate simulations (98 × 11 symbols) and 33 rolling refit runs.

## Appendix A. Per-symbol single-filter matrix (IS sum R)

Rows are symbols, columns filters (short names); values are IS total R. Baseline = no filter. Full rows with holdout, trades, PF, DD and months are generated in `results/filters_single.csv`.

### V2

| Symbol | none | ema200_15 | ema50_15 | ema200_H1 | ema50_H1 | rsi_side | rsi_turn | macd_hist | adx_ge20 | adx_ge25 | atr_band | swing_ge3atr | swing_ge4atr | london_only | ny_open_only | skip_asia | avoid_edges | skip_monday | skip_friday | retr_ge50 | retr_ge618 | bars_le288 | bars_le576 | reaction_candle | divergence | no_impulse | require_fvg |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| NDXUSD | -65 | -16 | 2 | -34 | -16 | -1 | 9 | -20 | -19 | -4 | -56 | -66 | -64 | -47 | -7 | -51 | -55 | -35 | -68 | -43 | -21 | -69 | -67 | -4 | -65 | -24 | -3 |
| DJIUSD | -59 | -10 | 2 | -7 | -10 | -1 | 8 | -14 | -30 | -20 | -36 | -59 | -55 | -58 | -27 | -55 | -40 | -50 | -52 | -28 | -22 | -47 | -55 | -14 | -59 | 0 | -12 |
| ETHUSD | -166 | -44 | -3 | -44 | -47 | -17 | -17 | -28 | -103 | -62 | -104 | -166 | -158 | -85 | -49 | -120 | -161 | -128 | -151 | -137 | -102 | -163 | -164 | -25 | -166 | -53 | -67 |
| BRNUSD | -90 | -6 | 0 | -18 | -6 | -2 | -32 | -17 | -50 | -34 | -59 | -91 | -92 | -50 | -8 | -60 | -80 | -56 | -78 | -44 | -45 | -89 | -91 | -17 | -90 | -31 | -28 |
| XAUUSD | -85 | -20 | -5 | -15 | -20 | -4 | -21 | -29 | -36 | -20 | -50 | -64 | -60 | -42 | -15 | -67 | -75 | -64 | -74 | -73 | -44 | -77 | -84 | -4 | -85 | -17 | -23 |
| SPXUSD | -99 | -22 | -7 | -31 | -23 | -9 | -28 | -19 | -65 | -38 | -70 | -99 | -98 | -56 | -6 | -68 | -80 | -68 | -82 | -62 | -57 | -95 | -99 | -13 | -99 | -20 | -56 |
| DAXEUR | -79 | -9 | -4 | -18 | -9 | -3 | -5 | -9 | -59 | -31 | -52 | -76 | -46 | -60 | -41 | -69 | -51 | -51 | -75 | -80 | -45 | -76 | -76 | -35 | -79 | -5 | -10 |
| XAGUSD | -178 | -26 | 0 | -66 | -26 | -7 | -44 | -39 | -104 | -66 | -155 | -171 | -156 | -97 | -24 | -105 | -172 | -149 | -131 | -138 | -70 | -174 | -180 | -19 | -178 | -118 | -35 |
| DSHUSD | -69 | -8 | 2 | -24 | -8 | -4 | -9 | -16 | -23 | -3 | -37 | -66 | -60 | -9 | -23 | -47 | -70 | -46 | -38 | -41 | -40 | -74 | -70 | -7 | -69 | -40 | -33 |
| LTCUSD | -83 | -13 | -15 | -28 | -13 | -22 | -24 | -20 | -67 | -56 | -40 | -84 | -80 | -41 | 5 | -40 | -71 | -26 | -70 | -83 | -64 | -79 | -84 | -5 | -83 | -7 | -25 |
| EURUSD | -164 | -17 | -4 | -31 | -18 | -2 | -39 | -39 | -91 | -43 | -143 | -165 | -137 | -66 | -21 | -94 | -163 | -131 | -124 | -147 | -89 | -162 | -163 | -29 | -164 | -34 | -55 |

### V4

| Symbol | none | ema200_15 | ema50_15 | ema200_H1 | ema50_H1 | rsi_side | rsi_turn | macd_hist | adx_ge20 | adx_ge25 | atr_band | swing_ge3atr | swing_ge4atr | london_only | ny_open_only | skip_asia | avoid_edges | skip_monday | skip_friday | retr_ge50 | retr_ge618 | bars_le288 | bars_le576 | reaction_candle | divergence | no_impulse | require_fvg |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| NDXUSD | -468 | -177 | -106 | -257 | -176 | -82 | -137 | -75 | -215 | -99 | -345 | -450 | -397 | -267 | -126 | -342 | -369 | -379 | -421 | -323 | -249 | -487 | -472 | -48 | -57 | -200 | -120 |
| DJIUSD | -340 | -122 | -92 | -136 | -117 | -45 | -58 | -106 | -158 | -85 | -299 | -335 | -305 | -200 | -62 | -211 | -314 | -296 | -268 | -276 | -216 | -346 | -342 | -91 | -54 | -30 | -129 |
| ETHUSD | -990 | -387 | -180 | -424 | -392 | -83 | -222 | -184 | -529 | -306 | -488 | -980 | -910 | -464 | -195 | -686 | -951 | -702 | -801 | -824 | -598 | -955 | -990 | -143 | -161 | -348 | -358 |
| BRNUSD | -476 | -200 | -115 | -235 | -202 | -25 | -136 | -113 | -183 | -113 | -218 | -427 | -367 | -154 | -58 | -244 | -465 | -394 | -381 | -359 | -222 | -499 | -483 | -68 | -88 | -186 | -116 |
| XAUUSD | -499 | -214 | -109 | -234 | -215 | -53 | -107 | -111 | -250 | -109 | -349 | -442 | -365 | -221 | -94 | -317 | -459 | -417 | -372 | -415 | -303 | -513 | -505 | -59 | -87 | -142 | -139 |
| SPXUSD | -538 | -182 | -97 | -227 | -182 | -70 | -167 | -113 | -228 | -189 | -386 | -537 | -451 | -291 | -89 | -402 | -470 | -469 | -431 | -446 | -308 | -535 | -556 | -81 | -75 | -148 | -189 |
| DAXEUR | -351 | -126 | -100 | -139 | -125 | 10 | -71 | -16 | -154 | -83 | -290 | -332 | -249 | -125 | -63 | -160 | -333 | -239 | -289 | -302 | -228 | -357 | -362 | -63 | -64 | -107 | -113 |
| XAGUSD | -1130 | -426 | -255 | -493 | -421 | -144 | -313 | -223 | -610 | -350 | -820 | -993 | -770 | -410 | -93 | -617 | -1059 | -961 | -942 | -986 | -724 | -1156 | -1155 | -206 | -152 | -706 | -291 |
| DSHUSD | -1108 | -517 | -433 | -645 | -514 | -451 | -516 | -613 | -801 | -712 | -178 | -1000 | -590 | -239 | -36 | -791 | -965 | -799 | -778 | -759 | -477 | -1141 | -1120 | -228 | -62 | -19 | -748 |
| LTCUSD | -683 | -209 | -185 | -213 | -205 | -94 | -137 | -146 | -359 | -253 | -289 | -686 | -618 | -237 | -104 | -453 | -646 | -402 | -547 | -588 | -344 | -719 | -700 | -57 | -95 | -89 | -227 |
| EURUSD | -666 | -207 | -115 | -285 | -204 | -32 | -171 | -128 | -291 | -102 | -489 | -625 | -486 | -219 | -49 | -372 | -648 | -576 | -484 | -640 | -465 | -726 | -684 | -92 | -154 | -265 | -242 |

## Appendix B. Full per-symbol R:R grid

The complete 42-case × 11-symbol grid for each base (IS %, holdout %, trades, win rate, PF, max DD, positive/losing months, costs) is generated in `results/rr_grid.csv` (924 rows). Section 4 gives the per-symbol table for the key cases; the other cases use the same label format (`exit model | stop model | 1:n`).
