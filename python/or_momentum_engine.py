"""Opening Range MOMENTUM engine (11 symbols x 1m/3m/5m/15m). See REPORT_OR_MOMENTUM_11SYMBOLS.md for rules, timezone/DST handling and sizing.
"""
from __future__ import annotations

import datetime as dt
import math
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import numpy as np
from numba import njit, prange
from zoneinfo import ZoneInfo

import orb_11sym_engine as ORB

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = REPO_ROOT / "results" / "or_momentum"
INITIAL_EQUITY = 10_000.0
SWAP_PER_DAY = 0.00015
ET = ZoneInfo("America/New_York")

SYMBOLS = ORB.SYMBOLS
TIMEFRAMES = ORB.TIMEFRAMES
TF_MIN = ORB.TF_MIN
START_DATE = "2021-01-01"
END_DATE = "2025-12-30"
SPLIT_DATE = "2024-07-01"
IS_DAYS = 1277
OOS_DAYS = 548
FULL_DAYS = 1825

# Tick table used only for the quarter-tick candle stop mode.
TICKS = {
    "NDXUSD": 0.25, "DJIUSD": 1.0, "SPXUSD": 0.10, "DAXEUR": 0.25,
    "EURUSD": 0.0001, "XAUUSD": 0.01, "XAGUSD": 0.001, "BRNUSD": 0.01,
    "ETHUSD": 0.01, "LTCUSD": 0.001, "DSHUSD": 0.0001,
}

RANGE_MINS = [5, 15, 30, 60]
WICK_BODY = [0.05, 0.09, 0.20]
WICK_RATIO = [1.0, 1.5]
RETEST_VALS = [0, 1]                 # 0=off, 1=on
ATR_MULT = [0.8, 1.4, 2.0]
RR_VALS = [1.5, 2.0, 3.0]
EXIT_OFFSETS = [0, 60, 180]          # minutes before session close
FILTER_NAMES = [
    "none", "vwap", "htf1", "htf2", "htf3", "prev_ny", "prev_london",
    "prev_asia", "prev_day_hl", "prev_day_close", "combo_vwap_htf1",
    "combo_vwap_htf1_prevny", "combo_all",
]
STAGE_C_FILTER_IDXS = [0, 1, 2, 5, 11]
STAGE_C_MODES = [0, 1, -1]
MODE_NAMES = {0: "BOTH", 1: "BUY", -1: "SELL"}
MODE_TO_INT = {"BOTH": 0, "BUY": 1, "SELL": -1}

# Showcase baseline preset.
BASELINE = dict(range_min=5, wick_body=0.09, wick_ratio=1.5, retest=1,
                atr_mult=1.4, rr=2.0, exit_offset=0, filter="none", mode="BOTH",
                fixed_contracts=10.0, stop_mode="atr")
BASE_RI = RANGE_MINS.index(5)
BASE_WBI = WICK_BODY.index(0.09)
BASE_WRI = WICK_RATIO.index(1.5)
BASE_RTI = RETEST_VALS.index(1)
BASE_ATRI = ATR_MULT.index(1.4)
BASE_RRI = RR_VALS.index(2.0)
BASE_XI = EXIT_OFFSETS.index(0)
BASE_FI = FILTER_NAMES.index("none")
BASE_MODE = 0

GRID_METRIC_COLS = [
    "final_equity", "net_pct", "net_usd", "trades", "wins", "losses",
    "win_rate", "profit_factor", "max_dd_pct", "gross_profit", "gross_loss",
    "max_daily_loss_pct", "breach_days", "avg_daily_usd", "avg_trade_usd",
    "max_loss_streak",
]


def log(msg: str) -> None:
    print(msg, flush=True)


def write_csv(path: Path, rows: List[Dict[str, object]]) -> None:
    import csv
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    keys: List[str] = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            out = {}
            for k in keys:
                v = r.get(k, "")
                if isinstance(v, float):
                    out[k] = round(v, 6) if math.isfinite(v) else ""
                elif isinstance(v, (np.floating,)):
                    fv = float(v)
                    out[k] = round(fv, 6) if math.isfinite(fv) else ""
                elif isinstance(v, (np.integer,)):
                    out[k] = int(v)
                elif isinstance(v, (np.bool_,)):
                    out[k] = bool(v)
                else:
                    out[k] = v
            w.writerow(out)


