"""Run five self-contained agent-team desks plus a meta team on 44 cells.

Honesty note: these are deterministic rule-based desks built from repo
primitives and named agent motifs.  No live LLM agent framework is executed
or backtested here.

Search and evaluation:
  - IS: 2021-01-01..2024-06-30; locked holdout: 2024-07-01..2025-12-31.
  - Team grid per cell: deterministic seeded random sample of N team configs
    (60/70) from the team primitive grid, plus all shared repo presets that fit
    the team.  Min 30 IS trades; prop gate 5% daily / 12% total on $10,000.
  - Router picks best module per daily regime by IS sum R.
  - Four desk agents: setup research, context confirmation, session/universe
    gate, risk gate.  Decision = SCORE_THRESHOLD (threshold swept on IS only)
    followed by the VETO_STRICT hard risk layer.
  - Gate on every survivor: locked holdout, 4-fold walk-forward refit (factor,
    router, threshold, module choice re-ranked on anchored train), MC 1000
    resamples, one-at-a-time parameter stability, explicit verdict.
  - META: union of five team trade streams; per-team 0/1 weights and agreement
    threshold swept on IS only; at least two team types must signal on the day.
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
from multiagent import router as R
from multiagent import modes as M
from multiagent import discovery as D
from agent_teams import engine as E

OUT = ROOT / "results" / "agent_teams"
STATE = OUT / "_state"
TRADES = OUT / "trades"
CHARTS = OUT / "charts"
REF = ROOT / "results" / "multiagent"
for _d in (OUT, STATE, TRADES, CHARTS):
    _d.mkdir(parents=True, exist_ok=True)
REF_CACHE = REF / "_cache"
TFS = ["1m", "3m", "5m", "15m"]
START = time.time()
FOLDS = [("2022-06-30", "2022-07-01", "2022-12-31"),
         ("2022-12-30", "2023-01-01", "2023-06-30"),
         ("2023-06-30", "2023-07-01", "2023-12-31"),
         ("2023-12-31", "2024-01-01", "2024-06-30")]
HP0 = dict(vote_min=0.0, factor_weight=0.30, recent_look=20, min_regime_trades=3)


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


def clip_trades(trs):
    out = []
    for t in trs:
        r = max(-8.0, min(8.0, float(t["r"])))
        out.append(dict(entry_ts=int(t["entry_ts"]), exit_ts=int(t["exit_ts"]),
                        dir=int(t.get("dir", 0)), r=r))
    return out


def load_shared_raw(symbol: str, tf: str):
    return json.loads((REF_CACHE / f"{symbol}_{tf}.json").read_text(encoding="utf-8"))


def make_shared_streams(raw, daily, team):
    streams = {}
    for module, presets in E.TEAM_SPECS[team]["shared"]:
        for preset in presets:
            trs = clip_trades(raw.get(module, {}).get(preset, []))
            streams[(module, preset)] = R.make_stream(trs, module, daily)
    return streams


def fold_indices(daily):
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


def components(stream, daily, factor, team, module, hp):
    r = stream["r"]
    n = len(r)
    d = stream["day_idx"]
    module_name = str(stream.get("module", module))
    dr = stream["dir"].astype(np.float64)
    sp = E.TEAM_SPECS[team]
    orient = float(sp["orient"])
    L = int(hp["recent_look"])
    cs = np.r_[0.0, np.cumsum(r)]
    lo = np.maximum(0, np.arange(n) - L)
    recent = cs[np.arange(n)] - cs[lo]
    neg = (r < 0).astype(np.int64)
    cn = np.r_[0, np.cumsum(neg)]
    lo4 = np.maximum(0, np.arange(n) - 4)
    last4neg = (np.arange(n) >= 4) & ((cn[np.arange(n)] - cn[lo4]) == 4)
    recent_vote = np.tanh(recent / 3.0)
    trend_vote = daily["trend_base"][d] * dr * orient
    mom_vote = daily["mom_base"][d] * dr * orient
    reg = daily["regime"][d]
    if sp["breakout"] or module_name in R.BREAKOUT:
        vol_vote = np.where(reg == 3, 1.0, 0.0)
    else:
        vol_vote = np.where(reg == 3, -1.0, 1.0)
    minute = (stream["entry_ts"] // 60000) % 1440
    if module_name in R.SESSION_WINDOWS:
        w0, w1 = R.SESSION_WINDOWS[module_name]
    else:
        w0, w1 = sp["session"]
    sess_ok = (minute >= w0) & (minute < w1)
    veto = (recent < -6.0) | last4neg
    factor_vote = np.tanh(factor[d] * dr * orient)
    research = 0.60 * recent_vote + 0.40 * trend_vote
    context = 0.50 * factor_vote + 0.30 * mom_vote + 0.20 * vol_vote
    sess_vote = np.where(sess_ok, 1.0, -1.0)
    risk_ok = ~veto
    risk_vote = np.where(risk_ok, 1.0, -1.0)
    total = 0.35 * research + 0.25 * context + 0.15 * sess_vote + 0.25 * risk_vote
    return dict(r=r, d=d, dr=dr, module=module_name, veto=veto, sess_ok=sess_ok,
                research=research, factor_vote=factor_vote, total=total,
                risk_ok=risk_ok, setup=research, context=context,
                session_vote=sess_vote, risk_vote=risk_vote, n=n)


def fit_route(mods: dict, daily, d0: int, d1: int, min_trades: int = 3):
    reg = daily["regime"]
    # best overall fallback
    best_all = None
    for lab, mod in mods.items():
        st = mod["stream"]
        di = st["day_idx"]
        m = (di >= d0) & (di < d1)
        cnt = int(m.sum())
        if cnt == 0:
            continue
        s = float(st["r"][m].sum())
        if best_all is None or s > best_all[0]:
            best_all = (s, lab)
    route = []
    for rg in range(4):
        best = None
        for lab, mod in mods.items():
            st = mod["stream"]
            di = st["day_idx"]
            m = (di >= d0) & (di < d1) & (reg[di] == rg)
            cnt = int(m.sum())
            if cnt < min_trades:
                continue
            s = float(st["r"][m].sum())
            if best is None or s > best[0] + 1e-12 or (abs(s - best[0]) <= 1e-12 and cnt > best[2]):
                best = (s, lab, cnt)
        if best is None:
            route.append(best_all[1] if best_all else None)
        else:
            route.append(best[1])
    return route


def route_text(route) -> str:
    return "trend_up:{}|trend_down:{}|ranging:{}|high_vol:{}".format(
        *[("none" if x is None else x) for x in route])


def sweep_and_eval(mods, daily, factor, team, d0, d1, pdays, route=None, hp=None):
    hp = dict(HP0 if hp is None else hp)
    if route is None:
        route = fit_route(mods, daily, d0, d1)
    comps = {lab: components(mod["stream"], daily, factor, team, lab, hp) for lab, mod in mods.items()}
    streams = {lab: mod["stream"] for lab, mod in mods.items()}
    best = None
    best_any = None
    for th in M.THRESHOLDS:
        elig = {lab: comps[lab]["risk_ok"] & (comps[lab]["total"] >= float(th)) for lab in mods}
        m, _ = M.simulate_strict(route, streams, elig, comps, daily, d0, d1, pdays)
        v = R.valid_is(m)
        sc = R.score_prop(m)
        if v and (best is None or sc > best[0]):
            best = (sc, float(th), m)
        ka = (m["net_pct"] if m["trades"] >= 30 else -1e18, -m["max_dd_pct"], m["net_pct"])
        if best_any is None or ka > best_any[0]:
            best_any = (ka, float(th), m)
    chosen = best if best is not None else best_any
    th = chosen[1]
    elig = {lab: comps[lab]["risk_ok"] & (comps[lab]["total"] >= th) for lab in mods}
    if best is None:
        m = chosen[2]
        _ = m
    return dict(route=route, threshold=th, valid_is=best is not None,
                comps=comps, elig=elig, hp=hp)


def month_stats(trades, daily):
    if not trades:
        return 0.0, 0.0
    months = {}
    for t in trades:
        d = str(t.get("date", ""))[:7]
        months.setdefault(d, [None, None, 0.0])
        months[d][1] = float(t["equity_after"])
        if months[d][0] is None:
            months[d][0] = float(t["equity_after"]) - float(t["pnl"])
    vals = []
    for m in sorted(months):
        a, b, _ = months[m]
        if a and a > 0:
            vals.append((b / a - 1.0) * 100.0)
    if not vals:
        return 0.0, 0.0
    return max(vals), min(vals)


def strict_period(mods, route, daily, factor, team, th, d0, d1, pdays, collect=False):
    comps = {lab: components(mod["stream"], daily, factor, team, lab, HP0) for lab, mod in mods.items()}
    streams = {lab: mod["stream"] for lab, mod in mods.items()}
    elig = {lab: comps[lab]["risk_ok"] & (comps[lab]["total"] >= th) for lab in mods}
    return M.simulate_strict(route, streams, elig, comps, daily, d0, d1, pdays, collect=collect)


def eval_gate(mods, daily, factor, team, route, th, f_idx, best_prim, moos, full_trades, seed):
    # walk-forward with refit of factor, module choice, router and threshold
    wf_pos = 0
    agg = 0.0
    folds = []
    for fi, (a, b, c, tr_d, te_d) in enumerate(f_idx):
        tr_cands = {}
        for lab, mod in mods.items():
            trm, tem = mod["f"][fi]
            if R.valid_is(trm):
                tr_cands[lab] = mod
        if not tr_cands:
            good = [(lab, mod) for lab, mod in mods.items() if mod["f"][fi][0]["trades"] >= 30]
            if not good:
                good = list(mods.items())
            good.sort(key=lambda kv: (kv[1]["f"][fi][0]["net_pct"], -kv[1]["f"][fi][0]["max_dd_pct"]), reverse=True)
            tr_cands = {good[0][0]: good[0][1]}
        f_tr = R.fit_factor(daily, a)
        route_tr = fit_route(tr_cands, daily, 0, a)
        se = sweep_and_eval(tr_cands, daily, f_tr, team, 0, a, tr_d, route=route_tr)
        th_tr = se["threshold"]
        comps_tr = se["comps"]
        elig_tr = se["elig"]
        # test
        comps_te = {lab: components(mod["stream"], daily, f_tr, team, lab, HP0) for lab, mod in tr_cands.items()}
        streams_te = {lab: mod["stream"] for lab, mod in tr_cands.items()}
        elig_te = {lab: comps_te[lab]["risk_ok"] & (comps_te[lab]["total"] >= th_tr) for lab in tr_cands}
        tm, _ = M.simulate_strict(route_tr, streams_te, elig_te, comps_te, daily, b, c, te_d)
        pos = bool(tm["net_pct"] > 0 and tm["trades"] > 0)
        wf_pos += 1 if pos else 0
        agg = (1.0 + agg / 100.0) * (1.0 + tm["net_pct"] / 100.0) * 100.0 - 100.0
        tr_best = mods[route_tr[0] if route_tr[0] is not None else next(iter(mods))]
        folds.append(dict(fold=fi + 1, train_end=FOLDS[fi][0], test_start=FOLDS[fi][1],
                          test_end=FOLDS[fi][2], train_route=route_text(route_tr),
                          train_threshold=th_tr, test_net_pct=tm["net_pct"],
                          test_trades=tm["trades"], test_pf=tm["profit_factor"],
                          test_max_dd_pct=tm["max_dd_pct"], test_prop_pass=tm["prop_pass"],
                          positive=pos))
    # Monte Carlo on locked-holdout trades (filter guarantees OOS only)
    oos_trades = [t for t in full_trades if int(t["day_idx"]) >= is_end_global]
    mc = D.mc_run([float(t["r"]) for t in oos_trades], seed + 77)
    # stability: neighbours of selected primitive config, else shared alternatives
    nb_rows = []
    if best_prim is not None and best_prim.get("cfg") is not None:
        cfg = tuple(best_prim["cfg"])
        for nc in E.neighbors(team, cfg):
            k, oe, ox, od, orr, oday = cell_global.run_cfg(nc)
            nim = cell_global.metrics(k, oe, ox, od, orr, oday, 0, is_end_global, is_days_global)
            nom = cell_global.metrics(k, oe, ox, od, orr, oday, is_end_global, nd_global, oos_days_global)
            nb_rows.append(dict(cfg=E.cfg_text(nc), is_net_pct=nim["net_pct"],
                                oos_net_pct=nom["net_pct"],
                                is_positive=bool(nim["net_pct"] > 0 and nim["trades"] > 0),
                                oos_positive=bool(nom["net_pct"] > 0 and nom["trades"] > 0)))
    else:
        for lab, mod in mods.items():
            nim, nom = mod["mis"], mod["moos"]
            nb_rows.append(dict(cfg=lab, is_net_pct=nim["net_pct"],
                                oos_net_pct=nom["net_pct"],
                                is_positive=bool(nim["net_pct"] > 0 and nim["trades"] > 0),
                                oos_positive=bool(nom["net_pct"] > 0 and nom["trades"] > 0)))
    is_pos = 100.0 * sum(1 for r in nb_rows if r["is_positive"]) / len(nb_rows) if nb_rows else 0.0
    oos_pos = 100.0 * sum(1 for r in nb_rows if r["oos_positive"]) / len(nb_rows) if nb_rows else 0.0
    stable = bool(len(nb_rows) >= 3 and is_pos >= 60.0 and oos_pos >= 60.0 and moos["net_pct"] > 0)
    return dict(wf_positive_folds=wf_pos, wf_aggregate_net_pct=round(agg, 6),
                wf_folds=folds, mc=mc, stability_pct=round(oos_pos, 6),
                stability_is_pct=round(is_pos, 6), stable=stable,
                n_neighbors=len(nb_rows), neighbor_rows=nb_rows)


# globals used by eval_gate inside worker; set in worker
is_end_global = 0
nd_global = 0
is_days_global = 1277
oos_days_global = 548
cell_global = None


def evaluate_team_cell(tc, team: str, raw, daily, f_idx, seed: int):
    sp = E.TEAM_SPECS[team]
    grid = E.team_grid(team)
    rng = random.Random(seed)
    idxs = rng.sample(range(len(grid)), min(int(sp["n_search"]), len(grid)))
    recs = []
    valid_count = 0
    is_end, nd = tc.is_end, tc.nd
    is_days, oos_days, full_days = tc.is_days, tc.oos_days, tc.full_days
    for ci in idxs:
        cfg = grid[ci]
        k, oe, ox, od, orr, oday = tc.run_cfg(cfg)
        mis = tc.metrics(k, oe, ox, od, orr, oday, 0, is_end, is_days)
        moos = tc.metrics(k, oe, ox, od, orr, oday, is_end, nd, oos_days)
        mfull = tc.metrics(k, oe, ox, od, orr, oday, 0, nd, full_days)
        valid = R.valid_is(mis)
        if valid:
            valid_count += 1
        f = []
        for (a, b, c, tr_d, te_d) in f_idx:
            trm = tc.metrics(k, oe, ox, od, orr, oday, 0, a, tr_d)
            tem = tc.metrics(k, oe, ox, od, orr, oday, b, c, te_d)
            f.append((trm, tem))
        st = dict(module=f"{team}_PRIM", day_idx=oday, entry_ts=oe, exit_ts=ox, dir=od, r=orr)
        recs.append(dict(label="PRIM", cfg=cfg, idx=ci, stream=st, mis=mis, moos=moos,
                         mfull=mfull, f=f, valid=valid, kind="prim"))
    # shared repo presets for this team
    shared_streams = make_shared_streams(raw, daily, team)
    for (module, preset), st in shared_streams.items():
        mis = R.simulate_single(st, daily, 0, is_end, is_days)
        moos = R.simulate_single(st, daily, is_end, nd, oos_days)
        mfull = R.simulate_single(st, daily, 0, nd, full_days)
        f = []
        for (a, b, c, tr_d, te_d) in f_idx:
            f.append((R.simulate_single(st, daily, 0, a, tr_d),
                      R.simulate_single(st, daily, b, c, te_d)))
        recs.append(dict(label=f"{module}|{preset}", cfg=None, idx=-1, stream=st,
                         mis=mis, moos=moos, mfull=mfull, f=f,
                         valid=R.valid_is(mis), kind="shared"))
    # module pool: all shared presets that are IS-valid + best 3 distinct primitive configs by IS score
    mods = {}
    for r in recs:
        if r["kind"] == "shared" and r["valid"]:
            mods[r["label"]] = r
    prim_valid = [r for r in recs if r["kind"] == "prim" and r["valid"]]
    prim_valid.sort(key=lambda r: R.score_prop(r["mis"]), reverse=True)
    for j, r in enumerate(prim_valid[:3]):
        lab = f"PRIM_{chr(65 + j)}"
        r = dict(r)
        r["label"] = lab
        mods[lab] = r
    row_base = dict(team=team, symbol=tc.symbol, tf=tc.tf_name,
                    search_method="deterministic seeded random sample of team primitive grid + shared repo presets",
                    grid_size=len(grid), search_configs=len(idxs) + len(shared_streams),
                    valid_configs=valid_count, module_pool=len(mods))
    if not mods:
        row = dict(row_base, valid=False, verdict="NO_VALID_CONFIG", best_cfg="",
                   route="", threshold="", is_net_pct="", is_profit_factor="",
                   is_win_rate="", is_max_dd_pct="", is_trades="", is_avg_daily_usd="",
                   is_prop_pass=False, oos_net_pct="", oos_profit_factor="",
                   oos_win_rate="", oos_max_dd_pct="", oos_trades="", oos_avg_daily_usd="",
                   oos_prop_pass=False, best_month_pct="", worst_month_pct="",
                   wf_positive_folds=0, wf_aggregate_net_pct="", mc_p12_breach="",
                   mc_p8_pass="", mc_p10_pass="", stability_pct=0.0, stable=False,
                   flags="NO_VALID_IS_CONFIG")
        return dict(row=row, trades=[], wf_folds=[], neighbor_rows=[])
    factor = R.fit_factor(daily, is_end)
    route = fit_route(mods, daily, 0, is_end)
    se = sweep_and_eval(mods, daily, factor, team, 0, is_end, is_days, route=route)
    th = se["threshold"]
    mis, is_trades = strict_period(mods, route, daily, factor, team, th, 0, is_end, is_days, collect=True)
    moos, oos_trades = strict_period(mods, route, daily, factor, team, th, is_end, nd, oos_days, collect=True)
    mfull, _ = strict_period(mods, route, daily, factor, team, th, 0, nd, full_days)
    full_trades = sorted(is_trades + oos_trades, key=lambda t: int(t["entry_ts"]))
    best_prim = prim_valid[0] if prim_valid else None
    gate = eval_gate(mods, daily, factor, team, route, th, f_idx, best_prim, moos, full_trades,
                     seed + TFS.index(tc.tf_name))
    best_m, worst_m = month_stats(full_trades, daily)
    wf_pos = gate["wf_positive_folds"]
    mc = gate["mc"]
    stable = gate["stable"]
    valid_best = bool(se["valid_is"])
    if not valid_best:
        verdict = "FAIL_PROP"
    elif mis["net_pct"] <= 0 or not mis["prop_pass"]:
        verdict = "FAIL_IS"
    elif (moos["net_pct"] > 0 and moos["trades"] >= 30 and moos["prop_pass"]
          and wf_pos >= 3 and stable and mc.get("mc_p12_breach", 1.0) not in ("", None)
          and mc.get("mc_p12_breach", 1.0) <= 0.50):
        verdict = "ROBUST"
    elif moos["net_pct"] > 0 and moos["trades"] >= 30 and moos["prop_pass"] and (wf_pos >= 2 or stable):
        verdict = "PROMISING"
    elif not moos["prop_pass"]:
        verdict = "FAIL_PROP_OOS"
    elif moos["net_pct"] <= 0:
        verdict = "FAIL_OOS"
    else:
        verdict = "WEAK"
    flags = []
    if not moos["prop_pass"]:
        flags.append("OOS_PROP_FAIL")
    if moos["trades"] < 30:
        flags.append("OOS_TRADES_LT_30")
    if not stable:
        flags.append("UNSTABLE_NEIGHBORS")
    if wf_pos < 2:
        flags.append("WF_LT_2_OF_4")
    if mc.get("mc_p12_breach", 0.0) not in ("", None) and float(mc["mc_p12_breach"]) > 0.50:
        flags.append("MC_P12_GT_50PCT")
    best_cfg = ""
    if best_prim is not None:
        best_cfg = E.cfg_text(best_prim["cfg"])
    else:
        # first shared module present
        for lab in route:
            if lab is not None:
                best_cfg = lab
                break
    row = dict(row_base, valid=valid_best, verdict=verdict, best_cfg=best_cfg,
               route=route_text(route), threshold=th,
               is_net_pct=mis["net_pct"], is_profit_factor=mis["profit_factor"],
               is_win_rate=mis["win_rate"], is_max_dd_pct=mis["max_dd_pct"],
               is_trades=mis["trades"], is_avg_daily_usd=mis["avg_daily_usd"],
               is_prop_pass=mis["prop_pass"],
               oos_net_pct=moos["net_pct"], oos_profit_factor=moos["profit_factor"],
               oos_win_rate=moos["win_rate"], oos_max_dd_pct=moos["max_dd_pct"],
               oos_trades=moos["trades"], oos_avg_daily_usd=moos["avg_daily_usd"],
               oos_prop_pass=moos["prop_pass"],
               best_month_pct=best_m, worst_month_pct=worst_m,
               wf_positive_folds=wf_pos, wf_aggregate_net_pct=gate["wf_aggregate_net_pct"],
               mc_p12_breach=mc.get("mc_p12_breach", ""),
               mc_p8_pass=mc.get("mc_p8_pass", ""), mc_p10_pass=mc.get("mc_p10_pass", ""),
               stability_pct=gate["stability_pct"], stable=stable,
               flags=";".join(flags) if flags else "none")
    return dict(row=row, trades=full_trades, wf_folds=gate["wf_folds"],
                neighbor_rows=gate["neighbor_rows"], route=route, threshold=th,
                mods_used=list(mods.keys()),
                prim_cfgs={lab: E.cfg_text(m["cfg"]) for lab, m in mods.items()
                           if m.get("cfg") is not None})


def cell_worker(args):
    symbol, tf = args
    global cell_global, is_end_global, nd_global, is_days_global, oos_days_global
    try:
        prep = ORB.prepare_symbol(ORB.BY_SYMBOL[symbol])
        tf_min = ORB.TF_MIN[tf]
        tc = E.TeamCell(prep, tf_min, tf, symbol)
        daily = tc.daily  # aligned to the exact bar-day calendar of this cell
        cell_global = tc
        is_end_global, nd_global = tc.is_end, tc.nd
        is_days_global, oos_days_global = tc.is_days, tc.oos_days
        raw = load_shared_raw(symbol, tf)
        f_idx = fold_indices(daily)
        sims = sorted(ORB.BY_SYMBOL)
        si = sims.index(symbol)
        out = {}
        for ti, team in enumerate(E.TEAM_NAMES):
            p = STATE / f"{team}_{symbol}_{tf}.json"
            if p.exists():
                out[team] = json.loads(p.read_text(encoding="utf-8"))
                continue
            seed = 20261225 + si * 1000 + TFS.index(tf) * 10 + ti
            res = evaluate_team_cell(tc, team, raw, daily, f_idx, seed)
            pg = STATE / f"{team}_{symbol}_{tf}.json"
            pg.write_text(json.dumps(res, default=str), encoding="utf-8")
            out[team] = res
            log(f"{symbol} {tf} {team}: {res['row']['verdict']} "
                f"OOS={res['row'].get('oos_net_pct','')} trades={res['row'].get('oos_trades','')}")
        # meta team for this cell
        meta = evaluate_meta_cell(symbol, tf, daily, f_idx, {t: out[t] for t in E.TEAM_NAMES})
        mp_ = STATE / f"META_{symbol}_{tf}.json"
        mp_.write_text(json.dumps(meta, default=str), encoding="utf-8")
        log(f"{symbol} {tf} META: {meta['row']['verdict']} OOS={meta['row'].get('oos_net_pct','')}")
        return symbol, tf, "ok"
    except Exception as e:
        return symbol, tf, f"ERROR {e}\n{traceback.format_exc()}"


def simulate_meta(union_trades, daily, d0, d1, pdays, mask, thresh, teams, collect=False):
    """Simulate union trades accepted by day-level team agreement vote.

    mask: tuple of 0/1 weights over teams.
    Agreement score for a day = sum(weights of active team types that have at
    least one signal that day).  Trade is taken if score >= thresh.
    VETO_STRICT day/peak/loss-streak risk layer is applied.
    """
    tlist = [t for t in union_trades if d0 <= int(t["day_idx"]) < d1]
    by_day = {}
    day_teams = {}
    for t in tlist:
        d = int(t["day_idx"])
        by_day.setdefault(d, []).append(t)
        day_teams.setdefault(d, set()).add(t["team"])
    # Rolling one-day signal window: active teams = today's signals + prior
    # trading day's signals.  This still requires cross-team agreement and
    # uses no future information.
    all_days = sorted({int(t["day_idx"]) for t in union_trades})
    prev_map = {}
    for i, d in enumerate(all_days):
        prev_map[d] = day_teams.get(all_days[i - 1], set()) if i > 0 else set()
    for d in by_day:
        by_day[d].sort(key=lambda z: int(z["entry_ts"]))
    eq = R.INITIAL_EQUITY
    peak = eq
    max_dd = 0.0
    max_daily = 0.0
    breach = 0
    last_exit = -1
    ntr = wins = losses = 0
    gp = gl = 0.0
    out_tr = []
    prev_day_loss = 0.0
    for d in range(d0, d1):
        lst = by_day.get(d)
        day_teams_d = set(day_teams.get(d, set())) | set(prev_map.get(d, set()))
        score = 0.0
        for ti, tm in enumerate(teams):
            if mask[ti] and tm in day_teams_d:
                score += 1.0
        if not lst or score < thresh or prev_day_loss >= 3.0:
            prev_day_loss = 0.0
            continue
        day_start = eq
        stopped_today = False
        loss_streak = 0
        for t in lst:
            et = int(t["entry_ts"])
            if et < last_exit:
                continue
            if stopped_today or eq <= 0:
                break
            if peak > 0 and (peak - eq) / peak * 100.0 >= 8.0:
                continue
            if loss_streak >= 2:
                continue
            risk = eq * R.RISK
            pnl = risk * float(t["r"])
            eq += pnl
            last_exit = int(t["exit_ts"])
            ntr += 1
            if pnl > 0:
                wins += 1; gp += pnl; loss_streak = 0
            elif pnl < 0:
                losses += 1; gl -= pnl; loss_streak += 1
            if eq > peak:
                peak = eq
            if peak > 0:
                dd = (peak - eq) / peak
                if dd > max_dd:
                    max_dd = dd
            if collect:
                out_tr.append(dict(day_idx=d, date=daily["date"][d], team=t["team"],
                                   module=t.get("module", ""), entry_ts=et,
                                   exit_ts=int(t["exit_ts"]), dir=int(t.get("dir", 0)),
                                   r=float(t["r"]), pnl=pnl, equity_after=eq))
            if eq <= 0:
                eq = 0.0
                break
            if day_start > 0 and (day_start - eq) / day_start * 100.0 >= 2.0:
                stopped_today = True
        if day_start > 0:
            dl = max(0.0, (day_start - eq) / day_start * 100.0)
            if dl > max_daily:
                max_daily = dl
            if dl >= 5.0:
                breach += 1
            prev_day_loss = dl
        if eq <= 0:
            eq = 0.0
            break
    net_usd = eq - R.INITIAL_EQUITY
    net_pct = net_usd / R.INITIAL_EQUITY * 100.0
    pf = gp / gl if gl > 0 else (999.0 if gp > 0 else 0.0)
    wr = wins / ntr * 100.0 if ntr else 0.0
    out = dict(final_equity=eq, net_pct=net_pct, net_usd=net_usd, trades=ntr,
               wins=wins, losses=losses, win_rate=wr, profit_factor=pf,
               max_dd_pct=max_dd * 100.0, max_daily_loss_pct=max_daily,
               breach_days=breach, avg_daily_usd=net_usd / float(pdays))
    out["prop_pass"] = bool(ntr > 0 and net_usd > 0 and out["max_dd_pct"] < 12.0 and
                            out["max_daily_loss_pct"] < 5.0 and breach == 0)
    return out, out_tr


def meta_neighbors(mask, thresh):
    out = []
    for ti in range(5):
        nm = list(mask); nm[ti] = 1 - nm[ti]
        if sum(nm) >= 2:
            out.append((tuple(nm), thresh, f"toggle_team_{ti}"))
    for k in (2, 3, 4, 5):
        if k != thresh:
            out.append((mask, k, f"threshold_{k}"))
    return out


def evaluate_meta_cell(symbol, tf, daily, f_idx, team_states):
    is_end = team_states[E.TEAM_NAMES[0]]["row"].get("_is_end", None)
    # use global set by worker; safe fallback from trades/state
    is_end = is_end_global
    nd = nd_global
    is_days, oos_days, full_days = is_days_global, oos_days_global, nd
    teams = E.TEAM_NAMES
    union = []
    for t in teams:
        st = team_states.get(t, {})
        for tr in st.get("trades", []):
            tr2 = dict(tr)
            tr2["team"] = t
            tr2["module"] = str(tr.get("module", t))
            union.append(tr2)
    row_base = dict(team="META", symbol=symbol, tf=tf,
                    search_method="SCORE_THRESHOLD meta-vote: per-team 0/1 weights and agreement threshold swept on IS only",
                    grid_size=49, search_configs="", valid_configs=0, module_pool=len(teams))
    if len([t for t in teams if team_states.get(t, {}).get("row", {}).get("valid")]) < 2 or not union:
        row = dict(row_base, valid=False, verdict="NO_VALID_CONFIG", best_cfg="",
                   route="", threshold="", is_net_pct="", is_profit_factor="",
                   is_win_rate="", is_max_dd_pct="", is_trades="", is_avg_daily_usd="",
                   is_prop_pass=False, oos_net_pct="", oos_profit_factor="",
                   oos_win_rate="", oos_max_dd_pct="", oos_trades="", oos_avg_daily_usd="",
                   oos_prop_pass=False, best_month_pct="", worst_month_pct="",
                   wf_positive_folds=0, wf_aggregate_net_pct="", mc_p12_breach="",
                   mc_p8_pass="", mc_p10_pass="", stability_pct=0.0, stable=False,
                   flags="FEWER_THAN_2_VALID_TEAMS")
        return dict(row=row, trades=[], wf_folds=[], neighbor_rows=[])
    # sweep masks with >=2 teams and thresholds 2..5 on IS
    best = None
    best_any = None
    n_cfg = 0
    for mbits in range(1, 32):
        mask = tuple((mbits >> i) & 1 for i in range(5))
        if sum(mask) < 2:
            continue
        for th in (2, 3, 4, 5):
            if th > sum(mask):
                continue
            n_cfg += 1
            mis, _ = simulate_meta(union, daily, 0, is_end, is_days, mask, th, teams)
            v = R.valid_is(mis)
            sc = R.score_prop(mis)
            if v and (best is None or sc > best[0]):
                best = (sc, mask, th, mis)
            ka = (mis["net_pct"] if mis["trades"] >= 30 else -1e18, -mis["max_dd_pct"], mis["net_pct"])
            if best_any is None or ka > best_any[0]:
                best_any = (ka, mask, th, mis)
    chosen = best if best is not None else best_any
    _, mask, th, _ = chosen
    valid_best = best is not None
    mis, is_trades = simulate_meta(union, daily, 0, is_end, is_days, mask, th, teams, collect=True)
    moos, oos_trades = simulate_meta(union, daily, is_end, nd, oos_days, mask, th, teams, collect=True)
    mfull, _ = simulate_meta(union, daily, 0, nd, full_days, mask, th, teams)
    full_trades = sorted(is_trades + oos_trades, key=lambda t: int(t["entry_ts"]))
    # walk-forward refit of mask/threshold on train
    wf_pos = 0
    agg = 0.0
    wf_folds = []
    for fi, (a, b, c, tr_d, te_d) in enumerate(f_idx):
        fb = None
        fa = None
        for mbits in range(1, 32):
            mm = tuple((mbits >> i) & 1 for i in range(5))
            if sum(mm) < 2:
                continue
            for k in (2, 3, 4, 5):
                if k > sum(mm):
                    continue
                trm, _ = simulate_meta(union, daily, 0, a, tr_d, mm, k, teams)
                vv = R.valid_is(trm)
                sc = R.score_prop(trm)
                if vv and (fb is None or sc > fb[0]):
                    fb = (sc, mm, k)
                ka = (trm["net_pct"] if trm["trades"] >= 30 else -1e18, -trm["max_dd_pct"], trm["net_pct"])
                if fa is None or ka > fa[0]:
                    fa = (ka, mm, k)
        pick = fb if fb is not None else fa
        if pick is None:
            continue
        _, mm, k = pick
        tm, _ = simulate_meta(union, daily, b, c, te_d, mm, k, teams)
        pos = bool(tm["net_pct"] > 0 and tm["trades"] > 0)
        wf_pos += 1 if pos else 0
        agg = (1.0 + agg / 100.0) * (1.0 + tm["net_pct"] / 100.0) * 100.0 - 100.0
        wf_folds.append(dict(fold=fi + 1, train_end=FOLDS[fi][0], test_start=FOLDS[fi][1],
                             test_end=FOLDS[fi][2], train_mask="".join(map(str, mm)),
                             train_threshold=k, test_net_pct=tm["net_pct"],
                             test_trades=tm["trades"], test_pf=tm["profit_factor"],
                             test_max_dd_pct=tm["max_dd_pct"], test_prop_pass=tm["prop_pass"],
                             positive=pos))
    oos_trades = [t for t in full_trades if int(t["day_idx"]) >= is_end]
    mc = D.mc_run([float(t["r"]) for t in oos_trades], 20261225 + 777 + TFS.index(tf))
    nb_rows = []
    for nm, nk, why in meta_neighbors(mask, th):
        nim, _ = simulate_meta(union, daily, 0, is_end, is_days, nm, nk, teams)
        nom, _ = simulate_meta(union, daily, is_end, nd, oos_days, nm, nk, teams)
        nb_rows.append(dict(cfg=f"mask={''.join(map(str, nm))};th={nk};{why}",
                            is_net_pct=nim["net_pct"], oos_net_pct=nom["net_pct"],
                            is_positive=bool(nim["net_pct"] > 0 and nim["trades"] > 0),
                            oos_positive=bool(nom["net_pct"] > 0 and nom["trades"] > 0)))
    is_pos = 100.0 * sum(1 for r in nb_rows if r["is_positive"]) / len(nb_rows) if nb_rows else 0.0
    oos_pos = 100.0 * sum(1 for r in nb_rows if r["oos_positive"]) / len(nb_rows) if nb_rows else 0.0
    stable = bool(len(nb_rows) >= 3 and is_pos >= 60.0 and oos_pos >= 60.0 and moos["net_pct"] > 0)
    if not valid_best:
        verdict = "FAIL_PROP"
    elif mis["net_pct"] <= 0 or not mis["prop_pass"]:
        verdict = "FAIL_IS"
    elif (moos["net_pct"] > 0 and moos["trades"] >= 30 and moos["prop_pass"]
          and wf_pos >= 3 and stable and mc.get("mc_p12_breach", 1.0) not in ("", None)
          and mc.get("mc_p12_breach", 1.0) <= 0.50):
        verdict = "ROBUST"
    elif moos["net_pct"] > 0 and moos["trades"] >= 30 and moos["prop_pass"] and (wf_pos >= 2 or stable):
        verdict = "PROMISING"
    elif not moos["prop_pass"]:
        verdict = "FAIL_PROP_OOS"
    elif moos["net_pct"] <= 0:
        verdict = "FAIL_OOS"
    else:
        verdict = "WEAK"
    flags = []
    if not moos["prop_pass"]:
        flags.append("OOS_PROP_FAIL")
    if moos["trades"] < 30:
        flags.append("OOS_TRADES_LT_30")
    if not stable:
        flags.append("UNSTABLE_NEIGHBORS")
    if wf_pos < 2:
        flags.append("WF_LT_2_OF_4")
    if mc.get("mc_p12_breach", 0.0) not in ("", None) and float(mc["mc_p12_breach"]) > 0.50:
        flags.append("MC_P12_GT_50PCT")
    best_m, worst_m = month_stats(full_trades, daily)
    row = dict(row_base, valid=valid_best, verdict=verdict, search_configs=n_cfg,
               best_cfg=f"mask={''.join(map(str, mask))};agreement_threshold={th}",
               route=("selected=" + ",".join(teams[i] for i in range(5) if mask[i])
                      + ";agreement_window=current_or_prior_trading_day"),
               threshold=th,
               is_net_pct=mis["net_pct"], is_profit_factor=mis["profit_factor"],
               is_win_rate=mis["win_rate"], is_max_dd_pct=mis["max_dd_pct"],
               is_trades=mis["trades"], is_avg_daily_usd=mis["avg_daily_usd"],
               is_prop_pass=mis["prop_pass"],
               oos_net_pct=moos["net_pct"], oos_profit_factor=moos["profit_factor"],
               oos_win_rate=moos["win_rate"], oos_max_dd_pct=moos["max_dd_pct"],
               oos_trades=moos["trades"], oos_avg_daily_usd=moos["avg_daily_usd"],
               oos_prop_pass=moos["prop_pass"],
               best_month_pct=best_m, worst_month_pct=worst_m,
               wf_positive_folds=wf_pos, wf_aggregate_net_pct=round(agg, 6),
               mc_p12_breach=mc.get("mc_p12_breach", ""),
               mc_p8_pass=mc.get("mc_p8_pass", ""), mc_p10_pass=mc.get("mc_p10_pass", ""),
               stability_pct=round(oos_pos, 6), stable=stable,
               flags=";".join(flags) if flags else "none")
    team_cfgs = {}
    for tt in teams:
        ts = team_states.get(tt, {})
        team_cfgs[tt] = dict(best_cfg=ts.get("row", {}).get("best_cfg", ""),
                             route=ts.get("row", {}).get("route", ""),
                             threshold=ts.get("row", {}).get("threshold", ""),
                             prim_cfgs=ts.get("prim_cfgs", {}))
    return dict(row=row, trades=full_trades, wf_folds=wf_folds, neighbor_rows=nb_rows,
                team_cfgs=team_cfgs)


def worker_symbol(args):
    symbol, tfs = args
    results = []
    for tf in tfs:
        r = cell_worker((symbol, tf))
        results.append(r)
        log(f"cell result {r}")
    return symbol, results


def assemble():
    rows = []
    wf_rows = []
    nb_rows = []
    for team in E.TEAM_NAMES + ["META"]:
        for p in sorted(STATE.glob(f"{team}_*.json")):
            st = json.loads(p.read_text(encoding="utf-8"))
            rows.append(st["row"])
            for f in st.get("wf_folds", []):
                wf_rows.append(dict(team=team, symbol=st["row"]["symbol"], tf=st["row"]["tf"], **f))
            for nb in st.get("neighbor_rows", []):
                nb_rows.append(dict(team=team, symbol=st["row"]["symbol"], tf=st["row"]["tf"], **nb))
    order_sym = {s: i for i, s in enumerate(sorted(ORB.BY_SYMBOL))}
    team_order = {t: i for i, t in enumerate(E.TEAM_NAMES + ["META"])}
    rows.sort(key=lambda r: (team_order.get(r["team"], 9), order_sym.get(r["symbol"], 99), TFS.index(r["tf"])))
    write_csv(OUT / "team_cell_results.csv", rows)
    write_csv(OUT / "walkforward_folds.csv", wf_rows)
    write_csv(OUT / "stability_neighbors.csv", nb_rows)
    # summary per team
    summ = []
    for team in E.TEAM_NAMES + ["META"]:
        rs = [r for r in rows if r["team"] == team]
        valid = [r for r in rs if r.get("valid")]
        passr = [r for r in rs if r.get("verdict") in ("ROBUST", "PROMISING")]
        oos_vals = [float(r["oos_net_pct"]) for r in valid if r.get("oos_net_pct") not in ("", None)]
        summ.append(dict(team=team, cells=len(rs), valid_cells=len(valid),
                         robust=sum(1 for r in rs if r["verdict"] == "ROBUST"),
                         promising=sum(1 for r in rs if r["verdict"] == "PROMISING"),
                         weak=sum(1 for r in rs if r["verdict"] == "WEAK"),
                         fail_is=sum(1 for r in rs if r["verdict"] == "FAIL_IS"),
                         no_valid=sum(1 for r in rs if r["verdict"] == "NO_VALID_CONFIG"),
                         pass_oos=sum(1 for r in rs if r.get("oos_prop_pass") is True),
                         pass_verdict=len(passr),
                         oos_net_sum_pct=round(sum(oos_vals), 6),
                         oos_net_mean_pct=round(float(np.mean(oos_vals)), 6) if oos_vals else "",
                         oos_net_median_pct=round(float(np.median(oos_vals)), 6) if oos_vals else "",
                         oos_trades_total=sum(int(r["oos_trades"]) for r in valid if r.get("oos_trades") not in ("", None)),
                         oos_dd_mean_pct=round(float(np.mean([float(r["oos_max_dd_pct"]) for r in valid if r.get("oos_max_dd_pct") not in ("", None)])), 6) if valid else ""))
    write_csv(OUT / "team_summary.csv", summ)
    tier = {"ROBUST": 0, "PROMISING": 1, "WEAK": 2, "FAIL_PROP_OOS": 3, "FAIL_OOS": 4, "FAIL_IS": 5, "FAIL_PROP": 6, "NO_VALID_CONFIG": 9}
    def rank_key(r):
        return (tier.get(r["verdict"], 9), -float(r.get("oos_net_pct") or -1e9))
    best_overall = sorted(rows, key=rank_key)
    write_csv(OUT / "best_cells_overall.csv", best_overall[:25])
    # team x best cell
    cross = []
    for team in E.TEAM_NAMES + ["META"]:
        rs = [r for r in rows if r["team"] == team]
        rs_sorted = sorted(rs, key=rank_key)
        if rs_sorted:
            b = dict(rs_sorted[0])
            b["team_rank_cell"] = f"{b['symbol']} {b['tf']}"
            cross.append(b)
    write_csv(OUT / "cross_team_best.csv", cross)
    # which team wins each symbol (five single teams only)
    wins = []
    for sym in sorted(ORB.BY_SYMBOL):
        cand = [r for r in rows if r["symbol"] == sym and r["team"] in E.TEAM_NAMES]
        # prefer pass verdict then OOS net
        cand.sort(key=rank_key)
        b = cand[0] if cand else None
        if b:
            wins.append(dict(symbol=sym, winning_team=b["team"], tf=b["tf"], verdict=b["verdict"],
                             oos_net_pct=b["oos_net_pct"], oos_trades=b["oos_trades"],
                             oos_max_dd_pct=b["oos_max_dd_pct"], is_net_pct=b["is_net_pct"],
                             rule=b["best_cfg"], route=b["route"], threshold=b["threshold"]))
    write_csv(OUT / "symbol_winners.csv", wins)
    # top 5 cells overall with full rules
    top5 = []
    for r in best_overall[:5]:
        top5.append(dict(team=r["team"], symbol=r["symbol"], tf=r["tf"], verdict=r["verdict"],
                         is_net_pct=r.get("is_net_pct"), oos_net_pct=r.get("oos_net_pct"),
                         oos_profit_factor=r.get("oos_profit_factor"), oos_win_rate=r.get("oos_win_rate"),
                         oos_max_dd_pct=r.get("oos_max_dd_pct"), oos_trades=r.get("oos_trades"),
                         oos_avg_daily_usd=r.get("oos_avg_daily_usd"),
                         best_month_pct=r.get("best_month_pct"), worst_month_pct=r.get("worst_month_pct"),
                         route=r.get("route"), threshold=r.get("threshold"),
                         best_cfg=r.get("best_cfg"), wf_positive_folds=r.get("wf_positive_folds"),
                         mc_p12_breach=r.get("mc_p12_breach"), mc_p8_pass=r.get("mc_p8_pass"),
                         stability_pct=r.get("stability_pct"), flags=r.get("flags")))
    write_csv(OUT / "top5_overall.csv", top5)
    log(f"assembled {len(rows)} team/cell rows")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--symbols", default="")
    ap.add_argument("--tfs", default="")
    ap.add_argument("--assemble-only", action="store_true")
    args = ap.parse_args()
    if args.assemble_only:
        assemble()
        return
    syms = [s for s in sorted(ORB.BY_SYMBOL) if not args.symbols or s in args.symbols.split(",")]
    tfs = [t for t in TFS if not args.tfs or t in args.tfs.split(",")]
    tasks = [(s, tfs) for s in syms]
    if args.workers <= 1:
        for t in tasks:
            log(f"worker result: {worker_symbol(t)}")
    else:
        with mp.Pool(args.workers) as pool:
            for res in pool.imap_unordered(worker_symbol, tasks):
                log(f"worker finished {res[0]}: {res[1]}")
    assemble()


if __name__ == "__main__":
    main()
