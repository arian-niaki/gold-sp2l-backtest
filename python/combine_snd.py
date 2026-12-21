"""Merge results/snd_parts/p{1,2,3}_*.csv into results/snd_*.csv."""
import csv
import json
import os


def merge(name):
    out = f'results/snd_{name}.csv'
    with open(out, 'w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        header = None
        n = 0
        for tag in ('p1', 'p2', 'p3'):
            path = f'results/snd_parts/{tag}_{name}.csv'
            with open(path, newline='') as src:
                r = csv.reader(src)
                h = next(r)
                if header is None:
                    header = h
                    w.writerow(header)
                for row in r:
                    w.writerow(row)
                    n += 1
    print(out, n, 'rows')
    return n


def merge_weekly_choices():
    rows = []
    for tag in ('p1', 'p2', 'p3'):
        with open(f'results/snd_parts/{tag}_weekly_choices.json') as fh:
            rows.extend(json.load(fh))
    counts = {}
    total = 0
    for sym, tf, setup, target, profile, htf, session in rows:
        total += 1
        d = counts.setdefault(setup, dict(total=0, target={}, profile={}, htf={}, session={}))
        d['total'] += 1
        for key, val in (('target', target), ('profile', profile), ('htf', htf), ('session', session)):
            d[key][val] = d[key].get(val, 0) + 1
    with open('results/snd_weekly_choices.json', 'w') as fh:
        out = dict(total_selections=total, by_setup=counts)
        json.dump(out, fh, indent=2, sort_keys=True)
    print('weekly choices', total, 'selections')


if __name__ == '__main__':
    for name in ('option1', 'option2', 'filters', 'weekly'):
        merge(name)
    merge_weekly_choices()
