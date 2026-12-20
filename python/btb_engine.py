"""BTB / SP2L ("Break-To-Breakout", Persian "بک تو بریک") strategy engine.

Long side; short is the mirror. Completed bars only, no look-ahead.
1. Swing level: fractal swing high = bar s with high strictly above the S highs
   before and after; confirmed at s+S. Swing low mirrors.
2. Break: bar b with close > nearest confirmed swing high above close[b-1],
   close[b-1] <= level, close > open, range >= spike_atr*ATR14[b]. First-leg
   origin O = lowest low of bars b-leg_lookback..b. Short mirror.
3. Retest: alive retest_window bars from b+1; cancelled if close < level -
   invalid_atr*ATR14. Touch = first bar with low <= level + retest_tol*ATR14;
   pullback extreme P = lowest low from b+1 on.
4. Trigger: first bar t after the touch with high[t] > high[t-1] and no new
   low (low[t] >= P); a new low updates P and does not trigger. Entry at close.
5. Stop: SL = min(O, P) - sl_buf*ATR14[t]; risk = entry - SL (>= spread).
6. Exits from t+1 intrabar: stop first if a bar touches both; long stop gap
   fill min(open, stop), target gap fill max(open, target). Targets: fixed 1R,
   fixed 3R, momentum 1R/3R, half at 1R then BE and rest at 3R.
   strong_adx = ADX14[t] >= 25 and +DI > -DI (short mirror);
   strong_leg = |close[b]-O| >= 2.0*ATR14[b] and pullback depth <= 0.5*leg.
7. Filters: HTF strict swing trend or HTF EMA50 (1h on 1m, 4h on 5m/15m, closed
   HTF bars only); origin O within 1.0/0.5 ATR of a swing low/high (120 bars)
   or previous UTC day low/high; clear path = no confirmed swing high in
   (entry, entry+risk] (short mirror) from the last 200 bars.
8. Sessions (UTC trigger close): all, London 07-16, NY open 13:30-17:00,
   skip Asia (>=07:00), skip Friday, skip Monday.
9. Costs / sizing match stage 1: half spread both sides, $4.20/lot round turn
   on EURUSD/XAUUSD/XAGUSD, 0.015% swap per day, 1:10 crypto cap, 1% equity
   risk, $10,000 per account, stop below 5% of start, one position at a time.
Full rules and tables: results/REPORT_BTB.md; Pine: pine/BTB_SP2L.pine.
"""
import numpy as np
from numba import njit

INITIAL_EQUITY = 10_000.0
RISK_PER_TRADE = 0.01
SWAP_PER_DAY = 0.00015
DAY_MS = 86_400_000
SPLIT_MS = 1719792000000          # 2024-07-01T00:00:00Z

# target mode ids
TGT_MODES = [
    ('fixed_1R', 0),
    ('fixed_3R', 1),
    ('mom_adx', 2),
    ('mom_leg', 3),
    ('mom_either', 4),
    ('half_mom_adx', 5),
    ('half_mom_leg', 6),
    ('half_fixed3R', 7),
]
HTF_MODES = [('none', 0), ('strict', 1), ('ema', 2)]
ORIGIN_MODES = [('none', 0), ('near1.0', 1), ('near0.5', 2)]
PATH_MODES = [('none', 0), ('clear', 1)]
SESSION_MODES = [('all', 0), ('london', 1), ('ny_open', 2), ('skip_asia', 3),
                 ('skip_fri', 4), ('skip_mon', 5)]

STRUCTURES = [
    ('A_base', dict(S=5, spike_atr=1.0, retest_window=24, leg_lookback=12,
                    retest_tol=0.25, invalid_atr=0.5, sl_buf=0.10)),
    ('B_tight', dict(S=3, spike_atr=1.0, retest_window=12, leg_lookback=8,
                     retest_tol=0.25, invalid_atr=0.5, sl_buf=0.10)),
    ('C_wide', dict(S=8, spike_atr=1.25, retest_window=40, leg_lookback=16,
                    retest_tol=0.35, invalid_atr=0.75, sl_buf=0.10)),
]


