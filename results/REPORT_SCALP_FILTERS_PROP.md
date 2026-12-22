# ATR scalp filters and NDX SP2L+BTB for the SGB prop challenge

Date: 2026-12-22. Repo: `arian-niaki/gold-sp2l-backtest`. Data, costs, 1% base risk, stop-first rule, 1:10 crypto cap and split are the same as the earlier studies: in-sample (IS) 2021-01-01..2024-06-30, holdout 2024-07-01..2025-12-31. Filter selection uses IS only; holdout is reported and never used to choose a filter.

## SGB rules and how they are checked

- Daily loss limit 5% of day-start balance, reset at 00:00 broker time. Assumption: data timestamps are UTC and UTC is the broker day. Drawdown is measured on **closed-trade realized equity**, not intrabar mark-to-market. The breach numbers are therefore a lower bound; intrabar equity would breach at least as often.
- Total loss limit 12% of initial balance (`equity <= 8,800` from 10,000). `B12` is 100% if the single simulated account path hits it, otherwise 0%. It is not a Monte Carlo distribution.
- Risk per trade tested at 1% (base), 0.5% and 3%. For 0.5% and 3% the trade R series from the 1%-risk run is rescaled on equity (`pnl = equity * risk * R`). This is exact for the closed-trade path when position size is R-normalized, but the 3% ETH series can exceed the 1:10 leverage cap assumed in the base simulator; treat 3% ETH as an optimistic approximation.
- Tick-scalp rule: profit from trades opened and closed in under 30 seconds must be <= 20% of the stage target. `Tick%` is under-30-second net P&L divided by total net P&L. Every tested trade lasts at least one base bar (>= 1 minute on NDX 1m, >= 15 minutes on scalp), so `Tick% = 0.0` in every row: the tick rule is automatically satisfied.
- Crypto weekends: SGB forbids crypto weekend trading. `Wknd` counts entries on Saturday or Sunday UTC. For ETHUSD any row with `Wknd > 0` violates the rule. DAXEUR has no Saturday bars; its Sunday bars are the normal weekly index open, so `Wknd` is informational only for DAXEUR.
- 5% daily breach is reported as the share of traded days whose realized day drawdown reached 5%. `MaxDay%` is the worst realized day drawdown. `MaxDD%` is peak-to-trough total realized equity drawdown; `Streak` is max consecutive losing trades; `+Mon` is positive calendar months out of 60.

## Exact filter definitions

**Multi-timeframe trend and momentum.** On the higher timeframe (HTF): EMA50 and EMA200 of HTF close; `price>EMA` uses base close against the last closed HTF EMA; slope = EMA now minus EMA 5 HTF bars ago (positive for long, negative for short); structure = strict fractal swing structure (higher highs and higher lows = +1, lower highs and lower lows = -1, same code as `run_btb.htf_dirs`); RSI(14) > 50 for long / < 50 for short; ADX(14) >= 20 for both. HTF values are mapped to the base bar only from HTF bars closed at the base close. TASK 1 uses 1h and 4h; TASK 2 uses 5m, 15m and 1h.

**Ichimoku 10/30/60/30.** Tenkan = (10-bar high + 10-bar low)/2, Kijun = (30-bar high + 30-bar low)/2, Senkou A = (Tenkan+Kijun)/2, Senkou B = (60-bar high + 60-bar low)/2; cloud at bar i is Senkou A/B computed 30 bars earlier (no look-ahead). Components: `cloud` = close above the cloud top (long) or below the cloud bottom (short); `color` = Senkou A > Senkou B for long, opposite for short; `tk` = Tenkan > Kijun for long, opposite for short; `chikou` = close > close 30 bars ago for long, opposite for short; `twist` = cloud colour now aligned with direction and opposite to the colour 10 bars ago; `kijun_near` = |close-Kijun| <= 1 ATR(14) (both sides); `kijun_side` = close above/below Kijun. LTF cloud uses the same Ichimoku cloud rule on the smaller timeframe (5m for 15m entries, 15m for 60m entries; 5m source for NDX 1m).

**Important levels.** Prior day high/low (previous UTC day), prior calendar week high/low (Monday-start weeks), previous completed session high/low for Asia 00:00-07:00, London 07:00-16:00 and New York 13:30-21:00 UTC (the nearest previous session barrier above/below price is used), round numbers (DAX 100, ETH 50, NDX 50), swing high/low (100-bar rolling extreme confirmed 5 bars back), and current UTC day open. For each level family: `clear05` / `clear10` / `clear15` = distance to the nearest barrier in the trade direction is at least 0.5 / 1.0 / 1.5 ATR(14) (skip trades into a level); `target` = nearest barrier is between 0.5 and 1.5 ATR away (trade targets a level); `reclaim` = close crossed prior day or prior week high (long) in the last 5 bars or low (short); `dopen_side` = close above/below the day open; `all_clear05/10/15` and `all_target` require the condition in all five barrier families (PD, PW, session, round, swing). `all_clear*` passes if no barrier exists in that direction.

**Combinations.** Within each family, fixed combinations were tested (HTF EMA/slope/structure/momentum combos, multi-HTF agreement; Ichimoku cloud+colour, cloud+Tenkan/Kijun, cloud+Chikou, colour+TK+Chikou, all six, cloud+LTF cloud; level family and all-clear/reclaim combos). Cross-family combinations were built on IS only: for each config/target the top two HTF, top two Ichimoku and top two level filters by IS net% (minimum 30 IS trades in TASK 1, 20 in TASK 2) were combined pairwise and as a triple. The best IS row among all tested rows (same minimum trade count) is marked **SEL**. The holdout is never used for selection.

## TASK 1 - ATR scalp on DAXEUR and ETHUSD

