"""Build results/REPORT_NVIDIA_METHODS_ROBUST_PROMISING.md from the study CSVs,
then write compact copies of the CSVs that are pushed to GitHub.

Run: PYTHONPATH=python python3 python/nvidia_methods/make_report.py
"""
import csv
import json
import math
import os
from collections import Counter, defaultdict

from nvidia_methods import common

OUT = common.OUT
FULL = os.path.join(common.STATE, 'full')
R = common.R
REPORT = os.path.join(R, 'REPORT_NVIDIA_METHODS_ROBUST_PROMISING.md')

PERSIAN_DIGITS = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')


def fa(x, dec=2):
    """Format a number with Persian digits, Persian decimal separator, ASCII
    dash before negatives."""
    if x is None or x == '':
        return ''
    s = f'{abs(float(x)):,.{dec}f}'.replace(',', '٬').replace('.', '٫')
    s = s.translate(PERSIAN_DIGITS)
    return ('-' if float(x) < 0 else '') + s


def rd(path):
    return common.rd(path)


def rdf(name):
    """Read a full-precision master CSV (state/full); the delivered CSVs are
    compact rounded copies written by compact()."""
    return common.rd(os.path.join(FULL, name))


def fv(x, d=None):
    return common.fl(x, d)


def line(txt, col):
    return '| ' + ' | '.join(str(c) for c in col) + ' |'


def table(cols, rows, right=None):
    right = right or set()
    out = [line(cols, cols), '|' + '|'.join(('---:' if c in right else '---') for c in cols) + '|']
    for r in rows:
        out.append('| ' + ' | '.join(str(c) for c in r) + ' |')
    return '\n'.join(out)


# ---------------------------------------------------------------------------
def inventory_section():
    inv = rdf('inventory.csv')
    used = [r for r in inv if r['used'] == 'True']
    by = defaultdict(lambda: Counter())
    for r in inv:
        by[r['study']][r['gate']] += 1
    order = ['master list', 'CLM hidden divergence', 'six-indicator NY-box',
             'nybox_filters (passed OOS)', 'three_classic_strategies']
    names = {
        'master list': 'Master list `results/master_prop_ready_strategies.csv` (Trend-Pullback, ORB 11-symbol MULTITF, Multi-Agent reference, Multi-Agent capped +-8R, Primitive Discovery, OR Momentum, Agent Teams)',
        'CLM hidden divergence': 'CLM hidden divergence (`results/clm_hidden_divergence/clm_top_cells.csv`)',
        'six-indicator NY-box': 'Six-indicator NY-box (`results/six_indicator_strategies/six_cells.csv`; the 8 ROBUST + 2 PROMISING cells)',
        'nybox_filters (passed OOS)': 'NY-box filters that passed OOS (`results/nybox_filters/nybox_filters_selected.csv`, role = best_passing)',
        'three_classic_strategies': 'Three classic strategies (`results/three_classic_strategies/selected.csv`, gate rows) + Turnaround DSHUSD rsi14_lt50 pass',
    }
    rows = []
    for s in order:
        c = by[s]
        rows.append([names[s], c['ROBUST'], c['PROMISING'], c['ROBUST'] + c['PROMISING']])
    rows.append(['**Total**', sum(by[s]['ROBUST'] for s in order), sum(by[s]['PROMISING'] for s in order), len(inv)])
    t = table(['Source study', 'ROBUST', 'PROMISING', 'Total'], rows, right={'ROBUST', 'PROMISING', 'Total'})
    # master breakdown
    mb = Counter()
    for r in inv:
        if r['study'] == 'master list':
            mb[(r['strategy'], r['gate'])] += 1
    st = defaultdict(lambda: Counter())
    for (s, g), n in mb.items():
        st[s][g] += n
    mrows = [[s, st[s]['ROBUST'], st[s]['PROMISING'], st[s]['ROBUST'] + st[s]['PROMISING']]
             for s in sorted(st, key=lambda x: -(st[x]['ROBUST'] + st[x]['PROMISING']))]
    mt = table(['Master-list strategy', 'ROBUST', 'PROMISING', 'Total'], mrows, right={'ROBUST', 'PROMISING', 'Total'})
    # used table by study
    ub = Counter((r['study'], r['used']) for r in inv)
    # reconciliation of loaded trades
    diffs = [abs(fv(r['oos_net_diff_vs_report'], 0.0)) for r in inv if r['used'] == 'True']
    ok = sum(1 for d in diffs if d <= 0.6)
    n_used = len(used)
    notes = [
        f'- **Inventory count: {len(inv)} ROBUST/PROMISING cells ({sum(1 for r in inv if r["gate"]=="ROBUST")} ROBUST, {sum(1 for r in inv if r["gate"]=="PROMISING")} PROMISING). {n_used} are used in the tests; 3 are listed but excluded (see below).**',
        '- Hooper stacked dip (`results/hooper_stacked_dip/plain_per_symbol.csv`, `variants.csv`): 0 ROBUST and 0 PROMISING rows (best plain row DAXEUR is WEAK; 0 of 396 variant rows pass). Nothing to add from that study.',
        '- **Excluded, 3 cells:** Primitive Discovery NDXUSD 5m, DAXEUR 5m, ETHUSD 5m (PROMISING, master list). Their stored trade list `results/multiagent_modes/trades_discovery/{sym}_5m_full.csv` is stale: it stops at 2025-02-20 and has 73 OOS trades for NDXUSD 5m while the study row (and `discovery_top_cells.csv`) reports 123 OOS trades for the final config. No other trade list exists for the final config, so these 3 cells are not tested.',
        '- **Three-classic scope:** `selected.csv` has 10 gate-passing rows (7 ROBUST + 3 PROMISING) and the report lists one more full-bar pass (DSHUSD Turnaround `rsi_atr_filter:rsi14_lt50`, ROBUST). All 11 are included (the rsi14_lt50 trades are rebuilt from the base trade list with the published rule `daily_RSI14_prev < 50` and match the report: 43 OOS trades, +5.94%). The `filter_matrix.csv` of that study lists 37 gate-labelled rows in total (26 ROBUST, 11 PROMISING, many filter x symbol pairs); the trade lists of the other variants were not stored by that study, so they cannot be scored here without re-simulating. `stop_loss:stop_2atr` DSHUSD ROBUST is one of them and is not included.',
        '- Dedupe: no cell_id is duplicated. The master list already merged the identical capped Multi-Agent rerun rows. Cells from different studies that trade the same symbol/timeframe are kept separate (different configs).',
        f'- Trade lists: {ok} of {n_used} used cells rebuild the study OOS net within 0.6 pp by compounding the stored trades ({n_used - ok} outlier: ORM_DAXEUR_5m, fixed 10-contract cell whose study reports the additive sum of `pnl / 10000`; +93.06%). All trade counts match. Costs, entries and exits are already inside the stored trades; nothing was re-simulated.',
    ]
    return t, mt, notes, inv


