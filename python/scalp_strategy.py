"""Clean Python port of "AS Trade Indicator Scalp1" (williew1, Pine v4).

Original logic (no target, no R:R, no filters):
    xATR  = atr(5)                     (Wilder RMA)
    nLoss = 3.5 * xATR
    trailing stop ratchets with close and flips side when close crosses it
    Long  = crossover(close, trailing stop)
    Short = crossunder(close, trailing stop)

This file adds (all optional, defaults reproduce the original):
  - R:R exits: trailing exit (default), or fixed 1R / 1.5R / 2R / 3R target
    with the hard stop at the trailing-stop value at entry, optionally moving
    the stop to break-even after +1R.
  - Filters: HTF EMA(200/50) on the next timeframe up, RSI(14), ADX(14),
    ATR(14) percentile band, sessions, day of week, bar range vs ATR.
  - Entry and exit at the signal bar close (same as a close-based alert).

This is the readable reference implementation; python/scalp_engine.py is the
fast numba version used for the large grid and gives the same signals/trades.

Usage:
    python3 python/scalp_strategy.py data/raw1m/xauusd-m1-bid-2021-01-01-2025-12-31.csv \
        --tf 15 --period 5 --mult 3.5 --exit trail
Reads a Dukascopy CSV: timestamp,open,high,low,close (timestamp in ms).
"""
import argparse
import csv
import math
from statistics import mean

DAY_MS = 86_400_000
SPLIT_MS = 1719792000000  # 2024-07-01T00:00:00Z


# ---------------------------------------------------------------- data ------

def read_csv(path):
    ts, o, h, l, c = [], [], [], [], []
    with open(path) as fh:
        rd = csv.reader(fh)
        next(rd)
        for row in rd:
            if len(row) < 5:
                continue
            ts.append(int(row[0]))
            o.append(float(row[1]))
            h.append(float(row[2]))
            l.append(float(row[3]))
            c.append(float(row[4]))
    return ts, o, h, l, c


def resample(ts, o, h, l, c, minutes):
    step = minutes * 60_000
    out_t, out_o, out_h, out_l, out_c = [], [], [], [], []
    cur = None
    for i in range(len(ts)):
        key = ts[i] // step
        if key != cur:
            cur = key
            out_t.append(key * step)
            out_o.append(o[i]); out_h.append(h[i]); out_l.append(l[i]); out_c.append(c[i])
        else:
            if h[i] > out_h[-1]:
                out_h[-1] = h[i]
            if l[i] < out_l[-1]:
                out_l[-1] = l[i]
            out_c[-1] = c[i]
    return out_t, out_o, out_h, out_l, out_c


# ------------------------------------------------------------ indicators ---

def atr_wilder(h, l, c, period):
    """Wilder RMA of true range, same as Pine ta.atr(period)."""
    n = len(c)
    out = [None] * n
    tr = [h[0] - l[0]] + [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])) for i in range(1, n)]
    if n <= period + 1:
        return out
    a = mean(tr[1:period + 1])
    out[period] = a
    for i in range(period + 1, n):
        a = (a * (period - 1) + tr[i]) / period
        out[i] = a
    return out


def rsi_wilder(c, period=14):
    n = len(c)
    out = [None] * n
    if n <= period + 1:
        return out
    g = l = 0.0
    for i in range(1, period + 1):
        d = c[i] - c[i - 1]
        g += max(d, 0.0)
        l += max(-d, 0.0)
    ag, al = g / period, l / period
    out[period] = 100.0 if al == 0 else 100.0 - 100.0 / (1 + ag / al)
    for i in range(period + 1, n):
        d = c[i] - c[i - 1]
        ag = (ag * (period - 1) + max(d, 0.0)) / period
        al = (al * (period - 1) + max(-d, 0.0)) / period
        out[i] = 100.0 if al == 0 else 100.0 - 100.0 / (1 + ag / al)
    return out


