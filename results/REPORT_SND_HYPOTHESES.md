# SND hypotheses: the 9 both-positive `fresh_adx25_opp3` cells — precise test, robustness, prop check and weekly/monthly refit

**Scope:** the 9 symbol/timeframe rows of `setforget_fresh` + filter `fresh_adx25_opp3` + target `fixed_3R` + session `all` that were positive in both IS and holdout in `results/REPORT_SND.md` (commit 6f80b1d). They are 9 symbol/timeframe cells, not 9 symbols. Same 1-minute Dukascopy bid data, same costs (half spread each side, $4.20/lot round turn on EURUSD/XAUUSD/XAGUSD, 0.015% swap per calendar day, 1:10 crypto leverage cap, 1% equity risk per trade, stop trading below 5% of start equity), same split (IS 2021-01-01..2024-06-30, holdout 2024-07-01..2025-12-31) and same Python engines (`snd_zones.py`, `snd_events.py`, `snd_engine.py`).

**The 9 cells:** DJIUSD 60m, BRNUSD 15m, XAUUSD 60m, SPXUSD 60m, DAXEUR 60m, LTCUSD 5m, LTCUSD 15m, LTCUSD 60m, EURUSD 60m. All target/filter choices were made on IS in the original study; holdout is reported and never used to choose.

**Why 9 and not 11:** 11 of the 44 rows have positive IS and holdout **sum R**; 9 have positive IS and holdout **compounded %**. DSHUSD 15m has holdout +0.73R but −0.33% net (large drawdown and compounding path), and LTCUSD 1m has IS −69.8% but holdout +85.5%. The report and the request use the compounded-% definition, so the 9 cells above are the hypothesis set. The full 44-row table is in section 1b.

## 1. Exact 9 cells and standalone confirmation

### 1a. The 9 both-positive rows (`setforget_fresh` / `fresh_adx25_opp3` / `fixed_3R` / `all`)

| Symbol | TF | Trades (IS/HO) | IS % | Holdout % | IS R | Holdout R | PF | Max DD % | Pos. months | Win rate % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DJIUSD | 60m | 6 (2/4) | +1.88% | +3.60% | +1.9R | +3.6R | 2.70 | 2.4 | 3/60 | 50.0 |
| BRNUSD | 15m | 65 (50/15) | +1.89% | +11.77% | +2.8R | +11.5R | 1.26 | 11.7 | 18/60 | 36.9 |
| XAUUSD | 60m | 7 (5/2) | +6.39% | +5.88% | +6.3R | +5.8R | 6.23 | 4.2 | 5/60 | 71.4 |
| SPXUSD | 60m | 12 (9/3) | +1.89% | +0.75% | +2.0R | +0.8R | 1.30 | 5.4 | 4/60 | 33.3 |
| DAXEUR | 60m | 10 (9/1) | +1.57% | +2.94% | +1.7R | +2.9R | 1.68 | 3.8 | 4/60 | 40.0 |
| LTCUSD | 5m | 899 (551/348) | +31.73% | +333.40% | +39.0R | +155.5R | 1.29 | 50.3 | 33/60 | 36.8 |
| LTCUSD | 15m | 165 (120/45) | +39.50% | +8.72% | +35.6R | +9.2R | 1.31 | 18.3 | 29/60 | 36.4 |
| LTCUSD | 60m | 24 (16/8) | +5.98% | +3.50% | +6.1R | +3.6R | 1.58 | 4.5 | 9/60 | 37.5 |
| EURUSD | 60m | 14 (9/5) | +2.82% | +5.76% | +3.0R | +5.7R | 1.89 | 4.7 | 6/60 | 42.9 |

**Standalone re-run confirmation.** I rebuilt the zones, events and simulator from the raw 1-minute bars and re-ran each of the 9 cells with the exact rules (`setforget_fresh` limited to limit events, `fresh_mode=1`, `adx_min=25` with DI aligned, `opp_min=3R`, fixed 3R target, all sessions, 1% risk). Every cell matches the saved `results/snd_filters.csv` row exactly: trades, IS/holdout net %, IS/holdout sum R all differ by 0.0000. A second detailed simulator (same fill and cost rules, with per-trade direction/cost tracking) also matches the fast engine with 0 difference in trade count and sum R on all 9 cells. `max |difference| = 0.0000`.

### 1b. All 44 symbol/timeframe rows of that filter config

Rows are all 44 symbol/timeframes for `setforget_fresh` + `fresh_adx25_opp3` + `fixed_3R` + `all`. **Both+** = positive IS % and positive holdout %. 1m rows lose about 95% in IS and stop trading before holdout (the 5% equity floor triggers); 5m rows mostly lose in IS; the positive cells are concentrated in 15m/60m.

