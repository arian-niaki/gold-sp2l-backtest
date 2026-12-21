# Fibo Retracement Backtest (11 symbols x 6 variants)

5-minute backtest of the Persian "استراتژی فیبو برگشتی" (Fibonacci pullback) rules on the 11-symbol report set:

`NDXUSD, DJIUSD, ETHUSD, BRNUSD, XAUUSD, SPXUSD, DAXEUR, XAGUSD, DSHUSD, LTCUSD, EURUSD`

Period: **2021-01-01 to 2025-12-30** (60 months). In-sample: Jan 2021-Jun 2024. Holdout: Jul 2024-Dec 2025.  
Data: Dukascopy 5-minute bid candles. One independent **$10,000** account per symbol and variant.

## Result in one line

**No symbol and no variant is profitable after costs.** 0 of 66 combinations have positive net return, profit factor above 1.00, positive in-sample return or positive holdout return.

- Least negative: **DJIUSD V2** — net **-58.84%**, 518 trades, win rate 80.5%, PF 0.63, max DD 63.32%, 22 positive / 38 losing months, in-sample -45.94%, holdout -23.87%.
- Highest profit factor: **DJIUSD V4** — PF 0.69 (net -99.88%).
- Lowest profit factor: **XAGUSD V2** — PF 0.20 (net -90.15%, 507 trades, 5/55 months). 21 of 66 combinations finish at about -100%.

Full results, long/short split, in-sample vs holdout, cost breakdown, the six variant definitions and all assumptions are in **[results/REPORT.md](results/REPORT.md)**. A Persian summary is at the end of that report.

## Second stage: filters, R:R models, weekly refit

Filters, exit/stop/lot-ratio variants and weekly rolling auto-optimization are in **[results/REPORT_FILTERS.md](results/REPORT_FILTERS.md)**. Short version: no filter, R:R case or filter combination is positive across the 11 symbols. Fixed 1R–3R targets with a 1:1 lot ratio roughly halve the pooled loss; the -0.414 all-units target is the worst. Weekly refit does not help on average. A few single-symbol cases are positive in both in-sample and holdout (DJIUSD V2 fixed_3R close, SPXUSD V4 `ny_open_only + divergence` fixed_3R hard, DAXEUR V4 `reaction_candle` fixed_1.5R hard, LTCUSD V2 `ny_open_only`), but they are selected from hundreds of alternatives and need forward testing.

```bash
npm run filters   # single filters, 594 rows
npm run rr        # R:R grid, 924 rows
npm run combos    # filter pairs/triples and filter x R:R, 1,936 rows
npm run weekly    # weekly rolling refit, 3 pools
npm run report:filters
# or all of the above:
npm run all:filters
```

## Third stage: AS Trade Indicator Scalp1 (ATR trailing stop), 1m/5m/15m/60m

Port of "AS Trade Indicator Scalp1" by williew1 (Pine v4, ATR(5) x 3.5 trailing stop) on 1-minute Dukascopy bid data for the same 11 symbols, 2021-01-01..2025-12-30, with 5m/15m/60m bars built from the 1m bars. Adds fixed R:R exits (1R, 1.5R, 2R, 3R, hard stop = entry trailing stop), break-even-after-1R variants, 13 filters, per-symbol ATR period (3..20) and multiplier (1.5..6) tuning, and a weekly rolling refit. Full report: **[results/REPORT_SCALP.md](results/REPORT_SCALP.md)**. Clean Python port: `python/scalp_strategy.py`; Pine v6 with R:R and filters exposed: `pine/AS_Trade_Scalp1_RR_Filters.pine`.

Short version: the default ATR(5) x 3.5 stop loses on every timeframe (pooled IS average -95% on 1m/5m, -85% on 15m, -46% on 60m). Fixed 2R-3R targets cut the pooled loss sharply on 5m-60m. Per-symbol tuning gives 8 of 44 symbol-timeframe pairs positive in both in-sample and holdout (DAXEUR 15m/60m, ETHUSD 60m, NDXUSD 15m, LTCUSD 15m/60m, DJIUSD 60m, XAUUSD 15m), out of 1,260 alternatives per pair, so treat them as hypotheses. No single filter or small combination improves the pooled holdout result. Weekly refit underperforms a single IS-picked candidate on average in every timeframe (only NDXUSD 60m rolling is positive in both periods).

```bash
bash scripts/download_1m.sh                  # 1m bid data -> data/raw1m/ (not committed, ~1.1 GB)
npm run scalp:data                           # results/scalp_data_summary.csv
npm run scalp:grid                           # 55,440 tuning backtests -> results/scalp_tuning.csv etc.
npm run scalp:filters                         # single filters and combos
npm run scalp:weekly                          # rolling weekly refit, 44 runs, 1,360 candidates each
npm run scalp:report                          # results/REPORT_SCALP.md
# or all at once (needs numpy and numba):
npm run scalp:all
```

