# SND Follow-up: LTCUSD and BRNUSD — Trading-Day Filters, Leverage and SGB Prop Check

Cells: `setforget_fresh` + `fresh_adx25_opp3` + `fixed_3R`, session `all`; same 1-minute bid data, costs and split as `results/REPORT_SND_HYPOTHESES.md` (IS to 2024-06-30, holdout 2024-07-01 to data end). Full tables: `results/snd_ltc_brn_*.csv`; manifest: `results/snd_ltc_brn_manifest.json`.

## 1. Rules and definitions

- **Broker day** 00:00 UTC; **weekend** Saturday/Sunday UTC; entry time = signal bar close. **`no_weekend`**: no entries whose entry time is Sat/Sun UTC **and** any open trade is closed at the last bar closing at or before Saturday 00:00 UTC (Friday close; if the next bar opens after the cutoff, at that open). **`skip_fri` / `skip_mon` / `skip_fri_mon`**: `no_weekend` plus no Friday and/or Monday entries. **`all`**: original behaviour. **`no_weekend_entries_only`**: old entries-only filter, no forced close.
- **Leverage cap** in sizing: `units = min(equity*1%/stop_distance, equity*leverage/entry_price)`. Caps: LTCUSD 1:10, BRNUSD 1:20; LTC lower variants 1:5, 1:2, 1:1; BRN uncapped, 1:10, 1:5, 1:2, 1:1. 1% risk per trade; spread 0.06 LTC / 0.04 BRN; commission 0; swap 0.015%/day; no margin call modelled.
- **Metrics:** Net Profit % = final equity/$10,000 - 1; PF = gross wins/gross losses; WR = wins/trades; Max DD = peak-to-trough mark-to-market drawdown; **Avg Daily Profit** = net USD / 1,826 calendar days (2021-01-01..2025-12-31); IS/OOS by entry time. **MC:** 1,000 bootstrap resamples of trade R, fixed length, 1% risk compounding; P(12% breach) = equity touches <= $8,800; P(pass 8%/10%) = target reached before $8,800 breach. Seed 20261223. **WF:** each week pick best of 54 candidates on trailing 26 weeks (min 4 trades), trade next week, no lookahead, first 4 weeks skipped.
- **SGB prop check:** 5% daily loss (closed-trade daily equity, 00:00 UTC); 12% total loss = static from initial $10,000 (min equity <= $8,800), as in the prior SND prop check; targets 8%/10%; tick-scalp rule = profit from trades held <30s <= 20% of $800 target; no crypto weekend entries. **Peak-to-trough DD is shown separately:** a cell can pass static 12% while its trailing DD is above 12% (LTCUSD 15m is the case).
- **Data end:** both feeds end on 2025-12-30 (LTCUSD last 1m bar 23:58 UTC; BRNUSD last bar 21:45-22:00 UTC). No 2025-12-31 bar exists; holdout ends at the last available bar. Raw 1m rows: LTCUSD 2,623,067; BRNUSD 1,642,845. First bar: LTCUSD 2021-01-01 00:00 UTC; BRNUSD 2021-01-04 00:00 UTC.
- **Baseline check:** the new detailed engine and `snd_engine.run_sim` agree exactly on all four cells at `all` with original leverage: LTCUSD 5m 899 trades +408.87% (IS +20.29%, OOS +323.03%); LTCUSD 15m 165 +51.26% (+39.50/+8.43); LTCUSD 60m 24 +9.69% (+5.98/+3.50); BRNUSD 15m 65 +13.88% (+1.89/+11.77). This matches tables 1b and 2e of the prior report. Table 2a / `snd_hyp_cells.csv` list LTCUSD 5m as +470.92% (+31.73/+333.40) and LTCUSD 15m OOS +8.72%; those values are not reproducible by either engine. We use the reproducible baseline; LTCUSD 5m still fails after the weekend filter under either.

## 2. Primary results: `no_weekend` + SGB cap

| Cell | Lev | Trades (IS/OOS) | Net % | PF | WR % | Max DD % | Avg Daily $ | IS % | OOS % | SGB prop | MC breach 12% % | MC pass 8% % | MC pass 10% % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LTCUSD 5m | 1:10 | 626 (397/229) | +113.66% | 1.19 | 35.46 | 52.58 | 6.22 | -17.99% | +160.52% | FAIL | 41.0 | 59.0 | 59.0 |
| LTCUSD 15m | 1:10 | 115 (87/28) | +47.10% | 1.44 | 39.13 | 16.55 | 2.58 | +31.04% | +12.26% | PASS | 7.3 | 92.2 | 92.2 |
| LTCUSD 60m | 1:10 | 20 (15/5) | +10.04% | 1.76 | 40.00 | 4.52 | 0.55 | +7.21% | +2.63% | PASS | 0.6 | 67.0 | 58.2 |
| BRNUSD 15m | 1:20 | 65 (50/15) | +10.18% | 1.19 | 35.38 | 11.82 | 0.56 | -1.42% | +11.77% | PASS | 18.7 | 71.6 | 67.2 |

