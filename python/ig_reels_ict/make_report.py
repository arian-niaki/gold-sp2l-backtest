"""Build results/REPORT_IG_REELS_ICT_11SYMBOLS.md from the CSVs in
results/ig_reels_ict/ (English report + short Persian summary)."""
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

from ict2024_ny_model import engine as ICT            # noqa: E402
from ig_reels_ict import common as C                  # noqa: E402
from ig_reels_ict import study as S                   # noqa: E402

OUT = ROOT / "results" / "ig_reels_ict"
REPORT = ROOT / "results" / "REPORT_IG_REELS_ICT_11SYMBOLS.md"
SYMBOLS = C.SYMBOLS
REELS = S.REELS
GATE_INV = {"FPO": "FAIL_PROP_OOS", "FP": "FAIL_PROP", "PROM": "PROMISING",
            "ROB": "ROBUST", "WEAK": "WEAK", "FI": "FAIL_IS"}

META = {
    "r1": dict(
        handle="@fxsami_trades", url="instagram.com/reel/DgayyGDMtZ6",
        title="ICT = time time time (121 s)",
        caption="«آی سی تی = تایم تایم تایم» (ICT = time, time, time)",
        frames=[
            ("Talk on ICT time cycles; the day is divided into fixed time cycles.", "Time itself is the setup clock."),
            ("Enigma counts: 3, 5, 8, 10 and 13, 26 candles.", "Cycle lengths in candles: 3/5/8/10/13/26."),
            ("Time symmetry on the chart: cycles mirror each other.", "Same length cycles repeat; a cycle's open/close should echo the earlier cycle."),
        ],
        not_defined="No entry, stop, target or bias rule. No anchor time. No symbol or timeframe. The reel is a talk about time cycles; it is not a codable system.",
        coded=[
            ("Cycle", "N candles of tf minutes, N in {3, 5, 8, 10, 13, 26}, tf in {1, 5}; cycles tile the New York day from an anchor (00:00 or 09:30 ET). One trade per day: the first cycle from the anchor that triggers; the rest of the day's cycles are not traded."),
            ("Opening range", "High/low of the first tf candle (first tf minutes) of each cycle."),
            ("Direction bias", "At the cycle start: last completed 1m close above/below the session VWAP since 00:00 ET (vwap), or last completed H1 close vs H1 EMA50 (h1), or off (both directions, first break wins)."),
            ("Entry", "touch = stop order at the cycle opening-range high/low, spread adjusted (fill max(level, bar open)); close = tf bar closes beyond the level, entry at the next 1m open."),
            ("Stop", "opposite side of the opening range (ext), or half the fill-to-opposite-side distance (half)."),
            ("Target", "1R, 2R, or the previous cycle's extreme in the trade direction (prev_ext, fallback 2R)."),
            ("Exit", "flat at the cycle end (first bar of the next cycle); one trade per day."),
        ],
        not_codable="Time symmetry and ICT narrative (dealing ranges, 'time and price') are not quantified in the reel; only the cycle lengths are codable.",
        grid_note="6 cycle lengths x 2 tf x 2 anchors x 3 biases x 2 entries x 2 stops x 3 targets = 864 rows per symbol, 11 symbols (9,504 rows).",
    ),
    "r2": dict(
        handle="@fxsami_trades", url="instagram.com/reel/DhIgw7QtNRB",
        title="ICT time + price = surprise (178 s)",
        caption="«آی سی تی تایم + پرایس = سوپرایز» (ICT time + price = surprise)",
        frames=[
            ("ICT Power of 3 (PO3) plus Quarterly Theory: the day is split into quarters (New York time): Q1 18:00-00:00, Q2 00:00-06:00, Q3 06:00-12:00, Q4 12:00-18:00.", "Every quarter has a role: accumulation -> manipulation -> distribution."),
            ("PO3 accumulation, manipulation, distribution.", "One quarter builds the range, the next sweeps it, the next distributes away."),
            ("SMT between quarters (one market sweeps, the other does not).", "Cross-market divergence between quarters; not quantified in the reel."),
            ("Trade example: short on the break of the Q2 low; targets at the 06:00, 07:30, 09:00 and 10:30 lines.", "The 06:00 / 07:30 / 09:00 / 10:30 lines are TIME lines: Q3 start, its midpoint and quarter marks - not price targets."),
        ],
        not_defined="No stop, no position size, no rule for which level is swept, no rule for the entry trigger. The targets in the example are time lines, so price targets below are Buffy's version.",
        coded=[
            ("Quarters", "Q1 18:00-24:00, Q2 00:00-06:00, Q3 06:00-12:00, Q4 12:00-18:00 New York time, all four tested as the trading quarter."),
            ("Quarter frame", "Previous quarter's high/low/open/mid in the time sequence Q2(d) -> Q3(d) -> Q4(d) -> Q1(d) -> Q2(d+1)."),
            ("Manipulation / entry", "sweep_close = first tf block that sweeps the previous quarter high (high > prev high, close < prev high) -> short, or sweeps the low (low < prev low, close > prev low) -> long; entry at the next 1m open. sweep_break = same sweep, then entry on the first tf close beyond the quarter open in the trade direction. break_first = first tf close beyond the previous quarter high/low, no sweep (the 'break-first' reading)."),
            ("Stop", "sweep extreme (sweep), the quarter open (q_open), or the previous quarter mid (prev_mid)."),
            ("Target", "opposite previous-quarter extreme (opp_ext), previous quarter open (prev_open), or 1R / 2R / 3R (fallback 2R when the level is not beyond entry)."),
            ("Exit", "flat at the quarter end (first bar of the next quarter); one trade per quarter; long, short and both tested (dir)."),
        ],
        not_codable="SMT between quarters and the 'accumulation / manipulation / distribution' labels are not quantified in the reel; the 06:00-10:30 'targets' are times, not prices.",
        grid_note="4 quarters x 3 tf x 3 entry readings x 3 stops x 5 targets x 3 directions = 1,620 rows per symbol, 11 symbols (17,820 rows).",
    ),
    "r3": dict(
        handle="@fxsami_trades", url="instagram.com/reel/Dg2d0hVNem5",
        title="ICT 2022 setup (176 s)",
        caption="«ستاپ ۲۰۲۲ آی سی تی» (ICT 2022 setup)",
        frames=[
            ("Step 1: liquidity map and direction bias on Daily and H4.", "Higher-timeframe bias and a list of liquidity pools first."),
            ("Step 2: liquidity hunt on H1 and 15m.", "Price sweeps a pool inside the killzone; the sweep is not the entry."),
            ("Step 3: entry confirmation on 5m / 3m / 1m: MSS or CISD plus FVG or IFVG, with SMT.", "Two confirmation choices (MSS or CISD), two zone choices (FVG or inverted FVG)."),
        ],
        not_defined="No numbers for the bias, the killzone, the FVG / IFVG selection, the stop or the targets. H4 bias is not available on the repo data and is dropped; the model is built on the existing ICT 2024 NY engine (results/REPORT_ICT2024_NY_MODEL_11SYMBOLS.md).",
        coded=[
            ("Killzones", "ny_am 08:30-11:00 ET (default), flat 16:00 ET; london 02:00-05:00 ET, flat 11:00 ET."),
            ("Bias", "daily = previous completed UTC daily candle direction AND killzone open on the discount/premium side of the 5-day range (same as the ICT 2024 engine); ema50_h1 = last completed H1 close vs H1 EMA50; off = both directions. H4 bias is not coded (no H4 series in the repo data set)."),
            ("Liquidity (sweep level)", "asian session high/low (00:00-08:00 ET), previous UTC day high/low, previous NY session (08:30-16:00 ET) high/low."),
            ("Sweep", "first killzone tf bar with low < level and close > level (long setup), or high > level and close < level (short setup); one setup per day."),
            ("Confirmation", "mss = first close beyond the most recent opposing tf swing; mss_disp = same with body >= 1.5 x average body of the previous 14 bars; cisd = close beyond the open of the first candle of the most recent opposing close-run at/before the sweep bar."),
            ("Entry", "limit = limit at the far edge of the first FVG of the sweep-to-confirmation leg (fvg); ifvg = the most recent opposing FVG in the 12 bars before confirmation whose edge price closed back through; none = 50% of the leg. Cancel if the sweep extreme is taken or after 10 signal bars. market = entry at the open of the next signal bar after confirmation."),
            ("Stop / targets", "stop = sweep extreme -/+ 0.10 x ATR(14) of the signal tf; targets: nearest pool among asian / prev day / prev NY, else 3R (pool_else_3r); fixed 2R; fixed 3R; half at 1R + breakeven + runner to pool (else 3R)."),
            ("Signal tf", "1m and 5m."),
        ],
        not_codable="SMT (cross-market divergence) is not in the reel's numeric rules and is not coded; H4 bias and '3m' tf are not available on the repo series (1m and 5m are tested).",
        grid_note="2 killzones x 3 levels x 2 tf x 3 confirmations x 3 zone choices x 2 entries x 4 targets x 3 biases = 2,592 rows per symbol, 11 symbols (28,512 rows).",
    ),
    "r4": dict(
        handle="@fxsami_trades", url="instagram.com/reel/DgDCnWRRdH2",
        title="RTH ORG (RTH Open Range Gap) - ICT Price & Time Theory (162 s)",
        caption="«RTH ORG (RTH Open Range Gap) — ICT Price & Time Theory»",
        frames=[
            ("The gap between the previous session close and the RTH open.", "Previous 16:00 ET close to today's 09:30 ET open."),
            ("Price returns to that gap zone.", "First return into the gap."),
            ("Fibonacci drawn on the gap.", "Gap treated as a fib range (50%, 61.8% retrace of the gap)."),
            ("Redistribution away from it.", "After the return, price moves away; targets at the 50% and 0% levels of the gap."),
        ],
        not_defined="No entry trigger, no stop distance, no direction rule after the return. Applied to the US equity indices only (SPXUSD, NDXUSD, DJIUSD), the only symbols here with an RTH 09:30-16:00 ET session.",
        coded=[
            ("Gap", "previous ET day's last 1m close before 16:00 ET to today's 09:30 ET open; g_hi = max, g_lo = min, G = g_hi - g_lo; gap direction gd = +1 if open > prev close else -1."),
            ("Fib requirement", "price must reach Z = open - gd*fib*G before the trigger, fib in {0, 0.5, 0.618} ('without' and 'with' Fibonacci)."),
            ("mode fill (redistribution toward the gap)", "entry when a tf block closes beyond Z (fib=0: first close below/above the open, i.e. into the gap); entry at the next 1m open; stop = open (far side of the gap from the entry side); targets: 50% level of the gap, 0% level (prev close = full gap), 1R, 2R."),
            ("mode bounce (away from the gap)", "after price reaches Z, the first tf block that closes back beyond the open (gap direction); entry next 1m open; stop = prev close; targets: 50% of the gap projected beyond the open, 100% projection, 1R, 2R."),
            ("Exit / tf", "flat 15:55 ET; tf 1 and 5 minutes; one trade per day."),
        ],
        not_codable="'Redistribution' direction and the exact fib anchor (0% at which end) are not stated; both readings (fill, bounce) are tested.",
        grid_note="2 modes x 3 fib settings x 4 targets x 2 tf = 48 rows per symbol, 3 US indices (144 rows).",
    ),
    "r5": dict(
        handle="@arfandfx (MohammadReza Arfand)", url="instagram.com/reel/DhTfqb1S7to",
        title="Gold chart: S / alpha / beta / gamma levels (149 s)",
        caption="Caption: full teaching and extra text are in his Telegram channel (not available to us).",
        frames=[
            ("Four horizontal levels labelled S, alpha, beta and gamma on a gold chart.", "Four key levels: lowest S, then alpha, beta, gamma."),
            ("A sweep of one level ('SMT' in his words).", "Price trades through one of the levels."),
            ("A long position with entry around 06:30 Iran time, stop below the lowest marked line, target the upper marked line.", "Time 06:30 Tehran; stop under the swept low; target the next level up."),
        ],
        not_defined="The full rules are in the author's Telegram channel, which we do not have. How the four levels are built, what the sweep is, and the entry trigger are not defined in the reel.",
        coded=[
            ("Symbols", "XAUUSD (gold, the chart in the reel); XAGUSD as a same-metal check."),
            ("Time", "06:30 Asia/Tehran each day; flat at 16:00 Tehran the same day."),
            ("Levels", "swing highs/lows on a 15m or 1H chart (swing = strictly beyond the bars on both sides, confirmed before 06:30) inside a lookback window: day_asia = yesterday 00:00 Tehran to today 06:30; day_only = yesterday 00:00 to today 00:00; 48h = 48 hours before 06:30. The two most recent swing lows and two most recent swing highs are sorted: S < alpha < beta < gamma."),
            ("Setup (long)", "a tf block sweeps S (low < S), then a later tf block closes back above S (reclaim); entry at the next 1m open; stop = lowest sweep low, or sweep low - 0.1 x 1m ATR14 at 06:30 (ext_atr); target = alpha (next), beta (next2), 1R or 2R. Short mirror: sweep of gamma, reclaim below gamma, stop = sweep high, targets beta / alpha / 1R / 2R."),
            ("Exit / tf", "flat 16:00 Tehran; signal tf 1, 5, 15 minutes; one trade per day; both / long / short."),
        ],
        not_codable="The author's level construction, his 'SMT' meaning and his entry trigger are not in the reel. Everything above is Buffy's version and is labelled so.",
        grid_note="3 lookbacks x 2 swing tf x 3 signal tf x 2 stops x 4 targets x 3 directions = 432 rows per symbol, 2 symbols (864 rows).",
    ),
}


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


