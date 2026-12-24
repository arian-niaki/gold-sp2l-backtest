# Topstep50K R3 Trend-Pullback — 11 symbols × 1m/3m/5m/15m

**Data and split.** Port of `files/topstep50k_r3_trend_pullback.rq.txt` (MNQ 5m, Topstep 50K R3). Data: Dukascopy 1-minute bid OHLC, 11 symbols, 2021-01-01..2025-12-30 (2025-12-31 has no bars). **IS 2021-01-01..2024-06-30**; locked holdout 2024-07-01..2025-12-30. Costs are the repo model (EURUSD/XAU/XAG commission $4.20 per lot round turn; indices/oil/crypto zero commission; spread half per side; slippage spread/6); account $10,000. No volume data.

**Clocks.** `et` = 09:30–16:00 America/New_York all symbols, ET weekdays, per-date `zoneinfo` (14:30 UTC EST / 13:30 UTC EDT). `own` = non-US local session with same offsets (trend +60m, last entry +180m, flatten close−10m; DAX 09:00–17:30 Berlin; FX/metals/oil 08:00–17:00 London; crypto 24h UTC). US own = ET. Rust `short_session` US holidays/early closes/Good Friday block entries in both clocks. 44 ET + 32 own = 76 cells.

**Headline.** Stage A baseline (original $400 risk / 50 contracts / $3 cost_rt on the $10K account) is positive on both periods in **2/44 ET** cells (NDXUSD 15m, LTCUSD 15m) and **1/32 own** cells (DAXEUR 15m); it loses >90% in 29/44 ET IS and 9/44 ET holdout cells because $400 is 4% of $10K. Stage C (1% risk, 4,000 configs/cell, IS-only selection) has **44/44 ET** and **31/32 own** valid cells. Verdicts (76): ROBUST 4, PROMISING 15, WEAK 12, FAIL_PROP_OOS 45. No separate fixed-contract sizing test was added; Stage A is fixed-dollar integer-contract sizing and Stage C is 1% risk in fractional base units.

## 1. Rule mapping: Rust → Python

|Rust rule / default|Python implementation|
|---|---|
|MNQ 5m; `trend_hhmm=1030`, `last_entry_hhmm=1230`, `flatten_hhmm=1550`; session 09:30–16:00 ET|All symbols × 1m/3m/5m/15m. `et` = 09:30–16:00 America/New_York per date; `own` = same offsets from each symbol's open/close. Baseline: trend +60m, last entry +180m, flatten close−10m.|
|`judge_mode=1` re-judges every bar; `trend_k=0.0` daily ATR; `range_pos=0.5`|Every bar from trend time; direction flips only on opposite trend. Long: close−open ≥ trend_k×dailyATR, close>VWAP, range position ≥ range_pos; short mirrored. trend_k=0 skips daily ATR.|
|ATR(14) native; EMA `ema_len=13`; `pb_ref=1` VWAP (0=EMA); `pb_tol=1.25` ATR|Wilder ATR14 on cell bars; EMA on closes; rolling swing low/high over `swing_n=8` bars including current bar. Pullback armed when low ≤ ref+pb_tol×ATR (long) or high ≥ ref−pb_tol×ATR (short); stays armed until entry or direction flip.|
|RTH stats: first open, cumulative high/low, VWAP = Σ(typical×volume)/Σ volume|First session bar open; cumulative high/low and VWAP from open through current bar (current bar included). No volume, so VWAP = equal-weight typical price (H+L+C)/3.|
|Continuation: direction, close>open, close>prev.high (long); short mirrored; `vwap_gate=1` beyond VWAP|Same conditions at signal bar close. Stage C adds `cont_atr` buffer beyond previous extreme in ATR units (default 0 = exact Rust).|
|Entry gates: `short_session`, flat, `trades_today≥1`, `losses_today≥2`, time ≥ last entry|One entry/day; no re-entry; US holiday/early close/Good Friday and last-entry cutoff block entries. One trade/day makes losses_today≥2 and post-trade lock non-binding.|
|`short_session(date)`: Good Friday, Jan 1/2 Mon, MLK, Presidents, Memorial, Jun 19/18 Fri/20 Mon, Jul 3/4/5 Mon, Labor, Thanksgiving+Fri, Dec 24/25/26 Mon|Translated line-by-line on ET date (`et`) or own date (`own`); blocks entries only; applied to all symbols.|
|`stop_mode=1` ATR × `atr_mult=1.0`; mode 0 swing low/high ± `stop_buf=0.1` ATR; `swing_n=8`; `min_stop_atr=0.5`; `max_stop_pts=80`|Both modes; swing includes current bar. Stop = ATR×mult or entry−swing±buf×ATR; raise to min_stop_atr×ATR; reject if > max_stop_pts (0 = no cap); snap to tick (long SL down, short SL up, TP nearest).|
|`rr=2.0`; target clamp `min(rr×dist, room/(qty×mult)+tick)`; reject if target <0.25×dist|Same RR and clamp with `room=1000` at the only entry and `qty×lot_size` units; snap to tick; reject if clamped target <0.25×dist.|
|Entry at signal bar close; `ctx.buy/sell(qty).sl(sl).tp(tp).send()` bracket|Entry at signal-bar close with repo spread+slippage (long close+spread+slip; short close−slip). SL/TP checked on later bars, stop before target; gap fills at bar open+slippage. Time exit at first bar at/after flatten time open (or last close), with repo spread/slippage.|
|Sizing `risk_usd=400`, `max_contracts=50`, `cost_rt=3`, budget `min(risk_usd, daily_loss_stop+day_pnl)`, integer `qty=floor(budget/(dist×mult+cost_rt))`|Stage A: exact integer contracts, multiplier = repo `lot_size` (1 indices/oil/crypto, 100 XAU, 5000 XAG, 100000 FX), repo tick and leverage cap; cost_rt only in sizing, PnL uses repo costs. **Integer sizing cannot express 1% risk on XAU/XAG** (one lot risks >$100); those days are skipped or use 1 lot when within $400. Stage C: 1% risk budget=min(equity×1%, daily_loss_stop), fractional base units with lot_step floor, so XAU/XAG trade.|
|Guard `daily_loss_stop=800`, `daily_profit_cap=1000`, `max_trades_day=1`, `max_losses_day=2`; flat at close; US short sessions|Profit cap clamps target; loss stop caps sizing budget; one trade/day; flatten before close; short-session block. One entry/day means post-loss lock and max-losses cannot bind. 50K dollars on $10K = 8% daily stop / 10% profit cap; Stage A risk 4%/trade.|
|`dailyATR(14)` on `1D` timeframe for `trend_k`|ATR14 of completed session-day OHLC; previous completed day ATR used next session (14-day warmup). Baseline trend_k=0 does not use it. Original rq_sdk 1D resampling is not visible.|

