"""Run the 11-symbol x 4-timeframe multi-agent study.

Stage A: each module alone (baseline preset) with 1% risk.
Stage B: IS-fitted router over regimes with baseline module presets.
Stage C: IS-only grid over router hyper-parameters and module presets.
Validation: locked holdout, 4-fold walk-forward refit, MC 1000, stability,
overfitting verdict.

The runner caches raw module trade streams per cell and per-cell states, so it
is resumable.  Run in the background: python3 python/multiagent/run_multiagent.py
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import json
import math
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
from multiagent import modules as MM
from multiagent import router as R

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

OUT_DIR = ROOT / "results" / "multiagent"
CACHE_DIR = OUT_DIR / "_cache"
STATE_DIR = OUT_DIR / "_state"
TRADES_DIR = OUT_DIR / "trades"
CHART_DIR = OUT_DIR / "charts"
for _d in (OUT_DIR, CACHE_DIR, STATE_DIR, TRADES_DIR, CHART_DIR):
    _d.mkdir(parents=True, exist_ok=True)

IS_DAYS = 1277
OOS_DAYS = 548
FULL_DAYS = 1825
MC_RESAMPLES = 1000
FOLDS = [
    ("2022-06-30", "2022-07-01", "2022-12-31"),
    ("2022-12-30", "2023-01-01", "2023-06-30"),
    ("2023-06-30", "2023-07-01", "2023-12-31"),
    ("2023-12-31", "2024-01-01", "2024-06-30"),
]
RUN_START = time.time()


def log(msg: str) -> None:
    print(f"[{time.time() - RUN_START:7.1f}s] {msg}", flush=True)


def write_csv(path: Path, rows: Sequence[Dict[str, object]]) -> None:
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
                if isinstance(v, float):
                    out[k] = round(v, 6) if math.isfinite(v) else ""
                elif isinstance(v, (np.floating,)):
                    fv = float(v)
                    out[k] = round(fv, 6) if math.isfinite(fv) else ""
                elif isinstance(v, (np.integer,)):
                    out[k] = int(v)
                elif isinstance(v, (np.bool_,)):
                    out[k] = bool(v)
                else:
                    out[k] = v
            w.writerow(out)


def prefixed(prefix: str, m: Dict[str, float]) -> Dict[str, object]:
    d: Dict[str, object] = {}
    for k in ("net_pct", "net_usd", "trades", "win_rate", "profit_factor",
              "max_dd_pct", "max_daily_loss_pct", "breach_days", "avg_daily_usd",
              "final_equity", "wins", "losses"):
        v = m.get(k, 0.0)
        if k in ("trades", "wins", "losses", "breach_days"):
            d[f"{prefix}_{k}"] = int(round(float(v)))
        else:
            d[f"{prefix}_{k}"] = float(v)
    d[f"{prefix}_prop_pass"] = bool(m.get("prop_pass", False))
    return d


def gen_symbol_cache(symbol: str, tf_names: Sequence[str], force: bool = False) -> None:
    sym = ORB.BY_SYMBOL[symbol]
    pending = [t for t in tf_names if force or not (CACHE_DIR / f"{symbol}_{t}.json").exists()]
    if not pending:
        return
    log(f"{symbol}: loading and preparing raw data")
    prep = ORB.prepare_symbol(sym)
    raw1m = prep["raw"]
    htf_cache: Dict[str, object] = {}
    for tf_name in pending:
        tf_min = ORB.TF_MIN[tf_name]
        t0 = time.time()
        streams: Dict[str, Dict[str, List[Dict[str, object]]]] = {}
        streams["orb"] = MM.orb_streams(prep, tf_min)
        streams["or_momentum"] = MM.orm_streams(prep, tf_min)
        streams["trend_pullback"] = MM.tp_streams(prep, tf_min)
        streams["fib_pullback"] = MM.fib_streams(prep, tf_min)
        streams["mean_reversion"] = MM.meanrev_streams(prep, tf_min)
        streams["btb_sp2l"] = MM.btb_streams(prep, tf_name, tf_min, raw1m)
        streams["snd"] = MM.snd_streams(prep, tf_name, raw1m, htf_cache)
        path = CACHE_DIR / f"{symbol}_{tf_name}.json"
        path.write_text(json.dumps(streams), encoding="utf-8")
        log(f"{symbol} {tf_name}: module streams cached in {time.time() - t0:.1f}s "
            f"({ {m: sum(len(v) for v in d.values()) for m, d in streams.items()} })")


def load_streams(symbol: str, tf_name: str) -> Dict[str, Dict[str, List[Dict[str, object]]]]:
    p = CACHE_DIR / f"{symbol}_{tf_name}.json"
    return json.loads(p.read_text(encoding="utf-8"))


def mc_run(trade_rs: Sequence[float], seed: int) -> Dict[str, object]:
    n = len(trade_rs)
    if n == 0:
        return dict(mc_resamples=MC_RESAMPLES, mc_p12_breach="", mc_p8_pass="", mc_p10_pass="",
                    mc_p_daily5_breach="", mc_median_net_pct="", mc_median_maxdd_pct="", mc_trades=0)
    rr = np.asarray(trade_rs, dtype=np.float64)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(MC_RESAMPLES, n))
    p12 = p8 = p10 = pdl = 0
    nets = np.empty(MC_RESAMPLES)
    dds = np.empty(MC_RESAMPLES)
    for k in range(MC_RESAMPLES):
        eq = 10000.0
        peak = eq
        mdd = 0.0
        daily_breach = 0
        for j in idx[k]:
            r = rr[j]
            pnl = eq * 0.01 * r
            eq += pnl
            if eq > peak:
                peak = eq
            if peak > 0:
                dd = (peak - eq) / peak
                if dd > mdd:
                    mdd = dd
            if r <= -5.0:
                daily_breach = 1
            if eq <= 0:
                eq = 0.0
                break
        net = (eq / 10000.0 - 1.0) * 100.0
        nets[k] = net
        dds[k] = mdd * 100.0
        if mdd >= 0.12:
            p12 += 1
        if net >= 8.0:
            p8 += 1
        if net >= 10.0:
            p10 += 1
        if daily_breach:
            pdl += 1
    return dict(mc_resamples=MC_RESAMPLES, mc_p12_breach=round(p12 / MC_RESAMPLES, 6),
                mc_p8_pass=round(p8 / MC_RESAMPLES, 6), mc_p10_pass=round(p10 / MC_RESAMPLES, 6),
                mc_p_daily5_breach=round(pdl / MC_RESAMPLES, 6),
                mc_median_net_pct=round(float(np.median(nets)), 6),
                mc_median_maxdd_pct=round(float(np.median(dds)), 6), mc_trades=n)


def hp_literal(hp: Dict[str, float], route: Sequence[Optional[str]]) -> str:
    rt = "|".join(f"{R.REGIME_NAMES[i]}:{route[i] if route[i] else 'none'}" for i in range(4))
    return (f"vote_min={hp['vote_min']};factor_weight={hp['factor_weight']};"
            f"recent_look={hp['recent_look']};min_regime_trades={hp['min_regime_trades']};route={rt}")


def route_rows(symbol: str, tf_name: str, clock: str, route: Sequence[Optional[str]],
               streams: Dict[str, Dict[str, object]], daily: Dict[str, object],
               d0: int, d1: int, elig: Dict[str, np.ndarray]) -> List[Dict[str, object]]:
    rows = []
    reg = daily["regime"]
    for rg in range(4):
        key = route[rg]
        row = dict(symbol=symbol, tf=tf_name, clock=clock, regime=R.REGIME_NAMES[rg],
                   selected=(key if key else "none"))
        module = preset = ""
        tr = 0
        netr = 0.0
        if key:
            st = streams[key]
            module, preset = key.split("|", 1)
            m = (st["day_idx"] >= d0) & (st["day_idx"] < d1) & elig[key] & (reg[st["day_idx"]] == rg)
            tr = int(m.sum())
            netr = float(st["r"][m].sum()) if tr else 0.0
        row.update(module=module, preset=preset, is_regime_trades=tr, is_regime_sum_r=round(netr, 6))
        rows.append(row)
    return rows


def pick_best_config(streams_all, daily, factor, hp_list, d0, d1, period_days):
    best = None
    valid_count = 0
    best_any = None
    for hp in hp_list:
        elig = {k: R.compute_elig(st, daily, factor, hp) for k, st in streams_all.items()}
        route = R.fit_route(streams_all, daily, elig, d0, d1, hp["min_regime_trades"])
        m, _ = R.simulate_route(route, streams_all, elig, daily, d0, d1, period_days)
        v = R.valid_is(m)
        sc = R.score_prop(m)
        if v:
            valid_count += 1
            if best is None or sc > best[0]:
                best = (sc, hp, route, elig, m)
        keyany = (m["net_pct"] if m["trades"] >= 30 else -1e18, -m["max_dd_pct"])
        if best_any is None or keyany > best_any[0]:
            best_any = (keyany, hp, route, elig, m)
    if best is not None:
        return dict(valid=True, hp=best[1], route=best[2], elig=best[3], is_m=best[4],
                    valid_configs=valid_count)
    _, hp, route, elig, m = best_any
    return dict(valid=False, hp=hp, route=route, elig=elig, is_m=m, valid_configs=valid_count)


def make_charts(symbol: str, tf_name: str, trades: List[Dict[str, object]]) -> None:
    tag = f"{symbol}_{tf_name}"
    fig, ax = plt.subplots(figsize=(8.2, 3.0), dpi=100)
    if not trades:
        ax.text(0.5, 0.5, "No trades", ha="center", va="center", transform=ax.transAxes)
        ax.set_title(f"{symbol} {tf_name} equity (no trades)")
    else:
        dates = [dt.date.fromisoformat(str(t["date"])) for t in trades]
        eq = [R.INITIAL_EQUITY] + [float(t["equity_after"]) for t in trades]
        dts = [dates[0]] + dates
        ax.plot(dts, eq, color="#1f4e79", lw=1.3)
        ax.axhline(R.INITIAL_EQUITY, color="grey", lw=0.7, ls="--")
        split = dt.date(2024, 7, 1)
        if dts[0] <= split <= dts[-1]:
            ax.axvline(split, color="#c00000", lw=0.9, ls=":")
        ax.set_title(f"{symbol} {tf_name} multi-agent best IS router - full equity")
        ax.set_ylabel("Equity (USD)")
        ax.grid(alpha=0.25)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(CHART_DIR / f"{tag}_equity.png")
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(8.2, 3.0), dpi=100)
    if not trades:
        ax.text(0.5, 0.5, "No trades", ha="center", va="center", transform=ax.transAxes)
        ax.set_title(f"{symbol} {tf_name} drawdown (no trades)")
    else:
        dates = [dt.date.fromisoformat(str(t["date"])) for t in trades]
        eq = np.array([R.INITIAL_EQUITY] + [float(t["equity_after"]) for t in trades])
        peak = np.maximum.accumulate(eq)
        dd = (peak - eq) / np.where(peak > 0, peak, 1.0) * 100.0
        dts = [dates[0]] + dates
        ax.fill_between(dts, -dd, 0, color="#c00000", alpha=0.35)
        ax.plot(dts, -dd, color="#c00000", lw=1.0)
        ax.set_title(f"{symbol} {tf_name} multi-agent best IS router - full drawdown")
        ax.set_ylabel("Drawdown (%)")
        ax.grid(alpha=0.25)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(CHART_DIR / f"{tag}_drawdown.png")
    plt.close(fig)


def process_cell(symbol: str, tf_name: str, tf_min: int, prep: Dict[str, object]) -> None:
    state_path = STATE_DIR / f"{symbol}_{tf_name}.json"
    if state_path.exists():
        log(f"{symbol} {tf_name}: state exists, skipping")
        return
    t0 = time.time()
    raw_streams = load_streams(symbol, tf_name)
    daily = R.build_daily(prep["raw"])
    nd = int(daily["n"])
    dates = daily["date"]
    is_end = bisect.bisect_left(dates, ORB.SPLIT_DATE)
    streams_all: Dict[str, Dict[str, object]] = {}
    streams_base: Dict[str, Dict[str, object]] = {}
    module_keys: Dict[str, List[str]] = {}
    for module in MM.MODULES:
        presets = raw_streams.get(module, {})
        module_keys[module] = []
        for preset, trs in presets.items():
            key = f"{module}|{preset}"
            st = R.make_stream(trs, module, daily)
            streams_all[key] = st
            module_keys[module].append(key)
            if preset == MM.BASELINE_PRESET[module]:
                streams_base[key] = st

    # ---------- Stage A: each module alone ----------
    a_rows = []
    for module in MM.MODULES:
        preset = MM.BASELINE_PRESET[module]
        key = f"{module}|{preset}"
        st = streams_base[key]
        mis = R.simulate_single(st, daily, 0, is_end, IS_DAYS)
        moos = R.simulate_single(st, daily, is_end, nd, OOS_DAYS)
        mfull = R.simulate_single(st, daily, 0, nd, FULL_DAYS)
        row = dict(symbol=symbol, tf=tf_name, module=module, preset=preset)
        row.update(prefixed("is", mis)); row.update(prefixed("oos", moos)); row.update(prefixed("full", mfull))
        row["positive_both"] = bool(mis["net_pct"] > 0 and moos["net_pct"] > 0 and mis["trades"] > 0)
        a_rows.append(row)

    # ---------- factor layer (IS fit) ----------
    factor_is = R.fit_factor(daily, is_end)

    # ---------- Stage B: fixed desk/factor, baseline presets, IS-fitted route ----------
    elig_b = {k: R.compute_elig(st, daily, factor_is, R.STAGE_B_HP) for k, st in streams_base.items()}
    route_b = R.fit_route(streams_base, daily, elig_b, 0, is_end, R.STAGE_B_HP["min_regime_trades"])
    bis_m, _ = R.simulate_route(route_b, streams_base, elig_b, daily, 0, is_end, IS_DAYS)
    boos_m, _ = R.simulate_route(route_b, streams_base, elig_b, daily, is_end, nd, OOS_DAYS)
    bfull_m, _ = R.simulate_route(route_b, streams_base, elig_b, daily, 0, nd, FULL_DAYS)
    b_row = dict(symbol=symbol, tf=tf_name, **R.STAGE_B_HP,
                 route="|".join(f"{R.REGIME_NAMES[i]}:{route_b[i] or 'none'}" for i in range(4)),
                 config_count=1, routing_rows=4)
    b_row.update(prefixed("is", bis_m)); b_row.update(prefixed("oos", boos_m)); b_row.update(prefixed("full", bfull_m))
    b_routes = route_rows(symbol, tf_name, "et", route_b, streams_base, daily, 0, is_end, elig_b)

    # ---------- Stage C: IS grid over router HP + module presets ----------
    bestc = pick_best_config(streams_all, daily, factor_is, R.HYPERGRID, 0, is_end, IS_DAYS)
    hp = bestc["hp"]
    route_c = bestc["route"]
    elig_c = bestc["elig"]
    c_is = bestc["is_m"]
    c_oos, oos_trades = R.simulate_route(route_c, streams_all, elig_c, daily, is_end, nd, OOS_DAYS, collect=True)
    c_full, full_trades = R.simulate_route(route_c, streams_all, elig_c, daily, 0, nd, FULL_DAYS, collect=True)
    c_row = dict(symbol=symbol, tf=tf_name, valid=bool(bestc["valid"]),
                 search_method="grid 24 router HP x 4 regime fits over module presets",
                 search_configs=len(R.HYPERGRID), module_preset_candidates=len(streams_all),
                 regime_module_evaluations=len(R.HYPERGRID) * 4 * len(streams_all),
                 valid_configs=int(bestc["valid_configs"]),
                 vote_min=hp["vote_min"], factor_weight=hp["factor_weight"],
                 recent_look=int(hp["recent_look"]), min_regime_trades=int(hp["min_regime_trades"]),
                 cfg=hp_literal(hp, route_c),
                 route="|".join(f"{R.REGIME_NAMES[i]}:{route_c[i] or 'none'}" for i in range(4)))
    c_row.update(prefixed("is", c_is)); c_row.update(prefixed("oos", c_oos)); c_row.update(prefixed("full", c_full))
    c_routes = route_rows(symbol, tf_name, "et", route_c, streams_all, daily, 0, is_end, elig_c)
    write_csv(TRADES_DIR / f"{symbol}_{tf_name}_full.csv", full_trades)
    write_csv(TRADES_DIR / f"{symbol}_{tf_name}_oos.csv", oos_trades)
    make_charts(symbol, tf_name, full_trades)

    # ---------- MC on OOS trades ----------
    seed = 20260701 + sum(ord(ch) for ch in f"{symbol}_{tf_name}")
    mc = mc_run([float(t["r"]) for t in oos_trades], seed)

    # ---------- walk-forward, refit factor + route on each train ----------
    wf_rows = []
    wf_folds = []
    for fi, (train_end, test_start, test_end) in enumerate(FOLDS):
        tr_end = bisect.bisect_right(dates, train_end)
        te_start = bisect.bisect_left(dates, test_start)
        te_end = bisect.bisect_right(dates, test_end)
        tr_days = max(1, (dt.date.fromisoformat(test_start) - dt.date.fromisoformat("2021-01-01")).days)
        te_days = max(1, (dt.date.fromisoformat(test_end) - dt.date.fromisoformat(test_start)).days + 1)
        fac_tr = R.fit_factor(daily, tr_end)
        tr_best = pick_best_config(streams_all, daily, fac_tr, R.HYPERGRID, 0, tr_end, tr_days)
        wm, _ = R.simulate_route(tr_best["route"], streams_all, tr_best["elig"], daily,
                                 te_start, te_end, te_days)
        wf_folds.append(dict(symbol=symbol, tf=tf_name, fold=fi + 1,
                             train_end=train_end, test_start=test_start, test_end=test_end,
                             train_valid=bool(tr_best["valid"]),
                             train_cfg=hp_literal(tr_best["hp"], tr_best["route"]),
                             train_net_pct=tr_best["is_m"]["net_pct"],
                             test_net_pct=wm["net_pct"], test_trades=wm["trades"],
                             test_pf=wm["profit_factor"], test_max_dd_pct=wm["max_dd_pct"],
                             test_prop_pass=wm["prop_pass"],
                             positive=bool(wm["net_pct"] > 0 and wm["trades"] > 0)))
        wf_rows.append(wm)
        log(f"{symbol} {tf_name}: WF fold {fi + 1} test {wm['net_pct']:.2f}%/{wm['trades']}tr")
    agg = 0.0
    for wm in wf_rows:
        agg = (1.0 + agg / 100.0) * (1.0 + wm["net_pct"] / 100.0) * 100.0 - 100.0
    wf_pos = sum(1 for wm in wf_rows if wm["net_pct"] > 0 and wm["trades"] > 0)
    wf_summary = dict(symbol=symbol, tf=tf_name, wf_folds=len(FOLDS),
                      wf_positive_folds=wf_pos, wf_aggregate_net_pct=round(agg, 6),
                      wf_aggregate_maxdd_pct=round(max([w["max_dd_pct"] for w in wf_rows] or [0.0]), 6),
                      wf_total_test_trades=sum(w["trades"] for w in wf_rows),
                      wf_refit_configs_per_fold=len(R.HYPERGRID),
                      wf_rule="anchored expanding train 2021-01-01..train_end, next 6m test; IS-only factor and route refit")

    # ---------- stability: one-at-a-time neighbours of best router HP ----------
    neigh = []
    seen = set()
    def add_hp(h):
        key = (h["vote_min"], h["factor_weight"], h["recent_look"], h["min_regime_trades"])
        if key not in seen:
            seen.add(key)
            neigh.append(h)
    for vm in (-0.2, 0.0, 0.2):
        if vm != hp["vote_min"]:
            add_hp(dict(hp, vote_min=vm))
    add_hp(dict(hp, factor_weight=0.0 if hp["factor_weight"] != 0.0 else 0.30))
    add_hp(dict(hp, recent_look=40 if int(hp["recent_look"]) == 20 else 20))
    add_hp(dict(hp, min_regime_trades=5 if int(hp["min_regime_trades"]) == 3 else 3))
    st_rows = []
    for nh in neigh:
        ne = {k: R.compute_elig(st, daily, factor_is, nh) for k, st in streams_all.items()}
        nr = R.fit_route(streams_all, daily, ne, 0, is_end, nh["min_regime_trades"])
        nim, _ = R.simulate_route(nr, streams_all, ne, daily, 0, is_end, IS_DAYS)
        nom, _ = R.simulate_route(nr, streams_all, ne, daily, is_end, nd, OOS_DAYS)
        st_rows.append(dict(symbol=symbol, tf=tf_name, vote_min=nh["vote_min"],
                            factor_weight=nh["factor_weight"], recent_look=int(nh["recent_look"]),
                            min_regime_trades=int(nh["min_regime_trades"]),
                            route="|".join(f"{R.REGIME_NAMES[i]}:{nr[i] or 'none'}" for i in range(4)),
                            is_net_pct=nim["net_pct"], is_trades=nim["trades"],
                            oos_net_pct=nom["net_pct"], oos_trades=nom["trades"],
                            is_positive=bool(nim["net_pct"] > 0 and nim["trades"] > 0),
                            oos_positive=bool(nom["net_pct"] > 0 and nom["trades"] > 0)))
    is_pos = 100.0 * sum(1 for r in st_rows if r["is_positive"]) / len(st_rows) if st_rows else 0.0
    oos_pos = 100.0 * sum(1 for r in st_rows if r["oos_positive"]) / len(st_rows) if st_rows else 0.0
    stable = bool(is_pos >= 60.0 and oos_pos >= 60.0 and c_oos["net_pct"] > 0)
    stab = dict(symbol=symbol, tf=tf_name, n_neighbors=len(neigh),
                neighbors_positive_is_pct=round(is_pos, 6),
                neighbors_positive_oos_pct=round(oos_pos, 6),
                neighbor_oos_net_min=min([r["oos_net_pct"] for r in st_rows]) if st_rows else "",
                neighbor_oos_net_median=float(np.median([r["oos_net_pct"] for r in st_rows])) if st_rows else "",
                neighbor_oos_net_max=max([r["oos_net_pct"] for r in st_rows]) if st_rows else "",
                stable=stable, stability_flag="stable" if stable else "unstable")

    # ---------- overfitting verdict ----------
    flags = []
    oos_prop = c_oos["prop_pass"]
    if not bestc["valid"]:
        verdict = "NO_VALID_CONFIG"
    elif c_is["net_pct"] > 0 and c_oos["net_pct"] > 0 and c_oos["trades"] >= 30 and oos_prop \
            and wf_pos >= 3 and stable and mc.get("mc_p12_breach", 1.0) <= 0.50:
        verdict = "ROBUST"
    elif c_oos["net_pct"] > 0 and c_oos["trades"] >= 30 and oos_prop and (wf_pos >= 2 or stable):
        verdict = "PROMISING"
    elif not oos_prop:
        verdict = "FAIL_PROP_OOS"
    elif c_oos["net_pct"] <= 0:
        verdict = "FAIL_OOS"
    else:
        verdict = "WEAK"
    if c_oos["trades"] < 30:
        flags.append("OOS_TRADES_LT_30")
    if not oos_prop:
        flags.append("OOS_PROP_FAIL")
    if c_is["net_pct"] > 0 and c_oos["net_pct"] > 0 and c_oos["net_pct"] < 0.5 * c_is["net_pct"]:
        flags.append("LOW_OOS_RETENTION")
    if mc.get("mc_p12_breach", 0.0) != "" and mc.get("mc_p12_breach", 0.0) > 0.50:
        flags.append("MC_P12_GT_50PCT")
    if not stable:
        flags.append("UNSTABLE_NEIGHBORS")
    if wf_pos < 2:
        flags.append("WF_LT_2_OF_4")
    if c_is["max_dd_pct"] > 12.0:
        flags.append("IS_DD_GT_12PCT")
    of_row = dict(symbol=symbol, tf=tf_name, valid=bool(bestc["valid"]), verdict=verdict,
                  is_net_pct=c_is["net_pct"], oos_net_pct=c_oos["net_pct"],
                  is_net_usd=c_is["net_usd"], oos_net_usd=c_oos["net_usd"],
                  is_trades=c_is["trades"], oos_trades=c_oos["trades"],
                  is_max_dd_pct=c_is["max_dd_pct"], oos_max_dd_pct=c_oos["max_dd_pct"],
                  is_profit_factor=c_is["profit_factor"], oos_profit_factor=c_oos["profit_factor"],
                  is_win_rate=c_is["win_rate"], oos_win_rate=c_oos["win_rate"],
                  is_avg_daily_usd=c_is["avg_daily_usd"], oos_avg_daily_usd=c_oos["avg_daily_usd"],
                  retention_pct=(c_oos["net_pct"] / c_is["net_pct"] * 100.0) if c_is["net_pct"] > 0 else "",
                  wf_positive_folds=wf_pos, wf_aggregate_net_pct=round(agg, 6),
                  mc_p12_breach=mc.get("mc_p12_breach", ""), mc_p8_pass=mc.get("mc_p8_pass", ""),
                  mc_p10_pass=mc.get("mc_p10_pass", ""), mc_p_daily5_breach=mc.get("mc_p_daily5_breach", ""),
                  stability_pct=round(oos_pos, 6), stable=stable,
                  flags=";".join(flags) if flags else "none",
                  best_cfg=hp_literal(hp, route_c),
                  best_route="|".join(f"{R.REGIME_NAMES[i]}:{route_c[i] or 'none'}" for i in range(4)))
    state = dict(symbol=symbol, tf=tf_name, tf_min=tf_min, n_days=nd, is_end=is_end,
                 stage_a=a_rows, stage_b=[b_row], stage_b_routing=b_routes,
                 stage_c=[c_row], stage_c_routing=c_routes,
                 wf=[wf_summary], wf_folds=wf_folds, mc=[dict(symbol=symbol, tf=tf_name, **mc)],
                 stability=[stab], stability_neighbors=st_rows, overfitting=[of_row],
                 n_trades_full=len(full_trades), n_trades_oos=len(oos_trades))
    state_path.write_text(json.dumps(state, default=str), encoding="utf-8")
    log(f"{symbol} {tf_name}: done in {time.time() - t0:.1f}s valid={bestc['valid']} "
        f"IS {c_is['net_pct']:.1f}%/{c_is['trades']}tr OOS {c_oos['net_pct']:.1f}%/{c_oos['trades']}tr "
        f"verdict={verdict}")


def worker_symbol(args):
    symbol, tf_names, force = args
    try:
        gen_symbol_cache(symbol, tf_names, force)
        sym = ORB.BY_SYMBOL[symbol]
        prep = ORB.prepare_symbol(sym)
        for tf_name in tf_names:
            process_cell(symbol, tf_name, ORB.TF_MIN[tf_name], prep)
        return symbol, "ok"
    except Exception as e:
        return symbol, f"ERROR {e}\n{traceback.format_exc()}"


def assemble() -> None:
    states = []
    for p in sorted(STATE_DIR.glob("*.json")):
        states.append(json.loads(p.read_text(encoding="utf-8")))
    if not states:
        log("no states to assemble")
        return
    lists = {k: [] for k in ("stage_a", "stage_b", "stage_b_routing", "stage_c", "stage_c_routing",
                            "wf", "wf_folds", "mc", "stability", "stability_neighbors", "overfitting")}
    for st in states:
        for k in lists:
            if k in st:
                lists[k].extend(st[k])
    write_csv(OUT_DIR / "stage_a_modules.csv", lists["stage_a"])
    write_csv(OUT_DIR / "stage_b_router.csv", lists["stage_b"])
    write_csv(OUT_DIR / "stage_b_routing.csv", lists["stage_b_routing"])
    write_csv(OUT_DIR / "stage_c_router.csv", lists["stage_c"])
    write_csv(OUT_DIR / "stage_c_routing.csv", lists["stage_c_routing"])
    write_csv(OUT_DIR / "validation_walkforward.csv", lists["wf"])
    write_csv(OUT_DIR / "walkforward_folds.csv", lists["wf_folds"])
    write_csv(OUT_DIR / "validation_mc.csv", lists["mc"])
    write_csv(OUT_DIR / "validation_stability.csv", lists["stability"])
    write_csv(OUT_DIR / "stability_neighbors.csv", lists["stability_neighbors"])
    write_csv(OUT_DIR / "overfitting_assessment.csv", lists["overfitting"])
    # compact key CSV for the report
    key_rows = []
    for r in lists["overfitting"]:
        key_rows.append({k: r.get(k) for k in (
            "symbol", "tf", "valid", "verdict", "is_net_pct", "is_trades", "is_profit_factor",
            "is_win_rate", "is_max_dd_pct", "is_avg_daily_usd", "oos_net_pct", "oos_trades",
            "oos_profit_factor", "oos_win_rate", "oos_max_dd_pct", "oos_avg_daily_usd",
            "wf_positive_folds", "mc_p12_breach", "mc_p8_pass", "mc_p10_pass", "stability_pct",
            "stable", "flags", "best_route")})
    write_csv(OUT_DIR / "stage_c_key.csv", key_rows)
    manifest = dict(cells=len(states), symbols=sorted(set(s["symbol"] for s in states)),
                    timeframes=sorted(set(s["tf"] for s in states)),
                    modules=MM.MODULES, search_configs=len(R.HYPERGRID),
                    module_presets=len({k for s in states for k in (s["stage_c"][0].get("route", "").split("|") if s.get("stage_c") else [])}),
                    note="sandbox module set; no third-party framework installed",
                    elapsed_seconds=round(time.time() - RUN_START, 1))
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    log(f"assembled {len(states)} cells into {OUT_DIR}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--symbols", default="")
    ap.add_argument("--tfs", default="1m,3m,5m,15m")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--assemble-only", action="store_true")
    ap.add_argument("--no-gen", action="store_true")
    args = ap.parse_args()
    if args.assemble_only:
        assemble()
        return
    syms = [s for s in ORB.BY_SYMBOL if not args.symbols or s in args.symbols.split(",")]
    tfs = [t for t in args.tfs.split(",") if t in ORB.TF_MIN]
    if args.no_gen:
        for p in sorted(STATE_DIR.glob("*.json")) if False else []:
            pass
    import multiprocessing as mp
    tasks = [(s, tfs, args.force) for s in syms]
    if args.workers <= 1 or len(tasks) == 1:
        for t in tasks:
            log("worker result: %s" % (worker_symbol(t),))
    else:
        with mp.Pool(min(args.workers, len(tasks))) as pool:
            for res in pool.imap_unordered(worker_symbol, tasks):
                log(f"worker finished {res[0]}: {res[1]}")
    assemble()


if __name__ == "__main__":
    main()
