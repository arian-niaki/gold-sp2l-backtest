"""Module adapters for the multi-agent study.

Each adapter calls the existing repo engine where one exists:
  ORB, opening-range momentum, trend pullback, BTB/SP2L, S&D.
Fibonacci pullback has only a JavaScript engine (src/engine.mjs), so
``fib_module.py`` ports it.  Mean reversion is the Hummingbot-inspired module.
Every adapter returns trades with entry_ts, exit_ts, dir and R (1R = 1% risk).
"""
from __future__ import annotations

import sys
import datetime as dt
from pathlib import Path
from typing import Dict, List

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "python"))

import orb_11sym_engine as ORB
import or_momentum_engine as ORM
import trend_pullback_engine as TP
import run_or_momentum as ROM
import scalp_engine as SE
import run_btb as RBTB
import btb_engine as BTB
import snd_engine as SND
from multiagent.fib_module import fib_trades
from multiagent.meanrev import meanrev_trades

MODULES = ["orb", "or_momentum", "trend_pullback", "fib_pullback", "btb_sp2l", "snd", "mean_reversion"]
BASELINE_PRESET = {
    "orb": "orb_base",
    "or_momentum": "orm_base",
    "trend_pullback": "tp_base",
    "fib_pullback": "fib_V1",
    "btb_sp2l": "btb_3R",
    "snd": "snd_setforget",
    "mean_reversion": "mr_1p5",
}


def _se_spec(symbol: str) -> Dict[str, object]:
    if "3m" not in SE.TF_MIN:
        SE.TF_MIN["3m"] = 3
        SE.TIMEFRAMES.append(("3m", 3))
    return SE.BY_SYMBOL[symbol]


def _clean(trades: List[Dict[str, object]]) -> List[Dict[str, object]]:
    out = []
    for t in trades:
        e = int(t["entry_ts"])
        x = int(t["exit_ts"])
        r = float(t["r"])
        if not (np.isfinite(r)) or x <= e:
            continue
        out.append(dict(entry_ts=e, exit_ts=x, dir=int(t.get("dir", 0)), r=r))
    out.sort(key=lambda z: (z["entry_ts"], z["exit_ts"]))
    return out


def orb_streams(prep: Dict[str, object], tf_min: int) -> Dict[str, List[Dict[str, object]]]:
    cell = ORB.prepare_cell(prep, tf_min)
    cfgs = {
        "orb_base": ORB.BASELINE_CFG,
        "orb_tight": ORB.make_cfg(15, 0.0, 1.5, 2.0, 90, "none", "BOTH"),
        "orb_wide": ORB.make_cfg(60, 0.10, 2.0, 2.5, 180, "combo_vwap_htf1_prevny", "BOTH"),
    }
    out = {}
    n = int(prep["n_days"])
    for name, cfg in cfgs.items():
        _, tr = ORB.run_single(cell, cfg, 0, n, True)
        out[name] = _clean([dict(entry_ts=t["entry_ts"], exit_ts=t["exit_ts"],
                                 dir=t["direction"], r=t["r"]) for t in tr])
    return out


def orm_streams(prep: Dict[str, object], tf_min: int) -> Dict[str, List[Dict[str, object]]]:
    bars = ORM.build_cell(prep, tf_min, "et")
    pre = ORM.build_base_precomp(bars, bars["open_ms_range"])
    def mk(rm, wb, wr, rt, am, rr, xo, flt, md):
        sig = ORM.sig_index(ORM.RANGE_MINS.index(rm), ORM.WICK_BODY.index(wb),
                            ORM.WICK_RATIO.index(wr), ORM.RETEST_VALS.index(rt))
        return (sig, ORM.ATR_MULT.index(am), ORM.RR_VALS.index(rr),
                ORM.EXIT_OFFSETS.index(xo), ORM.FILTER_NAMES.index(flt),
                ORM.MODE_TO_INT[md], 1)
    base = ORM.baseline_cfg()[:6] + (1,)
    cfgs = {
        "orm_base": base,
        "orm_fast": mk(15, 0.09, 1.5, 1, 1.4, 2.0, 0, "htf1", "BOTH"),
        "orm_slow": mk(60, 0.20, 1.0, 0, 2.0, 3.0, 180, "combo_vwap_htf1_prevny", "BOTH"),
    }
    out = {}
    n = int(prep["n_days"])
    for name, cfg in cfgs.items():
        tr = ROM.detailed_trades(pre, cfg, 0, n)
        # R = trade P/L divided by the 1% planned risk at the time of entry.
        eq = ORM.INITIAL_EQUITY
        clean = []
        for t in tr:
            planned = eq * 0.01
            r = float(t["pnl"]) / planned if planned > 0 else 0.0
            et = int(dt.datetime.fromisoformat(t["entry_time_utc"]).timestamp() * 1000)
            xt = int(dt.datetime.fromisoformat(t["exit_time_utc"]).timestamp() * 1000)
            clean.append(dict(entry_ts=et, exit_ts=xt, dir=int(t["dir"]), r=r))
            eq += float(t["pnl"])
        out[name] = _clean(clean)
    return out


