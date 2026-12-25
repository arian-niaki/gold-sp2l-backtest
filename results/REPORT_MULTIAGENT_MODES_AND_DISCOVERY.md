# Multi-Agent Decision Modes and Primitive Strategy Discovery

Date: 2026-12-24. Same chat, repo, data, costs and split as the prior 11-symbol study. Covers Part 1 (five decision modes on the same Stage C best configs, 44 cells), Part 2 (original primitive strategy discovery with full validation), the gap/outlier-cap rerun side by side with the bid-OHLC reference, and the fixed-contract comparison. English body; Persian summary at the end.

**Setup (unchanged):** Dukascopy 1m bid, 2021-01-01..2025-12-30; 11 symbols (NDXUSD, DJIUSD, ETHUSD, BRNUSD, XAUUSD, SPXUSD, DAXEUR, XAGUSD, DSHUSD, LTCUSD, EURUSD); 4 TFs (1m, 3m, 5m, 15m); IS 2021-01-01..2024-06-30 (1,277 d); locked holdout 2024-07-01..2025-12-31 (548 d); 1R = 1% risk, fractional units; prop gate 5% daily / 12% total DD on $10,000. No paper or broker forward test.

## 0. Headline answers

- **Best prop-adjusted mode: SCORE_THRESHOLD** (capped main table): most pass-both cells (15/44), most symbols with a pass (8/11), positive median holdout return (+1.4%), -9.7% holdout trades, mean DD 16.8% vs 18.4% for ROUTER_ONLY. ROUTER_ONLY keeps the highest raw holdout sum on passing cells (220.8% vs 210.8%): the gain is breadth, not tail return.
- **Do stricter modes help?** Partly. VETO_STRICT is the best risk/cost filter: -69.5% holdout trades, mean DD 7.5% vs 18.4%, 11/44 pass both. MAJORITY hurts (+12.8% trades, DD 21.6%, 12/44 pass). UNANIMITY cuts 79.3% of trades and DD to 6.1% but only 6/44 pass. Strict veto and score threshold help risk; majority and unanimity are too blunt.
- **Discovery survived:** 160 sampled configs/cell (7,040 total; 4,704 grid); 488 configs met IS validity in 41/44 cells. After locked holdout, 4-fold WF refit, MC 1,000, stability and verdicts: **0 ROBUST, 3 PROMISING, 7 WEAK, 31 FAIL_PROP_OOS, 3 NO_VALID_CONFIG**. Best: NDXUSD 5m (IS 46.5%, OOS 17.0%, PF 1.27, DD 6.7%, 123 OOS trades, WF 4/4, MC P12 0.23, P8 0.74).
- **Versus reuse-only:** best reuse Stage C cells still have higher returns (XAUUSD 5m OOS 32.6%, SPXUSD 15m 24.4%, DJIUSD 3m 23.7%) and the prior study had 3 ROBUST + 10 PROMISING vs discovery 0 ROBUST + 3 PROMISING. Discovery adds breadth (41 vs 31 valid cells) and one new strong cell.
- **Gap cap:** realized trade R clipped to **[-8R, +8R]** (8% of equity at 1% risk). 21/44 cells change, 12/44 routes change, 4 verdicts change (DJIUSD 1m PROMISING->FAIL_PROP_OOS, ETHUSD 1m NO_VALID->PROMISING, DAXEUR 1m NO_VALID->FAIL_PROP_OOS, DSHUSD 15m NO_VALID->FAIL_PROP_OOS). Reference rows stay in `results/multiagent/`; changed rows are labelled below.
- **Fixed contract:** repo lot_size, 1 lot/contract/signal, stated approximation; 19/44 cells pass OOS prop vs 15/44 reference Stage C OOS pass; 6/44 cells have median fixed risk > $100. XAUUSD 5m makes 59.1% OOS but DD 24.4%, so prop fails. This is a sizing comparison, not an order replay.

## 1. Conventions and rules

- **Reference:** bid-OHLC fills as prior study (`results/multiagent/`). Contains DSHUSD gap outliers up to about +/-195R; uncapped DSHUSD IS net reaches billions of percent by compounding.
- **Capped:** same data/costs/splits/engines, but each raw module trade R is clipped to [-8R, +8R] before portfolio simulation; same cap in discovery. 8R = 8% of equity at 1% risk. No cost, stop or target change.
- **Part 1 main table uses capped** so all modes share the same Stage C best configs without DSHUSD deciding thresholds. Reference-convention mode results are in section 2.4 and in `mode_results.csv` / `mode_summary.csv`.
- **Average daily profit** = net USD / calendar days (IS 1,277, OOS 548). Mode verdicts: PASS_PROP_OOS = IS-valid, positive IS net, >=30 OOS trades, positive OOS net, OOS prop pass; FAIL_PROP = IS risk gate fail; FAIL_IS = IS valid by risk gate but IS net <= 0 or IS prop fail; FAIL_PROP_OOS = OOS prop fail; WEAK/FAIL_OOS otherwise.

