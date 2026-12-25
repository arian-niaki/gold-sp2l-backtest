"""Standalone four-step SWEEP -> BOS -> FVG -> FIB strategy engine.

This is not the SMC desk from the agent-teams study.  The four steps are
implemented here from scratch as one ordered state machine:

  1. SWEEP: within N bars price takes out a liquidity level and closes back
     inside.  Levels: recent swing extreme (configurable swing length),
     session high/low, previous-day high/low.
  2. BOS: after the sweep, price closes beyond the last opposing swing point
     within a maximum number of bars.
  3. FVG: after the BOS, a three-bar imbalance forms in the reversal direction.
     Entry is a retest into the gap, not a market entry at the BOS.
  4. FIB: the retest must also be inside the 0.618-0.786 retracement of the
     impulse leg from sweep extreme to BOS extreme (or the widened variants).

Costs, split and prop gate follow the same conventions as the earlier studies:
Full 24-hour raw bars in UTC days, signal on close, entry at next bar open, half spread per side,
commission and swap, 1% fractional risk on $10,000, realised R clipped to
+/-8R, IS 2021-01-01..2024-06-28, locked holdout 2024-07-01..2025-12-30.
"""
from __future__ import annotations

import datetime as dt
import math
from bisect import bisect_left
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo

import numpy as np
from numba import njit

import orb_11sym_engine as ORB
import trend_pullback_engine as TP
import scalp_engine as SE
from multiagent import router as R
from multiagent import discovery as D

ROOT = Path(__file__).resolve().parents[2]
INITIAL_EQUITY = 10_000.0
RISK_BUDGET = 100.0
SWAP = 0.00015

# Config indices.
STAGES = [0, 1, 2, 3]                 # 0 sweep; 1 +BOS; 2 +FVG; 3 +FIB
STAGE_NAMES = {0: "sweep_only", 1: "sweep_bos", 2: "sweep_bos_fvg", 3: "sweep_bos_fvg_fib"}
SWEEP_LENS = [5, 8, 12, 20]
SWEEP_WINDOWS = [3, 6, 10]
BOS_MAX = [6, 12, 20, 30]
FVG_MAX = [6, 10, 16, 24, 48]
RETEST_MAX = [8, 16, 30, 50, 90]
FIB_NAMES = ["0.618-0.786", "0.500-0.786", "0.618-0.886"]
FIB_LO = [0.618, 0.500, 0.618]
FIB_HI = [0.786, 0.786, 0.886]
STOP_NAMES = ["sweep_extreme", "atr1.5", "atr2.0"]
STOP_ATR = [0.0, 1.5, 2.0]
EXIT_NAMES = ["RR1.0", "RR1.5", "RR2.0", "RR3.0", "trailing2ATR", "time16", "session_close"]
EXIT_RR = [1.0, 1.5, 2.0, 3.0, 0.0, 0.0, 0.0]
DIR_NAMES = ["both", "long_only", "short_only"]
DIR_CODE = [0, 1, 2]
LEVEL_NAMES = ["swing", "session_prior", "all_levels"]
FILTER_NAMES = [
    "none", "vwap", "key_levels", "prev_day_dir", "prev_day_body",
    "london_open", "ny_open", "ny_pm", "own_session", "atr_ratio",
    "day_range_pos", "prev_day_hl", "crypto_weekend",
]
FILTER_DESC = {
    "none": "No extra filter.",
    "vwap": "Long retest bar close > session VWAP; short close < VWAP.",
    "key_levels": "Retest bar within 0.5 ATR of session extreme, previous-day extreme, VWAP (correct side) or a round number.",
    "prev_day_dir": "Previous daily candle agrees with the reversal direction (bearish for shorts, bullish for longs).",
    "prev_day_body": "Previous daily candle body >= 0.35 x previous daily ATR14.",
    "london_open": "Entry retest bar in 07:00-12:00 UTC.",
    "ny_open": "Entry retest bar in 12:00-15:00 UTC.",
    "ny_pm": "Entry retest bar in 15:00-21:00 UTC.",
    "own_session": "Entry retest bar inside the symbol's own local exchange session.",
    "atr_ratio": "ATR14/ATR20 at the retest bar in [0.7, 1.6].",
    "day_range_pos": "Long retest in lower 45% of the current day range; short in upper 45%.",
    "prev_day_hl": "Long retest low <= previous-day low; short retest high >= previous-day high.",
    "crypto_weekend": "For crypto, no Saturday/Sunday UTC entries; no effect on non-crypto.",
}
ROUND_STEP = {
    "NDXUSD": 100.0, "DJIUSD": 100.0, "SPXUSD": 10.0, "DAXEUR": 50.0,
    "EURUSD": 0.005, "XAUUSD": 5.0, "XAGUSD": 0.25, "BRNUSD": 1.0,
    "ETHUSD": 50.0, "LTCUSD": 5.0, "DSHUSD": 0.01,
}

# Discrete search grid dimensions after stage.
GRID_DIMS = [len(SWEEP_LENS), len(SWEEP_WINDOWS), len(BOS_MAX), len(FVG_MAX),
             len(RETEST_MAX), len(FIB_NAMES), len(STOP_NAMES), len(EXIT_NAMES),
             len(DIR_NAMES), len(LEVEL_NAMES), len(FILTER_NAMES)]
GRID_SIZE = int(np.prod(GRID_DIMS))

# Default base setup used for Stage A and the step ablation.
BASE_CFG = (3, 1, 1, 1, 2, 2, 0, 0, 2, 0, 0, 0)  # len8 win6 bos12 fvg16 retest30 fib.618-.786 sweep stop RR2 both swing none
STAGE_BASE = [
    (0, 1, 1, 1, 2, 2, 0, 0, 2, 0, 0, 0),
    (1, 1, 1, 1, 2, 2, 0, 0, 2, 0, 0, 0),
    (2, 1, 1, 1, 2, 2, 0, 0, 2, 0, 0, 0),
    BASE_CFG,
]


