"""Instagram reels VWAP mean-reversion study: 11 symbols, 1m signal bars.

Reel 1 grid (per symbol): anchor 2 x k 5 x entry 3 x distance 2 x TP 3 x
stop 7 x time-of-day 3 x RSI(7) 2 x daily cap 2 = 15,120 rows.
Reel 2 grid (per symbol): k 5 x side 3 x distance 3 x TP 3 x stop 8 x
filters 6 x cap 2 = 12,960 rows (anchor 03:00 CT, reclaim entry, caption
start times fixed).

Discipline: every variant is fixed before the holdout; per symbol the IS-best
row is selected on IS only (2021-01-01..2024-06-30) and its OOS
(2024-07-01..2025-12-30) is then read; the full grid is reported anyway.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import multiprocessing as mp
import sys
import time
import traceback
from pathlib import Path
from typing import Dict, List, Sequence

THIS = Path(__file__).resolve()
ROOT = THIS.parents[2]
sys.path.insert(0, str(ROOT / "python"))

from six_indicator_strategies import run_study as SIX  # noqa: E402
from ict2024_ny_model import engine as ICT             # noqa: E402
from ig_reels_vwap import engine as E                   # noqa: E402

OUT = ROOT / "results" / "ig_reels_vwap"
STATE = OUT / "_state"
START = time.time()

LABELS = ["reel", "anchor", "k", "entry", "dist", "tp", "stop", "tod",
          "rsi7", "rsi17", "ibs", "drsi2", "cap", "side", "filters"]
DIMS_R1 = dict(anchor=E.ANCHOR_NAMES, k=E.K_VALUES, entry=E.ENTRIES,
               dist=["off", "t19_23"], tp=["tp_vwap", "tp_same_side", "tp_opp_band"],
               stop=["sl_40", "sl_95", "sl_150", "opp_band1", "opp_band2", "time_30", "time_60"],
               tod=["off", "drop_0500_0600", "after_0600"],
               rsi7=["off", "on"], cap=["unlimited", "one_per_day"])
DIMS_R2 = dict(k=E.K_VALUES, side=E.SIDES, dist=["caption", "off", "atr_half"],
               tp=["two_targets", "tp_vwap", "tp_opp_band"],
               stop=["caption_150_95", "sl_40", "sl_95", "sl_150", "opp_band1", "opp_band2", "time_30", "time_60"],
               filters=E.FILTERS, cap=["one_per_day", "unlimited"])
GRID_DIMS = {"R1": DIMS_R1, "R2": DIMS_R2}
REEL_DIMS = {"R1": ["anchor", "k", "entry", "dist", "tod", "rsi7", "cap", "tp", "stop"],
             "R2": ["k", "side", "dist", "filters", "cap", "tp", "stop"]}

GRID_COLS = [
    "symbol", "tf"] + LABELS + [
    "n_setups",
    "is_1_trades", "is_1_net_pct", "is_1_pf", "is_1_wr", "is_1_dd", "is_1_worst_day",
    "is_1_prop_pass", "is_valid", "is_score",
    "oos_1_trades", "oos_1_net_pct", "oos_1_pf", "oos_1_wr", "oos_1_dd", "oos_1_worst_day",
    "oos_1_prop_pass", "oos_1_avg_daily_usd",
    "is_005_net_pct", "oos_005_net_pct", "oos_005_dd",
    "full_1_trades", "full_1_net_pct", "full_1_dd", "full_005_net_pct",
    "wf_fixed", "mc_p12_breach", "mc_p8_pass", "mc_median_net_pct", "mc_median_maxdd_pct",
    "mc_p05_net_pct", "mc_p95_net_pct", "nb_positive_pct", "stable",
    "overfit_flags", "overfit_flag", "n_overfit_flags", "gate_label",
]
FLAG_ABBR = ICT_FA = {"SIGN_FLIP": "SF", "WF_LE_1_OF_4": "WF<=1", "MC_P12_GT_50": "MC>50",
                      "OOS_TRADES_LT_30": "TR<30", "OOS_PROP_FAIL": "PROP", "OOS_DD_GE_12": "DD>=12"}
GATE_ABBR = {"FAIL_PROP_OOS": "FPO", "FAIL_PROP": "FP", "PROMISING": "PROM",
             "ROBUST": "ROB", "WEAK": "WEAK", "FAIL_IS": "FI"}
ROUND = {"is_1_net_pct": 2, "is_1_pf": 2, "is_1_wr": 1, "is_1_dd": 2, "is_1_worst_day": 2,
         "is_score": 2, "oos_1_net_pct": 2, "oos_1_pf": 2, "oos_1_wr": 1, "oos_1_dd": 2,
         "oos_1_worst_day": 2, "oos_1_avg_daily_usd": 2, "is_005_net_pct": 2,
         "oos_005_net_pct": 2, "oos_005_dd": 2, "full_1_net_pct": 2, "full_1_dd": 2,
         "full_005_net_pct": 2, "mc_p12_breach": 3, "mc_p8_pass": 3, "mc_p05_net_pct": 2,
         "mc_p95_net_pct": 2, "mc_median_net_pct": 2, "mc_median_maxdd_pct": 2,
         "nb_positive_pct": 1}


def log(msg: str) -> None:
    print(f"[{time.time() - START:7.1f}s] {msg}", flush=True)


def write_csv(path: Path, rows: Sequence[dict], gz: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        if gz:
            with gzip.open(path, "wt", encoding="utf-8") as fh:
                pass
        else:
            path.write_text("", encoding="utf-8")
        return
    keys: List[str] = []
    for r in rows:
        for k in r:
            if not k.startswith("_") and k not in keys:
                keys.append(k)
    opener = (lambda: gzip.open(path, "wt", newline="", encoding="utf-8")) if gz else \
        (lambda: open(path, "w", newline="", encoding="utf-8"))
    with opener() as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            out = {}
            for k in keys:
                v = r.get(k, "")
                if isinstance(v, (bool, E.np.bool_)):
                    out[k] = bool(v)
                elif isinstance(v, (float, E.np.floating)):
                    out[k] = round(float(v), 6) if math.isfinite(float(v)) else ""
                elif isinstance(v, (int, E.np.integer)):
                    out[k] = int(v)
                else:
                    out[k] = v
            w.writerow(out)


def compact_grid(r: dict) -> dict:
    out = {}
    for k in GRID_COLS:
        v = r.get(k, "")
        if k == "overfit_flags":
            v = ",".join(FLAG_ABBR.get(x, x) for x in str(v).split(";") if x)
        elif k == "gate_label":
            v = GATE_ABBR.get(str(v), str(v))
        elif k in ROUND and isinstance(v, (float, int)) and not isinstance(v, bool):
            v = round(float(v), ROUND[k])
        out[k] = v
    return out


def clean(r: dict) -> dict:
    out = {}
    for k, v in r.items():
        if k.startswith("_"):
            continue
        if isinstance(v, (E.np.bool_, bool)):
            out[k] = bool(v)
        elif isinstance(v, (E.np.integer,)):
            out[k] = int(v)
        elif isinstance(v, (E.np.floating,)):
            out[k] = float(v)
        else:
            out[k] = v
    return out


# ---------------------------------------------------------------------------
# Config construction
# ---------------------------------------------------------------------------

def r1_cfg(anchor, k, entry, dist, tp, stop, tod, rsi7, cap) -> dict:
    return dict(
        reel="R1", anchor=anchor, k=float(k), entry=entry, dist=dist, tp=tp,
        stop=stop, tod=tod, rsi7=rsi7, rsi17="off", ibs="off", drsi2="off",
        cap=cap, side="both", filters="rsi7_on" if rsi7 == "on" else "off",
        entry_l=E.ENTRIES.index(entry), entry_s=E.ENTRIES.index(entry),
        dist_l=E.DIST_MODES[dist], dist_s=E.DIST_MODES[dist],
        tod_mode=E.TOD_MODES[tod], rsi7_mode=1 if rsi7 == "on" else 0,
        rsi17_l=0, ibs_s=0, drsi2_l=0, cap_on=1 if cap == "one_per_day" else 0,
        allow_l=1, allow_s=1, tp_mode={"tp_vwap": 0, "tp_same_side": 1, "tp_opp_band": 2}[tp],
        stop_mode=E.STOP_MODES[stop])


FILTER_MAP = {"caption": (1, 1, 1, 1), "off": (0, 0, 0, 0), "no_rsi7": (0, 1, 1, 1),
              "no_rsi17": (1, 0, 1, 1), "no_ibs": (1, 1, 0, 1), "no_drsi2": (1, 1, 1, 0)}


def r2_cfg(k, side, dist, tp, stop, filters, cap) -> dict:
    r7, r17, ibs, dr2 = FILTER_MAP[filters]
    if dist == "caption":
        dl, ds = 2, 1
    elif dist == "off":
        dl, ds = 0, 0
    else:
        dl, ds = 3, 3
    return dict(
        reel="R2", anchor="ct_0300", k=float(k), entry="reclaim", dist=dist, tp=tp,
        stop=stop, tod="caption", rsi7="on" if r7 else "off",
        rsi17="on" if r17 else "off", ibs="on" if ibs else "off",
        drsi2="on" if dr2 else "off", cap=cap, side=side, filters=filters,
        entry_l=0, entry_s=0, dist_l=dl, dist_s=ds, tod_mode=0, rsi7_mode=r7,
        rsi17_l=r17, ibs_s=ibs, drsi2_l=dr2, cap_on=1 if cap == "one_per_day" else 0,
        allow_l=1 if side in ("both", "long") else 0,
        allow_s=1 if side in ("both", "short") else 0,
        start_l=420, start_s=360,
        tp_mode={"two_targets": 3, "tp_vwap": 0, "tp_opp_band": 2}[tp],
        stop_mode=E.STOP_MODES[stop])


CAPTION_R1 = dict(anchor="ct_0300", k=0.75, entry="close_out", dist="t19_23",
                  tp="tp_opp_band", stop="sl_95", tod="after_0600", rsi7="on",
                  cap="unlimited")
CAPTION_R1_ANY_ENTRY = CAPTION_R1    # caption has no entry trigger; see report
CAPTION_R2 = dict(k=0.75, side="both", dist="caption", tp="two_targets",
                  stop="caption_150_95", filters="caption", cap="one_per_day")


def det_key_r1(cfg: dict):
    return (cfg["anchor"], cfg["k"], cfg["entry_l"], cfg["dist_l"], cfg["tod_mode"],
            cfg["rsi7_mode"], cfg["cap_on"], cfg["allow_l"], cfg["allow_s"],
            cfg.get("start_l"), cfg.get("start_s"))


def det_key_r2(cfg: dict):
    return ("R2", cfg["anchor"], cfg["k"], cfg["dist_l"], cfg["dist_s"], cfg["rsi7_mode"],
            cfg["rsi17_l"], cfg["ibs_s"], cfg["drsi2_l"], cfg["cap_on"],
            cfg["allow_l"], cfg["allow_s"], cfg["entry_l"], cfg["entry_s"],
            cfg.get("start_l"), cfg.get("start_s"))


def grid_cfgs(reel: str) -> List[dict]:
    out = []
    if reel == "R1":
        for anchor in DIMS_R1["anchor"]:
            for k in DIMS_R1["k"]:
                for entry in DIMS_R1["entry"]:
                    for dist in DIMS_R1["dist"]:
                        for tp in DIMS_R1["tp"]:
                            for stop in DIMS_R1["stop"]:
                                for tod in DIMS_R1["tod"]:
                                    for rsi7 in DIMS_R1["rsi7"]:
                                        for cap in DIMS_R1["cap"]:
                                            out.append(r1_cfg(anchor, k, entry, dist, tp, stop,
                                                              tod, rsi7, cap))
    else:
        for k in DIMS_R2["k"]:
            for side in DIMS_R2["side"]:
                for dist in DIMS_R2["dist"]:
                    for tp in DIMS_R2["tp"]:
                        for stop in DIMS_R2["stop"]:
                            for filters in DIMS_R2["filters"]:
                                for cap in DIMS_R2["cap"]:
                                    out.append(r2_cfg(k, side, dist, tp, stop, filters, cap))
    return out


def add_cell_stability(rows: List[dict], reel: str) -> None:
    dims = REEL_DIMS[reel]
    names = GRID_DIMS[reel]
    by = {tuple(r[d] if not isinstance(r[d], float) else float(r[d]) for d in dims): r
          for r in rows}
    for r in rows:
        vals = [r[d] if not isinstance(r[d], float) else float(r[d]) for d in dims]
        nb = []
        for di, d in enumerate(dims):
            for opt in names[d]:
                o = opt if not isinstance(opt, float) else float(opt)
                if o == vals[di]:
                    continue
                k = list(vals)
                k[di] = o
                oo = by.get(tuple(k))
                if oo is not None:
                    nb.append(oo)
        pos = sum(1 for o in nb if o["oos_1_net_pct"] > 0 and o["oos_1_trades"] > 0)
        frac = pos / len(nb) if nb else 0.0
        r["nb_positive_pct"] = round(frac * 100.0, 2)
        r["stable"] = bool(frac >= 0.60 and r["oos_1_net_pct"] > 0)
        mcp = r.get("mc_p12_breach", "")
        mcp = None if mcp in ("", None) else float(mcp)
        r["gate_label"] = ICT.gate_label(
            r["is_valid"], r["is_1_net_pct"], r["is_1_prop_pass"],
            dict(net_pct=r["oos_1_net_pct"], trades=r["oos_1_trades"],
                 prop_pass=r["oos_1_prop_pass"]),
            int(r["wf_fixed"]), r["stable"], mcp)
        flags = ICT.overfit_flags(r)
        r["overfit_flags"] = flags
        r["overfit_flag"] = bool(flags)
        r["n_overfit_flags"] = len([x for x in flags.split(";") if x])


def pick_is(rows: List[dict]) -> dict:
    valid = [r for r in rows if r["is_valid"] and r["is_1_net_pct"] > 0]
    if valid:
        return max(valid, key=lambda r: (r["is_score"], r["is_1_net_pct"], -r["is_1_dd"]))
    ge = [r for r in rows if r["is_1_trades"] >= 30]
    if ge:
        return max(ge, key=lambda r: (r["is_1_net_pct"], -r["is_1_dd"]))
    return max(rows, key=lambda r: (r["is_1_trades"], r["is_1_net_pct"], -r["is_1_dd"]))


def trade_list(trades: dict, symbol: str, tf: int, cfg: dict, role: str) -> List[dict]:
    import datetime as dt
    out = []
    for i in range(len(trades["r"])):
        ets = int(trades["entry_ts"][i])
        xts = int(trades["exit_ts"][i])
        ed = dt.date(1970, 1, 1) + dt.timedelta(days=(ets // 86400000))
        row = dict(role=role, symbol=symbol, tf=int(tf))
        for x in LABELS:
            row[x] = cfg.get(x, "")
        row.update(entry_ts=ets, exit_ts=xts, entry_date=ed.isoformat(),
                   exit_date=trades["exit_date"][i], dir=int(trades["dir"][i]),
                   entry_px=round(float(trades["entry_px"][i]), 6),
                   exit_px=round(float(trades["exit_px"][i]), 6),
                   r=round(float(trades["r"][i]), 6),
                   reason=E.REASON.get(int(trades["reason"][i]), str(int(trades["reason"][i]))),
                   hold_sec=round((xts - ets) / 1000.0, 1))
        out.append(row)
    return out


def run_reel(ctx, reel: str) -> dict:
    t0 = time.time()
    cfgs = grid_cfgs(reel)
    rows: List[dict] = []
    groups: Dict[tuple, List[dict]] = {}
    for cfg in cfgs:
        key = det_key_r1(cfg) if reel == "R1" else det_key_r2(cfg)
        groups.setdefault(key, []).append(cfg)
    for key, lst in groups.items():
        c0 = lst[0]
        st = E.detect(ctx, 1, c0["anchor"], c0["k"], c0["entry_l"], c0["entry_s"],
                      c0["dist_l"], c0["dist_s"], c0["tod_mode"], c0["rsi7_mode"],
                      c0["rsi17_l"], c0["ibs_s"], c0["drsi2_l"], c0["cap_on"],
                      c0["allow_l"], c0["allow_s"], c0.get("start_l"), c0.get("start_s"))
        for cfg in lst:
            row, _ = E.eval_config(ctx, 1, cfg, setups=st)
            rows.append(row)
        del st
    add_cell_stability(rows, reel)
    rows_c = [clean(r) for r in rows]
    sel = pick_is(rows_c)
    # caption config row
    if reel == "R1":
        cap_cfg = r1_cfg(**CAPTION_R1)
    else:
        cap_cfg = r2_cfg(**CAPTION_R2)
    same = [r for r in rows_c if all(
        (abs(float(r[d]) - float(cap_cfg[d])) < 1e-9 if isinstance(cap_cfg[d], (int, float)) else r[d] == cap_cfg[d])
        for d in REEL_DIMS[reel])]
    cap_row = same[0] if same else None
    sel_cfg = None
    for c in cfgs:
        ok = True
        for d in REEL_DIMS[reel]:
            if isinstance(c[d], float):
                if abs(c[d] - float(sel[d])) > 1e-9:
                    ok = False
                    break
            elif c[d] != sel[d]:
                ok = False
                break
        if ok:
            sel_cfg = c
            break
    if sel_cfg is None:
        raise RuntimeError(f"selected config not found {reel} {ctx['symbol']}")
    tr_sel = E.simulate_trades(ctx, E.detect(
        ctx, 1, sel_cfg["anchor"], sel_cfg["k"], sel_cfg["entry_l"], sel_cfg["entry_s"],
        sel_cfg["dist_l"], sel_cfg["dist_s"], sel_cfg["tod_mode"], sel_cfg["rsi7_mode"],
        sel_cfg["rsi17_l"], sel_cfg["ibs_s"], sel_cfg["drsi2_l"], sel_cfg["cap_on"],
        sel_cfg["allow_l"], sel_cfg["allow_s"], sel_cfg.get("start_l"), sel_cfg.get("start_s")),
        sel_cfg["k"], sel_cfg["tp_mode"], sel_cfg["stop_mode"])
    tr_cap = E.simulate_trades(ctx, E.detect(
        ctx, 1, cap_cfg["anchor"], cap_cfg["k"], cap_cfg["entry_l"], cap_cfg["entry_s"],
        cap_cfg["dist_l"], cap_cfg["dist_s"], cap_cfg["tod_mode"], cap_cfg["rsi7_mode"],
        cap_cfg["rsi17_l"], cap_cfg["ibs_s"], cap_cfg["drsi2_l"], cap_cfg["cap_on"],
        cap_cfg["allow_l"], cap_cfg["allow_s"], cap_cfg.get("start_l"), cap_cfg.get("start_s")),
        cap_cfg["k"], cap_cfg["tp_mode"], cap_cfg["stop_mode"])
    log(f"{ctx['symbol']} {reel}: rows={len(rows_c)} det={len(groups)} "
        f"IS-sel={sel['anchor']}/{sel['k']}/{sel['entry']}/{sel['dist']}/{sel['tp']}/{sel['stop']}/"
        f"{sel['tod']}/{sel['rsi7']}/{sel['cap']} IS={sel['is_1_net_pct']:.2f}% "
        f"OOS={sel['oos_1_net_pct']:.2f}% gate={sel['gate_label']} ({time.time() - t0:.1f}s)")
    return dict(rows=rows_c, selected=clean(sel), caption=clean(cap_row) if cap_row else None,
                sel_trades=trade_list(tr_sel, ctx["symbol"], 1, sel_cfg, f"is_selected_{reel}"),
                cap_trades=trade_list(tr_cap, ctx["symbol"], 1, cap_cfg, f"caption_{reel}"))


def run_symbol(args) -> dict:
    symbol, reels, force, tfs = args
    try:
        STATE.mkdir(parents=True, exist_ok=True)
        status = []
        for reel in reels:
            path = STATE / f"state_{reel}_{symbol}.json"
            if path.exists() and not force:
                st = json.loads(path.read_text(encoding="utf-8"))
                if st.get("complete"):
                    status.append((reel, "cached"))
                    continue
            t0 = time.time()
            ctx = E.build_ctx(symbol, tfs=[1] + list(tfs))
            out = run_reel(ctx, reel)
            out["symbol"] = symbol
            out["reel"] = reel
            out["complete"] = True
            path.write_text(json.dumps(out), encoding="utf-8")
            log(f"{symbol} {reel} done in {time.time() - t0:.1f}s -> {path.name}")
            status.append((reel, "ok"))
            del ctx, out
        return dict(symbol=symbol, status=status)
    except Exception:
        traceback.print_exc()
        return dict(symbol=symbol, status="error")


def assemble() -> None:
    import gzip
    symbols = [s["symbol"] for s in E.ORB.SYMBOLS]
    OUT.mkdir(parents=True, exist_ok=True)
    main_rows: List[dict] = []
    wf_rows: List[dict] = []
    mc_rows: List[dict] = []
    tr_sel: List[dict] = []
    tr_cap: List[dict] = []
    summary = {}
    for reel in ("R1", "R2"):
        grep: List[dict] = []
        gates = {}
        oos_pos = 0
        oos_pos30 = 0
        is_valid = 0
        both30 = 0
        for sym in symbols:
            p = STATE / f"state_{reel}_{sym}.json"
            if not p.exists():
                log(f"WARNING missing state {p.name}")
                continue
            st = json.loads(p.read_text(encoding="utf-8"))
            grep += st["rows"]
            for r in st["rows"]:
                gates[r["gate_label"]] = gates.get(r["gate_label"], 0) + 1
                if r["oos_1_net_pct"] > 0 and r["oos_1_trades"] > 0:
                    oos_pos += 1
                if r["oos_1_net_pct"] > 0 and r["oos_1_trades"] >= 30:
                    oos_pos30 += 1
                if r["is_valid"]:
                    is_valid += 1
                    if r["oos_1_net_pct"] > 0 and r["oos_1_trades"] >= 30:
                        both30 += 1
            for role, r in (("is_selected", st["selected"]), ("caption", st["caption"])):
                if r is None:
                    continue
                rr = dict(role=role, **r)
                rr["role"] = role
                main_rows.append(rr)
                cfg = "|".join(str(r[x]) for x in LABELS)
                for fi, (tr_end, te_start, te_end) in enumerate(SIX.FOLDS):
                    wf_rows.append(dict(symbol=r["symbol"], tf=r["tf"], reel=reel, role=role, config=cfg,
                                        fold=fi + 1, train_end=tr_end, test_start=te_start,
                                        test_end=te_end, test_net_pct=r[f"wf_f{fi + 1}_net"],
                                        test_trades=r[f"wf_f{fi + 1}_trades"],
                                        test_prop_pass=r[f"wf_f{fi + 1}_prop"]))
                mc_rows.append(dict(symbol=r["symbol"], tf=r["tf"], reel=reel, role=role, config=cfg,
                                    mc_paths=1000, trades=r["full_1_trades"],
                                    mc_p12_breach=r["mc_p12_breach"], mc_p8_pass=r["mc_p8_pass"],
                                    mc_p10_pass=r["mc_p10_pass"],
                                    mc_p_daily5_breach=r["mc_p_daily5_breach"],
                                    mc_median_net_pct=r["mc_median_net_pct"],
                                    mc_median_maxdd_pct=r["mc_median_maxdd_pct"],
                                    mc_p05_net_pct=r["mc_p05_net_pct"],
                                    mc_p95_net_pct=r["mc_p95_net_pct"]))
            tr_sel += st.get("sel_trades", [])
            tr_cap += st.get("cap_trades", [])
        write_csv(OUT / f"grid_{'reel1' if reel == 'R1' else 'reel2'}.csv.gz",
                  [compact_grid(r) for r in grep], gz=True)
        summary[reel] = dict(rows=len(grep), gates=gates, oos_pos=oos_pos, oos_pos30=oos_pos30,
                             is_valid=is_valid, both_pos30=both30)
        log(f"assembled {reel}: rows={len(grep)} gates={gates} oos_pos={oos_pos} "
            f"is_valid={is_valid} both30={both30}")
    write_csv(OUT / "main_results.csv", main_rows)
    write_csv(OUT / "walk_forward.csv", wf_rows)
    write_csv(OUT / "monte_carlo.csv", mc_rows)
    write_csv(OUT / "trades_selected.csv", tr_sel)
    write_csv(OUT / "trades_caption.csv", tr_cap)
    (OUT / "_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    log(f"main={len(main_rows)} wf={len(wf_rows)} mc={len(mc_rows)} "
        f"trades_sel={len(tr_sel)} trades_cap={len(tr_cap)}")
    print(json.dumps(summary, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--symbol", type=str, default="")
    ap.add_argument("--reels", type=str, default="R1,R2")
    ap.add_argument("--tfs", type=str, default="")
    ap.add_argument("--assemble-only", action="store_true")
    a = ap.parse_args()
    reels = [x for x in a.reels.split(",") if x]
    tfs = [int(x) for x in a.tfs.split(",") if x]
    if a.assemble_only:
        assemble()
        return
    symbols = [s["symbol"] for s in E.ORB.SYMBOLS]
    if a.symbol:
        res = run_symbol((a.symbol, reels, a.force, tfs))
        log(f"single {res}")
    else:
        jobs = [(s, reels, a.force, tfs) for s in symbols]
        with mp.Pool(a.workers) as pool:
            for res in pool.imap_unordered(run_symbol, jobs):
                log(f"job {res}")
    if not a.symbol:
        assemble()


if __name__ == "__main__":
    main()
