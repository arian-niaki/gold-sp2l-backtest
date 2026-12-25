"""Rule-based desk primitives for the five agent-team study.

Shared infrastructure:
  - repo engine presets loaded from results/multiagent/_cache (orb, or_momentum,
    trend_pullback, fib_pullback, mean_reversion, btb_sp2l, snd), clipped at +/-8R.
  - discovery primitive engine (multiagent/discovery.py): trigger/context/
    location/volatility/stop/exit arrays and the base simulator.

New primitives added here (numba, ET session bars, signal on close of bar b,
entry at open of b+1, one position, 1% risk, half spread + commission, swap,
realized R clipped to +/-8R):
  7  ema_ribbon_pullback      TREND
  8  bollinger_reversion      MEAN_REVERSION
  9  atr_stretch_reversion    MEAN_REVERSION
 10  prior_day_break          BREAKOUT
 11  session_range_break      BREAKOUT
 12  sweep_bos                 PRICE_ACTION_SMC
 13  order_block_retest        PRICE_ACTION_SMC
 14  impulse_pullback          MOMENTUM
 15  atr_thrust                MOMENTUM
  loc index 4 = golden pocket 0.618-0.786 (PRICE_ACTION_SMC)
  vol index 3 = ATR expansion (BREAKOUT, MOMENTUM)
  exit mode 7 = reversion to SMA20 (MEAN_REVERSION)
"""
from __future__ import annotations

from itertools import product
from typing import Dict, List, Tuple

import numpy as np
from numba import njit

from multiagent import discovery as D
from multiagent.fib_module import _rsi

N_TRIG = 16
N_CTX = 4
N_LOC = 5
N_VOL = 4
TRIG_NAMES = D.TRIG + [
    "ema_ribbon_pullback", "bollinger_reversion", "atr_stretch_reversion",
    "prior_day_break", "session_range_break", "sweep_bos",
    "order_block_retest", "impulse_pullback", "atr_thrust",
]
CTX_NAMES = D.TREND
LOC_NAMES = D.LOC + ["golden_pocket"]
VOL_NAMES = D.VOL + ["atr_expansion"]
STOP_NAMES = D.STOP
EXIT_NAMES = D.EXIT + ["mean_reversion"]

TEAM_SPECS: Dict[str, dict] = {
    "TREND": dict(
        shared=[("trend_pullback", ["tp_base", "tp_wide", "tp_filtered"])],
        trig=[1, 7], ctx=[1, 2, 3], loc=[0, 1, 3], vol=[0, 1, 2],
        stop=[0, 1], exit=[3, 4, 5, 6], n_search=60, orient=1.0,
        session=(420, 1080), breakout=False,
        new=["ema_ribbon_pullback"],
    ),
    "MEAN_REVERSION": dict(
        shared=[("mean_reversion", ["mr_1p5", "mr_2p5"])],
        trig=[8, 9], ctx=[0, 2, 3], loc=[0, 1, 2, 3], vol=[0, 1, 2],
        stop=[0, 1], exit=[0, 1, 7, 4, 5], n_search=60, orient=-1.0,
        session=(0, 1440), breakout=False,
        new=["bollinger_reversion", "atr_stretch_reversion", "mean_reversion exit"],
    ),
    "BREAKOUT": dict(
        shared=[("orb", ["orb_base", "orb_tight", "orb_wide"]),
                ("or_momentum", ["orm_base", "orm_fast", "orm_slow"]),
                ("btb_sp2l", ["btb_3R", "btb_adx", "btb_1R"])],
        trig=[0, 10, 11], ctx=[0, 2, 3], loc=[0, 1, 2], vol=[0, 1, 2, 3],
        stop=[0, 1], exit=[1, 2, 3, 5, 6], n_search=70, orient=1.0,
        session=(420, 1080), breakout=True,
        new=["prior_day_break", "session_range_break", "atr_expansion"],
    ),
    "PRICE_ACTION_SMC": dict(
        shared=[("fib_pullback", ["fib_V1", "fib_V4"]),
                ("snd", ["snd_setforget", "snd_engulf", "snd_momentum"])],
        trig=[2, 3, 12, 13], ctx=[0, 1, 3], loc=[0, 1, 2, 4], vol=[0, 1, 2],
        stop=[0, 1], exit=[1, 2, 3, 4, 5, 6], n_search=70, orient=1.0,
        session=(420, 1080), breakout=False,
        new=["sweep_bos", "order_block_retest", "golden_pocket location"],
    ),
    "MOMENTUM": dict(
        shared=[("or_momentum", ["orm_base", "orm_fast", "orm_slow"]),
                ("snd", ["snd_momentum"])],
        trig=[6, 14, 15], ctx=[0, 1, 2, 3], loc=[0, 1, 2, 3], vol=[0, 1, 3],
        stop=[0, 1], exit=[0, 1, 2, 3, 4, 5, 6], n_search=70, orient=1.0,
        session=(420, 1080), breakout=False,
        new=["impulse_pullback", "atr_thrust", "atr_expansion"],
    ),
}
TEAM_NAMES = list(TEAM_SPECS)
assert len(TEAM_NAMES) == 5


