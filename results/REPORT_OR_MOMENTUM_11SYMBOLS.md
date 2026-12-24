# Opening Range MOMENTUM — 11 symbols x 1m/3m/5m/15m

**Data and split.** Dukascopy 1-minute bid OHLC, 11 symbols, 2021-01-01..2025-12-30 (the data end on 2025-12-30; no 2025-12-31 bars). **IS 2021-01-01..2024-06-30**, **locked holdout 2024-07-01..2025-12-30**; all selection uses IS only. No volume data, so session VWAP is the equal-weight typical price `(H+L+C)/3`. Costs follow the repo: EURUSD/XAUUSD/XAGUSD $4.20 per lot round turn; indices/oil/crypto zero commission; spread half per side; slippage = spread/6; swap 0.015%/day; account $10,000.

**Time zone and DST.** All timestamps are UTC epoch milliseconds. The primary open is built for each calendar date with Python `zoneinfo` for `America/New_York`: 09:30 is **14:30 UTC in EST** and **13:30 UTC in EDT**. The clock change follows each date's US DST rule. The own-session-open variant uses the local session open already converted to UTC: 08:00 London (EURUSD/XAUUSD/XAGUSD/BRNUSD), 09:00 Berlin (DAXEUR), 00:00 UTC (ETHUSD/LTCUSD/DSHUSD), 09:30 ET (NDXUSD/SPXUSD/DJIUSD).

**Rule implementation (exact choices).** Bars are TF bars aligned to session open. The range takes TF bars whose open is in `[start, start+range_min)`. A range needs at least two TF bars so an opposite-colour key candle can exist; on 5m and 15m cells the 5m preset therefore uses the first two TF bars (10m / 30m effective). Range direction is BULLISH if last range bar close > first range bar open, else BEARISH. In a bullish range the highest bearish range candle gives breakout high and invalidation low; in a bearish range the lowest bullish range candle gives breakout low and invalidation high. Breakout dot = first close beyond line in range direction. Retest dot = a later bar that touches the line (low <= line for long, high >= line for short). Baseline requires a retest; Stage C tests retest on/off. Entry is the close of the first momentum candle after breakout (and after retest when required): close beyond line, rejection wick >= (Wick/Body)*body AND >= (Wick Ratio)*opposite wick. Stop = ATR(14)*multiplier (candle low/high + 0.25 tick mode is also coded; baseline and grid use ATR). Target = RR * stop distance. Counter close through the invalidation line cancels the setup. One trade per day per symbol; exit at session close minus exit offset when stop/target are not hit. **Sizing:** baseline uses fixed 10 contracts (10 x symbol lot size, capped at the initial 10k account leverage 1:100 or 1:10); Stage C also tests fixed 1% dollar risk.

**Result in one page.**
- **Stage A baseline:** positive on both IS and holdout in **5/44** cells with the primary 09:30 ET open: NDXUSD 1m/5m, SPXUSD 15m, DAXEUR 15m, ETHUSD 15m. With the own session open variant, **4/44** cells are positive in both (ETHUSD 15m fails in IS). Fixed 10 contracts is too large for a 10k account on EURUSD, XAUUSD and XAGUSD: several baseline cells hit daily loss >100% and end at -100% after account blow-up; numbers are shown as they are, not hidden.
- **Stage B filters:** on the baseline preset, no filter makes all cells positive. Average holdout net across 44 cells improves from -35.0% (none) to -2.1% (prev NY), -5.0% (VWAP+HTF1+prev NY, 18/44 positive) and -6.2% (combo_all, 19/44 positive), but trade counts fall to about 11-13 per cell. VWAP alone averages -27.2% (8/44 positive).
- **Stage C optimization:** **38,880 configs/cell, 1,710,720 total** (including fixed 10 or 1% risk sizing; see Section 3). **44/44 cells have a valid IS config** (>=30 IS trades, IS max DD <12%, IS daily loss <5%, zero 5%-breach days). 26 best configs use 1% risk sizing and 18 use fixed 10 contracts.
- **Validation verdicts (44):** FAIL_PROP_OOS=38, PROMISING=2, WEAK=4. **ROBUST:** none. **PROMISING:** DAXEUR 5m, SPXUSD 1m. **WEAK:** DJIUSD 15m, XAGUSD 5m, XAGUSD 15m, LTCUSD 5m. The other **38 cells are FAIL_PROP_OOS** because holdout max DD or daily loss breaks the prop limits, although many still have positive holdout net. No cell passes all robustness checks; the holdout is one 18-month sample.
- **Plain conclusion:** the momentum preset is not a broad edge. The best validated cell is DAXEUR 5m (IS +102.8%, holdout +93.1%, DD 8.6%, 47 holdout trades, stable 93%), but its walk-forward is only 1/4 positive. SPXUSD 1m is second (IS +64.3%, OOS +8.0%, DD 7.9%, 60 OOS trades, WF 2/4). Treat all results as sample-specific and high risk.

## 1. Stage A — showcase baseline (09:30 ET and own session open)

Baseline preset: range 5m, Wick/Body 0.09, Wick Ratio 1.5, ATR(14) stop 1.4x, RR 2:1, fixed 10 contracts, retest required, BOTH, one trade/day, exit at session close. `IS`/`OOS` = `Net%/PF/WR%/DD%/Tr`; `AvgD$` = net USD / calendar days. Full metrics (including own-open IS/OOS/full, net USD, PF, WR, DD, trades, AvgD$) are in `stage_a_baseline.csv`.