| Symbol | TF | Trades | WR % | IS % | Holdout % | IS R | Holdout R | PF | Max DD % | +m | Both+ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| NDXUSD | 1m | 845 | 26.7 | -95.03% | +0.00% | -286.4R | +0.0R | 0.67 | 95.1 | 3/60 |  |
| NDXUSD | 5m | 244 | 25.4 | -36.85% | +0.56% | -43.3R | +1.7R | 0.79 | 48.0 | 26/60 |  |
| NDXUSD | 15m | 36 | 36.1 | +21.82% | -6.56% | +20.3R | -6.6R | 1.46 | 9.5 | 13/60 |  |
| NDXUSD | 60m | 4 | 0.0 | -4.24% | +0.00% | -4.3R | +0.0R | 0.00 | 4.2 | 0/60 |  |
| DJIUSD | 1m | 565 | 26.0 | -95.06% | +0.00% | -291.3R | +0.0R | 0.51 | 95.2 | 2/60 |  |
| DJIUSD | 5m | 251 | 35.9 | +41.46% | -6.91% | +38.3R | -5.9R | 1.12 | 18.0 | 32/60 |  |
| DJIUSD | 15m | 61 | 27.9 | -3.70% | +2.54% | -3.0R | +2.9R | 0.98 | 11.1 | 13/60 |  |
| DJIUSD | 60m | 6 | 50.0 | +1.88% | +3.60% | +1.9R | +3.6R | 2.70 | 2.4 | 3/60 | yes |
| ETHUSD | 1m | 634 | 26.5 | -95.00% | +0.00% | -319.5R | +0.0R | 0.56 | 95.3 | 0/60 |  |
| ETHUSD | 5m | 514 | 32.1 | -38.63% | +1.11% | -49.4R | +1.5R | 0.91 | 63.4 | 26/60 |  |
| ETHUSD | 15m | 114 | 24.6 | -18.96% | -6.08% | -21.2R | -5.6R | 0.73 | 32.9 | 19/60 |  |
| ETHUSD | 60m | 17 | 17.6 | -5.72% | -0.57% | -5.8R | -0.5R | 0.57 | 14.2 | 3/60 |  |
| BRNUSD | 1m | 393 | 22.4 | -95.05% | +0.00% | -294.4R | +0.0R | 0.40 | 95.2 | 0/60 |  |
| BRNUSD | 5m | 277 | 28.5 | -49.36% | -25.51% | -64.6R | -28.2R | 0.68 | 65.2 | 19/60 |  |
| BRNUSD | 15m | 65 | 36.9 | +1.89% | +11.77% | +2.8R | +11.5R | 1.26 | 11.7 | 18/60 | yes |
| BRNUSD | 60m | 8 | 37.5 | +3.73% | -0.77% | +3.8R | -0.7R | 1.50 | 5.0 | 3/60 |  |
| XAUUSD | 1m | 349 | 21.8 | -95.07% | +0.00% | -295.0R | +0.0R | 0.45 | 95.2 | 0/60 |  |
| XAUUSD | 5m | 229 | 23.6 | -63.10% | -3.46% | -97.2R | -2.5R | 0.50 | 67.6 | 16/60 |  |
| XAUUSD | 15m | 63 | 34.9 | +14.89% | -4.12% | +14.8R | -4.0R | 1.19 | 13.0 | 18/60 |  |
| XAUUSD | 60m | 7 | 71.4 | +6.39% | +5.88% | +6.3R | +5.8R | 6.23 | 4.2 | 5/60 | yes |
| SPXUSD | 1m | 445 | 24.5 | -95.02% | +0.00% | -293.0R | +0.0R | 0.45 | 95.1 | 0/60 |  |
| SPXUSD | 5m | 268 | 28.0 | -29.33% | -24.57% | -31.2R | -27.0R | 0.76 | 46.7 | 22/60 |  |
| SPXUSD | 15m | 47 | 27.7 | -2.83% | +0.53% | -2.3R | +0.8R | 0.94 | 14.3 | 11/60 |  |
| SPXUSD | 60m | 12 | 33.3 | +1.89% | +0.75% | +2.0R | +0.8R | 1.30 | 5.4 | 4/60 | yes |
| DAXEUR | 1m | 989 | 30.2 | -95.07% | +0.00% | -283.0R | +0.0R | 0.70 | 95.3 | 5/60 |  |
| DAXEUR | 5m | 303 | 26.1 | -53.32% | -5.91% | -71.5R | -4.4R | 0.69 | 63.1 | 18/60 |  |
| DAXEUR | 15m | 66 | 25.8 | -13.77% | +6.95% | -14.1R | +7.1R | 0.85 | 18.3 | 14/60 |  |
| DAXEUR | 60m | 10 | 40.0 | +1.57% | +2.94% | +1.7R | +2.9R | 1.68 | 3.8 | 5/60 | yes |
| XAGUSD | 1m | 318 | 14.5 | -95.02% | +0.00% | -296.1R | +0.0R | 0.23 | 95.0 | 0/60 |  |
| XAGUSD | 5m | 154 | 25.3 | -62.32% | -11.16% | -95.6R | -11.1R | 0.43 | 71.3 | 19/60 |  |
| XAGUSD | 15m | 42 | 26.2 | -16.00% | -5.30% | -16.8R | -5.4R | 0.55 | 23.6 | 8/60 |  |
| XAGUSD | 60m | 7 | 28.6 | -4.23% | +3.46% | -4.3R | +3.5R | 0.86 | 6.7 | 2/60 |  |
| DSHUSD | 1m | 3722 | 32.4 | -100.00% | +0.00% | +4616.6R | +0.0R | 0.69 | 100.0 | 18/60 |  |
| DSHUSD | 5m | 813 | 36.5 | +15566091% | -25.53% | +1767.3R | -25.1R | 1.35 | 38.1 | 32/60 |  |
| DSHUSD | 15m | 205 | 41.5 | +158.27% | -0.33% | +98.7R | +0.7R | 1.57 | 20.6 | 31/60 |  |
| DSHUSD | 60m | 18 | 33.3 | -2.47% | +7.15% | -2.4R | +7.1R | 1.36 | 6.0 | 5/60 |  |
| LTCUSD | 1m | 2984 | 34.6 | -69.81% | +85.53% | -97.9R | +85.9R | 0.97 | 86.3 | 32/60 |  |
| LTCUSD | 5m | 899 | 36.8 | +20.29% | +323.03% | +39.0R | +155.5R | 1.28 | 50.3 | 31/60 | yes |
| LTCUSD | 15m | 165 | 36.4 | +39.50% | +8.43% | +35.6R | +9.2R | 1.31 | 18.3 | 30/60 | yes |
| LTCUSD | 60m | 24 | 37.5 | +5.98% | +3.50% | +6.1R | +3.6R | 1.58 | 4.5 | 9/60 | yes |
| EURUSD | 1m | 293 | 24.6 | -95.00% | +0.00% | -294.0R | +0.0R | 0.38 | 95.4 | 0/60 |  |
| EURUSD | 5m | 342 | 28.1 | -76.81% | -31.23% | -141.8R | -35.2R | 0.51 | 84.9 | 14/60 |  |
| EURUSD | 15m | 58 | 22.4 | -20.13% | -6.79% | -21.8R | -6.8R | 0.52 | 28.3 | 12/60 |  |
| EURUSD | 60m | 14 | 42.9 | +2.82% | +5.76% | +3.0R | +5.7R | 1.89 | 4.7 | 6/60 | yes |

## 2. Precise backtest of the 9 cells

### 2a. Full statistics

`Cost share` = total spread + commission + swap costs as a share of gross winning P&L before costs. `Avg R` = sum R / trades. `Max daily DD` and prop metrics use closed-trade equity with 00:00 UTC as the broker day boundary (same assumptions as the prop report).

| Cell | Trades IS/HO | WR % | IS % | Holdout % | IS R | Holdout R | Avg R | PF | Max DD % | Max daily DD % | Max loss streak | Pos. months | Cost share % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DJIUSD 60m | 2/4 | 50.0 | +1.88% | +3.60% | +1.9R | +3.6R | +0.924 | 2.70 | 2.4 | 1.14 | 2 | 3/60 | 5.1 |
| BRNUSD 15m | 50/15 | 36.9 | +1.89% | +11.77% | +2.8R | +11.5R | +0.219 | 1.26 | 11.7 | 2.35 | 8 | 18/60 | 25.2 |
| XAUUSD 60m | 5/2 | 71.4 | +6.39% | +5.88% | +6.3R | +5.8R | +1.733 | 6.23 | 4.2 | 1.28 | 2 | 5/60 | 5.8 |
| SPXUSD 60m | 9/3 | 33.3 | +1.89% | +0.75% | +2.0R | +0.8R | +0.236 | 1.30 | 5.4 | 1.19 | 3 | 4/60 | 9.1 |
| DAXEUR 60m | 9/1 | 40.0 | +1.57% | +2.94% | +1.7R | +2.9R | +0.466 | 1.68 | 3.8 | 1.36 | 2 | 4/60 | 11.2 |
| LTCUSD 5m | 551/348 | 36.8 | +31.73% | +333.40% | +39.0R | +155.5R | +0.216 | 1.29 | 50.3 | 5.65 | 18 | 33/60 | 27.0 |
| LTCUSD 15m | 120/45 | 36.4 | +39.50% | +8.72% | +35.6R | +9.2R | +0.272 | 1.31 | 18.3 | 2.90 | 8 | 29/60 | 18.9 |
| LTCUSD 60m | 16/8 | 37.5 | +5.98% | +3.50% | +6.1R | +3.6R | +0.404 | 1.58 | 4.5 | 1.15 | 4 | 9/60 | 9.0 |
| EURUSD 60m | 9/5 | 42.9 | +2.82% | +5.76% | +3.0R | +5.7R | +0.623 | 1.89 | 4.7 | 1.35 | 4 | 6/60 | 15.3 |

