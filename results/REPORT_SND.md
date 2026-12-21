# Supply & Demand Zones, Set-and-Forget and WOW — Backtest Report

**Data:** same 1-minute Dukascopy bid bars as stages 1-3 (11 symbols, 2021-01-01..2025-12-30), resampled to 1m, 5m, 15m and 60m. **Costs and money management:** same as earlier stages (half spread each side, $4.20/lot round turn on EURUSD/XAUUSD/XAGUSD, 0.015% swap per calendar day, 1:10 crypto leverage cap, 1% equity risk per trade, $10,000 per symbol/timeframe/config, stop trading below 5% of start equity). **Split:** IS 2021-01-01..2024-06-30, holdout 2024-07-01..2025-12-31. All target/filter/setup choices below use IS only; holdout is reported and never used to choose. The two source `.txt` files were not in the workspace; the rules were implemented from the detailed rule brief in the request.

## 1. Rules as implemented

**Book A (Supply & Demand, chapters 1-5).** Rally / Drop / Base. A base gives a zone: RBR/DBD continuation, DBR/RBD reversal; demand below price, supply above. ERC = body >= 80% of range and range >= 0.5 x ATR14; basing = body <= 50% and range <= 1.0 x ATR (or small marubozu, body >= 80%, range <= 0.5 ATR); wide-shadow candles are not bases. Zones use all base bodies plus the distal-side shadow (single bar: whole candle); proximal = near price, distal = far. QM/MPL, engulfing trigger, SR flip, fakeouts V1/V2/V3, continuation and 1R first / 3R on strong momentum are separate events.

**Book B (imbalance zones, set-and-forget, WOW).** A zone is entry leg (ERC) + base (1..6 basing bars) + exit leg (ERC) closing outside the base. It is valid only after that exit candle closes; a later close beyond the distal line invalidates it. Freshness: fresh = no touch, tested = one separate touch, used-up = two or more. Score 0..5: short base, strong departure (exit body >= 80% of range and close >= 1.0 ATR beyond base, 2 points; >= 0.8 ATR, 1 point), ERC entry leg, narrow base, small base shadows. Set-and-forget = limit at proximal + 10% of zone width, stop at distal +/- 25% of width. Risk rules: minimum 2R, profit margin to the next opposing zone >= 3R, no HTF opposing zone before 3R, SD range position (long only in 0-30%, short only in 70-100% of the prior 20-day range), freshness, base count, zone width vs ATR, departure, ADX, time in zone. Over-extension = at least 3 CPs in the opposite direction in the trailing 10 days. WOW = LTF break-and-retest of a swing level while price is inside an active same-direction H4 zone. Nested entry = fresh LTF zone inside an active same-direction H4 zone.

**Multi-timeframe.** H4 (240m) is built from the 1m bars. HTF trend is strict (last two H4 swing highs and lows both higher/lower, fractal lookback 2) or EMA50 of the last closed H4 bar. HTF zones use the same zone rules with a displacement leg of body >= 60% of range (strict 80% gives only ~10 H4 zones in five years and is unusable); base-TF zones keep the strict 80% ERC. Only closed H4 bars are used. No look-ahead: a zone is active from the bar after its confirmation close; HTF features use the last closed H4 bar.

**Assumptions and deviations.** Opposing-zone targets/margins use the nearest active LTF or H4 opposing zone (fallback to H4); `next_zone` is the second nearest. A 3R margin is inactive when no opposing zone exists. A fresh limit fill is skipped if the fill bar also touches the stop; market entries fill at signal close, exits start next bar, stop is checked before target. QM is an SR-flip event tagged with a prior lower low (long) or higher high (short). Fakeout V1 sweeps the latest confirmed swing, V2 the prior 20-bar range, V3 is an outside bar closing in the outer 40%. Sessions UTC: all, London 07-16, NY open 13:30-17:00, NY afternoon 17-21, skip Asia (no 00-07), skip Fri, skip Mon, skip_weekend in the engine. Crypto weekend bars are kept in `all`; the main grid does not filter weekends.

**Option 1 setups (taught):** `setforget_fresh` (fresh zone limit), `engulf_zone`, `tested_confirm` (second retest), `qm_mpl`, `sr_flip`, `fakeout_v1/v2/v3`, `cp_continuation` (RBR/DBD zone), `wow`, `oe_counter`, `momentum_location` (fresh zone, nested in same-direction H4 zone, HTF trend aligned, departure >= 1 ATR).

**Option 2 custom setups (from both books):** `sweep_fresh_htf` = fresh zone + liquidity sweep/reclaim in last 3 bars + inside active H4 zone; `bos_origin` = zone event after a break of structure in last 20 bars; `nested_htf` = fresh LTF zone inside active same-direction H4 zone; `sd_displacement` = fresh strong-departure zone + SD range + clear path; `quality_continuation` = fresh CP zone + HTF trend + departure >= 1 ATR + score >= 3 + 3R margin. Each has a written reason in the code comments: they require displacement, HTF location, a sweep or a structure break, which the books call the highest-quality conditions.