Configurations tested in TASK 1: **334** (baseline, every single filter, fixed family combinations, 13 IS-selected cross-family combinations per config, plus the no-weekend prop variants and two no-weekend combinations for ETHUSD). Full table: `results/prop_scalp_filters.csv`.

### Baseline (the earlier best ATR configs)

| Symbol | TF | Setup | Filter | Tr (IS/HO) | WR% | IS% | HO% | PF | MaxDD% | MaxDay% | B5@1% | B12@1% | B5@0.5% | B12@0.5% | B5@3% | B12@3% | Streak | +Mon | Tick% | Wknd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| DAXEUR | 15m | ATR20x3.5_fixed_3R_be1R | baseline | 1572 (1078/494) | 21.4 | 131.9 | 38.2 | 1.12 | 35.1 | 6.0 | 0.2 | 0 | 0.0 | 0 | 15.8 | 0 | 34 | 36 | 0.0 | 139 |
| DAXEUR | 60m | ATR10x1.5_fixed_3R | baseline | 1338 (920/418) | 28.8 | 83.2 | 27.5 | 1.07 | 45.5 | 5.4 | 0.7 | 0 | 0.0 | 0 | 23.0 | 100 | 23 | 36 | 0.0 | 41 |
| ETHUSD | 60m | ATR13x4.0_trail | baseline | 692 (485/207) | 35.4 | 125.2 | 49.0 | 1.34 | 21.1 | 7.5 | 0.2 | 0 | 0.0 | 0 | 4.1 | 100 | 12 | 34 | 0.0 | 132 |
| ETHUSD | 15m | ATR12x5.0_trail | baseline | 2007 (1379/628) | 34.1 | 175.4 | -13.4 | 1.06 | 33.5 | 5.2 | 0.1 | 0 | 0.0 | 0 | 11.8 | 100 | 14 | 34 | 0.0 | 559 |

Baseline reproductions match the earlier ATR study (DAXEUR 15m IS +131.9% / HO +38.2%; DAXEUR 60m +83.2% / +27.5%; ETHUSD 60m +125.2% / +49.0%; ETHUSD 15m +175.4% / -13.4%; small differences from the prior report are closed-trade accounting/rounding).

### Top IS rows per config (minimum 30 IS trades)

Each table shows the baseline and the top five filters by IS net%, including the **SEL** row. Every row with all columns is in the CSV.

**DAXEUR 15m ATR20x3.5_fixed_3R_be1R**

| Filter | Tr (IS/HO) | WR% | IS% | HO% | PF | MaxDD% | MaxDay% | B5@1% | B12@1% | B5@0.5% | B12@0.5% | B5@3% | B12@3% | Streak | +Mon | Tick% | Wknd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 1572 (1078/494) | 21.4 | 131.9 | 38.2 | 1.12 | 35.1 | 6.0 | 0.2 | 0 | 0.0 | 0 | 15.8 | 0 | 34 | 36 | 0.0 | 139 |
| lvl_pd_clear10 **SEL** | 1532 (1054/478) | 22.0 | 211.6 | 34.4 | 1.15 | 22.3 | 6.0 | 0.2 | 0 | 0.0 | 0 | 14.4 | 0 | 33 | 40 | 0.0 | 150 |
| lvl_pd+pw_clear05 | 1537 (1062/475) | 21.9 | 199.7 | 39.3 | 1.14 | 29.1 | 6.0 | 0.1 | 0 | 0.0 | 0 | 14.8 | 0 | 33 | 41 | 0.0 | 142 |
| lvl_pd_clear05 | 1538 (1065/473) | 22.0 | 193.2 | 46.6 | 1.15 | 29.9 | 6.0 | 0.1 | 0 | 0.0 | 0 | 14.9 | 0 | 33 | 40 | 0.0 | 141 |
| lvl_pd+pw+sess_clear05 | 1536 (1061/475) | 21.9 | 184.7 | 39.3 | 1.14 | 28.8 | 6.0 | 0.1 | 0 | 0.0 | 0 | 14.8 | 0 | 32 | 41 | 0.0 | 142 |
| lvl_swing_clear10 | 1512 (1046/466) | 22.1 | 164.2 | 78.2 | 1.19 | 22.4 | 5.0 | 0.1 | 0 | 0.0 | 0 | 13.4 | 0 | 24 | 41 | 0.0 | 139 |

**DAXEUR 60m ATR10x1.5_fixed_3R**

| Filter | Tr (IS/HO) | WR% | IS% | HO% | PF | MaxDD% | MaxDay% | B5@1% | B12@1% | B5@0.5% | B12@0.5% | B5@3% | B12@3% | Streak | +Mon | Tick% | Wknd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 1338 (920/418) | 28.8 | 83.2 | 27.5 | 1.07 | 45.5 | 5.4 | 0.7 | 0 | 0.0 | 0 | 23.0 | 100 | 23 | 36 | 0.0 | 41 |
| lvl_pd_clear05 **SEL** | 1284 (878/406) | 29.0 | 146.9 | 5.0 | 1.08 | 40.7 | 7.2 | 0.3 | 0 | 0.0 | 0 | 21.6 | 0 | 20 | 34 | 0.0 | 40 |
| lvl_pw_clear10 | 1305 (899/406) | 29.0 | 139.4 | 8.9 | 1.08 | 42.5 | 5.3 | 0.4 | 0 | 0.0 | 0 | 22.4 | 100 | 21 | 36 | 0.0 | 40 |
| lvl_all_clear10 | 881 (639/242) | 30.2 | 118.4 | 15.1 | 1.13 | 25.5 | 4.8 | 0.0 | 0 | 0.0 | 0 | 14.5 | 100 | 15 | 32 | 0.0 | 49 |
| lvl_pd+pw_clear05 | 1276 (876/400) | 28.5 | 116.3 | -8.4 | 1.06 | 41.2 | 7.2 | 0.2 | 0 | 0.0 | 0 | 21.5 | 100 | 20 | 35 | 0.0 | 41 |
| lvl_swing_clear10 | 1270 (880/390) | 29.2 | 105.7 | 33.8 | 1.10 | 34.2 | 5.3 | 0.4 | 0 | 0.0 | 0 | 21.1 | 100 | 21 | 35 | 0.0 | 43 |

