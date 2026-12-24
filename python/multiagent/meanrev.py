"""Hummingbot-style mean-reversion module with inventory limits.

This is not a market-making bot.  It takes the inventory idea only: one
position at a time, no averaging down, a hard stop, a mean target and a
maximum holding time.  A session-anchored VWAP is not needed; the module uses
a 20-bar rolling SMA and z-score on the native timeframe.
"""
from __future__ import annotations

import numpy as np
from numba import njit


@njit(cache=True)
def _atr(h, l, c, length):
    n = len(c)
    out = np.empty(n)
    tr = np.empty(n)
    tr[0] = h[0] - l[0]
    for i in range(1, n):
        pc = c[i - 1]
        v = h[i] - l[i]
        a = abs(h[i] - pc)
        b = abs(l[i] - pc)
        if a > v:
            v = a
        if b > v:
            v = b
        tr[i] = v
    for i in range(n):
        if i < length:
            out[i] = tr[i]
        elif i == length:
            s = 0.0
            for j in range(1, length + 1):
                s += tr[j]
            out[i] = s / length
        else:
            out[i] = (out[i - 1] * (length - 1) + tr[i]) / length
    return out


@njit(cache=True)
def meanrev_nb(o, h, l, c, ts, day_start, day_end, spread, comm_unit,
               z_entry, stop_atr, max_hold, tr_ent, tr_ext, tr_dir, tr_r):
    n = len(c)
    atr = _atr(h, l, c, 14)
    nd = len(day_start)
    cnt = 0
    max_tr = len(tr_ent)
    for d in range(nd):
        ds = day_start[d]
        de = day_end[d]
        b = ds
        while b < de:
            if b < 21:
                b += 1
                continue
            # 20-bar SMA and population std ending at b-1
            s = 0.0
            s2 = 0.0
            k0 = b - 20
            for j in range(k0, b):
                s += c[j]
                s2 += c[j] * c[j]
            mean = s / 20.0
            var = s2 / 20.0 - mean * mean
            if var < 0.0:
                var = 0.0
            sd = var ** 0.5
            if sd <= 1e-12 or atr[b] <= 0.0:
                b += 1
                continue
            z = (c[b] - mean) / sd
            pos = 0
            if z <= -z_entry:
                pos = 1
            elif z >= z_entry:
                pos = -1
            if pos == 0:
                b += 1
                continue
            entry = c[b]
            stopd = stop_atr * atr[b]
            if stopd < spread:
                stopd = spread
            if pos == 1:
                stop = entry - stopd
            else:
                stop = entry + stopd
            target = mean
            eb = b
            xb = -1
            xpx = 0.0
            hold = 0
            k = b + 1
            while k < de:
                hold += 1
                if pos == 1:
                    if l[k] <= stop:
                        xb = k
                        xpx = stop
                        break
                    if h[k] >= target:
                        xb = k
                        xpx = target
                        break
                else:
                    if h[k] >= stop:
                        xb = k
                        xpx = stop
                        break
                    if l[k] <= target:
                        xb = k
                        xpx = target
                        break
                if hold >= max_hold:
                    xb = k
                    xpx = c[k]
                    break
                k += 1
            if xb < 0:
                xb = de - 1
                xpx = c[xb]
            r = (pos * (xpx - entry) - spread - comm_unit) / stopd
            if cnt < max_tr:
                tr_ent[cnt] = ts[eb]
                tr_ext[cnt] = ts[xb]
                tr_dir[cnt] = pos
                tr_r[cnt] = r
            cnt += 1
            b = xb + 1
    return cnt


def meanrev_trades(bars, spec, z_entry=1.5, stop_atr=2.0, max_hold=32):
    n = len(bars["close"])
    cap = max(64, n // 2 + 64)
    te = np.zeros(cap, dtype=np.int64)
    tx = np.zeros(cap, dtype=np.int64)
    td = np.zeros(cap, dtype=np.int8)
    tr = np.zeros(cap, dtype=np.float64)
    spread = float(spec["spread"])
    lot = float(spec.get("lot_size") or 0.0)
    comm_rt = float(spec.get("commission_rt", 0.0))
    comm_unit = comm_rt / lot if lot > 0 else 0.0
    cnt = meanrev_nb(
        np.ascontiguousarray(bars["open"], dtype=np.float64),
        np.ascontiguousarray(bars["high"], dtype=np.float64),
        np.ascontiguousarray(bars["low"], dtype=np.float64),
        np.ascontiguousarray(bars["close"], dtype=np.float64),
        np.ascontiguousarray(bars["ts"], dtype=np.int64),
        np.ascontiguousarray(bars["day_start"], dtype=np.int64),
        np.ascontiguousarray(bars["day_end"], dtype=np.int64),
        spread, comm_unit, float(z_entry), float(stop_atr), int(max_hold),
        te, tx, td, tr)
    out = []
    for i in range(min(cnt, cap)):
        out.append(dict(entry_ts=int(te[i]), exit_ts=int(tx[i]),
                        dir=int(td[i]), r=float(tr[i])))
    return out
