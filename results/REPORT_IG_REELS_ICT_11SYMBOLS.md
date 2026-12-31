# Instagram reels batch 2 — five ICT / gold reels, 11 symbols, 5 years

Buffy's test of five Instagram reels Arian sent after the ORB study: four ICT reels from **@fxsami_trades** and one gold reel from **@arfandfx**. Every caption is Persian and gives no numeric rules; this report reads each reel frame by frame, codes one explicit version (labelled Buffy's version), tests all variants on the repo data, and gives a verdict for each reel and a final ranking.

- Data: Dukascopy 1-minute bid OHLC, 2021-01-01..2025-12-30, 11 symbols (XAUUSD, XAGUSD, NDXUSD, SPXUSD, DJIUSD, DAXEUR, DSHUSD, EURUSD, ETHUSD, LTCUSD, BRNUSD); reel 4 on the 3 US indices, reel 5 on gold and silver.
- Clock: America/New_York (DST aware) unless a reel uses its own clock (reel 5: Asia/Tehran).
- Costs: repo convention — spread per round trip, 4.20 USD/lot round-trip commission on FX/metals, zero on indices/oil/crypto, 0.015%/night swap, leverage cap 100x (10x crypto). Every number is **after costs**.
- Split: IS 2021-01-01..2024-06-30 (selection only), OOS 2024-07-01..2025-12-30 (read once). Walk-forward 4 folds, Monte Carlo bootstrap 1000 paths (P12 = P(max DD >= 12%)), prop checks at 0.05% and 1% risk.
- Gates: ROBUST / PROMISING / WEAK / FAIL_PROP_OOS / FAIL_PROP — same rules as the earlier reports (IS: >=30 trades, net > 0, 5% daily / 12% total DD prop pass; ROBUST also needs OOS >= 30 trades, OOS net > 0 and prop pass, >=3/4 WF folds, >=60% positive neighbours, MC P12 <= 0.50).
- R clipped to +/-8; 1% risk is compounded per trade (comparison column), 0.05% is the prop-style column. A row that loses too much at 1% risk shows -100% there; read the 0.05% column, PF, WR and DD.

## 0. Answer in one page

| Reel | Handle | Idea | Symbols | Grid rows | ROBUST | PROMISING | Selected rows with OOS > 0 | Pooled OOS (selected) | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| ICT = time time time (121 s) | @fxsami_trades | ICT time cycles (Enigma counts) | 11 | 9504 | 0 | 0 | 1/11 | -0.161R x 17832 tr, PF 0.69 | no edge (costs) |
| ICT time + price = surprise (178 s) | @fxsami_trades | PO3 + Quarterly Theory | 11 | 17820 | 0 | 22 | 2/11 | 0.090R x 3375 tr, PF 1.22 | see section 2 |
| ICT 2022 setup (176 s) | @fxsami_trades | ICT 2022 model (CISD, FVG/IFVG) | 11 | 28512 | 57 | 107 | 9/11 | 0.597R x 2997 tr, PF 2.06 | see section 3 |
| RTH ORG (RTH Open Range Gap) - ICT Price & Time Theory (162 s) | @fxsami_trades | RTH Open Range Gap (RTH ORG) | 3 | 144 | 0 | 0 | 2/3 | 0.027R x 2416 tr, PF 1.05 | no robust edge |
| Gold chart: S / alpha / beta / gamma levels (149 s) | @arfandfx (MohammadReza Arfand) | Arfand gold S/alpha/beta/gamma | 2 | 864 | 0 | 0 | 1/2 | -0.303R x 673 tr, PF 0.61 | see section 5 |

Pooled OOS = every trade of the IS-selected rows of that reel in the holdout, R units (no compounding). Grid ROBUST / PROMISING columns count grid rows, not selected rows.

**Ranking of the five (details and reasons in the ranking section):**

1. ICT 2022 setup (176 s) (@fxsami_trades) — selected ROBUST 2, PROMISING 2, pooled OOS mean 0.364R, PF 1.58, OOS-positive selected rows 9/11
2. RTH ORG (RTH Open Range Gap) - ICT Price & Time Theory (162 s) (@fxsami_trades) — selected ROBUST 0, PROMISING 0, pooled OOS mean 0.063R, PF 1.11, OOS-positive selected rows 2/3
3. ICT time + price = surprise (178 s) (@fxsami_trades) — selected ROBUST 0, PROMISING 0, pooled OOS mean -0.134R, PF 0.71, OOS-positive selected rows 2/11
4. ICT = time time time (121 s) (@fxsami_trades) — selected ROBUST 0, PROMISING 0, pooled OOS mean -0.172R, PF 0.66, OOS-positive selected rows 1/11
5. Gold chart: S / alpha / beta / gamma levels (149 s) (@arfandfx (MohammadReza Arfand)) — selected ROBUST 0, PROMISING 0, pooled OOS mean -0.249R, PF 0.60, OOS-positive selected rows 1/2

## 1. ICT = time time time (121 s) — @fxsami_trades (instagram.com/reel/DgayyGDMtZ6)

Caption: «آی سی تی = تایم تایم تایم» (ICT = time, time, time)

### What the reel shows (frames, in order)

| # | Frame | What it means |
|---|---|---|
| 1 | Talk on ICT time cycles; the day is divided into fixed time cycles. | Time itself is the setup clock. |
| 2 | Enigma counts: 3, 5, 8, 10 and 13, 26 candles. | Cycle lengths in candles: 3/5/8/10/13/26. |
| 3 | Time symmetry on the chart: cycles mirror each other. | Same length cycles repeat; a cycle's open/close should echo the earlier cycle. |

### What is not defined — and how it is coded (Buffy's version)

**Not in the reel:** No entry, stop, target or bias rule. No anchor time. No symbol or timeframe. The reel is a talk about time cycles; it is not a codable system.

**Not codable:** Time symmetry and ICT narrative (dealing ranges, 'time and price') are not quantified in the reel; only the cycle lengths are codable.

| Item | Buffy's version |
|---|---|
| Cycle | N candles of tf minutes, N in {3, 5, 8, 10, 13, 26}, tf in {1, 5}; cycles tile the New York day from an anchor (00:00 or 09:30 ET). One trade per day: the first cycle from the anchor that triggers; the rest of the day's cycles are not traded. |
| Opening range | High/low of the first tf candle (first tf minutes) of each cycle. |
| Direction bias | At the cycle start: last completed 1m close above/below the session VWAP since 00:00 ET (vwap), or last completed H1 close vs H1 EMA50 (h1), or off (both directions, first break wins). |
| Entry | touch = stop order at the cycle opening-range high/low, spread adjusted (fill max(level, bar open)); close = tf bar closes beyond the level, entry at the next 1m open. |
| Stop | opposite side of the opening range (ext), or half the fill-to-opposite-side distance (half). |
| Target | 1R, 2R, or the previous cycle's extreme in the trade direction (prev_ext, fallback 2R). |
| Exit | flat at the cycle end (first bar of the next cycle); one trade per day. |

Grid: 6 cycle lengths x 2 tf x 2 anchors x 3 biases x 2 entries x 2 stops x 3 targets = 864 rows per symbol, 11 symbols (9,504 rows).

### Results — IS-selected row per symbol (chosen on IS only, read once on OOS)

