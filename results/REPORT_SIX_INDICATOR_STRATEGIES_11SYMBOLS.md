# Six Instagram Indicator Reels Turned into Complete Strategies, Backtested on 11 Symbols x 5 Years

**Indicator demos from `ammir_rastegar` (6 reels: SP2L + trendline, VWAP + standard-deviation bands, NY first 15-minute box + 1-minute FVG, RSI divergence, previous-day high/low hunt, ICT Silver Bullet windows). Each reel is only an indicator; this report adds explicit entry, stop, target and exit rules, parameterises every discretionary part, and backtests 7 rule sets (the VWAP reel gives two strategies) on 11 symbols, 2021-01-01..2025-12-30, entry TFs 1m, 3m, 5m and 15m, both directions, 1-minute Dukascopy bid data, same costs as the earlier studies.**

## 0. Scope and honesty statement

Every indicator was converted to a numeric rule set (section 2). Nothing that an indicator needs for trading was invented silently: each discretionary choice is a parameter with the alternatives Arian asked for, and the chosen default is stated. All cells and all fixed-base variant rows are in the CSV files.

**Headline.** 308 cells (11 symbols x 4 entry TFs x 7 modules). Verdicts: `FAIL_PROP` 283, `FAIL_PROP_OOS` 3, `NO_VALID_CONFIG` 11, `PROMISING` 2, `ROBUST` 8, `WEAK` 1. Gate-passing cells (ROBUST/PROMISING): 10. Across the 308 selected configs the median OOS net is 6.91% gross and -61.12% after costs (171/308 cells positive OOS gross, 51/308 after costs). Pooled at 0.05% risk all cells make -100.00% in 5 years, the non-failing cells 17.31%. **8 ROBUST and 2 PROMISING cells survive the gates; see section 8.**

Gate-passing cells by module: NY first 15-minute box + 1-minute FVG 10. **All of them are the third reel: the New York first 15-minute box + 1-minute FVG.** The other five reels (SP2L trendline, VWAP bands, RSI divergence, previous-day high/low hunt, Silver Bullet windows) have no cell above WEAK.

**Two corrections made during the build, stated plainly:** (1) the first Silver Bullet implementation used the whole window's high/low as the `window_hl` target, which is look-ahead; it was changed to the running window high/low known at entry and the whole silver module was re-run (the first version had one apparent ROBUST cell, the fixed version has none). (2) the 1% equity curves compound; modules that trade 1,000-4,000 times reach absurd percent figures. The report therefore also shows median OOS, mean R per trade and shares of positive cells, which do not depend on compounding.

## 1. Common methodology (same conventions as the earlier reports)

- **Data:** Dukascopy 1-minute bid bars, 11 symbols (EURUSD, XAUUSD, SPXUSD, NDXUSD, DJIUSD, DAXEUR, BRNUSD, LTCUSD, ETHUSD, DSHUSD, plus EURUSD cross set of the repo), 2021-01-01..2025-12-30, rebuilt to 1m/3m/5m/15m bars in full 24-hour UTC days (day boundary 00:00 UTC).
- **Costs** (identical to the earlier reports, `scalp_engine.BY_SYMBOL`): half spread per side, **4.20 USD/lot round-trip commission on FX and metals**, zero commission on indices, oil and crypto, 0.015%/day swap (zero here because every trade closes on its own UTC day). Realised R clipped to +/-8R.
- **Sizing:** 1% of $10,000 equity risked between entry and stop (`RISK_BUDGET = 100 USD`), fractional units, equity compounds, leverage cap as in the repo. Stop checked before target inside a bar. One position per symbol; a signal is skipped if the previous trade is still open. **Every position is closed at the close of its deadline bar** (session end, window end, or the last bar of the UTC day at the latest), so nothing is held overnight.
- **Limit entries** (SP2L return to spike level, NY box FVG, Silver Bullet FVG): the fill price is the level itself, checked against the bar high/low from the signal bar onward; stop/target can be hit from the fill bar onward (stop first). **Market entries** (VWAP, RSI divergence, PDHL, continuation): entry at the open of the bar after the signal close. Both charge half-spread at entry through the entry-price adjustment plus the standard half-spread and half-commission at entry and exit, exactly like the earlier engines.
- **Sessions with New York time** use `America/New_York` with DST; London and Tokyo filters use UTC windows (London open 07:00-12:00 UTC, Tokyo 00:00-07:00 UTC).
- **Tick volume proxy for VWAP:** the Dukascopy file has no volume column, so volume = number of 1-minute rows inside the bar (1m bars = 1). For 1m bars the VWAP is therefore the cumulative typical-price mean and the bands are plain price standard deviations; for 3m/5m/15m bars the weight is the number of 1m updates.
- **Split:** IS 2021-01-01..2024-06-30, locked holdout (OOS) 2024-07-01..2025-12-30. Only IS data picks the best config per cell.
- **Search per cell:** fixed one-factor-at-a-time variants of a stated base config plus deterministic seeded random configs up to 40 (full grid when the grid has 40 or fewer configs). Best config per cell = IS-valid config (>= 30 IS trades, final equity > 0, max DD < 12%, worst day < 5%, zero 5%-breach days) with the highest `score_prop = net% - 3*max(0, DD-8) - 3*max(0, worstday-4)`; if none, the best with >= 30 trades.
- **Walk-forward:** 4 anchored folds (train from 2021-01, test 6 months: 2022H2, 2023H1, 2023H2, 2024H1); in each fold the best IS-valid config with >= 30 train trades is picked on train data only and applied to the next 6 months.
- **Monte Carlo:** 1,000 bootstrap resamples of the OOS trade R list at 1% risk; P12 = share of resamples with max DD >= 12%.
- **Neighbour stability:** every one-factor neighbour of the chosen config; stable when >= 60% of neighbours are positive IS and >= 60% positive OOS, with positive OOS net.
- **Prop checks:** 5% daily loss from day-start equity, 12% total loss from initial balance, day-end equity; `prop_pass` = trades > 0, net > 0, max DD < 12%, worst day < 5%, zero breach days.
- **Gate labels:**
  - `ROBUST`: IS-valid AND IS net > 0 AND OOS net > 0 AND OOS trades >= 30 AND OOS prop pass AND walk-forward positive in >= 3 of 4 folds AND stable neighbours AND MC P12 <= 0.50.
  - `PROMISING`: the same OOS conditions AND (walk-forward >= 2 of 4 OR stable neighbours), but not ROBUST.
  - `WEAK`: IS-valid and OOS net > 0 with >= 30 OOS trades and OOS prop pass, but fails both the walk-forward and stability conditions.
  - `FAIL_PROP_OOS` = OOS prop fail; `FAIL_OOS` = OOS net <= 0 (or < 30 OOS trades); `FAIL_IS` = IS-valid config exists but IS net <= 0 or IS prop fail; `FAIL_PROP` = no IS-valid config with >= 30 IS trades (most cells of this study, because the indicators trade very often and 1% risk breaches the 12% total limit); `NO_VALID_CONFIG` = nothing valid.
- **0.05% risk method:** per-trade R is unchanged (costs scale with position size). The 0.05% curve is rebuilt chronologically from the saved trade R list: `pnl = R x 0.0005 x live equity`, compounded from $10,000, skipping trades that start before the previous exit in the pool. The 1% figures are a footnote for comparison.

## 2. Indicator -> strategy rules (per reel)

### 1. SP2L with trendline (reel `DhdQNCKN0Io`)
- **Indicator:** resistance line = from the highest high of the prior `lookback` bars (40/60/80; default 60) to every later high in the window, keep the least steep (smallest slope) line; support mirror from the lowest low to every later low, smallest slope.
- **Spike (gap definition tested):** an up-spike is a bar that crosses the resistance line with a gap. Three gap definitions: `open_gap` (open above the line, previous close at/below the line), `full_gap` (**default**: low above the line, previous close at/below the line - the whole bar is above the line), `price_gap` (low > previous high and previous close at/below the line). Mirror for down-spikes.
- **Arm / entry:** up-spike arms the spike low (spike extreme nearest the line); down-spike arms the spike high. If price returns to the armed level within the same session (limit fill at the level), enter in the direction of the spike (buy the up-spike low retest, sell the down-spike high retest). Cancel if a bar closes beyond the spike extreme before the return.
- **Stop:** spike extreme -/+ `buffer` x ATR14 (0.05/0.10 ATR, default 0.05).
- **Target:** 1R, 1.5R, 2R, 3R or `trendline` (line value at the return bar; if less than 0.5R away, fall back to 2R). Default = trendline.
- **Sessions tested:** `ny_0945` (**default**: 09:45-16:00 New York time, 15 minutes after the New York open, DST aware), `london_open` (07:00-12:00 UTC), `tokyo` (00:00-07:00 UTC), `full_day` (all bars of the UTC day). Positions close at the UTC day end.

