// Build results/REPORT_FILTERS.md from the CSV outputs of the four stages.
import { readFileSync, writeFileSync } from 'node:fs';
import { FILTERS, EXIT_MODELS, STOP_MODELS, LOT_RATIOS } from '../src/filters.mjs';
import { parseCsv } from '../src/csv.mjs';

const single = parseCsv('results/filters_single.csv');
const rr = parseCsv('results/rr_grid.csv');
const combos = parseCsv('results/filter_combos.csv');
const weekly = parseCsv('results/weekly_refit.csv');
const stability = parseCsv('results/weekly_stability.csv');
const selection = JSON.parse(readFileSync('results/combos_selection.json', 'utf8'));

const n = (v, d = 2) => (v == null || v === '' ? '' : Number.isFinite(+v) ? (+v).toFixed(d) : 'inf');
const pct = (v, d = 1) => `${v > 0 ? '+' : ''}${n(v, d)}%`;
const pf = (v) => (v === Infinity ? 'inf' : n(v, 2));
const avg = (a, k) => (a.length ? a.reduce((s, r) => s + (+r[k] || 0), 0) / a.length : 0);
const sum = (a, k) => a.reduce((s, r) => s + (+r[k] || 0), 0);
const pool = (arr, keyFn) => {
  const m = new Map();
  for (const r of arr) {
    const k = keyFn(r);
    if (!m.has(k)) m.set(k, []);
    m.get(k).push(r);
  }
  return [...m].map(([k, a]) => ({
    k, a,
    avgIS: avg(a, 'is_net_pct'), avgOOS: avg(a, 'holdout_net_pct'),
    sumISR: sum(a, 'is_sum_r'), sumOOSR: sum(a, 'oos_sum_r'),
    posIS: a.filter((r) => r.is_net_pct > 0).length,
    both: a.filter((r) => r.is_net_pct > 0 && r.holdout_net_pct > 0).length,
    trIS: sum(a, 'trades_is'), trOOS: sum(a, 'trades_oos'), tr: sum(a, 'trades'),
  }));
};

const all = [
  ...single.map((r) => ({ ...r, disp: `${r.symbol} | ${r.base} | ${r.filter_id === 'none' ? 'baseline' : r.filter_id}`, source: 'filter' })),
  ...rr.map((r) => ({ ...r, disp: `${r.symbol} | ${r.case_id}`, source: 'R:R grid' })),
  ...combos.map((r) => ({ ...r, disp: `${r.symbol} | ${r.base} | ${r.filter_ids} | ${r.rr_case}`, source: 'combo' })),
];
const both = all.filter((r) => r.is_net_pct > 0 && r.holdout_net_pct > 0);
const robust = both.filter((r) => r.trades_is >= 50 && r.trades_oos >= 25).sort((a, b) => b.is_net_pct - a.is_net_pct);
const small = both.filter((r) => !(r.trades_is >= 50 && r.trades_oos >= 25));
const singleCfg = FILTERS.length * 2;
const rrCfg = EXIT_MODELS.length * STOP_MODELS.length * LOT_RATIOS.length * 2;
const comboCfg = new Set(combos.map((r) => `${r.base}|${r.filter_ids}|${r.rr_case}`)).size;
const totalCfg = singleCfg + rrCfg + comboCfg;
const rowsN = single.length + rr.length + combos.length;
const weeklyCand = (6 + 8 + 84) * 11;
const syms = [...new Set(single.map((r) => r.symbol))];

let md = '';
md += '# Fibo Pullback — Filters, R:R Models and Weekly Auto-Optimization\n\n';
md += '**Period:** 2021-01-01 to 2025-12-30 · 5-minute Dukascopy bid data · 11 symbols  \n';
md += '**In-sample (IS):** 2021-01-01 to 2024-06-30 · **Holdout:** 2024-07-01 to 2025-12-31  \n';
md += '**Costs and engine:** same as the first report — half spread on entry and exit, $4.20/lot round turn on EURUSD/XAUUSD/XAGUSD, 0.015% notional swap per calendar day, crypto 1:10 cap and no weekend bars.  \n';
md += '**Account:** one independent $10,000 account per symbol and case, 1% risk from entry 1 to the -0.87 stop.  \n';
md += '**Selection:** every filter, R:R case, combination and weekly pool was ranked on **in-sample data only**. The holdout is reported next to it and was not used to pick a case.\n\n';

