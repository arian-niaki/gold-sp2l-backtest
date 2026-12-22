"""Build results/REPORT_SCALP_FILTERS_PROP.md from the two prop CSV files."""
import csv

S1 = list(csv.DictReader(open('results/prop_scalp_filters.csv')))
S2 = list(csv.DictReader(open('results/prop_ndx_filters.csv')))
F = lambda r, k: float(r[k])
I = lambda r, k: int(float(r[k]))


def fmt(x, n=1):
    return f'{x:.{n}f}'


def table(rows, lead=None):
    lead = lead or []
    lh = ''.join(f'{h} | ' for h, _ in lead)
    ls = ''.join('---|' for _ in lead)
    hdr = (f'| {lh}Filter | Tr (IS/HO) | WR% | IS% | HO% | PF | MaxDD% | MaxDay% | '
           'B5@1% | B12@1% | B5@0.5% | B12@0.5% | B5@3% | B12@3% | Streak | +Mon | Tick% | Wknd |\n')
    sep = '|' + '---|' * (len(lead) + 18) + '\n'
    out = [hdr, sep]
    for r in rows:
        mark = ' **SEL**' if r.get('selected') == '1' else ''
        lv = ''.join(f'{r[k]} | ' for _, k in lead)
        out.append(
            f"| {lv}{r['filter']}{mark} | {r['trades']} ({r['trades_is']}/{r['trades_oos']}) | "
            f"{fmt(F(r,'win_rate'))} | {fmt(F(r,'is_pct'))} | {fmt(F(r,'oos_pct'))} | "
            f"{fmt(F(r,'profit_factor'),2)} | {fmt(F(r,'max_dd_pct'))} | {fmt(F(r,'max_daily_dd_pct'))} | "
            f"{fmt(F(r,'breach5_pct'))} | {fmt(F(r,'breach12_pct'),0)} | {fmt(F(r,'breach5_05'))} | "
            f"{fmt(F(r,'breach12_05'),0)} | {fmt(F(r,'breach5_3'))} | {fmt(F(r,'breach12_3'),0)} | "
            f"{r['max_loss_streak']} | {r['pos_months']} | {fmt(F(r,'tick_share_pct'))} | {r['weekend_trades']} |\n")
    return ''.join(out)


def short_table(rows):
    hdr = ('| Target | Filter | Tr (IS/HO) | WR% | IS% | HO% | PF | MaxDD% | MaxDay% | '
           'B5@1% | B12@1% | B5@0.5 | B12@0.5 | B5@3 | B12@3 | Streak | +Mon | Tick% |\n')
    sep = '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n'
    out = [hdr, sep]
    for r in rows:
        mark = ' **SEL**' if r.get('selected') == '1' else ''
        out.append(
            f"| {r['target']} | {r['filter']}{mark} | {r['trades']} ({r['trades_is']}/{r['trades_oos']}) | "
            f"{fmt(F(r,'win_rate'))} | {fmt(F(r,'is_pct'))} | {fmt(F(r,'oos_pct'))} | "
            f"{fmt(F(r,'profit_factor'),2)} | {fmt(F(r,'max_dd_pct'))} | {fmt(F(r,'max_daily_dd_pct'))} | "
            f"{fmt(F(r,'breach5_pct'))} | {fmt(F(r,'breach12_pct'),0)} | {fmt(F(r,'breach5_05'))} | "
            f"{fmt(F(r,'breach12_05'),0)} | {fmt(F(r,'breach5_3'))} | {fmt(F(r,'breach12_3'),0)} | "
            f"{r['max_loss_streak']} | {r['pos_months']} | {fmt(F(r,'tick_share_pct'))} |\n")
    return ''.join(out)


configs = [
    ('DAXEUR', '15m', 'ATR20x3.5_fixed_3R_be1R'),
    ('DAXEUR', '60m', 'ATR10x1.5_fixed_3R'),
    ('ETHUSD', '60m', 'ATR13x4.0_trail'),
    ('ETHUSD', '15m', 'ATR12x5.0_trail'),
]

L = []
A = L.append
A('# ATR scalp filters and NDX SP2L+BTB for the SGB prop challenge\n\n')
A('Date: 2026-12-22. Repo: `arian-niaki/gold-sp2l-backtest`. Data, costs, 1% base risk, '
  'stop-first rule, 1:10 crypto cap and split are the same as the earlier studies: '
  'in-sample (IS) 2021-01-01..2024-06-30, holdout 2024-07-01..2025-12-31. Filter selection '
  'uses IS only; holdout is reported and never used to choose a filter.\n\n')
