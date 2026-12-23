# ORB (Opening Range Breakout) on NDXUSD / NDXUSD.X — 5-year 1-minute backtest, optimization, validation and SGB prop check

**Data note (important):** This study uses the repository's existing **Dukascopy NDXUSD 1-minute bid data** (`data/raw1m/usatechidxusd-m1-bid-2021-01-01-2025-12-31.csv`, 2021-01-01 to 2025-12-30). It is **not** SGB tick history and **not** NQ futures. Actual SGB spread history is unavailable, so the missing ask side is modelled with a **fixed configurable full spread of 1.5 index points** plus **0.25 index points slippage per fill** (no fabricated spread history). A MetaTrader 5 loader for `NDXUSD.X` is included in `python/orb/mt5_data_loader.py`; it works on a machine with MT5 and uses a configurable broker-server UTC offset, with the CSV source as fallback.

## Result in one page

- **Prop-fit selected parameters (train-only rule: ≥100 train trades and train max DD ≤ 8%, then highest train net):** opening range **15 min** from 09:30 New York, entry buffer **0.2 × OR size**, stop loss **1.0 × OR size**, take profit **5.25 × SL distance**, time exit **15:30 New York**, filter **vol_session**, mode **BOTH**.
- **Prop-fit selected — training 2021-01-01..2023-12-29:** net **+128.11%**, PF **1.500**, win rate **47.63%**, max DD **7.25%**, daily-loss breach days **0**, trades **338**, final equity **$22,811.14**.
- **Prop-fit selected — locked OOS 2024-01-02..2025-12-30:** net **+63.81%**, PF **1.268**, win rate **44.41%**, max DD **8.32%**, daily-loss breach days **0**, trades **340**, final equity **$16,380.93**.
- **SGB prop check (prop-fit selected, OOS, realised path):** 5% daily / 12% total loss rules **PASS**, target 8% **hit**, target 10% **hit**; max daily loss **1.00%**, max leverage used **7.26** against the 1:100 cap. **Sequence risk:** OOS bootstrap P(max DD ≥ 12%) **79.1%**, P(pass 12%) **20.9%**; random-order P(DD ≥ 12%) **86.9%**.
- **Raw global train optimum (highest train net, no DD cap; also the GA optimum):** 10 min range, buffer 0.2, SL 0.5, TP 6.0, 15:30 exit, filter or_size_band; train **+227.32%** (PF 1.155, max DD **32.67%**) / OOS **+93.60%** (PF 1.201, max DD **32.00%**). It makes more return but **breaches the 12% total-DD rule** in both train and OOS (OOS prop loss rules: FAIL), so it is not the prop-fit choice.
- **Default baseline (30 min range, no buffer, SL 2.0, TP 2.5, 14:30 exit, no filter; not grid-selected):** train **+14.09%** (PF 1.08, WR 53.43%, max DD 9.50%, trades 743) / OOS **+42.10%** (PF 1.32, WR 53.20%, max DD 7.53%, trades 500). OOS prop loss rules: **PASS**. This simple unoptimised default is also positive in both periods with lower drawdown, but earns much less than the selected config.
- **GA check:** population 20, elites 4, 100 generations, 1620 unique configurations tested; GA best is **identical to** the raw global train optimum and **different from** the prop-fit selected config. All 100,000 combinations were also evaluated exactly on train.
- **Overfitting check:** 50 of the top 50 train configurations by return are positive in locked OOS; among the top 50 train configurations that already satisfy train DD <= 8%, 50 are OOS-positive and 50 keep OOS max DD below 12% as well. That is encouraging for this sample, but the sets are selected on train and cover the same strong Nasdaq uptrend. The prop-fit config sits on a neighbouring plateau (several nearby TP values give similar DD and OOS returns), which is better than a single isolated spike, but it is still not out-of-sample proof of a durable edge. The anchored walk-forward aggregate is +32.44% with max DD 23.31% (2/4 positive folds), and the rolling-window aggregate is +20.83% with max DD 34.13% (2/4 positive folds). Those folds optimise raw train return and often pick high-DD configs; the risk-controlled selection matters. The unchanged default baseline (30m, no buffer, SL 2.0, TP 2.5, 14:30, no filter) is also positive in both periods (+14.09% train / +42.10% OOS, max DD 9.50% / 7.53%) and passes the prop loss rules in OOS (PASS); it was not selected from the grid, so it is useful independent evidence that the ORB effect is not only in the chosen parameters.
- **Plain verdict:** The prop-fit selected configuration (15m range, buffer 0.2, SL 1.0, TP 5.25, 15:30 exit, filter vol_session) is positive in both training and locked OOS and passes the 5% daily / 12% total loss rules on the realised path. The raw global train optimum (10m, SL 0.5, TP 6.0, filter or_size_band) makes more in train and OOS but breaches the 12% total-DD rule in both periods and is not prop-fit. Crucially, sequence risk is high: in the locked-OOS bootstrap, P(max DD >= 12%) is 79.1% and P(pass the 12% total rule) is only 20.9%; random-order permutation gives P(max DD >= 12%) = 86.9%. The realised OOS pass is therefore not robust to trade ordering. Use the prop-fit config only for a demo forward test, not a live prop account: it was selected from 100,000 alternatives, the OOS period is only two years, and the continuous 5-year account exceeds 12% DD at some point.

> All choices were made on 2021-01-01..2023-12-31 only. The 2024-01-01..2025-12-30 years were locked and used only after selection. Train and OOS are independent $10,000 accounts; the full-period continuous account is shown only for the monthly/annual heat maps.

## 1. Strategy and exact rules