**Ambiguities / broker-side behavior not reproducible.** (1) rq_sdk next-tick/bar-close fills are not in the file: Python enters at signal-bar close and checks SL/TP on later bars, stop before target. (2) 1D ATR resampling, Rolling warmup and intrabar daily-guard equity are assumptions. (3) Original VWAP uses volume; no volume exists, so equal-weight typical price is used. (4) MNQ multiplier/tick differ from repo CFD `lot_size`/tick. (5) 50K guard dollars on $10K make Stage A/B non-prop-compliant. (6) US short-session calendar applies to non-US symbols. (7) Stage C 1% fractional sizing overrides integer contracts; fixed-contract sizing was not tested.

## 2. Stage A — ported baseline

Baseline defaults: trend 10:30 ET, judge every bar, trend_k 0, range_pos 0.5, EMA13, VWAP pullback ±1.25 ATR, VWAP gate 1, ATR stop 1.0× (min 0.5 ATR, max 80 points), RR 2, last entry 12:30, flatten 15:50, one trade/day, risk_usd $400, max 50 contracts, cost_rt $3, BOTH. Cells show `IS Net%/PF/WR%/DD%/Trades/AvgD$` and `OOS ...`; AvgD$ = net USD / calendar days. Full CSV: `stage_a_baseline.csv`.

### 2.1 ET clock — 44 cells

|Cell|IS Net/PF/WR/DD/Tr/AvgD|OOS Net/PF/WR/DD/Tr/AvgD|Both|
|---|---|---|:-:|
|NDXUSD 1m|-99.0/0.68/30/99/235/-7.8|-78.0/0.85/35/88/321/-14.2|-|
|NDXUSD 3m|-99.2/0.64/26/99/163/-7.8|-50.3/0.94/34/89/343/-9.2|-|
|NDXUSD 5m|-98.4/0.94/34/99/722/-7.7|-98.7/0.73/27/99/152/-18.0|-|
|NDXUSD 15m|114.3/1.07/40/51/755/9.0|20.2/1.03/39/53/269/3.7|Y|
|DJIUSD 1m|-97.1/0.63/28/97/215/-7.6|-96.8/0.47/24/97/150/-17.7|-|
|DJIUSD 3m|-97.2/0.66/26/97/144/-7.6|-96.1/0.65/31/97/196/-17.5|-|
|DJIUSD 5m|-97.4/0.79/33/98/229/-7.6|-96.5/0.51/24/97/107/-17.6|-|
|DJIUSD 15m|-96.9/0.78/35/98/192/-7.6|28.3/1.08/38/23/159/5.2|-|
|SPXUSD 1m|-99.7/0.48/27/100/283/-7.8|-94.2/0.71/31/96/331/-17.2|-|
|SPXUSD 3m|-99.8/0.59/29/100/237/-7.8|-87.5/0.85/33/93/350/-16.0|-|
|SPXUSD 5m|-99.6/0.77/34/100/331/-7.8|-98.2/0.81/33/99/357/-17.9|-|
|SPXUSD 15m|-97.3/0.94/36/98/813/-7.6|-14.5/0.98/37/64/354/-2.6|-|
|DAXEUR 1m|-98.8/0.67/28/99/306/-7.7|-86.6/0.71/34/95/336/-15.8|-|
|DAXEUR 3m|-98.9/0.67/31/99/248/-7.7|-98.3/0.57/29/98/164/-17.9|-|
|DAXEUR 5m|-99.1/0.66/28/99/170/-7.8|-97.7/0.67/30/98/208/-17.8|-|
|DAXEUR 15m|-98.8/0.78/36/99/258/-7.7|19.7/1.03/40/37/328/3.6|-|
|EURUSD 1m|-90.7/0.21/25/91/140/-7.1|-89.9/0.21/27/90/148/-16.4|-|
|EURUSD 3m|-90.6/0.37/25/91/111/-7.1|-89.8/0.37/30/90/142/-16.4|-|
|EURUSD 5m|-90.5/0.40/26/90/108/-7.1|-89.9/0.54/29/90/146/-16.4|-|
|EURUSD 15m|-90.7/0.61/34/91/141/-7.1|-90.9/0.45/31/91/107/-16.6|-|
|XAUUSD 1m|-84.1/0.62/31/88/114/-6.6|-75.1/0.44/22/77/59/-13.7|-|
|XAUUSD 3m|-84.0/0.72/31/86/151/-6.6|-71.2/0.79/32/77/167/-13.0|-|
|XAUUSD 5m|-84.3/0.54/27/86/82/-6.6|-18.8/0.96/37/70/213/-3.4|-|
|XAUUSD 15m|-85.1/0.65/31/87/126/-6.7|-29.3/0.71/36/54/42/-5.4|-|
|XAGUSD 1m|-92.7/0/0/93/21/-7.3|-86.9/0.29/32/87/41/-15.9|-|
|XAGUSD 3m|-92.9/0.34/24/93/46/-7.3|-86.9/0.31/22/87/37/-15.8|-|
|XAGUSD 5m|-96.3/0.18/14/96/29/-7.5|-87.4/0.22/17/87/29/-16.0|-|
|XAGUSD 15m|-91.4/0.24/21/91/34/-7.2|-6.7/0.88/45/17/22/-1.2|-|
|BRNUSD 1m|-22.8/0.46/28/23/789/-1.8|-8.6/0.34/26/9/340/-1.6|-|
|BRNUSD 3m|-22.3/0.66/29/23/815/-1.7|-7.1/0.64/32/7/358/-1.3|-|
|BRNUSD 5m|-19.1/0.76/32/20/831/-1.5|-9.5/0.61/31/10/363/-1.7|-|
|BRNUSD 15m|-16.4/0.85/36/18/823/-1.3|-9.1/0.73/34/10/357/-1.7|-|
|ETHUSD 1m|-98.5/0.57/26/99/469/-7.7|-86.3/0.51/29/87/316/-15.8|-|
|ETHUSD 3m|-95.3/0.89/34/97/814/-7.5|-66.1/0.81/35/81/351/-12.1|-|
|ETHUSD 5m|-97.9/0.85/34/98/721/-7.7|-19.8/0.97/38/71/355/-3.6|-|
|ETHUSD 15m|-95.6/0.93/36/98/803/-7.5|112.0/1.15/39/58/353/20.4|-|
|LTCUSD 1m|-44.3/0.41/21/45/741/-3.5|-14.9/0.50/25/15/321/-2.7|-|
|LTCUSD 3m|-39.9/0.70/29/41/806/-3.1|-11.5/0.78/30/13/355/-2.1|-|
|LTCUSD 5m|-23.0/0.87/31/28/824/-1.8|-4.7/0.93/34/9/361/-0.9|-|
|LTCUSD 15m|23.5/1.09/36/21/799/1.8|8.4/1.09/39/12/345/1.5|Y|
|DSHUSD 1m|-100.0/0.40/31/100/607/-7.8|-7.5/0.41/26/8/335/-1.4|-|
|DSHUSD 3m|-100.0/0.54/28/101/756/-7.8|-0.6/0.98/28/5/361/-0.1|-|
|DSHUSD 5m|-81.5/0.68/32/85/799/-6.4|-1.7/0.94/28/6/364/-0.3|-|
|DSHUSD 15m|-80.9/0.79/35/84/770/-6.3|2.5/1.06/33/7/351/0.5|-|

