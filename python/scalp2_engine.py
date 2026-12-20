"""Stage-2 extensions for the AS Trade Indicator Scalp1 study.

Adds, without changing python/scalp_engine.py:
  - simulate_ext: the same backtest kernel as scalp_engine.simulate plus
      * per-bar marked equity output (for daily drawdown and loss streaks)
      * an optional absolute target price per bar (for the VAH/VAL target
        variant; zero means "do not enter at this bar").
    With tgt_mode=0 it gives the same result as scalp_engine.simulate.
  - detailed_stats: win/loss counts, max consecutive losses, max daily
    drawdown (largest peak-to-trough decline of marked equity inside one UTC
    day), max total drawdown, positive months.
  - vp_profile_features: range-based Volume Profile built from 1-minute bars
    for a session (UTC day) or rolling window (24h or 96 base bars):
    POC, VAH, VAL, distance to nearest HVN and LVN bin.
"""
import os
import sys

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scalp_engine as se
from scalp_engine import (INITIAL_EQUITY, RISK_PER_TRADE, SWAP_PER_DAY, DAY_MS,
                          SPLIT_MS)


@njit(cache=True)
def simulate_ext(o, h, l, c, ts, sig, stopline, mask, mode, k_r, use_be,
                 spread, comm_rt, lot_size, leverage, tf_ms, split_ms,
                 month_of_bar, day_of_bar, monthly_eq, eq_out,
                 tgt_mode, tgt_arr,
                 tr_entry, tr_exit, tr_dir, tr_r):
    n = len(c)
    cash = INITIAL_EQUITY
    peak = INITIAL_EQUITY
    max_dd = 0.0
    prev_mark = INITIAL_EQUITY
    eq_split = -1.0
    pos = 0
    entry_px = 0.0
    units = 0.0
    stop_px = 0.0
    tgt_px = 0.0
    r_dist = 0.0
    be_armed = 0
    entry_time = 0
    entry_cost = 0.0
    trade_swap = 0.0
    risk_d = 0.0
    last_swap_day = 0
    prev_month = -1
    n_trades = 0
    wins = 0
    gross_p = 0.0
    gross_l = 0.0
    sum_r = 0.0
    is_r = 0.0
    oos_r = 0.0
    is_tr = 0
    oos_tr = 0
    half_spread = spread / 2.0
    half_comm = comm_rt / 2.0
    max_tr = len(tr_entry)

    for i in range(n):
        d = day_of_bar[i]
        if pos != 0 and d > last_swap_day:
            sw = units * o[i] * SWAP_PER_DAY * (d - last_swap_day)
            cash -= sw
            trade_swap += sw
            last_swap_day = d
        m = month_of_bar[i]
        if prev_month >= 0 and m != prev_month:
            monthly_eq[prev_month] = prev_mark
        prev_month = m
        if eq_split < 0.0 and ts[i] >= split_ms:
            eq_split = prev_mark

        if pos != 0:
            exited = False
            fill = 0.0
            if mode == 0:
                if (pos == 1 and sig[i] == -1) or (pos == -1 and sig[i] == 1):
                    fill = c[i]
                    exited = True
            else:
                if pos == 1:
                    if l[i] <= stop_px:
                        fill = stop_px
                        if o[i] < fill:
                            fill = o[i]
                        exited = True
                    elif h[i] >= tgt_px:
                        fill = tgt_px
                        if o[i] > fill:
                            fill = o[i]
                        exited = True
                    elif use_be and be_armed == 0 and h[i] >= entry_px + r_dist:
                        stop_px = entry_px
                        be_armed = 1
                else:
                    if h[i] >= stop_px:
                        fill = stop_px
                        if o[i] > fill:
                            fill = o[i]
                        exited = True
                    elif l[i] <= tgt_px:
                        fill = tgt_px
                        if o[i] < fill:
                            fill = o[i]
                        exited = True
                    elif use_be and be_armed == 0 and l[i] <= entry_px - r_dist:
                        stop_px = entry_px
                        be_armed = 1
            if exited:
                ex_cost = half_spread * units
                if lot_size > 0.0:
                    ex_cost += (units / lot_size) * half_comm
                gross = pos * (fill - entry_px) * units
                cash += gross - ex_cost
                if cash < 0.0:
                    cash = 0.0
                net = gross - entry_cost - ex_cost - trade_swap
                rr = net / risk_d if risk_d > 0 else 0.0
                if n_trades < max_tr:
                    tr_entry[n_trades] = entry_time
                    tr_exit[n_trades] = ts[i] + tf_ms
                    tr_dir[n_trades] = pos
                    tr_r[n_trades] = rr
                n_trades += 1
                if net > 0:
                    wins += 1
                    gross_p += net
                elif net < 0:
                    gross_l -= net
                sum_r += rr
                if entry_time < split_ms:
                    is_tr += 1
                    is_r += rr
                else:
                    oos_tr += 1
                    oos_r += rr
                pos = 0

        if pos == 0 and sig[i] != 0 and mask[i] == 1:
            s = sig[i]
            allowed = True
            if tgt_mode == 1:
                tv = tgt_arr[i]
                if tv <= 0.0:
                    allowed = False
                elif s == 1 and tv <= c[i]:
                    allowed = False
                elif s == -1 and tv >= c[i]:
                    allowed = False
            if allowed:
                ep = c[i]
                sd = stopline[i]
                dist = ep - sd if s == 1 else sd - ep
                if dist < spread:
                    dist = spread
                eq_now = cash
                if eq_now > 0.05 * INITIAL_EQUITY and dist > 0.0:
                    u = eq_now * RISK_PER_TRADE / dist
                    if leverage > 0.0:
                        cap = eq_now * leverage / ep
                        if u > cap:
                            u = cap
                    if u > 0.0:
                        pos = s
                        entry_px = ep
                        units = u
                        r_dist = dist
                        stop_px = sd
                        if tgt_mode == 1:
                            tgt_px = tgt_arr[i]
                        elif mode == 0:
                            tgt_px = 0.0
                        else:
                            tgt_px = ep + s * k_r * dist
                        be_armed = 0
                        ec = half_spread * units
                        if lot_size > 0.0:
                            ec += (units / lot_size) * half_comm
                        cash -= ec
                        entry_cost = ec
                        trade_swap = 0.0
                        risk_d = units * dist
                        entry_time = ts[i] + tf_ms
                        last_swap_day = d

        if pos != 0:
            mark = cash + pos * (c[i] - entry_px) * units
        else:
            mark = cash
        eq_out[i] = mark
        if mark > peak:
            peak = mark
        if peak > 0.0:
            dd = (peak - mark) / peak
            if dd > max_dd:
                max_dd = dd
        prev_mark = mark

    if pos != 0:
        i = n - 1
        ex_cost = half_spread * units
        if lot_size > 0.0:
            ex_cost += (units / lot_size) * half_comm
        gross = pos * (c[i] - entry_px) * units
        cash += gross - ex_cost
        if cash < 0.0:
            cash = 0.0
        net = gross - entry_cost - ex_cost - trade_swap
        rr = net / risk_d if risk_d > 0 else 0.0
        if n_trades < max_tr:
            tr_entry[n_trades] = entry_time
            tr_exit[n_trades] = ts[i] + tf_ms
            tr_dir[n_trades] = pos
            tr_r[n_trades] = rr
        n_trades += 1
        if net > 0:
            wins += 1
            gross_p += net
        elif net < 0:
            gross_l -= net
        sum_r += rr
        if entry_time < split_ms:
            is_tr += 1
            is_r += rr
        else:
            oos_tr += 1
            oos_r += rr
        pos = 0
        prev_mark = cash

    if prev_month >= 0:
        monthly_eq[prev_month] = prev_mark
    if eq_split < 0.0:
        eq_split = INITIAL_EQUITY

    final_eq = cash if cash > 0.0 else 0.0
    net_pct = (final_eq / INITIAL_EQUITY - 1.0) * 100.0
    is_pct = (eq_split / INITIAL_EQUITY - 1.0) * 100.0
    oos_pct = (final_eq / eq_split - 1.0) * 100.0 if eq_split > 0 else 0.0
    if gross_l > 0.0:
        pf = gross_p / gross_l
    elif gross_p > 0.0:
        pf = 1e12
    else:
        pf = 0.0
    win_rate = (wins / n_trades * 100.0) if n_trades > 0 else 0.0
    return (net_pct, is_pct, oos_pct, n_trades, is_tr, oos_tr, win_rate, pf,
            max_dd * 100.0, final_eq, sum_r, is_r, oos_r)


