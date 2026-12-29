"""Forward (2026) evaluation of the 8 filter rows that passed the Phase-2 bar.

Rule is unchanged from Phase 2: direction = sign(mean IS Rank IC), threshold =
IS median of the feature at the cell's IS entry bars.  The historical part
(2024-07-01..2025-12-31) is recomputed as a cross-check against the Phase-2
table; the new 2026 trades (2026-01-01..2026-12-29) are the out-of-sample
extension.  Same costs (inside the engine trade r), same 1%/0.05% risk
scaling, same metric definitions.
"""
import csv
import json
import os
import sys

import numpy as np

THIS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(THIS))
from nvidia_methods_followup import ext  # noqa: E402
from nvidia_methods_followup.forward_feat import CELL_FEATS  # noqa: E402

log = ext.log
S = ext.STATE
R = ext.ROOT / 'results'
HOLDOUT = ('2024-07-01', '2025-12-31')
Y2026 = ('2026-01-01', '2026-12-31')


def _mc_p12(pcts, n_sims=2000, seed=7):
    if len(pcts) == 0:
        return 1.0
    a = np.asarray(pcts, dtype=float)
    n = len(a)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_sims, n))
    eq = np.cumprod(1.0 + a[idx] / 100.0, axis=1)
    peak = np.maximum.accumulate(np.c_[np.ones(n_sims), eq], axis=1)[:, 1:]
    dd = 1.0 - eq / peak
    return float((dd.max(axis=1) >= 0.12).mean())


def _comp(p):
    eq = 1.0
    for x in p:
        eq *= 1.0 + x / 100.0
        if eq <= 0:
            return -100.0
    return (eq - 1.0) * 100.0


def _dd(p):
    eq = peak = 1.0
    dd = 0.0
    for x in p:
        eq *= 1.0 + x / 100.0
        peak = max(peak, eq)
        dd = max(dd, 1.0 - eq / peak)
    return dd * 100.0


def _wd(p):
    return min(p) if p else 0.0


def metrics(trades, lo, hi, risk=1.0):
    tr = [t for t in trades if lo <= t['date'] <= hi]
    p = [t['pct'] * risk for t in tr]
    gp = sum(x for x in p if x > 0)
    gl = -sum(x for x in p if x < 0)
    wd = _wd(p)
    dd = _dd(p)
    return dict(n=len(p), net=_comp(p), pf=(gp / gl if gl > 0 else 0.0),
                wr=(100.0 * sum(1 for x in p if x > 0) / len(p) if p else 0.0),
                dd=dd, wd=wd, mc_p12=_mc_p12(p),
                prop_1=bool(wd > -5.0 and dd < 12.0),
                prop_005=bool(_wd([x * 0.05 for x in p]) > -5.0 and _dd([x * 0.05 for x in p]) < 12.0))


def _pref(d, prefix):
    return {f'{prefix}_{k}': (round(v, 4) if isinstance(v, float) else v) for k, v in d.items()}


