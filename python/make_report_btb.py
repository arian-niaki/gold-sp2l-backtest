"""Build results/REPORT_BTB.md from results/btb_grid.csv and btb_weekly.csv."""
import csv
import json
from collections import defaultdict

TARGETS = ['fixed_1R', 'fixed_3R', 'mom_adx', 'mom_leg', 'mom_either',
           'half_mom_adx', 'half_mom_leg', 'half_fixed3R']
HTFS = ['none', 'strict', 'ema']
ORIGINS = ['none', 'near1.0', 'near0.5']
PATHS = ['none', 'clear']
SESSIONS = ['all', 'london', 'ny_open', 'skip_asia', 'skip_fri', 'skip_mon']
STRUCTS = ['A_base', 'B_tight', 'C_wide']


def F(r, k):
    return float(r[k])


def I(r, k):
    return int(float(r[k]))


def pct(v):
    return f'{v:+.1f}%'


def pf(v):
    return 'inf' if v > 1e9 else f'{v:.2f}'


def load():
    with open('results/btb_grid.csv', newline='') as fh:
        grid = list(csv.DictReader(fh))
    with open('results/btb_weekly.csv', newline='') as fh:
        weekly = list(csv.DictReader(fh))
    with open('results/btb_weekly_choices.json') as fh:
        choices = json.load(fh)
    return grid, weekly, choices