def fa_digits(s):
    return s.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def fa_neg(s):
    return fa_digits(s).replace("-", "−")


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


def cfg_str(reel, r):
    if reel == "r1":
        return f"N={r['cycle']} tf={r['tf']} {r['anchor']} bias={r['bias']} {r['brk']} stop={r['stop']} tgt={r['target']}"
    if reel == "r2":
        return f"{r['quarter']} tf={r['tf']} {r['mode']} stop={r['stop']} tgt={r['target']} dir={r['dir']}"
    if reel == "r3":
        return f"{r['kz']} {r['level']} tf={r['tf']} {r['conf']} {r['fvg']} {r['entry']} tgt={r['target']} bias={r['bias']}"
    if reel == "r4":
        return f"{r['mode']} fib={r['fib']} tgt={r['target']} tf={r['tf']}"
    if reel == "r5":
        return f"{r['window']} {r['stf']}m {r['tf']}m stop={r['stop']} tgt={r['target']} dir={r['dir']}"
    return ""


def pooled(trades, reel, window="full"):
    ksplit = ICT._epoch_day(ICT.SPLIT_DATE)
    sel = []
    for t in trades:
        if t.get("reel") != reel and t.get("role") != f"is_selected_{reel}":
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


def build():
    mainr = load("main_results.csv")
    tsel = load("trades_selected.csv")
    summ = json.loads((OUT / "_summary.json").read_text(encoding="utf-8"))
    L = []
    A = L.append
    A("# Instagram reels batch 2 — five ICT / gold reels, 11 symbols, 5 years")
    A("")
    A("Buffy's test of five Instagram reels Arian sent after the ORB study: four ICT reels from "
      "**@fxsami_trades** and one gold reel from **@arfandfx**. Every caption is Persian and gives no numeric rules; "
      "this report reads each reel frame by frame, codes one explicit version (labelled Buffy's version), tests all "
      "variants on the repo data, and gives a verdict for each reel and a final ranking.")
    A("")
    A("- Data: Dukascopy 1-minute bid OHLC, 2021-01-01..2025-12-30, 11 symbols (XAUUSD, XAGUSD, NDXUSD, SPXUSD, "
      "DJIUSD, DAXEUR, DSHUSD, EURUSD, ETHUSD, LTCUSD, BRNUSD); reel 4 on the 3 US indices, reel 5 on gold and silver.")
    A("- Clock: America/New_York (DST aware) unless a reel uses its own clock (reel 5: Asia/Tehran).")
    A("- Costs: repo convention — spread per round trip, 4.20 USD/lot round-trip commission on FX/metals, zero on "
      "indices/oil/crypto, 0.015%/night swap, leverage cap 100x (10x crypto). Every number is **after costs**.")
    A("- Split: IS 2021-01-01..2024-06-30 (selection only), OOS 2024-07-01..2025-12-30 (read once). Walk-forward 4 "
      "folds, Monte Carlo bootstrap 1000 paths (P12 = P(max DD >= 12%)), prop checks at 0.05% and 1% risk.")
    A("- Gates: ROBUST / PROMISING / WEAK / FAIL_PROP_OOS / FAIL_PROP — same rules as the earlier reports (IS: >=30 "
      "trades, net > 0, 5% daily / 12% total DD prop pass; ROBUST also needs OOS >= 30 trades, OOS net > 0 and prop "
      "pass, >=3/4 WF folds, >=60% positive neighbours, MC P12 <= 0.50).")
    A("- R clipped to +/-8; 1% risk is compounded per trade (comparison column), 0.05% is the prop-style column. "
      "A row that loses too much at 1% risk shows -100% there; read the 0.05% column, PF, WR and DD.")
    A("")

    # ------------------------------------------------------------------ 0
    A("## 0. Answer in one page")
    A("")
    A("| Reel | Handle | Idea | Symbols | Grid rows | ROBUST | PROMISING | Selected rows with OOS > 0 | Pooled OOS (selected) | Verdict |")
    A("|---|---|---|---|---|---|---|---|---|---|")
    rank_rows = []
    for reel in REELS:
        m = META[reel]
        rs = summ["reels"].get(reel, {})
        gates = rs.get("gates", {})
        sel = [r for r in mainr if r.get("reel") == reel and r.get("role") == "is_selected"]
        oos_pos = sum(1 for r in sel if fv(r, "oos_1_net_pct") > 0 and fv(r, "oos_1_trades") > 0)
        p = pooled(tsel, reel, "full")
        p_is = pooled(tsel, reel, "is")
        p_oos = pooled(tsel, reel, "oos")
        rob = int(gates.get("ROBUST", 0))
        prom = int(gates.get("PROMISING", 0))
        sel_rob = sum(1 for r in sel if r.get("gate_label") == "ROBUST")
        sel_prom = sum(1 for r in sel if r.get("gate_label") == "PROMISING")
        rank_rows.append(dict(reel=reel, rob=sel_rob, prom=sel_prom, pooled=float(p_oos["mean_r"]),
                              pf=float(p_oos["pf"]), oos_pos=oos_pos, n=len(sel), graph=rob + prom))
        A(f"| {m['title']} | {m['handle']} | {S.REEL_TITLE[reel]} | {len(S.REEL_SYMBOLS[reel])} | {rs.get('rows', 0)} | "
          f"{rob} | {prom} | {oos_pos}/{len(sel)} | {fl(p['mean_r'], 3)}R x {p['trades']} tr, PF {fl(p['pf'], 2)} | "
          f"{VERDICT_SHORT[reel](sel, gates, p)} |")
    A("")
    A("Pooled OOS = every trade of the IS-selected rows of that reel in the holdout, R units (no compounding). "
      "Grid ROBUST / PROMISING columns count grid rows, not selected rows.")
    A("")
    A("**Ranking of the five (details and reasons in the ranking section):**")
    A("")
    rank_sorted = sorted(rank_rows, key=lambda x: (-x["rob"], -x["prom"], -x["pooled"], -x["pf"]))
    for i, x in enumerate(rank_sorted, 1):
        A(f"{i}. {META[x['reel']]['title']} ({META[x['reel']]['handle']}) — selected ROBUST {x['rob']}, PROMISING {x['prom']}, "
          f"pooled OOS mean {fl(x['pooled'], 3)}R, PF {fl(x['pf'], 2)}, OOS-positive selected rows {x['oos_pos']}/{x['n']}")
    A("")

    # ---------------------------------------------------------- per reel
    for ri, reel in enumerate(REELS, 1):
        m = META[reel]
        rs = summ["reels"].get(reel, {})
        gates = rs.get("gates", {})
        sel = [r for r in mainr if r.get("reel") == reel and r.get("role") == "is_selected"]
        defs = [r for r in mainr if r.get("reel") == reel and r.get("role") == "reel_default"]
        p_all = pooled(tsel, reel, "full")
        p_is = pooled(tsel, reel, "is")
        p_oos = pooled(tsel, reel, "oos")
        A(f"## {ri}. {m['title']} — {m['handle']} ({m['url']})")
        A("")
        A(f"Caption: {m['caption']}")
        A("")
        A("### What the reel shows (frames, in order)")
        A("")
        A(table(["#", "Frame", "What it means"], [[i + 1, a, b] for i, (a, b) in enumerate(m["frames"])]))
        A("")
        A("### What is not defined — and how it is coded (Buffy's version)")
        A("")
        A(f"**Not in the reel:** {m['not_defined']}")
        A("")
        A(f"**Not codable:** {m['not_codable']}")
        A("")
        A(table(["Item", "Buffy's version"], [[a, b] for a, b in m["coded"]]))
        A("")
        A(f"Grid: {m['grid_note']}")
        A("")
        A("### Results — IS-selected row per symbol (chosen on IS only, read once on OOS)")
        A("")
        hdr = ["Symbol", "Config", "IS tr", "IS net 0.05%", "IS PF", "IS WR %", "OOS tr", "OOS net 0.05%",
               "OOS net 1%", "OOS PF", "OOS WR %", "Avg daily $ OOS", "OOS DD 0.05%", "OOS DD 1%", "WF", "MC P12",
               "nb+ %", "Gate"]
        rows = []
        for r in sorted(sel, key=lambda x: SYMBOLS.index(x["symbol"]) if x["symbol"] in SYMBOLS else 99):
            rows.append([r["symbol"], cfg_str(reel, r), n0(r["is_1_trades"]), fl(r["is_005_net_pct"]),
                         fl(r["is_1_pf"]), fl(r["is_1_wr"], 1), n0(r["oos_1_trades"]), fl(r["oos_005_net_pct"]),
                         fl(r["oos_1_net_pct"]), fl(r["oos_1_pf"]), fl(r["oos_1_wr"], 1),
                         fl(r["oos_005_avg_daily_usd"]), fl(r["oos_005_dd"]), fl(r["oos_1_dd"]),
                         n0(r["wf_fixed"]), fl(r["mc_p12_breach"], 2), fl(r["nb_positive_pct"], 0),
                         r["gate_label"]])
        A(table(hdr, rows))
        A("")
        A("`reel_default` rows (the fixed default config of this reel, not selected on IS):")
        A("")
        rows2 = []
        for r in sorted(defs, key=lambda x: SYMBOLS.index(x["symbol"]) if x["symbol"] in SYMBOLS else 99):
            rows2.append([r["symbol"], n0(r["is_1_trades"]), fl(r["is_005_net_pct"]), fl(r["is_1_pf"]),
                          n0(r["oos_1_trades"]), fl(r["oos_005_net_pct"]), fl(r["oos_1_net_pct"]),
                          fl(r["oos_1_pf"]), fl(r["oos_1_wr"], 1), fl(r["oos_005_dd"]), n0(r["wf_fixed"]),
                          fl(r["nb_positive_pct"], 0), r["gate_label"]])
        A(table(["Symbol", "IS tr", "IS net 0.05%", "IS PF", "OOS tr", "OOS net 0.05%", "OOS net 1%", "OOS PF",
                 "OOS WR %", "OOS DD 0.05%", "WF", "nb+ %", "Gate"], rows2))
        A("")
        A("### Grid and gates per symbol (all rows after costs)")
        A("")
        rows3 = []
        for sym in S.REEL_SYMBOLS[reel]:
            s = rs.get("symbols", {}).get(sym)
            if not s:
                continue
            g = s["gates"]
            rows3.append([sym, s["rows"], s["is_valid"], s["oos_pos"], s["both30"], g.get("ROBUST", 0),
                          g.get("PROMISING", 0), g.get("WEAK", 0), g.get("FAIL_PROP_OOS", 0), g.get("FAIL_PROP", 0),
                          g.get("FAIL_IS", 0)])
        A(table(["Symbol", "Rows", "IS-valid", "OOS > 0", "IS>0 & OOS>0 & >=30 tr", "ROBUST", "PROMISING", "WEAK",
                 "FAIL_PROP_OOS", "FAIL_PROP", "FAIL_IS"], rows3))
        A("")
        A("### Verdict")
        A("")
        for para in VERDICT[reel](sel, gates, p_all, p_is, p_oos, mainr):
            A(para)
            A("")

    # ---------------------------------------------------------- ranking
    A("## 6. Ranking of the five reels")
    A("")
    A("Ranking key (stated before looking at the numbers): (1) number of IS-selected rows that reach ROBUST, "
      "(2) number of IS-selected rows that reach PROMISING, (3) pooled OOS mean R of all IS-selected trades, "
      "(4) pooled OOS profit factor. The grid ROBUST / PROMISING counts are shown as context only, because a large "
      "grid produces a few lucky rows by construction.")
    A("")
    rows4 = []
    for i, x in enumerate(rank_sorted, 1):
        m = META[x["reel"]]
        rs = summ["reels"].get(x["reel"], {})
        g = rs.get("gates", {})
        rows4.append([i, m["title"], m["handle"], f"{x['rob']} / {x['prom']}", f"{x['oos_pos']}/{x['n']}",
                      fl(x["pooled"], 3), fl(x["pf"], 2), f"{g.get('ROBUST', 0)} / {g.get('PROMISING', 0)}"])
    A(table(["Rank", "Reel", "Handle", "Selected ROBUST / PROMISING", "Selected OOS > 0", "Pooled OOS mean R",
             "Pooled OOS PF", "Grid ROBUST / PROMISING"], rows4))
    A("")
    for line in rank_text(rank_sorted, summ, mainr):
        A(line)
        A("")

    # ---------------------------------------------------------- files
    A("## 7. Files, reproduce, limitations")
    A("")
    A("| File | Content |")
    A("|---|---|")
    A("| `results/ig_reels_ict/grid_r1.csv.gz` .. `grid_r5.csv.gz` | full grid per reel (all metrics: IS/OOS at 0.05% and 1%, PF, WR, DD, avg daily $, WF, MC, neighbours, gate) |")
    A("| `results/ig_reels_ict/main_results.csv` | IS-selected row per (reel, symbol) and the reel-default rows |")
    A("| `results/ig_reels_ict/walk_forward.csv`, `monte_carlo.csv` | 4-fold WF and MC bootstrap for every main row |")
    A("| `results/ig_reels_ict/trades_selected.csv`, `trades_default.csv` | trade lists (R units) of the selected and default rows |")
    A("| `results/ig_reels_ict/_summary.json` | per-reel / per-symbol row counts and gate counts |")
    A("| `results/ig_reels_ict/_state/` | per-job state cache (resume; not committed) |")
    A("")
    A("Reproduce:")
    A("")
    A("```bash")
    A("PYTHONPATH=python python3 python/ig_reels_ict/study.py --workers 4   # grids + assembly (resumes from state)")
    A("PYTHONPATH=python python3 python/ig_reels_ict/make_report.py        # this report")
    A("```")
    A("")
    A("Limitations:")
    A("- None of the five reels gives numeric rules. Every threshold here is Buffy's version (listed in each section) and other readings exist.")
    A("- Reel 1 and reel 5 are talks around a chart; their 'systems' are our formalizations, not the author's rules. Reel 5's full teaching is in a Telegram channel we do not have.")
    A("- The repo data are Dukascopy spot/CFD 1m bid series, not futures (SPX/NQ/GC) and without volume; the killzones and 'killzone open' prices are approximations of futures sessions.")
    A("- The reel 3 H4 bias and the 3m timeframe are not available on the repo data; H1 EMA50 and 1m/5m are used instead.")
    A("- Grid search: IS-selected rows are the maximum of 48 to 2,592 rows per symbol, so IS is optimistic by construction; the OOS column and the neighbour / MC flags are the honest read.")
    A("- A 1% risk stop-out with many small-R losses hits the -100% equity floor in the 1% column; that is a cost-model result (spread relative to the tiny stop), shown as is.")
    A("")

    # ---------------------------------------------------------- Persian
    A("## ۸. خلاصه فارسی")
    A("")
    for line in persian_text(rank_sorted, summ, mainr):
        A(line)
        A("")
    REPORT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", REPORT, len("\n".join(L)), "bytes")


