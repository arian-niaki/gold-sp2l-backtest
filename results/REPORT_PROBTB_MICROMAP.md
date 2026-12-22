# Pro BTB & Micro MAP (Salehfxt) — Backtest Report

**Data / costs / split:** same 1-minute Dukascopy bid bars as the earlier stages (11 symbols, 2021-01-01..2025-12-30), resampled to 1m, 5m, 15m and 60m. Costs are identical to stage 1/2: half spread both sides, $4.20/lot round turn on EURUSD/XAUUSD/XAGUSD, 0.015% swap per day, 1:10 crypto leverage cap, $10,000 start per symbol/mode/config, stop trading below 5% of start equity. **Split:** IS 2021-01-01..2024-06-30, holdout 2024-07-01..2025-12-31. All ranking/selection uses IS only; holdout is reported and never used to choose.

**Plan risk used in the grid:** Pro BTB 0.5% per trade; Micro MAP 0.5% baseline plus a 0.25% sensitivity block. Plan 1 risk limits: daily stop after 2 losing trades or -1%, daily target +1.5%, weekly stop -3%, weekly target +4%. Plan 2 limits: max 4 trades/day, daily stop -3%, daily target +4%, weekly stop -6%, weekly target +8% — interpreted as **percent of equity** (the other reading, R multiples, is noted in the verdict).

**Iran time:** fixed UTC+3:30 (Iran stopped DST in 2022). Plan 1 windows 10:30-13:30 / 16:00-18:30 Iran = **07:00-10:00 / 12:30-15:00 UTC**. Plan 2 windows 10-12 / 16-18 Iran = **06:30-08:30 / 12:30-14:30 UTC**; the half-hour variant widens these to 06:00-09:00 / 12:00-15:00 UTC.

## 1. What is new vs the earlier BTB / SP2L study

The earlier stage 5 (`results/REPORT_BTB.md`, `pine/BTB_SP2L.pine`) already covered the **SP2L/break-retest-continuation view**: fractal swing break, strong break bar, retest, last-candle trigger, HTF trend, origin near swing/day extreme, clear path, sessions, 1R/3R/momentum targets, 1m/5m/15m, all 11 symbols — 85,536 grid backtests. Its pooled fixed-1R baseline lost **-6,672.0R IS / -303.0R holdout**, and its verdict was no robust edge (40 DSHUSD 5m rows flagged as leverage artifacts).

New in this study: (1) **Break-Even (BE) zones** = broken local candle high/low to the strong break candle close (imbalance/gap zone), with return and invalidation rules; (2) **3-push reversal confirmation** trigger; (3) **MTR condition** (a low that led to a higher high is broken for shorts; mirror for longs); (4) **H1/H2/H3 and L1/L2/L3 micro pullback counts** with reset after stop; (5) **pin-bar micro entries**; (6) **micro entry at a BE zone**, with a second signal allowed only while the protected high/low behind the zone is unswept; (7) **Iran time windows**, plan daily/weekly risk controls, max trades/day, 0.5%/0.25% risk sizing and gold 3-point target; (8) **combined 5m structure/BE/MTR -> 1m Micro MAP or SP2L trigger** and a 15m->5m secondary MTF. The SP2L trigger code itself reuses `btb_engine.gen_events`; the new part is its BE-zone/MTR/risk context and its use as a trigger inside the combined setup.

## 2. Rules as coded (`python/map_engine.py`, `python/map_sim.py`)

- **Completed bars only; no look-ahead.** Events are emitted at the confirming bar close and simulated from the next bar; intrabar exits check the stop first, then target/partial; gap fills use the open; one position at a time.

- **BE zone:** strong candle = range >= 1.0 ATR14 and body >= 55% of range (body >= 0.25 ATR). It must close beyond the prior 5-bar local high (long) / low (short). Long zone = [broken high, strong close]; short zone = [strong close, broken low]. Life: 2h on 1m, 8h on 5m, 16h on 15m, 48h on 60m; dead on a close 0.5 ATR through the far side. Return = first bar touching the zone.

- **Structure break / MTR:** structure = strong candle closes beyond the last confirmed fractal swing (S=3). Long MTR = the broken swing high was followed by a confirmed lower low vs the prior swing low; short mirror = broken swing low followed by a higher high.

- **Pro BTB triggers after return to the zone:** 3-push = at least 3 LH/LL bars (long) or HH/HL bars (short) in the 6 bars before a strong confirmation candle closing beyond the prior bar; entry at confirmation close, stop beyond the confirmation candle. SP2L = BTB break-retest-trigger event in the same zone/direction after the return (S=3, spike 1 ATR, retest window 12, leg lookback 8). Stop buffer 0.10 ATR. Targets: 3R, half at 2R then BE and rest at 3R, 2R, or half at 1R then BE and rest at 2R for SP2L; gold also tested 3 USD fixed target.