### 2.2 Own-session clock — 32 non-US cells (US own = ET)

|Cell|IS Net/PF/WR/DD/Tr/AvgD|OOS Net/PF/WR/DD/Tr/AvgD|Both|
|---|---|---|:-:|
|DAXEUR 1m|-98.9/0.75/33/99/389/-7.7|-95.5/0.70/32/96/345/-17.4|-|
|DAXEUR 3m|-99.2/0.75/29/99/224/-7.8|-51.0/0.94/34/79/351/-9.3|-|
|DAXEUR 5m|-99.4/0.73/31/100/240/-7.8|34.5/1.04/36/93/354/6.3|-|
|DAXEUR 15m|194.9/1.11/39/32/781/15.3|143.0/1.20/39/37/332/26.1|Y|
|EURUSD 1m|-90.7/0.29/29/91/168/-7.1|-89.4/0.28/28/89/155/-16.3|-|
|EURUSD 3m|-91.3/0.52/33/92/171/-7.2|-90.3/0.35/29/90/127/-16.5|-|
|EURUSD 5m|-90.7/0.65/32/92/165/-7.1|-89.8/0.42/30/90/116/-16.4|-|
|EURUSD 15m|-90.8/0.59/31/92/140/-7.1|-90.5/0.47/24/91/76/-16.5|-|
|XAUUSD 1m|-84.7/0.35/29/85/108/-6.6|-74.9/0.45/31/75/105/-13.7|-|
|XAUUSD 3m|-85.7/0.61/32/86/145/-6.7|-74.7/0.63/29/75/104/-13.6|-|
|XAUUSD 5m|-83.9/0.58/29/85/105/-6.6|-76.6/0.48/26/77/66/-14.0|-|
|XAUUSD 15m|-85.8/0.46/22/86/59/-6.7|-70.0/0.61/26/70/62/-12.8|-|
|XAGUSD 1m|-92.6/0.06/9/93/23/-7.3|-87.9/0/0/88/16/-16.0|-|
|XAGUSD 3m|-92.8/0.23/24/93/33/-7.3|-88.6/0.15/16/89/25/-16.2|-|
|XAGUSD 5m|-93.8/0.31/23/94/47/-7.3|-88.7/0.29/22/89/40/-16.2|-|
|XAGUSD 15m|-96.7/0.12/8/97/25/-7.6|-13.0/0.71/40/22/15/-2.4|-|
|BRNUSD 1m|-17.2/0.44/28/17/789/-1.3|-8.5/0.25/23/8/347/-1.5|-|
|BRNUSD 3m|-16.7/0.69/32/17/831/-1.3|-10.8/0.42/26/11/365/-2.0|-|
|BRNUSD 5m|-19.4/0.74/33/20/844/-1.5|-9.6/0.58/30/10/365/-1.8|-|
|BRNUSD 15m|-16.6/0.86/32/23/841/-1.3|-8.7/0.76/32/10/360/-1.6|-|
|ETHUSD 1m|-98.8/0.51/24/99/595/-7.7|-94.2/0.36/29/94/483/-17.2|-|
|ETHUSD 3m|-98.5/0.84/31/99/691/-7.7|-93.7/0.54/31/94/512/-17.1|-|
|ETHUSD 5m|-98.5/0.88/32/99/729/-7.7|-95.1/0.60/30/96/464/-17.4|-|
|ETHUSD 15m|-98.5/0.93/32/99/883/-7.7|-88.4/0.85/33/90/507/-16.1|-|
|LTCUSD 1m|-45.8/0.49/21/47/1010/-3.6|-26.7/0.36/22/27/481/-4.9|-|
|LTCUSD 3m|-63.3/0.60/25/63/1110/-5.0|-23.3/0.60/29/24/508/-4.3|-|
|LTCUSD 5m|-45.2/0.77/28/49/1144/-3.5|-16.7/0.76/32/17/516/-3.0|-|
|LTCUSD 15m|-70.4/0.79/28/74/1110/-5.5|-47.0/0.62/24/48/487/-8.6|-|
|DSHUSD 1m|-100.0/0.48/30/100/753/-7.8|-15.0/0.19/21/15/384/-2.7|-|
|DSHUSD 3m|-100.0/0.56/34/101/828/-7.8|-6.9/0.71/30/11/408/-1.3|-|
|DSHUSD 5m|-100.0/0.63/32/101/840/-7.8|-6.4/0.78/27/11/416/-1.2|-|
|DSHUSD 15m|-100.0/0.76/31/100/803/-7.8|-16.1/0.69/24/16/416/-2.9|-|

