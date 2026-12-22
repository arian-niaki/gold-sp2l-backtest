"""Run the Pro BTB / Micro MAP grid study.

Usage:
  python run_map.py --symbols XAUUSD,DJIUSD --workers 2
  python run_map.py --workers 4

Each symbol writes results/_map_parts/<symbol>.csv.  Modes:
  pro          Pro BTB single timeframe (1m, 5m, 15m, 60m)
  pro_mtf      Pro BTB 5m BE zone + 1m trigger
  micro        Micro MAP single timeframe (1m, 5m, 15m, 60m)
  combined     Micro/SP2L 1m trigger at mapped 5m BE zones (+MTF 15m>5m, staged grid)
"""
import argparse
import csv
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scalp_engine as se
import map_engine as me
import map_sim as ms

OUT_DIR = 'results/_map_parts'
RISK = 0.005

PRO_FS = [
    ('base', {}), ('trend_ema', dict(trend=1)), ('trend_strict', dict(trend=2)),
    ('struct', dict(struct=1)), ('mtr', dict(mtr=1)),
    ('spike1.2', dict(spike=1.2)), ('spike1.8', dict(spike=1.8)),
    ('plan_win', dict(session=1)), ('london', dict(session=4)),
    ('ny_open', dict(session=5)), ('ny_afternoon', dict(session=6)),
    ('skip_asia', dict(session=7)), ('skip_fri', dict(session=8)),
    ('skip_mon', dict(session=9)), ('max2', dict(maxday=2)),
    ('risk_plan', dict(risk=1)), ('struct_mtr', dict(struct=1, mtr=1)),
    ('plan_rules', dict(trend=1, struct=1, mtr=1, session=1, risk=1)),
    ('strict_combo', dict(trend=1, struct=1, mtr=1, spike=1.2, session=1,
                          maxday=2, risk=1)),
]
MICRO_FS = [
    ('base', {}), ('trend_ema', dict(trend=1)), ('trend_strict', dict(trend=2)),
    ('struct', dict(struct=1)), ('mtr', dict(mtr=1)),
    ('spike1.2', dict(spike=1.2)), ('spike2.0', dict(spike=2.0)),
    ('plan2_win', dict(session=2)), ('plan2_half', dict(session=3)),
    ('risk_plan', dict(risk=2, maxday=4)), ('london', dict(session=4)),
    ('ny_open', dict(session=5)), ('ny_afternoon', dict(session=6)),
    ('skip_asia', dict(session=7)), ('skip_fri', dict(session=8)),
    ('skip_mon', dict(session=9)), ('max4', dict(maxday=4)),
    ('struct_mtr', dict(struct=1, mtr=1)),
    ('plan_rules', dict(session=2, risk=2, maxday=4)),
    ('strict_combo', dict(trend=1, struct=1, spike=1.2, session=2, risk=2,
                          maxday=4)),
    ('trend_strict_win', dict(trend=2, session=2)),
]
PRO_ENTRIES = [('any', 0), ('3push', 1), ('sp2l', 2)]
MICRO_ENTRIES = [('micro_any', 3, 0), ('pin', 4, 0), ('be_zone', 3, 1),
                 ('be_pin', 4, 1)]
COMB_ENTRIES = [('any_at_zone', 0, 1), ('pin_at_zone', 4, 1),
                ('sp2l_at_zone', 2, 1), ('nonpin_at_zone', 5, 1)]
TARGETS_PRO = [0, 1, 2, 3]        # 3R, half2R/3R, 2R, half1R/2R
TARGETS_MICRO = [5, 0, 2, 1]      # auto H-level, 3R, 2R, half2R/3R
SESS_ALL = [0, 1, 4, 5, 6, 7, 8, 9]
SESS_MICRO = [0, 2, 3, 4, 5, 6, 7, 8, 9]
SM_SETS = [('sm0', 0, 0), ('sm1', 1, 0), ('sm2', 0, 1), ('sm3', 1, 1)]

