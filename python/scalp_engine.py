"""Fast Python engine for the "AS Trade Indicator Scalp1" ATR trailing-stop strategy.

Port of the Pine v4 indicator by williew1:
    xATR = atr(period)                      (Wilder RMA)
    nLoss = mult * xATR
    trailing stop ratchets with close and flips side when close crosses it
    Long  = crossover(close, trailingStop)
    Short = crossunder(close, trailingStop)
    entry/exit on the bar close of the cross.

Adds R:R exits, filters, per-symbol tuning and weekly refit. Costs, leverage,
swap and the in-sample/holdout split are the same as the earlier Fibonacci runs.

The hot loops use numba (same logic as python/scalp_strategy.py, the clean
readable version). Data: 1-minute Dukascopy bid bars for 11 symbols.
"""
import math
import numpy as np
from numba import njit

INITIAL_EQUITY = 10_000.0
RISK_PER_TRADE = 0.01
SWAP_PER_DAY = 0.00015
DAY_MS = 86_400_000
START_MS = 1609459200000          # 2021-01-01T00:00:00Z
END_MS = 1767225599000            # 2025-12-31T23:59:59Z
SPLIT_MS = 1719792000000          # 2024-07-01T00:00:00Z

SYMBOLS = [
    dict(symbol='NDXUSD', file='usatechidxusd', spread=1.5, commission_rt=0.0, lot_size=0.0, leverage=0.0),
    dict(symbol='DJIUSD', file='usa30idxusd', spread=4.0, commission_rt=0.0, lot_size=0.0, leverage=0.0),
    dict(symbol='ETHUSD', file='ethusd', spread=1.5, commission_rt=0.0, lot_size=0.0, leverage=10.0),
    dict(symbol='BRNUSD', file='brentcmdusd', spread=0.04, commission_rt=0.0, lot_size=0.0, leverage=0.0),
    dict(symbol='XAUUSD', file='xauusd', spread=0.30, commission_rt=4.20, lot_size=100.0, leverage=0.0),
    dict(symbol='SPXUSD', file='usa500idxusd', spread=0.6, commission_rt=0.0, lot_size=0.0, leverage=0.0),
    dict(symbol='DAXEUR', file='deuidxeur', spread=1.5, commission_rt=0.0, lot_size=0.0, leverage=0.0),
    dict(symbol='XAGUSD', file='xagusd', spread=0.03, commission_rt=4.20, lot_size=5000.0, leverage=0.0),
    dict(symbol='DSHUSD', file='dshusd', spread=0.03, commission_rt=0.0, lot_size=0.0, leverage=10.0),
    dict(symbol='LTCUSD', file='ltcusd', spread=0.06, commission_rt=0.0, lot_size=0.0, leverage=10.0),
    dict(symbol='EURUSD', file='eurusd', spread=0.00012, commission_rt=4.20, lot_size=100000.0, leverage=0.0),
]
BY_SYMBOL = {s['symbol']: s for s in SYMBOLS}

TIMEFRAMES = [('1m', 1), ('5m', 5), ('15m', 15), ('60m', 60)]
TF_MIN = dict(TIMEFRAMES)
NEXT_TF_MIN = {'1m': 5, '5m': 15, '15m': 60, '60m': 240}

ATR_PERIODS = list(range(3, 21))                      # 3..20 (18 values)
ATR_MULTS = [1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0]  # 1.5..6.0 (10 values)
DEFAULT_PERIOD = 5
DEFAULT_MULT = 3.5

