# AS Trade Indicator Scalp1 — Stage 2: Full Statistics, DXY on DAXEUR, Dominance on ETHUSD, Volume Profile

**Scope:** follow-up to `results/REPORT_SCALP.md`; same engine, 1-minute Dukascopy bid data (11 symbols, 2021-01-01..2025-12-30), costs (half spread both sides, $4.20/lot round turn on EURUSD/XAUUSD/XAGUSD, 0.015% swap per day, 1:10 crypto cap, 1% risk per trade, $10,000 per config, stop below 5% of start) and split: **IS 2021-01-01..2024-06-30, holdout 2024-07-01..2025-12-31**. IS selection only.

**New data:** (1) ICE US Dollar Index (DXY) 1-minute bid 2021-2025 from HistData.com, instrument UDX/USD (`data/extra/dxy_m1.csv`); (2) ETH.D and BTC.D daily 00:00 UTC snapshots from the public CoinMarketCap web endpoint (`data/dominance_daily.csv`).

**Code:** `python/scalp2_engine.py` (extended kernel, Volume Profile builder), `scalp2_stats.py`, `scalp2_dax.py`, `scalp2_eth.py`, `scalp2_vp.py`, `fetch_extra_data.py`, `make_report_scalp2.py`.

## Verdict

### Part 1 — the four configs hold up, with low win rates and long losing streaks

| Config | IS % | Holdout % | Trades IS/OOS | Wins | Losses | Win rate | PF | Max daily DD % | Max total DD % | Max consec. losses | Positive months |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DAXEUR 15m p20 x 3.5 fixed_3R_be1R | +131.3% | +38.5% | 1078/494 | 337 | 1235 | 21.4% | 1.12 | 6.0 | 35.9 | 34 | 38/60 |
| ETHUSD 60m p13 x 4 trail | +126.4% | +48.2% | 485/207 | 245 | 447 | 35.4% | 1.34 | 9.9 | 23.0 | 12 | 37/60 |
| DAXEUR 60m p10 x 1.5 fixed_3R | +80.9% | +29.1% | 920/418 | 385 | 953 | 28.8% | 1.07 | 5.6 | 45.5 | 23 | 35/60 |
| NDXUSD 15m p20 x 6 trail | +63.6% | +49.4% | 1271/558 | 668 | 1161 | 36.5% | 1.08 | 15.9 | 53.4 | 14 | 31/60 |

Stage-1 cells re-run and match `results/scalp_tuning.csv`. *Trades* = closed trades, split by entry time. *Wins/losses* = net result > 0 / < 0 after costs. *PF* = gross profit / gross loss. *Max daily DD* = largest peak-to-trough drop of bar-close equity inside one UTC day; *max total DD* over 5 years. *Positive months* of the 60 tested months. Holdout % on IS end equity.

All four win more than half of their months but win rates are 21–37% and losing streaks are long (34, 23, 12, 14). ETHUSD 60m has the best risk profile (PF 1.34, total DD 23.0%, daily DD 9.9%); NDXUSD 15m the deepest (53.4% total, 15.9% in a day).

### Part 2 — DXY does not improve DAXEUR on in-sample data; one session filter does on 15m

Return correlation DAXEUR–DXY over 5 years: -0.10 (15m), -0.11 (60m). No one of the 17 DXY filters raises IS sum R on either config (15m baseline 96.7R, best DXY `dxy_mom_1h` 79.6R; 60m 75.4R vs 64.3R). On 15m `dxy_mom_4h` has a better holdout (+67.4%, 55.4R) but lower IS (+78.9%, 66.0R), so IS selection rejects it. **Sessions on 15m:** `skip_asia_before07` raises IS +131.3% -> +188.9% (sum R 96.7 -> 116.4) and holdout +38.5% -> +75.3% (61.2R); `london_07_16` and `skip_fri` improve only holdout. **On 60m** `london_07_16` is the only single filter above baseline IS (79.7R vs 75.4R, +95.3%) with about equal holdout (+30.6%, 30.6R vs 31.1R). The IS-best 60m combo `dxy_mom_1h+skip_fri` (+120.0% IS) fails in holdout (-3.7%); the IS-best 15m combo `dxy_below_ema20+skip_asia_before07` (106.1R) is below `skip_asia_before07` alone and lower in holdout. DXY adds nothing on top.

### Part 3 — dominance (ETH.D / BTC.D) does not improve any ETHUSD timeframe

Dominance data is daily (00:00 UTC), so filters act on the daily dominance trend, not intraday rotation. No dominance variant beats the baseline IS sum R on any config: 60m baseline +126.4% (97.8R), best dominance `btcd_above_ema50` 92.2R (holdout +22.7%, 23.9R vs baseline +48.2%, 44.8R); on 15m and 5m every dominance filter lowers IS sum R (baseline 120.1R, 82.3R). Sessions: on 60m `skip_tue` is the only single above baseline IS (+136.9%, 101.9R) but holdout is lower (+35.4% vs +48.2%); on 15m `skip_fri` raises IS +176.0% -> +236.6% (138.6R) and holdout edges -13.6% -> -10.9%, still negative; 5m and 60m p18 have no session filter above baseline IS. Every IS-best combo fails to beat the baseline in both periods (60m `btcd_above_ema50+skip_day_open_close`: IS +119.9%, holdout +12.3%). **Weekend trades are allowed in the baseline** (no engine restriction); `skip_weekend` cuts IS sum R on 60m (24.9 vs 97.8), 15m (110.6 vs 120.1) and 5m (48.9 vs 82.3). The 1m config is dead in-sample (-95%) with or without filters.

