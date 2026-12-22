"""Numba simulator for Pro BTB / Micro MAP event tables."""
import numpy as np
from numba import njit

INITIAL_EQUITY = 10_000.0
SWAP_PER_DAY = 0.00015
DAY_MS = 86_400_000


@njit(cache=True)
def sim_events(o, h, l, c, ts, tf_ms, spread, comm_rt, lot_size, leverage, risk_pct,
               split_ms, month_arr, day_arr,
               ev_bar, ev_dir, ev_entry, ev_stop, ev_risk, ev_kind, ev_hlevel,
               ev_pin, ev_push3, ev_in_be, ev_zone_sig, ev_struct, ev_mtr,
               ev_spike, ev_trend_ema, ev_trend_strict, n_ev,
               entry_mode, zone_req, trend_mode, struct_req, mtr_req, spike_min,
               session_mode, max_trades_day, risk_mode, target_mode,
               monthly_eq, tr_ent, tr_ext, tr_r, want_trades):
    n = len(c)
    for k in range(60):
        monthly_eq[k] = -1.0
    cash = INITIAL_EQUITY
    peak = INITIAL_EQUITY
    max_dd = 0.0
    prev_mark = INITIAL_EQUITY
    eq_split = -1.0
    n_tr = 0
    wins = 0
    losses = 0
    gp = 0.0
    gl = 0.0
    sum_r = 0.0
    is_r = 0.0
    oos_r = 0.0
    is_tr = 0
    oos_tr = 0
    cur_m = month_arr[0] if n > 0 else 0
    last_exit = -1
    half_spread = spread * 0.5
    half_comm = comm_rt * 0.5
    cur_day = -1
    cur_week = -1
    day_eq0 = cash
    week_eq0 = cash
    day_trades = 0
    day_losses = 0

    for e in range(n_ev):
        b = ev_bar[e]
        # entry-mode selection on event type
        if entry_mode == 1 and ev_kind[e] != 0:
            continue
        if entry_mode == 2 and ev_kind[e] != 1:
            continue
        if entry_mode == 3 and ev_kind[e] != 2:
            continue
        if entry_mode == 4 and (ev_kind[e] != 2 or ev_pin[e] != 1):
            continue
        if entry_mode == 5 and (ev_kind[e] != 2 or ev_pin[e] != 0):
            continue
        if zone_req == 1 and ev_in_be[e] == 0:
            continue
        if ev_zone_sig[e] == 0:
            continue
        if trend_mode == 1 and ev_trend_ema[e] == 0:
            continue
        if trend_mode == 2 and ev_trend_strict[e] == 0:
            continue
        if struct_req == 1 and ev_struct[e] == 0:
            continue
        if mtr_req == 1 and ev_mtr[e] == 0:
            continue
        if spike_min > 0.0 and ev_spike[e] < spike_min:
            continue
        T = ts[b] + tf_ms
        mod = (T % DAY_MS) // 60000
        dow = ((T // DAY_MS) + 4) % 7
        if session_mode != 0:
            if session_mode == 1:  # Plan 1: 10:30-13:30, 16:00-18:30 Iran = 07:00-10:00, 12:30-15:00 UTC
                if not (((mod >= 420 and mod < 600)) or (mod >= 750 and mod < 900)):
                    continue
            elif session_mode == 2:  # Plan 2: 10-12, 16-18 Iran = 06:30-08:30, 12:30-14:30 UTC
                if not (((mod >= 390 and mod < 510)) or (mod >= 750 and mod < 870)):
                    continue
            elif session_mode == 3:  # Plan 2 with +/-30 min half-hour windows
                if not (((mod >= 360 and mod < 540)) or (mod >= 720 and mod < 900)):
                    continue
            elif session_mode == 4:  # London 07-16 UTC
                if mod < 420 or mod >= 960:
                    continue
            elif session_mode == 5:  # NY open 13:30-17:00 UTC
                if mod < 810 or mod >= 1020:
                    continue
            elif session_mode == 6:  # NY afternoon 17:00-21:00 UTC
                if mod < 1020 or mod >= 1260:
                    continue
            elif session_mode == 7:  # skip Asia
                if mod < 420:
                    continue
            elif session_mode == 8:  # skip Friday
                if dow == 5:
                    continue
            elif session_mode == 9:  # skip Monday
                if dow == 1:
                    continue
        if b < last_exit:
            continue
        if cash <= 0.05 * INITIAL_EQUITY:
            break
        d = ev_dir[e]
        entry_px = ev_entry[e]
        dist = ev_risk[e]
        if dist < spread:
            dist = spread
        eq_before = cash
        bday = day_arr[b]
        bweek = bday // 7
        # day / week resets for risk controls
        if bday != cur_day:
            cur_day = bday
            day_eq0 = cash
            day_trades = 0
            day_losses = 0
        if bweek != cur_week:
            cur_week = bweek
            week_eq0 = cash
        day_pct = (cash - day_eq0) / day_eq0 * 100.0 if day_eq0 > 0.0 else 0.0
        week_pct = (cash - week_eq0) / week_eq0 * 100.0 if week_eq0 > 0.0 else 0.0
        if max_trades_day > 0 and day_trades >= max_trades_day:
            continue
        if risk_mode == 1:
            if day_losses >= 2 or day_pct <= -1.0 or day_pct >= 1.5 or week_pct <= -3.0 or week_pct >= 4.0:
                continue
        elif risk_mode == 2:
            if day_pct <= -3.0 or day_pct >= 4.0 or week_pct <= -6.0 or week_pct >= 8.0:
                continue
        mb = month_arr[b]
        while cur_m < mb:
            monthly_eq[cur_m] = eq_before
            cur_m += 1
        if eq_split < 0.0 and T >= split_ms:
            eq_split = eq_before
        units = eq_before * risk_pct / dist
        if leverage > 0.0:
            cap_u = eq_before * leverage / entry_px
            if units > cap_u:
                units = cap_u
        if units <= 0.0:
            continue
        ec = half_spread * units
        if lot_size > 0.0:
            ec += (units / lot_size) * half_comm
        cash -= ec
        trade_pnl = -ec
        mark = cash
        prev_mark = mark
        if mark > peak:
            peak = mark
        if peak > 0.0:
            ddx = (peak - mark) / peak
            if ddx > max_dd:
                max_dd = ddx
        units_orig = units
        units_rem = units
        risk_d = units_orig * dist
        stop_px = ev_stop[e]
        entry = entry_px
        # target setup
        half = 0
        tgt1 = entry
        tgt2 = entry
        if target_mode == 0:
            tgt2 = entry + d * 3.0 * dist
        elif target_mode == 1:
            half = 1
            tgt1 = entry + d * 2.0 * dist
            tgt2 = entry + d * 3.0 * dist
        elif target_mode == 2:
            tgt2 = entry + d * 2.0 * dist
        elif target_mode == 3:
            half = 1
            tgt1 = entry + d * 1.0 * dist
            tgt2 = entry + d * 2.0 * dist
        elif target_mode == 4:
            tgt2 = entry + d * 3.0
        else:
            rr = 3.0 if ev_hlevel[e] >= 3 else 2.0
            tgt2 = entry + d * rr * dist
        partial_done = 0
        last_swap_day = day_arr[b]
        exited = 0
        exit_bar = n - 1
        i = b + 1
        while i < n:
            di = day_arr[i]
            if di > last_swap_day:
                sw = units_rem * o[i] * SWAP_PER_DAY * (di - last_swap_day)
                cash -= sw
                trade_pnl -= sw
                last_swap_day = di
            mi = month_arr[i]
            while cur_m < mi:
                monthly_eq[cur_m] = prev_mark
                cur_m += 1
            if eq_split < 0.0 and ts[i] >= split_ms:
                eq_split = prev_mark
            if d == 1:
                if l[i] <= stop_px:
                    fill = stop_px
                    if o[i] < fill:
                        fill = o[i]
                    xc = half_spread * units_rem
                    if lot_size > 0.0:
                        xc += (units_rem / lot_size) * half_comm
                    gross = (fill - entry) * units_rem
                    cash += gross - xc
                    trade_pnl += gross - xc
                    units_rem = 0.0
                    exited = 1
                elif half == 1 and partial_done == 0 and h[i] >= tgt1:
                    fill = tgt1
                    if o[i] > fill:
                        fill = o[i]
                    u1 = units_orig * 0.5
                    xc = half_spread * u1
                    if lot_size > 0.0:
                        xc += (u1 / lot_size) * half_comm
                    gross = (fill - entry) * u1
                    cash += gross - xc
                    trade_pnl += gross - xc
                    units_rem -= u1
                    partial_done = 1
                    if stop_px < entry:
                        stop_px = entry
                elif half == 1 and partial_done == 1 and h[i] >= tgt2:
                    fill = tgt2
                    if o[i] > fill:
                        fill = o[i]
                    xc = half_spread * units_rem
                    if lot_size > 0.0:
                        xc += (units_rem / lot_size) * half_comm
                    gross = (fill - entry) * units_rem
                    cash += gross - xc
                    trade_pnl += gross - xc
                    units_rem = 0.0
                    exited = 1
                elif half == 0 and h[i] >= tgt2:
                    fill = tgt2
                    if o[i] > fill:
                        fill = o[i]
                    xc = half_spread * units_rem
                    if lot_size > 0.0:
                        xc += (units_rem / lot_size) * half_comm
                    gross = (fill - entry) * units_rem
                    cash += gross - xc
                    trade_pnl += gross - xc
                    units_rem = 0.0
                    exited = 1
            else:
                if h[i] >= stop_px:
                    fill = stop_px
                    if o[i] > fill:
                        fill = o[i]
                    xc = half_spread * units_rem
                    if lot_size > 0.0:
                        xc += (units_rem / lot_size) * half_comm
                    gross = (entry - fill) * units_rem
                    cash += gross - xc
                    trade_pnl += gross - xc
                    units_rem = 0.0
                    exited = 1
                elif half == 1 and partial_done == 0 and l[i] <= tgt1:
                    fill = tgt1
                    if o[i] < fill:
                        fill = o[i]
                    u1 = units_orig * 0.5
                    xc = half_spread * u1
                    if lot_size > 0.0:
                        xc += (u1 / lot_size) * half_comm
                    gross = (entry - fill) * u1
                    cash += gross - xc
                    trade_pnl += gross - xc
                    units_rem -= u1
                    partial_done = 1
                    if stop_px > entry:
                        stop_px = entry
                elif half == 1 and partial_done == 1 and l[i] <= tgt2:
                    fill = tgt2
                    if o[i] < fill:
                        fill = o[i]
                    xc = half_spread * units_rem
                    if lot_size > 0.0:
                        xc += (units_rem / lot_size) * half_comm
                    gross = (entry - fill) * units_rem
                    cash += gross - xc
                    trade_pnl += gross - xc
                    units_rem = 0.0
                    exited = 1
                elif half == 0 and l[i] <= tgt2:
                    fill = tgt2
                    if o[i] < fill:
                        fill = o[i]
                    xc = half_spread * units_rem
                    if lot_size > 0.0:
                        xc += (units_rem / lot_size) * half_comm
                    gross = (entry - fill) * units_rem
                    cash += gross - xc
                    trade_pnl += gross - xc
                    units_rem = 0.0
                    exited = 1
            if cash < 0.0:
                cash = 0.0
            if exited == 1:
                exit_bar = i
                mark = cash
                prev_mark = mark
                if mark > peak:
                    peak = mark
                if peak > 0.0:
                    ddx = (peak - mark) / peak
                    if ddx > max_dd:
                        max_dd = ddx
                break
            else:
                mark = cash + d * (c[i] - entry) * units_rem
                prev_mark = mark
                if mark > peak:
                    peak = mark
                if peak > 0.0:
                    ddx = (peak - mark) / peak
                    if ddx > max_dd:
                        max_dd = ddx
            i += 1
        if exited == 0:
            fill = c[n - 1]
            xc = half_spread * units_rem
            if lot_size > 0.0:
                xc += (units_rem / lot_size) * half_comm
            gross = d * (fill - entry) * units_rem
            cash += gross - xc
            trade_pnl += gross - xc
            units_rem = 0.0
            if cash < 0.0:
                cash = 0.0
            exit_bar = n - 1
            prev_mark = cash
            if cash > peak:
                peak = cash
            if peak > 0.0:
                ddx = (peak - cash) / peak
                if ddx > max_dd:
                    max_dd = ddx
        rr = trade_pnl / risk_d if risk_d > 0.0 else 0.0
        entry_time = ts[b] + tf_ms
        exit_time = ts[exit_bar] + tf_ms
        if want_trades == 1 and n_tr < len(tr_ent):
            tr_ent[n_tr] = entry_time
            tr_ext[n_tr] = exit_time
            tr_r[n_tr] = rr
        n_tr += 1
        day_trades += 1
        if trade_pnl < 0.0:
            if day_arr[b] == cur_day:
                day_losses += 1
            losses += 1
            gl -= trade_pnl
        elif trade_pnl > 0.0:
            wins += 1
            gp += trade_pnl
        sum_r += rr
        if entry_time < split_ms:
            is_tr += 1
            is_r += rr
        else:
            oos_tr += 1
            oos_r += rr
        last_exit = exit_bar

    while cur_m < 60:
        monthly_eq[cur_m] = cash
        cur_m += 1
    if eq_split < 0.0:
        eq_split = cash
    final_eq = cash if cash > 0.0 else 0.0
    net_pct = (final_eq / INITIAL_EQUITY - 1.0) * 100.0
    is_pct = (eq_split / INITIAL_EQUITY - 1.0) * 100.0
    oos_pct = (final_eq / eq_split - 1.0) * 100.0 if eq_split > 0.0 else 0.0
    pf = gp / gl if gl > 0.0 else (1e12 if gp > 0.0 else 0.0)
    wr = wins / n_tr * 100.0 if n_tr > 0 else 0.0
    pos_m = 0
    neg_m = 0
    flat_m = 0
    prev = INITIAL_EQUITY
    for k in range(60):
        eq = monthly_eq[k]
        if eq < 0.0:
            eq = prev
        if eq > prev + 1e-9:
            pos_m += 1
        elif eq < prev - 1e-9:
            neg_m += 1
        else:
            flat_m += 1
        prev = eq
    return (net_pct, is_pct, oos_pct, n_tr, is_tr, oos_tr, wins, losses, wr, pf,
            max_dd * 100.0, pos_m, neg_m, flat_m, sum_r, is_r, oos_r, final_eq)

