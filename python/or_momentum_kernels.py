"""Numba kernels for the Opening Range MOMENTUM engine."""
from __future__ import annotations
import math
import numpy as np
from numba import njit, prange

INITIAL_EQUITY = 10_000.0


@njit(cache=True)
def precompute_signals_numba(ts, o, h, l, c, day_start, day_end, day_open_ms,
                             range_mins, wb_vals, wr_vals, retest_vals, atr):
    n_range = len(range_mins)
    n_wb = len(wb_vals)
    n_wr = len(wr_vals)
    n_rt = len(retest_vals)
    n_sig = n_range * n_wb * n_wr * n_rt
    n_days = len(day_start)
    has_off = 0
    has_on = 0
    for k in range(n_rt):
        if retest_vals[k] == 0:
            has_off = 1
        if retest_vals[k] == 1:
            has_on = 1
    target_n = n_wb * n_wr * (has_off + has_on)
    s_bar = np.full((n_sig, n_days), -1, dtype=np.int64)
    s_dir = np.zeros((n_sig, n_days), dtype=np.int64)
    s_line = np.full((n_sig, n_days), np.nan, dtype=np.float64)
    s_inv = np.full((n_sig, n_days), np.nan, dtype=np.float64)
    s_raw = np.full((n_sig, n_days), np.nan, dtype=np.float64)
    s_atr = np.full((n_sig, n_days), np.nan, dtype=np.float64)

    for ri in range(n_range):
        dur_ms = range_mins[ri] * 60000
        for d in range(n_days):
            ds = day_start[d]
            de = day_end[d]
            if de - ds < 1:
                continue
            r0 = day_open_ms[d]
            rend = r0 + dur_ms
            first = -1
            last = -1
            for b in range(ds, de):
                if ts[b] >= r0 and ts[b] < rend:
                    if first < 0:
                        first = b
                    last = b
                elif ts[b] >= rend:
                    break
            if first < 0 or last < first:
                continue
            # A range needs at least two TF bars so an opposite-colour key
            # candle can exist (e.g. 5m range on 5m/15m cells).
            if last == first and last + 1 < de:
                last = last + 1
            bullish = c[last] > o[first]
            key = -1
            if bullish:
                best = -1.0e300
                for b in range(first, last + 1):
                    if c[b] < o[b] and h[b] > best:
                        best = h[b]
                        key = b
                if key < 0:
                    continue
                direction = 1
                line = h[key]
                inv = l[key]
            else:
                best = 1.0e300
                for b in range(first, last + 1):
                    if c[b] > o[b] and l[b] < best:
                        best = l[b]
                        key = b
                if key < 0:
                    continue
                direction = -1
                line = l[key]
                inv = h[key]

            # Breakout dot: first same-direction close beyond line before invalidation.
            brk = -1
            for b in range(last + 1, de):
                if direction == 1:
                    if c[b] < inv:
                        break
                    if c[b] > line:
                        brk = b
                        break
                else:
                    if c[b] > inv:
                        break
                    if c[b] < line:
                        brk = b
                        break
            if brk < 0:
                continue

            found = np.zeros((n_wb, n_wr, 2), dtype=np.uint8)
            n_found = 0
            retest_seen = 0
            for b in range(brk, de):
                if b > brk:
                    if direction == 1 and l[b] <= line:
                        retest_seen = 1
                    if direction == -1 and h[b] >= line:
                        retest_seen = 1
                if direction == 1 and c[b] < inv:
                    break
                if direction == -1 and c[b] > inv:
                    break
                op = o[b]
                cls = c[b]
                hi = h[b]
                lo = l[b]
                body = abs(cls - op)
                if body <= 0.0:
                    continue
                if direction == 1:
                    if not (cls > line):
                        continue
                    rej = min(op, cls) - lo
                    opp = hi - max(op, cls)
                else:
                    if not (cls < line):
                        continue
                    rej = hi - max(op, cls)
                    opp = min(op, cls) - lo
                for wi in range(n_wb):
                    wb = wb_vals[wi]
                    for wj in range(n_wr):
                        wr = wr_vals[wj]
                        cond = (rej >= wb * body and rej >= wr * opp)
                        if not cond:
                            continue
                        # retest off: entry can be the breakout bar or later
                        if has_off == 1 and found[wi, wj, 0] == 0:
                            for k in range(n_rt):
                                if retest_vals[k] == 0:
                                    sig = (((ri * n_wb + wi) * n_wr + wj) * n_rt + k)
                                    s_bar[sig, d] = b
                                    s_dir[sig, d] = direction
                                    s_line[sig, d] = line
                                    s_inv[sig, d] = inv
                                    s_raw[sig, d] = cls
                                    s_atr[sig, d] = atr[b]
                                    found[wi, wj, 0] = 1
                                    n_found += 1
                                    break
                        if has_on == 1 and retest_seen == 1 and found[wi, wj, 1] == 0:
                            for k in range(n_rt):
                                if retest_vals[k] == 1:
                                    sig = (((ri * n_wb + wi) * n_wr + wj) * n_rt + k)
                                    s_bar[sig, d] = b
                                    s_dir[sig, d] = direction
                                    s_line[sig, d] = line
                                    s_inv[sig, d] = inv
                                    s_raw[sig, d] = cls
                                    s_atr[sig, d] = atr[b]
                                    found[wi, wj, 1] = 1
                                    n_found += 1
                                    break
                if n_found >= target_n:
                    break
    return s_bar, s_dir, s_line, s_inv, s_raw, s_atr


