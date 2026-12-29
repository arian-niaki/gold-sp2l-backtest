"""Stage 2: turn IC-surviving features into entry filters / confirmations for
the ROBUST / PROMISING cells and test them OOS against the repo bar.

Filter rule for a cell and a surviving feature f (for the cell's symbol):
  - direction d = sign(mean Rank IC) of the best surviving horizon of f;
  - threshold = IS median of f at the cell's IS entry bars (no tuning);
  - keep a trade if d * f(entry bar) >= d * threshold   (i.e. f in the top
    half of its IS entry distribution when IC > 0, bottom half when IC < 0).
The feature is read on the last closed 1-minute bar at or before the entry
timestamp. Nothing is fitted on OOS data.
"""
import json
import os
import time

import numpy as np

from . import common, features as FT


def log(msg):
    print(time.strftime('%H:%M:%S'), msg, flush=True)


def _mc_p12_vec(pcts, n_sims=2000, seed=7):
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


def _metrics(tr):
    pcts = [t['pct'] for t in tr]
    return dict(n=len(tr), net=common.compound(pcts), pf=common.pf_of(pcts),
                dd=common.max_dd(pcts), wd=common.worst_day(tr),
                oos=[t for t in tr if t['date'] >= common.IS_CUT])


def _entry_values(tr, ts, feat_matrix, k):
    """Feature k value at the last closed 1m bar at or before entry time."""
    ets = np.array([t['entry_ts'] for t in tr], dtype=float)
    ets = np.where(np.isfinite(ets), ets, -1)
    idx = np.searchsorted(ts, ets.astype(np.int64), side='left') - 1
    idx = np.clip(idx, 0, len(ts) - 1)
    vals = feat_matrix[idx, k].astype(float)
    vals[ets < 0] = np.nan
    return vals