### Part 4 — Volume Profile gives no reliable out-of-sample gain

Pooled over 33 configs (best IS config per symbol for 5m, 15m, 60m) the baseline is 1,086.5R IS and -447.6R holdout. Every VP single variant and combo lowers pooled IS sum R (best pooled single `session/near_lvn` 437.3R IS, -412.8R holdout). Among the 8 configs positive in both periods in stage 1, only **DJIUSD 60m p20 m4.5 3R** improves both IS and holdout with a VP filter (`r24/dist_poc_ge1`: IS 34.2 -> 41.1R, holdout 9.4 -> 12.6R, 139/44 trades, sample too small). Other hits sit on losing baselines (ETHUSD 5m `dist_poc_ge1` holdout -32.9% -> +0.9%; DSHUSD 60m `va_inside` -25.6% -> +6.9%, 41 holdout trades): hypotheses only. `target_vaval` exits at a value-area edge while the stop stays at the trailing-stop distance; on 1:10 crypto leverage this compounds DSHUSD 5m IS total R to 2,481, then -97.7% in holdout: a sizing artifact, not an edge.

**Alternatives in this stage:** 3,296 full backtest runs = 3,252 new filter/exit alternatives + 44 baselines/stat reruns (section 5). Combined with stage 1: 61,332 full backtests. With this many tests the few positive cells are expected by chance; nothing here is a broad, robust improvement that is positive in both periods with a meaningful trade count.

## 2. Part 2 detail — DAXEUR, DXY and sessions

**DXY data:** HistData.com free UDX/USD 1-minute bid bars, yearly ASCII archives 2021-2025, saved by `python/fetch_extra_data.py` to `data/extra/dxy_m1.csv` (1,522,521 bars, 2021-01-04 01:00 UTC..2025-12-31 21:56 UTC; EST = UTC-5 no DST, converted to UTC). Yearly closes 95.672 / 103.229 / 101.045 / 108.252 / 97.969 match known DXY closes; 4h log-return correlation with Dukascopy EURUSD is -0.81. **No look-ahead:** a feature at DAXEUR bar close T uses only DXY bars closed at T; warm-up bars are not traded.

**Definitions.** `dxy_below_ema20/50/200`: long if DXY < EMA(20/50/200), short if > (EMA of DXY closes, same TF). `dxy_below_ema20_falling`: same plus EMA20 below its value 5 DXY bars earlier. `dxy_mom_1h/4h/1d`: long if DXY change over that lag < 0, short if > 0. `dxy_mom_4h_ge0.1pct`: long if 4h change <= -0.1%, short if >= +0.1%. `dxy_ema50_and_mom_4h`: DXY < EMA50 and 4h change < 0 for long. `dxy_long_only_when_weak_ema50` / `dxy_short_only_when_strong_ema50`: filter one side only. `dxy_corr20_le0`, `dxy_corr60_le0`, `dxy_corr20_le-0.2`, `dxy_corr60_le-0.2`, `dxy_corr20_ge0`: trade only if the rolling Pearson correlation of DAXEUR and DXY log returns over N bars is in range; `dxy_corr20_le0_and_weak` = EMA50 rule plus corr20 <= 0. Short-side rules mirror long. Sessions (UTC, entry bar close): `london_07_16` 07-16; `ny_open_1330_17` 13:30-17:00; `ny_afternoon_17_21` 17-21; `dax_session_08_1630` 08:00-16:30; `skip_dax_open_close` no entry 08:00-08:30 or 16:00-16:30; `skip_asia_before07` no entry before 07:00; `skip_mon`..`skip_fri` no entry that UTC weekday.

