# Multi-Agent 11-Symbol Trading System — Backtest and Optimization Report

**Data and costs:** 1-minute Dukascopy bid, 11 symbols, 2021-01-01..2025-12-30; IS 2021-01-01..2024-06-30, holdout 2024-07-01..2025-12-31; $10,000 account, 1% risk per trade, fractional base units, lot-step floor and leverage cap where the source engine has one, prop gates 5% daily / 12% total. 44 cells = 11 symbols x 1m/3m/5m/15m, ET session clock. Bid OHLC only; no volume, no tick fills; VWAP = equal-weight typical price.

**Honest scope:** the seven named projects cannot be installed and run in this sandbox. Their roles are implemented as deterministic Python modules in `python/multiagent/`. There are no LLM calls at backtest time. Results are sandbox backtests, not live-framework runs.

## 1. Seven-project mapping table

| Source project | Role used | Implemented here | Left out | Why |
|---|---|---|---|---|
| TradingAgents | Research desk: bull, bear, risk manager debate | Rule-based weighted vote over trend, momentum, volatility regime, session, recent R and the factor score (`router.py`). Bull = positive weighted legs, bear = negative legs, risk manager veto at 20-trade R < -6 or last 4 losses. No LLM. | LLM agents, memory, free-text debate | Must be deterministic and reproducible offline. |
| Freqtrade | Crypto-side rules and exit vocabulary | Crypto cells (ETHUSD, LTCUSD, DSHUSD) run with the repo's fractional 1% risk and explicit stop/target/trailing/time exits already in ORB, OR-mom, TrendPB, Fib, BTB, S&D and MeanRev modules. | Freqtrade exchange, dry-run, order types | Framework is not installed; exchange fills are absent from bid OHLC data. |
| Qlib | Quant factor layer | Rolling daily features: returns 1/5/20d, 20d volatility, RSI14, ATR ratio, distance from 20d VWAP, 20d range position, momentum spread; ridge linear score per symbol/timeframe, fitted on IS only, refit per walk-forward fold (`router.fit_factor`). | Qlib models, data handlers, Alpha158 library | Sandbox has no Qlib; simple linear score keeps it transparent. |
| NautilusTrader | Execution and backtest discipline | Existing repo engines use closed-bar signals, explicit fill rules, spread/slippage/commission, stop-first handling and position accounting; multi-agent portfolio consumes R streams sequentially with one position per account. Differences: vectorised/NumPy kernels, not an event-driven Nautilus message bus; commission/spread conventions inherited per engine. | Nautilus event bus, matching engine, venue adapters | Existing repo convention already defines fills; no Nautilus package installed. |
| LEAN (QuantConnect) | Universe and scheduling discipline | Per-symbol session-day calendars, warmup in each engine (ATR/EMA/pivot), 44-cell universe, scheduled IS-only re-selection of active symbols/modules per regime, cash and leverage caps in the engines. | LEAN universe files, data feed, live scheduling | Cannot run LEAN; session and warmup rules reused from existing engines. |
| Hummingbot | Market-making / inventory idea for mean reversion | MeanRev module only: one position, no averaging down, 20-bar z-score entry, mean target, ATR stop, max-hold exit, inventory limit 1 (`meanrev.py`). Never a live bot. | Order book, quotes, inventory skew, maker fees | No order-book/tick data and no live bot allowed. |
| Alpaca MCP | Paper-trading orchestration router | Router assigns each symbol/timeframe and regime to one module/preset, logs every routing decision in the routing CSVs, and records why a trade was skipped (vote threshold, risk veto, no regime module, overlap). | Alpaca account, paper order API, MCP server | No broker account or paper endpoint in the sandbox. |

**Decision table (deterministic research-desk vote, no lookahead).** Features for decision day D use only data through D-1. Trades for BTB and S&D have no direction in their existing trade buffers; their direction legs vote 0.

| Vote leg | Weight | +1 when | -1 when |
|---|---:|---|---|
| Trend (daily EMA20 + 5d return, through D-1) | 0.25 | Trade direction agrees with daily trend (opposite for MeanRev) | Disagrees |
| Momentum (prior 5d return sign) | 0.20 | Trade direction agrees with 5d momentum (opposite for MeanRev) | Disagrees |
| Volatility regime | 0.15 | High-vol: ORB/OR-mom/BTB; non-high-vol: TrendPB/Fib/S&D/MeanRev | High-vol non-breakout = -1; other cases 0 |
| Session window (UTC entry) | 0.15 | ORB 12-18; OR-mom/TrendPB/BTB/S&D 07-18; Fib/MeanRev any hour | Outside window |
| Recent module performance (prior R only) | 0.25 | tanh(sum R of prior 20 or 40 trades / 3) | same leg negative |
| Risk manager veto | veto | Allow | Skip: prior-window R sum < -6 or last 4 trades all losses |
| Factor leg (Qlib-style linear score) | 0 or 0.30 | Added to desk score: tanh(factor_score x direction x orientation) | same leg negative |
Router gate: total vote = desk score + factor_weight x factor leg >= vote_min. For each regime the IS-fitted router picks the module/preset with the highest IS sum R among eligible trades with at least min_regime_trades; if none, that regime is `none` (no trade).

