# NVIDIA-methods follow-up on 11 symbols: 2026 forward test, code push, three-classic rows

Date: 2026-12-29  
Repo: `arian-niaki/gold-sp2l-backtest` (branch `main`)  
Follow-up to `results/REPORT_NVIDIA_METHODS_ROBUST_PROMISING.md`. Method adapted from the NVIDIA repo ideas (IC feature screen, Mean-CVaR / Mean-Variance); not the NVIDIA code, no GPU, no NVIDIA key. All numbers come from the repo engines, same data, same costs, same splits.

CSVs: `results/nvidia_methods_followup/forward_2026_results.csv`, `forward_2026_cells.csv`, `tc_new_cells.csv`, `tc_filter_results_oos.csv`, `portfolio_ew_followup.csv`. Code: `python/nvidia_methods/` and `python/nvidia_methods_followup/`. Resumable state: `results/nvidia_methods_followup/_state/`.

## Summary

1. **2026 data extension.** The Dukascopy 1m bid download pipeline (`scripts/download_1m.sh` / `dukascopy-node`) returned new data for 2026-01-01..2026-12-29 11:52 UTC for the three symbols involved (NDXUSD, DAXEUR, LTCUSD). It was appended to the 2021-2025 files and the engines were extended to 2026-12-31 (day calendar only; no rule, cost or sizing change). For all 4 cells the rebuilt historical trade list matches the stored Phase-2 list trade by trade (entry, exit, r).
2. **2026 filter test.** Of the 8 filter rows that passed the Phase-2 bar, **4 of 8 are confirmed** on 2026: the four `AT-BREAKOUT_NDXUSD_1m` rows (`mom_30`, `mom_15`, `mom_5`, `rsi14`). The other 4 are **not confirmed**: `MAref_NDXUSD_1m` (`dist_pdh`), `CLM_DAXEUR_15m` (`ema_slope`), `TP_LTCUSD_15m_et` (`mom_1`, `body_frac`).
3. **Code push.** `python/nvidia_methods/` (8 files) and `python/nvidia_methods_followup/` (this follow-up) are on `main`; every pushed file was fetched back and compared byte-for-byte with the local copy.
4. **Three-classic rows.** All 26 gate rows without a cached trade list were rebuilt; 26/26 match the published `filter_matrix.csv` rows (trades and net). 471 filter tests on them give 3 passing row(s) in 3 cell(s).
5. **Equal weight portfolio.** Adding the 26 new cells (EW 102 -> 128) cuts OOS return and cuts drawdown a little; the 26 cells alone are much weaker than the 102.

## 1. Data extension and historical reproduction

New files (per symbol): `{file}-m1-bid-2026-01-01-2026-12-29T*.csv` under `data/raw1m_2026/`, same feed and download script as the 2021-2025 files, 2026-01-01 00:00 UTC .. 2026-12-29 11:52 UTC. The combined file under `data/ext1m/` is the old file plus the new rows; `build_days`, `build_clock_days` and `make_cell` in the engines get only a later end date (2026-12-31).

| Cell | Stored full trades | Historical match | 2026 trades | Window | Unfiltered net, holdout | Unfiltered net, 2026 |
|---|---|---|---|---|---|---|
| AT-BREAKOUT_NDXUSD_1m | 417 | yes | 107 | holdout 2024-07..2025-12 | 3.68% | -1.53% |
| MAref_NDXUSD_1m | 282 | yes | 44 | holdout 2024-07..2025-12 | 2.75% | 7.41% |
| CLM_DAXEUR_15m | 242 | yes | 44 | holdout 2024-07..2025-12 | 17.84% | -0.40% |
| TP_LTCUSD_15m_et | 1084 | yes | 216 | holdout 2024-07..2025-12 | 2.36% | -6.93% |

Table 1.1: historical trade list rebuilt on the extended data vs the stored list (417 / 282 / 242 / 1084 trades). "Historical match" compares entry time, exit time and r for every trade with entry before 2026-01-01.

### 1.1 Unfiltered cells in 2026 (same costs and rules)

| Cell | Trades | Net 1% | PF | WR | Max DD | Worst day | MC P12 | Prop 1% | Prop 0.05% |
|---|---|---|---|---|---|---|---|---|---|
| AT-BREAKOUT_NDXUSD_1m | 107 | -1.53% | 0.94 | 53.27% | 5.14% | -1.00% | 0.0505 | yes | yes |
| MAref_NDXUSD_1m | 44 | 7.41% | 1.55 | 59.09% | 3.65% | -1.02% | 0.0050 | yes | yes |
| CLM_DAXEUR_15m | 44 | -0.40% | 1.01 | 36.36% | 17.50% | -2.48% | 0.4305 | no | yes |
| TP_LTCUSD_15m_et | 216 | -6.93% | 0.63 | 41.67% | 7.00% | -0.44% | 0.0215 | yes | yes |

| Cell | Net 0.05% | Max DD 0.05% | Worst day 0.05% | PF | Holdout net 0.05% |
|---|---|---|---|---|---|
| AT-BREAKOUT_NDXUSD_1m | -0.07% | 0.26% | -0.05% | 0.94 | 0.20% |
| MAref_NDXUSD_1m | 0.37% | 0.18% | -0.05% | 1.55 | 0.17% |
| CLM_DAXEUR_15m | 0.01% | 0.94% | -0.12% | 1.01 | 0.88% |
| TP_LTCUSD_15m_et | -0.36% | 0.36% | -0.02% | 0.63 | 0.13% |