|Cell|ET IS Net/PF/WR/DD/Tr|ET OOS Net/PF/WR/DD/Tr|ET both|Own IS Net%|Own OOS Net%|Own both|
|---|---|---|:-:|---:|---:|:-:|
|NDXUSD 1m|1/1.0/34/54/328|15/1.1/36/36/132|Y|1|15|Y|
|NDXUSD 3m|7/1.0/33/56/161|-54/0.8/32/61/62|-|7|-54|-|
|NDXUSD 5m|32/1.1/35/36/147|74/1.5/40/23/57|Y|32|74|Y|
|NDXUSD 15m|210/1.5/50/25/137|-100/0.5/35/101/43|-|210|-100|-|
|DJIUSD 1m|-100/0.8/27/101/146|-100/0.6/22/113/69|-|-100|-100|-|
|DJIUSD 3m|95/1.2/36/39/170|-100/0.6/28/103/50|-|95|-100|-|
|DJIUSD 5m|-100/0.8/35/101/72|-100/0.4/20/105/25|-|-100|-100|-|
|DJIUSD 15m|-100/0.6/36/105/42|-100/0.3/27/101/22|-|-100|-100|-|
|SPXUSD 1m|-21/0.8/27/23/316|-21/0.6/27/22/127|-|-21|-21|-|
|SPXUSD 3m|-2/1.0/31/12/170|-14/0.7/27/14/67|-|-2|-14|-|
|SPXUSD 5m|-5/0.9/33/16/147|-13/0.7/27/14/48|-|-5|-13|-|
|SPXUSD 15m|2/1.0/43/15/138|20/1.4/42/13/59|Y|2|20|Y|
|DAXEUR 1m|-45/0.8/29/59/294|-20/0.8/28/32/132|-|-39|-42|-|
|DAXEUR 3m|56/1.3/37/22/156|-26/0.8/36/43/66|-|-41|-46|-|
|DAXEUR 5m|-32/0.8/40/50/118|15/1.2/49/14/55|-|-100|29|-|
|DAXEUR 15m|32/1.6/56/14/75|9/1.2/53/21/32|Y|7|31|Y|
|EURUSD 1m|-100/0.2/11/102/47|-100/0.3/14/104/51|-|-100|-100|-|
|EURUSD 3m|-100/0.4/17/102/35|-65/0.8/33/86/64|-|-100|-63|-|
|EURUSD 5m|-100/0.3/17/101/24|-100/0.2/15/102/20|-|-100|-29|-|
|EURUSD 15m|-100/0.2/21/101/28|-100/0.5/32/105/41|-|-100|5|-|
|XAUUSD 1m|-100/0.2/8/108/13|117/1.1/36/43/148|-|-100|-100|-|
|XAUUSD 3m|-100/0.8/31/102/51|-100/0.4/17/109/12|-|-100|73|-|
|XAUUSD 5m|-100/0.2/36/103/11|-100/0.0/0/109/7|-|-100|9|-|
|XAUUSD 15m|-100/0.7/45/101/47|-100/0.6/38/104/26|-|-100|-100|-|
|XAGUSD 1m|-100/0.0/0/131/4|-100/0.3/11/109/9|-|-100|-100|-|
|XAGUSD 3m|-100/0.4/17/101/6|-100/0.2/33/108/6|-|-100|-100|-|
|XAGUSD 5m|-100/0.0/0/120/3|-100/0.9/33/104/43|-|-100|-100|-|
|XAGUSD 15m|-100/0.5/43/107/7|-100/0.6/35/117/20|-|-100|-100|-|
|BRNUSD 1m|-0/0.9/28/0/302|-0/0.5/17/0/109|-|-2|-1|-|
|BRNUSD 3m|-0/0.8/29/0/161|-0/0.7/25/0/61|-|-1|-0|-|
|BRNUSD 5m|-1/0.8/28/1/155|-0/0.8/35/0/62|-|-1|-0|-|
|BRNUSD 15m|-0/0.9/44/1/93|-0/0.7/40/0/47|-|-2|-1|-|
|ETHUSD 1m|-62/0.6/18/64/375|-46/0.5/22/46/181|-|-68|-35|-|
|ETHUSD 3m|-16/0.9/23/32/218|-10/0.9/27/24/102|-|-31|-40|-|
|ETHUSD 5m|-7/1.0/30/40/252|-40/0.6/26/40/98|-|-84|-12|-|
|ETHUSD 15m|7/1.0/34/47/198|21/1.2/37/23/82|Y|-68|46|-|
|LTCUSD 1m|-1/0.8/27/2/201|-1/0.7/26/1/98|-|-1|-1|-|
|LTCUSD 3m|-2/0.6/24/2/110|-0/1.0/31/1/51|-|-2|-1|-|
|LTCUSD 5m|-1/0.8/29/2/143|-0/1.0/32/0/57|-|-3|-1|-|
|LTCUSD 15m|-1/0.9/37/3/131|0/1.0/39/1/85|-|-4|1|-|
|DSHUSD 1m|-9/0.4/27/10/307|-1/0.6/19/1/144|-|-7|-1|-|
|DSHUSD 3m|-3/0.7/25/3/208|-1/0.5/25/1/71|-|-3|-0|-|
|DSHUSD 5m|-5/0.6/27/5/213|-1/0.5/21/1/61|-|-2|-1|-|
|DSHUSD 15m|-4/0.8/32/8/193|-0/0.8/23/1/64|-|-14|0|-|