## 2. Part 1 - Decision modes

| Mode | Entry rule | Extra veto / threshold |
|---|---|---|
| ROUTER_ONLY | baseline: router score >= vote_min and risk gate OK | risk gate: recent window R not < -6, not last 4 all losses |
| MAJORITY | >=3 of 4 agents yes: research score > 0, factor vote > 0, session OK, risk gate OK | none |
| UNANIMITY | all 4 agents yes | none |
| SCORE_THRESHOLD | weighted score (desk + factor_weight*factor vote) >= threshold; threshold swept [-0.6..0.6] on IS only; risk gate kept | none |
| VETO_STRICT | baseline router eligibility | hard veto: stop day at 2% day loss; skip after >=3% prior-day loss; no trade after 8% peak DD; stop day after 2 losses; veto high-vol regime conflict |

### 2.1 Mode comparison (capped, all 44 cells)

ExDSH excludes DSHUSD, which still has pathological compounding under both conventions; pass counts include DSHUSD.

| Mode | Pass both /44 | Symbols | OOS sum ExDSH | Median OOS ExDSH | Mean OOS ExDSH | Mean OOS DD | Mean OOS trades | Total OOS trades | OOS trades vs router | Avg daily sum ExDSH |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ROUTER_ONLY | 14 | 7/11 | 156.9% | 0.10% | 3.92% | 18.4% | 168.3 | 7406 | 0.0% | 28.62 |
| MAJORITY | 12 | 6/11 | -88.2% | -0.14% | -2.21% | 21.6% | 189.9 | 8354 | 12.8% | -16.10 |
| UNANIMITY | 6 | 4/11 | 28.0% | 0.00% | 0.70% | 6.1% | 34.8 | 1532 | -79.3% | 5.10 |
| SCORE_THRESHOLD | 15 | 8/11 | 92.2% | 1.42% | 2.30% | 16.8% | 152.1 | 6691 | -9.7% | 16.82 |
| VETO_STRICT | 11 | 7/11 | 89.0% | -1.21% | 2.23% | 7.5% | 51.4 | 2261 | -69.5% | 16.24 |

Verdict counts: ROUTER_ONLY: FAIL_PROP 10, FAIL_PROP_OOS 20, PASS_PROP_OOS 14; MAJORITY: FAIL_PROP 25, FAIL_PROP_OOS 6, PASS_PROP_OOS 12, WEAK 1; UNANIMITY: FAIL_PROP 21, FAIL_PROP_OOS 14, PASS_PROP_OOS 6, WEAK 3; SCORE_THRESHOLD: FAIL_PROP 6, FAIL_PROP_OOS 22, PASS_PROP_OOS 15, WEAK 1; VETO_STRICT: FAIL_IS 7, FAIL_PROP 8, FAIL_PROP_OOS 18, PASS_PROP_OOS 11.

### 2.2 Trade-count effect and drawdown saved vs ROUTER_ONLY

| Mode | IS trades | OOS trades | OOS trade change | Mean OOS DD | DD change | Pass both |
|---|---:|---:|---:|---:|---:|---:|
| ROUTER_ONLY | 28874 | 7406 | 0.0% | 18.4% | 0.0 pts | 14 |
| MAJORITY | 29221 | 8354 | 12.8% | 21.6% | 3.2 pts | 12 |
| UNANIMITY | 4896 | 1532 | -79.3% | 6.1% | -12.3 pts | 6 |
| SCORE_THRESHOLD | 27358 | 6691 | -9.7% | 16.8% | -1.6 pts | 15 |
| VETO_STRICT | 4198 | 2261 | -69.5% | 7.5% | -10.9 pts | 11 |

VETO_STRICT saves most risk per retained pass (-69.5% trades, -10.9 DD pts, 11/44 pass both). UNANIMITY cuts 79.3% of trades and DD to 6.1% but only 6/44 pass. SCORE_THRESHOLD is the best compromise (15/44 pass, 8/11 symbols, -9.7% trades, -1.6 DD pts). MAJORITY is worse on every aggregate (+12.8% trades, +3.2 DD pts, 12/44 pass).

### 2.3 Per-symbol result (capped, pass both)