| Symbol | Config | IS tr | IS net 0.05% | IS PF | IS WR % | OOS tr | OOS net 0.05% | OOS net 1% | OOS PF | OOS WR % | Avg daily $ OOS | OOS DD 0.05% | OOS DD 1% | WF | MC P12 | nb+ % | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NDXUSD | N=8 tf=1 09:30 bias=h1 close stop=ext tgt=2r | 1082 | -1.14 | 0.95 | 47.9 | 469 | -1.75 | -31.45 | 0.80 | 44.8 | -0.32 | 2.29 | 38.19 | 0 |  | 8 | FAIL_PROP |
| DJIUSD | N=10 tf=1 09:30 bias=h1 close stop=ext tgt=prev_ext | 1082 | -3.46 | 0.85 | 45.7 | 469 | -1.52 | -27.85 | 0.83 | 46.3 | -0.28 | 1.69 | 30.29 | 0 |  | 0 | FAIL_PROP |
| SPXUSD | N=13 tf=5 09:30 bias=h1 close stop=ext tgt=prev_ext | 1078 | -4.81 | 0.81 | 44.1 | 468 | -4.05 | -57.41 | 0.69 | 41.5 | -0.74 | 4.10 | 57.84 | 0 |  | 0 | FAIL_PROP |
| DAXEUR | N=13 tf=5 09:30 bias=vwap touch stop=ext tgt=prev_ext | 1083 | -0.90 | 0.96 | 41.9 | 469 | 0.20 | 0.35 | 1.00 | 43.3 | 0.04 | 2.40 | 39.11 | 2 |  | 31 | FAIL_PROP |
| EURUSD | N=10 tf=5 09:30 bias=off close stop=ext tgt=2r | 1092 | -15.29 | 0.52 | 35.1 | 470 | -7.97 | -81.59 | 0.48 | 31.5 | -1.45 | 7.97 | 81.60 | 0 |  | 0 | FAIL_PROP |
| XAUUSD | N=13 tf=5 09:30 bias=off close stop=ext tgt=2r | 1082 | -7.76 | 0.70 | 40.9 | 469 | -3.45 | -51.69 | 0.69 | 39.2 | -0.63 | 3.71 | 54.18 | 0 |  | 0 | FAIL_PROP |
| XAGUSD | N=3 tf=5 09:30 bias=off close stop=ext tgt=1r | 1082 | -24.57 | 0.07 | 16.0 | 469 | -7.85 | -80.73 | 0.13 | 22.0 | -1.43 | 7.91 | 80.96 | 0 |  | 0 | FAIL_PROP |
| BRNUSD | N=8 tf=5 09:30 bias=off close stop=ext tgt=prev_ext | 1082 | -5.96 | 0.74 | 44.3 | 469 | -7.64 | -80.11 | 0.47 | 34.5 | -1.39 | 7.64 | 80.11 | 0 |  | 0 | FAIL_PROP |
| ETHUSD | N=26 tf=5 09:30 bias=vwap close stop=ext tgt=2r | 1274 | -7.44 | 0.87 | 39.6 | 547 | -1.06 | -22.69 | 0.92 | 40.2 | -0.19 | 1.94 | 33.48 | 0 |  | 0 | FAIL_PROP |
| LTCUSD | N=8 tf=5 09:30 bias=h1 close stop=ext tgt=prev_ext | 1274 | -7.93 | 0.78 | 42.4 | 547 | -4.27 | -59.35 | 0.68 | 42.6 | -0.78 | 4.47 | 61.01 | 0 |  | 0 | FAIL_PROP |
| DSHUSD | N=3 tf=5 09:30 bias=h1 close stop=ext tgt=1r | 1272 | -11.76 | 0.60 | 39.9 | 503 | -5.34 | -67.08 | 0.32 | 33.0 | -0.98 | 5.59 | 68.74 | 0 |  | 0 | FAIL_PROP |

`reel_default` rows (the fixed default config of this reel, not selected on IS):

| Symbol | IS tr | IS net 0.05% | IS PF | OOS tr | OOS net 0.05% | OOS net 1% | OOS PF | OOS WR % | OOS DD 0.05% | WF | nb+ % | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NDXUSD | 1084 | -8.06 | 0.75 | 469 | -3.35 | -50.52 | 0.70 | 40.7 | 3.40 | 0 | 8 | FAIL_PROP |
| DJIUSD | 1084 | -15.62 | 0.60 | 469 | -3.02 | -47.26 | 0.73 | 42.2 | 3.19 | 0 | 0 | FAIL_PROP |
| SPXUSD | 1083 | -15.14 | 0.45 | 469 | -5.54 | -68.72 | 0.50 | 38.2 | 5.83 | 0 | 0 | FAIL_PROP |
| DAXEUR | 1083 | -19.81 | 0.48 | 469 | -4.64 | -62.51 | 0.66 | 39.4 | 5.15 | 0 | 0 | FAIL_PROP |
| EURUSD | 1092 | -46.74 | 0.14 | 470 | -27.86 | -99.87 | 0.05 | 18.1 | 27.86 | 0 | 0 | FAIL_PROP |
| XAUUSD | 1084 | -23.09 | 0.37 | 469 | -5.11 | -66.05 | 0.60 | 40.3 | 5.32 | 0 | 0 | FAIL_PROP |
| XAGUSD | 1084 | -55.20 | 0.12 | 468 | -24.72 | -99.69 | 0.10 | 19.2 | 24.86 | 0 | 0 | FAIL_PROP |
| BRNUSD | 1083 | -32.05 | 0.25 | 470 | -23.40 | -99.55 | 0.13 | 21.1 | 23.44 | 0 | 0 | FAIL_PROP |
| ETHUSD | 1275 | -48.37 | 0.41 | 548 | -16.74 | -97.65 | 0.32 | 30.7 | 16.74 | 0 | 0 | FAIL_PROP |
| LTCUSD | 1276 | -36.63 | 0.50 | 548 | -23.86 | -99.60 | 0.09 | 18.2 | 23.86 | 0 | 0 | FAIL_PROP |
| DSHUSD | 1273 | -35.61 | 0.85 | 503 | -23.88 | -99.62 | 0.12 | 25.2 | 24.09 | 0 | 0 | FAIL_PROP |

### Grid and gates per symbol (all rows after costs)

| Symbol | Rows | IS-valid | OOS > 0 | IS>0 & OOS>0 & >=30 tr | ROBUST | PROMISING | WEAK | FAIL_PROP_OOS | FAIL_PROP | FAIL_IS |
|---|---|---|---|---|---|---|---|---|---|---|
| NDXUSD | 864 | 0 | 41 | 0 | 0 | 0 | 0 | 0 | 864 | 0 |
| DJIUSD | 864 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 864 | 0 |
| SPXUSD | 864 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 864 | 0 |
| DAXEUR | 864 | 0 | 20 | 0 | 0 | 0 | 0 | 0 | 864 | 0 |
| EURUSD | 864 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 864 | 0 |
| XAUUSD | 864 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 864 | 0 |
| XAGUSD | 864 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 864 | 0 |
| BRNUSD | 864 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 864 | 0 |
| ETHUSD | 864 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 864 | 0 |
| LTCUSD | 864 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 864 | 0 |
| DSHUSD | 864 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 864 | 0 |

### Verdict

**Selected rows:** FAIL_PROP 11. IS-selected rows that are OOS-positive: 1/11.

**Pooled IS-selected trades:** IS mean -0.157R (12483 tr, PF 0.70); OOS mean -0.172R (5349 tr, PF 0.66, WR 38.0%).

