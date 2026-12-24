"""Numba kernels for the Topstep50K R3 trend-pullback Python port."""
from __future__ import annotations
import math
import numpy as np
from numba import njit, prange

INITIAL_EQUITY = 10_000.0


@njit(inline="always")
def snap_price(px, tick, mode):
    if tick <= 0.0:
        return px
    q = px / tick
    if mode < 0:
        n = math.floor(q + 1e-9)
    elif mode > 0:
        n = math.ceil(q - 1e-9)
    else:
        n = math.floor(q + 0.5)
    return n * tick


@njit(inline="always")
def filter_ok(fi, direction, cval, b, d, vwap, htf_buy, htf_sell,
              prev_ny_hi, prev_ny_lo, prev_london_hi, prev_london_lo,
              prev_asia_hi, prev_asia_lo, prev_day_hi, prev_day_lo,
              prev_day_close):
    if fi == 0:
        return True
    vw_ok = False
    if np.isfinite(vwap[b]):
        if direction == 1 and cval > vwap[b]:
            vw_ok = True
        elif direction == -1 and cval < vwap[b]:
            vw_ok = True
    if fi == 1 or fi == 10 or fi == 11 or fi == 12:
        if not vw_ok:
            return False
    h1_ok = True
    if fi == 2 or fi == 10 or fi == 11 or fi == 12:
        if direction == 1:
            h1_ok = htf_buy[0, b]
        else:
            h1_ok = htf_sell[0, b]
        if not h1_ok:
            return False
    if fi == 3:
        if direction == 1:
            if not htf_buy[1, b]:
                return False
        else:
            if not htf_sell[1, b]:
                return False
    if fi == 4:
        if direction == 1:
            if not htf_buy[2, b]:
                return False
        else:
            if not htf_sell[2, b]:
                return False
    if fi == 5 or fi == 11 or fi == 12:
        if direction == 1:
            lvl = prev_ny_hi[d]
            if not np.isfinite(lvl) or not (cval > lvl):
                return False
        else:
            lvl = prev_ny_lo[d]
            if not np.isfinite(lvl) or not (cval < lvl):
                return False
    if fi == 6:
        if direction == 1:
            lvl = prev_london_hi[d]
            if not np.isfinite(lvl) or not (cval > lvl):
                return False
        else:
            lvl = prev_london_lo[d]
            if not np.isfinite(lvl) or not (cval < lvl):
                return False
    if fi == 7:
        if direction == 1:
            lvl = prev_asia_hi[d]
            if not np.isfinite(lvl) or not (cval > lvl):
                return False
        else:
            lvl = prev_asia_lo[d]
            if not np.isfinite(lvl) or not (cval < lvl):
                return False
    if fi == 8 or fi == 12:
        if direction == 1:
            lvl = prev_day_hi[d]
            if not np.isfinite(lvl) or not (cval > lvl):
                return False
        else:
            lvl = prev_day_lo[d]
            if not np.isfinite(lvl) or not (cval < lvl):
                return False
    if fi == 9:
        lvl = prev_day_close[d]
        if not np.isfinite(lvl):
            return False
        if direction == 1 and not (cval > lvl):
            return False
        if direction == -1 and not (cval < lvl):
            return False
    return True


