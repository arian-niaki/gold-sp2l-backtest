"""Feature library + mean daily Rank IC screen (method adapted from
quantitative-signal-discovery-agent; not the repo code, no LLM, no yfinance).

For each of the 11 symbols the full 1-minute bid history (2021-01..2025-12) is
turned into 26 candidate features that only use information up to the close of
bar t. Forward returns are measured at 1, 5, 15 and 30 bars and holding to the
end of the UTC day. The IC screen uses IS data only (2021-01-01..2024-06-30).

IC method: for each IS day, Spearman Rank IC between the feature and the
forward return on the 1-minute bars of that day. The daily ICs are then
averaged across days and a two-sided t-test across days gives the p-value.
Using days as the independent unit avoids the inflated t-stat of pooled
overlapping 1-minute bars.
"""
import datetime as dt
import json
import os

import numpy as np
from numba import njit
from scipy.stats import rankdata, t as tdist

from . import common, data_io

HORIZONS = [('1m', 1), ('5m', 5), ('15m', 15), ('30m', 30), ('hold_to_close', 0)]
FEATURE_NAMES = [
    'ibs', 'vwap_z', 'atr_z_240', 'rsi14', 'adx14', 'tick_z',
    'tod_sin', 'tod_cos', 'dow', 'gap_prev_close', 'dist_pdh', 'dist_pdl',
    'dist_pwh', 'dist_pwl', 'ema_slope', 'range_pos_60', 'spike_flag',
    'gap_flag', 'mom_1', 'mom_5', 'mom_15', 'mom_30', 'mom_60',
    'body_frac', 'upper_wick_frac', 'lower_wick_frac',
]


@njit(cache=True)
def roll_min(a, w):
    n = len(a)
    out = np.full(n, np.nan)
    for i in range(w - 1, n):
        m = a[i]
        for j in range(i - w + 1, i + 1):
            if a[j] < m:
                m = a[j]
        out[i] = m
    return out


@njit(cache=True)
def roll_max(a, w):
    n = len(a)
    out = np.full(n, np.nan)
    for i in range(w - 1, n):
        m = a[i]
        for j in range(i - w + 1, i + 1):
            if a[j] > m:
                m = a[j]
        out[i] = m
    return out


@njit(cache=True)
def roll_sum(a, w):
    n = len(a)
    out = np.full(n, np.nan)
    s = 0.0
    cnt = 0
    for i in range(n):
        s += a[i]
        cnt += 1
        if cnt > w:
            s -= a[i - w]
            cnt = w
        if cnt == w:
            out[i] = s
    return out


def _roll_mean(a, w):
    return roll_sum(a.astype(np.float64), w) / w


def _ema(a, span):
    alpha = 2.0 / (span + 1.0)
    out = np.empty_like(a, dtype=np.float64)
    out[0] = a[0]
    for i in range(1, len(a)):
        out[i] = alpha * a[i] + (1 - alpha) * out[i - 1]
    return out


def _ema_fast(a, span):
    # recursive EMA via scipy.signal.lfilter
    from scipy.signal import lfilter
    alpha = 2.0 / (span + 1.0)
    out = lfilter([alpha], [1.0, -(1.0 - alpha)], a.astype(np.float64), zi=[(1 - alpha) * a[0]])[0]
    return out


