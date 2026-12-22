"""Event engine for Pro BTB and Micro MAP (Salehfxt plans).

Completed bars only. No look-ahead: every event is emitted at the close of the
bar that confirms it and simulated from the next bar onward.

Rules coded here (also documented in results/REPORT_PROBTB_MICROMAP.md):
  BE zone: a strong break candle (range >= spike_atr*ATR14, body >= 55% of
    range) closes beyond the high (long) / low (short) of the prior local
    candle k (lookback 5). Long zone = [high[k], close[b]]; short zone =
    [close[b], low[k]]. This is the gap/imbalance body above the broken high /
    below the broken low. Zone lives max_age bars (8 hours) and dies on a close
    through its far side by 0.5 ATR.
  Struct break: the strong candle closes beyond the last confirmed fractal
    swing high/low (S=3).
  MTR: for a long break, the broken swing high was followed by a confirmed
    lower low (swing low below the previous swing low); short mirror (broken
    swing low followed by a higher high).
  Pro BTB triggers after price returns to the BE zone:
    3-push = at least 3 LH/LL bars (long) or HH/HL bars (short) in the 6 bars
      before a strong confirmation candle closing beyond the prior bar; entry
      at confirmation close, stop beyond confirmation candle.
    SP2L = BTB/SP2L break-retest-trigger events (btb_engine.gen_events, S=3)
      that occur in the zone after the return, same direction.
  Micro MAP triggers:
    Spike leg = strong candle (range >= 1 ATR, body >= 55% range) sets leg
      direction; opposite strong candle resets it.
    H/L entry = latest pullback candle with LH/LL (long) or HH/HL (short) in
      the leg; trigger when price takes its high/low. Entry at trigger close,
      stop beyond the micro candle. H1/H2/H3 = 1 + consecutive micro triggers
      that hit their stop; target hit resets the count; after H3 stop reset.
    Pin bar = micro candle with body <= 35% range and one shadow >= 2x the
      other (long: lower shadow at least 0.5 range; short mirror).
    BE-zone micro = an H/L trigger whose bar is inside an active BE zone after
      the first return. A second signal in the same zone is only counted when
      the protected high/low behind the zone has not been swept since the zone
      formed (guard intact).
"""
import bisect
import numpy as np

import scalp_engine as se
import btb_engine as be
import run_btb as rb

HTF_FOR = {'1m': 15, '5m': 60, '15m': 60, '60m': 240}
SL_BUF = 0.10
TOUCH_ATR = 0.05
ZONE_INVALID_ATR = 0.50


def prep(bars1m, tf_name):
    """Bars, ATR/DMI and HTF trend for one symbol/timeframe."""
    tf_min = se.TF_MIN[tf_name]
    tf_ms = tf_min * 60_000
    bars = se.resample(bars1m, tf_min) if tf_min > 1 else bars1m
    o, h, l, c = bars['open'], bars['high'], bars['low'], bars['close']
    atr = se.wilder_atr(h, l, c, 14)
    adx, pdi, mdi = be.wilder_dmi(h, l, c, 14)
    htf_s, htf_e = rb.htf_dirs(bars1m, bars['ts'], tf_ms, HTF_FOR[tf_name])
    return dict(tf_name=tf_name, tf_min=tf_min, tf_ms=tf_ms, bars=bars,
                o=o, h=h, l=l, c=c, atr=atr, adx=adx, pdi=pdi, mdi=mdi,
                htf_s=htf_s, htf_e=htf_e,
                month=se.month_codes(bars['ts'], tf_ms),
                day=se.day_index(bars['ts'], tf_ms))


def _new_ev():
    return dict(kind=0, hlevel=0, pin=0, push3=0, in_be=0, zone_sig=1,
                struct=0, mtr=0, spike=0.0, guard=0.0)