def cfg_text(cfg: Sequence[int]) -> str:
    return (
        f"stage={STAGE_NAMES[int(cfg[0])]};sweep_len={SWEEP_LENS[int(cfg[1])]};"
        f"sweep_window={SWEEP_WINDOWS[int(cfg[2])]};bos_max={BOS_MAX[int(cfg[3])]};"
        f"fvg_max={FVG_MAX[int(cfg[4])]};retest_max={RETEST_MAX[int(cfg[5])]};"
        f"fib={FIB_NAMES[int(cfg[6])]};stop={STOP_NAMES[int(cfg[7])]};"
        f"exit={EXIT_NAMES[int(cfg[8])]};direction={DIR_NAMES[int(cfg[9])]};"
        f"sweep_levels={LEVEL_NAMES[int(cfg[10])]};filter={FILTER_NAMES[int(cfg[11])]}"
    )


def decode_grid(idx: int) -> Tuple[int, ...]:
    vals = []
    x = int(idx)
    for d in reversed(GRID_DIMS):
        vals.append(x % d)
        x //= d
    vals = list(reversed(vals))
    return (3, *vals)


def cfg_index(cfg: Sequence[int]) -> int:
    dims = [SWEEP_LENS.index(int(cfg[1])), SWEEP_WINDOWS.index(int(cfg[2])),
            BOS_MAX.index(int(cfg[3])), FVG_MAX.index(int(cfg[4])),
            RETEST_MAX.index(int(cfg[5])), FIB_NAMES.index(FIB_NAMES[int(cfg[6])]),
            STOP_NAMES.index(STOP_NAMES[int(cfg[7])]), EXIT_NAMES.index(EXIT_NAMES[int(cfg[8])]),
            DIR_NAMES.index(DIR_NAMES[int(cfg[9])]), LEVEL_NAMES.index(LEVEL_NAMES[int(cfg[10])]),
            FILTER_NAMES.index(FILTER_NAMES[int(cfg[11])])]
    out = 0
    for v, d in zip(dims, GRID_DIMS):
        out = out * d + v
    return out


def neighbors(cfg: Sequence[int]) -> List[Sequence[int]]:
    dims = [SWEEP_LENS, SWEEP_WINDOWS, BOS_MAX, FVG_MAX, RETEST_MAX, FIB_NAMES,
            STOP_NAMES, EXIT_NAMES, DIR_NAMES, LEVEL_NAMES, FILTER_NAMES]
    out = []
    for di, vals in enumerate(dims):
        ci = di + 1
        cur = int(cfg[ci])
        for vi in range(len(vals)):
            if vi == cur:
                continue
            nc = list(cfg)
            nc[ci] = vi
            out.append(tuple(nc))
    return out


# ---------------------------------------------------------------------------
# Data preparation: exact daily alignment and per-bar filter features
# ---------------------------------------------------------------------------

def _epoch_day(s: str) -> int:
    d = dt.date.fromisoformat(str(s))
    return (d - dt.date(1970, 1, 1)).days


def align_daily(daily: Dict[str, object], bar_dates: Sequence[str]) -> Dict[str, object]:
    pos = {str(d): i for i, d in enumerate(daily["date"])}
    idx = [pos[str(d)] for d in bar_dates if str(d) in pos]
    if len(idx) != len(bar_dates):
        raise RuntimeError(f"daily/bar calendar mismatch: {len(idx)} vs {len(bar_dates)}")
    n_old = int(daily.get("n", len(daily["date"])))
    out = {}
    for k, v in daily.items():
        if k == "date":
            out[k] = [str(d) for d in bar_dates]
        elif k == "keys":
            out[k] = np.ascontiguousarray([_epoch_day(d) for d in bar_dates], dtype=np.int64)
        elif isinstance(v, np.ndarray) and v.ndim >= 1 and len(v) == n_old:
            out[k] = np.ascontiguousarray(v[idx])
        else:
            out[k] = v
    out["n"] = len(idx)
    return out