**Reading:** a cycle here is 3 to 130 minutes long and its opening range is often one or a few 1m bars. The stop is the opposite side of that range, so R is tiny and the spread is a large part of R. The grid shows this plainly: most rows lose in IS and the few that pass IS do not carry over to OOS. The time-cycle idea of the reel is not a tradable edge after costs in this form; the cycle lengths and anchors are Buffy's choice, so this verdict is about this formalization, not about ICT time theory.

## 2. ICT time + price = surprise (178 s) — @fxsami_trades (instagram.com/reel/DhIgw7QtNRB)

Caption: «آی سی تی تایم + پرایس = سوپرایز» (ICT time + price = surprise)

### What the reel shows (frames, in order)

| # | Frame | What it means |
|---|---|---|
| 1 | ICT Power of 3 (PO3) plus Quarterly Theory: the day is split into quarters (New York time): Q1 18:00-00:00, Q2 00:00-06:00, Q3 06:00-12:00, Q4 12:00-18:00. | Every quarter has a role: accumulation -> manipulation -> distribution. |
| 2 | PO3 accumulation, manipulation, distribution. | One quarter builds the range, the next sweeps it, the next distributes away. |
| 3 | SMT between quarters (one market sweeps, the other does not). | Cross-market divergence between quarters; not quantified in the reel. |
| 4 | Trade example: short on the break of the Q2 low; targets at the 06:00, 07:30, 09:00 and 10:30 lines. | The 06:00 / 07:30 / 09:00 / 10:30 lines are TIME lines: Q3 start, its midpoint and quarter marks - not price targets. |

### What is not defined — and how it is coded (Buffy's version)

**Not in the reel:** No stop, no position size, no rule for which level is swept, no rule for the entry trigger. The targets in the example are time lines, so price targets below are Buffy's version.

**Not codable:** SMT between quarters and the 'accumulation / manipulation / distribution' labels are not quantified in the reel; the 06:00-10:30 'targets' are times, not prices.

| Item | Buffy's version |
|---|---|
| Quarters | Q1 18:00-24:00, Q2 00:00-06:00, Q3 06:00-12:00, Q4 12:00-18:00 New York time, all four tested as the trading quarter. |
| Quarter frame | Previous quarter's high/low/open/mid in the time sequence Q2(d) -> Q3(d) -> Q4(d) -> Q1(d) -> Q2(d+1). |
| Manipulation / entry | sweep_close = first tf block that sweeps the previous quarter high (high > prev high, close < prev high) -> short, or sweeps the low (low < prev low, close > prev low) -> long; entry at the next 1m open. sweep_break = same sweep, then entry on the first tf close beyond the quarter open in the trade direction. break_first = first tf close beyond the previous quarter high/low, no sweep (the 'break-first' reading). |
| Stop | sweep extreme (sweep), the quarter open (q_open), or the previous quarter mid (prev_mid). |
| Target | opposite previous-quarter extreme (opp_ext), previous quarter open (prev_open), or 1R / 2R / 3R (fallback 2R when the level is not beyond entry). |
| Exit | flat at the quarter end (first bar of the next quarter); one trade per quarter; long, short and both tested (dir). |

Grid: 4 quarters x 3 tf x 3 entry readings x 3 stops x 5 targets x 3 directions = 1,620 rows per symbol, 11 symbols (17,820 rows).

### Results — IS-selected row per symbol (chosen on IS only, read once on OOS)

| Symbol | Config | IS tr | IS net 0.05% | IS PF | IS WR % | OOS tr | OOS net 0.05% | OOS net 1% | OOS PF | OOS WR % | Avg daily $ OOS | OOS DD 0.05% | OOS DD 1% | WF | MC P12 | nb+ % | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NDXUSD | Q3 tf=15 sweep_break stop=sweep tgt=prev_open dir=long | 341 | 2.25 | 1.31 | 54.8 | 129 | -0.39 | -8.11 | 0.86 | 48.1 | -0.07 | 0.74 | 14.10 | 3 |  | 47 | FAIL_PROP_OOS |
| DJIUSD | Q2 tf=15 sweep_break stop=sweep tgt=3r dir=long | 254 | 0.84 | 1.12 | 46.1 | 108 | -1.21 | -22.21 | 0.64 | 35.2 | -0.22 | 1.52 | 26.83 | 3 |  | 7 | FAIL_PROP_OOS |
| SPXUSD | Q4 tf=1 break_first stop=sweep tgt=3r dir=long | 417 | 1.42 | 1.21 | 51.6 | 189 | -0.72 | -13.98 | 0.79 | 44.4 | -0.13 | 1.06 | 19.51 | 3 |  | 7 | FAIL_PROP_OOS |
| DAXEUR | Q3 tf=1 sweep_break stop=prev_mid tgt=3r dir=long | 35 | 0.54 | 1.55 | 48.6 | 14 | -0.40 | -7.86 | 0.30 | 21.4 | -0.07 | 0.40 | 7.86 | 4 |  | 20 | FAIL_PROP_OOS |
| EURUSD | Q3 tf=15 sweep_break stop=prev_mid tgt=1r dir=short | 95 | -1.26 | 0.61 | 50.5 | 35 | -0.89 | -16.56 | 0.37 | 42.9 | -0.16 | 1.07 | 19.57 | 2 |  | 0 | FAIL_PROP |
| XAUUSD | Q4 tf=1 break_first stop=sweep tgt=3r dir=long | 206 | 0.00 | 0.99 | 43.7 | 121 | 0.22 | 4.27 | 1.16 | 51.2 | 0.04 | 0.29 | 5.61 | 3 |  | 67 | FAIL_PROP |
| XAGUSD | Q4 tf=15 sweep_break stop=sweep tgt=prev_open dir=long | 94 | -1.10 | 0.54 | 31.9 | 44 | -0.48 | -9.36 | 0.50 | 36.4 | -0.09 | 0.68 | 12.85 | 1 |  | 0 | FAIL_PROP |
| BRNUSD | Q1 tf=15 sweep_break stop=sweep tgt=opp_ext dir=long | 82 | 0.10 | 1.04 | 42.7 | 32 | -0.70 | -13.21 | 0.35 | 31.2 | -0.13 | 0.78 | 14.54 | 2 |  | 0 | FAIL_PROP_OOS |
| ETHUSD | Q4 tf=5 break_first stop=sweep tgt=3r dir=long | 511 | 0.34 | 1.02 | 41.9 | 212 | -1.53 | -27.18 | 0.65 | 39.2 | -0.28 | 1.54 | 27.30 | 1 |  | 7 | FAIL_PROP |
| LTCUSD | Q1 tf=1 sweep_break stop=prev_mid tgt=1r dir=short | 42 | 0.58 | 1.52 | 59.5 | 6 | 0.32 | 6.17 | 2.32 | 66.7 | 0.06 | 0.16 | 3.20 | 2 | 0.10 | 53 | WEAK |
| DSHUSD | Q1 tf=15 sweep_break stop=sweep tgt=1r dir=short | 299 | 19.82 | 7.71 | 59.9 | 109 | -0.90 | -16.98 | 0.69 | 48.6 | -0.16 | 1.18 | 21.43 | 4 |  | 13 | FAIL_PROP_OOS |

`reel_default` rows (the fixed default config of this reel, not selected on IS):