@njit(cache=True)
def wilder_dmi(h, l, c, period):
    """Wilder ATR-period DMI: ADX(period), +DI, -DI (0/NaN before warm-up)."""
    n = len(c)
    adx = np.zeros(n)
    pdi = np.zeros(n)
    mdi = np.zeros(n)
    if n <= period * 2 + 1:
        return adx, pdi, mdi
    tr = np.empty(n)
    plus_dm = np.zeros(n)
    minus_dm = np.zeros(n)
    tr[0] = h[0] - l[0]
    for i in range(1, n):
        up = h[i] - h[i - 1]
        down = l[i - 1] - l[i]
        if up > down and up > 0:
            plus_dm[i] = up
        if down > up and down > 0:
            minus_dm[i] = down
        a = h[i] - l[i]
        b = abs(h[i] - c[i - 1])
        d = abs(l[i] - c[i - 1])
        v = a
        if b > v:
            v = b
        if d > v:
            v = d
        tr[i] = v
    s_tr = 0.0
    s_plus = 0.0
    s_minus = 0.0
    for i in range(1, period + 1):
        s_tr += tr[i]
        s_plus += plus_dm[i]
        s_minus += minus_dm[i]
    dx = np.zeros(n)
    p = 100.0 * s_plus / s_tr if s_tr > 0 else 0.0
    m = 100.0 * s_minus / s_tr if s_tr > 0 else 0.0
    pdi[period] = p
    mdi[period] = m
    sm = p + m
    dx[period] = 100.0 * abs(p - m) / sm if sm > 0 else 0.0
    for i in range(period + 1, n):
        s_tr = s_tr - s_tr / period + tr[i]
        s_plus = s_plus - s_plus / period + plus_dm[i]
        s_minus = s_minus - s_minus / period + minus_dm[i]
        p = 100.0 * s_plus / s_tr if s_tr > 0 else 0.0
        m = 100.0 * s_minus / s_tr if s_tr > 0 else 0.0
        pdi[i] = p
        mdi[i] = m
        sm = p + m
        dx[i] = 100.0 * abs(p - m) / sm if sm > 0 else 0.0
    total = 0.0
    for i in range(period, 2 * period):
        total += dx[i]
    prev = total / period
    adx[2 * period - 1] = prev
    for i in range(2 * period, n):
        prev = (prev * (period - 1) + dx[i]) / period
        adx[i] = prev
    return adx, pdi, mdi


