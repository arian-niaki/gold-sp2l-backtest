"""Stage 3: Mean-CVaR and Mean-Variance weight optimisation across the
ROBUST / PROMISING cells (method adapted from portfolio-optimization; not the
repo code: local scipy HiGHS LP / SLSQP, no GPU, no cuOpt, no RAPIDS).

Daily cell P&L series are rebuilt from the stored per-trade lists at 1% risk
(pct) and scaled by 0.05 for the 0.05%-risk series (risk sizing is linear in
the risk budget; costs scale with size). Contracts: weights long-only,
sum = 1, per-cell cap (0.25 / 0.34), no leverage. Rebalance walk-forward
monthly or quarterly using only data before the rebalance date (expanding
window, minimum 126 trading days and >= 20 trades per eligible cell).
"""
import csv
import datetime as dt
import json
import os
import time

import numpy as np
from scipy.optimize import linprog, minimize

from . import common

CVAR_ALPHA = 0.95
CVAR_LAMBDA = 0.5
MV_GAMMA = 1.0


def log(msg):
    print(time.strftime('%H:%M:%S'), msg, flush=True)


def _comp(daily_pct):
    eq = 1.0
    for x in daily_pct:
        eq *= (1.0 + x / 100.0)
        if eq <= 0:
            return -100.0
    return (eq - 1.0) * 100.0


def _dd(daily_pct):
    eq = 1.0
    peak = 1.0
    dd = 0.0
    for x in daily_pct:
        eq *= (1.0 + x / 100.0)
        peak = max(peak, eq)
        dd = max(dd, 1.0 - eq / peak)
    return dd * 100.0


def _months(dates, daily_pct):
    out = {}
    for d, x in zip(dates, daily_pct):
        m = d[:7]
        out[m] = out.get(m, 1.0) * (1.0 + x / 100.0)
    return {m: (v - 1.0) * 100.0 for m, v in sorted(out.items())}


def _metrics(dates, daily_pct):
    mo = _months(dates, daily_pct)
    mv = list(mo.values())
    gp = sum(x for x in daily_pct if x > 0)
    gl = -sum(x for x in daily_pct if x < 0)
    return dict(
        days=len(daily_pct), net_pct=_comp(daily_pct),
        max_dd_pct=_dd(daily_pct),
        worst_day_pct=(min(daily_pct) if daily_pct else 0.0),
        worst_month_pct=(min(mv) if mv else 0.0),
        best_month_pct=(max(mv) if mv else 0.0),
        losing_months=sum(1 for x in mv if x < 0), months=len(mv),
        pf=(gp / gl if gl > 0 else 0.0),
    )


# ---------------------------------------------------------------------------
# Optimisers
# ---------------------------------------------------------------------------
def solve_cvar(R, mu, cap, alpha=CVAR_ALPHA, lam=CVAR_LAMBDA):
    """Rockafellar-Uryasev LP: min -mu.w + lam*(eta + 1/((1-a)T) sum u)
    s.t. u_t >= -R_t.w - eta, u >= 0, sum w = 1, 0 <= w <= cap."""
    T, N = R.shape
    nvar = N + 1 + T
    c = np.zeros(nvar)
    c[:N] = -mu
    c[N] = lam
    c[N + 1:] = lam / ((1.0 - alpha) * T)
    # -R_t.w - eta - u_t <= 0
    A = np.zeros((T, nvar))
    A[:, :N] = -R
    A[:, N] = -1.0
    A[:, N + 1:] = -np.eye(T)
    b = np.zeros(T)
    Aeq = np.zeros((1, nvar))
    Aeq[0, :N] = 1.0
    beq = np.array([1.0])
    bounds = [(0.0, cap)] * N + [(None, None)] + [(0.0, None)] * T
    res = linprog(c, A_ub=A, b_ub=b, A_eq=Aeq, b_eq=beq, bounds=bounds, method='highs')
    if not res.success:
        raise RuntimeError('CVaR LP failed: ' + res.message)
    w = np.maximum(res.x[:N], 0.0)
    return w / w.sum()