A('## SGB rules and how they are checked\n\n')
A('- Daily loss limit 5% of day-start balance, reset at 00:00 broker time. Assumption: '
  'data timestamps are UTC and UTC is the broker day. Drawdown is measured on **closed-trade '
  'realized equity**, not intrabar mark-to-market. The breach numbers are therefore a lower '
  'bound; intrabar equity would breach at least as often.\n')
A('- Total loss limit 12% of initial balance (`equity <= 8,800` from 10,000). '
  '`B12` is 100% if the single simulated account path hits it, otherwise 0%. It is not a '
  'Monte Carlo distribution.\n')
A('- Risk per trade tested at 1% (base), 0.5% and 3%. For 0.5% and 3% the trade R series from '
  'the 1%-risk run is rescaled on equity (`pnl = equity * risk * R`). This is exact for the '
  'closed-trade path when position size is R-normalized, but the 3% ETH series can exceed the '
  '1:10 leverage cap assumed in the base simulator; treat 3% ETH as an optimistic approximation.\n')
A('- Tick-scalp rule: profit from trades opened and closed in under 30 seconds must be <= 20% of '
  'the stage target. `Tick%` is under-30-second net P&L divided by total net P&L. Every tested '
  'trade lasts at least one base bar (>= 1 minute on NDX 1m, >= 15 minutes on scalp), so '
  '`Tick% = 0.0` in every row: the tick rule is automatically satisfied.\n')
A('- Crypto weekends: SGB forbids crypto weekend trading. `Wknd` counts entries on Saturday or '
  'Sunday UTC. For ETHUSD any row with `Wknd > 0` violates the rule. DAXEUR has no Saturday bars; '
  'its Sunday bars are the normal weekly index open, so `Wknd` is informational only for DAXEUR.\n')
A('- 5% daily breach is reported as the share of traded days whose realized day drawdown reached 5%. '
  '`MaxDay%` is the worst realized day drawdown. `MaxDD%` is peak-to-trough total realized equity '
  'drawdown; `Streak` is max consecutive losing trades; `+Mon` is positive calendar months out of 60.\n\n')

A('## Exact filter definitions\n\n')
A('**Multi-timeframe trend and momentum.** On the higher timeframe (HTF): EMA50 and EMA200 of '
  'HTF close; `price>EMA` uses base close against the last closed HTF EMA; slope = EMA now minus '
  'EMA 5 HTF bars ago (positive for long, negative for short); structure = strict fractal swing '
  'structure (higher highs and higher lows = +1, lower highs and lower lows = -1, same code as '
  '`run_btb.htf_dirs`); RSI(14) > 50 for long / < 50 for short; ADX(14) >= 20 for both. HTF values '
  'are mapped to the base bar only from HTF bars closed at the base close. TASK 1 uses 1h and 4h; '
  'TASK 2 uses 5m, 15m and 1h.\n\n')
A('**Ichimoku 10/30/60/30.** Tenkan = (10-bar high + 10-bar low)/2, Kijun = (30-bar high + '
  '30-bar low)/2, Senkou A = (Tenkan+Kijun)/2, Senkou B = (60-bar high + 60-bar low)/2; cloud at '
  'bar i is Senkou A/B computed 30 bars earlier (no look-ahead). Components: `cloud` = close above '
  'the cloud top (long) or below the cloud bottom (short); `color` = Senkou A > Senkou B for long, '
  'opposite for short; `tk` = Tenkan > Kijun for long, opposite for short; `chikou` = close > '
  'close 30 bars ago for long, opposite for short; `twist` = cloud colour now aligned with direction '
  'and opposite to the colour 10 bars ago; `kijun_near` = |close-Kijun| <= 1 ATR(14) (both sides); '
  '`kijun_side` = close above/below Kijun. LTF cloud uses the same Ichimoku cloud rule on the '
  'smaller timeframe (5m for 15m entries, 15m for 60m entries; 5m source for NDX 1m).\n\n')