| Symbol | IS tr | IS net 0.05% | IS PF | OOS tr | OOS net 0.05% | OOS net 1% | OOS PF | OOS WR % | OOS DD 0.05% | WF | nb+ % | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NDXUSD | 757 | -11.62 | 0.67 | 308 | -4.03 | -57.49 | 0.65 | 33.8 | 4.38 | 0 | 0 | FAIL_PROP |
| DJIUSD | 778 | -22.75 | 0.45 | 328 | -10.10 | -88.86 | 0.38 | 34.1 | 10.21 | 0 | 0 | FAIL_PROP |
| SPXUSD | 759 | -25.34 | 0.50 | 325 | -12.96 | -94.20 | 0.39 | 29.8 | 12.98 | 0 | 0 | FAIL_PROP |
| DAXEUR | 824 | -11.83 | 0.61 | 343 | -6.08 | -72.58 | 0.57 | 29.2 | 6.49 | 0 | 7 | FAIL_PROP |
| EURUSD | 833 | -36.74 | 0.25 | 352 | -15.26 | -96.63 | 0.33 | 35.2 | 15.37 | 0 | 0 | FAIL_PROP |
| XAUUSD | 763 | -26.61 | 0.33 | 320 | -7.23 | -78.47 | 0.46 | 29.4 | 7.23 | 0 | 0 | FAIL_PROP |
| XAGUSD | 756 | -56.35 | 0.13 | 316 | -22.20 | -99.41 | 0.17 | 25.6 | 22.33 | 0 | 0 | FAIL_PROP |
| BRNUSD | 811 | -26.03 | 0.41 | 350 | -15.74 | -96.99 | 0.36 | 33.7 | 15.87 | 0 | 0 | FAIL_PROP |
| ETHUSD | 825 | -20.68 | 0.65 | 357 | -6.94 | -77.27 | 0.56 | 34.5 | 7.02 | 0 | 7 | FAIL_PROP |
| LTCUSD | 662 | -9.29 | 0.76 | 313 | -4.86 | -64.19 | 0.60 | 29.4 | 5.19 | 0 | 0 | FAIL_PROP |
| DSHUSD | 884 | 3.24 | 1.08 | 330 | -6.32 | -74.62 | 0.54 | 36.4 | 6.76 | 4 | 0 | FAIL_PROP |

### Grid and gates per symbol (all rows after costs)

| Symbol | Rows | IS-valid | OOS > 0 | IS>0 & OOS>0 & >=30 tr | ROBUST | PROMISING | WEAK | FAIL_PROP_OOS | FAIL_PROP | FAIL_IS |
|---|---|---|---|---|---|---|---|---|---|---|
| NDXUSD | 1620 | 30 | 244 | 5 | 0 | 2 | 3 | 25 | 1590 | 0 |
| DJIUSD | 1620 | 3 | 130 | 0 | 0 | 0 | 0 | 3 | 1617 | 0 |
| SPXUSD | 1620 | 56 | 140 | 1 | 0 | 1 | 0 | 55 | 1564 | 0 |
| DAXEUR | 1620 | 29 | 375 | 19 | 0 | 19 | 2 | 8 | 1591 | 0 |
| EURUSD | 1620 | 0 | 5 | 0 | 0 | 0 | 0 | 0 | 1620 | 0 |
| XAUUSD | 1620 | 0 | 247 | 0 | 0 | 0 | 0 | 0 | 1620 | 0 |
| XAGUSD | 1620 | 0 | 33 | 0 | 0 | 0 | 0 | 0 | 1620 | 0 |
| BRNUSD | 1620 | 1 | 24 | 0 | 0 | 0 | 0 | 1 | 1619 | 0 |
| ETHUSD | 1620 | 0 | 210 | 0 | 0 | 0 | 0 | 0 | 1620 | 0 |
| LTCUSD | 1620 | 6 | 175 | 0 | 0 | 0 | 4 | 2 | 1614 | 0 |
| DSHUSD | 1620 | 1 | 83 | 0 | 0 | 0 | 0 | 1 | 1619 | 0 |

### Verdict

**Selected rows:** FAIL_PROP 4, FAIL_PROP_OOS 6, WEAK 1. IS-selected rows that are OOS-positive: 2/11.

**Pooled IS-selected trades:** IS mean 0.184R (2376 tr, PF 1.46); OOS mean -0.134R (999 tr, PF 0.71, WR 42.8%).

**Reading:** sweeping the previous quarter's high/low and entering on the reclaim is a clean, codable idea. The question is only whether the quarter frame is a real liquidity pool after costs. The selected rows and the pooled OOS above answer it; the sweep-first and break-first readings are both in the grid (mode column), and long / short are separated (dir column) so the example's short side can be read alone.

## 3. ICT 2022 setup (176 s) — @fxsami_trades (instagram.com/reel/Dg2d0hVNem5)

Caption: «ستاپ ۲۰۲۲ آی سی تی» (ICT 2022 setup)

### What the reel shows (frames, in order)

| # | Frame | What it means |
|---|---|---|
| 1 | Step 1: liquidity map and direction bias on Daily and H4. | Higher-timeframe bias and a list of liquidity pools first. |
| 2 | Step 2: liquidity hunt on H1 and 15m. | Price sweeps a pool inside the killzone; the sweep is not the entry. |
| 3 | Step 3: entry confirmation on 5m / 3m / 1m: MSS or CISD plus FVG or IFVG, with SMT. | Two confirmation choices (MSS or CISD), two zone choices (FVG or inverted FVG). |

### What is not defined — and how it is coded (Buffy's version)

**Not in the reel:** No numbers for the bias, the killzone, the FVG / IFVG selection, the stop or the targets. H4 bias is not available on the repo data and is dropped; the model is built on the existing ICT 2024 NY engine (results/REPORT_ICT2024_NY_MODEL_11SYMBOLS.md).

**Not codable:** SMT (cross-market divergence) is not in the reel's numeric rules and is not coded; H4 bias and '3m' tf are not available on the repo series (1m and 5m are tested).

| Item | Buffy's version |
|---|---|
| Killzones | ny_am 08:30-11:00 ET (default), flat 16:00 ET; london 02:00-05:00 ET, flat 11:00 ET. |
| Bias | daily = previous completed UTC daily candle direction AND killzone open on the discount/premium side of the 5-day range (same as the ICT 2024 engine); ema50_h1 = last completed H1 close vs H1 EMA50; off = both directions. H4 bias is not coded (no H4 series in the repo data set). |
| Liquidity (sweep level) | asian session high/low (00:00-08:00 ET), previous UTC day high/low, previous NY session (08:30-16:00 ET) high/low. |
| Sweep | first killzone tf bar with low < level and close > level (long setup), or high > level and close < level (short setup); one setup per day. |
| Confirmation | mss = first close beyond the most recent opposing tf swing; mss_disp = same with body >= 1.5 x average body of the previous 14 bars; cisd = close beyond the open of the first candle of the most recent opposing close-run at/before the sweep bar. |
| Entry | limit = limit at the far edge of the first FVG of the sweep-to-confirmation leg (fvg); ifvg = the most recent opposing FVG in the 12 bars before confirmation whose edge price closed back through; none = 50% of the leg. Cancel if the sweep extreme is taken or after 10 signal bars. market = entry at the open of the next signal bar after confirmation. |
| Stop / targets | stop = sweep extreme -/+ 0.10 x ATR(14) of the signal tf; targets: nearest pool among asian / prev day / prev NY, else 3R (pool_else_3r); fixed 2R; fixed 3R; half at 1R + breakeven + runner to pool (else 3R). |
| Signal tf | 1m and 5m. |

Grid: 2 killzones x 3 levels x 2 tf x 3 confirmations x 3 zone choices x 2 entries x 4 targets x 3 biases = 2,592 rows per symbol, 11 symbols (28,512 rows).

### Results — IS-selected row per symbol (chosen on IS only, read once on OOS)

