# ORB on 11 symbols x 1m/3m/5m/15m — baseline, filters, IS optimization, validation

**Data/scope.** Dukascopy 1m bid OHLC, 11 symbols, 2021-01-01..2025-12-30 (ends 2025-12-30; no 2025-12-31 bars). **IS 2021-01-01..2024-06-30**, **locked OOS 2024-07-01..2025-12-30**; selection uses IS only. No volume, so VWAP = equal-weight typical price `(H+L+C)/3`. Costs/risk follow the NDXUSD ORB study and `scalp_engine.py`: $10,000, 1% risk, full spread per round turn (half spread each side) + slippage/fill = spread/6 (NDX 0.25/1.5), EURUSD/XAUUSD/XAGUSD $4.20/lot RT, indices/oil/crypto $0, 0.015%/day swap (intraday zero), limits 5% daily / 12% total.

**Result in one page.**
- **Stage A (original default: 30m range, buffer 0, SL 2.0xOR, TP 2.5xSL, exit 90m before session close = 14:30 NY for US indices, no filter, BOTH):** positive on both IS and OOS in **12/44 cells**: NDXUSD, SPXUSD and DAXEUR at all four timeframes. No other symbol is positive in both. Worst: DSHUSD 1m (IS -95.8%), LTCUSD (OOS about -80%), ETHUSD (OOS about -50%), XAGUSD, BRNUSD.
- **Stage B:** At baseline (buffer 0) VWAP blocks **0/44 cells** (identical to baseline; structural, see Section 4a). The filter is functional and binds at positive buffers: Stage C LTCUSD 3m loses 1 IS trade to VWAP (IS +19.61% vs +15.37% without; 12 raw triggers fail VWAP). Best single filters by avg OOS net: **prev NY high/low** (0.6%, 24/44 OOS+) and **HTF1** (-9.8%, 16/44); combined **VWAP+HTF1+prev NY** is OOS+ in 32/44 (avg 3.1%) but cuts OOS trades to 71/cell and only 6/44 are positive in both. Filters cut weak-symbol losses, not improve US indices.
- **Stage C (IS-only coarse grid):** **43/44 cells** have >=30 IS trades, IS DD <12% and IS daily loss <5%; **DSHUSD 1m has no valid config**. Grid: **9,720/cell (1m/3m/5m), 5,832 (15m), 384,912 total**; WF refit **1,296/fold x 4 x 44**. Budget 1,200 s; actual **142 s**.
- **Validation verdicts (44):** FAIL_OOS=16, FAIL_PROP_OOS=13, NO_VALID_CONFIG=1, PROMISING=6, ROBUST=2, WEAK=6. **ROBUST:** NDXUSD 15m, DAXEUR 5m. **PROMISING:** NDXUSD 1m, NDXUSD 5m, DAXEUR 1m, DAXEUR 3m, EURUSD 15m, ETHUSD 5m.
- **Best validated cells:** DAXEUR 5m [ROBUST] IS 60%, OOS 22%/174tr, WF 3/4, P12 0.17, stab 96%; NDXUSD 15m [ROBUST] IS 73%, OOS 14%/102tr, WF 3/4, P12 0.15, stab 92%; NDXUSD 5m [PROMISING] IS 111%, OOS 9%/101tr, WF 3/4, P12 0.55, stab 75%; NDXUSD 1m [PROMISING] IS 112%, OOS 7%/101tr, WF 1/4, P12 0.62, stab 66%; EURUSD 15m [PROMISING] IS 36%, OOS 5%/33tr, WF 2/4, P12 0.08, stab 65%.
- **Highest OOS return is not all robust:** LTCUSD 3m/1m OOS about 20% but 1/4 WF folds and unstable neighbours; DSHUSD's huge IS compounding reverses in OOS.
- **Plain conclusion:** the default ORB edge is limited to US indices and DAX in this sample; filters help weak symbols but not the 12 baseline winners. Two cells pass all checks (DAXEUR 5m, NDXUSD 15m); many fail. Not a broad 11-symbol edge; ~10k configs/cell selection and 18-month OOS leave high overfitting risk.

## 1. Data, sessions, costs, execution

- **Sessions (local time):** NDXUSD/DJIUSD/SPXUSD 09:30-16:00 New York; DAXEUR 09:00-17:30 Berlin; EURUSD/XAUUSD/XAGUSD/BRNUSD 08:00-17:00 London; ETHUSD/LTCUSD/DSHUSD 00:00-24:00 UTC (24/7). Holidays/no-bar days skipped; a session day needs >=30 one-minute bars. Opening range starts at session open; only complete TF bars wholly inside the range are used. For 15m cells, 5m/10m ranges cannot contain a complete 15m bar and are excluded (durations 15/30/60; grid 5,832).
- **Costs table (symbol: spread / slippage per fill / commission per lot RT / leverage cap):** NDXUSD 1.5/0.25/$0.00/1:100; DJIUSD 4/0.66667/$0.00/1:100; SPXUSD 0.6/0.1/$0.00/1:100; DAXEUR 1.5/0.25/$0.00/1:100; EURUSD 0.00012/2e-05/$4.20/1:100; XAUUSD 0.3/0.05/$4.20/1:100; XAGUSD 0.03/0.005/$4.20/1:100; BRNUSD 0.04/0.0066667/$0.00/1:100; ETHUSD 1.5/0.25/$0.00/1:10; LTCUSD 0.06/0.01/$0.00/1:10; DSHUSD 0.03/0.005/$0.00/1:10.
- **Execution:** BUY stop at OR high + `buffer_frac x OR size`, fill ask = trigger bid + full spread + slippage; SELL stop at OR low - buffer, fill bid - slippage. Long exits at bid - slippage; short exits at ask = bid + full spread + slippage. Stop first if stop and target are in one bar; exits start on the bar after entry; one trade/day, no overnight, no pyramiding. Sizing = 1% equity / (SL distance + one slippage), capped by leverage (1:10 crypto, 1:100 others); NDX lot step 0.01, others continuous. Default time exit = session close - 90m (14:30 NY for US indices; 16:00 Berlin; 15:30 London; 22:30 UTC crypto); early close uses last bar close.