def adx_wilder(h, l, c, period=14):
    n = len(c)
    out = [0.0] * n
    if n <= period * 2 + 1:
        return out
    tr = [0.0] * n
    pdm = [0.0] * n
    mdm = [0.0] * n
    tr[0] = h[0] - l[0]
    for i in range(1, n):
        up = h[i] - h[i - 1]
        dn = l[i - 1] - l[i]
        pdm[i] = up if up > dn and up > 0 else 0.0
        mdm[i] = dn if dn > up and dn > 0 else 0.0
        tr[i] = max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
    s_tr = sum(tr[1:period + 1]); s_p = sum(pdm[1:period + 1]); s_m = sum(mdm[1:period + 1])
    dx = [0.0] * n
    start = period
    rows = []
    for i in range(period, n):
        if i > period:
            s_tr = s_tr - s_tr / period + tr[i]
            s_p = s_p - s_p / period + pdm[i]
            s_m = s_m - s_m / period + mdm[i]
        pdi = 100 * s_p / s_tr if s_tr else 0.0
        mdi = 100 * s_m / s_tr if s_tr else 0.0
        dx[i] = 100 * abs(pdi - mdi) / (pdi + mdi) if pdi + mdi else 0.0
    adx = mean(dx[start:start + period])
    out[start + period - 1] = adx
    for i in range(start + period, n):
        adx = (adx * (period - 1) + dx[i]) / period
        out[i] = adx
    return out


def ema(values, period):
    out = []
    k = 2.0 / (period + 1.0)
    for i, v in enumerate(values):
        out.append(v if i == 0 else v * k + out[-1] * (1 - k))
    return out


def trailing_stop_signals(close, atr, mult):
    """Pine v4 logic. Returns (stop[], signal[]) with signal 1=Long, -1=Short."""
    n = len(close)
    stop = [None] * n
    sig = [0] * n
    prev_stop = 0.0
    for i in range(n):
        a = atr[i]
        if a is None or math.isnan(a):
            continue
        c = close[i]
        nl = mult * a
        if i == 0:
            st = c - nl
        else:
            pc = close[i - 1]
            if c > prev_stop and pc > prev_stop:
                st = max(prev_stop, c - nl)
            elif c < prev_stop and pc < prev_stop:
                st = min(prev_stop, c + nl)
            else:
                st = c - nl if c > prev_stop else c + nl
            if i > 0 and stop[i - 1] is not None:
                if c > st and pc <= prev_stop:
                    sig[i] = 1
                elif c < st and pc >= prev_stop:
                    sig[i] = -1
        stop[i] = st
        prev_stop = st
    return stop, sig


# --------------------------------------------------------------- filters ---

def filter_pass(fid, close, feats, sig, i):
    """Evaluate one filter at signal bar i (direction sig[i])."""
    if fid == 'none':
        return True
    d = sig[i]
    if fid == 'htf_ema200':
        e = feats['htf_ema200'][i]
        return e is not None and (close[i] > e if d == 1 else close[i] < e)
    if fid == 'htf_ema50':
        e = feats['htf_ema50'][i]
        return e is not None and (close[i] > e if d == 1 else close[i] < e)
    if fid == 'rsi_side':
        r = feats['rsi'][i]
        return r is not None and (r > 50 if d == 1 else r < 50)
    if fid == 'adx_ge20':
        return feats['adx'][i] >= 20
    if fid == 'adx_ge25':
        return feats['adx'][i] >= 25
    if fid == 'atr_band_25_90':
        p = feats['atr_pct'][i]
        return p is not None and 0.25 <= p <= 0.90
    if fid == 'london_only':
        return 420 <= feats['mod'][i] < 960
    if fid == 'ny_open_only':
        return 810 <= feats['mod'][i] < 1020
    if fid == 'skip_asia':
        return feats['mod'][i] >= 420
    if fid == 'skip_monday':
        return feats['dow'][i] != 1
    if fid == 'skip_friday':
        return feats['dow'][i] != 5
    if fid == 'bar_range_ge1atr':
        return feats['range_ratio'][i] >= 1.0
    if fid == 'bar_range_ge1_5atr':
        return feats['range_ratio'][i] >= 1.5
    raise ValueError(fid)


# ------------------------------------------------------------- backtest ----