## 2. Stage A — each module alone (baseline preset, 1% risk)

Values are IS net% / holdout net% for the same symbol/timeframe. Full PF, WR, DD, trades, average daily profit, prop flags and full-period numbers: `stage_a_modules.csv`. `pos both` = positive net and at least one trade in both periods.

|Cell|ORB|OR-mom|TrendPB|Fib|BTB|S&D|MeanRev|pos both|
|---|---|---|---|---|---|---|---|---:|
|BRNUSD 1m|-61/-33|-45/-42|-99/-94|-100/-100|-95/0|-95/0|-100/-100|0/7|
|BRNUSD 3m|-61/-33|-25/-17|-95/-75|-100/-100|-81/-74|-95/0|-100/-100|0/7|
|BRNUSD 5m|-61/-33|-27/-9|-87/-71|-99/-97|-75/-53|-94/-21|-100/-97|0/7|
|BRNUSD 15m|-59/-35|-4/-6|-61/-47|-58/-44|-19/-20|8/20|-74/-50|1/7|
|DAXEUR 1m|22/7|-37/-21|-93/-39|-100/-100|-95/0|-95/0|-100/-100|1/7|
|DAXEUR 3m|22/9|5/-3|-86/-47|-100/-97|-56/3|-95/0|-100/-84|1/7|
|DAXEUR 5m|21/9|-7/3|-80/-35|-99/-76|-59/1|-88/40|-94/-76|1/7|
|DAXEUR 15m|20/9|8/3|-64/3|-57/-52|-42/22|-12/17|-56/-47|2/7|
|DJIUSD 1m|-10/-2|-43/-37|-89/-63|-100/-100|-95/0|-95/0|-100/-100|0/7|
|DJIUSD 3m|-12/-2|9/-10|-77/-38|-100/-99|-88/-33|-95/0|-100/-88|0/7|
|DJIUSD 5m|-12/-2|8/-18|-66/-47|-97/-96|-60/7|-61/-27|-99/-45|0/7|
|DJIUSD 15m|-9/-3|-18/-8|-39/7|-79/-43|-63/-33|23/-8|-61/-22|0/7|
|DSHUSD 1m|-96/-68|-93/-56|-100/-95|1842/-43|-95/0|-100/0|-100/-100|0/7|
|DSHUSD 3m|244/-62|-37/-20|-100/-83|-8/-10|2390/-62|-100/0|289/-100|0/7|
|DSHUSD 5m|76/-63|-56/-21|-95/-78|-18/-2|-41/-57|-100/0|240/-95|0/7|
|DSHUSD 15m|249/-59|-19/-17|-56/-44|-12/-5|-39/-2|1656/-58|-25/-41|0/7|
|ETHUSD 1m|-83/-52|-85/-48|-100/-73|-83/-45|-95/0|-95/0|-100/-100|0/7|
|ETHUSD 3m|-83/-52|-52/-18|-87/-26|-53/-23|-66/62|-96/0|-100/-99|0/7|
|ETHUSD 5m|-83/-52|-28/-22|-75/4|-36/-14|-66/-8|-96/0|-100/-94|0/7|
|ETHUSD 15m|-83/-50|-15/2|-50/33|-17/-5|-19/33|-23/44|-85/-66|0/7|
|EURUSD 1m|-57/-17|-81/-50|-100/-96|-100/-100|-95/0|-95/0|-100/-100|0/7|
|EURUSD 3m|-57/-17|-44/-7|-95/-75|-100/-100|-95/0|-95/0|-100/-100|0/7|
|EURUSD 5m|-57/-17|-43/-21|-94/-79|-100/-95|-90/-52|-95/0|-100/-99|0/7|
|EURUSD 15m|-58/-17|-19/-9|-72/-66|-86/-35|-51/-3|-34/8|-83/-59|0/7|
|LTCUSD 1m|-90/-80|-38/-25|-100/-93|-58/-5|-95/0|-95/0|-100/-100|0/7|
|LTCUSD 3m|-88/-78|-29/-4|-96/-69|-30/-2|-78/-70|30/236|-100/-94|1/7|
|LTCUSD 5m|-88/-78|-21/-4|-89/-40|-13/-3|-77/-50|380/297|-97/-70|1/7|
|LTCUSD 15m|-84/-75|-9/0|-52/-9|-1/1|-55/-26|87/14|-56/-46|1/7|
|NDXUSD 1m|24/29|-1/7|-83/-20|-100/-100|-95/0|-95/0|-100/-100|1/7|
|NDXUSD 3m|27/29|-5/-4|-70/-16|-100/-96|-90/172|-78/-4|-100/-73|1/7|
|NDXUSD 5m|27/29|-2/9|-34/-37|-100/-76|6/-37|-40/24|-97/-5|1/7|
|NDXUSD 15m|21/26|34/-11|30/5|-83/-35|2/7|1/16|-51/-1|4/7|
|SPXUSD 1m|12/29|-48/-24|-96/-60|-100/-100|-95/0|-95/0|-100/-100|1/7|
|SPXUSD 3m|12/30|-15/-13|-86/-37|-100/-99|-56/-37|-95/0|-100/-95|1/7|
|SPXUSD 5m|12/32|-9/-12|-70/-35|-100/-87|-72/-22|-72/-65|-99/-71|1/7|
|SPXUSD 15m|10/29|4/7|-35/-9|-77/-25|-37/-14|8/35|-73/-30|3/7|
|XAGUSD 1m|-91/-54|-92/-57|-100/-98|-100/-100|-95/0|-95/0|-100/-100|0/7|
|XAGUSD 3m|-91/-54|-60/-26|-100/-88|-100/-100|-95/0|-95/0|-100/-100|0/7|
|XAGUSD 5m|-91/-54|-49/-12|-100/-88|-100/-94|-95/0|-95/0|-100/-99|0/7|
|XAGUSD 15m|-90/-53|-33/-2|-97/-68|-89/-58|-30/-16|-49/-21|-97/-72|0/7|
|XAUUSD 1m|-28/-27|-56/4|-98/-66|-100/-100|-95/0|-95/0|-100/-100|0/7|
|XAUUSD 3m|-28/-27|-28/-9|-81/-39|-100/-94|-84/28|-95/0|-100/-97|0/7|
|XAUUSD 5m|-28/-27|-19/-24|-80/-23|-99/-71|-34/-4|-86/-38|-99/-80|0/7|
|XAUUSD 15m|-28/-27|-17/9|-53/-43|-77/-50|-58/36|-0/-5|-71/-46|0/7|