## 2. Stage A — exact original baseline

Baseline = 30m range, buffer 0, SL 2.0xOR, TP 2.5xSL, exit offset 90m, no filter, BOTH. IS/OOS are independent $10,000 accounts. `IS`/`OOS` = `Net%/PF/WR%/DD%/Tr`; `AvgD$` = full net USD / 1825 days. Full metrics in `stage_a_baseline.csv`.

|Cell|IS Net/PF/WR/DD/Tr|OOS Net/PF/WR/DD/Tr|AvgD$|Both|
|---|---|---|---:|:-:|
|NDXUSD 1m|24/1.1/52/9/889|29/1.3/54/8/386|3.2|Y|
|NDXUSD 3m|27/1.1/53/9/889|29/1.3/54/8/386|3.5|Y|
|NDXUSD 5m|27/1.1/53/9/889|29/1.3/54/8/386|3.5|Y|
|NDXUSD 15m|21/1.1/52/9/889|26/1.3/53/8/386|2.9|Y|
|DJIUSD 1m|-10/0.9/50/22/886|-2/1.0/52/13/378|-0.7|-|
|DJIUSD 3m|-12/0.9/49/23/886|-2/1.0/52/13/378|-0.8|-|
|DJIUSD 5m|-12/0.9/49/23/886|-2/1.0/52/13/378|-0.8|-|
|DJIUSD 15m|-9/1.0/50/22/886|-3/1.0/52/14/378|-0.6|-|
|SPXUSD 1m|12/1.0/51/13/891|28/1.2/54/7/385|2.4|Y|
|SPXUSD 3m|12/1.0/51/13/891|30/1.3/54/7/385|2.5|Y|
|SPXUSD 5m|12/1.0/51/13/891|32/1.3/55/7/385|2.6|Y|
|SPXUSD 15m|10/1.0/51/17/891|29/1.2/54/7/385|2.3|Y|
|DAXEUR 1m|22/1.1/48/21/891|7/1.1/51/11/384|1.7|Y|
|DAXEUR 3m|22/1.1/48/21/891|9/1.1/51/11/384|1.8|Y|
|DAXEUR 5m|21/1.1/48/21/891|9/1.1/51/11/384|1.7|Y|
|DAXEUR 15m|20/1.1/48/21/891|9/1.1/51/11/384|1.7|Y|
|EURUSD 1m|-57/0.8/43/61/907|-16/0.9/45/28/389|-3.5|-|
|EURUSD 3m|-57/0.8/43/61/907|-16/0.9/45/28/389|-3.5|-|
|EURUSD 5m|-57/0.8/43/61/907|-16/0.9/45/28/389|-3.5|-|
|EURUSD 15m|-57/0.8/43/62/907|-17/0.9/45/28/389|-3.5|-|
|XAUUSD 1m|-27/0.9/40/40/901|-27/0.8/41/38/388|-2.6|-|
|XAUUSD 3m|-27/0.9/40/40/901|-27/0.8/41/38/388|-2.6|-|
|XAUUSD 5m|-27/0.9/40/40/901|-27/0.8/41/38/388|-2.6|-|
|XAUUSD 15m|-28/0.9/40/41/901|-27/0.8/41/38/388|-2.6|-|
|XAGUSD 1m|-90/0.6/31/90/900|-54/0.6/36/56/388|-5.2|-|
|XAGUSD 3m|-90/0.6/31/90/900|-54/0.6/36/56/388|-5.2|-|
|XAGUSD 5m|-90/0.6/31/90/900|-54/0.6/36/56/388|-5.2|-|
|XAGUSD 15m|-89/0.6/31/89/900|-53/0.6/36/55/388|-5.2|-|
|BRNUSD 1m|-60/0.8/40/63/902|-33/0.8/39/36/388|-4.0|-|
|BRNUSD 3m|-60/0.8/40/63/902|-33/0.8/39/36/388|-4.0|-|
|BRNUSD 5m|-60/0.8/40/63/902|-33/0.8/39/36/388|-4.0|-|
|BRNUSD 15m|-59/0.8/40/61/902|-35/0.8/38/37/388|-4.0|-|
|ETHUSD 1m|-82/0.8/32/83/1271|-52/0.8/31/55/547|-5.0|-|
|ETHUSD 3m|-82/0.8/32/83/1271|-52/0.8/31/55/547|-5.0|-|
|ETHUSD 5m|-82/0.8/32/83/1271|-52/0.8/31/55/547|-5.0|-|
|ETHUSD 15m|-81/0.8/32/82/1271|-50/0.8/31/53/547|-5.0|-|
|LTCUSD 1m|-90/0.7/33/90/1264|-80/0.6/27/81/545|-5.4|-|
|LTCUSD 3m|-88/0.7/33/88/1264|-78/0.6/27/79/545|-5.3|-|
|LTCUSD 5m|-88/0.7/33/88/1264|-78/0.6/27/79/545|-5.3|-|
|LTCUSD 15m|-84/0.8/34/84/1264|-75/0.6/27/76/545|-5.3|-|
|DSHUSD 1m|-96/0.9/36/99/1262|-68/0.7/29/68/457|-5.4|-|
|DSHUSD 3m|240/1.1/37/47/1262|-62/0.7/29/63/457|1.6|-|
|DSHUSD 5m|77/1.1/37/72/1262|-62/0.7/29/63/457|-1.8|-|
|DSHUSD 15m|247/1.2/37/45/1262|-58/0.7/29/59/457|2.5|-|

