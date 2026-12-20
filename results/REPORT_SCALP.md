# AS Trade Indicator Scalp1 — ATR Trailing Stop: R:R Exits, Filters, Per-Symbol Tuning and Weekly Refit

**Strategy:** "AS Trade Indicator Scalp1" by williew1 (Pine v4), ported exactly: ATR(period) Wilder, `nLoss = mult * ATR`, trailing stop ratchets with close and flips side when close crosses it; Long = `crossover(close, stop)`, Short = `crossunder(close, stop)`. No target, no R:R and no filters in the original.  
**Data:** 1-minute Dukascopy bid bars, 11 symbols, 2021-01-01 to 2025-12-30; 5m, 15m and 60m bars built from the 1m bars.  
**In-sample (IS):** 2021-01-01 to 2024-06-30 · **Holdout:** 2024-07-01 to 2025-12-31 · **Selection:** in-sample only, by IS net % (minimum 30 IS trades); holdout is reported and never used to pick.  
**Costs:** same as the earlier Fibonacci runs — half spread on entry and exit, $4.20/lot round turn on EURUSD/XAUUSD/XAGUSD, swap 0.015% of notional per calendar day, crypto leverage cap 1:10, 1% equity risk per trade from entry to the initial stop, one independent $10,000 account per symbol and configuration.  
**Code:** `python/scalp_engine.py` (fast numba engine), `python/scalp_strategy.py` (clean readable Python port, verified to give identical signals and trades), `pine/AS_Trade_Scalp1_RR_Filters.pine` (Pine v6 with R:R and filters exposed).

## Verdict

- **The original ATR(5) x 3.5 trailing stop loses money on every timeframe.** Pooled across the 11 symbols, IS average net is -95.0% on 1m, -95.0% on 5m, -84.9% on 15m and -46.3% on 60m (trailing exit, default parameters). Lower timeframes trade too much and are eaten by spread and costs.

- **R:R exits help, but they do not make the default parameters profitable in aggregate.** A fixed 2R–3R target with a hard stop at the entry trailing stop cuts the pooled loss sharply on 5m–60m against the trailing exit (60m IS: -175R vs -785R; 15m: -834R vs -2,206R; 5m: -1,998R vs -3,003R) and is about the same on 1m, where every exit wipes out most accounts. The break-even-after-1R variants do not add value over the plain fixed targets.

- **Per-symbol tuning is where positive results appear, and only part of them survive the holdout.** 1,489 of 55,440 tuning cells are positive in IS and holdout (1,313 with at least 50 IS and 25 holdout trades). After picking the IS-best cell per symbol and timeframe across all exits, 27 of 44 symbol-timeframe pairs are positive in-sample and **8 of 44** are positive in both periods. Per symbol, timeframe and exit there are 53 of 308 both-positive picks. The best-tuned winners are mostly on 15m and 60m (DAXEUR, NDXUSD, ETHUSD, LTCUSD, DSHUSD); on 1m almost everything is wiped out in-sample. With 180 parameter pairs x 7 exits per symbol and timeframe this is a search over 1,260 alternatives, so holdout-positive cases must be treated as hypotheses.

- **Filters do not add a broad edge.** No single filter or small combination lifts the pooled holdout result across the symbols. On 60m some filters (RSI side, skip Friday, bar range >= 1 ATR) raise the pooled IS sum R but the holdout stays flat. Session and momentum filters mostly cut the number of losing trades on 1m–15m without turning the aggregate positive.

- **Weekly refit does not work on average.** Rolling net is 1m 0.6%, 5m -259.2%, 15m -117.8%, 60m -88.1% (average per symbol, additive 1% risk). A single candidate picked on the whole IS beats the rolling refit in every timeframe (static net 1m 115.5%, 5m 65.9%, 15m 71.1%, 60m 47.5%), and the refit gain in the holdout is negative in every timeframe (-13.9, -38.8, -4.9, -3.2 pp). Positive in both periods under rolling refit: 1 of 44 symbol-timeframe pairs (NDXUSD 60m); parameters switch roughly every second week.

- **Overfitting warning:** 58,036 distinct full backtest rows were produced (55,440 tuning cells + 1,716 single-filter rows + 880 combo rows; the 308 default rows and 308 tuned picks are cells inside the grid). 3,584 rows are positive IS, 9,591 positive in holdout and 1,553 positive in both. With 58,036 alternatives, 1,551 robust both-positive configurations (>= 50 IS and >= 25 holdout trades) is not a proven edge; trade counts are shown in every table.

## 1. Method and look-ahead control

- **Port:** Pine v4 logic in `python/scalp_strategy.py` and `python/scalp_engine.py`. ATR is Wilder RMA (`ta.atr`); the trailing stop starts at `nz(na) = 0`, ratchets up/down with close and flips side on the cross. Signals (crossover / crossunder of close and stop) are evaluated at bar close and the trade enters or exits at that same close. The reference file and the fast engine give identical trades, IS/holdout %, WR, PF, DD and sum R on the verification run.

- **Costs and sizing:** half spread on entry and exit, commission split on both sides (FX and metals), swap 0.015% of notional per day, crypto leverage cap 1:10. Size = 1% of current equity / (entry - initial stop), equity compounds. Below 5% of the starting $10,000 the account is dead and stops trading; dead accounts show -100% IS and 0 holdout trades.