def ic_section():
    rows = rdf('feature_ic.csv')

    def _p_ok(r):
        v = r.get('p')
        if v in ('', None):
            return False
        try:
            return math.isfinite(float(v))
        except Exception:
            return False

    def acc(r):
        return str(r.get('accepted_bh')) == 'True'
    fin = [r for r in rows if _p_ok(r)]
    nan_rows = [r for r in rows if not _p_ok(r)]
    max_ic = max(abs(fv(r['mean_ic'], 0)) for r in fin)
    n_ic = sum(1 for r in rows if str(r['accepted_ic']) == 'True')
    n_nom = sum(1 for r in rows if str(r['accepted_nominal']) == 'True')
    n_bh = sum(1 for r in rows if str(r['accepted_bh']) == 'True')
    n_bonf = sum(1 for r in rows if str(r['accepted_bonf']) == 'True')
    n_p = sum(1 for r in rows if str(r['accepted_p']) == 'True')
    # by horizon
    hz = defaultdict(lambda: Counter())
    for r in rows:
        hz[r['horizon']]['tests'] += 1
        if _p_ok(r):
            hz[r['horizon']]['finite'] += 1
        if str(r['accepted_ic']) == 'True':
            hz[r['horizon']]['ic'] += 1
        if acc(r):
            hz[r['horizon']]['bh'] += 1
    hz_t = table(['Horizon', 'Tests', 'Finite p', 'abs(IC) >= 0.02', 'Nominal p <= 0.05', 'BH q <= 0.05'],
                 [[h, hz[h]['tests'], hz[h]['finite'], hz[h]['ic'], sum(1 for r in rows if r['horizon'] == h and str(r['accepted_nominal']) == 'True'), hz[h]['bh']]
                  for h in ['1m', '5m', '15m', '30m', 'hold_to_close']],
                 right={'Tests', 'Finite p', 'abs(IC) >= 0.02', 'Nominal p <= 0.05', 'BH q <= 0.05'})
    # by symbol accepted
    sy = defaultdict(lambda: [0, 0])
    for r in rows:
        sy[r['symbol']][0] += 1
        if acc(r):
            sy[r['symbol']][1] += 1
    sy_t = table(['Symbol', 'Tests', 'Accepted (BH, abs(IC) >= 0.02)', 'Share'],
                 [[s, sy[s][0], sy[s][1], f'{sy[s][1] / sy[s][0] * 100:.0f}%'] for s in common.SYMBOLS],
                 right={'Tests', 'Accepted (BH, abs(IC) >= 0.02)', 'Share'})
    # top 15 by |IC| (finite)
    top = sorted(fin, key=lambda r: -abs(fv(r['mean_ic'], 0)))[:15]
    tt = table(['Symbol', 'Feature', 'Horizon', 'Mean daily Rank IC', 't', 'p', 'BH q', 'Days', 'Accepted'],
               [[r['symbol'], f'`{r["feature"]}`', r['horizon'], f'{fv(r["mean_ic"]):+.4f}',
                 f'{fv(r["t"]):.1f}', f'{fv(r["p"]):.2e}', f'{fv(r["q_bh"]):.2e}', r['n_days'],
                 'yes' if acc(r) else 'no'] for r in top],
               right={'Mean daily Rank IC', 't', 'p', 'BH q', 'Days'})
    # feature acceptance
    fa = Counter()
    ft = Counter()
    for r in rows:
        ft[r['feature']] += 1
        if acc(r):
            fa[r['feature']] += 1
    fat = table(['Feature', 'Accepted tests (of 55)', 'Feature', 'Accepted tests (of 55)'],
                [[a, fa.get(a, 0), b, fa.get(b, 0)] for a, b in zip(list(ft)[:13], list(ft)[13:] + [''])],
                right={'Accepted tests (of 55)'})
    stats = dict(tests=len(rows), finite=len(fin), n_ic=n_ic, n_p=n_p, n_nom=n_nom, n_bh=n_bh,
                 n_bonf=n_bonf, n_nan=len(nan_rows), max_ic=max_ic,
                 nan_desc=', '.join(sorted(set(r['feature'] + ' ' + r['horizon'] for r in nan_rows)))[:300])
    return hz_t, sy_t, tt, fat, stats


def filter_section():
    rows = rdf('filter_results_oos.csv')
    n = len(rows)
    up = [r for r in rows if fv(r['filt_oos_net']) > fv(r['base_oos_net'])]
    up30 = [r for r in up if int(r['filt_oos_trades']) >= 30]
    passing = [r for r in rows if r['pass_bar'] == 'True']
    rc = Counter()
    for r in rows:
        for x in r['fail_reasons'].split(';'):
            if x:
                rc[x] += 1
    rt = table(['Bar criterion', 'Rows that pass this criterion (of %d)' % n],
               [[k, n - rc.get(k, 0)] for k in ['OOS_NET_NOT_UP', 'OOS_PF_NOT_UP', 'OOS_TRADES_LT_30',
                                                'OOS_DD_WORSE', 'OOS_WD_WORSE', 'WF_LT_3',
                                                'NEIGHBOUR_UNSTABLE', 'MC_P12_WORSE', 'IS_NET_LOWER']]
               + [['**All criteria (pass_bar)**', len(passing)]],
               right={'Rows that pass this criterion (of %d)' % n})
    pt = table(['Cell', 'Gate', 'Feature', 'Horizon', 'IC', 'Dir', 'Base OOS tr', 'Base OOS net %',
                'Base PF', 'Base DD %', 'Base WD %', 'Filt OOS tr', 'Filt OOS net %', 'Filt PF',
                'Filt DD %', 'Filt WD %', 'WF', 'MC P12 base -> filt', 'IS net % base -> filt'],
               [[r['cell_id'], r['gate'], f'`{r["feature"]}`', r['horizon'], f'{fv(r["mean_ic"]):+.3f}',
                 r['direction'], r['base_oos_trades'], f'{fv(r["base_oos_net"]):.2f}', f'{fv(r["base_oos_pf"]):.2f}',
                 f'{fv(r["base_oos_dd"]):.2f}', f'{fv(r["base_oos_wd"]):.2f}', r['filt_oos_trades'],
                 f'{fv(r["filt_oos_net"]):.2f}', f'{fv(r["filt_oos_pf"]):.2f}', f'{fv(r["filt_oos_dd"]):.2f}',
                 f'{fv(r["filt_oos_wd"]):.2f}', r['wf_positive_folds'],
                 f'{fv(r["base_mc_p12"]):.3f} -> {fv(r["mc_p12_filt"]):.3f}',
                 f'{fv(r["base_is_net"]):.1f} -> {fv(r["filt_is_net"]):.1f}'] for r in passing])
    # best gains among >=30 trades
    g = sorted([r for r in rows if int(r['filt_oos_trades']) >= 30],
               key=lambda r: -(fv(r['filt_oos_net']) - fv(r['base_oos_net'])))[:12]
    gt = table(['Cell', 'Feature', 'Horizon', 'Base OOS net %', 'Filt OOS net %', 'Delta pp',
                'Filt OOS tr', 'WF', 'Fail reasons'],
               [[r['cell_id'], f'`{r["feature"]}`', r['horizon'], f'{fv(r["base_oos_net"]):.2f}',
                 f'{fv(r["filt_oos_net"]):.2f}', f'{fv(r["filt_oos_net"]) - fv(r["base_oos_net"]):+.2f}',
                 r['filt_oos_trades'], r['wf_positive_folds'], r['fail_reasons']] for r in g])
    cells_pass = sorted(set(r['cell_id'] for r in passing))
    cells_any = len(set(r['cell_id'] for r in rows))
    cells_up30 = sorted(set(r['cell_id'] for r in up30))
    stats = dict(n=n, up=len(up), up30=len(up30), npass=len(passing), cells_pass=cells_pass,
                 cells_tested=cells_any, cells_up30=len(cells_up30),
                 feat_pass=Counter(r['feature'] for r in passing), reasons=rc)
    return rt, pt, gt, stats


