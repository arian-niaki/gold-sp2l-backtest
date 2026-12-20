"""Part 4: Volume Profile variants on the best ATR scalp config per symbol/TF.

Configs: for each of the 11 symbols, the best in-sample config of 5m, 15m and
60m from stage 1 (results/scalp_best_tuned.csv = best exit per symbol/TF by IS
net %, at least 30 IS trades; here the best exit per symbol/TF by IS net %).
1m is left out: every 1m best cell is dead in-sample (-95%) or dies in holdout.

Profile method (no traded volume exists in the bid OHLC feed):
  - Built from the Dukascopy 1-minute bars (the stage-1 data), one profile per
    base bar, known at the base bar close.
  - "Range-based volume" proxy: each 1m bar adds its high-low range uniformly
    over the price bins it spans (weight = price range). 48 equal bins over
    the window low..high.
  - POC = centre of the heaviest bin. Value area = 70% of total range volume,
    grown from the POC by adding the heavier adjacent bin; VAL/VAH = lower /
    upper edge of the value area.
  - HVN = bin weight >= 1.5 x mean bin; LVN = 0 < bin weight <= 0.5 x mean.
  - Windows (sources): session = 1m bars of the current UTC day up to the bar
    close; r24 = rolling last 24h of 1m bars; r96 = rolling last 96 base bars.
    Minimum 60 one-minute bars for session and r96, 720 for r24.

Variants (each alone, per source):
  poc_side        long only if close > POC; short only if close < POC
  va_breakout     long only if close > VAH; short only if close < VAL
  va_inside       entry only if VAL <= close <= VAH
  reclaim_poc     long: close > POC and close was <= POC in one of the last
                  3 bars; short: mirror
  skip_hvn        no entry if close is within 0.5 ATR(14) of an HVN centre
  near_lvn        entry only if close is within 0.5 ATR(14) of an LVN centre
  dist_poc_le1    entry only if |close - POC| <= 1.0 ATR(14)
  dist_poc_ge1    entry only if |close - POC| >= 1.0 ATR(14)
  target_vaval    exit at VAH (long) / VAL (short) instead of the config's
                  target; stop = trailing-stop value at entry, no break-even;
                  skip if the value-area edge is not at least 0.3 ATR(14)
                  beyond the entry price
Combos: per source, the 3 entry variants with the highest pooled IS sum R
across the 33 configs are combined into all pairs and the triple (4 combos).

Selection is on in-sample sum R only; holdout is reported and never used.

Output: results/scalp2_vp.csv, results/scalp2_vp_summary.json
"""
import csv
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scalp_engine as se
import scalp2_engine as s2

TFS = ['5m', '15m', '60m']
SOURCES = [('session', 0, 60), ('r24', 1, 720), ('r96', 2, 60)]
ENTRY_VARIANTS = ['poc_side', 'va_breakout', 'va_inside', 'reclaim_poc',
                  'skip_hvn', 'near_lvn', 'dist_poc_le1', 'dist_poc_ge1']
N_BINS = 48


def best_configs():
    """Best exit per symbol and TF by IS net % from stage 1."""
    best = {}
    with open('results/scalp_best_tuned.csv', newline='') as fh:
        for r in csv.DictReader(fh):
            if r['tf'] not in TFS:
                continue
            key = (r['symbol'], r['tf'])
            if key not in best or float(r['is_pct']) > float(best[key]['is_pct']):
                best[key] = r
    out = []
    for sym in [s['symbol'] for s in se.SYMBOLS]:
        for tf in TFS:
            r = best.get((sym, tf))
            if r:
                out.append((sym, tf, int(r['atr_period']), float(r['mult']), r['exit']))
    return out


def vp_features(bars1m, ctx, source, min_bars):
    b = ctx['bars']
    n = len(b['ts'])
    poc = np.full(n, np.nan)
    vah = np.full(n, np.nan)
    val = np.full(n, np.nan)
    hvn = np.full(n, np.nan)
    lvn = np.full(n, np.nan)
    s2.vp_profile_features(
        bars1m['ts'], bars1m['high'], bars1m['low'], bars1m['close'],
        b['ts'], b['close'], float(ctx['tf_ms']), source, N_BINS, min_bars,
        poc, vah, val, hvn, lvn)
    return dict(poc=poc, vah=vah, val=val, hvn=hvn, lvn=lvn)