| Filter | 15m IS % | 15m holdout % | 15m trades IS/OOS | 15m sum R IS/OOS | 60m IS % | 60m holdout % | 60m trades IS/OOS | 60m sum R IS/OOS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **baseline** | +131.3% | +38.5% | 1078/494 | 96.7/38.3 | +80.9% | +29.1% | 920/418 | 75.4/31.1 |
| `dxy_below_ema20` | +72.1% | +2.8% | 777/366 | 63.8/6.9 | -5.3% | +22.1% | 613/285 | 6.1/22.6 |
| `dxy_below_ema50` | -2.6% | +32.2% | 796/368 | 6.5/32.3 | -0.9% | -9.6% | 617/306 | 10.9/-7.4 |
| `dxy_below_ema200` | +10.4% | -10.8% | 834/376 | 19.5/-7.3 | +58.9% | +28.7% | 646/304 | 56.9/30.2 |
| `dxy_below_ema20_falling` | +63.8% | +35.5% | 659/303 | 57.2/34.3 | -20.6% | +38.8% | 511/244 | -13.2/35.0 |
| `dxy_mom_1h` | +104.9% | -12.7% | 677/331 | 79.6/-9.9 | +68.9% | +16.5% | 598/272 | 64.3/17.6 |
| `dxy_mom_4h` | +78.9% | +67.4% | 678/302 | 66.0/55.4 | +69.5% | -4.3% | 551/257 | 64.0/-2.4 |
| `dxy_mom_1d` | -27.3% | +23.8% | 683/314 | -24.8/25.1 | -6.0% | +29.0% | 567/277 | 4.6/28.0 |
| `dxy_mom_4h_ge0.1pct` | +47.4% | +26.7% | 343/159 | 42.8/25.7 | +47.0% | +5.9% | 294/150 | 45.6/6.0 |
| `dxy_ema50_and_mom_4h` | +33.5% | +57.3% | 550/255 | 35.0/48.5 | -8.3% | -7.0% | 416/192 | -0.2/-6.3 |
| `dxy_long_only_when_weak_ema50` | +23.4% | +16.2% | 1050/479 | 33.1/20.5 | +15.4% | -18.7% | 809/388 | 29.2/-16.8 |
| `dxy_short_only_when_strong_ema50` | +8.0% | +36.3% | 937/436 | 18.1/36.1 | +12.4% | +25.1% | 776/356 | 25.2/27.0 |
| `dxy_corr20_le0` | +25.3% | +10.8% | 717/331 | 30.5/13.8 | +27.1% | +42.4% | 623/256 | 36.0/37.7 |
| `dxy_corr60_le0` | +16.5% | +17.3% | 701/328 | 23.0/19.4 | -25.5% | +28.8% | 685/260 | -16.9/27.6 |
| `dxy_corr20_le-0.2` | +6.0% | +10.0% | 504/200 | 11.0/11.9 | +31.9% | +19.0% | 442/173 | 36.9/18.3 |
| `dxy_corr60_le-0.2` | -20.0% | +0.2% | 412/144 | -18.2/1.9 | -1.7% | +37.8% | 341/95 | 3.7/33.9 |
| `dxy_corr20_ge0` | -2.6% | +68.4% | 563/267 | 3.3/55.5 | -35.1% | +0.5% | 490/209 | -34.8/2.4 |
| `dxy_corr20_le0_and_weak` | -4.0% | +44.2% | 494/219 | 1.2/39.1 | -11.8% | +9.9% | 388/184 | -4.5/10.4 |
| `london_07_16` | +118.6% | +69.9% | 742/308 | 86.6/56.9 | +95.3% | +30.6% | 703/313 | 79.7/30.6 |
| `ny_open_1330_17` | -13.9% | +4.2% | 296/130 | -11.9/5.7 | +101.9% | +5.2% | 272/114 | 76.4/5.8 |
| `ny_afternoon_17_21` | +15.6% | +6.2% | 157/56 | 16.1/6.7 | -8.9% | +1.5% | 172/63 | -6.7/2.5 |
| `dax_session_08_1630` | +28.1% | +18.6% | 598/260 | 31.4/20.1 | +82.4% | +21.6% | 663/297 | 72.2/23.1 |
| `skip_dax_open_close` | +79.0% | +27.5% | 1092/509 | 71.1/30.2 | +41.8% | +49.7% | 855/358 | 49.8/45.2 |
| `skip_asia_before07` | +188.9% | +75.3% | 864/377 | 116.4/61.2 | +29.7% | +42.6% | 767/348 | 39.5/40.1 |
| `skip_mon` | +119.3% | +27.8% | 934/407 | 89.7/29.3 | +80.5% | -8.9% | 731/336 | 72.2/-5.4 |
| `skip_tue` | +60.9% | +28.0% | 992/451 | 59.1/29.8 | -2.4% | -2.5% | 829/380 | 11.7/2.2 |
| `skip_wed` | +63.4% | +12.3% | 1020/455 | 60.9/16.8 | -17.4% | +34.5% | 845/373 | -4.0/33.7 |
| `skip_thu` | -41.7% | +10.7% | 1087/453 | -42.1/15.2 | -45.6% | -13.1% | 862/369 | -46.7/-9.6 |
| `skip_fri` | +94.9% | +52.4% | 1195/537 | 81.1/48.7 | +29.7% | +39.9% | 956/432 | 42.4/39.3 |

Configs: DAXEUR 15m p20 x 3.5 fixed_3R_be1R and DAXEUR 60m p10 x 1.5 fixed_3R. PF and max DD for every row: `results/scalp2_dax.csv` (432 rows). **DXY x session combos:** all 17 x 11 = 187 pairs per config; top 6 by IS sum R per config below (full rows in the CSV).

| Config | Combo (top 6 by IS sum R) | IS % | Holdout % | Trades IS/OOS | sum R IS/holdout |
|---|---|---:|---:|---:|---:|
| DAXEUR 15m | `dxy_below_ema20+skip_asia_before07` | +168.1% | +41.2% | 588/265 | 106.1/38.1 |
| DAXEUR 15m | `dxy_mom_1h+skip_fri` | +159.3% | -5.2% | 611/290 | 102.6/-2.1 |
| DAXEUR 15m | `dxy_mom_4h+skip_asia_before07` | +141.7% | +61.7% | 504/225 | 94.4/51.1 |
| DAXEUR 15m | `dxy_mom_1h+skip_dax_open_close` | +132.3% | -10.5% | 648/317 | 92.0/-7.5 |
| DAXEUR 15m | `dxy_mom_1h+skip_asia_before07` | +132.8% | +6.7% | 522/241 | 90.8/9.3 |
| DAXEUR 15m | `dxy_below_ema20_falling+skip_asia_before07` | +127.6% | +69.7% | 512/225 | 88.8/56.2 |
| DAXEUR 60m | `dxy_mom_1h+skip_fri` | +120.0% | -3.7% | 547/250 | 90.1/-2.1 |
| DAXEUR 60m | `dxy_short_only_when_strong_ema50+dax_session_08_1630` | +119.3% | +10.9% | 533/231 | 88.7/12.8 |
| DAXEUR 60m | `dxy_short_only_when_strong_ema50+london_07_16` | +111.3% | +14.6% | 572/247 | 85.6/16.4 |
| DAXEUR 60m | `dxy_mom_4h+london_07_16` | +87.8% | -6.1% | 389/181 | 71.8/-5.6 |
| DAXEUR 60m | `dxy_below_ema200+london_07_16` | +88.5% | +41.1% | 424/184 | 70.6/37.7 |
| DAXEUR 60m | `dxy_below_ema200+skip_mon` | +82.6% | +33.3% | 487/238 | 68.4/32.9 |

