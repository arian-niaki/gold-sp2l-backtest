# Master list of prop-ready strategy candidates — Sarmayegozare Bartar (SGB)

**Date:** 2026-12-26 · **Repo:** `arian-niaki/gold-sp2l-backtest` · **Master CSV:** `results/master_prop_ready_strategies.csv` (one row per entry, exact numbers; 191 rows).

This is the single sorted master list of every strategy and configuration in this repository that could be considered for an SGB prop account. It reads every report in `results/` and the result CSVs behind them. It is sorted by strength: `ROBUST` first, then `PROMISING`, then `WEAK` that still meets the prop loss limits on the numbers, then prop-number passes that were never put through the full validation gate.

## 1. Honest readiness statement (read this first)

**No entry is truly ready to put on a real SGB prop account today. None has a forward (demo or live) test, and none meets all of Arian's own rules.**

- **0 live-ready.** The 13 `ROBUST` entries below passed the repository's full backtest gate (locked holdout, OOS prop loss rules, >=30 OOS trades, walk-forward >=3/4, stable neighbours, Monte Carlo P12 <= 0.50). They are the best backtest-selected candidates, but they are still selected from large searches on 2021–2025 data. Forward-test them on demo first.
- **58 `PROMISING` entries are weaker.** They pass the OOS prop loss gate and trade count, and have either walk-forward >=2/4 or stable neighbours, but not every ROBUST check. Many have MC P12 > 0.50 or unstable neighbours. Treat them as hypotheses only.
- **52 `WEAK` entries meet the prop loss limits on the numbers alone but failed their own report's validation gate** (usually fewer than 30 OOS trades, weak walk-forward or unstable parameters). 7 of them also have negative IS net. They are clearly marked **not validated**.
- **68 prop-number passes are not validated.** These come from prop-specific follow-up reports (ORB NDXUSD, SND LTC/BRN, SND 9-cell hypotheses, ATR-scalp prop filters, multi-agent decision modes). They pass the prop loss limits in their own report, but they did not go through the full repo gate (no walk-forward/Monte Carlo/stability), or have tiny samples, or pass only the closed-trade/static 12% check while trailing/MTM drawdown is larger. **10 of the 68 are marked `prop_numeric_pass_strict = no` in the CSV** (the 6 ATR-scalp rows with DD 12.2–42.7% and 4 LTCUSD 15m leverage rows with DD 12.67–16.66%). None is ready.

**Arian's own rules are not met by any entry:** no strategy has every month positive (the best ROBUST cells still have losing months; worst month is shown for every entry), and all positions can be floating between entry and exit, so "no floating loss at withdrawal" requires flattening before month-end withdrawal. **SGB bans automated trading experts** (only money-management EAs are allowed), so none of these rule-based systems may be run as an EA on SGB; they would need manual execution or a separate broker/account if automation is required.

