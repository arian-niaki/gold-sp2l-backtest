"""Run the prop-challenge filter grids for TASK 1 (ATR scalp) and TASK 2 (NDX 1m SP2L+BTB).

Outputs:
  results/prop_scalp_filters.csv
  results/prop_ndx_filters.csv
  results/prop_meta.json
"""
import csv
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scalp_engine as se
import btb_engine as be
import run_btb as rb
import prop_engine as pe

COLS = ['task', 'symbol', 'tf', 'setup', 'target', 'filter', 'family',
        'trades', 'trades_is', 'trades_oos', 'win_rate', 'profit_factor',
        'is_pct', 'oos_pct', 'net_pct', 'max_dd_pct', 'max_daily_dd_pct',
        'breach5_pct', 'breach12_pct', 'max_dd_days', 'max_loss_streak',
        'pos_months', 'tick_share_pct', 'weekend_trades',
        'breach5_05', 'breach12_05', 'net_pct_05', 'max_daily_dd_05',
        'breach5_3', 'breach12_3', 'net_pct_3', 'max_daily_dd_3', 'selected']

SCALP_CONFIGS = [
    ('DAXEUR', '15m', 20, 3.5, 'fixed_3R_be1R'),
    ('DAXEUR', '60m', 10, 1.5, 'fixed_3R'),
    ('ETHUSD', '60m', 13, 4.0, 'trail'),
    ('ETHUSD', '15m', 12, 5.0, 'trail'),
]


def write_rows(path, rows):
    with open(path, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, '') for k in COLS})


def cond_for(sig_mode_cond, name):
    return sig_mode_cond[name]


def wrong(x):
    x = np.asarray(x, dtype=float)
    x[~np.isfinite(x)] = np.nan
    return x


# ---------------------------------------------------------------------------
# TASK 1
# ---------------------------------------------------------------------------

def scalp_specs(fp, htf_labels, crypto=False):
    """Single filters and fixed within-family combinations."""
    c = fp.cond
    specs = []  # (name, family, cond)
    specs.append(('baseline', 'baseline', (np.ones(len(fp.close), bool), np.ones(len(fp.close), bool))))
    # HTF
    for h in htf_labels:
        for k in ['ema50', 'ema200', 'slope50', 'slope200', 'struct', 'rsi', 'adx20']:
            specs.append((f'htf_{h}_{k}', 'htf', c[f'{h}_{k}']))
    for h in htf_labels:
        for nm, keys in [
            ('ema50+ema200', ['ema50', 'ema200']),
            ('ema50+slope50', ['ema50', 'slope50']),
            ('ema200+slope200', ['ema200', 'slope200']),
            ('struct+ema50', ['struct', 'ema50']),
            ('rsi+adx20', ['rsi', 'adx20']),
        ]:
            specs.append((f'htf_{h}_{nm}', 'htf', pe.and_cond([c[f'{h}_{k}'] for k in keys])))
    for nm, keys in [
        ('ema50_agree', ['ema50']), ('ema200_agree', ['ema200']),
        ('slope50_agree', ['slope50']), ('struct_agree', ['struct']),
    ]:
        specs.append((f'htf_{nm}', 'htf',
                      pe.and_cond([c[f'{h}_{k}'] for h in htf_labels for k in keys])))
    # Ichimoku entry + LTF
    for k in ['cloud', 'color', 'tk', 'chikou', 'twist', 'kijun_near', 'kijun_side']:
        specs.append((f'ichi_{k}', 'ichi', c[f'ichi_{k}']))
    if 'ltf_cloud' in c:
        specs.append(('ichi_ltf_cloud', 'ichi', c['ltf_cloud']))
    for nm, keys in [
        ('cloud+color', ['cloud', 'color']),
        ('cloud+tk', ['cloud', 'tk']),
        ('cloud+chikou', ['cloud', 'chikou']),
        ('color+tk+chikou', ['color', 'tk', 'chikou']),
        ('cloud+tk+chikou', ['cloud', 'tk', 'chikou']),
        ('all6', ['cloud', 'color', 'tk', 'chikou', 'twist', 'kijun_side']),
    ]:
        specs.append((f'ichi_{nm}', 'ichi', pe.and_cond([c[f'ichi_{k}'] for k in keys])))
    if 'ltf_cloud' in c:
        specs.append(('ichi_cloud+ltf_cloud', 'ichi',
                      pe.and_cond([c['ichi_cloud'], c['ltf_cloud']])))
    # Levels
    for fam in ['pd', 'pw', 'sess', 'round', 'swing']:
        for suf in ['clear05', 'clear10', 'target']:
            specs.append((f'lvl_{fam}_{suf}', 'levels', c[f'lvl_{fam}_{suf}']))
    for nm, key in [('dopen_side', 'dopen_side'), ('all_clear05', 'lvl_all_clear05'),
                    ('all_clear10', 'lvl_all_clear10'), ('all_clear15', 'lvl_all_clear15'),
                    ('all_target', 'lvl_all_target'), ('reclaim', 'lvl_reclaim')]:
        specs.append((f'lvl_{nm}', 'levels', c[key]))
    for nm, keys in [
        ('pd+pw_clear05', ['lvl_pd_clear05', 'lvl_pw_clear05']),
        ('pd+pw+sess_clear05', ['lvl_pd_clear05', 'lvl_pw_clear05', 'lvl_sess_clear05']),
        ('all_clear05+reclaim', ['lvl_all_clear05', 'lvl_reclaim']),
        ('dopen+all_clear05', ['dopen_side', 'lvl_all_clear05']),
    ]:
        specs.append((f'lvl_{nm}', 'levels', pe.and_cond([c[k] for k in keys])))
    return specs


