"""Five Instagram reels study: grids, state cache, assembly.

Reels (all @fxsami_trades except reel 5 = @arfandfx):
  r1 DgayyGDMtZ6  ICT time cycles (Enigma counts)      11 symbols
  r2 DhIgw7QtNRB  PO3 + Quarterly Theory (quarters)    11 symbols
  r3 Dg2d0hVNem5  ICT 2022 model (CISD, FVG/IFVG)     11 symbols
  r4 DgDCnWRRdH2  RTH Open Range Gap (RTH ORG)         3 US indices
  r5 DhTfqb1S7to  Arfand gold S / alpha / beta / gamma XAUUSD, XAGUSD

Discipline: variants fixed before the holdout; per (reel, symbol) the IS-best
row is chosen on IS only (2021-01-01..2024-06-30) and its OOS
(2024-07-01..2025-12-30) is then read.  State per job in
results/ig_reels_ict/_state/ so a stopped run resumes.
"""
from __future__ import annotations

import argparse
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

from ig_reels_ict import common as C          # noqa: E402
from ig_reels_ict import reels_a as A         # noqa: E402
from ig_reels_ict import reels_b as B         # noqa: E402

OUT = ROOT / "results" / "ig_reels_ict"
STATE = OUT / "_state"
START = time.time()
REELS = ["r1", "r2", "r3", "r4", "r5"]
REEL_TITLE = {
    "r1": "ICT time cycles (Enigma counts)",
    "r2": "PO3 + Quarterly Theory",
    "r3": "ICT 2022 model (CISD, FVG/IFVG)",
    "r4": "RTH Open Range Gap (RTH ORG)",
    "r5": "Arfand gold S/alpha/beta/gamma",
}
REEL_SYMBOLS = {
    "r1": C.SYMBOLS, "r2": C.SYMBOLS, "r3": C.SYMBOLS,
    "r4": A.R4_SYMBOLS, "r5": A.R5_SYMBOLS,
}
REEL_LABELS = {"r1": A.R1_LABELS, "r2": A.R2_LABELS, "r3": B.R3_LABELS,
               "r4": A.R4_LABELS, "r5": A.R5_LABELS}
REEL_SPACE = {"r1": A.R1_SPACE, "r2": A.R2_SPACE, "r3": B.R3_SPACE,
              "r4": A.R4_SPACE, "r5": A.R5_SPACE}
REEL_DEFAULT = {
    "r1": dict(cycle=5, tf=1, anchor="09:30", bias="vwap", brk="touch", stop="ext", target="2r"),
    "r2": dict(quarter="Q2", tf=5, mode="sweep_close", stop="sweep", target="2r", dir="both"),
    "r3": dict(kz="ny_am", level="asian", tf=5, conf="mss", fvg="fvg", entry="limit",
               target="pool_else_3r", bias="daily"),
    "r4": dict(mode="fill", fib="0", target="lvl1", tf=1),
    "r5": dict(window="day_asia", stf=15, tf=5, stop="ext", target="next", dir="both"),
}
REEL_TF_LABEL = "tf"


def log(msg: str) -> None:
    print(f"[{time.time() - START:7.1f}s] {msg}", flush=True)


def grid_cols(reel: str) -> List[str]:
    return ["symbol"] + REEL_LABELS[reel] + ["n_cand"] + C.GRID_TAIL


# ---------------------------------------------------------------------------
# Candidate + simulate dispatch
# ---------------------------------------------------------------------------

def make_cand(reel, ctx, prep, cfg):
    if reel == "r1":
        return A.r1_cand(ctx, cfg), 0
    if reel == "r2":
        return A.r2_cand(ctx, cfg), 0
    if reel == "r3":
        return prep.cand(cfg), (1 if cfg["target"] == "half_1r_runner" else 0)
    if reel == "r4":
        return A.r4_cand(ctx, cfg), 0
    if reel == "r5":
        return A.r5_cand(ctx, cfg), 0
    raise ValueError(reel)