Positive on both: ET — NDXUSD 15m, LTCUSD 15m; own — DAXEUR 15m. All symbols had bars in both clocks. The ET clock trades non-US symbols during US hours, outside or only partly inside their primary cash session; compare with the own table.

## 3. Stage B — filters on top of the baseline

Filters are checked at the entry bar for the chosen side; a failed side skips the day (no opposite substitution). **none** = baseline. **VWAP** side = baseline gate, so `vwap` is identical to `none` and `combo_vwap_htf1` equals `htf1`; both are in the CSV. **H1/H2/H3** = last completed 15m/30m/60m bar (30m/60m/60m on 15m cells) has close above EMA20 and open (long) or below both (short). **NY/Lo/As** = previous fixed-UTC session high/low breakout (NY 12:00–21:00, London 07:00–12:00, Asia 00:00–07:00). **DHL** = previous session high/low. **DCl** = previous session close. **VH1NY** = VWAP+H1+NY; **All** = VWAP+H1+NY+DHL. Values = OOS net %; `!` <30 OOS trades; `-` no trades. Full 988 rows (including IS, PF, WR, DD, trades): `stage_b_filters.csv`; own per-cell matrix Appendix A.

### 3.1 ET clock — 44 cells (OOS net %)

|Cell|none|H1|H2|H3|NY|Lo|As|DHL|DCl|VH1NY|All|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|NDXUSD 1m|-78|9|-9|31|-15|-32|-6|-26|-91|7|7|
|NDXUSD 3m|-50|18|2|40|4|-23|-34|0|-94|44|44|
|NDXUSD 5m|-99|-58|-38|-13|-22|-55|-98|-26|-98|13|13|
|NDXUSD 15m|20|57|13|13|21|28|33|23|-32|43|43|
|DJIUSD 1m|-97|-81|-93|-96|-85|-96|-95|-84|-96|-41|-41|
|DJIUSD 3m|-96|-47|-41|-65|32|-27|-2|26|-96|40|40|
|DJIUSD 5m|-97|-80|-80|-10|7|-96|-97|19|-96|9|9|
|DJIUSD 15m|28|-2|34|34|33|7|45|49|-4|26|26|
|SPXUSD 1m|-94|4|-27|-36|-17|-45|-46|-19|-80|1|1|
|SPXUSD 3m|-88|-27|-31|-17|-40|-20|-42|-33|-92|-16|-16|
|SPXUSD 5m|-98|11|10|16|-46|-19|-27|-35|-97|-11|-11|
|SPXUSD 15m|-14|46|12|12|-60|-18|-4|-57|-29|-3|-3|
|DAXEUR 1m|-87|14|52|-30|-29|-32|-51|-4|-67|10|10|
|DAXEUR 3m|-98|53|-74|-59|-74|-42|-94|-88|-92|21|21|
|DAXEUR 5m|-98|-18|-31|-87|-88|-20|21|-84|-86|-65|-65|
|DAXEUR 15m|20|3|48|48|36|37|64|59|45|-16|-16|
|EURUSD 1m|-90|-69|-89|-88|-80|-88|-89|-83|-89|-46|-46|
|EURUSD 3m|-90|-69|-87|-89|-82|-89|-89|-85|-89|-21|-21|
|EURUSD 5m|-90|-89|-90|-89|-88|-89|-90|-89|-90|-76|-76|
|EURUSD 15m|-91|-90|-89|-89|-87|-89|-89|-89|-91|-70|-70|
|XAUUSD 1m|-75|-75|-75|-74|-71|-75|-73|-72|-75|-65|-65|
|XAUUSD 3m|-71|-44|-50|-41|-75|-69|-43|-71|-69|-44|-44|
|XAUUSD 5m|-19|40|5|41|24|37|3|47|5|24|24|
|XAUUSD 15m|-29|-6!|-16!|-16!|17!|12!|-1!|11!|-5|3!|3!|
|XAGUSD 1m|-87|-87|-86!|-89!|-87!|-88!|-88!|-87!|-87|-85!|-85!|
|XAGUSD 3m|-87|-85|-87|-86|-85|-84|-88|-86|-88|-73|-73|
|XAGUSD 5m|-87!|-91!|-89!|-87|-89!|-86!|-87!|-89!|-86|-84!|-84!|
|XAGUSD 15m|-7!|-21!|3!|3!|-18!|-7!|-1!|-12!|-12!|-27!|-27!|
|BRNUSD 1m|-9|-3|-3|-4|-3|-4|-4|-3|-6|-2|-2|
|BRNUSD 3m|-7|-3|-3|-3|-2|-4|-4|-3|-5|-1|-1|
|BRNUSD 5m|-9|-4|-4|-4|-4|-5|-4|-4|-7|-3|-3|
|BRNUSD 15m|-9|-4|-5|-5|-3|-5|-4|-3|-6|-3|-3|
|ETHUSD 1m|-86|-17|-46|-53|-34|-38|-48|-37|-67|-14|-14|
|ETHUSD 3m|-66|-15|-24|-63|-23|-13|-39|-16|-26|19|19|
|ETHUSD 5m|-20|-35|-12|2|-28|-17|-25|-8|53|-38|-38|
|ETHUSD 15m|112|73|54|54|69|129|77|72|174|23|23|
|LTCUSD 1m|-15|-2|-5|-6|-5|-7|-6|-6|-9|-2|-2|
|LTCUSD 3m|-11|-2|-12|-11|-9|-10|-12|-9|-10|-2|-2|
|LTCUSD 5m|-5|-7|-3|-6|-5|-5|-4|-5|-7|-5|-5|
|LTCUSD 15m|8|2|2|2|-3|-3|0|-4|-1|1|1|
|DSHUSD 1m|-8|-2|-3|-3|-4|-3|-4|-4|-5|-2|-2|
|DSHUSD 3m|-1|0|1|-1|-1|-3|-3|-1|-3|0|0|
|DSHUSD 5m|-2|-2|-3|-3|-2|-3|-2|-2|-4|-1|-1|
|DSHUSD 15m|3|-3|3|3|2|4|3|3|4|1|1|

