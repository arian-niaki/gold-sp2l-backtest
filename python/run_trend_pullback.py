"""Run the 11-symbol x 4-timeframe Topstep50K R3 trend-pullback study."""
from __future__ import annotations

import bisect
import csv
import datetime as dt
import json
import math
import os
import sys
import time
import traceback
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import orb_11sym_engine as ORB
import trend_pullback_engine as T

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

OUT_DIR = T.OUT_DIR
STATE_DIR = OUT_DIR / "_state"
TRADES_DIR = OUT_DIR / "trades"
CHART_DIR = OUT_DIR / "charts"
for d in (OUT_DIR, STATE_DIR, TRADES_DIR, CHART_DIR):
    d.mkdir(parents=True, exist_ok=True)

RUN_START = time.time()
STAGE_C_N = 4000
WF_REFIT_N = 800
MC_RESAMPLES = 1000
FOLDS = [
    ("2022-06-30", "2022-07-01", "2022-12-31"),
    ("2022-12-31", "2023-01-01", "2023-06-30"),
    ("2023-06-30", "2023-07-01", "2023-12-31"),
    ("2023-12-31", "2024-01-01", "2024-06-30"),
]
US_SYMS = {"NDXUSD", "DJIUSD", "SPXUSD"}


def log(msg: str) -> None:
    print(f"[{time.time() - RUN_START:7.1f}s] {msg}", flush=True)


def met(m: Dict[str, float]) -> Dict[str, object]:
    d = {}
    for k in T.METRIC_COLS:
        v = m.get(k, 0.0)
        if k in ("trades", "wins", "losses", "breach_days", "max_loss_streak"):
            d[k] = int(round(float(v)))
        else:
            d[k] = round(float(v), 6)
    d["prop_pass"] = bool(m.get("prop_pass", False))
    return d


def prefixed(prefix: str, m: Dict[str, float]) -> Dict[str, object]:
    d = {}
    for k in T.METRIC_COLS:
        v = m.get(k, 0.0)
        if k in ("trades", "wins", "losses", "breach_days", "max_loss_streak"):
            d[f"{prefix}_{k}"] = int(round(float(v)))
        else:
            d[f"{prefix}_{k}"] = round(float(v), 6)
    d[f"{prefix}_prop_pass"] = bool(m.get("prop_pass", False))
    return d


def seed_for(si: int, ti: int, clock: str) -> int:
    return 100000 + si * 1000 + ti * 50 + (0 if clock == "et" else 25)


def pick_best(rows: List[Dict[str, float]], cfgs: Sequence[np.ndarray]):
    valid_idx = [i for i, r in enumerate(rows) if T.valid_is(r)]
    if valid_idx:
        bi = max(valid_idx, key=lambda i: T.score_prop(rows[i]))
        return bi, True
    with_trades = [i for i, r in enumerate(rows) if r["trades"] >= 30]
    pool = with_trades if with_trades else list(range(len(rows)))
    bi = max(pool, key=lambda i: (rows[i]["net_pct"], -rows[i]["max_dd_pct"]))
    return bi, bool(T.valid_is(rows[bi]))