**ETHUSD 60m ATR13x4.0_trail**

| Filter | Tr (IS/HO) | WR% | IS% | HO% | PF | MaxDD% | MaxDay% | B5@1% | B12@1% | B5@0.5% | B12@0.5% | B5@3% | B12@3% | Streak | +Mon | Tick% | Wknd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 692 (485/207) | 35.4 | 125.2 | 49.0 | 1.34 | 21.1 | 7.5 | 0.2 | 0 | 0.0 | 0 | 4.1 | 100 | 12 | 34 | 0.0 | 132 |
| lvl_round_clear05 **SEL** | 481 (346/135) | 37.4 | 175.7 | 49.4 | 1.54 | 20.2 | 7.5 | 0.2 | 0 | 0.0 | 0 | 3.1 | 100 | 10 | 42 | 0.0 | 98 |
| X_htf_1h_rsi+lvl_round_clear05 | 481 (346/135) | 37.4 | 175.7 | 49.4 | 1.54 | 20.2 | 7.5 | 0.2 | 0 | 0.0 | 0 | 3.1 | 100 | 10 | 42 | 0.0 | 98 |
| X_htf_1h_ema50+lvl_round_clear05 | 474 (340/134) | 36.9 | 173.0 | 44.7 | 1.51 | 20.3 | 7.5 | 0.2 | 0 | 0.0 | 0 | 3.1 | 100 | 10 | 41 | 0.0 | 96 |
| lvl_round_clear10 | 332 (252/80) | 37.3 | 171.9 | 31.4 | 1.62 | 17.5 | 7.5 | 0.3 | 0 | 0.0 | 0 | 4.2 | 100 | 10 | 38 | 0.0 | 78 |
| X_htf_1h_rsi+lvl_round_clear10 | 332 (252/80) | 37.3 | 171.9 | 31.4 | 1.62 | 17.5 | 7.5 | 0.3 | 0 | 0.0 | 0 | 4.2 | 100 | 10 | 38 | 0.0 | 78 |

**ETHUSD 15m ATR12x5.0_trail**

| Filter | Tr (IS/HO) | WR% | IS% | HO% | PF | MaxDD% | MaxDay% | B5@1% | B12@1% | B5@0.5% | B12@0.5% | B5@3% | B12@3% | Streak | +Mon | Tick% | Wknd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 2007 (1379/628) | 34.1 | 175.4 | -13.4 | 1.06 | 33.5 | 5.2 | 0.1 | 0 | 0.0 | 0 | 11.8 | 100 | 14 | 34 | 0.0 | 559 |
| X_htf_1h_ema50+ichi_chikou+lvl_swing_clear05 **SEL** | 1233 (838/395) | 35.6 | 324.4 | -13.4 | 1.15 | 39.7 | 5.2 | 0.1 | 0 | 0.0 | 0 | 9.2 | 0 | 17 | 34 | 0.0 | 348 |
| X_htf_1h_ema50+lvl_swing_clear05 | 1278 (868/410) | 35.5 | 318.5 | -17.7 | 1.13 | 41.3 | 5.2 | 0.1 | 0 | 0.0 | 0 | 9.5 | 0 | 17 | 34 | 0.0 | 355 |
| X_ichi_chikou+lvl_swing_clear05 | 1783 (1231/552) | 34.3 | 265.2 | -26.9 | 1.07 | 45.4 | 5.2 | 0.2 | 0 | 0.0 | 0 | 10.4 | 0 | 15 | 37 | 0.0 | 504 |
| X_ichi_ltf_cloud+lvl_swing_clear05 | 1873 (1296/577) | 34.4 | 250.4 | -26.9 | 1.07 | 43.9 | 5.2 | 0.2 | 0 | 0.0 | 0 | 10.7 | 0 | 13 | 37 | 0.0 | 521 |
| lvl_swing_clear05 | 1886 (1306/580) | 34.6 | 247.4 | -21.4 | 1.08 | 39.8 | 5.2 | 0.2 | 0 | 0.0 | 0 | 10.7 | 100 | 13 | 35 | 0.0 | 524 |

### TASK 1 prop-compliance check

Rows below pass the realized 5% daily and 12% initial-balance limits at 1% risk, have PF > 1, positive holdout, and for ETHUSD have zero weekend trades. These are not necessarily the IS-best rows; they show every filter that survives the prop checks at 1% risk.