Table 1.2/1.3: unfiltered cell in 2026-01-01..2026-12-29 at 1% risk (first table) and 0.05% risk (second table); 2026 trades: 107 / 44 / 44 / 216 for the four cells. MC P12 is the bootstrap probability (2000 resamples) of a 12% drawdown; prop check = worst day > -5% and max DD < 12%.

## 2. The 8 Phase-2 filter rows on 2026 data

Rule unchanged: direction = sign of the IS mean Rank IC, threshold = IS median of the feature at the cell entry bars (values equal to the Phase-2 thresholds: all 8 match). Feature read on the last closed 1m bar at or before entry. Historical holdout numbers recomputed from the rebuilt lists match the Phase-2 table exactly (all 8).

### 2.1 2026 at 1% risk

| Cell | Feature | Dir | Horizon | Trades | Net | PF | WR | Max DD | Worst day | MC P12 | Prop 1% | Prop 0.05% | Confirmed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AT-BREAKOUT_NDXUSD_1m | `mom_30` | low | 30m | 53 | 1.27% | 1.12 | 52.83% | 2.42% | -1.00% | 0.0015 | yes | yes | yes |
| AT-BREAKOUT_NDXUSD_1m | `mom_15` | low | 30m | 51 | 2.06% | 1.20 | 54.90% | 2.40% | -1.00% | 0.0000 | yes | yes | yes |
| AT-BREAKOUT_NDXUSD_1m | `mom_5` | low | 5m | 57 | 0.94% | 1.08 | 52.63% | 2.60% | -1.00% | 0.0030 | yes | yes | yes |
| AT-BREAKOUT_NDXUSD_1m | `rsi14` | low | 30m | 50 | 3.39% | 1.36 | 58.00% | 1.86% | -1.00% | 0.0000 | yes | yes | yes |
| MAref_NDXUSD_1m | `dist_pdh` | low | 30m | 21 | 7.01% | 2.23 | 57.14% | 2.21% | -1.02% | 0.0000 | yes | yes | no |
| CLM_DAXEUR_15m | `ema_slope` | low | 30m | 21 | -0.24% | 1.00 | 38.10% | 12.26% | -2.20% | 0.1250 | no | yes | no |
| TP_LTCUSD_15m_et | `mom_1` | low | 1m | 174 | -4.32% | 0.71 | 41.38% | 5.16% | -0.44% | 0.0000 | yes | yes | no |
| TP_LTCUSD_15m_et | `body_frac` | low | 1m | 192 | -6.14% | 0.64 | 41.15% | 6.22% | -0.44% | 0.0045 | yes | yes | no |

### 2.2 Filtered vs unfiltered in 2026 (filtered minus unfiltered)

| Cell | Feature | Unf trades | Filt trades | Kept | Unf net | Filt net | Unf PF | Filt PF | Unf DD | Filt DD | Unf WD | Filt WD | Unf MC | Filt MC | Not confirmed because |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AT-BREAKOUT_NDXUSD_1m | `mom_30` | 107 | 53 | 49.5% | -1.53% | 1.27% | 0.94 | 1.12 | 5.14% | 2.42% | -1.00% | -1.00% | 0.0505 | 0.0015 | none |
| AT-BREAKOUT_NDXUSD_1m | `mom_15` | 107 | 51 | 47.7% | -1.53% | 2.06% | 0.94 | 1.20 | 5.14% | 2.40% | -1.00% | -1.00% | 0.0505 | 0.0000 | none |
| AT-BREAKOUT_NDXUSD_1m | `mom_5` | 107 | 57 | 53.3% | -1.53% | 0.94% | 0.94 | 1.08 | 5.14% | 2.60% | -1.00% | -1.00% | 0.0505 | 0.0030 | none |
| AT-BREAKOUT_NDXUSD_1m | `rsi14` | 107 | 50 | 46.7% | -1.53% | 3.39% | 0.94 | 1.36 | 5.14% | 1.86% | -1.00% | -1.00% | 0.0505 | 0.0000 | none |
| MAref_NDXUSD_1m | `dist_pdh` | 44 | 21 | 47.7% | 7.41% | 7.01% | 1.55 | 2.23 | 3.65% | 2.21% | -1.02% | -1.02% | 0.0050 | 0.0000 | Y2026_TRADES_LT_30;Y2026_NET_NOT_UP |
| CLM_DAXEUR_15m | `ema_slope` | 44 | 21 | 47.7% | -0.40% | -0.24% | 1.01 | 1.00 | 17.50% | 12.26% | -2.48% | -2.20% | 0.4305 | 0.1250 | Y2026_TRADES_LT_30;Y2026_PF_NOT_UP;Y2026_PROP_FAIL;Y2026_NET_NOT_POSITIVE |
| TP_LTCUSD_15m_et | `mom_1` | 216 | 174 | 80.6% | -6.93% | -4.32% | 0.63 | 0.71 | 7.00% | 5.16% | -0.44% | -0.44% | 0.0215 | 0.0000 | Y2026_NET_NOT_POSITIVE |
| TP_LTCUSD_15m_et | `body_frac` | 216 | 192 | 88.9% | -6.93% | -6.14% | 0.63 | 0.64 | 7.00% | 6.22% | -0.44% | -0.44% | 0.0215 | 0.0045 | Y2026_NET_NOT_POSITIVE |