@njit(cache=True)
def gen_events(o, h, l, c, atr, adx, pdi, mdi, hstrict, hema, pdh, pdl,
               S, spike_atr, retest_window, leg_lookback, retest_tol,
               invalid_atr, sl_buf,
               ev_bar, ev_dir, ev_entry, ev_stop, ev_risk,
               ev_sadx, ev_sleg, ev_hs, ev_he, ev_o10, ev_o05, ev_path, cap):
    """Scan completed bars and emit BTB trigger events (long + short)."""
    n = len(c)
    SH = 512
    sh_i = np.empty(SH, dtype=np.int64)
    sh_p = np.empty(SH)
    sh_n = 0
    sl_i = np.empty(SH, dtype=np.int64)
    sl_p = np.empty(SH)
    sl_n = 0
    cnt = 0
    pl_on = 0
    pl_b = 0
    pl_lvl = 0.0
    pl_o = 0.0
    pl_leg = 0.0
    pl_hb = 0.0
    pl_touch = 0
    pl_p = 0.0
    pl_o10 = 0
    pl_o05 = 0
    ps_on = 0
    ps_b = 0
    ps_lvl = 0.0
    ps_o = 0.0
    ps_leg = 0.0
    ps_lb = 0.0
    ps_touch = 0
    ps_p = 0.0
    ps_o10 = 0
    ps_o05 = 0

    for b in range(n):
        # ---- confirm fractal swing at s = b - S (needs S bars after it) ----
        s = b - S
        if s >= S:
            is_sh = True
            for k in range(s - S, s):
                if h[k] >= h[s]:
                    is_sh = False
                    break
            if is_sh:
                for k in range(s + 1, b + 1):
                    if h[k] >= h[s]:
                        is_sh = False
                        break
            if is_sh:
                sh_i[sh_n % SH] = s
                sh_p[sh_n % SH] = h[s]
                sh_n += 1
            is_sl = True
            for k in range(s - S, s):
                if l[k] <= l[s]:
                    is_sl = False
                    break
            if is_sl:
                for k in range(s + 1, b + 1):
                    if l[k] <= l[s]:
                        is_sl = False
                        break
            if is_sl:
                sl_i[sl_n % SH] = s
                sl_p[sl_n % SH] = l[s]
                sl_n += 1

        a = atr[b]
        if not (a == a) or a <= 0.0 or b < 1:
            continue

        # ---- pending long: invalidation, retest, trigger ----
        if pl_on == 1:
            if b - pl_b > retest_window:
                pl_on = 0
            elif c[b] < pl_lvl - invalid_atr * a:
                pl_on = 0
            else:
                if pl_touch == 0:
                    if l[b] <= pl_lvl + retest_tol * a:
                        pl_touch = 1
                        p_ext = l[b]
                        if l[b] < pl_p:
                            p_ext = l[b]
                        pl_p = p_ext
                else:
                    if l[b] < pl_p:
                        pl_p = l[b]
                    elif h[b] > h[b - 1]:
                        entry = c[b]
                        base = pl_o if pl_o < pl_p else pl_p
                        sl = base - sl_buf * a
                        risk = entry - sl
                        if risk > 0.0 and cnt < cap:
                            sadx = 0
                            if adx[b] >= 25.0 and pdi[b] > mdi[b]:
                                sadx = 1
                            sleg = 0
                            if pl_leg >= 2.0 * atr[pl_b] and (pl_hb - pl_p) <= 0.5 * pl_leg:
                                sleg = 1
                            pathok = 1
                            tgt1 = entry + risk
                            kk = 1
                            while kk <= sh_n and kk <= SH:
                                q = (sh_n - kk) % SH
                                if sh_i[q] < b - 200:
                                    break
                                lvl = sh_p[q]
                                if lvl > entry and lvl <= tgt1:
                                    pathok = 0
                                    break
                                kk += 1
                            ev_bar[cnt] = b
                            ev_dir[cnt] = 1
                            ev_entry[cnt] = entry
                            ev_stop[cnt] = sl
                            ev_risk[cnt] = risk
                            ev_sadx[cnt] = sadx
                            ev_sleg[cnt] = sleg
                            ev_hs[cnt] = 1 if hstrict[b] == 1 else 0
                            ev_he[cnt] = 1 if hema[b] == 1 else 0
                            ev_o10[cnt] = pl_o10
                            ev_o05[cnt] = pl_o05
                            ev_path[cnt] = pathok
                            cnt += 1
                        pl_on = 0

        # ---- pending short ----
        if ps_on == 1:
            if b - ps_b > retest_window:
                ps_on = 0
            elif c[b] > ps_lvl + invalid_atr * a:
                ps_on = 0
            else:
                if ps_touch == 0:
                    if h[b] >= ps_lvl - retest_tol * a:
                        ps_touch = 1
                        ps_p = h[b]
                else:
                    if h[b] > ps_p:
                        ps_p = h[b]
                    elif l[b] < l[b - 1]:
                        entry = c[b]
                        base = ps_o if ps_o > ps_p else ps_p
                        sl = base + sl_buf * a
                        risk = sl - entry
                        if risk > 0.0 and cnt < cap:
                            sadx = 0
                            if adx[b] >= 25.0 and mdi[b] > pdi[b]:
                                sadx = 1
                            sleg = 0
                            if ps_leg >= 2.0 * atr[ps_b] and (ps_p - ps_lb) <= 0.5 * ps_leg:
                                sleg = 1
                            pathok = 1
                            tgt1 = entry - risk
                            kk = 1
                            while kk <= sl_n and kk <= SH:
                                q = (sl_n - kk) % SH
                                if sl_i[q] < b - 200:
                                    break
                                lvl = sl_p[q]
                                if lvl < entry and lvl >= tgt1:
                                    pathok = 0
                                    break
                                kk += 1
                            ev_bar[cnt] = b
                            ev_dir[cnt] = -1
                            ev_entry[cnt] = entry
                            ev_stop[cnt] = sl
                            ev_risk[cnt] = risk
                            ev_sadx[cnt] = sadx
                            ev_sleg[cnt] = sleg
                            ev_hs[cnt] = 1 if hstrict[b] == -1 else 0
                            ev_he[cnt] = 1 if hema[b] == -1 else 0
                            ev_o10[cnt] = ps_o10
                            ev_o05[cnt] = ps_o05
                            ev_path[cnt] = pathok
                            cnt += 1
                        ps_on = 0

        # ---- new long break at bar b ----
        rng = h[b] - l[b]
        if rng >= spike_atr * a:
            if c[b] > o[b] and c[b] > c[b - 1]:
                lvl_found = 0.0
                kk = 1
                while kk <= sh_n and kk <= SH:
                    q = (sh_n - kk) % SH
                    if sh_p[q] > c[b - 1]:
                        lvl_found = sh_p[q]
                        break
                    kk += 1
                if lvl_found > 0.0 and c[b] > lvl_found:
                    st = b - leg_lookback
                    if st < 0:
                        st = 0
                    o_low = l[st]
                    for k in range(st + 1, b + 1):
                        if l[k] < o_low:
                            o_low = l[k]
                    o10 = 0
                    o05 = 0
                    if pdh[b] == pdh[b]:
                        dd = abs(o_low - pdl[b])
                        if dd <= 1.0 * a:
                            o10 = 1
                        if dd <= 0.5 * a:
                            o05 = 1
                    kk = 1
                    while kk <= sl_n and kk <= SH:
                        q = (sl_n - kk) % SH
                        if sl_i[q] < b - 120:
                            break
                        dd = abs(o_low - sl_p[q])
                        if dd <= 1.0 * a:
                            o10 = 1
                        if dd <= 0.5 * a:
                            o05 = 1
                        kk += 1
                    pl_on = 1
                    pl_b = b
                    pl_lvl = lvl_found
                    pl_o = o_low
                    pl_leg = c[b] - o_low
                    pl_hb = h[b]
                    pl_touch = 0
                    pl_p = 0.0
                    pl_o10 = o10
                    pl_o05 = o05

            # ---- new short break at bar b ----
            if c[b] < o[b] and c[b] < c[b - 1]:
                lvl_found = 0.0
                found = False
                kk = 1
                while kk <= sl_n and kk <= SH:
                    q = (sl_n - kk) % SH
                    if sl_p[q] < c[b - 1]:
                        lvl_found = sl_p[q]
                        found = True
                        break
                    kk += 1
                if found and c[b] < lvl_found:
                    st = b - leg_lookback
                    if st < 0:
                        st = 0
                    o_high = h[st]
                    for k in range(st + 1, b + 1):
                        if h[k] > o_high:
                            o_high = h[k]
                    o10 = 0
                    o05 = 0
                    if pdh[b] == pdh[b]:
                        dd = abs(o_high - pdh[b])
                        if dd <= 1.0 * a:
                            o10 = 1
                        if dd <= 0.5 * a:
                            o05 = 1
                    kk = 1
                    while kk <= sh_n and kk <= SH:
                        q = (sh_n - kk) % SH
                        if sh_i[q] < b - 120:
                            break
                        dd = abs(o_high - sh_p[q])
                        if dd <= 1.0 * a:
                            o10 = 1
                        if dd <= 0.5 * a:
                            o05 = 1
                        kk += 1
                    ps_on = 1
                    ps_b = b
                    ps_lvl = lvl_found
                    ps_o = o_high
                    ps_leg = o_high - c[b]
                    ps_lb = l[b]
                    ps_touch = 0
                    ps_p = 0.0
                    ps_o10 = o10
                    ps_o05 = o05
    return cnt


