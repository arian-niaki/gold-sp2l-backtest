// Extended simulator: same Fibonacci entries and costs as src/engine.mjs, plus
// selectable exit model, stop model, entry-2 lot ratio, filters and trade
// records that carry an R-multiple for the weekly refit.

import {
  INITIAL_EQUITY,
  RISK_PER_TRADE,
  SWAP_PER_DAY,
} from './config.mjs';
import { monthRange, DAY_MS } from './engine.mjs';
import { EXIT_MAP } from './filters.mjs';

const EPS = 1e-9;

const monthKeyOf = (ts) => {
  const d = new Date(ts);
  return `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, '0')}`;
};

/**
 * cfg = {
 *   base: { id, divergence, dualTarget, block },
 *   exitModel: 'simple_0' | 'simple_414' | 'fixed_1R' | ... | 'dual',
 *   stopModel: 'close' | 'hard',
 *   entry2Mult: 1 | 2 | 3,
 *   filterFn: (signal) => boolean (optional),
 *   label: string (optional),
 * }
 */
export function simulate2(bars, signals, cfg, spec, splitMs) {
  const { n, ts, open, high, low, close } = bars;
  let cash = INITIAL_EQUITY;
  let equityPrev = INITIAL_EQUITY;
  let peak = INITIAL_EQUITY;
  let maxDD = 0;
  let eqSplit = null;
  const monthEquity = new Map();
  let lastMonthKey = null;
  let lastDay = null;
  let dayIndex = 0;

  const positions = [];
  const trades = [];
  let sigPtr = 0;
  const base = cfg.base;
  const exitCfg = EXIT_MAP[cfg.exitModel];
  if (!exitCfg) throw new Error(`Unknown exit model: ${cfg.exitModel}`);
  const isDual = exitCfg.dual;
  const isHard = cfg.stopModel === 'hard';
  const entry2Mult = cfg.entry2Mult;
  const filterFn = cfg.filterFn || (() => true);

  const commissionFor = (units) =>
    spec.lotSize ? (Math.abs(units) / spec.lotSize) * (spec.commissionRoundTrip / 2) : 0;
  const spreadFor = (units) => Math.abs(units) * (spec.spread / 2);

  const chargeEntry = (pos, price, units) => {
    const sp = spreadFor(units);
    const cm = commissionFor(units);
    cash -= sp + cm;
    pos.spreadCost += sp;
    pos.commCost += cm;
    pos.tradePnl -= sp + cm;
    pos.legs.push({ price, units });
    pos.unitsOpen += units;
    pos.initialUnits += units;
    pos.entryNotional += price * units;
  };

  const exitUnits = (pos, qty, exitPrice, exitIdx, reason) => {
    let q = Math.min(qty, pos.unitsOpen);
    if (q <= EPS) return;
    const requested = q;
    let gross = 0;
    while (q > EPS && pos.legs.length) {
      const leg = pos.legs[0];
      const take = Math.min(q, leg.units);
      gross += pos.dir * (exitPrice - leg.price) * take;
      leg.units -= take;
      q -= take;
      if (leg.units <= EPS) pos.legs.shift();
    }
    const sp = spreadFor(requested);
    const cm = commissionFor(requested);
    const netExit = gross - sp - cm;
    cash += netExit;
    pos.spreadCost += sp;
    pos.commCost += cm;
    pos.tradePnl += netExit;
    pos.realizedGross += gross;
    pos.unitsOpen -= requested;
    pos.exitNotional += exitPrice * requested;
    pos.exitUnits += requested;
    pos.lastExitReason = reason;
    pos.lastExitIdx = exitIdx;
    if (pos.unitsOpen <= 1e-7) pos.unitsOpen = 0;
  };

  const finalize = (pos, exitIdx, reason = 'final') => {
    const net = pos.tradePnl;
    trades.push({
      dir: pos.dir,
      entryIdx: pos.entryIdx,
      exitIdx,
      entryTime: pos.entryTime,
      exitTime: ts[exitIdx] ?? ts[n - 1],
      triggerTime: pos.sig.triggerTime,
      pivotTime: pos.sig.pivotTime,
      net,
      gross: pos.realizedGross,
      spreadCost: pos.spreadCost,
      commCost: pos.commCost,
      swapCost: pos.swapCost,
      entry2Filled: pos.entry2Filled,
      partial: pos.partialDone,
      reason,
      entryAvg: pos.entryNotional / Math.max(pos.initialUnits, EPS),
      exitAvg: pos.exitUnits > 0 ? pos.exitNotional / pos.exitUnits : 0,
      riskDollars: pos.riskDollars,
      rMultiple: net / Math.max(pos.riskDollars, EPS),
      filterIds: cfg.filterIds || [],
      exitModel: cfg.exitModel,
      stopModel: cfg.stopModel,
      entry2Mult,
    });
  };

  const openPosition = (sig, bi, equityBase) => {
    const fill1 = sig.dir === -1 ? Math.max(sig.e1, open[bi]) : Math.min(sig.e1, open[bi]);
    const stopDist = Math.max(Math.abs(fill1 - sig.stop), spec.spread, 1e-12);
    const riskBudget = Math.max(equityBase, 0) * RISK_PER_TRADE;
    let units1 = riskBudget / stopDist;
    const cap1 = spec.leverage ? (Math.max(equityBase, 0) * spec.leverage) / Math.max(fill1, 1e-12) : Infinity;
    units1 = Math.min(units1, cap1);
    if (!(units1 > 0)) return;

    let units2 = entry2Mult * units1;
    if (spec.leverage) {
      const cap2 = Math.max(0, Math.max(equityBase, 0) * spec.leverage - units1 * fill1) / Math.max(sig.e2, 1e-12);
      units2 = Math.min(units2, cap2);
    }

    // Fixed R target is anchored to the entry-1 fill, not the average entry.
    let fixedTarget = null;
    if (exitCfg.k != null) {
      fixedTarget = sig.dir === -1 ? fill1 - exitCfg.k * stopDist : fill1 + exitCfg.k * stopDist;
    }

    const pos = {
      dir: sig.dir,
      sig,
      entryIdx: bi,
      entryTime: ts[bi],
      legs: [],
      unitsOpen: 0,
      initialUnits: 0,
      entryNotional: 0,
      exitNotional: 0,
      exitUnits: 0,
      units1,
      units2,
      riskDollars: units1 * stopDist,
      fill1,
      fixedTarget,
      entry2Pending: true,
      entry2Filled: false,
      partialDone: false,
      spreadCost: 0,
      commCost: 0,
      swapCost: 0,
      tradePnl: 0,
      realizedGross: 0,
      lastSwapDay: dayIndex,
      lastExitReason: null,
      lastExitIdx: null,
    };

    chargeEntry(pos, fill1, units1);

    // Entry 2 can fill on the same bar as entry 1.
    if ((sig.dir === -1 && high[bi] >= sig.e2) || (sig.dir === 1 && low[bi] <= sig.e2)) {
      if (units2 > 0) chargeEntry(pos, sig.e2, units2);
      pos.entry2Pending = false;
      pos.entry2Filled = true;
    }

    // No target is assumed on the entry bar. A stop can still hit on it.
    if (isHard) {
      const touched = sig.dir === -1 ? high[bi] >= sig.stop : low[bi] <= sig.stop;
      if (touched) {
        const fillPx = sig.dir === -1 ? Math.max(sig.stop, open[bi]) : Math.min(sig.stop, open[bi]);
        exitUnits(pos, pos.unitsOpen, fillPx, bi, 'stop_hard');
      }
    } else if ((sig.dir === -1 && close[bi] >= sig.stop) || (sig.dir === 1 && close[bi] <= sig.stop)) {
      exitUnits(pos, pos.unitsOpen, close[bi], bi, 'stop_close');
    }

    if (pos.unitsOpen > EPS) positions.push(pos);
    else finalize(pos, bi, pos.lastExitReason || 'stop');
  };

  for (let bi = 0; bi < n; bi++) {
    const t = ts[bi];
    const o = open[bi];
    const h = high[bi];
    const l = low[bi];
    const c = close[bi];

    if (lastDay !== Math.floor(t / DAY_MS)) {
      lastDay = Math.floor(t / DAY_MS);
      dayIndex = lastDay;
      const mk = monthKeyOf(t);
      if (lastMonthKey !== null && mk !== lastMonthKey) {
        monthEquity.set(lastMonthKey, equityPrev);
      }
      lastMonthKey = mk;
    }
    if (eqSplit == null && t >= splitMs) eqSplit = equityPrev;

    const startEquity = equityPrev;
    const wasOpenAtStart = positions.length > 0;

    // 1) Manage positions that were already open before this bar.
    for (let pi = 0; pi < positions.length; pi++) {
      const pos = positions[pi];
      const { dir, sig } = pos;

      if (dayIndex > pos.lastSwapDay && pos.unitsOpen > 0) {
        const days = dayIndex - pos.lastSwapDay;
        const swap = Math.abs(pos.unitsOpen) * o * SWAP_PER_DAY * days;
        cash -= swap;
        pos.swapCost += swap;
        pos.tradePnl -= swap;
        pos.lastSwapDay = dayIndex;
      }

      // Entry 2 is a resting order at -0.618 until filled or closed out.
      let entry2JustFilled = false;
      if (pos.entry2Pending) {
        const touched = dir === -1 ? h >= sig.e2 : l <= sig.e2;
        if (touched) {
          if (pos.units2 > 0) chargeEntry(pos, sig.e2, pos.units2);
          pos.entry2Pending = false;
          pos.entry2Filled = true;
          entry2JustFilled = true;
        }
      }

      const stopLevel = isDual && pos.entry2Filled && pos.partialDone ? sig.e2 : sig.stop;

      if (isHard) {
        // Conservative rule: if stop and target are both inside the same bar,
        // the stop is assumed to hit first. No target on the entry-2 fill bar.
        const touched = dir === -1 ? h >= stopLevel : l <= stopLevel;
        if (touched) {
          const fillPx = dir === -1 ? Math.max(stopLevel, o) : Math.min(stopLevel, o);
          exitUnits(pos, pos.unitsOpen, fillPx, bi, pos.partialDone ? 'moved_stop_hard' : 'stop_hard');
          continue;
        }
      }

      if (!entry2JustFilled && pos.unitsOpen > EPS) {
        if (isDual) {
          if (!pos.entry2Filled) {
            const hit = dir === -1 ? l <= sig.t0 : h >= sig.t0;
            if (hit) exitUnits(pos, pos.unitsOpen, sig.t0, bi, 'target1');
          } else if (!pos.partialDone) {
            const hit = dir === -1 ? l <= sig.t2 : h >= sig.t2;
            if (hit) {
              const half = pos.initialUnits * 0.5;
              exitUnits(pos, half, sig.t2, bi, 'dual_target2');
              pos.partialDone = true;
            }
          } else if (pos.unitsOpen > 0) {
            const hit = dir === -1 ? l <= sig.dualTarget2 : h >= sig.dualTarget2;
            if (hit) exitUnits(pos, pos.unitsOpen, sig.dualTarget2, bi, 'dual_target1');
          }
        } else {
          let tgt;
          if (cfg.exitModel === 'simple_0') tgt = pos.entry2Filled ? sig.t2 : sig.t0;
          else if (cfg.exitModel === 'simple_414') tgt = sig.t2;
          else tgt = pos.fixedTarget;
          const hit = dir === -1 ? l <= tgt : h >= tgt;
          if (hit) {
            const reason = pos.entry2Filled ? 'target_after_entry2' : 'target_entry1_only';
            exitUnits(pos, pos.unitsOpen, tgt, bi, reason);
          }
        }
      }

      if (!isHard && pos.unitsOpen > EPS) {
        // Recompute after a partial exit: the moved stop applies from this close.
        const closeStop = isDual && pos.entry2Filled && pos.partialDone ? sig.e2 : sig.stop;
        const hitStop = dir === -1 ? c >= closeStop : c <= closeStop;
        if (hitStop) exitUnits(pos, pos.unitsOpen, c, bi, pos.partialDone ? 'moved_stop_close' : 'stop_close');
      }
    }

    // Remove closed positions.
    for (let pi = positions.length - 1; pi >= 0; pi--) {
      if (positions[pi].unitsOpen <= EPS) {
        const pos = positions.splice(pi, 1)[0];
        finalize(pos, pos.lastExitIdx ?? bi, pos.lastExitReason || 'closed');
      }
    }

    // 2) New entry 1 signals on this bar.
    while (sigPtr < signals.length && signals[sigPtr].triggerIdx === bi) {
      const sig = signals[sigPtr++];
      if (base.divergence && !sig.div) continue;
      if (!filterFn(sig)) continue;
      if (base.block && (wasOpenAtStart || positions.length > 0)) continue;
      openPosition(sig, bi, startEquity);
    }

    // 3) Mark to market at the bar close.
    let equity = cash;
    for (const pos of positions) {
      for (const leg of pos.legs) equity += pos.dir * (c - leg.price) * leg.units;
    }
    if (equity > peak) peak = equity;
    const dd = peak > 0 ? (peak - equity) / peak : 0;
    if (dd > maxDD) maxDD = dd;
    equityPrev = equity;
  }

  // Force-close anything still open at the last bar.
  if (positions.length) {
    const bi = n - 1;
    for (const pos of positions) {
      const { dir, sig } = pos;
      if (dayIndex > pos.lastSwapDay && pos.unitsOpen > 0) {
        const days = dayIndex - pos.lastSwapDay;
        const swap = Math.abs(pos.unitsOpen) * close[bi] * SWAP_PER_DAY * days;
        cash -= swap;
        pos.swapCost += swap;
        pos.tradePnl -= swap;
        pos.lastSwapDay = dayIndex;
      }
      const stopLevel = isDual && pos.entry2Filled && pos.partialDone ? sig.e2 : sig.stop;
      const hitStop = dir === -1 ? close[bi] >= stopLevel : close[bi] <= stopLevel;
      exitUnits(pos, pos.unitsOpen, close[bi], bi, hitStop ? 'stop_close_end' : 'final_close');
      finalize(pos, bi, pos.lastExitReason || 'final_close');
    }
    positions.length = 0;
    equityPrev = cash;
    peak = Math.max(peak, equityPrev);
  }

  if (lastMonthKey !== null) monthEquity.set(lastMonthKey, equityPrev);
  if (eqSplit == null) eqSplit = INITIAL_EQUITY;

  const months = monthRange();
  const monthly = [];
  let prevEq = INITIAL_EQUITY;
  let posMonths = 0;
  let negMonths = 0;
  let flatMonths = 0;
  for (const key of months) {
    const eq = monthEquity.has(key) ? monthEquity.get(key) : prevEq;
    const ret = prevEq > 0 ? eq / prevEq - 1 : 0;
    monthly.push({ month: key, return: ret, equity: eq });
    if (ret > 1e-9) posMonths++;
    else if (ret < -1e-9) negMonths++;
    else flatMonths++;
    prevEq = eq;
  }

  const finalEquity = cash;
  const netPct = (finalEquity / INITIAL_EQUITY - 1) * 100;
  const isPct = (eqSplit / INITIAL_EQUITY - 1) * 100;
  const oosPct = eqSplit > 0 ? (finalEquity / eqSplit - 1) * 100 : 0;

  let grossProfit = 0;
  let grossLoss = 0;
  let wins = 0;
  let totalSpread = 0;
  let totalComm = 0;
  let totalSwap = 0;
  let entries2 = 0;
  let isTrades = 0;
  let oosTrades = 0;
  let sumR = 0;
  let isSumR = 0;
  let oosSumR = 0;
  for (const tr of trades) {
    if (tr.net > 0) { grossProfit += tr.net; wins++; }
    else if (tr.net < 0) grossLoss += -tr.net;
    totalSpread += tr.spreadCost;
    totalComm += tr.commCost;
    totalSwap += tr.swapCost;
    if (tr.entry2Filled) entries2++;
    sumR += tr.rMultiple;
    if (tr.entryTime < splitMs) { isTrades++; isSumR += tr.rMultiple; }
    else { oosTrades++; oosSumR += tr.rMultiple; }
  }
  const nTrades = trades.length;
  const profitFactor = grossLoss > 0 ? grossProfit / grossLoss : grossProfit > 0 ? null : 0;

  return {
    symbol: spec.symbol,
    baseVariant: base.id,
    exitModel: cfg.exitModel,
    stopModel: cfg.stopModel,
    entry2Mult,
    filterIds: cfg.filterIds || [],
    label: cfg.label || '',
    netPct,
    finalEquity,
    trades: nTrades,
    tradesIs: isTrades,
    tradesOos: oosTrades,
    tradesWithEntry2: entries2,
    winRate: nTrades ? (wins / nTrades) * 100 : 0,
    profitFactor,
    maxDDPct: maxDD * 100,
    posMonths,
    negMonths,
    flatMonths,
    months: months.length,
    isPct,
    oosPct,
    sumR,
    isSumR,
    oosSumR,
    totalSpread,
    totalComm,
    totalSwap,
    monthly,
    tradesList: trades,
  };
}