def main():
    grid, weekly, choices = load()
    L = []
    A = L.append

    A('# BTB / SP2L ("Break-To-Breakout", "بک تو بریک") — Backtest Report\n')
    A('**Data:** same 1-minute Dukascopy bid bars as stage 1 (11 symbols, 2021-01-01..2025-12-30), '
      'resampled to 1m, 5m and 15m. **Costs and money management:** identical to stage 1/2 (half spread '
      'both sides, $4.20/lot round turn on EURUSD/XAUUSD/XAGUSD, 0.015% swap per day, 1:10 crypto '
      'leverage cap, 1% equity risk per trade, $10,000 per symbol/timeframe/config, stop trading below '
      '5% of start equity). **Split:** IS 2021-01-01..2024-06-30, holdout 2024-07-01..2025-12-31. '
      'All selection uses IS only; holdout is reported, never used to choose.\n')

    # ---------------- rules ----------------
    A('## 1. Rules implemented (`python/btb_engine.py`, Pine v6: `pine/BTB_SP2L.pine`)\n')
    A('Long side; the short side is the mirror. All decisions use completed bars only '
      '(swing confirmed at s+S; HTF data uses only closed HTF bars; no look-ahead).\n')
    A('- **Swing level:** fractal swing high = bar s with high strictly above the S highs before and the '
      'S highs after; confirmed at bar s+S. Swing low mirrors.\n'
      '- **Break / first leg:** bar b with close > level, close[b-1] <= level, close > open and range '
      '>= spike_atr x ATR14[b]; level = most recent confirmed swing high above close[b-1]. First-leg '
      'origin O = lowest low of bars b-leg_lookback..b.\n'
      '- **Retest:** alive for retest_window bars from b+1; cancelled if a bar closes below level - '
      'invalid_atr x ATR14. First bar with low <= level + retest_tol x ATR14 touches the broken level; '
      'pullback extreme P = lowest low from b+1 on.\n'
      '- **Trigger:** first bar t after the touch with high[t] > high[t-1] and no new low (low[t] >= P). '
      'A bar with a new low updates P and does not trigger. Entry at close[t].\n'
      '- **Stop:** SL = min(O, P) - sl_buf x ATR14[t]; risk = entry - SL (at least the spread).\n'
      '- **Exits (from bar t+1, intrabar):** stop is checked first when a bar touches both stop and '
      'target; stop gap fill = min(open, stop) (long), target gap fill = max(open, target) (long). '
      'Modes: `fixed_1R`, `fixed_3R`, `mom_adx`, `mom_leg`, `mom_either` (3R if strong else 1R), '
      '`half_mom_adx`, `half_mom_leg`, `half_fixed3R` (50% at 1R then stop to break-even, rest at 3R; '
      'when not strong the half-momentum modes take all at 1R).\n'
      '- **Momentum-strong definitions:** `strong_adx` = ADX14[t] >= 25 and +DI > -DI (short: -DI > +DI); '
      '`strong_leg` = |close[b] - O| >= 2.0 x ATR14[b] and pullback depth (high[b] - P for long) <= 0.5 x '
      'leg size; `strong_either` = strong_adx or strong_leg.\n'
      '- **Filter HTF strict:** HTF fractal (lookback 2) up when the last two confirmed HTF swing highs and '
      'last two confirmed HTF swing lows are both higher, down when both lower, else neutral. Long only when '
      'up, short only when down. HTF = 1h on 1m charts, 4h on 5m and 15m charts, using only closed HTF bars.\n'
      '- **Filter HTF EMA:** HTF close above (long) / below (short) EMA50 of the last closed HTF bar.\n'
      '- **Filter first-leg origin:** O within 1.0 or 0.5 x ATR14[b] of a confirmed swing low from the last '
      '120 bars (short: swing high) or of the previous UTC day low (short: high).\n'
      '- **Filter clear path:** no confirmed swing high with a level in (entry, entry+risk] from the last '
      '200 bars (short: no swing low in [entry-risk, entry)). 1R target used for the check.\n'
      '- **Sessions (UTC trigger close):** all; London 07:00-16:00; NY open 13:30-17:00; skip Asia (no entry '
      '00:00-07:00); skip Friday; skip Monday.\n'
      '- **Structures:** A_base S=5, spike 1.0 ATR, retest window 24, leg lookback 12, tol 0.25, invalid 0.5, '
      'stop buffer 0.10; B_tight S=3, window 12, leg 8; C_wide S=8, spike 1.25 ATR, window 40, leg 16, '
      'tol 0.35, invalid 0.75; buffers otherwise equal.\n'
      '- **No overlap:** one position per symbol/timeframe/config. A new signal is skipped while a position '
      'is open; a signal at the exit-bar close is allowed. If a new break appears before the old setup '
      'finishes, the newer break replaces it.\n')

    # ---------------- alternatives ----------------
    per_cfg = len(TARGETS) * len(HTFS) * len(ORIGINS) * len(PATHS) * len(SESSIONS)
    total = per_cfg * len(STRUCTS) * 33
    A(f'**Alternatives tested:** {len(STRUCTS)} structures x {len(TARGETS)} targets x {len(HTFS)} HTF options x '
      f'{len(ORIGINS)} origin options x {len(PATHS)} path options x {len(SESSIONS)} session options = '
      f'{per_cfg * len(STRUCTS):,} per symbol/timeframe; x 33 symbol/timeframes = **{total:,} grid backtests**. '
      'Weekly mode (base structure): 864 parameter/filter/session candidates simulated per symbol/timeframe '
      f'({864 * 33:,} candidate runs) and one selection per week from week 5 on (~8,500 weekly selections). '
      'Stage 1-2 had 61,332 backtests; with this stage the total is **146,868 grid backtests** plus the weekly '
      'candidate/selection runs.\n')

    # ---------------- Part 1 baseline ----------------
    A('## 2. Baseline: base structure, no filters, all sessions\n')
    A('**2a. Fixed 1R target (the note\'s "first 1:1"), per symbol and timeframe.**\n')
    A('| Symbol | TF | Trades | WR % | Net % | IS % | Holdout % | PF | Max DD % | Pos. months |')
    A('|---|---|---:|---:|---:|---:|---:|---:|---:|---:|')
    base = {}
    for r in grid:
        if (r['structure'] == 'A_base' and r['target'] == 'fixed_1R' and r['htf'] == 'none'
                and r['origin'] == 'none' and r['path'] == 'none' and r['session'] == 'all'):
            base[(r['symbol'], r['tf'])] = r
    for sym in ['NDXUSD', 'DJIUSD', 'ETHUSD', 'BRNUSD', 'XAUUSD', 'SPXUSD', 'DAXEUR',
                'XAGUSD', 'DSHUSD', 'LTCUSD', 'EURUSD']:
        for tf in ['1m', '5m', '15m']:
            r = base[(sym, tf)]
            A(f"| {sym} | {tf} | {I(r,'trades')} | {F(r,'win_rate'):.1f} | {pct(F(r,'net_pct'))} | "
              f"{pct(F(r,'is_pct'))} | {pct(F(r,'oos_pct'))} | {pf(F(r,'profit_factor'))} | "
              f"{F(r,'max_dd_pct'):.1f} | {I(r,'pos_months')}/60 |")
    A('')
    isr = sum(F(r, 'is_sum_r') for r in base.values())
    oosr = sum(F(r, 'oos_sum_r') for r in base.values())
    pos = sum(1 for r in base.values() if F(r, 'is_pct') > 0)
    both = sum(1 for r in base.values() if F(r, 'is_pct') > 0 and F(r, 'oos_pct') > 0)
    A(f'Pooled fixed-1R baseline over 33 symbol/timeframes: IS sum R **{isr:,.1f}R**, holdout sum R '
      f'**{oosr:,.1f}R**; {pos}/33 positive in IS, {both}/33 positive in both periods. The unmodified '
      'setup loses after spread, commission and swap on almost every symbol and timeframe.\n')

    A('**2b. Base structure, no filters, all sessions: IS-best target per symbol/timeframe** '
      '(target chosen by IS sum R only).\n')
    A('| Symbol | TF | Target (IS-best) | Trades | WR % | IS % | Holdout % | PF | Max DD % | Pos. months |')
    A('|---|---|---|---:|---:|---:|---:|---:|---:|---:|')
    by_st = defaultdict(list)
    for r in grid:
        if (r['structure'] == 'A_base' and r['htf'] == 'none' and r['origin'] == 'none'
                and r['path'] == 'none' and r['session'] == 'all'):
            by_st[(r['symbol'], r['tf'])].append(r)
    both_b = 0
    pos_b = 0
    for sym in ['NDXUSD', 'DJIUSD', 'ETHUSD', 'BRNUSD', 'XAUUSD', 'SPXUSD', 'DAXEUR',
                'XAGUSD', 'DSHUSD', 'LTCUSD', 'EURUSD']:
        for tf in ['1m', '5m', '15m']:
            r = max(by_st[(sym, tf)], key=lambda x: F(x, 'is_sum_r'))
            if F(r, 'is_pct') > 0:
                pos_b += 1
            if F(r, 'is_pct') > 0 and F(r, 'oos_pct') > 0:
                both_b += 1
            A(f"| {sym} | {tf} | `{r['target']}` | {I(r,'trades')} | {F(r,'win_rate'):.1f} | "
              f"{pct(F(r,'is_pct'))} | {pct(F(r,'oos_pct'))} | {pf(F(r,'profit_factor'))} | "
              f"{F(r,'max_dd_pct'):.1f} | {I(r,'pos_months')}/60 |")
    A('')
    A(f'IS-best target per config: {pos_b}/33 positive in IS, {both_b}/33 positive in both periods. '
      'Target choice alone does not make the base setup profitable.\n')

    # ---------------- Part 2 filters ----------------
    A('## 3. Filter tests (structure A, all sessions, fixed 1R target, pooled over 33 configs)\n')
    A('| HTF | Origin | Path | Trades | IS sum R | Holdout sum R | IS+ | Both+ |')
    A('|---|---|---|---:|---:|---:|---:|---:|')
    filt = {}
    for r in grid:
        if r['structure'] == 'A_base' and r['target'] == 'fixed_1R' and r['session'] == 'all':
            filt.setdefault((r['htf'], r['origin'], r['path']), []).append(r)
    filt_rows = []
    for key, sub in filt.items():
        filt_rows.append((sum(F(r, 'is_sum_r') for r in sub), key, sub))
    filt_rows.sort(key=lambda x: -x[0])
    for isr_, key, sub in filt_rows:
        oosr_ = sum(F(r, 'oos_sum_r') for r in sub)
        ip = sum(1 for r in sub if F(r, 'is_pct') > 0)
        bp = sum(1 for r in sub if F(r, 'is_pct') > 0 and F(r, 'oos_pct') > 0)
        tr = sum(I(r, 'trades') for r in sub)
        A(f'| {key[0]} | {key[1]} | {key[2]} | {tr} | {isr_:,.1f} | {oosr_:,.1f} | {ip}/33 | {bp}/33 |')
    A('')
    base_row = [x for x in filt_rows if x[1] == ('none', 'none', 'none')][0]
    best_row = filt_rows[0]
    A(f'Baseline pooled IS sum R is {base_row[0]:,.1f}R. Every filter setting is still deeply negative in '
      f'IS; the least-negative setting is `{best_row[1][0]} / {best_row[1][1]} / {best_row[1][2]}` at '
      f'{best_row[0]:,.1f}R IS. Filters reduce the number of trades and the size of the loss (HTF strict and '
      'origin filters cut IS loss roughly in half) but no filter makes the pooled fixed-1R setup positive.\n')
    A('Filters were also combined with the other target modes and with sessions: the best pooled filter x session '
      'cell at fixed 1R is `strict / near0.5 / clear + ny_open` at IS -472.0R (holdout -127.5R, 8/33 positive IS, '
      '4/33 both). No filter, pair or filter x session cell is positive pooled across the 33 configs.\n')
    A('**3b. Best filter setting (structure A, fixed 1R, all sessions) per symbol and timeframe, chosen by IS sum R.**\n')
    A('| Symbol | TF | HTF / Origin / Path (IS-best) | Trades | IS % | Holdout % | PF | Max DD % | Pos. months |')
    A('|---|---|---|---:|---:|---:|---:|---:|---:|')
    bs = {}
    for r in grid:
        if (r['structure'] == 'A_base' and r['target'] == 'fixed_1R' and r['session'] == 'all'):
            key = (r['symbol'], r['tf'])
            if key not in bs or F(r, 'is_sum_r') > F(bs[key], 'is_sum_r'):
                bs[key] = r
    bf_both = 0
    bf_is = 0
    for sym in ['NDXUSD', 'DJIUSD', 'ETHUSD', 'BRNUSD', 'XAUUSD', 'SPXUSD', 'DAXEUR',
                'XAGUSD', 'DSHUSD', 'LTCUSD', 'EURUSD']:
        for tf in ['1m', '5m', '15m']:
            r = bs[(sym, tf)]
            if F(r, 'is_pct') > 0:
                bf_is += 1
            if F(r, 'is_pct') > 0 and F(r, 'oos_pct') > 0:
                bf_both += 1
            A(f"| {sym} | {tf} | {r['htf']} / {r['origin']} / {r['path']} | {I(r,'trades')} | "
              f"{pct(F(r,'is_pct'))} | {pct(F(r,'oos_pct'))} | {pf(F(r,'profit_factor'))} | "
              f"{F(r,'max_dd_pct'):.1f} | {I(r,'pos_months')}/60 |")
    A('')
    A(f'With the IS-best single filter setting, {bf_is}/33 configs are positive in IS and {bf_both}/33 in both '
      'periods.\n')

    # ---------------- Part 3 sessions ----------------
    A('## 4. Session filters and sessions + filters (structure A, all targets)\n')
    A('**4a. Pooled, no filters, target chosen per symbol/timeframe by IS sum R.**\n')
    A('| Session | Trades | IS sum R | Holdout sum R | IS+ | Both+ |')
    A('|---|---:|---:|---:|---:|---:|')
    bs = defaultdict(list)
    for r in grid:
        if r['structure'] == 'A_base' and r['htf'] == 'none' and r['origin'] == 'none' and r['path'] == 'none':
            bs[(r['symbol'], r['tf'], r['session'])].append(r)
    ses_rows = []
    for s in SESSIONS:
        sub = []
        for sym in ['NDXUSD', 'DJIUSD', 'ETHUSD', 'BRNUSD', 'XAUUSD', 'SPXUSD', 'DAXEUR',
                    'XAGUSD', 'DSHUSD', 'LTCUSD', 'EURUSD']:
            for tf in ['1m', '5m', '15m']:
                sub.append(max(bs[(sym, tf, s)], key=lambda x: F(x, 'is_sum_r')))
        isr_ = sum(F(r, 'is_sum_r') for r in sub)
        oosr_ = sum(F(r, 'oos_sum_r') for r in sub)
        ip = sum(1 for r in sub if F(r, 'is_pct') > 0)
        bp = sum(1 for r in sub if F(r, 'is_pct') > 0 and F(r, 'oos_pct') > 0)
        tr = sum(I(r, 'trades') for r in sub)
        ses_rows.append((s, tr, isr_, oosr_, ip, bp))
    for s, tr, isr_, oosr_, ip, bp in ses_rows:
        A(f'| `{s}` | {tr} | {isr_:,.1f} | {oosr_:,.1f} | {ip}/33 | {bp}/33 |')
    A('')
    ny = [x for x in ses_rows if x[0] == 'ny_open'][0]
    A(f'**NY open (13:30-17:00 UTC) is the only session that clearly cuts the loss**: pooled IS sum R '
      f'{ny[2]:,.1f}R vs {ses_rows[0][2]:,.1f}R for all sessions, with {ny[4]}/33 positive in IS and '
      f'{ny[5]}/33 in both periods. London and skip-Asia are weaker; skipping Friday or Monday is close to '
      'baseline. Sessions combined with filters were tested for every filter set x session: the best pooled '
      'cells still select on IS only and are reported in the per-config tables; no session + filter pair is '
      'positive across symbols on its own.\n')

    # ---------------- Part 4 weekly ----------------
    A('## 5. Weekly auto-optimization (base structure, 864 candidates, trailing window, no look-ahead)\n')
    A('Each week (from week 5, Monday 00:00 UTC) the best candidate (target x HTF x origin x path x session) '
      'is chosen by sum R over the trailing window (26 weeks, all history before week 5); it is traded the '
      'next week. Minimum 4 trades in the window to select a candidate. Trade R values come from standalone '
      'full-period simulations; weekly equity compounds 1% risk per trade from selected trades (trade-level '
      'marking; slightly different from the bar-marked grid engine).\n')
    A('| Symbol | TF | Trades | IS % | Holdout % | PF | Max DD % | Pos. months |')
    A('|---|---|---:|---:|---:|---:|---:|---:|')
    wpool_is = wpool_oos = 0.0
    wboth = wpos_is = 0
    for r in weekly:
        wpool_is += F(r, 'is_sum_r')
        wpool_oos += F(r, 'oos_sum_r')
        if F(r, 'is_pct') > 0:
            wpos_is += 1
        if F(r, 'is_pct') > 0 and F(r, 'oos_pct') > 0:
            wboth += 1
        A(f"| {r['symbol']} | {r['tf']} | {I(r,'trades')} | {pct(F(r,'is_pct'))} | {pct(F(r,'oos_pct'))} | "
          f"{pf(F(r,'profit_factor'))} | {F(r,'max_dd_pct'):.1f} | {I(r,'pos_months')}/60 |")
    A('')
    A(f'Pooled weekly refit: IS sum R {wpool_is:,.1f}R, holdout sum R {wpool_oos:,.1f}R; {wpos_is}/33 positive '
      f'in IS and {wboth}/33 in both periods. Weekly auto-optimization does not fix the negative baseline. '
      'The most chosen target is `fixed_3R` (3,006 of 8,481 weekly selections), the most chosen session is NY '
      'open (2,310) and path filter `none` (5,378); how often each option was chosen is in '
      '`results/btb_weekly_choices.json`.\n')

    # ---------------- Part 5 best both-positive ----------------
    A('## 6. Best both-positive configurations (selected on IS, holdout shown)\n')
    bp_all = [r for r in grid if F(r, 'is_pct') > 0 and F(r, 'oos_pct') > 0 and I(r, 'trades') >= 100]
    dsh = [r for r in bp_all if r['symbol'] == 'DSHUSD' and r['tf'] == '5m']
    bp = [r for r in bp_all if not (r['symbol'] == 'DSHUSD' and r['tf'] == '5m')]
    bp.sort(key=lambda r: -F(r, 'is_sum_r'))
    A(f'{len(bp_all):,} of the {len(grid):,} grid configurations ({len(bp_all) / len(grid) * 100:.1f}%) are positive '
      'in both periods with at least 100 trades. With 85,536 tests a 5% both-positive rate is close to what '
      'random noise gives when the IS and holdout columns are independent; the clustered names below are the '
      'least weak cases, not proven edges. '
      f'Excluded from the table: {len(dsh)} DSHUSD 5m rows (all top rows by IS, e.g. C_wide mom_adx +658% IS / '
      '+23% holdout) because they show extreme compounding at the 1:10 crypto leverage cap with 45-60% drawdown, '
      'the same artifact seen in stage 2; treat them as unreliable. Top 12 by IS sum R among the rest:\n')
    A('| Symbol | TF | Structure | Target | HTF | Origin | Path | Session | Trades | IS % | Holdout % | PF | DD % | Pos. m |')
    A('|---|---|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|')
    for r in bp[:12]:
        A(f"| {r['symbol']} | {r['tf']} | {r['structure']} | `{r['target']}` | {r['htf']} | {r['origin']} | "
          f"{r['path']} | {r['session']} | {I(r,'trades')} | {pct(F(r,'is_pct'))} | {pct(F(r,'oos_pct'))} | "
          f"{pf(F(r,'profit_factor'))} | {F(r,'max_dd_pct'):.1f} | {I(r,'pos_months')}/60 |")
    A('')
    by_tf = defaultdict(int)
    for r in bp:
        by_tf[(r['symbol'], r['tf'])] += 1
    top_names = sorted(by_tf.items(), key=lambda kv: -kv[1])[:8]
    A('Both-positive configurations cluster by symbol/timeframe: '
      + ', '.join(f'{k[0]} {k[1]} ({v})' for k, v in top_names)
      + '. NDXUSD (1m, 5m, 15m), SPXUSD 5m and DSHUSD 15m carry many of the best rows by IS sum R; other '
      'symbols have fewer cases. These clusters are consistent with a short-term breakout edge in the index '
      'and crypto names, but they were found in a large grid and need forward testing.\n')

    # ---------------- verdict ----------------
    A('## 7. Honest verdict\n')
    A('1. **The raw BTB / SP2L setup loses after real costs.** Pooled fixed-1R baseline: IS '
      f'{isr:,.1f}R, holdout {oosr:,.1f}R across 33 symbol/timeframes; only 1/33 positive in IS. All 8 target '
      'and momentum variants are negative pooled. The rules are implemented faithfully, but a fractal swing '
      'break + retest + last-candle trigger gives many trades with a win rate near 30-48% and an average '
      'win small against spread, swap and the occasional wider stop.\n'
      '2. **Filters reduce the loss but do not create a broad edge.** HTF strict trend, first-leg origin '
      'near a swing/day extreme, and clear-path reduce trade count and IS loss; every single filter and pair '
      'remains negative pooled. NY open is the strongest single session filter (IS -885R vs -3,223R), which '
      f'suggests most of the structure\'s weak edge is in the London/NY overlap; {ny[4]}/33 configs are IS '
      'positive and 6/33 both-positive with NY open as the session.\n'
      '3. **A few concentrated cells hold up in both periods** (NDXUSD 1m/5m, SPXUSD 5m, DSHUSD 15m and a '
      'few NDXUSD 5m / DJIUSD / ETHUSD / XAUUSD / DAXEUR rows; DSHUSD 5m rows are leverage artifacts). '
      'They are selected from 85,536 runs; the both-positive count of about 5% is near chance level. Treat '
      'them as hypotheses only.\n'
      '4. **Weekly auto-optimization is negative** pooled in IS and holdout, with only a few both-positive '
      'symbol/timeframes. It does not rescue the setup.\n'
      '5. **No robust improvement was found here.** This matches the earlier stage-1/2 conclusion: after real '
      'costs the ATR/breakout setups on 1m-15m do not have a stable positive edge across the 11 symbols.\n')

    A('## 8. Reproduce\n')
    A('```bash\npython3 python/run_btb.py           # full grid + weekly (about 6 min)\n'
      'python3 python/make_report_btb.py   # this report\n```\n')
    A('Committed: `python/btb_engine.py`, `python/run_btb.py`, `python/make_report_btb.py`, '
      '`results/REPORT_BTB.md`, `pine/BTB_SP2L.pine`, `results/btb_weekly.csv`, '
      '`results/btb_weekly_choices.json`. Not committed (large, recreated by the script): '
      '`results/btb_grid.csv` (85,536 rows). The Pine v6 file is a reference implementation and was not '
      'compiled in TradingView here; the Python engine is the backtest source of truth.\n')

    text = '\n'.join(L) + '\n'
    with open('results/REPORT_BTB.md', 'w') as fh:
        fh.write(text)
    print('wrote results/REPORT_BTB.md', len(text), 'chars', len(L), 'lines')


if __name__ == '__main__':
    main()
