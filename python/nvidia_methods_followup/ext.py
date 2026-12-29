"""Shared paths and 2026 data extension for the follow-up study.

The repo strategy engines read Dukascopy 1m bid files named
``{file}-m1-bid-2021-01-01-2025-12-31.csv`` from ``data/raw1m`` and build their
UTC day calendars with a hard-coded end date (2025-12-30/31).  For the forward
test the 2026 download (2026-01-01..2026-12-29 11:52 UTC, same Dukascopy 1m bid
feed, same download script) is appended row-for-row to the 2021-2025 file under
``data/ext1m/`` and the day calendars are extended to 2026-12-31.  No other rule
or cost changes.
"""
import datetime as dt
import glob
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = ROOT / 'python'
if str(PY) not in sys.path:
    sys.path.insert(0, str(PY))

OUT = ROOT / 'results' / 'nvidia_methods_followup'
STATE = OUT / '_state'
CACHE = STATE / 'cache'
FULL = STATE / 'full'
EXT_DIR = ROOT / 'data' / 'ext1m'
RAW_DIR = ROOT / 'data' / 'raw1m'
RAW2026 = ROOT / 'data' / 'raw1m_2026'

FILES = {
    'NDXUSD': 'usatechidxusd', 'DJIUSD': 'usa30idxusd', 'SPXUSD': 'usa500idxusd',
    'DAXEUR': 'deuidxeur', 'EURUSD': 'eurusd', 'XAUUSD': 'xauusd',
    'XAGUSD': 'xagusd', 'BRNUSD': 'brentcmdusd', 'ETHUSD': 'ethusd',
    'LTCUSD': 'ltcusd', 'DSHUSD': 'dshusd',
}
EXT_END = dt.date(2026, 12, 31)
EXT_END_MS = 1798761600000          # 2027-01-01 00:00 UTC
EXT_START_MS = 1767225600000        # 2026-01-01 00:00 UTC
OLD_END_MS = 1767225600000          # 2026-01-01 00:00 UTC (2021-2025 data end)
HOLDOUT_START_MS = 1719792000000    # 2024-07-01 00:00 UTC

_CELLS = [
    dict(cell_id='AT-BREAKOUT_NDXUSD_1m', symbol='NDXUSD', what='agent_teams'),
    dict(cell_id='MAref_NDXUSD_1m', symbol='NDXUSD', what='multiagent'),
    dict(cell_id='CLM_DAXEUR_15m', symbol='DAXEUR', what='clm'),
    dict(cell_id='TP_LTCUSD_15m_et', symbol='LTCUSD', what='trend_pullback'),
]
CELLS = _CELLS
# filters that passed the full bar in the Phase-2 report
PASS_ROWS = [
    ('AT-BREAKOUT_NDXUSD_1m', 'mom_30'), ('AT-BREAKOUT_NDXUSD_1m', 'mom_15'),
    ('AT-BREAKOUT_NDXUSD_1m', 'mom_5'), ('AT-BREAKOUT_NDXUSD_1m', 'rsi14'),
    ('MAref_NDXUSD_1m', 'dist_pdh'), ('CLM_DAXEUR_15m', 'ema_slope'),
    ('TP_LTCUSD_15m_et', 'mom_1'), ('TP_LTCUSD_15m_et', 'body_frac'),
]


def ensure_dirs():
    for d in (OUT, STATE, CACHE, FULL):
        os.makedirs(d, exist_ok=True)


def log(msg):
    import time
    print(time.strftime('%H:%M:%S'), msg, flush=True)


def rd(path):
    import csv
    with open(path, encoding='utf-8-sig', newline='') as fh:
        return list(csv.DictReader(fh))


def write_json(path, obj):
    tmp = str(path) + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(obj, fh, indent=1, default=str)
    os.replace(tmp, path)


def build_ext_csvs(symbols=None):
    """Append the 2026 1m bid rows to the 2021-2025 files under data/ext1m."""
    import shutil
    symbols = symbols or sorted(FILES)
    made = []
    for sym in symbols:
        f = FILES[sym]
        b = RAW_DIR / f'{f}-m1-bid-2021-01-01-2025-12-31.csv'
        if not b.exists():
            continue
        c = sorted(glob.glob(str(RAW2026 / f'{f}-m1-bid-2026-01-01-2026-12-29T*.csv')))
        if not c:
            continue
        dst = EXT_DIR / b.name
        EXT_DIR.mkdir(parents=True, exist_ok=True)
        if dst.exists() and dst.stat().st_mtime >= max(b.stat().st_mtime, os.path.getmtime(c[-1])):
            made.append(sym)
            continue
        with open(dst, 'wb') as w:
            with open(b, 'rb') as r:
                data = r.read()
            w.write(data)
            if not data.endswith(b'\n'):
                w.write(b'\n')
            with open(c[-1], 'rb') as r:
                next(r)
                shutil.copyfileobj(r, w)
        made.append(sym)
    return made


def _patch_source(module, name, replacements):
    """Re-define module.name after literal source replacements (calendar end
    date only).  The new function keeps the module's original globals."""
    import inspect
    import textwrap
    src = textwrap.dedent(inspect.getsource(getattr(module, name)))
    for old, new in replacements:
        if old not in src:
            raise RuntimeError(f'{name}: literal not found: {old!r}')
        src = src.replace(old, new)
    ns = dict(module.__dict__)
    exec(compile(src, f'<ext {module.__name__}.{name}>', 'exec'), ns)
    setattr(module, name, ns[name])


_PATCHED = False


def activate_ext_data():
    """Point the engine data paths to data/ext1m and extend the day calendars."""
    global _PATCHED
    import orb_11sym_engine as ORB
    import trend_pullback_engine as TP
    import sweep_bos_fvg_fib.engine as BE
    ORB.DATA_DIR = EXT_DIR
    TP.DATA_DIR = EXT_DIR
    if not _PATCHED:
        _patch_source(ORB, 'build_days', [('end = dt.date(2025, 12, 31)', 'end = dt.date(2026, 12, 31)')])
        _patch_source(TP, 'build_clock_days', [('end = dt.date(2025, 12, 30)', 'end = dt.date(2026, 12, 30)')])
        _patch_source(BE, 'make_cell', [('end = dt.date(2025, 12, 30)', 'end = dt.date(2026, 12, 31)')])
        _PATCHED = True


def load_1m_ext(symbol):
    """1m bid bars 2021-01-01..2026-12-29 (numpy cache in _state/cache)."""
    import numpy as np
    cpath = CACHE / f'{symbol}_ext.npz'
    if cpath.exists():
        z = np.load(cpath)
        return dict(ts=z['ts'], open=z['open'], high=z['high'], low=z['low'], close=z['close'])
    f = FILES[symbol]
    path = EXT_DIR / f'{f}-m1-bid-2021-01-01-2025-12-31.csv'
    a = np.loadtxt(str(path), delimiter=',', skiprows=1, dtype=np.float64)
    ts = a[:, 0].astype(np.int64)
    keep = (ts >= 1609459200000) & (ts < EXT_END_MS)
    bars = dict(ts=ts[keep], open=a[keep, 1].astype(np.float32),
                high=a[keep, 2].astype(np.float32), low=a[keep, 3].astype(np.float32),
                close=a[keep, 4].astype(np.float32))
    CACHE.mkdir(parents=True, exist_ok=True)
    np.savez(cpath, **bars)
    return bars
