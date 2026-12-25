# Agent Teams on 11 Symbols x 4 Timeframes

**Five separate rule-based desks and one META team. IS-only search, locked holdout, full validation gate.**

## 0. Scope and honesty statement

These teams are **rule-based desks built from the repo primitives and named agent motifs** (setup research, factor/context confirmation, session/universe gate, risk gate). **No live LLM or GitHub agent stack was executed or backtested**; a live LLM-agent deployment is a separate deployment question and cannot be tested deterministically on this historical data. The numbers below are historical backtest results. They are **not a guarantee of monthly profit**; individual months can be negative. Every cell is reported, including `FAIL_PROP`, `FAIL_PROP_OOS`, `FAIL_IS`, `WEAK` and `NO_VALID_CONFIG`; no failed cell is hidden.

**Headline:** 264 team-cell rows (6 teams x 44 cells) were evaluated. **20 cells passed the validation gate** (3 `ROBUST`, 17 `PROMISING`). The `ROBUST` cell(s): **BREAKOUT NDXUSD 1m, BREAKOUT NDXUSD 3m, META NDXUSD 15m**. The best single-team pass cell is **BREAKOUT NDXUSD 3m** (IS 18.82%, OOS 19.00%); next is **PRICE_ACTION_SMC ETHUSD 15m** (OOS 13.42%).

## 1. Data, costs, split, sizing, fill

- Data: Dukascopy 1-minute bid, 2021-01-01..2025-12-30; 11 symbols (NDXUSD, DJIUSD, ETHUSD, BRNUSD, XAUUSD, SPXUSD, DAXEUR, XAGUSD, DSHUSD, LTCUSD, EURUSD) x 4 timeframes (1m, 3m, 5m, 15m) = 44 cells.
- In-sample (IS): 2021-01-01..2024-06-30. Locked holdout (OOS): 2024-07-01..2025-12-30. The holdout was not used for threshold, router, factor, module or weight selection. The bars use the repo ET session calendar (weekdays, with the inherited ET clock); the daily regime/factor array is aligned to that same bar calendar, so the last IS bar day is 2024-06-28 and the first holdout bar day is 2024-07-01.
- Sizing: 1% risk per trade, fractional. Prop gate: 5% daily loss limit and 12% total drawdown limit on a $10,000 account.
- Fill convention: inherited repo costs (half spread + commission, swap for multi-day holds); realized R is capped at **+/-8R**. Signals form on the close of bar `b`; entry is the open of bar `b+1`; one position at a time; stop/target/trailing/time exits use bar highs/lows in the repo simulator. No look-ahead is used.
- Prop-aware ranking score: `net_pct - 3 * max(0, max_dd_pct - 8) - 3 * max(0, max_daily_loss_pct - 4)`.

## 2. Desks, agents, routers, decision modes, module sets

### 2.1 Desk agents (same named motifs, distinct team weights/gates)

Each team is a self-contained desk. All four agents run on every candidate trade, and the router maps each daily regime to a module that handles that regime's bars:

| Desk agent | Job | Formula | Weight in total |
|---|---|---|---:|
| Setup research | Reward recent setup quality and alignment with the team's trend bias | `0.60 * tanh(recent_sum_R/3) + 0.40 * trend_vote` | 0.35 |
| Factor/context | Confirm with the fitted IS daily factor, momentum and volatility regime | `0.50 * tanh(factor*dir*orient) + 0.30 * mom_vote + 0.20 * vol_vote` | 0.25 |
| Session/universe gate | Require the team's session window; breakout desks reward high-volatility regime, mean-reversion desks penalise it | `+1` inside window, `-1` outside | 0.15 |
| Risk gate | Block weak recent performance (`recent_R < -6` or 4 consecutive losses) | `+1` if risk OK, `-1` otherwise | 0.25 |

`orient` is `+1` for TREND/BREAKOUT/SMC/MOMENTUM and `-1` for MEAN_REVERSION (contrarian). Decision mode for every team: **SCORE_THRESHOLD** (eligibility = risk gate OK and total score >= threshold, threshold swept on IS only over the `modes.THRESHOLDS` grid), followed by the **VETO_STRICT** hard risk layer in `modes.simulate_strict` (max 2 losses per day, 2% daily stop, skip after a >=3% prior-day loss, 8% peak drawdown guard, high-volatility trend-conflict block, serialization of overlapping trades). The same mode template is used with each team's own modules, router, factor fit, threshold and agent votes.

Router: for each of four daily regimes (`trend_up`, `trend_down`, `ranging`, `high_vol`), pick the module with the highest IS sum of R in that regime (minimum 3 trades); fall back to the best overall IS module if a regime has too few trades. The chosen module is then used for every bar in that regime (the bar-level handler is the regime route).

### 2.2 Team module sets: shared repo engines vs new primitives

