"""Supply & Demand trade engine: HTF annotation, simulator, setup masks.

Event generators live in python/snd_events.py; zones in python/snd_zones.py.
The docstring of snd_events.py lists the event feature columns.  Costs, sizing
and intrabar fill rules match the earlier stages.  See results/REPORT_SND.md.
"""
import numpy as np
from numba import njit

import scalp_engine as se
import snd_zones as sz
from btb_engine import wilder_dmi
from snd_events import *  # constants, feature ids, generators, oe_counts

# --------------------------------------------------------------------------
# HTF (H4) features and event annotation
# --------------------------------------------------------------------------

def make_htf(bars1m, htf_min=240):
    """H4 bars, zones, strict/EMA trend and prior 20-day range per H4 bar."""
    hb = se.resample(bars1m, htf_min)
    n = len(hb['ts'])
    atr = se.wilder_atr(hb['high'], hb['low'], hb['close'], 14)
    # H4 displacement legs use body >= 60% of range: strict 80% ERC gives only
    # about 10 H4 zones in five years and is unusable for a HTF map.
    htf_zone_params = dict(erc_body=0.60, erc_min_atr=0.40, base_max_body=0.55,
                           base_max_atr=1.20, base_small_atr=0.60,
                           max_base=6, max_width_atr=2.0, min_dep_atr=0.40)
    zones = sz.detect_zones(hb, atr, htf_zone_params)
    ema = se.ema_np(hb['close'], 50)
    ema_dir = np.where(hb['close'] > ema, 1, np.where(hb['close'] < ema, -1, 0)).astype(np.float64)
    strict = np.zeros(n, dtype=np.float64)
    h = hb['high']
    l = hb['low']
    sh1 = np.nan
    sh2 = np.nan
    sl1 = np.nan
    sl2 = np.nan
    for i in range(n):
        s = i - 2
        if s >= 2:
            if h[s] > h[s - 1] and h[s] > h[s - 2] and h[s] > h[s + 1] and h[s] > h[i]:
                sh2 = sh1
                sh1 = h[s]
            if l[s] < l[s - 1] and l[s] < l[s - 2] and l[s] < l[s + 1] and l[s] < l[i]:
                sl2 = sl1
                sl1 = l[s]
        if not np.isnan(sh2) and not np.isnan(sl2):
            if sh1 > sh2 and sl1 > sl2:
                strict[i] = 1.0
            elif sh1 < sh2 and sl1 < sl2:
                strict[i] = -1.0
    # prior 20-day high/low (window in H4 bars), excluding current H4 bar
    per_day = int(1440 // htf_min) if 1440 % htf_min == 0 else 6
    win = 20 * per_day
    sd_hi = np.zeros(n)
    sd_lo = np.zeros(n)
    for i in range(n):
        k0 = i - win
        if k0 < 0:
            k0 = 0
        if i == 0:
            sd_hi[i] = h[i]
            sd_lo[i] = l[i]
        else:
            sd_hi[i] = np.max(h[k0:i])
            sd_lo[i] = np.min(l[k0:i])
    return dict(bars=hb, zones=zones, strict=strict, ema_dir=ema_dir,
                sd_hi=sd_hi, sd_lo=sd_lo, step=htf_min * 60000.0)


@njit(cache=True)
def annotate_events(ev_bar, ev_dir, ev_entry, ev_risk, ev_htf, n_ev,
                    bts, tf_ms,
                    hts, hstep, h_strict, h_ema, h_sd_hi, h_sd_lo,
                    hz_start, hz_end, hz_dir, hz_prox, hz_dist, hz_t1,
                    bz_start, bz_end, bz_dir, bz_prox):
    """Attach HTF trend, nested/opposing zones and SD range position."""
    nh = len(hts)
    nhz = len(hz_start)
    nbz = len(bz_start)
    hact = np.empty(nhz + 1, dtype=np.int64)
    bact = np.empty(nbz + 1, dtype=np.int64)
    hn = 0
    bn = 0
    hp = 0
    bp = 0
    hb = -1
    for e in range(n_ev):
        b = ev_bar[e]
        T = bts[b] + tf_ms
        while hb + 1 < nh and hts[hb + 1] + hstep <= T:
            hb += 1
        # base zones active at event bar b (zone start is confirmation bar e; active from e+1)
        while bp < nbz and bz_start[bp] < b:
            if bz_end[bp] >= b:
                bact[bn] = bp
                bn += 1
            bp += 1
        j = 0
        for k in range(bn):
            z = bact[k]
            if bz_end[z] >= b:
                bact[j] = z
                j += 1
        bn = j
        # H4 zones active at the last closed H4 bar hb
        while hp < nhz and hz_start[hp] < hb:
            if hz_end[hp] >= hb:
                hact[hn] = hp
                hn += 1
            hp += 1
        j = 0
        for k in range(hn):
            z = hact[k]
            if hz_end[z] >= hb:
                hact[j] = z
                j += 1
        hn = j
        d = ev_dir[e]
        entry = ev_entry[e]
        risk = ev_risk[e]
        # nearest opposing LTF zones
        lopp1 = 1e18
        lopp2 = 1e18
        for k in range(bn):
            z = bact[k]
            if bz_dir[z] == d:
                continue
            prox = bz_prox[z]
            if d == 1:
                if prox <= entry:
                    continue
                r = (prox - entry) / risk
            else:
                if prox >= entry:
                    continue
                r = (entry - prox) / risk
            if r < lopp1:
                lopp2 = lopp1
                lopp1 = r
            elif r < lopp2:
                lopp2 = r
        # H4 opposing zones and same-direction nested zone
        hopp1 = 1e18
        hopp2 = 1e18
        inzone = 0
        zfresh = 0
        for k in range(hn):
            z = hact[k]
            dz = hz_dir[z]
            prox = hz_prox[z]
            dist = hz_dist[z]
            w = hz_dist[z] - hz_prox[z]
            if w < 0.0:
                w = -w
            if dz != d:
                if d == 1:
                    if prox <= entry:
                        continue
                    r = (prox - entry) / risk
                else:
                    if prox >= entry:
                        continue
                    r = (entry - prox) / risk
                if r < hopp1:
                    hopp2 = hopp1
                    hopp1 = r
                elif r < hopp2:
                    hopp2 = r
            else:
                inside = 0
                if d == 1:
                    if entry >= dist - 0.25 * w and entry <= prox + 0.25 * w:
                        inside = 1
                else:
                    if entry <= dist + 0.25 * w and entry >= prox - 0.25 * w:
                        inside = 1
                if inside == 1:
                    inzone = 1
                    if hz_t1[z] < 0 or hb < hz_t1[z]:
                        zfresh = 1 if zfresh == 0 else zfresh
                        zfresh = 1
        # nearest two opposing zones across LTF and H4 (fallback to H4 when
        # few LTF zones are alive)
        c1 = 1e18
        c2 = 1e18
        for v in (lopp1, lopp2, hopp1, hopp2):
            if v < c1:
                c2 = c1
                c1 = v
            elif v < c2:
                c2 = v
        ev_htf[e, H_LOPP] = c1 if c1 < 1e17 else 99.0
        ev_htf[e, H_LOPP2] = c2 if c2 < 1e17 else 99.0
        ev_htf[e, H_HOPP] = hopp1 if hopp1 < 1e17 else 99.0
        ev_htf[e, H_HOPP2] = hopp2 if hopp2 < 1e17 else 99.0
        ev_htf[e, H_ZONE] = inzone
        ev_htf[e, H_ZFRESH] = zfresh if inzone == 1 else 0
        if hb >= 0:
            ev_htf[e, H_HS] = h_strict[hb]
            ev_htf[e, H_HE] = h_ema[hb]
            if h_sd_hi[hb] > h_sd_lo[hb]:
                ev_htf[e, H_SD] = (entry - h_sd_lo[hb]) / (h_sd_hi[hb] - h_sd_lo[hb])
            else:
                ev_htf[e, H_SD] = -1.0
        else:
            ev_htf[e, H_HS] = 0.0
            ev_htf[e, H_HE] = 0.0
            ev_htf[e, H_SD] = -1.0
        # clear path: both the nearest LTF opposing zone and nearest H4
        # opposing zone are at least 3R away
        ev_htf[e, H_CLEAR] = 1.0 if (lopp1 >= 3.0 and hopp1 >= 3.0) else 0.0


# --------------------------------------------------------------------------
# Simulator
# --------------------------------------------------------------------------

@njit(cache=True)
def sim_events(o, h, l, c, ts, tf_ms, split_ms, month_arr, day_arr,
               ev_bar, ev_dir, ev_entry, ev_stop, ev_risk, ev_feat, ev_htf, n_ev,
               target_mode, htf_mode, fresh_mode, dep_min, base_max, width_max,
               opp_min, sd_mode, path_mode, adx_min, score_min, cp_mode,
               session_mode, spread, comm_rt, lot_size, leverage,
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
        d = ev_dir[e]
        f = ev_feat[e]
        g = ev_htf[e]
        # ---- filters ----
        if htf_mode == 1 and g[H_HS] != d:
            continue
        if htf_mode == 2 and g[H_HE] != d:
            continue
        if fresh_mode == 1 and f[F_FRESH] != 1.0:
            continue
        if fresh_mode == 2 and f[F_FRESH] < 2.0:
            continue
        if fresh_mode == 3 and not (f[F_FRESH] == 1.0 or f[F_FRESH] == 2.0):
            continue
        if dep_min > 0.0 and f[F_DEP] < dep_min:
            continue
        if base_max > 0.0 and (f[F_BASE] < 1.0 or f[F_BASE] > base_max):
            continue
        if width_max > 0.0 and (f[F_WIDTH] <= 0.0 or f[F_WIDTH] > width_max):
            continue
        if opp_min > 0.0 and g[H_LOPP] < opp_min:
            continue
        if sd_mode == 1:
            sd = g[H_SD]
            if d == 1:
                if sd < 0.0 or sd > 0.30:
                    continue
            else:
                if sd < 0.70 or sd > 1.0:
                    continue
        if path_mode == 1 and g[H_CLEAR] != 1.0:
            continue
        if adx_min > 0.0:
            if f[F_ADX] < adx_min or f[F_DIOK] < 0.5:
                continue
        if score_min > 0.0 and f[F_SCORE] < score_min:
            continue
        if cp_mode == 1:
            if f[F_BASE] < 1.0 or f[F_CP] < 0.5:
                continue
        elif cp_mode == 2:
            if f[F_BASE] < 1.0 or f[F_CP] >= 0.5:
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
                if mod < 1020 or mod >= 1260:
                    continue
            elif session_mode == 4:
                if mod < 420:
                    continue
            elif session_mode == 5:
                if dow == 5:
                    continue
            elif session_mode == 6:
                if dow == 1:
                    continue
            elif session_mode == 7:
                if dow == 0 or dow == 6:
                    continue
        # ---- target in R ----
        if target_mode == 0:
            tr = 1.0
        elif target_mode == 1:
            tr = 2.0
        elif target_mode == 2:
            tr = 3.0
        elif target_mode == 3:
            tr = g[H_LOPP]
            if tr < 1.0 or tr > 12.0:
                continue
        elif target_mode == 4:
            tr = g[H_LOPP2]
            if tr < 1.5 or tr > 12.0:
                continue
        else:
            tr = 3.0 if f[F_STRONG] >= 0.5 else 1.0

        if b < last_exit:
            continue
        if cash <= 0.05 * INITIAL_EQUITY:
            break
        entry_px = ev_entry[e]
        dist = ev_risk[e]
        if dist < spread:
            dist = spread
        # conservative limit fill: skip if the fill bar already touched the stop
        if f[F_LIMIT] >= 0.5:
            if d == 1 and l[b] <= ev_stop[e]:
                continue
            if d == -1 and h[b] >= ev_stop[e]:
                continue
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
        units_rem = units
        risk_d = units * dist
        stop_px = ev_stop[e]
        entry = entry_px
        tgt = entry + d * tr * dist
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
                elif h[i] >= tgt:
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
                elif l[i] <= tgt:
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


# --------------------------------------------------------------------------
# Setup masks (virtual combinations)
# --------------------------------------------------------------------------

def _aligned(ev_dir, arr):
    return ((ev_dir == 1) & (arr >= 0.5)) | ((ev_dir == -1) & (arr <= -0.5))


def _htf_aligned(ev_dir, g):
    return ((ev_dir == 1) & ((g[:, H_HS] >= 0.5) | (g[:, H_HE] >= 0.5))) | \
           ((ev_dir == -1) & ((g[:, H_HS] <= -0.5) | (g[:, H_HE] <= -0.5)))


def _sd_ok(ev_dir, g):
    return ((ev_dir == 1) & (g[:, H_SD] >= 0.0) & (g[:, H_SD] <= 0.30)) | \
           ((ev_dir == -1) & (g[:, H_SD] >= 0.70) & (g[:, H_SD] <= 1.0))


def setup_mask(ev, want):
    """Boolean mask of raw events that belong to a named setup."""
    s = ev['setup']
    d = ev['dir']
    f = ev['feat']
    g = ev['htf']
    fresh = f[:, F_FRESH] == 1.0
    zone01 = (s == 0) | (s == 1)
    hzone = g[:, H_ZONE] == 1.0
    hfresh = g[:, H_ZFRESH] == 1.0
    clear = g[:, H_CLEAR] == 1.0
    sdok = _sd_ok(d, g)
    strong_dep = f[:, F_DEP] >= 1.0
    opp3 = g[:, H_LOPP] >= 3.0
    if want == 0:
        m = s == 0
    elif want == 1:
        m = s == 1
    elif want == 2:
        m = s == 2
    elif want == 3:
        m = (s == 4) & (f[:, F_QM] >= 0.5)
    elif want == 4:
        m = s == 4
    elif want == 5:
        m = s == 5
    elif want == 6:
        m = s == 6
    elif want == 7:
        m = s == 7
    elif want == 8:
        m = zone01 & (f[:, F_CP] >= 0.5)
    elif want == 9:
        m = (s == 4) & hzone
    elif want == 10:
        m = zone01 & hzone & (f[:, F_OE] >= 0.5)
    elif want == 11:
        m = zone01 & fresh & hzone & _htf_aligned(d, g) & strong_dep
    elif want == 12:
        m = zone01 & fresh & (f[:, F_SWEEP] >= 0.5) & hzone
    elif want == 13:
        m = zone01 & (f[:, F_BOS] >= 0.5)
    elif want == 14:
        m = zone01 & fresh & hzone
    elif want == 15:
        m = zone01 & fresh & strong_dep & sdok & clear
    elif want == 16:
        m = zone01 & fresh & (f[:, F_CP] >= 0.5) & _htf_aligned(d, g) & strong_dep & opp3 & (f[:, F_SCORE] >= 3.0)
    else:
        m = np.zeros(len(s), dtype=bool)
    return np.asarray(m, dtype=bool)


def compact(ev, mask):
    out = {}
    for k, v in ev.items():
        if isinstance(v, np.ndarray) and len(v) == len(mask) and v.ndim >= 1:
            out[k] = np.ascontiguousarray(v[mask])
    return out


# --------------------------------------------------------------------------
# Loader and full event build
# --------------------------------------------------------------------------

def build_events(bars1m, tf_name, htf):
    """Detect zones and build the annotated event table for one symbol/TF."""
    tf_min = se.TF_MIN[tf_name]
    tf_ms = tf_min * 60000.0
    bars = bars1m if tf_min == 1 else se.resample(bars1m, tf_min)
    o = np.ascontiguousarray(bars['open'], dtype=np.float64)
    h = np.ascontiguousarray(bars['high'], dtype=np.float64)
    l = np.ascontiguousarray(bars['low'], dtype=np.float64)
    c = np.ascontiguousarray(bars['close'], dtype=np.float64)
    n = len(c)
    atr = se.wilder_atr(h, l, c, 14)
    adx, pdi, mdi = wilder_dmi(h, l, c, 14)
    zones = sz.detect_zones(bars, atr)
    # over-extension looks back ten days (3 CPs need days to form on 1m/5m)
    oe_up, oe_dn = oe_counts(zones, n, int(10 * 1440 / tf_min))
    cap = max(30000, n // 4)
    ev_bar = np.empty(cap, dtype=np.int64)
    ev_dir = np.empty(cap, dtype=np.int8)
    ev_entry = np.empty(cap)
    ev_stop = np.empty(cap)
    ev_risk = np.empty(cap)
    ev_setup = np.empty(cap, dtype=np.int16)
    ev_feat = np.zeros((cap, NF))
    ev_htf = np.zeros((cap, NH))
    sweep_long = np.zeros(n, dtype=np.int8)
    sweep_short = np.zeros(n, dtype=np.int8)
    bos_long = np.zeros(n, dtype=np.int8)
    bos_short = np.zeros(n, dtype=np.int8)
    cnt = gen_price_events(o, h, l, c, atr, adx, pdi, mdi,
                           ev_bar, ev_dir, ev_entry, ev_stop, ev_risk, ev_setup,
                           ev_feat, cap, sweep_long, sweep_short, bos_long, bos_short)
    cnt = gen_zone_events(o, h, l, c, atr, adx, pdi, mdi,
                          zones['start'], zones['end'], zones['dir'], zones['prox'],
                          zones['dist'], zones['base'], zones['score'], zones['dep_atr'],
                          zones['cp'], zones['touch1'], zones['touch2'], zones['touches'],
                          oe_up, oe_dn, sweep_long, sweep_short, bos_long, bos_short,
                          ev_bar, ev_dir, ev_entry, ev_stop, ev_risk, ev_setup,
                          ev_feat, cnt, cap)
    ev_bar = ev_bar[:cnt]
    ev_dir = ev_dir[:cnt]
    ev_entry = ev_entry[:cnt]
    ev_stop = ev_stop[:cnt]
    ev_risk = ev_risk[:cnt]
    ev_setup = ev_setup[:cnt]
    ev_feat = ev_feat[:cnt]
    ev_htf = ev_htf[:cnt]
    order = np.argsort(ev_bar, kind='stable')
    ev_bar = np.ascontiguousarray(ev_bar[order])
    ev_dir = np.ascontiguousarray(ev_dir[order])
    ev_entry = np.ascontiguousarray(ev_entry[order])
    ev_stop = np.ascontiguousarray(ev_stop[order])
    ev_risk = np.ascontiguousarray(ev_risk[order])
    ev_setup = np.ascontiguousarray(ev_setup[order])
    ev_feat = np.ascontiguousarray(ev_feat[order])
    ev_htf = np.ascontiguousarray(ev_htf[order])
    hb = htf['bars']
    hz = htf['zones']
    annotate_events(ev_bar, ev_dir, ev_entry, ev_risk, ev_htf, cnt,
                    np.ascontiguousarray(bars['ts'], dtype=np.int64), tf_ms,
                    np.ascontiguousarray(hb['ts'], dtype=np.int64), htf['step'],
                    htf['strict'], htf['ema_dir'], htf['sd_hi'], htf['sd_lo'],
                    hz['start'], hz['end'], hz['dir'], hz['prox'], hz['dist'], hz['touch1'],
                    zones['start'], zones['end'], zones['dir'], zones['prox'])
    ev = dict(bar=ev_bar, dir=ev_dir, entry=ev_entry, stop=ev_stop, risk=ev_risk,
              setup=ev_setup, feat=ev_feat, htf=ev_htf)
    ctx = dict(
        tf_name=tf_name, tf_ms=tf_ms, bars=bars, atr=atr, adx=adx,
        month=se.month_codes(bars['ts'], tf_ms),
        day=se.day_index(bars['ts'], tf_ms),
        zones=zones, htf=htf, n_events=cnt,
    )
    return ev, ctx


def run_sim(ev, ctx, spec, target_mode=2, htf_mode=0, fresh_mode=0, dep_min=0.0,
            base_max=0, width_max=0.0, opp_min=0.0, sd_mode=0, path_mode=0,
            adx_min=0.0, score_min=0, cp_mode=0, session_mode=0,
            want_trades=0):
    """Run one simulation on a compact event table and return a dict."""
    b = ctx['bars']
    n = len(b['close'])
    monthly_eq = np.empty(60)
    if want_trades == 1:
        cap = n // 2 + 16
        tr_e = np.empty(cap, dtype=np.int64)
        tr_x = np.empty(cap, dtype=np.int64)
        tr_r = np.empty(cap)
    else:
        tr_e = np.empty(1, dtype=np.int64)
        tr_x = np.empty(1, dtype=np.int64)
        tr_r = np.empty(1)
    res = sim_events(
        b['open'], b['high'], b['low'], b['close'], b['ts'],
        float(ctx['tf_ms']), float(SPLIT_MS), ctx['month'], ctx['day'],
        ev['bar'], ev['dir'], ev['entry'], ev['stop'], ev['risk'], ev['feat'], ev['htf'],
        len(ev['bar']), target_mode, htf_mode, fresh_mode, dep_min, float(base_max),
        width_max, opp_min, sd_mode, path_mode, adx_min, float(score_min), cp_mode,
        session_mode, spec['spread'], spec['commission_rt'], spec['lot_size'],
        spec['leverage'], monthly_eq, tr_e, tr_x, tr_r, want_trades)
    (net_pct, is_pct, oos_pct, n_trades, is_tr, oos_tr, wins, losses, win_rate,
     pf, max_dd, pos_m, neg_m, flat_m, sum_r, is_r, oos_r, final_eq) = res
    out = dict(net_pct=net_pct, is_pct=is_pct, oos_pct=oos_pct, trades=int(n_trades),
               trades_is=int(is_tr), trades_oos=int(oos_tr), wins=int(wins),
               losses=int(losses), win_rate=win_rate, profit_factor=pf,
               max_dd_pct=max_dd, pos_months=pos_m, neg_months=neg_m,
               flat_months=flat_m, sum_r=sum_r, is_sum_r=is_r, oos_sum_r=oos_r,
               final_equity=final_eq)
    if want_trades == 1:
        k = min(int(n_trades), len(tr_e))
        out['trades_list'] = (tr_e[:k].copy(), tr_x[:k].copy(), tr_r[:k].copy())
    return out