Python requirements for the fast engine: `pip install numpy numba` (`python/scalp_strategy.py` uses only the standard library).

## Variants

| ID | Divergence | Target | Position blocking |
|---|---|---|---|
| V1 | no | simple | block until previous closes |
| V2 | RSI(14) regular | simple | allow overlap |
| V3 | no | simple | allow overlap |
| V4 | no | dual (50% at -0.414, 50% at -0.272) | block until previous closes |
| V5 | RSI(14) regular | dual | allow overlap |
| V6 | no | dual | allow overlap |

## Levels used

For a short setup (0 = swing high, 1 = swing low; mirrored for longs):

- Entry 1: **-0.272**, size 1
- Entry 2: **-0.618**, size 2 (2x entry 1)
- Target 1: **0** (when only entry 1 fills)
- Target 2: **-0.414** (when entry 2 fills; simple target exits all units)
- Dual target: 50% at **-0.414**, then stop moves to candle close beyond **-0.618**, remaining 50% at **-0.272**
- Stop: candle close beyond **-0.87** (short above / long below)
- Cancel: **0.786** retracement before entry 1

## Costs

- Spread: half on entry and half on exit of every leg.
- Commission: **$4.20 per lot round turn** for EURUSD (100k), XAUUSD (100 oz) and XAGUSD (5000 oz). Zero commission on indices, Brent and crypto.
- Swap/financing: **0.015% of notional per calendar day**, both directions.
- Crypto: leverage cap 1:10; weekend candles removed.
- EURUSD cost spec: 1.2 pips spread + $4.20 per lot round turn.

## Reproduce

Requires Node.js 20+ and network access for the data download.

```bash
npm install
npm run download      # downloads 11 x 5-minute Dukascopy CSV files into data/raw/
npm run backtest      # writes results/summary.csv, monthly_returns.csv, summary.json
```

`npm run all` runs the same backtest step.

## Files

| Path | Purpose |
|---|---|
| `src/config.mjs` | Symbols, cost specs, six variants, strategy parameters |
| `src/engine.mjs` | Data loader, ATR/RSI, pivot/fib signal generator, cost-aware simulator |
| `scripts/run_backtest.mjs` | Runs 11 symbols x 6 variants and writes the CSV/JSON results |
| `scripts/download_data.sh` | Re-downloads the 5-minute Dukascopy data |
| `results/REPORT.md` | Full report, assumptions, Persian summary |
| `results/summary.csv` | All 66 rows with net %, trades, win rate, PF, DD, months, long/short, IS/OOS, costs |
| `results/monthly_returns.csv` | Monthly returns for all 66 symbol-variant runs (generated locally by `npm run backtest`) |
| `results/summary.json` | Machine-readable summary and signal counts (generated locally by `npm run backtest`) |

## Notes and limitations

- The strategy wins most trades but has a negative payoff skew. The stop is executed at the **candle close** beyond -0.87, so overshoot makes average losses much larger than 1R. Win rates of 70-83% are not enough for this payoff, and costs make the loss larger. Gross P/L before spread, commission and swap is negative for every variant.
- When entry 2 and a target are both inside the same candle, the backtest assumes entry 2 fills and the target does not hit in that candle. This is a conservative path rule because 5-minute OHLC data does not give the intrabar sequence.
- The brief does not specify exact swing detection. The test uses 12-bar fractal pivots (1 hour each side), alternating swings, and a minimum swing size of 2 x ATR(14). A sensitivity check in the report shows negative results for 12/24/48/96-bar lookbacks on XAUUSD V1.

## Fourth stage: follow-up on the ATR scalp results (stage 2)

Full report: **[results/REPORT_SCALP2.md](results/REPORT_SCALP2.md)**. Same engine, data, costs and IS/holdout split as stage 1.

