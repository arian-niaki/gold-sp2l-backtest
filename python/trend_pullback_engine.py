"""Python port of the Topstep50K R3 trend-pullback strategy (11 symbols x 1m/3m/5m/15m).

The Rust source is files/topstep50k_r3_trend_pullback.rq.txt.  All defaults and
rule branches follow that file.  The data has no volume, so the RTH VWAP is the
equal-weight cumulative typical price (H+L+C)/3 from the session open through
the current bar.  Two session clocks are supported:
  * et  : 09:30-16:00 America/New_York on ET weekdays for every symbol.
  * own : each symbol's own session open/close; clock offsets are from its open.
"""
from __future__ import annotations

import datetime as dt
import math
from bisect import bisect_left
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import numpy as np
from zoneinfo import ZoneInfo

import orb_11sym_engine as ORB
from trend_pullback_kernels import INITIAL_EQUITY, evaluate_grid_nb, prep_bars_nb, sim_cfg

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data" / "raw1m"
OUT_DIR = REPO_ROOT / "results" / "trend_pullback"
ET = ZoneInfo("America/New_York")

SYMBOLS = ORB.SYMBOLS
BY_SYMBOL = ORB.BY_SYMBOL
TIMEFRAMES = ORB.TIMEFRAMES
TF_MIN = ORB.TF_MIN
START_DATE = "2021-01-01"
END_DATE = "2025-12-30"
SPLIT_DATE = "2024-07-01"
IS_DAYS = 1277
OOS_DAYS = 548
FULL_DAYS = 1825

TICKS = {
    "NDXUSD": 0.25, "DJIUSD": 1.0, "SPXUSD": 0.10, "DAXEUR": 0.25,
    "EURUSD": 0.0001, "XAUUSD": 0.01, "XAGUSD": 0.001, "BRNUSD": 0.01,
    "ETHUSD": 0.01, "LTCUSD": 0.001, "DSHUSD": 0.0001,
}

EMA_LENS = [9, 13, 20, 34]
SWING_NS = [4, 8, 12]
TREND_OFFS = [30, 60, 90]             # minutes after session open
JUDGE_MODES = [0, 1]
TREND_K = [0.0, 0.5, 1.0]
RANGE_POS = [0.35, 0.5, 0.65]
PB_TOL = [0.5, 1.25, 2.0]
PB_REFS = [0, 1]                       # 0 = EMA, 1 = VWAP (Rust default 1)
VWAP_GATE = [0, 1]
CONT_ATR = [0.0, 0.10, 0.25]           # optimisation extension; 0 = Rust rule
STOP_MODE = [0, 1]                     # 0 swing, 1 ATR
ATR_MULT = [0.75, 1.0, 1.5]
STOP_BUF = [0.0, 0.1, 0.25]
MIN_STOP_ATR = [0.25, 0.5, 1.0]
MAX_STOP_PTS = [0.0, 40.0, 80.0, 200.0]
RR_VALS = [1.5, 2.0, 3.0]
LAST_ENTRY_OFFS = [150, 180, 270]      # minutes after session open
FLATTEN_BEFORE_CLOSE = [10, 30, 60]    # minutes before session close
STAGE_C_FILTER_IDXS = [0, 1, 2, 5, 11, 12]
MODES = [0, 1, -1]
MODE_NAMES = {0: "BOTH", 1: "BUY", -1: "SELL"}
MODE_TO_INT = {"BOTH": 0, "BUY": 1, "SELL": -1}

FILTER_NAMES = [
    "none", "vwap", "htf1", "htf2", "htf3", "prev_ny", "prev_london",
    "prev_asia", "prev_day_hl", "prev_day_close", "combo_vwap_htf1",
    "combo_vwap_htf1_prevny", "combo_all",
]
FILTER_DESCRIPTIONS = {
    "none": "No extra filter.",
    "vwap": "Signal-bar close on the trend side of current session VWAP (same as baseline vwap_gate=1).",
    "htf1": "Last completed 15m bar (30m on 15m cell) close > EMA20 and > open for long; reverse for short.",
    "htf2": "Last completed 30m bar (60m on 15m cell) close > EMA20 and > open for long; reverse for short.",
    "htf3": "Last completed 60m bar close > EMA20 and > open for long; reverse for short.",
    "prev_ny": "Previous session's fixed-UTC NY window (12:00-21:00) high/low breakout.",
    "prev_london": "Previous session's fixed-UTC London window (07:00-12:00) high/low breakout.",
    "prev_asia": "Previous session's fixed-UTC Asia window (00:00-07:00) high/low breakout.",
    "prev_day_hl": "Previous session high/low breakout.",
    "prev_day_close": "Signal close above/below previous session close.",
    "combo_vwap_htf1": "VWAP + HTF1.",
    "combo_vwap_htf1_prevny": "VWAP + HTF1 + previous NY high/low.",
    "combo_all": "VWAP + HTF1 + previous NY high/low + previous session high/low.",
}