**Strict screen: 1 of 4 cells survives** (IS and OOS positive, >=30 trades with >=10 per segment, pass SGB rules, stability >=8/15 both-positive). The survivor is **LTCUSD 15m**. **LTCUSD 60m** passes edge/prop/stability but has only 20 trades (5 OOS; WF 10 trades, 0 OOS), so it is demo-only. **LTCUSD 5m** is rejected (negative IS, 52.58% DD, prop fail, 6/15 stability). **BRNUSD 15m** fails strict IS/stability (7/15); its `skip_fri` variant is a conditional watchlist candidate. **3/4** pass SGB loss rules (LTCUSD 15m, LTCUSD 60m, BRNUSD 15m).

## 3. Trading-day filters

### 3.1 LTCUSD at 1:10
| Cell | Scenario | Trades (IS/OOS) | Net % | PF | WR % | Max DD % | IS % | OOS % | Weekend entries | Forced closes | SGB prop |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LTCUSD 5m | all @ 1:10 | 899 (551/348) | +408.87% | 1.28 | 36.82 | 50.31 | +20.29% | +323.03% | 273 | 0 | FAIL |
| LTCUSD 5m | no_weekend @ 1:10 | 626 (397/229) | +113.66% | 1.19 | 35.46 | 52.58 | -17.99% | +160.52% | 0 | 4 | FAIL |
| LTCUSD 5m | skip_fri @ 1:10 | 504 (318/186) | +44.48% | 1.10 | 34.33 | 49.71 | -24.14% | +90.46% | 0 | 0 | FAIL |
| LTCUSD 5m | skip_mon @ 1:10 | 499 (311/188) | +114.03% | 1.20 | 35.87 | 38.87 | +4.05% | +105.70% | 0 | 4 | FAIL |
| LTCUSD 5m | skip_fri_mon @ 1:10 | 377 (232/145) | +44.73% | 1.11 | 34.48 | 31.04 | -3.76% | +50.38% | 0 | 0 | FAIL |
| LTCUSD 15m | all @ 1:10 | 165 (120/45) | +51.26% | 1.31 | 36.36 | 18.28 | +39.50% | +8.43% | 50 | 0 | FAIL |
| LTCUSD 15m | no_weekend @ 1:10 | 115 (87/28) | +47.10% | 1.44 | 39.13 | 16.55 | +31.04% | +12.26% | 0 | 3 | PASS |
| LTCUSD 15m | skip_fri @ 1:10 | 89 (68/21) | +45.70% | 1.58 | 40.45 | 11.77 | +30.40% | +11.73% | 0 | 0 | PASS |
| LTCUSD 15m | skip_mon @ 1:10 | 90 (67/23) | +28.32% | 1.35 | 37.78 | 14.30 | +25.82% | +1.98% | 0 | 3 | PASS |
| LTCUSD 15m | skip_fri_mon @ 1:10 | 64 (48/16) | +27.09% | 1.49 | 39.06 | 10.27 | +25.21% | +1.50% | 0 | 0 | PASS |
| LTCUSD 60m | all @ 1:10 | 24 (16/8) | +9.69% | 1.58 | 37.50 | 4.52 | +5.98% | +3.50% | 4 | 0 | FAIL |
| LTCUSD 60m | no_weekend @ 1:10 | 20 (15/5) | +10.04% | 1.76 | 40.00 | 4.52 | +7.21% | +2.63% | 0 | 0 | PASS |
| LTCUSD 60m | skip_fri @ 1:10 | 10 (7/3) | +13.56% | 3.97 | 60.00 | 3.16 | +12.73% | +0.74% | 0 | 0 | PASS |
| LTCUSD 60m | skip_mon @ 1:10 | 18 (14/4) | +8.27% | 1.70 | 38.89 | 4.52 | +4.32% | +3.79% | 0 | 0 | PASS |
| LTCUSD 60m | skip_fri_mon @ 1:10 | 8 (6/2) | +11.74% | 4.56 | 62.50 | 1.82 | +9.68% | +1.87% | 0 | 0 | PASS |

