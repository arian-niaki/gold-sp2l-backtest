"""1-minute bid data loader for the 11 symbols (file-backed cache)."""
import os

import numpy as np

from . import common

DATA_DIR = os.path.join(common.ROOT, 'data', 'raw1m')
CACHE_DIR = os.path.join(common.STATE, 'cache')
FILES = {
    'NDXUSD': 'usatechidxusd', 'DJIUSD': 'usa30idxusd', 'SPXUSD': 'usa500idxusd',
    'DAXEUR': 'deuidxeur', 'EURUSD': 'eurusd', 'XAUUSD': 'xauusd',
    'XAGUSD': 'xagusd', 'BRNUSD': 'brentcmdusd', 'ETHUSD': 'ethusd',
    'LTCUSD': 'ltcusd', 'DSHUSD': 'dshusd',
}
IS_END_MS = 1719792000000      # 2024-07-01 00:00 UTC
START_MS = 1609459200000       # 2021-01-01 00:00 UTC
END_MS = 1767225600000         # 2026-01-01 00:00 UTC
_MEM = {}


def load_symbol(symbol):
    if symbol in _MEM:
        return _MEM[symbol]
    os.makedirs(CACHE_DIR, exist_ok=True)
    cpath = os.path.join(CACHE_DIR, f'{symbol}.npz')
    if os.path.exists(cpath):
        z = np.load(cpath)
        bars = dict(ts=z['ts'], open=z['open'], high=z['high'], low=z['low'],
                    close=z['close'])
    else:
        path = os.path.join(DATA_DIR, f"{FILES[symbol]}-m1-bid-2021-01-01-2025-12-31.csv")
        a = np.loadtxt(path, delimiter=',', skiprows=1, dtype=np.float64)
        ts = a[:, 0].astype(np.int64)
        keep = (ts >= START_MS) & (ts < END_MS)
        bars = dict(ts=ts[keep], open=a[keep, 1].astype(np.float32),
                    high=a[keep, 2].astype(np.float32), low=a[keep, 3].astype(np.float32),
                    close=a[keep, 4].astype(np.float32))
        np.savez(cpath, **bars)
    _MEM[symbol] = bars
    return bars