class Runner2(se.Runner):
    """se.Runner plus target-override runs and detailed equity/trade outputs."""

    def __init__(self, ctx, spec):
        super().__init__(ctx, spec)
        self.eq_out = np.empty(self.n)
        self.tgt_arr = np.zeros(self.n)

    def run_ext(self, period, mult, exit_id, mask=None, tgt_mode=0, tgt_arr=None,
                want_trades=False):
        stop, sig = self.signals(period, mult)
        if mask is None:
            mask = self._all_mask()
        _, mode, _, k_r, use_be = se.EXIT_BY_ID[exit_id]
        if tgt_mode == 1:
            # Target-override runs: hard stop at the entry trailing stop, exit
            # at the absolute target price given by tgt_arr, no break-even.
            mode = 1
            use_be = False
        self.monthly_eq.fill(-1.0)
        spec = self.spec
        ta = self.tgt_arr if tgt_arr is None else np.ascontiguousarray(tgt_arr, dtype=np.float64)
        res = simulate_ext(
            self.ctx['bars']['open'], self.ctx['bars']['high'], self.ctx['bars']['low'],
            self.ctx['bars']['close'], self.ctx['bars']['ts'], sig, stop, mask,
            mode, k_r, use_be, spec['spread'], spec['commission_rt'], spec['lot_size'],
            spec['leverage'], float(self.ctx['tf_ms']), float(SPLIT_MS),
            self.ctx['month'], self.ctx['day'], self.monthly_eq, self.eq_out,
            int(tgt_mode), ta,
            self.tr_entry, self.tr_exit, self.tr_dir, self.tr_r,
        )
        (net_pct, is_pct, oos_pct, n_trades, is_tr, oos_tr, win_rate, pf,
         max_dd, final_eq, sum_r, is_r, oos_r) = res
        eqs = self.monthly_eq.copy()
        pos_m = neg_m = flat_m = 0
        prev = INITIAL_EQUITY
        for k in range(60):
            eq = eqs[k] if eqs[k] >= 0 else prev
            if eq > prev + 1e-9:
                pos_m += 1
            elif eq < prev - 1e-9:
                neg_m += 1
            else:
                flat_m += 1
            prev = eq
        out = dict(
            net_pct=net_pct, is_pct=is_pct, oos_pct=oos_pct, trades=int(n_trades),
            trades_is=int(is_tr), trades_oos=int(oos_tr), win_rate=win_rate,
            profit_factor=pf, max_dd_pct=max_dd, pos_months=pos_m, neg_months=neg_m,
            flat_months=flat_m, sum_r=sum_r, is_sum_r=is_r, oos_sum_r=oos_r,
            final_equity=final_eq,
        )
        if want_trades:
            k = min(int(n_trades), len(self.tr_entry))
            out['trades_list'] = (
                self.tr_entry[:k].copy(), self.tr_exit[:k].copy(),
                self.tr_dir[:k].copy(), self.tr_r[:k].copy(),
            )
            out['eq_curve'] = self.eq_out.copy()
        return out


