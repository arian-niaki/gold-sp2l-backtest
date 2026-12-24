"""Routing, research-desk vote, Qlib-style factor score and validation.

All fits (factor beta, routing table, hyper-parameter selection) use IS data
only.  Walk-forward folds refit the factor and the routing table on the train
part of each fold and test on the next six months.
"""
from __future__ import annotations

import bisect
import math
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

INITIAL_EQUITY = 10_000.0
RISK = 0.01
REGIME_NAMES = ["trend_up", "trend_down", "ranging", "high_vol"]
BREAKOUT = {"orb", "or_momentum", "btb_sp2l"}
NONBREAK = {"trend_pullback", "fib_pullback", "snd", "mean_reversion"}
ORIENT = {"mean_reversion": -1.0}
SESSION_WINDOWS = {
    "orb": (720, 1080), "or_momentum": (420, 1080), "trend_pullback": (420, 1080),
    "fib_pullback": (0, 1440), "btb_sp2l": (420, 1080), "snd": (420, 1080),
    "mean_reversion": (0, 1440),
}
HYPERGRID = [
    dict(vote_min=vm, factor_weight=fw, recent_look=rl, min_regime_trades=mt)
    for vm in (-0.20, 0.0, 0.20)
    for fw in (0.0, 0.30)
    for rl in (20, 40)
    for mt in (3, 5)
]
STAGE_B_HP = dict(vote_min=0.0, factor_weight=0.30, recent_look=20, min_regime_trades=3)


def build_daily(raw: Dict[str, np.ndarray]) -> Dict[str, object]:
    ts = raw["ts"]
    dk = ts // 86400000
    starts = np.r_[0, np.flatnonzero(np.diff(dk)) + 1]
    ends = np.r_[starts[1:], len(ts)] - 1
    keys = dk[starts].astype(np.int64)
    o = raw["open"][starts]
    h = np.maximum.reduceat(raw["high"], starts)
    l = np.minimum.reduceat(raw["low"], starts)
    c = raw["close"][ends]
    n = len(keys)
    import datetime as _dt
    dates = [(_dt.date(1970, 1, 1) + _dt.timedelta(days=int(k))).isoformat() for k in keys]
    tr = np.zeros(n)
    tr[0] = h[0] - l[0]
    for d in range(1, n):
        pc = c[d - 1]
        tr[d] = max(h[d] - l[d], abs(h[d] - pc), abs(l[d] - pc))
    ret1 = np.zeros(n)
    ret1[1:] = c[1:] / np.maximum(c[:-1], 1e-12) - 1.0
    ema = np.empty(n)
    ema[0] = c[0]
    a = 2.0 / 21.0
    for d in range(1, n):
        ema[d] = a * c[d] + (1.0 - a) * ema[d - 1]
    # RSI14 on daily closes
    rsi = np.full(n, 50.0)
    if n > 14:
        gs = 0.0
        ls = 0.0
        for d in range(1, 15):
            ch = c[d] - c[d - 1]
            if ch > 0:
                gs += ch
            else:
                ls -= ch
        ag = gs / 14.0
        al = ls / 14.0
        rsi[14] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
        for d in range(15, n):
            ch = c[d] - c[d - 1]
            g = ch if ch > 0 else 0.0
            l_ = -ch if ch < 0 else 0.0
            ag = (ag * 13.0 + g) / 14.0
            al = (al * 13.0 + l_) / 14.0
            rsi[d] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    X = np.zeros((n, 9))
    regime = np.full(n, 2, dtype=np.int64)
    trend_base = np.zeros(n)
    mom_base = np.zeros(n)
    typ = (h + l + c) / 3.0
    for d in range(n):
        p = d - 1
        if p < 21:
            continue
        r1 = ret1[p]
        r5 = c[p] / c[p - 5] - 1.0
        r20 = c[p] / c[p - 21] - 1.0
        vol20 = float(np.std(ret1[p - 19:p + 1]))
        rr = rsi[p] / 100.0
        atr_ratio = tr[p] / (np.mean(tr[p - 13:p + 1]) + 1e-12)
        vwap20 = float(np.mean(typ[p - 19:p + 1]))
        dist = c[p] / vwap20 - 1.0 if vwap20 > 0 else 0.0
        hi = float(np.max(h[p - 19:p + 1]))
        lo = float(np.min(l[p - 19:p + 1]))
        rpos = (c[p] - lo) / (hi - lo) if hi > lo else 0.5
        msp = r5 - r20
        X[d] = [r1, r5, r20, vol20, rr, atr_ratio, dist, rpos, msp]
        if c[p] > ema[p] and r5 > 0:
            trend_base[d] = 1.0
        elif c[p] < ema[p] and r5 < 0:
            trend_base[d] = -1.0
        mom_base[d] = 1.0 if r5 > 0 else (-1.0 if r5 < 0 else 0.0)
        if atr_ratio > 1.30:
            regime[d] = 3
        elif trend_base[d] > 0:
            regime[d] = 0
        elif trend_base[d] < 0:
            regime[d] = 1
        else:
            regime[d] = 2
    return dict(keys=keys, date=dates, c=c, h=h, l=l, tr=tr, ret1=ret1, X=X,
                regime=regime, trend_base=trend_base, mom_base=mom_base, n=n)


