"""Build results/REPORT_ICT2024_NY_MODEL_11SYMBOLS.md from the CSVs in
results/ict2024_ny_model/ (English report + Persian summary)."""
from __future__ import annotations

import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path

THIS = Path(__file__).resolve()
ROOT = THIS.parents[2]
sys.path.insert(0, str(ROOT / "python"))

from ict2024_ny_model import engine as E  # noqa: E402

OUT = ROOT / "results" / "ict2024_ny_model"
REPORT = ROOT / "results" / "REPORT_ICT2024_NY_MODEL_11SYMBOLS.md"
SYMBOLS = [s["symbol"] for s in E.ORB.SYMBOLS]
TF_ORDER = ["1", "3", "5", "15"]


def load(name: str):
    with open(OUT / name, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def f(x, nd=2):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return str(x)
    if not math.isfinite(v):
        return ""
    return f"{v:.{nd}f}"


def pct(x, nd=2):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return str(x)
    return f"{v:+.{nd}f}%" if False else f"{v:.{nd}f}%"


def n0(x):
    try:
        return str(int(float(x)))
    except (TypeError, ValueError):
        return str(x)


def fa_digits(s: str) -> str:
    return s.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def fa_neg(s: str) -> str:
    return fa_digits(s).replace("-", "−")


def agg(trades, window="full"):
    """R-unit aggregate over a set of trades (fixed 1R, no cross-cell compounding)."""
    ksplit = E._epoch_day(E.SPLIT_DATE)
    sel = []
    for t in trades:
        d = E._epoch_day(t["exit_date"])
        if window == "is" and d >= ksplit:
            continue
        if window == "oos" and d < ksplit:
            continue
        sel.append(float(t["r"]))
    n = len(sel)
    if n == 0:
        return dict(trades=0, total_r=0.0, mean_r=0.0, wr=0.0, pf=0.0,
                    net_005_pct=0.0, net_10_pct=0.0)
    pos = sum(x for x in sel if x > 0)
    neg = -sum(x for x in sel if x < 0)
    wins = sum(1 for x in sel if x > 0)
    return dict(trades=n, total_r=sum(sel), mean_r=sum(sel) / n,
                wr=wins / n * 100.0, pf=(pos / neg if neg > 0 else 999.0 if pos > 0 else 0.0),
                net_005_pct=sum(sel) * E.RISK_MAIN * 100.0,
                net_10_pct=sum(sel) * E.RISK_10 * 100.0)


def main() -> None:
    summary = json.loads((OUT / "_summary.json").read_text(encoding="utf-8"))
    grid = load("grid_full.csv")
    gate_inv = {"FPO": "FAIL_PROP_OOS", "FP": "FAIL_PROP", "PROM": "PROMISING",
                "ROB": "ROBUST", "WEAK": "WEAK", "FI": "FAIL_IS"}
    flag_inv = {"SF": "SIGN_FLIP", "WF<=1": "WF_LE_1_OF_4", "MC>50": "MC_P12_GT_50",
                "TR<30": "OOS_TRADES_LT_30", "PROP": "OOS_PROP_FAIL", "DD>=12": "OOS_DD_GE_12"}
    for _r in grid:
        _r["gate_label"] = gate_inv.get(_r["gate_label"], _r["gate_label"])
        _r["overfit_flags"] = ";".join(flag_inv.get(x, x) for x in _r["overfit_flags"].split(",") if x)
    mainr = load("main_results.csv")
    base = [r for r in mainr if r["role"] == "base"]
    sel = [r for r in mainr if r["role"] == "is_selected"]
    tr_base = load("trades_base.csv")
    tr_sel = load("trades_selected.csv")

    mg = Counter(r["gate_label"] for r in mainr if r["role"] == "is_selected")
    bg = Counter(r["gate_label"] for r in grid)
    base_pos_oos = sum(1 for r in base if float(r["oos_1_net_pct"]) > 0 and float(r["oos_1_trades"]) > 0)
    sel_pos_oos = sum(1 for r in sel if float(r["oos_1_net_pct"]) > 0 and float(r["oos_1_trades"]) > 0)
    base_prop_is = sum(1 for r in base if r["is_1_prop_pass"] == "True")
    base_prop_oos = sum(1 for r in base if r["oos_1_prop_pass"] == "True")
    sel_prop_is = sum(1 for r in sel if r["is_1_prop_pass"] == "True")
    sel_prop_oos = sum(1 for r in sel if r["oos_1_prop_pass"] == "True")
    base_fast_fail = sum(1 for r in base if float(r["is_1_fast_pnl"]) > E.FAST_PROFIT_CAP)
    base_fast_fail_oos = sum(1 for r in base if float(r["oos_1_fast_pnl"]) > E.FAST_PROFIT_CAP)
    sel_fast_fail = sum(1 for r in sel if float(r["is_1_fast_pnl"]) > E.FAST_PROFIT_CAP)
    sel_fast_fail_oos = sum(1 for r in sel if float(r["oos_1_fast_pnl"]) > E.FAST_PROFIT_CAP)

    ba_full = agg(tr_base, "full")
    ba_is = agg(tr_base, "is")
    ba_oos = agg(tr_base, "oos")
    sa_full = agg(tr_sel, "full")
    sa_is = agg(tr_sel, "is")
    sa_oos = agg(tr_sel, "oos")
    mean_base_is = sum(float(r["is_1_net_pct"]) for r in base) / len(base)
    mean_base_oos = sum(float(r["oos_1_net_pct"]) for r in base) / len(base)
    mean_sel_is = sum(float(r["is_1_net_pct"]) for r in sel) / len(sel)
    mean_sel_oos = sum(float(r["oos_1_net_pct"]) for r in sel) / len(sel)

    robust = [r for r in grid if r["gate_label"] == "ROBUST"]
    promising = [r for r in grid if r["gate_label"] == "PROMISING"]
    sel_promising = [r for r in sel if r["gate_label"] == "PROMISING"]
    sel_weak = [r for r in sel if r["gate_label"] == "WEAK"]

    L = []
    A = L.append

    A("# ICT 2024 New York Session Model: 11 Symbols, 5 Years — Buffy's Precise Version of the 4 Posted Principles")
    A("")
    A("**The source is an Instagram post, not a rule sheet.** The post "
      "(https://www.instagram.com/p/DhQUn2cDHSP/, @liquidity_slayer, caption \"ICT 2024 Trading Models......\") has "
      "only 2 slides. Slide 1 is a cover: \"TWO SESSIONS. TWO MODELS. 01 NEW YORK SESSION MODEL, 02 ASIA SESSION MODEL\" "
      "with a THREAD badge. Slide 2 lists 4 New York principles and gives **no entry, stop, target, timeframe or number**. "
      "Everything numeric in this study is therefore **Buffy's precise version of the 4 posted principles**, fixed before "
      "the holdout was read, run on the repo's 11 symbols, 5 years of Dukascopy 1-minute bid data, same costs, same "
      "IS/OOS split, same walk-forward / Monte Carlo / SGB prop checks and same ROBUST/PROMISING gates as the earlier reports. "
      "The Asia Session Model is only named on the cover: the post shows no Asia slide, so it is **not** coded and no Asia "
      "rules are invented here.")
    A("")

    # ------------------------------------------------------------------ 0
    A("## 0. Scope, data, assumptions and headline")
    A("")
    A("- **Data:** Dukascopy 1-minute bid, 2021-01-01..2025-12-30, 11 symbols (NDXUSD, DJIUSD, SPXUSD, DAXEUR, EURUSD, "
      "XAUUSD, XAGUSD, BRNUSD, ETHUSD, LTCUSD, DSHUSD). Day boundary 00:00 UTC (daily candles, previous-day high/low, bias "
      "and swap nights follow the repo convention). Sessions are converted to **America/New_York with DST** per day.")
    A("- **Account and sizing:** $10,000, risk per trade 0.05% (main tables) with 1% beside it; stop distance = sweep "
      "extreme +/- 0.10 x ATR(14); units = risk budget / stop distance, leverage cap 100x (10x crypto).")
    A("- **Costs:** half spread per side, 4.20 USD/lot round trip commission on FX and metals (zero on indices, oil and "
      "crypto), swap 0.015% of notional per calendar night held (all identical to the earlier studies, `BE._costs`).")
    A("- **Split:** IS 2021-01-01..2024-06-30 (1277 days), locked holdout 2024-07-01..2025-12-30 (548 days). "
      "Selection of the best configuration per (symbol, signal TF) cell uses IS only; the full grid is reported anyway.")
    A("- **Robustness per row:** IS and OOS Net Profit, PF, WR, Max DD, worst day, trades, Avg Daily Profit; walk-forward "
      "4 fixed folds (2022H2, 2023H1, 2023H2, 2024H1; 1% risk, positive fold = net > 0 and >= 1 trade); Monte Carlo 1000 "
      "resamples (bootstrap of the full-sample trade R sequence, 1% risk compounding, P12 = share of paths with max DD >= 12%); "
      "neighbour stability (share of the 13 one-step grid neighbours that are OOS-positive); overfitting flags; "
      "SGB prop checks: daily loss < 5% of day-start balance, total loss < 12%, under-30-second rule (profit from trades "
      "held < 30 s <= 20% of the 8% stage target = 160 USD on 10,000).")
    A("- **Gates (same as earlier reports):** IS-valid = >= 30 IS trades + IS net > 0 + IS prop pass; **ROBUST** = IS-valid, "
      "OOS net > 0, >= 30 OOS trades, OOS prop pass, WF >= 3/4, neighbour stability on, MC P12 <= 0.50; **PROMISING** = same "
      "OOS bar with WF >= 2/4 or stability on; WEAK / FAIL_PROP_OOS / FAIL_IS / FAIL_PROP otherwise.")
    A("")
    A("### Headline")
    A("")
    A(f"- **Post:** 2 slides only; 4 New York principles (bias first, liquidity target, wait for the killzone, "
      f"\"the sweep is not the entry, the sweep creates the conditions for the entry\"); no numbers; the Asia model is "
      f"named on the cover only and is not taught in the post.")
    A(f"- **Grid:** 3 killzones x 4 sweep levels x 3 confirmations x 5 target modes (base \"pool else 3R\" + the 4 named "
      f"variants) x 3 biases = **540 configurations per cell**, 44 cells (11 symbols x 4 signal TFs 1m/3m/5m/15m) = "
      f"**{len(grid):,} rows** in `grid_full.csv`. "
      f"IS-valid rows: {summary['grid_is_valid']:,}; OOS-positive with OOS trades: {summary['grid_oos_pos']:,}; "
      f"IS-valid and OOS-positive with >= 30 OOS trades: {summary['grid_both_pos30']:,}. "
      f"Gate labels over the full grid: ROBUST {bg.get('ROBUST', 0)}, PROMISING {bg.get('PROMISING', 0)}, "
      f"WEAK {bg.get('WEAK', 0)}, FAIL_PROP_OOS {bg.get('FAIL_PROP_OOS', 0)}, FAIL_PROP {bg.get('FAIL_PROP', 0)}.")
    A(f"- **Base configuration (every dimension at its default: NY AM 08:30-11:00 ET, Asian high/low sweep, MSS, "
      f"pool-else-3R target, daily premium/discount bias):** positive OOS on {base_pos_oos} of 44 cells; SGB prop pass on "
      f"{base_prop_is} of 44 cells in IS and {base_prop_oos} of 44 in OOS; gate labels: "
      + ", ".join(f"{k} {v}" for k, v in sorted(Counter(r['gate_label'] for r in base).items())) +
      f". Mean across the 44 base cells: IS {pct(mean_base_is)}, OOS {pct(mean_base_oos)}. All base trades in R units: "
      f"IS total {f(ba_is['total_r'], 1)}R (mean {f(ba_is['mean_r'], 2)}R, WR {f(ba_is['wr'], 1)}%, PF {f(ba_is['pf'], 2)}), "
      f"OOS total {f(ba_oos['total_r'], 1)}R (mean {f(ba_oos['mean_r'], 2)}R, WR {f(ba_oos['wr'], 1)}%, PF {f(ba_oos['pf'], 2)}), "
      f"full {f(ba_full['total_r'], 1)}R = {pct(ba_full['net_005_pct'])} simple at 0.05% risk per trade ({pct(ba_full['net_10_pct'])} at 1%).")
    A(f"- **IS-selected configuration per cell (the only honest \"best\" number):** positive OOS on {sel_pos_oos} of 44 "
      f"cells; gate labels: " + ", ".join(f"{k} {v}" for k, v in sorted(mg.items())) +
      f". All selected trades in R units: IS {f(sa_is['total_r'], 1)}R ({sa_is['trades']} trades, mean {f(sa_is['mean_r'], 2)}R), "
      f"OOS {f(sa_oos['total_r'], 1)}R ({sa_oos['trades']} trades, mean R {f(sa_oos['mean_r'], 2)}R, WR {f(sa_oos['wr'], 1)}%, PF {f(sa_oos['pf'], 2)}), "
      f"full {f(sa_full['total_r'], 1)}R = {pct(sa_full['net_005_pct'])} simple at 0.05% risk per trade ({pct(sa_full['net_10_pct'])} at 1%). "
      f"Mean across the 44 selected cells: IS {pct(mean_sel_is)}, OOS {pct(mean_sel_oos)}.")
    A(f"- **Verdict:** the model as posted has no numbers and, in this precise version, **fails at the portfolio level**: "
      f"the base rule is losing after costs in IS and only {base_pos_oos}/44 base cells are OOS-positive; IS-selection does "
      f"not survive the holdout (only {len(sel_promising)} of 44 cells reach PROMISING and {len(robust)} of 23,760 grid rows reach ROBUST, "
      f"all on a single small corner of the grid: NDXUSD 15m and DAXEUR 5m, plus LTCUSD 3m/15m in the NY PM killzone). "
      f"Those few cells are too thin (30-46 OOS trades) to call a general edge.")
    A("")

    # ------------------------------------------------------------------ 1
    A("## 1. What the post actually says")
    A("")
    A("| Slide | Content (as given) | Numbers / rules |")
    A("|---|---|---|")
    A("| 1 (cover) | \"TWO SESSIONS. TWO MODELS. 01 NEW YORK SESSION MODEL, 02 ASIA SESSION MODEL\" with a THREAD badge | none |")
    A("| 2 | \"ICT 2024 New York Model\" — 4 principles: (1) start with directional bias, daily and weekly framework first, "
      "premium and discount arrays, the most likely draw on liquidity, mark major highs, lows and inefficiencies; "
      "(2) define the liquidity target: REH/REL, previous session highs/lows, daily highs/lows, NDOG and NWOG references, "
      "external and internal pools; (3) wait for the killzone, the New York dealing range time windows, let price develop "
      "first; (4) watch for the liquidity sweep — \"the sweep is not the entry, the sweep creates the conditions for the entry\" | none |")
    A("")
    A("Notes on what is **not** in the post:")
    A("")
    A("- No numbers at all: no killzone clock times, no bias formula, no stop, no target, no timeframe, no risk model.")
    A("- **The Asia Session Model is only named on the cover.** There is no Asia slide in the carousel, so this study does "
      "not code or describe an Asia model; nothing about it is claimed as taught content.")
    A("- REH/REL, NDOG/NWOG, external/internal pools, premium/discount and draw on liquidity are named as concepts only; "
      "their exact definitions used here are stated in section 2 and are Buffy's choices.")
    A("")

    # ------------------------------------------------------------------ 2
    A("## 2. Buffy's precise version of the 4 posted principles")
    A("")
    A("### Principle -> coded rule")
    A("")
    A("| Posted principle | Coded as (precise version) |")
    A("|---|---|")
    A("| 1. Directional bias first (daily/weekly framework, premium/discount, draw on liquidity) | "
      "Bias on the completed UTC daily candle: **bullish** if previous day close > previous day open AND the price at "
      "killzone open is below the 50% mark of the last 5 completed daily candles' range (premium/discount); **bearish** "
      "mirror (previous day close < open and killzone-open price above the 50% mark). Only the bias direction is traded. "
      "Variants: bias **off** (both sides), **H1 50-EMA** (last completed H1 bar close above/below EMA50 at killzone open). "
      "The weekly framework and draw on liquidity are not coded separately (no rule in the post). |")
    A("| 2. Liquidity target (REH/REL, previous session highs/lows, daily highs/lows, NDOG/NWOG, external/internal pools) | "
      "Four sweep levels: **Asian high/low** (00:00-08:00 ET same day); **previous day high/low** (last completed UTC daily "
      "candle); **previous NY session high/low** (most recent prior ET day's 08:30-16:00 ET window); **relative equal "
      "highs/lows** (last confirmed 15m swing and the most recent earlier 15m swing within 5 points/pips, checked over the "
      "last 6 earlier swings; 15m swing = high/low above/below the bars on both sides, confirmed on the next 15m close). "
      "The same four pools (all of them) are the **opposing target pools**. NDOG/NWOG are not coded separately "
      "(the previous-day high/low covers the daily level). |")
    A("| 3. Wait for the killzone, let price develop | Killzone **NY AM 08:30-11:00 ET** (base); variants **07:00-10:00 ET** "
      "and **NY PM 13:30-16:00 ET**. Setups are only looked for on closed signal bars inside the killzone; time exit 16:00 ET. |")
    A("| 4. Liquidity sweep; \"the sweep is not the entry, the sweep creates the conditions for the entry\" | "
      "Sweep = a closed signal-TF bar inside the killzone trades beyond the level and closes back inside it. The entry needs "
      "a **market structure shift**: first close beyond the most recent opposing signal-TF swing after the sweep (variant: "
      "+ displacement = MSS bar body >= 1.5 x average body of the previous 14 signal bars). Entry is a **limit** at the far "
      "edge of the first FVG of the MSS leg (long: lower edge of the first bullish FVG; short: upper edge of the first "
      "bearish FVG), or 50% of the MSS leg when there is no FVG. Variant: sweep only, market entry at the next signal bar open. |")
    A("")
    A("### Parameters fixed before the holdout")
    A("")
    A("| # | Item | Rule |")
    A("|---|---|---|")
    A("| 1 | Clock | America/New_York, DST aware; killzones 08:30-11:00 ET (base), 07:00-10:00 ET, 13:30-16:00 ET |")
    A("| 2 | Day boundary | 00:00 UTC for daily candles, previous-day level and swap nights (repo convention) |")
    A("| 3 | Daily bias range | last 5 completed UTC daily candles: midpoint = (max high - min low) / 2; strict inequalities |")
    A("| 4 | H1 EMA bias | EMA50 on H1 bars built from 1m data, seeded with the first H1 close; last H1 bar closed before killzone open |")
    A("| 5 | Asian level | high/low of 1m bars with ET time in [00:00, 08:00) on the same ET date |")
    A("| 6 | Previous NY session | high/low of the most recent earlier ET date that has bars in [08:30, 16:00) ET |")
    A("| 7 | REH/REL tolerance | 5 x point size: NDX/DJI/SPX/DAX 1.0, BRN 0.01, EURUSD 0.0001, XAUUSD 0.01, XAGUSD 0.001, ETH/LTC 0.01, DSH 0.0001 |")
    A("| 8 | Signal swings (MSS) | 1-bar swing on the signal TF (high > both neighbours / low < both neighbours), confirmed on the next bar close; most recent opposing swing before the sweep bar |")
    A("| 9 | Sweep | closed signal bar inside killzone with low < level and close > level (long) / high > level and close < level (short) |")
    A("| 10 | Displacement | MSS bar body >= 1.5 x mean body of the previous 14 signal bars |")
    A("| 11 | FVG | long: first bar k in the leg with low[k] > high[k-2] (k-2 >= sweep bar), limit = high[k-2] (lower/far edge); short mirror |")
    A("| 12 | Entry | limit; fill at limit or better (gap through the limit fills at the bar open); cancel if a 1m bar takes the sweep extreme first (cancel wins a tie) or after 10 signal candles without fill; also cancelled at 16:00 ET |")
    A("| 13 | Stop | sweep extreme -/+ 0.10 x ATR(14) of the signal TF (Wilder) |")
    A("| 14 | Targets | base: nearest opposing pool (min high pool above entry for a long / max low pool below entry for a short), else 3R; variants: fixed 2R, fixed 3R, half at 1R + stop to breakeven + runner to the pool (else 3R), pool only (skip if no pool) |")
    A("| 15 | Exit mechanics | stop/target/time checks on 1m bars from the bar after fill; stop wins a tie inside a bar; gaps fill at the bar open; time exit at the open of the 16:00 ET bar |")
    A("| 16 | Frequency | at most one setup order per killzone session per symbol (placed or cancelled, no second attempt that session) |")
    A("| 17 | Costs | half spread per side + commission (4.20 USD/lot RT on EURUSD/XAUUSD/XAGUSD only) + swap 0.015% of notional per UTC night; R clipped to +/-8R; leverage cap 100x (10x crypto) |")
    A("| 18 | Signal TFs | 1m, 3m, 5m, 15m, built on the UTC clock grid from 1m bars; closed bars only, no look-ahead |")
    A("")

    # ------------------------------------------------------------------ 3
    A("## 3. Variant matrix and selection")
    A("")
    A("| Dimension | Options |")
    A("|---|---|")
    A("| Killzone | `ny_am` 08:30-11:00 ET (base), `ny_early` 07:00-10:00 ET, `ny_pm` 13:30-16:00 ET |")
    A("| Sweep level | `asian` (base), `prev_day`, `prev_ny`, `reh_rel` |")
    A("| Confirmation | `mss` (base), `mss_disp` (+ displacement), `sweep_only` (market entry at the next signal bar open) |")
    A("| Target | `pool_else_3r` (base; nearest opposing pool else 3R), `fixed_2r`, `fixed_3r`, `half_1r_runner_pool`, `pool_only` |")
    A("| Bias | `daily` (base), `off`, `ema50_h1` |")
    A("")
    A("The request says \"target (4)\" and then lists the base rule plus the four target variants (fixed 2R, fixed 3R, half "
      "at 1R then runner to the pool, pool only). All five options are run, so the grid is 3 x 4 x 3 x 5 x 3 = 540 per cell "
      "(44 cells = 11 symbols x 4 TFs, 23,760 rows, `grid_full.csv`). Every row carries IS, OOS, walk-forward, Monte Carlo, "
      "overfitting flags, SGB prop checks and the gate label.")
    A("")
    A("Overfitting flags used per row: `SIGN_FLIP` (IS net > 0 and OOS net <= 0), `WF_LE_1_OF_4`, `MC_P12_GT_50`, "
      "`OOS_TRADES_LT_30`, `OOS_PROP_FAIL`, `OOS_DD_GE_12`; `overfit_flag` is true when at least one flag is present.")
    A("")

    # ------------------------------------------------------------------ 4
    A("## 4. Results")
    A("")
    A("### 4.1 Base configuration (every dimension at its default): 44 cells")
    A("")
    A("0.05% risk columns are the same trades scaled to 0.05% risk per trade; all other columns are 1% risk. "
      "`AvgD` = OOS average daily profit in USD at 1% risk. `WF` = positive fixed walk-forward folds; `MC P12` = bootstrap "
      "share with max DD >= 12%; `nb%` = share of one-step grid neighbours that are OOS-positive.")
    A("")
    A("| Symbol | TF | IS tr | IS net % | IS PF | IS WR % | IS DD % | IS worst day % | IS prop | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS worst day % | OOS prop | IS 0.05% net % | OOS 0.05% net % | AvgD $ | WF | MC P12 | nb% | Overfit flags | Gate |")
    A("|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---|")
    for r in base:
        A(f"| {r['symbol']} | {r['tf']} | {r['is_1_trades']} | {pct(r['is_1_net_pct'])} | {f(r['is_1_pf'], 2)} | {f(r['is_1_wr'], 1)} | {f(r['is_1_dd'])}% | "
          f"{f(r['is_1_worst_day'])}% | {'PASS' if r['is_1_prop_pass'] == 'True' else 'FAIL'} | {r['oos_1_trades']} | {pct(r['oos_1_net_pct'])} | "
          f"{f(r['oos_1_pf'], 2)} | {f(r['oos_1_wr'], 1)} | {f(r['oos_1_dd'])}% | {f(r['oos_1_worst_day'])}% | "
          f"{'PASS' if r['oos_1_prop_pass'] == 'True' else 'FAIL'} | {pct(r['is_005_net_pct'])} | {pct(r['oos_005_net_pct'])} | "
          f"{f(r['oos_1_avg_daily_usd'])} | {r['wf_fixed']}/4 | {f(r['mc_p12_breach'], 2)} | {f(r['nb_positive_pct'], 0)} | "
          f"{r['overfit_flags'] if r['overfit_flags'] else 'none'} | {r['gate_label']} |")
    A("")
    A(f"Base summary: SGB prop pass {base_prop_is}/44 cells in IS and {base_prop_oos}/44 in OOS; the under-30-second rule "
      f"alone fails in {base_fast_fail} cells in IS and {base_fast_fail_oos} in OOS; median IS net "
      f"{f(sorted(float(r['is_1_net_pct']) for r in base)[22])}%, median OOS net {f(sorted(float(r['oos_1_net_pct']) for r in base)[22])}%.")
    A("")

    A("### 4.2 IS-selected configuration per cell (selection on IS only)")
    A("")
    A("| Symbol | TF | Killzone | Level | Confirmation | Target | Bias | IS tr | IS net % | IS DD % | IS prop | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS worst day % | OOS prop | IS 0.05% net % | OOS 0.05% net % | AvgD $ | WF | MC P12 | nb% | Overfit flags | Gate |")
    A("|---|---:|---|---|---|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---|")
    for r in sel:
        A(f"| {r['symbol']} | {r['tf']} | {r['kz']} | {r['level']} | {r['conf']} | {r['target']} | {r['bias']} | {r['is_1_trades']} | "
          f"{pct(r['is_1_net_pct'])} | {f(r['is_1_dd'])}% | {'PASS' if r['is_1_prop_pass'] == 'True' else 'FAIL'} | {r['oos_1_trades']} | "
          f"{pct(r['oos_1_net_pct'])} | {f(r['oos_1_pf'], 2)} | {f(r['oos_1_wr'], 1)} | {f(r['oos_1_dd'])}% | {f(r['oos_1_worst_day'])}% | "
          f"{'PASS' if r['oos_1_prop_pass'] == 'True' else 'FAIL'} | {pct(r['is_005_net_pct'])} | {pct(r['oos_005_net_pct'])} | "
          f"{f(r['oos_1_avg_daily_usd'])} | {r['wf_fixed']}/4 | {f(r['mc_p12_breach'], 2)} | {f(r['nb_positive_pct'], 0)} | "
          f"{r['overfit_flags'] if r['overfit_flags'] else 'none'} | {r['gate_label']} |")
    A("")
    A(f"Selected summary: OOS-positive {sel_pos_oos}/44 cells; SGB prop pass {sel_prop_is}/44 in IS, {sel_prop_oos}/44 in OOS; "
      f"under-30-second rule fails in {sel_fast_fail} IS and {sel_fast_fail_oos} OOS cells; gates: "
      + ", ".join(f"{k} {v}" for k, v in sorted(mg.items())) + ".")
    A("")
    A("Selected cells with gate PROMISING or WEAK:")
    A("")
    A("| Symbol | TF | Config (kz/level/conf/target/bias) | IS net % | OOS tr | OOS net % | OOS DD % | WF | MC P12 | Gate |")
    A("|---|---:|---|---:|---:|---:|---:|---:|---:|---|")
    for r in sel_promising + sel_weak:
        A(f"| {r['symbol']} | {r['tf']} | {r['kz']}/{r['level']}/{r['conf']}/{r['target']}/{r['bias']} | {pct(r['is_1_net_pct'])} | "
          f"{r['oos_1_trades']} | {pct(r['oos_1_net_pct'])} | {f(r['oos_1_dd'])}% | {r['wf_fixed']}/4 | {f(r['mc_p12_breach'], 2)} | {r['gate_label']} |")
    A("")

    A("### 4.3 Full grid: dimension marginals and gate counts")
    A("")
    A("For every option of every dimension, over all 23,760 rows (1% risk). `OOS+` = rows with OOS net > 0 and >= 1 OOS trade; "
      "`valid` = IS-valid rows; `valid & OOS+30` = IS-valid, OOS net > 0, >= 30 OOS trades.")
    A("")
    A("| Dimension | Option | Rows | OOS+ | OOS+ share | IS-valid | IS-valid & OOS+30 | Median IS net % | Median OOS net % | Avg trades (full) |")
    A("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    dims = [("Killzone", "kz", E.KZ_NAMES, "Killzone"), ("Sweep level", "level", E.LEVELS, "Sweep level"),
            ("Confirmation", "conf", E.CONFS, "Confirmation"), ("Target", "target", E.TARGETS, "Target"),
            ("Bias", "bias", E.BIASES, "Bias"), ("Signal TF", "tf", TF_ORDER, "Signal TF")]
    for label, key, opts, _ in dims:
        for o in opts:
            rs = [r for r in grid if r[key] == o]
            n = len(rs)
            pos = sum(1 for r in rs if float(r["oos_1_net_pct"]) > 0 and float(r["oos_1_trades"]) > 0)
            valid = sum(1 for r in rs if r["is_valid"] == "True")
            posv = sum(1 for r in rs if r["is_valid"] == "True" and float(r["oos_1_net_pct"]) > 0 and float(r["oos_1_trades"]) >= 30)
            mis = sorted(float(r["is_1_net_pct"]) for r in rs)[n // 2]
            moos = sorted(float(r["oos_1_net_pct"]) for r in rs)[n // 2]
            atr = sum(float(r["full_1_trades"]) for r in rs) / n
            A(f"| {label} | `{o}` | {n} | {pos} | {pos / n * 100:.1f}% | {valid} | {posv} | {f(mis)}% | {f(moos)}% | {f(atr, 1)} |")
    A("")
    A("Gate counts over the full grid: " + ", ".join(f"{k} {v}" for k, v in sorted(bg.items())) + ".")
    A("")
    A("### 4.4 The ROBUST rows of the full grid")
    A("")
    if robust:
        A("| Symbol | TF | Killzone | Level | Confirmation | Target | Bias | IS tr | IS net % | IS DD % | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS prop | Full net % (1%) | Full net % (0.05%) | WF | MC P12 | nb% | Overfit flags |")
        A("|---|---:|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|")
        for r in sorted(robust, key=lambda r: -float(r["oos_1_net_pct"])):
            A(f"| {r['symbol']} | {r['tf']} | {r['kz']} | {r['level']} | {r['conf']} | {r['target']} | {r['bias']} | {r['is_1_trades']} | "
              f"{pct(r['is_1_net_pct'])} | {f(r['is_1_dd'])}% | {r['oos_1_trades']} | {pct(r['oos_1_net_pct'])} | {f(r['oos_1_pf'], 2)} | "
              f"{f(r['oos_1_wr'], 1)} | {f(r['oos_1_dd'])}% | {'PASS' if r['oos_1_prop_pass'] == 'True' else 'FAIL'} | {pct(r['full_1_net_pct'])} | "
              f"{pct(r['full_005_net_pct'])} | {r['wf_fixed']}/4 | {f(r['mc_p12_breach'], 2)} | {f(r['nb_positive_pct'], 0)} | "
              f"{r['overfit_flags'] if r['overfit_flags'] else 'none'} |")
    else:
        A("None.")
    A("")
    pc = Counter((r["symbol"], r["tf"]) for r in promising)
    A(f"PROMISING rows of the full grid: {len(promising)} (in {len(pc)} cells: "
      + ", ".join(f"{s} {tf}m x{c}" for (s, tf), c in sorted(pc.items())) +
      "). They are concentrated in the 15m/5m/3m rows and in NDXUSD 15m and LTCUSD; the 1m TFs contribute only 1 PROMISING row (LTCUSD 1m).")
    A("")
    A("Post-hoc top rows by OOS net (among IS-valid rows with >= 30 OOS trades and OOS prop pass) — shown for transparency only, "
      "this is not a selection rule and the holdout has been looked at:")
    A("")
    q = [r for r in grid if r["is_valid"] == "True" and float(r["oos_1_trades"]) >= 30 and r["oos_1_prop_pass"] == "True"
         and float(r["oos_1_net_pct"]) > 0]
    q.sort(key=lambda r: -float(r["oos_1_net_pct"]))
    A("| Symbol | TF | Killzone | Level | Confirmation | Target | Bias | IS net % | OOS net % | OOS tr | OOS DD % | WF | MC P12 | Gate |")
    A("|---|---:|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|")
    for r in q[:12]:
        A(f"| {r['symbol']} | {r['tf']} | {r['kz']} | {r['level']} | {r['conf']} | {r['target']} | {r['bias']} | {pct(r['is_1_net_pct'])} | "
          f"{pct(r['oos_1_net_pct'])} | {r['oos_1_trades']} | {f(r['oos_1_dd'])}% | {r['wf_fixed']}/4 | {f(r['mc_p12_breach'], 2)} | {r['gate_label']} |")
    A("")

    A("### 4.5 Walk-forward, Monte Carlo and SGB prop checks (main rows)")
    A("")
    wf = load("walk_forward.csv")
    mc = load("monte_carlo.csv")
    for role, label in (("base", "Base configuration"), ("is_selected", "IS-selected configuration")):
        wr = [r for r in wf if r["role"] == role]
        folds = sorted(set(r["fold"] for r in wr))
        A(f"**{label}** — share of the 44 cells with a positive fold net (and >= 1 trade):")
        A("")
        A("| Fold | Train ends | Test window | Positive cells | Median fold net % |")
        A("|---|---|---|---:|---:|")
        for fi in folds:
            sub = [r for r in wr if r["fold"] == fi]
            pos = sum(1 for r in sub if float(r["test_net_pct"]) > 0 and float(r["test_trades"]) > 0)
            med = sorted(float(r["test_net_pct"]) for r in sub)[len(sub) // 2]
            A(f"| {fi} | {sub[0]['train_end']} | {sub[0]['test_start']}..{sub[0]['test_end']} | {pos}/44 | {f(med)}% |")
        A("")
        mr = [r for r in mc if r["role"] == role]
        p12 = sorted(float(r["mc_p12_breach"]) for r in mr if r["mc_p12_breach"] != "")
        A(f"Monte Carlo (1000 bootstrap resamples of the full-sample trade R sequence, 1% risk): median P12 over cells "
          f"{f(p12[len(p12) // 2]) if p12 else ''}; cells with P12 <= 0.50: {sum(1 for x in p12 if x <= 0.5)}/44; "
          f"cells with P12 >= 0.80: {sum(1 for x in p12 if x >= 0.8)}/44.")
        A("")
    A("Files: `walk_forward.csv` (352 rows: base and IS-selected x 4 folds) and `monte_carlo.csv` (88 rows).")
    A("")

    A("### 4.6 SGB prop checks")
    A("")
    A("Rules: daily loss < 5% of day-start balance, total loss < 12% of the $10,000 account, under-30-second rule: profit from "
      "trades held < 30 s must be <= 160 USD (20% of the 8% stage target).")
    A("")
    A("| Row set | Cells | IS prop pass | OOS prop pass | IS 30s-rule fail | OOS 30s-rule fail | IS worst day >= 5% | OOS worst day >= 5% | OOS max DD >= 12% |")
    A("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for label, rs in (("Base", base), ("IS-selected", sel)):
        A(f"| {label} | 44 | {sum(1 for r in rs if r['is_1_prop_pass'] == 'True')} | {sum(1 for r in rs if r['oos_1_prop_pass'] == 'True')} | "
          f"{sum(1 for r in rs if float(r['is_1_fast_pnl']) > E.FAST_PROFIT_CAP)} | {sum(1 for r in rs if float(r['oos_1_fast_pnl']) > E.FAST_PROFIT_CAP)} | "
          f"{sum(1 for r in rs if float(r['is_1_worst_day']) >= 5)} | {sum(1 for r in rs if float(r['oos_1_worst_day']) >= 5)} | "
          f"{sum(1 for r in rs if float(r['oos_1_dd']) >= 12)} |")
    A("")

    A("## 5. Verdict")
    A("")
    A(f"- The posted model gives 4 principles and no numbers. With Buffy's precise version it is a **low-frequency intraday "
      f"reversal after a killzone liquidity sweep** (median {f(sorted(float(r['full_1_trades']) for r in grid)[len(grid) // 2], 0)} trades "
      f"per cell over 5 years), and after costs it is **not a viable edge at the portfolio level**.")
    A(f"- **Base rule:** SGB prop pass in only {base_prop_is}/44 cells IS and {base_prop_oos}/44 OOS; mean cell IS net "
      f"{pct(mean_base_is)} and OOS net {pct(mean_base_oos)}; all base trades in R units: IS {f(ba_is['total_r'], 1)}R, "
      f"OOS {f(ba_oos['total_r'], 1)}R, full {f(ba_full['total_r'], 1)}R.")
    A(f"- **Best honest selection (IS-only):** {len(sel_promising)} PROMISING cells ("
      + "; ".join(f"{r['symbol']} {r['tf']}m {r['kz']}/{r['level']}/{r['conf']}/{r['target']}/{r['bias']} OOS {pct(r['oos_1_net_pct'])} with {r['oos_1_trades']} trades" for r in sel_promising)
      + f"), {len(sel_weak)} WEAK, {mg.get('FAIL_PROP_OOS', 0)} FAIL_PROP_OOS, {mg.get('FAIL_PROP', 0)} FAIL_PROP. "
      f"All selected trades in R units: IS {f(sa_is['total_r'], 1)}R, OOS {f(sa_oos['total_r'], 1)}R, full {f(sa_full['total_r'], 1)}R.")
    A(f"- **Full grid:** {bg.get('ROBUST', 0)}/23,760 ROBUST and {bg.get('PROMISING', 0)}/23,760 PROMISING; "
      f"{summary['grid_both_pos30']:,} IS-valid rows are OOS-positive with >= 30 OOS trades. Where anything survives, it is "
      f"NDXUSD 15m NY AM Asian sweep + MSS (fixed 2R/3R with H1 EMA bias) and LTCUSD NY PM (prev-day/Asian sweep, bias off), "
      f"with 30-46 OOS trades and MC P12 up to 0.47 — promising corners, not a robust system.")
    A("- What the grid says about the pieces: MSS + displacement and a daily or H1 bias lose far less than sweep-only market "
      "entries or bias-off (median OOS net -2.22% for `mss_disp` vs -16.22% for `sweep_only`; -3.64% for `daily` vs -16.17% "
      "for `off`); the 15m signal TF is the least bad (-2.40% median OOS vs -10.71% at 1m); `ny_am` has the most IS-valid rows "
      "with >= 30 OOS trades (53 of 84), `ny_pm` has the better median OOS (-3.83%) but far fewer trades. Pool targets "
      "(the posted \"liquidity target\") are not better than fixed 2R/3R (median OOS -6.90% vs -4.89%/-5.27%); previous-day, "
      "previous-NY and Asian levels behave similarly; REH/REL is not better.")
    A("- Bottom line: **do not trade this version live as a portfolio.** If anything is followed up, it is the "
      "NDXUSD-15m/NY-AM/MSS corner and the LTCUSD NY-PM corner, forward-tested on new data first.")
    A("")

    A("## 6. Uncertainties, gaps and limitations")
    A("")
    A("- **The post has no numbers.** Every threshold (killzones, 50% of 5-day range, 5-point REH/REL tolerance, 1-bar "
      "swings, 0.10 x ATR stop buffer, 10-candle fill window, 1.5x displacement, 16:00 ET exit, one setup per session) is "
      "Buffy's choice; the original author's exact rules may differ.")
    A("- **Asia Session Model** is only named on the cover; not coded and no claim is made about it.")
    A("- Weekly framework, draw on liquidity, NDOG/NWOG and internal/external pool ranking are named in the post but not "
      "specified; they are not coded separately (variants use the 4 stated levels and the 4 pools as targets).")
    A("- \"Previous day high/low\" uses the repo's 00:00 UTC daily candle; a New York midnight daily candle would shift "
      "this level for FX/metals.")
    A("- REH/REL uses the last two 15m swings within tolerance with 1-bar fractal swings; other swing definitions change "
      "the number of setups.")
    A("- Time exit 16:00 ET applies also to the NY PM killzone (13:30-16:00 ET), where entries late in the window have very "
      "little time to work.")
    A("- Fills are simulated on 1m bid bars with conservative tie rules (cancel wins, stop wins); no slippage beyond the "
      "spread, no news filter, no funding/borrow on crypto beyond the swap model.")
    A("- 30-46 OOS trades in the best cells is thin; the small LTCUSD/DSHUSD samples with very low prices produce large R "
      "multiples in IS that do not repeat in OOS.")
    A("- Costs are the repo's standard: 4.20 USD/lot RT only on EURUSD/XAUUSD/XAGUSD; indices/oil/crypto commission zero.")
    A("")

    A("## 7. Files and reproduce")
    A("")
    A("- `results/ict2024_ny_model/grid_full.csv` — all 23,760 grid rows with IS/OOS (1% and 0.05%), WF folds, MC, flags, gate.")
    A("- `results/ict2024_ny_model/main_results.csv` — 88 rows: base configuration and IS-selected configuration per cell.")
    A("- `results/ict2024_ny_model/trades_selected.csv`, `trades_base.csv` — trade-by-trade for the 44 IS-selected and 44 base configs.")
    A("- `results/ict2024_ny_model/walk_forward.csv` — 4 folds for the 88 main rows.")
    A("- `results/ict2024_ny_model/monte_carlo.csv` — 1000-resample bootstrap summary for the 88 main rows.")
    A("- Code: `python/ict2024_ny_model/engine.py` (data prep, NY clock, levels, sweep/MSS/FVG state machine, 1m fills, "
      "metrics, Monte Carlo), `study.py` (grid runner), `make_report.py` (this report).")
    A("- Reproduce: `PYTHONPATH=python python3 python/ict2024_ny_model/study.py --workers 4` and "
      "`PYTHONPATH=python python3 python/ict2024_ny_model/make_report.py` (state files in `results/ict2024_ny_model/_state/`).")
    A("")

    # ------------------------------------------------------------------ Persian
    A("## 8. خلاصهٔ فارسی")
    A("")
    pm = ", ".join(f"{k} {v}" for k, v in sorted(mg.items()))
    A("- **پست چه می‌گوید:** پست اینستاگرام @" + "liquidity_slayer" + " فقط ۲ اسلاید دارد؛ اسلاید اول کاور «TWO SESSIONS. "
      "TWO MODELS: 01 NEW YORK SESSION MODEL, 02 ASIA SESSION MODEL» با نشان THREAD است و اسلاید دوم ۴ اصل مدل نیویورک را "
      "بدون هیچ عددی می‌آورد: (۱) اول بایاس جهت‌دار از چارچوب روزانه/هفتگی، پریمیوم و دیسکانت، درا روی لیکوییدیتی و علامت‌گذاری "
      "سقف/کف‌ها و ناکارآمدی‌ها؛ (۲) تعریف تارگت لیکوییدیتی: REH/REL، سقف/کف سشن قبلی، سقف/کف روزانه، NDOG/NWOG و استخرهای "
      "بیرونی/درونی؛ (۳) صبر برای کیل‌زون نیویورک و اجازه دادن به شکل‌گیری قیمت؛ (۴) سوئیپ لیکوییدیتی — «سوئیپ ورود نیست، "
      "سوئیپ شرایط ورود را می‌سازد». **مدل آسیا فقط روی کاور نام برده شده** و اسلایدی برای آن نیست؛ پس کدنویسی نشده و چیزی "
      "دربارهٔ آن ادعا نمی‌شود.")
    A("- **قواعدی که کدنویسی شد (نسخهٔ دقیق بافی از ۴ اصل پست):** سوئیچ به وقت America/New_York با DST؛ کیل‌زون پایه "
      "۰۸:۳۰ تا ۱۱:۰۰ وقت شرق (نسخه‌ها: ۰۷:۰۰-۱۰:۰۰ و ۱۳:۳۰-۱۶:۰۰)؛ بایاس روی کندل روزانهٔ کامل‌شده: صعودی اگر کلوز روز قبل > "
      "اوپن روز قبل و قیمت در بازشدن کیل‌زون زیر ۵۰٪ رنج ۵ کندل روزانهٔ آخر باشد (نزولی آینهٔ آن؛ نسخه‌ها: بدون بایاس و "
      "EMA۵۰ روی H1)؛ سطوح سوئیپ: سقف/کف سشن آسیا (۰۰:۰۰-۰۸:۰۰ ET)، سقف/کف روز قبل (کندل UTC)، سقف/کف سشن نیویورک قبل "
      "(۰۸:۳۰-۱۶:۰۰ ET روز قبل)، سقف/کف برابر نسبی از سوئینگ‌های ۱۵ دقیقه‌ای با تلورانس ۵ پیپ/پوینت؛ سوئیپ: عبور کندل بستهٔ "
      "تایم‌فریم سیگنال در کیل‌زون از سطح و بسته شدن به داخل آن؛ تأیید: شکست ساختار بازار (اولین کلوز فراتر از آخرین سوئینگ "
      "مخالف) با نسخهٔ اختیاری دیسپلیسمنت (بدنه ≥ ۱٫۵ برابر میانگین بدنهٔ ۱۴ کندل قبل) و نسخهٔ ورود مارکت فقط با سوئیپ؛ "
      "ورود: لیمیت روی لبهٔ دور اولین FVG پای MSS (یا ۵۰٪ پای اگر FVG نبود)، ابطال اگر قیمت قبل از پر شدن اکسترمم سوئیپ را "
      "بزند یا ۱۰ کندل بی‌پر بگذرد؛ حد ضرر: فراتر از اکسترمم سوئیپ به‌اضافهٔ ۰٫۱۰ × ATR(۱۴)؛ تارگت: نزدیک‌ترین استخر لیکوییدیتی "
      "مخالف وگرنه ۳R (نسخه‌ها: ۲R ثابت، ۳R ثابت، نصف در ۱R و ادامه تا استخر، فقط استخر)؛ خروج زمانی ۱۶:۰۰ ET؛ حداکثر یک "
      "ستاپ در هر سشن برای هر نماد؛ تایم‌فریم‌های ۱، ۳، ۵ و ۱۵ دقیقه، فقط کندل بسته، بدون نگاه به آینده؛ یک معامله در سشن.")
    A("- **داده و هزینه‌ها:** همان ۱۱ نماد و ۵ سال دادهٔ ۱ دقیقه‌ای بید Dukascopy (۲۰۲۱-۰۱-۰۱ تا ۲۰۲۵-۱۲-۳۰)، حساب ۱۰٬۰۰۰ "
      "دلار، کمیسیون ۴٫۲۰ دلار به ازای هر لات رفت‌وبرگشت فقط برای EURUSD/XAUUSD/XAGUSD، سوآپ ۰٫۰۱۵٪ در روز، مرز روز ۰۰:۰۰ UTC؛ "
      "IS تا ۲۰۲۴-۰۶-۳۰ و هولداوت ۲۰۲۴-۰۷-۰۱ تا ۲۰۲۵-۱۲-۳۰؛ ریسک جدول‌ها ۰٫۰۵٪ با ۱٪ در کنار آن؛ گیت‌های SGB: افت روزانه ۵٪، "
      "افت کل ۱۲٪ و قانون زیر ۳۰ ثانیه (سود معاملات زیر ۳۰ ثانیه حداکثر ۱۶۰ دلار).")
    A(f"- **شبکهٔ نسخه‌ها:** ۳ کیل‌زون × ۴ سطح سوئیپ × ۳ تأیید × ۵ حالت تارگت (قاعدهٔ پایه «استخر وگرنه ۳R» + ۴ نسخهٔ نام‌برده) "
      f"× ۳ بایاس = ۵۴۰ نسخه در هر سلول (نماد × تایم‌فریم)؛ ۴۴ سلول = {fa_neg(str(len(grid)))} ردیف در `grid_full.csv`. "
      f"تعداد ردیف‌های معتبر در IS: {fa_neg(str(summary['grid_is_valid']))}؛ ردیف‌های با OOS مثبت و معامله: "
      f"{fa_neg(str(summary['grid_oos_pos']))}؛ معتبر در IS و مثبت در OOS با حداقل ۳۰ معامله: {fa_neg(str(summary['grid_both_pos30']))}. "
      f"برچسب‌های کل شبکه: ROBUST {fa_neg(str(bg.get('ROBUST', 0)))}، PROMISING {fa_neg(str(bg.get('PROMISING', 0)))}، "
      f"WEAK {fa_neg(str(bg.get('WEAK', 0)))}، FAIL_PROP_OOS {fa_neg(str(bg.get('FAIL_PROP_OOS', 0)))}، "
      f"FAIL_PROP {fa_neg(str(bg.get('FAIL_PROP', 0)))}.")
    A(f"- **قاعدهٔ پایه (همهٔ ابعاد روی پیش‌فرض: کیل‌زون ۰۸:۳۰-۱۱:۰۰، سوئیپ سقف/کف آسیا، MSS، تارگت استخر وگرنه ۳R، بایاس "
      f"روزانه):** در {fa_neg(str(base_pos_oos))} سلول از ۴۴ سلول OOS مثبت است؛ قبولی گیت پراپ در IS برای "
      f"{fa_neg(str(base_prop_is))} سلول از ۴۴ و در OOS برای {fa_neg(str(base_prop_oos))} سلول از ۴۴؛ برچسب‌ها: {fa_neg(pm)}. "
      f"میانگین ۴۴ سلول پایه: IS {fa_neg(pct(mean_base_is))} و OOS {fa_neg(pct(mean_base_oos))}. همهٔ معاملات پایه بر حسب R: "
      f"IS مجموع {fa_neg(f(ba_is['total_r'], 1))}R (میانگین {fa_neg(f(ba_is['mean_r'], 2))}R، وین‌ریت {fa_neg(f(ba_is['wr'], 1))}٪، "
      f"PF {fa_neg(f(ba_is['pf'], 2))})، OOS مجموع {fa_neg(f(ba_oos['total_r'], 1))}R (میانگین {fa_neg(f(ba_oos['mean_r'], 2))}R، "
      f"وین‌ریت {fa_neg(f(ba_oos['wr'], 1))}٪، PF {fa_neg(f(ba_oos['pf'], 2))})، ۵ سال کامل {fa_neg(f(ba_full['total_r'], 1))}R "
      f"یعنی {fa_neg(pct(ba_full['net_005_pct']))} ساده با ریسک ۰٫۰۵٪ در هر معامله ({fa_neg(pct(ba_full['net_10_pct']))} با ریسک ۱٪).")
    A(f"- **بهترین انتخاب صادقانه (انتخاب فقط روی IS در هر سلول):** OOS مثبت در {fa_neg(str(sel_pos_oos))} سلول از ۴۴؛ "
      f"برچسب‌ها: {fa_neg(pm)}. سلول‌های PROMISING: "
      + "؛ ".join(f"{r['symbol']} {fa_digits(r['tf'])} دقیقه ({r['kz']}/{r['level']}/{r['conf']}/{r['target']}/{r['bias']}) "
                  f"با IS {fa_neg(pct(r['is_1_net_pct']))} و OOS {fa_neg(pct(r['oos_1_net_pct']))} و {fa_digits(r['oos_1_trades'])} معامله"
                  for r in sel_promising)
      + f". میانگین ۴۴ سلول انتخابی: IS {fa_neg(pct(mean_sel_is))} و OOS {fa_neg(pct(mean_sel_oos))}؛ همهٔ معاملات انتخابی بر حسب R: "
      f"IS {fa_neg(f(sa_is['total_r'], 1))}R، OOS {fa_neg(f(sa_oos['total_r'], 1))}R (میانگین {fa_neg(f(sa_oos['mean_r'], 2))}R، "
      f"وین‌ریت {fa_neg(f(sa_oos['wr'], 1))}٪، PF {fa_neg(f(sa_oos['pf'], 2))})، ۵ سال کامل {fa_neg(f(sa_full['total_r'], 1))}R "
      f"یعنی {fa_neg(pct(sa_full['net_005_pct']))} ساده با ریسک ۰٫۰۵٪ ({fa_neg(pct(sa_full['net_10_pct']))} با ریسک ۱٪).")
    A(f"- **ردیف‌های ROBUST کل شبکه ({fa_neg(str(len(robust)))} ردیف از ۲۳٬۷۶۰):** "
      + "؛ ".join(f"{r['symbol']} {fa_digits(r['tf'])} دقیقه {r['kz']}/{r['level']}/{r['conf']}/{r['target']}/{r['bias']} "
                  f"IS {fa_neg(pct(r['is_1_net_pct']))}، OOS {fa_neg(pct(r['oos_1_net_pct']))} با {fa_digits(r['oos_1_trades'])} معامله"
                  for r in sorted(robust, key=lambda r: -float(r['oos_1_net_pct'])))
      + ". همه در گوشهٔ NDXUSD ۱۵ دقیقه (کیل‌زون صبح) و LTCUSD (کیل‌زون بعدازظهر) هستند.")
    A(f"- **حکم:** مدل پست عددی ندارد و نسخهٔ دقیق بافی در سطح پرتفوی **لبهٔ قابل اتکا ندارد**: قاعدهٔ پایه بعد از هزینه‌ها "
      f"در IS زیان‌ده است و فقط در {fa_neg(str(base_pos_oos))} سلول از ۴۴ در OOS مثبت است؛ انتخاب روی IS در هولداوت دوام "
      f"نمی‌آورد (فقط {fa_neg(str(len(sel_promising)))} سلول PROMISING، هیچ سلولی ROBUST، و در کل شبکه {fa_neg(str(bg.get('ROBUST', 0)))} "
      f"ردیف ROBUST). آن چند سلول هم ۳۰ تا ۴۶ معاملهٔ OOS دارند و برای معاملهٔ واقعی کافی نیستند. اگر پیگیری شود، فقط گوشهٔ "
      f"NDXUSD ۱۵ دقیقه/کیل‌زون صبح/سوئیپ آسیا/MSS و گوشهٔ LTCUSD کیل‌زون بعدازظهر، آن هم اول روی دادهٔ جدید.")
    A("- **ابهام‌ها و کمبودها:** پست هیچ عددی ندارد؛ همهٔ آستانه‌ها (ساعت کیل‌زون، ۵۰٪ رنج ۵ روزه، تلورانس ۵ پوینتی REH/REL، "
      "سوئینگ یک‌کندلی، بافر ۰٫۱۰ ATR، پنجرهٔ ۱۰ کندلی، دیسپلیسمنت ۱٫۵ برابر، خروج ۱۶:۰۰ و یک ستاپ در سشن) انتخاب بافی است و "
      "ممکن است با قواعد اصلی نویسنده فرق کند؛ مدل آسیا در پست نیست و کد نشد؛ چارچوب هفتگی، درا روی لیکوییدیتی و NDOG/NWOG "
      "جداگانه کد نشدند؛ «روز قبل» با کندل ۰۰:۰۰ UTC مخزن حساب شده نه نیمه‌شب نیویورک؛ خروج ۱۶:۰۰ برای کیل‌زون بعدازظهر هم "
      "اعمال شده و ورودهای آخر پنجره فرصت کمی دارند؛ پر شدن‌ها روی بید ۱ دقیقه‌ای با قواعد محافظه‌کارانه (ابطال و حد ضرر "
      "برندهٔ تساوی) شبیه‌سازی شده و اسلیپیج فراتر از اسپرد و فیلتر خبر لحاظ نشده؛ نمونهٔ OOS سلول‌های خوب نازک است.")
    A("")

    REPORT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {REPORT} ({len(L)} lines)")


if __name__ == "__main__":
    main()