## 3. Part 3 detail — ETHUSD, dominance and sessions

**Dominance data:** CoinMarketCap public web endpoint `https://api.coinmarketcap.com/data-api/v3/global-metrics/quotes/historical?convertId=2781&format=chart&interval=1d&timeStart=1609459200&timeEnd=1767139200` (no key), daily 00:00 UTC `btcDominance` and `ethDominance`, saved to `data/dominance_daily.csv` by `fetch_extra_data.py` (1,824 rows 2021-01-01..2025-12-31; 2 missing days forward-filled; ETH.D 11.00% -> 12.00%, BTC.D 70.45% -> 59.07%). **Mapping:** at bar close T the day's 00:00 UTC snapshot and older values are known, so features use day D of T only. Features: ETH.D / BTC.D vs EMA(10/20/50), N-day change (1, 3, 7), ETH.D > EMA20 with 7-day rise. ETH.D `above/rise` = long when strong, short when weak (`below/fall` opposite); BTC.D variants are the inverse. **Configs:** best IS config per TF plus the second 60m both-positive config.

| Config | IS % | Holdout % | Trades IS/OOS | Win rate % | PF | Max DD % | sum R IS/holdout |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1m p9 m6 trail (dead IS) | -95.0% | +0.0% | 6586/0 | 32.8 | 0.91 | 96.1 | -235.7/0.0 |
| 5m p20 m4.5 fixed_3R | +74.7% | -32.9% | 1591/576 | 27.5 | 1.01 | 63.7 | 82.3/-32.5 |
| 15m p12 m5 trail | +176.0% | -13.6% | 1379/628 | 34.1 | 1.06 | 34.6 | 120.1/-5.4 |
| 60m p13 m4 trail | +126.4% | +48.2% | 485/207 | 35.4 | 1.34 | 23.0 | 97.8/44.8 |
| 60m p18 m3 fixed_3R_be1R | +79.7% | +3.1% | 434/177 | 20.9 | 1.19 | 19.8 | 63.0/5.7 |

**Dominance filters — sum R IS / holdout per config (21 variants):**

| Variant | 1m p9 m6 | 5m p20 m4.5 3R | 15m p12 m5 | 60m p13 m4 | 60m p18 m3 3Rbe |
|---|---:|---:|---:|---:|---:|
| *baseline* | -235.7/0.0 | 82.3/-32.5 | 120.1/-5.4 | 97.8/44.8 | 63.0/5.7 |
| `ethd_above_ema10` | -251.3/0.0 | -3.1/-14.2 | 77.0/-10.4 | 45.1/32.1 | 32.4/-5.6 |
| `ethd_below_ema10` | -251.8/0.0 | -20.7/-10.5 | 45.2/4.9 | 58.6/12.6 | 27.2/-11.0 |
| `ethd_above_ema20` | -251.2/0.0 | -56.3/18.9 | 49.2/-17.7 | 25.4/23.5 | 28.6/-6.7 |
| `ethd_below_ema20` | -250.5/0.0 | -41.5/0.7 | 73.0/12.3 | 78.3/21.2 | 29.9/-8.0 |
| `ethd_above_ema50` | -256.9/0.0 | -34.2/16.1 | 10.8/6.1 | 14.5/31.5 | 11.3/-7.0 |
| `ethd_below_ema50` | -247.9/0.0 | -56.3/-12.4 | 111.4/-11.5 | 89.2/13.3 | 33.7/-11.0 |
| `ethd_rise_1d` | -254.7/0.0 | -84.2/-27.0 | 60.5/-32.1 | 28.3/35.0 | 26.0/-4.4 |
| `ethd_fall_1d` | -251.2/0.0 | -24.9/-51.9 | 63.5/26.6 | 75.5/9.8 | 31.2/2.4 |
| `ethd_rise_3d` | -244.6/0.0 | -65.7/-40.7 | 79.8/-9.4 | 52.1/6.7 | 42.5/4.4 |
| `ethd_fall_3d` | -257.4/0.0 | -70.3/-16.5 | 34.2/3.9 | 18.9/38.0 | 26.0/12.2 |
| `ethd_rise_7d` | -244.8/0.0 | -65.1/-25.4 | 19.9/-9.9 | -3.3/9.8 | 18.2/-24.7 |
| `ethd_fall_7d` | -262.5/0.0 | -49.7/-9.5 | 94.9/4.5 | 74.3/35.0 | 60.5/0.2 |
| `ethd_above_ema20_and_rise7d` | -252.9/0.0 | -50.5/-13.7 | 17.9/-16.4 | -11.2/17.0 | 22.1/-12.7 |
| `btcd_below_ema20` | -256.6/0.0 | -28.8/-14.0 | 62.5/1.4 | 23.0/23.2 | 12.5/-8.8 |
| `btcd_above_ema20` | -247.9/0.0 | -78.4/47.6 | 59.8/-6.8 | 80.8/21.5 | 27.7/-7.1 |
| `btcd_below_ema50` | -263.7/0.0 | -51.9/13.6 | 31.8/6.6 | 11.5/20.8 | -10.7/-7.0 |
| `btcd_above_ema50` | -243.1/0.0 | -46.6/25.1 | 90.5/-12.0 | 92.2/23.9 | 47.6/-8.0 |
| `btcd_fall_3d` | -261.0/0.0 | -55.7/-47.3 | 104.6/-13.5 | 64.7/16.6 | 45.6/1.1 |
| `btcd_rise_3d` | -248.2/0.0 | -71.5/13.1 | 9.4/8.1 | 6.3/28.1 | -3.8/-15.5 |
| `btcd_fall_7d` | -242.3/0.0 | 7.7/-43.7 | 105.2/-28.8 | 41.3/27.2 | 28.1/-21.0 |
| `btcd_rise_7d` | -258.0/0.0 | -149.3/52.7 | 9.6/23.4 | 29.7/17.6 | 2.2/-2.5 |