COLS = ['symbol', 'plan', 'mode', 'tf', 'filter', 'entry', 'zone_req', 'target',
        'trend', 'struct', 'mtr', 'spike', 'session', 'maxday', 'risk_mode',
        'risk_pct', 'trades', 'trades_is', 'trades_oos', 'wins', 'losses',
        'win_rate', 'profit_factor', 'is_pct', 'oos_pct', 'net_pct', 'max_dd_pct',
        'pos_months', 'neg_months', 'flat_months', 'is_sum_r', 'oos_sum_r', 'sum_r']


def _add(cfgs, label, target, entry, zone_req=0, trend=0, struct=0, mtr=0,
         spike=0.0, session=0, maxday=0, risk=0, risk_pct=RISK):
    key = (target, entry, zone_req, trend, struct, mtr, spike, session, maxday,
           risk, risk_pct)
    if key not in cfgs:
        cfgs[key] = dict(label=label, target=target, entry=entry,
                         zone_req=zone_req, trend=trend, struct=struct, mtr=mtr,
                         spike=spike, session=session, maxday=maxday, risk=risk,
                         risk_pct=risk_pct)


def build_configs(plan, mode, symbol):
    cfgs = {}
    if plan == 'pro':
        targets = TARGETS_PRO + ([4] if symbol == 'XAUUSD' else [])
        # staged one-factor / plan filter grid
        for ename, entry in PRO_ENTRIES:
            for tgt in targets:
                for fname, f in PRO_FS:
                    _add(cfgs, fname, tgt, entry, 1, **f)
        # trend x session x struct/MTR interaction grid
        for ename, entry in PRO_ENTRIES:
            for tgt in TARGETS_PRO:
                for tr in (0, 1, 2):
                    for ss in SESS_ALL:
                        for smn, st, mt in SM_SETS:
                            _add(cfgs, 'ix_t%d_s%d_%s' % (tr, ss, smn), tgt, entry,
                                 1, trend=tr, session=ss, struct=st, mtr=mt)
    elif plan == 'micro':
        for ename, entry, zr in MICRO_ENTRIES:
            for tgt in TARGETS_MICRO:
                for fname, f in MICRO_FS:
                    _add(cfgs, fname, tgt, entry, zr, **f)
        for ename, entry, zr in MICRO_ENTRIES:
            for tgt in TARGETS_MICRO:
                for tr in (0, 1, 2):
                    for ss in SESS_MICRO:
                        for smn, st, mt in SM_SETS:
                            _add(cfgs, 'ix_t%d_s%d_%s' % (tr, ss, smn), tgt, entry,
                                 zr, trend=tr, session=ss, struct=st, mtr=mt)
        # risk size sensitivity 0.25% vs 0.5% on the base filter
        for ename, entry, zr in MICRO_ENTRIES:
            for tgt in TARGETS_MICRO:
                for rp in (0.0025, 0.005):
                    _add(cfgs, 'risk_%g' % rp, tgt, entry, zr, risk_pct=rp)
    elif plan == 'combined':
        stages = mode != 'combined_15_5'
        for ename, entry, zr in COMB_ENTRIES:
            for tgt in TARGETS_MICRO:
                for fname, f in MICRO_FS:
                    _add(cfgs, fname, tgt, entry, zr, **f)
        if stages:
            for ename, entry, zr in COMB_ENTRIES:
                for tgt in TARGETS_MICRO:
                    for tr in (0, 1, 2):
                        for ss in SESS_MICRO:
                            for smn, st, mt in SM_SETS:
                                _add(cfgs, 'ix_t%d_s%d_%s' % (tr, ss, smn), tgt,
                                     entry, zr, trend=tr, session=ss, struct=st,
                                     mtr=mt)
    return cfgs


