"""Supply & Demand zone detector (Books A and B, faithful core rules).

Completed bars only.  A zone is confirmed at the close of its exit ERC bar and
is usable from the next bar.  No look-ahead.

Definitions
-----------
ERC          body >= 80% of range and range >= 0.5 x ATR14.
Basing       1..6 bars with body <= 50% of range and range <= 1.0 x ATR, OR a
             small marubozu (body >= 80% of range and range <= 0.5 x ATR).
Zone         entry leg ERC (bar a-1) + base a..b + exit leg ERC (bar e=b+1)
             closing outside the base.  Direction = exit leg direction.
             Demand: exit up.  Supply: exit down.
Types        RBR/DBD = continuation (entry and exit leg same direction);
             DBR/RBD = reversal zone (entry and exit leg opposite).
Boundaries   Several base bars: all bodies plus the distal-side shadows.
             Demand proximal = max(max(open,close)), distal = min(low).
             Supply proximal = min(min(open,close)), distal = max(high).
             One base bar: whole candle (proximal = high for demand, low for
             supply; distal = low for demand, high for supply).
Validation   Price must leave the base with the exit ERC close outside it.
             The zone is invalid when a later bar CLOSES beyond the distal
             line (demand: close < distal; supply: close > distal).
Freshness    Fresh = no touch after confirmation.  Tested = one separate
             touch.  Used-up = two or more separate touches.  A touch is a
             bar trading through the proximal line; price must leave the zone
             by 25% of zone width before the next touch counts.
Score        0..5 base/departure quality: short base, strong departure
             (exit body >=80% ATR and close >=1.0 ATR beyond base), ERC entry
             leg, narrow base, small base shadows.
"""
import numpy as np
from numba import njit

ZONE_DEFAULTS = dict(
    erc_body=0.80,
    erc_min_atr=0.50,
    base_max_body=0.50,
    base_max_atr=1.00,
    base_small_atr=0.50,
    max_base=6,
    max_width_atr=2.00,
    min_dep_atr=0.60,
)


def candle_classes(o, h, l, c, atr, p=None):
    """Return (is_erc, is_basing) boolean arrays."""
    q = dict(ZONE_DEFAULTS)
    if p:
        q.update(p)
    rng = h - l
    body = np.abs(c - o)
    with np.errstate(divide='ignore', invalid='ignore'):
        br = np.where(rng > 0, body / rng, 0.0)
    ok = (rng > 0) & (atr > 0) & np.isfinite(atr)
    erc = ok & (br >= q['erc_body']) & (rng >= q['erc_min_atr'] * atr)
    basing = ok & (
        ((br <= q['base_max_body']) & (rng <= q['base_max_atr'] * atr))
        | ((br >= q['erc_body']) & (rng <= q['base_small_atr'] * atr))
    )
    return erc, basing


@njit(cache=True)
def track_zones(z_start, z_prox, z_dist, z_dir, o, h, l, c,
                z_end, z_touch1, z_touch2, z_touches):
    """Invalidation and separate-touch tracking for every confirmed zone."""
    nz = len(z_start)
    n = len(c)
    for k in range(nz):
        e = z_start[k]
        prox = z_prox[k]
        dist = z_dist[k]
        d = z_dir[k]
        w = dist - prox
        if w < 0.0:
            w = -w
        inv = n
        t1 = -1
        t2 = -1
        touches = 0
        inside = 0
        for i in range(e + 1, n):
            if d == 1:
                if c[i] < dist:
                    inv = i
                    break
                if l[i] <= prox + 0.05 * w:
                    if inside == 0:
                        touches += 1
                        if touches == 1:
                            t1 = i
                        elif touches == 2:
                            t2 = i
                        inside = 1
                elif c[i] > prox + 0.25 * w:
                    inside = 0
            else:
                if c[i] > dist:
                    inv = i
                    break
                if h[i] >= prox - 0.05 * w:
                    if inside == 0:
                        touches += 1
                        if touches == 1:
                            t1 = i
                        elif touches == 2:
                            t2 = i
                        inside = 1
                elif c[i] < prox - 0.25 * w:
                    inside = 0
        z_end[k] = inv - 1
        z_touch1[k] = t1
        z_touch2[k] = t2
        z_touches[k] = touches if touches < 3 else 3


