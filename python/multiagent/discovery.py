"""Strategy discovery from primitives (IS search, no copied engine rules).
Search: deterministic seeded random sample of N_CONFIGS configurations from
the full discrete primitive grid (7 triggers x 4 trend contexts x 4 location
filters x 3 volatility filters x 2 stop modes x 7 exit modes = 4,704).
Rules are evaluated on ET session bars, signal on close of bar b, entry at
open of b+1, one position, 1% risk (100 USD risk budget), fraction units,
leverage cap, half spread + commission per side, 0.015%/day swap.
Fill/gap cap: each realized trade R is clipped to [-8R, +8R], the same
8%-of-equity fill outlier cap used for the capped module rerun.
No lookahead: all features at bar b use bars <= b; daily trend uses prior
UTC day; exits use bars after entry.
"""
from __future__ import annotations
from typing import Dict, List, Optional, Sequence, Tuple
import random
import numpy as np
from numba import njit
from multiagent import router as R
TRIG = ["breakout", "pullback", "sweep_reversal", "fvg_retest",
        "inside_bar_break", "vwap_cross", "momentum_candle"]
TREND = ["none", "ema_stack", "slope", "daily_htf"]
LOC = ["session_hl", "prev_day_hl", "key_level_20", "day_range_pos"]
VOL = ["atr_ratio", "day_atr", "range_compression"]
STOP = ["swing8", "atr1.5"]
EXIT = ["RR1.5", "RR2.0", "RR3.0", "trailing2ATR", "time8", "time16", "session_close"]
DIMS = [7, 4, 4, 3, 2, 7]
GRID_SIZE = int(np.prod(DIMS))
N_CONFIGS = 160
RISK_BUDGET = 100.0
EQUITY = 10000.0
SWAP = 0.00015
@njit(cache=True)
def _atr(h, l, c, length):
    n = len(c)
    atr = np.empty(n, dtype=np.float64)
    tr = np.empty(n, dtype=np.float64)
    tr[0] = h[0] - l[0]
    for i in range(1, n):
        pc = c[i - 1]
        v = h[i] - l[i]
        b = abs(h[i] - pc)
        d = abs(l[i] - pc)
        if b > v:
            v = b
        if d > v:
            v = d
        tr[i] = v
    for i in range(n):
        if i < length:
            atr[i] = tr[i]
        elif i == length:
            s = 0.0
            for j in range(1, length + 1):
                s += tr[j]
            atr[i] = s / length
        else:
            atr[i] = (atr[i - 1] * (length - 1) + tr[i]) / length
    return atr