- **LTCUSD 5m:** `all` -> `no_weekend`: trades 899 (551/348) -> 626 (397/229), Net +408.87% -> +113.66%, IS +20.29% -> -17.99%, OOS +323.03% -> +160.52%, DD 50.31% -> 52.58%, PF 1.28 -> 1.19. Weekend entries in `all`: 273; forced closes in `no_weekend`: 4. `skip_fri`: Net +44.48%, IS -24.14%, OOS +90.46%, DD 49.71%. `skip_mon`: IS +4.05%, OOS +105.70%. `skip_fri_mon`: trades 377 (232/145), IS -3.76%, OOS +50.38%.
- **LTCUSD 15m:** `all` -> `no_weekend`: trades 165 (120/45) -> 115 (87/28), Net +51.26% -> +47.10%, IS +39.50% -> +31.04%, OOS +8.43% -> +12.26%, DD 18.28% -> 16.55%, PF 1.31 -> 1.44. Weekend entries in `all`: 50; forced closes in `no_weekend`: 3. `skip_fri`: Net +45.70%, IS +30.40%, OOS +11.73%, DD 11.77%. `skip_mon`: IS +25.82%, OOS +1.98%. `skip_fri_mon`: trades 64 (48/16), IS +25.21%, OOS +1.50%.
- **LTCUSD 60m:** `all` -> `no_weekend`: trades 24 (16/8) -> 20 (15/5), Net +9.69% -> +10.04%, IS +5.98% -> +7.21%, OOS +3.50% -> +2.63%, DD 4.52% -> 4.52%, PF 1.58 -> 1.76. Weekend entries in `all`: 4; forced closes in `no_weekend`: 0. `skip_fri`: Net +13.56%, IS +12.73%, OOS +0.74%, DD 3.16%. `skip_mon`: IS +4.32%, OOS +3.79%. `skip_fri_mon`: trades 8 (6/2), IS +9.68%, OOS +1.87%.
- **Verdicts:** LTCUSD 5m — the weekend rule destroys IS (+20.29% -> -17.99%, -8.76R); Monday-exclusion is the only positive-IS day variant (+4.05%) but still fails prop; reject. LTCUSD 15m — weekend filter improves quality (OOS +8.43% -> +12.26%, PF 1.31 -> 1.44, DD 18.28% -> 16.55%); `no_weekend` and `skip_fri` both good; `skip_fri` DD 11.77%. LTCUSD 60m — positive under all filters, DD 4.52%; sample only 24 -> 20 trades; all variants pass prop.

### 3.2 BRNUSD 15m at 1:20
| Scenario | Trades (IS/OOS) | Net % | PF | WR % | Max DD % | IS % | OOS % | Weekend entries | Forced closes | SGB prop |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| all @ 1:20 | 65 (50/15) | +13.88% | 1.26 | 36.92 | 11.70 | +1.89% | +11.77% | 0 | 0 | PASS |
| all uncapped | 65 (50/15) | +13.88% | 1.26 | 36.92 | 11.70 | +1.89% | +11.77% | 0 | 0 | PASS |
| no_weekend @ 1:20 | 65 (50/15) | +10.18% | 1.19 | 35.38 | 11.82 | -1.42% | +11.77% | 0 | 1 | PASS |
| skip_fri @ 1:20 | 50 (39/11) | +13.29% | 1.31 | 38.00 | 10.48 | +8.06% | +4.84% | 0 | 0 | PASS |
| skip_mon @ 1:20 | 55 (41/14) | +10.69% | 1.23 | 36.36 | 9.41 | +1.69% | +8.85% | 0 | 1 | PASS |
| skip_fri_mon @ 1:20 | 40 (30/10) | +13.82% | 1.40 | 40.00 | 7.27 | +11.48% | +2.10% | 0 | 0 | PASS |

- **Oil cap has no effect:** uncapped = 1:20 to the cent (65 (50/15) trades, Net +13.88%, IS +1.89%, OOS +11.77%, DD 11.70%); 1:20 never binds at 1% risk.
- **Day filters:** BRN has 0 weekend entries. Forced Friday close removes 1 trade outcome and hurts IS +1.89% -> -1.42% (Net +13.88% -> +10.18%). `skip_fri` helps: 50 (39/11) trades, Net +13.29%, IS +8.06%, OOS +4.84%, PF 1.31, DD 10.48%, prop PASS. Best oil filter is `skip_fri`; forced Friday flat hurts. BRN is a conditional watchlist candidate if SGB allows it / does not require Friday flat for oil.

## 4. Leverage variants