1. **Opening range (OR):** measure high/low/size from **09:30 New York** for `duration` minutes (default 30; search 5, 10, 15, 30, 60). The range must have at least 60% of the expected 1-minute bars (at least 2 bars) and a positive size; otherwise the day is skipped. The opening range uses only bars inside that window.
2. **Entry trigger:** after the range end, a **BUY stop** is at `OR high + entry_buffer`; a **SELL stop** is at `OR low − entry_buffer`. `entry_buffer = buffer_frac × OR size`, with `buffer_frac` in {0.00, 0.05, 0.10, 0.20}. BUY fills at the **ask** (bid trigger + full spread + slippage); SELL fills at the **bid** (bid trigger − slippage). If both levels trade for the first time in the same 1-minute bar, the side closer to that bar's open is taken; a tie goes to SELL. In BOTH mode the first side triggered is the trade; only one trade is allowed per day.
3. **Stop and target:** entry is the fill price. `SL distance = SL_mult × OR size` (default 2.0; search 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0). `TP distance = TP_mult × SL distance` (default 2.5; search 0.50..6.00). If the stop and target are both inside the same 1-minute bar after entry, the **stop is assumed first** (conservative). Exit checks start on the bar **after** the entry bar, so the entry bar's low/high cannot create a look-ahead exit.
4. **Time exit:** default **14:30 New York**. If a bar exists at/after the time-exit minute, the trade is closed at that bar's open (long at bid, short at ask); on an early-close day or when late bars are missing, it closes at the last regular-session bar's close. Search exit times: 11:00, 12:00, 13:00, 14:30, 15:30 New York.
5. **Modes:** default **BOTH** (first breakout side). BUY-only and SELL-only are tested on the selected parameters as a sensitivity check. No pyramiding, one position at a time, maximum one completed trade per day, no overnight holding.
6. **Position size:** 1% of current equity per trade. `units = floor(risk $ / (SL distance + one slippage), lot_step)`, capped at 1:100 notional leverage, rounded down to 0.01 lot. With 1 lot = 1 index unit, units are nearly continuous. A 1% risk trade normally loses about 1% at the stop; gap slippage can make it slightly worse.

### 1a. The 100,000-combination search space

| Dimension | Values | Count |
|---|---|---|
| Opening-range configs | 5 durations × 4 buffer fractions: 5/10/15/30/60 min × 0.00/0.05/0.10/0.20 × OR size | 20 |
| Take-profit multiple | 0.50, 0.75, 1.00, 1.25, 1.50, 1.75, 2.00, 2.25, 2.50, 2.75, 3.00, 3.25, 3.50, 3.75, 4.00, 4.50, 5.00, 5.25, 5.50, 6.00 | 20 |
| Stop-loss multiple | 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0 (× OR size) | 10 |
| Time exit (New York) | 11:00, 12:00, 13:00, 14:30, 15:30 | 5 |
| Filter | none, or_size_band, trend_ema, gap_max, vol_session | 5 |
| **Total** | 20 × 20 × 10 × 5 × 5 | **100,000** |

### 1b. The five filter configurations (defined here, fixed before running)

| Filter | Exact rule | Intent |
|---|---|---|
| none | Trade every valid opening range. | Baseline. |
| or_size_band | 0.10% ≤ OR size / day opening price ≤ 1.00%. | Reject very tight and very wide opening ranges. |
| trend_ema | Use prior completed days only. BUY only if prior daily close > EMA20 of prior daily closes; SELL only if prior daily close < EMA20. In BOTH mode only the aligned side is allowed for that day. | Trade with the prior daily trend. |
| gap_max | |first regular-session price at 09:30 / prior regular-session close − 1| ≤ 0.75%. | Avoid large overnight gaps. |
| vol_session | Prior-day ATR14 / prior close between 0.50% and 2.00%; skip Monday. | Avoid very quiet/very volatile regimes and Monday. |

## 2. Data, assumptions and execution model

### 2a. Data processing and validation

- Raw file: `Dukascopy NDXUSD 1-minute bid CSV (not SGB ticks, not NQ futures)`; rows in: **2,182,769**, clean rows: **2,182,769**; duplicate timestamps removed: **0**; invalid OHLC rows removed: **0**.
- Regular session is **09:30–16:00 America/New_York** (early close 13:00). DST is handled with US Eastern rules (2nd Sunday March 07:00 UTC to 1st Sunday November 06:00 UTC). CSV timestamps are UTC; the MT5 loader uses a configurable `broker_utc_offset_min`.
- US market holidays skipped: **43** observed weekday dates; early-close days: **9**. Trading days in the clean sample: **1255** (train **753**, locked OOS **502**), first **2021-01-04**, last **2025-12-30**.
- Missing 1-minute candles inside the regular session: **212** missing out of **487,830** expected (0.043% of minutes), on **2** day(s). A day is tradeable if the opening range has at least 60% of its expected bars and a positive range size; valid OR days by duration: **{'5': 1254, '10': 1254, '15': 1254, '30': 1254, '60': 1254}** out of **1255**.
- Weekdays without a regular session (holidays or missing full days) are skipped, not forward-filled. The first trading day is 2021-01-04; 2021-01-01 is a holiday.
- Holidays and early closes are listed explicitly in `python/orb/data_validator.py`; the list is fixed and not fitted to performance.

### 2b. Instrument, cost and account assumptions

| Item | Assumption | Why / source |
|---|---|---|
| Instrument | NDXUSD.X CFD on Nasdaq-100 index | SGB MT5 symbol name; data proxy is Dukascopy NDXUSD. |
| Point / tick | 1 point = 1 index point; tick 0.1 | Configurable; SGB symbol spec unavailable. |
| Contract / lot | 1 lot = 1.0 index unit; lot step 0.01; min 0.01; max 100.0 | Configurable assumption; SGB contract size not verified. |
| Commission | $0.00 per lot round turn (0) | SGB indices commission 0 as stated in brief. |
| Swap | 0.015% of notional per calendar day | From brief; all trades are intraday, so swap is normally 0. |
| Leverage | 1:100 | SGB index leverage stated in brief; cap applied to every trade. |
| Spread | fixed full spread 1.5 index points (ask = bid + spread) | Approximation because SGB spread history is unavailable; no fabricated spread history. |
| Slippage | 0.25 index points per fill | Configurable execution buffer; applied to entry and exit. |
| Initial equity / risk | $10,000 / 1.00% per trade | Account model from brief. |
| Prop limits | 5% daily loss; 12% total loss; targets 8% and 10% | SGB prop check from brief; no time limit assumed. |
| Data source | Dukascopy NDXUSD 1m bid (UTC) | Existing repo series, not SGB ticks, not NQ futures. |