def tp_streams(prep: Dict[str, object], tf_min: int) -> Dict[str, List[Dict[str, object]]]:
    bars = TP.build_cell(prep, tf_min, "et")
    base = TP.BASELINE_CFG.copy()
    base[20] = 1.0
    wide = base.copy()
    wide[0] = 30.0
    wide[12] = 1.5
    wide[15] = 3.0
    filt = TP.make_filter_cfg(base, "combo_vwap_htf1_prevny")
    cfgs = {"tp_base": base, "tp_wide": wide, "tp_filtered": filt}
    out = {}
    n = int(bars["n_days"])
    for name, cfg in cfgs.items():
        _, tr = TP.simulate_one(bars, cfg, 0, n, TP.FULL_DAYS)
        out[name] = _clean([dict(entry_ts=t["entry_ts"], exit_ts=t["exit_ts"],
                                 dir=t["direction"], r=t["r"]) for t in tr])
    return out


def fib_streams(prep: Dict[str, object], tf_min: int) -> Dict[str, List[Dict[str, object]]]:
    raw1m = prep["raw"]
    bars = raw1m if tf_min == 1 else SE.resample(raw1m, tf_min)
    sym = prep["sym"]
    spec = dict(spread=float(sym["spread"]), commission_rt=float(sym["commission_rt"]),
                lot_size=float(sym["lot_size"]), leverage=10.0 if str(sym["tz"]) == "UTC" else 0.0)
    out = {}
    for name, dual in (("fib_V1", False), ("fib_V4", True)):
        out[name] = _clean(fib_trades(bars, spec, dual=dual))
    return out


def meanrev_streams(prep: Dict[str, object], tf_min: int) -> Dict[str, List[Dict[str, object]]]:
    bars = TP.build_cell(prep, tf_min, "et")
    spec = prep["sym"]
    out = {}
    for name, z, st, mh in (("mr_1p5", 1.5, 2.0, 32), ("mr_2p5", 2.5, 1.5, 16)):
        out[name] = _clean(meanrev_trades(bars, spec, z_entry=z, stop_atr=st, max_hold=mh))
    return out