**Targets:** fixed 1R, 2R, 3R, nearest opposing zone, second opposing zone, and `mom_1R_3R` (3R if departure >= 1 ATR or ADX14 >= 25 with DI aligned, else 1R).

## 2. Alternatives tested

**44 symbol/timeframe pairs** (11 symbols x 1m/5m/15m/60m). Option 1: 17 setups x 6 targets x 44 = **4,488 backtests**. Option 2: 5 custom setups x 6 targets x 2 quality profiles (standard / strict) x 3 HTF modes x 2 margin modes x 7 sessions x 44 = **110,880 backtests**. Filters: 17 setups x 24 filter settings x 2 targets (2R, 3R) x 2 sessions (all, NY open) x 44 = **71,808 backtests**. Weekly refit: 4 setups x 252 candidates x 44 = **44,352 candidate runs**, **37,114 weekly selections**. Grid + filter total = **187,176**; with weekly candidate simulations **231,528** runs.

## 3. Option 1 — taught setups

**3a. Pooled over 44 symbol/timeframes; target chosen per setup by pooled IS sum R.**

| Setup | IS-best target | Trades | WR % | IS sum R | Holdout sum R | IS+ | Both+ |
|---|---|---:|---:|---:|---:|---:|---:|
| `setforget_fresh` | `fixed_3R` | 49,828 | 31.3 | -142.1 | 136.3 | 13/44 | 10/44 |
| `engulf_zone` | `next_zone` | 13,107 | 16.8 | -1,891.9 | -548.2 | 14/44 | 5/44 |
| `tested_confirm` | `next_zone` | 5,769 | 16.8 | -1,080.9 | -407.7 | 14/44 | 2/44 |
| `qm_mpl` | `next_zone` | 25,953 | 15.0 | -4,524.9 | -758.3 | 5/44 | 1/44 |
| `sr_flip` | `next_zone` | 35,622 | 15.4 | -4,667.1 | -578.0 | 5/44 | 1/44 |
| `fakeout_v1` | `next_zone` | 43,439 | 15.6 | -4,948.9 | -359.2 | 5/44 | 1/44 |
| `fakeout_v2` | `next_zone` | 38,895 | 15.1 | -4,446.6 | -647.4 | 4/44 | 1/44 |
| `fakeout_v3` | `next_zone` | 3,806 | 14.3 | -1,159.1 | -333.4 | 7/44 | 3/44 |
| `cp_continuation` | `next_zone` | 12,623 | 14.7 | -1,959.0 | -513.3 | 11/44 | 6/44 |
| `wow` | `next_zone` | 5,167 | 15.2 | -860.2 | -262.6 | 8/44 | 1/44 |
| `oe_counter` | `next_zone` | 2,526 | 14.5 | -472.9 | -385.6 | 8/44 | 3/44 |
| `momentum_location` | `fixed_3R` | 2,857 | 30.3 | 792.3 | -316.6 | 21/44 | 9/44 |

All taught setups together: 2,284,671 trades, IS sum R **-312,446.8R**, holdout sum R **-34,004.6R**; 448/3,168 rows positive in IS and 167/3,168 in both periods (5.3% — close to chance for a large grid). Only `momentum_location` has a positive pooled IS result but it loses in holdout; `setforget_fresh` is slightly negative in IS and slightly positive in holdout. The other ten taught setups lose in both periods.

**3b. Pooled by target (taught setups only, 528 rows per target).**

| Target | Trades | IS sum R | Holdout sum R | IS+ | Both+ |
|---|---:|---:|---:|---:|---:|
| `fixed_1R` | 406,683 | -65,920.2 | -6,644.5 | 67/528 | 24/528 |
| `fixed_2R` | 474,891 | -59,672.9 | -5,593.2 | 69/528 | 28/528 |
| `fixed_3R` | 470,392 | -52,893.4 | -5,302.3 | 73/528 | 33/528 |
| `opposing_zone` | 304,841 | -44,749.3 | -5,321.1 | 69/528 | 24/528 |
| `next_zone` | 200,860 | -28,185.0 | -5,346.7 | 100/528 | 27/528 |
| `mom_1R_3R` | 427,004 | -61,026.2 | -5,796.8 | 70/528 | 31/528 |

No target fixes the taught setups. Target `next_zone` loses least in R but still loses; the 1R/2R/3R targets produce more trades and larger losses. This is the central result: taught zone and fakeout entries, taken mechanically after real costs, are not profitable across this basket.