def run():
    ext.ensure_dirs()
    frows = ext.rd(R / 'nvidia_methods/_state/full/filter_results_oos.csv')
    fmap = {(r['cell_id'], r['feature']): r for r in frows}
    cells = {}
    for cid in ['AT-BREAKOUT_NDXUSD_1m', 'MAref_NDXUSD_1m', 'CLM_DAXEUR_15m', 'TP_LTCUSD_15m_et']:
        cells[cid] = json.loads((S / f'ext_trades_{cid}.json').read_text())
    feat_cache = {}
    out_rows = []
    cell_rows = []
    for cid, cell in cells.items():
        sym = next(c['symbol'] for c in ext.CELLS if c['cell_id'] == cid)
        if sym not in feat_cache:
            z = np.load(S / f'ext_featvals_{sym}.npz')
            feat_cache[sym] = z
        tr = cell['trades']
        for t in tr:
            pnl = t.get('pnl')
            eq = t.get('equity_after')
            if pnl is not None and eq is not None and (eq - pnl) > 0:
                t['pct'] = pnl / (eq - pnl) * 100.0
            else:
                t['pct'] = t['r']
        v = cell['verify']
        # unfiltered per window
        full_hist = dict(n=sum(1 for t in tr if t['date'] < '2026-01-01'),
                         **{k: val for k, val in metrics(tr, '2021-01-01', '2025-12-31', 1.0).items() if k == 'net'})
        row = dict(cell_id=cid, symbol=sym, config=cell['config'],
                   hist_repro_match=v['match'], hist_trades_old=v['n_old'],
                   trades_2026=sum(1 for t in tr if t['date'] >= '2026-01-01'))
        for win_name, (lo, hi) in (('holdout', HOLDOUT), ('y2026', Y2026), ('extoos', ('2024-07-01', '2026-12-31'))):
            row.update(_pref(metrics(tr, lo, hi, 1.0), f'unfilt_{win_name}_1pct'))
            row.update(_pref(metrics(tr, lo, hi, 0.05), f'unfilt_{win_name}_005pct'))
        cell_rows.append(row)

        for fname in CELL_FEATS[cid]:
            fr = fmap[(cid, fname)]
            vals = np.asarray(feat_cache[sym][f'{cid}|{fname}'], dtype=float)
            assert len(vals) == len(tr), (cid, fname, len(vals), len(tr))
            sign = 1.0 if fr['direction'] == 'high' else -1.0
            thr = float(fr['threshold_is_q50'])
            is_vals = np.array([vals[i] for i, t in enumerate(tr)
                                if t['date'] < '2024-07-01' and np.isfinite(vals[i])])
            q50 = float(np.quantile(is_vals, 0.5))
            keep = [i for i in range(len(tr)) if np.isfinite(vals[i]) and sign * vals[i] >= sign * thr]
            ftr = [tr[i] for i in keep]
            o = dict(cell_id=cid, symbol=sym, feature=fname, horizon=fr['horizon'],
                     direction=fr['direction'], mean_ic=float(fr['mean_ic']),
                     q_bh=float(fr['q_bh']), threshold_is_q50=thr,
                     threshold_recomputed=round(q50, 8),
                     threshold_match=bool(abs(q50 - thr) < 1e-6),
                     hist_repro_match=v['match'])
            for win_name, (lo, hi) in (('holdout', HOLDOUT), ('y2026', Y2026), ('extoos', ('2024-07-01', '2026-12-31'))):
                o.update(_pref(metrics(ftr, lo, hi, 1.0), f'filt_{win_name}_1pct'))
                o.update(_pref(metrics(ftr, lo, hi, 0.05), f'filt_{win_name}_005pct'))
                o.update(_pref(metrics(tr, lo, hi, 1.0), f'unfilt_{win_name}_1pct'))
                o.update(_pref(metrics(tr, lo, hi, 0.05), f'unfilt_{win_name}_005pct'))
            # Phase-2 holdout row cross-check (filtered and base)
            o['p2_base_oos_net'] = float(fr['base_oos_net'])
            o['p2_base_oos_trades'] = int(float(fr['base_oos_trades']))
            o['p2_base_oos_pf'] = float(fr['base_oos_pf'])
            o['p2_base_oos_dd'] = float(fr['base_oos_dd'])
            o['p2_base_oos_wd'] = float(fr['base_oos_wd'])
            o['p2_filt_oos_net'] = float(fr['filt_oos_net'])
            o['p2_filt_oos_trades'] = int(float(fr['filt_oos_trades']))
            o['p2_filt_oos_pf'] = float(fr['filt_oos_pf'])
            o['p2_filt_oos_dd'] = float(fr['filt_oos_dd'])
            o['p2_filt_oos_wd'] = float(fr['filt_oos_wd'])
            o['holdout_match_p2'] = bool(
                abs(o['filt_holdout_1pct_net'] - o['p2_filt_oos_net']) < 0.01
                and o['filt_holdout_1pct_n'] == o['p2_filt_oos_trades']
                and abs(o['unfilt_holdout_1pct_net'] - o['p2_base_oos_net']) < 0.01)
            # confirmation checks on the 2026 extension (same bar spirit)
            reasons = []
            f26 = {k[len('filt_y2026_1pct_'):]: val for k, val in o.items() if k.startswith('filt_y2026_1pct_')}
            b26 = {k[len('unfilt_y2026_1pct_'):]: val for k, val in o.items() if k.startswith('unfilt_y2026_1pct_')}
            if not v['match']:
                reasons.append('HIST_NOT_REPRODUCED')
            if f26['n'] < 30:
                reasons.append('Y2026_TRADES_LT_30')
            if not (f26['net'] > b26['net']):
                reasons.append('Y2026_NET_NOT_UP')
            if not (f26['pf'] >= b26['pf']):
                reasons.append('Y2026_PF_NOT_UP')
            if f26['dd'] > b26['dd'] + 1e-9:
                reasons.append('Y2026_DD_WORSE')
            if f26['wd'] < b26['wd'] - 1e-9:
                reasons.append('Y2026_WD_WORSE')
            if f26['mc_p12'] > b26['mc_p12'] + 1e-9:
                reasons.append('Y2026_MC_P12_WORSE')
            if not f26['prop_1'] or not f26['prop_005']:
                reasons.append('Y2026_PROP_FAIL')
            if not (f26['net'] > 0):
                reasons.append('Y2026_NET_NOT_POSITIVE')
            o['y2026_confirmed'] = len(reasons) == 0
            o['y2026_fail_reasons'] = ';'.join(reasons)
            o['y2026_net_delta'] = round(f26['net'] - b26['net'], 4)
            o['y2026_trades_kept_pct'] = round(100.0 * f26['n'] / b26['n'], 1) if b26['n'] else 0.0
            out_rows.append(o)
            log(f"{cid} {fname}: 2026 unfilt n={b26['n']} net={b26['net']:.2f}% dd={b26['dd']:.2f}% | "
                f"filt n={f26['n']} net={f26['net']:.2f}% dd={f26['dd']:.2f}% "
                f"-> {'CONFIRMED' if o['y2026_confirmed'] else 'NOT CONFIRMED: ' + o['y2026_fail_reasons']}")

    cols = list(out_rows[0].keys())
    for r in out_rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with open(ext.OUT / 'forward_2026_results.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction='ignore')
        w.writeheader()
        for r in out_rows:
            w.writerow(r)
    ccols = list(cell_rows[0].keys())
    with open(ext.OUT / 'forward_2026_cells.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=ccols, extrasaction='ignore')
        w.writeheader()
        for r in cell_rows:
            w.writerow(r)
    ext.write_json(S / 'forward_done.json', dict(
        rows=len(out_rows), confirmed=[f"{r['cell_id']}|{r['feature']}" for r in out_rows if r['y2026_confirmed']],
        cells=[r['cell_id'] for r in cell_rows]))


if __name__ == '__main__':
    run()