**Session / day-of-week filters — sum R IS / holdout per config (13 variants; weekends allowed in the baseline):**

| Variant | 1m p9 m6 | 5m p20 m4.5 3R | 15m p12 m5 | 60m p13 m4 | 60m p18 m3 3Rbe |
|---|---:|---:|---:|---:|---:|
| *baseline* | -235.7/0.0 | 82.3/-32.5 | 120.1/-5.4 | 97.8/44.8 | 63.0/5.7 |
| `london_07_16` | -256.3/0.0 | 6.7/-42.4 | 60.2/-47.7 | 21.0/36.3 | -11.1/-2.9 |
| `ny_open_1330_17` | -274.8/0.0 | -38.2/8.6 | 50.4/-35.9 | -8.5/41.9 | -11.7/-17.6 |
| `ny_afternoon_17_21` | -260.8/0.0 | -24.6/-15.8 | 9.8/-6.2 | 39.7/-8.0 | 14.9/-5.5 |
| `asia_00_07` | -267.1/0.0 | -113.6/32.5 | -5.6/41.1 | 48.1/12.2 | 30.1/10.4 |
| `skip_asia` | -241.2/0.0 | -13.3/-29.0 | 125.7/-46.6 | 49.7/32.6 | 29.4/8.3 |
| `skip_day_open_close` | -237.8/0.0 | 55.4/-35.5 | 116.8/-6.9 | 94.8/36.9 | 54.1/1.9 |
| `skip_weekend` | -233.6/0.0 | 48.9/-29.8 | 110.6/36.3 | 24.9/38.8 | 48.2/7.7 |
| `weekend_only` | -272.8/0.0 | -79.8/-18.2 | 9.5/-41.7 | 72.9/6.0 | -5.2/-21.0 |
| `skip_mon` | -254.6/0.0 | 29.9/-36.2 | 56.1/-8.4 | 83.4/33.2 | 43.8/-10.9 |
| `skip_tue` | -226.7/0.0 | 62.7/-7.5 | 83.6/-28.1 | 101.9/34.9 | 47.7/-0.3 |
| `skip_wed` | -245.7/0.0 | 55.1/21.9 | 118.3/-4.6 | 95.2/30.7 | 52.8/10.0 |
| `skip_thu` | -227.8/0.0 | 31.9/-25.7 | 93.1/-18.8 | 92.7/39.0 | 42.6/-1.9 |
| `skip_fri` | -244.2/0.0 | 2.5/-48.9 | 138.6/-3.6 | 90.9/47.2 | 56.7/2.7 |

Sessions (UTC): `london_07_16` 07-16; `ny_open_1330_17` 13:30-17:00; `ny_afternoon_17_21` 17-21; `asia_00_07` 00-07; `skip_asia` no entry 00-07; `skip_day_open_close` no entry 00:00-00:30 or 23:30-24:00; `skip_weekend` no Saturday/Sunday entry; `weekend_only` Sat/Sun only; `skip_mon`..`skip_fri` no entry that UTC weekday. **Combos:** all 21 x 13 = 273 pairs per config; top 3 by IS sum R per config below (full rows in `results/scalp2_eth.csv`, 1,540 rows).

