"""
phase11b_full_analysis.py — The full analysis done on gold, repeated for every instrument.

For each of the 7 instruments (gold, EUR/USD, GBP/USD, S&P 500, DAX, Brent, Bitcoin)
ALL the analyses of the previous phases are rerun:

  A. Backtest over the thesis period (06/05/2022 - 05/05/2026) with FTMO rules
     ($2,000 risk per trade, costs): metrics, challenge outcome, equity curve
     (phases 4 and 7)
  B. Buy & Hold with FTMO rules: buy $200,000 of the instrument and hold it
     (benchmark)
  C. Full history (from 2005 or the earliest date): results by year and by the
     instrument's market regime, statistical tests (phase 8)
  D. Monte Carlo: probability of passing both phases by drawing real trades at random
     (phase 5)
  E. A challenge started every month, outcome within 24 months, including Buy & Hold
     (phase 9)
  F. Parameter sensitivity and walk-forward (phase 10)

Each strategy is tested with the two stop rules of phase 11:
"fixed %" (SL 1% / TP 3%, thesis rule) and "ATR" (SL 1 ATR / TP 3 ATR).
The sensitivity analysis (F) uses the thesis rule: its stop-loss grid (0.5%-2%)
already shows how results change with different stops.

Each instrument's results go to results/instruments/<name>/, with a REPORT.md that
summarises them. The cross-instrument comparison goes to results/phase11b_comparison.csv.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd

from src.backtest import Config, ftmo_config, run_backtest
from src.metrics import compute_metrics, plot_equity
from src.montecarlo import Challenge, bootstrap_outcomes, full_challenge
from src.phase8_history import RISK, p_at_least, p_at_most, wilson
from src.phase9_rolling import one_challenge
from src.phase10_parameters import (dip_grid, exit_grid, grid_summary, plot_sensitivity,
                                    plot_walk_forward, sma_grid, walk_forward)
from src.phase11_instruments import (INSTRUMENTS, STRATEGY_NAMES, analysis_start, load_instrument,
                                     strategy_signals)
from src.strategy import THESIS_END, THESIS_START, add_atr_stops

RESULTS = Path(__file__).resolve().parent.parent / "results"
END = "2026-05-05"
LAST_START = "2024-05"
UNLIMITED = 1e12
VERSIONS = ["fixed %", "ATR"]
SLUGS = {"Gold": "gold", "EUR/USD": "eurusd", "GBP/USD": "gbpusd", "S&P 500": "sp500",
         "DAX": "dax", "Brent": "brent", "Bitcoin": "bitcoin"}


def folder(name: str) -> Path:
    d = RESULTS / "instruments" / SLUGS.get(name, name.lower().replace(" ", "_"))
    d.mkdir(parents=True, exist_ok=True)
    return d


def all_signals(prices) -> dict:
    base = strategy_signals(prices)
    return {(s, v): (sig if v == "fixed %" else add_atr_stops(sig)) for s, sig in base.items() for v in VERSIONS}


# ─── B. Buy & Hold with FTMO rules ─────────────────────────────

def buy_and_hold_challenge(prices: pd.DataFrame, start: pd.Timestamp, months: int = 24) -> dict:
    """Buy $200,000 of the instrument at the open of `start` and hold it.

    Phase 1: passed if the account gains 10% before losing 10% overall or 5% in a day
    (on closing prices).
    Phase 2: new account from the next day, +5% target. Outcome within `months` months.
    """
    deadline = start + pd.DateOffset(months=months)

    def phase(since, target):
        p = prices.loc[since:deadline]
        if len(p) == 0:
            return "not concluded", None
        ratio = p["close"] / p["open"].iloc[0]
        prev = ratio.shift(1).fillna(1.0)
        up = ratio[ratio >= 1 + target]
        # maximum loss 10% and FTMO daily loss 5% (close-to-close, on the $200,000 account)
        down = ratio[(ratio <= 0.90) | (ratio - prev <= -0.05)]
        if len(up) and (not len(down) or up.index[0] < down.index[0]):
            return "passed", up.index[0]
        if len(down):
            return "failed", down.index[0]
        return "not concluded", None

    o1, d1 = phase(start, 0.10)
    if o1 != "passed":
        return {"outcome": o1, "months": np.nan, "phase 1": o1}
    after = prices.index[prices.index > d1]
    if len(after) == 0:
        return {"outcome": "not concluded", "months": np.nan, "phase 1": o1}
    o2, d2 = phase(after[0], 0.05)
    if o2 == "passed":
        return {"outcome": "funded", "months": round((d2 - start).days / 30.44, 1), "phase 1": o1}
    return {"outcome": o2, "months": np.nan, "phase 1": o1}


def challenge_summary(df: pd.DataFrame) -> dict:
    funded = df["outcome"] == "funded"
    p = funded.mean()
    return {"Challenges": len(df),
            "Funded 24 months %": round(p * 100, 1),
            "Funded 12 months %": round((funded & (df["months"] <= 12)).mean() * 100, 1),
            "Failed %": round((df["outcome"] == "failed").mean() * 100, 1),
            "Not concluded %": round((df["outcome"] == "not concluded").mean() * 100, 1),
            "Expected fees per funded account $": round(1_080 / p) if p > 0 else np.inf}


# ─── C. The instrument's market regimes ─────────────────────────

def regimes(prices, start) -> pd.DataFrame:
    p = prices.loc[start:END, "close"]
    g = p.groupby(p.index.year)
    years = pd.DataFrame({"Return %": (g.last() / g.first() - 1) * 100})
    years["Regime"] = np.select([years["Return %"] >= 10, years["Return %"] <= -10],
                                ["bull", "bear"], "sideways")
    return years


def trade_stats(t: pd.DataFrame) -> dict:
    n, k = len(t), int((t["R"] > 0).sum())
    lo, hi = wilson(k, n)
    return {"Trades": n, "Win rate %": round(k / n * 100, 1) if n else np.nan,
            "95% CI": f"{lo * 100:.0f}-{hi * 100:.0f}%" if n else "-",
            "Average R": round(t["R"].mean(), 3) if n else np.nan,
            "Total R": round(t["R"].sum(), 1),
            "p: WR below 43.75%": round(p_at_most(k, n, 0.4375), 4) if n else np.nan,
            "p: WR above break-even": round(p_at_least(k, n, 0.25), 4) if n else np.nan}


def plot_history(prices, start, curves, years, name, path):
    import matplotlib.pyplot as plt
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8), sharex=True, gridspec_kw={"height_ratios": [1, 1.3]})
    p = prices.loc[start:END, "close"]
    ax1.plot(p.index, p.values, color="#555555", linewidth=1.1)
    ax1.set_yscale("log")
    ax1.set_ylabel(name)
    ax1.set_title(f"{name}: price and cumulative R of the strategies (SL 1% / TP 3%, 1R = \\$2,000 of risk)")
    colors = {"Long/Short": "#d62728", "Long Only": "#2ca02c", "Buy the Dip": "#1f77b4"}
    for s, series in curves.items():
        ax2.plot(series.index, series.values, label=s, color=colors[s], linewidth=1.6)
    ax2.axhline(0, color="gray", linewidth=1, linestyle=":")
    ax2.set_ylabel("Cumulative R")
    ax2.legend(loc="upper left")
    for year, r in years.iterrows():
        color = {"bear": "#f4cccc", "bull": "#d9ead3"}.get(r["Regime"])
        if color:
            for ax in (ax1, ax2):
                ax.axvspan(pd.Timestamp(f"{year}-01-01"), pd.Timestamp(f"{year}-12-31"),
                           color=color, alpha=0.6, linewidth=0)
    ax2.text(0.99, 0.02, f"Green: years with {name} >= +10%  |  red: <= -10%",
             transform=ax2.transAxes, ha="right", fontsize=9, color="gray")
    for ax in (ax1, ax2):
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


# ─── Full analysis of one instrument ───────────────────────────

def analyse(name: str, ticker: str, cost: float) -> dict:
    import matplotlib.pyplot as plt

    d = folder(name)
    prices = load_instrument(ticker)
    start = analysis_start(prices)
    print(f"\n### {name} ({ticker}) — data from {prices.index[0].date()}, history from {start.date()}")
    signals = all_signals(prices)
    comp = {"Instrument": name, "History from": str(start.date())}

    # A. Thesis period with FTMO rules
    tab_a, curves = {}, {}
    for (s, v), sig in signals.items():
        cfg = ftmo_config(cost_pct=cost)
        t, eq = run_backtest(sig, cfg)
        m = compute_metrics(t, eq, prices, cfg)
        tab_a[(s, v)] = {k: m[k] for k in ["Trades", "Win rate %", "Break-even win rate %", "Net P&L $",
                                           "Net P&L %", "Profit factor", "Max drawdown %",
                                           "Challenge outcome", "Outcome date"]}
        if v == "fixed %":
            curves[s] = eq
        comp[f"Thesis 2022-26 {s} ({v})"] = m["Challenge outcome"]
    tab_a = pd.DataFrame(tab_a)
    tab_a.to_csv(d / "A_thesis_period_ftmo.csv")
    fig = plot_equity(curves, path=d / "A_equity_thesis_period.png", cfg=ftmo_config(),
                      title=f"{name} — FTMO challenge 06/05/2022-05/05/2026, SL 1% / TP 3%, with costs",
                      threshold_lines=True)
    plt.close(fig)

    # B. Buy & Hold over the thesis period
    first = prices.index[prices.index >= pd.Timestamp(THESIS_START)][0]
    bh = buy_and_hold_challenge(prices, first, months=48)
    change = (prices.loc[:THESIS_END, "close"].iloc[-1] / prices.loc[first, "open"] - 1) * 100
    comp["Thesis 2022-26 Buy & Hold"] = bh["outcome"]
    comp["Instrument change 2022-26 %"] = round(change, 1)

    # C. Full history: by year and by regime
    years = regimes(prices, start)
    cfg_c = Config(initial_capital=200_000.0, daily_loss_limit=UNLIMITED, max_loss=UNLIMITED,
                   profit_target=UNLIMITED, risk_per_trade=RISK, cost_pct=cost,
                   start=str(start.date()), end=END)
    totals, by_regime, by_year, curves_r, real_r = {}, {}, {}, {}, {}
    for (s, v), sig in signals.items():
        t, _ = run_backtest(sig, cfg_c)
        t["R"] = t["pnl"] / RISK
        t["year"] = pd.to_datetime(t["entry_date"]).dt.year
        t["regime"] = t["year"].map(years["Regime"])
        totals[(s, v)] = trade_stats(t)
        for reg, g in t.groupby("regime"):
            by_regime[(s, v, reg)] = trade_stats(g)
        by_year[(s, v)] = t.groupby("year")["R"].sum().round(1)
        real_r[(s, v)] = t["R"].values
        if v == "fixed %":
            curves_r[s] = t.set_index(pd.to_datetime(t["exit_date"]))["R"].cumsum()
        comp[f"WR {s} ({v}) %"] = totals[(s, v)]["Win rate %"]
        comp[f"p above break-even {s} ({v})"] = totals[(s, v)]["p: WR above break-even"]
    pd.DataFrame(totals).to_csv(d / "C_history_totals.csv")
    pd.DataFrame(by_regime).to_csv(d / "C_history_by_regime.csv")
    by_year = pd.DataFrame(by_year).reindex(years.index)
    by_year.insert(0, ("Instrument", "Regime"), years["Regime"])
    by_year.insert(0, ("Instrument", "Return %"), years["Return %"].round(1))
    by_year.to_csv(d / "C_history_by_year_R.csv")
    plot_history(prices, start, curves_r, years, name, d / "C_history.png")

    # D. Monte Carlo (bootstrap of real trades, both phases)
    mc = {}
    for key, r in real_r.items():
        if len(r) >= 10:
            mc[key] = full_challenge(lambda n, m, g, r=r: bootstrap_outcomes(r, n, m, g), Challenge(), 5_000)
    mc = pd.DataFrame(mc)
    mc.to_csv(d / "D_montecarlo_bootstrap.csv")

    # E. Monthly challenges (including Buy & Hold)
    months = pd.period_range(start.to_period("M"), LAST_START, freq="M")
    starts = [prices.index[prices.index >= m.start_time][0] for m in months]
    tab_e = {}
    for (s, v), sig in signals.items():
        tab_e[(s, v)] = challenge_summary(pd.DataFrame([one_challenge(sig, i, cost) for i in starts]))
        comp[f"Funded 24m {s} ({v}) %"] = tab_e[(s, v)]["Funded 24 months %"]
    tab_e[("Buy & Hold", "-")] = challenge_summary(pd.DataFrame([buy_and_hold_challenge(prices, i) for i in starts]))
    comp["Funded 24m Buy & Hold %"] = tab_e[("Buy & Hold", "-")]["Funded 24 months %"]
    tab_e = pd.DataFrame(tab_e)
    tab_e.to_csv(d / "E_monthly_challenges.csv")

    # F. Sensitivity and walk-forward (thesis rule)
    g_ls, t_ls = sma_grid(prices, cfg=cfg_c)
    g_lo, _ = sma_grid(prices, long_only=True, cfg=cfg_c)
    g_exit = exit_grid(prices, cfg_c)
    g_dip, t_dip = dip_grid(prices, cfg_c)
    sens = pd.DataFrame({"SMA long/short": grid_summary(g_ls), "SMA long only": grid_summary(g_lo),
                         "Exits (SMA 14/28)": grid_summary(g_exit), "Buy the Dip": grid_summary(g_dip)},
                        dtype=object)
    sens.to_csv(d / "F_sensitivity.csv")
    fig = plot_sensitivity(g_ls, g_lo, g_exit, g_dip, d / "F_sensitivity.png",
                           subtitle=f"{name} {start.year}-2026")
    plt.close(fig)
    first_test = start.year + 5
    wf_ls, tot_ls = walk_forward(t_ls, (14, 28), lambda c: f"SMA {int(c[0])}/{int(c[1])}", first_test)
    wf_dip, tot_dip = walk_forward(t_dip, (3.0, 20), lambda c: f"dip {c[0]:g}% / {int(c[1])}-day high", first_test)
    wf = pd.DataFrame({"SMA long/short": pd.Series(tot_ls), "Buy the Dip": pd.Series(tot_dip)}, dtype=object)
    wf.to_csv(d / "F_walkforward.csv")
    fig = plot_walk_forward({"SMA crossover long/short": wf_ls, "Buy the Dip": wf_dip},
                            d / "F_walkforward.png", subtitle=f" — {name}")
    plt.close(fig)
    key = "With a significant edge (p < 0.05) %"
    comp["SMA L/S combinations with a significant edge %"] = sens.loc[key, "SMA long/short"]
    comp["Buy the Dip combinations with a significant edge %"] = sens.loc[key, "Buy the Dip"]
    comp["WF Buy the Dip: optimised / thesis parameters / hindsight (R)"] = (
        f"{tot_dip['Walk-forward (out-of-sample)']} / {tot_dip['Thesis parameters']} / {tot_dip['Best with hindsight']}")

    write_report(d, name, ticker, cost, start, tab_a, bh, change, pd.DataFrame(totals), mc, tab_e, sens, wf)
    return comp


def _md(df: pd.DataFrame) -> str:
    """Markdown table, without extra libraries."""
    df = df.copy()
    df.columns = [" ".join(map(str, c)) if isinstance(c, tuple) else str(c) for c in df.columns]
    rows = ["| | " + " | ".join(df.columns) + " |", "|---" * (len(df.columns) + 1) + "|"]
    for idx, r in df.iterrows():
        rows.append(f"| {idx} | " + " | ".join("" if pd.isna(x) else str(x) for x in r.values) + " |")
    return "\n".join(rows)


def write_report(d, name, ticker, cost, start, tab_a, bh, change, totals, mc, tab_e, sens, wf):
    text = f"""# {name} — full analysis