- **Full statistics** for the four named configs: DAXEUR 15m p20 x 3.5 `fixed_3R_be1R` (IS +131.3%, holdout +38.5%, 1,572 trades, WR 21.4%, PF 1.12, max daily DD 6.0%, max total DD 35.9%, 34 consecutive losses, 38/60 positive months), ETHUSD 60m p13 x 4 `trail` (+126.4% / +48.2%, 692 trades, WR 35.4%, PF 1.34, daily DD 9.9%, total DD 23.0%, 12 losses in a row, 37/60), DAXEUR 60m p10 x 1.5 `fixed_3R` (+80.9% / +29.1%, 45.5% DD, 23-loss streak, 35/60), NDXUSD 15m p20 x 6 `trail` (+63.6% / +49.4%, 53.4% DD, 14-loss streak, 31/60).
- **DXY on DAXEUR:** 17 DXY filters and 11 session filters alone plus all 187 pairs per config. DXY data: HistData.com UDX/USD 1-minute bid 2021-2025 (`data/extra/dxy_m1.csv`). The DAXEUR-DXY return correlation is only -0.10 (15m) / -0.11 (60m). No DXY filter improves IS sum R on either config. On 15m `skip_asia_before07` raises IS +131.3% -> +188.9% and holdout +38.5% -> +75.3%; on 60m `london_07_16` is the only single filter that raises IS (holdout about equal).
- **Dominance on ETHUSD:** ETH.D and BTC.D daily 00:00 UTC snapshots from the public CoinMarketCap web endpoint (`data/dominance_daily.csv`). 21 dominance filters x 13 session/day filters x all 273 pairs, on the best config of each ETHUSD timeframe plus the second 60m config. No dominance filter improves IS on any timeframe. Weekend trades are allowed in the baseline; `skip_weekend` lowers IS sum R on 60m, 15m and 5m. On 60m `skip_tue` raises IS but lowers holdout; on 15m `skip_fri` raises IS sum R and holdout stays slightly negative.
- **Volume Profile (range-based proxy from 1m bars, 48 bins, 70% value area):** 9 variants x 3 windows (UTC session, rolling 24h, rolling 96 bars) + 4 combos per window on 33 best configs (11 symbols x 5m/15m/60m). Every variant and combo lowers pooled IS sum R vs baseline (1,086.5R). On the 8 both-positive stage-1 configs only DJIUSD 60m `fixed_3R` improves both IS and holdout sum R (`r24/dist_poc_ge1`: 34.2 -> 41.1R IS, 9.4 -> 12.6R holdout, 139/44 trades). The `target_vaval` exit on DSHUSD 5m shows extreme compounding from position sizing at 1:10 leverage and loses ~98% in holdout: an artifact, not an edge.
- **Alternatives:** 3,296 full backtest runs in stage 2 (3,252 new filter/exit alternatives + 44 baselines/stat reruns); 61,332 with stage 1.

```bash
npm run scalp2:data     # download DXY 1m (HistData) and dominance (CoinMarketCap)
npm run scalp2:stats    # part 1 -> results/scalp2_stats.csv/.json
npm run scalp2:dax      # part 2 -> results/scalp2_dax.csv + summary
npm run scalp2:eth      # part 3 -> results/scalp2_eth.csv + summary
npm run scalp2:vp       # part 4 -> results/scalp2_vp.csv + summary (~7 min)
npm run scalp2:report   # results/REPORT_SCALP2.md
```

## Fifth stage: BTB / SP2L ("Break-To-Breakout", stage 3)

Full report: **[results/REPORT_BTB.md](results/REPORT_BTB.md)**. Same 1-minute Dukascopy bid data, costs and IS/holdout split (IS to 2024-06-30, holdout 2024-07-01..2025-12-31) on 11 symbols x 1m/5m/15m. Clean Python engine `python/btb_engine.py` (rules in its docstring and in the report); Pine v6 reference: `pine/BTB_SP2L.pine`.

- **Rules:** fractal swing high/low (S bars each side); strong spike bar (range >= spike_atr x ATR14, close beyond the level and the previous close) breaks the nearest confirmed swing high/low; retest of the broken level within a window (cancelled by a close beyond the level by invalid_atr x ATR14); trigger = first bar after the pullback low/high that breaks the previous candle high/low; entry at trigger close; stop behind the first-leg origin and pullback extreme minus a buffer; targets 1R, 3R, momentum 1R/3R or half at 1R + break-even then 3R. Momentum strong = ADX14 >= 25 with DI aligned, or leg >= 2 ATR with pullback <= 50% of the leg, or either.
- **Filters:** HTF trend (strict swing structure or EMA50; 1h on 1m, 4h on 5m/15m), first-leg origin near a prior swing extreme or previous day extreme within 1.0 or 0.5 ATR, clear path (no prior swing extreme between entry and the 1R target), and sessions (London, NY open, skip Asia, skip Friday, skip Monday).
- **Grid:** 3 structures x 8 targets x 3 HTF options x 3 origin options x 2 path options x 6 session options = 2,592 per symbol/timeframe; 85,536 backtests in total (146,868 with stages 1-2). Weekly auto-optimization: 864 candidates per symbol/timeframe, best on trailing 26 weeks traded in the next week (no look-ahead).
- **Key results:** the raw BTB setup loses after costs: fixed-1R baseline pooled IS sum R -6,672R and holdout -303R; 1/33 configs positive in IS. Filters cut the loss (best single setting `strict / near0.5 / clear`: IS -3,152R) but nothing is positive pooled. NY open is the strongest session filter (IS -885R vs -3,223R for all sessions with IS-best target). 4,181 of 85,536 grid configs are positive in both periods with >= 100 trades (4.9%, near chance); NDXUSD 1m/5m, SPXUSD 5m and DSHUSD 15m carry the top non-artifact rows (DSHUSD 5m rows show extreme 1:10 leverage compounding and are excluded), e.g. NDXUSD 1m `A_base fixed_3R clear ny_open` IS +185.9%, holdout +4.8%, 1,300 trades. Weekly refit: pooled IS -676R, holdout -761R; 1/33 both-positive. Verdict: no robust edge across the 11 symbols; the few both-positive cells are hypotheses only.