**3c. Per symbol/timeframe — `momentum_location` at `fixed_3R` (IS-best target; 1m/5m/15m shown, 60m and `setforget_fresh`/other setups in `snd_option1_symbols_a/b/c.csv`).**

| Symbol | TF | Trades | WR % | IS % | Holdout % | PF | Max DD % | Pos. months |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| NDXUSD | 1m | 76 | 28.9 | -17.5% | +0.0% | 0.75 | 26.3 | 14/60 |
| NDXUSD | 5m | 10 | 10.0 | -8.9% | +1.7% | 0.26 | 11.1 | 1/60 |
| NDXUSD | 15m | 4 | 0.0 | +0.0% | -4.2% | 0.00 | 4.2 | 0/60 |
| DJIUSD | 1m | 95 | 28.4 | -39.1% | +13.7% | 0.60 | 39.2 | 14/60 |
| DJIUSD | 5m | 9 | 55.6 | +5.7% | +3.1% | 2.69 | 4.4 | 5/60 |
| DJIUSD | 15m | 3 | 66.7 | +4.6% | +0.0% | 4.99 | 2.1 | 2/60 |
| ETHUSD | 1m | 562 | 26.9 | -79.7% | -34.6% | 0.67 | 89.4 | 10/60 |
| ETHUSD | 5m | 55 | 40.0 | +3.9% | +6.0% | 1.22 | 10.0 | 17/60 |
| ETHUSD | 15m | 14 | 28.6 | +1.0% | -1.8% | 0.93 | 6.2 | 4/60 |
| BRNUSD | 1m | 177 | 27.7 | -41.7% | -38.5% | 0.56 | 64.2 | 12/60 |
| BRNUSD | 5m | 14 | 21.4 | -6.3% | -3.0% | 0.39 | 9.9 | 3/60 |
| BRNUSD | 15m | 6 | 50.0 | +2.1% | +2.9% | 2.39 | 2.6 | 3/60 |
| XAUUSD | 1m | 127 | 26.8 | -52.6% | -3.9% | 0.47 | 59.2 | 16/60 |
| XAUUSD | 5m | 11 | 72.7 | +21.8% | -1.2% | 5.72 | 1.8 | 8/60 |
| XAUUSD | 15m | 3 | 0.0 | -2.3% | -1.2% | 0.00 | 3.5 | 0/60 |
| SPXUSD | 1m | 112 | 28.6 | -24.1% | -21.6% | 0.64 | 53.8 | 11/60 |
| SPXUSD | 5m | 13 | 23.1 | +1.0% | -4.8% | 0.68 | 9.0 | 3/60 |
| SPXUSD | 15m | 5 | 40.0 | +2.4% | +0.0% | 1.73 | 2.2 | 2/60 |
| DAXEUR | 1m | 155 | 28.4 | -39.5% | +0.6% | 0.68 | 41.0 | 14/60 |
| DAXEUR | 5m | 15 | 13.3 | -10.0% | -0.3% | 0.33 | 11.7 | 2/60 |
| DAXEUR | 15m | 5 | 40.0 | +3.2% | +0.8% | 2.20 | 4.2 | 2/60 |
| XAGUSD | 1m | 36 | 22.2 | -11.2% | -11.0% | 0.41 | 22.1 | 5/60 |
| XAGUSD | 5m | 4 | 25.0 | -1.8% | -1.1% | 0.40 | 3.2 | 1/60 |
| XAGUSD | 15m | 2 | 100.0 | +2.1% | +2.4% | inf | 0.4 | 2/60 |
| DSHUSD | 1m | 623 | 33.4 | +28375.1% | -72.8% | 1.18 | 74.2 | 15/60 |
| DSHUSD | 5m | 48 | 33.3 | +446.5% | +3.8% | 7.45 | 10.7 | 10/60 |
| DSHUSD | 15m | 7 | 0.0 | -6.0% | -1.1% | 0.00 | 7.1 | 0/60 |
| LTCUSD | 1m | 340 | 34.4 | +11.6% | -6.3% | 1.01 | 27.8 | 21/60 |
| LTCUSD | 5m | 61 | 36.1 | +2.7% | +6.0% | 1.17 | 8.4 | 15/60 |
| LTCUSD | 15m | 16 | 50.0 | +4.4% | +10.6% | 2.61 | 6.2 | 8/60 |
| EURUSD | 1m | 201 | 23.9 | -77.4% | -48.1% | 0.23 | 88.5 | 3/60 |
| EURUSD | 5m | 21 | 38.1 | -4.2% | -2.0% | 0.71 | 10.8 | 6/60 |
| EURUSD | 15m | 4 | 50.0 | +0.0% | +1.6% | 1.48 | 2.2 | 2/60 |

**3d. Best both-positive taught rows with at least 100 trades (top 10 by IS sum R).**