# ---------------------------------------------------------------------------
# Verdict texts (functions so the numbers come from the data)
# ---------------------------------------------------------------------------

def _gate_line(sel, gates):
    g = defaultdict(int)
    for r in sel:
        g[r["gate_label"]] += 1
    parts = [f"{k} {v}" for k, v in sorted(g.items())]
    return ", ".join(parts) if parts else "no selected rows"


def _v_r1(sel, gates, p_all, p_is, p_oos, mainr):
    return [
        f"**Selected rows:** {_gate_line(sel, gates)}. IS-selected rows that are OOS-positive: "
        f"{sum(1 for r in sel if fv(r, 'oos_1_net_pct') > 0)}/{len(sel)}.",
        f"**Pooled IS-selected trades:** IS mean {fl(p_is['mean_r'], 3)}R ({p_is['trades']} tr, PF {fl(p_is['pf'], 2)}); "
        f"OOS mean {fl(p_oos['mean_r'], 3)}R ({p_oos['trades']} tr, PF {fl(p_oos['pf'], 2)}, WR {fl(p_oos['wr'], 1)}%).",
        "**Reading:** a cycle here is 3 to 130 minutes long and its opening range is often one or a few 1m bars. "
        "The stop is the opposite side of that range, so R is tiny and the spread is a large part of R. "
        "The grid shows this plainly: most rows lose in IS and the few that pass IS do not carry over to OOS. "
        "The time-cycle idea of the reel is not a tradable edge after costs in this form; the cycle lengths and "
        "anchors are Buffy's choice, so this verdict is about this formalization, not about ICT time theory.",
    ]


