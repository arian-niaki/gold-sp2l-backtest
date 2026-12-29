"""Regenerate the trade streams of the 4 filter cells on the extended
2021-01..2026-12 data with the same engines and the same fixed configs.

Every cell is rebuilt from its published config (no re-selection), the
historical part (entry_ts < 2026-01-01) is compared trade-by-trade with the
stored Phase-2 trade list, and the full extended list is saved to
``_state/ext_trades_{cell_id}.json``.  State is saved per cell so a stop
resumes without recomputation.
"""
import json
import os
import sys
import time

import numpy as np

THIS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(THIS))
if __name__ == '__main__':
    from nvidia_methods_followup import ext
else:
    from . import ext

log = ext.log
S = ext.STATE


def _out(cell_id):
    return S / f'ext_trades_{cell_id}.json'


def _save(cell_id, d):
    ext.write_json(_out(cell_id), d)
    log(f'{cell_id}: saved {len(d["trades"])} trades')


def _verify(cell_id, trades, old):
    new = [t for t in trades if int(t['entry_ts']) < ext.OLD_END_MS]
    ok = (len(new) == len(old) and all(
        int(o['entry_ts']) == int(n['entry_ts']) and int(o['exit_ts']) == int(n['exit_ts'])
        and abs(float(o['r']) - float(n['r'])) < 1e-6 for o, n in zip(old, new)))
    mism = None
    if not ok:
        mism = dict(new=len(new), old=len(old))
        for i, (o, n) in enumerate(zip(old, new)):
            if int(o['entry_ts']) != int(n['entry_ts']) or abs(float(o['r']) - float(n['r'])) > 1e-6:
                mism.update(first_diff=i, old_t=o, new_t=n)
                break
    return dict(match=bool(ok), n_hist=len(new), n_old=len(old),
                n_new=len(trades) - len(new), mismatch=mism)


def _norm(trades, daily_dates):
    """Trade dicts in the repo state format (date, entry_ts, exit_ts, r, pnl)."""
    out = []
    for t in trades:
        d = t.get('date') or daily_dates[int(t['day_idx'])]
        out.append(dict(date=str(d)[:10], entry_ts=int(t['entry_ts']), exit_ts=int(t['exit_ts']),
                        r=float(t['r']), pnl=float(t.get('pnl', float(t['r']) * 100.0)),
                        equity_after=(float(t['equity_after']) if t.get('equity_after') is not None else None)))
    out.sort(key=lambda x: (x['entry_ts'], x['exit_ts']))
    return out


# ---------------------------------------------------------------------------
# multiagent streams cache for NDXUSD 1m (2021-2026)
# ---------------------------------------------------------------------------
MA_CACHE = S / 'ma_cache'


def ma_cache_path(symbol='NDXUSD', tf='1m'):
    return MA_CACHE / f'{symbol}_{tf}.json'


def build_ma_cache(symbol='NDXUSD', tf='1m'):
    p = ma_cache_path(symbol, tf)
    if p.exists():
        return json.loads(p.read_text(encoding='utf-8'))
    from multiagent import run_multiagent as RM
    from multiagent import modules as MM
    import orb_11sym_engine as ORB
    MA_CACHE.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    prep = ORB.prepare_symbol(ORB.BY_SYMBOL[symbol])
    raw1m = prep['raw']
    tf_min = ORB.TF_MIN[tf]
    htf_cache = {}
    streams = {}
    streams['orb'] = MM.orb_streams(prep, tf_min)
    log(f'{symbol} {tf}: orb streams {time.time() - t0:.0f}s')
    streams['or_momentum'] = MM.orm_streams(prep, tf_min)
    log(f'{symbol} {tf}: or_momentum streams {time.time() - t0:.0f}s')
    streams['trend_pullback'] = MM.tp_streams(prep, tf_min)
    log(f'{symbol} {tf}: trend_pullback streams {time.time() - t0:.0f}s')
    streams['fib_pullback'] = MM.fib_streams(prep, tf_min)
    log(f'{symbol} {tf}: fib streams {time.time() - t0:.0f}s')
    streams['mean_reversion'] = MM.meanrev_streams(prep, tf_min)
    log(f'{symbol} {tf}: meanrev streams {time.time() - t0:.0f}s')
    streams['btb_sp2l'] = MM.btb_streams(prep, tf, tf_min, raw1m)
    log(f'{symbol} {tf}: btb streams {time.time() - t0:.0f}s')
    streams['snd'] = MM.snd_streams(prep, tf, raw1m, htf_cache)
    log(f'{symbol} {tf}: snd streams {time.time() - t0:.0f}s')
    tmp = str(p) + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(streams, fh)
    os.replace(tmp, p)
    return streams