md += '## Verdict\n\n';
md += `- **No filter, R:R case or combination makes the strategy profitable across the 11 symbols.** ${totalCfg} distinct configurations on 11 symbols (${rowsN.toLocaleString('en-US')} full backtest rows), plus ${weeklyCand.toLocaleString('en-US')} weekly candidate runs.\n`;
md += '- **Exit model and lot ratio were a large part of the problem.** A fixed 1R–3R target with a 1:1 lot ratio roughly halves the pooled loss in R terms versus the original simple-0 target at 1:2 (V2: -518R vs -1,138R in-sample). The -0.414 all-units target is the worst. Even the best R:R model is still negative in aggregate.\n';
md += '- **Filters did not add a broad edge.** Every single filter is negative in aggregate on both bases. The least-small positive single filter is LTCUSD V2 with `ny_open_only`: 118 trades, IS +4.76%, holdout +2.18%, PF 1.21.\n';
md += `- **Weekly refit does not create a general edge.** Pool averages: plain fib rolling net ${n(avg(weekly.filter((r) => r.pool === 'A_plain_fib'), 'net_pct'), 1)}% vs fallback ${n(avg(weekly.filter((r) => r.pool === 'A_plain_fib'), 'fallback_net_pct'), 1)}%; best-filtered steering ${n(avg(weekly.filter((r) => r.pool === 'B_best_filtered_fib'), 'net_pct'), 1)}% vs a single IS-picked candidate at ${n(avg(weekly.filter((r) => r.pool === 'B_best_filtered_fib'), 'static_net_pct'), 1)}%; R:R pool ${n(avg(weekly.filter((r) => r.pool === 'C_best_rr'), 'net_pct'), 1)}% vs fallback ${n(avg(weekly.filter((r) => r.pool === 'C_best_rr'), 'fallback_net_pct'), 1)}%. Only NDXUSD (R:R pool) is positive in both periods.\n`;
md += `- **${robust.length} symbol-config pairs are positive in both IS and holdout with at least 50 IS and 25 holdout trades** (${both.length} of ${rowsN.toLocaleString('en-US')} rows are positive in both, including small samples). Standouts: DJIUSD V2 fixed_3R close (1:1, 1:2, 1:3; 518 trades, PF 1.05–1.08), SPXUSD V4 \`ny_open_only + divergence\` fixed_3R hard 1:1 (112 trades, PF 1.50), DAXEUR V4 \`reaction_candle\` fixed_1.5R hard 1:1 (355 trades, PF 1.08). These are isolated symbol cases found among hundreds of alternatives: hypotheses for forward testing, not a proven edge.\n`;
md += `- **Overfitting warning:** with ${totalCfg} alternatives, ${both.length} both-positive rows is not evidence of a broad edge. Many positives have 2–20 holdout trades; trade counts are shown in every table.\n\n`;

md += '## 1. Method and look-ahead control\n\n';
md += '- Entries and levels are unchanged: 12-bar fractal pivots, minimum swing 2 × ATR(14), at least 38.2% retracement, entry 1 at -0.272, entry 2 at -0.618, cancel 0.786, stop -0.87, targets 0 / -0.414. V2 and V4 are the bases (least-bad cases of the first run: V2 -58.84% on DJIUSD; V4 highest PF 0.69).\n';
md += '- **Filter timing:** entry 1 is a resting order and fills intrabar at -0.272 on the trigger candle. All close-based features (EMA, RSI, MACD, ADX, ATR, ATR percentile, FVG) are read from the **previous completed candle**, and retracement depth excludes the trigger candle. An earlier draft used the trigger candle close and showed a false positive; that look-ahead was removed before the results below.\n';
md += '- **`skip_impulse_through`** needs the trigger candle close, so it is only executable with a bar-close entry, not a resting limit. It is kept for completeness; it does not help.\n';
md += '- **Exit models:** `simple_0` (target 0 if entry 1 only, -0.414 after entry 2), `simple_414` (all units at -0.414), `fixed_1R`/`fixed_1_5R`/`fixed_2R`/`fixed_3R` (single target at entry-1 fill ± k × entry-1-to-stop distance), `dual` (50% at -0.414, 50% at -0.272, moved stop at -0.618 close).\n';
md += '- **Stop models:** `close` (exit at candle close beyond -0.87) and `hard` (limit at -0.87 intrabar; gap fills at open). With `hard`, if stop and target are both in the same candle, the stop is assumed first (conservative).\n';
md += '- **Lot ratios:** entry 2 size = 1, 2 or 3 × entry 1 size. No target on the entry-1 candle or on the entry-2 fill candle.\n';
md += '- **Weekly accounting:** additive fixed risk (1R = $100 on $10,000, so net % = sum of R). The full-simulation tables use the original compounding engine.\n\n';

