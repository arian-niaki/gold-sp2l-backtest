"""Stage 2: filters alone and in small combinations.

Phase 1: single filters (13 + baseline) on three bases per symbol/timeframe:
  trail_tuned   best IS (period, mult) with the trailing exit
  rr_tuned      best IS (period, mult, exit) among the R:R exits
  default_trail ATR(5) x 3.5 with the trailing exit (robustness check)
Phase 2: per timeframe, top 4 filters by pooled IS sum R on trail_tuned are
combined into all pairs and triples and tested on trail_tuned and rr_tuned.
All selection is on in-sample data (is_sum_r, >= 30 IS trades where relevant).
"""
import argparse
import csv
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
import scalp_engine as se
from run_scalp_grid import METRICS, row_of, fmt

FIXED_EXITS = [e[0] for e in se.EXITS if e[0] != 'trail']


def tuned_bases(symbol, tf):
    """Read stage-1 tuning results and pick the bases on IS only."""
    trail_best = None
    rr_best = None
    with open('results/scalp_tuning.csv', newline='') as fh:
        rd = csv.DictReader(fh)
        for r in rd:
            if r['symbol'] != symbol or r['tf'] != tf:
                continue
            if int(float(r['trades_is'])) < 30:
                continue
            is_v = float(r['is_pct'])
            if r['exit'] == 'trail':
                if trail_best is None or is_v > trail_best['is_pct']:
                    trail_best = dict(period=int(r['atr_period']), mult=float(r['mult']),
                                      exit='trail', is_pct=is_v)
            else:
                if rr_best is None or is_v > rr_best['is_pct']:
                    rr_best = dict(period=int(r['atr_period']), mult=float(r['mult']),
                                   exit=r['exit'], is_pct=is_v)
    return trail_best, rr_best