def _all_streams(raw_streams, daily, modules):
    from multiagent import router as R
    out = {}
    for module in modules:
        for preset, trs in raw_streams.get(module, {}).items():
            out[f'{module}|{preset}'] = R.make_stream(trs, module, daily)
    return out


def build_maref():
    cid = 'MAref_NDXUSD_1m'
    if _out(cid).exists():
        return json.loads(_out(cid).read_text())
    from multiagent import router as R
    from multiagent import modules as MM
    import orb_11sym_engine as ORB
    t0 = time.time()
    prep = ORB.prepare_symbol(ORB.BY_SYMBOL['NDXUSD'])
    daily = R.build_daily(prep['raw'])
    nd = int(daily['n'])
    is_end = int(np.searchsorted(np.array(daily['date']), ORB.SPLIT_DATE))
    raw = build_ma_cache('NDXUSD', '1m')
    streams = _all_streams(raw, daily, MM.MODULES)
    hp = dict(vote_min=0.2, factor_weight=0.0, recent_look=20, min_regime_trades=3)
    route = ['or_momentum|orm_base', 'trend_pullback|tp_wide', 'orb|orb_tight', 'orb|orb_wide']
    factor = R.fit_factor(daily, is_end)
    elig = {k: R.compute_elig(st, daily, factor, hp) for k, st in streams.items()}
    m, trades = R.simulate_route(route, streams, elig, daily, 0, nd, nd, collect=True)
    trades = _norm(trades, daily['date'])
    old = ext.rd(ext.ROOT / 'results/multiagent/trades/NDXUSD_1m_full.csv')
    v = _verify(cid, trades, old)
    v['total'] = len(trades)
    d = dict(cell_id=cid, config='vote_min=0.2;factor_weight=0.0;recent_look=20;'
             'min_regime_trades=3;route=' + '|'.join(f'{R.REGIME_NAMES[i]}:{route[i]}' for i in range(4)),
             verify=v, trades=trades)
    _save(cid, d)
    log(f'{cid}: {len(trades)} trades, hist match {v["match"]}, 2026 {v["n_new"]}, {time.time() - t0:.0f}s')
    return d


def build_at_breakout():
    cid = 'AT-BREAKOUT_NDXUSD_1m'
    if _out(cid).exists():
        return json.loads(_out(cid).read_text())
    from multiagent import router as R
    from multiagent import modes as M
    from agent_teams import engine as AE
    from agent_teams import run_teams as RT
    import orb_11sym_engine as ORB
    t0 = time.time()
    prep = ORB.prepare_symbol(ORB.BY_SYMBOL['NDXUSD'])
    tc = AE.TeamCell(prep, ORB.TF_MIN['1m'], '1m', 'NDXUSD')
    daily = tc.daily
    nd = tc.nd
    raw = build_ma_cache('NDXUSD', '1m')
    team = 'BREAKOUT'
    streams, mods = {}, {}
    for module, presets in AE.TEAM_SPECS[team]['shared']:
        for preset in presets:
            trs = RT.clip_trades(raw.get(module, {}).get(preset, []))
            k = f'{module}|{preset}'
            streams[k] = R.make_stream(trs, module, daily)
            mods[k] = dict(stream=streams[k])
    route = ['or_momentum|orm_slow', 'orb|orb_base', 'orb|orb_base', 'orb|orb_wide']
    th = 0.0
    factor = R.fit_factor(daily, tc.is_end)
    comps = {lab: RT.components(mod['stream'], daily, factor, team, lab, RT.HP0)
             for lab, mod in mods.items()}
    elig = {lab: comps[lab]['risk_ok'] & (comps[lab]['total'] >= th) for lab in mods}
    m, trades_is = M.simulate_strict(route, streams, elig, comps, daily, 0, tc.is_end, tc.is_end, collect=True)
    m, trades_oos = M.simulate_strict(route, streams, elig, comps, daily, tc.is_end, nd, nd - tc.is_end, collect=True)
    trades = _norm(trades_is + trades_oos, daily['date'])
    old = json.loads((ext.ROOT / 'results/agent_teams/_state/BREAKOUT_NDXUSD_1m.json').read_text())['trades']
    old_n = [dict(date=str(t['date'])[:10], entry_ts=int(t['entry_ts']), exit_ts=int(t['exit_ts']),
                  r=float(t['r'])) for t in old]
    old_n.sort(key=lambda x: (x['entry_ts'], x['exit_ts']))
    v = _verify(cid, trades, old_n)
    v['total'] = len(trades)
    d = dict(cell_id=cid, config='best_cfg=or_momentum|orm_slow; threshold=0.0; route=' +
             '|'.join(f'{R.REGIME_NAMES[i]}:{route[i]}' for i in range(4)),
             verify=v, trades=trades)
    _save(cid, d)
    log(f'{cid}: {len(trades)} trades, hist match {v["match"]}, 2026 {v["n_new"]}, {time.time() - t0:.0f}s')
    return d