| Cell | Lev | Trades (IS/OOS) | Net % | IS % | OOS % | PF | Max DD % | Max daily % | Avg Daily $ | 12% static breach | Targets (days) | SGB prop |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LTCUSD 5m | 1:10 | 626 (397/229) | +113.66% | -17.99% | +160.52% | 1.19 | 52.58 | 5.65 | 6.22 | yes | 8% day 1349, 10% day 1349 | FAIL |
| LTCUSD 5m | 1:5 | 626 (397/229) | +86.52% | -21.96% | +139.00% | 1.17 | 49.90 | 5.61 | 4.74 | yes | 8% day 1356, 10% day 1356 | FAIL |
| LTCUSD 5m | 1:2 | 626 (397/229) | +16.91% | -21.81% | +49.52% | 1.06 | 37.33 | 3.06 | 0.93 | yes | 8% day 1579, 10% day 1583 | FAIL |
| LTCUSD 5m | 1:1 | 626 (397/229) | +5.27% | -15.61% | +24.74% | 1.04 | 24.91 | 2.00 | 0.29 | yes | 8% no, 10% no | FAIL |
| LTCUSD 15m | 1:10 | 115 (87/28) | +47.10% | +31.04% | +12.26% | 1.44 | 16.55 | 2.65 | 2.58 | no | 8% day 36, 10% day 103 | PASS |
| LTCUSD 15m | 1:5 | 115 (87/28) | +45.84% | +30.63% | +11.64% | 1.43 | 16.66 | 2.48 | 2.51 | no | 8% day 36, 10% day 103 | PASS |
| LTCUSD 15m | 1:2 | 115 (87/28) | +40.13% | +27.88% | +9.58% | 1.51 | 12.67 | 1.47 | 2.20 | no | 8% day 36, 10% day 106 | PASS |
| LTCUSD 15m | 1:1 | 115 (87/28) | +23.63% | +15.56% | +6.98% | 1.54 | 8.78 | 1.09 | 1.29 | no | 8% day 123, 10% day 167 | PASS |
| LTCUSD 60m | 1:10 | 20 (15/5) | +10.04% | +7.21% | +2.63% | 1.76 | 4.52 | 1.15 | 0.55 | no | 8% day 1149, 10% day 1786 | PASS |
| LTCUSD 60m | 1:5 | 20 (15/5) | +10.01% | +7.18% | +2.63% | 1.76 | 4.52 | 1.15 | 0.55 | no | 8% day 1149, 10% day 1786 | PASS |
| LTCUSD 60m | 1:2 | 20 (15/5) | +7.07% | +4.32% | +2.63% | 1.54 | 4.52 | 1.15 | 0.39 | no | 8% no, 10% no | PASS |
| LTCUSD 60m | 1:1 | 20 (15/5) | +3.89% | +0.97% | +2.90% | 1.34 | 4.22 | 1.07 | 0.21 | no | 8% no, 10% no | PASS |

**Read-out:** LTCUSD 5m: lower leverage cuts DD (52.58% at 1:10 -> 49.90% 1:5 -> 37.33% 1:2 -> 24.91% 1:1) but IS stays negative at every level (-17.99 / -21.96 / -21.81 / -15.61%) and static 12% breach remains; reject. LTCUSD 15m: all levels positive and pass static 12%; at 1:1 Net falls to 23.63% but DD is 8.78% (the only level below 12% trailing; 1:2 DD 12.67% and 1:10 DD 16.55% exceed trailing 12%). LTCUSD 60m: 1:10 and 1:5 nearly identical (10.04% vs 10.01%); 1:2/1:1 reduce Net to 7.07%/3.89% and miss the 8% target. BRNUSD: uncapped = 1:20 (13.88%); forcing lower leverage under `no_weekend`: 1:10 9.18%, 1:5 11.76% (IS +1.58%, OOS +10.02%, DD 10.58%), 1:2 8.33% (IS +2.65%, DD 6.43%), 1:1 4.41% (DD 3.68%, no target); 1:5 best of the lower oil variants, but unfiltered/`skip_fri` at 1:20 remains better.

## 5. Walk-forward (rolling refit, no lookahead)

| Cell | Filter | Lev | Weeks traded | Distinct choices | Trades (IS/OOS) | Net % | IS % | OOS % | PF | WR % | Max DD % | Avg Daily $ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LTCUSD 5m | no_weekend | 1:10 | 189/261 | 23 (top 36w: tgt=opposing_adx=20_opp=2) | 572 (304/268) | +311.15% | +66.77% | +146.54% | 1.33 | 41.08 | 25.47 | 17.04 |
| LTCUSD 15m | no_weekend | 1:10 | 93/261 | 27 (top 28w: tgt=3R_adx=20_opp=4) | 126 (88/38) | +55.74% | +35.15% | +15.23% | 1.52 | 44.44 | 11.77 | 3.05 |
| LTCUSD 60m | no_weekend | 1:10 | 8/261 | 8 (top 27w: tgt=1R_adx=20_opp=2) | 10 (10/0) | +7.01% | +7.01% | +0.00% | 2.63 | 60.00 | 1.07 | 0.38 |
| BRNUSD 15m | no_weekend | 1:20 | 49/261 | 18 (top 41w: tgt=2R_adx=30_opp=2) | 58 (42/16) | +8.40% | +3.04% | +5.20% | 1.18 | 41.38 | 11.74 | 0.46 |

- **LTCUSD 5m:** WF Net +311.15% (IS +66.77%, OOS +146.54%), 572 (304/268) trades, PF 1.33, DD 25.47%, 23 candidates chosen. WF looks strong (+311.15%) but fixed filtered is IS-negative and fails prop; selection bias, not a rescue.
- **LTCUSD 15m:** WF Net +55.74% (IS +35.15%, OOS +15.23%), 126 (88/38) trades, PF 1.52, DD 11.77%, 27 candidates chosen. Strongest validation (above fixed Net 47.10%, OOS positive, DD <12%).
- **LTCUSD 60m:** WF Net +7.01% (IS +7.01%, OOS +0.00%), 10 (10/0) trades, PF 2.63, DD 1.07%, 8 candidates chosen. Only 10 trades and 0 OOS trades; too thin to validate.
- **BRNUSD 15m:** WF Net +8.40% (IS +3.04%, OOS +5.20%), 58 (42/16) trades, PF 1.18, DD 11.74%, 18 candidates chosen. Positive in both IS/OOS but modest; fixed strict base is IS-negative; fixed skip_fri not separately WF-tested.