def _capture(btb, ctx):
    """Convert btb_engine event arrays to raw event dicts for annotation."""
    h, l, atr = ctx['h'], ctx['l'], ctx['atr']
    out = []
    for q in range(len(btb['bar'])):
        b = int(btb['bar'][q])
        d = int(btb['dir'][q])
        a = atr[b]
        e = dict(kind=1, bar=b, dir=d, entry=float(btb['entry'][q]),
                 stop=float(btb['stop'][q]), risk=float(btb['risk'][q]),
                 hlevel=0, pin=0, push3=me._push3(h, l, b, d), in_be=0,
                 zone_sig=1,
                 struct=1 if (d == 1 and h[b] > np.max(h[max(0, b - 20):b])) or
                 (d == -1 and l[b] < np.min(l[max(0, b - 20):b])) else 0,
                 mtr=0, spike=float((h[b] - l[b]) / a) if a > 0 else 1.0,
                 guard=0.0)
        out.append(e)
    return out


def eval_grid(plan, mode, tf, ev, ctx, spec):
    cfgs = build_configs(plan, mode, spec['symbol'])
    rows = []
    n_ev = len(ev['bar'])
    monthly = np.zeros(60)
    dummy = np.zeros(1)
    spread = spec['spread']
    comm = spec['commission_rt']
    lot = spec['lot_size']
    lev = spec['leverage']
    for key, c in cfgs.items():
        if n_ev == 0:
            vals = (0.0,) * 18
        else:
            vals = ms.sim_events(
                ctx['o'], ctx['h'], ctx['l'], ctx['c'], ctx['bars']['ts'],
                ctx['tf_ms'], spread, comm, lot, lev, c['risk_pct'], se.SPLIT_MS,
                ctx['month'], ctx['day'],
                ev['bar'], ev['dir'], ev['entry'], ev['stop'], ev['risk'],
                ev['kind'], ev['hlevel'], ev['pin'], ev['push3'], ev['in_be'],
                ev['zone_sig'], ev['struct'], ev['mtr'], ev['spike'],
                ev['trend_ema'], ev['trend_strict'], n_ev,
                c['entry'], c['zone_req'], c['trend'], c['struct'], c['mtr'],
                c['spike'], c['session'], c['maxday'], c['risk'], c['target'],
                monthly, dummy, dummy, dummy, 0)
        (net_pct, is_pct, oos_pct, n_tr, is_tr, oos_tr, wins, losses, wr, pf,
         mdd, pos_m, neg_m, flat_m, sum_r, is_r, oos_r, final_eq) = vals
        if pf > 1e9:
            pf = 1e9
        rows.append(dict(symbol=spec['symbol'], plan=plan, mode=mode, tf=tf,
                         filter=c['label'], entry=c['entry'], zone_req=c['zone_req'],
                         target=c['target'], trend=c['trend'], struct=c['struct'],
                         mtr=c['mtr'], spike=c['spike'], session=c['session'],
                         maxday=c['maxday'], risk_mode=c['risk'],
                         risk_pct=c['risk_pct'], trades=int(n_tr),
                         trades_is=int(is_tr), trades_oos=int(oos_tr),
                         wins=int(wins), losses=int(losses), win_rate=wr,
                         profit_factor=pf, is_pct=is_pct, oos_pct=oos_pct,
                         net_pct=net_pct, max_dd_pct=mdd, pos_months=int(pos_m),
                         neg_months=int(neg_m), flat_months=int(flat_m),
                         is_sum_r=is_r, oos_sum_r=oos_r, sum_r=sum_r))
    return rows


