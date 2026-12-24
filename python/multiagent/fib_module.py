"""Fibonacci-pullback module for the multi-agent study.

Python/Numba port of the existing JavaScript Fibonacci engine
(``src/engine.mjs``).  The JS project has no Python engine, so the rules were
ported: 12-bar fractal pivots, 2.0 ATR(14) minimum swing, 0.382 validation,
0.786 cancellation, -0.272 / -0.618 entries, 0 / -0.414 targets and a
close-beyond -0.87 stop.  Single-position (block) variants V1 simple target
and V4 dual target are used, with half spread, commission and 0.015%/day swap.
R is net P/L divided by the $100 (1%) risk budget.
"""
from __future__ import annotations

import numpy as np
from numba import njit

SWAP_PER_DAY = 0.00015
RISK_BUDGET = 100.0


@njit(cache=True)
def _atr(h, l, c, length):
    n = len(c)
    atr = np.empty(n, dtype=np.float64)
    tr = np.empty(n, dtype=np.float64)
    tr[0] = h[0] - l[0]
    for i in range(1, n):
        pc = c[i - 1]
        v = h[i] - l[i]
        b = abs(h[i] - pc)
        d = abs(l[i] - pc)
        if b > v:
            v = b
        if d > v:
            v = d
        tr[i] = v
    for i in range(n):
        if i < length:
            atr[i] = tr[i]
        elif i == length:
            s = 0.0
            for j in range(1, length + 1):
                s += tr[j]
            atr[i] = s / length
        else:
            atr[i] = (atr[i - 1] * (length - 1) + tr[i]) / length
    return atr


@njit(cache=True)
def _rsi(c, length):
    n = len(c)
    out = np.full(n, 50.0, dtype=np.float64)
    if n <= length:
        return out
    gs = 0.0
    ls = 0.0
    for i in range(1, length + 1):
        ch = c[i] - c[i - 1]
        if ch > 0:
            gs += ch
        else:
            ls -= ch
    ag = gs / length
    al = ls / length
    out[length] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    for i in range(length + 1, n):
        ch = c[i] - c[i - 1]
        g = ch if ch > 0 else 0.0
        l = -ch if ch < 0 else 0.0
        ag = (ag * (length - 1) + g) / length
        al = (al * (length - 1) + l) / length
        out[i] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    return out


