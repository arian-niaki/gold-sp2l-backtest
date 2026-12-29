"""Task 3: regenerate the trade lists of the three-classic gate rows that had
no cached trade list, then run the NVIDIA-methods filter test on them.

The three-classic state files cache only base / best_on_is / best_passing.
Of the 37 ROBUST/PROMISING rows of results/three_classic_strategies/
filter_matrix.csv, 10 are those cached rows and 1 (DSHUSD turnaround
rsi14_lt50) was rebuilt from the base list by the published daily-RSI rule in
Phase 2.  The other 26 rows are rebuilt here with the same engine, same data
(2021-01..2025-12), same costs and same IS/OOS split, and then go through the
same IC-feature filter test and bar as the Phase-2 study.
"""
import json
import os
import sys
import time

import numpy as np

THIS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(THIS))
from nvidia_methods_followup import ext  # noqa: E402

R = ext.ROOT / 'results'
OUT = ext.OUT
STATE = ext.STATE
TC_DIR = STATE / 'tc_trades'
log = ext.log
IS_CUT = '2024-07-01'


def _key(row):
    return f"{row['strategy']}_{row['symbol']}_{row['family']}:{row['variant']}"


def missing_rows():
    fm = ext.rd(R / 'three_classic_strategies/filter_matrix.csv')
    gate = [r for r in fm if r['gate_label'] in ('ROBUST', 'PROMISING')]
    sel = ext.rd(R / 'three_classic_strategies/selected.csv')
    have = set()
    for r in sel:
        if r['gate_label'] in ('ROBUST', 'PROMISING'):
            have.add((r['strategy'], r['symbol'], r['family'], r['variant']))
    out = []
    for r in gate:
        k = (r['strategy'], r['symbol'], r['family'], r['variant'])
        if k in have:
            continue
        if (r['strategy'], r['symbol'], r['family'], r['variant']) == \
                ('turnaround', 'DSHUSD', 'rsi_atr_filter', 'rsi14_lt50'):
            continue                     # already tested in Phase 2 (rule rebuild)
        out.append(r)
    return out


def regenerate(force=False):
    """Rebuild trade lists for the 26 rows; one ctx per symbol."""
    from three_classic_strategies import engine as G
    from three_classic_strategies import study as ST
    TC_DIR.mkdir(parents=True, exist_ok=True)
    rows = missing_rows()
    log(f'tc: {len(rows)} gate rows without a cached trade list')
    by_sym = {}
    for r in rows:
        by_sym.setdefault(r['symbol'], []).append(r)
    meta = {}
    for sym, srows in by_sym.items():
        need = [r for r in srows if force or not (TC_DIR / (_key(r) + '.json')).exists()]
        if not need:
            continue
        t0 = time.time()
        ctx = G.build_ctx(sym)
        nd = ctx['C'].nd
        ie = ctx['is_end']
        for r in need:
            strat = r['strategy']
            variants = ST.build_variants(strat)
            v = next(x for x in variants if x['family'] == r['family'] and x['variant'] == r['variant'])
            params = ST.merged_params(strat, v)
            tr = G.build_trades(ctx, strat, params)
            trades = []
            for t in tr:
                trades.append(dict(date=str(t['exit_date'])[:10], entry_ts=int(t['entry_ts']),
                                   exit_ts=int(t['exit_ts']), r=float(t['r']),
                                   pnl=float(t.get('pnl_usd', float(t['r']) * 100.0))))
            trades.sort(key=lambda x: (x['entry_ts'], x['exit_ts']))
            # check against the published row with the study's own simulator
            mis = G.simulate(tr, 0.01, 0, ie)
            moos = G.simulate(tr, 0.01, ie, nd)
            chk = dict(
                is_trades=int(mis['trades']), is_net=float(mis['net_pct']),
                oos_trades=int(moos['trades']), oos_net=float(moos['net_pct']),
                oos_pf=float(moos['profit_factor']), oos_dd=float(moos['max_dd_pct']),
                oos_wd=float(moos['max_daily_loss_pct']),
                rep_is_trades=int(float(r['is_trades'])), rep_is_net=float(r['is_net_pct']),
                rep_oos_trades=int(float(r['oos_trades'])), rep_oos_net=float(r['oos_net_pct']),
                rep_oos_pf=float(r['oos_pf']), rep_oos_dd=float(r['oos_dd']),
                rep_oos_wd=float(r['oos_worst_day']),
            )
            chk['match_trades'] = (chk['is_trades'] == chk['rep_is_trades']
                                   and chk['oos_trades'] == chk['rep_oos_trades'])
            chk['match_net_1e-3'] = (abs(chk['is_net'] - chk['rep_is_net']) < 1e-3
                                     and abs(chk['oos_net'] - chk['rep_oos_net']) < 1e-3)
            ext.write_json(TC_DIR / (_key(r) + '.json'), dict(row=r, trades=trades, check=chk))
            meta[_key(r)] = chk
            log(f"tc {r['strategy']} {sym} {r['family']}:{r['variant']} {r['gate_label']}: "
                f"IS {chk['is_trades']} OOS {chk['oos_trades']} net {chk['oos_net']:.2f} "
                f"match {chk['match_trades']}/{chk['match_net_1e-3']}")
        log(f'tc {sym}: {len(need)} rows rebuilt in {time.time() - t0:.1f}s')
    ext.write_json(STATE / 'tc_regen.json', meta)
    return meta


if __name__ == '__main__':
    regenerate(force='--force' in sys.argv)
