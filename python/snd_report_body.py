"""Report text builder for make_report_snd.py (kept separate to keep files small)."""

def build_body(**kw):
    CUSTOM = kw['CUSTOM']
    F = kw['F']
    SESSIONS7 = kw['SESSIONS7']
    TAUGHT = kw['TAUGHT']
    agg = kw['agg']
    choices = kw['choices']
    filt_summary = kw['filt_summary']
    filter_sets = kw['filter_sets']
    fl = kw['fl']
    o1 = kw['o1']
    o1_best_target = kw['o1_best_target']
    o1_bp = kw['o1_bp']
    o1_by = kw['o1_by']
    o1_pool = kw['o1_pool']
    o2 = kw['o2']
    o2_base = kw['o2_base']
    o2_best = kw['o2_best']
    o2_bp = kw['o2_bp']
    o2_bp_all = kw['o2_bp_all']
    o2_by_cfg = kw['o2_by_cfg']
    o2_top = kw['o2_top']
    order_key = kw['order_key']
    pct = kw['pct']
    pf = kw['pf']
    tgt_rows = kw['tgt_rows']
    wk = kw['wk']
    wk_bp = kw['wk_bp']
    wk_by = kw['wk_by']
    wk_ex = kw['wk_ex']
    # =====================================================================
    L = []
    A = L.append
    A('# Supply & Demand Zones, Set-and-Forget and WOW — Backtest Report\n')
    A('**Data:** same 1-minute Dukascopy bid bars as stages 1-3 (11 symbols, '
      '2021-01-01..2025-12-30), resampled to 1m, 5m, 15m and 60m. **Costs and money '
      'management:** same as earlier stages (half spread each side, $4.20/lot round turn '
      'on EURUSD/XAUUSD/XAGUSD, 0.015% swap per calendar day, 1:10 crypto leverage cap, '
      '1% equity risk per trade, $10,000 per symbol/timeframe/config, stop trading below '
      '5% of start equity). **Split:** IS 2021-01-01..2024-06-30, holdout '
      '2024-07-01..2025-12-31. All target/filter/setup choices below use IS only; '
      'holdout is reported and never used to choose. The two source `.txt` files were '
      'not in the workspace; the rules were implemented from the detailed rule brief in '
      'the request.\n')

    # ---------------- rules ----------------
    A('## 1. Rules as implemented\n')
    A('**Book A (Supply & Demand, chapters 1-5).** Rally / Drop / Base. A base gives a '
      'zone: RBR/DBD continuation, DBR/RBD reversal; demand below price, supply above. '
      'ERC = body >= 80% of range and range >= 0.5 x ATR14; basing = body <= 50% and range '
      '<= 1.0 x ATR (or small marubozu, body >= 80%, range <= 0.5 ATR); wide-shadow '
      'candles are not bases. Zones use all base bodies plus the distal-side shadow (single '
      'bar: whole candle); proximal = near price, distal = far. QM/MPL, engulfing trigger, '
      'SR flip, fakeouts V1/V2/V3, continuation and 1R first / 3R on strong momentum are '
      'separate events.\n')
    A('**Book B (imbalance zones, set-and-forget, WOW).** A zone is entry leg (ERC) + base '
      '(1..6 basing bars) + exit leg (ERC) closing outside the base. It is valid only '
      'after that exit candle closes; a later close beyond the distal line invalidates '
      'it. Freshness: fresh = no touch, tested = one separate touch, used-up = two or more. '
      'Score 0..5: short base, strong departure (exit body >= 80% of range and close >= '
      '1.0 ATR beyond base, 2 points; >= 0.8 ATR, 1 point), ERC entry leg, narrow base, '
      'small base shadows. Set-and-forget = limit at proximal + 10% of zone width, stop '
      'at distal +/- 25% of width. Risk rules: minimum 2R, profit margin to the next '
      'opposing zone >= 3R, no HTF opposing zone before 3R, SD range position (long only '
      'in 0-30%, short only in 70-100% of the prior 20-day range), freshness, base count, '
      'zone width vs ATR, departure, ADX, time in zone. Over-extension = at least 3 CPs '
      'in the opposite direction in the trailing 10 days. WOW = LTF break-and-retest of a '
      'swing level while price is inside an active same-direction H4 zone. Nested entry = '
      'fresh LTF zone inside an active same-direction H4 zone.\n')
    A('**Multi-timeframe.** H4 (240m) is built from the 1m bars. HTF trend is strict '
      '(last two H4 swing highs and lows both higher/lower, fractal lookback 2) or EMA50 '
      'of the last closed H4 bar. HTF zones use the same zone rules with a displacement '
      'leg of body >= 60% of range (strict 80% gives only ~10 H4 zones in five years and '
      'is unusable); base-TF zones keep the strict 80% ERC. Only closed H4 bars are used. '
      'No look-ahead: a zone is active from the bar after its confirmation close; HTF '
      'features use the last closed H4 bar.\n')
    A('**Assumptions and deviations.** Opposing-zone targets/margins use the nearest '
      'active LTF or H4 opposing zone (fallback to H4); `next_zone` is the second nearest. '
      'A 3R margin is inactive when no opposing zone exists. A fresh limit fill is '
      'skipped if the fill bar also touches the stop; market entries fill at signal '
      'close, exits start next bar, stop is checked before target. QM is an SR-flip event '
      'tagged with a prior lower low (long) or higher high (short). Fakeout V1 sweeps the '
      'latest confirmed swing, V2 the prior 20-bar range, V3 is an outside bar closing in '
      'the outer 40%. Sessions UTC: all, London 07-16, NY open 13:30-17:00, NY afternoon '
      '17-21, skip Asia (no 00-07), skip Fri, skip Mon, skip_weekend in the engine. '
      'Crypto weekend bars are kept in `all`; the main grid does not filter weekends.\n')
    A('**Option 1 setups (taught):** `setforget_fresh` (fresh zone limit), `engulf_zone`, '
      '`tested_confirm` (second retest), `qm_mpl`, `sr_flip`, `fakeout_v1/v2/v3`, '
      '`cp_continuation` (RBR/DBD zone), `wow`, `oe_counter`, `momentum_location` (fresh '
      'zone, nested in same-direction H4 zone, HTF trend aligned, departure >= 1 ATR).\n')
    A('**Option 2 custom setups (from both books):** `sweep_fresh_htf` = fresh zone + '
      'liquidity sweep/reclaim in last 3 bars + inside active H4 zone; `bos_origin` = zone '
      'event after a break of structure in last 20 bars; `nested_htf` = fresh LTF zone '
      'inside active same-direction H4 zone; `sd_displacement` = fresh strong-departure '
      'zone + SD range + clear path; `quality_continuation` = fresh CP zone + HTF trend + '
      'departure >= 1 ATR + score >= 3 + 3R margin. Each has a written reason in the code '
      'comments: they require displacement, HTF location, a sweep or a structure break, '
      'which the books call the highest-quality conditions.\n')
    A('**Targets:** fixed 1R, 2R, 3R, nearest opposing zone, second opposing zone, and '
      '`mom_1R_3R` (3R if departure >= 1 ATR or ADX14 >= 25 with DI aligned, else 1R).\n')

    # ---------------- alternatives ----------------
    n_cfg = 44
    n_o1 = len(o1)
    n_o2 = len(o2)
    n_fl = len(fl)
    n_wk_cand = 4 * 252 * n_cfg
    n_sel = choices['total_selections']
    A('## 2. Alternatives tested\n')
    A(f'**{n_cfg} symbol/timeframe pairs** (11 symbols x 1m/5m/15m/60m). '
      f'Option 1: 17 setups x 6 targets x {n_cfg} = **{n_o1:,} backtests**. '
      f'Option 2: 5 custom setups x 6 targets x 2 quality profiles (standard / strict) x '
      f'3 HTF modes x 2 margin modes x 7 sessions x {n_cfg} = **{n_o2:,} backtests**. '
      f'Filters: 17 setups x 24 filter settings x 2 targets (2R, 3R) x 2 sessions '
      f'(all, NY open) x {n_cfg} = **{n_fl:,} backtests**. Weekly refit: 4 setups x 252 '
      f'candidates x {n_cfg} = **{n_wk_cand:,} candidate runs**, **{n_sel:,} weekly '
      f'selections**. Grid + filter total = **{n_o1 + n_o2 + n_fl:,}**; with weekly '
      f'candidate simulations **{n_o1 + n_o2 + n_fl + n_wk_cand:,}** runs.\n')

    # ---------------- Option 1 ----------------
    A('## 3. Option 1 — taught setups\n')
    A('**3a. Pooled over 44 symbol/timeframes; target chosen per setup by pooled IS sum R.**\n')
    A('| Setup | IS-best target | Trades | WR % | IS sum R | Holdout sum R | IS+ | Both+ |')
    A('|---|---|---:|---:|---:|---:|---:|---:|')
    for su in TAUGHT:
        a = o1_pool[su]
        A(f"| `{su}` | `{o1_best_target[su]}` | {a['trades']:,} | {a['wr']:.1f} | "
          f"{a['is_r']:,.1f} | {a['oos_r']:,.1f} | {a['is_pos']}/44 | {a['both']}/44 |")
    A('')
    ta = agg([r for r in o1 if r['setup'] in TAUGHT])
    A(f'All taught setups together: {ta["trades"]:,} trades, IS sum R **{ta["is_r"]:,.1f}R**, '
      f'holdout sum R **{ta["oos_r"]:,.1f}R**; {ta["is_pos"]}/3,168 rows positive in IS and '
      f'{ta["both"]}/3,168 in both periods ({100 * ta["both"] / 3168:.1f}% — close to '
      'chance for a large grid). Only `momentum_location` has a positive pooled IS result '
      'but it loses in holdout; `setforget_fresh` is slightly negative in IS and slightly '
      'positive in holdout. The other ten taught setups lose in both periods.\n')
    A('**3b. Pooled by target (taught setups only, 528 rows per target).**\n')
    A('| Target | Trades | IS sum R | Holdout sum R | IS+ | Both+ |')
    A('|---|---:|---:|---:|---:|---:|')
    for t, a in tgt_rows:
        A(f"| `{t}` | {a['trades']:,} | {a['is_r']:,.1f} | {a['oos_r']:,.1f} | "
          f"{a['is_pos']}/528 | {a['both']}/528 |")
    A('')
    A('No target fixes the taught setups. Target `next_zone` loses least in R but still '
      'loses; the 1R/2R/3R targets produce more trades and larger losses. This is the '
      'central result: taught zone and fakeout entries, taken mechanically after real '
      'costs, are not profitable across this basket.\n')

    # per-symbol tables for two key setups
    for su in ['momentum_location']:
        t = o1_best_target[su]
        A(f'**3c. Per symbol/timeframe — `{su}` at `{t}` (IS-best target; 1m/5m/15m '
          f'shown, 60m and `setforget_fresh`/other setups in '
          f'`snd_option1_symbols_a/b/c.csv`).**\n')
        A('| Symbol | TF | Trades | WR % | IS % | Holdout % | PF | Max DD % | Pos. months |')
        A('|---|---|---:|---:|---:|---:|---:|---:|---:|')
        for r in sorted(o1_by[(su, t)], key=order_key):
            if r['tf'] == '60m':
                continue
            A(f"| {r['symbol']} | {r['tf']} | {int(r['trades'])} | {F(r,'win_rate'):.1f} | "
              f"{pct(F(r,'is_pct'))} | {pct(F(r,'oos_pct'))} | {pf(F(r,'profit_factor'))} | "
              f"{F(r,'max_dd_pct'):.1f} | {int(r['pos_months'])}/60 |")
        A('')

    A('**3d. Best both-positive taught rows with at least 100 trades (top 10 by IS sum R).**\n')
    A('| Symbol | TF | Setup | Target | Trades | IS % | Holdout % | PF | DD % | +m |')
    A('|---|---|---|---|---:|---:|---:|---:|---:|---:|')
    for r in o1_bp[:10]:
        A(f"| {r['symbol']} | {r['tf']} | `{r['setup']}` | `{r['target']}` | "
          f"{int(r['trades'])} | {pct(F(r,'is_pct'))} | {pct(F(r,'oos_pct'))} | "
          f"{pf(F(r,'profit_factor'))} | {F(r,'max_dd_pct'):.1f} | {int(r['pos_months'])}/60 |")
    A('')
    A(f'{len(o1_bp)} of 3,168 taught rows are positive in both periods with >=100 trades. '
      'Most of the top rows are LTCUSD or DSHUSD (crypto, 1:10 leverage, 23-72% drawdown) '
      'or a single NDXUSD 5m fakeout row. These are hypotheses, not a broad edge.\n')

    # ---------------- Option 2 ----------------
    A('## 4. Option 2 — custom setups, multi-timeframe, filters and sessions\n')
    A('**4a. Pooled over 44 symbol/timeframes; exact config chosen per setup by pooled IS '
      'sum R. `fixed_3R std` = fixed 3R, standard profile, no HTF filter, margin3R, all '
      'sessions (shown for comparison).**\n')
    A('| Setup | IS-best config (target/profile/HTF/margin/session) | Trades | WR % | IS sum R | Holdout sum R | IS+ | Both+ | fixed_3R std IS / Holdout R |')
    A('|---|---|---:|---:|---:|---:|---:|---:|---:|')
    for su in CUSTOM:
        key, a, sub = o2_best[su]
        b = o2_base[su]
        A(f"| `{su}` | `{key[0]}/{key[1]}/{key[2]}/{key[3]}/{key[4]}` | {a['trades']:,} | "
          f"{a['wr']:.1f} | {a['is_r']:,.1f} | {a['oos_r']:,.1f} | {a['is_pos']}/44 | "
          f"{a['both']}/44 | {b['is_r']:,.1f} / {b['oos_r']:,.1f} |")
    A('')
    A('The custom setups also fail to give a broad edge: `sd_displacement`, `nested_htf` '
      'and `sweep_fresh_htf` are IS-positive under their IS-best config but lose in '
      'holdout pooled; `quality_continuation` is negative in both; `bos_origin` has a '
      'small positive IS and negative holdout. Across Option 2, '
      f'{len(o2_bp_all):,} of {n_o2:,} rows ({100*len(o2_bp_all)/n_o2:.1f}%) are both-positive '
      'with >=100 trades: near chance. '
      f'{sum(1 for r in o2_bp_all if r["symbol"]=="DSHUSD" and r["tf"]=="5m")} of these are '
      'DSHUSD 5m rows with extreme 1:10 compounding (e.g. IS +110,733% / holdout +1.8%); '
      'they are excluded from the table below as artifacts.\n')
    A('**4b. Per symbol/timeframe — `sweep_fresh_htf` at its IS-best config '
      '`fixed_2R/standard/none/margin3R/all`** (1m/5m/15m shown; 60m and other custom '
      'setups in `snd_option2_symbols_a.csv` and `_b.csv`).\n')
    A('| Symbol | TF | Trades | WR % | IS % | Holdout % | PF | Max DD % | Pos. months |')
    A('|---|---|---:|---:|---:|---:|---:|---:|---:|')
    key, a, sub = o2_best['sweep_fresh_htf']
    for r in sorted(sub, key=order_key):
        if r['tf'] == '60m':
            continue
        A(f"| {r['symbol']} | {r['tf']} | {int(r['trades'])} | {F(r,'win_rate'):.1f} | "
          f"{pct(F(r,'is_pct'))} | {pct(F(r,'oos_pct'))} | {pf(F(r,'profit_factor'))} | "
          f"{F(r,'max_dd_pct'):.1f} | {int(r['pos_months'])}/60 |")
    A('')
    A('**4c. Top both-positive custom rows with >=100 trades, DSHUSD 5m removed, '
      'duplicates collapsed (top 12 by IS sum R).**\n')
    A('| Symbol | TF | Setup | Target | Profile / HTF / Margin / Session | Trades | IS % | Holdout % | PF | DD % | +m |')
    A('|---|---|---|---|---|---:|---:|---:|---:|---:|---:|')
    for r in o2_top:
        A(f"| {r['symbol']} | {r['tf']} | `{r['setup']}` | `{r['target']}` | "
          f"{r['profile']}/{r['htf']}/{r['margin']}/{r['session']} | {int(r['trades'])} | "
          f"{pct(F(r,'is_pct'))} | {pct(F(r,'oos_pct'))} | {pf(F(r,'profit_factor'))} | "
          f"{F(r,'max_dd_pct'):.1f} | {int(r['pos_months'])}/60 |")
    A('')
    A(f'After removing DSHUSD 5m, {len(o2_bp):,} both-positive rows with >=100 trades '
      'remain. The top non-artifact rows are DSHUSD 15m `sd_displacement` (IS +235%, '
      'holdout +3.1%) and LTCUSD 1m `quality_continuation` (IS +168%, holdout +47.1%, DD '
      '40.9%). All are crypto at 1:10 leverage; none is a low-drawdown, multi-symbol '
      'edge.\n')

    # filters
    A('**4d. Filters on chosen setups** (target fixed 3R, all sessions, pooled over 44; '
      'baseline `none` plus top 4 filter settings by IS sum R; full 71,808-row grid is '
      'in `results/snd_filters.csv`).\n')
    A('| Setup | Filter | Trades | IS sum R | Holdout sum R | IS+ | Both+ |')
    A('|---|---|---:|---:|---:|---:|---:|')
    for su in filter_sets:
        vals, settings = filt_summary[su]
        for f in settings:
            a = vals[f]
            A(f"| `{su}` | `{f}` | {a['trades']:,} | {a['is_r']:,.1f} | "
              f"{a['oos_r']:,.1f} | {a['is_pos']}/44 | {a['both']}/44 |")
    A('')
    A('Filters cut trades and usually the loss. The clearest exception is SD-range + '
      'freshness + ADX on `setforget_fresh` (`fresh_adx25_opp3`): IS +3,217R, holdout '
      '+141R, 15/44 IS+, 9/44 both. `fresh_sd_opp3` is IS +8,952R but holdout -1,288R, and '
      '`sd` alone IS +9,291R but holdout -1,553R: a regime/selection effect, not a stable '
      'edge. Zone-feature filters give zero trades on `sr_flip`/fakeouts. `opp3` and `path` '
      'rarely bind because no active opposing zone lies inside 3R in this zone map.\n')

    # MTF + sessions
    A('**4e. Multi-timeframe (fixed 3R, standard profile, margin3R, all sessions) — '
      'IS / Holdout sum R.**\n')
    A('| Setup | HTF none | HTF strict | HTF EMA50 | Best session by IS (IS / Holdout R) |')
    A('|---|---:|---:|---:|---|')
    for su in CUSTOM:
        cells = []
        for h in ['none', 'strict', 'ema']:
            sub = o2_by_cfg[(su, 'fixed_3R', 'standard', h, 'margin3R', 'all')]
            a = agg(sub)
            cells.append(f"{a['is_r']:,.1f} / {a['oos_r']:,.1f}")
        best_s, best_a = None, None
        for s in SESSIONS7:
            a = agg(o2_by_cfg[(su, 'fixed_3R', 'standard', 'none', 'margin3R', s)])
            if best_a is None or a['is_r'] > best_a['is_r']:
                best_s, best_a = s, a
        A(f"| `{su}` | {cells[0]} | {cells[1]} | {cells[2]} | "
          f"`{best_s}` ({best_a['is_r']:,.1f} / {best_a['oos_r']:,.1f}) |")
    A('')
    A('HTF alignment and nested H4 zones change the results by setup but do not create a '
      'broad positive edge; several `nested_htf` and `sweep_fresh_htf` variants improve '
      'IS and reduce the loss, yet holdout stays negative pooled. NY open is the best '
      'session by IS for `bos_origin` and `quality_continuation` and often reduces the '
      'loss, but no session makes a custom setup positive in both periods pooled. Full '
      'rows are in `results/snd_htf_modes.csv` and `results/snd_best_session.csv`.\n')

    # ---------------- weekly ----------------
    A('## 5. Weekly auto-optimization (trailing 26 weeks, no look-ahead)\n')
    A('Each week from week 5, the candidate with the highest sum R over the trailing 26 '
      'weeks (at least 4 trades) is traded in the next week. Candidates: 6 targets x 2 '
      'profiles x 3 HTF modes x 7 sessions with margin3R; 252 per symbol/timeframe/setup. '
      'Simulated trade R values come from standalone full-period runs; weekly equity '
      'compounds 1% risk per trade from the selected trades.\n')
    A('| Setup | Trades | IS sum R | Holdout sum R | IS+ | Both+ | IS sum R ex-LTCUSD | Holdout sum R ex-LTCUSD |')
    A('|---|---:|---:|---:|---:|---:|---:|---:|')
    for su in ['setforget_fresh', 'engulf_zone', 'sr_flip', 'quality_continuation']:
        a = wk_by[su]
        e = wk_ex[su]
        A(f"| `{su}` | {a['trades']:,} | {a['is_r']:,.1f} | {a['oos_r']:,.1f} | "
          f"{a['is_pos']}/44 | {a['both']}/44 | {e['is_r']:,.1f} | {e['oos_r']:,.1f} |")
    A('')
    A(f'Weekly refit is not a broad fix: {len(wk_bp)} of 176 rows are both-positive; '
      f'{sum(int(r["trades"]) == 0 for r in wk)} make no trade (fewer than 4 trades in the '
      'trailing window). `setforget_fresh` is the only pooled positive line (IS +2,668R, '
      'holdout +205R), but without LTCUSD its holdout turns to -93R: it is driven by '
      'LTCUSD 5m/15m crypto leverage, not a basket-wide effect. `quality_continuation` is '
      'IS-positive but holdout-negative; `engulf_zone` and `sr_flip` are negative. Most '
      'chosen target was `fixed_3R` (setforget 3,436 of 10,051; quality 3,013 of 7,277); '
      'full counts are in `results/snd_weekly_choices.json`.\n')
    A('**Weekly both-positive rows (all 11):**\n')
    A('| Symbol | TF | Setup | Trades | IS % | Holdout % | PF | DD % | +m |')
    A('|---|---|---|---:|---:|---:|---:|---:|---:|')
    for r in wk_bp:
        A(f"| {r['symbol']} | {r['tf']} | `{r['setup']}` | {int(r['trades'])} | "
          f"{pct(F(r,'is_pct'))} | {pct(F(r,'oos_pct'))} | {pf(F(r,'profit_factor'))} | "
          f"{F(r,'max_dd_pct'):.1f} | {int(r['pos_months'])}/60 |")
    A('')

    # ---------------- verdict ----------------
    A('## 6. Honest verdict\n')
    A('1. **Taught setups have no broad edge after costs.** Pooled taught setups: IS '
      f'{ta["is_r"]:,.1f}R, holdout {ta["oos_r"]:,.1f}R. Ten of twelve lose in both periods; '
      'only 167 of 3,168 taught rows (5.3%) are both-positive, close to chance, and 100 '
      'have >=100 trades. Mechanical entries at every zone or fakeout are too frequent; '
      'spread, commission and swap dominate.\n'
      '2. **Custom designs do not hold up broadly.** Best custom setups are IS-positive, '
      'then lose in holdout pooled. Only 1.3% of Option 2 rows are both-positive with '
      '>=100 trades; top rows are DSHUSD/LTCUSD at 1:10 leverage (DSHUSD 5m = extreme '
      'compounding artifacts). No custom setup is positive on most of the 44 pairs in '
      'both periods.\n'
      '3. **Filters and MTF reduce losses, not create a durable edge.** Freshness, '
      'departure, base count, width and ADX cut trades and losses; a few combos are '
      'IS-positive but holdout-negative. The best pooled combo (`fresh_adx25_opp3` on '
      '`setforget_fresh`) is only +141R in holdout with 9/44 both-positive. NY open is the '
      'least-bad session; no session makes a custom setup positive pooled in both '
      'periods.\n'
      '4. **Weekly refit is not a rescue.** 11/176 rows are both-positive; the only '
      'pooled positive line (`setforget_fresh`) is driven by LTCUSD 5m/15m leverage and '
      'turns negative outside LTCUSD. This matches stages 1-3: no tested 1m-60m mechanical '
      'setup gives a stable edge across the 11-symbol basket.\n'
      '5. **What might still work:** the few both-positive cells (LTCUSD 5m/15m '
      '`setforget_fresh`, NDXUSD 5m `fakeout_v2`, DAXEUR 60m `qm_mpl`, a few '
      '`sweep_fresh_htf`/`quality_continuation` cells) are research hypotheses. Test them '
      'forward with lower leverage and strict risk limits. Do not treat any grid row as a '
      'proven strategy.\n')

    A('## 7. Reproduce and files\n')
    A('```bash\npython3 python/run_snd.py --phase all      # full grids, filters, weekly (~1 min per part on 4 cores)\n'
      'python3 python/combine_snd.py              # merge part CSVs into results/snd_*.csv\n'
      'python3 python/make_report_snd.py          # this report and compact summary CSVs\n```\n')
    A('Core files: `python/snd_zones.py` (zone detection, freshness, invalidation, score), '
      '`python/snd_events.py` (event generators), `python/snd_engine.py` (MTF annotation, '
      'simulator, setup masks), `python/run_snd.py`, `python/combine_snd.py`, '
      '`python/make_report_snd.py` + `python/snd_report_body.py`, '
      '`pine/SND_Zones_SetForget.pine`, `pine/SND_Custom_Sweep.pine`. The Pine v6 files '
      'are reference implementations and were **not compiled in TradingView here**; the '
      'Python engine is the backtest source of truth. Large grids (`results/snd_option1.csv`, '
      '`snd_option2.csv`, `snd_filters.csv`) are not committed; compact per-symbol tables '
      'are in `results/snd_option1_symbols_a/b/c.csv`, `results/snd_option2_symbols_a/b.csv`, '
      'and `results/snd_weekly.csv`.')
    return L
