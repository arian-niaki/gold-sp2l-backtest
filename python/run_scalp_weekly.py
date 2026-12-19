"""Stage 3: weekly auto-optimisation per symbol and timeframe.

Candidate pool per timeframe (fixed per run):
  - unfiltered: period in W_PERIODS (10) x mult in W_MULTS (8) x all 7 exits
  - filtered  : same 80 (period, mult) x {trail, best fixed exit for that TF}
                x {top 3 single filters, top 2 filter pairs/triples on IS}
Every candidate is simulated once, then the rolling refit chooses among them
with a trailing 26-week window, minimum 10 trailing trades. No lookahead.
Fallback = ATR(5) x 3.5, trailing exit, no filter.
"""
import argparse
import csv
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
import numpy as np
import scalp_engine as se
from scalp_weekly import run_weekly_refit
from run_scalp_grid import fmt

W_PERIODS = [3, 4, 5, 6, 8, 10, 12, 14, 16, 20]
W_MULTS = [1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0]
TFS = ['1m', '5m', '15m', '60m']


def best_fixed_exit_per_tf():
    sums = {}
    with open('results/scalp_tuning.csv', newline='') as fh:
        for r in csv.DictReader(fh):
            if r['exit'] == 'trail':
                continue
            if int(float(r['trades_is'])) < 30:
                continue
            key = (r['tf'], r['exit'])
            sums[key] = sums.get(key, 0.0) + float(r['is_sum_r'])
    out = {}
    for tf in TFS:
        vals = [(v, k[1]) for k, v in sums.items() if k[0] == tf]
        vals.sort(reverse=True)
        out[tf] = vals[0][1]
    return out


def cand_id(period, mult, exit_id, fids):
    base = f'p{period}_m{mult:g}_{exit_id}'
    if fids:
        base += '_' + '+'.join(fids)
    return base


