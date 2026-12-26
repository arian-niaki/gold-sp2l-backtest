# Top-6 Master-List Portfolio on One SGB Account at 0.05% Risk per Trade

**Portfolio study built from `results/MASTER_PROP_READY_STRATEGIES.md` (191 rows, 13 ROBUST and 58 PROMISING). Position size is re-scaled from 1% risk to 0.05% risk per trade; all headline numbers below are at 0.05% risk. The 1%-risk master-list numbers are kept only as a footnote / comparison.**

## 0. Scope and honesty statement

The combined account curve is rebuilt from the stored per-trade lists at 0.05% risk. It is not made by adding percentages. Each trade risks 0.05% of the live account equity at entry, so the account compounds from $10,000. Costs (half spread per side, 4.20 USD/lot round turn on FX and metals, zero commission on indices/oil/crypto, 0.015%/day swap) are already inside each stored trade `r`; scaling the risk down by 20x scales spread, commission and swap linearly with units because no leverage cap binds at 0.05% risk (highest observed leverage at 0.05% is 2.24x on DAXEUR index). This is a historical backtest, not a promise of future profit.

### Headline numbers at 0.05% risk (full 2021-01..2025-12)

| Measure | Set A (4 ROBUST + 2 PROMISING) | Set B (5 ROBUST + 1 PROMISING) |
|---|---:|---:|
| Trades | 2,257 | 2,475 |
| Net return, 5 years | 32.15% | 36.47% |
| Final equity from $10,000 | $13,214.62 | $13,647.44 |
| Profit factor | 1.546 | 1.558 |
| Win rate | 47.7% | 48.4% |
| Average month | 0.47% | 0.52% |
| Best month | 1.72% | 1.89% |
| Worst month | -0.38% | -0.36% |
| Negative months | 14 of 60 | 11 of 60 |
| Max drawdown, day-end realised | 1.15% | 0.70% |
| Max drawdown, mark-to-market | 1.15% | 0.70% |
| Worst combined day (realised) | -0.259% | -0.258% |
| Worst combined day (mark-to-market) | -0.259% | -0.258% |
| Monte Carlo P12 breach | 0.000 | 0.000 |
| Average daily profit | $1.76 | $2.00 |
| Months to +8% at average month | 17.1 | 15.4 |

**Plain verdict in the headline:** at 0.05% risk both sets pass the SGB loss, leverage, crypto-weekend and one-position-per-symbol rules with a very large margin. They fail Arian's own rule that every month must be positive (14 negative months in Set A, 11 in Set B), and they **cannot reach any SGB stage target at 0.05% risk**: the best month is 1.72% (A) or 1.89% (B), far below 8%/10% (stage 1) and 4%/5% (stage 2). Expected profit is too small: average $1.76-$2.00 per day on a $10,000 account, about 0.47%-0.52% per month. Raising risk to 1% to chase the target breaches the SGB limits (worst day -5.11%, max DD 21.1% for Set A, P12 0.97); see the risk table in section 5.

## 1. Inputs, method and selection rules

- **Input list:** `results/master_prop_ready_strategies.csv` (191 rows). Only ROBUST (13) and PROMISING (58) rows were considered. The 5 strongest ROBUST rows share symbols heavily (NDXUSD appears 3 times and DAXEUR twice in the top 7), so a diversified one-symbol-per-strategy set is needed.
- **Risk re-scaling:** every stored trade list was produced at 1% risk ($100 risk on $10,000). For 0.05% risk, each trade gets `risk_usd = 0.0005 x live_equity_at_entry` and `pnl = r x risk_usd`, where `r` is the stored net trade R (costs and swap already included). The stop logic, entry/exit rules, spread, commission and swap per unit are unchanged. At 0.05% risk no leverage limit binds.
- **Compounding:** trades from all chosen strategies are merged in time. A trade reserves its risk at entry and realises PnL at exit. Same-timestamp exits are processed before entries.
- **Selection:** prefer ROBUST, then PROMISING. Use distinct symbols; check overlap, correlation and rules. Two diversified sets are tested:
  - **Set A (complete data set):** TP NDXUSD 5m (ROBUST), ORB DAXEUR 5m (ROBUST), TP SPXUSD 15m (ROBUST), TP DSHUSD 5m (ROBUST), TP ETHUSD 15m (PROMISING), TP BRNUSD 3m (PROMISING). 6 symbols, all with complete trade fields (entry/exit price, stop distance, units), zero crypto weekend entries, zero month-end open trades, exact mark-to-market from 1m data.
  - **Set B (ROBUST-heavy set):** same as Set A but replace TP BRNUSD 3m (PROMISING) with Multi-Agent reference XAUUSD 15m (ROBUST). 5 ROBUST + 1 PROMISING, 6 symbols. XAUUSD has 4 trades that stay open across a month boundary, and its trade CSV has no entry-price/direction columns, so its open-position mark-to-market is a linear proxy (flagged).
