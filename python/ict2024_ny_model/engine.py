"""ICT 2024 New York Session Model: Buffy's precise version of the 4 posted
principles, coded on the 11 repo symbols with the repo's data, costs, split
and gates.

Source: Instagram post https://www.instagram.com/p/DhQUn2cDHSP/ ("ICT 2024
Trading Models...").  The post has 2 slides.  Slide 1 is the cover: "TWO
SESSIONS. TWO MODELS. 01 NEW YORK SESSION MODEL, 02 ASIA SESSION MODEL".
Slide 2 lists 4 New York principles with NO entry/exit numbers:

  1. Directional bias first: daily/weekly framework, premium/discount,
     most likely draw on liquidity, mark highs/lows and inefficiencies.
  2. Liquidity target: REH/REL, previous session highs/lows, daily
     highs/lows, NDOG/NWOG, external and internal pools.
  3. Wait for the New York killzone (dealing range time windows); let price
     develop first.
  4. Liquidity sweep: the sweep is not the entry, it creates the conditions
     for the entry.

Because the post gives no numbers, everything numeric below is Buffy's
precise version of those 4 principles (see the report for the full table).

Rules (base):
  * Clock: America/New_York, DST aware.  Killzone NY AM 08:30-11:00 ET
    (variants 07:00-10:00 ET and NY PM 13:30-16:00 ET).  Time exit 16:00 ET.
  * Bias on the last completed UTC daily candle: bullish if previous day
    close > previous day open AND the killzone-open price is below the 50%
    mark of the last 5 completed daily candles' range; bearish mirror.
    Variants: off (both sides), H1 50-EMA (last completed H1 bar close
    above/below EMA50).
  * Liquidity levels: Asian session high/low (00:00-08:00 ET same day),
    previous day high/low (last completed UTC daily candle), previous NY
    session high/low (most recent prior ET day's 08:30-16:00 ET window),
    relative equal highs/lows (last confirmed 15m swing and the most recent
    earlier 15m swing within 5 points/pips; tolerance table below).
  * Sweep: inside the killzone a closed signal-TF bar trades beyond a level
    and closes back inside it.  One setup order per session per symbol.
  * Confirmation: market structure shift (first close beyond the most recent
    opposing signal-TF swing), optional displacement (MSS bar body >= 1.5 x
    average body of the previous 14 signal bars).  Variant: sweep only,
    market entry at the next signal bar open.
  * Entry: limit at the far edge of the first FVG of the MSS leg (long: lower
    edge of the first bullish FVG; short mirror), or 50% of the MSS leg when
    no FVG.  Cancel if price takes the sweep extreme before fill (cancel
    wins a tie on the same 1m bar) or after 10 signal candles without fill
    (also cancelled at 16:00 ET).
  * Stop: sweep extreme -/+ 0.10 x ATR(14) of the signal TF (Wilder).
  * Targets: nearest opposing liquidity pool (any of the 4 high pools above
    entry for a long / 4 low pools below entry for a short), else 3R.
    Variants: fixed 2R, fixed 3R, half at 1R + stop to breakeven + runner to
    pool (else 3R), pool only (skip when no pool exists).
  * Signal TFs: 1m, 3m, 5m, 15m, closed bars only; fills/stops/targets/time
    exit simulated on 1m bars, stop wins ties inside a bar, gaps fill at the
    bar open.
  * Costs (repo convention): half spread per side, 4.20 USD/lot round trip
    on FX and metals (zero on indices/oil/crypto), swap 0.015% of notional
    per calendar night held; leverage cap 100x (10x crypto).
"""
from __future__ import annotations

import datetime as dt
import math
import sys
from bisect import bisect_left
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo

import numpy as np
from numba import njit

THIS = Path(__file__).resolve()
ROOT = THIS.parents[2]
if str(ROOT / "python") not in sys.path:
    sys.path.insert(0, str(ROOT / "python"))

import orb_11sym_engine as ORB                       # noqa: E402
from sweep_bos_fvg_fib import engine as BE            # noqa: E402
from six_indicator_strategies import run_study as SIX  # noqa: E402

SWAP = 0.00015
INITIAL_EQUITY = 10000.0
RISK_MAIN = 0.0005          # 0.05% per trade (reported beside 1%)
RISK_10 = 0.01
FAST_TRADE_SEC = 30
FAST_PROFIT_CAP = 0.20 * 0.08 * INITIAL_EQUITY      # 160 USD on 10,000
SPLIT_DATE = ORB.SPLIT_DATE
IS_DAYS = ORB.IS_DAYS
OOS_DAYS = ORB.OOS_DAYS
FULL_DAYS = ORB.FULL_DAYS
NY = ZoneInfo("America/New_York")

# Killzones: (name, start minute of ET day, end minute of ET day)
KZ = [("ny_am", 510, 660), ("ny_early", 420, 600), ("ny_pm", 810, 960)]
KZ_NAMES = [k[0] for k in KZ]
LEVELS = ["asian", "prev_day", "prev_ny", "reh_rel"]
CONFS = ["mss", "mss_disp", "sweep_only"]
TARGETS = ["pool_else_3r", "fixed_2r", "fixed_3r", "half_1r_runner_pool", "pool_only"]
BIASES = ["daily", "off", "ema50_h1"]
TFS = [1, 3, 5, 15]
EXIT_ET_MIN = 960          # 16:00 ET
ASIA_START, ASIA_END = 0, 480      # 00:00-08:00 ET
NYS_START, NYS_END = 510, 960      # 08:30-16:00 ET
FILL_CANDLES = 10
FVG_LOOKBACK = 6           # how many earlier 15m swings are checked for REH/REL

POINT = {  # one point / pip unit per symbol (for the 5-unit REH/REL tolerance)
    "NDXUSD": 1.0, "DJIUSD": 1.0, "SPXUSD": 1.0, "DAXEUR": 1.0,
    "EURUSD": 0.0001, "XAUUSD": 0.01, "XAGUSD": 0.001, "BRNUSD": 0.01,
    "ETHUSD": 0.01, "LTCUSD": 0.01, "DSHUSD": 0.0001,
}
SWING_LEN = 1              # signal-TF swing: high/low greater than 1 bar each side


def _epoch_day(s: str) -> int:
    return (dt.date.fromisoformat(str(s)) - dt.date(1970, 1, 1)).days


def _costs(symbol: str):
    return BE._costs(symbol, 1.0)


# ---------------------------------------------------------------------------
# Numba kernels
# ---------------------------------------------------------------------------

@njit(cache=True)
def _atr_wilder(h, l, c, n):
    out = np.full(n, np.nan, dtype=np.float64)
    if n < 15:
        return out
    tr = np.empty(n, dtype=np.float64)
    tr[0] = h[0] - l[0]
    for i in range(1, n):
        a = h[i] - l[i]
        b = abs(h[i] - c[i - 1])
        d = abs(l[i] - c[i - 1])
        m = a
        if b > m:
            m = b
        if d > m:
            m = d
        tr[i] = m
    s = 0.0
    for i in range(1, 15):
        s += tr[i]
    out[14] = s / 14.0
    for i in range(15, n):
        out[i] = (out[i - 1] * 13.0 + tr[i]) / 14.0
    return out


