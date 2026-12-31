# ORB "THE MAX WAY" — 11 symbols, 5 years (reel DhflFfyIFa3, @thebigdaddymax)

Buffy's precise test of the Instagram reel **DhflFfyIFa3** (Trader Chef BDM, "THE MAX WAY — WHY ORB DOESN'T WORK FOR YOU", 48 s, no caption rules, frames read one by one). The reel builds a 2-index Opening Range Breakout (ORB) confluence stack on SPX and NQ: "ORB break is 1 of 5 boxes; other 4 = missing confluence". This report formalizes each box, runs a 0..5 confluence ablation on SPXUSD+NDXUSD, tests the stack on the 11 project symbols with extra depth on gold, and answers: **does stacking confluences turn ORB into a robust edge after costs?**

- Data: Dukascopy 1-minute bid OHLC, 2021-01-01..2025-12-30, 11 symbols (same series as every study in this repo).
- Clock: America/New_York (DST aware). ORB window from 09:30 ET. Flat 15:55 ET. No overnight.
- Costs: repo convention — spread per round trip, 4.20 USD/lot round-trip commission on FX/metals, zero commission on indices/oil/crypto, swap on (intraday sessions do not pay swap). Every number is **after costs**.
- Split: IS 2021-01-01..2024-06-30 (selection only), OOS 2024-07-01..2025-12-30 (read once). Walk-forward 4 folds, Monte Carlo bootstrap 1000 paths (P12 = P(max DD >= 12%)), prop checks at 0.05% and 1% risk.
- Gates: ROBUST / PROMISING / WEAK / FAIL_PROP_OOS / FAIL_PROP — same rules as the earlier reports (IS: >=30 trades, net > 0, 5% daily / 12% total DD prop pass; ROBUST also needs OOS >= 30 trades, OOS PF>0, prop pass, >=3/4 WF, >=60% positive neighbours, MC P12 <= 0.50).
- All variants are fixed before the holdout; every grid row is reported in `results/orb_max_way/grid_*.csv.gz`.

## 0. Answer in one page

**The reel's claim:** ORB fails alone; it works only when SPX and NQ both break, NQ is over its midline, SPX is in an uptrend and three bars hold above the ORB on both — "5, 6 levels / 5, 6 digits". The key testable claim is that stacking confluences improves ORB.

**Pair ablation at the reel-default parameters** (5-min ORB, 1-min bars, stop at the ORB low, target 2R, no re-entry, trend = above session VWAP; touch = stop order at ORB high, close = bar close beyond ORB high; 1% risk compounding for net %):

| Leg / entry | Level | IS tr | IS net 1% | OOS tr | OOS net 1% | OOS PF | OOS WR % | OOS DD 1% | OOS net 0.05% | Gate |
|---|---|---|---|---|---|---|---|---|---|---|
| SPX touch | 0 — pure | 1574 | -73.31 | 671.00 | -25.28 | 0.95 | 36.8 | 42.46 | -1.14 | FP |
| SPX touch | 1 — add_c2 | 1437 | -2.47 | 620.00 | 46.08 | 1.08 | 41.0 | 27.29 | 2.21 | FP |
| SPX touch | 3 — stack3 | 1434 | 14.82 | 617.00 | 41.92 | 1.08 | 40.5 | 25.07 | 2.06 | FP |
| SPX touch | 4 — stack4 | 1432 | 14.70 | 616.00 | 58.21 | 1.10 | 41.1 | 22.82 | 2.62 | FP |
| SPX touch | 5 — stack5 | 1251 | 3.89 | 550.00 | -3.71 | 0.99 | 39.5 | 24.28 | 0.02 | FP |
| SPX close | 0 — pure | 1509 | -63.41 | 643.00 | -4.28 | 0.99 | 37.5 | 39.07 | 0.08 | FP |
| SPX close | 1 — add_c2 | 1364 | -20.43 | 590.00 | -20.80 | 0.94 | 37.3 | 30.91 | -0.92 | FP |
| SPX close | 3 — stack3 | 1362 | -18.91 | 589.00 | -19.94 | 0.95 | 37.4 | 30.91 | -0.86 | FP |
| SPX close | 4 — stack4 | 1360 | -18.24 | 589.00 | -22.33 | 0.94 | 37.2 | 32.80 | -1.02 | FP |
| SPX close | 5 — stack5 | 1224 | -9.30 | 541.00 | -0.83 | 1.00 | 39.7 | 17.57 | 0.16 | FP |
| NDX touch | 0 — pure | 1523 | -42.65 | 646.00 | 25.38 | 1.05 | 38.1 | 24.51 | 1.43 | FP |
| NDX touch | 1 — add_c2 | 1437 | 121.88 | 620.00 | 90.88 | 1.15 | 41.1 | 22.84 | 3.57 | FP |
| NDX touch | 3 — stack3 | 1434 | 58.43 | 618.00 | 75.48 | 1.12 | 40.8 | 22.82 | 3.14 | FP |
| NDX touch | 4 — stack4 | 1431 | 72.04 | 616.00 | 74.51 | 1.12 | 40.7 | 22.82 | 3.11 | FP |
| NDX touch | 5 — stack5 | 1251 | 100.29 | 550.00 | 13.80 | 1.05 | 42.5 | 21.28 | 0.84 | FP |
| NDX close | 0 — pure | 1467 | -7.66 | 619.00 | 28.90 | 1.06 | 39.1 | 25.39 | 1.55 | FP |
| NDX close | 1 — add_c2 | 1364 | 60.89 | 590.00 | 13.10 | 1.03 | 39.7 | 26.86 | 0.85 | FP |
| NDX close | 3 — stack3 | 1360 | 71.90 | 589.00 | 10.55 | 1.03 | 39.6 | 26.44 | 0.74 | FP |
| NDX close | 4 — stack4 | 1358 | 75.27 | 588.00 | 11.92 | 1.03 | 39.6 | 26.44 | 0.80 | FP |
| NDX close | 5 — stack5 | 1224 | 88.55 | 541.00 | 25.19 | 1.08 | 43.1 | 16.60 | 1.32 | FP |

**IS-selected rows (chosen on IS only, read on OOS):** single-symbol grid — pooled OOS 384.4R over 2788 trades (mean 0.138R, PF 1.29); pair grid — pooled OOS 289.0R over 1285 trades (mean 0.225R, PF 1.54); pooled IS: single 1311.3R, pair 518.4R. Gates of the IS-selected rows: 3 ROBUST, 4 PROMISING across 11 single symbols + 2 pair legs.

**Grid size and gates — single-symbol grid (all rows after costs):**

| Symbol | Rows | IS-valid | OOS > 0 | IS>0 & OOS>0 & >=30 tr | ROBUST | PROMISING | WEAK | FAIL_PROP_OOS | FAIL_PROP |
|---|---|---|---|---|---|---|---|---|---|
| XAUUSD | 18432 | 1604 | 5525 | 1204 | 417 | 741 | 4 | 442 | 16828 |
| NDXUSD | 9216 | 236 | 6041 | 236 | 0 | 47 | 0 | 189 | 8980 |
| DJIUSD | 18432 | 2104 | 8124 | 1984 | 1369 | 595 | 0 | 140 | 16328 |
| SPXUSD | 9216 | 0 | 4364 | 0 | 0 | 0 | 0 | 0 | 9216 |
| DAXEUR | 18432 | 2038 | 13508 | 2022 | 1381 | 619 | 0 | 38 | 16394 |
| EURUSD | 18432 | 324 | 34 | 0 | 0 | 0 | 0 | 324 | 18108 |
| XAGUSD | 18432 | 112 | 1108 | 32 | 0 | 32 | 0 | 80 | 18320 |
| BRNUSD | 18432 | 1722 | 328 | 154 | 0 | 140 | 0 | 1582 | 16710 |
| ETHUSD | 18432 | 1622 | 5638 | 1440 | 576 | 760 | 8 | 278 | 16810 |
| LTCUSD | 18432 | 2596 | 2024 | 1484 | 574 | 758 | 4 | 1260 | 15836 |
| DSHUSD | 18432 | 0 | 1156 | 0 | 0 | 0 | 0 | 0 | 18432 |

**Grid size and gates — SPX+NQ pair ablation grid:**

| Leg | Rows | IS-valid | OOS > 0 | IS>0 & OOS>0 & >=30 tr | ROBUST | PROMISING | WEAK | FAIL_PROP_OOS | FAIL_PROP |
|---|---|---|---|---|---|---|---|---|---|
| SPX | 8064 | 27 | 4289 | 21 | 0 | 17 | 0 | 10 | 8037 |
| NDX | 8064 | 299 | 5229 | 290 | 0 | 139 | 0 | 160 | 7765 |

## 1. What the reel shows (frame by frame)

The reel is a 48-second slideshow with no caption rules. Frames, in order:

| # | Frame text / chart | What it means |
|---|---|---|
| 1 | Two ORB charts side by side (SPX, NQ), each with **ORB high**, **Mid** (dashed midline = 50% of the opening range), **ORB low** | The opening range is drawn for both indices; Mid is the half-way line of that range. No numbers, no time frame, no exit rules. |
| 2 | "LIKE SWIMMING... WITH A WEIGHT ON YOUR LEG": SPX breaks up while NQ is red and below mid | One index breaks, the other does not = **no trade**. Divergence between SPX and NQ is the reason ORB fails for most people. |
| 3 | "THAT'S WHEN ORB WORKS": SPX and NQ both break their ORB high, both tagged ORB BREAK | The basic valid setup: both indices break the ORB high together. Mirror for lows. |
| 4 | "NO STRATEGY WORKS BY ITSELF": ORB break is 1 of 5 boxes; other 4 = MISSING CONFLUENCE | ORB break alone is not enough; four more conditions are missing. |
| 5 | Checklist: **SPX ORB BREAK / NQ ORB BREAK / NQ OVER THE MIDLINE / SPX IN AN UPTREND / THREE BARS ON BOTH** | The five confluence boxes. |
| 6 | "NQ RECLAIMS THE MIDLINE" = 3 confluences; "5 LEVELS OF CONFLUENCE" = all 5; "5, 6 LEVELS / 5, 6 DIGITS" = stack more for more quality | Grading setups by how many boxes are ticked; the more boxes, the higher the quality. |

Not in the reel (so formalized here): ORB window length, bar size, entry trigger (stop order vs bar close), definition of "SPX in an uptrend", definition of "three bars on both", stop, target, time exit, how many trades per day, and whether the trade is taken on SPX or NQ.

## 2. Formalization choices (every numeric choice is Buffy's version)