- **Rejected candidates and why:** Trend-Pullback LTCUSD 15m own (PROMISING, OOS 5.9%) has 28 crypto weekend entries - violates the no-crypto-weekend SGB rule; ORB ETHUSD 5m has 43 crypto weekend entries; Trend-Pullback LTCUSD 15m ET trade list has negative OOS R (-5.44R) although the master row says +2.4% - inconsistent, so excluded; Multi-Agent capped DAXEUR 15m shares DAXEUR with ORB DAXEUR and duplicates the same exposure; Agent Teams META/BREAKOUT NDXUSD rows share NDXUSD.
- **Discrepancy note:** combined results use the stored trade R lists. The master list's own `net_pct` was produced by each study's equity/prop simulator and can differ from simple compounding of the same trade list (for example TP DSHUSD 5m master OOS +3.13% vs +9.17% from the trade-list column); trade counts match. This report follows the instruction to recompute from trade lists, and does not use the master percentages as the portfolio curve.
- **DSHUSD flag:** DSHUSD keeps the repo contract assumption (spread 0.03, commission 0, lot size 1.0, leverage 10, crypto 24/7 UTC with weekend rule). Real broker contract is unverified; if it differs, re-run DSHUSD rows for both sets.

### Chosen set and reasons

| Set | ID | Symbol | TF | Verdict | Master OOS % | OOS tr | OOS PF | OOS DD % | WF | P12 | Stability | Note |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | TP_NDXUSD_5m | NDXUSD | 5m | ROBUST | 22.1% | 70 | 1.47 | 7.5% | 3/4 | 0.212 | 90% | complete trade fields incl. entry_px and stop distance |
| A | ORB_DAXEUR_5m | DAXEUR | 5m | ROBUST | 21.9% | 174 | 1.33 | 10.4% | 3/4 | 0.168 | 96% | complete trade fields incl. entry_px and stop distance |
| A | TP_SPXUSD_15m | SPXUSD | 15m | ROBUST | 6.7% | 143 | 1.10 | 9.5% | 3/4 | 0.372 | 90% | complete trade fields incl. entry_px and stop distance |
| A | TP_DSHUSD_5m | DSHUSD | 5m | ROBUST | 3.1% | 187 | 1.25 | 2.1% | 3/4 | 0.000 | 78% | DSHUSD contract assumption in repo (spread 0.03, lot 1, lev 10, 24/7 UTC); flag |
| A | TP_ETHUSD_15m | ETHUSD | 15m | PROMISING | 19.3% | 76 | 1.56 | 7.9% | 2/4 | 0.062 | 92% | complete trade fields incl. entry_px and stop distance |
| A | TP_BRNUSD_3m | BRNUSD | 3m | PROMISING | 0.6% | 41 | 1.19 | 0.8% | 2/4 | 0.000 | 73% | complete trade fields incl. entry_px and stop distance |
| B | TP_NDXUSD_5m | NDXUSD | 5m | ROBUST | 22.1% | 70 | 1.47 | 7.5% | 3/4 | 0.212 | 90% | complete trade fields incl. entry_px and stop distance |
| B | ORB_DAXEUR_5m | DAXEUR | 5m | ROBUST | 21.9% | 174 | 1.33 | 10.4% | 3/4 | 0.168 | 96% | complete trade fields incl. entry_px and stop distance |
| B | TP_SPXUSD_15m | SPXUSD | 15m | ROBUST | 6.7% | 143 | 1.10 | 9.5% | 3/4 | 0.372 | 90% | complete trade fields incl. entry_px and stop distance |
| B | TP_DSHUSD_5m | DSHUSD | 5m | ROBUST | 3.1% | 187 | 1.25 | 2.1% | 3/4 | 0.000 | 78% | DSHUSD contract assumption in repo (spread 0.03, lot 1, lev 10, 24/7 UTC); flag |
| B | TP_ETHUSD_15m | ETHUSD | 15m | PROMISING | 19.3% | 76 | 1.56 | 7.9% | 2/4 | 0.062 | 92% | complete trade fields incl. entry_px and stop distance |
| B | MA_XAUUSD_15m | XAUUSD | 15m | ROBUST | 18.3% | 141 | 1.25 | 7.2% | 3/4 | 0.339 | 100% | trade list has no entry price field; MTM uses linear unrealized proxy (flagged) |

Exact configs for each strategy are in `results/portfolio_top5/chosen_set.csv` (`config_exact` column copied from the master list).

## 2. Per-strategy statistics at 0.05% risk (standalone, 2021-2025)

| In set | Strategy | Symbol | Verdict | Trades | Net % (0.05%) | PF | WR % | Max DD exit % | Max DD MTM % | Worst day % | Worst month % | Neg months | Avg daily $ | Max lev x | Month-cross tr |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A, B | TP_NDXUSD_5m | NDXUSD | ROBUST | 235 | 4.57% | 1.67 | 43.8% | 0.41% | 0.41% | -0.056% | -0.31% | 20 | $0.25 | 0.47 | 0 |
| A, B | ORB_DAXEUR_5m | DAXEUR | ROBUST | 599 | 3.58% | 1.35 | 49.2% | 0.55% | 0.55% | -0.056% | -0.28% | 22 | $0.20 | 2.24 | 0 |
| A, B | TP_SPXUSD_15m | SPXUSD | ROBUST | 470 | 4.52% | 1.32 | 43.0% | 0.67% | 0.67% | -0.112% | -0.33% | 24 | $0.25 | 0.42 | 0 |
| A, B | TP_DSHUSD_5m | DSHUSD | ROBUST | 557 | 11.52% | 2.12 | 54.4% | 0.92% | 0.92% | -0.055% | -0.31% | 16 | $0.63 | 0.03 | 0 |
| A, B | TP_ETHUSD_15m | ETHUSD | PROMISING | 256 | 3.50% | 1.58 | 46.1% | 0.57% | 0.57% | -0.056% | -0.21% | 20 | $0.19 | 0.10 | 0 |
| A | TP_BRNUSD_3m | BRNUSD | PROMISING | 140 | 1.14% | 1.26 | 39.3% | 0.45% | 0.45% | -0.062% | -0.21% | 24 | $0.06 | 0.02 | 0 |
| B | MA_XAUUSD_15m | XAUUSD | ROBUST | 358 | 4.45% | 1.50 | 49.2% | 0.39% | 0.39% | -0.066% | -0.22% | 19 | $0.24 | 0.00 | 4 |