def fit_factor(daily: Dict[str, object], fit_end_idx: int, ridge: float = 1.0) -> np.ndarray:
    X = daily["X"]
    c = daily["c"]
    n = daily["n"]
    y = np.zeros(n)
    y[1:] = c[1:] / np.maximum(c[:-1], 1e-12) - 1.0
    hi = max(22, min(int(fit_end_idx), n))
    idx = np.arange(22, hi)
    if len(idx) < 30:
        return np.zeros(n)
    Xt = X[idx]
    yt = y[idx]
    mu = Xt.mean(axis=0)
    sd = Xt.std(axis=0)
    sd[sd < 1e-9] = 1.0
    Z = (X - mu) / sd
    Zt = (Xt - mu) / sd
    beta = np.linalg.solve(Zt.T @ Zt + ridge * np.eye(Xt.shape[1]), Zt.T @ yt)
    pred = Z @ beta
    scale = float(np.std(pred[idx]))
    if scale < 1e-12:
        return np.tanh(pred * 50.0)
    return np.tanh(pred / (1.5 * scale))


def make_stream(trades: Sequence[Dict[str, object]], module: str, daily: Dict[str, object]) -> Dict[str, object]:
    keys = daily["keys"]
    di, et, xt, dr, rr = [], [], [], [], []
    for t in trades:
        e = int(t["entry_ts"])
        x = int(t["exit_ts"])
        day = e // 86400000
        j = int(np.searchsorted(keys, day))
        if j >= len(keys) or int(keys[j]) != day:
            continue
        di.append(j)
        et.append(e)
        xt.append(x)
        dr.append(int(t.get("dir", 0)))
        rr.append(float(t["r"]))
    order = np.argsort(np.asarray(et, dtype=np.int64), kind="mergesort") if et else np.array([], dtype=np.int64)
    arr = lambda a, dt: np.asarray(a, dtype=dt)[order] if len(a) else np.zeros(0, dtype=dt)
    return dict(module=module, day_idx=arr(di, np.int64), entry_ts=arr(et, np.int64),
                exit_ts=arr(xt, np.int64), dir=arr(dr, np.int64), r=arr(rr, np.float64))