def portfolio_section():
    rows = rdf('portfolio_comparison.csv')
    def get(pf, risk, win):
        for r in rows:
            if r['portfolio'] == pf and r['risk'] == risk and r['window'] == win:
                return r
        return None
    label = {
        'EW_all_102': 'Equal weight, all 102 cells (static)',
        'EW_eligible_M': 'Equal weight, eligible cells, monthly',
        'CVaR_cap25_M': 'Mean-CVaR, lam 0.5, cap 0.25, monthly',
        'CVaR_cap34_M': 'Mean-CVaR, lam 0.5, cap 0.34, monthly',
        'CVaR_cap25_Q': 'Mean-CVaR, lam 0.5, cap 0.25, quarterly',
        'CVaR_lam005_cap25_M': 'Mean-CVaR, lam 0.05, cap 0.25, monthly',
        'CVaR_lam005_cap34_M': 'Mean-CVaR, lam 0.05, cap 0.34, monthly',
        'MV_cap25_M': 'Mean-Variance, gamma 1, cap 0.25, monthly',
        'MV_cap34_M': 'Mean-Variance, gamma 1, cap 0.34, monthly',
        'MV_cap25_Q': 'Mean-Variance, gamma 1, cap 0.25, quarterly',
        'SharpeTop10_EW_M': 'Top-10 by IS Sharpe, equal weight, monthly',
        'CVaRTop20_EW_M': 'Top-20 by IS CVaR, equal weight, monthly',
        'BestSingle_Sharpe_M': 'Best single cell by IS Sharpe, monthly',
        'FlatRisk_all_102': 'All 102 cells, flat risk per trade on one account',
    }
    order = ['EW_all_102', 'EW_eligible_M', 'CVaR_cap25_M', 'CVaR_cap34_M', 'CVaR_cap25_Q',
             'CVaR_lam005_cap25_M', 'CVaR_lam005_cap34_M', 'MV_cap25_M', 'MV_cap34_M',
             'MV_cap25_Q', 'SharpeTop10_EW_M', 'CVaRTop20_EW_M', 'BestSingle_Sharpe_M', 'FlatRisk_all_102']
    risk_labels = {'1%': '1%', '0.05%': '0.05%',
                   '0.05% per trade (all 102 cells on one account)': '0.05% flat',
                   '1% per trade (all 102 cells on one account)': '1% flat'}

    def tbl(risk_sel, window):
        out = []
        for pf in order:
            for r in rows:
                if r['portfolio'] == pf and r['window'] == window:
                    if risk_sel == 'flat' and 'per trade (all 102' not in r['risk']:
                        continue
                    if risk_sel != 'flat' and (r['risk'] != risk_sel):
                        continue
                    out.append([label[pf], risk_labels[r['risk']], f'{fv(r["net_pct"]):.2f}',
                                f'{fv(r["max_dd_pct"]):.2f}', f'{fv(r["worst_day_pct"]):.3f}',
                                f'{fv(r["worst_month_pct"]):.3f}',
                                f'{r["losing_months"]}/{r["months"]}', f'{fv(r["pf"]):.2f}',
                                'pass' if r['prop_pass'] == 'True' else 'FAIL'])
        return table(['Portfolio', 'Risk', 'Net %', 'Max DD %', 'Worst day %', 'Worst month %',
                      'Losing months', 'PF', 'Prop pass'], out,
                     right={'Net %', 'Max DD %', 'Worst day %', 'Worst month %', 'Losing months', 'PF'})

    oos005 = tbl('0.05%', 'OOS')
    oos1 = tbl('1%', 'OOS')
    flat_oos = tbl('flat', 'OOS')
    # full period table
    frows = []
    for pf in order:
        for r in rows:
            if r['portfolio'] == pf and r['window'] == 'full' and r['risk'] in ('0.05%', '0.05% per trade (all 102 cells on one account)'):
                frows.append([label[pf], risk_labels[r['risk']], f'{fv(r["net_pct"]):.2f}',
                              f'{fv(r["max_dd_pct"]):.2f}', f'{fv(r["worst_day_pct"]):.3f}',
                              f'{fv(r["worst_month_pct"]):.3f}', f'{r["losing_months"]}/{r["months"]}',
                              f'{fv(r["pf"]):.2f}', 'pass' if r['prop_pass'] == 'True' else 'FAIL'])
    for r in rows:
        if r['portfolio'].startswith('Repo_'):
            frows.append([('Repo portfolio Set A (quoted)' if 'SetA' in r['portfolio'] else 'Repo portfolio Set B (quoted)'),
                          '0.05% flat', f'{fv(r["net_pct"]):.2f}', f'{fv(r["max_dd_pct"]):.2f}',
                          f'{fv(r["worst_day_pct"]):.3f}', f'{fv(r["worst_month_pct"]):.3f}',
                          f'{r["losing_months"]}/{r["months"]}', f'{fv(r["pf"]):.2f}', 'pass'])
    full_t = table(['Portfolio', 'Risk', 'Net %', 'Max DD %', 'Worst day %', 'Worst month %',
                    'Losing months', 'PF', 'Prop pass'], frows,
                   right={'Net %', 'Max DD %', 'Worst day %', 'Worst month %', 'Losing months', 'PF'})
    # holdings diagnostics
    W = rdf('weight_timeseries.csv')
    agg = defaultdict(list)
    invmap = {r['cell_id']: r for r in rdf('inventory.csv')}
    for r in W:
        agg[(r['portfolio'], r['rebalance_date'])].append(r)
    hrows = []
    for pf in ['CVaR_cap25_M', 'CVaR_cap34_M', 'CVaR_cap25_Q', 'CVaR_lam005_cap25_M',
               'CVaR_lam005_cap34_M', 'MV_cap25_M', 'MV_cap34_M', 'MV_cap25_Q',
               'SharpeTop10_EW_M', 'CVaRTop20_EW_M']:
        keys = sorted(k for k in agg if k[0] == pf)
        if not keys:
            continue
        nz = [len(agg[k]) for k in keys]
        mx = [max(fv(r['weight'], 0) for r in agg[k]) for k in keys]
        top = Counter()
        for k in keys[-3:]:
            for r in agg[k]:
                top[r['cell_id']] += fv(r['weight'], 0) / 3.0
        hrows.append([label[pf], len(keys), f'{sum(nz) / len(nz):.1f}', f'{sum(mx) / len(mx):.3f}',
                      ', '.join(f'{c} ({w:.2f})' for c, w in top.most_common(3))])
    ht = table(['Portfolio', 'Rebalances', 'Avg cells held', 'Avg max weight',
                'Top 3 names in last 3 rebalances (avg weight)'], hrows,
               right={'Rebalances', 'Avg cells held', 'Avg max weight'})
    return oos005, oos1, flat_oos, full_t, ht, rows