**Positive on both IS and holdout (12/44):** NDXUSD 1m, NDXUSD 3m, NDXUSD 5m, NDXUSD 15m, SPXUSD 1m, SPXUSD 3m, SPXUSD 5m, SPXUSD 15m, DAXEUR 1m, DAXEUR 3m, DAXEUR 5m, DAXEUR 15m. **No other cell is positive in both periods.**

## 3. Exact Stage B filter rules

Applied after the first baseline breakout side is chosen; if that side fails, the day is skipped (no opposite-side substitution). VWAP/HTF use only bars completed before the trigger bar; previous levels use only prior completed sessions/days.

- **`none`:** No filter.
- **`vwap`:** Selected side must be on the correct side of session VWAP (cumulative equal-weight typical price of prior bars); BUY raw trigger > VWAP_prev, SELL raw trigger < VWAP_prev.
- **`htf1`:** HTF confirmation 1: last completed 15m bar (30m for the 15m cell) has close > EMA20 and close > open for BUY; close < EMA20 and close < open for SELL.
- **`htf2`:** HTF confirmation 2: last completed 30m bar (60m for the 15m cell) has close > EMA20 and close > open for BUY; close < EMA20 and close < open for SELL.
- **`htf3`:** HTF confirmation 3: last completed 60m bar has close > EMA20 and close > open for BUY; close < EMA20 and close < open for SELL.
- **`prev_asia`:** Previous trading day's Asia window (00:00-07:00 UTC) high/low: BUY only above prev Asia high; SELL only below prev Asia low; blocks if unavailable.
- **`prev_london`:** Previous trading day's London window (07:00-12:00 UTC) high/low: BUY only above prev London high; SELL only below prev London low; blocks if unavailable.
- **`prev_ny`:** Previous trading day's NY window (12:00-21:00 UTC) high/low: BUY only if raw trigger > prev NY high; SELL only if raw trigger < prev NY low; blocks if window unavailable.
- **`prev_day_hl`:** Previous trading day's full-session high/low: BUY only above previous day high; SELL only below previous day low.
- **`prev_day_close`:** Previous trading day's close: BUY only above previous close; SELL only below previous close.
- **`combo_vwap_htf1`:** VWAP + HTF1 both required.
- **`combo_vwap_htf1_prevny`:** VWAP + HTF1 + previous NY high/low breakout all required.
- **`combo_all`:** VWAP + HTF1 + previous NY high/low + previous daily high/low all required.

Notes: **VWAP** = simple cumulative equal-weight typical price `(H+L+C)/3` of prior session bars (the data have **no volume**, so this is not volume-weighted). At buffer 0 it is non-binding on the first ORB breakout: every prior bar's typical price is below BUY trigger / above SELL trigger, so `vwap`=`none` and `combo_vwap_htf1`=`htf1` exactly in the baseline. With buffer >0 it can bind (Section 4a). **HTF variants:** `htf1`=15m (30m for 15m cell), `htf2`=30m (60m for 15m cell), `htf3`=60m; EMA20 of completed HTF closes and last completed HTF bar direction (close>open BUY, close<open SELL). For 15m, `htf2` and `htf3` are both 60m. **Previous sessions** = fixed UTC windows on the prior session date: Asia 00:00-07:00, London 07:00-12:00, NY 12:00-21:00 UTC; need >=5 one-minute bars or the day is blocked (exchange-hours symbols can lack Asia/London bars).

## 4. Stage B — filter results (OOS net %, baseline params)

Values are **holdout net %**; `!` = fewer than 30 OOS trades; `-` = no trades. `VWAP` = `Base` and `V+H1` = `H1` in all 44 cells (omitted from table; in CSV). Full IS/OOS net, PF, WR, DD, trades: `stage_b_filters.csv` / `stage_b_wide.csv`.