| Symbol | Modes passing both | Best passing cell by OOS | OOS net | OOS DD | OOS trades |
|---|---|---|---:|---:|---:|
| BRNUSD | ROUTER_ONLY, MAJORITY, SCORE_THRESHOLD, VETO_STRICT | MAJORITY 15m | 6.7% | 5.1% | 34 |
| DAXEUR | ROUTER_ONLY, MAJORITY, SCORE_THRESHOLD, VETO_STRICT | MAJORITY 5m | 20.7% | 6.4% | 77 |
| DJIUSD | ROUTER_ONLY, MAJORITY, SCORE_THRESHOLD, VETO_STRICT | ROUTER_ONLY 3m | 23.7% | 6.9% | 137 |
| DSHUSD | UNANIMITY | UNANIMITY 15m | 9.1% | 9.8% | 82 |
| ETHUSD | ROUTER_ONLY, MAJORITY, SCORE_THRESHOLD, VETO_STRICT | MAJORITY 15m | 33.5% | 11.7% | 139 |
| EURUSD | none | - | - | - | - |
| LTCUSD | SCORE_THRESHOLD | SCORE_THRESHOLD 5m | 5.9% | 4.2% | 86 |
| NDXUSD | ROUTER_ONLY, UNANIMITY, SCORE_THRESHOLD, VETO_STRICT | VETO_STRICT 5m | 12.7% | 8.1% | 64 |
| SPXUSD | ROUTER_ONLY, MAJORITY, UNANIMITY, SCORE_THRESHOLD, VETO_STRICT | MAJORITY 15m | 31.6% | 9.8% | 202 |
| XAGUSD | none | - | - | - | - |
| XAUUSD | ROUTER_ONLY, MAJORITY, UNANIMITY, SCORE_THRESHOLD, VETO_STRICT | ROUTER_ONLY 5m | 32.6% | 10.0% | 145 |

EURUSD and XAGUSD have no pass-both cell. DSHUSD passes only UNANIMITY 15m. SCORE_THRESHOLD is the only mode passing LTCUSD (5m, 15m).

### 2.4 Reference-convention mode summary (uncapped bid-OHLC)

Saved in `mode_results.csv` / `mode_summary.csv`. Pass-both cells: ROUTER_ONLY 14/44, MAJORITY 14/44, UNANIMITY 6/44, SCORE_THRESHOLD 17/44 (16 ExDSH), VETO_STRICT 13/44; OOS sum ExDSH: ROUTER_ONLY 93.3%, MAJORITY -84.6%, UNANIMITY 6.2%, SCORE_THRESHOLD 42.4%, VETO_STRICT 85.9%. Reference DSHUSD is extreme (ROUTER_ONLY 1m IS about 9e11%), so capped is the primary table.

### 2.5 Best mode cells (capped, PASS_PROP_OOS, by OOS net)

| Mode | Cell | IS net/PF/WR/DD/tr/avgD | OOS net/PF/WR/DD/tr/avgD |
|---|---|---|---|
| MAJORITY | ETHUSD 15m | 94.4%/1.49/45.3%/11.0%/287/7.39 | 33.5%/1.40/43.2%/11.7%/139/6.11 |
| ROUTER_ONLY | XAUUSD 5m | 53.3%/1.33/45.6%/8.1%/217/4.17 | 32.6%/1.33/42.8%/10.0%/145/5.95 |
| SCORE_THRESHOLD | XAUUSD 5m | 53.3%/1.33/45.6%/8.1%/217/4.17 | 32.6%/1.33/42.8%/10.0%/145/5.95 |

All 220 mode/cell rows with all fields and prop verdicts are in `mode_results_capped.csv` and `mode_results.csv`. Top cells plain: ETHUSD 15m MAJORITY (IS 94.4%, OOS 33.5%, PF 1.40, WR 43.2%, DD 11.7%, 139 trades, AvgD $6.11); XAUUSD 5m ROUTER_ONLY/SCORE_THRESHOLD (IS 53.3%, OOS 32.6%, PF 1.33, WR 42.8%, DD 10.0%, 145 trades, AvgD $5.95); SPXUSD 15m MAJORITY (IS 81.3%, OOS 31.6%, PF 1.28, WR 47.0%, DD 9.8%, 202 trades, AvgD $5.77). Also UNANIMITY XAUUSD 15m OOS 21.1%, DD 3.4%, PF 1.75, 64 trades; UNANIMITY DSHUSD 15m OOS 9.1%, 82 trades.

## 3. Gap / outlier cap side by side

Rule: realized trade R clipped to **[-8R, +8R]** (8% of equity at 1% risk). No entry/exit/cost/split change. Same rule in discovery.

