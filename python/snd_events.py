"""Supply & Demand event generators and feature constants.

Completed bars only.  See python/snd_engine.py for the simulator, HTF annotation,
setup masks and backtest runner.  Raw event codes: 0 zone limit, 1 zone engulf,
2 tested-zone confirmation, 4 SR flip (QM tagged), 5/6/7 fakeout V1/V2/V3.
"""
import numpy as np
from numba import njit


INITIAL_EQUITY = 10_000.0
RISK_PER_TRADE = 0.01
SWAP_PER_DAY = 0.00015
DAY_MS = 86_400_000
SPLIT_MS = 1719792000000

TARGETS = [
    ('fixed_1R', 0),
    ('fixed_2R', 1),
    ('fixed_3R', 2),
    ('opposing_zone', 3),
    ('next_zone', 4),
    ('mom_1R_3R', 5),
]
HTF_MODES = [('none', 0), ('strict', 1), ('ema', 2)]
SESSIONS = [
    ('all', 0),
    ('london', 1),
    ('ny_open', 2),
    ('ny_pm', 3),
    ('skip_asia', 4),
    ('skip_fri', 5),
    ('skip_mon', 6),
    ('skip_weekend', 7),
]
FRESH_MODES = [('any', 0), ('fresh', 1), ('tested', 2), ('fresh_or_once', 3)]
SETUPS = [
    (0, 'setforget_fresh'),
    (1, 'engulf_zone'),
    (2, 'tested_confirm'),
    (3, 'qm_mpl'),
    (4, 'sr_flip'),
    (5, 'fakeout_v1'),
    (6, 'fakeout_v2'),
    (7, 'fakeout_v3'),
    (8, 'cp_continuation'),
    (9, 'wow'),
    (10, 'oe_counter'),
    (11, 'momentum_location'),
    (12, 'sweep_fresh_htf'),
    (13, 'bos_origin'),
    (14, 'nested_htf'),
    (15, 'sd_displacement'),
    (16, 'quality_continuation'),
]
SETUP_NAMES = {k: v for k, v in SETUPS}
CUSTOM_SETUPS = [12, 13, 14, 15, 16]
WEEKLY_SETUPS = [0, 1, 4, 16]

F_FRESH, F_BASE, F_DEP, F_WIDTH, F_SCORE, F_CP, F_QM, F_SWEEP, F_BOS, F_OE = range(10)
F_STRONG, F_ADX, F_DIOK, F_LIMIT = 10, 11, 12, 13
NF = 14

H_HS, H_HE, H_ZONE, H_ZFRESH, H_HOPP, H_HOPP2, H_LOPP, H_LOPP2, H_SD, H_CLEAR = range(10)
NH = 10


# --------------------------------------------------------------------------
# Event generator: price-action setups + per-bar sweep/BOS flags
# --------------------------------------------------------------------------

@njit(cache=True, inline='always')
def emit_ev(ev_bar, ev_dir, ev_entry, ev_stop, ev_risk, ev_setup, ev_feat, cnt, cap,
            bar, d, entry, stop, setup, fresh, base, dep, width, score, cp, qm,
            sweep, bos, oe, strong, adx, diok, limit):
    if cnt >= cap:
        return cnt
    risk = (entry - stop) if d == 1 else (stop - entry)
    if risk <= 0.0:
        return cnt
    ev_bar[cnt] = bar
    ev_dir[cnt] = d
    ev_entry[cnt] = entry
    ev_stop[cnt] = stop
    ev_risk[cnt] = risk
    ev_setup[cnt] = setup
    ev_feat[cnt, F_FRESH] = fresh
    ev_feat[cnt, F_BASE] = base
    ev_feat[cnt, F_DEP] = dep
    ev_feat[cnt, F_WIDTH] = width
    ev_feat[cnt, F_SCORE] = score
    ev_feat[cnt, F_CP] = cp
    ev_feat[cnt, F_QM] = qm
    ev_feat[cnt, F_SWEEP] = sweep
    ev_feat[cnt, F_BOS] = bos
    ev_feat[cnt, F_OE] = oe
    ev_feat[cnt, F_STRONG] = strong
    ev_feat[cnt, F_ADX] = adx
    ev_feat[cnt, F_DIOK] = diok
    ev_feat[cnt, F_LIMIT] = limit
    return cnt + 1