**Positive on both IS and holdout, 09:30 ET (5/44):** NDXUSD 1m, NDXUSD 5m, SPXUSD 15m, DAXEUR 15m, ETHUSD 15m.
**Positive on both IS and holdout, own session open (4/44):** NDXUSD 1m, NDXUSD 5m, SPXUSD 15m, DAXEUR 15m.

## 2. Stage B — filters on the baseline preset

Filters are applied at the momentum-candle close on top of the baseline setup and exit. Rules: **VWAP** = close above prior-bar session VWAP for long, below for short (equal-weight typical price; no volume data). **H1/H2/H3** = last completed 15m/30m/60m bar (30m/60m/60m for the 15m cell) is bullish for long or bearish for short, with close > EMA20 and close > open (reverse for short). **NY/Lo/As** = previous session's fixed-UTC NY (12:00-21:00), London (07:00-12:00), Asia (00:00-07:00) high/low breakout. **DHL** = previous day high/low. **DCl** = previous day close. **VH1** = VWAP+H1; **VH1NY** = VWAP+H1+NY; **All** = VWAP+H1+NY+DHL. A day is skipped when the selected side fails (no opposite-side substitution).

Table values are **holdout net %**; `!` = fewer than 30 OOS trades; `-` = no trades. Full IS/OOS/full net, PF, WR, DD and trades for all 572 rows are in `stage_b_filters.csv`.

|Cell|Base|VWAP|H1|H2|H3|NY|Lo|As|DHL|DCl|VH1NY|All|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|NDXUSD 1m|15|16|3|-50|-21|-2|-18|-9|-6|6|12!|12!|
|NDXUSD 3m|-54|-32|-30!|-43!|-16!|46!|28!|58!|46!|-8|23!|23!|
|NDXUSD 5m|74|80|18!|47!|109!|54!|90|93|54!|35|20!|20!|
|NDXUSD 15m|-100|-83|-9!|34|34|1!|-37|-39|1!|-100!|12!|12!|
|DJIUSD 1m|-100|-100|-84|-35|-22|-67|-100|-100|-70|-100|-22!|-22!|
|DJIUSD 3m|-100|-100|-81!|-63!|-50!|-22!|-28!|-15!|-41!|-81|-39!|-39!|
|DJIUSD 5m|-100!|-100!|-34!|-41!|-34!|-23!|-37!|-49!|-23!|-71|10!|10!|
|DJIUSD 15m|-100!|7|46!|-22!|-22!|-6!|-47|-13!|2!|-84|30!|30!|
|SPXUSD 1m|-21|-16|2|-1|-0|-6|-7|-7|-6|-12|-2!|-2!|
|SPXUSD 3m|-14|-17|-1|1!|-0!|7!|1|3|7!|-5|-4!|-4!|
|SPXUSD 5m|-13|-5|-11!|-9!|-4!|9!|3!|4!|8!|-6|4!|4!|
|SPXUSD 15m|20|24|19!|18!|18!|32!|21|23|34!|24|27!|27!|
|DAXEUR 1m|-20|-3|14|15|8|-3|-11|-15|-5|-1|-2!|2!|
|DAXEUR 3m|-26|-23|-27!|-5!|3!|-13!|-11!|-10!|-2!|-6|-22!|-25!|
|DAXEUR 5m|15|-9|6!|-13!|-14!|4!|4!|3!|8!|-8|1!|2!|
|DAXEUR 15m|9|-3!|3!|8!|8!|8!|0!|16!|8!|22!|8!|1!|
|EURUSD 1m|-100|-100|-32|-67|-84|-81|-89|-92|-79|-100|-23!|-14!|
|EURUSD 3m|-65|22|-16!|-10!|26!|56!|66!|86!|50!|23|-5!|-5!|
|EURUSD 5m|-100!|-100!|-100!|-100!|-98!|-63!|-57!|-68!|-43!|-100!|-27!|-20!|
|EURUSD 15m|-100|-100|-35!|-53!|-53!|-48!|-74!|-82!|-76!|-100!|-23!|-41!|
|XAUUSD 1m|117|184|-43|4|68|136|130|125|84|163|45!|30!|
|XAUUSD 3m|-100!|-100|-100!|-100!|82!|157!|76|0!|69!|132|78!|49!|
|XAUUSD 5m|-100!|-100!|-100!|-100!|-100!|-100!|-100!|-100!|-100!|-100!|-68!|-68!|
|XAUUSD 15m|-100!|-100!|111|50!|50!|83!|-100!|23|42|-100!|20!|20!|
|XAGUSD 1m|-100!|-100!|-100!|-100!|-100!|-100!|-100!|-100!|-100!|-100!|-100!|-100!|
|XAGUSD 3m|-100!|-100!|-100!|-100!|-100!|-100!|-100!|-100!|-100!|-100!|-64!|-64!|
|XAGUSD 5m|-100|-100|9!|-100!|-100!|-100!|-100!|-100!|-100!|103|-3!|-3!|
|XAGUSD 15m|-100!|-100!|-100!|-100!|-100!|78!|-100!|-100!|-100!|-100!|-100!|-100!|
|BRNUSD 1m|-0|-0|-0|-0|-0|-0|-0|-0|-0|-0|-0!|-0!|
|BRNUSD 3m|-0|-0|0!|-0!|-0!|-0!|-0!|-0!|-0!|-0|-0!|-0!|
|BRNUSD 5m|-0|-0|-0|-0!|-0!|-0!|-0|-0|-0!|-0|-0!|-0!|
|BRNUSD 15m|-0|-0|-0!|-0!|-0!|0!|0!|0!|0!|0!|0!|0!|
|ETHUSD 1m|-46|-28|-22|-25|-6|-11|-13|-12|-10!|-27|-3!|-2!|
|ETHUSD 3m|-10|-22|-15|-9|-18|-6!|-9|-11!|-6!|-17|-1!|-2!|
|ETHUSD 5m|-40|3|-9|-16|-7|-5!|-22|-21|-2!|12|-5!|-7!|
|ETHUSD 15m|21|13|7|31|31|1!|24|27|4!|23|4!|1!|
|LTCUSD 1m|-1|-0|-0|-0!|-0|-0!|-0|-0|-0!|-0|0!|0!|
|LTCUSD 3m|-0|-0|0!|-0!|0!|-0!|-0!|-0!|-0!|-1!|0!|0!|
|LTCUSD 5m|-0|-0|-0!|-0!|-1!|-0!|-0|-1!|-0!|-1|-0!|-0!|
|LTCUSD 15m|0|-0|-1|0|0|-1|-1|-1|-0!|-1|-1!|-0!|
|DSHUSD 1m|-1|-0|-0|-0|-0|-0|-0|0|-0!|-0|-0!|-0!|
|DSHUSD 3m|-1|-0|-1!|-0!|-0!|-0!|-1!|-0!|-0!|-0|-0!|-0!|
|DSHUSD 5m|-1|-0|-1!|-0!|-0!|-0!|-0!|-0!|-0!|-0!|0!|0!|
|DSHUSD 15m|-0|-0|1!|-0!|-0!|-0!|-0!|-1!|-0!|-0!|-0!|-0!|