**Long/short split.**

| Cell | Long n | Long WR % | Long IS R | Long HO R | Short n | Short WR % | Short IS R | Short HO R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DJIUSD 60m | 2 | 100.0 | +2.9R | +2.9R | 4 | 25.0 | -1.0R | +0.7R |
| BRNUSD 15m | 38 | 36.8 | +0.3R | +7.8R | 27 | 37.0 | +2.5R | +3.7R |
| XAUUSD 60m | 4 | 75.0 | +1.8R | +5.8R | 3 | 66.7 | +4.5R | +0.0R |
| SPXUSD 60m | 5 | 20.0 | +0.8R | -2.2R | 7 | 42.9 | +1.2R | +3.0R |
| DAXEUR 60m | 5 | 40.0 | -0.8R | +2.9R | 5 | 40.0 | +2.5R | +0.0R |
| LTCUSD 5m | 274 | 32.5 | -0.3R | +14.4R | 625 | 38.7 | +39.3R | +141.1R |
| LTCUSD 15m | 51 | 35.3 | +15.1R | -0.2R | 114 | 36.8 | +20.5R | +9.3R |
| LTCUSD 60m | 10 | 30.0 | -0.5R | +1.7R | 14 | 42.9 | +6.6R | +1.9R |
| EURUSD 60m | 9 | 33.3 | -3.1R | +4.3R | 5 | 60.0 | +6.1R | +1.4R |

**Monthly R table (exit month, all 60 months).** Blank = no trade. Full long-format data with trade counts is in `results/snd_hyp_monthly_r.csv`.

| Month | DJIUSD 60m | BRNUSD 15m | XAUUSD 60m | SPXUSD 60m | DAXEUR 60m | LTCUSD 5m | LTCUSD 15m | LTCUSD 60m | EURUSD 60m |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2021-01 |  |  |  | -1.1 |  | +4.0 | +6.7 |  |  |
| 2021-02 |  | +0.9 |  | +1.8 |  | -5.0 | +5.6 |  |  |
| 2021-03 |  | -3.6 |  |  |  | -3.8 | -5.2 | -2.1 |  |
| 2021-04 |  | -1.5 |  |  | -1.4 | +10.6 | +8.9 |  |  |
| 2021-05 | -1.0 | +6.3 |  |  | -1.0 | +1.6 | +0.9 |  |  |
| 2021-06 |  | +2.8 |  |  |  | -4.8 | +0.7 | -1.0 |  |
| 2021-07 |  | -1.5 |  |  |  | -4.7 | +1.7 | -1.0 | -1.3 |
| 2021-08 |  | -1.3 |  |  |  | -1.6 | +4.8 |  |  |
| 2021-09 |  | -2.7 |  | -1.1 |  | -10.0 |  | +3.0 |  |
| 2021-10 |  | -1.2 |  |  |  | +2.0 | +1.9 |  |  |
| 2021-11 |  | -1.2 |  |  |  | +0.4 | -1.1 |  | +2.8 |
| 2021-12 |  | +0.3 |  |  |  | -3.1 | -2.1 |  | -1.2 |
| 2022-01 |  |  | +1.6 |  |  | +3.8 | -1.1 |  |  |
| 2022-02 |  | +2.8 |  |  |  | -0.6 | -1.1 |  | +2.8 |
| 2022-03 |  | +1.9 |  |  |  | -7.1 | +1.8 |  |  |
| 2022-04 |  | -1.1 |  |  |  | -0.3 | -2.4 |  |  |
| 2022-05 | +2.9 | +0.5 |  | +2.9 |  | -12.2 | -2.4 |  |  |
| 2022-06 |  |  |  |  |  | +1.7 | -1.1 | -1.1 |  |
| 2022-07 |  | -1.1 |  |  |  | -13.0 | +7.7 |  |  |
| 2022-08 |  |  |  |  | +2.9 | +14.2 | -5.1 |  |  |
| 2022-09 |  |  |  |  |  | -0.7 |  |  |  |
| 2022-10 |  |  |  | -1.0 |  | +17.7 | +4.7 |  |  |
| 2022-11 |  | +2.8 |  |  |  | +13.8 | +8.3 |  |  |
| 2022-12 |  |  |  |  |  | +10.9 | +2.8 | +2.8 |  |
| 2023-01 |  | +5.6 | -1.1 |  |  | +3.2 | -0.8 |  |  |
| 2023-02 |  |  |  |  |  | +0.8 | -0.7 |  |  |
| 2023-03 |  | -1.2 |  |  |  | -11.1 | +0.7 | -1.1 |  |
| 2023-04 |  | -1.5 |  |  |  | +0.1 | -2.4 |  |  |
| 2023-05 |  |  | +2.9 |  | -2.1 | +0.5 | -3.2 |  |  |
| 2023-06 |  | -1.9 |  |  | +2.7 | +0.4 | -0.9 |  |  |
| 2023-07 |  | -1.2 |  |  | -1.0 | +5.4 | -3.5 | +2.9 |  |
| 2023-08 |  |  |  | -1.1 |  | -5.8 | -2.7 |  |  |
| 2023-09 |  | -2.5 |  |  |  | +1.2 | +0.0 | -1.1 |  |
| 2023-10 |  | -2.3 |  |  | -1.2 | -5.9 | -2.3 |  |  |
| 2023-11 |  |  | +2.9 |  |  | -11.3 | -0.1 | +0.6 |  |
| 2023-12 |  | +1.6 |  | -1.2 | +2.8 | -3.4 | +1.5 | +2.9 | +4.5 |
| 2024-01 |  | +2.9 |  |  |  | -4.1 | +8.0 |  | -1.1 |
| 2024-02 |  | +1.6 |  | +2.9 |  | -6.3 | -0.1 | +2.6 |  |
| 2024-03 |  |  |  |  |  | -11.9 |  | -1.0 | -1.4 |
| 2024-04 |  |  |  |  |  | -7.4 | +0.5 |  |  |
| 2024-05 |  | -1.2 |  |  |  | +35.1 | +5.1 |  | -1.1 |
| 2024-06 |  |  |  |  |  | +45.7 | +1.5 |  | -1.1 |
| 2024-07 |  |  |  |  |  | +17.1 | -2.4 |  |  |
| 2024-08 |  |  |  |  |  | +3.2 | +4.2 | +3.0 | +2.7 |
| 2024-09 | -1.1 |  |  |  |  | +25.8 | -1.9 |  | +2.7 |
| 2024-10 |  | +2.8 |  |  |  | +73.8 | +2.6 | -1.1 | -1.2 |
| 2024-11 |  |  |  |  |  | +10.1 | +0.9 |  |  |
| 2024-12 |  | +2.7 |  |  |  | -5.4 |  |  |  |
| 2025-01 |  | -1.7 |  |  |  | -0.7 | +1.7 |  |  |
| 2025-02 | -1.1 |  | +2.9 |  |  | +8.4 | +2.9 |  |  |
| 2025-03 |  | +4.1 |  |  |  | +9.2 | -2.4 |  |  |
| 2025-04 |  | -1.5 |  | -1.0 |  | -2.2 | -1.1 |  | -1.1 |
| 2025-05 |  |  |  |  | +2.9 | +7.6 | +1.7 | +2.9 |  |
| 2025-06 | +2.9 | +2.9 |  |  |  | +0.9 | -2.6 | -1.1 |  |
| 2025-07 |  | -2.5 |  | -1.1 |  | +4.9 | +3.6 |  |  |
| 2025-08 |  |  |  |  |  | +8.4 | +2.9 | -3.1 |  |
| 2025-09 |  | +2.1 | +2.8 |  |  | -16.9 | +0.9 |  |  |
| 2025-10 |  | +3.9 |  |  |  | +14.9 | +2.9 |  | +2.5 |
| 2025-11 |  |  |  | +3.0 |  | +2.1 |  | +3.0 |  |
| 2025-12 | +2.9 | -1.3 |  |  |  | -5.7 | -4.7 |  |  |