def btb_streams(prep: Dict[str, object], tf_name: str, tf_min: int,
                raw1m: Dict[str, np.ndarray]) -> Dict[str, List[Dict[str, object]]]:
    spec = _se_spec(str(prep["sym"]["symbol"]))
    tf_ms = tf_min * 60000.0
    bars = raw1m if tf_min == 1 else SE.resample(raw1m, tf_min)
    o, h, l, c, ts = bars["open"], bars["high"], bars["low"], bars["close"], bars["ts"]
    n = len(c)
    atr = SE.wilder_atr(h, l, c, 14)
    adx, pdi, mdi = BTB.wilder_dmi(h, l, c, 14)
    htf_min = 60 if tf_name == "1m" else 240
    hstrict, hema = RBTB.htf_dirs(raw1m, ts, tf_ms, htf_min)
    pdh, pdl = RBTB.prev_day_levels(bars, tf_ms)
    month = SE.month_codes(ts, tf_ms)
    day = SE.day_index(ts, tf_ms)
    cap = n // 3 + 1024
    ev_bar = np.empty(cap, dtype=np.int64)
    ev_dir = np.empty(cap, dtype=np.int8)
    ev_entry = np.empty(cap); ev_stop = np.empty(cap); ev_risk = np.empty(cap)
    ev_sadx = np.empty(cap, dtype=np.uint8); ev_sleg = np.empty(cap, dtype=np.uint8)
    ev_hs = np.empty(cap, dtype=np.uint8); ev_he = np.empty(cap, dtype=np.uint8)
    ev_o10 = np.empty(cap, dtype=np.uint8); ev_o05 = np.empty(cap, dtype=np.uint8)
    ev_path = np.empty(cap, dtype=np.uint8)
    sname, sp = BTB.STRUCTURES[0]
    n_ev = BTB.gen_events(o, h, l, c, atr, adx, pdi, mdi, hstrict, hema, pdh, pdl,
                          sp["S"], sp["spike_atr"], sp["retest_window"], sp["leg_lookback"],
                          sp["retest_tol"], sp["invalid_atr"], sp["sl_buf"],
                          ev_bar, ev_dir, ev_entry, ev_stop, ev_risk,
                          ev_sadx, ev_sleg, ev_hs, ev_he, ev_o10, ev_o05, ev_path, cap)
    tgt_names = {n_: i for i, (n_, _) in enumerate(BTB.TGT_MODES)}
    presets = {
        "btb_3R": dict(ti=tgt_names["fixed_3R"], hi=0, oi=0, pi=0, si=0),
        "btb_adx": dict(ti=tgt_names["mom_adx"], hi=2, oi=0, pi=0, si=0),
        "btb_1R": dict(ti=tgt_names["fixed_1R"], hi=0, oi=0, pi=0, si=4),
    }
    out = {}
    tr_cap = n // 2 + 16
    monthly_eq = np.empty(60)
    for name, p in presets.items():
        tr_e = np.empty(tr_cap, dtype=np.int64)
        tr_x = np.empty(tr_cap, dtype=np.int64)
        tr_r = np.empty(tr_cap)
        res = BTB.sim_events(o, h, l, c, ts, float(tf_ms), float(BTB.SPLIT_MS), month, day,
                             ev_bar, ev_dir, ev_entry, ev_stop, ev_risk,
                             ev_sadx, ev_sleg, ev_hs, ev_he, ev_o10, ev_o05, ev_path,
                             n_ev, p["ti"], p["hi"], p["oi"], p["pi"], p["si"],
                             spec["spread"], spec["commission_rt"], spec["lot_size"],
                             spec["leverage"], monthly_eq, tr_e, tr_x, tr_r, 1)
        k = min(int(res[3]), tr_cap)
        out[name] = _clean([dict(entry_ts=int(tr_e[i]), exit_ts=int(tr_x[i]),
                                 dir=0, r=float(tr_r[i])) for i in range(k)])
    return out


def snd_streams(prep: Dict[str, object], tf_name: str,
                raw1m: Dict[str, np.ndarray], htf_cache: Dict[str, object]) -> Dict[str, List[Dict[str, object]]]:
    symbol = str(prep["sym"]["symbol"])
    spec = _se_spec(symbol)
    if symbol not in htf_cache:
        htf_cache[symbol] = SND.make_htf(raw1m, 240)
    htf = htf_cache[symbol]
    ev, ctx = SND.build_events(raw1m, tf_name, htf)
    presets = {
        "snd_setforget": dict(sid=0, target_mode=2, htf_mode=0),
        "snd_momentum": dict(sid=11, target_mode=2, htf_mode=2),
        "snd_engulf": dict(sid=1, target_mode=4, htf_mode=0),
    }
    out = {}
    for name, p in presets.items():
        sub = SND.compact(ev, SND.setup_mask(ev, p["sid"]))
        r = SND.run_sim(sub, ctx, spec, target_mode=p["target_mode"],
                        htf_mode=p["htf_mode"], want_trades=1)
        if "trades_list" not in r:
            out[name] = []
            continue
        e, x, rr = r["trades_list"]
        out[name] = _clean([dict(entry_ts=int(e[i]), exit_ts=int(x[i]),
                                 dir=0, r=float(rr[i])) for i in range(len(rr))])
    return out