def run_symbol(args):
    sym, out_dir, force = args
    out_path = os.path.join(out_dir, sym + '.csv')
    if (not force) and os.path.exists(out_path) and os.path.getsize(out_path) > 100:
        return sym, -1, 'cached'
    t0 = time.time()
    spec = se.BY_SYMBOL[sym]
    bars = se.load_1m(spec)
    rows = []
    ctxs, zones, btbs, micros = {}, {}, {}, {}
    for tf in ('1m', '5m', '15m', '60m'):
        t = time.time()
        ctx = me.prep(bars, tf)
        ctxs[tf] = ctx
        z = me.detect_zones(ctx['o'], ctx['h'], ctx['l'], ctx['c'], ctx['atr'],
                            ctx['tf_min'])
        zones[tf] = z
        btb = me.btb_events(ctx)
        btbs[tf] = btb
        ev_pro = me.finalize(me.pro_events(ctx, z, btb=btb), ctx)
        rows += eval_grid('pro', 'pro', tf, ev_pro, ctx, spec)
        raw = me.micro_events(ctx)
        micros[tf] = raw
        ml = [dict(e) for e in raw]
        mz = me.map_zones(z, ctx['bars']['ts'], ctx['tf_ms'], ctx['bars']['ts'],
                          ctx['tf_ms'], ctx['o'], ctx['h'], ctx['l'], ctx['c'],
                          ctx['atr'])
        me.annotate_zones(ml, mz, ctx)
        ev_micro = me.finalize(ml, ctx)
        rows += eval_grid('micro', 'micro', tf, ev_micro, ctx, spec)
        print('%s %s events pro=%d micro=%d %.1fs' % (sym, tf, len(ev_pro['bar']),
              len(ev_micro['bar']), time.time() - t), flush=True)

    # Pro BTB MTF: 5m BE zones + 1m trigger
    c1 = ctxs['1m']
    zmap = me.map_zones(zones['5m'], ctxs['5m']['bars']['ts'], ctxs['5m']['tf_ms'],
                        c1['bars']['ts'], c1['tf_ms'], c1['o'], c1['h'], c1['l'],
                        c1['c'], c1['atr'])
    ev = me.finalize(me.pro_events(c1, zmap, btb=btbs['1m']), c1)
    rows += eval_grid('pro', 'pro_mtf', '5m>1m', ev, c1, spec)
    print('%s pro_mtf events=%d %.1fs' % (sym, len(ev['bar']), time.time() - t0), flush=True)

    # Combined: 5m BE zones + 1m Micro MAP / SP2L trigger
    ml = [dict(e) for e in micros['1m']]
    me.annotate_zones(ml, zmap, c1)
    bt = _capture(btbs['1m'], c1)
    me.annotate_zones(bt, zmap, c1)
    ev_m = me.finalize(ml, c1)
    ev_b = me.finalize(bt, c1)
    ev_c = me.merge_events(ev_m, ev_b)
    rows += eval_grid('combined', 'combined', '5m>1m', ev_c, c1, spec)
    print('%s combined 5m>1m events=%d %.1fs' % (sym, len(ev_c['bar']), time.time() - t0), flush=True)

    # Combined secondary MTF: 15m BE zones + 5m trigger (staged grid only)
    c5 = ctxs['5m']
    zmap2 = me.map_zones(zones['15m'], ctxs['15m']['bars']['ts'], ctxs['15m']['tf_ms'],
                         c5['bars']['ts'], c5['tf_ms'], c5['o'], c5['h'], c5['l'],
                         c5['c'], c5['atr'])
    ml2 = [dict(e) for e in micros['5m']]
    me.annotate_zones(ml2, zmap2, c5)
    bt2 = _capture(btbs['5m'], c5)
    me.annotate_zones(bt2, zmap2, c5)
    ev_c2 = me.merge_events(me.finalize(ml2, c5), me.finalize(bt2, c5))
    rows += eval_grid('combined', 'combined_15_5', '15m>5m', ev_c2, c5, spec)

    os.makedirs(out_dir, exist_ok=True)
    tmp = out_path + '.tmp'
    with open(tmp, 'w', newline='') as fh:
        wr = csv.DictWriter(fh, fieldnames=COLS)
        wr.writeheader()
        wr.writerows(rows)
    os.replace(tmp, out_path)
    return sym, len(rows), 'ok %.1fs' % (time.time() - t0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--symbols', default=','.join(s['symbol'] for s in se.SYMBOLS))
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--out', default=OUT_DIR)
    ap.add_argument('--force', action='store_true')
    args = ap.parse_args()
    syms = [s.strip() for s in args.symbols.split(',') if s.strip()]
    os.makedirs(args.out, exist_ok=True)
    jobs = [(s, args.out, args.force) for s in syms]
    if args.workers <= 1 or len(syms) == 1:
        for j in jobs:
            print(run_symbol(j), flush=True)
    else:
        with Pool(min(args.workers, len(syms))) as pool:
            for res in pool.imap_unordered(run_symbol, jobs):
                print(res, flush=True)


if __name__ == '__main__':
    main()