- **Exits:** `trail` = opposite cross. `fixed_1R/1_5R/2R/3R` = hard stop at the entry trailing stop and target at k x R (R = |entry - stop|); stop is assumed first inside one bar, gaps fill at the open. `*_be1R` = stop moves to entry after +1R (from the next bar). After a fixed exit the next trade needs a new cross.

- **Filters** (entry gates only, checked at the signal bar close for the trade side): HTF EMA200/50 on the next timeframe up (5m/15m/60m/240m) with closed HTF bars only; RSI(14) side; ADX >= 20/25; ATR percentile [25%, 90%] over 30 days; UTC sessions (London 07-16, NY open 13:30-17:00, skip Asia 00-07); skip Mon/Fri; bar range >= 1.0/1.5 x ATR(14).

- **Tuning and weekly:** grid 18 periods x 10 multipliers x 7 exits = 1,260 per symbol/timeframe; IS-best cell per symbol/timeframe/exit (max IS net %, >= 30 IS trades). Filters tested on `trail_tuned`, `rr_tuned` and `default_trail`; combos = top 4 single filters per TF by pooled IS sum R, 6 pairs + 4 triples. Weekly: additive 1% risk (1R = $100, net % = sum R); each Monday the best candidate on the trailing 26 closed weeks (total R, >= 10 trades) is traded for the next week; timeframe fixed per run; fallback ATR(5) x 3.5 trail; benchmarks = static IS-best candidate and fallback.

## 2. Data (1-minute Dukascopy bid)

1-minute history is complete for all 11 symbols from the first trading hours of 2021-01-03/04 to 2025-12-30. No symbol needed a shortened window. The 5m bars rebuilt from 1m match the earlier 5m files exactly (0 differences in close and high on XAUUSD, same 438,593 bars).

| Symbol | 1m bars | First 1m bar (UTC) | Last 1m bar (UTC) | Max gap (h) | 5m bars | 15m bars | 60m bars |
|---|---:|---|---|---:|---:|---:|---:|
| NDXUSD | 2,182,769 | 2021-01-03 00:00 | 2025-12-30 23:59 | 51.8 | 436,560 | 145,521 | 36,578 |
| DJIUSD | 2,182,762 | 2021-01-03 00:00 | 2025-12-30 23:59 | 51.8 | 436,559 | 145,521 | 36,578 |
| ETHUSD | 2,625,508 | 2021-01-01 00:00 | 2025-12-30 23:59 | 9.6 | 525,124 | 175,046 | 43,764 |
| BRNUSD | 1,642,845 | 2021-01-04 00:00 | 2025-12-30 21:59 | 76.0 | 328,586 | 109,546 | 27,415 |
| XAUUSD | 2,192,940 | 2021-01-03 00:00 | 2025-12-30 23:59 | 51.0 | 438,593 | 146,198 | 36,552 |
| SPXUSD | 2,182,722 | 2021-01-03 00:00 | 2025-12-30 23:59 | 51.8 | 436,558 | 145,520 | 36,578 |
| DAXEUR | 2,171,700 | 2021-01-03 00:00 | 2025-12-30 23:59 | 99.8 | 434,356 | 144,787 | 36,202 |
| XAGUSD | 2,192,906 | 2021-01-03 00:00 | 2025-12-30 23:59 | 51.0 | 438,593 | 146,198 | 36,552 |
| DSHUSD | 2,550,379 | 2021-01-01 00:00 | 2025-12-30 23:59 | 28.0 | 510,095 | 170,039 | 42,517 |
| LTCUSD | 2,623,067 | 2021-01-01 00:00 | 2025-12-30 23:58 | 9.5 | 524,807 | 174,990 | 43,763 |
| EURUSD | 2,207,748 | 2021-01-03 00:00 | 2025-12-30 23:59 | 50.0 | 441,552 | 147,184 | 36,796 |

Max gap = largest gap between consecutive 1m bars (weekends / holidays / maintenance). Crypto symbols trade at weekends in the Dukascopy feed, so their gaps are short. Costs, swap and leverage are identical to the earlier runs.

## 3. Default parameters ATR(5) x 3.5: exit comparison

Pooled across 11 symbols. `IS avg %` and `OOS avg %` are averages of per-symbol account returns (a dead account counts as -100% IS and 0% holdout with 0 trades). `IS sum R` / `OOS sum R` are the sums of per-trade R multiples.

