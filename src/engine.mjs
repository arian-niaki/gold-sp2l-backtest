import { readFileSync } from 'node:fs';
import {
  INITIAL_EQUITY,
  RISK_PER_TRADE,
  SWAP_PER_DAY,
  ENTRY2_MULTIPLIER,
  PARAMS,
  SPLIT,
} from './config.mjs';

const DAY_MS = 86_400_000;
const EPS = 1e-9;

export function loadBars(filePath, { crypto = false } = {}) {
  const text = readFileSync(filePath, 'utf8');
  const lines = text.split('\n');
  const cap = Math.max(1, lines.length);
  const tsArr = new Float64Array(cap);
  const oArr = new Float64Array(cap);
  const hArr = new Float64Array(cap);
  const lArr = new Float64Array(cap);
  const cArr = new Float64Array(cap);
  let n = 0;
  for (let i = 1; i < lines.length; i++) {
    const line = lines[i];
    if (!line) continue;
    const p = line.split(',');
    if (p.length < 5) continue;
    const ts = +p[0];
    if (crypto) {
      const dow = (Math.floor(ts / DAY_MS) + 4) % 7; // 0 Sun, 6 Sat
      if (dow === 0 || dow === 6) continue;
    }
    tsArr[n] = ts;
    oArr[n] = +p[1];
    hArr[n] = +p[2];
    lArr[n] = +p[3];
    cArr[n] = +p[4];
    n++;
  }
  return {
    n,
    ts: tsArr.subarray(0, n),
    open: oArr.subarray(0, n),
    high: hArr.subarray(0, n),
    low: lArr.subarray(0, n),
    close: cArr.subarray(0, n),
  };
}

export function computeAtr(bars, length) {
  const { n, high, low, close } = bars;
  const atr = new Float64Array(n);
  const tr = new Float64Array(n);
  if (n === 0) return atr;
  tr[0] = high[0] - low[0];
  for (let i = 1; i < n; i++) {
    const pc = close[i - 1];
    tr[i] = Math.max(high[i] - low[i], Math.abs(high[i] - pc), Math.abs(low[i] - pc));
  }
  for (let i = 0; i < n; i++) {
    if (i < length) atr[i] = tr[i];
    else if (i === length) {
      let s = 0;
      for (let j = 1; j <= length; j++) s += tr[j];
      atr[i] = s / length;
    } else {
      atr[i] = (atr[i - 1] * (length - 1) + tr[i]) / length;
    }
  }
  return atr;
}

export function computeRsi(bars, length) {
  const { n, close } = bars;
  const rsi = new Float64Array(n);
  rsi.fill(50);
  if (n <= length) return rsi;
  let gainSum = 0;
  let lossSum = 0;
  for (let i = 1; i <= length; i++) {
    const ch = close[i] - close[i - 1];
    if (ch > 0) gainSum += ch;
    else lossSum -= ch;
  }
  let avgGain = gainSum / length;
  let avgLoss = lossSum / length;
  rsi[length] = avgLoss === 0 ? 100 : 100 - 100 / (1 + avgGain / avgLoss);
  for (let i = length + 1; i < n; i++) {
    const ch = close[i] - close[i - 1];
    const gain = ch > 0 ? ch : 0;
    const loss = ch < 0 ? -ch : 0;
    avgGain = (avgGain * (length - 1) + gain) / length;
    avgLoss = (avgLoss * (length - 1) + loss) / length;
    rsi[i] = avgLoss === 0 ? 100 : 100 - 100 / (1 + avgGain / avgLoss);
  }
  return rsi;
}

/**
 * Find all valid Fibonacci setups and the bar where entry 1 first trades.
 * A fractal pivot (12 bars left/right) defines a completed swing. Price must
 * retrace at least 38.2% of that swing before it trades into the extension
 * zone. Entry 1 triggers at -0.272 of the swing range beyond the pivot.
 */
