"""Summarise the 1-minute dataset and bar counts per timeframe.

Writes results/scalp_data_summary.csv with row counts, first/last bar and the
number of 1m/5m/15m/60m bars per symbol.
"""
import csv
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import scalp_engine as se


def iso(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).strftime('%Y-%m-%d %H:%M')


def main():
    rows = []
    for spec in se.SYMBOLS:
        b1 = se.load_1m(spec)
        ts = b1['ts']
        gaps = np.diff(ts)
        row = dict(
            symbol=spec['symbol'],
            rows_1m=len(ts),
            first_1m=iso(int(ts[0])),
            last_1m=iso(int(ts[-1])),
            max_gap_h=round(float(gaps.max()) / 3_600_000, 1),
            rows_5m=len(se.resample(b1, 5)['ts']),
            rows_15m=len(se.resample(b1, 15)['ts']),
            rows_60m=len(se.resample(b1, 60)['ts']),
        )
        rows.append(row)
        print(spec['symbol'], row, flush=True)
    with open('results/scalp_data_summary.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    main()