| Symbol | TF | Setup | Filter | Tr (IS/HO) | WR% | IS% | HO% | PF | MaxDD% | MaxDay% | B5@1% | B12@1% | B5@0.5% | B12@0.5% | B5@3% | B12@3% | Streak | +Mon | Tick% | Wknd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| DAXEUR | 15m | ATR20x3.5_fixed_3R_be1R | ichi_color | 1065 (739/326) | 20.7 | 25.3 | 30.6 | 1.08 | 42.7 | 4.4 | 0.0 | 0 | 0.0 | 0 | 9.6 | 100 | 33 | 34 | 0.0 | 102 |
| DAXEUR | 15m | ATR20x3.5_fixed_3R_be1R | lvl_all_target | 779 (539/240) | 20.9 | 25.6 | 20.4 | 1.10 | 27.6 | 3.4 | 0.0 | 0 | 0.0 | 0 | 7.7 | 100 | 22 | 29 | 0.0 | 39 |
| DAXEUR | 60m | ATR10x1.5_fixed_3R | lvl_all_clear10 | 881 (639/242) | 30.2 | 118.4 | 15.1 | 1.13 | 25.5 | 4.8 | 0.0 | 0 | 0.0 | 0 | 14.5 | 100 | 15 | 32 | 0.0 | 49 |
| DAXEUR | 60m | ATR10x1.5_fixed_3R | htf_struct_agree | 147 (104/43) | 29.9 | 10.8 | 6.1 | 1.15 | 12.2 | 2.2 | 0.0 | 0 | 0.0 | 0 | 4.3 | 100 | 9 | 29 | 0.0 | 5 |
| DAXEUR | 60m | ATR10x1.5_fixed_3R | X_htf_1h_struct+ema50+lvl_pd_clear05 | 327 (241/86) | 28.7 | 18.6 | 3.2 | 1.08 | 19.0 | 3.2 | 0.0 | 0 | 0.0 | 0 | 6.7 | 100 | 14 | 31 | 0.0 | 10 |
| DAXEUR | 60m | ATR10x1.5_fixed_3R | X_ichi_tk+lvl_pw_clear10 | 615 (432/183) | 28.3 | 27.8 | 1.9 | 1.05 | 32.1 | 3.1 | 0.0 | 0 | 0.0 | 0 | 8.2 | 100 | 13 | 30 | 0.0 | 18 |

**TASK 1 verdict.** No filter makes the ATR scalp reliably prop-usable. Every IS-selected row fails at least one SGB check at 1% risk (DAXEUR 15m and 60m selected rows have daily 5% breach rates of 0.2-0.3%; ETHUSD rows still contain weekend trades; ETHUSD 15m selected has negative holdout). A small number of non-selected rows survive the closed-trade checks at 1% risk: DAXEUR 60m `lvl_all_clear10` (IS +118.4%, HO +15.1%, PF 1.13, maxDD 25.5%, max day 4.8%, 0% daily/total breach at 0.5% and 1%, but 14.5% daily-breach and 100% 12%-breach at 3%) and DAXEUR 15m `ichi_color` (IS +25.3%, HO +30.6%, PF 1.08, maxDD 42.7%, max day 4.4%). The 4.8% worst day has almost no buffer below the 5% limit and would likely breach on intrabar mark-to-market, so these are marginal at 0.5-1% risk and not acceptable at 3%. ETHUSD fails the no-crypto-weekend rule unless weekends are explicitly excluded; after excluding weekends the ETHUSD 60m round-number variants still have a 0.3-0.4% daily-breach rate at 1%. At 3% risk every ETHUSD row with at least 30 IS trades has a nonzero 5% daily-breach rate, and 94 of 162 also hit the 12% total-loss limit.

## TASK 2 - NDXUSD 1m SP2L + BTB combo

Setup: BTB `A_base` structure (S=5, spike 1.0 ATR, retest window 24, leg lookback 12) and SP2L `B_tight` structure (S=3, spike 1.0 ATR, retest window 12, leg lookback 8) are generated by `btb_engine.gen_events` and merged into one event stream ("SP2L+BTB"), one position at a time. Entry at trigger-bar close, stop-first on every bar, costs as in the earlier studies (NDX spread 1.5 index points, no commission, no leverage cap), swap 0.015%/day. Target modes: fixed 1R, fixed 2R, fixed 3R, momentum target 3R if ADX>=25 and +DI>-DI else 1R (`mom_adx`), 3R if the spike leg is strong and the pullback is shallow (`mom_leg`), either (`mom_either`), and half at 1R then stop to break-even, rest at 3R (`half_1R_BE_3R`). The custom simulator in `prop_engine.sim_events` reproduces the BTB stop-first/partial rules and adds fixed 2R.

Configurations tested in TASK 2: **651** (21 unfiltered baseline rows: 3 setups x 7 targets; plus 7 targets x 90 filter variants including IS-selected cross-family combinations = 651 total). Full table: `results/prop_ndx_filters.csv`.

### Unfiltered baselines (all 3 setups x 7 targets)

