# BTB / SP2L ("Break-To-Breakout", "بک تو بریک") — Backtest Report

**Data:** same 1-minute Dukascopy bid bars as stage 1 (11 symbols, 2021-01-01..2025-12-30), resampled to 1m, 5m and 15m. **Costs and money management:** identical to stage 1/2 (half spread both sides, $4.20/lot round turn on EURUSD/XAUUSD/XAGUSD, 0.015% swap per day, 1:10 crypto leverage cap, 1% equity risk per trade, $10,000 per symbol/timeframe/config, stop trading below 5% of start equity). **Split:** IS 2021-01-01..2024-06-30, holdout 2024-07-01..2025-12-31. All selection uses IS only; holdout is reported, never used to choose.

## 1. Rules implemented (`python/btb_engine.py`, Pine v6: `pine/BTB_SP2L.pine`)

Long side; the short side is the mirror. All decisions use completed bars only (swing confirmed at s+S; HTF data uses only closed HTF bars; no look-ahead).

- **Swing level:** fractal swing high = bar s with high strictly above the S highs before and the S highs after; confirmed at bar s+S. Swing low mirrors.
- **Break / first leg:** bar b with close > level, close[b-1] <= level, close > open and range >= spike_atr x ATR14[b]; level = most recent confirmed swing high above close[b-1]. First-leg origin O = lowest low of bars b-leg_lookback..b.
- **Retest:** alive for retest_window bars from b+1; cancelled if a bar closes below level - invalid_atr x ATR14. First bar with low <= level + retest_tol x ATR14 touches the broken level; pullback extreme P = lowest low from b+1 on.
- **Trigger:** first bar t after the touch with high[t] > high[t-1] and no new low (low[t] >= P). A bar with a new low updates P and does not trigger. Entry at close[t].
- **Stop:** SL = min(O, P) - sl_buf x ATR14[t]; risk = entry - SL (at least the spread).
- **Exits (from bar t+1, intrabar):** stop is checked first when a bar touches both stop and target; stop gap fill = min(open, stop) (long), target gap fill = max(open, target) (long). Modes: `fixed_1R`, `fixed_3R`, `mom_adx`, `mom_leg`, `mom_either` (3R if strong else 1R), `half_mom_adx`, `half_mom_leg`, `half_fixed3R` (50% at 1R then stop to break-even, rest at 3R; when not strong the half-momentum modes take all at 1R).
- **Momentum-strong definitions:** `strong_adx` = ADX14[t] >= 25 and +DI > -DI (short: -DI > +DI); `strong_leg` = |close[b] - O| >= 2.0 x ATR14[b] and pullback depth (high[b] - P for long) <= 0.5 x leg size; `strong_either` = strong_adx or strong_leg.
- **Filter HTF strict:** HTF fractal (lookback 2) up when the last two confirmed HTF swing highs and last two confirmed HTF swing lows are both higher, down when both lower, else neutral. Long only when up, short only when down. HTF = 1h on 1m charts, 4h on 5m and 15m charts, using only closed HTF bars.
- **Filter HTF EMA:** HTF close above (long) / below (short) EMA50 of the last closed HTF bar.
- **Filter first-leg origin:** O within 1.0 or 0.5 x ATR14[b] of a confirmed swing low from the last 120 bars (short: swing high) or of the previous UTC day low (short: high).
- **Filter clear path:** no confirmed swing high with a level in (entry, entry+risk] from the last 200 bars (short: no swing low in [entry-risk, entry)). 1R target used for the check.
- **Sessions (UTC trigger close):** all; London 07:00-16:00; NY open 13:30-17:00; skip Asia (no entry 00:00-07:00); skip Friday; skip Monday.
- **Structures:** A_base S=5, spike 1.0 ATR, retest window 24, leg lookback 12, tol 0.25, invalid 0.5, stop buffer 0.10; B_tight S=3, window 12, leg 8; C_wide S=8, spike 1.25 ATR, window 40, leg 16, tol 0.35, invalid 0.75; buffers otherwise equal.
- **No overlap:** one position per symbol/timeframe/config. A new signal is skipped while a position is open; a signal at the exit-bar close is allowed. If a new break appears before the old setup finishes, the newer break replaces it.

**Alternatives tested:** 3 structures x 8 targets x 3 HTF options x 3 origin options x 2 path options x 6 session options = 2,592 per symbol/timeframe; x 33 symbol/timeframes = **85,536 grid backtests**. Weekly mode (base structure): 864 parameter/filter/session candidates simulated per symbol/timeframe (28,512 candidate runs) and one selection per week from week 5 on (~8,500 weekly selections). Stage 1-2 had 61,332 backtests; with this stage the total is **146,868 grid backtests** plus the weekly candidate/selection runs.