def save_trades(path: Path, trades: Sequence[Dict[str, object]]) -> None:
    if not trades:
        path.write_text("", encoding="utf-8")
        return
    keys = list(trades[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(trades)


def make_charts(symbol: str, tf_name: str, clock: str, trades: List[Dict[str, object]]) -> None:
    tag = f"{symbol}_{tf_name}_{clock}"
    eq_path = CHART_DIR / f"{tag}_equity.png"
    dd_path = CHART_DIR / f"{tag}_drawdown.png"
    fig, ax = plt.subplots(figsize=(8.2, 3.0), dpi=100)
    if not trades:
        ax.text(0.5, 0.5, "No trades", ha="center", va="center", transform=ax.transAxes)
        ax.set_title(f"{symbol} {tf_name} {clock} equity (no trades)")
    else:
        dates = [dt.date.fromisoformat(str(t["date"])) for t in trades]
        eq = [T.INITIAL_EQUITY] + [float(t["equity_after"]) for t in trades]
        dts = [dates[0]] + dates
        ax.plot(dts, eq, color="#1f4e79", lw=1.3)
        ax.axhline(T.INITIAL_EQUITY, color="grey", lw=0.7, ls="--")
        split = dt.date(2024, 7, 1)
        if dts[0] <= split <= dts[-1]:
            ax.axvline(split, color="#c00000", lw=0.9, ls=":")
        ax.set_title(f"{symbol} {tf_name} {clock} best IS config - full-period equity")
        ax.set_ylabel("Equity (USD)")
        ax.grid(alpha=0.25)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(eq_path)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.2, 3.0), dpi=100)
    if not trades:
        ax.text(0.5, 0.5, "No trades", ha="center", va="center", transform=ax.transAxes)
        ax.set_title(f"{symbol} {tf_name} {clock} drawdown (no trades)")
    else:
        dates = [dt.date.fromisoformat(str(t["date"])) for t in trades]
        eq = np.array([T.INITIAL_EQUITY] + [float(t["equity_after"]) for t in trades])
        peak = np.maximum.accumulate(eq)
        dd = (peak - eq) / np.where(peak > 0, peak, 1.0) * 100.0
        dts = [dates[0]] + dates
        ax.fill_between(dts, -dd, 0, color="#c00000", alpha=0.35)
        ax.plot(dts, -dd, color="#c00000", lw=1.0)
        ax.set_title(f"{symbol} {tf_name} {clock} best IS config - full-period drawdown")
        ax.set_ylabel("Drawdown (%)")
        ax.grid(alpha=0.25)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(dd_path)
    plt.close(fig)


def mc_run(trades: List[Dict[str, object]], seed: int) -> Dict[str, object]:
    pnls = np.array([float(t["pnl"]) for t in trades], dtype=np.float64)
    n = len(pnls)
    if n == 0:
        return dict(mc_resamples=MC_RESAMPLES, mc_p12_breach="", mc_p8_pass="", mc_p10_pass="",
                    mc_p_daily5_breach="", mc_median_net_pct="", mc_median_maxdd_pct="", mc_trades=0)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(MC_RESAMPLES, n))
    p12 = p8 = p10 = pdl = 0
    nets = np.empty(MC_RESAMPLES)
    dds = np.empty(MC_RESAMPLES)
    for k in range(MC_RESAMPLES):
        eq = T.INITIAL_EQUITY
        peak = eq
        mdd = 0.0
        breach_daily = 0
        for j in idx[k]:
            p = pnls[j]
            eq_before = eq
            eq += p
            if eq > peak:
                peak = eq
            if peak > 0:
                dd = (peak - eq) / peak
                if dd > mdd:
                    mdd = dd
            if p < 0 and eq_before > 0 and (-p / eq_before * 100.0) >= 5.0:
                breach_daily = 1
            if eq <= 0:
                eq = 0.0
                break
        net = (eq / T.INITIAL_EQUITY - 1.0) * 100.0
        nets[k] = net
        dds[k] = mdd * 100.0
        if mdd >= 0.12:
            p12 += 1
        if net >= 8.0:
            p8 += 1
        if net >= 10.0:
            p10 += 1
        if breach_daily:
            pdl += 1
    return dict(mc_resamples=MC_RESAMPLES, mc_p12_breach=round(p12 / MC_RESAMPLES, 6),
                mc_p8_pass=round(p8 / MC_RESAMPLES, 6), mc_p10_pass=round(p10 / MC_RESAMPLES, 6),
                mc_p_daily5_breach=round(pdl / MC_RESAMPLES, 6),
                mc_median_net_pct=round(float(np.median(nets)), 6),
                mc_median_maxdd_pct=round(float(np.median(dds)), 6), mc_trades=n)