@njit(cache=True)
def gen_price_events(o, h, l, c, atr, adx, pdi, mdi,
                     ev_bar, ev_dir, ev_entry, ev_stop, ev_risk, ev_setup, ev_feat,
                     cap, sweep_long, sweep_short, bos_long, bos_short):
    """SR flip / QM / fakeout V1-V3 events and per-bar context flags."""
    n = len(c)
    SH = 512
    sh_i = np.empty(SH, dtype=np.int64)
    sh_p = np.empty(SH)
    sh_n = 0
    sl_i = np.empty(SH, dtype=np.int64)
    sl_p = np.empty(SH)
    sl_n = 0
    sw_l_bar = np.zeros(n, dtype=np.int8)
    sw_s_bar = np.zeros(n, dtype=np.int8)
    bs_l_bar = np.zeros(n, dtype=np.int8)
    bs_s_bar = np.zeros(n, dtype=np.int8)
    S = 3
    cnt = 0
    pl_on = 0
    pl_b = 0
    pl_lvl = 0.0
    pl_ext = 0.0
    pl_touch = 0
    pl_qm = 0
    ps_on = 0
    ps_b = 0
    ps_lvl = 0.0
    ps_ext = 0.0
    ps_touch = 0
    ps_qm = 0

    for b in range(n):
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

        # ---- pending SR-flip long (retest of broken resistance) ----
        if pl_on == 1:
            if b - pl_b > 24:
                pl_on = 0
            elif c[b] < pl_lvl - 0.75 * a:
                pl_on = 0
            else:
                if pl_touch == 0:
                    if l[b] <= pl_lvl + 0.25 * a:
                        pl_touch = 1
                        p_ext = l[b]
                        if l[b] < p_ext:
                            p_ext = l[b]
                        pl_ext = p_ext
                else:
                    if l[b] < pl_ext:
                        pl_ext = l[b]
                    elif c[b] > pl_lvl and c[b] > h[b - 1] and c[b] > o[b]:
                        entry = c[b]
                        stop = pl_ext - 0.20 * a
                        diok = 1 if pdi[b] > mdi[b] else 0
                        strong = 1 if (adx[b] >= 25.0 and diok == 1) else 0
                        cnt = emit_ev(ev_bar, ev_dir, ev_entry, ev_stop, ev_risk,
                                      ev_setup, ev_feat, cnt, cap, b, 1, entry, stop,
                                      4, 0, 0, 0.0, 0.0, 0, 0, pl_qm,
                                      0, 0, 0, strong, adx[b], diok, 0)
                        pl_on = 0

        # ---- pending SR-flip short ----
        if ps_on == 1:
            if b - ps_b > 24:
                ps_on = 0
            elif c[b] > ps_lvl + 0.75 * a:
                ps_on = 0
            else:
                if ps_touch == 0:
                    if h[b] >= ps_lvl - 0.25 * a:
                        ps_touch = 1
                        ps_ext = h[b]
                else:
                    if h[b] > ps_ext:
                        ps_ext = h[b]
                    elif c[b] < ps_lvl and c[b] < l[b - 1] and c[b] < o[b]:
                        entry = c[b]
                        stop = ps_ext + 0.20 * a
                        diok = 1 if mdi[b] > pdi[b] else 0
                        strong = 1 if (adx[b] >= 25.0 and diok == 1) else 0
                        cnt = emit_ev(ev_bar, ev_dir, ev_entry, ev_stop, ev_risk,
                                      ev_setup, ev_feat, cnt, cap, b, -1, entry, stop,
                                      4, 0, 0, 0.0, 0.0, 0, 0, ps_qm,
                                      0, 0, 0, strong, adx[b], diok, 0)
                        ps_on = 0

        rng = h[b] - l[b]
        # ---- new breaks: strong bar closes beyond most recent confirmed swing ----
        if rng >= 1.0 * a:
            if c[b] > o[b] and c[b] > c[b - 1] and sh_n > 0:
                lvl = 0.0
                found = False
                kk = 1
                while kk <= sh_n and kk <= SH:
                    q = (sh_n - kk) % SH
                    if sh_p[q] > c[b - 1]:
                        lvl = sh_p[q]
                        found = True
                        break
                    kk += 1
                if found and c[b] > lvl:
                    # QM long: prior swing low is a lower low (LL before the break)
                    qm = 0
                    if sl_n >= 2:
                        q1 = (sl_n - 1) % SH
                        q2 = (sl_n - 2) % SH
                        if sl_p[q1] < sl_p[q2]:
                            qm = 1
                    pl_on = 1
                    pl_b = b
                    pl_lvl = lvl
                    pl_ext = l[b]
                    pl_touch = 0
                    pl_qm = qm
                    bs_l_bar[b] = 1
            if c[b] < o[b] and c[b] < c[b - 1] and sl_n > 0:
                lvl = 0.0
                found = False
                kk = 1
                while kk <= sl_n and kk <= SH:
                    q = (sl_n - kk) % SH
                    if sl_p[q] < c[b - 1]:
                        lvl = sl_p[q]
                        found = True
                        break
                    kk += 1
                if found and c[b] < lvl:
                    qm = 0
                    if sh_n >= 2:
                        q1 = (sh_n - 1) % SH
                        q2 = (sh_n - 2) % SH
                        if sh_p[q1] > sh_p[q2]:
                            qm = 1
                    ps_on = 1
                    ps_b = b
                    ps_lvl = lvl
                    ps_ext = h[b]
                    ps_touch = 0
                    ps_qm = qm
                    bs_s_bar[b] = 1

        # ---- rolling 20-bar range for fakeout V2 / V3 ----
        lo20 = l[b - 1]
        hi20 = h[b - 1]
        k0 = b - 20
        if k0 < 0:
            k0 = 0
        for k in range(k0, b):
            if l[k] < lo20:
                lo20 = l[k]
            if h[k] > hi20:
                hi20 = h[k]
        # liquidity sweep + reclaim of the 20-bar low/high
        if l[b] < lo20 and c[b] > lo20 and c[b] > o[b] and c[b] > c[b - 1]:
            sw_l_bar[b] = 1
            diok = 1 if pdi[b] > mdi[b] else 0
            strong = 1 if (adx[b] >= 25.0 and diok == 1) else 0
            cnt = emit_ev(ev_bar, ev_dir, ev_entry, ev_stop, ev_risk, ev_setup,
                          ev_feat, cnt, cap, b, 1, c[b], l[b] - 0.15 * a, 6,
                          0, 0, 0.0, 0.0, 0, 0, 0, 1, 0, 0, strong, adx[b], diok, 0)
        if h[b] > hi20 and c[b] < hi20 and c[b] < o[b] and c[b] < c[b - 1]:
            sw_s_bar[b] = 1
            diok = 1 if mdi[b] > pdi[b] else 0
            strong = 1 if (adx[b] >= 25.0 and diok == 1) else 0
            cnt = emit_ev(ev_bar, ev_dir, ev_entry, ev_stop, ev_risk, ev_setup,
                          ev_feat, cnt, cap, b, -1, c[b], h[b] + 0.15 * a, 6,
                          0, 0, 0.0, 0.0, 0, 0, 0, 1, 0, 0, strong, adx[b], diok, 0)
        # fakeout V1: sweep of the latest confirmed swing low/high then reclaim
        if sl_n > 0:
            q = (sl_n - 1) % SH
            if b - sl_i[q] <= 100:
                lvl = sl_p[q]
                if l[b] < lvl and c[b] > lvl and c[b] > o[b] and c[b] > c[b - 1]:
                    diok = 1 if pdi[b] > mdi[b] else 0
                    strong = 1 if (adx[b] >= 25.0 and diok == 1) else 0
                    cnt = emit_ev(ev_bar, ev_dir, ev_entry, ev_stop, ev_risk,
                                  ev_setup, ev_feat, cnt, cap, b, 1, c[b],
                                  l[b] - 0.15 * a, 5, 0, 0, 0.0, 0.0, 0, 0, 0,
                                  1, 0, 0, strong, adx[b], diok, 0)
        if sh_n > 0:
            q = (sh_n - 1) % SH
            if b - sh_i[q] <= 100:
                lvl = sh_p[q]
                if h[b] > lvl and c[b] < lvl and c[b] < o[b] and c[b] < c[b - 1]:
                    diok = 1 if mdi[b] > pdi[b] else 0
                    strong = 1 if (adx[b] >= 25.0 and diok == 1) else 0
                    cnt = emit_ev(ev_bar, ev_dir, ev_entry, ev_stop, ev_risk,
                                  ev_setup, ev_feat, cnt, cap, b, -1, c[b],
                                  h[b] + 0.15 * a, 5, 0, 0, 0.0, 0.0, 0, 0, 0,
                                  1, 0, 0, strong, adx[b], diok, 0)
        # fakeout V3: outside bar sweeping both sides, close in the outer 40%
        if l[b] < lo20 and h[b] > hi20 and rng > 0.0 and rng >= 1.0 * a:
            pos = (c[b] - l[b]) / rng
            if pos >= 0.60:
                diok = 1 if pdi[b] > mdi[b] else 0
                strong = 1 if (adx[b] >= 25.0 and diok == 1) else 0
                cnt = emit_ev(ev_bar, ev_dir, ev_entry, ev_stop, ev_risk, ev_setup,
                              ev_feat, cnt, cap, b, 1, c[b], l[b] - 0.15 * a, 7,
                              0, 0, 0.0, 0.0, 0, 0, 0, 1, 0, 0, strong, adx[b], diok, 0)
            elif pos <= 0.40:
                diok = 1 if mdi[b] > pdi[b] else 0
                strong = 1 if (adx[b] >= 25.0 and diok == 1) else 0
                cnt = emit_ev(ev_bar, ev_dir, ev_entry, ev_stop, ev_risk, ev_setup,
                              ev_feat, cnt, cap, b, -1, c[b], h[b] + 0.15 * a, 7,
                              0, 0, 0.0, 0.0, 0, 0, 0, 1, 0, 0, strong, adx[b], diok, 0)

    # recent context flags
    for b in range(n):
        k0 = b - 3
        if k0 < 0:
            k0 = 0
        f = 0
        for k in range(k0, b + 1):
            if sw_l_bar[k] == 1:
                f = 1
                break
        sweep_long[b] = f
        f = 0
        for k in range(k0, b + 1):
            if sw_s_bar[k] == 1:
                f = 1
                break
        sweep_short[b] = f
        k0 = b - 20
        if k0 < 0:
            k0 = 0
        f = 0
        for k in range(k0, b + 1):
            if bs_l_bar[k] == 1:
                f = 1
                break
        bos_long[b] = f
        f = 0
        for k in range(k0, b + 1):
            if bs_s_bar[k] == 1:
                f = 1
                break
        bos_short[b] = f
    return cnt