A('**Important levels.** Prior day high/low (previous UTC day), prior calendar week high/low '
  '(Monday-start weeks), previous completed session high/low for Asia 00:00-07:00, London '
  '07:00-16:00 and New York 13:30-21:00 UTC (the nearest previous session barrier above/below '
  'price is used), round numbers (DAX 100, ETH 50, NDX 50), swing high/low (100-bar rolling '
  'extreme confirmed 5 bars back), and current UTC day open. For each level family: '
  '`clear05` / `clear10` / `clear15` = distance to the nearest barrier in the trade direction is '
  'at least 0.5 / 1.0 / 1.5 ATR(14) (skip trades into a level); `target` = nearest barrier is '
  'between 0.5 and 1.5 ATR away (trade targets a level); `reclaim` = close crossed prior day or '
  'prior week high (long) in the last 5 bars or low (short); `dopen_side` = close above/below the '
  'day open; `all_clear05/10/15` and `all_target` require the condition in all five barrier '
  'families (PD, PW, session, round, swing). `all_clear*` passes if no barrier exists in that '
  'direction.\n\n')
A('**Combinations.** Within each family, fixed combinations were tested (HTF EMA/slope/structure/'
  'momentum combos, multi-HTF agreement; Ichimoku cloud+colour, cloud+Tenkan/Kijun, cloud+Chikou, '
  'colour+TK+Chikou, all six, cloud+LTF cloud; level family and all-clear/reclaim combos). '
  'Cross-family combinations were built on IS only: for each config/target the top two HTF, top '
  'two Ichimoku and top two level filters by IS net% (minimum 30 IS trades in TASK 1, 20 in TASK 2) '
  'were combined pairwise and as a triple. The best IS row among all tested rows (same minimum '
  'trade count) is marked **SEL**. The holdout is never used for selection.\n\n')

# ---------------------------------------------------------------------------
A('## TASK 1 - ATR scalp on DAXEUR and ETHUSD\n\n')
A(f'Configurations tested in TASK 1: **{len(S1)}** (baseline, every single filter, fixed family '
  'combinations, 13 IS-selected cross-family combinations per config, plus the no-weekend prop '
  'variants and two no-weekend combinations for ETHUSD). Full table: `results/prop_scalp_filters.csv`.\n\n')
A('### Baseline (the earlier best ATR configs)\n\n')
base_rows = [r for r in S1 if r['filter'] == 'baseline']
A(table(base_rows, [('Symbol', 'symbol'), ('TF', 'tf'), ('Setup', 'setup')]))
A('\nBaseline reproductions match the earlier ATR study (DAXEUR 15m IS +131.9% / HO +38.2%; '
  'DAXEUR 60m +83.2% / +27.5%; ETHUSD 60m +125.2% / +49.0%; ETHUSD 15m +175.4% / -13.4%; '
  'small differences from the prior report are closed-trade accounting/rounding).\n\n')
A('### Top IS rows per config (minimum 30 IS trades)\n\n')
A('Each table shows the baseline and the top five filters by IS net%, including the **SEL** row. '
  'Every row with all columns is in the CSV.\n\n')
for sym, tf, setup in configs:
    rr = [r for r in S1 if r['symbol'] == sym and r['tf'] == tf]
    base = [r for r in rr if r['filter'] == 'baseline']
    q = [r for r in rr if r['filter'] != 'baseline' and I(r, 'trades_is') >= 30]
    q.sort(key=lambda r: F(r, 'is_pct'), reverse=True)
    sel = [r for r in rr if r.get('selected') == '1']
    show = []
    seen = set()
    for r in base + sel + q[:5]:
        if r['filter'] not in seen:
            seen.add(r['filter'])
            show.append(r)
    A(f'**{sym} {tf} {setup}**\n\n')
    A(table(show))
    A('\n')
A('### TASK 1 prop-compliance check\n\n')
A('Rows below pass the realized 5% daily and 12% initial-balance limits at 1% risk, have PF > 1, '
  'positive holdout, and for ETHUSD have zero weekend trades. These are not necessarily the IS-best '
  'rows; they show every filter that survives the prop checks at 1% risk.\n\n')
safe1 = []
for sym, tf, setup in configs:
    rr = [r for r in S1 if r['symbol'] == sym and r['tf'] == tf and r['filter'] != 'baseline'
          and I(r, 'trades_is') >= 30 and F(r, 'breach5_pct') == 0 and F(r, 'breach12_pct') == 0
          and F(r, 'profit_factor') > 1 and F(r, 'oos_pct') > 0]
    if sym == 'ETHUSD':
        rr = [r for r in rr if r['weekend_trades'] == '0']
    rr.sort(key=lambda r: F(r, 'oos_pct'), reverse=True)
    safe1.extend(rr[:4])