def detect_zones(bars, atr, params=None):
    """Detect confirmed supply/demand zones from completed bars.

    Returns numpy arrays sorted by confirmation bar:
      start (confirmation bar e), end (last active bar), dir (+1 demand/-1 supply),
      prox, dist, width, base, score, dep_atr, type (0 RBR,1 DBR,2 DBD,3 RBD),
      cp (1 continuation), entry_erc, exit_erc, touch1, touch2, touches.
    """
    q = dict(ZONE_DEFAULTS)
    if params:
        q.update(params)
    o = np.ascontiguousarray(bars['open'], dtype=np.float64)
    h = np.ascontiguousarray(bars['high'], dtype=np.float64)
    l = np.ascontiguousarray(bars['low'], dtype=np.float64)
    c = np.ascontiguousarray(bars['close'], dtype=np.float64)
    a = np.ascontiguousarray(atr, dtype=np.float64)
    n = len(c)
    empty = dict(
        start=np.empty(0, dtype=np.int64), end=np.empty(0, dtype=np.int64),
        dir=np.empty(0, dtype=np.int8), prox=np.empty(0), dist=np.empty(0),
        width=np.empty(0), base=np.empty(0, dtype=np.int8),
        score=np.empty(0, dtype=np.int8), dep_atr=np.empty(0),
        type=np.empty(0, dtype=np.int8), cp=np.empty(0, dtype=np.int8),
        entry_erc=np.empty(0, dtype=np.int8), exit_erc=np.empty(0, dtype=np.int8),
        touch1=np.empty(0, dtype=np.int64), touch2=np.empty(0, dtype=np.int64),
        touches=np.empty(0, dtype=np.int8),
    )
    if n < 4:
        return empty
    erc, basing = candle_classes(o, h, l, c, a, q)
    # consecutive basing runs
    pad = np.zeros(n + 2, dtype=np.int8)
    pad[1:n + 1] = basing.astype(np.int8)
    d = np.diff(pad)
    # np.diff index i = pad[i+1]-pad[i]; with pad[j+1]=bar j this gives
    # start = first base bar and end = first bar after the base (exit bar)
    starts = np.flatnonzero(d == 1)
    ends = np.flatnonzero(d == -1)
    out = {k: [] for k in ('start', 'dir', 'prox', 'dist', 'width', 'base',
                           'score', 'dep_atr', 'type', 'cp', 'entry_erc',
                           'exit_erc')}
    for a0, b0 in zip(starts, ends):
        blen = int(b0 - a0)
        if blen < 1 or blen > q['max_base'] or a0 < 1 or b0 >= n:
            continue
        e = int(b0)
        if not (erc[a0 - 1] and erc[e]):
            continue
        base_hi = float(np.max(h[a0:b0]))
        base_lo = float(np.min(l[a0:b0]))
        body_top = float(np.max(np.maximum(o[a0:b0], c[a0:b0])))
        body_bot = float(np.min(np.minimum(o[a0:b0], c[a0:b0])))
        if c[e] > o[e] and c[e] > base_hi:
            zdir = 1
            if blen == 1:
                prox, dist = base_hi, base_lo
            else:
                prox, dist = body_top, base_lo
            dep = (c[e] - base_hi) / a[e]
            entry_dir = 1 if c[a0 - 1] > o[a0 - 1] else -1
            ztype = 0 if entry_dir == 1 else 1      # RBR / DBR
        elif c[e] < o[e] and c[e] < base_lo:
            zdir = -1
            if blen == 1:
                prox, dist = base_lo, base_hi
            else:
                prox, dist = body_bot, base_hi
            dep = (base_lo - c[e]) / a[e]
            entry_dir = 1 if c[a0 - 1] > o[a0 - 1] else -1
            ztype = 2 if entry_dir == -1 else 3     # DBD / RBD
        else:
            continue
        width = dist - prox
        if width < 0.0:
            width = -width
        if width <= 0.0 or width > q['max_width_atr'] * a[e] or dep < q['min_dep_atr']:
            continue
        cp = 1 if ztype in (0, 2) else 0
        # base quality score 0..5
        score = 0
        if blen <= 3:
            score += 1
        body_e = (c[e] - o[e]) if zdir == 1 else (o[e] - c[e])
        rng_e = h[e] - l[e]
        if body_e >= 0.8 * rng_e and dep >= 1.0:
            score += 2
        elif dep >= 0.8:
            score += 1
        if erc[a0 - 1]:
            score += 1
        if base_hi - base_lo <= 0.60 * a[a0 - 1]:
            score += 1
        wick = np.maximum(h[a0:b0] - np.maximum(o[a0:b0], c[a0:b0]),
                          np.minimum(o[a0:b0], c[a0:b0]) - l[a0:b0])
        if float(np.max(wick)) <= 0.35 * a[a0 - 1]:
            score += 1
        out['start'].append(e)
        out['dir'].append(zdir)
        out['prox'].append(prox)
        out['dist'].append(dist)
        out['width'].append(width)
        out['base'].append(blen)
        out['score'].append(5 if score > 5 else score)
        out['dep_atr'].append(dep)
        out['type'].append(ztype)
        out['cp'].append(cp)
        out['entry_erc'].append(1)
        out['exit_erc'].append(1)
    nz = len(out['start'])
    if nz == 0:
        return empty
    z = {
        'start': np.asarray(out['start'], dtype=np.int64),
        'dir': np.asarray(out['dir'], dtype=np.int8),
        'prox': np.asarray(out['prox'], dtype=np.float64),
        'dist': np.asarray(out['dist'], dtype=np.float64),
        'width': np.asarray(out['width'], dtype=np.float64),
        'base': np.asarray(out['base'], dtype=np.int8),
        'score': np.asarray(out['score'], dtype=np.int8),
        'dep_atr': np.asarray(out['dep_atr'], dtype=np.float64),
        'type': np.asarray(out['type'], dtype=np.int8),
        'cp': np.asarray(out['cp'], dtype=np.int8),
        'entry_erc': np.asarray(out['entry_erc'], dtype=np.int8),
        'exit_erc': np.asarray(out['exit_erc'], dtype=np.int8),
    }
    z['end'] = np.empty(nz, dtype=np.int64)
    z['touch1'] = np.empty(nz, dtype=np.int64)
    z['touch2'] = np.empty(nz, dtype=np.int64)
    z['touches'] = np.empty(nz, dtype=np.int8)
    track_zones(z['start'], z['prox'], z['dist'], z['dir'], o, h, l, c,
                z['end'], z['touch1'], z['touch2'], z['touches'])
    return z