@njit(cache=True)
def sim_cfg(cfg, o, h, l, c, offsets, day_start, day_end, day_idx, rth_open,
            hi_cur, lo_cur, vwap, atr, ema, low_min, high_max, datr_prev,
            prev_ny_hi, prev_ny_lo, prev_london_hi, prev_london_lo,
            prev_asia_hi, prev_asia_lo, prev_day_hi, prev_day_lo, prev_day_close,
            htf_buy, htf_sell, short_day, exit_bar, exit_is_open,
            ema_lens, swing_ns,
            spread, slip, comm_unit, lot_size, lot_step, tick, leverage,
            risk_usd, max_contracts, cost_rt, daily_loss_stop, daily_profit_cap,
            d0, d1, period_days, collect,
            tr_day, tr_dir, tr_entry_bar, tr_exit_bar, tr_entry_px, tr_exit_px,
            tr_units, tr_qty, tr_sl_dist, tr_tp_dist, tr_tgt_dist, tr_pnl, tr_r,
            tr_equity, tr_exit_reason, tr_cost, tr_entry_raw, tr_sl_raw, tr_tp_raw,
            tr_risk_amt):
    trend_off = int(cfg[0])
    judge_mode = int(cfg[1])
    trend_k = cfg[2]
    range_pos = cfg[3]
    ema_idx = int(cfg[4])
    pb_tol = cfg[5]
    pb_ref = int(cfg[6])
    vwap_gate = int(cfg[7])
    cont_atr = cfg[8]
    stop_mode = int(cfg[9])
    swing_idx = int(cfg[10])
    stop_buf = cfg[11]
    atr_mult = cfg[12]
    min_stop_atr = cfg[13]
    max_stop_pts = cfg[14]
    rr = cfg[15]
    last_entry_off = int(cfg[16])
    flatten_idx = int(cfg[17])
    fi = int(cfg[18])
    md = int(cfg[19])
    sizing_mode = int(cfg[20])

    equity = INITIAL_EQUITY
    peak = INITIAL_EQUITY
    max_dd = 0.0
    n_tr = 0
    wins = 0
    losses = 0
    gp = 0.0
    gl = 0.0
    max_ls = 0
    cur_ls = 0
    max_daily = 0.0
    breach = 0

    for d in range(d0, d1):
        if short_day[d]:
            continue
        ds = day_start[d]
        de = day_end[d]
        if de - ds < 2:
            continue
        # ---- scan bars for the one entry allowed that day ----
        direction = 0
        judged = 0
        pulled = 0
        entry_b = -1
        entry_dir = 0
        r_open = rth_open[d]
        for b in range(ds, de):
            off = offsets[b]
            if off < 0:
                continue
            # flatten time is enforced by exit_bar; bars after flatten are not scanned
            if exit_bar[flatten_idx, d] >= 0 and b >= exit_bar[flatten_idx, d]:
                break
            if off < trend_off:
                continue
            if judged == 0 or judge_mode == 1:
                first = judged == 0
                judged = 1
                datr = datr_prev[d]
                rng = hi_cur[b] - lo_cur[b]
                nd = 0
                if (trend_k <= 0.0 or (np.isfinite(datr) and datr > 0.0)) and rng > 0.0:
                    mv = c[b] - r_open
                    pos = (c[b] - lo_cur[b]) / rng
                    if mv >= trend_k * datr and c[b] > vwap[b] and pos >= range_pos:
                        nd = 1
                    elif -mv >= trend_k * datr and c[b] < vwap[b] and (1.0 - pos) >= range_pos:
                        nd = -1
                if judge_mode == 1:
                    if nd != 0 and nd != direction:
                        direction = nd
                        pulled = 0
                else:
                    direction = nd
                if first and judge_mode == 0:
                    continue
            if direction == 0:
                continue
            a_val = atr[b]
            if b < 14 or not np.isfinite(a_val) or a_val <= 0.0:
                continue
            if pb_ref == 1:
                refp = vwap[b]
            else:
                refp = ema[ema_idx, b]
            if not np.isfinite(refp):
                continue
            if direction == 1 and l[b] <= refp + pb_tol * a_val:
                pulled = 1
            if direction == -1 and h[b] >= refp - pb_tol * a_val:
                pulled = 1
            if off >= last_entry_off or pulled == 0:
                continue
            if b <= 0:
                continue
            prev_h = h[b - 1]
            prev_l = l[b - 1]
            long_sig = (direction == 1 and c[b] > o[b] and
                        c[b] > prev_h + cont_atr * a_val and
                        (vwap_gate == 0 or c[b] > vwap[b]))
            short_sig = (direction == -1 and c[b] < o[b] and
                         c[b] < prev_l - cont_atr * a_val and
                         (vwap_gate == 0 or c[b] < vwap[b]))
            if not long_sig and not short_sig:
                continue
            entry_b = b
            entry_dir = direction
            break

        if entry_b < 0:
            continue
        if md != 0 and entry_dir != md:
            continue
        b = entry_b
        if not filter_ok(fi, entry_dir, c[b], b, d, vwap, htf_buy, htf_sell,
                         prev_ny_hi, prev_ny_lo, prev_london_hi, prev_london_lo,
                         prev_asia_hi, prev_asia_lo, prev_day_hi, prev_day_lo,
                         prev_day_close):
            continue

        a_val = atr[b]
        raw = c[b]
        if stop_mode == 1:
            dist = atr_mult * a_val
        elif entry_dir == 1:
            dist = raw - (low_min[swing_idx, b] - stop_buf * a_val)
        else:
            dist = (high_max[swing_idx, b] + stop_buf * a_val) - raw
        if not np.isfinite(dist) or dist <= 0.0:
            continue
        if dist < min_stop_atr * a_val:
            dist = min_stop_atr * a_val
        if max_stop_pts > 0.0 and dist > max_stop_pts:
            continue

        if entry_dir == 1:
            entry_px = raw + spread + slip
        else:
            entry_px = raw - slip
        if entry_px <= 0.0:
            continue
        per_contract = dist * lot_size + cost_rt
        if per_contract <= 0.0:
            continue
        if sizing_mode == 0:
            budget = risk_usd
        else:
            budget = equity * 0.01
        if budget > daily_loss_stop:
            budget = daily_loss_stop
        if budget <= 0.0:
            continue
        if sizing_mode == 0:
            qty_i = int(math.floor(budget / per_contract))
            if qty_i > max_contracts:
                qty_i = max_contracts
            lev_cap = int(math.floor(equity * leverage / entry_px / lot_size))
            if qty_i > lev_cap:
                qty_i = lev_cap
            if qty_i <= 0:
                continue
            qty_f = float(qty_i)
            units = qty_i * lot_size
        else:
            qty_f = budget / per_contract
            if qty_f > max_contracts:
                qty_f = max_contracts
            units = qty_f * lot_size
            cap_units = equity * leverage / entry_px
            if units > cap_units:
                units = cap_units
            if lot_step > 0.0:
                units = math.floor(units / lot_step) * lot_step
            qty_f = units / lot_size if lot_size > 0.0 else 0.0
            if qty_f <= 0.0 or units <= 0.0:
                continue
        tgt = rr * dist
        room = daily_profit_cap
        max_tgt = room / units + tick
        if max_tgt < tgt:
            tgt = max_tgt
        if tgt < 0.25 * dist:
            continue
        if entry_dir == 1:
            sl_raw = snap_price(raw - dist, tick, -1)
            tp_raw = snap_price(raw + tgt, tick, 0)
        else:
            sl_raw = snap_price(raw + dist, tick, 1)
            tp_raw = snap_price(raw - tgt, tick, 0)
        xb = exit_bar[flatten_idx, d]
        if xb < 0 or xb <= b:
            continue
        exited = 0
        exit_i = xb
        exit_reason = 3
        exit_px = 0.0
        pnl = 0.0
        if entry_dir == 1:
            for i in range(b + 1, xb):
                if l[i] <= sl_raw:
                    fill = o[i] if o[i] < sl_raw else sl_raw
                    exit_px = fill - slip
                    pnl = (exit_px - entry_px) * units
                    exit_i = i
                    exit_reason = 1
                    exited = 1
                    break
                elif h[i] >= tp_raw:
                    fill = o[i] if o[i] > tp_raw else tp_raw
                    exit_px = fill - slip
                    pnl = (exit_px - entry_px) * units
                    exit_i = i
                    exit_reason = 2
                    exited = 1
                    break
            if exited == 0:
                raw_exit = o[xb] if exit_is_open[flatten_idx, d] == 1 else c[xb]
                exit_px = raw_exit - slip
                pnl = (exit_px - entry_px) * units
        else:
            for i in range(b + 1, xb):
                if h[i] >= sl_raw - spread:
                    fill = o[i] + spread
                    if fill < sl_raw:
                        fill = sl_raw
                    exit_px = fill + slip
                    pnl = (entry_px - exit_px) * units
                    exit_i = i
                    exit_reason = 1
                    exited = 1
                    break
                elif l[i] <= tp_raw - spread:
                    fill = o[i] + spread
                    if fill > tp_raw:
                        fill = tp_raw
                    exit_px = fill + slip
                    pnl = (entry_px - exit_px) * units
                    exit_i = i
                    exit_reason = 2
                    exited = 1
                    break
            if exited == 0:
                raw_exit = o[xb] if exit_is_open[flatten_idx, d] == 1 else c[xb]
                exit_px = raw_exit + spread + slip
                pnl = (entry_px - exit_px) * units
        cost = units * (spread + 2.0 * slip + comm_unit)
        pnl = pnl - units * comm_unit

        eq_before = equity
        equity += pnl
        if equity > peak:
            peak = equity
        if peak > 0.0:
            dd = (peak - equity) / peak
            if dd > max_dd:
                max_dd = dd
        if pnl < 0.0 and eq_before > 0.0:
            dl = -pnl / eq_before * 100.0
            if dl > max_daily:
                max_daily = dl
            if dl >= 5.0:
                breach += 1
        n_tr += 1
        if pnl > 0.0:
            wins += 1
            gp += pnl
            cur_ls = 0
        elif pnl < 0.0:
            losses += 1
            gl -= pnl
            cur_ls += 1
            if cur_ls > max_ls:
                max_ls = cur_ls
        else:
            cur_ls = 0
        if collect == 1 and n_tr <= len(tr_day):
            k = n_tr - 1
            tr_day[k] = day_idx[b]
            tr_dir[k] = entry_dir
            tr_entry_bar[k] = b
            tr_exit_bar[k] = exit_i
            tr_entry_px[k] = entry_px
            tr_exit_px[k] = exit_px
            tr_units[k] = units
            tr_qty[k] = qty_f
            tr_sl_dist[k] = dist
            tr_tp_dist[k] = tgt
            tr_tgt_dist[k] = tgt
            tr_pnl[k] = pnl
            tr_r[k] = pnl / (units * dist) if units * dist > 0.0 else 0.0
            tr_equity[k] = equity
            tr_exit_reason[k] = exit_reason
            tr_cost[k] = cost
            tr_entry_raw[k] = raw
            tr_sl_raw[k] = sl_raw
            tr_tp_raw[k] = tp_raw
            tr_risk_amt[k] = budget
        if equity <= 0.0:
            break

    final_eq = equity if equity > 0.0 else 0.0
    net_pct = (final_eq / INITIAL_EQUITY - 1.0) * 100.0
    net_usd = final_eq - INITIAL_EQUITY
    wr = wins / n_tr * 100.0 if n_tr > 0 else 0.0
    if gl > 0.0:
        pf = gp / gl
    else:
        pf = 1.0e12 if gp > 0.0 else 0.0
    return (final_eq, net_pct, net_usd, float(n_tr), float(wins), float(losses),
            wr, pf, max_dd * 100.0, gp, gl, max_daily, float(breach),
            net_usd / period_days if period_days > 0 else 0.0,
            net_usd / n_tr if n_tr > 0 else 0.0, float(max_ls))


