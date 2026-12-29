"""Feature values at the entry bars of the 4 filter cells on the extended
2021-01..2026-12 1m data (same feature code as the Phase-2 study)."""
import json
import os
import sys
import time

import numpy as np

THIS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(THIS))
from nvidia_methods_followup import ext  # noqa: E402

log = ext.log
S = ext.STATE

CELL_FEATS = {
    'AT-BREAKOUT_NDXUSD_1m': ['mom_30', 'mom_15', 'mom_5', 'rsi14'],
    'MAref_NDXUSD_1m': ['dist_pdh'],
    'CLM_DAXEUR_15m': ['ema_slope'],
    'TP_LTCUSD_15m_et': ['mom_1', 'body_frac'],
}
SYM_CELLS = {'NDXUSD': ['AT-BREAKOUT_NDXUSD_1m', 'MAref_NDXUSD_1m'],
             'DAXEUR': ['CLM_DAXEUR_15m'], 'LTCUSD': ['TP_LTCUSD_15m_et']}


def run():
    ext.ensure_dirs()
    from nvidia_methods import data_io
    from nvidia_methods import features as FT
    data_io.load_symbol = ext.load_1m_ext      # features read the extended 1m bars
    for sym, cids in SYM_CELLS.items():
        p = S / f'ext_featvals_{sym}.npz'
        if p.exists():
            continue
        t0 = time.time()
        d = FT.compute_features(sym)
        ts = d['ts']
        names = d['names']
        Fm = d['feats']
        out = {}
        for cid in cids:
            tr = json.loads((S / f'ext_trades_{cid}.json').read_text())['trades']
            ets = np.array([t['entry_ts'] for t in tr], dtype=np.int64)
            idx = np.searchsorted(ts, ets, side='left') - 1
            idx = np.clip(idx, 0, len(ts) - 1)
            for f in CELL_FEATS[cid]:
                k = names.index(f)
                out[f'{cid}|{f}'] = Fm[idx, k].astype(np.float64)
        np.savez(p, **out)
        log(f'features {sym}: {len(ts)} bars, {time.time() - t0:.0f}s, keys {list(out)}')
        del d, Fm


if __name__ == '__main__':
    run()