def detect_zones(o, h, l, c, atr, tf_min, spike_atr=1.0, S=3, lookback=5,
                 body_ratio=0.55):
    """Find BE zones. Returns list of dicts sorted by confirmation bar."""
    n = len(c)
    if tf_min == 1:
        max_age = 120
    elif tf_min == 5:
        max_age = 96
    elif tf_min == 15:
        max_age = 64
    else:
        max_age = 48
    sh_i, sh_p, sl_i, sl_p = [], [], [], []
    zones = []
    for b in range(2 * S, n):
        s = b - S
        # confirm fractal swing at s (S bars left and right are known at b)
        hi = h[s]
        is_sh = True
        for k in range(s - S, s):
            if h[k] >= hi:
                is_sh = False
                break
        if is_sh:
            for k in range(s + 1, b + 1):
                if h[k] >= hi:
                    is_sh = False
                    break
        if is_sh:
            sh_i.append(s)
            sh_p.append(hi)
        lo = l[s]
        is_sl = True
        for k in range(s - S, s):
            if l[k] <= lo:
                is_sl = False
                break
        if is_sl:
            for k in range(s + 1, b + 1):
                if l[k] <= lo:
                    is_sl = False
                    break
        if is_sl:
            sl_i.append(s)
            sl_p.append(lo)
        if len(sh_i) > 400:
            sh_i = sh_i[-200:]
            sh_p = sh_p[-200:]
            sl_i = sl_i[-200:]
            sl_p = sl_p[-200:]

        a = atr[b]
        if not (a == a) or a <= 0.0:
            continue
        rng = h[b] - l[b]
        body = abs(c[b] - o[b])
        if rng < spike_atr * a or body < body_ratio * rng or body < 0.25 * a:
            continue
        st = b - lookback
        if st < 0:
            st = 0
        k_hi = st
        for k in range(st + 1, b):
            if h[k] > h[k_hi]:
                k_hi = k
        k_lo = st
        for k in range(st + 1, b):
            if l[k] < l[k_lo]:
                k_lo = k

        if c[b] > o[b] and c[b] > h[k_hi] + 0.05 * a:
            top = c[b]
            bot = h[k_hi]
            if top - bot < 0.10 * a:
                continue
            struct = 1 if (sh_i and c[b] > sh_p[-1]) else 0
            mtr = 0
            if sh_i:
                hh_i = sh_i[-1]
                # swing low after the broken high, and the swing low before it
                la = -1
                lb = -1
                for q in range(len(sl_i) - 1, -1, -1):
                    if sl_i[q] > hh_i and la < 0:
                        la = q
                    if sl_i[q] < hh_i:
                        lb = q
                        break
                if la >= 0 and lb >= 0 and sl_p[la] < sl_p[lb]:
                    mtr = 1
            zones.append(dict(dir=1, top=top, bot=bot, conf=b, expire=min(n - 1, b + max_age),
                              struct=struct, mtr=mtr, guard=l[k_hi],
                              spike=rng / a, touch=-1))
        elif c[b] < o[b] and c[b] < l[k_lo] - 0.05 * a:
            bot = c[b]
            top = l[k_lo]
            if top - bot < 0.10 * a:
                continue
            struct = 1 if (sl_i and c[b] < sl_p[-1]) else 0
            mtr = 0
            if sl_i:
                ll_i = sl_i[-1]
                ha = -1
                hb = -1
                for q in range(len(sh_i) - 1, -1, -1):
                    if sh_i[q] > ll_i and ha < 0:
                        ha = q
                    if sh_i[q] < ll_i:
                        hb = q
                        break
                if ha >= 0 and hb >= 0 and sh_p[ha] > sh_p[hb]:
                    mtr = 1
            zones.append(dict(dir=-1, top=top, bot=bot, conf=b, expire=min(n - 1, b + max_age),
                              struct=struct, mtr=mtr, guard=h[k_lo],
                              spike=rng / a, touch=-1))
    return zones


def zone_touch(z, o, h, l, c, atr, start=None, end=None):
    """First bar after confirmation that returns into the zone, or -1."""
    d = z['dir']
    s = z['conf'] + 1 if start is None else start
    e = z['expire'] if end is None else end
    if e >= len(c):
        e = len(c) - 1
    for i in range(s, e + 1):
        a = atr[i]
        if not (a == a) or a <= 0.0:
            continue
        if d == 1:
            if c[i] < z['bot'] - ZONE_INVALID_ATR * a:
                return -1
            if l[i] <= z['top'] + TOUCH_ATR * a and h[i] >= z['bot'] - TOUCH_ATR * a:
                return i
        else:
            if c[i] > z['top'] + ZONE_INVALID_ATR * a:
                return -1
            if h[i] >= z['bot'] - TOUCH_ATR * a and l[i] <= z['top'] + TOUCH_ATR * a:
                return i
    return -1