@njit(cache=True)
def _emit(dirv, pivot, other, prev_same, n, high, low, atr, rsi,
          s_dir, s_piv, s_conf, s_trig, s_e1, s_e2, s_t0, s_t2, s_stop, s_cancel, s_div, cnt):
    N = 12
    cf = pivot + N
    if cf >= n:
        return cnt
    if dirv == -1:
        H = high[pivot]
        L = low[other]
    else:
        H = high[other]
        L = low[pivot]
    rng = H - L
    if not (rng > 0.0) or rng < 2.0 * atr[pivot]:
        return cnt
    if dirv == -1:
        e1 = H + 0.272 * rng
        e2 = H + 0.618 * rng
        t0v = H
        t2v = H + 0.414 * rng
        stop = H + 0.87 * rng
        cancel = H - 0.786 * rng
        retr = H - 0.382 * rng
    else:
        e1 = L - 0.272 * rng
        e2 = L - 0.618 * rng
        t0v = L
        t2v = L - 0.414 * rng
        stop = L - 0.87 * rng
        cancel = L + 0.786 * rng
        retr = L + 0.382 * rng
    div = 0
    if prev_same >= 0 and rsi[pivot] != 50.0 and rsi[prev_same] != 50.0:
        if dirv == -1:
            if H > high[prev_same] and rsi[pivot] < rsi[prev_same]:
                div = 1
        else:
            if L < low[prev_same] and rsi[pivot] > rsi[prev_same]:
                div = 1
    validated = 0
    invalid = 0
    missed = 0
    min_low = low[pivot]
    max_high = high[pivot]
    for k in range(pivot + 1, cf + 1):
        if dirv == -1:
            if low[k] < min_low:
                min_low = low[k]
            if low[k] <= cancel:
                invalid = 1
                break
            if validated == 0:
                if high[k] > H:
                    invalid = 1
                    break
                if low[k] <= retr:
                    validated = 1
            elif high[k] >= e1:
                missed = 1
                break
        else:
            if high[k] > max_high:
                max_high = high[k]
            if high[k] >= cancel:
                invalid = 1
                break
            if validated == 0:
                if low[k] < L:
                    invalid = 1
                    break
                if high[k] >= retr:
                    validated = 1
            elif low[k] <= e1:
                missed = 1
                break
    if invalid or missed:
        return cnt
    trig = -1
    for k in range(cf + 1, n):
        if dirv == -1:
            if validated == 0:
                if low[k] < min_low:
                    min_low = low[k]
                if low[k] <= cancel:
                    invalid = 1
                    break
                if high[k] > H:
                    invalid = 1
                    break
                if low[k] <= retr:
                    validated = 1
                continue
            if high[k] >= e1:
                trig = k
                break
            if low[k] < min_low:
                min_low = low[k]
            if low[k] <= cancel:
                invalid = 1
                break
        else:
            if validated == 0:
                if high[k] > max_high:
                    max_high = high[k]
                if high[k] >= cancel:
                    invalid = 1
                    break
                if low[k] < L:
                    invalid = 1
                    break
                if high[k] >= retr:
                    validated = 1
                continue
            if low[k] <= e1:
                trig = k
                break
            if high[k] > max_high:
                max_high = high[k]
            if high[k] >= cancel:
                invalid = 1
                break
    if invalid or trig < 0:
        return cnt
    if cnt < len(s_dir):
        s_dir[cnt] = dirv
        s_piv[cnt] = pivot
        s_conf[cnt] = cf
        s_trig[cnt] = trig
        s_e1[cnt] = e1
        s_e2[cnt] = e2
        s_t0[cnt] = t0v
        s_t2[cnt] = t2v
        s_stop[cnt] = stop
        s_cancel[cnt] = cancel
        s_div[cnt] = div
        return cnt + 1
    return cnt


@njit(cache=True)
def _generate(high, low, close, atr, rsi, s_dir, s_piv, s_conf, s_trig,
              s_e1, s_e2, s_t0, s_t2, s_stop, s_cancel, s_div):
    n = len(close)
    N = 12
    last_h = -1
    last_l = -1
    last_type = 0
    run_prev = -1
    cnt = 0
    for p in range(N, n - N):
        is_h = True
        v = high[p]
        for j in range(p - N, p):
            if high[j] >= v:
                is_h = False
                break
        if is_h:
            for j in range(p + 1, p + N + 1):
                if high[j] > v:
                    is_h = False
                    break
        is_l = True
        v2 = low[p]
        for j in range(p - N, p):
            if low[j] <= v2:
                is_l = False
                break
        if is_l:
            for j in range(p + 1, p + N + 1):
                if low[j] < v2:
                    is_l = False
                    break
        if not is_h and not is_l:
            continue
        if is_h:
            if last_type == 1:
                if last_h >= 0 and high[p] > high[last_h]:
                    if last_l >= 0 and last_l < p:
                        cnt = _emit(-1, p, last_l, run_prev, n, high, low, atr, rsi,
                                    s_dir, s_piv, s_conf, s_trig, s_e1, s_e2, s_t0, s_t2,
                                    s_stop, s_cancel, s_div, cnt)
                    last_h = p
            elif last_l >= 0 and last_l < p:
                prev_same = last_h
                run_prev = prev_same
                cnt = _emit(-1, p, last_l, prev_same, n, high, low, atr, rsi,
                            s_dir, s_piv, s_conf, s_trig, s_e1, s_e2, s_t0, s_t2,
                            s_stop, s_cancel, s_div, cnt)
                last_h = p
                last_type = 1
            elif last_h < 0:
                last_h = p
                last_type = 1
                run_prev = -1
        if is_l:
            if last_type == -1:
                if last_l >= 0 and low[p] < low[last_l]:
                    if last_h >= 0 and last_h < p:
                        cnt = _emit(1, p, last_h, run_prev, n, high, low, atr, rsi,
                                    s_dir, s_piv, s_conf, s_trig, s_e1, s_e2, s_t0, s_t2,
                                    s_stop, s_cancel, s_div, cnt)
                    last_l = p
            elif last_h >= 0 and last_h < p:
                prev_same = last_l
                run_prev = prev_same
                cnt = _emit(1, p, last_h, prev_same, n, high, low, atr, rsi,
                            s_dir, s_piv, s_conf, s_trig, s_e1, s_e2, s_t0, s_t2,
                            s_stop, s_cancel, s_div, cnt)
                last_l = p
                last_type = -1
            elif last_l < 0:
                last_l = p
                last_type = -1
                run_prev = -1
    return cnt