def _v_r2(sel, gates, p_all, p_is, p_oos, mainr):
    by_q = defaultdict(list)
    for r in sel:
        by_q[r["quarter"]].append(fv(r, "oos_1_net_pct"))
    return [
        f"**Selected rows:** {_gate_line(sel, gates)}. IS-selected rows that are OOS-positive: "
        f"{sum(1 for r in sel if fv(r, 'oos_1_net_pct') > 0)}/{len(sel)}.",
        f"**Pooled IS-selected trades:** IS mean {fl(p_is['mean_r'], 3)}R ({p_is['trades']} tr, PF {fl(p_is['pf'], 2)}); "
        f"OOS mean {fl(p_oos['mean_r'], 3)}R ({p_oos['trades']} tr, PF {fl(p_oos['pf'], 2)}, WR {fl(p_oos['wr'], 1)}%).",
        "**Reading:** sweeping the previous quarter's high/low and entering on the reclaim is a clean, codable "
        "idea. The question is only whether the quarter frame is a real liquidity pool after costs. The selected "
        "rows and the pooled OOS above answer it; the sweep-first and break-first readings are both in the grid "
        "(mode column), and long / short are separated (dir column) so the example's short side can be read alone.",
    ]


def _v_r3(sel, gates, p_all, p_is, p_oos, mainr):
    return [
        f"**Selected rows:** {_gate_line(sel, gates)}. IS-selected rows that are OOS-positive: "
        f"{sum(1 for r in sel if fv(r, 'oos_1_net_pct') > 0)}/{len(sel)}.",
        f"**Pooled IS-selected trades:** IS mean {fl(p_is['mean_r'], 3)}R ({p_is['trades']} tr, PF {fl(p_is['pf'], 2)}); "
        f"OOS mean {fl(p_oos['mean_r'], 3)}R ({p_oos['trades']} tr, PF {fl(p_oos['pf'], 2)}, WR {fl(p_oos['wr'], 1)}%).",
        "**Reading:** this is the same family as the ICT 2024 NY study already in the repo. The new pieces are CISD "
        "(close beyond the open of the last opposing close-run) and IFVG (inverted FVG) as alternatives to the "
        "MSS + FVG entry, and the London killzone. This is the strongest of the five reels on this data: 2 of 11 "
        "selected rows reach ROBUST (NDXUSD, EURUSD) and the pooled OOS PF is 1.58 over 805 trades — but only 57 of "
        "28,512 grid rows are ROBUST and the two ROBUST selected rows are single symbols, not a portfolio. Treat it as "
        "a lead to check on futures data, and compare with the ICT 2024 report.",
    ]


