"""Part 2: DXY and session filters on DAXEUR.

Data: US Dollar Index (ICE DXY, HistData.com UDX/USD 1-minute bid, UTC) and
DAXEUR 1-minute Dukascopy bid bars (same engine/costs/split as stage 1).

DXY features are mapped to each DAXEUR bar close T using only DXY bars that
are already closed at T (no look-ahead):
  - DXY close, EMA20/50/200 on the DXY bars of the same timeframe
  - EMA20 falling/rising: EMA20(last) < / > EMA20(5 DXY bars earlier)
  - momentum: DXY change over 1h, 4h, 1d (close(T) - close(T-lag))
  - correlation: Pearson correlation of DAX and DXY log returns over the last
    N base bars (N = 20 and 60)
All directional filters are symmetric: a long needs the "DXY weak" side and a
short needs the "DXY strong" side, unless the name says long_only/short_only.

Sessions are UTC hours on the entry bar close:
  london 07:00-16:00, ny_open 13:30-17:00, ny_afternoon 17:00-21:00,
  dax_session 08:00-16:30, skip_open_close = no entry 08:00-08:30 or
  16:00-16:30, skip_asia = no entry before 07:00, skip_<dow> = no entry that
  UTC weekday.

Configs: DAXEUR 15m ATR20 x 3.5 fixed_3R_be1R and DAXEUR 60m ATR10 x 1.5
fixed_3R (the two DAXEUR configs named in the request). Selection is on
in-sample sum R only; holdout is reported and never used to pick.

Output: results/scalp2_dax.csv, results/scalp2_dax_summary.json
"""
import csv
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scalp_engine as se

DXY_PATH = 'data/extra/dxy_m1.csv'
CONFIGS = [
    ('DAXEUR', '15m', 20, 3.5, 'fixed_3R_be1R'),
    ('DAXEUR', '60m', 10, 1.5, 'fixed_3R'),
]
DAY_MS = se.DAY_MS


def load_dxy():
    return se.load_csv(DXY_PATH)


def ema_aligned_to_base(dxy_bars1m, base_ts, base_tf_ms, tf_min, length):
    """EMA of DXY closes on the same TF, mapped to DAX bars at close time."""
    h = se.resample(dxy_bars1m, tf_min)
    e = se.ema_np(h['close'], length)
    p = np.searchsorted(h['ts'] + tf_min * 60000, base_ts + base_tf_ms, side='right') - 1
    out = np.full(len(base_ts), np.nan)
    ok = p >= 0
    out[ok] = e[p[ok]]
    return out, h, p


def align_close(close_times, close_vals, target_t):
    p = np.searchsorted(close_times, target_t, side='right') - 1
    out = np.full(len(target_t), np.nan)
    ok = p >= 0
    out[ok] = close_vals[p[ok]]
    return out


def rolling_corr(x, y, n):
    N = len(x)
    out = np.full(N, np.nan)
    if N < n:
        return out
    v = ~np.isnan(x) & ~np.isnan(y)
    xv = np.where(v, x, 0.0)
    yv = np.where(v, y, 0.0)
    c = np.r_[0.0, np.cumsum(v.astype(float))]
    sx = np.r_[0.0, np.cumsum(xv)]
    sy = np.r_[0.0, np.cumsum(yv)]
    sxy = np.r_[0.0, np.cumsum(xv * yv)]
    sx2 = np.r_[0.0, np.cumsum(xv * xv)]
    sy2 = np.r_[0.0, np.cumsum(yv * yv)]
    cnt = c[n:] - c[:-n]
    sx = sx[n:] - sx[:-n]
    sy = sy[n:] - sy[:-n]
    sxy = sxy[n:] - sxy[:-n]
    sx2 = sx2[n:] - sx2[:-n]
    sy2 = sy2[n:] - sy2[:-n]
    with np.errstate(divide='ignore', invalid='ignore'):
        cov = cnt * sxy - sx * sy
        vx = cnt * sx2 - sx * sx
        vy = cnt * sy2 - sy * sy
        corr = cov / np.sqrt(vx * vy)
    good = (cnt == n) & (vx > 0) & (vy > 0)
    res = np.full(N, np.nan)
    res[n - 1:] = np.where(good, corr, np.nan)
    return res


