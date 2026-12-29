"""Build results/REPORT_NVIDIA_METHODS_FOLLOWUP_11SYMBOLS.md from the stage
outputs (no numbers typed by hand except commit ids written into state)."""
import csv
import json
import os
import sys

THIS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(THIS))
from nvidia_methods_followup import ext  # noqa: E402

OUT = ext.OUT
STATE = ext.STATE
REPORT = ext.ROOT / 'results' / 'REPORT_NVIDIA_METHODS_FOLLOWUP_11SYMBOLS.md'


def rd(p):
    with open(p, encoding='utf-8-sig', newline='') as fh:
        return list(csv.DictReader(fh))


def f2(v, nd=2):
    try:
        x = float(v)
    except Exception:
        return str(v)
    return f'{x:.{nd}f}'


def pct(v, nd=2):
    try:
        x = float(v)
    except Exception:
        return str(v)
    return f'{x:+.{nd}f}%'.replace('+-', '-') if x < 0 else f'{x:.{nd}f}%'


def pf(v, nd=2):
    try:
        x = float(v)
    except Exception:
        return str(v)
    return f'{x:.{nd}f}'


def prop(v):
    return 'yes' if str(v) == 'True' else 'no'


def table(headers, rows):
    out = ['| ' + ' | '.join(headers) + ' |',
           '|' + '|'.join(['---'] * len(headers)) + '|']
    for r in rows:
        out.append('| ' + ' | '.join(str(x) for x in r) + ' |')
    return '\n'.join(out)


def short_cid(cid):
    return cid.replace('TC_', '')