def select_top_by_family(rows, extra_rows, fam, n=2, min_tr=30):
    cand = [r for r in rows + extra_rows if r['family'] == fam and r['trades_is'] >= min_tr]
    if not cand:
        cand = [r for r in rows + extra_rows if r['family'] == fam and r['trades_is'] > 0]
    if not cand:
        cand = [r for r in rows + extra_rows if r['family'] == fam]
    cand.sort(key=lambda r: r['is_pct'], reverse=True)
    out = []
    seen = set()
    for r in cand:
        if r['filter'] not in seen:
            seen.add(r['filter'])
            out.append(r['filter'])
        if len(out) >= n:
            break
    return out


def run_task1():
    rows = []
    meta = {}
    for sym, tf, period, mult, exit_id in SCALP_CONFIGS:
        spec = se.BY_SYMBOL[sym]
        bars1m = se.load_1m(spec)
        ctx = se.make_context(bars1m, tf)
        fp = pe.FeaturePack(bars1m, ctx, sym,
                            [('1h', 60), ('4h', 240)],
                            {'15m': 5, '60m': 15}.get(tf))
        runner = se.Runner(ctx, spec)
        stop, sig = runner.signals(period, mult)
        hn = {'DAXEUR': 100, 'ETHUSD': 50}.get(sym, 10)
        label = f'{sym} {tf} ATR{period}x{mult} {exit_id}'
        specs = scalp_specs(fp, ['1h', '4h'], crypto=(sym == 'ETHUSD'))
        if sym == 'ETHUSD':
            specs.append(('prop_no_weekend', 'prop', fp.cond['no_weekend']))
        cond_by_name = {nm: cond for nm, _fam, cond in specs}
        base_meta = dict(task='1', symbol=sym, tf=tf,
                         setup=f'ATR{period}x{mult}_{exit_id}', target=exit_id)
        t0 = time.time()
        local_rows = []
        for nm, fam, cond in specs:
            mask = pe.make_mask(sig, cond)
            res = runner.run(period, mult, exit_id, mask=mask, want_trades=True)
            tr = pe.trades_from_runner(res)
            m = dict(base_meta, filter=nm, family=fam)
            r = pe.make_row(m, tr)
            local_rows.append(r)
            rows.append(r)
        # adaptive cross-family combinations, selected on IS only
        top_h = select_top_by_family(local_rows, [], 'htf')
        top_i = select_top_by_family(local_rows, [], 'ichi')
        top_l = select_top_by_family(local_rows, [], 'levels')
        combos = []
        for h in top_h:
            for i in top_i:
                combos.append((f'X_{h}+{i}', 'combo_hi', [h, i]))
        for h in top_h:
            for l in top_l:
                combos.append((f'X_{h}+{l}', 'combo_hl', [h, l]))
        for i in top_i:
            for l in top_l:
                combos.append((f'X_{i}+{l}', 'combo_il', [i, l]))
        for h in top_h[:1]:
            for i in top_i[:1]:
                for l in top_l[:1]:
                    combos.append((f'X_{h}+{i}+{l}', 'combo_hil', [h, i, l]))
        if sym == 'ETHUSD':
            top_any = [r['filter'] for r in sorted(
                [x for x in local_rows if x['family'] in ('htf', 'ichi', 'levels')
                 and x['trades_is'] >= 30],
                key=lambda x: x['is_pct'], reverse=True)[:2]]
            for nm0 in top_any:
                combos.append((f'X_{nm0}+prop_no_weekend', 'combo_prop', [nm0, 'prop_no_weekend']))
        for nm, fam, names in combos:
            cond = pe.and_cond([cond_by_name[x] for x in names])
            mask = pe.make_mask(sig, cond)
            res = runner.run(period, mult, exit_id, mask=mask, want_trades=True)
            tr = pe.trades_from_runner(res)
            m = dict(base_meta, filter=nm, family=fam)
            r = pe.make_row(m, tr)
            local_rows.append(r)
            rows.append(r)
        # mark best IS row (min 30 IS trades) per config
        elig = [r for r in local_rows if r['trades_is'] >= 30]
        if not elig:
            elig = local_rows
        best = max(elig, key=lambda r: r['is_pct'])
        best['selected'] = 1
        print(label, 'rows', len(local_rows), f'{time.time()-t0:.1f}s',
              'best', best['filter'], round(best['is_pct'], 1), round(best['oos_pct'], 1),
              flush=True)
        meta[label] = dict(config={'symbol': sym, 'tf': tf, 'period': period, 'mult': mult,
                                   'exit': exit_id},
                           tested=len(local_rows), best=best['filter'],
                           best_is=best['is_pct'], best_oos=best['oos_pct'])
    write_rows('results/prop_scalp_filters.csv', rows)
    return rows, meta


