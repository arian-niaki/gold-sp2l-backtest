"""Run the BTB / SP2L study: grid over 11 symbols x 3 timeframes + weekly refit.

Grid per symbol/timeframe: 3 structures x 8 target modes x 3 HTF options x
3 origin options x 2 path options x 6 session options = 2,592 backtests.
Weekly refit per symbol/timeframe: 8 x 3 x 3 x 2 x 6 = 864 candidates on the
base structure; every week picks the best candidate by sum R on the trailing
window only and trades the next week.

Outputs:
  results/btb_grid.csv       all grid rows
  results/btb_weekly.csv     weekly refit rows per symbol/timeframe
  results/btb_weekly_choices.json  how often each option was chosen
"""
import csv
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scalp_engine as se
import btb_engine as be

DAY_MS = se.DAY_MS
END_MS = 1767225599000
FIRST_MONDAY = 1609718400000     # 2021-01-04T00:00:00Z
WEEK_MS = 7 * DAY_MS
WINDOW_MS = 26 * WEEK_MS
MIN_HIST_WEEKS = 4
MIN_TRADES = 4

GRID_COLS = ['symbol', 'tf', 'structure', 'target', 'htf', 'origin', 'path', 'session',
             'trades', 'trades_is', 'trades_oos', 'wins', 'losses', 'win_rate',
             'profit_factor', 'is_pct', 'oos_pct', 'net_pct', 'max_dd_pct',
             'pos_months', 'neg_months', 'flat_months', 'is_sum_r', 'oos_sum_r', 'sum_r']
WEEK_COLS = ['symbol', 'tf', 'weeks_traded', 'trades', 'trades_is', 'trades_oos', 'wins',
             'losses', 'win_rate', 'profit_factor', 'is_pct', 'oos_pct', 'net_pct',
             'max_dd_pct', 'pos_months', 'is_sum_r', 'oos_sum_r', 'sum_r']


def htf_dirs(bars1m, base_ts, base_tf_ms, htf_min):
    """HTF strict (fractal swing) and EMA50 trend mapped to base bar closes."""
    htf = se.resample(bars1m, htf_min)
    ts = htf['ts']
    h = htf['high']
    l = htf['low']
    c = htf['close']
    nh = len(ts)
    ema50 = se.ema_np(c, 50)
    ema_dir = np.where(c > ema50, 1, np.where(c < ema50, -1, 0)).astype(np.int8)
    strict = np.zeros(nh, dtype=np.int8)
    sh1 = np.nan
    sh2 = np.nan
    sl1 = np.nan
    sl2 = np.nan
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
    htf_step = htf_min * 60000
    T = base_ts + base_tf_ms
    p = np.searchsorted(ts + htf_step, T, side='right') - 1
    out_s = np.zeros(len(base_ts), dtype=np.int8)
    out_e = np.zeros(len(base_ts), dtype=np.int8)
    ok = p >= 0
    out_s[ok] = strict[p[ok]]
    out_e[ok] = ema_dir[p[ok]]
    return out_s, out_e


def prev_day_levels(bars, tf_ms):
    """Previous available UTC day's high and low for every bar."""
    T = bars['ts'] + tf_ms
    day = T // DAY_MS
    n = len(T)
    if n == 0:
        return np.full(0, np.nan), np.full(0, np.nan)
    change = np.flatnonzero(np.diff(day)) + 1
    starts = np.r_[0, change]
    days = day[starts]
    dhigh = np.maximum.reduceat(bars['high'], starts)
    dlow = np.minimum.reduceat(bars['low'], starts)
    pos = np.searchsorted(days, day)
    pdh = np.full(n, np.nan)
    pdl = np.full(n, np.nan)
    ok = pos > 0
    pdh[ok] = dhigh[pos[ok] - 1]
    pdl[ok] = dlow[pos[ok] - 1]
    return pdh, pdl


def month_idx_from_ms(ms):
    t = ms // 1000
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
    return int((year - 2021) * 12 + (m - 1))