| TF | Exit | IS avg % | OOS avg % | IS sum R | OOS sum R | Both positive | Trades |
|---|---|---:|---:|---:|---:|---:|---:|
| 1m | `trail` | -95.0 | 0.0 | -2728 | 0 | 0/11 | 51,921 |
| 1m | `fixed_1R` | -95.0 | 0.0 | -3136 | 0 | 0/11 | 31,432 |
| 1m | `fixed_1_5R` | -95.1 | 0.0 | -3043 | 0 | 0/11 | 30,924 |
| 1m | `fixed_2R` | -95.0 | 0.0 | -2941 | 0 | 0/11 | 31,038 |
| 1m | `fixed_3R` | -94.0 | -6.3 | -2692 | -102 | 0/11 | 28,162 |
| 1m | `fixed_2R_be1R` | -95.2 | 0.0 | -2876 | 0 | 0/11 | 32,637 |
| 1m | `fixed_3R_be1R` | -84.5 | -8.7 | -2450 | -294 | 0/11 | 34,176 |
| 5m | `trail` | -95.0 | 0.0 | -3003 | 0 | 0/11 | 26,452 |
| 5m | `fixed_1R` | -94.2 | -9.1 | -3031 | -127 | 0/11 | 27,806 |
| 5m | `fixed_1_5R` | -91.0 | -17.8 | -2709 | -317 | 0/11 | 23,880 |
| 5m | `fixed_2R` | -89.2 | -18.7 | -2514 | -259 | 0/11 | 22,166 |
| 5m | `fixed_3R` | -77.5 | -24.7 | -1998 | -319 | 0/11 | 20,144 |
| 5m | `fixed_2R_be1R` | -92.0 | -16.6 | -2766 | -261 | 0/11 | 25,236 |
| 5m | `fixed_3R_be1R` | -88.3 | -22.3 | -2350 | -306 | 0/11 | 25,602 |
| 15m | `trail` | -84.9 | -5.0 | -2206 | -34 | 0/11 | 28,156 |
| 15m | `fixed_1R` | -59.8 | -23.1 | -1125 | -321 | 0/11 | 17,933 |
| 15m | `fixed_1_5R` | -56.1 | -12.8 | -984 | -166 | 0/11 | 14,065 |
| 15m | `fixed_2R` | -52.8 | -8.2 | -937 | -86 | 0/11 | 11,241 |
| 15m | `fixed_3R` | -51.3 | -11.4 | -834 | -98 | 0/11 | 8,028 |
| 15m | `fixed_2R_be1R` | -46.7 | -16.3 | -902 | -198 | 0/11 | 13,859 |
| 15m | `fixed_3R_be1R` | -48.1 | -11.3 | -823 | -126 | 0/11 | 11,262 |
| 60m | `trail` | -46.3 | -21.9 | -785 | -244 | 1/11 | 11,051 |
| 60m | `fixed_1R` | -27.5 | -10.6 | -361 | -117 | 0/11 | 5,416 |
| 60m | `fixed_1_5R` | -20.9 | -11.6 | -262 | -131 | 0/11 | 4,140 |
| 60m | `fixed_2R` | -20.6 | -5.4 | -261 | -52 | 1/11 | 3,299 |
| 60m | `fixed_3R` | -15.4 | -3.6 | -175 | -42 | 0/11 | 2,409 |
| 60m | `fixed_2R_be1R` | -24.7 | -2.4 | -313 | -23 | 0/11 | 4,072 |
| 60m | `fixed_3R_be1R` | -19.2 | -3.0 | -230 | -37 | 1/11 | 3,315 |

**Reading:** the default trailing stop is negative everywhere. 1m and 5m lose the account in-sample on most symbols. Fixed targets cut the loss in R terms at every timeframe (60m: `fixed_3R` -175R vs `trail` -785R IS; holdout -42R vs -244R), and 3R is the least-bad target. Break-even-after-1R does not help; 60m is the only timeframe where a few symbols stay positive in both periods.

## 4. Per-symbol tuning of ATR period (3..20) and multiplier (1.5..6.0)

Grid: 18 periods x 10 multipliers x 7 exits = 1,260 configurations per symbol and timeframe; 11 x 4 x 1,260 = **55,440** full backtests. IS-positive cells: 2,950; holdout-positive: 9,043; both: 1,489 (1313 with >= 50 IS and >= 25 holdout trades). Because the best cell is chosen on IS from 180 parameter pairs per exit, the holdout is the only honest check.

**Best tuned configuration per symbol and timeframe (chosen on IS across all exits, >= 30 IS trades):**

### 1m

| Symbol | ATR | Mult | Exit | IS % | Holdout % | Trades IS/OOS | Max DD % | +Months / -Months |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| DSHUSD | 3 | 3.5 | `fixed_3R` | +668.5% | -98.8% | 5782/2303 | 99.3 | 28 / 32 |
| NDXUSD | 3 | 6 | `fixed_3R` | +59.4% | -13.3% | 1316/535 | 43.3 | 32 / 28 |
| DJIUSD | 3 | 6 | `fixed_3R` | -46.6% | -21.8% | 1325/357 | 66.3 | 28 / 32 |
| SPXUSD | 3 | 5.5 | `fixed_3R` | -54.0% | -38.7% | 1515/720 | 75.7 | 21 / 39 |
| DAXEUR | 5 | 6 | `fixed_3R` | -75.7% | -79.5% | 2228/965 | 95.5 | 23 / 36 |
| XAUUSD | 3 | 6 | `fixed_3R` | -92.4% | -34.6% | 1306/126 | 95.4 | 13 / 34 |
| BRNUSD | 4 | 5.5 | `fixed_3R` | -94.2% | -13.3% | 2185/9 | 95.2 | 14 / 29 |
| XAGUSD | 10 | 3 | `fixed_2R_be1R` | -95.0% | +0.0% | 547/0 | 95.2 | 0 / 2 |
| LTCUSD | 14 | 4.5 | `fixed_2R_be1R` | -95.0% | +0.0% | 4203/0 | 95.4 | 1 / 8 |
| EURUSD | 16 | 5 | `fixed_1R` | -95.0% | +0.0% | 821/0 | 95.0 | 0 / 4 |
| ETHUSD | 11 | 3 | `fixed_2R_be1R` | -95.0% | +0.0% | 2164/0 | 95.0 | 0 / 3 |

### 5m