| Team | Focus | Shared repo engines (presets) | New primitives added for this study | Primitive grid / sampled per cell |
|---|---|---|---|---:|
| TREND | EMA stack / slope / higher-timeframe agreement, trailing and time exits | `trend_pullback` (`tp_base`, `tp_wide`, `tp_filtered`) | `ema_ribbon_pullback` (trigger 7); also discovery EMA/pullback triggers and context/location/stop/exit sets | 432 / 60 + 3 shared = 63 |
| MEAN_REVERSION | Extended move into a key level; RSI/Bollinger/ATR stretch; reversion to the mean | `mean_reversion` (`mr_1p5`, `mr_2p5`) | `bollinger_reversion` (8), `atr_stretch_reversion` (9), exit mode `mean_reversion` (reversion to SMA20) | 720 / 60 + 2 shared = 62 |
| BREAKOUT | Session and prior-day range breaks, opening range, range compression release | `orb` (`orb_base`, `orb_tight`, `orb_wide`), `or_momentum` (`orm_base`, `orm_fast`, `orm_slow`), `btb_sp2l` (`btb_3R`, `btb_adx`, `btb_1R`) | `prior_day_break` (10), `session_range_break` (11), `atr_expansion` volatility (3) | 1,080 / 70 + 9 shared = 79 |
| PRICE_ACTION_SMC | Liquidity sweep -> BOS -> FVG retest, order blocks, golden pocket 0.618-0.786 | `fib_pullback` (`fib_V1`, `fib_V4`), `snd` (`snd_setforget`, `snd_engulf`, `snd_momentum`) | `sweep_bos` (12), `order_block_retest` (13), `golden_pocket` location (0.618-0.786) | 1,728 / 70 + 5 shared = 75 |
| MOMENTUM | Momentum candle / multi-bar impulse, ATR-normalised thrust, continuation with pullback entry | `or_momentum` (`orm_base`, `orm_fast`, `orm_slow`), `snd` (`snd_momentum`) | `impulse_pullback` (14), `atr_thrust` (15), `atr_expansion` volatility (3) | 2,016 / 70 + 4 shared = 74 |

All teams also use the existing discovery primitive engine (`multiagent/discovery.py`): trigger set (including existing pullback, breakout, momentum-candle, fib-retest, S&D primitives), context/trend filters, location filters, volatility filters, stop modes and exit modes. **Only the primitives listed under "New primitives" are new in `python/agent_teams/engine.py`; all named shared engines are the existing repo engines loaded from `results/multiagent/_cache`, r clipped to +/-8R.** Full names of every primitive are in `E.TRIG_NAMES`, `E.CTX_NAMES`, `E.LOC_NAMES`, `E.VOL_NAMES`, `E.STOP_NAMES`, `E.EXIT_NAMES`.

### 2.3 Search method and config counts

For every team and cell: deterministic seeded random sample of 60 (TREND, MEAN_REVERSION) or 70 (BREAKOUT, SMC, MOMENTUM) configs from that team's primitive grid, plus all shared repo presets that fit the team. Seed = `20261225 + symbol_index*1000 + timeframe_index*10 + team_index`. Configs need at least 30 IS trades and must satisfy the IS prop gate (DD <12%, daily loss <5%, no breach day, final equity >0, valid IS metrics) before entering the module pool. The module pool contains all IS-valid shared presets plus the top 3 IS-valid primitive configs by prop-aware score. `threshold` is swept on IS only. Across the 44 cells this is **15,532 team config evaluations** (63/62/79/75/74 per cell for TREND/MR/BREAKOUT/SMC/MOMENTUM), plus the shared presets evaluated in the same search. The META team evaluates 49 weight-mask/agreement-threshold combinations per cell.

### 2.4 Validation gate and verdict labels

- **Walk-forward (4 anchored folds):** train 2021-01-01..fold start, test 6 months: 2022H2, 2023H1, 2023H2, 2024H1. Each fold refits the daily factor, router, threshold and module ranking on the train part, then tests on the fold. A fold is positive if test net > 0 and trades > 0.
- **Monte Carlo:** 1,000 bootstrap resamples of the locked-holdout trade R sequence (1% risk). Report P(max DD >= 12% breach), P(net >= 8%) and P(net >= 10%).
- **Parameter stability:** one-at-a-time neighbours of the selected primitive config across its six fields (or every shared module when no primitive is selected). Stable requires >=3 neighbours, >=60% positive IS, >=60% positive OOS and positive OOS net.
- **Verdicts:** `ROBUST` = IS net >0, OOS net >0, >=30 OOS trades, OOS prop pass, WF >=3/4, stable, MC P12 <=50%. `PROMISING` = OOS net >0, >=30 OOS trades, OOS prop pass, and (WF >=2/4 or stable), but not ROBUST. `WEAK` = OOS net >0 and OOS prop pass, but fails trade count or WF/stability. `FAIL_IS` = a valid IS prop config exists but IS net <=0 (or IS prop fails). `FAIL_PROP_OOS` = OOS prop gate fails. `FAIL_OOS` = OOS net <=0. `FAIL_PROP` = no IS-valid threshold config. `NO_VALID_CONFIG` = empty IS-valid module pool. `valid=True` means a valid IS module/threshold exists; it does not mean the cell passed the gate.

## 3. Results

### 3.1 Team summary (44 cells each)

| Team | Valid IS cells | ROBUST | PROMISING | WEAK | FAIL_IS | NO_VALID | OOS prop pass | Pass verdict | OOS net sum % | OOS net mean % | OOS trades |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| TREND | 9 | 0 | 1 | 2 | 3 | 33 | 3 | 1 | 8.49 | 0.94 | 240 |
| MEAN_REVERSION | 4 | 0 | 0 | 1 | 0 | 18 | 4 | 0 | -1.62 | -0.40 | 12 |
| BREAKOUT | 27 | 2 | 3 | 3 | 8 | 14 | 10 | 5 | 58.38 | 2.16 | 1268 |
| PRICE_ACTION_SMC | 20 | 0 | 6 | 4 | 4 | 7 | 12 | 6 | 18.03 | 0.90 | 1600 |
| MOMENTUM | 20 | 0 | 3 | 2 | 8 | 17 | 9 | 3 | 12.13 | 0.61 | 376 |
| META | 22 | 1 | 4 | 4 | 2 | 20 | 9 | 5 | 63.51 | 2.89 | 554 |

`NO_VALID` cells are real outcomes: the seeded sample plus shared presets produced no IS-valid module for that desk/cell. The highest `NO_VALID` counts are TREND (33/44) and META (20/44).

### 3.2 Cross-team comparison: best cell per team (META is the sixth row)