def process_cell(sym: Dict[str, object], si: int, tf_name: str, tf_min: int, ti: int,
                 clock: str, prep: Dict[str, object]) -> Dict[str, object]:
    bars = T.build_cell(prep, tf_min, clock)
    dates = bars["dates"]
    n_days = int(bars["n_days"])
    is_end = int(bars["is_end"])
    sym_name = str(sym["symbol"])
    base = {}
    # ---- Stage A baseline ----
    m_is, _ = T.simulate_one(bars, T.BASELINE_CFG, 0, is_end, T.IS_DAYS)
    m_oos, _ = T.simulate_one(bars, T.BASELINE_CFG, is_end, n_days, T.OOS_DAYS)
    m_full, _ = T.simulate_one(bars, T.BASELINE_CFG, 0, n_days, T.FULL_DAYS)
    base.update(prefixed("is", m_is))
    base.update(prefixed("oos", m_oos))
    base.update(prefixed("full", m_full))
    base["positive_both"] = bool(m_is["net_pct"] > 0 and m_oos["net_pct"] > 0)
    base.update(dict(symbol=sym_name, tf=tf_name, clock=clock, n_days=n_days,
                     n_bars=len(bars["close"]), short_days=int(bars["short_day"].sum())))

    # ---- Stage B filters ----
    f_rows = []
    f_cfgs = [T.make_filter_cfg(T.BASELINE_CFG, fn) for fn in T.FILTER_NAMES]
    for fn, cfg in zip(T.FILTER_NAMES, f_cfgs):
        mi, _ = T.simulate_one(bars, cfg, 0, is_end, T.IS_DAYS)
        mo, _ = T.simulate_one(bars, cfg, is_end, n_days, T.OOS_DAYS)
        mf, _ = T.simulate_one(bars, cfg, 0, n_days, T.FULL_DAYS)
        row = dict(symbol=sym_name, tf=tf_name, clock=clock, filter=fn)
        row.update(prefixed("is", mi)); row.update(prefixed("oos", mo)); row.update(prefixed("full", mf))
        f_rows.append(row)

    # ---- Stage C optimization (IS only, 1% risk) ----
    seed = seed_for(si, ti, clock)
    cfgs = T.random_cfgs(STAGE_C_N, seed, include_baseline=True)
    rows, _ = T.best_grid(bars, cfgs, 0, is_end, T.IS_DAYS)
    bi, best_valid = pick_best(rows, cfgs)
    best_cfg = cfgs[bi]
    is_m = rows[bi]
    oos_m, oos_trades = T.simulate_one(bars, best_cfg, is_end, n_days, T.OOS_DAYS)
    full_m, full_trades = T.simulate_one(bars, best_cfg, 0, n_days, T.FULL_DAYS)
    dec = T.decode_cfg(best_cfg)
    c_row = dict(symbol=sym_name, tf=tf_name, clock=clock, valid=best_valid,
                 valid_configs=int(sum(T.valid_is(r) for r in rows)), grid_size=len(cfgs),
                 search_method="deterministic random search + baseline", cfg=T.cfg_literal(best_cfg))
    c_row.update(dec)
    c_row.update(prefixed("is", is_m)); c_row.update(prefixed("oos", oos_m)); c_row.update(prefixed("full", full_m))
    save_trades(TRADES_DIR / f"{sym_name}_{tf_name}_{clock}_full.csv", full_trades)
    save_trades(TRADES_DIR / f"{sym_name}_{tf_name}_{clock}_oos.csv", oos_trades)
    make_charts(sym_name, tf_name, clock, full_trades)

    # ---- Validation: walk-forward refit ----
    wf_rows = []
    fold_returns = []
    for fi, (train_end, test_start, test_end) in enumerate(FOLDS):
        tr_d1 = bisect.bisect_right(dates, train_end)
        te_d0 = bisect.bisect_left(dates, test_start)
        te_d1 = bisect.bisect_right(dates, test_end)
        if tr_d1 < 2 or te_d1 <= te_d0:
            wf_rows.append(dict(symbol=sym_name, tf=tf_name, clock=clock, fold=fi + 1,
                                train_end=train_end, test_start=test_start, test_end=test_end,
                                train_valid=False, selected_cfg="", test_net_pct=0.0,
                                test_trades=0, positive=False))
            fold_returns.append(0.0)
            continue
        train_days = max(1, (dt.date.fromisoformat(train_end) - dt.date(2021, 1, 1)).days + 1)
        test_days = max(1, (dt.date.fromisoformat(test_end) - dt.date.fromisoformat(test_start)).days + 1)
        f_cfgs = T.random_cfgs(WF_REFIT_N, seed * 10 + fi + 1, include_baseline=True)
        f_rows_metrics, _ = T.best_grid(bars, f_cfgs, 0, tr_d1, train_days)
        fbi, fvalid = pick_best(f_rows_metrics, f_cfgs)
        test_m, _ = T.simulate_one(bars, f_cfgs[fbi], te_d0, te_d1, test_days)
        wf_rows.append(dict(symbol=sym_name, tf=tf_name, clock=clock, fold=fi + 1,
                            train_end=train_end, test_start=test_start, test_end=test_end,
                            train_valid=fvalid, selected_cfg=T.cfg_literal(f_cfgs[fbi]),
                            test_net_pct=round(test_m["net_pct"], 6),
                            test_trades=int(test_m["trades"]),
                            test_max_dd_pct=round(test_m["max_dd_pct"], 6),
                            positive=bool(test_m["net_pct"] > 0)))
        fold_returns.append(test_m["net_pct"] / 100.0)
    agg = 1.0
    for r in fold_returns:
        agg *= (1.0 + r)
    wf_agg_pct = (agg - 1.0) * 100.0
    wf_pos = sum(1 for r in wf_rows if r["positive"])
    wf_agg_dd = max([float(r.get("test_max_dd_pct", 0.0)) for r in wf_rows] or [0.0])
    wf_total_tr = sum(int(r["test_trades"]) for r in wf_rows)
    wf_summary = dict(symbol=sym_name, tf=tf_name, clock=clock, wf_folds=len(FOLDS),
                      wf_positive_folds=wf_pos, wf_aggregate_net_pct=round(wf_agg_pct, 6),
                      wf_aggregate_maxdd_pct=round(wf_agg_dd, 6),
                      wf_total_test_trades=int(wf_total_tr),
                      wf_refit_configs_per_fold=WF_REFIT_N,
                      wf_rule="anchored expanding train 2021-01-01..train_end, next 6m test; IS only; random refit 800 configs/fold")

    # ---- Monte Carlo ----
    mc = mc_run(oos_trades, seed + 777)

    # ---- Stability ----
    neigh = T.make_neighbor_cfgs(best_cfg)
    if neigh:
        n_cfgs = [c for c, _ in neigh]
        n_is_rows, _ = T.best_grid(bars, n_cfgs, 0, is_end, T.IS_DAYS)
        n_oos_rows, _ = T.best_grid(bars, n_cfgs, is_end, n_days, T.OOS_DAYS)
        n_is_pos = sum(1 for r in n_is_rows if r["net_pct"] > 0) / len(n_cfgs) * 100.0
        n_oos_pos = sum(1 for r in n_oos_rows if r["net_pct"] > 0) / len(n_cfgs) * 100.0
        n_med = float(np.median([r["net_pct"] for r in n_oos_rows]))
        n_min = float(min(r["net_pct"] for r in n_oos_rows))
        n_max = float(max(r["net_pct"] for r in n_oos_rows))
        stable = bool(n_is_pos >= 60.0 and n_oos_pos >= 60.0 and oos_m["net_pct"] > 0)
    else:
        n_is_pos = n_oos_pos = n_med = n_min = n_max = 0.0
        stable = False
    stab = dict(symbol=sym_name, tf=tf_name, clock=clock, n_neighbors=len(neigh),
                neighbors_positive_is_pct=round(n_is_pos, 6),
                neighbors_positive_oos_pct=round(n_oos_pos, 6),
                neighbor_oos_net_min=round(n_min, 6), neighbor_oos_net_median=round(n_med, 6),
                neighbor_oos_net_max=round(n_max, 6), stability_flag="stable" if stable else "unstable")

    # ---- Overfitting and verdict ----
    oos_prop_ok = bool(oos_m["net_pct"] > 0 and oos_m["max_dd_pct"] < 12.0 and
                       oos_m["max_daily_loss_pct"] < 5.0 and oos_m["breach_days"] == 0)
    oos_tr_ok = oos_m["trades"] >= 30
    if best_valid and is_m["net_pct"] > 0 and oos_prop_ok and oos_tr_ok and wf_pos >= 3 and stable and mc["mc_p12_breach"] != "" and float(mc["mc_p12_breach"]) <= 0.50:
        verdict = "ROBUST"
    elif oos_prop_ok and oos_tr_ok and (wf_pos >= 2 or stable):
        verdict = "PROMISING"
    elif not oos_prop_ok:
        verdict = "FAIL_PROP_OOS"
    elif oos_m["net_pct"] <= 0:
        verdict = "FAIL_OOS"
    else:
        verdict = "WEAK"
    retention = (oos_m["net_pct"] / is_m["net_pct"] * 100.0) if is_m["net_pct"] > 0 else float("nan")
    flags = []
    if not best_valid:
        flags.append("NO_VALID_IS_CFG")
    if not oos_prop_ok:
        flags.append("OOS_PROP_FAIL")
    if not oos_tr_ok:
        flags.append("OOS_TRADES_LT_30")
    if is_m["net_pct"] > 0 and (not math.isfinite(retention) or retention < 30.0):
        flags.append("LOW_OOS_RETENTION")
    if mc["mc_p12_breach"] != "" and float(mc["mc_p12_breach"]) > 0.50:
        flags.append("MC_P12_GT_50PCT")
    if wf_pos < 2:
        flags.append("WF_LT_2_OF_4")
    if not stable:
        flags.append("UNSTABLE_NEIGHBORS")
    over = dict(symbol=sym_name, tf=tf_name, clock=clock, valid=best_valid, verdict=verdict,
                is_net_pct=round(is_m["net_pct"], 6), oos_net_pct=round(oos_m["net_pct"], 6),
                is_net_usd=round(is_m["net_usd"], 6), oos_net_usd=round(oos_m["net_usd"], 6),
                is_trades=int(is_m["trades"]), oos_trades=int(oos_m["trades"]),
                is_max_dd_pct=round(is_m["max_dd_pct"], 6), oos_max_dd_pct=round(oos_m["max_dd_pct"], 6),
                is_profit_factor=round(is_m["profit_factor"], 6), oos_profit_factor=round(oos_m["profit_factor"], 6),
                is_win_rate=round(is_m["win_rate"], 6), oos_win_rate=round(oos_m["win_rate"], 6),
                retention_pct=("" if not math.isfinite(retention) else round(retention, 6)),
                wf_positive_folds=wf_pos, wf_aggregate_net_pct=round(wf_agg_pct, 6),
                mc_p12_breach=mc["mc_p12_breach"], mc_p8_pass=mc["mc_p8_pass"],
                mc_p10_pass=mc["mc_p10_pass"], mc_p_daily5_breach=mc["mc_p_daily5_breach"],
                stability_pct=round(n_oos_pos, 6), stable=stable, flags=";".join(flags))

    state = dict(symbol=sym_name, tf=tf_name, tf_min=tf_min, clock=clock,
                 baseline=base, filters=f_rows, stage_c=c_row, wf_summary=wf_summary,
                 wf_folds=wf_rows, mc=dict(symbol=sym_name, tf=tf_name, clock=clock, **mc),
                 stability=stab, overfit=over)
    return state


