"""Part 1: full statistics for the four named both-positive configurations.

Configurations:
  DAXEUR 15m ATR 20 x 3.5 fixed_3R_be1R
  ETHUSD 60m ATR 13 x 4.0 trail
  DAXEUR 60m ATR 10 x 1.5 fixed_3R
  NDXUSD 15m ATR 20 x 6.0 trail

Definitions:
  win rate        wins / trades, win = net result > 0 after costs
  max daily DD    largest peak-to-trough decline of marked equity (bar-close
                  marks) inside one UTC day; the day's peak starts at the
                  previous day's last mark
  max total DD    largest peak-to-trough decline of marked equity over the
                  whole 5-year test
  total signals   number of closed trades (entry on the signal bar close)
  wins / losses   trades with net > 0 / net < 0
  max consec.     longest run of consecutive losing trades
  positive months months with a higher end-equity than the previous month
                  end, out of the tested months (60 = Jan 2021..Dec 2025)
  net % IS        equity return 2021-01-01..2024-06-30
  net % holdout   equity return 2024-07-01..2025-12-31 (on IS end equity)
  PF              gross profit / gross loss over all trades
  trades          total closed trades, IS / holdout split

Output: results/scalp2_stats.csv and results/scalp2_stats.json
"""
import csv
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scalp_engine as se
import scalp2_engine as s2

CONFIGS = [
    ('DAXEUR', '15m', 20, 3.5, 'fixed_3R_be1R'),
    ('ETHUSD', '60m', 13, 4.0, 'trail'),
    ('DAXEUR', '60m', 10, 1.5, 'fixed_3R'),
    ('NDXUSD', '15m', 20, 6.0, 'trail'),
]

FIELDS = ['symbol', 'tf', 'atr_period', 'mult', 'exit',
          'is_pct', 'oos_pct', 'net_pct', 'trades', 'trades_is', 'trades_oos',
          'wins', 'losses', 'win_rate_pct', 'profit_factor', 'max_daily_dd_pct',
          'max_total_dd_pct', 'max_consec_losses', 'pos_months', 'tested_months',
          'neg_months', 'flat_months', 'first_trade', 'last_trade']


def fmt(v, d=4):
    if isinstance(v, float):
        if v == float('inf') or v > 1e9:
            return 'inf'
        return f'{v:.{d}f}'
    return str(v)


def main():
    t0 = time.time()
    out = []
    for sym, tf, period, mult, exit_id in CONFIGS:
        spec = se.BY_SYMBOL[sym]
        bars1m = se.load_1m(spec)
        ctx = se.make_context(bars1m, tf)
        r = s2.Runner2(ctx, spec)
        res = r.run_ext(period, mult, exit_id, tgt_mode=0, want_trades=True)
        ent, exi, dr, rr = res['trades_list']
        eq = res['eq_curve']
        ts = ctx['bars']['ts']
        wins, losses, flats, mx = s2.loss_streaks(rr)
        ddd = s2.daily_dd_pct(eq, ts, ctx['tf_ms'])
        # independent max total DD from the equity path
        peak = eq[0]
        tdd = 0.0
        for x in eq:
            if x > peak:
                peak = x
            if peak > 0:
                dd = (peak - x) / peak
                if dd > tdd:
                    tdd = dd
        row = dict(
            symbol=sym, tf=tf, atr_period=period, mult=mult, exit=exit_id,
            is_pct=res['is_pct'], oos_pct=res['oos_pct'], net_pct=res['net_pct'],
            trades=res['trades'], trades_is=res['trades_is'], trades_oos=res['trades_oos'],
            wins=wins, losses=losses, flats=flats,
            win_rate_pct=res['win_rate'], profit_factor=res['profit_factor'],
            max_daily_dd_pct=ddd, max_total_dd_pct=res['max_dd_pct'],
            max_total_dd_check=tdd * 100.0, max_consec_losses=mx,
            pos_months=res['pos_months'], tested_months=60,
            neg_months=res['neg_months'], flat_months=res['flat_months'],
            first_trade=str(ent[0]), last_trade=str(exi[-1]),
            sum_r=res['sum_r'], is_sum_r=res['is_sum_r'], oos_sum_r=res['oos_sum_r'],
        )
        out.append(row)
        print(f"{sym} {tf} p{period} m{mult} {exit_id}: IS {row['is_pct']:.2f}% OOS {row['oos_pct']:.2f}% "
              f"trades {row['trades']} ({row['trades_is']}/{row['trades_oos']}) WR {row['win_rate_pct']:.2f} "
              f"PF {row['profit_factor']:.3f} DDtot {row['max_total_dd_pct']:.2f} (chk {row['max_total_dd_check']:.2f}) "
              f"DDday {row['max_daily_dd_pct']:.2f} wins {wins} losses {losses} flat {flats} "
              f"maxCL {mx} posM {row['pos_months']} [{time.time()-t0:.0f}s]", flush=True)

    # Cross-check against the stage-1 tuning file.
    print('\nCross-check vs results/scalp_tuning.csv:')
    with open('results/scalp_tuning.csv', newline='') as fh:
        tun = {}
        for row in csv.DictReader(fh):
            tun[(row['symbol'], row['tf'], int(row['atr_period']), float(row['mult']), row['exit'])] = row
    for row in out:
        t = tun.get((row['symbol'], row['tf'], row['atr_period'], float(row['mult']), row['exit']))
        if not t:
            print('  MISSING', row['symbol'], row['tf'])
            continue
        ok = (abs(float(t['is_pct']) - row['is_pct']) < 0.005 and
              abs(float(t['oos_pct']) - row['oos_pct']) < 0.005 and
              int(float(t['trades'])) == row['trades'] and
              abs(float(t['win_rate_pct']) - row['win_rate_pct']) < 0.005 and
              abs(float(t['max_dd_pct']) - row['max_total_dd_pct']) < 0.005 and
              int(float(t['pos_months'])) == row['pos_months'])
        print(' ', row['symbol'], row['tf'], 'OK' if ok else f'MISMATCH {t}')

    os.makedirs('results', exist_ok=True)
    with open('results/scalp2_stats.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        for row in out:
            w.writerow({k: (fmt(row[k]) if isinstance(row[k], float) else row[k]) for k in FIELDS})
    with open('results/scalp2_stats.json', 'w') as fh:
        json.dump(out, fh, indent=2)
    print('wrote results/scalp2_stats.csv')


if __name__ == '__main__':
    main()