def cfg_text(cfg) -> str:
    return (f"trigger={TRIG_NAMES[cfg[0]]};trend={CTX_NAMES[cfg[1]]};"
            f"location={LOC_NAMES[cfg[2]]};vol={VOL_NAMES[cfg[3]]};"
            f"stop={STOP_NAMES[cfg[4]]};exit={EXIT_NAMES[cfg[5]]}")


def team_grid(team: str) -> List[Tuple[int, int, int, int, int, int]]:
    sp = TEAM_SPECS[team]
    return list(product(sp["trig"], sp["ctx"], sp["loc"], sp["vol"], sp["stop"], sp["exit"]))


def neighbors(team: str, cfg) -> List[Tuple[int, int, int, int, int, int]]:
    sp = TEAM_SPECS[team]
    dims = [sp["trig"], sp["ctx"], sp["loc"], sp["vol"], sp["stop"], sp["exit"]]
    out = []
    for di, vals in enumerate(dims):
        for v in vals:
            if v != cfg[di]:
                nc = list(cfg)
                nc[di] = v
                out.append(tuple(nc))
    return out


@njit(cache=True)
def extra_prep(o, h, l, c, ema20, ema50, prev_hi, prev_lo, hi_cur, lo_cur, atr,
               trigL, trigS, locL, locS, volOK, mean20, rsi14):
    n = len(c)
    rsi14[:] = _rsi(c, 14)
    for b in range(60, n):
        a = atr[b]
        if a <= 0.0:
            continue
        s = 0.0
        s2 = 0.0
        for j in range(b - 19, b + 1):
            s += c[j]
            s2 += c[j] * c[j]
        ma = s / 20.0
        var = s2 / 20.0 - ma * ma
        if var < 0.0:
            var = 0.0
        sd = var ** 0.5
        mean20[b] = ma
        rr = rsi14[b]
        # 7 EMA ribbon pullback (trend continuation)
        if ema20[b] > ema50[b] and l[b] <= ema20[b] + 0.15 * a and c[b] > ema20[b] and c[b] > o[b]:
            trigL[7, b] = 1
        if ema20[b] < ema50[b] and h[b] >= ema20[b] - 0.15 * a and c[b] < ema20[b] and c[b] < o[b]:
            trigS[7, b] = 1
        # 8 Bollinger reversion
        if sd > 0.0 and c[b] < ma - 2.0 * sd and rr < 32.0:
            trigL[8, b] = 1
        if sd > 0.0 and c[b] > ma + 2.0 * sd and rr > 68.0:
            trigS[8, b] = 1
        # 9 ATR stretch reversion
        if c[b] < ma - 1.5 * a and rr < 35.0:
            trigL[9, b] = 1
        if c[b] > ma + 1.5 * a and rr > 65.0:
            trigS[9, b] = 1
        # 10 prior-day range break
        if c[b] > prev_hi[b] and c[b] > o[b]:
            trigL[10, b] = 1
        if c[b] < prev_lo[b] and c[b] < o[b]:
            trigS[10, b] = 1
        # 11 session range break
        if hi_cur[b - 1] > 0.0 and c[b] > hi_cur[b - 1] and c[b] > o[b]:
            trigL[11, b] = 1
        if lo_cur[b - 1] > 0.0 and c[b] < lo_cur[b - 1] and c[b] < o[b]:
            trigS[11, b] = 1
        # 12 sweep -> BOS
        old_lo = l[b - 12]
        old_hi = h[b - 12]
        for j in range(b - 11, b - 8):
            if l[j] < old_lo:
                old_lo = l[j]
            if h[j] > old_hi:
                old_hi = h[j]
        sw_lo = l[b - 8]
        sw_hi = h[b - 8]
        bos_hi = h[b - 5]
        bos_lo = l[b - 5]
        for j in range(b - 7, b):
            if l[j] < sw_lo:
                sw_lo = l[j]
            if h[j] > sw_hi:
                sw_hi = h[j]
        for j in range(b - 4, b):
            if h[j] > bos_hi:
                bos_hi = h[j]
            if l[j] < bos_lo:
                bos_lo = l[j]
        if sw_lo < old_lo and c[b] > bos_hi and c[b] > o[b]:
            trigL[12, b] = 1
        if sw_hi > old_hi and c[b] < bos_lo and c[b] < o[b]:
            trigS[12, b] = 1
        # 13 order-block retest
        if c[b - 1] > h[b - 2] and l[b] <= l[b - 2] and c[b] > l[b - 2] and c[b] > o[b]:
            trigL[13, b] = 1
        if c[b - 1] < l[b - 2] and h[b] >= h[b - 2] and c[b] < h[b - 2] and c[b] < o[b]:
            trigS[13, b] = 1
        # 14 impulse then pullback continuation
        if c[b - 1] - c[b - 4] > 1.5 * a and l[b] <= c[b - 1] - 0.2 * a and c[b] > o[b] and c[b] > c[b - 1]:
            trigL[14, b] = 1
        if c[b - 4] - c[b - 1] > 1.5 * a and h[b] >= c[b - 1] + 0.2 * a and c[b] < o[b] and c[b] < c[b - 1]:
            trigS[14, b] = 1
        # 15 ATR-normalised thrust
        body = c[b] - o[b]
        rng = h[b] - l[b]
        if body > 1.2 * a and rng > 1.6 * a:
            trigL[15, b] = 1
        if body < -1.2 * a and rng > 1.6 * a:
            trigS[15, b] = 1
        # location 4: golden pocket 0.618-0.786 of 30-bar swing
        hi = h[b - 29]
        lo = l[b - 29]
        for j in range(b - 28, b + 1):
            if h[j] > hi:
                hi = h[j]
            if l[j] < lo:
                lo = l[j]
        if hi > lo:
            rng30 = hi - lo
            retr_down = (hi - c[b]) / rng30
            retr_up = (c[b] - lo) / rng30
            if 0.618 <= retr_down <= 0.786:
                locL[4, b] = 1
            if 0.618 <= retr_up <= 0.786:
                locS[4, b] = 1
        # vol 3: ATR expansion
        s3 = 0.0
        for j in range(b - 19, b + 1):
            s3 += atr[j]
        if s3 > 0.0 and atr[b] > 1.2 * (s3 / 20.0):
            volOK[3, b] = 1
    return