METRIC_COLS = [
    "final_equity", "net_pct", "net_usd", "trades", "wins", "losses",
    "win_rate", "profit_factor", "max_dd_pct", "gross_profit", "gross_loss",
    "max_daily_loss_pct", "breach_days", "avg_daily_usd", "avg_trade_usd",
    "max_loss_streak",
]

# Ported defaults.  Original dollar guard values are for a Topstep 50K account;
# Stage A keeps them on the 10K test account (documented in the report).
BASELINE = dict(
    clock="et", trend_off=60, judge_mode=1, trend_k=0.0, range_pos=0.5,
    ema_len=13, pb_tol=1.25, pb_ref=1, vwap_gate=1, cont_atr=0.0,
    stop_mode=1, swing_n=8, stop_buf=0.1, atr_mult=1.0,
    min_stop_atr=0.5, max_stop_pts=80.0, rr=2.0,
    last_entry_off=180, flatten_before_close=10,
    filter="none", mode="BOTH", sizing="risk_usd",
    risk_usd=400.0, max_contracts=50, cost_rt=3.0,
    daily_loss_stop=800.0, daily_profit_cap=1000.0,
    max_trades_day=1, max_losses_day=2,
    allow_long=True, allow_short=True,
)

# Config matrix columns (float64).
CFG_COLS = [
    "trend_off", "judge_mode", "trend_k", "range_pos", "ema_idx", "pb_tol",
    "pb_ref", "vwap_gate", "cont_atr", "stop_mode", "swing_idx", "stop_buf",
    "atr_mult", "min_stop_atr", "max_stop_pts", "rr", "last_entry_off",
    "flatten_idx", "filter_idx", "mode", "sizing_mode",
]
CFG_EMA_IDX = EMA_LENS.index(13)
CFG_SWING_IDX = SWING_NS.index(8)
BASELINE_CFG = np.array([
    60.0, 1.0, 0.0, 0.5, float(CFG_EMA_IDX), 1.25, 1.0, 1.0, 0.0,
    1.0, float(CFG_SWING_IDX), 0.1, 1.0, 0.5, 80.0, 2.0, 180.0,
    float(FLATTEN_BEFORE_CLOSE.index(10)), float(FILTER_NAMES.index("none")),
    0.0, 0.0,
], dtype=np.float64)