| Team | Best cell | Verdict | IS net % | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS trades | Avg daily $ | Best / worst month % | WF pos | MC P12 | MC P8 | Stable |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---|
| TREND | XAUUSD 5m | PROMISING | 12.87 | 6.66 | 1.30 | 44.4% | 7.33 | 36 | 1.70 | 6.39% / -3.44% | 2/4 | 0.057 | 0.419 | no |
| MEAN_REVERSION | BRNUSD 15m | WEAK | 4.63 | 2.13 | 999.00 | 100.0% | 0.00 | 2 | 0.55 | 5.13% / -2.31% | 0/4 | 0.000 | 0.000 | no |
| BREAKOUT | NDXUSD 3m | ROBUST | 18.82 | 19.00 | 1.48 | 59.2% | 4.95 | 169 | 4.86 | 7.76% / -2.97% | 3/4 | 0.008 | 0.854 | yes |
| PRICE_ACTION_SMC | ETHUSD 15m | PROMISING | 45.14 | 13.42 | 1.35 | 62.1% | 7.38 | 153 | 3.43 | 8.06% / -4.25% | 2/4 | 0.148 | 0.644 | no |
| MOMENTUM | SPXUSD 15m | PROMISING | 15.71 | 6.48 | 1.53 | 53.3% | 3.15 | 30 | 1.66 | 5.00% / -2.79% | 1/4 | 0.007 | 0.404 | yes |
| **META (sixth row)** | NDXUSD 15m | ROBUST | 63.23 | 19.03 | 1.28 | 48.0% | 7.09 | 148 | 4.87 | 9.02% / -3.41% | 3/4 | 0.248 | 0.728 | yes |

### 3.3 Which team wins each symbol

Winner = best rank tier first (ROBUST > PROMISING > WEAK > FAIL_PROP_OOS > FAIL_OOS > FAIL_IS > FAIL_PROP > NO_VALID), then highest OOS net. If no single team has a passing cell on a symbol, the table shows the least-bad single-team cell and its actual verdict, not a pass.

| Symbol | Winning team | TF | Verdict | OOS net % | OOS trades | OOS DD % | IS net % |
|---|---|---|---|---:|---:|---:|---:|
| BRNUSD | MEAN_REVERSION | 15m | WEAK | 2.13 | 2 | 0.00 | 4.63 |
| DAXEUR | BREAKOUT | 5m | PROMISING | 4.46 | 54 | 2.04 | 4.87 |
| DJIUSD | PRICE_ACTION_SMC | 5m | WEAK | 3.33 | 2 | 0.00 | 0.39 |
| DSHUSD | PRICE_ACTION_SMC | 15m | PROMISING | 2.68 | 96 | 1.55 | 30.23 |
| ETHUSD | PRICE_ACTION_SMC | 15m | PROMISING | 13.42 | 153 | 7.38 | 45.14 |
| EURUSD | PRICE_ACTION_SMC | 15m | FAIL_IS | 0.57 | 48 | 4.07 | -0.96 |
| LTCUSD | PRICE_ACTION_SMC | 5m | PROMISING | 2.26 | 67 | 0.35 | 4.20 |
| NDXUSD | BREAKOUT | 3m | ROBUST | 19.00 | 169 | 4.95 | 18.82 |
| SPXUSD | MOMENTUM | 15m | PROMISING | 6.48 | 30 | 3.15 | 15.71 |
| XAGUSD | BREAKOUT | 15m | FAIL_IS | 0.00 | 0 | 0.00 | -0.58 |
| XAUUSD | TREND | 5m | PROMISING | 6.66 | 36 | 7.33 | 12.87 |

PRICE_ACTION_SMC wins 5/11 symbols, BREAKOUT wins 3/11 symbols, MEAN_REVERSION wins 1/11 symbols, MOMENTUM wins 1/11 symbols, TREND wins 1/11 symbols. Some symbol wins are `WEAK`, `FAIL_PROP_OOS` or `FAIL_IS` because no single team produced a validated pass cell on that symbol.

### 3.4 META team (sixth row, clearly labelled)

META feeds the five teams' accepted trade signals into one meta-vote. Each team has a 0/1 weight (five bits; 26 masks with at least two teams active), and an agreement threshold from 2 to the number of active teams is swept on IS only (49 combinations/cell). For a trading day, the agreement score is the count of active teams that have at least one signal on that day or the prior trading day (rolling one-day signal window, no future information). A union trade is taken only if the day score >= threshold. The same hard risk layer is applied: previous-day loss >=3% skips the day, max 2 losses/day, 2% daily stop, 8% peak drawdown guard, and trades are serialized by entry time so overlapping positions are skipped. META `route` in the CSVs lists the selected teams and the agreement window; `best_cfg` is `mask=...;agreement_threshold=...`.

META result: **5 passing cell(s)** (1 ROBUST; 4 PROMISING; 4 WEAK; 20 NO_VALID). Best META cell: **NDXUSD 15m, ROBUST** — IS 63.23%, OOS 19.03%, PF 1.28, WR 48.0%, max DD 7.09%, 148 OOS trades, WF 3/4, MC P12 0.248, P8 0.728, stable yes. See Section 4 for the direct comparison with the best single-team cell.

### 3.5 All cells that passed the validation gate

