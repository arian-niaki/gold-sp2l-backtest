"""Shared pieces for the NVIDIA-methods adaptation.

- inventory: every ROBUST / PROMISING cell from all repo studies, deduped.
- trade loader: one common trade record per cell, rebuilt from each study's
  stored trade list (CSV or state JSON). Costs, entries and exits are already
  inside those stored trades; nothing is re-simulated.
- metric helpers: net %, PF, max DD, worst day, worst month, losing months,
  prop checks, fold positives, MC P12 (bootstrap).
"""
import bisect
import csv
import json
import math
import os

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
R = os.path.join(ROOT, 'results')
OUT = os.path.join(R, 'nvidia_methods')
STATE = os.path.join(OUT, '_state')
IS_CUT = '2024-07-01'          # IS < IS_CUT <= OOS
IS_START = '2021-01-01'
OOS_END = '2025-12-31'
SYMBOLS = ['NDXUSD', 'DJIUSD', 'SPXUSD', 'DAXEUR', 'EURUSD', 'XAUUSD',
           'XAGUSD', 'BRNUSD', 'ETHUSD', 'LTCUSD', 'DSHUSD']
RISK_1PCT = 0.01
RISK_005 = 0.0005
FOLDS = [
    ('2021-12-31', '2022-01-01', '2022-06-30'),
    ('2022-06-30', '2022-07-01', '2022-12-31'),
    ('2022-12-31', '2023-01-01', '2023-06-30'),
    ('2023-06-30', '2023-07-01', '2023-12-31'),
]


def rd(path):
    with open(path, encoding='utf-8-sig', newline='') as fh:
        return list(csv.DictReader(fh))


def fl(v, d=None):
    try:
        if v is None or v == '':
            return d
        return float(v)
    except Exception:
        return d


def ensure_dirs():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(STATE, exist_ok=True)


# ---------------------------------------------------------------------------
# Inventory
# ---------------------------------------------------------------------------
def _master_cells():
    rows = rd(os.path.join(R, 'master_prop_ready_strategies.csv'))
    out = []
    for x in rows:
        if x['rank_group'] not in ('ROBUST', 'PROMISING'):
            continue
        det = x['source_detail']
        strategy = x['strategy']
        sym, tf = x['symbol'], x['timeframe']
        clock = ''
        if strategy == 'Trend-Pullback':
            clock = det.rsplit(' ', 1)[-1]            # et / own
            code = 'TP'
            trades = f'trend_pullback/trades/{sym}_{tf}_{clock}_full.csv'
            kind = 'csv'
            variant = clock
        elif strategy.startswith('ORB 11-symbol'):
            code = 'ORB'
            trades = f'orb_11sym/trades/{sym}_{tf}_best_full_trades.csv'
            kind = 'csv'
            variant = ''
        elif strategy == 'OR Momentum':
            code = 'ORM'
            trades = f'or_momentum/trades/{sym}_{tf}_best_full_trades.csv'
            kind = 'csv'
            variant = ''
        elif strategy == 'Multi-Agent capped +/-8R':
            code = 'MAcap'
            trades = f'multiagent_modes/capped/trades/{sym}_{tf}_full.csv'
            kind = 'csv'
            variant = ''
        elif strategy == 'Multi-Agent reference':
            code = 'MAref'
            trades = f'multiagent/trades/{sym}_{tf}_full.csv'
            kind = 'csv'
            variant = ''
        elif strategy == 'Primitive Discovery':
            code = 'DISC'
            trades = f'multiagent_modes/trades_discovery/{sym}_{tf}_full.csv'
            kind = 'csv'
            variant = ''
        elif strategy.startswith('Agent Teams'):
            code = 'AT-' + det.split(' ')[0]
            trades = f'agent_teams/_state/{det.split(" ")[0]}_{sym}_{tf}.json'
            kind = 'state'
            variant = ''
        else:
            raise ValueError('unknown master strategy ' + strategy)
        cid = f'{code}_{sym}_{tf}' + (f'_{variant}' if variant else '')
        out.append(dict(
            cell_id=cid, study='master list', gate=x['rank_group'],
            strategy=strategy, symbol=sym, tf=tf,
            config=x['config_exact'], trade_source=trades, trade_kind=kind,
            trade_key='trades',
            rep_is_net=fl(x['is_net_pct']), rep_is_trades=fl(x['is_trades']),
            rep_oos_net=fl(x['oos_net_pct']), rep_oos_trades=fl(x['oos_trades']),
            rep_oos_pf=fl(x['oos_pf']),
            origin='results/master_prop_ready_strategies.csv',
            detail=det,
        ))
        c = out[-1]
        if c['cell_id'] == 'ORM_DAXEUR_5m':
            c['pct_mode'] = 'pnl_per_10000'
        if c['cell_id'].startswith('DISC_'):
            c['used'] = False
            c['note'] = ('stored trade list is stale (ends 2025-02-20, 73 OOS trades) '
                         'and does not match the study row (123 OOS trades); excluded from tests')
    return out