| Config | Combo (top 3 by IS sum R) | IS % | Holdout % | Trades IS/OOS | sum R IS/holdout |
|---|---|---:|---:|---:|---:|
| 1m p9 m6 | `ethd_below_ema20+ny_open_1330_17` | -83.0% | -53.3% | 1758/690 | -154.6/-70.4 |
| 1m p9 m6 | `btcd_fall_3d+ny_afternoon_17_21` | -82.9% | -70.9% | 1872/729 | -154.7/-119.0 |
| 1m p9 m6 | `ethd_below_ema50+ny_open_1330_17` | -83.2% | -47.8% | 1751/695 | -156.0/-58.9 |
| 5m p20 m4.5 | `btcd_fall_7d+skip_wed` | +21.3% | -7.9% | 1354/601 | 39.6/1.4 |
| 5m p20 m4.5 | `ethd_rise_7d+london_07_16` | +21.3% | -37.5% | 984/431 | 34.3/-39.8 |
| 5m p20 m4.5 | `ethd_above_ema20_and_rise7d+london_07_16` | +20.8% | -19.3% | 832/342 | 32.4/-16.4 |
| 15m p12 m5 | `ethd_below_ema50+skip_asia` | +200.3% | -23.3% | 574/242 | 118.7/-24.1 |
| 15m p12 m5 | `ethd_fall_7d+skip_asia` | +181.4% | -26.9% | 585/251 | 114.0/-29.1 |
| 15m p12 m5 | `ethd_below_ema50+skip_weekend` | +187.8% | +4.1% | 514/243 | 113.4/7.7 |
| 60m p13 m4 | `btcd_above_ema50+skip_day_open_close` | +119.9% | +12.3% | 236/106 | 92.1/14.5 |
| 60m p13 m4 | `btcd_above_ema50+skip_thu` | +117.6% | +30.7% | 212/95 | 90.7/30.2 |
| 60m p13 m4 | `btcd_above_ema50+skip_tue` | +113.2% | +8.6% | 211/90 | 88.8/11.1 |
| 60m p18 m3 | `btcd_fall_3d+skip_fri` | +65.1% | +4.1% | 265/113 | 53.4/5.4 |
| 60m p18 m3 | `btcd_fall_3d+skip_weekend` | +65.1% | +4.6% | 247/104 | 53.2/5.7 |
| 60m p18 m3 | `btcd_fall_3d+skip_tue` | +64.8% | -6.8% | 242/102 | 53.0/-6.0 |

## 4. Part 4 detail — Volume Profile method and tables

**Configs (33):** best IS config of 5m, 15m, 60m per symbol from stage 1 (best exit per symbol/TF by IS net % in `results/scalp_best_tuned.csv`; 11 x 3). 1m is excluded because every 1m best cell is dead in-sample (-95%) or dies in holdout. Negative-baseline configs are kept.

**Profile method (from 1m bars):** the OHLC feed has no volume, so a **range-based volume** proxy is used: at base bar close T, take the 1m bars of the window, 48 equal bins over window low..high; each 1m bar adds its high-low range uniformly over the bins it spans. POC = centre of the heaviest bin. Value area = 70% of total, grown from POC by heavier adjacent bin; VAH/VAL = its edges. HVN = bin >= 1.5 x mean; LVN = 0 < bin <= 0.5 x mean. Windows: `session` = current UTC day 1m bars to T (min 60); `r24` = last 24h (min 720); `r96` = last 96 base bars (min 60 1m bars). Code: `vp_profile_features` in `python/scalp2_engine.py`.

**Variants (9 per source):** `poc_side` long only close > POC / short only close < POC; `va_breakout` long only close > VAH / short only close < VAL; `va_inside` entry only VAL <= close <= VAH; `reclaim_poc` long close > POC with close <= POC in the last 3 bars (short mirror); `skip_hvn` no entry within 0.5 ATR(14) of an HVN centre; `near_lvn` entry only within 0.5 ATR(14) of an LVN centre; `dist_poc_le1` / `dist_poc_ge1` entry only if |close - POC| <= / >= 1.0 ATR(14); `target_vaval` exit at VAH (long) / VAL (short), stop = trailing stop at entry, no break-even, skip if edge < 0.3 ATR(14) beyond entry. **Combos:** the 3 entry variants with the highest pooled IS sum R per source, as pairs and triple (4 combos); `target_vaval` excluded.

**Pooled over 33 configs** (baseline 1,086.5R IS, -447.6R holdout). *IS+* = configs where the variant raises IS sum R vs that config's baseline; *Both* = raises both IS and holdout sum R. Pooled columns sum over configs.