def map_zones(zones, src_ts, src_tf_ms, dst_ts, dst_tf_ms, o, h, l, c, atr):
    """Map zones from a structure timeframe to entry-timeframe bar indexes."""
    out = []
    dclose = dst_ts + dst_tf_ms
    for z in zones:
        t_conf = src_ts[z['conf']] + src_tf_ms
        t_exp = src_ts[z['expire']] + src_tf_ms
        ci = int(np.searchsorted(dclose, t_conf, side='left'))
        if ci >= len(dst_ts):
            continue
        ei = int(np.searchsorted(dclose, t_exp, side='right')) - 1
        if ei >= len(dst_ts):
            ei = len(dst_ts) - 1
        if ei <= ci:
            continue
        z2 = dict(z)
        z2['conf'] = ci
        z2['expire'] = ei
        z2['touch'] = -1
        out.append(z2)
    out.sort(key=lambda q: q['conf'])
    for z in out:
        z['touch'] = zone_touch(z, o, h, l, c, atr)
    return out


def _push3(h, l, b, d, lookback=6):
    cnt = 0
    s = b - lookback
    if s < 1:
        s = 1
    for t in range(s, b):
        if d == 1:
            if h[t] < h[t - 1] and l[t] < l[t - 1]:
                cnt += 1
        else:
            if h[t] > h[t - 1] and l[t] > l[t - 1]:
                cnt += 1
    return 1 if cnt >= 3 else 0


def btb_events(ctx):
    """SP2L-style break-retest-trigger events on the context bars."""
    o, h, l, c, atr = ctx['o'], ctx['h'], ctx['l'], ctx['c'], ctx['atr']
    n = len(c)
    cap = min(n, 250000)
    z8 = np.zeros(n, dtype=np.int8)
    nan = np.full(n, np.nan)
    arr = [np.zeros(cap, dtype=np.int64), np.zeros(cap, dtype=np.int8),
           np.zeros(cap), np.zeros(cap), np.zeros(cap),
           np.zeros(cap, dtype=np.int8), np.zeros(cap, dtype=np.int8),
           np.zeros(cap, dtype=np.int8), np.zeros(cap, dtype=np.int8),
           np.zeros(cap, dtype=np.int8), np.zeros(cap, dtype=np.int8),
           np.zeros(cap, dtype=np.int8)]
    cnt = be.gen_events(o, h, l, c, atr, ctx['adx'], ctx['pdi'], ctx['mdi'],
                        z8, z8, nan, nan, 3, 1.0, 12, 8, 0.25, 0.5, 0.10, *arr, cap)
    keys = ['bar', 'dir', 'entry', 'stop', 'risk', 'sadx', 'sleg', 'hs', 'he',
            'o10', 'o05', 'path']
    return {k: arr[i][:cnt] for i, k in enumerate(keys)}


def _emit(out, kind, b, d, entry, stop, risk, z=None, **kw):
    if not (risk > 0.0) or not np.isfinite(risk):
        return
    e = _new_ev()
    e.update(kind=kind, bar=int(b), dir=int(d), entry=float(entry),
             stop=float(stop), risk=float(risk))
    if z is not None:
        e['struct'] = int(z['struct'])
        e['mtr'] = int(z['mtr'])
        e['spike'] = float(z['spike'])
        e['guard'] = float(z['guard'])
        e['in_be'] = 1
    e.update(kw)
    out.append(e)


def pro_events(ctx, zones, spike_atr=1.0, btb=None):
    """Pro BTB trigger events (3-push confirmation and SP2L) at BE zones."""
    o, h, l, c, atr = ctx['o'], ctx['h'], ctx['l'], ctx['c'], ctx['atr']
    if btb is None:
        btb = btb_events(ctx)
    btb_bars = btb['bar']
    out = []
    for z in zones:
        if 'touch' not in z or z['touch'] < 0:
            z['touch'] = zone_touch(z, o, h, l, c, atr)
        tb = z['touch']
        if tb < 0:
            continue
        d = z['dir']
        done3 = 0
        # 3-push reversal confirmation
        for i in range(tb, z['expire'] + 1):
            a = atr[i]
            if not (a == a) or a <= 0.0:
                continue
            if d == 1:
                if c[i] < z['bot'] - ZONE_INVALID_ATR * a:
                    break
            else:
                if c[i] > z['top'] + ZONE_INVALID_ATR * a:
                    break
            if done3:
                continue
            rng = h[i] - l[i]
            body = abs(c[i] - o[i])
            if rng < spike_atr * a or body < 0.55 * rng:
                continue
            p3 = _push3(h, l, i, d)
            if not p3:
                continue
            if d == 1 and c[i] > o[i] and c[i] > h[i - 1]:
                entry = c[i]
                stop = l[i] - SL_BUF * a
                _emit(out, 0, i, 1, entry, stop, entry - stop, z, push3=1)
                done3 = 1
            elif d == -1 and c[i] < o[i] and c[i] < l[i - 1]:
                entry = c[i]
                stop = h[i] + SL_BUF * a
                _emit(out, 0, i, -1, entry, stop, stop - entry, z, push3=1)
                done3 = 1
        # SP2L events in the zone after the return
        lo = bisect.bisect_left(btb_bars, tb)
        hi = bisect.bisect_right(btb_bars, z['expire'])
        cnt = 0
        for q in range(lo, hi):
            if int(btb['dir'][q]) != d:
                continue
            b = int(btb_bars[q])
            if b <= z['conf']:
                continue
            _emit(out, 1, b, d, btb['entry'][q], btb['stop'][q], btb['risk'][q], z,
                  push3=_push3(h, l, b, d),
                  spike=float((h[b] - l[b]) / atr[b]) if atr[b] > 0 else 1.0)
            cnt += 1
            if cnt >= 1:
                break
    return out


