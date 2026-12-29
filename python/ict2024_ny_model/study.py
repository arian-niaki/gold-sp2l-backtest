"""ICT 2024 NY Session Model study: 11 symbols x 4 signal TFs x 540 grid
combinations (killzone 3 x sweep level 4 x confirmation 3 x target 5 x bias 3).

Discipline identical to the earlier repo studies:
  * every variant is fixed before the holdout is looked at;
  * per (symbol, TF) cell the IS-best configuration is selected on IS only
    (2021-01-01..2024-06-30) and its OOS (2024-07-01..2025-12-30) is then read;
  * the full grid is reported, passing or failing;
  * state per symbol in results/ict2024_ny_model/_state/ so a stopped run
    resumes.
"""
from __future__ import annotations

import argparse
import csv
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
from ict2024_ny_model import engine as E               # noqa: E402

OUT = ROOT / "results" / "ict2024_ny_model"
STATE = OUT / "_state"
START = time.time()
REASON = {1: "STOP", 2: "TARGET", 3: "BREAKEVEN_STOP", 4: "TIME_EXIT"}
BASE = dict(kz="ny_am", level="asian", conf="mss", target="pool_else_3r", bias="daily")
GRID_KEYS = ["kz", "level", "conf", "target", "bias"]
DIMS = dict(kz=E.KZ_NAMES, level=E.LEVELS, conf=E.CONFS, target=E.TARGETS, bias=E.BIASES)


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
            if not k.startswith("_") and k not in keys:
                keys.append(k)
    with open(path, "w", newline="", encoding="utf-8") as fh:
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