def make_cell(prep: Dict[str, object], tf_min: int, symbol: str,
              daily_raw: Optional[Dict[str, object]] = None) -> Dict[str, object]:
    # Full 24-hour raw bars in UTC days.  Non-crypto skips weekend days;
    # crypto keeps all days so the crypto-weekend filter can be tested.
    raw = prep["raw"]
    sym = prep["sym"]
    is_crypto = str(sym.get("tz", "")) == "UTC"
    ts1 = raw["ts"]
    days = []
    cur = dt.date(2021, 1, 1)
    end = dt.date(2025, 12, 30)
    while cur <= end:
        if not is_crypto and cur.weekday() >= 5:
            cur += dt.timedelta(days=1)
            continue
        oms = int(dt.datetime(cur.year, cur.month, cur.day, tzinfo=dt.timezone.utc).timestamp() * 1000)
        cms = oms + 86400000
        a = int(np.searchsorted(ts1, oms, side="left"))
        b_ = int(np.searchsorted(ts1, cms, side="left"))
        if b_ - a >= 30:
            days.append(dict(date=cur.isoformat(), dow=cur.weekday(), open_ms=oms,
                             close_ms=cms, start=a, end=b_))
        cur += dt.timedelta(days=1)
    bars = ORB.build_tf_bars(raw, days, tf_min)
    n_bars = len(bars["close"])
    (day_idx_, offsets, rth_open, hi_cur, lo_cur, vwap, ema, low_min, high_max,
     atr) = TP.prep_bars_nb(
        np.ascontiguousarray(bars["ts"], dtype=np.int64),
        np.ascontiguousarray(bars["open"], dtype=np.float64),
        np.ascontiguousarray(bars["high"], dtype=np.float64),
        np.ascontiguousarray(bars["low"], dtype=np.float64),
        np.ascontiguousarray(bars["close"], dtype=np.float64),
        np.ascontiguousarray(bars["day_start"], dtype=np.int64),
        np.ascontiguousarray(bars["day_end"], dtype=np.int64),
        np.ascontiguousarray([int(d["open_ms"]) for d in days], dtype=np.int64),
        np.ascontiguousarray(TP.EMA_LENS, dtype=np.float64),
        np.ascontiguousarray(TP.SWING_NS, dtype=np.float64))
    prev = ORB.build_prev_levels(raw, days)
    dates = [str(d["date"]) for d in days]
    bars.update(
        dates=dates, n_days=len(days), tf_min=tf_min, sym=sym, clock="24h",
        day_idx=np.ascontiguousarray(day_idx_), offsets=np.ascontiguousarray(offsets),
        rth_open=rth_open, hi_cur=hi_cur, lo_cur=lo_cur, vwap=vwap, ema=ema,
        atr=atr, prev_day_hi=prev["prev_day_hi"], prev_day_lo=prev["prev_day_lo"],
        prev_day_close=prev["prev_day_close"],
        is_end=bisect_left(dates, ORB.SPLIT_DATE),
        day_open_ms=np.ascontiguousarray([int(d["open_ms"]) for d in days], dtype=np.int64),
        day_close_ms=np.ascontiguousarray([int(d["close_ms"]) for d in days], dtype=np.int64),
    )
    b = bars
    n = len(b["close"])
    if daily_raw is None:
        daily_raw = R.build_daily(raw)
    daily = align_daily(daily_raw, b["dates"])
    # raw daily open per aligned day
    raw_dk = raw["ts"] // 86400000
    day_keys, first_idx = np.unique(raw_dk, return_index=True)
    d_open_map = {int(k): float(raw["open"][i]) for k, i in zip(day_keys, first_idx)}
    d_open = np.ascontiguousarray([d_open_map.get(int(k), np.nan) for k in daily["keys"]], dtype=np.float64)
    daily["o"] = d_open
    nd = daily["n"]
    # daily ATR14 (simple mean of daily true range)
    tr = daily["tr"]
    datr = np.full(nd, np.nan, dtype=np.float64)
    for d in range(14, nd):
        datr[d] = float(np.mean(tr[d - 13:d + 1]))
    daily["atr14"] = datr
    # per-bar previous daily candle arrays
    day_idx = b["day_idx"].astype(np.int64)
    prev_o = np.full(n, np.nan, dtype=np.float64)
    prev_c = np.full(n, np.nan, dtype=np.float64)
    prev_atr = np.full(n, np.nan, dtype=np.float64)
    okp = day_idx > 0
    prev_o[okp] = d_open[day_idx[okp] - 1]
    prev_c[okp] = daily["c"][day_idx[okp] - 1]
    prev_atr[okp] = datr[day_idx[okp] - 1]
    # ATR ratio and own-session / weekday masks
    atr = np.asarray(b["atr"], dtype=np.float64)
    atr_ratio = np.ones(n, dtype=np.float64)
    good = np.isfinite(atr) & (atr > 0)
    for i in range(25, n):
        if good[i] and np.all(good[i - 20:i + 1]):
            m = float(np.mean(atr[i - 20:i + 1]))
            if m > 0:
                atr_ratio[i] = atr[i] / m
    ts = np.asarray(b["ts"], dtype=np.int64)
    utc_min = ((ts // 60000) % 1440).astype(np.int64)
    wd = ((ts // 86400000 + 4) % 7).astype(np.int64)  # 0=Monday; 5=Sat, 6=Sun
    is_crypto = str(prep["sym"].get("tz", "")) == "UTC"
    weekend_ok = np.ones(n, dtype=np.bool_)
    if is_crypto:
        weekend_ok = wd < 5
    # Own local session: compute per UTC date offset at noon.
    tz_name = str(prep["sym"]["tz"])
    so = str(prep["sym"]["sess_open"])
    sc = str(prep["sym"]["sess_close"])
    if tz_name == "UTC" and so == "00:00" and sc == "00:00":
        own_sess = np.ones(n, dtype=np.bool_)
    else:
        z = ZoneInfo(tz_name)
        h0, m0 = [int(x) for x in so.split(":")]
        h1, m1 = [int(x) for x in sc.split(":")]
        open_min = h0 * 60 + m0
        close_min = h1 * 60 + m1
        ukey = ts // 86400000
        uniq, inv = np.unique(ukey, return_inverse=True)
        start_u = np.zeros(len(uniq), dtype=np.int64)
        end_u = np.zeros(len(uniq), dtype=np.int64)
        for j, dayk in enumerate(uniq):
            day = dt.date(1970, 1, 1) + dt.timedelta(days=int(dayk))
            noon = dt.datetime(day.year, day.month, day.day, 12, tzinfo=dt.timezone.utc)
            off = int(noon.astimezone(z).utcoffset().total_seconds() // 60)
            om = open_min - off
            cm = close_min - off
            if cm <= om:
                cm += 1440
            start_u[j] = om
            end_u[j] = cm
        um = utc_min
        sm = start_u[inv]
        em = end_u[inv]
        own_sess = ((um >= sm) & (um < em)) | ((um + 1440 >= sm) & (um + 1440 < em))
    # UTC session windows (fixed, as requested)
    london = (utc_min >= 420) & (utc_min < 720)
    ny_open = (utc_min >= 720) & (utc_min < 900)
    ny_pm = (utc_min >= 900) & (utc_min < 1260)
    prev_hi_bar = np.ascontiguousarray(b["prev_day_hi"][day_idx], dtype=np.float64)
    prev_lo_bar = np.ascontiguousarray(b["prev_day_lo"][day_idx], dtype=np.float64)
    b.update(
        symbol=symbol, daily=daily, daily_raw=daily_raw, day_idx=day_idx,
        prev_hi_bar=prev_hi_bar, prev_lo_bar=prev_lo_bar,
        prev_d_open=prev_o, prev_d_close=prev_c, prev_d_atr=prev_atr,
        atr_ratio=atr_ratio, utc_min=utc_min, weekend_ok=weekend_ok,
        own_sess=own_sess, sess_london=london, sess_ny_open=ny_open,
        sess_ny_pm=ny_pm, round_step=ROUND_STEP.get(symbol, 1.0),
        is_crypto=is_crypto,
    )
    return b


# ---------------------------------------------------------------------------
# Numba kernels
# ---------------------------------------------------------------------------

@njit(cache=True)
def detect_setups(o, h, l, c, ts, day_idx, day_start, day_end, hi_cur, lo_cur,
                  prev_hi, prev_lo, atr, tf_ms,
                  stage, sweep_len, sweep_window, bos_max, fvg_max, retest_max,
                  fib_lo_r, fib_hi_r, level_mode,
                  s_dir, s_ready_ts, s_deadline_ts, s_day_idx,
                  s_zone_lo, s_zone_hi, s_gap_lo, s_gap_hi, s_sweep_ext, s_atr_sweep,
                  s_inval_px, s_bos_ts, s_stage):
    n = len(c)
    cap = len(s_dir)
    nset = 0
    b = sweep_len + sweep_window + 2
    while b < n - 2:
        di = day_idx[b]
        ds = day_start[di]
        de = day_end[di]
        if b + 2 >= de or b < ds + 2:
            b += 1
            continue
        a = atr[b]
        if not np.isfinite(a) or a <= 0.0:
            b += 1
            continue
        emitted = False
        next_b = b
        # both directions; long first, short second
        for side in range(2):
            if emitted:
                break
            dirv = 1 if side == 0 else -1
            # sweep level from selected sources
            sw_hi = h[b - sweep_len]
            sw_lo = l[b - sweep_len]
            for j in range(b - sweep_len + 1, b):
                if h[j] > sw_hi:
                    sw_hi = h[j]
                if l[j] < sw_lo:
                    sw_lo = l[j]
            if level_mode == 0:
                level = sw_lo if dirv == 1 else sw_hi
            elif level_mode == 1:
                phi = prev_hi[di]
                plo = prev_lo[di]
                shi = hi_cur[b - 1]
                slo = lo_cur[b - 1]
                if dirv == 1:
                    level = slo if np.isfinite(slo) and slo > 0 else sw_lo
                    if np.isfinite(plo) and plo > 0 and plo < level:
                        level = plo
                else:
                    level = shi if np.isfinite(shi) and shi > 0 else sw_hi
                    if np.isfinite(phi) and phi > 0 and phi > level:
                        level = phi
            else:
                phi = prev_hi[di]
                plo = prev_lo[di]
                shi = hi_cur[b - 1]
                slo = lo_cur[b - 1]
                if dirv == 1:
                    level = sw_lo
                    if np.isfinite(slo) and slo > 0 and slo < level:
                        level = slo
                    if np.isfinite(plo) and plo > 0 and plo < level:
                        level = plo
                else:
                    level = sw_hi
                    if np.isfinite(shi) and shi > 0 and shi > level:
                        level = shi
                    if np.isfinite(phi) and phi > 0 and phi > level:
                        level = phi
            if not np.isfinite(level) or level <= 0.0:
                continue
            # takeout within the N-bar window, close back inside at b (first close back)
            if dirv == 1:
                ext = l[b - sweep_window + 1]
                for j in range(b - sweep_window + 2, b + 1):
                    if l[j] < ext:
                        ext = l[j]
                closed_back = ext < level and c[b] > level and (b == 0 or c[b - 1] <= level)
            else:
                ext = h[b - sweep_window + 1]
                for j in range(b - sweep_window + 2, b + 1):
                    if h[j] > ext:
                        ext = h[j]
                closed_back = ext > level and c[b] < level and (b == 0 or c[b - 1] >= level)
            if not closed_back:
                continue
            sweep_bar = b
            sweep_ext = ext
            inval_px = sweep_ext + 0.25 * a if dirv == -1 else sweep_ext - 0.25 * a
            if stage == 0:
                # market reversal entry at next bar open
                if nset < cap:
                    s_dir[nset] = dirv
                    s_ready_ts[nset] = ts[sweep_bar] + tf_ms
                    s_deadline_ts[nset] = ts[sweep_bar] + tf_ms
                    s_day_idx[nset] = di
                    s_zone_lo[nset] = 0.0; s_zone_hi[nset] = 0.0
                    s_gap_lo[nset] = 0.0; s_gap_hi[nset] = 0.0
                    s_sweep_ext[nset] = sweep_ext; s_atr_sweep[nset] = a
                    s_inval_px[nset] = inval_px; s_bos_ts[nset] = ts[sweep_bar]
                    s_stage[nset] = stage
                    nset += 1
                emitted = True
                next_b = sweep_bar
                continue
            # BOS: close beyond last opposing swing point before the sweep
            if dirv == 1:
                opp = h[sweep_bar - sweep_len]
                for j in range(sweep_bar - sweep_len + 1, sweep_bar):
                    if h[j] > opp:
                        opp = h[j]
            else:
                opp = l[sweep_bar - sweep_len]
                for j in range(sweep_bar - sweep_len + 1, sweep_bar):
                    if l[j] < opp:
                        opp = l[j]
            bos_bar = -1
            bos_ext = sweep_ext
            kmax = sweep_bar + bos_max
            if kmax >= de:
                kmax = de - 1
            for k in range(sweep_bar + 1, kmax + 1):
                if dirv == 1:
                    if c[k] < inval_px:
                        break
                    if h[k] > bos_ext:
                        bos_ext = h[k]
                    if c[k] > opp:
                        bos_bar = k
                        break
                else:
                    if c[k] > inval_px:
                        break
                    if l[k] < bos_ext:
                        bos_ext = l[k]
                    if c[k] < opp:
                        bos_bar = k
                        break
            if bos_bar < 0:
                continue
            if stage == 1:
                if nset < cap:
                    s_dir[nset] = dirv
                    s_ready_ts[nset] = ts[bos_bar] + tf_ms
                    s_deadline_ts[nset] = ts[bos_bar] + tf_ms
                    s_day_idx[nset] = di
                    s_zone_lo[nset] = 0.0; s_zone_hi[nset] = 0.0
                    s_gap_lo[nset] = 0.0; s_gap_hi[nset] = 0.0
                    s_sweep_ext[nset] = sweep_ext; s_atr_sweep[nset] = a
                    s_inval_px[nset] = inval_px; s_bos_ts[nset] = ts[bos_bar]
                    s_stage[nset] = stage
                    nset += 1
                emitted = True
                next_b = bos_bar
                continue
            # FVG after BOS and Fib golden pocket of impulse leg
            if dirv == 1:
                rng_imp = bos_ext - sweep_ext
            else:
                rng_imp = sweep_ext - bos_ext
            if rng_imp <= 0.0:
                continue
            fmax = bos_bar + fvg_max
            if fmax >= de:
                fmax = de - 1
            found_fvg = False
            f = bos_bar + 1
            while f <= fmax:
                if f < 2:
                    f += 1
                    continue
                if dirv == 1:
                    bear_gap = h[f - 2] < l[f]
                    gap_lo = h[f - 2] if bear_gap else 0.0
                    gap_hi = l[f] if bear_gap else 0.0
                else:
                    bear_gap = l[f - 2] > h[f]
                    gap_lo = h[f] if bear_gap else 0.0
                    gap_hi = l[f - 2] if bear_gap else 0.0
                if not bear_gap:
                    f += 1
                    continue
                if stage == 2:
                    zlo = gap_lo
                    zhi = gap_hi
                    okz = zhi > zlo
                else:
                    if dirv == 1:
                        fib_lo = bos_ext - fib_hi_r * rng_imp
                        fib_hi = bos_ext - fib_lo_r * rng_imp
                    else:
                        fib_lo = bos_ext + fib_lo_r * rng_imp
                        fib_hi = bos_ext + fib_hi_r * rng_imp
                    zlo = gap_lo if gap_lo > fib_lo else fib_lo
                    zhi = gap_hi if gap_hi < fib_hi else fib_hi
                    okz = zhi > zlo
                if not okz:
                    f += 1
                    continue
                if nset < cap:
                    s_dir[nset] = dirv
                    s_ready_ts[nset] = ts[f] + tf_ms
                    vend = f + retest_max
                    if vend >= de:
                        vend = de - 1
                    s_deadline_ts[nset] = ts[vend] + tf_ms
                    s_day_idx[nset] = di
                    s_zone_lo[nset] = zlo; s_zone_hi[nset] = zhi
                    s_gap_lo[nset] = gap_lo; s_gap_hi[nset] = gap_hi
                    s_sweep_ext[nset] = sweep_ext; s_atr_sweep[nset] = a
                    s_inval_px[nset] = inval_px; s_bos_ts[nset] = ts[bos_bar]
                    s_stage[nset] = stage
                    nset += 1
                found_fvg = True
                next_b = f
                break
            if found_fvg:
                emitted = True
        if emitted:
            b = next_b + 1
        else:
            b += 1
    return nset


@njit(cache=True)
def filter_ok(filter_mode, dirv, e, c, l, h, vwap, hi_cur, lo_cur, prev_hi, prev_lo,
              atr, utc_min, sess_london, sess_ny_open, sess_ny_pm, own_sess, weekend_ok,
              atr_ratio, prev_d_open, prev_d_close, prev_d_atr, round_step):
    # The crypto weekend rule (no Saturday/Sunday UTC) is always enforced.
    if not weekend_ok[e]:
        return False
    if filter_mode == 0:
        return True
    if filter_mode == 1:
        if not np.isfinite(vwap[e]):
            return False
        return (c[e] > vwap[e]) if dirv == 1 else (c[e] < vwap[e])
    if filter_mode == 2:
        a = atr[e]
        if not np.isfinite(a) or a <= 0:
            return False
        tol = 0.5 * a
        px = c[e]
        if dirv == 1:
            near = False
            if np.isfinite(lo_cur[e]) and l[e] <= lo_cur[e] + tol:
                near = True
            if np.isfinite(prev_lo[e]) and l[e] <= prev_lo[e] + tol:
                near = True
            if np.isfinite(vwap[e]) and abs(l[e] - vwap[e]) <= tol:
                near = True
            if round_step > 0:
                rr = abs(px / round_step - np.round(px / round_step)) * round_step
                if rr <= tol:
                    near = True
            return near
        else:
            near = False
            if np.isfinite(hi_cur[e]) and h[e] >= hi_cur[e] - tol:
                near = True
            if np.isfinite(prev_hi[e]) and h[e] >= prev_hi[e] - tol:
                near = True
            if np.isfinite(vwap[e]) and abs(h[e] - vwap[e]) <= tol:
                near = True
            if round_step > 0:
                rr = abs(px / round_step - np.round(px / round_step)) * round_step
                if rr <= tol:
                    near = True
            return near
    if filter_mode == 3:
        po = prev_d_open[e]; pc = prev_d_close[e]
        if not np.isfinite(po) or not np.isfinite(pc) or po <= 0:
            return False
        return (pc > po) if dirv == 1 else (pc < po)
    if filter_mode == 4:
        po = prev_d_open[e]; pc = prev_d_close[e]; pa = prev_d_atr[e]
        if not np.isfinite(po) or not np.isfinite(pc) or not np.isfinite(pa) or pa <= 0:
            return False
        return abs(pc - po) >= 0.35 * pa
    if filter_mode == 5:
        return bool(sess_london[e])
    if filter_mode == 6:
        return bool(sess_ny_open[e])
    if filter_mode == 7:
        return bool(sess_ny_pm[e])
    if filter_mode == 8:
        return bool(own_sess[e])
    if filter_mode == 9:
        ar = atr_ratio[e]
        return np.isfinite(ar) and ar >= 0.7 and ar <= 1.6
    if filter_mode == 10:
        if not np.isfinite(hi_cur[e]) or not np.isfinite(lo_cur[e]) or hi_cur[e] <= lo_cur[e]:
            return False
        pos = (c[e] - lo_cur[e]) / (hi_cur[e] - lo_cur[e])
        return (pos <= 0.45) if dirv == 1 else (pos >= 0.55)
    if filter_mode == 11:
        if dirv == 1:
            return np.isfinite(prev_lo[e]) and l[e] <= prev_lo[e]
        return np.isfinite(prev_hi[e]) and h[e] >= prev_hi[e]
    if filter_mode == 12:
        return bool(weekend_ok[e])
    return True


@njit(cache=True)
def simulate_entry(o, h, l, c, ts, day_idx, day_start, day_end, atr, atr_ratio,
                   vwap, hi_cur, lo_cur, prev_hi, prev_lo, prev_d_open, prev_d_close, prev_d_atr,
                   utc_min, sess_london, sess_ny_open, sess_ny_pm, own_sess, weekend_ok,
                   round_step, spread, comm, lot, lev, swap,
                   s_dir, s_ready_ts, s_deadline_ts, s_day_idx,
                   s_zone_lo, s_zone_hi, s_gap_lo, s_gap_hi, s_sweep_ext, s_atr_sweep,
                   s_inval_px, s_stage, nset,
                   stop_mode, exit_mode, dir_code, filter_mode, atr_mult,
                   out_ent, out_ext, out_dir, out_r, out_day):
    n = len(c)
    cap = len(out_ent)
    ntr = 0
    last_exit = -1
    for si in range(nset):
        dirv = int(s_dir[si])
        if dir_code == 1 and dirv != 1:
            continue
        if dir_code == 2 and dirv != -1:
            continue
        stg = int(s_stage[si])
        di = int(s_day_idx[si])
        if di < 0 or di >= len(day_start):
            continue
        ds = int(day_start[di]); de = int(day_end[di])
        ready = int(s_ready_ts[si])
        deadline = int(s_deadline_ts[si])
        # first entry bar at/after the setup's ready close timestamp
        e = np.searchsorted(ts, ready, side="left")
        if e < ds:
            e = ds
        if e >= de - 1:
            continue
        trig_bar = -1
        if stg <= 1:
            trig_bar = e
            if ts[trig_bar] > ready + 86400000:
                continue
        else:
            zlo = s_zone_lo[si]; zhi = s_zone_hi[si]
            inval = s_inval_px[si]
            while e < de - 1 and ts[e] <= deadline:
                # invalidation before retest: structure back beyond sweep extreme
                if dirv == 1:
                    if l[e] < inval:
                        break
                    touch = (l[e] <= zhi and h[e] >= zlo)
                else:
                    if h[e] > inval:
                        break
                    touch = (h[e] >= zlo and l[e] <= zhi)
                if touch:
                    if filter_ok(filter_mode, dirv, e, c, l, h, vwap, hi_cur, lo_cur,
                                 prev_hi, prev_lo, atr, utc_min, sess_london, sess_ny_open,
                                 sess_ny_pm, own_sess, weekend_ok, atr_ratio,
                                 prev_d_open, prev_d_close, prev_d_atr, round_step):
                        trig_bar = e
                    break
                e += 1
            if trig_bar < 0:
                continue
        if stg <= 1:
            fsig = trig_bar - 1 if trig_bar > 0 else 0
            if not filter_ok(filter_mode, dirv, fsig, c, l, h, vwap, hi_cur, lo_cur,
                             prev_hi, prev_lo, atr, utc_min, sess_london, sess_ny_open,
                             sess_ny_pm, own_sess, weekend_ok, atr_ratio,
                             prev_d_open, prev_d_close, prev_d_atr, round_step):
                continue
            # market entry at the open of the bar after the signal close
            eb = trig_bar
        else:
            # entry at the open of the bar after the retest bar close
            eb = trig_bar + 1
        if eb >= de or eb >= n:
            continue
        if int(day_idx[eb]) != di:
            continue
        if int(ts[eb]) < last_exit:
            continue
        entry = o[eb] + dirv * spread * 0.5
        if stop_mode == 0:
            if dirv == 1:
                stop = s_sweep_ext[si] - 0.05 * s_atr_sweep[si]
            else:
                stop = s_sweep_ext[si] + 0.05 * s_atr_sweep[si]
        else:
            ae = atr[eb]
            if not np.isfinite(ae) or ae <= 0:
                continue
            stop = entry - dirv * atr_mult * ae
        dist = (entry - stop) if dirv == 1 else (stop - entry)
        if dist < spread:
            dist = spread
        if dist <= 1e-12:
            continue
        units = RISK_BUDGET / dist
        if lev > 0.0:
            capu = INITIAL_EQUITY * lev / max(entry, 1e-12)
            if units > capu:
                units = capu
        if units <= 0.0:
            continue
        pnl = -(spread * 0.5 * units + units * comm * 0.5)
        # fixed RR target modes 0..3
        target = entry + dirv * (dist * (1.0 if exit_mode == 0 else (1.5 if exit_mode == 1 else (2.0 if exit_mode == 2 else 3.0)))) if exit_mode <= 3 else entry
        highest = entry; lowest = entry
        last_day = di
        xb = -1; xpx = entry
        i = eb + 1
        while i < de:
            if int(day_idx[i]) > last_day:
                pnl -= units * entry * swap * (int(day_idx[i]) - last_day)
                last_day = int(day_idx[i])
            if exit_mode == 4 and i - 1 >= eb:
                if dirv == 1:
                    if h[i - 1] > highest:
                        highest = h[i - 1]
                    tr_stop = highest - 2.0 * atr[i - 1]
                    if tr_stop > stop:
                        stop = tr_stop
                else:
                    if l[i - 1] < lowest:
                        lowest = l[i - 1]
                    tr_stop = lowest + 2.0 * atr[i - 1]
                    if tr_stop < stop:
                        stop = tr_stop
            if dirv == 1:
                if l[i] <= stop:
                    xb = i
                    xpx = stop if o[i] >= stop else o[i]
                    break
                if exit_mode <= 3 and h[i] >= target:
                    xb = i
                    xpx = target
                    break
            else:
                if h[i] >= stop:
                    xb = i
                    xpx = stop if o[i] <= stop else o[i]
                    break
                if exit_mode <= 3 and l[i] <= target:
                    xb = i
                    xpx = target
                    break
            if exit_mode == 5 and (i - eb) >= 16:
                xb = i
                xpx = c[i]
                break
            i += 1
        if xb < 0:
            xb = de - 1
            xpx = c[xb]
        pnl += dirv * (xpx - entry) * units
        pnl -= spread * 0.5 * units + units * comm * 0.5
        if ntr < cap:
            out_ent[ntr] = ts[eb]
            out_ext[ntr] = ts[xb]
            out_dir[ntr] = dirv
            rv = pnl / RISK_BUDGET
            if rv > 8.0:
                rv = 8.0
            elif rv < -8.0:
                rv = -8.0
            out_r[ntr] = rv
            out_day[ntr] = di
        ntr += 1
        last_exit = int(ts[xb])
    return ntr


# ---------------------------------------------------------------------------
# Config runner and metrics
# ---------------------------------------------------------------------------

def _costs(symbol: str, cost_mult: float = 1.0):
    spec = SE.BY_SYMBOL[symbol]
    spread = float(spec["spread"])
    lot = float(spec.get("lot_size") or 0.0)
    comm = (float(spec.get("commission_rt", 0.0)) / lot) if lot > 0 else 0.0
    lev = float(spec.get("leverage") or 0.0)
    return spread * cost_mult, comm * cost_mult, lot, lev, SWAP * cost_mult


def run_config(struct_cell: Dict[str, object], entry_cell: Dict[str, object],
               cfg: Sequence[int], cost_mult: float = 1.0):
    stage = int(cfg[0])
    slen = SWEEP_LENS[int(cfg[1])]
    swin = SWEEP_WINDOWS[int(cfg[2])]
    bmax = BOS_MAX[int(cfg[3])]
    fmax = FVG_MAX[int(cfg[4])]
    rmax = RETEST_MAX[int(cfg[5])]
    flo = FIB_LO[int(cfg[6])]
    fhi = FIB_HI[int(cfg[6])]
    stop_mode = int(cfg[7])
    exit_mode = int(cfg[8])
    dir_code = int(cfg[9])
    level_mode = int(cfg[10])
    filter_mode = int(cfg[11])
    sym = str(entry_cell.get("symbol", struct_cell.get("symbol", "")))
    if not sym:
        sym = str(entry_cell["sym"]["symbol"])
    spread, comm, lot, lev, swap = _costs(sym, cost_mult)
    ds = struct_cell
    de = entry_cell
    ns = len(ds["close"])
    cap = max(64, ns // 8 + 64)
    s_dir = np.zeros(cap, dtype=np.int8)
    s_ready = np.zeros(cap, dtype=np.int64)
    s_dead = np.zeros(cap, dtype=np.int64)
    s_day = np.zeros(cap, dtype=np.int64)
    s_zlo = np.zeros(cap, dtype=np.float64)
    s_zhi = np.zeros(cap, dtype=np.float64)
    s_glo = np.zeros(cap, dtype=np.float64)
    s_ghi = np.zeros(cap, dtype=np.float64)
    s_sext = np.zeros(cap, dtype=np.float64)
    s_asext = np.zeros(cap, dtype=np.float64)
    s_inval = np.zeros(cap, dtype=np.float64)
    s_bos = np.zeros(cap, dtype=np.int64)
    s_stage = np.zeros(cap, dtype=np.int8)
    tf_ms = int(ds["tf_min"]) * 60000
    nset = detect_setups(
        np.ascontiguousarray(ds["open"], dtype=np.float64),
        np.ascontiguousarray(ds["high"], dtype=np.float64),
        np.ascontiguousarray(ds["low"], dtype=np.float64),
        np.ascontiguousarray(ds["close"], dtype=np.float64),
        np.ascontiguousarray(ds["ts"], dtype=np.int64),
        np.ascontiguousarray(ds["day_idx"], dtype=np.int64),
        np.ascontiguousarray(ds["day_start"], dtype=np.int64),
        np.ascontiguousarray(ds["day_end"], dtype=np.int64),
        np.ascontiguousarray(ds["hi_cur"], dtype=np.float64),
        np.ascontiguousarray(ds["lo_cur"], dtype=np.float64),
        np.ascontiguousarray(ds["prev_day_hi"], dtype=np.float64),
        np.ascontiguousarray(ds["prev_day_lo"], dtype=np.float64),
        np.ascontiguousarray(ds["atr"], dtype=np.float64),
        np.int64(tf_ms),
        np.int64(stage), np.int64(slen), np.int64(swin), np.int64(bmax),
        np.int64(fmax), np.int64(rmax), np.float64(flo), np.float64(fhi),
        np.int64(level_mode),
        s_dir, s_ready, s_dead, s_day, s_zlo, s_zhi, s_glo, s_ghi, s_sext,
        s_asext, s_inval, s_bos, s_stage)
    if nset == 0:
        return dict(entry_ts=np.zeros(0, np.int64), exit_ts=np.zeros(0, np.int64),
                    dir=np.zeros(0, np.int8), r=np.zeros(0, np.float64),
                    day_idx=np.zeros(0, np.int64), nset=0,
                    setups=0)
    ne = len(de["close"])
    cap2 = max(64, ne // 4 + 64)
    oe = np.zeros(cap2, dtype=np.int64)
    ox = np.zeros(cap2, dtype=np.int64)
    od = np.zeros(cap2, dtype=np.int8)
    orr = np.zeros(cap2, dtype=np.float64)
    oday = np.zeros(cap2, dtype=np.int64)
    atr_mult = STOP_ATR[stop_mode] if stop_mode > 0 else 0.0
    ntr = simulate_entry(
        np.ascontiguousarray(de["open"], dtype=np.float64),
        np.ascontiguousarray(de["high"], dtype=np.float64),
        np.ascontiguousarray(de["low"], dtype=np.float64),
        np.ascontiguousarray(de["close"], dtype=np.float64),
        np.ascontiguousarray(de["ts"], dtype=np.int64),
        np.ascontiguousarray(de["day_idx"], dtype=np.int64),
        np.ascontiguousarray(de["day_start"], dtype=np.int64),
        np.ascontiguousarray(de["day_end"], dtype=np.int64),
        np.ascontiguousarray(de["atr"], dtype=np.float64),
        np.ascontiguousarray(de["atr_ratio"], dtype=np.float64),
        np.ascontiguousarray(de["vwap"], dtype=np.float64),
        np.ascontiguousarray(de["hi_cur"], dtype=np.float64),
        np.ascontiguousarray(de["lo_cur"], dtype=np.float64),
        np.ascontiguousarray(de["prev_hi_bar"], dtype=np.float64),
        np.ascontiguousarray(de["prev_lo_bar"], dtype=np.float64),
        np.ascontiguousarray(de["prev_d_open"], dtype=np.float64),
        np.ascontiguousarray(de["prev_d_close"], dtype=np.float64),
        np.ascontiguousarray(de["prev_d_atr"], dtype=np.float64),
        np.ascontiguousarray(de["utc_min"], dtype=np.int64),
        np.ascontiguousarray(de["sess_london"], dtype=np.bool_),
        np.ascontiguousarray(de["sess_ny_open"], dtype=np.bool_),
        np.ascontiguousarray(de["sess_ny_pm"], dtype=np.bool_),
        np.ascontiguousarray(de["own_sess"], dtype=np.bool_),
        np.ascontiguousarray(de["weekend_ok"], dtype=np.bool_),
        np.float64(de["round_step"]),
        np.float64(spread), np.float64(comm), np.float64(lot), np.float64(lev), np.float64(swap),
        s_dir, s_ready, s_dead, s_day, s_zlo, s_zhi, s_glo, s_ghi, s_sext, s_asext,
        s_inval, s_stage, np.int64(nset),
        np.int64(stop_mode), np.int64(exit_mode), np.int64(dir_code), np.int64(filter_mode),
        np.float64(atr_mult), oe, ox, od, orr, oday)
    k = min(int(ntr), cap2)
    return dict(entry_ts=oe[:k], exit_ts=ox[:k], dir=od[:k], r=orr[:k],
                day_idx=oday[:k], nset=int(nset), setups=int(nset))


def make_stream(res: Dict[str, object], daily: Dict[str, object]) -> Dict[str, object]:
    if len(res["r"]) == 0:
        return dict(module="sbf", day_idx=np.zeros(0, np.int64), entry_ts=np.zeros(0, np.int64),
                    exit_ts=np.zeros(0, np.int64), dir=np.zeros(0, np.int64),
                    r=np.zeros(0, np.float64))
    order = np.argsort(np.asarray(res["entry_ts"], dtype=np.int64), kind="mergesort")
    return dict(module="sbf",
                day_idx=np.asarray(res["day_idx"], dtype=np.int64)[order],
                entry_ts=np.asarray(res["entry_ts"], dtype=np.int64)[order],
                exit_ts=np.asarray(res["exit_ts"], dtype=np.int64)[order],
                dir=np.asarray(res["dir"], dtype=np.int64)[order],
                r=np.asarray(res["r"], dtype=np.float64)[order])


def metrics_period(stream: Dict[str, object], daily: Dict[str, object],
                   d0: int, d1: int, pdays: int) -> Dict[str, float]:
    if len(stream["r"]) == 0:
        return dict(final_equity=INITIAL_EQUITY, net_pct=0.0, net_usd=0.0, trades=0,
                    wins=0, losses=0, win_rate=0.0, profit_factor=0.0, max_dd_pct=0.0,
                    max_daily_loss_pct=0.0, breach_days=0, avg_daily_usd=0.0, prop_pass=False)
    return R.simulate_single(stream, daily, d0, d1, pdays)


def trades_period(stream: Dict[str, object], daily: Dict[str, object],
                  d0: int, d1: int, pdays: int, collect: bool = False):
    elig = {"single": np.ones(len(stream["r"]), dtype=bool)}
    route = ["single", "single", "single", "single"]
    return R.simulate_route(route, {"single": stream}, elig, daily, d0, d1, pdays, collect=collect)