**Across 44 cells (avg OOS net% / OOS-positive / avg OOS trades):** `none` -35.0/8/65; `vwap` -27.2/8/47; `htf1` -18.5/14/30; `htf2` -21.7/10/26; `htf3` -11.7/13/26; `prev_ny` -2.1/15/22; `prev_london` -16.3/12/31; `prev_asia` -13.3/14/30; `prev_day_hl` -10.3/15/19; `prev_day_close` -17.9/11/42; `combo_vwap_htf1` -20.3/11/25; `combo_vwap_htf1_prevny` -5.0/18/13; `combo_all` -6.2/19/11.

## 3. Stage C — optimization on IS only

Grid per cell: range {5,15,30,60} x Wick/Body {0.05,0.09,0.20} x Wick Ratio {1.0,1.5} x retest {0,1} x ATR mult {0.8,1.4,2.0} x RR {1.5,2,3} x exit offset {0,60,180} x filters {none,vwap,htf1,prev_ny,combo_vwap_htf1_prevny} x mode {BOTH,BUY,SELL} x sizing {fixed 10 contracts, 1% risk} = **38,880 configs/cell**, **1,710,720 total**. Selection: IS only; gate >=30 IS trades, IS max DD <12%, IS daily loss <5%, zero 5%-breach days; score = IS net% - 3*max(0,DD-8) - 3*max(0,daily-4). Full coarse grid, no GA. `IS` = Net%/DD%/Tr; `OOS` = Net%/PF/DD%/Tr; `V`=valid. Params order: `range/wb/wr/retest/atr/rr/exit/filter/mode/sizing`.

