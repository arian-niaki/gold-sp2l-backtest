"""Build results/REPORT_IG_REELS_VWAP_11SYMBOLS.md from the CSVs in
results/ig_reels_vwap/ (English report + Persian summary)."""
from __future__ import annotations

import csv
import gzip
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

THIS = Path(__file__).resolve()
ROOT = THIS.parents[2]
sys.path.insert(0, str(ROOT / "python"))

from ict2024_ny_model import engine as ICT  # noqa: E402
from ig_reels_vwap import engine as E        # noqa: E402

OUT = ROOT / "results" / "ig_reels_vwap"
REPORT = ROOT / "results" / "REPORT_IG_REELS_VWAP_11SYMBOLS.md"
SYMBOLS = [s["symbol"] for s in E.ORB.SYMBOLS]
GATE_INV = {"FPO": "FAIL_PROP_OOS", "FP": "FAIL_PROP", "PROM": "PROMISING",
            "ROB": "ROBUST", "WEAK": "WEAK", "FI": "FAIL_IS"}
FLAG_INV = {"SF": "SIGN_FLIP", "WF<=1": "WF_LE_1_OF_4", "MC>50": "MC_P12_GT_50",
            "TR<30": "OOS_TRADES_LT_30", "PROP": "OOS_PROP_FAIL", "DD>=12": "OOS_DD_GE_12"}


