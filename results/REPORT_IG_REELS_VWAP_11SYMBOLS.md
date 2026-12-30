# Instagram Reels: VWAP Mean-Reversion on 11 Symbols, 5 Years — Buffy's Coded Version of Two hengyanquant Reels

**The sources are two Instagram reels, not a rule sheet or code.** Reel 1: instagram.com/reel/DhNWnsHu33N (hengyanquant, Dec 21 2026). Reel 2: instagram.com/reel/DhXnOW7Mz2C (hengyanquant, Dec 25 2026). Both captions describe a VWAP mean-reversion system on **Euro FX (6E) futures, 1-minute chart, VWAP anchored in Chicago time, standard-deviation bands, band1 multiplier k = 0.75**. Reel 1 gives no exact entry trigger; Reel 2 lists the rules as text. Everything numeric or ambiguous below is **Buffy's precise version of the posted rules**, fixed before the holdout was read, run on the repo's 11 symbols, 5 years of Dukascopy 1-minute bid data, same costs, same IS/OOS split, same walk-forward, Monte Carlo and SGB prop checks and same ROBUST/PROMISING gates as the earlier reports.

**Data mismatch, stated plainly: these reels are about 6E futures; this repo has no 6E data.** The EURUSD series here is Dukascopy **spot EURUSD** 1-minute bid OHLC (no volume). 6E futures trade in the same hours, but the price series, spreads, tick value and session volume differ. The VWAP here is therefore the cumulative equal-weight typical price (H+L+C)/3 since the anchor (no volume is available), and the band width is the population standard deviation of those same typical prices since the anchor. Tick distances use the real 6E tick 0.00005 for EURUSD (40 ticks = 20 pips).

## 0. Scope, data, assumptions and headline

- **Data:** Dukascopy 1-minute bid OHLC, 2021-01-01..2025-12-30, 11 symbols (NDXUSD, DJIUSD, SPXUSD, DAXEUR, EURUSD, XAUUSD, XAGUSD, BRNUSD, ETHUSD, LTCUSD, DSHUSD).
- **Clock:** America/Chicago (CT), DST aware. Day boundary 00:00 CT for the VWAP reset, the daily RSI(2) and the 1-trade-per-day cap; flat at 16:00 CT; entry timestamps/trade P&L booked on the UTC date as in the earlier studies. Signal time frame: 1m (the reels are 1-minute charts); 5m and 15m are checked separately for the chosen configs (section 5.4).
- **VWAP and bands:** anchored VWAP = cumulative mean of (H+L+C)/3 over the elapsed bars since the anchor (02:00 CT or 03:00 CT, reset each CT day; at least 5 elapsed bars required); sigma = population SD of the same typical prices since the anchor; band1 = VWAP +/- k x sigma, band2 = VWAP +/- 2k x sigma. Only elapsed bars are used (no look-ahead).
- **Execution:** entry at the close of the closed signal bar; stop/target/time checks on 1m bars from the next 1m bar; stop wins a tie inside a bar; a gap through the stop or target fills at the bar open; flat at the open of the 16:00 CT bar (or at the 30/60-minute time stop where used). **One position at a time**: a signal that arrives while a trade is open is ignored. The `one_per_day` variant also blocks any second entry on the same CT day.
- **Account and sizing:** $10,000, risk per trade 0.05% (main tables) with 1% beside it; units = risk / stop distance, leverage cap 100x (10x crypto). R clipped to +/-8R.
- **Costs (repo convention, `BE._costs`):** full spread per round trip, 4.20 USD/lot round trip commission on FX and metals (EURUSD, XAUUSD, XAGUSD), zero commission on indices, oil and crypto, swap 0.015% of notional per calendar night held.
- **Split:** IS 2021-01-01..2024-06-30 (1277 days), locked holdout 2024-07-01..2025-12-30 (548 days). The IS-best row per (reel, symbol) is selected on IS only and its OOS is then read; the full grid is reported anyway.
- **Robustness per row:** IS and OOS Net Profit, PF, WR, Max DD, worst day, trades, Avg Daily Profit; walk-forward 4 fixed folds (2022H2, 2023H1, 2023H2, 2024H1; 1% risk); Monte Carlo 1000 resamples (bootstrap of the full-sample trade R sequence at 1% compounding; P12 = share of paths with max DD >= 12%), computed for rows that pass the IS-valid bar and are OOS-positive with OOS trades (the only rows where it can change the gate); neighbour stability (share of the one-step grid neighbours that are OOS-positive); overfitting flags; SGB prop checks (daily loss < 5%, total loss < 12%, under-30-second profit <= 160 USD).
- **Gates (same as earlier reports):** IS-valid = >= 30 IS trades + IS net > 0 + IS prop pass; **ROBUST** = IS-valid, OOS net > 0, >= 30 OOS trades, OOS prop pass, WF >= 3/4, neighbour stability on, MC P12 <= 0.50; **PROMISING** = same OOS bar with WF >= 2/4 or stability on; WEAK / FAIL_PROP_OOS / FAIL_IS / FAIL_PROP otherwise.

### Headline

