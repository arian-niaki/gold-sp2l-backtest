// Stage 3: combinations. Selection is made from in-sample results only:
//  - top 6 single filters per base by in-sample total R (from filters_single.csv)
//  - top 3 R:R cases per base by in-sample total R (from rr_grid.csv)
// Tested: all pairs and triples of the top filters (on the original exit model),
// each top filter with the top 3 R:R cases, and all pairs/triples with the top
// R:R case. The holdout is reported next to the in-sample result.

import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { SYMBOLS } from '../src/config.mjs';
import { makeFilter } from '../src/filters.mjs';
import { loadSymbol, variantById, baselineCfg, runCfg, METRIC_HEADER, metricCells } from '../src/pipeline.mjs';
import { parseCsv } from '../src/csv.mjs';

const only = process.argv.includes('--symbols')
  ? new Set(process.argv[process.argv.indexOf('--symbols') + 1].split(','))
  : null;

const filterRows = parseCsv('results/filters_single.csv');
const rrRows = parseCsv('results/rr_grid.csv');
const bases = ['V2', 'V4'];

function topFilters(base) {
  const ids = [...new Set(filterRows.filter((r) => r.base === base).map((r) => r.filter_id))]
    .filter((id) => id !== 'none' && !(base === 'V2' && id === 'divergence'));
  const sum = (id) => filterRows
    .filter((r) => r.base === base && r.filter_id === id)
    .reduce((s, r) => s + r.is_sum_r, 0);
  return ids.sort((a, b) => sum(b) - sum(a)).slice(0, 6);
}

function topRr(base) {
  const cases = [...new Set(rrRows.filter((r) => r.base === base).map((r) => r.case_id))];
  const sum = (id) => rrRows
    .filter((r) => r.base === base && r.case_id === id)
    .reduce((s, r) => s + r.is_sum_r, 0);
  return cases.sort((a, b) => sum(b) - sum(a)).slice(0, 3);
}

const parseCase = (caseId) => {
  const [, exitModel, stopModel, ratio] = caseId.split('|');
  return { exitModel, stopModel, entry2Mult: Number(ratio.split(':')[1]) };
};

const combosOf = (arr) => {
  const out = [];
  for (let i = 0; i < arr.length; i++) {
    for (let j = i + 1; j < arr.length; j++) {
      out.push([arr[i], arr[j]]);
      for (let k = j + 1; k < arr.length; k++) out.push([arr[i], arr[j], arr[k]]);
    }
  }
  return out;
};

const selection = {};
for (const base of bases) {
  selection[base] = { filters: topFilters(base), rr: topRr(base), combos: combosOf(topFilters(base)) };
  process.stderr.write(`${base}: filters=${selection[base].filters.join(',')} rr=${selection[base].rr.join(',')}\n`);
}

mkdirSync('results', { recursive: true });
const header = [
  'symbol', 'base', 'source', 'filter_ids', 'rr_case', ...METRIC_HEADER,
];
const lines = [header.join(',')];

for (const spec of SYMBOLS) {
  if (only && !only.has(spec.symbol)) continue;
  const t0 = Date.now();
  const data = loadSymbol(spec);
  let runs = 0;
  for (const base of bases) {
    const baseObj = variantById(base);
    const sel = selection[base];
    const defaultCase = base === 'V2' ? 'V2|simple_0|close|1:2' : 'V4|dual|close|1:2';
    const run = (source, filterIds, caseId) => {
      const rc = parseCase(caseId);
      const cfg = baselineCfg(baseObj, {
        filterIds,
        exitModel: rc.exitModel,
        stopModel: rc.stopModel,
        entry2Mult: rc.entry2Mult,
        label: `${filterIds.join('+') || 'none'}|${caseId}`,
      });
      const res = runCfg(data, cfg);
      lines.push([
        spec.symbol, base, source, filterIds.join('+'), caseId, ...metricCells(res),
      ].join(','));
      runs++;
    };
    // Pairs and triples on the original exit model.
    for (const c of sel.combos) run('combo_original_rr', c, defaultCase);
    // Single filters crossed with the top 3 R:R cases.
    for (const flt of sel.filters) {
      for (const rr of sel.rr) run('single_top_rr', [flt], rr);
    }
    // Pairs and triples crossed with the top R:R case.
    for (const c of sel.combos) run('combo_top_rr', c, sel.rr[0]);
  }
  process.stderr.write(`${spec.symbol}: ${runs} runs [${((Date.now() - t0) / 1000).toFixed(1)}s]\n`);
}

writeFileSync(join('results', 'filter_combos.csv'), lines.join('\n') + '\n');
writeFileSync(join('results', 'combos_selection.json'), JSON.stringify(selection, null, 2) + '\n');
process.stderr.write(`Wrote ${lines.length - 1} rows to results/filter_combos.csv\n`);
