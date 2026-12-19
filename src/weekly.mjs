// Weekly trailing-window refit. Every week the best candidate on the trailing
// window is chosen using only closed weeks, then that candidate trades the next
// week. No future trades enter the ranking.
//
// Accounting is additive at a fixed 1% risk per trade to keep candidate
// comparison simple: 1R = $100 on a $10,000 account, so net % = sum of R.
// The main backtest engine uses full compounding; both are reported separately.

export const WEEK_MS = 7 * 86_400_000;
export const WEEK_ANCHOR = Date.parse('2021-01-04T00:00:00Z'); // Monday

function summarize(trades) {
  let sumR = 0;
  let grossProfit = 0;
  let grossLoss = 0;
  let wins = 0;
  for (const tr of trades) {
    sumR += tr.rMultiple;
    if (tr.rMultiple > 0) { grossProfit += tr.rMultiple; wins++; }
    else if (tr.rMultiple < 0) grossLoss += -tr.rMultiple;
  }
  const len = trades.length;
  return {
    trades: len,
    sumR,
    winRate: len ? (wins / len) * 100 : 0,
    profitFactor: grossLoss > 0 ? grossProfit / grossLoss : grossProfit > 0 ? null : 0,
  };
}

/**
 * candidates: [{ id, trades: [{ entryTime, rMultiple }] }]
 * Returns rolling result, static IS-best benchmark, fallback benchmark and
 * parameter-stability stats.
 */