| Setup | Target | Filter | Tr (IS/HO) | WR% | IS% | HO% | PF | MaxDD% | MaxDay% | B5@1% | B12@1% | B5@0.5% | B12@0.5% | B5@3% | B12@3% | Streak | +Mon | Tick% | Wknd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BTB_only | fixed_1R | baseline | 2224 (2224/0) | 48.9 | -95.0 | 0.0 | 0.83 | 95.5 | 13.9 | 25.9 | 100 | 4.0 | 100 | 63.2 | 100 | 10 | 0 | 0.0 | 30 |
| BTB_only | fixed_2R | baseline | 3919 (3919/0) | 33.9 | -95.0 | 0.0 | 0.91 | 95.6 | 16.6 | 15.3 | 100 | 1.0 | 100 | 50.9 | 100 | 21 | 8 | 0.0 | 63 |
| BTB_only | fixed_3R | baseline | 2246 (2246/0) | 24.1 | -95.0 | 0.0 | 0.84 | 95.6 | 13.6 | 17.2 | 100 | 0.7 | 100 | 48.1 | 100 | 25 | 4 | 0.0 | 37 |
| BTB_only | mom_adx | baseline | 2799 (2799/0) | 36.6 | -95.1 | 0.0 | 0.86 | 95.6 | 13.8 | 18.6 | 100 | 2.0 | 100 | 51.3 | 100 | 14 | 3 | 0.0 | 42 |
| BTB_only | mom_leg | baseline | 2303 (2303/0) | 27.2 | -95.0 | 0.0 | 0.83 | 95.5 | 13.6 | 15.8 | 100 | 0.9 | 100 | 49.3 | 100 | 19 | 4 | 0.0 | 34 |
| BTB_only | mom_either | baseline | 2293 (2293/0) | 25.9 | -95.0 | 0.0 | 0.84 | 95.6 | 13.6 | 16.6 | 100 | 0.9 | 100 | 47.6 | 100 | 19 | 4 | 0.0 | 36 |
| BTB_only | half_1R_BE_3R | baseline | 3103 (3103/0) | 49.3 | -95.0 | 0.0 | 0.84 | 95.5 | 12.7 | 12.2 | 100 | 0.5 | 100 | 46.1 | 100 | 13 | 3 | 0.0 | 45 |
| SP2L_only | fixed_1R | baseline | 2133 (2133/0) | 48.9 | -95.0 | 0.0 | 0.80 | 95.4 | 16.5 | 36.8 | 100 | 10.4 | 100 | 65.6 | 100 | 9 | 0 | 0.0 | 24 |
| SP2L_only | fixed_2R | baseline | 2425 (2425/0) | 33.6 | -95.0 | 0.0 | 0.86 | 95.8 | 14.4 | 23.5 | 100 | 2.9 | 100 | 59.6 | 100 | 16 | 1 | 0.0 | 43 |
| SP2L_only | fixed_3R | baseline | 3545 (3545/0) | 25.8 | -95.0 | 0.0 | 0.93 | 96.3 | 16.5 | 20.4 | 100 | 2.8 | 100 | 56.0 | 100 | 27 | 7 | 0.0 | 61 |
| SP2L_only | mom_adx | baseline | 3870 (3870/0) | 37.9 | -95.0 | 0.0 | 0.90 | 95.8 | 18.8 | 18.5 | 100 | 3.0 | 100 | 54.1 | 100 | 17 | 5 | 0.0 | 64 |
| SP2L_only | mom_leg | baseline | 2179 (2179/0) | 29.8 | -95.0 | 0.0 | 0.85 | 95.8 | 13.6 | 21.5 | 100 | 2.8 | 100 | 55.1 | 100 | 20 | 2 | 0.0 | 31 |
| SP2L_only | mom_either | baseline | 3430 (3430/0) | 28.5 | -95.0 | 0.0 | 0.90 | 95.8 | 16.0 | 21.2 | 100 | 2.0 | 100 | 55.1 | 100 | 22 | 6 | 0.0 | 53 |
| SP2L_only | half_1R_BE_3R | baseline | 2911 (2911/0) | 49.5 | -95.0 | 0.0 | 0.84 | 95.5 | 16.6 | 16.8 | 100 | 2.9 | 100 | 51.5 | 100 | 8 | 2 | 0.0 | 32 |
| SP2L+BTB | fixed_1R | baseline | 2259 (2259/0) | 49.0 | -95.0 | 0.0 | 0.82 | 95.4 | 16.0 | 27.3 | 100 | 4.5 | 100 | 66.2 | 100 | 8 | 0 | 0.0 | 25 |
| SP2L+BTB | fixed_2R | baseline | 3994 (3994/0) | 34.1 | -95.0 | 0.0 | 0.90 | 95.5 | 14.9 | 17.0 | 100 | 1.3 | 100 | 51.4 | 100 | 16 | 7 | 0.0 | 63 |
| SP2L+BTB | fixed_3R | baseline | 2639 (2639/0) | 24.8 | -95.1 | 0.0 | 0.86 | 95.8 | 14.4 | 17.9 | 100 | 1.4 | 100 | 48.9 | 100 | 19 | 8 | 0.0 | 45 |
| SP2L+BTB | mom_adx | baseline | 3215 (3215/0) | 36.7 | -95.0 | 0.0 | 0.89 | 95.7 | 16.3 | 18.8 | 100 | 1.7 | 100 | 49.6 | 100 | 14 | 6 | 0.0 | 50 |
| SP2L+BTB | mom_leg | baseline | 2732 (2732/0) | 28.0 | -95.0 | 0.0 | 0.86 | 95.6 | 14.4 | 19.1 | 100 | 1.2 | 100 | 48.9 | 100 | 17 | 5 | 0.0 | 42 |
| SP2L+BTB | mom_either | baseline | 2649 (2649/0) | 26.5 | -95.0 | 0.0 | 0.86 | 95.7 | 14.4 | 18.4 | 100 | 1.2 | 100 | 48.5 | 100 | 17 | 7 | 0.0 | 41 |
| SP2L+BTB | half_1R_BE_3R | baseline | 3241 (3241/0) | 49.8 | -95.0 | 0.0 | 0.82 | 95.4 | 14.7 | 11.2 | 100 | 1.2 | 100 | 46.9 | 100 | 12 | 3 | 0.0 | 35 |

The unfiltered NDX 1m event strategies lose about 95% of the account in the first half of IS and stop trading at the 5%-of-start equity floor; they never reach the holdout. Trade counts shown are all IS (HO = 0) for that reason.

### Best IS-selected rows per target (minimum 20 IS trades)

Each row is the best IS result across all filter variants for that target; **SEL** marks the chosen row. Filter names in this table omit the baseline prefix `SP2L+BTB`.