**Execution formulas (bid OHLC data):**

- BUY entry: `ask = max(bar open, buy level) + full spread + slippage`; SELL entry: `bid = min(bar open, sell level) − slippage`.
- Long exit: at bid; stop fills at `min(bar open, stop) − slippage`, target at `max(bar open, target) − slippage`, time exit at bid minus slippage. Short exit: at ask; stop fills at `max(bar open + spread, stop ask) + slippage`, target at `min(bar open + spread, target ask) − slippage`, time exit at bid + spread + slippage.
- Round-trip cost is one full spread plus 2 × slippage per unit. Commission is 0. Swap is not charged because positions close the same regular session.
- Max DD, average DD, Sharpe and Sortino use the **daily closed-trade equity curve** (one trade per day, marked at the day's exit). They do not include intra-trade mark-to-market drawdown. Daily loss is measured against that day's start-of-day equity. Max DD is static from the account peak (not a separate trailing-firm rule).

## 3. Optimization and overfitting prevention

- **Locked split:** training **2021-01-01..2023-12-31** (through the last trading day of 2023) for all optimization, filter selection and GA; locked OOS **2024-01-01..2025-12-30**. OOS was not passed to the optimizer. Train and OOS are run as independent $10,000 accounts.
- **What was actually run:** the **full 100,000-combination grid was evaluated exactly on train** (not a coarse subsample) using the Numba kernel inside `python/orb/backtester.py`. The requested **genetic algorithm** was also run on train: population **20**, elites **4**, tournament selection, uniform crossover (rate 0.8), per-gene mutation (rate 0.15), duplicate prevention (cache + forbidden set), ranking, **100 generations**; **1620 unique genomes** were evaluated by the GA. Every tested grid configuration is in `results/orb/all_tested_configs.csv`; GA log is in `ga_history.csv` and `ga_convergence.csv`.
- **Fitness:** `train net return % − 2 × max(0, 50 − trades) − 0.5 × max(0, max DD % − 25)`. The **raw global train optimum** is the highest train net with at least 50 train trades and no drawdown cap; the GA optimises the same fitness. Because the raw optimum breaches the 12% prop total-loss rule in both periods, a second **train-only prop-fit selection rule** takes the highest train net among configs with at least 100 train trades and train max DD ≤ 8% (a 4-point safety buffer under 12%). This rule uses train metrics only, but it was specified after seeing that the raw optimum fails the prop rule, so treat it as exploratory rather than a pre-registered constraint.
- **No look-ahead:** opening range uses only bars before the range end; triggers start at/after the range end; exits start on the bar after entry; EMA20/ATR14/gap features use prior completed days only; daily losses/DD use closed trades.
- **Overfitting checks:** (1) locked OOS for the selected config; (2) locked OOS for the top 50 train configs; (3) anchored walk-forward and rolling 12m-train → 6m-test folds inside 2021-2023; (4) one-at-a-time and 2D parameter stability grids; (5) 10,000-resample bootstrap Monte Carlo; (6) 10,000 random trade-order permutations; (7) cost sensitivity.

## 4. Exact parameters — prop-fit selected vs raw train best

| Parameter | Prop-fit selected (train DD ≤ 8%, ≥100 trades) | Raw global train best (no DD cap; GA best) |
|---|---|---|
| Opening range | 15 minutes from 09:30 New York | 10 minutes from 09:30 New York |
| Entry buffer | 0.2 × OR size | 0.2 × OR size |
| Stop loss | 1.0 × OR size | 0.5 × OR size |
| Take profit | 5.25 × SL distance | 6.0 × SL distance |
| Time exit | 15:30 New York | 15:30 New York |
| Filter | vol_session | or_size_band |
| Mode | BOTH | BOTH |
| Genome indices (range, tp, sl, exit, filter) | [11, 17, 1, 4, 4] | [7, 19, 0, 4, 1] |
| Spread / slippage | 1.5 / 0.25 points per fill | 1.5 / 0.25 points per fill |
| Risk / start equity | 1.00% / $10,000 | 1.00% / $10,000 |
| Train net % / PF / WR % | +128.11% / 1.500 / 47.63 | +227.32% / 1.155 / 23.85 |
| Train max DD % / trades | 7.25% / 338 | 32.67% / 717 |
| OOS net % / PF / WR % | +63.81% / 1.268 / 44.41 | +93.60% / 1.201 / 25.56 |
| OOS max DD % / trades | 8.32% / 340 | 32.00% / 493 |
| OOS SGB 5%/12% loss rules | **PASS** | **FAIL** |
| Train fitness | 128.111 | 223.484 |

**GA comparison:** GA best genome `[7, 19, 0, 4, 1]` → 10m / buffer 0.2 / SL 0.5 / TP 6.0 / 15:30 / or_size_band; train fitness 223.484; identical to raw global train optimum: **True**; identical to prop-fit selected: **False**.

## 5. Results — selected strategy, train vs locked OOS

### 5a. Main metrics (account currency; independent $10,000 accounts for train and OOS)

| Strategy / period | Net % | Net $ | Gross P | Gross L | PF | WR % | Trades | Avg win | Avg loss | Expectancy | Largest win | Largest loss | Max DD % | Avg DD % | Sharpe | Sortino | Max win streak | Max loss streak | Pos. months | Avg R:R | Avg R | Sum R | Cost share % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Prop-fit selected TRAIN 2021-2023 | +128.11 | 12,811.14 | 38,456.57 | 25,645.44 | 1.500 | 47.63 | 338 | 238.86 | -144.89 | 37.90 | 964.88 | -243.37 | 7.25 | 1.61 | 1.82 | 4.04 | 5 | 7 | 17/36 | 1.65 | 0.257 | 86.77 | 4.92 |
| Prop-fit selected OOS 2024-2025 | +63.81 | 6,380.93 | 30,196.12 | 23,815.19 | 1.268 | 44.41 | 340 | 199.97 | -126.01 | 18.77 | 852.39 | -172.78 | 8.32 | 2.72 | 1.38 | 2.89 | 6 | 7 | 15/24 | 1.59 | 0.157 | 53.38 | 4.31 |
| Prop-fit selected full 2021-2025 (continuous) | +274.00 | 27,399.55 | 107,495.37 | 80,095.82 | 1.342 | 46.02 | 678 | 344.54 | -218.84 | 40.41 | 1,947.09 | -395.28 | 13.36 | 2.27 | 1.61 | 3.48 | 6 | 7 | 32/60 | 1.57 | 0.207 | 140.15 | 4.53 |
| Raw global best TRAIN | +227.32 | 22,732.10 | 169,744.36 | 147,012.26 | 1.155 | 23.85 | 717 | 992.66 | -269.25 | 31.70 | 2,590.76 | -593.52 | 32.67 | 9.56 | 1.28 | 3.40 | 3 | 22 | 21/36 | 3.69 | 0.194 | 138.76 | 7.73 |
| Raw global best OOS (FAILS prop DD) | +93.60 | 9,360.30 | 56,025.25 | 46,664.95 | 1.201 | 25.56 | 493 | 444.64 | -127.15 | 18.99 | 1,118.76 | -235.57 | 32.00 | 10.82 | 1.11 | 2.90 | 4 | 14 | 13/24 | 3.50 | 0.160 | 78.97 | 6.86 |
| Default baseline TRAIN | +14.09 | 1,408.92 | 18,014.73 | 16,605.81 | 1.085 | 53.43 | 743 | 45.38 | -47.99 | 1.90 | 250.78 | -114.03 | 9.50 | 3.17 | 0.52 | 0.77 | 13 | 6 | 19/36 | 0.95 | 0.020 | 14.72 | 4.93 |
| Default baseline OOS | +42.10 | 4,210.07 | 17,481.00 | 13,270.93 | 1.317 | 53.20 | 500 | 65.72 | -56.71 | 8.42 | 344.71 | -146.45 | 7.53 | 2.06 | 1.74 | 2.97 | 10 | 5 | 17/24 | 1.16 | 0.073 | 36.69 | 3.56 |

The raw global best makes more return but is not prop-fit: its 12% total drawdown is breached in train and OOS. The prop-fit selected config is the primary strategy analysed in the rest of this report (charts, Monte Carlo, stability and OOS windows).

**Long/short split (prop-fit selected):** train long 181 trades, WR 48.07%, net $6,594.46; short 157 trades, WR 47.13%, net $6,216.68. OOS long 156 trades, WR 49.36%, net $3,705.92; short 184 trades, WR 40.22%, net $2,675.01.

### 5b. SGB prop-firm check

| Config / period | Max daily loss % | Days ≤ −5% | Max total DD % | 12% breached | Pass loss rules | Target 8% hit | Target 10% hit | Days to 8% | Days to 10% | Max leverage used |
|---|---|---|---|---|---|---|---|---|---|---|
| Prop-fit selected TRAIN | 1.00 | 0 | 7.25 | no | yes | yes | yes | 142 | 160 | 6.46 |
| Prop-fit selected OOS | 1.00 | 0 | 8.32 | no | yes | yes | yes | 83 | 105 | 7.26 |
| Prop-fit selected full continuous | 1.00 | 0 | 13.36 | yes | no | yes | yes | 142 | 160 | 7.26 |
| Raw global best TRAIN | 1.35 | 0 | 32.67 | yes | no | yes | yes | 4 | 41 | 13.34 |
| Raw global best OOS | 1.20 | 0 | 32.00 | yes | no | yes | yes | 6 | 6 | 16.82 |
| Default baseline TRAIN | 1.00 | 0 | 9.50 | no | yes | yes | yes | 645 | 700 | 2.70 |
| Default baseline OOS | 1.00 | 0 | 7.53 | no | yes | yes | yes | 116 | 118 | 2.97 |

Prop interpretation: the 5% daily rule is very unlikely to be hit because the strategy takes at most one trade per day at 1% risk (a normal stop loss is about 1% of equity). The binding rule is the 12% total drawdown. Targets are checked as static profit from the $10,000 start, with no time limit; if SGB applies a time limit or a trailing drawdown, the result must be re-checked.

**Continuous vs reset account:** the independent OOS account (reset to $10,000 on 2024-01-02) has max DD **8.32%** and passes the 12% rule, but the full 2021-2025 continuous account has max DD **13.36%** and therefore breaches 12% at some point over the five years. A live account's start date and prior equity path change the drawdown result.

### 5c. Annual and monthly results (full-period continuous account)

| Year | Return % | Year-end equity $ |
|---|---|---|
| 2021 | +33.61 | 13,360.71 |
| 2022 | +8.37 | 14,479.61 |
| 2023 | +57.54 | 22,811.14 |
| 2024 | +53.66 | 35,050.74 |
| 2025 | +6.70 | 37,399.55 |

Monthly detail is in `results/orb/monthly_returns.csv`; 32 positive and 14 negative months out of 60. The heat map shows the full 2021-2025 continuous account (not independent train/OOS accounts).

- Equity curve: ![orb/charts/equity_curve.png](orb/charts/equity_curve.png)
- Drawdown curve: ![orb/charts/drawdown_curve.png](orb/charts/drawdown_curve.png)
- Monthly heat map: ![orb/charts/monthly_heatmap.png](orb/charts/monthly_heatmap.png)
- Annual returns: ![orb/charts/annual_returns.png](orb/charts/annual_returns.png)

### 5d. Filter, mode and cost sensitivity

**Filter comparison on the selected non-filter parameters (train selected; OOS reported):**

| Filter | Train net % | Train PF | Train trades | Train DD % | OOS net % | OOS PF | OOS trades | OOS DD % | Selected |
|---|---|---|---|---|---|---|---|---|---|
| none | +128.57 | 1.205 | 745 | 14.42 | +62.38 | 1.176 | 499 | 14.10 | no |
| or_size_band | +170.86 | 1.263 | 680 | 10.42 | +52.70 | 1.155 | 486 | 14.99 | no |
| trend_ema | +11.36 | 1.043 | 495 | 16.36 | +35.38 | 1.182 | 334 | 13.48 | no |
| gap_max | +74.36 | 1.202 | 527 | 13.52 | +43.59 | 1.166 | 381 | 12.52 | no |
| vol_session | +128.11 | 1.500 | 338 | 7.25 | +63.81 | 1.268 | 340 | 8.32 | yes |

**Mode comparison (selected parameters):**

| Mode | Train net % | Train PF | Train trades | Train DD % | OOS net % | OOS PF | OOS trades | OOS DD % |
|---|---|---|---|---|---|---|---|---|
| BOTH | +128.11 | 1.500 | 338 | 7.25 | +63.81 | 1.268 | 340 | 8.32 |
| BUY | +39.05 | 1.292 | 231 | 7.63 | +24.26 | 1.192 | 224 | 9.26 |
| SELL | +57.32 | 1.429 | 222 | 7.97 | +36.76 | 1.248 | 236 | 9.25 |

**Cost sensitivity (selected parameters; spread is the full spread in index points):**

| Full spread pts | Slippage pts/fill | Train net % | Train PF | OOS net % | OOS PF |
|---|---|---|---|---|---|
| 1.5 | 0.25 | +128.11 | 1.500 | +63.81 | 1.268 |
| 1.5 | 0.5 | +119.52 | 1.469 | +60.69 | 1.258 |
| 3.0 | 0.25 | +110.53 | 1.442 | +58.13 | 1.248 |
| 3.0 | 0.5 | +100.35 | 1.414 | +55.06 | 1.238 |
| 5.0 | 0.25 | +82.93 | 1.350 | +45.91 | 1.199 |
| 5.0 | 0.5 | +73.66 | 1.319 | +34.76 | 1.158 |

## 6. Validation and overfitting diagnostics

### 6a. Distribution of all 100,000 train results

- Configurations with at least 50 train trades: **100,000** of 100,000; train-positive among them: **62,695**; with train max DD ≤ 25%: **88,850**; with train max DD ≤ 8% and ≥100 trades: **37,312**.
- Train net distribution for ≥50-trade configs: p05 -26.52%, median +2.77%, p95 +33.71%. Creating a high train return is not rare in 100,000 tries, which is why locked OOS and top-50 OOS are reported.
- Best train by fitness / raw net (no DD cap): 10m / buffer 0.2 / SL 0.5 / TP 6.0 / 15:30 / or_size_band, train net +227.32%, DD 32.67%, trades 717. This is the GA optimum and it fails the prop DD rule.
- Best train under the prop-risk rule (≥100 trades, train DD ≤8%): 15m / buffer 0.2 / SL 1.0 / TP 5.25 / 15:30 / vol_session, train net +128.11%, DD 7.25%, trades 338.

- Top 50 train configs by net re-evaluated on locked OOS: **50 of 50** are positive in both periods (`results/orb/top_train_vs_oos.csv`). Top 50 train configs that already satisfy the prop-risk rule (≥100 trades, train DD ≤8%): **50 of 50** OOS-positive, and **50 of 50** keep OOS max DD below 12% (`top_prop_train_vs_oos.csv`). This supports the prop-fit candidate but is still a selected set, not an independent experiment.

- Distribution charts: ![orb/charts/net_distribution.png](orb/charts/net_distribution.png), ![orb/charts/wr_distribution.png](orb/charts/wr_distribution.png), ![orb/charts/pf_distribution.png](orb/charts/pf_distribution.png)

- GA convergence: ![orb/charts/ga_convergence.png](orb/charts/ga_convergence.png)
- Train vs OOS (top 50 train configs and selected vs baseline): ![orb/charts/train_vs_oos.png](orb/charts/train_vs_oos.png)

### 6b. Walk-forward validation (anchored expanding train, inside 2021-2023 only)

Anchored folds train from 2021-01-01 to the test start and test the next 6 months; each fold reruns the GA on its train window only (population 20, elites 4, 40 generations). Aggregate chained test result: **+32.44%**, PF **1.089**, WR **21.10%**, trades **474**, max DD **23.31%**, positive folds **2/4**.

| Fold | Train window | Test window | Chosen params | Test net % | Test PF | Test WR % | Test trades | Test DD % | Default test net % |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 2021-01-01..2022-01-01 | 2022-01-01..2022-07-01 | 10m/buf 0.2/SL 0.5/TP 6.0/15:30/or_size_band | +49.01 | 1.551 | 25.93 | 108 | 19.80 | -2.96 |
| 2 | 2021-01-01..2022-07-01 | 2022-07-01..2023-01-01 | 10m/buf 0.2/SL 0.5/TP 6.0/15:30/or_size_band | -3.00 | 0.968 | 20.51 | 117 | 18.06 | +4.47 |
| 3 | 2021-01-01..2023-01-01 | 2023-01-01..2023-07-01 | 10m/buf 0.2/SL 0.5/TP 6.0/15:30/or_size_band | +5.10 | 1.055 | 17.89 | 123 | 19.29 | +3.40 |
| 4 | 2021-01-01..2023-07-01 | 2023-07-01..2024-01-01 | 15m/buf 0.05/SL 0.5/TP 6.0/15:30/or_size_band | -18.67 | 0.789 | 20.63 | 126 | 21.76 | +7.37 |

### 6c. Rolling-window validation (fixed 12-month train -> next 6 months, inside 2021-2023)

Aggregate chained test result: **+20.83%**, PF **1.061**, WR **24.33%**, trades **485**, max DD **34.13%**, positive folds **2/4**.

| Fold | Train window | Test window | Chosen params | Test net % | Test PF | Test WR % | Test trades | Test DD % | Default test net % |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 2021-01-01..2022-01-01 | 2022-01-01..2022-07-01 | 10m/buf 0.2/SL 0.5/TP 6.0/15:30/or_size_band | +49.01 | 1.551 | 25.93 | 108 | 19.80 | -2.96 |
| 2 | 2021-07-01..2022-07-01 | 2022-07-01..2023-01-01 | 10m/buf 0.2/SL 0.5/TP 5.0/15:30/none | -16.96 | 0.819 | 19.69 | 127 | 20.43 | +4.47 |
| 3 | 2022-01-01..2023-01-01 | 2023-01-01..2023-07-01 | 5m/buf 0.05/SL 0.5/TP 6.0/14:30/none | -23.21 | 0.722 | 13.71 | 124 | 32.86 | +3.40 |
| 4 | 2022-07-01..2023-07-01 | 2023-07-01..2024-01-01 | 10m/buf 0.0/SL 1.0/TP 5.5/15:30/or_size_band | +11.98 | 1.163 | 38.10 | 126 | 10.33 | +7.37 |

### 6d. Locked OOS in 6-month buckets

| Window | Dates | Trades | Net % | PF | WR % | Max DD % | Sum R | Prop loss rules pass |
|---|---|---|---|---|---|---|---|---|
| 2024-H1 | 2024-01-02..2024-06-28 | 102 | +7.55 | 1.129 | 41.18 | 8.28 | 8.40 | yes |
| 2024-H2 | 2024-07-01..2024-12-31 | 86 | +45.93 | 1.842 | 47.67 | 6.68 | 37.14 | yes |
| 2025-H1 | 2025-01-02..2025-06-30 | 53 | +0.16 | 1.004 | 45.28 | 10.73 | 0.52 | yes |
| 2025-H2 | 2025-07-01..2025-12-30 | 99 | +10.17 | 1.127 | 44.44 | 12.06 | 7.31 | no |

- Rolling/walk-forward chart: ![orb/charts/rolling_validation.png](orb/charts/rolling_validation.png)

### 6e. Parameter stability around the selected configuration

| Dimension | Selected | Best on train | Best train net % | Best on OOS | Best OOS net % | Train-positive variants | Variants | OOS-positive variants |
|---|---|---|---|---|---|---|---|---|
| range | 15m_buf0.20 | 10m_buf0.20 | +135.86 | 30m_buf0.00 | +89.04 | 20 | 20 | 20 |
| tp | 5.25 | 5.25 | +128.11 | 2.75 | +76.88 | 20 | 20 | 20 |
| sl | 1.0 | 0.5 | +135.03 | 0.5 | +76.91 | 10 | 10 | 10 |
| exit | 15:30 | 15:30 | +128.11 | 14:30 | +70.34 | 5 | 5 | 5 |
| filter | vol_session | or_size_band | +170.86 | vol_session | +63.81 | 5 | 5 | 5 |

One-at-a-time grids show how local the optimum is. A parameter that flips sign when a single neighbouring value changes is not a stable edge. Full grids are in `stability_1d.csv`, `stability_sl_tp.csv`, `stability_range.csv`, `stability_exit_filter.csv`; the 2D heat maps are below. OOS columns in these tables are diagnostic only and were not used to select the parameters.

- Parameter heat maps: ![orb/charts/parameter_heatmaps.png](orb/charts/parameter_heatmaps.png)

### 6f. Monte Carlo (10,000 bootstrap resamples) and randomized trade sequence (10,000 permutations)

| Period | Trades | Sims | Boot net med % | Boot net p05 | Boot net p95 | P(net>0) | P(net≥8%) | P(net≥10%) | Boot DD med % | Boot DD p95 | P(DD≥12%) | P(pass 12%) | P(pass+8%) | P(pass+10%) | Perm DD p95 | Perm P(DD≥12%) | Perm daily loss p95 | Perm P(daily≥5%) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| train | 338 | 10000 | +126.75 | +55.10 | +203.00 | 0.998 | 0.996 | 0.995 | 13.81 | 27.05 | 0.643 | 0.357 | 0.357 | 0.357 | 21.58 | 0.601 | 2.63 | 0.000 |
| oos | 340 | 10000 | +63.56 | +4.41 | +124.30 | 0.962 | 0.937 | 0.930 | 16.51 | 33.93 | 0.791 | 0.209 | 0.209 | 0.209 | 25.99 | 0.869 | 2.00 | 0.000 |

Bootstrap resamples realised dollar P&Ls with replacement and compounds from $10,000; the randomized sequence shuffles the same trades. Both keep one trade per day, matching the strategy. These are sample-based uncertainty bands, not a guarantee of future correlation or regime stability.

- Monte Carlo chart: ![orb/charts/monte_carlo.png](orb/charts/monte_carlo.png)

## 7. Honest verdict for SGB prop use

The prop-fit selected configuration (15m range, buffer 0.2, SL 1.0, TP 5.25, 15:30 exit, filter vol_session) is positive in both training and locked OOS and passes the 5% daily / 12% total loss rules on the realised path. The raw global train optimum (10m, SL 0.5, TP 6.0, filter or_size_band) makes more in train and OOS but breaches the 12% total-DD rule in both periods and is not prop-fit. Crucially, sequence risk is high: in the locked-OOS bootstrap, P(max DD >= 12%) is 79.1% and P(pass the 12% total rule) is only 20.9%; random-order permutation gives P(max DD >= 12%) = 86.9%. The realised OOS pass is therefore not robust to trade ordering. Use the prop-fit config only for a demo forward test, not a live prop account: it was selected from 100,000 alternatives, the OOS period is only two years, and the continuous 5-year account exceeds 12% DD at some point.

50 of the top 50 train configurations by return are positive in locked OOS; among the top 50 train configurations that already satisfy train DD <= 8%, 50 are OOS-positive and 50 keep OOS max DD below 12% as well. That is encouraging for this sample, but the sets are selected on train and cover the same strong Nasdaq uptrend. The prop-fit config sits on a neighbouring plateau (several nearby TP values give similar DD and OOS returns), which is better than a single isolated spike, but it is still not out-of-sample proof of a durable edge. The anchored walk-forward aggregate is +32.44% with max DD 23.31% (2/4 positive folds), and the rolling-window aggregate is +20.83% with max DD 34.13% (2/4 positive folds). Those folds optimise raw train return and often pick high-DD configs; the risk-controlled selection matters. The unchanged default baseline (30m, no buffer, SL 2.0, TP 2.5, 14:30, no filter) is also positive in both periods (+14.09% train / +42.10% OOS, max DD 9.50% / 7.53%) and passes the prop loss rules in OOS (PASS); it was not selected from the grid, so it is useful independent evidence that the ORB effect is not only in the chosen parameters.

**What would change the verdict:**

1. Real SGB `NDXUSD.X` tick/spread history and exact contract specs (contract size, tick size, min lot, swap, server offset/timezone) instead of the Dukascopy bid proxy and fixed 1.5-point spread.
2. A longer independent OOS or forward demo period (the locked OOS is only two years and overlaps a strong Nasdaq uptrend).
3. SGB prop rule details: whether the 12% total limit is static or trailing, whether there is a minimum trading days/time limit, news-trading restrictions, and weekend/overnight rules.
4. A live/demo test with actual fills, especially around 09:30-10:00 New York and economic releases; the entry is a stop order and slippage may be larger than 0.25 index points.

Do not treat the selected configuration as a proven live edge. It is a reproducible research candidate. If it is forward-tested, use the smallest size on demo first and compare realised spread/slippage with the assumptions above.

## 8. Files, modules and reproduction

**Modules under `python/orb/`:**

| Module | Purpose |
|---|---|
| `mt5_data_loader.py` | MT5 loader for NDXUSD.X (works with MetaTrader5 installed), CSV import fallback, configurable BrokerSpec (point/tick/contract/lot/spread/slippage/swap/leverage). |
| `data_validator.py` | OHLC validation, duplicates/invalid removal, UTC->New_York DST conversion, broker offset, holidays, early closes, missing-candle checks, opening ranges, causal daily EMA/ATR. |
| `orb_strategy.py` | ORB rules, 100,000 search-space dimensions, 5 filter definitions, parameter dataclass. |
| `execution_engine.py` | Readable bid/ask entry/exit, spread/slippage, risk sizing, swap and P&L formulas. |
| `backtester.py` | Numba trigger precomputation, day loop, stop-first, time exit, 1% risk sizing, batch evaluation. |
| `genetic_optimizer.py` | GA with population 20, elites 4, tournament selection, crossover, mutation, duplicate prevention, ranking, CSV history. |
| `performance_metrics.py` | Full metric list, daily/monthly/annual returns, SGB prop check, bootstrap Monte Carlo, randomized sequence. |
| `validation.py` | Anchored walk-forward, rolling-window folds, 1D/2D parameter stability, filter/mode/cost sensitivity, top train vs OOS, OOS buckets. |
| `visualization.py` | Equity, drawdown, monthly heat map, annual bars, WR/PF/net distributions, parameter heat maps, GA convergence, train-vs-OOS, Monte Carlo, rolling validation. |
| `report_generator.py` | Builds this report from the result files. |
| `main.py` | End-to-end runner and CLI. |

**Reproduce:**

```bash
# from the repository root; needs numpy, numba, matplotlib
python3 -m python.orb.main all --source csv
# on a machine with MetaTrader 5 (set the broker server UTC offset, e.g. 180 for GMT+3):
python3 -m python.orb.main all --source mt5 --mt5-symbol NDXUSD.X --broker-offset-min 180
# optional CSV import fallback:
python3 -m python.orb.main all --source csv --csv /path/to/NDXUSD_X_M1.csv
```

**Key exported files in `results/orb/`:** `all_tested_configs.csv` (all 100,000 exact train results), `ga_history.csv`, `ga_convergence.csv`, `best_params.json`, `metrics_comparison.csv`, `metrics_train.json`, `metrics_oos.json`, `metrics_global_best_train.json`, `metrics_global_best_oos.json`, `trades_train.csv`, `trades_oos.csv`, `trades_full.csv`, `trades_global_best_train.csv`, `trades_global_best_oos.csv`, `monthly_returns.csv`, `annual_returns.csv`, `daily_equity_train.csv`, `daily_equity_oos.csv`, `filter_comparison.csv`, `mode_comparison.csv`, `cost_sensitivity.csv`, `walkforward_folds.csv`, `rolling_folds.csv`, `oos_rolling_windows.csv`, `stability_*.csv`, `top_train_vs_oos.csv`, `top_prop_train_vs_oos.csv`, `top_prop_train_configs.csv`, `monte_carlo_summary.csv`, `monte_carlo_distributions.csv`, `data_summary.json`, `run_manifest.json`, and charts in `results/orb/charts/`.

**What was actually run (manifest):** 100,000 exact train grid backtests, 1620 unique GA genomes over 100 generations (population 20, elites 4), 4 anchored walk-forward folds and 4 rolling folds with 40-generation GA per fold, 305 parameter-stability variants, 10,000 Monte Carlo resamples per period, 10,000 trade-order permutations per period. No coarse shortcut was needed because all 100,000 train combinations ran in seconds.

## 9. خلاصه فارسی (Persian summary)

**داده و محدودیت مهم:** این تحقیق روی داده‌ی یک‌دقیقه‌ای **Dukascopy NDXUSD** (فایل موجود در ریپو، بازه ۲۰۲۱-۰۱-۰۱ تا ۲۰۲۵-۱۲-۳۰) انجام شده است؛ داده‌ی تیک بروکر SGB و فیوچرز NQ در دسترس نبود و استفاده نشده است. اسپرد واقعی SGB در دسترس نیست، بنابراین اسپرد ثابت و قابل‌تنظیم **۱٫۵ واحد شاخص (کل اسپرد)** به‌علاوه **۰٫۲۵ واحد لغزش در هر سمت** مدل شده است. ماژول اتصال به MT5 برای نماد `NDXUSD.X` در کد هست و روی ماشین دارای MT5 با تنظیم اختلاف ساعت سرور کار می‌کند.

**پارامترهای منتخب سازگار با پراپ (انتخاب فقط روی داده‌ی آموزشی، با شرط حداقل ۱۰۰ معامله و حداکثر افت آموزشی ۸٪):** رنج افتتاحیه **15 دقیقه** از ۰۹:۳۰ نیویورک، بافر ورود **0.2 برابر اندازه رنج**، حد ضرر **1.0 برابر اندازه رنج**، حد سود **5.25 برابر فاصله حد ضرر**، خروج زمانی **15:30 نیویورک**، فیلتر **vol_session** و حالت **BOTH**.

- **آموزش (۲۰۲۱ تا ۲۰۲۳):** سود خالص **+128.11%**، ضریب سود (PF) **1.500**، نرخ برد **47.63٪**، بیشترین افت سرمایه **7.25٪**، تعداد معاملات **338**، سرمایه نهایی **$22,811.14**.
- **خارج از نمونه (۲۰۲۴ تا ۲۰۲۵، قفل‌شده):** سود خالص **+63.81%**، ضریب سود **1.268**، نرخ برد **44.41٪**، بیشترین افت سرمایه **8.32٪**، تعداد معاملات **340**، سرمایه نهایی **$16,380.93**.
- **شرایط پراپ SGB (۵٪ روزانه، ۱۲٪ کل، هدف ۸٪/۱۰٪):** در مسیر واقعی خارج از نمونه، قوانین ضرر **پاس** شد؛ حداکثر ضرر روزانه **1.00٪**، روزهای نقض ۵٪: **0**، حداکثر افت کل **8.32٪**، هدف ۸٪ **زده شد** و هدف ۱۰٪ **زده شد**. حداکثر اهرم استفاده‌شده **7.26** در برابر سقف ۱:۱۰۰. **ریسک ترتیب معاملات:** در بوت‌استرپ خارج از نمونه، احتمال افت ≥۱۲٪ برابر **79.1٪** و احتمال پاس‌کردن قانون ۱۲٪ فقط **20.9٪** است؛ در ترتیب تصادفی معاملات این احتمال **86.9٪** است.
- **بهترین خام آموزشی (بدون سقف افت):** 10 دقیقه، بافر 0.2، حد ضرر 0.5، حد سود 6.0، خروج 15:30، فیلتر or_size_band؛ آموزش **+227.32%** با افت **32.67٪** و خارج از نمونه **+93.60%** با افت **32.00٪**. سود بیشتری دارد ولی قانون افت ۱۲٪ را در هر دو دوره نقض می‌کند و برای پراپ مناسب نیست.
- **پارامتر پیش‌فرض اولیه (بدون بهینه‌سازی، ۳۰ دقیقه، بدون بافر، SL 2.0، TP 2.5، خروج 14:30، بدون فیلتر):** آموزش **+14.09%** با افت **9.50٪** و خارج از نمونه **+42.10%** با افت **7.53٪**؛ قوانین ضرر پراپ در خارج از نمونه **پاس**. این پارامتر ساده و انتخاب‌نشده هم مثبت است، اما بازده آن بسیار کمتر از پارامتر منتخب است.
- **بهینه‌سازی:** هر **۱۰۰٬۰۰۰** ترکیب به‌صورت کامل و دقیق روی داده‌ی آموزشی تست شد (۲۰ ترکیب رنج × ۲۰ حد سود × ۱۰ حد ضرر × ۵ زمان خروج × ۵ فیلتر). الگوریتم ژنتیک هم با جمعیت ۲۰، ۴ نخبه، ۱۰۰ نسل و جلوگیری از تکرار اجرا شد و **1620** کروموزوم یکتا را آزمود؛ نتیجه‌ی GA **همان بهینه‌ی خام دقیق** بود.
- **بررسی بیش‌برازش:** از ۵۰ بهترین ترکیب آموزشی از نظر بازدهی، **50 ترکیب** در دوره‌ی خارج از نمونه هم مثبت بودند. از ۵۰ ترکیب برتر که شرط افت آموزشی ≤۸٪ را دارند، **50 ترکیب** خارج از نمونه مثبت و **50 ترکیب** افت خارج از نمونه کمتر از ۱۲٪ داشتند. واک‌فوروارد و پنجره‌ی غلتان (فقط داخل ۲۰۲۱ تا ۲۰۲۳) و مونت‌کارلو ۱۰٬۰۰۰ نمونه‌ای هم انجام شد؛ واک‌فوروارد لنگرانداخته **+32.44%** با افت **23.31٪** و پنجره‌ی غلتان **+20.83%** با افت **34.13٪**، که نشان می‌دهد بهینه‌سازی بازدهی خام ناپایدار است. جزئیات در جدول‌های بالا و فایل‌های CSV آمده است.

**نتیجه‌ی صریح:** استراتژی منتخب سازگار با پراپ در دوره‌ی آموزشی و خارج از نمونه مثبت است و در مسیر واقعی قوانین ضرر پراپ را رد نمی‌کند، اما هنوز یک «لبه‌ی اثبات‌شده» نیست. این پارامترها از بین ۱۰۰ هزار حالت انتخاب شده‌اند، شرط افت ۸٪ بعد از دیدن رد شدن بهینه‌ی خام در پراپ اضافه شده (ولی فقط از داده‌ی آموزشی استفاده می‌کند)، دوره‌ی خارج از نمونه فقط دو سال است، و مهم‌تر از همه اینکه در بوت‌استرپ احتمال افت ≥۱۲٪ حدود ۷۹٪ و احتمال پاس‌کردن قانون ۱۲٪ فقط حدود ۲۱٪ است. همچنین حساب پیوسته‌ی پنج‌ساله افت ۱۳٫۳۶٪ دارد. پیشنهاد: فقط تست رو به جلو روی حساب دمو با حجم کم؛ ورود به حساب پراپ واقعی توصیه نمی‌شود تا داده‌ی واقعی SGB و نتیجه‌ی فوروارد تأیید شود.

**چیزهایی که از آریان نیاز است:** مشخصات دقیق قرارداد `NDXUSD.X` در SGB (اندازه قرارداد، تیک، حداقل و حداکثر حجم، مبلغ کمیسیون، نرخ سواپ)، تاریخچه‌ی اسپرد یا تیک واقعی SGB، ساعت سرور MT5 و نحوه‌ی تبدیل به وقت نیویورک، و جزئیات کامل قوانین پراپ (اینکه حد ضرر ۱۲٪ ثابت است یا شناور، محدودیت زمانی یا حداقل روز معاملاتی، قوانین خبر و نگهداری پوزیشن در آخر هفته).