A(table(safe1, [('Symbol', 'symbol'), ('TF', 'tf'), ('Setup', 'setup')]) if safe1 else 'No row passes all these checks.\n')
A('\n**TASK 1 verdict.** No filter makes the ATR scalp reliably prop-usable. Every IS-selected row '
  'fails at least one SGB check at 1% risk (DAXEUR 15m and 60m selected rows have daily 5% breach '
  'rates of 0.2-0.3%; ETHUSD rows still contain weekend trades; ETHUSD 15m selected has negative '
  'holdout). A small number of non-selected rows survive the closed-trade checks at 1% risk: '
  'DAXEUR 60m `lvl_all_clear10` (IS +118.4%, HO +15.1%, PF 1.13, maxDD 25.5%, max day 4.8%, '
  '0% daily/total breach at 0.5% and 1%, but 14.5% daily-breach and 100% 12%-breach at 3%) and '
  'DAXEUR 15m `ichi_color` (IS +25.3%, HO +30.6%, PF 1.08, maxDD 42.7%, max day 4.4%). The 4.8% '
  'worst day has almost no buffer below the 5% limit and would likely breach on intrabar '
  'mark-to-market, so these are marginal at 0.5-1% risk and not acceptable at 3%. ETHUSD fails '
  'the no-crypto-weekend rule unless weekends are explicitly excluded; after excluding weekends '
  'the ETHUSD 60m round-number variants still have a 0.3-0.4% daily-breach rate at 1%. '
  'At 3% risk every ETHUSD row with at least 30 IS trades has a nonzero 5% daily-breach rate, '
  'and 94 of 162 also hit the 12% total-loss limit.\n\n')

# ---------------------------------------------------------------------------
A('## TASK 2 - NDXUSD 1m SP2L + BTB combo\n\n')
A('Setup: BTB `A_base` structure (S=5, spike 1.0 ATR, retest window 24, leg lookback 12) and '
  'SP2L `B_tight` structure (S=3, spike 1.0 ATR, retest window 12, leg lookback 8) are generated '
  'by `btb_engine.gen_events` and merged into one event stream ("SP2L+BTB"), one position at a '
  'time. Entry at trigger-bar close, stop-first on every bar, costs as in the earlier studies '
  '(NDX spread 1.5 index points, no commission, no leverage cap), swap 0.015%/day. Target modes: '
  'fixed 1R, fixed 2R, fixed 3R, momentum target 3R if ADX>=25 and +DI>-DI else 1R (`mom_adx`), '
  '3R if the spike leg is strong and the pullback is shallow (`mom_leg`), either (`mom_either`), '
  'and half at 1R then stop to break-even, rest at 3R (`half_1R_BE_3R`). The custom simulator in '
  '`prop_engine.sim_events` reproduces the BTB stop-first/partial rules and adds fixed 2R.\n\n')
A(f'Configurations tested in TASK 2: **{len(S2)}** (21 unfiltered baseline rows: 3 setups x 7 '
  'targets; plus 7 targets x 90 filter variants including IS-selected cross-family combinations = '
  '651 total). Full table: `results/prop_ndx_filters.csv`.\n\n')
A('### Unfiltered baselines (all 3 setups x 7 targets)\n\n')
A(table([r for r in S2 if r['filter'] == 'baseline'], [('Setup', 'setup'), ('Target', 'target')]))
A('\nThe unfiltered NDX 1m event strategies lose about 95% of the account in the first half of '
  'IS and stop trading at the 5%-of-start equity floor; they never reach the holdout. Trade counts '
  'shown are all IS (HO = 0) for that reason.\n\n')
A('### Best IS-selected rows per target (minimum 20 IS trades)\n\n')
A('Each row is the best IS result across all filter variants for that target; **SEL** marks the '
  'chosen row. Filter names in this table omit the baseline prefix `SP2L+BTB`.\n\n')
ndx_show = []
for t in ['fixed_1R', 'fixed_2R', 'fixed_3R', 'mom_adx', 'mom_leg', 'mom_either', 'half_1R_BE_3R']:
    rr = [r for r in S2 if r['setup'] == 'SP2L+BTB' and r['target'] == t and r['selected'] == '1']
    ndx_show.extend(rr)
A(short_table(ndx_show))
A('\n### Top IS rows per target (minimum 20 IS trades, selected marker)\n\n')
for t in ['fixed_1R', 'fixed_2R', 'fixed_3R', 'mom_adx', 'mom_leg', 'mom_either', 'half_1R_BE_3R']:
    rr = [r for r in S2 if r['setup'] == 'SP2L+BTB' and r['target'] == t
          and r['family'] != 'baseline' and I(r, 'trades_is') >= 20]
    rr.sort(key=lambda r: F(r, 'is_pct'), reverse=True)
    show = []
    seen = set()
    for r in rr[:5]:
        if r['filter'] not in seen:
            seen.add(r['filter'])
            show.append(r)
    A(f'**{t}**\n\n')
    A(short_table(show))
    A('\n')