def _pin(o, h, l, c, m, d):
    rng = h[m] - l[m]
    if rng <= 0.0:
        return 0
    body = abs(c[m] - o[m])
    if body > 0.35 * rng:
        return 0
    up = h[m] - (c[m] if c[m] > o[m] else o[m])
    dn = (c[m] if c[m] < o[m] else o[m]) - l[m]
    if d == 1:
        return 1 if (dn >= 2.0 * up and dn >= 0.5 * rng) else 0
    return 1 if (up >= 2.0 * dn and up >= 0.5 * rng) else 0


def micro_events(ctx, spike_atr=1.0):
    """Micro MAP H1/H2/H3, L1/L2/L3 and pin-bar events (no zone yet)."""
    o, h, l, c, atr = ctx['o'], ctx['h'], ctx['l'], ctx['c'], ctx['atr']
    n = len(c)
    out = []
    leg_dir = 0
    leg_spike = 0.0
    cand_l = -1
    cand_s = -1
    fail_l = 0
    fail_s = 0
    pend_l = None
    pend_s = None
    for b in range(1, n):
        a = atr[b]
        if not (a == a) or a <= 0.0:
            continue
        # resolve earlier micro entries against the current bar (stop first)
        if pend_l is not None:
            stop, tgt, lev = pend_l
            if l[b] <= stop:
                fail_l = lev if lev < 3 else 0
                pend_l = None
            elif h[b] >= tgt:
                fail_l = 0
                pend_l = None
        if pend_s is not None:
            stop, tgt, lev = pend_s
            if h[b] >= stop:
                fail_s = lev if lev < 3 else 0
                pend_s = None
            elif l[b] <= tgt:
                fail_s = 0
                pend_s = None
        rng = h[b] - l[b]
        body = abs(c[b] - o[b])
        # trigger an H/L entry from an existing pullback candle
        if leg_dir == 1 and cand_l >= 0 and h[b] > h[cand_l]:
            if fail_l < 3:
                lev = fail_l + 1
                entry = c[b]
                stop = l[cand_l] - SL_BUF * a
                risk = entry - stop
                if risk > 0.0:
                    prev_hi = np.max(h[max(0, b - 20):b]) if b > 0 else h[b]
                    _emit(out, 2, b, 1, entry, stop, risk, None,
                          hlevel=lev, pin=_pin(o, h, l, c, cand_l, 1),
                          push3=0, spike=float(leg_spike),
                          struct=1 if h[b] > prev_hi else 0)
                    pend_l = (stop, entry + (3.0 if lev == 3 else 2.0) * risk, lev)
            cand_l = -1
        if leg_dir == -1 and cand_s >= 0 and l[b] < l[cand_s]:
            if fail_s < 3:
                lev = fail_s + 1
                entry = c[b]
                stop = h[cand_s] + SL_BUF * a
                risk = stop - entry
                if risk > 0.0:
                    prev_lo = np.min(l[max(0, b - 20):b]) if b > 0 else l[b]
                    _emit(out, 2, b, -1, entry, stop, risk, None,
                          hlevel=lev, pin=_pin(o, h, l, c, cand_s, -1),
                          push3=0, spike=float(leg_spike),
                          struct=1 if l[b] < prev_lo else 0)
                    pend_s = (stop, entry - (3.0 if lev == 3 else 2.0) * risk, lev)
            cand_s = -1
        # strong spike bar can start/extend/switch the leg
        if rng >= spike_atr * a and body >= 0.55 * rng and body >= 0.25 * a:
            if c[b] > o[b]:
                if leg_dir != 1:
                    leg_dir = 1
                    fail_l = 0
                    fail_s = 0
                    pend_s = None
                leg_spike = max(leg_spike, rng / a)
                cand_s = -1
            elif c[b] < o[b]:
                if leg_dir != -1:
                    leg_dir = -1
                    fail_l = 0
                    fail_s = 0
                    pend_l = None
                leg_spike = max(leg_spike, rng / a)
                cand_l = -1
        # latest pullback candle in the active leg
        if leg_dir == 1 and h[b] < h[b - 1] and l[b] < l[b - 1]:
            cand_l = b
        if leg_dir == -1 and h[b] > h[b - 1] and l[b] > l[b - 1]:
            cand_s = b
    return out