**Module edge count (positive both periods, out of 44 cells):** ORB 12/44, OR-mom 2/44, TrendPB 1/44, Fib 0/44, BTB 1/44, S&D 6/44, MeanRev 0/44.

## 3. Stage B — router with baseline presets (fixed desk/factor settings)

Fixed router settings: vote_min=0, factor_weight=0.30, recent_look=20, min_regime_trades=3. The routing table is fitted on IS only with baseline module presets; holdout uses the same table. Full 176-row routing table: `stage_b_routing.csv`.

|Cell|IS net/DD/Tr|OOS net/PF/DD/Tr|OOS prop|
|---|---|---|---|
|BRNUSD 1m|-3.2/14.9/134|-16.5/0.57/18.0/63|False|
|BRNUSD 3m|0.1/22.0/326|-34.4/0.59/36.2/107|False|
|BRNUSD 5m|1.0/19.7/222|-33.9/0.41/36.1/79|False|
|BRNUSD 15m|20.4/12.8/154|-9.9/0.74/14.3/45|False|
|DAXEUR 1m|15.7/11.7/317|21.5/1.44/5.7/134|True|
|DAXEUR 3m|133.2/15.8/402|-3.7/0.95/17.0/117|False|
|DAXEUR 5m|10.4/11.1/373|11.4/1.27/6.2/146|True|
|DAXEUR 15m|36.8/18.0/176|27.8/1.57/7.7/74|True|
|DJIUSD 1m|22.1/16.9/211|0.9/1.08/4.2/30|True|
|DJIUSD 3m|26.9/11.0/216|-3.4/0.93/10.6/93|False|
|DJIUSD 5m|28.3/9.6/232|-0.4/0.98/5.0/81|False|
|DJIUSD 15m|32.6/7.7/177|-12.8/0.67/15.2/59|False|
|DSHUSD 1m|13880.6/85.2/7215|-0.8/0.96/5.1/652|False|
|DSHUSD 3m|2.36e+11/100.0/2722|0.0/0.00/0.0/0|False|
|DSHUSD 5m|-100.0/108.9/1246|4.6/1.65/3.1/12|True|
|DSHUSD 15m|960.5/30.7/481|-26.7/0.64/27.9/127|False|
|ETHUSD 1m|-19.4/25.3/76|-8.7/0.71/15.1/40|False|
|ETHUSD 3m|17.1/43.6/700|44.0/1.27/14.5/166|False|
|ETHUSD 5m|43.8/31.1/297|1.7/1.14/4.6/19|True|
|ETHUSD 15m|14.6/13.2/84|-4.7/0.88/10.9/52|False|
|EURUSD 1m|-3.5/14.3/127|-2.5/0.87/8.3/34|False|
|EURUSD 3m|-0.5/14.4/157|-10.7/0.74/13.0/64|False|
|EURUSD 5m|10.8/7.4/56|1.2/1.16/4.8/10|True|
|EURUSD 15m|-0.8/13.9/87|2.5/1.10/6.1/35|True|
|LTCUSD 1m|-9.0/67.4/1534|-19.1/0.35/19.1/35|False|
|LTCUSD 3m|113.3/40.2/2790|-25.7/0.97/60.4/1470|False|
|LTCUSD 5m|349.4/48.4/1584|59.4/1.10/24.9/721|False|
|LTCUSD 15m|80.7/23.9/422|-6.1/0.92/19.2/173|False|
|NDXUSD 1m|35.0/21.7/313|-11.4/0.70/22.7/54|False|
|NDXUSD 3m|43.7/13.4/449|15.9/1.16/18.1/180|False|
|NDXUSD 5m|81.2/15.9/642|-12.9/0.90/21.6/258|False|
|NDXUSD 15m|62.8/11.8/369|4.3/1.07/10.3/118|True|
|SPXUSD 1m|12.9/16.7/387|5.7/1.11/7.7/182|True|
|SPXUSD 3m|6.6/23.5/432|17.9/1.34/4.8/165|True|
|SPXUSD 5m|34.7/21.1/425|4.3/1.08/11.8/168|True|
|SPXUSD 15m|23.1/14.0/186|10.1/1.21/8.2/77|True|
|XAGUSD 1m|-15.6/17.5/54|-18.6/0.07/19.1/20|False|
|XAGUSD 3m|-17.0/20.5/89|-18.1/0.41/18.1/50|False|
|XAGUSD 5m|-9.3/10.4/39|-3.0/0.72/4.9/18|False|
|XAGUSD 15m|7.8/10.8/73|-4.4/0.85/9.8/38|False|
|XAUUSD 1m|12.3/18.3/210|-13.8/0.77/22.4/114|False|
|XAUUSD 3m|19.1/13.2/201|-5.7/0.88/18.8/98|False|
|XAUUSD 5m|24.7/17.0/263|-11.1/0.83/22.3/125|False|
|XAUUSD 15m|28.9/17.3/206|1.8/1.03/9.6/92|True|