| Team | Cell | Verdict | IS net % | OOS net % | PF | WR % | DD % | Trades | Avg daily $ | Best/worst month % | WF | MC P12 | MC P8 | MC P10 | Stability % | Stable |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|
| TREND | XAUUSD 5m | PROMISING | 12.87 | 6.66 | 1.30 | 44.4% | 7.33 | 36 | 1.70 | 6.39% / -3.44% | 2/4 | 0.057 | 0.419 | 0.338 | 100.0 | no |
| BREAKOUT | DAXEUR 5m | PROMISING | 4.87 | 4.46 | 1.60 | 48.1% | 2.04 | 54 | 1.14 | 4.28% / -1.84% | 3/4 | 0.000 | 0.146 | 0.066 | 64.3 | no |
| BREAKOUT | DAXEUR 15m | PROMISING | 18.57 | 2.35 | 1.27 | 56.1% | 3.07 | 41 | 0.60 | 4.63% / -1.00% | 3/4 | 0.000 | 0.110 | 0.044 | 92.9 | no |
| BREAKOUT | ETHUSD 15m | PROMISING | 34.29 | 8.85 | 1.57 | 53.1% | 5.03 | 32 | 2.26 | 10.15% / -3.35% | 2/4 | 0.014 | 0.529 | 0.452 | 100.0 | yes |
| BREAKOUT | NDXUSD 1m | ROBUST | 30.94 | 3.68 | 1.12 | 48.4% | 5.33 | 124 | 0.94 | 6.76% / -3.67% | 3/4 | 0.068 | 0.275 | 0.195 | 66.7 | yes |
| BREAKOUT | NDXUSD 3m | ROBUST | 18.82 | 19.00 | 1.48 | 59.2% | 4.95 | 169 | 4.86 | 7.76% / -2.97% | 3/4 | 0.008 | 0.854 | 0.818 | 100.0 | yes |
| PRICE_ACTION_SMC | DSHUSD 3m | PROMISING | 68.50 | 0.83 | 1.03 | 70.7% | 7.29 | 731 | 0.21 | 10.52% / -1.84% | 4/4 | 0.000 | 0.029 | 0.007 | 0.0 | no |
| PRICE_ACTION_SMC | DSHUSD 5m | PROMISING | 56.43 | 0.20 | 1.01 | 73.1% | 3.32 | 275 | 0.05 | 12.98% / -1.99% | 3/4 | 0.000 | 0.007 | 0.001 | 31.2 | no |
| PRICE_ACTION_SMC | DSHUSD 15m | PROMISING | 30.23 | 2.68 | 1.41 | 81.2% | 1.55 | 96 | 0.68 | 8.08% / -3.01% | 3/4 | 0.000 | 0.007 | 0.001 | 0.0 | no |
| PRICE_ACTION_SMC | ETHUSD 15m | PROMISING | 45.14 | 13.42 | 1.35 | 62.1% | 7.38 | 153 | 3.43 | 8.06% / -4.25% | 2/4 | 0.148 | 0.644 | 0.575 | 56.2 | no |
| PRICE_ACTION_SMC | LTCUSD 5m | PROMISING | 4.20 | 2.26 | 2.83 | 86.6% | 0.35 | 67 | 0.58 | 1.41% / -1.94% | 2/4 | 0.000 | 0.000 | 0.000 | 43.8 | no |
| PRICE_ACTION_SMC | NDXUSD 15m | PROMISING | 9.94 | 0.24 | 1.01 | 44.6% | 4.86 | 56 | 0.06 | 4.58% / -2.80% | 2/4 | 0.058 | 0.114 | 0.063 | 18.8 | no |
| MOMENTUM | DAXEUR 15m | PROMISING | 11.34 | 2.23 | 1.07 | 47.1% | 5.53 | 85 | 0.57 | 7.75% / -3.58% | 2/4 | 0.194 | 0.257 | 0.208 | 100.0 | no |
| MOMENTUM | NDXUSD 5m | PROMISING | 25.91 | 1.97 | 1.34 | 39.4% | 2.29 | 33 | 0.51 | 7.17% / -3.82% | 4/4 | 0.000 | 0.029 | 0.006 | 11.8 | no |
| MOMENTUM | SPXUSD 15m | PROMISING | 15.71 | 6.48 | 1.53 | 53.3% | 3.15 | 30 | 1.66 | 5.00% / -2.79% | 1/4 | 0.007 | 0.404 | 0.296 | 76.5 | yes |
| META | DSHUSD 15m | PROMISING | 7.22 | 6.45 | 2.12 | 71.0% | 3.30 | 31 | 1.65 | 7.35% / -4.12% | 2/4 | 0.000 | 0.387 | 0.281 | 37.5 | no |
| META | ETHUSD 15m | PROMISING | 121.38 | 16.30 | 1.90 | 65.0% | 5.11 | 60 | 4.17 | 10.79% / -3.09% | 4/4 | 0.004 | 0.801 | 0.725 | 50.0 | no |
| META | NDXUSD 3m | PROMISING | 23.41 | 5.93 | 1.40 | 62.7% | 3.21 | 51 | 1.52 | 7.88% / -4.03% | 2/4 | 0.003 | 0.376 | 0.273 | 75.0 | no |
| META | NDXUSD 5m | PROMISING | 93.71 | 5.22 | 1.58 | 41.9% | 3.46 | 43 | 1.33 | 15.16% / -3.91% | 4/4 | 0.000 | 0.282 | 0.178 | 50.0 | no |
| META | NDXUSD 15m | ROBUST | 63.23 | 19.03 | 1.28 | 48.0% | 7.09 | 148 | 4.87 | 9.02% / -3.41% | 3/4 | 0.248 | 0.728 | 0.681 | 75.0 | yes |

Notes: the 20 passing cells are 3 ROBUST and 17 PROMISING. Every passing cell has OOS prop pass = yes and at least 30 OOS trades. Stability is the OOS-positive-neighbour percentage; `Stable` is the full rule (>=3 neighbours, >=60% IS-positive, >=60% OOS-positive, OOS net>0). `UNSTABLE_NEIGHBORS` is common: many top cells survive on one parameter island, especially DSHUSD and SPXUSD.

### 3.6 Best 5 cells overall with their exact rules