def annotate_zones(events, zones, ctx, tol_atr=0.5):
    """Attach BE-zone context to micro/SP2L events; enforce second-signal rule."""
    if not zones:
        return
    o, h, l, c, atr = ctx['o'], ctx['h'], ctx['l'], ctx['c'], ctx['atr']
    confs = [z['conf'] for z in zones]
    for z in zones:
        z['sid'] = 0
    for e in events:
        b = e['bar']
        d = e['dir']
        a = atr[b]
        if not (a == a) or a <= 0.0:
            continue
        tol = tol_atr * a
        idx = bisect.bisect_left(confs, b) - 1
        best = None
        k = idx
        checked = 0
        while k >= 0 and checked < 100:
            z = zones[k]
            k -= 1
            checked += 1
            if z['expire'] < b:
                continue
            if z['dir'] != d or z['touch'] < 0 or z['touch'] > b:
                continue
            if d == 1:
                ok = l[b] <= z['top'] + tol and h[b] >= z['bot'] - tol
            else:
                ok = h[b] >= z['bot'] - tol and l[b] <= z['top'] + tol
            if ok:
                best = z
                break
        if best is not None:
            e['in_be'] = 1
            e['struct'] = int(best['struct'])
            e['mtr'] = int(best['mtr'])
            e['spike'] = float(best['spike'])
            e['guard'] = float(best['guard'])
            # first signal always allowed; a second signal only while the
            # protected high/low behind the zone is still intact
            if e['dir'] == 1:
                intact = np.min(l[best['conf']:b + 1]) > best['guard']
            else:
                intact = np.max(h[best['conf']:b + 1]) < best['guard']
            best['sid'] += 1
            if best['sid'] == 1:
                e['zone_sig'] = 1
            elif intact:
                e['zone_sig'] = 2
            else:
                e['zone_sig'] = 0


def finalize(events, ctx):
    """Convert event dicts to numpy arrays and add HTF trend alignment flags."""
    if not events:
        z = np.zeros(0)
        zi = np.zeros(0, dtype=np.int8)
        return dict(bar=zi, dir=zi, entry=z, stop=z, risk=z, kind=zi, hlevel=zi,
                    pin=zi, push3=zi, in_be=zi, zone_sig=zi, struct=zi, mtr=zi,
                    spike=z, guard=z, trend_ema=zi, trend_strict=zi)
    events.sort(key=lambda q: (q['bar'], q['dir'], q['kind']))
    keys_i = ['bar', 'dir', 'kind', 'hlevel', 'pin', 'push3', 'in_be', 'zone_sig',
              'struct', 'mtr']
    keys_f = ['entry', 'stop', 'risk', 'spike', 'guard']
    out = {k: np.array([int(e[k]) for e in events], dtype=np.int64 if k == 'bar' else np.int8)
           for k in keys_i}
    for k in keys_f:
        out[k] = np.array([float(e[k]) for e in events], dtype=np.float64)
    bar = out['bar']
    d = out['dir']
    out['trend_ema'] = ((ctx['htf_e'][bar] == d) & (ctx['htf_e'][bar] != 0)).astype(np.int8)
    out['trend_strict'] = ((ctx['htf_s'][bar] == d) & (ctx['htf_s'][bar] != 0)).astype(np.int8)
    return out


def merge_events(a, b):
    """Union two finalized event tables."""
    keys = list(a.keys())
    if len(a['bar']) == 0:
        return b
    if len(b['bar']) == 0:
        return a
    return {k: np.concatenate([a[k], b[k]]) for k in keys}