## 4. Stage C — IS optimization (router HP + module presets)

Search method: grid over 24 router hyper-parameter combinations (vote_min in {-0.2,0,0.2} x factor_weight {0,0.3} x recent_look {20,40} x min_regime_trades {3,5}); each config re-fits the four-regime routing table over 19 module/preset streams on IS only (19 module/preset streams, 4 regimes, 1,824 regime-module evaluations per cell). IS gate: >=30 trades, DD<12%, daily<5%, zero 5%-breach days, positive equity; score = IS net% - 3 x max(0, DD-8) - 3 x max(0, daily-4). Valid configs per cell are in `stage_c_router.csv`.

|Cell|IS net/DD/Tr|OOS net/PF/DD/Tr|WF /4|MC P12/8/10|Stab%|Verdict|
|---|---|---|---|---|---:|---|
|BRNUSD 1m|14.1/6.3/40|-1.0/0.00/1.0/1|1/4|0.00/0.00/0.00|0|FAIL_PROP_OOS|
|BRNUSD 3m|62.6/16.4/462|-30.5/0.70/32.4/142|0/4|1.00/0.01/0.01|0|NO_VALID_CONFIG|
|BRNUSD 5m|54.5/8.0/225|-19.7/0.53/20.3/56|1/4|0.95/0.00/0.00|0|FAIL_PROP_OOS|
|BRNUSD 15m|41.8/7.8/125|2.0/1.07/7.5/40|1/4|0.29/0.29/0.24|60|PROMISING|
|DAXEUR 1m|80.1/12.5/335|-0.2/1.00/22.7/155|2/4|0.83/0.33/0.30|60|NO_VALID_CONFIG|
|DAXEUR 3m|192.3/12.4/485|-5.9/0.95/29.8/168|1/4|0.95/0.26/0.24|40|NO_VALID_CONFIG|
|DAXEUR 5m|86.5/8.1/183|15.3/1.31/7.4/77|0/4|0.30/0.64/0.59|60|PROMISING|
|DAXEUR 15m|60.2/4.0/256|14.9/1.38/7.4/116|3/4|0.10/0.70/0.63|60|ROBUST|
|DJIUSD 1m|89.6/8.2/162|2.8/1.16/4.0/40|2/4|0.03/0.23/0.16|40|PROMISING|
|DJIUSD 3m|76.1/9.9/335|23.7/1.52/6.9/137|1/4|0.03/0.88/0.84|60|PROMISING|
|DJIUSD 5m|76.1/5.7/155|3.3/1.17/5.4/50|1/4|0.03/0.26/0.17|40|WEAK|
|DJIUSD 15m|91.5/11.7/192|-0.2/0.99/6.4/53|3/4|0.26/0.18/0.14|0|FAIL_PROP_OOS|
|DSHUSD 1m|9.03e+11/59.6/5625|-49.6/0.66/55.0/325|1/4|1.00/0.00/0.00|0|NO_VALID_CONFIG|
|DSHUSD 3m|1.26e+13/100.0/3227|0.0/0.00/0.0/0|2/4|//|0|NO_VALID_CONFIG|
|DSHUSD 5m|-100.0/108.9/1499|1.8/1.07/12.8/53|3/4|0.13/0.25/0.20|100|NO_VALID_CONFIG|
|DSHUSD 15m|1334.2/16.9/607|-8.4/0.88/20.0/143|4/4|0.79/0.11/0.09|0|NO_VALID_CONFIG|
|ETHUSD 1m|76.9/24.9/276|16.2/1.36/7.2/59|1/4|0.30/0.66/0.64|60|NO_VALID_CONFIG|
|ETHUSD 3m|82.8/15.3/309|0.4/1.01/13.5/52|1/4|0.49/0.27/0.24|60|NO_VALID_CONFIG|
|ETHUSD 5m|153.1/11.2/366|1.1/1.02/22.0/88|1/4|0.67/0.33/0.29|40|FAIL_PROP_OOS|
|ETHUSD 15m|86.3/11.3/188|10.3/1.23/14.5/78|2/4|0.26/0.58/0.53|80|FAIL_PROP_OOS|
|EURUSD 1m|12.1/8.4/109|-2.5/0.89/5.7/34|1/4|0.28/0.12/0.08|60|FAIL_PROP_OOS|
|EURUSD 3m|35.3/9.4/106|-11.5/0.33/11.5/15|0/4|0.61/0.00/0.00|0|FAIL_PROP_OOS|
|EURUSD 5m|32.5/9.7/112|-1.4/0.90/5.6/28|1/4|0.06/0.10/0.06|40|FAIL_PROP_OOS|
|EURUSD 15m|37.2/11.7/167|-23.4/0.52/23.4/79|0/4|0.98/0.00/0.00|0|FAIL_PROP_OOS|
|LTCUSD 1m|301.4/48.4/1380|-16.0/0.69/16.0/53|1/4|0.97/0.09/0.08|0|NO_VALID_CONFIG|
|LTCUSD 3m|138.6/40.0/1700|-30.5/0.97/61.3/1034|2/4|1.00/0.24/0.24|20|NO_VALID_CONFIG|
|LTCUSD 5m|491.7/49.3/1129|111.9/1.14/20.8/584|2/4|1.00/0.91/0.91|100|NO_VALID_CONFIG|
|LTCUSD 15m|107.9/10.7/201|-20.4/0.66/21.5/81|2/4|0.96/0.02/0.01|20|FAIL_PROP_OOS|
|NDXUSD 1m|68.3/8.7/209|2.7/1.07/8.0/73|3/4|0.33/0.33/0.27|60|ROBUST|
|NDXUSD 3m|108.2/12.0/430|2.3/1.02/15.0/156|2/4|0.81/0.37/0.33|60|FAIL_PROP_OOS|
|NDXUSD 5m|274.5/19.7/785|-22.4/0.89/35.4/348|3/4|1.00/0.08/0.07|0|NO_VALID_CONFIG|
|NDXUSD 15m|136.1/9.2/303|-12.8/0.77/14.9/90|3/4|0.86/0.05/0.04|60|FAIL_PROP_OOS|
|SPXUSD 1m|72.6/6.8/428|9.2/1.15/6.9/196|2/4|0.25/0.53/0.48|80|PROMISING|
|SPXUSD 3m|91.7/7.5/291|17.8/1.37/5.1/136|1/4|0.08/0.79/0.74|80|PROMISING|
|SPXUSD 5m|92.2/8.9/509|20.1/1.24/8.0/225|2/4|0.30/0.74/0.70|60|PROMISING|
|SPXUSD 15m|63.0/10.6/334|24.4/1.34/6.2/134|1/4|0.18/0.81/0.78|100|PROMISING|
|XAGUSD 1m|4.7/3.1/34|-1.7/0.67/3.7/15|1/4|0.00/0.00/0.00|0|FAIL_PROP_OOS|
|XAGUSD 3m|11.3/6.5/51|-19.6/0.25/19.6/35|0/4|0.95/0.00/0.00|0|FAIL_PROP_OOS|
|XAGUSD 5m|7.1/4.8/49|-9.9/0.44/9.9/34|0/4|0.42/0.00/0.00|0|FAIL_PROP_OOS|
|XAGUSD 15m|28.2/8.6/86|-15.6/0.61/20.3/52|1/4|0.89/0.02/0.02|20|FAIL_PROP_OOS|
|XAUUSD 1m|18.3/8.5/40|-5.7/0.23/6.5/8|0/4|0.00/0.00/0.00|0|FAIL_PROP_OOS|
|XAUUSD 3m|36.0/10.9/236|14.9/1.13/10.5/175|1/4|0.74/0.60/0.57|100|PROMISING|
|XAUUSD 5m|53.3/8.1/217|32.6/1.33/10.0/145|0/4|0.47/0.85/0.83|80|PROMISING|
|XAUUSD 15m|95.1/7.6/217|18.3/1.25/7.2/141|3/4|0.34/0.72/0.69|100|ROBUST|