@njit(cache=True)
def filter_pass_numba(sig_bar, sig_dir, sig_raw, n_days,
                      vwap_prev, htf_buy, htf_sell,
                      prev_ny_hi, prev_ny_lo, prev_london_hi, prev_london_lo,
                      prev_asia_hi, prev_asia_lo, prev_day_hi, prev_day_lo,
                      prev_day_close):
    n_sig = sig_bar.shape[0]
    n_filter = 13
    out = np.zeros((n_sig, n_filter, n_days), dtype=np.uint8)
    for sig in range(n_sig):
        for d in range(n_days):
            b = sig_bar[sig, d]
            if b < 0:
                continue
            dr = sig_dir[sig, d]
            raw = sig_raw[sig, d]
            vw_ok = 0
            vw = vwap_prev[b]
            if np.isfinite(vw):
                if dr == 1 and raw > vw:
                    vw_ok = 1
                elif dr == -1 and raw < vw:
                    vw_ok = 1
            h1_ok = 0
            if dr == 1 and htf_buy[0, b]:
                h1_ok = 1
            elif dr == -1 and htf_sell[0, b]:
                h1_ok = 1
            h2_ok = 0
            if dr == 1 and htf_buy[1, b]:
                h2_ok = 1
            elif dr == -1 and htf_sell[1, b]:
                h2_ok = 1
            h3_ok = 0
            if dr == 1 and htf_buy[2, b]:
                h3_ok = 1
            elif dr == -1 and htf_sell[2, b]:
                h3_ok = 1
            ny_ok = 0
            if dr == 1:
                lvl = prev_ny_hi[d]
                if np.isfinite(lvl) and raw > lvl:
                    ny_ok = 1
            else:
                lvl = prev_ny_lo[d]
                if np.isfinite(lvl) and raw < lvl:
                    ny_ok = 1
            lo_ok = 0
            if dr == 1:
                lvl = prev_london_hi[d]
                if np.isfinite(lvl) and raw > lvl:
                    lo_ok = 1
            else:
                lvl = prev_london_lo[d]
                if np.isfinite(lvl) and raw < lvl:
                    lo_ok = 1
            as_ok = 0
            if dr == 1:
                lvl = prev_asia_hi[d]
                if np.isfinite(lvl) and raw > lvl:
                    as_ok = 1
            else:
                lvl = prev_asia_lo[d]
                if np.isfinite(lvl) and raw < lvl:
                    as_ok = 1
            dh_ok = 0
            if dr == 1:
                lvl = prev_day_hi[d]
                if np.isfinite(lvl) and raw > lvl:
                    dh_ok = 1
            else:
                lvl = prev_day_lo[d]
                if np.isfinite(lvl) and raw < lvl:
                    dh_ok = 1
            dc_ok = 0
            lvl = prev_day_close[d]
            if np.isfinite(lvl):
                if dr == 1 and raw > lvl:
                    dc_ok = 1
                elif dr == -1 and raw < lvl:
                    dc_ok = 1
            out[sig, 0, d] = 1
            out[sig, 1, d] = vw_ok
            out[sig, 2, d] = h1_ok
            out[sig, 3, d] = h2_ok
            out[sig, 4, d] = h3_ok
            out[sig, 5, d] = ny_ok
            out[sig, 6, d] = lo_ok
            out[sig, 7, d] = as_ok
            out[sig, 8, d] = dh_ok
            out[sig, 9, d] = dc_ok
            out[sig, 10, d] = 1 if (vw_ok and h1_ok) else 0
            out[sig, 11, d] = 1 if (vw_ok and h1_ok and ny_ok) else 0
            out[sig, 12, d] = 1 if (vw_ok and h1_ok and ny_ok and dh_ok) else 0
    return out