| Source | Variant / combo | IS sum R | Holdout sum R | IS+ | Both |
|---|---|---:|---:|---:|---:|
| — | *baseline* | 1,086.5 | -447.6 | — | — |
| session | `near_lvn` | 437.3 | -412.8 | 10/33 | 6/33 |
| session | `poc_side` | 360.8 | -268.5 | 9/33 | 3/33 |
| session | `dist_poc_ge1` | 66.0 | -636.7 | 6/33 | 4/33 |
| session | `va_breakout` | -67.7 | -263.0 | 8/33 | 3/33 |
| session | `skip_hvn` | -211.8 | -408.4 | 7/33 | 5/33 |
| session | `reclaim_poc` | -238.8 | -387.6 | 4/33 | 2/33 |
| session | `dist_poc_le1` | -457.1 | -317.6 | 6/33 | 4/33 |
| session | `va_inside` | -591.0 | -620.8 | 4/33 | 2/33 |
| session | `target_vaval` | -984.1 | -787.9 | 2/33 | 0/33 |
| session | combo `near_lvn+poc_side` | 144.9 | -233.6 | 11/33 | 5/33 |
| session | combo `near_lvn+poc_side+dist_poc_ge1` | -124.9 | -241.3 | 7/33 | 4/33 |
| session | combo `near_lvn+dist_poc_ge1` | 36.4 | -400.2 | 9/33 | 6/33 |
| session | combo `poc_side+dist_poc_ge1` | -113.7 | -312.1 | 7/33 | 2/33 |
| r24 | `near_lvn` | 319.9 | -334.4 | 9/33 | 5/33 |
| r24 | `dist_poc_ge1` | 15.0 | -570.7 | 6/33 | 2/33 |
| r24 | `skip_hvn` | -182.4 | -356.5 | 5/33 | 1/33 |
| r24 | `poc_side` | -240.2 | -411.9 | 7/33 | 2/33 |
| r24 | `dist_poc_le1` | -407.8 | -177.3 | 2/33 | 0/33 |
| r24 | `va_inside` | -434.5 | -362.7 | 2/33 | 1/33 |
| r24 | `va_breakout` | -463.5 | -330.4 | 4/33 | 2/33 |
| r24 | `reclaim_poc` | -529.4 | -233.1 | 3/33 | 1/33 |
| r24 | `target_vaval` | 708.6 | -841.0 | 2/33 | 0/33 |
| r24 | combo `near_lvn+dist_poc_ge1` | 128.2 | -334.2 | 6/33 | 4/33 |
| r24 | combo `near_lvn+dist_poc_ge1+skip_hvn` | 13.1 | -293.1 | 7/33 | 4/33 |
| r24 | combo `near_lvn+skip_hvn` | 75.9 | -293.7 | 7/33 | 4/33 |
| r24 | combo `dist_poc_ge1+skip_hvn` | -399.1 | -429.2 | 3/33 | 1/33 |
| r96 | `dist_poc_ge1` | -41.9 | -422.6 | 5/33 | 2/33 |
| r96 | `poc_side` | -200.8 | -436.7 | 2/33 | 0/33 |
| r96 | `va_inside` | -342.4 | -587.9 | 4/33 | 2/33 |
| r96 | `near_lvn` | -395.4 | -353.2 | 3/33 | 2/33 |
| r96 | `dist_poc_le1` | -442.6 | -254.9 | 4/33 | 0/33 |
| r96 | `skip_hvn` | -687.1 | -412.0 | 4/33 | 1/33 |
| r96 | `va_breakout` | -754.1 | -222.6 | 2/33 | 1/33 |
| r96 | `reclaim_poc` | -764.4 | -141.4 | 2/33 | 1/33 |
| r96 | `target_vaval` | 11.5 | -820.2 | 2/33 | 0/33 |
| r96 | combo `dist_poc_ge1+poc_side` | -641.0 | -438.3 | 1/33 | 0/33 |
| r96 | combo `dist_poc_ge1+poc_side+va_inside` | -794.0 | -213.7 | 1/33 | 0/33 |
| r96 | combo `dist_poc_ge1+va_inside` | -780.9 | -357.5 | 1/33 | 0/33 |
| r96 | combo `poc_side+va_inside` | -505.2 | -393.6 | 4/33 | 1/33 |

**Per-config IS-best VP variant** (best of 27 singles by IS sum R per config; BOTH = raises IS and holdout sum R vs baseline):