### 2.3 2026 at 0.05% risk

| Cell | Feature | Unf net | Filt net | Unf DD | Filt DD | Unf WD | Filt WD | Unf PF | Filt PF | Prop |
|---|---|---|---|---|---|---|---|---|---|---|
| AT-BREAKOUT_NDXUSD_1m | `mom_30` | -0.07% | 0.07% | 0.26% | 0.12% | -0.05% | -0.05% | 0.94 | 1.12 | yes |
| AT-BREAKOUT_NDXUSD_1m | `mom_15` | -0.07% | 0.11% | 0.26% | 0.12% | -0.05% | -0.05% | 0.94 | 1.20 | yes |
| AT-BREAKOUT_NDXUSD_1m | `mom_5` | -0.07% | 0.05% | 0.26% | 0.13% | -0.05% | -0.05% | 0.94 | 1.08 | yes |
| AT-BREAKOUT_NDXUSD_1m | `rsi14` | -0.07% | 0.17% | 0.26% | 0.09% | -0.05% | -0.05% | 0.94 | 1.36 | yes |
| MAref_NDXUSD_1m | `dist_pdh` | 0.37% | 0.35% | 0.18% | 0.11% | -0.05% | -0.05% | 1.55 | 2.23 | yes |
| CLM_DAXEUR_15m | `ema_slope` | 0.01% | 0.00% | 0.94% | 0.65% | -0.12% | -0.11% | 1.01 | 1.00 | yes |
| TP_LTCUSD_15m_et | `mom_1` | -0.36% | -0.22% | 0.36% | 0.26% | -0.02% | -0.02% | 0.63 | 0.71 | yes |
| TP_LTCUSD_15m_et | `body_frac` | -0.36% | -0.31% | 0.36% | 0.32% | -0.02% | -0.02% | 0.63 | 0.64 | yes |

### 2.4 Holdout vs 2026 vs extended OOS (2024-07-01..2026-12-29), 1% risk

| Cell | Feature | Filtered holdout | Unfiltered holdout | Filtered 2026 | Unfiltered 2026 | Filtered ext OOS | Unfiltered ext OOS | Phase-2 filtered |
|---|---|---|---|---|---|---|---|---|
| AT-BREAKOUT_NDXUSD_1m | `mom_30` | 12.86% (59) | 3.68% | 1.27% (53) | -1.53% | 14.29% (112) | 2.10% | 12.86% |
| AT-BREAKOUT_NDXUSD_1m | `mom_15` | 11.69% (58) | 3.68% | 2.06% (51) | -1.53% | 13.99% (109) | 2.10% | 11.69% |
| AT-BREAKOUT_NDXUSD_1m | `mom_5` | 9.46% (59) | 3.68% | 0.94% (57) | -1.53% | 10.48% (116) | 2.10% | 9.46% |
| AT-BREAKOUT_NDXUSD_1m | `rsi14` | 12.60% (64) | 3.68% | 3.39% (50) | -1.53% | 16.41% (114) | 2.10% | 12.60% |
| MAref_NDXUSD_1m | `dist_pdh` | 14.77% (30) | 2.75% | 7.01% (21) | 7.41% | 22.82% (51) | 10.36% | 14.77% |
| CLM_DAXEUR_15m | `ema_slope` | 31.28% (38) | 17.84% | -0.24% (21) | -0.40% | 30.97% (59) | 17.36% | 31.28% |
| TP_LTCUSD_15m_et | `mom_1` | 8.16% (244) | 2.36% | -4.32% (174) | -6.93% | 3.49% (418) | -4.74% | 8.16% |
| TP_LTCUSD_15m_et | `body_frac` | 6.10% (285) | 2.36% | -6.14% (192) | -6.93% | -0.42% (477) | -4.74% | 6.10% |

Reading of section 2:
- **AT-BREAKOUT_NDXUSD_1m (4 rows) confirmed.** In 2026 the unfiltered cell lost -1.53% (PF 0.94, DD 5.14%); the four filters turned it positive (+0.94% to +3.39%), cut max DD to 1.86-2.60%, kept 50-57 of 107 trades, kept PF 1.08-1.36, and the MC P12 probability fell from 5.05% to 0.00-0.30%. `rsi14` is the best of the four.
- **MAref_NDXUSD_1m `dist_pdh` not confirmed.** 2026 filtered: 21 trades (< 30), +7.01% vs +7.41% unfiltered. PF rose (1.55 -> 2.23) and DD fell (3.65% -> 2.21%), and over the extended OOS it beats unfiltered (+22.82% vs +10.36%, 51 trades), but the 2026 slice alone does not meet the trade count or the net-up check.
- **CLM_DAXEUR_15m `ema_slope` not confirmed.** 2026 unfiltered -0.40% with a 17.50% drawdown and prop fail at 1% risk; filtered -0.24% (21 trades), DD 12.26%, still negative and still prop fail at 1% risk (both pass at 0.05%).
- **TP_LTCUSD_15m_et `mom_1`, `body_frac` not confirmed.** 2026 is a losing year for the cell (-6.93%, 216 trades, PF 0.63, DD 7.00%). `mom_1` softens the loss (-4.32%, PF 0.71, DD 5.16%, MC P12 0%) and `body_frac` is almost flat vs unfiltered (-6.14%); the filtered row is still negative in 2026, so the row is not validated.

