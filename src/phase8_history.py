"""
phase8_history.py — Gold 2005-2026: market regimes and statistical tests.

Thesis limitations addressed (§3.2.3):
- "a single time interval (2022-2026) ... in an overall bullish market phase":
  here 21 years are used, including the 2008 crisis, the 2011-2015 gold bear market
  (about -45%), Covid in 2020 and the 2022 rate hikes;
- "the small number of trades ... does not allow significance tests": over 21 years
  the trades become hundreds and the tests become possible.

SETUP
No single challenge is simulated here (phase 9 does that): the strategies run over the
whole period, without stopping at the target or the maximum loss, to collect as many
trades as possible. Each trade risks $2,000 (Strategy X) and pays costs (0.02%).
Results are in "R", i.e. multiples of the risk: +3R = full take profit, -1R = stop loss.

MARKET REGIMES (simple, verifiable definition)
Each year is classified by gold's return in that year:
bull if >= +10%, bear if <= -10%, sideways otherwise.

STATISTICAL TESTS ON THE WIN RATE
- 95% confidence interval (Wilson method).
- One-sided binomial tests, three questions:
  1. is the true win rate lower than the 43.75% assumed in the thesis?
  2. is it lower than the break-even level (25% with a 1:3 risk/reward)?
  3. is it higher than the break-even level?
  A small p-value (< 0.05) means "yes" with good statistical confidence; a large one
  means the data cannot tell (which does not mean the answer is "no").
"""

from math import exp, lgamma, log, sqrt
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd

from src.backtest import Config, run_backtest
from src.data import load_yahoo
from src.strategy import add_dip_signals, add_signals

RESULTS = Path(__file__).resolve().parent.parent / "results"
START, END = "2005-01-03", "2026-05-05"
RISK = 2_000.0
UNLIMITED = 1e12  # no prop firm rules: the goal is the full series of trades

CFG = Config(initial_capital=200_000.0, daily_loss_limit=UNLIMITED,
             max_loss=UNLIMITED, profit_target=UNLIMITED,
             risk_per_trade=RISK, cost_pct=0.0002, start=START, end=END)


# ─── Statistics (no external libraries, for transparency) ────