| Target | Filter | Tr (IS/HO) | WR% | IS% | HO% | PF | MaxDD% | MaxDay% | B5@1% | B12@1% | B5@0.5 | B12@0.5 | B5@3 | B12@3 | Streak | +Mon | Tick% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fixed_1R | X_ichi_cloud+color+lvl_sess_target **SEL** | 78 (78/0) | 50.0 | -5.7 | 0.0 | 0.87 | 10.0 | 2.5 | 0.0 | 0 | 0.0 | 0 | 3.3 | 100 | 5 | 5 | 0.0 |
| fixed_2R | X_ichi_color+tk+chikou+lvl_pw_target **SEL** | 159 (114/45) | 39.6 | 5.9 | 12.4 | 1.18 | 13.1 | 3.2 | 0.0 | 100 | 0.0 | 0 | 2.7 | 100 | 8 | 28 | 0.0 |
| fixed_3R | lvl_sess_target **SEL** | 142 (142/0) | 26.1 | -5.5 | 0.0 | 0.95 | 16.8 | 4.1 | 0.0 | 100 | 0.0 | 0 | 24.4 | 100 | 9 | 9 | 0.0 |
| mom_adx | lvl_sess_target **SEL** | 143 (143/0) | 37.1 | 6.0 | 0.0 | 1.06 | 17.8 | 3.1 | 0.0 | 0 | 0.0 | 0 | 18.8 | 100 | 9 | 10 | 0.0 |
| mom_leg | lvl_sess_target **SEL** | 142 (142/0) | 28.9 | -8.1 | 0.0 | 0.92 | 15.4 | 3.4 | 0.0 | 0 | 0.0 | 0 | 23.3 | 100 | 9 | 10 | 0.0 |
| mom_either | lvl_sess_target **SEL** | 142 (142/0) | 26.8 | -9.1 | 0.0 | 0.92 | 18.7 | 3.4 | 0.0 | 0 | 0.0 | 0 | 24.4 | 100 | 9 | 9 | 0.0 |
| half_1R_BE_3R | X_htf_5m_slope50+lvl_pw_target **SEL** | 235 (164/71) | 49.4 | -2.2 | -2.3 | 0.96 | 15.8 | 3.2 | 0.0 | 100 | 0.0 | 0 | 7.5 | 100 | 6 | 30 | 0.0 |

### Top IS rows per target (minimum 20 IS trades, selected marker)

**fixed_1R**

| Target | Filter | Tr (IS/HO) | WR% | IS% | HO% | PF | MaxDD% | MaxDay% | B5@1% | B12@1% | B5@0.5 | B12@0.5 | B5@3 | B12@3 | Streak | +Mon | Tick% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fixed_1R | X_ichi_cloud+color+lvl_sess_target **SEL** | 78 (78/0) | 50.0 | -5.7 | 0.0 | 0.87 | 10.0 | 2.5 | 0.0 | 0 | 0.0 | 0 | 3.3 | 100 | 5 | 5 | 0.0 |
| fixed_1R | X_ichi_cloud+color+lvl_pw_target | 173 (121/52) | 49.7 | -8.0 | -5.4 | 0.85 | 14.1 | 3.2 | 0.0 | 100 | 0.0 | 0 | 3.8 | 100 | 5 | 22 | 0.0 |
| fixed_1R | X_ichi_htf_15m_cloud+lvl_sess_target | 74 (74/0) | 45.9 | -10.6 | 0.0 | 0.75 | 12.1 | 2.5 | 0.0 | 0 | 0.0 | 0 | 5.4 | 100 | 5 | 4 | 0.0 |
| fixed_1R | X_htf_15m_ema50+ema200+lvl_sess_target | 85 (85/0) | 44.7 | -13.5 | 0.0 | 0.72 | 14.7 | 2.5 | 0.0 | 100 | 0.0 | 0 | 6.8 | 100 | 6 | 4 | 0.0 |
| fixed_1R | X_ichi_htf_15m_cloud+lvl_pw_target | 221 (146/75) | 47.1 | -14.1 | -13.0 | 0.77 | 26.0 | 3.2 | 0.0 | 100 | 0.0 | 100 | 7.0 | 100 | 5 | 24 | 0.0 |

**fixed_2R**

| Target | Filter | Tr (IS/HO) | WR% | IS% | HO% | PF | MaxDD% | MaxDay% | B5@1% | B12@1% | B5@0.5 | B12@0.5 | B5@3 | B12@3 | Streak | +Mon | Tick% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fixed_2R | X_ichi_color+tk+chikou+lvl_pw_target **SEL** | 159 (114/45) | 39.6 | 5.9 | 12.4 | 1.18 | 13.1 | 3.2 | 0.0 | 100 | 0.0 | 0 | 2.7 | 100 | 8 | 28 | 0.0 |
| fixed_2R | X_ichi_cloud+tk+lvl_pw_target | 244 (175/69) | 36.9 | 3.8 | 3.7 | 1.05 | 15.5 | 3.2 | 0.0 | 100 | 0.0 | 0 | 8.7 | 100 | 8 | 30 | 0.0 |
| fixed_2R | X_ichi_color+tk+chikou+lvl_sess_target | 65 (65/0) | 33.8 | -1.3 | 0.0 | 0.97 | 10.8 | 2.1 | 0.0 | 0 | 0.0 | 0 | 3.6 | 0 | 6 | 7 | 0.0 |
| fixed_2R | X_htf_15m_struct+lvl_sess_target | 52 (52/0) | 32.7 | -5.1 | 0.0 | 0.86 | 7.9 | 2.2 | 0.0 | 0 | 0.0 | 0 | 4.5 | 100 | 7 | 7 | 0.0 |
| fixed_2R | X_ichi_cloud+tk+lvl_sess_target | 103 (103/0) | 31.1 | -10.9 | 0.0 | 0.85 | 14.7 | 3.1 | 0.0 | 0 | 0.0 | 0 | 18.1 | 100 | 8 | 9 | 0.0 |

**fixed_3R**