## 2. Baseline: base structure, no filters, all sessions

**2a. Fixed 1R target (the note's "first 1:1"), per symbol and timeframe.**

| Symbol | TF | Trades | WR % | Net % | IS % | Holdout % | PF | Max DD % | Pos. months |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| NDXUSD | 1m | 2224 | 48.9 | -95.0% | -95.0% | +0.0% | 0.83 | 95.5 | 0/60 |
| NDXUSD | 5m | 3401 | 51.6 | -42.7% | -48.9% | +12.1% | 0.97 | 53.2 | 32/60 |
| NDXUSD | 15m | 1276 | 52.5 | +16.0% | +19.2% | -2.7% | 1.02 | 20.7 | 31/60 |
| DJIUSD | 1m | 1535 | 47.6 | -95.1% | -95.1% | +0.0% | 0.67 | 95.1 | 0/60 |
| DJIUSD | 5m | 3337 | 49.7 | -93.8% | -89.4% | -41.7% | 0.87 | 94.7 | 15/60 |
| DJIUSD | 15m | 1230 | 50.5 | -41.6% | -36.3% | -8.3% | 0.91 | 49.9 | 29/60 |
| ETHUSD | 1m | 1931 | 48.8 | -95.0% | -95.0% | +0.0% | 0.73 | 95.0 | 0/60 |
| ETHUSD | 5m | 2667 | 48.7 | -95.0% | -95.0% | +0.0% | 0.83 | 95.2 | 6/60 |
| ETHUSD | 15m | 1693 | 48.9 | -69.9% | -71.0% | +3.6% | 0.83 | 75.0 | 21/60 |
| BRNUSD | 1m | 1275 | 50.9 | -95.0% | -95.0% | +0.0% | 0.61 | 95.2 | 0/60 |
| BRNUSD | 5m | 2483 | 49.1 | -95.0% | -93.5% | -24.0% | 0.78 | 95.1 | 5/60 |
| BRNUSD | 15m | 1177 | 45.8 | -82.1% | -71.0% | -38.1% | 0.76 | 83.1 | 14/60 |
| XAUUSD | 1m | 1117 | 45.1 | -95.0% | -95.0% | +0.0% | 0.58 | 95.3 | 0/60 |
| XAUUSD | 5m | 3136 | 50.5 | -91.0% | -92.4% | +19.2% | 0.79 | 94.9 | 17/60 |
| XAUUSD | 15m | 1243 | 47.6 | -73.7% | -65.0% | -25.0% | 0.81 | 76.2 | 21/60 |
| SPXUSD | 1m | 1455 | 48.2 | -95.1% | -95.1% | +0.0% | 0.70 | 95.4 | 0/60 |
| SPXUSD | 5m | 3422 | 51.3 | -85.6% | -87.3% | +13.6% | 0.88 | 89.6 | 21/60 |
| SPXUSD | 15m | 1358 | 48.0 | -74.7% | -59.5% | -37.5% | 0.82 | 77.5 | 16/60 |
| DAXEUR | 1m | 2607 | 50.1 | -95.0% | -95.0% | +0.0% | 0.84 | 95.1 | 0/60 |
| DAXEUR | 5m | 3479 | 50.5 | -81.3% | -80.0% | -6.5% | 0.91 | 84.7 | 22/60 |
| DAXEUR | 15m | 1343 | 50.8 | -33.4% | -17.6% | -19.2% | 0.94 | 36.4 | 23/60 |
| XAGUSD | 1m | 609 | 43.0 | -95.0% | -95.0% | +0.0% | 0.41 | 95.0 | 0/60 |
| XAGUSD | 5m | 1047 | 48.7 | -95.0% | -95.0% | +0.0% | 0.59 | 95.0 | 0/60 |
| XAGUSD | 15m | 1249 | 49.7 | -85.5% | -79.0% | -30.9% | 0.71 | 87.3 | 17/60 |
| DSHUSD | 1m | 6639 | 49.6 | -95.0% | -95.0% | +0.0% | 0.93 | 95.3 | 2/60 |
| DSHUSD | 5m | 2929 | 46.6 | -95.0% | -94.2% | -13.7% | 0.87 | 95.1 | 18/60 |
| DSHUSD | 15m | 1232 | 46.3 | -84.5% | -83.6% | -5.3% | 0.80 | 86.1 | 23/60 |
| LTCUSD | 1m | 3152 | 47.7 | -95.0% | -95.0% | +0.0% | 0.79 | 95.1 | 0/60 |
| LTCUSD | 5m | 2471 | 46.7 | -95.0% | -93.6% | -22.0% | 0.82 | 95.2 | 8/60 |
| LTCUSD | 15m | 1406 | 47.5 | -71.3% | -63.9% | -20.4% | 0.83 | 72.9 | 22/60 |
| EURUSD | 1m | 763 | 44.7 | -95.0% | -95.0% | +0.0% | 0.43 | 95.0 | 0/60 |
| EURUSD | 5m | 1739 | 48.9 | -95.0% | -95.0% | +0.0% | 0.72 | 95.2 | 3/60 |
| EURUSD | 15m | 1214 | 47.9 | -85.7% | -75.2% | -42.3% | 0.71 | 86.2 | 14/60 |

Pooled fixed-1R baseline over 33 symbol/timeframes: IS sum R **-6,672.0R**, holdout sum R **-303.0R**; 1/33 positive in IS, 0/33 positive in both periods. The unmodified setup loses after spread, commission and swap on almost every symbol and timeframe.

**2b. Base structure, no filters, all sessions: IS-best target per symbol/timeframe** (target chosen by IS sum R only).

| Symbol | TF | Target (IS-best) | Trades | WR % | IS % | Holdout % | PF | Max DD % | Pos. months |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| NDXUSD | 1m | `fixed_3R` | 2246 | 24.1 | -95.0% | +0.0% | 0.84 | 95.6 | 4/60 |
| NDXUSD | 5m | `mom_either` | 1103 | 28.5 | +16.5% | -30.3% | 0.98 | 53.2 | 30/60 |
| NDXUSD | 15m | `half_mom_adx` | 700 | 52.4 | +59.5% | -28.6% | 1.03 | 32.7 | 32/60 |
| DJIUSD | 1m | `mom_leg` | 2094 | 27.6 | -95.0% | +0.0% | 0.81 | 95.1 | 2/60 |
| DJIUSD | 5m | `fixed_3R` | 1092 | 25.9 | -60.0% | +7.0% | 0.89 | 67.4 | 24/60 |
| DJIUSD | 15m | `fixed_1R` | 1230 | 50.5 | -36.3% | -8.3% | 0.91 | 49.9 | 29/60 |
| ETHUSD | 1m | `fixed_3R` | 3333 | 25.9 | -95.0% | +0.0% | 0.90 | 95.4 | 7/60 |
| ETHUSD | 5m | `mom_leg` | 1754 | 29.5 | -57.5% | -0.7% | 0.93 | 73.9 | 23/60 |
| ETHUSD | 15m | `fixed_3R` | 666 | 27.0 | -18.2% | +31.9% | 1.02 | 43.6 | 31/60 |
| BRNUSD | 1m | `mom_either` | 1423 | 28.5 | -95.0% | +0.0% | 0.79 | 95.5 | 2/60 |
| BRNUSD | 5m | `mom_adx` | 1498 | 35.1 | -73.7% | -53.1% | 0.85 | 88.6 | 19/60 |
| BRNUSD | 15m | `fixed_3R` | 431 | 24.8 | -18.0% | -21.1% | 0.89 | 49.3 | 25/60 |
| XAUUSD | 1m | `mom_adx` | 1341 | 35.9 | -95.0% | +0.0% | 0.70 | 95.2 | 0/60 |
| XAUUSD | 5m | `fixed_3R` | 1034 | 27.0 | -36.1% | -1.1% | 0.93 | 56.0 | 24/60 |
| XAUUSD | 15m | `mom_adx` | 544 | 37.3 | -29.9% | +37.8% | 0.99 | 47.0 | 29/60 |
| SPXUSD | 1m | `mom_leg` | 1148 | 26.8 | -95.0% | +0.0% | 0.71 | 95.1 | 1/60 |
| SPXUSD | 5m | `half_mom_leg` | 1752 | 51.5 | -60.3% | -14.4% | 0.88 | 67.0 | 23/60 |
| SPXUSD | 15m | `mom_either` | 462 | 27.7 | -20.6% | -13.1% | 0.90 | 34.1 | 31/60 |
| DAXEUR | 1m | `fixed_3R` | 2950 | 25.6 | -95.0% | +0.0% | 0.91 | 96.4 | 9/60 |
| DAXEUR | 5m | `mom_leg` | 1245 | 29.2 | -46.1% | +7.3% | 0.95 | 63.4 | 23/60 |
| DAXEUR | 15m | `half_fixed3R` | 693 | 52.5 | +7.0% | +5.7% | 1.04 | 27.7 | 31/60 |
| XAGUSD | 1m | `fixed_3R` | 599 | 23.2 | -95.0% | +0.0% | 0.51 | 95.0 | 0/60 |
| XAGUSD | 5m | `mom_leg` | 794 | 26.2 | -95.0% | +0.0% | 0.68 | 95.5 | 3/60 |
| XAGUSD | 15m | `fixed_3R` | 418 | 26.1 | -30.3% | -15.0% | 0.86 | 58.1 | 26/60 |
| DSHUSD | 1m | `mom_adx` | 6707 | 38.2 | -96.4% | +0.0% | 1.00 | 99.9 | 14/60 |
| DSHUSD | 5m | `mom_adx` | 1759 | 36.8 | +38.1% | -38.2% | 0.99 | 83.7 | 29/60 |
| DSHUSD | 15m | `fixed_3R` | 471 | 23.1 | -37.1% | -3.9% | 0.87 | 44.9 | 29/60 |
| LTCUSD | 1m | `fixed_3R` | 1807 | 22.4 | -95.0% | +0.0% | 0.80 | 95.2 | 1/60 |
| LTCUSD | 5m | `fixed_3R` | 1381 | 23.0 | -77.2% | -50.4% | 0.82 | 90.0 | 19/60 |
| LTCUSD | 15m | `half_fixed3R` | 890 | 48.3 | -43.9% | -18.0% | 0.84 | 57.4 | 23/60 |
| EURUSD | 1m | `fixed_3R` | 779 | 24.1 | -95.0% | +0.0% | 0.68 | 95.1 | 0/60 |
| EURUSD | 5m | `mom_either` | 1028 | 25.8 | -89.3% | -49.2% | 0.71 | 95.1 | 20/60 |
| EURUSD | 15m | `mom_adx` | 591 | 36.9 | -31.2% | -35.5% | 0.85 | 62.0 | 21/60 |

IS-best target per config: 4/33 positive in IS, 1/33 positive in both periods. Target choice alone does not make the base setup profitable.

## 3. Filter tests (structure A, all sessions, fixed 1R target, pooled over 33 configs)

| HTF | Origin | Path | Trades | IS sum R | Holdout sum R | IS+ | Both+ |
|---|---|---|---:|---:|---:|---:|---:|
| strict | near0.5 | clear | 23417 | -3,152.0 | -342.8 | 1/33 | 1/33 |
| strict | near1.0 | clear | 25114 | -3,397.8 | -390.4 | 2/33 | 2/33 |
| strict | none | clear | 29399 | -4,003.5 | -456.7 | 1/33 | 1/33 |
| strict | near0.5 | none | 42501 | -4,136.5 | -559.7 | 1/33 | 0/33 |
| ema | near0.5 | clear | 33738 | -4,153.5 | -437.0 | 1/33 | 0/33 |
| ema | near1.0 | clear | 35932 | -4,333.2 | -458.2 | 0/33 | 0/33 |
| none | near0.5 | clear | 42522 | -4,723.8 | -412.0 | 1/33 | 0/33 |
| ema | none | clear | 39927 | -4,731.9 | -358.9 | 0/33 | 0/33 |
| none | near1.0 | clear | 44523 | -4,904.8 | -409.7 | 1/33 | 0/33 |
| none | none | clear | 49894 | -5,229.3 | -425.4 | 1/33 | 0/33 |
| strict | near1.0 | none | 42994 | -5,237.2 | -607.4 | 1/33 | 0/33 |
| strict | none | none | 46028 | -5,558.5 | -564.8 | 1/33 | 0/33 |
| ema | near0.5 | none | 53470 | -5,564.3 | -599.4 | 0/33 | 0/33 |
| ema | near1.0 | none | 55846 | -5,842.8 | -554.1 | 0/33 | 0/33 |
| ema | none | none | 59960 | -6,135.0 | -551.2 | 1/33 | 0/33 |
| none | near0.5 | none | 62288 | -6,341.5 | -434.5 | 0/33 | 0/33 |
| none | near1.0 | none | 64857 | -6,485.8 | -390.9 | 1/33 | 0/33 |
| none | none | none | 67839 | -6,672.0 | -303.0 | 1/33 | 0/33 |

Baseline pooled IS sum R is -6,672.0R. Every filter setting is still deeply negative in IS; the least-negative setting is `strict / near0.5 / clear` at -3,152.0R IS. Filters reduce the number of trades and the size of the loss (HTF strict and origin filters cut IS loss roughly in half) but no filter makes the pooled fixed-1R setup positive.

Filters were also combined with the other target modes and with sessions: the best pooled filter x session cell at fixed 1R is `strict / near0.5 / clear + ny_open` at IS -472.0R (holdout -127.5R, 8/33 positive IS, 4/33 both). No filter, pair or filter x session cell is positive pooled across the 33 configs.

**3b. Best filter setting (structure A, fixed 1R, all sessions) per symbol and timeframe, chosen by IS sum R.**

| Symbol | TF | HTF / Origin / Path (IS-best) | Trades | IS % | Holdout % | PF | Max DD % | Pos. months |
|---|---|---|---:|---:|---:|---:|---:|---:|
| NDXUSD | 1m | strict / near0.5 / clear | 2229 | -72.3% | -16.4% | 0.86 | 78.3 | 21/60 |
| NDXUSD | 5m | ema / near0.5 / none | 2384 | -0.1% | -20.6% | 0.98 | 41.3 | 30/60 |
| NDXUSD | 15m | none / none / none | 1276 | +19.2% | -2.7% | 1.02 | 20.7 | 31/60 |
| DJIUSD | 1m | ema / near1.0 / clear | 2428 | -95.0% | +0.0% | 0.78 | 95.2 | 3/60 |
| DJIUSD | 5m | ema / near0.5 / clear | 1026 | -22.8% | -11.6% | 0.93 | 38.5 | 23/60 |
| DJIUSD | 15m | ema / near1.0 / clear | 429 | -0.9% | +5.6% | 1.02 | 14.2 | 26/60 |
| ETHUSD | 1m | ema / near0.5 / none | 3986 | -95.0% | +0.0% | 0.84 | 95.4 | 2/60 |
| ETHUSD | 5m | strict / near1.0 / clear | 665 | -44.5% | -3.8% | 0.81 | 49.5 | 19/60 |
| ETHUSD | 15m | ema / none / clear | 550 | -14.2% | +5.9% | 0.96 | 22.0 | 25/60 |
| BRNUSD | 1m | strict / near0.5 / clear | 1322 | -94.2% | -14.9% | 0.62 | 95.1 | 5/60 |
| BRNUSD | 5m | strict / near0.5 / clear | 507 | -36.2% | -13.6% | 0.80 | 46.6 | 21/60 |
| BRNUSD | 15m | strict / none / clear | 272 | -21.0% | -11.3% | 0.77 | 32.0 | 22/60 |
| XAUUSD | 1m | none / near1.0 / clear | 1300 | -95.0% | +0.0% | 0.63 | 95.1 | 0/60 |
| XAUUSD | 5m | strict / near0.5 / clear | 577 | -33.3% | +4.2% | 0.87 | 41.3 | 27/60 |
| XAUUSD | 15m | ema / near0.5 / clear | 384 | -2.1% | +14.7% | 1.07 | 15.4 | 26/60 |
| SPXUSD | 1m | strict / near0.5 / clear | 1913 | -90.0% | -27.1% | 0.71 | 93.2 | 17/60 |
| SPXUSD | 5m | ema / near0.5 / clear | 1026 | +2.9% | -17.6% | 0.97 | 34.5 | 27/60 |
| SPXUSD | 15m | ema / none / clear | 594 | -12.7% | -0.9% | 0.95 | 23.0 | 29/60 |
| DAXEUR | 1m | strict / near0.5 / clear | 2066 | -76.2% | -46.5% | 0.83 | 88.9 | 15/60 |
| DAXEUR | 5m | strict / near0.5 / clear | 554 | -19.4% | +0.2% | 0.92 | 30.9 | 22/60 |
| DAXEUR | 15m | none / near1.0 / none | 1208 | -2.3% | -6.9% | 0.98 | 32.1 | 28/60 |
| XAGUSD | 1m | ema / near0.5 / none | 595 | -95.0% | +0.0% | 0.38 | 95.0 | 0/60 |
| XAGUSD | 5m | strict / near0.5 / clear | 556 | -72.7% | -33.7% | 0.51 | 82.4 | 11/60 |
| XAGUSD | 15m | strict / near0.5 / clear | 215 | -26.3% | -2.5% | 0.72 | 31.3 | 25/60 |
| DSHUSD | 1m | strict / near0.5 / none | 3893 | -98.4% | +0.0% | 1.00 | 100.0 | 16/60 |
| DSHUSD | 5m | none / near1.0 / clear | 1474 | -57.6% | -12.8% | 0.90 | 65.5 | 24/60 |
| DSHUSD | 15m | none / none / clear | 607 | +7.7% | -17.8% | 0.97 | 41.5 | 24/60 |
| LTCUSD | 1m | strict / near0.5 / clear | 760 | -60.8% | -37.8% | 0.73 | 77.8 | 18/60 |
| LTCUSD | 5m | strict / near0.5 / clear | 373 | -29.6% | -10.7% | 0.79 | 44.8 | 24/60 |
| LTCUSD | 15m | strict / near1.0 / clear | 251 | -7.3% | -16.8% | 0.82 | 25.9 | 23/60 |
| EURUSD | 1m | strict / near0.5 / clear | 1066 | -95.0% | +0.0% | 0.54 | 95.0 | 2/60 |
| EURUSD | 5m | strict / near0.5 / clear | 531 | -57.5% | -31.9% | 0.65 | 71.7 | 15/60 |
| EURUSD | 15m | ema / near1.0 / clear | 427 | -22.1% | -14.3% | 0.83 | 36.6 | 22/60 |

With the IS-best single filter setting, 3/33 configs are positive in IS and 0/33 in both periods.

## 4. Session filters and sessions + filters (structure A, all targets)

**4a. Pooled, no filters, target chosen per symbol/timeframe by IS sum R.**

| Session | Trades | IS sum R | Holdout sum R | IS+ | Both+ |
|---|---:|---:|---:|---:|---:|
| `all` | 45963 | -3,223.2 | -326.3 | 4/33 | 1/33 |
| `london` | 49691 | -2,650.7 | -481.1 | 3/33 | 2/33 |
| `ny_open` | 35144 | -885.2 | -373.8 | 12/33 | 6/33 |
| `skip_asia` | 47962 | -2,787.9 | -327.2 | 7/33 | 3/33 |
| `skip_fri` | 45155 | -3,505.7 | -517.8 | 3/33 | 1/33 |
| `skip_mon` | 42653 | -4,109.3 | -506.1 | 2/33 | 1/33 |

**NY open (13:30-17:00 UTC) is the only session that clearly cuts the loss**: pooled IS sum R -885.2R vs -3,223.2R for all sessions, with 12/33 positive in IS and 6/33 in both periods. London and skip-Asia are weaker; skipping Friday or Monday is close to baseline. Sessions combined with filters were tested for every filter set x session: the best pooled cells still select on IS only and are reported in the per-config tables; no session + filter pair is positive across symbols on its own.

## 5. Weekly auto-optimization (base structure, 864 candidates, trailing window, no look-ahead)

Each week (from week 5, Monday 00:00 UTC) the best candidate (target x HTF x origin x path x session) is chosen by sum R over the trailing window (26 weeks, all history before week 5); it is traded the next week. Minimum 4 trades in the window to select a candidate. Trade R values come from standalone full-period simulations; weekly equity compounds 1% risk per trade from selected trades (trade-level marking; slightly different from the bar-marked grid engine).

| Symbol | TF | Trades | IS % | Holdout % | PF | Max DD % | Pos. months |
|---|---|---:|---:|---:|---:|---:|---:|
| NDXUSD | 1m | 2822 | -73.3% | -53.7% | 0.91 | 89.2 | 24/60 |
| NDXUSD | 5m | 1121 | -5.2% | -18.6% | 0.96 | 42.3 | 26/60 |
| NDXUSD | 15m | 364 | +7.3% | +8.3% | 1.06 | 17.8 | 27/60 |
| DJIUSD | 1m | 1925 | -81.1% | -58.0% | 0.85 | 93.1 | 19/60 |
| DJIUSD | 5m | 976 | -69.2% | -5.1% | 0.81 | 75.4 | 18/60 |
| DJIUSD | 15m | 468 | -32.4% | -30.9% | 0.80 | 58.5 | 25/60 |
| ETHUSD | 1m | 2327 | -66.4% | -28.3% | 0.93 | 80.0 | 26/60 |
| ETHUSD | 5m | 1287 | -14.2% | -36.5% | 0.94 | 61.8 | 23/60 |
| ETHUSD | 15m | 621 | -23.1% | +31.4% | 1.00 | 34.4 | 28/60 |
| BRNUSD | 1m | 1302 | -89.6% | -38.0% | 0.79 | 93.5 | 13/60 |
| BRNUSD | 5m | 697 | -54.6% | -24.3% | 0.84 | 69.9 | 23/60 |
| BRNUSD | 15m | 300 | -6.5% | -19.1% | 0.89 | 38.6 | 22/60 |
| XAUUSD | 1m | 1321 | -82.4% | -43.7% | 0.78 | 91.4 | 16/60 |
| XAUUSD | 5m | 977 | -32.0% | -9.0% | 0.92 | 51.1 | 20/60 |
| XAUUSD | 15m | 409 | -44.3% | -13.7% | 0.76 | 58.7 | 15/60 |
| SPXUSD | 1m | 2105 | -54.0% | -33.5% | 0.94 | 77.2 | 28/60 |
| SPXUSD | 5m | 911 | -17.8% | -9.7% | 0.95 | 33.5 | 26/60 |
| SPXUSD | 15m | 382 | -10.5% | -18.8% | 0.89 | 35.3 | 21/60 |
| DAXEUR | 1m | 3183 | -80.5% | +71.6% | 0.95 | 84.0 | 24/60 |
| DAXEUR | 5m | 985 | -61.5% | -25.1% | 0.85 | 76.8 | 24/60 |
| DAXEUR | 15m | 377 | -23.9% | +3.0% | 0.90 | 36.6 | 23/60 |
| XAGUSD | 1m | 388 | -48.7% | +15.5% | 0.79 | 60.0 | 23/60 |
| XAGUSD | 5m | 532 | -34.5% | +7.9% | 0.91 | 52.2 | 26/60 |
| XAGUSD | 15m | 314 | +1.4% | -7.2% | 0.97 | 25.8 | 32/60 |
| DSHUSD | 1m | 4364 | +484.3% | -89.3% | 1.00 | 99.9 | 21/60 |
| DSHUSD | 5m | 1114 | -67.9% | -23.5% | 0.91 | 84.9 | 24/60 |
| DSHUSD | 15m | 443 | -58.9% | -18.5% | 0.77 | 70.7 | 16/60 |
| LTCUSD | 1m | 1319 | -52.2% | -37.2% | 0.89 | 70.2 | 24/60 |
| LTCUSD | 5m | 762 | -56.5% | -17.7% | 0.79 | 66.0 | 24/60 |
| LTCUSD | 15m | 438 | -30.9% | -25.9% | 0.82 | 54.8 | 22/60 |
| EURUSD | 1m | 758 | -40.4% | -41.8% | 0.83 | 67.8 | 20/60 |
| EURUSD | 5m | 544 | -68.3% | -18.2% | 0.72 | 75.5 | 16/60 |
| EURUSD | 15m | 349 | -54.6% | -17.6% | 0.68 | 63.9 | 20/60 |

Pooled weekly refit: IS sum R -676.1R, holdout sum R -760.7R; 3/33 positive in IS and 1/33 in both periods. Weekly auto-optimization does not fix the negative baseline. The most chosen target is `fixed_3R` (3,006 of 8,481 weekly selections), the most chosen session is NY open (2,310) and path filter `none` (5,378); how often each option was chosen is in `results/btb_weekly_choices.json`.

## 6. Best both-positive configurations (selected on IS, holdout shown)

4,181 of the 85,536 grid configurations (4.9%) are positive in both periods with at least 100 trades. With 85,536 tests a 5% both-positive rate is close to what random noise gives when the IS and holdout columns are independent; the clustered names below are the least weak cases, not proven edges. Excluded from the table: 40 DSHUSD 5m rows (all top rows by IS, e.g. C_wide mom_adx +658% IS / +23% holdout) because they show extreme compounding at the 1:10 crypto leverage cap with 45-60% drawdown, the same artifact seen in stage 2; treat them as unreliable. Top 12 by IS sum R among the rest:

| Symbol | TF | Structure | Target | HTF | Origin | Path | Session | Trades | IS % | Holdout % | PF | DD % | Pos. m |
|---|---|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|
| NDXUSD | 1m | A_base | `fixed_3R` | none | none | clear | ny_open | 1300 | +185.9% | +4.8% | 1.10 | 29.1 | 36/60 |
| NDXUSD | 1m | C_wide | `mom_either` | none | near1.0 | clear | ny_open | 1028 | +173.2% | +2.1% | 1.12 | 30.3 | 32/60 |
| NDXUSD | 5m | B_tight | `fixed_3R` | none | near0.5 | none | skip_fri | 1571 | +141.0% | +18.9% | 1.07 | 46.1 | 39/60 |
| NDXUSD | 1m | C_wide | `mom_leg` | none | near1.0 | clear | ny_open | 1030 | +163.4% | +6.2% | 1.12 | 26.1 | 31/60 |
| NDXUSD | 1m | A_base | `fixed_3R` | ema | none | clear | ny_open | 967 | +152.9% | +10.4% | 1.12 | 26.4 | 31/60 |
| DSHUSD | 15m | B_tight | `mom_adx` | none | near1.0 | clear | all | 392 | +137.3% | +5.5% | 1.28 | 26.2 | 36/60 |
| SPXUSD | 5m | B_tight | `mom_either` | none | near1.0 | none | ny_open | 827 | +151.5% | +2.5% | 1.13 | 48.7 | 37/60 |
| NDXUSD | 5m | B_tight | `mom_either` | none | near0.5 | none | skip_fri | 1615 | +131.8% | +26.8% | 1.08 | 38.6 | 38/60 |
| SPXUSD | 5m | B_tight | `mom_leg` | none | near1.0 | none | ny_open | 834 | +143.0% | +13.9% | 1.15 | 37.2 | 36/60 |
| DSHUSD | 15m | B_tight | `fixed_3R` | none | none | clear | all | 335 | +136.7% | +2.6% | 1.35 | 11.9 | 37/60 |
| SPXUSD | 5m | B_tight | `fixed_3R` | none | near1.0 | none | ny_open | 820 | +139.2% | +4.5% | 1.12 | 44.4 | 34/60 |
| DSHUSD | 15m | B_tight | `mom_either` | none | none | clear | all | 355 | +136.0% | +4.5% | 1.34 | 11.3 | 37/60 |

Both-positive configurations cluster by symbol/timeframe: NDXUSD 15m (711), DAXEUR 15m (588), ETHUSD 15m (515), NDXUSD 5m (471), SPXUSD 5m (309), DAXEUR 5m (266), XAUUSD 5m (235), XAUUSD 15m (220). NDXUSD (1m, 5m, 15m), SPXUSD 5m and DSHUSD 15m carry many of the best rows by IS sum R; other symbols have fewer cases. These clusters are consistent with a short-term breakout edge in the index and crypto names, but they were found in a large grid and need forward testing.

## 7. Honest verdict

1. **The raw BTB / SP2L setup loses after real costs.** Pooled fixed-1R baseline: IS -6,672.0R, holdout -303.0R across 33 symbol/timeframes; only 1/33 positive in IS. All 8 target and momentum variants are negative pooled. The rules are implemented faithfully, but a fractal swing break + retest + last-candle trigger gives many trades with a win rate near 30-48% and an average win small against spread, swap and the occasional wider stop.
2. **Filters reduce the loss but do not create a broad edge.** HTF strict trend, first-leg origin near a swing/day extreme, and clear-path reduce trade count and IS loss; every single filter and pair remains negative pooled. NY open is the strongest single session filter (IS -885R vs -3,223R), which suggests most of the structure's weak edge is in the London/NY overlap; 12/33 configs are IS positive and 6/33 both-positive with NY open as the session.
3. **A few concentrated cells hold up in both periods** (NDXUSD 1m/5m, SPXUSD 5m, DSHUSD 15m and a few NDXUSD 5m / DJIUSD / ETHUSD / XAUUSD / DAXEUR rows; DSHUSD 5m rows are leverage artifacts). They are selected from 85,536 runs; the both-positive count of about 5% is near chance level. Treat them as hypotheses only.
4. **Weekly auto-optimization is negative** pooled in IS and holdout, with only a few both-positive symbol/timeframes. It does not rescue the setup.
5. **No robust improvement was found here.** This matches the earlier stage-1/2 conclusion: after real costs the ATR/breakout setups on 1m-15m do not have a stable positive edge across the 11 symbols.

## 8. Reproduce

```bash
python3 python/run_btb.py           # full grid + weekly (about 6 min)
python3 python/make_report_btb.py   # this report
```

Committed: `python/btb_engine.py`, `python/run_btb.py`, `python/make_report_btb.py`, `results/REPORT_BTB.md`, `pine/BTB_SP2L.pine`, `results/btb_weekly.csv`, `results/btb_weekly_choices.json`. Not committed (large, recreated by the script): `results/btb_grid.csv` (85,536 rows). The Pine v6 file is a reference implementation and was not compiled in TradingView here; the Python engine is the backtest source of truth.