|Cell|Params|IS|OOS|V|
|---|---|---|:-:|:-:|
|NDXUSD 1m|15/0.09/1.0/0/2.0/3.0/180/htf1/BUY/fixed|152/11/119|35/1.2/28/58|Y|
|NDXUSD 3m|15/0.05/1.5/0/2.0/1.5/0/htf1/BUY/fixed|173/11/139|10/1.0/43/63|Y|
|NDXUSD 5m|30/0.20/1.5/1/1.4/3.0/60/htf1/BUY/fixed|172/9/76|-7/0.9/54/44|Y|
|NDXUSD 15m|60/0.05/1.5/1/0.8/3.0/0/prev_ny/BUY/fixed|96/11/57|15/1.2/29/27|Y|
|DJIUSD 1m|60/0.05/1.0/1/1.4/3.0/0/htf1/SELL/fixed|65/11/38|-10/0.8/29/21|Y|
|DJIUSD 3m|15/0.09/1.5/0/0.8/3.0/180/prev_ny/BUY/fixed|123/11/81|-15/0.8/49/34|Y|
|DJIUSD 5m|5/0.05/1.5/0/1.4/3.0/0/prev_ny/BUY/fixed|166/11/31|-20/0.7/54/13|Y|
|DJIUSD 15m|60/0.20/1.0/1/0.8/3.0/60/prev_ny/SELL/risk|14/5/39|2/1.2/4/16|Y|
|SPXUSD 1m|15/0.20/1.0/0/2.0/3.0/180/htf1/BUY/risk|64/10/114|8/1.2/8/60|Y|
|SPXUSD 3m|5/0.05/1.0/0/2.0/3.0/60/vwap/BOTH/fixed|76/8/243|-2/1.0/13/96|Y|
|SPXUSD 5m|5/0.05/1.0/0/2.0/3.0/0/none/BUY/fixed|57/8/112|24/1.6/21/50|Y|
|SPXUSD 15m|5/0.20/1.0/0/1.4/3.0/0/none/BOTH/fixed|43/11/215|-4/1.0/20/106|Y|
|DAXEUR 1m|5/0.20/1.0/1/1.4/3.0/0/prev_ny/SELL/fixed|42/8/39|-10/0.5/11/17|Y|
|DAXEUR 3m|5/0.09/1.5/0/2.0/3.0/0/none/BUY/fixed|160/7/119|17/1.2/14/41|Y|
|DAXEUR 5m|15/0.20/1.0/0/2.0/3.0/0/htf1/BUY/fixed|103/7/98|93/2.7/9/47|Y|
|DAXEUR 15m|5/0.20/1.0/1/2.0/1.5/0/vwap/BOTH/fixed|43/6/48|-5/0.9/25/27|Y|
|EURUSD 1m|30/0.20/1.0/1/0.8/3.0/60/prev_ny/SELL/risk|-1/6/30|-16/0.0/16/15|Y|
|EURUSD 3m|15/0.05/1.5/1/1.4/3.0/0/combo_vwap_htf1_prevny/BUY/risk|6/6/34|-3/0.6/5/10|Y|
|EURUSD 5m|15/0.20/1.5/1/1.4/3.0/60/prev_ny/SELL/risk|9/4/35|-6/0.3/6/13|Y|
|EURUSD 15m|60/0.09/1.5/0/2.0/2.0/0/combo_vwap_htf1_prevny/BUY/risk|-1/2/53|-3/0.5/3/23|Y|
|XAUUSD 1m|60/0.20/1.0/1/2.0/2.0/0/combo_vwap_htf1_prevny/BOTH/risk|12/7/42|-11/0.5/13/31|Y|
|XAUUSD 3m|30/0.20/1.5/0/2.0/2.0/0/combo_vwap_htf1_prevny/BOTH/risk|11/5/106|-6/0.8/15/50|Y|
|XAUUSD 5m|30/0.05/1.0/0/1.4/3.0/60/combo_vwap_htf1_prevny/BUY/risk|29/3/63|-7/0.7/11/38|Y|
|XAUUSD 15m|60/0.09/1.0/0/1.4/1.5/0/combo_vwap_htf1_prevny/BUY/risk|3/4/50|-2/0.8/6/39|Y|
|XAGUSD 1m|30/0.09/1.5/0/2.0/1.5/0/combo_vwap_htf1_prevny/BUY/risk|-8/10/38|-5/0.6/9/19|Y|
|XAGUSD 3m|15/0.20/1.5/1/2.0/1.5/0/combo_vwap_htf1_prevny/BUY/risk|-2/8/41|-8/0.4/9/20|Y|
|XAGUSD 5m|15/0.05/1.5/1/2.0/1.5/0/combo_vwap_htf1_prevny/BUY/risk|-4/7/32|1/1.1/6/16|Y|
|XAGUSD 15m|5/0.20/1.0/0/2.0/1.5/0/prev_ny/BUY/risk|-3/5/37|1/1.1/5/30|Y|
|BRNUSD 1m|15/0.20/1.5/0/2.0/3.0/0/prev_ny/SELL/risk|17/8/52|-12/0.5/12/32|Y|
|BRNUSD 3m|15/0.05/1.5/1/1.4/3.0/0/prev_ny/SELL/risk|8/3/33|-4/0.7/7/23|Y|
|BRNUSD 5m|5/0.05/1.0/1/0.8/3.0/0/vwap/SELL/risk|27/6/54|-16/0.3/16/25|Y|
|BRNUSD 15m|5/0.20/1.5/0/2.0/3.0/0/none/SELL/risk|18/5/83|-15/0.2/16/42|Y|
|ETHUSD 1m|60/0.20/1.5/1/2.0/1.5/0/prev_ny/BOTH/fixed|12/4/46|-9/0.7/12/34|Y|
|ETHUSD 3m|15/0.20/1.5/1/2.0/3.0/60/htf1/SELL/fixed|42/12/93|12/1.2/18/52|Y|
|ETHUSD 5m|30/0.20/1.0/0/1.4/3.0/0/vwap/BUY/fixed|74/9/202|26/1.3/13/85|Y|
|ETHUSD 15m|5/0.05/1.5/1/2.0/1.5/0/prev_ny/SELL/fixed|75/5/33|-2/0.9/9/8|Y|
|LTCUSD 1m|5/0.20/1.0/0/2.0/2.0/0/htf1/SELL/risk|10/8/56|-14/0.3/14/23|Y|
|LTCUSD 3m|60/0.05/1.5/1/2.0/3.0/60/combo_vwap_htf1_prevny/BOTH/risk|16/8/48|-8/0.6/11/29|Y|
|LTCUSD 5m|5/0.09/1.0/0/2.0/3.0/180/htf1/SELL/risk|17/7/51|11/1.6/7/26|Y|
|LTCUSD 15m|5/0.20/1.5/1/2.0/3.0/180/vwap/SELL/risk|25/5/42|-3/0.8/5/32|Y|
|DSHUSD 1m|60/0.20/1.0/0/2.0/3.0/0/htf1/SELL/risk|170/10/64|-19/0.2/22/30|Y|
|DSHUSD 3m|60/0.05/1.5/0/1.4/3.0/180/none/SELL/risk|343/10/171|-23/0.6/29/76|Y|
|DSHUSD 5m|60/0.05/1.5/0/2.0/3.0/60/none/SELL/risk|225/10/206|-24/0.6/30/91|Y|
|DSHUSD 15m|60/0.05/1.0/0/1.4/3.0/180/none/SELL/risk|340/11/270|-16/0.7/22/110|Y|

All 44 cells have a valid config. **26/44** best configs choose 1% risk sizing and **18/44** choose fixed 10 contracts. Full IS/OOS/full net USD, PF, WR, DD, trades, AvgD$ and grid counts are in `stage_c_best.csv`. No cell has zero valid trades.

