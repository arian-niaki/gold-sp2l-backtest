"""Run the Supply & Demand study: Option 1, Option 2, filters and weekly refit.

Phases (all use the same 1m Dukascopy bid data, costs and IS/holdout split):
  option1  taught setups 0..16 x 6 targets x 1m/5m/15m/60m
  option2  5 custom setups x 6 targets x 2 quality profiles x 3 HTF modes
           x 2 margin modes x 7 sessions x 1m/5m/15m/60m
  filters  17 setups x 24 filter settings x 2 targets x 2 sessions x 1m/5m/15m
  weekly   setups 0, 1, 4, 16 x 252 candidates, trailing 26 weeks, no look-ahead

CLI: python3 python/run_snd.py --phase all [--symbols A,B] [--tag part1]
"""
import csv
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scalp_engine as se
import snd_engine as sg
import run_btb

TFS = ['1m', '5m', '15m']
TFS_OPT1 = ['1m', '5m', '15m', '60m']
TGT_NAMES = [x[0] for x in sg.TARGETS]
HTF_NAMES = [x[0] for x in sg.HTF_MODES]
SES_NAMES = [x[0] for x in sg.SESSIONS]
SETUP_NAMES = [name for _, name in sg.SETUPS]

BASE_COLS = ['trades', 'trades_is', 'trades_oos', 'wins', 'losses', 'win_rate',
             'profit_factor', 'is_pct', 'oos_pct', 'net_pct', 'max_dd_pct',
             'pos_months', 'neg_months', 'flat_months', 'is_sum_r', 'oos_sum_r',
             'sum_r']
OPT1_COLS = ['symbol', 'tf', 'setup', 'target'] + BASE_COLS
OPT2_COLS = ['symbol', 'tf', 'setup', 'target', 'profile', 'htf', 'margin',
             'session'] + BASE_COLS
FILTER_COLS = ['symbol', 'tf', 'setup', 'filter', 'target', 'session'] + BASE_COLS
WEEK_COLS = ['symbol', 'tf', 'setup', 'weeks_traded', 'trades', 'trades_is',
             'trades_oos', 'wins', 'losses', 'win_rate', 'profit_factor',
             'is_pct', 'oos_pct', 'net_pct', 'max_dd_pct', 'pos_months',
             'is_sum_r', 'oos_sum_r', 'sum_r']

PROFILES = [
    ('standard', dict(fresh_mode=0, dep_min=0.0, base_max=0, width_max=0.0)),
    ('strict', dict(fresh_mode=1, dep_min=1.0, base_max=3, width_max=1.5)),
]

FILTER_SETTINGS = [
    ('none', {}),
    ('fresh', dict(fresh_mode=1)),
    ('dep1', dict(dep_min=1.0)),
    ('base3', dict(base_max=3)),
    ('width15', dict(width_max=1.5)),
    ('opp3', dict(opp_min=3.0)),
    ('path', dict(path_mode=1)),
    ('sd', dict(sd_mode=1)),
    ('adx25', dict(adx_min=25.0)),
    ('score3', dict(score_min=3)),
    ('htf_strict', dict(htf_mode=1)),
    ('htf_ema', dict(htf_mode=2)),
    ('cp_only', dict(cp_mode=1)),
    ('reversal_only', dict(cp_mode=2)),
    ('fresh_dep', dict(fresh_mode=1, dep_min=1.0)),
    ('fresh_opp3', dict(fresh_mode=1, opp_min=3.0)),
    ('htf_strict_opp3', dict(htf_mode=1, opp_min=3.0)),
    ('htf_strict_fresh_opp3', dict(htf_mode=1, fresh_mode=1, opp_min=3.0)),
    ('htf_strict_fresh_dep', dict(htf_mode=1, fresh_mode=1, dep_min=1.0)),
    ('fresh_sd_opp3', dict(fresh_mode=1, sd_mode=1, opp_min=3.0)),
    ('fresh_adx25_opp3', dict(fresh_mode=1, adx_min=25.0, opp_min=3.0)),
    ('htf_ema_fresh_path', dict(htf_mode=2, fresh_mode=1, path_mode=1)),
    ('dep_base3_opp3', dict(dep_min=1.0, base_max=3, opp_min=3.0)),
    ('all_core', dict(htf_mode=1, fresh_mode=1, dep_min=1.0, base_max=3,
                      opp_min=3.0, path_mode=1, sd_mode=1, score_min=3)),
]


