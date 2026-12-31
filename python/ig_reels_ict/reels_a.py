"""Reels 1, 2, 4, 5: detection kernels, config spaces and runners.

All numeric choices are Buffy's version (the reels give no numeric rules);
see the module docstrings of each section and the report section 2.
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path
from typing import Dict, List, Sequence
from zoneinfo import ZoneInfo

import numpy as np
from numba import njit

THIS = Path(__file__).resolve()
ROOT = THIS.parents[2]
if str(ROOT / "python") not in sys.path:
    sys.path.insert(0, str(ROOT / "python"))

from ig_reels_ict import common as C                        # noqa: E402
import orb_11sym_engine as ORB                              # noqa: E402

TEHRAN = ZoneInfo("Asia/Tehran")


# ===========================================================================
# REEL 1 -- instagram.com/reel/DgayyGDMtZ6 (@fxsami_trades, "ICT = time time
# time"): ICT time cycles, Enigma counts (3, 5, 8, 10, 13, 26 candles) and
# time symmetry.  No entry, stop or target in the reel.
#
# Buffy's version:
#   * cycle = N candles of tf minutes, N in {3,5,8,10,13,26}, tf in {1,5};
#     cycles tile the ET day from an anchor minute (00:00, 06:00, 08:30, 09:30)
#   * opening range (OR) of a cycle = high/low of the first tf minutes
#   * bias at the cycle start: last completed 1m close vs session VWAP since
#     00:00 ET ("vwap"), last completed H1 close vs H1 EMA50 ("h1"), or off
#     (both directions, first break wins; both in one bar = skip cycle)
#   * entry: touch = stop order at OR high/low, spread adjusted ("touch");
#     close = tf bar closes strictly beyond the OR level, entry next 1m open
#   * stop: opposite side of the OR ("ext"), or half the distance fill -> OR
#     opposite side ("half")
#   * target: 1R / 2R, or "prev_ext" = previous cycle's extreme in the
#     trade direction (fallback 2R when it is not beyond entry)
#   * flat at the cycle end (next cycle start; last bar of the day if the
#     cycle ends at the day boundary)
# ===========================================================================

R1_LABELS = ["cycle", "tf", "anchor", "bias", "brk", "stop", "target"]
R1_SPACE = dict(cycle=[3, 5, 8, 10, 13, 26], tf=[1, 5], anchor=["00:00", "09:30"],
                bias=["vwap", "h1", "off"], brk=["touch", "close"], stop=["ext", "half"],
                target=["1r", "2r", "prev_ext"])
ANCHORS = {"00:00": 0, "06:00": 360, "08:30": 510, "09:30": 570}


@njit(cache=True)
def r1_detect(O, H, L, Cc, ts, ny_min, ds, de, vwap, h1_ts, h1_c, h1_e,
              bias_kind, cycle_min, tf, anchor, brk, stop_mode, target_mode,
              spread, nd_et, cap):
    o_dir = np.zeros(cap, dtype=np.int8)
    o_ebar = np.zeros(cap, dtype=np.int64)
    o_lim = np.zeros(cap, dtype=np.int8)
    o_fill = np.zeros(cap, dtype=np.float64)
    o_stop = np.zeros(cap, dtype=np.float64)
    o_t1 = np.zeros(cap, dtype=np.float64)
    o_xbar = np.zeros(cap, dtype=np.int64)
    n = 0
    for d in range(nd_et):
        a = ds[d]
        b = de[d]
        if b - a < 10:
            continue
        prev_hi = np.nan
        prev_lo = np.nan
        traded = 0
        s = anchor
        while s + cycle_min <= 1440 and traded == 0:
            emin = s + cycle_min
            p0 = a
            while p0 < b and ny_min[p0] < s:
                p0 += 1
            if p0 >= b or ny_min[p0] >= s + tf:
                prev_hi = np.nan
                prev_lo = np.nan
                s = emin
                continue
            orh = -1e300
            orl = 1e300
            q = p0
            while q < b and ny_min[q] < s + tf:
                if H[q] > orh:
                    orh = H[q]
                if L[q] < orl:
                    orl = L[q]
                q += 1
            p1 = q
            pe = p1
            while pe < b and ny_min[pe] < emin:
                pe += 1
            xb = pe
            if xb >= b:
                xb = b - 1
            bd = 0
            if bias_kind == 1:
                if p0 > a:
                    if Cc[p0 - 1] > vwap[p0 - 1]:
                        bd = 1
                    else:
                        bd = -1
            elif bias_kind == 2:
                cts = ts[p0]
                j = np.searchsorted(h1_ts, cts - 3600000, side='right') - 1
                if j >= 50:
                    bd = 1 if h1_c[j] > h1_e[j] else -1
            else:
                bd = 2
            if pe > p1 and bd != 0 and p1 < xb and n < cap:
                hit = 0
                dirn = 0
                qb = -1
                lvl = np.nan
                if brk == 0:
                    for m in range(p1, pe):
                        lng = (bd >= 0) and (H[m] >= orh - spread)
                        sht = (bd <= 0) and (L[m] <= orl)
                        if lng and sht:
                            hit = 2
                            break
                        if lng:
                            hit = 1
                            dirn = 1
                            qb = m
                            lvl = orh - spread
                            break
                        if sht:
                            hit = 1
                            dirn = -1
                            qb = m
                            lvl = orl
                            break
                else:
                    for m in range(p1, pe):
                        dm = ny_min[m] + 1 - s
                        if dm > 0 and dm % tf == 0:
                            if bd >= 0 and Cc[m] > orh:
                                hit = 1
                                dirn = 1
                                qb = m
                                break
                            if bd <= 0 and Cc[m] < orl:
                                hit = 1
                                dirn = -1
                                qb = m
                                break
                e = -1
                fill = np.nan
                lim = 0
                if hit == 1:
                    if brk == 0:
                        e = qb
                        fill = lvl
                        lim = 2
                    elif qb + 1 < pe and qb + 1 < xb:
                        e = qb + 1
                        fill = O[e]
                        lim = 0
                if e >= 0 and e < xb:
                    if dirn == 1:
                        if stop_mode == 0:
                            stp = orl
                        else:
                            stp = fill - 0.5 * (fill - orl)
                    else:
                        if stop_mode == 0:
                            stp = orh
                        else:
                            stp = fill + 0.5 * (orh - fill)
                    ok = True
                    if dirn == 1 and stp >= fill:
                        ok = False
                    if dirn == -1 and stp <= fill:
                        ok = False
                    if ok:
                        Ru = dirn * (fill - stp)
                        if target_mode == 0:
                            t1 = fill + dirn * Ru
                        elif target_mode == 1:
                            t1 = fill + dirn * 2.0 * Ru
                        elif target_mode == 2:
                            t1 = fill + dirn * 3.0 * Ru
                        else:
                            if dirn == 1:
                                t1 = prev_hi
                                if not np.isfinite(t1) or t1 <= fill + 0.2 * Ru:
                                    t1 = fill + 2.0 * Ru
                            else:
                                t1 = prev_lo
                                if not np.isfinite(t1) or t1 >= fill - 0.2 * Ru:
                                    t1 = fill - 2.0 * Ru
                        o_dir[n] = dirn
                        o_ebar[n] = e
                        o_lim[n] = lim
                        o_fill[n] = fill
                        o_stop[n] = stp
                        o_t1[n] = t1
                        o_xbar[n] = xb
                        n += 1
                        traded = 1
            if pe > p0:
                hh = -1e300
                ll = 1e300
                for m in range(p0, pe):
                    if H[m] > hh:
                        hh = H[m]
                    if L[m] < ll:
                        ll = L[m]
                prev_hi = hh
                prev_lo = ll
            else:
                prev_hi = np.nan
                prev_lo = np.nan
            s = emin
            if xb >= b - 1 and pe >= b:
                # day finished; remaining cycles in this day still run below
                pass
    return o_dir[:n], o_ebar[:n], o_lim[:n], o_fill[:n], o_stop[:n], o_t1[:n], o_xbar[:n]


def r1_cand(ctx, cfg):
    raw = ctx["raw"]
    cell = ctx["cells"][int(cfg["tf"])]
    h1 = ctx["h1"]
    bias_kind = {"vwap": 1, "h1": 2, "off": 0}[cfg["bias"]]
    cm = int(cfg["cycle"]) * int(cfg["tf"])
    res = r1_detect(
        np.ascontiguousarray(raw["open"]), np.ascontiguousarray(raw["high"]),
        np.ascontiguousarray(raw["low"]), np.ascontiguousarray(raw["close"]),
        np.ascontiguousarray(raw["ts"]), np.ascontiguousarray(ctx["ny_min1"]),
        np.ascontiguousarray(ctx["ds1"]), np.ascontiguousarray(ctx["de1"]),
        np.ascontiguousarray(ctx["vwap1"]),
        np.ascontiguousarray(h1["ts"]), np.ascontiguousarray(h1["close"]),
        np.ascontiguousarray(h1["ema50"]),
        np.int64(bias_kind), np.int64(cm), np.int64(int(cfg["tf"])),
        np.int64(ANCHORS[cfg["anchor"]]), np.int64(0 if cfg["brk"] == "touch" else 1),
        np.int64(0 if cfg["stop"] == "ext" else 1),
        np.int64(["1r", "2r", "3r", "prev_ext"].index(cfg["target"])),
        np.float64(ctx["spread"]), np.int64(ctx["nd_et"]), np.int64(len(raw["ts"]) + 8))
    dirn, ebar, lim, fill, stp, t1, xbar = res
    z = np.zeros(len(dirn), dtype=np.float64)
    return dict(dir=dirn, ebar=ebar, lim=lim, fill=fill, stop=stp, t1=t1, t2=z,
                xbar=xbar, exp=np.zeros(len(dirn), dtype=np.int64))


# ===========================================================================
# REEL 2 -- instagram.com/reel/DhIgw7QtNRB (@fxsami_trades, "ICT time + price
# = surprise"): ICT Power of 3 + Quarterly Theory.  Quarters (New York):
# Q1 18:00-00:00, Q2 00:00-06:00, Q3 06:00-12:00, Q4 12:00-18:00.
# Accumulation (Q1), manipulation (Q2), distribution (Q3/Q4); SMT between
# quarters; example: short on break of the Q2 low, targets at 06:00, 07:30,
# 09:00, 10:30 lines (those are TIME lines: Q3 start and its quarter marks).
# No numeric entry/stop/target in the reel.
#
# Buffy's version:
#   * every quarter is tested (Q1..Q4 as the trading quarter); a quarter's
#     price frame = previous quarter's high/low/open/mid (previous quarter
#     in the sequence Q2(d), Q3(d), Q4(d), Q1(d))
#   * mode "sweep_close": first tf block that sweeps the previous quarter
#     high (high > prev high, close < prev high) -> short, or sweeps the low
#     (low < prev low, close > prev low) -> long; entry next 1m open
#   * mode "sweep_break": same sweep, then entry on the first tf close beyond
#     the quarter open in the trade direction, next 1m open
#   * mode "break_first": first tf close beyond the previous quarter high
#     (long) / low (short), entry next 1m open (no sweep reading)
#   * stop: sweep extreme ("sweep"), quarter open ("q_open"), previous
#     quarter mid ("prev_mid")
#   * target: opposite previous-quarter extreme ("opp_ext"), previous quarter
#     open ("prev_open"), 1R / 2R / 3R (fallback 2R when the level is not
#     beyond entry)
#   * flat at the quarter end (exit at the first bar of the next quarter);
#     one trade per quarter; long and short tracked (dir: both/long/short)
# ===========================================================================

R2_LABELS = ["quarter", "tf", "mode", "stop", "target", "dir"]
R2_SPACE = dict(quarter=["Q1", "Q2", "Q3", "Q4"], tf=[1, 5, 15],
                mode=["sweep_close", "sweep_break", "break_first"],
                stop=["sweep", "q_open", "prev_mid"],
                target=["opp_ext", "prev_open", "1r", "2r", "3r"],
                dir=["both", "long", "short"])
Q_WIN = {"Q2": 0, "Q3": 360, "Q4": 720, "Q1": 1080}
Q_ORDER = [1, 2, 3, 0]          # 0=Q1..3=Q4 stored index; time order Q2,Q3,Q4,Q1


@njit(cache=True)
def r2_detect(O, H, L, Cc, ny_min, ds, de, quarter, tf, mode, stop_mode,
              target_mode, dir_mode, spread, nd_et, cap):
    qidx = quarter          # 0=Q1, 1=Q2, 2=Q3, 3=Q4
    o_dir = np.zeros(cap, dtype=np.int8)
    o_ebar = np.zeros(cap, dtype=np.int64)
    o_fill = np.zeros(cap, dtype=np.float64)
    o_stop = np.zeros(cap, dtype=np.float64)
    o_t1 = np.zeros(cap, dtype=np.float64)
    o_xbar = np.zeros(cap, dtype=np.int64)
    n = 0
    prev_hi = np.nan
    prev_lo = np.nan
    prev_open = np.nan
    prev_mid = np.nan
    for d in range(nd_et):
        a = ds[d]
        b = de[d]
        for qi in range(4):
            if qi == 0:
                k = 1
            elif qi == 1:
                k = 2
            elif qi == 2:
                k = 3
            else:
                k = 0
            qs = 0 if k == 1 else (360 if k == 2 else (720 if k == 3 else 1080))
            qe = qs + 360
            p0 = a
            while p0 < b and ny_min[p0] < qs:
                p0 += 1
            p1 = p0
            while p1 < b and ny_min[p1] < qe:
                p1 += 1
            cur_hi = np.nan
            cur_lo = np.nan
            cur_open = np.nan
            cur_mid = np.nan
            if p1 - p0 >= tf + 1:
                hh = -1e300
                ll = 1e300
                for m in range(p0, p1):
                    if H[m] > hh:
                        hh = H[m]
                    if L[m] < ll:
                        ll = L[m]
                cur_hi = hh
                cur_lo = ll
                cur_open = O[p0]
                cur_mid = 0.5 * (hh + ll)
            if (quarter == 4 or quarter == k) and np.isfinite(prev_hi) and p1 - p0 >= tf + 2:
                q_open = O[p0]
                dirn = 0
                e = -1
                stp = np.nan
                sweep_ext = np.nan
                if mode == 0 or mode == 1:
                    swept = 0
                    b0 = p0
                    k0 = -1
                    while b0 < p1 and swept == 0:
                        b1 = b0 + tf
                        if b1 > p1:
                            b1 = p1
                        bh = -1e300
                        bl = 1e300
                        for m in range(b0, b1):
                            if H[m] > bh:
                                bh = H[m]
                            if L[m] < bl:
                                bl = L[m]
                        bc = Cc[b1 - 1]
                        if dir_mode != 2 and bl < prev_lo and bc > prev_lo:
                            swept = -1
                            sweep_ext = bl
                            k0 = b1
                        elif dir_mode != 1 and bh > prev_hi and bc < prev_hi:
                            swept = 1
                            sweep_ext = bh
                            k0 = b1
                        b0 = b1
                    if swept != 0 and k0 < p1:
                        dirn = 1 if swept == -1 else -1
                        if mode == 0:
                            e = k0
                        else:
                            b0 = k0
                            while b0 < p1:
                                b1 = b0 + tf
                                if b1 > p1:
                                    b1 = p1
                                bc = Cc[b1 - 1]
                                if dirn == 1 and bc > q_open:
                                    e = b1
                                    break
                                if dirn == -1 and bc < q_open:
                                    e = b1
                                    break
                                b0 = b1
                        if e >= 0 and e < p1:
                            if stop_mode == 0:
                                stp = sweep_ext
                            elif stop_mode == 1:
                                stp = q_open
                            else:
                                stp = prev_mid
                        else:
                            e = -1
                elif mode == 2:
                    b0 = p0
                    while b0 < p1:
                        b1 = b0 + tf
                        if b1 > p1:
                            b1 = p1
                        bh = -1e300
                        bl = 1e300
                        for m in range(b0, b1):
                            if H[m] > bh:
                                bh = H[m]
                            if L[m] < bl:
                                bl = L[m]
                        bc = Cc[b1 - 1]
                        if dir_mode != 2 and bc > prev_hi:
                            dirn = 1
                            e = b1
                            break
                        if dir_mode != 1 and bc < prev_lo:
                            dirn = -1
                            e = b1
                            break
                        b0 = b1
                    if e >= 0 and e < p1:
                        stp = prev_mid
                    else:
                        e = -1
                if e >= 0 and e < p1 and np.isfinite(stp) and n < cap:
                    fill = O[e]
                    ok = True
                    if dirn == 1 and stp >= fill:
                        ok = False
                    if dirn == -1 and stp <= fill:
                        ok = False
                    if ok:
                        Ru = dirn * (fill - stp)
                        if target_mode == 0:
                            t1 = prev_lo if dirn == -1 else prev_hi
                            if dirn == 1 and t1 <= fill + 0.2 * Ru:
                                t1 = fill + 2.0 * Ru
                            if dirn == -1 and t1 >= fill - 0.2 * Ru:
                                t1 = fill - 2.0 * Ru
                        elif target_mode == 1:
                            t1 = prev_open
                            if dirn == 1 and t1 <= fill + 0.2 * Ru:
                                t1 = fill + 2.0 * Ru
                            if dirn == -1 and t1 >= fill - 0.2 * Ru:
                                t1 = fill - 2.0 * Ru
                        elif target_mode == 2:
                            t1 = fill + dirn * Ru
                        elif target_mode == 3:
                            t1 = fill + dirn * 2.0 * Ru
                        else:
                            t1 = fill + dirn * 3.0 * Ru
                        xb = p1
                        if xb >= b:
                            xb = b - 1
                        if e < xb:
                            o_dir[n] = dirn
                            o_ebar[n] = e
                            o_fill[n] = fill
                            o_stop[n] = stp
                            o_t1[n] = t1
                            o_xbar[n] = xb
                            n += 1
            prev_hi = cur_hi
            prev_lo = cur_lo
            prev_open = cur_open
            prev_mid = cur_mid
    return o_dir[:n], o_ebar[:n], o_fill[:n], o_stop[:n], o_t1[:n], o_xbar[:n]


def r2_cand(ctx, cfg):
    raw = ctx["raw"]
    res = r2_detect(
        np.ascontiguousarray(raw["open"]), np.ascontiguousarray(raw["high"]),
        np.ascontiguousarray(raw["low"]), np.ascontiguousarray(raw["close"]),
        np.ascontiguousarray(ctx["ny_min1"]), np.ascontiguousarray(ctx["ds1"]),
        np.ascontiguousarray(ctx["de1"]),
        np.int64(["Q1", "Q2", "Q3", "Q4"].index(cfg["quarter"])),
        np.int64(int(cfg["tf"])),
        np.int64(["sweep_close", "sweep_break", "break_first"].index(cfg["mode"])),
        np.int64(["sweep", "q_open", "prev_mid"].index(cfg["stop"])),
        np.int64(["opp_ext", "prev_open", "1r", "2r", "3r"].index(cfg["target"])),
        np.int64(["both", "long", "short"].index(cfg["dir"])),
        np.float64(ctx["spread"]), np.int64(ctx["nd_et"]), np.int64(len(raw["ts"]) + 8))
    dirn, ebar, fill, stp, t1, xbar = res
    ne = len(dirn)
    return dict(dir=dirn, ebar=ebar, lim=np.zeros(ne, dtype=np.int8), fill=fill,
                stop=stp, t1=t1, t2=np.zeros(ne), xbar=xbar, exp=np.zeros(ne, dtype=np.int64))


# ===========================================================================
# REEL 4 -- instagram.com/reel/DgDCnWRRdH2 (@fxsami_trades, "RTH ORG (RTH
# Open Range Gap) -- ICT Price & Time Theory"): gap between previous session
# close and the RTH open, price returns into the gap, Fibonacci drawn on the
# gap, redistribution away from it.
#
# Buffy's version (US equity indices only: RTH 09:30-16:00 ET exists there):
#   * gap = previous ET day close (last 1m close before 16:00 ET) to today's
#     09:30 ET open.  g_hi = max(open, prev close), g_lo = min, G = g_hi-g_lo
#   * mode "fill" (redistribution toward the gap): entry when a tf block
#     closes beyond Z = open - gd*fib*G (gd = +1 gap up / -1 gap down;
#     fib in {0, 0.5, 0.618}), entry next 1m open; stop = open (far side of
#     the gap from the entry side); targets: "t50" = 50% level of the gap
#     (open - gd*0.5*G), "t100" = prev close (0% level = full gap), 1R, 2R
#   * mode "bounce" (away from the gap): wait until price reaches Z, then
#     the first tf block closing back beyond the open (gap direction);
#     entry next 1m open; stop = prev close (far side of the gap); targets:
#     "p50" = open + gd*0.5*G, "p100" = open + gd*G, 1R, 2R
#   * flat 15:55 ET; one trade per day; tf 1 / 5 minutes
# ===========================================================================

R4_LABELS = ["mode", "fib", "target", "tf"]
R4_SPACE = dict(mode=["fill", "bounce"], fib=["0", "50", "618"],
                target=["lvl1", "lvl2", "1r", "2r"], tf=[1, 5])
R4_SYMBOLS = ["SPXUSD", "NDXUSD", "DJIUSD"]


@njit(cache=True)
def r4_detect(O, H, L, Cc, ny_min, ds, de, mode, fib, target_mode, tf, nd_et, cap):
    o_dir = np.zeros(cap, dtype=np.int8)
    o_ebar = np.zeros(cap, dtype=np.int64)
    o_fill = np.zeros(cap, dtype=np.float64)
    o_stop = np.zeros(cap, dtype=np.float64)
    o_t1 = np.zeros(cap, dtype=np.float64)
    o_xbar = np.zeros(cap, dtype=np.int64)
    n = 0
    for d in range(1, nd_et):
        a = ds[d]
        b = de[d]
        ap = ds[d - 1]
        bp = de[d - 1]
        # previous close before 16:00 ET
        pc = np.nan
        for m in range(ap, bp):
            if ny_min[m] < 960:
                pc = Cc[m]
            else:
                break
        if not np.isfinite(pc):
            continue
        # today's 09:30 ET open
        p0 = a
        while p0 < b and ny_min[p0] < 570:
            p0 += 1
        if p0 >= b or ny_min[p0] > 600:
            continue
        op = O[p0]
        G = abs(op - pc)
        if G <= 0.0:
            continue
        gd = 1 if op > pc else -1
        Z = op - gd * fib * G
        # exit bar 15:55 ET
        xb = p0
        while xb < b and ny_min[xb] < 955:
            xb += 1
        if xb >= b:
            xb = b - 1
        b0 = p0
        reached = False
        while b0 < xb:
            b1 = b0 + tf
            if b1 > xb:
                b1 = xb
            bh = -1e300
            bl = 1e300
            for m in range(b0, b1):
                if H[m] > bh:
                    bh = H[m]
                if L[m] < bl:
                    bl = L[m]
            bc = Cc[b1 - 1]
            trig = False
            dirn = 0
            if mode == 0:
                if gd == 1:
                    if bc < Z:
                        trig = True
                        dirn = -1
                else:
                    if bc > Z:
                        trig = True
                        dirn = 1
            else:
                if gd == 1:
                    if not reached and bl <= Z:
                        reached = True
                    if reached and bc > op:
                        trig = True
                        dirn = 1
                else:
                    if not reached and bh >= Z:
                        reached = True
                    if reached and bc < op:
                        trig = True
                        dirn = -1
            if trig:
                e = b1
                if e >= xb:
                    break
                fill = O[e]
                if mode == 0:
                    stp = op
                else:
                    stp = pc
                ok = True
                if dirn == 1 and stp >= fill:
                    ok = False
                if dirn == -1 and stp <= fill:
                    ok = False
                if ok:
                    Ru = dirn * (fill - stp)
                    if mode == 0:
                        if target_mode == 0:
                            t1 = op - gd * 0.5 * G
                        elif target_mode == 1:
                            t1 = pc
                        elif target_mode == 2:
                            t1 = fill + dirn * Ru
                        else:
                            t1 = fill + dirn * 2.0 * Ru
                    else:
                        if target_mode == 0:
                            t1 = op + gd * 0.5 * G
                        elif target_mode == 1:
                            t1 = op + gd * G
                        elif target_mode == 2:
                            t1 = fill + dirn * Ru
                        else:
                            t1 = fill + dirn * 2.0 * Ru
                    if dirn == 1 and t1 > fill + 0.1 * Ru:
                        o_dir[n] = dirn
                        o_ebar[n] = e
                        o_fill[n] = fill
                        o_stop[n] = stp
                        o_t1[n] = t1
                        o_xbar[n] = xb
                        n += 1
                        break
                    if dirn == -1 and t1 < fill - 0.1 * Ru:
                        o_dir[n] = dirn
                        o_ebar[n] = e
                        o_fill[n] = fill
                        o_stop[n] = stp
                        o_t1[n] = t1
                        o_xbar[n] = xb
                        n += 1
                        break
            b0 = b1
    return o_dir[:n], o_ebar[:n], o_fill[:n], o_stop[:n], o_t1[:n], o_xbar[:n]


def r4_cand(ctx, cfg):
    raw = ctx["raw"]
    fib = {"0": 0.0, "50": 0.5, "618": 0.618}[cfg["fib"]]
    res = r4_detect(
        np.ascontiguousarray(raw["open"]), np.ascontiguousarray(raw["high"]),
        np.ascontiguousarray(raw["low"]), np.ascontiguousarray(raw["close"]),
        np.ascontiguousarray(ctx["ny_min1"]), np.ascontiguousarray(ctx["ds1"]),
        np.ascontiguousarray(ctx["de1"]),
        np.int64(0 if cfg["mode"] == "fill" else 1), np.float64(fib),
        np.int64(["lvl1", "lvl2", "1r", "2r"].index(cfg["target"])),
        np.int64(int(cfg["tf"])), np.int64(ctx["nd_et"]), np.int64(len(raw["ts"]) + 8))
    dirn, ebar, fill, stp, t1, xbar = res
    ne = len(dirn)
    return dict(dir=dirn, ebar=ebar, lim=np.zeros(ne, dtype=np.int8), fill=fill,
                stop=stp, t1=t1, t2=np.zeros(ne), xbar=xbar, exp=np.zeros(ne, dtype=np.int64))


# ===========================================================================
# REEL 5 -- instagram.com/reel/DhTfqb1S7to (@arfandfx, gold chart, 149 s):
# four horizontal levels S, alpha, beta, gamma; a sweep of one level ("SMT"
# in his words), long around 06:30 Tehran, stop below the lowest marked
# line, target the upper marked line.  The full teaching is in his Telegram
# channel, which we do not have -> everything numeric is Buffy's version.
#
# Buffy's version:
#   * symbols: XAUUSD (gold); also XAGUSD as a "same-metal check" (labelled)
#   * time: 06:30 Asia/Tehran each day (Tehran offset from zoneinfo); flat
#     at 16:00 Tehran the same day
#   * levels: swing highs/lows on an stf-minute chart (15m or 1H, aligned to
#     the UTC clock, swing = high/low strictly above/below the bars on both
#     sides and confirmed before 06:30) inside a lookback window before
#     06:30 Tehran: "day_asia" = yesterday 00:00 Tehran .. today 06:30;
#     "day_only" = yesterday 00:00 .. today 00:00 Tehran; "48h" = 48h before
#     06:30.  The 2 most recent swing lows and 2 most recent swing highs are
#     collected and sorted -> L0 = S < L1 = alpha < L2 = beta < L3 = gamma
#     (fewer than 4 levels: day skipped)
#   * setup (long): a tf block sweeps L0 (low < L0), then a later tf block
#     closes back above L0 (reclaim) -> entry at the next 1m open; stop =
#     lowest sweep low ("ext") or sweep low - 0.1 x 1m ATR14 at 06:30
#     ("ext_atr"); target: next level above ("next" = L1), second next
#     ("next2" = L2), 1R or 2R.  Short mirror: sweep of L3, reclaim below
#     L3, stop = sweep high, targets L2 / L1 / 1R / 2R
#   * one trade per day (first trigger), dir both / long / short
# ===========================================================================

R5_LABELS = ["window", "stf", "tf", "stop", "target", "dir"]
R5_SPACE = dict(window=["day_asia", "day_only", "48h"], stf=[15, 60], tf=[1, 5, 15],
                stop=["ext", "ext_atr"], target=["next", "next2", "1r", "2r"],
                dir=["both", "long", "short"])
R5_SYMBOLS = ["XAUUSD", "XAGUSD"]


def _tehran_ms(date: dt.date, hh: int, mm: int) -> int:
    return int(dt.datetime(date.year, date.month, date.day, hh, mm, tzinfo=TEHRAN).timestamp() * 1000)


def r5_prep(ctx, stf: int, window: str) -> Dict[str, np.ndarray]:
    raw = ctx["raw"]
    ts1 = raw["ts"]
    days = ctx["days"]
    bars = ORB.build_tf_bars(raw, days, stf)
    bts, bh, bl = bars["ts"], bars["high"], bars["low"]
    nb = len(bts)
    sw_hi = []
    sw_lo = []
    for j in range(1, nb - 1):
        if bh[j] > bh[j - 1] and bh[j] > bh[j + 1]:
            sw_hi.append(j)
        if bl[j] < bl[j - 1] and bl[j] < bl[j + 1]:
            sw_lo.append(j)
    sw_hi = np.array(sw_hi, dtype=np.int64)
    sw_lo = np.array(sw_lo, dtype=np.int64)
    # confirmation time: close of bar j+1 = open of j+2 (j+2 may not exist -> n/a)
    sw_hi = sw_hi[sw_hi + 2 < nb]
    sw_lo = sw_lo[sw_lo + 2 < nb]
    hi_ts = bts[sw_hi + 2] if len(sw_hi) else np.zeros(0, np.int64)
    lo_ts = bts[sw_lo + 2] if len(sw_lo) else np.zeros(0, np.int64)
    hi_px = bh[sw_hi] if len(sw_hi) else np.zeros(0)
    lo_px = bl[sw_lo] if len(sw_lo) else np.zeros(0)
    # 1m ATR14 at 06:30
    c1 = ctx["cells"][1]
    atr1 = c1["atr"]
    nd = ctx["nd_et"]
    et_abs = ctx["et_abs1"]
    # iterate Tehran calendar dates (weekdays) over the data span
    d0 = dt.date(2021, 1, 1)
    d1 = dt.date(2025, 12, 30)
    t0i = np.full(nd + 40, -1, dtype=np.int64)
    xi = np.zeros(nd + 40, dtype=np.int64)
    lv = np.full((nd + 40, 4), np.nan)
    at = np.full(nd + 40, np.nan)
    cur = d0
    k = 0
    while cur <= d1:
        if cur.weekday() < 5:
            t0 = _tehran_ms(cur, 6, 30)
            tf_ = _tehran_ms(cur, 16, 0)
            t00 = _tehran_ms(cur, 0, 0)
            if window == "day_asia":
                ws = t00 - 86400000
            elif window == "day_only":
                ws = t00 - 86400000
                t0 = t00
            else:
                ws = t0 - 48 * 3600000
            e = int(np.searchsorted(ts1, t0, side="left"))
            x = int(np.searchsorted(ts1, tf_, side="left"))
            if e < len(ts1) and x < len(ts1) and x > e + 30:
                # collect swings confirmed inside [ws, t0]
                kh = np.searchsorted(hi_ts, t0, side="right")
                a_h = np.searchsorted(hi_ts, ws, side="left")
                kl = np.searchsorted(lo_ts, t0, side="right")
                a_l = np.searchsorted(lo_ts, ws, side="left")
                hs = hi_px[a_h:kh][-2:]
                ls = lo_px[a_l:kl][-2:]
                if len(hs) == 2 and len(ls) == 2:
                    arr = np.sort(np.concatenate([hs, ls]))
                    t0i[k] = e
                    xi[k] = x
                    lv[k] = arr
                    at[k] = atr1[min(e, len(atr1) - 1)]
                    k += 1
            if window == "day_only":
                pass
        cur += dt.timedelta(days=1)
    return dict(t0i=t0i[:k], xi=xi[:k], lv=lv[:k], atr=at[:k], nd=k)


@njit(cache=True)
def r5_detect(O, H, L, Cc, t0i, xi, lv, atr, tf, stop_mode, target_mode, dir_mode,
              spread, nd, cap):
    o_dir = np.zeros(cap, dtype=np.int8)
    o_ebar = np.zeros(cap, dtype=np.int64)
    o_fill = np.zeros(cap, dtype=np.float64)
    o_stop = np.zeros(cap, dtype=np.float64)
    o_t1 = np.zeros(cap, dtype=np.float64)
    o_xbar = np.zeros(cap, dtype=np.int64)
    n = 0
    for d in range(nd):
        t0 = t0i[d]
        xb = xi[d]
        L0 = lv[d, 0]
        L1 = lv[d, 1]
        L2 = lv[d, 2]
        L3 = lv[d, 3]
        if t0 < 0 or not np.isfinite(L0):
            continue
        lsw = 0
        ssw = 0
        low_ext = np.nan
        high_ext = np.nan
        b0 = t0
        done = False
        while b0 < xb and not done:
            b1 = b0 + tf
            if b1 > xb:
                b1 = xb
            bh = -1e300
            bl = 1e300
            for m in range(b0, b1):
                if H[m] > bh:
                    bh = H[m]
                if L[m] < bl:
                    bl = L[m]
            bc = Cc[b1 - 1]
            if dir_mode != 2:
                if lsw == 0 and bl < L0:
                    lsw = 1
                    low_ext = bl
                elif lsw == 1:
                    if bl < low_ext:
                        low_ext = bl
                    if bc > L0:
                        e = b1
                        if e < xb:
                            fill = O[e]
                            if stop_mode == 0:
                                stp = low_ext
                            else:
                                stp = low_ext - 0.1 * atr[d]
                            if stp < fill:
                                Ru = fill - stp
                                if target_mode == 0:
                                    t1 = L1
                                    if t1 <= fill + 0.1 * Ru:
                                        t1 = fill + 2.0 * Ru
                                elif target_mode == 1:
                                    t1 = L2
                                    if t1 <= fill + 0.1 * Ru:
                                        t1 = fill + 2.0 * Ru
                                elif target_mode == 2:
                                    t1 = fill + Ru
                                else:
                                    t1 = fill + 2.0 * Ru
                                o_dir[n] = 1
                                o_ebar[n] = e
                                o_fill[n] = fill
                                o_stop[n] = stp
                                o_t1[n] = t1
                                o_xbar[n] = xb
                                n += 1
                                done = True
            if (not done) and dir_mode != 1:
                if ssw == 0 and bh > L3:
                    ssw = 1
                    high_ext = bh
                elif ssw == 1:
                    if bh > high_ext:
                        high_ext = bh
                    if bc < L3:
                        e = b1
                        if e < xb:
                            fill = O[e]
                            if stop_mode == 0:
                                stp = high_ext
                            else:
                                stp = high_ext + 0.1 * atr[d]
                            if stp > fill:
                                Ru = stp - fill
                                if target_mode == 0:
                                    t1 = L2
                                    if t1 >= fill - 0.1 * Ru:
                                        t1 = fill - 2.0 * Ru
                                elif target_mode == 1:
                                    t1 = L1
                                    if t1 >= fill - 0.1 * Ru:
                                        t1 = fill - 2.0 * Ru
                                elif target_mode == 2:
                                    t1 = fill - Ru
                                else:
                                    t1 = fill - 2.0 * Ru
                                o_dir[n] = -1
                                o_ebar[n] = e
                                o_fill[n] = fill
                                o_stop[n] = stp
                                o_t1[n] = t1
                                o_xbar[n] = xb
                                n += 1
                                done = True
            b0 = b1
    return o_dir[:n], o_ebar[:n], o_fill[:n], o_stop[:n], o_t1[:n], o_xbar[:n]


_R5_CACHE: Dict[tuple, dict] = {}


def r5_cand(ctx, cfg):
    key = (ctx["symbol"], cfg["stf"], cfg["window"])
    if key not in _R5_CACHE:
        _R5_CACHE[key] = r5_prep(ctx, int(cfg["stf"]), cfg["window"])
    p = _R5_CACHE[key]
    raw = ctx["raw"]
    res = r5_detect(
        np.ascontiguousarray(raw["open"]), np.ascontiguousarray(raw["high"]),
        np.ascontiguousarray(raw["low"]), np.ascontiguousarray(raw["close"]),
        np.ascontiguousarray(p["t0i"]), np.ascontiguousarray(p["xi"]),
        np.ascontiguousarray(p["lv"]), np.ascontiguousarray(p["atr"]),
        np.int64(int(cfg["tf"])),
        np.int64(0 if cfg["stop"] == "ext" else 1),
        np.int64(["next", "next2", "1r", "2r"].index(cfg["target"])),
        np.int64(["both", "long", "short"].index(cfg["dir"])),
        np.float64(ctx["spread"]), np.int64(p["nd"]), np.int64(len(raw["ts"]) + 8))
    dirn, ebar, fill, stp, t1, xbar = res
    ne = len(dirn)
    return dict(dir=dirn, ebar=ebar, lim=np.zeros(ne, dtype=np.int8), fill=fill,
                stop=stp, t1=t1, t2=np.zeros(ne), xbar=xbar, exp=np.zeros(ne, dtype=np.int64))


# ---------------------------------------------------------------------------
# Config spaces
# ---------------------------------------------------------------------------

def configs(reel: str, symbol: str) -> List[dict]:
    if reel == "r1":
        out = []
        for cyc in R1_SPACE["cycle"]:
            for tf in R1_SPACE["tf"]:
                for an in R1_SPACE["anchor"]:
                    for b in R1_SPACE["bias"]:
                        for bk in R1_SPACE["brk"]:
                            for st in R1_SPACE["stop"]:
                                for tg in R1_SPACE["target"]:
                                    out.append(dict(cycle=cyc, tf=tf, anchor=an, bias=b,
                                                    brk=bk, stop=st, target=tg))
        return out
    if reel == "r2":
        out = []
        for q in R2_SPACE["quarter"]:
            for tf in R2_SPACE["tf"]:
                for md in R2_SPACE["mode"]:
                    for st in R2_SPACE["stop"]:
                        for tg in R2_SPACE["target"]:
                            for dr in R2_SPACE["dir"]:
                                out.append(dict(quarter=q, tf=tf, mode=md, stop=st,
                                                target=tg, dir=dr))
        return out
    if reel == "r4":
        out = []
        for md in R4_SPACE["mode"]:
            for fib in R4_SPACE["fib"]:
                for tg in R4_SPACE["target"]:
                    for tf in R4_SPACE["tf"]:
                        out.append(dict(mode=md, fib=fib, target=tg, tf=tf))
        return out
    if reel == "r5":
        out = []
        for w in R5_SPACE["window"]:
            for stf in R5_SPACE["stf"]:
                for tf in R5_SPACE["tf"]:
                    for st in R5_SPACE["stop"]:
                        for tg in R5_SPACE["target"]:
                            for dr in R5_SPACE["dir"]:
                                out.append(dict(window=w, stf=stf, tf=tf, stop=st,
                                                target=tg, dir=dr))
        return out
    raise ValueError(reel)


LABELS = {"r1": R1_LABELS, "r2": R2_LABELS, "r4": R4_LABELS, "r5": R5_LABELS}
SPACES = {"r1": R1_SPACE, "r2": R2_SPACE, "r4": R4_SPACE, "r5": R5_SPACE}
CAND = {"r1": r1_cand, "r2": r2_cand, "r4": r4_cand, "r5": r5_cand}
