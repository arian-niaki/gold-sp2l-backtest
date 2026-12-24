"""Build results/REPORT_MULTIAGENT_11SYMBOLS.md from the multi-agent CSVs."""
from __future__ import annotations
import csv
import json
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "multiagent"
MODULES = ["orb", "or_momentum", "trend_pullback", "fib_pullback", "btb_sp2l", "snd", "mean_reversion"]
MODNAME = {"orb": "ORB", "or_momentum": "OR-mom", "trend_pullback": "TrendPB",
           "fib_pullback": "Fib", "btb_sp2l": "BTB", "snd": "S&D", "mean_reversion": "MeanRev"}


def rd(name):
    p = OUT / name
    if not p.exists():
        return []
    with open(p, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


SHORT = {"orb": "ORB", "or_momentum": "ORM", "trend_pullback": "TP", "fib_pullback": "Fib",
         "btb_sp2l": "BTB", "snd": "SD", "mean_reversion": "MR", "none": "none"}
PSHORT = {"orb_base": "base", "orb_tight": "tight", "orb_wide": "wide", "orm_base": "base",
          "orm_fast": "fast", "orm_slow": "slow", "tp_base": "base", "tp_wide": "wide",
          "tp_filtered": "filt", "fib_V1": "V1", "fib_V4": "V4", "btb_3R": "3R",
          "btb_adx": "adx", "btb_1R": "1R", "snd_setforget": "set", "snd_momentum": "mom",
          "snd_engulf": "eng", "mr_1p5": "1.5", "mr_2p5": "2.5", "none": "none"}


def short_sel(sel):
    if "|" not in sel:
        return "none"
    m, p = sel.split("|", 1)
    return SHORT.get(m, m) + "/" + PSHORT.get(p, p)


def f(x, d=1):
    try:
        v = float(x)
    except Exception:
        return str(x)
    if abs(v) >= 1e5:
        return f"{v:.2e}"
    return f"{v:.{d}f}"


def main():
    A = rd("stage_a_modules.csv")
    B = rd("stage_b_router.csv")
    Br = rd("stage_b_routing.csv")
    C = rd("stage_c_router.csv")
    Cr = rd("stage_c_routing.csv")
    OF = rd("overfitting_assessment.csv")
    MC = rd("validation_mc.csv")
    WF = rd("validation_walkforward.csv")
    ST = rd("validation_stability.csv")
    if not C:
        raise SystemExit("No results yet")
    a_by = defaultdict(dict)
    for r in A:
        a_by[(r["symbol"], r["tf"])][r["module"]] = r
    b_by = {(r["symbol"], r["tf"]): r for r in B}
    c_by = {(r["symbol"], r["tf"]): r for r in C}
    of_by = {(r["symbol"], r["tf"]): r for r in OF}
    mc_by = {(r["symbol"], r["tf"]): r for r in MC}
    wf_by = {(r["symbol"], r["tf"]): r for r in WF}
    st_by = {(r["symbol"], r["tf"]): r for r in ST}
    cells = [(r["symbol"], r["tf"]) for r in OF]
    cells.sort(key=lambda x: (x[0], ["1m", "3m", "5m", "15m"].index(x[1])))

    verdict_counts = Counter(r["verdict"] for r in OF)
    valid_cells = [r for r in OF if r["valid"] == "True"]
    no_valid = [r for r in OF if r["valid"] != "True"]
    # best by OOS net among valid verdicts
    cand = [r for r in OF if r["verdict"] in ("ROBUST", "PROMISING", "WEAK")]
    cand.sort(key=lambda r: float(r["oos_net_pct"] or -1e9), reverse=True)
    top = cand[:5]

    L = []
    A_ = L.append
    A_("# Multi-Agent 11-Symbol Trading System — Backtest and Optimization Report\n")
    A_("**Data and costs:** 1-minute Dukascopy bid, 11 symbols, 2021-01-01..2025-12-30; "
       "IS 2021-01-01..2024-06-30, holdout 2024-07-01..2025-12-31; $10,000 account, "
       "1% risk per trade, fractional base units, lot-step floor and leverage cap where the source engine has one, "
       "prop gates 5% daily / 12% total. 44 cells = 11 symbols x 1m/3m/5m/15m, ET session clock. "
       "Bid OHLC only; no volume, no tick fills; VWAP = equal-weight typical price.\n")
    A_("**Honest scope:** the seven named projects cannot be installed and run in this sandbox. "
       "Their roles are implemented as deterministic Python modules in `python/multiagent/`. "
       "There are no LLM calls at backtest time. Results are sandbox backtests, not live-framework runs.\n")

    A_("## 1. Seven-project mapping table\n")
    A_("| Source project | Role used | Implemented here | Left out | Why |")
    A_("|---|---|---|---|---|")
    A_("| TradingAgents | Research desk: bull, bear, risk manager debate | Rule-based weighted vote over trend, momentum, volatility regime, session, recent R and the factor score (`router.py`). Bull = positive weighted legs, bear = negative legs, risk manager veto at 20-trade R < -6 or last 4 losses. No LLM. | LLM agents, memory, free-text debate | Must be deterministic and reproducible offline. |")
    A_("| Freqtrade | Crypto-side rules and exit vocabulary | Crypto cells (ETHUSD, LTCUSD, DSHUSD) run with the repo's fractional 1% risk and explicit stop/target/trailing/time exits already in ORB, OR-mom, TrendPB, Fib, BTB, S&D and MeanRev modules. | Freqtrade exchange, dry-run, order types | Framework is not installed; exchange fills are absent from bid OHLC data. |")
    A_("| Qlib | Quant factor layer | Rolling daily features: returns 1/5/20d, 20d volatility, RSI14, ATR ratio, distance from 20d VWAP, 20d range position, momentum spread; ridge linear score per symbol/timeframe, fitted on IS only, refit per walk-forward fold (`router.fit_factor`). | Qlib models, data handlers, Alpha158 library | Sandbox has no Qlib; simple linear score keeps it transparent. |")
    A_("| NautilusTrader | Execution and backtest discipline | Existing repo engines use closed-bar signals, explicit fill rules, spread/slippage/commission, stop-first handling and position accounting; multi-agent portfolio consumes R streams sequentially with one position per account. Differences: vectorised/NumPy kernels, not an event-driven Nautilus message bus; commission/spread conventions inherited per engine. | Nautilus event bus, matching engine, venue adapters | Existing repo convention already defines fills; no Nautilus package installed. |")
    A_("| LEAN (QuantConnect) | Universe and scheduling discipline | Per-symbol session-day calendars, warmup in each engine (ATR/EMA/pivot), 44-cell universe, scheduled IS-only re-selection of active symbols/modules per regime, cash and leverage caps in the engines. | LEAN universe files, data feed, live scheduling | Cannot run LEAN; session and warmup rules reused from existing engines. |")
    A_("| Hummingbot | Market-making / inventory idea for mean reversion | MeanRev module only: one position, no averaging down, 20-bar z-score entry, mean target, ATR stop, max-hold exit, inventory limit 1 (`meanrev.py`). Never a live bot. | Order book, quotes, inventory skew, maker fees | No order-book/tick data and no live bot allowed. |")
    A_("| Alpaca MCP | Paper-trading orchestration router | Router assigns each symbol/timeframe and regime to one module/preset, logs every routing decision in the routing CSVs, and records why a trade was skipped (vote threshold, risk veto, no regime module, overlap). | Alpaca account, paper order API, MCP server | No broker account or paper endpoint in the sandbox. |")
    A_("")

    A_("**Decision table (deterministic research-desk vote, no lookahead).** "
       "Features for decision day D use only data through D-1. Trades for BTB and S&D have no direction in their existing trade buffers; their direction legs vote 0.\n")
    A_("| Vote leg | Weight | +1 when | -1 when |")
    A_("|---|---:|---|---|")
    A_("| Trend (daily EMA20 + 5d return, through D-1) | 0.25 | Trade direction agrees with daily trend (opposite for MeanRev) | Disagrees |")
    A_("| Momentum (prior 5d return sign) | 0.20 | Trade direction agrees with 5d momentum (opposite for MeanRev) | Disagrees |")
    A_("| Volatility regime | 0.15 | High-vol: ORB/OR-mom/BTB; non-high-vol: TrendPB/Fib/S&D/MeanRev | High-vol non-breakout = -1; other cases 0 |")
    A_("| Session window (UTC entry) | 0.15 | ORB 12-18; OR-mom/TrendPB/BTB/S&D 07-18; Fib/MeanRev any hour | Outside window |")
    A_("| Recent module performance (prior R only) | 0.25 | tanh(sum R of prior 20 or 40 trades / 3) | same leg negative |")
    A_("| Risk manager veto | veto | Allow | Skip: prior-window R sum < -6 or last 4 trades all losses |")
    A_("| Factor leg (Qlib-style linear score) | 0 or 0.30 | Added to desk score: tanh(factor_score x direction x orientation) | same leg negative |")
    A_("Router gate: total vote = desk score + factor_weight x factor leg >= vote_min. "
       "For each regime the IS-fitted router picks the module/preset with the highest IS sum R among eligible trades with at least min_regime_trades; if none, that regime is `none` (no trade).\n")

    A_("## 2. Stage A — each module alone (baseline preset, 1% risk)\n")
    A_("Values are IS net% / holdout net% for the same symbol/timeframe. "
       "Full PF, WR, DD, trades, average daily profit, prop flags and full-period numbers: `stage_a_modules.csv`. "
       "`pos both` = positive net and at least one trade in both periods.\n")
    A_("|Cell|" + "|".join(MODNAME[m] for m in MODULES) + "|pos both|")
    A_("|---|" + "|".join(["---"] * len(MODULES)) + "|---:|")
    for sym, tf in cells:
        row = a_by[(sym, tf)]
        vals = []
        posb = 0
        for m in MODULES:
            r = row.get(m, {})
            vals.append(f"{f(r.get('is_net_pct', 0), 0)}/{f(r.get('oos_net_pct', 0), 0)}")
            if r.get("positive_both") == "True":
                posb += 1
        A_(f"|{sym} {tf}|" + "|".join(vals) + f"|{posb}/7|")
    A_("")
    # module positive counts summary
    A_("**Module edge count (positive both periods, out of 44 cells):** " + ", ".join(
        f"{MODNAME[m]} {sum(1 for s, t in cells if a_by[(s, t)].get(m, {}).get('positive_both') == 'True')}/44" for m in MODULES) + ".\n")

    A_("## 3. Stage B — router with baseline presets (fixed desk/factor settings)\n")
    A_("Fixed router settings: vote_min=0, factor_weight=0.30, recent_look=20, min_regime_trades=3. "
       "The routing table is fitted on IS only with baseline module presets; holdout uses the same table. "
       "Full 176-row routing table: `stage_b_routing.csv`.\n")
    A_("|Cell|IS net/DD/Tr|OOS net/PF/DD/Tr|OOS prop|")
    A_("|---|---|---|---|")
    for sym, tf in cells:
        r = b_by[(sym, tf)]
        A_(f"|{sym} {tf}|{f(r['is_net_pct'])}/{f(r['is_max_dd_pct'])}/{r['is_trades']}|"
           f"{f(r['oos_net_pct'])}/{f(r['oos_pf'], 2) if 'oos_pf' in r else f(r['oos_profit_factor'], 2)}/{f(r['oos_max_dd_pct'])}/{r['oos_trades']}|{r['oos_prop_pass']}|")
    A_("")

    A_("## 4. Stage C — IS optimization (router HP + module presets)\n")
    A_("Search method: grid over 24 router hyper-parameter combinations "
       "(vote_min in {-0.2,0,0.2} x factor_weight {0,0.3} x recent_look {20,40} x min_regime_trades {3,5}); "
       "each config re-fits the four-regime routing table over 19 module/preset streams on IS only "
       "(19 module/preset streams, 4 regimes, 1,824 regime-module evaluations per cell). "
       "IS gate: >=30 trades, DD<12%, daily<5%, zero 5%-breach days, positive equity; score = IS net% "
       "- 3 x max(0, DD-8) - 3 x max(0, daily-4). Valid configs per cell are in `stage_c_router.csv`.\n")
    A_("|Cell|IS net/DD/Tr|OOS net/PF/DD/Tr|WF /4|MC P12/8/10|Stab%|Verdict|")
    A_("|---|---|---|---|---|---:|---|")
    for sym, tf in cells:
        r = c_by[(sym, tf)]
        o = of_by[(sym, tf)]
        w = wf_by[(sym, tf)]
        mc = mc_by[(sym, tf)]
        s = st_by[(sym, tf)]
        A_(f"|{sym} {tf}|{f(r['is_net_pct'])}/{f(r['is_max_dd_pct'])}/{r['is_trades']}|"
           f"{f(r['oos_net_pct'])}/{f(r['oos_profit_factor'], 2)}/{f(r['oos_max_dd_pct'])}/{r['oos_trades']}|"
           f"{w['wf_positive_folds']}/{w['wf_folds']}|"
           f"{f(mc['mc_p12_breach'], 2)}/{f(mc['mc_p8_pass'], 2)}/{f(mc['mc_p10_pass'], 2)}|"
           f"{f(s.get('stability_pct', s.get('neighbors_positive_oos_pct', 0)), 0)}|{o['verdict']}|")
    A_("")
    A_("**Fixed-contract sizing (what it would do).** All Stage A/B/C numbers use 1% risk in fractional base units. "
       "No separate fixed-contract simulation was added here. With fixed contracts (1 lot per signal, repo lot_size: 1 for indices/oil/crypto, "
       "100 for XAUUSD, 5000 for XAGUSD, 100000 for EURUSD), risk per trade varies with stop distance: one XAU/XAG/EURUSD lot "
       "usually risks more than the $100 (1%) budget, so fixed-contract must either skip those trades or run several times the intended risk, "
       "while one fixed unit in indices and crypto is much smaller than the 1% size. The verdicts above therefore describe the 1% fractional "
       "sizing only; this is the same convention as the trend-pullback study.\n")
    A_(f"**Validity and verdicts:** valid IS configs exist in {len(valid_cells)}/{len(cells)} cells; "
       f"no valid config in {len(no_valid)} cells ({', '.join(r['symbol'] + ' ' + r['tf'] for r in no_valid) or 'none'}). "
       f"Verdicts: ROBUST {verdict_counts.get('ROBUST',0)}, PROMISING {verdict_counts.get('PROMISING',0)}, "
       f"WEAK {verdict_counts.get('WEAK',0)}, FAIL_PROP_OOS {verdict_counts.get('FAIL_PROP_OOS',0)}, "
       f"other/no-valid {verdict_counts.get('NO_VALID_CONFIG',0)}. "
       "For context, 45 of the 76 trend-pullback cells failed the prop gate in the previous study; "
       "these 44 multi-agent cells use the same verdict rules.\n")
    A_("Verdict codes and flags are in `overfitting_assessment.csv`. ROBUST: valid IS, positive IS and OOS, "
       ">=30 OOS trades, OOS prop pass, >=3/4 walk-forward positive, stable neighbours, MC P12<=0.50. "
       "PROMISING: OOS prop pass, >=30 OOS trades, (>=2/4 WF or stable). FAIL_PROP_OOS: OOS prop fail. "
       "WEAK/FAIL_OOS otherwise.\n")

    A_("## 5. Best cells and best config parameters\n")
    if top:
        A_("Ranked by OOS net% among ROBUST/PROMISING/WEAK cells with a valid IS config. "
           "Net/PF/WR/DD/trades/avg daily are IS then holdout.\n")
        A_("|Cell|Verdict|IS net/PF/WR/DD/Tr/AvgD|Holdout net/PF/WR/DD/Tr/AvgD|WF|MC P12|")
        A_("|---|---|---|---|---|---:|")
        for r in top:
            sym, tf = r["symbol"], r["tf"]
            A_(f"|{sym} {tf}|{r['verdict']}|"
               f"{f(r['is_net_pct'])}/{f(r['is_profit_factor'],2)}/{f(r['is_win_rate'])}/{f(r['is_max_dd_pct'])}/{r['is_trades']}/{f(r['is_avg_daily_usd'],2)}|"
               f"{f(r['oos_net_pct'])}/{f(r['oos_profit_factor'],2)}/{f(r['oos_win_rate'])}/{f(r['oos_max_dd_pct'])}/{r['oos_trades']}/{f(r['oos_avg_daily_usd'],2)}|"
               f"{r['wf_positive_folds']}/4|{f(r['mc_p12_breach'],2)}|")
        A_("")
        for r in top:
            sym, tf = r["symbol"], r["tf"]
            A_(f"- **{sym} {tf} — {r['verdict']}.** Config: `{r['best_cfg']}`.")
        A_("")
        for r in top[:3]:
            sym, tf = r["symbol"], r["tf"]
            A_(f"![{sym} {tf} equity](multiagent/charts/{sym}_{tf}_equity.png)")
            A_(f"![{sym} {tf} drawdown](multiagent/charts/{sym}_{tf}_drawdown.png)")
        A_("")
    A_("Other high-OOS cells that fail the prop gate (for example DD >12%) are listed as FAIL_PROP_OOS in "
       "the Stage C table and overfitting CSV; they are not hidden.\n")

    A_("## 6. Routing table — Stage C best config (all 44 cells)\n")
    A_("Format: regime -> short module/preset (ORB=ORB, ORM=opening-range momentum, TP=trend pullback, Fib=fib pullback, BTB=BTB/SP2L, SD=supply/demand, MR=mean reversion; preset names abbreviated as in Stage C CSV); `none` means no module passed the min-regime-trade gate. "
       "Full Stage B and Stage C routing tables with IS regime trade counts and sum R: "
       "`stage_b_routing.csv`, `stage_c_routing.csv`.\n")
    A_("|Cell|Trend up|Trend down|Ranging|High vol|")
    A_("|---|---|---|---|---|")
    cr_by = defaultdict(dict)
    for r in Cr:
        cr_by[(r["symbol"], r["tf"])][r["regime"]] = r["selected"]
    for sym, tf in cells:
        m = cr_by[(sym, tf)]
        A_(f"|{sym} {tf}|{short_sel(m.get('trend_up','none'))}|{short_sel(m.get('trend_down','none'))}|{short_sel(m.get('ranging','none'))}|{short_sel(m.get('high_vol','none'))}|")
    A_("")
    mod_wins = Counter()
    for r in Cr:
        if r["module"]:
            mod_wins[r["module"]] += 1
    if mod_wins:
        A_("**Regime-module wins across the 176 routing slots:** " + ", ".join(f"{k} {v}" for k, v in mod_wins.most_common()) + ".\n")

    A_("## 7. Limitations, overfitting and files\n")
    A_("The router sees only four daily regimes and a small deterministic vote; the factor is a linear daily score. "
       "IS search over 24 router configurations and 19 module presets carries selection risk; fail rows are explicit. "
       "Module engines differ in convention: ORB/OR-mom/TrendPB apply lot-step floors, while BTB/S&D/Fib use fractional units and leverage caps; "
       "the portfolio applies 1% equity risk sequentially from each module's R. Fib is a Python port of the repo's JS engine on 24h resampled bars. "
       "BTB/S&D trade buffers do not store direction, so direction-based vote legs are zero for those two modules. "
       "MeanRev is a simple inventory-limited z-score module, not a market maker. "
       "No third-party framework package was installed or run; no live or paper orders were sent. "
       "Charts were generated and not visually inspected.\n")
    A_("Files: `results/multiagent/` CSV tables and manifest; `results/multiagent/charts/` 88 PNG files; "
       "`results/multiagent/trades/` full and OOS trade logs; code in `python/multiagent/` "
       "(`modules.py`, `fib_module.py`, `meanrev.py`, `router.py`, `run_multiagent.py`, `make_report_multiagent.py`).\n")

    A_("## 8. خلاصه فارسی\n")
    A_(f"- **روش:** هفت نقش پروژه‌ها به صورت ماژول قطعی پایتون پیاده شد؛ بدون LLM و بدون نصب فریم‌ورک. "
       f"داده و هزینه مثل مطالعات قبلی، ۴۴ سلول (۱۱ نماد × ۱/۳/۵/۱۵ دقیقه)، ریسک ۱٪ کسری، گیت ۵٪ روزانه و ۱۲٪ کل.\n")
    A_(f"- **مرحله A:** هر ماژول تنها. برآیند مثبت در هر دو دوره: " +
       "، ".join(f"{MODNAME[m]} {sum(1 for s, t in cells if a_by[(s, t)].get(m, {}).get('positive_both') == 'True')} از ۴۴" for m in MODULES) + ".\n")
    A_(f"- **مرحله B:** روتر پایه با رأی میز تحقیق و امتیاز فاکتور، جدول مسیریابی فقط روی IS. جزئیات در `stage_b_router.csv`.\n")
    A_(f"- **مرحله C:** جست‌وجوی ۲۴ ترکیب پارامتر روتر و ۱۹ جریان ماژول/پریست در هر سلول روی IS. "
       f"پیکربندی معتبر در {len(valid_cells)} سلول وجود دارد؛ بدون پیکربندی معتبر: " +
       ("، ".join(r['symbol'] + ' ' + r['tf'] for r in no_valid) or "هیچ") + ". "
       f"نتیجه: ROBUST {verdict_counts.get('ROBUST',0)}، PROMISING {verdict_counts.get('PROMISING',0)}، "
       f"WEAK {verdict_counts.get('WEAK',0)}، FAIL_PROP_OOS {verdict_counts.get('FAIL_PROP_OOS',0)}.\n")
    if top:
        t0 = top[0]
        A_(f"- **بهترین سلول:** {t0['symbol']} {t0['tf']} ({t0['verdict']}): IS {f(t0['is_net_pct'])}٪، "
           f"هولداوت {f(t0['oos_net_pct'])}٪، PF هولداوت {f(t0['oos_profit_factor'],2)}، "
           f"افت هولداوت {f(t0['oos_max_dd_pct'])}٪، {t0['oos_trades']} معامله. "
           f"پنج سلول برتر و پارامترها در بخش ۵ گزارش آمده است.\n")
    A_("- **محدودیت:** فریم‌ورک‌ها واقعاً اجرا نشدند؛ داده bid و بدون حجم است؛ جدول مسیریابی و رأی قواعد ساده دارند؛ "
       "ریسک بیش‌برازش جدی است و سلول‌های ناموفق پنهان نشده‌اند.\n")
    A_("- **اندازه پوزیشن:** همه نتایج با ریسک ۱٪ و واحد کسری است؛ تست جداگانه fixed-contract انجام نشد. "
       "با یک قرارداد ثابت، ریسک هر معامله با فاصله استاپ عوض می‌شود و یک لات XAU/XAG/EURUSD معمولاً بیش از ۱۰۰ دلار ریسک دارد، "
       "بنابراین باید آن معاملات حذف شوند یا ریسک چند برابر شود؛ اعداد این گزارش فقط اندازه‌گیری ۱٪ کسری است.\n")

    text = "\n".join(L) + "\n"
    out = ROOT / "results" / "REPORT_MULTIAGENT_11SYMBOLS.md"
    out.write_text(text, encoding="utf-8")
    print("wrote", out, len(text), "chars")
    # compact key CSVs for GitHub push
    key_rows = [{k: r.get(k) for k in (
        "symbol", "tf", "valid", "verdict", "is_net_pct", "is_trades", "is_profit_factor",
        "is_win_rate", "is_max_dd_pct", "is_avg_daily_usd", "oos_net_pct", "oos_trades",
        "oos_profit_factor", "oos_win_rate", "oos_max_dd_pct", "oos_avg_daily_usd",
        "wf_positive_folds", "mc_p12_breach", "mc_p8_pass", "mc_p10_pass", "stability_pct",
        "stable", "flags", "best_route", "best_cfg")} for r in OF]
    with open(OUT / "stage_c_key.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(key_rows[0].keys()))
        w.writeheader(); w.writerows(key_rows)
    with open(OUT / "stage_b_routing_key.csv", "w", newline="", encoding="utf-8") as fh:
        keys = ["symbol", "tf", "regime", "selected", "is_regime_trades", "is_regime_sum_r"]
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in Br:
            w.writerow(r)
    with open(OUT / "stage_c_routing_key.csv", "w", newline="", encoding="utf-8") as fh:
        keys = ["symbol", "tf", "regime", "selected", "is_regime_trades", "is_regime_sum_r"]
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in Cr:
            w.writerow(r)


if __name__ == "__main__":
    main()