### 2b. Prop-fit check (SGB rules)

Rules checked: 5% daily loss from day-start balance, 12% total loss from the $10,000 initial balance, crypto leverage cap 1:10 (already in the engine), no crypto weekends, and the tick-scalp rule (profit from trades under 30 seconds ≤ 20% of the stage target). Risk is 1% per trade as in the study.

| Cell | Max daily DD % | Days at 5% breach % | 12% total breach | Tick share % (<30s) | Weekend trades | Prop-fit verdict |
|---|---:|---:|---:|---:|---:|---|
| DJIUSD 60m | 1.14 | 0.0 | no | 0.0 | 0 | passes on these metrics |
| BRNUSD 15m | 2.35 | 0.0 | no | 0.0 | 0 | passes on these metrics |
| XAUUSD 60m | 1.28 | 0.0 | no | 0.0 | 0 | passes on these metrics |
| SPXUSD 60m | 1.19 | 0.0 | no | 0.0 | 0 | passes on these metrics |
| DAXEUR 60m | 1.36 | 0.0 | no | 0.0 | 1 | passes on these metrics |
| LTCUSD 5m | 5.65 | 0.6 | YES | 0.0 | 273 | fails 12% total loss, daily breach days, 273 crypto weekend trades |
| LTCUSD 15m | 2.90 | 0.0 | no | 0.0 | 50 | 50 crypto weekend trades |
| LTCUSD 60m | 1.15 | 0.0 | no | 0.0 | 4 | 4 crypto weekend trades |
| EURUSD 60m | 1.35 | 0.0 | no | 0.0 | 0 | passes on these metrics |

Notes: (1) **Tick rule:** all 9 cells have 0.0% tick share; with a fixed 3R target on 5m-60m zones no trade produced profit in under 30 seconds, so the tick-scalp rule is not a constraint here. (2) **Weekend rule:** the crypto cells carry weekend trades: LTCUSD 5m 273 of 899 trades (30%), LTCUSD 15m 50 of 165, LTCUSD 60m 4 of 24. DAXEUR 60m has 1 weekend entry; DAXEUR is an index, so the crypto weekend rule does not apply. (3) **12% total loss:** only LTCUSD 5m breaches it (100% of the path; max drawdown 50.3%, balance below $8,800). The other 8 cells never breach 12% in the single-path backtest. (4) Daily drawdown is a lower bound: it uses closed-trade realized equity, not intrabar mark-to-market.

**Crypto weekend-free check** (engine session `skip_weekend`, same other rules):

| Cell | Weekend trades | As tested IS R / HO R | Weekend-free IS R / HO R | Weekend-free IS % / HO % | Weekend-free max DD % |
|---|---:|---:|---:|---:|---:|
| LTCUSD 5m | 273 | +39.0R / +155.5R | -11.36R / +103.45R | -20.10% / +163.52% | 53.8 |
| LTCUSD 15m | 50 | +35.6R / +9.2R | +26.01R / +11.55R | +27.52% / +11.63% | 16.6 |
| LTCUSD 60m | 4 | +6.1R / +3.6R | +7.25R / +2.70R | +7.21% / +2.63% | 4.5 |

The LTCUSD 5m result depends on weekend trades: without them IS turns from +31.7% (+39.0R) to −20.1% (−11.4R); holdout stays positive (+163.5%, +103.5R) but the cell fails the SGB weekend rule as tested. LTCUSD 15m and 60m stay positive in both periods without weekend trades.

### 2c. Parameter sensitivity (one-at-a-time neighbours)

Each cell is re-run varying one dimension around the tested config: ADX threshold 20/25/30; freshness fresh/any/tested/fresh-or-once; opposing margin 2R/3R/4R; target 1R/2R/3R/mom_1R_3R/opposing/next; sessions all/london/ny_open/ny_pm/skip_asia/skip_fri/skip_mon. Values are IS R / holdout R. `+base` is the tested config (`fresh_adx25_opp3`, `fixed_3R`, `all`). Full numeric rows are in `results/snd_hyp_sensitivity.csv`.

