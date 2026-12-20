"""Build results/REPORT_SCALP2.md from the stage-2 outputs (compact)."""
import csv
import json
import math


def load(path):
    with open(path, newline='') as fh:
        return list(csv.DictReader(fh))


def fl(r, k):
    return float('inf') if r[k] == 'inf' else float(r[k])


def num(v, d=1):
    if isinstance(v, float) and (math.isinf(v) or v > 1e9):
        return 'inf'
    return f'{v:,.{d}f}'


def pct(v, d=1):
    return 'huge*' if abs(v) > 9999 else f'{v:+.{d}f}%'


def pf(v):
    return 'inf' if (math.isinf(v) or v > 1e9) else f'{v:.2f}'


def sexit(e):
    return e.replace('fixed_', '')


def r0(v):
    return '0' if abs(v) < 0.5 else f'{v:,.0f}'


def cshort(cfg):
    p = cfg.split()
    return f'{p[0]} {p[1]} {p[2]} {p[3]} {sexit(p[4])}'


def main():
    stats = json.load(open('results/scalp2_stats.json'))
    dax = load('results/scalp2_dax.csv')
    dxs = json.load(open('results/scalp2_dax_summary.json'))
    eth = load('results/scalp2_eth.csv')
    vp = load('results/scalp2_vp.csv')
    vps = json.load(open('results/scalp2_vp_summary.json'))
    L = []
    A = L.append

    A('# AS Trade Indicator Scalp1 — Stage 2: Full Statistics, DXY on DAXEUR, Dominance on ETHUSD, Volume Profile\n')
    A('**Scope:** follow-up to `results/REPORT_SCALP.md`. Same port, engine, 1-minute Dukascopy bid data (11 symbols, 2021-01-01..2025-12-30), '
      'costs (half spread both sides, $4.20/lot round turn on EURUSD/XAUUSD/XAGUSD, 0.015% swap per day, 1:10 crypto cap, 1% equity risk per '
      'trade, $10,000 per config, account stops below 5% of start) and split: **IS 2021-01-01..2024-06-30, holdout 2024-07-01..2025-12-31**. '
      'All selection uses IS only; holdout is never used to pick.\n')
    A('**New data:** (1) ICE US Dollar Index (DXY) 1-minute bid 2021-2025 from HistData.com, instrument UDX/USD (`data/extra/dxy_m1.csv`); '
      '(2) ETH.D and BTC.D daily 00:00 UTC snapshots from the public CoinMarketCap web endpoint (`data/dominance_daily.csv`).\n')
    A('**Code:** `python/scalp2_engine.py` (extended kernel, Volume Profile builder), `scalp2_stats.py`, `scalp2_dax.py`, `scalp2_eth.py`, '
      '`scalp2_vp.py`, `fetch_extra_data.py`, `make_report_scalp2.py`.\n')

    # ---------- Verdict ----------
    s = {f"{r['symbol']} {r['tf']}": r for r in stats}
    A('## Verdict\n')
    A('### Part 1 — the four configs hold up, with low win rates and long losing streaks\n')
    A('| Config | IS % | Holdout % | Trades IS/OOS | Wins | Losses | Win rate | PF | Max daily DD % | Max total DD % | Max consec. losses | Positive months |')
    A('|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    for r in stats:
        A(f"| {r['symbol']} {r['tf']} p{r['atr_period']} x {r['mult']:g} {r['exit']} | {pct(r['is_pct'])} | {pct(r['oos_pct'])} | "
          f"{r['trades_is']}/{r['trades_oos']} | {r['wins']} | {r['losses']} | {num(r['win_rate_pct'])}% | {pf(r['profit_factor'])} | "
          f"{num(r['max_daily_dd_pct'])} | {num(r['max_total_dd_pct'])} | {r['max_consec_losses']} | {r['pos_months']}/60 |")
    A('')
    A('Stage-1 cells re-run; they match `results/scalp_tuning.csv` on IS %, holdout %, trades, win rate, max total DD and positive months. '
      '*Trades* = closed trades at signal-bar close, split by entry time. *Wins / losses* = net result > 0 / < 0 after costs. *PF* = gross '
      'profit / gross loss. *Max daily DD* = largest peak-to-trough decline of marked equity (bar-close marks) inside one UTC day, day peak starts at '
      'the previous day\'s last mark; *max total DD* over 5 years. *Positive months* of the 60 tested months. Holdout % is on IS end equity.\n')
    A('All four win more than half of their months and survive both periods, but win rates are 21–37% and losing streaks are long (34, 23, 12, 14 '
      'trades). ETHUSD 60m has the best risk profile (PF 1.34, total DD 23.0%, daily DD 9.9%); NDXUSD 15m the deepest (53.4% total, 15.9% in a day).\n')

    d15 = [r for r in dax if r['config'].startswith('DAXEUR 15m')]
    d60 = [r for r in dax if r['config'].startswith('DAXEUR 60m')]
    def g(rows, kind, name, cfg=None):
        return [r for r in rows if r['kind'] == kind and r['filter'] == name and (cfg is None or r['config'] == cfg)][0]
    b15, b60 = g(d15, 'baseline', 'none'), g(d60, 'baseline', 'none')
    A('### Part 2 — DXY does not improve DAXEUR on in-sample data; one session filter does on 15m\n')
    A(f"Return correlation DAXEUR–DXY over 5 years: {dxs['corr_full']['15m']['corr']:.2f} (15m), {dxs['corr_full']['60m']['corr']:.2f} (60m). "
      'No one of the 17 DXY filters raises IS sum R on either config '
      f"(15m baseline {num(fl(b15,'is_sum_r'))}R, best DXY `dxy_mom_1h` {num(fl(g(d15,'dxy','dxy_mom_1h'),'is_sum_r'))}R; 60m baseline "
      f"{num(fl(b60,'is_sum_r'))}R, best DXY `dxy_mom_1h` {num(fl(g(d60,'dxy','dxy_mom_1h'),'is_sum_r'))}R). On 15m `dxy_mom_4h` has a better "
      f"holdout ({pct(fl(g(d15,'dxy','dxy_mom_4h'),'oos_pct'))}, {num(fl(g(d15,'dxy','dxy_mom_4h'),'oos_sum_r'))}R vs {pct(fl(b15,'oos_pct'))}, "
      f"{num(fl(b15,'oos_sum_r'))}R) but lower IS ({pct(fl(g(d15,'dxy','dxy_mom_4h'),'is_pct'))}, {num(fl(g(d15,'dxy','dxy_mom_4h'),'is_sum_r'))}R), "
      'so IS selection rejects it. **Sessions on 15m:** `skip_asia_before07` raises IS '
      f"{pct(fl(b15,'is_pct'))} -> {pct(fl(g(d15,'session','skip_asia_before07'),'is_pct'))} (sum R {num(fl(b15,'is_sum_r'))} -> "
      f"{num(fl(g(d15,'session','skip_asia_before07'),'is_sum_r'))}) and holdout {pct(fl(b15,'oos_pct'))} -> "
      f"{pct(fl(g(d15,'session','skip_asia_before07'),'oos_pct'))} (sum R {num(fl(b15,'oos_sum_r'))} -> {num(fl(g(d15,'session','skip_asia_before07'),'oos_sum_r'))}). "
      '`london_07_16` and `skip_fri` improve only the holdout. **On 60m** `london_07_16` is the only single filter that raises IS '
      f"({num(fl(g(d60,'session','london_07_16'),'is_sum_r'))}R vs {num(fl(b60,'is_sum_r'))}R; {pct(fl(g(d60,'session','london_07_16'),'is_pct'))} vs "
      f"{pct(fl(b60,'is_pct'))}) with an about equal holdout ({pct(fl(g(d60,'session','london_07_16'),'oos_pct'))}, "
      f"{num(fl(g(d60,'session','london_07_16'),'oos_sum_r'))}R vs {num(fl(b60,'oos_sum_r'))}R). The IS-best 60m combo `dxy_mom_1h+skip_fri` "
      f"({pct(fl(g(d60,'combo','dxy_mom_1h+skip_fri'),'is_pct'))} IS) fails in holdout ({pct(fl(g(d60,'combo','dxy_mom_1h+skip_fri'),'oos_pct'))}). "
      f"The IS-best 15m combo `dxy_below_ema20+skip_asia_before07` ({num(fl(g(d15,'combo','dxy_below_ema20+skip_asia_before07'),'is_sum_r'))}R) is "
      f"below `skip_asia_before07` alone ({num(fl(g(d15,'session','skip_asia_before07'),'is_sum_r'))}R) and lower in holdout. DXY adds nothing on top.\n")

    eb = {r['config']: r for r in eth if r['kind'] == 'baseline'}
    E1, E5, E15, E60, E60B = ('ETHUSD 1m p9 m6.0 trail', 'ETHUSD 5m p20 m4.5 fixed_3R', 'ETHUSD 15m p12 m5.0 trail',
                              'ETHUSD 60m p13 m4.0 trail', 'ETHUSD 60m p18 m3.0 fixed_3R_be1R')
    cfgs = [E1, E5, E15, E60, E60B]
    dom_names, ses_names = [], []
    for r in eth:
        if r['kind'] == 'dominance' and r['filter'] not in dom_names:
            dom_names.append(r['filter'])
        if r['kind'] == 'session' and r['filter'] not in ses_names:
            ses_names.append(r['filter'])
    bd = {c: max((r for r in eth if r['config'] == c and r['kind'] == 'dominance'), key=lambda r: fl(r, 'is_sum_r')) for c in cfgs}
    bs = {c: max((r for r in eth if r['config'] == c and r['kind'] == 'session'), key=lambda r: fl(r, 'is_sum_r')) for c in cfgs}
    bc = {c: max((r for r in eth if r['config'] == c and r['kind'] == 'combo'), key=lambda r: fl(r, 'is_sum_r')) for c in cfgs}
    A('### Part 3 — dominance (ETH.D / BTC.D) does not improve any ETHUSD timeframe\n')
    A('Dominance data is daily (00:00 UTC snapshots), so filters act on the daily dominance trend, not intraday rotation. No dominance variant '
      f"beats the baseline IS sum R on any config: 60m baseline {pct(fl(eb[E60],'is_pct'))} (sum R {num(fl(eb[E60],'is_sum_r'))}R), best dominance "
      f"`{bd[E60]['filter']}` {num(fl(bd[E60],'is_sum_r'))}R (holdout {pct(fl(bd[E60],'oos_pct'))}, {num(fl(bd[E60],'oos_sum_r'))}R vs baseline "
      f"{pct(fl(eb[E60],'oos_pct'))}, {num(fl(eb[E60],'oos_sum_r'))}R); on 15m and 5m every dominance filter lowers IS sum R (baseline "
      f"{num(fl(eb[E15],'is_sum_r'))}R, {num(fl(eb[E5],'is_sum_r'))}R). Session filters: on 60m `skip_tue` is the only single above baseline IS "
      f"({pct(fl(bs[E60],'is_pct'))}, {num(fl(bs[E60],'is_sum_r'))}R) but holdout is lower ({pct(fl(bs[E60],'oos_pct'))} vs {pct(fl(eb[E60],'oos_pct'))}); "
      f"on 15m `skip_fri` raises IS {pct(fl(eb[E15],'is_pct'))} -> {pct(fl(bs[E15],'is_pct'))} (sum R {num(fl(eb[E15],'is_sum_r'))} -> "
      f"{num(fl(bs[E15],'is_sum_r'))}) and holdout edges from {pct(fl(eb[E15],'oos_pct'))} to {pct(fl(bs[E15],'oos_pct'))}, still negative; 5m and "
      f"60m p18 have no session filter above baseline IS. Every IS-best combo fails to beat the baseline in both periods (60m `{bc[E60]['filter']}`: "
      f"IS {pct(fl(bc[E60],'is_pct'))}, holdout {pct(fl(bc[E60],'oos_pct'))}). **Weekend trades are allowed in the baseline** (ETHUSD trades 24/7; no "
      'engine restriction); `skip_weekend` cuts IS sum R on 60m (24.9 vs 97.8), 15m (110.6 vs 120.1) and 5m (48.9 vs 82.3). The 1m config is dead '
      'in-sample (-95%) with or without filters.\n')

    vb = {r['config']: r for r in vp if r['kind'] == 'baseline'}
    vis = sum(fl(r, 'is_sum_r') for r in vb.values())
    voos = sum(fl(r, 'oos_sum_r') for r in vb.values())
    pooled = {}
    for r in vp:
        if r['kind'] == 'baseline':
            continue
        key = (r['source'], r['variant'], r['kind'])
        p = pooled.setdefault(key, [0.0, 0.0, 0, 0])
        p[0] += fl(r, 'is_sum_r'); p[1] += fl(r, 'oos_sum_r')
        b = vb[r['config']]
        if fl(r, 'is_sum_r') > fl(b, 'is_sum_r'):
            p[2] += 1
            if fl(r, 'oos_sum_r') > fl(b, 'oos_sum_r'):
                p[3] += 1
    sel = vps['selection']
    best_single = max(((k, v) for k, v in pooled.items() if k[2] == 'single'), key=lambda kv: kv[1][0])
    bp = []  # both-positive stage-1 configs among the 33
    for cfg in vb:
        if fl(vb[cfg], 'is_pct') > 0 and fl(vb[cfg], 'oos_pct') > 0:
            bp.append(cfg)
    bp_both = []
    for cfg in bp:
        sub = [r for r in vp if r['config'] == cfg and r['kind'] in ('single', 'single_target')]
        best = max(sub, key=lambda r: fl(r, 'is_sum_r'))
        if fl(best, 'is_sum_r') > fl(vb[cfg], 'is_sum_r') and fl(best, 'oos_sum_r') > fl(vb[cfg], 'oos_sum_r'):
            bp_both.append((cfg, best['source'], best['variant'], fl(vb[cfg], 'is_sum_r'), fl(best, 'is_sum_r'),
                            fl(vb[cfg], 'oos_sum_r'), fl(best, 'oos_sum_r')))
    A('### Part 4 — Volume Profile gives no reliable out-of-sample gain\n')
    A(f"Pooled over 33 configs (best IS config per symbol for 5m, 15m, 60m) the baseline is {num(vis)}R IS and {num(voos)}R holdout. Every VP "
      f"single variant and combo reduces pooled IS sum R below the baseline (best pooled single `{best_single[0][0]}/{best_single[0][1]}` "
      f"{num(best_single[1][0])}R IS, {num(best_single[1][1])}R holdout). Among the {len(bp)} configs that were positive in both periods in stage 1, "
      f"only **{cshort(bp_both[0][0])}** improves both IS and holdout sum R with a VP filter (`{bp_both[0][1]}/{bp_both[0][2]}`: IS "
      f"{num(bp_both[0][3])} -> {num(bp_both[0][4])}R, holdout {num(bp_both[0][5])} -> {num(bp_both[0][6])}R, 139/44 trades, sample too small). "
      'Other hits sit on losing baselines and stay losing or barely positive (ETHUSD 5m `dist_poc_ge1` holdout -32.9% -> +0.9%; ETHUSD 15m r96 '
      '`va_inside` holdout -13.6% -> +11.8%; DSHUSD 60m `va_inside` holdout -25.6% -> +6.9%, 41 holdout trades): hypotheses only. The 70% value-area '
      'target (`target_vaval`) changes results wildly because the stop stays at the tiny trailing-stop distance while the target is a value-area edge; '
      'on 1:10 crypto leverage this gives huge R multiples and compounds DSHUSD 5m IS total R to 2,481, then -97.7% in holdout: a sizing artifact, not an edge.\n')
    A('**Alternatives in this stage:** 3,296 full backtest runs = 3,252 new filter/exit alternatives + 44 baselines/stat reruns (section 5). '
      'Combined with stage 1: 61,332 full backtests. With this many tests the few positive cells are expected by chance; nothing here is a broad, '
      'robust improvement that is positive in both periods with a meaningful trade count.\n')

    # ---------- 2. DAX detail ----------
    A('## 2. Part 2 detail — DAXEUR, DXY and sessions\n')
    A('**DXY data:** HistData.com free UDX/USD 1-minute bid bars, yearly ASCII archives 2021-2025, saved by `python/fetch_extra_data.py` to '
      '`data/extra/dxy_m1.csv` (1,522,521 bars, first 2021-01-04 01:00 UTC, last 2025-12-31 21:56 UTC). HistData timestamps are EST (UTC-5, no DST), '
      'converted to UTC. Checks: yearly closes 95.672 / 103.229 / 101.045 / 108.252 / 97.969 match known DXY closes; 4-hour log-return correlation '
      'with Dukascopy EURUSD is -0.81. Dukascopy was rate-limited during this work, so HistData was used; both are free retail bid feeds. '
      '**No look-ahead:** a feature at DAXEUR bar close T uses only DXY bars already closed at T (searchsorted on DXY close times); bars with a '
      'feature not yet available (EMA warm-up) are not traded.\n')
    A('**Definitions.** `dxy_below_ema20/50/200`: long if DXY < EMA(20/50/200), short if > (EMA of DXY closes on the same TF). '
      '`dxy_below_ema20_falling`: same plus EMA20 below its value 5 DXY bars earlier (short mirror). `dxy_mom_1h/4h/1d`: long if DXY change over '
      'that lag < 0, short if > 0. `dxy_mom_4h_ge0.1pct`: long if 4h change <= -0.1%, short if >= +0.1%. `dxy_ema50_and_mom_4h`: DXY < EMA50 and '
      '4h change < 0 for long (mirror short). `dxy_long_only_when_weak_ema50` / `dxy_short_only_when_strong_ema50`: filter that side only. '
      '`dxy_corr20_le0`, `dxy_corr60_le0`, `dxy_corr20_le-0.2`, `dxy_corr60_le-0.2`, `dxy_corr20_ge0`: trade only when the rolling Pearson '
      'correlation of DAXEUR and DXY log returns over the last N bars is in that range; `dxy_corr20_le0_and_weak` = EMA50 rule plus corr20 <= 0. '
      'Sessions (UTC, entry bar close): `london_07_16` 07-16; `ny_open_1330_17` 13:30-17:00; `ny_afternoon_17_21` 17-21; `dax_session_08_1630` '
      '08:00-16:30 (Xetra); `skip_dax_open_close` no entry 08:00-08:30 or 16:00-16:30; `skip_asia_before07` no entry before 07:00; '
      '`skip_mon`..`skip_fri` no entry that UTC weekday.\n')
    A('| Filter | 15m IS % | 15m holdout % | 15m trades IS/OOS | 15m sum R IS/OOS | 60m IS % | 60m holdout % | 60m trades IS/OOS | 60m sum R IS/OOS |')
    A('|---|---:|---:|---:|---:|---:|---:|---:|---:|')
    def drow(kind, name, label):
        a, b = g(d15, kind, name), g(d60, kind, name)
        A(f"| {label} | {pct(fl(a,'is_pct'))} | {pct(fl(a,'oos_pct'))} | {a['trades_is']}/{a['trades_oos']} | "
          f"{num(fl(a,'is_sum_r'))}/{num(fl(a,'oos_sum_r'))} | {pct(fl(b,'is_pct'))} | {pct(fl(b,'oos_pct'))} | "
          f"{b['trades_is']}/{b['trades_oos']} | {num(fl(b,'is_sum_r'))}/{num(fl(b,'oos_sum_r'))} |")
    drow('baseline', 'none', '**baseline**')
    for r in d15:
        if r['kind'] == 'dxy':
            drow('dxy', r['filter'], f"`{r['filter']}`")
    for r in d15:
        if r['kind'] == 'session':
            drow('session', r['filter'], f"`{r['filter']}`")
    A('')
    A('Configs: DAXEUR 15m p20 x 3.5 fixed_3R_be1R and DAXEUR 60m p10 x 1.5 fixed_3R. PF and max DD for every row: `results/scalp2_dax.csv` '
      '(432 rows). **DXY x session combos:** all 17 x 11 = 187 pairs per config; top 6 by IS sum R per config below (full rows in the CSV).\n')
    A('| Config | Combo (top 6 by IS sum R) | IS % | Holdout % | Trades IS/OOS | sum R IS/holdout |')
    A('|---|---|---:|---:|---:|---:|')
    for cfg, lab in (('DAXEUR 15m p20 m3.5 fixed_3R_be1R', 'DAXEUR 15m'), ('DAXEUR 60m p10 m1.5 fixed_3R', 'DAXEUR 60m')):
        sub = sorted([r for r in dax if r['config'] == cfg and r['kind'] == 'combo'], key=lambda r: -fl(r, 'is_sum_r'))[:6]
        for r in sub:
            A(f"| {lab} | `{r['filter']}` | {pct(fl(r,'is_pct'))} | {pct(fl(r,'oos_pct'))} | {r['trades_is']}/{r['trades_oos']} | "
              f"{num(fl(r,'is_sum_r'))}/{num(fl(r,'oos_sum_r'))} |")
    A('')
    A('**Reading:** on 15m only `skip_asia_before07` improves both IS and holdout sum R; `london_07_16` and `skip_fri` improve only holdout. '
      'On 60m `london_07_16` is the only single filter above baseline IS sum R and holdout is about equal; `skip_dax_open_close` raises holdout '
      '(49.7% vs 29.1%) but cuts IS (41.8% vs 80.9%); every DXY filter is below baseline IS sum R.\n')

    # ---------- 3. ETH detail ----------
    A('## 3. Part 3 detail — ETHUSD, dominance and sessions\n')
    A('**Dominance data:** CoinMarketCap public web endpoint `https://api.coinmarketcap.com/data-api/v3/global-metrics/quotes/historical'
      '?convertId=2781&format=chart&interval=1d&timeStart=1609459200&timeEnd=1767139200` (no key), daily 00:00 UTC snapshots of `btcDominance` and '
      '`ethDominance`, saved to `data/dominance_daily.csv` by `fetch_extra_data.py` (1,824 rows 2021-01-01..2025-12-31; 2 missing days forward-filled; '
      'ETH.D 11.00% -> 12.00%, BTC.D 70.45% -> 59.07%). '
      '**Mapping:** at an ETHUSD bar closing at T, the day\'s snapshot (00:00 UTC of T\'s UTC day) and older values are known, so features use day D of T only. '
      'Features: ETH.D / BTC.D vs EMA(10/20/50), N-day change (1, 3, 7), ETH.D > EMA20 with 7-day rise. ETH.D `above/rise` variants: long when strong, '
      'short when weak (`below/fall` = opposite hypothesis); BTC.D variants are the inverse. **Configs:** best IS config per ETHUSD timeframe plus the '
      'second 60m both-positive config.\n')
    A('| Config | IS % | Holdout % | Trades IS/OOS | Win rate % | PF | Max DD % | sum R IS/holdout |')
    A('|---|---:|---:|---:|---:|---:|---:|---:|')
    labs = ['1m p9 m6 trail (dead IS)', '5m p20 m4.5 fixed_3R', '15m p12 m5 trail', '60m p13 m4 trail', '60m p18 m3 fixed_3R_be1R']
    clabs = ['1m p9 m6', '5m p20 m4.5', '15m p12 m5', '60m p13 m4', '60m p18 m3']
    for cfg, lab in zip(cfgs, labs):
        r = eb[cfg]
        A(f"| {lab} | {pct(fl(r,'is_pct'))} | {pct(fl(r,'oos_pct'))} | {r['trades_is']}/{r['trades_oos']} | {num(fl(r,'win_rate'))} | "
          f"{pf(fl(r,'profit_factor'))} | {num(fl(r,'max_dd_pct'))} | {num(fl(r,'is_sum_r'))}/{num(fl(r,'oos_sum_r'))} |")
    A('')
    heads = ['1m p9 m6', '5m p20 m4.5 3R', '15m p12 m5', '60m p13 m4', '60m p18 m3 3Rbe']
    A('**Dominance filters — sum R IS / holdout per config (21 variants):**\n')
    A('| Variant | ' + ' | '.join(heads) + ' |')
    A('|---|' + '|'.join(['---:'] * 5) + '|')
    A('| *baseline* | ' + ' | '.join(f"{num(fl(eb[c],'is_sum_r'))}/{num(fl(eb[c],'oos_sum_r'))}" for c in cfgs) + ' |')
    for v in dom_names:
        A(f'| `{v}` | ' + ' | '.join(f"{num(fl(g(eth,'dominance',v,c),'is_sum_r'))}/{num(fl(g(eth,'dominance',v,c),'oos_sum_r'))}" for c in cfgs) + ' |')
    A('')
    A('**Session / day-of-week filters — sum R IS / holdout per config (13 variants; weekends allowed in the baseline):**\n')
    A('| Variant | ' + ' | '.join(heads) + ' |')
    A('|---|' + '|'.join(['---:'] * 5) + '|')
    A('| *baseline* | ' + ' | '.join(f"{num(fl(eb[c],'is_sum_r'))}/{num(fl(eb[c],'oos_sum_r'))}" for c in cfgs) + ' |')
    for v in ses_names:
        A(f'| `{v}` | ' + ' | '.join(f"{num(fl(g(eth,'session',v,c),'is_sum_r'))}/{num(fl(g(eth,'session',v,c),'oos_sum_r'))}" for c in cfgs) + ' |')
    A('')
    A('Sessions (UTC): `london_07_16` 07-16; `ny_open_1330_17` 13:30-17:00; `ny_afternoon_17_21` 17-21; `asia_00_07` 00-07; `skip_asia` no entry '
      '00-07; `skip_day_open_close` no entry 00:00-00:30 or 23:30-24:00; `skip_weekend` no Saturday/Sunday entry; `weekend_only` Sat/Sun only; '
      '`skip_mon`..`skip_fri` no entry that UTC weekday. **Combos:** all 21 x 13 = 273 pairs per config; top 3 by IS sum R per config below '
      '(full rows in `results/scalp2_eth.csv`, 1,540 rows).\n')
    A('| Config | Combo (top 3 by IS sum R) | IS % | Holdout % | Trades IS/OOS | sum R IS/holdout |')
    A('|---|---|---:|---:|---:|---:|')
    for cfg, lab in zip(cfgs, clabs):
        sub = sorted([r for r in eth if r['config'] == cfg and r['kind'] == 'combo'], key=lambda r: -fl(r, 'is_sum_r'))[:3]
        for r in sub:
            A(f"| {lab} | `{r['filter']}` | {pct(fl(r,'is_pct'))} | {pct(fl(r,'oos_pct'))} | "
              f"{r['trades_is']}/{r['trades_oos']} | {num(fl(r,'is_sum_r'))}/{num(fl(r,'oos_sum_r'))} |")
    A('')
    A('**Reading:** dominance never beats the baseline IS sum R; `btcd_above_ema50` and `ethd_fall_7d` come close on 60m (74-92R vs 98R) with lower '
      'holdout; several dominance variants lift the holdout of losing 5m/15m configs while hurting IS (`btcd_above_ema20` 5m: holdout +49.6% vs -32.9%, '
      'IS -64.5% vs +74.7%). On 60m `skip_tue` raises IS (136.9% vs 126.4%) but cuts holdout (35.4% vs 48.2%); `skip_fri` has the best holdout (52.1%) '
      'but lower IS (113.1%). On 15m `skip_fri` improves IS sum R 120.1 -> 138.6 and holdout edges -5.4R -> -3.6R (-13.6% -> -10.9%, still negative); '
      '`skip_asia` raises IS to 125.7R but holdout drops to -40.6%. Skipping weekends cuts IS sum R on 60m, 15m and 5m. No combo beats the 60m '
      'baseline in both periods.\n')

    # ---------- 4. VP detail ----------
    A('## 4. Part 4 detail — Volume Profile method and tables\n')
    A('**Configs (33):** best IS config of 5m, 15m, 60m per symbol from stage 1 (best exit per symbol/TF by IS net % in `results/scalp_best_tuned.csv`; '
      '11 x 3). 1m is excluded because every 1m best cell is dead in-sample (-95%) or dies in holdout. Negative-baseline configs are kept.\n')
    A('**Profile method (from 1-minute bars):** the bid OHLC feed has no volume, so a **range-based volume** proxy is used: for each base bar close T, '
      'take the 1m bars of the window, 48 equal bins over window low..high, each 1m bar adds its high-low range uniformly over the bins it spans '
      '(weight = price range). POC = centre of the heaviest bin. Value area = 70% of total, grown from POC by adding the heavier adjacent bin; '
      'VAH/VAL = its edges. HVN = bin >= 1.5 x mean bin; LVN = 0 < bin <= 0.5 x mean. Windows: `session` = 1m bars of the current UTC day up to T '
      '(min 60); `r24` = last 24h of 1m bars (min 720); `r96` = last 96 base bars (min 60 one-minute bars). Code: `vp_profile_features` in '
      '`python/scalp2_engine.py`.\n')
    A('**Variants (9 per source):** `poc_side` long only close > POC / short only close < POC; `va_breakout` long only close > VAH / short only '
      'close < VAL; `va_inside` entry only VAL <= close <= VAH; `reclaim_poc` long close > POC and close was <= POC in one of the last 3 bars '
      '(short mirror); `skip_hvn` no entry within 0.5 ATR(14) of an HVN centre; `near_lvn` entry only within 0.5 ATR(14) of an LVN centre; '
      '`dist_poc_le1` / `dist_poc_ge1` entry only if |close - POC| <= / >= 1.0 ATR(14); `target_vaval` exit at VAH (long) / VAL (short) instead of '
      'the config target, stop = trailing-stop at entry, no break-even, skip if edge < 0.3 ATR(14) beyond entry. **Combos:** per source, the 3 entry '
      'variants with the highest pooled IS sum R over the 33 configs, combined into all pairs and the triple (4 combos); `target_vaval` is not in combos.\n')
    A(f'**Pooled over 33 configs** (baseline {num(vis)}R IS, {num(voos)}R holdout). *IS+* = configs where the variant raises IS sum R vs that config\'s '
      'baseline; *Both* = raises both IS and holdout sum R. Pooled columns sum over configs.\n')
    A('| Source | Variant / combo | IS sum R | Holdout sum R | IS+ | Both |')
    A('|---|---|---:|---:|---:|---:|')
    A(f'| — | *baseline* | {num(vis)} | {num(voos)} | — | — |')
    for sname in ('session', 'r24', 'r96'):
        for v in [x[0] for x in sel[sname]['ranking']] + ['target_vaval']:
            kind = 'single_target' if v == 'target_vaval' else 'single'
            p = pooled[(sname, v, kind)]
            A(f'| {sname} | `{v}` | {num(p[0])} | {num(p[1])} | {p[2]}/33 | {p[3]}/33 |')
        for combo in sel[sname]['combos']:
            v = '+'.join(combo)
            p = pooled[(sname, v, 'combo')]
            A(f'| {sname} | combo `{v}` | {num(p[0])} | {num(p[1])} | {p[2]}/33 | {p[3]}/33 |')
    A('')
    A('**Per-config IS-best VP variant** (best of 27 singles by IS sum R per config; BOTH = raises IS and holdout sum R vs baseline):\n')
    A('| Config | Baseline IS% / OOS% | Best VP (source/variant) | VP IS% / OOS% | Base R IS/OOS | VP R IS/OOS | Flag |')
    A('|---|---|---|---|---|---|---|')
    nb = nbis = 0
    for cfg in vb:
        b = vb[cfg]
        sub = [r for r in vp if r['config'] == cfg and r['kind'] in ('single', 'single_target')]
        best = max(sub, key=lambda r: fl(r, 'is_sum_r'))
        imp = fl(best, 'is_sum_r') > fl(b, 'is_sum_r')
        both = imp and fl(best, 'oos_sum_r') > fl(b, 'oos_sum_r')
        nb += both
        nbis += imp
        A(f"| {cshort(cfg)} | {pct(fl(b,'is_pct'))} / {pct(fl(b,'oos_pct'))} | {best['source']}/{best['variant']} | "
          f"{pct(fl(best,'is_pct'))} / {pct(fl(best,'oos_pct'))} | {r0(fl(b,'is_sum_r'))}/{r0(fl(b,'oos_sum_r'))} | "
          f"{r0(fl(best,'is_sum_r'))}/{r0(fl(best,'oos_sum_r'))} | {'BOTH' if both else ('IS only' if imp else 'no')} |")
    A('')
    A(f'**Reading:** the IS-best VP variant raises IS sum R on {nbis} of 33 configs and both IS and holdout on {nb} of 33, but on the {len(bp)} '
      'both-positive stage-1 configs only DJIUSD 60m fixed_3R improves both; on the others the IS-best VP filter lowers holdout (ETHUSD 60m r96 '
      '`poc_side` IS 97.8 -> 116.2R, holdout 44.8 -> -0.2R; NDXUSD 15m r24 `skip_hvn` IS 76.3 -> 113.8R, holdout 52.7 -> 15.8R; DAXEUR 15m r96 '
      '`va_inside` lowers both). `huge*` marks `target_vaval` on DSHUSD 5m (value-area target with a trailing-stop-sized stop and 1:10 leverage makes '
      'R per trade in the hundreds; IS compounds to an absurd number, holdout ~-98%): an artifact, not an edge. Full rows: `results/scalp2_vp.csv` (1,320).\n')

    # ---------- 5. Alternatives, 6. reproduce ----------
    A('## 5. Alternatives tested and overfitting\n')
    A('| Part | Configs | Alternatives per config | Runs |')
    A('|---|---:|---|---:|')
    A('| 1. Stats rerun of named configs | 4 | none (stage-1 cells) | 4 |')
    A('| 2. DAXEUR: DXY (17) + session (11) + combos (187) | 2 | 215 | 432 |')
    A('| 3. ETHUSD: dominance (21) + session (13) + combos (273) | 5 | 307 | 1,540 |')
    A('| 4. Volume Profile: 3 sources x (8 entry + 1 target + 4 combos) | 33 | 39 | 1,320 |')
    A('| **Stage 2 total** | | | **3,296** |')
    A('')
    A('3,252 new filter/exit alternatives + 44 baselines/stat reruns. Stage 1 had 58,036 full backtests (55,440 tuning cells + 1,716 single-filter '
      'rows + 880 combo rows) plus 59,840 weekly candidate simulations; with stage 2 that is **61,332 full backtests**. All picks use IS only.\n')
    A('## 6. Reproduce\n')
    A('```bash\npython3 python/fetch_extra_data.py     # DXY 1m (HistData) and dominance (CoinMarketCap) -> data/\n'
      'python3 python/scalp2_stats.py        # part 1 -> results/scalp2_stats.csv/.json\n'
      'python3 python/scalp2_dax.py          # part 2 -> results/scalp2_dax.csv + summary json\n'
      'python3 python/scalp2_eth.py          # part 3 -> results/scalp2_eth.csv + summary json\n'
      'python3 python/scalp2_vp.py           # part 4 -> results/scalp2_vp.csv + summary json (~7 min)\n'
      'python3 python/make_report_scalp2.py  # this report\n```\n')
    A('Committed: code, this report, `results/scalp2_stats.csv/.json` and the three `*_summary.json`. Generated and not committed: `data/extra/` '
      '(DXY 1m, 81 MB), `data/dominance_daily.csv`, `results/scalp2_dax.csv`, `scalp2_eth.csv`, `scalp2_vp.csv`; the scripts recreate them.\n')

    text = '\n'.join(L) + '\n'
    with open('results/REPORT_SCALP2.md', 'w') as fh:
        fh.write(text)
    print('wrote results/REPORT_SCALP2.md', len(text), 'chars', len(L), 'lines')


if __name__ == '__main__':
    main()