# ---------------------------------------------------------------------------
# TASK 2
# ---------------------------------------------------------------------------

def gen_struct_events(bars, atr, adx, pdi, mdi, pdh, pdl, sp):
    n = len(bars['ts'])
    cap = n // 3 + 1024
    d = dict(
        bar=np.empty(cap, dtype=np.int64), dir=np.empty(cap, dtype=np.int8),
        entry=np.empty(cap), stop=np.empty(cap), risk=np.empty(cap),
        sadx=np.empty(cap, dtype=np.uint8), sleg=np.empty(cap, dtype=np.uint8),
        hs=np.zeros(cap, dtype=np.uint8), he=np.zeros(cap, dtype=np.uint8),
        o10=np.zeros(cap, dtype=np.uint8), o05=np.zeros(cap, dtype=np.uint8),
        path=np.ones(cap, dtype=np.uint8))
    n_ev = be.gen_events(
        bars['open'], bars['high'], bars['low'], bars['close'], atr, adx, pdi, mdi,
        d['hs'], d['he'], pdh, pdl,
        sp['S'], sp['spike_atr'], sp['retest_window'], sp['leg_lookback'],
        sp['retest_tol'], sp['invalid_atr'], sp['sl_buf'],
        d['bar'], d['dir'], d['entry'], d['stop'], d['risk'],
        d['sadx'], d['sleg'], d['hs'], d['he'], d['o10'], d['o05'], d['path'], cap)
    out = {k: v[:n_ev].copy() for k, v in d.items()}
    return out