def _clm_cells():
    rows = rd(os.path.join(R, 'clm_hidden_divergence', 'clm_top_cells.csv'))
    out = []
    for x in rows:
        if x['verdict'] not in ('ROBUST', 'PROMISING'):
            continue
        sym, tf = x['symbol'], x['entry_tf']
        out.append(dict(
            cell_id=f'CLM_{sym}_{tf}', study='CLM hidden divergence', gate=x['verdict'],
            strategy='CLM hidden divergence (clm_hidden_divergence)', symbol=sym, tf=tf,
            config=x['best_cfg'],
            trade_source=f'clm_hidden_divergence/_state/CLM_{sym}_{tf}.json',
            trade_kind='state', trade_key='trades',
            rep_is_net=fl(x['is_net_pct']), rep_is_trades=fl(x['is_trades']),
            rep_oos_net=fl(x['oos_net_pct']), rep_oos_trades=fl(x['oos_trades']),
            rep_oos_pf=fl(x['oos_profit_factor']),
            origin='results/clm_hidden_divergence/clm_top_cells.csv',
            detail=f"bias={x['bias']};liq={x['liq']};conf={x['conf']};tp={x['tp']}",
        ))
    return out


def _six_cells():
    rows = rd(os.path.join(R, 'six_indicator_strategies', 'six_cells.csv'))
    out = []
    for x in rows:
        if x['verdict'] not in ('ROBUST', 'PROMISING'):
            continue
        sym, tf = x['symbol'], x['entry_tf']
        out.append(dict(
            cell_id=f'SIX_{sym}_{tf}', study='six-indicator NY-box', gate=x['verdict'],
            strategy='Six-indicator NY-box (six_indicator_strategies)', symbol=sym, tf=tf,
            config=x['best_cfg'],
            trade_source=f'six_indicator_strategies/_state/nybox_{sym}_{tf}.json',
            trade_kind='state', trade_key='trades',
            rep_is_net=fl(x['is_net_pct']), rep_is_trades=fl(x['is_trades']),
            rep_oos_net=fl(x['oos_net_pct']), rep_oos_trades=fl(x['oos_trades']),
            rep_oos_pf=fl(x['oos_profit_factor']),
            origin='results/six_indicator_strategies/six_cells.csv',
            detail=x['best_cfg'],
        ))
    return out


def _nybox_filter_cells():
    """Filtered versions of the 10 gated NY-box cells that passed OOS."""
    rows = rd(os.path.join(R, 'nybox_filters', 'nybox_filters_selected.csv'))
    out = []
    for x in rows:
        if x['role'] != 'best_passing':
            continue
        cell = x['cell']
        sym, tf = x['symbol'], x['entry_tf']
        out.append(dict(
            cell_id=f'NYF_{cell}', study='nybox_filters (passed OOS)', gate=x['base_gate'],
            strategy=f"NY-box filtered ({x['family']}:{x['variant']})",
            symbol=sym, tf=tf,
            config=f"{x['params']}",
            trade_source=f'nybox_filters/_state/cell_{cell}.json',
            trade_kind='state', trade_key='trade_cache.best_passing',
            rep_is_net=fl(x['is_net_pct']), rep_is_trades=fl(x['is_trades']),
            rep_oos_net=fl(x['oos_net_pct']), rep_oos_trades=fl(x['oos_trades']),
            rep_oos_pf=fl(x['oos_pf']),
            origin='results/nybox_filters/nybox_filters_selected.csv (role=best_passing)',
            detail=x['rule'],
        ))
    return out


