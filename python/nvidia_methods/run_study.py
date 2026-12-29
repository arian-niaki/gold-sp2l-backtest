"""CLI driver for the NVIDIA-methods adaptation. Each stage saves state so a
limited run can resume without recomputation.

  python -m nvidia_methods.run_study inventory
  python -m nvidia_methods.run_study ic [--workers N]
  python -m nvidia_methods.run_study filters
  python -m nvidia_methods.run_study portfolio
"""
import argparse
import json
import os
import sys
import time
import traceback

import numpy as np

if __package__ in (None, ''):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from nvidia_methods import common
else:
    from . import common

from . import features as FT


def log(msg):
    print(time.strftime('%H:%M:%S'), msg, flush=True)


# ---------------------------------------------------------------------------
# inventory stage
# ---------------------------------------------------------------------------
def inventory_stage():
    common.ensure_dirs()
    cells = common.build_inventory()
    for c in cells:
        c.setdefault('used', True)
        c.setdefault('note', '')
    rows = []
    for c in cells:
        tr = common.load_trades(c)
        s = common.summarize(tr)
        dn = None if c.get('rep_oos_net') is None else round(s['oos_net_pct'] - c['rep_oos_net'], 3)
        rows.append(dict(
            cell_id=c['cell_id'], study=c['study'], gate=c['gate'], strategy=c['strategy'],
            symbol=c['symbol'], tf=c['tf'], config=c['config'], origin=c['origin'],
            detail=c['detail'], trade_source=c['trade_source'], used=c['used'], note=c['note'],
            rep_is_net=c['rep_is_net'], rep_is_trades=c['rep_is_trades'],
            rep_oos_net=c['rep_oos_net'], rep_oos_trades=c['rep_oos_trades'], rep_oos_pf=c['rep_oos_pf'],
            calc_is_net=round(s['is_net_pct'], 4), calc_is_trades=s['is_trades'],
            calc_oos_net=round(s['oos_net_pct'], 4), calc_oos_trades=s['oos_trades'],
            oos_net_diff_vs_report=dn,
        ))
    cols = list(rows[0].keys())
    with open(os.path.join(common.OUT, 'inventory.csv'), 'w', newline='', encoding='utf-8') as fh:
        w = csv_writer(fh, cols)
        for r in rows:
            w.writerow([r[k] for k in cols])
    json.dump(cells, open(os.path.join(common.STATE, 'inventory.json'), 'w'), indent=1)
    from collections import Counter
    log(f'inventory: {len(cells)} cells, used {sum(1 for c in cells if c["used"])}; '
        f'{dict(Counter(c["study"] for c in cells))}; '
        f'{dict(Counter(c["gate"] for c in cells))}')
    return rows


def csv_writer(fh, cols):
    import csv
    w = csv.writer(fh)
    w.writerow(cols)
    return w


# ---------------------------------------------------------------------------
# IC stage
# ---------------------------------------------------------------------------
def _ic_one(symbol):
    t0 = time.time()
    try:
        rows = FT.ic_screen_symbol(symbol)
        p = os.path.join(common.STATE, f'ic_{symbol}.json')
        json.dump(rows, open(p, 'w'))
        return symbol, len(rows), time.time() - t0, None
    except Exception as e:
        return symbol, 0, time.time() - t0, traceback.format_exc()


def ic_stage(workers=4, symbols=None):
    common.ensure_dirs()
    symbols = symbols or common.SYMBOLS
    todo = [s for s in symbols if not os.path.exists(os.path.join(common.STATE, f'ic_{s}.json'))]
    if todo:
        if workers > 1:
            import multiprocessing as mp
            with mp.Pool(workers) as pool:
                for sym, n, dt, err in pool.imap_unordered(_ic_one, todo):
                    log(f'ic {sym}: {n} rows in {dt:.1f}s' + (f' ERROR {err}' if err else ''))
        else:
            for s in todo:
                sym, n, dt, err = _ic_one(s)
                log(f'ic {sym}: {n} rows in {dt:.1f}s' + (f' ERROR {err}' if err else ''))
    rows = []
    for s in common.SYMBOLS:
        p = os.path.join(common.STATE, f'ic_{s}.json')
        if os.path.exists(p):
            rows.extend(json.load(open(p)))
    # BH + Bonferroni across all finite-p tests
    idx = [i for i, r in enumerate(rows) if r.get('p') is not None and np.isfinite(r['p'])]
    pv = np.array([rows[i]['p'] for i in idx], dtype=float)
    m = len(pv)
    q = FT.bh_adjust(pv)
    n_nom = n_bh = n_bonf = n_ic = 0
    for j, i in enumerate(idx):
        r = rows[i]
        r['q_bh'] = float(q[j])
        r['p_bonf'] = float(min(1.0, r['p'] * m))
        r['accepted_ic'] = bool(abs(r['mean_ic']) >= 0.02)
        r['accepted_p'] = bool(r['p'] <= 0.05)
        r['accepted_nominal'] = bool(r['accepted_ic'] and r['accepted_p'])
        r['accepted_bh'] = bool(r['accepted_ic'] and q[j] <= 0.05)
        r['accepted_bonf'] = bool(r['accepted_ic'] and r['p_bonf'] <= 0.05)
        n_nom += r['accepted_nominal']
        n_bh += r['accepted_bh']
        n_bonf += r['accepted_bonf']
        n_ic += r['accepted_ic']
    cols = ['symbol', 'feature', 'horizon', 'method', 'mean_ic', 't', 'p', 'q_bh',
            'p_bonf', 'n_days', 'ic_pos_pct', 'accepted_ic', 'accepted_p',
            'accepted_nominal', 'accepted_bh', 'accepted_bonf']
    with open(os.path.join(common.OUT, 'feature_ic.csv'), 'w', newline='', encoding='utf-8') as fh:
        w = csv_writer(fh, cols)
        for r in rows:
            w.writerow([r.get(k, '') for k in cols])
    log(f'IC tests: {len(rows)} rows, finite p {m}; |IC|>=0.02: {n_ic}; '
        f'nominal p<=0.05: {n_nom}; BH q<=0.05: {n_bh}; Bonferroni: {n_bonf}')
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stage', choices=['inventory', 'ic', 'filters', 'portfolio'])
    ap.add_argument('--workers', type=int, default=4)
    args = ap.parse_args()
    if args.stage == 'inventory':
        inventory_stage()
    elif args.stage == 'ic':
        ic_stage(workers=args.workers)
    elif args.stage == 'filters':
        from . import filters_stage
        filters_stage.run()
    elif args.stage == 'portfolio':
        from . import portfolio_stage
        portfolio_stage.run()


if __name__ == '__main__':
    main()