@njit(cache=True)
def fib_sim_nb(ts, o, h, l, c, spread, comm_unit, lot_size, leverage, dual,
               tr_ent, tr_ext, tr_dir, tr_r):
    n = len(c)
    atr = _atr(h, l, c, 14)
    rsi = _rsi(c, 14)
    cap = n // 8 + 2048
    s_dir = np.zeros(cap, dtype=np.int8)
    s_piv = np.zeros(cap, dtype=np.int64)
    s_conf = np.zeros(cap, dtype=np.int64)
    s_trig = np.zeros(cap, dtype=np.int64)
    s_e1 = np.zeros(cap)
    s_e2 = np.zeros(cap)
    s_t0 = np.zeros(cap)
    s_t2 = np.zeros(cap)
    s_stop = np.zeros(cap)
    s_cancel = np.zeros(cap)
    s_div = np.zeros(cap, dtype=np.int8)
    nsig = _generate(h, l, c, atr, rsi, s_dir, s_piv, s_conf, s_trig,
                     s_e1, s_e2, s_t0, s_t2, s_stop, s_cancel, s_div)
    order = np.argsort(s_trig[:nsig], kind="mergesort")
    pos = 0
    sigp = 0
    dirv = 0
    e1v = e2v = t0v = t2v = stopv = 0.0
    units1 = units2 = units_open = 0.0
    entry2_pending = 0
    entry2_filled = 0
    partial_done = 0
    trade_pnl = 0.0
    last_swap_day = 0
    entry_t = 0
    ntr = 0
    max_tr = len(tr_ent)
    for bi in range(n):
        dnow = ts[bi] // 86400000
        if pos != 0 and dnow > last_swap_day and units_open > 0.0:
            days = dnow - last_swap_day
            trade_pnl -= units_open * o[bi] * SWAP_PER_DAY * days
            last_swap_day = dnow
        if pos != 0:
            just2 = 0
            if entry2_pending == 1:
                touched = h[bi] >= e2v if dirv == -1 else l[bi] <= e2v
                if touched:
                    trade_pnl -= spread * 0.5 * units2 + units2 * comm_unit * 0.5
                    units_open += units2
                    entry2_pending = 0
                    entry2_filled = 1
                    just2 = 1
            if just2 == 0 and units_open > 0.0:
                if entry2_filled == 0:
                    hit = l[bi] <= t0v if dirv == -1 else h[bi] >= t0v
                    if hit:
                        trade_pnl += dirv * (t0v - e1v) * units_open
                        trade_pnl -= spread * 0.5 * units_open + units_open * comm_unit * 0.5
                        units_open = 0.0
                elif dual == 0:
                    hit = l[bi] <= t2v if dirv == -1 else h[bi] >= t2v
                    if hit:
                        trade_pnl += dirv * (t2v - e1v) * units1
                        trade_pnl += dirv * (t2v - e2v) * units2
                        trade_pnl -= spread * 0.5 * units_open + units_open * comm_unit * 0.5
                        units_open = 0.0
                else:
                    if partial_done == 0:
                        hit = l[bi] <= t2v if dirv == -1 else h[bi] >= t2v
                        if hit:
                            q = units_open * 0.5
                            first = q if q < units1 else units1
                            rest = q - first
                            trade_pnl += dirv * (t2v - e1v) * first
                            if rest > 0.0:
                                trade_pnl += dirv * (t2v - e2v) * rest
                            trade_pnl -= spread * 0.5 * q + q * comm_unit * 0.5
                            units_open -= q
                            partial_done = 1
                    else:
                        hit = l[bi] <= e1v if dirv == -1 else h[bi] >= e1v
                        if hit:
                            trade_pnl += dirv * (e1v - e2v) * units_open
                            trade_pnl -= spread * 0.5 * units_open + units_open * comm_unit * 0.5
                            units_open = 0.0
            if units_open > 0.0:
                stop_px = e2v if (dual == 1 and entry2_filled == 1 and partial_done == 1) else stopv
                hit_stop = c[bi] >= stop_px if dirv == -1 else c[bi] <= stop_px
                if hit_stop or bi == n - 1:
                    first = units_open if units_open < units1 else units1
                    rest = units_open - first
                    trade_pnl += dirv * (c[bi] - e1v) * first
                    if rest > 0.0:
                        trade_pnl += dirv * (c[bi] - e2v) * rest
                    trade_pnl -= spread * 0.5 * units_open + units_open * comm_unit * 0.5
                    units_open = 0.0
            if units_open <= 1e-12:
                if ntr < max_tr:
                    tr_ent[ntr] = entry_t
                    tr_ext[ntr] = ts[bi]
                    tr_dir[ntr] = dirv
                    tr_r[ntr] = trade_pnl / RISK_BUDGET
                ntr += 1
                pos = 0
                units_open = 0.0
                trade_pnl = 0.0
        # signals on this bar
        while sigp < nsig and s_trig[order[sigp]] == bi:
            si = order[sigp]
            sigp += 1
            if pos == 0:
                dirv = int(s_dir[si])
                fill1 = max(s_e1[si], o[bi]) if dirv == -1 else min(s_e1[si], o[bi])
                stopd = abs(fill1 - s_stop[si])
                if stopd < spread:
                    stopd = spread
                if stopd <= 1e-12:
                    continue
                units1 = RISK_BUDGET / stopd
                if leverage > 0.0:
                    capu = (RISK_BUDGET * leverage) / max(fill1, 1e-12)
                    if units1 > capu:
                        units1 = capu
                if not (units1 > 0.0):
                    continue
                units2 = 2.0 * units1
                if leverage > 0.0:
                    cap2 = max(0.0, RISK_BUDGET * leverage - units1 * fill1) / max(s_e2[si], 1e-12)
                    if units2 > cap2:
                        units2 = cap2
                e1v = fill1
                e2v = s_e2[si]
                t0v = s_t0[si]
                t2v = s_t2[si]
                stopv = s_stop[si]
                pos = 1
                entry_t = ts[bi]
                units_open = units1
                entry2_pending = 1
                entry2_filled = 0
                partial_done = 0
                trade_pnl = -(spread * 0.5 * units1 + units1 * comm_unit * 0.5)
                last_swap_day = dnow
    return ntr


