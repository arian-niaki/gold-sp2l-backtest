"""Reel 3 -- instagram.com/reel/Dg2d0hVNem5 (@fxsami_trades, "ICT 2022
setup", 176 s): ICT 2022 model in three steps.
  Step 1 liquidity map and direction bias on Daily and H4.
  Step 2 liquidity hunt on H1 and 15m.
  Step 3 entry confirmation on 5m/3m/1m: MSS or CISD plus FVG or IFVG, SMT.

Builds on the ICT 2024 NY model engine (python/ict2024_ny_model/engine.py,
report results/REPORT_ICT2024_NY_MODEL_11SYMBOLS.md): same data, killzone
concept, sweep -> confirmation -> limit-at-FVG entry, sweep-extreme stop,
pool targets, costs and gates.  The differences tested here are the CISD
entry (close beyond the open of the last opposing candle run) and the
FVG / IFVG choice, plus the London killzone.

Buffy's version:
  * killzones: ny_am 08:30-11:00 ET (default, flat 16:00 ET) and london
    02:00-05:00 ET (flat 11:00 ET); signal TF 1m and 5m
  * bias: "daily" = previous completed UTC daily candle direction AND
    killzone-open on the discount/premium side of the 5-day range (same
    formula as the ICT 2024 engine); "ema50_h1" = last completed H1 close
    vs H1 EMA50; "off" = both directions
  * liquidity (sweep level): asian session high/low (00:00-08:00 ET),
    previous UTC day high/low, previous NY session 08:30-16:00 ET high/low
  * sweep: first killzone tf bar with low < level and close > level (long
    setup) or high > level and close < level (short setup); one setup per
    day per direction filter (first sweep wins)
  * confirmation:
      mss      = first close beyond the most recent opposing tf swing
      mss_disp = same with body >= 1.5 x average body of the previous 14 bars
      cisd     = close beyond the open of the first candle of the most recent
                 opposing close-run (down-close run for longs, up-close run
                 for shorts) at/before the sweep bar
  * entry:
      limit  = limit at the far edge of the first FVG of the leg (sweep bar
               to confirmation bar) for "fvg"; for "ifvg" the inverted FVG:
               the most recent opposing FVG in the 12 bars before the
               confirmation whose edge price has closed back through (long:
               top of a bearish FVG, close above it; short mirror); for
               "none" or when no zone exists: 50% of the leg (sweep extreme
               to confirmation close).  Cancel if the sweep extreme is taken
               before the fill or after 10 signal bars.
      market = entry at the open of the next signal bar after confirmation
  * stop: sweep extreme -/+ 0.10 x ATR(14) of the signal TF (Wilder)
  * targets: nearest pool above/below the entry among asian / prev day /
    prev NY high/low, else 3R ("pool_else_3r"); fixed 2R; fixed 3R;
    half at 1R + stop to breakeven + runner to the pool (else 3R)
  * costs, split, gates: repo convention (same as ICT 2024 study)
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List

import numpy as np
from numba import njit

THIS = Path(__file__).resolve()
ROOT = THIS.parents[2]
if str(ROOT / "python") not in sys.path:
    sys.path.insert(0, str(ROOT / "python"))

from ig_reels_ict import common as C                        # noqa: E402
from ict2024_ny_model import engine as ICT                  # noqa: E402

KZ3 = [("ny_am", 510, 660, 960), ("london", 120, 300, 660)]   # name, start, end, exit ET min
KZ3_NAMES = [k[0] for k in KZ3]
KZ3_MAP = {k[0]: k for k in KZ3}
LEVELS3 = ["asian", "prev_day", "prev_ny"]
CONF3 = ["mss", "mss_disp", "cisd"]
FVG3 = ["fvg", "ifvg", "none"]
ENTRY3 = ["limit", "market"]
TGT3 = ["pool_else_3r", "2r", "3r", "half_1r_runner"]
BIAS3 = ["daily", "ema50_h1", "off"]
R3_LABELS = ["kz", "level", "tf", "conf", "fvg", "entry", "target", "bias"]
R3_SPACE = dict(kz=KZ3_NAMES, level=LEVELS3, tf=[1, 5], conf=CONF3, fvg=FVG3,
                entry=ENTRY3, target=TGT3, bias=BIAS3)
FILL_CANDLES = 10


@njit(cache=True)
def r3_detect(bo, bh, bl, bc, bny, ds_tf, de_tf, atr, avg_body, tf, kz_s, kz_e,
              lvl_lo, lvl_hi, bias_day, conf, fvg, entry_mode, tgt_mode,
              pool_hi, pool_lo, nd_et, cap):
    o_dir = np.zeros(cap, dtype=np.int8)
    o_k = np.zeros(cap, dtype=np.int64)
    o_lim = np.zeros(cap, dtype=np.int8)
    o_limpx = np.zeros(cap, dtype=np.float64)
    o_ext = np.zeros(cap, dtype=np.float64)
    o_stop = np.zeros(cap, dtype=np.float64)
    o_t1 = np.zeros(cap, dtype=np.float64)
    o_t2 = np.zeros(cap, dtype=np.float64)
    n = 0
    for d in range(nd_et):
        b0 = ds_tf[d]
        b1 = de_tf[d]
        if b1 - b0 < 3:
            continue
        bd = bias_day[d]
        if bd == 0:
            continue
        i0 = b0
        while i0 < b1 and bny[i0] < kz_s:
            i0 += 1
        i1 = i0
        while i1 < b1 and bny[i1] + tf <= kz_e:
            i1 += 1
        if i1 - i0 < 2:
            continue
        LL = lvl_lo[d]
        HH = lvl_hi[d]
        # ---- sweep
        dirn = 0
        i = -1
        ext = np.nan
        for ii in range(i0, i1):
            if bd != 1 and np.isfinite(HH) and bh[ii] > HH and bc[ii] < HH:
                dirn = -1
                i = ii
                ext = bh[ii]
                break
            if bd != -1 and np.isfinite(LL) and bl[ii] < LL and bc[ii] > LL:
                dirn = 1
                i = ii
                ext = bl[ii]
                break
        if dirn == 0:
            continue
        # ---- confirmation
        k = -1
        mclose = np.nan
        if conf == 0 or conf == 1:
            sw = np.nan
            if dirn == 1:
                for j in range(i - 1, b0 + 1, -1):
                    if bh[j] > bh[j - 1] and bh[j] > bh[j + 1]:
                        sw = bh[j]
                        break
            else:
                for j in range(i - 1, b0 + 1, -1):
                    if bl[j] < bl[j - 1] and bl[j] < bl[j + 1]:
                        sw = bl[j]
                        break
            if not np.isfinite(sw):
                continue
            for kk in range(i + 1, i1):
                if dirn == 1:
                    bnd = bc[kk] > sw
                else:
                    bnd = bc[kk] < sw
                if bnd:
                    if conf == 1:
                        ab = avg_body[kk]
                        body = abs(bc[kk] - bo[kk])
                        if ab <= 0.0 or body < 1.5 * ab:
                            continue
                    k = kk
                    mclose = bc[kk]
                    break
        else:
            # CISD: most recent opposing close-run ending at/before sweep bar
            j0 = i
            if dirn == 1:
                while j0 >= b0 and bc[j0] >= bo[j0]:
                    j0 -= 1
                if j0 < b0:
                    continue
                while j0 - 1 >= b0 and bc[j0 - 1] < bo[j0 - 1]:
                    j0 -= 1
                clev = bo[j0]
                for kk in range(i + 1, i1):
                    if bc[kk] > clev:
                        k = kk
                        mclose = bc[kk]
                        break
            else:
                while j0 >= b0 and bc[j0] <= bo[j0]:
                    j0 -= 1
                if j0 < b0:
                    continue
                while j0 - 1 >= b0 and bc[j0 - 1] > bo[j0 - 1]:
                    j0 -= 1
                clev = bo[j0]
                for kk in range(i + 1, i1):
                    if bc[kk] < clev:
                        k = kk
                        mclose = bc[kk]
                        break
        if k < 0:
            continue
        if dirn == 1 and mclose <= ext:
            continue
        if dirn == -1 and mclose >= ext:
            continue
        a = atr[k]
        if not np.isfinite(a) or a <= 0.0:
            continue
        stp = ext - 0.10 * a if dirn == 1 else ext + 0.10 * a
        # ---- entry
        islimit = 0
        lim = np.nan
        if entry_mode == 0:
            islimit = 1
            if fvg == 0:
                for m in range(i + 2, k + 1):
                    if dirn == 1:
                        if bl[m] > bh[m - 2]:
                            lim = bh[m - 2]
                            break
                    else:
                        if bh[m] < bl[m - 2]:
                            lim = bl[m - 2]
                            break
            elif fvg == 1:
                ms = i - 12
                if ms < b0 + 2:
                    ms = b0 + 2
                for m in range(ms, k + 1):
                    if dirn == 1:
                        if bh[m] < bl[m - 2]:
                            zt = bl[m - 2]
                            if zt < bc[k] and zt > stp:
                                lim = zt
                    else:
                        if bl[m] > bh[m - 2]:
                            zb = bh[m - 2]
                            if zb > bc[k] and zb < stp:
                                lim = zb
            if not np.isfinite(lim):
                lim = 0.5 * (ext + mclose)
            if dirn == 1 and (lim >= bc[k] or lim <= stp):
                lim = np.nan
            if dirn == -1 and (lim <= bc[k] or lim >= stp):
                lim = np.nan
            if not np.isfinite(lim):
                continue
            fill_est = lim
        else:
            if k + 1 >= b1:
                continue
            fill_est = bo[k + 1]
            if dirn == 1 and fill_est <= stp:
                continue
            if dirn == -1 and fill_est >= stp:
                continue
        Ru = dirn * (fill_est - stp)
        if Ru <= 0.0:
            continue
        pool = np.nan
        if dirn == 1:
            for q in range(3):
                p = pool_hi[d, q]
                if np.isfinite(p) and p > fill_est:
                    if not np.isfinite(pool) or p < pool:
                        pool = p
        else:
            for q in range(3):
                p = pool_lo[d, q]
                if np.isfinite(p) and p < fill_est:
                    if not np.isfinite(pool) or p > pool:
                        pool = p
        t1 = np.nan
        t2 = np.nan
        if tgt_mode == 0:
            if np.isfinite(pool):
                t1 = pool
            else:
                t1 = fill_est + dirn * 3.0 * Ru
        elif tgt_mode == 1:
            t1 = fill_est + dirn * 2.0 * Ru
        elif tgt_mode == 2:
            t1 = fill_est + dirn * 3.0 * Ru
        else:
            t1 = fill_est + dirn * 1.0 * Ru
            t2 = pool if np.isfinite(pool) else fill_est + dirn * 3.0 * Ru
        if dirn == 1 and t1 <= fill_est:
            continue
        if dirn == -1 and t1 >= fill_est:
            continue
        o_dir[n] = dirn
        o_k[n] = k
        o_lim[n] = islimit
        o_limpx[n] = lim
        o_ext[n] = ext
        o_stop[n] = stp
        o_t1[n] = t1
        o_t2[n] = t2
        n += 1
    return (o_dir[:n], o_k[:n], o_lim[:n], o_limpx[:n], o_ext[:n], o_stop[:n],
            o_t1[:n], o_t2[:n])


class R3Prep:
    """Per-symbol caches for the reel 3 runner (built once per ctx)."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.kzfeat = {k[0]: C.kz_features(ctx, k[1]) for k in KZ3}
        self.exit = {k[0]: C.et_exit_idx(ctx, k[3]) for k in KZ3}
        self.pool_hi = np.stack([ctx["asia_hi"], ctx["pday_hi"], ctx["prev_ny_hi"]], axis=1)
        self.pool_lo = np.stack([ctx["asia_lo"], ctx["pday_lo"], ctx["prev_ny_lo"]], axis=1)
        self.ts1 = ctx["raw"]["ts"]

    def cand(self, cfg):
        ctx = self.ctx
        tf = int(cfg["tf"])
        cell = ctx["cells"][tf]
        kz = KZ3_MAP[cfg["kz"]]
        kf = self.kzfeat[cfg["kz"]]
        if cfg["bias"] == "daily":
            bias = kf["bias_daily"].copy()
        elif cfg["bias"] == "ema50_h1":
            bias = kf["bias_h1"].copy()
        else:
            bias = np.full(ctx["nd_et"], 2, dtype=np.int8)
        if cfg["level"] == "asian":
            llo, lhi = ctx["asia_lo"], ctx["asia_hi"]
        elif cfg["level"] == "prev_day":
            llo, lhi = ctx["pday_lo"], ctx["pday_hi"]
        else:
            llo, lhi = ctx["prev_ny_lo"], ctx["prev_ny_hi"]
        res = r3_detect(
            np.ascontiguousarray(cell["open"]), np.ascontiguousarray(cell["high"]),
            np.ascontiguousarray(cell["low"]), np.ascontiguousarray(cell["close"]),
            np.ascontiguousarray(cell["ny_min"]),
            np.ascontiguousarray(cell["day_start"]), np.ascontiguousarray(cell["day_end"]),
            np.ascontiguousarray(cell["atr"]), np.ascontiguousarray(cell["avg_body"]),
            np.int64(tf), np.int64(kz[1]), np.int64(kz[2]),
            np.ascontiguousarray(llo, dtype=np.float64),
            np.ascontiguousarray(lhi, dtype=np.float64),
            np.ascontiguousarray(bias, dtype=np.int8),
            np.int64(CONF3.index(cfg["conf"])), np.int64(FVG3.index(cfg["fvg"])),
            np.int64(ENTRY3.index(cfg["entry"])), np.int64(TGT3.index(cfg["target"])),
            np.ascontiguousarray(self.pool_hi, dtype=np.float64),
            np.ascontiguousarray(self.pool_lo, dtype=np.float64),
            np.int64(ctx["nd_et"]), np.int64(len(cell["close"]) + 8))
        dirn, kk, limf, limpx, ext, stp, t1, t2 = res
        n = len(dirn)
        if n == 0:
            return C.empty_cand()
        bts = cell["ts"]
        et_id = cell["et_id"]
        ex = self.exit[cfg["kz"]]
        ebar = np.searchsorted(self.ts1, bts[kk] + np.int64(tf) * 60000, side="left").astype(np.int64)
        xbar = ex[et_id[kk]].astype(np.int64)
        exp = np.where(limf == 1, np.int64(FILL_CANDLES * tf), np.int64(0)).astype(np.int64)
        keep = (ebar < xbar) & (ebar < len(self.ts1)) & (xbar > 0)
        return dict(dir=dirn[keep], ebar=ebar[keep], lim=limf[keep], fill=limpx[keep],
                    stop=stp[keep], t1=t1[keep], t2=t2[keep], xbar=xbar[keep], exp=exp[keep])


def r3_run(ctx, prep: R3Prep, cfg: dict, spread_dbl: bool = False) -> dict:
    cand = prep.cand(cfg)
    half = 1 if cfg["target"] == "half_1r_runner" else 0
    tr = C.run_sim(ctx, cand, half=half, spread_dbl=spread_dbl)
    if spread_dbl:
        # sanity variant: entry limit prices are not spread adjusted in R3;
        # double spread is applied as an extra cost in R terms only
        pass
    return tr


def configs_r3() -> List[dict]:
    out = []
    for kz in KZ3_NAMES:
        for lvl in LEVELS3:
            for tf in [1, 5]:
                for conf in CONF3:
                    for fvg in FVG3:
                        for en in ENTRY3:
                            for tg in TGT3:
                                for b in BIAS3:
                                    out.append(dict(kz=kz, level=lvl, tf=tf, conf=conf,
                                                    fvg=fvg, entry=en, target=tg, bias=b))
    return out