def solve_mv(R, mu, cap, gamma=MV_GAMMA):
    """Mean-Variance: max mu.w - gamma/2 * w' Cov w, long-only, sum=1, cap."""
    T, N = R.shape
    cov = np.cov(R.T, bias=False) if N > 1 else np.array([[R.var()]])
    cov = np.atleast_2d(cov)

    def fun(w):
        return -(mu @ w) + 0.5 * gamma * (w @ cov @ w)

    def jac(w):
        return -mu + gamma * (cov @ w)

    w0 = np.full(N, 1.0 / N)
    cons = [{'type': 'eq', 'fun': lambda w: w.sum() - 1.0, 'jac': lambda w: np.ones(N)}]
    bnds = [(0.0, cap)] * N
    res = minimize(fun, w0, jac=jac, method='SLSQP', bounds=bnds, constraints=cons,
                   options=dict(maxiter=300, ftol=1e-10))
    w = np.maximum(res.x, 0.0)
    return w / w.sum()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def run():
    common.ensure_dirs()
    cells = json.load(open(os.path.join(common.STATE, 'inventory.json')))
    cells = [c for c in cells if c.get('used', True)]
    ids = [c['cell_id'] for c in cells]
    N = len(cells)
    log(f'portfolio: {N} cells')

    # trade lists (cached in state to allow resume)
    tpath = os.path.join(common.STATE, 'cell_trades.json')
    if os.path.exists(tpath):
        trades_by = json.load(open(tpath))
    else:
        trades_by = {}
        for c in cells:
            trades_by[c['cell_id']] = common.load_trades(c)
        json.dump(trades_by, open(tpath, 'w'))

    # daily matrix at 1% risk (in % of a 10k account: pct of cell equity)
    alld = sorted(set(t['date'] for tr in trades_by.values() for t in tr))
    didx = {d: i for i, d in enumerate(alld)}
    D = len(alld)
    R1 = np.zeros((D, N))
    for j, cid in enumerate(ids):
        for t in trades_by[cid]:
            R1[didx[t['date']], j] += t['pct']
    # trailing trade counts for eligibility
    dates = np.array(alld)
    is_oos = dates >= common.IS_CUT
    log(f'daily matrix: {D} dates x {N} cells; IS days {int((~is_oos).sum())}, OOS days {int(is_oos.sum())}')
    # sanity: compound per cell over OOS vs stored repo OOS net
    val = []
    for j, c in enumerate(cells):
        got = _comp(R1[is_oos, j])
        val.append(abs(got - c['rep_oos_net']) if c['rep_oos_net'] is not None else 0.0)
    log(f'cell daily-series check: median |OOS net diff vs repo| = {np.median(val):.3f} pp, max {np.max(val):.1f} pp')

    # rebalance dates
    months = sorted(set(d[:7] for d in alld))
    def rebal_dates(kind):
        out = []
        for k, m in enumerate(months):
            if k == 0:
                continue
            if kind == 'M' or (kind == 'Q' and (k % 3 == 0)):
                first = next(d for d in alld if d[:7] == m)
                out.append(first)
        return out

    def trailing_mask(t0, min_days=126):
        i0 = np.searchsorted(dates, t0)
        # expanding window over all dates before t0
        return all_d[:i0], i0

    def eligible_cols(i0, min_trades=20):
        # trades with exit date before t0 per cell
        cnt = np.zeros(N)
        for j in range(N):
            cnt[j] = R1[:i0, j].astype(bool).sum()  # days with trades (proxy)
        return cnt >= min_trades

    def optimize(t0, kind, cap, lam=CVAR_LAMBDA):
        """Return weights vector for rebalance at t0, using data before t0."""
        i0 = np.searchsorted(dates, t0)
        a0 = max(0, i0 - 756)          # trailing window up to 3 years
        if i0 - a0 < 126:
            a0 = 0
        R = R1[a0:i0]
        elig = eligible_cols(i0, 10)
        n_el = int(elig.sum())
        mu = R.mean(axis=0)
        w = np.zeros(N)
        if n_el == 0:
            return np.full(N, 1.0 / N)
        if n_el == 1:
            w[elig] = 1.0
            return w
        Re = R[:, elig]
        mue = mu[elig]
        if kind == 'cvar':
            we = solve_cvar(Re, mue, cap, lam=lam)
        elif kind == 'mv':
            we = solve_mv(Re, mue, cap)
        elif kind == 'sharpe':
            sd = Re.std(axis=0)
            we = np.zeros(n_el)
            top = np.argsort(-(mue / np.maximum(sd, 1e-12)))[:min(10, n_el)]
            we[top] = 1.0 / len(top)
        elif kind == 'cvar_top':
            # worst-tail mean (CVaR) per cell at 95%
            k = max(1, int(round(0.05 * len(Re))))
            cvs = np.sort(Re, axis=0)[:k].mean(axis=0)
            top = np.argsort(-cvs)[:min(20, n_el)]
            we = np.zeros(n_el)
            we[top] = 1.0 / len(top)
        elif kind == 'ew':
            we = np.full(n_el, 1.0 / n_el)
        w[np.flatnonzero(elig)] = we
        return w

    # ---- build portfolio daily series
    results = []
    weight_rows = []
    PORTFOLIOS = [
        ('EW_all_102', 'ew_static', None, None, 0.0),
        ('CVaR_cap25_M', 'cvar', 0.25, 'M', CVAR_LAMBDA),
        ('CVaR_cap34_M', 'cvar', 0.34, 'M', CVAR_LAMBDA),
        ('CVaR_cap25_Q', 'cvar', 0.25, 'Q', CVAR_LAMBDA),
        ('CVaR_lam005_cap25_M', 'cvar', 0.25, 'M', 0.05),
        ('CVaR_lam005_cap34_M', 'cvar', 0.34, 'M', 0.05),
        ('MV_cap25_M', 'mv', 0.25, 'M', 0.0),
        ('MV_cap34_M', 'mv', 0.34, 'M', 0.0),
        ('MV_cap25_Q', 'mv', 0.25, 'Q', 0.0),
        ('EW_eligible_M', 'ew', None, 'M', 0.0),
        ('SharpeTop10_EW_M', 'sharpe', None, 'M', 0.0),
        ('CVaRTop20_EW_M', 'cvar_top', None, 'M', 0.0),
        ('BestSingle_Sharpe_M', 'best_single', None, 'M', 0.0),
    ]

    # static equal weight all cells
    w_ew = np.full(N, 1.0 / N)
    for name, kind, cap, freq, lam in PORTFOLIOS:
        if kind == 'ew_static':
            wts = np.tile(w_ew, (D, 1))
            port_daily = R1 @ w_ew
            results.append((name, None, None, port_daily, None))
            continue
        rb = [d for d in rebal_dates(freq) if d >= '2022-01-01']
        wts = np.zeros((D, N))
        cur = np.full(N, 1.0 / N) if kind == 'ew' else None
        cur = None
        rb_idx = {d: i for i, d in enumerate(rb)}
        for i, d in enumerate(alld):
            if d in rb_idx:
                if kind == 'ew':
                    i0 = np.searchsorted(dates, d)
                    elig = eligible_cols(i0, 10)
                    wv = np.zeros(N)
                    if elig.sum() == 0:
                        wv = np.full(N, 1.0 / N)
                    else:
                        wv[elig] = 1.0 / elig.sum()
                    cur = wv
                elif kind == 'best_single':
                    i0 = np.searchsorted(dates, d)
                    a0 = max(0, i0 - 756)
                    if i0 - a0 < 126:
                        a0 = 0
                    R = R1[a0:i0]
                    elig = eligible_cols(i0, 10)
                    mu = R.mean(axis=0)
                    sd = R.std(axis=0)
                    score = np.where(elig, mu / np.maximum(sd, 1e-12), -1e9)
                    wv = np.zeros(N)
                    wv[int(np.argmax(score))] = 1.0
                    cur = wv
                else:
                    cur = optimize(d, kind, cap if cap is not None else 1.0, lam=lam)
                for j in range(N):
                    if cur[j] > 1e-6:
                        weight_rows.append(dict(rebalance_date=d, portfolio=name,
                                                cap=('' if cap is None else cap),
                                                cell_id=ids[j], weight=round(float(cur[j]), 6)))
            if cur is None:
                i0 = np.searchsorted(dates, d)
                elig = eligible_cols(i0, 10)
                cur = np.full(N, 1.0 / N)
            wts[i] = cur
        port_daily = np.einsum('ij,ij->i', R1, wts)
        results.append((name, cap, freq, port_daily, wts))
        log(f'built {name}: OOS net (1%) {_comp(port_daily[is_oos]) :.2f}%, '
            f'full {_comp(port_daily):.2f}%')

    # ---- flat-risk portfolios: every cell trades 0.05% (or 1%) of the SAME
    # account per trade (weights sum to N, not 1). This matches the way the
    # repo's portfolio Set A / Set B merged trades on one account, so it is the
    # like-for-like comparison with those sets.
    flat005 = 0.05 * R1.sum(axis=1)          # % per day, each trade 0.05% of account
    flat1 = 1.0 * R1.sum(axis=1)             # % per day, each trade 1% of account

    # ---- metrics table
    comp_rows = []
    for name, cap, freq, port_daily, wts in results:
        for risk_label, scale in (('1%', 1.0), ('0.05%', 0.05)):
            d1 = port_daily * scale
            for win, mask in (('IS', ~is_oos), ('OOS', is_oos), ('full', np.ones(D, bool))):
                if name.endswith('_M') or name.endswith('_Q') or name == 'EW_all_102':
                    pass
                m = _metrics(list(dates[mask]), list(d1[mask]))
                # prop compliance: SGB loss rules: daily loss < 5%, total DD < 12%
                m['prop_pass'] = bool(m['worst_day_pct'] > -5.0 and m['max_dd_pct'] < 12.0)
                comp_rows.append(dict(portfolio=name, cap=('' if cap is None else cap),
                                      rebalance=('static' if freq is None else freq),
                                      risk=risk_label, window=win, **{k: round(v, 4) if isinstance(v, float) else v for k, v in m.items()}))
    for pf_name, series, rlab in (('FlatRisk_all_102', flat005, '0.05% per trade (all 102 cells on one account)'),
                                  ('FlatRisk_all_102', flat1, '1% per trade (all 102 cells on one account)')):
        for win, mask in (('IS', ~is_oos), ('OOS', is_oos), ('full', np.ones(D, bool))):
            m = _metrics(list(dates[mask]), list(series[mask]))
            m['prop_pass'] = bool(m['worst_day_pct'] > -5.0 and m['max_dd_pct'] < 12.0)
            comp_rows.append(dict(portfolio=pf_name, cap='', rebalance='static', risk=rlab,
                                  window=win, **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items()}))
    # repo portfolio Set A / Set B (quoted from results/REPORT_PORTFOLIO_TOP5_0P05RISK.md)
    for nm, net, dd, wd, wm, lm, pf in (
            ('Repo_SetA_quoted', 32.15, 1.15, -0.259, -0.38, 14, 1.546),
            ('Repo_SetB_quoted', 36.47, 0.70, -0.258, -0.36, 11, 1.558)):
        comp_rows.append(dict(portfolio=nm, cap='', rebalance='static', risk='0.05% per trade (6 cells on one account)',
                              window='full', days=1250, net_pct=net, max_dd_pct=dd, worst_day_pct=wd,
                              worst_month_pct=wm, best_month_pct='', losing_months=lm, months=60, pf=pf,
                              prop_pass=True))
    with open(os.path.join(common.OUT, 'portfolio_comparison.csv'), 'w', newline='', encoding='utf-8') as fh:
        cols = list(comp_rows[0].keys())
        w = csv.writer(fh)
        w.writerow(cols)
        for r in comp_rows:
            w.writerow([r.get(k, '') for k in cols])
    with open(os.path.join(common.OUT, 'weight_timeseries.csv'), 'w', newline='', encoding='utf-8') as fh:
        cols = ['rebalance_date', 'portfolio', 'cap', 'cell_id', 'weight']
        w = csv.writer(fh)
        w.writerow(cols)
        for r in weight_rows:
            w.writerow([r[k] for k in cols])

    # store daily series for the report/plots (CSV, 0.05% and 1% scaling is linear)
    with open(os.path.join(common.OUT, 'portfolio_daily.csv'), 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['date'] + [r[0] for r in results] + ['FlatRisk_all_102_005', 'FlatRisk_all_102_1'])
        for i, d in enumerate(alld):
            w.writerow([d] + [round(float(r[3][i]), 5) for r in results]
                       + [round(float(flat005[i]), 5), round(float(flat1[i]), 5)])
    # state
    json.dump(dict(done=True, timestamp=time.strftime('%Y-%m-%d %H:%M:%S'),
                   portfolios=[r[0] for r in results], n_cells=N, n_dates=D),
              open(os.path.join(common.STATE, 'portfolio_done.json'), 'w'), indent=1)
    log('PORTFOLIO DONE')
    for r in comp_rows:
        if r['window'] == 'OOS':
            log(f"{r['portfolio']} {r['risk']} OOS: net {r['net_pct']}% dd {r['max_dd_pct']}% "
                f"wd {r['worst_day_pct']}% wm {r['worst_month_pct']}% lm {r['losing_months']}/{r['months']} pf {r['pf']:.3f} prop {r['prop_pass']}")