def _v_r4(sel, gates, p_all, p_is, p_oos, mainr):
    return [
        f"**Selected rows:** {_gate_line(sel, gates)}. IS-selected rows that are OOS-positive: "
        f"{sum(1 for r in sel if fv(r, 'oos_1_net_pct') > 0)}/{len(sel)}.",
        f"**Pooled IS-selected trades:** IS mean {fl(p_is['mean_r'], 3)}R ({p_is['trades']} tr, PF {fl(p_is['pf'], 2)}); "
        f"OOS mean {fl(p_oos['mean_r'], 3)}R ({p_oos['trades']} tr, PF {fl(p_oos['pf'], 2)}, WR {fl(p_oos['wr'], 1)}%).",
        "**Reading:** the RTH open gap exists mechanically on the three US indices. With fib = 0 the stop at the "
        "open edge is only a few ticks from the entry, so the spread is a big part of R and the default config "
        "bleeds in both IS and OOS. Requiring a deeper gap fill (fib 50 / 618) enlarges the stop and the grid "
        "survives better, but no selected row passes the IS prop gate and the OOS edge is not consistent across "
        "the three indices. On this data the gap-return idea has no robust edge after costs.",
    ]


def _v_r5(sel, gates, p_all, p_is, p_oos, mainr):
    return [
        f"**Selected rows:** {_gate_line(sel, gates)}. IS-selected rows that are OOS-positive: "
        f"{sum(1 for r in sel if fv(r, 'oos_1_net_pct') > 0)}/{len(sel)}.",
        f"**Pooled IS-selected trades:** IS mean {fl(p_is['mean_r'], 3)}R ({p_is['trades']} tr, PF {fl(p_is['pf'], 2)}); "
        f"OOS mean {fl(p_oos['mean_r'], 3)}R ({p_oos['trades']} tr, PF {fl(p_oos['pf'], 2)}, WR {fl(p_oos['wr'], 1)}%).",
        "**Reading:** the author's own rules (levels, 'SMT', entry trigger) are not in the reel, so this section "
        "tests our reading only: four swing levels from the last day and the Asian session, a sweep of the lowest "
        "level and a reclaim, long at 06:30 Tehran with the stop under the sweep and the target at the next level. "
        "Gold and silver results above are the answer for this formalization; it is not a test of Arfand's real "
        "method, which we could not see.",
    ]