# Exit models: id -> (code, label, target in R or 0 for trail, break-even after 1R)
EXITS = [
    ('trail', 0, 'Trailing exit (opposite cross), no target', 0.0, False),
    ('fixed_1R', 1, 'Fixed 1R target, hard stop at initial trailing stop', 1.0, False),
    ('fixed_1_5R', 2, 'Fixed 1.5R target, hard stop at initial trailing stop', 1.5, False),
    ('fixed_2R', 3, 'Fixed 2R target, hard stop at initial trailing stop', 2.0, False),
    ('fixed_3R', 4, 'Fixed 3R target, hard stop at initial trailing stop', 3.0, False),
    ('fixed_2R_be1R', 5, 'Fixed 2R target, stop moved to break-even after +1R', 2.0, True),
    ('fixed_3R_be1R', 6, 'Fixed 3R target, stop moved to break-even after +1R', 3.0, True),
]
EXIT_BY_ID = {e[0]: e for e in EXITS}

FILTERS = [
    ('htf_ema200', 'HTF trend', 'Close aligned with EMA200 on the next timeframe up'),
    ('htf_ema50', 'HTF trend', 'Close aligned with EMA50 on the next timeframe up'),
    ('rsi_side', 'Momentum', 'RSI(14) above 50 for long, below 50 for short'),
    ('adx_ge20', 'Momentum', 'ADX(14) at least 20'),
    ('adx_ge25', 'Momentum', 'ADX(14) at least 25'),
    ('atr_band_25_90', 'Volatility', 'ATR(14) percentile in [25, 90] of trailing 30 days'),
    ('london_only', 'Time (UTC)', 'Entry between 07:00 and 16:00 UTC'),
    ('ny_open_only', 'Time (UTC)', 'Entry between 13:30 and 17:00 UTC'),
    ('skip_asia', 'Time (UTC)', 'No entry between 00:00 and 07:00 UTC'),
    ('skip_monday', 'Time (UTC)', 'No entry on Monday'),
    ('skip_friday', 'Time (UTC)', 'No entry on Friday'),
    ('bar_range_ge1atr', 'Bar range', 'Signal bar range (high-low) at least 1.0 x ATR(14)'),
    ('bar_range_ge1_5atr', 'Bar range', 'Signal bar range (high-low) at least 1.5 x ATR(14)'),
]
FILTER_IDS = [f[0] for f in FILTERS]


# --------------------------------------------------------------------------
# Data loading and resampling
# --------------------------------------------------------------------------

def load_csv(path):
    """Load a Dukascopy CSV with header timestamp,open,high,low,close."""
    with open(path, 'rb') as fh:
        fh.readline()
        raw = fh.read().decode()
    arr = np.fromstring(raw.replace('\n', ','), sep=',').reshape(-1, 5)
    return dict(
        ts=np.ascontiguousarray(arr[:, 0].astype(np.int64)),
        open=np.ascontiguousarray(arr[:, 1]),
        high=np.ascontiguousarray(arr[:, 2]),
        low=np.ascontiguousarray(arr[:, 3]),
        close=np.ascontiguousarray(arr[:, 4]),
    )


def resample(bars, minutes):
    """Aggregate bars into floor(timestamp / step) buckets, preserving gaps."""
    step = minutes * 60_000
    ts = bars['ts']
    keys = ts // step
    cut = np.flatnonzero(np.diff(keys)) + 1
    starts = np.r_[0, cut]
    ends = np.r_[cut, len(ts)] - 1
    return dict(
        ts=np.ascontiguousarray((keys[starts] * step).astype(np.int64)),
        open=np.ascontiguousarray(bars['open'][starts]),
        high=np.ascontiguousarray(np.maximum.reduceat(bars['high'], starts)),
        low=np.ascontiguousarray(np.minimum.reduceat(bars['low'], starts)),
        close=np.ascontiguousarray(bars['close'][ends]),
    )


def load_1m(spec):
    path = f"data/raw1m/{spec['file']}-m1-bid-2021-01-01-2025-12-31.csv"
    return load_csv(path)


# --------------------------------------------------------------------------
# Numba indicators and strategy kernels
# --------------------------------------------------------------------------