| Symbol | TF | Setup | Target | Trades | IS % | Holdout % | PF | DD % | +m |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| LTCUSD | 5m | `setforget_fresh` | `fixed_3R` | 4075 | +319.3% | +264.1% | 1.09 | 71.7 | 31/60 |
| LTCUSD | 5m | `setforget_fresh` | `fixed_2R` | 4226 | +312.1% | +934.2% | 1.25 | 49.0 | 35/60 |
| NDXUSD | 5m | `fakeout_v2` | `next_zone` | 946 | +114.6% | +26.1% | 1.10 | 52.7 | 33/60 |
| LTCUSD | 15m | `setforget_fresh` | `fixed_2R` | 871 | +156.3% | +16.1% | 1.19 | 23.0 | 33/60 |
| LTCUSD | 5m | `setforget_fresh` | `mom_1R_3R` | 4208 | +52.2% | +346.6% | 1.10 | 63.2 | 26/60 |
| LTCUSD | 15m | `setforget_fresh` | `mom_1R_3R` | 873 | +119.1% | +38.0% | 1.21 | 20.6 | 33/60 |
| LTCUSD | 5m | `cp_continuation` | `fixed_3R` | 2445 | +39.8% | +156.9% | 1.08 | 57.0 | 31/60 |
| LTCUSD | 15m | `setforget_fresh` | `fixed_3R` | 853 | +87.0% | +14.0% | 1.10 | 35.7 | 28/60 |
| DSHUSD | 5m | `oe_counter` | `fixed_3R` | 327 | +72.0% | +6.8% | 1.22 | 22.4 | 24/60 |
| LTCUSD | 15m | `setforget_fresh` | `fixed_1R` | 892 | +59.9% | +16.3% | 1.15 | 22.8 | 35/60 |

49 of 3,168 taught rows are positive in both periods with >=100 trades. Most of the top rows are LTCUSD or DSHUSD (crypto, 1:10 leverage, 23-72% drawdown) or a single NDXUSD 5m fakeout row. These are hypotheses, not a broad edge.

## 4. Option 2 — custom setups, multi-timeframe, filters and sessions

**4a. Pooled over 44 symbol/timeframes; exact config chosen per setup by pooled IS sum R. `fixed_3R std` = fixed 3R, standard profile, no HTF filter, margin3R, all sessions (shown for comparison).**

| Setup | IS-best config (target/profile/HTF/margin/session) | Trades | WR % | IS sum R | Holdout sum R | IS+ | Both+ | fixed_3R std IS / Holdout R |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `sweep_fresh_htf` | `fixed_2R/standard/none/margin3R/all` | 1,131 | 48.7 | 306.6 | -3.5 | 24/44 | 11/44 | 282.3 / -39.9 |
| `bos_origin` | `next_zone/strict/none/margin3R/ny_pm` | 497 | 14.1 | 61.9 | -33.9 | 5/44 | 3/44 | -3,114.9 / -186.3 |
| `nested_htf` | `fixed_3R/strict/ema/margin3R/all` | 1,757 | 31.8 | 1,110.6 | -215.8 | 20/44 | 7/44 | -480.5 / -697.1 |
| `sd_displacement` | `fixed_3R/standard/none/none/all` | 15,697 | 29.6 | 4,568.1 | -757.5 | 12/44 | 6/44 | 4,568.1 / -757.5 |
| `quality_continuation` | `next_zone/standard/strict/none/ny_pm` | 160 | 12.5 | -21.9 | -22.3 | 4/44 | 1/44 | -1,407.0 / 89.2 |

The custom setups also fail to give a broad edge: `sd_displacement`, `nested_htf` and `sweep_fresh_htf` are IS-positive under their IS-best config but lose in holdout pooled; `quality_continuation` is negative in both; `bos_origin` has a small positive IS and negative holdout. Across Option 2, 1,399 of 110,880 rows (1.3%) are both-positive with >=100 trades: near chance. 197 of these are DSHUSD 5m rows with extreme 1:10 compounding (e.g. IS +110,733% / holdout +1.8%); they are excluded from the table below as artifacts.

**4b. Per symbol/timeframe — `sweep_fresh_htf` at its IS-best config `fixed_2R/standard/none/margin3R/all`** (1m/5m/15m shown; 60m and other custom setups in `snd_option2_symbols_a.csv` and `_b.csv`).