md += '## 2. Filter menu\n\n| # | Filter ID | Group | Definition |\n|---:|---|---|---|\n';
FILTERS.forEach((f, i) => { md += `| ${i + 1} | \`${f.id}\` | ${f.group} | ${f.label} |\n`; });
md += '\n';

md += '## 3. Single filter results\n\nPooled across 11 symbols (avg net % per $10,000 account; R sums are the better comparison because losses near -100% hit the floor). `+IS` = symbols positive in-sample; `both` = positive in both periods.\n\n';
for (const base of ['V2', 'V4']) {
  const agg = pool(single.filter((r) => r.base === base), (r) => r.filter_id).sort((a, b) => b.sumISR - a.sumISR);
  md += `### ${base} single filters (${base === 'V2' ? 'divergence, simple target, overlap' : 'no divergence, dual target, block'})\n\n`;
  md += '| Filter | Group | IS avg % | Holdout avg % | IS sum R | Holdout sum R | +IS/11 | Both | Trades |\n|---|---|---:|---:|---:|---:|---:|---:|---:|\n';
  for (const x of agg) {
    const grp = x.k === 'none' ? 'baseline' : FILTERS.find((f) => f.id === x.k)?.group || '';
    md += `| \`${x.k}\` | ${grp} | ${n(x.avgIS, 1)} | ${n(x.avgOOS, 1)} | ${n(x.sumISR, 0)} | ${n(x.sumOOSR, 0)} | ${x.posIS} | ${x.both} | ${x.tr.toLocaleString('en-US')} |\n`;
  }
  md += '\n';
}
md += '**Per-symbol baseline vs best single filter (chosen on IS, ≥30 IS trades):**\n\n| Symbol | Base | Baseline IS % | Baseline OOS % | Best single filter | Its IS % | Its OOS % | IS/OOS trades |\n|---|---|---:|---:|---|---:|---:|---:|\n';
for (const base of ['V2', 'V4']) {
  for (const sym of syms) {
    const rows = single.filter((r) => r.base === base && r.symbol === sym);
    const b = rows.find((r) => r.filter_id === 'none');
    const c = rows.filter((r) => r.filter_id !== 'none' && !(base === 'V2' && r.filter_id === 'divergence') && r.trades_is >= 30).sort((a, b2) => b2.is_sum_r - a.is_sum_r)[0];
    if (!c) continue;
    md += `| ${sym} | ${base} | ${pct(b.is_net_pct)} | ${pct(b.holdout_net_pct)} | \`${c.filter_id}\` | ${pct(c.is_net_pct)} | ${pct(c.holdout_net_pct)} | ${c.trades_is}/${c.trades_oos} |\n`;
  }
}
md += '\n';