def _days(ts):
    d = (ts // 86400000).astype(np.int64)          # days since epoch (UTC)
    return d


def _date_str(daynum):
    return (dt.date(1970, 1, 1) + dt.timedelta(days=int(daynum))).isoformat()


@njit(cache=True)
def _group_mean(vals, day_id):
    """Cumulative mean of vals inside each day (inclusive of current bar)."""
    n = len(vals)
    out = np.empty(n)
    s = 0.0
    cnt = 0
    for i in range(n):
        if i > 0 and day_id[i] != day_id[i - 1]:
            s = 0.0
            cnt = 0
        s += vals[i]
        cnt += 1
        out[i] = s / cnt
    return out


def compute_features(symbol):
    """Return dict: feats (n x K float32), close (n), ts (n), daynum (n),
    fwd (n x H float32), is_mask (n bool), K names."""
    b = data_io.load_symbol(symbol)
    ts = b['ts'].astype(np.int64)
    o = b['open'].astype(np.float64)
    h = b['high'].astype(np.float64)
    l = b['low'].astype(np.float64)
    c = b['close'].astype(np.float64)
    n = len(ts)
    daynum = _days(ts)
    is_mask = ts < data_io.IS_END_MS

    # 1m TR and ATR14
    cp = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - cp), np.abs(l - cp)))
    atr = _roll_mean(tr, 14)
    atr = np.where(np.isfinite(atr) & (atr > 0), atr, np.nan)
    rng = h - l
    eps = 1e-12

    # daily aggregates (UTC day)
    uq, first = np.unique(daynum, return_index=True)
    last = np.r_[first[1:] - 1, n - 1]
    nd = len(uq)
    d_close = c[last]
    d_high = np.array([h[first[i]:last[i] + 1].max() for i in range(nd)])
    d_low = np.array([l[first[i]:last[i] + 1].min() for i in range(nd)])
    d_open = o[first]
    d_tr = np.maximum(d_high - d_low,
                      np.maximum(np.abs(d_high - np.r_[d_close[0], d_close[:-1]]),
                                 np.abs(d_low - np.r_[d_close[0], d_close[:-1]])))
    d_atr = _roll_mean(d_tr, 14)
    d_atr = np.where(np.isfinite(d_atr) & (d_atr > 0), d_atr, np.nan)
    # previous day values mapped to each bar
    p_close = np.r_[np.nan, d_close[:-1]]
    p_high = np.r_[np.nan, d_high[:-1]]
    p_low = np.r_[np.nan, d_low[:-1]]
    p_atr = np.r_[np.nan, d_atr[:-1]]
    didx = np.searchsorted(uq, daynum)
    pd_close = p_close[didx]
    pd_high = p_high[didx]
    pd_low = p_low[didx]
    pd_atr = p_atr[didx]
    # previous week (ISO week) high / low
    wk = np.array([dt.date(1970, 1, 1).toordinal() + int(x) for x in uq])
    isowk = (wk - 1) // 7
    uw, wfirst = np.unique(isowk, return_index=True)
    wlast = np.r_[wfirst[1:] - 1, nd - 1]
    w_high = np.array([d_high[wfirst[i]:wlast[i] + 1].max() for i in range(len(uw))])
    w_low = np.array([d_low[wfirst[i]:wlast[i] + 1].min() for i in range(len(uw))])
    widx = np.searchsorted(uw, isowk)
    pw_high = w_high[np.maximum(widx - 1, 0)]
    pw_low = w_low[np.maximum(widx - 1, 0)]
    pw_high = np.where(widx > 0, pw_high, np.nan)
    pw_low = np.where(widx > 0, pw_low, np.nan)
    p_wh = pw_high[didx]
    p_wl = pw_low[didx]

    feats = {}
    # IBS of the current 1m bar
    feats['ibs'] = np.where(rng > 0, (c - l) / np.maximum(rng, eps), 0.5)
    # VWAP z: distance from UTC-day cumulative typical price in ATR units
    typ = (h + l + c) / 3.0
    vwap = _group_mean(typ, daynum)
    feats['vwap_z'] = (c - vwap) / atr
    # ATR z over trailing 240 bars (percentile-like)
    atr_m = _roll_mean(np.nan_to_num(atr), 240)
    atr_var = _roll_mean(np.nan_to_num(atr) ** 2, 240) - atr_m ** 2
    atr_sd = np.sqrt(np.maximum(atr_var, 0))
    feats['atr_z_240'] = (atr - atr_m) / np.maximum(atr_sd, eps)
    # RSI14 (rolling mean gains/losses on 1m closes)
    delta = np.diff(c, prepend=c[0])
    up = np.maximum(delta, 0.0)
    dn = np.maximum(-delta, 0.0)
    mu = _roll_mean(up, 14)
    md = _roll_mean(dn, 14)
    feats['rsi14'] = 100.0 - 100.0 / (1.0 + mu / np.maximum(md, eps))
    # ADX14 on 1m
    hp = np.r_[h[0], h[:-1]]
    lp = np.r_[l[0], l[:-1]]
    pdm = np.where((h - hp > lp - l) & (h - hp > 0), h - hp, 0.0)
    ndm = np.where((lp - l > h - hp) & (lp - l > 0), lp - l, 0.0)
    atr_s = _roll_mean(tr, 14)
    pdi = 100.0 * _roll_mean(pdm, 14) / np.maximum(atr_s, eps)
    ndi = 100.0 * _roll_mean(ndm, 14) / np.maximum(atr_s, eps)
    dx = np.nan_to_num(100.0 * np.abs(pdi - ndi) / np.maximum(pdi + ndi, eps))
    adx = _roll_mean(dx, 14)
    adx[:28] = np.nan
    feats['adx14'] = adx
    # tick-volume proxy: active minutes in trailing 15 bars (data has no volume column)
    active = (rng > 0).astype(np.float64)
    act15 = roll_sum(active, 15)
    act15 = np.where(np.isfinite(act15), act15, 15.0)
    act_m = _roll_mean(act15, 1440)
    act_var = _roll_mean(act15 ** 2, 1440) - act_m ** 2
    feats['tick_z'] = (act15 - act_m) / np.maximum(np.sqrt(np.maximum(act_var, 0)), eps)
    # time of day (UTC minutes) and weekday
    mod = (ts // 60000) % 1440
    feats['tod_sin'] = np.sin(2 * np.pi * mod / 1440.0)
    feats['tod_cos'] = np.cos(2 * np.pi * mod / 1440.0)
    feats['dow'] = ((daynum + 4) % 7).astype(np.float64)      # 1970-01-01 = Thursday
    # gap from previous close (in bps) and gap flag
    gap = (o / pd_close - 1.0) * 1e4
    feats['gap_prev_close'] = gap
    feats['gap_flag'] = (np.abs(o - pd_close) > 0.5 * pd_atr).astype(np.float64)
    # distance to previous day / previous week high / low in previous-day ATR units
    denom = np.maximum(pd_atr, eps)
    feats['dist_pdh'] = (c - pd_high) / denom
    feats['dist_pdl'] = (c - pd_low) / denom
    feats['dist_pwh'] = (c - p_wh) / denom
    feats['dist_pwl'] = (c - p_wl) / denom
    # EMA20 slope over 10 bars, in ATR units
    ema20 = _ema_fast(c, 20)
    slope = np.r_[np.full(10, np.nan), ema20[10:] - ema20[:-10]]
    feats['ema_slope'] = slope / atr
    # range position in trailing 60 bars
    mn = roll_min(c, 60)
    mx = roll_max(c, 60)
    feats['range_pos_60'] = (c - mn) / np.maximum(mx - mn, eps)
    # spike flag: |1-bar return| above 3 std of trailing 240
    r1 = np.r_[0.0, np.diff(c) / np.maximum(c[:-1], eps)]
    r1m = _roll_mean(r1, 240)
    r1v = _roll_mean(r1 ** 2, 240) - r1m ** 2
    feats['spike_flag'] = (np.abs(r1 - r1m) > 3.0 * np.sqrt(np.maximum(r1v, 0))).astype(np.float64)
    # momentum over k bars in ATR units
    for k in (1, 5, 15, 30, 60):
        back = np.r_[np.full(k, np.nan), c[:-k]]
        feats[f'mom_{k}'] = (c / back - 1.0) / (atr / np.maximum(c, eps) + eps)
    # candle body / wick fractions of the bar
    feats['body_frac'] = (c - o) / np.maximum(rng, eps)
    feats['upper_wick_frac'] = (h - np.maximum(o, c)) / np.maximum(rng, eps)
    feats['lower_wick_frac'] = (np.minimum(o, c) - l) / np.maximum(rng, eps)

    F = np.column_stack([feats[k] for k in FEATURE_NAMES]).astype(np.float32)

    # forward returns
    H = []
    for name, hz in HORIZONS:
        if hz == 0:
            dclose_bar = d_close[didx]
            H.append((dclose_bar / c - 1.0))
        else:
            fw = np.full(n, np.nan)
            fw[:-hz] = c[hz:] / c[:-hz] - 1.0
            H.append(fw)
    Fwd = np.column_stack(H).astype(np.float32)
    return dict(feats=F, fwd=Fwd, close=c.astype(np.float32), ts=ts, daynum=daynum,
                is_mask=is_mask, names=FEATURE_NAMES, horizons=[h[0] for h in HORIZONS])


def _day_slices(daynum, mask):
    """Return list of (start, stop) index arrays for each day inside mask."""
    idx = np.flatnonzero(mask)
    if len(idx) == 0:
        return []
    dn = daynum[idx]
    cuts = np.r_[0, np.flatnonzero(np.diff(dn) != 0) + 1, len(idx)]
    return [(int(idx[cuts[i]]), int(idx[cuts[i + 1] - 1]) + 1) for i in range(len(cuts) - 1)]


def ic_screen_symbol(symbol, min_bars=60):
    """Mean daily Rank IC, t-stat and p-value for every feature x horizon on IS.

    Fixed horizons (1, 5, 15, 30 bars): per-day Spearman Rank IC on the 1m bars
    of that day, averaged across days; t-test across days.

    hold_to_close: one observation per day, taken at about one third of the
    day (bar index floor((n-1)/3)); the forward return is the return from that
    bar to the UTC-day close. Spearman Rank IC across IS days; t-test with
    n_days - 2 degrees of freedom. (A per-bar rank IC for the remaining-return
    horizon is mechanical for price-level features, so it is not used.)"""
    d = compute_features(symbol)
    F, X = d['feats'], d['fwd']
    K, Hn = F.shape[1], X.shape[1]
    slices = _day_slices(d['daynum'], d['is_mask'])
    slices = [(a, b) for a, b in slices if b - a >= min_bars]
    # ---- fixed horizons
    fixed = [j for j, nm in enumerate(d['horizons']) if nm != 'hold_to_close']
    hold_j = d['horizons'].index('hold_to_close')
    daily = [[[] for _ in range(len(fixed))] for _ in range(K)]
    for a, b in slices:
        xf = F[a:b].astype(np.float64)
        yf = X[a:b][:, fixed].astype(np.float64)
        valid_f = np.isfinite(xf)
        for jf, j in enumerate(fixed):
            yv = np.isfinite(yf[:, jf])
            ry_all = np.full(b - a, np.nan)
            if yv.sum() >= min_bars:
                ry_all[yv] = rankdata(yf[yv, jf])
            for k in range(K):
                v = valid_f[:, k] & yv
                if v.sum() < min_bars:
                    continue
                rx = rankdata(xf[v, k])
                ry = ry_all[v]
                rx -= rx.mean()
                ry -= ry.mean()
                den = np.sqrt((rx * rx).sum() * (ry * ry).sum())
                if den > 0:
                    daily[k][jf].append(float((rx * ry).sum() / den))
    out = []
    for k in range(K):
        for jf, j in enumerate(fixed):
            vals = np.array(daily[k][jf], dtype=float)
            n = len(vals)
            if n < 30:
                out.append(dict(symbol=symbol, feature=FEATURE_NAMES[k],
                                horizon=d['horizons'][j], mean_ic=np.nan, t=np.nan,
                                p=np.nan, n_days=n, ic_pos_pct=np.nan, method='daily_rank_ic'))
                continue
            m = vals.mean()
            sd = vals.std(ddof=1)
            tval = m / (sd / np.sqrt(n)) if sd > 0 else 0.0
            p = float(2 * tdist.sf(abs(tval), df=n - 1))
            out.append(dict(symbol=symbol, feature=FEATURE_NAMES[k],
                            horizon=d['horizons'][j], mean_ic=float(m), t=float(tval),
                            p=p, n_days=int(n), ic_pos_pct=float((vals > 0).mean() * 100.0),
                            method='daily_rank_ic'))
    # ---- hold to close: one observation per day
    hx, hy = [], []
    for a, b in slices:
        i = a + (b - a - 1) // 3
        row = F[i].astype(np.float64)
        y = float(X[i, hold_j])
        if np.isfinite(y) and np.isfinite(row).sum() >= 20:
            hx.append(row)
            hy.append(y)
    if len(hx) >= 30:
        hx = np.array(hx)
        hy = np.array(hy)
        for k in range(K):
            v = np.isfinite(hx[:, k])
            n = int(v.sum())
            if n < 30:
                out.append(dict(symbol=symbol, feature=FEATURE_NAMES[k], horizon='hold_to_close',
                                mean_ic=np.nan, t=np.nan, p=np.nan, n_days=n,
                                ic_pos_pct=np.nan, method='across_day_ic'))
                continue
            rx = rankdata(hx[v, k])
            ry = rankdata(hy[v])
            rx -= rx.mean()
            ry -= ry.mean()
            ic = float((rx * ry).sum() / np.sqrt((rx * rx).sum() * (ry * ry).sum()))
            tv = ic * np.sqrt((n - 2) / max(1e-12, 1 - ic * ic))
            p = float(2 * tdist.sf(abs(tv), df=n - 2))
            out.append(dict(symbol=symbol, feature=FEATURE_NAMES[k], horizon='hold_to_close',
                            mean_ic=ic, t=float(tv), p=p, n_days=n, ic_pos_pct=np.nan,
                            method='across_day_ic'))
    return out


def bh_adjust(pvals):
    """Benjamini-Hochberg q-values (same order as pvals)."""
    p = np.asarray(pvals, dtype=float)
    n = len(p)
    order = np.argsort(p)
    q = np.empty(n)
    prev = 1.0
    for rank in range(n, 0, -1):
        i = order[rank - 1]
        val = min(prev, p[i] * n / rank)
        q[i] = val
        prev = val
    return q
