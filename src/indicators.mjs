// Extra indicators used by the filter and R:R stage. All arrays are aligned to
// the 5-minute bars. Nothing here uses future bars.

export function ema(values, length) {
  const n = values.length;
  const out = new Float64Array(n);
  if (n === 0) return out;
  const k = 2 / (length + 1);
  out[0] = values[0];
  for (let i = 1; i < n; i++) out[i] = values[i] * k + out[i - 1] * (1 - k);
  return out;
}

export function computeAdx(bars, length) {
  const { n, high, low, close } = bars;
  const adx = new Float64Array(n);
  if (n <= length * 2) return adx;
  const tr = new Float64Array(n);
  const plusDM = new Float64Array(n);
  const minusDM = new Float64Array(n);
  tr[0] = high[0] - low[0];
  for (let i = 1; i < n; i++) {
    const up = high[i] - high[i - 1];
    const down = low[i - 1] - low[i];
    plusDM[i] = up > down && up > 0 ? up : 0;
    minusDM[i] = down > up && down > 0 ? down : 0;
    tr[i] = Math.max(high[i] - low[i], Math.abs(high[i] - close[i - 1]), Math.abs(low[i] - close[i - 1]));
  }
  let sTr = 0;
  let sPlus = 0;
  let sMinus = 0;
  for (let i = 1; i <= length; i++) {
    sTr += tr[i];
    sPlus += plusDM[i];
    sMinus += minusDM[i];
  }
  const dx = new Float64Array(n);
  const dxStart = length;
  const pushDx = (i) => {
    const pdi = sTr > 0 ? (100 * sPlus) / sTr : 0;
    const mdi = sTr > 0 ? (100 * sMinus) / sTr : 0;
    const sum = pdi + mdi;
    dx[i] = sum > 0 ? (100 * Math.abs(pdi - mdi)) / sum : 0;
  };
  pushDx(dxStart);
  for (let i = length + 1; i < n; i++) {
    sTr = sTr - sTr / length + tr[i];
    sPlus = sPlus - sPlus / length + plusDM[i];
    sMinus = sMinus - sMinus / length + minusDM[i];
    pushDx(i);
  }
  // First ADX = average of the first `length` DX values.
  let sum = 0;
  let cnt = 0;
  for (let i = dxStart; i < Math.min(n, dxStart + length); i++) {
    sum += dx[i];
    cnt++;
  }
  let prev = cnt > 0 ? sum / cnt : 0;
  adx[Math.min(n - 1, dxStart + length - 1)] = prev;
  for (let i = dxStart + length; i < n; i++) {
    prev = (prev * (length - 1) + dx[i]) / length;
    adx[i] = prev;
  }
  // Fill the warm-up region with the first value (filters use a threshold, and
  // early bars only matter for the first day; mark them as 0 instead).
  return adx;
}

export function computeMacd(bars, fast = 12, slow = 26, signal = 9) {
  const { n, close } = bars;
  const ef = ema(close, fast);
  const es = ema(close, slow);
  const line = new Float64Array(n);
  for (let i = 0; i < n; i++) line[i] = ef[i] - es[i];
  const sig = ema(line, signal);
  const hist = new Float64Array(n);
  for (let i = 0; i < n; i++) hist[i] = line[i] - sig[i];
  return hist;
}

/**
 * Rolling percentile of `values[i]` inside the trailing inclusive window of
 * `window + 1` bars ending at i. Uses a Fenwick tree over compressed ranks.
 */
export function rollingPercentile(values, window) {
  const n = values.length;
  const out = new Float64Array(n);
  if (n === 0) return out;
  const sorted = Float64Array.from(values).sort();
  const uniq = [];
  for (let i = 0; i < sorted.length; i++) {
    if (i === 0 || sorted[i] !== sorted[i - 1]) uniq.push(sorted[i]);
  }
  const m = uniq.length;
  const rankOf = (v) => {
    let lo = 0;
    let hi = m - 1;
    let ans = 0;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      if (uniq[mid] <= v) { ans = mid; lo = mid + 1; } else hi = mid - 1;
    }
    return ans;
  };
  const bit = new Int32Array(m + 1);
  const add = (idx, delta) => {
    for (let i = idx + 1; i <= m; i += i & -i) bit[i] += delta;
  };
  const sumTo = (idx) => {
    let s = 0;
    for (let i = idx + 1; i > 0; i -= i & -i) s += bit[i];
    return s;
  };
  for (let i = 0; i < n; i++) {
    const r = rankOf(values[i]);
    add(r, 1);
    if (i - window - 1 >= 0) add(rankOf(values[i - window - 1]), -1);
    const count = Math.min(i + 1, window + 1);
    out[i] = sumTo(r) / count;
  }
  return out;
}

/**
 * EMA on a higher timeframe (15 or 60 minutes), mapped back to each 5-minute
 * bar using only the last completed higher-timeframe bar.
 */
export function htfEmaMap(bars, minutes, length) {
  const { n, ts, close } = bars;
  const step = minutes * 60_000;
  const out = new Float64Array(n).fill(NaN);
  if (n === 0) return out;
  const keys = [];
  const htfClose = [];
  for (let i = 0; i < n; i++) {
    const k = Math.floor(ts[i] / step) * step;
    if (k !== keys[keys.length - 1]) {
      keys.push(k);
      htfClose.push(close[i]);
    } else {
      htfClose[htfClose.length - 1] = close[i];
    }
  }
  const emaVals = ema(Float64Array.from(htfClose), length);
  let p = -1;
  for (let i = 0; i < n; i++) {
    while (p + 1 < keys.length && keys[p + 1] + step <= ts[i]) p++;
    if (p >= 0) out[i] = emaVals[p];
  }
  return out;
}