def persian_summary(inv_notes, ic_stats, fl_stats, pstats):
    st = ic_stats
    L = []
    L.append('## 6. خلاصهٔ فارسی')
    L.append('')
    L.append('- **هدف:** دو روش ریپوهای انویدیا روی همهٔ نسخه‌های ROBUST و PROMISING اجرا شد: (۱) «کشف سیگنال» با کتابخانهٔ ویژگی و غربال Rank IC، (۲) «بهینه‌سازی پرتفوی» با Mean-CVaR و Mean-Variance. هر دو ریپو در این محیط اجرا نشدند (نه GPU هست، نه کلید NVIDIA_API_KEY)؛ روش‌ها به‌صورت محلی در پایتون روی دادهٔ خودمان پیاده شد — «روش برگرفته از ریپو، نه کد ریپو».')
    L.append(f'- **فهرست نسخه‌ها:** {fa(105,0)} خانهٔ ROBUST/PROMISING از ۵ منبع (لیست مادر {fa(71,0)}، CLM {fa(4,0)}، شش‌اندیکاتور NY-box {fa(10,0)}، فیلترهای NY-box که در OOS قبول شدند {fa(9,0)}، سه‌استراتژی کلاسیک {fa(11,0)}؛ از hooper هیچ). {fa(102,0)} خانه در تست‌ها استفاده شد؛ {fa(3,0)} خانهٔ Primitive Discovery حذف شد چون فایل معاملات ذخیره‌شده کهنه است (تا ۲۰۲۵-۰۲-۲۰ و ۷۳ معاملهٔ OOS در برابر ۱۲۳ معاملهٔ گزارش).')
    L.append(f'- **غربال ویژگی‌ها (فقط IS):** {fa(st["tests"],0)} آزمون (۱۱ نماد × ۲۶ ویژگی × ۵ افق)، {fa(st["finite"],0)} آزمون p معتبر داشت؛ {fa(st["n_ic"],0)} آزمون |IC| ≥ ۰٫۰۲ داشت؛ {fa(st["n_p"],0)} آزمون p ≤ ۰٫۰۵؛ {fa(st["n_nom"],0)} آزمون هم‌زمان |IC| ≥ ۰٫۰۲ و p ≤ ۰٫۰۵؛ پس از جریمهٔ BH، {fa(st["n_bh"],0)} آزمون ماند و با بونفرونی {fa(st["n_bonf"],0)}. ICها کوچک‌اند (از ۰٫۰۲ تا حدود ۰٫۱۷) و چند ویژگی هم‌خط (dist_pdh/pdl/pwh/pwl) نتایج تکراری می‌سازند.')
    L.append(f'- **فیلترها روی OOS:** {fa(fl_stats["n"],0)} آزمون فیلتر روی {fa(fl_stats["cells_tested"],0)} خانه ({fa(fl_stats["n"],0)} ردیف). در {fa(fl_stats["up"],0)} ردیف بازده OOS بالا رفت و در {fa(fl_stats["up30"],0)} ردیف با حداقل ۳۰ معاملهٔ OOS. فقط {fa(fl_stats["npass"],0)} ردیف نوار کامل را رد کرد، در {fa(len(fl_stats["cells_pass"]),0)} خانه: AT-BREAKOUT_NDXUSD_1m (چهار ویژگی mom_30، mom_15، mom_5، rsi14)، MAref_NDXUSD_1m (dist_pdh)، CLM_DAXEUR_15m (ema_slope) و TP_LTCUSD_15m_et (mom_1، body_frac). شرط غالبِ رد، «IS_NET_LOWER» و «NEIGHBOUR_UNSTABLE» بود: فیلتر نیمی از معاملات IS را حذف می‌کند و بازده IS تقریباً همیشه پایین می‌آید.')
    L.append('- **پرتفوی:** از معاملات ذخیره‌شدهٔ ۱۰۲ خانه، سری روزانهٔ سود و زیان ساخته شد (۴۸٬۸۳۱ معامله، ۱۴٬۶۱۰ معامله در OOS، ۱٬۷۵۶ روز). بازده OOS (۲۰۲۴-۰۷ تا ۲۰۲۵-۱۲) با ریسک ۰٫۰۵٪:')
    # Persian portfolio table
    rows = pstats
    def g(pf, risk, win):
        for r in rows:
            if r['portfolio'] == pf and r['risk'] == risk and r['window'] == win:
                return r
        return None
    pers = [
        ('وزن برابر همهٔ ۱۰۲ خانه (درون‌نمونه‌ای نیست؛ وزن ثابت)', 'EW_all_102', '0.05%', '1%'),
        ('Mean-CVaR، لامبدا ۰٫۵، سقف ۰٫۲۵، ماهانه', 'CVaR_cap25_M', '0.05%', '1%'),
        ('Mean-CVaR، لامبدا ۰٫۰۵، سقف ۰٫۳۴، ماهانه', 'CVaR_lam005_cap34_M', '0.05%', '1%'),
        ('Mean-Variance، گاما ۱، سقف ۰٫۲۵، ماهانه', 'MV_cap25_M', '0.05%', '1%'),
        ('بهترین ۱۰ خانه بر اساس شارپ IS، وزن برابر', 'SharpeTop10_EW_M', '0.05%', '1%'),
        ('بهترین ۲۰ خانه بر اساس CVaR در IS، وزن برابر', 'CVaRTop20_EW_M', '0.05%', '1%'),
        ('بهترین خانهٔ تکی بر اساس شارپ IS', 'BestSingle_Sharpe_M', '0.05%', '1%'),
    ]
    L.append('')
    L.append('| پرتفوی | بازده OOS ٪ (۰٫۰۵٪) | حداکثر افت ٪ | بدترین روز ٪ | بدترین ماه ٪ | ماه‌های منفی | PF | بازده OOS ٪ (۱٪) | افت ٪ (۱٪) | قبولی پراپ (۱٪) |')
    L.append('|---|---:|---:|---:|---:|---:|---:|---:|---:|---|')
    for lab, pf, r1, r2 in pers:
        a = g(pf, r1, 'OOS')
        b = g(pf, r2, 'OOS')
        if not a or not b:
            continue
        L.append(f'| {lab} | {fa(a["net_pct"])} | {fa(a["max_dd_pct"],3)} | {fa(a["worst_day_pct"],3)} | {fa(a["worst_month_pct"],3)} | {fa(a["losing_months"],0)} از {fa(a["months"],0)} | {fa(a["pf"])} | {fa(b["net_pct"])} | {fa(b["max_dd_pct"])} | {"قبول" if b["prop_pass"]=="True" else "رد"} |')
    flat = g('FlatRisk_all_102', '0.05% per trade (all 102 cells on one account)', 'full')
    flat_oos = g('FlatRisk_all_102', '0.05% per trade (all 102 cells on one account)', 'OOS')
    setA = g('Repo_SetA_quoted', '0.05% per trade (6 cells on one account)', 'full')
    setB = g('Repo_SetB_quoted', '0.05% per trade (6 cells on one account)', 'full')
    ewfull = g('EW_all_102', '0.05%', 'full')
    L.append('')
    L.append(f'- **مقایسه با ست‌های A/B ریپو:** ست A در ۵ سال با ریسک ۰٫۰۵٪ بازده {fa(setA["net_pct"])}٪ و افت {fa(setA["max_dd_pct"])}٪ داشت، ست B بازده {fa(setB["net_pct"])}٪ و افت {fa(setB["max_dd_pct"])}٪. پرتفوی وزن‌برابر ۱۰۲ خانه با همان ریسک هر واحد (۰٫۰۵٪ از سهم خودش) در ۵ سال {fa(ewfull["net_pct"])}٪ و افت {fa(ewfull["max_dd_pct"],3)}٪ داد؛ اگر همهٔ ۱۰۲ خانه روی یک حساب هر معامله ۰٫۰۵٪ ریسک کنند، OOS بازده {fa(flat_oos["net_pct"])}٪ با افت {fa(flat_oos["max_dd_pct"])}٪ و ۵ سال {fa(flat["net_pct"],0)}٪ با افت {fa(flat["max_dd_pct"])}٪. یعنی «همهٔ خانه‌ها با هم» در این بک‌تست از A/B خیلی بیشتر می‌دهد، ولی بخش بزرگ سود OOS از چند خانهٔ NY-box (NDXUSD/DAXEUR) می‌آید و افت هم چند برابر A/B است.')
    L.append('- **کدام وزن‌دهی بیشترین اثر را داشت:** Mean-CVaR با لامبدای ۰٫۰۵ (ریسک‌گریزی کم) بازده را بیشتر از همه بالا برد (OOS ۱٪: ۱۲۰٫۵۷٪ در برابر ۱۹٫۲۵٪ وزن‌برابر؛ ۰٫۰۵٪: ۴٫۱۰٪ در برابر ۰٫۸۹٪) ولی چون سقف ۰٫۳۴ روی ۵ خانه فعال می‌شود عملاً اهرم روی همان چند برندهٔ NY-box است. Mean-Variance با گاما ۱ بازده ۳۴٫۱۷٪ (۱٪) و افت ۲٫۱۸٪ داد. Mean-CVaR با لامبدای ۰٫۵ بدترین بازده را داشت (۷٫۲۳٪) چون روی خانه‌های کم‌نوسان و کم‌معامله (DSHUSD) می‌نشیند. **هیچ وزنی افت را کمتر از وزن‌برابر همهٔ خانه‌ها نکرد** (کمترین افت: وزن‌برابر ۰٫۷۸٪ در ۱٪؛ زیرمجموعهٔ ۲۰ خانهٔ کم‌ریسک افت ۰٫۸۶٪ و بازده ۳٫۲۶٪). زیرمجموعهٔ «بهترین ۱۰ شارپ» افت را کم نکرد (۲٫۳۱٪) و بازده را به ۴۰٫۰۴٪ رساند.')
    L.append('- **حکم صریح:** از این دو روش چیز واقعی و پایداری به مجموعهٔ ROBUST/PROMISING اضافه نمی‌شود. غربال IC تعداد زیادی سیگنال کوچک پیدا می‌کند (۶۵۰ آزمون از ۱۴۳۰ پس از BH) ولی وقتی به فیلتر معاملات تبدیل می‌شوند فقط ۸ ردیف در ۴ خانه از ۱٬۶۵۹ آزمون نوار کامل را رد می‌کند و همان‌ها هم با حذف نیمی از معاملات IS همراه‌اند و در چند خانهٔ معدود متمرکزند. بهینه‌سازی پرتفوی فقط وزن‌دهی مجدد همان خانه‌هاست: بازده را می‌توان بالا برد (Mean-Variance یا CVaR کم‌ریسک‌گریز) ولی به قیمت تمرکز و افت بیشتر؛ کم‌کردن افت نسبت به وزن‌برابر ساده اتفاق نیفتاد. پیام اصلی همان پیام گزارش‌های قبلی است: سود OOS از چند خانهٔ NY-box و رژیم ۲۰۲۴–۲۰۲۵ می‌آید، نه از یک لبهٔ پراکنده.')
    return '\n'.join(L)