Changed cells **21/44**; route changed **12/44**; verdict changed **4/44**. Reference verdicts: FAIL_PROP_OOS 17, NO_VALID_CONFIG 13, PROMISING 10, ROBUST 3, WEAK 1. Capped verdicts: FAIL_PROP_OOS 20, NO_VALID_CONFIG 10, PROMISING 10, ROBUST 3, WEAK 1.

| Cell | Route | IS ref -> cap | OOS ref -> cap | OOS tr | Verdict ref -> cap |
|---|---|---:|---:|---:|---|
| BRNUSD 1m | Y | 14.1% -> 13.9% | -1.0% -> -1.0% | 1->1 | FAIL_PROP_OOS -> FAIL_PROP_OOS |
| BRNUSD 3m | - | 62.6% -> 62.6% | -30.5% -> -31.7% | 142->140 | NO_VALID_CONFIG -> NO_VALID_CONFIG |
| BRNUSD 5m | - | 54.5% -> 52.3% | -19.7% -> -19.7% | 56->56 | FAIL_PROP_OOS -> FAIL_PROP_OOS |
| DAXEUR 15m | - | 60.2% -> 60.2% | 14.9% -> 20.1% | 116->127 | ROBUST -> ROBUST |
| DAXEUR 1m | Y | 80.1% -> 40.9% | -0.2% -> -9.9% | 155->99 | NO_VALID_CONFIG -> FAIL_PROP_OOS |
| DAXEUR 5m | - | 86.5% -> 86.5% | 15.3% -> 15.3% | 77->77 | PROMISING -> PROMISING |
| DJIUSD 1m | Y | 89.6% -> 81.4% | 2.8% -> -15.6% | 40->87 | PROMISING -> FAIL_PROP_OOS |
| DJIUSD 3m | - | 76.1% -> 74.4% | 23.7% -> 23.7% | 137->137 | PROMISING -> PROMISING |
| DJIUSD 5m | - | 76.1% -> 73.7% | 3.3% -> 5.6% | 50->48 | WEAK -> WEAK |
| DSHUSD 15m | Y | 1,334.2% -> 388.7% | -8.4% -> 0.9% | 143->227 | NO_VALID_CONFIG -> FAIL_PROP_OOS |
| DSHUSD 1m | Y | 903,223,676,158.8% -> 472,444,520,569.9% | -49.6% -> -76.3% | 325->548 | NO_VALID_CONFIG -> NO_VALID_CONFIG |
| DSHUSD 3m | Y | 12,635,018,317,230.1% -> 1,538,435.9% | 0.0% -> -67.3% | 0->503 | NO_VALID_CONFIG -> NO_VALID_CONFIG |
| DSHUSD 5m | Y | -100.0% -> 31,202.1% | 1.8% -> -79.0% | 53->720 | NO_VALID_CONFIG -> NO_VALID_CONFIG |
| ETHUSD 1m | Y | 76.9% -> 38.3% | 16.2% -> 17.9% | 59->44 | NO_VALID_CONFIG -> PROMISING |
| LTCUSD 15m | Y | 107.9% -> 92.6% | -20.4% -> -2.8% | 81->86 | FAIL_PROP_OOS -> FAIL_PROP_OOS |
| LTCUSD 1m | - | 301.4% -> 188.4% | -16.0% -> -15.4% | 53->32 | NO_VALID_CONFIG -> NO_VALID_CONFIG |
| LTCUSD 3m | Y | 138.6% -> 125.4% | -30.5% -> 18.6% | 1034->1000 | NO_VALID_CONFIG -> NO_VALID_CONFIG |
| LTCUSD 5m | Y | 491.7% -> 529.5% | 111.9% -> 127.2% | 584->825 | NO_VALID_CONFIG -> NO_VALID_CONFIG |
| SPXUSD 1m | - | 72.6% -> 67.8% | 9.2% -> 9.2% | 196->196 | PROMISING -> PROMISING |
| SPXUSD 3m | - | 91.7% -> 85.8% | 17.8% -> 14.0% | 136->156 | PROMISING -> PROMISING |
| XAUUSD 1m | Y | 18.3% -> 17.2% | -5.7% -> -0.8% | 8->39 | FAIL_PROP_OOS -> FAIL_PROP_OOS |

DSHUSD: all 4 TFs changed; cap removes single +/-195R outliers but 1m/3m/5m still compound to extreme IS (1m capped IS about 4.7e11%) because many gap sequences remain; both conventions fail prop there. DSHUSD 15m becomes IS-valid under cap (IS 388.7%, OOS 0.9%, 227 trades) but fails OOS prop. DSHUSD is kept in tables and never used to select a mode.