| Symbol | TF | Trades | WR % | IS % | Holdout % | PF | Max DD % | Pos. months |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| NDXUSD | 1m | 54 | 44.4 | -5.7% | +9.3% | 1.07 | 10.3 | 17/60 |
| NDXUSD | 5m | 8 | 25.0 | -1.9% | -1.4% | 0.52 | 5.5 | 2/60 |
| NDXUSD | 15m | 3 | 66.7 | +2.8% | +0.0% | 3.43 | 1.1 | 2/60 |
| DJIUSD | 1m | 61 | 50.8 | +4.3% | -0.7% | 1.08 | 9.0 | 16/60 |
| DJIUSD | 5m | 9 | 44.4 | +7.1% | +1.8% | 2.58 | 4.5 | 4/60 |
| DJIUSD | 15m | 3 | 33.3 | +0.7% | -1.3% | 0.74 | 1.3 | 1/60 |
| ETHUSD | 1m | 218 | 53.2 | +47.3% | +11.5% | 1.38 | 13.5 | 32/60 |
| ETHUSD | 5m | 39 | 51.3 | +11.3% | +8.7% | 1.79 | 8.6 | 16/60 |
| ETHUSD | 15m | 9 | 44.4 | +6.0% | -1.1% | 1.83 | 2.7 | 4/60 |
| BRNUSD | 1m | 71 | 54.9 | +4.3% | -2.7% | 1.03 | 9.2 | 18/60 |
| BRNUSD | 5m | 9 | 77.8 | +7.3% | -0.9% | 2.56 | 2.5 | 7/60 |
| BRNUSD | 15m | 4 | 50.0 | +1.4% | +0.0% | 1.57 | 1.3 | 2/60 |
| XAUUSD | 1m | 72 | 43.1 | -22.0% | +0.8% | 0.64 | 28.1 | 13/60 |
| XAUUSD | 5m | 6 | 16.7 | -3.6% | -0.5% | 0.29 | 5.1 | 1/60 |
| XAUUSD | 15m | 3 | 0.0 | -1.1% | -2.1% | 0.00 | 4.2 | 0/60 |
| SPXUSD | 1m | 48 | 35.4 | -16.1% | -4.2% | 0.55 | 23.1 | 7/60 |
| SPXUSD | 5m | 16 | 56.2 | +10.1% | -1.1% | 2.08 | 2.6 | 8/60 |
| SPXUSD | 15m | 3 | 66.7 | +0.4% | +1.9% | 3.03 | 1.6 | 2/60 |
| DAXEUR | 1m | 76 | 44.7 | +6.9% | +10.0% | 1.28 | 12.8 | 22/60 |
| DAXEUR | 5m | 16 | 25.0 | -6.6% | +0.8% | 0.56 | 8.1 | 4/60 |
| DAXEUR | 15m | 2 | 100.0 | +1.5% | +1.9% | inf | 0.3 | 2/60 |
| XAGUSD | 1m | 17 | 35.3 | -8.4% | +0.6% | 0.51 | 12.0 | 3/60 |
| XAGUSD | 5m | 6 | 16.7 | -6.0% | +0.0% | 0.18 | 6.0 | 1/60 |
| XAGUSD | 15m | 2 | 50.0 | -0.4% | +0.0% | 0.72 | 2.4 | 1/60 |
| DSHUSD | 1m | 170 | 48.2 | +36.0% | -29.3% | 0.98 | 45.0 | 21/60 |
| DSHUSD | 5m | 31 | 64.5 | +259.4% | +2.4% | 11.08 | 2.9 | 14/60 |
| DSHUSD | 15m | 12 | 50.0 | +0.5% | +8.1% | 2.39 | 4.1 | 6/60 |
| LTCUSD | 1m | 36 | 66.7 | +32.2% | +2.0% | 2.81 | 4.4 | 14/60 |
| LTCUSD | 5m | 17 | 76.5 | +17.7% | +5.5% | 5.78 | 2.7 | 10/60 |
| LTCUSD | 15m | 2 | 100.0 | +2.0% | +3.4% | inf | 0.1 | 2/60 |
| EURUSD | 1m | 93 | 39.8 | -39.7% | -24.4% | 0.30 | 54.4 | 10/60 |
| EURUSD | 5m | 6 | 33.3 | -3.3% | +0.3% | 0.52 | 5.1 | 2/60 |
| EURUSD | 15m | 3 | 0.0 | -1.7% | -3.1% | 0.00 | 5.6 | 0/60 |

**4c. Top both-positive custom rows with >=100 trades, DSHUSD 5m removed, duplicates collapsed (top 12 by IS sum R).**