def fmt_row(sym, tf, keys, r):
    return keys + [
        int(r['trades']), int(r['trades_is']), int(r['trades_oos']),
        int(r['wins']), int(r['losses']), round(r['win_rate'], 4),
        round(r['profit_factor'], 4), round(r['is_pct'], 4),
        round(r['oos_pct'], 4), round(r['net_pct'], 4),
        round(r['max_dd_pct'], 4), int(r['pos_months']), int(r['neg_months']),
        int(r['flat_months']), round(r['is_sum_r'], 4),
        round(r['oos_sum_r'], 4), round(r['sum_r'], 4),
    ]


def out_path(name, tag):
    d = 'results/snd_parts' if tag else 'results'
    os.makedirs(d, exist_ok=True)
    base = f'{tag}_{name}' if tag else f'snd_{name}'
    return os.path.join(d, base)


def main():
    t0 = time.time()
    args = sys.argv[1:]
    phase = 'all'
    if '--phase' in args:
        phase = args[args.index('--phase') + 1]
    only_syms = None
    if '--symbols' in args:
        only_syms = args[args.index('--symbols') + 1].split(',')
    tag = None
    if '--tag' in args:
        tag = args[args.index('--tag') + 1]
    only_tfs = None
    if '--tfs' in args:
        only_tfs = args[args.index('--tfs') + 1].split(',')
    phases = ['option1', 'option2', 'filters', 'weekly'] if phase == 'all' else [phase]
    for p in phases:
        if p not in ('option1', 'option2', 'filters', 'weekly'):
            raise SystemExit(f'unknown phase {p}')

    handles = {}
    writers = {}
    if 'option1' in phases:
        handles['option1'] = open(out_path('option1.csv', tag), 'w', newline='')
        writers['option1'] = csv.writer(handles['option1'], lineterminator='\n')
        writers['option1'].writerow(OPT1_COLS)
    if 'option2' in phases:
        handles['option2'] = open(out_path('option2.csv', tag), 'w', newline='')
        writers['option2'] = csv.writer(handles['option2'], lineterminator='\n')
        writers['option2'].writerow(OPT2_COLS)
    if 'filters' in phases:
        handles['filters'] = open(out_path('filters.csv', tag), 'w', newline='')
        writers['filters'] = csv.writer(handles['filters'], lineterminator='\n')
        writers['filters'].writerow(FILTER_COLS)
    if 'weekly' in phases:
        handles['weekly'] = open(out_path('weekly.csv', tag), 'w', newline='')
        writers['weekly'] = csv.writer(handles['weekly'], lineterminator='\n')
        writers['weekly'].writerow(WEEK_COLS)
    weeks = np.arange(run_btb.FIRST_MONDAY, 1767139200000, run_btb.WEEK_MS, dtype=np.int64)
    week_choices = []

    for spec in se.SYMBOLS:
        sym = spec['symbol']
        if only_syms and sym not in only_syms:
            continue
        t_sym = time.time()
        bars1m = se.load_1m(spec)
        htf = sg.make_htf(bars1m, 240)
        for tf in TFS_OPT1:
            if only_tfs and tf not in only_tfs:
                continue
            ev, ctx = sg.build_events(bars1m, tf, htf)
            t_build = time.time()
            if 'option1' in phases:
                for sid in range(17):
                    sub = sg.compact(ev, sg.setup_mask(ev, sid))
                    for ti in range(6):
                        r = sg.run_sim(sub, ctx, spec, target_mode=ti)
                        writers['option1'].writerow(
                            fmt_row(sym, tf, [sym, tf, SETUP_NAMES[sid], TGT_NAMES[ti]], r))
                handles['option1'].flush()
            if 'option2' in phases:
                for sid in sg.CUSTOM_SETUPS:
                    sub = sg.compact(ev, sg.setup_mask(ev, sid))
                    for ti in range(6):
                        for pi, (pname, pp) in enumerate(PROFILES):
                            for hi in range(3):
                                for mi in range(2):
                                    kw = dict(pp)
                                    kw['target_mode'] = ti
                                    kw['htf_mode'] = hi
                                    if mi == 1:
                                        kw['opp_min'] = 3.0
                                        kw['path_mode'] = 1
                                    for si in range(7):
                                        kw['session_mode'] = si
                                        r = sg.run_sim(sub, ctx, spec, **kw)
                                        key = [sym, tf, SETUP_NAMES[sid], TGT_NAMES[ti],
                                               pname, HTF_NAMES[hi], 'margin3R' if mi else 'none',
                                               SES_NAMES[si]]
                                        writers['option2'].writerow(fmt_row(sym, tf, key, r))
                handles['option2'].flush()
            if 'filters' in phases:
                for sid in range(17):
                    sub = sg.compact(ev, sg.setup_mask(ev, sid))
                    for fname, fkw in FILTER_SETTINGS:
                        for ti in (1, 2):
                            for si in (0, 2):
                                kw = dict(fkw)
                                kw['target_mode'] = ti
                                kw['session_mode'] = si
                                r = sg.run_sim(sub, ctx, spec, **kw)
                                key = [sym, tf, SETUP_NAMES[sid], fname, TGT_NAMES[ti], SES_NAMES[si]]
                                writers['filters'].writerow(fmt_row(sym, tf, key, r))
                handles['filters'].flush()
            if 'weekly' in phases:
                for sid in sg.WEEKLY_SETUPS:
                    sub = sg.compact(ev, sg.setup_mask(ev, sid))
                    cands = []
                    ckeys = []
                    for ti in range(6):
                        for pi, (pname, pp) in enumerate(PROFILES):
                            for hi in range(3):
                                for si in range(7):
                                    kw = dict(pp)
                                    kw['target_mode'] = ti
                                    kw['htf_mode'] = hi
                                    kw['session_mode'] = si
                                    kw['opp_min'] = 3.0
                                    kw['path_mode'] = 1
                                    r = sg.run_sim(sub, ctx, spec, want_trades=1, **kw)
                                    cands.append(r['trades_list'])
                                    ckeys.append((TGT_NAMES[ti], pname, HTF_NAMES[hi], SES_NAMES[si]))
                    wres, choices = run_btb.weekly_refit(cands, weeks, len(cands))
                    writers['weekly'].writerow([
                        sym, tf, SETUP_NAMES[sid], wres['weeks_traded'], wres['trades'],
                        wres['trades_is'], wres['trades_oos'], wres['wins'], wres['losses'],
                        round(wres['win_rate'], 4), round(wres['profit_factor'], 4),
                        round(wres['is_pct'], 4), round(wres['oos_pct'], 4),
                        round(wres['net_pct'], 4), round(wres['max_dd_pct'], 4),
                        wres['pos_months'], round(wres['is_sum_r'], 4),
                        round(wres['oos_sum_r'], 4), round(wres['sum_r'], 4)])
                    for ci in choices:
                        week_choices.append([sym, tf, SETUP_NAMES[sid]] + list(ckeys[ci]))
                handles['weekly'].flush()
            print(f'{sym} {tf}: events {len(ev["bar"])}, build {t_build - t_sym:.1f}s, '
                  f'phase {time.time() - t_build:.1f}s, total {time.time() - t0:.0f}s', flush=True)
            t_sym = time.time()
        del bars1m
    for fh in handles.values():
        fh.close()
    if 'weekly' in phases:
        with open(out_path('weekly_choices.json', tag), 'w') as fh:
            json.dump(week_choices, fh)
    print('done', time.time() - t0, 's', flush=True)


if __name__ == '__main__':
    main()