def build():
    inv_t, master_t, inv_notes, inv = inventory_section()
    hz_t, sy_t, ic_top, feat_t, ic_stats = ic_section()
    fr_t, fp_t, fg_t, fl_stats = filter_section()
    oos005, oos1, flat_oos, full_t, hold_t, comp_rows = portfolio_section()

    txt = []
    A = txt.append
    A('# NVIDIA Repo Methods on All ROBUST and PROMISING Versions')
    A('')
    A('**Method adapted from two NVIDIA repos, not the repo code, applied to every ROBUST and PROMISING cell in this repository: (1) the closed-loop signal-discovery workflow from `quantitative-signal-discovery-agent` (feature library -> candidate signals -> mean Rank IC + p-value screen -> multiple-testing control -> filters tested OOS), and (2) the Mean-CVaR / Mean-Variance portfolio optimisation from `portfolio-optimization` (local scipy HiGHS LP / SLSQP, walk-forward rebalancing). Same data, costs, splits and gates as the repo reports.**')
    A('')
    A('## 0. Scope and honesty statement')
    A('')
    A('- **The two NVIDIA repos were not run.** `quantitative-signal-discovery-agent` is an NVIDIA GPU/AI blueprint that needs `NVIDIA_API_KEY`, an LLM endpoint and yfinance S&P 500 data; `portfolio-optimization` needs an NVIDIA GPU (H100), cuOpt and RAPIDS cuML. This environment has no GPU, no NVIDIA API key, no cuOpt and no RAPIDS. **No result below comes from repo code.** Each method was re-implemented in Python (`python/nvidia_methods/`) on the repo\'s own Dukascopy 1-minute data and stored trade lists: "method adapted from repo X, not the repo code".')
    A('- **What each adaptation keeps from the repo method:** the discovery repo\'s closed loop (a fixed catalogue of 26 features/operators, forward-return targets, mean Rank IC with p-values, accept/reject with a multiple-testing penalty, then translate accepted signals into trading rules and validate out of sample) without an LLM; the portfolio repo\'s two optimisation problems (Mean-CVaR as a linear programme over historical scenarios, Mean-Variance quadratic programme) with long-only weights summing to one, per-asset caps and walk-forward rebalancing.')
    A('- **Data and split:** Dukascopy 1-minute bid, 2021-01-01..2025-12-30, 11 symbols (NDXUSD, DJIUSD, SPXUSD, DAXEUR, EURUSD, XAUUSD, XAGUSD, BRNUSD, ETHUSD, LTCUSD, DSHUSD). IS 2021-01-01..2024-06-30, holdout 2024-07-01..2025-12-30. Costs (half spread per side, 4.20 USD/lot round turn on FX/metals, 0.015%/day swap, no commission on the rest) are already inside the stored trade `r` of every cell; no trade is re-simulated and no cost is added twice.')
    A('- **What is new:** only the feature catalogue and the weight vectors. The 102 cells keep their existing entries, exits, stops, targets and sizing rules.')
    A('')
    A('## 1. Inventory of ROBUST and PROMISING versions')
    A('')
    A(inv_t)
    A('')
    A('Master-list breakdown:')
    A('')
    A(master_t)
    A('')
    A('\n'.join(inv_notes))
    A('')
    A('## 2. Method 1a: closed-loop signal discovery - feature library and IC screen (IS only)')
    A('')
    A('**Feature/operator catalogue (26 features, all computed on 1-minute bars with data up to the close of bar t):**')
    A('')
    A('| Group | Features | Definition |')
    A('|---|---|---|')
    A('| Candle shape | `ibs`, `body_frac`, `upper_wick_frac`, `lower_wick_frac` | IBS = (close-low)/(high-low); body and wick fractions of the 1-minute bar |')
    A('| Location vs VWAP / range | `vwap_z`, `range_pos_60` | distance from the UTC-day cumulative typical-price VWAP in 1m ATR14 units; position of close in the trailing 60-bar high-low range |')
    A('| Volatility / activity | `atr_z_240`, `tick_z`, `spike_flag` | ATR14 z-score over 240 bars; active-minute count in the last 15 bars z-scored over 1440 bars (the data has no volume column, so tick-volume is proxied by active minutes); 1-bar return beyond 3 standard deviations of the last 240 bars |')
    A('| Oscillators | `rsi14`, `adx14` | RSI(14) and ADX(14) on 1-minute highs/lows/closes |')
    A('| Time | `tod_sin`, `tod_cos`, `dow` | UTC minute of day (sin/cos), UTC weekday |')
    A('| Daily / weekly levels | `gap_prev_close`, `gap_flag`, `dist_pdh`, `dist_pdl`, `dist_pwh`, `dist_pwl` | open vs previous UTC-day close in bps; gap flag (gap > 0.5 previous-day ATR); close vs previous day / previous week high / low in previous-day ATR units |')
    A('| Trend / momentum | `ema_slope`, `mom_1`, `mom_5`, `mom_15`, `mom_30`, `mom_60` | EMA20 10-bar slope in ATR units; return over k bars in ATR units |')
    A('')
    A('**IC design:** for the four fixed horizons (1, 5, 15, 30 bars) the Spearman Rank IC is computed on the 1-minute bars of each IS day, then averaged across days; the p-value is a two-sided t-test across days (days are the independent unit, so overlapping 1-minute bars do not inflate t). For `hold_to_close` the horizon is one observation per day (bar at one third of the day, return from that bar to the UTC-day close) and the IC is a Spearman across IS days: a per-bar rank IC against "remaining return to close" is mechanically -1 for price-level features and is not used. 1,430 tests in total (11 symbols x 26 features x 5 horizons). Acceptance: |IC| >= 0.02 and p <= 0.05, plus Benjamini-Hochberg (and Bonferroni as a check) over all tests.')
    A('')
    A(hz_t)
    A('')
    A(f'**Result:** {ic_stats["tests"]} tests, {ic_stats["finite"]} with a finite p-value ({ic_stats["n_nan"]} rows had fewer than 30 usable days and no test; features: {ic_stats["nan_desc"] or "none"}). |IC| >= 0.02: {ic_stats["n_ic"]}; p <= 0.05: {ic_stats["n_p"]}; nominal acceptance (|IC| >= 0.02 and p <= 0.05): {ic_stats["n_nom"]}; **after Benjamini-Hochberg q <= 0.05: {ic_stats["n_bh"]}**; Bonferroni: {ic_stats["n_bonf"]}. The largest |mean IC| is {ic_stats["max_ic"]:.3f}. The p-values are tiny because the t-test is across ~1,000 days with small day-to-day IC variance, so the |IC| >= 0.02 floor is the binding screen. Many accepted tests are the same economic signal: `dist_pdh`, `dist_pdl`, `dist_pwh`, `dist_pwl` are identical within a day (they differ only by a constant), and momentum/oscillator features are correlated. The closed loop therefore keeps them as separate candidates but they are not independent discoveries.')
    A('')
    A('Accepted tests per symbol:')
    A('')
    A(sy_t)
    A('')
    A('Top 15 tests by |mean Rank IC|:')
    A('')
    A(ic_top)
    A('')
    A('Accepted (BH) tests per feature:')
    A('')
    A(feat_t)
    A('')
    A('## 3. Method 1b: accepted features as filters - OOS test against the repo bar')
    A('')
    A('**Rule (nothing tuned on OOS):** for each cell, each accepted feature of its symbol (best horizon by |IC|), direction = sign of the IC, threshold = IS median of the feature at the cell\'s IS entry bars. A trade is kept if the feature, read on the last closed 1-minute bar at or before the entry timestamp, is in the favourable half of its IS entry distribution. The same threshold is then applied to the OOS trades.')
    A('')
    A('**Pass bar (same as the repo\'s filter-improvement bar):** at least 30 OOS trades; OOS net higher than the base cell; OOS PF not lower; OOS max DD not worse; OOS worst day not worse; 4-fold walk-forward (2022H1, 2022H2, 2023H1, 2023H2, fixed split of the repo six-indicator study) at least 3/4 positive; neighbour stability (the filter also beats the base OOS net at thresholds set at the IS 40th and 60th percentiles); bootstrap MC P12 not higher than base; and IS net not lower than base. MC P12 = share of 2,000 bootstrap resamples of the OOS trade list with max drawdown >= 12%.')
    A('')
    A(f'**Totals:** {fl_stats["n"]} filter tests on {fl_stats["cells_tested"]} cells. OOS net up: {fl_stats["up"]} rows; OOS net up with >= 30 OOS trades: {fl_stats["up30"]} rows on {fl_stats["cells_up30"]} cells; **rows that pass the full bar: {fl_stats["npass"]} on {len(fl_stats["cells_pass"])} cells.**')
    A('')
    A(fr_t)
    A('')
    A('**Filters that pass the full bar OOS:**')
    A('')
    A(fp_t)
    A('')
    A('**Largest OOS net gains among tests with >= 30 OOS trades (failed rows, to show why they fail):**')
    A('')
    A(fg_t)
    A('')
    A(f'**Reading:** the strongest filters are mean-reversion confirmations on the fast index cells: "do not enter when the short-term momentum is already against the setup" (`mom_30`, `mom_15`, `mom_5`, `rsi14` low-direction on AT-BREAKOUT_NDXUSD_1m; `dist_pdh` low-direction on MAref_NDXUSD_1m), "low EMA slope" on CLM_DAXEUR_15m and "small 1-bar momentum / bearish body" on TP_LTCUSD_15m_et. They roughly double or triple OOS net and cut drawdown in half, but almost always cut the trade count in about half and lower IS net (IS_NET_LOWER appears in {fl_stats["reasons"]["IS_NET_LOWER"]} rows of {fl_stats["n"]}; the IS filter was never part of the IC decision). In 4 cells out of 102 the improvement survives every check; the other {fl_stats["cells_tested"] - len(fl_stats["cells_pass"])} cells have no filter that passes.')
    A('')
    A('## 4. Method 2: Mean-CVaR and Mean-Variance portfolio over all 102 cells')
    A('')
    A('**Construction:** daily P&L series of each of the 102 used cells from its stored trade list (48,831 trades in total, 14,610 OOS; 1,756 dates with at least one trade; 1,235 IS-trading days and 521 OOS-trading days). A trade\'s daily P&L is `r x risk` in % of the cell\'s own equity: at risk 1% the series of every cell rebuilds the repo OOS net (median difference 0.000 pp; one outlier ORM_DAXEUR_5m, fixed 10-contract cell, +42.7 pp because its study adds `pnl/10000` instead of compounding). The 0.05% series is the 1% series x 0.05 (risk sizing is linear; costs scale with size; no leverage cap binds at these levels). Portfolio daily return = sum over cells of weight x cell daily return, compounded daily.')
    A('**Optimisers and constraints:** Mean-CVaR with the Rockafellar-Uryasev linear programme (HiGHS via `scipy.optimize.linprog`), CVaR at alpha = 0.95 on daily scenarios from the trailing window (up to 756 trading days, minimum 126), objective `max mean.w - lambda x CVaR` (lambda 0.5 base, lambda 0.05 as a return-seeking variant). Mean-Variance: `max mean.w - gamma/2 x w\'Cov w`, gamma = 1, SLSQP. Constraints for both: long-only, sum of weights = 1, per-cell cap 0.25 or 0.34, no leverage. Cells need at least 10 trading days with trades in the trailing window to be eligible. Rebalancing walk-forward monthly or quarterly on the first trading day of the month/quarter, using only data strictly before the rebalance date; first rebalance 2022-01 (48 monthly, 16 quarterly rebalances). The weights and the trailing windows use no OOS data.')
    A('**Risk convention:** "risk 1%" means each cell\'s own trade risks 1% of its sleeve; a cell with weight w therefore risks w x 1% of the portfolio per trade. "Flat risk, 0.05% per trade" is different: all 102 cells trade the same account, each trade risking 0.05% of it (weights sum to 102, not 1). That is the way the repo\'s portfolio Set A / Set B merged trades on one account, so it is the like-for-like comparison with those sets.')
    A('')
    A('### 4.1 OOS 2024-07-01..2025-12-30, risk 0.05% per sleeve (portfolio weights sum to 1)')
    A('')
    A(oos005)
    A('')
    A('### 4.2 OOS 2024-07-01..2025-12-30, risk 1% per sleeve')
    A('')
    A(oos1)
    A('')
    A('### 4.3 OOS with flat risk on one account (weights sum to 102)')
    A('')
    A(flat_oos)
    A('')
    A('### 4.4 Full period 2021-01..2025-12, risk 0.05% (and the repo portfolio sets, quoted)')
    A('')
    A(full_t)
    A('')
    A('### 4.5 Holdings diagnostics (from `weight_timeseries.csv`)')
    A('')
    A(hold_t)
    A('')
    A('**Reading of the portfolio results:**')
    A('- **Equal weight across all 102 cells** is the hardest baseline: OOS at 0.05% +0.89% (1%: +19.25%), max DD 0.039% (1%: 0.78%), one losing month of 18, PF 2.54. Diversification over 102 low-correlation cells keeps the drawdown very small.')
    A('- **Mean-CVaR at lambda 0.5** gives the lowest return (OOS 0.05%: +0.35% / +0.33%; 1%: +7.23% / +6.70%) and does **not** lower the drawdown below equal weight (0.047% vs 0.039% at 0.05%; 0.93% vs 0.78% at 1%). With a risk term that dominates the mean, the LP loads on the quietest, least-traded cells (Trend-Pullback DSHUSD 1m/15m get 0.19-0.29 of the book). Lowering the risk weight (lambda 0.05) turns it into a return maximiser: OOS 0.05% +3.57% (cap 0.25) and +4.10% (cap 0.34), 1% +99.9% / +120.6%, DD 0.34% / 0.38%, but it holds only 5-6 cells and the cap binds on the NY-box NDXUSD/DAXEUR cells (avg max weight 0.25/0.34). That is concentrated leverage on the same handful of winners, not a new edge.')
    A('- **Mean-Variance (gamma 1)** sits in between: OOS 0.05% +1.49% (cap 0.25), 1% +34.17%, DD 0.11% / 2.18%, about 20 cells held, cap binds on NYF_DAXEUR_5m and TP_DSHUSD_1m_et (avg max weight 0.23). Monthly and quarterly rebalancing differ by little (1%: 34.17% vs 31.78%); cap 0.25 vs 0.34 changes almost nothing for Mean-Variance (1%: 34.17% vs 33.28%) but raises the low-lambda CVaR books (1%: 99.9% vs 120.6%; 0.05%: 3.57% vs 4.10%) because the cap binds at 0.34 on the top cells.')
    A('- **Reduced subsets do not cut drawdown more than equal weight.** Top-10 by IS Sharpe (equal weight, monthly) has the highest OOS return after the low-lambda CVaR books (OOS 1%: +40.04%, 0.05%: +1.71%) with a higher DD (2.31% / 0.12%); Top-20 by IS CVaR has DD 0.86% / 0.043% and only +3.26% / +0.16% with 5 losing months of 18. The best single cell by IS Sharpe (reselecting monthly) gives +1.74% OOS at 1% with DD 2.89% and 8 losing months: single-cell selection on IS does not carry over.')
    A('- **Versus the repo portfolio Set A / Set B** (full period, 0.05% per trade on one account: Set A +32.15%, DD 1.15%, 14 losing months of 60, PF 1.546; Set B +36.47%, DD 0.70%, 11 losing months, PF 1.558): the flat-risk all-102 book gives OOS (18 months) +143.80% with DD 3.91%, worst day -1.15%, 1 losing month of 18, and full period +3,015% with DD 3.91%. On the equal-weight (sum of weights = 1) basis the 5-year numbers are +3.46% at 0.05% and +97.32% at 1% with DD 0.039% / 0.78% and 1 losing month of 60. So trading all cells together does beat A/B by a wide margin in this backtest, but with ~4x the drawdown at flat risk and with the OOS P&L concentrated in a few NY-box cells (top OOS contributors at 1% risk: NYF_NDXUSD_15m +116.7R, SIX_NDXUSD_15m +113.1R, ORM_DAXEUR_5m +93.1R, NYF_DAXEUR_5m +71.3R, SIX_DAXEUR_5m +70.2R). Treat the size of the number as a selection result (102 cells chosen from earlier IS searches), not a forecast.')
    A('- **Prop compliance:** every weighted portfolio passes the SGB loss rules (worst day > -5%, max DD < 12%) at both 0.05% and 1% risk because its per-trade account risk is w x 1%. The flat-risk all-102 book at 1% per trade fails at 1% (worst day -22.98%, DD 57.35%) and passes at 0.05% per trade (worst day -1.60%, DD 3.91%). At 0.05% the best returns are far below any 8%/10% stage target in 18 months except the concentrated low-lambda CVaR (+4.10%) and the flat-risk books; at 1% the concentrated books reach the target range only with multi-percent drawdowns and heavy concentration.')
    A('')
    A('## 5. Limitations')
    A('')
    A('- The two NVIDIA repos were not executed; these are local re-implementations of their methods. No LLM was used for hypothesis generation; the feature catalogue is fixed and hand-written, so the "closed loop" stops after one discovery -> filter -> OOS cycle, not an iterative agent loop.')
    A('- The 102 cells were themselves selected on earlier IS searches (tens of thousands of configurations in the underlying studies). The inventory and the daily P&L series inherit that selection; only the IC screen, the filter thresholds and the portfolio weights are new fits, and those use IS data only.')
    A('- Feature ICs are small (|IC| from 0.02 up to about 0.17). Overlapping features (`dist_*`, momentum family) are not independent tests; the BH count overstates the number of distinct signals.')
    A('- Filter thresholds are the IS median at the cell\'s entry bars (one fixed rule, no tuning). This deliberately removes half of the IS trades, which is why IS net falls in most rows; a rule chosen to keep more trades might do better on IS but would need its own selection.')
    A('- The portfolio walk-forward covers 2022-01..2025-12; the IS part of that walk-forward uses cells whose configuration was chosen with data through 2024-06, so only the OOS columns (2024-07..2025-12) are clean out-of-sample. The 0.05% series is the 1% series x 0.05; this assumes no leverage cap binds (true for these cells at 0.05%) and treats ORM_DAXEUR_5m like the others even though its stored P&L is a fixed 10-contract series.')
    A('- Flat-risk portfolios (weights sum to 102) are shown only for the comparison with Set A / Set B and are not a prop-account recommendation.')
    A('- Three Primitive Discovery cells are excluded (stale trade list); the three-classic filter-matrix variants without stored trade lists are not tested (see section 1).')
    A('')
    A(persian_summary(inv_notes, ic_stats, fl_stats, comp_rows))
    A('')
    A('## Appendix: output files')
    A('')
    A('- `results/nvidia_methods/inventory.csv`: all 105 ROBUST/PROMISING cells with source, gate, config, reported vs rebuilt OOS net and the `used` flag.')
    A('- `results/nvidia_methods/feature_ic.csv`: all 1,430 feature x horizon tests per symbol (mean daily Rank IC, t, p, BH q, Bonferroni p, n days, accepted flags).')
    A('- `results/nvidia_methods/filter_results_oos.csv`: all 1,659 filter tests with base vs filtered IS/OOS metrics, WF folds, neighbour check, MC P12 and pass/fail reasons.')
    A('- `results/nvidia_methods/weight_timeseries.csv`: every nonzero weight at every rebalance date for each optimised portfolio.')
    A('- `results/nvidia_methods/portfolio_comparison.csv`: every portfolio at 1% and 0.05%, IS / OOS / full, plus the quoted repo Sets A and B.')
    A('- `results/nvidia_methods/_state/`: resumable state (inventory, per-symbol IC results, filter summary, cell trade cache, portfolio summary).')
    A('')
    path = REPORT
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(txt) + '\n')
    return path