**Across-cell averages by clock (OOS net% / positive cells / avg OOS trades):**
- **et**: `none` -44.8/6/247; `htf1` -18.3/12/93; `htf2` -24.2/13/112; `htf3` -23.3/13/121; `prev_ny` -25.4/10/105; `prev_london` -26.2/7/138; `prev_asia` -28.3/8/135; `prev_day_hl` -23.1/10/112; `prev_day_close` -41.0/5/174; `combo_vwap_htf1_prevny` -12.1/17/56; `combo_all` -12.1/17/56.
- **own**: `none` -46.0/2/291; `htf1` -35.8/6/110; `htf2` -38.5/3/124; `htf3` -41.8/2/130; `prev_ny` -27.6/5/89; `prev_london` -40.6/2/131; `prev_asia` -40.5/2/130; `prev_day_hl` -30.4/4/71; `prev_day_close` -41.6/3/249; `combo_vwap_htf1_prevny` -19.2/7/48; `combo_all` -17.9/6/35.

## 4. Stage C — IS optimization and validation

**Search.** Deterministic random search over the full discrete grid + baseline = **4,000 configs/cell**, 76 cells = **304000 configs**; per-cell valid configs **0–2147**. Grid: all rule parameters in Section 1 with discrete sets (trend off 30/60/90m, judge 0/1, trend_k 0/.5/1, range_pos .35/.5/.65, EMA 9/13/20/34, pb_tol .5/1.25/2, EMA/VWAP, gate 0/1, cont 0/.1/.25, swing/ATR, swing_n 4/8/12, buf 0/.1/.25, ATR mult .75/1/1.5, min stop .25/.5/1, max stop 0/40/80/200, RR 1.5/2/3, last entry +150/+180/+270, flatten 10/30/60, six filters, BOTH/BUY/SELL). Sizing **1% risk**, fractional base units, leverage cap, lot_step floor; cost_rt=3 in risk denominator. IS gate: ≥30 trades, DD<12%, daily<5%, zero 5%-breach days, positive equity; score = IS net% − 3×max(0,DD−8) − 3×max(0,daily−4). Full params: `stage_c_best.csv`.

**Validation.** Locked holdout; 4 anchored walk-forward folds (train ends 2022-06-30, 2022-12-31, 2023-06-30, 2023-12-31; next 6 months test; IS-only refit 800 configs/fold, no lookahead); Monte Carlo 1,000 bootstrap resamples of OOS trades (P12=P(DD≥12%), P8/P10=P(net≥8%/10%)); one-at-a-time parameter stability. ROBUST: valid IS, IS+ OOS+, ≥30 OOS trades, OOS prop pass (net>0, DD<12%, daily<5%, zero 5%-breach days), ≥3/4 WF, stable, MC P12≤0.50. PROMISING: OOS prop pass, ≥30 OOS trades, (≥2/4 WF or stable). FAIL_PROP_OOS: OOS prop fail; WEAK/FAIL_OOS otherwise. **Valid: 44/44 ET, 31/32 own. No valid cell: XAGUSD 1m own** (XAGUSD 1m own: 0 valid configs, best 32 IS trades and −14.8% IS; not hidden).