GRID_COLS = [
    "symbol", "tf", "kz", "level", "conf", "target", "bias", "n_setups",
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
FLAG_ABBR = {"SIGN_FLIP": "SF", "WF_LE_1_OF_4": "WF<=1", "MC_P12_GT_50": "MC>50",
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


def cfg_key(kz, level, conf, target, bias):
    return (kz, level, conf, target, bias)


def add_cell_stability(rows: List[dict]) -> None:
    """Neighbour stability + gate label + overfit flags for one (symbol, TF) cell."""
    by = {cfg_key(r["kz"], r["level"], r["conf"], r["target"], r["bias"]): r for r in rows}
    for r in rows:
        vals = [r["kz"], r["level"], r["conf"], r["target"], r["bias"]]
        nb = []
        for di, dim in enumerate(GRID_KEYS):
            for opt in DIMS[dim]:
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
        r["gate_label"] = E.gate_label(
            r["is_valid"], r["is_1_net_pct"], r["is_1_prop_pass"],
            dict(net_pct=r["oos_1_net_pct"], trades=r["oos_1_trades"],
                 prop_pass=r["oos_1_prop_pass"]),
            int(r["wf_fixed"]), r["stable"], mcp)
        flags = E.overfit_flags(r)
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
    n = len(trades["r"])
    for i in range(n):
        ets = int(trades["entry_ts"][i])
        xts = int(trades["exit_ts"][i])
        edate = dt.date(1970, 1, 1) + dt.timedelta(days=(ets // 86400000))
        risk = E.RISK_10
        out.append(dict(
            role=role, symbol=symbol, tf=int(tf), kz=cfg["kz"], level=cfg["level"],
            conf=cfg["conf"], target=cfg["target"], bias=cfg["bias"],
            entry_ts=ets, exit_ts=xts, entry_date=edate.isoformat(),
            exit_date=trades["exit_date"][i], dir=int(trades["dir"][i]),
            entry_px=round(float(trades["entry_px"][i]), 6),
            exit_px=round(float(trades["exit_px"][i]), 6),
            r=round(float(trades["r"][i]), 6),
            pnl_usd_1pct=None, reason=REASON.get(int(trades["reason"][i]), str(int(trades["reason"][i]))),
            hold_sec=round((xts - ets) / 1000.0, 1),
        ))
    return out


def run_symbol(args) -> dict:
    symbol, force, tfs = args
    try:
        STATE.mkdir(parents=True, exist_ok=True)
        path = STATE / f"state_{symbol}.json"
        if path.exists() and not force:
            st = json.loads(path.read_text(encoding="utf-8"))
            if st.get("complete"):
                return dict(symbol=symbol, status="cached")
        t0 = time.time()
        ctx = E.build_ctx(symbol, tfs=tfs)
        tprep = time.time() - t0
        all_rows: List[dict] = []
        sel_rows: List[dict] = []
        base_rows: List[dict] = []
        sel_trades: List[dict] = []
        base_trades: List[dict] = []
        for tf in tfs:
            t1 = time.time()
            cell_rows: List[dict] = []
            for kz in E.KZ_NAMES:
                for level in E.LEVELS:
                    for conf in E.CONFS:
                        for bias in E.BIASES:
                            setups = E.detect_cell(ctx, tf, kz, level, conf, bias)
                            for target in E.TARGETS:
                                row, _ = E.eval_one(ctx, tf, kz, level, conf, target, bias, setups=setups)
                                cell_rows.append(row)
            add_cell_stability(cell_rows)
            sel = pick_is(cell_rows)
            base = next(r for r in cell_rows if all(r[k] == BASE[k] for k in GRID_KEYS))
            # collect trades for base + IS-selected
            cfg_sel = {k: sel[k] for k in GRID_KEYS}
            cfg_base = {k: base[k] for k in GRID_KEYS}
            sut = E.detect_cell(ctx, tf, cfg_sel["kz"], cfg_sel["level"], cfg_sel["conf"], cfg_sel["bias"])
            tr_sel = E.simulate_cell(ctx, tf, sut, cfg_sel["target"])
            sut = E.detect_cell(ctx, tf, cfg_base["kz"], cfg_base["level"], cfg_base["conf"], cfg_base["bias"])
            tr_base = E.simulate_cell(ctx, tf, sut, cfg_base["target"])
            sel_trades += trade_list(tr_sel, symbol, tf, cfg_sel, "is_selected")
            base_trades += trade_list(tr_base, symbol, tf, cfg_base, "base")
            sel_rows.append(dict(role="is_selected", **{k: sel[k] for k in clean(sel)}))
            base_rows.append(dict(role="base", **{k: base[k] for k in clean(base)}))
            for r in cell_rows:
                all_rows.append(clean(r))
            log(f"{symbol} tf={tf}: rows={len(cell_rows)} sel={cfg_sel} "
                f"IS={sel['is_1_net_pct']:.2f}% OOS={sel['oos_1_net_pct']:.2f}% "
                f"gate={sel['gate_label']} ({time.time() - t1:.1f}s)")
        st = dict(symbol=symbol, complete=True, prep_sec=round(tprep, 1),
                  rows=all_rows, selected=sel_rows, base=base_rows,
                  sel_trades=sel_trades, base_trades=base_trades)
        path.write_text(json.dumps(st), encoding="utf-8")
        log(f"{symbol} done in {time.time() - t0:.1f}s")
        return dict(symbol=symbol, status="ok")
    except Exception:
        traceback.print_exc()
        return dict(symbol=symbol, status="error")


def run_all(workers: int, force: bool, tfs: Sequence[int]) -> None:
    symbols = [s["symbol"] for s in E.ORB.SYMBOLS]
    jobs = [(s, force, list(tfs)) for s in symbols]
    with mp.Pool(workers) as pool:
        for res in pool.imap_unordered(run_symbol, jobs):
            log(f"job {res}")


def assemble() -> None:
    symbols = [s["symbol"] for s in E.ORB.SYMBOLS]
    grid: List[dict] = []
    main_rows: List[dict] = []
    wf_rows: List[dict] = []
    mc_rows: List[dict] = []
    tr_sel: List[dict] = []
    tr_base: List[dict] = []
    for sym in symbols:
        st = json.loads((STATE / f"state_{sym}.json").read_text(encoding="utf-8"))
        grid += st["rows"]
        for role, lst in (("base", st["base"]), ("is_selected", st["selected"])):
            for r in lst:
                main_rows.append(r)
                cfg = "|".join(str(r[k]) for k in ["kz", "level", "conf", "target", "bias"])
                for fi, (tr_end, te_start, te_end) in enumerate(SIX.FOLDS):
                    wf_rows.append(dict(
                        symbol=r["symbol"], tf=r["tf"], role=role, config=cfg,
                        fold=fi + 1, train_end=tr_end, test_start=te_start,
                        test_end=te_end, test_net_pct=r[f"wf_f{fi + 1}_net"],
                        test_trades=r[f"wf_f{fi + 1}_trades"],
                        test_prop_pass=r[f"wf_f{fi + 1}_prop"]))
                mc_rows.append(dict(
                    symbol=r["symbol"], tf=r["tf"], role=role, config=cfg,
                    mc_paths=1000, trades=r["full_1_trades"],
                    mc_p12_breach=r["mc_p12_breach"], mc_p8_pass=r["mc_p8_pass"],
                    mc_p10_pass=r["mc_p10_pass"], mc_p_daily5_breach=r["mc_p_daily5_breach"],
                    mc_median_net_pct=r["mc_median_net_pct"],
                    mc_median_maxdd_pct=r["mc_median_maxdd_pct"],
                    mc_p05_net_pct=r["mc_p05_net_pct"], mc_p95_net_pct=r["mc_p95_net_pct"]))
        tr_sel += st["sel_trades"]
        tr_base += st["base_trades"]
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / "grid_full.csv", [compact_grid(r) for r in grid])
    write_csv(OUT / "main_results.csv", main_rows)
    write_csv(OUT / "walk_forward.csv", wf_rows)
    write_csv(OUT / "monte_carlo.csv", mc_rows)
    write_csv(OUT / "trades_selected.csv", tr_sel)
    write_csv(OUT / "trades_base.csv", tr_base)
    # summary JSON for the report
    def cnt(rows, key):
        d: Dict[str, int] = {}
        for r in rows:
            d[r[key]] = d.get(r[key], 0) + 1
        return d
    summary = dict(
        grid_rows=len(grid),
        grid_gates=cnt(grid, "gate_label"),
        main_gates=cnt(main_rows, "gate_label"),
        selected_gates=cnt([r for r in main_rows if r["role"] == "is_selected"], "gate_label"),
        base_gates=cnt([r for r in main_rows if r["role"] == "base"], "gate_label"),
        grid_oos_pos=sum(1 for r in grid if r["oos_1_net_pct"] > 0 and r["oos_1_trades"] > 0),
        grid_oos_pos30=sum(1 for r in grid if r["oos_1_net_pct"] > 0 and r["oos_1_trades"] >= 30),
        grid_is_valid=sum(1 for r in grid if r["is_valid"]),
        grid_both_pos30=sum(1 for r in grid if r["is_valid"] and r["oos_1_net_pct"] > 0
                            and r["oos_1_trades"] >= 30),
    )
    (OUT / "_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    log(f"assembled: grid={len(grid)} main={len(main_rows)} wf={len(wf_rows)} mc={len(mc_rows)} "
        f"trades_sel={len(tr_sel)} trades_base={len(tr_base)}")
    print(json.dumps(summary, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--symbol", type=str, default="")
    ap.add_argument("--tfs", type=str, default="1,3,5,15")
    ap.add_argument("--assemble", action="store_true")
    a = ap.parse_args()
    tfs = [int(x) for x in a.tfs.split(",") if x]
    if a.symbol:
        res = run_symbol((a.symbol, a.force, tfs))
        log(f"single {res}")
    if not a.symbol or a.assemble:
        if not a.symbol:
            run_all(a.workers, a.force, tfs)
        assemble()


if __name__ == "__main__":
    main()