@njit(cache=True)
def wilder_atr(h, l, c, period):
    n = len(c)
    out = np.full(n, np.nan)
    if n <= period + 1:
        return out
    tr = np.empty(n)
    tr[0] = h[0] - l[0]
    for i in range(1, n):
        a = h[i] - l[i]
        b = abs(h[i] - c[i - 1])
        d = abs(l[i] - c[i - 1])
        v = a
        if b > v:
            v = b
        if d > v:
            v = d
        tr[i] = v
    s = 0.0
    for i in range(1, period + 1):
        s += tr[i]
    atr = s / period
    out[period] = atr
    for i in range(period + 1, n):
        atr = (atr * (period - 1) + tr[i]) / period
        out[i] = atr
    return out


@njit(cache=True)
def wilder_rsi(c, period):
    n = len(c)
    out = np.full(n, np.nan)
    if n <= period + 1:
        return out
    gain = 0.0
    loss = 0.0
    for i in range(1, period + 1):
        d = c[i] - c[i - 1]
        if d > 0:
            gain += d
        else:
            loss -= d
    ag = gain / period
    al = loss / period
    out[period] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    for i in range(period + 1, n):
        d = c[i] - c[i - 1]
        if d > 0:
            ag = (ag * (period - 1) + d) / period
            al = (al * (period - 1)) / period
        else:
            ag = (ag * (period - 1)) / period
            al = (al * (period - 1) - d) / period
        out[i] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    return out


@njit(cache=True)
def wilder_adx(h, l, c, period):
    """Same Wilder ADX as src/indicators.mjs (0 before warm-up completes)."""
    n = len(c)
    adx = np.zeros(n)
    if n <= period * 2 + 1:
        return adx
    tr = np.empty(n)
    plus_dm = np.zeros(n)
    minus_dm = np.zeros(n)
    tr[0] = h[0] - l[0]
    for i in range(1, n):
        up = h[i] - h[i - 1]
        down = l[i - 1] - l[i]
        if up > down and up > 0:
            plus_dm[i] = up
        if down > up and down > 0:
            minus_dm[i] = down
        a = h[i] - l[i]
        b = abs(h[i] - c[i - 1])
        d = abs(l[i] - c[i - 1])
        v = a
        if b > v:
            v = b
        if d > v:
            v = d
        tr[i] = v
    s_tr = 0.0
    s_plus = 0.0
    s_minus = 0.0
    for i in range(1, period + 1):
        s_tr += tr[i]
        s_plus += plus_dm[i]
        s_minus += minus_dm[i]
    dx = np.zeros(n)
    dx_start = period
    pdi = 100.0 * s_plus / s_tr if s_tr > 0 else 0.0
    mdi = 100.0 * s_minus / s_tr if s_tr > 0 else 0.0
    sm = pdi + mdi
    dx[dx_start] = 100.0 * abs(pdi - mdi) / sm if sm > 0 else 0.0
    for i in range(period + 1, n):
        s_tr = s_tr - s_tr / period + tr[i]
        s_plus = s_plus - s_plus / period + plus_dm[i]
        s_minus = s_minus - s_minus / period + minus_dm[i]
        pdi = 100.0 * s_plus / s_tr if s_tr > 0 else 0.0
        mdi = 100.0 * s_minus / s_tr if s_tr > 0 else 0.0
        sm = pdi + mdi
        dx[i] = 100.0 * abs(pdi - mdi) / sm if sm > 0 else 0.0
    total = 0.0
    cnt = 0
    for i in range(dx_start, min(n, dx_start + period)):
        total += dx[i]
        cnt += 1
    prev = total / cnt if cnt > 0 else 0.0
    adx[min(n - 1, dx_start + period - 1)] = prev
    for i in range(dx_start + period, n):
        prev = (prev * (period - 1) + dx[i]) / period
        adx[i] = prev
    return adx