Rules are written in the engine's config vocabulary: `trigger; trend(context); location; volatility; stop; exit`. `PRIM_A` is the best IS-ranked primitive config; `PRIM_B` and `PRIM_C` are the next two; shared labels such as `orb|orb_base` and `fib_pullback|fib_V4` are existing repo presets. The desk-agent score (Section 2.1), SCORE_THRESHOLD and VETO_STRICT apply to every trade below.

#### 1. META — NDXUSD 15m — ROBUST

- Numbers: IS net **63.23%**, OOS net **19.03%**, PF **1.28**, WR **48.0%**, max DD **7.09%**, **148** OOS trades, avg daily **$4.87**, best/worst month **9.02% / -3.41%**. WF **3/4**, MC P12 **0.248**, P8 **0.728**, stability **75.0%** (stable=yes), flags `none`.
- Operative meta rule: **mask `11111`** (active teams: **TREND, MEAN_REVERSION, BREAKOUT, PRICE_ACTION_SMC, MOMENTUM**; inactive: none), **agreement_threshold = 2**, rolling window = current trading day or prior trading day.
- Signal rule: union of the active teams' accepted trades for NDXUSD 15m; on each day the meta-vote counts active teams with at least one signal in the current or prior trading day; a trade is taken only when the count is >= 2. Risk layer: previous-day loss >=3% skips the day, max 2 losses/day, 2% daily stop, 8% peak DD guard; overlapping union trades are skipped after the first entry. `route` in the CSV lists the selected teams, not an extra filter.
- Underlying active-team rules for NDXUSD 15m (all are the teams' own selected configs on this cell; each team's agent score, threshold and risk layer produce its accepted trades):
  - **TREND**: threshold -0.2; selected config `trigger=pullback;trend=slope;location=day_range_pos;vol=day_atr;stop=swing8;exit=trailing2ATR`; route `trend_up:PRIM_A|trend_down:PRIM_A|ranging:PRIM_C|high_vol:PRIM_A`.
    PRIM map: `PRIM_A` = `trigger=pullback;trend=slope;location=day_range_pos;vol=day_atr;stop=swing8;exit=trailing2ATR`; `PRIM_B` = `trigger=pullback;trend=daily_htf;location=day_range_pos;vol=day_atr;stop=swing8;exit=trailing2ATR`; `PRIM_C` = `trigger=pullback;trend=daily_htf;location=day_range_pos;vol=range_compression;stop=swing8;exit=time16`.
  - **MEAN_REVERSION**: threshold 0.4; selected config `trigger=atr_stretch_reversion;trend=daily_htf;location=day_range_pos;vol=day_atr;stop=swing8;exit=time8`; route `trend_up:PRIM_A|trend_down:PRIM_A|ranging:PRIM_A|high_vol:PRIM_A`.
    PRIM map: `PRIM_A` = `trigger=atr_stretch_reversion;trend=daily_htf;location=day_range_pos;vol=day_atr;stop=swing8;exit=time8`; `PRIM_B` = `trigger=atr_stretch_reversion;trend=daily_htf;location=day_range_pos;vol=day_atr;stop=atr1.5;exit=time8`; `PRIM_C` = `trigger=atr_stretch_reversion;trend=daily_htf;location=day_range_pos;vol=day_atr;stop=atr1.5;exit=time16`.
  - **BREAKOUT**: threshold -0.6; selected config `trigger=prior_day_break;trend=slope;location=session_hl;vol=day_atr;stop=atr1.5;exit=trailing2ATR`; route `trend_up:or_momentum|orm_base|trend_down:orb|orb_tight|ranging:orb|orb_tight|high_vol:orb|orb_tight`.
    PRIM map: `PRIM_A` = `trigger=prior_day_break;trend=slope;location=session_hl;vol=day_atr;stop=atr1.5;exit=trailing2ATR`; `PRIM_B` = `trigger=prior_day_break;trend=slope;location=session_hl;vol=range_compression;stop=atr1.5;exit=time16`; `PRIM_C` = `trigger=prior_day_break;trend=daily_htf;location=session_hl;vol=range_compression;stop=atr1.5;exit=trailing2ATR`.
  - **PRICE_ACTION_SMC**: threshold 0.0; selected config `trigger=fvg_retest;trend=none;location=prev_day_hl;vol=atr_ratio;stop=atr1.5;exit=RR3.0`; route `trend_up:PRIM_B|trend_down:PRIM_B|ranging:PRIM_B|high_vol:PRIM_A`.
    PRIM map: `PRIM_A` = `trigger=fvg_retest;trend=none;location=prev_day_hl;vol=atr_ratio;stop=atr1.5;exit=RR3.0`; `PRIM_B` = `trigger=fvg_retest;trend=none;location=prev_day_hl;vol=range_compression;stop=atr1.5;exit=session_close`; `PRIM_C` = `trigger=sweep_bos;trend=ema_stack;location=session_hl;vol=day_atr;stop=atr1.5;exit=trailing2ATR`.
  - **MOMENTUM**: threshold -0.6; selected config `trigger=impulse_pullback;trend=ema_stack;location=day_range_pos;vol=atr_ratio;stop=atr1.5;exit=trailing2ATR`; route `trend_up:or_momentum|orm_base|trend_down:PRIM_C|ranging:PRIM_A|high_vol:or_momentum|orm_slow`.
    PRIM map: `PRIM_A` = `trigger=impulse_pullback;trend=ema_stack;location=day_range_pos;vol=atr_ratio;stop=atr1.5;exit=trailing2ATR`; `PRIM_B` = `trigger=impulse_pullback;trend=slope;location=key_level_20;vol=atr_ratio;stop=atr1.5;exit=session_close`; `PRIM_C` = `trigger=impulse_pullback;trend=daily_htf;location=key_level_20;vol=day_atr;stop=atr1.5;exit=RR3.0`.

#### 2. BREAKOUT — NDXUSD 3m — ROBUST