**Fixed-contract sizing (what it would do).** All Stage A/B/C numbers use 1% risk in fractional base units. No separate fixed-contract simulation was added here. With fixed contracts (1 lot per signal, repo lot_size: 1 for indices/oil/crypto, 100 for XAUUSD, 5000 for XAGUSD, 100000 for EURUSD), risk per trade varies with stop distance: one XAU/XAG/EURUSD lot usually risks more than the $100 (1%) budget, so fixed-contract must either skip those trades or run several times the intended risk, while one fixed unit in indices and crypto is much smaller than the 1% size. The verdicts above therefore describe the 1% fractional sizing only; this is the same convention as the trend-pullback study.

**Validity and verdicts:** valid IS configs exist in 31/44 cells; no valid config in 13 cells (BRNUSD 3m, DAXEUR 1m, DAXEUR 3m, DSHUSD 15m, DSHUSD 1m, DSHUSD 3m, DSHUSD 5m, ETHUSD 1m, ETHUSD 3m, LTCUSD 1m, LTCUSD 3m, LTCUSD 5m, NDXUSD 5m). Verdicts: ROBUST 3, PROMISING 10, WEAK 1, FAIL_PROP_OOS 17, other/no-valid 13. For context, 45 of the 76 trend-pullback cells failed the prop gate in the previous study; these 44 multi-agent cells use the same verdict rules.