| Symbol | Config | IS tr | IS net 0.05% | IS PF | IS WR % | OOS tr | OOS net 0.05% | OOS net 1% | OOS PF | OOS WR % | Avg daily $ OOS | OOS DD 0.05% | OOS DD 1% | WF | MC P12 | nb+ % | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NDXUSD | london prev_ny tf=5 cisd fvg market tgt=pool_else_3r bias=off | 244 | 7.37 | 1.75 | 52.0 | 85 | 2.78 | 70.04 | 2.25 | 51.8 | 0.51 | 0.29 | 5.70 | 3 | 0.37 | 64 | ROBUST |
| DJIUSD | london prev_ny tf=5 mss fvg market tgt=pool_else_3r bias=off | 218 | 8.65 | 2.41 | 56.4 | 77 | 1.27 | 26.71 | 1.54 | 45.5 | 0.23 | 0.78 | 14.64 | 4 | 0.29 | 43 | FAIL_PROP_OOS |
| SPXUSD | london prev_ny tf=5 cisd fvg market tgt=pool_else_3r bias=off | 233 | 5.55 | 1.67 | 48.1 | 89 | 0.42 | 6.97 | 1.11 | 42.7 | 0.08 | 0.89 | 16.70 | 4 | 0.86 | 36 | FAIL_PROP_OOS |
| DAXEUR | london prev_day tf=5 mss fvg market tgt=pool_else_3r bias=off | 293 | 9.56 | 2.47 | 60.8 | 106 | 0.73 | 14.08 | 1.23 | 46.2 | 0.13 | 0.60 | 11.43 | 4 | 0.23 | 50 | PROMISING |
| EURUSD | london prev_ny tf=5 mss_disp fvg market tgt=pool_else_3r bias=off | 277 | 6.89 | 1.99 | 61.7 | 99 | 3.42 | 92.73 | 3.00 | 71.7 | 0.62 | 0.26 | 5.09 | 4 | 0.31 | 71 | ROBUST |
| XAUUSD | london prev_ny tf=5 cisd fvg market tgt=pool_else_3r bias=off | 259 | 7.75 | 2.08 | 52.1 | 83 | 1.22 | 25.59 | 1.46 | 47.0 | 0.22 | 0.41 | 8.00 | 4 | 0.55 | 43 | PROMISING |
| XAGUSD | ny_am prev_ny tf=5 mss_disp none limit tgt=2r bias=ema50_h1 | 41 | 0.03 | 1.00 | 51.2 | 21 | -0.22 | -4.61 | 0.73 | 38.1 | -0.04 | 0.35 | 6.93 | 2 |  | 0 | FAIL_PROP_OOS |
| BRNUSD | london prev_ny tf=5 cisd none limit tgt=pool_else_3r bias=ema50_h1 | 35 | 1.67 | 2.00 | 28.6 | 16 | -0.41 | -8.25 | 0.59 | 18.8 | -0.08 | 0.79 | 14.80 | 4 |  | 14 | FAIL_PROP_OOS |
| ETHUSD | london prev_day tf=5 mss fvg market tgt=pool_else_3r bias=off | 140 | 5.31 | 2.05 | 46.4 | 55 | 1.82 | 40.61 | 1.96 | 52.7 | 0.33 | 0.52 | 10.16 | 4 | 0.60 | 64 | FAIL_PROP_OOS |
| LTCUSD | london prev_day tf=5 cisd fvg market tgt=pool_else_3r bias=off | 181 | 9.33 | 2.99 | 61.3 | 87 | 1.51 | 31.89 | 1.41 | 44.8 | 0.28 | 0.63 | 12.03 | 4 | 0.35 | 64 | FAIL_PROP_OOS |
| DSHUSD | london prev_day tf=5 cisd fvg market tgt=pool_else_3r bias=off | 271 | 16.01 | 3.38 | 53.9 | 87 | 2.25 | 52.09 | 1.57 | 44.8 | 0.41 | 0.74 | 14.15 | 4 | 0.51 | 64 | FAIL_PROP_OOS |

`reel_default` rows (the fixed default config of this reel, not selected on IS):

| Symbol | IS tr | IS net 0.05% | IS PF | OOS tr | OOS net 0.05% | OOS net 1% | OOS PF | OOS WR % | OOS DD 0.05% | WF | nb+ % | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NDXUSD | 49 | 0.27 | 1.13 | 21 | -0.48 | -9.29 | 0.48 | 19.0 | 0.50 | 3 | 7 | FAIL_PROP |
| DJIUSD | 48 | -0.95 | 0.52 | 26 | -0.51 | -9.94 | 0.50 | 30.8 | 0.82 | 3 | 14 | FAIL_PROP |
| SPXUSD | 45 | 0.87 | 1.47 | 19 | -0.08 | -1.90 | 0.88 | 26.3 | 0.38 | 2 | 36 | FAIL_PROP_OOS |
| DAXEUR | 25 | 0.26 | 1.25 | 14 | -0.14 | -3.15 | 0.74 | 21.4 | 0.38 | 2 | 14 | FAIL_PROP |
| EURUSD | 37 | -0.19 | 0.85 | 21 | -1.14 | -20.79 | 0.20 | 9.5 | 1.14 | 2 | 7 | FAIL_PROP |
| XAUUSD | 38 | 0.27 | 1.16 | 13 | -0.01 | -0.57 | 0.95 | 23.1 | 0.27 | 2 | 29 | FAIL_PROP |
| XAGUSD | 58 | -1.30 | 0.58 | 24 | -0.59 | -11.58 | 0.55 | 29.2 | 0.64 | 0 | 7 | FAIL_PROP |
| BRNUSD | 41 | 0.92 | 1.44 | 13 | -0.51 | -9.88 | 0.32 | 15.4 | 0.69 | 2 | 14 | FAIL_PROP_OOS |
| ETHUSD | 54 | -0.66 | 0.74 | 17 | -0.47 | -9.21 | 0.48 | 11.8 | 0.79 | 1 | 0 | FAIL_PROP |
| LTCUSD | 22 | 0.75 | 1.73 | 12 | -0.75 | -13.97 | 0.00 | 0.0 | 0.75 | 1 | 29 | FAIL_PROP |
| DSHUSD | 30 | -0.15 | 0.85 | 17 | 0.23 | 3.85 | 1.20 | 29.4 | 0.80 | 1 | 21 | FAIL_PROP |

### Grid and gates per symbol (all rows after costs)

| Symbol | Rows | IS-valid | OOS > 0 | IS>0 & OOS>0 & >=30 tr | ROBUST | PROMISING | WEAK | FAIL_PROP_OOS | FAIL_PROP | FAIL_IS |
|---|---|---|---|---|---|---|---|---|---|---|
| NDXUSD | 2592 | 140 | 648 | 30 | 12 | 18 | 52 | 58 | 2452 | 0 |
| DJIUSD | 2592 | 105 | 428 | 18 | 3 | 8 | 7 | 87 | 2487 | 0 |
| SPXUSD | 2592 | 191 | 484 | 30 | 9 | 18 | 32 | 132 | 2401 | 0 |
| DAXEUR | 2592 | 250 | 677 | 36 | 15 | 18 | 69 | 148 | 2342 | 0 |
| EURUSD | 2592 | 120 | 425 | 24 | 9 | 12 | 52 | 47 | 2472 | 0 |
| XAUUSD | 2592 | 177 | 676 | 21 | 6 | 12 | 35 | 124 | 2415 | 0 |
| XAGUSD | 2592 | 1 | 127 | 0 | 0 | 0 | 0 | 1 | 2591 | 0 |
| BRNUSD | 2592 | 158 | 330 | 0 | 0 | 0 | 59 | 99 | 2434 | 0 |
| ETHUSD | 2592 | 26 | 385 | 6 | 0 | 3 | 6 | 17 | 2566 | 0 |
| LTCUSD | 2592 | 269 | 594 | 30 | 0 | 12 | 92 | 165 | 2323 | 0 |
| DSHUSD | 2592 | 337 | 301 | 12 | 3 | 6 | 53 | 275 | 2255 | 0 |