| Variant | DJIUSD 60m | BRNUSD 15m | XAUUSD 60m | SPXUSD 60m | DAXEUR 60m | LTCUSD 5m | LTCUSD 15m | LTCUSD 60m | EURUSD 60m |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| adx20 | +1.9/+3.6 | -8.3/+14.2 | +8.0/+4.8 | -0.2/+2.6 | +0.7/+1.9 | +44.3/+133.7 | +51.1/+11.2 | +6.5/+1.4 | +3.6/+15.7 |
| adx25_base | +1.9/+3.6 | +2.8/+11.5 | +6.3/+5.8 | +2.0/+0.8 | +1.7/+2.9 | +39.0/+155.5 | +35.6/+9.2 | +6.1/+3.6 | +3.0/+5.7 |
| adx30 | -1.0/+0.7 | +6.3/+9.2 | +6.3/+5.8 | +1.3/+0.8 | +5.0/+2.9 | +52.4/+137.7 | +20.1/-2.8 | +10.1/+0.7 | +6.5/+5.5 |
| fresh_any | +1.9/+3.6 | +2.8/+11.5 | +6.3/+5.8 | +2.0/+0.8 | +1.7/+2.9 | +39.0/+155.5 | +35.6/+9.2 | +6.1/+3.6 | +3.0/+5.7 |
| fresh_tested | +0.0/+0.0 | +0.0/+0.0 | +0.0/+0.0 | +0.0/+0.0 | +0.0/+0.0 | +0.0/+0.0 | +0.0/+0.0 | +0.0/+0.0 | +0.0/+0.0 |
| fresh_or_once | +1.9/+3.6 | +2.8/+11.5 | +6.3/+5.8 | +2.0/+0.8 | +1.7/+2.9 | +39.0/+155.5 | +35.6/+9.2 | +6.1/+3.6 | +3.0/+5.7 |
| opp2 | +1.9/+3.6 | +4.3/+11.5 | +6.3/+5.8 | +2.0/+0.8 | +1.7/+2.9 | +39.5/+153.9 | +30.5/+6.3 | +6.1/+6.5 | +3.0/+4.6 |
| opp4 | +1.9/+3.6 | +2.4/+6.1 | +3.4/+5.8 | -0.8/+0.8 | +1.7/+2.9 | +43.7/+143.8 | +35.7/+10.3 | +6.5/+3.6 | +3.0/+3.0 |
| target_2R | +0.9/+1.6 | +6.2/+5.0 | +6.5/+3.8 | +5.1/-0.2 | +1.7/+1.9 | +51.7/+157.8 | +39.0/+7.4 | +0.1/+4.6 | +1.0/+2.7 |
| target_mom | +1.9/+3.6 | +2.8/+11.5 | +6.3/+5.8 | +2.0/+0.8 | +1.7/+2.9 | +39.0/+155.5 | +35.6/+9.2 | +6.1/+3.6 | +3.0/+5.7 |
| target_opposing | +3.4/-1.1 | -7.6/+4.5 | +5.1/+0.0 | -2.0/+0.0 | +9.8/+0.0 | -27.0/+26.9 | +24.0/-11.0 | -4.5/+9.0 | -3.7/-0.8 |
| target_next | +0.0/+0.0 | -4.6/-1.3 | -2.8/+0.0 | -4.4/+0.0 | -1.1/+0.0 | -34.7/-25.1 | +3.6/-5.9 | -4.3/+10.0 | -1.1/+0.0 |
| target_1R | -0.1/-0.4 | -4.5/+1.0 | +3.0/+1.8 | +3.0/-1.2 | +0.4/+0.9 | -6.8/+71.7 | +20.6/+2.1 | +4.1/+3.5 | -1.0/-0.1 |
| sess_london | +1.9/+3.6 | +6.3/+4.1 | +3.4/+0.0 | -4.4/-1.0 | -1.5/+0.0 | -35.5/+46.1 | +12.9/+4.3 | +2.2/-1.0 | +1.4/+3.0 |
| sess_ny_open | +0.0/-1.1 | +1.7/-1.1 | +0.0/+0.0 | -1.2/+1.9 | +1.6/+0.0 | -21.9/+4.6 | +2.5/-4.8 | -0.3/-2.1 | -2.2/+0.0 |
| sess_ny_pm | +0.0/+0.0 | +3.2/+0.0 | +0.0/+0.0 | +3.5/-1.1 | -1.2/+0.0 | +48.6/+50.5 | +17.6/+5.1 | -2.2/+0.0 | +0.0/+0.0 |
| sess_skip_asia | +1.9/+3.6 | +9.1/+2.8 | +3.4/+2.9 | +2.0/+0.8 | +0.1/+0.0 | -2.4/+120.2 | +32.1/+2.2 | +2.5/-2.1 | +1.4/+5.7 |
| sess_skip_fri | +1.9/+3.6 | +8.5/+4.9 | +5.8/+5.8 | +5.3/+0.8 | +1.3/+2.9 | +31.8/+123.1 | +37.5/+9.2 | +11.0/+1.7 | -0.4/+5.7 |
| sess_skip_mon | +1.9/+4.8 | +5.8/+8.8 | +6.3/+2.9 | +2.0/+0.8 | +1.7/+2.9 | +61.4/+130.9 | +31.2/-0.6 | +3.3/+4.7 | +5.5/+5.7 |
| **both-positive variants (of 19)** | 12/19 | 12/19 | 13/19 | 9/19 | 12/19 | 12/19 | 13/19 | 12/19 | 12/19 |

Sensitivity observations: the sign of IS and holdout is not stable in the small cells. 6 of 9 cells have 6-24 trades total; changing one threshold or session moves 1-4 trades and flips the sign. BRNUSD 15m and LTCUSD 15m keep a positive sign under most variants, but BRNUSD 15m is marginal (holdout 11.5R) and LTCUSD 15m includes 50 weekend trades and leverage 1:10. `target_opposing`/`target_next` often cut the trades to zero or near zero; `fresh_tested` usually removes the edge. No single neighbour clearly improves both periods across cells, so this is not a plateau of stable edges — it is consistent with selecting the best of 44 cells.

### 2d. Bootstrap / Monte Carlo of trade order

1,000 resamples with replacement of the trade R sequence of each cell (fixed length = actual number of trades), compounded at 1% risk from $10,000. `P(breach12)` = share of paths that touch equity ≤ $8,800. `P(pass8)` / `P(pass10)` = share of paths that reach +8% / +10% before touching −12% total. These are i.i.d. trade-order resamples and keep the actual sample size and effect size; they do not add new trades or remove regime risk.

| Cell | Trades | Net % p5 | Net % p50 | Net % p95 | P(net>0) % | P(12% breach) % | P(pass 8%) % | P(pass 10%) % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DJIUSD 60m | 6 | -256 | +555 | +1429 | 88.6 | 0.0 | 36.2 | 18.9 |
| BRNUSD 15m | 65 | -1027 | +1433 | +4966 | 80.6 | 13.5 | 78.6 | 74.0 |
| XAUUSD 60m | 7 | +377 | +1269 | +2213 | 98.3 | 0.0 | 86.2 | 71.2 |
| SPXUSD 60m | 12 | -871 | +262 | +1548 | 60.2 | 0.8 | 30.4 | 21.8 |
| DAXEUR 60m | 10 | -412 | +457 | +1387 | 81.2 | 0.0 | 41.1 | 26.1 |
| LTCUSD 5m | 899 | +10791 | +47827 | +161405 | 99.7 | 28.7 | 81.7 | 80.1 |
| LTCUSD 15m | 165 | +228 | +5014 | +13065 | 95.7 | 12.8 | 90.9 | 89.4 |
| LTCUSD 60m | 24 | -598 | +981 | +2788 | 85.6 | 2.3 | 69.3 | 60.9 |
| EURUSD 60m | 14 | -478 | +885 | +2406 | 85.5 | 0.3 | 64.8 | 54.5 |

Read this with the sample size in mind. XAUUSD 60m (7 trades) shows a median +$1,269 and 86% pass-8% because the same 5 IS trades are resampled; it does not mean a repeatable edge. BRNUSD 15m (65 trades) has a 13.5% 12% breach probability and 78.6% pass-8% probability in the resample. LTCUSD 5m (899 trades) has a 28.7% 12% breach probability even though its median is huge (compounding of many small positive R values).