def compact():
    """Rewrite the delivered CSVs in compact rounded form (same data, fewer
    bytes) and write the manifest."""
    import io
    # 1. feature_ic.csv
    rows = rdf('feature_ic.csv')
    cols = ['symbol', 'feature', 'horizon', 'method', 'mean_ic', 't', 'p', 'q_bh', 'p_bonf',
            'n_days', 'ic_pos_pct', 'accepted_ic', 'accepted_p', 'accepted_nominal',
            'accepted_bh', 'accepted_bonf']
    with open(os.path.join(OUT, 'feature_ic.csv'), 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            w.writerow([r['symbol'], r['feature'], r['horizon'], r['method'],
                        f'{fv(r["mean_ic"]):.5f}' if r['mean_ic'] not in ('', None) else '',
                        f'{fv(r["t"]):.2f}' if r['t'] not in ('', None) else '',
                        f'{fv(r["p"]):.3g}' if r['p'] not in ('', None) else '',
                        f'{fv(r["q_bh"]):.3g}' if r.get('q_bh') not in ('', None) else '',
                        f'{fv(r["p_bonf"]):.3g}' if r.get('p_bonf') not in ('', None) else '',
                        r['n_days'],
                        f'{fv(r["ic_pos_pct"]):.1f}' if r.get('ic_pos_pct') not in ('', None) else '',
                        r['accepted_ic'], r['accepted_p'], r['accepted_nominal'],
                        r['accepted_bh'], r['accepted_bonf']])
    # 2. filter_results_oos.csv
    rows = rdf('filter_results_oos.csv')
    keep = [('cell_id', 'cell_id'), ('study', 'study'), ('gate', 'gate'), ('symbol', 'symbol'),
            ('tf', 'tf'), ('feature', 'feature'), ('horizon', 'horizon'), ('direction', 'direction'),
            ('mean_ic', '3'), ('q_bh', '2g'), ('base_is_trades', '0'), ('base_is_net', '1'),
            ('base_oos_trades', '0'), ('base_oos_net', '1'), ('base_oos_pf', '2'),
            ('base_oos_dd', '1'), ('base_oos_wd', '2'), ('base_wf', '0'), ('base_mc_p12', '3'),
            ('filt_is_trades', '0'), ('filt_is_net', '1'), ('filt_oos_trades', '0'),
            ('filt_oos_net', '1'), ('filt_oos_pf', '2'), ('filt_oos_dd', '1'),
            ('filt_oos_wd', '2'), ('wf_positive_folds', '0'), ('neighbour_ok', 's'),
            ('mc_p12_filt', '3'), ('pass_bar', 's'), ('fail_reasons', 's')]
    with open(os.path.join(OUT, 'filter_results_oos.csv'), 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow([k for k, _ in keep])
        for r in rows:
            out = []
            for k, fmt in keep:
                v = r.get(k, '')
                if fmt in ('s', 'cell_id', 'study', 'gate', 'symbol', 'tf', 'feature', 'horizon', 'direction'):
                    out.append(v)
                elif fmt.endswith('g'):
                    out.append(f'{fv(v):.2g}' if v not in ('', None) else '')
                else:
                    d = int(fmt)
                    out.append(f'{fv(v):.{d}f}' if v not in ('', None) else '')
            w.writerow(out)
    # 3. weight_timeseries.csv (round weight to 4 dp; drop zero rows)
    rows = rdf('weight_timeseries.csv')
    with open(os.path.join(OUT, 'weight_timeseries.csv'), 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['rebalance_date', 'portfolio', 'cap', 'cell_id', 'weight'])
        for r in rows:
            wt = round(fv(r['weight'], 0), 4)
            if wt <= 0:
                continue
            w.writerow([r['rebalance_date'], r['portfolio'], r['cap'], r['cell_id'], f'{wt:.4f}'])
    # 4. portfolio_comparison.csv: round floats to 3 dp
    rows = rdf('portfolio_comparison.csv')
    cols = list(rows[0].keys())
    for r in rows:
        for k in ('net_pct', 'max_dd_pct', 'worst_day_pct', 'worst_month_pct', 'best_month_pct', 'pf'):
            if r.get(k) not in ('', None):
                r[k] = f'{fv(r[k]):.3f}'
    with open(os.path.join(OUT, 'portfolio_comparison.csv'), 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(k, '') for k in cols])


if __name__ == '__main__':
    p = build()
    print('report written', p, os.path.getsize(p), 'bytes')
    compact()
    for fn in ['inventory.csv', 'feature_ic.csv', 'filter_results_oos.csv', 'weight_timeseries.csv',
               'portfolio_comparison.csv']:
        print(fn, os.path.getsize(os.path.join(OUT, fn)), 'bytes')
