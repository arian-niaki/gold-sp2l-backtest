"""Task 3 filter stage: run the Phase-2 IC-feature filter test on the 26 newly
rebuilt three-classic gate rows, with the identical rule and bar.

For each cell and each IC-surviving feature of the cell's symbol (|IC|>=0.02,
BH q<=0.05, best horizon):
  direction = sign(mean IS Rank IC); threshold = IS median of the feature at
  the cell's IS entry bars; keep trade if d*f >= d*threshold.
Bar (same as Phase 2): OOS net > base, OOS PF >= base, >=30 OOS trades, OOS
max DD and worst day not worse, WF 3/4+, neighbour thresholds (q40, q60) both
above max(0, base OOS net), MC P12 not worse, IS net not lower.
"""
import csv
import json
import os
import sys
import time

import numpy as np

THIS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(THIS))
from nvidia_methods_followup import ext  # noqa: E402

log = ext.log
S = ext.STATE
TC_DIR = S / 'tc_trades'
R = ext.ROOT / 'results'
IS_CUT = '2024-07-01'
SYMS = ['NDXUSD', 'DJIUSD', 'SPXUSD', 'LTCUSD', 'ETHUSD', 'DSHUSD', 'BRNUSD']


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
    return dict(n=len(tr), net=ext_comp(pcts), pf=ext_pf(pcts),
                dd=ext_dd(pcts), wd=ext_wd(tr),
                oos=[t for t in tr if t['date'] >= IS_CUT])


def ext_comp(p):
    eq = 1.0
    for x in p:
        eq *= 1.0 + x / 100.0
        if eq <= 0:
            return -100.0
    return (eq - 1.0) * 100.0


def ext_pf(p):
    gp = sum(x for x in p if x > 0)
    gl = -sum(x for x in p if x < 0)
    return (float('inf') if gp > 0 else 0.0) if gl <= 0 else gp / gl


def ext_dd(p):
    eq = peak = 1.0
    dd = 0.0
    for x in p:
        eq *= 1.0 + x / 100.0
        peak = max(peak, eq)
        dd = max(dd, 1.0 - eq / peak)
    return dd * 100.0


def ext_wd(tr):
    by = {}
    for t in tr:
        by[t['date']] = by.get(t['date'], 0.0) + t['pct']
    return min(by.values()) if by else 0.0


def folds(trades):
    out = {}
    for k, (_, a, b) in enumerate(ext_folds()):
        sub = [t['pct'] for t in trades if a <= t['date'] <= b]
        out[k] = ext_comp(sub)
    return out


def ext_folds():
    from nvidia_methods import common
    return common.FOLDS


def load_cell_trades(key):
    d = json.loads((TC_DIR / (key + '.json')).read_text())
    tr = []
    for t in d['trades']:
        tr.append(dict(date=t['date'], entry_ts=t['entry_ts'], exit_ts=t['exit_ts'],
                       r=float(t['r']), pct=float(t['r']), exit_date=t['date']))
    tr.sort(key=lambda x: (x['date'], x['exit_ts'] or 0))
    return d['row'], tr


