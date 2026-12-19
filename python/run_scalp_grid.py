"""Stage 1: default-parameter exits and the full per-symbol tuning grid.

For every symbol and timeframe (1m, 5m, 15m, 60m):
  - default ATR(5) x 3.5 with all 7 exit models
  - tuning grid: ATR period 3..20 x multiplier 1.5..6.0 (step 0.5) x 7 exits
Selection uses in-sample only (is_sum_r, minimum 30 IS trades); holdout is
reported next to it and never used to pick parameters.
"""
import argparse
import csv
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
import scalp_engine as se

METRICS = ['is_pct', 'oos_pct', 'net_pct', 'trades', 'trades_is', 'trades_oos',
           'win_rate_pct', 'profit_factor', 'max_dd_pct', 'pos_months', 'neg_months',
           'flat_months', 'sum_r', 'is_sum_r', 'oos_sum_r']


def row_of(res):
    return [res['is_pct'], res['oos_pct'], res['net_pct'], res['trades'],
            res['trades_is'], res['trades_oos'], res['win_rate'], res['profit_factor'],
            res['max_dd_pct'], res['pos_months'], res['neg_months'], res['flat_months'],
            res['sum_r'], res['is_sum_r'], res['oos_sum_r']]


def fmt(v, d=4):
    if v == float('inf') or (isinstance(v, float) and v > 1e9):
        return 'inf'
    if isinstance(v, float):
        return f'{v:.{d}f}'
    return str(v)


def work(symbol, tfs):
    spec = se.BY_SYMBOL[symbol]
    t0 = time.time()
    bars1m = se.load_1m(spec)
    default_rows = []
    grid_rows = []
    for tf in tfs:
        ctx = se.make_context(bars1m, tf)
        r = se.Runner(ctx, spec)
        for ex in se.EXITS:
            res = r.run(se.DEFAULT_PERIOD, se.DEFAULT_MULT, ex[0])
            default_rows.append([symbol, tf, se.DEFAULT_PERIOD, se.DEFAULT_MULT, ex[0]] + [fmt(x) for x in row_of(res)])
        for period in se.ATR_PERIODS:
            for mult in se.ATR_MULTS:
                for ex in se.EXITS:
                    res = r.run(period, mult, ex[0])
                    grid_rows.append([symbol, tf, period, fmt(mult), ex[0]] + [fmt(x) for x in row_of(res)])
        print(f'{symbol} {tf} done [{time.time() - t0:.0f}s]', flush=True)
    os.makedirs('results/scalp_parts', exist_ok=True)
    with open(f'results/scalp_parts/{symbol}_default.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['symbol', 'tf', 'atr_period', 'mult', 'exit'] + METRICS)
        w.writerows(default_rows)
    with open(f'results/scalp_parts/{symbol}_tuning.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['symbol', 'tf', 'atr_period', 'mult', 'exit'] + METRICS)
        w.writerows(grid_rows)
    return len(default_rows), len(grid_rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--symbols', default='')
    ap.add_argument('--tfs', default='1m,5m,15m,60m')
    ap.add_argument('--workers', type=int, default=2)
    args = ap.parse_args()
    symbols = [s for s in args.symbols.split(',') if s] or [s['symbol'] for s in se.SYMBOLS]
    tfs = args.tfs.split(',')
    os.makedirs('results', exist_ok=True)
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(work, sym, tfs) for sym in symbols]
        for f in futs:
            print('part done', f.result(), flush=True)

    default_rows = []
    grid_rows = []
    metric_names = None
    for sym in symbols:
        for kind, dest in (('default', default_rows), ('tuning', grid_rows)):
            path = f'results/scalp_parts/{sym}_{kind}.csv'
            with open(path, newline='') as fh:
                rd = csv.reader(fh)
                header = next(rd)
                if metric_names is None:
                    metric_names = header
                for row in rd:
                    dest.append(row)
    os.makedirs('results', exist_ok=True)
    with open('results/scalp_default.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(metric_names)
        w.writerows(default_rows)
    with open('results/scalp_tuning.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(metric_names)
        w.writerows(grid_rows)

    # Best tuned config per symbol / tf / exit: max IS net %, at least 30 IS trades.
    best = {}
    for row in grid_rows:
        key = (row[0], row[1], row[4])
        is_pct = float(row[5 + 0])
        trades_is = int(float(row[5 + 4]))
        if trades_is < 30:
            continue
        if key not in best or is_pct > float(best[key][5 + 0]):
            best[key] = row
    with open('results/scalp_best_tuned.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['symbol', 'tf', 'atr_period', 'mult', 'exit'] + METRICS)
        for key in sorted(best):
            w.writerow(best[key])
    print(f'wrote {len(default_rows)} default rows, {len(grid_rows)} tuning rows, {len(best)} best rows')


if __name__ == '__main__':
    main()