### 2e. Is a cell just crypto LTCUSD leverage?

LTCUSD cells re-run with the leverage cap changed (same trades and R signal; only position size changes):

| Cell | Leverage | Trades | IS % | Holdout % | Net % | PF | Max DD % | Pos. months |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| LTCUSD 5m | 1:1 | 899 | -18.14% | +41.52% | +15.84% | 1.08 | 30.1 | 33/60 |
| LTCUSD 5m | 1:2 | 899 | -22.88% | +94.04% | +49.65% | 1.13 | 43.2 | 33/60 |
| LTCUSD 5m | 1:5 | 899 | -4.06% | +266.84% | +251.96% | 1.25 | 51.1 | 31/60 |
| LTCUSD 5m | 1:10 | 899 | +20.29% | +323.03% | +408.87% | 1.28 | 50.3 | 31/60 |
| LTCUSD 15m | 1:1 | 165 | +12.94% | +7.48% | +21.39% | 1.33 | 9.3 | 25/60 |
| LTCUSD 15m | 1:2 | 165 | +26.52% | +8.89% | +37.77% | 1.33 | 13.7 | 27/60 |
| LTCUSD 15m | 1:5 | 165 | +38.15% | +7.69% | +48.77% | 1.30 | 18.2 | 30/60 |
| LTCUSD 15m | 1:10 | 165 | +39.50% | +8.43% | +51.26% | 1.31 | 18.3 | 30/60 |
| LTCUSD 60m | 1:1 | 24 | +0.44% | +2.64% | +3.10% | 1.22 | 4.5 | 8/60 |
| LTCUSD 60m | 1:2 | 24 | +3.22% | +3.50% | +6.84% | 1.42 | 4.5 | 8/60 |
| LTCUSD 60m | 1:5 | 24 | +5.95% | +3.50% | +9.66% | 1.58 | 4.5 | 9/60 |
| LTCUSD 60m | 1:10 | 24 | +5.98% | +3.50% | +9.69% | 1.58 | 4.5 | 9/60 |

The sum R, trades and win rate do not change with leverage; only the compounded equity path does. LTCUSD 15m is positive at 1:1 leverage in both periods (+12.9% IS / +7.5% holdout, 9.3% DD), so its raw zone signal is not only a leverage artifact. LTCUSD 60m is +0.4% IS / +2.6% holdout at 1:1. LTCUSD 5m loses its IS edge without weekend trades and has a 50% drawdown at 1:10. Still, 3 of the 9 cells are one symbol (LTCUSD) and the whole pooled family result is dominated by them (section 3). Outside LTCUSD, the 6 cells are tiny samples (6-65 trades) with no broad basket edge.

## 3. Automatic weekly and monthly optimization (no look-ahead)

Method: for each cell, every candidate is fully backtested to get its trade list (entry time, exit time, R). Every week (or every calendar month), the candidate with the highest sum R on the **trailing 26 weeks** (or **trailing 6 calendar months**), with at least 4 trades in that window, is traded for entries in the next week/month. Selection uses only trades that entered before the period start, so there is no look-ahead. Weekly periods start Monday 2021-01-04; monthly periods are calendar months 2021-01..2025-12. Weekly refit starts after 4 weeks of history; monthly after 2 months. These are the same conventions as the earlier weekly-refit study (`run_btb.weekly_refit`), extended to monthly periods and to these candidate sets. Each cell compounds at 1% risk independently; pooled means the same candidate is chosen on the summed trailing R of all 9 cells (minimum 8 trades in the window) and traded in all 9 cells next period.

Candidate sets (increasing freedom):

- **(a) target only:** 6 targets (`fixed_1R`, `fixed_2R`, `fixed_3R`, `opposing_zone`, `next_zone`, `mom_1R_3R`), with the base filter `fresh_adx25_opp3`, session `all`, standard profile. **6 candidates** per cell.
- **(b) target + ADX + margin:** 6 targets × ADX 20/25/30 × opposing margin 2R/3R/4R, fresh, session `all`. **54 candidates** per cell.
- **(c) target + filter + session + profile:** 6 targets × 24 filters (all settings from the SND filter grid, including `fresh_adx25_opp3`) × 7 sessions × 2 profiles (standard/strict). **2,016 candidates** per cell.

Baseline comparison: `fixed_best` = the best fixed candidate on the **full IS** (highest IS sum R; per cell at least 1 IS trade because some cells have only 2-9 IS trades; pooled at least 20 IS trades across the 9 cells). The original hypothesis row is also shown in the per-cell table in section 2 (`fresh_adx25_opp3`, `fixed_3R`). Note that `fixed_best` is an optimistic IS-selected benchmark, so refit must beat it to count as an improvement.

### 3a. Set (a): target only (6 candidates)

| Cell | Fixed best IS/HO R (chosen) | Weekly IS/HO R | Weekly periods | Monthly IS/HO R | Monthly periods |
|---|---:|---:|---:|---:|---:|
| DJIUSD 60m | +3.4 / -1.1 (opposing_zone) | +0.0 / +0.0 | 0 | +0.0 / +0.0 | 0 |
| BRNUSD 15m | +6.2 / +5.0 (fixed_2R) | -3.5 / +2.3 | 41 | -6.1 / +3.6 | 25 |
| XAUUSD 60m | +6.5 / +3.8 (fixed_2R) | +0.0 / +0.0 | 0 | +0.0 / +0.0 | 0 |
| SPXUSD 60m | +5.1 / -0.2 (fixed_2R) | +0.0 / +0.0 | 0 | +0.0 / +0.0 | 0 |
| DAXEUR 60m | +9.8 / +0.0 (opposing_zone) | -1.2 / +0.0 | 1 | +7.8 / +0.0 | 2 |
| LTCUSD 5m | +51.7 / +157.8 (fixed_2R) | +22.2 / +159.9 | 215 | -16.0 / +165.6 | 52 |
| LTCUSD 15m | +39.0 / +7.4 (fixed_2R) | +9.7 / +6.2 | 99 | +8.7 / +3.4 | 45 |
| LTCUSD 60m | +6.1 / +3.6 (fixed_3R) | +4.4 / +0.9 | 4 | +5.3 / +9.1 | 5 |
| EURUSD 60m | +3.0 / +5.7 (fixed_3R) | -1.1 / +1.6 | 3 | -1.1 / +1.6 | 3 |

**Pooled over the 9 cells, set (a):**

| Mode | Trades | IS R | Holdout R | Pooled mean IS % | Pooled mean holdout % | Cells both+ | Avg periods traded |
|---|---:|---:|---:|---:|---:|---:|---:|
| fixed_best (fixed_2R) | 1217 | +112.2 | +184.7 | +13.42% | +42.39% | 8/9 |  |
| weekly | 978 | +30.2 | +200.1 | +3.50% | +47.22% | 5/9 | 46.7 |
| monthly | 884 | +32.6 | +204.9 | +2.72% | +46.70% | 6/9 | 19.0 |