## 3. Code pushed to `main`

Repo convention: other study code directories (`python/three_classic_strategies`, `python/six_indicator_strategies`, ...) are present locally but not committed on `main`. As agreed, the NVIDIA-methods code is pushed anyway, together with this follow-up code, so the report links work.
- Files: `python/nvidia_methods/__init__.py`, `common.py`, `data_io.py`, `features.py`, `filters_stage.py`, `make_report.py`, `portfolio_stage.py`, `run_study.py`; `python/nvidia_methods_followup/__init__.py`, `ext.py`, `forward_trades.py`, `forward_feat.py`, `forward_eval.py`, `tc_stage.py`, `tc_filters.py`, `portfolio_ext.py`, `make_report.py`; the report and the 5 CSVs of this follow-up.
- Verification: each pushed file was fetched from `github/main` (`git fetch` + `git show github/main:<path>`) and compared with `cmp` against the local file; all byte-identical (SHA-256 recorded in `_state/push_result.json`).
- Reproduce:
```
export PYTHONPATH=python
python3 -m nvidia_methods.run_study inventory   # Phase-2 stages (unchanged)
python3 -m nvidia_methods_followup.forward_trades    # 2026 trades for the 4 cells
python3 -m nvidia_methods_followup.forward_feat      # feature values at entries
python3 -m nvidia_methods_followup.forward_eval      # 2026 filter test
python3 -m nvidia_methods_followup.tc_stage          # rebuild the 26 three-classic rows
python3 -m nvidia_methods_followup.tc_filters        # filter test on those 26
python3 -m nvidia_methods_followup.portfolio_ext     # EW 102 vs 128
python3 -m nvidia_methods_followup.make_report
```

## 4. Three-classic gate rows without cached trade lists (task 3)

The three-classic `filter_matrix.csv` has 37 ROBUST/PROMISING gate rows. 10 are the rows cached in `_state/state_*.json` (base / best_on_is / best_passing) that Phase 2 already used, and 1 (`turnaround DSHUSD rsi14_lt50`) was rebuilt from the base list by the published daily-RSI rule. The other 26 had no trade list. They were rebuilt with the same engine (`three_classic_strategies.engine`), same 2021-2025 data, same costs and same IS/OOS split, with the variant parameters of `study.build_variants`. Regeneration check against the published row: 26/26 trade counts and 26/26 IS+OOS net values match (tolerance 1e-3 pp).

### 4.1 The 26 rebuilt cells (base list, 1% risk, Phase-2 convention pct = r)

