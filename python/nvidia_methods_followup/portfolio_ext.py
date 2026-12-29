"""Equal-weight portfolio comparison including the 26 newly rebuilt
three-classic cells: EW_102 (Phase-2 set), EW_128 (102 + 26 new) and
EW_new26 alone, at 0.05% and 1% risk, IS / OOS / full.

Same construction as Phase 2 (portfolio_stage.py): each cell's stored trade
list at 1% risk (pct = r), daily P&L summed per cell, equal weights that sum
to 1 (capital split), then scaled by 0.05 for the 0.05%-risk series.
"""
import csv
import json
import os
import sys

import numpy as np

THIS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(THIS))
from nvidia_methods_followup import ext  # noqa: E402

S = ext.STATE
IS_CUT = '2024-07-01'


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


def _metrics(dates, daily_pct):
    mo = {}
    for d, x in zip(dates, daily_pct):
        m = d[:7]
        mo[m] = mo.get(m, 1.0) * (1.0 + x / 100.0)
    mv = [(v - 1.0) * 100.0 for m, v in sorted(mo.items())]
    gp = sum(x for x in daily_pct if x > 0)
    gl = -sum(x for x in daily_pct if x < 0)
    wd = min(daily_pct) if daily_pct else 0.0
    dd = _dd(daily_pct)
    return dict(days=len(daily_pct), net_pct=_comp(daily_pct), max_dd_pct=dd,
                worst_day_pct=wd, worst_month_pct=(min(mv) if mv else 0.0),
                best_month_pct=(max(mv) if mv else 0.0),
                losing_months=sum(1 for x in mv if x < 0), months=len(mv),
                pf=(gp / gl if gl > 0 else 0.0),
                prop_pass=bool(wd > -5.0 and dd < 12.0))


def run():
    ext.ensure_dirs()
    inv = json.loads((ext.ROOT / 'results/nvidia_methods/_state/inventory.json').read_text())
    used = [c for c in inv if c.get('used', True)]
    ids102 = [c['cell_id'] for c in used]
    trades102 = json.loads((ext.ROOT / 'results/nvidia_methods/_state/cell_trades.json').read_text())
    new_tr = {}
    for p in sorted((S / 'tc_trades').glob('*.json')):
        d = json.loads(p.read_text())
        row = d['row']
        cid = 'TC_' + p.stem
        new_tr[cid] = [dict(date=t['date'], pct=float(t['r'])) for t in d['trades']]
    ids_new = sorted(new_tr)

    def matrix(ids, by):
        alld = sorted(set(t['date'] for cid in ids for t in by[cid]))
        didx = {d: i for i, d in enumerate(alld)}
        R = np.zeros((len(alld), len(ids)))
        for j, cid in enumerate(ids):
            for t in by[cid]:
                R[didx[t['date']], j] += t['pct']
        return alld, R

    all_by = dict(trades102)
    all_by.update(new_tr)
    rows = []
    for name, ids in (('EW_all_102', ids102), ('EW_all_128', ids102 + ids_new),
                      ('EW_new26_only', ids_new)):
        alld, R = matrix(ids, all_by)
        dates = np.array(alld)
        is_oos = dates >= IS_CUT
        w = np.full(len(ids), 1.0 / len(ids))
        port = R @ w
        for risk_label, scale in (('0.05%', 0.05), ('1%', 1.0)):
            d1 = port * scale
            for win, mask in (('IS', ~is_oos), ('OOS', is_oos), ('full', np.ones(len(dates), bool))):
                m = _metrics(list(dates[mask]), list(d1[mask]))
                rows.append(dict(portfolio=name, n_cells=len(ids), risk=risk_label, window=win,
                                 **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items()}))
    with open(ext.OUT / 'portfolio_ew_followup.csv', 'w', newline='', encoding='utf-8') as fh:
        cols = list(rows[0].keys())
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow(r)
    ext.write_json(S / 'portfolio_followup_done.json', dict(rows=len(rows), new_cells=len(ids_new)))
    for r in rows:
        if r['window'] == 'OOS':
            ext.log(f"{r['portfolio']} {r['risk']} OOS: net {r['net_pct']}% dd {r['max_dd_pct']}% "
                    f"wd {r['worst_day_pct']}% wm {r['worst_month_pct']}% lm {r['losing_months']}/{r['months']} "
                    f"pf {r['pf']:.3f} prop {r['prop_pass']}")


if __name__ == '__main__':
    run()