def run():
    common.ensure_dirs()
    cells = json.load(open(os.path.join(common.STATE, 'inventory.json')))
    ic_rows = common.rd(os.path.join(common.OUT, 'feature_ic.csv'))
    # accepted tests: BH q <= 0.05 and |IC| >= 0.02
    acc = [r for r in ic_rows if str(r.get('accepted_bh')) == 'True']
    acc_by_sym = {}
    for r in acc:
        s = r['symbol']
        f = r['feature']
        best = acc_by_sym.setdefault(s, {})
        cur = best.get(f)
        if cur is None or abs(float(r['mean_ic'])) > abs(float(cur['mean_ic'])):
            best[f] = r
    log(f'accepted features per symbol: { {s: len(v) for s, v in acc_by_sym.items()} }')

    by_sym = {}
    for c in cells:
        if c.get('used', True):
            by_sym.setdefault(c['symbol'], []).append(c)

    out_rows = []
    feat_names = FT.FEATURE_NAMES
    for sym in common.SYMBOLS:
        scells = by_sym.get(sym, [])
        if not scells or sym not in acc_by_sym:
            continue
        t0 = time.time()
        d = FT.compute_features(sym)
        ts = d['ts']
        Fm = d['feats']
        feats_sym = acc_by_sym[sym]
        for c in scells:
            tr = common.load_trades(c)
            if not tr:
                continue
            base = _metrics(tr)
            base_oos = _metrics(base['oos'])
            base_wf, _ = common.fold_positive_count(tr)
            base_mc = _mc_p12_vec([t['pct'] for t in base_oos['oos']])
            is_idx = [i for i, t in enumerate(tr) if t['date'] < common.IS_CUT]
            oos_idx = [i for i, t in enumerate(tr) if t['date'] >= common.IS_CUT]
            for fname, icr in sorted(feats_sym.items(), key=lambda kv: -abs(float(kv[1]['mean_ic']))):
                k = feat_names.index(fname)
                vals = _entry_values(tr, ts, Fm, k)
                v_is = vals[is_idx]
                v_is = v_is[np.isfinite(v_is)]
                if len(v_is) < 20:
                    continue
                sign = 1.0 if float(icr['mean_ic']) > 0 else -1.0
                q50 = float(np.quantile(v_is, 0.5))
                q40 = float(np.quantile(v_is, 0.4))
                q60 = float(np.quantile(v_is, 0.6))

                def _apply(th):
                    keep = [i for i in range(len(tr)) if np.isfinite(vals[i]) and sign * vals[i] >= sign * th]
                    return keep

                keep = _apply(q50)
                ftr = [tr[i] for i in keep]
                fm = _metrics(ftr)
                fo = _metrics(fm['oos'])
                wf, _ = common.fold_positive_count(ftr)
                mc = _mc_p12_vec([t['pct'] for t in fo['oos']])
                # neighbour thresholds: q40 and q60 of the IS entry distribution
                nb_nets = []
                for th in (q40, q60):
                    kp = _apply(th)
                    nb = [tr[i] for i in kp if tr[i]['date'] >= common.IS_CUT]
                    nb_nets.append(common.compound([t['pct'] for t in nb]))
                nb_ok = all(n > max(0.0, base_oos['net']) for n in nb_nets)
                reasons = []
                if fo['n'] < 30:
                    reasons.append('OOS_TRADES_LT_30')
                if not (fo['net'] > base_oos['net']):
                    reasons.append('OOS_NET_NOT_UP')
                if not (fo['pf'] >= base_oos['pf']):
                    reasons.append('OOS_PF_NOT_UP')
                if fo['dd'] > base_oos['dd'] + 1e-9:
                    reasons.append('OOS_DD_WORSE')
                if fo['wd'] < base_oos['wd'] - 1e-9:
                    reasons.append('OOS_WD_WORSE')
                if wf < 3:
                    reasons.append('WF_LT_3')
                if not nb_ok:
                    reasons.append('NEIGHBOUR_UNSTABLE')
                if mc > base_mc + 1e-9:
                    reasons.append('MC_P12_WORSE')
                if fm['net'] < base['net']:
                    reasons.append('IS_NET_LOWER')
                out_rows.append(dict(
                    cell_id=c['cell_id'], study=c['study'], gate=c['gate'], strategy=c['strategy'],
                    symbol=sym, tf=c['tf'], feature=fname, horizon=icr['horizon'], method=icr['method'],
                    mean_ic=round(float(icr['mean_ic']), 5), q_bh=float(icr['q_bh']),
                    direction=('high' if sign > 0 else 'low'), threshold_is_q50=q50,
                    base_is_trades=len(is_idx), base_is_net=round(base['net'], 4),
                    base_oos_trades=base_oos['n'], base_oos_net=round(base_oos['net'], 4),
                    base_oos_pf=round(base_oos['pf'], 4), base_oos_dd=round(base_oos['dd'], 4),
                    base_oos_wd=round(base_oos['wd'], 4), base_wf=base_wf,
                    base_mc_p12=round(base_mc, 4),
                    filt_is_trades=len(ftr) - fo['n'], filt_is_net=round(fm['net'], 4),
                    filt_oos_trades=fo['n'], filt_oos_net=round(fo['net'], 4),
                    filt_oos_pf=round(fo['pf'], 4), filt_oos_dd=round(fo['dd'], 4),
                    filt_oos_wd=round(fo['wd'], 4), wf_positive_folds=wf,
                    neighbour_oos_q40=round(nb_nets[0], 4), neighbour_oos_q60=round(nb_nets[1], 4),
                    neighbour_ok=bool(nb_ok), mc_p12_filt=round(mc, 4),
                    pass_bar=len(reasons) == 0, fail_reasons=';'.join(reasons),
                ))
        log(f'filters {sym}: {len(scells)} cells in {time.time() - t0:.1f}s, rows so far {len(out_rows)}')

    cols = ['cell_id', 'study', 'gate', 'strategy', 'symbol', 'tf', 'feature', 'horizon',
            'method', 'mean_ic', 'q_bh', 'direction', 'threshold_is_q50',
            'base_is_trades', 'base_is_net', 'base_oos_trades', 'base_oos_net', 'base_oos_pf',
            'base_oos_dd', 'base_oos_wd', 'base_wf', 'base_mc_p12',
            'filt_is_trades', 'filt_is_net', 'filt_oos_trades', 'filt_oos_net', 'filt_oos_pf',
            'filt_oos_dd', 'filt_oos_wd', 'wf_positive_folds', 'neighbour_oos_q40',
            'neighbour_oos_q60', 'neighbour_ok', 'mc_p12_filt', 'pass_bar', 'fail_reasons']
    with open(os.path.join(common.OUT, 'filter_results_oos.csv'), 'w', newline='', encoding='utf-8') as fh:
        import csv
        w = csv.writer(fh)
        w.writerow(cols)
        for r in out_rows:
            w.writerow([r.get(k, '') for k in cols])
    npass = sum(1 for r in out_rows if r['pass_bar'])
    cells_pass = sorted(set(r['cell_id'] for r in out_rows if r['pass_bar']))
    json.dump(dict(tests=len(out_rows), pass_rows=npass, cells_pass=cells_pass,
                   timestamp=time.strftime('%Y-%m-%d %H:%M:%S')),
              open(os.path.join(common.STATE, 'filters_summary.json'), 'w'), indent=1)
    log(f'FILTERS DONE: {len(out_rows)} tests, {npass} rows pass the bar, '
        f'{len(cells_pass)} cells improved: {cells_pass}')