### Verdict

**Selected rows:** FAIL_PROP_OOS 7, PROMISING 2, ROBUST 2. IS-selected rows that are OOS-positive: 9/11.

**Pooled IS-selected trades:** IS mean 0.683R (2192 tr, PF 2.26); OOS mean 0.364R (805 tr, PF 1.58, WR 48.9%).

**Reading:** this is the same family as the ICT 2024 NY study already in the repo. The new pieces are CISD (close beyond the open of the last opposing close-run) and IFVG (inverted FVG) as alternatives to the MSS + FVG entry, and the London killzone. This is the strongest of the five reels on this data: 2 of 11 selected rows reach ROBUST (NDXUSD, EURUSD) and the pooled OOS PF is 1.58 over 805 trades — but only 57 of 28,512 grid rows are ROBUST and the two ROBUST selected rows are single symbols, not a portfolio. Treat it as a lead to check on futures data, and compare with the ICT 2024 report.

## 4. RTH ORG (RTH Open Range Gap) - ICT Price & Time Theory (162 s) — @fxsami_trades (instagram.com/reel/DgDCnWRRdH2)

Caption: «RTH ORG (RTH Open Range Gap) — ICT Price & Time Theory»

### What the reel shows (frames, in order)

| # | Frame | What it means |
|---|---|---|
| 1 | The gap between the previous session close and the RTH open. | Previous 16:00 ET close to today's 09:30 ET open. |
| 2 | Price returns to that gap zone. | First return into the gap. |
| 3 | Fibonacci drawn on the gap. | Gap treated as a fib range (50%, 61.8% retrace of the gap). |
| 4 | Redistribution away from it. | After the return, price moves away; targets at the 50% and 0% levels of the gap. |

### What is not defined — and how it is coded (Buffy's version)

**Not in the reel:** No entry trigger, no stop distance, no direction rule after the return. Applied to the US equity indices only (SPXUSD, NDXUSD, DJIUSD), the only symbols here with an RTH 09:30-16:00 ET session.

**Not codable:** 'Redistribution' direction and the exact fib anchor (0% at which end) are not stated; both readings (fill, bounce) are tested.

| Item | Buffy's version |
|---|---|
| Gap | previous ET day's last 1m close before 16:00 ET to today's 09:30 ET open; g_hi = max, g_lo = min, G = g_hi - g_lo; gap direction gd = +1 if open > prev close else -1. |
| Fib requirement | price must reach Z = open - gd*fib*G before the trigger, fib in {0, 0.5, 0.618} ('without' and 'with' Fibonacci). |
| mode fill (redistribution toward the gap) | entry when a tf block closes beyond Z (fib=0: first close below/above the open, i.e. into the gap); entry at the next 1m open; stop = open (far side of the gap from the entry side); targets: 50% level of the gap, 0% level (prev close = full gap), 1R, 2R. |
| mode bounce (away from the gap) | after price reaches Z, the first tf block that closes back beyond the open (gap direction); entry next 1m open; stop = prev close; targets: 50% of the gap projected beyond the open, 100% projection, 1R, 2R. |
| Exit / tf | flat 15:55 ET; tf 1 and 5 minutes; one trade per day. |

Grid: 2 modes x 3 fib settings x 4 targets x 2 tf = 48 rows per symbol, 3 US indices (144 rows).

### Results — IS-selected row per symbol (chosen on IS only, read once on OOS)

| Symbol | Config | IS tr | IS net 0.05% | IS PF | IS WR % | OOS tr | OOS net 0.05% | OOS net 1% | OOS PF | OOS WR % | Avg daily $ OOS | OOS DD 0.05% | OOS DD 1% | WF | MC P12 | nb+ % | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NDXUSD | bounce fib=618 tgt=2r tf=1 | 459 | 1.18 | 1.07 | 41.4 | 175 | 0.01 | -1.17 | 0.99 | 41.1 | 0.00 | 1.07 | 19.84 | 3 |  | 43 | FAIL_PROP |
| DJIUSD | fill fib=618 tgt=2r tf=5 | 609 | -0.39 | 0.97 | 38.8 | 269 | 0.78 | 14.17 | 1.09 | 40.9 | 0.14 | 0.72 | 13.85 | 1 |  | 43 | FAIL_PROP |
| SPXUSD | fill fib=618 tgt=2r tf=1 | 631 | 0.24 | 1.00 | 41.5 | 273 | 1.45 | 30.00 | 1.14 | 42.5 | 0.27 | 0.98 | 18.38 | 2 |  | 29 | FAIL_PROP |

`reel_default` rows (the fixed default config of this reel, not selected on IS):

| Symbol | IS tr | IS net 0.05% | IS PF | OOS tr | OOS net 0.05% | OOS net 1% | OOS PF | OOS WR % | OOS DD 0.05% | WF | nb+ % | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NDXUSD | 790 | -26.07 | 0.43 | 343 | -9.36 | -87.04 | 0.52 | 23.9 | 10.00 | 0 | 0 | FAIL_PROP |
| DJIUSD | 784 | -31.30 | 0.22 | 326 | -14.53 | -96.10 | 0.35 | 22.7 | 14.69 | 0 | 0 | FAIL_PROP |
| SPXUSD | 812 | -33.67 | 0.47 | 342 | -13.33 | -94.91 | 0.37 | 24.6 | 13.62 | 0 | 0 | FAIL_PROP |

### Grid and gates per symbol (all rows after costs)

| Symbol | Rows | IS-valid | OOS > 0 | IS>0 & OOS>0 & >=30 tr | ROBUST | PROMISING | WEAK | FAIL_PROP_OOS | FAIL_PROP | FAIL_IS |
|---|---|---|---|---|---|---|---|---|---|---|
| SPXUSD | 48 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 48 | 0 |
| NDXUSD | 48 | 0 | 10 | 0 | 0 | 0 | 0 | 0 | 48 | 0 |
| DJIUSD | 48 | 0 | 6 | 0 | 0 | 0 | 0 | 0 | 48 | 0 |

### Verdict

**Selected rows:** FAIL_PROP 3. IS-selected rows that are OOS-positive: 2/3.

**Pooled IS-selected trades:** IS mean 0.012R (1699 tr, PF 1.02); OOS mean 0.063R (717 tr, PF 1.11, WR 41.6%).

**Reading:** the RTH open gap exists mechanically on the three US indices. With fib = 0 the stop at the open edge is only a few ticks from the entry, so the spread is a big part of R and the default config bleeds in both IS and OOS. Requiring a deeper gap fill (fib 50 / 618) enlarges the stop and the grid survives better, but no selected row passes the IS prop gate and the OOS edge is not consistent across the three indices. On this data the gap-return idea has no robust edge after costs.

## 5. Gold chart: S / alpha / beta / gamma levels (149 s) — @arfandfx (MohammadReza Arfand) (instagram.com/reel/DhTfqb1S7to)

Caption: Caption: full teaching and extra text are in his Telegram channel (not available to us).