def weekly_refit(cand_trades, weeks, n_cand):
    """Pick the best candidate per week on the trailing window and stitch."""
    nw = len(weeks)
    counts = np.zeros((nw, n_cand), dtype=np.int32)
    sums = np.full((nw, n_cand), -1e18, dtype=np.float64)
    lows = np.maximum(weeks - WINDOW_MS, FIRST_MONDAY)
    for ci in range(n_cand):
        ent, ext, rr = cand_trades[ci]
        if len(ent) == 0:
            continue
        cs = np.r_[0.0, np.cumsum(rr)]
        hi = np.searchsorted(ent, weeks, side='left')
        lo = np.searchsorted(ent, lows, side='left')
        counts[:, ci] = hi - lo
        sums[:, ci] = cs[hi] - cs[lo]
    counts[counts < MIN_TRADES] = 0
    sums[counts < MIN_TRADES] = -1e18
    eq = be.INITIAL_EQUITY
    peak = eq
    max_dd = 0.0
    gp = 0.0
    gl = 0.0
    sum_r = 0.0
    is_r = 0.0
    oos_r = 0.0
    is_tr = 0
    oos_tr = 0
    is_eq = None
    wins = 0
    losses = 0
    n_tr = 0
    last_exit = -1
    month_eq = np.zeros(60)
    has_month = np.zeros(60, dtype=bool)
    weeks_traded = 0
    choices = []
    for w in range(MIN_HIST_WEEKS, nw):
        if np.all(counts[w] == 0):
            continue
        ci = int(np.argmax(sums[w]))
        choices.append(ci)
        ent, ext, rr = cand_trades[ci]
        ws = weeks[w]
        i0 = int(np.searchsorted(ent, ws, side='left'))
        i1 = int(np.searchsorted(ent, ws + WEEK_MS, side='left'))
        traded = False
        for k in range(i0, i1):
            if ent[k] < last_exit:
                continue
            if eq <= 0.05 * be.INITIAL_EQUITY:
                break
            pnl = eq * be.RISK_PER_TRADE * rr[k]
            if pnl > 0.0:
                wins += 1
                gp += pnl
            elif pnl < 0.0:
                losses += 1
                gl -= pnl
            n_tr += 1
            eq += pnl
            if eq > peak:
                peak = eq
            if peak > 0.0:
                dd = (peak - eq) / peak
                if dd > max_dd:
                    max_dd = dd
            sum_r += rr[k]
            if ent[k] < be.SPLIT_MS:
                is_tr += 1
                is_r += rr[k]
                is_eq = eq
            else:
                oos_tr += 1
                oos_r += rr[k]
            mi = month_idx_from_ms(ext[k])
            if 0 <= mi < 60:
                month_eq[mi] = eq
                has_month[mi] = True
            last_exit = ext[k]
            traded = True
        if traded:
            weeks_traded += 1
    if is_eq is None:
        is_eq = be.INITIAL_EQUITY
    # month end equities carried forward
    pos_m = 0
    neg_m = 0
    flat_m = 0
    prev = be.INITIAL_EQUITY
    cur = be.INITIAL_EQUITY
    for k in range(60):
        if has_month[k]:
            cur = month_eq[k]
        if cur > prev + 1e-9:
            pos_m += 1
        elif cur < prev - 1e-9:
            neg_m += 1
        else:
            flat_m += 1
        prev = cur
    final_eq = eq if eq > 0 else 0.0
    is_pct = (is_eq / be.INITIAL_EQUITY - 1.0) * 100.0
    oos_pct = (final_eq / is_eq - 1.0) * 100.0 if is_eq > 0 else 0.0
    pf = gp / gl if gl > 0.0 else (1e12 if gp > 0.0 else 0.0)
    wr = wins / n_tr * 100.0 if n_tr > 0 else 0.0
    return dict(weeks_traded=weeks_traded, trades=n_tr, trades_is=is_tr, trades_oos=oos_tr,
                wins=wins, losses=losses, win_rate=wr, profit_factor=pf,
                is_pct=is_pct, oos_pct=oos_pct, net_pct=(final_eq / be.INITIAL_EQUITY - 1.0) * 100.0,
                max_dd_pct=max_dd * 100.0, pos_months=pos_m, is_sum_r=is_r, oos_sum_r=oos_r,
                sum_r=sum_r), choices