| Cell (strategy_symbol_family:variant) | Gate | Variant | IS trades | IS net | OOS trades | OOS net | PF | Max DD | Worst day | WF | MC P12 | Feature tests | Pass rows | Best filter by OOS net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ibs_NDXUSD_entry_threshold:entry_0.15 | ROBUST | entry_threshold:entry_0.15 | 123 | 25.00% | 38 | 8.89% | 1.71 | 4.32% | -2.68% | 3 | 0.0125 | 15 | 0 | `rsi14` 10.24% |
| turnaround_NDXUSD_sma_length:sma_20 | ROBUST | sma_length:sma_20 | 84 | 8.70% | 32 | 3.56% | 1.36 | 4.49% | -2.04% | 3 | 0.0025 | 15 | 0 | `range_pos_60` 6.67% |
| ibs_DJIUSD_atr_stop:stop_1.5atr | ROBUST | atr_stop:stop_1.5atr | 82 | 7.62% | 32 | 5.71% | 1.57 | 4.31% | -1.94% | 3 | 0.0045 | 17 | 0 | `spike_flag` 5.71% |
| ibs_DJIUSD_atr_stop:stop_2atr | ROBUST | atr_stop:stop_2atr | 80 | 7.98% | 32 | 5.16% | 1.49 | 5.88% | -2.13% | 2 | 0.0145 | 17 | 0 | `spike_flag` 5.16% |
| ibs_DJIUSD_atr_stop:stop_3atr | ROBUST | atr_stop:stop_3atr | 80 | 8.65% | 31 | 5.66% | 1.57 | 4.44% | -3.21% | 2 | 0.0350 | 17 | 0 | `dist_pwh` 7.63% |
| ibs_DJIUSD_max_hold:hold_2d | ROBUST | max_hold:hold_2d | 79 | 10.59% | 31 | 6.71% | 1.76 | 3.99% | -3.99% | 2 | 0.0195 | 17 | 0 | `spike_flag` 6.71% |
| ibs_SPXUSD_atr_stop:stop_1.5atr | ROBUST | atr_stop:stop_1.5atr | 90 | 17.15% | 31 | 4.56% | 1.39 | 5.48% | -1.84% | 3 | 0.0105 | 16 | 0 | `mom_5` 8.05% |
| ibs_SPXUSD_entry_threshold:entry_0.15 | ROBUST | entry_threshold:entry_0.15 | 117 | 23.58% | 36 | 9.76% | 1.98 | 3.56% | -3.44% | 3 | 0.0020 | 16 | 0 | `range_pos_60` 10.64% |
| ibs_SPXUSD_entry_threshold:entry_0.20 | PROMISING | entry_threshold:entry_0.20 | 134 | 20.39% | 50 | 9.74% | 1.66 | 4.51% | -3.44% | 2 | 0.0140 | 16 | 0 | `rsi14` 7.57% |
| ibs_LTCUSD_entry_threshold:entry_0.15 | ROBUST | entry_threshold:entry_0.15 | 70 | 7.51% | 44 | 2.74% | 1.22 | 7.01% | -4.29% | 3 | 0.0480 | 19 | 1 | `lower_wick_frac` 6.51% |
| ibs_LTCUSD_entry_threshold:entry_0.20 | ROBUST | entry_threshold:entry_0.20 | 105 | 14.95% | 57 | 4.58% | 1.32 | 6.38% | -4.29% | 4 | 0.0395 | 19 | 1 | `lower_wick_frac` 9.59% |
| turnaround_LTCUSD_entry_start:start_1000 | PROMISING | entry_start:start_1000 | 104 | 2.26% | 51 | 2.01% | 1.18 | 3.13% | -1.63% | 3 | 0.0045 | 19 | 0 | `dist_pwh` 5.37% |
| turnaround_LTCUSD_sma_length:sma_20 | PROMISING | sma_length:sma_20 | 111 | 3.66% | 50 | 2.89% | 1.30 | 2.76% | -1.68% | 3 | 0.0000 | 19 | 0 | `mom_1` 5.24% |
| ibs_ETHUSD_entry_threshold:entry_0.20 | ROBUST | entry_threshold:entry_0.20 | 111 | 10.86% | 60 | 8.10% | 1.44 | 6.77% | -2.77% | 4 | 0.0330 | 14 | 1 | `dist_pwl` 14.87% |
| turnaround_ETHUSD_sma_length:sma_200 | PROMISING | sma_length:sma_200 | 64 | 6.70% | 45 | 3.28% | 1.24 | 4.68% | -2.46% | 3 | 0.0155 | 14 | 0 | `dist_pwl` 7.52% |
| turnaround_DSHUSD_entry_fill:close_below_1m | ROBUST | entry_fill:close_below_1m | 132 | 36.87% | 51 | 1.50% | 1.12 | 4.72% | -2.63% | 3 | 0.0195 | 21 | 0 | `atr_z_240` 5.38% |
| turnaround_DSHUSD_entry_fill:close_below_5m | ROBUST | entry_fill:close_below_5m | 125 | 23.12% | 51 | 1.51% | 1.12 | 4.73% | -2.63% | 3 | 0.0190 | 21 | 0 | `dist_pwl` 4.64% |
| turnaround_DSHUSD_entry_start:start_1100 | ROBUST | entry_start:start_1100 | 132 | 33.35% | 51 | 1.40% | 1.12 | 4.76% | -2.64% | 4 | 0.0185 | 21 | 0 | `adx14` 4.17% |
| turnaround_DSHUSD_exit_time:exit_monday_close | ROBUST | exit_time:exit_monday_close | 132 | 39.71% | 51 | 1.25% | 1.14 | 2.72% | -1.01% | 3 | 0.0005 | 21 | 0 | `dist_pwl` 3.51% |
| turnaround_DSHUSD_exit_time:exit_wednesday_2255 | ROBUST | exit_time:exit_wednesday_2255 | 132 | 56.42% | 51 | 14.68% | 2.10 | 5.15% | -2.28% | 2 | 0.0050 | 21 | 0 | `spike_flag` 14.68% |
| turnaround_DSHUSD_short_mirror:short_turnaround | PROMISING | short_mirror:short_turnaround | 94 | 27.60% | 40 | 11.92% | 2.12 | 4.41% | -4.41% | 3 | 0.0170 | 21 | 0 | `dist_pdl` 13.40% |
| turnaround_DSHUSD_sma_length:sma_50 | PROMISING | sma_length:sma_50 | 135 | 29.59% | 49 | 2.07% | 1.18 | 4.34% | -2.39% | 3 | 0.0115 | 21 | 0 | `dist_pwl` 4.90% |
| turnaround_DSHUSD_stop_loss:stop_1.5atr | ROBUST | stop_loss:stop_1.5atr | 132 | 31.50% | 51 | 1.27% | 1.10 | 3.80% | -1.54% | 3 | 0.0120 | 21 | 0 | `dist_pwl` 4.97% |
| turnaround_DSHUSD_stop_loss:stop_2atr | ROBUST | stop_loss:stop_2atr | 132 | 31.91% | 51 | 2.03% | 1.17 | 4.36% | -2.04% | 3 | 0.0100 | 21 | 0 | `dist_pwl` 5.11% |
| turnaround_BRNUSD_exit_time:exit_monday_close | PROMISING | exit_time:exit_monday_close | 89 | 12.36% | 63 | 1.65% | 1.16 | 2.24% | -0.92% | 4 | 0.0000 | 16 | 0 | `mom_60` 3.81% |
| turnaround_BRNUSD_rsi_atr_filter:rsi14_lt50 | PROMISING | rsi_atr_filter:rsi14_lt50 | 70 | 2.31% | 53 | 0.77% | 1.06 | 4.96% | -2.04% | 1 | 0.0245 | 16 | 0 | `mom_60` 3.63% |