Verdict codes and flags are in `overfitting_assessment.csv`. ROBUST: valid IS, positive IS and OOS, >=30 OOS trades, OOS prop pass, >=3/4 walk-forward positive, stable neighbours, MC P12<=0.50. PROMISING: OOS prop pass, >=30 OOS trades, (>=2/4 WF or stable). FAIL_PROP_OOS: OOS prop fail. WEAK/FAIL_OOS otherwise.

## 5. Best cells and best config parameters

Ranked by OOS net% among ROBUST/PROMISING/WEAK cells with a valid IS config. Net/PF/WR/DD/trades/avg daily are IS then holdout.

|Cell|Verdict|IS net/PF/WR/DD/Tr/AvgD|Holdout net/PF/WR/DD/Tr/AvgD|WF|MC P12|
|---|---|---|---|---|---:|
|XAUUSD 5m|PROMISING|53.3/1.33/45.6/8.1/217/4.17|32.6/1.33/42.8/10.0/145/5.95|0/4|0.47|
|SPXUSD 15m|PROMISING|63.0/1.32/47.6/10.6/334/4.93|24.4/1.34/48.5/6.2/134/4.46|1/4|0.18|
|DJIUSD 3m|PROMISING|76.1/1.43/50.1/9.9/335/5.96|23.7/1.52/55.5/6.9/137/4.32|1/4|0.03|
|SPXUSD 5m|PROMISING|92.2/1.40/50.3/8.9/509/7.22|20.1/1.24/52.0/8.0/225/3.67|2/4|0.30|
|XAUUSD 15m|ROBUST|95.1/1.56/49.8/7.6/217/7.45|18.3/1.25/48.2/7.2/141/3.33|3/4|0.34|

- **XAUUSD 5m — PROMISING.** Config: `vote_min=-0.2;factor_weight=0.0;recent_look=40;min_regime_trades=3;route=trend_up:btb_sp2l|btb_adx|trend_down:snd|snd_momentum|ranging:btb_sp2l|btb_3R|high_vol:orb|orb_wide`.
- **SPXUSD 15m — PROMISING.** Config: `vote_min=0.2;factor_weight=0.3;recent_look=20;min_regime_trades=3;route=trend_up:trend_pullback|tp_wide|trend_down:orb|orb_tight|ranging:orb|orb_tight|high_vol:or_momentum|orm_base`.
- **DJIUSD 3m — PROMISING.** Config: `vote_min=-0.2;factor_weight=0.3;recent_look=40;min_regime_trades=3;route=trend_up:orb|orb_tight|trend_down:orb|orb_tight|ranging:snd|snd_engulf|high_vol:or_momentum|orm_fast`.
- **SPXUSD 5m — PROMISING.** Config: `vote_min=-0.2;factor_weight=0.3;recent_look=20;min_regime_trades=3;route=trend_up:orb|orb_base|trend_down:trend_pullback|tp_wide|ranging:orb|orb_tight|high_vol:orb|orb_wide`.
- **XAUUSD 15m — ROBUST.** Config: `vote_min=0.0;factor_weight=0.0;recent_look=40;min_regime_trades=3;route=trend_up:trend_pullback|tp_wide|trend_down:btb_sp2l|btb_3R|ranging:snd|snd_setforget|high_vol:trend_pullback|tp_wide`.