def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% confidence interval for a proportion (k successes out of n)."""
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    centre = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    margin = z * sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return centre - margin, centre + margin


def _pmf(i: int, n: int, p: float) -> float:
    """Binomial probability of exactly i successes out of n (computed in log form)."""
    return exp(lgamma(n + 1) - lgamma(i + 1) - lgamma(n - i + 1) + i * log(p) + (n - i) * log(1 - p))


def p_at_most(k: int, n: int, p: float) -> float:
    """P(successes <= k) if the true win rate were p. Small = the true win rate is lower than p."""
    return min(1.0, sum(_pmf(i, n, p) for i in range(0, k + 1)))


def p_at_least(k: int, n: int, p: float) -> float:
    """P(successes >= k) if the true win rate were p. Small = the true win rate is higher than p."""
    return min(1.0, sum(_pmf(i, n, p) for i in range(k, n + 1)))


# ─── Analysis ────────────────────────────────────────────────

def regime_by_year(prices: pd.DataFrame) -> pd.DataFrame:
    closes = prices["close"].loc[START:END].groupby(prices.loc[START:END].index.year)
    years = pd.DataFrame({"Gold start": closes.first(), "Gold end": closes.last()})
    years["Gold return %"] = (years["Gold end"] / years["Gold start"] - 1) * 100
    years["Regime"] = np.select([years["Gold return %"] >= 10, years["Gold return %"] <= -10],
                                ["bull", "bear"], "sideways")
    return years


def trade_stats(trades: pd.DataFrame, tp_r: float = 3.0) -> dict:
    """Win rate, average R, confidence interval and binomial tests."""
    n = len(trades)
    k = int((trades["R"] > 0).sum())
    lo, hi = wilson(k, n)
    breakeven = 1 / (1 + tp_r)
    return {
        "Trades": n,
        "Won": k,
        "Win rate %": round(k / n * 100, 2) if n else np.nan,
        "Win rate 95% CI": f"{lo * 100:.1f}% - {hi * 100:.1f}%" if n else "-",
        "Average R per trade": round(trades["R"].mean(), 3) if n else np.nan,
        "Total R": round(trades["R"].sum(), 1),
        # small p (< 0.05) = statistically significant difference
        "p: WR below thesis 43.75%": round(p_at_most(k, n, 0.4375), 4) if n else np.nan,
        f"p: WR below break-even ({breakeven:.0%})": round(p_at_most(k, n, breakeven), 4) if n else np.nan,
        f"p: WR above break-even ({breakeven:.0%})": round(p_at_least(k, n, breakeven), 4) if n else np.nan,
    }


def plot_history(prices: pd.DataFrame, curves: dict, years: pd.DataFrame, path):
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8), sharex=True,
                                   gridspec_kw={"height_ratios": [1, 1.3]})
    p = prices.loc[START:END, "close"]
    ax1.plot(p.index, p.values, color="#b8860b", linewidth=1.2)
    ax1.set_ylabel("Gold (USD/oz)")
    ax1.set_yscale("log")
    ax1.set_title("Gold 2005-2026 and cumulative result of the strategies (in R, 1R = \\$2,000 of risk)")

    colors = {"Long/Short": "#d62728", "Long Only": "#2ca02c", "Buy the Dip": "#1f77b4"}
    for name, series in curves.items():
        ax2.plot(series.index, series.values, label=name, color=colors[name], linewidth=1.6)
    ax2.axhline(0, color="gray", linewidth=1, linestyle=":")
    ax2.set_ylabel("Cumulative R")
    ax2.legend(loc="upper left")

    # Bear years shaded red, bull years green, on both panels
    for year, r in years.iterrows():
        color = {"bear": "#f4cccc", "bull": "#d9ead3"}.get(r["Regime"])
        if color:
            for ax in (ax1, ax2):
                ax.axvspan(pd.Timestamp(f"{year}-01-01"), pd.Timestamp(f"{year}-12-31"),
                           color=color, alpha=0.6, linewidth=0)
    ax2.text(0.99, 0.02, "Green: years with gold >= +10%  |  red: gold <= -10%",
             transform=ax2.transAxes, ha="right", fontsize=9, color="gray")
    for ax in (ax1, ax2):
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    return fig


def main():
    RESULTS.mkdir(exist_ok=True)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)

    # Data from 2004: the SMA 200 needs about a year of history before 2005
    prices = load_yahoo(start="2004-01-01", end="2026-06-01")
    years = regime_by_year(prices)

    strategies = {
        "Long/Short": add_signals(prices),
        "Long Only": add_signals(prices, long_only=True),
        "Buy the Dip": add_dip_signals(prices),
    }

    totals, by_year, by_regime, curves = {}, {}, {}, {}
    for name, signals in strategies.items():
        trades, _ = run_backtest(signals, CFG)
        trades["R"] = trades["pnl"] / RISK
        trades["year"] = pd.to_datetime(trades["entry_date"]).dt.year
        trades["regime"] = trades["year"].map(years["Regime"])
        slug = name.lower().replace("/", "_").replace(" ", "_")
        trades.to_csv(RESULTS / f"phase8_trades_{slug}.csv", index=False)

        totals[name] = trade_stats(trades)
        for regime, group in trades.groupby("regime"):
            by_regime[(name, regime)] = trade_stats(group)
        g = trades.groupby("year")
        by_year[(name, "Trades")] = g.size()
        by_year[(name, "Win rate %")] = (g["R"].apply(lambda r: (r > 0).mean() * 100)).round(1)
        by_year[(name, "R")] = g["R"].sum().round(1)
        curves[name] = trades.set_index(pd.to_datetime(trades["exit_date"]))["R"].cumsum()

    totals = pd.DataFrame(totals)
    by_regime = pd.DataFrame(by_regime)
    by_year = pd.DataFrame(by_year).reindex(years.index)
    by_year.insert(0, ("Gold", "Regime"), years["Regime"])
    by_year.insert(0, ("Gold", "Return %"), years["Gold return %"].round(1))

    totals.to_csv(RESULTS / "phase8_stat_tests.csv")
    by_regime.to_csv(RESULTS / "phase8_by_regime.csv")
    by_year.to_csv(RESULTS / "phase8_by_year.csv")
    plot_history(prices, curves, years, RESULTS / "phase8_gold_history.png")

    print(f"=== GOLD {START[:4]}-{END[:4]} — STRATEGY X (1:3), $2,000 RISK, WITH COSTS ===\n")
    print(totals.to_string())
    print("\n=== BY MARKET REGIME ===\n")
    print(by_regime.loc[["Trades", "Win rate %", "Average R per trade", "Total R"]].to_string())
    print("\n=== YEAR BY YEAR ===\n")
    print(by_year.to_string())
    print("\nSaved to results/: phase8_stat_tests.csv, phase8_by_regime.csv, "
          "phase8_by_year.csv, phase8_gold_history.png, phase8_trades_*.csv")


if __name__ == "__main__":
    main()
