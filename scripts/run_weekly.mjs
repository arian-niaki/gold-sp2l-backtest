// Stage 4: weekly auto-optimisation (rolling, trailing 26 weeks, no lookahead).
// Three candidate pools per symbol:
//   A plain fib        : V1..V6 with their original exit models
//   B best filtered fib: V2/V4 x {no filter, top-3 IS filter sets} with original exits
//   C best R:R variant : full R:R grid (exit x stop x lot ratio) on V2 and V4
// Filter sets for pool B were ranked on in-sample total R with at least 500
// in-sample trades across the 11 symbols (see report).

import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { SYMBOLS, VARIANTS } from '../src/config.mjs';
import { EXIT_MODELS, STOP_MODELS, LOT_RATIOS } from '../src/filters.mjs';
import { loadSymbol, variantById, baselineCfg, runCfg, splitMs } from '../src/pipeline.mjs';
import { runWeeklyRefit } from '../src/weekly.mjs';
import { parseCsv } from '../src/csv.mjs';

const only = process.argv.includes('--symbols')
  ? new Set(process.argv[process.argv.indexOf('--symbols') + 1].split(','))
  : null;

const FILTER_SETS_B = [
  [], // no filter
  ['trend_ema200_m15', 'trend_ema50_h1'],
  ['ny_open_only', 'divergence'],
  ['divergence', 'macd_hist'],
];

function buildPools(baseByVariant) {
  const pools = [];
  // A: plain fib, six variants.
  pools.push({
    pool: 'A_plain_fib',
    fallbackId: 'V2',
    candidates: VARIANTS.map((v) => ({
      id: v.id,
      cfg: baselineCfg(v, { exitModel: v.dualTarget ? 'dual' : 'simple_0' }),
    })),
  });
  // B: best filtered fib.
  const bCands = [];
  for (const vid of ['V2', 'V4']) {
    const base = baseByVariant[vid];
    const origExit = base.dualTarget ? 'dual' : 'simple_0';
    for (const fs of FILTER_SETS_B) {
      const id = `${vid}|${fs.length ? fs.join('+') : 'none'}`;
      bCands.push({
        id,
        cfg: baselineCfg(base, { filterIds: fs, exitModel: origExit }),
      });
    }
  }
  pools.push({ pool: 'B_best_filtered_fib', fallbackId: 'V2|none', candidates: bCands });
  // C: best R:R variant, full grid.
  const cCands = [];
  for (const vid of ['V2', 'V4']) {
    const base = baseByVariant[vid];
    for (const em of EXIT_MODELS) {
      for (const sm of STOP_MODELS) {
        for (const ratio of LOT_RATIOS) {
          const id = `${vid}|${em.id}|${sm.id}|1:${ratio}`;
          cCands.push({
            id,
            cfg: baselineCfg(base, { exitModel: em.id, stopModel: sm.id, entry2Mult: ratio, label: id }),
          });
        }
      }
    }
  }
  pools.push({ pool: 'C_best_rr', fallbackId: 'V2|simple_0|close|1:2', candidates: cCands });
  return pools;
}

mkdirSync('results', { recursive: true });
const baseByVariant = Object.fromEntries(VARIANTS.map((v) => [v.id, v]));

const weeklyHeader = [
  'symbol', 'pool', 'is_pct', 'holdout_pct', 'net_pct', 'trades', 'trades_is', 'trades_oos',
  'win_rate_pct', 'profit_factor', 'max_dd_pct', 'positive_weeks', 'negative_weeks', 'weeks',
  'positive_months', 'negative_months', 'flat_months', 'months_total',
  'switches', 'distinct_chosen', 'modal_candidate', 'modal_share_pct', 'top_choices',
  'static_best', 'static_is_pct', 'static_holdout_pct', 'static_net_pct',
  'fallback_id', 'fallback_is_pct', 'fallback_holdout_pct', 'fallback_net_pct',
  'refit_gain_holdout_pct', 'refit_gain_net_vs_fallback_pct',
];
const wLines = [weeklyHeader.join(',')];
const cLines = [['symbol', 'pool', 'week_start', 'chosen_id', 'trailing_trades', 'trailing_sum_r'].join(',')];
const sLines = [['symbol', 'pool', 'candidate_id', 'weeks_chosen', 'share_pct'].join(',')];
const fmt = (v, d = 2) => (v == null ? 'inf' : Number(v).toFixed(d));

for (const spec of SYMBOLS) {
  if (only && !only.has(spec.symbol)) continue;
  const t0 = Date.now();
  const data = loadSymbol(spec);
  const pools = buildPools(baseByVariant);
  let sims = 0;
  for (const pool of pools) {
    const candidates = pool.candidates.map((c) => {
      const res = runCfg(data, c.cfg);
      sims++;
      return { id: c.id, trades: res.tradesList.map((t) => ({ entryTime: t.entryTime, rMultiple: t.rMultiple })) };
    });
    const out = runWeeklyRefit(candidates, {
      splitMs,
      trailingWeeks: 26,
      minTrades: 10,
      minStaticTrades: 10,
      fallbackId: pool.fallbackId,
    });
    const r = out.rolling;
    const s = out.staticBest;
    const fb = out.fallback;
    const gainHoldout = s ? r.oosPct - s.oosSumR : '';
    wLines.push([
      spec.symbol, pool.pool, fmt(r.isPct), fmt(r.oosPct), fmt(r.netPct), r.trades, r.tradesIs, r.tradesOos,
      fmt(r.winRate, 1), fmt(r.profitFactor), fmt(r.maxDDPct, 1), r.posWeeks, r.negWeeks, r.weeks,
      r.posMonths, r.negMonths, r.flatMonths, 60,
      out.stability.switches, out.stability.distinct, out.stability.modalId, fmt(out.stability.modalSharePct, 1),
      `"${out.stability.topChoices}"`,
      s ? s.id : 'none', s ? fmt(s.isSumR) : '', s ? fmt(s.oosSumR) : '', s ? fmt(s.sumR) : '',
      fb.id, fmt(fb.isPct), fmt(fb.oosPct), fmt(fb.netPct),
      gainHoldout === '' ? '' : fmt(gainHoldout), fmt(r.netPct - fb.netPct),
    ].join(','));
    for (const ch of out.chosenWeeks) {
      cLines.push([spec.symbol, pool.pool, ch.weekStart, ch.chosenId, ch.trailingTrades, fmt(ch.trailingSumR, 3)].join(','));
    }
    for (const ch of out.choices) {
      sLines.push([spec.symbol, pool.pool, `"${ch.id}"`, ch.weeks, fmt(ch.sharePct, 2)].join(','));
    }
  }
  process.stderr.write(`${spec.symbol}: ${sims} candidate sims, 3 pools [${((Date.now() - t0) / 1000).toFixed(1)}s]\n`);
}

writeFileSync(join('results', 'weekly_refit.csv'), wLines.join('\n') + '\n');
writeFileSync(join('results', 'weekly_choices.csv'), cLines.join('\n') + '\n');
writeFileSync(join('results', 'weekly_stability.csv'), sLines.join('\n') + '\n');
process.stderr.write(`Wrote ${wLines.length - 1} rows to results/weekly_refit.csv\n`);
