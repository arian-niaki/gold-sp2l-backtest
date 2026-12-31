"""ORB "THE MAX WAY" study: grids, state cache and assembly.

Studies
  * pair : SPXUSD + NDXUSD confluence ablation (pure .. stack5), both legs.
  * single : 11 symbols, single-symbol adapted version with optional SPX/NDX
    ORB-break regime filter (gold third leg = gold with own conditions +
    regime filter).

Discipline: every variant is fixed before the holdout; per (symbol, cell) the
IS-best row is chosen on IS only (2021-01-01..2024-06-30) and its OOS
(2024-07-01..2025-12-30) is then read.  State per symbol in
results/orb_max_way/_state/ so a stopped run resumes.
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

import numpy as np

THIS = Path(__file__).resolve()
ROOT = THIS.parents[2]
sys.path.insert(0, str(ROOT / "python"))

from ict2024_ny_model import engine as ICT             # noqa: E402
from ig_reels_vwap import engine as VW                 # noqa: E402
from orb_max_way import engine as E                    # noqa: E402

OUT = ROOT / "results" / "orb_max_way"
STATE = OUT / "_state"
START = time.time()
SYMBOLS = [s["symbol"] for s in E.ORB.SYMBOLS]
PAIR_LEGS = ["spx", "ndx"]
INDEX_SYMBOLS = ("SPXUSD", "NDXUSD")

SINGLE_LABELS = ["orb_w", "tf", "brk", "mid", "trend", "three", "regime",
                 "stop", "target", "reentry"]
PAIR_LABELS = ["leg", "orb_w", "tf", "brk", "mode", "level", "conds", "trend",
               "stop", "target", "reentry"]
SINGLE_DIMS = dict(orb_w=E.ORB_WINDOWS, tf=E.TFS, brk=E.BRKS, mid=["on", "off"],
                   trend=E.TREND_ALL, three=["on", "off"], regime=["off", "on"],
                   stop=E.STOPS, target=E.TARGETS, reentry=E.REENTRIES)
PAIR_DIMS = dict(orb_w=E.ORB_WINDOWS, tf=E.TFS, brk=E.BRKS,
                 mode=[m[0] for m in E.PAIR_MODES],
                 trend=["na", "vwap", "ema20_5m", "ema9_21_5m"],
                 stop=E.STOPS, target=E.TARGETS, reentry=E.REENTRIES)
PAIR_STAB = ["orb_w", "tf", "brk", "mode", "trend", "stop", "target", "reentry"]

METRIC_KEYS = ["trades", "net_pct", "pf", "wr", "dd", "worst_day", "prop_pass",
               "fast_pnl", "worst_month", "losing_months", "avg_daily_usd"]
FLAG_ABBR = {"SIGN_FLIP": "SF", "WF_LE_1_OF_4": "WF<=1", "MC_P12_GT_50": "MC>50",
             "OOS_TRADES_LT_30": "TR<30", "OOS_PROP_FAIL": "PROP", "OOS_DD_GE_12": "DD>=12"}
GATE_ABBR = {"FAIL_PROP_OOS": "FPO", "FAIL_PROP": "FP", "PROMISING": "PROM",
             "ROBUST": "ROB", "WEAK": "WEAK", "FAIL_IS": "FI"}
GRID_COLS = (["symbol", "tf"] + SINGLE_LABELS + ["n_cand"]
             + [f"{p}{k}" for p in ("is_1_", "oos_1_", "full_1_", "is_005_", "oos_005_", "full_005_")
                for k in METRIC_KEYS]
             + ["is_valid", "is_score", "wf_fixed",
                "wf_f1_net", "wf_f1_trades", "wf_f1_prop", "wf_f2_net", "wf_f2_trades",
                "wf_f2_prop", "wf_f3_net", "wf_f3_trades", "wf_f3_prop",
                "wf_f4_net", "wf_f4_trades", "wf_f4_prop",
                "mc_p12_breach", "mc_p8_pass", "mc_p10_pass", "mc_p_daily5_breach",
                "mc_median_net_pct", "mc_median_maxdd_pct", "mc_p05_net_pct",
                "mc_p95_net_pct", "nb_positive_pct", "stable", "overfit_flags",
                "overfit_flag", "n_overfit_flags", "gate_label"])
PAIR_COLS = (["leg", "tf"] + PAIR_LABELS + ["n_cand"]
             + GRID_COLS[len(["symbol", "tf"] + SINGLE_LABELS + ["n_cand"]):])
ROUND = {f"{p}{k}": (3 if k == "pf" or k == "is_score" or k == "mc_p12_breach"
                     else 2 if k not in ("trades", "prop_pass", "losing_months") else 0)
         for p in ("is_1_", "oos_1_", "full_1_", "is_005_", "oos_005_", "full_005_")
         for k in METRIC_KEYS}
ROUND.update({"nb_positive_pct": 1, "mc_p8_pass": 3, "mc_p10_pass": 3,
              "mc_p_daily5_breach": 3, "mc_p05_net_pct": 2, "mc_p95_net_pct": 2,
              "mc_median_net_pct": 2, "mc_median_maxdd_pct": 2})

REEL = dict(orb_w=5, tf=1, brk="touch", stop="orb", target="2r", reentry="no")
REEL_CLOSE = dict(REEL, brk="close")


def log(msg: str) -> None:
    print(f"[{time.time() - START:7.1f}s] {msg}", flush=True)


def clean(r: dict) -> dict:
    out = {}
    for k, v in r.items():
        if k.startswith("_"):
            continue
        if isinstance(v, (E.np.bool_, bool, np.bool_)):
            out[k] = bool(v)
        elif isinstance(v, (np.integer,)):
            out[k] = int(v)
        elif isinstance(v, (np.floating, float)):
            out[k] = float(v)
        else:
            out[k] = v
    return out


def compact(r: dict, cols: Sequence[str]) -> dict:
    out = {}
    for k in cols:
        v = r.get(k, "")
        if k == "overfit_flags":
            v = ",".join(FLAG_ABBR.get(x, x) for x in str(v).split(";") if x)
        elif k == "gate_label":
            v = GATE_ABBR.get(str(v), str(v))
        elif k in ROUND and isinstance(v, (float, int)) and not isinstance(v, bool):
            v = round(float(v), ROUND[k])
        elif isinstance(v, float):
            v = round(v, 4) if math.isfinite(v) else ""
        out[k] = v
    return out


def write_csv(path: Path, rows: Sequence[dict], gz: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    keys: List[str] = []
    for r in rows:
        for k in r:
            if not k.startswith("_") and k not in keys:
                keys.append(k)
    opener = ((lambda: gzip.open(path, "wt", newline="", encoding="utf-8")) if gz
              else (lambda: open(path, "w", newline="", encoding="utf-8")))
    with opener() as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            out = {}
            for k in keys:
                v = r.get(k, "")
                if isinstance(v, (bool, np.bool_)):
                    out[k] = bool(v)
                elif isinstance(v, (float, np.floating)):
                    out[k] = round(float(v), 6) if math.isfinite(float(v)) else ""
                elif isinstance(v, (int, np.integer)):
                    out[k] = int(v)
                else:
                    out[k] = v
            w.writerow(out)


# ---------------------------------------------------------------------------
# Config spaces
# ---------------------------------------------------------------------------

def single_cfgs(symbol: str) -> List[dict]:
    regs = ["off"] if symbol in INDEX_SYMBOLS else ["off", "on"]
    out = []
    for W in E.ORB_WINDOWS:
        for tf in E.TFS:
            for brk in E.BRKS:
                for mid in ("on", "off"):
                    for trend in E.TREND_ALL:
                        for three in ("on", "off"):
                            for regime in regs:
                                for stop in E.STOPS:
                                    for target in E.TARGETS:
                                        for re in E.REENTRIES:
                                            out.append(dict(orb_w=W, tf=tf, brk=brk, mid=mid,
                                                            trend=trend, three=three, regime=regime,
                                                            stop=stop, target=target, reentry=re))
    return out


def pair_cfgs() -> List[dict]:
    out = []
    for leg in PAIR_LEGS:
        for W in E.ORB_WINDOWS:
            for tf in E.TFS:
                for brk in E.BRKS:
                    for (mode, level, conds, uses_trend) in E.PAIR_MODES:
                        trends = E.TRENDS if uses_trend else ["na"]
                        for trend in trends:
                            for stop in E.STOPS:
                                for target in E.TARGETS:
                                    for re in E.REENTRIES:
                                        out.append(dict(leg=leg, orb_w=W, tf=tf, brk=brk,
                                                        mode=mode, level=level, conds=conds,
                                                        trend=trend, stop=stop, target=target,
                                                        reentry=re))
    return out


def det_key_single(c: dict):
    return (c["orb_w"], c["tf"], c["brk"], c["mid"], c["trend"], c["three"], c["regime"])


def det_key_pair(c: dict):
    return (c["leg"], c["orb_w"], c["tf"], c["brk"], c["mode"], c["trend"])


# ---------------------------------------------------------------------------
# Stability, gates, selection
# ---------------------------------------------------------------------------

def add_stability(rows: List[dict], dims: Sequence[str], space: Dict[str, Sequence], labels: Sequence[str]) -> None:
    by = {}
    for r in rows:
        by[tuple(r[d] for d in dims)] = r
    for r in rows:
        vals = [r[d] for d in dims]
        nb = []
        for di, d in enumerate(dims):
            for opt in space[d]:
                if opt == vals[di]:
                    continue
                k = list(vals)
                k[di] = opt
                o = by.get(tuple(k))
                if o is not None:
                    nb.append(o)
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


def eval_one(ctx, cfg: dict, cand: dict, labels: Sequence[str], tag: str) -> dict:
    tr = E.simulate(ctx, cand, cfg["stop"], cfg["target"], cfg["reentry"])
    key = "|".join(f"{x}={cfg[x]}" for x in labels)
    seed = 20270101 + (int(hashlib.md5(key.encode()).hexdigest()[:8], 16) % 1000000)
    ev = VW.evaluate_trades_cond(None, tr, ctx["symbol"], int(cfg["tf"]), seed)
    row = dict(symbol=ctx["symbol"], tf=int(cfg["tf"]))
    for x in labels:
        row[x] = cfg[x]
    row["n_cand"] = int(tr["n_cand"])
    for pref, evk in (("is_1_", "mis"), ("oos_1_", "moos"), ("full_1_", "mfull1"),
                      ("is_005_", "mis05"), ("oos_005_", "moos05"), ("full_005_", "mfull05")):
        row.update(ICT._metric_block(ev[evk], pref))
    row["is_valid"] = bool(ev["is_valid"])
    row["is_score"] = float(ev["is_score"])
    row["wf_fixed"] = int(ev["wf_fixed"])
    for fi, fd in enumerate(ev["wf_folds"]):
        row[f"wf_f{fi + 1}_net"] = fd["test_net"]
        row[f"wf_f{fi + 1}_trades"] = fd["test_trades"]
        row[f"wf_f{fi + 1}_prop"] = fd["test_prop_pass"]
    for k in ("mc_p12_breach", "mc_p8_pass", "mc_p10_pass", "mc_p_daily5_breach",
              "mc_median_net_pct", "mc_median_maxdd_pct", "mc_p05_net_pct", "mc_p95_net_pct"):
        row[k] = ev["mc"][k]
    return row, tr


def trade_list(tr: dict, symbol: str, role: str, cfg: dict, labels: Sequence[str]) -> List[dict]:
    out = []
    for i in range(len(tr["r"])):
        ets = int(tr["entry_ts"][i])
        xts = int(tr["exit_ts"][i])
        row = dict(role=role, symbol=symbol)
        for x in labels:
            row[x] = cfg[x]
        row.update(entry_ts=ets, exit_ts=xts, entry_date=tr["exit_date"][i], exit_date=tr["exit_date"][i],
                   dir=int(tr["dir"][i]), entry_px=round(float(tr["entry_px"][i]), 6),
                   r=round(float(tr["r"][i]), 6),
                   reason=E.REASON.get(int(tr["reason"][i]), str(int(tr["reason"][i]))),
                   hold_sec=round((xts - ets) / 1000.0, 1))
        out.append(row)
    return out


# ---------------------------------------------------------------------------
# Pair joint reference (saved for the single-symbol regime filter)
# ---------------------------------------------------------------------------

def prep_joint(force: bool = False) -> Path:
    STATE.mkdir(parents=True, exist_ok=True)
    path = STATE / "pair_joint.npz"
    if path.exists() and not force:
        return path
    spx = E.build_ctx("SPXUSD")
    ndx = E.build_ctx("NDXUSD")
    arrs = {"days": spx["et_keys"]}
    for W in E.ORB_WINDOWS:
        for tf in E.TFS:
            for brk in E.BRKS:
                j = E.pair_joint(spx, ndx, W, tf, brk)
                arrs[f"{W}|{tf}|{brk}|up"] = j["up"]
                arrs[f"{W}|{tf}|{brk}|dn"] = j["dn"]
    np.savez_compressed(path, **arrs)
    log(f"pair_joint saved {path.name}")
    return path


def load_joint_for(ctx) -> Dict[str, Dict[str, np.ndarray]]:
    d = np.load(STATE / "pair_joint.npz")
    pdays = d["days"]
    j = np.searchsorted(pdays, ctx["et_keys"])
    jc = np.clip(j, 0, len(pdays) - 1)
    ok = pdays[jc] == ctx["et_keys"]
    out = {}
    for W in E.ORB_WINDOWS:
        for tf in E.TFS:
            for brk in E.BRKS:
                up = np.where(ok, d[f"{W}|{tf}|{brk}|up"][jc], -1).astype(np.int64)
                dn = np.where(ok, d[f"{W}|{tf}|{brk}|dn"][jc], -1).astype(np.int64)
                out[f"{W}|{tf}|{brk}"] = dict(up=up, dn=dn)
    return out


# ---------------------------------------------------------------------------
# Workers
# ---------------------------------------------------------------------------

def run_single(symbol: str, force: bool) -> dict:
    STATE.mkdir(parents=True, exist_ok=True)
    path = STATE / f"state_{symbol}.json"
    if path.exists() and not force:
        st = json.loads(path.read_text(encoding="utf-8"))
        if st.get("complete"):
            return dict(key=symbol, status="cached")
    try:
        t0 = time.time()
        ctx = E.build_ctx(symbol)
        joint = load_joint_for(ctx)
        cfgs = single_cfgs(symbol)
        groups: Dict[tuple, List[dict]] = {}
        for c in cfgs:
            groups.setdefault(det_key_single(c), []).append(c)
        rows: List[dict] = []
        for key, lst in groups.items():
            W, tf, brk, mid, trend, three, regime = key
            c0 = lst[0]
            jt = joint[f"{W}|{tf}|{brk}"]
            cand = E.detect(ctx, None, W, tf, brk, False, mid == "on", trend != "off",
                            three == "on", regime == "on", trend, joint=jt)
            for c in lst:
                row, _ = eval_one(ctx, c, cand, SINGLE_LABELS, "single")
                rows.append(row)
        rows = [clean(r) for r in rows]
        space = dict(SINGLE_DIMS)
        if symbol in INDEX_SYMBOLS:
            space["regime"] = ["off"]
        add_stability(rows, SINGLE_LABELS, space, SINGLE_LABELS)
        sel = pick_is(rows)
        roles = {}
        match = lambda r, d: all(r[k] == v for k, v in d.items())
        # pure ORB baseline (reel defaults, all own conditions off)
        base = dict(REEL, mid="off", trend="off", three="off", regime="off")
        close_base = dict(REEL_CLOSE, mid="off", trend="off", three="off", regime="off")
        # own stack (reel defaults, all own conditions on; regime on for non-index)
        stack = dict(REEL, mid="on", trend="vwap", three="on",
                     regime="off" if symbol in INDEX_SYMBOLS else "on")
        close_stack = dict(REEL_CLOSE, mid="on", trend="vwap", three="on",
                           regime="off" if symbol in INDEX_SYMBOLS else "on")
        for role, d in (("pure_orb", base), ("pure_orb_close", close_base),
                        ("stack", stack), ("stack_close", close_stack)):
            m = [r for r in rows if match(r, d)]
            if m:
                roles[role] = clean(m[0])
        sel_cfg = {k: sel[k] for k in SINGLE_LABELS}
        cand = E.detect(ctx, None, sel_cfg["orb_w"], sel_cfg["tf"], sel_cfg["brk"], False,
                        sel_cfg["mid"] == "on", sel_cfg["trend"] != "off", sel_cfg["three"] == "on",
                        sel_cfg["regime"] == "on", sel_cfg["trend"],
                        joint=joint[f"{sel_cfg['orb_w']}|{sel_cfg['tf']}|{sel_cfg['brk']}"])
        tr_sel = E.simulate(ctx, cand, sel_cfg["stop"], sel_cfg["target"], sel_cfg["reentry"])
        sel_trades = trade_list(tr_sel, symbol, "is_selected_single", sel_cfg, SINGLE_LABELS)
        st = dict(symbol=symbol, complete=True, rows=rows, selected=clean(sel), roles=roles,
                  sel_trades=sel_trades, secs=round(time.time() - t0, 1))
        path.write_text(json.dumps(st), encoding="utf-8")
        gate = {g: sum(1 for r in rows if r["gate_label"] == g) for g in set(r["gate_label"] for r in rows)}
        log(f"{symbol}: rows={len(rows)} gates={gate} SEL={sel_cfg} IS={sel['is_1_net_pct']:.2f}% "
            f"OOS={sel['oos_1_net_pct']:.2f}% gate={sel['gate_label']} ({time.time() - t0:.1f}s)")
        del ctx
        return dict(key=symbol, status="ok")
    except Exception:
        traceback.print_exc()
        return dict(key=symbol, status="error")


def run_pair(leg: str, force: bool) -> dict:
    STATE.mkdir(parents=True, exist_ok=True)
    path = STATE / f"state_pair_{leg}.json"
    if path.exists() and not force:
        st = json.loads(path.read_text(encoding="utf-8"))
        if st.get("complete"):
            return dict(key=f"pair_{leg}", status="cached")
    try:
        t0 = time.time()
        spx = E.build_ctx("SPXUSD")
        ndx = E.build_ctx("NDXUSD")
        traded, ref = (spx, ndx) if leg == "spx" else (ndx, spx)
        cfgs = [c for c in pair_cfgs() if c["leg"] == leg]
        groups: Dict[tuple, List[dict]] = {}
        for c in cfgs:
            groups.setdefault(det_key_pair(c), []).append(c)
        rows: List[dict] = []
        for key, lst in groups.items():
            lg, W, tf, brk, mode, trend = key
            _, level, conds, uses_trend = E.PAIR_MODE_MAP[mode]
            cand = E.detect(traded, ref, W, tf, brk, "c2" in conds, "c3" in conds,
                            "c4" in conds, "c5" in conds, False, trend)
            for c in lst:
                row, _ = eval_one(traded, c, cand, PAIR_LABELS, "pair")
                rows.append(row)
        rows = [clean(r) for r in rows]
        space = dict(PAIR_DIMS)
        add_stability(rows, PAIR_STAB, space, PAIR_LABELS)
        sel = pick_is(rows)
        roles = {}
        match = lambda r, d: all(r[k] == v for k, v in d.items())
        for role, mode, trend, brk in (
                ("pair_pure", "pure", "na", "touch"),
                ("pair_stack", "stack5", "vwap", "touch"),
                ("pair_pure_close", "pure", "na", "close"),
                ("pair_stack_close", "stack5", "vwap", "close")):
            d = dict(REEL, mode=mode, trend=trend, brk=brk)
            m = [r for r in rows if match(r, d)]
            if m:
                roles[role] = clean(m[0])
        sel_cfg = {k: sel[k] for k in PAIR_LABELS}
        _, _, conds, _ = E.PAIR_MODE_MAP[sel_cfg["mode"]]
        cand = E.detect(traded, ref, sel_cfg["orb_w"], sel_cfg["tf"], sel_cfg["brk"],
                        "c2" in conds, "c3" in conds, "c4" in conds, "c5" in conds,
                        False, sel_cfg["trend"])
        tr_sel = E.simulate(traded, cand, sel_cfg["stop"], sel_cfg["target"], sel_cfg["reentry"])
        sel_trades = trade_list(tr_sel, traded["symbol"], "is_selected_pair", sel_cfg, PAIR_LABELS)
        st = dict(symbol=traded["symbol"], leg=leg, complete=True, rows=rows,
                  selected=clean(sel), roles=roles, sel_trades=sel_trades,
                  secs=round(time.time() - t0, 1))
        path.write_text(json.dumps(st), encoding="utf-8")
        gate = {g: sum(1 for r in rows if r["gate_label"] == g) for g in set(r["gate_label"] for r in rows)}
        log(f"PAIR-{leg}: rows={len(rows)} gates={gate} SEL={sel['mode']}/{sel['trend']}/{sel['orb_w']}/"
            f"{sel['tf']}/{sel['brk']}/{sel['stop']}/{sel['target']}/{sel['reentry']} "
            f"IS={sel['is_1_net_pct']:.2f}% OOS={sel['oos_1_net_pct']:.2f}% gate={sel['gate_label']} "
            f"({time.time() - t0:.1f}s)")
        del spx, ndx
        return dict(key=f"pair_{leg}", status="ok")
    except Exception:
        traceback.print_exc()
        return dict(key=f"pair_{leg}", status="error")


def _job(args):
    kind, key, force = args
    if kind == "single":
        return run_single(key, force)
    return run_pair(key, force)


# ---------------------------------------------------------------------------
# Assembly
# ---------------------------------------------------------------------------

GOLD_CASES = [
    ("pure_orb", dict(mid="off", trend="off", three="off", regime="off")),
    ("own_mid", dict(mid="on", trend="off", three="off", regime="off")),
    ("own_trend", dict(mid="off", trend="vwap", three="off", regime="off")),
    ("own_three", dict(mid="off", trend="off", three="on", regime="off")),
    ("own_full", dict(mid="on", trend="vwap", three="on", regime="off")),
    ("third_leg_pure", dict(mid="off", trend="off", three="off", regime="on")),
    ("third_leg_full", dict(mid="on", trend="vwap", three="on", regime="on")),
]


def assemble() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    single_rows: List[dict] = []
    pair_rows: List[dict] = []
    main_rows: List[dict] = []
    wf_rows: List[dict] = []
    mc_rows: List[dict] = []
    trades_sel: List[dict] = []
    summary = dict(single={}, pair={})

    def add_main(role: str, r: dict, labels: Sequence[str], keycols: Sequence[str]):
        rr = dict(role=role, **r)
        rr["role"] = role
        main_rows.append(rr)
        cfg = "|".join(str(r[x]) for x in labels)
        ident = "|".join(str(r[x]) for x in keycols)
        for fi, (tr_end, te_start, te_end) in enumerate(VW.SIX.FOLDS):
            wf_rows.append(dict(role=role, symbol=r["symbol"], tf=r["tf"], config=cfg, ident=ident,
                                fold=fi + 1, train_end=tr_end, test_start=te_start,
                                test_end=te_end, test_net_pct=r[f"wf_f{fi + 1}_net"],
                                test_trades=r[f"wf_f{fi + 1}_trades"],
                                test_prop_pass=r[f"wf_f{fi + 1}_prop"]))
        mc_rows.append(dict(role=role, symbol=r["symbol"], tf=r["tf"], config=cfg, ident=ident,
                            mc_paths=1000, trades=r["full_1_trades"],
                            mc_p12_breach=r["mc_p12_breach"], mc_p8_pass=r["mc_p8_pass"],
                            mc_p10_pass=r["mc_p10_pass"],
                            mc_p_daily5_breach=r["mc_p_daily5_breach"],
                            mc_median_net_pct=r["mc_median_net_pct"],
                            mc_median_maxdd_pct=r["mc_median_maxdd_pct"],
                            mc_p05_net_pct=r["mc_p05_net_pct"],
                            mc_p95_net_pct=r["mc_p95_net_pct"]))

    for sym in SYMBOLS:
        p = STATE / f"state_{sym}.json"
        if not p.exists():
            log(f"WARNING missing state {p.name}")
            continue
        st = json.loads(p.read_text(encoding="utf-8"))
        rows = st["rows"]
        single_rows += rows
        gates = {}
        for r in rows:
            gates[r["gate_label"]] = gates.get(r["gate_label"], 0) + 1
        summary["single"][sym] = dict(
            rows=len(rows), gates=gates,
            oos_pos=sum(1 for r in rows if r["oos_1_net_pct"] > 0 and r["oos_1_trades"] > 0),
            is_valid=sum(1 for r in rows if r["is_valid"]),
            both30=sum(1 for r in rows if r["is_valid"] and r["oos_1_net_pct"] > 0 and r["oos_1_trades"] >= 30))
        add_main("is_selected_single", st["selected"], SINGLE_LABELS, ["orb_w", "tf", "brk"])
        for role, r in st.get("roles", {}).items():
            add_main(role, r, SINGLE_LABELS, ["orb_w", "tf", "brk"])
        trades_sel += st.get("sel_trades", [])
        if sym == "XAUUSD":
            gold_rows = rows

    for leg in PAIR_LEGS:
        p = STATE / f"state_pair_{leg}.json"
        if not p.exists():
            log(f"WARNING missing state {p.name}")
            continue
        st = json.loads(p.read_text(encoding="utf-8"))
        rows = st["rows"]
        pair_rows += rows
        gates = {}
        for r in rows:
            gates[r["gate_label"]] = gates.get(r["gate_label"], 0) + 1
        summary["pair"][leg] = dict(
            rows=len(rows), gates=gates,
            oos_pos=sum(1 for r in rows if r["oos_1_net_pct"] > 0 and r["oos_1_trades"] > 0),
            is_valid=sum(1 for r in rows if r["is_valid"]),
            both30=sum(1 for r in rows if r["is_valid"] and r["oos_1_net_pct"] > 0 and r["oos_1_trades"] >= 30))
        add_main("is_selected_pair", st["selected"], PAIR_LABELS, ["leg", "orb_w", "tf", "brk"])
        for role, r in st.get("roles", {}).items():
            add_main(role, r, PAIR_LABELS, ["leg", "orb_w", "tf", "brk"])
        trades_sel += st.get("sel_trades", [])

    write_csv(OUT / "grid_single.csv.gz", [compact(r, GRID_COLS) for r in single_rows], gz=True)
    write_csv(OUT / "grid_pair.csv.gz", [compact({**r, "symbol": r["leg"]}, PAIR_COLS) for r in pair_rows], gz=True)
    write_csv(OUT / "main_results.csv", main_rows)
    write_csv(OUT / "walk_forward.csv", wf_rows)
    write_csv(OUT / "monte_carlo.csv", mc_rows)
    write_csv(OUT / "trades_selected.csv", trades_sel)

    # ---- pair ablation tables ------------------------------------------------
    abl = []
    for leg in PAIR_LEGS:
        for W in E.ORB_WINDOWS:
            for tf in E.TFS:
                for brk in E.BRKS:
                    for (mode, level, conds, uses_trend) in E.PAIR_MODES:
                        sub = [r for r in pair_rows if r["leg"] == leg and r["orb_w"] == W and r["tf"] == tf
                               and r["brk"] == brk and r["mode"] == mode]
                        if not sub:
                            continue
                        is_n = sum(1 for r in sub if r["is_1_net_pct"] > 0 and r["is_1_trades"] > 0)
                        oos_n = sum(1 for r in sub if r["oos_1_net_pct"] > 0 and r["oos_1_trades"] > 0)
                        both = sum(1 for r in sub if r["is_valid"] and r["oos_1_net_pct"] > 0
                                   and r["oos_1_trades"] >= 30)
                        gts = {g: sum(1 for r in sub if r["gate_label"] == g) for g in
                               ("ROBUST", "PROMISING", "WEAK", "FAIL_PROP_OOS", "FAIL_PROP", "FAIL_IS")}
                        abl.append(dict(
                            leg=leg, orb_w=W, tf=tf, brk=brk, mode=mode, level=level, conds=conds,
                            n_rows=len(sub),
                            med_is_net=float(np.median([r["is_1_net_pct"] for r in sub])),
                            med_oos_net=float(np.median([r["oos_1_net_pct"] for r in sub])),
                            pct_is_pos=round(100.0 * is_n / len(sub), 1),
                            pct_oos_pos=round(100.0 * oos_n / len(sub), 1),
                            n_both30=both,
                            **{f"n_{g}": gts[g] for g in gts}))
    write_csv(OUT / "pair_ablation_levels.csv", abl)

    # default-parameter ablation rows (touch and close, reel defaults)
    def_rows = []
    for leg in PAIR_LEGS:
        for brk in E.BRKS:
            for (mode, level, conds, uses_trend) in E.PAIR_MODES:
                trend = "vwap" if uses_trend else "na"
                m = [r for r in pair_rows if r["leg"] == leg and r["orb_w"] == 5 and r["tf"] == 1
                     and r["brk"] == brk and r["mode"] == mode and r["trend"] == trend
                     and r["stop"] == "orb" and r["target"] == "2r" and r["reentry"] == "no"]
                if not m:
                    continue
                r = m[0]
                def_rows.append(dict(leg=leg, brk=brk, mode=mode, level=level, conds=conds or "(c1 only)",
                                     trend=trend, **{k: r[k] for k in GRID_COLS if k.startswith(("is_", "oos_", "full_"))
                                                     or k in ("is_valid", "wf_fixed", "mc_p12_breach",
                                                              "nb_positive_pct", "stable", "gate_label",
                                                              "n_cand", "is_score")}))
    write_csv(OUT / "pair_ablation_defaults.csv", def_rows)

    # ---- gold deep dive -----------------------------------------------------
    gold = []
    for r in gold_rows:
        if r["reentry"] != "no" or r["tf"] != 1:
            continue
        for case, d in GOLD_CASES:
            if all(r[k] == v for k, v in d.items()) and r["trend"] in ("vwap", "off"):
                gold.append(dict(case=case, **compact(r, GRID_COLS)))
                break
    write_csv(OUT / "gold_deep_dive.csv", gold)

    (OUT / "_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    log(f"assembled: single={len(single_rows)} pair={len(pair_rows)} main={len(main_rows)} "
        f"wf={len(wf_rows)} mc={len(mc_rows)} trades_sel={len(trades_sel)} "
        f"ablation={len(abl)} def_rows={len(def_rows)} gold={len(gold)}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", type=str, default="")
    ap.add_argument("--assemble-only", action="store_true")
    a = ap.parse_args()
    if a.assemble_only:
        assemble()
        return
    prep_joint()
    only = [x for x in a.only.split(",") if x]
    jobs = [("pair", leg, a.force) for leg in PAIR_LEGS] + [("single", s, a.force) for s in SYMBOLS]
    if only:
        jobs = [j for j in jobs if j[1] in only or f"{j[0]}_{j[1]}" in only]
    if len(jobs) == 1 or a.workers <= 1:
        for j in jobs:
            log(f"job {_job(j)}")
    else:
        with mp.Pool(a.workers) as pool:
            for res in pool.imap_unordered(_job, jobs):
                log(f"job {res}")
    if not only:
        assemble()


if __name__ == "__main__":
    main()