![XAUUSD 5m equity](multiagent/charts/XAUUSD_5m_equity.png)
![XAUUSD 5m drawdown](multiagent/charts/XAUUSD_5m_drawdown.png)
![SPXUSD 15m equity](multiagent/charts/SPXUSD_15m_equity.png)
![SPXUSD 15m drawdown](multiagent/charts/SPXUSD_15m_drawdown.png)
![DJIUSD 3m equity](multiagent/charts/DJIUSD_3m_equity.png)
![DJIUSD 3m drawdown](multiagent/charts/DJIUSD_3m_drawdown.png)

Other high-OOS cells that fail the prop gate (for example DD >12%) are listed as FAIL_PROP_OOS in the Stage C table and overfitting CSV; they are not hidden.

## 6. Routing table — Stage C best config (all 44 cells)

Format: regime -> short module/preset (ORB=ORB, ORM=opening-range momentum, TP=trend pullback, Fib=fib pullback, BTB=BTB/SP2L, SD=supply/demand, MR=mean reversion; preset names abbreviated as in Stage C CSV); `none` means no module passed the min-regime-trade gate. Full Stage B and Stage C routing tables with IS regime trade counts and sum R: `stage_b_routing.csv`, `stage_c_routing.csv`.

|Cell|Trend up|Trend down|Ranging|High vol|
|---|---|---|---|---|
|BRNUSD 1m|TP/filt|SD/eng|ORM/fast|SD/set|
|BRNUSD 3m|TP/filt|BTB/3R|BTB/3R|BTB/adx|
|BRNUSD 5m|SD/eng|TP/wide|BTB/3R|BTB/1R|
|BRNUSD 15m|SD/set|SD/set|ORB/base|BTB/adx|
|DAXEUR 1m|ORB/base|SD/eng|ORB/base|ORB/tight|
|DAXEUR 3m|BTB/3R|BTB/3R|TP/wide|ORB/tight|
|DAXEUR 5m|BTB/3R|TP/wide|SD/eng|ORB/tight|
|DAXEUR 15m|ORB/base|ORM/base|Fib/V1|SD/set|
|DJIUSD 1m|ORM/slow|ORB/tight|SD/eng|ORM/fast|
|DJIUSD 3m|ORB/tight|ORB/tight|SD/eng|ORM/fast|
|DJIUSD 5m|ORM/base|ORB/tight|ORM/slow|SD/eng|
|DJIUSD 15m|TP/wide|ORB/tight|SD/set|SD/set|
|DSHUSD 1m|MR/2.5|ORB/tight|MR/2.5|SD/set|
|DSHUSD 3m|SD/set|SD/set|SD/set|SD/set|
|DSHUSD 5m|SD/set|SD/set|SD/set|MR/2.5|
|DSHUSD 15m|MR/2.5|SD/set|MR/2.5|MR/1.5|
|ETHUSD 1m|ORM/slow|TP/wide|BTB/adx|SD/eng|
|ETHUSD 3m|SD/mom|SD/set|TP/wide|SD/set|
|ETHUSD 5m|SD/set|TP/wide|SD/mom|TP/wide|
|ETHUSD 15m|BTB/adx|TP/wide|ORM/base|TP/wide|
|EURUSD 1m|BTB/adx|ORB/base|TP/wide|TP/base|
|EURUSD 3m|TP/base|BTB/1R|TP/wide|BTB/adx|
|EURUSD 5m|ORB/wide|ORM/base|TP/wide|SD/set|
|EURUSD 15m|TP/wide|SD/eng|SD/set|TP/filt|
|LTCUSD 1m|SD/set|SD/mom|SD/eng|SD/eng|
|LTCUSD 3m|SD/set|SD/set|SD/mom|SD/set|
|LTCUSD 5m|SD/set|SD/set|SD/eng|MR/1.5|
|LTCUSD 15m|SD/eng|SD/set|TP/filt|ORB/base|
|NDXUSD 1m|ORM/base|TP/wide|ORB/tight|ORB/wide|
|NDXUSD 3m|TP/wide|TP/wide|ORB/tight|ORM/fast|
|NDXUSD 5m|BTB/adx|TP/wide|TP/wide|MR/1.5|
|NDXUSD 15m|BTB/3R|TP/base|ORB/tight|BTB/adx|
|SPXUSD 1m|ORB/base|SD/eng|ORB/tight|ORB/wide|
|SPXUSD 3m|ORB/base|TP/wide|ORB/tight|SD/eng|
|SPXUSD 5m|ORB/base|TP/wide|ORB/tight|ORB/wide|
|SPXUSD 15m|TP/wide|ORB/tight|ORB/tight|ORM/base|
|XAGUSD 1m|ORB/wide|MR/2.5|ORB/wide|BTB/3R|
|XAGUSD 3m|SD/eng|ORB/base|Fib/V4|ORB/base|
|XAGUSD 5m|BTB/3R|ORB/base|Fib/V4|ORB/base|
|XAGUSD 15m|BTB/3R|BTB/adx|BTB/3R|ORM/base|
|XAUUSD 1m|SD/eng|TP/filt|TP/base|ORM/fast|
|XAUUSD 3m|BTB/adx|TP/filt|SD/mom|ORM/base|
|XAUUSD 5m|BTB/adx|SD/mom|BTB/3R|ORB/wide|
|XAUUSD 15m|TP/wide|BTB/3R|SD/set|TP/wide|