| Target | Filter | Tr (IS/HO) | WR% | IS% | HO% | PF | MaxDD% | MaxDay% | B5@1% | B12@1% | B5@0.5 | B12@0.5 | B5@3 | B12@3 | Streak | +Mon | Tick% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fixed_3R | lvl_sess_target **SEL** | 142 (142/0) | 26.1 | -5.5 | 0.0 | 0.95 | 16.8 | 4.1 | 0.0 | 100 | 0.0 | 0 | 24.4 | 100 | 9 | 9 | 0.0 |
| fixed_3R | X_ichi_cloud+htf_1h_cloud+lvl_pw_target | 215 (145/70) | 26.0 | -9.5 | -0.7 | 0.94 | 18.9 | 4.2 | 0.0 | 100 | 0.0 | 0 | 12.6 | 100 | 11 | 28 | 0.0 |
| fixed_3R | X_htf_ema200_15m+1h+lvl_sess_target | 71 (71/0) | 21.1 | -14.5 | 0.0 | 0.73 | 19.7 | 2.2 | 0.0 | 100 | 0.0 | 0 | 11.3 | 100 | 15 | 8 | 0.0 |
| fixed_3R | X_ichi_htf_1h_cloud+lvl_sess_target | 71 (71/0) | 21.1 | -14.8 | 0.0 | 0.73 | 18.1 | 3.3 | 0.0 | 100 | 0.0 | 0 | 14.0 | 100 | 15 | 6 | 0.0 |
| fixed_3R | X_ichi_cloud+htf_1h_cloud+lvl_sess_target | 57 (57/0) | 19.3 | -15.7 | 0.0 | 0.66 | 18.3 | 3.3 | 0.0 | 100 | 0.0 | 0 | 11.4 | 100 | 13 | 6 | 0.0 |

**mom_adx**

| Target | Filter | Tr (IS/HO) | WR% | IS% | HO% | PF | MaxDD% | MaxDay% | B5@1% | B12@1% | B5@0.5 | B12@0.5 | B5@3 | B12@3 | Streak | +Mon | Tick% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mom_adx | lvl_sess_target **SEL** | 143 (143/0) | 37.1 | 6.0 | 0.0 | 1.06 | 17.8 | 3.1 | 0.0 | 0 | 0.0 | 0 | 18.8 | 100 | 9 | 10 | 0.0 |
| mom_adx | X_ichi_htf_5m_cloud+lvl_sess_target | 84 (84/0) | 33.3 | 2.0 | 0.0 | 1.03 | 17.1 | 2.5 | 0.0 | 0 | 0.0 | 0 | 8.5 | 0 | 9 | 7 | 0.0 |
| mom_adx | X_ichi_twist+lvl_sess_target | 20 (20/0) | 35.0 | -2.0 | 0.0 | 0.86 | 6.5 | 1.2 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 5 | 4 | 0.0 |
| mom_adx | X_htf_ema50_all+lvl_sess_target | 75 (75/0) | 30.7 | -2.1 | 0.0 | 0.96 | 14.2 | 2.5 | 0.0 | 0 | 0.0 | 0 | 11.3 | 0 | 8 | 7 | 0.0 |
| mom_adx | X_ichi_htf_5m_cloud+lvl_pw_target | 231 (160/71) | 38.1 | -4.3 | 10.0 | 1.04 | 12.6 | 3.2 | 0.0 | 0 | 0.0 | 0 | 10.3 | 100 | 8 | 23 | 0.0 |

**mom_leg**

| Target | Filter | Tr (IS/HO) | WR% | IS% | HO% | PF | MaxDD% | MaxDay% | B5@1% | B12@1% | B5@0.5 | B12@0.5 | B5@3 | B12@3 | Streak | +Mon | Tick% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mom_leg | lvl_sess_target **SEL** | 142 (142/0) | 28.9 | -8.1 | 0.0 | 0.92 | 15.4 | 3.4 | 0.0 | 0 | 0.0 | 0 | 23.3 | 100 | 9 | 10 | 0.0 |
| mom_leg | X_ichi_cloud+htf_1h_cloud+lvl_pw_target | 215 (145/70) | 30.2 | -9.1 | 0.3 | 0.94 | 17.1 | 4.2 | 0.0 | 100 | 0.0 | 0 | 11.0 | 100 | 11 | 25 | 0.0 |
| mom_leg | X_ichi_all6+lvl_pw_target | 32 (26/6) | 31.2 | -9.7 | 8.0 | 0.89 | 9.7 | 2.1 | 0.0 | 0 | 0.0 | 0 | 3.3 | 100 | 7 | 7 | 0.0 |
| mom_leg | X_ichi_cloud+htf_1h_cloud+lvl_sess_target | 57 (57/0) | 22.8 | -14.8 | 0.0 | 0.67 | 19.0 | 3.3 | 0.0 | 100 | 0.0 | 0 | 11.4 | 100 | 13 | 6 | 0.0 |
| mom_leg | X_htf_ema200_15m+1h+lvl_sess_target | 71 (71/0) | 23.9 | -15.3 | 0.0 | 0.71 | 23.0 | 2.2 | 0.0 | 100 | 0.0 | 0 | 13.2 | 100 | 15 | 7 | 0.0 |

**mom_either**

| Target | Filter | Tr (IS/HO) | WR% | IS% | HO% | PF | MaxDD% | MaxDay% | B5@1% | B12@1% | B5@0.5 | B12@0.5 | B5@3 | B12@3 | Streak | +Mon | Tick% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mom_either | lvl_sess_target **SEL** | 142 (142/0) | 26.8 | -9.1 | 0.0 | 0.92 | 18.7 | 3.4 | 0.0 | 0 | 0.0 | 0 | 24.4 | 100 | 9 | 9 | 0.0 |
| mom_either | X_ichi_cloud+htf_1h_cloud+lvl_pw_target | 215 (145/70) | 28.4 | -12.7 | 4.3 | 0.94 | 18.8 | 4.2 | 0.0 | 100 | 0.0 | 0 | 11.5 | 100 | 11 | 26 | 0.0 |
| mom_either | X_htf_ema200_15m+1h+lvl_sess_target | 71 (71/0) | 21.1 | -14.5 | 0.0 | 0.73 | 19.7 | 2.2 | 0.0 | 100 | 0.0 | 0 | 11.3 | 100 | 15 | 8 | 0.0 |
| mom_either | X_ichi_htf_1h_cloud+lvl_sess_target | 71 (71/0) | 21.1 | -14.8 | 0.0 | 0.73 | 18.1 | 3.3 | 0.0 | 100 | 0.0 | 0 | 14.0 | 100 | 15 | 6 | 0.0 |
| mom_either | X_ichi_cloud+htf_1h_cloud+lvl_sess_target | 57 (57/0) | 19.3 | -15.7 | 0.0 | 0.66 | 18.3 | 3.3 | 0.0 | 100 | 0.0 | 0 | 11.4 | 100 | 13 | 6 | 0.0 |