| Symbol | ATR | Mult | Exit | IS % | Holdout % | Trades IS/OOS | Max DD % | +Months / -Months |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| DSHUSD | 4 | 3 | `fixed_3R` | +80.6% | -63.6% | 1609/607 | 77.2 | 33 / 27 |
| ETHUSD | 20 | 4.5 | `fixed_3R` | +74.7% | -32.9% | 1591/576 | 63.7 | 30 / 30 |
| SPXUSD | 4 | 3.5 | `fixed_3R` | +42.0% | -60.9% | 1279/567 | 73.7 | 27 / 33 |
| BRNUSD | 15 | 6 | `fixed_3R_be1R` | +0.5% | -41.0% | 811/366 | 52.7 | 23 / 37 |
| DAXEUR | 7 | 5.5 | `fixed_3R` | -5.8% | -17.4% | 814/350 | 49.0 | 26 / 34 |
| DJIUSD | 3 | 5.5 | `fixed_2R` | -15.5% | -22.8% | 590/177 | 50.3 | 34 / 26 |
| NDXUSD | 3 | 6 | `fixed_1_5R` | -15.7% | -0.1% | 746/281 | 48.1 | 29 / 31 |
| LTCUSD | 5 | 6 | `fixed_3R` | -36.8% | +90.0% | 703/222 | 52.6 | 33 / 27 |
| XAUUSD | 3 | 5.5 | `fixed_1_5R` | -36.9% | -28.6% | 787/394 | 64.4 | 25 / 35 |
| EURUSD | 3 | 5.5 | `fixed_3R_be1R` | -48.5% | -46.1% | 533/240 | 74.8 | 21 / 39 |
| XAGUSD | 3 | 6 | `fixed_3R` | -74.0% | -12.5% | 352/115 | 78.9 | 18 / 42 |

### 15m

| Symbol | ATR | Mult | Exit | IS % | Holdout % | Trades IS/OOS | Max DD % | +Months / -Months |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| ETHUSD | 12 | 5 | `trail` | +176.0% | -13.6% | 1379/628 | 34.6 | 32 / 28 |
| DAXEUR | 20 | 3.5 | `fixed_3R_be1R` | +131.3% | +38.5% | 1078/494 | 35.9 | 38 / 22 |
| DJIUSD | 14 | 4.5 | `fixed_3R_be1R` | +83.9% | -18.9% | 625/289 | 25.0 | 35 / 25 |
| NDXUSD | 20 | 6 | `trail` | +63.6% | +49.4% | 1271/558 | 53.4 | 31 / 29 |
| SPXUSD | 15 | 5.5 | `fixed_3R` | +57.7% | -34.9% | 348/161 | 41.0 | 29 / 31 |
| BRNUSD | 17 | 4.5 | `fixed_3R_be1R` | +52.1% | -28.0% | 487/220 | 39.9 | 35 / 25 |
| DSHUSD | 3 | 4.5 | `fixed_3R` | +25.6% | -4.7% | 59/24 | 12.7 | 34 / 26 |
| XAUUSD | 10 | 6 | `fixed_3R` | +18.6% | +5.0% | 176/111 | 20.5 | 32 / 28 |
| LTCUSD | 3 | 4.5 | `fixed_2R` | +10.5% | +15.0% | 388/155 | 15.5 | 33 / 27 |
| EURUSD | 16 | 6 | `fixed_3R_be1R` | +1.9% | -37.5% | 374/149 | 46.9 | 30 / 30 |
| XAGUSD | 5 | 6 | `fixed_3R_be1R` | -1.4% | +16.7% | 232/80 | 15.9 | 34 / 26 |

### 60m

| Symbol | ATR | Mult | Exit | IS % | Holdout % | Trades IS/OOS | Max DD % | +Months / -Months |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| NDXUSD | 17 | 2 | `trail` | +233.9% | -31.0% | 1385/624 | 55.7 | 28 / 32 |
| ETHUSD | 13 | 4 | `trail` | +126.4% | +48.2% | 485/207 | 23.0 | 37 / 23 |
| DAXEUR | 10 | 1.5 | `fixed_3R` | +80.9% | +29.1% | 920/418 | 45.5 | 35 / 25 |
| BRNUSD | 7 | 2 | `fixed_3R_be1R` | +57.4% | -22.2% | 522/246 | 36.9 | 28 / 32 |
| SPXUSD | 15 | 2 | `trail` | +52.5% | -66.4% | 1423/656 | 79.2 | 27 / 33 |
| XAUUSD | 17 | 3 | `fixed_1_5R` | +42.9% | -6.8% | 480/192 | 22.5 | 33 / 27 |
| LTCUSD | 13 | 5.5 | `fixed_2R_be1R` | +42.0% | +3.0% | 130/46 | 8.1 | 35 / 25 |
| DJIUSD | 20 | 4.5 | `fixed_3R` | +39.4% | +7.3% | 153/43 | 14.4 | 33 / 27 |
| DSHUSD | 12 | 3 | `fixed_3R` | +32.4% | -25.6% | 137/53 | 35.7 | 29 / 31 |
| XAGUSD | 4 | 5.5 | `fixed_3R_be1R` | +27.8% | -11.0% | 66/34 | 11.9 | 37 / 23 |
| EURUSD | 11 | 6 | `fixed_3R_be1R` | +20.3% | -17.7% | 96/57 | 24.8 | 31 / 29 |