### 4.2 Filter test on the 26 cells

- Tests: 471 (IC-surviving features per symbol x 26 cells; same rule as Phase 2).
- Rows with OOS net above the base cell: 93. Rows with OOS net up and >= 30 OOS trades: 25.
- Rows passing the full bar: **3**, in 3 cells.
- Fail reasons (rows): NEIGHBOUR_UNSTABLE 406, IS_NET_LOWER 386, OOS_NET_NOT_UP 378, OOS_TRADES_LT_30 341, OOS_PF_NOT_UP 251, WF_LT_3 162, OOS_DD_WORSE 132, MC_P12_WORSE 112.

| Cell | Gate | Feature | Hrz | Dir | IC | Base OOS n | Base net | Base PF | Base DD | Base WD | Filt n | Filt net | Filt PF | Filt DD | Filt WD | Base IS net | Filt IS net | WF | Base MC | Filt MC |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ibs_LTCUSD_entry_threshold:entry_0.15 | ROBUST | `lower_wick_frac` | 1m | low | -0.0634 | 44 | 2.74% | 1.22 | 7.01% | -4.29% | 32 | 6.51% | 1.94 | 2.84% | -2.19% | 7.51% | 10.33% | 3 | 0.0480 | 0.0000 |
| ibs_LTCUSD_entry_threshold:entry_0.20 | ROBUST | `lower_wick_frac` | 1m | low | -0.0634 | 57 | 4.58% | 1.32 | 6.38% | -4.29% | 40 | 9.59% | 2.36 | 2.32% | -2.19% | 14.95% | 18.25% | 4 | 0.0395 | 0.0000 |
| ibs_ETHUSD_entry_threshold:entry_0.20 | ROBUST | `dist_pwl` | 30m | low | -0.2460 | 60 | 8.10% | 1.44 | 6.77% | -2.77% | 34 | 14.87% | 2.75 | 2.93% | -2.77% | 10.86% | 19.41% | 4 | 0.0330 | 0.0005 |

All 3 passing rows use a "low" direction (filter keeps trades when the feature is low), cut about 25% of OOS trades (still >= 30), raise OOS net, PF and also IS net, cut max DD and worst day and keep WF >= 3. They are three variants of two IBS families: LTCUSD `entry_0.15` and `entry_0.20` with `lower_wick_frac` (1m), and ETHUSD `entry_0.20` with `dist_pwl` (30m).

## 5. Equal-weight portfolio with the 26 new cells

Same construction as the Phase-2 EW portfolio: trade lists at 1% risk, daily P&L per cell, equal weights that sum to 1 (capital split), scaled by 0.05 for the 0.05% series.

| Portfolio | Cells | Risk | Window | Days | Net | Max DD | Worst day | Worst month | Losing months | PF | Prop |
|---|---|---|---|---|---|---|---|---|---|---|---|
| EW_all_102 | 102 | 0.05% | IS | 1235 | 2.55% | 0.03% | -0.02% | 0.01% | 0/42 | 2.87 | yes |
| EW_all_102 | 102 | 0.05% | OOS | 521 | 0.89% | 0.04% | -0.01% | -0.01% | 1/18 | 2.54 | yes |
| EW_all_102 | 102 | 0.05% | full | 1756 | 3.46% | 0.04% | -0.02% | -0.01% | 1/60 | 2.78 | yes |
| EW_all_102 | 102 | 1% | IS | 1235 | 65.47% | 0.60% | -0.31% | 0.23% | 0/42 | 2.87 | yes |
| EW_all_102 | 102 | 1% | OOS | 521 | 19.25% | 0.78% | -0.23% | -0.11% | 1/18 | 2.54 | yes |
| EW_all_102 | 102 | 1% | full | 1756 | 97.32% | 0.78% | -0.31% | -0.11% | 1/60 | 2.78 | yes |
| EW_all_128 | 128 | 0.05% | IS | 1235 | 2.16% | 0.03% | -0.02% | 0.01% | 0/42 | 2.94 | yes |
| EW_all_128 | 128 | 0.05% | OOS | 521 | 0.75% | 0.03% | -0.01% | 0.00% | 0/18 | 2.55 | yes |
| EW_all_128 | 128 | 0.05% | full | 1756 | 2.93% | 0.03% | -0.02% | 0.00% | 0/60 | 2.82 | yes |
| EW_all_128 | 128 | 1% | IS | 1235 | 53.31% | 0.52% | -0.30% | 0.15% | 0/42 | 2.94 | yes |
| EW_all_128 | 128 | 1% | OOS | 521 | 16.18% | 0.65% | -0.21% | 0.06% | 0/18 | 2.55 | yes |
| EW_all_128 | 128 | 1% | full | 1756 | 78.12% | 0.65% | -0.30% | 0.06% | 0/60 | 2.82 | yes |
| EW_new26_only | 26 | 0.05% | IS | 626 | 0.64% | 0.12% | -0.03% | -0.08% | 14/42 | 1.67 | yes |
| EW_new26_only | 26 | 0.05% | OOS | 270 | 0.24% | 0.08% | -0.04% | -0.02% | 6/18 | 1.53 | yes |
| EW_new26_only | 26 | 0.05% | full | 896 | 0.88% | 0.12% | -0.04% | -0.08% | 20/60 | 1.62 | yes |
| EW_new26_only | 26 | 1% | IS | 626 | 13.54% | 2.42% | -0.58% | -1.54% | 14/42 | 1.67 | yes |
| EW_new26_only | 26 | 1% | OOS | 270 | 4.84% | 1.50% | -0.71% | -0.46% | 6/18 | 1.53 | yes |
| EW_new26_only | 26 | 1% | full | 896 | 19.04% | 2.42% | -0.71% | -1.54% | 20/60 | 1.62 | yes |