@njit(cache=True)
def detect_setups(o, h, l, c, ts, ny_min, et_id, day_bar_start, day_bar_end,
                  bias_dir, lev_lo, lev_hi, atr, avg_body, tf_min,
                  kz_start, kz_end, conf_mode, pool_hi, pool_lo):
    """One setup order per ET-day session.  Returns arrays of setup records."""
    n = len(c)
    nd = len(day_bar_start)
    cap = nd + 8
    s_day = np.zeros(cap, dtype=np.int64)
    s_dir = np.zeros(cap, dtype=np.int8)
    s_estart = np.zeros(cap, dtype=np.int64)
    s_limit = np.full(cap, np.nan, dtype=np.float64)
    s_ext = np.zeros(cap, dtype=np.float64)
    s_stop = np.zeros(cap, dtype=np.float64)
    s_atr = np.zeros(cap, dtype=np.float64)
    s_phi = np.full((cap, 4), np.nan, dtype=np.float64)
    s_plo = np.full((cap, 4), np.nan, dtype=np.float64)
    s_sweep_bar_ts = np.zeros(cap, dtype=np.int64)
    s_conf_bar_ts = np.zeros(cap, dtype=np.int64)
    ns = 0
    tf_ms = np.int64(tf_min) * np.int64(60000)

    for d in range(nd):
        b0 = day_bar_start[d]
        b1 = day_bar_end[d]
        if b1 - b0 < 3:
            continue
        bd = bias_dir[d]
        if bd == 0:
            continue
        done = False
        for i in range(b0, b1):
            if done:
                break
            nmi = ny_min[i]
            if nmi < kz_start or nmi + tf_min > kz_end:
                continue
            direction = 0
            L = lev_lo[d]
            H = lev_hi[d]
            if bd != -1:
                if np.isfinite(L) and l[i] < L and c[i] > L:
                    direction = 1
            if direction == 0 and bd != 1:
                if np.isfinite(H) and h[i] > H and c[i] < H:
                    direction = -1
            if direction == 0:
                continue
            ext = l[i] if direction == 1 else h[i]
            atr_s = atr[i]
            if not np.isfinite(atr_s) or atr_s <= 0.0:
                continue
            stop = ext - 0.10 * atr_s if direction == 1 else ext + 0.10 * atr_s
            if conf_mode == 2:
                # sweep only: market entry at the next signal bar open
                if i + 1 >= b1:
                    continue
                s_day[ns] = d
                s_dir[ns] = direction
                s_estart[ns] = ts[i] + tf_ms
                s_limit[ns] = np.nan
                s_ext[ns] = ext
                s_stop[ns] = stop
                s_atr[ns] = atr_s
                s_sweep_bar_ts[ns] = ts[i]
                s_conf_bar_ts[ns] = ts[i]
                for q in range(4):
                    s_phi[ns, q] = pool_hi[d, q]
                    s_plo[ns, q] = pool_lo[d, q]
                ns += 1
                done = True
                continue
            # most recent opposing confirmed swing (L=1, confirmed j+1<=i)
            sw = np.nan
            if direction == 1:
                for j in range(i - 1, b0, -1):
                    if j - 1 >= 0 and h[j] > h[j - 1] and h[j] > h[j + 1]:
                        sw = h[j]
                        break
            else:
                for j in range(i - 1, b0, -1):
                    if j - 1 >= 0 and l[j] < l[j - 1] and l[j] < l[j + 1]:
                        sw = l[j]
                        break
            if not np.isfinite(sw):
                continue
            # MSS: first close beyond the swing, inside the killzone
            k = -1
            for kk in range(i + 1, b1):
                if ny_min[kk] + tf_min > kz_end:
                    break
                beyond = (c[kk] > sw) if direction == 1 else (c[kk] < sw)
                if beyond:
                    if conf_mode == 0:
                        k = kk
                    else:
                        body = abs(c[kk] - o[kk])
                        ab = avg_body[kk]
                        if ab > 0.0 and body >= 1.5 * ab:
                            k = kk
                    break
            if k < 0:
                continue
            mss_close = c[k]
            if direction == 1 and mss_close <= ext:
                continue
            if direction == -1 and mss_close >= ext:
                continue
            # first FVG of the MSS leg (all three bars from sweep bar i on)
            lim = np.nan
            for m in range(i + 2, k + 1):
                if direction == 1:
                    if l[m] > h[m - 2]:
                        lim = h[m - 2]      # far (lower) edge of bullish FVG
                        break
                else:
                    if h[m] < l[m - 2]:
                        lim = l[m - 2]      # far (upper) edge of bearish FVG
                        break
            if not np.isfinite(lim):
                lim = 0.5 * (ext + mss_close)   # 50% of the MSS leg
            if direction == 1 and lim >= c[k]:
                continue
            if direction == -1 and lim <= c[k]:
                continue
            s_day[ns] = d
            s_dir[ns] = direction
            s_estart[ns] = ts[k] + tf_ms
            s_limit[ns] = lim
            s_ext[ns] = ext
            s_stop[ns] = stop
            s_atr[ns] = atr[k]
            s_sweep_bar_ts[ns] = ts[i]
            s_conf_bar_ts[ns] = ts[k]
            for q in range(4):
                s_phi[ns, q] = pool_hi[d, q]
                s_plo[ns, q] = pool_lo[d, q]
            ns += 1
            done = True
    return (s_day[:ns], s_dir[:ns], s_estart[:ns], s_limit[:ns], s_ext[:ns],
            s_stop[:ns], s_atr[:ns], s_phi[:ns], s_plo[:ns],
            s_sweep_bar_ts[:ns], s_conf_bar_ts[:ns])