- Numbers: IS net **18.82%**, OOS net **19.00%**, PF **1.48**, WR **59.2%**, max DD **4.95%**, **169** OOS trades, avg daily **$4.86**, best/worst month **7.76% / -2.97%**. WF **3/4**, MC P12 **0.008**, P8 **0.854**, stability **100.0%** (stable=yes), flags `none`.
- Selected primitive config: `orb|orb_base`.
- Threshold: **0.4** (swept on IS only). Regime route (daily regime -> module): `trend_up:orb|orb_base|trend_down:orb|orb_base|ranging:orb|orb_base|high_vol:or_momentum|orm_slow`.
- Entry: the routed module must trigger on bar `b`; the desk total score must be >= threshold and the risk gate must pass; entry is the open of bar `b+1`; one position at a time; exits follow the config's exit mode and the hard risk layer.

#### 3. BREAKOUT — NDXUSD 1m — ROBUST

- Numbers: IS net **30.94%**, OOS net **3.68%**, PF **1.12**, WR **48.4%**, max DD **5.33%**, **124** OOS trades, avg daily **$0.94**, best/worst month **6.76% / -3.67%**. WF **3/4**, MC P12 **0.068**, P8 **0.275**, stability **66.7%** (stable=yes), flags `none`.
- Selected primitive config: `or_momentum|orm_slow`.
- Threshold: **0.0** (swept on IS only). Regime route (daily regime -> module): `trend_up:or_momentum|orm_slow|trend_down:orb|orb_base|ranging:orb|orb_base|high_vol:orb|orb_wide`.
- Entry: the routed module must trigger on bar `b`; the desk total score must be >= threshold and the risk gate must pass; entry is the open of bar `b+1`; one position at a time; exits follow the config's exit mode and the hard risk layer.

#### 4. META — ETHUSD 15m — PROMISING

- Numbers: IS net **121.38%**, OOS net **16.30%**, PF **1.90**, WR **65.0%**, max DD **5.11%**, **60** OOS trades, avg daily **$4.17**, best/worst month **10.79% / -3.09%**. WF **4/4**, MC P12 **0.004**, P8 **0.801**, stability **50.0%** (stable=no), flags `UNSTABLE_NEIGHBORS`.
- Operative meta rule: **mask `10110`** (active teams: **TREND, BREAKOUT, PRICE_ACTION_SMC**; inactive: MEAN_REVERSION, MOMENTUM), **agreement_threshold = 2**, rolling window = current trading day or prior trading day.
- Signal rule: union of the active teams' accepted trades for ETHUSD 15m; on each day the meta-vote counts active teams with at least one signal in the current or prior trading day; a trade is taken only when the count is >= 2. Risk layer: previous-day loss >=3% skips the day, max 2 losses/day, 2% daily stop, 8% peak DD guard; overlapping union trades are skipped after the first entry. `route` in the CSV lists the selected teams, not an extra filter.
- Underlying active-team rules for ETHUSD 15m (all are the teams' own selected configs on this cell; each team's agent score, threshold and risk layer produce its accepted trades):
  - **TREND**: threshold 0.4; selected config `trigger=pullback;trend=daily_htf;location=prev_day_hl;vol=range_compression;stop=swing8;exit=trailing2ATR`; route `trend_up:PRIM_B|trend_down:PRIM_A|ranging:PRIM_C|high_vol:PRIM_C`.
    PRIM map: `PRIM_A` = `trigger=pullback;trend=daily_htf;location=prev_day_hl;vol=range_compression;stop=swing8;exit=trailing2ATR`; `PRIM_B` = `trigger=ema_ribbon_pullback;trend=daily_htf;location=prev_day_hl;vol=atr_ratio;stop=swing8;exit=session_close`; `PRIM_C` = `trigger=ema_ribbon_pullback;trend=daily_htf;location=prev_day_hl;vol=range_compression;stop=atr1.5;exit=time16`.
  - **BREAKOUT**: threshold 0.6; selected config `trigger=session_range_break;trend=slope;location=key_level_20;vol=range_compression;stop=swing8;exit=RR2.0`; route `trend_up:PRIM_C|trend_down:PRIM_C|ranging:or_momentum|orm_slow|high_vol:PRIM_B`.
    PRIM map: `PRIM_A` = `trigger=session_range_break;trend=slope;location=key_level_20;vol=range_compression;stop=swing8;exit=RR2.0`; `PRIM_B` = `trigger=prior_day_break;trend=none;location=key_level_20;vol=atr_expansion;stop=atr1.5;exit=session_close`; `PRIM_C` = `trigger=session_range_break;trend=slope;location=prev_day_hl;vol=day_atr;stop=swing8;exit=RR3.0`.
  - **PRICE_ACTION_SMC**: threshold 0.2; selected config `trigger=sweep_bos;trend=daily_htf;location=session_hl;vol=day_atr;stop=atr1.5;exit=time16`; route `trend_up:PRIM_C|trend_down:fib_pullback|fib_V4|ranging:PRIM_C|high_vol:fib_pullback|fib_V4`.
    PRIM map: `PRIM_A` = `trigger=sweep_bos;trend=daily_htf;location=session_hl;vol=day_atr;stop=atr1.5;exit=time16`; `PRIM_B` = `trigger=sweep_bos;trend=daily_htf;location=session_hl;vol=day_atr;stop=atr1.5;exit=time8`; `PRIM_C` = `trigger=sweep_bos;trend=ema_stack;location=session_hl;vol=atr_ratio;stop=swing8;exit=trailing2ATR`.

#### 5. PRICE_ACTION_SMC — ETHUSD 15m — PROMISING