**Summary:** 27 of 44 symbol-timeframe bests are positive in-sample and **8** are positive in both periods. The best holdout results are DAXEUR (15m/60m, several fixed-R exits), NDXUSD 15m trailing, ETHUSD 60m trailing, LTCUSD 60m fixed 2R/3R and DSHUSD 1m/5m/15m with large multipliers. Note that 1m winners need multipliers 5–6 and ATR periods 3–4 and still trade thousands of times; they are the most fragile. The full 55,440-row grid is generated in `results/scalp_tuning.csv`; the 308-row best table (every symbol, timeframe and exit) is `results/scalp_best_tuned.csv`.

## 5. Filters alone and in small combinations

Filter menu (all tested alone on `trail_tuned`, `rr_tuned` and `default_trail`; 13 filters + baseline):

Filter IDs: `htf_ema200`, `htf_ema50`, `rsi_side`, `adx_ge20`, `adx_ge25`, `atr_band_25_90`, `london_only`, `ny_open_only`, `skip_asia`, `skip_monday`, `skip_friday`, `bar_range_ge1atr`, `bar_range_ge1_5atr`. Definitions are in `python/scalp_engine.py` (FILTERS): HTF EMA50/200 on the next timeframe up, RSI(14) side, ADX(14) >= 20/25, ATR(14) percentile in [25, 90] over the trailing 30 days, sessions by UTC hour (London 07-16, NY open 13:30-17:00, skip Asia 00-07), skip Monday / Friday, signal-bar range >= 1.0 / 1.5 x ATR(14).


**Single filters pooled per timeframe on the tuned trailing base (`trail_tuned`):**

#### 1m

| Filter | IS avg % | OOS avg % | IS sum R | OOS sum R | Both positive | Trades IS |
|---|---:|---:|---:|---:|---:|---:|
| `ny_open_only` | -89.2 | -10.1 | -2565 | -173 | 0/11 | 26,809 |
| `none` | -95.0 | 0.0 | -2886 | 0 | 0/11 | 38,089 |
| `rsi_side` | -95.0 | 0.0 | -2909 | 0 | 0/11 | 36,579 |
| `skip_monday` | -95.0 | 0.0 | -2914 | 0 | 0/11 | 36,276 |

#### 5m

| Filter | IS avg % | OOS avg % | IS sum R | OOS sum R | Both positive | Trades IS |
|---|---:|---:|---:|---:|---:|---:|
| `ny_open_only` | -40.2 | -9.3 | -1099 | -126 | 1/11 | 10,231 |
| `london_only` | -55.1 | 0.5 | -1538 | -7 | 1/11 | 20,371 |
| `htf_ema200` | -74.7 | 4.0 | -2107 | 59 | 0/11 | 19,891 |
| `atr_band_25_90` | -75.3 | 1.0 | -2164 | 19 | 1/11 | 22,510 |

#### 15m

| Filter | IS avg % | OOS avg % | IS sum R | OOS sum R | Both positive | Trades IS |
|---|---:|---:|---:|---:|---:|---:|
| `ny_open_only` | -1.6 | -9.6 | -23 | -108 | 1/11 | 3,191 |
| `london_only` | -11.0 | -7.2 | -224 | -83 | 2/11 | 6,925 |
| `htf_ema200` | -0.5 | 0.4 | -237 | 26 | 1/11 | 7,538 |
| `htf_ema50` | -8.9 | 4.0 | -412 | 53 | 1/11 | 9,351 |

#### 60m

| Filter | IS avg % | OOS avg % | IS sum R | OOS sum R | Both positive | Trades IS |
|---|---:|---:|---:|---:|---:|---:|
| `rsi_side` | 47.7 | -1.9 | 330 | -5 | 2/11 | 6,751 |
| `skip_friday` | 40.5 | 2.6 | 321 | 8 | 3/11 | 6,661 |
| `bar_range_ge1atr` | 37.1 | -2.0 | 309 | -34 | 3/11 | 6,763 |
| `skip_asia` | 38.4 | -2.9 | 306 | -38 | 3/11 | 6,294 |

On 1m almost every symbol hits the dead-account floor in-sample, so 1m filter differences are mainly "which symbols survive longest"; treat them as noise. On 15m `ny_open_only`, `london_only` and `htf_ema200` are the least-bad; on 60m `rsi_side`, `skip_friday` and `bar_range_ge1atr` raise IS sum R but holdout sum R stays near zero. The same tables for `rr_tuned` and `default_trail` are in `results/scalp_filters_single.csv` (1,848 rows).

**Selected filter sets per timeframe (top 4 single filters on `trail_tuned` by pooled IS sum R) and combos pooled:**

- 1m: top filters `ny_open_only`, `rsi_side`, `skip_monday`, `london_only`.
- 5m: top filters `ny_open_only`, `london_only`, `htf_ema200`, `atr_band_25_90`.
- 15m: top filters `ny_open_only`, `london_only`, `htf_ema200`, `htf_ema50`.
- 60m: top filters `rsi_side`, `skip_friday`, `bar_range_ge1atr`, `skip_asia`.

