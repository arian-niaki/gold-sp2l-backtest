"""Part 3: ETH dominance (ETH.D, BTC.D) and session/day-of-week filters on ETHUSD.

Dominance data: CoinMarketCap public web endpoint (global metrics historical,
interval 1d): daily snapshots at 00:00 UTC of BTC dominance and ETH dominance,
2021-01-01..2025-12-31 (1,824 of 1,826 days; 2 missing days are forward
filled). Saved as data/dominance_daily.csv by python/fetch_extra_data.py.

Dominance features at an ETHUSD bar closing at T use the snapshot of the UTC
day of T (known at 00:00 UTC of that day, so no look-ahead) and its history:
  - ETH.D / BTC.D vs EMA(10), EMA(20), EMA(50) of daily values
  - N-day change of ETH.D / BTC.D (N = 1, 3, 7 days)
Direction: "long needs ETH strength, short needs ETH weakness" for ETH.D
variants; BTC.D variants are the inverse (long when BTC.D falls/below EMA).
The opposite hypotheses (long when ETH.D falls) are tested too.

Configs: best in-sample configuration per ETHUSD timeframe from stage 1
(results/scalp_best_tuned.csv, best exit per timeframe) plus the second 60m
both-positive config (ATR 18 x 3.0 fixed_3R_be1R).

Session / day-of-week (UTC), all entries allowed on Saturday and Sunday in the
baseline (the engine has no weekend restriction; ETHUSD trades 24/7):
  london 07:00-16:00, ny_open 13:30-17:00, ny_afternoon 17:00-21:00,
  asia 00:00-07:00, skip_asia, skip_day_open_close (no entry 00:00-00:30 or
  23:30-24:00 UTC), skip_weekend, weekend_only, skip_mon..skip_fri.

Selection is on in-sample sum R only; holdout is reported and never used.

Output: results/scalp2_eth.csv, results/scalp2_eth_summary.json
"""
import csv
import datetime as dt
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scalp_engine as se

CONFIGS = [
    ('ETHUSD', '1m', 9, 6.0, 'trail'),
    ('ETHUSD', '5m', 20, 4.5, 'fixed_3R'),
    ('ETHUSD', '15m', 12, 5.0, 'trail'),
    ('ETHUSD', '60m', 13, 4.0, 'trail'),
    ('ETHUSD', '60m', 18, 3.0, 'fixed_3R_be1R'),
]
DAY_MS = se.DAY_MS
D0 = dt.date(2021, 1, 1)


def load_dominance():
    by_date = {}
    with open('data/dominance_daily.csv', newline='') as fh:
        for row in csv.DictReader(fh):
            by_date[row['date']] = (float(row['btc_dominance']), float(row['eth_dominance']))
    n_days = (dt.date(2025, 12, 31) - D0).days + 1
    btc = np.empty(n_days)
    eth = np.empty(n_days)
    last = None
    for k in range(n_days):
        d = (D0 + dt.timedelta(days=k)).isoformat()
        if d in by_date:
            last = by_date[d]
        btc[k], eth[k] = last
    return btc, eth


