"""
metrics.py — Performance metrics and equity curve.

From the trades and equity produced by backtest.py, computes the same metrics that
TradingView shows in its "Performance Summary" and that the thesis reports (ch. 3.2):
P&L, win rate, profit factor, average win/loss, maximum drawdown, break-even win rate,
comparison with Buy & Hold.

The metrics are identical for every strategy, so comparisons are fair.
"""

import pandas as pd

from src.backtest import Config


def max_drawdown(equity: pd.Series) -> tuple[float, float]:
    """Largest drop from a previous peak, in dollars and as a % of the peak.

    Example: if equity rises to $20,100 and then falls to $19,800,
    the drawdown is $300 (1.49% of 20,100).
    """
    peak = equity.cummax()          # highest value reached so far
    dd = equity - peak              # distance below the peak (<= 0)
    dd_pct = dd / peak
    return float(-dd.min()), float(-dd_pct.min() * 100)


def max_consecutive_losses(pnl: pd.Series) -> int:
    """Longest streak of losing trades."""
    longest = current = 0
    for p in pnl:
        current = current + 1 if p <= 0 else 0
        longest = max(longest, current)
    return longest


def compute_metrics(trades: pd.DataFrame, equity: pd.Series, prices: pd.DataFrame,
                    cfg: Config = Config()) -> dict:
    """All metrics for one strategy, as a dictionary."""
    cap = cfg.initial_capital
    pnl = trades["pnl"]
    wins, losses = pnl[pnl > 0], pnl[pnl <= 0]

    # Return of each trade as a % of the entry price (+3% / -1% in theory)
    sign = trades["side"].map({"long": 1, "short": -1})
    ret_pct = sign * (trades["exit_price"] / trades["entry_price"] - 1) * 100

    avg_win = float(wins.mean()) if len(wins) else 0.0
    avg_loss = float(losses.mean()) if len(losses) else 0.0

    # Break-even win rate: the minimum win rate needed not to lose money.
    # With average win = 3 x average loss -> 1 / (1 + 3) = 25%
    breakeven = (abs(avg_loss) / (avg_win + abs(avg_loss)) * 100
                 if avg_win and avg_loss else float("nan"))

    # Equity within the backtest period only
    eq = equity.loc[cfg.start:]
    dd_usd, dd_pct = max_drawdown(eq)

    # Challenge outcome: what happens first, the target or a loss limit? With
    # daily_loss_ends (FTMO) a day closing beyond the daily limit also fails the challenge.
    above = eq[eq >= cap + cfg.profit_target]
    breach = eq <= cap - cfg.max_loss
    if getattr(cfg, "daily_loss_ends", False):
        breach |= eq - eq.shift(1).fillna(cap) <= -cfg.daily_loss_limit
    below = eq[breach]
    if len(above) and (not len(below) or above.index[0] < below.index[0]):
        outcome, outcome_date = "Passed", str(above.index[0].date())
    elif len(below):
        outcome, outcome_date = "Failed", str(below.index[0].date())
    else:
        outcome, outcome_date = "Not concluded", "-"

    # Unconstrained Buy & Hold: 1 ounce bought at the start and held to the end,
    # without prop firm rules (which would close it at the target)
    period = prices.loc[cfg.start:cfg.end]
    bh_usd = float(period["close"].iloc[-1] - period["open"].iloc[0])
    bh_pct = float((period["close"].iloc[-1] / period["open"].iloc[0] - 1) * 100)

    def r(x, n=2):
        return round(float(x), n)

    return {
        "Trades": len(trades),
        "Long / Short": f"{(trades['side'] == 'long').sum()} / {(trades['side'] == 'short').sum()}",
        "Won / Lost": f"{len(wins)} / {len(losses)}",
        "Win rate %": r(len(wins) / len(trades) * 100) if len(trades) else 0,
        "Break-even win rate %": r(breakeven),
        "Net P&L $": r(pnl.sum()),
        "Net P&L %": r(pnl.sum() / cap * 100),
        "Gross profit $": r(wins.sum()),
        "Gross loss $": r(losses.sum()),
        "Profit factor": r(wins.sum() / abs(losses.sum()), 3) if losses.sum() else float("inf"),
        "Average P&L per trade $": r(pnl.mean()),
        "Average win $": r(avg_win),
        "Average win %": r(ret_pct[pnl > 0].mean()) if len(wins) else 0,
        "Average loss $": r(avg_loss),
        "Average loss %": r(ret_pct[pnl <= 0].mean()) if len(losses) else 0,
        "Max consecutive losses": max_consecutive_losses(pnl),
        "Max drawdown $": r(dd_usd),
        "Max drawdown %": r(dd_pct),
        "Long P&L $": r(pnl[trades["side"] == "long"].sum()),
        "Short P&L $": r(pnl[trades["side"] == "short"].sum()),
        "Challenge outcome": outcome,
        "Outcome date": outcome_date,
        "Buy & Hold without prop rules $": r(bh_usd),
        "Buy & Hold without prop rules %": r(bh_pct),
    }


