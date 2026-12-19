// Feature builder and filter menu for the second stage.
// Each filter works on a signal and its pre-computed features at the trigger bar.
// No feature uses a bar after the entry-1 trigger bar.

import { computeAtr, computeRsi, DAY_MS } from './engine.mjs';
import { computeAdx, computeMacd, rollingPercentile, htfEmaMap } from './indicators.mjs';

export function prepareContext(bars) {
  const rsi = computeRsi(bars, 14);
  const atr = computeAtr(bars, 14);
  const adx = computeAdx(bars, 14);
  const macdHist = computeMacd(bars, 12, 26, 9);
  // 30 days of 5-minute bars (crypto has no weekend bars, so this is a
  // trailing sample of roughly 30 market days).
  const atrPct = rollingPercentile(atr, 8640);
  const htf = {
    ema200m15: htfEmaMap(bars, 15, 200),
    ema50m15: htfEmaMap(bars, 15, 50),
    ema200h1: htfEmaMap(bars, 60, 200),
    ema50h1: htfEmaMap(bars, 60, 50),
  };
  return { rsi, atr, adx, macdHist, atrPct, htf };
}

export function attachFeatures(bars, signals, ctx) {
  const { n, open, high, low, close, ts } = bars;
  const { rsi, atr, adx, macdHist, atrPct, htf } = ctx;
  for (const s of signals) {
    const t = s.triggerIdx;
    const p = s.pivotIdx;
    // Entry 1 fills intrabar on bar t. Every close-based feature must come
    // from the last completed bar (b = t - 1) so there is no look-ahead.
    const b = Math.max(0, t - 1);
    const msOfDay = ts[t] % DAY_MS;
    const minutesOfDay = msOfDay / 60_000;
    const hourUtc = minutesOfDay / 60;
    const dow = new Date(ts[t]).getUTCDay();

    let fvg = false;
    const from = Math.max(2, b - 7);
    for (let i = from; i <= b; i++) {
      if (s.dir === 1 && low[i] > high[i - 2]) { fvg = true; break; }
      if (s.dir === -1 && high[i] < low[i - 2]) { fvg = true; break; }
    }

    // Bar-close veto: the trigger bar itself is a strong impulse bar that
    // closes through entry 1. This needs the trigger bar close, so it is only
    // executable if the entry is placed at the bar close (see report).
    const rb = high[t] - low[t];
    const body = Math.abs(close[t] - open[t]);
    const strongBar = rb >= 1.2 * atr[b] && body >= 0.6 * rb;
    const closesThrough = s.dir === -1 ? close[t] >= s.e1 : close[t] <= s.e1;
    const impulseThrough = strongBar && closesThrough;

    s.f = {
      dir: s.dir,
      // Candle data from the previous completed bar.
      close: close[b],
      open: open[b],
      high: high[b],
      low: low[b],
      rsi: rsi[b],
      rsiPrev: b > 0 ? rsi[b - 1] : rsi[b],
      macdHist: macdHist[b],
      adx: adx[b],
      atr: atr[b],
      atrPct: atrPct[b],
      ema200m15: htf.ema200m15[b],
      ema50m15: htf.ema50m15[b],
      ema200h1: htf.ema200h1[b],
      ema50h1: htf.ema50h1[b],
      swingAtr: s.range / (atr[p] || 1),
      retraceDepth: s.retraceDepth,
      reaction: s.reaction,
      barsSinceSwing: t - p,
      hourUtc,
      minutesOfDay,
      dow,
      impulseThrough,
      fvg,
      div: s.div,
    };
  }
  return signals;
}

const aligned = (s, value) =>
  Number.isFinite(value) && (s.dir === 1 ? s.f.close > value : s.f.close < value);