def fib_trades(bars, spec, dual=False):
    """Return list of trade dicts (entry_ts, exit_ts, dir, r) for V1/V4."""
    n = len(bars["close"])
    cap = max(16, n // 2 + 16)
    tr_ent = np.zeros(cap, dtype=np.int64)
    tr_ext = np.zeros(cap, dtype=np.int64)
    tr_dir = np.zeros(cap, dtype=np.int8)
    tr_r = np.zeros(cap, dtype=np.float64)
    spread = float(spec["spread"])
    lot = float(spec.get("lot_size") or 0.0)
    comm_rt = float(spec.get("commission_rt", 0.0))
    comm_unit = comm_rt / lot if lot > 0 else 0.0
    lev = float(spec.get("leverage") or 0.0)
    ntr = fib_sim_nb(
        np.ascontiguousarray(bars["ts"], dtype=np.int64),
        np.ascontiguousarray(bars["open"], dtype=np.float64),
        np.ascontiguousarray(bars["high"], dtype=np.float64),
        np.ascontiguousarray(bars["low"], dtype=np.float64),
        np.ascontiguousarray(bars["close"], dtype=np.float64),
        spread, comm_unit, lot, lev, 1 if dual else 0,
        tr_ent, tr_ext, tr_dir, tr_r)
    out = []
    for i in range(min(ntr, cap)):
        if tr_ent[i] > 0:
            out.append(dict(entry_ts=int(tr_ent[i]), exit_ts=int(tr_ext[i]),
                            dir=int(tr_dir[i]), r=float(tr_r[i])))
    return out