def et_open_ms(dates: Sequence[str]) -> np.ndarray:
    """09:30 America/New_York on each date, converted to UTC epoch ms."""
    out = np.empty(len(dates), dtype=np.int64)
    for i, ds in enumerate(dates):
        y, m, d = [int(x) for x in ds.split("-")]
        local = dt.datetime(y, m, d, 9, 30, tzinfo=ET)
        out[i] = int(local.timestamp() * 1000)
    return out


def atr_wilder(h: np.ndarray, l: np.ndarray, c: np.ndarray, period: int = 14) -> np.ndarray:
    n = len(c)
    tr = np.empty(n, dtype=np.float64)
    tr[0] = h[0] - l[0]
    for i in range(1, n):
        pc = c[i - 1]
        tr[i] = max(h[i] - l[i], abs(h[i] - pc), abs(l[i] - pc))
    atr = np.empty(n, dtype=np.float64)
    atr[0] = tr[0]
    run = tr[0]
    for i in range(1, n):
        if i < period:
            run += tr[i]
            atr[i] = run / (i + 1)
        else:
            atr[i] = (atr[i - 1] * (period - 1) + tr[i]) / period
    return atr


def build_cell(prep: Dict[str, object], tf_min: int, open_mode: str = "et") -> Dict[str, object]:
    """Build TF bars and all no-lookahead arrays for one symbol/TF."""
    sym = prep["sym"]
    bars = ORB.build_tf_bars(prep["raw"], prep["days"], tf_min)
    bars["dates"] = prep["dates"]
    bars["is_end"] = int(prep["is_end"])
    bars["n_days"] = int(prep["n_days"])
    bars["tf_min"] = int(tf_min)
    bars["sym"] = sym
    bars["day_open_ms"] = prep["day_open_ms"]
    bars["day_close_ms"] = prep["day_close_ms"]
    bars["vwap_prev"] = ORB.build_vwap_prev(bars)
    bars["atr14"] = atr_wilder(bars["high"], bars["low"], bars["close"], 14)
    variant_tfs = [15, 30, 60] if tf_min < 15 else [30, 60, 60]
    hb = np.zeros((3, len(bars["close"])), dtype=np.bool_)
    hs = np.zeros((3, len(bars["close"])), dtype=np.bool_)
    for k, htf_tf in enumerate(variant_tfs):
        b, s = ORB.htf_flags_for_bars(bars["ts"], prep["htf"][htf_tf])
        hb[k] = b
        hs[k] = s
    bars["htf_buy"] = hb
    bars["htf_sell"] = hs
    for k, v in prep["prev"].items():
        bars[k] = v
    if open_mode == "et":
        bars["open_ms_range"] = et_open_ms(prep["dates"])
    else:
        bars["open_ms_range"] = prep["day_open_ms"]
    bars["open_mode"] = open_mode
    return bars


# --------------------------------------------------------------------------
# Numba kernels
# --------------------------------------------------------------------------

from or_momentum_kernels import (precompute_signals_numba, filter_pass_numba, precompute_exit_pnl_numba2, evaluate_grid_nb)


# --------------------------------------------------------------------------
# Python wrappers
# --------------------------------------------------------------------------

def sig_index(ri: int, wi: int, wj: int, rti: int) -> int:
    return (((ri * len(WICK_BODY) + wi) * len(WICK_RATIO) + wj) * len(RETEST_VALS) + rti)