md += '## 4. R:R variants\n\n**Pooled by exit model (all stops and ratios):**\n\n| Base | Exit model | IS avg % | Holdout avg % | IS sum R | Holdout sum R | +IS/11 | Both | Trades IS |\n|---|---|---:|---:|---:|---:|---:|---:|---:|\n';
for (const base of ['V2', 'V4']) {
  for (const x of pool(rr.filter((r) => r.base === base), (r) => r.exit_model).sort((a, b) => b.sumISR - a.sumISR)) {
    md += `| ${base} | \`${x.k}\` | ${n(x.avgIS, 1)} | ${n(x.avgOOS, 1)} | ${n(x.sumISR, 0)} | ${n(x.sumOOSR, 0)} | ${x.posIS} | ${x.both} | ${x.trIS.toLocaleString('en-US')} |\n`;
  }
}
md += '\n**Pooled by stop model / lot ratio:**\n\n| Base | Stop | IS sum R | Holdout sum R | Both | Trades IS |\n|---|---|---:|---:|---:|---:|\n';
for (const base of ['V2', 'V4']) {
  for (const x of pool(rr.filter((r) => r.base === base), (r) => r.stop_model).sort((a, b) => b.sumISR - a.sumISR)) {
    md += `| ${base} | \`${x.k}\` | ${n(x.sumISR, 0)} | ${n(x.sumOOSR, 0)} | ${x.both} | ${x.trIS.toLocaleString('en-US')} |\n`;
  }
}
md += '\n| Base | Entry-2 ratio | IS sum R | Holdout sum R | Both | Trades IS |\n|---|---|---:|---:|---:|---:|\n';
for (const base of ['V2', 'V4']) {
  for (const x of pool(rr.filter((r) => r.base === base), (r) => '1:' + r.entry2_ratio).sort((a, b) => b.sumISR - a.sumISR)) {
    md += `| ${base} | ${x.k} | ${n(x.sumISR, 0)} | ${n(x.sumOOSR, 0)} | ${x.both} | ${x.trIS.toLocaleString('en-US')} |\n`;
  }
}
md += '\n**Reading:** simple-0 at 1:2 and simple_414 are the worst exits; fixed 1R–3R targets with 1:1 sizing are the best family; larger lot ratios (1:2, 1:3) make the negative skew worse in every exit family. Best pooled R:R case on IS: V2 `fixed_1_5R / close / 1:1` (-518R vs baseline -1,138R; holdout -296R vs -465R), V4 `fixed_3R / hard / 1:1` (-2,497R vs baseline -7,248R; holdout -517R vs -2,364R). Both still negative.\n\n';

const keyCases = {
  V2: ['V2|simple_0|close|1:2', 'V2|simple_414|close|1:2', 'V2|fixed_1_5R|close|1:1', 'V2|fixed_3R|close|1:1', 'V2|fixed_3R|close|1:3'],
  V4: ['V4|dual|close|1:2', 'V4|simple_414|close|1:2', 'V4|fixed_2R|close|1:1', 'V4|fixed_3R|close|1:1', 'V4|fixed_3R|hard|1:1'],
};
md += '**Per-symbol R:R results for key cases:**\n\n| Symbol | Base | Case | IS % | Holdout % | Trades IS/OOS | PF | Max DD % | +Months / -Months |\n|---|---|---|---:|---:|---:|---:|---:|---:|\n';
for (const base of ['V2', 'V4']) {
  for (const sym of syms) {
    for (const cid of keyCases[base]) {
      const r = rr.find((x) => x.symbol === sym && x.case_id === cid);
      if (!r) continue;
      md += `| ${sym} | ${base} | \`${cid.split('|').slice(1).join(' / ')}\` | ${pct(r.is_net_pct)} | ${pct(r.holdout_net_pct)} | ${r.trades_is}/${r.trades_oos} | ${pf(r.profit_factor)} | ${n(r.max_dd_pct, 1)} | ${r.positive_months} / ${r.negative_months} |\n`;
    }
  }
}
md += '\nThe full 924-row grid (42 cases × 2 bases × 11 symbols, all metrics) is generated in `results/rr_grid.csv`.\n\n';