|Cell|IS Net/DD/Tr|OOS Net/PF/DD/Tr|WF /4|MC P12/8/10|Stab%|Verdict|
|---|---|---|---:|---|---:|---|
|NDXUSD 1m et|57.7/9/175|-11.3/0.68/16/65|2|0.71/0.01/0|5|FAIL|
|NDXUSD 3m et|81.5/10/405|2.2/1.02/20/157|4|0.73/0.37/0.33|66|FAIL|
|NDXUSD 5m et|83.7/6/165|22.1/1.47/8/70|3|0.21/0.79/0.76|90|ROB|
|NDXUSD 15m et|134.3/7/379|-2.7/0.96/17/142|3|0.62/0.22/0.18|25|FAIL|
|DJIUSD 1m et|20.1/7/113|-0.4/0.99/7/48|0|0.45/0.21/0.20|35|FAIL|
|DJIUSD 3m et|26.6/7/100|-1.4/0.93/7/30|2|0.14/0.09/0.04|20|FAIL|
|DJIUSD 5m et|26.7/6/142|-5.9/0.80/12/59|2|0.40/0.04/0.02|18|FAIL|
|DJIUSD 15m et|38.3/9/96|-10.3/0.70/15/54|2|0.64/0.02/0.01|10|FAIL|
|SPXUSD 1m et|20.1/4/140|-15.3/0.45/19/56|1|0.83/0/0|2|FAIL|
|SPXUSD 3m et|32.2/9/319|-4.0/0.95/15/149|2|0.72/0.21/0.16|17|FAIL|
|SPXUSD 5m et|53.0/11/443|20.6/1.20/14/199|1|0.47/0.76/0.72|83|FAIL|
|SPXUSD 15m et|75.5/8/327|6.7/1.10/10/143|3|0.37/0.48/0.41|90|ROB|
|DAXEUR 1m et|23.8/7/113|-8.9/0.71/11/48|1|0.60/0.01/0.01|10|FAIL|
|DAXEUR 3m et|51.4/10/192|16.0/1.33/10/78|2|0.24/0.71/0.66|88|PRO|
|DAXEUR 5m et|25.6/7/138|4.6/1.14/6/75|1|0.16/0.34/0.27|85|PRO|
|DAXEUR 15m et|29.1/4/153|3.7/1.40/5/26|0|0/0.24/0.15|75|WEA|
|EURUSD 1m et|17.0/4/34|-10.4/0.16/10/13|0|0.39/0/0|5|FAIL|
|EURUSD 3m et|29.1/9/99|-18.3/0.40/18/38|3|0.94/0/0|0|FAIL|
|EURUSD 5m et|20.5/5/33|-8.1/0.44/9/15|0|0.31/0.01/0.01|2|FAIL|
|EURUSD 15m et|15.1/5/49|-15.0/0.25/15/22|2|0.84/0/0|2|FAIL|
|XAUUSD 1m et|14.8/7/77|-2.5/0.90/10/38|0|0.29/0.13/0.09|25|FAIL|
|XAUUSD 3m et|24.0/6/42|4.0/1.47/4/15|1|0.01/0.25/0.17|85|WEA|
|XAUUSD 5m et|16.4/3/43|8.7/2.13/2/16|1|0/0.56/0.44|88|WEA|
|XAUUSD 15m et|18.8/4/38|1.6/1.19/7/13|2|0/0.08/0.08|60|WEA|
|XAGUSD 1m et|-7.2/9/49|-0.1/1.00/5/23|1|0.01/0.06/0.03|30|FAIL|
|XAGUSD 3m et|-0.3/8/39|-7.1/0.43/10/14|0|0.20/0/0|2|FAIL|
|XAGUSD 5m et|-1.0/5/39|0.3/1.09/4/9|0|0/0.03/0.01|44|WEA|
|XAGUSD 15m et|6.3/4/32|7.4/2.31/2/15|2|0/0.47/0.33|93|WEA|
|BRNUSD 1m et|2.2/2/178|-2.3/0.56/2/84|1|0/0/0|0|FAIL|
|BRNUSD 3m et|6.2/6/765|-5.2/0.74/6/323|0|0/0/0|0|FAIL|
|BRNUSD 5m et|10.2/3/857|-5.0/0.79/5/372|0|0/0/0|0|FAIL|
|BRNUSD 15m et|8.5/5/850|-5.3/0.76/7/364|1|0/0/0|2|FAIL|
|ETHUSD 1m et|28.8/7/184|-7.7/0.86/19/91|0|0.69/0.06/0.05|5|FAIL|
|ETHUSD 3m et|38.0/8/144|4.9/1.15/6/68|2|0.20/0.38/0.31|78|PRO|
|ETHUSD 5m et|36.0/10/243|-16.8/0.67/17/97|2|0.90/0/0|15|FAIL|
|ETHUSD 15m et|54.1/9/180|19.3/1.56/8/76|2|0.06/0.82/0.77|92|PRO|
|LTCUSD 1m et|9.1/6/235|-1.8/0.87/4/128|1|0/0/0|8|FAIL|
|LTCUSD 3m et|11.7/2/87|4.2/1.92/2/42|0|0/0.06/0.01|95|PRO|
|LTCUSD 5m et|12.1/5/269|-4.5/0.73/7/133|0|0.01/0/0|2|FAIL|
|LTCUSD 15m et|20.3/6/750|2.4/1.05/8/334|1|0.03/0.18/0.10|90|PRO|
|DSHUSD 1m et|184.4/11/264|1.0/1.26/1/101|4|0/0/0|88|ROB|
|DSHUSD 3m et|56.0/7/360|0/1.00/2/174|2|0/0.01/0|62|PRO|
|DSHUSD 5m et|47.2/5/370|3.1/1.25/2/187|3|0/0.04/0.01|78|ROB|
|DSHUSD 15m et|83.0/5/325|0.2/1.02/3/148|2|0/0/0|70|PRO|
|DAXEUR 1m own|28.5/7/78|-5.1/0.82/8/40|2|0.46/0.07/0.05|12|FAIL|
|DAXEUR 3m own|38.5/4/56|-6.5/0.54/9/19|0|0.23/0.01/0|8|FAIL|
|DAXEUR 5m own|57.1/6/107|3.5/1.15/11/39|1|0.14/0.30/0.23|85|PRO|
|DAXEUR 15m own|77.8/10/237|24.4/1.67/8/84|2|0.04/0.91/0.87|90|PRO|
|EURUSD 1m own|-2.2/5/31|-14.7/0.08/15/15|0|0.88/0/0|0|FAIL|
|EURUSD 3m own|11.2/7/79|-12.9/0.69/18/53|1|0.81/0.03/0.02|8|FAIL|
|EURUSD 5m own|11.6/5/51|-3.6/0.55/6/12|1|0.01/0.01/0|2|FAIL|
|EURUSD 15m own|27.3/4/45|-5.4/0.66/7/18|2|0.29/0.03/0.01|8|FAIL|
|XAUUSD 1m own|11.9/6/43|-3.3/0.81/10/27|1|0.15/0.03/0.01|0|FAIL|
|XAUUSD 3m own|16.2/5/59|-5.5/0.75/9/29|2|0.33/0.03/0.01|10|FAIL|
|XAUUSD 5m own|16.5/6/39|5.7/2.33/2/10|0|0/0.31/0.16|80|WEA|
|XAUUSD 15m own|29.6/6/88|3.6/1.34/3/20|2|0.01/0.24/0.16|78|WEA|
|XAGUSD 1m own|-14.8/18/32|-4.9/0.67/7/21|0|0.15/0.01/0|5|FAIL|
|XAGUSD 3m own|-5.5/7/38|-2.8/0.75/5/22|2|0.03/0.01/0.01|8|FAIL|
|XAGUSD 5m own|-6.5/8/51|1.2/1.18/2/17|0|0/0.08/0.04|68|WEA|
|XAGUSD 15m own|6.8/7/51|-0.1/0.97/4/9|0|0/0.01/0|38|FAIL|
|BRNUSD 1m own|3.0/1/47|-0.6/0.60/1/19|2|0/0/0|7|FAIL|
|BRNUSD 3m own|5.6/3/99|0.6/1.19/1/41|2|0/0/0|73|PRO|
|BRNUSD 5m own|4.1/0/33|0.5/1.51/0/11|2|0/0/0|85|WEA|
|BRNUSD 15m own|5.6/1/92|-2.1/0.45/2/49|1|0/0/0|5|FAIL|
|ETHUSD 1m own|8.9/6/53|1.7/1.12/7/23|0|0.07/0.20/0.13|85|WEA|
|ETHUSD 3m own|16.2/5/63|6.3/1.38/4/32|0|0.02/0.42/0.32|88|PRO|
|ETHUSD 5m own|22.0/5/38|-1.4/0.87/9/17|2|0.03/0.06/0.03|20|FAIL|
|ETHUSD 15m own|28.8/9/154|1.9/1.05/10/61|0|0.34/0.29/0.24|62|PRO|
|LTCUSD 1m own|6.6/9/374|-2.6/0.86/6/161|2|0.01/0.01/0|10|FAIL|
|LTCUSD 3m own|6.9/2/123|-2.2/0.77/3/57|0|0/0/0|8|FAIL|
|LTCUSD 5m own|8.3/3/101|-4.2/0.58/4/59|0|0/0/0|2|FAIL|
|LTCUSD 15m own|8.9/3/77|5.9/1.96/2/38|1|0/0.28/0.14|90|PRO|
|DSHUSD 1m own|374.9/11/229|0.7/1.57/1/22|4|0/0/0|88|WEA|
|DSHUSD 3m own|59.6/6/373|2.8/1.26/3/145|1|0/0.05/0.01|88|PRO|
|DSHUSD 5m own|67.8/6/552|-3.9/0.58/5/214|2|0/0/0|10|FAIL|
|DSHUSD 15m own|88.9/8/432|-5.4/0.68/7/169|3|0.01/0/0|8|FAIL|