## 6. Monte Carlo (1,000 resamples)

| Cell | Scenario | Trades | P(breach 12%) % | P(pass 8%) % | P(pass 10%) % | Net p05 % | Net p50 % | Net p95 % | P(net > 0) % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LTCUSD 5m | all @ 1:10 | 899 | 30.3 | 69.7 | 69.7 | +92.45% | +457.10% | +1,442.26% | 99.7 |
| LTCUSD 5m | no_weekend @ 1:10 | 626 | 41.0 | 59.0 | 59.0 | -6.53% | +127.42% | +431.18% | 93.6 |
| LTCUSD 15m | all @ 1:10 | 165 | 15.0 | 85.0 | 84.5 | +0.98% | +51.21% | +129.71% | 95.6 |
| LTCUSD 15m | no_weekend @ 1:10 | 115 | 7.3 | 92.2 | 92.2 | +5.22% | +48.98% | +113.42% | 96.6 |
| LTCUSD 15m | skip_fri @ 1:10 | 89 | 3.6 | 96.1 | 95.8 | +9.11% | +46.60% | +97.09% | 99.1 |
| LTCUSD 60m | all @ 1:10 | 24 | 1.3 | 65.8 | 57.0 | -5.99% | +9.49% | +28.48% | 85.9 |
| LTCUSD 60m | no_weekend @ 1:10 | 20 | 0.6 | 67.0 | 58.2 | -5.55% | +9.81% | +27.99% | 86.4 |
| BRNUSD 15m | all uncapped | 65 | 13.9 | 77.9 | 74.1 | -10.72% | +12.79% | +46.12% | 79.3 |
| BRNUSD 15m | no_weekend @ 1:20 | 65 | 18.7 | 71.6 | 67.2 | -13.72% | +9.23% | +41.76% | 71.8 |
| BRNUSD 15m | skip_fri @ 1:20 | 50 | 9.7 | 76.1 | 70.2 | -10.21% | +12.37% | +42.89% | 79.8 |

- LTCUSD 5m: filtered breach rises 30.3% -> 41.0%, pass 8% falls 69.7% -> 59.0%, p05 -6.53%; reject.
- LTCUSD 15m: filtered breach 15.0% -> 7.3%, pass 8% 85.0% -> 92.2%, p05 +5.22%; `skip_fri` breach 3.6%, pass 8% 96.1%.
- LTCUSD 60m: breach 0.6% but pass 8% only 67.0%, p05 -5.55%; small-sample uncertainty.
- BRNUSD 15m: strict no_weekend worsens breach 13.9% -> 18.7% and pass 8% 77.9% -> 71.6%; `skip_fri` is better: breach 9.7%, pass 8% 76.1%, pass 10% 70.2%.

## 7. Parameter stability and overfitting assessment

One-at-a-time variants around the strict base (ADX 25, opp 3, 3R, fresh, `no_weekend`, SGB cap). `Both+` = IS sum R > 0 and OOS sum R > 0. Full 15-variant detail: `results/snd_ltc_brn_stability.csv`.

| Cell | Variants | Both+ | IS+ | OOS+ | IS sum R range | OOS sum R range | Both+ variants |
| --- | --- | --- | --- | --- | --- | --- | --- |
| LTCUSD 5m | 15 | 6 | 6 | 13 | -31.23..+13.66R | -22.73..+104.92R | adx20, adx30, opp2, opp4, skip_mon, skip_fri_mon |
| LTCUSD 15m | 15 | 13 | 15 | 13 | +5.92..+41.97R | -5.35..+18.84R | base, adx20, opp2, opp4, target_1R, target_2R, target_opposing, target_mom, fresh_any, no_weekend_entries_only, skip_fri, skip_mon, skip_fri_mon |
| LTCUSD 60m | 15 | 12 | 13 | 14 | -4.29..+12.19R | -0.24..+7.49R | base, adx20, opp2, opp4, target_1R, target_2R, target_mom, fresh_any, no_weekend_entries_only, skip_fri, skip_mon, skip_fri_mon |
| BRNUSD 15m | 15 | 7 | 7 | 14 | -11.67..+11.50R | -1.29..+14.15R | adx30, opp2, target_2R, no_weekend_entries_only, skip_fri, skip_mon, skip_fri_mon |

**Overfitting scorecard (strict primary):** criteria = positive IS and OOS, pass SGB rules, >=30 trades with >=10 IS and >=10 OOS, stability >=8/15 both-positive.