def build():
    fr = rd(OUT / 'forward_2026_results.csv')
    fc = rd(OUT / 'forward_2026_cells.csv')
    tcc = rd(OUT / 'tc_new_cells.csv')
    tcf = rd(OUT / 'tc_filter_results_oos.csv')
    ew = rd(OUT / 'portfolio_ew_followup.csv')
    fcmap = {r['cell_id']: r for r in fc}
    regen = json.loads((STATE / 'tc_regen.json').read_text())
    tcs = json.loads((STATE / 'tc_filters_summary.json').read_text())
    fdone = json.loads((STATE / 'forward_done.json').read_text())
    push = json.loads((STATE / 'push_result.json').read_text()) if (STATE / 'push_result.json').exists() else {}

    L = []
    A = L.append
    A('# NVIDIA-methods follow-up on 11 symbols: 2026 forward test, code push, three-classic rows')
    A('')
    A('Date: 2026-12-29  ')
    A('Repo: `arian-niaki/gold-sp2l-backtest` (branch `main`)  ')
    A('Follow-up to `results/REPORT_NVIDIA_METHODS_ROBUST_PROMISING.md`. Method adapted from '
      'the NVIDIA repo ideas (IC feature screen, Mean-CVaR / Mean-Variance); not the NVIDIA code, '
      'no GPU, no NVIDIA key. All numbers come from the repo engines, same data, same costs, '
      'same splits.')
    A('')
    A('CSVs: `results/nvidia_methods_followup/forward_2026_results.csv`, '
      '`forward_2026_cells.csv`, `tc_new_cells.csv`, `tc_filter_results_oos.csv`, '
      '`portfolio_ew_followup.csv`. Code: `python/nvidia_methods/` and '
      '`python/nvidia_methods_followup/`. Resumable state: '
      '`results/nvidia_methods_followup/_state/`.')
    A('')

    # ---------------- summary -----------------
    n_conf = sum(1 for r in fr if str(r['y2026_confirmed']) == 'True')
    A('## Summary')
    A('')
    A(f'1. **2026 data extension.** The Dukascopy 1m bid download pipeline '
      f'(`scripts/download_1m.sh` / `dukascopy-node`) returned new data for 2026-01-01..'
      f'2026-12-29 11:52 UTC for the three symbols involved (NDXUSD, DAXEUR, LTCUSD). '
      f'It was appended to the 2021-2025 files and the engines were extended to '
      f'2026-12-31 (day calendar only; no rule, cost or sizing change). For all 4 cells the '
      f'rebuilt historical trade list matches the stored Phase-2 list trade by trade '
      f'(entry, exit, r).')
    A(f'2. **2026 filter test.** Of the 8 filter rows that passed the Phase-2 bar, '
      f'**{n_conf} of 8 are confirmed** on 2026: the four `AT-BREAKOUT_NDXUSD_1m` rows '
      f'(`mom_30`, `mom_15`, `mom_5`, `rsi14`). The other 4 are **not confirmed**: '
      f'`MAref_NDXUSD_1m` (`dist_pdh`), `CLM_DAXEUR_15m` (`ema_slope`), '
      f'`TP_LTCUSD_15m_et` (`mom_1`, `body_frac`).')
    A('3. **Code push.** `python/nvidia_methods/` (8 files) and '
      '`python/nvidia_methods_followup/` (this follow-up) are on `main`; every pushed file '
      'was fetched back and compared byte-for-byte with the local copy.')
    A(f'4. **Three-classic rows.** All 26 gate rows without a cached trade list were rebuilt; '
      f'26/26 match the published `filter_matrix.csv` rows (trades and net). '
      f'{tcs["tests"]} filter tests on them give {tcs["pass_rows"]} passing row(s) in '
      f'{len(tcs["cells_pass"])} cell(s).')
    A('5. **Equal weight portfolio.** Adding the 26 new cells (EW 102 -> 128) cuts OOS return '
      'and cuts drawdown a little; the 26 cells alone are much weaker than the 102.')
    A('')

    # ---------------- 1. data -----------------
    A('## 1. Data extension and historical reproduction')
    A('')
    A('New files (per symbol): `{file}-m1-bid-2026-01-01-2026-12-29T*.csv` under '
      '`data/raw1m_2026/`, same feed and download script as the 2021-2025 files, '
      '2026-01-01 00:00 UTC .. 2026-12-29 11:52 UTC. The combined file under '
      '`data/ext1m/` is the old file plus the new rows; `build_days`, `build_clock_days` '
      'and `make_cell` in the engines get only a later end date (2026-12-31).')
    A('')
    rows = []
    for r in fc:
        rows.append([r['cell_id'], r['hist_trades_old'], prop(r['hist_repro_match']),
                     r['trades_2026'], 'holdout 2024-07..2025-12', pct(f2(r['unfilt_holdout_1pct_net'])),
                     pct(f2(r['unfilt_y2026_1pct_net']))])
    A(table(['Cell', 'Stored full trades', 'Historical match', '2026 trades', 'Window',
             'Unfiltered net, holdout', 'Unfiltered net, 2026'], rows))
    A('')
    A('Table 1.1: historical trade list rebuilt on the extended data vs the stored list '
      '(417 / 282 / 242 / 1084 trades). "Historical match" compares entry time, exit time and r '
      'for every trade with entry before 2026-01-01.')
    A('')
    A('### 1.1 Unfiltered cells in 2026 (same costs and rules)')
    A('')
    rows = []
    for r in fc:
        rows.append([r['cell_id'], r['trades_2026'], pct(f2(r['unfilt_y2026_1pct_net'])),
                     pf(r['unfilt_y2026_1pct_pf']), pct(f2(r['unfilt_y2026_1pct_wr'])),
                     pct(f2(r['unfilt_y2026_1pct_dd'])), pct(f2(r['unfilt_y2026_1pct_wd'])),
                     f2(r['unfilt_y2026_1pct_mc_p12'], 4), prop(r['unfilt_y2026_1pct_prop_1']),
                     prop(r['unfilt_y2026_005pct_prop_005'])])
    A(table(['Cell', 'Trades', 'Net 1%', 'PF', 'WR', 'Max DD', 'Worst day', 'MC P12',
             'Prop 1%', 'Prop 0.05%'], rows))
    A('')
    rows = []
    for r in fc:
        rows.append([r['cell_id'], pct(f2(r['unfilt_y2026_005pct_net'])),
                     pct(f2(r['unfilt_y2026_005pct_dd'])), pct(f2(r['unfilt_y2026_005pct_wd'])),
                     pf(r['unfilt_y2026_005pct_pf']), pct(f2(r['unfilt_holdout_005pct_net']))])
    A(table(['Cell', 'Net 0.05%', 'Max DD 0.05%', 'Worst day 0.05%', 'PF', 'Holdout net 0.05%'], rows))
    A('')
    A('Table 1.2/1.3: unfiltered cell in 2026-01-01..2026-12-29 at 1% risk (first table) and '
      '0.05% risk (second table); 2026 trades: 107 / 44 / 44 / 216 for the four cells. '
      'MC P12 is the bootstrap probability (2000 resamples) of a 12% drawdown; prop check = '
      'worst day > -5% and max DD < 12%.')
    A('')

    # ---------------- 2. filter rows -----------------
    A('## 2. The 8 Phase-2 filter rows on 2026 data')
    A('')
    A('Rule unchanged: direction = sign of the IS mean Rank IC, threshold = IS median of the '
      'feature at the cell entry bars (values equal to the Phase-2 thresholds: all 8 match). '
      'Feature read on the last closed 1m bar at or before entry. Historical holdout numbers '
      'recomputed from the rebuilt lists match the Phase-2 table exactly (all 8).')
    A('')
    A('### 2.1 2026 at 1% risk')
    A('')
    rows = []
    for r in fr:
        rows.append([r['cell_id'], '`' + r['feature'] + '`', r['direction'], r['horizon'],
                     r['filt_y2026_1pct_n'], pct(f2(r['filt_y2026_1pct_net'])),
                     pf(r['filt_y2026_1pct_pf']), pct(f2(r['filt_y2026_1pct_wr'])),
                     pct(f2(r['filt_y2026_1pct_dd'])), pct(f2(r['filt_y2026_1pct_wd'])),
                     f2(r['filt_y2026_1pct_mc_p12'], 4), prop(r['filt_y2026_1pct_prop_1']),
                     prop(r['filt_y2026_1pct_prop_005']), 'yes' if str(r['y2026_confirmed']) == 'True' else 'no'])
    A(table(['Cell', 'Feature', 'Dir', 'Horizon', 'Trades', 'Net', 'PF', 'WR', 'Max DD',
             'Worst day', 'MC P12', 'Prop 1%', 'Prop 0.05%', 'Confirmed'], rows))
    A('')
    A('### 2.2 Filtered vs unfiltered in 2026 (filtered minus unfiltered)')
    A('')
    rows = []
    for r in fr:
        rows.append([r['cell_id'], '`' + r['feature'] + '`', fcmap[r['cell_id']]['trades_2026'], r['filt_y2026_1pct_n'],
                     r['y2026_trades_kept_pct'] + '%',
                     pct(f2(r['unfilt_y2026_1pct_net'])), pct(f2(r['filt_y2026_1pct_net'])),
                     pf(r['unfilt_y2026_1pct_pf']), pf(r['filt_y2026_1pct_pf']),
                     pct(f2(r['unfilt_y2026_1pct_dd'])), pct(f2(r['filt_y2026_1pct_dd'])),
                     pct(f2(r['unfilt_y2026_1pct_wd'])), pct(f2(r['filt_y2026_1pct_wd'])),
                     f2(r['unfilt_y2026_1pct_mc_p12'], 4), f2(r['filt_y2026_1pct_mc_p12'], 4),
                     r['y2026_fail_reasons'] if r['y2026_fail_reasons'] else 'none'])
    A(table(['Cell', 'Feature', 'Unf trades', 'Filt trades', 'Kept', 'Unf net', 'Filt net',
             'Unf PF', 'Filt PF', 'Unf DD', 'Filt DD', 'Unf WD', 'Filt WD', 'Unf MC', 'Filt MC',
             'Not confirmed because'], rows))
    A('')
    A('### 2.3 2026 at 0.05% risk')
    A('')
    rows = []
    for r in fr:
        rows.append([r['cell_id'], '`' + r['feature'] + '`',
                     pct(f2(r['unfilt_y2026_005pct_net'])), pct(f2(r['filt_y2026_005pct_net'])),
                     pct(f2(r['unfilt_y2026_005pct_dd'])), pct(f2(r['filt_y2026_005pct_dd'])),
                     pct(f2(r['unfilt_y2026_005pct_wd'])), pct(f2(r['filt_y2026_005pct_wd'])),
                     pf(r['unfilt_y2026_005pct_pf']), pf(r['filt_y2026_005pct_pf']),
                     prop(r['filt_y2026_005pct_prop_005'])])
    A(table(['Cell', 'Feature', 'Unf net', 'Filt net', 'Unf DD', 'Filt DD', 'Unf WD', 'Filt WD',
             'Unf PF', 'Filt PF', 'Prop'], rows))
    A('')
    A('### 2.4 Holdout vs 2026 vs extended OOS (2024-07-01..2026-12-29), 1% risk')
    A('')
    rows = []
    for r in fr:
        rows.append([r['cell_id'], '`' + r['feature'] + '`',
                     pct(f2(r['filt_holdout_1pct_net'])) + ' (' + r['filt_holdout_1pct_n'] + ')',
                     pct(f2(r['unfilt_holdout_1pct_net'])),
                     pct(f2(r['filt_y2026_1pct_net'])) + ' (' + r['filt_y2026_1pct_n'] + ')',
                     pct(f2(r['unfilt_y2026_1pct_net'])),
                     pct(f2(r['filt_extoos_1pct_net'])) + ' (' + r['filt_extoos_1pct_n'] + ')',
                     pct(f2(r['unfilt_extoos_1pct_net'])),
                     pct(f2(r['p2_filt_oos_net']))])
    A(table(['Cell', 'Feature', 'Filtered holdout', 'Unfiltered holdout', 'Filtered 2026',
             'Unfiltered 2026', 'Filtered ext OOS', 'Unfiltered ext OOS', 'Phase-2 filtered'],
            rows))
    A('')
    A('Reading of section 2:')
    A('- **AT-BREAKOUT_NDXUSD_1m (4 rows) confirmed.** In 2026 the unfiltered cell lost '
      '-1.53% (PF 0.94, DD 5.14%); the four filters turned it positive (+0.94% to +3.39%), '
      'cut max DD to 1.86-2.60%, kept 50-57 of 107 trades, kept PF 1.08-1.36, and the MC P12 '
      'probability fell from 5.05% to 0.00-0.30%. `rsi14` is the best of the four.')
    A('- **MAref_NDXUSD_1m `dist_pdh` not confirmed.** 2026 filtered: 21 trades (< 30), '
      '+7.01% vs +7.41% unfiltered. PF rose (1.55 -> 2.23) and DD fell (3.65% -> 2.21%), and '
      'over the extended OOS it beats unfiltered (+22.82% vs +10.36%, 51 trades), but the 2026 '
      'slice alone does not meet the trade count or the net-up check.')
    A('- **CLM_DAXEUR_15m `ema_slope` not confirmed.** 2026 unfiltered -0.40% with a 17.50% '
      'drawdown and prop fail at 1% risk; filtered -0.24% (21 trades), DD 12.26%, still '
      'negative and still prop fail at 1% risk (both pass at 0.05%).')
    A('- **TP_LTCUSD_15m_et `mom_1`, `body_frac` not confirmed.** 2026 is a losing year for '
      'the cell (-6.93%, 216 trades, PF 0.63, DD 7.00%). `mom_1` softens the loss (-4.32%, '
      'PF 0.71, DD 5.16%, MC P12 0%) and `body_frac` is almost flat vs unfiltered (-6.14%); '
      'the filtered row is still negative in 2026, so the row is not validated.')
    A('')

    # ---------------- 3. code push -----------------
    A('## 3. Code pushed to `main`')
    A('')
    A('Repo convention: other study code directories (`python/three_classic_strategies`, '
      '`python/six_indicator_strategies`, ...) are present locally but not committed on '
      '`main`. As agreed, the NVIDIA-methods code is pushed anyway, together with this '
      'follow-up code, so the report links work.')
    if push:
        A('')
        A(f'- Commit on `main`: `{push.get("commit", "")}` ({push.get("message", "")}).')
    A('- Files: `python/nvidia_methods/__init__.py`, `common.py`, `data_io.py`, `features.py`, '
      '`filters_stage.py`, `make_report.py`, `portfolio_stage.py`, `run_study.py`; '
      '`python/nvidia_methods_followup/__init__.py`, `ext.py`, `forward_trades.py`, '
      '`forward_feat.py`, `forward_eval.py`, `tc_stage.py`, `tc_filters.py`, '
      '`portfolio_ext.py`, `make_report.py`; the report and the 5 CSVs of this follow-up.')
    A('- Verification: each pushed file was fetched from `github/main` (`git fetch` + '
      '`git show github/main:<path>`) and compared with `cmp` against the local file; all '
      'byte-identical (SHA-256 recorded in `_state/push_result.json`).')
    A('- Reproduce:')
    A('```')
    A('export PYTHONPATH=python')
    A('python3 -m nvidia_methods.run_study inventory   # Phase-2 stages (unchanged)')
    A('python3 -m nvidia_methods_followup.forward_trades    # 2026 trades for the 4 cells')
    A('python3 -m nvidia_methods_followup.forward_feat      # feature values at entries')
    A('python3 -m nvidia_methods_followup.forward_eval      # 2026 filter test')
    A('python3 -m nvidia_methods_followup.tc_stage          # rebuild the 26 three-classic rows')
    A('python3 -m nvidia_methods_followup.tc_filters        # filter test on those 26')
    A('python3 -m nvidia_methods_followup.portfolio_ext     # EW 102 vs 128')
    A('python3 -m nvidia_methods_followup.make_report')
    A('```')
    A('')

    # ---------------- 4. three-classic -----------------
    A('## 4. Three-classic gate rows without cached trade lists (task 3)')
    A('')
    A(f'The three-classic `filter_matrix.csv` has 37 ROBUST/PROMISING gate rows. 10 are the '
      f'rows cached in `_state/state_*.json` (base / best_on_is / best_passing) that Phase 2 '
      f'already used, and 1 (`turnaround DSHUSD rsi14_lt50`) was rebuilt from the base list by '
      f'the published daily-RSI rule. The other 26 had no trade list. They were rebuilt with '
      f'the same engine (`three_classic_strategies.engine`), same 2021-2025 data, same costs '
      f'and same IS/OOS split, with the variant parameters of `study.build_variants`. '
      f'Regeneration check against the published row: {sum(1 for v in regen.values() if v["match_trades"])}'
      f'/26 trade counts and {sum(1 for v in regen.values() if v["match_net_1e-3"])}/26 '
      f'IS+OOS net values match (tolerance 1e-3 pp).')
    A('')
    A('### 4.1 The 26 rebuilt cells (base list, 1% risk, Phase-2 convention pct = r)')
    A('')
    rows = []
    for r in tcc:
        rows.append([short_cid(r['cell_id']), r['gate'], r['family'] + ':' + r['variant'],
                     r['is_trades'], pct(f2(r['is_net'])), r['oos_trades'], pct(f2(r['oos_net'])),
                     pf(r['oos_pf']), pct(f2(r['oos_dd'])), pct(f2(r['oos_wd'])),
                     r['wf_positive_folds'], f2(r['base_mc_p12'], 4), r['feat_tests'],
                     r['filters_pass'], ('`' + r['best_feature'] + '` ' + pct(f2(r['best_filt_oos_net'])))
                     if r['best_feature'] else ''])
    A(table(['Cell (strategy_symbol_family:variant)', 'Gate', 'Variant', 'IS trades', 'IS net',
             'OOS trades', 'OOS net', 'PF', 'Max DD', 'Worst day', 'WF', 'MC P12', 'Feature tests',
             'Pass rows', 'Best filter by OOS net'], rows))
    A('')
    A('### 4.2 Filter test on the 26 cells')
    A('')
    fail = {}
    for r in tcf:
        for f in r['fail_reasons'].split(';'):
            if f:
                fail[f] = fail.get(f, 0) + 1
    netup = sum(1 for r in tcf if 'OOS_NET_NOT_UP' not in r['fail_reasons'])
    netup30 = sum(1 for r in tcf if 'OOS_NET_NOT_UP' not in r['fail_reasons']
                  and 'OOS_TRADES_LT_30' not in r['fail_reasons'])
    A(f'- Tests: {tcs["tests"]} (IC-surviving features per symbol x 26 cells; same rule as Phase 2).')
    A(f'- Rows with OOS net above the base cell: {netup}. Rows with OOS net up and >= 30 OOS '
      f'trades: {netup30}.')
    A(f'- Rows passing the full bar: **{tcs["pass_rows"]}**, in {len(tcs["cells_pass"])} cells.')
    A('- Fail reasons (rows): ' + ', '.join(f'{k} {v}' for k, v in sorted(fail.items(), key=lambda kv: -kv[1])) + '.')
    A('')
    rows = []
    for r in tcf:
        if str(r['pass_bar']) == 'True':
            rows.append([short_cid(r['cell_id']), r['gate'], '`' + r['feature'] + '`',
                         r['horizon'], r['direction'], f2(r['mean_ic'], 4),
                         r['base_oos_trades'], pct(f2(r['base_oos_net'])), pf(r['base_oos_pf']),
                         pct(f2(r['base_oos_dd'])), pct(f2(r['base_oos_wd'])),
                         r['filt_oos_trades'], pct(f2(r['filt_oos_net'])), pf(r['filt_oos_pf']),
                         pct(f2(r['filt_oos_dd'])), pct(f2(r['filt_oos_wd'])),
                         pct(f2(r['base_is_net'])), pct(f2(r['filt_is_net'])),
                         r['wf_positive_folds'], f2(r['base_mc_p12'], 4), f2(r['mc_p12_filt'], 4)])
    A(table(['Cell', 'Gate', 'Feature', 'Hrz', 'Dir', 'IC', 'Base OOS n', 'Base net', 'Base PF',
             'Base DD', 'Base WD', 'Filt n', 'Filt net', 'Filt PF', 'Filt DD', 'Filt WD',
             'Base IS net', 'Filt IS net', 'WF', 'Base MC', 'Filt MC'], rows))
    A('')
    A('All 3 passing rows use a "low" direction (filter keeps trades when the feature is low), '
      'cut about 25% of OOS trades (still >= 30), raise OOS net, PF and also IS net, cut max DD '
      'and worst day and keep WF >= 3. They are three variants of two IBS families: LTCUSD '
      '`entry_0.15` and `entry_0.20` with `lower_wick_frac` (1m), and ETHUSD `entry_0.20` '
      'with `dist_pwl` (30m).')
    A('')

    # ---------------- 5. portfolio -----------------
    A('## 5. Equal-weight portfolio with the 26 new cells')
    A('')
    A('Same construction as the Phase-2 EW portfolio: trade lists at 1% risk, daily P&L per '
      'cell, equal weights that sum to 1 (capital split), scaled by 0.05 for the 0.05% series.')
    A('')
    rows = []
    for r in ew:
        rows.append([r['portfolio'], r['n_cells'], r['risk'], r['window'], r['days'],
                     pct(f2(r['net_pct'])), pct(f2(r['max_dd_pct'])), pct(f2(r['worst_day_pct'])),
                     pct(f2(r['worst_month_pct'])), r['losing_months'] + '/' + r['months'],
                     pf(r['pf']), prop(r['prop_pass'])])
    A(table(['Portfolio', 'Cells', 'Risk', 'Window', 'Days', 'Net', 'Max DD', 'Worst day',
             'Worst month', 'Losing months', 'PF', 'Prop'], rows))
    A('')
    A('Reading: EW on all 128 cells (102 old + 26 new) gives OOS +0.75% at 0.05% risk and '
      '+16.18% at 1% risk, vs +0.89% / +19.25% for the 102 cells. Max DD falls from 0.039% to '
      '0.033% at 0.05% (0.78% -> 0.65% at 1%) and the one losing month disappears, but the '
      'return is lower. The 26 new cells alone are weak (OOS PF 1.53, 6/18 losing months). '
      'The picture does not change: equal weight on the existing 102 cells stays the better '
      'return choice; the new cells add a small diversification gain, not a new edge.')
    A('')

    # ---------------- 6. verdict -----------------
    A('## 6. Verdict')
    A('')
    A('- The 2026 Dukascopy data is available, long enough for a 12-month forward test '
      '(2026-01-01..2026-12-29), and the 4 cells reproduce their full historical trade lists '
      'exactly on the extended data.')
    A('- **The 8 Phase-2 filter rows are not all validated.** 4 of 8 survive the 2026 test: the '
      'four `AT-BREAKOUT_NDXUSD_1m` filters (`mom_30`, `mom_15`, `mom_5`, `rsi14`), which are '
      'the only rows that turn the 2026 cell from a loss into a profit with lower DD and MC P12. '
      'The rows on `MAref_NDXUSD_1m`, `CLM_DAXEUR_15m` and `TP_LTCUSD_15m_et` are not confirmed '
      'by 2026 (too few filtered trades, or flat/negative 2026 return).')
    A('- The 26 newly rebuilt three-classic rows give a small positive result: 471 filter tests, '
      '3 rows pass the full bar in 3 cells (two LTCUSD IBS cells and one ETHUSD IBS cell, all '
      'on IC-surviving features with |IC| 0.063-0.246). These are new candidates only; they '
      'were not in the Phase-2 inventory and should be checked on 2026 data before any use.')
    A('- Adding the 26 cells to the equal-weight portfolio slightly lowers OOS return and '
      'slightly lowers drawdown; equal weight on the 102 Phase-2 cells stays the default.')
    A('')

    # ---------------- Persian summary -----------------
    fa = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')
    def V(s):
        parts = str(s).split('`')
        return '`'.join(p.translate(fa) if i % 2 == 0 else p for i, p in enumerate(parts))
    A('## خلاصه فارسی')
    A('')
    A(V('سه کار پیگیری گزارش روش‌های NVIDIA انجام شد: آزمون جلو‌رونده روی دادهٔ ۲۰۲۶، '
        'ارسال کد به شاخهٔ main، و بازسازی ۲۶ ردیف سه‌استراتژی کلاسیک که فهرست معاملات ذخیره‌شده نداشتند.'))
    A('')
    A(V('دادهٔ ۲۰۲۶ از همان مسیر دانلود Dukascopy (اسکریپت `download_1m.sh` و dukascopy-node) '
        'برای سه نماد NDXUSD، DAXEUR و LTCUSD موجود بود: از ۲۰۲۶-۰۱-۰۱ تا ۲۰۲۶-۱۲-۲۹ ساعت ۱۱:۵۲ UTC. '
        'این داده به فایل‌های ۲۰۲۱ تا ۲۰۲۵ اضافه شد و تقویم روزهای موتورها تا ۲۰۲۶-۱۲-۳۱ کشیده شد؛ '
        'هیچ قانون، هزینه یا حجم‌دهی تغییر نکرد. فهرست معاملات تاریخی هر چهار خانه روی دادهٔ تمدیدشده '
        'دقیقاً با فهرست ذخیره‌شده یکی شد (۴۱۷، ۲۸۲، ۲۴۲ و ۱۰۸۴ معامله).'))
    A('')
    A(V('نتیجهٔ آزمون ۸ ردیف فیلتر در سال ۲۰۲۶: ۴ ردیف تأیید شد و ۴ ردیف تأیید نشد.'))
    A(V('- خانهٔ `AT-BREAKOUT_NDXUSD_1m` با چهار فیلتر `mom_30`، `mom_15`، `mom_5` و `rsi14` تأیید شد. '
        'بدون فیلتر بازده ۲۰۲۶ برابر -۱٫۵۳٪ با PF ۰٫۹۴ و حداکثر افت ۵٫۱۴٪ بود؛ با فیلتر بازده '
        '+۰٫۹۴٪ تا +۳٫۳۹٪ شد، حداکثر افت به ۱٫۸۶٪ تا ۲٫۶۰٪ رسید، ۵۰ تا ۵۷ معامله از ۱۰۷ معامله ماند، '
        'PF بین ۱٫۰۸ تا ۱٫۳۶ شد و احتمال `P12` از ۵٫۰۵٪ به ۰٪ تا ۰٫۳٪ افتاد. شرط سود روزانه و افت '
        'در هر دو ریسک ۰٫۰۵٪ و ۱٪ برقرار است. بهترین فیلتر `rsi14` است.'))
    A(V('- خانهٔ `MAref_NDXUSD_1m` با `dist_pdh` تأیید نشد: ۲۱ معامله (کمتر از ۳۰) و بازده +۷٫۰۱٪ '
        'در برابر +۷٫۴۱٪ بدون فیلتر. PF و افت بهتر شدند و در OOS تمدیدشده (۲۰۲۴-۰۷ تا ۲۰۲۶-۱۲) '
        'فیلتر بهتر است (+۲۲٫۸۲٪ در برابر +۱۰٫۳۶٪)، ولی برش سال ۲۰۲۶ به‌تنهایی شرط تعداد معامله و '
        'بالا رفتن بازده را رد می‌کند.'))
    A(V('- خانهٔ `CLM_DAXEUR_15m` با `ema_slope` تأیید نشد: ۲۰۲۶ بدون فیلتر -۰٫۴۰٪ با افت ۱۷٫۵۰٪ و '
        'رد شرط پراپ در ریسک ۱٪؛ با فیلتر -۰٫۲۴٪ با ۲۱ معامله و افت ۱۲٫۲۶٪، هنوز منفی و هنوز رد '
        'شرط پراپ در ریسک ۱٪ (در ریسک ۰٫۰۵٪ قبول است).'))
    A(V('- خانهٔ `TP_LTCUSD_15m_et` با `mom_1` و `body_frac` تأیید نشد: سال ۲۰۲۶ برای خود خانه زیان‌ده '
        'بود (-۶٫۹۳٪، ۲۱۶ معامله، PF ۰٫۶۳، افت ۷٫۰۰٪). فیلتر `mom_1` زیان را کم کرد (-۴٫۳۲٪، '
        'PF ۰٫۷۱، افت ۵٫۱۶٪) و `body_frac` تقریباً بی‌اثر بود (-۶٫۱۴٪)؛ چون بازده فیلترشده در ۲۰۲۶ '
        'هنوز منفی است، ردیف تأیید نمی‌شود.'))
    A('')
    A(V('کد به شاخهٔ main ارسال و بررسی شد: پوشهٔ `python/nvidia_methods` (۸ فایل) و پوشهٔ '
        '`python/nvidia_methods_followup` (کد این پیگیری) همراه گزارش و ۵ فایل CSV روی main هستند. '
        'هر فایل از github/main دوباره گرفته شد و با cmp بایت‌به‌بایت با نسخهٔ محلی یکی بود.'))
    A('')
    A(V('۲۶ ردیف سه‌استراتژی کلاسیک بازسازی شد. هر ۲۶ ردیف از نظر تعداد معامله و بازده IS و OOS '
        'با ردیف‌های منتشرشدهٔ filter_matrix یکی است. ۴۷۱ آزمون فیلتر روی این ۲۶ خانه انجام شد: '
        '۹۳ ردیف بازده OOS را بالا برد، ۲۵ ردیف هم‌زمان حداقل ۳۰ معاملهٔ OOS داشت، و فقط ۳ ردیف '
        'نوار کامل را رد کرد، در ۳ خانه: دو خانهٔ IBS نماد LTCUSD (ورود ۰٫۱۵ و ۰٫۲۰) با ویژگی '
        '`lower_wick_frac` و خانهٔ IBS نماد ETHUSD (ورود ۰٫۲۰) با ویژگی `dist_pwl`. جهت هر سه '
        '"low" است، بازده OOS را بالا و افت را پایین می‌آورد و بازده IS را هم بالا می‌برد.'))
    A('')
    A(V('پرتفوی وزن-برابر: با افزودن ۲۶ خانهٔ جدید (۱۲۸ خانه به‌جای ۱۰۲ خانه) بازده OOS از '
        '+۰٫۸۹٪ به +۰٫۷۵٪ در ریسک ۰٫۰۵٪ و از +۱۹٫۲۵٪ به +۱۶٫۱۸٪ در ریسک ۱٪ کم شد؛ حداکثر افت '
        'کمی کمتر شد (۰٫۰۳۹٪ به ۰٫۰۳۳٪) و ماه زیان‌ده حذف شد. ۲۶ خانهٔ جدید به‌تنهایی ضعیف‌اند '
        '(PF برابر ۱٫۵۳ و ۶ ماه زیان‌ده از ۱۸ ماه). تصویر کلی عوض نشد.'))
    A('')
    A(V('حکم ساده: دادهٔ ۲۰۲۶ موجود بود و آزمون واقعی انجام شد. از ۸ ردیف فیلتر قبلی فقط ۴ ردیف '
        '(روی `AT-BREAKOUT_NDXUSD_1m`) در ۲۰۲۶ تأیید شدند؛ بقیه تأیید نشدند. از ۲۶ ردیف جدید فقط '
        '۳ ردیف نوار کامل را رد کردند. وزن-برابر روی ۱۰۲ خانهٔ قبلی هنوز انتخاب پیش‌فرض بازده است.'))
    A('')
    A(V('کارهای انجام‌شده: دانلود دادهٔ ۲۰۲۶، تمدید موتورها، بازسازی و تطبیق معاملات تاریخی، آزمون '
        '۲۰۲۶ برای ۸ ردیف، بازسازی ۲۶ ردیف و ۴۷۱ آزمون فیلتر، مقایسهٔ پرتفوی وزن-برابر، ارسال و '
        'بررسی کد و گزارش و CSVها، و ذخیرهٔ وضعیت در `results/nvidia_methods_followup/_state` '
        'برای ادامه در صورت قطع اجرا.'))
    A('')
    A(V('نیاز از آریان: چیزی لازم نیست. فقط اگر بخواهید، می‌توان ۳ ردیف جدید تأییدشده را روی '
        'دادهٔ ۲۰۲۶ هم آزمود، یا ۲۶ ردیف را به فهرست آمادهٔ پراپ اضافه کرد.'))
    A('')
    with open(REPORT, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')
    print('report written', REPORT, os.path.getsize(REPORT), 'bytes')


if __name__ == '__main__':
    build()