@njit(cache=True)
def team_sim_nb(o, h, l, c, ts, day_start, day_end, day_idx_bar,
                spread, comm, lot, lev, atr, mean20,
                trigL, trigS, ctxL, ctxS, locL, locS, volOK, swingL, swingS,
                trig, ctx, loc, vol, stopmode, exitmode,
                out_ent, out_ext, out_dir, out_r, out_day):
    n = len(c)
    cap = len(out_ent)
    ntr = 0
    b = 60
    while b < n:
        di = day_idx_bar[b]
        de = day_end[di]
        eb = b + 1
        if eb >= de - 1 or eb >= n:
            b = eb
            continue
        is_long = trigL[trig, b] == 1 and ctxL[ctx, b] == 1 and locL[loc, b] == 1 and volOK[vol, b] == 1
        is_short = trigS[trig, b] == 1 and ctxS[ctx, b] == 1 and locS[loc, b] == 1 and volOK[vol, b] == 1
        if is_long and is_short:
            is_long = c[b] >= o[b]
            is_short = not is_long
        if not (is_long or is_short):
            b += 1
            continue
        dirv = 1 if is_long else -1
        entry = o[eb] + dirv * spread * 0.5
        if stopmode == 0:
            stop = swingL[b] if dirv == 1 else swingS[b]
        else:
            stop = entry - dirv * 1.5 * atr[b]
        dist = (entry - stop) if dirv == 1 else (stop - entry)
        if dist < spread:
            dist = spread
        if dist <= 1e-12:
            b = eb
            continue
        units = D.RISK_BUDGET / dist
        if lev > 0.0:
            capu = D.EQUITY * lev / max(entry, 1e-12)
            if units > capu:
                units = capu
        if units <= 0.0:
            b = eb
            continue
        pnl = -(spread * 0.5 * units + units * comm * 0.5)
        rr_tgt = 1.5
        if exitmode == 1:
            rr_tgt = 2.0
        elif exitmode == 2:
            rr_tgt = 3.0
        elif exitmode == 7:
            m20 = mean20[b]
            if dirv == 1 and m20 > entry:
                rr_tgt = (m20 - entry) / dist
            elif dirv == -1 and m20 < entry:
                rr_tgt = (entry - m20) / dist
            else:
                rr_tgt = 1.0
            if rr_tgt < 0.5:
                rr_tgt = 0.5
            if rr_tgt > 3.0:
                rr_tgt = 3.0
        target = entry + dirv * rr_tgt * dist
        hold = 0
        xb = -1
        xpx = entry
        highest = entry
        lowest = entry
        last_day = di
        i = eb + 1
        while i < de:
            if day_idx_bar[i] > last_day:
                pnl -= units * entry * 0.00015 * (day_idx_bar[i] - last_day)
                last_day = day_idx_bar[i]
            hold += 1
            if exitmode == 3 and i - 1 >= eb:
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
                if exitmode <= 2 or exitmode == 7:
                    if h[i] >= target:
                        xb = i
                        xpx = target
                        break
            else:
                if h[i] >= stop:
                    xb = i
                    xpx = stop if o[i] <= stop else o[i]
                    break
                if exitmode <= 2 or exitmode == 7:
                    if l[i] <= target:
                        xb = i
                        xpx = target
                        break
            if (exitmode == 4 and hold >= 8) or ((exitmode == 5 or exitmode == 7) and hold >= 16):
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
            rv = pnl / D.RISK_BUDGET
            if rv > 8.0:
                rv = 8.0
            elif rv < -8.0:
                rv = -8.0
            out_r[ntr] = rv
            out_day[ntr] = di
        ntr += 1
        b = xb + 1
    return ntr