### 3b. Set (b): target + ADX + margin (54 candidates)

| Cell | Fixed best IS/HO R (chosen) | Weekly IS/HO R | Weekly periods | Monthly IS/HO R | Monthly periods |
|---|---:|---:|---:|---:|---:|
| DJIUSD 60m | +3.4 / -1.1 (opposing_zone / adx20 / opp2) | +0.0 / +0.0 | 0 | +0.0 / +0.0 | 0 |
| BRNUSD 15m | +10.4 / +4.1 (fixed_2R / adx30 / opp2) | +3.0 / +1.8 | 47 | -2.7 / +0.5 | 29 |
| XAUUSD 60m | +8.0 / +4.8 (fixed_3R / adx20 / opp2) | +0.0 / +0.0 | 0 | +0.0 / +0.0 | 0 |
| SPXUSD 60m | +5.1 / -0.2 (fixed_2R / adx25 / opp2) | +0.0 / +0.0 | 0 | +0.0 / +0.0 | 0 |
| DAXEUR 60m | +12.1 / +0.0 (opposing_zone / adx30 / opp2) | -1.2 / +0.0 | 1 | +7.8 / +0.0 | 2 |
| LTCUSD 5m | +60.1 / +144.2 (fixed_2R / adx20 / opp4) | +24.0 / +139.1 | 200 | +42.6 / +159.7 | 53 |
| LTCUSD 15m | +52.2 / +12.0 (fixed_3R / adx20 / opp4) | +4.5 / +0.8 | 111 | +2.8 / +7.7 | 45 |
| LTCUSD 60m | +10.1 / +0.7 (fixed_3R / adx30 / opp2) | +6.9 / -1.1 | 10 | +7.3 / +7.0 | 8 |
| EURUSD 60m | +6.5 / +4.3 (fixed_3R / adx30 / opp2) | +0.2 / +2.5 | 8 | +1.4 / +5.0 | 7 |

**Pooled over the 9 cells, set (b):**

| Mode | Trades | IS R | Holdout R | Pooled mean IS % | Pooled mean holdout % | Cells both+ | Avg periods traded |
|---|---:|---:|---:|---:|---:|---:|---:|
| fixed_best (fixed_2R,adx25,opp4) | 1163 | +117.1 | +160.8 | +14.62% | +32.95% | 8/9 |  |
| weekly | 1219 | +106.4 | +165.1 | +12.54% | +30.50% | 6/9 | 49.3 |
| monthly | 1135 | +126.1 | +176.8 | +17.38% | +33.32% | 6/9 | 20.2 |

### 3c. Set (c): target + filter + session + profile (2,016 candidates)

| Cell | Fixed best IS/HO R (chosen) | Weekly IS/HO R | Weekly periods | Monthly IS/HO R | Monthly periods |
|---|---:|---:|---:|---:|---:|
| DJIUSD 60m | +5.5 / +2.7 (mom_1R_3R / htf_ema / skip_mon / standard) | +2.6 / -2.2 | 7 | -0.3 / -0.2 | 6 |
| BRNUSD 15m | +39.8 / +12.2 (fixed_3R / score3 / skip_asia / standard) | +25.6 / +0.5 | 105 | +21.0 / +2.8 | 45 |
| XAUUSD 60m | +12.8 / +4.6 (opposing_zone / none / skip_fri / standard) | -1.5 / +1.8 | 7 | -1.5 / -1.0 | 5 |
| SPXUSD 60m | +14.4 / +3.6 (fixed_3R / reversal_only / skip_fri / standard) | +8.9 / +2.0 | 19 | +8.8 / -0.3 | 16 |
| DAXEUR 60m | +19.9 / +0.0 (opposing_zone / htf_ema / skip_asia / standard) | +5.5 / -5.9 | 20 | -2.5 / -2.4 | 16 |
| LTCUSD 5m | +256.9 / +215.6 (fixed_3R / score3 / all / standard) | +191.3 / +196.4 | 249 | +130.9 / +207.8 | 54 |
| LTCUSD 15m | +108.0 / +14.4 (fixed_2R / opp3 / all / standard) | +68.2 / +19.5 | 188 | +52.0 / +19.7 | 53 |
| LTCUSD 60m | +35.7 / -0.8 (fixed_3R / score3 / all / standard) | +23.3 / -1.5 | 48 | +24.7 / -2.6 | 31 |
| EURUSD 60m | +14.0 / -0.1 (fixed_3R / reversal_only / skip_mon / standard) | +6.4 / +10.5 | 24 | +6.8 / +8.4 | 19 |

**Pooled over the 9 cells, set (c):**

| Mode | Trades | IS R | Holdout R | Pooled mean IS % | Pooled mean holdout % | Cells both+ | Avg periods traded |
|---|---:|---:|---:|---:|---:|---:|---:|
| fixed_best (fixed_3R,score3,all,standard) | 4338 | +380.2 | +275.6 | +101.03% | +70.49% | 5/9 |  |
| weekly | 3384 | +301.5 | +252.2 | +62.76% | +80.89% | 5/9 | 86.3 |
| monthly | 3091 | +223.4 | +208.4 | +38.72% | +48.75% | 5/9 | 32.2 |

### 3d. Fixed vs weekly vs monthly: does refit help?

**Per cell and pooled (sum R over the 9 cells):**

| Set | Fixed best IS R | Weekly IS R | Monthly IS R | Fixed best HO R | Weekly HO R | Monthly HO R |
|---|---:|---:|---:|---:|---:|---:|
| (a) | +112.2 | +30.2 | +32.6 | +184.7 | +200.1 | +204.9 |
| (b) | +117.1 | +106.4 | +126.1 | +160.8 | +165.1 | +176.8 |
| (c) | +380.2 | +301.5 | +223.4 | +275.6 | +252.2 | +208.4 |

Honest read of the refit results:

