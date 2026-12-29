# ICT 2024 New York Session Model: 11 Symbols, 5 Years — Buffy's Precise Version of the 4 Posted Principles

**The source is an Instagram post, not a rule sheet.** The post (https://www.instagram.com/p/DhQUn2cDHSP/, @liquidity_slayer, caption "ICT 2024 Trading Models......") has only 2 slides. Slide 1 is a cover: "TWO SESSIONS. TWO MODELS. 01 NEW YORK SESSION MODEL, 02 ASIA SESSION MODEL" with a THREAD badge. Slide 2 lists 4 New York principles and gives **no entry, stop, target, timeframe or number**. Everything numeric in this study is therefore **Buffy's precise version of the 4 posted principles**, fixed before the holdout was read, run on the repo's 11 symbols, 5 years of Dukascopy 1-minute bid data, same costs, same IS/OOS split, same walk-forward / Monte Carlo / SGB prop checks and same ROBUST/PROMISING gates as the earlier reports. The Asia Session Model is only named on the cover: the post shows no Asia slide, so it is **not** coded and no Asia rules are invented here.

## 0. Scope, data, assumptions and headline

- **Data:** Dukascopy 1-minute bid, 2021-01-01..2025-12-30, 11 symbols (NDXUSD, DJIUSD, SPXUSD, DAXEUR, EURUSD, XAUUSD, XAGUSD, BRNUSD, ETHUSD, LTCUSD, DSHUSD). Day boundary 00:00 UTC (daily candles, previous-day high/low, bias and swap nights follow the repo convention). Sessions are converted to **America/New_York with DST** per day.
- **Account and sizing:** $10,000, risk per trade 0.05% (main tables) with 1% beside it; stop distance = sweep extreme +/- 0.10 x ATR(14); units = risk budget / stop distance, leverage cap 100x (10x crypto).
- **Costs:** half spread per side, 4.20 USD/lot round trip commission on FX and metals (zero on indices, oil and crypto), swap 0.015% of notional per calendar night held (all identical to the earlier studies, `BE._costs`).
- **Split:** IS 2021-01-01..2024-06-30 (1277 days), locked holdout 2024-07-01..2025-12-30 (548 days). Selection of the best configuration per (symbol, signal TF) cell uses IS only; the full grid is reported anyway.
- **Robustness per row:** IS and OOS Net Profit, PF, WR, Max DD, worst day, trades, Avg Daily Profit; walk-forward 4 fixed folds (2022H2, 2023H1, 2023H2, 2024H1; 1% risk, positive fold = net > 0 and >= 1 trade); Monte Carlo 1000 resamples (bootstrap of the full-sample trade R sequence, 1% risk compounding, P12 = share of paths with max DD >= 12%); neighbour stability (share of the 13 one-step grid neighbours that are OOS-positive); overfitting flags; SGB prop checks: daily loss < 5% of day-start balance, total loss < 12%, under-30-second rule (profit from trades held < 30 s <= 20% of the 8% stage target = 160 USD on 10,000).
- **Gates (same as earlier reports):** IS-valid = >= 30 IS trades + IS net > 0 + IS prop pass; **ROBUST** = IS-valid, OOS net > 0, >= 30 OOS trades, OOS prop pass, WF >= 3/4, neighbour stability on, MC P12 <= 0.50; **PROMISING** = same OOS bar with WF >= 2/4 or stability on; WEAK / FAIL_PROP_OOS / FAIL_IS / FAIL_PROP otherwise.

### Headline

- **Post:** 2 slides only; 4 New York principles (bias first, liquidity target, wait for the killzone, "the sweep is not the entry, the sweep creates the conditions for the entry"); no numbers; the Asia model is named on the cover only and is not taught in the post.
- **Grid:** 3 killzones x 4 sweep levels x 3 confirmations x 5 target modes (base "pool else 3R" + the 4 named variants) x 3 biases = **540 configurations per cell**, 44 cells (11 symbols x 4 signal TFs 1m/3m/5m/15m) = **23,760 rows** in `grid_full.csv`. IS-valid rows: 1,088; OOS-positive with OOS trades: 4,190; IS-valid and OOS-positive with >= 30 OOS trades: 84. Gate labels over the full grid: ROBUST 8, PROMISING 66, WEAK 206, FAIL_PROP_OOS 808, FAIL_PROP 22672.
- **Base configuration (every dimension at its default: NY AM 08:30-11:00 ET, Asian high/low sweep, MSS, pool-else-3R target, daily premium/discount bias):** positive OOS on 9 of 44 cells; SGB prop pass on 8 of 44 cells in IS and 9 of 44 in OOS; gate labels: FAIL_PROP 41, FAIL_PROP_OOS 3. Mean across the 44 base cells: IS -14.36%, OOS -7.70%. All base trades in R units: IS total -726.8R (mean -0.37R, WR 24.3%, PF 0.63), OOS total -358.2R (mean -0.42R, WR 23.7%, PF 0.58), full -1085.1R = -54.25% simple at 0.05% risk per trade (-1085.08% at 1%).
- **IS-selected configuration per cell (the only honest "best" number):** positive OOS on 8 of 44 cells; gate labels: FAIL_PROP 4, FAIL_PROP_OOS 32, PROMISING 3, WEAK 5. All selected trades in R units: IS 1522.9R (2697 trades, mean 0.56R), OOS -362.4R (1074 trades, mean R -0.34R, WR 31.3%, PF 0.61), full 1160.5R = 58.03% simple at 0.05% risk per trade (1160.52% at 1%). Mean across the 44 selected cells: IS 84.12%, OOS -7.61%.
- **Verdict:** the model as posted has no numbers and, in this precise version, **fails at the portfolio level**: the base rule is losing after costs in IS and only 9/44 base cells are OOS-positive; IS-selection does not survive the holdout (only 3 of 44 cells reach PROMISING and 8 of 23,760 grid rows reach ROBUST, all on a single small corner of the grid: NDXUSD 15m and DAXEUR 5m, plus LTCUSD 3m/15m in the NY PM killzone). Those few cells are too thin (30-46 OOS trades) to call a general edge.

## 1. What the post actually says

| Slide | Content (as given) | Numbers / rules |
|---|---|---|
| 1 (cover) | "TWO SESSIONS. TWO MODELS. 01 NEW YORK SESSION MODEL, 02 ASIA SESSION MODEL" with a THREAD badge | none |
| 2 | "ICT 2024 New York Model" — 4 principles: (1) start with directional bias, daily and weekly framework first, premium and discount arrays, the most likely draw on liquidity, mark major highs, lows and inefficiencies; (2) define the liquidity target: REH/REL, previous session highs/lows, daily highs/lows, NDOG and NWOG references, external and internal pools; (3) wait for the killzone, the New York dealing range time windows, let price develop first; (4) watch for the liquidity sweep — "the sweep is not the entry, the sweep creates the conditions for the entry" | none |

Notes on what is **not** in the post:

- No numbers at all: no killzone clock times, no bias formula, no stop, no target, no timeframe, no risk model.
- **The Asia Session Model is only named on the cover.** There is no Asia slide in the carousel, so this study does not code or describe an Asia model; nothing about it is claimed as taught content.
- REH/REL, NDOG/NWOG, external/internal pools, premium/discount and draw on liquidity are named as concepts only; their exact definitions used here are stated in section 2 and are Buffy's choices.

## 2. Buffy's precise version of the 4 posted principles

### Principle -> coded rule

| Posted principle | Coded as (precise version) |
|---|---|
| 1. Directional bias first (daily/weekly framework, premium/discount, draw on liquidity) | Bias on the completed UTC daily candle: **bullish** if previous day close > previous day open AND the price at killzone open is below the 50% mark of the last 5 completed daily candles' range (premium/discount); **bearish** mirror (previous day close < open and killzone-open price above the 50% mark). Only the bias direction is traded. Variants: bias **off** (both sides), **H1 50-EMA** (last completed H1 bar close above/below EMA50 at killzone open). The weekly framework and draw on liquidity are not coded separately (no rule in the post). |
| 2. Liquidity target (REH/REL, previous session highs/lows, daily highs/lows, NDOG/NWOG, external/internal pools) | Four sweep levels: **Asian high/low** (00:00-08:00 ET same day); **previous day high/low** (last completed UTC daily candle); **previous NY session high/low** (most recent prior ET day's 08:30-16:00 ET window); **relative equal highs/lows** (last confirmed 15m swing and the most recent earlier 15m swing within 5 points/pips, checked over the last 6 earlier swings; 15m swing = high/low above/below the bars on both sides, confirmed on the next 15m close). The same four pools (all of them) are the **opposing target pools**. NDOG/NWOG are not coded separately (the previous-day high/low covers the daily level). |
| 3. Wait for the killzone, let price develop | Killzone **NY AM 08:30-11:00 ET** (base); variants **07:00-10:00 ET** and **NY PM 13:30-16:00 ET**. Setups are only looked for on closed signal bars inside the killzone; time exit 16:00 ET. |
| 4. Liquidity sweep; "the sweep is not the entry, the sweep creates the conditions for the entry" | Sweep = a closed signal-TF bar inside the killzone trades beyond the level and closes back inside it. The entry needs a **market structure shift**: first close beyond the most recent opposing signal-TF swing after the sweep (variant: + displacement = MSS bar body >= 1.5 x average body of the previous 14 signal bars). Entry is a **limit** at the far edge of the first FVG of the MSS leg (long: lower edge of the first bullish FVG; short: upper edge of the first bearish FVG), or 50% of the MSS leg when there is no FVG. Variant: sweep only, market entry at the next signal bar open. |

### Parameters fixed before the holdout

| # | Item | Rule |
|---|---|---|
| 1 | Clock | America/New_York, DST aware; killzones 08:30-11:00 ET (base), 07:00-10:00 ET, 13:30-16:00 ET |
| 2 | Day boundary | 00:00 UTC for daily candles, previous-day level and swap nights (repo convention) |
| 3 | Daily bias range | last 5 completed UTC daily candles: midpoint = (max high - min low) / 2; strict inequalities |
| 4 | H1 EMA bias | EMA50 on H1 bars built from 1m data, seeded with the first H1 close; last H1 bar closed before killzone open |
| 5 | Asian level | high/low of 1m bars with ET time in [00:00, 08:00) on the same ET date |
| 6 | Previous NY session | high/low of the most recent earlier ET date that has bars in [08:30, 16:00) ET |
| 7 | REH/REL tolerance | 5 x point size: NDX/DJI/SPX/DAX 1.0, BRN 0.01, EURUSD 0.0001, XAUUSD 0.01, XAGUSD 0.001, ETH/LTC 0.01, DSH 0.0001 |
| 8 | Signal swings (MSS) | 1-bar swing on the signal TF (high > both neighbours / low < both neighbours), confirmed on the next bar close; most recent opposing swing before the sweep bar |
| 9 | Sweep | closed signal bar inside killzone with low < level and close > level (long) / high > level and close < level (short) |
| 10 | Displacement | MSS bar body >= 1.5 x mean body of the previous 14 signal bars |
| 11 | FVG | long: first bar k in the leg with low[k] > high[k-2] (k-2 >= sweep bar), limit = high[k-2] (lower/far edge); short mirror |
| 12 | Entry | limit; fill at limit or better (gap through the limit fills at the bar open); cancel if a 1m bar takes the sweep extreme first (cancel wins a tie) or after 10 signal candles without fill; also cancelled at 16:00 ET |
| 13 | Stop | sweep extreme -/+ 0.10 x ATR(14) of the signal TF (Wilder) |
| 14 | Targets | base: nearest opposing pool (min high pool above entry for a long / max low pool below entry for a short), else 3R; variants: fixed 2R, fixed 3R, half at 1R + stop to breakeven + runner to the pool (else 3R), pool only (skip if no pool) |
| 15 | Exit mechanics | stop/target/time checks on 1m bars from the bar after fill; stop wins a tie inside a bar; gaps fill at the bar open; time exit at the open of the 16:00 ET bar |
| 16 | Frequency | at most one setup order per killzone session per symbol (placed or cancelled, no second attempt that session) |
| 17 | Costs | half spread per side + commission (4.20 USD/lot RT on EURUSD/XAUUSD/XAGUSD only) + swap 0.015% of notional per UTC night; R clipped to +/-8R; leverage cap 100x (10x crypto) |
| 18 | Signal TFs | 1m, 3m, 5m, 15m, built on the UTC clock grid from 1m bars; closed bars only, no look-ahead |

## 3. Variant matrix and selection

| Dimension | Options |
|---|---|
| Killzone | `ny_am` 08:30-11:00 ET (base), `ny_early` 07:00-10:00 ET, `ny_pm` 13:30-16:00 ET |
| Sweep level | `asian` (base), `prev_day`, `prev_ny`, `reh_rel` |
| Confirmation | `mss` (base), `mss_disp` (+ displacement), `sweep_only` (market entry at the next signal bar open) |
| Target | `pool_else_3r` (base; nearest opposing pool else 3R), `fixed_2r`, `fixed_3r`, `half_1r_runner_pool`, `pool_only` |
| Bias | `daily` (base), `off`, `ema50_h1` |

The request says "target (4)" and then lists the base rule plus the four target variants (fixed 2R, fixed 3R, half at 1R then runner to the pool, pool only). All five options are run, so the grid is 3 x 4 x 3 x 5 x 3 = 540 per cell (44 cells = 11 symbols x 4 TFs, 23,760 rows, `grid_full.csv`). Every row carries IS, OOS, walk-forward, Monte Carlo, overfitting flags, SGB prop checks and the gate label.

Overfitting flags used per row: `SIGN_FLIP` (IS net > 0 and OOS net <= 0), `WF_LE_1_OF_4`, `MC_P12_GT_50`, `OOS_TRADES_LT_30`, `OOS_PROP_FAIL`, `OOS_DD_GE_12`; `overfit_flag` is true when at least one flag is present.

## 4. Results

### 4.1 Base configuration (every dimension at its default): 44 cells

0.05% risk columns are the same trades scaled to 0.05% risk per trade; all other columns are 1% risk. `AvgD` = OOS average daily profit in USD at 1% risk. `WF` = positive fixed walk-forward folds; `MC P12` = bootstrap share with max DD >= 12%; `nb%` = share of one-step grid neighbours that are OOS-positive.

| Symbol | TF | IS tr | IS net % | IS PF | IS WR % | IS DD % | IS worst day % | IS prop | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS worst day % | OOS prop | IS 0.05% net % | OOS 0.05% net % | AvgD $ | WF | MC P12 | nb% | Overfit flags | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| NDXUSD | 1 | 56 | -39.76% | 0.18 | 7.1 | 39.76% | 2.12% | FAIL | 23 | 3.66% | 1.17 | 21.7 | 9.77% | 1.51% | PASS | -2.47% | 0.22% | 0.67 | 0/4 | 1.00 | 31 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30 | FAIL_PROP |
| NDXUSD | 3 | 58 | -16.12% | 0.66 | 22.4 | 21.69% | 1.63% | FAIL | 27 | 7.79% | 1.37 | 29.6 | 8.44% | 1.61% | PASS | -0.81% | 0.42% | 1.42 | 1/4 | 0.96 | 38 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30 | FAIL_PROP |
| NDXUSD | 5 | 60 | -7.17% | 0.83 | 31.7 | 12.57% | 1.55% | FAIL | 26 | -6.32% | 0.69 | 26.9 | 10.68% | 1.25% | FAIL | -0.32% | -0.31% | -1.15 | 2/4 | 0.93 | 23 | MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP |
| NDXUSD | 15 | 36 | -10.91% | 0.54 | 33.3 | 12.46% | 1.10% | FAIL | 15 | 1.71% | 1.17 | 33.3 | 4.16% | 1.09% | PASS | -0.57% | 0.09% | 0.31 | 0/4 | 0.64 | 46 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30 | FAIL_PROP |
| DJIUSD | 1 | 37 | -16.95% | 0.55 | 16.2 | 23.18% | 2.26% | FAIL | 20 | -0.68% | 0.97 | 30.0 | 8.48% | 1.72% | FAIL | -0.88% | -0.00% | -0.12 | 1/4 | 0.97 | 23 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP |
| DJIUSD | 3 | 49 | -7.36% | 0.81 | 24.5 | 20.82% | 1.80% | FAIL | 24 | -4.05% | 0.78 | 29.2 | 9.59% | 1.41% | FAIL | -0.33% | -0.19% | -0.74 | 2/4 | 0.91 | 15 | MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP |
| DJIUSD | 5 | 54 | -13.40% | 0.68 | 25.9 | 19.87% | 1.47% | FAIL | 32 | -8.14% | 0.63 | 34.4 | 15.95% | 1.40% | FAIL | -0.67% | -0.41% | -1.49 | 3/4 | 0.97 | 15 | MC_P12_GT_50;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| DJIUSD | 15 | 37 | -12.69% | 0.48 | 35.1 | 15.50% | 1.20% | FAIL | 18 | -4.54% | 0.55 | 44.4 | 7.02% | 1.31% | FAIL | -0.66% | -0.23% | -0.83 | 1/4 | 0.87 | 0 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP |
| SPXUSD | 1 | 47 | -18.05% | 0.61 | 14.9 | 25.90% | 1.93% | FAIL | 20 | -7.32% | 0.61 | 30.0 | 10.66% | 2.00% | FAIL | -0.92% | -0.36% | -1.34 | 1/4 | 0.99 | 23 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP |
| SPXUSD | 3 | 57 | -12.78% | 0.73 | 31.6 | 16.99% | 1.94% | FAIL | 30 | -4.37% | 0.83 | 30.0 | 8.53% | 2.53% | FAIL | -0.64% | -0.19% | -0.80 | 1/4 | 0.97 | 8 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_PROP_FAIL | FAIL_PROP |
| SPXUSD | 5 | 54 | 13.77% | 1.35 | 44.4 | 8.06% | 1.87% | PASS | 22 | -9.11% | 0.49 | 27.3 | 10.55% | 1.71% | FAIL | 0.70% | -0.47% | -1.66 | 2/4 | 0.64 | 0 | SIGN_FLIP;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| SPXUSD | 15 | 34 | 2.90% | 1.19 | 55.9 | 8.96% | 1.22% | PASS | 16 | -5.79% | 0.42 | 37.5 | 5.79% | 1.19% | FAIL | 0.15% | -0.29% | -1.06 | 3/4 | 0.23 | 15 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| DAXEUR | 1 | 45 | -5.95% | 0.87 | 20.0 | 16.25% | 2.02% | FAIL | 17 | -19.68% | 0.00 | 0.0 | 19.68% | 1.57% | FAIL | -0.23% | -1.08% | -3.59 | 1/4 | 0.99 | 8 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| DAXEUR | 3 | 41 | -15.88% | 0.57 | 19.5 | 20.16% | 2.09% | FAIL | 20 | -6.42% | 0.63 | 25.0 | 10.51% | 1.62% | FAIL | -0.82% | -0.31% | -1.17 | 1/4 | 0.98 | 0 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP |
| DAXEUR | 5 | 41 | -5.49% | 0.84 | 26.8 | 12.72% | 1.52% | FAIL | 21 | -1.33% | 0.92 | 19.0 | 9.62% | 1.31% | FAIL | -0.24% | -0.03% | -0.24 | 2/4 | 0.87 | 8 | MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP |
| DAXEUR | 15 | 23 | 2.10% | 1.15 | 39.1 | 4.25% | 1.11% | PASS | 10 | -2.60% | 0.59 | 30.0 | 3.39% | 1.11% | FAIL | 0.12% | -0.13% | -0.47 | 2/4 | 0.16 | 15 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP |
| EURUSD | 1 | 40 | -23.54% | 0.52 | 17.5 | 25.93% | 2.61% | FAIL | 17 | -26.47% | 0.00 | 5.9 | 26.47% | 4.66% | FAIL | -1.27% | -1.51% | -4.83 | 1/4 | 1.00 | 0 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| EURUSD | 3 | 50 | -20.06% | 0.58 | 24.0 | 22.17% | 2.66% | FAIL | 25 | -22.21% | 0.23 | 12.0 | 22.21% | 2.86% | FAIL | -1.06% | -1.23% | -4.05 | 1/4 | 1.00 | 15 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| EURUSD | 5 | 48 | -7.29% | 0.82 | 29.2 | 19.42% | 2.17% | FAIL | 25 | -26.17% | 0.12 | 8.0 | 26.17% | 2.69% | FAIL | -0.32% | -1.49% | -4.78 | 2/4 | 1.00 | 8 | MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| EURUSD | 15 | 34 | -15.70% | 0.38 | 29.4 | 17.52% | 1.47% | FAIL | 12 | -5.31% | 0.38 | 33.3 | 6.66% | 1.28% | FAIL | -0.84% | -0.27% | -0.97 | 1/4 | 0.95 | 23 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP |
| XAUUSD | 1 | 48 | -22.14% | 0.58 | 14.6 | 30.32% | 1.92% | FAIL | 14 | 11.02% | 1.97 | 35.7 | 5.16% | 1.46% | PASS | -1.19% | 0.56% | 2.01 | 0/4 | 0.96 | 46 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30 | FAIL_PROP |
| XAUUSD | 3 | 58 | -14.52% | 0.74 | 19.0 | 20.17% | 1.86% | FAIL | 13 | -1.54% | 0.82 | 38.5 | 7.91% | 1.29% | FAIL | -0.71% | -0.07% | -0.28 | 1/4 | 0.95 | 38 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP |
| XAUUSD | 5 | 45 | 1.02% | 1.03 | 33.3 | 12.24% | 1.57% | FAIL | 15 | 0.11% | 1.01 | 26.7 | 6.38% | 1.22% | PASS | 0.09% | 0.03% | 0.02 | 2/4 | 0.67 | 8 | MC_P12_GT_50;OOS_TRADES_LT_30 | FAIL_PROP |
| XAUUSD | 15 | 22 | -6.45% | 0.54 | 27.3 | 6.45% | 1.19% | FAIL | 12 | -8.22% | 0.12 | 16.7 | 8.22% | 1.08% | FAIL | -0.32% | -0.43% | -1.50 | 1/4 | 0.79 | 31 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP |
| XAGUSD | 1 | 63 | -54.96% | 0.28 | 14.3 | 54.96% | 4.41% | FAIL | 25 | -21.85% | 0.32 | 16.0 | 21.85% | 3.31% | FAIL | -3.80% | -1.19% | -3.99 | 0/4 | 1.00 | 0 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| XAGUSD | 3 | 72 | -46.01% | 0.32 | 23.6 | 50.48% | 3.24% | FAIL | 29 | -2.98% | 0.90 | 31.0 | 9.76% | 1.94% | FAIL | -2.97% | -0.12% | -0.54 | 1/4 | 1.00 | 23 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP |
| XAGUSD | 5 | 68 | -40.58% | 0.37 | 27.9 | 40.67% | 3.16% | FAIL | 26 | -7.42% | 0.72 | 34.6 | 9.25% | 2.66% | FAIL | -2.51% | -0.36% | -1.35 | 0/4 | 1.00 | 8 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP |
| XAGUSD | 15 | 35 | -16.37% | 0.41 | 37.1 | 16.37% | 1.68% | FAIL | 12 | 0.50% | 1.08 | 50.0 | 3.56% | 1.29% | PASS | -0.87% | 0.03% | 0.09 | 0/4 | 0.87 | 46 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30 | FAIL_PROP |
| BRNUSD | 1 | 40 | -34.41% | 0.25 | 10.0 | 34.41% | 2.86% | FAIL | 23 | -25.91% | 0.22 | 8.7 | 28.86% | 2.68% | FAIL | -2.05% | -1.47% | -4.73 | 1/4 | 1.00 | 0 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| BRNUSD | 3 | 55 | -21.54% | 0.64 | 16.4 | 32.54% | 3.39% | FAIL | 23 | -17.80% | 0.36 | 8.7 | 18.91% | 1.85% | FAIL | -1.13% | -0.95% | -3.25 | 1/4 | 1.00 | 8 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| BRNUSD | 5 | 49 | -1.89% | 0.96 | 26.5 | 13.58% | 1.72% | FAIL | 18 | -15.74% | 0.22 | 11.1 | 16.38% | 2.21% | FAIL | -0.03% | -0.84% | -2.87 | 1/4 | 0.97 | 0 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| BRNUSD | 15 | 26 | -9.12% | 0.52 | 30.8 | 12.26% | 1.30% | FAIL | 16 | -8.13% | 0.40 | 25.0 | 8.13% | 1.63% | FAIL | -0.46% | -0.41% | -1.48 | 0/4 | 0.90 | 8 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP |
| ETHUSD | 1 | 52 | -42.01% | 0.33 | 13.5 | 42.01% | 3.47% | FAIL | 17 | -21.59% | 0.00 | 0.0 | 21.59% | 2.09% | FAIL | -2.62% | -1.20% | -3.94 | 0/4 | 1.00 | 0 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| ETHUSD | 3 | 73 | -44.18% | 0.31 | 15.1 | 47.71% | 3.11% | FAIL | 23 | -7.31% | 0.68 | 21.7 | 9.61% | 1.51% | FAIL | -2.81% | -0.35% | -1.33 | 1/4 | 1.00 | 8 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP |
| ETHUSD | 5 | 67 | -16.13% | 0.76 | 20.9 | 30.04% | 3.07% | FAIL | 21 | -8.49% | 0.58 | 19.0 | 14.09% | 1.34% | FAIL | -0.78% | -0.42% | -1.55 | 1/4 | 0.99 | 23 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| ETHUSD | 15 | 32 | -17.66% | 0.29 | 25.0 | 19.28% | 1.52% | FAIL | 16 | 1.30% | 1.11 | 37.5 | 5.33% | 1.33% | PASS | -0.95% | 0.08% | 0.24 | 0/4 | 0.90 | 23 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30 | FAIL_PROP |
| LTCUSD | 1 | 19 | 2.60% | 1.15 | 26.3 | 8.09% | 1.72% | PASS | 9 | 5.76% | 1.66 | 33.3 | 3.82% | 1.94% | PASS | 0.16% | 0.31% | 1.05 | 1/4 | 0.38 | 38 | WF_LE_1_OF_4;OOS_TRADES_LT_30 | FAIL_PROP |
| LTCUSD | 3 | 28 | 0.20% | 1.01 | 28.6 | 7.92% | 2.41% | PASS | 17 | -9.39% | 0.42 | 17.6 | 13.58% | 1.51% | FAIL | 0.05% | -0.48% | -1.71 | 2/4 | 0.83 | 38 | SIGN_FLIP;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| LTCUSD | 5 | 25 | 20.24% | 1.97 | 40.0 | 5.30% | 2.38% | PASS | 15 | -16.85% | 0.00 | 0.0 | 16.85% | 1.64% | FAIL | 0.98% | -0.91% | -3.08 | 2/4 | 0.64 | 0 | SIGN_FLIP;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| LTCUSD | 15 | 13 | 1.70% | 1.25 | 46.2 | 3.22% | 1.18% | PASS | 8 | 2.02% | 1.57 | 62.5 | 2.33% | 1.24% | PASS | 0.09% | 0.10% | 0.37 | 2/4 | 0.01 | 38 | OOS_TRADES_LT_30 | FAIL_PROP |
| DSHUSD | 1 | 38 | -29.33% | 0.29 | 15.8 | 34.56% | 3.15% | FAIL | 19 | -15.95% | 0.38 | 15.8 | 20.44% | 4.15% | FAIL | -1.68% | -0.83% | -2.91 | 1/4 | 1.00 | 8 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| DSHUSD | 3 | 46 | -3.37% | 0.93 | 19.6 | 18.24% | 3.25% | FAIL | 23 | -16.36% | 0.30 | 13.0 | 18.47% | 2.36% | FAIL | -0.07% | -0.87% | -2.98 | 2/4 | 0.99 | 8 | MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| DSHUSD | 5 | 44 | -22.56% | 0.49 | 13.6 | 26.45% | 4.63% | FAIL | 25 | -4.71% | 0.82 | 24.0 | 20.02% | 3.63% | FAIL | -1.21% | -0.19% | -0.86 | 1/4 | 1.00 | 15 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| DSHUSD | 15 | 34 | 16.17% | 1.71 | 35.3 | 6.76% | 1.39% | PASS | 13 | -1.88% | 0.82 | 30.8 | 6.97% | 1.44% | FAIL | 0.81% | -0.08% | -0.34 | 3/4 | 0.32 | 31 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |

Base summary: SGB prop pass 8/44 cells in IS and 9/44 in OOS; the under-30-second rule alone fails in 0 cells in IS and 0 in OOS; median IS net -13.40%, median OOS net -6.32%.

### 4.2 IS-selected configuration per cell (selection on IS only)

| Symbol | TF | Killzone | Level | Confirmation | Target | Bias | IS tr | IS net % | IS DD % | IS prop | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS worst day % | OOS prop | IS 0.05% net % | OOS 0.05% net % | AvgD $ | WF | MC P12 | nb% | Overfit flags | Gate |
|---|---:|---|---|---|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| NDXUSD | 1 | ny_pm | reh_rel | sweep_only | fixed_3r | ema50_h1 | 105 | 63.20% | 7.28% | PASS | 33 | -3.88% | 0.89 | 39.4 | 14.25% | 8.00% | FAIL | 2.58% | -0.15% | -0.71 | 4/4 | 0.68 | 23 | SIGN_FLIP;MC_P12_GT_50;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| NDXUSD | 3 | ny_pm | reh_rel | sweep_only | fixed_3r | ema50_h1 | 103 | 30.20% | 11.80% | PASS | 32 | 1.36% | 1.06 | 31.2 | 11.31% | 1.72% | PASS | 1.41% | 0.09% | 0.25 | 3/4 | 0.59 | 46 | MC_P12_GT_50 | PROMISING |
| NDXUSD | 5 | ny_early | prev_day | sweep_only | pool_else_3r | ema50_h1 | 61 | 37.45% | 10.24% | PASS | 25 | -8.59% | 0.57 | 24.0 | 10.53% | 1.72% | FAIL | 1.73% | -0.43% | -1.57 | 1/4 | 0.77 | 8 | SIGN_FLIP;WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| NDXUSD | 15 | ny_am | reh_rel | mss | fixed_2r | ema50_h1 | 113 | 51.59% | 4.50% | PASS | 44 | -3.30% | 0.90 | 36.4 | 13.44% | 4.15% | FAIL | 2.16% | -0.14% | -0.60 | 4/4 | 0.32 | 46 | SIGN_FLIP;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| DJIUSD | 1 | ny_am | asian | mss_disp | fixed_2r | daily | 30 | 6.71% | 4.54% | PASS | 17 | -5.98% | 0.58 | 29.4 | 7.49% | 1.71% | FAIL | 0.34% | -0.30% | -1.09 | 3/4 | 0.31 | 46 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| DJIUSD | 3 | ny_am | reh_rel | mss | fixed_2r | off | 117 | 17.45% | 8.67% | PASS | 74 | -6.82% | 0.88 | 39.2 | 12.43% | 1.96% | FAIL | 0.88% | -0.31% | -1.24 | 3/4 | 0.83 | 8 | SIGN_FLIP;MC_P12_GT_50;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| DJIUSD | 5 | ny_early | prev_day | mss_disp | fixed_2r | off | 90 | 21.69% | 8.75% | PASS | 37 | -17.10% | 0.43 | 24.3 | 18.54% | 1.58% | FAIL | 1.04% | -0.92% | -3.12 | 3/4 | 0.78 | 0 | SIGN_FLIP;MC_P12_GT_50;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| DJIUSD | 15 | ny_am | prev_ny | mss | fixed_3r | ema50_h1 | 33 | 12.68% | 6.73% | PASS | 21 | -7.76% | 0.53 | 19.0 | 10.32% | 1.19% | FAIL | 0.63% | -0.39% | -1.42 | 4/4 | 0.37 | 38 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| SPXUSD | 1 | ny_early | asian | mss_disp | half_1r_runner_pool | daily | 30 | 9.01% | 9.20% | PASS | 11 | -0.99% | 0.84 | 45.5 | 3.35% | 1.54% | FAIL | 0.46% | -0.05% | -0.18 | 3/4 | 0.14 | 46 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| SPXUSD | 3 | ny_am | asian | mss_disp | fixed_3r | daily | 32 | 12.00% | 9.59% | PASS | 19 | -9.28% | 0.47 | 21.1 | 10.83% | 2.53% | FAIL | 0.60% | -0.48% | -1.69 | 3/4 | 0.48 | 15 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| SPXUSD | 5 | ny_am | asian | mss | fixed_2r | daily | 54 | 24.01% | 3.51% | PASS | 22 | -7.47% | 0.58 | 27.3 | 11.15% | 1.28% | FAIL | 1.11% | -0.38% | -1.36 | 3/4 | 0.20 | 8 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| SPXUSD | 15 | ny_am | prev_ny | mss | fixed_3r | daily | 30 | 19.46% | 4.18% | PASS | 11 | -11.24% | 0.00 | 0.0 | 11.24% | 1.22% | FAIL | 0.92% | -0.59% | -2.05 | 4/4 | 0.23 | 0 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| DAXEUR | 1 | ny_am | asian | mss_disp | fixed_3r | daily | 30 | 21.67% | 4.92% | PASS | 11 | -9.67% | 0.19 | 9.1 | 9.67% | 1.61% | FAIL | 1.02% | -0.50% | -1.77 | 3/4 | 0.21 | 31 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| DAXEUR | 3 | ny_am | prev_ny | mss | pool_else_3r | daily | 37 | 29.95% | 5.89% | PASS | 19 | -9.77% | 0.40 | 21.1 | 10.51% | 1.41% | FAIL | 1.38% | -0.50% | -1.78 | 2/4 | 0.38 | 31 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| DAXEUR | 5 | ny_early | prev_day | mss_disp | pool_else_3r | off | 74 | 47.12% | 10.02% | PASS | 28 | -15.83% | 0.30 | 17.9 | 15.83% | 1.28% | FAIL | 2.06% | -0.85% | -2.89 | 4/4 | 0.66 | 23 | SIGN_FLIP;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| DAXEUR | 15 | ny_pm | reh_rel | sweep_only | fixed_3r | ema50_h1 | 134 | 28.46% | 8.84% | PASS | 53 | -5.33% | 0.85 | 37.7 | 19.80% | 2.25% | FAIL | 1.33% | -0.25% | -0.97 | 2/4 | 0.68 | 15 | SIGN_FLIP;MC_P12_GT_50;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| EURUSD | 1 | ny_early | asian | mss_disp | pool_else_3r | ema50_h1 | 38 | 22.38% | 11.26% | PASS | 15 | -8.75% | 0.52 | 26.7 | 11.89% | 3.07% | FAIL | 1.13% | -0.44% | -1.60 | 3/4 | 0.82 | 15 | SIGN_FLIP;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| EURUSD | 3 | ny_early | prev_ny | mss_disp | fixed_3r | ema50_h1 | 30 | 10.56% | 6.04% | PASS | 10 | -0.26% | 0.97 | 40.0 | 4.01% | 1.55% | FAIL | 0.53% | -0.01% | -0.05 | 3/4 | 0.17 | 15 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| EURUSD | 5 | ny_early | asian | mss_disp | fixed_2r | ema50_h1 | 31 | 6.65% | 6.42% | PASS | 13 | 4.22% | 1.54 | 53.8 | 1.43% | 1.43% | PASS | 0.35% | 0.21% | 0.77 | 3/4 | 0.13 | 62 | OOS_TRADES_LT_30 | WEAK |
| EURUSD | 15 | ny_am | prev_ny | sweep_only | fixed_2r | daily | 82 | 19.80% | 5.94% | PASS | 30 | 6.65% | 1.40 | 60.0 | 4.67% | 3.18% | PASS | 0.95% | 0.34% | 1.21 | 3/4 | 0.22 | 46 | none | PROMISING |
| XAUUSD | 1 | ny_am | asian | mss_disp | fixed_2r | daily | 31 | 0.28% | 7.36% | PASS | 12 | 12.80% | 4.30 | 75.0 | 1.33% | 1.33% | PASS | 0.03% | 0.61% | 2.34 | 3/4 | 0.04 | 62 | OOS_TRADES_LT_30 | WEAK |
| XAUUSD | 3 | ny_am | prev_ny | mss_disp | fixed_2r | ema50_h1 | 35 | 12.33% | 4.50% | PASS | 17 | 2.46% | 1.21 | 41.2 | 3.39% | 1.23% | PASS | 0.60% | 0.13% | 0.45 | 1/4 | 0.08 | 62 | WF_LE_1_OF_4;OOS_TRADES_LT_30 | WEAK |
| XAUUSD | 5 | ny_early | reh_rel | sweep_only | fixed_3r | ema50_h1 | 50 | 25.97% | 6.55% | PASS | 12 | -3.63% | 0.69 | 25.0 | 6.68% | 1.82% | FAIL | 1.21% | -0.18% | -0.66 | 4/4 | 0.28 | 15 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| XAUUSD | 15 | ny_am | prev_day | mss_disp | pool_else_3r | off | 63 | 15.41% | 8.20% | PASS | 19 | 1.72% | 1.20 | 57.9 | 4.26% | 1.31% | PASS | 0.74% | 0.09% | 0.31 | 3/4 | 0.08 | 69 | OOS_TRADES_LT_30 | WEAK |
| XAGUSD | 1 | ny_am | prev_day | mss | pool_else_3r | ema50_h1 | 32 | -11.02% | 26.91% | FAIL | 10 | -10.41% | 0.27 | 20.0 | 12.35% | 2.36% | FAIL | -0.52% | -0.54% | -1.90 | 0/4 | 0.97 | 0 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| XAGUSD | 3 | ny_am | prev_ny | mss_disp | fixed_3r | daily | 30 | 1.19% | 6.99% | PASS | 19 | -16.76% | 0.23 | 10.5 | 17.66% | 1.92% | FAIL | 0.09% | -0.90% | -3.06 | 2/4 | 0.89 | 8 | SIGN_FLIP;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| XAGUSD | 5 | ny_am | prev_ny | mss_disp | fixed_2r | ema50_h1 | 36 | -8.67% | 14.78% | FAIL | 21 | -13.67% | 0.36 | 23.8 | 14.29% | 1.69% | FAIL | -0.43% | -0.72% | -2.49 | 2/4 | 0.95 | 0 | MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| XAGUSD | 15 | ny_am | prev_ny | mss | fixed_3r | ema50_h1 | 35 | 4.13% | 8.06% | PASS | 9 | -9.08% | 0.02 | 11.1 | 9.08% | 1.67% | FAIL | 0.22% | -0.47% | -1.66 | 2/4 | 0.52 | 15 | SIGN_FLIP;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| BRNUSD | 1 | ny_pm | reh_rel | mss | pool_else_3r | ema50_h1 | 31 | -1.99% | 18.72% | FAIL | 13 | -14.62% | 0.17 | 30.8 | 14.62% | 3.06% | FAIL | -0.04% | -0.78% | -2.67 | 1/4 | 0.95 | 8 | WF_LE_1_OF_4;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| BRNUSD | 3 | ny_early | asian | mss_disp | fixed_3r | ema50_h1 | 46 | 11.60% | 7.86% | PASS | 14 | -3.09% | 0.77 | 28.6 | 6.55% | 1.72% | FAIL | 0.59% | -0.15% | -0.56 | 3/4 | 0.46 | 8 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| BRNUSD | 5 | ny_am | reh_rel | mss | fixed_3r | daily | 30 | 15.92% | 5.17% | PASS | 10 | -9.53% | 0.23 | 10.0 | 10.96% | 1.79% | FAIL | 0.77% | -0.49% | -1.74 | 3/4 | 0.34 | 15 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| BRNUSD | 15 | ny_early | prev_day | mss_disp | fixed_3r | off | 71 | 20.27% | 7.88% | PASS | 24 | -16.78% | 0.31 | 12.5 | 16.78% | 1.86% | FAIL | 0.99% | -0.90% | -3.06 | 3/4 | 0.81 | 0 | SIGN_FLIP;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| ETHUSD | 1 | ny_early | prev_day | sweep_only | fixed_3r | ema50_h1 | 44 | -2.94% | 16.03% | FAIL | 19 | -21.70% | 0.24 | 21.1 | 23.87% | 6.36% | FAIL | -0.09% | -1.19% | -3.96 | 2/4 | 0.98 | 0 | MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP |
| ETHUSD | 3 | ny_early | prev_day | sweep_only | pool_else_3r | ema50_h1 | 44 | 10.95% | 9.25% | PASS | 16 | -13.05% | 0.24 | 12.5 | 16.11% | 3.46% | FAIL | 0.61% | -0.69% | -2.38 | 4/4 | 0.90 | 8 | SIGN_FLIP;MC_P12_GT_50;OOS_TRADES_LT_30;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| ETHUSD | 5 | ny_am | asian | mss_disp | fixed_2r | ema50_h1 | 37 | 8.79% | 5.70% | PASS | 37 | 4.52% | 1.18 | 43.2 | 9.99% | 1.51% | PASS | 0.44% | 0.24% | 0.83 | 2/4 | 0.23 | 54 | none | PROMISING |
| ETHUSD | 15 | ny_am | asian | mss_disp | fixed_3r | ema50_h1 | 36 | 11.83% | 5.40% | PASS | 16 | -9.00% | 0.31 | 18.8 | 9.81% | 1.30% | FAIL | 0.58% | -0.46% | -1.64 | 4/4 | 0.34 | 8 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| LTCUSD | 1 | ny_pm | asian | mss | fixed_3r | off | 83 | 65.34% | 9.49% | PASS | 29 | 8.79% | 1.36 | 37.9 | 9.00% | 1.75% | PASS | 2.64% | 0.46% | 1.60 | 3/4 | 0.28 | 31 | OOS_TRADES_LT_30 | WEAK |
| LTCUSD | 3 | ny_am | prev_ny | sweep_only | pool_else_3r | daily | 87 | 64.76% | 8.09% | PASS | 36 | -7.12% | 0.77 | 25.0 | 18.13% | 1.86% | FAIL | 2.70% | -0.33% | -1.30 | 3/4 | 0.81 | 38 | SIGN_FLIP;MC_P12_GT_50;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| LTCUSD | 5 | ny_am | prev_ny | mss | pool_else_3r | daily | 30 | 37.15% | 5.84% | PASS | 15 | -8.27% | 0.45 | 20.0 | 8.27% | 2.04% | FAIL | 1.68% | -0.42% | -1.51 | 4/4 | 0.30 | 23 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| LTCUSD | 15 | ny_am | asian | mss_disp | fixed_3r | off | 36 | 13.71% | 5.69% | PASS | 30 | -0.23% | 0.99 | 36.7 | 10.22% | 1.24% | FAIL | 0.67% | 0.01% | -0.04 | 2/4 | 0.22 | 38 | SIGN_FLIP;OOS_PROP_FAIL | FAIL_PROP_OOS |
| DSHUSD | 1 | ny_early | prev_ny | mss | fixed_2r | ema50_h1 | 53 | 106.03% | 10.73% | PASS | 11 | -6.89% | 0.36 | 36.4 | 6.89% | 3.45% | FAIL | 3.88% | -0.35% | -1.26 | 4/4 | 0.25 | 23 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| DSHUSD | 3 | ny_pm | asian | mss | half_1r_runner_pool | off | 203 | 696.69% | 11.73% | PASS | 78 | -48.25% | 0.18 | 24.4 | 48.44% | 3.22% | FAIL | 11.52% | -3.19% | -8.80 | 4/4 | 0.92 | 8 | SIGN_FLIP;MC_P12_GT_50;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| DSHUSD | 5 | ny_pm | prev_ny | mss | half_1r_runner_pool | off | 145 | 1169.27% | 7.57% | PASS | 37 | -18.55% | 0.19 | 35.1 | 18.92% | 2.50% | FAIL | 14.14% | -1.01% | -3.39 | 4/4 | 0.06 | 15 | SIGN_FLIP;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| DSHUSD | 15 | ny_am | prev_ny | mss | half_1r_runner_pool | off | 155 | 942.42% | 8.65% | PASS | 45 | -14.54% | 0.50 | 42.2 | 14.54% | 2.10% | FAIL | 12.94% | -0.77% | -2.65 | 4/4 | 0.06 | 8 | SIGN_FLIP;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |

Selected summary: OOS-positive 8/44 cells; SGB prop pass 40/44 in IS, 8/44 in OOS; under-30-second rule fails in 0 IS and 0 OOS cells; gates: FAIL_PROP 4, FAIL_PROP_OOS 32, PROMISING 3, WEAK 5.

Selected cells with gate PROMISING or WEAK:

| Symbol | TF | Config (kz/level/conf/target/bias) | IS net % | OOS tr | OOS net % | OOS DD % | WF | MC P12 | Gate |
|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| NDXUSD | 3 | ny_pm/reh_rel/sweep_only/fixed_3r/ema50_h1 | 30.20% | 32 | 1.36% | 11.31% | 3/4 | 0.59 | PROMISING |
| EURUSD | 15 | ny_am/prev_ny/sweep_only/fixed_2r/daily | 19.80% | 30 | 6.65% | 4.67% | 3/4 | 0.22 | PROMISING |
| ETHUSD | 5 | ny_am/asian/mss_disp/fixed_2r/ema50_h1 | 8.79% | 37 | 4.52% | 9.99% | 2/4 | 0.23 | PROMISING |
| EURUSD | 5 | ny_early/asian/mss_disp/fixed_2r/ema50_h1 | 6.65% | 13 | 4.22% | 1.43% | 3/4 | 0.13 | WEAK |
| XAUUSD | 1 | ny_am/asian/mss_disp/fixed_2r/daily | 0.28% | 12 | 12.80% | 1.33% | 3/4 | 0.04 | WEAK |
| XAUUSD | 3 | ny_am/prev_ny/mss_disp/fixed_2r/ema50_h1 | 12.33% | 17 | 2.46% | 3.39% | 1/4 | 0.08 | WEAK |
| XAUUSD | 15 | ny_am/prev_day/mss_disp/pool_else_3r/off | 15.41% | 19 | 1.72% | 4.26% | 3/4 | 0.08 | WEAK |
| LTCUSD | 1 | ny_pm/asian/mss/fixed_3r/off | 65.34% | 29 | 8.79% | 9.00% | 3/4 | 0.28 | WEAK |

### 4.3 Full grid: dimension marginals and gate counts

For every option of every dimension, over all 23,760 rows (1% risk). `OOS+` = rows with OOS net > 0 and >= 1 OOS trade; `valid` = IS-valid rows; `valid & OOS+30` = IS-valid, OOS net > 0, >= 30 OOS trades.

| Dimension | Option | Rows | OOS+ | OOS+ share | IS-valid | IS-valid & OOS+30 | Median IS net % | Median OOS net % | Avg trades (full) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Killzone | `ny_am` | 7920 | 1508 | 19.0% | 504 | 53 | -13.59% | -7.05% | 175.4 |
| Killzone | `ny_early` | 7920 | 1352 | 17.1% | 351 | 12 | -14.72% | -7.38% | 160.3 |
| Killzone | `ny_pm` | 7920 | 1326 | 16.7% | 233 | 19 | -9.22% | -3.83% | 88.2 |
| Sweep level | `asian` | 5940 | 985 | 16.6% | 293 | 40 | -18.96% | -9.14% | 204.9 |
| Sweep level | `prev_day` | 5940 | 1102 | 18.6% | 305 | 17 | -7.18% | -4.26% | 104.8 |
| Sweep level | `prev_ny` | 5940 | 1139 | 19.2% | 315 | 17 | -14.04% | -6.49% | 142.1 |
| Sweep level | `reh_rel` | 5940 | 960 | 16.2% | 175 | 10 | -11.23% | -4.58% | 113.4 |
| Confirmation | `mss` | 7920 | 1494 | 18.9% | 456 | 34 | -10.08% | -4.80% | 91.7 |
| Confirmation | `mss_disp` | 7920 | 1946 | 24.6% | 363 | 32 | -4.67% | -2.22% | 54.9 |
| Confirmation | `sweep_only` | 7920 | 746 | 9.4% | 269 | 18 | -33.44% | -16.22% | 277.3 |
| Target | `pool_else_3r` | 4752 | 778 | 16.4% | 181 | 12 | -13.74% | -6.90% | 141.5 |
| Target | `fixed_2r` | 4752 | 964 | 20.3% | 279 | 30 | -10.88% | -4.89% | 141.5 |
| Target | `fixed_3r` | 4752 | 1006 | 21.2% | 260 | 19 | -10.99% | -5.27% | 141.5 |
| Target | `half_1r_runner_pool` | 4752 | 674 | 14.2% | 182 | 10 | -12.65% | -5.77% | 141.5 |
| Target | `pool_only` | 4752 | 764 | 16.1% | 186 | 13 | -13.74% | -6.90% | 140.7 |
| Bias | `daily` | 7920 | 1594 | 20.1% | 383 | 16 | -6.79% | -3.64% | 53.1 |
| Bias | `off` | 7920 | 1000 | 12.6% | 331 | 53 | -31.22% | -16.17% | 274.9 |
| Bias | `ema50_h1` | 7920 | 1592 | 20.1% | 374 | 15 | -8.77% | -3.77% | 95.9 |
| Signal TF | `1` | 5940 | 845 | 14.2% | 99 | 2 | -23.81% | -10.71% | 147.2 |
| Signal TF | `3` | 5940 | 1009 | 17.0% | 205 | 11 | -16.29% | -7.35% | 150.4 |
| Signal TF | `5` | 5940 | 995 | 16.8% | 323 | 27 | -11.10% | -6.05% | 146.9 |
| Signal TF | `15` | 5940 | 1337 | 22.5% | 461 | 44 | -4.05% | -2.40% | 120.7 |

Gate counts over the full grid: FAIL_PROP 22672, FAIL_PROP_OOS 808, PROMISING 66, ROBUST 8, WEAK 206.

### 4.4 The ROBUST rows of the full grid

| Symbol | TF | Killzone | Level | Confirmation | Target | Bias | IS tr | IS net % | IS DD % | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS prop | Full net % (1%) | Full net % (0.05%) | WF | MC P12 | nb% | Overfit flags |
|---|---:|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|
| NDXUSD | 15 | ny_am | asian | mss | fixed_2r | ema50_h1 | 106 | 13.33% | 10.83% | 44 | 17.54% | 1.66 | 47.7 | 4.11% | PASS | 33.21% | 1.52% | 4/4 | 0.34 | 62 | none |
| NDXUSD | 15 | ny_am | asian | mss | fixed_3r | ema50_h1 | 106 | 24.15% | 8.77% | 44 | 14.61% | 1.48 | 38.6 | 4.11% | PASS | 42.29% | 1.89% | 4/4 | 0.47 | 69 | none |
| DAXEUR | 5 | ny_early | asian | mss_disp | fixed_2r | off | 78 | 9.62% | 9.22% | 46 | 12.33% | 1.41 | 45.7 | 8.50% | PASS | 23.14% | 1.11% | 3/4 | 0.39 | 85 | none |
| LTCUSD | 3 | ny_pm | prev_day | mss | half_1r_runner_pool | off | 48 | 5.31% | 6.02% | 32 | 11.70% | 1.73 | 56.2 | 10.55% | PASS | 17.63% | 0.88% | 3/4 | 0.29 | 77 | none |
| LTCUSD | 15 | ny_pm | asian | mss | pool_else_3r | off | 62 | 10.54% | 6.67% | 36 | 7.93% | 1.45 | 47.2 | 5.77% | PASS | 19.30% | 0.95% | 3/4 | 0.28 | 69 | none |
| LTCUSD | 15 | ny_pm | asian | mss | pool_only | off | 62 | 10.54% | 6.67% | 35 | 7.40% | 1.42 | 45.7 | 5.77% | PASS | 18.72% | 0.92% | 3/4 | 0.29 | 62 | none |
| LTCUSD | 3 | ny_pm | prev_day | mss | fixed_3r | off | 48 | 9.37% | 7.00% | 32 | 7.31% | 1.31 | 46.9 | 11.58% | PASS | 17.37% | 0.87% | 3/4 | 0.39 | 62 | none |
| LTCUSD | 15 | ny_pm | asian | mss | fixed_3r | off | 62 | 9.88% | 6.67% | 36 | 3.97% | 1.21 | 44.4 | 6.64% | PASS | 14.25% | 0.71% | 4/4 | 0.24 | 62 | none |

PROMISING rows of the full grid: 66 (in 18 cells: BRNUSD 15m x1, DAXEUR 15m x1, DAXEUR 5m x3, DJIUSD 15m x1, DJIUSD 3m x1, DJIUSD 5m x5, DSHUSD 15m x4, DSHUSD 5m x3, ETHUSD 5m x4, EURUSD 15m x3, LTCUSD 1m x1, LTCUSD 15m x4, LTCUSD 3m x3, LTCUSD 5m x6, NDXUSD 15m x19, NDXUSD 3m x2, SPXUSD 15m x3, XAUUSD 5m x2). They are concentrated in the 15m/5m/3m rows and in NDXUSD 15m and LTCUSD; the 1m TFs contribute only 1 PROMISING row (LTCUSD 1m).

Post-hoc top rows by OOS net (among IS-valid rows with >= 30 OOS trades and OOS prop pass) — shown for transparency only, this is not a selection rule and the holdout has been looked at:

| Symbol | TF | Killzone | Level | Confirmation | Target | Bias | IS net % | OOS net % | OOS tr | OOS DD % | WF | MC P12 | Gate |
|---|---:|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| LTCUSD | 3 | ny_pm | prev_day | mss | fixed_2r | off | 16.77% | 18.93% | 32 | 6.90% | 2/4 | 0.08 | PROMISING |
| NDXUSD | 15 | ny_am | asian | mss | fixed_2r | ema50_h1 | 13.33% | 17.54% | 44 | 4.11% | 4/4 | 0.34 | ROBUST |
| NDXUSD | 15 | ny_am | asian | mss | fixed_3r | ema50_h1 | 24.15% | 14.61% | 44 | 4.11% | 4/4 | 0.47 | ROBUST |
| NDXUSD | 15 | ny_am | asian | mss | pool_else_3r | off | 11.68% | 13.43% | 89 | 6.74% | 3/4 | 0.79 | PROMISING |
| NDXUSD | 3 | ny_pm | reh_rel | sweep_only | fixed_2r | ema50_h1 | 17.75% | 13.25% | 32 | 5.24% | 3/4 | 0.30 | PROMISING |
| DSHUSD | 5 | ny_am | prev_ny | mss_disp | fixed_3r | off | 95.08% | 12.93% | 33 | 9.36% | 4/4 | 0.56 | PROMISING |
| EURUSD | 15 | ny_am | prev_ny | sweep_only | fixed_3r | daily | 5.06% | 12.36% | 30 | 6.18% | 3/4 | 0.53 | PROMISING |
| DAXEUR | 5 | ny_early | asian | mss_disp | fixed_2r | off | 9.62% | 12.33% | 46 | 8.50% | 3/4 | 0.39 | ROBUST |
| NDXUSD | 15 | ny_am | asian | mss_disp | fixed_2r | off | 14.99% | 12.30% | 70 | 6.51% | 4/4 | 0.74 | PROMISING |
| LTCUSD | 5 | ny_early | prev_ny | mss_disp | fixed_3r | off | 3.96% | 11.96% | 37 | 7.22% | 2/4 | 0.75 | PROMISING |
| LTCUSD | 3 | ny_pm | prev_day | mss | half_1r_runner_pool | off | 5.31% | 11.70% | 32 | 10.55% | 3/4 | 0.29 | ROBUST |
| DJIUSD | 5 | ny_pm | asian | sweep_only | pool_else_3r | daily | 9.49% | 11.52% | 30 | 6.19% | 2/4 | 0.65 | PROMISING |

### 4.5 Walk-forward, Monte Carlo and SGB prop checks (main rows)

**Base configuration** — share of the 44 cells with a positive fold net (and >= 1 trade):

| Fold | Train ends | Test window | Positive cells | Median fold net % |
|---|---|---|---:|---:|
| 1 | 2022-06-30 | 2022-07-01..2022-12-31 | 16/44 | -1.36% |
| 2 | 2022-12-30 | 2023-01-01..2023-06-30 | 13/44 | -2.46% |
| 3 | 2023-06-30 | 2023-07-01..2023-12-31 | 8/44 | -3.84% |
| 4 | 2023-12-31 | 2024-01-01..2024-06-30 | 15/44 | -1.78% |

Monte Carlo (1000 bootstrap resamples of the full-sample trade R sequence, 1% risk): median P12 over cells 0.97; cells with P12 <= 0.50: 5/44; cells with P12 >= 0.80: 34/44.

**IS-selected configuration** — share of the 44 cells with a positive fold net (and >= 1 trade):

| Fold | Train ends | Test window | Positive cells | Median fold net % |
|---|---|---|---:|---:|
| 1 | 2022-06-30 | 2022-07-01..2022-12-31 | 31/44 | 2.77% |
| 2 | 2022-12-30 | 2023-01-01..2023-06-30 | 29/44 | 2.46% |
| 3 | 2023-06-30 | 2023-07-01..2023-12-31 | 32/44 | 2.44% |
| 4 | 2023-12-31 | 2024-01-01..2024-06-30 | 36/44 | 2.45% |

Monte Carlo (1000 bootstrap resamples of the full-sample trade R sequence, 1% risk): median P12 over cells 0.37; cells with P12 <= 0.50: 26/44; cells with P12 >= 0.80: 11/44.

Files: `walk_forward.csv` (352 rows: base and IS-selected x 4 folds) and `monte_carlo.csv` (88 rows).

### 4.6 SGB prop checks

Rules: daily loss < 5% of day-start balance, total loss < 12% of the $10,000 account, under-30-second rule: profit from trades held < 30 s must be <= 160 USD (20% of the 8% stage target).

| Row set | Cells | IS prop pass | OOS prop pass | IS 30s-rule fail | OOS 30s-rule fail | IS worst day >= 5% | OOS worst day >= 5% | OOS max DD >= 12% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Base | 44 | 8 | 9 | 0 | 0 | 0 | 0 | 16 |
| IS-selected | 44 | 40 | 8 | 0 | 0 | 1 | 2 | 17 |

## 5. Verdict

- The posted model gives 4 principles and no numbers. With Buffy's precise version it is a **low-frequency intraday reversal after a killzone liquidity sweep** (median 73 trades per cell over 5 years), and after costs it is **not a viable edge at the portfolio level**.
- **Base rule:** SGB prop pass in only 8/44 cells IS and 9/44 OOS; mean cell IS net -14.36% and OOS net -7.70%; all base trades in R units: IS -726.8R, OOS -358.2R, full -1085.1R.
- **Best honest selection (IS-only):** 3 PROMISING cells (NDXUSD 3m ny_pm/reh_rel/sweep_only/fixed_3r/ema50_h1 OOS 1.36% with 32 trades; EURUSD 15m ny_am/prev_ny/sweep_only/fixed_2r/daily OOS 6.65% with 30 trades; ETHUSD 5m ny_am/asian/mss_disp/fixed_2r/ema50_h1 OOS 4.52% with 37 trades), 5 WEAK, 32 FAIL_PROP_OOS, 4 FAIL_PROP. All selected trades in R units: IS 1522.9R, OOS -362.4R, full 1160.5R.
- **Full grid:** 8/23,760 ROBUST and 66/23,760 PROMISING; 84 IS-valid rows are OOS-positive with >= 30 OOS trades. Where anything survives, it is NDXUSD 15m NY AM Asian sweep + MSS (fixed 2R/3R with H1 EMA bias) and LTCUSD NY PM (prev-day/Asian sweep, bias off), with 30-46 OOS trades and MC P12 up to 0.47 — promising corners, not a robust system.
- What the grid says about the pieces: MSS + displacement and a daily or H1 bias lose far less than sweep-only market entries or bias-off (median OOS net -2.22% for `mss_disp` vs -16.22% for `sweep_only`; -3.64% for `daily` vs -16.17% for `off`); the 15m signal TF is the least bad (-2.40% median OOS vs -10.71% at 1m); `ny_am` has the most IS-valid rows with >= 30 OOS trades (53 of 84), `ny_pm` has the better median OOS (-3.83%) but far fewer trades. Pool targets (the posted "liquidity target") are not better than fixed 2R/3R (median OOS -6.90% vs -4.89%/-5.27%); previous-day, previous-NY and Asian levels behave similarly; REH/REL is not better.
- Bottom line: **do not trade this version live as a portfolio.** If anything is followed up, it is the NDXUSD-15m/NY-AM/MSS corner and the LTCUSD NY-PM corner, forward-tested on new data first.

## 6. Uncertainties, gaps and limitations

- **The post has no numbers.** Every threshold (killzones, 50% of 5-day range, 5-point REH/REL tolerance, 1-bar swings, 0.10 x ATR stop buffer, 10-candle fill window, 1.5x displacement, 16:00 ET exit, one setup per session) is Buffy's choice; the original author's exact rules may differ.
- **Asia Session Model** is only named on the cover; not coded and no claim is made about it.
- Weekly framework, draw on liquidity, NDOG/NWOG and internal/external pool ranking are named in the post but not specified; they are not coded separately (variants use the 4 stated levels and the 4 pools as targets).
- "Previous day high/low" uses the repo's 00:00 UTC daily candle; a New York midnight daily candle would shift this level for FX/metals.
- REH/REL uses the last two 15m swings within tolerance with 1-bar fractal swings; other swing definitions change the number of setups.
- Time exit 16:00 ET applies also to the NY PM killzone (13:30-16:00 ET), where entries late in the window have very little time to work.
- Fills are simulated on 1m bid bars with conservative tie rules (cancel wins, stop wins); no slippage beyond the spread, no news filter, no funding/borrow on crypto beyond the swap model.
- 30-46 OOS trades in the best cells is thin; the small LTCUSD/DSHUSD samples with very low prices produce large R multiples in IS that do not repeat in OOS.
- Costs are the repo's standard: 4.20 USD/lot RT only on EURUSD/XAUUSD/XAGUSD; indices/oil/crypto commission zero.

## 7. Files and reproduce

- `results/ict2024_ny_model/grid_full.csv` — all 23,760 grid rows with IS/OOS (1% and 0.05%), WF folds, MC, flags, gate.
- `results/ict2024_ny_model/main_results.csv` — 88 rows: base configuration and IS-selected configuration per cell.
- `results/ict2024_ny_model/trades_selected.csv`, `trades_base.csv` — trade-by-trade for the 44 IS-selected and 44 base configs.
- `results/ict2024_ny_model/walk_forward.csv` — 4 folds for the 88 main rows.
- `results/ict2024_ny_model/monte_carlo.csv` — 1000-resample bootstrap summary for the 88 main rows.
- Code: `python/ict2024_ny_model/engine.py` (data prep, NY clock, levels, sweep/MSS/FVG state machine, 1m fills, metrics, Monte Carlo), `study.py` (grid runner), `make_report.py` (this report).
- Reproduce: `PYTHONPATH=python python3 python/ict2024_ny_model/study.py --workers 4` and `PYTHONPATH=python python3 python/ict2024_ny_model/make_report.py` (state files in `results/ict2024_ny_model/_state/`).

## 8. خلاصهٔ فارسی

- **پست چه می‌گوید:** پست اینستاگرام @liquidity_slayer فقط ۲ اسلاید دارد؛ اسلاید اول کاور «TWO SESSIONS. TWO MODELS: 01 NEW YORK SESSION MODEL, 02 ASIA SESSION MODEL» با نشان THREAD است و اسلاید دوم ۴ اصل مدل نیویورک را بدون هیچ عددی می‌آورد: (۱) اول بایاس جهت‌دار از چارچوب روزانه/هفتگی، پریمیوم و دیسکانت، درا روی لیکوییدیتی و علامت‌گذاری سقف/کف‌ها و ناکارآمدی‌ها؛ (۲) تعریف تارگت لیکوییدیتی: REH/REL، سقف/کف سشن قبلی، سقف/کف روزانه، NDOG/NWOG و استخرهای بیرونی/درونی؛ (۳) صبر برای کیل‌زون نیویورک و اجازه دادن به شکل‌گیری قیمت؛ (۴) سوئیپ لیکوییدیتی — «سوئیپ ورود نیست، سوئیپ شرایط ورود را می‌سازد». **مدل آسیا فقط روی کاور نام برده شده** و اسلایدی برای آن نیست؛ پس کدنویسی نشده و چیزی دربارهٔ آن ادعا نمی‌شود.
- **قواعدی که کدنویسی شد (نسخهٔ دقیق بافی از ۴ اصل پست):** سوئیچ به وقت America/New_York با DST؛ کیل‌زون پایه ۰۸:۳۰ تا ۱۱:۰۰ وقت شرق (نسخه‌ها: ۰۷:۰۰-۱۰:۰۰ و ۱۳:۳۰-۱۶:۰۰)؛ بایاس روی کندل روزانهٔ کامل‌شده: صعودی اگر کلوز روز قبل > اوپن روز قبل و قیمت در بازشدن کیل‌زون زیر ۵۰٪ رنج ۵ کندل روزانهٔ آخر باشد (نزولی آینهٔ آن؛ نسخه‌ها: بدون بایاس و EMA۵۰ روی H1)؛ سطوح سوئیپ: سقف/کف سشن آسیا (۰۰:۰۰-۰۸:۰۰ ET)، سقف/کف روز قبل (کندل UTC)، سقف/کف سشن نیویورک قبل (۰۸:۳۰-۱۶:۰۰ ET روز قبل)، سقف/کف برابر نسبی از سوئینگ‌های ۱۵ دقیقه‌ای با تلورانس ۵ پیپ/پوینت؛ سوئیپ: عبور کندل بستهٔ تایم‌فریم سیگنال در کیل‌زون از سطح و بسته شدن به داخل آن؛ تأیید: شکست ساختار بازار (اولین کلوز فراتر از آخرین سوئینگ مخالف) با نسخهٔ اختیاری دیسپلیسمنت (بدنه ≥ ۱٫۵ برابر میانگین بدنهٔ ۱۴ کندل قبل) و نسخهٔ ورود مارکت فقط با سوئیپ؛ ورود: لیمیت روی لبهٔ دور اولین FVG پای MSS (یا ۵۰٪ پای اگر FVG نبود)، ابطال اگر قیمت قبل از پر شدن اکسترمم سوئیپ را بزند یا ۱۰ کندل بی‌پر بگذرد؛ حد ضرر: فراتر از اکسترمم سوئیپ به‌اضافهٔ ۰٫۱۰ × ATR(۱۴)؛ تارگت: نزدیک‌ترین استخر لیکوییدیتی مخالف وگرنه ۳R (نسخه‌ها: ۲R ثابت، ۳R ثابت، نصف در ۱R و ادامه تا استخر، فقط استخر)؛ خروج زمانی ۱۶:۰۰ ET؛ حداکثر یک ستاپ در هر سشن برای هر نماد؛ تایم‌فریم‌های ۱، ۳، ۵ و ۱۵ دقیقه، فقط کندل بسته، بدون نگاه به آینده؛ یک معامله در سشن.
- **داده و هزینه‌ها:** همان ۱۱ نماد و ۵ سال دادهٔ ۱ دقیقه‌ای بید Dukascopy (۲۰۲۱-۰۱-۰۱ تا ۲۰۲۵-۱۲-۳۰)، حساب ۱۰٬۰۰۰ دلار، کمیسیون ۴٫۲۰ دلار به ازای هر لات رفت‌وبرگشت فقط برای EURUSD/XAUUSD/XAGUSD، سوآپ ۰٫۰۱۵٪ در روز، مرز روز ۰۰:۰۰ UTC؛ IS تا ۲۰۲۴-۰۶-۳۰ و هولداوت ۲۰۲۴-۰۷-۰۱ تا ۲۰۲۵-۱۲-۳۰؛ ریسک جدول‌ها ۰٫۰۵٪ با ۱٪ در کنار آن؛ گیت‌های SGB: افت روزانه ۵٪، افت کل ۱۲٪ و قانون زیر ۳۰ ثانیه (سود معاملات زیر ۳۰ ثانیه حداکثر ۱۶۰ دلار).
- **شبکهٔ نسخه‌ها:** ۳ کیل‌زون × ۴ سطح سوئیپ × ۳ تأیید × ۵ حالت تارگت (قاعدهٔ پایه «استخر وگرنه ۳R» + ۴ نسخهٔ نام‌برده) × ۳ بایاس = ۵۴۰ نسخه در هر سلول (نماد × تایم‌فریم)؛ ۴۴ سلول = ۲۳۷۶۰ ردیف در `grid_full.csv`. تعداد ردیف‌های معتبر در IS: ۱۰۸۸؛ ردیف‌های با OOS مثبت و معامله: ۴۱۹۰؛ معتبر در IS و مثبت در OOS با حداقل ۳۰ معامله: ۸۴. برچسب‌های کل شبکه: ROBUST ۸، PROMISING ۶۶، WEAK ۲۰۶، FAIL_PROP_OOS ۸۰۸، FAIL_PROP ۲۲۶۷۲.
- **قاعدهٔ پایه (همهٔ ابعاد روی پیش‌فرض: کیل‌زون ۰۸:۳۰-۱۱:۰۰، سوئیپ سقف/کف آسیا، MSS، تارگت استخر وگرنه ۳R، بایاس روزانه):** در ۹ سلول از ۴۴ سلول OOS مثبت است؛ قبولی گیت پراپ در IS برای ۸ سلول از ۴۴ و در OOS برای ۹ سلول از ۴۴؛ برچسب‌ها: FAIL_PROP ۴, FAIL_PROP_OOS ۳۲, PROMISING ۳, WEAK ۵. میانگین ۴۴ سلول پایه: IS −۱۴.۳۶% و OOS −۷.۷۰%. همهٔ معاملات پایه بر حسب R: IS مجموع −۷۲۶.۸R (میانگین −۰.۳۷R، وین‌ریت ۲۴.۳٪، PF ۰.۶۳)، OOS مجموع −۳۵۸.۲R (میانگین −۰.۴۲R، وین‌ریت ۲۳.۷٪، PF ۰.۵۸)، ۵ سال کامل −۱۰۸۵.۱R یعنی −۵۴.۲۵% ساده با ریسک ۰٫۰۵٪ در هر معامله (−۱۰۸۵.۰۸% با ریسک ۱٪).
- **بهترین انتخاب صادقانه (انتخاب فقط روی IS در هر سلول):** OOS مثبت در ۸ سلول از ۴۴؛ برچسب‌ها: FAIL_PROP ۴, FAIL_PROP_OOS ۳۲, PROMISING ۳, WEAK ۵. سلول‌های PROMISING: NDXUSD ۳ دقیقه (ny_pm/reh_rel/sweep_only/fixed_3r/ema50_h1) با IS ۳۰.۲۰% و OOS ۱.۳۶% و ۳۲ معامله؛ EURUSD ۱۵ دقیقه (ny_am/prev_ny/sweep_only/fixed_2r/daily) با IS ۱۹.۸۰% و OOS ۶.۶۵% و ۳۰ معامله؛ ETHUSD ۵ دقیقه (ny_am/asian/mss_disp/fixed_2r/ema50_h1) با IS ۸.۷۹% و OOS ۴.۵۲% و ۳۷ معامله. میانگین ۴۴ سلول انتخابی: IS ۸۴.۱۲% و OOS −۷.۶۱%؛ همهٔ معاملات انتخابی بر حسب R: IS ۱۵۲۲.۹R، OOS −۳۶۲.۴R (میانگین −۰.۳۴R، وین‌ریت ۳۱.۳٪، PF ۰.۶۱)، ۵ سال کامل ۱۱۶۰.۵R یعنی ۵۸.۰۳% ساده با ریسک ۰٫۰۵٪ (۱۱۶۰.۵۲% با ریسک ۱٪).
- **ردیف‌های ROBUST کل شبکه (۸ ردیف از ۲۳٬۷۶۰):** NDXUSD ۱۵ دقیقه ny_am/asian/mss/fixed_2r/ema50_h1 IS ۱۳.۳۳%، OOS ۱۷.۵۴% با ۴۴ معامله؛ NDXUSD ۱۵ دقیقه ny_am/asian/mss/fixed_3r/ema50_h1 IS ۲۴.۱۵%، OOS ۱۴.۶۱% با ۴۴ معامله؛ DAXEUR ۵ دقیقه ny_early/asian/mss_disp/fixed_2r/off IS ۹.۶۲%، OOS ۱۲.۳۳% با ۴۶ معامله؛ LTCUSD ۳ دقیقه ny_pm/prev_day/mss/half_1r_runner_pool/off IS ۵.۳۱%، OOS ۱۱.۷۰% با ۳۲ معامله؛ LTCUSD ۱۵ دقیقه ny_pm/asian/mss/pool_else_3r/off IS ۱۰.۵۴%، OOS ۷.۹۳% با ۳۶ معامله؛ LTCUSD ۱۵ دقیقه ny_pm/asian/mss/pool_only/off IS ۱۰.۵۴%، OOS ۷.۴۰% با ۳۵ معامله؛ LTCUSD ۳ دقیقه ny_pm/prev_day/mss/fixed_3r/off IS ۹.۳۷%، OOS ۷.۳۱% با ۳۲ معامله؛ LTCUSD ۱۵ دقیقه ny_pm/asian/mss/fixed_3r/off IS ۹.۸۸%، OOS ۳.۹۷% با ۳۶ معامله. همه در گوشهٔ NDXUSD ۱۵ دقیقه (کیل‌زون صبح) و LTCUSD (کیل‌زون بعدازظهر) هستند.
- **حکم:** مدل پست عددی ندارد و نسخهٔ دقیق بافی در سطح پرتفوی **لبهٔ قابل اتکا ندارد**: قاعدهٔ پایه بعد از هزینه‌ها در IS زیان‌ده است و فقط در ۹ سلول از ۴۴ در OOS مثبت است؛ انتخاب روی IS در هولداوت دوام نمی‌آورد (فقط ۳ سلول PROMISING، هیچ سلولی ROBUST، و در کل شبکه ۸ ردیف ROBUST). آن چند سلول هم ۳۰ تا ۴۶ معاملهٔ OOS دارند و برای معاملهٔ واقعی کافی نیستند. اگر پیگیری شود، فقط گوشهٔ NDXUSD ۱۵ دقیقه/کیل‌زون صبح/سوئیپ آسیا/MSS و گوشهٔ LTCUSD کیل‌زون بعدازظهر، آن هم اول روی دادهٔ جدید.
- **ابهام‌ها و کمبودها:** پست هیچ عددی ندارد؛ همهٔ آستانه‌ها (ساعت کیل‌زون، ۵۰٪ رنج ۵ روزه، تلورانس ۵ پوینتی REH/REL، سوئینگ یک‌کندلی، بافر ۰٫۱۰ ATR، پنجرهٔ ۱۰ کندلی، دیسپلیسمنت ۱٫۵ برابر، خروج ۱۶:۰۰ و یک ستاپ در سشن) انتخاب بافی است و ممکن است با قواعد اصلی نویسنده فرق کند؛ مدل آسیا در پست نیست و کد نشد؛ چارچوب هفتگی، درا روی لیکوییدیتی و NDOG/NWOG جداگانه کد نشدند؛ «روز قبل» با کندل ۰۰:۰۰ UTC مخزن حساب شده نه نیمه‌شب نیویورک؛ خروج ۱۶:۰۰ برای کیل‌زون بعدازظهر هم اعمال شده و ورودهای آخر پنجره فرصت کمی دارند؛ پر شدن‌ها روی بید ۱ دقیقه‌ای با قواعد محافظه‌کارانه (ابطال و حد ضرر برندهٔ تساوی) شبیه‌سازی شده و اسلیپیج فراتر از اسپرد و فیلتر خبر لحاظ نشده؛ نمونهٔ OOS سلول‌های خوب نازک است.