| Symbol | TF | Setup | Target | Profile / HTF / Margin / Session | Trades | IS % | Holdout % | PF | DD % | +m |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|
| DSHUSD | 15m | `sd_displacement` | `fixed_2R` | standard/none/none/all | 100 | +234.9% | +3.1% | 2.98 | 11.4 | 30/60 |
| LTCUSD | 1m | `quality_continuation` | `fixed_3R` | strict/none/none/skip_asia | 1383 | +168.3% | +47.1% | 1.13 | 40.9 | 36/60 |
| LTCUSD | 1m | `quality_continuation` | `fixed_3R` | standard/none/none/skip_asia | 1440 | +150.4% | +43.6% | 1.12 | 38.2 | 36/60 |
| LTCUSD | 1m | `quality_continuation` | `fixed_3R` | strict/ema/none/skip_asia | 1232 | +89.9% | +3.5% | 1.06 | 42.8 | 31/60 |
| LTCUSD | 1m | `quality_continuation` | `fixed_3R` | standard/ema/none/skip_asia | 1277 | +74.7% | +0.6% | 1.05 | 41.9 | 31/60 |
| LTCUSD | 1m | `quality_continuation` | `fixed_3R` | strict/strict/none/all | 1010 | +80.9% | +9.3% | 1.08 | 38.3 | 32/60 |
| LTCUSD | 1m | `quality_continuation` | `fixed_3R` | strict/strict/none/skip_asia | 724 | +92.6% | +39.0% | 1.19 | 28.2 | 34/60 |
| LTCUSD | 1m | `quality_continuation` | `fixed_3R` | strict/none/none/london | 731 | +97.1% | +7.8% | 1.12 | 30.4 | 30/60 |
| LTCUSD | 1m | `quality_continuation` | `fixed_3R` | strict/none/none/skip_mon | 1670 | +68.9% | +52.9% | 1.08 | 41.7 | 33/60 |
| LTCUSD | 1m | `quality_continuation` | `fixed_3R` | standard/none/none/london | 755 | +95.6% | +4.3% | 1.10 | 30.9 | 28/60 |
| LTCUSD | 1m | `quality_continuation` | `fixed_3R` | strict/strict/none/london | 397 | +108.0% | +15.6% | 1.27 | 17.1 | 29/60 |
| LTCUSD | 1m | `quality_continuation` | `fixed_3R` | standard/strict/none/skip_asia | 753 | +90.0% | +37.9% | 1.17 | 29.9 | 34/60 |

After removing DSHUSD 5m, 1,202 both-positive rows with >=100 trades remain. The top non-artifact rows are DSHUSD 15m `sd_displacement` (IS +235%, holdout +3.1%) and LTCUSD 1m `quality_continuation` (IS +168%, holdout +47.1%, DD 40.9%). All are crypto at 1:10 leverage; none is a low-drawdown, multi-symbol edge.

**4d. Filters on chosen setups** (target fixed 3R, all sessions, pooled over 44; baseline `none` plus top 4 filter settings by IS sum R; full 71,808-row grid is in `results/snd_filters.csv`).

| Setup | Filter | Trades | IS sum R | Holdout sum R | IS+ | Both+ |
|---|---|---:|---:|---:|---:|---:|
| `setforget_fresh` | `none` | 49,828 | -142.1 | 136.3 | 13/44 | 10/44 |
| `setforget_fresh` | `sd` | 26,065 | 9,291.0 | -1,552.9 | 14/44 | 6/44 |
| `setforget_fresh` | `fresh_sd_opp3` | 25,053 | 8,952.2 | -1,287.6 | 15/44 | 6/44 |
| `setforget_fresh` | `fresh_adx25_opp3` | 16,880 | 3,217.0 | 140.7 | 15/44 | 9/44 |
| `setforget_fresh` | `adx25` | 18,575 | 2,529.8 | 74.1 | 14/44 | 6/44 |
| `momentum_location` | `none` | 2,857 | 792.3 | -316.6 | 21/44 | 9/44 |
| `momentum_location` | `fresh_sd_opp3` | 534 | 1,172.5 | -23.7 | 13/44 | 3/44 |
| `momentum_location` | `sd` | 584 | 1,158.4 | -15.9 | 13/44 | 4/44 |
| `momentum_location` | `htf_ema_fresh_path` | 1,828 | 1,090.6 | -219.2 | 19/44 | 8/44 |
| `momentum_location` | `htf_ema` | 1,992 | 1,045.4 | -235.0 | 19/44 | 8/44 |
| `nested_htf` | `none` | 10,924 | -569.0 | -782.8 | 19/44 | 8/44 |
| `nested_htf` | `htf_ema_fresh_path` | 3,819 | 630.0 | -384.3 | 15/44 | 4/44 |
| `nested_htf` | `htf_ema` | 4,171 | 515.0 | -377.0 | 15/44 | 5/44 |
| `nested_htf` | `dep_base3_opp3` | 5,428 | 356.8 | -534.0 | 20/44 | 10/44 |
| `nested_htf` | `dep1` | 6,043 | 263.9 | -573.2 | 20/44 | 10/44 |
| `sd_displacement` | `none` | 15,697 | 4,568.1 | -757.5 | 12/44 | 6/44 |
| `sd_displacement` | `width15` | 15,621 | 4,598.6 | -751.8 | 12/44 | 6/44 |
| `sd_displacement` | `fresh` | 15,697 | 4,568.1 | -757.5 | 12/44 | 6/44 |
| `sd_displacement` | `dep1` | 15,697 | 4,568.1 | -757.5 | 12/44 | 6/44 |
| `sd_displacement` | `opp3` | 15,697 | 4,568.1 | -757.5 | 12/44 | 6/44 |
| `sweep_fresh_htf` | `none` | 1,221 | 255.4 | -29.1 | 23/44 | 7/44 |
| `sweep_fresh_htf` | `opp3` | 1,131 | 282.3 | -39.9 | 22/44 | 7/44 |
| `sweep_fresh_htf` | `path` | 1,131 | 282.3 | -39.9 | 22/44 | 7/44 |
| `sweep_fresh_htf` | `fresh_opp3` | 1,131 | 282.3 | -39.9 | 22/44 | 7/44 |
| `sweep_fresh_htf` | `score3` | 1,046 | 279.0 | -46.2 | 23/44 | 8/44 |

