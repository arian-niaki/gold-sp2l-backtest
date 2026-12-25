"""Decision modes on top of the fixed Stage C best routes.

Modes:
  ROUTER_ONLY      baseline eligibility from router.compute_elig
  MAJORITY         at least 3 of 4 agents say yes (research, factor, session, risk)
  UNANIMITY        all 4 agents say yes
  SCORE_THRESHOLD  weighted approval score >= threshold, threshold swept on IS only
  VETO_STRICT      baseline + hard risk veto (day loss, open risk, regime conflict)

Agent decision table (all features use data through D-1; no lookahead):
  research = 0.25*trend + 0.20*momentum + 0.15*volatility + 0.25*recent_R
             yes if research > 0
  factor   = tanh(factor[d] * direction * orientation); yes if factor > 0
             (unknown direction, BTB/S&D, is not an approval)
  session  = yes if entry minute inside the module session window
  risk     = yes if NOT (prior-window R < -6 or last 4 trades all losses)
Weighted approval score = desk + factor_weight * factor_vote, the same score
the router uses.  SCORE_THRESHOLD keeps risk yes but drops the router vote_min.
VETO_STRICT keeps baseline eligibility and adds:
  - stop the rest of the day after realized day loss >= 2% of day-start equity
  - skip a day after previous UTC day loss >= 3%
  - no trade if peak-to-equity drawdown >= 8% (portfolio stop)
  - no new trade for the rest of a day after 2 closed losses that day
  - regime conflict: known direction opposes daily trend in high-vol regime
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from multiagent import router as R

MODES = ["ROUTER_ONLY", "MAJORITY", "UNANIMITY", "SCORE_THRESHOLD", "VETO_STRICT"]
THRESHOLDS = [-0.6, -0.4, -0.2, 0.0, 0.2, 0.4, 0.6]


def parse_route(text: str) -> List[Optional[str]]:
    import re
    m = re.match(r"trend_up:(.+?)\|trend_down:(.+?)\|ranging:(.+?)\|high_vol:(.+)$", text)
    if not m:
        raise ValueError(f"bad route: {text}")
    vals = [m.group(i) for i in range(1, 5)]
    return [None if v == "none" else v for v in vals]


def components(stream: Dict[str, object], daily: Dict[str, object], factor: np.ndarray,
               hp: Dict[str, float]) -> Dict[str, object]:
    r = stream["r"]
    n = len(r)
    d = stream["day_idx"]
    module = stream["module"]
    dr = stream["dir"].astype(np.float64)
    orient = R.ORIENT.get(module, 1.0)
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
    if module in R.BREAKOUT:
        vol_vote = np.where(reg == 3, 1.0, 0.0)
    else:
        vol_vote = np.where(reg == 3, -1.0, 1.0)
    minute = (stream["entry_ts"] // 60000) % 1440
    w0, w1 = R.SESSION_WINDOWS[module]
    sess_ok = (minute >= w0) & (minute < w1)
    sess_vote = np.where(sess_ok, 1.0, -1.0)
    research = 0.25 * trend_vote + 0.20 * mom_vote + 0.15 * vol_vote + 0.25 * recent_vote
    desk = research + 0.15 * sess_vote
    veto = (recent < -6.0) | last4neg
    factor_vote = np.tanh(factor[d] * dr * orient)
    total = desk + float(hp["factor_weight"]) * factor_vote
    return dict(r=r, d=d, dr=dr, module=module, veto=veto, sess_ok=sess_ok,
                research=research, factor_vote=factor_vote, total=total,
                risk_ok=~veto, n=n)


def static_mask(comp: Dict[str, object], mode: str, hp: Dict[str, float],
                threshold: Optional[float] = None) -> np.ndarray:
    risk_ok = comp["risk_ok"]
    if mode == "ROUTER_ONLY":
        return risk_ok & (comp["total"] >= float(hp["vote_min"]))
    if mode == "MAJORITY":
        yes = ((comp["research"] > 0.0).astype(np.int8) +
               (comp["factor_vote"] > 0.0).astype(np.int8) +
               comp["sess_ok"].astype(np.int8) + risk_ok.astype(np.int8))
        return yes >= 3
    if mode == "UNANIMITY":
        return ((comp["research"] > 0.0) & (comp["factor_vote"] > 0.0) &
                comp["sess_ok"] & risk_ok)
    if mode == "SCORE_THRESHOLD":
        th = float(hp["vote_min"] if threshold is None else threshold)
        return risk_ok & (comp["total"] >= th)
    if mode == "VETO_STRICT":
        return risk_ok & (comp["total"] >= float(hp["vote_min"]))
    raise ValueError(mode)


def simulate_strict(route: Sequence[Optional[str]], streams: Dict[str, Dict[str, object]],
                    elig: Dict[str, np.ndarray], comps: Dict[str, Dict[str, object]],
                    daily: Dict[str, object], d0: int, d1: int, period_days: int,
                    collect: bool = False) -> Tuple[Dict[str, float], List[Dict[str, object]]]:
    reg = daily["regime"]
    trend = daily["trend_base"]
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
    eq = R.INITIAL_EQUITY
    peak = eq
    max_dd = 0.0
    max_daily = 0.0
    breach = 0
    last_exit = -1
    ntr = wins = losses = 0
    gp = gl = 0.0
    tr_out: List[Dict[str, object]] = []
    prev_day_loss = 0.0
    loss_streak = 0
    for d in range(d0, d1):
        key = route[int(reg[d])]
        if key is None:
            prev_day_loss = 0.0
            continue
        lst = by_day.get(key, {}).get(d)
        if not lst:
            prev_day_loss = 0.0
            continue
        if prev_day_loss >= 3.0:
            prev_day_loss = 0.0
            continue
        st = streams[key]
        comp = comps[key]
        day_start = eq
        stopped_today = False
        loss_streak = 0  # daily reset: two losses block only the rest of that day
        for i in lst:
            et = int(st["entry_ts"][i])
            if et < last_exit:
                continue
            if stopped_today:
                break
            if eq <= 0:
                break
            # open risk / portfolio guards
            if peak > 0 and (peak - eq) / peak * 100.0 >= 8.0:
                continue
            if loss_streak >= 2:
                continue
            # regime conflict: known direction opposes daily trend in high-vol
            if int(reg[d]) == 3 and int(st["dir"][i]) != 0 and int(trend[d]) != 0:
                if int(st["dir"][i]) * int(trend[d]) < 0:
                    continue
            risk = eq * R.RISK
            pnl = risk * float(st["r"][i])
            eq += pnl
            last_exit = int(st["exit_ts"][i])
            ntr += 1
            if pnl > 0:
                wins += 1
                gp += pnl
                loss_streak = 0
            elif pnl < 0:
                losses += 1
                gl -= pnl
                loss_streak += 1
            if eq > peak:
                peak = eq
            if peak > 0:
                dd = (peak - eq) / peak
                if dd > max_dd:
                    max_dd = dd
            if collect:
                tr_out.append(dict(day_idx=d, date=daily["date"][d],
                                   module=st["module"], preset=key,
                                   entry_ts=et, exit_ts=int(st["exit_ts"][i]),
                                   r=float(st["r"][i]), pnl=pnl, equity_after=eq))
            if eq <= 0:
                eq = 0.0
                break
            if day_start > 0 and (day_start - eq) / day_start * 100.0 >= 2.0:
                stopped_today = True
        if day_start > 0:
            dl = max(0.0, (day_start - eq) / day_start * 100.0)
            if dl > max_daily:
                max_daily = dl
            if dl >= 5.0:
                breach += 1
            prev_day_loss = dl
        if eq <= 0:
            eq = 0.0
            break
    net_usd = eq - R.INITIAL_EQUITY
    net_pct = net_usd / R.INITIAL_EQUITY * 100.0
    pf = gp / gl if gl > 0 else (999.0 if gp > 0 else 0.0)
    wr = wins / ntr * 100.0 if ntr else 0.0
    out = dict(final_equity=eq, net_pct=net_pct, net_usd=net_usd, trades=ntr,
               wins=wins, losses=losses, win_rate=wr, profit_factor=pf,
               max_dd_pct=max_dd * 100.0, max_daily_loss_pct=max_daily,
               breach_days=breach, avg_daily_usd=net_usd / float(period_days))
    out["prop_pass"] = bool(ntr > 0 and net_usd > 0 and out["max_dd_pct"] < 12.0 and
                            out["max_daily_loss_pct"] < 5.0 and breach == 0)
    return out, tr_out


def evaluate_cell(streams: Dict[str, Dict[str, object]], daily: Dict[str, object],
                  route: Sequence[Optional[str]], comps: Dict[str, Dict[str, object]],
                  hp: Dict[str, float], nd: int, is_end: int,
                  is_days: int, oos_days: int, full_days: int) -> List[Dict[str, object]]:
    """Evaluate all modes for one cell and return one row per mode."""
    base_elig = {k: static_mask(c, "ROUTER_ONLY", hp) for k, c in comps.items()}
    rows = []
    for mode in MODES:
        threshold = None
        if mode == "SCORE_THRESHOLD":
            best = None
            best_any = None
            for th in THRESHOLDS:
                e = {k: static_mask(c, mode, hp, th) for k, c in comps.items()}
                m, _ = R.simulate_route(route, streams, e, daily, 0, is_end, is_days)
                v = R.valid_is(m)
                sc = R.score_prop(m)
                if v and (best is None or sc > best[0]):
                    best = (sc, th)
                ka = (m["net_pct"] if m["trades"] >= 30 else -1e18, -m["max_dd_pct"])
                if best_any is None or ka > best_any[0]:
                    best_any = (ka, th)
            threshold = best[1] if best is not None else best_any[1]
            elig = {k: static_mask(c, mode, hp, threshold) for k, c in comps.items()}
            mis, _ = R.simulate_route(route, streams, elig, daily, 0, is_end, is_days)
            moos, _ = R.simulate_route(route, streams, elig, daily, is_end, nd, oos_days)
            mfull, _ = R.simulate_route(route, streams, elig, daily, 0, nd, full_days)
        elif mode == "VETO_STRICT":
            elig = base_elig
            mis, _ = simulate_strict(route, streams, elig, comps, daily, 0, is_end, is_days)
            moos, _ = simulate_strict(route, streams, elig, comps, daily, is_end, nd, oos_days)
            mfull, _ = simulate_strict(route, streams, elig, comps, daily, 0, nd, full_days)
        else:
            elig = base_elig if mode == "ROUTER_ONLY" else {k: static_mask(c, mode, hp) for k, c in comps.items()}
            mis, _ = R.simulate_route(route, streams, elig, daily, 0, is_end, is_days)
            moos, _ = R.simulate_route(route, streams, elig, daily, is_end, nd, oos_days)
            mfull, _ = R.simulate_route(route, streams, elig, daily, 0, nd, full_days)
        is_valid = R.valid_is(mis)
        if is_valid and mis["net_pct"] > 0 and moos["net_pct"] > 0 and moos["trades"] >= 30 and moos["prop_pass"]:
            verdict = "PASS_PROP_OOS"
        elif not is_valid:
            verdict = "FAIL_PROP"
        elif mis["net_pct"] <= 0 or not mis["prop_pass"]:
            verdict = "FAIL_IS"
        elif not moos["prop_pass"]:
            verdict = "FAIL_PROP_OOS"
        elif moos["net_pct"] <= 0:
            verdict = "FAIL_OOS"
        else:
            verdict = "WEAK"
        rows.append(dict(mode=mode, threshold=threshold,
                         is_net_pct=mis["net_pct"], is_profit_factor=mis["profit_factor"],
                         is_win_rate=mis["win_rate"], is_max_dd_pct=mis["max_dd_pct"],
                         is_trades=mis["trades"], is_avg_daily_usd=mis["avg_daily_usd"],
                         is_prop_pass=mis["prop_pass"], is_valid=is_valid,
                         oos_net_pct=moos["net_pct"], oos_profit_factor=moos["profit_factor"],
                         oos_win_rate=moos["win_rate"], oos_max_dd_pct=moos["max_dd_pct"],
                         oos_trades=moos["trades"], oos_avg_daily_usd=moos["avg_daily_usd"],
                         oos_prop_pass=moos["prop_pass"],
                         full_net_pct=mfull["net_pct"], full_trades=mfull["trades"],
                         verdict=verdict))
    return rows