def run_job(reel: str, symbol: str, force: bool = False) -> dict:
    STATE.mkdir(parents=True, exist_ok=True)
    path = STATE / f"state_{reel}_{symbol}.json"
    if path.exists() and not force:
        try:
            st = json.loads(path.read_text(encoding="utf-8"))
            if st.get("complete"):
                return dict(key=f"{reel}_{symbol}", status="cached")
        except Exception:
            pass
    try:
        t0 = time.time()
        h1 = reel in ("r1", "r3")
        ctx = C.build_ctx(symbol, tfs=(1, 5, 15), h1=h1)
        prep = B.R3Prep(ctx) if reel == "r3" else None
        if reel == "r1":
            cfgs = A.configs("r1", symbol)
        elif reel == "r2":
            cfgs = A.configs("r2", symbol)
        elif reel == "r4":
            cfgs = A.configs("r4", symbol)
        elif reel == "r5":
            cfgs = A.configs("r5", symbol)
        else:
            cfgs = B.configs_r3()
        rows: List[dict] = []
        labels = REEL_LABELS[reel]
        # group configs that share the same candidates (detection key)
        groups: Dict[tuple, List[dict]] = {}
        for c in cfgs:
            if reel == "r1":
                key = (c["cycle"], c["tf"], c["anchor"], c["bias"], c["brk"], c["stop"], c["target"])
            elif reel == "r2":
                key = tuple(c[x] for x in labels)
            elif reel == "r4":
                key = (c["mode"], c["fib"], c["target"], c["tf"])
            elif reel == "r5":
                key = tuple(c[x] for x in labels)
            else:
                key = tuple(c[x] for x in labels if x != "target")
            groups.setdefault(key, []).append(c)
        for key, lst in groups.items():
            if reel == "r3":
                for c in lst:
                    cand = prep.cand(c)
                    tr = C.run_sim(ctx, cand, half=(1 if c["target"] == "half_1r_runner" else 0))
                    row = C.eval_row(ctx, c, labels, tr, int(c["tf"]), reel)
                    rows.append(C.clean(row))
            else:
                cand, half = make_cand(reel, ctx, prep, lst[0])
                tr = C.run_sim(ctx, cand, half=half)
                for c in lst:
                    row = C.eval_row(ctx, c, labels, tr, int(c["tf"]), reel)
                    rows.append(C.clean(row))
        space = {k: list(v) for k, v in REEL_SPACE[reel].items()}
        C.add_stability(rows, labels, space)
        sel = C.pick_is(rows)
        match = lambda r, d: all(str(r[k]) == str(v) for k, v in d.items())
        base = [r for r in rows if match(r, REEL_DEFAULT[reel])]
        roles = {}
        if base:
            roles["reel_default"] = base[0]
        sel_cfg = {k: sel[k] for k in labels}
        cand, half = make_cand(reel, ctx, prep, sel_cfg)
        tr_sel = C.run_sim(ctx, cand, half=half)
        sel_trades = C.trade_list(tr_sel, symbol, f"is_selected_{reel}", sel_cfg, labels)
        def_trades = []
        if base:
            dcfg = {k: base[0][k] for k in labels}
            dcand, dhalf = make_cand(reel, ctx, prep, dcfg)
            dtr = C.run_sim(ctx, dcand, half=dhalf)
            def_trades = C.trade_list(dtr, symbol, f"reel_default_{reel}", dcfg, labels)
        st = dict(reel=reel, symbol=symbol, complete=True, rows=rows,
                  selected=C.clean(sel), roles={k: C.clean(v) for k, v in roles.items()},
                  sel_trades=sel_trades, def_trades=def_trades,
                  secs=round(time.time() - t0, 1))
        path.write_text(json.dumps(st), encoding="utf-8")
        gates = {}
        for r in rows:
            gates[r["gate_label"]] = gates.get(r["gate_label"], 0) + 1
        log(f"{reel} {symbol}: rows={len(rows)} gates={gates} SEL={sel_cfg} "
            f"IS={sel['is_1_net_pct']:.2f}% OOS={sel['oos_1_net_pct']:.2f}% gate={sel['gate_label']} "
            f"({time.time() - t0:.1f}s)")
        del ctx
        return dict(key=f"{reel}_{symbol}", status="ok")
    except Exception:
        traceback.print_exc()
        return dict(key=f"{reel}_{symbol}", status="error")


def _job(args):
    reel, symbol, force = args
    return run_job(reel, symbol, force)


def all_jobs(force: bool, only: Sequence[str]) -> List[tuple]:
    jobs = []
    for reel in REELS:
        for sym in REEL_SYMBOLS[reel]:
            if only and f"{reel}_{sym}" not in only and reel not in only:
                continue
            jobs.append((reel, sym, force))
    return jobs


# ---------------------------------------------------------------------------
# Assembly
# ---------------------------------------------------------------------------