@njit(cache=True)
def rolling_percentile(values, window):
    """Percentile rank of values[i] inside the trailing inclusive window."""
    n = len(values)
    out = np.full(n, np.nan)
    if n == 0:
        return out
    order = np.argsort(values)
    ranks = np.empty(n, dtype=np.int64)
    rank = -1
    last = np.nan
    for k in range(n):
        v = values[order[k]]
        if k == 0 or v != last:
            rank += 1
            last = v
        ranks[order[k]] = rank
    m = rank + 1
    bit = np.zeros(m + 1, dtype=np.int64)
    for i in range(n):
        r = ranks[i]
        idx = r + 1
        while idx <= m:
            bit[idx] += 1
            idx += idx & -idx
        if i - window - 1 >= 0:
            idx = ranks[i - window - 1] + 1
            while idx <= m:
                bit[idx] -= 1
                idx += idx & -idx
        s = 0
        idx = r + 1
        while idx > 0:
            s += bit[idx]
            idx -= idx & -idx
        cnt = i + 1
        if cnt > window + 1:
            cnt = window + 1
        if i >= window:
            out[i] = s / cnt
    return out


@njit(cache=True)
def ema_nb(values, length):
    n = len(values)
    out = np.empty(n)
    if n == 0:
        return out
    k = 2.0 / (length + 1.0)
    out[0] = values[0]
    for i in range(1, n):
        out[i] = values[i] * k + out[i - 1] * (1.0 - k)
    return out


def ema_np(values, length):
    return ema_nb(np.ascontiguousarray(values, dtype=np.float64), int(length))


@njit(cache=True)
def trailing_signals(close, atr, mult, stop_out, sig_out):
    """Pine v4 ATR trailing stop: ratchet, side flip and cross signals.

    xATRTrailingStop starts at nz(na) = 0. Arithmetic matches the original:
        if close > stop[1] and close[1] > stop[1]: stop = max(stop[1], close - nLoss)
        elif close < stop[1] and close[1] < stop[1]: stop = min(stop[1], close + nLoss)
        else: stop = close - nLoss if close > stop[1] else close + nLoss
    Long = crossover(close, stop); Short = crossunder(close, stop).
    """
    n = len(close)
    prev_stop = 0.0
    started = False
    for i in range(n):
        a = atr[i]
        if not (a == a):
            stop_out[i] = np.nan
            sig_out[i] = 0
            continue
        c = close[i]
        nl = mult * a
        if not started:
            stop = c - nl          # c > 0 == nz(stop[1]); first bar has no cross
            started = True
            sig = 0
        else:
            pc = close[i - 1]
            if c > prev_stop and pc > prev_stop:
                stop = prev_stop
                v = c - nl
                if v > stop:
                    stop = v
            elif c < prev_stop and pc < prev_stop:
                stop = prev_stop
                v = c + nl
                if v < stop:
                    stop = v
            else:
                if c > prev_stop:
                    stop = c - nl
                else:
                    stop = c + nl
            sig = 0
            if c > stop and pc <= prev_stop:
                sig = 1
            elif c < stop and pc >= prev_stop:
                sig = -1
        stop_out[i] = stop
        sig_out[i] = sig
        prev_stop = stop


@njit(cache=True)
def simulate(o, h, l, c, ts, sig, stopline, mask, mode, k_r, use_be,
             spread, comm_rt, lot_size, leverage, tf_ms, split_ms,
             month_of_bar, day_of_bar, monthly_eq,
             tr_entry, tr_exit, tr_dir, tr_r):
    """Run one backtest. Entry at signal bar close; costs as in the fib runs.

    mode 0 = trailing exit (exit on opposite cross, same close).
    mode 1 = fixed target at k_r x R, hard stop at the trailing-stop value at
             entry, optional stop to break-even (entry price) after +1R.
    """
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
                    if mode == 0:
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
        if mark > peak:
            peak = mark
        if peak > 0.0:
            dd = (peak - mark) / peak
            if dd > max_dd:
                max_dd = dd
        prev_mark = mark

    # Force-close at the last bar.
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


# --------------------------------------------------------------------------
# Symbol / timeframe context: bars, features, signals
# --------------------------------------------------------------------------