|Cell|Base|H1|H2|H3|As|Lo|NY|DHL|DCl|VH1NY|All|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|NDXUSD 1m|29|11|6|17|15|10|6|6|17|7|7|
|NDXUSD 3m|29|12|7|17|15|7|6|6|14|8|8|
|NDXUSD 5m|29|15|7|16|15|7|6|6|14|9|9|
|NDXUSD 15m|26|14|13|13|14|7|5|5|14|9|9|
|DJIUSD 1m|-2|-6|-1|5|-3|-1|2|3|-4|1|1|
|DJIUSD 3m|-2|-7|-0|6|-3|-1|2|3|-4|-1|-1|
|DJIUSD 5m|-2|-6|4|6|-3|-1|2|3|-4|-0|-0|
|DJIUSD 15m|-3|10|5|5|-3|-1|2|3|-4|10|10|
|SPXUSD 1m|28|7|8|11|3|-4|4|4|10|3|3|
|SPXUSD 3m|30|6|10|11|3|-4|4|4|11|3|3|
|SPXUSD 5m|32|12|11|13|4|-3|5|5|12|4|4|
|SPXUSD 15m|29|6|8|8|2|-5|3|3|9|7|7|
|DAXEUR 1m|7|11|2|8|1|-0|-4|-9|13|-1|-2|
|DAXEUR 3m|9|6|-5|7|3|1|-3|-8|15|-1|-2|
|DAXEUR 5m|9|6|-3|5|3|1|-3|-8|15|2|-1|
|DAXEUR 15m|9|1|-0|-0|3|1|-3|-8|15|-1|-1|
|EURUSD 1m|-16|1|5|-1|1|5|12|9|-0|9|7|
|EURUSD 3m|-16|-2|5|-1|1|5|12|9|-0|4|2|
|EURUSD 5m|-16|6|9|-1|1|5|12|9|-0|8|4|
|EURUSD 15m|-17|14|-4|-4|1|5|12|9|-0|13|11|
|XAUUSD 1m|-27|-14|-23|-9|1|-6|17|14|-0|5|6|
|XAUUSD 3m|-27|-15|-14|-9|1|-6|17|14|-0|8|9|
|XAUUSD 5m|-27|-12|-13|-9|1|-6|17|14|-0|12|10|
|XAUUSD 15m|-27|-15|-8|-8|1|-6|17|14|-0|5|2|
|XAGUSD 1m|-54|-27|-16|-16|-21|-27|-23|-22|-33|-18|-16|
|XAGUSD 3m|-54|-18|-20|-16|-21|-27|-23|-22|-33|-11|-9|
|XAGUSD 5m|-54|-15|-15|-15|-21|-27|-23|-22|-33|-12|-10|
|XAGUSD 15m|-53|-16|-16|-16|-20|-26|-23|-22|-33|-14|-14|
|BRNUSD 1m|-33|-20|-21|-31|-27|-33|-13|-20|-13|-2|-2|
|BRNUSD 3m|-33|-7|-24|-31|-27|-33|-13|-20|-13|1|1|
|BRNUSD 5m|-33|-5|-23|-31|-27|-33|-13|-20|-13|2|2|
|BRNUSD 15m|-35|-30|-32|-32|-27|-34|-13|-20|-15|-8|-8|
|ETHUSD 1m|-52|-43|-28|-15|-19|-30|14|1!|-51|6|2!|
|ETHUSD 3m|-52|-29|-17|-14|-19|-30|14|1!|-51|8|-0!|
|ETHUSD 5m|-52|-20|-14|-12|-19|-30|14|1!|-51|8|1!|
|ETHUSD 15m|-50|-5|-15|-15|-17|-28|14|1!|-49|2|-1!|
|LTCUSD 1m|-80|-48|-38|-31|-41|-35|-4|-6|-79|9|-3|
|LTCUSD 3m|-78|-38|-30|-30|-40|-33|-3|-6|-76|13|-2|
|LTCUSD 5m|-78|-33|-28|-28|-39|-32|-3|-6|-76|17|1!|
|LTCUSD 15m|-75|-31|-28|-28|-39|-30|-0|-6|-73|-6|-1!|
|DSHUSD 1m|-68|-39|-37|-22|-18|-23|-12|-8|-65|1|-0|
|DSHUSD 3m|-62|-33|-30|-21|-15|-18|-5|-5|-59|4|0|
|DSHUSD 5m|-62|-26|-20|-22|-12|-15|-4|-3|-59|9|2|
|DSHUSD 15m|-58|-11|-23|-23|-8|-12|-1|-1|-55|2|2|

**Across 44 cells (filter: avg OOS net% / OOS-positive / both-positive / avg OOS trades):** `none` -23.4/12/12/421; `vwap` -23.4/12/12/421; `htf1` -9.8/16/11/154; `htf2` -10.1/14/3/138; `htf3` -7.7/15/3/124; `prev_asia` -9.1/20/8/180; `prev_london` -12.5/11/7/180; `prev_ny` 0.6/24/8/109; `prev_day_hl` -2.2/24/8/95; `prev_day_close` -18.0/12/8/315; `combo_vwap_htf1` -9.8/16/11/154; `combo_vwap_htf1_prevny` 3.1/32/6/71; `combo_all` 1.2/26/8/60. No filter improves all 44 cells; `prev_ny` and `htf1` help weak symbols but hurt the NDX/SPX baseline.

## 4a. VWAP verification (all 44 cells)

**What was checked and what was wrong in the first report.** The first report called VWAP 'non-binding' without checking that the flag reaches the kernel. It does: `filter_arr` reaches `evaluate_grid_numba`/`_filter_pass`; forcing `vwap_prev = 1e9` on NDXUSD 1m blocks all BUY triggers (1275 baseline trades -> 605 SELL-only), and `evaluate_grid` matches `run_single` (1275). No code bug was found and no existing result changed. The baseline row is identical because at buffer 0 the first breakout is structurally beyond session VWAP. VWAP **does** bind at buffer >0: in Stage C, LTCUSD 3m (`5m/buffer 0.1/SL1/TP1.5/exit300/combo_vwap_htf1_prevny/SELL`) has 12 raw trigger violations and VWAP blocks 1 IS trade; IS +19.61% with VWAP (82 trades) vs +15.37% without (83 trades, twin `combo_htf1_prevny`); OOS +20.72% (39 trades) with both. EURUSD 15m and the other 7 VWAP-combo best cells are identical with/without VWAP; Stage C was not re-run.

**Evidence:** baseline VWAP blocked **0 IS / 0 OOS / 0 full** trades in 44 cells (0 cells blocked); direct check of 62,396 triggers: **0 violations**, minimum margin **0.0011%**. All 176 baseline combo twins are identical. Per-cell net/PF/WR/DD/trades with and without VWAP are in `vwap_verification.csv`, `vwap_combo_audit.csv`, `vwap_stage_c_audit.csv`.

## 5. Stage C — IS-only optimization, best config per cell