## 4. Fixed-contract comparison (repo lot_size convention)

**Assumption:** one lot/contract per signal using repo lot_size/leverage: lot_size 1 for indices, oil and crypto (NDXUSD, DJIUSD, SPXUSD, DAXEUR, BRNUSD, ETHUSD, DSHUSD, LTCUSD), 100 XAUUSD, 5,000 XAGUSD, 100,000 EURUSD; leverage 100x indices/metals/FX/oil, 10x crypto. Fixed PnL approximated as **lot_size * ATR14(entry) * R_trade** from reference uncapped 1%-risk trades; costs/swap are inside R and scale with it. No compounding, skipping, margin call or partial fills. ATR14 warm-up-filled. This is a sizing comparison, not exact replay. Median fixed risk > $100 means one lot usually risks more than the 1% budget.

Fixed OOS prop pass **19/44** (IS 40/44); reference Stage C fractional OOS pass 15/44; capped Stage C 14/44. Median fixed risk > $100 in: XAGUSD 3m ($135), XAGUSD 5m ($168), XAGUSD 15m ($423), XAUUSD 3m ($131), XAUUSD 5m ($156), XAUUSD 15m ($412).

| Symbol (5m) | Lot | Median fixed risk | Ref OOS | Fixed OOS | Fixed DD | Fixed OOS pass |
|---|---:|---:|---:|---:|---:|---|
| BRNUSD | 1 | $0.18 | -19.7% | -0.0% | 0.0% | False |
| DAXEUR | 1 | $13.92 | 15.3% | 2.8% | 0.8% | True |
| DJIUSD | 1 | $49.84 | 3.3% | 0.9% | 4.5% | True |
| DSHUSD | 1 | $0.58 | 1.8% | 0.0% | 0.0% | False |
| ETHUSD | 1 | $10.40 | 1.1% | 0.7% | 2.8% | True |
| EURUSD | 100,000 | $53.03 | -1.4% | -0.0% | 2.7% | False |
| LTCUSD | 1 | $0.30 | 111.9% | 0.3% | 0.1% | True |
| NDXUSD | 1 | $24.38 | -22.4% | -5.2% | 10.9% | False |
| SPXUSD | 1 | $5.86 | 20.1% | 1.4% | 0.8% | True |
| XAGUSD | 5,000 | $167.83 | -9.9% | -21.4% | 25.2% | False |
| XAUUSD | 100 | $155.57 | 32.6% | 59.1% | 24.4% | False |

Fixed 1 lot is smaller than 1%-risk size for indices/crypto (median risk $0.18-$50), so returns shrink; it is larger than $100 for XAUUSD/XAGUSD, making XAUUSD 5m +59.1% OOS with 24.4% DD (prop fail). Full 44 rows: `fixed_contract_comparison.csv`. DSHUSD fixed inherits uncapped gaps. Verify broker contract size, tick value, commission, swap and margin before relying on it.

## 5. Part 2 - Strategy discovery from primitives

New module `discovery.py` does not call existing module entry/exit code. Grid: 7 triggers x 4 trend contexts x 4 location filters x 3 volatility filters x 2 stop modes x 7 exits = **4,704**. Each cell uses a deterministic seeded random sample of **160 configs** (seed 20261224 + symbol index*100 + TF index). Configs are simulated once over the period and metrics sliced for IS, OOS and 4 WF windows; sample choice is data-independent; selection uses IS only. Minimum **30 IS trades**; same prop-aware ranking (IS-valid first, then score; fallback best net). Execution: signal at close b, entry open b+1, one position, 1% risk ($100 budget), fractional units, leverage cap, half spread + commission per side, 0.015%/day swap, R clipped to [-8R, +8R].

| Primitive | Options / exact rule |
|---|---|
| Entry trigger | breakout (close beyond prior 12-bar high/low +0.1 ATR); pullback (touch EMA20, close back); sweep_reversal (sweep prior 8-bar extreme, close back >0.5 ATR); fvg_retest (retest gap b-4..b-2 edge); inside_bar_break (break b-1 inside bar); vwap_cross (close crosses VWAP); momentum_candle (body >0.9 ATR and >60% range). Shorts mirror. |
| Trend | none; ema_stack (EMA20 > EMA50 and close > EMA20); slope (EMA20 vs 3 bars ago); daily_htf (prior UTC day trend >/<0). |
| Location | session_hl (close in top/bottom 20% of session range); prev_day_hl (close beyond prior day high/low); key_level_20 (close beyond prior 20-bar high/low); day_range_pos (close >=60% range long, <=40% short). |
| Volatility | atr_ratio (ATR14 / 20-bar mean in 0.8-1.5); day_atr (prior UTC day TR / 20-day mean TR in 0.6-1.4); range_compression (bar range <0.75 ATR14). |
| Stop | swing8 (8-bar low/high +/-0.1 ATR); atr1.5 (entry -/+1.5 ATR). |
| Exit | RR1.5/RR2/RR3 (target RR x stop distance); trailing2ATR (trail 2 ATR from best high/low); time8/time16 (close after 8/16 bars); session_close. |