@njit(cache=True)
def sim_events(o, h, l, c, ts, tf_ms, split_ms, month_arr, day_arr,
               ev_bar, ev_dir, ev_entry, ev_stop, ev_risk,
               ev_sadx, ev_sleg, ev_hs, ev_he, ev_o10, ev_o05, ev_path, n_ev,
               tgt_mode, htf_mode, origin_mode, path_mode, session_mode,
               spread, comm_rt, lot_size, leverage,
               monthly_eq, tr_ent, tr_ext, tr_r, want_trades):
    """Simulate one config on the event list. One position at a time."""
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
    flats = 0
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

    for e in range(n_ev):
        b = ev_bar[e]
        if htf_mode == 1 and ev_hs[e] == 0:
            continue
        if htf_mode == 2 and ev_he[e] == 0:
            continue
        if origin_mode == 1 and ev_o10[e] == 0:
            continue
        if origin_mode == 2 and ev_o05[e] == 0:
            continue
        if path_mode == 1 and ev_path[e] == 0:
            continue
        if session_mode != 0:
            T = ts[b] + tf_ms
            mod = (T % DAY_MS) // 60000
            dow = ((T // DAY_MS) + 4) % 7
            if session_mode == 1:
                if mod < 420 or mod >= 960:
                    continue
            elif session_mode == 2:
                if mod < 810 or mod >= 1020:
                    continue
            elif session_mode == 3:
                if mod < 420:
                    continue
            elif session_mode == 4:
                if dow == 5:
                    continue
            elif session_mode == 5:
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
        mb = month_arr[b]
        while cur_m < mb:
            monthly_eq[cur_m] = eq_before
            cur_m += 1
        T_entry = ts[b] + tf_ms
        if eq_split < 0.0 and T_entry >= split_ms:
            eq_split = eq_before
        units = eq_before * RISK_PER_TRADE / dist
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
        tgt1 = entry + d * dist
        tgt3 = entry + d * 3.0 * dist
        strong = 0
        if tgt_mode == 1 or tgt_mode == 7:
            strong = 1
        elif tgt_mode == 2:
            strong = ev_sadx[e]
        elif tgt_mode == 3:
            strong = ev_sleg[e]
        elif tgt_mode == 4:
            if ev_sadx[e] == 1 or ev_sleg[e] == 1:
                strong = 1
        elif tgt_mode == 5:
            strong = ev_sadx[e]
        elif tgt_mode == 6:
            strong = ev_sleg[e]
        half = 0
        if tgt_mode >= 5 and strong == 1:
            half = 1
        tgt = tgt1
        if half == 0:
            if tgt_mode == 1:
                tgt = tgt3
            elif tgt_mode >= 2 and strong == 1:
                tgt = tgt3
            else:
                tgt = tgt1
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
                elif half == 1 and partial_done == 1 and h[i] >= tgt3:
                    fill = tgt3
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
                elif half == 0 and h[i] >= tgt:
                    fill = tgt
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
                elif half == 1 and partial_done == 1 and l[i] <= tgt3:
                    fill = tgt3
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
                elif half == 0 and l[i] <= tgt:
                    fill = tgt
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
        if trade_pnl > 0.0:
            wins += 1
            gp += trade_pnl
        elif trade_pnl < 0.0:
            losses += 1
            gl -= trade_pnl
        else:
            flats += 1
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