**Method/budget:** IS-only coarse grid: durations (1m/3m/5m 5,10,15,30,60; 15m 15,30,60) x buffers 0/.1/.2 x SL 1/2/3 x TP 1.5/2.5/4/6 x exits 90/180/300m x filters {none,vwap,htf1,prev_ny,prev_day_hl,combo_vwap_htf1_prevny} x modes {BOTH,BUY,SELL} = **9,720/cell (1m/3m/5m), 5,832 (15m), 384,912 total**. **Budget 1,200 s; actual 142 s**; all 44 ran. Gate: **>=30 IS trades, IS DD <12%, IS daily loss <5%**; rank `net - 3*max(0,DD-8) - 3*max(0,daily-4)`. No eligible config => `valid=False` + baseline fallback. Coarse grid (no GA); neighbours tested in validation.

Params `range/buffer/SL/TP/exit/filter/mode`; `IS`=`Net%/DD%/Tr`, `OOS`=`Net%/PF/DD%/Tr`; `V`=valid, `P`=OOS prop pass. Full metrics: `stage_c_best.csv`.

|Cell|Params|IS|OOS|V|P|
|---|---|---|---|:-:|:-:|
|NDXUSD 1m|5/0.00/1.0/6.0/90/prev_ny/BUY|112/9/223|7/1.1/11/101|Y|Y|
|NDXUSD 3m|5/0.00/1.0/4.0/90/prev_ny/BUY|95/8/223|4/1.1/13/100|Y|-|
|NDXUSD 5m|5/0.00/1.0/6.0/90/prev_ny/BUY|111/9/223|9/1.1/9/101|Y|Y|
|NDXUSD 15m|15/0.00/1.0/6.0/90/prev_ny/BUY|73/8/226|14/1.3/6/102|Y|Y|
|DJIUSD 1m|5/0.00/2.0/2.5/180/htf1/BOTH|26/9/305|2/1.0/9/118|Y|Y|
|DJIUSD 3m|5/0.00/3.0/2.5/180/htf1/BOTH|21/8/297|-5/0.9/10/119|Y|Y|
|DJIUSD 5m|5/0.10/2.0/2.5/180/htf1/BOTH|33/9/307|1/1.0/9/119|Y|Y|
|DJIUSD 15m|15/0.00/1.0/2.5/300/prev_ny/BOTH|16/6/266|-1/1.0/8/110|Y|Y|
|SPXUSD 1m|10/0.10/1.0/6.0/180/htf1/BUY|101/8/275|2/1.0/16/122|Y|-|
|SPXUSD 3m|10/0.10/1.0/2.5/180/htf1/BUY|81/7/265|-0/1.0/13/116|Y|-|
|SPXUSD 5m|5/0.10/1.0/6.0/180/htf1/BUY|77/12/271|13/1.2/15/115|Y|-|
|SPXUSD 15m|15/0.10/1.0/6.0/180/htf1/BUY|37/8/226|-1/1.0/13/101|Y|-|
|DAXEUR 1m|15/0.10/1.0/6.0/90/prev_day_hl/BUY|55/10/233|1/1.0/11/111|Y|Y|
|DAXEUR 3m|15/0.10/1.0/6.0/90/prev_day_hl/BUY|55/10/233|4/1.1/11/111|Y|Y|
|DAXEUR 5m|60/0.00/1.0/6.0/90/htf1/BOTH|60/10/425|22/1.3/10/174|Y|Y|
|DAXEUR 15m|60/0.20/1.0/4.0/90/htf1/BOTH|52/7/340|-1/1.0/9/159|Y|Y|
|EURUSD 1m|5/0.10/2.0/4.0/90/prev_day_hl/SELL|56/8/170|-5/0.9/18/66|Y|-|
|EURUSD 3m|5/0.20/3.0/6.0/90/prev_day_hl/SELL|38/9/175|-9/0.8/19/65|Y|-|
|EURUSD 5m|5/0.10/2.0/4.0/90/prev_day_hl/SELL|55/8/170|-5/0.9/18/66|Y|-|
|EURUSD 15m|15/0.10/1.0/4.0/90/combo_vwap_htf1_prevny/SELL|36/12/79|5/1.3/7/33|Y|Y|
|XAUUSD 1m|60/0.20/1.0/6.0/180/prev_ny/SELL|41/7/145|-5/0.8/9/40|Y|Y|
|XAUUSD 3m|60/0.20/1.0/6.0/180/prev_ny/SELL|41/7/145|-5/0.8/9/40|Y|Y|
|XAUUSD 5m|60/0.20/1.0/6.0/180/prev_ny/SELL|41/7/145|-5/0.8/9/40|Y|Y|
|XAUUSD 15m|60/0.20/1.0/6.0/180/prev_ny/SELL|41/7/145|-5/0.8/9/40|Y|Y|
|XAGUSD 1m|60/0.10/3.0/1.5/180/prev_day_hl/SELL|-5/8/155|-2/0.8/4/52|Y|Y|
|XAGUSD 3m|60/0.10/3.0/1.5/180/prev_day_hl/SELL|-5/8/155|-2/0.8/4/52|Y|Y|
|XAGUSD 5m|10/0.00/3.0/1.5/180/combo_vwap_htf1_prevny/SELL|-0/8/67|6/3.4/2/14|Y|Y|
|XAGUSD 15m|30/0.00/3.0/1.5/180/combo_vwap_htf1_prevny/SELL|-4/8/68|-0/1.0/3/23|Y|Y|
|BRNUSD 1m|10/0.10/1.0/6.0/90/combo_vwap_htf1_prevny/SELL|6/8/72|-16/0.5/16/43|Y|-|
|BRNUSD 3m|60/0.20/1.0/2.5/90/combo_vwap_htf1_prevny/SELL|13/10/110|-12/0.6/13/49|Y|-|
|BRNUSD 5m|60/0.00/2.0/2.5/180/htf1/BUY|12/8/282|-3/0.9/10/108|Y|Y|
|BRNUSD 15m|60/0.10/2.0/1.5/90/prev_ny/BUY|3/8/207|-9/0.7/10/75|Y|Y|
|ETHUSD 1m|60/0.10/1.0/6.0/90/prev_day_hl/SELL|59/6/90|-2/0.8/8/29|Y|Y|
|ETHUSD 3m|10/0.20/1.0/6.0/180/combo_vwap_htf1_prevny/SELL|71/11/104|-10/0.6/17/33|Y|-|
|ETHUSD 5m|60/0.00/1.0/4.0/90/combo_vwap_htf1_prevny/SELL|64/9/131|5/1.1/10/57|Y|Y|
|ETHUSD 15m|60/0.10/1.0/6.0/90/prev_day_hl/SELL|59/6/90|-2/0.8/8/29|Y|Y|
|LTCUSD 1m|15/0.00/1.0/6.0/300/combo_vwap_htf1_prevny/SELL|25/11/91|20/1.6/9/44|Y|Y|
|LTCUSD 3m|5/0.10/1.0/1.5/300/combo_vwap_htf1_prevny/SELL|20/8/82|21/1.8/5/39|Y|Y|
|LTCUSD 5m|5/0.00/1.0/1.5/300/prev_day_hl/SELL|17/4/36|5/2.1/3/9|Y|Y|
|LTCUSD 15m|60/0.00/3.0/6.0/180/htf1/SELL|49/6/350|-7/0.9/10/159|Y|Y|
|DSHUSD 1m|30/0.00/2.0/2.5/90/none/BOTH|-96/99/1262|-68/0.7/68/457|-|-|
|DSHUSD 3m|30/0.10/2.0/4.0/180/htf1/SELL|854/11/428|-39/0.6/42/202|Y|-|
|DSHUSD 5m|30/0.20/2.0/6.0/300/htf1/SELL|598/12/402|-24/0.7/26/184|Y|-|
|DSHUSD 15m|30/0.00/3.0/6.0/180/htf1/SELL|202/7/297|-7/0.9/11/147|Y|Y|