def _three_classic_cells():
    """Gate-passing rows of the three-classic study (selected.csv) plus the
    DSHUSD Turnaround rsi14_lt50 filter that passed the full bar."""
    rows = rd(os.path.join(R, 'three_classic_strategies', 'selected.csv'))
    out = []
    role_key = {'base': 'trade_cache.base', 'best_on_is': 'trade_cache.best_on_is',
                'best_passing': 'trade_cache.best_passing'}
    for x in rows:
        if x['gate_label'] not in ('ROBUST', 'PROMISING'):
            continue
        st, sym = x['strategy'], x['symbol']
        fam, var, role = x['family'], x['variant'], x['role']
        cid = f'TC_{st}_{sym}_{fam}:{var}'
        out.append(dict(
            cell_id=cid, study='three_classic_strategies', gate=x['gate_label'],
            strategy=f'Three-classic {st} ({fam}:{var})', symbol=sym, tf='daily' if st in ('ibs', 'turnaround') else '5m',
            config=x['params'],
            trade_source=f'three_classic_strategies/_state/state_{st}_{sym}.json',
            trade_kind='state_r', trade_key=role_key[role],
            rep_is_net=fl(x['is_net_pct']), rep_is_trades=fl(x['is_trades']),
            rep_oos_net=fl(x['oos_net_pct']), rep_oos_trades=fl(x['oos_trades']),
            rep_oos_pf=fl(x['oos_pf']),
            origin='results/three_classic_strategies/selected.csv',
            detail=x['rule'],
        ))
    # rsi14_lt50 DSHUSD Turnaround: recomputed from the base trade list by the
    # published rule (daily RSI14 of the previous UTC day < 50).
    out.append(dict(
        cell_id='TC_turnaround_DSHUSD_rsi_atr_filter:rsi14_lt50',
        study='three_classic_strategies', gate='ROBUST',
        strategy='Three-classic turnaround (rsi_atr_filter:rsi14_lt50)',
        symbol='DSHUSD', tf='daily', config='daily_RSI14_prev<50',
        trade_source='three_classic_strategies/_state/state_turnaround_DSHUSD.json',
        trade_kind='state_r_rsifilter', trade_key='trade_cache.base',
        rep_is_net=3.88237, rep_is_trades=211, rep_oos_net=5.94306,
        rep_oos_trades=43, rep_oos_pf=1.737584,
        origin='results/REPORT_THREE_CLASSIC_STRATEGIES_11SYMBOLS.md (full-bar pass, ROBUST)',
        detail='daily_RSI14_prev<50 (daily RSI14 of the previous day below 50)',
    ))
    return out


def build_inventory():
    cells = (_master_cells() + _clm_cells() + _six_cells() + _nybox_filter_cells()
             + _three_classic_cells())
    seen = {}
    for c in cells:
        if c['cell_id'] in seen:
            raise ValueError('duplicate cell id ' + c['cell_id'])
        seen[c['cell_id']] = c
    return cells


# ---------------------------------------------------------------------------
# Trade loading
# ---------------------------------------------------------------------------
def _pct_from_pnl(pnl, eq_after):
    if eq_after is None or pnl is None:
        return None
    prev = eq_after - pnl
    if prev <= 0:
        return None
    return pnl / prev * 100.0


def _load_csv_trades(path):
    tr = []
    for r in rd(path):
        pnl = fl(r.get('pnl'))
        eq = fl(r.get('equity_after'))
        rv = fl(r.get('r'))
        pct = _pct_from_pnl(pnl, eq)
        if pct is None:
            if rv is None:
                continue
            pct = rv * 1.0                      # 1% risk, % of equity
        ets = fl(r.get('entry_ts'))
        if ets is None:
            ets = fl(r.get('entry_time_utc'))
        xts = fl(r.get('exit_ts'))
        if xts is None:
            xts = fl(r.get('exit_time_utc'))
        if ets is not None and ets < 1e11:      # seconds -> ms
            ets *= 1000.0
        if xts is not None and xts < 1e11:
            xts *= 1000.0
        tr.append(dict(date=str(r.get('date'))[:10], entry_ts=ets, exit_ts=xts,
                       r=rv if rv is not None else pct, pct=float(pct)))
    tr.sort(key=lambda t: (t['date'], t['exit_ts'] or 0))
    return tr