def backtest(ts, o, h, l, c, tf_min, period=5, mult=3.5, exit_id='trail',
             filters=(), spread=0.0, commission_rt=0.0, lot_size=0.0,
             leverage=0.0, initial_equity=10_000.0, risk=0.01,
             swap_per_day=0.00015, split_ms=SPLIT_MS, verbose=True):
    """One-symbol backtest. Returns a dict of metrics and the trade list.

    Costs: half spread on entry and exit, commission per lot round turn split
    on both sides, swap = swap_per_day x notional per calendar day.
    Sizing: risk % of current equity from entry to the initial hard stop,
    capped by leverage when leverage > 0 (crypto 1:10).
    """
    tf_ms = tf_min * 60_000
    atr = atr_wilder(h, l, c, period)
    stop_line, sig = trailing_stop_signals(c, atr, mult)
    n = len(c)
    exit_cfg = {
        'trail': (0.0, False), 'fixed_1R': (1.0, False), 'fixed_1_5R': (1.5, False),
        'fixed_2R': (2.0, False), 'fixed_3R': (3.0, False),
        'fixed_2R_be1R': (2.0, True), 'fixed_3R_be1R': (3.0, True),
    }[exit_id]
    k_r, use_be = exit_cfg
    fset = list(filters)
    # features only needed when filters are used
    feats = None
    if fset:
        rsi = rsi_wilder(c, 14)
        adx = adx_wilder(h, l, c, 14)
        atr14 = atr_wilder(h, l, c, 14)
        window = int(30 * 24 * 60 / tf_min)
        pct = [None] * n
        for i in range(window, n):
            a = atr14[i]
            if a is None:
                continue
            pct[i] = sum(1 for j in range(i - window, i + 1) if atr14[j] <= a) / (window + 1)
        feats = dict(rsi=rsi, adx=adx, atr_pct=pct, mod=[(t + tf_ms) % DAY_MS // 60_000 for t in ts],
                     dow=[((t + tf_ms) // DAY_MS + 4) % 7 for t in ts],
                     range_ratio=[(h[i] - l[i]) / atr14[i - 1] if i > 0 and atr14[i - 1] else 0.0 for i in range(n)])

    def comm(units):
        return (units / lot_size) * (commission_rt / 2) if lot_size > 0 else 0.0

    cash = initial_equity
    peak = initial_equity
    max_dd = 0.0
    prev_mark = initial_equity
    eq_split = None
    pos = 0
    trades = []
    entry_px = units = stop_px = tgt_px = r_dist = 0.0
    be_armed = False
    entry_time = 0
    entry_cost = trade_swap = risk_d = 0.0
    last_day = None

    for i in range(n):
        t_close = ts[i] + tf_ms
        day = t_close // DAY_MS
        if pos != 0 and day > last_day:
            sw = units * o[i] * swap_per_day * (day - last_day)
            cash -= sw
            trade_swap += sw
            last_day = day
        if eq_split is None and ts[i] >= split_ms:
            eq_split = prev_mark

        if pos != 0:
            fill = None
            if exit_id == 'trail':
                if (pos == 1 and sig[i] == -1) or (pos == -1 and sig[i] == 1):
                    fill = c[i]
            else:
                if pos == 1:
                    if l[i] <= stop_px:
                        fill = min(o[i], stop_px)
                    elif h[i] >= tgt_px:
                        fill = max(o[i], tgt_px)
                    elif use_be and not be_armed and h[i] >= entry_px + r_dist:
                        stop_px = entry_px
                        be_armed = True
                else:
                    if h[i] >= stop_px:
                        fill = max(o[i], stop_px)
                    elif l[i] <= tgt_px:
                        fill = min(o[i], tgt_px)
                    elif use_be and not be_armed and l[i] <= entry_px - r_dist:
                        stop_px = entry_px
                        be_armed = True
            if fill is not None:
                ex_cost = spread / 2 * units + comm(units)
                gross = pos * (fill - entry_px) * units
                cash += gross - ex_cost
                if cash < 0:
                    cash = 0.0
                net = gross - entry_cost - ex_cost - trade_swap
                trades.append(dict(entry_time=entry_time, exit_time=t_close, dir=pos,
                                   net=net, r=net / risk_d if risk_d > 0 else 0.0))
                pos = 0

        if pos == 0 and sig[i] != 0 and stop_line[i] is not None:
            if feats is None or all(filter_pass(f, c, feats, sig, i) for f in fset):
                s = sig[i]
                ep = c[i]
                sd = stop_line[i]
                dist = max(ep - sd if s == 1 else sd - ep, spread)
                eq_now = cash
                if eq_now > 0.05 * initial_equity and dist > 0:
                    u = eq_now * risk / dist
                    if leverage > 0:
                        u = min(u, eq_now * leverage / ep)
                    if u > 0:
                        pos, entry_px, units, r_dist, stop_px = s, ep, u, dist, sd
                        tgt_px = ep + s * k_r * dist
                        be_armed = False
                        entry_cost = spread / 2 * units + comm(units)
                        cash -= entry_cost
                        trade_swap = 0.0
                        risk_d = units * dist
                        entry_time = t_close
                        last_day = day

        mark = cash + (pos * (c[i] - entry_px) * units if pos != 0 else 0.0)
        if mark > peak:
            peak = mark
        if peak > 0:
            max_dd = max(max_dd, (peak - mark) / peak)
        prev_mark = mark

    if pos != 0:
        i = n - 1
        ex_cost = spread / 2 * units + comm(units)
        gross = pos * (c[i] - entry_px) * units
        cash += gross - ex_cost
        if cash < 0:
            cash = 0.0
        net = gross - entry_cost - ex_cost - trade_swap
        trades.append(dict(entry_time=entry_time, exit_time=ts[i] + tf_ms, dir=pos,
                           net=net, r=net / risk_d if risk_d > 0 else 0.0))
        prev_mark = cash

    if eq_split is None:
        eq_split = initial_equity
    final_eq = max(cash, 0.0)
    is_trades = [tr for tr in trades if tr['entry_time'] < split_ms]
    oos_trades = [tr for tr in trades if tr['entry_time'] >= split_ms]
    gp = sum(tr['net'] for tr in trades if tr['net'] > 0)
    gl = -sum(tr['net'] for tr in trades if tr['net'] < 0)
    res = dict(
        trades=len(trades), trades_is=len(is_trades), trades_oos=len(oos_trades),
        is_pct=(eq_split / initial_equity - 1) * 100,
        oos_pct=(final_eq / eq_split - 1) * 100 if eq_split > 0 else 0.0,
        net_pct=(final_eq / initial_equity - 1) * 100,
        win_rate=100 * sum(1 for tr in trades if tr['net'] > 0) / len(trades) if trades else 0.0,
        profit_factor=gp / gl if gl > 0 else (float('inf') if gp > 0 else 0.0),
        max_dd_pct=max_dd * 100,
        sum_r=sum(tr['r'] for tr in trades),
    )
    if verbose:
        print(res)
    return res, trades


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('csv_file')
    ap.add_argument('--tf', type=int, default=15, choices=[1, 5, 15, 60], help='timeframe in minutes')
    ap.add_argument('--period', type=int, default=5, help='ATR period')
    ap.add_argument('--mult', type=float, default=3.5, help='ATR multiplier')
    ap.add_argument('--exit', default='trail',
                    choices=['trail', 'fixed_1R', 'fixed_1_5R', 'fixed_2R', 'fixed_3R',
                             'fixed_2R_be1R', 'fixed_3R_be1R'])
    ap.add_argument('--filters', default='', help='comma list, e.g. rsi_side,adx_ge25')
    ap.add_argument('--spread', type=float, default=0.0)
    ap.add_argument('--commission', type=float, default=0.0, help='round turn per lot')
    ap.add_argument('--lot-size', type=float, default=0.0)
    ap.add_argument('--leverage', type=float, default=0.0)
    args = ap.parse_args()
    ts, o, h, l, c = read_csv(args.csv_file)
    if args.tf > 1:
        ts, o, h, l, c = resample(ts, o, h, l, c, args.tf)
    filters = [f for f in args.filters.split(',') if f]
    backtest(ts, o, h, l, c, args.tf, period=args.period, mult=args.mult, exit_id=args.exit,
             filters=filters, spread=args.spread, commission_rt=args.commission,
             lot_size=args.lot_size, leverage=args.leverage)


if __name__ == '__main__':
    main()