def main():
    t0 = time.time()
    args = sys.argv[1:]
    only_syms = None
    only_tfs = None
    if '--symbols' in args:
        only_syms = args[args.index('--symbols') + 1].split(',')
    if '--tfs' in args:
        only_tfs = args[args.index('--tfs') + 1].split(',')
    tfs = ['1m', '5m', '15m']
    if only_tfs:
        tfs = [t for t in tfs if t in only_tfs]
    grid_fh = open('results/btb_grid.csv', 'w', newline='')
    grid_w = csv.writer(grid_fh)
    grid_w.writerow(GRID_COLS)
    week_fh = open('results/btb_weekly.csv', 'w', newline='')
    week_w = csv.writer(week_fh)
    week_w.writerow(WEEK_COLS)
    choice_counts = dict(target={}, htf={}, origin={}, path={}, session={})
    tgt_names = [x[0] for x in be.TGT_MODES]
    htf_names = [x[0] for x in be.HTF_MODES]
    org_names = [x[0] for x in be.ORIGIN_MODES]
    path_names = [x[0] for x in be.PATH_MODES]
    ses_names = [x[0] for x in be.SESSION_MODES]
    weeks = np.arange(FIRST_MONDAY, 1767139200000, WEEK_MS, dtype=np.int64)
    t_htf = {}
    for spec in se.SYMBOLS:
        sym = spec['symbol']
        if only_syms and sym not in only_syms:
            continue
        t_sym = time.time()
        bars1m = se.load_1m(spec)
        for tf in tfs:
            tf_min = se.TF_MIN[tf]
            tf_ms = tf_min * 60000
            bars = bars1m if tf_min == 1 else se.resample(bars1m, tf_min)
            n = len(bars['ts'])
            atr = se.wilder_atr(bars['high'], bars['low'], bars['close'], 14)
            adx, pdi, mdi = be.wilder_dmi(bars['high'], bars['low'], bars['close'], 14)
            htf_min = 60 if tf == '1m' else 240
            hstrict, hema = htf_dirs(bars1m, bars['ts'], tf_ms, htf_min)
            pdh, pdl = prev_day_levels(bars, tf_ms)
            month = se.month_codes(bars['ts'], tf_ms)
            day = se.day_index(bars['ts'], tf_ms)
            cap = n // 3 + 1024
            ev_bar = np.empty(cap, dtype=np.int64)
            ev_dir = np.empty(cap, dtype=np.int8)
            ev_entry = np.empty(cap)
            ev_stop = np.empty(cap)
            ev_risk = np.empty(cap)
            ev_sadx = np.empty(cap, dtype=np.uint8)
            ev_sleg = np.empty(cap, dtype=np.uint8)
            ev_hs = np.empty(cap, dtype=np.uint8)
            ev_he = np.empty(cap, dtype=np.uint8)
            ev_o10 = np.empty(cap, dtype=np.uint8)
            ev_o05 = np.empty(cap, dtype=np.uint8)
            ev_path = np.empty(cap, dtype=np.uint8)
            monthly_eq = np.empty(60)
            dummy1 = np.empty(1, dtype=np.int64)
            dummy2 = np.empty(1)
            rows = []
            for sname, sp in be.STRUCTURES:
                n_ev = be.gen_events(
                    bars['open'], bars['high'], bars['low'], bars['close'],
                    atr, adx, pdi, mdi, hstrict, hema, pdh, pdl,
                    sp['S'], sp['spike_atr'], sp['retest_window'], sp['leg_lookback'],
                    sp['retest_tol'], sp['invalid_atr'], sp['sl_buf'],
                    ev_bar, ev_dir, ev_entry, ev_stop, ev_risk,
                    ev_sadx, ev_sleg, ev_hs, ev_he, ev_o10, ev_o05, ev_path, cap)
                for ti in range(8):
                    for hi in range(3):
                        for oi in range(3):
                            for pi in range(2):
                                for si in range(6):
                                    res = be.sim_events(
                                        bars['open'], bars['high'], bars['low'], bars['close'],
                                        bars['ts'], float(tf_ms), float(be.SPLIT_MS),
                                        month, day, ev_bar, ev_dir, ev_entry, ev_stop, ev_risk,
                                        ev_sadx, ev_sleg, ev_hs, ev_he, ev_o10, ev_o05, ev_path,
                                        n_ev, ti, hi, oi, pi, si,
                                        spec['spread'], spec['commission_rt'], spec['lot_size'],
                                        spec['leverage'], monthly_eq, dummy1, dummy1, dummy2, 0)
                                    (net_pct, is_pct, oos_pct, n_tr, is_tr, oos_tr, wins,
                                     losses, wr, pf, max_dd, pos_m, neg_m, flat_m,
                                     sum_r, is_r, oos_r, final_eq) = res
                                    rows.append((sym, tf, sname, tgt_names[ti], htf_names[hi],
                                                 org_names[oi], path_names[pi], ses_names[si],
                                                 n_tr, is_tr, oos_tr, wins, losses,
                                                 round(wr, 4), round(pf, 4), round(is_pct, 4),
                                                 round(oos_pct, 4), round(net_pct, 4),
                                                 round(max_dd, 4), pos_m, neg_m, flat_m,
                                                 round(is_r, 4), round(oos_r, 4), round(sum_r, 4)))
                if sname == 'A_base':
                    # weekly refit on base structure
                    tr_cap = n // 2 + 16
                    tr_e = np.empty(tr_cap, dtype=np.int64)
                    tr_x = np.empty(tr_cap, dtype=np.int64)
                    tr_r = np.empty(tr_cap)
                    cands = []
                    for ti in range(8):
                        for hi in range(3):
                            for oi in range(3):
                                for pi in range(2):
                                    for si in range(6):
                                        res = be.sim_events(
                                            bars['open'], bars['high'], bars['low'], bars['close'],
                                            bars['ts'], float(tf_ms), float(be.SPLIT_MS),
                                            month, day, ev_bar, ev_dir, ev_entry, ev_stop, ev_risk,
                                            ev_sadx, ev_sleg, ev_hs, ev_he, ev_o10, ev_o05, ev_path,
                                            n_ev, ti, hi, oi, pi, si,
                                            spec['spread'], spec['commission_rt'], spec['lot_size'],
                                            spec['leverage'], monthly_eq, tr_e, tr_x, tr_r, 1)
                                        k = min(int(res[3]), tr_cap)
                                        cands.append((tr_e[:k].copy(), tr_x[:k].copy(),
                                                      tr_r[:k].copy()))
                    wres, choices = weekly_refit(cands, weeks, len(cands))
                    week_w.writerow([sym, tf] + [
                        wres['weeks_traded'], wres['trades'], wres['trades_is'],
                        wres['trades_oos'], wres['wins'], wres['losses'],
                        round(wres['win_rate'], 4), round(wres['profit_factor'], 4),
                        round(wres['is_pct'], 4), round(wres['oos_pct'], 4),
                        round(wres['net_pct'], 4), round(wres['max_dd_pct'], 4),
                        wres['pos_months'], round(wres['is_sum_r'], 4),
                        round(wres['oos_sum_r'], 4), round(wres['sum_r'], 4)])
                    for ci in choices:
                        idx = ci
                        si = idx % 6
                        idx //= 6
                        pi = idx % 2
                        idx //= 2
                        oi = idx % 3
                        idx //= 3
                        hi = idx % 3
                        ti = idx // 3
                        for key, val in (('target', tgt_names[ti]), ('htf', htf_names[hi]),
                                         ('origin', org_names[oi]), ('path', path_names[pi]),
                                         ('session', ses_names[si])):
                            choice_counts[key][val] = choice_counts[key].get(val, 0) + 1
            grid_w.writerows(rows)
            grid_fh.flush()
            week_fh.flush()
            t_htf[tf] = t_htf.get(tf, 0.0) + time.time() - t_sym
            print(f'{sym} {tf}: events {n_ev}, rows {len(rows)}, elapsed {time.time()-t0:.0f}s',
                  flush=True)
            t_sym = time.time()
        del bars1m
    with open('results/btb_weekly_choices.json', 'w') as fh:
        json.dump(choice_counts, fh, indent=2)
    print('done', time.time() - t0, 's', flush=True)


if __name__ == '__main__':
    main()