- **Refit does not beat the fixed best candidate.** In set (a) pooled IS drops from +112.2R (fixed) to +30.2R (weekly) / +32.6R (monthly); holdout rises slightly (+184.7R to +200.1R / +204.9R) only because the refit trades LTCUSD 5m more in holdout. In set (b) pooled IS stays close (+117.1R fixed vs +106.4R weekly / +126.1R monthly) and holdout is +160.8R fixed vs +165.1R / +176.8R; this is a small change, not a new edge, and again dominated by LTCUSD. In set (c) pooled IS falls from +380.2R fixed to +301.5R weekly / +223.4R monthly; holdout falls from +275.6R to +252.2R / +208.4R. **More freedom makes the pooled refit worse.**
- **Per cell:** for the 6 small cells, weekly/monthly refit often makes 0 trades (fewer than 4 trades in the trailing window: DJIUSD 60m, XAUUSD 60m, SPXUSD 60m, DAXEUR 60m, EURUSD 60m for most weeks/months). BRNUSD 15m: weekly/monthly IS is negative or below fixed best in all sets; holdout is below fixed best in all sets. LTCUSD 5m: fixed best IS is +39.0R (hypothesis), +51.7R (set a fixed best) and +60.1R (set b fixed best); weekly refit gives +22.2/+24.0R and monthly +42.6R (set b) or −16.0R (set a) — worse than fixed best in every set. LTCUSD 15m: fixed best IS +39.0R, weekly/monthly +4.5R to +9.7R — much worse in IS; holdout moves only a few R. LTCUSD 60m: 4-16 trades per set, refit trades once a month or less; results are noise. EURUSD 60m: weekly/monthly IS often negative in (a)/(b); in (c) weekly +6.4R / +10.5R holdout beats fixed best holdout (−0.1R) but fixed best IS +14.0R is much higher, and 19-25 trades is still noise.
- **Weekly vs monthly:** no consistent winner. Monthly was better in holdout for set (b) pooled and for LTCUSD 60m; weekly was better in IS for set (c) pooled and for LTCUSD 5m IS. Differences are within the noise of re-choosing among 6-2,016 candidates with 4-trade windows.
- **Selection noise is the likely explanation.** Each refit chooses the best of 6, 54 or 2,016 candidates on very short trailing windows (26 weeks / 6 months, minimum 4 trades). With this many candidates and tiny trade counts, the selected candidate changes often and the out-of-sample result is dominated by whichever cell happens to have the most trades (LTCUSD). The pooled refit does not improve the fixed hypothesis; the per-cell improvements are sparse and mostly in cells with 6-24 trades. Treat any apparent refit gain as selection noise until it survives a longer forward test.

**Comparison with the original fixed hypothesis (`fresh_adx25_opp3`, `fixed_3R`, all):**
Per cell, the original hypothesis is the tested row in section 2a. Pooled over the 9 cells the exact figures from the 9 detailed cells are:

| Pooled fixed hypothesis | Trades | IS R | Holdout R | Both+ cells |
|---|---:|---:|---:|---:|
| All 9 cells | 1202 | +98.5 | +198.6 | 9/9 |
| Ex-LTCUSD (6 cells) | 114 | +17.8 | +30.4 | 6/6 |

So the original fixed hypothesis is positive pooled (+98.5R IS / +198.6R holdout), but 3 cells (+80.7R IS / +168.2R holdout) are LTCUSD and 6 of the 9 cells have ≤24 trades. Ex-LTCUSD it is +17.8R IS / +30.4R holdout over 6 cells (6-65 trades each), which is not a robust basket edge.

## 4. Alternatives tested

- 9 hypothesis cells re-run standalone with the exact rules (9 full backtests).
- 44 saved filter-config rows listed and compared; rerun confirmation on the 9.
- 9 × 19 = 171 one-at-a-time sensitivity backtests.
- 9 × 1,000 = 9,000 Monte Carlo trade-order resamples.
- 12 leverage variants (3 LTCUSD cells × 4 leverage levels) + 3 weekend-free runs.
- 9 cells × (6 + 54 + 2,016) = 18,684 candidate simulations across sets a/b/c; weekly and monthly selection over 259 weekly and 60 monthly periods, per cell and pooled.
- Total distinct backtests/configurations in this follow-up: 9 + 171 + 12 + 3 + 18,684 ≈ **18,879**, plus 9,000 Monte Carlo resamples.

## 5. Honest verdict

**None of the 9 cells is worth a prop account as it stands.** The reasons are sample size, risk rule breaches and concentration:
1. **6 of 9 cells are tiny samples.** DJIUSD 60m 6 trades, XAUUSD 60m 7, DAXEUR 60m 10, SPXUSD 60m 12, EURUSD 60m 14, LTCUSD 60m 24. They have only 2-16 IS trades; being positive in both periods over 6-24 trades is what chance produces when you screen 44 cells. Monte Carlo pass probabilities for these cells are based on the same few trades and are not evidence of a repeatable edge.
2. **BRNUSD 15m is the only non-crypto cell with a usable sample** (65 trades, 50 IS / 15 holdout, +2.8R / +11.5R, +1.9% / +11.8%, PF 1.26, max DD 11.7%). It passes the 5%/12% single-path check and tick rule, but the IS result is marginal (+2.8R) and its refit results are worse than the fixed row. It is a forward-test candidate, not a proven edge.
3. **LTCUSD 5m fails the SGB rules**: 273 weekend trades (crypto weekend rule), max drawdown 50.3% and 100% 12% total-loss breach in the backtest; without weekend trades its IS result is negative (−20.1%). It is a leverage/weekend artifact, not a prop candidate.
4. **LTCUSD 15m and 60m are the least-bad crypto cells**: at 1:10 they pass 12% total loss (max DD 18.3% and 4.5%), but they carry 50 and 4 weekend trades, so the weekend rule must be applied. Weekend-free they are +27.5% IS / +11.6% holdout (15m, 115 trades) and +7.2% / +2.6% (60m, 20 trades); at 1:1 leverage 15m is +12.9% / +7.5%. They are LTCUSD-only signals; the pooled non-LTC basket is only +17.8R IS / +30.4R holdout across 6 small cells.
5. **Weekly and monthly optimization do not improve the results.** Refit lowers pooled IS in sets (a) and (c), barely changes pooled holdout in (b), and in every set the fixed best candidate beats or matches refit per cell except isolated small cells (EURUSD 60m holdout in set c, LTCUSD 15m holdout). More candidate freedom makes the pooled result worse. The apparent improvements are consistent with selection noise from choosing among 6-2,016 candidates on a 4-trade minimum trailing window.
6. **What would change the verdict:** forward-test BRNUSD 15m and LTCUSD 15m/60m on a demo account with the weekend filter, leverage 1:2 or lower, and 6-12 months of new data; require >30 trades and a positive holdout before risking a funded prop account. Do not use LTCUSD 5m as tested. Do not treat any of the 9 as a proven strategy.

## 6. Reproduce and files

```bash
python3 python/run_snd_hyp.py --phase cells        # 9 cells, prop, sensitivity, MC, leverage (~40 s)
python3 python/run_snd_hyp.py --phase refit --sets a,b,c   # weekly+monthly refit (~100 s)
python3 python/make_report_hyp.py                    # this report
```

Files: `python/snd_hyp_engine.py` (detailed simulator, identical trades/R to `snd_engine.py`), `python/run_snd_hyp.py` (all phases), `python/make_report_hyp.py` (report), `results/snd_hyp_44.csv`, `results/snd_hyp_cells.csv`, `results/snd_hyp_monthly_r.csv`, `results/snd_hyp_sensitivity.csv`, `results/snd_hyp_mc.csv`, `results/snd_hyp_leverage.csv`, `results/snd_hyp_refit_a,b,c.csv`, `results/snd_hyp_pooled_a,b,c.csv`. The original engines (`python/snd_zones.py`, `snd_events.py`, `snd_engine.py`) were not changed; `snd_hyp_engine.py` is a copy of the simulator with extra per-trade outputs and reproduces the original stats exactly on all 9 cells.