**DSHUSD 1m:** no valid IS config (baseline fallback, `valid=False`). DSHUSD 3m/5m/15m select short high-TP configs (IS +854%/+598%/+202%) but all fail OOS; the IS compounding is 1% risk over ~300-430 trades and does not persist.

## 6. Validation and overfitting assessment

**Methods.** (1) **Anchored WF, IS only, no look-ahead:** 4 expanding-train folds (train ends 2022-06-30, 2022-12-31, 2023-06-30, 2023-12-31), each tests next 6m; refit on 1,296-config grid (dur 15/30/60, buf 0/.1, SL 1/2/3, TP 1.5/2.5/4, exits 90/180, filters none/vwap/htf1/prev_ny, modes BOTH/BUY/SELL) with same gate. (2) **MC:** 1,000 bootstrap resamples of OOS trades, order reshuffled; P12=P(DD>=12%), P8/P10=P(net>=8%/10%). (3) **Stability:** all one-at-a-time grid neighbours; `Stab`=% OOS-positive; stable needs >=60% IS+, >=60% OOS+ and best OOS+. (4) **Verdicts:** `ROBUST`=IS+ OOS+, >=30 OOS trades, OOS prop pass, >=3/4 WF, stable, P12<=0.50; `PROMISING`=OOS+, >=30 OOS trades, OOS prop pass and (>=2/4 WF or stable); `FAIL_PROP_OOS`=OOS prop fail; else WEAK/FAIL_OOS/NO_VALID_CONFIG.

