import { mkdirSync, writeFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { SYMBOLS, VARIANTS, SPLIT, START, END } from '../src/config.mjs';
import { loadBars, generateSignals, simulate } from '../src/engine.mjs';

const args = process.argv.slice(2);
const onlySymbols = args.includes('--symbols')
  ? new Set(args[args.indexOf('--symbols') + 1].split(','))
  : null;

mkdirSync('results', { recursive: true });
const splitMs = Date.parse(SPLIT);
const rows = [];
const monthlyRows = [];
const signalStats = [];

for (const spec of SYMBOLS) {
  if (onlySymbols && !onlySymbols.has(spec.symbol)) continue;
  const file = join('data', 'raw', `${spec.file}-m5-bid-2021-01-01-2025-12-31.csv`);
  if (!existsSync(file)) throw new Error(`Missing data file: ${file}`);
  const t0 = Date.now();
  const bars = loadBars(file, { crypto: !!spec.crypto });
  const signals = generateSignals(bars);
  const divSignals = signals.filter((s) => s.div).length;
  signalStats.push({ symbol: spec.symbol, bars: bars.n, signals: signals.length, divSignals });
  process.stderr.write(
    `${spec.symbol}: ${bars.n} bars, ${signals.length} entry-1 signals (${divSignals} with divergence) [${((Date.now() - t0) / 1000).toFixed(1)}s]\n`,
  );

  for (const variant of VARIANTS) {
    const res = simulate(bars, signals, variant, spec, splitMs);
    rows.push(res);
    for (const m of res.monthly) {
      monthlyRows.push({
        symbol: spec.symbol,
        variant: variant.id,
        month: m.month,
        returnPct: m.return * 100,
        equity: m.equity,
      });
    }
    process.stderr.write(
      `  ${variant.id}: net=${res.netPct.toFixed(2)}% trades=${res.trades} PF=${res.profitFactor == null ? 'inf' : res.profitFactor.toFixed(2)} DD=${res.maxDDPct.toFixed(1)}% months=${res.posMonths}/${res.negMonths}\n`,
    );
  }
}

const fmt = (v, d = 2) => (v == null ? '' : Number(v).toFixed(d));

// summary.csv
const header = [
  'symbol', 'variant', 'net_pct', 'final_equity', 'trades', 'trades_with_entry2', 'win_rate_pct',
  'profit_factor', 'max_dd_pct', 'positive_months', 'negative_months', 'flat_months', 'months_total',
  'long_trades', 'long_net_usd', 'long_win_rate_pct', 'short_trades', 'short_net_usd', 'short_win_rate_pct',
  'in_sample_net_pct', 'holdout_net_pct', 'spread_cost_usd', 'commission_usd', 'swap_usd',
];
const csvLines = [header.join(',')];
for (const r of rows) {
  csvLines.push([
    r.symbol, r.variant, fmt(r.netPct), fmt(r.finalEquity), r.trades, r.tradesWithEntry2, fmt(r.winRate, 1),
    r.profitFactor == null ? 'inf' : fmt(r.profitFactor), fmt(r.maxDDPct), r.posMonths, r.negMonths, r.flatMonths,
    r.months, r.longTrades, fmt(r.longNet), fmt(r.longWinRate, 1), r.shortTrades, fmt(r.shortNet),
    fmt(r.shortWinRate, 1), fmt(r.isPct), fmt(r.oosPct), fmt(r.totalSpread), fmt(r.totalComm), fmt(r.totalSwap),
  ].join(','));
}
writeFileSync(join('results', 'summary.csv'), csvLines.join('\n') + '\n');

// monthly_returns.csv
const mHeader = ['symbol', 'variant', 'month', 'return_pct', 'equity'];
const mCsv = [mHeader.join(',')];
for (const m of monthlyRows) mCsv.push([m.symbol, m.variant, m.month, fmt(m.returnPct, 4), fmt(m.equity)].join(','));
writeFileSync(join('results', 'monthly_returns.csv'), mCsv.join('\n') + '\n');

// detailed json (without full monthly array duplication, keep it for reports)
const compact = rows.map((r) => ({ ...r, monthly: undefined, tradesList: undefined }));
writeFileSync(join('results', 'summary.json'), JSON.stringify({ start: START, end: END, split: SPLIT, rows: compact, signalStats }, null, 2) + '\n');

process.stderr.write(`\nWrote ${rows.length} symbol-variant rows to results/summary.csv\n`);