**Prop limits checked (SGB + Arian's confirmed costs):** daily loss limit 5% of day-start balance (broker 00:00), total loss limit 12% of initial balance, targets 8% then 4% (plan A, 30/60 days) or 10% then 5% (plan B), risk 3% up to 50K and 2% for 100K/200K, leverage 1:100 FX/metals/indices, 1:50 DJI, 1:20 oil, 1:10 crypto, no crypto Saturday/Sunday, profit from trades under 30 seconds capped at 20% of stage target, automated EAs banned (money-management EA allowed), accounts 1,000–200,000 USD. Costs confirmed by Arian today: **4.20 USD per lot flat round trip on FX and metals (charged at open, both sides included), zero commission on indices (incl. Nasdaq), oil and crypto; swap exists.** All repo studies already use $4.20/lot round turn on EURUSD/XAUUSD/XAGUSD, zero commission on indices/oil/crypto, half-spread per side, and 0.015%/day swap, so the cost assumption matches Arian's confirmation. Every study uses **1% risk per trade** (inside the 2%/3% SGB caps; 3% was tested only in the ATR-scalp prop study and breached the 12% limit in most rows). Crypto weekend entries are excluded in the crypto-aware studies; where a study allowed them, the entry is rejected or flagged.

**Note on "the two earlier studies (prop strategy design + SP2L gold 5y)":** no files with those exact names exist in this repository. The earliest studies are `results/REPORT.md` (Fibonacci pullback, 11 symbols, 5y) and `results/REPORT_BTB.md` (BTB/SP2L, 11 symbols, 5y, includes gold), and the prop-specific study is `results/REPORT_SCALP_FILTERS_PROP.md`. All are covered here and none of their rows passed a full validation gate.

## 2. Counts by group

| Group | Entries | Meaning |
|---|---:|---|
| 1. ROBUST | 13 | Full backtest gate passed. Best candidates; still not live-tested. |
| 2. PROMISING | 58 | OOS prop gate + >=30 OOS trades + (WF>=2/4 or stable), not all ROBUST checks. |
| 3. WEAK (prop limits met) | 52 | Report graded WEAK; positive OOS and prop pass but fails trade-count/WF/stability (7 also IS<=0). Not validated. |
| 4. Prop-number pass, not validated | 68 | Prop-specific or mode/follow-up rows that pass prop loss numbers but lack the full gate. Not validated. |
| **Total** | **191** | |

By study:

- ROBUST: Trend-Pullback (4), Multi-Agent reference (3), Agent Teams BREAKOUT (2), ORB 11-symbol (2), Agent Teams: META (1), Multi-Agent capped +/-8R (1)
- PROMISING: Trend-Pullback (15), Multi-Agent reference (10), Agent Teams PRICE_ACTION_SMC (6), ORB 11-symbol (6), Multi-Agent capped +/-8R (5), Agent Teams: META (4), Agent Teams BREAKOUT (3), Agent Teams MOMENTUM (3), Primitive Discovery (3), OR Momentum (2), Agent Teams TREND (1)
- WEAK (prop limits met): Trend-Pullback (12), Primitive Discovery (7), SWEEP>BOS>FVG>FIB (7), ORB 11-symbol (6), Agent Teams PRICE_ACTION_SMC (4), Agent Teams: META (4), OR Momentum (4), Agent Teams BREAKOUT (3), Agent Teams MOMENTUM (2), Agent Teams TREND (2), Agent Teams MEAN_REVERSION (1)
- Prop-number pass, not validated: SND LTC/BRN follow-up (22), Multi-Agent mode MAJORITY (13), Multi-Agent mode VETO_STRICT (11), Multi-Agent mode UNANIMITY (9), ATR scalp + filter (6), SND 9-cell hypothesis (5), ORB NDXUSD prop study (2)

## 3. ROBUST — full validation gate passed (13)

| # | Strategy | Cell | IS net % | IS tr | OOS net % | OOS tr | OOS PF | OOS WR % | OOS DD % | OOS worst-day loss % | WF pos/4 | MC P12 | Stab % | Stable | Worst month % | Source report |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Trend-Pullback | NDXUSD 5m | 83.70 | 165 | 22.12 | 70 | 1.47 | 38.6 | 7.51 | 0.99 | 3 | 0.212 | 90.0 | yes | -5.68 | TREND_PULLBACK_11SYMBOLS |
| 2 | ORB 11-symbol | DAXEUR 5m | 59.84 | 425 | 21.91 | 174 | 1.33 | 47.7 | 10.39 | 1.00 | 3 | 0.168 | 96.2 | yes | -5.40 | ORB_11SYMBOLS_MULTITF |
| 3 | Multi-Agent capped +/-8R | DAXEUR 15m | 60.16 | 256 | 20.10 | 127 | 1.51 | 57.5 | 6.48 | 2.52 | 3 | 0.060 | 80.0 | yes | -3.31 | MULTIAGENT_MODES_AND_DISCOVERY |
| 4 | Agent Teams: META | NDXUSD 15m | 63.23 | 235 | 19.03 | 148 | 1.28 | 48.0 | 7.09 | 2.03 | 3 | 0.248 | 75.0 | yes | -3.41 | AGENT_TEAMS_11SYMBOLS |
| 5 | Agent Teams BREAKOUT | NDXUSD 3m | 18.82 | 355 | 19.00 | 169 | 1.48 | 59.2 | 4.95 | 1.00 | 3 | 0.008 | 100.0 | yes | -2.97 | AGENT_TEAMS_11SYMBOLS |
| 6 | Multi-Agent reference | XAUUSD 15m | 95.12 | 217 | 18.26 | 141 | 1.25 | 48.2 | 7.23 | 1.20 | 3 | 0.339 | 100.0 | yes | -4.42 | MULTIAGENT_11SYMBOLS + MULTIAGENT_MODES_AND_DISCOVERY (capped rerun identical) |
| 7 | Multi-Agent reference | DAXEUR 15m | 60.16 | 256 | 14.93 | 116 | 1.38 | 53.4 | 7.44 | 2.52 | 3 | 0.096 | 60.0 | yes | -3.31 | MULTIAGENT_11SYMBOLS |
| 8 | ORB 11-symbol | NDXUSD 15m | 73.45 | 226 | 13.80 | 102 | 1.28 | 53.9 | 6.46 | 1.31 | 3 | 0.153 | 92.2 | yes | -4.00 | ORB_11SYMBOLS_MULTITF |
| 9 | Trend-Pullback | SPXUSD 15m | 75.47 | 327 | 6.72 | 143 | 1.10 | 39.9 | 9.53 | 1.42 | 3 | 0.372 | 90.2 | yes | -5.12 | TREND_PULLBACK_11SYMBOLS |
| 10 | Agent Teams BREAKOUT | NDXUSD 1m | 30.94 | 293 | 3.68 | 124 | 1.12 | 48.4 | 5.33 | 1.00 | 3 | 0.068 | 66.7 | yes | -3.67 | AGENT_TEAMS_11SYMBOLS |
| 11 | Trend-Pullback | DSHUSD 5m | 47.21 | 370 | 3.13 | 187 | 1.25 | 48.1 | 2.15 | 0.45 | 3 | 0.000 | 77.5 | yes | -3.56 | TREND_PULLBACK_11SYMBOLS |
| 12 | Multi-Agent reference | NDXUSD 1m | 68.28 | 209 | 2.75 | 73 | 1.07 | 39.7 | 8.05 | 1.03 | 3 | 0.330 | 60.0 | yes | -3.94 | MULTIAGENT_11SYMBOLS + MULTIAGENT_MODES_AND_DISCOVERY (capped rerun identical) |
| 13 | Trend-Pullback | DSHUSD 1m | 184.37 | 264 | 0.97 | 101 | 1.26 | 31.7 | 0.76 | 0.46 | 4 | 0.000 | 87.5 | yes | -5.33 | TREND_PULLBACK_11SYMBOLS |

All ROBUST rows have OOS prop pass, OOS trades >=30, OOS DD <=12%, worst day loss <=5%, WF >=3/4, stable neighbours and MC P12 <=0.50 (checked in the CSV column `prop_numeric_pass_strict`). `Stable` shows the source stability check (yes/no, or the neighbour count where the report used that).

### 3.1 ROBUST exact rules

**1. Trend-Pullback — NDXUSD 5m — ROBUST.**
- Session: 09:30-16:00 ET (US holiday calendar). Filters: filter=combo_vwap_htf1_prevny; trend/entry rules in config_exact.
- R target: 3.0R. Stop: ATR x 1.5; min 0.5 ATR; max 200.0 pts. Risk: 1% fractional (lot_step floor, costs in denominator). Caps: 1 trade/day, flatten before close, daily loss budget cap $800, leverage cap.
- Exact config: `30m/0/0.0/0.35/20/1.25/VWAP/gate1/cont0.25/ATR8/0.1/1.5/0.5/200.0/3.0/180/10/combo_vwap_htf1_prevny/BOTH/risk_1pct`.
- IS 83.70% (165 trades); OOS 22.12% (70 trades, PF 1.47, WR 38.6%, DD 7.51%, worst day 0.99%); WF 3/4; MC P12 0.212; stability 90.0% (stable=yes); worst month -5.68%; flags: LOW_OOS_RETENTION. Source: `results/REPORT_TREND_PULLBACK_11SYMBOLS.md`.

**2. ORB 11-symbol — DAXEUR 5m — ROBUST.**
- Session: symbol local session (US indices 09:30-16:00 NY; DAX 09:00-17:30 Berlin; FX/metals/oil 08:00-17:00 London; crypto 24h UTC). Filters: filter=htf1 (none/vwap/htf1/prev_ny).
- R target: 6.0R (TP = 6.0 x SL distance). Stop: 1.0 x OR size. Risk: 1% equity / (SL + one slippage), leverage cap 1:100 (crypto 1:10). Caps: 1 trade/day, no overnight, stop-first, one position.
- Exact config: `range=60m; buffer=0.0xOR; SL=1.0xOR; TP=6.0xSL; exit=90m before session close; filter=htf1; mode=BOTH`.
- IS 59.84% (425 trades); OOS 21.91% (174 trades, PF 1.33, WR 47.7%, DD 10.39%, worst day 1.00%); WF 3/4; MC P12 0.168; stability 96.2% (stable=yes); worst month -5.40%; flags: none. Source: `results/REPORT_ORB_11SYMBOLS_MULTITF.md`.

**3. Multi-Agent capped +/-8R — DAXEUR 15m — ROBUST.**
- Session: ET session clock; session gate per module (UTC windows). Filters: route=trend_up:orb|orb_base|trend_down:or_momentum|orm_base|ranging:fib_pullback|fib_V1|high_vol:snd|snd_setforget.
- R target: per routed module preset (see config_exact). Stop: per routed module preset (see config_exact). Risk: 1% fractional. Caps: R clipped +/-8R; risk-manager veto (20-trade R < -6 or last 4 losses); 1 position at a time.
- Exact config: `vote_min=-0.2;factor_weight=0.0;recent_look=40;min_regime_trades=3;route=trend_up:orb|orb_base|trend_down:or_momentum|orm_base|ranging:fib_pullback|fib_V1|high_vol:snd|snd_setforget`.
- IS 60.16% (256 trades); OOS 20.10% (127 trades, PF 1.51, WR 57.5%, DD 6.48%, worst day 2.52%); WF 3/4; MC P12 0.060; stability 80.0% (stable=yes); worst month -3.31%; flags: LOW_OOS_RETENTION. Source: `results/REPORT_MULTIAGENT_MODES_AND_DISCOVERY.md`.

**4. Agent Teams: META — NDXUSD 15m — ROBUST.**
- Session: ET session clock (weekdays); team session/universe gate. Filters: route=selected=TREND,MEAN_REVERSION,BREAKOUT,PRICE_ACTION_SMC,MOMENTUM;agreement_window=current_or_prior_trading_day.
- R target: per routed module preset (see config_exact). Stop: per routed module preset (see config_exact). Risk: 1% fractional. Caps: R clipped +/-8R; VETO_STRICT: 2% daily stop, max 2 losses/day, skip day after >=3% prior-day loss, 8% peak-DD guard, high-vol conflict block, 1 position at a time.
- Exact config: `best_cfg=mask=11111;agreement_threshold=2; threshold=2; route=selected=TREND,MEAN_REVERSION,BREAKOUT,PRICE_ACTION_SMC,MOMENTUM;agreement_window=current_or_prior_trading_day`.
- IS 63.23% (235 trades); OOS 19.03% (148 trades, PF 1.28, WR 48.0%, DD 7.09%, worst day 2.03%); WF 3/4; MC P12 0.248; stability 75.0% (stable=yes); worst month -3.41%; flags: none. Source: `results/REPORT_AGENT_TEAMS_11SYMBOLS.md`.

**5. Agent Teams BREAKOUT — NDXUSD 3m — ROBUST.**
- Session: ET session clock (weekdays); team session/universe gate. Filters: route=trend_up:orb|orb_base|trend_down:orb|orb_base|ranging:orb|orb_base|high_vol:or_momentum|orm_slow.
- R target: per routed module preset (see config_exact). Stop: per routed module preset (see config_exact). Risk: 1% fractional. Caps: R clipped +/-8R; VETO_STRICT: 2% daily stop, max 2 losses/day, skip day after >=3% prior-day loss, 8% peak-DD guard, high-vol conflict block, 1 position at a time.
- Exact config: `best_cfg=orb|orb_base; threshold=0.4; route=trend_up:orb|orb_base|trend_down:orb|orb_base|ranging:orb|orb_base|high_vol:or_momentum|orm_slow`.
- IS 18.82% (355 trades); OOS 19.00% (169 trades, PF 1.48, WR 59.2%, DD 4.95%, worst day 1.00%); WF 3/4; MC P12 0.008; stability 100.0% (stable=yes); worst month -2.97%; flags: none. Source: `results/REPORT_AGENT_TEAMS_11SYMBOLS.md`.

**6. Multi-Agent reference — XAUUSD 15m — ROBUST.**
- Session: ET session clock; session gate per module (UTC windows). Filters: route=trend_up:trend_pullback|tp_wide|trend_down:btb_sp2l|btb_3R|ranging:snd|snd_setforget|high_vol:trend_pullback|tp_wide.
- R target: per routed module preset (see config_exact). Stop: per routed module preset (see config_exact). Risk: 1% fractional. Caps: risk-manager veto (20-trade R < -6 or last 4 losses); 1 position at a time.
- Exact config: `vote_min=0.0;factor_weight=0.0;recent_look=40;min_regime_trades=3;route=trend_up:trend_pullback|tp_wide|trend_down:btb_sp2l|btb_3R|ranging:snd|snd_setforget|high_vol:trend_pullback|tp_wide`.
- IS 95.12% (217 trades); OOS 18.26% (141 trades, PF 1.25, WR 48.2%, DD 7.23%, worst day 1.20%); WF 3/4; MC P12 0.339; stability 100.0% (stable=yes); worst month -4.42%; flags: LOW_OOS_RETENTION. Source: `results/REPORT_MULTIAGENT_11SYMBOLS.md + results/REPORT_MULTIAGENT_MODES_AND_DISCOVERY.md (capped rerun identical)`.

**7. Multi-Agent reference — DAXEUR 15m — ROBUST.**
- Session: ET session clock; session gate per module (UTC windows). Filters: route=trend_up:orb|orb_base|trend_down:or_momentum|orm_base|ranging:fib_pullback|fib_V1|high_vol:snd|snd_setforget.
- R target: per routed module preset (see config_exact). Stop: per routed module preset (see config_exact). Risk: 1% fractional. Caps: risk-manager veto (20-trade R < -6 or last 4 losses); 1 position at a time.
- Exact config: `vote_min=-0.2;factor_weight=0.0;recent_look=40;min_regime_trades=3;route=trend_up:orb|orb_base|trend_down:or_momentum|orm_base|ranging:fib_pullback|fib_V1|high_vol:snd|snd_setforget`.
- IS 60.16% (256 trades); OOS 14.93% (116 trades, PF 1.38, WR 53.4%, DD 7.44%, worst day 2.52%); WF 3/4; MC P12 0.096; stability 60.0% (stable=yes); worst month -3.31%; flags: LOW_OOS_RETENTION. Source: `results/REPORT_MULTIAGENT_11SYMBOLS.md`.

**8. ORB 11-symbol — NDXUSD 15m — ROBUST.**
- Session: symbol local session (US indices 09:30-16:00 NY; DAX 09:00-17:30 Berlin; FX/metals/oil 08:00-17:00 London; crypto 24h UTC). Filters: filter=prev_ny (none/vwap/htf1/prev_ny).
- R target: 6.0R (TP = 6.0 x SL distance). Stop: 1.0 x OR size. Risk: 1% equity / (SL + one slippage), leverage cap 1:100 (crypto 1:10). Caps: 1 trade/day, no overnight, stop-first, one position.
- Exact config: `range=15m; buffer=0.0xOR; SL=1.0xOR; TP=6.0xSL; exit=90m before session close; filter=prev_ny; mode=BUY`.
- IS 73.45% (226 trades); OOS 13.80% (102 trades, PF 1.28, WR 53.9%, DD 6.46%, worst day 1.31%); WF 3/4; MC P12 0.153; stability 92.2% (stable=yes); worst month -4.00%; flags: none. Source: `results/REPORT_ORB_11SYMBOLS_MULTITF.md`.

**9. Trend-Pullback — SPXUSD 15m — ROBUST.**
- Session: 09:30-16:00 ET (US holiday calendar). Filters: filter=none; trend/entry rules in config_exact.
- R target: 3.0R. Stop: ATR x 1.0; min 0.5 ATR; max 80.0 pts. Risk: 1% fractional (lot_step floor, costs in denominator). Caps: 1 trade/day, flatten before close, daily loss budget cap $800, leverage cap.
- Exact config: `60m/1/0.0/0.35/9/2.0/VWAP/gate0/cont0.25/ATR8/0.1/1.0/0.5/80.0/3.0/150/10/none/BUY/risk_1pct`.
- IS 75.47% (327 trades); OOS 6.72% (143 trades, PF 1.10, WR 39.9%, DD 9.53%, worst day 1.42%); WF 3/4; MC P12 0.372; stability 90.2% (stable=yes); worst month -5.12%; flags: LOW_OOS_RETENTION. Source: `results/REPORT_TREND_PULLBACK_11SYMBOLS.md`.

**10. Agent Teams BREAKOUT — NDXUSD 1m — ROBUST.**
- Session: ET session clock (weekdays); team session/universe gate. Filters: route=trend_up:or_momentum|orm_slow|trend_down:orb|orb_base|ranging:orb|orb_base|high_vol:orb|orb_wide.
- R target: per routed module preset (see config_exact). Stop: per routed module preset (see config_exact). Risk: 1% fractional. Caps: R clipped +/-8R; VETO_STRICT: 2% daily stop, max 2 losses/day, skip day after >=3% prior-day loss, 8% peak-DD guard, high-vol conflict block, 1 position at a time.
- Exact config: `best_cfg=or_momentum|orm_slow; threshold=0.0; route=trend_up:or_momentum|orm_slow|trend_down:orb|orb_base|ranging:orb|orb_base|high_vol:orb|orb_wide`.
- IS 30.94% (293 trades); OOS 3.68% (124 trades, PF 1.12, WR 48.4%, DD 5.33%, worst day 1.00%); WF 3/4; MC P12 0.068; stability 66.7% (stable=yes); worst month -3.67%; flags: none. Source: `results/REPORT_AGENT_TEAMS_11SYMBOLS.md`.

**11. Trend-Pullback — DSHUSD 5m — ROBUST.**
- Session: 09:30-16:00 ET (US holiday calendar). Filters: filter=none; trend/entry rules in config_exact.
- R target: 1.5R. Stop: swing12 +/- 0.25 ATR; min 1.0 ATR; max 200.0 pts. Risk: 1% fractional (lot_step floor, costs in denominator). Caps: 1 trade/day, flatten before close, daily loss budget cap $800, leverage cap.
- Exact config: `30m/1/0.0/0.5/9/2.0/VWAP/gate0/cont0.0/swing12/0.25/1.0/1.0/200.0/1.5/180/30/none/SELL/risk_1pct`.
- IS 47.21% (370 trades); OOS 3.13% (187 trades, PF 1.25, WR 48.1%, DD 2.15%, worst day 0.45%); WF 3/4; MC P12 0.000; stability 77.5% (stable=yes); worst month -3.56%; flags: LOW_OOS_RETENTION. Source: `results/REPORT_TREND_PULLBACK_11SYMBOLS.md`.

**12. Multi-Agent reference — NDXUSD 1m — ROBUST.**
- Session: ET session clock; session gate per module (UTC windows). Filters: route=trend_up:or_momentum|orm_base|trend_down:trend_pullback|tp_wide|ranging:orb|orb_tight|high_vol:orb|orb_wide.
- R target: per routed module preset (see config_exact). Stop: per routed module preset (see config_exact). Risk: 1% fractional. Caps: risk-manager veto (20-trade R < -6 or last 4 losses); 1 position at a time.
- Exact config: `vote_min=0.2;factor_weight=0.0;recent_look=20;min_regime_trades=3;route=trend_up:or_momentum|orm_base|trend_down:trend_pullback|tp_wide|ranging:orb|orb_tight|high_vol:orb|orb_wide`.
- IS 68.28% (209 trades); OOS 2.75% (73 trades, PF 1.07, WR 39.7%, DD 8.05%, worst day 1.03%); WF 3/4; MC P12 0.330; stability 60.0% (stable=yes); worst month -3.94%; flags: LOW_OOS_RETENTION. Source: `results/REPORT_MULTIAGENT_11SYMBOLS.md + results/REPORT_MULTIAGENT_MODES_AND_DISCOVERY.md (capped rerun identical)`.

**13. Trend-Pullback — DSHUSD 1m — ROBUST.**
- Session: 09:30-16:00 ET (US holiday calendar). Filters: filter=none; trend/entry rules in config_exact.
- R target: 2.0R. Stop: swing4 +/- 0.25 ATR; min 0.5 ATR; max 80.0 pts. Risk: 1% fractional (lot_step floor, costs in denominator). Caps: 1 trade/day, flatten before close, daily loss budget cap $800, leverage cap.
- Exact config: `90m/1/0.5/0.65/34/0.5/EMA/gate0/cont0.0/swing4/0.25/1.0/0.5/80.0/2.0/270/60/none/BOTH/risk_1pct`.
- IS 184.37% (264 trades); OOS 0.97% (101 trades, PF 1.26, WR 31.7%, DD 0.76%, worst day 0.46%); WF 4/4; MC P12 0.000; stability 87.5% (stable=yes); worst month -5.33%; flags: LOW_OOS_RETENTION. Source: `results/REPORT_TREND_PULLBACK_11SYMBOLS.md`.

## 4. PROMISING (58)

All rows pass the OOS prop loss gate and have >=30 OOS trades, and have either WF >=2/4 or stable neighbours. They are not ROBUST: MC P12 can be high, neighbours can be unstable, or WF can be <3/4. Exact config, session, filters, R target, stop, risk, caps and flags for every row are in `results/master_prop_ready_strategies.csv`.

| # | Strategy | Cell | IS net % | IS tr | OOS net % | OOS tr | OOS PF | OOS WR % | OOS DD % | OOS worst-day loss % | WF pos/4 | MC P12 | Stab % | Stable | Worst month % | Source report |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 14 | OR Momentum | DAXEUR 5m | 102.81 | 98 | 93.06 | 47 | 2.66 | 61.7 | 8.61 | 3.91 | 1 | 0.326 | 93.3 | yes | -4.31 | OR_MOMENTUM_11SYMBOLS |
| 15 | Multi-Agent reference | XAUUSD 5m | 53.26 | 217 | 32.60 | 145 | 1.33 | 42.8 | 9.98 | 3.35 | 0 | 0.475 | 80.0 | yes | -3.43 | MULTIAGENT_11SYMBOLS + MULTIAGENT_MODES_AND_DISCOVERY (capped rerun identical) |
| 16 | Multi-Agent reference | SPXUSD 15m | 62.96 | 334 | 24.42 | 134 | 1.34 | 48.5 | 6.22 | 1.53 | 1 | 0.180 | 100.0 | yes | -7.57 | MULTIAGENT_11SYMBOLS + MULTIAGENT_MODES_AND_DISCOVERY (capped rerun identical) |
| 17 | Trend-Pullback | DAXEUR 15m | 77.77 | 237 | 24.38 | 84 | 1.67 | 48.8 | 8.30 | 1.13 | 2 | 0.038 | 90.2 | yes | -7.12 | TREND_PULLBACK_11SYMBOLS |
| 18 | Multi-Agent reference | DJIUSD 3m | 76.14 | 335 | 23.67 | 137 | 1.52 | 55.5 | 6.91 | 1.01 | 1 | 0.026 | 60.0 | yes | -4.73 | MULTIAGENT_11SYMBOLS |
| 19 | Multi-Agent capped +/-8R | DJIUSD 3m | 74.35 | 334 | 23.67 | 137 | 1.52 | 55.5 | 6.91 | 1.01 | 1 | 0.026 | 60.0 | yes | -4.20 | MULTIAGENT_MODES_AND_DISCOVERY |
| 20 | Multi-Agent reference | SPXUSD 5m | 92.20 | 509 | 20.10 | 225 | 1.24 | 52.0 | 7.96 | 1.09 | 2 | 0.298 | 60.0 | yes | -4.50 | MULTIAGENT_11SYMBOLS + MULTIAGENT_MODES_AND_DISCOVERY (capped rerun identical) |
| 21 | Trend-Pullback | ETHUSD 15m | 54.09 | 180 | 19.31 | 76 | 1.56 | 44.7 | 7.94 | 0.96 | 2 | 0.062 | 92.5 | yes | -3.61 | TREND_PULLBACK_11SYMBOLS |
| 22 | Multi-Agent capped +/-8R | ETHUSD 1m | 38.31 | 64 | 17.90 | 44 | 1.56 | 36.4 | 4.25 | 1.16 | 1 | 0.123 | 80.0 | yes | -3.45 | MULTIAGENT_MODES_AND_DISCOVERY |
| 23 | Multi-Agent reference | SPXUSD 3m | 91.73 | 291 | 17.78 | 136 | 1.37 | 55.9 | 5.10 | 1.03 | 1 | 0.078 | 80.0 | yes | -3.89 | MULTIAGENT_11SYMBOLS |
| 24 | Primitive Discovery | NDXUSD 5m | 46.53 | 327 | 16.98 | 123 | 1.27 | 49.6 | 6.74 | 2.02 | 4 | 0.229 | 47.6 | no | -6.54 | MULTIAGENT_MODES_AND_DISCOVERY (Part 2) |
| 25 | Agent Teams: META | ETHUSD 15m | 121.38 | 226 | 16.30 | 60 | 1.90 | 65.0 | 5.11 | 2.16 | 4 | 0.004 | 50.0 | no | -3.09 | AGENT_TEAMS_11SYMBOLS |
| 26 | Trend-Pullback | DAXEUR 3m | 51.43 | 192 | 16.01 | 78 | 1.33 | 39.7 | 9.81 | 0.98 | 2 | 0.245 | 87.5 | yes | -5.67 | TREND_PULLBACK_11SYMBOLS |
| 27 | Multi-Agent reference | DAXEUR 5m | 86.54 | 183 | 15.32 | 77 | 1.31 | 37.7 | 7.39 | 2.12 | 0 | 0.301 | 60.0 | yes | -3.52 | MULTIAGENT_11SYMBOLS |
| 28 | Multi-Agent capped +/-8R | DAXEUR 5m | 86.49 | 183 | 15.32 | 77 | 1.31 | 37.7 | 7.39 | 2.12 | 0 | 0.301 | 60.0 | yes | -3.52 | MULTIAGENT_MODES_AND_DISCOVERY |
| 29 | Multi-Agent reference | XAUUSD 3m | 35.97 | 236 | 14.87 | 175 | 1.13 | 41.7 | 10.50 | 3.23 | 1 | 0.743 | 100.0 | yes | -5.44 | MULTIAGENT_11SYMBOLS + MULTIAGENT_MODES_AND_DISCOVERY (capped rerun identical) |
| 30 | Multi-Agent capped +/-8R | SPXUSD 3m | 85.83 | 374 | 13.98 | 156 | 1.24 | 53.2 | 6.31 | 1.11 | 1 | 0.207 | 60.0 | yes | -6.36 | MULTIAGENT_MODES_AND_DISCOVERY |
| 31 | Agent Teams PRICE_ACTION_SMC | ETHUSD 15m | 45.14 | 258 | 13.42 | 153 | 1.34 | 62.1 | 7.38 | 2.06 | 2 | 0.148 | 56.2 | no | -4.25 | AGENT_TEAMS_11SYMBOLS |
| 32 | ORB 11-symbol | NDXUSD 5m | 111.42 | 223 | 9.37 | 101 | 1.14 | 35.6 | 8.56 | 1.11 | 3 | 0.547 | 75.5 | yes | -5.51 | ORB_11SYMBOLS_MULTITF |
| 33 | Multi-Agent reference | SPXUSD 1m | 72.58 | 428 | 9.20 | 196 | 1.15 | 53.6 | 6.93 | 1.11 | 2 | 0.249 | 80.0 | yes | -4.35 | MULTIAGENT_11SYMBOLS |
| 34 | Multi-Agent capped +/-8R | SPXUSD 1m | 67.75 | 427 | 9.20 | 196 | 1.15 | 53.6 | 6.93 | 1.11 | 1 | 0.249 | 100.0 | yes | -4.35 | MULTIAGENT_MODES_AND_DISCOVERY |
| 35 | Agent Teams BREAKOUT | ETHUSD 15m | 34.29 | 97 | 8.85 | 32 | 1.57 | 53.1 | 5.03 | 2.16 | 2 | 0.014 | 100.0 | yes | -3.35 | AGENT_TEAMS_11SYMBOLS |
| 36 | OR Momentum | SPXUSD 1m | 64.30 | 114 | 7.98 | 60 | 1.19 | 33.3 | 7.94 | 1.51 | 2 | 0.344 | 80.0 | yes | -3.19 | OR_MOMENTUM_11SYMBOLS |
| 37 | ORB 11-symbol | NDXUSD 1m | 112.12 | 223 | 6.98 | 101 | 1.10 | 35.6 | 10.53 | 3.22 | 1 | 0.618 | 66.0 | yes | -5.51 | ORB_11SYMBOLS_MULTITF |
| 38 | Agent Teams TREND | XAUUSD 5m | 12.87 | 71 | 6.66 | 36 | 1.30 | 44.4 | 7.33 | 1.19 | 2 | 0.057 | 100.0 | no | -3.44 | AGENT_TEAMS_11SYMBOLS |
| 39 | Agent Teams MOMENTUM | SPXUSD 15m | 15.71 | 196 | 6.48 | 30 | 1.53 | 53.3 | 3.15 | 2.05 | 1 | 0.007 | 76.5 | yes | -2.79 | AGENT_TEAMS_11SYMBOLS |
| 40 | Agent Teams: META | DSHUSD 15m | 7.22 | 88 | 6.45 | 31 | 2.12 | 71.0 | 3.30 | 2.00 | 2 | 0.000 | 37.5 | no | -4.12 | AGENT_TEAMS_11SYMBOLS |
| 41 | Trend-Pullback | ETHUSD 3m | 16.20 | 63 | 6.27 | 32 | 1.38 | 43.8 | 4.35 | 0.96 | 0 | 0.017 | 87.5 | yes | -1.95 | TREND_PULLBACK_11SYMBOLS |
| 42 | Agent Teams: META | NDXUSD 3m | 23.41 | 216 | 5.93 | 51 | 1.40 | 62.7 | 3.21 | 1.00 | 2 | 0.003 | 75.0 | no | -4.03 | AGENT_TEAMS_11SYMBOLS |
| 43 | Trend-Pullback | LTCUSD 15m | 8.91 | 77 | 5.90 | 38 | 1.96 | 36.8 | 1.82 | 0.51 | 1 | 0.000 | 90.2 | yes | -0.83 | TREND_PULLBACK_11SYMBOLS |
| 44 | ORB 11-symbol | EURUSD 15m | 35.73 | 79 | 5.30 | 33 | 1.27 | 42.4 | 6.86 | 1.10 | 2 | 0.078 | 64.7 | yes | -4.83 | ORB_11SYMBOLS_MULTITF |
| 45 | Agent Teams: META | NDXUSD 5m | 93.71 | 773 | 5.22 | 43 | 1.58 | 41.9 | 3.46 | 2.03 | 4 | 0.000 | 50.0 | no | -3.91 | AGENT_TEAMS_11SYMBOLS |
| 46 | Trend-Pullback | ETHUSD 3m | 38.01 | 144 | 4.93 | 68 | 1.15 | 38.2 | 6.35 | 0.97 | 2 | 0.196 | 78.0 | yes | -3.57 | TREND_PULLBACK_11SYMBOLS |
| 47 | ORB 11-symbol | ETHUSD 5m | 64.46 | 131 | 4.86 | 57 | 1.14 | 38.6 | 10.21 | 1.18 | 1 | 0.316 | 73.6 | yes | -4.83 | ORB_11SYMBOLS_MULTITF |
| 48 | Trend-Pullback | DAXEUR 5m | 25.60 | 138 | 4.60 | 75 | 1.14 | 50.7 | 6.01 | 1.00 | 1 | 0.159 | 85.0 | yes | -3.87 | TREND_PULLBACK_11SYMBOLS |
| 49 | Agent Teams BREAKOUT | DAXEUR 5m | 4.87 | 188 | 4.46 | 54 | 1.60 | 48.1 | 2.04 | 1.00 | 3 | 0.000 | 64.3 | no | -1.84 | AGENT_TEAMS_11SYMBOLS |
| 50 | Trend-Pullback | LTCUSD 3m | 11.71 | 87 | 4.24 | 42 | 1.92 | 50.0 | 1.96 | 0.35 | 0 | 0.000 | 95.1 | yes | -1.05 | TREND_PULLBACK_11SYMBOLS |
| 51 | ORB 11-symbol | DAXEUR 3m | 54.53 | 233 | 3.97 | 111 | 1.06 | 39.6 | 10.88 | 1.00 | 3 | 0.552 | 77.4 | yes | -5.43 | ORB_11SYMBOLS_MULTITF |
| 52 | Trend-Pullback | DAXEUR 5m | 57.13 | 107 | 3.52 | 39 | 1.15 | 30.8 | 11.04 | 0.98 | 1 | 0.141 | 85.0 | yes | -3.71 | TREND_PULLBACK_11SYMBOLS |
| 53 | Primitive Discovery | DAXEUR 5m | 13.51 | 143 | 3.13 | 71 | 1.11 | 46.5 | 6.19 | 1.61 | 3 | 0.116 | 23.8 | no | -3.54 | MULTIAGENT_MODES_AND_DISCOVERY (Part 2) |
| 54 | Trend-Pullback | DSHUSD 3m | 59.57 | 373 | 2.79 | 145 | 1.26 | 28.3 | 2.72 | 0.61 | 1 | 0.000 | 87.5 | yes | -2.51 | TREND_PULLBACK_11SYMBOLS |
| 55 | Multi-Agent reference | DJIUSD 1m | 89.56 | 162 | 2.78 | 40 | 1.16 | 57.5 | 4.03 | 3.21 | 2 | 0.032 | 40.0 | no | -5.71 | MULTIAGENT_11SYMBOLS |
| 56 | Agent Teams PRICE_ACTION_SMC | DSHUSD 15m | 30.23 | 235 | 2.68 | 96 | 1.41 | 81.2 | 1.55 | 0.98 | 3 | 0.000 | 0.0 | no | -3.01 | AGENT_TEAMS_11SYMBOLS |
| 57 | Trend-Pullback | LTCUSD 15m | 20.30 | 750 | 2.36 | 334 | 1.05 | 49.1 | 8.30 | 0.68 | 1 | 0.034 | 90.0 | yes | -3.22 | TREND_PULLBACK_11SYMBOLS |
| 58 | Agent Teams BREAKOUT | DAXEUR 15m | 18.57 | 76 | 2.35 | 41 | 1.27 | 56.1 | 3.07 | 1.02 | 3 | 0.000 | 92.9 | no | -1.00 | AGENT_TEAMS_11SYMBOLS |
| 59 | Agent Teams PRICE_ACTION_SMC | LTCUSD 5m | 4.20 | 171 | 2.26 | 67 | 2.83 | 86.6 | 0.35 | 0.18 | 2 | 0.000 | 43.8 | no | -1.94 | AGENT_TEAMS_11SYMBOLS |
| 60 | Agent Teams MOMENTUM | DAXEUR 15m | 11.34 | 159 | 2.23 | 85 | 1.07 | 47.1 | 5.53 | 2.20 | 2 | 0.194 | 100.0 | no | -3.58 | AGENT_TEAMS_11SYMBOLS |
| 61 | Multi-Agent reference | BRNUSD 15m | 41.84 | 125 | 2.01 | 40 | 1.07 | 35.0 | 7.52 | 1.54 | 1 | 0.294 | 60.0 | yes | -4.73 | MULTIAGENT_11SYMBOLS + MULTIAGENT_MODES_AND_DISCOVERY (capped rerun identical) |
| 62 | Agent Teams MOMENTUM | NDXUSD 5m | 25.91 | 512 | 1.97 | 33 | 1.34 | 39.4 | 2.29 | 1.07 | 4 | 0.000 | 11.8 | no | -3.82 | AGENT_TEAMS_11SYMBOLS |
| 63 | Trend-Pullback | ETHUSD 15m | 28.77 | 154 | 1.85 | 61 | 1.05 | 31.1 | 10.36 | 0.98 | 0 | 0.338 | 62.5 | yes | -5.51 | TREND_PULLBACK_11SYMBOLS |
| 64 | ORB 11-symbol | DAXEUR 1m | 54.52 | 233 | 1.49 | 111 | 1.02 | 38.7 | 10.88 | 1.00 | 2 | 0.613 | 64.2 | yes | -5.43 | ORB_11SYMBOLS_MULTITF |
| 65 | Agent Teams PRICE_ACTION_SMC | DSHUSD 3m | 68.50 | 1371 | 0.83 | 731 | 1.03 | 70.7 | 7.29 | 1.11 | 4 | 0.000 | 0.0 | no | -1.84 | AGENT_TEAMS_11SYMBOLS |
| 66 | Trend-Pullback | BRNUSD 3m | 5.63 | 99 | 0.58 | 41 | 1.19 | 31.7 | 0.76 | 0.23 | 2 | 0.000 | 73.2 | yes | -0.64 | TREND_PULLBACK_11SYMBOLS |
| 67 | Agent Teams PRICE_ACTION_SMC | NDXUSD 15m | 9.94 | 92 | 0.24 | 56 | 1.01 | 44.6 | 4.86 | 1.98 | 2 | 0.058 | 18.8 | no | -2.80 | AGENT_TEAMS_11SYMBOLS |
| 68 | Trend-Pullback | DSHUSD 15m | 83.00 | 325 | 0.23 | 148 | 1.02 | 34.5 | 2.72 | 0.60 | 2 | 0.000 | 70.0 | yes | -3.16 | TREND_PULLBACK_11SYMBOLS |
| 69 | Agent Teams PRICE_ACTION_SMC | DSHUSD 5m | 56.43 | 561 | 0.20 | 275 | 1.01 | 73.1 | 3.32 | 1.03 | 3 | 0.000 | 31.2 | no | -1.99 | AGENT_TEAMS_11SYMBOLS |
| 70 | Primitive Discovery | ETHUSD 5m | 9.95 | 144 | 0.07 | 34 | 1.00 | 41.2 | 8.46 | 1.05 | 2 | 0.100 | 42.9 | no | -6.24 | MULTIAGENT_MODES_AND_DISCOVERY (Part 2) |
| 71 | Trend-Pullback | DSHUSD 3m | 56.01 | 360 | 0.01 | 174 | 1.00 | 28.7 | 1.74 | 0.46 | 2 | 0.000 | 62.5 | yes | -3.79 | TREND_PULLBACK_11SYMBOLS |

## 5. WEAK that meet the prop loss limits on numbers (52) — NOT VALIDATED

These cells are graded `WEAK` by their own report: OOS net > 0 and OOS prop pass, but they fail the report's trade-count, walk-forward or stability checks. 7 also have negative IS net (XAGUSD 5m in ORB/TrendPB/OR Momentum, ETHUSD 3m and XAUUSD 3m in discovery). They meet the prop loss numbers on the holdout but are **not validated**. Worst day is the realized worst calendar day computed from the stored trade files; for rows marked `n/a` the study did not store trades for that mode.

| # | Strategy | Cell | IS net % | IS tr | OOS net % | OOS tr | OOS PF | OOS WR % | OOS DD % | Worst-day loss % | WF pos/4 | MC P12 | Stab % | Prop numbers | Flags | Source report |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 72 | Agent Teams BREAKOUT | NDXUSD 5m | 29.21 | 652 | 26.69 | 294 | 1.39 | 54.1 | 7.11 | 1.00 | 1 | 0.024 | 35.7 | yes | UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | AGENT_TEAMS_11SYMBOLS |
| 73 | ORB 11-symbol | LTCUSD 3m | 19.61 | 82 | 20.72 | 39 | 1.83 | 46.2 | 5.03 | 2.64 | 1 | 0.060 | 73.6 | yes | WF_LT_2_POSITIVE_FOLDS;PARAMETER_UNSTABLE | ORB_11SYMBOLS_MULTITF |
| 74 | ORB 11-symbol | LTCUSD 1m | 25.07 | 91 | 19.61 | 44 | 1.56 | 29.5 | 9.49 | 1.87 | 1 | 0.235 | 77.4 | yes | WF_LT_2_POSITIVE_FOLDS;PARAMETER_UNSTABLE | ORB_11SYMBOLS_MULTITF |
| 75 | Agent Teams TREND | NDXUSD 15m | 11.58 | 121 | 18.25 | 129 | 1.30 | 51.2 | 8.44 | 4.96 | 0 | 0.291 | 9.1 | yes | UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | AGENT_TEAMS_11SYMBOLS |
| 76 | Agent Teams: META | DJIUSD 5m | 2.19 | 40 | 13.28 | 51 | 1.68 | 56.9 | 2.41 | 1.00 | 1 | 0.013 | 37.5 | yes | UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | AGENT_TEAMS_11SYMBOLS |
| 77 | OR Momentum | LTCUSD 5m | 17.41 | 51 | 10.69 | 26 | 1.62 | 38.5 | 7.10 | 1.17 | 2 | 0.038 | 66.7 | yes | OOS_TRADES_LT_30 | OR_MOMENTUM_11SYMBOLS |
| 78 | Trend-Pullback | XAUUSD 5m | 16.41 | 43 | 8.73 | 16 | 2.13 | 56.2 | 2.16 | 1.12 | 1 | 0.000 | 87.5 | yes | OOS_TRADES_LT_30;WF_LT_2_OF_4 | TREND_PULLBACK_11SYMBOLS |
| 79 | Agent Teams: META | XAUUSD 5m | 2.16 | 50 | 8.37 | 5 | 999.00 | 100.0 | 0.00 | 0.52 | 2 | 0.000 | 37.5 | yes | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS | AGENT_TEAMS_11SYMBOLS |
| 80 | Primitive Discovery | SPXUSD 15m | 30.54 | 174 | 8.00 | 100 | 1.21 | 51.0 | 6.63 | 1.67 | 1 | 0.114 | 57.1 | yes | UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | MULTIAGENT_MODES_AND_DISCOVERY (Part 2) |
| 81 | Trend-Pullback | XAGUSD 15m | 6.28 | 32 | 7.38 | 15 | 2.31 | 66.7 | 2.11 | 1.35 | 2 | 0.000 | 92.7 | yes | OOS_TRADES_LT_30 | TREND_PULLBACK_11SYMBOLS |
| 82 | ORB 11-symbol | XAGUSD 5m | -0.22 | 67 | 6.04 | 14 | 3.40 | 78.6 | 2.47 | 1.01 | 1 | 0.000 | 81.1 | no: IS_NET<=0 | OOS_TRADES_LT_30;WF_LT_2_POSITIVE_FOLDS;PARAMETER_UNSTABLE | ORB_11SYMBOLS_MULTITF |
| 83 | Trend-Pullback | XAUUSD 5m | 16.47 | 39 | 5.71 | 10 | 2.33 | 60.0 | 2.18 | 1.05 | 0 | 0.000 | 80.5 | yes | OOS_TRADES_LT_30;WF_LT_2_OF_4 | TREND_PULLBACK_11SYMBOLS |
| 84 | Primitive Discovery | SPXUSD 1m | 1.77 | 47 | 5.37 | 17 | 4.90 | 52.9 | 0.57 | 0.56 | 2 | 0.000 | 38.1 | yes | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS | MULTIAGENT_MODES_AND_DISCOVERY (Part 2) |
| 85 | ORB 11-symbol | LTCUSD 5m | 17.30 | 36 | 4.89 | 9 | 2.15 | 66.7 | 3.08 | 2.10 | 2 | 0.000 | 73.6 | yes | OOS_TRADES_LT_30 | ORB_11SYMBOLS_MULTITF |
| 86 | SWEEP>BOS>FVG>FIB | DAXEUR 5m | 27.53 | 54 | 4.73 | 24 | 1.37 | 37.5 | 4.75 | 1.15 | 1 | 0.014 | 69.0 | yes | OOS_TRADES_LT_30;WF_LT_2_OF_4 | SWEEP_BOS_FVG_FIB_11SYMBOLS |
| 87 | Primitive Discovery | DAXEUR 3m | 16.40 | 36 | 4.56 | 12 | 1.67 | 50.0 | 4.82 | 1.01 | 1 | 0.000 | 47.6 | yes | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | MULTIAGENT_MODES_AND_DISCOVERY (Part 2) |
| 88 | Trend-Pullback | XAUUSD 3m | 23.97 | 42 | 4.01 | 15 | 1.47 | 46.7 | 4.21 | 1.14 | 1 | 0.006 | 85.0 | yes | OOS_TRADES_LT_30;LOW_OOS_RETENTION;WF_LT_2_OF_4 | TREND_PULLBACK_11SYMBOLS |
| 89 | Agent Teams: META | SPXUSD 15m | 19.20 | 210 | 3.85 | 22 | 1.55 | 59.1 | 3.20 | 1.09 | 1 | 0.000 | 75.0 | yes | OOS_TRADES_LT_30;WF_LT_2_OF_4 | AGENT_TEAMS_11SYMBOLS |
| 90 | Trend-Pullback | DAXEUR 15m | 29.12 | 153 | 3.75 | 26 | 1.40 | 50.0 | 4.60 | 0.98 | 0 | 0.001 | 75.0 | yes | OOS_TRADES_LT_30;LOW_OOS_RETENTION;WF_LT_2_OF_4 | TREND_PULLBACK_11SYMBOLS |
| 91 | Trend-Pullback | XAUUSD 15m | 29.57 | 88 | 3.64 | 20 | 1.34 | 45.0 | 3.00 | 1.03 | 2 | 0.012 | 77.5 | yes | OOS_TRADES_LT_30;LOW_OOS_RETENTION | TREND_PULLBACK_11SYMBOLS |
| 92 | Agent Teams PRICE_ACTION_SMC | DJIUSD 5m | 0.39 | 45 | 3.33 | 2 | 999.00 | 100.0 | 0.00 | 0.87 | 1 | 0.000 | 62.5 | yes | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | AGENT_TEAMS_11SYMBOLS |
| 93 | Agent Teams MOMENTUM | ETHUSD 15m | 38.02 | 177 | 3.22 | 17 | 1.33 | 41.2 | 4.68 | 1.13 | 2 | 0.004 | 94.1 | yes | OOS_TRADES_LT_30 | AGENT_TEAMS_11SYMBOLS |
| 94 | Agent Teams MOMENTUM | NDXUSD 1m | 24.83 | 55 | 2.84 | 9 | 1.45 | 33.3 | 2.97 | 1.00 | 2 | 0.000 | 0.0 | yes | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS | AGENT_TEAMS_11SYMBOLS |
| 95 | SWEEP>BOS>FVG>FIB | DSHUSD 3m | 12.56 | 32 | 2.67 | 9 | 1.37 | 44.4 | 4.45 | 1.63 | 2 | 0.006 | 66.7 | yes | OOS_TRADES_LT_30 | SWEEP_BOS_FVG_FIB_11SYMBOLS |
| 96 | SWEEP>BOS>FVG>FIB | DSHUSD 5m | 14.87 | 37 | 2.65 | 16 | 1.27 | 50.0 | 5.50 | 2.64 | 2 | 0.010 | 42.9 | yes | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS | SWEEP_BOS_FVG_FIB_11SYMBOLS |
| 97 | Agent Teams PRICE_ACTION_SMC | DJIUSD 15m | 12.85 | 81 | 2.63 | 17 | 1.71 | 58.8 | 2.21 | 1.45 | 3 | 0.000 | 31.2 | yes | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS | AGENT_TEAMS_11SYMBOLS |
| 98 | Agent Teams MEAN_REVERSION | BRNUSD 15m | 4.63 | 63 | 2.13 | 2 | 999.00 | 100.0 | 0.00 | 0.57 | 0 | 0.000 | 0.0 | yes | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | AGENT_TEAMS_11SYMBOLS |
| 99 | Primitive Discovery | ETHUSD 3m | -1.12 | 71 | 1.92 | 16 | 2.48 | 43.8 | 0.82 | — | 4 | 0.000 | 57.1 | no: IS_NET<=0 | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS | MULTIAGENT_MODES_AND_DISCOVERY (Part 2) |
| 100 | SWEEP>BOS>FVG>FIB | DJIUSD 3m | 0.03 | 30 | 1.80 | 24 | 1.13 | 41.7 | 7.35 | 2.41 | 2 | 0.120 | 40.5 | yes | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS | SWEEP_BOS_FVG_FIB_11SYMBOLS |
| 101 | Primitive Discovery | EURUSD 15m | 3.17 | 38 | 1.75 | 16 | 1.20 | 50.0 | 4.28 | 1.17 | 1 | 0.003 | 33.3 | yes | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | MULTIAGENT_MODES_AND_DISCOVERY (Part 2) |
| 102 | Trend-Pullback | ETHUSD 1m | 8.93 | 53 | 1.75 | 23 | 1.12 | 34.8 | 6.54 | 0.98 | 0 | 0.068 | 85.0 | yes | OOS_TRADES_LT_30;LOW_OOS_RETENTION;WF_LT_2_OF_4 | TREND_PULLBACK_11SYMBOLS |
| 103 | ORB 11-symbol | DJIUSD 1m | 26.27 | 305 | 1.73 | 118 | 1.04 | 47.5 | 9.09 | 1.00 | 1 | 0.310 | 39.6 | yes | WF_LT_2_POSITIVE_FOLDS;PARAMETER_UNSTABLE | ORB_11SYMBOLS_MULTITF |
| 104 | OR Momentum | DJIUSD 15m | 14.04 | 39 | 1.67 | 16 | 1.21 | 43.8 | 3.93 | 1.00 | 1 | 0.005 | 53.3 | yes | OOS_TRADES_LT_30;LOW_OOS_RETENTION;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | OR_MOMENTUM_11SYMBOLS |
| 105 | Agent Teams PRICE_ACTION_SMC | DAXEUR 15m | 4.10 | 50 | 1.65 | 10 | 1.62 | 70.0 | 1.04 | 1.03 | 0 | 0.000 | 75.0 | yes | OOS_TRADES_LT_30;WF_LT_2_OF_4 | AGENT_TEAMS_11SYMBOLS |
| 106 | SWEEP>BOS>FVG>FIB | DAXEUR 3m | 15.95 | 54 | 1.62 | 24 | 1.12 | 37.5 | 4.90 | 1.38 | 1 | 0.035 | 57.1 | yes | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | SWEEP_BOS_FVG_FIB_11SYMBOLS |
| 107 | Trend-Pullback | XAUUSD 15m | 18.82 | 38 | 1.56 | 13 | 1.19 | 38.5 | 6.93 | 1.03 | 2 | 0.001 | 60.0 | yes | OOS_TRADES_LT_30;LOW_OOS_RETENTION | TREND_PULLBACK_11SYMBOLS |
| 108 | Agent Teams PRICE_ACTION_SMC | XAUUSD 5m | 8.85 | 30 | 1.26 | 5 | 1.87 | 60.0 | 0.94 | 0.73 | 3 | 0.000 | 25.0 | yes | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS | AGENT_TEAMS_11SYMBOLS |
| 109 | ORB 11-symbol | DJIUSD 5m | 32.79 | 307 | 1.22 | 119 | 1.03 | 47.9 | 9.25 | 1.00 | 0 | 0.347 | 34.0 | yes | WF_LT_2_POSITIVE_FOLDS;PARAMETER_UNSTABLE | ORB_11SYMBOLS_MULTITF |
| 110 | Trend-Pullback | XAGUSD 5m | -6.46 | 51 | 1.16 | 17 | 1.18 | 41.2 | 2.37 | 1.04 | 0 | 0.000 | 67.5 | no: IS_NET<=0 | OOS_TRADES_LT_30;WF_LT_2_OF_4;UNSTABLE_NEIGHBORS | TREND_PULLBACK_11SYMBOLS |
| 111 | SWEEP>BOS>FVG>FIB | SPXUSD 3m | 7.37 | 36 | 1.09 | 19 | 1.09 | 42.1 | 5.91 | 1.16 | 1 | 0.030 | 31.0 | yes | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | SWEEP_BOS_FVG_FIB_11SYMBOLS |
| 112 | OR Momentum | XAGUSD 5m | -4.11 | 32 | 0.99 | 16 | 1.14 | 56.2 | 5.64 | 1.03 | 0 | 0.001 | 40.0 | no: IS_NET<=0 | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | OR_MOMENTUM_11SYMBOLS |
| 113 | Primitive Discovery | XAUUSD 3m | -4.28 | 48 | 0.93 | 15 | 1.42 | 53.3 | 0.78 | 0.41 | 0 | 0.000 | 23.8 | no: IS_NET<=0 | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | MULTIAGENT_MODES_AND_DISCOVERY (Part 2) |
| 114 | Agent Teams BREAKOUT | ETHUSD 3m | 19.72 | 43 | 0.81 | 7 | 1.16 | 28.6 | 2.97 | 1.00 | 1 | 0.000 | 14.3 | yes | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | AGENT_TEAMS_11SYMBOLS |
| 115 | Trend-Pullback | DSHUSD 1m | 374.94 | 229 | 0.74 | 22 | 1.57 | 27.3 | 1.08 | 0.57 | 4 | 0.000 | 87.5 | yes | OOS_TRADES_LT_30;LOW_OOS_RETENTION | TREND_PULLBACK_11SYMBOLS |
| 116 | Agent Teams TREND | SPXUSD 15m | 14.59 | 118 | 0.66 | 24 | 1.11 | 41.7 | 3.33 | 1.04 | 1 | 0.000 | 54.5 | yes | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | AGENT_TEAMS_11SYMBOLS |
| 117 | Primitive Discovery | DSHUSD 1m | 5.72 | 45 | 0.57 | 40 | 1.02 | 37.5 | 9.98 | 1.32 | 1 | 0.320 | 19.0 | yes | UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | MULTIAGENT_MODES_AND_DISCOVERY (Part 2) |
| 118 | OR Momentum | XAGUSD 15m | -2.67 | 37 | 0.53 | 30 | 1.07 | 56.7 | 5.14 | 1.00 | 0 | 0.000 | 42.9 | no: IS_NET<=0 | UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | OR_MOMENTUM_11SYMBOLS |
| 119 | Trend-Pullback | BRNUSD 5m | 4.15 | 33 | 0.45 | 11 | 1.51 | 27.3 | 0.39 | 0.22 | 2 | 0.000 | 85.4 | yes | OOS_TRADES_LT_30;LOW_OOS_RETENTION | TREND_PULLBACK_11SYMBOLS |
| 120 | Trend-Pullback | XAGUSD 5m | -0.96 | 39 | 0.33 | 9 | 1.08 | 33.3 | 3.84 | 1.15 | 0 | 0.000 | 43.9 | no: IS_NET<=0 | OOS_TRADES_LT_30;WF_LT_2_OF_4;UNSTABLE_NEIGHBORS | TREND_PULLBACK_11SYMBOLS |
| 121 | SWEEP>BOS>FVG>FIB | DAXEUR 1m | 2.44 | 35 | 0.33 | 12 | 1.11 | 58.3 | 2.17 | 1.25 | 0 | 0.000 | 38.1 | yes | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | SWEEP_BOS_FVG_FIB_11SYMBOLS |
| 122 | Agent Teams: META | XAUUSD 15m | 9.49 | 80 | 0.28 | 5 | 1.62 | 60.0 | 0.45 | 0.45 | 1 | 0.000 | 25.0 | yes | OOS_TRADES_LT_30;UNSTABLE_NEIGHBORS;WF_LT_2_OF_4 | AGENT_TEAMS_11SYMBOLS |
| 123 | Agent Teams BREAKOUT | XAUUSD 15m | 9.62 | 54 | 0.10 | 2 | 1.59 | 50.0 | 0.17 | 0.15 | 2 | 0.000 | 92.9 | yes | OOS_TRADES_LT_30 | AGENT_TEAMS_11SYMBOLS |

## 6. Prop-number passes that are NOT fully validated (68) — NOT VALIDATED

These entries come from the prop-specific follow-up studies and the multi-agent decision-mode study. They pass the prop loss numbers in their own report, but they did not pass the full repo validation gate. Read the note for each study:

- **ORB NDXUSD prop study (2):** prop-fit selected and the unoptimised default baseline. Both pass the OOS 5%/12% loss rules and targets on the realised path, but the prop-fit config was chosen from 100,000 train configs, the OOS bootstrap P(DD>=12%) is 79.1% (sequence risk is high), anchored WF is only 2/4 with 23.31% DD, and train/OOS here are 2021–2023 / 2024–2025 (not the repo IS/holdout split). Report verdict: demo forward test only.
- **SND LTC/BRN follow-up (22 rows):** day-filter and leverage variants of `setforget_fresh + fresh_adx25_opp3 + fixed_3R`. LTCUSD 15m `no_weekend @ 1:10` is the one strict survivor (115 trades, IS +31.04%, OOS +12.26%, PF 1.44, DD 16.55% — above 12% trailing; 1:1 leverage has DD 8.78% and is the fallback). LTCUSD 60m has only 20 trades (5 OOS). BRNUSD skips Friday passes but is rejected on IS/stability. LTCUSD 15m/1:2 and 1:10 exceed trailing 12% DD. All are LTCUSD-only or thin-sample results. The strict DD column marks no_weekend @ 1:10, @ 1:5, @ 1:2 and skip_mon @ 1:10 as no (DD > 12%).
- **SND 9-cell hypothesis small 60m cells (5):** DJIUSD, XAUUSD, SPXUSD, DAXEUR and EURUSD 60m pass the prop metrics but have only 6–14 trades total (2–5 OOS). Tiny sample; not evidence.
- **ATR scalp prop-filter rows (6):** DAXEUR 15m/60m filter rows from TASK 1. They pass the realized closed-trade 5% daily / static 12% check at 1% risk, but trailing/MTM max DD is 12.2–42.7% (fails a trailing 12% rule), worst day is up to 4.78% (almost no buffer under 5%), and there is no walk-forward, Monte Carlo or stability run. Report verdict: marginal, not prop-usable.
- **Multi-agent decision modes MAJORITY / VETO_STRICT / UNANIMITY (33):** PASS_PROP_OOS / WEAK rows from the gap-capped mode rerun. They pass the OOS prop loss numbers, but walk-forward, Monte Carlo and stability were not recomputed for these modes (only the Stage C ROUTER_ONLY/SCORE_THRESHOLD configs have the full gate). They duplicate many of the same underlying Stage C configs with a different decision gate.

| # | Strategy | Cell | IS net % | IS tr | OOS net % | OOS tr | OOS PF | OOS WR % | OOS DD % | Worst-day loss % | MC P12 | Prop numbers | Detail | Source report |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 124 | ORB NDXUSD prop study | NDXUSD 1m | 128.11 | 338 | 63.81 | 340 | 1.27 | 44.4 | 8.32 | 1.00 | 0.791 | yes | Prop-fit selected | ORB_NDXUSD |
| 125 | ORB NDXUSD prop study | NDXUSD 1m | 14.09 | 743 | 42.10 | 500 | 1.32 | 53.2 | 7.54 | 1.00 | 0.791 | yes | Default baseline (not grid-selected) | ORB_NDXUSD |
| 126 | Multi-Agent mode MAJORITY | ETHUSD 15m | 94.38 | 287 | 33.48 | 139 | 1.40 | 43.2 | 11.71 | — | — | yes | Mode MAJORITY ETHUSD 15m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 127 | Multi-Agent mode MAJORITY | SPXUSD 15m | 81.33 | 515 | 31.64 | 202 | 1.28 | 47.0 | 9.81 | — | — | yes | Mode MAJORITY SPXUSD 15m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 128 | ATR scalp + filter | DAXEUR 15m | 25.32 | 739 | 30.57 | 326 | 1.08 | 20.7 | 42.70 | 4.44 | — | no: IS_DD>12;OOS_DD>12 | ATR scalp DAXEUR 15m ichi_color | SCALP_FILTERS_PROP |
| 129 | Multi-Agent mode MAJORITY | XAUUSD 15m | 48.33 | 256 | 24.47 | 159 | 1.28 | 49.1 | 11.27 | — | — | yes | Mode MAJORITY XAUUSD 15m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 130 | Multi-Agent mode MAJORITY | SPXUSD 5m | 107.42 | 556 | 24.35 | 228 | 1.28 | 52.2 | 7.81 | — | — | yes | Mode MAJORITY SPXUSD 5m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 131 | Multi-Agent mode VETO_STRICT | DJIUSD 3m | 47.49 | 193 | 23.67 | 137 | 1.52 | 55.5 | 6.91 | — | — | yes | Mode VETO_STRICT DJIUSD 3m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 132 | Multi-Agent mode UNANIMITY | XAUUSD 15m | 20.76 | 108 | 21.05 | 64 | 1.75 | 56.2 | 3.37 | — | — | yes | Mode UNANIMITY XAUUSD 15m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 133 | Multi-Agent mode MAJORITY | DAXEUR 5m | 55.79 | 183 | 20.70 | 77 | 1.38 | 37.7 | 6.43 | — | — | yes | Mode MAJORITY DAXEUR 5m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 134 | ATR scalp + filter | DAXEUR 15m | 25.55 | 539 | 20.41 | 240 | 1.10 | 20.9 | 27.56 | 3.43 | — | no: IS_DD>12;OOS_DD>12 | ATR scalp DAXEUR 15m lvl_all_target | SCALP_FILTERS_PROP |
| 135 | Multi-Agent mode VETO_STRICT | DAXEUR 15m | 59.48 | 255 | 20.10 | 127 | 1.51 | 57.5 | 6.48 | — | — | yes | Mode VETO_STRICT DAXEUR 15m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 136 | Multi-Agent mode VETO_STRICT | SPXUSD 5m | 11.69 | 178 | 20.10 | 225 | 1.24 | 52.0 | 7.96 | — | — | yes | Mode VETO_STRICT SPXUSD 5m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 137 | Multi-Agent mode VETO_STRICT | XAUUSD 15m | 95.12 | 217 | 18.26 | 141 | 1.25 | 48.2 | 7.23 | — | — | yes | Mode VETO_STRICT XAUUSD 15m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 138 | Multi-Agent mode VETO_STRICT | DAXEUR 5m | 3.44 | 49 | 15.32 | 77 | 1.31 | 37.7 | 7.39 | — | — | yes | Mode VETO_STRICT DAXEUR 5m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 139 | Multi-Agent mode MAJORITY | SPXUSD 3m | 121.31 | 510 | 15.32 | 215 | 1.18 | 50.7 | 9.26 | — | — | yes | Mode MAJORITY SPXUSD 3m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 140 | ATR scalp + filter | DAXEUR 60m | 118.38 | 639 | 15.06 | 242 | 1.13 | 30.2 | 25.45 | 4.78 | — | no: IS_DD>12;OOS_DD>12 | ATR scalp DAXEUR 60m lvl_all_clear10 | SCALP_FILTERS_PROP |
| 141 | Multi-Agent mode VETO_STRICT | NDXUSD 5m | 15.47 | 92 | 12.71 | 64 | 1.33 | 46.9 | 8.10 | — | — | yes | Mode VETO_STRICT NDXUSD 5m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 142 | SND LTC/BRN follow-up | LTCUSD 15m | 31.04 | 87 | 12.26 | 28 | 1.44 | 39.1 | 16.55 | 2.65 | 0.073 | no: IS_DD>12;OOS_DD>12 | LTCUSD 15m | no_weekend @ 1:10 | SND_LTC_BRN_FILTERS |
| 143 | SND LTC/BRN follow-up | BRNUSD 15m | 1.89 | 50 | 11.77 | 15 | 1.26 | 36.9 | 11.70 | 2.35 | 0.139 | yes | BRNUSD 15m | all uncapped | SND_LTC_BRN_FILTERS |
| 144 | SND LTC/BRN follow-up | BRNUSD 15m | 1.89 | 50 | 11.77 | 15 | 1.26 | 36.9 | 11.70 | 2.35 | 0.139 | yes | BRNUSD 15m | all @ 1:20 | SND_LTC_BRN_FILTERS |
| 145 | SND LTC/BRN follow-up | LTCUSD 15m | 30.40 | 68 | 11.73 | 21 | 1.58 | 40.4 | 11.77 | 2.65 | 0.036 | yes | LTCUSD 15m | skip_fri @ 1:10 | SND_LTC_BRN_FILTERS |
| 146 | SND LTC/BRN follow-up | LTCUSD 15m | 30.63 | 87 | 11.64 | 28 | 1.43 | 39.1 | 16.66 | 2.48 | 0.073 | no: IS_DD>12;OOS_DD>12 | LTCUSD 15m | no_weekend @ 1:5 | SND_LTC_BRN_FILTERS |
| 147 | Multi-Agent mode MAJORITY | DJIUSD 3m | 93.96 | 356 | 11.17 | 152 | 1.20 | 51.3 | 8.76 | — | — | yes | Mode MAJORITY DJIUSD 3m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 148 | Multi-Agent mode UNANIMITY | NDXUSD 3m | 36.62 | 129 | 10.02 | 44 | 1.38 | 45.5 | 6.75 | — | — | yes | Mode UNANIMITY NDXUSD 3m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 149 | SND LTC/BRN follow-up | BRNUSD 15m | 1.58 | 50 | 10.02 | 15 | 1.25 | 35.4 | 10.58 | 2.35 | 0.187 | yes | BRNUSD 15m | no_weekend @ 1:5 | SND_LTC_BRN_FILTERS |
| 150 | SND LTC/BRN follow-up | LTCUSD 15m | 27.88 | 87 | 9.58 | 28 | 1.51 | 39.1 | 12.67 | 1.47 | 0.073 | no: IS_DD>12;OOS_DD>12 | LTCUSD 15m | no_weekend @ 1:2 | SND_LTC_BRN_FILTERS |
| 151 | Multi-Agent mode VETO_STRICT | SPXUSD 1m | 66.52 | 414 | 9.20 | 196 | 1.15 | 53.6 | 6.93 | — | — | yes | Mode VETO_STRICT SPXUSD 1m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 152 | Multi-Agent mode UNANIMITY | DSHUSD 15m | 29.63 | 139 | 9.10 | 82 | 1.26 | 52.4 | 9.78 | — | — | yes | Mode UNANIMITY DSHUSD 15m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 153 | SND LTC/BRN follow-up | BRNUSD 15m | 1.69 | 41 | 8.85 | 14 | 1.23 | 36.4 | 9.41 | 1.74 | 0.158 | yes | BRNUSD 15m | skip_mon @ 1:20 | SND_LTC_BRN_FILTERS |
| 154 | Multi-Agent mode MAJORITY | SPXUSD 1m | 46.64 | 457 | 7.00 | 203 | 1.11 | 52.7 | 7.36 | — | — | yes | Mode MAJORITY SPXUSD 1m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 155 | SND LTC/BRN follow-up | LTCUSD 15m | 15.56 | 87 | 6.98 | 28 | 1.54 | 39.1 | 8.78 | 1.09 | 0.073 | yes | LTCUSD 15m | no_weekend @ 1:1 | SND_LTC_BRN_FILTERS |
| 156 | Multi-Agent mode MAJORITY | BRNUSD 15m | 21.65 | 107 | 6.68 | 34 | 1.30 | 41.2 | 5.10 | — | — | yes | Mode MAJORITY BRNUSD 15m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 157 | Multi-Agent mode MAJORITY | DAXEUR 15m | 18.42 | 173 | 6.56 | 67 | 1.27 | 61.2 | 6.29 | — | — | yes | Mode MAJORITY DAXEUR 15m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 158 | Multi-Agent mode MAJORITY | XAUUSD 5m | 12.49 | 98 | 6.22 | 43 | 1.24 | 39.5 | 6.14 | — | — | yes | Mode MAJORITY XAUUSD 5m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 159 | ATR scalp + filter | DAXEUR 60m | 10.79 | 104 | 6.07 | 43 | 1.15 | 29.9 | 12.20 | 2.17 | — | no: IS_DD>12;OOS_DD>12 | ATR scalp DAXEUR 60m htf_struct_agree | SCALP_FILTERS_PROP |
| 160 | SND 9-cell hypothesis | XAUUSD 60m | 6.39 | 5 | 5.88 | 2 | 6.23 | 71.4 | 4.21 | 1.28 | — | yes | SND hyp XAUUSD 60m | SND_HYPOTHESES |
| 161 | SND 9-cell hypothesis | EURUSD 60m | 2.82 | 9 | 5.76 | 5 | 1.89 | 42.9 | 4.72 | 1.35 | — | yes | SND hyp EURUSD 60m | SND_HYPOTHESES |
| 162 | Multi-Agent mode VETO_STRICT | DJIUSD 5m | 73.74 | 155 | 5.59 | 48 | 1.32 | 60.4 | 4.11 | — | — | yes | Mode VETO_STRICT DJIUSD 5m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 163 | SND LTC/BRN follow-up | BRNUSD 15m | 2.65 | 50 | 5.53 | 15 | 1.32 | 35.4 | 6.43 | 1.40 | 0.187 | yes | BRNUSD 15m | no_weekend @ 1:2 | SND_LTC_BRN_FILTERS |
| 164 | SND LTC/BRN follow-up | BRNUSD 15m | 8.06 | 39 | 4.84 | 11 | 1.31 | 38.0 | 10.48 | 2.35 | 0.097 | yes | BRNUSD 15m | skip_fri @ 1:20 | SND_LTC_BRN_FILTERS |
| 165 | Multi-Agent mode UNANIMITY | ETHUSD 3m | 16.38 | 39 | 4.33 | 23 | 1.26 | 34.8 | 4.33 | — | — | yes | Mode UNANIMITY ETHUSD 3m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 166 | SND LTC/BRN follow-up | LTCUSD 60m | 4.32 | 14 | 3.79 | 4 | 1.70 | 38.9 | 4.52 | 1.15 | 0.008 | yes | LTCUSD 60m | skip_mon @ 1:10 | SND_LTC_BRN_FILTERS |
| 167 | Multi-Agent mode UNANIMITY | SPXUSD 15m | 42.98 | 124 | 3.63 | 62 | 1.12 | 50.0 | 6.60 | — | — | yes | Mode UNANIMITY SPXUSD 15m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 168 | SND 9-cell hypothesis | DJIUSD 60m | 1.88 | 2 | 3.60 | 4 | 2.70 | 50.0 | 2.39 | 1.14 | — | yes | SND hyp DJIUSD 60m | SND_HYPOTHESES |
| 169 | ATR scalp + filter | DAXEUR 60m | 18.63 | 241 | 3.16 | 86 | 1.08 | 28.8 | 18.98 | 3.18 | — | no: IS_DD>12;OOS_DD>12 | ATR scalp DAXEUR 60m X_htf_1h_struct+ema50+lvl_pd_clear05 | SCALP_FILTERS_PROP |
| 170 | Multi-Agent mode UNANIMITY | SPXUSD 5m | 49.04 | 150 | 2.95 | 73 | 1.16 | 56.2 | 3.60 | — | — | yes | Mode UNANIMITY SPXUSD 5m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 171 | SND 9-cell hypothesis | DAXEUR 60m | 1.57 | 9 | 2.94 | 1 | 1.68 | 40.0 | 3.75 | 1.36 | — | yes | SND hyp DAXEUR 60m | SND_HYPOTHESES |
| 172 | SND LTC/BRN follow-up | LTCUSD 60m | 0.97 | 15 | 2.90 | 5 | 1.34 | 40.0 | 4.22 | 1.07 | 0.006 | yes | LTCUSD 60m | no_weekend @ 1:1 | SND_LTC_BRN_FILTERS |
| 173 | SND LTC/BRN follow-up | BRNUSD 15m | 1.62 | 50 | 2.75 | 15 | 1.33 | 35.4 | 3.68 | 1.03 | 0.187 | yes | BRNUSD 15m | no_weekend @ 1:1 | SND_LTC_BRN_FILTERS |
| 174 | SND LTC/BRN follow-up | LTCUSD 60m | 7.21 | 15 | 2.63 | 5 | 1.76 | 40.0 | 4.52 | 1.15 | 0.006 | yes | LTCUSD 60m | no_weekend @ 1:10 | SND_LTC_BRN_FILTERS |
| 175 | SND LTC/BRN follow-up | LTCUSD 60m | 7.18 | 15 | 2.63 | 5 | 1.76 | 40.0 | 4.52 | 1.15 | 0.006 | yes | LTCUSD 60m | no_weekend @ 1:5 | SND_LTC_BRN_FILTERS |
| 176 | SND LTC/BRN follow-up | LTCUSD 60m | 4.32 | 15 | 2.63 | 5 | 1.54 | 40.0 | 4.52 | 1.15 | 0.006 | yes | LTCUSD 60m | no_weekend @ 1:2 | SND_LTC_BRN_FILTERS |
| 177 | SND LTC/BRN follow-up | BRNUSD 15m | 11.48 | 30 | 2.10 | 10 | 1.40 | 40.0 | 7.27 | 1.72 | 0.062 | yes | BRNUSD 15m | skip_fri_mon @ 1:20 | SND_LTC_BRN_FILTERS |
| 178 | Multi-Agent mode UNANIMITY | DAXEUR 15m | 3.75 | 33 | 2.02 | 6 | 3.01 | 83.3 | 1.00 | — | — | yes | Mode UNANIMITY DAXEUR 15m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 179 | Multi-Agent mode VETO_STRICT | BRNUSD 15m | 41.84 | 125 | 2.01 | 40 | 1.07 | 35.0 | 7.52 | — | — | yes | Mode VETO_STRICT BRNUSD 15m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 180 | SND LTC/BRN follow-up | LTCUSD 15m | 25.82 | 67 | 1.98 | 23 | 1.35 | 37.8 | 14.30 | 2.48 | 0.091 | no: IS_DD>12;OOS_DD>12 | LTCUSD 15m | skip_mon @ 1:10 | SND_LTC_BRN_FILTERS |
| 181 | Multi-Agent mode MAJORITY | BRNUSD 1m | 17.99 | 49 | 1.89 | 4 | 2.89 | 75.0 | 1.00 | — | — | yes | Mode MAJORITY BRNUSD 1m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 182 | SND LTC/BRN follow-up | LTCUSD 60m | 9.68 | 6 | 1.87 | 2 | 4.56 | 62.5 | 1.82 | 1.06 | 0.000 | yes | LTCUSD 60m | skip_fri_mon @ 1:10 | SND_LTC_BRN_FILTERS |
| 183 | ATR scalp + filter | DAXEUR 60m | 27.79 | 432 | 1.86 | 183 | 1.05 | 28.3 | 32.15 | 3.09 | — | no: IS_DD>12;OOS_DD>12 | ATR scalp DAXEUR 60m X_ichi_tk+lvl_pw_clear10 | SCALP_FILTERS_PROP |
| 184 | Multi-Agent mode VETO_STRICT | ETHUSD 15m | 2.98 | 39 | 1.59 | 39 | 1.06 | 35.9 | 8.21 | — | — | yes | Mode VETO_STRICT ETHUSD 15m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 185 | SND LTC/BRN follow-up | LTCUSD 15m | 25.21 | 48 | 1.50 | 16 | 1.49 | 39.1 | 10.27 | 1.51 | 0.037 | yes | LTCUSD 15m | skip_fri_mon @ 1:10 | SND_LTC_BRN_FILTERS |
| 186 | Multi-Agent mode UNANIMITY | NDXUSD 1m | 28.24 | 82 | 1.48 | 33 | 1.09 | 42.4 | 5.05 | — | — | yes | Mode UNANIMITY NDXUSD 1m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 187 | Multi-Agent mode UNANIMITY | DAXEUR 5m | 6.14 | 38 | 1.15 | 9 | 1.19 | 33.3 | 4.99 | — | — | yes | Mode UNANIMITY DAXEUR 5m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 188 | Multi-Agent mode VETO_STRICT | XAUUSD 3m | 6.15 | 78 | 1.11 | 110 | 1.02 | 41.8 | 8.11 | — | — | yes | Mode VETO_STRICT XAUUSD 3m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |
| 189 | SND 9-cell hypothesis | SPXUSD 60m | 1.89 | 9 | 0.75 | 3 | 1.30 | 33.3 | 5.42 | 1.19 | — | yes | SND hyp SPXUSD 60m | SND_HYPOTHESES |
| 190 | SND LTC/BRN follow-up | LTCUSD 60m | 12.73 | 7 | 0.74 | 3 | 3.97 | 60.0 | 3.16 | 1.11 | 0.000 | yes | LTCUSD 60m | skip_fri @ 1:10 | SND_LTC_BRN_FILTERS |
| 191 | Multi-Agent mode MAJORITY | DJIUSD 15m | 91.94 | 225 | 0.07 | 61 | 1.00 | 50.8 | 7.51 | — | — | yes | Mode MAJORITY DJIUSD 15m | MULTIAGENT_MODES_AND_DISCOVERY (Part 1) |

## 7. Studies with no qualifying entry (for completeness)

- `results/REPORT.md` (Fibonacci pullback, 66 symbol×variant cells): 0 positive cells, all lose after costs. No entry.
- `results/REPORT_FILTERS.md` (filters, R:R, weekly refit): no aggregate edge; a few single-symbol both-positive hypotheses (DJIUSD V2 fixed 3R, SPXUSD V4 ny_open+divergence fixed 3R) were not given a prop/WF/MC grade and are explicitly "hypotheses only"; not included as entries.
- `results/REPORT_SCALP.md` and `REPORT_SCALP2.md` (ATR scalp stage 1/2): 8 of 44 tuned symbol-timeframe pairs positive in both periods out of 1,260 alternatives per pair; 1,551 both-positive rows in total; report treats them as hypotheses, and most have drawdowns above 12%. Only the later prop-filter rows that pass the realized prop check are in group 6.
- `results/REPORT_BTB.md` (BTB/SP2L, 5y): raw setup loses pooled; no robust improvement; both-positive cells are overfit hypotheses. No entry.
- `results/REPORT_PROBTB_MICROMAP.md`: Pro BTB and Micro MAP both lose pooled; 40 of 11,960 pooled groups both-positive; no robust config. No entry.
- `results/REPORT_SND.md`: taught setups have no broad edge (5.3% both-positive ≈ chance); the 9 both-positive `fresh_adx25_opp3` cells were followed up in `REPORT_SND_HYPOTHESES.md` and `REPORT_SND_LTC_BRN_FILTERS.md` (covered in group 6).
- `results/REPORT_SWEEP_BOS_FVG_FIB_11SYMBOLS.md`: 0 ROBUST, 0 PROMISING, 7 WEAK (all included in group 5). MTF: 0 ROBUST/PROMISING, 2 WEAK.
- `results/REPORT_ORB_NDXUSD.md` raw global train optimum (10m, SL 0.5, TP 6.0, or_size_band) is excluded: OOS +93.60% but OOS max DD 32.00%, breaches the 12% total-loss rule (FAIL).
- `results/REPORT_SCALP_FILTERS_PROP.md` TASK 2 (NDXUSD 1m SP2L+BTB): not prop-usable at any tested risk; excluded. ETHUSD weekend rows excluded by crypto weekend rule. ATR scalp DAXEUR 60m `lvl_all_clear10` and 15m `ichi_color` are the two best of the 6 included in group 6 (still marginal).
- `results/multiagent_modes/fixed_contract_comparison.csv`: fixed-contract sizing comparison (19/44 OOS prop pass) is a sizing approximation, not a new strategy configuration; excluded. The reference multi-agent and gap-capped ±8R rerun are both included; identical rows were merged and cite both reports.

## 8. Verification

- Every number in the CSV is read from the source result CSV named in `source_report`, not from report prose. Where a study did not report a worst day, it was computed from the stored trade rows (`pnl` by calendar date divided by day-start equity) in `results/agent_teams/_state/`, `results/multiagent/trades/`, `results/multiagent_modes/capped/trades/`, `results/multiagent_modes/trades_discovery/`, and `results/sweep_bos_fvg_fib/_state/`.
- The 191 rows are: 13 ROBUST + 58 PROMISING + 52 WEAK-prop-pass + 68 prop-number-pass-not-validated. All 13 ROBUST and all 58 PROMISING have `prop_numeric_pass_strict = yes` (positive IS and OOS, IS/OOS max DD <=12%, IS/OOS worst-day loss <=5%).
- Rows are sorted by group then OOS net descending. `strength_rank` is the global order.
- Multi-agent reference and capped rerun: 7 identical rows were merged; 6 capped-only rows are kept separately because their numbers/verdicts differ.

---

## خلاصه فارسی (Persian summary)

این فایل یک لیست واحد و مرتب از همهٔ استراتژی‌ها و کانفیگ‌های این مخزن است که می‌توانند برای اکانت پراپ Sarmayegozare Bartar (SGB) در نظر گرفته شوند. همهٔ اعداد از CSVهای نتایج خوانده شده‌اند، نه از متن گزارش‌ها. فایل CSV کامل: `results/master_prop_ready_strategies.csv` با یک ردیف برای هر مورد.

**حکم صادقانه: هیچ موردی امروز واقعاً آمادهٔ استفاده روی اکانت واقعی پراپ نیست.** هیچ‌کدام فوروارد تست نشده‌اند و هیچ‌کدام همهٔ قوانین خود آریان را ندارند. **۱۳ مورد ROBUST** گیت کامل بک‌تست را پاس کرده‌اند (هلداوت قفل‌شده، قواعد ضرر پراپ، حداقل ۳۰ معاملهٔ OOS، واک‌فوروارد حداقل ۳ از ۴، پایداری همسایه‌ها، و مونت‌کارلو P12 حداکثر ۰٫۵۰)، ولی این‌ها هنوز بک‌تست انتخاب‌شده از جست‌وجوهای بزرگ روی دادهٔ ۲۰۲۱ تا ۲۰۲۵ هستند و باید اول روی دمو فوروارد تست شوند. **۵۸ مورد PROMISING** ضعیف‌ترند. **۵۲ مورد WEAK** فقط از نظر اعداد محدودیت ضرر پراپ را پاس می‌کنند و گیت اعتبارسنجی را رد کرده‌اند؛ ۷ موردشان حتی IS منفی دارند و همه با علامت «اعتبارسنجی‌نشده» مشخص شده‌اند. **۶۸ مورد** هم فقط از نظر اعداد پراپ پاس‌اند (مطالعات پراپ‌محور یا حالت‌های تصمیم چندعاملی) ولی گیت کامل نداشته‌اند؛ برخی نمونهٔ خیلی کوچک دارند یا فقط چک استاتیک ۱۲٪ را پاس کرده‌اند در حالی که افت شناور/ترِیلینگ بیشتر از ۱۲٪ است.

**قوانین خود آریان:** هیچ استراتژی‌ای همهٔ ماه‌ها را مثبت ندارد (بهترین موارد ROBUST هم ماه منفی دارند؛ بدترین ماه هر ردیف در CSV آمده است). چون پوزیشن‌ها بین ورود و خروج شناور هستند، برای «بدون ضرر شناور در زمان برداشت» باید قبل از برداشت پایان ماه همه‌چیز بسته شود. **SGB استفاده از اکسپرت‌های معاملاتی خودکار را ممنوع کرده** (فقط اکسپرت مدیریت ریسک مجاز است)، پس این سیستم‌های قاعده‌محور را نمی‌توان به‌صورت EA روی SGB اجرا کرد و باید دستی معامله شوند یا در جای دیگری اجرا شوند.

**محدودیت‌های پراپ که چک شدند:** ضرر روزانه ۵٪ از موجودی شروع روز (ساعت ۰۰:۰۰ بروکر)، ضرر کل ۱۲٪ از موجودی اولیه، اهداف ۸٪ سپس ۴٪ (پلن A، ۳۰/۶۰ روز) یا ۱۰٪ سپس ۵٪ (پلن B)، ریسک ۳٪ تا ۵۰ هزار دلار و ۲٪ برای ۱۰۰ و ۲۰۰ هزار دلار، اهرم ۱:۱۰۰ فارکس/فلزات/شاخص‌ها، ۱:۵۰ داوجونز، ۱:۲۰ نفت، ۱:۱۰ کریپتو، ممنوعیت شنبه/یکشنبه برای کریپتو، سهم سود معاملات زیر ۳۰ ثانیه حداکثر ۲۰٪ هدف مرحله، ممنوعیت EA خودکار (EA مدیریت ریسک مجاز)، اکانت ۱۰۰۰ تا ۲۰۰ هزار دلار. هزینهٔ تأییدشدهٔ امروز آریان: ۴٫۲۰ دلار به ازای هر لات رفت‌وبرگشت برای فارکس و فلزات، کمیسیون صفر برای شاخص‌ها (از جمله نزدک)، نفت و کریپتو، و سواپ دارد. همهٔ مطالعات مخزن همین هزینه‌ها را دارند (کمیسیون ۴٫۲۰ دلار برای EURUSD/XAUUSD/XAGUSD، صفر برای شاخص/نفت/کریپتو، اسپرد نیمه در هر طرف، سواپ ۰٫۰۱۵٪ روزانه). ریسک همهٔ مطالعات **۱٪ در هر معامله** است که داخل سقف ۲–۳٪ SGB است؛ ریسک ۳٪ فقط در مطالعهٔ فیلترهای اسکالپ تست شد و در بیشتر ردیف‌ها حد ۱۲٪ را شکست. ورود آخر هفتهٔ کریپتو در مطالعات کریپتو-محور حذف شده است.

**دربارهٔ «دو مطالعهٔ قبلی (طراحی استراتژی پراپ + SP2L گلد ۵ ساله)»:** فایلی با این نام‌های دقیق در مخزن نیست. قدیمی‌ترین مطالعات موجود `results/REPORT.md` (فیبو برگشتی، ۱۱ نماد، ۵ ساله) و `results/REPORT_BTB.md` (BTB/SP2L، ۱۱ نماد، ۵ ساله، شامل طلا) و مطالعهٔ پراپ‌محور `results/REPORT_SCALP_FILTERS_PROP.md` هستند. همه پوشش داده شده‌اند و هیچ‌کدام ردیفی که گیت کامل را پاس کند ندارند.

**شمارش گروه‌ها:** ROBUST = ۱۳، PROMISING = ۵۸، WEAK با پاس اعداد پراپ = ۵۲، پاس اعداد پراپ بدون اعتبارسنجی کامل = ۶۸. جمع = ۱۹۱ مورد.

**تک بهترین مورد:** Trend-Pullback روی NDXUSD تایم‌فریم 5m با حکم ROBUST: سود IS برابر ۸۳.۷۰٪ با ۱۶۵ معامله، سود OOS برابر ۲۲.۱۲٪ با ۷۰ معامله، PF برابر ۱.۴۷، نرخ برد OOS برابر ۳۸.۵۷٪، افت سرمایه OOS برابر ۷.۵۱٪، بدترین روز OOS برابر ۰.۹۹٪، واک‌فوروارد ۳ از ۴، مونت‌کارلو P12 برابر ۰.۲۱، پایداری ۹۰.۰۰٪، بدترین ماه -۵.۶۸٪. رقیب نزدیک آن ORB 11-symbol روی DAXEUR 5m است (ROBUST، OOS ۲۱.۹۱٪ با ۱۷۴ معامله، PF ۱.۳۳، MC P12 برابر ۰.۱۷، پایداری ۹۶.۲۳٪). هر دو فقط برای فوروارد تست روی دمو مناسب‌اند، نه اکانت واقعی.