- **Micro MAP:** strong candle (range >= 1 ATR, body >= 55% range) starts/extends a spike leg; opposite strong candle switches it. H entry = trigger when price takes the high of the latest LH/LL pullback candle in an up leg; L entry = mirror (HH/HL candle, take its low). Entry at trigger close, stop 0.10 ATR beyond the micro candle. H1/H2/H3 = 1 + consecutive micro entries stopped out; a target hit resets the count; after H3 stop reset. Pin bar = micro candle body <= 35% range and one shadow >= 2x the other (long: lower shadow >= 0.5 range; short mirror). Targets: RR2 on H1/H2 and L1/L2, RR3 on H3/L3 (grid also tests fixed 2R, 3R, half2R/3R). BE-zone entry = H/L trigger inside an active returned zone; first signal allowed, second only if the guard low/high behind the zone is still intact.

- **Sessions/filters:** Plan windows above; London 07:00-16:00 UTC; NY open 13:30-17:00; NY afternoon 17:00-21:00; skip Asia (<07:00); skip Friday; skip Monday. Trend = closed HTF EMA50 or HTF strict swing aligned with trade direction (HTF 15m on 1m; 60m on 5m/15m; 4h on 60m). Spike filter = event spike feature >= 1.2 / 1.8 / 2.0 ATR. Structure/MTR require the zone flags. Max trades/day 2 (Pro) or 4 (Micro); risk controls as above.

## 3. Configurations and coverage

| Plan / mode | Timeframes | Symbols | Backtests |
|---|---|---:|---:|
| Pro BTB single-TF | 1m, 5m, 15m, 60m | 11 | 54084 |
| Pro BTB MTF | 5m zones -> 1m trigger | 11 | 13521 |
| Micro MAP single-TF | 1m, 5m, 15m, 60m | 11 | 80960 |
| Combined 5m->1m | 5m zones -> 1m Micro/SP2L | 11 | 20064 |
| Combined 15m->5m | 15m zones -> 5m Micro/SP2L (staged grid) | 11 | 3696 |
| **Total** | | | **172325** |

The grid has three blocks: (a) staged one-factor and plan-rule filter sets; (b) trend (3) x session x structure/MTR (4) interaction; (c) risk-size sensitivity for Micro (0.25%/0.5%). Unique configurations per pair/mode are deduplicated before simulation. Total **172325 backtests**, of which **156685** are non-DSHUSD and **15640** DSHUSD. DSHUSD is excluded from pooled rows and conclusions because its extreme compounding at the 1:10 leverage cap is an artifact (top DSH row shows IS > +338,000,000% with 80.8% DD, holdout -57.6%).

## 4. Baseline results (full tables in the appendix)

Full per-symbol/per-timeframe raw baseline tables (Pro BTB single-TF 1m/5m/15m/60m + MTF 5m>1m, Micro MAP 1m/5m/15m/60m, and combined 5m>1m with named pin/SP2L detail) are in **`results/REPORT_PROBTB_MICROMAP_TABLES.md`**. Short version: raw Pro BTB loses on 1m/5m/MTF on all symbols, with only a few 15m/60m cells positive (e.g. DAXEUR 60m +7.6% IS / +5.4% HO; XAUUSD 15m -26.2% / +7.8%); raw Micro MAP loses and usually hits the 5% ruin floor on 1m-15m for every symbol, with 60m still negative for most names. Combined raw 5m>1m is negative on every symbol. Plan-rule rows for named instruments are in section 6.



## 5. Filter tests (pooled sum R over 10 non-DSH symbols)

Columns: Pro 5m (entry any, half2R/3R), Pro MTF 5m->1m, Micro 5m (entry any, target auto), Combined 5m->1m (any@zone, target auto). Each cell is IS R / holdout R. Raw and every single-filter row exclude DSHUSD.

