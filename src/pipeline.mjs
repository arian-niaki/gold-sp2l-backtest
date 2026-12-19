// Shared load/prepare helpers for the filter, R:R and weekly scripts.

import { existsSync } from 'node:fs';
import { join } from 'node:path';
import { SPLIT, VARIANTS, START, END } from './config.mjs';
import { loadBars, generateSignals, monthRange } from './engine.mjs';
import { prepareContext, attachFeatures, makeFilter, EXIT_MAP } from './filters.mjs';
import { simulate2 } from './sim2.mjs';

export const splitMs = Date.parse(SPLIT);
export const startMs = Date.parse(START);
export const endMs = Date.parse(END);

export function loadSymbol(spec) {
  const file = join('data', 'raw', `${spec.file}-m5-bid-2021-01-01-2025-12-31.csv`);
  if (!existsSync(file)) throw new Error(`Missing data file: ${file}`);
  const bars = loadBars(file, { crypto: !!spec.crypto });
  const signals = generateSignals(bars);
  const ctx = prepareContext(bars);
  attachFeatures(bars, signals, ctx);
  return { spec, bars, signals };
}

export function variantById(id) {
  const v = VARIANTS.find((x) => x.id === id);
  if (!v) throw new Error(`Unknown variant: ${id}`);
  return v;
}

export function baselineCfg(base, overrides = {}) {
  const exitModel = overrides.exitModel || (base.dualTarget ? 'dual' : 'simple_0');
  if (!EXIT_MAP[exitModel]) throw new Error(`Unknown exit model: ${exitModel}`);
  const filterIds = overrides.filterIds || [];
  const filter = makeFilter(filterIds);
  return {
    base,
    exitModel,
    stopModel: overrides.stopModel || 'close',
    entry2Mult: overrides.entry2Mult ?? 2,
    filterIds,
    filterFn: filter.fn,
    label: overrides.label || '',
  };
}

export function runCfg(data, cfg) {
  return simulate2(data.bars, data.signals, cfg, data.spec, splitMs);
}

export const METRIC_HEADER = [
  'is_net_pct', 'holdout_net_pct', 'net_pct', 'trades', 'trades_is', 'trades_oos',
  'win_rate_pct', 'profit_factor', 'max_dd_pct', 'positive_months', 'negative_months',
  'flat_months', 'months_total', 'sum_r', 'is_sum_r', 'oos_sum_r',
  'spread_usd', 'commission_usd', 'swap_usd',
];

export function metricCells(r) {
  const f = (v, d = 2) => (v == null ? 'inf' : Number(v).toFixed(d));
  return [
    f(r.isPct), f(r.oosPct), f(r.netPct), r.trades, r.tradesIs, r.tradesOos,
    f(r.winRate, 1), f(r.profitFactor), f(r.maxDDPct, 1), r.posMonths, r.negMonths,
    r.flatMonths, r.months, f(r.sumR, 3), f(r.isSumR, 3), f(r.oosSumR, 3),
    f(r.totalSpread), f(r.totalComm), f(r.totalSwap),
  ];
}

export { monthRange };