export function runWeeklyRefit(candidates, {
  splitMs,
  trailingWeeks = 26,
  minTrades = 10,
  minStaticTrades = 10,
  fallbackId,
}) {
  const weekOf = (t) => Math.floor((t - WEEK_ANCHOR) / WEEK_MS);
  let minW = Infinity;
  let maxW = -Infinity;
  const firstTrades = [];
  for (const cand of candidates) {
    for (const tr of cand.trades) {
      const w = weekOf(tr.entryTime);
      if (w < minW) minW = w;
      if (w > maxW) maxW = w;
      firstTrades.push(tr);
    }
  }
  if (!Number.isFinite(minW)) {
    return null;
  }
  const span = maxW - minW + 1;

  // Per-candidate weekly trade buckets and prefix sums of count and R.
  const prepared = candidates.map((cand) => {
    const cnt = new Int32Array(span);
    const r = new Float64Array(span);
    const buckets = new Map();
    for (const tr of cand.trades) {
      const idx = weekOf(tr.entryTime) - minW;
      cnt[idx]++;
      r[idx] += tr.rMultiple;
      let b = buckets.get(idx);
      if (!b) { b = []; buckets.set(idx, b); }
      b.push(tr);
    }
    const pc = new Int32Array(span + 1);
    const pr = new Float64Array(span + 1);
    for (let i = 0; i < span; i++) {
      pc[i + 1] = pc[i] + cnt[i];
      pr[i + 1] = pr[i] + r[i];
    }
    return { id: cand.id, trades: cand.trades, buckets, pc, pr };
  });

  let fallbackIdx = prepared.findIndex((p) => p.id === fallbackId);
  if (fallbackIdx < 0) fallbackIdx = 0;

  const chosenTrades = [];
  const chosenWeeks = [];
  const weekReturns = [];
  let switches = 0;
  let prevChoice = null;
  let equity = 10_000;
  let peak = equity;
  let maxDD = 0;
  const choiceCount = new Map();

  for (let idx = 0; idx < span; idx++) {
    // Trailing closed weeks: [idx - trailingWeeks, idx - 1].
    const a = Math.max(0, idx - trailingWeeks);
    const b = idx - 1;
    let bestIdx = fallbackIdx;
    let bestSum = -Infinity;
    let found = false;
    if (b >= a) {
      for (let ci = 0; ci < prepared.length; ci++) {
        const p = prepared[ci];
        const count = p.pc[b + 1] - p.pc[a];
        if (count < minTrades) continue;
        const sum = p.pr[b + 1] - p.pr[a];
        if (!found || sum > bestSum) { found = true; bestSum = sum; bestIdx = ci; }
      }
    }
    const chosen = prepared[bestIdx];
    const weekNum = minW + idx;
    const weekStartMs = WEEK_ANCHOR + weekNum * WEEK_MS;
    chosenWeeks.push({
      weekIndex: weekNum,
      weekStart: new Date(weekStartMs).toISOString().slice(0, 10),
      chosenId: chosen.id,
      trailingTrades: b >= a ? chosen.pc[b + 1] - chosen.pc[a] : 0,
      trailingSumR: b >= a ? chosen.pr[b + 1] - chosen.pr[a] : 0,
    });
    if (prevChoice !== null && prevChoice !== chosen.id) switches++;
    prevChoice = chosen.id;
    choiceCount.set(chosen.id, (choiceCount.get(chosen.id) || 0) + 1);

    let weekR = 0;
    const bucket = chosen.buckets.get(idx);
    if (bucket) {
      for (const tr of bucket) {
        chosenTrades.push({ ...tr, chosenId: chosen.id });
        weekR += tr.rMultiple;
      }
    }
    equity += 100 * weekR;
    if (equity < 0) equity = 0;
    if (equity > peak) peak = equity;
    const dd = peak > 0 ? (peak - equity) / peak : 0;
    if (dd > maxDD) maxDD = dd;
    weekReturns.push({ weekStartMs, weekR });
  }

  const totalIs = summarize(chosenTrades.filter((t) => t.entryTime < splitMs));
  const totalOos = summarize(chosenTrades.filter((t) => t.entryTime >= splitMs));
  const total = summarize(chosenTrades);
  const posWeeks = weekReturns.filter((w) => w.weekR > 1e-9).length;
  const negWeeks = weekReturns.filter((w) => w.weekR < -1e-9).length;

  // Positive/losing months by trade entry month (60 calendar months).
  const monthSum = new Map();
  for (const tr of chosenTrades) {
    const d = new Date(tr.entryTime);
    const key = `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, '0')}`;
    monthSum.set(key, (monthSum.get(key) || 0) + tr.rMultiple);
  }
  let posMonths = 0;
  let negMonths = 0;
  let flatMonths = 0;
  for (let y = 2021; y <= 2025; y++) {
    for (let m = 1; m <= 12; m++) {
      const key = `${y}-${String(m).padStart(2, '0')}`;
      const v = monthSum.get(key) || 0;
      if (v > 1e-9) posMonths++;
      else if (v < -1e-9) negMonths++;
      else flatMonths++;
    }
  }

  // Static benchmark: best candidate on in-sample total R (min trades).
  let staticBest = null;
  for (const cand of candidates) {
    const isTrades = cand.trades.filter((t) => t.entryTime < splitMs);
    const s = summarize(isTrades);
    if (s.trades < minStaticTrades) continue;
    if (!staticBest || s.sumR > staticBest.isSumR) {
      staticBest = { id: cand.id, isSumR: s.sumR, cand };
    }
  }
  let staticStats = null;
  if (staticBest) {
    const isS = summarize(staticBest.cand.trades.filter((t) => t.entryTime < splitMs));
    const oosS = summarize(staticBest.cand.trades.filter((t) => t.entryTime >= splitMs));
    const allS = summarize(staticBest.cand.trades);
    staticStats = {
      id: staticBest.id,
      isSumR: isS.sumR,
      oosSumR: oosS.sumR,
      sumR: allS.sumR,
      tradesIs: isS.trades,
      tradesOos: oosS.trades,
      trades: allS.trades,
      oosTrades: oosS.trades,
    };
  }

  const fb = prepared[fallbackIdx];
  const fbIs = summarize(fb.trades.filter((t) => t.entryTime < splitMs));
  const fbOos = summarize(fb.trades.filter((t) => t.entryTime >= splitMs));
  const fbAll = summarize(fb.trades);

  const choices = [...choiceCount.entries()]
    .map(([id, weeks]) => ({ id, weeks, sharePct: (weeks / span) * 100 }))
    .sort((x, y) => y.weeks - x.weeks);

  return {
    rolling: {
      isPct: totalIs.sumR,
      oosPct: totalOos.sumR,
      netPct: total.sumR,
      trades: total.trades,
      tradesIs: totalIs.trades,
      tradesOos: totalOos.trades,
      winRate: total.winRate,
      profitFactor: total.profitFactor,
      maxDDPct: maxDD * 100,
      posWeeks,
      negWeeks,
      weeks: span,
      posMonths,
      negMonths,
      flatMonths,
      sumR: total.sumR,
      isSumR: totalIs.sumR,
      oosSumR: totalOos.sumR,
    },
    stability: {
      switches,
      distinct: choiceCount.size,
      modalId: choices[0]?.id ?? '',
      modalSharePct: choices[0]?.sharePct ?? 0,
      topChoices: choices.slice(0, 5).map((c) => `${c.id}:${c.sharePct.toFixed(1)}%`).join(' ; '),
    },
    choices,
    chosenWeeks,
    staticBest: staticStats,
    fallback: {
      id: fallbackId,
      isPct: fbIs.sumR,
      oosPct: fbOos.sumR,
      netPct: fbAll.sumR,
      tradesIs: fbIs.trades,
      tradesOos: fbOos.trades,
      trades: fbAll.trades,
    },
  };
}
