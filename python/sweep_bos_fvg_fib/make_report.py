"""Build the SWEEP -> BOS -> FVG -> FIB report and top-cell charts."""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "sweep_bos_fvg_fib"
STATE = OUT / "_state"
CHARTS = OUT / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)
REPORT = ROOT / "results" / "REPORT_SWEEP_BOS_FVG_FIB_11SYMBOLS.md"


def load(name):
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


def yn(v):
    if isinstance(v, bool):
        return "yes" if v else "no"
    return "yes" if str(v).lower() in ("true", "1") else "no"


def state_path(r):
    if r["variant"] == "single_tf":
        return STATE / f"SINGLE_{r['symbol']}_{r['entry_tf']}.json"
    return STATE / f"MTF_{r['symbol']}_{r['structure_tf']}_{r['entry_tf']}.json"


single = load("single_tf_cells.csv")
mtf = load("mtf_cells.csv")
alli = load("all_cells.csv")
stage_a = load("stage_a_base.csv")
abl = load("step_ablation_summary.csv")
filt = load("filter_summary.csv")
top = load("top_cells.csv")
top5 = top[:5]
with open(OUT / "top5_cells.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(top5[0].keys()))
    w.writeheader()
    w.writerows(top5)

verdict_counts = Counter(r["verdict"] for r in alli)
single_counts = Counter(r["verdict"] for r in single)
mtf_counts = Counter(r["verdict"] for r in mtf)
pass_rows = [r for r in alli if r["verdict"] in ("ROBUST", "PROMISING", "WEAK")]
weak_rows = [r for r in alli if r["verdict"] == "WEAK"]
robust_rows = [r for r in alli if r["verdict"] == "ROBUST"]
promising_rows = [r for r in alli if r["verdict"] == "PROMISING"]
valid_rows = [r for r in alli if int(r["is_trades"]) >= 30]
stage_a_net = [r for r in stage_a if r["budget"] == "net"]
stage_a_gross = [r for r in stage_a if r["budget"] == "gross"]
sa_net_sum = sum(float(r["net_pct"]) for r in stage_a_net)
sa_gross_sum = sum(float(r["net_pct"]) for r in stage_a_gross)
sa_ge30 = sum(1 for r in stage_a_net if int(r["trades"]) >= 30)
sa_edge = [r for r in stage_a_net if r["has_edge"] == "True"]
ab = {r["stage_name"]: r for r in abl}
fl = {r["filter"]: r for r in filt}
n_no = verdict_counts.get("NO_VALID_CONFIG", 0)
n_failprop = verdict_counts.get("FAIL_PROP", 0)

W = []
A = W.append

A("# SWEEP -> BOS -> FVG -> Fibonacci Golden Pocket on 11 Symbols x 4 Timeframes")
A("")
A("**One standalone strategy, four steps in strict order. Stage A edge check, Stage C IS-only search, full validation gate, step ablation, filters, and multi-timeframe variants.**")
A("")
A("## 0. Scope and honesty statement")
A("")
A("This is a **single rule-based strategy**, not the SMC desk from the agent-teams study and not a live LLM or GitHub agent stack. "
  "The four steps (liquidity sweep, break of structure, fair value gap, Fibonacci golden pocket) are implemented from scratch in "
  "`python/sweep_bos_fvg_fib/engine.py`. The numbers are historical backtests, **not a guarantee of future or monthly profit**. "
  "Every cell is reported, including `NO_VALID_CONFIG`, `FAIL_PROP`, `FAIL_IS`, `FAIL_PROP_OOS` and `WEAK`; no failed cell is hidden.")
A("")
A(f"**Headline:** {len(alli)} cells were evaluated (44 single-timeframe + 66 multi-timeframe). "
  f"**{len(robust_rows)} ROBUST and {len(promising_rows)} PROMISING cells passed the full gate.** "
  f"There are **{len(weak_rows)} WEAK cells** (positive OOS with prop pass, but fewer than 30 OOS trades). "
  f"Verdict counts: {dict(verdict_counts)}. **The strict four-step sequence has no validated edge after costs.** "
  "The sweep-only baseline is already negative, and the Fibonacci overlap removes about 85% of the trades without creating a positive edge. "
  "This is stated plainly because that is what the numbers show.")
A("")
A("## 1. Data, costs, split, sizing, session calendar")
A("")
A("- Data: Dukascopy 1-minute bid, 2021-01-01..2025-12-30; 11 symbols (NDXUSD, DJIUSD, SPXUSD, DAXEUR, EURUSD, XAUUSD, XAGUSD, BRNUSD, ETHUSD, LTCUSD, DSHUSD).")
A("- Bars for this study use the **full 24-hour raw data in UTC days** (non-crypto: Monday-Friday; crypto: all days) so that the requested London, New York open, New York PM, own-session and crypto-weekend filters are real and testable. This differs from the earlier ET-session-only agent-teams bars and is stated explicitly.")
A("- In-sample (IS): 2021-01-01..2024-06-28 (last IS session day; split at 2024-07-01). Locked holdout (OOS): 2024-07-01..2025-12-30. No holdout value was used for parameter, stage, filter or variant selection.")
A("- Sizing: 1% risk per trade, fractional. Prop gate: 5% daily loss limit and 12% total drawdown limit on a $10,000 account.")
A("- Costs: inherited repo costs (half spread per side plus commission per unit and 0.015%/day swap); realised R is clipped to **+/-8R**. Signal on close of bar `b`, entry at open of the next bar; one position at a time; stop checked before target inside a bar. No look-ahead.")
A("- The crypto weekend rule (no Saturday/Sunday UTC entries) is **enforced in every cell**; the `crypto_weekend` filter row therefore equals `none`.")
A("")
A("## 2. The four-step setup, invalidation, stops, targets and variants")
A("")
A("### 2.1 Exact base sequence (strict order)")
A("")
A("1. **SWEEP.** A liquidity level is taken out and price closes back inside within `sweep_window` N bars. "
  "Base levels are the recent swing extreme over `sweep_len` L bars (short: a high above the prior swing high; long: a low below the prior swing low). "
  "Level sources can be swing only, session high/low + previous-day high/low, or all levels combined. The takeout extreme is the sweep extreme.")
A("2. **BOS.** Within `bos_max` bars after the sweep close, price closes beyond the last opposing swing point before the sweep "
  "(short: close below the prior swing low; long: close above the prior swing high). The BOS extreme is the lowest low (short) or highest high (long) from the sweep bar to the BOS bar.")
A("3. **FVG.** After the BOS, within `fvg_max` bars, a three-bar imbalance forms in the reversal direction: short `low[b-2] > high[b]`, long `high[b-2] < low[b]`. The FVG zone is `[high[b], low[b-2]]` for shorts and `[high[b-2], low[b]]` for longs. **Entry is a retest into the gap**, not a market entry at the BOS: a later bar must touch the entry zone; entry is at the open of the following bar.")
A("4. **FIB.** The entry zone must also overlap the Fibonacci golden pocket of the impulse leg from sweep extreme to BOS extreme. "
  "For shorts the retracement zone is `bos_extreme + 0.618..0.786 * (sweep_extreme - bos_extreme)`; for longs it is `bos_extreme - 0.786..0.618 * (bos_extreme - sweep_extreme)`. "
  "Base pocket is 0.618-0.786; widened variants are 0.500-0.786 and 0.618-0.886. A retest outside the pocket is skipped.")
A("")
A("**Invalidation:** before entry, a bar trading 0.25 ATR beyond the sweep extreme cancels the setup. "
  "**Stop:** sweep extreme +/-0.05 ATR (`sweep_extreme`), or 1.5/2.0 ATR from entry (`atr1.5`, `atr2.0`). "
  "**Targets/exits:** RR 1.0, 1.5, 2.0, 3.0, `trailing2ATR`, `time16` (exit at close after 16 bars), or `session_close` (exit at the last bar of the UTC day).")
A("")
A("### 2.2 Variants and filters")
A("")
A("- **Step ablation (fixed base parameters, all 44 single-TF cells):** sweep only; sweep+BOS; sweep+BOS+FVG; sweep+BOS+FVG+FIB (base).")
A("- **Fib pockets:** 0.618-0.786 (base), 0.500-0.786, 0.618-0.886.")
A("- **Direction:** both, long-only, short-only.")
A("- **Filters:** none; VWAP; key levels (session high/low, previous-day high/low, VWAP, round numbers); previous daily candle direction; previous daily body size >=0.35 daily ATR14; London 07:00-12:00 UTC; New York open 12:00-15:00 UTC; New York PM 15:00-21:00 UTC; own local session; ATR14/ATR20 ratio in [0.7,1.6]; day-range position; previous-day high/low; crypto weekend (always enforced).")
A("")
A("## 3. Stage A: does the base setup have any edge before optimization?")
A("")
A(f"Stage A uses the fixed base config (`len8, window6, bos12, fvg16, retest30, fib 0.618-0.786, sweep stop, RR2, both directions, swing levels, no extra filter`) on IS only, both gross (zero costs) and net. "
  f"**Gross IS net sum across 44 cells: {sa_gross_sum:,.1f}%; net IS net sum: {sa_net_sum:,.1f}%.** "
  f"{sa_ge30} of 44 cells have at least 30 IS trades; {len(sa_edge)} cells meet the weak Stage-A edge marker (>=30 trades, net>0, PF>1): "
  + (", ".join(f"{r['symbol']} {r['tf']} ({pct(r['net_pct'])} net, {r['trades']} trades, PF {f(r['profit_factor'])})" for r in sa_edge) if sa_edge else "none")
  + ". The other cells either have fewer than 30 trades or negative net, so Stage A does **not** show a reliable edge before optimization.")
A("")
A("Full 44-cell Stage A gross/net table with PF, WR and max DD is in `stage_a_base.csv`. Cells with at least 30 IS trades and positive net (base): " + (", ".join(f"{r['symbol']} {r['tf']} ({pct(r['net_pct'])}, {r['trades']} trades, PF {f(r['profit_factor'])})" for r in sa_edge) if sa_edge else "none") + ". The remaining cells are negative or have fewer than 30 trades.")
A("")
A("## 4. Step-by-step ablation (what each step adds and costs)")
A("")
A("All rows use the fixed base parameters above across the 44 single-timeframe cells. `IS net sum %` and `OOS net sum %` are sums of per-cell percentage returns, not a portfolio return. OOS is shown for information only and never used for selection.")
A("")
A("| Stage | IS trades | OOS trades | IS net sum % | OOS net sum % | IS positive cells | OOS positive cells | Median IS PF | Cells with IS trades |")
A("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
for name in ["sweep_only", "sweep_bos", "sweep_bos_fvg", "sweep_bos_fvg_fib"]:
    r = ab.get(name)
    if r:
        A(f"| {name} | {r['is_trades']} | {r['oos_trades']} | {f(r['is_net_sum_pct'])} | {f(r['oos_net_sum_pct'])} | {r['is_positive_cells']}/44 | {r['oos_positive_cells']}/44 | {f(r['is_pf_median'],3)} | {r['cells_with_is_trades']}/44 |")
A("")
sw, sb, sf, sfi = ab.get("sweep_only", {}), ab.get("sweep_bos", {}), ab.get("sweep_bos_fvg", {}), ab.get("sweep_bos_fvg_fib", {})
if sw and sfi:
    d_bos = int(sw["is_trades"]) - int(sb["is_trades"])
    d_fvg = int(sb["is_trades"]) - int(sf["is_trades"])
    d_fib = int(sf["is_trades"]) - int(sfi["is_trades"])
    A(f"**Reading the ablation:** sweep-only has {sw['is_trades']} IS trades and a median PF of {f(sw['is_pf_median'],3)}. "
      f"Adding BOS removes {d_bos} trades ({(100.0*d_bos/max(1,int(sw['is_trades']))):.1f}%) and raises median PF to {f(sb['is_pf_median'],3)}. "
      f"Adding FVG removes another {d_fvg} trades and leaves median PF at {f(sf['is_pf_median'],3)}. "
      f"Adding the Fibonacci overlap removes {d_fib} trades ({(100.0*d_fib/max(1,int(sf['is_trades']))):.1f}% of the FVG stage) and lowers median PF to {f(sfi['is_pf_median'],3)}. "
      "Every stage has negative IS and OOS net sums. The sweep is already negative; BOS improves quality but does not create an edge; FVG adds little; the Fibonacci overlap is the main trade-count killer. "
      "Costs make the loss larger (Stage A gross sum is still negative), so costs are not the only problem.")
A("")
A("## 5. Filter table")
A("")
A("Each row applies one filter to the fixed base four-step setup across the 44 single-timeframe cells. OOS is shown for information only.")
A("")
A("| Filter | IS trades | OOS trades | IS net sum % | OOS net sum % | IS positive cells | OOS positive cells | Median IS PF |")
A("|---|---:|---:|---:|---:|---:|---:|---:|")
order = ["none", "vwap", "key_levels", "prev_day_dir", "prev_day_body", "london_open", "ny_open", "ny_pm", "own_session", "atr_ratio", "day_range_pos", "prev_day_hl", "crypto_weekend"]
for name in order:
    r = fl.get(name)
    if r:
        A(f"| {name} | {r['is_trades']} | {r['oos_trades']} | {f(r['is_net_sum_pct'])} | {f(r['oos_net_sum_pct'])} | {r['is_positive_cells']}/44 | {r['oos_positive_cells']}/44 | {f(r['is_pf_median'],3)} |")
A("")
best_filter = max((fl[k] for k in fl if k != "none"), key=lambda r: float(r["is_net_sum_pct"]), default=None)
if best_filter:
    A(f"No filter turns the base setup positive. The least-negative IS sum is `{best_filter['filter']}` ({f(best_filter['is_net_sum_pct'])}% IS, median PF {f(best_filter['is_pf_median'],3)}); "
      "`key_levels` has the best median PF among the filters but is still negative. Session filters cut trades sharply (London, NY open, NY PM) without producing a positive edge.")
A("")
A("## 6. Stage C: IS-only search and full validation gate")
A("")
A("**Search method:** for every cell, a deterministic seeded random sample from the full discrete structural grid plus fixed base/fib/direction/stop/exit variants. "
  f"Grid size: {single[0]['grid_size']} combinations. Search configs per cell: {single[0]['search_configs']} for single-timeframe cells (44 cells) and {mtf[0]['search_configs']} for multi-timeframe cells (66 cells). "
  "Seed = `20261225 + symbol_index*1000 + timeframe_index*10` (single) or `+500+pair_index*17` (MTF). "
  "A config enters the candidate pool only with at least 30 IS trades. The chosen config is the highest prop-aware score (`net_pct - 3*max(0,DD-8) - 3*max(0,daily_loss-4)`) among IS-valid configs; if none is IS-valid, the best net config with >=30 IS trades is shown and marked failed.")
A("")
A("**Gate:** locked holdout; 4-fold anchored walk-forward with refit of config choice on each train part; 1,000-resample Monte Carlo on OOS trade R with P(12% DD breach), P(net>=8%), P(net>=10%); one-at-a-time parameter stability across neighbours (stable = >=3 neighbours, >=60% positive IS, >=60% positive OOS, OOS net>0). "
  "`ROBUST` requires IS net>0, OOS net>0, >=30 OOS trades, OOS prop pass, WF >=3/4, stable and MC P12 <=50%; `PROMISING` requires the same OOS conditions with WF >=2/4 or stable, but not ROBUST. `WEAK` has positive OOS and OOS prop pass but fails trade count or WF/stability.")
A("")
A(f"**Single-timeframe result:** {dict(single_counts)}. **Multi-timeframe result:** {dict(mtf_counts)}.")
A("")
A("### 6.1 All 44 single-timeframe cells")
A("")
A("| Symbol | TF | Verdict | IS net % | IS trades | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS trades | OOS avg daily $ | Best/worst month % | OOS prop | WF | MC P12 |")
A("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|")
for r in single:
    A(f"| {r['symbol']} | {r['entry_tf']} | {r['verdict']} | {f(r['is_net_pct'])} | {r['is_trades']} | {f(r['oos_net_pct'])} | {f(r['oos_profit_factor'])} | {pct(r['oos_win_rate'],1)} | {f(r['oos_max_dd_pct'])} | {r['oos_trades']} | {f(r['oos_avg_daily_usd'])} | "
      f"{pct(r['best_month_pct'])} / {pct(r['worst_month_pct'])} | {yn(r['oos_prop_pass'])} | {r['wf_positive_folds']}/4 | {f(r['mc_p12_breach'],3)} |")
A("")
A("Note: best/worst month is the full 2021-2025 trade equity chain. `OOS prop` is the 5% daily / 12% total gate. `WF` is positive folds out of 4. "
  "The full per-cell columns (IS PF/WR/DD/avg daily, OOS P8/P10, stability %, stable flag, flags) are in `single_tf_cells.csv`.")
A("")
A("### 6.2 WEAK cells (the only positive-OOS outcomes)")
A("")
if weak_rows:
    A("| Variant | Cell | Symbol | Verdict | IS net % | IS trades | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS trades | OOS avg daily $ | WF | MC P12 | Stable | Flags |")
    A("|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|")
    for r in weak_rows:
        A(f"| {r['variant']} | {r['cell']} | {r['symbol']} | {r['verdict']} | {f(r['is_net_pct'])} | {r['is_trades']} | {f(r['oos_net_pct'])} | {f(r['oos_profit_factor'])} | {pct(r['oos_win_rate'],1)} | {f(r['oos_max_dd_pct'])} | {r['oos_trades']} | {f(r['oos_avg_daily_usd'])} | {r['wf_positive_folds']}/4 | {f(r['mc_p12_breach'],3)} | {yn(r['stable'])} | {r['flags']} |")
else:
    A("No WEAK cells.")
A("")
A("All seven WEAK cells fail the 30-OOS-trade minimum and most fail walk-forward; none meets the full gate. They are research candidates only, not validated edges.")
A("")
A("## 7. Multi-timeframe variant: HTF structure, LTF retest entry")
A("")
A("Pairs: 15m>1m, 15m>3m, 15m>5m, 5m>1m, 5m>3m, 3m>1m (structure TF > entry TF). "
  "Sweep, BOS and the FVG / Fibonacci zone are detected on the higher-timeframe bars; the retest into the zone and the entry/exit simulation are taken on the lower-timeframe bars. "
  "Same costs, split, prop gate, 100-config seeded search per cell, and gate as the single-TF cells.")
A("")
A("| Pair | Cells | ROBUST | PROMISING | WEAK | FAIL_PROP | FAIL_IS | FAIL_PROP_OOS | NO_VALID | IS trades | OOS trades | IS net sum % | OOS net sum % |")
A("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
for pair in ["15m>1m", "15m>3m", "15m>5m", "5m>1m", "5m>3m", "3m>1m"]:
    prs = [r for r in mtf if f"{r['structure_tf']}>{r['entry_tf']}" == pair]
    if not prs:
        continue
    cc = Counter(r["verdict"] for r in prs)
    A(f"| {pair} | {len(prs)} | {cc.get('ROBUST',0)} | {cc.get('PROMISING',0)} | {cc.get('WEAK',0)} | {cc.get('FAIL_PROP',0)} | {cc.get('FAIL_IS',0)} | {cc.get('FAIL_PROP_OOS',0)} | {cc.get('NO_VALID_CONFIG',0)} | "
      f"{sum(int(r['is_trades']) for r in prs)} | {sum(int(r['oos_trades']) for r in prs)} | {f(sum(float(r['is_net_pct']) for r in prs))} | {f(sum(float(r['oos_net_pct']) for r in prs))} |")
A("")
A("### 7.1 Multi-timeframe positive-OOS cells")
A("")
A("The full 66-row per-cell MTF table (IS/OOS net %, PF, WR, max DD, trades, avg daily $, best/worst month, prop, WF, MC, stability, flags) is in `mtf_cells.csv`. The only MTF cells with positive OOS are:")
A("")
A("| Pair | Symbol | Verdict | IS net % | IS trades | OOS net % | OOS trades | OOS prop | WF | MC P12 |")
A("|---|---|---|---:|---:|---:|---:|---|---:|---:|")
for r in [x for x in mtf if x["verdict"] in ("ROBUST", "PROMISING", "WEAK")]:
    A(f"| {r['structure_tf']}>{r['entry_tf']} | {r['symbol']} | {r['verdict']} | {f(r['is_net_pct'])} | {r['is_trades']} | {f(r['oos_net_pct'])} | {r['oos_trades']} | {yn(r['oos_prop_pass'])} | {r['wf_positive_folds']}/4 | {f(r['mc_p12_breach'],3)} |")
A("")
mtf_best = sorted([r for r in mtf if r["verdict"] in ("ROBUST", "PROMISING", "WEAK")], key=lambda r: -float(r["oos_net_pct"]))
if mtf_best:
    mb = mtf_best[0]
    A(f"Best MTF cell: **{mb['cell']} {mb['symbol']} — {mb['verdict']}**, IS {pct(mb['is_net_pct'])} ({mb['is_trades']} trades), OOS {pct(mb['oos_net_pct'])} ({mb['oos_trades']} trades), OOS PF {f(mb['oos_profit_factor'])}, WF {mb['wf_positive_folds']}/4, MC P12 {f(mb['mc_p12_breach'],3)}. "
      "It does not pass the 30-OOS-trade minimum, so it is WEAK only. MTF does not rescue the sequence.")
else:
    A("No MTF cell reached WEAK or better.")
A("")
A("## 8. Best 5 cells overall with their exact rules")
A("")
A("Rank order: verdict tier first (`ROBUST > PROMISING > WEAK > FAIL_PROP_OOS > ...`), then OOS net. "
  "**Important:** no cell passed the full gate; the five below are the best observed cells, all `WEAK` or failed, and must not be read as validated edges.")
A("")
for idx, r in enumerate(top5, 1):
    sp = state_path(r)
    st = json.loads(sp.read_text(encoding="utf-8"))
    row = st["row"]
    p = row.get("params") or {}
    A(f"### {idx}. {r['cell']} — {r['symbol']} — `{r['verdict']}`")
    A("")
    A(f"- Numbers: IS net **{pct(r['is_net_pct'])}** ({r['is_trades']} trades), OOS net **{pct(r['oos_net_pct'])}** ({r['oos_trades']} trades), "
      f"OOS PF **{f(r['oos_profit_factor'])}**, OOS WR **{pct(r['oos_win_rate'],1)}**, OOS max DD **{pct(r['oos_max_dd_pct'])}**, "
      f"OOS avg daily **${f(r['oos_avg_daily_usd'])}**, best/worst month **{pct(r['best_month_pct'])} / {pct(r['worst_month_pct'])}**. "
      f"OOS prop pass **{yn(r['oos_prop_pass'])}**, WF **{r['wf_positive_folds']}/4**, MC P12 **{f(r['mc_p12_breach'],3)}**, "
      f"P8 **{f(r['mc_p8_pass'],3)}**, P10 **{f(r['mc_p10_pass'],3)}**, stability **{f(r['stability_pct'],1)}%**, stable **{yn(r['stable'])}**, flags `{r['flags']}`.")
    A(f"- Exact config: `{row['best_cfg']}`.")
    if p:
        A(f"- Interpreted: stage `{p.get('stage')}`; sweep length {p.get('sweep_len')}, sweep window {p.get('sweep_window')}, BOS max {p.get('bos_max')}, FVG max {p.get('fvg_max')}, retest max {p.get('retest_max')}; "
          f"fib pocket `{p.get('fib')}`; stop `{p.get('stop')}`; exit `{p.get('exit')}`; direction `{p.get('direction')}`; sweep levels `{p.get('sweep_levels')}`; filter `{p.get('filter')}`; "
          f"structure TF `{p.get('structure_tf')}`, entry TF `{p.get('entry_tf')}`.")
    if r["variant"] == "multi_tf":
        A("- MTF execution: sweep, BOS, FVG and Fibonacci zone are found on the higher timeframe; the retest into the gap/pocket zone and the entry, stop, target and time/session exit are taken on the lower timeframe.")
    A("")
A("## 9. Equity and drawdown charts for the top 5 cells")
A("")
A("Charts chain the realised trade R values at 1% risk (`equity *= 1 + 0.01*R`, starting at $10,000) from the stored trade list, with the locked holdout start marked. They are trade-by-trade, not mark-to-market.")
A("")
for idx, r in enumerate(top5, 1):
    sp = state_path(r)
    st = json.loads(sp.read_text(encoding="utf-8"))
    tr = st.get("trades", [])
    rs = np.array([float(t["r"]) for t in tr], dtype=float)
    eq = 10000.0 * np.cumprod(1.0 + 0.01 * rs) if len(rs) else np.array([10000.0])
    peak = np.maximum.accumulate(eq)
    dd = (peak - eq) / peak * 100.0
    dates = [str(t.get("date", "")) for t in tr]
    oos_idx = next((i for i, d in enumerate(dates) if d >= "2024-07-01"), None)
    x = np.arange(len(eq))
    fig, axes = plt.subplots(2, 1, figsize=(10, 5.6), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    axes[0].plot(x, eq, color="#1f4e79", lw=1.4)
    axes[0].axhline(10000, color="grey", lw=0.8, ls="--")
    axes[1].fill_between(x, -dd, 0, color="#c0392b", alpha=0.55)
    axes[1].set_ylabel("Drawdown %")
    axes[0].set_ylabel("Equity $ (1% risk chain)")
    axes[0].set_title(f"#{idx} {r['cell']} {r['symbol']} — {r['verdict']} — OOS {pct(r['oos_net_pct'])}, DD {pct(r['oos_max_dd_pct'])}", fontsize=10)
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
    png = CHARTS / f"top_{idx}_{r['cell'].replace(' ', '_').replace('>', 'to')}_{r['symbol']}_equity_dd.png"
    fig.savefig(png, dpi=120)
    plt.close(fig)
    A(f"**#{idx} {r['cell']} {r['symbol']}** — {r['verdict']}; OOS net {pct(r['oos_net_pct'])}, OOS max DD {pct(r['oos_max_dd_pct'])}.")
    A("")
    A(f"![{r['cell']} {r['symbol']} equity and drawdown](sweep_bos_fvg_fib/charts/{png.name})")
    A("")
A("## 10. What the numbers say")
A("")
A(f"- **No validated edge.** {len(robust_rows)} ROBUST, {len(promising_rows)} PROMISING, {len(weak_rows)} WEAK out of {len(alli)} cells. "
  f"{n_no} cells are `NO_VALID_CONFIG`, {n_failprop} `FAIL_PROP` (no IS-valid config), and the rest fail IS or OOS. No cell passes the full gate.")
A(f"- **Which step kills it:** sweep-only is already negative (IS net sum {f(sw.get('is_net_sum_pct'))}%, median PF {f(sw.get('is_pf_median'),3)}). "
  f"BOS cuts trades by about 79% and raises median PF to {f(sb.get('is_pf_median'),3)} but stays negative. FVG changes little. "
  f"Fibonacci overlap removes about 85% of the remaining trades and does not create a positive edge (median PF {f(sfi.get('is_pf_median'),3)}). "
  "So the sequence has no edge at any step; the golden-pocket intersection is the main frequency killer, not the creator of edge.")
A(f"- **Costs:** Stage A base gross IS sum is {f(sa_gross_sum)}% and net IS sum is {f(sa_net_sum)}%. Costs make the loss much worse, but the gross result is also negative, so the problem is not only costs.")
A("- **Filters:** none of the 13 filters turns the fixed base setup positive. London, NY open and NY PM cut trade count without adding a positive edge; key levels has the best median PF (still <0.6).")
A("- **MTF:** 66 MTF cells produce two WEAK cells; none passes the gate. Higher-timeframe structure plus lower-timeframe retest does not fix the negative base edge.")
A("- **Overfitting verdict:** the sequence fails out-of-sample; there is no evidence of a stable, prop-compliant edge. The apparent positive IS flukes (for example some DSHUSD/LTCUSD/DAXEUR cells) fail on holdout or have too few trades; do not treat them as production candidates. No monthly profit guarantee is made.")
A("")
A("## 11. Files and reproducibility")
A("")
A("- Code: `python/sweep_bos_fvg_fib/engine.py` (standalone four-step state machine, entry simulator, filters, MTF mapping), `run_study.py` (Stage A, ablation, filters, Stage C, gate, CSVs), `make_report.py` (this report and charts).")
A("- CSVs in `results/sweep_bos_fvg_fib/`: `stage_a_base.csv`, `step_ablation_cells.csv`, `step_ablation_summary.csv`, `filter_cells.csv`, `filter_summary.csv`, `single_tf_cells.csv`, `mtf_cells.csv`, `all_cells.csv`, `top_cells.csv`, `top5_cells.csv`, `walkforward_folds.csv`, `stability_neighbors.csv`; per-cell JSON state with trades in `_state/`.")
A("- Reproduce: `python3 python/sweep_bos_fvg_fib/run_study.py --workers 3 --force`, then `python3 python/sweep_bos_fvg_fib/make_report.py`.")
A("")
A("---")
A("")
A("## خلاصه فارسی (Persian summary)")
A("")
A("این مطالعه یک استراتژی واحد و مبتنی بر قواعد است که چهار مرحله را دقیقاً به ترتیب اجرا می‌کند: ۱) جاروب نقدینگی (SWEEP) با بسته‌شدن دوباره داخل محدوده در پنجره N، ۲) شکست ساختار (BOS) در جهت برگشت، ۳) شکاف ارزش منصفانه (FVG) و ورود روی ری‌تست شکاف، ۴) فیلتر جیب طلایی فیبوناچی 0.618 تا 0.786 روی ساقهٔ حرکت از سقف/کف جاروب تا انتهای BOS. این پیاده‌سازی مستقل است و منطق میز SMC قبلی را بازاستفاده نمی‌کند؛ عامل LLM یا GitHub agent زنده‌ای اجرا نشده و هیچ تضمین سود ماهانه‌ای وجود ندارد.")
A("")
A(f"داده‌ها همان دادهٔ ۱ دقیقه‌ای Dukascopy است (۱۱ نماد، ۲۰۲۱-۰۱-۰۱ تا ۲۰۲۵-۱۲-۳۰) اما برای قابل‌آزمون‌بودن فیلترهای سشن لندن/نیویورک/سشن خود نماد، میله‌ها روی دادهٔ ۲۴ ساعته در روزهای UTC ساخته شده‌اند (کریپتو همهٔ روزها با قاعدهٔ ممنوعیت شنبه/یکشنبه). تقسیم IS تا ۲۰۲۴-۰۶-۲۸ و هلداوت قفل‌شده از ۲۰۲۴-۰۷-۰۱، ریسک ۱٪ کسری، گیت پراپ ۵٪ روزانه/۱۲٪ کل، هزینه‌ها و سقف ±8R مانند قبل است.")
A("")
A(f"نتیجهٔ کلی: از {len(alli)} خانه (۴۴ تک‌تایم‌فریم + ۶۶ مولتی‌تایم‌فریم)، **{len(robust_rows)} خانه ROBUST و {len(promising_rows)} خانه PROMISING** وجود دارد؛ یعنی **هیچ خانه‌ای گیت کامل را پاس نکرد**. "
  f"{len(weak_rows)} خانه WEAK است (سود OOS مثبت و پاس پراپ ولی کمتر از ۳۰ معاملهٔ OOS). شمارش احکام: {dict(verdict_counts)}. "
  "**دنبالهٔ چهارمرحله‌ای پس از هزینه‌ها هیچ لبهٔ معتبری ندارد.**")
A("")
A(f"Stage A (تنظیمات پایه، فقط IS): جمع سود ناخالص ۴۴ خانه {f(sa_gross_sum)}٪ و جمع سود خالص {f(sa_net_sum)}٪ است؛ {sa_ge30} خانه حداقل ۳۰ معاملهٔ IS دارند و فقط {len(sa_edge)} خانه نشانهٔ ضعیف لبه دارند. پس لبه حتی پیش از هزینه‌ها هم وجود ندارد.")
A("")
A(f"آبلیشن مرحله‌به‌مرحله (۴۴ خانه، پارامترهای ثابت): فقط SWEEP با {sw.get('is_trades')} معاملهٔ IS و PF میانهٔ {f(sw.get('is_pf_median'),3)} زیان‌ده است. "
  f"افزودن BOS حدود ۷۹٪ معاملات را حذف می‌کند و PF میانه را به {f(sb.get('is_pf_median'),3)} می‌رساند ولی هنوز منفی است. "
  f"FVG تغییر کمی می‌دهد. افزودن جیب طلایی فیبوناچی حدود ۸۵٪ معاملات باقی‌مانده را حذف می‌کند و PF میانه را به {f(sfi.get('is_pf_median'),3)} می‌رساند. "
  f"هیچ مرحله‌ای جمع OOS مثبت ندارد (SWEEP {f(sw.get('oos_net_sum_pct'))}٪، BOS {f(sb.get('oos_net_sum_pct'))}٪، FVG {f(sf.get('oos_net_sum_pct'))}٪، FIB {f(sfi.get('oos_net_sum_pct'))}٪). "
  "بنابراین مشکل فقط هزینه نیست؛ خود دنباله لبه ندارد و مرحلهٔ فیبوناچی بیشترین کاهش تعداد معاملات را ایجاد می‌کند.")
A("")
A("فیلترها: هیچ‌یک از ۱۳ فیلتر تنظیمات پایه را مثبت نمی‌کند. فیلترهای سشن لندن/نیویورک تعداد معاملات را کم می‌کنند ولی سود پایدار نمی‌سازند؛ key_levels بهترین PF میانه را دارد (هنوز زیر ۰٫۶).")
A("")
if weak_rows:
    wbest = weak_rows[0]
    A(f"بهترین خانه‌ها (همه WEAK و بدون پاس گیت): {wbest['cell']} {wbest['symbol']} با IS {pct(wbest['is_net_pct'])} ({wbest['is_trades']} معامله) و OOS {pct(wbest['oos_net_pct'])} ({wbest['oos_trades']} معامله، PF {f(wbest['oos_profit_factor'])})، "
      "و چند خانهٔ WEAK دیگر در DSHUSD و DJIUSD و یک خانهٔ MTF در DAXEUR. همه به‌دلیل کمتر از ۳۰ معاملهٔ OOS یا ضعف واک‌فوروارد پاس نشده‌اند.")
A("")
A("نتیجهٔ مولتی‌تایم‌فریم: ۶۶ خانه بررسی شد؛ فقط دو خانه WEAK و هیچ خانهٔ ROBUST/PROMISING وجود ندارد. ساختار در تایم‌فریم بالاتر و ورود ری‌تست در تایم‌فریم پایین‌تر لبهٔ منفی را جبران نمی‌کند.")
A("")
A("حکم بیش‌برازش: شواهد نشان می‌دهد دنبالهٔ چهارمرحله‌ای در دادهٔ خارج از نمونه لبهٔ پایدار ندارد؛ سودهای مثبت IS در برخی خانه‌ها در هلداوت از بین می‌روند یا تعداد معاملهٔ کافی ندارند. این‌ها نامزدهای پژوهشی هستند نه سیگنال معاملاتی. برای قدم بعدی از آریان لازم است: تأیید دادهٔ ۲۴ ساعته و تقویم سشن موردنظر (چون در تسک قبلی تقویم ET استفاده شده بود)، تأیید مشخصات دقیق نمادها به‌ویژه DSHUSD و هزینه‌های واقعی بروکر، اندازهٔ سرمایه و محدودیت‌های واقعی پراپ، و تصمیم دربارهٔ این‌که آیا می‌خواهد نسخهٔ تعدیل‌شدهٔ این چهار مرحله (مثلاً بدون شرط هم‌پوشانی کامل FVG و جیب طلایی) یا تست فوروارد جداگانه ساخته شود.")

REPORT.write_text("\n".join(W) + "\n", encoding="utf-8")
print("wrote", REPORT, "lines", len(W), "chars", sum(len(x) for x in W))
for idx, r in enumerate(top5, 1):
    print("chart", CHARTS / f"top_{idx}_{r['cell'].replace(' ', '_').replace('>', 'to')}_{r['symbol']}_equity_dd.png")