### 2. VWAP with standard-deviation bands (reel `DhQcpUoohyd`)
- **Indicator:** session VWAP = sum(typical price x tick volume)/sum(tick volume) from the session start, with running volume-weighted variance and bands at +/-1 and +/-2 standard deviations. Session starts tested: 00:00 UTC (**default**), 06:00 UTC (the reel's server time), New York open 09:30 ET. Tick volume proxy = number of 1m rows in the bar.
- **2a Mean reversion (`vwap_mr`):** bar closes outside the 2nd band, next bar closes back inside -> market entry at the next open toward VWAP. Stop = excursion extreme (low/high of the two bars) -/+ `stop_k` x ATR14 (1.0/1.5, default 1.0). Targets: VWAP, 1st band on the entry side, 1R, 2R (default VWAP; a level closer than 0.25R is replaced by 1R). Flat at UTC day end.
- **2b Trend pullback (`vwap_tp`):** price above VWAP and a bar pulls back to VWAP or the 1st upper band (low <= level) and closes back above it and above VWAP -> long at the next open; mirror for shorts. Stop = 1.0 x ATR14 from entry. Targets: 1:2, 1:3 or the opposite 2nd band. Flat at UTC day end.

### 3. New York first 15-minute box + 1-minute FVG (reel `DhLOq6ntoEP`)
- **Box:** high/low of the bars with New York time 09:30-09:45 (DST aware) on the entry TF; session = until 16:00 ET.
- **FVG:** 3-bar imbalance `low[m] > high[m-2]` (bullish) or `high[m] < low[m-2]` (bearish), minimum gap `min_gap_atr` x ATR14 (0, 0.1, 0.25; default 0.1), and the FVG bar must close outside the box (`close > box high` for longs, `close < box low` for shorts).
- **Entry:** first valid FVG of the day that is filled within the session; limit at the gap near edge (long: `low[m]`; short: `high[m]`). Cancelled if a bar closes back inside the box before the fill. One trade per day per symbol.
- **Stop:** gap far side -/+ `buffer` x ATR14 (0.05/0.10; default 0.05) (`gap_far`, default) or the box opposite edge (`box_opposite`).
- **Target / exit:** 1:2, 1:3, 1x box height, or session end (no target, exit at 16:00 ET close, default). All trades are flat at the session-end bar at the latest.

### 4. RSI divergence (reel `Dg2oSkkN5ai`)
- **Pivots:** price high (low) is a pivot with strength N (3 or 5 bars each side, default 5: higher than the N bars before and >= the N bars after), confirmed only at the close of bar i+N.
- **Divergence between the last two confirmed pivots of the same kind**, RSI(14) or RSI(21) at the pivot bars (0.1 RSI-point tolerance): regular bearish = price higher high, RSI lower high; regular bullish = price lower low, RSI higher low; hidden bullish = price higher low, RSI lower low; hidden bearish = price lower high, RSI higher high. Types tested: regular, hidden, both (default both).
- **Entry:** at the open of the bar after the confirmation bar closes (the realistic delayed moment, not the pivot bar).
- **Stop:** pivot extreme -/+ `buffer` x ATR14 (0.05/0.10, default 0.05).
- **Target / exit:** 1R (default), 2R, 3R, previous opposite pivot (`prev_swing`), session VWAP (00:00 UTC), or fixed bar exit after 8 / 16 bars (target removed). A level target closer than 0.3R is replaced by 2R. Flat at UTC day end.

### 5. Previous-day high/low hunt (reel `Dgpzzg2tynx`)
- **Levels:** previous 00:00 UTC day high and low (repo convention).
- **Sweep:** first bar that trades beyond the level by `level_buffer_atr` x ATR14 (0 or 0.1, default 0.1).
- **Reversal variant (default):** if a bar closes back inside the level within `window_min` minutes (30/60/120; default 60) of the first cross, enter at the next open against the sweep; stop = sweep extreme (highest high / lowest low from the first cross to the close-back bar) +- `stop_buffer` x ATR14 (0.05/0.10; default 0.05). Targets: 0.5R, 1R (default), 2R, 3R, opposite previous-day level, session VWAP.
- **Continuation variant:** if no bar closes back inside within the window, enter in the breakout direction at the open of the first bar after the window; stop back at the level -+ `stop_buffer` x ATR14; same target list (the opposite-level target falls back to 2R). Flat at UTC day end.

### 6. ICT Silver Bullet windows (reel `DgnSX2EtTBW`)
- **Windows (New York time, DST aware):** 03:00-04:00, 10:00-11:00, 14:00-15:00 ET. Modes: `all3` (default), `w10` (10:00 only), `w03`, `w14` (the last two added so each window can be reported separately).
- **FVG:** 3-bar imbalance with its third bar inside the window (`low[m] > high[m-2]` or `high[m] < low[m-2]`), first FVG per window that fills.
- **Entry:** limit at the gap near edge when price returns inside the window (`window_end`, default), or only up to 15 / 30 minutes after the gap bar (`15min`, `30min`). Cancelled if a bar closes through the gap far side before the fill.
- **Stop:** FVG far side -/+ `buffer` x ATR14 (0.05/0.10; default 0.05).
- **Target / exit:** 1:2, 1:3, running window high/low known at entry (`window_hl` = highest high / lowest low from window start to the bar before the fill bar; an earlier version used the whole window and had look-ahead, that was fixed and the silver module re-run), or window-end exit (default). All trades are flat at the last bar of the window.

## 3. Results per indicator / strategy

Module summary over all 44 cells of that module (11 symbols x 4 entry TFs):

| Module | Cells | IS tr | OOS tr | IS mean % | OOS mean % | OOS median % | IS/OOS positive cells | OOS meanR>0 cells | OOS PF med | OOS prop pass | Best OOS cell |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 3. NY first 15-minute box + 1-minute FVG | 44 | 40301 | 17239 | 109.35% | 30.13% | 27.98% | 34/31 | 31 | 1.163 | 15 | NDXUSD 15m (200.73%) |
| 5. Previous day high/low hunt | 44 | 58492 | 24452 | 71.49% | -51.87% | -55.78% | 4/3 | 3 | 0.656 | 0 | XAUUSD 3m (55.42%) |
| 4. RSI divergence | 44 | 311521 | 134605 | 152.18% | -86.00% | -99.39% | 1/1 | 1 | 0.600 | 0 | DAXEUR 15m (32.10%) |
| 6. ICT Silver Bullet windows | 44 | 31149 | 13056 | 10.40% | -7.91% | 0.00% | 10/13 | 13 | 0.633 | 2 | LTCUSD 5m (297.30%) |
| 1. SP2L with trendline | 44 | 27922 | 13225 | 2,483.08% | -47.66% | -40.08% | 3/2 | 2 | 0.127 | 1 | LTCUSD 5m (21.27%) |
| 2a. VWAP bands: mean reversion | 44 | 212196 | 92207 | -93.52% | -85.55% | -94.06% | 0/0 | 0 | 0.719 | 0 | SPXUSD 15m (-44.07%) |
| 2b. VWAP bands: trend pullback | 44 | 820558 | 318796 | -99.97% | -75.67% | -100.00% | 0/1 | 1 | 0.279 | 0 | NDXUSD 15m (4.26%) |

### 1. SP2L with trendline

Verdicts across 44 cells: FAIL_PROP 43, WEAK 1.

| Symbol | TF | Verdict | IS net | IS tr | IS PF | OOS net | OOS tr | OOS PF | OOS DD | WF pos/4 | Stability | MC P12 | Best config |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| NDXUSD | 15m | WEAK | 4.61% | 31 | 1.278 | 1.57% | 7 | 1.421 | 1.30% | 1/4 | 33% | 0.0 | lookback=40;gap=price_gap;session=tokyo;buffer=0.1;tp=2R |
| LTCUSD | 5m | FAIL_PROP | -14.05% | 104 | 0.840 | 21.27% | 69 | 1.333 | 12.74% | 0/4 | 0% | 0.563 | lookback=60;gap=price_gap;session=ny_0945;buffer=0.05;tp=trendline |
| XAUUSD | 15m | FAIL_PROP | -22.95% | 30 | 0.196 | -8.87% | 14 | 0.389 | 9.95% | 0/4 | 0% | 0.382 | lookback=60;gap=price_gap;session=full_day;buffer=0.1;tp=3R |
| NDXUSD | 5m | FAIL_PROP | -29.84% | 41 | 0.210 | -10.59% | 16 | 0.306 | 10.74% | 0/4 | 0% | 0.459 | lookback=40;gap=price_gap;session=tokyo;buffer=0.1;tp=2R |
| SPXUSD | 15m | FAIL_PROP | -28.28% | 34 | 0.032 | -11.17% | 11 | 0.000 | 11.17% | 0/4 | 0% | 0.384 | lookback=40;gap=price_gap;session=tokyo;buffer=0.1;tp=1R |
| EURUSD | 5m | FAIL_PROP | -43.65% | 41 | 0.212 | -14.32% | 15 | 0.452 | 14.32% | 0/4 | 0% | 0.876 | lookback=60;gap=price_gap;session=ny_0945;buffer=0.1;tp=trendline |
| XAUUSD | 5m | FAIL_PROP | -63.31% | 71 | 0.023 | -14.85% | 17 | 0.228 | 14.85% | 0/4 | 0% | 0.786 | lookback=40;gap=price_gap;session=tokyo;buffer=0.1;tp=3R |
| XAGUSD | 3m | FAIL_PROP | -40.48% | 35 | 0.000 | -15.18% | 10 | 0.000 | 15.18% | 0/4 | 0% | 1.0 | lookback=80;gap=price_gap;session=london_open;buffer=0.1;tp=2R |
| DAXEUR | 15m | FAIL_PROP | -33.76% | 140 | 0.668 | -15.75% | 72 | 0.742 | 22.02% | 0/4 | 0% | 0.909 | lookback=60;gap=full_gap;session=ny_0945;buffer=0.1;tp=3R |
| LTCUSD | 15m | FAIL_PROP | 9.79% | 67 | 1.099 | -16.03% | 53 | 0.691 | 21.91% | 0/4 | 0% | 0.96 | lookback=80;gap=price_gap;session=full_day;buffer=0.05;tp=trendline |

### 2a. VWAP bands: mean reversion

Verdicts across 44 cells: FAIL_PROP 44.

| Symbol | TF | Verdict | IS net | IS tr | IS PF | OOS net | OOS tr | OOS PF | OOS DD | WF pos/4 | Stability | MC P12 | Best config |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| SPXUSD | 15m | FAIL_PROP | -90.56% | 2075 | 0.828 | -44.07% | 854 | 0.873 | 44.62% | 0/4 | 0% | 1.0 | session_start=ny_open;stop_k=1.5;tp=2R |
| DJIUSD | 5m | FAIL_PROP | -86.73% | 3057 | 0.897 | -47.46% | 1224 | 0.908 | 54.86% | 0/4 | 0% | 1.0 | session_start=ny_open;stop_k=1.5;tp=2R |
| DJIUSD | 15m | FAIL_PROP | -78.67% | 2006 | 0.852 | -48.17% | 801 | 0.857 | 61.70% | 0/4 | 0% | 1.0 | session_start=ny_open;stop_k=1.5;tp=2R |
| NDXUSD | 15m | FAIL_PROP | -62.94% | 1986 | 0.904 | -50.80% | 822 | 0.844 | 52.16% | 0/4 | 0% | 1.0 | session_start=ny_open;stop_k=1.5;tp=2R |
| DAXEUR | 15m | FAIL_PROP | -84.44% | 2071 | 0.855 | -58.35% | 916 | 0.799 | 65.46% | 0/4 | 0% | 1.0 | session_start=ny_open;stop_k=1.5;tp=2R |
| BRNUSD | 15m | FAIL_PROP | -89.40% | 2061 | 0.799 | -58.52% | 900 | 0.836 | 61.58% | 0/4 | 0% | 1.0 | session_start=ny_open;stop_k=1.5;tp=2R |
| NDXUSD | 5m | FAIL_PROP | -94.11% | 3014 | 0.837 | -59.21% | 1287 | 0.911 | 64.84% | 0/4 | 0% | 1.0 | session_start=ny_open;stop_k=1.5;tp=2R |
| SPXUSD | 5m | FAIL_PROP | -97.16% | 3253 | 0.799 | -59.92% | 1339 | 0.881 | 63.43% | 0/4 | 0% | 1.0 | session_start=ny_open;stop_k=1.5;tp=2R |
| NDXUSD | 3m | FAIL_PROP | -97.82% | 4051 | 0.811 | -69.76% | 1729 | 0.899 | 70.74% | 0/4 | 0% | 1.0 | session_start=ny_open;stop_k=1.5;tp=band1 |
| LTCUSD | 15m | FAIL_PROP | -70.24% | 3654 | 0.943 | -71.67% | 1626 | 0.857 | 74.50% | 0/4 | 0% | 1.0 | session_start=ny_open;stop_k=1.5;tp=band1 |

### 2b. VWAP bands: trend pullback

Verdicts across 44 cells: FAIL_PROP 44.

| Symbol | TF | Verdict | IS net | IS tr | IS PF | OOS net | OOS tr | OOS PF | OOS DD | WF pos/4 | Stability | MC P12 | Best config |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| NDXUSD | 15m | FAIL_PROP | -98.98% | 6767 | 0.948 | 4.26% | 350 | 1.015 | 22.44% | 0/4 | 0% | 1.0 | session_start=ny_open;depth=vwap;tp=1:3 |
| BRNUSD | 15m | FAIL_PROP | -99.99% | 5696 | 0.870 | 0.00% | 0 | 0.000 | 0.00% | 0/4 | 0% | - | session_start=ny_open;depth=vwap;tp=1:3 |
| DAXEUR | 15m | FAIL_PROP | -99.80% | 5724 | 0.885 | 0.00% | 0 | 0.000 | 0.00% | 0/4 | 0% | - | session_start=ny_open;depth=vwap;tp=1:3 |
| DJIUSD | 15m | FAIL_PROP | -99.98% | 5665 | 0.873 | 0.00% | 0 | 0.000 | 0.00% | 0/4 | 0% | - | session_start=00utc;depth=vwap;tp=1:3 |
| DSHUSD | 15m | FAIL_PROP | -100.00% | 7208 | 0.990 | 0.00% | 0 | 0.000 | 0.00% | 0/4 | 0% | - | session_start=06utc;depth=vwap;tp=1:3 |
| ETHUSD | 15m | FAIL_PROP | -100.00% | 7611 | 0.995 | 0.00% | 0 | 0.000 | 0.00% | 0/4 | 0% | - | session_start=ny_open;depth=vwap;tp=1:3 |
| EURUSD | 15m | FAIL_PROP | -100.00% | 5793 | 0.654 | 0.00% | 0 | 0.000 | 0.00% | 0/4 | 0% | - | session_start=ny_open;depth=vwap;tp=1:3 |
| LTCUSD | 15m | FAIL_PROP | -100.00% | 7710 | 0.974 | 0.00% | 0 | 0.000 | 0.00% | 0/4 | 0% | - | session_start=ny_open;depth=vwap;tp=1:3 |
| XAGUSD | 15m | FAIL_PROP | -100.00% | 7644 | 0.460 | 0.00% | 0 | 0.000 | 0.00% | 0/4 | 0% | - | session_start=00utc;depth=vwap;tp=1:2 |
| XAUUSD | 15m | FAIL_PROP | -100.00% | 5761 | 0.781 | 0.00% | 0 | 0.000 | 0.00% | 0/4 | 0% | - | session_start=ny_open;depth=vwap;tp=1:3 |

### 3. NY first 15-minute box + 1-minute FVG

Verdicts across 44 cells: FAIL_PROP 31, FAIL_PROP_OOS 3, PROMISING 2, ROBUST 8.

| Symbol | TF | Verdict | IS net | IS tr | IS PF | OOS net | OOS tr | OOS PF | OOS DD | WF pos/4 | Stability | MC P12 | Best config |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| NDXUSD | 15m | ROBUST | 1,146.99% | 705 | 1.591 | 200.73% | 294 | 1.756 | 10.07% | 3/4 | 86% | 0.137 | min_gap_atr=0.1;stop=gap_far;buffer=0.1;tp=1:2 |
| DAXEUR | 5m | ROBUST | 88.43% | 855 | 1.268 | 100.13% | 369 | 1.858 | 5.84% | 4/4 | 100% | 0.0 | min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=box_height |
| DAXEUR | 3m | ROBUST | 164.32% | 876 | 1.278 | 95.23% | 377 | 1.529 | 7.74% | 4/4 | 100% | 0.162 | min_gap_atr=0.0;stop=box_opposite;buffer=0.1;tp=1:2 |
| NDXUSD | 3m | ROBUST | 343.02% | 884 | 1.462 | 71.57% | 379 | 1.402 | 10.31% | 3/4 | 100% | 0.262 | min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=1:3 |
| DAXEUR | 15m | ROBUST | 78.07% | 708 | 1.471 | 58.42% | 317 | 2.102 | 2.96% | 3/4 | 100% | 0.0 | min_gap_atr=0.0;stop=box_opposite;buffer=0.1;tp=box_height |
| NDXUSD | 5m | ROBUST | 323.54% | 865 | 1.500 | 50.97% | 372 | 1.340 | 10.81% | 4/4 | 100% | 0.232 | min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=1:3 |
| DJIUSD | 15m | ROBUST | 46.59% | 715 | 1.227 | 25.80% | 304 | 1.377 | 6.24% | 3/4 | 100% | 0.015 | min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=box_height |
| BRNUSD | 15m | ROBUST | 68.83% | 684 | 1.404 | 19.60% | 312 | 1.332 | 5.64% | 3/4 | 86% | 0.007 | min_gap_atr=0.1;stop=box_opposite;buffer=0.1;tp=box_height |
| LTCUSD | 15m | PROMISING | 98.78% | 1045 | 1.250 | 77.52% | 435 | 1.761 | 6.07% | 2/4 | 100% | 0.002 | min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=box_height |
| XAUUSD | 15m | PROMISING | 40.72% | 698 | 1.289 | 23.86% | 302 | 1.439 | 3.64% | 2/4 | 86% | 0.002 | min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=box_height |

Gate-passing cells of this module (exact parameters):

- **NDXUSD 15m ROBUST** — `min_gap_atr=0.1;stop=gap_far;buffer=0.1;tp=1:2`; IS 1,146.99% (705 tr), OOS 200.73% (294 tr, PF 1.756, DD 10.07%), WF 3/4, stability 86%, MC P12 0.137.
- **DAXEUR 5m ROBUST** — `min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=box_height`; IS 88.43% (855 tr), OOS 100.13% (369 tr, PF 1.858, DD 5.84%), WF 4/4, stability 100%, MC P12 0.0.
- **DAXEUR 3m ROBUST** — `min_gap_atr=0.0;stop=box_opposite;buffer=0.1;tp=1:2`; IS 164.32% (876 tr), OOS 95.23% (377 tr, PF 1.529, DD 7.74%), WF 4/4, stability 100%, MC P12 0.162.
- **NDXUSD 3m ROBUST** — `min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=1:3`; IS 343.02% (884 tr), OOS 71.57% (379 tr, PF 1.402, DD 10.31%), WF 3/4, stability 100%, MC P12 0.262.
- **DAXEUR 15m ROBUST** — `min_gap_atr=0.0;stop=box_opposite;buffer=0.1;tp=box_height`; IS 78.07% (708 tr), OOS 58.42% (317 tr, PF 2.102, DD 2.96%), WF 3/4, stability 100%, MC P12 0.0.
- **NDXUSD 5m ROBUST** — `min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=1:3`; IS 323.54% (865 tr), OOS 50.97% (372 tr, PF 1.340, DD 10.81%), WF 4/4, stability 100%, MC P12 0.232.
- **DJIUSD 15m ROBUST** — `min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=box_height`; IS 46.59% (715 tr), OOS 25.80% (304 tr, PF 1.377, DD 6.24%), WF 3/4, stability 100%, MC P12 0.015.
- **BRNUSD 15m ROBUST** — `min_gap_atr=0.1;stop=box_opposite;buffer=0.1;tp=box_height`; IS 68.83% (684 tr), OOS 19.60% (312 tr, PF 1.332, DD 5.64%), WF 3/4, stability 86%, MC P12 0.007.
- **LTCUSD 15m PROMISING** — `min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=box_height`; IS 98.78% (1045 tr), OOS 77.52% (435 tr, PF 1.761, DD 6.07%), WF 2/4, stability 100%, MC P12 0.002.
- **XAUUSD 15m PROMISING** — `min_gap_atr=0.0;stop=box_opposite;buffer=0.05;tp=box_height`; IS 40.72% (698 tr), OOS 23.86% (302 tr, PF 1.439, DD 3.64%), WF 2/4, stability 86%, MC P12 0.002.

### 4. RSI divergence

Verdicts across 44 cells: FAIL_PROP 44.

| Symbol | TF | Verdict | IS net | IS tr | IS PF | OOS net | OOS tr | OOS PF | OOS DD | WF pos/4 | Stability | MC P12 | Best config |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| DAXEUR | 15m | FAIL_PROP | -24.35% | 1076 | 0.959 | 32.10% | 479 | 1.088 | 22.95% | 0/4 | 0% | 0.988 | pivot_n=5;rsi=14;div=hidden;buffer=0.1;tp=3R |
| NDXUSD | 15m | FAIL_PROP | -49.05% | 991 | 0.897 | -17.18% | 401 | 0.932 | 40.95% | 0/4 | 0% | 1.0 | pivot_n=5;rsi=21;div=hidden;buffer=0.1;tp=3R |
| SPXUSD | 15m | FAIL_PROP | -79.75% | 1023 | 0.762 | -42.86% | 401 | 0.821 | 56.44% | 0/4 | 0% | 1.0 | pivot_n=5;rsi=21;div=hidden;buffer=0.1;tp=3R |
| DJIUSD | 15m | FAIL_PROP | -63.70% | 1056 | 0.837 | -43.79% | 466 | 0.825 | 45.34% | 0/4 | 0% | 1.0 | pivot_n=5;rsi=21;div=regular;buffer=0.05;tp=3R |
| EURUSD | 15m | FAIL_PROP | -85.33% | 1046 | 0.736 | -60.81% | 440 | 0.696 | 61.08% | 0/4 | 0% | 1.0 | pivot_n=5;rsi=21;div=regular;buffer=0.05;tp=3R |
| BRNUSD | 15m | FAIL_PROP | -78.89% | 1068 | 0.773 | -61.24% | 449 | 0.661 | 63.29% | 0/4 | 0% | 1.0 | pivot_n=5;rsi=14;div=regular;buffer=0.1;tp=2R |
| LTCUSD | 15m | FAIL_PROP | -61.36% | 1364 | 0.886 | -66.22% | 683 | 0.653 | 69.49% | 0/4 | 0% | 1.0 | pivot_n=5;rsi=21;div=regular;buffer=0.05;tp=time8 |
| ETHUSD | 15m | FAIL_PROP | -68.82% | 1406 | 0.890 | -67.42% | 638 | 0.694 | 69.95% | 0/4 | 0% | 1.0 | pivot_n=5;rsi=14;div=regular;buffer=0.1;tp=2R |
| XAUUSD | 15m | FAIL_PROP | -85.01% | 1131 | 0.608 | -67.42% | 496 | 0.525 | 67.98% | 0/4 | 0% | 1.0 | pivot_n=5;rsi=21;div=regular;buffer=0.1;tp=time8 |
| DAXEUR | 5m | FAIL_PROP | -97.50% | 3073 | 0.800 | -71.87% | 1315 | 0.826 | 74.75% | 0/4 | 0% | 1.0 | pivot_n=5;rsi=21;div=hidden;buffer=0.1;tp=time16 |

### 5. Previous day high/low hunt

Verdicts across 44 cells: FAIL_PROP 44.

| Symbol | TF | Verdict | IS net | IS tr | IS PF | OOS net | OOS tr | OOS PF | OOS DD | WF pos/4 | Stability | MC P12 | Best config |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| XAUUSD | 3m | FAIL_PROP | -77.16% | 858 | 0.733 | 55.42% | 367 | 1.271 | 12.04% | 0/4 | 0% | 0.715 | variant=continuation;level_buffer_atr=0.0;window_min=120;stop_buffer=0.05;tp=3R |
| XAUUSD | 1m | FAIL_PROP | -74.05% | 839 | 0.728 | 52.76% | 372 | 1.252 | 13.51% | 0/4 | 0% | 0.785 | variant=continuation;level_buffer_atr=0.1;window_min=120;stop_buffer=0.1;tp=3R |
| XAUUSD | 15m | FAIL_PROP | -80.81% | 893 | 0.718 | 13.15% | 369 | 1.061 | 17.80% | 0/4 | 0% | 0.968 | variant=continuation;level_buffer_atr=0.0;window_min=120;stop_buffer=0.1;tp=3R |
| XAUUSD | 5m | FAIL_PROP | -81.90% | 927 | 0.651 | -5.26% | 405 | 0.972 | 19.72% | 0/4 | 0% | 0.967 | variant=continuation;level_buffer_atr=0.1;window_min=120;stop_buffer=0.05;tp=2R |
| ETHUSD | 3m | FAIL_PROP | -72.55% | 1177 | 0.840 | -24.14% | 498 | 0.903 | 39.04% | 0/4 | 0% | 0.999 | variant=continuation;level_buffer_atr=0.1;window_min=120;stop_buffer=0.1;tp=3R |
| ETHUSD | 1m | FAIL_PROP | -69.62% | 1234 | 0.832 | -27.80% | 538 | 0.880 | 34.52% | 0/4 | 0% | 0.999 | variant=continuation;level_buffer_atr=0.0;window_min=120;stop_buffer=0.1;tp=2R |
| NDXUSD | 3m | FAIL_PROP | -69.44% | 1083 | 0.806 | -29.84% | 458 | 0.867 | 49.06% | 0/4 | 0% | 0.996 | variant=continuation;level_buffer_atr=0.1;window_min=120;stop_buffer=0.1;tp=vwap |
| ETHUSD | 5m | FAIL_PROP | -71.83% | 1279 | 0.848 | -31.40% | 558 | 0.865 | 44.56% | 0/4 | 0% | 0.999 | variant=continuation;level_buffer_atr=0.1;window_min=120;stop_buffer=0.05;tp=vwap |
| NDXUSD | 1m | FAIL_PROP | -60.87% | 1050 | 0.822 | -33.42% | 442 | 0.835 | 52.55% | 0/4 | 0% | 0.999 | variant=continuation;level_buffer_atr=0.1;window_min=120;stop_buffer=0.05;tp=2R |
| NDXUSD | 15m | FAIL_PROP | -81.04% | 1103 | 0.774 | -34.41% | 446 | 0.837 | 54.09% | 0/4 | 0% | 0.999 | variant=continuation;level_buffer_atr=0.0;window_min=120;stop_buffer=0.1;tp=vwap |

### 6. ICT Silver Bullet windows

Verdicts across 44 cells: FAIL_PROP 33, NO_VALID_CONFIG 11.

| Symbol | TF | Verdict | IS net | IS tr | IS PF | OOS net | OOS tr | OOS PF | OOS DD | WF pos/4 | Stability | MC P12 | Best config |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| LTCUSD | 5m | FAIL_PROP | 175.30% | 2654 | 1.021 | 297.30% | 1083 | 1.273 | 22.87% | 0/4 | 0% | 0.978 | window_mode=all3;fill=window_end;buffer=0.05;tp=window_hl |
| NDXUSD | 3m | FAIL_PROP | 1,419.81% | 818 | 1.562 | 175.61% | 332 | 1.464 | 13.67% | 0/4 | 0% | 0.649 | window_mode=w10;fill=window_end;buffer=0.1;tp=1:3 |
| NDXUSD | 5m | FAIL_PROP | 311.99% | 1709 | 1.151 | 163.01% | 694 | 1.244 | 16.95% | 0/4 | 0% | 0.871 | window_mode=all3;fill=window_end;buffer=0.1;tp=1:2 |
| DAXEUR | 5m | FAIL_PROP | 53.62% | 553 | 1.128 | 71.38% | 227 | 1.468 | 8.61% | 0/4 | 0% | 0.411 | window_mode=w10;fill=window_end;buffer=0.1;tp=1:3 |
| DAXEUR | 1m | FAIL_PROP | -15.64% | 900 | 0.977 | 60.54% | 387 | 1.222 | 15.87% | 0/4 | 0% | 0.833 | window_mode=w03;fill=15min;buffer=0.1;tp=1:2 |
| LTCUSD | 3m | FAIL_PROP | -12.88% | 1174 | 0.985 | 52.08% | 517 | 1.197 | 18.03% | 0/4 | 0% | 0.948 | window_mode=w10;fill=30min;buffer=0.05;tp=window_hl |
| NDXUSD | 1m | FAIL_PROP | 118.21% | 900 | 1.116 | 48.59% | 387 | 1.126 | 16.27% | 0/4 | 0% | 0.985 | window_mode=w10;fill=30min;buffer=0.1;tp=1:3 |
| DJIUSD | 3m | FAIL_PROP | 101.79% | 812 | 1.109 | 38.02% | 337 | 1.121 | 22.52% | 0/4 | 0% | 0.953 | window_mode=w10;fill=30min;buffer=0.1;tp=1:3 |
| XAUUSD | 5m | FAIL_PROP | -20.79% | 547 | 0.939 | 36.53% | 255 | 1.214 | 11.48% | 0/4 | 0% | 0.78 | window_mode=w10;fill=30min;buffer=0.1;tp=1:3 |
| DAXEUR | 3m | FAIL_PROP | 10.77% | 817 | 1.019 | 28.76% | 340 | 1.125 | 16.81% | 0/4 | 0% | 0.844 | window_mode=w10;fill=window_end;buffer=0.1;tp=1:2 |

Entry timeframe summary (all modules, all 11 symbols):

| TF | Cells | IS tr | OOS tr | IS mean % | OOS mean % | OOS median % | IS/OOS pos cells | OOS PF med | Best OOS cell |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 15m | 77 | 136963 | 28307 | 1,617.60% | -23.75% | -16.03% | 15/14 | 0.661 | NDXUSD 15m (200.73%) |
| 1m | 77 | 731088 | 314850 | -57.23% | -66.48% | -99.44% | 8/9 | 0.530 | DAXEUR 1m (167.89%) |
| 3m | 77 | 362994 | 154756 | -28.58% | -52.65% | -79.19% | 13/13 | 0.653 | NDXUSD 3m (175.61%) |
| 5m | 77 | 271094 | 115667 | -27.21% | -42.56% | -61.34% | 16/15 | 0.673 | LTCUSD 5m (297.30%) |

## 4. Parameter sensitivity (fixed-base one-factor-at-a-time matrix)

Fixed-base matrix: 2948 rows (base + one-factor neighbours of each module, all cells). Totals: IS 15,814,645 trades, OOS 6,545,377 trades; IS net sum -230,748.71% (median -100.00%), OOS net sum -220,337.11% (median -98.30%); positive IS 112/2948, positive OOS 174/2948. This is the honest un-searched baseline; the per-cell selected configs are in section 3 and the cost check.

**1. SP2L with trendline**

| Dimension | Value | Rows | IS tr | OOS tr | IS mean % | OOS mean % | OOS median % | OOS pos rows | OOS PF med |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| lookback | 40 | 44 | 87041 | 36419 | -98.67% | -92.16% | -99.65% | 0 | 0.073 |
| lookback | 60 | 484 | 1059435 | 452480 | -93.31% | -87.04% | -99.57% | 2 | 0.022 |
| lookback | 80 | 44 | 60191 | 25196 | -97.17% | -89.14% | -97.71% | 0 | 0.074 |
| gap | full_gap | 484 | 1021474 | 432375 | -97.83% | -91.20% | -99.58% | 0 | 0.023 |
| gap | open_gap | 44 | 162474 | 71422 | -99.41% | -98.46% | -100.00% | 0 | 0.113 |
| gap | price_gap | 44 | 22719 | 10298 | -46.70% | -37.15% | -19.94% | 2 | 0.104 |
| session | full_day | 44 | 295867 | 126313 | -100.00% | -99.46% | -100.00% | 0 | 0.045 |
| session | london_open | 44 | 61135 | 26420 | -95.43% | -86.70% | -98.16% | 0 | 0.058 |
| session | ny_0945 | 440 | 754209 | 319548 | -92.91% | -86.17% | -98.97% | 2 | 0.023 |
| session | tokyo | 44 | 95456 | 41814 | -97.77% | -90.95% | -99.87% | 0 | 0.034 |
| buffer | 0.05 | 528 | 1136573 | 484800 | -94.06% | -87.96% | -99.60% | 2 | 0.025 |
| buffer | 0.1 | 44 | 70094 | 29295 | -93.55% | -83.32% | -97.19% | 0 | 0.157 |
| tp | 1.5R | 44 | 70387 | 29402 | -99.01% | -93.11% | -99.54% | 0 | 0.000 |
| tp | 1R | 44 | 70393 | 29402 | -99.12% | -93.49% | -99.58% | 0 | 0.000 |
| tp | 2R | 44 | 70380 | 29402 | -98.88% | -92.71% | -99.50% | 0 | 0.000 |
| tp | 3R | 44 | 70373 | 29402 | -98.56% | -91.81% | -99.35% | 0 | 0.001 |
| tp | trendline | 396 | 925134 | 396487 | -91.85% | -85.30% | -99.53% | 2 | 0.071 |

**2a. VWAP bands: mean reversion**

| Dimension | Value | Rows | IS tr | OOS tr | IS mean % | OOS mean % | OOS median % | OOS pos rows | OOS PF med |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| session_start | 00utc | 220 | 1755240 | 758281 | -99.76% | -97.02% | -99.91% | 0 | 0.584 |
| session_start | 06utc | 44 | 338369 | 148038 | -98.10% | -97.72% | -99.98% | 0 | 0.577 |
| session_start | ny_open | 44 | 258783 | 112298 | -98.03% | -94.44% | -98.94% | 0 | 0.687 |
| stop_k | 1.0 | 264 | 2024135 | 877232 | -99.22% | -96.99% | -99.91% | 0 | 0.594 |
| stop_k | 1.5 | 44 | 328257 | 141385 | -99.62% | -95.31% | -99.57% | 0 | 0.597 |
| tp | 1R | 44 | 372913 | 161552 | -99.84% | -97.56% | -99.98% | 0 | 0.546 |
| tp | 2R | 44 | 328553 | 141503 | -99.59% | -96.46% | -99.89% | 0 | 0.627 |
| tp | band1 | 44 | 358432 | 155015 | -99.87% | -97.96% | -99.94% | 0 | 0.601 |
| tp | vwap | 176 | 1292494 | 560547 | -98.90% | -96.32% | -99.79% | 0 | 0.598 |

**2b. VWAP bands: trend pullback**

| Dimension | Value | Rows | IS tr | OOS tr | IS mean % | OOS mean % | OOS median % | OOS pos rows | OOS PF med |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| session_start | 00utc | 176 | 3298783 | 1271372 | -100.00% | -75.18% | -100.00% | 0 | 0.296 |
| session_start | 06utc | 44 | 849838 | 326803 | -100.00% | -74.92% | -100.00% | 1 | 0.276 |
| session_start | ny_open | 44 | 833686 | 318086 | -100.00% | -76.43% | -100.00% | 0 | 0.362 |
| depth | band1 | 44 | 937927 | 369954 | -100.00% | -75.00% | -100.00% | 0 | 0.206 |
| depth | vwap | 220 | 4044380 | 1546307 | -100.00% | -75.41% | -100.00% | 1 | 0.310 |
| tp | 1:2 | 176 | 3468439 | 1338648 | -100.00% | -75.37% | -100.00% | 1 | 0.262 |
| tp | 1:3 | 44 | 741264 | 285603 | -99.99% | -75.09% | -100.00% | 0 | 0.329 |
| tp | band2 | 44 | 772604 | 292010 | -100.00% | -75.49% | -100.00% | 0 | 0.336 |

**3. NY first 15-minute box + 1-minute FVG**

| Dimension | Value | Rows | IS tr | OOS tr | IS mean % | OOS mean % | OOS median % | OOS pos rows | OOS PF med |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| min_gap_atr | 0.0 | 44 | 41173 | 17467 | -61.33% | -32.76% | -61.01% | 10 | 0.696 |
| min_gap_atr | 0.1 | 264 | 242010 | 103086 | 2.60% | -2.16% | -23.63% | 110 | 0.894 |
| min_gap_atr | 0.25 | 44 | 38620 | 16484 | -5.26% | -0.09% | -26.06% | 19 | 0.884 |
| stop | box_opposite | 44 | 40335 | 17181 | 46.02% | 20.40% | 21.30% | 29 | 1.147 |
| stop | gap_far | 308 | 281468 | 119856 | -13.86% | -9.46% | -35.07% | 110 | 0.827 |
| buffer | 0.05 | 308 | 281468 | 119856 | -10.86% | -8.78% | -28.61% | 119 | 0.880 |
| buffer | 0.1 | 44 | 40335 | 17181 | 25.07% | 15.67% | -27.26% | 20 | 0.865 |
| tp | 1:2 | 220 | 200798 | 85494 | -1.87% | 0.15% | -18.79% | 95 | 0.908 |
| tp | 1:3 | 44 | 40335 | 17181 | 12.34% | 12.59% | -27.55% | 19 | 0.890 |
| tp | box_height | 44 | 40335 | 17181 | 1.94% | -5.53% | -30.55% | 19 | 0.911 |
| tp | session_end | 44 | 40335 | 17181 | -55.93% | -53.60% | -71.58% | 6 | 0.714 |

**4. RSI divergence**

| Dimension | Value | Rows | IS tr | OOS tr | IS mean % | OOS mean % | OOS median % | OOS pos rows | OOS PF med |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| pivot_n | 3 | 44 | 551290 | 237414 | -99.92% | -98.49% | -100.00% | 0 | 0.444 |
| pivot_n | 5 | 484 | 4465739 | 1911968 | -76.05% | -92.61% | -99.98% | 2 | 0.532 |
| rsi | 14 | 484 | 4660928 | 1995766 | -76.20% | -93.24% | -99.99% | 1 | 0.527 |
| rsi | 21 | 44 | 356101 | 153616 | -98.31% | -91.54% | -99.98% | 1 | 0.538 |
| div | both | 440 | 4481342 | 1920181 | -74.35% | -93.98% | -99.99% | 1 | 0.525 |
| div | hidden | 44 | 266427 | 113077 | -97.66% | -87.91% | -99.79% | 1 | 0.502 |
| div | regular | 44 | 269260 | 116124 | -95.33% | -89.49% | -99.65% | 0 | 0.576 |
| buffer | 0.05 | 484 | 4635738 | 1985072 | -76.19% | -93.15% | -99.99% | 2 | 0.522 |
| buffer | 0.1 | 44 | 381291 | 164310 | -98.38% | -92.58% | -99.98% | 0 | 0.563 |
| tp | 1R | 44 | 485412 | 209355 | -99.55% | -95.95% | -100.00% | 0 | 0.428 |
| tp | 2R | 264 | 2211802 | 951143 | -98.06% | -92.20% | -99.97% | 2 | 0.535 |
| tp | 3R | 44 | 334130 | 143515 | -96.82% | -93.17% | -99.93% | 0 | 0.607 |
| tp | prev_swing | 44 | 407842 | 176392 | 145.67% | -93.90% | -99.99% | 0 | 0.574 |
| tp | time16 | 44 | 565595 | 238971 | -99.20% | -93.35% | -100.00% | 0 | 0.507 |
| tp | time8 | 44 | 637414 | 268871 | -99.44% | -94.26% | -100.00% | 0 | 0.411 |
| tp | vwap | 44 | 374834 | 161135 | -98.75% | -93.39% | -99.99% | 0 | 0.571 |

**5. Previous day high/low hunt**

| Dimension | Value | Rows | IS tr | OOS tr | IS mean % | OOS mean % | OOS median % | OOS pos rows | OOS PF med |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| variant | continuation | 44 | 82466 | 35589 | -98.51% | -79.39% | -84.20% | 0 | 0.553 |
| variant | reversal | 440 | 1179794 | 491007 | -98.34% | -96.32% | -98.48% | 0 | 0.438 |
| level_buffer_atr | 0.0 | 44 | 138519 | 57182 | -99.94% | -98.78% | -99.68% | 0 | 0.353 |
| level_buffer_atr | 0.1 | 440 | 1123741 | 469414 | -98.20% | -94.38% | -97.73% | 0 | 0.457 |
| window_min | 120 | 44 | 117933 | 48899 | -99.77% | -95.70% | -98.22% | 0 | 0.431 |
| window_min | 30 | 44 | 132982 | 55540 | -99.93% | -97.53% | -99.44% | 0 | 0.388 |
| window_min | 60 | 396 | 1011345 | 422157 | -98.03% | -94.38% | -97.93% | 0 | 0.449 |
| stop_buffer | 0.05 | 440 | 1140688 | 475825 | -98.21% | -94.69% | -98.09% | 0 | 0.443 |
| stop_buffer | 0.1 | 44 | 121572 | 50771 | -99.78% | -95.72% | -98.52% | 0 | 0.407 |
| tp | 0.5R | 44 | 164287 | 68615 | -99.99% | -98.90% | -99.85% | 0 | 0.199 |
| tp | 1R | 264 | 717933 | 299642 | -99.63% | -93.97% | -98.14% | 0 | 0.406 |
| tp | 2R | 44 | 99831 | 41623 | -99.39% | -94.25% | -95.76% | 0 | 0.549 |
| tp | 3R | 44 | 92344 | 38369 | -97.51% | -93.28% | -95.46% | 0 | 0.569 |
| tp | opp_level | 44 | 86082 | 36129 | -99.87% | -98.17% | -99.07% | 0 | 0.428 |
| tp | vwap | 44 | 101783 | 42218 | -87.37% | -94.19% | -96.56% | 0 | 0.551 |

**6. ICT Silver Bullet windows**

| Dimension | Value | Rows | IS tr | OOS tr | IS mean % | OOS mean % | OOS median % | OOS pos rows | OOS PF med |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| window_mode | all3 | 308 | 587918 | 247862 | -68.29% | -56.19% | -93.71% | 21 | 0.308 |
| window_mode | w03 | 44 | 28316 | 12077 | -67.76% | -50.84% | -70.04% | 2 | 0.210 |
| window_mode | w10 | 44 | 28333 | 11885 | -44.94% | -36.98% | -33.95% | 5 | 0.419 |
| window_mode | w14 | 44 | 27620 | 11565 | -67.04% | -52.76% | -66.77% | 2 | 0.210 |
| fill | 15min | 44 | 82539 | 34798 | -73.87% | -65.04% | -94.96% | 0 | 0.239 |
| fill | 30min | 44 | 84034 | 35429 | -72.88% | -60.71% | -93.91% | 3 | 0.256 |
| fill | window_end | 352 | 505614 | 213162 | -63.88% | -51.02% | -77.76% | 27 | 0.315 |
| buffer | 0.05 | 396 | 587918 | 247862 | -67.79% | -55.09% | -81.05% | 24 | 0.301 |
| buffer | 0.1 | 44 | 84269 | 35527 | -47.63% | -38.09% | -78.14% | 6 | 0.296 |
| tp | 1:2 | 308 | 419380 | 176808 | -63.78% | -52.14% | -77.76% | 21 | 0.258 |
| tp | 1:3 | 44 | 84269 | 35527 | -71.86% | -52.15% | -89.65% | 4 | 0.327 |
| tp | window_end | 44 | 84269 | 35527 | -74.26% | -67.38% | -95.21% | 0 | 0.499 |
| tp | window_hl | 44 | 84269 | 35527 | -65.17% | -49.41% | -93.94% | 5 | 0.292 |

## 5. Cost check: does anything survive costs?

Every cell's selected config was re-run with normal costs and with zero costs (spread = 0, commission = 0; every trade closes the same UTC day, so swap is zero). Across the 308 selected configs: gross OOS sum 8.05e+06%, after costs OOS sum -14,279.08%; **median OOS gross 6.91%, median OOS after costs -61.12%**; positive OOS cells 171/308 gross, 51/308 after costs. (The sums are dominated by a few compounded 1%-risk cells, mostly in the Silver Bullet module with 1,000-4,000 trades; the median and the per-cell mean R in `six_cells.csv` are the clean comparison.)

Gate-passing cells (ROBUST / PROMISING / WEAK), normal costs vs zero costs:

| Module | Symbol | TF | Verdict | IS gross % | IS net % | OOS gross % | OOS net % | OOS tr | OOS PF gross | OOS PF net | OOS mean R |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 3. NY first 15-minute box + 1-minute FVG | NDXUSD | 15m | ROBUST | 3,830.41% | 1,146.99% | 347.86% | 200.73% | 294 | 2.113 | 1.756 | 0.385 |
| 3. NY first 15-minute box + 1-minute FVG | DAXEUR | 5m | ROBUST | 198.29% | 88.43% | 132.68% | 100.13% | 369 | 2.081 | 1.858 | 0.190 |
| 3. NY first 15-minute box + 1-minute FVG | DAXEUR | 3m | ROBUST | 331.74% | 164.32% | 129.62% | 95.23% | 377 | 1.682 | 1.529 | 0.183 |
| 3. NY first 15-minute box + 1-minute FVG | LTCUSD | 15m | PROMISING | 524.32% | 98.78% | 182.09% | 77.52% | 435 | 2.478 | 1.761 | 0.134 |
| 3. NY first 15-minute box + 1-minute FVG | NDXUSD | 3m | ROBUST | 482.07% | 343.02% | 87.23% | 71.57% | 379 | 1.478 | 1.402 | 0.148 |
| 3. NY first 15-minute box + 1-minute FVG | DAXEUR | 15m | ROBUST | 143.09% | 78.07% | 75.87% | 58.42% | 317 | 2.433 | 2.102 | 0.146 |
| 3. NY first 15-minute box + 1-minute FVG | NDXUSD | 5m | ROBUST | 444.05% | 323.54% | 63.45% | 50.97% | 372 | 1.416 | 1.340 | 0.115 |
| 3. NY first 15-minute box + 1-minute FVG | DJIUSD | 15m | ROBUST | 94.28% | 46.59% | 37.70% | 25.80% | 304 | 1.551 | 1.377 | 0.077 |
| 3. NY first 15-minute box + 1-minute FVG | XAUUSD | 15m | PROMISING | 131.61% | 40.72% | 40.67% | 23.86% | 302 | 1.756 | 1.439 | 0.072 |
| 3. NY first 15-minute box + 1-minute FVG | BRNUSD | 15m | ROBUST | 194.39% | 68.83% | 75.21% | 19.60% | 312 | 2.270 | 1.332 | 0.059 |
| 1. SP2L with trendline | NDXUSD | 15m | WEAK | 33.04% | 4.61% | 5.03% | 1.57% | 7 | 2.606 | 1.421 | 0.231 |

Full rows for all 308 selected configs are in `six_cost_check.csv`; for the failed modules the rows are dominated by compounded percent artifacts (e.g. a 1m VWAP pullback cell that is +1e14% gross before costs and -100% after costs), so the medians above and `oos_mean_r` in `six_cells.csv` are the fair comparison.

## 6. Pooled and best-cell results at 0.05% risk (and 1% footnote)

One chronological pool per scope from the saved trade R lists; a trade is skipped if it starts before the previous exit in the pool. `MC P12` is the gate-convention Monte Carlo at 1% risk on the pooled trade R list (unchanged by scaling).

| Scope | Risk | Trades | Net % | PF | Win rate | Max DD | Worst day | Worst month | Losing months | MC P12 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All cells (selected configs) | 0.05% | 53511 | -100.00% | 0.570 | 31.12% | 100.00% | 5.68% | -35.33% | 60 | 1.0 |
| WEAK+PROMISING+ROBUST cells | 0.05% | 2947 | 17.31% | 1.357 | 60.03% | 0.87% | 0.22% | -0.31% | 12 | 0.878 |
| ROBUST+PROMISING cells | 0.05% | 2910 | 16.94% | 1.358 | 60.00% | 0.87% | 0.16% | -0.31% | 13 | 0.869 |
| ROBUST cells only | 0.05% | 2274 | 15.37% | 1.373 | 56.60% | 0.47% | 0.17% | -0.29% | 10 | 0.871 |
| Best cell per module, pooled | 0.05% | 8939 | -5.30% | 0.982 | 40.18% | 18.90% | 0.86% | -2.82% | 29 | 1.0 |
| All cells (selected configs) | 1.00% | 53511 | -100.00% | 0.561 | 31.12% | 100.00% | 69.85% | -99.99% | 60 | 1.0 |
| WEAK+PROMISING+ROBUST cells | 1.00% | 2947 | 2,081.45% | 1.344 | 60.03% | 16.37% | 4.29% | -6.20% | 14 | 0.878 |
| ROBUST+PROMISING cells | 1.00% | 2910 | 1,954.15% | 1.347 | 60.00% | 16.37% | 3.26% | -6.20% | 13 | 0.869 |
| ROBUST cells only | 1.00% | 2274 | 1,476.81% | 1.328 | 56.60% | 9.21% | 3.38% | -5.72% | 10 | 0.871 |
| Best cell per module, pooled | 1.00% | 8939 | -88.06% | 0.985 | 40.18% | 99.29% | 16.12% | -44.71% | 29 | 1.0 |

Per-module best cells (best verdict tier first, then highest OOS net, among the module's 44 cells) and per-module pools:

| Module | Best cell | TF | Verdict | Best config | OOS net % (1%) | Module pool 0.05% net % | Module pool 0.05% DD | Module non-fail pool 0.05% net % |
|---|---|---|---|---|---:|---:|---:|---:|
| 1. SP2L with trendline | NDXUSD | 15m | WEAK | lookback=40;gap=price_gap;session=tokyo;buffer=0.1;tp=2R | 1.57% | -100.00% | 100.00% | 0.32% |
| 2a. VWAP bands: mean reversion | SPXUSD | 15m | FAIL_PROP | session_start=ny_open;stop_k=1.5;tp=2R | -44.07% | -98.74% | 98.74% | - |
| 2b. VWAP bands: trend pullback | NDXUSD | 15m | FAIL_PROP | session_start=ny_open;depth=vwap;tp=1:3 | 4.26% | -100.00% | 100.00% | - |
| 3. NY first 15-minute box + 1-minute FVG | NDXUSD | 15m | ROBUST | min_gap_atr=0.1;stop=gap_far;buffer=0.1;tp=1:2 | 200.73% | -9.05% | 11.87% | 16.94% |
| 4. RSI divergence | DAXEUR | 15m | FAIL_PROP | pivot_n=5;rsi=14;div=hidden;buffer=0.1;tp=3R | 32.10% | -99.99% | 99.99% | - |
| 5. Previous day high/low hunt | XAUUSD | 3m | FAIL_PROP | variant=continuation;level_buffer_atr=0.0;window_min=120;stop_buffer=0.05;tp=3R | 55.42% | -61.52% | 64.99% | - |
| 6. ICT Silver Bullet windows | LTCUSD | 5m | FAIL_PROP | window_mode=all3;fill=window_end;buffer=0.05;tp=window_hl | 297.30% | -81.04% | 81.11% | - |

## 7. Raw indicator statistics (the numbers the reels quote)

### 7.1 Previous-day high/low sweeps on 1-minute bars, 5 years

Levels = previous 00:00 UTC day high and low; a sweep is a trade beyond the level; returned = a bar closes back inside within 30/60/120 minutes of the first cross; continued = no close back inside within 120 minutes.

| Symbol | Days | Sweeps | Returned <=30m | Returned <=60m | Returned <=120m | Continued >120m | Returned 60m % | Median return (min) | Median excursion % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BRNUSD | 1289 | 1276 | 951 | 1006 | 1077 | 199 | 78.84% | 2.0 | 0.9787% |
| DAXEUR | 1547 | 1568 | 1315 | 1360 | 1400 | 168 | 86.73% | 1.0 | 0.4597% |
| DJIUSD | 1554 | 1601 | 1353 | 1405 | 1443 | 158 | 87.76% | 1.0 | 0.3902% |
| DSHUSD | 1779 | 1742 | 1415 | 1477 | 1535 | 207 | 84.79% | 1.0 | 2.4516% |
| ETHUSD | 1824 | 1653 | 1282 | 1349 | 1404 | 249 | 81.61% | 2.0 | 1.848% |
| EURUSD | 1561 | 1535 | 1310 | 1375 | 1414 | 121 | 89.58% | 1.0 | 0.2161% |
| LTCUSD | 1824 | 1660 | 1200 | 1298 | 1392 | 268 | 78.19% | 6.0 | 2.0056% |
| NDXUSD | 1554 | 1583 | 1244 | 1306 | 1357 | 226 | 82.5% | 1.0 | 0.5734% |
| SPXUSD | 1554 | 1612 | 1327 | 1378 | 1423 | 189 | 85.48% | 1.0 | 0.4099% |
| XAGUSD | 1552 | 1536 | 1349 | 1395 | 1414 | 122 | 90.82% | 1.0 | 0.8451% |
| XAUUSD | 1552 | 1513 | 1282 | 1331 | 1364 | 149 | 87.97% | 1.0 | 0.4421% |

The reel says for 5 months of gold: 106 crossings, 85 back inside within one hour, 47 crossed the same level again, 21 never returned. The per-symbol table shows the same behaviour on all 11 symbols: most crossings come back inside fast (median 1-3 minutes, because the 1-minute bar that crosses the level often closes back inside), and a minority (about 10-20%) continue.

### 7.2 RSI divergence delay (XAUUSD, last 5 months 2025-08-01..2025-12-30)

Reproduction of the reel's measurement: time from the pivot extreme to the close of the N-th confirmation candle, and the price move over that delay.

| TF | Pivot N | Delay (min) | Pivots in window | Median move pivot -> confirmation (USD) | Median move (ATR) |
|---|---:|---:|---:|---:|---:|
| 15m | 5 | 75 | 1239 | 9.7 | 1.668 |
| 15m | 3 | 45 | 1965 | 7.44 | 1.324 |
| 5m | 5 | 25 | 3578 | 5.27 | 1.647 |
| 5m | 3 | 15 | 5661 | 4.22 | 1.315 |

On 15-minute gold the reproduction gives 9.70 USD at N=5 (reel: 9.75 USD, 75 minutes) and 7.44 USD at N=3 (reel: 7.41 USD, 45 minutes). So the reel's delay numbers are correct; the reel itself notes this measures delay, not win rate, and section 3 (4. RSI divergence) shows the win-rate answer: the edge after costs is negative.

## 8. Verdict: which of the six has an edge after costs?

- **As a family:** across 308 cells there are 8 ROBUST, 2 PROMISING and 1 WEAK cells. The median selected config is 6.91% OOS gross and -61.12% OOS after costs; 51/308 cells are positive OOS after costs. The summed gross number (about 8 million percent) is a compounding artifact of a few cells with thousands of trades.
- **Per indicator (best cell of each, section 9):**
  - **1. SP2L with trendline:** best cell NDXUSD 15m (WEAK), OOS net 1.57% at 1% risk; module mean OOS -47.66%, median -40.08%, 2/44 cells positive OOS. Positive OOS in this cell only, but fails walk-forward and neighbour stability; likely selection noise.
  - **2a. VWAP bands: mean reversion:** best cell SPXUSD 15m (FAIL_PROP), OOS net -44.07% at 1% risk; module mean OOS -85.55%, median -94.06%, 0/44 cells positive OOS. No edge after costs: the best cell of this module is itself negative or prop-failing.
  - **2b. VWAP bands: trend pullback:** best cell NDXUSD 15m (FAIL_PROP), OOS net 4.26% at 1% risk; module mean OOS -75.67%, median -100.00%, 1/44 cells positive OOS. No edge after costs: the best cell of this module is itself negative or prop-failing.
  - **3. NY first 15-minute box + 1-minute FVG:** best cell NDXUSD 15m (ROBUST), OOS net 200.73% at 1% risk; module mean OOS 30.13%, median 27.98%, 31/44 cells positive OOS. This is the only tier that passes every gate (WF, stability, MC) and still needs a demo forward test before real money.
  - **4. RSI divergence:** best cell DAXEUR 15m (FAIL_PROP), OOS net 32.10% at 1% risk; module mean OOS -86.00%, median -99.39%, 1/44 cells positive OOS. No edge after costs: the best cell of this module is itself negative or prop-failing.
  - **5. Previous day high/low hunt:** best cell XAUUSD 3m (FAIL_PROP), OOS net 55.42% at 1% risk; module mean OOS -51.87%, median -55.78%, 3/44 cells positive OOS. No edge after costs: the best cell of this module is itself negative or prop-failing.
  - **6. ICT Silver Bullet windows:** best cell LTCUSD 5m (FAIL_PROP), OOS net 297.30% at 1% risk; module mean OOS -7.91%, median 0.00%, 13/44 cells positive OOS. No edge after costs: the best cell of this module is itself negative or prop-failing.
- **What this means in practice for Arian:** the reels are indicator demos, and when a mechanical entry/stop/target is added, most indicators lose after spread and commission. The indicators that trade very often (VWAP bands, RSI divergence on 1m/3m, PDHL sweeps) produce thousands of trades, breach the prop limits at 1% risk and are still negative at 0.05% risk. Only the NY first-15-minute box + FVG idea passed the gates: eight ROBUST cells on four symbols and three timeframes (DAXEUR 3m/5m/15m, NDXUSD 3m/5m/15m, DJIUSD 15m, BRNUSD 15m) plus two PROMISING cells (LTCUSD 15m, XAUUSD 15m). The common config in those cells is: FVG closes outside the box, stop at the box opposite edge, target 1x box height or 1:2/1:3. That is a real candidate for a demo forward test, not yet a proven edge.

## 9. Numbers that matter (best cell of each reel)

| # | Indicator / strategy | Best cell | TF | Trades IS / OOS | Net % IS / OOS | PF IS / OOS | WR OOS | Max DD OOS | Worst day OOS | Mean R OOS | Verdict |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | SP2L with trendline | NDXUSD | 15m | 31 / 7 | 4.6% / 1.6% | 1.28 / 1.42 | 57.1% | 1.30% | 1.30% | 0.231 | WEAK |
| 2a | VWAP bands: mean reversion | SPXUSD | 15m | 2075 / 854 | -90.6% / -44.1% | 0.83 / 0.87 | 40.6% | 44.62% | 5.44% | -0.061 | FAIL_PROP |
| 2b | VWAP bands: trend pullback | NDXUSD | 15m | 6767 / 350 | -99.0% / 4.3% | 0.95 / 1.02 | 33.1% | 22.44% | 10.39% | 0.030 | FAIL_PROP |
| 3 | NY first 15-minute box + 1-minute FVG | NDXUSD | 15m | 705 / 294 | 1,147.0% / 200.7% | 1.59 / 1.76 | 51.7% | 10.07% | 1.36% | 0.385 | ROBUST |
| 4 | RSI divergence | DAXEUR | 15m | 1076 / 479 | -24.4% / 32.1% | 0.96 / 1.09 | 37.6% | 22.95% | 4.51% | 0.070 | FAIL_PROP |
| 5 | Previous day high/low hunt | XAUUSD | 3m | 858 / 367 | -77.2% / 55.4% | 0.73 / 1.27 | 42.8% | 12.04% | 4.21% | 0.129 | FAIL_PROP |
| 6 | ICT Silver Bullet windows | LTCUSD | 5m | 2654 / 1083 | 175.3% / 297.3% | 1.02 / 1.27 | 65.8% | 22.87% | 6.94% | 0.136 | FAIL_PROP |

(All figures at 1% risk per trade from the cell's stored trade list; worst day = largest single-day equity drop at 1% risk. At 0.05% risk these percentages scale down about 20x.)

## 10. Files

- `results/six_indicator_strategies/six_cells.csv` — all cells: verdict, best config, IS/OOS metrics, WF, stability, MC, flags.
- `six_top_cells.csv`, `six_best_cells.csv` — ranked cells and best cell per module.
- `six_module_summary.csv`, `six_module_tf_summary.csv`, `six_tf_summary.csv` — aggregates.
- `six_step_summary.csv` — fixed-base one-factor sensitivity summary. (`six_fixed_matrix.csv`, 2,948 rows, 616 KB, stays in the local workspace with the per-cell `_state/` files; regenerate it with `python/six_indicator_strategies/run_study.py --assemble-only`.)
- `six_walkforward_folds.csv`, `six_stability_neighbors.csv` — folds and neighbour rows.
- `six_cost_check.csv`, `six_pooled.csv` — gross vs costed runs and pooled 0.05%/1% tables.
- `six_pdhl_sweep_stats.csv`, `six_rsi_delay_stats.csv` — raw indicator statistics.
- Code: `python/six_indicator_strategies/{engine,run_study,cost_check,stats,make_report}.py`; per-cell state and per-module done markers in `results/six_indicator_strategies/_state/`.

## 11. خلاصهٔ فارسی

این گزارش شش اندیکاتور اینستاگرام (SP۲L با خط روند، VWAP با باندهای انحراف معیار، باکس ۱۵ دقیقه اول نیویورک با FVG یک‌دقیقه‌ای، واگرایی RSI، شکار سقف و کف روز قبل، و پنجره‌های Silver Bullet) را به راهبرد کامل با ورود، استاپ، تارگت و خروج تبدیل کرده و روی ۱۱ نماد، ۵ سال داده (۲۰۲۱ تا ۲۰۲۵) و چهار تایم‌فریم ورود (۱، ۳، ۵ و ۱۵ دقیقه) و در هر دو جهت با همان هزینه‌های گزارش‌های قبلی تست کرده است. ویدئوها فقط اندیکاتور بودند؛ تمام انتخاب‌های اختیاری به پارامتر تبدیل شد و گزینه‌های جایگزین تست شد.

- **نتیجهٔ کلی:** از ۳۰۸ سلول، ۸ سلول ROBUST، ۲ سلول PROMISING و ۱ سلول WEAK شد و بقیه ناموفق بودند. میانهٔ بازده OOS کانفیگ‌های انتخابی بدون هزینه ۶٫۹۱% و با هزینه -۶۱٫۱۲% است و فقط ۵۱ سلول از ۳۰۸ بعد از هزینه مثبت است؛ یعنی اکثریت بعد از هزینه ضرر می‌دهند.
- **بهترین سلول هر اندیکاتور (ریسک ۱٪):** SP۲L with trendline: NDXUSD ۱۵m (WEAK) با OOS ۱٫۵۷%؛ VWAP bands: mean reversion: SPXUSD ۱۵m (FAIL_PROP) با OOS -۴۴٫۰۷%؛ VWAP bands: trend pullback: NDXUSD ۱۵m (FAIL_PROP) با OOS ۴٫۲۶%؛ NY first ۱۵-minute box + ۱-minute FVG: NDXUSD ۱۵m (ROBUST) با OOS ۲۰۰٫۷۳%؛ RSI divergence: DAXEUR ۱۵m (FAIL_PROP) با OOS ۳۲٫۱۰%؛ Previous day high/low hunt: XAUUSD ۳m (FAIL_PROP) با OOS ۵۵٫۴۲%؛ ICT Silver Bullet windows: LTCUSD ۵m (FAIL_PROP) با OOS ۲۹۷٫۳۰%.
- **ریسک ۰٫۰۵٪، همهٔ سلول‌ها:** بازده -۱۰۰٫۰۰% در ۵ سال، حداکثر افت ۱۰۰٫۰۰%، بدترین روز ۵٫۶۸%، بدترین ماه -۳۵٫۳۳%، ماه‌های منفی ۶۰، P۱۲ مونت‌کارلو ۱.۰.
- **ریسک ۰٫۰۵٪، سلول‌های غیرناموفق:** بازده ۱۷٫۳۱% در ۵ سال، حداکثر افت ۰٫۸۷%، بدترین روز ۰٫۲۲%، بدترین ماه -۰٫۳۱%، ماه‌های منفی ۱۲، P۱۲ مونت‌کارلو ۰.۸۷۸.
- **ریسک ۰٫۰۵٪، سلول‌های ROBUST و PROMISING:** بازده ۱۶٫۹۴% در ۵ سال، حداکثر افت ۰٫۸۷%، بدترین روز ۰٫۱۶%، بدترین ماه -۰٫۳۱%، ماه‌های منفی ۱۳، P۱۲ مونت‌کارلو ۰.۸۶۹.
- **ریسک ۰٫۰۵٪، بهترین سلول هر ماژول با هم:** بازده -۵٫۳۰% در ۵ سال، حداکثر افت ۱۸٫۹۰%، بدترین روز ۰٫۸۶%، بدترین ماه -۲٫۸۲%، ماه‌های منفی ۲۹، P۱۲ مونت‌کارلو ۱.۰.
- **آمار خام شکار سقف و کف روز قبل:** در ۱۱ نماد ۱۷۲۷۹ شکار ثبت شد؛ ۱۴۶۸۰ مورد (حدود ۸۵٫۰%) در کمتر از یک ساعت برگشت و ۲۰۵۶ مورد بیش از دو ساعت ادامه داشت. بیشتر برگشت‌ها در ۱ تا ۳ دقیقه اول رخ می‌دهد.
- **تأخیر واگرایی RSI روی طلای ۱۵ دقیقه (۵ ماه آخر):** با N=۵ میانهٔ حرکت ۹٫۷۰ دلار در ۷۵ دقیقه (عدد ویدئو: ۹٫۷۵ دلار) و با N=۳ برابر ۷٫۴۴ دلار در ۴۵ دقیقه (عدد ویدئو: ۷٫۴۱ دلار)؛ پس عددهای ویدئو درست است، ولی همان‌طور که خود ویدئو گفته این تأخیر است نه نرخ برد. بک‌تست نشان می‌دهد لبهٔ معاملاتی بعد از هزینه‌ها منفی است.
- **تنها استثنا:** هر ۸ سلول ROBUST و هر ۲ سلول PROMISING از ریل سوم (باکس ۱۵ دقیقه اول نیویورک + FVG) هستند؛ پنج اندیکاتور دیگر هیچ سلولی بالاتر از WEAK ندارند. یعنی فقط همین یک ایده لبهٔ بعد از هزینه نشان داد و آن هم باید با ریسک ۰٫۰۵٪ روی دمو فوروارد تست شود.
- **دو اصلاح در مسیر ساخت:** اول، در نسخهٔ اول اندیکاتور Silver Bullet تارگت «سقف/کف پنجره» از کل پنجره (شامل کندل‌های بعد از ورود) محاسبه می‌شد که نگاه به آینده بود؛ اصلاح شد و کل ماژول دوباره اجرا شد و دیگر هیچ سلول ROBUST ندارد. دوم، درصدهای ریسک ۱٪ به‌خاطر مرکب‌شدن در ماژول‌هایی با هزاران معامله عددهای غیرواقعی می‌سازند؛ به همین دلیل میانهٔ OOS و میانگین R هر معامله هم گزارش شده است.