Validation: locked holdout; 4-fold anchored WF refit (2022H2..2024H1; best of 160 configs re-ranked on train only, applied to next 6m); MC 1,000 resamples for P(12% breach), P(8% pass), P(10% pass); stability from 21 one-at-a-time neighbours (stable if >=60% positive IS and OOS and OOS net >0). Verdicts: NO_VALID_CONFIG if no IS-valid config; ROBUST if valid IS, positive IS/OOS, >=30 OOS trades, OOS prop pass, >=3/4 WF positive, stable, MC P12 <=0.50; PROMISING if positive OOS, >=30 trades, OOS prop pass and (>=2/4 WF or stable); FAIL_PROP_OOS if OOS prop fail; WEAK/FAIL_OOS otherwise.

### 5.1 Survival count

44 cells x 160 = **7,040 configs**; **488** met IS validity; **41/44 cells** had >=1 valid config (0-53 per cell); XAGUSD 1m/3m/5m had 0 (`NO_VALID_CONFIG`). Verdicts: **ROBUST 0**, **PROMISING 3**, **WEAK 7**, **FAIL_PROP_OOS 31**, **NO_VALID_CONFIG 3**. **3 discovered strategies passed the full gate** (PROMISING; none ROBUST). All three have the unstable-neighbours flag, so parameter stability is the main weakness.

### 5.2 Best discovered strategies (all non-fail cells)

| Cell | Verdict | IS net/PF/WR/DD/tr | OOS net/PF/WR/DD/tr | WF | MC P12/P8/P10 | Stability |
|---|---|---|---|---:|---|---:|
| NDXUSD 5m | PROMISING | 46.5%/1.24/50.5%/8.3%/327 | 16.98%/1.27/49.6%/6.7%/123 | 4/4 | 0.23/0.74/0.70 | 47.6% |
| DAXEUR 5m | PROMISING | 13.5%/1.22/55.9%/6.2%/143 | 3.13%/1.11/46.5%/6.2%/71 | 3/4 | 0.12/0.29/0.21 | 23.8% |
| ETHUSD 5m | PROMISING | 9.9%/1.12/45.8%/9.9%/144 | 0.07%/1.00/41.2%/8.5%/34 | 2/4 | 0.10/0.15/0.10 | 42.9% |
| SPXUSD 15m | WEAK | 30.5%/1.44/52.9%/6.1%/174 | 8.00%/1.21/51.0%/6.6%/100 | 1/4 | 0.11/0.50/0.42 | 57.1% |
| SPXUSD 1m | WEAK | 1.8%/1.24/44.7%/2.5%/47 | 5.37%/4.90/52.9%/0.6%/17 | 2/4 | 0.00/0.24/0.19 | 38.1% |
| DAXEUR 3m | WEAK | 16.4%/1.81/55.6%/4.2%/36 | 4.56%/1.67/50.0%/4.8%/12 | 1/4 | 0.00/0.22/0.20 | 47.6% |

### 5.3 Best discovered rules written out

- **NDXUSD 5m (PROMISING, AvgD $3.10):** `trigger=fvg_retest;trend=ema_stack;location=day_range_pos;vol=day_atr;stop=swing8;exit=RR2.0`.
  Rule: FVG retest entry (bullish gap low[b-2] > high[b-4], bar b trades into gap and closes above high[b-4]); EMA stack trend; close in trend-side 40% of session range; prior UTC day TR/20-day mean TR in 0.6-1.4; stop at 8-bar swing +/-0.1 ATR; target 2R.
- **DAXEUR 5m (PROMISING, AvgD $0.57):** `trigger=vwap_cross;trend=slope;location=day_range_pos;vol=range_compression;stop=swing8;exit=RR1.5`.
  Rule: VWAP cross entry; EMA20 slope over 3 bars agrees; close in trend-side 40% of session range; bar range < 0.75 ATR14; stop at 8-bar swing +/-0.1 ATR; target 1.5R.