## 4. Validation and overfitting assessment

**Methods.** (1) **Anchored walk-forward, IS only, no look-ahead:** 4 expanding-train folds (train ends 2022-06-30, 2022-12-31, 2023-06-30, 2023-12-31), each tests the next 6 months; refit on a 1,296-config grid (ranges 5/15/60, wb .09/.20, wr 1/1.5, retest on/off, ATR 0.8/1.4/2, RR 1.5/2/3, exit 0, filters none/htf1/VWAP+HTF1+prev NY, BOTH, fixed 10 or 1% risk), same IS gate. (2) **Monte Carlo:** 1,000 bootstrap resamples of OOS trade PnL; P12=P(max DD>=12%), P8/P10=P(net>=8%/10%). (3) **Stability:** one-at-a-time neighbour configs (adjacent range, wb, wr, retest, ATR, RR, exit, filter, mode, sizing); stable = >=60% IS-positive peers, >=60% OOS-positive peers and best OOS positive. (4) **Verdicts:** ROBUST = IS+ OOS+, >=30 OOS trades, OOS prop pass, >=3/4 WF, stable, MC P12<=0.50; PROMISING = OOS+, >=30 OOS trades, OOS prop pass and (>=2/4 WF or stable); FAIL_PROP_OOS = OOS prop fail; WEAK/FAIL_OOS otherwise.

|Cell|WF|MC P12/P8/P10|Stab%|Verdict|
|---|---|---|---:|---|
|NDXUSD 1m|0/4 -37%|0.98/0.67/0.66|69|FAIL_PROP_OOS|
|NDXUSD 3m|1/4 -23%|1.00/0.49/0.48|67|FAIL_PROP_OOS|
|NDXUSD 5m|1/4 -18%|0.99/0.38/0.36|47|FAIL_PROP_OOS|
|NDXUSD 15m|1/4 -13%|0.92/0.56/0.54|79|FAIL_PROP_OOS|
|DJIUSD 1m|2/4 -28%|0.98/0.30/0.28|20|FAIL_PROP_OOS|
|DJIUSD 3m|1/4 -1%|0.98/0.27/0.25|38|FAIL_PROP_OOS|
|DJIUSD 5m|1/4 -16%|0.98/0.22/0.20|27|FAIL_PROP_OOS|
|DJIUSD 15m|1/4 -6%|0.01/0.12/0.06|53|WEAK|
|SPXUSD 1m|2/4 -0%|0.34/0.47/0.42|80|PROMISING|
|SPXUSD 3m|2/4 -23%|0.90/0.35/0.32|33|FAIL_PROP_OOS|
|SPXUSD 5m|2/4 1%|0.33/0.81/0.79|93|FAIL_PROP_OOS|
|SPXUSD 15m|3/4 22%|0.92/0.32/0.28|53|FAIL_PROP_OOS|
|DAXEUR 1m|1/4 -7%|0.64/0.01/0.01|13|FAIL_PROP_OOS|
|DAXEUR 3m|2/4 -13%|0.84/0.58/0.57|80|FAIL_PROP_OOS|
|DAXEUR 5m|1/4 -12%|0.33/0.99/0.99|93|PROMISING|
|DAXEUR 15m|2/4 12%|0.84/0.33/0.30|57|FAIL_PROP_OOS|
|EURUSD 1m|0/4 -83%|1.00/0.00/0.00|0|FAIL_PROP_OOS|
|EURUSD 3m|1/4 -6%|0.00/0.03/0.00|6|FAIL_PROP_OOS|
|EURUSD 5m|2/4 0%|0.01/0.00/0.00|12|FAIL_PROP_OOS|
|EURUSD 15m|0/4 -10%|0.00/0.00/0.00|0|FAIL_PROP_OOS|
|XAUUSD 1m|2/4 -4%|0.58/0.00/0.00|7|FAIL_PROP_OOS|
|XAUUSD 3m|2/4 -2%|0.48/0.03/0.02|19|FAIL_PROP_OOS|
|XAUUSD 5m|2/4 1%|0.40/0.02/0.01|12|FAIL_PROP_OOS|
|XAUUSD 15m|0/4 -7%|0.04/0.02/0.01|44|FAIL_PROP_OOS|
|XAGUSD 1m|0/4 -100%|0.07/0.00/0.00|0|FAIL_PROP_OOS|
|XAGUSD 3m|0/4 -100%|0.21/0.00/0.00|13|FAIL_PROP_OOS|
|XAGUSD 5m|0/4 -100%|0.00/0.05/0.02|40|WEAK|
|XAGUSD 15m|0/4 -10%|0.00/0.02/0.00|43|WEAK|
|BRNUSD 1m|1/4 -10%|0.71/0.01/0.00|0|FAIL_PROP_OOS|
|BRNUSD 3m|0/4 -23%|0.27/0.05/0.03|6|FAIL_PROP_OOS|
|BRNUSD 5m|1/4 -12%|0.89/0.00/0.00|7|FAIL_PROP_OOS|
|BRNUSD 15m|2/4 -0%|0.85/0.00/0.00|0|FAIL_PROP_OOS|
|ETHUSD 1m|1/4 -4%|0.59/0.03/0.01|7|FAIL_PROP_OOS|
|ETHUSD 3m|1/4 -13%|0.69/0.56/0.52|56|FAIL_PROP_OOS|
|ETHUSD 5m|1/4 -15%|0.84/0.71/0.69|81|FAIL_PROP_OOS|
|ETHUSD 15m|2/4 7%|0.24/0.16/0.12|50|FAIL_PROP_OOS|
|LTCUSD 1m|1/4 -12%|0.79/0.00/0.00|0|FAIL_PROP_OOS|
|LTCUSD 3m|0/4 -14%|0.49/0.02/0.01|7|FAIL_PROP_OOS|
|LTCUSD 5m|2/4 -5%|0.04/0.60/0.52|67|WEAK|
|LTCUSD 15m|0/4 -18%|0.10/0.04/0.02|29|FAIL_PROP_OOS|
|DSHUSD 1m|0/4 -79%|0.95/0.00/0.00|0|FAIL_PROP_OOS|
|DSHUSD 3m|0/4 -59%|0.97/0.00/0.00|7|FAIL_PROP_OOS|
|DSHUSD 5m|0/4 -36%|0.96/0.01/0.01|0|FAIL_PROP_OOS|
|DSHUSD 15m|1/4 -11%|0.90/0.03/0.01|13|FAIL_PROP_OOS|

