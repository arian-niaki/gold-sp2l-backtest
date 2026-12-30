"""Instagram reels VWAP mean-reversion study (hengyanquant, reels of
2026-12-21 and 2026-12-25).  Buffy's precise version of the posted rules.

Two reels, both on Euro FX (6E) futures 1-minute charts, VWAP anchored in
Chicago time (CT, DST aware), standard-deviation bands, mean reversion from
the bands back toward VWAP.

REEL 1 (DhNWnsHu33N): raw baseline VWAP anchored on London, TP = VWAP.
Caption then moves TP to "Lower Band 1", anchors VWAP at 03:00 CT, uses band
multiplier k = 0.75, distance d in [19, 23) ticks, drops trades 05:00-06:00 CT
(trade only after 06:00 CT) and adds an RSI(7) <= 25 exhaustion filter.
The caption gives NO exact entry trigger, so three triggers are coded and
labelled as Buffy's versions:
  * reclaim   : previous bar closes beyond the band, current bar closes back
                inside the band -> entry at the close of the current bar.
  * close_out : one bar closes beyond the band -> entry at that close.
  * touch     : bar low (long) / high (short) touches the band -> entry at
                that bar's close.
Mirror for shorts.

REEL 2 (DhXnOW7Mz2C): long + short combo, VWAP anchored 03:00 CT, band1
k = 0.75.
  * Long from 07:00 CT: false breakdown below lower band1 closing back
    inside, distance from VWAP > 40 ticks, min RSI(17) over the pullback
    >= 10 (last 10 bars), signal bar RSI(17) <= 85, daily RSI(2) < 30.
  * Short from 06:00 CT: false breakout above upper band1 closing back down,
    19 <= d < 23 ticks, signal bar RSI(7) <= 25, rolling mean IBS(15) <= 0.5.
  * Exits: VWAP and band limit targets (VWAP then the opposite band1,
    50/50; mirror of the caption's "VWAP and Lower Band 1" for shorts),
    flat by 16:00 CT, protective stops 150 ticks (long), 95 ticks (short),
    hard max 1 trade per day.
  * Band stops (`opp_band1`, `opp_band2`): the stop band is on the entry
    side (long: lower band1 / lower band2; short: upper band1 / upper
    band2).  A literal long stop at upper band1 lies above the entry and
    cannot stop a long.

Data and conventions (identical to the earlier repo studies):
  * Dukascopy 1-minute bid OHLC, 2021-01-01..2025-12-30, 11 symbols.
  * 6E futures are NOT available here: the EURUSD series is spot EURUSD.
  * Dukascopy bid OHLC has no volume, so the VWAP is the cumulative
    equal-weight typical price (H+L+C)/3 since the anchor, and the band
    standard deviation is the population SD of those same typical prices
    since the anchor.  Only elapsed bars since the anchor are used.
  * Costs: full spread per round trip, 4.20 USD/lot round trip commission on
    FX and metals, swap 0.015% per night; R clipped to +/-8; leverage cap
    100x (10x crypto).
  * CT clock: America/Chicago, DST aware; day boundary 00:00 CT for VWAP
    reset, daily RSI(2) and the 1-trade-per-day cap; flat at 16:00 CT.
  * IS 2021-01-01..2024-06-30, holdout 2024-07-01..2025-12-30.
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo

import numpy as np
from numba import njit

THIS = Path(__file__).resolve()
ROOT = THIS.parents[2]
if str(ROOT / "python") not in sys.path:
    sys.path.insert(0, str(ROOT / "python"))

import orb_11sym_engine as ORB                       # noqa: E402
from sweep_bos_fvg_fib import engine as BE            # noqa: E402
from six_indicator_strategies import run_study as SIX  # noqa: E402
from ict2024_ny_model import engine as ICT            # noqa: E402

CT = ZoneInfo("America/Chicago")
CT_OFF_CACHE: Dict[int, int] = {}

INITIAL_EQUITY = ICT.INITIAL_EQUITY
RISK_MAIN = ICT.RISK_MAIN
RISK_10 = ICT.RISK_10
SPLIT_DATE = ORB.SPLIT_DATE
IS_DAYS = ORB.IS_DAYS
OOS_DAYS = ORB.OOS_DAYS
FULL_DAYS = ORB.FULL_DAYS
FAST_PROFIT_CAP = ICT.FAST_PROFIT_CAP

# Tick size convention (price units).  EURUSD uses the real 6E tick 0.00005
# (40 ticks = 20 pips).  The other ten symbols are CFD/index/crypto series
# with no 6E-like contract, so a tick convention is defined here and stated
# in the report; the ATR-scaled distance variant covers the unit question.
TICK = {
    "NDXUSD": 0.25, "DJIUSD": 1.0, "SPXUSD": 0.25, "DAXEUR": 1.0,
    "EURUSD": 0.00005, "XAUUSD": 0.10, "XAGUSD": 0.005, "BRNUSD": 0.01,
    "ETHUSD": 0.10, "LTCUSD": 0.10, "DSHUSD": 0.001,
}
TICK_NOTE = {
    "NDXUSD": "0.25 (NQ-style)", "DJIUSD": "1.0 (YM-style)", "SPXUSD": "0.25 (ES-style)",
    "DAXEUR": "1.0 index point", "EURUSD": "0.00005 (6E tick)", "XAUUSD": "0.10 (GC-style)",
    "XAGUSD": "0.005 (SI-style)", "BRNUSD": "0.01 (ICE-style)", "ETHUSD": "0.10",
    "LTCUSD": "0.10 (data quote step)", "DSHUSD": "0.001 (data quote step)",
}

# Anchors: minute of the CT day
ANCHORS = {"ct_0200": 120, "ct_0300": 180}
ANCHOR_NAMES = list(ANCHORS.keys())
K_VALUES = [0.5, 0.75, 1.0, 1.5, 2.0]
ENTRIES = ["reclaim", "close_out", "touch"]
DIST_MODES = {"off": 0, "t19_23": 1, "gt40": 2, "atr_half": 3}
TOD_MODES = {"off": 0, "drop_0500_0600": 1, "after_0600": 2, "after_0700": 3}
TPS = ["tp_vwap", "tp_same_side", "tp_opp_band", "two_targets"]
STOPS = ["sl_40", "sl_95", "sl_150", "opp_band1", "opp_band2", "time_30",
         "time_60", "caption_150_95"]
STOP_MODES = {n: i for i, n in enumerate(STOPS)}
SIDES = ["both", "long", "short"]
FILTERS = ["caption", "off", "no_rsi7", "no_rsi17", "no_ibs", "no_drsi2"]
CAPS = ["unlimited", "one_per_day"]
END_MIN = 960          # 16:00 CT flat
CT_DAY_START_0800 = 480

REASON = {1: "STOP", 2: "TARGET", 3: "STOP_AFTER_TARGET", 4: "TIME_EXIT"}


def _epoch_day(s: str) -> int:
    return ICT._epoch_day(s)


def _costs(symbol: str):
    return BE._costs(symbol, 1.0)


def evaluate_trades_cond(ctx, t, symbol: str, tf: int, seed: int, mc_paths: int = 1000) -> dict:
    """Same as ICT.evaluate_trades, but the 1000-path bootstrap is run only
    for rows that pass the IS validity bar and are OOS-positive with OOS
    trades (the only rows where the Monte Carlo flag can affect the gate)."""
    r = np.asarray(t["r"], dtype=np.float64)
    entry_ts = np.asarray(t["entry_ts"], dtype=np.int64)
    exit_ts = np.asarray(t["exit_ts"], dtype=np.int64)
    order = np.argsort(exit_ts, kind="mergesort")
    r, entry_ts, exit_ts = r[order], entry_ts[order], exit_ts[order]
    exit_date = t.get("exit_date", [])
    exit_day = np.array([ICT._epoch_day(d) for d in exit_date], dtype=np.int64)
    exit_day = exit_day[order] if len(exit_day) else np.zeros(0, np.int64)
    exit_month = np.array([int(d[:4]) * 12 + int(d[5:7]) for d in exit_date], dtype=np.int64)
    exit_month = exit_month[order] if len(exit_month) else np.zeros(0, np.int64)
    k_split = ICT._epoch_day(ICT.SPLIT_DATE)
    m_is = exit_day < k_split
    m_oos = exit_day >= k_split
    i1 = ICT.eval_period(r[m_is], entry_ts[m_is], exit_ts[m_is], exit_day[m_is], exit_month[m_is], RISK_10, IS_DAYS)
    o1 = ICT.eval_period(r[m_oos], entry_ts[m_oos], exit_ts[m_oos], exit_day[m_oos], exit_month[m_oos], RISK_10, OOS_DAYS)
    i05 = ICT.eval_period(r[m_is], entry_ts[m_is], exit_ts[m_is], exit_day[m_is], exit_month[m_is], RISK_MAIN, IS_DAYS)
    o05 = ICT.eval_period(r[m_oos], entry_ts[m_oos], exit_ts[m_oos], exit_day[m_oos], exit_month[m_oos], RISK_MAIN, OOS_DAYS)
    f1 = ICT.eval_period(r, entry_ts, exit_ts, exit_day, exit_month, RISK_10, FULL_DAYS)
    f05 = ICT.eval_period(r, entry_ts, exit_ts, exit_day, exit_month, RISK_MAIN, FULL_DAYS)
    fold_dates = [(f[1], f[2]) for f in SIX.FOLDS]
    wf_folds = []
    for (ts_, te_) in fold_dates:
        a = ICT._epoch_day(ts_)
        b = ICT._epoch_day(te_)
        m = (exit_day >= a) & (exit_day <= b)
        n_f = max(1, b - a + 1)
        ev = ICT.eval_period(r[m], entry_ts[m], exit_ts[m], exit_day[m], exit_month[m], RISK_10, n_f)
        wf_folds.append(dict(test_start=ts_, test_end=te_, test_net=ev["net_pct"],
                             test_trades=ev["trades"], test_pf=ev["pf"], test_dd=ev["dd"],
                             test_prop_pass=ev["prop_pass"]))
    wf_fixed = int(sum(1 for x in wf_folds if x["test_net"] > 0 and x["test_trades"] > 0))
    is_valid = bool(i1["trades"] >= 30 and i1["net_pct"] > 0 and i1["prop_pass"])
    is_score = (i1["net_pct"] - 3.0 * max(0.0, i1["dd"] - 8.0)
                - 3.0 * max(0.0, i1["worst_day"] - 4.0)) if is_valid else 0.0
    run_mc = is_valid and o1["trades"] > 0 and o1["net_pct"] > 0 and len(r) > 0
    if run_mc:
        seed_k = int(seed) & 0x7FFFFFFF
        nets, dds, p12, p8, p10, pdl = ICT.mc_kernel(r, mc_paths, seed_k)
        mc = dict(mc_paths=mc_paths, mc_p12_breach=p12 / mc_paths, mc_p8_pass=p8 / mc_paths,
                  mc_p10_pass=p10 / mc_paths, mc_p_daily5_breach=pdl / mc_paths,
                  mc_median_net_pct=float(np.median(nets)),
                  mc_median_maxdd_pct=float(np.median(dds)),
                  mc_p05_net_pct=float(np.percentile(nets, 5)),
                  mc_p95_net_pct=float(np.percentile(nets, 95)))
    else:
        mc = dict(mc_paths=mc_paths, mc_p12_breach="", mc_p8_pass="", mc_p10_pass="",
                  mc_p_daily5_breach="", mc_median_net_pct="", mc_median_maxdd_pct="",
                  mc_p05_net_pct="", mc_p95_net_pct="")
    return dict(mis=i1, moos=o1, mis05=i05, moos05=o05, mfull1=f1, mfull05=f05,
                mc=mc, wf_folds=wf_folds, wf_fixed=wf_fixed, is_valid=is_valid,
                is_score=float(is_score))


# ---------------------------------------------------------------------------
# Numba kernels
# ---------------------------------------------------------------------------

@njit(cache=True)
def rsi_wilder(c, period):
    n = len(c)
    out = np.full(n, np.nan, dtype=np.float64)
    if n < period + 1 or period < 1:
        return out
    g = 0.0
    l = 0.0
    for i in range(1, period + 1):
        d = c[i] - c[i - 1]
        if d > 0.0:
            g += d
        else:
            l -= d
    ag = g / period
    al = l / period
    if al == 0.0:
        out[period] = 100.0 if ag > 0.0 else 50.0
    else:
        out[period] = 100.0 - 100.0 / (1.0 + ag / al)
    for i in range(period + 1, n):
        d = c[i] - c[i - 1]
        gg = d if d > 0.0 else 0.0
        ll = -d if d < 0.0 else 0.0
        ag = (ag * (period - 1) + gg) / period
        al = (al * (period - 1) + ll) / period
        if al == 0.0:
            out[i] = 100.0 if ag > 0.0 else 50.0
        else:
            out[i] = 100.0 - 100.0 / (1.0 + ag / al)
    return out


@njit(cache=True)
def atr_wilder(h, l, c, n):
    out = np.full(len(c), np.nan, dtype=np.float64)
    if len(c) < n + 1:
        return out
    s = 0.0
    prev = c[0]
    for i in range(1, n + 1):
        a = h[i] - l[i]
        b = abs(h[i] - prev)
        d = abs(l[i] - prev)
        m = a
        if b > m:
            m = b
        if d > m:
            m = d
        s += m
        prev = c[i]
    out[n] = s / n
    for i in range(n + 1, len(c)):
        a = h[i] - l[i]
        b = abs(h[i] - c[i - 1])
        d = abs(l[i] - c[i - 1])
        m = a
        if b > m:
            m = b
        if d > m:
            m = d
        out[i] = (out[i - 1] * (n - 1) + m) / n
    return out


@njit(cache=True)
def _dist_ok(dt, mode, atr_px, tick):
    if mode == 0:
        return True
    if mode == 1:
        return dt >= 19.0 and dt < 23.0
    if mode == 2:
        return dt > 40.0
    if mode == 3:
        return dt * tick >= 0.5 * atr_px
    return True


@njit(cache=True)
def detect2(o, h, l, c, ts, cm, ct_id, vw, sd, atr, rsi7, rsi17, ibs15,
            drsi2, k, tick, start_l, start_s, end_min,
            entry_l, entry_s, dist_l, dist_s, tod_mode, rsi7_mode,
            rsi17_l, ibs_s, drsi2_l, cap_on, allow_l, allow_s, tf_ms, nd,
            cap_in, count_only):
    """One setup per signal bar: entry at that bar's close (bar end stamp).
    count_only=True counts signals (arrays are not filled) so the caller can
    allocate exactly."""
    n = len(c)
    cap = 1 if count_only else cap_in
    s_day = np.zeros(cap, dtype=np.int64)
    s_dir = np.zeros(cap, dtype=np.int8)
    s_ts = np.zeros(cap, dtype=np.int64)
    s_px = np.zeros(cap, dtype=np.float64)
    s_vw = np.zeros(cap, dtype=np.float64)
    s_sd = np.zeros(cap, dtype=np.float64)
    ns = 0
    cur = -1
    traded = 0
    for i in range(n):
        d = ct_id[i]
        if d != cur:
            cur = d
            traded = 0
        if cap_on and traded:
            continue
        vw_i = vw[i]
        sd_i = sd[i]
        if not (np.isfinite(vw_i) and np.isfinite(sd_i)) or sd_i <= 0.0:
            continue
        mi = cm[i]
        if mi >= end_min:
            continue
        if tod_mode == 1 and mi >= 300 and mi < 360:
            continue
        if tod_mode == 2 and mi < 360:
            continue
        if tod_mode == 3 and mi < 420:
            continue
        lo = vw_i - k * sd_i
        hi = vw_i + k * sd_i
        if allow_l and mi >= start_l:
            ok = False
            if entry_l == 0:
                if i > 0 and ct_id[i - 1] == d and cm[i - 1] >= start_l:
                    if np.isfinite(vw[i - 1]) and c[i - 1] < vw[i - 1] - k * sd[i - 1] and c[i] > lo:
                        ok = True
            elif entry_l == 1:
                ok = c[i] < lo
            else:
                ok = l[i] <= lo
            if ok:
                dtk = (vw_i - c[i]) / tick
                if not _dist_ok(dtk, dist_l, atr[i], tick):
                    ok = False
            if ok and rsi7_mode == 1:
                if not (np.isfinite(rsi7[i]) and rsi7[i] >= 75.0):
                    ok = False
            if ok and rsi17_l == 1:
                if i < 10 or not np.isfinite(rsi17[i]) or rsi17[i] > 85.0:
                    ok = False
                else:
                    mn = 1e9
                    for q in range(i - 10, i):
                        v = rsi17[q]
                        if not np.isfinite(v):
                            mn = -1e9
                            break
                        if v < mn:
                            mn = v
                    if mn < 10.0:
                        ok = False
            if ok and drsi2_l == 1:
                if not (np.isfinite(drsi2[d]) and drsi2[d] < 30.0):
                    ok = False
            if ok:
                if not count_only:
                    s_day[ns] = d
                    s_dir[ns] = 1
                    s_ts[ns] = ts[i] + tf_ms
                    s_px[ns] = c[i]
                    s_vw[ns] = vw_i
                    s_sd[ns] = sd_i
                ns += 1
                traded = 1
                if not count_only and ns >= cap:
                    break
        if cap_on and traded:
            continue
        if allow_s and mi >= start_s:
            ok = False
            if entry_s == 0:
                if i > 0 and ct_id[i - 1] == d and cm[i - 1] >= start_s:
                    if np.isfinite(vw[i - 1]) and c[i - 1] > vw[i - 1] + k * sd[i - 1] and c[i] < hi:
                        ok = True
            elif entry_s == 1:
                ok = c[i] > hi
            else:
                ok = h[i] >= hi
            if ok:
                dtk = (c[i] - vw_i) / tick
                if not _dist_ok(dtk, dist_s, atr[i], tick):
                    ok = False
            if ok and rsi7_mode == 1:
                if not (np.isfinite(rsi7[i]) and rsi7[i] <= 25.0):
                    ok = False
            if ok and ibs_s == 1:
                if not (np.isfinite(ibs15[i]) and ibs15[i] <= 0.5):
                    ok = False
            if ok:
                if not count_only:
                    s_day[ns] = d
                    s_dir[ns] = -1
                    s_ts[ns] = ts[i] + tf_ms
                    s_px[ns] = c[i]
                    s_vw[ns] = vw_i
                    s_sd[ns] = sd_i
                ns += 1
                traded = 1
                if not count_only and ns >= cap:
                    break
    return (s_day[:ns], s_dir[:ns], s_ts[:ns], s_px[:ns], s_vw[:ns],
            s_sd[:ns], ns)


@njit(cache=True)
def simulate(s_day, s_dir, s_ts, s_px, s_vw, s_sd, k, tick, tp_mode, stop_mode,
             deadline_ts, o1, h1, l1, c1, ts1, spread, comm, lev, swap,
             fast_unused):
    ns = len(s_day)
    n1 = len(c1)
    t_ent = np.zeros(max(8, ns), dtype=np.int64)
    t_exit = np.zeros(max(8, ns), dtype=np.int64)
    t_dir = np.zeros(max(8, ns), dtype=np.int8)
    t_r = np.zeros(max(8, ns), dtype=np.float64)
    t_epx = np.zeros(max(8, ns), dtype=np.float64)
    t_xpx = np.zeros(max(8, ns), dtype=np.float64)
    t_reason = np.zeros(max(8, ns), dtype=np.int8)
    nt = 0
    last_exit = np.int64(-1)
    jump = 0
    for s in range(ns):
        if s < jump:
            continue
        d = s_day[s]
        if s_ts[s] < last_exit:
            jump = np.searchsorted(s_ts, last_exit, side='left')
            continue            # one position at a time (no overlap)
        dirn = s_dir[s]
        entry = s_px[s]
        vw = s_vw[s]
        sdi = s_sd[s]
        b1d = vw - k * sdi
        b1u = vw + k * sdi
        b2d = vw - 2.0 * k * sdi
        b2u = vw + 2.0 * k * sdi
        t1 = np.nan
        t2 = np.nan
        if dirn == 1:
            if tp_mode == 0:
                if vw > entry:
                    t1 = vw
            elif tp_mode == 1:
                if b1d > entry:
                    t1 = b1d
            elif tp_mode == 2:
                if b1u > entry:
                    t1 = b1u
            else:
                a1 = vw if vw > entry else np.nan
                a2 = b1u if b1u > entry else np.nan
                if np.isfinite(a1) and np.isfinite(a2):
                    if a1 <= a2:
                        t1 = a1
                        t2 = a2
                    else:
                        t1 = a2
                        t2 = a1
                elif np.isfinite(a1):
                    t1 = a1
                elif np.isfinite(a2):
                    t1 = a2
        else:
            if tp_mode == 0:
                if vw < entry:
                    t1 = vw
            elif tp_mode == 1:
                if b1u < entry:
                    t1 = b1u
            elif tp_mode == 2:
                if b1d < entry:
                    t1 = b1d
            else:
                a1 = vw if vw < entry else np.nan
                a2 = b1d if b1d < entry else np.nan
                if np.isfinite(a1) and np.isfinite(a2):
                    if a1 >= a2:
                        t1 = a1
                        t2 = a2
                    else:
                        t1 = a2
                        t2 = a1
                elif np.isfinite(a1):
                    t1 = a1
                elif np.isfinite(a2):
                    t1 = a2
        if not np.isfinite(t1):
            continue
        # stop
        stop = np.nan
        runit = 0.0
        tstop_ms = np.int64(0)
        if stop_mode == 0:
            stop = entry - 40.0 * tick if dirn == 1 else entry + 40.0 * tick
        elif stop_mode == 1:
            stop = entry - 95.0 * tick if dirn == 1 else entry + 95.0 * tick
        elif stop_mode == 2:
            stop = entry - 150.0 * tick if dirn == 1 else entry + 150.0 * tick
        elif stop_mode == 3:
            # band1 on the entry side (long: lower band1, short: upper band1)
            stop = b1d if dirn == 1 else b1u
        elif stop_mode == 4:
            # band2 on the entry side (long: lower band2, short: upper band2)
            stop = b2d if dirn == 1 else b2u
        elif stop_mode == 5:
            runit = 95.0 * tick
            tstop_ms = np.int64(30) * np.int64(60000)
        elif stop_mode == 6:
            runit = 95.0 * tick
            tstop_ms = np.int64(60) * np.int64(60000)
        else:
            stop = entry - 150.0 * tick if dirn == 1 else entry + 95.0 * tick
        if np.isfinite(stop):
            if dirn == 1 and stop >= entry:
                continue
            if dirn == -1 and stop <= entry:
                continue
            runit = abs(entry - stop)
        if runit <= 0.0:
            continue
        two_leg = np.isfinite(t2)
        ent_ts = s_ts[s]
        dl = deadline_ts[d]
        if tstop_ms > 0 and ent_ts + tstop_ms < dl:
            dl = ent_ts + tstop_ms
        j0 = np.searchsorted(ts1, ent_ts, side='left')
        x1 = np.nan
        x2 = np.nan
        xb = -1
        reason = 0
        leg1_done = False
        m = j0
        last_m = j0 - 1
        while m < n1 and ts1[m] < dl:
            last_m = m
            op = o1[m]
            hi = h1[m]
            lo = l1[m]
            if dirn == 1:
                if not two_leg:
                    if op <= stop:
                        x1 = op; xb = m; reason = 1; break
                    if op >= t1:
                        x1 = op; xb = m; reason = 2; break
                    if lo <= stop:
                        x1 = stop; xb = m; reason = 1; break
                    if hi >= t1:
                        x1 = t1; xb = m; reason = 2; break
                else:
                    if op <= stop:
                        if not leg1_done:
                            x1 = op; x2 = op
                        else:
                            x2 = op
                        xb = m; reason = 1 if not leg1_done else 3; break
                    if leg1_done:
                        if op >= t2:
                            x2 = op; xb = m; reason = 2; break
                        if hi >= t2:
                            x2 = t2; xb = m; reason = 2; break
                        if lo <= stop:
                            x2 = stop; xb = m; reason = 3; break
                    else:
                        if op >= t2:
                            x1 = op; x2 = op; xb = m; reason = 2; break
                        if op >= t1:
                            x1 = op
                            leg1_done = True
                            if hi >= t2:
                                x2 = t2; xb = m; reason = 2; break
                            if lo <= stop:
                                x2 = stop; xb = m; reason = 3; break
                        else:
                            if lo <= stop:
                                x1 = stop; x2 = stop; xb = m; reason = 1; break
                            if hi >= t2:
                                x1 = t1; x2 = t2; xb = m; reason = 2; break
                            if hi >= t1:
                                x1 = t1
                                leg1_done = True
            else:
                if not two_leg:
                    if op >= stop:
                        x1 = op; xb = m; reason = 1; break
                    if op <= t1:
                        x1 = op; xb = m; reason = 2; break
                    if hi >= stop:
                        x1 = stop; xb = m; reason = 1; break
                    if lo <= t1:
                        x1 = t1; xb = m; reason = 2; break
                else:
                    if op >= stop:
                        if not leg1_done:
                            x1 = op; x2 = op
                        else:
                            x2 = op
                        xb = m; reason = 1 if not leg1_done else 3; break
                    if leg1_done:
                        if op <= t2:
                            x2 = op; xb = m; reason = 2; break
                        if lo <= t2:
                            x2 = t2; xb = m; reason = 2; break
                        if hi >= stop:
                            x2 = stop; xb = m; reason = 3; break
                    else:
                        if op <= t2:
                            x1 = op; x2 = op; xb = m; reason = 2; break
                        if op <= t1:
                            x1 = op
                            leg1_done = True
                            if lo <= t2:
                                x2 = t2; xb = m; reason = 2; break
                            if hi >= stop:
                                x2 = stop; xb = m; reason = 3; break
                        else:
                            if hi >= stop:
                                x1 = stop; x2 = stop; xb = m; reason = 1; break
                            if lo <= t2:
                                x1 = t1; x2 = t2; xb = m; reason = 2; break
                            if lo <= t1:
                                x1 = t1
                                leg1_done = True
            m += 1
        if xb < 0:
            # time exit (or no bar before deadline)
            if last_m >= j0:
                px = c1[last_m]
                xb = last_m
            else:
                px = entry
                xb = max(0, min(j0, n1 - 1))
            reason = 4
            if two_leg and leg1_done:
                x2 = px
            else:
                x1 = px
                x2 = px
        else:
            # two-leg stopped before leg1 done: x2 already set; two-leg leg1 done
            # and loop ended by break: x2 set in every branch
            if two_leg and not leg1_done:
                x2 = x1
        if two_leg:
            gross = 0.5 * dirn * (x1 - entry) + 0.5 * dirn * (x2 - entry)
            xpx = 0.5 * (x1 + x2)
        else:
            gross = dirn * (x1 - entry)
            xpx = x1
        exit_ts = ts1[xb]
        nights = (exit_ts // 86400000) - (ent_ts // 86400000)
        if nights < 0:
            nights = 0
        cost = spread + comm + swap * nights * entry
        r = (gross - cost) / runit
        units = 1.0 / runit
        capu = lev * 10000.0 / entry
        if units > capu and capu > 0.0:
            r *= capu / units
        if r > 8.0:
            r = 8.0
        elif r < -8.0:
            r = -8.0
        last_exit = exit_ts
        t_ent[nt] = ent_ts
        t_exit[nt] = exit_ts
        t_dir[nt] = dirn
        t_r[nt] = r
        t_epx[nt] = entry
        t_xpx[nt] = xpx
        t_reason[nt] = reason
        nt += 1
    return (t_ent[:nt], t_exit[:nt], t_dir[:nt], t_r[:nt], t_epx[:nt],
            t_xpx[:nt], t_reason[:nt])


# ---------------------------------------------------------------------------
# Data preparation
# ---------------------------------------------------------------------------

def _ct_offset_min(hb: np.ndarray) -> np.ndarray:
    uniq, inv = np.unique(hb, return_inverse=True)
    offs = np.empty(len(uniq), dtype=np.int64)
    for i, h in enumerate(uniq):
        k = int(h)
        v = CT_OFF_CACHE.get(k)
        if v is None:
            d = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc) + dt.timedelta(hours=k)
            v = int(d.astimezone(CT).utcoffset().total_seconds() // 60)
            CT_OFF_CACHE[k] = v
        offs[i] = v
    return offs[inv]


def _ct_clock(ts: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """CT minute-of-day and CT day key for each bar timestamp (ms)."""
    hb = ts // 3600000
    off = _ct_offset_min(hb)
    ct_abs = ts // 60000 + off
    return (ct_abs % 1440).astype(np.int64), (ct_abs // 1440).astype(np.int64)


def _resample(raw: Dict[str, np.ndarray], tf_min: int) -> Dict[str, np.ndarray]:
    if tf_min == 1:
        return dict(ts=raw["ts"], open=raw["open"], high=raw["high"],
                    low=raw["low"], close=raw["close"])
    tf_ms = tf_min * 60000
    ts = raw["ts"]
    b = ts // tf_ms
    uniq, start = np.unique(b, return_index=True)
    ends = np.append(start[1:], len(ts)) - 1
    return dict(ts=np.ascontiguousarray(uniq * tf_ms, dtype=np.int64),
                open=np.ascontiguousarray(raw["open"][start]),
                high=np.ascontiguousarray(np.maximum.reduceat(raw["high"], start)),
                low=np.ascontiguousarray(np.minimum.reduceat(raw["low"], start)),
                close=np.ascontiguousarray(raw["close"][ends]))


def _build_cell(ctx: Dict[str, object], tf_min: int) -> Dict[str, object]:
    raw = ctx["raw"]
    bars = _resample(raw, tf_min)
    ts = bars["ts"]
    o, h, l, c = bars["open"], bars["high"], bars["low"], bars["close"]
    cm, dkey = _ct_clock(ts)
    ct_keys = ctx["ct_keys"]
    cid = np.searchsorted(ct_keys, dkey, side="left").astype(np.int64)
    atr = atr_wilder(h, l, c, 14)
    rsi7 = rsi_wilder(c, 7)
    rsi17 = rsi_wilder(c, 17)
    ibs = np.where(h > l, (c - l) / np.maximum(h - l, 1e-12), 0.5)
    cs = np.concatenate((np.zeros(1), np.cumsum(ibs)))
    ibs15 = np.full(len(c), np.nan)
    if len(c) >= 15:
        ibs15[14:] = (cs[15:] - cs[:-15]) / 15.0
    vwaps = {}
    for name, amin in ANCHORS.items():
        vwaps[name] = _vwap_anchor(cid, cm, h, l, c, len(ct_keys), amin)
    return dict(tf=tf_min, ts=ts, open=o, high=h, low=l, close=c, cm=cm,
                ct_id=cid, atr=atr, rsi7=rsi7, rsi17=rsi17, ibs15=ibs15,
                vwaps=vwaps)


def _vwap_anchor(cid, cm, h, l, c, nd, anchor_min, min_bars=5):
    n = len(c)
    vw = np.full(n, np.nan, dtype=np.float64)
    sd = np.full(n, np.nan, dtype=np.float64)
    tp = (h + l + c) / 3.0
    counts = np.bincount(cid, minlength=nd)
    starts = np.zeros(nd, dtype=np.int64)
    if nd > 1:
        starts[1:] = np.cumsum(counts)[:-1]
    for d in range(nd):
        a0 = int(starts[d])
        a1 = a0 + int(counts[d])
        if a1 - a0 < 2:
            continue
        rel = int(np.searchsorted(cm[a0:a1], anchor_min, side="left"))
        a = a0 + rel
        if a >= a1:
            continue
        x = tp[a:a1]
        m = len(x)
        s1 = np.cumsum(x)
        s2 = np.cumsum(x * x)
        cnt = np.arange(1, m + 1, dtype=np.float64)
        v = s1 / cnt
        var = np.maximum(s2 / cnt - v * v, 0.0)
        ok = cnt >= min_bars
        vv = np.where(ok, v, np.nan)
        ss = np.where(ok, np.sqrt(var), np.nan)
        vw[a:a1] = vv
        sd[a:a1] = ss
    return vw, sd


def build_ctx(symbol: str, tfs: Sequence[int] = (1, 5, 15)) -> Dict[str, object]:
    spec = ORB.BY_SYMBOL[symbol]
    path = ORB.DATA_DIR / f"{spec['file']}-m1-bid-2021-01-01-2025-12-31.csv"
    raw = ORB.load_raw_1m(path)
    cm1, dkey1 = _ct_clock(raw["ts"])
    ct_keys = np.unique(dkey1)
    nd_ct = len(ct_keys)
    cid1 = np.searchsorted(ct_keys, dkey1, side="left").astype(np.int64)
    # CT-day ranges on the 1m clock
    counts = np.bincount(cid1, minlength=nd_ct)
    d_start = np.zeros(nd_ct, dtype=np.int64)
    if nd_ct > 1:
        d_start[1:] = np.cumsum(counts)[:-1]
    d_end = d_start + counts
    # 16:00 CT deadline per CT day (epoch ms): open of the first 1m bar at or
    # after 16:00 CT, else end of the last bar of the day
    ts1 = raw["ts"]
    deadline = np.zeros(nd_ct, dtype=np.int64)
    for d in range(nd_ct):
        a0 = int(d_start[d])
        a1 = a0 + int(counts[d])
        if a1 <= a0:
            deadline[d] = ts1[min(a0, len(ts1) - 1)] if len(ts1) else 0
            continue
        rel = int(np.searchsorted(cm1[a0:a1], END_MIN, side="left"))
        if a0 + rel < a1:
            deadline[d] = int(ts1[a0 + rel])
        else:
            deadline[d] = int(ts1[a1 - 1]) + 60000
    # CT daily closes -> daily RSI(2); use previous completed day (no lookahead)
    d_close = np.array([float(raw["close"][int(d_end[d]) - 1]) if counts[d] > 0 else np.nan
                        for d in range(nd_ct)], dtype=np.float64)
    drsi = np.full(nd_ct, np.nan, dtype=np.float64)
    valid = np.isfinite(d_close)
    if valid.sum() > 8:
        idx = np.flatnonzero(valid)
        r2 = rsi_wilder(np.ascontiguousarray(d_close[idx]), 2)
        last = np.nan
        for j, d in enumerate(idx):
            drsi[d] = last
            last = r2[j]
    spread, comm, lot, lev, swap = _costs(symbol)
    ctx = dict(symbol=symbol, spec=spec, raw=raw, ct_keys=ct_keys,
               ct_dates=[(dt.date(1970, 1, 1) + dt.timedelta(days=int(k))).isoformat()
                         for k in ct_keys],
               nd_ct=nd_ct, d_start=d_start, d_end=d_end,
               deadline=deadline, drsi2=drsi, tick=TICK[symbol],
               spread=spread, comm=comm, lev=lev, swap=swap, cells={})
    for tf in tfs:
        ctx["cells"][int(tf)] = _build_cell(ctx, int(tf))
    # UTC day list for trade exit dates
    ctx["utc_base_day"] = _epoch_day("1970-01-01")
    return ctx


# ---------------------------------------------------------------------------
# Config runner
# ---------------------------------------------------------------------------

def _cell_arrays(cell):
    return (np.ascontiguousarray(cell["open"]), np.ascontiguousarray(cell["high"]),
            np.ascontiguousarray(cell["low"]), np.ascontiguousarray(cell["close"]),
            np.ascontiguousarray(cell["ts"]), np.ascontiguousarray(cell["cm"]),
            np.ascontiguousarray(cell["ct_id"]), np.ascontiguousarray(cell["atr"]),
            np.ascontiguousarray(cell["rsi7"]), np.ascontiguousarray(cell["rsi17"]),
            np.ascontiguousarray(cell["ibs15"]))


def detect(ctx, tf, anchor, k, entry_l, entry_s, dist_l, dist_s, tod_mode,
           rsi7_mode, rsi17_l, ibs_s, drsi2_l, cap_on, allow_l, allow_s,
           start_l=None, start_s=None):
    cell = ctx["cells"][int(tf)]
    o, h, l, c, ts, cm, cid, atr, rsi7, rsi17, ibs15 = _cell_arrays(cell)
    vw, sd = cell["vwaps"][anchor]
    amin = ANCHORS[anchor]
    if start_l is None:
        start_l = amin
    if start_s is None:
        start_s = amin
    args = (o, h, l, c, ts, cm, cid, np.ascontiguousarray(vw),
            np.ascontiguousarray(sd), atr, rsi7, rsi17, ibs15,
            np.ascontiguousarray(ctx["drsi2"]), np.float64(k),
            np.float64(ctx["tick"]), np.int64(start_l), np.int64(start_s),
            np.int64(END_MIN), np.int64(entry_l), np.int64(entry_s),
            np.int64(dist_l), np.int64(dist_s), np.int64(tod_mode),
            np.int64(rsi7_mode), np.int64(rsi17_l), np.int64(ibs_s),
            np.int64(drsi2_l), np.int64(cap_on), np.int64(allow_l),
            np.int64(allow_s), np.int64(int(tf) * 60000), np.int64(ctx["nd_ct"]))
    cnt = int(detect2(*args, np.int64(1), np.int64(1))[-1])
    if cnt == 0:
        z64 = np.zeros(0, dtype=np.int64)
        zf = np.zeros(0, dtype=np.float64)
        return (z64, np.zeros(0, dtype=np.int8), z64, zf, zf, zf, 0)
    return detect2(*args, np.int64(cnt), np.int64(0))


def simulate_trades(ctx, setups, k, tp_mode, stop_mode):
    sd_, sdir, sts, spx, svw, ssd, ns = setups
    raw = ctx["raw"]
    res = simulate(np.ascontiguousarray(sd_), np.ascontiguousarray(sdir),
                   np.ascontiguousarray(sts), np.ascontiguousarray(spx),
                   np.ascontiguousarray(svw), np.ascontiguousarray(ssd),
                   np.float64(k), np.float64(ctx["tick"]), np.int64(tp_mode),
                   np.int64(stop_mode), np.ascontiguousarray(ctx["deadline"]),
                   np.ascontiguousarray(raw["open"]), np.ascontiguousarray(raw["high"]),
                   np.ascontiguousarray(raw["low"]), np.ascontiguousarray(raw["close"]),
                   np.ascontiguousarray(raw["ts"]),
                   np.float64(ctx["spread"]), np.float64(ctx["comm"]),
                   np.float64(ctx["lev"]), np.float64(ctx["swap"]),
                   np.float64(FAST_PROFIT_CAP))
    ent, ext, dr, rr, epx, xpx, rsn = res
    ed = (ext // 86400000)
    exit_dates = [(dt.date(1970, 1, 1) + dt.timedelta(days=int(j))).isoformat() for j in ed]
    return dict(r=rr, entry_ts=ent, exit_ts=ext, exit_date=exit_dates,
                dir=dr, entry_px=epx, exit_px=xpx, reason=rsn, n_setups=int(ns))


def eval_config(ctx, tf, cfg, setups=None):
    """cfg is a dict describing one grid row.  Returns (row, trades)."""
    if setups is None:
        setups = detect(ctx, tf, cfg["anchor"], cfg["k"], cfg["entry_l"],
                        cfg["entry_s"], cfg["dist_l"], cfg["dist_s"],
                        cfg["tod_mode"], cfg["rsi7_mode"], cfg["rsi17_l"],
                        cfg["ibs_s"], cfg["drsi2_l"], cfg["cap_on"],
                        cfg["allow_l"], cfg["allow_s"],
                        cfg.get("start_l"), cfg.get("start_s"))
    tr = simulate_trades(ctx, setups, cfg["k"], cfg["tp_mode"], cfg["stop_mode"])
    import hashlib
    key = "|".join(str(cfg.get(x, "")) for x in
                   ("reel", "anchor", "k", "entry", "dist", "tp", "stop", "tod",
                    "rsi7", "rsi17", "ibs", "drsi2", "cap", "side", "filters"))
    seed = 20261230 + (int(hashlib.md5(key.encode()).hexdigest()[:8], 16) % 1000000)
    ev = evaluate_trades_cond(ctx, tr, ctx["symbol"], tf, seed)
    row = dict(symbol=ctx["symbol"], tf=int(tf))
    for x in ("reel", "anchor", "k", "entry", "dist", "tp", "stop", "tod",
              "rsi7", "rsi17", "ibs", "drsi2", "cap", "side", "filters"):
        if x in cfg:
            row[x] = cfg[x]
    row["n_setups"] = int(len(setups[0]))
    row.update(ICT._metric_block(ev["mis"], "is_1_"))
    row.update(ICT._metric_block(ev["moos"], "oos_1_"))
    row.update(ICT._metric_block(ev["mfull1"], "full_1_"))
    row.update(ICT._metric_block(ev["mis05"], "is_005_"))
    row.update(ICT._metric_block(ev["moos05"], "oos_005_"))
    row.update(ICT._metric_block(ev["mfull05"], "full_005_"))
    row["is_valid"] = bool(ev["is_valid"])
    row["is_score"] = float(ev["is_score"])
    row["wf_fixed"] = int(ev["wf_fixed"])
    for fi, fd in enumerate(ev["wf_folds"]):
        row[f"wf_f{fi + 1}_net"] = fd["test_net"]
        row[f"wf_f{fi + 1}_trades"] = fd["test_trades"]
        row[f"wf_f{fi + 1}_prop"] = fd["test_prop_pass"]
    mc = ev["mc"]
    for kk in ("mc_p12_breach", "mc_p8_pass", "mc_p10_pass", "mc_p_daily5_breach",
               "mc_median_net_pct", "mc_median_maxdd_pct", "mc_p05_net_pct",
               "mc_p95_net_pct"):
        row[kk] = mc[kk]
    return row, tr