export const FILTERS = [
  {
    id: 'trend_ema200_m15',
    group: 'HTF trend',
    label: 'Close aligned with EMA200 on M15 (above for long, below for short)',
    fn: (s) => aligned(s, s.f.ema200m15),
  },
  {
    id: 'trend_ema50_m15',
    group: 'HTF trend',
    label: 'Close aligned with EMA50 on M15',
    fn: (s) => aligned(s, s.f.ema50m15),
  },
  {
    id: 'trend_ema200_h1',
    group: 'HTF trend',
    label: 'Close aligned with EMA200 on H1',
    fn: (s) => aligned(s, s.f.ema200h1),
  },
  {
    id: 'trend_ema50_h1',
    group: 'HTF trend',
    label: 'Close aligned with EMA50 on H1',
    fn: (s) => aligned(s, s.f.ema50h1),
  },
  {
    id: 'rsi_side',
    group: 'Momentum',
    label: 'RSI(14) above 50 for long, below 50 for short',
    fn: (s) => (s.dir === 1 ? s.f.rsi > 50 : s.f.rsi < 50),
  },
  {
    id: 'rsi_turn',
    group: 'Momentum',
    label: 'RSI(14) rising for long, falling for short vs previous bar',
    fn: (s) => (s.dir === 1 ? s.f.rsi > s.f.rsiPrev : s.f.rsi < s.f.rsiPrev),
  },
  {
    id: 'macd_hist',
    group: 'Momentum',
    label: 'MACD(12,26,9) histogram positive for long, negative for short',
    fn: (s) => (s.dir === 1 ? s.f.macdHist > 0 : s.f.macdHist < 0),
  },
  {
    id: 'adx_ge20',
    group: 'Momentum',
    label: 'ADX(14) at least 20',
    fn: (s) => s.f.adx >= 20,
  },
  {
    id: 'adx_ge25',
    group: 'Momentum',
    label: 'ADX(14) at least 25',
    fn: (s) => s.f.adx >= 25,
  },
  {
    id: 'atr_band_25_90',
    group: 'Volatility',
    label: 'ATR(14) percentile in [25, 90] of trailing 30 days',
    fn: (s) => s.f.atrPct >= 0.25 && s.f.atrPct <= 0.9,
  },
  {
    id: 'swing_ge3atr',
    group: 'Volatility',
    label: 'Swing leg at least 3 x ATR(14)',
    fn: (s) => s.f.swingAtr >= 3,
  },
  {
    id: 'swing_ge4atr',
    group: 'Volatility',
    label: 'Swing leg at least 4 x ATR(14)',
    fn: (s) => s.f.swingAtr >= 4,
  },
  {
    id: 'london_only',
    group: 'Time (UTC)',
    label: 'Entry between 07:00 and 16:00 UTC',
    fn: (s) => s.f.hourUtc >= 7 && s.f.hourUtc < 16,
  },
  {
    id: 'ny_open_only',
    group: 'Time (UTC)',
    label: 'Entry between 13:30 and 17:00 UTC',
    fn: (s) => s.f.minutesOfDay >= 810 && s.f.minutesOfDay < 1020,
  },
  {
    id: 'skip_asia',
    group: 'Time (UTC)',
    label: 'No entry between 00:00 and 07:00 UTC',
    fn: (s) => s.f.hourUtc >= 7,
  },
  {
    id: 'avoid_session_edges',
    group: 'Time (UTC)',
    label: 'Skip first 15 min after 07:00/13:30 and last 15 min before 21:00 UTC',
    fn: (s) => {
      const m = s.f.minutesOfDay;
      const inRange = (a, b) => m >= a && m < b;
      return !inRange(420, 435) && !inRange(810, 825) && !inRange(1245, 1260);
    },
  },
  {
    id: 'skip_monday',
    group: 'Time (UTC)',
    label: 'No entry on Monday',
    fn: (s) => s.f.dow !== 1,
  },
  {
    id: 'skip_friday',
    group: 'Time (UTC)',
    label: 'No entry on Friday',
    fn: (s) => s.f.dow !== 5,
  },
  {
    id: 'retrace_ge50',
    group: 'Level quality',
    label: 'Retracement before entry at least 50% of the swing',
    fn: (s) => s.f.retraceDepth >= 0.5,
  },
  {
    id: 'retrace_ge618',
    group: 'Level quality',
    label: 'Retracement before entry at least 61.8% of the swing',
    fn: (s) => s.f.retraceDepth >= 0.618,
  },
  {
    id: 'bars_since_swing_le288',
    group: 'Level quality',
    label: 'Entry within 288 bars (1 day) of the swing pivot',
    fn: (s) => s.f.barsSinceSwing <= 288,
  },
  {
    id: 'bars_since_swing_le576',
    group: 'Level quality',
    label: 'Entry within 576 bars (2 days) of the swing pivot',
    fn: (s) => s.f.barsSinceSwing <= 576,
  },
  {
    id: 'reaction_candle',
    group: 'Level quality',
    label: 'Reaction candle at the retracement bar (closes against the pullback with a wick)',
    fn: (s) => s.f.reaction,
  },
  {
    id: 'divergence',
    group: 'Divergence',
    label: 'RSI(14) regular pivot divergence at the swing',
    fn: (s) => s.f.div,
  },
  {
    id: 'skip_impulse_through',
    group: 'Price action',
    label: 'Bar-close veto: skip if the trigger bar is a strong impulse (>=1.2 ATR, body >=60%) closing through entry 1',
    fn: (s) => !s.f.impulseThrough,
  },
  {
    id: 'require_fvg',
    group: 'Price action',
    label: 'Fair value gap / imbalance in trade direction in the last 8 bars',
    fn: (s) => s.f.fvg,
  },
];

export const FILTER_MAP = Object.fromEntries(FILTERS.map((f) => [f.id, f]));

export function makeFilter(ids) {
  if (!ids || ids.length === 0) return { ids: [], fn: () => true, label: 'none' };
  const fns = ids.map((id) => {
    const f = FILTER_MAP[id];
    if (!f) throw new Error(`Unknown filter: ${id}`);
    return f;
  });
  return {
    ids: [...ids],
    label: ids.join(' + '),
    fn: (s) => {
      for (const f of fns) if (!f.fn(s)) return false;
      return true;
    },
  };
}

export const EXIT_MODELS = [
  { id: 'simple_0', label: 'Simple 0 (0 if entry 1 only, -0.414 after entry 2)', k: null, dual: false },
  { id: 'simple_414', label: 'All units at -0.414', k: null, dual: false },
  { id: 'fixed_1R', label: 'Fixed 1R target', k: 1, dual: false },
  { id: 'fixed_1_5R', label: 'Fixed 1.5R target', k: 1.5, dual: false },
  { id: 'fixed_2R', label: 'Fixed 2R target', k: 2, dual: false },
  { id: 'fixed_3R', label: 'Fixed 3R target', k: 3, dual: false },
  { id: 'dual', label: 'Dual target: 50% at -0.414, 50% at -0.272', k: null, dual: true },
];
export const EXIT_MAP = Object.fromEntries(EXIT_MODELS.map((e) => [e.id, e]));

export const STOP_MODELS = [
  { id: 'close', label: 'Close stop: exit at candle close beyond -0.87' },
  { id: 'hard', label: 'Hard stop: limit at the -0.87 level (intrabar)' },
];
export const STOP_MAP = Object.fromEntries(STOP_MODELS.map((s) => [s.id, s]));

export const LOT_RATIOS = [1, 2, 3];
