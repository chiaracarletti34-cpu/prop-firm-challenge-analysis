"""
phase11_instruments.py — The same analyses on other instruments.

Thesis limitation addressed (§3.2.3): "the analysis is limited to a single underlying
(XAU/USD) ... The same framework could be extended to other instruments and contexts,
currency pairs, equity indices, cryptocurrencies".

INSTRUMENTS (the most traded in prop firms, with different behaviours):
gold, EUR/USD, GBP/USD, S&P 500, DAX, Brent crude, Bitcoin.
Daily data from Yahoo Finance, from 2005 or the earliest available date.

TWO VERSIONS OF EACH STRATEGY
1. "fixed %": SL 1% / TP 3%, the thesis rule, identical for all instruments.
2. "ATR": SL = 1 x ATR(14), TP = 3 x ATR, i.e. stop and target adapted to how much
   each instrument moves (see add_atr_stops in strategy.py).
If the conclusions hold in both versions, they do not depend on this choice.

FOR EACH COMBINATION
- all trades over the whole period (as in phase 8): win rate, average R, tests;
- an FTMO challenge started every month (as in phase 9): % of traders funded within
  24 months.

TRANSACTION COSTS (estimates, round trip, as a % of position value):
typical CFD broker spreads, higher where the market is less liquid.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd

from src.backtest import Config, run_backtest
from src.data import load_yahoo
from src.phase8_history import CFG, RISK, p_at_least, p_at_most
from src.phase9_rolling import one_challenge
from src.strategy import add_atr_stops, add_dip_signals, add_signals

RESULTS = Path(__file__).resolve().parent.parent / "results"
END = "2026-05-05"
LAST_CHALLENGE_START = "2024-05"

# name: (Yahoo ticker, round-trip cost)
INSTRUMENTS = {
    "Gold": ("GC=F", 0.0002),
    "EUR/USD": ("EURUSD=X", 0.0001),
    "GBP/USD": ("GBPUSD=X", 0.00015),
    "S&P 500": ("^GSPC", 0.0002),
    "DAX": ("^GDAXI", 0.0002),
    "Brent": ("BZ=F", 0.0005),
    "Bitcoin": ("BTC-USD", 0.001),
}
STRATEGY_NAMES = ["Long/Short", "Long Only", "Buy the Dip"]


def load_instrument(ticker: str) -> pd.DataFrame:
    """Download prices and fix inconsistent candles (common in Yahoo forex data):
    the high cannot be below the open/close, the low cannot be above them.
    Days with no movement at all (open = high = low = close) are removed."""
    df = load_yahoo(ticker=ticker, start="2004-01-01", end="2026-06-01")
    df["high"] = df[["open", "high", "close"]].max(axis=1)
    df["low"] = df[["open", "low", "close"]].min(axis=1)
    flat = (df["high"] == df["low"])
    return df[~flat & (df["close"] > 0)]


def analysis_start(prices: pd.DataFrame) -> pd.Timestamp:
    """2005, or one year after the first data point (the SMA 200 needs history)."""
    start = max(pd.Timestamp("2005-01-03"), prices.index[0] + pd.DateOffset(years=1))
    return prices.index[prices.index >= start][0]


def strategy_signals(prices: pd.DataFrame) -> dict:
    return {"Long/Short": add_signals(prices),
            "Long Only": add_signals(prices, long_only=True),
            "Buy the Dip": add_dip_signals(prices)}


def trade_stats(trades: pd.DataFrame) -> dict:
    n, k = len(trades), int((trades["R"] > 0).sum())
    return {"Trades": n,
            "Win rate %": round(k / n * 100, 1) if n else np.nan,
            "Average R": round(trades["R"].mean(), 3) if n else np.nan,
            "p: WR below 43.75%": round(p_at_most(k, n, 0.4375), 4) if n else np.nan,
            "p: WR above break-even 25%": round(p_at_least(k, n, 0.25), 4) if n else np.nan}


def monthly_challenges(signals: pd.DataFrame, first: pd.Timestamp, cost: float) -> dict:
    months = pd.period_range(first.to_period("M"), LAST_CHALLENGE_START, freq="M")
    starts = [signals.index[signals.index >= m.start_time][0] for m in months]
    outcomes = pd.DataFrame([one_challenge(signals, d, cost) for d in starts])
    funded = outcomes["outcome"] == "funded"
    p = funded.mean()
    return {"Challenges": len(outcomes),
            "Funded 24 months %": round(p * 100, 1),
            "Failed %": round((outcomes["outcome"] == "failed").mean() * 100, 1),
            "Not concluded %": round((outcomes["outcome"] == "not concluded").mean() * 100, 1),
            "Expected fees per funded account $": round(1_080 / p) if p > 0 else np.inf}


def plot_summary(table: pd.DataFrame, path):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(14, 9))
    panels = [("Average R", "fixed %", "Average R per trade — SL 1% / TP 3%"),
              ("Average R", "ATR", "Average R per trade — SL 1 ATR / TP 3 ATR"),
              ("Funded 24 months %", "fixed %", "% of challenges funded within 24 months — SL 1% / TP 3%"),
              ("Funded 24 months %", "ATR", "% of challenges funded within 24 months — SL/TP ATR")]
    for ax, (metric, version, title) in zip(axes.flat, panels):
        tab = table.xs(version, level="Version")[metric].unstack("Strategy")
        tab = tab[STRATEGY_NAMES].reindex(list(INSTRUMENTS))
        if metric == "Average R":
            lim = 0.4
            im = ax.imshow(tab.values, cmap="RdYlGn", vmin=-lim, vmax=lim, aspect="auto")
            fmt = "{:+.2f}"
        else:
            im = ax.imshow(tab.values, cmap="RdYlGn", vmin=0, vmax=100, aspect="auto")
            fmt = "{:.0f}%"
        ax.set_xticks(range(tab.shape[1]), tab.columns)
        ax.set_yticks(range(tab.shape[0]), tab.index)
        ax.set_title(title, fontsize=10)
        for i in range(tab.shape[0]):
            for j in range(tab.shape[1]):
                v = tab.values[i, j]
                if not np.isnan(v):
                    ax.text(j, i, fmt.format(v), ha="center", va="center", fontsize=9)
        fig.colorbar(im, ax=ax, shrink=0.8)
    fig.suptitle("Thesis strategies on 7 instruments (from 2005 or the earliest date), "
                 "\\$2,000 risk per trade, with costs")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    return fig


def main():
    RESULTS.mkdir(exist_ok=True)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 100)

    rows = {}
    for name, (ticker, cost) in INSTRUMENTS.items():
        prices = load_instrument(ticker)
        start = analysis_start(prices)
        print(f"{name} ({ticker}): data from {prices.index[0].date()}, analysis from {start.date()} ...")

        for strategy, signals in strategy_signals(prices).items():
            for version, s in [("fixed %", signals), ("ATR", add_atr_stops(signals))]:
                cfg = Config(**{**CFG.__dict__, "cost_pct": cost, "start": str(start.date()), "end": END})
                trades, _ = run_backtest(s, cfg)
                trades["R"] = trades["pnl"] / RISK
                rows[(name, strategy, version)] = {"From": str(start.date()), **trade_stats(trades),
                                                   **monthly_challenges(s, start, cost)}

    table = pd.DataFrame(rows).T
    table.index.names = ["Instrument", "Strategy", "Version"]
    for col in table.columns.drop("From"):
        table[col] = pd.to_numeric(table[col])
    table.to_csv(RESULTS / "phase11_instruments.csv")
    plot_summary(table, RESULTS / "phase11_instruments.png")

    print("\n=== 7 INSTRUMENTS x 3 STRATEGIES x 2 VERSIONS ($2,000 risk, with costs) ===\n")
    print(table.to_string())
    print("\nSaved to results/: phase11_instruments.csv, phase11_instruments.png")


if __name__ == "__main__":
    main()