md += '## 5. Filter combinations and filter × R:R tests\n\nSelection used IS only: top 6 single filters per base (by IS sum R) were combined into all pairs and triples (35 per base), tested on the original exit, with the top 3 IS R:R cases per base, and the combos crossed with the top R:R case.\n\n';
for (const base of ['V2', 'V4']) md += `- ${base}: top filters ${selection[base].filters.map((f) => '`' + f + '`').join(', ')}; top R:R cases ${selection[base].rr.map((f) => '`' + f + '`').join(', ')}.\n`;
md += '\n**Best configurations on pooled IS (≥300 IS trades, ranked by IS sum R):**\n\n| Base | Filter set | R:R case | IS avg % | Holdout avg % | IS sum R | Holdout sum R | +IS/11 | Both | Trades IS |\n|---|---|---|---:|---:|---:|---:|---:|---:|---:|\n';
for (const x of pool(combos, (r) => `${r.base}|${r.filter_ids}|${r.rr_case}`).filter((x) => x.trIS >= 300).sort((a, b) => b.sumISR - a.sumISR).slice(0, 12)) {
  const parts = x.k.split('|');
  const base = parts[0];
  const f = parts[1];
  const c = parts.slice(2).join(' / ');
  md += `| ${base} | \`${f}\` | \`${c}\` | ${n(x.avgIS, 1)} | ${n(x.avgOOS, 1)} | ${n(x.sumISR, 0)} | ${n(x.sumOOSR, 0)} | ${x.posIS} | ${x.both} | ${x.trIS.toLocaleString('en-US')} |\n`;
}
md += '\n**Pooled combos on the original exit (≥500 IS trades):** V2 `trend_ema200_m15 + trend_ema50_h1` -192.5R IS / -80.1R OOS (557 IS trades); V4 `ny_open_only + divergence` -210.0R / -61.0R (676 IS trades); V4 `divergence + macd_hist` -222.6R / -136.2R (542 IS trades). None positive in aggregate.\n\n';

md += '## 6. Net-positive in BOTH in-sample and holdout\n\n';
md += `Of ${rowsN.toLocaleString('en-US')} full backtest rows, ${all.filter((r) => r.is_net_pct > 0).length} are positive IS, ${all.filter((r) => r.holdout_net_pct > 0).length} positive in holdout, ${both.length} positive in both. With minimum sample rule (≥50 IS and ≥25 holdout trades), **${robust.length}** remain:\n\n`;
md += '| Symbol | Case | Source | IS % | Holdout % | Trades IS/OOS | Total | Win % | PF | Max DD % | +Months / -Months |\n|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|\n';
for (const r of robust) {
  const rawName = r.source === 'filter' ? `${r.base} | ${r.filter_id}` : r.source === 'R:R grid' ? r.case_id : `${r.base} | ${r.filter_ids} | ${r.rr_case}`;
  const name = rawName.replaceAll('|', ' / ');
  md += `| ${r.symbol} | \`${name}\` | ${r.source} | ${pct(r.is_net_pct)} | ${pct(r.holdout_net_pct)} | ${r.trades_is}/${r.trades_oos} | ${r.trades} | ${n(r.win_rate_pct, 1)} | ${pf(r.profit_factor)} | ${n(r.max_dd_pct, 1)} | ${r.positive_months} / ${r.negative_months} |\n`;
}
md += `\n- DJIUSD V2 \`fixed_3R / close\` (1:1, 1:2, 1:3) is the only unfiltered case with a large sample (518 trades). Win rate ~33%, so profit comes from a few large winners; max DD 53–74%.\n`;
md += '- SPXUSD V4 `ny_open_only + divergence` fixed_3R hard 1:1 has the highest PF (1.50) but only 112 trades (44 in holdout) and emerged among 1,936 combination rows and 84 R:R cases.\n';
md += '- DAXEUR V4 `reaction_candle` fixed_1.5R hard 1:1 has 355 trades but PF 1.08.\n';
md += '- LTCUSD V2 `ny_open_only` is the only positive single filter (118 trades, PF 1.21, 39 positive months), one of 572 single-filter symbol tests.\n';
md += `- **Small-sample positives (${small.length} rows)** often have 2–12 holdout trades, e.g. BRNUSD V2 \`trend_ema200_m15 + trend_ema50_h1 + rsi_turn\` fixed_1.5R close 1:1 (10/2 trades, IS +18.0%, holdout +6.9%) or XAGUSD V4 \`ny_open_only + rsi_side\` fixed_3R hard 1:1 (12/2 trades, IS +17.9%, holdout +4.4%). Not tradeable evidence. Full lists are generated in \`results/filters_single.csv\`, \`results/rr_grid.csv\` and \`results/filter_combos.csv\`.\n\n`;