**half_1R_BE_3R**

| Target | Filter | Tr (IS/HO) | WR% | IS% | HO% | PF | MaxDD% | MaxDay% | B5@1% | B12@1% | B5@0.5 | B12@0.5 | B5@3 | B12@3 | Streak | +Mon | Tick% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| half_1R_BE_3R | X_htf_5m_slope50+lvl_pw_target **SEL** | 235 (164/71) | 49.4 | -2.2 | -2.3 | 0.96 | 15.8 | 3.2 | 0.0 | 100 | 0.0 | 0 | 7.5 | 100 | 6 | 30 | 0.0 |
| half_1R_BE_3R | X_ichi_all6+lvl_pw_target | 32 (26/6) | 46.9 | -3.9 | 4.6 | 1.03 | 5.9 | 1.3 | 0.0 | 0 | 0.0 | 0 | 0.0 | 100 | 3 | 11 | 0.0 |
| half_1R_BE_3R | X_ichi_kijun_side+lvl_sess_target | 142 (142/0) | 50.7 | -8.7 | 0.0 | 0.88 | 12.8 | 2.2 | 0.0 | 0 | 0.0 | 0 | 10.2 | 100 | 6 | 9 | 0.0 |
| half_1R_BE_3R | X_htf_5m_slope50+lvl_sess_target | 93 (93/0) | 46.2 | -11.8 | 0.0 | 0.77 | 13.2 | 2.5 | 0.0 | 0 | 0.0 | 0 | 6.5 | 100 | 7 | 7 | 0.0 |
| half_1R_BE_3R | lvl_sess_target | 152 (152/0) | 49.3 | -14.7 | 0.0 | 0.82 | 16.9 | 2.5 | 0.0 | 100 | 0.0 | 0 | 13.3 | 100 | 8 | 8 | 0.0 |

Holdout-positive rows with at least 20 IS trades (sorted by holdout): there are only two rows that also pass the 1% daily and 12% prop checks, and both are negative in IS: `mom_adx` with `X_ichi_htf_5m_cloud+lvl_pw_target` (IS -4.3%, HO +10.0%, PF 1.04, maxDD 12.6%, max day 3.2%), and `half_1R_BE_3R` with `X_ichi_all6+lvl_pw_target` (IS -3.9%, HO +4.6%, PF 1.03, maxDD 5.9%, max day 1.3%). All strongly positive holdout rows come from filters that lose 88-94% in IS and already hit the 12% total-loss limit, so they are not valid selections or evidence of an edge.

**TASK 2 verdict.** The NDXUSD 1m SP2L+BTB combination is not prop-usable. Unfiltered it loses ~95% in IS and breaches both the 5% daily and 12% total limits almost immediately. Filtering reduces trade count but the best IS-selected variants are flat-to-negative in IS, mostly stop trading before the holdout or fail the 12% limit, and none has a stable positive IS-to-holdout edge. The only two 1%-prop-safe rows lose in IS. No risk setting (0.5%, 1%, 3%) rescues it.

## Overall verdict for the SGB prop challenge

- **TASK 1 ATR scalp:** not good enough. The earlier profitable DAXEUR/ETHUSD configs have PF 1.06-1.34 and large drawdowns; the new filters improve some periods but no filter passes the SGB daily/12%/crypto-weekend rules out of sample at the IS-selected settings. The best closed-trade candidate is DAXEUR 60m `lvl_all_clear10` at 0.5-1% risk (daily breach 0%, 12% breach 0%, IS +118.4%, HO +15.1%, PF 1.13, maxDD 25.5%, worst day 4.8%). It is marginal, not robust: 4.8% is too close to the 5% limit, max consecutive losses 15, and 3% risk breaches the 12% limit (100%) and 5% daily limit (14.5% of days). Do not run 3% risk. If tested at all, use <=0.5-1% and a hard daily kill switch, and treat it as unproven because intrabar drawdown is not modeled.
- **TASK 2 NDX 1m SP2L+BTB:** not prop-usable at any tested risk. Baseline blows through both limits in IS; filters do not produce a positive IS-selected edge. Do not use.
- **Risk settings:** 3% risk breaches the 12% limit on 241 of 334 TASK 1 rows and 633 of 651 TASK 2 rows, and sharply raises daily breaches (for example selected DAXEUR rows reach 14-16% of days breaching 5%). 0.5% risk avoids the 5% daily and 12% total breaches for the best DAXEUR rows on closed trades but does not create an edge by itself. 1% risk is the maximum worth simulating, and only with an automated daily-loss stop and no crypto weekend trading.
- Tick-scalp rule: satisfied everywhere (`Tick% = 0.0`), because all trades last >= 1 minute. Crypto weekend rule: ETHUSD baseline/selected rows contain 98-559 weekend trades and violate the rule; only explicit no-weekend variants comply, and they still fail other prop checks.

## Files

- `results/REPORT_SCALP_FILTERS_PROP.md` - this report
- `results/prop_scalp_filters.csv` - all TASK 1 filter rows (334 rows)
- `results/prop_ndx_filters.csv` - all TASK 2 rows (651 rows)
- `python/prop_engine.py` - features, filters, event simulator, prop evaluator
- `python/run_prop.py` - runs both grids
- `python/make_report_prop.py` - builds this report

Total configurations tested: **985** (334 TASK 1 + 651 TASK 2), including baselines and IS-selected cross-family combinations.