# The exit kernel below takes lot_size explicitly; kept separate to keep args clear.
@njit(cache=True)
def precompute_exit_pnl_numba2(sig_bar, sig_dir, sig_raw, sig_atr,
                               o, h, l, c, exit_bar, exit_is_open,
                               atr_mults, rr_vals, spread, slip, comm_unit,
                               lot_size, lot_step, leverage, fixed_contracts,
                               n_days):
    n_sig = sig_bar.shape[0]
    n_atr = len(atr_mults)
    n_rr = len(rr_vals)
    n_exit = exit_bar.shape[0]
    n_cfg = n_sig * n_atr * n_rr * n_exit
    pnl = np.full((n_cfg, n_days), np.nan, dtype=np.float64)
    unit_pnl = np.full((n_cfg, n_days), np.nan, dtype=np.float64)
    for sig in range(n_sig):
        for ai in range(n_atr):
            am = atr_mults[ai]
            for ri in range(n_rr):
                rr = rr_vals[ri]
                base = ((sig * n_atr + ai) * n_rr + ri) * n_exit
                for d in range(n_days):
                    b = sig_bar[sig, d]
                    if b < 0:
                        continue
                    a = sig_atr[sig, d]
                    if not np.isfinite(a) or a <= 0.0:
                        continue
                    direction = sig_dir[sig, d]
                    raw = sig_raw[sig, d]
                    sl_dist = a * am
                    if sl_dist <= 0.0:
                        continue
                    xb_max = exit_bar[0, d]
                    if xb_max <= b:
                        continue
                    if direction == 1:
                        entry_px = raw + spread + slip
                    else:
                        entry_px = raw - slip
                    if entry_px <= 0.0:
                        continue
                    units = fixed_contracts * lot_size
                    cap = INITIAL_EQUITY * leverage / entry_px
                    if units > cap:
                        units = cap
                    if lot_step > 0.0:
                        units = math.floor(units / lot_step) * lot_step
                    if units <= 0.0:
                        continue
                    tp_dist = rr * sl_dist
                    # Scan once for the stop/target hit up to the latest exit bar.
                    hit_bar = -1
                    hit_pnl = 0.0
                    if direction == 1:
                        stop_px = entry_px - sl_dist
                        tgt_px = entry_px + tp_dist
                        for i in range(b + 1, xb_max):
                            if l[i] <= stop_px:
                                fill = o[i] if o[i] < stop_px else stop_px
                                exit_px = fill - slip
                                hit_pnl = (exit_px - entry_px) * units - units * comm_unit
                                hit_bar = i
                                break
                            elif h[i] >= tgt_px:
                                fill = o[i] if o[i] > tgt_px else tgt_px
                                exit_px = fill - slip
                                hit_pnl = (exit_px - entry_px) * units - units * comm_unit
                                hit_bar = i
                                break
                    else:
                        stop_ask = entry_px + sl_dist
                        tgt_ask = entry_px - tp_dist
                        for i in range(b + 1, xb_max):
                            if h[i] >= stop_ask - spread:
                                open_ask = o[i] + spread
                                fill = open_ask if open_ask > stop_ask else stop_ask
                                exit_px = fill + slip
                                hit_pnl = (entry_px - exit_px) * units - units * comm_unit
                                hit_bar = i
                                break
                            elif l[i] <= tgt_ask - spread:
                                open_ask = o[i] + spread
                                fill = open_ask if open_ask < tgt_ask else tgt_ask
                                exit_px = fill - slip
                                hit_pnl = (entry_px - exit_px) * units - units * comm_unit
                                hit_bar = i
                                break
                    for xi in range(n_exit):
                        xb = exit_bar[xi, d]
                        if xb <= b:
                            continue
                        if hit_bar >= 0 and hit_bar < xb:
                            vv = hit_pnl
                        else:
                            if exit_is_open[xi, d] == 1:
                                raw_exit = o[xb]
                            else:
                                raw_exit = c[xb]
                            if direction == 1:
                                exit_px = raw_exit - slip
                                vv = (exit_px - entry_px) * units - units * comm_unit
                            else:
                                exit_px = raw_exit + spread + slip
                                vv = (entry_px - exit_px) * units - units * comm_unit
                        pnl[base + xi, d] = vv
                        unit_pnl[base + xi, d] = vv / units if units > 0.0 else 0.0
    return pnl, unit_pnl