| Item | Choice | Variants tested |
|---|---|---|
| Clock / session | America/New_York, DST aware; 09:30 ET open; flat 15:55 ET; no overnight | — |
| ORB window | first **5** min after 09:30 ET (main) | 5 / 15 / 30 min |
| ORB high / low / Mid | max high / min low of the 1m bars in the window; Mid = (high+low)/2 | — |
| Valid day | 09:30 ET bar exists and >= W-1 bars of the window exist; days missing the 09:30 bar are skipped | — |
| Signal bars | 1m (main) and 5m blocks aligned to 09:30 ET; block must be complete | tf 1 / 5 |
| Break / entry A | **touch**: stop order at the ORB level, spread adjusted (long triggers when bid high >= ORB high - spread, fill = max(ORB high - spread, bar open); short mirror) | touch / close |
| Break / entry B | **close**: signal bar closes strictly beyond the ORB level; entry at the next 1m bar open | touch / close |
| c1 SPX ORB break | traded-leg break above its ORB high (short: below ORB low) | — |
| c2 NQ ORB break | NDXUSD breaks its ORB high **in the same tf bar** and same break mode | — |
| c3 NQ over midline | NDX close of the last completed tf bar **before** the signal bar > NDX Mid (short: <) | — |
| c4 SPX uptrend | at the start of the signal bar: last completed 1m close > session VWAP (equal-weight typical price since 09:30) (main) | VWAP / 5m EMA20 (close > EMA20) / 5m EMA9 > EMA21 / off |
| c5 three bars on both | tf bars k-3, k-2, k-1 all closed above the ORB high on SPXUSD **and** on NDXUSD (short: below ORB low) | on / off |
| Conditions timing | c3, c4, c5 use only bars strictly before the signal bar; c1, c2 use the signal bar itself; no lookahead | — |
| Stop | ORB opposite side (main): long stop = ORB low, short stop = ORB high | ORB opposite / Mid / 0.5R (half the ORB range) / 1m ATR14 at entry |
| Target | 2R (main) | 1R / 1.5R / 2R / 3R / measured move (ORB range projected from entry) / trail after 1R (stop to entry at +1R, then stop = max(entry, best high - 1R), ratchet on bar highs) |
| Re-entry | none after a stop (main) | one re-entry per direction per day at the next candidate bar |
| Trade cap | max one trade per direction per day; long and short tracked separately | — |
| Execution | 1m bars from the entry bar; stop wins intra-bar ties; gap fills at bar open; entry bar checked conservatively; time exit at the 15:54 ET close | — |
| Cost / R | repo costs; R = (gross - spread - comm) / initial risk; R clipped +/-8; leverage cap 100x (10x crypto) | — |
| Single-symbol adaptation | own ORB break (c1) + own Mid (close of bar k-1 beyond own Mid) + own trend + own three bars + optional **regime** = SPX and NDX jointly break their ORB in the same tf bar k and direction | regime on / off |
| Gold as third leg | XAUUSD with its own conditions **and** regime = on (SPX and NDX both break ORB, same bar and direction, gold breaks its own ORB) | — |
| Pair ablation modes | pure (0), each condition alone added to c1 (level 1), c1+c2 (level 2), stack3, stack4, stack5 | 8 distinct mode sets + trend variants |
| Pair grid | leg (SPX or NDX traded) 2 x W 3 x tf 2 x brk 2 x 14 mode/trend combos x stop 4 x target 6 x re-entry 2 = 8,064 rows per leg | — |
| Single grid | W 3 x tf 2 x brk 2 x mid 2 x trend 4 x three 2 x regime 2 x stop 4 x target 6 x re-entry 2 = 18,432 rows per non-index symbol (9,216 for SPXUSD/NDXUSD) | — |

## 3. The 0..5 confluence ablation on SPXUSD + NDXUSD

This is the reel's key claim: adding boxes should improve ORB. Level 0 = pure ORB (c1 only: the traded leg breaks its ORB). Level 1 = c1 plus exactly one of c2/c3/c4/c5. Level 2 = c1+c2 (SPX and NQ both break). Levels 3, 4, 5 add Mid, trend and three bars in the reel's order.

### 3.1 Reel-default parameters (5-min ORB, 1m bars, stop ORB low, target 2R, no re-entry, trend = VWAP)

| Leg / entry | Level | Mode | Conds | Trend | IS tr | IS WR % | IS PF | IS net 1% | OOS tr | OOS WR % | OOS PF | OOS net 1% | OOS net 0.05% | OOS DD 1% | WF | MC P12 | nb+ % | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SPX touch | 0 | pure | (c1 only) | na | 1574 | 35.1 | 0.91 | -73.31 | 671 | 36.8 | 0.95 | -25.28 | -1.14 | 42.46 | 0 |  | 41 | FP |
| SPX touch | 1 | add_c2 | c2 | na | 1437 | 39.0 | 1.00 | -2.47 | 620 | 41.0 | 1.08 | 46.08 | 2.21 | 27.29 | 2 |  | 82 | FP |
| SPX touch | 1 | add_c3 | c3 | na | 1505 | 36.4 | 0.96 | -48.16 | 645 | 39.2 | 1.03 | 13.99 | 0.96 | 33.95 | 1 |  | 53 | FP |
| SPX touch | 1 | add_c4 | c4 | vwap | 1571 | 35.6 | 0.93 | -63.74 | 668 | 38.2 | 1.00 | 0.30 | 0.33 | 36.35 | 0 |  | 41 | FP |
| SPX touch | 1 | add_c5 | c5 | na | 1424 | 37.3 | 0.96 | -36.38 | 604 | 38.7 | 1.02 | 6.83 | 0.59 | 25.59 | 1 |  | 53 | FP |
| SPX touch | 3 | stack3 | c2,c3 | na | 1434 | 38.9 | 1.01 | 14.82 | 617 | 40.5 | 1.08 | 41.92 | 2.06 | 25.07 | 2 |  | 82 | FP |
| SPX touch | 4 | stack4 | c2,c3,c4 | vwap | 1432 | 38.9 | 1.01 | 14.70 | 616 | 41.1 | 1.10 | 58.21 | 2.62 | 22.82 | 2 |  | 82 | FP |
| SPX touch | 5 | stack5 | c2,c3,c4,c5 | vwap | 1251 | 40.0 | 1.00 | 3.89 | 550 | 39.5 | 0.99 | -3.71 | 0.02 | 24.28 | 2 |  | 35 | FP |
| SPX close | 0 | pure | (c1 only) | na | 1509 | 35.6 | 0.92 | -63.41 | 643 | 37.5 | 0.99 | -4.28 | 0.08 | 39.07 | 1 |  | 41 | FP |
| SPX close | 1 | add_c2 | c2 | na | 1364 | 38.3 | 0.98 | -20.43 | 590 | 37.3 | 0.94 | -20.80 | -0.92 | 30.91 | 2 |  | 41 | FP |
| SPX close | 1 | add_c3 | c3 | na | 1445 | 36.8 | 0.96 | -41.15 | 615 | 38.2 | 1.01 | 7.30 | 0.63 | 33.08 | 1 |  | 53 | FP |
| SPX close | 1 | add_c4 | c4 | vwap | 1508 | 35.5 | 0.92 | -63.78 | 641 | 37.1 | 0.98 | -10.19 | -0.24 | 43.63 | 1 |  | 47 | FP |
| SPX close | 1 | add_c5 | c5 | na | 1400 | 38.1 | 0.97 | -33.17 | 593 | 39.6 | 1.04 | 16.70 | 1.03 | 26.64 | 1 |  | 47 | FP |
| SPX close | 3 | stack3 | c2,c3 | na | 1362 | 38.4 | 0.98 | -18.91 | 589 | 37.4 | 0.95 | -19.94 | -0.86 | 30.91 | 2 |  | 41 | FP |
| SPX close | 4 | stack4 | c2,c3,c4 | vwap | 1360 | 38.5 | 0.98 | -18.24 | 589 | 37.2 | 0.94 | -22.33 | -1.02 | 32.80 | 2 |  | 29 | FP |
| SPX close | 5 | stack5 | c2,c3,c4,c5 | vwap | 1224 | 40.4 | 0.99 | -9.30 | 541 | 39.7 | 1.00 | -0.83 | 0.16 | 17.57 | 2 |  | 35 | FP |
| NDX touch | 0 | pure | (c1 only) | na | 1523 | 35.5 | 0.95 | -42.65 | 646 | 38.1 | 1.05 | 25.38 | 1.43 | 24.51 | 2 |  | 71 | FP |
| NDX touch | 1 | add_c2 | c2 | na | 1437 | 39.8 | 1.08 | 121.88 | 620 | 41.1 | 1.15 | 90.88 | 3.57 | 22.84 | 3 |  | 94 | FP |
| NDX touch | 1 | add_c3 | c3 | na | 1482 | 36.8 | 0.99 | -14.66 | 639 | 39.3 | 1.07 | 40.20 | 1.99 | 20.69 | 2 |  | 82 | FP |
| NDX touch | 1 | add_c4 | c4 | vwap | 1520 | 35.9 | 0.96 | -36.74 | 644 | 38.5 | 1.07 | 38.18 | 1.93 | 24.35 | 2 |  | 82 | FP |
| NDX touch | 1 | add_c5 | c5 | na | 1372 | 40.6 | 1.04 | 45.38 | 579 | 43.0 | 1.15 | 62.12 | 2.68 | 22.77 | 2 |  | 88 | FP |
| NDX touch | 3 | stack3 | c2,c3 | na | 1434 | 38.9 | 1.05 | 58.43 | 618 | 40.8 | 1.12 | 75.48 | 3.14 | 22.82 | 2 |  | 94 | FP |
| NDX touch | 4 | stack4 | c2,c3,c4 | vwap | 1431 | 39.1 | 1.05 | 72.04 | 616 | 40.7 | 1.12 | 74.51 | 3.11 | 22.82 | 2 |  | 94 | FP |
| NDX touch | 5 | stack5 | c2,c3,c4,c5 | vwap | 1251 | 43.6 | 1.09 | 100.29 | 550 | 42.5 | 1.05 | 13.80 | 0.84 | 21.28 | 3 |  | 71 | FP |
| NDX close | 0 | pure | (c1 only) | na | 1467 | 37.7 | 0.99 | -7.66 | 619 | 39.1 | 1.06 | 28.90 | 1.55 | 25.39 | 1 |  | 71 | FP |
| NDX close | 1 | add_c2 | c2 | na | 1364 | 40.7 | 1.05 | 60.89 | 590 | 39.7 | 1.03 | 13.10 | 0.85 | 26.86 | 2 |  | 65 | FP |
| NDX close | 1 | add_c3 | c3 | na | 1422 | 38.7 | 1.02 | 17.86 | 609 | 40.1 | 1.08 | 37.98 | 1.88 | 24.81 | 1 |  | 76 | FP |
| NDX close | 1 | add_c4 | c4 | vwap | 1463 | 37.7 | 0.99 | -9.58 | 617 | 39.1 | 1.06 | 27.61 | 1.49 | 25.38 | 1 |  | 71 | FP |
| NDX close | 1 | add_c5 | c5 | na | 1341 | 41.1 | 1.05 | 63.19 | 573 | 41.9 | 1.11 | 42.24 | 2.00 | 20.80 | 2 |  | 76 | FP |
| NDX close | 3 | stack3 | c2,c3 | na | 1360 | 41.0 | 1.06 | 71.90 | 589 | 39.6 | 1.03 | 10.55 | 0.74 | 26.44 | 2 |  | 65 | FP |
| NDX close | 4 | stack4 | c2,c3,c4 | vwap | 1358 | 41.0 | 1.06 | 75.27 | 588 | 39.6 | 1.03 | 11.92 | 0.80 | 26.44 | 2 |  | 71 | FP |
| NDX close | 5 | stack5 | c2,c3,c4,c5 | vwap | 1224 | 43.9 | 1.08 | 88.55 | 541 | 43.1 | 1.08 | 25.19 | 1.32 | 16.60 | 2 |  | 71 | FP |