| Cell | Trades (IS/OOS) | IS % | OOS % | IS+ | OOS+ | WF Net % (IS/OOS) | Stability | SGB prop | Sample OK | Trailing DD <12% | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LTCUSD 5m | 626 (397/229) | -17.99% | +160.52% | no | yes | +311.15% (+66.77/+146.54) | 6/15 | FAIL | yes | above 12% | REJECTED |
| LTCUSD 15m | 115 (87/28) | +31.04% | +12.26% | yes | yes | +55.74% (+35.15/+15.23) | 13/15 | PASS | yes | above 12% | SURVIVES |
| LTCUSD 60m | 20 (15/5) | +7.21% | +2.63% | yes | yes | +7.01% (+7.01/+0.00) | 12/15 | PASS | no | below 12% | PASSES RULES, SAMPLE TOO SMALL |
| BRNUSD 15m | 65 (50/15) | -1.42% | +11.77% | no | yes | +8.40% (+3.04/+5.20) | 7/15 | PASS | yes | below 12% | REJECTED |

**How many survive: 1/4 under the strict rule.** LTCUSD 15m passes all criteria (13/15 stable; IS positive in 15/15). LTCUSD 60m passes edge/prop/stability (12/15) but fails sample size (20 trades; 5 OOS; 0 WF OOS). BRNUSD 15m fails strict IS and stability (7/15), but its `no_weekend_entries_only`, `skip_fri`, `skip_mon`, `skip_fri_mon`, ADX30, opp2 and 2R variants are both-positive; skip_fri is the watchlist variant. LTCUSD 5m fails IS (positive in 6/15; base -8.76R) and prop; OOS is positive in 13/15 but unstable. Selection bias from the 9-cell grid and small OOS counts (28 for LTCUSD 15m; 15 for BRN; 5 for LTCUSD 60m) remain; treat LTCUSD 15m as a forward-test go, not live allocation. If SGB's 12% is trailing, LTCUSD 15m 1:10 fails (DD 16.55%); 1:1 is the fallback (DD 8.78%, IS +15.56%, OOS +6.98%, Net +23.63%).

## 8. SGB prop check

All trades hold at least one full bar (5m/15m/60m), so 0 trades are held <30s and tick profit share is 0.00% everywhere; the tick rule passes trivially. Confirm the exact SGB definition with Arian.

| Cell | Scenario | Role | Worst daily % | 5% daily | Max DD % | Min equity | 12% static | Tick % | Tick pass | Weekend entries | Targets (days) | Overall |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LTCUSD 5m | no_weekend @ 1:10 | primary | 5.65 | FAIL | 52.58 | $5,059.27 | FAIL | 0.00 | PASS | 0 | 8% day 1349, 10% day 1349 | FAIL |
| LTCUSD 15m | no_weekend @ 1:10 | primary | 2.65 | PASS | 16.55 | $9,997.22 | PASS | 0.00 | PASS | 0 | 8% day 36, 10% day 103 | PASS |
| LTCUSD 15m | no_weekend @ 1:1 | fallback if trailing 12% | 1.09 | PASS | 8.78 | $9,997.80 | PASS | 0.00 | PASS | 0 | 8% day 123, 10% day 167 | PASS |
| LTCUSD 60m | no_weekend @ 1:10 | primary | 1.15 | PASS | 4.52 | $9,591.90 | PASS | 0.00 | PASS | 0 | 8% day 1149, 10% day 1786 | PASS |
| BRNUSD 15m | no_weekend @ 1:20 | strict primary | 2.35 | PASS | 11.82 | $9,410.22 | PASS | 0.00 | PASS | 0 | 8% day 748, 10% day 1744 | PASS |
| BRNUSD 15m | skip_fri @ 1:20 | best oil filter | 2.35 | PASS | 10.48 | $9,779.61 | PASS | 0.00 | PASS | 0 | 8% day 425, 10% day 678 | PASS |
| BRNUSD 15m | all @ 1:20 | unfiltered oil | 2.35 | PASS | 11.70 | $9,410.22 | PASS | 0.00 | PASS | 0 | 8% day 748, 10% day 1527 | PASS |

- **LTCUSD 15m (1:10):** daily 2.65%, min equity $9,997.22, DD 16.55%, 0 weekend entries, tick 0%, targets day 36 / day 103. Passes static 12%; under trailing 12% it fails. **1:1 fallback:** daily 1.09%, min $9,997.80, DD 8.78%, targets day 123 / day 167, passes both interpretations.
- **LTCUSD 60m (1:10):** daily 1.15%, min $9,591.90, DD 4.52%, targets day 1149 / day 1786, passes all rules; sample is the issue.
- **LTCUSD 5m (1:10):** daily 5.65% (FAIL 5%), min $5,059.27 (FAIL static 12%), DD 52.58%, fails at every leverage (1:1 min still $7,582.96).
- **BRNUSD 15m:** strict no_weekend passes all rules (daily 2.35%, min $9,410.22, DD 11.82%, targets day 748 / day 1744); skip_fri (daily 2.35%, min $9,779.61, DD 10.48%, day 425 / day 678) and unfiltered (day 748 / day 1527) also pass. BRN has no crypto weekend restriction.

## 9. Files and reproduction

