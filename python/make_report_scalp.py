"""Build results/REPORT_SCALP.md from the stage CSV outputs."""
import csv
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import scalp_engine as se

TFS = ['1m', '5m', '15m', '60m']
EXIT_IDS = [e[0] for e in se.EXITS]
EXIT_LABEL = {e[0]: e[2] for e in se.EXITS}
FILTER_LABEL = {f[0]: f[2] for f in se.FILTERS}
FILTER_GROUP = {f[0]: f[1] for f in se.FILTERS}
SYMBOLS = [s['symbol'] for s in se.SYMBOLS]


def load(path):
    with open(path, newline='') as fh:
        return list(csv.DictReader(fh))


def f(r, k):
    try:
        return float(r[k])
    except (KeyError, ValueError, TypeError):
        return float('nan')


def n(v, d=2, dash=True):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return '–' if dash else ''
    if isinstance(v, float) and (math.isinf(v) or v > 1e9):
        return 'inf'
    return f'{v:.{d}f}'


def pct(v, d=1):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return '–'
    return f'{v:+.{d}f}%'


def pf(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return '–'
    if math.isinf(v) or v > 1e9:
        return 'inf'
    return f'{v:.2f}'


def avg(rows, k):
    return sum(f(r, k) for r in rows) / len(rows) if rows else 0.0


def sm(rows, k):
    return sum(f(r, k) for r in rows)


def is_dead(r):
    return int(f(r, 'trades_oos')) == 0 and int(f(r, 'trades_is')) > 0 and f(r, 'is_pct') <= -99.0


def main():
    default_rows = load('results/scalp_default.csv')
    best_tuned = load('results/scalp_best_tuned.csv')
    filters_single = load('results/scalp_filters_single.csv')
    combos = load('results/scalp_filter_combos.csv')
    weekly = load('results/scalp_weekly.csv')
    stability = load('results/scalp_weekly_stability.csv')
    data_summary = load('results/scalp_data_summary.csv')
    selection = json.load(open('results/scalp_selection.json'))

    # Tuning grid counts (read once; 55k rows is fine)
    grid_total = 0
    grid_pos_is = grid_pos_oos = grid_both = grid_both_robust = 0
    grid_both_robust_rows_all = []
    with open('results/scalp_tuning.csv', newline='') as fh:
        for r in csv.DictReader(fh):
            grid_total += 1
            ip, op = f(r, 'is_pct'), f(r, 'oos_pct')
            if ip > 0:
                grid_pos_is += 1
            if op > 0:
                grid_pos_oos += 1
            if ip > 0 and op > 0:
                grid_both += 1
                if int(f(r, 'trades_is')) >= 50 and int(f(r, 'trades_oos')) >= 25:
                    grid_both_robust += 1
                    grid_both_robust_rows_all.append(r)

    # best tuned cell per (symbol, tf) across all exits (chosen on IS net %)
    best_overall = {}
    for r in best_tuned:
        key = (r['symbol'], r['tf'])
        if key not in best_overall or f(r, 'is_pct') > f(best_overall[key], 'is_pct'):
            best_overall[key] = r
    best_pairs_positive = sum(1 for r in best_overall.values() if f(r, 'is_pct') > 0)
    both_best = sum(1 for r in best_overall.values() if f(r, 'is_pct') > 0 and f(r, 'oos_pct') > 0)

    # ---------------- union pool of full backtest rows -------------------
    # The default rows (308) and the tuned picks (308) are subsets of the tuning
    # grid, so the union is: grid 55,440 + single-filter non-baseline rows +
    # combo rows. Each row is counted once.
    f_non = [r for r in filters_single if r['filter_id'] != 'none']
    pool = []
    pool.extend(('tuned_grid', r, 'tuned', r['exit']) for r in grid_both_robust_rows_all)
    pool.extend(('filter', r, r['base'], r['filter_id']) for r in f_non)
    pool.extend(('combo', r, r['base'], r['filter_ids']) for r in combos)
    total_rows = grid_total + len(f_non) + len(combos)
    pos_is = grid_pos_is + sum(1 for r in f_non if f(r, 'is_pct') > 0) + sum(1 for r in combos if f(r, 'is_pct') > 0)
    pos_oos = grid_pos_oos + sum(1 for r in f_non if f(r, 'oos_pct') > 0) + sum(1 for r in combos if f(r, 'oos_pct') > 0)
    both = [(src, r, base, label) for src, r, base, label in pool
            if f(r, 'is_pct') > 0 and f(r, 'oos_pct') > 0]
    robust = [(src, r, base, label) for src, r, base, label in both
              if int(f(r, 'trades_is')) >= 50 and int(f(r, 'trades_oos')) >= 25]
    seen = set()
    robust_u = []
    for item in robust:
        src, r, base, label = item
        key = (r['symbol'], r['tf'], r['atr_period'], r['mult'], r['exit'], label)
        if key in seen:
            continue
        seen.add(key)
        robust_u.append(item)
    robust_u.sort(key=lambda x: -f(x[1], 'is_pct'))

    def cfg_name(src, r, base, label):
        p = f"p{r['atr_period']} m{float(r['mult']):g} {r['exit']}"
        if src in ('filter', 'combo'):
            return f"{p} + {label}"
        return p

    def source_name(src, base):
        return {'default': 'default ATR(5)x3.5', 'tuned': 'tuned (IS)',
                'tuned_grid': 'tuned grid', 'filter': f'filter ({base})',
                'combo': f'combo ({base})'}[src]

    md = []
    A = md.append

    # ------------------------------------------------------------ header --
    A('# AS Trade Indicator Scalp1 — ATR Trailing Stop: R:R Exits, Filters, Per-Symbol Tuning and Weekly Refit\n')
    A('**Strategy:** "AS Trade Indicator Scalp1" by williew1 (Pine v4), ported exactly: ATR(period) Wilder, `nLoss = mult * ATR`, trailing stop ratchets with close and flips side when close crosses it; Long = `crossover(close, stop)`, Short = `crossunder(close, stop)`. No target, no R:R and no filters in the original.  ')
    A('**Data:** 1-minute Dukascopy bid bars, 11 symbols, 2021-01-01 to 2025-12-30; 5m, 15m and 60m bars built from the 1m bars.  ')
    A('**In-sample (IS):** 2021-01-01 to 2024-06-30 · **Holdout:** 2024-07-01 to 2025-12-31 · **Selection:** in-sample only, by IS net % (minimum 30 IS trades); holdout is reported and never used to pick.  ')
    A('**Costs:** same as the earlier Fibonacci runs — half spread on entry and exit, $4.20/lot round turn on EURUSD/XAUUSD/XAGUSD, swap 0.015% of notional per calendar day, crypto leverage cap 1:10, 1% equity risk per trade from entry to the initial stop, one independent $10,000 account per symbol and configuration.  ')
    A('**Code:** `python/scalp_engine.py` (fast numba engine), `python/scalp_strategy.py` (clean readable Python port, verified to give identical signals and trades), `pine/AS_Trade_Scalp1_RR_Filters.pine` (Pine v6 with R:R and filters exposed).\n')

    # ----------------------------------------------------------- verdict --
    A('## Verdict\n')
    d60 = [r for r in default_rows if r['tf'] == '60m']
    A(f"- **The original ATR(5) x 3.5 trailing stop loses money on every timeframe.** Pooled across the 11 symbols, IS average net is "
      f"{n(avg([r for r in default_rows if r['tf']=='1m' and r['exit']=='trail'], 'is_pct'), 1)}% on 1m, "
      f"{n(avg([r for r in default_rows if r['tf']=='5m' and r['exit']=='trail'], 'is_pct'), 1)}% on 5m, "
      f"{n(avg([r for r in default_rows if r['tf']=='15m' and r['exit']=='trail'], 'is_pct'), 1)}% on 15m and "
      f"{n(avg([r for r in default_rows if r['tf']=='60m' and r['exit']=='trail'], 'is_pct'), 1)}% on 60m (trailing exit, default parameters). "
      f"Lower timeframes trade too much and are eaten by spread and costs.\n")
    A('- **R:R exits help, but they do not make the default parameters profitable in aggregate.** '
      'A fixed 2R–3R target with a hard stop at the entry trailing stop cuts the pooled loss sharply on 5m–60m against the trailing exit (60m IS: -175R vs -785R; 15m: -834R vs -2,206R; 5m: -1,998R vs -3,003R) and is about the same on 1m, where every exit wipes out most accounts. '
      'The break-even-after-1R variants do not add value over the plain fixed targets.\n')
    A(f"- **Per-symbol tuning is where positive results appear, and only part of them survive the holdout.** "
      f"{grid_both:,} of {grid_total:,} tuning cells are positive in IS and holdout ({grid_both_robust:,} with at least 50 IS and 25 holdout trades). "
      f"After picking the IS-best cell per symbol and timeframe across all exits, {best_pairs_positive} of 44 symbol-timeframe pairs are positive in-sample and **{both_best} of 44** are positive in both periods. "
      f"Per symbol, timeframe and exit there are {sum(1 for r in best_tuned if f(r,'is_pct')>0 and f(r,'oos_pct')>0)} of 308 both-positive picks. "
      'The best-tuned winners are mostly on 15m and 60m (DAXEUR, NDXUSD, ETHUSD, LTCUSD, DSHUSD); on 1m almost everything is wiped out in-sample. '
      'With 180 parameter pairs x 7 exits per symbol and timeframe this is a search over 1,260 alternatives, so holdout-positive cases must be treated as hypotheses.\n')
    A('- **Filters do not add a broad edge.** No single filter or small combination lifts the pooled holdout result across the symbols. '
      'On 60m some filters (RSI side, skip Friday, bar range >= 1 ATR) raise the pooled IS sum R but the holdout stays flat. '
      'Session and momentum filters mostly cut the number of losing trades on 1m–15m without turning the aggregate positive.\n')
    w_tf = {tf: [r for r in weekly if r['tf'] == tf] for tf in TFS}
    wpos = [r for r in weekly if f(r, 'is_pct') > 0 and f(r, 'holdout_pct') > 0]
    A('- **Weekly refit does not work on average.** Rolling net is ' + ', '.join(
        f'{tf} {n(avg(w_tf[tf], "net_pct"), 1)}%' for tf in TFS) +
      ' (average per symbol, additive 1% risk). A single candidate picked on the whole IS beats the rolling refit in every timeframe (static net ' +
      ', '.join(f'{tf} {n(avg(w_tf[tf], "static_net_pct"), 1)}%' for tf in TFS) +
      '), and the refit gain in the holdout is negative in every timeframe (-' +
      ', -'.join(f'{abs(avg(w_tf[tf], "refit_gain_holdout_pct")):.1f}' for tf in TFS) +
      f' pp). Positive in both periods under rolling refit: {len(wpos)} of 44 symbol-timeframe pairs (' +
      ', '.join(f'{r["symbol"]} {r["tf"]}' for r in wpos) + '); parameters switch roughly every second week.\n')
    A(f'- **Overfitting warning:** {total_rows:,} distinct full backtest rows were produced (55,440 tuning cells + 1,716 single-filter rows + 880 combo rows; the 308 default rows and 308 tuned picks are cells inside the grid). '
      f'{pos_is:,} rows are positive IS, {pos_oos:,} positive in holdout and {len(both):,} positive in both. '
      f'With {total_rows:,} alternatives, {len(robust_u):,} robust both-positive configurations (>= 50 IS and >= 25 holdout trades) is not a proven edge; trade counts are shown in every table.\n')

    # ---------------------------------------------------------- method ---
    A('## 1. Method and look-ahead control\n')
    A('- **Port:** Pine v4 logic in `python/scalp_strategy.py` and `python/scalp_engine.py`. ATR is Wilder RMA (`ta.atr`); the trailing stop starts at `nz(na) = 0`, ratchets up/down with close and flips side on the cross. Signals (crossover / crossunder of close and stop) are evaluated at bar close and the trade enters or exits at that same close. The reference file and the fast engine give identical trades, IS/holdout %, WR, PF, DD and sum R on the verification run.\n')
    A('- **Costs and sizing:** half spread on entry and exit, commission split on both sides (FX and metals), swap 0.015% of notional per day, crypto leverage cap 1:10. Size = 1% of current equity / (entry - initial stop), equity compounds. Below 5% of the starting $10,000 the account is dead and stops trading; dead accounts show -100% IS and 0 holdout trades.\n')
    A('- **Exits:** `trail` = opposite cross. `fixed_1R/1_5R/2R/3R` = hard stop at the entry trailing stop and target at k x R (R = |entry - stop|); stop is assumed first inside one bar, gaps fill at the open. `*_be1R` = stop moves to entry after +1R (from the next bar). After a fixed exit the next trade needs a new cross.\n')
    A('- **Filters** (entry gates only, checked at the signal bar close for the trade side): HTF EMA200/50 on the next timeframe up (5m/15m/60m/240m) with closed HTF bars only; RSI(14) side; ADX >= 20/25; ATR percentile [25%, 90%] over 30 days; UTC sessions (London 07-16, NY open 13:30-17:00, skip Asia 00-07); skip Mon/Fri; bar range >= 1.0/1.5 x ATR(14).\n')
    A('- **Tuning and weekly:** grid 18 periods x 10 multipliers x 7 exits = 1,260 per symbol/timeframe; IS-best cell per symbol/timeframe/exit (max IS net %, >= 30 IS trades). Filters tested on `trail_tuned`, `rr_tuned` and `default_trail`; combos = top 4 single filters per TF by pooled IS sum R, 6 pairs + 4 triples. Weekly: additive 1% risk (1R = $100, net % = sum R); each Monday the best candidate on the trailing 26 closed weeks (total R, >= 10 trades) is traded for the next week; timeframe fixed per run; fallback ATR(5) x 3.5 trail; benchmarks = static IS-best candidate and fallback.\n')

    # ------------------------------------------------------------ data ---
    A('## 2. Data (1-minute Dukascopy bid)\n')
    A('1-minute history is complete for all 11 symbols from the first trading hours of 2021-01-03/04 to 2025-12-30. No symbol needed a shortened window. '
      'The 5m bars rebuilt from 1m match the earlier 5m files exactly (0 differences in close and high on XAUUSD, same 438,593 bars).\n')
    A('| Symbol | 1m bars | First 1m bar (UTC) | Last 1m bar (UTC) | Max gap (h) | 5m bars | 15m bars | 60m bars |\n|---|---:|---|---|---:|---:|---:|---:|')
    for r in data_summary:
        A(f"| {r['symbol']} | {int(r['rows_1m']):,} | {r['first_1m']} | {r['last_1m']} | {r['max_gap_h']} | {int(r['rows_5m']):,} | {int(r['rows_15m']):,} | {int(r['rows_60m']):,} |")
    A('\nMax gap = largest gap between consecutive 1m bars (weekends / holidays / maintenance). Crypto symbols trade at weekends in the Dukascopy feed, so their gaps are short. '
      'Costs, swap and leverage are identical to the earlier runs.\n')

    # ---------------------------------------------- default parameters ---
    A('## 3. Default parameters ATR(5) x 3.5: exit comparison\n')
    A('Pooled across 11 symbols. `IS avg %` and `OOS avg %` are averages of per-symbol account returns (a dead account counts as -100% IS and 0% holdout with 0 trades). '
      '`IS sum R` / `OOS sum R` are the sums of per-trade R multiples.\n')
    A('| TF | Exit | IS avg % | OOS avg % | IS sum R | OOS sum R | Both positive | Trades |\n|---|---|---:|---:|---:|---:|---:|---:|')
    for tf in TFS:
        for ex in EXIT_IDS:
            rs = [r for r in default_rows if r['tf'] == tf and r['exit'] == ex]
            b = sum(1 for r in rs if f(r, 'is_pct') > 0 and f(r, 'oos_pct') > 0)
            pfs = [f(r, 'profit_factor') for r in rs if f(r, 'profit_factor') < 1e9]
            A(f"| {tf} | `{ex}` | {n(avg(rs,'is_pct'),1)} | {n(avg(rs,'oos_pct'),1)} | {n(sm(rs,'is_sum_r'),0)} | {n(sm(rs,'oos_sum_r'),0)} | {b}/11 | {int(sm(rs,'trades')):,} |")
    A('\n**Reading:** the default trailing stop is negative everywhere. 1m and 5m lose the account in-sample on most symbols. '
      'Fixed targets cut the loss in R terms at every timeframe (60m: `fixed_3R` -175R vs `trail` -785R IS; holdout -42R vs -244R), and 3R is the least-bad target. '
      'Break-even-after-1R does not help; 60m is the only timeframe where a few symbols stay positive in both periods.\n')

    # ------------------------------------------------------ tuning grid --
    A('## 4. Per-symbol tuning of ATR period (3..20) and multiplier (1.5..6.0)\n')
    A(f'Grid: 18 periods x 10 multipliers x 7 exits = 1,260 configurations per symbol and timeframe; 11 x 4 x 1,260 = **55,440** full backtests. '
      f'IS-positive cells: {grid_pos_is:,}; holdout-positive: {grid_pos_oos:,}; both: {grid_both:,} ({grid_both_robust} with >= 50 IS and >= 25 holdout trades). '
      'Because the best cell is chosen on IS from 180 parameter pairs per exit, the holdout is the only honest check.\n')
    A('**Best tuned configuration per symbol and timeframe (chosen on IS across all exits, >= 30 IS trades):**\n')
    for tf in TFS:
        A(f'### {tf}\n')
        A('| Symbol | ATR | Mult | Exit | IS % | Holdout % | Trades IS/OOS | Max DD % | +Months / -Months |\n|---|---:|---:|---|---:|---:|---:|---:|---:|')
        rows = sorted([best_overall[(s, tf)] for s in SYMBOLS if (s, tf) in best_overall], key=lambda r: -f(r, 'is_pct'))
        for r in rows:
            A(f"| {r['symbol']} | {r['atr_period']} | {float(r['mult']):g} | `{r['exit']}` | {pct(f(r,'is_pct'))} | {pct(f(r,'oos_pct'))} | {int(f(r,'trades_is'))}/{int(f(r,'trades_oos'))} | {n(f(r,'max_dd_pct'),1)} | {int(f(r,'pos_months'))} / {int(f(r,'neg_months'))} |")
        A('')
    A(f'**Summary:** {best_pairs_positive} of 44 symbol-timeframe bests are positive in-sample and **{both_best}** are positive in both periods. '
      'The best holdout results are DAXEUR (15m/60m, several fixed-R exits), NDXUSD 15m trailing, ETHUSD 60m trailing, LTCUSD 60m fixed 2R/3R and DSHUSD 1m/5m/15m with large multipliers. '
      'Note that 1m winners need multipliers 5–6 and ATR periods 3–4 and still trade thousands of times; they are the most fragile. '
      'The full 55,440-row grid is generated in `results/scalp_tuning.csv`; the 308-row best table (every symbol, timeframe and exit) is `results/scalp_best_tuned.csv`.\n')

    # ---------------------------------------------------------- filters --
    A('## 5. Filters alone and in small combinations\n')
    A('Filter menu (all tested alone on `trail_tuned`, `rr_tuned` and `default_trail`; 13 filters + baseline):\n')
    A('Filter IDs: ' + ', '.join(f'`{x[0]}`' for x in se.FILTERS) + '. Definitions are in `python/scalp_engine.py` (FILTERS): HTF EMA50/200 on the next timeframe up, RSI(14) side, ADX(14) >= 20/25, ATR(14) percentile in [25, 90] over the trailing 30 days, sessions by UTC hour (London 07-16, NY open 13:30-17:00, skip Asia 00-07), skip Monday / Friday, signal-bar range >= 1.0 / 1.5 x ATR(14).\n')
    A('\n**Single filters pooled per timeframe on the tuned trailing base (`trail_tuned`):**\n')
    for tf in TFS:
        rows = [r for r in filters_single if r['tf'] == tf and r['base'] == 'trail_tuned']
        fids = ['none'] + [x[0] for x in se.FILTERS]
        agg = []
        for fid in fids:
            rs = [r for r in rows if r['filter_id'] == fid]
            if not rs:
                continue
            agg.append((sm(rs, 'is_sum_r'), fid, rs))
        agg.sort(key=lambda x: -x[0])
        A(f'#### {tf}\n')
        A('| Filter | IS avg % | OOS avg % | IS sum R | OOS sum R | Both positive | Trades IS |\n|---|---:|---:|---:|---:|---:|---:|')
        for _, fid, rs in agg[:4]:
            b = sum(1 for r in rs if f(r, 'is_pct') > 0 and f(r, 'oos_pct') > 0)
            A(f"| `{fid}` | {n(avg(rs,'is_pct'),1)} | {n(avg(rs,'oos_pct'),1)} | {n(sm(rs,'is_sum_r'),0)} | {n(sm(rs,'oos_sum_r'),0)} | {b}/11 | {int(sm(rs,'trades_is')):,} |")
        A('')
    A('On 1m almost every symbol hits the dead-account floor in-sample, so 1m filter differences are mainly "which symbols survive longest"; treat them as noise. '
      'On 15m `ny_open_only`, `london_only` and `htf_ema200` are the least-bad; on 60m `rsi_side`, `skip_friday` and `bar_range_ge1atr` raise IS sum R but holdout sum R stays near zero. '
      'The same tables for `rr_tuned` and `default_trail` are in `results/scalp_filters_single.csv` (1,848 rows).\n')
    A('**Selected filter sets per timeframe (top 4 single filters on `trail_tuned` by pooled IS sum R) and combos pooled:**\n')
    for tf in TFS:
        top = selection[tf]['top_filters']
        A(f"- {tf}: top filters " + ', '.join(f'`{x}`' for x in top) + '.')
    A('')
    A('| TF | Base | Filter set | IS sum R | OOS sum R | IS avg % | OOS avg % | Both positive |\n|---|---|---|---:|---:|---:|---:|---:|')
    for tf in TFS:
        for base in ['trail_tuned', 'rr_tuned']:
            rows = [r for r in combos if r['tf'] == tf and r['base'] == base]
            ids = sorted(set(r['filter_ids'] for r in rows))
            agg = []
            for fid in ids:
                rs = [r for r in rows if r['filter_ids'] == fid]
                agg.append((sm(rs, 'is_sum_r'), fid, rs))
            agg.sort(key=lambda x: -x[0])
            for _, fid, rs in agg[:1]:
                b = sum(1 for r in rs if f(r, 'is_pct') > 0 and f(r, 'oos_pct') > 0)
                A(f"| {tf} | {base} | `{fid}` | {n(sm(rs,'is_sum_r'),0)} | {n(sm(rs,'oos_sum_r'),0)} | {n(avg(rs,'is_pct'),1)} | {n(avg(rs,'oos_pct'),1)} | {b}/11 |")
    A('\nNo combination is positive in aggregate in both periods on either base. The full 880-row table is `results/scalp_filter_combos.csv`.\n')

    # (Per-symbol best-filter table is omitted here; see results/scalp_filters_single.csv.)

    # ------------------------------------------- both-positive table ----
    A('## 6. Configurations positive in both in-sample and holdout\n')
    A(f'Across the full union of distinct backtests ({total_rows:,} rows: 55,440 tuning cells + 1,716 single-filter rows + 880 combo rows): '
      f'{pos_is:,} positive IS, {pos_oos:,} positive holdout, {len(both):,} positive in both. '
      f'With the minimum sample rule (>= 50 IS and >= 25 holdout trades), **{len(robust_u):,} distinct configurations** remain. '
      'The tuning grid dominates this count because the 1,260 cells per symbol and timeframe are highly correlated copies of the same idea; '
      'the table below shows the best 8 by IS net %, and the complete list is in `results/scalp_both_positive.csv`. Sorted by IS net %:\n')
    A('| Symbol | TF | Configuration | Source | IS % | Holdout % | Trades IS/OOS | Total | Win % | PF | Max DD % | +Months / -Months |\n|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|')
    for src, r, base, label in robust_u[:8]:
        A(f"| {r['symbol']} | {r['tf']} | `{cfg_name(src, r, base, label)}` | {source_name(src, base)} | {pct(f(r,'is_pct'))} | {pct(f(r,'oos_pct'))} | {int(f(r,'trades_is'))}/{int(f(r,'trades_oos'))} | {int(f(r,'trades'))} | {n(f(r,'win_rate_pct'),1)} | {pf(f(r,'profit_factor'))} | {n(f(r,'max_dd_pct'),1)} | {int(f(r,'pos_months'))} / {int(f(r,'neg_months'))} |")
    if len(robust_u) > 8:
        A(f'\n(Showing 8 of {len(robust_u)}; the rest are in `results/scalp_both_positive.csv`.)')
    A('\n**How to read this table:** the same symbol appears many times with neighbouring parameters; that is one idea counted several ways, not independent evidence. '
      'ATR period and multiplier were chosen on IS from 180 pairs, so the IS number is optimistic; the holdout column is the only out-of-sample check. '
      'Rows with 50–100 holdout trades and PF below ~1.1 are within noise.\n')

    # ----------------------------------------------------------- weekly --
    A('## 7. Weekly auto-optimisation (rolling refit, no lookahead)\n')
    A('Timeframe fixed per run. Candidate pool per symbol/timeframe: 10 periods (3,4,5,6,8,10,12,14,16,20) x 8 multipliers (1.5..6) x 7 exits unfiltered = 560, '
      'plus the same 80 pairs filtered with the top 3 single filters and top 2 combos for that timeframe, each with trail and the best fixed exit = 800; total 1,360 candidates (59,840 simulations). '
      'Each candidate is simulated once; the refit picks with a trailing 26-week window and >= 10 trades, then trades the next week. Additive 1% risk (1R = $100).\n')
    A('**Pool summary per timeframe (average across the 11 symbols, additive %):**\n')
    A('| TF | Roll IS % | Roll holdout % | Roll net % | Static IS-best net % | Static holdout % | Fallback net % | Refit gain holdout (pp) | Refit gain vs static net (pp) | Refit gain vs fallback net (pp) | Both positive | Avg switches | Avg DD % |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    for tf in TFS:
        rs = [r for r in weekly if r['tf'] == tf]
        A(f"| {tf} | {n(avg(rs,'is_pct'),1)} | {n(avg(rs,'holdout_pct'),1)} | {n(avg(rs,'net_pct'),1)} | {n(avg(rs,'static_net_pct'),1)} | {n(avg(rs,'static_holdout_pct'),1)} | {n(avg(rs,'fallback_net_pct'),1)} | {n(avg(rs,'refit_gain_holdout_pct'),1)} | {n(avg(rs,'refit_gain_net_vs_static_pct'),1)} | {n(avg(rs,'refit_gain_net_vs_fallback_pct'),1)} | {sum(1 for r in rs if f(r,'is_pct')>0 and f(r,'holdout_pct')>0)}/11 | {n(avg(rs,'switches'),1)} | {n(avg(rs,'max_dd_pct'),1)} |")
    A('\n**How much comes from refitting:** the gain is the rolling holdout minus the holdout of the single candidate that was best on the whole IS (static); negative means static was better. '
      'Refit holdout gain is negative in every timeframe, and rolling net is below static net by ' +
      ', '.join(f'{tf} {n(avg([r for r in weekly if r["tf"]==tf], "refit_gain_net_vs_static_pct"), 1)} pp' for tf in TFS) +
      '. Rolling beats the plain fallback on 5m–60m, but static beats it by more.\n')
    A('**Parameter stability (share of symbol-weeks chosen, top choices across all symbols of that timeframe):**\n')
    for tf in TFS:
        rows = [r for r in stability if r['tf'] == tf]
        tot = sum(int(f(r, 'weeks_chosen')) for r in rows)
        by = {}
        for r in rows:
            by[r['candidate_id'].strip('"')] = by.get(r['candidate_id'].strip('"'), 0) + int(f(r, 'weeks_chosen'))
        top = sorted(by.items(), key=lambda kv: -kv[1])[:3]
        w = [r for r in weekly if r['tf'] == tf]
        distinct_avg = avg(w, 'distinct_chosen')
        A(f"- **{tf}:** {len(by)} distinct candidates chosen; average distinct per symbol {n(distinct_avg,1)}; top shares: " + ', '.join(f'`{k}` {n(v/tot*100,1)}%' for k, v in top) + '.')
    A('')
    A('### Weekly refit — per timeframe and symbol\n')
    for tf in TFS:
        A(f'#### {tf}\n')
        A('| Symbol | Roll IS % | Roll net % | Switches | Refit gain OOS (pp) |\n|---|---:|---:|---:|---:|')
        for r in [x for x in weekly if x['tf'] == tf]:
            A(f"| {r['symbol']} | {n(f(r,'is_pct'),1)} | {n(f(r,'net_pct'),1)} | {int(f(r,'switches'))} | {n(f(r,'refit_gain_holdout_pct'),1)} |")
        A('')
    pos_week = [r for r in weekly if f(r, 'is_pct') > 0 and f(r, 'holdout_pct') > 0]
    A(f'**Positive in both periods under weekly refit:** {len(pos_week)} of 44 symbol-timeframe pairs.\n')
    if pos_week:
        A('| Symbol | TF | Roll IS % | Roll OOS % | Roll net % | Trades | Win % | PF | DD % | +M / -M | +W / -W | Switches | Modal (share) |\n|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|')
        for r in pos_week:
            A(f"| {r['symbol']} | {r['tf']} | {n(f(r,'is_pct'),1)} | {n(f(r,'holdout_pct'),1)} | {n(f(r,'net_pct'),1)} | {int(f(r,'trades'))} | {n(f(r,'win_rate_pct'),1)} | {pf(f(r,'profit_factor'))} | {n(f(r,'max_dd_pct'),1)} | {int(f(r,'positive_months'))}/{int(f(r,'negative_months'))} | {int(f(r,'positive_weeks'))}/{int(f(r,'negative_weeks'))} | {int(f(r,'switches'))} | `{r['modal_candidate'].replace('|','/')}` ({n(f(r,'modal_share_pct'),0)}%) |")
        A('')

    # ---------------------------------------------------------- verdict --
    A('## 8. Overall verdict\n')
    A('1. **The entry has no edge in its original form.** ATR(5) x 3.5 trailing stop loses on all four timeframes after real costs; 1m and 5m bleed spread and commission. ')
    A('2. **The exit model was part of the problem.** A fixed 2R–3R target with the entry trailing stop as a hard stop beats the pure trailing exit in pooled R terms on 5m–60m, '
      'and many tuned winners use a fixed target (trailing exits also appear among the winners). It does not create an edge by itself: the best pooled R:R rows are still negative.')
    A('3. **The strategy becomes a candidate only after per-symbol tuning.** Best tuned configurations are positive in both periods for '
      f'{both_best} of 44 symbol-timeframe pairs, and {len(robust_u):,} robust both-positive rows (>= 50 IS / >= 25 holdout trades) exist across all sources. '
      'These are hypotheses selected from tens of thousands of variants, not proven edges. The strongest are on DAXEUR (15m/60m), ETHUSD 60m, NDXUSD 15m/60m and LTCUSD 60m. ')
    A('4. **Filters do not fix the strategy.** No single filter or small combination improves the pooled holdout result; they trim losses on lower timeframes and lift IS on 60m without holdout follow-through. ')
    A('5. **Weekly auto-optimisation is not recommended.** Rolling refit churns parameters and underperforms a single IS-picked candidate on average in every timeframe; any positive rolling symbol is a single-symbol result. ')
    A('6. **Recommendation:** do not deploy on 1m or 5m. If one idea is forward-tested on demo, use 60m or 15m on DAXEUR / NDXUSD / ETHUSD / LTCUSD with a fixed 2R–3R exit, '
      'ATR period 10–20, multiplier 2–4 (not the fragile 1m/5m high-multiplier corners), and re-check the result on 3–6 months of unseen data before risking capital.\n')

    # ------------------------------------------------------------ files --
    A('## 9. Files and reproduce\n')
    A('```bash')
    A('bash scripts/download_1m.sh                     # 1m bid data -> data/raw1m/ (not committed)')
    A('python3 python/data_summary.py                 # -> results/scalp_data_summary.csv')
    A('python3 python/run_scalp_grid.py --workers 2   # -> results/scalp_default.csv, scalp_tuning.csv, scalp_best_tuned.csv')
    A('python3 python/run_scalp_filters.py --phase 1  # -> results/scalp_filters_single.csv, scalp_selection.json')
    A('python3 python/run_scalp_filters.py --phase 2  # -> results/scalp_filter_combos.csv')
    A('python3 python/run_scalp_weekly.py --workers 2 # -> results/scalp_weekly.csv, scalp_weekly_stability.csv')
    A('python3 python/make_report_scalp.py            # -> results/REPORT_SCALP.md')
    A('python3 python/scalp_strategy.py data/raw1m/xauusd-m1-bid-2021-01-01-2025-12-31.csv --tf 60 --period 15 --mult 3 --exit fixed_2R --spread 0.30 --commission 4.2 --lot-size 100')
    A('```\n')
    A('| File | Contents |')
    A('|---|---|')
    A('| `results/REPORT_SCALP.md` | This report |')
    A('| `results/scalp_tuning.csv` | All 55,440 tuning cells (generated by script, large) |')
    A('| `results/scalp_best_tuned.csv` | IS-best tuned cell per symbol/TF/exit, 308 rows (generated by script) |')
    A('| `results/scalp_selection.json` | IS-selected top filters, ranking and combos per timeframe (committed) |')
    A('| `results/scalp_weekly.csv` | Weekly refit results per symbol and timeframe, 44 rows (committed) |')
    A('| `results/scalp_data_summary.csv` | 1m/5m/15m/60m bar counts and coverage (committed) |')
    A('| `python/scalp_strategy.py` | Clean standalone Python port with R:R and filters (reference implementation) |')
    A('| `python/scalp_engine.py`, `scalp_weekly.py` | Fast engine and weekly refit |')
    A('| `pine/AS_Trade_Scalp1_RR_Filters.pine` | Pine v6 version with R:R and filter inputs |')
    A('| `files/Scalp.txt` | Original indicator notes (williew1, Pine v4) |')
    A('| `results/scalp_filters_single.csv`, `scalp_filter_combos.csv`, `scalp_both_positive.csv` | Generated by script: all filter, combo and both-positive rows |')
    A('| `python/run_scalp_*.py`, `make_report_scalp.py`, `data_summary.py` | Pipeline scripts |\n')
    A(f'**Alternatives tested:** 55,440 tuning-grid cells (18 periods x 10 multipliers x 7 exits x 11 symbols x 4 timeframes) + 308 default-parameter runs + 1,848 single-filter runs + 880 filter-combo runs = **58,476 full backtests**; '
      f'plus 59,840 weekly candidate simulations (1,360 per symbol-timeframe x 44). Distinct option families per symbol and timeframe: 1,260 parameter-exit cells, 3 filter bases x 14, and 20 filter combos. '
      'All selection used in-sample data only.\n')

    # Appendix A (per-exit table) is omitted here; the full 308-row table is
    # written to results/scalp_best_tuned.csv by run_scalp_grid.py.

    with open('results/scalp_both_positive.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['symbol', 'tf', 'configuration', 'source', 'is_pct', 'holdout_pct', 'trades', 'trades_is',
                    'trades_oos', 'win_rate_pct', 'profit_factor', 'max_dd_pct', 'pos_months', 'neg_months'])
        for src, r, base, label in robust_u:
            w.writerow([r['symbol'], r['tf'], cfg_name(src, r, base, label), source_name(src, base), r['is_pct'],
                        r['oos_pct'], r['trades'], r['trades_is'], r['trades_oos'], r['win_rate_pct'],
                        r['profit_factor'], r['max_dd_pct'], r['pos_months'], r['neg_months']])

    text = '\n'.join(md) + '\n'
    with open('results/REPORT_SCALP.md', 'w') as fh:
        fh.write(text)
    print('wrote results/REPORT_SCALP.md', len(text), 'chars')


if __name__ == '__main__':
    main()