def compute_elig(stream: Dict[str, object], daily: Dict[str, object], factor: np.ndarray,
                 hp: Dict[str, float]) -> np.ndarray:
    r = stream["r"]
    n = len(r)
    if n == 0:
        return np.zeros(0, dtype=bool)
    d = stream["day_idx"]
    module = stream["module"]
    dr = stream["dir"].astype(np.float64)
    orient = ORIENT.get(module, 1.0)
    L = int(hp["recent_look"])
    cs = np.r_[0.0, np.cumsum(r)]
    lo = np.maximum(0, np.arange(n) - L)
    recent = cs[np.arange(n)] - cs[lo]
    neg = (r < 0).astype(np.int64)
    cn = np.r_[0, np.cumsum(neg)]
    lo4 = np.maximum(0, np.arange(n) - 4)
    last4neg = (np.arange(n) >= 4) & ((cn[np.arange(n)] - cn[lo4]) == 4)
    recent_vote = np.tanh(recent / 3.0)
    trend_vote = daily["trend_base"][d] * dr * orient
    mom_vote = daily["mom_base"][d] * dr * orient
    reg = daily["regime"][d]
    if module in BREAKOUT:
        vol_vote = np.where(reg == 3, 1.0, 0.0)
    else:
        vol_vote = np.where(reg == 3, -1.0, 1.0)
    minute = (stream["entry_ts"] // 60000) % 1440
    w0, w1 = SESSION_WINDOWS[module]
    sess_vote = np.where((minute >= w0) & (minute < w1), 1.0, -1.0)
    desk = 0.25 * trend_vote + 0.20 * mom_vote + 0.15 * vol_vote + 0.15 * sess_vote + 0.25 * recent_vote
    veto = (recent < -6.0) | last4neg
    factor_vote = np.tanh(factor[d] * dr * orient)
    total = desk + float(hp["factor_weight"]) * factor_vote
    return (~veto) & (total >= float(hp["vote_min"]))


def fit_route(streams: Dict[str, Dict[str, object]], daily: Dict[str, object],
              elig: Dict[str, np.ndarray], d0: int, d1: int,
              min_regime_trades: int) -> List[Optional[str]]:
    reg = daily["regime"]
    route: List[Optional[str]] = []
    for rg in range(4):
        best_key = None
        best_sum = -1e18
        best_cnt = -1
        for key, st in streams.items():
            di = st["day_idx"]
            if len(di) == 0:
                continue
            m = (di >= d0) & (di < d1) & elig[key] & (reg[di] == rg)
            cnt = int(m.sum())
            if cnt < int(min_regime_trades):
                continue
            s = float(st["r"][m].sum())
            if s > best_sum + 1e-12 or (abs(s - best_sum) <= 1e-12 and cnt > best_cnt):
                best_sum, best_cnt, best_key = s, cnt, key
        route.append(best_key)
    return route


def simulate_route(route: Sequence[Optional[str]], streams: Dict[str, Dict[str, object]],
                   elig: Dict[str, np.ndarray], daily: Dict[str, object],
                   d0: int, d1: int, period_days: int,
                   collect: bool = False) -> Tuple[Dict[str, float], List[Dict[str, object]]]:
    reg = daily["regime"]
    pairs = set(k for k in route if k is not None)
    by_day: Dict[str, Dict[int, List[int]]] = {k: {} for k in pairs}
    for key in pairs:
        st = streams[key]
        e = elig[key]
        for i in range(len(st["r"])):
            d = int(st["day_idx"][i])
            if d < d0 or d >= d1 or not e[i]:
                continue
            by_day[key].setdefault(d, []).append(i)
        for d in by_day[key]:
            by_day[key][d].sort(key=lambda i: int(st["entry_ts"][i]))
    eq = INITIAL_EQUITY
    peak = eq
    max_dd = 0.0
    max_daily = 0.0
    breach = 0
    last_exit = -1
    ntr = wins = losses = 0
    gp = gl = 0.0
    tr_out: List[Dict[str, object]] = []
    for d in range(d0, d1):
        key = route[int(reg[d])]
        if key is None:
            continue
        lst = by_day.get(key, {}).get(d)
        if not lst:
            continue
        st = streams[key]
        day_start = eq
        for i in lst:
            et = int(st["entry_ts"][i])
            if et < last_exit:
                continue
            risk = eq * RISK
            if risk <= 0:
                break
            r = float(st["r"][i])
            pnl = risk * r
            eq += pnl
            last_exit = int(st["exit_ts"][i])
            ntr += 1
            if pnl > 0:
                wins += 1
                gp += pnl
            elif pnl < 0:
                losses += 1
                gl -= pnl
            if eq > peak:
                peak = eq
            if peak > 0:
                dd = (peak - eq) / peak
                if dd > max_dd:
                    max_dd = dd
            if collect:
                tr_out.append(dict(day_idx=d, date=daily["date"][d], module=st["module"],
                                   preset=key, entry_ts=et, exit_ts=int(st["exit_ts"][i]),
                                   r=r, pnl=pnl, equity_after=eq))
            if eq <= 0:
                break
        if day_start > 0:
            dl = max(0.0, (day_start - eq) / day_start * 100.0)
            if dl > max_daily:
                max_daily = dl
            if dl >= 5.0:
                breach += 1
        if eq <= 0:
            eq = 0.0
            break
    net_usd = eq - INITIAL_EQUITY
    net_pct = net_usd / INITIAL_EQUITY * 100.0
    pf = gp / gl if gl > 0 else (999.0 if gp > 0 else 0.0)
    wr = wins / ntr * 100.0 if ntr else 0.0
    out = dict(final_equity=eq, net_pct=net_pct, net_usd=net_usd, trades=ntr,
               wins=wins, losses=losses, win_rate=wr, profit_factor=pf,
               max_dd_pct=max_dd * 100.0, max_daily_loss_pct=max_daily,
               breach_days=breach, avg_daily_usd=net_usd / float(period_days))
    out["prop_pass"] = bool(ntr > 0 and net_usd > 0 and out["max_dd_pct"] < 12.0 and
                            out["max_daily_loss_pct"] < 5.0 and breach == 0)
    return out, tr_out


def simulate_single(st: Dict[str, object], daily: Dict[str, object], d0: int, d1: int,
                    period_days: int) -> Dict[str, float]:
    key = "single"
    elig = {key: np.ones(len(st["r"]), dtype=bool)}
    streams = {key: st}
    route = [key, key, key, key]
    out, _ = simulate_route(route, streams, elig, daily, d0, d1, period_days)
    return out


def valid_is(m: Dict[str, float]) -> bool:
    return bool(m["trades"] >= 30 and m["max_dd_pct"] < 12.0 and
                m["max_daily_loss_pct"] < 5.0 and m["breach_days"] == 0 and
                m["final_equity"] > 0.0)


def score_prop(m: Dict[str, float]) -> float:
    return float(m["net_pct"] - 3.0 * max(0.0, m["max_dd_pct"] - 8.0)
                 - 3.0 * max(0.0, m["max_daily_loss_pct"] - 4.0))