Footnote - same strategies at the original 1% risk (from the master list, not the portfolio curve):

| Strategy | Symbol | Verdict | Master IS % (1%) | IS tr | Master OOS % (1%) | OOS tr | OOS PF | OOS DD % | Config (truncated) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| TP_NDXUSD_5m | NDXUSD | ROBUST | 83.70% | 165 | 22.12% | 70 | 1.47 | 7.51% | 30m/0/0.0/0.35/20/1.25/VWAP/gate1/cont0.25/ATR8/0.1/1.5/0.5/200.0/3.0/180/10/com |
| ORB_DAXEUR_5m | DAXEUR | ROBUST | 59.84% | 425 | 21.91% | 174 | 1.33 | 10.39% | range=60m; buffer=0.0xOR; SL=1.0xOR; TP=6.0xSL; exit=90m before session close; f |
| TP_SPXUSD_15m | SPXUSD | ROBUST | 75.47% | 327 | 6.72% | 143 | 1.10 | 9.53% | 60m/1/0.0/0.35/9/2.0/VWAP/gate0/cont0.25/ATR8/0.1/1.0/0.5/80.0/3.0/150/10/none/B |
| TP_DSHUSD_5m | DSHUSD | ROBUST | 47.21% | 370 | 3.13% | 187 | 1.25 | 2.15% | 30m/1/0.0/0.5/9/2.0/VWAP/gate0/cont0.0/swing12/0.25/1.0/1.0/200.0/1.5/180/30/non |
| TP_ETHUSD_15m | ETHUSD | PROMISING | 54.09% | 180 | 19.31% | 76 | 1.56 | 7.94% | 30m/0/0.0/0.35/13/0.5/EMA/gate1/cont0.0/ATR12/0.25/1.5/1.0/0.0/3.0/150/30/vwap/S |
| TP_BRNUSD_3m | BRNUSD | PROMISING | 5.63% | 99 | 0.58% | 41 | 1.19 | 0.76% | 60m/1/0.5/0.5/13/2.0/EMA/gate0/cont0.1/swing8/0.1/1.5/1.0/200.0/3.0/270/30/vwap/ |
| MA_XAUUSD_15m | XAUUSD | ROBUST | 95.12% | 217 | 18.26% | 141 | 1.25 | 7.23% | vote_min=0.0;factor_weight=0.0;recent_look=40;min_regime_trades=3;route=trend_up |

## 3. Combined portfolio at 0.05% risk: rule-by-rule checklist

| Rule | Limit / requirement | Set A value | Set A | Set B value | Set B | Note |
|---|---:|---:|---:|---:|---:|---:|
| Daily loss limit (5% of day-start balance), worst realised day | <= 5.00% | -0.2590% | PASS | -0.2584% | PASS | worst realised day USD -29.15 |
| Daily loss limit (5%), worst day-end mark-to-market day | <= 5.00% | -0.2590% | PASS |  |  | worst MTM day USD -29.15; intraday extremes not sampled |
| Total loss limit (12% of initial), max DD day-end realised curve | <= 12.00% | 1.1517% | PASS |  |  | from $10,000 initial |
| Total loss limit (12%), max DD exit-level realised curve | <= 12.00% | 1.2018% | PASS |  |  |  |
| Total loss limit (12%), max DD mark-to-market day-end curve | <= 12.00% | 1.1517% | PASS |  |  | open positions marked at 00:00 UTC with raw 1m close; XAUUSD not in set A |
| Crypto leverage 1:10 | <= 10x | max 0.10x | PASS | max 0.10x | PASS | DSHUSD, ETHUSD at 0.05% risk |
| Oil leverage 1:20 | <= 20x | max 0.02x | PASS | not used | PASS | BRNUSD |
| Index leverage 1:100 (DJI 1:50) | <= 100x (DJI 50x) | max 2.24x | PASS | max 2.24x | PASS | NDXUSD, SPXUSD, DAXEUR |
| No crypto trades on Saturday/Sunday (UTC) | 0 entries | 0 entries | PASS | 0 entries | PASS | DSHUSD, ETHUSD |
| One position per symbol at a time | 0 collisions | 0 skipped; max open 4 | PASS | 0 skipped; max open 4 | PASS | 6 strategies on 6 distinct symbols; tie rule: first trade keeps slot, later same-symbol signal skipped |
| Worst-case simultaneous stop risk | <= 3% (SGB risk cap) | 0.200% (4 positions x 0.05%); peak open risk 0.200% | PASS | 0.200% (4 positions x 0.05%); peak open risk 0.200% | PASS | at 1% risk it would be 6% with 6 positions |
| Every month positive (Arian rule) | 0 negative months | 14 negative of 60 months | FAIL | 11 negative of 60 months | FAIL | worst month -0.375% |
| No position open into month-end | 0 trades | 0 trades cross a month boundary | PASS | 4 trades cross a month boundary | FAIL | Set B has 4 (XAUUSD); set A has 0 |
| Profit factor | > 1.00 | 1.546 | PASS | 1.558 | PASS | combined portfolio, full 2021-2025 |
| Monte Carlo P12 breach | <= 0.50 | 0.000 | PASS | 0.000 | PASS | 1,000 bootstrap resamples of combined trade R at 0.05% risk |
| SGB stage 1 target 8% / 10% | reachable | best month 1.724%; avg month 0.4669% | FAIL | best month 1.893%; avg month 0.5209% | FAIL | at average month speed: 17 months to 8%, 21 months to 10% |
| SGB stage 2 target 4% / 5% | reachable | best month 1.724%; avg month 0.4669% | FAIL | best month 1.893%; avg month 0.5209% | FAIL | at average month speed: 9 months to 4%, 11 months to 5% |
| Risk per trade within SGB 2-3% cap | <= 2% (3% max) | 0.05% | PASS | 0.05% | PASS | risk kept at 0.05% as instructed |