def merge_events(a, b):
    out = {}
    for k in a:
        out[k] = np.concatenate([a[k], b[k]])
    order = np.argsort(out['bar'], kind='stable')
    for k in out:
        out[k] = out[k][order]
    return out


def sim_ndx(bars, ev, cond, target_mode, spec):
    n_ev = len(ev['bar'])
    if cond is None:
        idx = np.arange(n_ev)
    else:
        keep = pe.event_pass(ev['dir'], ev['bar'], cond)
        idx = np.flatnonzero(keep)
    cap_tr = len(idx) + 32
    tr_ent = np.empty(cap_tr, dtype=np.int64)
    tr_ext = np.empty(cap_tr, dtype=np.int64)
    tr_r = np.empty(cap_tr, dtype=float)
    if len(idx) == 0:
        return (np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.int64),
                np.zeros(0, dtype=float))
    nt = pe.sim_events(
        bars['open'], bars['high'], bars['low'], bars['close'], bars['ts'],
        float(se.TF_MIN['1m'] * MIN_MS),
        np.ascontiguousarray(ev['bar'][idx]), np.ascontiguousarray(ev['dir'][idx]),
        np.ascontiguousarray(ev['entry'][idx]), np.ascontiguousarray(ev['stop'][idx]),
        np.ascontiguousarray(ev['risk'][idx]), np.ascontiguousarray(ev['sadx'][idx]),
        np.ascontiguousarray(ev['sleg'][idx]), len(idx), target_mode,
        spec['spread'], spec['commission_rt'], spec['lot_size'], spec['leverage'],
        tr_ent, tr_ext, tr_r, cap_tr)
    return (tr_ent[:nt].copy(), tr_ext[:nt].copy(), tr_r[:nt].copy())


MIN_MS = pe.MIN_MS