md += '## 7. Weekly auto-optimization (rolling refit, no lookahead)\n\n';
md += 'Each Monday 00:00 UTC the best candidate on the trailing 26 closed weeks is chosen by total R (minimum 10 trailing trades), then trades the next week. If no candidate qualifies, the fallback is the plain baseline. Benchmarks: the single best candidate on the whole IS period (no refit), and the fallback (plain baseline).\n\n';
md += '| Pool | Candidates | What is refitted |\n|---|---:|---|\n';
md += '| A — plain fib | 6 | V1–V6 with original exits (simple for V1–V3, dual for V4–V6), close stop, 1:2 |\n';
md += '| B — best filtered fib | 8 | V2/V4 × {no filter, `trend_ema200_m15+trend_ema50_h1`, `ny_open_only+divergence`, `divergence+macd_hist`} on original exits |\n';
md += '| C — best R:R variant | 84 | V2/V4 × 7 exits × close/hard × 1:1/1:2/1:3 |\n\n';
md += '**Pool summary (average across 11 symbols, additive 1% accounting):**\n\n| Pool | Roll IS % | Roll holdout % | Roll net % | Fallback net % | Static IS-best net % | Static holdout % | Refit gain holdout (pp) | Refit gain vs fallback net (pp) | +Both | Avg switches | Avg DD % |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n';
const noPipe = (s) => String(s).replaceAll('|', ' / ');
for (const [key, name] of [['A_plain_fib', 'A plain fib'], ['B_best_filtered_fib', 'B best filtered fib'], ['C_best_rr', 'C best R:R']]) {
  const a = weekly.filter((r) => r.pool === key);
  md += `| ${name} | ${n(avg(a, 'is_pct'), 1)} | ${n(avg(a, 'holdout_pct'), 1)} | ${n(avg(a, 'net_pct'), 1)} | ${n(avg(a, 'fallback_net_pct'), 1)} | ${n(avg(a, 'static_net_pct'), 1)} | ${n(avg(a, 'static_holdout_pct'), 1)} | ${n(avg(a, 'refit_gain_holdout_pct'), 1)} | ${n(avg(a, 'net_pct') - avg(a, 'fallback_net_pct'), 1)} | ${a.filter((r) => r.is_pct > 0 && r.holdout_pct > 0).length}/11 | ${n(avg(a, 'switches'), 1)} | ${n(avg(a, 'max_dd_pct'), 1)} |\n`;
}
md += '\n**How much comes from refitting:** rolling holdout minus static-IS-best holdout is negative in every pool (A -3.7 pp, B -20.6 pp, C -30.2 pp). Pool B beats its fallback (rolling -120.9% vs -145.7%) but a single IS-picked candidate is far better (-19.6% net, -8.8% holdout average): the gain is from choosing one filtered setting, not from weekly switching. Pool C refit is worse than simply trading the baseline (-286.8% vs -145.7%) and has the most unstable choices.\n\n';
md += '**Parameter stability (share of symbol-weeks chosen):**\n\n';
for (const [key, name] of [['A_plain_fib', 'A plain fib'], ['B_best_filtered_fib', 'B best filtered fib'], ['C_best_rr', 'C best R:R']]) {
  const rows = stability.filter((r) => r.pool === key);
  const tot = sum(rows, 'weeks_chosen');
  const by = new Map();
  for (const r of rows) by.set(r.candidate_id, (by.get(r.candidate_id) || 0) + r.weeks_chosen);
  const top = [...by].sort((a, b) => b[1] - a[1]).slice(0, 6);
  md += `- **${name}:** ${by.size} distinct candidates chosen; top shares: ${top.map(([id, w]) => `\`${id}\` ${n((w / tot) * 100, 1)}%`).join(', ')}.\n`;
}
md += '\nPool A mainly toggles V2/V5; Pool B stays unfiltered V2 about a third of the time; Pool C spreads over 53 of 84 candidates. That instability is why refitting does not generalise.\n\n';

md += '### Weekly refit — per symbol and pool\n\n';
for (const [key, name] of [['A_plain_fib', 'A — plain fib'], ['B_best_filtered_fib', 'B — best filtered fib'], ['C_best_rr', 'C — best R:R variant']]) {
  md += `#### Pool ${name}\n\n| Symbol | Roll IS % | Roll OOS % | Roll net % | Trades | Win % | PF | DD % | +M / -M | +W / -W | Switches | Modal (share) | Static best (OOS %) | Fallback net % | Refit gain OOS (pp) |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|\n`;
  for (const r of weekly.filter((x) => x.pool === key)) {
    md += `| ${r.symbol} | ${n(r.is_pct, 1)} | ${n(r.holdout_pct, 1)} | ${n(r.net_pct, 1)} | ${r.trades} | ${n(r.win_rate_pct, 1)} | ${pf(r.profit_factor)} | ${n(r.max_dd_pct, 1)} | ${r.positive_months}/${r.negative_months} | ${r.positive_weeks}/${r.negative_weeks} | ${r.switches} | \`${noPipe(r.modal_candidate)}\` (${n(r.modal_share_pct, 0)}%) | \`${noPipe(r.static_best)}\` (${n(r.static_holdout_pct, 1)}%) | ${n(r.fallback_net_pct, 1)} | ${n(r.refit_gain_holdout_pct, 1)} |\n`;
  }
  md += '\n';
}
md += '**Positive in both periods under weekly refit:**\n\n| Symbol | Pool | Rolling IS % | Rolling OOS % | Net % | Trades | Win % | PF | DD % | +Months / -Months | +Weeks / -Weeks | Switches | Modal (share) |\n|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|\n';
for (const r of weekly.filter((x) => x.is_pct > 0 && x.holdout_pct > 0)) {
  md += `| ${r.symbol} | ${r.pool} | ${n(r.is_pct, 1)} | ${n(r.holdout_pct, 1)} | ${n(r.net_pct, 1)} | ${r.trades} | ${n(r.win_rate_pct, 1)} | ${pf(r.profit_factor)} | ${n(r.max_dd_pct, 1)} | ${r.positive_months}/${r.negative_months} (${r.flat_months} flat) | ${r.positive_weeks}/${r.negative_weeks} | ${r.switches} | \`${noPipe(r.modal_candidate)}\` (${n(r.modal_share_pct, 0)}%) |\n`;
}
md += '\nOnly NDXUSD (Pool C) is positive in both periods. Static IS-best gives two both-positive cases: DJIUSD Pool C `V2|fixed_3R|close|1:3` (IS +163.9%, OOS +59.8%, net +223.7%) and LTCUSD Pool B `V2|ny_open_only+divergence` (IS +5.0%, OOS +2.3%). Static uses the whole IS to pick the candidate, so it is selection-biased; it also shows the gain comes from the choice, not from rolling refits.\n\n';