def _align_daily_to_bars(daily, bar_dates):
    """Re-index the daily array to the exact calendar of bars used by the cell."""
    pos = {str(d): i for i, d in enumerate(daily["date"])}
    idx = [pos[str(d)] for d in bar_dates if str(d) in pos]
    if len(idx) != len(bar_dates):
        raise RuntimeError(f"daily/bar calendar mismatch: {len(idx)} vs {len(bar_dates)}")
    n_old = int(daily.get("n", len(daily["date"])))
    out = {}
    for k, v in daily.items():
        if k == "date":
            out[k] = [str(d) for d in bar_dates]
        elif isinstance(v, np.ndarray) and v.ndim >= 1 and len(v) == n_old:
            out[k] = np.ascontiguousarray(v[idx])
        else:
            out[k] = v
    out["n"] = len(idx)
    return out


class TeamCell(D.DiscoveryCell):
    """DiscoveryCell with expanded primitive arrays and team simulator."""

    def __init__(self, prep, tf_min, tf_name, symbol):
        super().__init__(prep, tf_min, tf_name, symbol)
        b = self.bars
        # The inherited class builds bars on the ET day calendar but keeps a
        # daily array on all raw calendar days.  Align daily to the bars and
        # rebuild the base trigger/context arrays with the aligned daily data.
        self.daily = _align_daily_to_bars(self.daily, b["dates"])
        daily = self.daily
        self.is_end = int(b["is_end"])
        self.nd = int(daily["n"])
        self.is_days = int(self.is_end)
        self.oos_days = int(self.nd - self.is_end)
        self.full_days = int(self.nd)
        n = len(b["close"])
        dk = b["ts"] // 86400000
        j = np.searchsorted(daily["keys"], dk, side="right") - 1
        prior = np.maximum(j - 1, 0)
        trend_bar = np.where(j >= 1, daily["trend_base"][prior], 0.0).astype(np.float64)
        tr = daily["tr"]
        n_d = len(tr)
        dratio_d = np.ones(n_d)
        for d in range(22, n_d):
            m = float(np.mean(tr[d - 20:d]))
            if m > 0:
                dratio_d[d] = tr[d - 1] / m
        day_ratio = np.where(j >= 1, dratio_d[prior], 1.0).astype(np.float64)
        atr = D._atr(np.ascontiguousarray(b["high"], dtype=np.float64),
                     np.ascontiguousarray(b["low"], dtype=np.float64),
                     np.ascontiguousarray(b["close"], dtype=np.float64), 14)
        self.atr = atr
        ema20 = np.zeros(n); ema50 = np.zeros(n)
        trigL = np.zeros((7, n), dtype=np.int8); trigS = np.zeros((7, n), dtype=np.int8)
        ctxL = np.zeros((4, n), dtype=np.int8); ctxS = np.zeros((4, n), dtype=np.int8)
        locL = np.zeros((4, n), dtype=np.int8); locS = np.zeros((4, n), dtype=np.int8)
        volOK = np.zeros((3, n), dtype=np.int8)
        swingL = np.zeros(n); swingS = np.zeros(n)
        D._prep(np.ascontiguousarray(b["open"], dtype=np.float64),
                np.ascontiguousarray(b["high"], dtype=np.float64),
                np.ascontiguousarray(b["low"], dtype=np.float64),
                np.ascontiguousarray(b["close"], dtype=np.float64),
                np.ascontiguousarray(b["day_start"], dtype=np.int64),
                np.ascontiguousarray(b["day_end"], dtype=np.int64),
                np.ascontiguousarray(b["vwap"], dtype=np.float64),
                np.ascontiguousarray(b["hi_cur"], dtype=np.float64),
                np.ascontiguousarray(b["lo_cur"], dtype=np.float64),
                np.ascontiguousarray(b["prev_day_hi"], dtype=np.float64),
                np.ascontiguousarray(b["prev_day_lo"], dtype=np.float64),
                np.ascontiguousarray(trend_bar), np.ascontiguousarray(day_ratio), atr,
                ema20, ema50, trigL, trigS, ctxL, ctxS, locL, locS, volOK, swingL, swingS)
        self.ema20 = ema20; self.ema50 = ema50
        self.trigL = trigL; self.trigS = trigS
        self.ctxL = ctxL; self.ctxS = ctxS
        self.locL = locL; self.locS = locS
        self.volOK = volOK
        self.swingL = swingL; self.swingS = swingS
        n = self.n
        trigL = np.zeros((N_TRIG, n), dtype=np.int8)
        trigS = np.zeros((N_TRIG, n), dtype=np.int8)
        trigL[:7] = self.trigL
        trigS[:7] = self.trigS
        locL = np.zeros((N_LOC, n), dtype=np.int8)
        locS = np.zeros((N_LOC, n), dtype=np.int8)
        locL[:4] = self.locL
        locS[:4] = self.locS
        volOK = np.zeros((N_VOL, n), dtype=np.int8)
        volOK[:3] = self.volOK
        mean20 = np.zeros(n, dtype=np.float64)
        rsi14 = np.zeros(n, dtype=np.float64)
        self.trigL = trigL; self.trigS = trigS
        self.locL = locL; self.locS = locS
        self.volOK = volOK
        self.mean20 = mean20; self.rsi14 = rsi14
        extra_prep(self.o, self.h, self.l, self.c, self.ema20, self.ema50,
                   np.ascontiguousarray(b["prev_day_hi"], dtype=np.float64),
                   np.ascontiguousarray(b["prev_day_lo"], dtype=np.float64),
                   np.ascontiguousarray(b["hi_cur"], dtype=np.float64),
                   np.ascontiguousarray(b["lo_cur"], dtype=np.float64),
                   self.atr, self.trigL, self.trigS, self.locL, self.locS,
                   self.volOK, self.mean20, self.rsi14)

    def run_cfg(self, cfg):
        n = team_sim_nb(self.o, self.h, self.l, self.c, self.ts, self.day_start,
                        self.day_end, self.day_idx_bar, self.spread, self.comm,
                        self.lot, self.lev, self.atr, self.mean20,
                        self.trigL, self.trigS, self.ctxL, self.ctxS, self.locL,
                        self.locS, self.volOK, self.swingL, self.swingS,
                        int(cfg[0]), int(cfg[1]), int(cfg[2]), int(cfg[3]),
                        int(cfg[4]), int(cfg[5]),
                        self.oe, self.ox, self.od, self.orr, self.oday)
        k = min(int(n), self.cap)
        return k, self.oe[:k], self.ox[:k], self.od[:k], self.orr[:k], self.oday[:k]