- Numbers: IS net **45.14%**, OOS net **13.42%**, PF **1.35**, WR **62.1%**, max DD **7.38%**, **153** OOS trades, avg daily **$3.43**, best/worst month **8.06% / -4.25%**. WF **2/4**, MC P12 **0.148**, P8 **0.644**, stability **56.2%** (stable=no), flags `UNSTABLE_NEIGHBORS`.
- Selected primitive config: `trigger=sweep_bos;trend=daily_htf;location=session_hl;vol=day_atr;stop=atr1.5;exit=time16`.
- Threshold: **0.2** (swept on IS only). Regime route (daily regime -> module): `trend_up:PRIM_C|trend_down:fib_pullback|fib_V4|ranging:PRIM_C|high_vol:fib_pullback|fib_V4`.
- PRIM map: `PRIM_A` = `trigger=sweep_bos;trend=daily_htf;location=session_hl;vol=day_atr;stop=atr1.5;exit=time16`; `PRIM_B` = `trigger=sweep_bos;trend=daily_htf;location=session_hl;vol=day_atr;stop=atr1.5;exit=time8`; `PRIM_C` = `trigger=sweep_bos;trend=ema_stack;location=session_hl;vol=atr_ratio;stop=swing8;exit=trailing2ATR`.
- Entry: the routed module must trigger on bar `b`; the desk total score must be >= threshold and the risk gate must pass; entry is the open of bar `b+1`; one position at a time; exits follow the config's exit mode and the hard risk layer.

### 3.7 Equity and drawdown charts for the top 5 cells

The charts chain the realised trade R values at 1% risk (`equity *= 1 + 0.01*R`, starting at $10,000) across the IS trades and the separately simulated locked-holdout trades. They show trade-by-trade compounding, not mark-to-market within a trade. The vertical line marks the start of the locked holdout (first OOS trade).

**#1 META NDXUSD 15m** — ROBUST; OOS net 19.03%, OOS max DD 7.09%.

![META NDXUSD 15m equity and drawdown](agent_teams/charts/top_1_META_NDXUSD_15m_equity_dd.png)

**#2 BREAKOUT NDXUSD 3m** — ROBUST; OOS net 19.00%, OOS max DD 4.95%.

![BREAKOUT NDXUSD 3m equity and drawdown](agent_teams/charts/top_2_BREAKOUT_NDXUSD_3m_equity_dd.png)

**#3 BREAKOUT NDXUSD 1m** — ROBUST; OOS net 3.68%, OOS max DD 5.33%.

![BREAKOUT NDXUSD 1m equity and drawdown](agent_teams/charts/top_3_BREAKOUT_NDXUSD_1m_equity_dd.png)

**#4 META ETHUSD 15m** — PROMISING; OOS net 16.30%, OOS max DD 5.11%.

![META ETHUSD 15m equity and drawdown](agent_teams/charts/top_4_META_ETHUSD_15m_equity_dd.png)

**#5 PRICE_ACTION_SMC ETHUSD 15m** — PROMISING; OOS net 13.42%, OOS max DD 7.38%.

![PRICE_ACTION_SMC ETHUSD 15m equity and drawdown](agent_teams/charts/top_5_PRICE_ACTION_SMC_ETHUSD_15m_equity_dd.png)

## 4. What the numbers say

- **Single-team winner: PRICE_ACTION_SMC** by pass-verdict count (6 passing cells, 0 ROBUST; OOS sum 18.03% across valid cells; 12 OOS prop passes). **BREAKOUT is second** (5 passing cells, 2 ROBUST, OOS sum 58.38%, 3/11 symbol wins). Best single-team cell: BREAKOUT NDXUSD 3m (OOS 19.00%, PF 1.48, DD 4.95%, 169 trades); next: PRICE_ACTION_SMC ETHUSD 15m (OOS 13.42%). No passing cell: MEAN_REVERSION.
- **META vs the best single team:** META NDXUSD 15m is `ROBUST` (IS 63.23%, OOS 19.03%, PF 1.28, WR 48.0%, DD 7.09%, 148 OOS trades, WF 3/4, stable yes, MC P12 0.248, P8 0.728). Under the pre-set gate it is the **top-ranked cell overall** when ROBUST is the first tier. On raw OOS return, META 19.03% vs best single-team BREAKOUT NDXUSD 3m 19.00% and second single-team PRICE_ACTION_SMC ETHUSD 15m 13.42%. META has 5 passing cell(s) and 1 ROBUST cell(s) vs PRICE_ACTION_SMC 6 passing / 0 ROBUST and BREAKOUT 5 passing / 2 ROBUST. So META is marginally top on this one cell, not a clear win over the best single desk.
- **Overfitting verdict:** the evidence is mixed. 20/264 rows pass the gate, and the single-team pass rate is 15/220 (6.8%). 3 cell(s) are ROBUST (BREAKOUT NDXUSD 1m, BREAKOUT NDXUSD 3m, META NDXUSD 15m). Many survivors are `UNSTABLE_NEIGHBORS`; treat the passing cells as research candidates that need forward testing, not as production promises. No monthly profit guarantee is made.
- `NO_VALID_CONFIG` is frequent: 109/264 rows (41.3%). Most come from the desks and timeframes where the IS prop gate leaves no threshold-valid module. These are honest no-trade outcomes, not hidden failures.

## 5. Files and reproducibility

