"""Prop-challenge filter and risk evaluator for the ATR scalp and NDX SP2L+BTB study.

Definitions
-----------
* HTF trend/momentum: EMA50/EMA200 price side, EMA slope (5 HTF bars), strict
  fractal swing structure (same as run_btb.htf_dirs), RSI(14) side, ADX(14)>=20.
  All mapped to the base bar with only HTF bars that are closed at base close.
* Ichimoku 10/30/60/30: Tenkan 10, Kijun 30, Senkou B 60, displacement 30.
  Cloud at bar i is spanA/B computed 30 bars earlier (no look-ahead).
* Levels: prior UTC day H/L, prior calendar week H/L, previous completed UTC
  session H/L (Asia 00-07, London 07-16, NY 13:30-21), round numbers, rolling
  100-bar swing H/L (confirmed 5 bars back), current UTC day open.
* Prop metrics: 00:00 UTC = broker day boundary (assumption). Daily and total
  drawdown use closed-trade realized equity, not intrabar mark-to-market.
"""
import numpy as np
from numba import njit

import scalp_engine as se
import btb_engine as be
import run_btb as rb

DAY_MS = se.DAY_MS
MIN_MS = 60_000
INIT = se.INITIAL_EQUITY
SPLIT = se.SPLIT_MS

TGT_NAMES = ['fixed_1R', 'fixed_2R', 'fixed_3R', 'mom_adx', 'mom_leg',
             'mom_either', 'half_1R_BE_3R']


# ---------------------------------------------------------------------------
# Numba helpers
# ---------------------------------------------------------------------------

@njit(cache=True)
def roll_max(a, p):
    n = len(a)
    out = np.full(n, np.nan)
    for i in range(n):
        m = a[i]
        lo = i - p + 1
        if lo < 0:
            lo = 0
        for j in range(lo, i):
            if a[j] > m:
                m = a[j]
        out[i] = m
    return out


@njit(cache=True)
def roll_min(a, p):
    n = len(a)
    out = np.full(n, np.nan)
    for i in range(n):
        m = a[i]
        lo = i - p + 1
        if lo < 0:
            lo = 0
        for j in range(lo, i):
            if a[j] < m:
                m = a[j]
        out[i] = m
    return out