def assemble() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    main_rows: List[dict] = []
    wf_rows: List[dict] = []
    mc_rows: List[dict] = []
    trades_sel: List[dict] = []
    trades_def: List[dict] = []
    summary = dict(reels={})

    def add_main(reel, role, r):
        rr = dict(reel=reel, role=role, **r)
        main_rows.append(rr)
        labels = REEL_LABELS[reel]
        cfg = "|".join(f"{x}={r.get(x)}" for x in labels)
        for fi, (tr_end, te_start, te_end) in enumerate(C.VW.SIX.FOLDS):
            wf_rows.append(dict(reel=reel, role=role, symbol=r["symbol"], tf=r["tf"], config=cfg,
                                fold=fi + 1, train_end=tr_end, test_start=te_start,
                                test_end=te_end, test_net_pct=r[f"wf_f{fi + 1}_net"],
                                test_trades=r[f"wf_f{fi + 1}_trades"],
                                test_prop_pass=r[f"wf_f{fi + 1}_prop"]))
        mc_rows.append(dict(reel=reel, role=role, symbol=r["symbol"], tf=r["tf"], config=cfg,
                            mc_paths=1000, trades=r["full_1_trades"],
                            mc_p12_breach=r["mc_p12_breach"], mc_p8_pass=r["mc_p8_pass"],
                            mc_p10_pass=r["mc_p10_pass"],
                            mc_p_daily5_breach=r["mc_p_daily5_breach"],
                            mc_median_net_pct=r["mc_median_net_pct"],
                            mc_median_maxdd_pct=r["mc_median_maxdd_pct"],
                            mc_p05_net_pct=r["mc_p05_net_pct"],
                            mc_p95_net_pct=r["mc_p95_net_pct"]))

    for reel in REELS:
        grid: List[dict] = []
        rs = dict(title=REEL_TITLE[reel], symbols={}, rows=0,
                  gates={}, oos_pos=0, is_valid=0, both30=0) 
        for sym in REEL_SYMBOLS[reel]:
            p = STATE / f"state_{reel}_{sym}.json"
            if not p.exists():
                log(f"WARNING missing state {p.name}")
                continue
            st = json.loads(p.read_text(encoding="utf-8"))
            rows = st["rows"]
            grid += rows
            gates = {}
            for r in rows:
                gates[r["gate_label"]] = gates.get(r["gate_label"], 0) + 1
            rs["symbols"][sym] = dict(
                rows=len(rows), gates=gates,
                oos_pos=sum(1 for r in rows if r["oos_1_net_pct"] > 0 and r["oos_1_trades"] > 0),
                is_valid=sum(1 for r in rows if r["is_valid"]),
                both30=sum(1 for r in rows if r["is_valid"] and r["oos_1_net_pct"] > 0
                           and r["oos_1_trades"] >= 30))
            add_main(reel, "is_selected", st["selected"])
            for role, r in st.get("roles", {}).items():
                add_main(reel, role, r)
            trades_sel += st.get("sel_trades", [])
            trades_def += st.get("def_trades", [])
        rs["rows"] = len(grid)
        for r in grid:
            rs["gates"][r["gate_label"]] = rs["gates"].get(r["gate_label"], 0) + 1
        rs["oos_pos"] = sum(1 for r in grid if r["oos_1_net_pct"] > 0 and r["oos_1_trades"] > 0)
        rs["is_valid"] = sum(1 for r in grid if r["is_valid"])
        rs["both30"] = sum(1 for r in grid if r["is_valid"] and r["oos_1_net_pct"] > 0
                           and r["oos_1_trades"] >= 30)
        summary["reels"][reel] = rs
        cols = grid_cols(reel)
        if grid:
            C.write_csv(OUT / f"grid_{reel}.csv.gz", [C.compact(r, cols) for r in grid], gz=True)

    C.write_csv(OUT / "main_results.csv", main_rows)
    C.write_csv(OUT / "walk_forward.csv", wf_rows)
    C.write_csv(OUT / "monte_carlo.csv", mc_rows)
    C.write_csv(OUT / "trades_selected.csv", trades_sel)
    C.write_csv(OUT / "trades_default.csv", trades_def)
    (OUT / "_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    log(f"assembled: main={len(main_rows)} wf={len(wf_rows)} mc={len(mc_rows)} "
        f"trades_sel={len(trades_sel)} trades_def={len(trades_def)}")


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
    only = [x for x in a.only.split(",") if x]
    jobs = all_jobs(a.force, only)
    if len(jobs) == 1 or a.workers <= 1:
        for j in jobs:
            log(f"job {_job(j)}")
    else:
        with mp.Pool(a.workers) as pool:
            for res in pool.imap_unordered(_job, jobs):
                log(f"job {res}")
    assemble()


if __name__ == "__main__":
    main()