@njit(cache=True)
def _prep(o, h, l, c, day_start, day_end, vwap, hi_cur, lo_cur, prev_hi, prev_lo,
          trend_bar, day_ratio, atr, ema20, ema50,
          trigL, trigS, ctxL, ctxS, locL, locS, volOK, swingL, swingS):
    n = len(c)
    a20 = 2.0 / 21.0
    a50 = 2.0 / 51.0
    ema20[0] = c[0]
    ema50[0] = c[0]
    for i in range(1, n):
        ema20[i] = a20 * c[i] + (1.0 - a20) * ema20[i - 1]
        ema50[i] = a50 * c[i] + (1.0 - a50) * ema50[i - 1]
    for b in range(30, n):
        a = atr[b]
        if a <= 0.0:
            continue
        s = 0.0
        for j in range(b - 19, b + 1):
            s += atr[j]
        atr20 = s / 20.0
        rng = h[b] - l[b]
        hh12 = h[b - 12]
        ll12 = l[b - 12]
        for j in range(b - 11, b):
            if h[j] > hh12:
                hh12 = h[j]
            if l[j] < ll12:
                ll12 = l[j]
        if c[b] > hh12 + 0.1 * a:
            trigL[0, b] = 1
        if c[b] < ll12 - 0.1 * a:
            trigS[0, b] = 1
        if l[b] <= ema20[b] and c[b] > ema20[b] and c[b] > o[b]:
            trigL[1, b] = 1
        if h[b] >= ema20[b] and c[b] < ema20[b] and c[b] < o[b]:
            trigS[1, b] = 1
        lo8 = l[b - 8]
        hi8 = h[b - 8]
        for j in range(b - 7, b):
            if l[j] < lo8:
                lo8 = l[j]
            if h[j] > hi8:
                hi8 = h[j]
        if l[b] < lo8 and c[b] > o[b] and c[b] > lo8 + 0.5 * a:
            trigL[2, b] = 1
        if h[b] > hi8 and c[b] < o[b] and c[b] < hi8 - 0.5 * a:
            trigS[2, b] = 1
        if b >= 4:
            if l[b - 2] > h[b - 4] and l[b] <= h[b - 4] and c[b] > h[b - 4]:
                trigL[3, b] = 1
            if h[b - 2] < l[b - 4] and h[b] >= l[b - 4] and c[b] < l[b - 4]:
                trigS[3, b] = 1
        if h[b - 1] < h[b - 2] and l[b - 1] > l[b - 2]:
            if c[b] > h[b - 1]:
                trigL[4, b] = 1
            if c[b] < l[b - 1]:
                trigS[4, b] = 1
        if c[b] > vwap[b] and c[b - 1] <= vwap[b - 1]:
            trigL[5, b] = 1
        if c[b] < vwap[b] and c[b - 1] >= vwap[b - 1]:
            trigS[5, b] = 1
        body = abs(c[b] - o[b])
        if body > 0.9 * a and rng > 0.0 and body > 0.6 * rng:
            if c[b] > o[b]:
                trigL[6, b] = 1
            else:
                trigS[6, b] = 1
        ctxL[0, b] = 1
        ctxS[0, b] = 1
        if ema20[b] > ema50[b] and c[b] > ema20[b]:
            ctxL[1, b] = 1
        if ema20[b] < ema50[b] and c[b] < ema20[b]:
            ctxS[1, b] = 1
        if ema20[b] > ema20[b - 3]:
            ctxL[2, b] = 1
        if ema20[b] < ema20[b - 3]:
            ctxS[2, b] = 1
        if trend_bar[b] > 0:
            ctxL[3, b] = 1
        if trend_bar[b] < 0:
            ctxS[3, b] = 1
        drange = hi_cur[b] - lo_cur[b]
        if drange > 0.0:
            pos = (c[b] - lo_cur[b]) / drange
            if pos >= 0.8:
                locL[0, b] = 1
            if pos <= 0.2:
                locS[0, b] = 1
            if pos >= 0.6:
                locL[3, b] = 1
            if pos <= 0.4:
                locS[3, b] = 1
        if c[b] > prev_hi[b]:
            locL[1, b] = 1
        if c[b] < prev_lo[b]:
            locS[1, b] = 1
        hh20 = h[b - 20]
        ll20 = l[b - 20]
        for j in range(b - 19, b):
            if h[j] > hh20:
                hh20 = h[j]
            if l[j] < ll20:
                ll20 = l[j]
        if c[b] > hh20:
            locL[2, b] = 1
        if c[b] < ll20:
            locS[2, b] = 1
        rr = a / atr20 if atr20 > 0.0 else 0.0
        if 0.8 <= rr <= 1.5:
            volOK[0, b] = 1
        if 0.6 <= day_ratio[b] <= 1.4:
            volOK[1, b] = 1
        if rng < 0.75 * a:
            volOK[2, b] = 1
        slo = l[b - 7]
        shi = h[b - 7]
        for j in range(b - 6, b + 1):
            if l[j] < slo:
                slo = l[j]
            if h[j] > shi:
                shi = h[j]
        swingL[b] = slo - 0.1 * a
        swingS[b] = shi + 0.1 * a