Filters cut trades and usually the loss. The clearest exception is SD-range + freshness + ADX on `setforget_fresh` (`fresh_adx25_opp3`): IS +3,217R, holdout +141R, 15/44 IS+, 9/44 both. `fresh_sd_opp3` is IS +8,952R but holdout -1,288R, and `sd` alone IS +9,291R but holdout -1,553R: a regime/selection effect, not a stable edge. Zone-feature filters give zero trades on `sr_flip`/fakeouts. `opp3` and `path` rarely bind because no active opposing zone lies inside 3R in this zone map.

**4e. Multi-timeframe (fixed 3R, standard profile, margin3R, all sessions) — IS / Holdout sum R.**

| Setup | HTF none | HTF strict | HTF EMA50 | Best session by IS (IS / Holdout R) |
|---|---:|---:|---:|---|
| `sweep_fresh_htf` | 282.3 / -39.9 | 50.0 / -15.6 | 214.9 / -18.0 | `all` (282.3 / -39.9) |
| `bos_origin` | -3,114.9 / -186.3 | -3,147.4 / -189.0 | -3,585.0 / -204.1 | `ny_open` (-1,771.5 / -319.5) |
| `nested_htf` | -480.5 / -697.1 | -697.2 / -298.0 | 630.0 / -384.3 | `ny_open` (-185.0 / -213.8) |
| `sd_displacement` | 4,568.1 / -757.5 | 572.1 / -359.4 | 2,206.2 / -215.2 | `all` (4,568.1 / -757.5) |
| `quality_continuation` | -1,407.0 / 89.2 | -1,457.1 / -56.1 | -1,705.2 / 89.7 | `ny_open` (-574.3 / -157.6) |

HTF alignment and nested H4 zones change the results by setup but do not create a broad positive edge; several `nested_htf` and `sweep_fresh_htf` variants improve IS and reduce the loss, yet holdout stays negative pooled. NY open is the best session by IS for `bos_origin` and `quality_continuation` and often reduces the loss, but no session makes a custom setup positive in both periods pooled. Full rows are in `results/snd_htf_modes.csv` and `results/snd_best_session.csv`.

## 5. Weekly auto-optimization (trailing 26 weeks, no look-ahead)

Each week from week 5, the candidate with the highest sum R over the trailing 26 weeks (at least 4 trades) is traded in the next week. Candidates: 6 targets x 2 profiles x 3 HTF modes x 7 sessions with margin3R; 252 per symbol/timeframe/setup. Simulated trade R values come from standalone full-period runs; weekly equity compounds 1% risk per trade from the selected trades.

| Setup | Trades | IS sum R | Holdout sum R | IS+ | Both+ | IS sum R ex-LTCUSD | Holdout sum R ex-LTCUSD |
|---|---:|---:|---:|---:|---:|---:|---:|
| `setforget_fresh` | 30,462 | 2,667.8 | 204.6 | 13/44 | 6/44 | 2,357.1 | -93.0 |
| `engulf_zone` | 7,912 | -740.9 | -264.5 | 5/44 | 1/44 | -718.9 | -224.0 |
| `sr_flip` | 29,066 | -3,001.3 | -916.9 | 3/44 | 1/44 | -2,647.2 | -771.6 |
| `quality_continuation` | 6,029 | 429.6 | -76.8 | 8/44 | 3/44 | 324.1 | -115.1 |

Weekly refit is not a broad fix: 11 of 176 rows are both-positive; 16 make no trade (fewer than 4 trades in the trailing window). `setforget_fresh` is the only pooled positive line (IS +2,668R, holdout +205R), but without LTCUSD its holdout turns to -93R: it is driven by LTCUSD 5m/15m crypto leverage, not a basket-wide effect. `quality_continuation` is IS-positive but holdout-negative; `engulf_zone` and `sr_flip` are negative. Most chosen target was `fixed_3R` (setforget 3,436 of 10,051; quality 3,013 of 7,277); full counts are in `results/snd_weekly_choices.json`.