def day_index(ts, tf_ms):
    ms = (ts + tf_ms) // DAY_MS * DAY_MS
    return ((ms - 1609459200000) // DAY_MS).astype(np.int64)


def chg(arr, n):
    out = np.full(len(arr), np.nan)
    out[n:] = arr[n:] - arr[:-n]
    return out


def build_dom_features(ts, tf_ms):
    btc_d, eth_d = load_dominance()
    n = len(btc_d)
    f = {}
    di = np.clip(day_index(ts, tf_ms), 0, n - 1)
    # features on the daily arrays, known at the snapshot time of day D
    daily = {}
    for nm, arr in (('eth', eth_d), ('btc', btc_d)):
        for L in (10, 20, 50):
            daily[f'{nm}_ema{L}'] = se.ema_np(arr, L)
        for N in (1, 3, 7):
            daily[f'{nm}_chg{N}'] = chg(arr, N)
    for k, arr in daily.items():
        v = np.full(len(ts), np.nan)
        ok = np.isfinite(arr[di])
        v[ok] = arr[di[ok]]
        f[k] = v
    f['eth_d'] = eth_d[di]
    f['btc_d'] = btc_d[di]
    return f


def session_masks(ctx):
    ts = ctx['bars']['ts']
    tf_ms = ctx['tf_ms']
    mod = se.utc_minute_of_day(ts, tf_ms)
    dow = se.utc_dow(ts, tf_ms)  # 0 = Sunday
    m = {}
    m['london_07_16'] = (mod >= 420) & (mod < 960)
    m['ny_open_1330_17'] = (mod >= 810) & (mod < 1020)
    m['ny_afternoon_17_21'] = (mod >= 1020) & (mod < 1260)
    m['asia_00_07'] = mod < 420
    m['skip_asia'] = mod >= 420
    m['skip_day_open_close'] = ~(((mod >= 0) & (mod < 30)) | (mod >= 1410))
    m['skip_weekend'] = (dow != 0) & (dow != 6)
    m['weekend_only'] = (dow == 0) | (dow == 6)
    for d, name in ((1, 'mon'), (2, 'tue'), (3, 'wed'), (4, 'thu'), (5, 'fri')):
        m['skip_' + name] = dow != d
    return {k: v.astype(np.uint8) for k, v in m.items()}


def dom_masks(f, sig):
    long_ = sig == 1
    short_ = sig == -1

    def rule(cond_long, cond_short):
        return np.where(long_, cond_long, np.where(short_, cond_short, True))

    def weak_strong(weak, strong):
        return rule(weak, strong)

    out = {}
    e = f['eth_d']
    b = f['btc_d']
    for L in (10, 20, 50):
        ema = f[f'eth_ema{L}']
        fin = np.isfinite(ema)
        out[f'ethd_above_ema{L}'] = weak_strong((e > ema) & fin, (e < ema) & fin)
        out[f'ethd_below_ema{L}'] = weak_strong((e < ema) & fin, (e > ema) & fin)
    for N in (1, 3, 7):
        c = f[f'eth_chg{N}']
        fin = np.isfinite(c)
        out[f'ethd_rise_{N}d'] = weak_strong((c > 0) & fin, (c < 0) & fin)
        out[f'ethd_fall_{N}d'] = weak_strong((c < 0) & fin, (c > 0) & fin)
    ema20 = f['eth_ema20']
    c7 = f['eth_chg7']
    out['ethd_above_ema20_and_rise7d'] = weak_strong(
        (e > ema20) & (c7 > 0) & np.isfinite(ema20) & np.isfinite(c7),
        (e < ema20) & (c7 < 0) & np.isfinite(ema20) & np.isfinite(c7))
    for L in (20, 50):
        ema = f[f'btc_ema{L}']
        fin = np.isfinite(ema)
        out[f'btcd_below_ema{L}'] = weak_strong((b < ema) & fin, (b > ema) & fin)
        out[f'btcd_above_ema{L}'] = weak_strong((b > ema) & fin, (b < ema) & fin)
    for N in (3, 7):
        c = f[f'btc_chg{N}']
        fin = np.isfinite(c)
        out[f'btcd_fall_{N}d'] = weak_strong((c < 0) & fin, (c > 0) & fin)
        out[f'btcd_rise_{N}d'] = weak_strong((c > 0) & fin, (c < 0) & fin)
    return {k: v.astype(np.uint8) for k, v in out.items()}


ROW_KEYS = ['config', 'kind', 'filter', 'is_pct', 'oos_pct', 'trades_is', 'trades_oos',
            'win_rate', 'profit_factor', 'max_dd_pct', 'is_sum_r', 'oos_sum_r', 'pos_months']


def main():
    t0 = time.time()
    bars1m = se.load_1m(se.BY_SYMBOL['ETHUSD'])
    spec = se.BY_SYMBOL['ETHUSD']
    rows = []
    summary = {'configs': {}}
    for sym, tf, period, mult, exit_id in CONFIGS:
        ctx = se.make_context(bars1m, tf)
        r = se.Runner(ctx, spec)
        stop, sig = r.signals(period, mult)
        feats = build_dom_features(ctx['bars']['ts'], ctx['tf_ms'])
        dm = dom_masks(feats, sig)
        sm = session_masks(ctx)

        def emit(kind, name, res):
            rows.append(dict(
                config=f'{sym} {tf} p{period} m{mult} {exit_id}', kind=kind, filter=name,
                is_pct=round(res['is_pct'], 4), oos_pct=round(res['oos_pct'], 4),
                trades_is=res['trades_is'], trades_oos=res['trades_oos'],
                win_rate=round(res['win_rate'], 4), profit_factor=round(res['profit_factor'], 4),
                max_dd_pct=round(res['max_dd_pct'], 4),
                is_sum_r=round(res['is_sum_r'], 4), oos_sum_r=round(res['oos_sum_r'], 4),
                pos_months=res['pos_months']))

        ones = np.ones(len(sig), dtype=np.uint8)
        base = r.run(period, mult, exit_id, mask=ones)
        emit('baseline', 'none', base)
        for name, mask in dm.items():
            emit('dominance', name, r.run(period, mult, exit_id, mask=mask))
        for name, mask in sm.items():
            emit('session', name, r.run(period, mult, exit_id, mask=mask))
        best = None
        for dn, dmask in dm.items():
            for sn, smask in sm.items():
                res = r.run(period, mult, exit_id, mask=(dmask & smask))
                emit('combo', dn + '+' + sn, res)
                if best is None or res['is_sum_r'] > best[2]:
                    best = (dn + '+' + sn, res, res['is_sum_r'])
        cname = f'{tf} p{period} m{mult} {exit_id}'
        summary['configs'][cname] = dict(
            baseline=dict(is_pct=round(base['is_pct'], 4), oos_pct=round(base['oos_pct'], 4),
                          is_sum_r=round(base['is_sum_r'], 4), oos_sum_r=round(base['oos_sum_r'], 4),
                          trades_is=base['trades_is'], trades_oos=base['trades_oos']),
            n_dom=len(dm), n_session=len(sm), n_combo=len(dm) * len(sm),
            best_combo=dict(name=best[0], is_pct=round(best[1]['is_pct'], 4),
                            oos_pct=round(best[1]['oos_pct'], 4),
                            is_sum_r=round(best[1]['is_sum_r'], 4),
                            oos_sum_r=round(best[1]['oos_sum_r'], 4),
                            trades_is=best[1]['trades_is'], trades_oos=best[1]['trades_oos']))
        print(f'ETHUSD {tf} p{period} m{mult} {exit_id}: baseline IS {base["is_pct"]:.2f}% OOS {base["oos_pct"]:.2f}% '
              f'sumR {base["is_sum_r"]:.1f}/{base["oos_sum_r"]:.1f}; best combo by IS sumR {best[0]} '
              f'IS {best[1]["is_pct"]:.2f}% OOS {best[1]["oos_pct"]:.2f}% sumR {best[1]["is_sum_r"]:.1f}/{best[1]["oos_sum_r"]:.1f} '
              f'[{time.time()-t0:.0f}s]', flush=True)

    with open('results/scalp2_eth.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=ROW_KEYS)
        w.writeheader()
        w.writerows(rows)
    with open('results/scalp2_eth_summary.json', 'w') as fh:
        json.dump(summary, fh, indent=2)
    print('wrote', len(rows), 'rows')


if __name__ == '__main__':
    main()