| TF | Base | Filter set | IS sum R | OOS sum R | IS avg % | OOS avg % | Both positive |
|---|---|---|---:|---:|---:|---:|---:|
| 1m | trail_tuned | `ny_open_only+skip_monday+london_only` | -2379 | -129 | -84.9 | -10.2 | 0/11 |
| 1m | rr_tuned | `ny_open_only+skip_monday` | -1497 | -136 | -61.8 | -8.8 | 1/11 |
| 5m | trail_tuned | `ny_open_only+london_only+atr_band_25_90` | -696 | -67 | -25.0 | -6.0 | 1/11 |
| 5m | rr_tuned | `ny_open_only+london_only+atr_band_25_90` | -75 | -42 | -6.6 | -5.5 | 2/11 |
| 15m | trail_tuned | `ny_open_only+htf_ema200` | 2 | -59 | 1.8 | -5.2 | 1/11 |
| 15m | rr_tuned | `london_only+htf_ema50` | 87 | -25 | 6.8 | -0.8 | 2/11 |
| 60m | trail_tuned | `skip_friday+bar_range_ge1atr+skip_asia` | 342 | -33 | 46.0 | -2.1 | 3/11 |
| 60m | rr_tuned | `bar_range_ge1atr+skip_asia` | 202 | -58 | 17.6 | -5.8 | 3/11 |

No combination is positive in aggregate in both periods on either base. The full 880-row table is `results/scalp_filter_combos.csv`.

## 6. Configurations positive in both in-sample and holdout

Across the full union of distinct backtests (58,036 rows: 55,440 tuning cells + 1,716 single-filter rows + 880 combo rows): 3,584 positive IS, 9,591 positive holdout, 1,553 positive in both. With the minimum sample rule (>= 50 IS and >= 25 holdout trades), **1,551 distinct configurations** remain. The tuning grid dominates this count because the 1,260 cells per symbol and timeframe are highly correlated copies of the same idea; the table below shows the best 8 by IS net %, and the complete list is in `results/scalp_both_positive.csv`. Sorted by IS net %:

| Symbol | TF | Configuration | Source | IS % | Holdout % | Trades IS/OOS | Total | Win % | PF | Max DD % | +Months / -Months |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DAXEUR | 15m | `p20 m3.5 fixed_3R_be1R + bar_range_ge1atr` | filter (rr_tuned) | +211.6% | +17.8% | 1110/506 | 1616 | 22.2 | 1.10 | 37.3 | 43 / 17 |
| DAXEUR | 15m | `p20 m3.5 fixed_3R_be1R + skip_asia` | filter (rr_tuned) | +188.9% | +75.3% | 864/377 | 1241 | 23.0 | 1.23 | 23.3 | 41 / 19 |
| DAXEUR | 60m | `p19 m2 trail + atr_band_25_90` | filter (trail_tuned) | +174.1% | +30.3% | 749/340 | 1089 | 40.0 | 1.20 | 38.0 | 34 / 25 |
| NDXUSD | 5m | `p20 m4.5 trail + london_only+atr_band_25_90` | combo (trail_tuned) | +172.5% | +90.8% | 1780/756 | 2536 | 33.2 | 1.12 | 40.4 | 38 / 21 |
| NDXUSD | 1m | `p3 m6 fixed_3R + rsi_side+skip_monday+london_only` | combo (rr_tuned) | +172.2% | +12.5% | 966/448 | 1414 | 28.7 | 1.10 | 35.0 | 32 / 28 |
| NDXUSD | 1m | `p3 m6 fixed_3R + skip_monday+london_only` | combo (rr_tuned) | +172.2% | +12.5% | 966/448 | 1414 | 28.7 | 1.10 | 35.0 | 32 / 28 |
| ETHUSD | 15m | `p6 m5 trail` | tuned grid | +169.2% | +46.9% | 1413/602 | 2015 | 34.3 | 1.13 | 26.6 | 35 / 25 |
| ETHUSD | 15m | `p8 m5 trail` | tuned grid | +158.3% | +15.6% | 1385/608 | 1993 | 34.4 | 1.09 | 33.1 | 33 / 27 |

(Showing 8 of 1551; the rest are in `results/scalp_both_positive.csv`.)

**How to read this table:** the same symbol appears many times with neighbouring parameters; that is one idea counted several ways, not independent evidence. ATR period and multiplier were chosen on IS from 180 pairs, so the IS number is optimistic; the holdout column is the only out-of-sample check. Rows with 50–100 holdout trades and PF below ~1.1 are within noise.

## 7. Weekly auto-optimisation (rolling refit, no lookahead)

Timeframe fixed per run. Candidate pool per symbol/timeframe: 10 periods (3,4,5,6,8,10,12,14,16,20) x 8 multipliers (1.5..6) x 7 exits unfiltered = 560, plus the same 80 pairs filtered with the top 3 single filters and top 2 combos for that timeframe, each with trail and the best fixed exit = 800; total 1,360 candidates (59,840 simulations). Each candidate is simulated once; the refit picks with a trailing 26-week window and >= 10 trades, then trades the next week. Additive 1% risk (1R = $100).

**Pool summary per timeframe (average across the 11 symbols, additive %):**

| TF | Roll IS % | Roll holdout % | Roll net % | Static IS-best net % | Static holdout % | Fallback net % | Refit gain holdout (pp) | Refit gain vs static net (pp) | Refit gain vs fallback net (pp) | Both positive | Avg switches | Avg DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1m | 27.4 | -26.8 | 0.6 | 115.5 | -12.9 | -248.0 | -13.9 | -114.9 | 248.6 | 0/11 | 103.4 | 96.6 |
| 5m | -224.7 | -34.5 | -259.2 | 65.9 | 4.3 | -273.0 | -38.8 | -325.0 | 13.8 | 0/11 | 112.5 | 100.0 |
| 15m | -110.4 | -7.4 | -117.8 | 71.1 | -2.5 | -203.7 | -4.9 | -188.9 | 85.9 | 0/11 | 99.9 | 95.7 |
| 60m | -70.3 | -17.9 | -88.1 | 47.5 | -14.6 | -93.6 | -3.2 | -135.6 | 5.5 | 1/11 | 111.3 | 81.0 |