**Weekly both-positive rows (all 11):**

| Symbol | TF | Setup | Trades | IS % | Holdout % | PF | DD % | +m |
|---|---|---|---:|---:|---:|---:|---:|---:|
| LTCUSD | 5m | `setforget_fresh` | 2028 | +443.1% | +548.7% | 1.31 | 41.3 | 35/60 |
| LTCUSD | 15m | `setforget_fresh` | 445 | +53.9% | +32.9% | 1.25 | 16.7 | 28/60 |
| LTCUSD | 5m | `quality_continuation` | 280 | +40.8% | +91.0% | 1.54 | 21.8 | 32/60 |
| LTCUSD | 60m | `setforget_fresh` | 60 | +33.4% | +1.9% | 2.03 | 4.5 | 19/60 |
| LTCUSD | 15m | `quality_continuation` | 53 | +21.6% | +3.0% | 1.68 | 5.1 | 20/60 |
| NDXUSD | 60m | `sr_flip` | 210 | +15.9% | +3.3% | 1.11 | 22.3 | 26/60 |
| DJIUSD | 5m | `quality_continuation` | 84 | +17.1% | +19.2% | 1.57 | 10.6 | 25/60 |
| DAXEUR | 15m | `setforget_fresh` | 128 | +9.0% | +12.0% | 1.22 | 9.7 | 22/60 |
| EURUSD | 60m | `setforget_fresh` | 24 | +8.6% | +12.5% | 2.85 | 3.8 | 12/60 |
| NDXUSD | 5m | `engulf_zone` | 123 | +5.6% | +26.6% | 1.36 | 13.1 | 18/60 |
| BRNUSD | 60m | `setforget_fresh` | 16 | +0.7% | +0.6% | 1.11 | 7.8 | 5/60 |

## 6. Honest verdict

1. **Taught setups have no broad edge after costs.** Pooled taught setups: IS -312,446.8R, holdout -34,004.6R. Ten of twelve lose in both periods; only 167 of 3,168 taught rows (5.3%) are both-positive, close to chance, and 100 have >=100 trades. Mechanical entries at every zone or fakeout are too frequent; spread, commission and swap dominate.
2. **Custom designs do not hold up broadly.** Best custom setups are IS-positive, then lose in holdout pooled. Only 1.3% of Option 2 rows are both-positive with >=100 trades; top rows are DSHUSD/LTCUSD at 1:10 leverage (DSHUSD 5m = extreme compounding artifacts). No custom setup is positive on most of the 44 pairs in both periods.
3. **Filters and MTF reduce losses, not create a durable edge.** Freshness, departure, base count, width and ADX cut trades and losses; a few combos are IS-positive but holdout-negative. The best pooled combo (`fresh_adx25_opp3` on `setforget_fresh`) is only +141R in holdout with 9/44 both-positive. NY open is the least-bad session; no session makes a custom setup positive pooled in both periods.
4. **Weekly refit is not a rescue.** 11/176 rows are both-positive; the only pooled positive line (`setforget_fresh`) is driven by LTCUSD 5m/15m leverage and turns negative outside LTCUSD. This matches stages 1-3: no tested 1m-60m mechanical setup gives a stable edge across the 11-symbol basket.
5. **What might still work:** the few both-positive cells (LTCUSD 5m/15m `setforget_fresh`, NDXUSD 5m `fakeout_v2`, DAXEUR 60m `qm_mpl`, a few `sweep_fresh_htf`/`quality_continuation` cells) are research hypotheses. Test them forward with lower leverage and strict risk limits. Do not treat any grid row as a proven strategy.

## 7. Reproduce and files

```bash
python3 python/run_snd.py --phase all      # full grids, filters, weekly (~1 min per part on 4 cores)
python3 python/combine_snd.py              # merge part CSVs into results/snd_*.csv
python3 python/make_report_snd.py          # this report and compact summary CSVs
```

Core files: `python/snd_zones.py` (zone detection, freshness, invalidation, score), `python/snd_events.py` (event generators), `python/snd_engine.py` (MTF annotation, simulator, setup masks), `python/run_snd.py`, `python/combine_snd.py`, `python/make_report_snd.py` + `python/snd_report_body.py`, `pine/SND_Zones_SetForget.pine`, `pine/SND_Custom_Sweep.pine`. The Pine v6 files are reference implementations and were **not compiled in TradingView here**; the Python engine is the backtest source of truth. Large grids (`results/snd_option1.csv`, `snd_option2.csv`, `snd_filters.csv`) are not committed; compact per-symbol tables are in `results/snd_option1_symbols_a/b/c.csv`, `results/snd_option2_symbols_a/b.csv`, and `results/snd_weekly.csv`.