def build_dxy_features(dxy, ctx):
    """All DXY arrays aligned to the DAXEUR bars of this context."""
    ts = ctx['bars']['ts']
    tf_ms = ctx['tf_ms']
    tf_min = tf_ms // 60000
    T = ts + tf_ms
    close = ctx['bars']['close']
    f = {}
    ema20, h, p20 = ema_aligned_to_base(dxy, ts, tf_ms, tf_min, 20)
    ema50, _, p50 = ema_aligned_to_base(dxy, ts, tf_ms, tf_min, 50)
    ema200, _, p200 = ema_aligned_to_base(dxy, ts, tf_ms, tf_min, 200)
    # DXY close on this TF aligned to the DAX bar close
    dclose = align_close(h['ts'] + tf_ms, h['close'], T)
    f['dxy_close'] = dclose
    f['ema20'] = ema20
    f['ema50'] = ema50
    f['ema200'] = ema200
    # EMA20 slope over 5 DXY bars (only when those bars exist and are near)
    e20_full = se.ema_np(h['close'], 20)
    slope = np.full(len(ts), np.nan)
    idx = np.flatnonzero(p20 >= 5)
    cur = p20[idx]
    prev = cur - 5
    hts = h['ts'] + tf_ms
    gap_ok = (hts[cur] - hts[prev]) <= 10 * tf_ms
    slope[idx] = np.where(gap_ok, e20_full[cur] - e20_full[prev], np.nan)
    f['ema20_slope'] = slope
    # momentum over 1h, 4h, 1d
    ct = h['ts'] + tf_ms
    cv = h['close']
    for label, lag_min in (('1h', 60), ('4h', 240), ('1d', 1440)):
        base_now = align_close(ct, cv, T)
        base_then = align_close(ct, cv, T - lag_min * 60000)
        with np.errstate(invalid='ignore'):
            f['mom_' + label] = (base_now - base_then) / base_then * 100.0  # percent
    # correlations of base-bar log returns
    r_dax = np.full(len(ts), np.nan)
    r_dax[1:] = np.log(close[1:] / close[:-1])
    r_dxy = np.full(len(ts), np.nan)
    with np.errstate(invalid='ignore', divide='ignore'):
        r_dxy[1:] = np.log(dclose[1:] / dclose[:-1])
        r_dxy[~np.isfinite(r_dxy)] = np.nan
    f['r_dax'] = r_dax
    f['r_dxy'] = r_dxy
    f['corr20'] = rolling_corr(r_dax, r_dxy, 20)
    f['corr60'] = rolling_corr(r_dax, r_dxy, 60)
    return f


def session_masks(ctx):
    ts = ctx['bars']['ts']
    tf_ms = ctx['tf_ms']
    mod = se.utc_minute_of_day(ts, tf_ms)
    dow = se.utc_dow(ts, tf_ms)
    n = len(ts)
    ones = np.ones(n, dtype=bool)
    m = {}
    m['london_07_16'] = (mod >= 420) & (mod < 960)
    m['ny_open_1330_17'] = (mod >= 810) & (mod < 1020)
    m['ny_afternoon_17_21'] = (mod >= 1020) & (mod < 1260)
    m['dax_session_08_1630'] = (mod >= 480) & (mod < 990)
    m['skip_dax_open_close'] = ~(((mod >= 480) & (mod < 510)) | ((mod >= 960) & (mod < 990)))
    m['skip_asia_before07'] = mod >= 420
    for d, name in ((1, 'mon'), (2, 'tue'), (3, 'wed'), (4, 'thu'), (5, 'fri')):
        m['skip_' + name] = dow != d
    return {k: v.astype(np.uint8) for k, v in m.items()}