def ndx_specs(fp):
    c = fp.cond
    n = len(fp.close)
    specs = [('baseline', 'baseline', (np.ones(n, bool), np.ones(n, bool)))]
    htfs = ['5m', '15m', '1h']
    for h in htfs:
        for k in ['ema50', 'ema200', 'slope50', 'slope200', 'struct']:
            specs.append((f'htf_{h}_{k}', 'htf', c[f'{h}_{k}']))
    for h in htfs:
        for nm, keys in [
            ('ema50+ema200', ['ema50', 'ema200']),
            ('ema50+slope50', ['ema50', 'slope50']),
            ('ema200+slope200', ['ema200', 'slope200']),
            ('struct+ema50', ['struct', 'ema50']),
        ]:
            specs.append((f'htf_{h}_{nm}', 'htf', pe.and_cond([c[f'{h}_{k}'] for k in keys])))
    for nm, hlist, key in [
        ('ema50_5m+15m', ['5m', '15m'], 'ema50'),
        ('ema50_15m+1h', ['15m', '1h'], 'ema50'),
        ('ema50_all', htfs, 'ema50'),
        ('ema200_5m+15m', ['5m', '15m'], 'ema200'),
        ('ema200_15m+1h', ['15m', '1h'], 'ema200'),
        ('struct_all', htfs, 'struct'),
    ]:
        specs.append((f'htf_{nm}', 'htf', pe.and_cond([c[f'{h}_{key}'] for h in hlist])))
    for k in ['cloud', 'color', 'tk', 'chikou', 'twist', 'kijun_near', 'kijun_side']:
        specs.append((f'ichi_{k}', 'ichi', c[f'ichi_{k}']))
    for h in ['5m', '15m', '1h']:
        specs.append((f'ichi_htf_{h}_cloud', 'ichi', c[f'ichi_{h}_cloud']))
    for nm, keys in [
        ('cloud+color', ['ichi_cloud', 'ichi_color']),
        ('cloud+tk', ['ichi_cloud', 'ichi_tk']),
        ('cloud+chikou', ['ichi_cloud', 'ichi_chikou']),
        ('color+tk+chikou', ['ichi_color', 'ichi_tk', 'ichi_chikou']),
        ('cloud+tk+chikou', ['ichi_cloud', 'ichi_tk', 'ichi_chikou']),
        ('all6', ['ichi_cloud', 'ichi_color', 'ichi_tk', 'ichi_chikou',
                  'ichi_twist', 'ichi_kijun_side']),
    ]:
        specs.append((f'ichi_{nm}', 'ichi', pe.and_cond([c[k] for k in keys])))
    for h in ['5m', '15m', '1h']:
        specs.append((f'ichi_cloud+htf_{h}_cloud', 'ichi',
                      pe.and_cond([c['ichi_cloud'], c[f'ichi_{h}_cloud']])))
    for fam in ['pd', 'pw', 'sess', 'round', 'swing']:
        for suf in ['clear05', 'clear10', 'target']:
            specs.append((f'lvl_{fam}_{suf}', 'levels', c[f'lvl_{fam}_{suf}']))
    for nm, key in [('dopen_side', 'dopen_side'), ('all_clear05', 'lvl_all_clear05'),
                    ('all_clear10', 'lvl_all_clear10'), ('all_clear15', 'lvl_all_clear15'),
                    ('all_target', 'lvl_all_target'), ('reclaim', 'lvl_reclaim')]:
        specs.append((f'lvl_{nm}', 'levels', c[key]))
    for nm, keys in [
        ('pd+pw_clear05', ['lvl_pd_clear05', 'lvl_pw_clear05']),
        ('pd+pw+sess_clear05', ['lvl_pd_clear05', 'lvl_pw_clear05', 'lvl_sess_clear05']),
        ('all_clear05+reclaim', ['lvl_all_clear05', 'lvl_reclaim']),
        ('dopen+all_clear05', ['dopen_side', 'lvl_all_clear05']),
    ]:
        specs.append((f'lvl_{nm}', 'levels', pe.and_cond([c[k] for k in keys])))
    return specs