def main() -> None:
    force = os.environ.get("TP_FORCE", "0") == "1"
    only = os.environ.get("TP_ONLY", "")
    symbols = T.SYMBOLS
    if only:
        wanted = set(only.split(","))
        symbols = [s for s in T.SYMBOLS if s["symbol"] in wanted]
    clock_plan = []
    for si, sym in enumerate(T.SYMBOLS):
        for ti, (tf_name, tf_min) in enumerate(T.TIMEFRAMES):
            clock_plan.append((sym, si, tf_name, tf_min, ti, "et"))
            if sym["symbol"] not in US_SYMS:
                clock_plan.append((sym, si, tf_name, tf_min, ti, "own"))
    preps: Dict[str, Dict[str, object]] = {}
    for sym, si, tf_name, tf_min, ti, clock in clock_plan:
        sym_name = str(sym["symbol"])
        if only and sym_name not in only.split(","):
            continue
        state_path = STATE_DIR / f"{sym_name}_{tf_name}_{clock}.json"
        if state_path.exists() and not force:
            log(f"skip {sym_name} {tf_name} {clock} (state exists)")
            continue
        try:
            if sym_name not in preps:
                log(f"prepare {sym_name}")
                preps[sym_name] = ORB.prepare_symbol(sym)
            log(f"start {sym_name} {tf_name} {clock}")
            state = process_cell(sym, si, tf_name, tf_min, ti, clock, preps[sym_name])
            with open(state_path, "w", encoding="utf-8") as fh:
                json.dump(state, fh)
            sc = state["stage_c"]; ov = state["overfit"]
            log(f"done {sym_name} {tf_name} {clock} valid={sc['valid']} IS={sc['is_net_pct']:.1f}% OOS={sc['oos_net_pct']:.1f}% verdict={ov['verdict']}")
        except Exception:
            log(f"ERROR {sym_name} {tf_name} {clock}\n{traceback.format_exc()}")
            raise


if __name__ == "__main__":
    main()