export function generateSignals(bars) {
  const { n, high, low, ts } = bars;
  const rsi = computeRsi(bars, PARAMS.rsiLength);
  const atr = computeAtr(bars, PARAMS.atrLength);
  const N = PARAMS.pivotLookback;
  const signals = [];
  let lastHighIdx = null;
  let lastLowIdx = null;
  let lastPivotType = null; // 'H' or 'L'
  let lastPivotIdx = null;
  // Previous same-type swing before the current same-type run, used for divergence.
  let runPrevSameIdx = null;

  const pivotHigh = (i) => {
    if (i < N || i + N >= n) return false;
    const v = high[i];
    for (let j = i - N; j < i; j++) if (high[j] >= v) return false;
    for (let j = i + 1; j <= i + N; j++) if (high[j] > v) return false;
    return true;
  };
  const pivotLow = (i) => {
    if (i < N || i + N >= n) return false;
    const v = low[i];
    for (let j = i - N; j < i; j++) if (low[j] <= v) return false;
    for (let j = i + 1; j <= i + N; j++) if (low[j] < v) return false;
    return true;
  };

  const addSignal = (dir, pivotIdx, otherIdx, prevSameIdx) => {
    const confirmIdx = pivotIdx + N;
    if (confirmIdx >= n) return;
    const H = dir === -1 ? high[pivotIdx] : high[otherIdx];
    const L = dir === -1 ? low[otherIdx] : low[pivotIdx];
    const range = H - L;
    if (!(range > 0)) return;
    if (range < PARAMS.minSwingAtr * atr[pivotIdx]) return;

    let e1, e2, t0, t2, stop, cancel, retrace;
    if (dir === -1) {
      e1 = H + (-PARAMS.entry1Level) * range;
      e2 = H + (-PARAMS.entry2Level) * range;
      t0 = H + PARAMS.target1Level * range;
      t2 = H + (-PARAMS.target2Level) * range;
      stop = H + (-PARAMS.stopLevel) * range;
      cancel = H - PARAMS.cancelLevel * range;
      retrace = H - PARAMS.retraceMin * range;
    } else {
      e1 = L - (-PARAMS.entry1Level) * range;
      e2 = L - (-PARAMS.entry2Level) * range;
      t0 = L + PARAMS.target1Level * range;
      t2 = L - (-PARAMS.target2Level) * range;
      stop = L - (-PARAMS.stopLevel) * range;
      cancel = L + PARAMS.cancelLevel * range;
      retrace = L + PARAMS.retraceMin * range;
    }

    const div =
      prevSameIdx != null &&
      rsi[pivotIdx] !== 50 &&
      rsi[prevSameIdx] !== 50 &&
      (dir === -1
        ? H > high[prevSameIdx] && rsi[pivotIdx] < rsi[prevSameIdx]
        : L < low[prevSameIdx] && rsi[pivotIdx] > rsi[prevSameIdx]);

    let validated = false;
    let validatedIdx = -1;
    let invalid = false;
    let missed = false;
    let minLow = low[pivotIdx];
    let maxHigh = high[pivotIdx];

    // Check what happened between the pivot and the fractal confirmation bar.
    // Entry on or before the confirmation bar is not allowed (it would need the future).
    for (let k = pivotIdx + 1; k <= confirmIdx; k++) {
      if (dir === -1) {
        if (low[k] < minLow) minLow = low[k];
        if (low[k] <= cancel) { invalid = true; break; }
        if (!validated) {
          if (high[k] > H) { invalid = true; break; }
          if (low[k] <= retrace) { validated = true; validatedIdx = k; }
        } else if (high[k] >= e1) {
          missed = true; break;
        }
      } else {
        if (high[k] > maxHigh) maxHigh = high[k];
        if (high[k] >= cancel) { invalid = true; break; }
        if (!validated) {
          if (low[k] < L) { invalid = true; break; }
          if (high[k] >= retrace) { validated = true; validatedIdx = k; }
        } else if (low[k] <= e1) {
          missed = true; break;
        }
      }
    }
    if (invalid || missed) return;

    let triggerIdx = -1;
    for (let k = confirmIdx + 1; k < n; k++) {
      if (dir === -1) {
        if (!validated) {
          if (low[k] < minLow) minLow = low[k];
          if (low[k] <= cancel) { invalid = true; break; }
          if (high[k] > H) { invalid = true; break; }
          if (low[k] <= retrace) { validated = true; validatedIdx = k; }
          continue;
        }
        // Do not include the trigger bar itself in the retracement depth:
        // the pullback extreme must be known before entry.
        if (high[k] >= e1) { triggerIdx = k; break; }
        if (low[k] < minLow) minLow = low[k];
        if (low[k] <= cancel) { invalid = true; break; }
      } else {
        if (!validated) {
          if (high[k] > maxHigh) maxHigh = high[k];
          if (high[k] >= cancel) { invalid = true; break; }
          if (low[k] < L) { invalid = true; break; }
          if (high[k] >= retrace) { validated = true; validatedIdx = k; }
          continue;
        }
        if (low[k] <= e1) { triggerIdx = k; break; }
        if (high[k] > maxHigh) maxHigh = high[k];
        if (high[k] >= cancel) { invalid = true; break; }
      }
    }
    if (invalid || triggerIdx < 0) return;

    const retraceDepth = Math.max(0, Math.min(1, dir === -1 ? (H - minLow) / range : (maxHigh - L) / range));
    let reaction = false;
    if (validatedIdx >= 0) {
      const ro = bars.open[validatedIdx];
      const rc = bars.close[validatedIdx];
      const rh = bars.high[validatedIdx];
      const rl = bars.low[validatedIdx];
      const rb = rh - rl;
      if (rb > 0) {
        if (dir === -1) reaction = rc > ro && Math.min(ro, rc) - rl >= 0.25 * rb;
        else reaction = rc < ro && rh - Math.max(ro, rc) >= 0.25 * rb;
      }
    }

    signals.push({
      dir,
      pivotIdx,
      confirmIdx,
      triggerIdx,
      validateIdx: validatedIdx,
      retraceDepth,
      reaction,
      pivotTime: ts[pivotIdx],
      triggerTime: ts[triggerIdx],
      H,
      L,
      range,
      e1,
      e2,
      t0,
      t2,
      stop,
      cancel,
      retrace,
      dualTarget2: e1,
      div,
    });
  };

  for (let p = N; p + N < n; p++) {
    const isH = pivotHigh(p);
    const isL = pivotLow(p);
    if (!isH && !isL) continue;
    // A bar can be both in rare outside bars; process the high first, then the low.
    if (isH) {
      if (lastPivotType === 'H') {
        // Consecutive higher high without a swing low between: this is the same
        // swing adjusted to a higher level.
        if (lastHighIdx != null && high[p] > high[lastHighIdx]) {
          if (lastLowIdx != null && lastLowIdx < p) addSignal(-1, p, lastLowIdx, runPrevSameIdx);
          lastHighIdx = p;
          lastPivotIdx = p;
        }
      } else if (lastLowIdx != null && lastLowIdx < p) {
        // New swing high after a swing low. The previous same-type swing is the
        // previous swing high before that low.
        const prevSame = lastHighIdx;
        runPrevSameIdx = prevSame;
        addSignal(-1, p, lastLowIdx, prevSame);
        lastHighIdx = p;
        lastPivotType = 'H';
        lastPivotIdx = p;
      } else if (lastHighIdx == null) {
        lastHighIdx = p;
        lastPivotType = 'H';
        lastPivotIdx = p;
        runPrevSameIdx = null;
      }
    }
    if (isL) {
      if (lastPivotType === 'L') {
        // Consecutive lower low without a swing high between: adjusted lower level.
        if (lastLowIdx != null && low[p] < low[lastLowIdx]) {
          if (lastHighIdx != null && lastHighIdx < p) addSignal(1, p, lastHighIdx, runPrevSameIdx);
          lastLowIdx = p;
          lastPivotIdx = p;
        }
      } else if (lastHighIdx != null && lastHighIdx < p) {
        const prevSame = lastLowIdx;
        runPrevSameIdx = prevSame;
        addSignal(1, p, lastHighIdx, prevSame);
        lastLowIdx = p;
        lastPivotType = 'L';
        lastPivotIdx = p;
      } else if (lastLowIdx == null) {
        lastLowIdx = p;
        lastPivotType = 'L';
        lastPivotIdx = p;
        runPrevSameIdx = null;
      }
    }
  }

  signals.sort((a, b) => a.triggerIdx - b.triggerIdx || a.pivotIdx - b.pivotIdx);
  return signals;
}