md += '## 8. Overall verdict\n\n';
md += '1. **The exit model mattered but is not the whole problem.** Moving from a -0.414 target with 1:2 scaling to a fixed 1.5R–3R target with 1:1 ratio cuts the pooled loss by about half and makes DJIUSD V2 positive in both periods. The strategy is still negative across the 11-symbol set: the entry has no reliable edge after costs and the close stop produces frequent oversized losses.\n';
md += '2. **Filters alone do not fix it.** No single filter is positive in aggregate on either base. Combinations produce 155 both-positive rows out of 1,936, but almost all are single-symbol small-sample results; 13 rows pass the 50/25 trade test and only a handful of ideas stand out.\n';
md += '3. **Weekly automatic refitting does not work on average.** It churns parameters and underperforms both the fallback and a single IS-selected candidate in the holdout. The one positive rolling symbol (NDXUSD) is not enough for live use.\n';
md += '4. **Recommendation:** do not deploy as a general 11-symbol strategy. If one idea deserves forward testing, test DJIUSD V2 fixed 3R with 1:1 sizing and SPXUSD V4 `ny_open_only + divergence` fixed 3R hard stop on a demo account for 3–6 months. Treat the current positives as hypotheses that survived many tests.\n\n';

md += '## 9. Files and reproduce\n\n```bash\nnode scripts/run_filters.mjs        # 594 rows -> results/filters_single.csv\nnode scripts/run_rr.mjs             # 924 rows -> results/rr_grid.csv\nnode scripts/run_combos.mjs         # 1,936 rows -> results/filter_combos.csv + combos_selection.json\nnode scripts/run_weekly.mjs         # 33 rows -> results/weekly_refit.csv, weekly_choices.csv, weekly_stability.csv\nnode scripts/make_report_filters.mjs  # -> results/REPORT_FILTERS.md\n```\n\n';
md += '| File | Contents |\n|---|---|\n';
md += '| `results/REPORT_FILTERS.md` | This report |\n';
md += '| `results/filters_single.csv` | All 594 single-filter rows (generated by script) |\n';
md += '| `results/rr_grid.csv` | All 924 R:R grid rows (generated by script) |\n';
md += '| `results/filter_combos.csv` | All 1,936 combination rows (generated by script) |\n';
md += '| `results/weekly_refit.csv`, `weekly_choices.csv`, `weekly_stability.csv` | Weekly refit summaries and per-week choices (generated by script) |\n';
md += '| `results/combos_selection.json` | IS-selected filter sets and R:R cases for the combination tests (committed) |\n';
md += '| `src/indicators.mjs`, `src/filters.mjs`, `src/sim2.mjs`, `src/weekly.mjs`, `src/pipeline.mjs`, `src/csv.mjs` | Indicators, features, filter menu, R:R simulator, rolling refit |\n';
md += '| `scripts/run_filters.mjs`, `run_rr.mjs`, `run_combos.mjs`, `run_weekly.mjs`, `make_report_filters.mjs` | Pipeline |\n';
md += '| `results/REPORT.md`, `results/summary.csv` | First-stage baseline report and 66-row summary |\n\n';
md += `**Alternatives tested:** ${singleCfg} single-filter configs (26 filters × 2 bases), ${rrCfg} R:R configs (7 exits × 2 stops × 3 ratios × 2 bases), ${comboCfg} filter-combination configs; total ${totalCfg} distinct full-backtest configurations on 11 symbols (${rowsN.toLocaleString('en-US')} full-simulation rows). Weekly pools added ${weeklyCand.toLocaleString('en-US')} candidate simulations (98 × 11 symbols) and 33 rolling refit runs.\n\n`;