def variant_masks(vp, ctx, sig, atr14):
    c = ctx['bars']['close']
    n = len(c)
    long_ = sig == 1
    short_ = sig == -1
    any_ = sig != 0
    poc, vah, val = vp['poc'], vp['vah'], vp['val']
    atr = np.where(np.isfinite(atr14) & (atr14 > 0), atr14, np.nan)
    fin = np.isfinite(poc) & np.isfinite(vah) & np.isfinite(val)
    out = {}
    out['poc_side'] = fin & ((long_ & (c > poc)) | (short_ & (c < poc)) | ~any_)
    out['va_breakout'] = fin & ((long_ & (c > vah)) | (short_ & (c < val)) | ~any_)
    out['va_inside'] = fin & ((c >= val) & (c <= vah) | ~any_)
    # reclaim: price crossed the POC within the last 3 bars
    cmin = np.full(n, np.nan)
    cmax = np.full(n, np.nan)
    for k in (1, 2, 3):
        prev = np.full(n, np.nan)
        prev[k:] = c[:-k]
        cmin = np.fmin(cmin, prev)
        cmax = np.fmax(cmax, prev)
    reclaim = fin & ((long_ & (c > poc) & (cmin <= poc)) |
                     (short_ & (c < poc) & (cmax >= poc)) | ~any_)
    out['reclaim_poc'] = reclaim
    hd = np.nan_to_num(vp['hvn'], nan=1e18)
    out['skip_hvn'] = ~(np.isfinite(atr) & (hd < 0.5 * atr)) | ~any_
    ld = np.nan_to_num(vp['lvn'], nan=1e18)
    out['near_lvn'] = (np.isfinite(atr) & (ld <= 0.5 * atr)) | ~any_
    dp = np.abs(c - poc)
    out['dist_poc_le1'] = fin & np.isfinite(atr) & ((dp <= 1.0 * atr) | ~any_)
    out['dist_poc_ge1'] = fin & np.isfinite(atr) & ((dp >= 1.0 * atr) | ~any_)
    return {k: v.astype(np.uint8) for k, v in out.items()}


def target_array(vp, ctx, sig, atr14):
    c = ctx['bars']['close']
    n = len(c)
    tgt = np.zeros(n)
    vah, val = vp['vah'], vp['val']
    fin = np.isfinite(vah) & np.isfinite(val) & np.isfinite(atr14) & (atr14 > 0)
    lo = fin & (sig == 1)
    sh = fin & (sig == -1)
    ok_l = lo & (vah > c) & ((vah - c) >= 0.3 * atr14)
    ok_s = sh & (val < c) & ((c - val) >= 0.3 * atr14)
    tgt[ok_l] = vah[ok_l]
    tgt[ok_s] = val[ok_s]
    return tgt


ROW_KEYS = ['symbol', 'tf', 'atr_period', 'mult', 'exit', 'source', 'kind', 'variant',
            'is_pct', 'oos_pct', 'trades_is', 'trades_oos', 'win_rate', 'profit_factor',
            'max_dd_pct', 'is_sum_r', 'oos_sum_r', 'pos_months']