Verdict codes: ROB=ROBUST, PRO=PROMISING, WEA=WEAK, FAIL=FAIL_PROP_OOS. Full metrics, average daily profit, flags and fold details: `stage_c_best.csv`, `validation_*.csv`, `overfitting_assessment.csv`, `walkforward_folds.csv`.

**Verdict counts:** all 76 — ROB 4, PRO 15, WEA 12, FAIL 45; ET — 4/8/6/26; own — 0/7/6/19. **Overfitting:** 4,000 configs/cell creates selection risk; LOW_OOS_RETENTION appears in most strong cells. DSHUSD 1m/5m and SPXUSD 15m pass mechanical ROBUST but keep little of their IS gain. Treat all as sample-specific.

**Best 3–5 cells (OOS-ranked among ROBUST/PROMISING).**
1. **DAXEUR 15m own — PROMISING.** IS 77.8% (PF 1.51, WR 42.6%, DD 9.9%, 237 tr, AvgD $6.09); OOS 24.4% (PF 1.67, WR 48.8%, DD 8.3%, 84 tr, AvgD $4.45); WF 2/4 (agg 9.9%); MC 0.04/0.91/0.87; stab 90%. Params: `60m/1/0.0/0.5/20/2.0/EMA/gate0/cont0.25/swing4/0.0/0.75/1.0/80.0/3.0/180/60/none/SELL/risk_1pct`.
2. **NDXUSD 5m et — ROBUST.** IS 83.7% (PF 1.77, WR 46.1%, DD 5.5%, 165 tr, AvgD $6.55); OOS 22.1% (PF 1.47, WR 38.6%, DD 7.5%, 70 tr, AvgD $4.04); WF 3/4 (agg 15.1%); MC 0.21/0.79/0.76; stab 90%. Params: `30m/0/0.0/0.35/20/1.25/VWAP/gate1/cont0.25/ATR8/0.1/1.5/0.5/200.0/3.0/180/10/combo_vwap_htf1_prevny/BOTH/risk_1pct`.
3. **ETHUSD 15m et — PROMISING.** IS 54.1% (PF 1.60, WR 46.7%, DD 9.2%, 180 tr, AvgD $4.24); OOS 19.3% (PF 1.56, WR 44.7%, DD 7.9%, 76 tr, AvgD $3.52); WF 2/4 (agg -3.1%); MC 0.06/0.82/0.77; stab 92%. Params: `30m/0/0.0/0.35/13/0.5/EMA/gate1/cont0.0/ATR12/0.25/1.5/1.0/0.0/3.0/150/30/vwap/SELL/risk_1pct`.

