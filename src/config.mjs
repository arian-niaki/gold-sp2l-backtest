// Shared configuration for the Fibo Retracement (Fibonacci pullback) backtest.
// All prices are mid prices. Spread is charged half on entry and half on exit.

export const START = '2021-01-01T00:00:00Z';
export const END = '2025-12-31T23:59:59Z';
export const SPLIT = '2024-07-01T00:00:00Z'; // in-sample before this, holdout from here

export const INITIAL_EQUITY = 10_000;
export const RISK_PER_TRADE = 0.01; // 1% of equity risked from entry 1 to hard stop
export const SWAP_PER_DAY = 0.00015; // 0.015% of notional per calendar day (about 5.5%/yr)
export const ENTRY2_MULTIPLIER = 2; // entry 2 size = 2 x entry 1 size

export const PARAMS = {
  pivotLookback: 12, // 12 x 5m bars = 1 hour on each side of a pivot
  minSwingAtr: 2.0, // swing range must be at least 2 x ATR(14) at the pivot
  rsiLength: 14,
  atrLength: 14,
  retraceMin: 0.382,
  cancelLevel: 0.786,
  entry1Level: -0.272,
  entry2Level: -0.618,
  target1Level: 0,
  target2Level: -0.414,
  stopLevel: -0.87,
  dualTarget2Level: -0.272, // second half target in the dual-target variant
};

// The 11 symbols in the SYMBOLS_REPORT set, mapped to Dukascopy instruments.
// lotSize = units in one commission lot; commissionRoundTrip is USD per lot round turn
// for FX and metals only. Indices, oil and crypto have zero commission.
// leverage is only used where the brief gives one (crypto 1:10).
export const SYMBOLS = [
  {
    symbol: 'NDXUSD', file: 'usatechidxusd', spread: 1.5, commissionRoundTrip: 0, lotSize: null,
  },
  {
    symbol: 'DJIUSD', file: 'usa30idxusd', spread: 4.0, commissionRoundTrip: 0, lotSize: null,
  },
  {
    symbol: 'ETHUSD', file: 'ethusd', spread: 1.5, commissionRoundTrip: 0, lotSize: null, leverage: 10, crypto: true,
  },
  {
    symbol: 'BRNUSD', file: 'brentcmdusd', spread: 0.04, commissionRoundTrip: 0, lotSize: null,
  },
  {
    symbol: 'XAUUSD', file: 'xauusd', spread: 0.30, commissionRoundTrip: 4.20, lotSize: 100,
  },
  {
    symbol: 'SPXUSD', file: 'usa500idxusd', spread: 0.6, commissionRoundTrip: 0, lotSize: null,
  },
  {
    symbol: 'DAXEUR', file: 'deuidxeur', spread: 1.5, commissionRoundTrip: 0, lotSize: null,
  },
  {
    symbol: 'XAGUSD', file: 'xagusd', spread: 0.03, commissionRoundTrip: 4.20, lotSize: 5000,
  },
  {
    symbol: 'DSHUSD', file: 'dshusd', spread: 0.03, commissionRoundTrip: 0, lotSize: null, leverage: 10, crypto: true,
  },
  {
    symbol: 'LTCUSD', file: 'ltcusd', spread: 0.06, commissionRoundTrip: 0, lotSize: null, leverage: 10, crypto: true,
  },
  {
    symbol: 'EURUSD', file: 'eurusd', spread: 0.00012, commissionRoundTrip: 4.20, lotSize: 100000,
  },
];

// Variant table is taken directly from the six cases in the brief.
export const VARIANTS = [
  { id: 'V1', name: 'no-div / simple target / block until close', divergence: false, dualTarget: false, block: true },
  { id: 'V2', name: 'divergence / simple target / allow overlap', divergence: true, dualTarget: false, block: false },
  { id: 'V3', name: 'no-div / simple target / allow overlap', divergence: false, dualTarget: false, block: false },
  { id: 'V4', name: 'no-div / dual target / block until close', divergence: false, dualTarget: true, block: true },
  { id: 'V5', name: 'divergence / dual target / allow overlap', divergence: true, dualTarget: true, block: false },
  { id: 'V6', name: 'no-div / dual target / allow overlap', divergence: false, dualTarget: true, block: false },
];