- **Grids:** Reel 1 = 2 anchors x 5 k x 3 entries x 2 distances x 3 TPs x 7 stops x 3 time windows x 2 RSI(7) x 2 caps = **15,120 rows per symbol**, 11 symbols = **166,320 rows** (`grid_reel1.csv.gz`). Reel 2 = 5 k x 3 sides x 3 distances x 3 TPs x 8 stops x 6 filter sets x 2 caps = **12,960 rows per symbol**, 11 symbols = **142,560 rows** (`grid_reel2.csv.gz`).
- **Full-grid gates, Reel 1:** ROBUST 93, PROMISING 635, WEAK 373, FAIL_PROP_OOS 1969, FAIL_PROP 163250; IS-valid 3070, OOS-positive 14130, IS-valid & OOS+ & >= 30 OOS trades 873.
- **Full-grid gates, Reel 2:** ROBUST 663, PROMISING 1683, WEAK 1096, FAIL_PROP_OOS 6907, FAIL_PROP 132211; IS-valid 10349, OOS-positive 20688, IS-valid & OOS+ & >= 30 OOS trades 2546.
- **EURUSD, caption configs (Buffy's closest coded version):** Reel 1 `ct_0300/0.75/close_out/t19_23/tp_opp_band/sl_95/after_0600/on/unlimited` gives 609 trades over 5 years, IS -14.09%, OOS -10.27%, OOS WR 46.8%, OOS PF 0.68; Reel 2 `ct_0300/0.75/both/caption/two_targets/caption_150_95/caption/one_per_day` gives 69 trades, IS 2.71%, OOS 0.06%, OOS WR 63.2%, OOS PF 1.03. The captions claim about 101 / 120 trades on 6E over 2020-2026 with WR 79-81% and PF 4-5.4; our numbers are far from that (section 4.1).
- **EURUSD, IS-selected per reel:** Reel 1 `ct_0300/0.75/reclaim/t19_23/tp_opp_band/sl_95/off/on/unlimited`: IS 110 trades, 2.40%, OOS 41 trades, -0.13%, gate FAIL_PROP_OOS. Reel 2 `ct_0300/0.75/short/caption/tp_opp_band/opp_band2/no_rsi7/one_per_day`: IS 102 trades, 20.58%, OOS 38 trades, 16.26%, gate ROBUST.

## 1. What the two reels say

| Reel | Posted rules / caption claims | Numbers claimed |
|---|---|---|
| 1 — DhNWnsHu33N (Dec 21 2026) | Euro FX (6E) 1-minute, 2020-2026. Raw baseline: VWAP anchored on London, TP = VWAP. Then: move TP to Lower Band 1; anchor VWAP at 03:00 CT; band multiplier k = 0.75; trade only when distance from VWAP d is in [19, 23) ticks; drop trades 05:00-06:00 CT (trade only after 06:00 CT); add exhaustion filter RSI(7) <= 25. **No exact entry trigger is given.** | Baseline: 4,352 trades, 78.1% WR, gross PF 1.01. Filtered: 101 trades, +$9,068 net on 1 contract, PF 5.44 (5.47 in MultiCharts), MC p95 DD $754, 79.21% WR, 7/7 positive years. |
| 2 — DhXnOW7Mz2C (Dec 25 2026) | 6E long + short combo, 1-minute, VWAP anchored 03:00 CT, band1 k = 0.75. Long from 07:00 CT: false breakdown below lower band1 closing back inside, distance > 40 ticks, pullback min RSI(17) >= 10 and signal-bar RSI(17) <= 85, daily RSI(2) < 30. Short from 06:00 CT: false breakout above upper band1 closing back down, 19 <= d < 23 ticks, signal-bar RSI(7) <= 25, rolling mean IBS(15) <= 0.5. Exits: VWAP and lower band1 limit targets; flat by 16:00 CT; stops 150 ticks (long), 95 ticks (short); hard max 1 trade per day. | 80.8% WR, PF 6.69 gross / 5.19 net, 7/7 green years, max closed DD $380.75, 120 trades (25 long + 95 short), 2020-2026. |

Notes on what is **not** in the reels: no formula for the entry on Reel 1; no VWAP/band formula text (volume or typical price); no tick size; no cost or swap; no position sizing; the screenshots are on 6E futures with volume-based VWAP. All of that is fixed as below.

## 2. Buffy's precise coded version

### 2.1 Shared rules (both reels)

| # | Item | Rule |
|---|---|---|
| 1 | Clock | America/Chicago (CT), DST aware; day boundary 00:00 CT; flat at 16:00 CT |
| 2 | Anchor | `ct_0200` = 02:00 CT (the caption's "London open 02:00 CT"), `ct_0300` = 03:00 CT; VWAP resets each CT day at the anchor |
| 3 | VWAP | cumulative mean of typical price (H+L+C)/3 over elapsed bars since the anchor; no volume in Dukascopy bid data |
| 4 | Sigma | population standard deviation of the same typical prices since the anchor |
| 5 | Bands | band1 = VWAP -/+ k x sigma, band2 = VWAP -/+ 2k x sigma; k in {0.5, 0.75, 1.0, 1.5, 2.0} |
| 6 | Entry price | close of the closed signal bar (1m); trade starts on the next 1m bar |
| 7 | Entry triggers (long; short is the mirror) | `reclaim`: previous bar closes below lower band and current bar closes back above lower band; `close_out`: one bar closes below lower band; `touch`: bar low <= lower band |
| 8 | Distance filter | distance from VWAP at the signal close, in ticks, in the trade direction: `off`, `t19_23` = 19 <= d < 23, `gt40` = d > 40, `atr_half` = d >= 0.5 x ATR(14) of the signal TF (in ticks) |
| 9 | Targets | `tp_vwap`: VWAP at the signal bar; `tp_same_side`: the band1 on the entry side (long: lower band1, short: upper band1; trade skipped when the target is not beyond the entry); `tp_opp_band`: the opposite band1 (long: upper band1, short: lower band1 = the caption's "Lower Band 1" for shorts); `two_targets`: VWAP then the opposite band1, 50/50 (Reel 2) |
| 10 | Stops | `sl_40`, `sl_95`, `sl_150` = fixed ticks from entry; `opp_band1` / `opp_band2` = the band1 / band2 **on the entry side** at the signal bar (long: lower band1 / lower band2; short: upper band1 / upper band2; these are the stop bands opposite the profit-target side, because a long stop at upper band1 would sit above the entry and cannot stop a long). A band stop is only used when it lies beyond the entry (for example a `close_out` long entered below lower band1 has lower band1 above the entry, so that trade is skipped); `time_30` / `time_60` = no price stop, flat after 30 / 60 minutes (R unit = 95 ticks for comparability); `caption_150_95` = 150 ticks long, 95 ticks short (Reel 2) |
| 11 | Exit mechanics | 1m bars after entry; stop checked before target inside a bar; gap fills at the open; time exit at the 16:00 CT bar open or the time-stop minute; if both targets are hit in one bar without the stop, both fill |
| 12 | Cap | `unlimited`: one position at a time, new signals while a trade is open are ignored; `one_per_day`: additionally at most one trade per CT day (first signal of the day) |
| 13 | Costs | full spread per round trip + commission (4.20 USD/lot RT on FX and metals) + swap 0.015% per night; R clipped +/-8; leverage cap 100x (10x crypto) |
| 14 | RSI / IBS | Wilder RSI on the signal-TF closes; RSI(7), RSI(17); IBS = (close - low)/(high - low) (0.5 when high = low), rolling mean of the last 15 bars including the signal bar; daily RSI(2) on completed CT daily closes, previous day's value used |

### 2.2 Reel 1 — coded variants

| Dimension | Options |
|---|---|
| Anchor | `ct_0200` (London open 02:00 CT), `ct_0300` |
| k | 0.5, 0.75, 1.0, 1.5, 2.0 |
| Entry trigger | `reclaim`, `close_out`, `touch` |
| Distance | `off`, `t19_23` |
| TP | `tp_vwap`, `tp_same_side`, `tp_opp_band` |
| Stop | `sl_40`, `sl_95`, `sl_150`, `opp_band1`, `opp_band2`, `time_30`, `time_60` |
| Time-of-day | `off`, `drop_0500_0600` (no entries in [05:00, 06:00) CT), `after_0600` (entries only at/after 06:00 CT) |
| RSI(7) exhaustion | `off`, `on` (short: RSI(7) <= 25; long mirror: RSI(7) >= 75) |
| Daily cap | `unlimited` (one position at a time), `one_per_day` |

Caption config (closest coded version): anchor `ct_0300`, k 0.75, distance `t19_23`, time-of-day `after_0600`, RSI(7) `on`, TP `tp_opp_band` (Lower Band 1), stop `sl_95`, cap `unlimited`, entry `close_out` (the caption gives no trigger; `reclaim` and `touch` are the other two coded triggers).

### 2.3 Reel 2 — coded rules and variants

Fixed: anchor `ct_0300`, entry `reclaim` (false break closing back inside), long window from 07:00 CT, short window from 06:00 CT, 16:00 CT flat.

- **Long:** false breakdown below lower band1 closing back inside; distance > 40 ticks; min RSI(17) over the 10 prior bars >= 10; signal-bar RSI(17) <= 85; previous completed CT daily RSI(2) < 30.
- **Short:** false breakout above upper band1 closing back down; 19 <= d < 23 ticks; signal-bar RSI(7) <= 25; rolling mean IBS(15) <= 0.5.
- **Caption config:** k 0.75, both sides, caption distances, TP `two_targets`, stop `caption_150_95`, all filters on, `one_per_day`.

| Dimension | Options |
|---|---|
| k | 0.5, 0.75, 1.0, 1.5, 2.0 |
| Side | `both`, `long`, `short` |
| Distance | `caption` (long > 40 ticks, short 19-23), `off`, `atr_half` |
| TP | `two_targets` (VWAP + opposite band1, 50/50), `tp_vwap`, `tp_opp_band` |
| Stop | `caption_150_95`, `sl_40`, `sl_95`, `sl_150`, `opp_band1`, `opp_band2`, `time_30`, `time_60` |
| Filters | `caption`, `off`, `no_rsi7`, `no_rsi17`, `no_ibs`, `no_drsi2` |
| Daily cap | `one_per_day`, `unlimited` |

### 2.4 Tick table (distance in ticks; EURUSD is the real 6E tick, the rest are stated conventions)

| Symbol | Tick | Note | 40 ticks | 19-23 ticks | 95 ticks | 150 ticks |
|---|---:|---|---:|---:|---:|---:|
| NDXUSD | 0.25 | 0.25 (NQ-style) | 10 | 4.75 to 5.75 | 23.75 | 37.5 |
| DJIUSD | 1 | 1.0 (YM-style) | 40 | 19 to 23 | 95 | 150 |
| SPXUSD | 0.25 | 0.25 (ES-style) | 10 | 4.75 to 5.75 | 23.75 | 37.5 |
| DAXEUR | 1 | 1.0 index point | 40 | 19 to 23 | 95 | 150 |
| EURUSD | 5e-05 | 0.00005 (6E tick) | 0.002 | 0.00095 to 0.00115 | 0.00475 | 0.0075 |
| XAUUSD | 0.1 | 0.10 (GC-style) | 4 | 1.9 to 2.3 | 9.5 | 15 |
| XAGUSD | 0.005 | 0.005 (SI-style) | 0.2 | 0.095 to 0.115 | 0.475 | 0.75 |
| BRNUSD | 0.01 | 0.01 (ICE-style) | 0.4 | 0.19 to 0.23 | 0.95 | 1.5 |
| ETHUSD | 0.1 | 0.10 | 4 | 1.9 to 2.3 | 9.5 | 15 |
| LTCUSD | 0.1 | 0.10 (data quote step) | 4 | 1.9 to 2.3 | 9.5 | 15 |
| DSHUSD | 0.001 | 0.001 (data quote step) | 0.04 | 0.019 to 0.023 | 0.095 | 0.15 |

For EURUSD: 40 ticks = 20 pips, 19-23 ticks = 9.5-11.5 pips, 95 ticks = 47.5 pips, 150 ticks = 75 pips. The ATR-scaled distance variant (`atr_half`, tested in the Reel 2 grid across all 11 symbols) removes the dependence on this table: distance >= 0.5 x ATR(14) of the signal TF.

## 3. Grids, selection and outputs

| Reel | Rows per symbol | Symbols | Total rows | File |
|---|---:|---:|---:|---|
| Reel 1 | 15,120 | 11 | 166,320 | `grid_reel1.csv.gz` |
| Reel 2 | 12,960 | 11 | 142,560 | `grid_reel2.csv.gz` |

Every row carries IS and OOS (1% and 0.05% risk), PF, WR, Max DD, worst day, Avg Daily Profit, IS validity, walk-forward folds, Monte Carlo (on the rows where it can change the gate), neighbour stability, overfitting flags and the gate label. `main_results.csv` holds the caption row and the IS-selected row for every reel x symbol; `trades_selected.csv` / `trades_caption.csv` hold those trades; `walk_forward.csv` and `monte_carlo.csv` hold the folds and bootstrap for the same rows.

## 4. EURUSD in detail — caption claims vs our numbers

### 4.1 Side-by-side (claims on 6E futures 2020-2026 vs this test on spot EURUSD 2021-2025)

| Reel | Source | Trades | WR % | PF (net of costs) | Net full 5y @1% | Net full 5y @0.05% | OOS trades | OOS WR % | OOS PF | OOS net @1% | OOS DD % | Positive years (ours) | Gate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| R1 | Caption: filtered system, 6E 1-min, 2020-2026: 101 trades, WR 79.21%, PF 5.44, +$9,068 net (1 contract), MC p95 DD $754, 7/7 positive years | **609** | **47.8** | **0.74** | -22.91% | -1.27% | 205 | 46.8 | 0.68 | -10.27% | 11.03% | 0/5 | FAIL_PROP |
| R2 | Caption: long + short combo, 6E 1-min, 2020-2026: 120 trades (25 L + 95 S), WR 80.8%, PF 6.69 gross / 5.19 net, max closed DD $380.75, 7/7 green years | **69** | **58.0** | **1.46** | 2.77% | 0.14% | 19 | 63.2 | 1.03 | 0.06% | 1.37% | 2/5 | WEAK |

Our PF is net of costs and swap on the 1%-risk R sequence; the caption PF is gross (Reel 1: 5.44 gross; Reel 2: 6.69 gross / 5.19 net). Our trade count is the whole 2021-2025 sample for the same coded rules; the caption's 101 / 120 trades cover 2020-2026 on 6E futures with volume VWAP. The caption's baseline (4,352 trades, WR 78.1%, gross PF 1.01) has no direct counterpart here because the caption does not define its entry trigger.

**Reel 1 caption slice with the three coded entry triggers, EURUSD** (anchor 03:00 CT, k 0.75, distance 19-23 ticks, after 06:00 CT, RSI(7) on, TP opposite band1, stop 95 ticks, `unlimited`):

| Entry trigger | IS tr | IS net % | OOS tr | OOS net % | OOS PF | OOS WR % | Full tr | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `reclaim` | 105 | 0.38% | 40 | 0.91% | 1.16 | 57.5 | 145 | PROMISING |
| `close_out` | 404 | -14.09% | 205 | -10.27% | 0.68 | 46.8 | 609 | FAIL_PROP |
| `touch` | 471 | -12.20% | 224 | -6.82% | 0.80 | 49.6 | 695 | FAIL_PROP |

**Year by year, EURUSD caption configs** (R-sum over the trades of that year, 1m signal, net of costs):

| Reel | Year | Trades | Sum R | WR % |
|---|---|---:|---:|---:|
| R1 | 2021 | 123 | -4.4 | 39.0 |
| R1 | 2022 | 86 | -2.3 | 52.3 |
| R1 | 2023 | 126 | -11.3 | 46.8 |
| R1 | 2024 | 137 | -0.3 | 55.5 |
| R1 | 2025 | 137 | -7.2 | 46.0 |
| R2 | 2021 | 13 | -0.1 | 46.2 |
| R2 | 2022 | 16 | +2.3 | 68.8 |
| R2 | 2023 | 15 | +1.0 | 60.0 |
| R2 | 2024 | 11 | -0.2 | 45.5 |
| R2 | 2025 | 14 | -0.3 | 64.3 |

### 4.2 EURUSD full grid: gate counts and marginals

- **Reel 1 EURUSD:** 15,120 rows; gates: FAIL_PROP 15048, FAIL_PROP_OOS 43, PROMISING 26, WEAK 3; IS-valid 72; OOS-positive 611 (4.0%); median IS net -24.19%, median OOS net -9.46%.
- **Reel 2 EURUSD:** 12,960 rows; gates: FAIL_PROP 11830, FAIL_PROP_OOS 731, WEAK 260, PROMISING 104, ROBUST 35; IS-valid 1130; OOS-positive 983 (7.6%); median IS net -9.70%, median OOS net -5.71%.

**EURUSD marginals** (median OOS net % and OOS-positive share by option, 1% risk):

| Reel | Dimension | Option | Rows | OOS+ | OOS+ % | Median IS net % | Median OOS net % |
|---|---|---|---:|---:|---:|---:|---:|
| R1 | anchor | `ct_0200` | 7560 | 234 | 3.1% | -26.04% | -10.44% |
| R1 | anchor | `ct_0300` | 7560 | 377 | 5.0% | -22.30% | -8.70% |
| R1 | k | `0.5` | 3024 | 92 | 3.0% | -27.39% | -11.73% |
| R1 | k | `0.75` | 3024 | 130 | 4.3% | -28.20% | -12.21% |
| R1 | k | `1.0` | 3024 | 51 | 1.7% | -28.17% | -11.59% |
| R1 | k | `1.5` | 3024 | 72 | 2.4% | -22.80% | -8.13% |
| R1 | k | `2.0` | 3024 | 266 | 8.8% | -13.36% | -2.93% |
| R1 | entry | `reclaim` | 5040 | 312 | 6.2% | -8.67% | -2.55% |
| R1 | entry | `close_out` | 5040 | 197 | 3.9% | -27.09% | -10.31% |
| R1 | entry | `touch` | 5040 | 102 | 2.0% | -35.18% | -15.11% |
| R1 | dist | `off` | 7560 | 175 | 2.3% | -33.73% | -15.34% |
| R1 | dist | `t19_23` | 7560 | 436 | 5.8% | -14.40% | -5.79% |
| R1 | tp | `tp_vwap` | 5040 | 314 | 6.2% | -28.49% | -12.24% |
| R1 | tp | `tp_same_side` | 5040 | 20 | 0.4% | -7.53% | -2.05% |
| R1 | tp | `tp_opp_band` | 5040 | 277 | 5.5% | -30.04% | -12.25% |
| R1 | stop | `sl_40` | 2160 | 70 | 3.2% | -46.38% | -19.43% |
| R1 | stop | `sl_95` | 2160 | 167 | 7.7% | -22.15% | -7.57% |
| R1 | stop | `sl_150` | 2160 | 190 | 8.8% | -13.16% | -4.34% |
| R1 | stop | `opp_band1` | 2160 | 6 | 0.3% | 0.00% | 0.00% |
| R1 | stop | `opp_band2` | 2160 | 51 | 2.4% | -97.28% | -80.46% |
| R1 | stop | `time_30` | 2160 | 53 | 2.5% | -22.03% | -10.70% |
| R1 | stop | `time_60` | 2160 | 74 | 3.4% | -22.06% | -9.57% |
| R1 | tod | `off` | 5040 | 216 | 4.3% | -25.04% | -9.42% |
| R1 | tod | `drop_0500_0600` | 5040 | 207 | 4.1% | -24.60% | -9.52% |
| R1 | tod | `after_0600` | 5040 | 188 | 3.7% | -22.89% | -9.39% |
| R1 | rsi7 | `off` | 7560 | 303 | 4.0% | -35.96% | -14.97% |
| R1 | rsi7 | `on` | 7560 | 308 | 4.1% | -14.76% | -5.86% |
| R1 | cap | `unlimited` | 7560 | 198 | 2.6% | -40.76% | -17.20% |
| R1 | cap | `one_per_day` | 7560 | 413 | 5.5% | -19.63% | -6.87% |
| R2 | k | `0.5` | 2592 | 287 | 11.1% | -11.09% | -4.64% |
| R2 | k | `0.75` | 2592 | 438 | 16.9% | -9.60% | -6.06% |
| R2 | k | `1.0` | 2592 | 68 | 2.6% | -10.08% | -6.16% |
| R2 | k | `1.5` | 2592 | 8 | 0.3% | -9.38% | -7.70% |
| R2 | k | `2.0` | 2592 | 182 | 7.0% | -8.66% | -4.37% |
| R2 | side | `both` | 4320 | 314 | 7.3% | -14.50% | -8.60% |
| R2 | side | `long` | 4320 | 132 | 3.1% | -6.60% | -3.63% |
| R2 | side | `short` | 4320 | 537 | 12.4% | -8.52% | -5.41% |
| R2 | dist | `caption` | 4320 | 827 | 19.1% | -1.02% | -1.15% |
| R2 | dist | `off` | 4320 | 73 | 1.7% | -17.99% | -9.88% |
| R2 | dist | `atr_half` | 4320 | 83 | 1.9% | -17.68% | -9.47% |
| R2 | tp | `two_targets` | 4320 | 293 | 6.8% | -9.77% | -5.90% |
| R2 | tp | `tp_vwap` | 4320 | 389 | 9.0% | -10.26% | -6.19% |
| R2 | tp | `tp_opp_band` | 4320 | 301 | 7.0% | -8.98% | -5.15% |
| R2 | stop | `caption_150_95` | 1620 | 168 | 10.4% | -3.72% | -3.47% |
| R2 | stop | `sl_40` | 1620 | 166 | 10.2% | -17.44% | -9.15% |
| R2 | stop | `sl_95` | 1620 | 156 | 9.6% | -6.16% | -3.72% |
| R2 | stop | `sl_150` | 1620 | 176 | 10.9% | -3.19% | -2.33% |
| R2 | stop | `opp_band1` | 1620 | 0 | 0.0% | -100.00% | -98.77% |
| R2 | stop | `opp_band2` | 1620 | 163 | 10.1% | -80.22% | -61.15% |
| R2 | stop | `time_30` | 1620 | 89 | 5.5% | -8.80% | -5.05% |
| R2 | stop | `time_60` | 1620 | 65 | 4.0% | -7.07% | -4.76% |
| R2 | filters | `caption` | 2160 | 178 | 8.2% | -5.02% | -3.61% |
| R2 | filters | `off` | 2160 | 190 | 8.8% | -29.22% | -14.53% |
| R2 | filters | `no_rsi7` | 2160 | 122 | 5.6% | -18.60% | -10.38% |
| R2 | filters | `no_rsi17` | 2160 | 178 | 8.2% | -5.02% | -3.61% |
| R2 | filters | `no_ibs` | 2160 | 151 | 7.0% | -4.86% | -3.38% |
| R2 | filters | `no_drsi2` | 2160 | 164 | 7.6% | -10.71% | -5.27% |
| R2 | cap | `one_per_day` | 6480 | 535 | 8.3% | -8.43% | -4.95% |
| R2 | cap | `unlimited` | 6480 | 448 | 6.9% | -11.54% | -7.20% |

### 4.3 EURUSD — IS-selected configuration per reel (selection on IS only)

| Reel | Config (anchor/k/entry or side/dist/tp/stop/tod or filters/rsi7/cap) | IS tr | IS net % | IS PF | IS WR % | IS DD % | IS worst day % | IS prop | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS worst day % | OOS prop | IS 0.05% net % | OOS 0.05% net % | AvgD $ | WF | MC P12 | nb% | Overfit flags | Gate |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| R1 | `ct_0300/0.75/reclaim/t19_23/tp_opp_band/sl_95/off/on/unlimited` | 110 | 2.40% | 1.16 | 50.9 | 3.23% | 1.03% | PASS | 41 | -0.13% | 0.98 | 56.1 | 2.06% | 1.03% | FAIL | 0.12% | -0.00% | -0.02 | 3/4 | n/a | 25 | SIGN_FLIP;OOS_PROP_FAIL | FAIL_PROP_OOS |
| R2 | `ct_0300/0.75/short/caption/tp_opp_band/opp_band2/no_rsi7/one_per_day` | 102 | 20.58% | 1.49 | 51.0 | 7.31% | 1.17% | PASS | 38 | 16.26% | 2.04 | 65.8 | 3.42% | 1.17% | PASS | 0.97% | 0.77% | 2.97 | 4/4 | 0.040 | 65 | none | ROBUST |

**EURUSD caption configuration row (the coded version of the caption):**

| Reel | Config | IS tr | IS net % | IS PF | IS WR % | IS DD % | IS prop | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS prop | Full tr | Full net % | Full 0.05% net % | WF | nb% | Gate |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|
| R1 | `ct_0300/0.75/close_out/t19_23/tp_opp_band/sl_95/after_0600/on/unlimited` | 404 | -14.09% | 0.76 | 48.3 | 17.43% | FAIL | 205 | -10.27% | 0.68 | 46.8 | 11.03% | FAIL | 609 | -22.91% | -1.27% | 1/4 | 5 | FAIL_PROP |
| R2 | `ct_0300/0.75/both/caption/two_targets/caption_150_95/caption/one_per_day` | 50 | 2.71% | 1.74 | 56.0 | 0.87% | PASS | 19 | 0.06% | 1.03 | 63.2 | 1.37% | PASS | 69 | 2.77% | 0.14% | 3/4 | 57 | WEAK |

**Walk-forward folds, IS-selected EURUSD configs** (1% risk, positive fold = net > 0 and >= 1 trade):

| Reel | F1 2022H2 | F2 2023H1 | F3 2023H2 | F4 2024H1 | Positive |
|---|---:|---:|---:|---:|---:|
| R1 | 1.53% (25) | -0.56% (21) | 0.65% (14) | 1.59% (11) | 3/4 |
| R2 | 10.94% (19) | 8.59% (17) | 0.93% (11) | 1.13% (12) | 4/4 |

### 4.4 EURUSD — parameter sensitivity (one step from the caption config)

OOS net % (1% risk) with the option changed and all other caption settings held; full table in `eurusd_sensitivity.csv` (includes the IS-selected config's neighbours too, `eurusd_neighbours.csv`).

**Reel R1 caption config** (`ct_0300/0.75/close_out/t19_23/tp_opp_band/sl_95/after_0600/on/unlimited`):

| Dimension | Option | OOS net % | OOS tr | OOS PF | OOS WR % | Gate |
|---|---|---:|---:|---:|---:|---|
| anchor | `ct_0200` | -6.83% | 190 | 0.75 | 47.9 | FAIL_PROP |
| k | `0.5` | -9.22% | 256 | 0.74 | 49.2 | FAIL_PROP |
| k | `1.0` | -6.34% | 135 | 0.70 | 44.4 | FAIL_PROP |
| k | `1.5` | -0.07% | 23 | 0.97 | 39.1 | FAIL_PROP |
| k | `2.0` | -0.51% | 2 | 0.00 | 0.0 | FAIL_PROP |
| entry | `reclaim` | 0.91% | 40 | 1.16 | 57.5 | PROMISING |
| entry | `touch` | -6.82% | 224 | 0.80 | 49.6 | FAIL_PROP |
| dist | `off` | -15.27% | 619 | 0.84 | 53.0 | FAIL_PROP |
| tod | `off` | -10.43% | 210 | 0.69 | 47.1 | FAIL_PROP |
| tod | `drop_0500_0600` | -10.03% | 207 | 0.69 | 46.9 | FAIL_PROP |
| rsi7 | `off` | -23.36% | 757 | 0.81 | 58.3 | FAIL_PROP |
| cap | `one_per_day` | -11.37% | 187 | 0.64 | 44.4 | FAIL_PROP |
| tp | `tp_vwap` | -10.60% | 210 | 0.62 | 53.3 | FAIL_PROP |
| tp | `tp_same_side` | -8.41% | 270 | 0.39 | 51.9 | FAIL_PROP |
| stop | `sl_40` | -24.76% | 217 | 0.64 | 42.9 | FAIL_PROP |
| stop | `sl_150` | -7.09% | 205 | 0.66 | 46.8 | FAIL_PROP |
| stop | `opp_band1` | 0.00% | 0 | 0.00 | 0.0 | FAIL_PROP |
| stop | `opp_band2` | -91.01% | 270 | 0.45 | 21.5 | FAIL_PROP |
| stop | `time_30` | -11.12% | 276 | 0.45 | 35.1 | FAIL_PROP |
| stop | `time_60` | -9.50% | 263 | 0.61 | 45.2 | FAIL_PROP |

**Reel R2 caption config** (`ct_0300/0.75/both/caption/two_targets/caption_150_95/caption/one_per_day`):

| Dimension | Option | OOS net % | OOS tr | OOS PF | OOS WR % | Gate |
|---|---|---:|---:|---:|---:|---|
| k | `0.5` | 0.76% | 7 | 4.61 | 71.4 | FAIL_PROP |
| k | `1.0` | -1.53% | 41 | 0.75 | 53.7 | FAIL_PROP_OOS |
| k | `1.5` | -2.80% | 31 | 0.45 | 41.9 | FAIL_PROP |
| k | `2.0` | -0.91% | 14 | 0.34 | 42.9 | FAIL_PROP |
| side | `long` | -1.02% | 1 | 0.00 | 0.0 | FAIL_PROP |
| side | `short` | 1.09% | 18 | 1.77 | 66.7 | WEAK |
| dist | `off` | -5.34% | 247 | 0.77 | 64.0 | FAIL_PROP_OOS |
| dist | `atr_half` | -6.06% | 242 | 0.74 | 64.0 | FAIL_PROP |
| filters | `off` | 2.22% | 53 | 1.37 | 66.0 | PROMISING |
| filters | `no_rsi7` | 2.35% | 42 | 1.56 | 69.0 | PROMISING |
| filters | `no_rsi17` | 0.06% | 19 | 1.03 | 63.2 | WEAK |
| filters | `no_ibs` | 0.08% | 19 | 1.03 | 63.2 | WEAK |
| filters | `no_drsi2` | 0.20% | 23 | 1.08 | 60.9 | WEAK |
| cap | `unlimited` | 0.06% | 19 | 1.03 | 63.2 | WEAK |
| tp | `tp_vwap` | 0.47% | 19 | 1.24 | 73.7 | WEAK |
| tp | `tp_opp_band` | -0.35% | 19 | 0.89 | 63.2 | FAIL_PROP_OOS |
| stop | `sl_40` | 1.88% | 19 | 1.45 | 63.2 | WEAK |
| stop | `sl_95` | 0.05% | 19 | 1.02 | 63.2 | WEAK |
| stop | `sl_150` | -0.52% | 19 | 0.75 | 63.2 | FAIL_PROP_OOS |
| stop | `opp_band1` | -64.05% | 19 | 0.00 | 0.0 | FAIL_PROP |
| stop | `opp_band2` | 3.60% | 19 | 1.57 | 57.9 | WEAK |
| stop | `time_30` | 0.24% | 19 | 1.32 | 42.1 | FAIL_PROP |
| stop | `time_60` | -0.52% | 19 | 0.73 | 36.8 | FAIL_PROP_OOS |

### 4.5 EURUSD — top grid rows (IS-valid, sorted by OOS net)

**Reel R1** (72 IS-valid rows of 15,120):

| Config | IS tr | IS net % | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | WF | MC P12 | nb% | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `ct_0300/0.75/reclaim/t19_23/tp_vwap/sl_95/drop_0500_0600/on/one_per_day` | 103 | 1.10% | 38 | 1.16% | 1.37 | 65.8 | 1.34% | 3/4 | 0.000 | 50 | PROMISING |
| `ct_0300/0.75/reclaim/t19_23/tp_vwap/sl_95/after_0600/on/one_per_day` | 102 | 0.91% | 38 | 1.16% | 1.37 | 65.8 | 1.34% | 3/4 | 0.000 | 50 | PROMISING |
| `ct_0300/0.75/reclaim/t19_23/tp_vwap/sl_95/drop_0500_0600/on/unlimited` | 107 | 0.66% | 41 | 0.91% | 1.26 | 63.4 | 1.34% | 3/4 | 0.000 | 45 | PROMISING |
| `ct_0300/0.75/reclaim/t19_23/tp_opp_band/sl_95/drop_0500_0600/on/unlimited` | 106 | 0.81% | 40 | 0.91% | 1.16 | 57.5 | 2.06% | 3/4 | 0.005 | 40 | PROMISING |
| `ct_0300/0.75/reclaim/t19_23/tp_vwap/sl_95/after_0600/on/unlimited` | 106 | 0.47% | 41 | 0.91% | 1.26 | 63.4 | 1.34% | 3/4 | 0.001 | 45 | PROMISING |
| `ct_0300/0.75/reclaim/t19_23/tp_opp_band/sl_95/after_0600/on/unlimited` | 105 | 0.38% | 40 | 0.91% | 1.16 | 57.5 | 2.06% | 2/4 | 0.006 | 40 | PROMISING |
| `ct_0300/0.75/reclaim/t19_23/tp_opp_band/sl_95/drop_0500_0600/on/one_per_day` | 103 | 0.46% | 38 | 0.85% | 1.15 | 57.9 | 2.06% | 2/4 | 0.006 | 40 | PROMISING |
| `ct_0300/0.75/reclaim/t19_23/tp_opp_band/sl_95/after_0600/on/one_per_day` | 102 | 0.04% | 38 | 0.85% | 1.15 | 57.9 | 2.06% | 2/4 | 0.010 | 40 | PROMISING |
| `ct_0300/0.75/reclaim/t19_23/tp_vwap/sl_150/drop_0500_0600/on/one_per_day` | 103 | 1.08% | 38 | 0.78% | 1.41 | 65.8 | 0.80% | 3/4 | 0.000 | 40 | PROMISING |
| `ct_0300/0.75/reclaim/t19_23/tp_vwap/sl_150/after_0600/on/one_per_day` | 102 | 0.96% | 38 | 0.78% | 1.41 | 65.8 | 0.80% | 3/4 | 0.000 | 45 | PROMISING |

**Reel R2** (1130 IS-valid rows of 12,960):

| Config | IS tr | IS net % | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | WF | MC P12 | nb% | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `ct_0300/0.75/short/caption/tp_opp_band/opp_band2/off/one_per_day` | 116 | 18.22% | 44 | 17.92% | 1.96 | 65.9 | 3.42% | 4/4 | 0.086 | 70 | ROBUST |
| `ct_0300/0.75/short/caption/tp_opp_band/opp_band2/no_rsi7/one_per_day` | 102 | 20.58% | 38 | 16.26% | 2.04 | 65.8 | 3.42% | 4/4 | 0.040 | 65 | ROBUST |
| `ct_0300/0.75/short/caption/tp_vwap/opp_band2/no_rsi7/unlimited` | 125 | 5.80% | 47 | 15.97% | 2.33 | 76.6 | 1.76% | 2/4 | 0.031 | 65 | PROMISING |
| `ct_0300/0.75/short/caption/two_targets/opp_band2/off/unlimited` | 148 | 4.00% | 54 | 15.74% | 1.93 | 61.1 | 2.70% | 3/4 | 0.146 | 70 | ROBUST |
| `ct_0300/0.75/both/caption/tp_opp_band/opp_band2/off/one_per_day` | 149 | 13.93% | 53 | 15.53% | 1.69 | 58.5 | 4.45% | 4/4 | 0.208 | 70 | ROBUST |
| `ct_0300/0.75/short/caption/tp_opp_band/opp_band2/no_rsi7/unlimited` | 123 | 13.32% | 43 | 14.72% | 1.81 | 62.8 | 3.61% | 3/4 | 0.153 | 65 | ROBUST |
| `ct_0300/0.75/both/caption/tp_opp_band/opp_band2/no_rsi7/one_per_day` | 111 | 16.48% | 42 | 14.47% | 1.83 | 61.9 | 4.45% | 4/4 | 0.095 | 65 | ROBUST |
| `ct_0300/0.75/short/caption/two_targets/opp_band2/off/one_per_day` | 116 | 14.32% | 44 | 14.13% | 1.99 | 65.9 | 2.49% | 4/4 | 0.028 | 70 | ROBUST |
| `ct_0300/0.75/short/caption/two_targets/opp_band2/no_rsi7/one_per_day` | 102 | 14.77% | 38 | 13.95% | 2.24 | 65.8 | 2.49% | 3/4 | 0.013 | 65 | ROBUST |
| `ct_0300/0.75/short/caption/tp_vwap/opp_band2/off/unlimited` | 155 | 3.91% | 60 | 13.89% | 1.77 | 71.7 | 3.40% | 3/4 | 0.122 | 65 | ROBUST |

## 5. All 11 symbols

### 5.1 IS-selected configuration per symbol (selection on IS only)

**Reel 1**

| Symbol | Config | IS tr | IS net % | IS PF | IS WR % | IS DD % | IS prop | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS worst day % | OOS prop | IS 0.05% net % | OOS 0.05% net % | AvgD $ | WF | MC P12 | nb% | Overfit flags | Gate |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| NDXUSD | `ct_0200/1.0/touch/t19_23/tp_opp_band/opp_band2/off/on/unlimited` | 38 | 10.58% | 1.67 | 65.8 | 3.58% | PASS | 6 | -0.65% | 0.82 | 50.0 | 3.41% | 1.26% | FAIL | 0.51% | -0.03% | -0.12 | 3/4 | n/a | 25 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| DJIUSD | `ct_0300/1.5/reclaim/off/tp_opp_band/time_60/after_0600/on/one_per_day` | 650 | 60.77% | 1.25 | 51.8 | 11.47% | PASS | 316 | -7.77% | 0.94 | 49.7 | 22.35% | 4.86% | FAIL | 2.55% | -0.29% | -1.42 | 4/4 | n/a | 10 | SIGN_FLIP;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| SPXUSD | `ct_0300/0.5/close_out/t19_23/tp_opp_band/sl_95/off/on/one_per_day` | 363 | 10.18% | 1.13 | 70.2 | 6.02% | PASS | 152 | -4.51% | 0.87 | 69.1 | 10.82% | 1.03% | FAIL | 0.51% | -0.22% | -0.82 | 4/4 | n/a | 20 | SIGN_FLIP;OOS_PROP_FAIL | FAIL_PROP_OOS |
| DAXEUR | `ct_0300/0.5/reclaim/t19_23/tp_opp_band/opp_band2/off/on/one_per_day` | 82 | 23.15% | 1.51 | 51.2 | 5.64% | PASS | 57 | 6.19% | 1.20 | 43.9 | 6.66% | 1.08% | PASS | 1.08% | 0.32% | 1.13 | 3/4 | 0.179 | 40 | none | PROMISING |
| EURUSD | `ct_0300/0.75/reclaim/t19_23/tp_opp_band/sl_95/off/on/unlimited` | 110 | 2.40% | 1.16 | 50.9 | 3.23% | PASS | 41 | -0.13% | 0.98 | 56.1 | 2.06% | 1.03% | FAIL | 0.12% | -0.00% | -0.02 | 3/4 | n/a | 25 | SIGN_FLIP;OOS_PROP_FAIL | FAIL_PROP_OOS |
| XAUUSD | `ct_0300/1.0/close_out/t19_23/tp_opp_band/opp_band2/drop_0500_0600/on/unlimited` | 95 | 13.70% | 1.20 | 37.9 | 6.83% | PASS | 0 | 0.00% | 0.00 | 0.0 | 0.00% | 0.00% | FAIL | 0.71% | 0.00% | 0.00 | 3/4 | n/a | 10 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| XAGUSD | `ct_0200/1.0/reclaim/t19_23/tp_opp_band/sl_95/off/off/one_per_day` | 234 | 4.98% | 1.17 | 50.9 | 7.05% | PASS | 160 | -16.00% | 0.62 | 49.4 | 17.36% | 1.06% | FAIL | 0.25% | -0.86% | -2.92 | 4/4 | n/a | 0 | SIGN_FLIP;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| BRNUSD | `ct_0200/2.0/close_out/t19_23/tp_opp_band/sl_95/after_0600/off/unlimited` | 83 | 7.73% | 1.55 | 69.9 | 2.36% | PASS | 61 | 3.76% | 1.36 | 65.6 | 2.25% | 1.05% | PASS | 0.38% | 0.19% | 0.69 | 3/4 | 0.001 | 30 | none | PROMISING |
| ETHUSD | `ct_0300/2.0/reclaim/t19_23/tp_opp_band/sl_150/after_0600/off/one_per_day` | 64 | 3.41% | 1.41 | 82.8 | 3.26% | PASS | 1 | 0.50% | 999.00 | 100.0 | 0.00% | 0.00% | PASS | 0.17% | 0.02% | 0.09 | 3/4 | 0.000 | 40 | OOS_TRADES_LT_30 | WEAK |
| LTCUSD | `ct_0200/1.5/touch/t19_23/tp_opp_band/opp_band2/off/on/one_per_day` | 172 | 30.22% | 1.38 | 47.1 | 5.13% | PASS | 87 | -0.87% | 0.98 | 43.7 | 8.63% | 1.96% | FAIL | 1.39% | -0.00% | -0.16 | 2/4 | n/a | 35 | SIGN_FLIP;OOS_PROP_FAIL | FAIL_PROP_OOS |
| DSHUSD | `ct_0200/2.0/close_out/t19_23/tp_vwap/time_60/off/off/one_per_day` | 50 | 48.28% | 6.39 | 20.0 | 2.48% | PASS | 34 | -5.05% | 0.46 | 17.6 | 8.21% | 2.92% | FAIL | 2.08% | -0.25% | -0.92 | 3/4 | n/a | 0 | SIGN_FLIP;OOS_PROP_FAIL | FAIL_PROP_OOS |

**Reel 2**

| Symbol | Config | IS tr | IS net % | IS PF | IS WR % | IS DD % | IS prop | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS worst day % | OOS prop | IS 0.05% net % | OOS 0.05% net % | AvgD $ | WF | MC P12 | nb% | Overfit flags | Gate |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| NDXUSD | `ct_0300/1.0/both/caption/tp_vwap/sl_150/caption/unlimited` | 198 | 8.91% | 1.10 | 55.1 | 9.55% | PASS | 79 | -6.02% | 0.85 | 46.8 | 13.85% | 2.07% | FAIL | 0.48% | -0.29% | -1.10 | 3/4 | n/a | 26 | SIGN_FLIP;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| DJIUSD | `ct_0300/1.5/both/off/tp_opp_band/time_60/no_ibs/one_per_day` | 477 | 38.19% | 1.20 | 50.9 | 8.94% | PASS | 216 | -25.81% | 0.74 | 46.3 | 34.51% | 4.86% | FAIL | 1.74% | -1.40% | -4.71 | 3/4 | n/a | 4 | SIGN_FLIP;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| SPXUSD | `ct_0300/1.0/both/caption/tp_opp_band/sl_40/caption/unlimited` | 110 | 38.52% | 1.66 | 50.9 | 7.19% | PASS | 70 | 16.23% | 1.37 | 37.1 | 15.94% | 3.15% | FAIL | 1.70% | 0.82% | 2.96 | 4/4 | 0.352 | 61 | OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| DAXEUR | `ct_0300/1.5/long/caption/tp_opp_band/sl_40/no_rsi7/one_per_day` | 101 | 44.54% | 1.75 | 48.5 | 6.07% | PASS | 60 | -2.76% | 0.92 | 38.3 | 7.80% | 1.04% | FAIL | 1.94% | -0.11% | -0.50 | 3/4 | n/a | 35 | SIGN_FLIP;OOS_PROP_FAIL | FAIL_PROP_OOS |
| EURUSD | `ct_0300/0.75/short/caption/tp_opp_band/opp_band2/no_rsi7/one_per_day` | 102 | 20.58% | 1.49 | 51.0 | 7.31% | PASS | 38 | 16.26% | 2.04 | 65.8 | 3.42% | 1.17% | PASS | 0.97% | 0.77% | 2.97 | 4/4 | 0.040 | 65 | none | ROBUST |
| XAUUSD | `ct_0300/2.0/short/atr_half/tp_opp_band/sl_40/caption/one_per_day` | 124 | 29.78% | 1.40 | 38.7 | 8.80% | PASS | 50 | -1.77% | 0.94 | 28.0 | 8.61% | 1.09% | FAIL | 1.39% | -0.05% | -0.32 | 2/4 | n/a | 13 | SIGN_FLIP;OOS_PROP_FAIL | FAIL_PROP_OOS |
| XAGUSD | `ct_0300/1.0/both/caption/tp_opp_band/sl_40/caption/one_per_day` | 47 | 4.79% | 1.38 | 53.2 | 5.08% | PASS | 35 | -10.98% | 0.42 | 37.1 | 11.40% | 1.15% | FAIL | 0.24% | -0.57% | -2.00 | 3/4 | n/a | 0 | SIGN_FLIP;OOS_PROP_FAIL | FAIL_PROP_OOS |
| BRNUSD | `ct_0300/1.5/short/off/tp_opp_band/sl_40/caption/one_per_day` | 321 | 35.32% | 1.19 | 41.7 | 9.99% | PASS | 113 | -23.99% | 0.56 | 34.5 | 25.89% | 1.16% | FAIL | 1.69% | -1.34% | -4.38 | 2/4 | n/a | 13 | SIGN_FLIP;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |
| ETHUSD | `ct_0300/2.0/short/caption/tp_opp_band/sl_150/off/unlimited` | 45 | 2.10% | 1.40 | 75.6 | 1.88% | PASS | 0 | 0.00% | 0.00 | 0.0 | 0.00% | 0.00% | FAIL | 0.11% | 0.00% | 0.00 | 3/4 | n/a | 9 | SIGN_FLIP;OOS_TRADES_LT_30;OOS_PROP_FAIL | FAIL_PROP_OOS |
| LTCUSD | `ct_0300/1.5/both/atr_half/tp_opp_band/caption_150_95/off/one_per_day` | 1263 | 20.66% | 1.19 | 67.5 | 4.92% | PASS | 548 | 2.55% | 1.08 | 68.6 | 3.82% | 1.01% | PASS | 0.97% | 0.13% | 0.46 | 2/4 | 0.059 | 35 | none | PROMISING |
| DSHUSD | `ct_0300/1.5/short/off/tp_opp_band/opp_band2/caption/unlimited` | 342 | 255.53% | 2.06 | 49.1 | 10.12% | PASS | 223 | -35.28% | 0.67 | 43.9 | 45.67% | 8.00% | FAIL | 6.82% | -2.00% | -6.44 | 4/4 | n/a | 4 | SIGN_FLIP;OOS_PROP_FAIL;OOS_DD_GE_12 | FAIL_PROP_OOS |

IS-selected gates: Reel 1: FAIL_PROP_OOS 8, PROMISING 2, WEAK 1; Reel 2: FAIL_PROP_OOS 9, ROBUST 1, PROMISING 1.

### 5.2 Caption configuration on every symbol

**Reel 1 caption config** (`ct_0300/0.75/close_out/t19_23/tp_opp_band/sl_95/after_0600/on/unlimited`)

| Symbol | IS tr | IS net % | IS PF | IS WR % | IS DD % | IS prop | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS prop | Full tr | Full net % | Full 0.05% net % | WF | nb% | Gate |
|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|
| NDXUSD | 3 | 0.01% | 1.01 | 33.3 | 0.18% | PASS | 1 | -0.09% | 0.00 | 0.0 | 0.09% | FAIL | 4 | -0.09% | -0.00% | 1/4 | 15 | FAIL_PROP |
| DJIUSD | 102 | -6.24% | 0.80 | 68.6 | 9.71% | FAIL | 37 | -0.12% | 0.99 | 70.3 | 3.04% | FAIL | 139 | -6.36% | -0.31% | 2/4 | 30 | FAIL_PROP |
| SPXUSD | 244 | 2.89% | 1.06 | 65.6 | 5.93% | PASS | 107 | 0.65% | 1.03 | 70.1 | 5.86% | PASS | 351 | 3.56% | 0.20% | 2/4 | 35 | PROMISING |
| DAXEUR | 265 | -1.83% | 0.96 | 58.1 | 6.76% | FAIL | 71 | -4.53% | 0.76 | 57.7 | 5.21% | FAIL | 336 | -6.28% | -0.31% | 2/4 | 10 | FAIL_PROP |
| EURUSD | 404 | -14.09% | 0.76 | 48.3 | 17.43% | FAIL | 205 | -10.27% | 0.68 | 46.8 | 11.03% | FAIL | 609 | -22.91% | -1.27% | 1/4 | 5 | FAIL_PROP |
| XAUUSD | 226 | 1.17% | 1.03 | 57.1 | 5.35% | PASS | 19 | -1.33% | 0.76 | 63.2 | 3.35% | FAIL | 245 | -0.17% | 0.00% | 2/4 | 20 | FAIL_PROP_OOS |
| XAGUSD | 351 | -15.11% | 0.65 | 40.2 | 17.82% | FAIL | 140 | -14.18% | 0.51 | 45.0 | 14.29% | FAIL | 491 | -27.15% | -1.56% | 2/4 | 5 | FAIL_PROP |
| BRNUSD | 218 | -16.70% | 0.64 | 52.8 | 19.46% | FAIL | 171 | -4.90% | 0.84 | 55.0 | 6.57% | FAIL | 389 | -20.78% | -1.14% | 0/4 | 10 | FAIL_PROP |
| ETHUSD | 69 | -17.97% | 0.30 | 52.2 | 18.28% | FAIL | 2 | 0.55% | 999.00 | 100.0 | 0.00% | PASS | 71 | -17.52% | -0.95% | 0/4 | 60 | FAIL_PROP |
| LTCUSD | 287 | -2.50% | 0.92 | 54.0 | 7.46% | FAIL | 126 | -2.27% | 0.79 | 50.8 | 3.02% | FAIL | 413 | -4.71% | -0.23% | 1/4 | 10 | FAIL_PROP |
| DSHUSD | 0 | 0.00% | 0.00 | 0.0 | 0.00% | FAIL | 0 | 0.00% | 0.00 | 0.0 | 0.00% | FAIL | 0 | 0.00% | 0.00% | 0/4 | 0 | FAIL_PROP |

**Reel 2 caption config** (`ct_0300/0.75/both/caption/two_targets/caption_150_95/caption/one_per_day`)

| Symbol | IS tr | IS net % | IS PF | IS WR % | IS DD % | IS prop | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS prop | Full tr | Full net % | Full 0.05% net % | WF | nb% | Gate |
|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|
| NDXUSD | 160 | -7.20% | 0.89 | 47.5 | 14.07% | FAIL | 53 | -5.71% | 0.77 | 41.5 | 7.31% | FAIL | 213 | -12.50% | -0.62% | 1/4 | 26 | FAIL_PROP |
| DJIUSD | 145 | 0.55% | 1.02 | 60.0 | 4.20% | PASS | 56 | -1.20% | 0.92 | 57.1 | 4.26% | FAIL | 201 | -0.65% | -0.02% | 1/4 | 26 | FAIL_PROP_OOS |
| SPXUSD | 85 | 0.57% | 1.03 | 67.1 | 3.94% | PASS | 46 | -7.60% | 0.49 | 43.5 | 8.85% | FAIL | 131 | -7.08% | -0.36% | 3/4 | 17 | FAIL_PROP_OOS |
| DAXEUR | 91 | 1.14% | 1.08 | 58.2 | 3.21% | PASS | 47 | 4.08% | 1.60 | 70.2 | 1.30% | PASS | 138 | 5.26% | 0.26% | 2/4 | 70 | PROMISING |
| EURUSD | 50 | 2.71% | 1.74 | 56.0 | 0.87% | PASS | 19 | 0.06% | 1.03 | 63.2 | 1.37% | PASS | 69 | 2.77% | 0.14% | 3/4 | 57 | WEAK |
| XAUUSD | 91 | -7.06% | 0.60 | 49.5 | 8.24% | FAIL | 61 | 2.49% | 1.23 | 65.6 | 3.38% | PASS | 152 | -4.75% | -0.24% | 1/4 | 61 | FAIL_PROP |
| XAGUSD | 30 | -2.36% | 0.48 | 40.0 | 3.09% | FAIL | 28 | -1.18% | 0.69 | 46.4 | 1.76% | FAIL | 58 | -3.51% | -0.18% | 0/4 | 4 | FAIL_PROP |
| BRNUSD | 111 | -5.50% | 0.76 | 49.5 | 8.54% | FAIL | 40 | 0.11% | 1.02 | 57.5 | 1.58% | PASS | 151 | -5.39% | -0.27% | 0/4 | 22 | FAIL_PROP |
| ETHUSD | 185 | -35.86% | 0.57 | 38.9 | 41.41% | FAIL | 88 | -20.17% | 0.53 | 40.9 | 20.89% | FAIL | 273 | -48.80% | -3.22% | 0/4 | 4 | FAIL_PROP |
| LTCUSD | 22 | -3.88% | 0.40 | 36.4 | 4.41% | FAIL | 0 | 0.00% | 0.00 | 0.0 | 0.00% | FAIL | 22 | -3.88% | -0.20% | 0/4 | 13 | FAIL_PROP |
| DSHUSD | 181 | -46.53% | 0.66 | 28.7 | 53.34% | FAIL | 85 | -26.84% | 0.50 | 38.8 | 29.98% | FAIL | 266 | -60.88% | -4.39% | 0/4 | 9 | FAIL_PROP |

### 5.3 Rows that pass the gates, all symbols

**Reel 1:** 728 rows with gate ROBUST or PROMISING out of 166,320 (ROBUST 93, PROMISING 635).

| Symbol | Config | IS tr | IS net % | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | WF | MC P12 | nb% | Gate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| DJIUSD | `ct_0200/2.0/close_out/off/tp_vwap/sl_150/off/on/one_per_day` | 279 | 11.38% | 131 | 18.89% | 1.38 | 54.2 | 6.06% | 2/4 | 0.531 | 60 | PROMISING |
| DJIUSD | `ct_0200/2.0/close_out/off/tp_vwap/sl_150/drop_0500_0600/on/one_per_day` | 279 | 11.38% | 131 | 18.89% | 1.38 | 54.2 | 6.06% | 2/4 | 0.521 | 60 | PROMISING |
| DJIUSD | `ct_0200/2.0/close_out/off/tp_vwap/sl_150/after_0600/on/one_per_day` | 279 | 11.38% | 131 | 18.89% | 1.38 | 54.2 | 6.06% | 2/4 | 0.537 | 60 | PROMISING |
| DJIUSD | `ct_0200/2.0/close_out/off/tp_vwap/sl_150/off/on/unlimited` | 295 | 8.24% | 152 | 18.01% | 1.29 | 53.3 | 6.88% | 2/4 | 0.631 | 70 | PROMISING |
| DJIUSD | `ct_0200/2.0/close_out/off/tp_vwap/sl_150/drop_0500_0600/on/unlimited` | 295 | 8.24% | 152 | 18.01% | 1.29 | 53.3 | 6.88% | 2/4 | 0.642 | 70 | PROMISING |
| DJIUSD | `ct_0200/2.0/close_out/off/tp_vwap/sl_150/after_0600/on/unlimited` | 295 | 8.24% | 152 | 18.01% | 1.29 | 53.3 | 6.88% | 2/4 | 0.647 | 70 | PROMISING |
| LTCUSD | `ct_0200/2.0/close_out/t19_23/tp_opp_band/sl_40/drop_0500_0600/off/one_per_day` | 678 | 9.59% | 300 | 14.95% | 1.21 | 57.7 | 5.91% | 3/4 | 0.772 | 80 | PROMISING |
| LTCUSD | `ct_0200/2.0/touch/t19_23/tp_opp_band/sl_40/drop_0500_0600/off/one_per_day` | 698 | 17.05% | 301 | 13.65% | 1.19 | 57.5 | 5.98% | 3/4 | 0.747 | 80 | PROMISING |
| LTCUSD | `ct_0200/1.0/close_out/t19_23/tp_vwap/sl_40/drop_0500_0600/off/one_per_day` | 748 | 6.23% | 304 | 13.27% | 1.21 | 63.8 | 5.23% | 3/4 | 0.695 | 75 | PROMISING |
| LTCUSD | `ct_0200/0.5/close_out/t19_23/tp_vwap/sl_40/drop_0500_0600/off/one_per_day` | 756 | 2.89% | 304 | 13.26% | 1.21 | 63.8 | 5.23% | 3/4 | 0.717 | 80 | PROMISING |
| LTCUSD | `ct_0200/0.5/touch/t19_23/tp_vwap/sl_40/drop_0500_0600/off/one_per_day` | 757 | 3.42% | 304 | 13.26% | 1.21 | 63.8 | 5.23% | 3/4 | 0.703 | 80 | PROMISING |
| LTCUSD | `ct_0200/0.75/close_out/t19_23/tp_vwap/sl_40/drop_0500_0600/off/one_per_day` | 753 | 3.48% | 304 | 13.26% | 1.21 | 63.8 | 5.23% | 3/4 | 0.710 | 75 | PROMISING |
| LTCUSD | `ct_0200/0.75/touch/t19_23/tp_vwap/sl_40/drop_0500_0600/off/one_per_day` | 753 | 3.31% | 304 | 13.26% | 1.21 | 63.8 | 5.23% | 3/4 | 0.707 | 75 | PROMISING |
| LTCUSD | `ct_0200/1.0/touch/t19_23/tp_vwap/sl_40/drop_0500_0600/off/one_per_day` | 752 | 2.40% | 304 | 13.26% | 1.21 | 63.8 | 5.23% | 3/4 | 0.723 | 75 | PROMISING |
| LTCUSD | `ct_0200/2.0/touch/t19_23/tp_vwap/sl_40/off/off/one_per_day` | 714 | 8.31% | 304 | 13.22% | 1.21 | 64.1 | 4.50% | 3/4 | 0.596 | 80 | PROMISING |
| DJIUSD | `ct_0300/2.0/close_out/off/tp_opp_band/sl_150/off/on/unlimited` | 221 | 10.61% | 104 | 13.07% | 1.29 | 50.0 | 7.79% | 2/4 | 0.620 | 50 | PROMISING |
| DJIUSD | `ct_0300/2.0/close_out/off/tp_opp_band/sl_150/drop_0500_0600/on/unlimited` | 221 | 10.61% | 104 | 13.07% | 1.29 | 50.0 | 7.79% | 2/4 | 0.625 | 50 | PROMISING |
| DJIUSD | `ct_0300/2.0/close_out/off/tp_opp_band/sl_150/after_0600/on/unlimited` | 221 | 10.61% | 104 | 13.07% | 1.29 | 50.0 | 7.79% | 2/4 | 0.615 | 50 | PROMISING |
| LTCUSD | `ct_0200/0.5/close_out/t19_23/tp_opp_band/sl_40/drop_0500_0600/off/one_per_day` | 756 | 9.96% | 304 | 12.89% | 1.19 | 61.5 | 7.01% | 3/4 | 0.741 | 85 | PROMISING |
| LTCUSD | `ct_0200/0.5/touch/t19_23/tp_opp_band/sl_40/drop_0500_0600/off/one_per_day` | 757 | 10.68% | 304 | 12.89% | 1.19 | 61.5 | 7.01% | 3/4 | 0.724 | 85 | PROMISING |
| LTCUSD | `ct_0200/1.5/touch/t19_23/tp_opp_band/sl_40/after_0600/off/one_per_day` | 611 | 21.47% | 289 | 12.64% | 1.19 | 58.8 | 7.04% | 2/4 | 0.540 | 75 | PROMISING |
| DJIUSD | `ct_0300/2.0/close_out/off/tp_opp_band/opp_band2/off/on/unlimited` | 223 | 3.87% | 104 | 12.56% | 1.33 | 51.9 | 6.12% | 3/4 | 0.663 | 60 | PROMISING |
| DJIUSD | `ct_0300/2.0/close_out/off/tp_opp_band/opp_band2/drop_0500_0600/on/unlimited` | 223 | 3.87% | 104 | 12.56% | 1.33 | 51.9 | 6.12% | 3/4 | 0.659 | 60 | PROMISING |
| DJIUSD | `ct_0300/2.0/close_out/off/tp_opp_band/opp_band2/after_0600/on/unlimited` | 223 | 3.87% | 104 | 12.56% | 1.33 | 51.9 | 6.12% | 3/4 | 0.627 | 60 | PROMISING |
| LTCUSD | `ct_0200/0.75/close_out/t19_23/tp_opp_band/sl_40/drop_0500_0600/off/one_per_day` | 753 | 11.26% | 304 | 12.24% | 1.18 | 60.2 | 6.68% | 3/4 | 0.752 | 75 | PROMISING |

(first 25 of 728; all rows in `grid_reel1.csv.gz`)

Gate-passing rows by symbol: DJIUSD 49, SPXUSD 73, DAXEUR 68, EURUSD 26, XAUUSD 3, BRNUSD 7, LTCUSD 502.

**Reel 2:** 2346 rows with gate ROBUST or PROMISING out of 142,560 (ROBUST 663, PROMISING 1683).

| Symbol | Config | IS tr | IS net % | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | WF | MC P12 | nb% | Gate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| DAXEUR | `ct_0300/2.0/both/caption/tp_opp_band/sl_40/no_rsi7/one_per_day` | 178 | 24.85% | 66 | 25.42% | 1.65 | 45.5 | 6.24% | 2/4 | 0.427 | 83 | PROMISING |
| DAXEUR | `ct_0300/2.0/long/caption/tp_opp_band/sl_40/no_rsi7/one_per_day` | 114 | 21.57% | 56 | 21.76% | 1.62 | 42.9 | 5.26% | 3/4 | 0.347 | 78 | ROBUST |
| DAXEUR | `ct_0300/2.0/both/caption/two_targets/sl_40/no_rsi7/one_per_day` | 178 | 23.46% | 66 | 21.71% | 1.63 | 48.5 | 4.92% | 4/4 | 0.301 | 78 | ROBUST |
| DAXEUR | `ct_0300/1.0/long/caption/tp_opp_band/time_60/off/unlimited` | 404 | 12.56% | 282 | 20.79% | 1.39 | 53.5 | 5.38% | 2/4 | 0.093 | 74 | PROMISING |
| SPXUSD | `ct_0300/1.0/long/atr_half/two_targets/sl_40/caption/unlimited` | 180 | 5.36% | 73 | 19.49% | 1.53 | 49.3 | 10.13% | 2/4 | 0.635 | 65 | PROMISING |
| SPXUSD | `ct_0300/1.0/long/atr_half/two_targets/sl_40/no_rsi17/unlimited` | 180 | 5.36% | 73 | 19.49% | 1.53 | 49.3 | 10.13% | 2/4 | 0.648 | 65 | PROMISING |
| SPXUSD | `ct_0300/1.0/long/atr_half/two_targets/sl_40/no_ibs/unlimited` | 180 | 5.36% | 73 | 19.49% | 1.53 | 49.3 | 10.13% | 2/4 | 0.611 | 65 | PROMISING |
| SPXUSD | `ct_0300/1.0/long/atr_half/tp_opp_band/caption_150_95/no_drsi2/one_per_day` | 449 | 1.11% | 184 | 19.02% | 1.62 | 67.4 | 3.72% | 2/4 | 0.235 | 78 | PROMISING |
| SPXUSD | `ct_0300/1.0/long/atr_half/tp_opp_band/sl_150/no_drsi2/one_per_day` | 449 | 1.11% | 184 | 19.02% | 1.62 | 67.4 | 3.72% | 2/4 | 0.214 | 78 | PROMISING |
| DAXEUR | `ct_0300/2.0/long/caption/two_targets/sl_40/no_rsi7/one_per_day` | 114 | 23.17% | 56 | 18.38% | 1.57 | 46.4 | 4.67% | 3/4 | 0.214 | 83 | ROBUST |
| SPXUSD | `ct_0300/1.0/long/off/two_targets/sl_40/caption/unlimited` | 184 | 6.92% | 78 | 18.01% | 1.46 | 50.0 | 9.86% | 2/4 | 0.611 | 65 | PROMISING |
| SPXUSD | `ct_0300/1.0/long/off/two_targets/sl_40/no_rsi17/unlimited` | 184 | 6.92% | 78 | 18.01% | 1.46 | 50.0 | 9.86% | 2/4 | 0.628 | 65 | PROMISING |
| SPXUSD | `ct_0300/1.0/long/off/two_targets/sl_40/no_ibs/unlimited` | 184 | 6.92% | 78 | 18.01% | 1.46 | 50.0 | 9.86% | 2/4 | 0.640 | 65 | PROMISING |
| DAXEUR | `ct_0300/1.0/long/caption/two_targets/time_60/off/unlimited` | 404 | 11.89% | 282 | 17.98% | 1.36 | 55.0 | 5.00% | 2/4 | 0.048 | 56 | PROMISING |
| EURUSD | `ct_0300/0.75/short/caption/tp_opp_band/opp_band2/off/one_per_day` | 116 | 18.22% | 44 | 17.92% | 1.96 | 65.9 | 3.42% | 4/4 | 0.086 | 70 | ROBUST |
| DAXEUR | `ct_0300/1.0/long/caption/tp_opp_band/time_60/off/one_per_day` | 199 | 3.67% | 137 | 17.24% | 1.75 | 58.4 | 2.55% | 2/4 | 0.017 | 78 | PROMISING |
| SPXUSD | `ct_0300/1.0/long/atr_half/tp_opp_band/sl_95/caption/unlimited` | 159 | 1.96% | 67 | 16.86% | 1.89 | 62.7 | 3.52% | 1/4 | 0.177 | 70 | PROMISING |
| SPXUSD | `ct_0300/1.0/long/atr_half/tp_opp_band/sl_95/no_rsi17/unlimited` | 159 | 1.96% | 67 | 16.86% | 1.89 | 62.7 | 3.52% | 1/4 | 0.149 | 70 | PROMISING |
| SPXUSD | `ct_0300/1.0/long/atr_half/tp_opp_band/sl_95/no_ibs/unlimited` | 159 | 1.96% | 67 | 16.86% | 1.89 | 62.7 | 3.52% | 1/4 | 0.179 | 70 | PROMISING |
| EURUSD | `ct_0300/0.75/short/caption/tp_opp_band/opp_band2/no_rsi7/one_per_day` | 102 | 20.58% | 38 | 16.26% | 2.04 | 65.8 | 3.42% | 4/4 | 0.040 | 65 | ROBUST |
| SPXUSD | `ct_0300/1.0/long/off/tp_opp_band/caption_150_95/no_drsi2/one_per_day` | 453 | 1.22% | 189 | 16.20% | 1.52 | 68.8 | 3.72% | 2/4 | 0.232 | 74 | PROMISING |
| SPXUSD | `ct_0300/1.0/long/off/tp_opp_band/sl_150/no_drsi2/one_per_day` | 453 | 1.22% | 189 | 16.20% | 1.52 | 68.8 | 3.72% | 2/4 | 0.241 | 70 | PROMISING |
| EURUSD | `ct_0300/0.75/short/caption/tp_vwap/opp_band2/no_rsi7/unlimited` | 125 | 5.80% | 47 | 15.97% | 2.33 | 76.6 | 1.76% | 2/4 | 0.031 | 65 | PROMISING |
| EURUSD | `ct_0300/0.75/short/caption/two_targets/opp_band2/off/unlimited` | 148 | 4.00% | 54 | 15.74% | 1.93 | 61.1 | 2.70% | 3/4 | 0.146 | 70 | ROBUST |
| SPXUSD | `ct_0300/1.0/long/atr_half/tp_opp_band/time_60/caption/unlimited` | 177 | 9.70% | 68 | 15.53% | 2.12 | 58.8 | 3.53% | 1/4 | 0.019 | 70 | PROMISING |

(first 25 of 2346; all rows in `grid_reel2.csv.gz`)

Gate-passing rows by symbol: DJIUSD 253, SPXUSD 922, DAXEUR 698, EURUSD 139, XAUUSD 62, BRNUSD 19, LTCUSD 253.


### 5.4 Signal time-frame check (5m and 15m signal bars) for the chosen configs

The grids are on 1m (the reels' chart). The IS-selected and caption configs were re-run with the same rules on 5m and 15m signal bars (VWAP/bands/RSI rebuilt on those bars, exits still on 1m):

| Reel | Role | Symbol | TF | IS tr | IS net % | IS PF | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| R1 | selected | NDXUSD | 5 | 3 | 1.95% | 999.00 | 1 | 0.62% | 999.00 | 100.0 | 0.00% |
| R1 | selected | NDXUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | caption | NDXUSD | 5 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | caption | NDXUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | selected | NDXUSD | 5 | 18 | 6.29% | 2.27 | 8 | -1.42% | 0.66 | 37.5 | 2.76% |
| R2 | selected | NDXUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | caption | NDXUSD | 5 | 35 | -0.61% | 0.96 | 11 | -4.85% | 0.35 | 27.3 | 4.85% |
| R2 | caption | NDXUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | selected | DJIUSD | 5 | 42 | 0.26% | 1.04 | 15 | -6.07% | 0.14 | 20.0 | 6.87% |
| R1 | selected | DJIUSD | 15 | 6 | -0.25% | 0.00 | 5 | -0.21% | 0.00 | 0.0 | 0.21% |
| R1 | caption | DJIUSD | 5 | 1 | 0.10% | 999.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | caption | DJIUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | selected | DJIUSD | 5 | 26 | 0.98% | 1.23 | 11 | -6.35% | 0.08 | 18.2 | 6.75% |
| R2 | selected | DJIUSD | 15 | 2 | -0.08% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | caption | DJIUSD | 5 | 28 | -1.82% | 0.76 | 15 | 1.09% | 1.38 | 66.7 | 1.43% |
| R2 | caption | DJIUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | selected | SPXUSD | 5 | 13 | 0.87% | 1.49 | 5 | -1.12% | 0.27 | 20.0 | 1.12% |
| R1 | selected | SPXUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | caption | SPXUSD | 5 | 2 | 0.77% | 999.00 | 1 | -0.48% | 0.00 | 0.0 | 0.48% |
| R1 | caption | SPXUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | selected | SPXUSD | 5 | 17 | 15.73% | 3.83 | 7 | -4.50% | 0.28 | 14.3 | 4.50% |
| R2 | selected | SPXUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | caption | SPXUSD | 5 | 18 | 2.36% | 2.12 | 8 | 1.32% | 2.20 | 62.5 | 0.85% |
| R2 | caption | SPXUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | selected | DAXEUR | 5 | 12 | -6.91% | 0.20 | 3 | -0.60% | 0.59 | 33.3 | 1.04% |
| R1 | selected | DAXEUR | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | caption | DAXEUR | 5 | 3 | 0.25% | 1.82 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | caption | DAXEUR | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | selected | DAXEUR | 5 | 85 | -0.06% | 1.00 | 51 | -1.49% | 0.95 | 37.3 | 10.48% |
| R2 | selected | DAXEUR | 15 | 69 | 5.71% | 1.15 | 44 | 16.46% | 1.66 | 40.9 | 10.55% |
| R2 | caption | DAXEUR | 5 | 8 | -0.43% | 0.48 | 11 | -2.16% | 0.30 | 27.3 | 2.53% |
| R2 | caption | DAXEUR | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | selected | EURUSD | 5 | 23 | -0.74% | 0.66 | 5 | -0.68% | 0.16 | 20.0 | 0.68% |
| R1 | selected | EURUSD | 15 | 1 | -0.11% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | caption | EURUSD | 5 | 17 | -0.69% | 0.27 | 5 | -0.41% | 0.39 | 40.0 | 0.68% |
| R1 | caption | EURUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | selected | EURUSD | 5 | 59 | 2.88% | 1.11 | 24 | 7.57% | 2.01 | 58.3 | 2.27% |
| R2 | selected | EURUSD | 15 | 23 | -2.87% | 0.59 | 10 | -1.27% | 0.63 | 30.0 | 1.70% |
| R2 | caption | EURUSD | 5 | 14 | -1.08% | 0.29 | 2 | -0.11% | 0.00 | 0.0 | 0.11% |
| R2 | caption | EURUSD | 15 | 1 | -0.11% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | selected | XAUUSD | 5 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | selected | XAUUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | caption | XAUUSD | 5 | 6 | -0.19% | 0.71 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | caption | XAUUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | selected | XAUUSD | 5 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | selected | XAUUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | caption | XAUUSD | 5 | 10 | -0.03% | 0.97 | 9 | -1.14% | 0.34 | 44.4 | 1.73% |
| R2 | caption | XAUUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | selected | XAGUSD | 5 | 186 | 0.96% | 1.04 | 127 | 2.13% | 1.08 | 55.9 | 3.51% |
| R1 | selected | XAGUSD | 15 | 130 | -13.76% | 0.36 | 79 | 3.33% | 1.29 | 51.9 | 2.79% |
| R1 | caption | XAGUSD | 5 | 13 | -0.67% | 0.40 | 4 | 0.00% | 1.00 | 25.0 | 0.26% |
| R1 | caption | XAGUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | selected | XAGUSD | 5 | 7 | -0.15% | 0.86 | 8 | -0.30% | 0.87 | 50.0 | 1.60% |
| R2 | selected | XAGUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | caption | XAGUSD | 5 | 9 | -0.41% | 0.47 | 7 | -0.70% | 0.07 | 28.6 | 0.75% |
| R2 | caption | XAGUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | selected | BRNUSD | 5 | 50 | -0.10% | 0.99 | 45 | 5.85% | 1.95 | 73.3 | 1.13% |
| R1 | selected | BRNUSD | 15 | 47 | 3.03% | 1.35 | 28 | 1.29% | 1.24 | 67.9 | 1.63% |
| R1 | caption | BRNUSD | 5 | 6 | -0.56% | 0.15 | 2 | -0.20% | 0.00 | 0.0 | 0.20% |
| R1 | caption | BRNUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | selected | BRNUSD | 5 | 5 | -0.60% | 0.31 | 2 | 0.31% | 7.18 | 50.0 | 0.05% |
| R2 | selected | BRNUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | caption | BRNUSD | 5 | 18 | 0.37% | 1.22 | 9 | -0.71% | 0.27 | 33.3 | 0.76% |
| R2 | caption | BRNUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | selected | ETHUSD | 5 | 60 | -5.06% | 0.68 | 6 | 5.98% | 6.17 | 83.3 | 1.10% |
| R1 | selected | ETHUSD | 15 | 46 | -2.53% | 0.80 | 11 | -7.09% | 0.17 | 27.3 | 7.78% |
| R1 | caption | ETHUSD | 5 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | caption | ETHUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | selected | ETHUSD | 5 | 35 | -4.80% | 0.55 | 1 | 0.41% | 999.00 | 100.0 | 0.00% |
| R2 | selected | ETHUSD | 15 | 19 | -0.36% | 0.93 | 4 | -2.54% | 0.22 | 25.0 | 3.26% |
| R2 | caption | ETHUSD | 5 | 25 | 2.48% | 1.22 | 19 | -0.05% | 1.00 | 36.8 | 7.35% |
| R2 | caption | ETHUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | selected | LTCUSD | 5 | 0 | 0.00% | 0.00 | 1 | -0.11% | 0.00 | 0.0 | 0.11% |
| R1 | selected | LTCUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | caption | LTCUSD | 5 | 11 | 0.28% | 1.49 | 4 | -0.06% | 0.21 | 25.0 | 0.06% |
| R1 | caption | LTCUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | selected | LTCUSD | 5 | 1258 | 10.70% | 1.10 | 546 | 2.21% | 1.07 | 67.2 | 5.69% |
| R2 | selected | LTCUSD | 15 | 1220 | 0.48% | 1.00 | 532 | -0.01% | 1.00 | 59.2 | 4.05% |
| R2 | caption | LTCUSD | 5 | 6 | -0.34% | 0.77 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | caption | LTCUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | selected | DSHUSD | 5 | 3 | -2.04% | 0.00 | 4 | -0.91% | 0.00 | 0.0 | 0.91% |
| R1 | selected | DSHUSD | 15 | 2 | -0.18% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | caption | DSHUSD | 5 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R1 | caption | DSHUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |
| R2 | selected | DSHUSD | 5 | 7 | -1.81% | 0.29 | 8 | -39.47% | 0.00 | 12.5 | 39.47% |
| R2 | selected | DSHUSD | 15 | 1 | -8.00% | 0.00 | 3 | -22.13% | 0.00 | 0.0 | 22.13% |
| R2 | caption | DSHUSD | 5 | 25 | -15.29% | 0.25 | 17 | 1.39% | 1.12 | 35.3 | 9.14% |
| R2 | caption | DSHUSD | 15 | 0 | 0.00% | 0.00 | 0 | 0.00% | 0.00 | 0.0 | 0.00% |

- selected configs: OOS-positive on 11 of 44 5m/15m cells.
- caption configs: OOS-positive on 3 of 44 5m/15m cells.

### 5.5 Pooled trade aggregates (R units, no cross-symbol compounding)

| Reel | Role | Window | Trades | Sum R | Mean R | WR % | PF | Net @0.05% | Net @1% |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| R1 | caption | IS | 2169 | -74.4 | -0.03 | 53.3 | 0.81 | -3.72% | -74.42% |
| R1 | caption | OOS | 879 | -37.6 | -0.04 | 53.8 | 0.78 | -1.88% | -37.56% |
| R1 | caption | FULL | 3048 | -112.0 | -0.04 | 53.4 | 0.80 | -5.60% | -111.98% |
| R1 | is_selected | IS | 1941 | +193.9 | +0.10 | 55.1 | 1.37 | +9.70% | +193.93% |
| R1 | is_selected | OOS | 915 | -22.3 | -0.02 | 52.1 | 0.93 | -1.11% | -22.26% |
| R1 | is_selected | FULL | 2856 | +171.7 | +0.06 | 54.2 | 1.20 | +8.58% | +171.67% |
| R2 | caption | IS | 1151 | -122.9 | -0.11 | 47.4 | 0.72 | -6.15% | -122.91% |
| R2 | caption | OOS | 523 | -61.6 | -0.12 | 50.5 | 0.68 | -3.08% | -61.60% |
| R2 | caption | FULL | 1674 | -184.5 | -0.11 | 48.3 | 0.71 | -9.23% | -184.51% |
| R2 | is_selected | IS | 3130 | +355.6 | +0.11 | 56.5 | 1.42 | +17.78% | +355.63% |
| R2 | is_selected | OOS | 1432 | -81.3 | -0.06 | 52.4 | 0.85 | -4.06% | -81.26% |
| R2 | is_selected | FULL | 4562 | +274.4 | +0.06 | 55.3 | 1.20 | +13.72% | +274.37% |

## 6. What is uncertain

- **6E futures vs spot EURUSD.** The reels trade 6E futures in 2020-2026; this test uses Dukascopy spot EURUSD 2021-2025 bid data. Price is close but not identical (futures basis, session liquidity, tick value), and 6E screens use exchange volume for VWAP; spot bid OHLC has no volume, so our VWAP is equal-weight typical price. The caption's numbers therefore cannot be reproduced exactly on this data either way.
- **Reel 1 has no entry trigger in the caption.** Three triggers are coded (`reclaim`, `close_out`, `touch`). The caption config uses `close_out`; `reclaim` and `touch` are equally legitimate readings and give different trade counts (see the grids).
- **Interpretations fixed by Buffy:** anchor 02:00 CT vs 03:00 CT (both tested), band1 = k x sigma and band2 = 2k x sigma, sigma = population SD of typical price since the anchor, Reel 2's "pullback min RSI(17) >= 10" = minimum over the 10 prior bars, "VWAP and lower band1 limit targets" = 50/50 at VWAP then the opposite band1 (long upper band1, short lower band1), time stops carry no price stop (R unit 95 ticks), one position at a time for `unlimited`, daily RSI(2) on completed CT days.
- **Tick table.** Only EURUSD uses the real 6E tick (0.00005). The other ten symbol ticks are conventions (2.4) because those series have no 6E-style contract; the ATR-scaled distance variant is the cross-symbol answer to that.
- **Monte Carlo / swap / costs** follow the repo conventions (Dukascopy spread estimates, 4.20 USD/lot RT on FX and metals, 0.015%/night, no slippage beyond half the spread, R clipped +/-8). Real fills on 6E would differ.
- **Sample size.** After the strict filters several symbols have fewer than 30 OOS trades; the gate labels mark those rows as weak/failing on purpose. The EURUSD Reel 2 ROBUST corner has 38-54 OOS trades, which is still a small sample.

## 7. Verdict: is the edge real after costs?

All numbers in every grid and table are **after costs** (spread + commission on FX/metals + swap).

- **Reel 1 (DhNWnsHu33N): no edge.** The caption config on EURUSD loses in IS (-14.09%) and in the holdout (-10.27%), has 0/5 positive years, 46.8% OOS WR and 0.68 OOS PF instead of 79% and PF 5.4; only the `reclaim` trigger keeps a small OOS profit (+0.91%, 40 trades) and that is far below the claim. The IS-selected row on EURUSD is OOS-flat (-0.13%, 41 trades, FAIL_PROP_OOS); across the 11 symbols the IS-selected rows give 0 ROBUST, 2 PROMISING (DAXEUR +6.19%, BRNUSD +3.76%), 1 WEAK and 8 FAIL_PROP_OOS. Only 93 of 166,320 grid rows (0.06%) reach ROBUST (PROMISING 635), and the pooled selected trades lose -22.3R in OOS (mean -0.02R, PF 0.93).
- **Reel 2 (DhXnOW7Mz2C): the caption combo is flat, one EURUSD short corner survives.** The caption config gives 69 trades on EURUSD over 5 years (claim 120 over 6 years), WR 58.0% (claim 80.8%), PF 1.46 full / 1.03 OOS, OOS +0.06% with 19 trades, WEAK; 2/5 positive years. The IS-selected EURUSD row is however ROBUST: `short/caption/tp_opp_band/opp_band2/no_rsi7/one_per_day` — IS +20.58% (102 trades), OOS +16.26% (38 trades), OOS PF 2.04, OOS WR 65.8%, OOS DD 3.42%, 4/4 walk-forward folds, MC P12 0.04, neighbour stability 65%. The EURUSD Reel 2 grid has 35 ROBUST rows, all short or both (35 of 35; none is long-only), while the Reel 1 EURUSD grid has 26 PROMISING rows and no ROBUST. But across all 11 symbols the IS-selected Reel 2 rows give 1 ROBUST (EURUSD), 1 PROMISING (LTCUSD +2.55%, 548 OOS trades), 9 FAIL_PROP_OOS; the pooled selected Reel 2 trades lose -81.3R in OOS (mean -0.06R, PF 0.85). Most of the edge on EURUSD is in the short side with a band2 stop and the RSI(7) filter relaxed; that pocket passed the holdout checks, but it comes from a search over 142,560 rows and 38 OOS trades.
- **Bottom line:** the captions' claims (WR 79-81%, PF 4-5.4, 101/120 trades, 7/7 green years) are not reproduced on spot EURUSD with no-volume VWAP; after costs the posted rules have no portfolio-level edge on these 11 symbols. The EURUSD Reel 2 short corner (TP opposite band1, band2 stop, 19-23 tick distance, one trade per day) is the only subset worth forward-testing; treat it as a candidate, not a proven edge.

## ۸. خلاصه فارسی

**چه ساختم:** هر دو ریل هن‌گیان‌کوانت به قوانین دقیق تبدیل و روی ۱۱ نماد، ۵ سال (۲۰۲۱ تا ۲۰۲۵) بک‌تست شد. موتور مشترک: VWAP لنگرشده روی ۰۲:۰۰ یا ۰۳:۰۰ به وقت شیکاگو (CT، با ساعت تابستانی)، باندهای انحراف معیار (band1 = k ضربدر سیگما، k از ۰٫۵ تا ۲)، ورود از باند (سه تریگر: بازگشت به داخل باند، بستن یک کندل بیرون باند، لمس باند)، فیلتر فاصله از VWAP بر حسب تیک (۱۹ تا ۲۳ تیک، بیش از ۴۰ تیک، یا نصف ATR)، حد سود در VWAP / باند هم‌جهت / باند مقابل (Lower Band 1 کپشن)، استاپ تیک ثابت یا باند مقابل یا استاپ زمانی ۳۰/۶۰ دقیقه، خروج ساعت ۱۶:۰۰ CT، فیلتر RSI(7)، و برای ریل ۲ فیلترهای RSI(17)، IBS(15) و RSI(2) روزانه و سقف یک معامله در روز. در هر لحظه فقط یک معامله باز است.

- گرید ریل ۱: ۱۵٬۱۲۰ ترکیب در هر نماد، جمعاً ۱۶۶٬۳۲۰ ردیف. گرید ریل ۲: ۱۲٬۹۶۰ ترکیب در هر نماد، جمعاً ۱۴۲٬۵۶۰ ردیف. هر ردیف: سود خالص IS و OOS (ریسک ۱٪ و ۰٫۰۵٪)، PF، نرخ برد، بیشترین افت سرمایه، تعداد معامله، میانگین سود روزانه، واک‌فوروارد ۴ بخشی، مونت‌کارلو ۱۰۰۰ مسیر، پرچم‌های بیش‌برازش و چک‌های پراپ (افت روزانه ۵٪، افت کل ۱۲٪، قانون ۳۰ ثانیه).
- دادهٔ 6E فیوچرز در این ریپو نیست؛ یورو دلار ما اسپات Dukascopy است. چون داده حجم ندارد، VWAP میانگین سادهٔ قیمت تیپیکال (H+L+C)/3 از زمان لنگر است (نه VWAP حجمی 6E). تیک یورو دلار تیک واقعی 6E یعنی ۰٫۰۰۰۰۵ گرفته شد (۴۰ تیک = ۲۰ پیپ)؛ برای ۱۰ نماد دیگر جدول تیک در گزارش آمده و نسخهٔ فاصلهٔ ATR-محور هم تست شد.
- تقسیم داده: انتخاب پارامتر فقط با IS (تا ۲۰۲۴-۰۶-۳۰)، نتیجه روی هولد‌اوت (۲۰۲۴-۰۷-۰۱ تا ۲۰۲۵-۱۲-۳۰) خوانده شد.

**ادعای کپشن در برابر اعداد ما روی یورو دلار** (کانفیگ کپشن، کل ۵ سال، خالص بعد از هزینه):

| ریل | ادعای کپشن (6E، ۲۰۲۰-۲۰۲۶) | معامله ما | نرخ برد ما | PF خالص ما | OOS خالص (ریسک ۱٪) | سال مثبت ما | گیت |
|---|---|---:|---:|---:|---:|---|---|
| R1 | ۱۰۱ معامله، نرخ برد ۷۹٫۲٪، PF ۵٫۴۴ | ۶۰۹ | ۴۷.۸٪ | ۰.۷۴ | −۱۰.۲۷٪ | ۰/۵ | FAIL_PROP |
| R2 | ۱۲۰ معامله، نرخ برد ۸۰٫۸٪، PF ۶٫۶۹ گروس / ۵٫۱۹ خالص | ۶۹ | ۵۸.۰٪ | ۱.۴۶ | ۰.۰۶٪ | ۲/۵ | WEAK |

با کانفیگ انتخابی IS روی یورو دلار (فقط با دادهٔ IS انتخاب شد): ریل ۱ ← ۲.۴۰٪ در IS و −۰.۱۳٪ در OOS با ۴۱ معاملهٔ OOS، گیت FAIL_PROP_OOS؛ ریل ۲ ← ۲۰.۵۸٪ در IS و ۱۶.۲۶٪ در OOS با ۳۸ معاملهٔ OOS، گیت ROBUST. اعداد کپشن (نرخ برد ۷۹-۸۱٪ و PF حدود ۵) در داده و شرایط ما تکرار نشد.

**بهترین کانفیگ هر نماد (انتخاب فقط با IS، نتیجه روی OOS، ریسک ۱٪):**

| نماد | ریل ۱: OOS خالص | معامله OOS | گیت | ریل ۲: OOS خالص | معامله OOS | گیت |
|---|---:|---:|---|---:|---:|---|
| NDXUSD | −۰.۶۵٪ | ۶ | FAIL_PROP_OOS | −۶.۰۲٪ | ۷۹ | FAIL_PROP_OOS |
| DJIUSD | −۷.۷۷٪ | ۳۱۶ | FAIL_PROP_OOS | −۲۵.۸۱٪ | ۲۱۶ | FAIL_PROP_OOS |
| SPXUSD | −۴.۵۱٪ | ۱۵۲ | FAIL_PROP_OOS | ۱۶.۲۳٪ | ۷۰ | FAIL_PROP_OOS |
| DAXEUR | ۶.۱۹٪ | ۵۷ | PROMISING | −۲.۷۶٪ | ۶۰ | FAIL_PROP_OOS |
| EURUSD | −۰.۱۳٪ | ۴۱ | FAIL_PROP_OOS | ۱۶.۲۶٪ | ۳۸ | ROBUST |
| XAUUSD | ۰.۰۰٪ | ۰ | FAIL_PROP_OOS | −۱.۷۷٪ | ۵۰ | FAIL_PROP_OOS |
| XAGUSD | −۱۶.۰۰٪ | ۱۶۰ | FAIL_PROP_OOS | −۱۰.۹۸٪ | ۳۵ | FAIL_PROP_OOS |
| BRNUSD | ۳.۷۶٪ | ۶۱ | PROMISING | −۲۳.۹۹٪ | ۱۱۳ | FAIL_PROP_OOS |
| ETHUSD | ۰.۵۰٪ | ۱ | WEAK | ۰.۰۰٪ | ۰ | FAIL_PROP_OOS |
| LTCUSD | −۰.۸۷٪ | ۸۷ | FAIL_PROP_OOS | ۲.۵۵٪ | ۵۴۸ | PROMISING |
| DSHUSD | −۵.۰۵٪ | ۳۴ | FAIL_PROP_OOS | −۳۵.۲۸٪ | ۲۲۳ | FAIL_PROP_OOS |

در کل گرید: ریل ۱ دارای ۹۳ ردیف ROBUST و ۶۳۵ ردیف PROMISING از ۱۶۶٬۳۲۰ ردیف است؛ ریل ۲ دارای ۶۶۳ ردیف ROBUST و ۱۶۸۳ ردیف PROMISING از ۱۴۲٬۵۶۰ ردیف.

**حکم (آیا لبه بعد از هزینه‌ها واقعی است؟):** همهٔ اعداد خالص بعد از هزینه‌های اسپرد، کمیسیون و سواپ هستند. ریل ۱ لبه‌ای نشان نداد: کانفیگ کپشن در یورو دلار در IS و OOS زیان‌ده بود (۰ از ۵ سال مثبت) و کانفیگ انتخابی IS آن تقریباً صفر است؛ در ۱۱ نماد فقط ۲ نماد PROMISING شد و هیچ ROBUST. ریل ۲ با کانفیگ کپشن تقریباً صفر است، اما یک گوشهٔ فروش روی یورو دلار (حد سود باند مقابل، استاپ باند ۲ سمت ورود، فاصلهٔ ۱۹ تا ۲۳ تیک، یک معامله در روز، بدون فیلتر RSI(7)) گیت ROBUST گرفت: IS مثبت ۲۰٫۵۸٪ با ۱۰۲ معامله و OOS مثبت ۱۶٫۲۶٪ با ۳۸ معامله، واک‌فوروارد ۴ از ۴، مونت‌کارلو ۰٫۰۴. ولی این از جست‌وجو در ۱۴۲٬۵۶۰ ردیف و تنها ۳۸ معاملهٔ OOS درآمده و جمع کانفیگ‌های انتخابی ریل ۲ در OOS زیان‌ده است، پس آن را فقط کاندیدای تست آینده می‌دانم، نه لبهٔ اثبات‌شده.

**چیزهایی که مطمئن نیستیم:**
- داده 6E فیوچرز نداریم و اسپات بدون حجم است؛ پس VWAP و باند ما با اسکرین کپشن تفاوت دارد.
- کپشن ریل ۱ تریگر ورود را نمی‌گوید؛ سه خوانش کد شد و هر سه تست شد.
- تفسیرهای ثابت‌شده توسط من: باند ۱ = k ضربدر سیگما و باند ۲ = 2k ضربدر سیگما؛ «کمینه RSI(17) در پول‌بک» = کمینهٔ ۱۰ کندل قبل؛ «حد سود VWAP و Lower Band 1» = نصف در VWAP و نصف در باند مقابل؛ جدول تیک ۱۰ نماد غیر یورو یک قرارداد است.
- نمونهٔ OOS بعضی نمادها کمتر از ۳۰ معامله است و نتیجه‌شان نامطمئن است.