@njit(cache=True)
def sim_events(o, h, l, c, ts, tf_ms, ev_bar, ev_dir, ev_entry, ev_stop,
               ev_risk, ev_sadx, ev_sleg, n_ev, tgt_mode, spread, comm_rt,
               lot_size, leverage, tr_ent, tr_ext, tr_r, cap_tr):
    """One-position event simulator with stop-first rule and R accounting."""
    n = len(c)
    cash = INIT
    last_exit = -1
    nt = 0
    half_spread = spread * 0.5
    half_comm = comm_rt * 0.5
    for e in range(n_ev):
        b = ev_bar[e]
        if b < last_exit or b + 1 >= n:
            continue
        if cash <= 0.05 * INIT:
            break
        d = ev_dir[e]
        entry = ev_entry[e]
        dist = ev_risk[e]
        if dist < spread:
            dist = spread
        eq_before = cash
        units = eq_before * se.RISK_PER_TRADE / dist
        if leverage > 0.0:
            cap_u = eq_before * leverage / entry
            if units > cap_u:
                units = cap_u
        if units <= 0.0:
            continue
        ec = half_spread * units
        if lot_size > 0.0:
            ec += (units / lot_size) * half_comm
        cash -= ec
        trade_pnl = -ec
        units_orig = units
        units_rem = units
        risk_d = units_orig * dist
        stop_px = ev_stop[e]
        r1 = entry + d * dist
        r2 = entry + d * 2.0 * dist
        r3 = entry + d * 3.0 * dist
        strong = 1
        half = 0
        tgt = r1
        if tgt_mode == 0:
            tgt = r1
        elif tgt_mode == 1:
            tgt = r2
        elif tgt_mode == 2:
            tgt = r3
        elif tgt_mode == 3:
            tgt = r3 if ev_sadx[e] == 1 else r1
        elif tgt_mode == 4:
            tgt = r3 if ev_sleg[e] == 1 else r1
        elif tgt_mode == 5:
            tgt = r3 if (ev_sadx[e] == 1 or ev_sleg[e] == 1) else r1
        else:
            half = 1
            tgt = r3
        partial_done = 0
        last_swap_day = ((ts[b] + tf_ms) // DAY_MS)
        exit_time = ts[n - 1] + tf_ms
        i = b + 1
        while i < n:
            di = (ts[i] + tf_ms) // DAY_MS
            if di > last_swap_day:
                sw = units_rem * o[i] * se.SWAP_PER_DAY * (di - last_swap_day)
                cash -= sw
                trade_pnl -= sw
                last_swap_day = di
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
                    exit_time = ts[i] + tf_ms
                    break
                if half == 1 and partial_done == 0 and h[i] >= r1:
                    fill = r1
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
                elif half == 1 and partial_done == 1 and h[i] >= r3:
                    fill = r3
                    if o[i] > fill:
                        fill = o[i]
                    xc = half_spread * units_rem
                    if lot_size > 0.0:
                        xc += (units_rem / lot_size) * half_comm
                    gross = (fill - entry) * units_rem
                    cash += gross - xc
                    trade_pnl += gross - xc
                    units_rem = 0.0
                    exit_time = ts[i] + tf_ms
                    break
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
                    exit_time = ts[i] + tf_ms
                    break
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
                    exit_time = ts[i] + tf_ms
                    break
                if half == 1 and partial_done == 0 and l[i] <= r1:
                    fill = r1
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
                elif half == 1 and partial_done == 1 and l[i] <= r3:
                    fill = r3
                    if o[i] < fill:
                        fill = o[i]
                    xc = half_spread * units_rem
                    if lot_size > 0.0:
                        xc += (units_rem / lot_size) * half_comm
                    gross = (entry - fill) * units_rem
                    cash += gross - xc
                    trade_pnl += gross - xc
                    units_rem = 0.0
                    exit_time = ts[i] + tf_ms
                    break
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
                    exit_time = ts[i] + tf_ms
                    break
            i += 1
        # time exit at last bar if still open
        if units_rem > 0.0:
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
        last_exit = i
        rr = trade_pnl / risk_d if risk_d > 0.0 else 0.0
        if nt < cap_tr:
            tr_ent[nt] = ts[b] + tf_ms
            tr_ext[nt] = exit_time
            tr_r[nt] = rr
        nt += 1
    return nt


# ---------------------------------------------------------------------------
# Indicators / feature packs
# ---------------------------------------------------------------------------

def month_idx(ms):
    t = np.asarray(ms, dtype=np.int64) // 1000
    days = t // 86400
    z = days + 719468
    era = z // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    y = yoe + era * 400
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    m = mp + 3 - 12 * (mp // 10)
    year = y + (mp >= 10)
    return ((year - 2021) * 12 + (m - 1)).astype(np.int64)


def ichimoku_arrays(o, h, l, c):
    ten = (roll_max(h, 10) + roll_min(l, 10)) * 0.5
    kij = (roll_max(h, 30) + roll_min(l, 30)) * 0.5
    sa = (ten + kij) * 0.5
    sb = (roll_max(h, 60) + roll_min(l, 60)) * 0.5
    n = len(c)
    disp = 30
    ca = np.full(n, np.nan)
    cb = np.full(n, np.nan)
    ca[disp:] = sa[:-disp]
    cb[disp:] = sb[:-disp]
    return dict(ten=ten, kij=kij, ca=ca, cb=cb, disp=disp)


def ichi_conditions(c, ich, atr):
    ca = ich['ca']
    cb = ich['cb']
    ten = ich['ten']
    kij = ich['kij']
    disp = ich['disp']
    n = len(c)
    ok = (~np.isnan(ca)) & (~np.isnan(cb)) & (~np.isnan(ten)) & (~np.isnan(kij))
    top = np.maximum(ca, cb)
    bot = np.minimum(ca, cb)
    col = ca > cb
    col_prev = np.zeros(n, dtype=bool)
    col_prev[10:] = col[:-10]
    ch_long = np.zeros(n, dtype=bool)
    ch_short = np.zeros(n, dtype=bool)
    ch_long[disp:] = c[disp:] > c[:-disp]
    ch_short[disp:] = c[disp:] < c[:-disp]
    out = {}
    out['cloud'] = (ok & (c > top), ok & (c < bot))
    out['color'] = (ok & col, ok & (~col))
    out['tk'] = (ok & (ten > kij), ok & (ten < kij))
    out['chikou'] = (ok & ch_long, ok & ch_short)
    out['twist'] = (ok & col & (~col_prev), ok & (~col) & col_prev)
    near = ok & (np.abs(c - kij) <= 1.0 * atr)
    out['kijun_near'] = (near, near)
    out['kijun_side'] = (ok & (c > kij), ok & (c < kij))
    return out


def map_htf(htf, vals, base_ts, base_tf_ms, htf_min):
    step = htf_min * MIN_MS
    T = base_ts + base_tf_ms
    p = np.searchsorted(htf['ts'] + step, T, side='right') - 1
    out = np.full(len(base_ts), np.nan)
    ok = p >= 0
    out[ok] = vals[p[ok]]
    return out


def htf_conditions(bars1m, base_bars, base_tf_ms, htf_min, close):
    htf = se.resample(bars1m, htf_min)
    ts = htf['ts']
    c = htf['close']
    h = htf['high']
    l = htf['low']
    nh = len(ts)
    e50 = se.ema_np(c, 50)
    e200 = se.ema_np(c, 200)
    s50 = np.full(nh, np.nan)
    s200 = np.full(nh, np.nan)
    s50[5:] = e50[5:] - e50[:-5]
    s200[5:] = e200[5:] - e200[:-5]
    rsi = se.wilder_rsi(c, 14)
    adx = se.wilder_adx(h, l, c, 14)
    # strict fractal swing structure (same as run_btb.htf_dirs)
    strict = np.zeros(nh, dtype=np.int8)
    sh1 = sh2 = sl1 = sl2 = np.nan
    for i in range(nh):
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
                strict[i] = 1
            elif sh1 < sh2 and sl1 < sl2:
                strict[i] = -1
    base_ts = base_bars['ts']
    m = lambda v: map_htf(htf, v, base_ts, base_tf_ms, htf_min)
    me50 = m(e50)
    me200 = m(e200)
    ms50 = m(s50)
    ms200 = m(s200)
    mstr = m(strict.astype(float))
    mrsi = m(rsi)
    madx = m(adx)
    out = {}
    out['ema50'] = (close > me50, close < me50)
    out['ema200'] = (close > me200, close < me200)
    out['slope50'] = (ms50 > 0, ms50 < 0)
    out['slope200'] = (ms200 > 0, ms200 < 0)
    out['struct'] = (mstr == 1, mstr == -1)
    out['rsi'] = (mrsi > 50, mrsi < 50)
    adx_ok = madx >= 20
    out['adx20'] = (adx_ok, adx_ok)
    return out


def ichi_mapped_conditions(bars1m, base_bars, base_tf_ms, ltf_min, close):
    ltf = se.resample(bars1m, ltf_min)
    ich = ichimoku_arrays(ltf['open'], ltf['high'], ltf['low'], ltf['close'])
    atr = se.wilder_atr(ltf['high'], ltf['low'], ltf['close'], 14)
    cond = ichi_conditions(ltf['close'], ich, atr)
    base_ts = base_bars['ts']
    m = lambda v: map_htf(ltf, v.astype(float), base_ts, base_tf_ms, ltf_min)
    cl = m(cond['cloud'][0]) > 0.5
    cs = m(cond['cloud'][1]) > 0.5
    return dict(cloud=(cl, cs))


def group_hl(T, day, h, l):
    """High/low per integer day key. Returns dict key->(hi,lo)."""
    order = np.argsort(day, kind='stable')
    d = day[order]
    change = np.flatnonzero(np.diff(d)) + 1
    starts = np.r_[0, change]
    keys = d[starts]
    hh = np.maximum.reduceat(h[order], starts)
    ll = np.minimum.reduceat(l[order], starts)
    return dict(zip(keys.tolist(), zip(hh.tolist(), ll.tolist())))


def prev_session_levels(day, mod, h, l, start, end):
    """Previous completed session H/L for every bar."""
    # aggregate per (day) for bars in [start,end)
    sel = (mod >= start) & (mod < end)
    dsel = day[sel]
    if len(dsel) == 0:
        return np.full(len(day), np.nan), np.full(len(day), np.nan)
    order = np.argsort(dsel, kind='stable')
    ds = dsel[order]
    change = np.flatnonzero(np.diff(ds)) + 1
    starts = np.r_[0, change]
    keys = ds[starts]
    hh = np.maximum.reduceat(h[order], starts)
    ll = np.minimum.reduceat(l[order], starts)
    # bar belongs to previous session day if current minute >= end, else day-1
    sid = np.where(mod >= end, day, day - 1)
    # if outside after end and no session that day yet? previous completed day-1 is
    # still the last completed session, so sid=day is only right once today's
    # session has ended and data exists. Use lookup, fall back to day-1.
    lookup_h = dict(zip(keys.tolist(), hh.tolist()))
    lookup_l = dict(zip(keys.tolist(), ll.tolist()))
    out_h = np.full(len(day), np.nan)
    out_l = np.full(len(day), np.nan)
    for i in range(len(day)):
        k = int(sid[i])
        if k in lookup_h:
            out_h[i] = lookup_h[k]
            out_l[i] = lookup_l[k]
        elif (k - 1) in lookup_h:
            out_h[i] = lookup_h[k - 1]
            out_l[i] = lookup_l[k - 1]
    return out_h, out_l


def nearest_above_below(c, above, below):
    a = np.asarray(above, dtype=float)
    b = np.asarray(below, dtype=float)
    up = np.where(a > c, a, np.inf)
    dn = np.where(b < c, b, -np.inf)
    return up, dn


class FeaturePack:
    """All filter conditions on the base bars, as (long_bool, short_bool) pairs."""

    def __init__(self, bars1m, ctx, symbol, htf_specs, ltf_for_ichi):
        bars = ctx['bars']
        self.ctx = ctx
        self.bars = bars
        ts = bars['ts']
        tf_ms = ctx['tf_ms']
        c = bars['close']
        h = bars['high']
        l = bars['low']
        o = bars['open']
        atr = ctx['atr14']
        self.close = c
        self.atr = atr
        self.cond = {}
        # --- HTF ---
        for label, hmin in htf_specs:
            hc = htf_conditions(bars1m, bars, tf_ms, hmin, c)
            for k, v in hc.items():
                self.cond[f'{label}_{k}'] = v
            if label in ('5m', '15m', '1h'):
                hci = ichi_mapped_conditions(bars1m, bars, tf_ms, hmin, c)
                self.cond[f'ichi_{label}_cloud'] = hci['cloud']
        # --- Ichimoku entry TF ---
        ich = ichimoku_arrays(o, h, l, c)
        ic = ichi_conditions(c, ich, atr)
        for k, v in ic.items():
            self.cond[f'ichi_{k}'] = v
        if ltf_for_ichi:
            lc = ichi_mapped_conditions(bars1m, bars, tf_ms, ltf_for_ichi, c)
            self.cond['ltf_cloud'] = lc['cloud']
        # --- levels ---
        T = ts + tf_ms
        day = T // DAY_MS
        mod = ((T % DAY_MS) // MIN_MS).astype(np.int64)
        dow_bar = (day + 3) % 7
        no_wk = (dow_bar != 5) & (dow_bar != 6)
        self.cond['no_weekend'] = (no_wk, no_wk)
        pdh, pdl = rb.prev_day_levels(bars, tf_ms)
        # prior calendar week (Monday start)
        week = (day - ((day + 3) % 7)) // 7
        whl = group_hl(T, week, h, l)
        wkeys = np.array(sorted(whl.keys()), dtype=np.int64)
        wk_pos = np.searchsorted(wkeys, week)
        pwh = np.full(len(c), np.nan)
        pwl = np.full(len(c), np.nan)
        okw = wk_pos > 0
        pwh[okw] = [whl[int(wkeys[k - 1])][0] for k in wk_pos[okw]]
        pwl[okw] = [whl[int(wkeys[k - 1])][1] for k in wk_pos[okw]]
        # sessions
        ah, al = prev_session_levels(day, mod, h, l, 0, 420)
        lh, ll = prev_session_levels(day, mod, h, l, 420, 960)
        nh, nl = prev_session_levels(day, mod, h, l, 810, 1260)
        sh_stack = np.vstack([ah, lh, nh])
        sl_stack = np.vstack([al, ll, nl])
        with np.errstate(invalid='ignore'):
            sh_above = np.where(np.any(sh_stack > c, axis=0),
                                np.min(np.where(sh_stack > c, sh_stack, np.inf), axis=0), np.nan)
            sl_below = np.where(np.any(sl_stack < c, axis=0),
                                np.max(np.where(sl_stack < c, sl_stack, -np.inf), axis=0), np.nan)
        # round numbers
        step = {'DAXEUR': 100.0, 'ETHUSD': 50.0, 'NDXUSD': 50.0}.get(symbol, 10.0)
        rnd_up = (np.floor(c / step) + 1.0) * step
        rnd_dn = (np.ceil(c / step) - 1.0) * step
        # swing highs/lows (100-bar rolling, confirmed 5 bars back)
        rmax = roll_max(h, 100)
        rmin = roll_min(l, 100)
        swh = np.full(len(c), np.nan)
        swl = np.full(len(c), np.nan)
        swh[5:] = rmax[:-5]
        swl[5:] = rmin[:-5]
        # daily open
        dorder = np.argsort(day, kind='stable')
        ds = day[dorder]
        change = np.flatnonzero(np.diff(ds)) + 1
        starts = np.r_[0, change]
        dkeys = ds[starts]
        dopens = o[dorder][starts]
        dop = dict(zip(dkeys.tolist(), dopens.tolist()))
        dopen = np.array([dop[int(x)] for x in day], dtype=float)
        self.dopen = dopen
        self.cond['dopen_side'] = (c > dopen, c < dopen)
        # rooms to levels in ATR units
        fam = {
            'pd': nearest_above_below(c, pdh, pdl),
            'pw': nearest_above_below(c, pwh, pwl),
            'sess': nearest_above_below(c, sh_above, sl_below),
            'round': nearest_above_below(c, rnd_up, rnd_dn),
            'swing': nearest_above_below(c, swh, swl),
        }
        rooms = {}
        with np.errstate(divide='ignore', invalid='ignore'):
            for k, (up, dn) in fam.items():
                ru = np.where(np.isfinite(up), (up - c) / atr, np.inf)
                rd = np.where(np.isfinite(dn), (c - dn) / atr, np.inf)
                rooms[k] = (ru, rd)
                self.cond[f'lvl_{k}_clear05'] = (ru >= 0.5, rd >= 0.5)
                self.cond[f'lvl_{k}_clear10'] = (ru >= 1.0, rd >= 1.0)
                nearL = (ru >= 0.5) & (ru <= 1.5)
                nearS = (rd >= 0.5) & (rd <= 1.5)
                self.cond[f'lvl_{k}_target'] = (nearL, nearS)
        all_ru = np.minimum.reduce([rooms[k][0] for k in rooms])
        all_rd = np.minimum.reduce([rooms[k][1] for k in rooms])
        self.cond['lvl_all_clear05'] = (all_ru >= 0.5, all_rd >= 0.5)
        self.cond['lvl_all_clear10'] = (all_ru >= 1.0, all_rd >= 1.0)
        self.cond['lvl_all_clear15'] = (all_ru >= 1.5, all_rd >= 1.5)
        near_all_L = (all_ru >= 0.5) & (all_ru <= 1.5)
        near_all_S = (all_rd >= 0.5) & (all_rd <= 1.5)
        self.cond['lvl_all_target'] = (near_all_L, near_all_S)
        # reclaim: close crosses PDH/PWH (long) or PDL/PWL (short) in last 5 bars
        back = np.zeros(len(c), dtype=bool)
        back[5:] = c[:-5] <= pdh[5:]
        bsh = np.zeros(len(c), dtype=bool)
        bsh[5:] = c[:-5] >= pdl[5:]
        bwp = np.zeros(len(c), dtype=bool)
        bwp[5:] = c[:-5] <= pwh[5:]
        bws = np.zeros(len(c), dtype=bool)
        bws[5:] = c[:-5] >= pwl[5:]
        with np.errstate(invalid='ignore'):
            rl = ((c > pdh) & back) | ((c > pwh) & bwp)
            rs = ((c < pdl) & bsh) | ((c < pwl) & bws)
        self.cond['lvl_reclaim'] = (rl, rs)


def make_mask(sig, cond):
    L, S = cond
    return np.where(sig == 1, L, np.where(sig == -1, S, False)).astype(np.uint8)


def event_pass(ev_dir, ev_bar, cond):
    L, S = cond
    return np.where(ev_dir == 1, L[ev_bar], S[ev_bar])


# ---------------------------------------------------------------------------
# Prop evaluation
# ---------------------------------------------------------------------------

def prop_eval(ent, ext, rr, risk):
    ent = np.asarray(ent, dtype=np.int64)
    ext = np.asarray(ext, dtype=np.int64)
    rr = np.asarray(rr, dtype=float)
    n = len(rr)
    out = dict(trades=0, trades_is=0, trades_oos=0, win_rate=0.0, profit_factor=0.0,
               net_pct=0.0, is_pct=0.0, oos_pct=0.0, max_dd_pct=0.0,
               max_daily_dd_pct=0.0, breach5_pct=0.0, breach12_pct=0.0,
               max_dd_days=0.0, max_loss_streak=0, pos_months=0,
               tick_share_pct=0.0, weekend_trades=0, final_equity=INIT)
    if n == 0:
        return out
    eq = INIT
    peak = INIT
    peak_t = int(ent[0])
    max_dd = 0.0
    max_dd_days = 0.0
    cur_day = int(ext[0] // DAY_MS)
    day_start = INIT
    day_min = INIT
    breach_days = set()
    traded_days = set()
    total_breach = False
    max_daily = 0.0
    streak = 0
    max_streak = 0
    wins = 0
    gp = gl = 0.0
    tick_pnl = 0.0
    weekend = 0
    month_eq = {}
    is_eq = None
    last_is_eq = INIT
    for k in range(n):
        exday = int(ext[k] // DAY_MS)
        if exday != cur_day:
            cur_day = exday
            day_start = eq
            day_min = eq
        traded_days.add(exday)
        pnl = eq * risk * rr[k] if eq > 0 else 0.0
        eq += pnl
        if eq < 0:
            eq = 0.0
        day_min = min(day_min, eq)
        if day_start > 0:
            dd_day = (day_start - day_min) / day_start
            if dd_day > max_daily:
                max_daily = dd_day
            if dd_day >= 0.05:
                breach_days.add(exday)
        if eq <= 0.88 * INIT:
            total_breach = True
        if eq > peak:
            peak = eq
            peak_t = int(ext[k])
        dd = (peak - eq) / peak if peak > 0 else 0.0
        if dd > max_dd:
            max_dd = dd
        dd_days = (int(ext[k]) - peak_t) / DAY_MS
        if dd_days > max_dd_days:
            max_dd_days = dd_days
        if pnl < 0:
            streak += 1
            if streak > max_streak:
                max_streak = streak
        else:
            streak = 0
        if pnl > 0:
            wins += 1
            gp += pnl
        elif pnl < 0:
            gl -= pnl
        if ent[k] < SPLIT:
            is_eq = eq
            last_is_eq = eq
        if ext[k] - ent[k] < 30_000:
            tick_pnl += pnl
        # weekend crypto check
        eday = int(ent[k] // DAY_MS)
        dow = (eday + 3) % 7
        if dow in (5, 6):
            weekend += 1
        month_eq[int(month_idx(ext[k]))] = eq
    final = eq
    if is_eq is None:
        is_eq = INIT
    is_pct = (is_eq / INIT - 1.0) * 100.0
    oos_pct = (final / is_eq - 1.0) * 100.0 if is_eq > 0 else 0.0
    net_pct = (final / INIT - 1.0) * 100.0
    pf = gp / gl if gl > 0 else (1e12 if gp > 0 else 0.0)
    # positive months over 60 calendar months, carry forward
    pos_m = 0
    prev = INIT
    cur = INIT
    for mi in range(60):
        if mi in month_eq:
            cur = month_eq[mi]
        if cur > prev + 1e-9:
            pos_m += 1
        prev = cur
    net_pnl = final - INIT
    tick_share = (tick_pnl / net_pnl * 100.0) if net_pnl > 0 else 0.0
    out.update(
        trades=n, trades_is=int(np.sum(ent < SPLIT)),
        trades_oos=int(np.sum(ent >= SPLIT)),
        win_rate=wins / n * 100.0, profit_factor=pf,
        net_pct=net_pct, is_pct=is_pct, oos_pct=oos_pct,
        max_dd_pct=max_dd * 100.0, max_daily_dd_pct=max_daily * 100.0,
        breach5_pct=(len(breach_days) / len(traded_days) * 100.0) if traded_days else 0.0,
        breach12_pct=100.0 if total_breach else 0.0,
        max_dd_days=max_dd_days, max_loss_streak=max_streak, pos_months=pos_m,
        tick_share_pct=tick_share, weekend_trades=weekend, final_equity=final,
    )
    return out


def make_row(meta, trades):
    ent, ext, rr = trades
    out = dict(meta)
    p1 = prop_eval(ent, ext, rr, 0.01)
    p05 = prop_eval(ent, ext, rr, 0.005)
    p3 = prop_eval(ent, ext, rr, 0.03)
    for k, v in p1.items():
        out[k] = v
    out['breach5_05'] = p05['breach5_pct']
    out['breach12_05'] = p05['breach12_pct']
    out['max_daily_dd_05'] = p05['max_daily_dd_pct']
    out['net_pct_05'] = p05['net_pct']
    out['breach5_3'] = p3['breach5_pct']
    out['breach12_3'] = p3['breach12_pct']
    out['max_daily_dd_3'] = p3['max_daily_dd_pct']
    out['net_pct_3'] = p3['net_pct']
    return out


def and_cond(conds):
    L = conds[0][0].copy()
    S = conds[0][1].copy()
    for c in conds[1:]:
        L &= c[0]
        S &= c[1]
    return (L, S)


def trades_from_runner(res):
    if res['trades'] == 0:
        z = np.zeros(0, dtype=np.int64)
        return (z, z.copy(), np.zeros(0, dtype=float))
    ent, ext, _d, rr = res['trades_list']
    return (ent, ext, rr)
