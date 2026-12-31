"""Shared pieces for the five Instagram reels study (December 2026 batch).

Reuses the repo data / costs / split / gates / gates and evaluation code:
  * ict2024_ny_model.engine : build_ctx (1m Dukascopy bid data, ET clock,
    killzones, asian / prev-day / prev-NY levels), eval_period, metrics,
    mc_kernel, gate_label, overfit_flags, _metric_block
  * ig_reels_vwap.engine.evaluate_trades_cond : IS/OOS/WF/MC evaluation
  * orb_11sym_engine : data dir, symbols, split dates

Everything numeric that a reel does not define is Buffy's version and is
listed in the report and in each reel's module docstring.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import numpy as np
from numba import njit

THIS = Path(__file__).resolve()
ROOT = THIS.parents[2]
if str(ROOT / "python") not in sys.path:
    sys.path.insert(0, str(ROOT / "python"))

import orb_11sym_engine as ORB                        # noqa: E402
from ict2024_ny_model import engine as ICT             # noqa: E402
from ig_reels_vwap import engine as VW                 # noqa: E402

SYMBOLS = [s["symbol"] for s in ORB.SYMBOLS]
REASON = {1: "STOP", 2: "TARGET", 3: "STOP_AFTER_TARGET", 4: "TIME_EXIT"}
METRIC_KEYS = ["trades", "net_pct", "pf", "wr", "dd", "worst_day", "prop_pass",
               "fast_pnl", "worst_month", "losing_months", "avg_daily_usd"]
FLAG_ABBR = {"SIGN_FLIP": "SF", "WF_LE_1_OF_4": "WF<=1", "MC_P12_GT_50": "MC>50",
             "OOS_TRADES_LT_30": "TR<30", "OOS_PROP_FAIL": "PROP", "OOS_DD_GE_12": "DD>=12"}
GATE_ABBR = {"FAIL_PROP_OOS": "FPO", "FAIL_PROP": "FP", "PROMISING": "PROM",
             "ROBUST": "ROB", "WEAK": "WEAK", "FAIL_IS": "FI"}
ROUND = {f"{p}{k}": (3 if k in ("pf", "is_score", "mc_p12_breach") else
                     2 if k not in ("trades", "prop_pass", "losing_months") else 0)
         for p in ("is_1_", "oos_1_", "full_1_", "is_005_", "oos_005_", "full_005_")
         for k in METRIC_KEYS}
ROUND.update({"nb_positive_pct": 1, "mc_p8_pass": 3, "mc_p10_pass": 3,
              "mc_p_daily5_breach": 3, "mc_p05_net_pct": 2, "mc_p95_net_pct": 2,
              "mc_median_net_pct": 2, "mc_median_maxdd_pct": 2})

GRID_TAIL = ([f"{p}{k}" for p in ("is_1_", "oos_1_", "full_1_", "is_005_", "oos_005_", "full_005_")
              for k in METRIC_KEYS]
             + ["is_valid", "is_score", "wf_fixed",
                "wf_f1_net", "wf_f1_trades", "wf_f1_prop", "wf_f2_net", "wf_f2_trades",
                "wf_f2_prop", "wf_f3_net", "wf_f3_trades", "wf_f3_prop",
                "wf_f4_net", "wf_f4_trades", "wf_f4_prop",
                "mc_p12_breach", "mc_p8_pass", "mc_p10_pass", "mc_p_daily5_breach",
                "mc_median_net_pct", "mc_median_maxdd_pct", "mc_p05_net_pct",
                "mc_p95_net_pct", "nb_positive_pct", "stable", "overfit_flags",
                "overfit_flag", "n_overfit_flags", "gate_label"])


# ---------------------------------------------------------------------------
# Numba kernel: generic trade simulator on 1m bars
# ---------------------------------------------------------------------------

@njit(cache=True)
def sim_generic(k_dir, k_ebar, k_lim, k_fill, k_stop, k_t1, k_t2, k_xbar, k_exp,
                O, H, L, C, ts, spread, comm, lev, swap, half):
    """Simulate candidate trades on 1m bars.

    k_dir   : +1 long / -1 short
    k_ebar  : 1m bar index at which the order starts (market: fill bar;
              limit: first bar searched for a fill)
    k_lim   : 1 = limit order at k_fill (cancel if k_stop is touched before
              the fill, or after k_exp bars), 0 = market at open of k_ebar
    k_stop  : stop price (long: below fill; short: above fill)
    k_t1    : first target price (NaN = none)
    k_t2    : second target price (only with half=1; NaN = none)
    k_xbar  : time-exit bar index (exit at its open), e.g. end of session
    k_exp   : limit expiry in 1m bars
    half    : 1 = take 50% at k_t1, move stop to breakeven, runner to k_t2
    Stop wins intra-bar ties; gaps fill at the bar open; the fill bar itself
    is checked conservatively (stop only).  Costs: spread + commission per
    round trip + swap per calendar night; R clipped to +/-8; leverage cap.
    """
    nc = len(k_dir)
    nb = len(C)
    cap = nc + 8
    t_ets = np.zeros(cap, dtype=np.int64)
    t_xts = np.zeros(cap, dtype=np.int64)
    t_dir = np.zeros(cap, dtype=np.int8)
    t_r = np.zeros(cap, dtype=np.float64)
    t_epx = np.zeros(cap, dtype=np.float64)
    t_xpx = np.zeros(cap, dtype=np.float64)
    t_rsn = np.zeros(cap, dtype=np.int8)
    t_ru = np.zeros(cap, dtype=np.float64)
    nt = 0
    for i in range(nc):
        d = k_dir[i]
        e = k_ebar[i]
        xb = k_xbar[i]
        if xb >= nb:
            xb = nb - 1
        if e < 0 or e >= xb or xb < 0:
            continue
        stp = k_stop[i]
        fill = np.nan
        j = -1
        if k_lim[i] == 1:
            mend = e + k_exp[i]
            if mend > xb:
                mend = xb
            for m in range(e, mend):
                if d == 1:
                    if L[m] <= stp:
                        break
                    if L[m] <= k_fill[i]:
                        fill = k_fill[i]
                        if O[m] < fill:
                            fill = O[m]
                        j = m
                        break
                else:
                    if H[m] >= stp:
                        break
                    if H[m] >= k_fill[i]:
                        fill = k_fill[i]
                        if O[m] > fill:
                            fill = O[m]
                        j = m
                        break
        elif k_lim[i] == 2:
            # stop order at k_fill[i] on bar e (gap fills at the bar open)
            if d == 1:
                if O[e] >= k_fill[i]:
                    fill = O[e]
                    j = e
                elif H[e] >= k_fill[i]:
                    fill = k_fill[i]
                    j = e
            else:
                if O[e] <= k_fill[i]:
                    fill = O[e]
                    j = e
                elif L[e] <= k_fill[i]:
                    fill = k_fill[i]
                    j = e
        else:
            fill = O[e]
            j = e
        if j < 0 or not np.isfinite(fill):
            continue
        Ru = d * (fill - stp)
        if Ru <= 0.0:
            continue
        t1 = k_t1[i]
        t2 = k_t2[i]
        cur_stop = stp
        leg1 = False
        x1 = np.nan
        x2 = np.nan
        reason = 0
        xj = -1
        # entry bar: conservative stop-only check
        if d == 1:
            if L[j] <= cur_stop:
                x1 = cur_stop
                xj = j
                reason = 1
        else:
            if H[j] >= cur_stop:
                x1 = cur_stop
                xj = j
                reason = 1
        if xj < 0:
            for m in range(j + 1, xb):
                op = O[m]
                hi = H[m]
                lo = L[m]
                if d == 1:
                    if op <= cur_stop:
                        x1 = op
                        xj = m
                        reason = 3 if leg1 else 1
                        break
                    if np.isfinite(t1) and np.isfinite(t2) and half == 1 and not leg1:
                        if op >= t1:
                            leg1 = True
                            cur_stop = fill
                            x1 = t1
                            if op >= t2:
                                x2 = op
                                xj = m
                                reason = 2
                                break
                            continue
                    elif np.isfinite(t1) and half == 0:
                        if op >= t1:
                            x1 = op
                            xj = m
                            reason = 2
                            break
                    if lo <= cur_stop:
                        x1 = cur_stop
                        xj = m
                        reason = 3 if leg1 else 1
                        break
                    if np.isfinite(t1):
                        if half == 1 and np.isfinite(t2) and not leg1:
                            if hi >= t1:
                                leg1 = True
                                cur_stop = fill
                                x1 = t1
                                if hi >= t2:
                                    x2 = t2
                                    xj = m
                                    reason = 2
                                    break
                                continue
                        elif half == 0 or (half == 1 and leg1):
                            if half == 1 and hi >= t2:
                                x2 = t2
                                xj = m
                                reason = 2
                                break
                            if half == 0 and hi >= t1:
                                x1 = t1
                                xj = m
                                reason = 2
                                break
                else:
                    if op >= cur_stop:
                        x1 = op
                        xj = m
                        reason = 3 if leg1 else 1
                        break
                    if np.isfinite(t1) and np.isfinite(t2) and half == 1 and not leg1:
                        if op <= t1:
                            leg1 = True
                            cur_stop = fill
                            x1 = t1
                            if op <= t2:
                                x2 = op
                                xj = m
                                reason = 2
                                break
                            continue
                    elif np.isfinite(t1) and half == 0:
                        if op <= t1:
                            x1 = op
                            xj = m
                            reason = 2
                            break
                    if hi >= cur_stop:
                        x1 = cur_stop
                        xj = m
                        reason = 3 if leg1 else 1
                        break
                    if np.isfinite(t1):
                        if half == 1 and np.isfinite(t2) and not leg1:
                            if lo <= t1:
                                leg1 = True
                                cur_stop = fill
                                x1 = t1
                                if lo <= t2:
                                    x2 = t2
                                    xj = m
                                    reason = 2
                                    break
                                continue
                        elif half == 0 or (half == 1 and leg1):
                            if half == 1 and lo <= t2:
                                x2 = t2
                                xj = m
                                reason = 2
                                break
                            if half == 0 and lo <= t1:
                                x1 = t1
                                xj = m
                                reason = 2
                                break
        if xj < 0:
            xj = xb
            xpx = O[xb]
            reason = 4
            if half == 1 and leg1:
                x2 = xpx
            else:
                x1 = xpx
                x2 = xpx
        else:
            if half == 1 and leg1:
                if not np.isfinite(x2):
                    x2 = x1
            else:
                x2 = x1
        if half == 1 and leg1:
            gross = 0.5 * d * (x1 - fill) + 0.5 * d * (x2 - fill)
            xpx = 0.5 * (x1 + x2)
        else:
            gross = d * (x1 - fill)
            xpx = x1
        ent_ts = ts[j]
        exit_ts = ts[xj]
        nights = (exit_ts // 86400000) - (ent_ts // 86400000)
        if nights < 0:
            nights = 0
        cost = spread + comm + swap * nights * fill
        r = (gross - cost) / Ru
        units = 1.0 / Ru
        capu = lev * 10000.0 / fill
        if units > capu and capu > 0.0:
            r *= capu / units
        if r > 8.0:
            r = 8.0
        elif r < -8.0:
            r = -8.0
        t_ets[nt] = ent_ts
        t_xts[nt] = exit_ts
        t_dir[nt] = d
        t_r[nt] = r
        t_epx[nt] = fill
        t_xpx[nt] = xpx
        t_rsn[nt] = reason
        t_ru[nt] = Ru
        nt += 1
    return (t_ets[:nt], t_xts[:nt], t_dir[:nt], t_r[:nt], t_epx[:nt], t_xpx[:nt],
            t_rsn[:nt], t_ru[:nt])


def run_sim(ctx, cand, half=0, spread_dbl=False):
    """cand: dict with dir, ebar, lim, fill, stop, t1, t2, xbar, exp arrays."""
    raw = ctx["raw"]
    z = np.zeros(0)
    if len(cand["dir"]) == 0:
        e64 = np.zeros(0, dtype=np.int64)
        return dict(r=z, entry_ts=e64, exit_ts=e64, exit_date=[], dir=np.zeros(0, np.int8),
                    entry_px=z, exit_px=z, reason=np.zeros(0, np.int8), r_unit=z, n_cand=0)
    sp = ctx["spread"] * (2.0 if spread_dbl else 1.0)
    res = sim_generic(
        np.ascontiguousarray(cand["dir"], dtype=np.int8),
        np.ascontiguousarray(cand["ebar"], dtype=np.int64),
        np.ascontiguousarray(cand["lim"], dtype=np.int8),
        np.ascontiguousarray(cand["fill"], dtype=np.float64),
        np.ascontiguousarray(cand["stop"], dtype=np.float64),
        np.ascontiguousarray(cand["t1"], dtype=np.float64),
        np.ascontiguousarray(cand["t2"], dtype=np.float64),
        np.ascontiguousarray(cand["xbar"], dtype=np.int64),
        np.ascontiguousarray(cand["exp"], dtype=np.int64),
        np.ascontiguousarray(raw["open"]), np.ascontiguousarray(raw["high"]),
        np.ascontiguousarray(raw["low"]), np.ascontiguousarray(raw["close"]),
        np.ascontiguousarray(raw["ts"]),
        np.float64(sp), np.float64(ctx["comm"]), np.float64(ctx["lev"]),
        np.float64(ctx["swap"]), np.int64(half))
    et, xt, dr, rr, epx, xpx, rsn, ru = res
    ed = xt // 86400000
    exit_dates = [(dt.date(1970, 1, 1) + dt.timedelta(days=int(j))).isoformat() for j in ed]
    return dict(r=rr, entry_ts=et, exit_ts=xt, exit_date=exit_dates, dir=dr,
                entry_px=epx, exit_px=xpx, reason=rsn, r_unit=ru, n_cand=int(len(cand["dir"])))


def empty_cand():
    z64 = np.zeros(0, dtype=np.int64)
    zf = np.zeros(0, dtype=np.float64)
    return dict(dir=np.zeros(0, dtype=np.int8), ebar=z64, lim=np.zeros(0, dtype=np.int8),
                fill=zf, stop=zf, t1=zf, t2=zf, xbar=z64, exp=z64)


# ---------------------------------------------------------------------------
# Context: ICT ctx + extra arrays used by the reels
# ---------------------------------------------------------------------------

def et_exit_idx(ctx, et_min: int) -> np.ndarray:
    """Per ET day: 1m bar index of the first bar with ET minute >= et_min."""
    n1 = len(ctx["raw"]["ts"])
    out = np.zeros(ctx["nd_et"], dtype=np.int64)
    et_abs = ctx["et_abs1"]
    keys = ctx["et_keys"]
    for d in range(ctx["nd_et"]):
        target = int(keys[d]) * 1440 + et_min
        b = int(np.searchsorted(et_abs, target, side="left"))
        if b >= n1 or (et_abs[b] // 1440) != keys[d]:
            b = b - 1
        out[d] = max(0, min(b, n1 - 1))
    return out


def build_ctx(symbol: str, tfs: Sequence[int] = (1, 5, 15), h1: bool = False) -> Dict[str, object]:
    ctx = ICT.build_ctx(symbol, tfs=list(tfs))
    raw = ctx["raw"]
    ts1 = raw["ts"]
    nd = ctx["nd_et"]
    inv = ctx["et_inv1"]
    cnt = np.bincount(inv, minlength=nd)
    ds = np.zeros(nd, dtype=np.int64)
    if nd > 1:
        ds[1:] = np.cumsum(cnt)[:-1]
    ctx["ds1"] = ds
    ctx["de1"] = ds + cnt
    # session VWAP per ET day (equal-weight typical price since 00:00 ET)
    tp = (raw["high"] + raw["low"] + raw["close"]) / 3.0
    cs = np.concatenate((np.zeros(1), np.cumsum(tp)))
    idx = np.arange(len(tp), dtype=np.int64)
    base = cs[ds][inv]
    vwap = (cs[1:][idx] - base) / (idx - ds[inv] + 1)
    ctx["vwap1"] = vwap
    # previous completed UTC daily candle per ET day
    days = ctx["days"]
    day_keys = ctx["day_keys"]
    first_bar = np.zeros(nd, dtype=np.int64)
    first_bar[1:] = np.searchsorted(inv, np.arange(1, nd), side="left")
    uic_first = ts1[first_bar] // 86400000
    du_prev = np.searchsorted(day_keys, uic_first, side="left") - 1
    pday_o = np.full(nd, np.nan)
    pday_c = np.full(nd, np.nan)
    mid5 = np.full(nd, np.nan)
    d_open = np.array([float(raw["open"][d["start"]]) for d in days])
    d_close = np.array([float(raw["close"][d["end"] - 1]) for d in days])
    d_hi = ctx["pday_hi"]  # not the same; recompute below
    d_hi = np.array([float(np.max(raw["high"][d["start"]:d["end"]])) for d in days])
    d_lo = np.array([float(np.min(raw["low"][d["start"]:d["end"]])) for d in days])
    for d in range(nd):
        j = int(du_prev[d])
        if j >= 1:
            pday_o[d] = d_open[j]
            pday_c[d] = d_close[j]
        if j >= 5:
            mid5[d] = 0.5 * (float(np.max(d_hi[j - 4:j + 1])) + float(np.min(d_lo[j - 4:j + 1])))
    ctx["pday_o"] = pday_o
    ctx["pday_c"] = pday_c
    ctx["mid5"] = mid5
    if h1:
        b60 = ORB.build_tf_bars(raw, days, 60)
        c60 = b60["close"]
        e50 = np.empty(len(c60), dtype=np.float64)
        a50 = 2.0 / 51.0
        if len(c60):
            e50[0] = c60[0]
            for i in range(1, len(c60)):
                e50[i] = a50 * c60[i] + (1.0 - a50) * e50[i - 1]
        ctx["h1"] = dict(ts=b60["ts"], open=b60["open"], high=b60["high"],
                         low=b60["low"], close=c60, ema50=e50)
    return ctx


def kz_features(ctx, kz_start: int) -> Dict[str, np.ndarray]:
    """Killzone open price / start ts / daily bias / H1-EMA50 bias per ET day."""
    raw = ctx["raw"]
    ts1 = raw["ts"]
    et_abs1 = ctx["et_abs1"]
    nd = ctx["nd_et"]
    keys = ctx["et_keys"]
    kz_open = np.full(nd, np.nan)
    kz_ts = np.zeros(nd, dtype=np.int64)
    bias_daily = np.zeros(nd, dtype=np.int8)
    bias_h1 = np.zeros(nd, dtype=np.int8)
    for d in range(nd):
        target = int(keys[d]) * 1440 + kz_start
        b = int(np.searchsorted(et_abs1, target, side="left"))
        if b >= len(ts1) or (et_abs1[b] // 1440) != keys[d]:
            continue
        kz_open[d] = float(raw["open"][b])
        kz_ts[d] = int(ts1[b])
        if np.isfinite(ctx["mid5"][d]) and np.isfinite(ctx["pday_o"][d]):
            po, pc = ctx["pday_o"][d], ctx["pday_c"][d]
            if pc > po and kz_open[d] < ctx["mid5"][d]:
                bias_daily[d] = 1
            elif pc < po and kz_open[d] > ctx["mid5"][d]:
                bias_daily[d] = -1
        h1 = ctx.get("h1")
        if h1 is not None:
            j = int(np.searchsorted(h1["ts"], kz_ts[d] - 3600000, side="right")) - 1
            if j >= 50:
                bias_h1[d] = 1 if h1["close"][j] > h1["ema50"][j] else -1
    return dict(kz_open=kz_open, kz_ts=kz_ts, bias_daily=bias_daily, bias_h1=bias_h1)


# ---------------------------------------------------------------------------
# Evaluation / rows / IO
# ---------------------------------------------------------------------------

def eval_row(ctx, cfg: dict, labels: Sequence[str], tr: dict, tf: int, seed_tag: str,
             extra: Optional[dict] = None) -> dict:
    key = seed_tag + "|" + "|".join(f"{x}={cfg[x]}" for x in labels)
    seed = 20270101 + (int(hashlib.md5(key.encode()).hexdigest()[:8], 16) % 1000000)
    ev = VW.evaluate_trades_cond(None, tr, ctx["symbol"], int(tf), seed)
    row = dict(symbol=ctx["symbol"], tf=int(tf))
    for x in labels:
        row[x] = cfg[x]
    row["n_cand"] = int(tr.get("n_cand", len(tr["r"])))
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
    if extra:
        row.update(extra)
    return row


def clean(r: dict) -> dict:
    out = {}
    for k, v in r.items():
        if k.startswith("_"):
            continue
        if isinstance(v, (np.bool_, bool)):
            out[k] = bool(v)
        elif isinstance(v, (np.integer,)):
            out[k] = int(v)
        elif isinstance(v, (np.floating, float)):
            out[k] = float(v)
        else:
            out[k] = v
    return out


def add_stability(rows: List[dict], dims: Sequence[str], space: Dict[str, Sequence]) -> None:
    by = {tuple(r[d] for d in dims): r for r in rows}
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
            v = round(v, 4) if np.isfinite(v) else ""
        out[k] = v
    return out


def write_csv(path: Path, rows: Sequence[dict], gz: bool = False) -> None:
    import csv
    import gzip
    import math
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


def trade_list(tr: dict, symbol: str, role: str, cfg: dict, labels: Sequence[str]) -> List[dict]:
    out = []
    for i in range(len(tr["r"])):
        ets = int(tr["entry_ts"][i])
        xts = int(tr["exit_ts"][i])
        row = dict(role=role, symbol=symbol)
        if "_" in str(role):
            row["reel"] = str(role).rsplit("_", 1)[-1]
        for x in labels:
            row[x] = cfg[x]
        row.update(entry_ts=ets, exit_ts=xts, entry_date=tr["exit_date"][i],
                   exit_date=tr["exit_date"][i], dir=int(tr["dir"][i]),
                   entry_px=round(float(tr["entry_px"][i]), 6),
                   exit_px=round(float(tr["exit_px"][i]), 6),
                   r=round(float(tr["r"][i]), 6),
                   r_unit=round(float(tr["r_unit"][i]), 6) if "r_unit" in tr else "",
                   reason=REASON.get(int(tr["reason"][i]), str(int(tr["reason"][i]))),
                   hold_sec=round((xts - ets) / 1000.0, 1))
        out.append(row)
    return out