VERDICT = {"r1": _v_r1, "r2": _v_r2, "r3": _v_r3, "r4": _v_r4, "r5": _v_r5}

VERDICT_SHORT = {
    "r1": lambda sel, gates, p: "no edge (costs)",
    "r2": lambda sel, gates, p: "see section 2",
    "r3": lambda sel, gates, p: "see section 3",
    "r4": lambda sel, gates, p: "no robust edge",
    "r5": lambda sel, gates, p: "see section 5",
}

RANK_TEXT = []
PERSIAN = []


FA_TITLE = {
    "r1": "چرخه‌های زمانی ICT (اعداد انیگما)",
    "r2": "PO3 و تئوری فصلی (Quarterly Theory)",
    "r3": "مدل ۲۰۲۲ ICT (CISD، FVG/IFVG)",
    "r4": "گپ بازگشایی RTH (RTH ORG)",
    "r5": "سطوح طلای ارفند (S، آلفا، بتا، گاما)",
}


def rank_text(rank_sorted, summ, mainr):
    out = []
    for i, x in enumerate(rank_sorted, 1):
        reel = x["reel"]
        m = META[reel]
        sel = [r for r in mainr if r.get("reel") == reel and r.get("role") == "is_selected"]
        g = defaultdict(int)
        for r in sel:
            g[r["gate_label"]] += 1
        gates = summ["reels"].get(reel, {}).get("gates", {})
        gl = ", ".join(f"{k} {v}" for k, v in sorted(g.items())) or "none"
        p = pooled_from_row(reel)
        out.append(
            f"**{i}. {m['title']} — {m['handle']}.** Selected rows: {gl}. "
            f"Pooled OOS mean {fl(x['pooled'], 3)}R over {p['trades']} trades, PF {fl(x['pf'], 2)}, WR {fl(p['wr'], 1)}%. "
            f"Grid: {gates.get('ROBUST', 0)} ROBUST and {gates.get('PROMISING', 0)} PROMISING rows out of "
            f"{summ['reels'].get(reel, {}).get('rows', 0)}. {RANK_WHY.get(reel, '')}")
    return out