**Regime-module wins across the 176 routing slots:** snd 51, orb 37, trend_pullback 34, btb_sp2l 26, or_momentum 16, mean_reversion 9, fib_pullback 3.

## 7. Limitations, overfitting and files

The router sees only four daily regimes and a small deterministic vote; the factor is a linear daily score. IS search over 24 router configurations and 19 module presets carries selection risk; fail rows are explicit. Module engines differ in convention: ORB/OR-mom/TrendPB apply lot-step floors, while BTB/S&D/Fib use fractional units and leverage caps; the portfolio applies 1% equity risk sequentially from each module's R. Fib is a Python port of the repo's JS engine on 24h resampled bars. BTB/S&D trade buffers do not store direction, so direction-based vote legs are zero for those two modules. MeanRev is a simple inventory-limited z-score module, not a market maker. No third-party framework package was installed or run; no live or paper orders were sent. Charts were generated and not visually inspected.

Files: `results/multiagent/` CSV tables and manifest; `results/multiagent/charts/` 88 PNG files; `results/multiagent/trades/` full and OOS trade logs; code in `python/multiagent/` (`modules.py`, `fib_module.py`, `meanrev.py`, `router.py`, `run_multiagent.py`, `make_report_multiagent.py`).

## 8. خلاصه فارسی

- **روش:** هفت نقش پروژه‌ها به صورت ماژول قطعی پایتون پیاده شد؛ بدون LLM و بدون نصب فریم‌ورک. داده و هزینه مثل مطالعات قبلی، ۴۴ سلول (۱۱ نماد × ۱/۳/۵/۱۵ دقیقه)، ریسک ۱٪ کسری، گیت ۵٪ روزانه و ۱۲٪ کل.

- **مرحله A:** هر ماژول تنها. برآیند مثبت در هر دو دوره: ORB 12 از ۴۴، OR-mom 2 از ۴۴، TrendPB 1 از ۴۴، Fib 0 از ۴۴، BTB 1 از ۴۴، S&D 6 از ۴۴، MeanRev 0 از ۴۴.

- **مرحله B:** روتر پایه با رأی میز تحقیق و امتیاز فاکتور، جدول مسیریابی فقط روی IS. جزئیات در `stage_b_router.csv`.

- **مرحله C:** جست‌وجوی ۲۴ ترکیب پارامتر روتر و ۱۹ جریان ماژول/پریست در هر سلول روی IS. پیکربندی معتبر در 31 سلول وجود دارد؛ بدون پیکربندی معتبر: BRNUSD 3m، DAXEUR 1m، DAXEUR 3m، DSHUSD 15m، DSHUSD 1m، DSHUSD 3m، DSHUSD 5m، ETHUSD 1m، ETHUSD 3m، LTCUSD 1m، LTCUSD 3m، LTCUSD 5m، NDXUSD 5m. نتیجه: ROBUST 3، PROMISING 10، WEAK 1، FAIL_PROP_OOS 17.

- **بهترین سلول:** XAUUSD 5m (PROMISING): IS 53.3٪، هولداوت 32.6٪، PF هولداوت 1.33، افت هولداوت 10.0٪، 145 معامله. پنج سلول برتر و پارامترها در بخش ۵ گزارش آمده است.

- **محدودیت:** فریم‌ورک‌ها واقعاً اجرا نشدند؛ داده bid و بدون حجم است؛ جدول مسیریابی و رأی قواعد ساده دارند؛ ریسک بیش‌برازش جدی است و سلول‌های ناموفق پنهان نشده‌اند.

- **اندازه پوزیشن:** همه نتایج با ریسک ۱٪ و واحد کسری است؛ تست جداگانه fixed-contract انجام نشد. با یک قرارداد ثابت، ریسک هر معامله با فاصله استاپ عوض می‌شود و یک لات XAU/XAG/EURUSD معمولاً بیش از ۱۰۰ دلار ریسک دارد، بنابراین باید آن معاملات حذف شوند یا ریسک چند برابر شود؛ اعداد این گزارش فقط اندازه‌گیری ۱٪ کسری است.