def build_base_precomp(bars: Dict[str, object], open_ms: np.ndarray,
                       ranges=RANGE_MINS, wb_vals=WICK_BODY, wr_vals=WICK_RATIO,
                       rt_vals=RETEST_VALS, atr_mults=ATR_MULT, rr_vals=RR_VALS,
                       exit_offsets=EXIT_OFFSETS,
                       fixed_contracts: float = 10.0) -> Dict[str, object]:
    sym = bars["sym"]
    n_days = int(bars["n_days"])
    s_bar, s_dir, s_line, s_inv, s_raw, s_atr = precompute_signals_numba(
        bars["ts"], bars["open"], bars["high"], bars["low"], bars["close"],
        bars["day_start"], bars["day_end"], np.ascontiguousarray(open_ms, dtype=np.int64),
        np.asarray(ranges, dtype=np.int64), np.asarray(wb_vals, dtype=np.float64),
        np.asarray(wr_vals, dtype=np.float64), np.asarray(rt_vals, dtype=np.int64),
        bars["atr14"])
    fpass = filter_pass_numba(
        s_bar, s_dir, s_raw, n_days,
        bars["vwap_prev"], bars["htf_buy"], bars["htf_sell"],
        bars["prev_ny_hi"], bars["prev_ny_lo"], bars["prev_london_hi"], bars["prev_london_lo"],
        bars["prev_asia_hi"], bars["prev_asia_lo"], bars["prev_day_hi"], bars["prev_day_lo"],
        bars["prev_day_close"])
    exit_bar, exit_is_open = ORB.precompute_exit_bars_numba(
        bars["ts"], bars["day_start"], bars["day_end"], bars["day_close_ms"],
        np.asarray(exit_offsets, dtype=np.int64))
    spread, slip, comm_unit, lot_step, min_lot, max_lot, lev = ORB._sym_spec(sym)
    lot_size = float(sym["lot_size"])
    pnl, unit_pnl = precompute_exit_pnl_numba2(
        s_bar, s_dir, s_raw, s_atr,
        bars["open"], bars["high"], bars["low"], bars["close"],
        exit_bar, exit_is_open,
        np.asarray(atr_mults, dtype=np.float64), np.asarray(rr_vals, dtype=np.float64),
        spread, slip, comm_unit, lot_size, lot_step, lev, fixed_contracts, n_days)
    return dict(bars=bars, open_ms=np.ascontiguousarray(open_ms, dtype=np.int64),
                sig_bar=s_bar, sig_dir=s_dir, sig_line=s_line, sig_inv=s_inv,
                sig_raw=s_raw, sig_atr=s_atr, filter_pass=fpass, pnl=pnl,
                unit_pnl=unit_pnl, exit_bar=exit_bar, exit_is_open=exit_is_open,
                ranges=list(ranges), wb_vals=list(wb_vals), wr_vals=list(wr_vals),
                rt_vals=list(rt_vals), atr_mults=list(atr_mults), rr_vals=list(rr_vals),
                exit_offsets=list(exit_offsets), fixed_contracts=float(fixed_contracts),
                spread=spread, slip=slip, comm_unit=comm_unit, lot_step=lot_step, leverage=lev,
                n_atr=len(atr_mults), n_rr=len(rr_vals), n_exit=len(exit_offsets),
                n_days=n_days)


def evaluate_cfgs(pre: Dict[str, object], cfgs: Sequence[Sequence[int]],
                  d0: int, d1: int, period_days: int) -> np.ndarray:
    """cfgs = (sig_id, atr_idx, rr_idx, exit_idx, filter_idx, mode_int, sizing)."""
    m = len(cfgs)
    if m == 0:
        return np.zeros((0, 16), dtype=np.float64)
    arr = np.asarray(cfgs, dtype=np.int64)
    return evaluate_grid_nb(
        np.ascontiguousarray(arr[:, 0]), np.ascontiguousarray(arr[:, 1]),
        np.ascontiguousarray(arr[:, 2]), np.ascontiguousarray(arr[:, 3]),
        np.ascontiguousarray(arr[:, 4]), np.ascontiguousarray(arr[:, 5]),
        np.ascontiguousarray(arr[:, 6]),
        int(d0), int(d1), float(period_days), pre["pnl"], pre["unit_pnl"],
        pre["sig_dir"], pre["sig_atr"], pre["sig_raw"], pre["filter_pass"],
        int(pre["n_atr"]), int(pre["n_rr"]), int(pre["n_exit"]),
        int(FILTER_NAMES.__len__()), INITIAL_EQUITY,
        np.asarray(pre["atr_mults"], dtype=np.float64),
        float(pre["spread"]), float(pre["slip"]), float(pre["comm_unit"]),
        float(pre["lot_step"]), float(pre["leverage"]))


def baseline_cfg() -> Tuple[int, int, int, int, int, int, int]:
    return (sig_index(BASE_RI, BASE_WBI, BASE_WRI, BASE_RTI),
            BASE_ATRI, BASE_RRI, BASE_XI, BASE_FI, BASE_MODE, 0)


