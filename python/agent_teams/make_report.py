"""Build the agent-teams report and top-cell equity/drawdown charts.

Reads results/agent_teams/*.csv and _state/*.json (already computed by
run_teams.py) and writes:
  - results/agent_teams/charts/top_*_equity_dd.png
  - results/REPORT_AGENT_TEAMS_11SYMBOLS.md
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "agent_teams"
STATE = OUT / "_state"
CHARTS = OUT / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)
REPORT = ROOT / "results" / "REPORT_AGENT_TEAMS_11SYMBOLS.md"

TEAMS = ["TREND", "MEAN_REVERSION", "BREAKOUT", "PRICE_ACTION_SMC", "MOMENTUM", "META"]


def load_csv(name):
    with open(OUT / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def f(x, n=2, suffix=""):
    if x in ("", None):
        return "-"
    try:
        return f"{float(x):.{n}f}{suffix}"
    except Exception:
        return str(x)


def pct(x, n=2):
    return f(x, n, "%")


def cell_label(r):
    return f"{r['team']} {r['symbol']} {r['tf']}"


def yn(v):
    if isinstance(v, bool):
        return "yes" if v else "no"
    s = str(v).lower()
    return "yes" if s in ("true", "1") else "no"


rows = load_csv("team_cell_results.csv")
summary = load_csv("team_summary.csv")
cross = load_csv("cross_team_best.csv")
winners = load_csv("symbol_winners.csv")
top5 = load_csv("top5_overall.csv")

A = []
W = A.append

TOTAL_CFG = sum(int(r["search_configs"]) for r in rows if r["team"] != "META")
PASS = [r for r in rows if r["verdict"] in ("ROBUST", "PROMISING")]
ROBUST = [r for r in PASS if r["verdict"] == "ROBUST"]
SINGLE_PASS = sorted([r for r in PASS if r["team"] != "META"], key=lambda r: -float(r["oos_net_pct"]))
META_PASS = sorted([r for r in PASS if r["team"] == "META"], key=lambda r: -float(r["oos_net_pct"]))
from collections import Counter
WIN_COUNTS = Counter(r["winning_team"] for r in winners)
SINGLE_SUM = sorted([s for s in summary if s["team"] != "META"],
                    key=lambda s: (int(s["pass_verdict"]), float(s["oos_net_sum_pct"])), reverse=True)
TEAM_WIN = SINGLE_SUM[0]
TEAM_RUNNER = SINGLE_SUM[1]
SINGLE_SINGLE = sorted([r for r in rows if r["team"] != "META"],
                       key=lambda r: ({"ROBUST": 0, "PROMISING": 1, "WEAK": 2, "FAIL_PROP_OOS": 3,
                                       "FAIL_OOS": 4, "FAIL_IS": 5, "FAIL_PROP": 6, "NO_VALID_CONFIG": 9}.get(r["verdict"], 9),
                                      -float(r.get("oos_net_pct") or -1e9)))
BEST_SINGLE = SINGLE_PASS[0] if SINGLE_PASS else SINGLE_SINGLE[0]
SECOND_SINGLE = SINGLE_PASS[1] if len(SINGLE_PASS) > 1 else SINGLE_SINGLE[1]
META_BEST = META_PASS[0] if META_PASS else None
ROBUST_TXT = ", ".join(f"{r['team']} {r['symbol']} {r['tf']}" for r in ROBUST) if ROBUST else "none"
NO_PASS_TEAMS = [t for t in TEAMS[:5] if not any(r["team"] == t for r in PASS)]

W("# Agent Teams on 11 Symbols x 4 Timeframes")
W("")
W("**Five separate rule-based desks and one META team. IS-only search, locked holdout, full validation gate.**")
W("")
W("## 0. Scope and honesty statement")
W("")
W("These teams are **rule-based desks built from the repo primitives and named agent motifs** (setup research, "
  "factor/context confirmation, session/universe gate, risk gate). **No live LLM or GitHub agent stack was executed "
  "or backtested**; a live LLM-agent deployment is a separate deployment question and cannot be tested deterministically "
  "on this historical data. The numbers below are historical backtest results. They are **not a guarantee of monthly profit**; "
  "individual months can be negative. Every cell is reported, including `FAIL_PROP`, `FAIL_PROP_OOS`, `FAIL_IS`, `WEAK` and "
  "`NO_VALID_CONFIG`; no failed cell is hidden.")
W("")
W(f"**Headline:** 264 team-cell rows (6 teams x 44 cells) were evaluated. "
  f"**{len(PASS)} cells passed the validation gate** ({len(ROBUST)} `ROBUST`, {len(PASS)-len(ROBUST)} `PROMISING`). "
  f"The `ROBUST` cell(s): **{ROBUST_TXT}**. The best single-team pass cell is **{BEST_SINGLE['team']} {BEST_SINGLE['symbol']} {BEST_SINGLE['tf']}** "
  f"(IS {pct(BEST_SINGLE['is_net_pct'])}, OOS {pct(BEST_SINGLE['oos_net_pct'])}); next is "
  f"**{SECOND_SINGLE['team']} {SECOND_SINGLE['symbol']} {SECOND_SINGLE['tf']}** (OOS {pct(SECOND_SINGLE['oos_net_pct'])}).")
W("")

W("## 1. Data, costs, split, sizing, fill")
W("")
W("- Data: Dukascopy 1-minute bid, 2021-01-01..2025-12-30; 11 symbols (NDXUSD, DJIUSD, ETHUSD, BRNUSD, XAUUSD, SPXUSD, "
  "DAXEUR, XAGUSD, DSHUSD, LTCUSD, EURUSD) x 4 timeframes (1m, 3m, 5m, 15m) = 44 cells.")
W("- In-sample (IS): 2021-01-01..2024-06-30. Locked holdout (OOS): 2024-07-01..2025-12-30. The holdout was not used for "
  "threshold, router, factor, module or weight selection. The bars use the repo ET session calendar (weekdays, with the inherited "
  "ET clock); the daily regime/factor array is aligned to that same bar calendar, so the last IS bar day is 2024-06-28 and the "
  "first holdout bar day is 2024-07-01.")
W("- Sizing: 1% risk per trade, fractional. Prop gate: 5% daily loss limit and 12% total drawdown limit on a $10,000 account.")
W("- Fill convention: inherited repo costs (half spread + commission, swap for multi-day holds); realized R is capped at **+/-8R**. "
  "Signals form on the close of bar `b`; entry is the open of bar `b+1`; one position at a time; stop/target/trailing/time exits "
  "use bar highs/lows in the repo simulator. No look-ahead is used.")
W("- Prop-aware ranking score: `net_pct - 3 * max(0, max_dd_pct - 8) - 3 * max(0, max_daily_loss_pct - 4)`.")
W("")

W("## 2. Desks, agents, routers, decision modes, module sets")
W("")
W("### 2.1 Desk agents (same named motifs, distinct team weights/gates)")
W("")
W("Each team is a self-contained desk. All four agents run on every candidate trade, and the router maps each daily regime "
  "to a module that handles that regime's bars:")
W("")
W("| Desk agent | Job | Formula | Weight in total |")
W("|---|---|---|---:|")
W("| Setup research | Reward recent setup quality and alignment with the team's trend bias | `0.60 * tanh(recent_sum_R/3) + 0.40 * trend_vote` | 0.35 |")
W("| Factor/context | Confirm with the fitted IS daily factor, momentum and volatility regime | `0.50 * tanh(factor*dir*orient) + 0.30 * mom_vote + 0.20 * vol_vote` | 0.25 |")
W("| Session/universe gate | Require the team's session window; breakout desks reward high-volatility regime, mean-reversion desks penalise it | `+1` inside window, `-1` outside | 0.15 |")
W("| Risk gate | Block weak recent performance (`recent_R < -6` or 4 consecutive losses) | `+1` if risk OK, `-1` otherwise | 0.25 |")
W("")
W("`orient` is `+1` for TREND/BREAKOUT/SMC/MOMENTUM and `-1` for MEAN_REVERSION (contrarian). "
  "Decision mode for every team: **SCORE_THRESHOLD** (eligibility = risk gate OK and total score >= threshold, threshold swept "
  "on IS only over the `modes.THRESHOLDS` grid), followed by the **VETO_STRICT** hard risk layer in `modes.simulate_strict` "
  "(max 2 losses per day, 2% daily stop, skip after a >=3% prior-day loss, 8% peak drawdown guard, high-volatility trend-conflict block, "
  "serialization of overlapping trades). The same mode template is used with each team's own modules, router, factor fit, "
  "threshold and agent votes.")
W("")
W("Router: for each of four daily regimes (`trend_up`, `trend_down`, `ranging`, `high_vol`), pick the module with the highest "
  "IS sum of R in that regime (minimum 3 trades); fall back to the best overall IS module if a regime has too few trades. "
  "The chosen module is then used for every bar in that regime (the bar-level handler is the regime route).")
W("")
W("### 2.2 Team module sets: shared repo engines vs new primitives")
W("")
W("| Team | Focus | Shared repo engines (presets) | New primitives added for this study | Primitive grid / sampled per cell |")
W("|---|---|---|---|---:|")
W("| TREND | EMA stack / slope / higher-timeframe agreement, trailing and time exits | `trend_pullback` (`tp_base`, `tp_wide`, `tp_filtered`) | `ema_ribbon_pullback` (trigger 7); also discovery EMA/pullback triggers and context/location/stop/exit sets | 432 / 60 + 3 shared = 63 |")
W("| MEAN_REVERSION | Extended move into a key level; RSI/Bollinger/ATR stretch; reversion to the mean | `mean_reversion` (`mr_1p5`, `mr_2p5`) | `bollinger_reversion` (8), `atr_stretch_reversion` (9), exit mode `mean_reversion` (reversion to SMA20) | 720 / 60 + 2 shared = 62 |")
W("| BREAKOUT | Session and prior-day range breaks, opening range, range compression release | `orb` (`orb_base`, `orb_tight`, `orb_wide`), `or_momentum` (`orm_base`, `orm_fast`, `orm_slow`), `btb_sp2l` (`btb_3R`, `btb_adx`, `btb_1R`) | `prior_day_break` (10), `session_range_break` (11), `atr_expansion` volatility (3) | 1,080 / 70 + 9 shared = 79 |")
W("| PRICE_ACTION_SMC | Liquidity sweep -> BOS -> FVG retest, order blocks, golden pocket 0.618-0.786 | `fib_pullback` (`fib_V1`, `fib_V4`), `snd` (`snd_setforget`, `snd_engulf`, `snd_momentum`) | `sweep_bos` (12), `order_block_retest` (13), `golden_pocket` location (0.618-0.786) | 1,728 / 70 + 5 shared = 75 |")
W("| MOMENTUM | Momentum candle / multi-bar impulse, ATR-normalised thrust, continuation with pullback entry | `or_momentum` (`orm_base`, `orm_fast`, `orm_slow`), `snd` (`snd_momentum`) | `impulse_pullback` (14), `atr_thrust` (15), `atr_expansion` volatility (3) | 2,016 / 70 + 4 shared = 74 |")
W("")
W("All teams also use the existing discovery primitive engine (`multiagent/discovery.py`): trigger set (including existing "
  "pullback, breakout, momentum-candle, fib-retest, S&D primitives), context/trend filters, location filters, volatility filters, "
  "stop modes and exit modes. **Only the primitives listed under \"New primitives\" are new in `python/agent_teams/engine.py`; "
  "all named shared engines are the existing repo engines loaded from `results/multiagent/_cache`, r clipped to +/-8R.** "
  "Full names of every primitive are in `E.TRIG_NAMES`, `E.CTX_NAMES`, `E.LOC_NAMES`, `E.VOL_NAMES`, `E.STOP_NAMES`, `E.EXIT_NAMES`.")
W("")
W("### 2.3 Search method and config counts")
W("")
W("For every team and cell: deterministic seeded random sample of 60 (TREND, MEAN_REVERSION) or 70 (BREAKOUT, SMC, MOMENTUM) "
  "configs from that team's primitive grid, plus all shared repo presets that fit the team. Seed = `20261225 + symbol_index*1000 + "
  "timeframe_index*10 + team_index`. Configs need at least 30 IS trades and must satisfy the IS prop gate (DD <12%, daily loss "
  "<5%, no breach day, final equity >0, valid IS metrics) before entering the module pool. The module pool contains all IS-valid "
  "shared presets plus the top 3 IS-valid primitive configs by prop-aware score. `threshold` is swept on IS only. "
  f"Across the 44 cells this is **{TOTAL_CFG:,} team config evaluations** (63/62/79/75/74 per cell for TREND/MR/BREAKOUT/SMC/MOMENTUM), "
  "plus the shared presets evaluated in the same search. The META team evaluates 49 weight-mask/agreement-threshold combinations per cell.")
W("")
W("### 2.4 Validation gate and verdict labels")
W("")
W("- **Walk-forward (4 anchored folds):** train 2021-01-01..fold start, test 6 months: 2022H2, 2023H1, 2023H2, 2024H1. "
  "Each fold refits the daily factor, router, threshold and module ranking on the train part, then tests on the fold. "
  "A fold is positive if test net > 0 and trades > 0.")
W("- **Monte Carlo:** 1,000 bootstrap resamples of the locked-holdout trade R sequence (1% risk). Report P(max DD >= 12% breach), "
  "P(net >= 8%) and P(net >= 10%).")
W("- **Parameter stability:** one-at-a-time neighbours of the selected primitive config across its six fields (or every shared "
  "module when no primitive is selected). Stable requires >=3 neighbours, >=60% positive IS, >=60% positive OOS and positive OOS net.")
W("- **Verdicts:** `ROBUST` = IS net >0, OOS net >0, >=30 OOS trades, OOS prop pass, WF >=3/4, stable, MC P12 <=50%. "
  "`PROMISING` = OOS net >0, >=30 OOS trades, OOS prop pass, and (WF >=2/4 or stable), but not ROBUST. "
  "`WEAK` = OOS net >0 and OOS prop pass, but fails trade count or WF/stability. `FAIL_IS` = a valid IS prop config exists "
  "but IS net <=0 (or IS prop fails). `FAIL_PROP_OOS` = OOS prop gate fails. `FAIL_OOS` = OOS net <=0. `FAIL_PROP` = no IS-valid "
  "threshold config. `NO_VALID_CONFIG` = empty IS-valid module pool. `valid=True` means a valid IS module/threshold exists; "
  "it does not mean the cell passed the gate.")
W("")

W("## 3. Results")
W("")
W("### 3.1 Team summary (44 cells each)")
W("")
W("| Team | Valid IS cells | ROBUST | PROMISING | WEAK | FAIL_IS | NO_VALID | OOS prop pass | Pass verdict | OOS net sum % | OOS net mean % | OOS trades |")
W("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
for s in summary:
    W(f"| {s['team']} | {s['valid_cells']} | {s['robust']} | {s['promising']} | {s['weak']} | {s['fail_is']} | {s['no_valid']} | "
      f"{s['pass_oos']} | {s['pass_verdict']} | {f(s['oos_net_sum_pct'])} | {f(s['oos_net_mean_pct'])} | {s['oos_trades_total']} |")
W("")
top_nv = sorted(summary, key=lambda s: -int(s['no_valid']))[:2]
W("`NO_VALID` cells are real outcomes: the seeded sample plus shared presets produced no IS-valid module for that desk/cell. "
  f"The highest `NO_VALID` counts are {top_nv[0]['team']} ({top_nv[0]['no_valid']}/44) and {top_nv[1]['team']} ({top_nv[1]['no_valid']}/44).")
W("")
W("### 3.2 Cross-team comparison: best cell per team (META is the sixth row)")
W("")
W("| Team | Best cell | Verdict | IS net % | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS trades | Avg daily $ | Best / worst month % | WF pos | MC P12 | MC P8 | Stable |")
W("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---|")
for r in cross:
    tag = "**META (sixth row)**" if r["team"] == "META" else r["team"]
    W(f"| {tag} | {r['symbol']} {r['tf']} | {r['verdict']} | {f(r['is_net_pct'])} | {f(r['oos_net_pct'])} | {f(r['oos_profit_factor'])} | "
      f"{pct(r['oos_win_rate'],1)} | {f(r['oos_max_dd_pct'])} | {r['oos_trades']} | {f(r['oos_avg_daily_usd'],2)} | "
      f"{pct(r['best_month_pct'])} / {pct(r['worst_month_pct'])} | {r['wf_positive_folds']}/4 | {f(r['mc_p12_breach'],3)} | "
      f"{f(r['mc_p8_pass'],3)} | {yn(r['stable'])} |")
W("")
W("### 3.3 Which team wins each symbol")
W("")
W("Winner = best rank tier first (ROBUST > PROMISING > WEAK > FAIL_PROP_OOS > FAIL_OOS > FAIL_IS > FAIL_PROP > NO_VALID), "
  "then highest OOS net. If no single team has a passing cell on a symbol, the table shows the least-bad single-team cell and its "
  "actual verdict, not a pass.")
W("")
W("| Symbol | Winning team | TF | Verdict | OOS net % | OOS trades | OOS DD % | IS net % |")
W("|---|---|---|---|---:|---:|---:|---:|")
for r in winners:
    W(f"| {r['symbol']} | {r['winning_team']} | {r['tf']} | {r['verdict']} | {f(r['oos_net_pct'])} | {r['oos_trades']} | "
      f"{f(r['oos_max_dd_pct'])} | {f(r['is_net_pct'])} |")
W("")
W(", ".join(f"{k} wins {v}/11 symbols" for k, v in sorted(WIN_COUNTS.items(), key=lambda kv: -kv[1])) + ". "
  "Some symbol wins are `WEAK`, `FAIL_PROP_OOS` or `FAIL_IS` because no single team produced a validated pass cell on that symbol.")
W("")

W("### 3.4 META team (sixth row, clearly labelled)")
W("")
W("META feeds the five teams' accepted trade signals into one meta-vote. Each team has a 0/1 weight (five bits; 26 masks with at "
  "least two teams active), and an agreement threshold from 2 to the number of active teams is swept on IS only (49 combinations/cell). "
  "For a trading day, the agreement score is the count of active teams that have at least one signal on that day or the prior trading "
  "day (rolling one-day signal window, no future information). A union trade is taken only if the day score >= threshold. "
  "The same hard risk layer is applied: previous-day loss >=3% skips the day, max 2 losses/day, 2% daily stop, 8% peak drawdown guard, "
  "and trades are serialized by entry time so overlapping positions are skipped. META `route` in the CSVs lists the selected teams "
  "and the agreement window; `best_cfg` is `mask=...;agreement_threshold=...`.")
W("")
m = [r for r in summary if r["team"] == "META"][0]
mc = [r for r in cross if r["team"] == "META"][0]
W(f"META result: **{m['pass_verdict']} passing cell(s)** ({m['robust']} ROBUST; {m['promising']} PROMISING; {m['weak']} WEAK; "
  f"{m['no_valid']} NO_VALID). Best META cell: **{mc['symbol']} {mc['tf']}, {mc['verdict']}** — IS {pct(mc['is_net_pct'])}, OOS {pct(mc['oos_net_pct'])}, "
  f"PF {f(mc['oos_profit_factor'])}, WR {pct(mc['oos_win_rate'],1)}, max DD {pct(mc['oos_max_dd_pct'])}, {mc['oos_trades']} OOS trades, "
  f"WF {mc['wf_positive_folds']}/4, MC P12 {f(mc['mc_p12_breach'],3)}, P8 {f(mc['mc_p8_pass'],3)}, stable {yn(mc['stable'])}. "
  "See Section 4 for the direct comparison with the best single-team cell.")
W("")

W("### 3.5 All cells that passed the validation gate")
W("")
W("| Team | Cell | Verdict | IS net % | OOS net % | PF | WR % | DD % | Trades | Avg daily $ | Best/worst month % | WF | MC P12 | MC P8 | MC P10 | Stability % | Stable |")
W("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|")
for r in PASS:
    W(f"| {r['team']} | {r['symbol']} {r['tf']} | {r['verdict']} | {f(r['is_net_pct'])} | {f(r['oos_net_pct'])} | {f(r['oos_profit_factor'])} | "
      f"{pct(r['oos_win_rate'],1)} | {f(r['oos_max_dd_pct'])} | {r['oos_trades']} | {f(r['oos_avg_daily_usd'],2)} | "
      f"{pct(r['best_month_pct'])} / {pct(r['worst_month_pct'])} | {r['wf_positive_folds']}/4 | {f(r['mc_p12_breach'],3)} | "
      f"{f(r['mc_p8_pass'],3)} | {f(r['mc_p10_pass'],3)} | {f(r['stability_pct'],1)} | {yn(r['stable'])} |")
W("")
W(f"Notes: the {len(PASS)} passing cells are {len(ROBUST)} ROBUST and {len(PASS)-len(ROBUST)} PROMISING. Every passing cell has OOS prop pass = yes and at least 30 OOS trades. "
  "Stability is the OOS-positive-neighbour percentage; `Stable` is the full rule (>=3 neighbours, >=60% IS-positive, >=60% OOS-positive, "
  "OOS net>0). `UNSTABLE_NEIGHBORS` is common: many top cells survive on one parameter island, especially DSHUSD and SPXUSD.")
W("")

W("### 3.6 Best 5 cells overall with their exact rules")
W("")
W("Rules are written in the engine's config vocabulary: `trigger; trend(context); location; volatility; stop; exit`. "
  "`PRIM_A` is the best IS-ranked primitive config; `PRIM_B` and `PRIM_C` are the next two; shared labels such as `orb|orb_base` "
  "and `fib_pullback|fib_V4` are existing repo presets. The desk-agent score (Section 2.1), SCORE_THRESHOLD and VETO_STRICT apply "
  "to every trade below.")
W("")
for idx, r in enumerate(top5, 1):
    st_path = STATE / f"{r['team']}_{r['symbol']}_{r['tf']}.json"
    st = json.loads(st_path.read_text(encoding="utf-8"))
    row = st["row"]
    W(f"#### {idx}. {r['team']} — {r['symbol']} {r['tf']} — {r['verdict']}")
    W("")
    W(f"- Numbers: IS net **{pct(r['is_net_pct'])}**, OOS net **{pct(r['oos_net_pct'])}**, PF **{f(r['oos_profit_factor'])}**, "
      f"WR **{pct(r['oos_win_rate'],1)}**, max DD **{pct(r['oos_max_dd_pct'])}**, **{r['oos_trades']}** OOS trades, "
      f"avg daily **${f(r['oos_avg_daily_usd'],2)}**, best/worst month **{pct(r['best_month_pct'])} / {pct(r['worst_month_pct'])}**. "
      f"WF **{r['wf_positive_folds']}/4**, MC P12 **{f(r['mc_p12_breach'],3)}**, P8 **{f(r['mc_p8_pass'],3)}**, "
      f"stability **{f(r['stability_pct'],1)}%** (stable={yn(row.get('stable'))}), flags `{r['flags']}`.")
    if r["team"] == "META":
        mask = row["best_cfg"].split(";")[0].split("=")[1]
        th = row["best_cfg"].split("agreement_threshold=")[1]
        active = [TEAMS[i] for i in range(5) if mask[i] == "1"]
        W(f"- Operative meta rule: **mask `{mask}`** (active teams: **{', '.join(active)}**; inactive: "
          f"{', '.join(TEAMS[i] for i in range(5) if mask[i] == '0') or 'none'}), **agreement_threshold = {th}**, "
          "rolling window = current trading day or prior trading day.")
        W(f"- Signal rule: union of the active teams' accepted trades for {r['symbol']} {r['tf']}; on each day the meta-vote counts active teams "
          "with at least one signal in the current or prior trading day; a trade is taken only when the count is >= 2. "
          "Risk layer: previous-day loss >=3% skips the day, max 2 losses/day, 2% daily stop, 8% peak DD guard; "
          "overlapping union trades are skipped after the first entry. `route` in the CSV lists the selected teams, not an extra filter.")
        W(f"- Underlying active-team rules for {r['symbol']} {r['tf']} (all are the teams' own selected configs on this cell; each team's "
          "agent score, threshold and risk layer produce its accepted trades):")
        for t in active:
            tc = st["team_cfgs"][t]
            W(f"  - **{t}**: threshold {tc.get('threshold')}; selected config `{tc.get('best_cfg')}`; route `{tc.get('route')}`.")
            pcs = tc.get("prim_cfgs") or {}
            if pcs:
                W("    PRIM map: " + "; ".join(f"`{k}` = `{v}`" for k, v in pcs.items()) + ".")
    else:
        W(f"- Selected primitive config: `{row['best_cfg']}`.")
        W(f"- Threshold: **{row['threshold']}** (swept on IS only). Regime route (daily regime -> module): `{row['route']}`.")
        pcs = st.get("prim_cfgs") or {}
        if pcs:
            W("- PRIM map: " + "; ".join(f"`{k}` = `{v}`" for k, v in pcs.items()) + ".")
        W("- Entry: the routed module must trigger on bar `b`; the desk total score must be >= threshold and the risk gate must pass; "
          "entry is the open of bar `b+1`; one position at a time; exits follow the config's exit mode and the hard risk layer.")
    W("")

W("### 3.7 Equity and drawdown charts for the top 5 cells")
W("")
W("The charts chain the realised trade R values at 1% risk (`equity *= 1 + 0.01*R`, starting at $10,000) across the IS trades "
  "and the separately simulated locked-holdout trades. They show trade-by-trade compounding, not mark-to-market within a trade. "
  "The vertical line marks the start of the locked holdout (first OOS trade).")
W("")
for idx, r in enumerate(top5, 1):
    p = CHARTS / f"top_{idx}_{r['team']}_{r['symbol']}_{r['tf']}_equity_dd.png"
    st = json.loads((STATE / f"{r['team']}_{r['symbol']}_{r['tf']}.json").read_text(encoding="utf-8"))
    tr = st["trades"]
    rs = np.array([float(t["r"]) for t in tr], dtype=float)
    eq = 10000.0 * np.cumprod(1.0 + 0.01 * rs) if len(rs) else np.array([10000.0])
    peak = np.maximum.accumulate(eq)
    dd = (peak - eq) / peak * 100.0
    dates = [str(t.get("date", "")) for t in tr]
    # mark by date: holdout starts 2024-07-01
    oos_idx = next((i for i, d in enumerate(dates) if d >= "2024-07-01"), None)
    if oos_idx is None:
        oos_idx = next((i for i, t in enumerate(tr) if str(t.get("date", "")) >= "2024-07-01"), None)
    x = np.arange(len(eq))
    fig, axes = plt.subplots(2, 1, figsize=(10, 5.6), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    axes[0].plot(x, eq, color="#1f4e79", lw=1.4)
    axes[0].axhline(10000, color="grey", lw=0.8, ls="--")
    axes[1].fill_between(x, -dd, 0, color="#c0392b", alpha=0.55)
    axes[1].set_ylabel("Drawdown %")
    axes[0].set_ylabel("Equity $ (1% risk chain)")
    axes[0].set_title(f"#{idx} {r['team']} {r['symbol']} {r['tf']} — {r['verdict']} — OOS {pct(r['oos_net_pct'])}, DD {pct(r['oos_max_dd_pct'])}", fontsize=10)
    if oos_idx is not None:
        for ax in axes:
            ax.axvline(oos_idx, color="black", lw=1.0, ls=":")
        axes[0].text(oos_idx, axes[0].get_ylim()[1], " holdout start", va="top", fontsize=8)
    ticks = list(range(0, max(1, len(eq)), max(1, len(eq) // 6)))
    axes[1].set_xticks(ticks)
    axes[1].set_xticklabels([dates[min(i, len(dates)-1)] if dates else str(i) for i in ticks], rotation=20, ha="right", fontsize=7)
    for ax in axes:
        ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(p, dpi=120)
    plt.close(fig)
    W(f"**#{idx} {r['team']} {r['symbol']} {r['tf']}** — {r['verdict']}; OOS net {pct(r['oos_net_pct'])}, OOS max DD {pct(r['oos_max_dd_pct'])}.")
    W("")
    W(f"![{r['team']} {r['symbol']} {r['tf']} equity and drawdown](agent_teams/charts/{p.name})")
    W("")

W("## 4. What the numbers say")
W("")
robust_by_team = Counter(r["team"] for r in ROBUST)
W(f"- **Single-team winner: {TEAM_WIN['team']}** by pass-verdict count ({TEAM_WIN['pass_verdict']} passing cells, "
  f"{robust_by_team.get(TEAM_WIN['team'],0)} ROBUST; OOS sum {f(TEAM_WIN['oos_net_sum_pct'],2)}% across valid cells; "
  f"{TEAM_WIN['pass_oos']} OOS prop passes). "
  f"**{TEAM_RUNNER['team']} is second** ({TEAM_RUNNER['pass_verdict']} passing cells, {robust_by_team.get(TEAM_RUNNER['team'],0)} ROBUST, "
  f"OOS sum {f(TEAM_RUNNER['oos_net_sum_pct'],2)}%, {WIN_COUNTS.get(TEAM_RUNNER['team'],0)}/11 symbol wins). "
  f"Best single-team cell: {BEST_SINGLE['team']} {BEST_SINGLE['symbol']} {BEST_SINGLE['tf']} "
  f"(OOS {pct(BEST_SINGLE['oos_net_pct'])}, PF {f(BEST_SINGLE['oos_profit_factor'])}, DD {pct(BEST_SINGLE['oos_max_dd_pct'])}, "
  f"{BEST_SINGLE['oos_trades']} trades); next: {SECOND_SINGLE['team']} {SECOND_SINGLE['symbol']} {SECOND_SINGLE['tf']} "
  f"(OOS {pct(SECOND_SINGLE['oos_net_pct'])}). No passing cell: {', '.join(NO_PASS_TEAMS) if NO_PASS_TEAMS else 'none'}.")
if META_BEST:
    meta_mc = next(r for r in cross if r["team"] == "META")
    W(f"- **META vs the best single team:** {cell_label(META_BEST)} is `{META_BEST['verdict']}` (IS {pct(META_BEST['is_net_pct'])}, "
      f"OOS {pct(META_BEST['oos_net_pct'])}, PF {f(META_BEST['oos_profit_factor'])}, WR {pct(META_BEST['oos_win_rate'],1)}, "
      f"DD {pct(META_BEST['oos_max_dd_pct'])}, {META_BEST['oos_trades']} OOS trades, WF {META_BEST['wf_positive_folds']}/4, "
      f"stable {yn(META_BEST['stable'])}, MC P12 {f(META_BEST['mc_p12_breach'],3)}, P8 {f(META_BEST['mc_p8_pass'],3)}). "
      f"Under the pre-set gate it is the **top-ranked cell overall** when ROBUST is the first tier. "
      f"On raw OOS return, META {pct(META_BEST['oos_net_pct'])} vs best single-team {cell_label(BEST_SINGLE)} {pct(BEST_SINGLE['oos_net_pct'])} "
      f"and second single-team {cell_label(SECOND_SINGLE)} {pct(SECOND_SINGLE['oos_net_pct'])}. "
      f"META has {len(META_PASS)} passing cell(s) and {robust_by_team.get('META',0)} ROBUST cell(s) vs {TEAM_WIN['team']} "
      f"{TEAM_WIN['pass_verdict']} passing / {robust_by_team.get(TEAM_WIN['team'],0)} ROBUST and {TEAM_RUNNER['team']} "
      f"{TEAM_RUNNER['pass_verdict']} passing / {robust_by_team.get(TEAM_RUNNER['team'],0)} ROBUST. So META is marginally top on this one cell, "
      f"not a clear win over the best single desk.")
W(f"- **Overfitting verdict:** the evidence is mixed. {len(PASS)}/264 rows pass the gate, and the single-team pass rate is "
  f"{len(SINGLE_PASS)}/220 ({100.0*len(SINGLE_PASS)/220.0:.1f}%). {len(ROBUST)} cell(s) are ROBUST ({ROBUST_TXT}). "
  f"Many survivors are `UNSTABLE_NEIGHBORS`; treat the passing cells as research candidates that need forward testing, not as "
  f"production promises. No monthly profit guarantee is made.")
N_NO_VALID = sum(1 for r in rows if r["verdict"] == "NO_VALID_CONFIG")
W(f"- `NO_VALID_CONFIG` is frequent: {N_NO_VALID}/264 rows ({100.0*N_NO_VALID/264.0:.1f}%). Most come from the desks and timeframes where the IS "
  "prop gate leaves no threshold-valid module. These are honest no-trade outcomes, not hidden failures.")
W("")
W("## 5. Files and reproducibility")
W("")
W("- Code: `python/agent_teams/engine.py` (new primitives, `TeamCell`), `python/agent_teams/run_teams.py` (search, router, "
  "agents, SCORE_THRESHOLD + VETO_STRICT, walk-forward, MC, stability, META, CSVs), `python/agent_teams/make_report.py` (this report and charts).")
W("- CSVs in `results/agent_teams/`: `team_cell_results.csv` (all 264 rows), `team_summary.csv`, `cross_team_best.csv`, "
  "`symbol_winners.csv`, `top5_overall.csv`, `best_cells_overall.csv`, `walkforward_folds.csv`, `stability_neighbors.csv`; "
  "per-cell JSON state in `results/agent_teams/_state/` (includes `prim_cfgs` for every PRIM_x and `team_cfgs` for META). "
  "Shared repo cache is `results/multiagent/_cache` (large, local).")
W("- Reproduce: `python3 python/agent_teams/run_teams.py --workers 4` (or `--assemble-only` from saved state), then "
  "`python3 python/agent_teams/make_report.py`.")
W("- Fixed in this turn: aligned the daily array to the exact bar-day calendar of each cell (so IS ends 2024-06-28 and holdout starts "
  "2024-07-01), replaced the legacy 11-symbol day constants with real per-cell day counts, and saved `PRIM_x` mappings for every "
  "team cell and per-team configs for META so the exact rules can be written out.")
W("")
W("---")
W("")
W("## خلاصه فارسی (Persian summary)")
W("")
W("این مطالعه پنج میز مستقل عامل‌محور (TREND، MEAN_REVERSION، BREAKOUT، PRICE_ACTION_SMC، MOMENTUM) و یک تیم META را "
  "روی داده‌های Dukascopy 1 دقیقه‌ای، ۱۱ نماد × ۴ تایم‌فریم، با هزینه‌ها، تقسیم IS تا ۲۰۲۴-۰۶-۳۰ و هلداوت قفل‌شده "
  "تا ۲۰۲۵-۱۲-۳۰، ریسک ۱٪، گیت پراپ ۵٪ روزانه/۱۲٪ کل و سقف ±8R آزمون کرد. **این میزها مبتنی بر قواعد و ماژول‌های "
  "موجود مخزن و نقش‌های عامل‌محور هستند، نه اجرای واقعی LLM یا GitHub agent؛ اجرای زندهٔ آن‌ها یک موضوع استقرار جداگانه است.** "
  "هیچ تضمینی برای سود ماهانه وجود ندارد و همهٔ خانه‌ها از جمله شکست‌ها و NO_VALID گزارش شده‌اند. تقویم روزها بر اساس سشن ET "
  "مخزن (روزهای کاری) است و آرایهٔ روزانهٔ رژیم/فاکتور با همان تقویم میله‌ها هم‌تراز شده تا مرز IS/هلداوت دقیق باشد.")
W("")
W("روش کار: هر تیم چهار عامل با وظایف متفاوت (تحقیق ستاپ، تأیید فاکتور/زمینه، گیت سشن/جهان، گیت ریسک)، روتر رژیم روزانه، "
  "حالت تصمیم SCORE_THRESHOLD با آستانهٔ جست‌وجوشده فقط روی IS و لایهٔ سخت VETO_STRICT دارد. جست‌وجو روی IS با نمونهٔ "
  "تصادفی تعیین‌شده (۶۰ یا ۷۰ کانفیگ در هر خانه) به‌علاوهٔ پریست‌های مشترک مخزن، حداقل ۳۰ معاملهٔ IS و رتبه‌بندی متناسب با پراپ انجام شد. "
  f"در مجموع {TOTAL_CFG:,} ارزیابی کانفیگ تیمی و ۴۹ ترکیب برای META در هر خانه اجرا شد. گیت کامل شامل هلداوت قفل‌شده، "
  "واک‌فوروارد ۴ تایی با بازبرازش، مونت‌کارلوی ۱۰۰۰ نمونه‌ای (P12، P8، P10)، پایداری پارامتر و حکم صریح بیش‌برازش است.")
W("")
meta_s = (f", و خانهٔ META: {cell_label(META_BEST)} با OOS {pct(META_BEST['oos_net_pct'])} و PF {f(META_BEST['oos_profit_factor'])}" if META_BEST else "")
W(f"نتیجه: از ۲۶۴ ردیف (۶ تیم × ۴۴ خانه)، **{len(PASS)} خانه پاس شد**: {len(ROBUST)} ROBUST و {len(PASS)-len(ROBUST)} PROMISING. "
  f"خانه‌های ROBUST: {ROBUST_TXT}. بهترین خانهٔ تک‌تیمی: **{cell_label(BEST_SINGLE)}** با IS {pct(BEST_SINGLE['is_net_pct'])}، "
  f"OOS {pct(BEST_SINGLE['oos_net_pct'])}، PF {f(BEST_SINGLE['oos_profit_factor'])}، DD {pct(BEST_SINGLE['oos_max_dd_pct'])}، "
  f"{BEST_SINGLE['oos_trades']} معاملهٔ OOS، WF {BEST_SINGLE['wf_positive_folds']}/4؛ خانهٔ دوم تک‌تیمی "
  f"**{cell_label(SECOND_SINGLE)}** با OOS {pct(SECOND_SINGLE['oos_net_pct'])}{meta_s}.")
W("")
meta_ps = (f"META از نظر گیت، {len(META_PASS)} خانهٔ پاس‌شده و {robust_by_team.get('META',0)} ROBUST دارد؛ بهترین خانهٔ آن "
           f"{cell_label(META_BEST)} با OOS {pct(META_BEST['oos_net_pct'])} در برابر {cell_label(BEST_SINGLE)} با "
           f"{pct(BEST_SINGLE['oos_net_pct'])} است؛ یعنی اختلاف بهترین خانه بسیار کم است و META برندهٔ قاطع نیست. "
           if META_BEST else "")
W(f"برندهٔ مقایسهٔ تک‌تیمی‌ها **{TEAM_WIN['team']}** است با {TEAM_WIN['pass_verdict']} خانهٔ پاس‌شده (بیشترین) و مجموع OOS "
  f"{f(TEAM_WIN['oos_net_sum_pct'],2)}٪؛ **{TEAM_RUNNER['team']}** دوم است با {TEAM_RUNNER['pass_verdict']} خانه، "
  f"{robust_by_team.get(TEAM_RUNNER['team'],0)} خانهٔ ROBUST، مجموع OOS {f(TEAM_RUNNER['oos_net_sum_pct'],2)}٪ و "
  f"{WIN_COUNTS.get(TEAM_RUNNER['team'],0)}/11 برد نماد. تیم‌های بدون خانهٔ پاس‌شده: {', '.join(NO_PASS_TEAMS) if NO_PASS_TEAMS else 'none'}. "
  + meta_ps
  + f"حکم بیش‌برازش: شواهد مختلط است؛ {len(SINGLE_PASS)}/۲۲۰ خانهٔ تک‌تیمی ({100.0*len(SINGLE_PASS)/220.0:.1f}٪) "
  + f"پاس شده‌اند، {len(ROBUST)} خانه ROBUST است و چند بازمانده ناپایدارند؛ این‌ها نامزدهای پژوهشی برای تست آینده‌اند، نه تضمین سود.")
W("")
W(f"ریسک‌ها و هشدارها: تراکم نتایج در برخی نمادها و شاخص‌ها، ناپایداری همسایگی در چند خانه، {N_NO_VALID} خانهٔ NO_VALID_CONFIG "
  "از ۲۶۴ و نبود تضمین سود ماهانه. برای قدم بعدی از آریان لازم است: تأیید مشخصات دقیق نمادها (به‌ویژه DSHUSD) و هزینه‌های واقعی بروکر، "
  "تعیین اندازهٔ سرمایه و محدودیت‌های پراپ واقعی، تصمیم دربارهٔ اجرای زندهٔ این میزها در حسابرسی کاغذی/فوروارد و این‌که آیا "
  "می‌خواهد معماری LLM-agent جداگانه‌ای برای استقرار ساخته شود.")
W("")

REPORT.write_text("\n".join(A) + "\n", encoding="utf-8")
print("wrote", REPORT, "lines", len(A), "chars", sum(len(x) for x in A))
for r in top5:
    print("chart expected:", CHARTS / f"top_{top5.index(r)+1}_{r['team']}_{r['symbol']}_{r['tf']}_equity_dd.png")