|Cell|WF|MC P12/P8/P10|Stab%|Verdict|
|---|---|---|---:|---|
|NDXUSD 1m|1/4 -16%|0.62/0.50/0.46|66|PROMISING|
|NDXUSD 3m|3/4 4%|0.69/0.40/0.36|81|FAIL_PROP_OOS|
|NDXUSD 5m|3/4 13%|0.55/0.55/0.49|75|PROMISING|
|NDXUSD 15m|3/4 13%|0.15/0.68/0.61|92|ROBUST|
|DJIUSD 1m|1/4 -8%|0.31/0.23/0.18|40|WEAK|
|DJIUSD 3m|1/4 -7%|0.34/0.06/0.04|13|FAIL_OOS|
|DJIUSD 5m|0/4 -11%|0.35/0.24/0.18|34|WEAK|
|DJIUSD 15m|0/4 -15%|0.36/0.17/0.13|33|FAIL_OOS|
|SPXUSD 1m|4/4 13%|0.63/0.31/0.27|58|FAIL_PROP_OOS|
|SPXUSD 3m|2/4 6%|0.61/0.27/0.23|57|FAIL_PROP_OOS|
|SPXUSD 5m|1/4 -11%|0.71/0.56/0.53|62|FAIL_PROP_OOS|
|SPXUSD 15m|3/4 4%|0.48/0.23/0.18|45|FAIL_PROP_OOS|
|DAXEUR 1m|2/4 0%|0.61/0.33/0.29|64|PROMISING|
|DAXEUR 3m|3/4 -6%|0.55/0.40/0.35|77|PROMISING|
|DAXEUR 5m|3/4 2%|0.17/0.81/0.77|96|ROBUST|
|DAXEUR 15m|2/4 -1%|0.53/0.21/0.16|49|FAIL_OOS|
|EURUSD 1m|4/4 19%|0.65/0.15/0.12|13|FAIL_PROP_OOS|
|EURUSD 3m|3/4 12%|0.69/0.06/0.04|21|FAIL_PROP_OOS|
|EURUSD 5m|3/4 7%|0.64/0.14/0.11|15|FAIL_PROP_OOS|
|EURUSD 15m|2/4 -6%|0.08/0.39/0.32|65|PROMISING|
|XAUUSD 1m|2/4 -3%|0.28/0.06/0.05|17|FAIL_OOS|
|XAUUSD 3m|1/4 -13%|0.28/0.07/0.04|17|FAIL_OOS|
|XAUUSD 5m|2/4 -4%|0.27/0.07/0.05|17|FAIL_OOS|
|XAUUSD 15m|3/4 2%|0.29/0.05/0.03|18|FAIL_OOS|
|XAGUSD 1m|0/4 -25%|0.01/0.01/0.00|17|FAIL_OOS|
|XAGUSD 3m|0/4 -22%|0.00/0.00/0.00|17|FAIL_OOS|
|XAGUSD 5m|1/4 -14%|0.00/0.29/0.14|81|WEAK|
|XAGUSD 15m|0/4 -20%|0.00/0.00/0.00|31|FAIL_OOS|
|BRNUSD 1m|1/4 -22%|0.91/0.01/0.01|0|FAIL_PROP_OOS|
|BRNUSD 3m|2/4 -6%|0.70/0.01/0.01|0|FAIL_PROP_OOS|
|BRNUSD 5m|2/4 3%|0.23/0.06/0.04|6|FAIL_OOS|
|BRNUSD 15m|0/4 -21%|0.53/0.01/0.01|0|FAIL_OOS|
|ETHUSD 1m|0/4 -28%|0.04/0.03/0.01|55|FAIL_OOS|
|ETHUSD 3m|0/4 -28%|0.70/0.04/0.03|40|FAIL_PROP_OOS|
|ETHUSD 5m|1/4 -32%|0.32/0.41/0.34|74|PROMISING|
|ETHUSD 15m|1/4 -30%|0.03/0.04/0.02|51|FAIL_OOS|
|LTCUSD 1m|1/4 -22%|0.23/0.73/0.69|77|WEAK|
|LTCUSD 3m|1/4 -11%|0.06/0.80/0.76|74|WEAK|
|LTCUSD 5m|2/4 -9%|0.00/0.22/0.13|74|WEAK|
|LTCUSD 15m|2/4 -5%|0.62/0.07/0.05|10|FAIL_OOS|
|DSHUSD 1m|3/4 40%|1.00/0.00/0.00|2|NO_VALID_CONFIG|
|DSHUSD 3m|3/4 48%|1.00/0.00/0.00|0|FAIL_PROP_OOS|
|DSHUSD 5m|4/4 264%|0.99/0.02/0.02|6|FAIL_PROP_OOS|
|DSHUSD 15m|3/4 15%|0.75/0.12/0.10|14|FAIL_OOS|

**Overfitting assessment.** Verdict counts: {'PROMISING': 6, 'FAIL_PROP_OOS': 13, 'ROBUST': 2, 'WEAK': 6, 'FAIL_OOS': 16, 'NO_VALID_CONFIG': 1}. IS-to-OOS retention is uneven; DAXEUR 5m and NDXUSD 15m keep most of their IS return while many cells lose it and DSHUSD/LTCUSD reverse. Some cells have <30 OOS trades; WF aggregate is negative in most cells; stability is high in few. Optimizer chose from ~10k configs/cell and OOS is 18 months, so overfitting risk remains high. Files: `validation_walkforward.csv`, `walkforward_folds.csv`, `validation_mc.csv`, `validation_stability.csv`, `stability_neighbors.csv`, `overfitting_assessment.csv`.

## 7. Best validated cells and charts

**1. DAXEUR 5m — ROBUST.** Params `60m/0.00/1.0/6.0/90m/htf1/BOTH`. IS 59.84% (PF 1.30, WR 49.88%, DD 9.70%, daily 1.11%, 425 tr); OOS 21.91% (PF 1.33, WR 47.70%, DD 10.39%, daily 1.00%, 174 tr, prop PASS). WF 3/4, agg 2.35%; MC P12/P8/P10 0.17/0.81/0.77; stability 96% (stable); flags: none.

![DAXEUR 5m equity](orb_11sym/charts/DAXEUR_5m_equity.png)
![DAXEUR 5m drawdown](orb_11sym/charts/DAXEUR_5m_drawdown.png)

**2. NDXUSD 15m — ROBUST.** Params `15m/0.00/1.0/6.0/90m/prev_ny/BUY`. IS 73.45% (PF 1.54, WR 51.77%, DD 8.50%, daily 1.98%, 226 tr); OOS 13.80% (PF 1.28, WR 53.92%, DD 6.46%, daily 1.31%, 102 tr, prop PASS). WF 3/4, agg 12.79%; MC P12/P8/P10 0.15/0.68/0.61; stability 92% (stable); flags: none.

![NDXUSD 15m equity](orb_11sym/charts/NDXUSD_15m_equity.png)
![NDXUSD 15m drawdown](orb_11sym/charts/NDXUSD_15m_drawdown.png)

**3. NDXUSD 5m — PROMISING.** Params `5m/0.00/1.0/6.0/90m/prev_ny/BUY`. IS 111.42% (PF 1.50, WR 42.15%, DD 8.54%, daily 1.40%, 223 tr); OOS 9.37% (PF 1.14, WR 35.64%, DD 8.56%, daily 1.11%, 101 tr, prop PASS). WF 3/4, agg 13.20%; MC P12/P8/P10 0.55/0.55/0.49; stability 75% (stable); flags: MC_P12_GT_50PCT.

![NDXUSD 5m equity](orb_11sym/charts/NDXUSD_5m_equity.png)
![NDXUSD 5m drawdown](orb_11sym/charts/NDXUSD_5m_drawdown.png)

