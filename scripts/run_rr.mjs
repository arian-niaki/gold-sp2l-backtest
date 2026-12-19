// Stage 2: R:R grid on the two better bases (V2 and V4), unfiltered.
// exit model x stop model x entry-2 lot ratio, all symbols, last-run costs.

import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { SYMBOLS } from '../src/config.mjs';
import { EXIT_MODELS, STOP_MODELS, LOT_RATIOS } from '../src/filters.mjs';
import { loadSymbol, variantById, baselineCfg, runCfg, METRIC_HEADER, metricCells } from '../src/pipeline.mjs';

const only = process.argv.includes('--symbols')
  ? new Set(process.argv[process.argv.indexOf('--symbols') + 1].split(','))
  : null;

mkdirSync('results', { recursive: true });
const bases = ['V2', 'V4'];
const header = [
  'symbol', 'base', 'exit_model', 'stop_model', 'entry2_ratio', 'case_id', ...METRIC_HEADER,
];
const lines = [header.join(',')];
let runs = 0;

for (const spec of SYMBOLS) {
  if (only && !only.has(spec.symbol)) continue;
  const t0 = Date.now();
  const data = loadSymbol(spec);
  for (const vid of bases) {
    const base = variantById(vid);
    for (const em of EXIT_MODELS) {
      for (const sm of STOP_MODELS) {
        for (const ratio of LOT_RATIOS) {
          const caseId = `${vid}|${em.id}|${sm.id}|1:${ratio}`;
          const cfg = baselineCfg(base, {
            exitModel: em.id, stopModel: sm.id, entry2Mult: ratio, label: caseId,
          });
          const res = runCfg(data, cfg);
          lines.push([
            spec.symbol, vid, em.id, sm.id, ratio, caseId, ...metricCells(res),
          ].join(','));
          runs++;
        }
      }
    }
  }
  process.stderr.write(`${spec.symbol}: ${bases.length * EXIT_MODELS.length * STOP_MODELS.length * LOT_RATIOS.length} runs [${((Date.now() - t0) / 1000).toFixed(1)}s]\n`);
}

writeFileSync(join('results', 'rr_grid.csv'), lines.join('\n') + '\n');
process.stderr.write(`Wrote ${lines.length - 1} rows (${runs} runs) to results/rr_grid.csv\n`);