def dxy_masks(f, sig):
    """Direction-aware DXY masks. Long uses weak-DXY condition, short strong."""
    long_ = sig == 1
    short_ = sig == -1
    any_ = sig != 0
    eps = 0.0
    out = {}

    def rule(cond_long, cond_short):
        # cond arrays are boolean with False where feature is NaN
        return np.where(long_, cond_long, np.where(short_, cond_short, True))

    def weak_strong(weak, strong):
        return rule(weak, strong)

    d = f['dxy_close']
    weak_e20 = (d < f['ema20']) & np.isfinite(f['ema20'])
    strong_e20 = (d > f['ema20']) & np.isfinite(f['ema20'])
    weak_e50 = (d < f['ema50']) & np.isfinite(f['ema50'])
    strong_e50 = (d > f['ema50']) & np.isfinite(f['ema50'])
    weak_e200 = (d < f['ema200']) & np.isfinite(f['ema200'])
    strong_e200 = (d > f['ema200']) & np.isfinite(f['ema200'])
    out['dxy_below_ema20'] = weak_strong(weak_e20, strong_e20)
    out['dxy_below_ema50'] = weak_strong(weak_e50, strong_e50)
    out['dxy_below_ema200'] = weak_strong(weak_e200, strong_e200)
    sl = f['ema20_slope']
    out['dxy_below_ema20_falling'] = weak_strong(weak_e20 & (sl < 0), strong_e20 & (sl > 0))
    m1, m4, md = f['mom_1h'], f['mom_4h'], f['mom_1d']
    out['dxy_mom_1h'] = weak_strong((m1 < 0) & np.isfinite(m1), (m1 > 0) & np.isfinite(m1))
    out['dxy_mom_4h'] = weak_strong((m4 < 0) & np.isfinite(m4), (m4 > 0) & np.isfinite(m4))
    out['dxy_mom_1d'] = weak_strong((md < 0) & np.isfinite(md), (md > 0) & np.isfinite(md))
    out['dxy_mom_4h_ge0.1pct'] = weak_strong((m4 <= -0.1) & np.isfinite(m4), (m4 >= 0.1) & np.isfinite(m4))
    out['dxy_ema50_and_mom_4h'] = weak_strong(weak_e50 & (m4 < 0) & np.isfinite(m4),
                                              strong_e50 & (m4 > 0) & np.isfinite(m4))
    out['dxy_long_only_when_weak_ema50'] = rule(weak_e50, np.ones(len(d), dtype=bool))
    out['dxy_short_only_when_strong_ema50'] = rule(np.ones(len(d), dtype=bool), strong_e50)
    c20, c60 = f['corr20'], f['corr60']
    out['dxy_corr20_le0'] = rule((c20 <= 0) & np.isfinite(c20), (c20 <= 0) & np.isfinite(c20))
    out['dxy_corr60_le0'] = rule((c60 <= 0) & np.isfinite(c60), (c60 <= 0) & np.isfinite(c60))
    out['dxy_corr20_le-0.2'] = rule((c20 <= -0.2) & np.isfinite(c20), (c20 <= -0.2) & np.isfinite(c20))
    out['dxy_corr60_le-0.2'] = rule((c60 <= -0.2) & np.isfinite(c60), (c60 <= -0.2) & np.isfinite(c60))
    out['dxy_corr20_ge0'] = rule((c20 >= 0) & np.isfinite(c20), (c20 >= 0) & np.isfinite(c20))
    out['dxy_corr20_le0_and_weak'] = weak_strong(weak_e50 & (c20 <= 0) & np.isfinite(c20),
                                                 strong_e50 & (c20 <= 0) & np.isfinite(c20))
    return {k: v.astype(np.uint8) for k, v in out.items()}


ROW_KEYS = ['config', 'kind', 'filter', 'is_pct', 'oos_pct', 'trades_is', 'trades_oos',
            'win_rate', 'profit_factor', 'max_dd_pct', 'is_sum_r', 'oos_sum_r',
            'pos_months', 'win_rate_is_placeholder']