def cfg_to_dict(cfg: Sequence[int], ranges=RANGE_MINS, wb_vals=WICK_BODY,
                wr_vals=WICK_RATIO, rt_vals=RETEST_VALS, atr_mults=ATR_MULT,
                rr_vals=RR_VALS, exit_offsets=EXIT_OFFSETS,
                filter_names=FILTER_NAMES) -> Dict[str, object]:
    sig, ai, ri, xi, fi, md, sz = [int(v) for v in cfg]
    n_wb, n_wr, n_rt = len(wb_vals), len(wr_vals), len(rt_vals)
    rti = sig % n_rt
    t = sig // n_rt
    wj = t % n_wr
    t //= n_wr
    wi = t % n_wb
    ri_range = t // n_wb
    return dict(
        range_min=ranges[ri_range], wick_body=wb_vals[wi], wick_ratio=wr_vals[wj],
        retest=rt_vals[rti], atr_mult=atr_mults[ai], rr=rr_vals[ri],
        exit_offset=exit_offsets[xi], filter=filter_names[fi],
        mode=MODE_NAMES[md], stop_mode="atr",
        sizing=("fixed_10_contracts" if sz == 0 else "risk_1pct"),
        fixed_contracts=(10.0 if sz == 0 else 0.0), risk_pct=(0.0 if sz == 0 else 1.0),
        sig_id=sig, atr_idx=ai, rr_idx=ri, exit_idx=xi, filter_idx=fi, mode_int=md,
        sizing_idx=sz,
    )


def stage_c_grid() -> List[Tuple[int, int, int, int, int, int, int]]:
    cfgs = []
    for ri in range(len(RANGE_MINS)):
        for wi in range(len(WICK_BODY)):
            for wj in range(len(WICK_RATIO)):
                for rti in range(len(RETEST_VALS)):
                    sig = sig_index(ri, wi, wj, rti)
                    for ai in range(len(ATR_MULT)):
                        for rri in range(len(RR_VALS)):
                            for xi in range(len(EXIT_OFFSETS)):
                                for fi in STAGE_C_FILTER_IDXS:
                                    for md in STAGE_C_MODES:
                                        for sz in (0, 1):
                                            cfgs.append((sig, ai, rri, xi, fi, md, sz))
    return cfgs


def wf_refit_grid() -> List[Tuple[int, int, int, int, int, int, int]]:
    """1,296-config walk-forward refit grid: ranges 5/15/60, wb .09/.20,
    wr 1.0/1.5, retest on/off, ATR 0.8/1.4/2.0, RR 1.5/2/3, exit offset 0,
    filters none/htf1/combo_vwap_htf1_prevny, BOTH, fixed 10 or 1% risk."""
    cfgs = []
    for ri in [RANGE_MINS.index(x) for x in (5, 15, 60)]:
        for wi in [WICK_BODY.index(x) for x in (0.09, 0.20)]:
            for wj in range(len(WICK_RATIO)):
                for rti in range(len(RETEST_VALS)):
                    sig = sig_index(ri, wi, wj, rti)
                    for ai in range(len(ATR_MULT)):
                        for rri in range(len(RR_VALS)):
                            for fi in [FILTER_NAMES.index("none"), FILTER_NAMES.index("htf1"),
                                       FILTER_NAMES.index("combo_vwap_htf1_prevny")]:
                                for sz in (0, 1):
                                    cfgs.append((sig, ai, rri, EXIT_OFFSETS.index(0), fi, 0, sz))
    assert len(cfgs) == 1296, len(cfgs)
    return cfgs


def pass_prop(m: np.ndarray) -> bool:
    # columns: 2 net_usd, 8 max_dd, 11 max_daily, 12 breach
    return bool(m[2] > 0.0 and m[8] < 12.0 and m[11] < 5.0 and m[12] == 0)


def score_prop(m: np.ndarray) -> float:
    return float(m[1] - 3.0 * max(0.0, m[8] - 8.0) - 3.0 * max(0.0, m[11] - 4.0))


def valid_is(m: np.ndarray) -> bool:
    return bool(m[3] >= 30 and m[8] < 12.0 and m[11] < 5.0 and m[12] == 0)