md += '## Appendix A. Per-symbol single-filter matrix (IS sum R)\n\nRows are symbols, columns filters (short names); values are IS total R. Baseline = no filter. Full rows with holdout, trades, PF, DD and months are generated in `results/filters_single.csv`.\n\n';
const sf = (id) => id.replace('trend_ema', 'ema').replace('_m15', '_15').replace('_h1', '_H1').replace('bars_since_swing_', 'bars_').replace('avoid_session_edges', 'avoid_edges').replace('skip_impulse_through', 'no_impulse').replace('retrace_ge', 'retr_ge').replace('atr_band_25_90', 'atr_band');
const fIds = ['none', ...FILTERS.map((f) => f.id)];
for (const base of ['V2', 'V4']) {
  md += `### ${base}\n\n| Symbol | ${fIds.map(sf).join(' | ')} |\n|---|${fIds.map(() => '---:').join('|')}|\n`;
  for (const sym of syms) {
    const cells = fIds.map((id) => {
      const r = single.find((x) => x.symbol === sym && x.base === base && x.filter_id === id);
      return r ? n(r.is_sum_r, 0) : '';
    });
    md += `| ${sym} | ${cells.join(' | ')} |\n`;
  }
  md += '\n';
}
md += '## Appendix B. Full per-symbol R:R grid\n\nThe complete 42-case × 11-symbol grid for each base (IS %, holdout %, trades, win rate, PF, max DD, positive/losing months, costs) is generated in `results/rr_grid.csv` (924 rows). Section 4 gives the per-symbol table for the key cases; the other cases use the same label format (`exit model | stop model | 1:n`).\n';

writeFileSync('results/REPORT_FILTERS.md', md);
console.log('Wrote results/REPORT_FILTERS.md', md.length, 'chars');