@njit(cache=True, parallel=True)
def evaluate_grid_nb(cfg_mat, o, h, l, c, offsets, day_start, day_end, day_idx, rth_open,
                     hi_cur, lo_cur, vwap, atr, ema, low_min, high_max, datr_prev,
                     prev_ny_hi, prev_ny_lo, prev_london_hi, prev_london_lo,
                     prev_asia_hi, prev_asia_lo, prev_day_hi, prev_day_lo, prev_day_close,
                     htf_buy, htf_sell, short_day, exit_bar, exit_is_open,
                     ema_lens, swing_ns,
                     spread, slip, comm_unit, lot_size, lot_step, tick, leverage,
                     risk_usd, max_contracts, cost_rt, daily_loss_stop, daily_profit_cap,
                     d0, d1, period_days):
    m = cfg_mat.shape[0]
    out = np.zeros((m, 16), dtype=np.float64)
    dummy_i = np.zeros(1, dtype=np.int64)
    dummy_f = np.zeros(1, dtype=np.float64)
    for k in prange(m):
        res = sim_cfg(cfg_mat[k], o, h, l, c, offsets, day_start, day_end, day_idx, rth_open,
                      hi_cur, lo_cur, vwap, atr, ema, low_min, high_max, datr_prev,
                      prev_ny_hi, prev_ny_lo, prev_london_hi, prev_london_lo,
                      prev_asia_hi, prev_asia_lo, prev_day_hi, prev_day_lo, prev_day_close,
                      htf_buy, htf_sell, short_day, exit_bar, exit_is_open,
                      ema_lens, swing_ns,
                      spread, slip, comm_unit, lot_size, lot_step, tick, leverage,
                      risk_usd, max_contracts, cost_rt, daily_loss_stop, daily_profit_cap,
                      d0, d1, period_days, 0,
                      dummy_i, dummy_i, dummy_i, dummy_i, dummy_f, dummy_f,
                      dummy_f, dummy_i, dummy_f, dummy_f, dummy_f, dummy_f, dummy_f,
                      dummy_f, dummy_i, dummy_f, dummy_f, dummy_f, dummy_f, dummy_f)
        for j in range(16):
            out[k, j] = res[j]
    return out