def dow(y: int, m: int, d: int) -> int:
    t = [0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4]
    yy = y - 1 if m < 3 else y
    return (yy + yy // 4 - yy // 100 + yy // 400 + t[m - 1] + d) % 7


def nth_wd(y: int, m: int, wd: int, n: int) -> int:
    return 1 + (wd - dow(y, m, 1) + 7) % 7 + 7 * (n - 1)


def good_friday(y: int) -> Tuple[int, int]:
    a = y % 19
    b = y // 100
    c = y % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = (h + l - 7 * m + 114) % 31 + 1
    if day > 2:
        return month, day - 2
    return month - 1, 31 + day - 2


def short_session(date_u32: int) -> bool:
    y = date_u32 // 10000
    m = (date_u32 // 100) % 100
    d = date_u32 % 100
    w = dow(y, m, d)
    gm, gd = good_friday(y)
    if m == gm and d == gd:
        return True
    if m == 1:
        return d == 1 or (d == 2 and w == 1) or d == nth_wd(y, 1, 1, 3)
    if m == 2:
        return d == nth_wd(y, 2, 1, 3)
    if m == 5:
        return w == 1 and d + 7 > 31
    if m == 6:
        return d == 19 or (d == 18 and w == 5) or (d == 20 and w == 1)
    if m == 7:
        return d == 3 or d == 4 or (d == 5 and w == 1)
    if m == 9:
        return d == nth_wd(y, 9, 1, 1)
    if m == 11:
        tg = nth_wd(y, 11, 4, 4)
        return d == tg or d == tg + 1
    if m == 12:
        return d == 24 or d == 25 or (d == 26 and w == 1)
    return False


def _session_for_day(cur: dt.date, sym: Dict[str, object], clock: str) -> Tuple[int, int]:
    if clock == "et":
        o = dt.datetime(cur.year, cur.month, cur.day, 9, 30, tzinfo=ET)
        c = dt.datetime(cur.year, cur.month, cur.day, 16, 0, tzinfo=ET)
        return int(o.timestamp() * 1000), int(c.timestamp() * 1000)
    return ORB._session_utc_ms(cur, str(sym["tz"]), str(sym["sess_open"]), str(sym["sess_close"]))


def build_clock_days(raw: Dict[str, np.ndarray], sym: Dict[str, object], clock: str) -> List[Dict[str, object]]:
    ts = raw["ts"]
    is_crypto = str(sym["tz"]) == "UTC"
    cur = dt.date(2021, 1, 1)
    end = dt.date(2025, 12, 30)
    days: List[Dict[str, object]] = []
    while cur <= end:
        if clock == "et":
            if cur.weekday() >= 5:
                cur += dt.timedelta(days=1)
                continue
        else:
            if cur.weekday() >= 5 and not is_crypto:
                cur += dt.timedelta(days=1)
                continue
        oms, cms = _session_for_day(cur, sym, clock)
        a = int(np.searchsorted(ts, oms, side="left"))
        b = int(np.searchsorted(ts, cms, side="left"))
        if b - a >= 30:
            days.append(dict(date=cur.isoformat(), dow=cur.weekday(), open_ms=oms, close_ms=cms,
                             start=a, end=b))
        cur += dt.timedelta(days=1)
    return days


def _ema(values: np.ndarray, period: int) -> np.ndarray:
    n = len(values)
    out = np.empty(n, dtype=np.float64)
    if n == 0:
        return out
    alpha = 2.0 / (period + 1.0)
    out[0] = values[0]
    for i in range(1, n):
        out[i] = alpha * values[i] + (1.0 - alpha) * out[i - 1]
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


def _rolling_low(values: np.ndarray, n: int) -> np.ndarray:
    out = np.empty(len(values), dtype=np.float64)
    for i in range(len(values)):
        a = max(0, i - n + 1)
        out[i] = float(np.min(values[a:i + 1]))
    return out


def _rolling_high(values: np.ndarray, n: int) -> np.ndarray:
    out = np.empty(len(values), dtype=np.float64)
    for i in range(len(values)):
        a = max(0, i - n + 1)
        out[i] = float(np.max(values[a:i + 1]))
    return out


def _daily_atr_prev(raw: Dict[str, np.ndarray], days: List[Dict[str, object]]) -> np.ndarray:
    n = len(days)
    out = np.full(n, np.nan, dtype=np.float64)
    if n == 0:
        return out
    dh = np.empty(n, dtype=np.float64)
    dl = np.empty(n, dtype=np.float64)
    dc = np.empty(n, dtype=np.float64)
    o1, h1, l1, c1 = raw["open"], raw["high"], raw["low"], raw["close"]
    for d, rec in enumerate(days):
        a, b = int(rec["start"]), int(rec["end"])
        dh[d] = float(np.max(h1[a:b]))
        dl[d] = float(np.min(l1[a:b]))
        dc[d] = float(c1[b - 1])
    tr = np.empty(n, dtype=np.float64)
    tr[0] = dh[0] - dl[0]
    for d in range(1, n):
        pc = dc[d - 1]
        tr[d] = max(dh[d] - dl[d], abs(dh[d] - pc), abs(dl[d] - pc))
    atr = np.empty(n, dtype=np.float64)
    atr[0] = tr[0]
    run = tr[0]
    for d in range(1, n):
        if d < 14:
            run += tr[d]
            atr[d] = run / (d + 1)
        else:
            atr[d] = (atr[d - 1] * 13.0 + tr[d]) / 14.0
    for d in range(1, n):
        if d - 1 >= 14:
            out[d] = atr[d - 1]
    return out


def build_cell(prep: Dict[str, object], tf_min: int, clock: str = "et") -> Dict[str, object]:
    sym = prep["sym"]
    raw = prep["raw"]
    days = build_clock_days(raw, sym, clock)
    bars = ORB.build_tf_bars(raw, days, tf_min)
    n_days = len(days)
    bars["dates"] = [str(d["date"]) for d in days]
    bars["n_days"] = n_days
    bars["tf_min"] = tf_min
    bars["sym"] = sym
    bars["clock"] = clock
    n_bars = len(bars["close"])
    (day_idx, offsets, rth_open, hi_cur, lo_cur, vwap, ema, low_min, high_max,
     atr) = prep_bars_nb(
        np.ascontiguousarray(bars["ts"], dtype=np.int64),
        np.ascontiguousarray(bars["open"], dtype=np.float64),
        np.ascontiguousarray(bars["high"], dtype=np.float64),
        np.ascontiguousarray(bars["low"], dtype=np.float64),
        np.ascontiguousarray(bars["close"], dtype=np.float64),
        np.ascontiguousarray(bars["day_start"], dtype=np.int64),
        np.ascontiguousarray(bars["day_end"], dtype=np.int64),
        np.ascontiguousarray([int(d["open_ms"]) for d in days], dtype=np.int64),
        np.ascontiguousarray(EMA_LENS, dtype=np.float64),
        np.ascontiguousarray(SWING_NS, dtype=np.float64))
    prev = ORB.build_prev_levels(raw, days)
    htf = ORB.build_htf_series(raw, days)
    variant_tfs = [15, 30, 60] if tf_min < 15 else [30, 60, 60]
    htf_buy = np.zeros((3, n_bars), dtype=np.bool_)
    htf_sell = np.zeros((3, n_bars), dtype=np.bool_)
    for k, htf_tf in enumerate(variant_tfs):
        hb, hs = ORB.htf_flags_for_bars(bars["ts"], htf[htf_tf])
        htf_buy[k] = hb
        htf_sell[k] = hs
    # Flatten exit bars: first bar with ts >= close_ms - flatten minutes.
    n_exit = len(FLATTEN_BEFORE_CLOSE)
    exit_bar = np.full((n_exit, n_days), -1, dtype=np.int64)
    exit_is_open = np.zeros((n_exit, n_days), dtype=np.int64)
    for xi, fm in enumerate(FLATTEN_BEFORE_CLOSE):
        for d, rec in enumerate(days):
            a, b = int(bars["day_start"][d]), int(bars["day_end"][d])
            if b <= a:
                continue
            xms = int(rec["close_ms"]) - fm * 60000
            found = -1
            for k in range(a, b):
                if int(bars["ts"][k]) >= xms:
                    found = k
                    break
            if found >= 0:
                exit_bar[xi, d] = found
                exit_is_open[xi, d] = 1
            else:
                exit_bar[xi, d] = b - 1
                exit_is_open[xi, d] = 0
    short = np.zeros(n_days, dtype=np.bool_)
    for d, rec in enumerate(days):
        ds = str(rec["date"]).replace("-", "")
        short[d] = short_session(int(ds))
    bars.update(
        day_idx=np.ascontiguousarray(day_idx), offsets=np.ascontiguousarray(offsets),
        rth_open=rth_open, hi_cur=hi_cur, lo_cur=lo_cur, vwap=vwap, atr=atr,
        ema=ema, low_min=low_min, high_max=high_max,
        datr_prev=_daily_atr_prev(raw, days),
        prev_ny_hi=prev["prev_ny_hi"], prev_ny_lo=prev["prev_ny_lo"],
        prev_london_hi=prev["prev_london_hi"], prev_london_lo=prev["prev_london_lo"],
        prev_asia_hi=prev["prev_asia_hi"], prev_asia_lo=prev["prev_asia_lo"],
        prev_day_hi=prev["prev_day_hi"], prev_day_lo=prev["prev_day_lo"],
        prev_day_close=prev["prev_day_close"],
        htf_buy=htf_buy, htf_sell=htf_sell, short_day=short,
        exit_bar=exit_bar, exit_is_open=exit_is_open,
        is_end=bisect_left([str(d["date"]) for d in days], SPLIT_DATE),
        day_open_ms=np.ascontiguousarray([int(d["open_ms"]) for d in days], dtype=np.int64),
        day_close_ms=np.ascontiguousarray([int(d["close_ms"]) for d in days], dtype=np.int64),
    )
    return bars


def cfg_matrix(cfgs: Sequence[Sequence[float]]) -> np.ndarray:
    if len(cfgs) == 0:
        return np.zeros((0, len(CFG_COLS)), dtype=np.float64)
    out = np.asarray(cfgs, dtype=np.float64)
    if out.ndim == 1:
        out = out.reshape(1, -1)
    return np.ascontiguousarray(out)


def _sim_args(bars: Dict[str, object]):
    sym = bars["sym"]
    spread, slip, comm_unit, lot_step, min_lot, max_lot, lev = ORB._sym_spec(sym)
    tick = float(TICKS[str(sym["symbol"])])
    lot_size = float(sym["lot_size"])
    return dict(
        o=bars["open"], h=bars["high"], l=bars["low"], c=bars["close"],
        offsets=bars["offsets"], day_start=bars["day_start"], day_end=bars["day_end"],
        day_idx=bars["day_idx"], rth_open=bars["rth_open"], hi_cur=bars["hi_cur"],
        lo_cur=bars["lo_cur"], vwap=bars["vwap"], atr=bars["atr"], ema=bars["ema"],
        low_min=bars["low_min"], high_max=bars["high_max"], datr_prev=bars["datr_prev"],
        prev_ny_hi=bars["prev_ny_hi"], prev_ny_lo=bars["prev_ny_lo"],
        prev_london_hi=bars["prev_london_hi"], prev_london_lo=bars["prev_london_lo"],
        prev_asia_hi=bars["prev_asia_hi"], prev_asia_lo=bars["prev_asia_lo"],
        prev_day_hi=bars["prev_day_hi"], prev_day_lo=bars["prev_day_lo"],
        prev_day_close=bars["prev_day_close"], htf_buy=bars["htf_buy"],
        htf_sell=bars["htf_sell"], short_day=bars["short_day"],
        exit_bar=bars["exit_bar"], exit_is_open=bars["exit_is_open"],
        ema_lens=np.ascontiguousarray(EMA_LENS, dtype=np.float64),
        swing_ns=np.ascontiguousarray(SWING_NS, dtype=np.float64),
        spread=float(spread), slip=float(slip), comm_unit=float(comm_unit),
        lot_size=float(lot_size), lot_step=float(lot_step), tick=tick, leverage=float(lev),
        risk_usd=float(BASELINE["risk_usd"]), max_contracts=float(BASELINE["max_contracts"]),
        cost_rt=float(BASELINE["cost_rt"]), daily_loss_stop=float(BASELINE["daily_loss_stop"]),
        daily_profit_cap=float(BASELINE["daily_profit_cap"]),
    )


def _arg_tuple(bars: Dict[str, object]):
    a = _sim_args(bars)
    return (a["o"], a["h"], a["l"], a["c"], a["offsets"], a["day_start"], a["day_end"],
            a["day_idx"], a["rth_open"], a["hi_cur"], a["lo_cur"], a["vwap"], a["atr"],
            a["ema"], a["low_min"], a["high_max"], a["datr_prev"],
            a["prev_ny_hi"], a["prev_ny_lo"], a["prev_london_hi"], a["prev_london_lo"],
            a["prev_asia_hi"], a["prev_asia_lo"], a["prev_day_hi"], a["prev_day_lo"],
            a["prev_day_close"], a["htf_buy"], a["htf_sell"], a["short_day"],
            a["exit_bar"], a["exit_is_open"], a["ema_lens"], a["swing_ns"],
            a["spread"], a["slip"], a["comm_unit"], a["lot_size"], a["lot_step"], a["tick"], a["leverage"],
            a["risk_usd"], a["max_contracts"], a["cost_rt"], a["daily_loss_stop"],
            a["daily_profit_cap"])


def evaluate_grid(bars: Dict[str, object], cfgs: Sequence[Sequence[float]],
                  d0: int, d1: int, period_days: int) -> np.ndarray:
    mat = cfg_matrix(cfgs)
    if mat.shape[0] == 0:
        return np.zeros((0, 16), dtype=np.float64)
    return evaluate_grid_nb(mat, *_arg_tuple(bars), int(d0), int(d1), float(period_days))


def metrics_dict(row: Sequence[float]) -> Dict[str, float]:
    d = {k: float(row[i]) for i, k in enumerate(METRIC_COLS)}
    d["trades"] = int(round(d["trades"]))
    d["wins"] = int(round(d["wins"]))
    d["losses"] = int(round(d["losses"]))
    d["breach_days"] = int(round(d["breach_days"]))
    d["max_loss_streak"] = int(round(d["max_loss_streak"]))
    d["prop_pass"] = bool(d["trades"] > 0 and d["max_dd_pct"] < 12.0 and d["max_daily_loss_pct"] < 5.0)
    return d


def simulate_one(bars: Dict[str, object], cfg: Sequence[float], d0: int, d1: int,
                 period_days: int) -> Tuple[Dict[str, float], List[Dict[str, object]]]:
    mat = cfg_matrix([cfg])
    a = _sim_args(bars)
    cap = max(8, d1 - d0 + 5)
    tr_day = np.zeros(cap, dtype=np.int64)
    tr_dir = np.zeros(cap, dtype=np.int64)
    tr_entry_bar = np.zeros(cap, dtype=np.int64)
    tr_exit_bar = np.zeros(cap, dtype=np.int64)
    tr_entry_px = np.zeros(cap, dtype=np.float64)
    tr_exit_px = np.zeros(cap, dtype=np.float64)
    tr_units = np.zeros(cap, dtype=np.float64)
    tr_qty = np.zeros(cap, dtype=np.float64)
    tr_sl_dist = np.zeros(cap, dtype=np.float64)
    tr_tp_dist = np.zeros(cap, dtype=np.float64)
    tr_tgt_dist = np.zeros(cap, dtype=np.float64)
    tr_pnl = np.zeros(cap, dtype=np.float64)
    tr_r = np.zeros(cap, dtype=np.float64)
    tr_equity = np.zeros(cap, dtype=np.float64)
    tr_exit_reason = np.zeros(cap, dtype=np.int64)
    tr_cost = np.zeros(cap, dtype=np.float64)
    tr_entry_raw = np.zeros(cap, dtype=np.float64)
    tr_sl_raw = np.zeros(cap, dtype=np.float64)
    tr_tp_raw = np.zeros(cap, dtype=np.float64)
    tr_risk_amt = np.zeros(cap, dtype=np.float64)
    res = sim_cfg(mat[0], *_arg_tuple(bars), int(d0), int(d1), float(period_days), 1,
                  tr_day, tr_dir, tr_entry_bar, tr_exit_bar, tr_entry_px, tr_exit_px,
                  tr_units, tr_qty, tr_sl_dist, tr_tp_dist, tr_tgt_dist, tr_pnl, tr_r,
                  tr_equity, tr_exit_reason, tr_cost, tr_entry_raw, tr_sl_raw, tr_tp_raw,
                  tr_risk_amt)
    m = metrics_dict(res)
    trades: List[Dict[str, object]] = []
    if m["trades"] > 0:
        n = min(m["trades"], cap)
        for k in range(n):
            d = int(tr_day[k])
            b = int(tr_entry_bar[k])
            xb = int(tr_exit_bar[k])
            trades.append(dict(
                day_idx=d, date=bars["dates"][d], direction=int(tr_dir[k]),
                entry_bar=b, exit_bar=xb,
                entry_ts=int(bars["ts"][b]), exit_ts=int(bars["ts"][xb]),
                entry_px=float(tr_entry_px[k]), exit_px=float(tr_exit_px[k]),
                entry_raw=float(tr_entry_raw[k]), sl_raw=float(tr_sl_raw[k]),
                tp_raw=float(tr_tp_raw[k]), qty=float(tr_qty[k]), units=float(tr_units[k]),
                sl_dist=float(tr_sl_dist[k]), tp_dist=float(tr_tp_dist[k]),
                pnl=float(tr_pnl[k]), r=float(tr_r[k]), equity_after=float(tr_equity[k]),
                exit_reason=int(tr_exit_reason[k]), cost=float(tr_cost[k]),
                risk_amt=float(tr_risk_amt[k]),
            ))
    return m, trades


def decode_cfg(cfg: Sequence[float]) -> Dict[str, object]:
    c = [float(x) for x in cfg]
    return dict(
        trend_off=int(c[0]), judge_mode=int(c[1]), trend_k=c[2], range_pos=c[3],
        ema_len=EMA_LENS[int(c[4])], pb_tol=c[5],
        pb_ref="VWAP" if int(c[6]) == 1 else "EMA", vwap_gate=int(c[7]),
        cont_atr=c[8], stop_mode="ATR" if int(c[9]) == 1 else "swing",
        swing_n=SWING_NS[int(c[10])], stop_buf=c[11], atr_mult=c[12],
        min_stop_atr=c[13], max_stop_pts=c[14], rr=c[15],
        last_entry_off=int(c[16]),
        flatten_before_close=FLATTEN_BEFORE_CLOSE[int(c[17])],
        filter=FILTER_NAMES[int(c[18])], mode=MODE_NAMES[int(c[19])],
        sizing=("risk_usd_400" if int(c[20]) == 0 else "risk_1pct"),
    )


def cfg_literal(cfg: Sequence[float]) -> str:
    p = decode_cfg(cfg)
    return (f"{p['trend_off']}m/{p['judge_mode']}/{p['trend_k']}/{p['range_pos']}/"
            f"{p['ema_len']}/{p['pb_tol']}/{p['pb_ref']}/gate{p['vwap_gate']}/"
            f"cont{p['cont_atr']}/{p['stop_mode']}{p['swing_n']}/{p['stop_buf']}/"
            f"{p['atr_mult']}/{p['min_stop_atr']}/{p['max_stop_pts']}/{p['rr']}/"
            f"{p['last_entry_off']}/{p['flatten_before_close']}/{p['filter']}/"
            f"{p['mode']}/{p['sizing']}")


def make_filter_cfg(base_cfg: Sequence[float], filter_name: str) -> np.ndarray:
    c = np.array(base_cfg, dtype=np.float64, copy=True)
    c[18] = float(FILTER_NAMES.index(filter_name))
    return c


def random_cfgs(n: int, seed: int, include_baseline: bool = True) -> List[np.ndarray]:
    import random
    rng = random.Random(seed)
    out: List[np.ndarray] = []
    seen = set()
    if include_baseline:
        b = BASELINE_CFG.copy()
        b[20] = 1.0
        out.append(b)
        seen.add(tuple(b.tolist()))
    tries = 0
    while len(out) < n and tries < n * 50:
        tries += 1
        c = np.array([
            rng.choice(TREND_OFFS), rng.choice(JUDGE_MODES), rng.choice(TREND_K),
            rng.choice(RANGE_POS), float(rng.randrange(len(EMA_LENS))),
            rng.choice(PB_TOL), rng.choice(PB_REFS), rng.choice(VWAP_GATE),
            rng.choice(CONT_ATR), rng.choice(STOP_MODE), float(rng.randrange(len(SWING_NS))),
            rng.choice(STOP_BUF), rng.choice(ATR_MULT), rng.choice(MIN_STOP_ATR),
            rng.choice(MAX_STOP_PTS), rng.choice(RR_VALS), rng.choice(LAST_ENTRY_OFFS),
            float(rng.randrange(len(FLATTEN_BEFORE_CLOSE))),
            float(rng.choice(STAGE_C_FILTER_IDXS)), float(rng.choice(MODES)),
            1.0,
        ], dtype=np.float64)
        key = tuple(c.tolist())
        if key not in seen:
            seen.add(key)
            out.append(c)
    return out


def stage_c_grid(seed: int, n: int = 1200) -> List[np.ndarray]:
    return random_cfgs(n, seed, include_baseline=True)


def make_neighbor_cfgs(cfg: Sequence[float]) -> List[Tuple[np.ndarray, str]]:
    base = np.array(cfg, dtype=np.float64, copy=True)
    out: List[Tuple[np.ndarray, str]] = []
    seen = {tuple(base.tolist())}

    def add(c, label):
        key = tuple(c.tolist())
        if key not in seen:
            seen.add(key)
            out.append((c, label))

    c = base.copy(); c[0] = TREND_OFFS[max(0, TREND_OFFS.index(int(base[0])) - 1)] if int(base[0]) in TREND_OFFS else 60; add(c, "trend_off-")
    c = base.copy(); c[0] = TREND_OFFS[min(len(TREND_OFFS) - 1, TREND_OFFS.index(int(base[0])) + 1)] if int(base[0]) in TREND_OFFS else 60; add(c, "trend_off+")
    c = base.copy(); c[1] = 1.0 - base[1]; add(c, "judge_mode")
    for v in TREND_K:
        if v != base[2]:
            c = base.copy(); c[2] = v; add(c, f"trend_k={v}")
    for v in RANGE_POS:
        if v != base[3]:
            c = base.copy(); c[3] = v; add(c, f"range_pos={v}")
    for j in range(len(EMA_LENS)):
        if float(j) != base[4]:
            c = base.copy(); c[4] = float(j); add(c, f"ema={EMA_LENS[j]}")
    for v in PB_TOL:
        if v != base[5]:
            c = base.copy(); c[5] = v; add(c, f"pb_tol={v}")
    c = base.copy(); c[6] = 1.0 - base[6]; add(c, "pb_ref")
    c = base.copy(); c[7] = 1.0 - base[7]; add(c, "vwap_gate")
    for v in CONT_ATR:
        if v != base[8]:
            c = base.copy(); c[8] = v; add(c, f"cont_atr={v}")
    c = base.copy(); c[9] = 1.0 - base[9]; add(c, "stop_mode")
    for j in range(len(SWING_NS)):
        if float(j) != base[10]:
            c = base.copy(); c[10] = float(j); add(c, f"swing_n={SWING_NS[j]}")
    for v in STOP_BUF:
        if v != base[11]:
            c = base.copy(); c[11] = v; add(c, f"stop_buf={v}")
    for v in ATR_MULT:
        if v != base[12]:
            c = base.copy(); c[12] = v; add(c, f"atr_mult={v}")
    for v in MIN_STOP_ATR:
        if v != base[13]:
            c = base.copy(); c[13] = v; add(c, f"min_stop_atr={v}")
    for v in MAX_STOP_PTS:
        if v != base[14]:
            c = base.copy(); c[14] = v; add(c, f"max_stop_pts={v}")
    for v in RR_VALS:
        if v != base[15]:
            c = base.copy(); c[15] = v; add(c, f"rr={v}")
    for v in LAST_ENTRY_OFFS:
        if v != base[16]:
            c = base.copy(); c[16] = v; add(c, f"last_entry={v}")
    for j in range(len(FLATTEN_BEFORE_CLOSE)):
        if float(j) != base[17]:
            c = base.copy(); c[17] = float(j); add(c, f"flatten={FLATTEN_BEFORE_CLOSE[j]}")
    for fi in STAGE_C_FILTER_IDXS:
        if float(fi) != base[18]:
            c = base.copy(); c[18] = float(fi); add(c, f"filter={FILTER_NAMES[fi]}")
    for md in MODES:
        if float(md) != base[19]:
            c = base.copy(); c[19] = float(md); add(c, f"mode={MODE_NAMES[md]}")
    return out


def valid_is(m: Dict[str, float]) -> bool:
    return bool(m["trades"] >= 30 and m["max_dd_pct"] < 12.0 and
                m["max_daily_loss_pct"] < 5.0 and m["breach_days"] == 0 and
                m["final_equity"] > 0.0)


def score_prop(m: Dict[str, float]) -> float:
    return float(m["net_pct"] - 3.0 * max(0.0, m["max_dd_pct"] - 8.0)
                 - 3.0 * max(0.0, m["max_daily_loss_pct"] - 4.0))


def best_grid(bars: Dict[str, object], cfgs: Sequence[Sequence[float]], d0: int, d1: int,
              period_days: int) -> Tuple[List[Dict[str, float]], np.ndarray]:
    mat = evaluate_grid(bars, cfgs, d0, d1, period_days)
    rows = [metrics_dict(mat[i]) for i in range(mat.shape[0])]
    return rows, mat