def run_task2():
    spec = se.BY_SYMBOL['NDXUSD']
    bars1m = se.load_1m(spec)
    bars = bars1m
    n = len(bars['ts'])
    tf_ms = 60_000
    atr = se.wilder_atr(bars['high'], bars['low'], bars['close'], 14)
    adx, pdi, mdi = be.wilder_dmi(bars['high'], bars['low'], bars['close'], 14)
    pdh, pdl = rb.prev_day_levels(bars, tf_ms)
    structures = dict(be.STRUCTURES)
    ev_btb = gen_struct_events(bars, atr, adx, pdi, mdi, pdh, pdl, structures['A_base'])
    ev_sp2l = gen_struct_events(bars, atr, adx, pdi, mdi, pdh, pdl, structures['B_tight'])
    ev_combo = merge_events(ev_btb, ev_sp2l)
    ctx = dict(tf_name='1m', tf_ms=tf_ms, bars=bars, atr14=atr,
               month=se.month_codes(bars['ts'], tf_ms),
               day=se.day_index(bars['ts'], tf_ms))
    print('NDX events: BTB', len(ev_btb['bar']), 'SP2L', len(ev_sp2l['bar']),
          'combo', len(ev_combo['bar']), flush=True)
    t0 = time.time()
    fp = pe.FeaturePack(bars1m, ctx, 'NDXUSD',
                        [('5m', 5), ('15m', 15), ('1h', 60)], 5)
    print('NDX features', f'{time.time()-t0:.1f}s', flush=True)
    specs = ndx_specs(fp)
    cond_by_name = {nm: cond for nm, _fam, cond in specs}
    rows = []
    meta = {}

    # unfiltered BTB-only and SP2L-only baselines, for reference
    for sname, ev in [('BTB_only', ev_btb), ('SP2L_only', ev_sp2l)]:
        for ti, tname in enumerate(pe.TGT_NAMES):
            tr = sim_ndx(bars, ev, None, ti, spec)
            m = dict(task='2', symbol='NDXUSD', tf='1m', setup=sname, target=tname,
                     filter='baseline', family='baseline')
            rows.append(pe.make_row(m, tr))

    for setup_name, ev in [('SP2L+BTB', ev_combo)]:
        for ti, tname in enumerate(pe.TGT_NAMES):
            local_rows = []
            base_meta = dict(task='2', symbol='NDXUSD', tf='1m', setup=setup_name, target=tname)
            for nm, fam, cond in specs:
                tr = sim_ndx(bars, ev, cond, ti, spec)
                m = dict(base_meta, filter=nm, family=fam)
                r = pe.make_row(m, tr)
                local_rows.append(r)
                rows.append(r)
            top_h = select_top_by_family(local_rows, [], 'htf', n=2, min_tr=20)
            top_i = select_top_by_family(local_rows, [], 'ichi', n=2, min_tr=20)
            top_l = select_top_by_family(local_rows, [], 'levels', n=2, min_tr=20)
            combos = []
            for h in top_h:
                for i in top_i:
                    combos.append((f'X_{h}+{i}', 'combo_hi', [h, i]))
            for h in top_h:
                for l in top_l:
                    combos.append((f'X_{h}+{l}', 'combo_hl', [h, l]))
            for i in top_i:
                for l in top_l:
                    combos.append((f'X_{i}+{l}', 'combo_il', [i, l]))
            for h in top_h[:1]:
                for i in top_i[:1]:
                    for l in top_l[:1]:
                        combos.append((f'X_{h}+{i}+{l}', 'combo_hil', [h, i, l]))
            for nm, fam, names in combos:
                cond = pe.and_cond([cond_by_name[x] for x in names])
                tr = sim_ndx(bars, ev, cond, ti, spec)
                m = dict(base_meta, filter=nm, family=fam)
                r = pe.make_row(m, tr)
                local_rows.append(r)
                rows.append(r)
            elig = [r for r in local_rows if r['trades_is'] >= 20]
            if not elig:
                elig = local_rows
            best = max(elig, key=lambda r: r['is_pct'])
            best['selected'] = 1
            meta[tname] = dict(tested=len(local_rows), best=best['filter'],
                               best_is=best['is_pct'], best_oos=best['oos_pct'],
                               best_tr=best['trades'])
            print('NDX', tname, 'rows', len(local_rows), 'best', best['filter'],
                  round(best['is_pct'], 1), round(best['oos_pct'], 1),
                  'tr', best['trades'], flush=True)
    write_rows('results/prop_ndx_filters.csv', rows)
    return rows, meta


def main():
    t0 = time.time()
    args = sys.argv[1:]
    meta = {}
    if '--only' in args and args[args.index('--only') + 1] == '2':
        rows2, m2 = run_task2()
        meta['task2'] = m2
        with open('results/prop_meta_task2.json', 'w') as fh:
            json.dump(meta, fh, indent=2)
    elif '--only' in args and args[args.index('--only') + 1] == '1':
        rows1, m1 = run_task1()
        meta['task1'] = m1
        with open('results/prop_meta_task1.json', 'w') as fh:
            json.dump(meta, fh, indent=2)
    else:
        rows1, m1 = run_task1()
        meta['task1'] = m1
        rows2, m2 = run_task2()
        meta['task2'] = m2
        with open('results/prop_meta.json', 'w') as fh:
            json.dump(meta, fh, indent=2)
    print('total', f'{time.time()-t0:.1f}s')


if __name__ == '__main__':
    main()