- **ETHUSD 5m (PROMISING, AvgD $0.01):** `trigger=inside_bar_break;trend=daily_htf;location=session_hl;vol=range_compression;stop=swing8;exit=RR2.0`.
  Rule: inside-bar break entry (bar b-1 inside b-2, close beyond b-1 high/low); prior UTC day trend agrees; close in top/bottom 20% of session range; bar range < 0.75 ATR14; stop at 8-bar swing +/-0.1 ATR; target 2R.

Remaining WEAK cells (DAXEUR 3m, ETHUSD 3m, EURUSD 15m, XAUUSD 3m, DSHUSD 1m) are in `discovery_best.csv`. They are leads, not passed strategies.

### 5.4 Compare with best reuse-only cells

| Reuse-only reference cell | Verdict | IS net | OOS net | OOS PF | OOS DD | OOS tr | WF | MC P12 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| XAUUSD 5m | PROMISING | 53.3% | 32.6% | 1.33 | 10.0% | 145 | 0/4 | 0.47 |
| SPXUSD 15m | PROMISING | 63.0% | 24.4% | 1.34 | 6.2% | 134 | 1/4 | 0.18 |
| DJIUSD 3m | PROMISING | 76.1% | 23.7% | 1.52 | 6.9% | 137 | 1/4 | 0.03 |
| SPXUSD 5m | PROMISING | 92.2% | 20.1% | 1.24 | 8.0% | 225 | 2/4 | 0.30 |
| XAUUSD 15m | ROBUST | 95.1% | 18.3% | 1.25 | 7.2% | 141 | 3/4 | 0.34 |

| Metric | Reuse-only (reference) | Discovery (capped) |
|---|---:|---:|
| Valid IS cells | 31/44 | 41/44 |
| ROBUST / PROMISING / WEAK | 3 / 10 / 1 | 0 / 3 / 7 |
| FAIL_PROP_OOS / NO_VALID | 17 / 13 | 31 / 3 |
| Best OOS net | XAUUSD 5m 32.6% | NDXUSD 5m 17.0% |

**Plain answer:** discovery did not beat the best reuse-only cells on top-end return or robustness. Its best cell NDXUSD 5m (OOS 17.0%, WF 4/4) is below the top 5 reuse cells (32.6%, 24.4%, 23.7%, 20.1%, 18.3%). Its strength is breadth (41 vs 31 valid cells) and three new readable PROMISING rules; it is a complement, not a replacement for the best reuse routes.

## 6. Charts for top cells

Generated from full-period trade logs; red dotted line marks 2024-07-01 IS/OOS split where visible. Charts were generated automatically and were not visually inspected in this run.

*ETHUSD 15m - MAJORITY (capped)*
![ETHUSD 15m MAJORITY equity](multiagent_modes/charts/capmode_MAJORITY_ETHUSD_15m_equity.png)
![ETHUSD 15m MAJORITY drawdown](multiagent_modes/charts/capmode_MAJORITY_ETHUSD_15m_drawdown.png)
*XAUUSD 5m - ROUTER_ONLY (capped)*
![XAUUSD 5m ROUTER_ONLY equity](multiagent_modes/charts/capmode_ROUTER_ONLY_XAUUSD_5m_equity.png)
![XAUUSD 5m ROUTER_ONLY drawdown](multiagent_modes/charts/capmode_ROUTER_ONLY_XAUUSD_5m_drawdown.png)
*NDXUSD 5m - discovery best*
![NDXUSD 5m discovery equity](multiagent_modes/charts/disc_NDXUSD_5m_equity.png)
![NDXUSD 5m discovery drawdown](multiagent_modes/charts/disc_NDXUSD_5m_drawdown.png)
*DAXEUR 5m - discovery best*
![DAXEUR 5m discovery equity](multiagent_modes/charts/disc_DAXEUR_5m_equity.png)
![DAXEUR 5m discovery drawdown](multiagent_modes/charts/disc_DAXEUR_5m_drawdown.png)
*ETHUSD 5m - discovery best*
![ETHUSD 5m discovery equity](multiagent_modes/charts/disc_ETHUSD_5m_equity.png)
![ETHUSD 5m discovery drawdown](multiagent_modes/charts/disc_ETHUSD_5m_drawdown.png)

## 7. Limitations, files, needs from Arian