**Best 3-5 cells (holdout ranked among valid configs).**
1. **DAXEUR 5m — PROMISING.** Params `15m/0.20/1.0/retest 0/ATR 2.0x/RR 3.0/exit 0m/htf1/BUY/fixed 10`. IS 102.8% (PF 1.97, WR 60.2%, DD 7.4%, 98 tr); OOS 93.1% (PF 2.66, WR 61.7%, DD 8.6%, 47 tr). WF 1/4, agg -12.4%; MC P12/P8/P10 0.33/0.99/0.99; stability 93%; flags: WF_LT_2_OF_4.
2. **NDXUSD 1m — FAIL_PROP_OOS.** Params `15m/0.09/1.0/retest 0/ATR 2.0x/RR 3.0/exit 180m/htf1/BUY/fixed 10`. IS 152.2% (PF 1.71, WR 38.7%, DD 11.2%, 119 tr); OOS 35.0% (PF 1.23, WR 36.2%, DD 28.0%, 58 tr). WF 0/4, agg -36.7%; MC P12/P8/P10 0.98/0.67/0.66; stability 69%; flags: OOS_PROP_FAIL;LOW_OOS_RETENTION;MC_P12_GT_50PCT;WF_LT_2_OF_4.
3. **ETHUSD 5m — FAIL_PROP_OOS.** Params `30m/0.20/1.0/retest 0/ATR 1.4x/RR 3.0/exit 0m/vwap/BUY/fixed 10`. IS 74.3% (PF 1.53, WR 29.2%, DD 8.5%, 202 tr); OOS 25.9% (PF 1.28, WR 25.9%, DD 13.1%, 85 tr). WF 1/4, agg -14.8%; MC P12/P8/P10 0.84/0.71/0.69; stability 81%; flags: OOS_PROP_FAIL;LOW_OOS_RETENTION;MC_P12_GT_50PCT;WF_LT_2_OF_4.
4. **SPXUSD 5m — FAIL_PROP_OOS.** Params `5m/0.05/1.0/retest 0/ATR 2.0x/RR 3.0/exit 0m/none/BUY/fixed 10`. IS 57.2% (PF 1.78, WR 45.5%, DD 7.9%, 112 tr); OOS 24.1% (PF 1.56, WR 46.0%, DD 21.3%, 50 tr). WF 2/4, agg 0.8%; MC P12/P8/P10 0.33/0.81/0.79; stability 93%; flags: OOS_PROP_FAIL;LOW_OOS_RETENTION.
5. **DAXEUR 3m — FAIL_PROP_OOS.** Params `5m/0.09/1.5/retest 0/ATR 2.0x/RR 3.0/exit 0m/none/BUY/fixed 10`. IS 160.4% (PF 2.12, WR 47.9%, DD 7.1%, 119 tr); OOS 16.5% (PF 1.23, WR 41.5%, DD 14.2%, 41 tr). WF 2/4, agg -13.1%; MC P12/P8/P10 0.84/0.58/0.57; stability 80%; flags: OOS_PROP_FAIL;LOW_OOS_RETENTION;MC_P12_GT_50PCT.

![DAXEUR 5m equity](or_momentum/charts/DAXEUR_5m_equity.png)
![DAXEUR 5m drawdown](or_momentum/charts/DAXEUR_5m_drawdown.png)
![SPXUSD 1m equity](or_momentum/charts/SPXUSD_1m_equity.png)
![SPXUSD 1m drawdown](or_momentum/charts/SPXUSD_1m_drawdown.png)

All 44 cells have equity and drawdown charts in `results/or_momentum/charts/` (`<SYMBOL>_<TF>_equity.png`, `_drawdown.png`) and full/OOS trade CSVs in `results/or_momentum/trades/`. Explicit overfitting view: only 2/44 cells are PROMISING and none is ROBUST; 38/44 fail the holdout prop check despite positive net in many; walk-forward aggregate is negative in most cells; MC P12 is above 0.50 in many cells. The optimizer chose from ~39k configs/cell and holdout is 18 months; these results do not guarantee future profit.

## 5. Limitations and files