**Rule summary:** all SGB loss, total-loss, leverage, crypto-weekend, one-position-per-symbol, simultaneous-risk, profit-factor and Monte Carlo rules PASS at 0.05% risk. Two Arian / SGB outcome checks FAIL or are at risk: (1) **every month positive** - 14 negative months out of 60 in Set A (longest losing-month streak 3) and 11 of 60 in Set B (streak 2); (2) **SGB stage targets** - no month at 0.05% risk comes close to 8%/10% or 4%/5%. Set A has 0 month-end open positions; Set B has 4 (XAUUSD).

### Simultaneous risk and same-symbol collision

| Check | Set A | Set B |
|---|---:|---:|
| Same-symbol collisions (skipped signals) | 0 | 0 |
| Max simultaneous open positions | 4 | 4 |
| Peak open risk, % of equity | 0.200% | 0.200% |
| Worst case: all open positions stop together | 0.200% | 0.200% |
| Worst case if all 6 symbols were open and stopped | 0.300% | 0.300% |

Tie rule (also used in code): each strategy owns one symbol. If a second signal on the same symbol arrives while a position is open, the first trade keeps the slot and the new signal is skipped. In practice this never triggered because all 6 strategies use different symbols.

## 4. Correlation between chosen strategies (0.05% risk, full 2021-2025)

Two correlations are computed: (a) **daily PnL correlation** on calendar days (all days, zero PnL on flat days); (b) **trade-day PnL correlation** on days where both strategies closed at least one trade using summed trade R of that day. Pairs with no common trading day get 0 and are shown in the CSV.

**Set A daily PnL correlation matrix:**

| Strategy | TP_NDXUSD_5m | ORB_DAXEUR_5m | TP_SPXUSD_15m | TP_DSHUSD_5m | TP_ETHUSD_15m | TP_BRNUSD_3m |
|---|---:|---:|---:|---:|---:|---:|
| TP_NDXUSD_5m | 1.000 | -0.052 | 0.108 | 0.005 | 0.014 | 0.017 |
| ORB_DAXEUR_5m | -0.052 | 1.000 | 0.022 | -0.049 | 0.016 | 0.028 |
| TP_SPXUSD_15m | 0.108 | 0.022 | 1.000 | -0.034 | -0.052 | -0.039 |
| TP_DSHUSD_5m | 0.005 | -0.049 | -0.034 | 1.000 | 0.153 | 0.045 |
| TP_ETHUSD_15m | 0.014 | 0.016 | -0.052 | 0.153 | 1.000 | 0.021 |
| TP_BRNUSD_3m | 0.017 | 0.028 | -0.039 | 0.045 | 0.021 | 1.000 |

Set A: mean daily correlation 0.016, range -0.050 to 0.157; largest absolute daily pair TP_DSHUSD_5m vs TP_ETHUSD_15m = 0.157. Mean trade-day correlation 0.042, largest absolute trade-day pair TP_NDXUSD_5m vs TP_SPXUSD_15m = 0.339.

**Set B daily PnL correlation matrix:**

| Strategy | TP_NDXUSD_5m | ORB_DAXEUR_5m | TP_SPXUSD_15m | TP_DSHUSD_5m | TP_ETHUSD_15m | MA_XAUUSD_15m |
|---|---:|---:|---:|---:|---:|---:|
| TP_NDXUSD_5m | 1.000 | -0.052 | 0.109 | 0.006 | 0.015 | -0.018 |
| ORB_DAXEUR_5m | -0.052 | 1.000 | 0.022 | -0.048 | 0.016 | 0.020 |
| TP_SPXUSD_15m | 0.109 | 0.022 | 1.000 | -0.034 | -0.052 | -0.031 |
| TP_DSHUSD_5m | 0.006 | -0.048 | -0.034 | 1.000 | 0.153 | 0.032 |
| TP_ETHUSD_15m | 0.015 | 0.016 | -0.052 | 0.153 | 1.000 | 0.017 |
| MA_XAUUSD_15m | -0.018 | 0.020 | -0.031 | 0.032 | 0.017 | 1.000 |