| Config | Baseline IS% / OOS% | Best VP (source/variant) | VP IS% / OOS% | Base R IS/OOS | VP R IS/OOS | Flag |
|---|---|---|---|---|---|---|
| NDXUSD 5m p3 m6.0 1_5R | -15.7% / -0.1% | session/near_lvn | +43.0% / -14.4% | -13/4 | 39/-12 | IS only |
| NDXUSD 15m p20 m6.0 trail | +63.6% / +49.4% | r24/skip_hvn | +154.0% / +7.5% | 76/53 | 114/16 | IS only |
| NDXUSD 60m p17 m2.0 trail | +233.9% / -31.0% | session/near_lvn | +441.0% / -32.5% | 148/-26 | 193/-30 | IS only |
| DJIUSD 5m p3 m5.5 2R | -15.5% / -22.8% | session/dist_poc_le1 | +22.1% / -7.7% | -9/-26 | 24/-8 | BOTH |
| DJIUSD 15m p14 m4.5 3R_be1R | +83.9% / -18.9% | session/reclaim_poc | +63.1% / -15.6% | 67/-17 | 54/-13 | no |
| DJIUSD 60m p20 m4.5 3R | +39.4% / +7.3% | r24/dist_poc_ge1 | +49.6% / +10.8% | 34/9 | 41/13 | BOTH |
| ETHUSD 5m p20 m4.5 3R | +74.7% / -32.9% | session/dist_poc_ge1 | +109.9% / +0.9% | 82/-33 | 98/11 | BOTH |
| ETHUSD 15m p12 m5.0 trail | +176.0% / -13.6% | r96/va_inside | +187.1% / +11.8% | 120/-5 | 114/15 | no |
| ETHUSD 60m p13 m4.0 trail | +126.4% / +48.2% | r96/poc_side | +174.7% / -2.6% | 98/45 | 116/0 | IS only |
| BRNUSD 5m p15 m6.0 3R_be1R | +0.5% / -41.0% | session/dist_poc_le1 | +9.8% / -8.0% | 8/-47 | 12/-7 | BOTH |
| BRNUSD 15m p17 m4.5 3R_be1R | +52.1% / -28.0% | session/poc_side | +39.7% / -16.2% | 48/-31 | 39/-15 | no |
| BRNUSD 60m p7 m2.0 3R_be1R | +57.4% / -22.2% | session/reclaim_poc | +131.9% / -4.6% | 50/-21 | 90/-2 | BOTH |
| XAUUSD 5m p3 m5.5 1_5R | -36.9% / -28.6% | session/skip_hvn | -23.7% / -20.0% | -41/-29 | -22/-19 | BOTH |
| XAUUSD 15m p10 m6.0 3R | +18.6% / +5.0% | r96/dist_poc_ge1 | +27.5% / -12.5% | 18/8 | 26/-10 | IS only |
| XAUUSD 60m p17 m3.0 1_5R | +42.9% / -6.8% | r24/near_lvn | +41.5% / -13.0% | 39/-6 | 38/-13 | no |
| SPXUSD 5m p4 m3.5 3R | +42.0% / -60.9% | r24/near_lvn | +50.8% / -32.3% | 56/-85 | 54/-33 | no |
| SPXUSD 15m p15 m5.5 3R | +57.7% / -34.9% | session/dist_poc_ge1 | +39.4% / -16.4% | 50/-39 | 37/-14 | no |
| SPXUSD 60m p15 m2.0 trail | +52.5% / -66.4% | session/dist_poc_ge1 | +148.3% / -60.5% | 68/-99 | 107/-87 | BOTH |
| DAXEUR 5m p7 m5.5 3R | -5.8% / -17.4% | session/va_inside | +8.3% / -17.4% | 6/-13 | 17/-14 | IS only |
| DAXEUR 15m p20 m3.5 3R_be1R | +131.3% / +38.5% | r96/va_inside | +123.6% / +19.7% | 97/38 | 90/22 | no |
| DAXEUR 60m p10 m1.5 3R | +80.9% / +29.1% | session/va_breakout | +73.4% / -7.5% | 75/31 | 68/-5 | no |
| XAGUSD 5m p3 m6.0 3R | -74.0% / -12.5% | session/reclaim_poc | -24.7% / -11.0% | -132/-9 | -24/-11 | IS only |
| XAGUSD 15m p5 m6.0 3R_be1R | -1.4% / +16.7% | session/poc_side | -7.8% / +17.1% | 4/14 | -3/14 | no |
| XAGUSD 60m p4 m5.5 3R_be1R | +27.8% / -11.0% | session/poc_side | +36.7% / -11.1% | 24/-10 | 31/-10 | IS only |
| DSHUSD 5m p4 m3.0 3R | +80.6% / -63.6% | r24/target_vaval | huge* / -97.7% | 89/-94 | 2,481/-357 | IS only |
| DSHUSD 15m p3 m4.5 3R | +25.6% / -4.7% | r24/target_vaval | +1973.6% / -25.3% | 22/-2 | 328/-26 | IS only |
| DSHUSD 60m p12 m3.0 3R | +32.4% / -25.6% | session/va_inside | +35.8% / +6.9% | 28/-27 | 32/8 | BOTH |
| LTCUSD 5m p5 m6.0 3R | -36.8% / +90.0% | r24/near_lvn | +73.3% / +3.3% | -37/69 | 62/6 | IS only |
| LTCUSD 15m p3 m4.5 2R | +10.5% / +15.0% | r96/dist_poc_ge1 | +27.7% / +0.8% | 14/16 | 28/3 | IS only |
| LTCUSD 60m p13 m5.5 2R_be1R | +42.0% / +3.0% | session/poc_side | +49.6% / -0.0% | 35/5 | 40/2 | IS only |
| EURUSD 5m p3 m5.5 3R_be1R | -48.5% / -46.1% | r24/reclaim_poc | +16.5% / -39.7% | -62/-59 | 19/-50 | BOTH |
| EURUSD 15m p16 m6.0 3R_be1R | +1.9% / -37.5% | session/va_breakout | +29.1% / -43.4% | 5/-44 | 28/-54 | IS only |
| EURUSD 60m p11 m6.0 3R_be1R | +20.3% / -17.7% | r24/skip_hvn | +22.9% / -18.5% | 19/-18 | 21/-20 | IS only |

IS-best VP raises IS sum R on 24/33 configs and both IS and holdout on 9/33. `huge*` = `target_vaval` on DSHUSD 5m (value-area target with a trailing-stop-sized stop at 1:10 leverage; IS compounds absurdly, holdout ~-98%): a sizing artifact, not an edge. Full rows: `results/scalp2_vp.csv` (1,320).

## 5. Alternatives tested and overfitting

| Part | Configs | Alternatives per config | Runs |
|---|---:|---|---:|
| 1. Stats rerun of named configs | 4 | none (stage-1 cells) | 4 |
| 2. DAXEUR: DXY (17) + session (11) + combos (187) | 2 | 215 | 432 |
| 3. ETHUSD: dominance (21) + session (13) + combos (273) | 5 | 307 | 1,540 |
| 4. Volume Profile: 3 sources x (8 entry + 1 target + 4 combos) | 33 | 39 | 1,320 |
| **Stage 2 total** | | | **3,296** |

3,252 new filter/exit alternatives + 44 baselines/stat reruns. Stage 1 had 58,036 full backtests (55,440 tuning + 1,716 single-filter + 880 combo) plus 59,840 weekly candidate simulations; total with stage 2: **61,332**. All picks use IS only.

## 6. Reproduce

```bash
python3 python/fetch_extra_data.py     # DXY 1m (HistData) and dominance (CoinMarketCap) -> data/
python3 python/scalp2_stats.py        # part 1 -> results/scalp2_stats.csv/.json
python3 python/scalp2_dax.py          # part 2 -> results/scalp2_dax.csv + summary json
python3 python/scalp2_eth.py          # part 3 -> results/scalp2_eth.csv + summary json
python3 python/scalp2_vp.py           # part 4 -> results/scalp2_vp.csv + summary json (~7 min)
python3 python/make_report_scalp2.py  # this report
```

Committed: code, this report, `results/scalp2_stats.csv/.json` and the three `*_summary.json`. Not committed (scripts recreate them): `data/extra/` (DXY 1m, 81 MB), `data/dominance_daily.csv`, `results/scalp2_dax.csv`, `scalp2_eth.csv`, `scalp2_vp.csv`.