def load(name, gz=False):
    p = OUT / name
    if not p.exists():
        return []
    if gz:
        with gzip.open(p, "rt", newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    with open(p, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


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
        return str(int(float(x)))
    except (TypeError, ValueError):
        return str(x)


def fa_digits(s: str) -> str:
    return s.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def fa_neg(s: str) -> str:
    return fa_digits(s).replace("-", "−")


def agg(trades, window="full"):
    ksplit = ICT._epoch_day(ICT.SPLIT_DATE)
    sel = []
    for t in trades:
        d = ICT._epoch_day(t["exit_date"])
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
                wr=wins / n * 100.0,
                pf=(pos / neg if neg > 0 else 999.0 if pos > 0 else 0.0),
                net_005_pct=sum(sel) * E.RISK_MAIN * 100.0,
                net_10_pct=sum(sel) * E.RISK_10 * 100.0)


def year_stats(trades):
    out = defaultdict(lambda: [0, 0.0, 0, 0.0])
    for t in trades:
        y = str(t["exit_date"])[:4]
        r = float(t["r"])
        out[y][0] += 1
        out[y][1] += r
        if r > 0:
            out[y][2] += 1
            out[y][3] += r
    res = {}
    for y in sorted(out):
        n, tot, w, gp = out[y]
        res[y] = dict(trades=n, total_r=tot, wr=w / n * 100.0 if n else 0.0)
    return res


def cfg_str(r):
    keys = ["anchor", "k", "entry", "dist", "tp", "stop", "tod", "rsi7", "cap"]
    if r.get("reel") == "R2":
        keys = ["anchor", "k", "side", "dist", "tp", "stop", "filters", "cap"]
    return "/".join(str(r.get(k, "")) for k in keys)


def main() -> None:
    summary = json.loads((OUT / "_summary.json").read_text(encoding="utf-8"))
    mainr = load("main_results.csv")
    sel = {(r["reel"], r["symbol"]): r for r in mainr if r["role"] == "is_selected"}
    cap = {(r["reel"], r["symbol"]): r for r in mainr if r["role"] == "caption"}
    tr_sel = load("trades_selected.csv")
    tr_cap = load("trades_caption.csv")
    tf_rows = load("tf_check.csv")
    sens = load("eurusd_sensitivity.csv")
    grid = {"R1": load("grid_reel1.csv.gz", gz=True), "R2": load("grid_reel2.csv.gz", gz=True)}
    for reel in ("R1", "R2"):
        for r in grid[reel]:
            r["gate_label"] = GATE_INV.get(r["gate_label"], r["gate_label"])
            r["overfit_flags"] = ";".join(FLAG_INV.get(x, x) for x in r["overfit_flags"].split(",") if x)
    g1, g2 = grid["R1"], grid["R2"]
    e1 = [r for r in g1 if r["symbol"] == "EURUSD"]
    e2 = [r for r in g2 if r["symbol"] == "EURUSD"]

    def tr_of(reel, role, sym=None):
        src = tr_sel if role == "is_selected" else tr_cap
        return [t for t in src if t["reel"] == reel and (sym is None or t["symbol"] == sym)
                and t["role"] == f"{role}_{reel}"]

    A = []
    W = A.append

    W("# Instagram Reels: VWAP Mean-Reversion on 11 Symbols, 5 Years — Buffy's Coded Version of Two hengyanquant Reels")
    W("")
    W("**The sources are two Instagram reels, not a rule sheet or code.** "
      "Reel 1: instagram.com/reel/DhNWnsHu33N (hengyanquant, Dec 21 2026). Reel 2: instagram.com/reel/DhXnOW7Mz2C "
      "(hengyanquant, Dec 25 2026). Both captions describe a VWAP mean-reversion system on **Euro FX (6E) futures, "
      "1-minute chart, VWAP anchored in Chicago time, standard-deviation bands, band1 multiplier k = 0.75**. "
      "Reel 1 gives no exact entry trigger; Reel 2 lists the rules as text. Everything numeric or ambiguous below is "
      "**Buffy's precise version of the posted rules**, fixed before the holdout was read, run on the repo's 11 symbols, "
      "5 years of Dukascopy 1-minute bid data, same costs, same IS/OOS split, same walk-forward, Monte Carlo and SGB "
      "prop checks and same ROBUST/PROMISING gates as the earlier reports.")
    W("")
    W("**Data mismatch, stated plainly: these reels are about 6E futures; this repo has no 6E data.** The EURUSD series "
      "here is Dukascopy **spot EURUSD** 1-minute bid OHLC (no volume). 6E futures trade in the same hours, but the "
      "price series, spreads, tick value and session volume differ. The VWAP here is therefore the cumulative "
      "equal-weight typical price (H+L+C)/3 since the anchor (no volume is available), and the band width is the "
      "population standard deviation of those same typical prices since the anchor. Tick distances use the real 6E tick "
      "0.00005 for EURUSD (40 ticks = 20 pips).")
    W("")

    # ------------------------------------------------------------------ 0
    W("## 0. Scope, data, assumptions and headline")
    W("")
    W("- **Data:** Dukascopy 1-minute bid OHLC, 2021-01-01..2025-12-30, 11 symbols (NDXUSD, DJIUSD, SPXUSD, DAXEUR, "
      "EURUSD, XAUUSD, XAGUSD, BRNUSD, ETHUSD, LTCUSD, DSHUSD).")
    W("- **Clock:** America/Chicago (CT), DST aware. Day boundary 00:00 CT for the VWAP reset, the daily RSI(2) and the "
      "1-trade-per-day cap; flat at 16:00 CT; entry timestamps/trade P&L booked on the UTC date as in the earlier "
      "studies. Signal time frame: 1m (the reels are 1-minute charts); 5m and 15m are checked separately for the chosen "
      "configs (section 5.4).")
    W("- **VWAP and bands:** anchored VWAP = cumulative mean of (H+L+C)/3 over the elapsed bars since the anchor "
      "(02:00 CT or 03:00 CT, reset each CT day; at least 5 elapsed bars required); sigma = population SD of the same "
      "typical prices since the anchor; band1 = VWAP +/- k x sigma, band2 = VWAP +/- 2k x sigma. Only elapsed bars are "
      "used (no look-ahead).")
    W("- **Execution:** entry at the close of the closed signal bar; stop/target/time checks on 1m bars from the next "
      "1m bar; stop wins a tie inside a bar; a gap through the stop or target fills at the bar open; flat at the open "
      "of the 16:00 CT bar (or at the 30/60-minute time stop where used). **One position at a time**: a signal that "
      "arrives while a trade is open is ignored. The `one_per_day` variant also blocks any second entry on the same CT "
      "day.")
    W("- **Account and sizing:** $10,000, risk per trade 0.05% (main tables) with 1% beside it; units = risk / stop "
      "distance, leverage cap 100x (10x crypto). R clipped to +/-8R.")
    W("- **Costs (repo convention, `BE._costs`):** full spread per round trip, 4.20 USD/lot round trip commission on FX "
      "and metals (EURUSD, XAUUSD, XAGUSD), zero commission on indices, oil and crypto, swap 0.015% of notional per "
      "calendar night held.")
    W("- **Split:** IS 2021-01-01..2024-06-30 (1277 days), locked holdout 2024-07-01..2025-12-30 (548 days). The "
      "IS-best row per (reel, symbol) is selected on IS only and its OOS is then read; the full grid is reported anyway.")
    W("- **Robustness per row:** IS and OOS Net Profit, PF, WR, Max DD, worst day, trades, Avg Daily Profit; "
      "walk-forward 4 fixed folds (2022H2, 2023H1, 2023H2, 2024H1; 1% risk); Monte Carlo 1000 resamples (bootstrap of "
      "the full-sample trade R sequence at 1% compounding; P12 = share of paths with max DD >= 12%), computed for rows "
      "that pass the IS-valid bar and are OOS-positive with OOS trades (the only rows where it can change the gate); "
      "neighbour stability (share of the one-step grid neighbours that are OOS-positive); overfitting flags; SGB prop "
      "checks (daily loss < 5%, total loss < 12%, under-30-second profit <= 160 USD).")
    W("- **Gates (same as earlier reports):** IS-valid = >= 30 IS trades + IS net > 0 + IS prop pass; **ROBUST** = "
      "IS-valid, OOS net > 0, >= 30 OOS trades, OOS prop pass, WF >= 3/4, neighbour stability on, MC P12 <= 0.50; "
      "**PROMISING** = same OOS bar with WF >= 2/4 or stability on; WEAK / FAIL_PROP_OOS / FAIL_IS / FAIL_PROP otherwise.")
    W("")

    # headline numbers
    def cnt(main_dict, reel, key):
        return sum(1 for (rr, sym), r in main_dict.items() if rr == reel and r[key] == "True")

    r1s, r2s = summary["R1"], summary["R2"]
    W("### Headline")
    W("")
    W(f"- **Grids:** Reel 1 = 2 anchors x 5 k x 3 entries x 2 distances x 3 TPs x 7 stops x 3 time windows x 2 RSI(7) "
      f"x 2 caps = **15,120 rows per symbol**, 11 symbols = **{r1s['rows']:,} rows** (`grid_reel1.csv.gz`). "
      f"Reel 2 = 5 k x 3 sides x 3 distances x 3 TPs x 8 stops x 6 filter sets x 2 caps = **12,960 rows per symbol**, "
      f"11 symbols = **{r2s['rows']:,} rows** (`grid_reel2.csv.gz`).")
    W(f"- **Full-grid gates, Reel 1:** ROBUST {r1s['gates'].get('ROBUST',0)}, PROMISING {r1s['gates'].get('PROMISING',0)}, "
      f"WEAK {r1s['gates'].get('WEAK',0)}, FAIL_PROP_OOS {r1s['gates'].get('FAIL_PROP_OOS',0)}, "
      f"FAIL_PROP {r1s['gates'].get('FAIL_PROP',0)}; IS-valid {r1s['is_valid']}, OOS-positive {r1s['oos_pos']}, "
      f"IS-valid & OOS+ & >= 30 OOS trades {r1s['both_pos30']}.")
    W(f"- **Full-grid gates, Reel 2:** ROBUST {r2s['gates'].get('ROBUST',0)}, PROMISING {r2s['gates'].get('PROMISING',0)}, "
      f"WEAK {r2s['gates'].get('WEAK',0)}, FAIL_PROP_OOS {r2s['gates'].get('FAIL_PROP_OOS',0)}, "
      f"FAIL_PROP {r2s['gates'].get('FAIL_PROP',0)}; IS-valid {r2s['is_valid']}, OOS-positive {r2s['oos_pos']}, "
      f"IS-valid & OOS+ & >= 30 OOS trades {r2s['both_pos30']}.")

    # EURUSD caption rows
    c1, c2 = cap[("R1", "EURUSD")], cap[("R2", "EURUSD")]
    s1, s2 = sel[("R1", "EURUSD")], sel[("R2", "EURUSD")]
    W(f"- **EURUSD, caption configs (Buffy's closest coded version):** Reel 1 `{cfg_str(c1)}` gives "
      f"{n0(c1['full_1_trades'])} trades over 5 years, IS {fl(c1['is_1_net_pct'])}%, OOS {fl(c1['oos_1_net_pct'])}%, "
      f"OOS WR {fl(c1['oos_1_wr'],1)}%, OOS PF {fl(c1['oos_1_pf'])}; Reel 2 `{cfg_str(c2)}` gives "
      f"{n0(c2['full_1_trades'])} trades, IS {fl(c2['is_1_net_pct'])}%, OOS {fl(c2['oos_1_net_pct'])}%, "
      f"OOS WR {fl(c2['oos_1_wr'],1)}%, OOS PF {fl(c2['oos_1_pf'])}. The captions claim about 101 / 120 trades on 6E "
      "over 2020-2026 with WR 79-81% and PF 4-5.4; our numbers are far from that (section 4.1).")
    W(f"- **EURUSD, IS-selected per reel:** Reel 1 `{cfg_str(s1)}`: IS {n0(s1['is_1_trades'])} trades, "
      f"{fl(s1['is_1_net_pct'])}%, OOS {n0(s1['oos_1_trades'])} trades, {fl(s1['oos_1_net_pct'])}%, "
      f"gate {s1['gate_label']}. Reel 2 `{cfg_str(s2)}`: IS {n0(s2['is_1_trades'])} trades, "
      f"{fl(s2['is_1_net_pct'])}%, OOS {n0(s2['oos_1_trades'])} trades, {fl(s2['oos_1_net_pct'])}%, "
      f"gate {s2['gate_label']}.")
    W("")
    W("## 1. What the two reels say")
    W("")
    W("| Reel | Posted rules / caption claims | Numbers claimed |")
    W("|---|---|---|")
    W("| 1 — DhNWnsHu33N (Dec 21 2026) | Euro FX (6E) 1-minute, 2020-2026. Raw baseline: VWAP anchored on London, "
      "TP = VWAP. Then: move TP to Lower Band 1; anchor VWAP at 03:00 CT; band multiplier k = 0.75; trade only when "
      "distance from VWAP d is in [19, 23) ticks; drop trades 05:00-06:00 CT (trade only after 06:00 CT); add "
      "exhaustion filter RSI(7) <= 25. **No exact entry trigger is given.** | Baseline: 4,352 trades, 78.1% WR, "
      "gross PF 1.01. Filtered: 101 trades, +$9,068 net on 1 contract, PF 5.44 (5.47 in MultiCharts), MC p95 DD $754, "
      "79.21% WR, 7/7 positive years. |")
    W("| 2 — DhXnOW7Mz2C (Dec 25 2026) | 6E long + short combo, 1-minute, VWAP anchored 03:00 CT, band1 k = 0.75. "
      "Long from 07:00 CT: false breakdown below lower band1 closing back inside, distance > 40 ticks, pullback "
      "min RSI(17) >= 10 and signal-bar RSI(17) <= 85, daily RSI(2) < 30. Short from 06:00 CT: false breakout above "
      "upper band1 closing back down, 19 <= d < 23 ticks, signal-bar RSI(7) <= 25, rolling mean IBS(15) <= 0.5. "
      "Exits: VWAP and lower band1 limit targets; flat by 16:00 CT; stops 150 ticks (long), 95 ticks (short); "
      "hard max 1 trade per day. | 80.8% WR, PF 6.69 gross / 5.19 net, 7/7 green years, max closed DD $380.75, "
      "120 trades (25 long + 95 short), 2020-2026. |")
    W("")
    W("Notes on what is **not** in the reels: no formula for the entry on Reel 1; no VWAP/band formula text (volume or "
      "typical price); no tick size; no cost or swap; no position sizing; the screenshots are on 6E futures with "
      "volume-based VWAP. All of that is fixed as below.")
    W("")

    # ------------------------------------------------------------------ 2
    W("## 2. Buffy's precise coded version")
    W("")
    W("### 2.1 Shared rules (both reels)")
    W("")
    W("| # | Item | Rule |")
    W("|---|---|---|")
    W("| 1 | Clock | America/Chicago (CT), DST aware; day boundary 00:00 CT; flat at 16:00 CT |")
    W("| 2 | Anchor | `ct_0200` = 02:00 CT (the caption's \"London open 02:00 CT\"), `ct_0300` = 03:00 CT; VWAP resets each CT day at the anchor |")
    W("| 3 | VWAP | cumulative mean of typical price (H+L+C)/3 over elapsed bars since the anchor; no volume in Dukascopy bid data |")
    W("| 4 | Sigma | population standard deviation of the same typical prices since the anchor |")
    W("| 5 | Bands | band1 = VWAP -/+ k x sigma, band2 = VWAP -/+ 2k x sigma; k in {0.5, 0.75, 1.0, 1.5, 2.0} |")
    W("| 6 | Entry price | close of the closed signal bar (1m); trade starts on the next 1m bar |")
    W("| 7 | Entry triggers (long; short is the mirror) | `reclaim`: previous bar closes below lower band and current bar closes back above lower band; `close_out`: one bar closes below lower band; `touch`: bar low <= lower band |")
    W("| 8 | Distance filter | distance from VWAP at the signal close, in ticks, in the trade direction: `off`, `t19_23` = 19 <= d < 23, `gt40` = d > 40, `atr_half` = d >= 0.5 x ATR(14) of the signal TF (in ticks) |")
    W("| 9 | Targets | `tp_vwap`: VWAP at the signal bar; `tp_same_side`: the band1 on the entry side (long: lower band1, short: upper band1; trade skipped when the target is not beyond the entry); `tp_opp_band`: the opposite band1 (long: upper band1, short: lower band1 = the caption's \"Lower Band 1\" for shorts); `two_targets`: VWAP then the opposite band1, 50/50 (Reel 2) |")
    W("| 10 | Stops | `sl_40`, `sl_95`, `sl_150` = fixed ticks from entry; `opp_band1` / `opp_band2` = the band1 / band2 **on the entry side** at the signal bar (long: lower band1 / lower band2; short: upper band1 / upper band2; these are the stop bands opposite the profit-target side, because a long stop at upper band1 would sit above the entry and cannot stop a long). A band stop is only used when it lies beyond the entry (for example a `close_out` long entered below lower band1 has lower band1 above the entry, so that trade is skipped); `time_30` / `time_60` = no price stop, flat after 30 / 60 minutes (R unit = 95 ticks for comparability); `caption_150_95` = 150 ticks long, 95 ticks short (Reel 2) |")
    W("| 11 | Exit mechanics | 1m bars after entry; stop checked before target inside a bar; gap fills at the open; time exit at the 16:00 CT bar open or the time-stop minute; if both targets are hit in one bar without the stop, both fill |")
    W("| 12 | Cap | `unlimited`: one position at a time, new signals while a trade is open are ignored; `one_per_day`: additionally at most one trade per CT day (first signal of the day) |")
    W("| 13 | Costs | full spread per round trip + commission (4.20 USD/lot RT on FX and metals) + swap 0.015% per night; R clipped +/-8; leverage cap 100x (10x crypto) |")
    W("| 14 | RSI / IBS | Wilder RSI on the signal-TF closes; RSI(7), RSI(17); IBS = (close - low)/(high - low) (0.5 when high = low), rolling mean of the last 15 bars including the signal bar; daily RSI(2) on completed CT daily closes, previous day's value used |")
    W("")
    W("### 2.2 Reel 1 — coded variants")
    W("")
    W("| Dimension | Options |")
    W("|---|---|")
    W("| Anchor | `ct_0200` (London open 02:00 CT), `ct_0300` |")
    W("| k | 0.5, 0.75, 1.0, 1.5, 2.0 |")
    W("| Entry trigger | `reclaim`, `close_out`, `touch` |")
    W("| Distance | `off`, `t19_23` |")
    W("| TP | `tp_vwap`, `tp_same_side`, `tp_opp_band` |")
    W("| Stop | `sl_40`, `sl_95`, `sl_150`, `opp_band1`, `opp_band2`, `time_30`, `time_60` |")
    W("| Time-of-day | `off`, `drop_0500_0600` (no entries in [05:00, 06:00) CT), `after_0600` (entries only at/after 06:00 CT) |")
    W("| RSI(7) exhaustion | `off`, `on` (short: RSI(7) <= 25; long mirror: RSI(7) >= 75) |")
    W("| Daily cap | `unlimited` (one position at a time), `one_per_day` |")
    W("")
    W("Caption config (closest coded version): anchor `ct_0300`, k 0.75, distance `t19_23`, time-of-day `after_0600`, "
      "RSI(7) `on`, TP `tp_opp_band` (Lower Band 1), stop `sl_95`, cap `unlimited`, entry `close_out` "
      "(the caption gives no trigger; `reclaim` and `touch` are the other two coded triggers).")
    W("")
    W("### 2.3 Reel 2 — coded rules and variants")
    W("")
    W("Fixed: anchor `ct_0300`, entry `reclaim` (false break closing back inside), long window from 07:00 CT, short "
      "window from 06:00 CT, 16:00 CT flat.")
    W("")
    W("- **Long:** false breakdown below lower band1 closing back inside; distance > 40 ticks; min RSI(17) over the "
      "10 prior bars >= 10; signal-bar RSI(17) <= 85; previous completed CT daily RSI(2) < 30.")
    W("- **Short:** false breakout above upper band1 closing back down; 19 <= d < 23 ticks; signal-bar RSI(7) <= 25; "
      "rolling mean IBS(15) <= 0.5.")
    W("- **Caption config:** k 0.75, both sides, caption distances, TP `two_targets`, stop `caption_150_95`, all "
      "filters on, `one_per_day`.")
    W("")
    W("| Dimension | Options |")
    W("|---|---|")
    W("| k | 0.5, 0.75, 1.0, 1.5, 2.0 |")
    W("| Side | `both`, `long`, `short` |")
    W("| Distance | `caption` (long > 40 ticks, short 19-23), `off`, `atr_half` |")
    W("| TP | `two_targets` (VWAP + opposite band1, 50/50), `tp_vwap`, `tp_opp_band` |")
    W("| Stop | `caption_150_95`, `sl_40`, `sl_95`, `sl_150`, `opp_band1`, `opp_band2`, `time_30`, `time_60` |")
    W("| Filters | `caption`, `off`, `no_rsi7`, `no_rsi17`, `no_ibs`, `no_drsi2` |")
    W("| Daily cap | `one_per_day`, `unlimited` |")
    W("")
    W("### 2.4 Tick table (distance in ticks; EURUSD is the real 6E tick, the rest are stated conventions)")
    W("")
    W("| Symbol | Tick | Note | 40 ticks | 19-23 ticks | 95 ticks | 150 ticks |")
    W("|---|---:|---|---:|---:|---:|---:|")
    for s in SYMBOLS:
        t = E.TICK[s]
        W(f"| {s} | {t:g} | {E.TICK_NOTE[s]} | {40*t:g} | {19*t:g} to {23*t:g} | {95*t:g} | {150*t:g} |")
    W("")
    W("For EURUSD: 40 ticks = 20 pips, 19-23 ticks = 9.5-11.5 pips, 95 ticks = 47.5 pips, 150 ticks = 75 pips. "
      "The ATR-scaled distance variant (`atr_half`, tested in the Reel 2 grid across all 11 symbols) removes the "
      "dependence on this table: distance >= 0.5 x ATR(14) of the signal TF.")
    W("")

    # ------------------------------------------------------------------ 3
    W("## 3. Grids, selection and outputs")
    W("")
    W("| Reel | Rows per symbol | Symbols | Total rows | File |")
    W("|---|---:|---:|---:|---|")
    W(f"| Reel 1 | 15,120 | 11 | {r1s['rows']:,} | `grid_reel1.csv.gz` |")
    W(f"| Reel 2 | 12,960 | 11 | {r2s['rows']:,} | `grid_reel2.csv.gz` |")
    W("")
    W("Every row carries IS and OOS (1% and 0.05% risk), PF, WR, Max DD, worst day, Avg Daily Profit, IS validity, "
      "walk-forward folds, Monte Carlo (on the rows where it can change the gate), neighbour stability, overfitting "
      "flags and the gate label. `main_results.csv` holds the caption row and the IS-selected row for every "
      "reel x symbol; `trades_selected.csv` / `trades_caption.csv` hold those trades; `walk_forward.csv` and "
      "`monte_carlo.csv` hold the folds and bootstrap for the same rows.")
    W("")

    # ------------------------------------------------------------------ 4
    W("## 4. EURUSD in detail — caption claims vs our numbers")
    W("")
    W("### 4.1 Side-by-side (claims on 6E futures 2020-2026 vs this test on spot EURUSD 2021-2025)")
    W("")
    checks = [
        ("R1", "Caption: filtered system, 6E 1-min, 2020-2026", "101 trades, WR 79.21%, PF 5.44, +$9,068 net (1 contract), MC p95 DD $754, 7/7 positive years", c1),
        ("R2", "Caption: long + short combo, 6E 1-min, 2020-2026", "120 trades (25 L + 95 S), WR 80.8%, PF 6.69 gross / 5.19 net, max closed DD $380.75, 7/7 green years", c2),
    ]
    W("| Reel | Source | Trades | WR % | PF (net of costs) | Net full 5y @1% | Net full 5y @0.05% | OOS trades | OOS WR % | OOS PF | OOS net @1% | OOS DD % | Positive years (ours) | Gate |")
    W("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|")
    for reel, src, claim, r in checks:
        t = tr_of(reel, "caption", "EURUSD")
        full = agg(t, "full")
        ys = year_stats(t)
        posy = sum(1 for y, v in ys.items() if v["trades"] > 0 and v["total_r"] > 0)
        ny = sum(1 for v in ys.values() if v["trades"] > 0)
        W(f"| {reel} | {src}: {claim} | **{full['trades']}** | **{full['wr']:.1f}** | **{full['pf']:.2f}** | "
          f"{fl(r['full_1_net_pct'])}% | {fl(r['full_005_net_pct'])}% | {n0(r['oos_1_trades'])} | {fl(r['oos_1_wr'],1)} | "
          f"{fl(r['oos_1_pf'])} | {fl(r['oos_1_net_pct'])}% | {fl(r['oos_1_dd'])}% | {posy}/{ny} | {r['gate_label']} |")
    W("")
    W("Our PF is net of costs and swap on the 1%-risk R sequence; the caption PF is gross (Reel 1: 5.44 gross; "
      "Reel 2: 6.69 gross / 5.19 net). Our trade count is the whole 2021-2025 sample for the same coded rules; the "
      "caption's 101 / 120 trades cover 2020-2026 on 6E futures with volume VWAP. The caption's baseline (4,352 "
      "trades, WR 78.1%, gross PF 1.01) has no direct counterpart here because the caption does not define its entry "
      "trigger.")
    W("")
    W("**Reel 1 caption slice with the three coded entry triggers, EURUSD** (anchor 03:00 CT, k 0.75, distance "
      "19-23 ticks, after 06:00 CT, RSI(7) on, TP opposite band1, stop 95 ticks, `unlimited`):")
    W("")
    W("| Entry trigger | IS tr | IS net % | OOS tr | OOS net % | OOS PF | OOS WR % | Full tr | Gate |")
    W("|---|---:|---:|---:|---:|---:|---:|---:|---|")
    for ent in ("reclaim", "close_out", "touch"):
        rr = [x for x in e1 if x["anchor"] == "ct_0300" and abs(float(x["k"]) - 0.75) < 1e-9
              and x["entry"] == ent and x["dist"] == "t19_23" and x["stop"] == "sl_95"
              and x["tod"] == "after_0600" and x["rsi7"] == "on" and x["cap"] == "unlimited"
              and x["tp"] == "tp_opp_band"]
        if rr:
            x = rr[0]
            W(f"| `{ent}` | {n0(x['is_1_trades'])} | {fl(x['is_1_net_pct'])}% | {n0(x['oos_1_trades'])} | "
              f"{fl(x['oos_1_net_pct'])}% | {fl(x['oos_1_pf'])} | {fl(x['oos_1_wr'],1)} | {n0(x['full_1_trades'])} | {x['gate_label']} |")
    W("")
    W("**Year by year, EURUSD caption configs** (R-sum over the trades of that year, 1m signal, net of costs):")
    W("")
    W("| Reel | Year | Trades | Sum R | WR % |")
    W("|---|---|---:|---:|---:|")
    for reel in ("R1", "R2"):
        ys = year_stats(tr_of(reel, "caption", "EURUSD"))
        for y, v in ys.items():
            W(f"| {reel} | {y} | {v['trades']} | {v['total_r']:+.1f} | {v['wr']:.1f} |")
    W("")
    W("### 4.2 EURUSD full grid: gate counts and marginals")
    W("")
    for reel, rows in (("R1", e1), ("R2", e2)):
        g = Counter(r["gate_label"] for r in rows)
        valid = sum(1 for r in rows if r["is_valid"] == "True")
        oosp = sum(1 for r in rows if float(r["oos_1_net_pct"] or 0) > 0 and float(r["oos_1_trades"] or 0) > 0)
        med_is = sorted(float(r["is_1_net_pct"]) for r in rows)[len(rows) // 2]
        med_oos = sorted(float(r["oos_1_net_pct"]) for r in rows)[len(rows) // 2]
        W(f"- **Reel {reel[-1]} EURUSD:** {len(rows):,} rows; gates: " +
          ", ".join(f"{k} {v}" for k, v in g.most_common()) +
          f"; IS-valid {valid}; OOS-positive {oosp} ({oosp/len(rows)*100:.1f}%); median IS net {med_is:.2f}%, "
          f"median OOS net {med_oos:.2f}%.")
    W("")
    W("**EURUSD marginals** (median OOS net % and OOS-positive share by option, 1% risk):")
    W("")
    W("| Reel | Dimension | Option | Rows | OOS+ | OOS+ % | Median IS net % | Median OOS net % |")
    W("|---|---|---|---:|---:|---:|---:|---:|")
    dims1 = [("anchor", E.ANCHOR_NAMES), ("k", E.K_VALUES), ("entry", E.ENTRIES),
             ("dist", ["off", "t19_23"]), ("tp", ["tp_vwap", "tp_same_side", "tp_opp_band"]),
             ("stop", ["sl_40", "sl_95", "sl_150", "opp_band1", "opp_band2", "time_30", "time_60"]),
             ("tod", ["off", "drop_0500_0600", "after_0600"]), ("rsi7", ["off", "on"]),
             ("cap", ["unlimited", "one_per_day"])]
    dims2 = [("k", E.K_VALUES), ("side", E.SIDES), ("dist", ["caption", "off", "atr_half"]),
             ("tp", ["two_targets", "tp_vwap", "tp_opp_band"]),
             ("stop", ["caption_150_95", "sl_40", "sl_95", "sl_150", "opp_band1", "opp_band2", "time_30", "time_60"]),
             ("filters", E.FILTERS), ("cap", ["one_per_day", "unlimited"])]
    for reel, rows, dims in (("R1", e1, dims1), ("R2", e2, dims2)):
        for dim, opts in dims:
            for o in opts:
                sub = [r for r in rows if (abs(float(r[dim]) - float(o)) < 1e-9 if isinstance(o, float) else r[dim] == o)]
                if not sub:
                    continue
                op = sum(1 for r in sub if float(r["oos_1_net_pct"] or 0) > 0 and float(r["oos_1_trades"] or 0) > 0)
                mis = sorted(float(r["is_1_net_pct"]) for r in sub)[len(sub) // 2]
                moos = sorted(float(r["oos_1_net_pct"]) for r in sub)[len(sub) // 2]
                W(f"| {reel} | {dim} | `{o}` | {len(sub)} | {op} | {op/len(sub)*100:.1f}% | {mis:.2f}% | {moos:.2f}% |")
    W("")
    W("### 4.3 EURUSD — IS-selected configuration per reel (selection on IS only)")
    W("")
    W("| Reel | Config (anchor/k/entry or side/dist/tp/stop/tod or filters/rsi7/cap) | IS tr | IS net % | IS PF | IS WR % | IS DD % | IS worst day % | IS prop | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS worst day % | OOS prop | IS 0.05% net % | OOS 0.05% net % | AvgD $ | WF | MC P12 | nb% | Overfit flags | Gate |")
    W("|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---|")
    for reel, r in (("R1", s1), ("R2", s2)):
        W(f"| {reel} | `{cfg_str(r)}` | {n0(r['is_1_trades'])} | {fl(r['is_1_net_pct'])}% | {fl(r['is_1_pf'])} | "
          f"{fl(r['is_1_wr'],1)} | {fl(r['is_1_dd'])}% | {fl(r['is_1_worst_day'])}% | {'PASS' if r['is_1_prop_pass']=='True' else 'FAIL'} | "
          f"{n0(r['oos_1_trades'])} | {fl(r['oos_1_net_pct'])}% | {fl(r['oos_1_pf'])} | {fl(r['oos_1_wr'],1)} | "
          f"{fl(r['oos_1_dd'])}% | {fl(r['oos_1_worst_day'])}% | {'PASS' if r['oos_1_prop_pass']=='True' else 'FAIL'} | "
          f"{fl(r['is_005_net_pct'])}% | {fl(r['oos_005_net_pct'])}% | {fl(r['oos_1_avg_daily_usd'])} | "
          f"{n0(r['wf_fixed'])}/4 | {fl(r['mc_p12_breach'],3) or 'n/a'} | {fl(r['nb_positive_pct'],0)} | "
          f"{r['overfit_flags'] or 'none'} | {r['gate_label']} |")
    W("")
    W("**EURUSD caption configuration row (the coded version of the caption):**")
    W("")
    W("| Reel | Config | IS tr | IS net % | IS PF | IS WR % | IS DD % | IS prop | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS prop | Full tr | Full net % | Full 0.05% net % | WF | nb% | Gate |")
    W("|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|")
    for reel, r in (("R1", c1), ("R2", c2)):
        W(f"| {reel} | `{cfg_str(r)}` | {n0(r['is_1_trades'])} | {fl(r['is_1_net_pct'])}% | {fl(r['is_1_pf'])} | "
          f"{fl(r['is_1_wr'],1)} | {fl(r['is_1_dd'])}% | {'PASS' if r['is_1_prop_pass']=='True' else 'FAIL'} | "
          f"{n0(r['oos_1_trades'])} | {fl(r['oos_1_net_pct'])}% | {fl(r['oos_1_pf'])} | {fl(r['oos_1_wr'],1)} | "
          f"{fl(r['oos_1_dd'])}% | {'PASS' if r['oos_1_prop_pass']=='True' else 'FAIL'} | {n0(r['full_1_trades'])} | "
          f"{fl(r['full_1_net_pct'])}% | {fl(r['full_005_net_pct'])}% | {n0(r['wf_fixed'])}/4 | {fl(r['nb_positive_pct'],0)} | {r['gate_label']} |")
    W("")
    W("**Walk-forward folds, IS-selected EURUSD configs** (1% risk, positive fold = net > 0 and >= 1 trade):")
    W("")
    W("| Reel | F1 2022H2 | F2 2023H1 | F3 2023H2 | F4 2024H1 | Positive |")
    W("|---|---:|---:|---:|---:|---:|")
    for reel, r in (("R1", s1), ("R2", s2)):
        W(f"| {reel} | {fl(r['wf_f1_net'])}% ({n0(r['wf_f1_trades'])}) | {fl(r['wf_f2_net'])}% ({n0(r['wf_f2_trades'])}) | "
          f"{fl(r['wf_f3_net'])}% ({n0(r['wf_f3_trades'])}) | {fl(r['wf_f4_net'])}% ({n0(r['wf_f4_trades'])}) | {n0(r['wf_fixed'])}/4 |")
    W("")
    W("### 4.4 EURUSD — parameter sensitivity (one step from the caption config)")
    W("")
    W("OOS net % (1% risk) with the option changed and all other caption settings held; full table in "
      "`eurusd_sensitivity.csv` (includes the IS-selected config's neighbours too, `eurusd_neighbours.csv`).")
    W("")
    for reel in ("R1", "R2"):
        rows = [r for r in sens if r["reel"] == reel and r["role"] == "caption"]
        if not rows:
            continue
        by = defaultdict(list)
        for r in rows:
            by[r["dim"]].append(r)
        W(f"**Reel {reel} caption config** (`{cfg_str(cap[(reel, 'EURUSD')])}`):")
        W("")
        W("| Dimension | Option | OOS net % | OOS tr | OOS PF | OOS WR % | Gate |")
        W("|---|---|---:|---:|---:|---:|---|")
        for dim, lst in by.items():
            for r in lst:
                W(f"| {dim} | `{r['value']}` | {fl(r['oos_net_pct'])}% | {n0(r['oos_trades'])} | {fl(r['oos_pf'])} | "
                  f"{fl(r['oos_wr'],1)} | {r['gate_label']} |")
        W("")
    W("### 4.5 EURUSD — top grid rows (IS-valid, sorted by OOS net)")
    W("")
    for reel, rows in (("R1", e1), ("R2", e2)):
        v = [r for r in rows if r["is_valid"] == "True"]
        v.sort(key=lambda r: -float(r["oos_1_net_pct"] or 0))
        W(f"**Reel {reel}** ({len(v)} IS-valid rows of {len(rows):,}):")
        W("")
        W("| Config | IS tr | IS net % | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | WF | MC P12 | nb% | Gate |")
        W("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|")
        for r in v[:10]:
            W(f"| `{cfg_str({**r, 'reel': reel})}` | {n0(r['is_1_trades'])} | {fl(r['is_1_net_pct'])}% | "
              f"{n0(r['oos_1_trades'])} | {fl(r['oos_1_net_pct'])}% | {fl(r['oos_1_pf'])} | {fl(r['oos_1_wr'],1)} | "
              f"{fl(r['oos_1_dd'])}% | {n0(r['wf_fixed'])}/4 | {fl(r['mc_p12_breach'],3) or 'n/a'} | "
              f"{fl(r['nb_positive_pct'],0)} | {r['gate_label']} |")
        W("")

    # ------------------------------------------------------------------ 5
    W("## 5. All 11 symbols")
    W("")
    W("### 5.1 IS-selected configuration per symbol (selection on IS only)")
    W("")
    for reel in ("R1", "R2"):
        W(f"**Reel {reel[-1]}**")
        W("")
        W("| Symbol | Config | IS tr | IS net % | IS PF | IS WR % | IS DD % | IS prop | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS worst day % | OOS prop | IS 0.05% net % | OOS 0.05% net % | AvgD $ | WF | MC P12 | nb% | Overfit flags | Gate |")
        W("|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---|")
        for sym in SYMBOLS:
            r = sel.get((reel, sym))
            if r is None:
                continue
            W(f"| {sym} | `{cfg_str(r)}` | {n0(r['is_1_trades'])} | {fl(r['is_1_net_pct'])}% | {fl(r['is_1_pf'])} | "
              f"{fl(r['is_1_wr'],1)} | {fl(r['is_1_dd'])}% | {'PASS' if r['is_1_prop_pass']=='True' else 'FAIL'} | "
              f"{n0(r['oos_1_trades'])} | {fl(r['oos_1_net_pct'])}% | {fl(r['oos_1_pf'])} | {fl(r['oos_1_wr'],1)} | "
              f"{fl(r['oos_1_dd'])}% | {fl(r['oos_1_worst_day'])}% | {'PASS' if r['oos_1_prop_pass']=='True' else 'FAIL'} | "
              f"{fl(r['is_005_net_pct'])}% | {fl(r['oos_005_net_pct'])}% | {fl(r['oos_1_avg_daily_usd'])} | "
              f"{n0(r['wf_fixed'])}/4 | {fl(r['mc_p12_breach'],3) or 'n/a'} | {fl(r['nb_positive_pct'],0)} | "
              f"{r['overfit_flags'] or 'none'} | {r['gate_label']} |")
        W("")
    W("IS-selected gates: " + "; ".join(
        f"Reel {reel[-1]}: " + ", ".join(f"{k} {v}" for k, v in Counter(sel[(reel, s)]['gate_label'] for s in SYMBOLS if (reel, s) in sel).most_common())
        for reel in ("R1", "R2")) + ".")
    W("")
    W("### 5.2 Caption configuration on every symbol")
    W("")
    for reel in ("R1", "R2"):
        W(f"**Reel {reel[-1]} caption config** (`{cfg_str(cap[(reel, SYMBOLS[0])])}`)")
        W("")
        W("| Symbol | IS tr | IS net % | IS PF | IS WR % | IS DD % | IS prop | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | OOS prop | Full tr | Full net % | Full 0.05% net % | WF | nb% | Gate |")
        W("|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|")
        for sym in SYMBOLS:
            r = cap.get((reel, sym))
            if r is None:
                continue
            W(f"| {sym} | {n0(r['is_1_trades'])} | {fl(r['is_1_net_pct'])}% | {fl(r['is_1_pf'])} | {fl(r['is_1_wr'],1)} | "
              f"{fl(r['is_1_dd'])}% | {'PASS' if r['is_1_prop_pass']=='True' else 'FAIL'} | {n0(r['oos_1_trades'])} | "
              f"{fl(r['oos_1_net_pct'])}% | {fl(r['oos_1_pf'])} | {fl(r['oos_1_wr'],1)} | {fl(r['oos_1_dd'])}% | "
              f"{'PASS' if r['oos_1_prop_pass']=='True' else 'FAIL'} | {n0(r['full_1_trades'])} | {fl(r['full_1_net_pct'])}% | "
              f"{fl(r['full_005_net_pct'])}% | {n0(r['wf_fixed'])}/4 | {fl(r['nb_positive_pct'],0)} | {r['gate_label']} |")
        W("")
    W("### 5.3 Rows that pass the gates, all symbols")
    W("")
    for reel, rows in (("R1", g1), ("R2", g2)):
        good = [r for r in rows if r["gate_label"] in ("ROBUST", "PROMISING")]
        W(f"**Reel {reel[-1]}:** {len(good)} rows with gate ROBUST or PROMISING out of {len(rows):,} "
          f"(ROBUST {sum(1 for r in good if r['gate_label']=='ROBUST')}, "
          f"PROMISING {sum(1 for r in good if r['gate_label']=='PROMISING')}).")
        W("")
        if good:
            good.sort(key=lambda r: -float(r["oos_1_net_pct"] or 0))
            W("| Symbol | Config | IS tr | IS net % | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % | WF | MC P12 | nb% | Gate |")
            W("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|")
            for r in good[:25]:
                W(f"| {r['symbol']} | `{cfg_str({**r, 'reel': reel})}` | {n0(r['is_1_trades'])} | {fl(r['is_1_net_pct'])}% | "
                  f"{n0(r['oos_1_trades'])} | {fl(r['oos_1_net_pct'])}% | {fl(r['oos_1_pf'])} | {fl(r['oos_1_wr'],1)} | "
                  f"{fl(r['oos_1_dd'])}% | {n0(r['wf_fixed'])}/4 | {fl(r['mc_p12_breach'],3) or 'n/a'} | "
                  f"{fl(r['nb_positive_pct'],0)} | {r['gate_label']} |")
            if len(good) > 25:
                W("")
                W(f"(first 25 of {len(good)}; all rows in `grid_reel{reel[-1]}.csv.gz`)")
            W("")
        cnt_by_sym = Counter(r["symbol"] for r in good)
        if cnt_by_sym:
            W("Gate-passing rows by symbol: " + ", ".join(f"{s} {cnt_by_sym[s]}" for s in SYMBOLS if cnt_by_sym[s]) + ".")
            W("")
    W("")
    W("### 5.4 Signal time-frame check (5m and 15m signal bars) for the chosen configs")
    W("")
    W("The grids are on 1m (the reels' chart). The IS-selected and caption configs were re-run with the same rules on "
      "5m and 15m signal bars (VWAP/bands/RSI rebuilt on those bars, exits still on 1m):")
    W("")
    W("| Reel | Role | Symbol | TF | IS tr | IS net % | IS PF | OOS tr | OOS net % | OOS PF | OOS WR % | OOS DD % |")
    W("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in tf_rows:
        if r.get("role") not in ("selected", "caption"):
            continue
        W(f"| {r['reel']} | {r['role']} | {r['symbol']} | {r['tf']} | {n0(r['is_1_trades'])} | {fl(r['is_1_net_pct'])}% | "
          f"{fl(r['is_1_pf'])} | {n0(r['oos_1_trades'])} | {fl(r['oos_1_net_pct'])}% | {fl(r['oos_1_pf'])} | "
          f"{fl(r['oos_1_wr'],1)} | {fl(r['oos_1_dd'])}% |")
    W("")
    if tf_rows:
        for role in ("selected", "caption"):
            pos = sum(1 for r in tf_rows if r.get("role") == role and float(r["oos_1_net_pct"] or 0) > 0
                      and float(r["oos_1_trades"] or 0) > 0)
            W(f"- {role} configs: OOS-positive on {pos} of {sum(1 for r in tf_rows if r.get('role')==role)} 5m/15m cells.")
        W("")

    # pooled aggregates
    W("### 5.5 Pooled trade aggregates (R units, no cross-symbol compounding)")
    W("")
    W("| Reel | Role | Window | Trades | Sum R | Mean R | WR % | PF | Net @0.05% | Net @1% |")
    W("|---|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for reel in ("R1", "R2"):
        for role, src in (("caption", tr_cap), ("is_selected", tr_sel)):
            t = [x for x in src if x["reel"] == reel and x["role"] == f"{role}_{reel}"]
            for win in ("is", "oos", "full"):
                a = agg(t, win)
                W(f"| {reel} | {role} | {win.upper()} | {a['trades']} | {a['total_r']:+.1f} | {a['mean_r']:+.2f} | "
                  f"{a['wr']:.1f} | {a['pf']:.2f} | {a['net_005_pct']:+.2f}% | {a['net_10_pct']:+.2f}% |")
    W("")

    # ------------------------------------------------------------------ 6
    W("## 6. What is uncertain")
    W("")
    W("- **6E futures vs spot EURUSD.** The reels trade 6E futures in 2020-2026; this test uses Dukascopy spot EURUSD "
      "2021-2025 bid data. Price is close but not identical (futures basis, session liquidity, tick value), and 6E "
      "screens use exchange volume for VWAP; spot bid OHLC has no volume, so our VWAP is equal-weight typical price. "
      "The caption's numbers therefore cannot be reproduced exactly on this data either way.")
    W("- **Reel 1 has no entry trigger in the caption.** Three triggers are coded (`reclaim`, `close_out`, `touch`). "
      "The caption config uses `close_out`; `reclaim` and `touch` are equally legitimate readings and give different "
      "trade counts (see the grids).")
    W("- **Interpretations fixed by Buffy:** anchor 02:00 CT vs 03:00 CT (both tested), band1 = k x sigma and band2 = "
      "2k x sigma, sigma = population SD of typical price since the anchor, Reel 2's \"pullback min RSI(17) >= 10\" "
      "= minimum over the 10 prior bars, \"VWAP and lower band1 limit targets\" = 50/50 at VWAP then the opposite "
      "band1 (long upper band1, short lower band1), time stops carry no price stop (R unit 95 ticks), one position at "
      "a time for `unlimited`, daily RSI(2) on completed CT days.")
    W("- **Tick table.** Only EURUSD uses the real 6E tick (0.00005). The other ten symbol ticks are conventions "
      "(2.4) because those series have no 6E-style contract; the ATR-scaled distance variant is the cross-symbol "
      "answer to that.")
    W("- **Monte Carlo / swap / costs** follow the repo conventions (Dukascopy spread estimates, 4.20 USD/lot RT on "
      "FX and metals, 0.015%/night, no slippage beyond half the spread, R clipped +/-8). Real fills on 6E would differ.")
    W("- **Sample size.** After the strict filters several symbols have fewer than 30 OOS trades; the gate labels mark "
      "those rows as weak/failing on purpose. The EURUSD Reel 2 ROBUST corner has 38-54 OOS trades, which is still a "
      "small sample.")
    W("")

    # ------------------------------------------------------------------ 7
    r2_eu_rob = [x for x in e2 if x["gate_label"] == "ROBUST"]
    r2_eu_rob_short = [x for x in r2_eu_rob if x["side"] in ("short", "both")]
    r1_eu_prom = [x for x in e1 if x["gate_label"] == "PROMISING"]
    W("## 7. Verdict: is the edge real after costs?")
    W("")
    W("All numbers in every grid and table are **after costs** (spread + commission on FX/metals + swap).")
    W("")
    W(f"- **Reel 1 (DhNWnsHu33N): no edge.** The caption config on EURUSD loses in IS (-14.09%) and in the holdout "
      f"(-10.27%), has 0/5 positive years, 46.8% OOS WR and 0.68 OOS PF instead of 79% and PF 5.4; only the "
      "`reclaim` trigger keeps a small OOS profit (+0.91%, 40 trades) and that is far below the claim. The IS-selected "
      f"row on EURUSD is OOS-flat (-0.13%, 41 trades, FAIL_PROP_OOS); across the 11 symbols the IS-selected rows "
      f"give 0 ROBUST, 2 PROMISING (DAXEUR +6.19%, BRNUSD +3.76%), 1 WEAK and 8 FAIL_PROP_OOS. Only "
      f"{r1s['gates'].get('ROBUST',0)} of {r1s['rows']:,} grid rows (0.06%) reach ROBUST (PROMISING "
      f"{r1s['gates'].get('PROMISING',0)}), and the pooled selected trades lose -22.3R in OOS (mean -0.02R, PF 0.93).")
    W(f"- **Reel 2 (DhXnOW7Mz2C): the caption combo is flat, one EURUSD short corner survives.** The caption config gives "
      f"69 trades on EURUSD over 5 years (claim 120 over 6 years), WR 58.0% (claim 80.8%), PF 1.46 full / 1.03 OOS, "
      "OOS +0.06% with 19 trades, WEAK; 2/5 positive years. The IS-selected EURUSD row is however ROBUST: "
      "`short/caption/tp_opp_band/opp_band2/no_rsi7/one_per_day` — IS +20.58% (102 trades), OOS +16.26% (38 trades), "
      "OOS PF 2.04, OOS WR 65.8%, OOS DD 3.42%, 4/4 walk-forward folds, MC P12 0.04, neighbour stability 65%. The "
      f"EURUSD Reel 2 grid has {len(r2_eu_rob)} ROBUST rows, all short or both ({len(r2_eu_rob_short)} of "
      f"{len(r2_eu_rob)}; none is long-only), while the Reel 1 EURUSD grid has {len(r1_eu_prom)} PROMISING rows and "
      "no ROBUST. But across all 11 symbols the "
      "IS-selected Reel 2 rows give 1 ROBUST (EURUSD), 1 PROMISING (LTCUSD +2.55%, 548 OOS trades), 9 FAIL_PROP_OOS; "
      "the pooled selected Reel 2 trades lose -81.3R in OOS (mean -0.06R, PF 0.85). Most of the edge on EURUSD is in "
      "the short side with a band2 stop and the RSI(7) filter relaxed; that pocket passed the holdout checks, but it "
      "comes from a search over 142,560 rows and 38 OOS trades.")
    W("- **Bottom line:** the captions' claims (WR 79-81%, PF 4-5.4, 101/120 trades, 7/7 green years) are not "
      "reproduced on spot EURUSD with no-volume VWAP; after costs the posted rules have no portfolio-level edge on "
      "these 11 symbols. The EURUSD Reel 2 short corner (TP opposite band1, band2 stop, 19-23 tick distance, "
      "one trade per day) is the only subset worth forward-testing; treat it as a candidate, not a proven edge.")
    W("")

    # ------------------------------------------------------------------ Persian
    P = []
    PW = P.append
    r1s_g = r1s["gates"]
    r2s_g = r2s["gates"]
    PW("## ۸. خلاصه فارسی")
    PW("")
    PW("**چه ساختم:** هر دو ریل هن‌گیان‌کوانت به قوانین دقیق تبدیل و روی ۱۱ نماد، ۵ سال (۲۰۲۱ تا ۲۰۲۵) بک‌تست شد. "
       "موتور مشترک: VWAP لنگرشده روی ۰۲:۰۰ یا ۰۳:۰۰ به وقت شیکاگو (CT، با ساعت تابستانی)، باندهای انحراف معیار "
       "(band1 = k ضربدر سیگما، k از ۰٫۵ تا ۲)، ورود از باند (سه تریگر: بازگشت به داخل باند، بستن یک کندل بیرون باند، "
       "لمس باند)، فیلتر فاصله از VWAP بر حسب تیک (۱۹ تا ۲۳ تیک، بیش از ۴۰ تیک، یا نصف ATR)، حد سود در VWAP / باند "
       "هم‌جهت / باند مقابل (Lower Band 1 کپشن)، استاپ تیک ثابت یا باند مقابل یا استاپ زمانی ۳۰/۶۰ دقیقه، خروج ساعت "
       "۱۶:۰۰ CT، فیلتر RSI(7)، و برای ریل ۲ فیلترهای RSI(17)، IBS(15) و RSI(2) روزانه و سقف یک معامله در روز. "
       "در هر لحظه فقط یک معامله باز است.")
    PW("")
    PW(f"- گرید ریل ۱: ۱۵٬۱۲۰ ترکیب در هر نماد، جمعاً {fa_digits(f'{r1s["rows"]:,}'.replace(',', '٬'))} ردیف. گرید ریل ۲: ۱۲٬۹۶۰ ترکیب در هر نماد، "
       f"جمعاً {fa_digits(f'{r2s["rows"]:,}'.replace(',', '٬'))} ردیف. هر ردیف: سود خالص IS و OOS (ریسک ۱٪ و ۰٫۰۵٪)، PF، نرخ برد، بیشترین افت سرمایه، "
       "تعداد معامله، میانگین سود روزانه، واک‌فوروارد ۴ بخشی، مونت‌کارلو ۱۰۰۰ مسیر، پرچم‌های بیش‌برازش و چک‌های پراپ "
       "(افت روزانه ۵٪، افت کل ۱۲٪، قانون ۳۰ ثانیه).")
    PW("- دادهٔ 6E فیوچرز در این ریپو نیست؛ یورو دلار ما اسپات Dukascopy است. چون داده حجم ندارد، VWAP میانگین "
       "سادهٔ قیمت تیپیکال (H+L+C)/3 از زمان لنگر است (نه VWAP حجمی 6E). تیک یورو دلار تیک واقعی 6E یعنی ۰٫۰۰۰۰۵ "
       "گرفته شد (۴۰ تیک = ۲۰ پیپ)؛ برای ۱۰ نماد دیگر جدول تیک در گزارش آمده و نسخهٔ فاصلهٔ ATR-محور هم تست شد.")
    PW("- تقسیم داده: انتخاب پارامتر فقط با IS (تا ۲۰۲۴-۰۶-۳۰)، نتیجه روی هولد‌اوت (۲۰۲۴-۰۷-۰۱ تا ۲۰۲۵-۱۲-۳۰) خوانده شد.")
    PW("")
    PW("**ادعای کپشن در برابر اعداد ما روی یورو دلار** (کانفیگ کپشن، کل ۵ سال، خالص بعد از هزینه):")
    PW("")
    PW("| ریل | ادعای کپشن (6E، ۲۰۲۰-۲۰۲۶) | معامله ما | نرخ برد ما | PF خالص ما | OOS خالص (ریسک ۱٪) | سال مثبت ما | گیت |")
    PW("|---|---|---:|---:|---:|---:|---|---|")
    for reel, claim, r in (("R1", "۱۰۱ معامله، نرخ برد ۷۹٫۲٪، PF ۵٫۴۴", c1),
                           ("R2", "۱۲۰ معامله، نرخ برد ۸۰٫۸٪، PF ۶٫۶۹ گروس / ۵٫۱۹ خالص", c2)):
        t = tr_of(reel, "caption", "EURUSD")
        full = agg(t, "full")
        ys = year_stats(t)
        posy = sum(1 for v in ys.values() if v["trades"] > 0 and v["total_r"] > 0)
        ny = sum(1 for v in ys.values() if v["trades"] > 0)
        PW(f"| {reel} | {claim} | {fa_digits(str(full['trades']))} | {fa_digits(f'{full["wr"]:.1f}')}٪ | {fa_digits(f'{full["pf"]:.2f}')} | "
           f"{fa_neg(f'{float(r["oos_1_net_pct"]):.2f}')}٪ | {fa_digits(str(posy))}/{fa_digits(str(ny))} | {r['gate_label']} |")
    PW("")
    PW(f"با کانفیگ انتخابی IS روی یورو دلار (فقط با دادهٔ IS انتخاب شد): ریل ۱ ← {fa_neg(f'{float(s1["is_1_net_pct"]):.2f}')}٪ در IS و "
       f"{fa_neg(f'{float(s1["oos_1_net_pct"]):.2f}')}٪ در OOS با {fa_digits(n0(s1['oos_1_trades']))} معاملهٔ OOS، گیت {s1['gate_label']}؛ "
       f"ریل ۲ ← {fa_neg(f'{float(s2["is_1_net_pct"]):.2f}')}٪ در IS و {fa_neg(f'{float(s2["oos_1_net_pct"]):.2f}')}٪ در OOS "
       f"با {fa_digits(n0(s2['oos_1_trades']))} معاملهٔ OOS، گیت {s2['gate_label']}. اعداد کپشن (نرخ برد ۷۹-۸۱٪ و PF حدود ۵) در "
       "داده و شرایط ما تکرار نشد.")
    PW("")
    PW("**بهترین کانفیگ هر نماد (انتخاب فقط با IS، نتیجه روی OOS، ریسک ۱٪):**")
    PW("")
    PW("| نماد | ریل ۱: OOS خالص | معامله OOS | گیت | ریل ۲: OOS خالص | معامله OOS | گیت |")
    PW("|---|---:|---:|---|---:|---:|---|")
    for sym in SYMBOLS:
        a = sel.get(("R1", sym))
        b = sel.get(("R2", sym))
        ca = f"{fa_neg(f'{float(a["oos_1_net_pct"]):.2f}')}٪" if a else "-"
        cb = f"{fa_neg(f'{float(b["oos_1_net_pct"]):.2f}')}٪" if b else "-"
        PW(f"| {sym} | {ca} | {fa_digits(n0(a['oos_1_trades'])) if a else '-'} | {a['gate_label'] if a else '-'} | "
           f"{cb} | {fa_digits(n0(b['oos_1_trades'])) if b else '-'} | {b['gate_label'] if b else '-'} |")
    PW("")
    rob1, prom1 = r1s_g.get("ROBUST", 0), r1s_g.get("PROMISING", 0)
    rob2, prom2 = r2s_g.get("ROBUST", 0), r2s_g.get("PROMISING", 0)
    PW(f"در کل گرید: ریل ۱ دارای {fa_digits(str(rob1))} ردیف ROBUST و {fa_digits(str(prom1))} ردیف PROMISING از "
       f"{fa_digits(f'{r1s["rows"]:,}'.replace(',', '٬'))} ردیف است؛ ریل ۲ دارای {fa_digits(str(rob2))} ردیف ROBUST و "
       f"{fa_digits(str(prom2))} ردیف PROMISING از {fa_digits(f'{r2s["rows"]:,}'.replace(',', '٬'))} ردیف.")
    PW("")
    PW("**حکم (آیا لبه بعد از هزینه‌ها واقعی است؟):** همهٔ اعداد خالص بعد از هزینه‌های اسپرد، کمیسیون و سواپ هستند. "
       "ریل ۱ لبه‌ای نشان نداد: کانفیگ کپشن در یورو دلار در IS و OOS زیان‌ده بود (۰ از ۵ سال مثبت) و کانفیگ انتخابی "
       "IS آن تقریباً صفر است؛ در ۱۱ نماد فقط ۲ نماد PROMISING شد و هیچ ROBUST. ریل ۲ با کانفیگ کپشن تقریباً صفر است، "
       "اما یک گوشهٔ فروش روی یورو دلار (حد سود باند مقابل، استاپ باند ۲ سمت ورود، فاصلهٔ ۱۹ تا ۲۳ تیک، یک معامله در روز، "
       "بدون فیلتر RSI(7)) گیت ROBUST گرفت: IS مثبت ۲۰٫۵۸٪ با ۱۰۲ معامله و OOS مثبت ۱۶٫۲۶٪ با ۳۸ معامله، واک‌فوروارد ۴ از ۴، "
       "مونت‌کارلو ۰٫۰۴. ولی این از جست‌وجو در ۱۴۲٬۵۶۰ ردیف و تنها ۳۸ معاملهٔ OOS درآمده و جمع کانفیگ‌های انتخابی ریل ۲ در OOS "
       "زیان‌ده است، پس آن را فقط کاندیدای تست آینده می‌دانم، نه لبهٔ اثبات‌شده.")
    PW("")
    PW("**چیزهایی که مطمئن نیستیم:**")
    PW("- داده 6E فیوچرز نداریم و اسپات بدون حجم است؛ پس VWAP و باند ما با اسکرین کپشن تفاوت دارد.")
    PW("- کپشن ریل ۱ تریگر ورود را نمی‌گوید؛ سه خوانش کد شد و هر سه تست شد.")
    PW("- تفسیرهای ثابت‌شده توسط من: باند ۱ = k ضربدر سیگما و باند ۲ = 2k ضربدر سیگما؛ «کمینه RSI(17) در پول‌بک» = کمینهٔ "
       "۱۰ کندل قبل؛ «حد سود VWAP و Lower Band 1» = نصف در VWAP و نصف در باند مقابل؛ جدول تیک ۱۰ نماد غیر یورو یک قرارداد است.")
    PW("- نمونهٔ OOS بعضی نمادها کمتر از ۳۰ معامله است و نتیجه‌شان نامطمئن است.")
    PW("")
    return "\n".join(A) + "\n" + "\n".join(P)


if __name__ == "__main__":
    txt = main()
    REPORT.write_text(txt, encoding="utf-8")
    print("report bytes", len(txt))