def _load_csv_fixed10(path):
    """Fixed 10-contract cell: pnl is expressed in % of the 10k account
    (pnl / 100)."""
    tr = []
    for r in rd(path):
        pnl = fl(r.get('pnl'))
        if pnl is None:
            continue
        ets = fl(r.get('entry_ts'))
        if ets is None:
            ets = fl(r.get('entry_time_utc'))
        xts = fl(r.get('exit_ts'))
        if xts is None:
            xts = fl(r.get('exit_time_utc'))
        if ets is not None and ets < 1e11:
            ets *= 1000.0
        if xts is not None and xts < 1e11:
            xts *= 1000.0
        tr.append(dict(date=str(r.get('date'))[:10], entry_ts=ets, exit_ts=xts,
                       r=pnl / 100.0, pct=pnl / 100.0))
    tr.sort(key=lambda t: (t['date'], t['exit_ts'] or 0))
    return tr


def _load_state_trades(path, key):
    d = json.load(open(path))
    cur = d
    for k in key.split('.'):
        cur = cur.get(k) if isinstance(cur, dict) else None
        if cur is None:
            return []
    tr = []
    for t in cur:
        pnl = fl(t.get('pnl'))
        eq = fl(t.get('equity_after'))
        rv = fl(t.get('r'))
        pct = _pct_from_pnl(pnl, eq) if pnl is not None else None
        if pct is None:
            if rv is None:
                continue
            pct = rv * 1.0
        ets = fl(t.get('entry_ts'))
        xts = fl(t.get('exit_ts'))
        if ets is not None and ets < 1e11:
            ets *= 1000.0
        if xts is not None and xts < 1e11:
            xts *= 1000.0
        date = t.get('date') or t.get('exit_date')
        if date is None and xts is not None:
            date = _ms_to_date(xts)
        tr.append(dict(date=str(date)[:10], entry_ts=ets, exit_ts=xts,
                       r=rv if rv is not None else pct, pct=float(pct)))
    tr.sort(key=lambda t: (t['date'], t['exit_ts'] or 0))
    return tr


def _ms_to_date(ms):
    import datetime as dt
    return dt.datetime.fromtimestamp(ms / 1000.0, dt.timezone.utc).date().isoformat()


# daily RSI14 cache per symbol (UTC daily closes from the 1m bid data)
_DAILY_CACHE = {}


def daily_rsi_prev(symbol):
    """Map date -> daily RSI(14) of the previous UTC day (Wilder)."""
    if symbol in _DAILY_CACHE:
        return _DAILY_CACHE[symbol]
    from . import data_io
    bars = data_io.load_symbol(symbol)
    ts = bars['ts']
    close = bars['close']
    dates = np.array([_ms_to_date(int(x)) for x in ts])
    # last close per date
    uniq, idx = np.unique(dates, return_index=True)
    # last occurrence index
    last_idx = np.r_[idx[1:] - 1, len(dates) - 1]
    dclose = close[last_idx]
    rsi = np.full(len(dclose), np.nan)
    n = 14
    if len(dclose) > n:
        delta = np.diff(dclose)
        up = np.where(delta > 0, delta, 0.0)
        dn = np.where(delta < 0, -delta, 0.0)
        au = up[:n].mean()
        ad = dn[:n].mean()
        rsi[n] = 100.0 if ad == 0 else 100.0 - 100.0 / (1.0 + au / ad)
        for i in range(n + 1, len(dclose)):
            au = (au * (n - 1) + up[i - 1]) / n
            ad = (ad * (n - 1) + dn[i - 1]) / n
            rsi[i] = 100.0 if ad == 0 else 100.0 - 100.0 / (1.0 + au / ad)
    prev_map = {str(uniq[i]): (float(rsi[i - 1]) if i > 0 and not math.isnan(rsi[i - 1]) else None)
                for i in range(len(uniq))}
    _DAILY_CACHE[symbol] = prev_map
    return prev_map


def load_trades(cell):
    """Return list of trade dicts: date, entry_ts, exit_ts, r, pct (1% risk)."""
    src = os.path.join(R, cell['trade_source'])
    kind = cell['trade_kind']
    if not os.path.exists(src):
        raise FileNotFoundError(src)
    if kind == 'csv':
        tr = _load_csv_trades(src)
        if cell.get('pct_mode') == 'pnl_per_10000':
            tr = _load_csv_fixed10(src)
        return tr
    if kind == 'state':
        return _load_state_trades(src, cell['trade_key'])
    if kind == 'state_r':
        return _load_state_trades(src, cell['trade_key'])
    if kind == 'state_r_rsifilter':
        tr = _load_state_trades(src, cell['trade_key'])
        rmap = daily_rsi_prev(cell['symbol'])
        out = []
        for t in tr:
            # previous UTC day of the entry timestamp
            d = _ms_to_date(t['entry_ts'] - 86400000)
            rv = rmap.get(d)
            if rv is not None and rv < 50.0:
                out.append(t)
        return out
    raise ValueError(kind)


