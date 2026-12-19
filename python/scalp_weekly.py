"""Weekly trailing-window auto-optimisation for the scalp strategy.

Every week the best candidate on the trailing 26 closed weeks (by total R,
minimum 10 trades) is chosen using only past weeks, then trades the next week.
Accounting is additive at fixed 1% risk: 1R = $100 on $10,000, so net % = sum R.
"""
import math
import numpy as np

WEEK_MS = 7 * 86_400_000
WEEK_ANCHOR = 1609718400000  # 2021-01-04T00:00:00Z (Monday)


def _summarize(r):
    n = len(r)
    if n == 0:
        return dict(trades=0, sum_r=0.0, win_rate=0.0, profit_factor=0.0)
    pos = float(r[r > 0].sum())
    neg = float(-r[r < 0].sum())
    wins = int((r > 0).sum())
    pf = pos / neg if neg > 0 else (1e12 if pos > 0 else 0.0)
    return dict(trades=n, sum_r=float(r.sum()), win_rate=wins / n * 100.0, profit_factor=pf)


def run_weekly_refit(candidates, split_ms, trailing_weeks=26, min_trades=10,
                     min_static_trades=10, fallback_id=None):
    """candidates: list of dict(id, entry=np.int64 array, r=np.float64 array)."""
    # week index per candidate
    min_w = 10**9
    max_w = -10**9
    for c in candidates:
        if len(c['entry']) == 0:
            continue
        w = (c['entry'] - WEEK_ANCHOR) // WEEK_MS
        min_w = min(min_w, int(w.min()))
        max_w = max(max_w, int(w.max()))
    if min_w > max_w:
        return None
    span = max_w - min_w + 1

    prep = []
    for c in candidates:
        entry = c['entry']
        r = c['r']
        w = (entry - WEEK_ANCHOR) // WEEK_MS - min_w if len(entry) else np.array([], dtype=np.int64)
        cnt = np.bincount(w, minlength=span).astype(np.int64) if len(w) else np.zeros(span, dtype=np.int64)
        rs = np.bincount(w, weights=r, minlength=span) if len(w) else np.zeros(span)
        pc = np.r_[0, np.cumsum(cnt)]
        pr = np.r_[0.0, np.cumsum(rs)]
        # trade offsets per week (trades are in entry-time order)
        off = np.searchsorted(w, np.arange(span + 1), side='left')
        prep.append(dict(id=c['id'], entry=entry, r=r, pc=pc, pr=pr, off=off))

    fallback_idx = next((i for i, p in enumerate(prep) if p['id'] == fallback_id), 0)

    chosen_entry = []
    chosen_r = []
    chosen_weeks = []
    choice_count = {}
    switches = 0
    prev_choice = None
    equity = 10_000.0
    peak = equity
    max_dd = 0.0
    pos_weeks = neg_weeks = 0

    for idx in range(span):
        a = max(0, idx - trailing_weeks)
        b = idx - 1
        best_idx = fallback_idx
        best_sum = -1e300
        found = False
        if b >= a:
            for ci, p in enumerate(prep):
                count = p['pc'][b + 1] - p['pc'][a]
                if count < min_trades:
                    continue
                s = p['pr'][b + 1] - p['pr'][a]
                if (not found) or s > best_sum:
                    found = True
                    best_sum = s
                    best_idx = ci
        ch = prep[best_idx]
        week_num = min_w + idx
        chosen_weeks.append((WEEK_ANCHOR + week_num * WEEK_MS, ch['id'],
                             int(ch['pc'][b + 1] - ch['pc'][a]) if b >= a else 0,
                             float(ch['pr'][b + 1] - ch['pr'][a]) if b >= a else 0.0))
        if prev_choice is not None and prev_choice != ch['id']:
            switches += 1
        prev_choice = ch['id']
        choice_count[ch['id']] = choice_count.get(ch['id'], 0) + 1
        s0, s1 = ch['off'][idx], ch['off'][idx + 1]
        if s1 > s0:
            chosen_entry.append(ch['entry'][s0:s1])
            chosen_r.append(ch['r'][s0:s1])
            week_r = float(ch['r'][s0:s1].sum())
        else:
            week_r = 0.0
        if week_r > 1e-9:
            pos_weeks += 1
        elif week_r < -1e-9:
            neg_weeks += 1
        equity += 100.0 * week_r
        if equity < 0:
            equity = 0.0
        if equity > peak:
            peak = equity
        dd = (peak - equity) / peak if peak > 0 else 0.0
        if dd > max_dd:
            max_dd = dd

    if chosen_entry:
        ent = np.concatenate(chosen_entry)
        rr = np.concatenate(chosen_r)
    else:
        ent = np.array([], dtype=np.int64)
        rr = np.array([], dtype=np.float64)
    is_mask = ent < split_ms
    oos_mask = ~is_mask
    tot = _summarize(rr)
    is_s = _summarize(rr[is_mask])
    oos_s = _summarize(rr[oos_mask])

    # monthly R totals by entry month (60 calendar months)
    month_tot = np.zeros(60)
    if len(ent):
        t = ent // 1000
        days = t // 86400
        z = days + 719468
        era = z // 146097
        doe = z - era * 146097
        yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
        y = yoe + era * 400
        doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
        mp = (5 * doy + 2) // 153
        m = mp + 3 - 12 * (mp // 10)
        year = y + (mp >= 10)
        code = (year - 2021) * 12 + (m - 1)
        ok = (code >= 0) & (code < 60)
        np.add.at(month_tot, code[ok], rr[ok])
    pos_m = int((month_tot > 1e-9).sum())
    neg_m = int((month_tot < -1e-9).sum())

    # static IS-best candidate
    static_best = None
    for ci, c in enumerate(candidates):
        r = c['r']
        ent_c = c['entry']
        is_r = r[ent_c < split_ms]
        if len(is_r) < min_static_trades:
            continue
        s = float(is_r.sum())
        if static_best is None or s > static_best['is_sum_r']:
            static_best = dict(id=c['id'], is_sum_r=s, cand=r, entry=ent_c)
    static_out = None
    if static_best is not None:
        r = static_best['cand']
        ent_c = static_best['entry']
        s_is = _summarize(r[ent_c < split_ms])
        s_oos = _summarize(r[ent_c >= split_ms])
        s_all = _summarize(r)
        static_out = dict(id=static_best['id'], is_sum_r=s_is['sum_r'], oos_sum_r=s_oos['sum_r'],
                          net_sum_r=s_all['sum_r'], trades=s_all['trades'],
                          trades_is=s_is['trades'], trades_oos=s_oos['trades'])

    fb = prep[fallback_idx]
    fb_r = fb['r']
    fb_ent = fb['entry']
    fb_is = _summarize(fb_r[fb_ent < split_ms])
    fb_oos = _summarize(fb_r[fb_ent >= split_ms])
    fb_all = _summarize(fb_r)

    choices = sorted(choice_count.items(), key=lambda kv: -kv[1])
    out = dict(
        rolling=dict(
            is_pct=is_s['sum_r'], oos_pct=oos_s['sum_r'], net_pct=tot['sum_r'],
            trades=tot['trades'], trades_is=is_s['trades'], trades_oos=oos_s['trades'],
            win_rate=tot['win_rate'], profit_factor=tot['profit_factor'],
            max_dd_pct=max_dd * 100.0, pos_weeks=pos_weeks, neg_weeks=neg_weeks,
            weeks=span, pos_months=pos_m, neg_months=neg_m, flat_months=60 - pos_m - neg_m,
        ),
        stability=dict(
            switches=switches, distinct=len(choice_count),
            modal_id=choices[0][0] if choices else '',
            modal_share_pct=choices[0][1] / span * 100.0 if choices else 0.0,
            top_choices=' ; '.join(f'{k}:{v / span * 100:.1f}%' for k, v in choices[:5]),
        ),
        choices=[dict(id=k, weeks=v, share_pct=v / span * 100.0) for k, v in choices],
        chosen_weeks=chosen_weeks,
        static_best=static_out,
        fallback=dict(id=fallback_id, is_pct=fb_is['sum_r'], oos_pct=fb_oos['sum_r'],
                      net_pct=fb_all['sum_r']),
    )
    return out