- Code: `python/agent_teams/engine.py` (new primitives, `TeamCell`), `python/agent_teams/run_teams.py` (search, router, agents, SCORE_THRESHOLD + VETO_STRICT, walk-forward, MC, stability, META, CSVs), `python/agent_teams/make_report.py` (this report and charts).
- CSVs in `results/agent_teams/`: `team_cell_results.csv` (all 264 rows), `team_summary.csv`, `cross_team_best.csv`, `symbol_winners.csv`, `top5_overall.csv`, `best_cells_overall.csv`, `walkforward_folds.csv`, `stability_neighbors.csv`; per-cell JSON state in `results/agent_teams/_state/` (includes `prim_cfgs` for every PRIM_x and `team_cfgs` for META). Shared repo cache is `results/multiagent/_cache` (large, local).
- Reproduce: `python3 python/agent_teams/run_teams.py --workers 4` (or `--assemble-only` from saved state), then `python3 python/agent_teams/make_report.py`.
- Fixed in this turn: aligned the daily array to the exact bar-day calendar of each cell (so IS ends 2024-06-28 and holdout starts 2024-07-01), replaced the legacy 11-symbol day constants with real per-cell day counts, and saved `PRIM_x` mappings for every team cell and per-team configs for META so the exact rules can be written out.

---

## خلاصه فارسی (Persian summary)

این مطالعه پنج میز مستقل عامل‌محور (TREND، MEAN_REVERSION، BREAKOUT، PRICE_ACTION_SMC، MOMENTUM) و یک تیم META را روی داده‌های Dukascopy 1 دقیقه‌ای، ۱۱ نماد × ۴ تایم‌فریم، با هزینه‌ها، تقسیم IS تا ۲۰۲۴-۰۶-۳۰ و هلداوت قفل‌شده تا ۲۰۲۵-۱۲-۳۰، ریسک ۱٪، گیت پراپ ۵٪ روزانه/۱۲٪ کل و سقف ±8R آزمون کرد. **این میزها مبتنی بر قواعد و ماژول‌های موجود مخزن و نقش‌های عامل‌محور هستند، نه اجرای واقعی LLM یا GitHub agent؛ اجرای زندهٔ آن‌ها یک موضوع استقرار جداگانه است.** هیچ تضمینی برای سود ماهانه وجود ندارد و همهٔ خانه‌ها از جمله شکست‌ها و NO_VALID گزارش شده‌اند. تقویم روزها بر اساس سشن ET مخزن (روزهای کاری) است و آرایهٔ روزانهٔ رژیم/فاکتور با همان تقویم میله‌ها هم‌تراز شده تا مرز IS/هلداوت دقیق باشد.

روش کار: هر تیم چهار عامل با وظایف متفاوت (تحقیق ستاپ، تأیید فاکتور/زمینه، گیت سشن/جهان، گیت ریسک)، روتر رژیم روزانه، حالت تصمیم SCORE_THRESHOLD با آستانهٔ جست‌وجوشده فقط روی IS و لایهٔ سخت VETO_STRICT دارد. جست‌وجو روی IS با نمونهٔ تصادفی تعیین‌شده (۶۰ یا ۷۰ کانفیگ در هر خانه) به‌علاوهٔ پریست‌های مشترک مخزن، حداقل ۳۰ معاملهٔ IS و رتبه‌بندی متناسب با پراپ انجام شد. در مجموع 15,532 ارزیابی کانفیگ تیمی و ۴۹ ترکیب برای META در هر خانه اجرا شد. گیت کامل شامل هلداوت قفل‌شده، واک‌فوروارد ۴ تایی با بازبرازش، مونت‌کارلوی ۱۰۰۰ نمونه‌ای (P12، P8، P10)، پایداری پارامتر و حکم صریح بیش‌برازش است.

نتیجه: از ۲۶۴ ردیف (۶ تیم × ۴۴ خانه)، **20 خانه پاس شد**: 3 ROBUST و 17 PROMISING. خانه‌های ROBUST: BREAKOUT NDXUSD 1m, BREAKOUT NDXUSD 3m, META NDXUSD 15m. بهترین خانهٔ تک‌تیمی: **BREAKOUT NDXUSD 3m** با IS 18.82%، OOS 19.00%، PF 1.48، DD 4.95%، 169 معاملهٔ OOS، WF 3/4؛ خانهٔ دوم تک‌تیمی **PRICE_ACTION_SMC ETHUSD 15m** با OOS 13.42%, و خانهٔ META: META NDXUSD 15m با OOS 19.03% و PF 1.28.

برندهٔ مقایسهٔ تک‌تیمی‌ها **PRICE_ACTION_SMC** است با 6 خانهٔ پاس‌شده (بیشترین) و مجموع OOS 18.03٪؛ **BREAKOUT** دوم است با 5 خانه، 2 خانهٔ ROBUST، مجموع OOS 58.38٪ و 3/11 برد نماد. تیم‌های بدون خانهٔ پاس‌شده: MEAN_REVERSION. META از نظر گیت، 5 خانهٔ پاس‌شده و 1 ROBUST دارد؛ بهترین خانهٔ آن META NDXUSD 15m با OOS 19.03% در برابر BREAKOUT NDXUSD 3m با 19.00% است؛ یعنی اختلاف بهترین خانه بسیار کم است و META برندهٔ قاطع نیست. حکم بیش‌برازش: شواهد مختلط است؛ 15/۲۲۰ خانهٔ تک‌تیمی (6.8٪) پاس شده‌اند، 3 خانه ROBUST است و چند بازمانده ناپایدارند؛ این‌ها نامزدهای پژوهشی برای تست آینده‌اند، نه تضمین سود.

ریسک‌ها و هشدارها: تراکم نتایج در برخی نمادها و شاخص‌ها، ناپایداری همسایگی در چند خانه، 109 خانهٔ NO_VALID_CONFIG از ۲۶۴ و نبود تضمین سود ماهانه. برای قدم بعدی از آریان لازم است: تأیید مشخصات دقیق نمادها (به‌ویژه DSHUSD) و هزینه‌های واقعی بروکر، تعیین اندازهٔ سرمایه و محدودیت‌های پراپ واقعی، تصمیم دربارهٔ اجرای زندهٔ این میزها در حسابرسی کاغذی/فوروارد و این‌که آیا می‌خواهد معماری LLM-agent جداگانه‌ای برای استقرار ساخته شود.