def run():
    ext.ensure_dirs()
    from nvidia_methods import features as FT
    from nvidia_methods import common
    ic_rows = ext.rd(R / 'nvidia_methods/_state/full/feature_ic.csv')
    acc = [r for r in ic_rows if str(r.get('accepted_bh')) == 'True']
    acc_by_sym = {}
    for r in acc:
        s = r['symbol']
        cur = acc_by_sym.setdefault(s, {}).get(r['feature'])
        if cur is None or abs(float(r['mean_ic'])) > abs(float(cur['mean_ic'])):
            acc_by_sym[s][r['feature']] = r
    rows_all = []
    cell_summary = []
    for sym in SYMS:
        out_p = S / f'tc_filters_{sym}.json'
        if out_p.exists():
            d = json.loads(out_p.read_text())
            rows_all.extend(d['rows'])
            cell_summary.extend(d['cells'])
            log(f'tc filters {sym}: cached {len(d["rows"])} rows')
            continue
        cells = []
        for p in sorted(TC_DIR.glob(f'*_{sym}_*.json')):
            row, tr = load_cell_trades(p.stem)
            cells.append((p.stem, row, tr))
        if not cells:
            continue
        t0 = time.time()
        d = FT.compute_features(sym)
        ts = d['ts']
        Fm = d['feats']
        names = FT.FEATURE_NAMES
        feats_sym = acc_by_sym.get(sym, {})
        sym_rows, sym_cells = [], []
        for key, row, tr in cells:
            base = _metrics(tr)
            base_oos = _metrics(base['oos'])
            fdict = folds(tr)
            base_wf = sum(1 for v in fdict.values() if v > 0)
            base_mc = _mc_p12_vec([t['pct'] for t in base_oos['oos']])
            ets = np.array([t['entry_ts'] for t in tr], dtype=float)
            idx = np.clip(np.searchsorted(ts, ets.astype(np.int64), side='left') - 1, 0, len(ts) - 1)
            is_idx = [i for i, t in enumerate(tr) if t['date'] < IS_CUT]
            oos_idx = [i for i, t in enumerate(tr) if t['date'] >= IS_CUT]
            best = None
            npass = 0
            for fname, icr in sorted(feats_sym.items(), key=lambda kv: -abs(float(kv[1]['mean_ic']))):
                k = names.index(fname)
                vals = Fm[idx, k].astype(float)
                v_is = vals[is_idx]
                v_is = v_is[np.isfinite(v_is)]
                if len(v_is) < 20:
                    continue
                sign = 1.0 if float(icr['mean_ic']) > 0 else -1.0
                q50 = float(np.quantile(v_is, 0.5))
                q40 = float(np.quantile(v_is, 0.4))
                q60 = float(np.quantile(v_is, 0.6))

                def _apply(th):
                    return [i for i in range(len(tr)) if np.isfinite(vals[i]) and sign * vals[i] >= sign * th]

                ftr = [tr[i] for i in _apply(q50)]
                fm = _metrics(ftr)
                fo = _metrics(fm['oos'])
                wf = sum(1 for v in folds(ftr).values() if v > 0)
                mc = _mc_p12_vec([t['pct'] for t in fo['oos']])
                nb_nets = []
                for th in (q40, q60):
                    nb = [tr[i] for i in _apply(th) if tr[i]['date'] >= IS_CUT]
                    nb_nets.append(ext_comp([t['pct'] for t in nb]))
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
                rr = dict(
                    cell_id='TC_' + key, study='three_classic_strategies', gate=row['gate_label'],
                    strategy=f"Three-classic {row['strategy']} ({row['family']}:{row['variant']})",
                    symbol=sym, tf=('daily' if row['strategy'] in ('ibs', 'turnaround') else '5m'),
                    feature=fname, horizon=icr['horizon'], method=icr['method'],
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
                    pass_bar=len(reasons) == 0, fail_reasons=';'.join(reasons))
                sym_rows.append(rr)
                if reasons == []:
                    npass += 1
                if best is None or fo['net'] > best['filt_oos_net']:
                    best = rr
            sym_cells.append(dict(
                cell_id='TC_' + key, key=key, strategy=row['strategy'], symbol=sym,
                family=row['family'], variant=row['variant'], gate=row['gate_label'],
                params=row['params'], rule=row['rule'],
                is_trades=len(is_idx), is_net=round(base['net'], 4),
                oos_trades=base_oos['n'], oos_net=round(base_oos['net'], 4),
                oos_pf=round(base_oos['pf'], 4), oos_dd=round(base_oos['dd'], 4),
                oos_wd=round(base_oos['wd'], 4), wf_positive_folds=base_wf,
                base_mc_p12=round(base_mc, 4),
                report_oos_trades=int(float(row['oos_trades'])),
                report_oos_net=round(float(row['oos_net_pct']), 4),
                report_is_trades=int(float(row['is_trades'])),
                report_is_net=round(float(row['is_net_pct']), 4),
                feat_tests=sum(1 for r in sym_rows if r['cell_id'] == 'TC_' + key),
                filters_pass=npass,
                best_feature=(best['feature'] if best else ''),
                best_filt_oos_net=(best['filt_oos_net'] if best else ''),
                best_filt_oos_trades=(best['filt_oos_trades'] if best else ''),
                best_pass_bar=(best['pass_bar'] if best else ''),
                best_fail_reasons=(best['fail_reasons'] if best else ''),
            ))
            log(f"tc filt {key}: base OOS {base_oos['n']} tr {base_oos['net']:.2f}%, "
                f"{sum(1 for r in sym_rows if r['cell_id'] == 'TC_' + key)} tests, {npass} pass")
        ext.write_json(out_p, dict(rows=sym_rows, cells=sym_cells))
        rows_all.extend(sym_rows)
        cell_summary.extend(sym_cells)
        del d, Fm
        log(f'tc filters {sym}: {len(cells)} cells, {len(sym_rows)} tests in {time.time() - t0:.0f}s')
    cols = ['cell_id', 'study', 'gate', 'strategy', 'symbol', 'tf', 'feature', 'horizon', 'method',
            'mean_ic', 'q_bh', 'direction', 'threshold_is_q50', 'base_is_trades', 'base_is_net',
            'base_oos_trades', 'base_oos_net', 'base_oos_pf', 'base_oos_dd', 'base_oos_wd', 'base_wf',
            'base_mc_p12', 'filt_is_trades', 'filt_is_net', 'filt_oos_trades', 'filt_oos_net',
            'filt_oos_pf', 'filt_oos_dd', 'filt_oos_wd', 'wf_positive_folds', 'neighbour_oos_q40',
            'neighbour_oos_q60', 'neighbour_ok', 'mc_p12_filt', 'pass_bar', 'fail_reasons']
    with open(ext.OUT / 'tc_filter_results_oos.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction='ignore')
        w.writeheader()
        for r in rows_all:
            w.writerow(r)
    with open(ext.OUT / 'tc_new_cells.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(cell_summary[0].keys()), extrasaction='ignore')
        w.writeheader()
        for r in cell_summary:
            w.writerow(r)
    passing = [r for r in rows_all if r['pass_bar']]
    ext.write_json(S / 'tc_filters_summary.json', dict(
        cells=len(cell_summary), tests=len(rows_all), pass_rows=len(passing),
        cells_pass=sorted(set(r['cell_id'] for r in passing)),
        passing=[f"{r['cell_id']}|{r['feature']}" for r in passing]))


if __name__ == '__main__':
    run()