@njit(cache=True, parallel=True)
def evaluate_grid_nb(sig_arr, atr_arr, rr_arr, exit_arr, filter_arr, mode_arr, sizing_arr,
                     d0, d1, period_days,
                     pnl, unit_pnl, sig_dir, sig_atr, sig_raw, filter_pass,
                     n_atr, n_rr, n_exit, n_filter, init_equity,
                     atr_mults, spread, slip, comm_unit, lot_step, leverage):
    m = len(sig_arr)
    out = np.zeros((m, 16), dtype=np.float64)
    for k in prange(m):
        sig = sig_arr[k]
        exit_idx = (((sig * n_atr + atr_arr[k]) * n_rr + rr_arr[k]) * n_exit + exit_arr[k])
        fi = filter_arr[k]
        md = mode_arr[k]
        sz = sizing_arr[k]
        am = atr_mults[atr_arr[k]]
        equity = init_equity
        peak = init_equity
        max_dd = 0.0
        max_daily = 0.0
        breach = 0
        n_tr = 0
        wins = 0
        losses = 0
        gp = 0.0
        gl = 0.0
        max_ls = 0
        cur_ls = 0
        for d in range(d0, d1):
            if filter_pass[sig, fi, d] == 0:
                continue
            if md != 0 and sig_dir[sig, d] != md:
                continue
            if sz == 0:
                v = pnl[exit_idx, d]
                if not np.isfinite(v):
                    continue
            else:
                up = unit_pnl[exit_idx, d]
                if not np.isfinite(up):
                    continue
                a = sig_atr[sig, d]
                raw = sig_raw[sig, d]
                if not np.isfinite(a) or a <= 0.0:
                    continue
                sl_dist = a * am
                if sl_dist <= 0.0:
                    continue
                direction = sig_dir[sig, d]
                if direction == 1:
                    entry_px = raw + spread + slip
                else:
                    entry_px = raw - slip
                if entry_px <= 0.0:
                    continue
                planned = equity * 0.01
                risk_unit = sl_dist + slip
                if risk_unit <= 0.0:
                    continue
                units = planned / risk_unit
                cap = equity * leverage / entry_px if entry_px > 0.0 else 0.0
                if cap > 0.0 and units > cap:
                    units = cap
                if lot_step > 0.0:
                    units = math.floor(units / lot_step) * lot_step
                if units <= 0.0:
                    continue
                v = units * up
            eq_before = equity
            equity += v
            if equity > peak:
                peak = equity
            if peak > 0.0:
                dd = (peak - equity) / peak
                if dd > max_dd:
                    max_dd = dd
            if v < 0.0 and eq_before > 0.0:
                dl = -v / eq_before * 100.0
                if dl > max_daily:
                    max_daily = dl
                if dl >= 5.0:
                    breach += 1
            n_tr += 1
            if v > 0.0:
                wins += 1
                gp += v
                cur_ls = 0
            elif v < 0.0:
                losses += 1
                gl -= v
                cur_ls += 1
                if cur_ls > max_ls:
                    max_ls = cur_ls
            else:
                cur_ls = 0
            if equity <= 0.0:
                break
        final_eq = equity if equity > 0.0 else 0.0
        net_pct = (final_eq / init_equity - 1.0) * 100.0
        net_usd = final_eq - init_equity
        wr = wins / n_tr * 100.0 if n_tr > 0 else 0.0
        if gl > 0.0:
            pf = gp / gl
        else:
            pf = 1.0e12 if gp > 0.0 else 0.0
        out[k, 0] = final_eq
        out[k, 1] = net_pct
        out[k, 2] = net_usd
        out[k, 3] = n_tr
        out[k, 4] = wins
        out[k, 5] = losses
        out[k, 6] = wr
        out[k, 7] = pf
        out[k, 8] = max_dd * 100.0
        out[k, 9] = gp
        out[k, 10] = gl
        out[k, 11] = max_daily
        out[k, 12] = breach
        out[k, 13] = net_usd / period_days if period_days > 0 else 0.0
        out[k, 14] = net_usd / n_tr if n_tr > 0 else 0.0
        out[k, 15] = max_ls
    return out