const monthKeyOf = (ts) => {
  const d = new Date(ts);
  return `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, '0')}`;
};

export function monthRange() {
  const out = [];
  for (let y = 2021; y <= 2025; y++) {
    for (let m = 1; m <= 12; m++) out.push(`${y}-${String(m).padStart(2, '0')}`);
  }
  return out;
}

/**
 * Simulate one variant on one symbol. All costs are charged to cash immediately.
 * - spread: half on entry and half on exit for every leg
 * - commission: half on entry, half on exit, per lot, for EURUSD / XAUUSD / XAGUSD
 * - swap: 0.015% of open notional per calendar day
 */
export function simulate(bars, signals, variant, spec, splitMs) {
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
  const cfg = variant;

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

    let units2 = ENTRY2_MULTIPLIER * units1;
    if (spec.leverage) {
      const cap2 = Math.max(0, Math.max(equityBase, 0) * spec.leverage - units1 * fill1) / Math.max(sig.e2, 1e-12);
      units2 = Math.min(units2, cap2);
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

    // Entry 2 can fill on the same bar as entry 1 (a single large extension candle).
    if ((sig.dir === -1 && high[bi] >= sig.e2) || (sig.dir === 1 && low[bi] <= sig.e2)) {
      if (units2 > 0) chargeEntry(pos, sig.e2, units2);
      pos.entry2Pending = false;
      pos.entry2Filled = true;
    }

    // Exit rule is a candle close beyond the hard stop. Check it on the entry bar too.
    if ((sig.dir === -1 && close[bi] >= sig.stop) || (sig.dir === 1 && close[bi] <= sig.stop)) {
      exitUnits(pos, pos.unitsOpen, close[bi], bi, 'stop_close');
    }

    if (pos.unitsOpen > EPS) positions.push(pos);
    else finalize(pos, bi, pos.lastExitReason || 'stop_close');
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

      // Financing / swap for calendar days elapsed since the last charge.
      if (dayIndex > pos.lastSwapDay && pos.unitsOpen > 0) {
        const days = dayIndex - pos.lastSwapDay;
        const swap = Math.abs(pos.unitsOpen) * o * SWAP_PER_DAY * days;
        cash -= swap;
        pos.swapCost += swap;
        pos.tradePnl -= swap;
        pos.lastSwapDay = dayIndex;
      }

      // Entry 2 is a resting order at -0.618 until filled or cancelled.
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

      // Targets are checked intrabar only if entry 2 did not fill on this same bar.
      // That avoids assuming a favourable intrabar path after an extension spike.
      if (!entry2JustFilled && pos.unitsOpen > 0) {
        if (!pos.entry2Filled) {
          const hit = dir === -1 ? l <= sig.t0 : h >= sig.t0;
          if (hit) exitUnits(pos, pos.unitsOpen, sig.t0, bi, 'target1');
        } else if (!cfg.dualTarget) {
          const hit = dir === -1 ? l <= sig.t2 : h >= sig.t2;
          if (hit) exitUnits(pos, pos.unitsOpen, sig.t2, bi, 'target2');
        } else {
          if (!pos.partialDone) {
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
        }
      }

      // Close-of-candle stop. After the first half exits in the dual variant,
      // the remaining stop moves to a close beyond -0.618.
      if (pos.unitsOpen > EPS) {
        let stopLevel = sig.stop;
        if (cfg.dualTarget && pos.entry2Filled && pos.partialDone) stopLevel = sig.e2;
        const hitStop = dir === -1 ? c >= stopLevel : c <= stopLevel;
        if (hitStop) exitUnits(pos, pos.unitsOpen, c, bi, 'stop_close');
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
      if (cfg.divergence && !sig.div) continue;
      if (cfg.block && (wasOpenAtStart || positions.length > 0)) continue;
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
      // charge remaining swap days up to the last bar
      if (dayIndex > pos.lastSwapDay && pos.unitsOpen > 0) {
        const days = dayIndex - pos.lastSwapDay;
        const swap = Math.abs(pos.unitsOpen) * close[bi] * SWAP_PER_DAY * days;
        cash -= swap;
        pos.swapCost += swap;
        pos.tradePnl -= swap;
        pos.lastSwapDay = dayIndex;
      }
      const stopLevel = cfg.dualTarget && pos.entry2Filled && pos.partialDone ? sig.e2 : sig.stop;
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

  // Build the fixed 60-month series Jan 2021 - Dec 2025.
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
  let longTrades = 0;
  let shortTrades = 0;
  let longNet = 0;
  let shortNet = 0;
  let longWins = 0;
  let shortWins = 0;
  let totalSpread = 0;
  let totalComm = 0;
  let totalSwap = 0;
  let entries2 = 0;
  for (const tr of trades) {
    if (tr.net > 0) { grossProfit += tr.net; wins++; }
    else if (tr.net < 0) grossLoss += -tr.net;
    if (tr.dir === 1) {
      longTrades++; longNet += tr.net; if (tr.net > 0) longWins++;
    } else {
      shortTrades++; shortNet += tr.net; if (tr.net > 0) shortWins++;
    }
    totalSpread += tr.spreadCost;
    totalComm += tr.commCost;
    totalSwap += tr.swapCost;
    if (tr.entry2Filled) entries2++;
  }
  const nTrades = trades.length;
  const profitFactor = grossLoss > 0 ? grossProfit / grossLoss : grossProfit > 0 ? null : 0;

  return {
    symbol: spec.symbol,
    variant: variant.id,
    netPct,
    finalEquity,
    trades: nTrades,
    tradesWithEntry2: entries2,
    winRate: nTrades ? (wins / nTrades) * 100 : 0,
    profitFactor,
    maxDDPct: maxDD * 100,
    posMonths,
    negMonths,
    flatMonths,
    months: months.length,
    longTrades,
    longNet,
    longWinRate: longTrades ? (longWins / longTrades) * 100 : 0,
    shortTrades,
    shortNet,
    shortWinRate: shortTrades ? (shortWins / shortTrades) * 100 : 0,
    isPct,
    oosPct,
    totalSpread,
    totalComm,
    totalSwap,
    monthly,
    tradesList: trades,
  };
}

export { DAY_MS, monthKeyOf };