Notes: OOS net 1% is the compounding curve at 1% risk per trade; OOS net 0.05% is the prop-style curve (0.05% risk). `add_c2`, `add_c3`, `add_c4`, `add_c5` = c1 plus exactly one extra box (level 1); `add_c2` is also the two-index break (c1+c2, the 2-box stack); `stack3` = c1+c2+c3, `stack4` = c1+c2+c3+c4, `stack5` = all five boxes (5/5).

### 3.2 Aggregated over all variants (median OOS net 1% across stop x target x re-entry x W x tf)

| Leg / entry | W / tf | Level | Mode | Conds | Rows | Median OOS net | % combos IS>0 | % combos OOS>0 | IS>0 & OOS>0 & >=30tr | ROBUST | PROMISING |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SPX touch | 5/1 | 0 | pure | (c1 only) | 48 | -74.81 | 6.2 | 18.8 | 0 | 0 | 0 |
| SPX touch | 5/1 | 1 | add_c2 | c2 | 48 | 59.50 | 31.2 | 77.1 | 0 | 0 | 0 |
| SPX touch | 5/1 | 1 | add_c3 | c3 | 48 | -47.49 | 6.2 | 29.2 | 0 | 0 | 0 |
| SPX touch | 5/1 | 1 | add_c4 | c4 | 144 | -24.11 | 4.2 | 36.1 | 0 | 0 | 0 |
| SPX touch | 5/1 | 1 | add_c5 | c5 | 48 | -36.83 | 0.0 | 10.4 | 0 | 0 | 0 |
| SPX touch | 5/1 | 3 | stack3 | c2,c3 | 48 | 57.45 | 33.3 | 75.0 | 0 | 0 | 0 |
| SPX touch | 5/1 | 4 | stack4 | c2,c3,c4 | 144 | 83.70 | 33.3 | 86.1 | 0 | 0 | 0 |
| SPX touch | 5/1 | 5 | stack5 | c2,c3,c4,c5 | 144 | -19.88 | 9.0 | 12.5 | 0 | 0 | 0 |
| SPX touch | 15/1 | 0 | pure | (c1 only) | 48 | -20.99 | 8.3 | 41.7 | 0 | 0 | 0 |
| SPX touch | 15/1 | 1 | add_c2 | c2 | 48 | 111.71 | 70.8 | 91.7 | 0 | 0 | 0 |
| SPX touch | 15/1 | 1 | add_c3 | c3 | 48 | 14.17 | 6.2 | 58.3 | 0 | 0 | 0 |
| SPX touch | 15/1 | 1 | add_c4 | c4 | 144 | 15.75 | 11.1 | 57.6 | 0 | 0 | 0 |
| SPX touch | 15/1 | 1 | add_c5 | c5 | 48 | -21.59 | 0.0 | 27.1 | 0 | 0 | 0 |
| SPX touch | 15/1 | 3 | stack3 | c2,c3 | 48 | 102.40 | 72.9 | 91.7 | 0 | 0 | 0 |
| SPX touch | 15/1 | 4 | stack4 | c2,c3,c4 | 144 | 106.36 | 74.3 | 96.5 | 0 | 0 | 0 |
| SPX touch | 15/1 | 5 | stack5 | c2,c3,c4,c5 | 144 | 2.69 | 25.0 | 53.5 | 0 | 0 | 0 |
| SPX touch | 5/5 | 0 | pure | (c1 only) | 48 | -81.13 | 10.4 | 10.4 | 0 | 0 | 0 |
| SPX touch | 5/5 | 1 | add_c2 | c2 | 48 | 18.53 | 35.4 | 58.3 | 0 | 0 | 0 |
| SPX touch | 5/5 | 1 | add_c3 | c3 | 48 | -42.93 | 12.5 | 27.1 | 0 | 0 | 0 |
| SPX touch | 5/5 | 1 | add_c4 | c4 | 144 | -40.87 | 10.4 | 29.9 | 0 | 0 | 0 |
| SPX touch | 5/5 | 1 | add_c5 | c5 | 48 | 17.41 | 0.0 | 68.8 | 0 | 0 | 0 |
| SPX touch | 5/5 | 3 | stack3 | c2,c3 | 48 | 17.32 | 29.2 | 60.4 | 0 | 0 | 0 |
| SPX touch | 5/5 | 4 | stack4 | c2,c3,c4 | 144 | 68.94 | 34.0 | 81.2 | 0 | 0 | 0 |
| SPX touch | 5/5 | 5 | stack5 | c2,c3,c4,c5 | 144 | 17.04 | 24.3 | 67.4 | 0 | 0 | 0 |
| SPX close | 5/1 | 0 | pure | (c1 only) | 48 | -23.96 | 0.0 | 12.5 | 0 | 0 | 0 |
| SPX close | 5/1 | 1 | add_c2 | c2 | 48 | -28.64 | 2.1 | 4.2 | 0 | 0 | 0 |
| SPX close | 5/1 | 1 | add_c3 | c3 | 48 | -15.07 | 0.0 | 29.2 | 0 | 0 | 0 |
| SPX close | 5/1 | 1 | add_c4 | c4 | 144 | -10.74 | 0.0 | 34.7 | 0 | 0 | 0 |
| SPX close | 5/1 | 1 | add_c5 | c5 | 48 | -38.23 | 0.0 | 18.8 | 0 | 0 | 0 |
| SPX close | 5/1 | 3 | stack3 | c2,c3 | 48 | -28.55 | 4.2 | 4.2 | 0 | 0 | 0 |
| SPX close | 5/1 | 4 | stack4 | c2,c3,c4 | 144 | -26.69 | 1.4 | 10.4 | 0 | 0 | 0 |
| SPX close | 5/1 | 5 | stack5 | c2,c3,c4,c5 | 144 | -16.55 | 6.9 | 18.1 | 0 | 0 | 0 |
| SPX close | 15/1 | 0 | pure | (c1 only) | 48 | 8.83 | 4.2 | 56.2 | 0 | 0 | 0 |
| SPX close | 15/1 | 1 | add_c2 | c2 | 48 | 6.20 | 18.8 | 54.2 | 0 | 0 | 0 |
| SPX close | 15/1 | 1 | add_c3 | c3 | 48 | 28.12 | 6.2 | 66.7 | 0 | 0 | 0 |
| SPX close | 15/1 | 1 | add_c4 | c4 | 144 | 12.35 | 7.6 | 61.1 | 0 | 0 | 0 |
| SPX close | 15/1 | 1 | add_c5 | c5 | 48 | -12.17 | 8.3 | 31.2 | 0 | 0 | 0 |
| SPX close | 15/1 | 3 | stack3 | c2,c3 | 48 | 5.18 | 14.6 | 54.2 | 0 | 0 | 0 |
| SPX close | 15/1 | 4 | stack4 | c2,c3,c4 | 144 | 1.24 | 18.8 | 51.4 | 0 | 0 | 0 |
| SPX close | 15/1 | 5 | stack5 | c2,c3,c4,c5 | 144 | 5.01 | 24.3 | 65.3 | 0 | 0 | 0 |
| SPX close | 5/5 | 0 | pure | (c1 only) | 48 | -15.72 | 0.0 | 33.3 | 0 | 0 | 0 |
| SPX close | 5/5 | 1 | add_c2 | c2 | 48 | -7.69 | 6.2 | 33.3 | 0 | 0 | 0 |
| SPX close | 5/5 | 1 | add_c3 | c3 | 48 | 7.93 | 4.2 | 58.3 | 0 | 0 | 0 |
| SPX close | 5/5 | 1 | add_c4 | c4 | 144 | -17.87 | 1.4 | 21.5 | 0 | 0 | 0 |
| SPX close | 5/5 | 1 | add_c5 | c5 | 48 | 2.43 | 8.3 | 52.1 | 0 | 0 | 0 |
| SPX close | 5/5 | 3 | stack3 | c2,c3 | 48 | -5.00 | 4.2 | 37.5 | 0 | 0 | 0 |
| SPX close | 5/5 | 4 | stack4 | c2,c3,c4 | 144 | -9.43 | 6.2 | 30.6 | 0 | 0 | 0 |
| SPX close | 5/5 | 5 | stack5 | c2,c3,c4,c5 | 144 | 27.82 | 27.8 | 70.1 | 0 | 0 | 0 |
| NDX touch | 5/1 | 0 | pure | (c1 only) | 48 | -43.10 | 29.2 | 41.7 | 0 | 0 | 0 |
| NDX touch | 5/1 | 1 | add_c2 | c2 | 48 | 73.10 | 62.5 | 85.4 | 0 | 0 | 0 |
| NDX touch | 5/1 | 1 | add_c3 | c3 | 48 | -7.38 | 25.0 | 47.9 | 0 | 0 | 0 |
| NDX touch | 5/1 | 1 | add_c4 | c4 | 144 | 22.07 | 33.3 | 59.7 | 0 | 0 | 0 |
| NDX touch | 5/1 | 1 | add_c5 | c5 | 48 | 11.53 | 18.8 | 68.8 | 0 | 0 | 0 |
| NDX touch | 5/1 | 3 | stack3 | c2,c3 | 48 | 69.35 | 66.7 | 85.4 | 0 | 0 | 0 |
| NDX touch | 5/1 | 4 | stack4 | c2,c3,c4 | 144 | 117.83 | 85.4 | 91.0 | 0 | 0 | 0 |
| NDX touch | 5/1 | 5 | stack5 | c2,c3,c4,c5 | 144 | -17.17 | 34.0 | 30.6 | 0 | 0 | 0 |
| NDX touch | 15/1 | 0 | pure | (c1 only) | 48 | 57.88 | 50.0 | 70.8 | 0 | 0 | 0 |
| NDX touch | 15/1 | 1 | add_c2 | c2 | 48 | 118.04 | 85.4 | 81.2 | 0 | 0 | 0 |
| NDX touch | 15/1 | 1 | add_c3 | c3 | 48 | 51.78 | 54.2 | 75.0 | 0 | 0 | 0 |
| NDX touch | 15/1 | 1 | add_c4 | c4 | 144 | 76.63 | 50.0 | 79.2 | 0 | 0 | 0 |
| NDX touch | 15/1 | 1 | add_c5 | c5 | 48 | 40.69 | 33.3 | 77.1 | 2 | 0 | 0 |
| NDX touch | 15/1 | 3 | stack3 | c2,c3 | 48 | 115.40 | 85.4 | 83.3 | 0 | 0 | 0 |
| NDX touch | 15/1 | 4 | stack4 | c2,c3,c4 | 144 | 129.61 | 87.5 | 91.0 | 2 | 0 | 2 |
| NDX touch | 15/1 | 5 | stack5 | c2,c3,c4,c5 | 144 | 10.69 | 52.8 | 65.3 | 4 | 0 | 0 |
| NDX touch | 5/5 | 0 | pure | (c1 only) | 48 | -44.91 | 25.0 | 37.5 | 0 | 0 | 0 |
| NDX touch | 5/5 | 1 | add_c2 | c2 | 48 | 97.78 | 72.9 | 81.2 | 0 | 0 | 0 |
| NDX touch | 5/5 | 1 | add_c3 | c3 | 48 | -1.21 | 31.2 | 50.0 | 0 | 0 | 0 |
| NDX touch | 5/5 | 1 | add_c4 | c4 | 144 | 22.76 | 29.9 | 60.4 | 0 | 0 | 0 |
| NDX touch | 5/5 | 1 | add_c5 | c5 | 48 | 15.85 | 50.0 | 64.6 | 0 | 0 | 0 |
| NDX touch | 5/5 | 3 | stack3 | c2,c3 | 48 | 52.00 | 64.6 | 79.2 | 0 | 0 | 0 |
| NDX touch | 5/5 | 4 | stack4 | c2,c3,c4 | 144 | 109.66 | 81.2 | 87.5 | 0 | 0 | 0 |
| NDX touch | 5/5 | 5 | stack5 | c2,c3,c4,c5 | 144 | 14.11 | 58.3 | 60.4 | 4 | 0 | 0 |
| NDX close | 5/1 | 0 | pure | (c1 only) | 48 | -17.82 | 6.2 | 20.8 | 0 | 0 | 0 |
| NDX close | 5/1 | 1 | add_c2 | c2 | 48 | -18.98 | 18.8 | 18.8 | 0 | 0 | 0 |
| NDX close | 5/1 | 1 | add_c3 | c3 | 48 | -12.76 | 10.4 | 27.1 | 0 | 0 | 0 |
| NDX close | 5/1 | 1 | add_c4 | c4 | 144 | -4.00 | 4.9 | 43.8 | 0 | 0 | 0 |
| NDX close | 5/1 | 1 | add_c5 | c5 | 48 | -12.15 | 16.7 | 29.2 | 0 | 0 | 0 |
| NDX close | 5/1 | 3 | stack3 | c2,c3 | 48 | -20.17 | 22.9 | 16.7 | 0 | 0 | 0 |
| NDX close | 5/1 | 4 | stack4 | c2,c3,c4 | 144 | 1.48 | 21.5 | 52.1 | 0 | 0 | 0 |
| NDX close | 5/1 | 5 | stack5 | c2,c3,c4,c5 | 144 | -21.39 | 34.7 | 25.7 | 0 | 0 | 0 |
| NDX close | 15/1 | 0 | pure | (c1 only) | 48 | 12.12 | 16.7 | 58.3 | 0 | 0 | 0 |
| NDX close | 15/1 | 1 | add_c2 | c2 | 48 | 8.74 | 33.3 | 60.4 | 0 | 0 | 0 |
| NDX close | 15/1 | 1 | add_c3 | c3 | 48 | 12.04 | 22.9 | 58.3 | 0 | 0 | 0 |
| NDX close | 15/1 | 1 | add_c4 | c4 | 144 | 16.26 | 18.1 | 66.7 | 0 | 0 | 0 |
| NDX close | 15/1 | 1 | add_c5 | c5 | 48 | 31.43 | 45.8 | 75.0 | 1 | 0 | 0 |
| NDX close | 15/1 | 3 | stack3 | c2,c3 | 48 | 9.09 | 33.3 | 62.5 | 0 | 0 | 0 |
| NDX close | 15/1 | 4 | stack4 | c2,c3,c4 | 144 | 21.14 | 38.2 | 71.5 | 0 | 0 | 0 |
| NDX close | 15/1 | 5 | stack5 | c2,c3,c4,c5 | 144 | 11.48 | 66.0 | 68.1 | 16 | 0 | 4 |
| NDX close | 5/5 | 0 | pure | (c1 only) | 48 | 25.92 | 22.9 | 72.9 | 0 | 0 | 0 |
| NDX close | 5/5 | 1 | add_c2 | c2 | 48 | 13.17 | 33.3 | 72.9 | 0 | 0 | 0 |
| NDX close | 5/5 | 1 | add_c3 | c3 | 48 | 12.74 | 31.2 | 66.7 | 0 | 0 | 0 |
| NDX close | 5/5 | 1 | add_c4 | c4 | 144 | 25.23 | 24.3 | 72.2 | 0 | 0 | 0 |
| NDX close | 5/5 | 1 | add_c5 | c5 | 48 | 21.91 | 47.9 | 75.0 | 0 | 0 | 0 |
| NDX close | 5/5 | 3 | stack3 | c2,c3 | 48 | 11.87 | 35.4 | 70.8 | 0 | 0 | 0 |
| NDX close | 5/5 | 4 | stack4 | c2,c3,c4 | 144 | 12.45 | 37.5 | 65.3 | 0 | 0 | 0 |
| NDX close | 5/5 | 5 | stack5 | c2,c3,c4,c5 | 144 | 16.06 | 45.8 | 65.3 | 0 | 0 | 0 |