Reading: EW on all 128 cells (102 old + 26 new) gives OOS +0.75% at 0.05% risk and +16.18% at 1% risk, vs +0.89% / +19.25% for the 102 cells. Max DD falls from 0.039% to 0.033% at 0.05% (0.78% -> 0.65% at 1%) and the one losing month disappears, but the return is lower. The 26 new cells alone are weak (OOS PF 1.53, 6/18 losing months). The picture does not change: equal weight on the existing 102 cells stays the better return choice; the new cells add a small diversification gain, not a new edge.

## 6. Verdict

- The 2026 Dukascopy data is available, long enough for a 12-month forward test (2026-01-01..2026-12-29), and the 4 cells reproduce their full historical trade lists exactly on the extended data.
- **The 8 Phase-2 filter rows are not all validated.** 4 of 8 survive the 2026 test: the four `AT-BREAKOUT_NDXUSD_1m` filters (`mom_30`, `mom_15`, `mom_5`, `rsi14`), which are the only rows that turn the 2026 cell from a loss into a profit with lower DD and MC P12. The rows on `MAref_NDXUSD_1m`, `CLM_DAXEUR_15m` and `TP_LTCUSD_15m_et` are not confirmed by 2026 (too few filtered trades, or flat/negative 2026 return).
- The 26 newly rebuilt three-classic rows give a small positive result: 471 filter tests, 3 rows pass the full bar in 3 cells (two LTCUSD IBS cells and one ETHUSD IBS cell, all on IC-surviving features with |IC| 0.063-0.246). These are new candidates only; they were not in the Phase-2 inventory and should be checked on 2026 data before any use.
- Adding the 26 cells to the equal-weight portfolio slightly lowers OOS return and slightly lowers drawdown; equal weight on the 102 Phase-2 cells stays the default.

## خلاصه فارسی

سه کار پیگیری گزارش روش‌های NVIDIA انجام شد: آزمون جلو‌رونده روی دادهٔ ۲۰۲۶، ارسال کد به شاخهٔ main، و بازسازی ۲۶ ردیف سه‌استراتژی کلاسیک که فهرست معاملات ذخیره‌شده نداشتند.

دادهٔ ۲۰۲۶ از همان مسیر دانلود Dukascopy (اسکریپت `download_1m.sh` و dukascopy-node) برای سه نماد NDXUSD، DAXEUR و LTCUSD موجود بود: از ۲۰۲۶-۰۱-۰۱ تا ۲۰۲۶-۱۲-۲۹ ساعت ۱۱:۵۲ UTC. این داده به فایل‌های ۲۰۲۱ تا ۲۰۲۵ اضافه شد و تقویم روزهای موتورها تا ۲۰۲۶-۱۲-۳۱ کشیده شد؛ هیچ قانون، هزینه یا حجم‌دهی تغییر نکرد. فهرست معاملات تاریخی هر چهار خانه روی دادهٔ تمدیدشده دقیقاً با فهرست ذخیره‌شده یکی شد (۴۱۷، ۲۸۲، ۲۴۲ و ۱۰۸۴ معامله).