**SPXUSD 5m et** (+20.6%) and **DAXEUR 5m et** (+16.6%) are FAIL_PROP_OOS (OOS DD 13.8%/12.8% >12%); **DSHUSD 1m et** is ROBUST but IS +184.4% vs OOS +1.0%.

![DAXEUR 15m own equity](trend_pullback/charts/DAXEUR_15m_own_equity.png)
![DAXEUR 15m own drawdown](trend_pullback/charts/DAXEUR_15m_own_drawdown.png)

All 76 cells have equity/drawdown charts in `results/trend_pullback/charts/` (`<SYM>_<TF>_<clock>_equity.png`, `_drawdown.png`) and full/OOS trades in `results/trend_pullback/trades/`; charts were not visually inspected.

## 5. Limitations and files

Bid OHLC only; fixed repo costs; no volume/tick fills. VWAP = equal-weight typical price. US holiday guard applies to all symbols/clocks. 50K guard dollars on $10K make Stage A/B non-prop-compliant; Stage C uses 1% risk and 5%/12% gates. Integer A skips days where one lot exceeds budget. Search is random. One trade/day makes post-loss lock/max-losses non-binding. Data ends 2025-12-30.

Files in `results/trend_pullback/`: `stage_a_baseline.csv`, `stage_b_filters.csv`, `stage_c_best.csv`, `validation_walkforward.csv`, `walkforward_folds.csv`, `validation_mc.csv`, `validation_stability.csv`, `overfitting_assessment.csv`, `STAGE_B_OWN_MATRIX.md` (Appendix A, own-session B matrix), `manifest.json`, `charts/`, `trades/`, `run.log`. Code: `python/trend_pullback_engine.py`, `trend_pullback_kernels.py`, `run_trend_pullback.py`, `assemble_trend_pullback.py`, `make_report_trend_pullback.py`.

## 6. خلاصه فارسی

- **داده و پورت:** فایل Rust با پیش‌فرض‌های MNQ 5m و Topstep 50K پورت شد؛ داده ۱ دقیقه‌ای بید Dukascopy، ۱۱ نماد، ۲۰۲۱ تا ۲۰۲۵-۱۲-۳۰، IS تا ۲۰۲۴-۰۶-۳۰ و هولداوت قفل‌شده از ۲۰۲۴-۰۷-۰۱. زمان نیویورک با `zoneinfo` به UTC تبدیل شد. چون حجم نداریم، VWAP میانگین ساده (H+L+C)/3 از باز شدن سشن تا کندل فعلی است.
- **دو ساعت سشن:** `et` برای همه ۰۹:۳۰–۱۶:۰۰ نیویورک؛ `own` برای ۸ نماد غیرآمریکایی از سشن خودشان با همان فاصله‌ها. تعطیلات/بسته‌شدن زودهنگام آمریکا و Good Friday عیناً از Rust پیاده شد. ۷۶ سلول: ۴۴ ET و ۳۲ own.
- **مرحله A:** با پیش‌فرض ۵۰K (ریسک ۴۰۰ دلار، حداکثر ۵۰ قرارداد) فقط ۲ سلول ET (NDXUSD 15m، LTCUSD 15m) و ۱ سلول own (DAXEUR 15m) در هر دو دوره مثبت‌اند. روی حساب ۱۰ هزار دلاری ریسک ۴٪ و حد ضرر روزانه ۸٪ می‌شود و بیشتر سلول‌ها در A/B صفر یا منفی‌اند؛ پنهان نشده است.
- **مرحله B:** VWAP همان شرط پایه است. فیلترهای VWAP+HTF1+NY و All میانگین OOS ET را از ۴۵٪- به ۱۲٪- و سلول‌های مثبت را به ۱۷ از ۴۴ رساندند. جدول کامل ET در گزارش و own در CSV و Appendix A است.
- **مرحله C:** ۴٬۰۰۰ ترکیب در هر سلول (۳۰۴٬۰۰۰ کل) با ریسک ۱٪ کسری، حداقل ۳۰ معامله IS، سقف افت ۱۲٪ و ضرر روزانه ۵٪. ۴۴/۴۴ ET و ۳۱/۳۲ own معتبرند؛ تنها XAGUSD 1m own معتبر ندارد (۰ ترکیب، ۳۲ معامله، ۱۴٫۸٪-).
- **اعتبارسنجی:** ROBUST ۴، PROMISING ۱۵، WEAK ۱۲، FAIL_PROP_OOS ۴۵. ROBUST: NDXUSD 5m ET، SPXUSD 15m ET، DSHUSD 1m/5m ET. برترها: DAXEUR 15m own (OOS +۲۴٫۴٪، DD ۸٫۳٪، WF ۲/۴، P12 ۰٫۰۴)، NDXUSD 5m ET (OOS +۲۲٫۱٪، DD ۷٫۵٪، WF ۳/۴، P12 ۰٫۲۱)، ETHUSD 15m ET (+۱۹٫۳٪). SPXUSD 5m ET و DAXEUR 5m ET به‌خاطر DD بیش از ۱۲٪ FAIL_PROP_OOS هستند. ریسک overfitting جدی است.