| Filter | Pro 5m | Pro MTF | Micro 5m | Combined |
|---|---:|---:|---:|---:|
| base | -2535.6 / -675.3 | -5836.4 / 0.0 | -11829.7 / 0.0 | -5965.1 / 0.0 |
| trend EMA | -3052.0 / -537.1 | -5840.7 / 0.0 | -11829.3 / 0.0 | -5962.9 / 0.0 |
| trend strict | -2546.4 / -425.9 | -5637.1 / -130.5 | -11751.1 / -63.1 | -5970.7 / 0.0 |
| structure | -2059.4 / -639.8 | -5833.0 / -8.2 | -11828.7 / 0.0 | -5959.6 / 0.0 |
| MTR | -1905.8 / -937.1 | -5702.0 / -155.2 | -11821.1 / 0.0 | -5986.1 / 0.0 |
| structure+MTR | -1266.6 / -464.8 | -5082.5 / -381.4 | -10606.2 / -600.1 | -5960.8 / 0.0 |
| spike >=1.2 ATR | -4320.9 / -777.1 | -5795.7 / -69.8 | -11824.6 / 0.0 | -5967.6 / 0.0 |
| plan windows | -1608.8 / -712.8 | -4998.4 / -320.5 | -11016.5 / -631.7 | -5956.0 / 0.0 |
| plan half-hour | — | — | -11707.2 / -91.3 | -5966.1 / 0.0 |
| risk controls | -3017.9 / -790.7 | -5470.6 / -399.0 | -11834.9 / 0.0 | -5954.9 / 0.0 |
| plan rules | -428.4 / -233.1 | -1852.6 / -708.4 | -10956.4 / -685.8 | -5957.1 / 0.0 |
| risk 0.25% (Micro) | — | — | -23781.7 / 0.0 | — |
| max trades/day | -3521.9 / -695.6 | -5641.2 / -255.9 | -11844.0 / 0.0 | -5960.9 / 0.0 |
| London | -1812.6 / -534.9 | -5155.3 / -260.6 | -11798.0 / 0.0 | -5966.7 / 0.0 |
| NY open | -594.9 / -141.7 | -3051.5 / -484.0 | -9080.4 / -1704.0 | -5940.1 / 0.0 |
| NY afternoon | -1611.8 / -769.6 | -4219.5 / -451.2 | -10531.6 / -1027.5 | -5965.1 / 0.0 |
| skip Asia | -2099.8 / -654.8 | -5746.3 / -75.2 | -11818.1 / 0.0 | -5963.6 / 0.0 |
| skip Friday | -2754.5 / -666.8 | -5845.3 / 0.0 | -11830.8 / 0.0 | -5968.5 / 0.0 |
| skip Monday | -2556.3 / -913.5 | -5841.8 / 0.0 | -11840.1 / 0.0 | -5957.5 / 0.0 |
| strict combo | -343.2 / -178.6 | -1683.2 / -562.3 | -6006.7 / -1907.7 | -5951.0 / 0.0 |

Pooled configuration groups: **11960** groups have at least 8 non-DSH symbols; **222** are IS-positive and **40** are positive in both IS and holdout. Of the IS-positive groups, **182** turn negative in holdout.


## 6. IS-selected results (holdout never used for selection)

**6a. Best pooled configuration per plan/mode by pooled IS sum R** (non-DSH symbols; nSym >= 8):

| Plan/mode | TF | Config | nSym | Trades | IS R | HO R | Both+ | Avg IS % | Avg HO % |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| pro | 15m | f=ix_t0_s5_sm2 e=3push t=3R tr=0 st=0 mt=1 sp=0 s=5 md=0 rk=0 rp=0.005 | 10 | 1484 | 81.5 | 25.3 | 5 | 3.9 | 1.1 |
| pro | 5m>1m | f=ix_t2_s6_sm3 e=3push t=3R tr=2 st=1 mt=1 sp=0 s=6 md=0 rk=0 rp=0.005 | 10 | 780 | -130.9 | -113.8 | 0 | -6.0 | -5.5 |
| micro | 60m | f=ix_t2_s2_sm3 e=pin t=half2R/3R tr=2 st=1 mt=1 sp=0 s=2 md=0 rk=0 rp=0.005 | 20 | 140 | 54.4 | -11.0 | 8 | 1.2 | -0.3 |
| combined | 5m>1m | f=ix_t2_s6_sm3 e=sp2l t=auto tr=2 st=1 mt=1 sp=0 s=6 md=0 rk=0 rp=0.005 | 10 | 1418 | -128.8 | -113.8 | 0 | -6.1 | -5.5 |
| combined | 15m>5m | f=ny_open e=sp2l t=3R tr=0 st=0 mt=0 sp=0 s=5 md=0 rk=0 rp=0.005 | 10 | 6168 | -155.6 | -120.2 | 1 | -6.1 | -5.2 |

**6b. Top 7 pooled configurations by IS sum R** (all five plan/modes pooled; holdout shown):