@njit(cache=True)
def sim_nb(o, h, l, c, ts, day_start, day_end, day_idx_bar,
           spread, comm, lot, lev, atr,
           trigL, trigS, ctxL, ctxS, locL, locS, volOK, swingL, swingS,
           trig, ctx, loc, vol, stopmode, exitmode,
           out_ent, out_ext, out_dir, out_r, out_day):
    n = len(c)
    cap = len(out_ent)
    ntr = 0
    b = 30
    rr_tgt = 1.5
    if exitmode == 1:
        rr_tgt = 2.0
    elif exitmode == 2:
        rr_tgt = 3.0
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
        units = RISK_BUDGET / dist
        if lev > 0.0:
            capu = EQUITY * lev / max(entry, 1e-12)
            if units > capu:
                units = capu
        if units <= 0.0:
            b = eb
            continue
        pnl = -(spread * 0.5 * units + units * comm * 0.5)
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
                pnl -= units * entry * SWAP * (day_idx_bar[i] - last_day)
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
                if exitmode <= 2 and h[i] >= target:
                    xb = i
                    xpx = target
                    break
            else:
                if h[i] >= stop:
                    xb = i
                    xpx = stop if o[i] <= stop else o[i]
                    break
                if exitmode <= 2 and l[i] <= target:
                    xb = i
                    xpx = target
                    break
            if exitmode == 4 and hold >= 8:
                xb = i
                xpx = c[i]
                break
            if exitmode == 5 and hold >= 16:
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
        b = xb + 1
    return ntr
def decode_cfg(x: int) -> Tuple[int, int, int, int, int, int]:
    vals = []
    for d in reversed(DIMS):
        vals.append(x % d)
        x //= d
    return tuple(reversed(vals))
def cfg_text(cfg: Tuple[int, int, int, int, int, int]) -> str:
    return (f"trigger={TRIG[cfg[0]]};trend={TREND[cfg[1]]};location={LOC[cfg[2]]};"
            f"vol={VOL[cfg[3]]};stop={STOP[cfg[4]]};exit={EXIT[cfg[5]]}")
def mc_run(trade_rs: Sequence[float], seed: int) -> Dict[str, object]:
    n = len(trade_rs)
    if n == 0:
        return dict(mc_resamples=1000, mc_p12_breach="", mc_p8_pass="", mc_p10_pass="",
                    mc_p_daily5_breach="", mc_median_net_pct="", mc_median_maxdd_pct="", mc_trades=0)
    rr = np.asarray(trade_rs, dtype=np.float64)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(1000, n))
    p12 = p8 = p10 = pdl = 0
    nets = np.empty(1000)
    dds = np.empty(1000)
    for k in range(1000):
        eq = 10000.0
        peak = eq
        mdd = 0.0
        daily_breach = 0
        for j in idx[k]:
            r = rr[j]
            eq += eq * 0.01 * r
            if eq > peak:
                peak = eq
            if peak > 0:
                dd = (peak - eq) / peak
                if dd > mdd:
                    mdd = dd
            if r <= -5.0:
                daily_breach = 1
            if eq <= 0:
                eq = 0.0
                break
        net = (eq / 10000.0 - 1.0) * 100.0
        nets[k] = net
        dds[k] = mdd * 100.0
        if mdd >= 0.12:
            p12 += 1
        if net >= 8.0:
            p8 += 1
        if net >= 10.0:
            p10 += 1
        if daily_breach:
            pdl += 1
    return dict(mc_resamples=1000, mc_p12_breach=round(p12 / 1000, 6),
                mc_p8_pass=round(p8 / 1000, 6), mc_p10_pass=round(p10 / 1000, 6),
                mc_p_daily5_breach=round(pdl / 1000, 6),
                mc_median_net_pct=round(float(np.median(nets)), 6),
                mc_median_maxdd_pct=round(float(np.median(dds)), 6), mc_trades=n)
