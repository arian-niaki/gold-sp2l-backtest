"""Build results/REPORT_SND.md and compact per-symbol summary CSVs."""
import collections
import csv
import json

from snd_report_body import build_body

SYMBOLS = ['NDXUSD', 'DJIUSD', 'ETHUSD', 'BRNUSD', 'XAUUSD', 'SPXUSD', 'DAXEUR',
           'XAGUSD', 'DSHUSD', 'LTCUSD', 'EURUSD']
TFS = ['1m', '5m', '15m', '60m']
TGT = ['fixed_1R', 'fixed_2R', 'fixed_3R', 'opposing_zone', 'next_zone', 'mom_1R_3R']
TAUGHT = ['setforget_fresh', 'engulf_zone', 'tested_confirm', 'qm_mpl', 'sr_flip',
          'fakeout_v1', 'fakeout_v2', 'fakeout_v3', 'cp_continuation', 'wow',
          'oe_counter', 'momentum_location']
CUSTOM = ['sweep_fresh_htf', 'bos_origin', 'nested_htf', 'sd_displacement',
          'quality_continuation']
SESSIONS7 = ['all', 'london', 'ny_open', 'ny_pm', 'skip_asia', 'skip_fri', 'skip_mon']
FILTER_ORDER = ['none', 'fresh', 'dep1', 'base3', 'width15', 'opp3', 'path', 'sd',
                'adx25', 'score3', 'htf_strict', 'htf_ema', 'cp_only', 'reversal_only',
                'fresh_dep', 'fresh_opp3', 'htf_strict_opp3', 'htf_strict_fresh_opp3',
                'htf_strict_fresh_dep', 'fresh_sd_opp3', 'fresh_adx25_opp3',
                'htf_ema_fresh_path', 'dep_base3_opp3', 'all_core']


def F(r, k):
    try:
        return float(r[k])
    except Exception:
        return 0.0


def load(p):
    with open(p, newline='') as fh:
        return list(csv.DictReader(fh))


def pct(v):
    return f'{v:+.1f}%'


def pf(v):
    return 'inf' if v > 1e9 else f'{v:.2f}'


def agg(sub):
    tr = sum(int(r['trades']) for r in sub)
    w = sum(int(r['wins']) for r in sub)
    return dict(n=len(sub), trades=tr, wr=100.0 * w / tr if tr else 0.0,
                is_r=sum(F(r, 'is_sum_r') for r in sub),
                oos_r=sum(F(r, 'oos_sum_r') for r in sub),
                is_pos=sum(F(r, 'is_pct') > 0 for r in sub),
                both=sum(F(r, 'is_pct') > 0 and F(r, 'oos_pct') > 0 for r in sub))


def order_key(r):
    return (SYMBOLS.index(r['symbol']), TFS.index(r['tf']))