def work(args):
    symbol, tfs, sel, fixed_exit = args
    spec = se.BY_SYMBOL[symbol]
    t0 = time.time()
    bars1m = se.load_1m(spec)
    weekly_rows = []
    stab_rows = []
    for tf in tfs:
        ctx = se.make_context(bars1m, tf)
        r = se.Runner(ctx, spec)
        top = sel[tf]['top_filters']
        filter_sets = [[top[0]], [top[1]], [top[2]]] + [c for c in sel[tf]['combos'][:2]]
        candidates = []
        # unfiltered grid
        for period in W_PERIODS:
            for mult in W_MULTS:
                stop, sig = r.signals(period, mult)
                ones = np.ones(len(sig), dtype=np.uint8)
                for ex in se.EXITS:
                    ex_id = ex[0]
                    res = r.run(period, mult, ex_id, mask=ones, want_trades=True)
                    ent, _, _, rr = res['trades_list']
                    candidates.append(dict(id=cand_id(period, mult, ex_id, []), entry=ent, r=rr))
                # filtered candidates: trail and best fixed exit
                masks = {}
                for fs in filter_sets:
                    key = '+'.join(fs)
                    masks[key] = se.filter_mask(fs, ctx, sig, period)
                for k, mask in masks.items():
                    for ex_id in ['trail', fixed_exit[tf]]:
                        res = r.run(period, mult, ex_id, mask=mask, want_trades=True)
                        ent, _, _, rr = res['trades_list']
                        candidates.append(dict(id=cand_id(period, mult, ex_id, k.split('+')), entry=ent, r=rr))
        fallback_id = cand_id(se.DEFAULT_PERIOD, se.DEFAULT_MULT, 'trail', [])
        out = run_weekly_refit(candidates, se.SPLIT_MS, trailing_weeks=26, min_trades=10,
                               min_static_trades=10, fallback_id=fallback_id)
        rl = out['rolling']
        st = out['stability']
        sb = out['static_best'] or {}
        fb = out['fallback']
        weekly_rows.append([
            symbol, tf, len(candidates),
            fmt(rl['is_pct']), fmt(rl['oos_pct']), fmt(rl['net_pct']),
            rl['trades'], rl['trades_is'], rl['trades_oos'],
            fmt(rl['win_rate'], 1), fmt(rl['profit_factor']), fmt(rl['max_dd_pct'], 1),
            rl['pos_weeks'], rl['neg_weeks'], rl['weeks'],
            rl['pos_months'], rl['neg_months'], rl['flat_months'],
            st['switches'], st['distinct'], st['modal_id'], fmt(st['modal_share_pct'], 1),
            f'"{st["top_choices"]}"',
            sb.get('id', 'none'), fmt(sb.get('is_sum_r', '')), fmt(sb.get('oos_sum_r', '')),
            fmt(sb.get('net_sum_r', '')), sb.get('trades', ''), sb.get('trades_is', ''), sb.get('trades_oos', ''),
            fb['id'], fmt(fb['is_pct']), fmt(fb['oos_pct']), fmt(fb['net_pct']),
            fmt(rl['oos_pct'] - sb.get('oos_sum_r', 0.0)) if sb else '',
            fmt(rl['net_pct'] - sb.get('net_sum_r', 0.0)) if sb else '',
            fmt(rl['net_pct'] - fb['net_pct']),
        ])
        for ch in out['choices']:
            stab_rows.append([symbol, tf, f'"{ch["id"]}"', ch['weeks'], fmt(ch['share_pct'], 2)])
        print(f'{symbol} {tf}: {len(candidates)} candidates, rolling net {rl["net_pct"]:.1f}% [{time.time() - t0:.0f}s]', flush=True)
    os.makedirs('results/scalp_parts', exist_ok=True)
    with open(f'results/scalp_parts/{symbol}_weekly.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(WEEKLY_HEADER)
        w.writerows(weekly_rows)
    with open(f'results/scalp_parts/{symbol}_weekly_stability.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['symbol', 'tf', 'candidate_id', 'weeks_chosen', 'share_pct'])
        w.writerows(stab_rows)
    return len(weekly_rows)


WEEKLY_HEADER = [
    'symbol', 'tf', 'candidates', 'is_pct', 'holdout_pct', 'net_pct', 'trades', 'trades_is',
    'trades_oos', 'win_rate_pct', 'profit_factor', 'max_dd_pct', 'positive_weeks',
    'negative_weeks', 'weeks', 'positive_months', 'negative_months', 'flat_months',
    'switches', 'distinct_chosen', 'modal_candidate', 'modal_share_pct', 'top_choices',
    'static_best', 'static_is_pct', 'static_holdout_pct', 'static_net_pct',
    'static_trades', 'static_trades_is', 'static_trades_oos',
    'fallback_id', 'fallback_is_pct', 'fallback_holdout_pct', 'fallback_net_pct',
    'refit_gain_holdout_pct', 'refit_gain_net_vs_static_pct', 'refit_gain_net_vs_fallback_pct',
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--symbols', default='')
    ap.add_argument('--tfs', default='1m,5m,15m,60m')
    ap.add_argument('--workers', type=int, default=2)
    args = ap.parse_args()
    symbols = [s for s in args.symbols.split(',') if s] or [s['symbol'] for s in se.SYMBOLS]
    tfs = args.tfs.split(',')
    sel = json.load(open('results/scalp_selection.json'))
    fixed_exit = best_fixed_exit_per_tf()
    print('best fixed exit per tf:', fixed_exit, flush=True)
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        for n in ex.map(work, [(s, tfs, sel, fixed_exit) for s in symbols]):
            print('weekly part', n, flush=True)
    rows = []
    stab = []
    for sym in symbols:
        for kind, dest in (('weekly', rows), ('weekly_stability', stab)):
            p = f'results/scalp_parts/{sym}_{kind}.csv'
            if os.path.exists(p):
                with open(p, newline='') as fh:
                    rd = csv.reader(fh)
                    header = next(rd)
                    if kind == 'weekly':
                        assert header == WEEKLY_HEADER, header
                    dest.extend(rd)
    with open('results/scalp_weekly.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(WEEKLY_HEADER)
        w.writerows(rows)
    with open('results/scalp_weekly_stability.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['symbol', 'tf', 'candidate_id', 'weeks_chosen', 'share_pct'])
        w.writerows(stab)
    print(f'wrote {len(rows)} weekly rows, {len(stab)} stability rows')


if __name__ == '__main__':
    main()