@njit(cache=True)
def prep_bars_nb(ts, o, h, l, c, day_start, day_end, day_open_ms, ema_lens, swing_ns):
    n_bars = len(c)
    n_days = len(day_start)
    day_idx = np.zeros(n_bars, dtype=np.int64)
    offsets = np.zeros(n_bars, dtype=np.int64)
    rth_open = np.zeros(n_days, dtype=np.float64)
    hi_cur = np.empty(n_bars, dtype=np.float64)
    lo_cur = np.empty(n_bars, dtype=np.float64)
    vwap = np.empty(n_bars, dtype=np.float64)
    for d in range(n_days):
        a = day_start[d]
        b = day_end[d]
        if b <= a:
            continue
        rth_open[d] = o[a]
        open_ms = day_open_ms[d]
        run_hi = -1.0e300
        run_lo = 1.0e300
        run_tp = 0.0
        for k in range(a, b):
            day_idx[k] = d
            offsets[k] = (ts[k] - open_ms) // 60000
            if h[k] > run_hi:
                run_hi = h[k]
            if l[k] < run_lo:
                run_lo = l[k]
            hi_cur[k] = run_hi
            lo_cur[k] = run_lo
            run_tp += (h[k] + l[k] + c[k]) / 3.0
            vwap[k] = run_tp / (k - a + 1)
    n_ema = len(ema_lens)
    ema = np.empty((n_ema, n_bars), dtype=np.float64)
    for j in range(n_ema):
        period = int(ema_lens[j])
        alpha = 2.0 / (period + 1.0)
        ema[j, 0] = c[0]
        for i in range(1, n_bars):
            ema[j, i] = alpha * c[i] + (1.0 - alpha) * ema[j, i - 1]
        for i in range(min(period, n_bars)):
            ema[j, i] = np.nan
    n_sw = len(swing_ns)
    low_min = np.empty((n_sw, n_bars), dtype=np.float64)
    high_max = np.empty((n_sw, n_bars), dtype=np.float64)
    for j in range(n_sw):
        n = int(swing_ns[j])
        for i in range(n_bars):
            a = i - n + 1
            if a < 0:
                a = 0
            lo = l[a]
            hi = h[a]
            for k in range(a + 1, i + 1):
                if l[k] < lo:
                    lo = l[k]
                if h[k] > hi:
                    hi = h[k]
            low_min[j, i] = lo
            high_max[j, i] = hi
    tr = np.empty(n_bars, dtype=np.float64)
    tr[0] = h[0] - l[0]
    for i in range(1, n_bars):
        pc = c[i - 1]
        tr[i] = max(h[i] - l[i], abs(h[i] - pc), abs(l[i] - pc))
    atr = np.empty(n_bars, dtype=np.float64)
    atr[0] = tr[0]
    run = tr[0]
    for i in range(1, n_bars):
        if i < 14:
            run += tr[i]
            atr[i] = run / (i + 1)
        else:
            atr[i] = (atr[i - 1] * 13.0 + tr[i]) / 14.0
    for i in range(min(14, n_bars)):
        atr[i] = np.nan
    return day_idx, offsets, rth_open, hi_cur, lo_cur, vwap, ema, low_min, high_max, atr