@njit(cache=True)
def sim_setups(s_day, s_dir, s_estart, s_limit, s_ext, s_stop, s_phi, s_plo,
               o1, h1, l1, c1, ts1, ex_idx, tf_min, target_mode,
               spread, comm, lev, swap, fast_cap_unused):
    """Simulate pending limit orders and exits on 1m bars."""
    ns = len(s_day)
    n1 = len(c1)
    cap = max(8, ns)
    t_entry = np.zeros(cap, dtype=np.int64)
    t_exit = np.zeros(cap, dtype=np.int64)
    t_dir = np.zeros(cap, dtype=np.int8)
    t_r = np.zeros(cap, dtype=np.float64)
    t_epx = np.zeros(cap, dtype=np.float64)
    t_xpx = np.zeros(cap, dtype=np.float64)
    t_reason = np.zeros(cap, dtype=np.int8)
    nt = 0
    tf_ms = np.int64(tf_min) * np.int64(60000)
    exp_ms = np.int64(FILL_CANDLES) * tf_ms
    for s in range(ns):
        d = s_day[s]
        direction = s_dir[s]
        e0 = np.searchsorted(ts1, s_estart[s], side='left')
        xen = ex_idx[d]
        if xen >= n1:
            xen = n1 - 1
        if e0 >= xen:
            continue
        lim = s_limit[s]
        ext = s_ext[s]
        stop = s_stop[s]
        fill = np.nan
        j = -1
        market = not np.isfinite(lim)
        if market:
            fill = o1[e0]
            j = e0
        else:
            m_end = np.searchsorted(ts1, s_estart[s] + exp_ms, side='left')
            if m_end > xen:
                m_end = xen
            for m in range(e0, m_end):
                if direction == 1:
                    if l1[m] <= ext:
                        break                  # sweep extreme taken: cancel wins
                    if l1[m] <= lim:
                        fill = lim
                        if o1[m] < fill:
                            fill = o1[m]
                        j = m
                        break
                else:
                    if h1[m] >= ext:
                        break
                    if h1[m] >= lim:
                        fill = lim
                        if o1[m] > fill:
                            fill = o1[m]
                        j = m
                        break
        if j < 0 or not np.isfinite(fill):
            continue
        R = direction * (fill - stop)
        if R <= 0.0:
            continue
        pool = np.nan
        if direction == 1:
            for q in range(4):
                p = s_phi[s, q]
                if np.isfinite(p) and p > fill:
                    if not np.isfinite(pool) or p < pool:
                        pool = p
        else:
            for q in range(4):
                p = s_plo[s, q]
                if np.isfinite(p) and p < fill:
                    if not np.isfinite(pool) or p > pool:
                        pool = p
        tgt2 = np.nan
        if target_mode == 1:
            tgt = fill + direction * 2.0 * R
        elif target_mode == 2:
            tgt = fill + direction * 3.0 * R
        elif target_mode == 3:
            tgt = fill + direction * 1.0 * R
            tgt2 = pool if np.isfinite(pool) else fill + direction * 3.0 * R
        elif target_mode == 4:
            if not np.isfinite(pool):
                continue
            tgt = pool
        else:
            tgt = pool if np.isfinite(pool) else fill + direction * 3.0 * R
        half = target_mode == 3
        leg1_done = False
        cur_stop = stop
        x1 = np.nan
        x2 = np.nan
        xb = -1
        reason = 0
        for m in range(j + 1, xen):
            op = o1[m]
            hi = h1[m]
            lo = l1[m]
            if direction == 1:
                if not leg1_done:
                    if op <= cur_stop:
                        x1 = op; x2 = op; xb = m; reason = 1; break
                    if not half:
                        if op >= tgt:
                            x1 = op; xb = m; reason = 2; break
                        if lo <= cur_stop:
                            x1 = cur_stop; xb = m; reason = 1; break
                        if hi >= tgt:
                            x1 = tgt; xb = m; reason = 2; break
                    else:
                        if op >= tgt:
                            x1 = op; leg1_done = True; cur_stop = fill
                            if lo <= cur_stop:
                                x2 = cur_stop; xb = m; reason = 3; break
                            if hi >= tgt2:
                                x2 = tgt2; xb = m; reason = 2; break
                            continue
                        if lo <= cur_stop:
                            x1 = cur_stop; x2 = cur_stop; xb = m; reason = 1; break
                        if hi >= tgt:
                            x1 = tgt; leg1_done = True; cur_stop = fill
                            if hi >= tgt2:
                                x2 = tgt2; xb = m; reason = 2; break
                            if lo <= cur_stop:
                                x2 = cur_stop; xb = m; reason = 3; break
                            continue
                else:
                    if op <= cur_stop:
                        x2 = op; xb = m; reason = 3; break
                    if op >= tgt2:
                        x2 = op; xb = m; reason = 2; break
                    if lo <= cur_stop:
                        x2 = cur_stop; xb = m; reason = 3; break
                    if hi >= tgt2:
                        x2 = tgt2; xb = m; reason = 2; break
            else:
                if not leg1_done:
                    if op >= cur_stop:
                        x1 = op; x2 = op; xb = m; reason = 1; break
                    if not half:
                        if op <= tgt:
                            x1 = op; xb = m; reason = 2; break
                        if hi >= cur_stop:
                            x1 = cur_stop; xb = m; reason = 1; break
                        if lo <= tgt:
                            x1 = tgt; xb = m; reason = 2; break
                    else:
                        if op <= tgt:
                            x1 = op; leg1_done = True; cur_stop = fill
                            if hi >= cur_stop:
                                x2 = cur_stop; xb = m; reason = 3; break
                            if lo <= tgt2:
                                x2 = tgt2; xb = m; reason = 2; break
                            continue
                        if hi >= cur_stop:
                            x1 = cur_stop; x2 = cur_stop; xb = m; reason = 1; break
                        if lo <= tgt:
                            x1 = tgt; leg1_done = True; cur_stop = fill
                            if lo <= tgt2:
                                x2 = tgt2; xb = m; reason = 2; break
                            if hi >= cur_stop:
                                x2 = cur_stop; xb = m; reason = 3; break
                            continue
                else:
                    if op >= cur_stop:
                        x2 = op; xb = m; reason = 3; break
                    if op <= tgt2:
                        x2 = op; xb = m; reason = 2; break
                    if hi >= cur_stop:
                        x2 = cur_stop; xb = m; reason = 3; break
                    if lo <= tgt2:
                        x2 = tgt2; xb = m; reason = 2; break
        if xb < 0:
            if xen < n1:
                xp = o1[xen]
                xb = xen
            else:
                xp = c1[n1 - 1]
                xb = n1 - 1
            reason = 4
            if half and leg1_done:
                x2 = xp
            else:
                x1 = xp
                x2 = xp
        elif half and not leg1_done:
            x2 = x1
        if half:
            gross = 0.5 * direction * (x1 - fill) + 0.5 * direction * (x2 - fill)
        else:
            gross = direction * (x1 - fill)
        ent_ts = ts1[j]
        exit_ts = ts1[xb]
        nights = (exit_ts // 86400000) - (ent_ts // 86400000)
        if nights < 0:
            nights = 0
        cost = spread + comm + swap * nights * fill
        r = (gross - cost) / R
        units = 1.0 / R
        capu = lev * 10000.0 / fill
        if units > capu and capu > 0.0:
            r *= capu / units
        if r > 8.0:
            r = 8.0
        elif r < -8.0:
            r = -8.0
        t_entry[nt] = ent_ts
        t_exit[nt] = exit_ts
        t_dir[nt] = direction
        t_r[nt] = r
        t_epx[nt] = fill
        t_xpx[nt] = x1 if not half else 0.5 * (x1 + x2)
        t_reason[nt] = reason
        nt += 1
    return (t_entry[:nt], t_exit[:nt], t_dir[:nt], t_r[:nt], t_epx[:nt],
            t_xpx[:nt], t_reason[:nt])


@njit(cache=True)
def metrics(r, entry_ts, exit_ts, exit_day, exit_month, risk):
    """P&L booked on exit day; equity compounding at risk per trade."""
    n = len(r)
    eq = INITIAL_EQUITY
    peak = eq
    mdd = 0.0
    ntr = 0
    wins = 0
    losses = 0
    gp = 0.0
    gl = 0.0
    wd = 0.0
    breach = 0
    fast_pnl = 0.0
    cur_day = np.int64(-999999)
    day_start = eq
    cur_m = np.int64(-999999)
    m_start = eq
    worst_m = 0.0
    lose_m = 0
    has_m = False
    for i in range(n):
        d = exit_day[i]
        if d != cur_day:
            cur_day = d
            day_start = eq
        mm = exit_month[i]
        if mm != cur_m:
            if has_m:
                mv = (eq / m_start - 1.0) * 100.0
                if mv < worst_m:
                    worst_m = mv
                if mv < 0.0:
                    lose_m += 1
            cur_m = mm
            m_start = eq
            has_m = True
        rv = r[i]
        pnl = eq * risk * rv
        eq += pnl
        ntr += 1
        if pnl > 0.0:
            wins += 1
            gp += pnl
        elif pnl < 0.0:
            losses += 1
            gl -= pnl
        if exit_ts[i] - entry_ts[i] < FAST_TRADE_SEC * 1000 and pnl > 0.0:
            fast_pnl += pnl
        if eq <= 0.0:
            eq = 0.0
            mdd = 1.0
            if 100.0 > wd:
                wd = 100.0
            breach += 1
            break
        if eq > peak:
            peak = eq
        dd = (peak - eq) / peak if peak > 0.0 else 0.0
        if dd > mdd:
            mdd = dd
        if day_start > 0.0:
            dl = (day_start - eq) / day_start * 100.0
            if dl > wd:
                wd = dl
            if dl >= 5.0:
                breach += 1
    if has_m:
        mv = (eq / m_start - 1.0) * 100.0
        if mv < worst_m:
            worst_m = mv
        if mv < 0.0:
            lose_m += 1
    net_usd = eq - INITIAL_EQUITY
    if gl > 0.0:
        pf = gp / gl
    elif gp > 0.0:
        pf = 999.0
    else:
        pf = 0.0
    prop = (ntr > 0 and net_usd > 0.0 and mdd * 100.0 < 12.0 and wd < 5.0
            and breach == 0 and fast_pnl <= FAST_PROFIT_CAP + 1e-9)
    return (net_usd, net_usd / INITIAL_EQUITY * 100.0, ntr, wins, losses,
            (wins / ntr * 100.0 if ntr else 0.0), pf, mdd * 100.0, wd,
            breach, fast_pnl, worst_m, lose_m, 1 if prop else 0)


@njit(cache=True)
def mc_kernel(r, n_paths, seed):
    """Bootstrap: 1000 resamples with replacement, 1% risk compounding."""
    n = len(r)
    nets = np.empty(n_paths, dtype=np.float64)
    dds = np.empty(n_paths, dtype=np.float64)
    p12 = 0
    p8 = 0
    p10 = 0
    pdl = 0
    # xorshift64*
    x = np.uint64(seed) + np.uint64(88172645463325252)
    for k in range(n_paths):
        eq = INITIAL_EQUITY
        peak = eq
        mdd = 0.0
        db = 0
        for j in range(n):
            x ^= x >> np.uint64(12)
            x ^= x << np.uint64(25)
            x ^= x >> np.uint64(27)
            u = (x * np.uint64(2685821657736338717)) >> np.uint64(11)
            idx = u % np.uint64(n)
            rv = r[idx]
            eq += eq * 0.01 * rv
            if rv <= -5.0:
                db = 1
            if eq <= 0.0:
                eq = 0.0
                mdd = 1.0
                break
            if eq > peak:
                peak = eq
            dd = (peak - eq) / peak if peak > 0.0 else 0.0
            if dd > mdd:
                mdd = dd
        net = (eq / INITIAL_EQUITY - 1.0) * 100.0
        nets[k] = net
        dds[k] = mdd * 100.0
        if mdd >= 0.12:
            p12 += 1
        if net >= 8.0:
            p8 += 1
        if net >= 10.0:
            p10 += 1
        if db:
            pdl += 1
    return (nets, dds, p12, p8, p10, pdl)


# ---------------------------------------------------------------------------
# Data preparation
# ---------------------------------------------------------------------------

def _utc_days(is_crypto: bool) -> List[Dict[str, object]]:
    days = []
    cur = dt.date(2021, 1, 1)
    end = dt.date(2025, 12, 30)
    while cur <= end:
        if not is_crypto and cur.weekday() >= 5:
            cur += dt.timedelta(days=1)
            continue
        oms = int(dt.datetime(cur.year, cur.month, cur.day, tzinfo=dt.timezone.utc).timestamp() * 1000)
        days.append(dict(date=cur.isoformat(), open_ms=oms, close_ms=oms + 86400000,
                         start=0, end=0, weekday=cur.weekday()))
        cur += dt.timedelta(days=1)
    return days


def build_ctx(symbol: str, tfs: Sequence[int] = TFS) -> Dict[str, object]:
    spec = ORB.BY_SYMBOL[symbol]
    path = ORB.DATA_DIR / f"{spec['file']}-m1-bid-2021-01-01-2025-12-31.csv"
    raw = ORB.load_raw_1m(path)
    is_crypto = str(spec.get("tz", "")) == "UTC"
    ts1 = raw["ts"]
    days = _utc_days(is_crypto)
    keep = []
    for d in days:
        a = int(np.searchsorted(ts1, d["open_ms"], side="left"))
        b = int(np.searchsorted(ts1, d["close_ms"], side="left"))
        if b - a >= 30:
            d["start"] = a
            d["end"] = b
            keep.append(d)
    days = keep
    nd = len(days)
    d_open = np.array([float(raw["open"][d["start"]]) for d in days])
    d_close = np.array([float(raw["close"][d["end"] - 1]) for d in days])
    d_hi = np.array([float(np.max(raw["high"][d["start"]:d["end"]])) for d in days])
    d_lo = np.array([float(np.min(raw["low"][d["start"]:d["end"]])) for d in days])
    day_keys = np.array([_epoch_day(d["date"]) for d in days], dtype=np.int64)
    d_open_ms = np.array([d["open_ms"] for d in days], dtype=np.int64)
    dates = [str(d["date"]) for d in days]

    # NY offsets per UTC day (offset at 12:00 UTC is after any DST switch)
    off_cache: Dict[int, int] = {}

    def off_for(uic: np.ndarray) -> np.ndarray:
        uniq = np.unique(uic)
        table = {}
        for k in uniq:
            kk = int(k)
            if kk not in off_cache:
                day = dt.date(1970, 1, 1) + dt.timedelta(days=kk)
                noon = dt.datetime(day.year, day.month, day.day, 12, tzinfo=dt.timezone.utc)
                off_cache[kk] = int(noon.astimezone(NY).utcoffset().total_seconds() // 60)
            table[kk] = off_cache[kk]
        out = np.empty(len(uic), dtype=np.int64)
        for k in uniq:
            out[uic == k] = table[int(k)]
        return out

    # ET day grid from 1m bars
    uic1 = ts1 // 86400000
    off1 = off_for(uic1)
    et_abs1 = ts1 // 60000 + off1
    et_day_key1 = et_abs1 // 1440
    et_keys, et_inv1 = np.unique(et_day_key1, return_inverse=True)
    nd_et = len(et_keys)
    ny_min1 = (et_abs1 % 1440).astype(np.int64)
    et_dates = [(dt.date(1970, 1, 1) + dt.timedelta(days=int(k))).isoformat() for k in et_keys]

    def win_hl(lo_min: int, hi_min: int):
        m = (ny_min1 >= lo_min) & (ny_min1 < hi_min)
        hi = np.full(nd_et, -np.inf)
        lo = np.full(nd_et, np.inf)
        np.maximum.at(hi, et_inv1[m], raw["high"][m])
        np.minimum.at(lo, et_inv1[m], raw["low"][m])
        hi[~np.isfinite(hi)] = np.nan
        lo[~np.isfinite(lo)] = np.nan
        return hi, lo

    asia_hi, asia_lo = win_hl(ASIA_START, ASIA_END)
    nys_hi, nys_lo = win_hl(NYS_START, NYS_END)

    # previous NY session: carry forward the last valid NY-session window
    prev_ny_hi = np.full(nd_et, np.nan)
    prev_ny_lo = np.full(nd_et, np.nan)
    last_hi = np.nan
    last_lo = np.nan
    for d in range(nd_et):
        if np.isfinite(nys_hi[d]):
            prev_ny_hi[d] = last_hi
            prev_ny_lo[d] = last_lo
            last_hi = nys_hi[d]
            last_lo = nys_lo[d]

    # previous completed UTC daily candle for each ET day
    # UTC date at the start of the ET day: first 1m bar of the ET day
    first_bar = np.zeros(nd_et, dtype=np.int64)
    first_bar[1:] = np.searchsorted(et_inv1, np.arange(1, nd_et), side="left")
    utc_key_start = uic1[first_bar]
    du_prev = np.searchsorted(day_keys, utc_key_start, side="left") - 1   # index into days
    pday_hi = np.full(nd_et, np.nan)
    pday_lo = np.full(nd_et, np.nan)
    pday_o = np.full(nd_et, np.nan)
    pday_c = np.full(nd_et, np.nan)
    mid5 = np.full(nd_et, np.nan)
    for d in range(nd_et):
        j = int(du_prev[d])
        if j >= 1:
            pday_hi[d] = d_hi[j]
            pday_lo[d] = d_lo[j]
            pday_o[d] = d_open[j]
            pday_c[d] = d_close[j]
        if j >= 5:
            hi5 = float(np.max(d_hi[j - 4:j + 1]))
            lo5 = float(np.min(d_lo[j - 4:j + 1]))
            mid5[d] = 0.5 * (hi5 + lo5)

    # 15m swings for REH/REL (confirmed on the next 15m bar close)
    b15 = ORB.build_tf_bars(raw, days, 15)
    t15, h15, l15 = b15["ts"], b15["high"], b15["low"]
    n15 = len(t15)
    sw_hi_idx = []
    sw_lo_idx = []
    for j in range(1, n15 - 2):
        if h15[j] > h15[j - 1] and h15[j] > h15[j + 1]:
            sw_hi_idx.append(j)
        if l15[j] < l15[j - 1] and l15[j] < l15[j + 1]:
            sw_lo_idx.append(j)
    sw_hi_idx = np.array(sw_hi_idx, dtype=np.int64)
    sw_lo_idx = np.array(sw_lo_idx, dtype=np.int64)
    # confirmation timestamp of swing j is open of bar j+2 (close of j+1)
    sw_hi_ts = t15[sw_hi_idx + 2] if len(sw_hi_idx) else np.zeros(0, np.int64)
    sw_lo_ts = t15[sw_lo_idx + 2] if len(sw_lo_idx) else np.zeros(0, np.int64)
    sw_hi_px = h15[sw_hi_idx] if len(sw_hi_idx) else np.zeros(0, np.float64)
    sw_lo_px = l15[sw_lo_idx] if len(sw_lo_idx) else np.zeros(0, np.float64)
    tol = 5.0 * POINT[symbol]

    def reh_rel(kz_start_ts: int):
        def pick(ts_arr, px_arr):
            k = int(np.searchsorted(ts_arr, kz_start_ts, side="right")) - 1
            if k < 0:
                return np.nan
            s1 = px_arr[k]
            for b in range(k - 1, max(-1, k - 1 - FVG_LOOKBACK), -1):
                if abs(s1 - px_arr[b]) <= tol:
                    return max(s1, px_arr[b]) if px_arr is sw_hi_px else min(s1, px_arr[b])
            return np.nan
        return pick(sw_hi_ts, sw_hi_px), pick(sw_lo_ts, sw_lo_px)

    # H1 EMA50
    b60 = ORB.build_tf_bars(raw, days, 60)
    c60 = b60["close"]
    e50 = np.empty(len(c60), dtype=np.float64)
    a50 = 2.0 / 51.0
    if len(c60):
        e50[0] = c60[0]
        for i in range(1, len(c60)):
            e50[i] = a50 * c60[i] + (1.0 - a50) * e50[i - 1]
    t60 = b60["ts"]

    # per-killzone arrays: kz open price, bias daily, bias h1, REH/REL
    nk = len(KZ)
    kz_open = np.full((nk, nd_et), np.nan)
    bias_daily = np.zeros((nk, nd_et), dtype=np.int8)
    bias_h1 = np.zeros((nk, nd_et), dtype=np.int8)
    reh = np.full((nk, nd_et), np.nan)
    rel = np.full((nk, nd_et), np.nan)
    kz_start_ts = np.zeros((nk, nd_et), dtype=np.int64)
    for ki, (_, ks, ke) in enumerate(KZ):
        for d in range(nd_et):
            target = int(et_keys[d]) * 1440 + ks
            b = int(np.searchsorted(et_abs1, target, side="left"))
            if b >= len(ts1) or (et_abs1[b] // 1440) != et_keys[d]:
                continue
            kz_open[ki, d] = float(raw["open"][b])
            kz_start_ts[ki, d] = int(ts1[b])
            if np.isfinite(mid5[d]) and np.isfinite(pday_o[d]):
                po, pc = pday_o[d], pday_c[d]
                if pc > po and kz_open[ki, d] < mid5[d]:
                    bias_daily[ki, d] = 1
                elif pc < po and kz_open[ki, d] > mid5[d]:
                    bias_daily[ki, d] = -1
            # H1 EMA50 using the last completed H1 bar at killzone start
            j = int(np.searchsorted(t60, kz_start_ts[ki, d] - 3600000, side="right")) - 1
            if j >= 50:
                bias_h1[ki, d] = 1 if c60[j] > e50[j] else -1
            rh, rl = reh_rel(int(kz_start_ts[ki, d]))
            reh[ki, d] = rh
            rel[ki, d] = rl

    # exit bar index per ET day: first 1m bar whose ET time >= 16:00 (same ET day)
    exit_idx = np.zeros(nd_et, dtype=np.int64)
    for d in range(nd_et):
        target = int(et_keys[d]) * 1440 + EXIT_ET_MIN
        b = int(np.searchsorted(et_abs1, target, side="left"))
        exit_idx[d] = b if b < len(ts1) else len(ts1) - 1
        # if the next bar belongs to a later ET day, fall back to the last bar
        if b < len(ts1) and (et_abs1[b] // 1440) != et_keys[d]:
            exit_idx[d] = b - 1
        if exit_idx[d] < 0:
            exit_idx[d] = 0

    spread, comm, lot, lev, swap = _costs(symbol)
    ctx = dict(symbol=symbol, spec=spec, raw=raw, days=days, dates=dates,
               day_keys=day_keys, d_open_ms=d_open_ms, is_crypto=is_crypto,
               et_keys=et_keys, et_dates=et_dates, nd_et=nd_et,
               et_inv1=et_inv1, ny_min1=ny_min1, et_abs1=et_abs1,
               asia_hi=asia_hi, asia_lo=asia_lo, pday_hi=pday_hi, pday_lo=pday_lo,
               prev_ny_hi=prev_ny_hi, prev_ny_lo=prev_ny_lo,
               pm_hi=reh, pm_lo=rel, kz_open=kz_open,
               bias_daily=bias_daily, bias_h1=bias_h1,
               kz_start_ts=kz_start_ts, exit_idx=exit_idx,
               spread=spread, comm=comm, lev=lev, swap=swap,
               cells={})
    for tf in tfs:
        ctx["cells"][int(tf)] = build_tf_cell(ctx, int(tf))
    return ctx


def build_tf_cell(ctx: Dict[str, object], tf_min: int) -> Dict[str, object]:
    raw = ctx["raw"]
    days = ctx["days"]
    bars = ORB.build_tf_bars(raw, days, tf_min)
    ts = bars["ts"]
    o, h, l, c = bars["open"], bars["high"], bars["low"], bars["close"]
    n = len(c)
    uic = ts // 86400000
    off_cache = {}
    uniq = np.unique(uic)
    table = {}
    for k in uniq:
        kk = int(k)
        if kk not in off_cache:
            day = dt.date(1970, 1, 1) + dt.timedelta(days=kk)
            noon = dt.datetime(day.year, day.month, day.day, 12, tzinfo=dt.timezone.utc)
            off_cache[kk] = int(noon.astimezone(NY).utcoffset().total_seconds() // 60)
        table[kk] = off_cache[kk]
    off = np.empty(n, dtype=np.int64)
    for k in uniq:
        off[uic == k] = table[int(k)]
    et_abs = ts // 60000 + off
    ny_min = (et_abs % 1440).astype(np.int64)
    et_key = et_abs // 1440
    et_id = np.searchsorted(ctx["et_keys"], et_key).astype(np.int64)
    # day bar ranges
    counts = np.bincount(et_id, minlength=ctx["nd_et"])
    day_start = np.zeros(ctx["nd_et"], dtype=np.int64)
    if ctx["nd_et"] > 1:
        day_start[1:] = np.cumsum(counts)[:-1]
    day_end = day_start + counts
    atr = _atr_wilder(h, l, c, n)
    body = np.abs(c - o)
    avg_body = np.zeros(n, dtype=np.float64)
    csum = np.concatenate((np.zeros(1), np.cumsum(body)))
    for i in range(14, n):
        avg_body[i] = (csum[i] - csum[i - 14]) / 14.0
    avg_body[:14] = 0.0
    return dict(tf_min=tf_min, ts=ts, open=o, high=h, low=l, close=c,
                ny_min=ny_min, et_id=et_id, day_start=day_start,
                day_end=day_end, atr=atr, avg_body=avg_body)


# ---------------------------------------------------------------------------
# Evaluation helpers
# ---------------------------------------------------------------------------

def _period_mask(ctx, t, lo_date: str, hi_date: Optional[str] = None):
    """Mask on trades (exit_date) inside [lo_date, hi_date] (dates precomputed)."""
    keys = np.array([_epoch_day(d) for d in t["exit_date"]], dtype=np.int64)
    k0 = _epoch_day(lo_date)
    m = keys >= k0
    if hi_date is not None:
        m &= keys <= _epoch_day(hi_date)
    return m


def eval_period(r, entry_ts, exit_ts, exit_day, exit_month, risk, days_n: int) -> dict:
    if len(r) == 0:
        return dict(trades=0, net_pct=0.0, net_usd=0.0, pf=0.0, wr=0.0, dd=0.0,
                    worst_day=0.0, breach_days=0, fast_pnl=0.0, worst_month=0.0,
                    losing_months=0, prop_pass=False, final_equity=INITIAL_EQUITY,
                    avg_daily_usd=0.0)
    (net_usd, net_pct, ntr, wins, losses, wr, pf, dd, wd, breach, fast_pnl,
     worst_m, lose_m, prop) = metrics(r, entry_ts, exit_ts, exit_day, exit_month, risk)
    return dict(trades=int(ntr), net_pct=float(net_pct), net_usd=float(net_usd),
                pf=float(pf), wr=float(wr), dd=float(dd), worst_day=float(wd),
                breach_days=int(breach), fast_pnl=float(fast_pnl),
                worst_month=float(worst_m), losing_months=int(lose_m),
                prop_pass=bool(prop), final_equity=float(net_usd + INITIAL_EQUITY),
                avg_daily_usd=float(net_usd / days_n))


def evaluate_trades(ctx, t, symbol: str, tf: int, seed: int, fold_dates=None, mc_paths: int = 1000) -> dict:
    """Full evaluation of one config's trades: IS/OOS at 1% and 0.05%, WF, MC."""
    if len(t["r"]) == 0:
        empty = dict(r=np.zeros(0, np.float64), entry_ts=np.zeros(0, np.int64),
                     exit_ts=np.zeros(0, np.int64), exit_day=np.zeros(0, np.int64),
                     exit_month=np.zeros(0, np.int64))
        t = empty
    r = np.asarray(t["r"], dtype=np.float64)
    entry_ts = np.asarray(t["entry_ts"], dtype=np.int64)
    exit_ts = np.asarray(t["exit_ts"], dtype=np.int64)
    order = np.argsort(exit_ts, kind="mergesort")
    r, entry_ts, exit_ts = r[order], entry_ts[order], exit_ts[order]
    exit_date = t.get("exit_date", [])
    if isinstance(exit_date, str) or exit_date is None:
        exit_date = []
    exit_day = np.array([_epoch_day(d) for d in exit_date], dtype=np.int64)
    exit_day = exit_day[order] if len(exit_day) else np.zeros(0, np.int64)
    exit_month = np.array([int(d[:4]) * 12 + int(d[5:7]) for d in exit_date], dtype=np.int64)
    exit_month = exit_month[order] if len(exit_month) else np.zeros(0, np.int64)
    k_split = _epoch_day(SPLIT_DATE)
    m_is = exit_day < k_split
    m_oos = exit_day >= k_split

    i1 = eval_period(r[m_is], entry_ts[m_is], exit_ts[m_is], exit_day[m_is], exit_month[m_is], RISK_10, IS_DAYS)
    o1 = eval_period(r[m_oos], entry_ts[m_oos], exit_ts[m_oos], exit_day[m_oos], exit_month[m_oos], RISK_10, OOS_DAYS)
    i05 = eval_period(r[m_is], entry_ts[m_is], exit_ts[m_is], exit_day[m_is], exit_month[m_is], RISK_MAIN, IS_DAYS)
    o05 = eval_period(r[m_oos], entry_ts[m_oos], exit_ts[m_oos], exit_day[m_oos], exit_month[m_oos], RISK_MAIN, OOS_DAYS)
    f1 = eval_period(r, entry_ts, exit_ts, exit_day, exit_month, RISK_10, FULL_DAYS)
    f05 = eval_period(r, entry_ts, exit_ts, exit_day, exit_month, RISK_MAIN, FULL_DAYS)

    # walk-forward: fixed folds (test windows), 1% risk, equity reset per fold
    if fold_dates is None:
        fold_dates = [(f[1], f[2]) for f in SIX.FOLDS]
    wf_folds = []
    for (ts_, te_) in fold_dates:
        a = _epoch_day(ts_)
        b = _epoch_day(te_)
        m = (exit_day >= a) & (exit_day <= b)
        n_f = max(1, b - a + 1)
        ev = eval_period(r[m], entry_ts[m], exit_ts[m], exit_day[m], exit_month[m], RISK_10, n_f)
        wf_folds.append(dict(test_start=ts_, test_end=te_, test_net=ev["net_pct"],
                             test_trades=ev["trades"], test_pf=ev["pf"], test_dd=ev["dd"],
                             test_prop_pass=ev["prop_pass"]))
    wf_fixed = int(sum(1 for x in wf_folds if x["test_net"] > 0 and x["test_trades"] > 0))

    # Monte Carlo bootstrap on the full sample (1% risk)
    if len(r) > 0:
        seed_k = int(seed) & 0x7FFFFFFF
        nets, dds, p12, p8, p10, pdl = mc_kernel(r, mc_paths, seed_k)
        mc = dict(mc_paths=mc_paths, mc_p12_breach=p12 / mc_paths, mc_p8_pass=p8 / mc_paths,
                  mc_p10_pass=p10 / mc_paths, mc_p_daily5_breach=pdl / mc_paths,
                  mc_median_net_pct=float(np.median(nets)),
                  mc_median_maxdd_pct=float(np.median(dds)),
                  mc_p05_net_pct=float(np.percentile(nets, 5)),
                  mc_p95_net_pct=float(np.percentile(nets, 95)))
    else:
        mc = dict(mc_paths=mc_paths, mc_p12_breach="", mc_p8_pass="", mc_p10_pass="",
                  mc_p_daily5_breach="", mc_median_net_pct="", mc_median_maxdd_pct="",
                  mc_p05_net_pct="", mc_p95_net_pct="")
    is_valid = bool(i1["trades"] >= 30 and i1["net_pct"] > 0 and i1["prop_pass"])
    is_score = (i1["net_pct"] - 3.0 * max(0.0, i1["dd"] - 8.0)
                - 3.0 * max(0.0, i1["worst_day"] - 4.0)) if is_valid else 0.0
    return dict(mis=i1, moos=o1, mis05=i05, moos05=o05, mfull1=f1, mfull05=f05,
                mc=mc, wf_folds=wf_folds, wf_fixed=wf_fixed, is_valid=is_valid,
                is_score=float(is_score), r_sorted=r, entry_ts=entry_ts,
                exit_ts=exit_ts, exit_day=exit_day, exit_month=exit_month)


def gate_label(is_valid, is_net, is_prop, oos, wf, stable, mc_p12):
    if not is_valid:
        return "FAIL_PROP"
    if is_net <= 0 or not is_prop:
        return "FAIL_IS"
    if (oos["net_pct"] > 0 and oos["trades"] >= 30 and oos["prop_pass"]
            and wf >= 3 and stable and mc_p12 is not None and mc_p12 <= 0.50):
        return "ROBUST"
    if (oos["net_pct"] > 0 and oos["trades"] >= 30 and oos["prop_pass"]
            and (wf >= 2 or stable)):
        return "PROMISING"
    if not oos["prop_pass"]:
        return "FAIL_PROP_OOS"
    if oos["net_pct"] <= 0:
        return "FAIL_OOS"
    return "WEAK"


def overfit_flags(row: dict) -> str:
    f = []
    is_net = float(row["is_1_net_pct"])
    oos_net = float(row["oos_1_net_pct"])
    if is_net > 0 and oos_net <= 0:
        f.append("SIGN_FLIP")
    if row["wf_fixed"] <= 1:
        f.append("WF_LE_1_OF_4")
    mcp = row.get("mc_p12_breach", "")
    if mcp not in ("", None) and float(mcp) > 0.50:
        f.append("MC_P12_GT_50")
    if int(row["oos_1_trades"]) < 30:
        f.append("OOS_TRADES_LT_30")
    if not row["oos_1_prop_pass"]:
        f.append("OOS_PROP_FAIL")
    if float(row["oos_1_dd"]) >= 12.0:
        f.append("OOS_DD_GE_12")
    return ";".join(f)


def _trade_frame(t_res: dict, ctx: Dict[str, object], symbol: str) -> Dict[str, np.ndarray]:
    """Convert sim arrays into a dict of arrays with readable fields."""
    ent, ext, dr, rr, epx, xpx, rsn = t_res
    n = len(rr)
    ts1 = ctx["raw"]["ts"]
    day_keys = ctx["day_keys"]
    out = dict(entry_ts=ent, exit_ts=ext, dir=dr, r=rr, entry_px=epx, exit_px=xpx,
               reason=rsn, n=n)
    ed = np.searchsorted(day_keys, ext // 86400000, side="right") - 1
    ed = np.clip(ed, 0, len(ctx["dates"]) - 1)
    out["exit_day"] = ed
    return out


# ---------------------------------------------------------------------------
# Config runner
# ---------------------------------------------------------------------------

KZ_IDX = {n: i for i, n in enumerate(KZ_NAMES)}


def run_config(ctx: Dict[str, object], tf: int, kz: str, level: str, conf: str,
               target: str, bias: str, keep_trades: bool = False) -> dict:
    """Detect setups + simulate + evaluate one config on one (symbol, tf) cell."""
    cell = ctx["cells"][int(tf)]
    ki = KZ_IDX[kz]
    li = LEVELS.index(level)
    ci = CONFS.index(conf)
    ti = TARGETS.index(target)
    bi = BIASES.index(bias)
    nd_et = ctx["nd_et"]
    if level == "asian":
        llo, lhi = ctx["asia_lo"], ctx["asia_hi"]
    elif level == "prev_day":
        llo, lhi = ctx["pday_lo"], ctx["pday_hi"]
    elif level == "prev_ny":
        llo, lhi = ctx["prev_ny_lo"], ctx["prev_ny_hi"]
    else:
        llo, lhi = ctx["pm_lo"][ki], ctx["pm_hi"][ki]
    if bias == "daily":
        bd = ctx["bias_daily"][ki].copy()
    elif bias == "ema50_h1":
        bd = ctx["bias_h1"][ki].copy()
    else:
        bd = np.full(nd_et, 2, dtype=np.int8)
    pool_hi = np.stack([ctx["asia_hi"], ctx["pday_hi"], ctx["prev_ny_hi"], ctx["pm_hi"][ki]], axis=1)
    pool_lo = np.stack([ctx["asia_lo"], ctx["pday_lo"], ctx["prev_ny_lo"], ctx["pm_lo"][ki]], axis=1)
    _, ks, ke = KZ[ki]
    setups = detect_setups(
        np.ascontiguousarray(cell["open"]), np.ascontiguousarray(cell["high"]),
        np.ascontiguousarray(cell["low"]), np.ascontiguousarray(cell["close"]),
        np.ascontiguousarray(cell["ts"]), np.ascontiguousarray(cell["ny_min"]),
        np.ascontiguousarray(cell["et_id"]),
        np.ascontiguousarray(cell["day_start"]), np.ascontiguousarray(cell["day_end"]),
        np.ascontiguousarray(bd, dtype=np.int8),
        np.ascontiguousarray(llo, dtype=np.float64),
        np.ascontiguousarray(lhi, dtype=np.float64),
        np.ascontiguousarray(cell["atr"]), np.ascontiguousarray(cell["avg_body"]),
        np.int64(tf), np.int64(ks), np.int64(ke), np.int64(ci),
        np.ascontiguousarray(pool_hi, dtype=np.float64),
        np.ascontiguousarray(pool_lo, dtype=np.float64))
    ns = len(setups[0])
    raw = ctx["raw"]
    res = sim_setups(
        np.ascontiguousarray(setups[0]), np.ascontiguousarray(setups[1]),
        np.ascontiguousarray(setups[2]), np.ascontiguousarray(setups[3]),
        np.ascontiguousarray(setups[4]), np.ascontiguousarray(setups[5]),
        np.ascontiguousarray(setups[7]), np.ascontiguousarray(setups[8]),
        np.ascontiguousarray(raw["open"]), np.ascontiguousarray(raw["high"]),
        np.ascontiguousarray(raw["low"]), np.ascontiguousarray(raw["close"]),
        np.ascontiguousarray(raw["ts"]),
        np.ascontiguousarray(ctx["exit_idx"]), np.int64(tf), np.int64(ti),
        np.float64(ctx["spread"]), np.float64(ctx["comm"]), np.float64(ctx["lev"]),
        np.float64(ctx["swap"]), np.float64(FAST_PROFIT_CAP))
    ent, ext, dr, rr, epx, xpx, rsn = res
    ed = np.searchsorted(ctx["day_keys"], ext // 86400000, side="right") - 1
    ed = np.clip(ed, 0, len(ctx["dates"]) - 1)
    exit_dates = [ctx["dates"][int(j)] for j in ed]
    trades = dict(r=rr, entry_ts=ent, exit_ts=ext, exit_day=ed, exit_date=exit_dates,
                  dir=dr, entry_px=epx, exit_px=xpx, reason=rsn)
    import hashlib
    key = f"{ctx['symbol']}|{tf}|{kz}|{level}|{conf}|{target}|{bias}"
    seed = 20261229 + (int(hashlib.md5(key.encode()).hexdigest()[:8], 16) % 1000000)
    ev = evaluate_trades(ctx, trades, ctx["symbol"], tf, seed)
    ev["n_setups"] = int(ns)
    ev["trades_raw"] = trades
    return ev


# ---------------------------------------------------------------------------
# Cell batch evaluation (all 540 grid combos of one symbol x TF)
# ---------------------------------------------------------------------------

def detect_cell(ctx: Dict[str, object], tf: int, kz: str, level: str, conf: str,
                bias: str):
    cell = ctx["cells"][int(tf)]
    ki = KZ_IDX[kz]
    ci = CONFS.index(conf)
    nd_et = ctx["nd_et"]
    if level == "asian":
        llo, lhi = ctx["asia_lo"], ctx["asia_hi"]
    elif level == "prev_day":
        llo, lhi = ctx["pday_lo"], ctx["pday_hi"]
    elif level == "prev_ny":
        llo, lhi = ctx["prev_ny_lo"], ctx["prev_ny_hi"]
    else:
        llo, lhi = ctx["pm_lo"][ki], ctx["pm_hi"][ki]
    if bias == "daily":
        bd = ctx["bias_daily"][ki].copy()
    elif bias == "ema50_h1":
        bd = ctx["bias_h1"][ki].copy()
    else:
        bd = np.full(nd_et, 2, dtype=np.int8)
    pool_hi = np.stack([ctx["asia_hi"], ctx["pday_hi"], ctx["prev_ny_hi"], ctx["pm_hi"][ki]], axis=1)
    pool_lo = np.stack([ctx["asia_lo"], ctx["pday_lo"], ctx["prev_ny_lo"], ctx["pm_lo"][ki]], axis=1)
    _, ks, ke = KZ[ki]
    return detect_setups(
        np.ascontiguousarray(cell["open"]), np.ascontiguousarray(cell["high"]),
        np.ascontiguousarray(cell["low"]), np.ascontiguousarray(cell["close"]),
        np.ascontiguousarray(cell["ts"]), np.ascontiguousarray(cell["ny_min"]),
        np.ascontiguousarray(cell["et_id"]),
        np.ascontiguousarray(cell["day_start"]), np.ascontiguousarray(cell["day_end"]),
        np.ascontiguousarray(bd, dtype=np.int8),
        np.ascontiguousarray(llo, dtype=np.float64),
        np.ascontiguousarray(lhi, dtype=np.float64),
        np.ascontiguousarray(cell["atr"]), np.ascontiguousarray(cell["avg_body"]),
        np.int64(tf), np.int64(ks), np.int64(ke), np.int64(ci),
        np.ascontiguousarray(pool_hi, dtype=np.float64),
        np.ascontiguousarray(pool_lo, dtype=np.float64))


def simulate_cell(ctx: Dict[str, object], tf: int, setups, target: str,
                  keep_trades: bool = False) -> dict:
    ti = TARGETS.index(target)
    raw = ctx["raw"]
    res = sim_setups(
        np.ascontiguousarray(setups[0]), np.ascontiguousarray(setups[1]),
        np.ascontiguousarray(setups[2]), np.ascontiguousarray(setups[3]),
        np.ascontiguousarray(setups[4]), np.ascontiguousarray(setups[5]),
        np.ascontiguousarray(setups[7]), np.ascontiguousarray(setups[8]),
        np.ascontiguousarray(raw["open"]), np.ascontiguousarray(raw["high"]),
        np.ascontiguousarray(raw["low"]), np.ascontiguousarray(raw["close"]),
        np.ascontiguousarray(raw["ts"]),
        np.ascontiguousarray(ctx["exit_idx"]), np.int64(tf), np.int64(ti),
        np.float64(ctx["spread"]), np.float64(ctx["comm"]), np.float64(ctx["lev"]),
        np.float64(ctx["swap"]), np.float64(FAST_PROFIT_CAP))
    ent, ext, dr, rr, epx, xpx, rsn = res
    ed = np.searchsorted(ctx["day_keys"], ext // 86400000, side="right") - 1
    ed = np.clip(ed, 0, len(ctx["dates"]) - 1)
    exit_dates = [ctx["dates"][int(j)] for j in ed]
    return dict(r=rr, entry_ts=ent, exit_ts=ext, exit_day=ed, exit_date=exit_dates,
                dir=dr, entry_px=epx, exit_px=xpx, reason=rsn, n_setups=len(setups[0]))


def _metric_block(ev: dict, prefix: str) -> dict:
    m = ev
    return {
        f"{prefix}trades": m["trades"], f"{prefix}net_pct": m["net_pct"],
        f"{prefix}pf": m["pf"], f"{prefix}wr": m["wr"], f"{prefix}dd": m["dd"],
        f"{prefix}worst_day": m["worst_day"], f"{prefix}prop_pass": bool(m["prop_pass"]),
        f"{prefix}fast_pnl": m["fast_pnl"], f"{prefix}worst_month": m["worst_month"],
        f"{prefix}losing_months": m["losing_months"],
        f"{prefix}avg_daily_usd": m["avg_daily_usd"],
    }


def eval_one(ctx: Dict[str, object], tf: int, kz: str, level: str, conf: str,
             target: str, bias: str, setups=None) -> Tuple[dict, dict]:
    if setups is None:
        setups = detect_cell(ctx, tf, kz, level, conf, bias)
    trades = simulate_cell(ctx, tf, setups, target)
    import hashlib
    key = f"{ctx['symbol']}|{tf}|{kz}|{level}|{conf}|{target}|{bias}"
    seed = 20261229 + (int(hashlib.md5(key.encode()).hexdigest()[:8], 16) % 1000000)
    ev = evaluate_trades(ctx, trades, ctx["symbol"], tf, seed)
    row = dict(symbol=ctx["symbol"], tf=int(tf), kz=kz, level=level, conf=conf,
               target=target, bias=bias, n_setups=int(len(setups[0])))
    row.update(_metric_block(ev["mis"], "is_1_"))
    row.update(_metric_block(ev["moos"], "oos_1_"))
    row.update(_metric_block(ev["mfull1"], "full_1_"))
    row.update(_metric_block(ev["mis05"], "is_005_"))
    row.update(_metric_block(ev["moos05"], "oos_005_"))
    row.update(_metric_block(ev["mfull05"], "full_005_"))
    row["is_valid"] = bool(ev["is_valid"])
    row["is_score"] = float(ev["is_score"])
    row["wf_fixed"] = int(ev["wf_fixed"])
    for fi, fd in enumerate(ev["wf_folds"]):
        row[f"wf_f{fi + 1}_net"] = fd["test_net"]
        row[f"wf_f{fi + 1}_trades"] = fd["test_trades"]
        row[f"wf_f{fi + 1}_prop"] = fd["test_prop_pass"]
    mc = ev["mc"]
    row["mc_p12_breach"] = mc["mc_p12_breach"]
    row["mc_p8_pass"] = mc["mc_p8_pass"]
    row["mc_p10_pass"] = mc["mc_p10_pass"]
    row["mc_p_daily5_breach"] = mc["mc_p_daily5_breach"]
    row["mc_median_net_pct"] = mc["mc_median_net_pct"]
    row["mc_median_maxdd_pct"] = mc["mc_median_maxdd_pct"]
    row["mc_p05_net_pct"] = mc["mc_p05_net_pct"]
    row["mc_p95_net_pct"] = mc["mc_p95_net_pct"]
    row["_ev"] = ev
    row["_trades"] = trades
    return row, ev