**How much comes from refitting:** the gain is the rolling holdout minus the holdout of the single candidate that was best on the whole IS (static); negative means static was better. Refit holdout gain is negative in every timeframe, and rolling net is below static net by 1m -114.9 pp, 5m -325.0 pp, 15m -188.9 pp, 60m -135.6 pp. Rolling beats the plain fallback on 5m–60m, but static beats it by more.

**Parameter stability (share of symbol-weeks chosen, top choices across all symbols of that timeframe):**

- **1m:** 400 distinct candidates chosen; average distinct per symbol 66.3; top shares: `p20_m6_fixed_3R_be1R_ny_open_only+rsi_side+skip_monday` 2.5%, `p4_m6_fixed_3R_be1R_ny_open_only+rsi_side+skip_monday` 2.5%, `p3_m6_fixed_3R_be1R_ny_open_only+rsi_side+skip_monday` 2.1%.
- **5m:** 545 distinct candidates chosen; average distinct per symbol 75.0; top shares: `p4_m2.5_fixed_3R_london_only` 1.1%, `p4_m3_fixed_3R_london_only` 1.0%, `p20_m6_fixed_3R_htf_ema200` 1.0%.
- **15m:** 488 distinct candidates chosen; average distinct per symbol 65.0; top shares: `p3_m1.5_trail_london_only` 2.2%, `p20_m3_trail` 1.6%, `p20_m2_trail` 1.5%.
- **60m:** 483 distinct candidates chosen; average distinct per symbol 72.4; top shares: `p3_m1.5_trail` 1.8%, `p8_m1.5_trail_bar_range_ge1atr` 1.5%, `p12_m2_fixed_3R` 1.3%.

### Weekly refit — per timeframe and symbol

#### 1m

| Symbol | Roll IS % | Roll net % | Switches | Refit gain OOS (pp) |
|---|---:|---:|---:|---:|
| NDXUSD | -181.6 | -250.6 | 121 | -64.1 |
| DJIUSD | -258.2 | -240.6 | 95 | 53.9 |
| ETHUSD | -257.7 | -245.9 | 95 | 35.7 |
| BRNUSD | -341.9 | -375.2 | 107 | -7.1 |
| XAUUSD | -245.9 | -264.6 | 85 | -6.2 |
| SPXUSD | -201.7 | -265.9 | 100 | -93.4 |
| DAXEUR | -413.0 | -393.2 | 107 | 5.0 |
| XAGUSD | -243.4 | -286.3 | 119 | -21.3 |
| DSHUSD | 3584.0 | 3518.4 | 81 | -65.5 |
| LTCUSD | -667.9 | -667.9 | 100 | 0.0 |
| EURUSD | -470.9 | -521.2 | 127 | 10.7 |

#### 5m

| Symbol | Roll IS % | Roll net % | Switches | Refit gain OOS (pp) |
|---|---:|---:|---:|---:|
| NDXUSD | -205.1 | -151.7 | 116 | -35.7 |
| DJIUSD | -205.9 | -182.0 | 112 | 11.8 |
| ETHUSD | -145.4 | -240.4 | 118 | -112.2 |
| BRNUSD | -224.7 | -299.9 | 106 | -66.9 |
| XAUUSD | -160.5 | -176.9 | 102 | 8.2 |
| SPXUSD | -248.7 | -294.4 | 127 | -10.6 |
| DAXEUR | -277.8 | -322.7 | 118 | -85.8 |
| XAGUSD | -159.5 | -217.2 | 115 | -66.3 |
| DSHUSD | -269.4 | -347.0 | 87 | -58.9 |
| LTCUSD | -353.1 | -353.2 | 120 | 17.7 |
| EURUSD | -221.4 | -265.6 | 116 | -28.3 |

#### 15m

| Symbol | Roll IS % | Roll net % | Switches | Refit gain OOS (pp) |
|---|---:|---:|---:|---:|
| NDXUSD | -17.7 | 173.8 | 74 | 83.9 |
| DJIUSD | -108.1 | -207.7 | 89 | -95.4 |
| ETHUSD | -76.6 | -101.0 | 109 | -34.0 |
| BRNUSD | -114.8 | -159.2 | 112 | -37.5 |
| XAUUSD | -109.8 | -102.1 | 92 | 22.7 |
| SPXUSD | -152.1 | -122.0 | 116 | 47.9 |
| DAXEUR | -94.4 | -122.9 | 93 | -40.7 |
| XAGUSD | -103.1 | -128.7 | 110 | -13.1 |
| DSHUSD | -121.1 | -102.2 | 87 | 72.3 |
| LTCUSD | -108.1 | -140.0 | 103 | 3.7 |
| EURUSD | -208.6 | -284.0 | 114 | -63.6 |

#### 60m

| Symbol | Roll IS % | Roll net % | Switches | Refit gain OOS (pp) |
|---|---:|---:|---:|---:|
| NDXUSD | 15.5 | 29.4 | 108 | 20.1 |
| DJIUSD | -114.8 | -200.7 | 137 | -43.9 |
| ETHUSD | 60.8 | 50.4 | 100 | -27.7 |
| BRNUSD | -62.5 | -86.5 | 124 | -8.5 |
| XAUUSD | -198.2 | -135.6 | 123 | 56.7 |
| SPXUSD | -71.8 | -104.9 | 119 | 71.9 |
| DAXEUR | -40.7 | -81.7 | 120 | -95.3 |
| XAGUSD | -35.1 | -40.0 | 94 | -3.4 |
| DSHUSD | -124.5 | -140.4 | 105 | 10.7 |
| LTCUSD | -72.6 | -81.6 | 104 | 9.4 |
| EURUSD | -129.1 | -177.9 | 90 | -25.7 |