# --------------------------------------------------------------------------
# Zone events: set-and-forget limit, engulf trigger, tested confirmation
# --------------------------------------------------------------------------

@njit(cache=True)
def gen_zone_events(o, h, l, c, atr, adx, pdi, mdi,
                    z_start, z_end, z_dir, z_prox, z_dist, z_base, z_score,
                    z_dep, z_cp, z_touch1, z_touch2, z_touches,
                    oe_up, oe_dn, sweep_long, sweep_short, bos_long, bos_short,
                    ev_bar, ev_dir, ev_entry, ev_stop, ev_risk, ev_setup, ev_feat,
                    cnt, cap):
    """Emit limit, engulf-trigger and second-retest confirmation events."""
    n = len(c)
    nz = len(z_start)
    for k in range(nz):
        e = z_start[k]
        ze = z_end[k]
        if ze <= e:
            continue
        d = z_dir[k]
        prox = z_prox[k]
        dist = z_dist[k]
        w = dist - prox
        if w < 0.0:
            w = -w
        base = z_base[k]
        score = z_score[k]
        dep = z_dep[k]
        cp = z_cp[k]
        t1 = z_touch1[k]
        t2 = z_touch2[k]
        width_atr = w / atr[e]
        # ---------------- set-and-forget limit at prox + 10% padding ----------------
        if d == 1:
            lim = prox + 0.10 * w
        else:
            lim = prox - 0.10 * w
        fill_i = -1
        for i in range(e + 1, ze + 1):
            if d == 1:
                if l[i] <= lim:
                    fill_i = i
                    break
            else:
                if h[i] >= lim:
                    fill_i = i
                    break
        if fill_i >= 0:
            i = fill_i
            if d == 1:
                entry = lim
                if o[i] < entry:
                    entry = o[i]
                stop = dist - 0.25 * w
            else:
                entry = lim
                if o[i] > entry:
                    entry = o[i]
                stop = dist + 0.25 * w
            if (d == 1 and entry > stop) or (d == -1 and entry < stop):
                # freshness of the zone at the fill bar
                if t1 < 0 or i <= t1:
                    fresh = 1
                elif t2 < 0 or i < t2:
                    fresh = 2
                else:
                    fresh = 3
                if t2 >= 0 and i >= t2:
                    fresh = 3
                elif t1 >= 0 and i > t1:
                    fresh = 2
                diok = 1
                if d == 1:
                    diok = 1 if pdi[i] > mdi[i] else 0
                else:
                    diok = 1 if mdi[i] > pdi[i] else 0
                strong = 1 if (dep >= 1.0 or (adx[i] >= 25.0 and diok == 1)) else 0
                oe = 0
                if d == 1:
                    if oe_dn[i] >= 3:
                        oe = 1
                else:
                    if oe_up[i] >= 3:
                        oe = 1
                sw = sweep_long[i] if d == 1 else sweep_short[i]
                bs = bos_long[i] if d == 1 else bos_short[i]
                cnt = emit_ev(ev_bar, ev_dir, ev_entry, ev_stop, ev_risk, ev_setup,
                              ev_feat, cnt, cap, i, d, entry, stop, 0, fresh,
                              base, dep, width_atr, score, cp, 0, sw, bs, oe,
                              strong, adx[i], diok, 1)

        # ---------------- engulfing trigger at the zone ----------------
        # first trigger = engulf_zone, second after leaving zone = tested_confirm
        n_emit = 0
        can = 1
        stop_scan = e + 120
        if stop_scan > ze:
            stop_scan = ze
        for i in range(e + 1, stop_scan + 1):
            if d == 1:
                left = c[i] > prox + 0.50 * w
                at_zone = l[i] <= prox + 0.15 * w
                trig = at_zone and c[i] > prox and c[i] > o[i] and c[i] > h[i - 1]
            else:
                left = c[i] < prox - 0.50 * w
                at_zone = h[i] >= prox - 0.15 * w
                trig = at_zone and c[i] < prox and c[i] < o[i] and c[i] < l[i - 1]
            if left:
                can = 1
            if not trig or can == 0:
                continue
            if n_emit == 0:
                if t1 < 0 or i <= t1:
                    fresh = 1
                else:
                    fresh = 2
                setup = 1
            else:
                if t2 < 0 or i < t2:
                    fresh = 2
                else:
                    fresh = 3
                if i >= t2 and t2 >= 0:
                    fresh = 3
                setup = 2
            if d == 1:
                entry = c[i]
                stop = dist - 0.25 * w
            else:
                entry = c[i]
                stop = dist + 0.25 * w
            if (d == 1 and entry > stop) or (d == -1 and entry < stop):
                diok = 1
                if d == 1:
                    diok = 1 if pdi[i] > mdi[i] else 0
                else:
                    diok = 1 if mdi[i] > pdi[i] else 0
                strong = 1 if (dep >= 1.0 or (adx[i] >= 25.0 and diok == 1)) else 0
                oe = 0
                if d == 1:
                    if oe_dn[i] >= 3:
                        oe = 1
                else:
                    if oe_up[i] >= 3:
                        oe = 1
                sw = sweep_long[i] if d == 1 else sweep_short[i]
                bs = bos_long[i] if d == 1 else bos_short[i]
                cnt = emit_ev(ev_bar, ev_dir, ev_entry, ev_stop, ev_risk, ev_setup,
                              ev_feat, cnt, cap, i, d, entry, stop, setup, fresh,
                              base, dep, width_atr, score, cp, 0, sw, bs, oe,
                              strong, adx[i], diok, 0)
            n_emit += 1
            can = 0
            if n_emit >= 2:
                break
    return cnt


def oe_counts(zones, n, lookback_bars=200):
    """Count same-direction CP zones confirmed in the last lookback bars."""
    up = np.zeros(n + 1, dtype=np.int32)
    dn = np.zeros(n + 1, dtype=np.int32)
    for k in range(len(zones['start'])):
        if zones['cp'][k] != 1:
            continue
        s = int(zones['start'][k]) + 1
        e = int(zones['start'][k]) + 1 + lookback_bars
        if s >= n:
            continue
        if e > n:
            e = n
        if zones['dir'][k] == 1:
            up[s] += 1
            up[e] -= 1
        else:
            dn[s] += 1
            dn[e] -= 1
    return np.cumsum(up)[:n].astype(np.int32), np.cumsum(dn)[:n].astype(np.int32)