- Sandbox only: no installable framework, no broker/exchange paper access, no live orders; results are backtest + validation.
- Reference bid-OHLC stays unchanged in `results/multiagent/`; the +/-8R cap is a modeling choice. Tell me if you prefer a price/ATR-based fill cap.
- Discovery limits: 160 configs/cell is a random sample of 4,704; WF re-ranks the same 160 configs on each train (no new search per fold); stability = 21 one-at-a-time neighbours; no ROBUST and all 3 PROMISING have unstable neighbours. Treat as leads.
- Fixed contract: approximation `lot_size * ATR14_entry * R`, 1 lot/contract, no compounding/margin call; verify against your broker.
- Code: `python/multiagent/` (`modes.py`, `discovery.py`, `run_modes_discovery.py`, `capped_rerun.py`, `run_modes_capped.py`, `fixed_contract.py`, `make_report_modes_discovery.py`). Key CSVs are in `results/multiagent_modes/` (`mode_results_capped.csv`, `mode_summary_capped.csv`, `gap_cap_changed.csv`, `fixed_contract_comparison.csv`, `discovery_best.csv`, `discovery_mc.csv`, `discovery_walkforward.csv`, `discovery_stability.csv`, `mode_results.csv` + full states).
- **Need from Arian:** (1) confirm +/-8R cap or give preferred gap rule; (2) check fixed-contract assumptions against broker per symbol (contract size, tick value, commission, swap, margin); (3) decide whether DSHUSD stays in portfolio selection or is a stress cell only; (4) when ready for paper forward-testing, tell me the venue and I will prepare a checklist.

## خلاصه فارسی

- داده، هزینه‌ها و قوانین مثل مطالعه قبلی است. مرجع bid-OHLC در `results/multiagent/` است؛ قانون سقف گپ: R هر معامله به ±۸R محدود شد (۸٪ سرمایه در ریسک ۱٪). با آن ۲۱ سلول از ۴۴، ۱۲ مسیر و ۴ حکم تغییر کرد؛ ردیف‌های تغییرکرده مشخص‌اند. DSHUSD در ۱m/۳m/۵m هنوز IS غیرعادی و رد پراپ دارد.
- **بخش اول (capped):** برنده **SCORE_THRESHOLD** است: ۱۵ سلول از ۴۴ پاس، ۸ نماد از ۱۱، میانه OOS +۱.۴٪ و ۹.۷٪ معاملات کمتر. **VETO_STRICT** بهترین ریسک: ۶۹.۵٪ کاهش معاملات، میانگین DD ۷.۵٪ در برابر ۱۸.۴٪، ۱۱ پاس. MAJORITY بدتر (DD ۲۱.۶٪) و UNANIMITY خیلی سخت‌گیر (۶ پاس، ۷۹٪ کاهش). بهترین‌ها: ETHUSD 15m/MAJORITY (OOS 33.5٪، DD 11.7٪)؛ XAUUSD 5m/ROUTER_ONLY (OOS 32.6٪، DD 10.0٪)؛ SPXUSD 15m/MAJORITY (OOS 31.6٪، DD 9.8٪).
- **بخش دوم:** ۱۶۰ ترکیب در هر سلول (۷۰۴۰ در کل؛ ۴۸۸ معتبر در IS؛ ۴۱ سلول معتبر). نتیجه: **۰ ROBUST، ۳ PROMISING، ۷ WEAK، ۳۱ FAIL_PROP_OOS، ۳ NO_VALID_CONFIG**. فقط **۳ استراتژی** از گیت کامل رد شدند؛ هیچ‌کدام ROBUST نشد و هر سه پایداری همسایه ضعیف دارند. بهترین: NDXUSD 5m (OOS 17.0٪، PF 1.27، DD 6.7٪، WF ۴/۴) با `fvg_retest;ema_stack;day_range_pos;day_atr;swing8;RR2.0`؛ DAXEUR 5m (OOS 3.1٪) و ETHUSD 5m (OOS 0.1٪).
- **مقایسه و قرارداد ثابت:** بهترین سلول‌های قبلی بازده بالاتری دارند (XAUUSD 5m OOS ۳۲.۶٪ و ۱۰ PROMISING در برابر ۳). کشف تازه پوشش بهتری دارد (۴۱ در برابر ۳۱ سلول معتبر). با یک لات و تقریب `lot_size × ATR14 × R`، ۱۹ سلول از ۴۴ پراپ OOS را پاس می‌کنند؛ در ۶ سلول ریسک میانه بیش از ۱۰۰ دلار است؛ XAUUSD 5m با OOS ۵۹.۱٪ اما DD ۲۴.۴٪ رد می‌شود. این مقایسه اندازه پوزیشن است.
- **از آریان لازم است:** تأیید قانون ±۸R؛ بررسی قرارداد/تیک/کمیسیون/سواپ/مارجین با بروکر؛ تصمیم درباره DSHUSD؛ و برای paper forward بعداً venue. فعلاً همه‌چیز بک‌تست و اعتبارسنجی است.
