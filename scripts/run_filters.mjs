// Stage 1: test each filter alone on the two better bases from the last run
// (V2 on DJIUSD was least negative; V4 had the highest profit factor).
// Selection is based on in-sample only; the holdout is reported next to it.

import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { SYMBOLS } from '../src/config.mjs';
import { FILTERS } from '../src/filters.mjs';
import { loadSymbol, variantById, baselineCfg, runCfg, METRIC_HEADER, metricCells } from '../src/pipeline.mjs';

const only = process.argv.includes('--symbols')
  ? new Set(process.argv[process.argv.indexOf('--symbols') + 1].split(','))
  : null;

mkdirSync('results', { recursive: true });
const bases = ['V2', 'V4'];
const header = ['symbol', 'base', 'filter_id', 'filter_group', 'filter_label', ...METRIC_HEADER];
const lines = [header.join(',')];

for (const spec of SYMBOLS) {
  if (only && !only.has(spec.symbol)) continue;
  const t0 = Date.now();
  const data = loadSymbol(spec);
  for (const vid of bases) {
    const base = variantById(vid);
    const baseCfg = baselineCfg(base, { label: 'baseline' });
    const baseRes = runCfg(data, baseCfg);
    lines.push([spec.symbol, vid, 'none', 'baseline', 'No filter', ...metricCells(baseRes)].join(','));
    for (const flt of FILTERS) {
      const cfg = baselineCfg(base, { filterIds: [flt.id], label: flt.label });
      const res = runCfg(data, cfg);
      lines.push([spec.symbol, vid, flt.id, flt.group, `"${flt.label.replaceAll('"', '')}"`, ...metricCells(res)].join(','));
    }
  }
  process.stderr.write(`${spec.symbol}: ${bases.length * (FILTERS.length + 1)} runs [${((Date.now() - t0) / 1000).toFixed(1)}s]\n`);
}

writeFileSync(join('results', 'filters_single.csv'), lines.join('\n') + '\n');
process.stderr.write(`Wrote ${lines.length - 1} rows to results/filters_single.csv\n`);