## 4. The 11 symbols at 0.05% risk

`pure ORB` = reel-default pure ORB on the symbol (5-min ORB, 1m bars, touch, stop ORB opposite side, target 2R, no re-entry, no conditions; for SPXUSD/NDXUSD it is the pair-grid pure leg). `stack` = reel-default full stack (all own conditions + regime for the 9 non-index symbols; the pair stack for SPXUSD/NDXUSD; the gold third leg for XAUUSD). `IS-selected` = the best row of the symbol's grid chosen on IS only. All net numbers are at 0.05% risk (prop-style), after costs.

| Symbol | Role | Config | IS tr | IS net | IS PF | IS WR | OOS tr | OOS net | OOS PF | OOS WR | Avg daily $ OOS | OOS DD | OOS net 1% | WF | MC P12 | nb+ % | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| XAUUSD | pure ORB | W5/tf1/touch//off/orb/2r/no | 1596 | -11.62 | 0.78 | 34.8 | 679 | -1.13 | 0.93 | 36.4 | -0.21 | 3.04 | -25.35 | 0 |  | 26 | FP |
| XAUUSD | stack (third leg) | W5/tf1/touch//vwap/orb/2r/no | 229 | 0.89 | 1.18 | 46.3 | 106 | 0.01 | 0.99 | 44.3 | 0.00 | 0.37 | -0.30 | 3 |  | 47 | FPO |
| XAUUSD | IS-selected | W15/tf5/touch//ema20_5m/orb/trail1r/no | 444 | 2.68 | 1.35 | 52.0 | 168 | 0.64 | 1.21 | 50.6 | 0.12 | 0.68 | 12.63 | 3 | 0.68 | 74 | FPO |
| NDXUSD | pure ORB (pair leg) | W5/tf1/touch/pure/orb/2r/no | 1523 | -2.09 | 0.95 | 35.5 | 646 | 1.43 | 1.05 | 38.1 | 0.26 | 1.35 | 25.38 | 2 |  | 71 | FP |
| NDXUSD | stack (pair leg) | W5/tf1/touch/stack5/vwap/orb/2r/no | 1251 | 3.99 | 1.09 | 43.6 | 550 | 0.84 | 1.05 | 42.5 | 0.15 | 1.16 | 13.80 | 3 |  | 71 | FP |
| NDXUSD | IS-selected single | W30/tf5/touch//ema9_21_5m/mid/trail1r/yes | 1540 | 13.74 | 1.37 | 54.2 | 651 | 6.59 | 1.41 | 55.9 | 1.20 | 0.39 | 239.04 | 4 | 0.99 | 100 | PROMISING |
| NDXUSD | IS-selected pair | W15/tf5/touch/add_c2/orb/trail1r/yes | 1474 | 14.53 | 1.41 | 56.2 | 632 | 6.95 | 1.51 | 60.1 | 1.27 | 0.51 | 266.82 | 4 | 0.87 | 100 | PROMISING |
| DJIUSD | pure ORB | W5/tf1/touch//off/orb/2r/no | 1512 | -5.89 | 0.87 | 35.3 | 632 | 0.58 | 1.02 | 38.9 | 0.11 | 1.35 | 6.44 | 1 |  | 47 | FP |
| DJIUSD | stack | W5/tf1/touch//vwap/orb/2r/no | 221 | -0.11 | 0.97 | 44.8 | 94 | 0.20 | 1.10 | 48.9 | 0.04 | 0.42 | 3.61 | 2 |  | 84 | FP |
| DJIUSD | IS-selected | W15/tf5/touch//vwap/mid/mm/no | 615 | 6.84 | 1.33 | 48.8 | 257 | 3.11 | 1.43 | 49.8 | 0.57 | 0.56 | 79.78 | 2 | 0.86 | 95 | PROMISING |
| SPXUSD | pure ORB (pair leg) | W5/tf1/touch/pure/orb/2r/no | 1574 | -5.70 | 0.91 | 35.1 | 671 | -1.14 | 0.95 | 36.8 | -0.21 | 2.59 | -25.28 | 0 |  | 41 | FP |
| SPXUSD | stack (pair leg) | W5/tf1/touch/stack5/vwap/orb/2r/no | 1251 | 0.68 | 1.00 | 40.0 | 550 | 0.02 | 0.99 | 39.5 | 0.00 | 1.31 | -3.71 | 2 |  | 35 | FP |
| SPXUSD | IS-selected single | W5/tf5/touch//off/orb/mm/yes | 2147 | 14.59 | 1.16 | 51.5 | 904 | 4.45 | 1.17 | 53.1 | 0.81 | 1.00 | 120.39 | 4 |  | 61 | FP |
| SPXUSD | IS-selected pair | W30/tf5/touch/stack3/half_r/1.5r/yes | 1478 | 13.09 | 1.30 | 51.6 | 653 | 8.01 | 1.39 | 54.4 | 1.46 | 0.48 | 346.28 | 4 | 0.96 | 100 | PROMISING |
| DAXEUR | pure ORB | W5/tf1/touch//off/orb/2r/no | 1589 | -6.33 | 0.86 | 34.0 | 660 | 0.96 | 1.03 | 36.8 | 0.18 | 2.43 | 13.72 | 1 |  | 63 | FP |
| DAXEUR | stack | W5/tf1/touch//vwap/orb/2r/no | 269 | 0.02 | 0.99 | 43.1 | 123 | 1.67 | 1.74 | 55.3 | 0.31 | 0.34 | 38.36 | 2 |  | 100 | FP |
| DAXEUR | IS-selected | W30/tf5/touch//ema9_21_5m/atr14/trail1r/no | 529 | 13.23 | 1.95 | 60.7 | 235 | 5.65 | 2.07 | 58.3 | 1.03 | 0.35 | 190.27 | 4 | 0.41 | 89 | ROBUST |
| EURUSD | pure ORB | W5/tf1/touch//off/orb/2r/no | 1664 | -31.91 | 0.53 | 30.3 | 721 | -14.62 | 0.48 | 32.7 | -2.67 | 14.75 | -96.09 | 0 |  | 0 | FP |
| EURUSD | stack | W5/tf1/touch//vwap/orb/2r/no | 256 | -0.19 | 0.95 | 44.1 | 109 | -0.90 | 0.73 | 35.8 | -0.16 | 1.41 | -17.10 | 4 |  | 0 | FP |
| EURUSD | IS-selected | W5/tf5/touch//ema9_21_5m/orb/trail1r/no | 136 | 0.80 | 1.37 | 50.7 | 54 | -0.74 | 0.47 | 37.0 | -0.14 | 0.87 | -14.08 | 3 |  | 0 | FPO |
| XAGUSD | pure ORB | W5/tf1/touch//off/orb/2r/no | 1604 | -38.30 | 0.39 | 32.4 | 699 | -14.07 | 0.49 | 31.9 | -2.57 | 14.32 | -95.53 | 0 |  | 0 | FP |
| XAGUSD | stack | W5/tf1/touch//vwap/orb/2r/no | 243 | -1.26 | 0.76 | 42.0 | 103 | 0.54 | 1.26 | 46.6 | 0.10 | 0.30 | 10.82 | 1 |  | 63 | FP |
| XAGUSD | IS-selected | W5/tf5/touch//vwap/orb/3r/no | 118 | 0.49 | 1.25 | 49.2 | 58 | -0.06 | 0.94 | 36.2 | -0.01 | 0.44 | -1.53 | 3 |  | 16 | FPO |
| BRNUSD | pure ORB | W5/tf1/touch//off/orb/2r/no | 1636 | -13.61 | 0.77 | 34.2 | 713 | -12.62 | 0.60 | 31.6 | -2.30 | 12.81 | -93.74 | 0 |  | 0 | FP |
| BRNUSD | stack | W5/tf1/touch//vwap/orb/2r/no | 250 | -1.03 | 0.84 | 42.4 | 88 | -0.42 | 0.81 | 37.5 | -0.08 | 0.95 | -8.57 | 0 |  | 0 | FP |
| BRNUSD | IS-selected | W30/tf5/touch//off/orb/2r/no | 461 | 3.62 | 1.36 | 51.0 | 211 | 0.80 | 1.16 | 46.4 | 0.15 | 0.65 | 15.83 | 3 | 0.69 | 68 | FPO |
| ETHUSD | pure ORB | W5/tf1/touch//off/orb/2r/no | 2343 | -37.94 | 0.85 | 35.6 | 989 | -5.18 | 0.85 | 37.3 | -0.95 | 5.42 | -68.84 | 0 |  | 16 | FP |
| ETHUSD | stack | W5/tf1/touch//vwap/orb/2r/no | 269 | 1.46 | 1.21 | 45.4 | 127 | 1.93 | 1.78 | 53.5 | 0.35 | 0.31 | 45.16 | 3 |  | 84 | FP |
| ETHUSD | IS-selected | W15/tf5/touch//off/half_r/trail1r/no | 146 | 2.76 | 1.94 | 61.0 | 64 | 0.82 | 1.63 | 54.7 | 0.15 | 0.30 | 17.02 | 3 | 0.04 | 95 | ROBUST |
| LTCUSD | pure ORB | W5/tf1/touch//off/orb/2r/no | 2361 | -39.84 | 0.82 | 28.2 | 1017 | -20.54 | 0.37 | 26.9 | -3.75 | 20.61 | -99.10 | 0 |  | 0 | FP |
| LTCUSD | stack | W5/tf1/touch//vwap/orb/2r/no | 244 | 1.19 | 1.17 | 45.1 | 107 | 0.29 | 1.09 | 47.7 | 0.05 | 0.52 | 5.24 | 3 | 0.81 | 53 | PROMISING |
| LTCUSD | IS-selected | W30/tf1/touch//vwap/half_r/3r/no | 187 | 3.70 | 1.72 | 48.7 | 90 | 0.54 | 1.20 | 44.4 | 0.10 | 0.43 | 10.29 | 4 | 0.41 | 63 | ROBUST |
| DSHUSD | pure ORB | W5/tf1/touch//off/orb/2r/no | 2361 | -24.62 | 0.95 | 35.4 | 841 | -15.32 | 0.54 | 33.8 | -2.80 | 15.39 | -96.87 | 0 |  | 0 | FP |
| DSHUSD | stack | W5/tf1/touch//vwap/orb/2r/no | 262 | 2.02 | 1.14 | 42.4 | 124 | -0.98 | 0.73 | 37.9 | -0.18 | 1.32 | -18.69 | 1 |  | 11 | FP |
| DSHUSD | IS-selected | W5/tf1/touch//ema9_21_5m/mid/3r/no | 197 | 6.19 | 1.75 | 45.2 | 96 | -2.09 | 0.43 | 29.2 | -0.38 | 2.23 | -35.01 | 2 |  | 5 | FP |