# ---------------------------------------------------------------------------
# Metrics from a trade list (all in % of equity at 1% risk)
# ---------------------------------------------------------------------------
def compound(pcts):
    eq = 1.0
    for x in pcts:
        eq *= (1.0 + x / 100.0)
        if eq <= 0:
            return -100.0
    return (eq - 1.0) * 100.0


def pf_of(pcts):
    gp = sum(x for x in pcts if x > 0)
    gl = -sum(x for x in pcts if x < 0)
    if gl <= 0:
        return (float('inf') if gp > 0 else 0.0)
    return gp / gl


def max_dd(pcts):
    eq = 1.0
    peak = 1.0
    dd = 0.0
    for x in pcts:
        eq *= (1.0 + x / 100.0)
        peak = max(peak, eq)
        dd = max(dd, 1.0 - eq / peak)
    return dd * 100.0


def monthly_returns(trades):
    """Compound monthly returns (%) from trades with 'date'."""
    out = {}
    for t in trades:
        m = t['date'][:7]
        out[m] = out.get(m, 1.0) * (1.0 + t['pct'] / 100.0)
    return {m: (v - 1.0) * 100.0 for m, v in sorted(out.items())}


def worst_day(trades):
    by = {}
    for t in trades:
        by[t['date']] = by.get(t['date'], 0.0) + t['pct']
    if not by:
        return 0.0
    return min(by.values())


def daily_pnl(trades):
    by = {}
    for t in trades:
        by[t['date']] = by.get(t['date'], 0.0) + t['pct']
    return dict(sorted(by.items()))


def fold_positive_count(trades):
    """4 fixed 6-month walk-forward folds (2022 H1, 2022 H2, 2023 H1, 2023 H2),
    same split as six_indicator_strategies.run_study.FOLDS."""
    pos = 0
    nets = []
    for tr_end, te_start, te_end in FOLDS:
        sub = [t for t in trades if te_start <= t['date'] <= te_end]
        net = compound([t['pct'] for t in sub])
        nets.append(net)
        if net > 0:
            pos += 1
    return pos, nets


def mc_p12(trades, n_sims=2000, seed=7):
    """Bootstrap the trade order (100-trade blocks not needed; i.i.d. resample
    of the trade list) and return P(max DD >= 12%). Same convention as the
    repo's MC P12 breach probability."""
    if not trades:
        return 1.0
    pcts = np.array([t['pct'] for t in trades], dtype=float)
    rng = np.random.default_rng(seed)
    n = len(pcts)
    breach = 0
    for _ in range(n_sims):
        idx = rng.integers(0, n, n)
        eq = np.cumprod(1.0 + pcts[idx] / 100.0)
        peak = np.maximum.accumulate(np.r_[1.0, eq])[1:]
        dd = 1.0 - eq / peak
        if dd.max() >= 0.12:
            breach += 1
    return breach / n_sims


def prop_pass(pcts, worst_day_pct=None, dd_pct=None):
    """SGB loss rules at 1% risk: daily loss < 5% of day-start equity (strict)
    and max DD < 12%. At 0.05% risk both are far inside the limits."""
    wd = worst_day(pcts) if worst_day_pct is None else worst_day_pct
    dd = max_dd(pcts) if dd_pct is None else dd_pct
    return bool(wd > -5.0 and dd < 12.0)


def summarize(trades, risk=1.0):
    """Metrics for a trade list at risk=1.0 (1%) or risk=0.05 (scale factor
    applied to the 1%-risk pct)."""
    pcts = [t['pct'] * (risk / 1.0) for t in trades]
    dates = [t['date'] for t in trades]
    isp = [p for p, d in zip(pcts, dates) if d < IS_CUT]
    oosp = [p for p, d in zip(pcts, dates) if d >= IS_CUT]
    return dict(
        trades=len(pcts), net_pct=compound(pcts), pf=pf_of(pcts),
        max_dd_pct=max_dd(pcts), worst_day_pct=worst_day(
            [dict(date=d, pct=p) for d, p in zip(dates, pcts)]),
        is_net_pct=compound(isp), is_trades=len(isp), oos_net_pct=compound(oosp),
        oos_trades=len(oosp), oos_pf=pf_of(oosp),
    )