| Plan/mode/TF | Config (filter, entry/target, filters) | nSym | Tr | IS R | HO R | Both+ |
|---|---|---:|---:|---:|---:|---:|
| pro/pro 15m | f=ix_t0_s5_sm2 e=3push t=3R tr=0 st=0 mt=1 sp=0 s=5 md=0 rk=0 rp=0.005 | 10 | 1484 | 81.5 | 25.3 | 5 |
| pro/pro 15m | f=ix_t1_s5_sm2 e=3push t=3R tr=1 st=0 mt=1 sp=0 s=5 md=0 rk=0 rp=0.005 | 10 | 993 | 65.1 | -5.4 | 4 |
| pro/pro 15m | f=ix_t1_s5_sm1 e=3push t=3R tr=1 st=1 mt=0 sp=0 s=5 md=0 rk=0 rp=0.005 | 10 | 2012 | 64.4 | -88.2 | 3 |
| pro/pro 15m | f=ix_t1_s5_sm3 e=3push t=3R tr=1 st=1 mt=1 sp=0 s=5 md=0 rk=0 rp=0.005 | 10 | 689 | 62.8 | -0.2 | 5 |
| pro/pro 15m | f=ix_t0_s5_sm3 e=sp2l t=2R tr=0 st=1 mt=1 sp=0 s=5 md=0 rk=0 rp=0.005 | 10 | 2217 | 58.9 | -34.5 | 4 |
| micro/micro 60m | f=ix_t2_s2_sm3 e=pin t=half2R/3R tr=2 st=1 mt=1 sp=0 s=2 md=0 rk=0 rp=0.005 | 20 | 140 | 54.4 | -11.0 | 8 |
| pro/pro 15m | f=ix_t1_s5_sm1 e=3push t=half2R/3R tr=1 st=1 mt=0 sp=0 s=5 md=0 rk=0 rp=0.005 | 10 | 2017 | 54.0 | -63.8 | 3 |

**6c. Top 8 both-positive individual rows (>=100 trades, non-DSH) by IS sum R:**

| Symbol | Plan/mode/TF | Entry/target/filter | Trades | WR % | IS % | HO % | PF | DD % | IS R | HO R |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| NDXUSD | pro/pro 5m | any/3R ix_t1_s6_sm1 | 836 | 30.5 | 80.5 | 1.8 | 1.17 | 13.9 | 121.8 | 7.3 |
| SPXUSD | pro/pro 5m | sp2l/3R ix_t0_s5_sm1 | 776 | 31.1 | 74.4 | 1.7 | 1.17 | 25.7 | 116.0 | 5.0 |
| NDXUSD | pro/pro 5m | any/half2R/3R ix_t1_s6_sm1 | 854 | 38.6 | 60.3 | 5.3 | 1.17 | 14.3 | 98.7 | 11.6 |
| NDXUSD | pro/pro 5m | sp2l/3R ix_t1_s8_sm0 | 1409 | 28.5 | 56.9 | 1.7 | 1.08 | 25.1 | 98.2 | 6.7 |
| NDXUSD | combined/combined_15_5 15m>5m | sp2l/half2R/3R risk_plan | 1584 | 37.3 | 57.0 | 7.2 | 1.08 | 20.5 | 95.2 | 18.1 |
| NDXUSD | combined/combined_15_5 15m>5m | sp2l/half2R/3R max4 | 1586 | 37.4 | 57.0 | 8.1 | 1.09 | 19.8 | 95.2 | 19.9 |
| NDXUSD | combined/combined_15_5 15m>5m | sp2l/3R trend_ema | 1324 | 28.7 | 55.4 | 5.7 | 1.09 | 19.5 | 94.0 | 16.0 |
| NDXUSD | pro/pro 5m | any/2R ix_t1_s6_sm1 | 937 | 39.0 | 55.9 | 8.7 | 1.16 | 11.9 | 93.8 | 17.1 |

Both-positive with >=100 trades: **3179 of 156685 non-DSH rows (2.03%)**; adding the 100-trade floor and the very large grid, this is close to what multiple testing produces by chance. Both-positive rows cluster by mode/timeframe: Pro single-TF 15m (1103), Pro single-TF 60m (742), Micro 60m (495), Pro 5m (470), Micro 15m (114), Pro 1m (69), Pro MTF (69), Combined 15m->5m (64), Combined 5m->1m (41). The top both-positive rows are concentrated in NDXUSD and SPXUSD Pro 5m/15m and NDXUSD combined 15m->5m; they are hypotheses, not a diversified edge.


