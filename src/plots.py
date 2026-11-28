"""
plots.py — Trade chart for each strategy.

For each strategy: the price, the indicators used for entries (SMA 14/28, or SMA 200)
and every trade: a triangle at the entry, a dot at the exit, green if profitable,
red if losing.
"""

import pandas as pd

from src.strategy import THESIS_END, THESIS_START


def plot_trades(signals: pd.DataFrame, trades: pd.DataFrame, title: str, path=None,
                start: str = THESIS_START, end: str = THESIS_END):
    import matplotlib.pyplot as plt

    d = signals.loc[start:end]
    fig, ax = plt.subplots(figsize=(14, 6.5))
    ax.plot(d.index, d["close"], color="#9aa0a6", linewidth=1, label="Close")

    # Indicators: depend on the strategy
    if "sma_fast" in d:
        ax.plot(d.index, d["sma_fast"], color="orange", linewidth=1.2, label="SMA 14")
        ax.plot(d.index, d["sma_slow"], color="#1f77b4", linewidth=1.2, label="SMA 28")
    if "sma_trend" in d:
        ax.plot(d.index, d["sma_trend"], color="#9467bd", linewidth=1.5, label="SMA 200 (trend filter)")

    for _, t in trades.iterrows():
        color = "#2ca02c" if t["pnl"] > 0 else "#d62728"
        marker = "^" if t["side"] == "long" else "v"
        ax.scatter(t["entry_date"], t["entry_price"], marker=marker, s=45, color=color, zorder=3)
        ax.scatter(t["exit_date"], t["exit_price"], marker="o", s=18, color=color, zorder=3)
        ax.plot([t["entry_date"], t["exit_date"]], [t["entry_price"], t["exit_price"]],
                color=color, linewidth=1, alpha=0.7)

    # Legend entries for the trades
    ax.scatter([], [], marker="^", color="#2ca02c", label="Winning trade (▲ long, ▼ short)")
    ax.scatter([], [], marker="^", color="#d62728", label="Losing trade")

    won = (trades["pnl"] > 0).sum()
    ax.set_title(f"{title} — {len(trades)} trades, {won} won "
                 f"({won / len(trades):.1%}), P&L {trades['pnl'].sum():+,.2f} \\$")
    ax.set_ylabel("USD per ounce")
    ax.legend(loc="upper left", fontsize=9)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
    return fig