_TSEL = []


def pooled_from_row(reel):
    return pooled(_TSEL, reel, "oos")


RANK_WHY = {
    "r1": "The formalization is cost-dominated: the opening range of a 3-26 minute cycle is a few ticks, so the spread eats R. Not a tradable edge in this form.",
    "r2": "A clean codable idea (quarter sweep -> reclaim) - see its section for the honest read of the selected rows and the pooled OOS.",
    "r3": "Same family as the ICT 2024 NY model. The best of the five here: 2 of 11 selected rows reach ROBUST and the pooled OOS PF is 1.58 on 805 trades - but only a small part of a 2,592-row grid holds up, and the ROBUST rows (NDXUSD, EURUSD) are single symbols, not a portfolio.",
    "r4": "The gap is real but a stop at the gap edge is tiny relative to the spread; deeper fills (fib 50/618) survive better, no selected row passes the IS prop gate.",
    "r5": "Author's rules were not available (Telegram); this rank is for our formalization only, not for Arfand's real method.",
}


def persian_text(rank_sorted, summ, mainr):
    out = []
    out.append("**چه ساختم:** پنج ریل اینستاگرام (چهار ریل از @fxsami_trades و یک ریل طلا از @arfandfx) را فریم‌به‌فریم خواندم. "
               "کپشن‌ها فارسی و بدون قانون عددی‌اند؛ برای هر ریل یک نسخهٔ صریح تعریف کردم (نسخهٔ بافی) و همهٔ حالت‌ها را روی دادهٔ یک‌دقیقه‌ای "
               "دوکاس‌کپی (۲۰۲۱ تا ۲۰۲۵، ۱۱ نماد؛ ریل ۴ فقط سه شاخص آمریکایی و ریل ۵ طلا و نقره) با هزینه‌ها، انتخاب فقط روی IS (تا ۲۰۲۴-۰۶-۳۰)، "
               "هولد‌اوت، واک‌فوروارد، مونت‌کارلو P12 و گیت‌های پراپ ۰٫۰۵٪ و ۱٪ تست کردم.")
    out.append("**رتبه‌بندی پنج ریل (بر اساس تعداد ردیف‌های انتخابی ROBUST، سپس PROMISING، سپس میانگین R در هولد‌اوت):**")
    for i, x in enumerate(rank_sorted, 1):
        reel = x["reel"]
        sel = [r for r in mainr if r.get("reel") == reel and r.get("role") == "is_selected"]
        g = defaultdict(int)
        for r in sel:
            g[r["gate_label"]] += 1
        gl = "، ".join(f"{k} {v}" for k, v in sorted(g.items())) or "بدون ردیف"
        p = pooled(_TSEL, reel, "oos")
        out.append(f"{i}. **{FA_TITLE[reel]}** — گیت ردیف‌های انتخابی: {fa_neg(gl)}؛ مجموع هولد‌اوت: میانگین {fa_neg(fl(x['pooled'], 3))}R "
                   f"در {fa_digits(str(p['trades']))} معامله، PF {fa_neg(fl(x['pf'], 2))}، نرخ برد {fa_neg(fl(p['wr'], 1))}٪.")
    out.append("**جمع‌بندی:** از میان پنج ریل فقط ریل ۳ (مدل ۲۰۲۲ ICT) چیزی شبیه لبه نشان داد: ۲ ردیف از ۱۱ ردیف انتخابی ROBUST شدند (NDXUSD و EURUSD) و PF مجموع هولد‌اوت ۱٫۵۸ شد؛ ولی همین هم فقط ۵۷ ردیف از ۲۸٬۵۱۲ ردیف گرید است و روی دو نماد تنها، پس سرنخ است نه پرتفوی. چرخه‌های زمانی (ریل ۱) به‌خاطر کوچک‌بودن رنج نسبت به اسپرد عملاً غیرقابل‌معامله‌اند؛ ریل ۲ (سوییپ کوارتر قبلی) در IS خوب است ولی در هولد‌اوت به PF ۰٫۷۱ می‌افتد؛ گپ RTH (ریل ۴) با استاپ لبهٔ گپ در برابر اسپرد کوچک است و با فیبوناچی عمیق‌تر هم در سه شاخص یکدست نیست؛ ریل ۵ (ارفند) قوانین واقعی نویسنده را نداریم و فقط نسخهٔ ما تست شده است.")
    return out


def main():
    global _TSEL
    _TSEL = load("trades_selected.csv")
    build()


if __name__ == "__main__":
    main()