```bash
npm run btb:run      # full grid + weekly refit (~6 min) -> results/btb_grid.csv, btb_weekly.csv
npm run btb:report   # results/REPORT_BTB.md
```

## Sixth stage: Supply & Demand zones, set-and-forget, WOW, and custom MTF setups

Full report: **[results/REPORT_SND.md](results/REPORT_SND.md)**. Same 1-minute Dukascopy bid data, costs and IS/holdout split (IS to 2024-06-30, holdout 2024-07-01..2025-12-31) on 11 symbols x 1m/5m/15m/60m (44 symbol/timeframe pairs). The two source `.txt` texts were not in the repo; the rules were implemented from the detailed rule brief. Clean zone detector: `python/snd_zones.py`; event generators: `python/snd_events.py`; MTF annotation and simulator: `python/snd_engine.py`; runner: `python/run_snd.py`; report: `python/make_report_snd.py` + `python/snd_report_body.py`. Pine v6 references: `pine/SND_Zones_SetForget.pine` and `pine/SND_Custom_Sweep.pine` (not compiled in TradingView here; the Python engine is the source of truth).

- **Option 1 — taught setups (12):** set-and-forget fresh zone limit, engulf at zone, tested-zone confirmation, QM/MPL, SR flip, fakeout V1/V2/V3, CP continuation, WOW at an H4 zone, over-extension counter-trend, and momentum+location. Pooled taught setups: IS sum R -312,446.8R and holdout -34,004.6R; 167 of 3,168 rows are positive in both periods (5.3%, near chance). Only `momentum_location` is IS-positive (+792.3R) but it loses in holdout (-316.6R); `setforget_fresh` is -142.1R IS / +136.3R holdout. The few both-positive cells are mostly LTCUSD/DSHUSD at 1:10 leverage or one NDXUSD 5m fakeout case.
- **Option 2 — five custom setups:** `sweep_fresh_htf`, `bos_origin`, `nested_htf`, `sd_displacement`, `quality_continuation`, with 2 profiles x 3 HTF modes x 2 margin modes x 7 sessions x 6 targets. 110,880 backtests; 1,399 rows (1.3%) are positive in both periods with >=100 trades. Top rows are DSHUSD 5m leverage-compounding artifacts (excluded); next are DSHUSD 15m and LTCUSD 1m with high drawdown. No custom setup is positive pooled in both periods under its IS-best config.
- **Filters:** 17 setups x 24 filter settings x 2 targets x 2 sessions x 44 = 71,808 backtests. Freshness, departure, base count, width and ADX cut trades and losses; `fresh_adx25_opp3` on `setforget_fresh` is IS +3,217R / holdout +141R (15/44 IS+, 9/44 both), while `sd` alone is IS +9,291R / holdout -1,553R. No filter creates a broad edge.
- **Weekly refit:** 4 setups x 252 candidates x 44 = 44,352 candidate runs and 37,114 weekly selections. `setforget_fresh` is pooled IS +2,668R / holdout +205R, but without LTCUSD the holdout is -93R. 11 of 176 rows are positive in both periods.
- **Verdict:** no robust positive edge across the 11-symbol basket after real costs. The both-positive cells are research hypotheses only.

```bash
npm run snd:run        # Option 1 + Option 2 + filters + weekly -> results/snd_*.csv
npm run snd:combine    # merge part CSVs
npm run snd:report     # results/REPORT_SND.md and compact per-symbol CSVs
# or all at once:
npm run snd:all
```

Committed outputs: `results/REPORT_SND.md`, `results/snd_weekly.csv`, `results/snd_weekly_choices.json`, compact per-symbol tables (`snd_option1_symbols_a/b/c.csv`, `snd_option2_symbols_a/b.csv`) and small pooled/filter/HTF/session summaries. Large grids (`snd_option1.csv`, `snd_option2.csv`, `snd_filters.csv`) are gitignored and rebuilt by the runner.