A('Holdout-positive rows with at least 20 IS trades (sorted by holdout): there are only two rows '
  'that also pass the 1% daily and 12% prop checks, and both are negative in IS: '
  '`mom_adx` with `X_ichi_htf_5m_cloud+lvl_pw_target` (IS -4.3%, HO +10.0%, PF 1.04, maxDD 12.6%, '
  'max day 3.2%), and `half_1R_BE_3R` with `X_ichi_all6+lvl_pw_target` (IS -3.9%, HO +4.6%, '
  'PF 1.03, maxDD 5.9%, max day 1.3%). All strongly positive holdout rows come from filters that '
  'lose 88-94% in IS and already hit the 12% total-loss limit, so they are not valid selections '
  'or evidence of an edge.\n\n')
A('**TASK 2 verdict.** The NDXUSD 1m SP2L+BTB combination is not prop-usable. Unfiltered it loses '
  '~95% in IS and breaches both the 5% daily and 12% total limits almost immediately. Filtering '
  'reduces trade count but the best IS-selected variants are flat-to-negative in IS, mostly stop '
  'trading before the holdout or fail the 12% limit, and none has a stable positive IS-to-holdout '
  'edge. The only two 1%-prop-safe rows lose in IS. No risk setting (0.5%, 1%, 3%) rescues it.\n\n')

A('## Overall verdict for the SGB prop challenge\n\n')
A('- **TASK 1 ATR scalp:** not good enough. The earlier profitable DAXEUR/ETHUSD configs have '
  'PF 1.06-1.34 and large drawdowns; the new filters improve some periods but no filter passes '
  'the SGB daily/12%/crypto-weekend rules out of sample at the IS-selected settings. The best '
  'closed-trade candidate is DAXEUR 60m `lvl_all_clear10` at 0.5-1% risk (daily breach 0%, 12% '
  'breach 0%, IS +118.4%, HO +15.1%, PF 1.13, maxDD 25.5%, worst day 4.8%). It is marginal, not '
  'robust: 4.8% is too close to the 5% limit, max consecutive losses 15, and 3% risk breaches '
  'the 12% limit (100%) and 5% daily limit (14.5% of days). Do not run 3% risk. If tested at all, '
  'use <=0.5-1% and a hard daily kill switch, and treat it as unproven because intrabar drawdown '
  'is not modeled.\n')
A('- **TASK 2 NDX 1m SP2L+BTB:** not prop-usable at any tested risk. Baseline blows through both '
  'limits in IS; filters do not produce a positive IS-selected edge. Do not use.\n')
A('- **Risk settings:** 3% risk breaches the 12% limit on 241 of 334 TASK 1 rows and 633 of 651 '
  'TASK 2 rows, and sharply raises daily breaches (for example selected DAXEUR rows reach 14-16% '
  'of days breaching 5%). 0.5% risk avoids the 5% daily and 12% total breaches for the best '
  'DAXEUR rows on closed trades but does not create an edge by itself. 1% risk is the maximum '
  'worth simulating, and only with an automated daily-loss stop and no crypto weekend trading.\n')
A('- Tick-scalp rule: satisfied everywhere (`Tick% = 0.0`), because all trades last >= 1 minute. '
  'Crypto weekend rule: ETHUSD baseline/selected rows contain 98-559 weekend trades and violate '
  'the rule; only explicit no-weekend variants comply, and they still fail other prop checks.\n\n')
A('## Files\n\n')
A('- `results/REPORT_SCALP_FILTERS_PROP.md` - this report\n')
A('- `results/prop_scalp_filters.csv` - all TASK 1 filter rows (334 rows)\n')
A('- `results/prop_ndx_filters.csv` - all TASK 2 rows (651 rows)\n')
A('- `python/prop_engine.py` - features, filters, event simulator, prop evaluator\n')
A('- `python/run_prop.py` - runs both grids\n')
A('- `python/make_report_prop.py` - builds this report\n')
A('\nTotal configurations tested: **985** (334 TASK 1 + 651 TASK 2), including baselines and '
  'IS-selected cross-family combinations.\n')

open('results/REPORT_SCALP_FILTERS_PROP.md', 'w').write(''.join(L))
print('wrote report', len(''.join(L)), 'chars')