`python/snd_ltc_brn_engine.py` (detailed simulator), `python/run_snd_ltc_brn.py` (all runs, ~20s), `python/make_report_snd_ltc_brn.py` (this report), `results/snd_ltc_brn_main.csv` (34 scenarios), `snd_ltc_brn_mc.csv` (34), `snd_ltc_brn_walkforward.csv` (4), `snd_ltc_brn_stability.csv` (60), `snd_ltc_brn_trades_primary.csv` (826), `snd_ltc_brn_manifest.json`. Run: `python3 python/run_snd_ltc_brn.py && python3 python/make_report_snd_ltc_brn.py`.

## 10. خلاصه فارسی

**روش:** همان ۴ سلول دموی گزارش ۹ سلولی (`setforget_fresh` + `fresh_adx25_opp3` + `fixed_3R`، سشن all)، همان داده/هزینه‌ها/تقسیم (IS تا ۲۰۲۴-۰۶-۳۰، OOS از ۲۰۲۴-۰۷-۰۱ تا پایان داده). روز معاملاتی ۰۰:۰۰ UTC؛ آخر هفته شنبه/یکشنبه UTC. قاعده سخت‌گیرانه `no_weekend`: ورود جدید در شنبه/یکشنبه ممنوع و هر پوزیشن باز حداکثر در آخرین کندل قبل از شنبه ۰۰:۰۰ UTC (عملاً جمعه) بسته می‌شود. اهرم کریپتو ۱:۱۰ و نفت ۱:۲۰؛ برای LTC نسخه‌های ۱:۵/۱:۲/۱:۱ هم تست شد. **داده هر دو نماد تا ۲۰۲۵-۱۲-۳۰ است؛ کندلی برای ۲۰۲۵-۱۲-۳۱ وجود ندارد.** ریسک ۱٪ در هر معامله؛ اسپرد و سوآپ لحاظ شده.

**اعداد کلیدی هر سلول (فیلتر سخت‌گیرانه + سقف SGB):**
- **LTCUSD 5m:** 626 (397/229) معامله (IS/OOS)، سود خالص +113.66٪، PF 1.19، نرخ برد 35.46٪، حداکثر افت سرمایه 52.58٪، سود متوسط روزانه $6.22، آموزش -17.99٪، خارج نمونه +160.52٪، پراپ رد (۱۲٪ استاتیک)، مونت‌کارلو: breach ۱۲٪ = 41.0٪، عبور ۸٪ = 59.0٪، عبور ۱۰٪ = 59.0٪.
- **LTCUSD 15m:** 115 (87/28) معامله (IS/OOS)، سود خالص +47.10٪، PF 1.44، نرخ برد 39.13٪، حداکثر افت سرمایه 16.55٪، سود متوسط روزانه $2.58، آموزش +31.04٪، خارج نمونه +12.26٪، پراپ قبول (۱۲٪ استاتیک)، مونت‌کارلو: breach ۱۲٪ = 7.3٪، عبور ۸٪ = 92.2٪، عبور ۱۰٪ = 92.2٪.
- **LTCUSD 60m:** 20 (15/5) معامله (IS/OOS)، سود خالص +10.04٪، PF 1.76، نرخ برد 40.00٪، حداکثر افت سرمایه 4.52٪، سود متوسط روزانه $0.55، آموزش +7.21٪، خارج نمونه +2.63٪، پراپ قبول (۱۲٪ استاتیک)، مونت‌کارلو: breach ۱۲٪ = 0.6٪، عبور ۸٪ = 67.0٪، عبور ۱۰٪ = 58.2٪.
- **BRNUSD 15m:** 65 (50/15) معامله (IS/OOS)، سود خالص +10.18٪، PF 1.19، نرخ برد 35.38٪، حداکثر افت سرمایه 11.82٪، سود متوسط روزانه $0.56، آموزش -1.42٪، خارج نمونه +11.77٪، پراپ قبول (۱۲٪ استاتیک)، مونت‌کارلو: breach ۱۲٪ = 18.7٪، عبور ۸٪ = 71.6٪، عبور ۱۰٪ = 67.2٪.