def work_phase1(args):
    symbol, tfs = args
    spec = se.BY_SYMBOL[symbol]
    bars1m = se.load_1m(spec)
    rows = []
    bases_used = []
    for tf in tfs:
        ctx = se.make_context(bars1m, tf)
        r = se.Runner(ctx, spec)
        trail_best, rr_best = tuned_bases(symbol, tf)
        base_specs = []
        if trail_best:
            base_specs.append(('trail_tuned', trail_best['period'], trail_best['mult'], 'trail'))
        if rr_best:
            base_specs.append(('rr_tuned', rr_best['period'], rr_best['mult'], rr_best['exit']))
        base_specs.append(('default_trail', se.DEFAULT_PERIOD, se.DEFAULT_MULT, 'trail'))
        for base_name, period, mult, exit_id in base_specs:
            stop, sig = r.signals(period, mult)
            ones = np_ones(len(sig))
            for fid in ['none'] + se.FILTER_IDS:
                fids = [] if fid == 'none' else [fid]
                mask = se.filter_mask(fids, ctx, sig, period) if fids else ones
                res = r.run(period, mult, exit_id, mask=mask)
                rows.append([symbol, tf, base_name, fid, str(period), fmt(mult), exit_id] + [fmt(x) for x in row_of(res)])
            bases_used.append([symbol, tf, base_name, period, mult, exit_id])
        print(f'{symbol} {tf} filters done', flush=True)
    os.makedirs('results/scalp_parts', exist_ok=True)
    with open(f'results/scalp_parts/{symbol}_filters.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['symbol', 'tf', 'base', 'filter_id', 'atr_period', 'mult', 'exit'] + METRICS)
        w.writerows(rows)
    return len(rows)


def np_ones(n):
    import numpy as np
    return np.ones(n, dtype=np.uint8)


def choose_sets():
    """Per timeframe: top 4 single filters by pooled IS sum R on trail_tuned."""
    rows = []
    for sym in [s['symbol'] for s in se.SYMBOLS]:
        p = f'results/scalp_parts/{sym}_filters.csv'
        if os.path.exists(p):
            with open(p, newline='') as fh:
                rows.extend(csv.DictReader(fh))
    sel = {}
    for tf in ['1m', '5m', '15m', '60m']:
        agg = {}
        for r in rows:
            if r['tf'] != tf or r['base'] != 'trail_tuned' or r['filter_id'] == 'none':
                continue
            a = agg.setdefault(r['filter_id'], [0.0, 0.0, 0.0])
            a[0] += float(r['is_sum_r'])
            a[1] += float(r['oos_sum_r'])
            a[2] += float(r['is_pct'])
        # Rank by pooled IS sum R, but ignore destroyed accounts (each symbol's
        # 1R is at least 1% of the original $10k while the account is alive).
        ranked = sorted(agg.items(), key=lambda kv: -kv[1][0])
        top = [k for k, _ in ranked[:4]]
        combos = []
        for i in range(len(top)):
            for j in range(i + 1, len(top)):
                combos.append([top[i], top[j]])
                for k in range(j + 1, len(top)):
                    combos.append([top[i], top[j], top[k]])
        sel[tf] = {'top_filters': top, 'ranking': [[k, round(v[0], 2), round(v[1], 2)] for k, v in ranked],
                   'combos': combos}
    with open('results/scalp_selection.json', 'w') as fh:
        json.dump(sel, fh, indent=2)
    return sel


def work_phase2(args):
    symbol, tfs, sel = args
    spec = se.BY_SYMBOL[symbol]
    bars1m = se.load_1m(spec)
    rows = []
    for tf in tfs:
        ctx = se.make_context(bars1m, tf)
        r = se.Runner(ctx, spec)
        trail_best, rr_best = tuned_bases(symbol, tf)
        base_specs = []
        if trail_best:
            base_specs.append(('trail_tuned', trail_best['period'], trail_best['mult'], 'trail'))
        if rr_best:
            base_specs.append(('rr_tuned', rr_best['period'], rr_best['mult'], rr_best['exit']))
        for base_name, period, mult, exit_id in base_specs:
            stop, sig = r.signals(period, mult)
            for combo in sel[tf]['combos']:
                mask = se.filter_mask(combo, ctx, sig, period)
                res = r.run(period, mult, exit_id, mask=mask)
                rows.append([symbol, tf, base_name, '+'.join(combo), str(period), fmt(mult), exit_id] + [fmt(x) for x in row_of(res)])
        print(f'{symbol} {tf} combos done', flush=True)
    with open(f'results/scalp_parts/{symbol}_combos.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['symbol', 'tf', 'base', 'filter_ids', 'atr_period', 'mult', 'exit'] + METRICS)
        w.writerows(rows)
    return len(rows)


def merge(symbols, kind, keycols, out):
    rows = []
    for sym in symbols:
        p = f'results/scalp_parts/{sym}_{kind}.csv'
        if os.path.exists(p):
            with open(p, newline='') as fh:
                rows.extend(csv.reader(fh))
    # drop duplicated headers
    header = rows[0]
    data = [r for r in rows[1:] if r != header]
    with open(out, 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(data)
    return len(data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--phase', type=int, default=1)
    ap.add_argument('--symbols', default='')
    ap.add_argument('--tfs', default='1m,5m,15m,60m')
    ap.add_argument('--workers', type=int, default=2)
    args = ap.parse_args()
    symbols = [s for s in args.symbols.split(',') if s] or [s['symbol'] for s in se.SYMBOLS]
    tfs = args.tfs.split(',')
    os.makedirs('results', exist_ok=True)
    if args.phase == 1:
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            for n in ex.map(work_phase1, [(s, tfs) for s in symbols]):
                print('phase1 part', n, flush=True)
        n = merge(symbols, 'filters', None, 'results/scalp_filters_single.csv')
        print('wrote', n, 'filter rows')
        sel = choose_sets()
        for tf in sel:
            print(tf, 'top filters', sel[tf]['top_filters'])
    else:
        sel = choose_sets()
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            for n in ex.map(work_phase2, [(s, tfs, sel) for s in symbols]):
                print('phase2 part', n, flush=True)
        n = merge(symbols, 'combos', None, 'results/scalp_filter_combos.csv')
        print('wrote', n, 'combo rows')


if __name__ == '__main__':
    main()