### What the reel shows (frames, in order)

| # | Frame | What it means |
|---|---|---|
| 1 | Four horizontal levels labelled S, alpha, beta and gamma on a gold chart. | Four key levels: lowest S, then alpha, beta, gamma. |
| 2 | A sweep of one level ('SMT' in his words). | Price trades through one of the levels. |
| 3 | A long position with entry around 06:30 Iran time, stop below the lowest marked line, target the upper marked line. | Time 06:30 Tehran; stop under the swept low; target the next level up. |

### What is not defined — and how it is coded (Buffy's version)

**Not in the reel:** The full rules are in the author's Telegram channel, which we do not have. How the four levels are built, what the sweep is, and the entry trigger are not defined in the reel.

**Not codable:** The author's level construction, his 'SMT' meaning and his entry trigger are not in the reel. Everything above is Buffy's version and is labelled so.

| Item | Buffy's version |
|---|---|
| Symbols | XAUUSD (gold, the chart in the reel); XAGUSD as a same-metal check. |
| Time | 06:30 Asia/Tehran each day; flat at 16:00 Tehran the same day. |
| Levels | swing highs/lows on a 15m or 1H chart (swing = strictly beyond the bars on both sides, confirmed before 06:30) inside a lookback window: day_asia = yesterday 00:00 Tehran to today 06:30; day_only = yesterday 00:00 to today 00:00; 48h = 48 hours before 06:30. The two most recent swing lows and two most recent swing highs are sorted: S < alpha < beta < gamma. |
| Setup (long) | a tf block sweeps S (low < S), then a later tf block closes back above S (reclaim); entry at the next 1m open; stop = lowest sweep low, or sweep low - 0.1 x 1m ATR14 at 06:30 (ext_atr); target = alpha (next), beta (next2), 1R or 2R. Short mirror: sweep of gamma, reclaim below gamma, stop = sweep high, targets beta / alpha / 1R / 2R. |
| Exit / tf | flat 16:00 Tehran; signal tf 1, 5, 15 minutes; one trade per day; both / long / short. |

Grid: 3 lookbacks x 2 swing tf x 3 signal tf x 2 stops x 4 targets x 3 directions = 432 rows per symbol, 2 symbols (864 rows).

### Results — IS-selected row per symbol (chosen on IS only, read once on OOS)

| Symbol | Config | IS tr | IS net 0.05% | IS PF | IS WR % | OOS tr | OOS net 0.05% | OOS net 1% | OOS PF | OOS WR % | Avg daily $ OOS | OOS DD 0.05% | OOS DD 1% | WF | MC P12 | nb+ % | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| XAUUSD | day_only 60m 15m stop=ext_atr tgt=next2 dir=long | 228 | -1.42 | 0.81 | 33.3 | 92 | 0.08 | 0.75 | 1.01 | 47.8 | 0.01 | 0.88 | 16.34 | 1 |  | 55 | FAIL_PROP |
| XAGUSD | day_only 60m 15m stop=ext tgt=next dir=long | 248 | -6.12 | 0.43 | 35.5 | 105 | -2.50 | -40.08 | 0.33 | 37.1 | -0.46 | 2.50 | 40.16 | 0 |  | 0 | FAIL_PROP |

`reel_default` rows (the fixed default config of this reel, not selected on IS):

| Symbol | IS tr | IS net 0.05% | IS PF | OOS tr | OOS net 0.05% | OOS net 1% | OOS PF | OOS WR % | OOS DD 0.05% | WF | nb+ % | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| XAUUSD | 759 | -11.73 | 0.59 | 324 | -5.37 | -67.51 | 0.39 | 43.5 | 5.57 | 0 | 0 | FAIL_PROP |
| XAGUSD | 760 | -34.62 | 0.19 | 342 | -12.08 | -92.71 | 0.30 | 31.0 | 12.40 | 0 | 0 | FAIL_PROP |

### Grid and gates per symbol (all rows after costs)

| Symbol | Rows | IS-valid | OOS > 0 | IS>0 & OOS>0 & >=30 tr | ROBUST | PROMISING | WEAK | FAIL_PROP_OOS | FAIL_PROP | FAIL_IS |
|---|---|---|---|---|---|---|---|---|---|---|
| XAUUSD | 432 | 0 | 17 | 0 | 0 | 0 | 0 | 0 | 432 | 0 |
| XAGUSD | 432 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 432 | 0 |

### Verdict

**Selected rows:** FAIL_PROP 2. IS-selected rows that are OOS-positive: 1/2.

**Pooled IS-selected trades:** IS mean -0.325R (476 tr, PF 0.61); OOS mean -0.249R (197 tr, PF 0.60, WR 42.1%).

**Reading:** the author's own rules (levels, 'SMT', entry trigger) are not in the reel, so this section tests our reading only: four swing levels from the last day and the Asian session, a sweep of the lowest level and a reclaim, long at 06:30 Tehran with the stop under the sweep and the target at the next level. Gold and silver results above are the answer for this formalization; it is not a test of Arfand's real method, which we could not see.

## 6. Ranking of the five reels

Ranking key (stated before looking at the numbers): (1) number of IS-selected rows that reach ROBUST, (2) number of IS-selected rows that reach PROMISING, (3) pooled OOS mean R of all IS-selected trades, (4) pooled OOS profit factor. The grid ROBUST / PROMISING counts are shown as context only, because a large grid produces a few lucky rows by construction.

| Rank | Reel | Handle | Selected ROBUST / PROMISING | Selected OOS > 0 | Pooled OOS mean R | Pooled OOS PF | Grid ROBUST / PROMISING |
|---|---|---|---|---|---|---|---|
| 1 | ICT 2022 setup (176 s) | @fxsami_trades | 2 / 2 | 9/11 | 0.364 | 1.58 | 57 / 107 |
| 2 | RTH ORG (RTH Open Range Gap) - ICT Price & Time Theory (162 s) | @fxsami_trades | 0 / 0 | 2/3 | 0.063 | 1.11 | 0 / 0 |
| 3 | ICT time + price = surprise (178 s) | @fxsami_trades | 0 / 0 | 2/11 | -0.134 | 0.71 | 0 / 22 |
| 4 | ICT = time time time (121 s) | @fxsami_trades | 0 / 0 | 1/11 | -0.172 | 0.66 | 0 / 0 |
| 5 | Gold chart: S / alpha / beta / gamma levels (149 s) | @arfandfx (MohammadReza Arfand) | 0 / 0 | 1/2 | -0.249 | 0.60 | 0 / 0 |

**1. ICT 2022 setup (176 s) — @fxsami_trades.** Selected rows: FAIL_PROP_OOS 7, PROMISING 2, ROBUST 2. Pooled OOS mean 0.364R over 805 trades, PF 1.58, WR 48.9%. Grid: 57 ROBUST and 107 PROMISING rows out of 28512. Same family as the ICT 2024 NY model. The best of the five here: 2 of 11 selected rows reach ROBUST and the pooled OOS PF is 1.58 on 805 trades - but only a small part of a 2,592-row grid holds up, and the ROBUST rows (NDXUSD, EURUSD) are single symbols, not a portfolio.

**2. RTH ORG (RTH Open Range Gap) - ICT Price & Time Theory (162 s) — @fxsami_trades.** Selected rows: FAIL_PROP 3. Pooled OOS mean 0.063R over 717 trades, PF 1.11, WR 41.6%. Grid: 0 ROBUST and 0 PROMISING rows out of 144. The gap is real but a stop at the gap edge is tiny relative to the spread; deeper fills (fib 50/618) survive better, no selected row passes the IS prop gate.