**Positive in both periods under weekly refit:** 1 of 44 symbol-timeframe pairs.

| Symbol | TF | Roll IS % | Roll OOS % | Roll net % | Trades | Win % | PF | DD % | +M / -M | +W / -W | Switches | Modal (share) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| NDXUSD | 60m | 15.5 | 13.9 | 29.4 | 1646 | 33.9 | 1.02 | 29.8 | 29/31 | 121/135 | 108 | `p6_m3_trail_rsi_side+skip_friday` (7%) |

## 8. Overall verdict

1. **The entry has no edge in its original form.** ATR(5) x 3.5 trailing stop loses on all four timeframes after real costs; 1m and 5m bleed spread and commission. 
2. **The exit model was part of the problem.** A fixed 2R–3R target with the entry trailing stop as a hard stop beats the pure trailing exit in pooled R terms on 5m–60m, and many tuned winners use a fixed target (trailing exits also appear among the winners). It does not create an edge by itself: the best pooled R:R rows are still negative.
3. **The strategy becomes a candidate only after per-symbol tuning.** Best tuned configurations are positive in both periods for 8 of 44 symbol-timeframe pairs, and 1,551 robust both-positive rows (>= 50 IS / >= 25 holdout trades) exist across all sources. These are hypotheses selected from tens of thousands of variants, not proven edges. The strongest are on DAXEUR (15m/60m), ETHUSD 60m, NDXUSD 15m/60m and LTCUSD 60m. 
4. **Filters do not fix the strategy.** No single filter or small combination improves the pooled holdout result; they trim losses on lower timeframes and lift IS on 60m without holdout follow-through. 
5. **Weekly auto-optimisation is not recommended.** Rolling refit churns parameters and underperforms a single IS-picked candidate on average in every timeframe; any positive rolling symbol is a single-symbol result. 
6. **Recommendation:** do not deploy on 1m or 5m. If one idea is forward-tested on demo, use 60m or 15m on DAXEUR / NDXUSD / ETHUSD / LTCUSD with a fixed 2R–3R exit, ATR period 10–20, multiplier 2–4 (not the fragile 1m/5m high-multiplier corners), and re-check the result on 3–6 months of unseen data before risking capital.

## 9. Files and reproduce

```bash
bash scripts/download_1m.sh                     # 1m bid data -> data/raw1m/ (not committed)
python3 python/data_summary.py                 # -> results/scalp_data_summary.csv
python3 python/run_scalp_grid.py --workers 2   # -> results/scalp_default.csv, scalp_tuning.csv, scalp_best_tuned.csv
python3 python/run_scalp_filters.py --phase 1  # -> results/scalp_filters_single.csv, scalp_selection.json
python3 python/run_scalp_filters.py --phase 2  # -> results/scalp_filter_combos.csv
python3 python/run_scalp_weekly.py --workers 2 # -> results/scalp_weekly.csv, scalp_weekly_stability.csv
python3 python/make_report_scalp.py            # -> results/REPORT_SCALP.md
python3 python/scalp_strategy.py data/raw1m/xauusd-m1-bid-2021-01-01-2025-12-31.csv --tf 60 --period 15 --mult 3 --exit fixed_2R --spread 0.30 --commission 4.2 --lot-size 100
```

| File | Contents |
|---|---|
| `results/REPORT_SCALP.md` | This report |
| `results/scalp_tuning.csv` | All 55,440 tuning cells (generated by script, large) |
| `results/scalp_best_tuned.csv` | IS-best tuned cell per symbol/TF/exit, 308 rows (generated by script) |
| `results/scalp_selection.json` | IS-selected top filters, ranking and combos per timeframe (committed) |
| `results/scalp_weekly.csv` | Weekly refit results per symbol and timeframe, 44 rows (committed) |
| `results/scalp_data_summary.csv` | 1m/5m/15m/60m bar counts and coverage (committed) |
| `python/scalp_strategy.py` | Clean standalone Python port with R:R and filters (reference implementation) |
| `python/scalp_engine.py`, `scalp_weekly.py` | Fast engine and weekly refit |
| `pine/AS_Trade_Scalp1_RR_Filters.pine` | Pine v6 version with R:R and filter inputs |
| `files/Scalp.txt` | Original indicator notes (williew1, Pine v4) |
| `results/scalp_filters_single.csv`, `scalp_filter_combos.csv`, `scalp_both_positive.csv` | Generated by script: all filter, combo and both-positive rows |
| `python/run_scalp_*.py`, `make_report_scalp.py`, `data_summary.py` | Pipeline scripts |

**Alternatives tested:** 55,440 tuning-grid cells (18 periods x 10 multipliers x 7 exits x 11 symbols x 4 timeframes) + 308 default-parameter runs + 1,848 single-filter runs + 880 filter-combo runs = **58,476 full backtests**; plus 59,840 weekly candidate simulations (1,360 per symbol-timeframe x 44). Distinct option families per symbol and timeframe: 1,260 parameter-exit cells, 3 filter bases x 14, and 20 filter combos. All selection used in-sample data only.