def daily_dd_pct(eq, ts_ms, tf_ms):
    """Largest peak-to-trough decline of marked equity inside one UTC day.

    The peak starts at the previous day's last mark; each bar-close mark is
    compared with the running peak of the current day.
    """
    day = (ts_ms + tf_ms) // DAY_MS
    max_dd = 0.0
    peak = 0.0
    prev_day = -1
    for i in range(len(eq)):
        d = day[i]
        if d != prev_day:
            peak = eq[i]
            prev_day = d
        if eq[i] > peak:
            peak = eq[i]
        if peak > 0:
            dd = (peak - eq[i]) / peak
            if dd > max_dd:
                max_dd = dd
    return max_dd * 100.0


def loss_streaks(r):
    """(wins, losses, flats, max consecutive losing trades)."""
    wins = losses = flats = 0
    cur = 0
    mx = 0
    for x in r:
        if x > 0:
            wins += 1
            cur = 0
        elif x < 0:
            losses += 1
            cur += 1
            if cur > mx:
                mx = cur
        else:
            flats += 1
    return wins, losses, flats, mx


# --------------------------------------------------------------------------
# Volume Profile features from 1-minute bars
# --------------------------------------------------------------------------

@njit(cache=True)
def vp_profile_features(ts1m, h1m, l1m, c1m, base_ts, base_close, tf_ms,
                        source, n_bins, min_bars,
                        out_poc, out_vah, out_val, out_hvn_d, out_lvn_d):
    """Range-based Volume Profile for every base bar (known at bar close).

    source 0: session = 1-minute bars of the current UTC day up to bar close
    source 1: rolling 24h = 1-minute bars with close in [T-24h, T]
    source 2: rolling 96 bars = 1-minute bars from the start of base bar i-95
    Each 1-minute bar adds its high-low range uniformly over the price bins
    it covers ("range-based volume" proxy; the OHLC feed has no real volume).
    Bins: n_bins equal bins over the window low..high. POC = centre of the
    heaviest bin. Value area = 70% of total range volume, grown from POC by
    adding the heavier adjacent bin. HVN: bin >= 1.5 x mean bin; LVN:
    0 < bin <= 0.5 x mean. Distances are from the base close to the nearest
    HVN / LVN bin centre, in price units (NaN if none).
    """
    n = len(base_ts)
    n1 = len(ts1m)
    hist = np.zeros(n_bins)
    centers = np.empty(n_bins)
    for i in range(n):
        out_poc[i] = np.nan
        out_vah[i] = np.nan
        out_val[i] = np.nan
        out_hvn_d[i] = np.nan
        out_lvn_d[i] = np.nan
        T = base_ts[i] + tf_ms
        b = np.searchsorted(ts1m, T - 60000, side='right') - 1
        if b < 0:
            continue
        if source == 0:
            day_start = (T // DAY_MS) * DAY_MS
            a = np.searchsorted(ts1m, day_start, side='left')
        elif source == 1:
            a = np.searchsorted(ts1m, T - 1440 * 60000, side='left')
        else:
            k = i - 95
            if k < 0:
                k = 0
            a = np.searchsorted(ts1m, base_ts[k], side='left')
        m = b - a + 1
        if m < min_bars:
            continue
        lo = l1m[a]
        hi = h1m[a]
        for j in range(a + 1, b + 1):
            if l1m[j] < lo:
                lo = l1m[j]
            if h1m[j] > hi:
                hi = h1m[j]
        if not (hi > lo):
            continue
        w = (hi - lo) / n_bins
        for k in range(n_bins):
            hist[k] = 0.0
        for j in range(a, b + 1):
            lj = l1m[j]
            hj = h1m[j]
            if not (hj > lj):
                continue
            k0 = int((lj - lo) / w)
            k1 = int((hj - lo) / w)
            if k0 < 0:
                k0 = 0
            if k1 >= n_bins:
                k1 = n_bins - 1
            if k0 == k1:
                hist[k0] += hj - lj
            else:
                for k in range(k0, k1 + 1):
                    blo = lo + k * w
                    bhi = blo + w
                    left = lj if lj > blo else blo
                    right = hj if hj < bhi else bhi
                    if right > left:
                        hist[k] += right - left
        total = 0.0
        pmax = 0
        for k in range(n_bins):
            total += hist[k]
            if hist[k] > hist[pmax]:
                pmax = k
        if total <= 0.0:
            continue
        # value area 70%
        target = 0.7 * total
        cum = hist[pmax]
        li = pmax
        ui = pmax
        while cum < target and (li > 0 or ui < n_bins - 1):
            up = hist[ui + 1] if ui < n_bins - 1 else -1.0
            dn = hist[li - 1] if li > 0 else -1.0
            if up >= dn:
                ui += 1
                cum += hist[ui]
            else:
                li -= 1
                cum += hist[li]
        out_poc[i] = lo + (pmax + 0.5) * w
        out_val[i] = lo + li * w
        out_vah[i] = lo + (ui + 1) * w
        mean = total / n_bins
        c = base_close[i]
        hd = 1e18
        ld = 1e18
        for k in range(n_bins):
            ctr = lo + (k + 0.5) * w
            d = abs(ctr - c)
            if hist[k] >= 1.5 * mean:
                if d < hd:
                    hd = d
            elif hist[k] > 0.0 and hist[k] <= 0.5 * mean:
                if d < ld:
                    ld = d
        if hd < 1e17:
            out_hvn_d[i] = hd
        if ld < 1e17:
            out_lvn_d[i] = ld
    return 0


def align_last(series_ts, series_ts_close, values, T):
    """Value of the last series bar that is already closed at time T."""
    p = np.searchsorted(series_ts_close, T, side='right') - 1
    out = np.full(len(T), np.nan)
    ok = p >= 0
    out[ok] = values[p[ok]]
    return out, p