**3. ICT time + price = surprise (178 s) — @fxsami_trades.** Selected rows: FAIL_PROP 4, FAIL_PROP_OOS 6, WEAK 1. Pooled OOS mean -0.134R over 999 trades, PF 0.71, WR 42.8%. Grid: 0 ROBUST and 22 PROMISING rows out of 17820. A clean codable idea (quarter sweep -> reclaim) - see its section for the honest read of the selected rows and the pooled OOS.

**4. ICT = time time time (121 s) — @fxsami_trades.** Selected rows: FAIL_PROP 11. Pooled OOS mean -0.172R over 5349 trades, PF 0.66, WR 38.0%. Grid: 0 ROBUST and 0 PROMISING rows out of 9504. The formalization is cost-dominated: the opening range of a 3-26 minute cycle is a few ticks, so the spread eats R. Not a tradable edge in this form.

**5. Gold chart: S / alpha / beta / gamma levels (149 s) — @arfandfx (MohammadReza Arfand).** Selected rows: FAIL_PROP 2. Pooled OOS mean -0.249R over 197 trades, PF 0.60, WR 42.1%. Grid: 0 ROBUST and 0 PROMISING rows out of 864. Author's rules were not available (Telegram); this rank is for our formalization only, not for Arfand's real method.

## 7. Files, reproduce, limitations

| File | Content |
|---|---|
| `results/ig_reels_ict/grid_r1.csv.gz` .. `grid_r5.csv.gz` | full grid per reel (all metrics: IS/OOS at 0.05% and 1%, PF, WR, DD, avg daily $, WF, MC, neighbours, gate) |
| `results/ig_reels_ict/main_results.csv` | IS-selected row per (reel, symbol) and the reel-default rows |
| `results/ig_reels_ict/walk_forward.csv`, `monte_carlo.csv` | 4-fold WF and MC bootstrap for every main row |
| `results/ig_reels_ict/trades_selected.csv`, `trades_default.csv` | trade lists (R units) of the selected and default rows |
| `results/ig_reels_ict/_summary.json` | per-reel / per-symbol row counts and gate counts |
| `results/ig_reels_ict/_state/` | per-job state cache (resume; not committed) |

Reproduce:

```bash
PYTHONPATH=python python3 python/ig_reels_ict/study.py --workers 4   # grids + assembly (resumes from state)
PYTHONPATH=python python3 python/ig_reels_ict/make_report.py        # this report
```

Limitations:
- None of the five reels gives numeric rules. Every threshold here is Buffy's version (listed in each section) and other readings exist.
- Reel 1 and reel 5 are talks around a chart; their 'systems' are our formalizations, not the author's rules. Reel 5's full teaching is in a Telegram channel we do not have.
- The repo data are Dukascopy spot/CFD 1m bid series, not futures (SPX/NQ/GC) and without volume; the killzones and 'killzone open' prices are approximations of futures sessions.
- The reel 3 H4 bias and the 3m timeframe are not available on the repo data; H1 EMA50 and 1m/5m are used instead.
- Grid search: IS-selected rows are the maximum of 48 to 2,592 rows per symbol, so IS is optimistic by construction; the OOS column and the neighbour / MC flags are the honest read.
- A 1% risk stop-out with many small-R losses hits the -100% equity floor in the 1% column; that is a cost-model result (spread relative to the tiny stop), shown as is.

## ۸. خلاصه فارسی

**چه ساختم:** پنج ریل اینستاگرام (چهار ریل از @fxsami_trades و یک ریل طلا از @arfandfx) را فریم‌به‌فریم خواندم. کپشن‌ها فارسی و بدون قانون عددی‌اند؛ برای هر ریل یک نسخهٔ صریح تعریف کردم (نسخهٔ بافی) و همهٔ حالت‌ها را روی دادهٔ یک‌دقیقه‌ای دوکاس‌کپی (۲۰۲۱ تا ۲۰۲۵، ۱۱ نماد؛ ریل ۴ فقط سه شاخص آمریکایی و ریل ۵ طلا و نقره) با هزینه‌ها، انتخاب فقط روی IS (تا ۲۰۲۴-۰۶-۳۰)، هولد‌اوت، واک‌فوروارد، مونت‌کارلو P12 و گیت‌های پراپ ۰٫۰۵٪ و ۱٪ تست کردم.

**رتبه‌بندی پنج ریل (بر اساس تعداد ردیف‌های انتخابی ROBUST، سپس PROMISING، سپس میانگین R در هولد‌اوت):**

1. **مدل ۲۰۲۲ ICT (CISD، FVG/IFVG)** — گیت ردیف‌های انتخابی: FAIL_PROP_OOS ۷، PROMISING ۲، ROBUST ۲؛ مجموع هولد‌اوت: میانگین ۰.۳۶۴R در ۸۰۵ معامله، PF ۱.۵۸، نرخ برد ۴۸.۹٪.

2. **گپ بازگشایی RTH (RTH ORG)** — گیت ردیف‌های انتخابی: FAIL_PROP ۳؛ مجموع هولد‌اوت: میانگین ۰.۰۶۳R در ۷۱۷ معامله، PF ۱.۱۱، نرخ برد ۴۱.۶٪.

3. **PO3 و تئوری فصلی (Quarterly Theory)** — گیت ردیف‌های انتخابی: FAIL_PROP ۴، FAIL_PROP_OOS ۶، WEAK ۱؛ مجموع هولد‌اوت: میانگین −۰.۱۳۴R در ۹۹۹ معامله، PF ۰.۷۱، نرخ برد ۴۲.۸٪.

4. **چرخه‌های زمانی ICT (اعداد انیگما)** — گیت ردیف‌های انتخابی: FAIL_PROP ۱۱؛ مجموع هولد‌اوت: میانگین −۰.۱۷۲R در ۵۳۴۹ معامله، PF ۰.۶۶، نرخ برد ۳۸.۰٪.

5. **سطوح طلای ارفند (S، آلفا، بتا، گاما)** — گیت ردیف‌های انتخابی: FAIL_PROP ۲؛ مجموع هولد‌اوت: میانگین −۰.۲۴۹R در ۱۹۷ معامله، PF ۰.۶۰، نرخ برد ۴۲.۱٪.

**جمع‌بندی:** از میان پنج ریل فقط ریل ۳ (مدل ۲۰۲۲ ICT) چیزی شبیه لبه نشان داد: ۲ ردیف از ۱۱ ردیف انتخابی ROBUST شدند (NDXUSD و EURUSD) و PF مجموع هولد‌اوت ۱٫۵۸ شد؛ ولی همین هم فقط ۵۷ ردیف از ۲۸٬۵۱۲ ردیف گرید است و روی دو نماد تنها، پس سرنخ است نه پرتفوی. چرخه‌های زمانی (ریل ۱) به‌خاطر کوچک‌بودن رنج نسبت به اسپرد عملاً غیرقابل‌معامله‌اند؛ ریل ۲ (سوییپ کوارتر قبلی) در IS خوب است ولی در هولد‌اوت به PF ۰٫۷۱ می‌افتد؛ گپ RTH (ریل ۴) با استاپ لبهٔ گپ در برابر اسپرد کوچک است و با فیبوناچی عمیق‌تر هم در سه شاخص یکدست نیست؛ ریل ۵ (ارفند) قوانین واقعی نویسنده را نداریم و فقط نسخهٔ ما تست شده است.