Plan-rule rows on named instruments: XAUUSD Pro 5m plan_rules = 602 trades, 34.6% WR, IS -23.1%, HO +8.9%, PF 0.91; Pro MTF 5m->1m plan_rules = 1139 trades, IS -53.1%, HO +0.6%; DJIUSD Pro 5m plan_rules = 668 trades, IS -17.5%, HO -19.8%; XAUUSD/DJIUSD Micro 5m plan_rules both ruin in IS. Micro 0.25% vs 0.5% risk sensitivity (non-DSH, baseline 1m/5m/15m/60m) remains negative in every timeframe; 0.25% reduces the speed of ruin but not the negative expectancy.

## 7. Honest verdict

1. **Both raw plans lose after real costs.** Pro BTB at 0.5% risk loses on both named instruments on 1m and 5m (e.g. XAUUSD 5m: -72.1% IS / -11.7% HO; DJIUSD 5m: -70.7% / -29.1%); 1m and MTF raw mostly hit the 5% ruin floor before holdout. Micro MAP raw loses and ruins on all four timeframes for both XAUUSD and DJIUSD. This is consistent with the earlier BTB/SP2L finding.

2. **The new structures do not create a broad edge.** Pooled filter tests are negative almost everywhere. Trend, structure, MTR, spike, session and risk filters reduce trade count and sometimes reduce the loss (e.g. Plan 1 plan windows and MTR improve pooled IS R vs base on Pro 5m, and plan_rules cuts XAUUSD Pro 5m IS loss to -23.1%), but they do not produce positive pooled holdout for the representative configs. Only 222 of 11,960 pooled config groups are IS-positive and 40 are positive in both periods; 182 of the IS-positive groups turn negative in holdout.

3. **A small set of cells survives both periods**, mainly NDXUSD/SPXUSD Pro 5m and 15m, and NDXUSD combined 15m->5m; a few Micro 60m rows also pass. The best both-positive row is NDXUSD Pro 5m (trend EMA, skip NY afternoon, structure, entry any, target 3R): 836 trades, +80.5% IS / +1.8% HO, PF 1.17, 13.9% DD. The holdout edge is tiny relative to IS and to the number of tests; treat these as candidates for forward testing only.

4. **Overfitting warning.** There are 172325 backtests; 2.0% of non-DSH rows are both-positive with >=100 trades, and only 40 of 11,960 pooled groups are both-positive. IS-best rows frequently turn negative in holdout (top IS rows include NDXUSD Pro 5m trend EMA +81.9% IS / -4.3% HO and SPXUSD Pro 5m NY open +80.5% IS / -4.5% HO). No configuration is robust across symbols and timeframes.

5. **DSHUSD artifact:** excluded from every pooled number. Example: Pro MTF 5m->1m max2 SP2L shows IS > +338,000,000% with 80.8% drawdown and -57.6% holdout at the 1:10 leverage cap; this is not a tradable result.

6. **Bottom line:** Pro BTB and Micro MAP are faithfully implemented and tested, but neither the single plans, the combined 5m->1m setup, the 15m/60m variants, nor the Iran/standard session and filter combinations give a stable positive edge after spread, commission and swap. Reading Plan 2 limits as R multiples instead of percent would only loosen the daily/weekly brakes at 0.5% risk (e.g. 3R = 1.5% daily loss), so it cannot turn the negative raw expectancy positive. The only defensible conclusion is negative; the few both-positive rows are overfit candidates, not evidence of a durable system.

## 8. Files and reproduce

- Code: `python/map_engine.py` (zones, triggers, MTR, micro counts, annotation), `python/map_sim.py` (Numba simulator with costs, stop-first, partials, daily/weekly limits), `python/run_map.py` (grid runner, parallel by symbol), `python/make_report_map.py` (this report).

- Pine v6 reference files: `pine/ProBTB_Salehfxt.pine`, `pine/MicroMAP_Salehfxt.pine`. They were **not compiled in TradingView here**; the Python engine is the source of truth.

- Reports: `results/REPORT_PROBTB_MICROMAP.md`, appendix `results/REPORT_PROBTB_MICROMAP_TABLES.md`. Compact results: `results/map_filter_summary.csv`, `results/map_pooled_selected.csv`, `results/map_both_positive.csv` (top 50), plus `results/_map_parts/` recreated by the runner (gitignored).

```bash
python3 python/run_map.py --workers 4   # all 11 symbols, about 5-6 min on 4 workers
python3 python/make_report_map.py       # rebuild report and compact CSVs
```

No source rule text (Sup.txt/Hhhh.txt) was supplied for these two plans; the rules above are implemented from the brief and are listed exactly so they can be checked.

