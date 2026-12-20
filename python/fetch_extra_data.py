"""Fetch the two extra data sets used in stage 2 of the ATR scalp study.

1. US Dollar Index (DXY, ICE) 1-minute bars from HistData.com
   (https://www.histdata.com, instrument UDX/USD, generic ASCII M1, yearly
   archives 2021..2025, free). HistData timestamps are EST (UTC-5, no DST);
   this script converts them to UTC milliseconds. Output:
       data/extra/dxy_m1.csv  (timestamp_ms,open,high,low,close)

2. ETH.D and BTC.D dominance (daily, 00:00 UTC snapshots) from the public
   CoinMarketCap web endpoint
   https://api.coinmarketcap.com/data-api/v3/global-metrics/quotes/historical
   Output:
       data/dominance_daily.csv  (date,btc_dominance,eth_dominance)

Run:  python3 python/fetch_extra_data.py [--skip-dxy] [--skip-dom]
"""
import argparse
import csv
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/120 Safari/537.36')
HD_BASE = 'https://www.histdata.com'
HD_PAGE = HD_BASE + '/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/udxusd/{}'
HD_POST = HD_BASE + '/get.php'
EST_OFFSET_MS = 5 * 3600 * 1000  # HistData timestamps are UTC-5 (no DST)


def http(url, data=None, referer=None, timeout=180):
    headers = {'User-Agent': UA}
    if referer:
        headers['Referer'] = referer
    req = urllib.request.Request(url, data=data, headers=headers)
    return urllib.request.urlopen(req, timeout=timeout).read()


def fetch_dxy(years):
    out_dir = os.path.join(ROOT, 'data', 'extra')
    os.makedirs(out_dir, exist_ok=True)
    cache = os.path.join(out_dir, 'histdata_zips')
    os.makedirs(cache, exist_ok=True)
    rows = []
    for year in years:
        page = HD_PAGE.format(year)
        html = http(page).decode('utf-8', 'ignore')
        m = re.search(r'id="tk"\s+value="([0-9a-f]+)"', html) or re.search(r'value="([0-9a-f]{32})"', html)
        if not m:
            raise RuntimeError(f'no token for {year}')
        tk = m.group(1)
        dm = re.search(r'id="datemonth"\s+value="(\d+)"', html)
        datemonth = dm.group(1) if dm else str(year)
        body = urllib.parse.urlencode({
            'tk': tk, 'date': str(year), 'datemonth': datemonth,
            'platform': 'ASCII', 'timeframe': 'M1', 'fxpair': 'UDXUSD',
        }).encode()
        zpath = os.path.join(cache, f'UDXUSD_M1_{year}.zip')
        if not os.path.exists(zpath):
            data = http(HD_POST, data=body, referer=page)
            if data[:2] != b'PK':
                raise RuntimeError(f'year {year}: unexpected response {data[:80]!r}')
            with open(zpath, 'wb') as fh:
                fh.write(data)
            time.sleep(2)
        with zipfile.ZipFile(zpath) as zf:
            name = [n for n in zf.namelist() if n.endswith(f'_{year}.csv')][0]
            raw = zf.read(name).decode('ascii', 'ignore')
        n_year = 0
        for line in raw.splitlines():
            parts = line.split(';')
            if len(parts) < 6:
                continue
            dtm = parts[0].split()
            if len(dtm) != 2:
                continue
            d, t = dtm
            o, h, l, c = parts[1:5]
            # d = YYYYMMDD, t = HHMMSS (EST, UTC-5)
            y, mo, da = int(d[:4]), int(d[4:6]), int(d[6:8])
            hh, mi, ss = int(t[:2]), int(t[2:4]), int(t[4:6])
            import datetime as dt
            ts = int(dt.datetime(y, mo, da, hh, mi, ss, tzinfo=dt.timezone.utc).timestamp() * 1000)
            ts += EST_OFFSET_MS
            rows.append((ts, float(o), float(h), float(l), float(c)))
            n_year += 1
        print(f'DXY {year}: {n_year} rows', flush=True)
    rows.sort(key=lambda r: r[0])
    # Drop duplicate timestamps (DST seams / year overlap).
    dedup = []
    last = None
    for r in rows:
        if r[0] != last:
            dedup.append(r)
            last = r[0]
    out = os.path.join(out_dir, 'dxy_m1.csv')
    with open(out, 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['timestamp', 'open', 'high', 'low', 'close'])
        for r in dedup:
            w.writerow([r[0], f'{r[1]:.5f}', f'{r[2]:.5f}', f'{r[3]:.5f}', f'{r[4]:.5f}'])
    print(f'wrote {out}: {len(dedup)} rows, first {dedup[0][0]}, last {dedup[-1][0]}', flush=True)


def fetch_dominance():
    raw_dir = os.path.join(ROOT, 'data', 'extra')
    os.makedirs(raw_dir, exist_ok=True)
    raw_path = os.path.join(raw_dir, 'cmc_global_daily.json')
    url = ('https://api.coinmarketcap.com/data-api/v3/global-metrics/quotes/historical'
           '?convertId=2781&format=chart&interval=1d&timeStart=1609459200&timeEnd=1767139200')
    if not os.path.exists(raw_path) or os.path.getsize(raw_path) < 10000:
        data = http(url, timeout=120)
        with open(raw_path, 'wb') as fh:
            fh.write(data)
    with open(raw_path) as fh:
        js = json.load(fh)
    quotes = js['data']['quotes']
    rows = []
    for q in quotes:
        ts = q['timestamp']
        # "2021-01-01T00:00:00.000Z" -> date + timestamp date at 00:00 UTC
        rows.append((ts[:10], q['btcDominance'], q['ethDominance']))
    rows.sort()
    out = os.path.join(ROOT, 'data', 'dominance_daily.csv')
    with open(out, 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['date', 'btc_dominance', 'eth_dominance'])
        for r in rows:
            w.writerow([r[0], f'{r[1]:.4f}', f'{r[2]:.4f}'])
    print(f'wrote {out}: {len(rows)} rows, {rows[0][0]}..{rows[-1][0]}', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--skip-dxy', action='store_true')
    ap.add_argument('--skip-dom', action='store_true')
    ap.add_argument('--years', default='2021,2022,2023,2024,2025')
    args = ap.parse_args()
    if not args.skip_dxy:
        fetch_dxy([int(y) for y in args.years.split(',')])
    if not args.skip_dom:
        fetch_dominance()


if __name__ == '__main__':
    main()