class DiscoveryCell:
    def __init__(self, prep: Dict[str, object], tf_min: int, tf_name: str, symbol: str):
        import trend_pullback_engine as TP
        import scalp_engine as SE
        self.symbol = symbol
        self.tf_name = tf_name
        self.bars = TP.build_cell(prep, tf_min, "et")
        self.raw = prep["raw"]
        b = self.bars
        spec = SE.BY_SYMBOL[symbol]
        self.spread = float(spec["spread"])
        lot = float(spec.get("lot_size") or 0.0)
        comm_rt = float(spec.get("commission_rt", 0.0))
        self.comm = comm_rt / lot if lot > 0 else 0.0
        self.lot = lot
        self.lev = float(spec.get("leverage") or 0.0)
        daily = R.build_daily(self.raw)
        self.daily = daily
        n = len(b["close"])
        dk = b["ts"] // 86400000
        j = np.searchsorted(daily["keys"], dk, side="right") - 1
        prior = np.maximum(j - 1, 0)
        trend_bar = np.where(j >= 1, daily["trend_base"][prior], 0.0).astype(np.float64)
        tr = daily["tr"]
        c = daily["c"]
        n_d = len(tr)
        dratio_d = np.ones(n_d)
        for d in range(22, n_d):
            m = float(np.mean(tr[d - 20:d]))
            if m > 0:
                dratio_d[d] = tr[d - 1] / m
        day_ratio = np.where(j >= 1, dratio_d[prior], 1.0).astype(np.float64)
        atr = _atr(np.ascontiguousarray(b["high"], dtype=np.float64),
                   np.ascontiguousarray(b["low"], dtype=np.float64),
                   np.ascontiguousarray(b["close"], dtype=np.float64), 14)
        self.atr = atr
        ema20 = np.zeros(n); ema50 = np.zeros(n)
        trigL = np.zeros((7, n), dtype=np.int8); trigS = np.zeros((7, n), dtype=np.int8)
        ctxL = np.zeros((4, n), dtype=np.int8); ctxS = np.zeros((4, n), dtype=np.int8)
        locL = np.zeros((4, n), dtype=np.int8); locS = np.zeros((4, n), dtype=np.int8)
        volOK = np.zeros((3, n), dtype=np.int8)
        swingL = np.zeros(n); swingS = np.zeros(n)
        _prep(np.ascontiguousarray(b["open"], dtype=np.float64),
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
        self.o = np.ascontiguousarray(b["open"], dtype=np.float64)
        self.h = np.ascontiguousarray(b["high"], dtype=np.float64)
        self.l = np.ascontiguousarray(b["low"], dtype=np.float64)
        self.c = np.ascontiguousarray(b["close"], dtype=np.float64)
        self.ts = np.ascontiguousarray(b["ts"], dtype=np.int64)
        self.day_start = np.ascontiguousarray(b["day_start"], dtype=np.int64)
        self.day_end = np.ascontiguousarray(b["day_end"], dtype=np.int64)
        self.day_idx_bar = np.ascontiguousarray(b["day_idx"], dtype=np.int64)
        self.n = n
        self.is_end = int(b["is_end"])
        self.nd = int(daily["n"])
        self.cap = n // 2 + 64
        self.oe = np.zeros(self.cap, dtype=np.int64)
        self.ox = np.zeros(self.cap, dtype=np.int64)
        self.od = np.zeros(self.cap, dtype=np.int8)
        self.orr = np.zeros(self.cap, dtype=np.float64)
        self.oday = np.zeros(self.cap, dtype=np.int64)
        self.is_days = 1277; self.oos_days = 548; self.full_days = 1825
    def run_cfg(self, cfg) -> Tuple[int, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        n = sim_nb(self.o, self.h, self.l, self.c, self.ts, self.day_start, self.day_end,
                   self.day_idx_bar, self.spread, self.comm, self.lot, self.lev, self.atr,
                   self.trigL, self.trigS, self.ctxL, self.ctxS, self.locL, self.locS,
                   self.volOK, self.swingL, self.swingS,
                   int(cfg[0]), int(cfg[1]), int(cfg[2]), int(cfg[3]), int(cfg[4]), int(cfg[5]),
                   self.oe, self.ox, self.od, self.orr, self.oday)
        k = min(int(n), self.cap)
        return k, self.oe[:k], self.ox[:k], self.od[:k], self.orr[:k], self.oday[:k]
    def metrics(self, k, oe, ox, od, orr, oday, d0, d1, pdays):
        st = dict(module="discovery", day_idx=oday, entry_ts=oe, exit_ts=ox, dir=od, r=orr)
        return R.simulate_single(st, self.daily, d0, d1, pdays)
def evaluate_cell(prep: Dict[str, object], tf_min: int, tf_name: str, symbol: str,
                  seed: int, n_configs: int = N_CONFIGS) -> Dict[str, object]:
    dc = DiscoveryCell(prep, tf_min, tf_name, symbol)
    daily = dc.daily
    nd = dc.nd
    is_end = dc.is_end
    is_days, oos_days, full_days = dc.is_days, dc.oos_days, dc.full_days
    rng = random.Random(seed)
    idxs = rng.sample(range(GRID_SIZE), min(n_configs, GRID_SIZE))
    folds = [("2022-06-30", "2022-07-01", "2022-12-31"),
             ("2022-12-30", "2023-01-01", "2023-06-30"),
             ("2023-06-30", "2023-07-01", "2023-12-31"),
             ("2023-12-31", "2024-01-01", "2024-06-30")]
    import bisect, datetime as dt
    dates = daily["date"]
    fold_idx = []
    for tr_end, te_start, te_end in folds:
        a = bisect.bisect_right(dates, tr_end)
        b = bisect.bisect_left(dates, te_start)
        c = bisect.bisect_right(dates, te_end)
        tr_d = max(1, (dt.date.fromisoformat(te_start) - dt.date.fromisoformat("2021-01-01")).days)
        te_d = max(1, (dt.date.fromisoformat(te_end) - dt.date.fromisoformat(te_start)).days + 1)
        fold_idx.append((a, b, c, tr_d, te_d))
    recs = []
    valid_count = 0
    for ci in idxs:
        cfg = decode_cfg(ci)
        k, oe, ox, od, orr, oday = dc.run_cfg(cfg)
        mis = dc.metrics(k, oe, ox, od, orr, oday, 0, is_end, is_days)
        moos = dc.metrics(k, oe, ox, od, orr, oday, is_end, nd, oos_days)
        mfull = dc.metrics(k, oe, ox, od, orr, oday, 0, nd, full_days)
        vs = R.valid_is(mis)
        if vs:
            valid_count += 1
        f_metrics = []
        for (a, b, c, tr_d, te_d) in fold_idx:
            trm = dc.metrics(k, oe, ox, od, orr, oday, 0, a, tr_d)
            tem = dc.metrics(k, oe, ox, od, orr, oday, b, c, te_d)
            f_metrics.append((trm, tem))
        recs.append(dict(cfg=cfg, idx=ci, mis=mis, moos=moos, mfull=mfull, f=f_metrics, valid=vs))
    def best_on(rec_list, which):
        valid = [r for r in rec_list if r[which + "valid"]]
        if valid:
            return max(valid, key=lambda r: R.score_prop(r[which + "m"])), True
        anyr = [r for r in rec_list if r[which + "m"]["trades"] >= 30]
        if not anyr:
            anyr = rec_list
        return max(anyr, key=lambda r: (r[which + "m"]["net_pct"], -r[which + "m"]["max_dd_pct"])), False
    valid_recs = [r for r in recs if r["valid"]]
    if valid_recs:
        best = max(valid_recs, key=lambda r: R.score_prop(r["mis"]))
        valid_best = True
    else:
        anyr = [r for r in recs if r["mis"]["trades"] >= 30] or recs
        best = max(anyr, key=lambda r: (r["mis"]["net_pct"], -r["mis"]["max_dd_pct"]))
        valid_best = False
    cfg = best["cfg"]
    mis = best["mis"]
    moos = best["moos"]
    k, oe, ox, od, orr, oday = dc.run_cfg(cfg)
    st = dict(module="discovery", day_idx=oday, entry_ts=oe, exit_ts=ox, dir=od, r=orr)
    elig = {"d": np.ones(k, dtype=bool)}
    route = ["d", "d", "d", "d"]
    _, full_trades = R.simulate_route(route, {"d": st}, elig, daily, 0, nd, full_days, collect=True)
    oos_trades = [t for t in full_trades if int(t["day_idx"]) >= is_end]
    oos_rs = [float(t["r"]) for t in oos_trades]
    mc = mc_run(oos_rs, seed + 77)
    wf_pos = 0
    agg = 0.0
    wf_folds = []
    for fi, (a, b, c, tr_d, te_d) in enumerate(fold_idx):
        cand = []
        for r in recs:
            trm, tem = r["f"][fi]
            rr = dict(r)
            rr["f_m"] = trm
            rr["fvalid"] = R.valid_is(trm)
            cand.append(rr)
        vv = [r for r in cand if r["fvalid"]]
        if vv:
            pick = max(vv, key=lambda r: R.score_prop(r["f_m"]))
        else:
            aa = [r for r in cand if r["f_m"]["trades"] >= 30] or cand
            pick = max(aa, key=lambda r: (r["f_m"]["net_pct"], -r["f_m"]["max_dd_pct"]))
        tm = pick["f"][fi][1]
        wf_pos += 1 if (tm["net_pct"] > 0 and tm["trades"] > 0) else 0
        agg = (1.0 + agg / 100.0) * (1.0 + tm["net_pct"] / 100.0) * 100.0 - 100.0
        wf_folds.append(dict(symbol=symbol, tf=tf_name, fold=fi + 1, train_end=folds[fi][0],
                             test_start=folds[fi][1], test_end=folds[fi][2],
                             train_valid=bool(pick.get("fvalid", False)),
                             train_cfg=cfg_text(pick["cfg"]),
                             train_net_pct=pick["f_m"]["net_pct"],
                             test_net_pct=tm["net_pct"], test_trades=tm["trades"],
                             test_pf=tm["profit_factor"], test_max_dd_pct=tm["max_dd_pct"],
                             test_prop_pass=tm["prop_pass"],
                             positive=bool(tm["net_pct"] > 0 and tm["trades"] > 0)))
    neigh = []
    for dim in range(6):
        for v in range(DIMS[dim]):
            if v != cfg[dim]:
                nc = list(cfg); nc[dim] = v
                neigh.append(tuple(nc))
    st_rows = []
    for nc in neigh:
        kk, e2, x2, d2, r2, dy2 = dc.run_cfg(nc)
        nim = dc.metrics(kk, e2, x2, d2, r2, dy2, 0, is_end, is_days)
        nom = dc.metrics(kk, e2, x2, d2, r2, dy2, is_end, nd, oos_days)
        st_rows.append(dict(symbol=symbol, tf=tf_name, cfg=cfg_text(nc),
                            is_net_pct=nim["net_pct"], is_trades=nim["trades"],
                            oos_net_pct=nom["net_pct"], oos_trades=nom["trades"],
                            is_positive=bool(nim["net_pct"] > 0 and nim["trades"] > 0),
                            oos_positive=bool(nom["net_pct"] > 0 and nom["trades"] > 0)))
    is_pos = 100.0 * sum(1 for r in st_rows if r["is_positive"]) / len(st_rows) if st_rows else 0.0
    oos_pos = 100.0 * sum(1 for r in st_rows if r["oos_positive"]) / len(st_rows) if st_rows else 0.0
    stable = bool(is_pos >= 60.0 and oos_pos >= 60.0 and moos["net_pct"] > 0)
    flags = []
    if not valid_best:
        verdict = "NO_VALID_CONFIG"
    elif (mis["net_pct"] > 0 and moos["net_pct"] > 0 and moos["trades"] >= 30 and moos["prop_pass"]
          and wf_pos >= 3 and stable and mc.get("mc_p12_breach", 1.0) <= 0.50):
        verdict = "ROBUST"
    elif moos["net_pct"] > 0 and moos["trades"] >= 30 and moos["prop_pass"] and (wf_pos >= 2 or stable):
        verdict = "PROMISING"
    elif not moos["prop_pass"]:
        verdict = "FAIL_PROP_OOS"
    elif moos["net_pct"] <= 0:
        verdict = "FAIL_OOS"
    else:
        verdict = "WEAK"
    if moos["trades"] < 30:
        flags.append("OOS_TRADES_LT_30")
    if not moos["prop_pass"]:
        flags.append("OOS_PROP_FAIL")
    if mc.get("mc_p12_breach", 0.0) not in ("", None) and mc.get("mc_p12_breach", 0.0) > 0.50:
        flags.append("MC_P12_GT_50PCT")
    if not stable:
        flags.append("UNSTABLE_NEIGHBORS")
    if wf_pos < 2:
        flags.append("WF_LT_2_OF_4")
    if mis["max_dd_pct"] > 12.0:
        flags.append("IS_DD_GT_12PCT")
    row = dict(symbol=symbol, tf=tf_name, search_method="deterministic seeded random sample of primitive grid",
               grid_size=GRID_SIZE, search_configs=len(idxs), valid_configs=valid_count,
               best_cfg=cfg_text(cfg), trig=cfg[0], trend=cfg[1], location=cfg[2],
               vol=cfg[3], stop=cfg[4], exit=cfg[5], valid=bool(valid_best),
               verdict=verdict,
               is_net_pct=mis["net_pct"], is_profit_factor=mis["profit_factor"],
               is_win_rate=mis["win_rate"], is_max_dd_pct=mis["max_dd_pct"],
               is_trades=mis["trades"], is_avg_daily_usd=mis["avg_daily_usd"],
               is_prop_pass=mis["prop_pass"],
               oos_net_pct=moos["net_pct"], oos_profit_factor=moos["profit_factor"],
               oos_win_rate=moos["win_rate"], oos_max_dd_pct=moos["max_dd_pct"],
               oos_trades=moos["trades"], oos_avg_daily_usd=moos["avg_daily_usd"],
               oos_prop_pass=moos["prop_pass"],
               full_net_pct=best["mfull"]["net_pct"], full_trades=best["mfull"]["trades"],
               wf_positive_folds=wf_pos, wf_aggregate_net_pct=round(agg, 6),
               mc_p12_breach=mc.get("mc_p12_breach", ""), mc_p8_pass=mc.get("mc_p8_pass", ""),
               mc_p10_pass=mc.get("mc_p10_pass", ""),
               stability_pct=round(oos_pos, 6), stable=stable,
               flags=";".join(flags) if flags else "none")
    stab = dict(symbol=symbol, tf=tf_name, n_neighbors=len(neigh),
                neighbors_positive_is_pct=round(is_pos, 6),
                neighbors_positive_oos_pct=round(oos_pos, 6),
                neighbor_oos_net_min=min([r["oos_net_pct"] for r in st_rows]) if st_rows else "",
                neighbor_oos_net_median=float(np.median([r["oos_net_pct"] for r in st_rows])) if st_rows else "",
                neighbor_oos_net_max=max([r["oos_net_pct"] for r in st_rows]) if st_rows else "",
                stable=stable, stability_flag="stable" if stable else "unstable")
    return dict(row=row, wf=dict(symbol=symbol, tf=tf_name, wf_folds=4, wf_positive_folds=wf_pos,
                                 wf_aggregate_net_pct=round(agg, 6),
                                 wf_total_test_trades=sum(r["test_trades"] for r in wf_folds),
                                 wf_rule="select best discovery config on anchored train, test next 6m"),
                wf_folds=wf_folds, mc=dict(symbol=symbol, tf=tf_name, **mc),
                stability=stab, stability_neighbors=st_rows, full_trades=full_trades,
                oos_trades=oos_trades)