Set B: mean daily correlation 0.014, range -0.050 to 0.157; largest absolute daily pair TP_DSHUSD_5m vs TP_ETHUSD_15m = 0.157. Mean trade-day correlation 0.025, largest absolute trade-day pair TP_NDXUSD_5m vs TP_SPXUSD_15m = 0.339.

**What was picked to keep correlation low:** six different symbols across four asset groups (US indices NDXUSD/SPXUSD, EU index DAXEUR, crypto DSHUSD/ETHUSD, plus oil BRNUSD in Set A or metal XAUUSD in Set B), and two strategy families (Trend-Pullback and ORB in Set A; Trend-Pullback, ORB and the Multi-Agent router in Set B). The only clearly positive pair is NDXUSD vs SPXUSD (daily 0.11, trade-day 0.34) and DSHUSD vs ETHUSD (daily 0.16, trade-day 0.26); all other pairs are near zero. Sessions differ too: Trend-Pullback ET session, ORB symbol-local session, DSHUSD/ETHUSD ET-session crypto (no weekend). The two-index pair is accepted because both are ROBUST and the correlation is low; if strict single-index exposure is required, replace one of them with a second-best non-index candidate.

## 5. Risk-level sensitivity: 0.05% vs 0.25% vs 0.5% vs 1%

Same chosen sets, same trade lists, same costs; only the risk per trade changes. This table is shown so Arian can see how far 0.05% is from the SGB targets. It is **not** a recommendation to raise risk.

| Set | Risk | Net % 5y | Final equity | PF | Avg month | Best month | Worst month | Max DD realised | Max DD MTM | Worst day | MC P12 | Neg months |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 0.05% | 32.15% | $13,215 | 1.55 | 0.47% | 1.72% | -0.38% | 1.15% | 1.15% | -0.26% | 0.000 | 14/60 |
| A | 0.25% | 297.29% | $39,729 | 1.51 | 2.36% | 8.80% | -1.87% | 5.65% | 5.65% | -1.29% | 0.000 | 14/60 |
| A | 0.50% | 1,424.17% | $152,417 | 1.45 | 4.78% | 18.05% | -3.74% | 11.05% | 11.05% | -2.57% | 0.079 | 14/60 |
| A | 1.00% | 20,159.66% | $2,025,966 | 1.36 | 9.80% | 37.95% | -7.46% | 21.10% | 21.10% | -5.11% | 0.970 | 14/60 |
| B | 0.05% | 36.47% | $13,647 | 1.56 | 0.52% | 1.89% | -0.36% | 0.70% | 0.70% | -0.26% | 0.000 | 11/60 |
| B | 0.25% | 366.07% | $46,607 | 1.51 | 2.63% | 9.70% | -1.82% | 3.49% | 3.49% | -1.29% | 0.000 | 11/60 |
| B | 0.50% | 1,989.94% | $208,994 | 1.44 | 5.32% | 19.98% | -3.66% | 6.92% | 6.92% | -2.57% | 0.075 | 11/60 |
| B | 1.00% | 37,466.93% | $3,756,693 | 1.36 | 10.91% | 42.43% | -7.34% | 13.57% | 13.57% | -5.10% | 0.965 | 11/60 |

**Reading the table plainly:** 0.05% is deliberately tiny: worst day -0.26%, max DD about 1%, Monte Carlo P12 = 0. Monthly return is 0.47% (A) / 0.52% (B) on average, and the best month is 1.72% / 1.89%, so an 8% stage target cannot be reached in a 30-day stage at this risk. Raising risk multiplies both profit and drawdown. At 0.25% the drawdown is still inside 12% (5.65% A, 3.49% B), and the best month reaches about 8.8%-9.7%, but the worst day is already -1.29% and the average month is only 2.36%-2.63% (still under the 8% stage target over 30 days). At 0.5% Set A touches 11.05% max DD (near the 12% limit) and P12 starts rising (0.079); at 1% Set A has 21.1% max DD, worst day -5.11% (breaches the 5% daily limit) and P12 0.97, so 1% is not SGB-compliant for this portfolio. Do not use a higher risk only to chase the stage targets.

## 6. Combined monthly table at 0.05% risk (2021-01..2025-12)