- Bid OHLC only; fixed spread/slippage model; no real spread history, tick fills, volume or order-book data. The range bar rule extends a one-bar window to two TF bars so an opposite-colour candle exists (5m preset becomes 10m on 5m and 30m on 15m). Sizing fixed 10 contracts is very large for a 10k account on FX/metals and causes account blow-ups in Stage A/B; Stage C adds 1% risk sizing. Exit at session close minus offset; one trade/day; open gaps can exceed stops. Data end 2025-12-30 (requested holdout end 2025-12-31 has no bars).
- Files in `results/or_momentum/`: `stage_a_baseline.csv`, `stage_b_filters.csv`, `stage_c_best.csv`, `validation_walkforward.csv`, `walkforward_folds.csv`, `validation_mc.csv`, `validation_stability.csv`, `stability_neighbors.csv`, `overfitting_assessment.csv`, `manifest.json`, `charts/` (88 PNGs), `trades/` (88 CSVs), `run.log`. Code: `python/or_momentum_engine.py`, `python/or_momentum_kernels.py`, `python/run_or_momentum.py`, `python/make_report_or_momentum.py`.

## 6. خلاصه فارسی

- **داده و زمان:** داده ۱ دقیقه‌ای بید Dukascopy، ۱۱ نماد، ۲۰۲۱ تا ۲۰۲۵-۱۲-۳۰ (داده ۳۱ دسامبر ندارد)؛ درون‌نمونه تا ۲۰۲۴-۰۶-۳۰ و هولداوت قفل‌شده از ۲۰۲۴-۰۷-۰۱. زمان ۰۹:۳۰ نیویورک برای هر تاریخ با `zoneinfo` به UTC تبدیل شد: ۱۴:۳۰ UTC در زمستان و ۱۳:۳۰ UTC در تابستان (قاعده DST آمریکا). نسخه دوم با باز شدن سشن خود نماد اجرا شد: لندن ۰۸:۰۰، برلین ۰۹:۰۰، کریپتو ۰۰:۰۰ UTC، شاخص‌های آمریکا ۰۹:۳۰ ET. چون داده حجم ندارد، VWAP میانگین ساده قیمت تیپیکال است.
- **قاعده:** رنج از ۰۹:۳۰ شروع می‌شود؛ برای اینکه کندل مخالف وجود داشته باشد حداقل دو کندل تایم‌فریم لازم است (بنابراین رنج ۵ دقیقه‌ای در تایم‌فریم ۵ و ۱۵ دقیقه به‌ترتیب ۱۰ و ۳۰ دقیقه مؤثر است). رنج صعودی/نزولی از مقایسه کلوز آخرین کندل با اوپن اولین کندل تعیین می‌شود؛ در رنج صعودی بالاترین کندل نزولی خط شکست/ابطال می‌دهد و در رنج نزولی پایین‌ترین کندل صعودی. ورود روی کلوز کندل مومنتوم پس از شکست (و ری‌تست در حالت پایه) با شرایط ویک/بدن و نسبت ویک؛ حد ضرر ATR(14) ضربدر ضریب، هدف RR برابر فاصله حد ضرر، حداکثر یک معامله در روز. اندازه پایه ۱۰ قرارداد ثابت و در بهینه‌سازی گزینه ریسک ۱٪ هم اضافه شد.
- **مرحله A:** با ۰۹:۳۰ ET فقط **۵ سلول از ۴۴** در هر دو دوره مثبت‌اند: NDXUSD 1m/5m، SPXUSD 15m، DAXEUR 15m، ETHUSD 15m. با باز شدن سشن خود نماد **۴ سلول** (ETHUSD 15m در درون‌نمونه منفی می‌شود). اندازه ۱۰ قرارداد ثابت برای حساب ۱۰ هزار دلاری در EURUSD/XAUUSD/XAGUSD خیلی بزرگ است و باعث افت روزانه بیش از ۱۰۰٪ و صفر شدن حساب در چند سلول پایه شد.
- **مرحله B:** بهترین فیلترها میانگین هولداوت را از ۳۵٫۰٪- (بدون فیلتر) به ۲٫۱٪- (NY روز قبل)، ۵٫۰٪- (VWAP+HTF1+NY با ۱۸ سلول مثبت) و ۶٫۲٪- (ترکیب کامل با ۱۹ سلول مثبت) رساندند؛ VWAP تنها ۲۷٫۲٪- با ۸ سلول مثبت بود. تعداد معاملات کم می‌شود.
- **مرحله C:** ۳۸٬۸۸۰ ترکیب در هر سلول (در مجموع ۱٬۷۱۰٬۷۲۰؛ شامل دو حالت اندازه) فقط با داده درون‌نمونه، شرط حداقل ۳۰ معامله، افت <۱۲٪ و ضرر روزانه <۵٪، امتیاز prop-aware. هر ۴۴ سلول پیکربندی معتبر دارند؛ ۲۶ سلول ریسک ۱٪ و ۱۸ سلول ۱۰ قرارداد ثابت را انتخاب کردند.
- **اعتبارسنجی:** ROBUST نداریم؛ PROMISING: DAXEUR 5m (IS +۱۰۲٫۸٪، هولداوت +۹۳٫۱٪، DD ۸٫۶٪، ۴۷ معامله، WF ۱/۴، MC P12 ۰٫۳۳، پایداری ۹۳٪) و SPXUSD 1m (IS +۶۴٫۳٪، هولداوت +۸٫۰٪، DD ۷.۹٪، ۶۰ معامله، WF ۲/۴). ۴ سلول WEAK و ۳۸ سلول FAIL_PROP_OOS هستند. هیچ سلولی همه آزمون‌های robustness را پاس نکرد؛ انتخاب از ~۳۹ هزار ترکیب در هر سلول و هولداوت ۱۸ ماهه ریسک overfitting بالا دارد.