def main():
    t0 = time.time()
    configs = best_configs()
    print(f'{len(configs)} configs', flush=True)
    rows = []
    by_sym = {}
    for sym, tf, period, mult, exit_id in configs:
        by_sym.setdefault(sym, []).append((tf, period, mult, exit_id))
    stored = []

    for sym, items in by_sym.items():
        spec = se.BY_SYMBOL[sym]
        bars1m = se.load_1m(spec)
        for tf, period, mult, exit_id in items:
            ctx = se.make_context(bars1m, tf)
            r = s2.Runner2(ctx, spec)
            stop, sig = r.signals(period, mult)
            atr14 = r.atr(14)
            ones = np.ones(len(sig), dtype=np.uint8)
            base = r.run(period, mult, exit_id, mask=ones)
            cfg = f'{sym} {tf} p{period} m{mult} {exit_id}'

            def emit(source, kind, variant, res, cfg=cfg, sym=sym, tf=tf,
                     period=period, mult=mult, exit_id=exit_id):
                rows.append(dict(
                    symbol=sym, tf=tf, atr_period=period, mult=mult, exit=exit_id,
                    source=source, kind=kind, variant=variant,
                    is_pct=round(res['is_pct'], 4), oos_pct=round(res['oos_pct'], 4),
                    trades_is=res['trades_is'], trades_oos=res['trades_oos'],
                    win_rate=round(res['win_rate'], 4), profit_factor=round(res['profit_factor'], 4),
                    max_dd_pct=round(res['max_dd_pct'], 4),
                    is_sum_r=round(res['is_sum_r'], 4), oos_sum_r=round(res['oos_sum_r'], 4),
                    pos_months=res['pos_months'], config=cfg))

            emit('none', 'baseline', 'none', base)
            masks_by_source = {}
            for sname, src, min_bars in SOURCES:
                vp = vp_features(bars1m, ctx, src, min_bars)
                masks = variant_masks(vp, ctx, sig, atr14)
                masks_by_source[sname] = masks
                for v in ENTRY_VARIANTS:
                    emit(sname, 'single', v, r.run(period, mult, exit_id, mask=masks[v]))
                tgt = target_array(vp, ctx, sig, atr14)
                emit(sname, 'single_target', 'target_vaval',
                     r.run_ext(period, mult, exit_id, mask=ones, tgt_mode=1, tgt_arr=tgt))
            stored.append(dict(cfg=cfg, r=r, period=period, mult=mult, exit_id=exit_id,
                               masks=masks_by_source))
            print(f'{cfg}: baseline IS {base["is_pct"]:.2f}% OOS {base["oos_pct"]:.2f}% '
                  f'[{time.time()-t0:.0f}s]', flush=True)

    # Pooled IS ranking of the entry variants per profile source (IS only).
    sel = {}
    for sname, _, _ in SOURCES:
        agg = {v: [0.0, 0.0] for v in ENTRY_VARIANTS}
        for row in rows:
            if row['source'] == sname and row['kind'] == 'single':
                agg[row['variant']][0] += row['is_sum_r']
                agg[row['variant']][1] += row['oos_sum_r']
        ranked = sorted(agg.items(), key=lambda kv: -kv[1][0])
        top = [k for k, _ in ranked[:3]]
        combos = [[top[0], top[1]], [top[0], top[1], top[2]], [top[0], top[2]], [top[1], top[2]]]
        sel[sname] = dict(ranking=[[k, round(v[0], 2), round(v[1], 2)] for k, v in ranked],
                          top=top, combos=combos)
        print(sname, 'ranking IS sumR (OOS):', [(k, round(v[0], 1), round(v[1], 1)) for k, v in ranked], flush=True)

    # Second pass: run the selected combos on every config.
    for st in stored:
        r = st['r']
        sym, tf = st['cfg'].split()[0], st['cfg'].split()[1]
        for sname, _, _ in SOURCES:
            masks = st['masks'][sname]
            for combo in sel[sname]['combos']:
                m = masks[combo[0]] & masks[combo[1]]
                if len(combo) == 3:
                    m = m & masks[combo[2]]
                res = r.run(st['period'], st['mult'], st['exit_id'], mask=m)
                rows.append(dict(
                    symbol=sym, tf=tf, atr_period=st['period'], mult=st['mult'],
                    exit=st['exit_id'], source=sname, kind='combo',
                    variant='+'.join(combo), is_pct=round(res['is_pct'], 4),
                    oos_pct=round(res['oos_pct'], 4), trades_is=res['trades_is'],
                    trades_oos=res['trades_oos'], win_rate=round(res['win_rate'], 4),
                    profit_factor=round(res['profit_factor'], 4),
                    max_dd_pct=round(res['max_dd_pct'], 4),
                    is_sum_r=round(res['is_sum_r'], 4), oos_sum_r=round(res['oos_sum_r'], 4),
                    pos_months=res['pos_months'], config=st['cfg']))
        st['masks'] = None
    print('combos done', flush=True)

    with open('results/scalp2_vp.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=ROW_KEYS + ['config'])
        w.writeheader()
        w.writerows(rows)
    with open('results/scalp2_vp_summary.json', 'w') as fh:
        json.dump(dict(selection=sel, n_configs=len(configs), n_rows=len(rows)), fh, indent=2)
    print('wrote', len(rows), 'rows', flush=True)


if __name__ == '__main__':
    main()