| Month | Set A month % | Set A cumulative % | Set A negative | Set B month % | Set B cumulative % | Set B negative |
|---|---:|---:|---:|---:|---:|---:|
| 2021-01 | -0.09% | -0.09% | yes | -0.12% | -0.12% | yes |
| 2021-02 | 0.26% | 0.17% | no | 0.48% | 0.36% | no |
| 2021-03 | 0.10% | 0.27% | no | 0.32% | 0.68% | no |
| 2021-04 | 0.69% | 0.97% | no | 0.55% | 1.24% | no |
| 2021-05 | -0.15% | 0.82% | yes | 0.04% | 1.28% | no |
| 2021-06 | 0.93% | 1.75% | no | 1.02% | 2.31% | no |
| 2021-07 | 0.53% | 2.29% | no | 0.67% | 2.99% | no |
| 2021-08 | -0.09% | 2.20% | yes | 0.35% | 3.36% | no |
| 2021-09 | -0.10% | 2.10% | yes | -0.13% | 3.22% | yes |
| 2021-10 | 0.13% | 2.23% | no | 0.10% | 3.33% | no |
| 2021-11 | 0.18% | 2.41% | no | 0.08% | 3.41% | no |
| 2021-12 | 0.91% | 3.34% | no | 1.49% | 4.95% | no |
| 2022-01 | 0.66% | 4.02% | no | 0.82% | 5.82% | no |
| 2022-02 | 0.37% | 4.40% | no | 0.63% | 6.49% | no |
| 2022-03 | 1.00% | 5.45% | no | 0.80% | 7.33% | no |
| 2022-04 | 0.51% | 5.98% | no | 0.51% | 7.88% | no |
| 2022-05 | 0.65% | 6.67% | no | 0.88% | 8.83% | no |
| 2022-06 | -0.22% | 6.44% | yes | -0.21% | 8.60% | yes |
| 2022-07 | 1.27% | 7.79% | no | 1.54% | 10.28% | no |
| 2022-08 | 1.20% | 9.09% | no | 1.10% | 11.49% | no |
| 2022-09 | 0.08% | 9.17% | no | -0.04% | 11.45% | yes |
| 2022-10 | 0.87% | 10.12% | no | 0.91% | 12.46% | no |
| 2022-11 | 0.08% | 10.21% | no | -0.08% | 12.37% | yes |
| 2022-12 | 0.84% | 11.14% | no | 0.93% | 13.41% | no |
| 2023-01 | 0.76% | 11.98% | no | 0.92% | 14.45% | no |
| 2023-02 | 0.50% | 12.55% | no | 0.42% | 14.93% | no |
| 2023-03 | 0.68% | 13.32% | no | 0.84% | 15.89% | no |
| 2023-04 | 1.16% | 14.64% | no | 0.85% | 16.88% | no |
| 2023-05 | 0.07% | 14.72% | no | 0.06% | 16.95% | no |
| 2023-06 | -0.05% | 14.66% | yes | -0.21% | 16.70% | yes |
| 2023-07 | 1.11% | 15.94% | no | 1.01% | 17.88% | no |
| 2023-08 | 1.48% | 17.65% | no | 1.24% | 19.34% | no |
| 2023-09 | 0.42% | 18.15% | no | 0.41% | 19.83% | no |
| 2023-10 | 1.43% | 19.84% | no | 1.46% | 21.58% | no |
| 2023-11 | 1.26% | 21.36% | no | 1.27% | 23.12% | no |
| 2023-12 | -0.15% | 21.18% | yes | 0.11% | 23.25% | no |
| 2024-01 | 0.91% | 22.29% | no | 0.93% | 24.40% | no |
| 2024-02 | 1.72% | 24.39% | no | 1.89% | 26.75% | no |
| 2024-03 | -0.00% | 24.39% | yes | 0.40% | 27.26% | no |
| 2024-04 | 0.92% | 25.53% | no | 0.84% | 28.32% | no |
| 2024-05 | 0.20% | 25.77% | no | 0.43% | 28.88% | no |
| 2024-06 | 0.74% | 26.70% | no | 0.75% | 29.84% | no |
| 2024-07 | 0.71% | 27.61% | no | 0.74% | 30.80% | no |
| 2024-08 | 0.61% | 28.38% | no | 0.58% | 31.57% | no |
| 2024-09 | -0.13% | 28.22% | yes | -0.11% | 31.42% | yes |
| 2024-10 | -0.38% | 27.74% | yes | -0.05% | 31.36% | yes |
| 2024-11 | -0.15% | 27.54% | yes | 0.02% | 31.39% | no |
| 2024-12 | 0.67% | 28.40% | no | 0.54% | 32.10% | no |
| 2025-01 | -0.20% | 28.14% | yes | 0.05% | 32.17% | no |
| 2025-02 | -0.30% | 27.75% | yes | -0.36% | 31.69% | yes |
| 2025-03 | 0.49% | 28.37% | no | 0.45% | 32.28% | no |
| 2025-04 | 0.99% | 29.64% | no | 0.56% | 33.03% | no |
| 2025-05 | -0.22% | 29.35% | yes | -0.12% | 32.87% | yes |
| 2025-06 | 0.11% | 29.50% | no | 0.06% | 32.95% | no |
| 2025-07 | 0.48% | 30.12% | no | 0.56% | 33.70% | no |
| 2025-08 | 0.35% | 30.57% | no | 0.48% | 34.33% | no |
| 2025-09 | 0.05% | 30.63% | no | 0.26% | 34.68% | no |
| 2025-10 | 0.77% | 31.64% | no | 0.96% | 35.97% | no |
| 2025-11 | 0.29% | 32.02% | no | 0.39% | 36.51% | no |
| 2025-12 | 0.09% | 32.15% | no | -0.02% | 36.47% | yes |

Monthly statistics at 0.05% risk:

| Set | Worst month | Worst month % | Best month % | Avg month % | Median month % | Negative months | Best positive month % | Worst negative month % | Longest losing month streak | Longest losing day streak |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 2024-10 | -0.38% | 1.72% | 0.47% | 0.48% | 14/60 | 1.72% | -0.38% | 3 | 5 |
| B | 2025-02 | -0.36% | 1.89% | 0.52% | 0.50% | 11/60 | 1.89% | -0.36% | 2 | 5 |