**4-5 (short):** NDXUSD 1m [PROMISING] IS 112.1%, OOS 7.0%/101tr, OOS DD 10.5%, WF 1/4, MC P12 0.62, stab 66%; EURUSD 15m [PROMISING] IS 35.7%, OOS 5.3%/33tr, OOS DD 6.9%, WF 2/4, MC P12 0.08, stab 65%. **High OOS but fragile:** DAXEUR 5m OOS 21.9%, WF 3/4, stab 96% (ROBUST); LTCUSD 3m OOS 20.7%, WF 1/4, stab 74% (WEAK); LTCUSD 1m OOS 19.6%, WF 1/4, stab 77% (WEAK).

**Charts/trades:** 44 cells x equity + drawdown in `results/orb_11sym/charts/<SYMBOL>_<TF>_{equity,drawdown}.png` (red dotted line = IS/OOS split); best trades in `results/orb_11sym/trades/`.

## 8. Limitations and files

- Bid OHLC only; ask modelled by fixed spread from `scalp_engine.py` and slippage = spread/6; no real spread history, tick fills or broker contract specs. No volume: VWAP is equal-weight typical price and non-binding on first breakout. Previous-session windows are fixed UTC definitions; exchange-hour symbols miss Asia/London bars and those days are blocked. Coarse grid (9,720/5,832 per cell), 43/44 valid cells, OOS 18 months ending 2025-12-30.
- Files in `results/orb_11sym/`: `stage_a_baseline.csv`, `stage_b_filters.csv`, `stage_b_wide.csv`, `stage_c_best.csv`, `validation_mc.csv`, `validation_walkforward.csv`, `walkforward_folds.csv`, `validation_stability.csv`, `stability_neighbors.csv`, `overfitting_assessment.csv`, `vwap_verification.csv`, `vwap_combo_audit.csv`, `vwap_stage_c_audit.csv`, `vwap_check.json`, `manifest.json`, `charts/` (88 PNGs), `trades/` (88 CSVs), `run.log`. Code: `python/orb_11sym_engine.py`, `python/run_orb_11sym.py`, `python/make_report_orb_11sym.py`, `python/verify_orb_vwap.py`.

## 9. خلاصه فارسی

- **داده:** بید ۱ دقیقه‌ای Dukascopy، ۱۱ نماد، ۲۰۲۱ تا ۲۰۲۵-۱۲-۳۰؛ درون‌نمونه تا ۲۰۲۴-۰۶-۳۰ و هولداوت قفل‌شده تا ۲۰۲۵-۱۲-۳۰؛ انتخاب فقط درون‌نمونه. VWAP به دلیل نبود حجم، میانگین ساده قیمت تیپیکال `(H+L+C)/3` است.
- **مرحله A:** حالت اصلی (رنج ۳۰ دقیقه، بافر ۰، SL 2xOR، TP 2.5xSL، خروج ۹۰ دقیقه قبل از سشن، بدون فیلتر). فقط **۱۲ سلول از ۴۴** در هر دو دوره مثبت‌اند: NDXUSD، SPXUSD و DAXEUR در هر چهار تایم‌فریم.
- **مرحله B و VWAP:** در baseline (بافر صفر) VWAP در هیچ‌یک از ۴۴ سلول معامله‌ای بلاک نمی‌کند (۰ بلاک؛ ساختاری، نه باگ). پرچم فیلتر واقعاً در کرنل مصرف می‌شود (اجبار VWAP به ۱e9: معاملات BUY حذف، ۱۲۷۵ به ۶۰۵). در بافر مثبت اثر دارد: Stage C LTCUSD 3m یک معامله IS را بلاک می‌کند (IS با VWAP +۱۹٫۶۱٪/۸۲ معامله، بدون VWAP +۱۵٫۳۷٪/۸۳ معامله؛ ۱۲ تریگر خام نقض VWAP). بهترین فیلتر تکی هولداوت: NY روز قبل (۲۴ سلول مثبت) و HTF1؛ ترکیب VWAP+HTF1+NY در ۳۲ سلول مثبت است.
- **مرحله C:** ۹۷۲۰ ترکیب در سلول‌های ۱/۳/۵ دقیقه و ۵۸۳۲ در ۱۵ دقیقه (۳۸۴۹۱۲ کل)، ۴۳/۴۴ معتبر (DSHUSD 1m نامعتبر). **اعتبارسنجی:** FAIL_OOS=16، FAIL_PROP_OOS=13، NO_VALID_CONFIG=1، PROMISING=6، ROBUST=2، WEAK=6. **ROBUST:** DAXEUR 5m، NDXUSD 15m. **PROMISING:** NDXUSD 1m, NDXUSD 5m, DAXEUR 1m, DAXEUR 3m, EURUSD 15m, ETHUSD 5m.
- **بهترین‌ها:** DAXEUR 5m (ROBUST): IS 59.8%، OOS 21.9%، DD 10.4%، 174 معامله; NDXUSD 15m (ROBUST): IS 73.5%، OOS 13.8%، DD 6.5%، 102 معامله; NDXUSD 5m (PROMISING): IS 111.4%، OOS 9.4%، DD 8.6%، 101 معامله; NDXUSD 1m (PROMISING): IS 112.1%، OOS 7.0%، DD 10.5%، 101 معامله; EURUSD 15m (PROMISING): IS 35.7%، OOS 5.3%، DD 6.9%، 33 معامله.
- **هشدار:** LTCUSD 3m/1m با OOS حدود ۲۰٪ فقط ۱ فولد از ۴ مثبت دارند و شکننده‌اند؛ DSHUSD با IS بالا در هولداوت منفی است. انتخاب از ~۱۰ هزار ترکیب در هر سلول و هولداوت ۱۸ ماهه، تضمین سود آینده نیست.

