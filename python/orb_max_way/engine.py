"""ORB "THE MAX WAY" (Trader Chef BDM, Instagram reel DhflFfyIFa3).

Buffy's precise version of the reel.  The reel is a slideshow with no numbers;
everything numeric below is a formalization choice and is listed in the report.

What the reel shows (slides, in order):
  1. Two ORB charts (SPX, NQ) with ORB high, Mid (dashed midline = 50% of the
     opening range) and ORB low.
  2. "LIKE SWIMMING WITH A WEIGHT ON YOUR LEG": SPX breaks up while NQ is red
     and below mid -> one index breaks, the other does not -> no trade.
  3. "THAT'S WHEN ORB WORKS": SPX and NQ both break ORB high, both tagged
     ORB BREAK.
  4. "NO STRATEGY WORKS BY ITSELF": ORB break is 1 of 5 boxes; other 4 =
     missing confluence.
  5. Checklist: SPX ORB BREAK / NQ ORB BREAK / NQ OVER THE MIDLINE / SPX IN AN
     UPTREND / THREE BARS ON BOTH.
  6. "NQ RECLAIMS THE MIDLINE" = 3 confluences; "5 LEVELS OF CONFLUENCE" = all
     5; "5, 6 levels / 5, 6 digits" -> stack more for more quality.

Formalization (Buffy):
  * Clock America/New_York (DST aware).  ORB window = first W minutes after
    09:30 ET, W in {5, 15, 30} (main 5).  ORB high/low = max/min of the 1m
    bars in [09:30, 09:30+W); Mid = (high+low)/2.  A day is valid when a
    09:30 ET bar exists and at least W-1 bars of the window exist.  Days
    without a 09:30 bar are skipped.  Session 09:30 ET .. flat 15:55 ET.
  * Signal timeframe tf in {1, 5} minutes.  Signal bars are blocks of tf
    minutes starting at 09:30 ET (k = 0 .. 385/tf - 1).  A tf bar is valid
    when all its 1m bars exist.  First signal bar k_min = W/tf.
  * Break modes: "touch" = stop order at ORB high/low (spread adjusted: long
    trigger when bid high >= ORB high - spread, fill max(ORB high - spread,
    bar open); short mirror) and "close" = tf bar closes strictly beyond the
    ORB level; entry at the open of the next 1m bar.
  * Confluences (long; short mirror):
      c1 SPX (traded leg) ORB break (break mode above)
      c2 NQ (NDXUSD) ORB break in the same tf bar, same break mode
      c3 NQ over the midline: NDX close of tf bar k-1 (last completed bar at
         the start of the signal bar) > NDX Mid
      c4 trend on SPX, three variants evaluated at the start of bar k (last
         completed information): above session VWAP (equal-weight typical
         price since 09:30, last completed 1m close > VWAP), or 5m EMA20
         (last completed 5m close > EMA20), or 5m EMA9 > EMA21
      c5 three bars on both: tf bars k-3, k-2, k-1 all closed above the ORB
         high on SPXUSD AND on NDXUSD
    Conditions c3, c4, c5 use only bars strictly before the signal bar k, so
    every condition is known before the signal bar.  c1, c2 use bar k.
  * Pair ablation modes on SPX+NQ: pure (c1 only), +c2, +c3, +c4, +c5,
    stack3 (c1,c2,c3), stack4 (+c4), stack5 (all 5).  Traded leg = SPXUSD
    (also tested with NDXUSD as the traded leg).
  * Single-symbol adapted version (11 symbols, gold first): c1 = own ORB
    break, "mid" = own close of bar k-1 beyond own Mid, trend = own trend,
    "three" = own three tf bars closing beyond own ORB level, optional
    "regime" = SPXUSD and NDXUSD jointly break their ORB in the same tf bar k
    and same direction.  Gold as third leg = regime on with own conditions.
  * Stops (long; short mirror): ORB low ("orb"), Mid ("mid"), 0.5R where
    R0 = entry - ORB low ("half_r"), 1m ATR14 at the entry bar ("atr14").
  * Targets: 1R, 1.5R, 2R, 3R, measured move (ORB range projected from the
    entry), trail after 1R (at +1R stop -> entry, then stop = max(entry,
    best high - 1R), ratchet on bar highs).  Flat 15:55 ET otherwise.
  * Max one trade per direction per day; no re-entry after a stop (variant
    "yes": one re-entry per direction per day at the next candidate bar).
  * Execution on 1m bars from the entry bar; stop wins intra-bar ties; gaps
    fill at the bar open; entry bar itself is checked conservatively.
  * Costs: repo convention (BE._costs): spread per round trip, 4.20 USD/lot
    RT commission on FX/metals, zero on indices/oil/crypto, 0.015%/night swap
    (intraday sessions never pay swap), leverage cap 100x (10x crypto).
  * R clipped to +/-8.  IS 2021-01-01..2024-06-30, OOS 2024-07-01..2025-12-30.
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo

import numpy as np
from numba import njit

THIS = Path(__file__).resolve()
ROOT = THIS.parents[2]
if str(ROOT / "python") not in sys.path:
    sys.path.insert(0, str(ROOT / "python"))

import orb_11sym_engine as ORB                        # noqa: E402
from sweep_bos_fvg_fib import engine as BE             # noqa: E402
from ict2024_ny_model import engine as ICT             # noqa: E402
from ig_reels_vwap import engine as VW                 # noqa: E402

NY = ZoneInfo("America/New_York")
U = 385                     # 09:30 .. 15:54 ET minutes (flat at 15:55 ET)
OPEN_ET = 570               # 09:30 ET
FLAT_ET = 955               # 15:55 ET
ORB_WINDOWS = [5, 15, 30]
TFS = [1, 5]
BRKS = ["touch", "close"]
STOPS = ["orb", "mid", "half_r", "atr14"]
TARGETS = ["1r", "1.5r", "2r", "3r", "mm", "trail1r"]
REENTRIES = ["no", "yes"]
TRENDS = ["vwap", "ema20_5m", "ema9_21_5m"]
TREND_ALL = TRENDS + ["off"]
PAIR_MODES = [  # (mode, level, conds, uses_trend)
    # level = confluences in the stack: 0 = pure ORB (c1 only); 1 = c1 + one box;
    # add_c2 (c1+c2, both indices break) is the 2-box stack; stack3..stack5 are cumulative.
    ("pure", 0, "", False),
    ("add_c2", 1, "c2", False),
    ("add_c3", 1, "c3", False),
    ("add_c4", 1, "c4", True),
    ("add_c5", 1, "c5", False),
    ("stack3", 3, "c2,c3", False),
    ("stack4", 4, "c2,c3,c4", True),
    ("stack5", 5, "c2,c3,c4,c5", True),
]
PAIR_MODE_MAP = {m[0]: m for m in PAIR_MODES}
MAX_CAND_PER_DAY = 60
REASON = {1: "STOP", 2: "TARGET", 3: "TRAIL_STOP", 4: "TIME_EXIT"}


def _costs(symbol: str):
    return BE._costs(symbol, 1.0)


def _epoch_day(s: str) -> int:
    return (dt.date.fromisoformat(str(s)) - dt.date(1970, 1, 1)).days


def _et_offset(utc_day_key: int, cache: Dict[int, int]) -> int:
    v = cache.get(utc_day_key)
    if v is None:
        day = dt.date(1970, 1, 1) + dt.timedelta(days=int(utc_day_key))
        noon = dt.datetime(day.year, day.month, day.day, 12, tzinfo=dt.timezone.utc)
        v = int(noon.astimezone(NY).utcoffset().total_seconds() // 60)
        cache[utc_day_key] = v
    return v


# ---------------------------------------------------------------------------
# Numba kernels
# ---------------------------------------------------------------------------

@njit(cache=True)
def sim_dir(c_day, c_u, c_fill, c_kind, c_ohi, c_olo, c_omid, c_atr,
            O, H, L, C, last_u, dirn, stop_mode, target_mode, reentry,
            spread, comm, lev):
    """Simulate one direction over the candidate list (sorted by day, k).

    stop_mode: 0 orb, 1 mid, 2 half_r, 3 atr14
    target_mode: 0 1r, 1 1.5r, 2 2r, 3 3r, 4 measured move, 5 trail after 1R
    """
    nc = len(c_day)
    cap = nc + 8
    t_day = np.zeros(cap, dtype=np.int64)
    t_uent = np.zeros(cap, dtype=np.int64)
    t_uexit = np.zeros(cap, dtype=np.int64)
    t_fill = np.zeros(cap, dtype=np.float64)
    t_xpx = np.zeros(cap, dtype=np.float64)
    t_r = np.zeros(cap, dtype=np.float64)
    t_reason = np.zeros(cap, dtype=np.int8)
    nt = 0
    i = 0
    while i < nc:
        d = c_day[i]
        ntr = 0
        last_exit = np.int64(-1)
        last_stop = False
        j = i
        while j < nc and c_day[j] == d:
            if ntr >= 2:
                j += 1
                continue
            u = c_u[j]
            take = False
            if ntr == 0:
                take = True
            elif reentry == 1 and ntr == 1 and last_stop and u > last_exit:
                take = True
            if not take:
                j += 1
                continue
            fill = c_fill[j]
            ohi = c_ohi[j]
            olo = c_olo[j]
            omid = c_omid[j]
            stop = np.nan
            if stop_mode == 0:
                stop = olo if dirn == 1 else ohi
            elif stop_mode == 1:
                stop = omid
            elif stop_mode == 2:
                r0 = (fill - olo) if dirn == 1 else (ohi - fill)
                if r0 > 0.0:
                    stop = fill - dirn * 0.5 * r0
            else:
                a = c_atr[j]
                if np.isfinite(a) and a > 0.0:
                    stop = fill - dirn * a
            valid = np.isfinite(stop)
            if valid:
                if dirn == 1 and stop >= fill:
                    valid = False
                if dirn == -1 and stop <= fill:
                    valid = False
            if not valid:
                j += 1
                continue
            runit = abs(fill - stop)
            tgt = np.nan
            if target_mode == 0:
                tgt = fill + dirn * 1.0 * runit
            elif target_mode == 1:
                tgt = fill + dirn * 1.5 * runit
            elif target_mode == 2:
                tgt = fill + dirn * 2.0 * runit
            elif target_mode == 3:
                tgt = fill + dirn * 3.0 * runit
            elif target_mode == 4:
                tgt = fill + dirn * (ohi - olo)
            stop_cur = stop
            armed = False
            xpx = np.nan
            exit_u = np.int64(-1)
            reason = 0
            lu = last_u[d]
            m = u
            while m <= lu:
                op = O[d, m]
                if not np.isfinite(op):
                    m += 1
                    continue
                hi = H[d, m]
                lo = L[d, m]
                if dirn == 1:
                    if op <= stop_cur:
                        xpx = op
                        exit_u = m
                        reason = 3 if (target_mode == 5 and armed) else 1
                        break
                    if target_mode != 5:
                        if op >= tgt:
                            xpx = op
                            exit_u = m
                            reason = 2
                            break
                    if lo <= stop_cur:
                        xpx = stop_cur
                        exit_u = m
                        reason = 3 if (target_mode == 5 and armed) else 1
                        break
                    if target_mode != 5:
                        if hi >= tgt:
                            xpx = tgt
                            exit_u = m
                            reason = 2
                            break
                    else:
                        if not armed and hi >= fill + runit:
                            armed = True
                        if armed:
                            ns = hi - runit
                            if ns < fill:
                                ns = fill
                            if ns > stop_cur:
                                stop_cur = ns
                else:
                    if op >= stop_cur:
                        xpx = op
                        exit_u = m
                        reason = 3 if (target_mode == 5 and armed) else 1
                        break
                    if target_mode != 5:
                        if op <= tgt:
                            xpx = op
                            exit_u = m
                            reason = 2
                            break
                    if hi >= stop_cur:
                        xpx = stop_cur
                        exit_u = m
                        reason = 3 if (target_mode == 5 and armed) else 1
                        break
                    if target_mode != 5:
                        if lo <= tgt:
                            xpx = tgt
                            exit_u = m
                            reason = 2
                            break
                    else:
                        if not armed and lo <= fill - runit:
                            armed = True
                        if armed:
                            ns = lo + runit
                            if ns > fill:
                                ns = fill
                            if ns < stop_cur:
                                stop_cur = ns
                m += 1
            if exit_u < 0:
                exit_u = lu
                xpx = C[d, lu]
                reason = 4
            gross = dirn * (xpx - fill)
            cost = spread + comm
            r = (gross - cost) / runit
            units = 1.0 / runit
            capu = lev * 10000.0 / fill
            if capu > 0.0 and units > capu:
                r *= capu / units
            if r > 8.0:
                r = 8.0
            elif r < -8.0:
                r = -8.0
            t_day[nt] = d
            t_uent[nt] = u
            t_uexit[nt] = exit_u
            t_fill[nt] = fill
            t_xpx[nt] = xpx
            t_r[nt] = r
            t_reason[nt] = reason
            nt += 1
            ntr += 1
            last_exit = exit_u
            last_stop = (reason == 1)
            j += 1
        i = j
    return (t_day[:nt], t_uent[:nt], t_uexit[:nt], t_fill[:nt], t_r[:nt],
            t_reason[:nt])


# ---------------------------------------------------------------------------
# Data preparation
# ---------------------------------------------------------------------------

def _ema(x: np.ndarray, period: int) -> np.ndarray:
    out = np.empty(len(x), dtype=np.float64)
    a = 2.0 / (period + 1.0)
    if len(x):
        out[0] = x[0]
        for i in range(1, len(x)):
            out[i] = a * x[i] + (1.0 - a) * out[i - 1]
    return out


def _tf_bars(O, H, L, C, tf):
    nd, UU = C.shape
    K = UU // tf
    o = O[:, :K * tf].reshape(nd, K, tf)
    h = H[:, :K * tf].reshape(nd, K, tf)
    lo = L[:, :K * tf].reshape(nd, K, tf)
    c = C[:, :K * tf].reshape(nd, K, tf)
    cnt = np.isfinite(c).sum(axis=2)
    ok = cnt == tf
    with np.errstate(all="ignore"):
        tH = np.where(ok, np.max(np.where(np.isfinite(h), h, -1e300), axis=2), np.nan)
        tL = np.where(ok, np.min(np.where(np.isfinite(lo), lo, 1e300), axis=2), np.nan)
        tC = np.where(ok, c[:, :, tf - 1], np.nan)
        tO = np.where(ok, o[:, :, 0], np.nan)
    return dict(K=K, O=tO, H=tH, L=tL, C=tC, ok=ok)


def build_ctx(symbol: str) -> Dict[str, object]:
    spec = ORB.BY_SYMBOL[symbol]
    path = ORB.DATA_DIR / f"{spec['file']}-m1-bid-2021-01-01-2025-12-31.csv"
    raw = ORB.load_raw_1m(path)
    ts = raw["ts"]
    # ET clock
    uic = ts // 86400000
    cache: Dict[int, int] = {}
    uniq, inv = np.unique(uic, return_inverse=True)
    offs = np.array([_et_offset(int(k), cache) for k in uniq], dtype=np.int64)
    off = offs[inv]
    et_abs = ts // 60000 + off
    dk = et_abs // 1440
    md = et_abs % 1440
    sel = (md >= OPEN_ET) & (md < FLAT_ET)
    idx_s = np.flatnonzero(sel)
    dk_s = dk[idx_s]
    u_s = (md[idx_s] - OPEN_ET).astype(np.int64)
    et_keys_all, first = np.unique(dk_s, return_index=True)
    # day valid: has the 09:30 ET bar (u == 0)
    has_open = np.zeros(len(et_keys_all), dtype=bool)
    has_open[(u_s[first] == 0)] = True
    # also require at least 30 bars in the session window
    cnt_all = np.bincount(np.searchsorted(et_keys_all, dk_s), minlength=len(et_keys_all))
    keep = has_open & (cnt_all >= 30)
    et_keys = et_keys_all[keep]
    nd = len(et_keys)
    d_id = np.searchsorted(et_keys, dk_s)
    inmask = keep[d_id] & (d_id >= 0)
    d_id = d_id[inmask]
    u_s = u_s[inmask]
    idx_s = idx_s[inmask]
    O = np.full((nd, U), np.nan)
    H = np.full((nd, U), np.nan)
    L = np.full((nd, U), np.nan)
    C = np.full((nd, U), np.nan)
    O[d_id, u_s] = raw["open"][idx_s]
    H[d_id, u_s] = raw["high"][idx_s]
    L[d_id, u_s] = raw["low"][idx_s]
    C[d_id, u_s] = raw["close"][idx_s]
    # ET offset per ET day (minutes; e.g. -300 EST, -240 EDT)
    off_d = np.zeros(nd, dtype=np.int64)
    for d in range(nd):
        j = first_in = np.searchsorted(d_id, d, side="left")
        off_d[d] = int(et_abs[idx_s[j]] - ts[idx_s[j]] // 60000)
    # last valid (finite) minute per day
    finite = np.isfinite(C)
    last_u = np.zeros(nd, dtype=np.int64)
    for d in range(nd):
        nz = np.flatnonzero(finite[d])
        last_u[d] = int(nz[-1]) if len(nz) else -1
    # ATR14 on 1m bars (Wilder), dense
    atr1 = VW.atr_wilder(raw["high"], raw["low"], raw["close"], 14)
    ATR = np.full((nd, U), np.nan)
    ATR[d_id, u_s] = atr1[idx_s]
    # session VWAP (equal-weight typical price since 09:30) and previous close
    TP = (H + L + C) / 3.0
    fin_tp = np.isfinite(TP)
    tp0 = np.where(fin_tp, TP, 0.0)
    cs = np.cumsum(tp0, axis=1)
    cn = np.cumsum(fin_tp.astype(np.float64), axis=1)
    VWP = np.full((nd, U), np.nan)
    VWP[:, 1:] = np.where(cn[:, :-1] > 0, cs[:, :-1] / np.maximum(cn[:, :-1], 1.0), np.nan)
    CP = np.full((nd, U), np.nan)
    CP[:, 1:] = C[:, :-1]
    # 5m EMAs on the continuous raw series
    b5 = ts // 300000
    u5, st5 = np.unique(b5, return_index=True)
    en5 = np.append(st5[1:], len(ts)) - 1
    c5 = raw["close"][en5].astype(np.float64)
    e9 = _ema(c5, 9)
    e20 = _ema(c5, 20)
    e21 = _ema(c5, 21)
    b0 = int(u5[0])
    nb = int(u5[-1]) - b0 + 1
    gE9 = np.full(nb, np.nan)
    gE20 = np.full(nb, np.nan)
    gE21 = np.full(nb, np.nan)
    gC5 = np.full(nb, np.nan)
    gE9[u5 - b0] = e9
    gE20[u5 - b0] = e20
    gE21[u5 - b0] = e21
    gC5[u5 - b0] = c5
    E9 = np.full((nd, U), np.nan)
    E20 = np.full((nd, U), np.nan)
    E21 = np.full((nd, U), np.nan)
    EC = np.full((nd, U), np.nan)
    uu = np.arange(U, dtype=np.int64)
    for d in range(nd):
        A = int(et_keys[d]) * 1440 + OPEN_ET + uu - int(off_d[d])      # UTC minute of bar start
        bl = A // 5 - 1
        ix = bl - b0
        ok = (ix >= 0) & (ix < nb)
        E9[d, ok] = gE9[ix[ok]]
        E20[d, ok] = gE20[ix[ok]]
        E21[d, ok] = gE21[ix[ok]]
        EC[d, ok] = gC5[ix[ok]]
    # TF bars
    TF = {}
    for tf in TFS:
        TF[tf] = _tf_bars(O, H, L, C, tf)
    # ORB levels per window
    orb = {}
    for W in ORB_WINDOWS:
        hw = H[:, :W]
        lw = L[:, :W]
        cntw = np.isfinite(hw).sum(axis=1)
        okw = np.isfinite(O[:, 0]) & (cntw >= W - 1)
        with np.errstate(all="ignore"):
            hi = np.where(okw, np.max(np.where(np.isfinite(hw), hw, -1e300), axis=1), np.nan)
            lo = np.where(okw, np.min(np.where(np.isfinite(lw), lw, 1e300), axis=1), np.nan)
        orb[W] = dict(hi=hi, lo=lo, mid=0.5 * (hi + lo), ok=okw)
    spread, comm, lot, lev, swap = _costs(symbol)
    return dict(symbol=symbol, spec=spec, ts=ts, et_keys=et_keys, off_d=off_d, nd=nd,
                O=O, H=H, L=L, C=C, ATR=ATR, VWP=VWP, CP=CP, EC=EC, E9=E9, E20=E20,
                E21=E21, last_u=last_u, TF=TF, orb=orb, spread=spread, comm=comm,
                lev=lev, swap=swap)


# ---------------------------------------------------------------------------
# Pair joint trigger (regime flag and pair reference)
# ---------------------------------------------------------------------------

def _align_days(a: Dict[str, object], b: Dict[str, object]):
    """Map a's ET days to b's day index (array of len a.nd, -1 when missing)."""
    j = np.searchsorted(b["et_keys"], a["et_keys"])
    j = np.clip(j, 0, b["nd"] - 1)
    ok = b["et_keys"][j] == a["et_keys"]
    return np.where(ok, j, -1).astype(np.int64)


def _break_mask(ctx, ref_idx, ref, orb_w, tf, brk, dirn, arr="traded"):
    """Boolean (nd, K) break mask on ctx (or ref) for one direction."""
    s = ctx["spread"]
    T = ctx["TF"][tf]
    ob = ctx["orb"][orb_w]
    if arr == "ref":
        if ref is None:
            return None
        T = ref["TF"][tf]
        ob = ref["orb"][orb_w]
        s = ref["spread"]
    if dirn == 1:
        base = (ob["hi"] - s)[:, None]
        if brk == "touch":
            m = T["H"] >= base
        else:
            m = T["C"] > base
    else:
        base = ob["lo"][:, None]
        if brk == "touch":
            m = T["L"] <= base
        else:
            m = T["C"] < base
    return m & np.isfinite(T["C"]) & ob["ok"][:, None]


def pair_joint(spx: Dict[str, object], ndx: Dict[str, object], orb_w: int, tf: int, brk: str):
    """First tf bar k (after the ORB window) where SPX AND NDX both break."""
    kmin = orb_w // tf
    K = spx["TF"][tf]["K"]
    j = _align_days(spx, ndx)
    okday = j >= 0
    js = np.where(okday, j, 0)
    out = {}
    for dirn, name in ((1, "up"), (-1, "dn")):
        ms = _break_mask(spx, None, None, orb_w, tf, brk, dirn)
        mn = _break_mask(ndx, None, None, orb_w, tf, brk, dirn)[js]
        both = ms & mn & okday[:, None]
        both[:, :kmin] = False
        any_ = both.any(axis=1)
        first = np.where(any_, both.argmax(axis=1), -1).astype(np.int16)
        out[name] = first
    return out


# ---------------------------------------------------------------------------
# Candidate detection (vectorized)
# ---------------------------------------------------------------------------

def _shift(a: np.ndarray, n: int) -> np.ndarray:
    out = np.full_like(a, np.nan)
    if n < a.shape[1]:
        out[:, n:] = a[:, :-n]
    return out


def detect(ctx: Dict[str, object], ref: Optional[Dict[str, object]], orb_w: int, tf: int,
           brk: str, use_c2: bool, use_c3: bool, use_c4: bool, use_c5: bool,
           use_regime: bool, trend: str, joint: Optional[Dict[str, np.ndarray]] = None):
    """Return candidate arrays for long and short for one condition set."""
    if ref is None:
        ref = ctx
    ref_idx = _align_days(ctx, ref)
    ok_ref = ref_idx >= 0
    ri = np.where(ok_ref, ref_idx, 0)
    T = ctx["TF"][tf]
    R = ref["TF"][tf]
    K = T["K"]
    kmin = orb_w // tf
    ob = ctx["orb"][orb_w]
    orb_r = ref["orb"][orb_w]
    nd = ctx["nd"]
    kk = np.arange(K)[None, :]
    day_ok = ob["ok"][:, None] & (kk >= kmin)
    out = {}
    for dirn, name in ((1, "long"), (-1, "short")):
        m = _break_mask(ctx, None, None, orb_w, tf, brk, dirn)
        if use_c2:
            mr = _break_mask(ref, None, None, orb_w, tf, brk, dirn)[ri]
            m = m & mr & ok_ref[:, None]
        if use_c3:
            rC = R["C"][ri]
            rmid = orb_r["mid"][ri]
            prev = _shift(rC, 1)
            if dirn == 1:
                c3 = prev > rmid[:, None]
            else:
                c3 = prev < rmid[:, None]
            m = m & c3
        if use_c4:
            kt = (np.arange(K) * tf)[None, :]
            if trend == "vwap":
                v = np.take_along_axis(ctx["VWP"], kt.repeat(nd, axis=0), axis=1)
                p = np.take_along_axis(ctx["CP"], kt.repeat(nd, axis=0), axis=1)
                c4 = (p > v) if dirn == 1 else (p < v)
            elif trend == "ema20_5m":
                v = np.take_along_axis(ctx["E20"], kt.repeat(nd, axis=0), axis=1)
                p = np.take_along_axis(ctx["EC"], kt.repeat(nd, axis=0), axis=1)
                c4 = (p > v) if dirn == 1 else (p < v)
            else:
                e9 = np.take_along_axis(ctx["E9"], kt.repeat(nd, axis=0), axis=1)
                e21 = np.take_along_axis(ctx["E21"], kt.repeat(nd, axis=0), axis=1)
                c4 = (e9 > e21) if dirn == 1 else (e9 < e21)
            m = m & c4
        if use_c5:
            if dirn == 1:
                lvl_t = ob["hi"][:, None]
                tC = T["C"]
                c5 = (_shift(tC, 1) > lvl_t) & (_shift(tC, 2) > lvl_t) & (_shift(tC, 3) > lvl_t)
                if use_c2:
                    rC = R["C"][ri]
                    lvl_r = orb_r["hi"][ri][:, None]
                    c5 = c5 & (_shift(rC, 1) > lvl_r) & (_shift(rC, 2) > lvl_r) & (_shift(rC, 3) > lvl_r)
            else:
                lvl_t = ob["lo"][:, None]
                tC = T["C"]
                c5 = (_shift(tC, 1) < lvl_t) & (_shift(tC, 2) < lvl_t) & (_shift(tC, 3) < lvl_t)
                if use_c2:
                    rC = R["C"][ri]
                    lvl_r = orb_r["lo"][ri][:, None]
                    c5 = c5 & (_shift(rC, 1) < lvl_r) & (_shift(rC, 2) < lvl_r) & (_shift(rC, 3) < lvl_r)
            m = m & c5
        if use_regime:
            if joint is None:
                m = m & False
            else:
                jk = joint["up" if dirn == 1 else "dn"][ri]
                cj = jk[:, None] == kk
                m = m & cj & ok_ref[:, None]
        m = m & day_ok & np.isfinite(T["C"])
        # keep at most MAX_CAND_PER_DAY per day
        cc = np.cumsum(m, axis=1)
        m = m & (cc <= MAX_CAND_PER_DAY)
        dk_, k_ = np.nonzero(m)
        n = len(dk_)
        if n == 0:
            z64 = np.zeros(0, dtype=np.int64)
            out[name] = dict(day=z64, u=z64, k=z64, fill=np.zeros(0), kind=np.zeros(0, np.int8),
                             ohi=np.zeros(0), olo=np.zeros(0), omid=np.zeros(0), atr=np.zeros(0))
            continue
        sh = ctx["spread"]
        if brk == "close":
            uent = ((k_ + 1) * tf).astype(np.int64)
            inb = uent < U
            fill = np.full(n, np.nan)
            fill[inb] = ctx["O"][dk_[inb], uent[inb]]
            keep = inb & np.isfinite(fill)
            kind = np.ones(n, dtype=np.int8)
        else:
            kind = np.ones(n, dtype=np.int8)
            uent = (k_ * tf).astype(np.int64)
            fill = np.full(n, np.nan)
            # first-touch bar per day (outside the ORB window only)
            mb = _break_mask(ctx, None, None, orb_w, tf, brk, dirn)
            mb[:, :kmin] = False
            anyb = mb.any(axis=1)
            ftk = np.where(anyb, mb.argmax(axis=1), -1)
            is_stop = k_ == ftk[dk_]
            if dirn == 1:
                H = ctx["H"]
                m1 = H >= (ob["hi"] - sh)[:, None]
                lvl = (ob["hi"] - sh)[dk_]
            else:
                L = ctx["L"]
                m1 = L <= ob["lo"][:, None]
                lvl = ob["lo"][dk_]
            # first hitting minute inside the tf block (block = k*tf .. k*tf+tf-1)
            mb3 = m1[:, :K * tf].reshape(nd, K, tf)
            hit = mb3.any(axis=2)
            first_min = mb3.argmax(axis=2)
            u_stop = (k_ * tf + first_min[dk_, k_]).astype(np.int64)
            ok_stop = hit[dk_, k_] & (u_stop < U)
            fs = np.isfinite(ctx["O"])
            fb3 = fs[:, :K * tf].reshape(nd, K, tf)
            fany = fb3.any(axis=2)
            fmin = fb3.argmax(axis=2)
            u_mkt = (k_ * tf + fmin[dk_, k_]).astype(np.int64)
            ok_mkt = fany[dk_, k_]
            uent = np.where(is_stop, u_stop, u_mkt).astype(np.int64)
            op = ctx["O"][dk_, np.clip(uent, 0, U - 1)]
            if dirn == 1:
                fill_stop = np.maximum(lvl, op)
            else:
                fill_stop = np.minimum(lvl, op)
            fill = np.where(is_stop, fill_stop, op)
            kind = np.where(is_stop, np.int8(0), np.int8(1))
            keep = np.where(is_stop, ok_stop, ok_mkt) & np.isfinite(fill) & (uent < U)
        dk_ = dk_[keep]
        k_ = k_[keep]
        uent = uent[keep].astype(np.int64)
        fill = fill[keep]
        kind = kind[keep]
        ohi = ob["hi"][dk_]
        olo = ob["lo"][dk_]
        omid = ob["mid"][dk_]
        atr = ctx["ATR"][dk_, uent]
        out[name] = dict(day=dk_.astype(np.int64), u=uent, k=k_.astype(np.int64), fill=fill,
                         kind=kind, ohi=ohi, olo=olo, omid=omid, atr=atr)
    return out


def _entry_ts(ctx, day, u):
    return ((ctx["et_keys"][day] * 1440 + OPEN_ET + u - ctx["off_d"][day]) * 60000).astype(np.int64)


def simulate(ctx: Dict[str, object], cand: Dict[str, np.ndarray], stop: str, target: str,
             reentry: str) -> dict:
    si = STOPS.index(stop)
    ti = TARGETS.index(target)
    re_ = 1 if reentry == "yes" else 0
    parts = []
    for name, dirn in (("long", 1), ("short", -1)):
        c = cand[name]
        if len(c["day"]) == 0:
            continue
        res = sim_dir(np.ascontiguousarray(c["day"]), np.ascontiguousarray(c["u"]),
                      np.ascontiguousarray(c["fill"]), np.ascontiguousarray(c["kind"]),
                      np.ascontiguousarray(c["ohi"]), np.ascontiguousarray(c["olo"]),
                      np.ascontiguousarray(c["omid"]), np.ascontiguousarray(c["atr"]),
                      np.ascontiguousarray(ctx["O"]), np.ascontiguousarray(ctx["H"]),
                      np.ascontiguousarray(ctx["L"]), np.ascontiguousarray(ctx["C"]),
                      np.ascontiguousarray(ctx["last_u"]), np.int64(dirn),
                      np.int64(si), np.int64(ti), np.int64(re_),
                      np.float64(ctx["spread"]), np.float64(ctx["comm"]),
                      np.float64(ctx["lev"]))
        day, ue, ux, fill, r, rsn = res
        if len(r) == 0:
            continue
        parts.append((day, ue, ux, fill, r, rsn, np.full(len(r), dirn, dtype=np.int8)))
    if not parts:
        z = np.zeros(0)
        return dict(r=np.zeros(0), entry_ts=np.zeros(0, np.int64), exit_ts=np.zeros(0, np.int64),
                    exit_date=[], dir=np.zeros(0, np.int8), entry_px=z, exit_px=z,
                    reason=np.zeros(0, np.int8), n_cand=int(sum(len(cand[k]["day"]) for k in cand)))
    day = np.concatenate([p[0] for p in parts])
    ue = np.concatenate([p[1] for p in parts])
    ux = np.concatenate([p[2] for p in parts])
    fill = np.concatenate([p[3] for p in parts])
    r = np.concatenate([p[4] for p in parts])
    rsn = np.concatenate([p[5] for p in parts])
    dr = np.concatenate([p[6] for p in parts])
    ets = _entry_ts(ctx, day, ue)
    xts = _entry_ts(ctx, day, ux + 1)
    ed = xts // 86400000
    exit_dates = [(dt.date(1970, 1, 1) + dt.timedelta(days=int(j))).isoformat() for j in ed]
    return dict(r=r, entry_ts=ets, exit_ts=xts, exit_date=exit_dates, dir=dr,
                entry_px=fill, exit_px=np.zeros(len(r)), reason=rsn,
                n_cand=int(sum(len(cand[k]["day"]) for k in cand)))