def main():
    t0 = time.time()
    dxy = load_dxy()
    rows = []
    summary = {'configs': {}, 'corr_full': {}}
    dax_bars1m = se.load_1m(se.BY_SYMBOL['DAXEUR'])
    for sym, tf, period, mult, exit_id in CONFIGS:
        spec = se.BY_SYMBOL[sym]
        ctx = se.make_context(dax_bars1m, tf)
        r = se.Runner(ctx, spec)
        stop, sig = r.signals(period, mult)
        feats = build_dxy_features(dxy, ctx)
        # Full-period correlation of DAX and DXY log returns on this TF
        x, y = feats['r_dax'], feats['r_dxy']
        ok = np.isfinite(x) & np.isfinite(y)
        corr_full = float(np.corrcoef(x[ok], y[ok])[0, 1])
        summary['corr_full'][tf] = dict(corr=corr_full, n=int(ok.sum()))
        dm = dxy_masks(feats, sig)
        sm = session_masks(ctx)

        def add(kind, name, mask):
            res = r.run(period, mult, exit_id, mask=mask)
            rows.append(dict(
                config=f'{sym} {tf} p{period} m{mult} {exit_id}', kind=kind, filter=name,
                is_pct=round(res['is_pct'], 4), oos_pct=round(res['oos_pct'], 4),
                trades_is=res['trades_is'], trades_oos=res['trades_oos'],
                win_rate=round(res['win_rate'], 4), profit_factor=round(res['profit_factor'], 4),
                max_dd_pct=round(res['max_dd_pct'], 4),
                is_sum_r=round(res['is_sum_r'], 4), oos_sum_r=round(res['oos_sum_r'], 4),
                pos_months=res['pos_months'], win_rate_is_placeholder=''))
            return res

        ones = np.ones(len(sig), dtype=np.uint8)
        base = add('baseline', 'none', ones)
        cname = f'{sym} {tf}'
        summary['configs'][cname] = dict(baseline=dict(
            is_pct=base['is_pct'], oos_pct=base['oos_pct'], trades_is=base['trades_is'],
            trades_oos=base['trades_oos'], is_sum_r=base['is_sum_r'], oos_sum_r=base['oos_sum_r'],
            win_rate=base['win_rate'], profit_factor=base['profit_factor'],
            max_dd_pct=base['max_dd_pct']))
        for name, mask in dm.items():
            add('dxy', name, mask)
        for name, mask in sm.items():
            add('session', name, mask)
        # Full DXY x session cross product (IS selection only).
        best = None
        for dn, dmask in dm.items():
            for sn, smask in sm.items():
                res = r.run(period, mult, exit_id, mask=(dmask & smask))
                label = dn + '+' + sn
                rows.append(dict(
                    config=f'{sym} {tf} p{period} m{mult} {exit_id}', kind='combo', filter=label,
                    is_pct=round(res['is_pct'], 4), oos_pct=round(res['oos_pct'], 4),
                    trades_is=res['trades_is'], trades_oos=res['trades_oos'],
                    win_rate=round(res['win_rate'], 4), profit_factor=round(res['profit_factor'], 4),
                    max_dd_pct=round(res['max_dd_pct'], 4),
                    is_sum_r=round(res['is_sum_r'], 4), oos_sum_r=round(res['oos_sum_r'], 4),
                    pos_months=res['pos_months'], win_rate_is_placeholder=''))
                if best is None or res['is_sum_r'] > best[2]:
                    best = (label, res, res['is_sum_r'])
        summary['configs'][cname]['n_dxy'] = len(dm)
        summary['configs'][cname]['n_session'] = len(sm)
        summary['configs'][cname]['n_combo'] = len(dm) * len(sm)
        summary['configs'][cname]['best_combo_is_sum_r'] = dict(
            name=best[0], is_sum_r=best[1]['is_sum_r'], oos_sum_r=best[1]['oos_sum_r'],
            is_pct=best[1]['is_pct'], oos_pct=best[1]['oos_pct'],
            trades_is=best[1]['trades_is'], trades_oos=best[1]['trades_oos'])
        print(f'{sym} {tf}: corr full {corr_full:.3f}; baseline IS {base["is_pct"]:.2f}% OOS {base["oos_pct"]:.2f}%; '
              f'{len(dm)} dxy x {len(sm)} session; best combo by IS sum R: {best[0]} '
              f'IS {best[1]["is_pct"]:.2f}% OOS {best[1]["oos_pct"]:.2f}% [{time.time()-t0:.0f}s]', flush=True)

    with open('results/scalp2_dax.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=ROW_KEYS)
        w.writeheader()
        w.writerows(rows)
    with open('results/scalp2_dax_summary.json', 'w') as fh:
        json.dump(summary, fh, indent=2)
    print('wrote', len(rows), 'rows')


if __name__ == '__main__':
    main()