**Arian's rule - every month positive?** No. Set A has 14 negative months out of 60 (23.3%); Set B has 11 negative months out of 60 (18.3%). Both fail that rule. Month-end open positions: Set A has 0 trades crossing a month boundary; Set B has 4 (all XAUUSD, from the Multi-Agent reference trade list).

## 7. Files

- `results/portfolio_top5/chosen_set.csv` - chosen strategies for Set A and Set B, master stats, configs, notes.
- `results/portfolio_top5/per_strategy_0p05.csv` - per-strategy standalone stats at 0.05% risk.
- `results/portfolio_top5/combined_metrics.csv` - combined portfolio metrics for Set A and Set B at 0.05%, 0.25%, 0.5%, 1%.
- `results/portfolio_top5/combined_monthly_0p05.csv` - monthly combined curve at 0.05% risk for both sets.
- `results/portfolio_top5/combined_trades_0p05_setA.csv / _setB.csv` - combined trade list at 0.05% risk with allocated risk and PnL.
- `results/portfolio_top5/correlation_daily_setA.csv / _setB.csv` - daily PnL correlation matrices.
- `results/portfolio_top5/correlation_trades_setA.csv / _setB.csv` - trade-day PnL correlation matrices.
- `results/portfolio_top5/correlation_pairs_setA.csv / _setB.csv` - pairwise daily and trade-day correlations.
- `results/portfolio_top5/rule_checklist_setA_0p05.csv / _setB_0p05.csv` - rule-by-rule pass/fail checklist.
- `results/portfolio_top5/_summary.json` - all summary values in JSON.

- Code: `python/portfolio_top5/analyze.py` (recomputes everything from trade lists) and `python/portfolio_top5/make_report.py`.

## 8. Plain answer: does it make sense to run on an SGB account at 0.05% risk?

- **Rule compliance:** yes, it is very safe. Worst combined day is -0.26% vs the 5% limit, max DD is 1.15% (Set A) or 0.70% (Set B) vs the 12% limit, max observed open risk is 0.20% of equity, leverage is far below limits, and there are zero crypto weekend entries and zero same-symbol collisions.
- **Profit vs SGB targets:** no. At 0.05% risk the average month is 0.47%-0.52%, the best month is 1.72%-1.89%, and the average day is about $1.76-$2.00 on $10,000. Reaching +8% takes about 17 months (Set A) or 16 months (Set B) at the average rate, not a 30/60-day stage. The expected profit is too small to matter for the SGB targets.
- **Arian's own monthly rule:** fails. 14 negative months (A) and 11 (B) out of 60.
- **Which set I would actually run:** **Set B is the stronger SGB candidate** (5 ROBUST vs 4, net 36.5% vs 32.1% over five years at 0.05%, lower max DD 0.70% vs 1.15%, fewer negative months 11 vs 14) **if** Arian accepts 4 XAUUSD trades held across a month boundary and verifies XAUUSD's contract data, because the XAUUSD trade CSV has no price fields (its mark-to-market is approximated; the realised PnL is exact). **Set A is the fully verified fallback**: all six trade lists have entry prices, exact MTM, zero month-end open trades and zero weekend crypto entries. Neither set reaches the SGB target at 0.05% risk.
- **Do not raise risk to 1% to chase targets:** at 1% the same portfolio breaches the SGB limits (Set A max DD 21.1%, worst day -5.11%, P12 0.97; Set B max DD 13.6%, worst day -5.10%, P12 0.97).
- **Bottom line:** on one SGB account at 0.05% risk the combination is rule-safe but economically too small for the SGB stage targets, and it fails the every-month-positive rule. Running it would be a low-risk forward test / demo, not a plan to pass the SGB stages.

## خلاصهٔ فارسی

این گزارش پرتفوی ۶ راهبرد از فهرست مادر (results/MASTER_PROP_READY_STRATEGIES.md) را روی یک حساب SGB بررسی می‌کند. اندازهٔ هر معامله از ریسک ۱٪ به ۰٫۰۵٪ از موجودی زنده تغییر داده شده و منحنی حساب از روی لیست معاملات ذخیره‌شده دوباره ساخته شده است، نه با جمع درصدها. هزینه‌ها (اسپرد، کمیسیون ۴٫۲۰ دلار بر لات رفت‌وبرگشت در فارکس و فلزات، صفر در شاخص/نفت/کریپتو و سوآپ) داخل همان r هر معامله است؛ با کاهش ریسک به یک‌بیستم، اندازهٔ پوزیشن هم یک‌بیستم می‌شود و چون در ۰٫۰۵٪ هیچ سقف اهرمی فعال نمی‌شود، هزینه‌ها خطی مقیاس می‌شوند. فرض قرارداد DSHUSD همان فرض ریپو است (اسپرد ۰٫۰۳، لات ۱، اهرم ۱۰، ۲۴ ساعته) و تأیید نشده است.