def plot_equity(curves: dict, path=None, cfg: Config = Config(), title: str = None,
                threshold_lines: bool = False):
    """Equity curve of one or more strategies, with the prop firm thresholds.

    threshold_lines=True draws the target and the maximum loss as horizontal lines
    (useful when equity gets close to them, i.e. with risk-based sizing).
    """
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(13, 6))
    colors = ["#d62728", "#2ca02c", "#1f77b4", "#ff7f0e"]
    for (name, eq), color in zip(curves.items(), colors):
        eq = eq.loc[cfg.start:cfg.end]
        ax.plot(eq.index, eq.values, label=name, color=color, linewidth=1.6)

    cap = cfg.initial_capital
    ax.axhline(cap, color="gray", linewidth=1, linestyle=":", label="Initial capital")
    if threshold_lines:
        ax.axhline(cap + cfg.profit_target, color="green", linewidth=1.2, linestyle="--",
                   label="Challenge target (+10%)")
        ax.axhline(cap - cfg.max_loss, color="black", linewidth=1.2, linestyle="--",
                   label="Maximum loss (-10%)")
    ax.set_title(title or "Equity curve — capital over time (1 ounce per trade)")
    ax.set_ylabel("Equity ($)")
    ax.legend(loc="upper left")
    ax.grid(alpha=0.3)

    # With 1 ounce the target (+$2,000) and the maximum loss (-$2,000) are far away
    # from the equity, so they are written instead of drawn
    if not threshold_lines:
        # "\$" instead of "$": two "$" in the same text are read as a formula by matplotlib
        ax.text(0.99, 0.02,
                f"Challenge target: {cap + cfg.profit_target:,.0f} \\$  |  "
                f"Maximum loss: {cap - cfg.max_loss:,.0f} \\$",
                transform=ax.transAxes, ha="right", fontsize=9, color="gray")
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
    return fig


def buy_and_hold_signals(prices: pd.DataFrame, start: str) -> tuple[pd.DataFrame, Config]:
    """Buy & Hold as a fourth "strategy" with the same prop firm rules (1 ounce).

    A single purchase on the first day of the period and no stop loss or take profit
    (they are set out of reach). It exits only at the target, at the maximum loss,
    or at the end of the period.
    """
    bh = prices.copy()
    bh["long_signal"] = False
    bh["short_signal"] = False
    day_before = bh.index[bh.index < pd.Timestamp(start)][-1]
    bh.loc[day_before, "long_signal"] = True   # signal yesterday -> buy at today's open
    cfg = Config(start=str(day_before.date()), stop_loss_pct=0.99, take_profit_pct=100.0)
    return bh, cfg


# ─── QUICK CHECK ──────────────────────────────────────────────
# "python -m src.metrics": backtests the three strategies plus Buy & Hold, prints the
# metrics side by side and saves the equity curve to results/.
if __name__ == "__main__":
    from pathlib import Path

    from src.backtest import run_backtest
    from src.data import load_yahoo
    from src.strategy import add_dip_signals, add_signals

    results_dir = Path(__file__).resolve().parent.parent / "results"
    prices = load_yahoo()

    table, curves = {}, {}
    strategies = {
        "Long/Short": add_signals(prices),
        "Long Only": add_signals(prices, long_only=True),
        "Buy the Dip": add_dip_signals(prices),
    }
    for name, signals in strategies.items():
        trades, equity = run_backtest(signals)
        table[name] = compute_metrics(trades, equity, prices)
        curves[name] = equity

    bh, cfg_bh = buy_and_hold_signals(prices, Config().start)
    trades, equity = run_backtest(bh, cfg_bh)
    table["Buy & Hold"] = compute_metrics(trades, equity, prices)
    curves["Buy & Hold"] = equity
    t = trades.iloc[0]
    print(f"Buy & Hold: bought on {t['entry_date'].date()} at ${t['entry_price']:.2f}, "
          f"sold on {t['exit_date'].date()} at ${t['exit_price']:.2f} ({t['reason']})\n")

    table = pd.DataFrame(table)
    pd.set_option("display.width", 200)   # keep the table on one line in the terminal
    print(table.to_string())

    table.to_csv(results_dir / "metrics.csv")
    plot_equity(curves, path=results_dir / "equity_curve.png")
    print("\nSaved to results/: metrics.csv, equity_curve.png")