Caveat: the 1%-risk net column compounds 0.01 x R per trade; with several hundred trades it is dominated by compounding and is shown for comparability only. The 0.05% column, PF, WR, avg daily $ and Max DD are the readable numbers.

## 5. Gold (XAUUSD) deep dive

Gold gets three things: (a) the single-symbol adapted version (gold's own ORB break at 09:30 ET, own Mid, own trend filter, own three-bar hold, stops at ORB opposite side / Mid, targets 1R/2R/3R); (b) gold as the **third leg** of the reel stack — long XAUUSD only when SPXUSD AND NDXUSD both break ORB high, gold itself breaks its ORB high and gold's own conditions hold (short mirror); (c) the pure-ORB baseline. All gold rows: 1m bars, no re-entry, after costs, 0.05% risk unless marked 1%.

### 5.1 Gold confluence levels at reel-default parameters (touch, 1m bars, stop ORB low, target 2R)

| W | Brk | Case | IS tr | IS WR % | IS PF | IS net 0.05% | OOS tr | OOS WR % | OOS PF | OOS net 0.05% | OOS net 1% | OOS DD 0.05% | WF | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | touch | pure_orb | 1596 | 34.8 | 0.78 | -11.62 | 679 | 36.4 | 0.93 | -1.13 | -25.35 | 3.04 | 0 | FAIL_PROP |
| 5 | touch | own_mid | 1587 | 35.9 | 0.81 | -8.71 | 676 | 37.4 | 1.00 | 0.41 | 1.78 | 2.66 | 0 | FAIL_PROP |
| 5 | touch | own_trend | 1591 | 35.5 | 0.80 | -10.21 | 677 | 37.1 | 0.98 | -0.07 | -7.55 | 2.60 | 0 | FAIL_PROP |
| 5 | touch | own_three | 1399 | 38.0 | 0.85 | -5.65 | 602 | 37.5 | 0.90 | -1.56 | -30.38 | 1.78 | 0 | FAIL_PROP |
| 5 | touch | own_full | 1399 | 38.0 | 0.85 | -5.65 | 602 | 37.5 | 0.90 | -1.56 | -30.38 | 1.78 | 0 | FAIL_PROP |
| 5 | touch | third_leg_pure | 618 | 42.4 | 1.03 | 0.82 | 251 | 39.8 | 0.94 | -0.34 | -8.38 | 1.14 | 2 | FAIL_PROP |
| 5 | touch | third_leg_full | 229 | 46.3 | 1.18 | 0.89 | 106 | 44.3 | 0.99 | 0.01 | -0.30 | 0.37 | 3 | FAIL_PROP_OOS |
| 5 | close | pure_orb | 1520 | 36.0 | 0.83 | -8.29 | 652 | 35.6 | 0.87 | -2.33 | -41.04 | 3.43 | 0 | FAIL_PROP |
| 5 | close | own_mid | 1516 | 35.8 | 0.81 | -8.86 | 647 | 35.5 | 0.87 | -2.32 | -40.92 | 3.25 | 0 | FAIL_PROP |
| 5 | close | own_trend | 1519 | 35.9 | 0.81 | -8.71 | 651 | 35.6 | 0.87 | -2.24 | -39.95 | 3.43 | 0 | FAIL_PROP |
| 5 | close | own_three | 1365 | 38.1 | 0.79 | -6.61 | 583 | 38.6 | 0.94 | -0.83 | -19.16 | 1.40 | 0 | FAIL_PROP |
| 5 | close | own_full | 1365 | 38.1 | 0.79 | -6.61 | 583 | 38.6 | 0.94 | -0.83 | -19.16 | 1.40 | 0 | FAIL_PROP |
| 5 | close | third_leg_pure | 529 | 38.9 | 0.90 | -1.18 | 204 | 39.7 | 0.82 | -0.92 | -17.90 | 1.34 | 1 | FAIL_PROP |
| 5 | close | third_leg_full | 267 | 43.8 | 1.12 | 0.70 | 121 | 47.1 | 1.09 | 0.27 | 4.88 | 0.35 | 2 | FAIL_PROP |
| 15 | touch | pure_orb | 1396 | 40.9 | 0.94 | -2.53 | 605 | 40.3 | 0.93 | -0.86 | -19.45 | 2.22 | 0 | FAIL_PROP |
| 15 | touch | own_mid | 1391 | 41.0 | 0.94 | -2.10 | 604 | 40.6 | 0.95 | -0.48 | -13.09 | 2.11 | 1 | FAIL_PROP |
| 15 | touch | own_trend | 1391 | 41.1 | 0.95 | -1.98 | 603 | 40.6 | 0.96 | -0.46 | -12.79 | 2.11 | 1 | FAIL_PROP |
| 15 | touch | own_three | 1225 | 40.7 | 0.85 | -4.11 | 528 | 43.2 | 0.98 | -0.05 | -3.92 | 1.22 | 1 | FAIL_PROP |
| 15 | touch | own_full | 1225 | 40.7 | 0.85 | -4.11 | 528 | 43.2 | 0.98 | -0.05 | -3.92 | 1.22 | 1 | FAIL_PROP |
| 15 | touch | third_leg_pure | 478 | 45.2 | 1.10 | 1.27 | 175 | 40.0 | 0.80 | -0.76 | -14.87 | 1.29 | 2 | FAIL_PROP |
| 15 | touch | third_leg_full | 225 | 44.0 | 1.14 | 0.53 | 87 | 49.4 | 1.54 | 0.66 | 13.73 | 0.29 | 3 | ROBUST |
| 15 | close | pure_orb | 1331 | 40.0 | 0.88 | -4.15 | 576 | 40.1 | 0.89 | -1.25 | -25.15 | 2.75 | 0 | FAIL_PROP |
| 15 | close | own_mid | 1329 | 40.3 | 0.88 | -4.20 | 574 | 40.6 | 0.92 | -0.97 | -20.76 | 2.56 | 0 | FAIL_PROP |
| 15 | close | own_trend | 1330 | 40.2 | 0.88 | -4.01 | 576 | 40.3 | 0.91 | -1.11 | -22.91 | 2.61 | 0 | FAIL_PROP |
| 15 | close | own_three | 1202 | 41.9 | 0.85 | -3.42 | 519 | 42.6 | 0.97 | -0.17 | -6.01 | 1.53 | 0 | FAIL_PROP |
| 15 | close | own_full | 1202 | 41.9 | 0.85 | -3.42 | 519 | 42.6 | 0.97 | -0.17 | -6.01 | 1.53 | 0 | FAIL_PROP |
| 15 | close | third_leg_pure | 412 | 43.2 | 1.16 | 1.28 | 147 | 45.6 | 0.85 | -0.36 | -7.52 | 0.86 | 4 | FAIL_PROP_OOS |
| 15 | close | third_leg_full | 236 | 43.2 | 1.19 | 0.73 | 100 | 49.0 | 1.03 | 0.06 | 0.97 | 0.41 | 2 | PROMISING |

`third_leg_pure` = regime on (SPX and NDX both break, same bar) and gold breaks its ORB, no other gold condition; `third_leg_full` adds gold's own Mid, trend (VWAP) and three bars. `own_trend` uses VWAP.

### 5.2 Gold: stop and target grid at 5-min ORB, 1m bars (all conditions off / own full / third leg full)

| Case | Brk | Stop | Target | IS tr | IS net 0.05% | OOS tr | OOS net 0.05% | OOS PF | OOS WR % | OOS DD 0.05% | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| pure_orb | touch | orb | 1r | 1596 | -11.48 | 679 | -3.07 | 0.82 | 50.1 | 3.88 | FAIL_PROP |
| pure_orb | touch | orb | 2r | 1596 | -11.62 | 679 | -1.13 | 0.93 | 36.4 | 3.04 | FAIL_PROP |
| pure_orb | touch | orb | 3r | 1596 | -12.92 | 679 | -1.51 | 0.92 | 29.6 | 3.04 | FAIL_PROP |
| pure_orb | touch | orb | trail1r | 1596 | -11.84 | 679 | -2.95 | 0.81 | 46.7 | 3.86 | FAIL_PROP |
| pure_orb | touch | mid | 1r | 1596 | -41.68 | 679 | -12.28 | 0.42 | 43.7 | 12.32 | FAIL_PROP |
| pure_orb | touch | mid | 2r | 1596 | -40.90 | 679 | -11.71 | 0.52 | 29.9 | 11.84 | FAIL_PROP |
| pure_orb | touch | mid | 3r | 1596 | -40.71 | 679 | -10.15 | 0.60 | 23.9 | 10.94 | FAIL_PROP |
| pure_orb | touch | mid | trail1r | 1596 | -40.49 | 679 | -10.57 | 0.50 | 37.6 | 10.65 | FAIL_PROP |
| pure_orb | touch | half_r | 1r | 1596 | -36.82 | 679 | -10.84 | 0.47 | 45.1 | 10.88 | FAIL_PROP |
| pure_orb | touch | half_r | 2r | 1596 | -34.69 | 679 | -11.08 | 0.53 | 29.9 | 11.20 | FAIL_PROP |
| pure_orb | touch | half_r | 3r | 1596 | -36.02 | 679 | -9.68 | 0.62 | 23.7 | 10.38 | FAIL_PROP |
| pure_orb | touch | half_r | trail1r | 1596 | -34.88 | 679 | -9.73 | 0.51 | 38.7 | 9.82 | FAIL_PROP |
| pure_orb | touch | atr14 | 1r | 1596 | -44.65 | 679 | -14.59 | 0.33 | 41.1 | 14.59 | FAIL_PROP |
| pure_orb | touch | atr14 | 2r | 1596 | -45.32 | 679 | -14.72 | 0.46 | 27.2 | 14.72 | FAIL_PROP |
| pure_orb | touch | atr14 | 3r | 1596 | -46.62 | 679 | -15.19 | 0.49 | 20.0 | 15.20 | FAIL_PROP |
| pure_orb | touch | atr14 | trail1r | 1596 | -42.75 | 679 | -14.62 | 0.38 | 32.4 | 14.62 | FAIL_PROP |
| pure_orb | close | orb | 1r | 1520 | -9.66 | 652 | -1.69 | 0.89 | 51.1 | 2.79 | FAIL_PROP |
| pure_orb | close | orb | 2r | 1520 | -8.29 | 652 | -2.33 | 0.87 | 35.6 | 3.43 | FAIL_PROP |
| pure_orb | close | orb | 3r | 1520 | -9.13 | 652 | -2.09 | 0.89 | 30.8 | 3.00 | FAIL_PROP |
| pure_orb | close | orb | trail1r | 1520 | -8.89 | 652 | -1.09 | 0.91 | 48.3 | 2.69 | FAIL_PROP |
| pure_orb | close | mid | 1r | 1520 | -18.68 | 652 | -5.22 | 0.69 | 48.3 | 5.51 | FAIL_PROP |
| pure_orb | close | mid | 2r | 1520 | -17.55 | 652 | -3.27 | 0.83 | 34.5 | 4.71 | FAIL_PROP |
| pure_orb | close | mid | 3r | 1520 | -17.28 | 652 | -4.43 | 0.80 | 25.8 | 5.13 | FAIL_PROP |
| pure_orb | close | mid | trail1r | 1520 | -15.93 | 652 | -5.16 | 0.67 | 41.6 | 5.55 | FAIL_PROP |
| pure_orb | close | half_r | 1r | 1520 | -19.28 | 652 | -5.65 | 0.67 | 48.2 | 6.06 | FAIL_PROP |
| pure_orb | close | half_r | 2r | 1520 | -18.80 | 652 | -3.82 | 0.81 | 34.4 | 5.28 | FAIL_PROP |
| pure_orb | close | half_r | 3r | 1520 | -20.21 | 652 | -3.79 | 0.81 | 26.1 | 5.62 | FAIL_PROP |
| pure_orb | close | half_r | trail1r | 1520 | -15.97 | 652 | -5.36 | 0.66 | 42.9 | 5.91 | FAIL_PROP |
| pure_orb | close | atr14 | 1r | 1520 | -27.60 | 652 | -6.77 | 0.60 | 49.5 | 7.04 | FAIL_PROP |
| pure_orb | close | atr14 | 2r | 1520 | -25.94 | 652 | -5.98 | 0.75 | 33.9 | 6.88 | FAIL_PROP |
| pure_orb | close | atr14 | 3r | 1520 | -25.95 | 652 | -6.50 | 0.74 | 25.0 | 7.41 | FAIL_PROP |
| pure_orb | close | atr14 | trail1r | 1520 | -24.10 | 652 | -6.74 | 0.60 | 38.8 | 7.32 | FAIL_PROP |
| own_full | touch | orb | 1r | 1399 | -7.64 | 602 | -0.90 | 0.93 | 51.2 | 1.63 | FAIL_PROP |
| own_full | touch | orb | 2r | 1399 | -5.65 | 602 | -1.56 | 0.90 | 37.5 | 1.78 | FAIL_PROP |
| own_full | touch | orb | 3r | 1399 | -5.90 | 602 | -1.04 | 0.93 | 35.0 | 1.63 | FAIL_PROP |
| own_full | touch | orb | trail1r | 1399 | -6.05 | 602 | -1.11 | 0.91 | 49.2 | 1.75 | FAIL_PROP |
| own_full | touch | mid | 1r | 1399 | -11.00 | 602 | -3.00 | 0.81 | 49.7 | 3.18 | FAIL_PROP |
| own_full | touch | mid | 2r | 1399 | -10.94 | 602 | -1.93 | 0.90 | 35.0 | 2.46 | FAIL_PROP |
| own_full | touch | mid | 3r | 1399 | -10.17 | 602 | -2.64 | 0.86 | 28.4 | 2.91 | FAIL_PROP |
| own_full | touch | mid | trail1r | 1399 | -9.40 | 602 | -2.80 | 0.81 | 44.0 | 2.94 | FAIL_PROP |
| own_full | touch | half_r | 1r | 1399 | -12.16 | 602 | -3.33 | 0.78 | 50.3 | 3.53 | FAIL_PROP |
| own_full | touch | half_r | 2r | 1399 | -14.52 | 602 | -3.09 | 0.84 | 34.0 | 3.33 | FAIL_PROP |
| own_full | touch | half_r | 3r | 1399 | -12.96 | 602 | -2.37 | 0.89 | 27.4 | 3.15 | FAIL_PROP |
| own_full | touch | half_r | trail1r | 1399 | -10.42 | 602 | -3.20 | 0.78 | 44.7 | 3.38 | FAIL_PROP |
| own_full | touch | atr14 | 1r | 1399 | -25.57 | 602 | -7.93 | 0.54 | 46.8 | 8.04 | FAIL_PROP |
| own_full | touch | atr14 | 2r | 1399 | -23.07 | 602 | -4.42 | 0.78 | 35.4 | 5.36 | FAIL_PROP |
| own_full | touch | atr14 | 3r | 1399 | -23.25 | 602 | -5.14 | 0.75 | 25.9 | 6.32 | FAIL_PROP |
| own_full | touch | atr14 | trail1r | 1399 | -23.49 | 602 | -5.34 | 0.70 | 40.0 | 6.02 | FAIL_PROP |
| third_leg_full | touch | orb | 1r | 229 | 0.83 | 106 | 0.52 | 1.28 | 56.6 | 0.25 | ROBUST |
| third_leg_full | touch | orb | 2r | 229 | 0.89 | 106 | 0.01 | 0.99 | 44.3 | 0.37 | FAIL_PROP_OOS |
| third_leg_full | touch | orb | 3r | 229 | 0.80 | 106 | -0.01 | 0.98 | 42.5 | 0.39 | FAIL_PROP |
| third_leg_full | touch | orb | trail1r | 229 | 1.16 | 106 | 0.47 | 1.25 | 54.7 | 0.28 | ROBUST |
| third_leg_full | touch | mid | 1r | 229 | 0.38 | 106 | 0.11 | 1.04 | 53.8 | 0.23 | PROMISING |
| third_leg_full | touch | mid | 2r | 229 | -0.16 | 106 | 0.28 | 1.08 | 44.3 | 0.51 | FAIL_PROP |
| third_leg_full | touch | mid | 3r | 229 | 0.57 | 106 | 0.09 | 1.01 | 39.6 | 0.60 | FAIL_PROP |
| third_leg_full | touch | mid | trail1r | 229 | 0.31 | 106 | 0.53 | 1.22 | 51.9 | 0.29 | FAIL_PROP |
| third_leg_full | touch | half_r | 1r | 229 | 0.76 | 106 | -0.45 | 0.82 | 50.0 | 0.57 | FAIL_PROP |
| third_leg_full | touch | half_r | 2r | 229 | -0.81 | 106 | 0.42 | 1.12 | 43.4 | 0.42 | FAIL_PROP |
| third_leg_full | touch | half_r | 3r | 229 | -1.36 | 106 | 0.36 | 1.08 | 36.8 | 0.54 | FAIL_PROP |
| third_leg_full | touch | half_r | trail1r | 229 | 0.82 | 106 | 0.20 | 1.06 | 47.2 | 0.38 | FAIL_PROP |
| third_leg_full | touch | atr14 | 1r | 229 | -2.15 | 106 | -0.86 | 0.70 | 52.8 | 1.19 | FAIL_PROP |
| third_leg_full | touch | atr14 | 2r | 229 | -2.20 | 106 | -0.61 | 0.83 | 36.8 | 0.81 | FAIL_PROP |
| third_leg_full | touch | atr14 | 3r | 229 | -2.25 | 106 | 0.33 | 1.06 | 32.1 | 0.46 | FAIL_PROP |
| third_leg_full | touch | atr14 | trail1r | 229 | -1.08 | 106 | -0.58 | 0.80 | 41.5 | 0.91 | FAIL_PROP |
| third_leg_pure | touch | orb | 1r | 618 | -1.61 | 251 | -0.01 | 0.99 | 53.8 | 0.84 | FAIL_PROP |
| third_leg_pure | touch | orb | 2r | 618 | 0.82 | 251 | -0.34 | 0.94 | 39.8 | 1.14 | FAIL_PROP |
| third_leg_pure | touch | orb | 3r | 618 | 0.68 | 251 | -0.50 | 0.92 | 35.5 | 1.23 | FAIL_PROP |
| third_leg_pure | touch | orb | trail1r | 618 | 1.68 | 251 | -0.33 | 0.93 | 51.4 | 0.93 | FAIL_PROP |
| third_leg_pure | touch | mid | 1r | 610 | -8.60 | 250 | -2.22 | 0.68 | 50.4 | 2.78 | FAIL_PROP |
| third_leg_pure | touch | mid | 2r | 610 | -8.19 | 250 | -1.18 | 0.86 | 40.0 | 2.15 | FAIL_PROP |
| third_leg_pure | touch | mid | 3r | 610 | -5.54 | 250 | -1.47 | 0.85 | 32.8 | 2.74 | FAIL_PROP |
| third_leg_pure | touch | mid | trail1r | 610 | -5.17 | 250 | -0.85 | 0.88 | 48.0 | 1.74 | FAIL_PROP |
| third_leg_pure | touch | half_r | 1r | 618 | -6.73 | 251 | -2.14 | 0.69 | 49.8 | 2.64 | FAIL_PROP |
| third_leg_pure | touch | half_r | 2r | 618 | -7.11 | 251 | -0.81 | 0.89 | 39.0 | 1.56 | FAIL_PROP |
| third_leg_pure | touch | half_r | 3r | 618 | -6.52 | 251 | -1.02 | 0.89 | 31.1 | 2.22 | FAIL_PROP |
| third_leg_pure | touch | half_r | trail1r | 618 | -3.29 | 251 | -0.61 | 0.90 | 46.2 | 1.62 | FAIL_PROP |
| third_leg_pure | touch | atr14 | 1r | 622 | -9.90 | 251 | -2.47 | 0.66 | 52.2 | 2.91 | FAIL_PROP |
| third_leg_pure | touch | atr14 | 2r | 622 | -9.91 | 251 | -1.99 | 0.78 | 36.2 | 2.52 | FAIL_PROP |
| third_leg_pure | touch | atr14 | 3r | 622 | -8.34 | 251 | -1.38 | 0.86 | 28.7 | 2.35 | FAIL_PROP |
| third_leg_pure | touch | atr14 | trail1r | 622 | -6.35 | 251 | -1.75 | 0.76 | 41.4 | 2.37 | FAIL_PROP |

### 5.3 Gold IS-selected (single-symbol grid, 18,432 rows, chosen on IS only)

- Config: `W15/tf5/touch/mid=off/trend=ema20_5m/three=off/regime=on/orb/trail1r/no`
- IS: 444 trades, WR 52.0%, PF 1.35, net 2.68% at 0.05% risk (65.75% at 1%), Max DD 0.42%.
- OOS: 168 trades, WR 50.6%, PF 1.21, net 0.64% at 0.05% risk (12.63% at 1%), Max DD 0.68%, avg daily $0.12.
- WF 3/4, MC P12 0.68, neighbours positive 74%, gate **FAIL_PROP_OOS**.

### 5.4 Gold with the SPX/NDX regime filter on — top 8 rows by IS score

Gold as the third leg of the stack (own conditions + regime = SPXUSD and NDXUSD both break ORB in the same tf bar and same direction). Rows are ranked by the IS score; the OOS column is the holdout. `reentry=no` rows only (the `yes` twin is identical here, so it is left out of the table; both are in `grid_single.csv.gz`).

| Config | IS tr | IS net 0.05% | IS PF | IS score | OOS tr | OOS net 0.05% | OOS PF | OOS WR % | OOS DD 0.05% | OOS net 1% | WF | MC P12 | nb+ % | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| W15/tf5/touch/mid=off/trend=ema20_5m/three=off/regime=on/orb/trail1r/no | 444 | 2.68 | 1.34 | 64.85 | 168 | 0.64 | 1.21 | 50.6 | 0.68 | 12.63 | 3 | 0.68 | 74 | FAIL_PROP_OOS |
| W15/tf5/touch/mid=off/trend=ema9_21_5m/three=off/regime=on/orb/mm/no | 386 | 2.27 | 1.37 | 54.62 | 158 | -0.21 | 0.92 | 53.8 | 1.04 | -4.60 | 4 |  | 53 | FAIL_PROP_OOS |
| W15/tf5/touch/mid=off/trend=ema20_5m/three=off/regime=on/orb/mm/no | 444 | 2.25 | 1.30 | 53.64 | 168 | 0.12 | 1.03 | 56.0 | 0.94 | 1.86 | 4 | 0.52 | 74 | FAIL_PROP_OOS |
| W15/tf1/touch/mid=off/trend=ema20_5m/three=off/regime=on/orb/2r/no | 381 | 2.19 | 1.29 | 48.64 | 143 | -0.36 | 0.87 | 41.3 | 0.91 | -7.61 | 4 |  | 37 | FAIL_PROP_OOS |
| W15/tf5/touch/mid=off/trend=ema9_21_5m/three=off/regime=on/orb/trail1r/no | 386 | 2.28 | 1.36 | 47.56 | 158 | 0.50 | 1.16 | 48.7 | 0.69 | 9.43 | 3 | 0.62 | 53 | FAIL_PROP_OOS |
| W15/tf5/touch/mid=off/trend=ema20_5m/three=off/regime=on/orb/2r/no | 444 | 2.13 | 1.22 | 47.44 | 168 | 0.17 | 1.03 | 42.3 | 0.84 | 2.43 | 4 | 0.90 | 79 | FAIL_PROP_OOS |
| W15/tf5/touch/mid=on/trend=ema9_21_5m/three=off/regime=on/orb/mm/no | 361 | 2.01 | 1.36 | 47.33 | 155 | -0.15 | 0.94 | 54.2 | 1.03 | -3.48 | 3 |  | 47 | FAIL_PROP_OOS |
| W15/tf5/touch/mid=on/trend=ema20_5m/three=off/regime=on/orb/mm/no | 424 | 1.98 | 1.27 | 45.96 | 167 | 0.07 | 1.01 | 55.7 | 0.99 | 0.86 | 4 | 0.53 | 74 | FAIL_PROP_OOS |

Gold single-symbol grid: {'FAIL_PROP': 16828, 'ROBUST': 417, 'FAIL_PROP_OOS': 442, 'PROMISING': 741, 'WEAK': 4} — 18432 rows.

Gold IS-selected trades by year (R units, no compounding):

| Year | Trades | Sum R | WR % |
|---|---|---|---|
| 2021 | 124 | 15.1 | 47.6 |
| 2022 | 134 | 5.3 | 53.0 |
| 2023 | 131 | 20.1 | 54.2 |
| 2024 | 115 | 10.1 | 51.3 |
| 2025 | 108 | 15.3 | 51.9 |

## 6. Verdict: does stacking have a robust edge after costs?

**Does stacking help ORB on SPX+NQ?** At the reel-default parameters (0.05% risk, OOS):

- SPX touch: pure OOS -1.14% (671 tr, PF 0.95) -> stack5 OOS 0.02% (550 tr, PF 0.99)
- SPX close: pure OOS 0.08% (643 tr, PF 0.99) -> stack5 OOS 0.16% (541 tr, PF 1.00)
- NDX touch: pure OOS 1.43% (646 tr, PF 1.05) -> stack5 OOS 0.84% (550 tr, PF 1.05)
- NDX close: pure OOS 1.55% (619 tr, PF 1.06) -> stack5 OOS 1.32% (541 tr, PF 1.08)

**IS-selected rows:**

- Single-symbol grid: ROBUST DAXEUR, ETHUSD, LTCUSD; PROMISING NDXUSD, DJIUSD; pooled OOS 384.4R over 2788 trades (PF 1.29, WR 51.5%).
- Pair grid: ROBUST none; PROMISING SPX, NDX; pooled OOS 289.0R over 1285 trades (PF 1.54, WR 57.2%).

- Whole grid: 4317 ROBUST rows out of 200,448 rows (2.15%).

**Stack vs pure ORB (default parameters, OOS net at 0.05% risk):** SPX/touch: pure -1.14% -> stack5 0.02%; SPX/close: pure 0.08% -> stack5 0.16%; NDX/touch: pure 1.43% -> stack5 0.84%; NDX/close: pure 1.55% -> stack5 1.32%. Stacking improves OOS net in 2 of 4 leg/entry combinations, worsens it in 2, and is flat in 0.

**Plain answer:** 

- On the faithful reel pair (SPXUSD+NDXUSD), the full 5-box stack at the reel-default parameters gives SPX OOS 0.02% in 550 trades (PF 0.99) against pure ORB -1.14% in 671 trades (PF 0.95); NDX leg: stack5 0.84% vs pure 1.43%. The ablations in section 3 show which single box helps or hurts.
- Across the 11 symbols the full stack is not a reliable winner: pooled IS-selected OOS is 384.4R (single grid) and 289.0R (pair grid); the IS-selected rows that reach ROBUST are only DAXEUR, ETHUSD and LTCUSD in the section 4 table, and each is the maximum of 18,432 tested rows for its symbol.
- The honest read of the reel's claim: the confluence idea is testable and some boxes add value (the ablation shows where), but on this data and cost model the 5/5 stack does not turn ORB into a robust portfolio-level edge; any row that survives OOS must also survive the neighbour test, the Monte Carlo drawdown check and the small OOS sample caveat.

## 7. Files, reproduce, limitations

| File | Content |
|---|---|
| `results/orb_max_way/grid_single.csv.gz` | 11 symbols, 184,320 single-symbol grid rows (all metrics: IS/OOS at 0.05% and 1%, PF, WR, DD, avg daily, WF, MC, neighbours, gate) |
| `results/orb_max_way/grid_pair.csv.gz` | SPX+NQ pair ablation, 16,128 rows (8,064 per leg) |
| `results/orb_max_way/main_results.csv` | IS-selected and default rows per symbol (pure ORB, stack, pair pure/stack, IS-selected) |
| `results/orb_max_way/pair_ablation_defaults.csv` | reel-default ablation rows per leg/entry/level |
| `results/orb_max_way/pair_ablation_levels.csv` | ablation aggregated per leg/W/tf/entry/level |
| `results/orb_max_way/gold_deep_dive.csv` | gold subset: pure, own mid/trend/three/full, third-leg pure/full |
| `results/orb_max_way/walk_forward.csv`, `monte_carlo.csv` | 4-fold WF and MC bootstrap for every main row |
| `results/orb_max_way/trades_selected.csv` | trade lists of the IS-selected rows |
| `results/orb_max_way/_state/` | per-symbol state + pair joint triggers (resume cache; not committed) |

Reproduce:

```bash
PYTHONPATH=python python3 python/orb_max_way/study.py --workers 4   # grids + assembly (resumes from state)
PYTHONPATH=python python3 python/orb_max_way/make_report.py        # this report
```

Limitations:

- The reel gives no numbers. Every entry, stop, target and filter threshold here is Buffy's formalization; other readings exist (listed in section 2 and tested where they are variants).
- The reel trades SPX and NQ index futures/CFDs; this repo has spot/CFD Dukascopy bid series (SPXUSD, NDXUSD). Spread, trading hours and liquidity differ from the real instruments; costs are the repo convention.
- ORB levels use 1m bid bars; c3/c4/c5 use completed bars only. Intrabar order is not known; stop wins ties and the entry bar is checked conservatively.
- "SPX in an uptrend" is ambiguous in the reel; three variants are tested (VWAP, EMA20 5m, EMA9>EMA21 5m).
- The 1%-risk net column compounds 0.01 x R per trade and is dominated by compounding; read PF, WR, the 0.05% column and DD.
- Grid search over ~200k rows: IS-selected rows are the maximum of 18k rows per symbol, so IS is optimistic by construction; the OOS column and the neighbour/overfit flags are the honest read.

## ۸. خلاصه فارسی

**چه ساختم:** ریل «THE MAX WAY — WHY ORB DOESN'T WORK FOR YOU» (حساب thebigdaddymax) یک اسلایدشوی ۴۸ ثانیه‌ای بدون قوانین عددی است. پیامش این است: شکست ORB به‌تنهایی کار نمی‌کند؛ باید هر دو شاخص SPX و NQ هم‌زمان ORB را بشکنند، NQ بالای خط میانی (Mid) باشد، SPX در روند صعودی باشد و سه کندل روی ORB هر دو بسته شود (۵ سطح کانفلوئنس؛ شورت آینه است). من هر پنج شرط را دقیق تعریف کردم (پنجره ORB: ۵/۱۵/۳۰ دقیقه از ۰۹:۳۰ نیویورک؛ تایم‌فریم ۱ و ۵ دقیقه؛ ورود «لمس/استاپ‌اوردر» یا «بستن کندل»؛ Mid = نصف رنج؛ روند = VWAP جلسه یا EMA20 پنج‌دقیقه‌ای یا EMA9>EMA21؛ «سه کندل» = سه کندل بسته‌شده قبل از کندل سیگنال بالای ORB هر دو شاخص؛ استاپ = طرف مقابل ORB یا Mid یا ۰٫۵R یا ATR14 یک‌دقیقه‌ای؛ حد سود ۱R تا ۳R یا Measured Move یا تریل بعد از ۱R؛ خروج ۱۵:۵۵ نیویورک؛ حداکثر یک معامله در هر جهت در روز).

**سه تست انجام شد:** (۱) ابلیشن ۰ تا ۵ کانفلوئنس روی جفت SPX+NQ (گرید ۱۶٬۱۲۸ ردیفی؛ هر دو پا)، (۲) نسخهٔ تک‌نمادی تطبیق‌داده‌شده روی ۱۱ نماد با فیلتر رژیم بازار SPX/NDX اختیاری (گرید ۱۸۴٬۳۲۰ ردیفی)، (۳) بررسی ویژهٔ طلا: نسخهٔ تک‌نمادی، طلا به‌عنوان پای سوم استک (فقط وقتی SPX و NDX هر دو ORB را بشکنند و طلا هم ORB خودش را بشکند)، و خط پایهٔ ORB خالص. همهٔ اعداد بعد از هزینه‌ها هستند؛ انتخاب فقط با IS (تا ۲۰۲۴-۰۶-۳۰) و نتیجه روی هولد‌اوت.

**ابلیشن SPX+NQ با پارامترهای پیش‌فرض ریل (ORB پنج‌دقیقه‌ای، کندل ۱ دقیقه، استاپ طرف مقابل ORB، حد سود ۲R، ریسک ۱٪):**

| پا / ورود | سطح | IS خالص | OOS خالص ۰٫۰۵٪ | معامله OOS | PF OOS | WR OOS ٪ | گیت |
|---|---|---|---|---|---|---|---|
| SPX touch | ۰ — pure | −۵.۷۰٪ | −۱.۱۴٪ | ۶۷۱ | ۰.۹۵ | ۳۶.۸۱ | FP |
| SPX touch | ۱ — add_c2 | ۰.۵۸٪ | ۲.۲۱٪ | ۶۲۰ | ۱.۰۸ | ۴۰.۹۷ | FP |
| SPX touch | ۳ — stack3 | ۱.۳۷٪ | ۲.۰۶٪ | ۶۱۷ | ۱.۰۸ | ۴۰.۵۲ | FP |
| SPX touch | ۴ — stack4 | ۱.۳۶٪ | ۲.۶۲٪ | ۶۱۶ | ۱.۱۰ | ۴۱.۰۷ | FP |
| SPX touch | ۵ — stack5 | ۰.۶۸٪ | ۰.۰۲٪ | ۵۵۰ | ۰.۹۹ | ۳۹.۴۵ | FP |
| SPX close | ۰ — pure | −۴.۲۵٪ | ۰.۰۸٪ | ۶۴۳ | ۰.۹۹ | ۳۷.۴۸ | FP |
| SPX close | ۱ — add_c2 | −۰.۵۷٪ | −۰.۹۲٪ | ۵۹۰ | ۰.۹۴ | ۳۷.۲۹ | FP |
| SPX close | ۳ — stack3 | −۰.۴۷٪ | −۰.۸۶٪ | ۵۸۹ | ۰.۹۵ | ۳۷.۳۵ | FP |
| SPX close | ۴ — stack4 | −۰.۴۳٪ | −۱.۰۲٪ | ۵۸۹ | ۰.۹۴ | ۳۷.۱۸ | FP |
| SPX close | ۵ — stack5 | −۰.۰۳٪ | ۰.۱۶٪ | ۵۴۱ | ۱.۰۰ | ۳۹.۷۴ | FP |
| NDX touch | ۰ — pure | −۲.۰۹٪ | ۱.۴۳٪ | ۶۴۶ | ۱.۰۵ | ۳۸.۰۸ | FP |
| NDX touch | ۱ — add_c2 | ۴.۷۲٪ | ۳.۵۷٪ | ۶۲۰ | ۱.۱۵ | ۴۱.۱۳ | FP |
| NDX touch | ۳ — stack3 | ۲.۹۶٪ | ۳.۱۴٪ | ۶۱۸ | ۱.۱۲ | ۴۰.۷۸ | FP |
| NDX touch | ۴ — stack4 | ۳.۳۹٪ | ۳.۱۱٪ | ۶۱۶ | ۱.۱۲ | ۴۰.۷۵ | FP |
| NDX touch | ۵ — stack5 | ۳.۹۹٪ | ۰.۸۴٪ | ۵۵۰ | ۱.۰۵ | ۴۲.۵۵ | FP |
| NDX close | ۰ — pure | ۰.۲۲٪ | ۱.۵۵٪ | ۶۱۹ | ۱.۰۶ | ۳۹.۱۰ | FP |
| NDX close | ۱ — add_c2 | ۲.۹۶٪ | ۰.۸۵٪ | ۵۹۰ | ۱.۰۳ | ۳۹.۶۶ | FP |
| NDX close | ۳ — stack3 | ۳.۳۰٪ | ۰.۷۴٪ | ۵۸۹ | ۱.۰۳ | ۳۹.۵۶ | FP |
| NDX close | ۴ — stack4 | ۳.۴۰٪ | ۰.۸۰٪ | ۵۸۸ | ۱.۰۳ | ۳۹.۶۳ | FP |
| NDX close | ۵ — stack5 | ۳.۶۵٪ | ۱.۳۲٪ | ۵۴۱ | ۱.۰۸ | ۴۳.۰۷ | FP |

**۱۱ نماد با ریسک ۰٫۰۵٪ (ORB خالص، استک کامل، و کانفیگ انتخابی IS):**

| نماد | ORB خالص OOS | استک OOS | انتخابی IS → OOS | گیت انتخابی |
|---|---|---|---|---|
| XAUUSD | −۱.۱۳٪ / ۶۷۹ | ۰.۰۱٪ / ۱۰۶ | ۲.۶۸٪ → ۰.۶۴٪ / ۱۶۸ | FPO |
| NDXUSD | ۱.۴۳٪ / ۶۴۶ | ۰.۸۴٪ / ۵۵۰ | ۱۳.۷۴٪ → ۶.۵۹٪ / ۶۵۱ | PROMISING |
| DJIUSD | ۰.۵۸٪ / ۶۳۲ | ۰.۲۰٪ / ۹۴ | ۶.۸۴٪ → ۳.۱۱٪ / ۲۵۷ | PROMISING |
| SPXUSD | −۱.۱۴٪ / ۶۷۱ | ۰.۰۲٪ / ۵۵۰ | ۱۴.۵۹٪ → ۴.۴۵٪ / ۹۰۴ | FP |
| DAXEUR | ۰.۹۶٪ / ۶۶۰ | ۱.۶۷٪ / ۱۲۳ | ۱۳.۲۳٪ → ۵.۶۵٪ / ۲۳۵ | ROBUST |
| EURUSD | −۱۴.۶۲٪ / ۷۲۱ | −۰.۹۰٪ / ۱۰۹ | ۰.۸۰٪ → −۰.۷۴٪ / ۵۴ | FPO |
| XAGUSD | −۱۴.۰۷٪ / ۶۹۹ | ۰.۵۴٪ / ۱۰۳ | ۰.۴۹٪ → −۰.۰۶٪ / ۵۸ | FPO |
| BRNUSD | −۱۲.۶۲٪ / ۷۱۳ | −۰.۴۲٪ / ۸۸ | ۳.۶۲٪ → ۰.۸۰٪ / ۲۱۱ | FPO |
| ETHUSD | −۵.۱۸٪ / ۹۸۹ | ۱.۹۳٪ / ۱۲۷ | ۲.۷۶٪ → ۰.۸۲٪ / ۶۴ | ROBUST |
| LTCUSD | −۲۰.۵۴٪ / ۱۰۱۷ | ۰.۲۹٪ / ۱۰۷ | ۳.۷۰٪ → ۰.۵۴٪ / ۹۰ | ROBUST |
| DSHUSD | −۱۵.۳۲٪ / ۸۴۱ | −۰.۹۸٪ / ۱۲۴ | ۶.۱۹٪ → −۲.۰۹٪ / ۹۶ | FP |

**طلا (XAUUSD):** کانفیگ انتخابی IS در گرید تک‌نمادی: `W15/tf5/touch/mid=off/trend=ema20_5m/three=off/regime=on/orb/trail1r/no` با ۱۶۸ معاملهٔ OOS، نرخ برد ۵۰.۶۰٪، PF ۱.۲۱، OOS ۰.۶۴٪ (ریسک ۰٫۰۵٪)، گیت FAIL_PROP_OOS. جدول کامل سطوح طلا و استک سه‌پایه در بخش ۵ گزارش است.

**حکم:** ایدهٔ ریل آزمون‌پذیر است و بعضی جعبه‌ها ارزش اضافه می‌کنند، اما روی این داده و مدل هزینه، استک ۵ از ۵ ORB را به یک لبهٔ پرتفویی پایدار تبدیل نمی‌کند. جمع کانفیگ‌های انتخابی IS در OOS: تک‌نمادی ۳۸۴.۴۵R با ۲۷۸۸ معامله (PF ۱.۲۹) و جفت ۲۸۹.۰۳R با ۱۲۸۵ معامله (PF ۱.۵۴). هر ردیفی که ROBUST شده باید با احتیاط نمونهٔ کم OOS و جست‌وجوی بزرگ گرید خوانده شود.

**نامطمئن‌ها:** ریل هیچ عددی نمی‌دهد؛ همهٔ آستانه‌ها انتخاب من است. دادهٔ فیوچرز SPX/NQ نداریم (CFD/اسپات دوکاس‌کپی)؛ «روند صعودی SPX» سه خوانش دارد؛ ترتیب داخل کندل معلوم نیست (استاپ بر تساوی برنده است)؛ ستون سود ۱٪ به‌خاطر مرکب‌شدن، فقط برای مقایسه است و ستون ۰٫۰۵٪ و PF/WR/DD خوانش اصلی‌اند.