**دو مجموعهٔ متنوع آزمایش شد:** مجموعهٔ الف با ۶ نماد و ۴ راهبرد ROBUST و ۲ راهبرد PROMISING (NDXUSD، DAXEUR، SPXUSD، DSHUSD، ETHUSD، BRNUSD) و مجموعهٔ ب با ۵ راهبرد ROBUST و ۱ PROMISING (به‌جای BRNUSD، راهبرد Multi-Agent روی XAUUSD). در ۰٫۰۵٪ ریسک، مجموعهٔ الف در ۵ سال ۲۰۲۱ تا ۲۰۲۵ بازده ۳۲.۱۵% و مجموعهٔ ب بازده ۳۶.۴۷% دارد. سود ناخالص به زیان (PF) مجموعهٔ الف ۱.۵۵ و مجموعهٔ ب ۱.۵۶ است. بدترین روز مجموعهٔ الف -۰.۲۶% و بدترین روز مجموعهٔ ب -۰.۲۶% است (حد مجاز ۵٪). بیشترین افت سرمایه (Drawdown) در پایان روز برای الف ۱.۱۵% و برای ب ۰.۷۰% است (حد مجاز ۱۲٪). احتمال نقض حد ۱۲٪ در مونت‌کارلو (P۱۲) برای هر دو صفر است. 

**قوانین SGB:** حد ضرر روزانه ۵٪، حد ضرر کل ۱۲٪، اهرم کریپتو ۱:۱۰، نفت ۱:۲۰، شاخص ۱:۱۰۰، ممنوعیت معاملهٔ کریپتو در شنبه/یکشنبه، یک پوزیشن در هر نماد و ریسک هم‌زمان همه پوزیشن‌ها (حداکثر ۰٫۲۰٪ مشاهده‌شده و ۰٫۳۰٪ در بدترین حالت با ۶ پوزیشن) همه پاس می‌شوند. ولی دو مورد مهم پاس نمی‌شود: اول، قانون «هر ماه مثبت» آریان: مجموعهٔ الف ۱۴ ماه منفی از ۶۰ ماه و مجموعهٔ ب ۱۱ ماه منفی از ۶۰ ماه دارد (بیشترین زنجیرهٔ ماه‌های منفی ۳ ماه در الف و ۲ ماه در ب). دوم، هدف‌های مرحله‌ای SGB: میانگین ماهانه الف ۰.۴۷% و ب ۰.۵۲% است و بهترین ماه الف ۱.۷۲% و ب ۱.۸۹% است؛ بنابراین هدف ۸٪ یا ۱۰٪ در ۳۰ روز و هدف ۴٪ یا ۵٪ مرحلهٔ دوم با ریسک ۰٫۰۵٪ قابل دستیابی نیست. رسیدن به ۸٪ با سرعت میانگین حدود ۱۷ ماه (الف) یا ۱۵ ماه (ب) طول می‌کشد و سود روزانه به‌طور میانگین حدود ۱.۷۶ تا ۲.۰۰ دلار روی حساب ۱۰٬۰۰۰ دلاری است. پس سود مورد انتظار برای هدف‌های SGB خیلی کوچک است.

**پوزیشن باز در پایان ماه:** مجموعهٔ الف صفر معاملهٔ عبوری از مرز ماه دارد؛ مجموعهٔ ب ۴ معامله (همه XAUUSD) دارد. **همبستگی:** میانگین همبستگی سود روزانه در مجموعهٔ الف ۰.۰۱۶ و در مجموعهٔ ب ۰.۰۱۴ است؛ بیشتر جفت‌ها نزدیک صفرند و تنها جفت نسبتاً مثبت NDXUSD با SPXUSD است. **حساسیت ریسک:** با ریسک ۰٫۲۵٪ افت سرمایه مجموعهٔ الف به ۵.۶۵% و در ۰٫۵٪ به ۱۱.۰۵% می‌رسد؛ در ۱٪ بدترین روز -۵.۱۱% (نقض حد ۵٪)، افت سرمایه ۲۱.۱۰% (نقض حد ۱۲٪) و P۱۲ برابر ۰.۹۷ است. بنابراین بالا بردن ریسک برای رسیدن به هدف توصیه نمی‌شود و ۰٫۰۵٪ عمداً کوچک است.

**حکم ساده:** اجرای این ترکیب روی حساب SGB با ریسک ۰٫۰۵٪ قوانین ضرر و اهرم را نقض نمی‌کند و بسیار کم‌ریسک است، ولی سود آن برای رسیدن به هدف‌های مرحله‌ای SGB خیلی کوچک است و قانون «هر ماه مثبت» آریان را هم پاس نمی‌کند. اگر باید یکی انتخاب شود، مجموعهٔ ب از نظر تعداد راهبردهای ROBUST و آمار بهتر است، به شرطی که آریان نگه‌داشتن ۴ معاملهٔ XAUUSD در پایان ماه و تأیید مشخصات XAUUSD را بپذیرد؛ در غیر این صورت مجموعهٔ الف با دادهٔ کامل و بدون پوزیشن باز در پایان ماه انتخاب مطمئن‌تر است. از آریان لازم است: تأیید مشخصات دقیق DSHUSD و XAUUSD، تأیید این‌که باز ماندن پوزیشن تا پایان ماه در SGB مجاز است، تأیید اندازهٔ حساب و این‌که آیا با وجود کوچک‌بودن سود، تست فوروارد روی حساب واقعی یا دمو مدنظر است.