def write_csv(path, header, rows):
    with open(path, 'w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def main():
    o1 = load('results/snd_option1.csv')
    o2 = load('results/snd_option2.csv')
    fl = load('results/snd_filters.csv')
    wk = load('results/snd_weekly.csv')
    choices = json.load(open('results/snd_weekly_choices.json'))

    # ---------------- Option 1 pooled by setup (IS-best target) ----------------
    o1_by = collections.defaultdict(list)
    for r in o1:
        o1_by[(r['setup'], r['target'])].append(r)
    o1_best_target = {}
    o1_pool = {}
    for su in TAUGHT + CUSTOM:
        bt, sub = max(((t, o1_by[(su, t)]) for t in TGT), key=lambda kv: agg(kv[1])['is_r'])
        o1_best_target[su] = bt
        o1_pool[su] = agg(sub)

    # Option 1 per-symbol CSVs at the pooled-IS-best target per setup
    sym_rows = {}
    for su in TAUGHT:
        t = o1_best_target[su]
        rows = []
        for r in sorted(o1_by[(su, t)], key=order_key):
            rows.append([r['symbol'], r['tf'], r['setup'], r['target'],
                         int(r['trades']), round(F(r, 'win_rate'), 1),
                         round(F(r, 'is_pct'), 1), round(F(r, 'oos_pct'), 1),
                         round(F(r, 'profit_factor'), 2), round(F(r, 'max_dd_pct'), 1),
                         int(r['pos_months'])])
        sym_rows[su] = rows
    head1 = ['symbol', 'tf', 'setup', 'target', 'trades', 'win_rate', 'is_pct',
             'oos_pct', 'profit_factor', 'max_dd_pct', 'pos_months']
    for name, group in (('a', TAUGHT[0:4]), ('b', TAUGHT[4:8]), ('c', TAUGHT[8:12])):
        rows = []
        for su in group:
            rows.extend(sym_rows[su])
        write_csv(f'results/snd_option1_symbols_{name}.csv', head1, rows)

    # pooled option1 CSV
    rows = []
    for su in TAUGHT + CUSTOM:
        a = o1_pool[su]
        rows.append([su, o1_best_target[su], a['n'], a['trades'], round(a['wr'], 1),
                     round(a['is_r'], 1), round(a['oos_r'], 1), a['is_pos'], a['both']])
    write_csv('results/snd_option1_pooled.csv',
              ['setup', 'is_best_target', 'configs', 'trades', 'win_rate', 'is_sum_r',
               'oos_sum_r', 'is_positive', 'both_positive'], rows)

    # ---------------- Option 2 pooled by setup (IS-best exact config) ----------------
    o2_by_setup = collections.defaultdict(list)
    o2_by_cfg = collections.defaultdict(list)
    for r in o2:
        o2_by_setup[r['setup']].append(r)
        key = (r['target'], r['profile'], r['htf'], r['margin'], r['session'])
        o2_by_cfg[(r['setup'],) + key].append(r)
    o2_best = {}
    for su in CUSTOM:
        key, sub = max(((k[1:], v) for k, v in o2_by_cfg.items() if k[0] == su),
                       key=lambda kv: agg(kv[1])['is_r'])
        o2_best[su] = (key, agg(sub), sub)
    # fixed baseline for custom setups
    o2_base = {}
    for su in CUSTOM:
        sub = o2_by_cfg[(su, 'fixed_3R', 'standard', 'none', 'margin3R', 'all')]
        o2_base[su] = agg(sub)
    # per-symbol CSV for custom setups at IS-best config
    head2 = ['symbol', 'tf', 'setup', 'target', 'profile', 'htf', 'margin', 'session',
             'trades', 'win_rate', 'is_pct', 'oos_pct', 'profit_factor', 'max_dd_pct',
             'pos_months']
    for name, group in (('a', CUSTOM[0:3]), ('b', CUSTOM[3:5])):
        rows = []
        for su in group:
            key, a, sub = o2_best[su]
            for r in sorted(sub, key=order_key):
                rows.append([r['symbol'], r['tf'], r['setup'], r['target'], r['profile'],
                             r['htf'], r['margin'], r['session'], int(r['trades']),
                             round(F(r, 'win_rate'), 1), round(F(r, 'is_pct'), 1),
                             round(F(r, 'oos_pct'), 1), round(F(r, 'profit_factor'), 2),
                             round(F(r, 'max_dd_pct'), 1), int(r['pos_months'])])
        write_csv(f'results/snd_option2_symbols_{name}.csv', head2, rows)
    rows = []
    for su in CUSTOM:
        key, a, sub = o2_best[su]
        b = o2_base[su]
        rows.append([su, '/'.join(key), a['n'], a['trades'], round(a['wr'], 1),
                     round(a['is_r'], 1), round(a['oos_r'], 1), a['is_pos'], a['both'],
                     round(b['is_r'], 1), round(b['oos_r'], 1)])
    write_csv('results/snd_option2_pooled.csv',
              ['setup', 'is_best_config', 'configs', 'trades', 'win_rate', 'is_sum_r',
               'oos_sum_r', 'is_positive', 'both_positive', 'fixed3R_std_is_sum_r',
               'fixed3R_std_oos_sum_r'], rows)

    # ---------------- Filter analysis on chosen setups ----------------
    filter_sets = ['setforget_fresh', 'momentum_location', 'nested_htf',
                   'sd_displacement', 'sweep_fresh_htf']
    filt_summary = {}
    for su in filter_sets:
        vals = {}
        for f in FILTER_ORDER:
            sub = [r for r in fl if r['setup'] == su and r['filter'] == f
                   and r['target'] == 'fixed_3R' and r['session'] == 'all']
            vals[f] = agg(sub)
        ranked = sorted(FILTER_ORDER, key=lambda f: -vals[f]['is_r'])
        top = [f for f in ranked if f != 'none'][:4]
        filt_summary[su] = (vals, ['none'] + top)
    rows = []
    for su in filter_sets:
        vals, settings = filt_summary[su]
        for f in settings:
            a = vals[f]
            rows.append([su, f, a['trades'], round(a['is_r'], 1), round(a['oos_r'], 1),
                         a['is_pos'], a['both']])
    write_csv('results/snd_filters_top.csv',
              ['setup', 'filter', 'trades', 'is_sum_r', 'oos_sum_r', 'is_positive',
               'both_positive'], rows)

    # ---------------- Option 2 HTF and session summary ----------------
    htf_rows = []
    for su in CUSTOM:
        for h in ['none', 'strict', 'ema']:
            sub = o2_by_cfg[(su, 'fixed_3R', 'standard', h, 'margin3R', 'all')]
            a = agg(sub)
            htf_rows.append([su, h, a['trades'], round(a['is_r'], 1), round(a['oos_r'], 1),
                             a['is_pos'], a['both']])
    write_csv('results/snd_htf_modes.csv',
              ['setup', 'htf', 'trades', 'is_sum_r', 'oos_sum_r', 'is_positive',
               'both_positive'], htf_rows)
    ses_rows = []
    for su in CUSTOM:
        best_s, best_a = None, None
        for s in SESSIONS7:
            sub = o2_by_cfg[(su, 'fixed_3R', 'standard', 'none', 'margin3R', s)]
            a = agg(sub)
            if best_a is None or a['is_r'] > best_a['is_r']:
                best_s, best_a = s, a
        ses_rows.append([su, best_s, best_a['trades'], round(best_a['is_r'], 1),
                         round(best_a['oos_r'], 1), best_a['is_pos'], best_a['both']])
    write_csv('results/snd_best_session.csv',
              ['setup', 'best_session_by_is', 'trades', 'is_sum_r', 'oos_sum_r',
               'is_positive', 'both_positive'], ses_rows)

    # ---------------- Option 1 by target (taught only) ----------------
    tgt_rows = []
    for t in TGT:
        sub = [r for r in o1 if r['setup'] in TAUGHT and r['target'] == t]
        a = agg(sub)
        tgt_rows.append((t, a))
    # Option 1 taught both+ >=100 sorted
    o1_bp = [r for r in o1 if r['setup'] in TAUGHT and F(r, 'is_pct') > 0
             and F(r, 'oos_pct') > 0 and int(r['trades']) >= 100]
    o1_bp.sort(key=lambda r: -F(r, 'is_sum_r'))
    # Option 2 both+ excluding DSHUSD 5m, distinct top rows
    o2_bp_all = [r for r in o2 if F(r, 'is_pct') > 0 and F(r, 'oos_pct') > 0
                 and int(r['trades']) >= 100]
    o2_bp = [r for r in o2_bp_all if not (r['symbol'] == 'DSHUSD' and r['tf'] == '5m')]
    o2_bp.sort(key=lambda r: -F(r, 'is_sum_r'))
    seen = set()
    o2_top = []
    for r in o2_bp:
        key = (r['symbol'], r['tf'], r['setup'], r['profile'], r['htf'], r['session'])
        if key in seen:
            continue
        seen.add(key)
        o2_top.append(r)
        if len(o2_top) >= 12:
            break
    # Weekly
    wk_by = {su: agg([r for r in wk if r['setup'] == su]) for su in
             ['setforget_fresh', 'engulf_zone', 'sr_flip', 'quality_continuation']}
    wk_bp = [r for r in wk if F(r, 'is_pct') > 0 and F(r, 'oos_pct') > 0
             and int(r['trades']) > 0]
    wk_bp.sort(key=lambda r: -F(r, 'is_sum_r'))
    wk_ex = {su: agg([r for r in wk if r['setup'] == su and r['symbol'] != 'LTCUSD'])
             for su in wk_by}

    D = dict(globals())
    D.update(locals())
    L = build_body(**D)
    text = '\n'.join(L) + '\n'
    with open('results/REPORT_SND.md', 'w', newline='\n') as fh:
        fh.write(text)
    print('wrote results/REPORT_SND.md', len(text.encode()), 'bytes', len(L), 'lines')


if __name__ == '__main__':
    main()