Data: `{ticker}` (Yahoo Finance), daily. History analysed from {start.date()} to {END}.
$2,000 risk per trade (1% of a $200,000 FTMO account), estimated costs {cost * 100:.3f}% per trade.
"fixed %" = SL 1% / TP 3% (thesis rule); "ATR" = SL 1 ATR(14) / TP 3 ATR.
Generated automatically by `src/phase11b_full_analysis.py`.

## A. Thesis period (06/05/2022 - 05/05/2026), FTMO rules

{_md(tab_a)}

![Equity](A_equity_thesis_period.png)

## B. Buy & Hold with FTMO rules ($200,000 of {name} bought on 06/05/2022)

Change of {name} over the period: {change:+.1f}%. Challenge outcome (phase 1 + phase 2): **{bh['outcome']}**.

## C. Full history: all trades (no challenge rules)

{_md(totals)}

![History](C_history.png)

Results by market regime and year by year: `C_history_by_regime.csv`, `C_history_by_year_R.csv`.

## D. Monte Carlo: probability of passing both phases (bootstrap of real trades)

{_md(mc)}

## E. A challenge started every month, outcome within 24 months

{_md(tab_e)}

## F. Parameter sensitivity and walk-forward (thesis rule)

{_md(sens)}

![Sensitivity](F_sensitivity.png)

{_md(wf)}

![Walk-forward](F_walkforward.png)
"""
    (d / "REPORT.md").write_text(text, encoding="utf-8")


def main():
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 60)
    comparison = [analyse(name, ticker, cost) for name, (ticker, cost) in INSTRUMENTS.items()]
    comparison = pd.DataFrame(comparison).set_index("Instrument").T
    comparison.to_csv(RESULTS / "phase11b_comparison.csv")
    print("\n=== COMPARISON ACROSS INSTRUMENTS ===\n")
    print(comparison.to_string())
    print("\nSaved: results/phase11b_comparison.csv and one folder per instrument in results/instruments/ "
          "(with REPORT.md)")


if __name__ == "__main__":
    main()