نتیجهٔ آزمون ۸ ردیف فیلتر در سال ۲۰۲۶: ۴ ردیف تأیید شد و ۴ ردیف تأیید نشد.
- خانهٔ `AT-BREAKOUT_NDXUSD_1m` با چهار فیلتر `mom_30`، `mom_15`، `mom_5` و `rsi14` تأیید شد. بدون فیلتر بازده ۲۰۲۶ برابر -۱٫۵۳٪ با PF ۰٫۹۴ و حداکثر افت ۵٫۱۴٪ بود؛ با فیلتر بازده +۰٫۹۴٪ تا +۳٫۳۹٪ شد، حداکثر افت به ۱٫۸۶٪ تا ۲٫۶۰٪ رسید، ۵۰ تا ۵۷ معامله از ۱۰۷ معامله ماند، PF بین ۱٫۰۸ تا ۱٫۳۶ شد و احتمال `P12` از ۵٫۰۵٪ به ۰٪ تا ۰٫۳٪ افتاد. شرط سود روزانه و افت در هر دو ریسک ۰٫۰۵٪ و ۱٪ برقرار است. بهترین فیلتر `rsi14` است.
- خانهٔ `MAref_NDXUSD_1m` با `dist_pdh` تأیید نشد: ۲۱ معامله (کمتر از ۳۰) و بازده +۷٫۰۱٪ در برابر +۷٫۴۱٪ بدون فیلتر. PF و افت بهتر شدند و در OOS تمدیدشده (۲۰۲۴-۰۷ تا ۲۰۲۶-۱۲) فیلتر بهتر است (+۲۲٫۸۲٪ در برابر +۱۰٫۳۶٪)، ولی برش سال ۲۰۲۶ به‌تنهایی شرط تعداد معامله و بالا رفتن بازده را رد می‌کند.
- خانهٔ `CLM_DAXEUR_15m` با `ema_slope` تأیید نشد: ۲۰۲۶ بدون فیلتر -۰٫۴۰٪ با افت ۱۷٫۵۰٪ و رد شرط پراپ در ریسک ۱٪؛ با فیلتر -۰٫۲۴٪ با ۲۱ معامله و افت ۱۲٫۲۶٪، هنوز منفی و هنوز رد شرط پراپ در ریسک ۱٪ (در ریسک ۰٫۰۵٪ قبول است).
- خانهٔ `TP_LTCUSD_15m_et` با `mom_1` و `body_frac` تأیید نشد: سال ۲۰۲۶ برای خود خانه زیان‌ده بود (-۶٫۹۳٪، ۲۱۶ معامله، PF ۰٫۶۳، افت ۷٫۰۰٪). فیلتر `mom_1` زیان را کم کرد (-۴٫۳۲٪، PF ۰٫۷۱، افت ۵٫۱۶٪) و `body_frac` تقریباً بی‌اثر بود (-۶٫۱۴٪)؛ چون بازده فیلترشده در ۲۰۲۶ هنوز منفی است، ردیف تأیید نمی‌شود.

کد به شاخهٔ main ارسال و بررسی شد: پوشهٔ `python/nvidia_methods` (۸ فایل) و پوشهٔ `python/nvidia_methods_followup` (کد این پیگیری) همراه گزارش و ۵ فایل CSV روی main هستند. هر فایل از github/main دوباره گرفته شد و با cmp بایت‌به‌بایت با نسخهٔ محلی یکی بود.

۲۶ ردیف سه‌استراتژی کلاسیک بازسازی شد. هر ۲۶ ردیف از نظر تعداد معامله و بازده IS و OOS با ردیف‌های منتشرشدهٔ filter_matrix یکی است. ۴۷۱ آزمون فیلتر روی این ۲۶ خانه انجام شد: ۹۳ ردیف بازده OOS را بالا برد، ۲۵ ردیف هم‌زمان حداقل ۳۰ معاملهٔ OOS داشت، و فقط ۳ ردیف نوار کامل را رد کرد، در ۳ خانه: دو خانهٔ IBS نماد LTCUSD (ورود ۰٫۱۵ و ۰٫۲۰) با ویژگی `lower_wick_frac` و خانهٔ IBS نماد ETHUSD (ورود ۰٫۲۰) با ویژگی `dist_pwl`. جهت هر سه "low" است، بازده OOS را بالا و افت را پایین می‌آورد و بازده IS را هم بالا می‌برد.

پرتفوی وزن-برابر: با افزودن ۲۶ خانهٔ جدید (۱۲۸ خانه به‌جای ۱۰۲ خانه) بازده OOS از +۰٫۸۹٪ به +۰٫۷۵٪ در ریسک ۰٫۰۵٪ و از +۱۹٫۲۵٪ به +۱۶٫۱۸٪ در ریسک ۱٪ کم شد؛ حداکثر افت کمی کمتر شد (۰٫۰۳۹٪ به ۰٫۰۳۳٪) و ماه زیان‌ده حذف شد. ۲۶ خانهٔ جدید به‌تنهایی ضعیف‌اند (PF برابر ۱٫۵۳ و ۶ ماه زیان‌ده از ۱۸ ماه). تصویر کلی عوض نشد.

حکم ساده: دادهٔ ۲۰۲۶ موجود بود و آزمون واقعی انجام شد. از ۸ ردیف فیلتر قبلی فقط ۴ ردیف (روی `AT-BREAKOUT_NDXUSD_1m`) در ۲۰۲۶ تأیید شدند؛ بقیه تأیید نشدند. از ۲۶ ردیف جدید فقط ۳ ردیف نوار کامل را رد کردند. وزن-برابر روی ۱۰۲ خانهٔ قبلی هنوز انتخاب پیش‌فرض بازده است.

کارهای انجام‌شده: دانلود دادهٔ ۲۰۲۶، تمدید موتورها، بازسازی و تطبیق معاملات تاریخی، آزمون ۲۰۲۶ برای ۸ ردیف، بازسازی ۲۶ ردیف و ۴۷۱ آزمون فیلتر، مقایسهٔ پرتفوی وزن-برابر، ارسال و بررسی کد و گزارش و CSVها، و ذخیرهٔ وضعیت در `results/nvidia_methods_followup/_state` برای ادامه در صورت قطع اجرا.

نیاز از آریان: چیزی لازم نیست. فقط اگر بخواهید، می‌توان ۳ ردیف جدید تأییدشده را روی دادهٔ ۲۰۲۶ هم آزمود، یا ۲۶ ردیف را به فهرست آمادهٔ پراپ اضافه کرد.

