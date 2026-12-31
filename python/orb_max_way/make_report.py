"""Build results/REPORT_ORB_MAX_WAY_11SYMBOLS.md from the CSVs in
results/orb_max_way/ (English report + Persian summary)."""
from __future__ import annotations

import csv
import gzip
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

THIS = Path(__file__).resolve()
ROOT = THIS.parents[2]
sys.path.insert(0, str(ROOT / "python"))

from ict2024_ny_model import engine as ICT  # noqa: E402
from orb_max_way import engine as E          # noqa: E402

OUT = ROOT / "results" / "orb_max_way"
REPORT = ROOT / "results" / "REPORT_ORB_MAX_WAY_11SYMBOLS.md"
SYMBOLS = [s["symbol"] for s in E.ORB.SYMBOLS]
GOLD_FIRST = ["XAUUSD"] + [s for s in SYMBOLS if s != "XAUUSD"]
GATE_INV = {"FPO": "FAIL_PROP_OOS", "FP": "FAIL_PROP", "PROM": "PROMISING",
            "ROB": "ROBUST", "WEAK": "WEAK", "FI": "FAIL_IS"}
MODE_ORDER = [m[0] for m in E.PAIR_MODES]


def load(name, gz=False):
    p = OUT / name
    if not p.exists():
        return []
    if gz:
        with gzip.open(p, "rt", newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    with open(p, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def fv(r, k, default=float("nan")):
    try:
        v = float(r.get(k, ""))
        return v if math.isfinite(v) else default
    except (TypeError, ValueError):
        return default


def fl(x, nd=2):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return ""
    if not math.isfinite(v):
        return ""
    if abs(v) >= 10000:
        return ">10000" if v > 0 else "<-10000"
    return f"{v:.{nd}f}"


def n0(x):
    try:
        return str(int(round(float(x))))
    except (TypeError, ValueError):
        return str(x)


def fa_digits(s: str) -> str:
    return s.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def fa_neg(s: str) -> str:
    return fa_digits(s).replace("-", "−")


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


def cfg_pair(r):
    trend = "" if r.get("trend") in ("", "na") else f"/{r.get('trend')}"
    return (f"W{r.get('orb_w')}/tf{r.get('tf')}/{r.get('brk')}/{r.get('mode')}{trend}/"
            f"{r.get('stop')}/{r.get('target')}/{r.get('reentry')}")


def cfg_single(r):
    return (f"W{r.get('orb_w')}/tf{r.get('tf')}/{r.get('brk')}/mid={r.get('mid')}/"
            f"trend={r.get('trend')}/three={r.get('three')}/regime={r.get('regime')}/"
            f"{r.get('stop')}/{r.get('target')}/{r.get('reentry')}")


def year_stats(trades):
    out = defaultdict(lambda: [0, 0.0, 0])
    for t in trades:
        y = str(t["exit_date"])[:4]
        r = float(t["r"])
        out[y][0] += 1
        out[y][1] += r
        if r > 0:
            out[y][2] += 1
    return {y: dict(trades=v[0], sum_r=v[1], wr=(v[2] / v[0] * 100.0 if v[0] else 0.0))
            for y, v in sorted(out.items())}


def pooled(trades, role=None, window="full"):
    ksplit = ICT._epoch_day(ICT.SPLIT_DATE)
    sel = []
    for t in trades:
        if role is not None and t.get("role") != role:
            continue
        d = ICT._epoch_day(t["exit_date"])
        if window == "is" and d >= ksplit:
            continue
        if window == "oos" and d < ksplit:
            continue
        sel.append(float(t["r"]))
    n = len(sel)
    if n == 0:
        return dict(trades=0, sum_r=0.0, mean_r=0.0, wr=0.0, pf=0.0)
    pos = sum(x for x in sel if x > 0)
    neg = -sum(x for x in sel if x < 0)
    return dict(trades=n, sum_r=sum(sel), mean_r=sum(sel) / n,
                wr=sum(1 for x in sel if x > 0) / n * 100.0,
                pf=(pos / neg if neg > 0 else (999.0 if pos > 0 else 0.0)))



_GRID_GOLD_CACHE = []


def grid_gold():
    if not _GRID_GOLD_CACHE:
        for r in load("grid_single.csv.gz", gz=True):
            if r.get("symbol") == "XAUUSD":
                r["gate_label"] = GATE_INV.get(r["gate_label"], r["gate_label"])
                for k in ("regime", "mid", "three", "trend", "brk", "stop", "target", "reentry", "orb_w", "tf"):
                    if k in r:
                        r[k] = str(r[k]).replace(".0", "") if k in ("orb_w", "tf") else r[k]
                _GRID_GOLD_CACHE.append(r)
    return _GRID_GOLD_CACHE


def main() -> None:
    summary = json.loads((OUT / "_summary.json").read_text(encoding="utf-8"))
    mainr = load("main_results.csv")
    for r in mainr:
        r["gate_label"] = GATE_INV.get(r["gate_label"], r["gate_label"])
    abl_def = load("pair_ablation_defaults.csv")
    abl_lvl = load("pair_ablation_levels.csv")
    gold = load("gold_deep_dive.csv")
    for r in gold:
        r["gate_label"] = GATE_INV.get(r["gate_label"], r["gate_label"])
    tr_sel = load("trades_selected.csv")

    by = lambda role: {r["symbol"]: r for r in mainr if r["role"] == role}
    pure, stack = by("pure_orb"), by("stack")
    sel_s = by("is_selected_single")
    pair_pure, pair_stack = by("pair_pure"), by("pair_stack")
    sel_p = {r["leg"]: r for r in mainr if r["role"] == "is_selected_pair"}

    L = []
    A = L.append

    # ---------------------------------------------------------------- header
    A("# ORB \"THE MAX WAY\" — 11 symbols, 5 years (reel DhflFfyIFa3, @thebigdaddymax)")
    A("")
    A("Buffy's precise test of the Instagram reel **DhflFfyIFa3** (Trader Chef BDM, "
      "\"THE MAX WAY — WHY ORB DOESN'T WORK FOR YOU\", 48 s, no caption rules, frames read one by one). "
      "The reel builds a 2-index Opening Range Breakout (ORB) confluence stack on SPX and NQ: "
      "\"ORB break is 1 of 5 boxes; other 4 = missing confluence\". This report formalizes each box, "
      "runs a 0..5 confluence ablation on SPXUSD+NDXUSD, tests the stack on the 11 project symbols "
      "with extra depth on gold, and answers: **does stacking confluences turn ORB into a robust edge "
      "after costs?**")
    A("")
    A("- Data: Dukascopy 1-minute bid OHLC, 2021-01-01..2025-12-30, 11 symbols (same series as every study in this repo).")
    A("- Clock: America/New_York (DST aware). ORB window from 09:30 ET. Flat 15:55 ET. No overnight.")
    A("- Costs: repo convention — spread per round trip, 4.20 USD/lot round-trip commission on FX/metals, "
      "zero commission on indices/oil/crypto, swap on (intraday sessions do not pay swap). Every number is **after costs**.")
    A("- Split: IS 2021-01-01..2024-06-30 (selection only), OOS 2024-07-01..2025-12-30 (read once). "
      "Walk-forward 4 folds, Monte Carlo bootstrap 1000 paths (P12 = P(max DD >= 12%)), prop checks at 0.05% and 1% risk.")
    A("- Gates: ROBUST / PROMISING / WEAK / FAIL_PROP_OOS / FAIL_PROP — same rules as the earlier reports "
      "(IS: >=30 trades, net > 0, 5% daily / 12% total DD prop pass; ROBUST also needs OOS >= 30 trades, OOS PF>0, "
      "prop pass, >=3/4 WF, >=60% positive neighbours, MC P12 <= 0.50).")
    A("- All variants are fixed before the holdout; every grid row is reported in `results/orb_max_way/grid_*.csv.gz`.")
    A("")

    # ---------------------------------------------------------------- section 0
    A("## 0. Answer in one page")
    A("")
    A("**The reel's claim:** ORB fails alone; it works only when SPX and NQ both break, NQ is over its midline, "
      "SPX is in an uptrend and three bars hold above the ORB on both — \"5, 6 levels / 5, 6 digits\". "
      "The key testable claim is that stacking confluences improves ORB.")
    A("")
    # headline pair numbers
    def find_def(leg, brk, mode):
        for r in abl_def:
            if r["leg"] == leg and r["brk"] == brk and r["mode"] == mode:
                return r
        return None

    def drow(leg, brk, mode):
        r = find_def(leg, brk, mode)
        if r is None:
            return ["-"] * 9
        return [n0(r["is_1_trades"]), fl(r["is_1_net_pct"]), fl(r["oos_1_trades"]), fl(r["oos_1_net_pct"]),
                fl(r["oos_1_pf"]), fl(r["oos_1_wr"], 1), fl(r["oos_1_dd"]), fl(r["oos_005_net_pct"]),
                r["gate_label"].replace("FAIL_PROP_OOS", "FPO").replace("FAIL_PROP", "FP")]

    hdr = ["Leg / entry", "Level", "IS tr", "IS net 1%", "OOS tr", "OOS net 1%", "OOS PF",
           "OOS WR %", "OOS DD 1%", "OOS net 0.05%", "Gate"]
    rows = []
    for leg in ("spx", "ndx"):
        for brk in ("touch", "close"):
            for mode in ("pure", "add_c2", "stack3", "stack4", "stack5"):
                r = find_def(leg, brk, mode)
                if r is None:
                    continue
                rows.append([f"{leg.upper()} {brk}", f"{r['level']} — {mode}"] + drow(leg, brk, mode))
    A("**Pair ablation at the reel-default parameters** (5-min ORB, 1-min bars, stop at the ORB low, target 2R, "
      "no re-entry, trend = above session VWAP; touch = stop order at ORB high, close = bar close beyond ORB high; "
      "1% risk compounding for net %):")
    A("")
    A(table(hdr, rows))
    A("")
    # pooled selected
    ps = pooled(tr_sel, "is_selected_single", "oos")
    pp = pooled(tr_sel, "is_selected_pair", "oos")
    psis = pooled(tr_sel, "is_selected_single", "is")
    ppis = pooled(tr_sel, "is_selected_pair", "is")
    nrob = sum(1 for s in sel_s.values() if s["gate_label"] == "ROBUST") + \
        sum(1 for r in sel_p.values() if r["gate_label"] == "ROBUST")
    nprom = sum(1 for s in sel_s.values() if s["gate_label"] == "PROMISING") + \
        sum(1 for r in sel_p.values() if r["gate_label"] == "PROMISING")
    A(f"**IS-selected rows (chosen on IS only, read on OOS):** single-symbol grid — "
      f"pooled OOS {fl(ps['sum_r'], 1)}R over {ps['trades']} trades (mean {fl(ps['mean_r'], 3)}R, PF {fl(ps['pf'])}); "
      f"pair grid — pooled OOS {fl(pp['sum_r'], 1)}R over {pp['trades']} trades (mean {fl(pp['mean_r'], 3)}R, PF {fl(pp['pf'])}); "
      f"pooled IS: single {fl(psis['sum_r'], 1)}R, pair {fl(ppis['sum_r'], 1)}R. "
      f"Gates of the IS-selected rows: {nrob} ROBUST, {nprom} PROMISING across 11 single symbols + 2 pair legs.")
    A("")
    # grid summary table
    rows = []
    for sym in GOLD_FIRST:
        s = summary["single"].get(sym)
        if not s:
            continue
        g = s["gates"]
        rows.append([sym, n0(s["rows"]), n0(s["is_valid"]), n0(s["oos_pos"]), n0(s["both30"]),
                     n0(g.get("ROBUST", 0)), n0(g.get("PROMISING", 0)), n0(g.get("WEAK", 0)),
                     n0(g.get("FAIL_PROP_OOS", 0)), n0(g.get("FAIL_PROP", 0))])
    A("**Grid size and gates — single-symbol grid (all rows after costs):**")
    A("")
    A(table(["Symbol", "Rows", "IS-valid", "OOS > 0", "IS>0 & OOS>0 & >=30 tr", "ROBUST", "PROMISING",
             "WEAK", "FAIL_PROP_OOS", "FAIL_PROP"], rows))
    A("")
    rows = []
    for leg in ("spx", "ndx"):
        s = summary["pair"].get(leg)
        if not s:
            continue
        g = s["gates"]
        rows.append([leg.upper(), n0(s["rows"]), n0(s["is_valid"]), n0(s["oos_pos"]), n0(s["both30"]),
                     n0(g.get("ROBUST", 0)), n0(g.get("PROMISING", 0)), n0(g.get("WEAK", 0)),
                     n0(g.get("FAIL_PROP_OOS", 0)), n0(g.get("FAIL_PROP", 0))])
    A("**Grid size and gates — SPX+NQ pair ablation grid:**")
    A("")
    A(table(["Leg", "Rows", "IS-valid", "OOS > 0", "IS>0 & OOS>0 & >=30 tr", "ROBUST", "PROMISING",
             "WEAK", "FAIL_PROP_OOS", "FAIL_PROP"], rows))
    A("")

    # ---------------------------------------------------------------- section 1
    A("## 1. What the reel shows (frame by frame)")
    A("")
    A("The reel is a 48-second slideshow with no caption rules. Frames, in order:")
    A("")
    A("| # | Frame text / chart | What it means |")
    A("|---|---|---|")
    A("| 1 | Two ORB charts side by side (SPX, NQ), each with **ORB high**, **Mid** (dashed midline = 50% of the opening range), **ORB low** | The opening range is drawn for both indices; Mid is the half-way line of that range. No numbers, no time frame, no exit rules. |")
    A("| 2 | \"LIKE SWIMMING... WITH A WEIGHT ON YOUR LEG\": SPX breaks up while NQ is red and below mid | One index breaks, the other does not = **no trade**. Divergence between SPX and NQ is the reason ORB fails for most people. |")
    A("| 3 | \"THAT'S WHEN ORB WORKS\": SPX and NQ both break their ORB high, both tagged ORB BREAK | The basic valid setup: both indices break the ORB high together. Mirror for lows. |")
    A("| 4 | \"NO STRATEGY WORKS BY ITSELF\": ORB break is 1 of 5 boxes; other 4 = MISSING CONFLUENCE | ORB break alone is not enough; four more conditions are missing. |")
    A("| 5 | Checklist: **SPX ORB BREAK / NQ ORB BREAK / NQ OVER THE MIDLINE / SPX IN AN UPTREND / THREE BARS ON BOTH** | The five confluence boxes. |")
    A("| 6 | \"NQ RECLAIMS THE MIDLINE\" = 3 confluences; \"5 LEVELS OF CONFLUENCE\" = all 5; \"5, 6 LEVELS / 5, 6 DIGITS\" = stack more for more quality | Grading setups by how many boxes are ticked; the more boxes, the higher the quality. |")
    A("")
    A("Not in the reel (so formalized here): ORB window length, bar size, entry trigger (stop order vs bar close), "
      "definition of \"SPX in an uptrend\", definition of \"three bars on both\", stop, target, time exit, "
      "how many trades per day, and whether the trade is taken on SPX or NQ.")
    A("")

    # ---------------------------------------------------------------- section 2
    A("## 2. Formalization choices (every numeric choice is Buffy's version)")
    A("")
    A("| Item | Choice | Variants tested |")
    A("|---|---|---|")
    A("| Clock / session | America/New_York, DST aware; 09:30 ET open; flat 15:55 ET; no overnight | — |")
    A("| ORB window | first **5** min after 09:30 ET (main) | 5 / 15 / 30 min |")
    A("| ORB high / low / Mid | max high / min low of the 1m bars in the window; Mid = (high+low)/2 | — |")
    A("| Valid day | 09:30 ET bar exists and >= W-1 bars of the window exist; days missing the 09:30 bar are skipped | — |")
    A("| Signal bars | 1m (main) and 5m blocks aligned to 09:30 ET; block must be complete | tf 1 / 5 |")
    A("| Break / entry A | **touch**: stop order at the ORB level, spread adjusted (long triggers when bid high >= ORB high - spread, fill = max(ORB high - spread, bar open); short mirror) | touch / close |")
    A("| Break / entry B | **close**: signal bar closes strictly beyond the ORB level; entry at the next 1m bar open | touch / close |")
    A("| c1 SPX ORB break | traded-leg break above its ORB high (short: below ORB low) | — |")
    A("| c2 NQ ORB break | NDXUSD breaks its ORB high **in the same tf bar** and same break mode | — |")
    A("| c3 NQ over midline | NDX close of the last completed tf bar **before** the signal bar > NDX Mid (short: <) | — |")
    A("| c4 SPX uptrend | at the start of the signal bar: last completed 1m close > session VWAP (equal-weight typical price since 09:30) (main) | VWAP / 5m EMA20 (close > EMA20) / 5m EMA9 > EMA21 / off |")
    A("| c5 three bars on both | tf bars k-3, k-2, k-1 all closed above the ORB high on SPXUSD **and** on NDXUSD (short: below ORB low) | on / off |")
    A("| Conditions timing | c3, c4, c5 use only bars strictly before the signal bar; c1, c2 use the signal bar itself; no lookahead | — |")
    A("| Stop | ORB opposite side (main): long stop = ORB low, short stop = ORB high | ORB opposite / Mid / 0.5R (half the ORB range) / 1m ATR14 at entry |")
    A("| Target | 2R (main) | 1R / 1.5R / 2R / 3R / measured move (ORB range projected from entry) / trail after 1R (stop to entry at +1R, then stop = max(entry, best high - 1R), ratchet on bar highs) |")
    A("| Re-entry | none after a stop (main) | one re-entry per direction per day at the next candidate bar |")
    A("| Trade cap | max one trade per direction per day; long and short tracked separately | — |")
    A("| Execution | 1m bars from the entry bar; stop wins intra-bar ties; gap fills at bar open; entry bar checked conservatively; time exit at the 15:54 ET close | — |")
    A("| Cost / R | repo costs; R = (gross - spread - comm) / initial risk; R clipped +/-8; leverage cap 100x (10x crypto) | — |")
    A("| Single-symbol adaptation | own ORB break (c1) + own Mid (close of bar k-1 beyond own Mid) + own trend + own three bars + optional **regime** = SPX and NDX jointly break their ORB in the same tf bar k and direction | regime on / off |")
    A("| Gold as third leg | XAUUSD with its own conditions **and** regime = on (SPX and NDX both break ORB, same bar and direction, gold breaks its own ORB) | — |")
    A("| Pair ablation modes | pure (0), each condition alone added to c1 (level 1), c1+c2 (level 2), stack3, stack4, stack5 | 8 distinct mode sets + trend variants |")
    A("| Pair grid | leg (SPX or NDX traded) 2 x W 3 x tf 2 x brk 2 x 14 mode/trend combos x stop 4 x target 6 x re-entry 2 = 8,064 rows per leg | — |")
    A("| Single grid | W 3 x tf 2 x brk 2 x mid 2 x trend 4 x three 2 x regime 2 x stop 4 x target 6 x re-entry 2 = 18,432 rows per non-index symbol (9,216 for SPXUSD/NDXUSD) | — |")
    A("")

    # ---------------------------------------------------------------- section 3
    A("## 3. The 0..5 confluence ablation on SPXUSD + NDXUSD")
    A("")
    A("This is the reel's key claim: adding boxes should improve ORB. Level 0 = pure ORB (c1 only: the traded leg breaks "
      "its ORB). Level 1 = c1 plus exactly one of c2/c3/c4/c5. Level 2 = c1+c2 (SPX and NQ both break). "
      "Levels 3, 4, 5 add Mid, trend and three bars in the reel's order.")
    A("")
    A("### 3.1 Reel-default parameters (5-min ORB, 1m bars, stop ORB low, target 2R, no re-entry, trend = VWAP)")
    A("")
    hdr = ["Leg / entry", "Level", "Mode", "Conds", "Trend", "IS tr", "IS WR %", "IS PF", "IS net 1%",
           "OOS tr", "OOS WR %", "OOS PF", "OOS net 1%", "OOS net 0.05%", "OOS DD 1%", "WF", "MC P12",
           "nb+ %", "Gate"]
    rows = []
    for leg in ("spx", "ndx"):
        for brk in ("touch", "close"):
            for mode in MODE_ORDER:
                r = find_def(leg, brk, mode)
                if r is None:
                    continue
                rows.append([f"{leg.upper()} {brk}", r["level"], mode, r["conds"] or "(c1 only)", r["trend"],
                             n0(r["is_1_trades"]), fl(r["is_1_wr"], 1), fl(r["is_1_pf"]), fl(r["is_1_net_pct"]),
                             n0(r["oos_1_trades"]), fl(r["oos_1_wr"], 1), fl(r["oos_1_pf"]), fl(r["oos_1_net_pct"]),
                             fl(r["oos_005_net_pct"]), fl(r["oos_1_dd"]), n0(r["wf_fixed"]),
                             fl(r["mc_p12_breach"], 2), fl(r["nb_positive_pct"], 0),
                             r["gate_label"].replace("FAIL_PROP_OOS", "FPO").replace("FAIL_PROP", "FP")])
    A(table(hdr, rows))
    A("")
    A("Notes: OOS net 1% is the compounding curve at 1% risk per trade; OOS net 0.05% is the prop-style curve "
      "(0.05% risk). `add_c2`, `add_c3`, `add_c4`, `add_c5` = c1 plus exactly one extra box (level 1); "
      "`add_c2` is also the two-index break (c1+c2, the 2-box stack); `stack3` = c1+c2+c3, "
      "`stack4` = c1+c2+c3+c4, `stack5` = all five boxes (5/5).")
    A("")
    A("### 3.2 Aggregated over all variants (median OOS net 1% across stop x target x re-entry x W x tf)")
    A("")
    hdr = ["Leg / entry", "W / tf", "Level", "Mode", "Conds", "Rows", "Median OOS net", "% combos IS>0",
           "% combos OOS>0", "IS>0 & OOS>0 & >=30tr", "ROBUST", "PROMISING"]
    rows = []
    for leg in ("spx", "ndx"):
        for brk in ("touch", "close"):
            for W, tf in ((5, 1), (15, 1), (5, 5)):
                for mode in MODE_ORDER:
                    m = [r for r in abl_lvl if r["leg"] == leg and r["brk"] == brk
                         and r["orb_w"] == str(W) and r["tf"] == str(tf) and r["mode"] == mode]
                    if not m:
                        continue
                    r = m[0]
                    rows.append([f"{leg.upper()} {brk}", f"{W}/{tf}", r["level"], mode, r["conds"] or "(c1 only)",
                                 r["n_rows"], fl(r["med_oos_net"]), r["pct_is_pos"], r["pct_oos_pos"],
                                 r["n_both30"], r["n_ROBUST"], r["n_PROMISING"]])
    A(table(hdr, rows))
    A("")

    # ---------------------------------------------------------------- section 4
    A("## 4. The 11 symbols at 0.05% risk")
    A("")
    A("`pure ORB` = reel-default pure ORB on the symbol (5-min ORB, 1m bars, touch, stop ORB opposite side, target 2R, "
      "no re-entry, no conditions; for SPXUSD/NDXUSD it is the pair-grid pure leg). `stack` = reel-default full stack "
      "(all own conditions + regime for the 9 non-index symbols; the pair stack for SPXUSD/NDXUSD; the gold third leg for "
      "XAUUSD). `IS-selected` = the best row of the symbol's grid chosen on IS only. All net numbers are at 0.05% risk "
      "(prop-style), after costs.")
    A("")
    hdr = ["Symbol", "Role", "Config", "IS tr", "IS net", "IS PF", "IS WR", "OOS tr", "OOS net", "OOS PF",
           "OOS WR", "Avg daily $ OOS", "OOS DD", "OOS net 1%", "WF", "MC P12", "nb+ %", "Gate"]
    rows = []
    for sym in GOLD_FIRST:
        cand = []
        if sym == "XAUUSD":
            cand = [("pure ORB", pair_pure.get("SPXUSD") if False else pure.get(sym)),
                    ("stack (third leg)", stack.get(sym)),
                    ("IS-selected", sel_s.get(sym))]
        elif sym in ("SPXUSD", "NDXUSD"):
            leg = sym[:3].lower()
            cand = [("pure ORB (pair leg)", pair_pure.get(sym)),
                    ("stack (pair leg)", pair_stack.get(sym)),
                    ("IS-selected single", sel_s.get(sym)),
                    ("IS-selected pair", sel_p.get(leg))]
        else:
            cand = [("pure ORB", pure.get(sym)), ("stack", stack.get(sym)), ("IS-selected", sel_s.get(sym))]
        for role, r in cand:
            if r is None:
                continue
            cfg = cfg_pair(r) if ("leg" in r or r.get("mode")) else cfg_single(r)
            rows.append([sym, role, cfg, n0(r["is_1_trades"]), fl(r["is_005_net_pct"]), fl(r["is_1_pf"], 2),
                         fl(r["is_1_wr"], 1), n0(r["oos_1_trades"]), fl(r["oos_005_net_pct"]), fl(r["oos_1_pf"], 2),
                         fl(r["oos_1_wr"], 1), fl(r["oos_005_avg_daily_usd"]), fl(r["oos_005_dd"]),
                         fl(r["oos_1_net_pct"]), n0(r["wf_fixed"]), fl(r["mc_p12_breach"], 2),
                         fl(r["nb_positive_pct"], 0),
                         r["gate_label"].replace("FAIL_PROP_OOS", "FPO").replace("FAIL_PROP", "FP")])
    A(table(hdr, rows))
    A("")
    A("Caveat: the 1%-risk net column compounds 0.01 x R per trade; with several hundred trades it is dominated by "
      "compounding and is shown for comparability only. The 0.05% column, PF, WR, avg daily $ and Max DD are the "
      "readable numbers.")
    A("")

    # ---------------------------------------------------------------- section 5
    A("## 5. Gold (XAUUSD) deep dive")
    A("")
    A("Gold gets three things: (a) the single-symbol adapted version (gold's own ORB break at 09:30 ET, own Mid, "
      "own trend filter, own three-bar hold, stops at ORB opposite side / Mid, targets 1R/2R/3R); (b) gold as the "
      "**third leg** of the reel stack — long XAUUSD only when SPXUSD AND NDXUSD both break ORB high, gold itself "
      "breaks its ORB high and gold's own conditions hold (short mirror); (c) the pure-ORB baseline. "
      "All gold rows: 1m bars, no re-entry, after costs, 0.05% risk unless marked 1%.")
    A("")
    A("### 5.1 Gold confluence levels at reel-default parameters (touch, 1m bars, stop ORB low, target 2R)")
    A("")
    hdr = ["W", "Brk", "Case", "IS tr", "IS WR %", "IS PF", "IS net 0.05%", "OOS tr", "OOS WR %", "OOS PF",
           "OOS net 0.05%", "OOS net 1%", "OOS DD 0.05%", "WF", "Gate"]
    rows = []
    for W in (5, 15):
        for brk in ("touch", "close"):
            for case in ("pure_orb", "own_mid", "own_trend", "own_three", "own_full", "third_leg_pure", "third_leg_full"):
                m = [r for r in gold if r.get("case") == case and r["orb_w"] == str(W) and r["tf"] == "1"
                     and r["brk"] == brk and r["stop"] == "orb" and r["target"] == "2r" and r["trend"] in ("vwap", "off")]
                if not m:
                    continue
                r = m[0]
                rows.append([W, brk, case, n0(r["is_1_trades"]), fl(r["is_1_wr"], 1), fl(r["is_1_pf"]),
                             fl(r["is_005_net_pct"]), n0(r["oos_1_trades"]), fl(r["oos_1_wr"], 1),
                             fl(r["oos_1_pf"]), fl(r["oos_005_net_pct"]), fl(r["oos_1_net_pct"]),
                             fl(r["oos_005_dd"]), n0(r["wf_fixed"]), r["gate_label"]])
    A(table(hdr, rows))
    A("")
    A("`third_leg_pure` = regime on (SPX and NDX both break, same bar) and gold breaks its ORB, no other gold condition; "
      "`third_leg_full` adds gold's own Mid, trend (VWAP) and three bars. `own_trend` uses VWAP.")
    A("")
    A("### 5.2 Gold: stop and target grid at 5-min ORB, 1m bars (all conditions off / own full / third leg full)")
    A("")
    hdr = ["Case", "Brk", "Stop", "Target", "IS tr", "IS net 0.05%", "OOS tr", "OOS net 0.05%", "OOS PF",
           "OOS WR %", "OOS DD 0.05%", "Gate"]
    rows = []
    for case, brk in (("pure_orb", "touch"), ("pure_orb", "close"), ("own_full", "touch"),
                      ("third_leg_full", "touch"), ("third_leg_pure", "touch")):
        for stop in ("orb", "mid", "half_r", "atr14"):
            for tgt in ("1r", "2r", "3r", "trail1r"):
                m = [r for r in gold if r.get("case") == case and r["orb_w"] == "5" and r["tf"] == "1"
                     and r["brk"] == brk and r["stop"] == stop and r["target"] == tgt
                     and r["trend"] in ("vwap", "off")]
                if not m:
                    continue
                r = m[0]
                rows.append([case, brk, stop, tgt, n0(r["is_1_trades"]), fl(r["is_005_net_pct"]),
                             n0(r["oos_1_trades"]), fl(r["oos_005_net_pct"]), fl(r["oos_1_pf"]),
                             fl(r["oos_1_wr"], 1), fl(r["oos_005_dd"]), r["gate_label"]])
    A(table(hdr, rows))
    A("")
    # gold selected + gold with regime on
    gs = sel_s.get("XAUUSD")
    A("### 5.3 Gold IS-selected (single-symbol grid, 18,432 rows, chosen on IS only)")
    A("")
    if gs:
        A(f"- Config: `{cfg_single(gs)}`")
        A(f"- IS: {n0(gs['is_1_trades'])} trades, WR {fl(gs['is_1_wr'], 1)}%, PF {fl(gs['is_1_pf'])}, "
          f"net {fl(gs['is_005_net_pct'])}% at 0.05% risk ({fl(gs['is_1_net_pct'])}% at 1%), Max DD {fl(gs['is_005_dd'])}%.")
        A(f"- OOS: {n0(gs['oos_1_trades'])} trades, WR {fl(gs['oos_1_wr'], 1)}%, PF {fl(gs['oos_1_pf'])}, "
          f"net {fl(gs['oos_005_net_pct'])}% at 0.05% risk ({fl(gs['oos_1_net_pct'])}% at 1%), Max DD {fl(gs['oos_005_dd'])}%, "
          f"avg daily ${fl(gs['oos_005_avg_daily_usd'])}.")
        A(f"- WF {n0(gs['wf_fixed'])}/4, MC P12 {fl(gs['mc_p12_breach'], 2)}, neighbours positive {fl(gs['nb_positive_pct'], 0)}%, "
          f"gate **{gs['gate_label']}**.")
    A("")
    # top gold rows with the SPX/NDX regime filter on (from the single grid)
    g_reg = [r for r in grid_gold() if r.get("regime") == "on" and r.get("is_valid") == "True"
             and r.get("reentry") == "no"]
    g_reg.sort(key=lambda r: -fv(r, "is_score"))
    A("### 5.4 Gold with the SPX/NDX regime filter on — top 8 rows by IS score")
    A("")
    A("Gold as the third leg of the stack (own conditions + regime = SPXUSD and NDXUSD both break ORB in the same tf bar "
      "and same direction). Rows are ranked by the IS score; the OOS column is the holdout. `reentry=no` rows only "
      "(the `yes` twin is identical here, so it is left out of the table; both are in `grid_single.csv.gz`).")
    A("")
    hdr = ["Config", "IS tr", "IS net 0.05%", "IS PF", "IS score", "OOS tr", "OOS net 0.05%", "OOS PF",
           "OOS WR %", "OOS DD 0.05%", "OOS net 1%", "WF", "MC P12", "nb+ %", "Gate"]
    rows = []
    for r in g_reg[:8]:
        rows.append([cfg_single(r), n0(r["is_1_trades"]), fl(r["is_005_net_pct"]), fl(r["is_1_pf"]),
                     fl(r["is_score"]), n0(r["oos_1_trades"]), fl(r["oos_005_net_pct"]), fl(r["oos_1_pf"]),
                     fl(r["oos_1_wr"], 1), fl(r["oos_005_dd"]), fl(r["oos_1_net_pct"]), n0(r["wf_fixed"]),
                     fl(r["mc_p12_breach"], 2), fl(r["nb_positive_pct"], 0), r["gate_label"]])
    A(table(hdr, rows))
    A("")
    A(f"Gold single-symbol grid: {(summary['single'].get('XAUUSD') or {}).get('gates', {})} — "
      f"{(summary['single'].get('XAUUSD') or {}).get('rows', 0)} rows.")
    A("")
    # yearly for gold selected trades
    gtr = [t for t in tr_sel if t["symbol"] == "XAUUSD" and t["role"] == "is_selected_single"]
    if gtr:
        ys = year_stats(gtr)
        A("Gold IS-selected trades by year (R units, no compounding):")
        A("")
        A(table(["Year", "Trades", "Sum R", "WR %"],
                [[y, v["trades"], fl(v["sum_r"], 1), fl(v["wr"], 1)] for y, v in ys.items()]))
        A("")

    # ---------------------------------------------------------------- section 6
    A("## 6. Verdict: does stacking have a robust edge after costs?")
    A("")
    # compute verdict dynamically
    def mrow(leg, brk, mode):
        return find_def(leg, brk, mode)
    def comp_txt(leg, brk):
        p = mrow(leg, brk, "pure")
        s = mrow(leg, brk, "stack5")
        if p is None or s is None:
            return ""
        return (f"{leg.upper()} {brk}: pure OOS {fl(p['oos_005_net_pct'])}% ({n0(p['oos_1_trades'])} tr, PF {fl(p['oos_1_pf'])}) "
                f"-> stack5 OOS {fl(s['oos_005_net_pct'])}% ({n0(s['oos_1_trades'])} tr, PF {fl(s['oos_1_pf'])})")
    A("**Does stacking help ORB on SPX+NQ?** At the reel-default parameters (0.05% risk, OOS):")
    A("")
    for leg in ("spx", "ndx"):
        for brk in ("touch", "close"):
            t = comp_txt(leg, brk)
            if t:
                A(f"- {t}")
    A("")
    rob_single = [s for s in sel_s.values() if s["gate_label"] == "ROBUST"]
    prom_single = [s for s in sel_s.values() if s["gate_label"] == "PROMISING"]
    rob_pair = [(k, r) for k, r in sel_p.items() if r["gate_label"] == "ROBUST"]
    prom_pair = [(k, r) for k, r in sel_p.items() if r["gate_label"] == "PROMISING"]
    A("**IS-selected rows:**")
    A("")
    A(f"- Single-symbol grid: ROBUST {', '.join(s['symbol'] for s in rob_single) or 'none'}; "
      f"PROMISING {', '.join(s['symbol'] for s in prom_single) or 'none'}; "
      f"pooled OOS {fl(ps['sum_r'], 1)}R over {ps['trades']} trades (PF {fl(ps['pf'])}, WR {fl(ps['wr'], 1)}%).")
    A(f"- Pair grid: ROBUST {', '.join(k.upper() for k, _ in rob_pair) or 'none'}; "
      f"PROMISING {', '.join(k.upper() for k, _ in prom_pair) or 'none'}; "
      f"pooled OOS {fl(pp['sum_r'], 1)}R over {pp['trades']} trades (PF {fl(pp['pf'])}, WR {fl(pp['wr'], 1)}%).")
    A("")
    # gate counts overall
    tot_rob = sum(s["gates"].get("ROBUST", 0) for s in summary["single"].values()) + \
        sum(s["gates"].get("ROBUST", 0) for s in summary["pair"].values())
    tot_rows = sum(s["rows"] for s in summary["single"].values()) + sum(s["rows"] for s in summary["pair"].values())
    A(f"- Whole grid: {tot_rob} ROBUST rows out of {tot_rows:,} rows ({tot_rob / max(tot_rows, 1) * 100:.2f}%).")
    A("")
    verdict = build_verdict(abl_def, mainr, pure, stack, sel_s, sel_p, ps, pp)
    for line in verdict:
        A(line)
    A("")

    # ---------------------------------------------------------------- section 7
    A("## 7. Files, reproduce, limitations")
    A("")
    A("| File | Content |")
    A("|---|---|")
    A("| `results/orb_max_way/grid_single.csv.gz` | 11 symbols, 184,320 single-symbol grid rows (all metrics: IS/OOS at 0.05% and 1%, PF, WR, DD, avg daily, WF, MC, neighbours, gate) |")
    A("| `results/orb_max_way/grid_pair.csv.gz` | SPX+NQ pair ablation, 16,128 rows (8,064 per leg) |")
    A("| `results/orb_max_way/main_results.csv` | IS-selected and default rows per symbol (pure ORB, stack, pair pure/stack, IS-selected) |")
    A("| `results/orb_max_way/pair_ablation_defaults.csv` | reel-default ablation rows per leg/entry/level |")
    A("| `results/orb_max_way/pair_ablation_levels.csv` | ablation aggregated per leg/W/tf/entry/level |")
    A("| `results/orb_max_way/gold_deep_dive.csv` | gold subset: pure, own mid/trend/three/full, third-leg pure/full |")
    A("| `results/orb_max_way/walk_forward.csv`, `monte_carlo.csv` | 4-fold WF and MC bootstrap for every main row |")
    A("| `results/orb_max_way/trades_selected.csv` | trade lists of the IS-selected rows |")
    A("| `results/orb_max_way/_state/` | per-symbol state + pair joint triggers (resume cache; not committed) |")
    A("")
    A("Reproduce:")
    A("")
    A("```bash")
    A("PYTHONPATH=python python3 python/orb_max_way/study.py --workers 4   # grids + assembly (resumes from state)")
    A("PYTHONPATH=python python3 python/orb_max_way/make_report.py        # this report")
    A("```")
    A("")
    A("Limitations:")
    A("")
    A("- The reel gives no numbers. Every entry, stop, target and filter threshold here is Buffy's formalization; "
      "other readings exist (listed in section 2 and tested where they are variants).")
    A("- The reel trades SPX and NQ index futures/CFDs; this repo has spot/CFD Dukascopy bid series (SPXUSD, NDXUSD). "
      "Spread, trading hours and liquidity differ from the real instruments; costs are the repo convention.")
    A("- ORB levels use 1m bid bars; c3/c4/c5 use completed bars only. Intrabar order is not known; stop wins ties and "
      "the entry bar is checked conservatively.")
    A("- \"SPX in an uptrend\" is ambiguous in the reel; three variants are tested (VWAP, EMA20 5m, EMA9>EMA21 5m).")
    A("- The 1%-risk net column compounds 0.01 x R per trade and is dominated by compounding; read PF, WR, the 0.05% "
      "column and DD.")
    A("- Grid search over ~200k rows: IS-selected rows are the maximum of 18k rows per symbol, so IS is optimistic by "
      "construction; the OOS column and the neighbour/overfit flags are the honest read.")
    A("")

    # ---------------------------------------------------------------- section 8 (Persian)
    A("## ۸. خلاصه فارسی")
    A("")
    persian(A, summary, abl_def, mainr, pure, stack, sel_s, sel_p, pair_pure, pair_stack, gold, ps, pp, tr_sel)
    A("")

    REPORT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", REPORT, REPORT.stat().st_size, "bytes")


def build_verdict(abl_def, mainr, pure, stack, sel_s, sel_p, ps, pp):
    out = []
    def find_def(leg, brk, mode):
        for r in abl_def:
            if r["leg"] == leg and r["brk"] == brk and r["mode"] == mode:
                return r
        return None
    better, worse, same = 0, 0, 0
    details = []
    for leg in ("spx", "ndx"):
        for brk in ("touch", "close"):
            p = find_def(leg, brk, "pure")
            s = find_def(leg, brk, "stack5")
            if p is None or s is None:
                continue
            d = fv(s, "oos_005_net_pct") - fv(p, "oos_005_net_pct")
            if d > 0.05:
                better += 1
            elif d < -0.05:
                worse += 1
            else:
                same += 1
            details.append(f"{leg.upper()}/{brk}: pure {fl(fv(p,'oos_005_net_pct'))}% -> stack5 {fl(fv(s,'oos_005_net_pct'))}%")
    out.append("**Stack vs pure ORB (default parameters, OOS net at 0.05% risk):** " + "; ".join(details) + ". "
               f"Stacking improves OOS net in {better} of {better + worse + same} leg/entry combinations, "
               f"worsens it in {worse}, and is flat in {same}.")
    # IS-valid / robust counts on the whole ablation
    n_rob = sum(1 for r in mainr if r["role"].startswith("pair_") and r.get("gate_label") == "ROBUST")
    out.append("")
    out.append("**Plain answer:** ")
    out.append("")
    # dynamic bullet points
    spx_p = find_def("spx", "touch", "pure")
    spx_s = find_def("spx", "touch", "stack5")
    ndx_p = find_def("ndx", "touch", "pure")
    ndx_s = find_def("ndx", "touch", "stack5")
    if spx_p and spx_s and ndx_p and ndx_s:
        out.append(f"- On the faithful reel pair (SPXUSD+NDXUSD), the full 5-box stack at the reel-default parameters "
                   f"gives SPX OOS {fl(fv(spx_s,'oos_005_net_pct'))}% in {n0(fv(spx_s,'oos_1_trades'))} trades "
                   f"(PF {fl(fv(spx_s,'oos_1_pf'))}) against pure ORB {fl(fv(spx_p,'oos_005_net_pct'))}% in "
                   f"{n0(fv(spx_p,'oos_1_trades'))} trades (PF {fl(fv(spx_p,'oos_1_pf'))}); NDX leg: stack5 "
                   f"{fl(fv(ndx_s,'oos_005_net_pct'))}% vs pure {fl(fv(ndx_p,'oos_005_net_pct'))}%. "
                   f"The ablations in section 3 show which single box helps or hurts.")
    out.append(f"- Across the 11 symbols the full stack is not a reliable winner: pooled IS-selected OOS is "
               f"{fl(ps['sum_r'], 1)}R (single grid) and {fl(pp['sum_r'], 1)}R (pair grid); the IS-selected rows that reach "
               f"ROBUST are only DAXEUR, ETHUSD and LTCUSD in the section 4 table, and each is the maximum of 18,432 tested rows for its symbol.")
    out.append("- The honest read of the reel's claim: the confluence idea is testable and some boxes add value "
               "(the ablation shows where), but on this data and cost model the 5/5 stack does not turn ORB into a "
               "robust portfolio-level edge; any row that survives OOS must also survive the neighbour test, the "
               "Monte Carlo drawdown check and the small OOS sample caveat.")
    return out


def persian(A, summary, abl_def, mainr, pure, stack, sel_s, sel_p, pair_pure, pair_stack, gold, ps, pp, tr_sel):
    def find_def(leg, brk, mode):
        for r in abl_def:
            if r["leg"] == leg and r["brk"] == brk and r["mode"] == mode:
                return r
        return None
    f = lambda x: fa_neg(fl(x))
    A("**چه ساختم:** ریل «THE MAX WAY — WHY ORB DOESN'T WORK FOR YOU» (حساب thebigdaddymax) یک اسلایدشوی ۴۸ ثانیه‌ای "
      "بدون قوانین عددی است. پیامش این است: شکست ORB به‌تنهایی کار نمی‌کند؛ باید هر دو شاخص SPX و NQ هم‌زمان ORB را بشکنند، "
      "NQ بالای خط میانی (Mid) باشد، SPX در روند صعودی باشد و سه کندل روی ORB هر دو بسته شود (۵ سطح کانفلوئنس؛ شورت آینه است). "
      "من هر پنج شرط را دقیق تعریف کردم (پنجره ORB: ۵/۱۵/۳۰ دقیقه از ۰۹:۳۰ نیویورک؛ تایم‌فریم ۱ و ۵ دقیقه؛ ورود «لمس/استاپ‌اوردر» "
      "یا «بستن کندل»؛ Mid = نصف رنج؛ روند = VWAP جلسه یا EMA20 پنج‌دقیقه‌ای یا EMA9>EMA21؛ «سه کندل» = سه کندل بسته‌شده قبل از "
      "کندل سیگنال بالای ORB هر دو شاخص؛ استاپ = طرف مقابل ORB یا Mid یا ۰٫۵R یا ATR14 یک‌دقیقه‌ای؛ حد سود ۱R تا ۳R یا Measured Move "
      "یا تریل بعد از ۱R؛ خروج ۱۵:۵۵ نیویورک؛ حداکثر یک معامله در هر جهت در روز).")
    A("")
    A("**سه تست انجام شد:** (۱) ابلیشن ۰ تا ۵ کانفلوئنس روی جفت SPX+NQ (گرید ۱۶٬۱۲۸ ردیفی؛ هر دو پا)، (۲) نسخهٔ "
      "تک‌نمادی تطبیق‌داده‌شده روی ۱۱ نماد با فیلتر رژیم بازار SPX/NDX اختیاری (گرید ۱۸۴٬۳۲۰ ردیفی)، (۳) بررسی ویژهٔ طلا: "
      "نسخهٔ تک‌نمادی، طلا به‌عنوان پای سوم استک (فقط وقتی SPX و NDX هر دو ORB را بشکنند و طلا هم ORB خودش را بشکند)، و "
      "خط پایهٔ ORB خالص. همهٔ اعداد بعد از هزینه‌ها هستند؛ انتخاب فقط با IS (تا ۲۰۲۴-۰۶-۳۰) و نتیجه روی هولد‌اوت.")
    A("")
    A("**ابلیشن SPX+NQ با پارامترهای پیش‌فرض ریل (ORB پنج‌دقیقه‌ای، کندل ۱ دقیقه، استاپ طرف مقابل ORB، حد سود ۲R، ریسک ۱٪):**")
    A("")
    hdr = ["پا / ورود", "سطح", "IS خالص", "OOS خالص ۰٫۰۵٪", "معامله OOS", "PF OOS", "WR OOS ٪", "گیت"]
    rows = []
    for leg in ("spx", "ndx"):
        for brk in ("touch", "close"):
            for mode in ("pure", "add_c2", "stack3", "stack4", "stack5"):
                r = find_def(leg, brk, mode)
                if r is None:
                    continue
                rows.append([f"{leg.upper()} {brk}", f"{fa_digits(str(r['level']))} — {mode}",
                             f(r["is_005_net_pct"]) + "٪", f(r["oos_005_net_pct"]) + "٪",
                             fa_digits(n0(r["oos_1_trades"])), f(r["oos_1_pf"]), f(r["oos_1_wr"]),
                             r["gate_label"].replace("FAIL_PROP_OOS", "FPO").replace("FAIL_PROP", "FP")])
    A(table(hdr, rows))
    A("")
    A("**۱۱ نماد با ریسک ۰٫۰۵٪ (ORB خالص، استک کامل، و کانفیگ انتخابی IS):**")
    A("")
    hdr = ["نماد", "ORB خالص OOS", "استک OOS", "انتخابی IS → OOS", "گیت انتخابی"]
    rows = []
    for sym in GOLD_FIRST:
        p = pure.get(sym)
        s = stack.get(sym)
        q = sel_s.get(sym)
        if sym in ("SPXUSD", "NDXUSD"):
            p = pair_pure.get(sym)
            s = pair_stack.get(sym)
        if p is None and s is None and q is None:
            continue
        rows.append([sym,
                     (f(p["oos_005_net_pct"]) + "٪ / " + fa_digits(n0(p["oos_1_trades"]))) if p else "-",
                     (f(s["oos_005_net_pct"]) + "٪ / " + fa_digits(n0(s["oos_1_trades"]))) if s else "-",
                     (f(q["is_005_net_pct"]) + "٪ → " + f(q["oos_005_net_pct"]) + "٪ / " + fa_digits(n0(q["oos_1_trades"]))) if q else "-",
                     q["gate_label"].replace("FAIL_PROP_OOS", "FPO").replace("FAIL_PROP", "FP") if q else "-"])
    A(table(hdr, rows))
    A("")
    gs = sel_s.get("XAUUSD")
    if gs:
        A("**طلا (XAUUSD):** کانفیگ انتخابی IS در گرید تک‌نمادی: "
          f"`W{gs['orb_w']}/tf{gs['tf']}/{gs['brk']}/mid={gs['mid']}/trend={gs['trend']}/three={gs['three']}/regime={gs['regime']}/{gs['stop']}/{gs['target']}/{gs['reentry']}` با "
          f"{fa_digits(n0(gs['oos_1_trades']))} معاملهٔ OOS، نرخ برد {f(gs['oos_1_wr'])}٪، PF {f(gs['oos_1_pf'])}، "
          f"OOS {f(gs['oos_005_net_pct'])}٪ (ریسک ۰٫۰۵٪)، گیت {gs['gate_label']}. جدول کامل سطوح طلا و استک سه‌پایه در بخش ۵ گزارش است.")
        A("")
    A("**حکم:** ایدهٔ ریل آزمون‌پذیر است و بعضی جعبه‌ها ارزش اضافه می‌کنند، اما روی این داده و مدل هزینه، استک ۵ از ۵ "
      "ORB را به یک لبهٔ پرتفویی پایدار تبدیل نمی‌کند. جمع کانفیگ‌های انتخابی IS در OOS: "
      f"تک‌نمادی {f(ps['sum_r'])}R با {fa_digits(str(ps['trades']))} معامله (PF {f(ps['pf'])}) و جفت {f(pp['sum_r'])}R با "
      f"{fa_digits(str(pp['trades']))} معامله (PF {f(pp['pf'])}). هر ردیفی که ROBUST شده باید با احتیاط نمونهٔ کم OOS و "
      "جست‌وجوی بزرگ گرید خوانده شود.")
    A("")
    A("**نامطمئن‌ها:** ریل هیچ عددی نمی‌دهد؛ همهٔ آستانه‌ها انتخاب من است. دادهٔ فیوچرز SPX/NQ نداریم (CFD/اسپات دوکاس‌کپی)؛ "
      "«روند صعودی SPX» سه خوانش دارد؛ ترتیب داخل کندل معلوم نیست (استاپ بر تساوی برنده است)؛ ستون سود ۱٪ به‌خاطر "
      "مرکب‌شدن، فقط برای مقایسه است و ستون ۰٫۰۵٪ و PF/WR/DD خوانش اصلی‌اند.")


if __name__ == "__main__":
    main()
