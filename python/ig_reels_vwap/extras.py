"""Extras for the Instagram reels VWAP study:
  * signal-TF check (5m, 15m) for the IS-selected and caption configs
  * EURUSD parameter neighbours around the IS-selected and caption configs
  * EURUSD per-dimension sensitivity (one step at a time around caption)
Outputs CSVs in results/ig_reels_vwap/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

THIS = Path(__file__).resolve()
ROOT = THIS.parents[2]
sys.path.insert(0, str(ROOT / "python"))

from ict2024_ny_model import engine as ICT  # noqa: E402
from ig_reels_vwap import engine as E        # noqa: E402
from ig_reels_vwap import study as S         # noqa: E402

OUT = ROOT / "results" / "ig_reels_vwap"
STATE = OUT / "_state"
SYMBOLS = [s["symbol"] for s in E.ORB.SYMBOLS]


def cfg_from_row(reel, r):
    for c in S.grid_cfgs(reel):
        ok = True
        for d in S.REEL_DIMS[reel]:
            if isinstance(c[d], float):
                if abs(c[d] - float(r[d])) > 1e-9:
                    ok = False
                    break
            elif str(c[d]) != str(r[d]):
                ok = False
                break
        if ok:
            return c
    raise RuntimeError(f"cfg not found {reel} {r.get('symbol')}")


def run_tf(ctx, reel, cfg, tf):
    st = E.detect(ctx, tf, cfg["anchor"], cfg["k"], cfg["entry_l"], cfg["entry_s"],
                  cfg["dist_l"], cfg["dist_s"], cfg["tod_mode"], cfg["rsi7_mode"],
                  cfg["rsi17_l"], cfg["ibs_s"], cfg["drsi2_l"], cfg["cap_on"],
                  cfg["allow_l"], cfg["allow_s"], cfg.get("start_l"), cfg.get("start_s"))
    row, _ = E.eval_config(ctx, tf, cfg, setups=st)
    row["nb_positive_pct"] = ""
    row["stable"] = ""
    row["overfit_flags"] = ""
    row["overfit_flag"] = ""
    row["n_overfit_flags"] = ""
    row["gate_label"] = ""
    return row


def tf_check():
    rows = []
    for sym in SYMBOLS:
        ctx = E.build_ctx(sym, tfs=[1, 5, 15])
        for reel in ("R1", "R2"):
            st = json.loads((STATE / f"state_{reel}_{sym}.json").read_text(encoding="utf-8"))
            for role in ("selected", "caption"):
                r = st[role]
                cfg = cfg_from_row(reel, r)
                for tf in (5, 15):
                    row = run_tf(ctx, reel, cfg, tf)
                    row["role"] = role
                    out = S.compact_grid(row)
                    out["role"] = role
                    rows.append(out)
            print(f"tf_check {sym} {reel} done", flush=True)
        del ctx
    S.write_csv(OUT / "tf_check.csv", rows)
    print("tf_check rows", len(rows))


def eurusd_detail():
    """Neighbours + one-step sensitivity for EURUSD from the stored grid."""
    out_nb = []
    out_sens = []
    for reel, dims in (("R1", S.DIMS_R1), ("R2", S.DIMS_R2)):
        st = json.loads((STATE / f"state_{reel}_EURUSD.json").read_text(encoding="utf-8"))
        rows = st["rows"]
        keydims = S.REEL_DIMS[reel]
        by = {}
        for r in rows:
            key = tuple((float(r[d]) if isinstance(r[d], float) else r[d]) for d in keydims)
            by[key] = r
        for role in ("selected", "caption"):
            r0 = st[role]
            vals = [float(r0[d]) if isinstance(r0[d], float) else r0[d] for d in keydims]
            out_nb.append(dict(reel=reel, role=role, symbol="EURUSD", dim="SELF", value="SELF",
                               oos_net_pct=r0["oos_1_net_pct"], oos_trades=r0["oos_1_trades"],
                               oos_pf=r0["oos_1_pf"], oos_wr=r0["oos_1_wr"], oos_dd=r0["oos_1_dd"],
                               is_net_pct=r0["is_1_net_pct"], is_trades=r0["is_1_trades"],
                               gate_label=r0["gate_label"], nb_positive_pct=r0["nb_positive_pct"]))
            for di, d in enumerate(keydims):
                for opt in S.GRID_DIMS[reel][d]:
                    o = float(opt) if isinstance(opt, float) else opt
                    if o == vals[di]:
                        continue
                    k = list(vals)
                    k[di] = o
                    rr = by.get(tuple(k))
                    if rr is None:
                        continue
                    rec = dict(reel=reel, role=role, symbol="EURUSD", dim=d, value=str(opt),
                               oos_net_pct=rr["oos_1_net_pct"], oos_trades=rr["oos_1_trades"],
                               oos_pf=rr["oos_1_pf"], oos_wr=rr["oos_1_wr"], oos_dd=rr["oos_1_dd"],
                               is_net_pct=rr["is_1_net_pct"], is_trades=rr["is_1_trades"],
                               gate_label=rr["gate_label"],
                               nb_positive_pct=rr["nb_positive_pct"])
                    out_nb.append(rec)
                    out_sens.append(rec)
    S.write_csv(OUT / "eurusd_neighbours.csv", out_nb)
    S.write_csv(OUT / "eurusd_sensitivity.csv", out_sens)
    print("eurusd neighbours", len(out_nb), "sensitivity", len(out_sens))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("all", "eurusd"):
        eurusd_detail()
    if what in ("all", "tf"):
        tf_check()