def month_codes(ts, tf_ms):
    """Calendar month index 0..59 for each bar close time (UTC)."""
    t = (ts + tf_ms) // 1000
    days = (t // 86400).astype(np.int64)
    # civil date from days since epoch (Howard Hinnant algorithm)
    z = days + 719468
    era = (z // 146097)
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    y = yoe + era * 400
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    m = mp + 3 - 12 * (mp // 10)
    year = y + (mp >= 10)
    return ((year - 2021) * 12 + (m - 1)).astype(np.int64)


def day_index(ts, tf_ms):
    return ((ts + tf_ms) // 1000 // 86400).astype(np.int64)


def htf_ema_aligned(base_ts, base_tf_ms, bars1m, htf_minutes, length):
    """EMA on the next timeframe up, mapped to each base bar using only HTF
    bars that are already closed when the base bar closes."""
    htf = resample(bars1m, htf_minutes)
    htf_ema = ema_np(htf['close'], length)
    # Base bar close time is base_ts + base_tf_ms. HTF bar starting at h closes
    # at h + step; it is complete when h + step <= close time.
    step = htf_minutes * 60_000
    T = base_ts + base_tf_ms
    p = np.searchsorted(htf['ts'], T - step, side='right') - 1
    out = np.full(len(base_ts), np.nan)
    ok = p >= 0
    out[ok] = htf_ema[p[ok]]
    return out


def utc_minute_of_day(ts, tf_ms):
    ms = (ts + tf_ms) % DAY_MS
    return (ms // 60000).astype(np.int64)


def utc_dow(ts, tf_ms):
    days = (ts + tf_ms) // DAY_MS
    # 1970-01-01 was a Thursday (4)
    return ((days + 4) % 7).astype(np.int64)


def make_context(bars1m, tf_name):
    """Build base bars, features for filters and monthly/day arrays for one TF."""
    tf_minutes = TF_MIN[tf_name]
    tf_ms = tf_minutes * 60_000
    bars = resample(bars1m, tf_minutes)
    ts = bars['ts']
    n = len(ts)
    rsi = wilder_rsi(bars['close'], 14)
    adx = wilder_adx(bars['high'], bars['low'], bars['close'], 14)
    atr14 = wilder_atr(bars['high'], bars['low'], bars['close'], 14)
    window = int(30 * 24 * 60 / tf_minutes)
    atr_pct = rolling_percentile(np.ascontiguousarray(atr14[200:]), window)
    atr_pct_full = np.full(n, np.nan)
    atr_pct_full[200:] = atr_pct
    htf_minutes = NEXT_TF_MIN[tf_name]
    ema50 = htf_ema_aligned(ts, tf_ms, bars1m, htf_minutes, 50)
    ema200 = htf_ema_aligned(ts, tf_ms, bars1m, htf_minutes, 200)
    prev_atr = np.empty(n)
    prev_atr[0] = atr14[0]
    prev_atr[1:] = atr14[:-1]
    with np.errstate(divide='ignore', invalid='ignore'):
        range_ratio = (bars['high'] - bars['low']) / prev_atr
    feats = dict(
        rsi=rsi, adx=adx, atr_pct=atr_pct_full, ema50=ema50, ema200=ema200,
        mod=utc_minute_of_day(ts, tf_ms), dow=utc_dow(ts, tf_ms),
        range_ratio=range_ratio,
    )
    return dict(
        tf_name=tf_name, tf_ms=tf_ms, bars=bars, feats=feats, atr14=atr14,
        month=month_codes(ts, tf_ms), day=day_index(ts, tf_ms),
    )


def filter_mask(fids, ctx, sig, atr_period):
    """Boolean mask per bar: True when all filters in fids pass at that bar."""
    if not fids:
        return np.ones(len(sig), dtype=np.uint8)
    f = ctx['feats']
    bars = ctx['bars']
    close = bars['close']
    long_ = sig == 1
    short_ = sig == -1
    ok = np.ones(len(sig), dtype=bool)
    for fid in fids:
        if fid == 'htf_ema200':
            e = f['ema200']
            c = np.where(long_, close > e, np.where(short_, close < e, True))
            ok &= c
        elif fid == 'htf_ema50':
            e = f['ema50']
            c = np.where(long_, close > e, np.where(short_, close < e, True))
            ok &= c
        elif fid == 'rsi_side':
            r = f['rsi']
            c = np.where(long_, r > 50, np.where(short_, r < 50, True))
            ok &= c
        elif fid == 'adx_ge20':
            ok &= f['adx'] >= 20
        elif fid == 'adx_ge25':
            ok &= f['adx'] >= 25
        elif fid == 'atr_band_25_90':
            p = f['atr_pct']
            ok &= (p >= 0.25) & (p <= 0.90)
        elif fid == 'london_only':
            m = f['mod']
            ok &= (m >= 420) & (m < 960)
        elif fid == 'ny_open_only':
            m = f['mod']
            ok &= (m >= 810) & (m < 1020)
        elif fid == 'skip_asia':
            ok &= f['mod'] >= 420
        elif fid == 'skip_monday':
            ok &= f['dow'] != 1
        elif fid == 'skip_friday':
            ok &= f['dow'] != 5
        elif fid == 'bar_range_ge1atr':
            ok &= f['range_ratio'] >= 1.0
        elif fid == 'bar_range_ge1_5atr':
            ok &= f['range_ratio'] >= 1.5
        else:
            raise ValueError(f'unknown filter {fid}')
    return ok.astype(np.uint8)


class Runner:
    """Reusable buffers and per-symbol setting for one context."""

    def __init__(self, ctx, spec):
        self.ctx = ctx
        self.spec = spec
        n = len(ctx['bars']['ts'])
        self.n = n
        self.stopline = np.empty(n)
        self.sig = np.empty(n, dtype=np.int8)
        self.monthly_eq = np.full(60, -1.0)
        max_tr = n // 2 + 64
        self.tr_entry = np.empty(max_tr, dtype=np.int64)
        self.tr_exit = np.empty(max_tr, dtype=np.int64)
        self.tr_dir = np.empty(max_tr, dtype=np.int8)
        self.tr_r = np.empty(max_tr, dtype=np.float64)
        self._atr_cache = {}

    def atr(self, period):
        if period not in self._atr_cache:
            b = self.ctx['bars']
            self._atr_cache[period] = wilder_atr(b['high'], b['low'], b['close'], period)
        return self._atr_cache[period]

    def signals(self, period, mult):
        atr = self.atr(period)
        stop = np.empty(self.n)
        sig = np.empty(self.n, dtype=np.int8)
        trailing_signals(self.ctx['bars']['close'], atr, float(mult), stop, sig)
        return stop, sig

    def run(self, period, mult, exit_id, mask=None, want_trades=False):
        stop, sig = self.signals(period, mult)
        if mask is None:
            mask = self._all_mask()
        _, mode, _, k_r, use_be = EXIT_BY_ID[exit_id]
        self.monthly_eq.fill(-1.0)
        spec = self.spec
        res = simulate(
            self.ctx['bars']['open'], self.ctx['bars']['high'], self.ctx['bars']['low'],
            self.ctx['bars']['close'], self.ctx['bars']['ts'], sig, stop, mask,
            mode, k_r, use_be, spec['spread'], spec['commission_rt'], spec['lot_size'],
            spec['leverage'], float(self.ctx['tf_ms']), float(SPLIT_MS),
            self.ctx['month'], self.ctx['day'], self.monthly_eq,
            self.tr_entry, self.tr_exit, self.tr_dir, self.tr_r,
        )
        (net_pct, is_pct, oos_pct, n_trades, is_tr, oos_tr, win_rate, pf,
         max_dd, final_eq, sum_r, is_r, oos_r) = res
        # month stats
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
        return out

    def _all_mask(self):
        if not hasattr(self, '_mask_ones'):
            self._mask_ones = np.ones(self.n, dtype=np.uint8)
        return self._mask_ones


def month_stats_from_equity(eqs):
    return None