def build_clm():
    cid = 'CLM_DAXEUR_15m'
    if _out(cid).exists():
        return json.loads(_out(cid).read_text())
    from multiagent import router as R
    from sweep_bos_fvg_fib import engine as BE
    from clm_hidden_divergence import engine as CE
    import orb_11sym_engine as ORB
    t0 = time.time()
    prep = ORB.prepare_symbol(ORB.BY_SYMBOL['DAXEUR'])
    daily_raw = R.build_daily(prep['raw'])
    shared = CE.build_shared(prep)
    base = BE.make_cell(prep, 15, 'DAXEUR', daily_raw)
    cell_d = CE.prepare_features(prep, base, shared)
    cell = CE.CLMCell(cell_d)
    cfg = (1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 1)
    assert CE.cfg_text(cfg) == ('bias=ema50;liq=prev_15m_hl;rsi=14;div_win=16;conf=inside_bar;'
                                'conf_tf=15m;expiry=12;stop=sweep_low;buf_atr=0.05;tp=RR3;dir=long_only')
    res = cell.run(cfg)
    st = CE.make_stream(res, cell.daily)
    m, trades = CE.trades_period(st, cell.daily, 0, cell.nd, cell.nd, collect=True)
    trades = _norm(trades, cell.daily['date'])
    old = json.loads((ext.ROOT / 'results/clm_hidden_divergence/_state/CLM_DAXEUR_15m.json').read_text())['trades']
    v = _verify(cid, trades, old)
    v['total'] = len(trades)
    d = dict(cell_id=cid, config=CE.cfg_text(cfg), verify=v, trades=trades)
    _save(cid, d)
    log(f'{cid}: {len(trades)} trades, hist match {v["match"]}, 2026 {v["n_new"]}, {time.time() - t0:.0f}s')
    return d


def build_tp():
    cid = 'TP_LTCUSD_15m_et'
    if _out(cid).exists():
        return json.loads(_out(cid).read_text())
    import orb_11sym_engine as ORB
    import trend_pullback_engine as T
    t0 = time.time()
    prep = ORB.prepare_symbol(ORB.BY_SYMBOL['LTCUSD'])
    bars = T.build_cell(prep, 15, 'et')
    cfg = np.array([30, 1, 0.0, 0.5, 0, 2.0, 1, 1, 0.25, 0, 0, 0.25, 1.5, 0.25, 200.0,
                    1.5, 150, 0, 1, 0, 1], dtype=float)
    lit = T.cfg_literal(cfg)
    assert lit == ('30m/1/0.0/0.5/9/2.0/VWAP/gate1/cont0.25/swing4/0.25/1.5/0.25/200.0/'
                   '1.5/150/10/vwap/BOTH/risk_1pct'), lit
    nd = len(bars['dates'])
    m, trades = T.simulate_one(bars, cfg, 0, nd, nd)
    trades = _norm(trades, bars['dates'])
    old = ext.rd(ext.ROOT / 'results/trend_pullback/trades/LTCUSD_15m_et_full.csv')
    v = _verify(cid, trades, old)
    v['total'] = len(trades)
    d = dict(cell_id=cid, config=lit, verify=v, trades=trades)
    _save(cid, d)
    log(f'{cid}: {len(trades)} trades, hist match {v["match"]}, 2026 {v["n_new"]}, {time.time() - t0:.0f}s')
    return d


def run_all(which=None):
    ext.ensure_dirs()
    ext.build_ext_csvs(['NDXUSD', 'DAXEUR', 'LTCUSD'])
    ext.activate_ext_data()
    order = [('MAref_NDXUSD_1m', build_maref), ('AT-BREAKOUT_NDXUSD_1m', build_at_breakout),
             ('CLM_DAXEUR_15m', build_clm), ('TP_LTCUSD_15m_et', build_tp)]
    for cid, fn in order:
        if which and cid not in which:
            continue
        try:
            fn()
        except Exception as e:
            import traceback
            log(f'{cid}: ERROR {e}\n{traceback.format_exc()}')
            raise


if __name__ == '__main__':
    run_all(sys.argv[1:] or None)
