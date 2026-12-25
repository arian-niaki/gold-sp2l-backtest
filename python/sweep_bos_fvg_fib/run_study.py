"""Run the standalone SWEEP -> BOS -> FVG -> FIB study.

Sequence:
  Stage A: fixed base four-step setup on IS only, gross and net, per cell.
  Stage C: IS-only seeded search (180 configs single-TF, 100 configs MTF),
           minimum 30 IS trades, prop-aware ranking.
  Gate: locked holdout, 4-fold walk-forward with refit, 1,000-resample Monte
        Carlo, one-at-a-time parameter stability, explicit verdict.
  Also: fixed-parameter step ablation, filter table, and multi-timeframe cells.

No holdout value is used for any config, filter or parameter selection.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import json
import math
import multiprocessing as mp
import random
import sys
import time
import traceback
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

THIS = Path(__file__).resolve()
ROOT = THIS.parents[2]
sys.path.insert(0, str(ROOT / "python"))

import orb_11sym_engine as ORB
import trend_pullback_engine as TP
import scalp_engine as SE
from multiagent import router as R
from multiagent import discovery as D
from sweep_bos_fvg_fib import engine as E

OUT = ROOT / "results" / "sweep_bos_fvg_fib"
STATE = OUT / "_state"
CHARTS = OUT / "charts"
for _d in (OUT, STATE, CHARTS):
    _d.mkdir(parents=True, exist_ok=True)

TFS = [1, 3, 5, 15]
TF_NAMES = {1: "1m", 3: "3m", 5: "5m", 15: "15m"}
MTF_PAIRS = [(15, 1), (15, 3), (15, 5), (5, 1), (5, 3), (3, 1)]
FOLDS = [("2022-06-30", "2022-07-01", "2022-12-31"),
         ("2022-12-30", "2023-01-01", "2023-06-30"),
         ("2023-06-30", "2023-07-01", "2023-12-31"),
         ("2023-12-31", "2024-01-01", "2024-06-30")]
START = time.time()
SINGLE_CONFIGS = 180
MTF_CONFIGS = 100


def log(msg: str) -> None:
    print(f"[{time.time() - START:7.1f}s] {msg}", flush=True)


def write_csv(path: Path, rows: Sequence[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    keys: List[str] = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            out = {}
            for k in keys:
                v = r.get(k, "")
                if isinstance(v, bool) or isinstance(v, np.bool_):
                    out[k] = bool(v)
                elif isinstance(v, (float, np.floating)):
                    out[k] = round(float(v), 6) if math.isfinite(float(v)) else ""
                elif isinstance(v, (int, np.integer)):
                    out[k] = int(v)
                else:
                    out[k] = v
            w.writerow(out)


def fold_indices(daily: Dict[str, object]):
    dates = daily["date"]
    out = []
    for tr_end, te_start, te_end in FOLDS:
        a = bisect.bisect_right(dates, tr_end)
        b = bisect.bisect_left(dates, te_start)
        c = bisect.bisect_right(dates, te_end)
        tr_d = max(1, (dt.date.fromisoformat(te_start) - dt.date.fromisoformat("2021-01-01")).days)
        te_d = max(1, (dt.date.fromisoformat(te_end) - dt.date.fromisoformat(te_start)).days + 1)
        out.append((a, b, c, tr_d, te_d))
    return out


def month_stats(trades: Sequence[dict]):
    if not trades:
        return 0.0, 0.0
    months = {}
    for t in trades:
        d = str(t.get("date", ""))[:7]
        months.setdefault(d, [None, None])
        months[d][1] = float(t["equity_after"])
        if months[d][0] is None:
            months[d][0] = float(t["equity_after"]) - float(t["pnl"])
    vals = []
    for m in sorted(months):
        a, b = months[m]
        if a and a > 0:
            vals.append((b / a - 1.0) * 100.0)
    if not vals:
        return 0.0, 0.0
    return max(vals), min(vals)


def candidate_cfgs(seed: int, total: int) -> List[Tuple[int, ...]]:
    base = E.BASE_CFG
    fixed = [base]
    for fib in (1, 2):
        c = list(base); c[6] = fib; fixed.append(tuple(c))
    for d in (1, 2):
        c = list(base); c[9] = d; fixed.append(tuple(c))
    for ex in range(len(E.EXIT_NAMES)):
        c = list(base); c[8] = ex; fixed.append(tuple(c))
    for stp in (1, 2):
        c = list(base); c[7] = stp; fixed.append(tuple(c))
    out = []
    seen = set()
    for c in fixed:
        if c not in seen:
            seen.add(c); out.append(tuple(c))
    rng = random.Random(int(seed))
    tries = 0
    while len(out) < total and tries < total * 50:
        tries += 1
        c = E.decode_grid(rng.randrange(E.GRID_SIZE))
        if c not in seen:
            seen.add(c); out.append(c)
    return out[:total]


def _gate_from_candidates(cands: List[dict], chosen: dict, daily: Dict[str, object],
                          f_idx, cell_s, cell_e, cfg: Sequence[int], mis: dict, moos: dict,
                          full_trades: List[dict], is_end: int, nd: int, is_days: int,
                          oos_days: int, seed: int):
    # Walk-forward with refit on anchored train, test on next six months.
    wf_pos = 0
    agg = 0.0
    wf_folds = []
    for fi, (a, b, c, tr_d, te_d) in enumerate(f_idx):
        pool = []
        for cd in cands:
            fm = cd.get("folds")
            if fm is None:
                continue
            trm, tem = fm[fi]
            if trm["trades"] >= 30:
                pool.append((cd, trm, tem))
        if not pool:
            wf_folds.append(dict(fold=fi + 1, train_end=FOLDS[fi][0],
                                 test_start=FOLDS[fi][1], test_end=FOLDS[fi][2],
                                 train_cfg="none", test_net_pct=0.0, test_trades=0,
                                 test_pf=0.0, test_max_dd_pct=0.0,
                                 test_prop_pass=False, positive=False))
            continue
        valid_pool = [p for p in pool if R.valid_is(p[1])]
        if valid_pool:
            pick = max(valid_pool, key=lambda p: R.score_prop(p[1]))
        else:
            pick = max(pool, key=lambda p: (p[1]["net_pct"], -p[1]["max_dd_pct"]))
        cd, trm, tem = pick
        pos = bool(tem["net_pct"] > 0 and tem["trades"] > 0)
        wf_pos += 1 if pos else 0
        agg = (1.0 + agg / 100.0) * (1.0 + tem["net_pct"] / 100.0) * 100.0 - 100.0
        wf_folds.append(dict(fold=fi + 1, train_end=FOLDS[fi][0],
                             test_start=FOLDS[fi][1], test_end=FOLDS[fi][2],
                             train_cfg=E.cfg_text(cd["cfg"]),
                             train_net_pct=trm["net_pct"], train_trades=trm["trades"],
                             test_net_pct=tem["net_pct"], test_trades=tem["trades"],
                             test_pf=tem["profit_factor"], test_max_dd_pct=tem["max_dd_pct"],
                             test_prop_pass=tem["prop_pass"], positive=pos))
    oos_trades = [t for t in full_trades if int(t["day_idx"]) >= is_end]
    mc = D.mc_run([float(t["r"]) for t in oos_trades], seed + 77)
    # one-at-a-time stability neighbours of the selected config
    nb_rows = []
    for nc in E.neighbors(cfg):
        resn = E.run_config(cell_s, cell_e, nc, cost_mult=1.0)
        stn = E.make_stream(resn, daily)
        nim = E.metrics_period(stn, daily, 0, is_end, is_days)
        nom = E.metrics_period(stn, daily, is_end, nd, oos_days)
        nb_rows.append(dict(cfg=E.cfg_text(nc), is_net_pct=nim["net_pct"],
                            oos_net_pct=nom["net_pct"],
                            is_positive=bool(nim["net_pct"] > 0 and nim["trades"] > 0),
                            oos_positive=bool(nom["net_pct"] > 0 and nom["trades"] > 0),
                            is_trades=nim["trades"], oos_trades=nom["trades"]))
    is_pos = 100.0 * sum(1 for r in nb_rows if r["is_positive"]) / len(nb_rows) if nb_rows else 0.0
    oos_pos = 100.0 * sum(1 for r in nb_rows if r["oos_positive"]) / len(nb_rows) if nb_rows else 0.0
    stable = bool(len(nb_rows) >= 3 and is_pos >= 60.0 and oos_pos >= 60.0 and moos["net_pct"] > 0)
    return dict(wf_positive_folds=wf_pos, wf_aggregate_net_pct=round(agg, 6),
                wf_folds=wf_folds, mc=mc, stability_pct=round(oos_pos, 6),
                stability_is_pct=round(is_pos, 6), stable=stable,
                n_neighbors=len(nb_rows), neighbor_rows=nb_rows)


def evaluate_cell(symbol: str, label: str, tf_name: str, cell_s: Dict[str, object],
                  cell_e: Dict[str, object], struct_tf: int, entry_tf: int,
                  n_configs: int, seed: int, kind: str) -> dict:
    daily = cell_e["daily"]
    is_end = int(cell_e["is_end"])
    nd = int(cell_e["n_days"])
    is_days = is_end
    oos_days = nd - is_end
    full_days = nd
    f_idx = fold_indices(daily)
    cfgs = candidate_cfgs(seed, n_configs)
    cands = []
    valid_count = 0
    ge30_count = 0
    best_valid = None
    best_any30 = None
    best_any = None
    for cfg in cfgs:
        res = E.run_config(cell_s, cell_e, cfg, cost_mult=1.0)
        st = E.make_stream(res, daily)
        mis = E.metrics_period(st, daily, 0, is_end, is_days)
        is_valid = R.valid_is(mis)
        if is_valid:
            valid_count += 1
        sc = R.score_prop(mis)
        cd = dict(cfg=cfg, mis=mis, stream=st, folds=None)
        if is_valid:
            if best_valid is None or sc > best_valid[0]:
                best_valid = (sc, cd)
        if mis["trades"] >= 30:
            ge30_count += 1
            folds = []
            for (a, b, c, tr_d, te_d) in f_idx:
                trm = E.metrics_period(st, daily, 0, a, tr_d)
                tem = E.metrics_period(st, daily, b, c, te_d)
                folds.append((trm, tem))
            cd["folds"] = folds
            ka = (mis["net_pct"], -mis["max_dd_pct"])
            if best_any30 is None or ka > best_any30[0]:
                best_any30 = (ka, cd)
        ka2 = (mis["trades"], mis["net_pct"], -mis["max_dd_pct"])
        if best_any is None or ka2 > best_any[0]:
            best_any = (ka2, cd)
        cands.append(cd)
    valid_best = best_valid is not None
    if valid_best:
        chosen = best_valid[1]
    elif best_any30 is not None:
        chosen = best_any30[1]
    else:
        chosen = best_any[1]
    cfg = chosen["cfg"]
    mis = chosen["mis"]
    st = chosen["stream"]
    moos = E.metrics_period(st, daily, is_end, nd, oos_days)
    res_full = E.run_config(cell_s, cell_e, cfg, cost_mult=1.0)
    st_full = E.make_stream(res_full, daily)
    mfull, full_trades = E.trades_period(st_full, daily, 0, nd, full_days, collect=True)
    gate = None
    wf_pos = 0
    wf_agg = ""
    mc = {}
    stable = False
    stability_pct = 0.0
    neighbor_rows = []
    wf_folds = []
    if valid_best and mis["trades"] >= 30:
        gate = _gate_from_candidates(cands, chosen, daily, f_idx, cell_s, cell_e, cfg,
                                     mis, moos, full_trades, is_end, nd, is_days, oos_days, seed)
        wf_pos = gate["wf_positive_folds"]
        wf_agg = gate["wf_aggregate_net_pct"]
        mc = gate["mc"]
        stable = gate["stable"]
        stability_pct = gate["stability_pct"]
        neighbor_rows = gate["neighbor_rows"]
        wf_folds = gate["wf_folds"]
    else:
        oos_trades = [t for t in full_trades if int(t["day_idx"]) >= is_end]
        mc = D.mc_run([float(t["r"]) for t in oos_trades], seed + 77) if oos_trades else {}
    if valid_best:
        if mis["net_pct"] <= 0 or not mis["prop_pass"]:
            verdict = "FAIL_IS"
        elif (moos["net_pct"] > 0 and moos["trades"] >= 30 and moos["prop_pass"]
              and wf_pos >= 3 and stable and mc.get("mc_p12_breach", 1.0) not in ("", None)
              and mc.get("mc_p12_breach", 1.0) <= 0.50):
            verdict = "ROBUST"
        elif (moos["net_pct"] > 0 and moos["trades"] >= 30 and moos["prop_pass"]
              and (wf_pos >= 2 or stable)):
            verdict = "PROMISING"
        elif not moos["prop_pass"]:
            verdict = "FAIL_PROP_OOS"
        elif moos["net_pct"] <= 0:
            verdict = "FAIL_OOS"
        else:
            verdict = "WEAK"
    else:
        verdict = "FAIL_PROP" if ge30_count > 0 else "NO_VALID_CONFIG"
    flags = []
    if not moos["prop_pass"]:
        flags.append("OOS_PROP_FAIL")
    if moos["trades"] < 30:
        flags.append("OOS_TRADES_LT_30")
    if valid_best and not stable:
        flags.append("UNSTABLE_NEIGHBORS")
    if valid_best and wf_pos < 2:
        flags.append("WF_LT_2_OF_4")
    if mc.get("mc_p12_breach", 0.0) not in ("", None) and float(mc.get("mc_p12_breach", 0.0)) > 0.50:
        flags.append("MC_P12_GT_50PCT")
    best_m, worst_m = month_stats(full_trades)
    row = dict(
        variant=kind, cell=label, symbol=symbol, structure_tf=TF_NAMES.get(struct_tf, str(struct_tf)),
        entry_tf=TF_NAMES.get(entry_tf, str(entry_tf)),
        search_method=("deterministic seeded random sample from the full structural grid plus fixed base/fib/direction/stop/exit variants"
                       if kind == "single_tf" else
                       "deterministic seeded random sample from the full structural grid plus fixed variants; HTF structure, LTF entry"),
        grid_size=E.GRID_SIZE, search_configs=len(cfgs), valid_configs=valid_count,
        configs_ge30=ge30_count, module_pool=ge30_count,
        valid=valid_best, verdict=verdict, best_cfg=E.cfg_text(cfg), params=dict(
            stage=E.STAGE_NAMES[int(cfg[0])], sweep_len=E.SWEEP_LENS[int(cfg[1])],
            sweep_window=E.SWEEP_WINDOWS[int(cfg[2])], bos_max=E.BOS_MAX[int(cfg[3])],
            fvg_max=E.FVG_MAX[int(cfg[4])], retest_max=E.RETEST_MAX[int(cfg[5])],
            fib=E.FIB_NAMES[int(cfg[6])], stop=E.STOP_NAMES[int(cfg[7])],
            exit=E.EXIT_NAMES[int(cfg[8])], direction=E.DIR_NAMES[int(cfg[9])],
            sweep_levels=E.LEVEL_NAMES[int(cfg[10])], filter=E.FILTER_NAMES[int(cfg[11])],
            structure_tf=TF_NAMES.get(struct_tf, str(struct_tf)),
            entry_tf=TF_NAMES.get(entry_tf, str(entry_tf))),
        is_net_pct=mis["net_pct"], is_profit_factor=mis["profit_factor"],
        is_win_rate=mis["win_rate"], is_max_dd_pct=mis["max_dd_pct"],
        is_trades=mis["trades"], is_avg_daily_usd=mis["avg_daily_usd"],
        is_prop_pass=mis["prop_pass"],
        oos_net_pct=moos["net_pct"], oos_profit_factor=moos["profit_factor"],
        oos_win_rate=moos["win_rate"], oos_max_dd_pct=moos["max_dd_pct"],
        oos_trades=moos["trades"], oos_avg_daily_usd=moos["avg_daily_usd"],
        oos_prop_pass=moos["prop_pass"],
        best_month_pct=best_m, worst_month_pct=worst_m,
        wf_positive_folds=wf_pos, wf_aggregate_net_pct=wf_agg,
        mc_p12_breach=mc.get("mc_p12_breach", ""), mc_p8_pass=mc.get("mc_p8_pass", ""),
        mc_p10_pass=mc.get("mc_p10_pass", ""),
        stability_pct=stability_pct, stable=stable,
        flags=";".join(flags) if flags else "none",
    )
    return dict(row=row, trades=full_trades, wf_folds=wf_folds,
                neighbor_rows=neighbor_rows)


def run_symbol(args):
    symbol, force = args
    try:
        prep = ORB.prepare_symbol(ORB.BY_SYMBOL[symbol])
        daily_raw = R.build_daily(prep["raw"])
        cells = {tf: E.make_cell(prep, tf, symbol, daily_raw) for tf in TFS}
        si = sorted(ORB.BY_SYMBOL).index(symbol)
        aux = dict(stage_a=[], ablation=[], filters=[])
        # Stage A base: IS gross and net (holdout untouched)
        for tfi, tf in enumerate(TFS):
            c = cells[tf]
            cfg = E.BASE_CFG
            for cost_mult, tag in ((1.0, "net"), (0.0, "gross")):
                res = E.run_config(c, c, cfg, cost_mult=cost_mult)
                st = E.make_stream(res, c["daily"])
                mis = E.metrics_period(st, c["daily"], 0, c["is_end"], c["is_end"])
                aux["stage_a"].append(dict(
                    symbol=symbol, tf=TF_NAMES[tf], budget=tag,
                    trades=mis["trades"], net_pct=mis["net_pct"],
                    profit_factor=mis["profit_factor"], win_rate=mis["win_rate"],
                    max_dd_pct=mis["max_dd_pct"], avg_daily_usd=mis["avg_daily_usd"],
                    prop_pass=mis["prop_pass"],
                    has_edge=bool(mis["trades"] >= 30 and mis["net_pct"] > 0 and mis["profit_factor"] > 1.0),
                    cfg=E.cfg_text(cfg)))
        # Step ablation on the fixed base parameters
        for tfi, tf in enumerate(TFS):
            c = cells[tf]
            for stg in range(4):
                cfg = E.STAGE_BASE[stg]
                res = E.run_config(c, c, cfg, cost_mult=1.0)
                st = E.make_stream(res, c["daily"])
                mis = E.metrics_period(st, c["daily"], 0, c["is_end"], c["is_end"])
                moos = E.metrics_period(st, c["daily"], c["is_end"], c["n_days"], c["n_days"] - c["is_end"])
                aux["ablation"].append(dict(
                    symbol=symbol, tf=TF_NAMES[tf], stage=stg,
                    stage_name=E.STAGE_NAMES[stg],
                    setups=res["setups"],
                    is_trades=mis["trades"], is_net_pct=mis["net_pct"],
                    is_profit_factor=mis["profit_factor"], is_win_rate=mis["win_rate"],
                    is_max_dd_pct=mis["max_dd_pct"], is_prop_pass=mis["prop_pass"],
                    oos_trades=moos["trades"], oos_net_pct=moos["net_pct"],
                    oos_profit_factor=moos["profit_factor"], oos_win_rate=moos["win_rate"],
                    oos_max_dd_pct=moos["max_dd_pct"], oos_prop_pass=moos["prop_pass"]))
        # Filter table on the fixed base four-step setup
        for tfi, tf in enumerate(TFS):
            c = cells[tf]
            for fi, fname in enumerate(E.FILTER_NAMES):
                cfg = list(E.BASE_CFG); cfg[11] = fi
                res = E.run_config(c, c, tuple(cfg), cost_mult=1.0)
                st = E.make_stream(res, c["daily"])
                mis = E.metrics_period(st, c["daily"], 0, c["is_end"], c["is_end"])
                moos = E.metrics_period(st, c["daily"], c["is_end"], c["n_days"], c["n_days"] - c["is_end"])
                aux["filters"].append(dict(
                    symbol=symbol, tf=TF_NAMES[tf], filter=fname,
                    is_trades=mis["trades"], is_net_pct=mis["net_pct"],
                    is_profit_factor=mis["profit_factor"], is_win_rate=mis["win_rate"],
                    is_max_dd_pct=mis["max_dd_pct"], is_prop_pass=mis["prop_pass"],
                    oos_trades=moos["trades"], oos_net_pct=moos["net_pct"],
                    oos_profit_factor=moos["profit_factor"], oos_win_rate=moos["win_rate"],
                    oos_max_dd_pct=moos["max_dd_pct"], oos_prop_pass=moos["prop_pass"]))
        # Single-timeframe Stage C + gate
        for tfi, tf in enumerate(TFS):
            path = STATE / f"SINGLE_{symbol}_{TF_NAMES[tf]}.json"
            if path.exists() and not force:
                continue
            seed = 20261225 + si * 1000 + tfi * 10
            res = evaluate_cell(symbol, f"SINGLE {TF_NAMES[tf]}", TF_NAMES[tf],
                                cells[tf], cells[tf], tf, tf, SINGLE_CONFIGS, seed, "single_tf")
            path.write_text(json.dumps(res, default=str), encoding="utf-8")
            r = res["row"]
            log(f"{symbol} {TF_NAMES[tf]} single: {r['verdict']} IS={r['is_net_pct']:.1f} tr={r['is_trades']} OOS={r['oos_net_pct']:.1f} tr={r['oos_trades']} cfg30={r['configs_ge30']}")
        # Multi-timeframe pairs: HTF structure + LTF entry
        for pi, (htf, ltf) in enumerate(MTF_PAIRS):
            label = f"MTF {TF_NAMES[htf]}>{TF_NAMES[ltf]}"
            path = STATE / f"MTF_{symbol}_{TF_NAMES[htf]}_{TF_NAMES[ltf]}.json"
            if path.exists() and not force:
                continue
            seed = 20261225 + si * 1000 + 500 + pi * 17
            res = evaluate_cell(symbol, label, TF_NAMES[ltf], cells[htf], cells[ltf],
                                htf, ltf, MTF_CONFIGS, seed, "multi_tf")
            path.write_text(json.dumps(res, default=str), encoding="utf-8")
            r = res["row"]
            log(f"{symbol} {label}: {r['verdict']} IS={r['is_net_pct']:.1f} tr={r['is_trades']} OOS={r['oos_net_pct']:.1f} tr={r['oos_trades']} cfg30={r['configs_ge30']}")
        (STATE / f"_aux_{symbol}.json").write_text(json.dumps(aux, default=str), encoding="utf-8")
        return symbol, "ok"
    except Exception as e:
        return symbol, f"ERROR {e}\n{traceback.format_exc()}"


def summarize(rows: List[dict], group_key: str) -> List[dict]:
    groups = {}
    for r in rows:
        if r.get(group_key) not in groups:
            groups[r.get(group_key)] = []
        groups[r.get(group_key)].append(r)
    out = []
    for g, rs in groups.items():
        is_t = [float(r["is_net_pct"]) for r in rs]
        oos_t = [float(r["oos_net_pct"]) for r in rs]
        out.append(dict(
            **{group_key: g}, cells=len(rs),
            is_trades=int(sum(int(r["is_trades"]) for r in rs)),
            oos_trades=int(sum(int(r["oos_trades"]) for r in rs)),
            is_net_sum_pct=round(sum(is_t), 6),
            oos_net_sum_pct=round(sum(oos_t), 6),
            is_net_median_pct=round(float(np.median(is_t)), 6),
            is_net_mean_pct=round(float(np.mean(is_t)), 6),
            oos_net_median_pct=round(float(np.median(oos_t)), 6),
            is_positive_cells=sum(1 for x in is_t if x > 0),
            oos_positive_cells=sum(1 for x in oos_t if x > 0),
            is_pf_median=round(float(np.median([float(r["is_profit_factor"]) for r in rs])), 6),
            oos_pf_median=round(float(np.median([float(r["oos_profit_factor"]) for r in rs])), 6),
            is_wr_mean=round(float(np.mean([float(r["is_win_rate"]) for r in rs])), 6),
            oos_wr_mean=round(float(np.mean([float(r["oos_win_rate"]) for r in rs])), 6),
            is_dd_mean=round(float(np.mean([float(r["is_max_dd_pct"]) for r in rs])), 6),
            oos_dd_mean=round(float(np.mean([float(r["oos_max_dd_pct"]) for r in rs])), 6),
            cells_with_is_trades=sum(1 for r in rs if int(r["is_trades"]) > 0),
        ))
    return out


def assemble():
    stage_a, ablation, filters = [], [], []
    for p in sorted(STATE.glob("_aux_*.json")):
        a = json.loads(p.read_text(encoding="utf-8"))
        stage_a += a["stage_a"]; ablation += a["ablation"]; filters += a["filters"]
    single_rows, mtf_rows, all_rows = [], [], []
    wf_rows, nb_rows = [], []
    for p in sorted(STATE.glob("SINGLE_*.json")):
        st = json.loads(p.read_text(encoding="utf-8"))
        single_rows.append(st["row"])
        for f in st.get("wf_folds", []):
            wf_rows.append(dict(cell=st["row"]["cell"], symbol=st["row"]["symbol"], **f))
        for nb in st.get("neighbor_rows", []):
            nb_rows.append(dict(cell=st["row"]["cell"], symbol=st["row"]["symbol"], **nb))
    for p in sorted(STATE.glob("MTF_*.json")):
        st = json.loads(p.read_text(encoding="utf-8"))
        mtf_rows.append(st["row"])
    all_rows = single_rows + mtf_rows
    sym_order = {s: i for i, s in enumerate(sorted(ORB.BY_SYMBOL))}
    tf_order = {"1m": 0, "3m": 1, "5m": 2, "15m": 3}
    single_rows.sort(key=lambda r: (sym_order.get(r["symbol"], 99), tf_order.get(r["entry_tf"], 9)))
    mtf_rows.sort(key=lambda r: (sym_order.get(r["symbol"], 99), tf_order.get(r["structure_tf"], 9), tf_order.get(r["entry_tf"], 9)))
    tier = {"ROBUST": 0, "PROMISING": 1, "WEAK": 2, "FAIL_PROP_OOS": 3, "FAIL_OOS": 4,
            "FAIL_IS": 5, "FAIL_PROP": 6, "NO_VALID_CONFIG": 9}
    all_rows.sort(key=lambda r: (tier.get(r["verdict"], 9), -float(r.get("oos_net_pct") or -1e9)))
    write_csv(OUT / "stage_a_base.csv", stage_a)
    write_csv(OUT / "step_ablation_cells.csv", ablation)
    write_csv(OUT / "step_ablation_summary.csv", summarize(ablation, "stage_name"))
    write_csv(OUT / "filter_cells.csv", filters)
    write_csv(OUT / "filter_summary.csv", summarize(filters, "filter"))
    write_csv(OUT / "single_tf_cells.csv", single_rows)
    write_csv(OUT / "mtf_cells.csv", mtf_rows)
    write_csv(OUT / "all_cells.csv", all_rows)
    write_csv(OUT / "top_cells.csv", all_rows[:20])
    write_csv(OUT / "top5_cells.csv", all_rows[:5])
    write_csv(OUT / "walkforward_folds.csv", wf_rows)
    write_csv(OUT / "stability_neighbors.csv", nb_rows)
    log(f"assembled: single={len(single_rows)} mtf={len(mtf_rows)} ablation={len(ablation)} filters={len(filters)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--symbols", default="")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--assemble-only", action="store_true")
    args = ap.parse_args()
    if args.assemble_only:
        assemble()
        return
    syms = [s for s in sorted(ORB.BY_SYMBOL) if not args.symbols or s in args.symbols.split(",")]
    tasks = [(s, args.force) for s in syms]
    if args.workers <= 1:
        for t in tasks:
            log(f"worker result: {run_symbol(t)}")
    else:
        with mp.Pool(args.workers) as pool:
            for res in pool.imap_unordered(run_symbol, tasks):
                log(f"worker finished {res[0]}: {res[1]}")
    assemble()


if __name__ == "__main__":
    main()