- **LTCUSD 5m — رد:** حذف آخر هفته ۲۷۳ ورود را حذف می‌کند (۸۹۹ → ۶۲۶) و آموزش +20.29٪ → -17.99٪ (-8.76R) می‌شود؛ DD 52.58٪، breach ۱۲٪ و ۵٪ روزانه، پراپ رد. کاهش اهرم DD را تا 24.91٪ (۱:۱) کم می‌کند ولی IS منفی می‌ماند (-15.61٪) و breach استاتیک باقی است. پایداری 6/۱۵؛ مونت‌کارلو breach 41.0٪. **رد.**
- **LTCUSD 15m — تنها بازمانده با نمونه کافی:** ۱۶۵ → ۱۱۵ معامله؛ آموزش +39.50٪ → +31.04٪، OOS +8.43٪ → +12.26٪، PF 1.44، DD 16.55٪، پراپ استاتیک قبول (حداقل سرمایه $9,997.22، روزانه 2.65٪). واک‌فوروارد: +55.74٪ (IS +35.15٪ / OOS +15.23٪، 126 معامله، DD 11.77٪). پایداری 13/۱۵؛ مونت‌کارلو breach 7.3٪، عبور ۸٪ 92.2٪. **هشدار:** اگر ۱۲٪ پراپ trailing باشد، ۱:۱۰ (DD 16.55٪) و ۱:۲ (DD 12.67٪) رد می‌شوند؛ در آن حالت فقط ۱:۱ قبول است (DD 8.78٪، آموزش +15.56٪، OOS +6.98٪، سود +23.63٪، ۱۱۵ معامله، پراپ قبول).
- **LTCUSD 60m — پراپ قبول ولی نمونه کم:** ۲۴ → ۲۰ معامله (۱۵/۵)؛ سود +10.04٪، PF 1.76، DD 4.52٪، آموزش +7.21٪، OOS +2.63٪، پراپ قبول، پایداری 12/۱۵، مونت‌کارلو breach 0.6٪ و عبور ۸٪ 67.0٪. اما واک‌فوروارد فقط ۱۰ معامله و **صفر معامله OOS** دارد. فقط دمو با حجم خیلی کم؛ قابل استقرار نیست.
- **BRNUSD 15m — وابسته به قاعده نفت:** سقف ۱:۲۰ بی‌اثر است (بدون سقف = با سقف: ۶۵ معامله، سود +13.88٪، آموزش +1.89٪، OOS +11.77٪، DD 11.70٪، پراپ قبول). بستن اجباری جمعه به نفت ضرر می‌زند: آموزش +1.89٪ → -1.42٪، سود +10.18٪، مونت‌کارلو breach 18.7٪. بهترین فیلتر نفت `skip_fri` است: ۵۰ معامله (۳۹/۱۱)، سود +13.29٪، PF 1.31، DD 10.48٪، آموزش +8.06٪، OOS +4.84٪، پراپ قبول، مونت‌کارلو breach 9.7٪ و عبور ۸٪ 76.1٪. پایداری در حالت سخت‌گیرانه 7/۱۵؛ **کاندید دوم مشروط** اگر SGB نفت را مجبور به بستن جمعه نکند یا `skip_fri` را بپذیرد.

**جمع‌بندی:** با قاعده یکسان و سخت‌گیرانه، **1 از ۴** سلول از غربال کامل عبور می‌کند: **LTCUSD 15m**. از نظر قوانین ضرر پراپ **3 از ۴** قبول‌اند (LTCUSD 15m، LTCUSD 60m، BRNUSD 15m) ولی 60m به‌خاطر ۲۰ معامله و صفر OOS در واک‌فوروارد قابل استقرار نیست. LTCUSD 5m رد است. BRNUSD با `skip_fri` یا بدون بستن اجباری جمعه کاندید دوم مشروط است. کاهش اهرم فقط DD را کم می‌کند و IS منفی LTCUSD 5m را حل نمی‌کند؛ برای LTCUSD 15m اگر ۱۲٪ trailing باشد ۱:۱ لازم است. سقف ۱:۲۰ نفت بی‌اثر است.

**از آریان لازم است:**
1. منطقه زمانی سرور SGB و کات‌آف دقیق آخر هفته/جمعه؛ آیا روز معاملاتی ۰۰:۰۰ UTC است یا وقت سرور (UTC+2/+3)؟ آیا بستن اجباری جمعه برای نفت هم لازم است یا فقط کریپتو؟
2. تعریف دقیق ۱۲٪ و ۵٪: ۱۲٪ از موجودی اولیه ($10,000) یا از سقف شناور (trailing)؟ ۵٪ روزانه از ابتدای روز سرور یا سقف روز؟ افت شناور در ریست محاسبه می‌شود یا فقط معاملات بسته‌شده؟ این تعریف سرنوشت LTCUSD 15m در ۱:۱۰ را عوض می‌کند.
3. قانون tick-scalp ۲۰٪: آستانه دقیق چند ثانیه و مخرج (هدف ۸٪ یا کل سود) چیست؟ (در این استراتژی هیچ معامله زیر ۳۰ ثانیه نیست و سهم ۰٪ است.)
4. مشخصات نفت/کریپتو در SGB: آیا BRNUSD همان `brentcmdusd` است؟ اسپرد، سوآپ، کمیسیون، ساعات/تعطیلات و rollover نفت؛ حداقل فاصله استاپ/حجم.
5. حساب پراپ: اندازه ($10,000؟)، هدف ۸٪ یا ۱۰٪، یک/دو مرحله‌ای، محدودیت زمانی، حداکثر پوزیشن و قوانین خبری؛ تاریخ شروع دمو.
6. تأیید تناقض گزارش قبلی: جدول 2a / `snd_hyp_cells.csv` برای LTCUSD 5m مقدار +31.73٪/+333.40٪/+470.92٪ دارد، ولی جدول 1b و 2e همان گزارش +20.29٪/+323.03٪/+408.87٪؛ ما دومی را با دو موتور مستقل بازتولید کردیم. کدام مبناست؟

*Generated from `results/snd_ltc_brn_*.csv` and `snd_ltc_brn_manifest.json` (2026-12-23T01:26:04Z); all performance numbers are computed from those files.*
