"""
phase9_rolling.py — Rolling challenges: a new challenge every month, 2005-2024.

QUESTION: if a trader had started the FTMO challenge in any month of the last
20 years with these strategies, would they have passed?

Difference from the Monte Carlo (phase 5): trades are not shuffled at random here;
the REAL price sequence is used. Each challenge sees the market exactly as it unfolded
from that month on, with its good and bad periods.

RULES (FTMO 2-Step, $200,000 account, thesis Table 7):
- Phase 1 (Challenge): target +10%, maximum loss -10%, daily loss -5% (a day closing
  $10,000 or more below the previous close fails the challenge)
- Phase 2 (Verification): starts the day after phase 1 is passed, on a new account,
  with a +5% target
- "Funded" = both phases passed
- $2,000 risk per trade (Strategy X, SL 1% / TP 3%), 0.02% costs
- Time limit: 24 months from the start (FTMO has no time limit, but a real trader
  rarely waits longer). If no rule is hit within 24 months, the challenge is
  "not concluded".

NOTE: challenges starting in neighbouring months overlap almost entirely, so they are
NOT 230 independent experiments. Read the result as "in what share of historical
moments it would have worked", not as a precise statistical probability.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd

from src.backtest import ftmo_config, run_backtest
from src.data import load_yahoo
from src.strategy import add_dip_signals, add_signals

RESULTS = Path(__file__).resolve().parent.parent / "results"
FIRST_MONTH, LAST_MONTH = "2005-01", "2024-05"   # the last 24-month window ends in May 2026
MAX_MONTHS = 24
COST = 0.0002
FEE = 1_080.0


def outcome(equity: pd.Series, cap: float, target: float, max_loss: float,
            daily_loss: float = 10_000.0):
    """What happens first: target, maximum loss or daily loss? Returns (outcome, date).

    The daily loss is a breach of the rules, as at FTMO: a day that closes `daily_loss`
    or more below the previous close ends the challenge (the backtest engine only stops
    trading for the rest of that day)."""
    above = equity[equity >= cap + target]
    prev = equity.shift(1).fillna(cap)
    below = equity[(equity <= cap - max_loss) | (equity - prev <= -daily_loss)]
    if len(above) and (not len(below) or above.index[0] < below.index[0]):
        return "passed", above.index[0]
    if len(below):
        return "failed", below.index[0]
    return "not concluded", None


def one_challenge(signals: pd.DataFrame, start: pd.Timestamp, cost: float = COST) -> dict:
    """Phase 1 and, if passed, phase 2, starting on `start` (cost = transaction costs)."""
    deadline = start + pd.DateOffset(months=MAX_MONTHS)
    day_before = signals.index[signals.index < start][-1]

    # Phase 1: +10% target. Only the window needed is passed to the engine (faster).
    cfg1 = ftmo_config(cost_pct=cost, start=str(start.date()), end=str(deadline.date()))
    window = signals.loc[day_before: deadline + pd.Timedelta(days=10)]
    _, eq1 = run_backtest(window, cfg1)
    eq1 = eq1.loc[start:deadline]
    o1, d1 = outcome(eq1, cfg1.initial_capital, cfg1.profit_target, cfg1.max_loss,
                     cfg1.daily_loss_limit)

    row = {"start": start.date(), "phase 1": o1, "phase 1 date": d1.date() if d1 is not None else None,
           "phase 2": "-", "phase 2 date": None, "outcome": o1 if o1 != "passed" else None, "months": np.nan}

    if o1 == "passed":
        # Phase 2: new account from the next trading day, +5% target, same deadline
        after = signals.index[signals.index > d1]
        if len(after) == 0 or after[0] > deadline:
            row.update({"phase 2": "not concluded", "outcome": "not concluded"})
            return row
        start2 = after[0]
        cfg2 = ftmo_config(cost_pct=cost, profit_target=10_000.0,
                           start=str(start2.date()), end=str(deadline.date()))
        window2 = signals.loc[d1: deadline + pd.Timedelta(days=10)]
        _, eq2 = run_backtest(window2, cfg2)
        eq2 = eq2.loc[start2:deadline]
        o2, d2 = outcome(eq2, cfg2.initial_capital, cfg2.profit_target, cfg2.max_loss,
                         cfg2.daily_loss_limit)
        row.update({"phase 2": o2, "phase 2 date": d2.date() if d2 is not None else None})
        if o2 == "passed":
            row.update({"outcome": "funded", "months": round((d2 - start).days / 30.44, 1)})
        else:
            row["outcome"] = "failed" if o2 == "failed" else "not concluded"
    return row


def summarise(df: pd.DataFrame) -> dict:
    n = len(df)
    funded = df["outcome"] == "funded"
    p = funded.mean()
    return {
        "Challenges simulated": n,
        "Funded within 24 months %": round(p * 100, 1),
        "  of which within 12 months %": round((funded & (df["months"] <= 12)).mean() * 100, 1),
        "Failed %": round((df["outcome"] == "failed").mean() * 100, 1),
        "Not concluded %": round((df["outcome"] == "not concluded").mean() * 100, 1),
        "Phase 1 passed %": round((df["phase 1"] == "passed").mean() * 100, 1),
        "Median months to funded": df.loc[funded, "months"].median(),
        "Expected attempts": round(1 / p, 1) if p > 0 else float("inf"),
        "Expected fees per funded account $": round(FEE / p) if p > 0 else float("inf"),
    }


def plot_rolling(prices: pd.DataFrame, results: dict, path):
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 6.5), sharex=True,
                                   gridspec_kw={"height_ratios": [1.2, 1]})
    p = prices.loc[f"{FIRST_MONTH}-01":, "close"]
    ax1.plot(p.index, p.values, color="#b8860b", linewidth=1.2)
    ax1.set_yscale("log")
    ax1.set_ylabel("Gold (USD/oz)")
    ax1.set_title("FTMO challenge started every month, 2005-2024: outcome within 24 months "
                  "(Strategy X, \\$2,000 risk)")
    ax1.grid(alpha=0.3)

    colors = {"funded": "#2ca02c", "failed": "#d62728", "not concluded": "#bdbdbd"}
    names = list(results)
    for y, name in enumerate(names):
        df = results[name]
        dates = pd.to_datetime(df["start"])
        ax2.scatter(dates, [y] * len(df), c=df["outcome"].map(colors), marker="s", s=22)
    ax2.set_yticks(range(len(names)))
    ax2.set_yticklabels(names)
    ax2.set_ylim(-0.6, len(names) - 0.4)
    ax2.set_xlabel("Challenge start month")
    for label, color in colors.items():
        ax2.scatter([], [], c=color, marker="s", s=40, label=label)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, frameon=False)
    ax2.grid(alpha=0.3, axis="x")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    return fig


def main():
    RESULTS.mkdir(exist_ok=True)
    pd.set_option("display.width", 250)
    prices = load_yahoo(start="2004-01-01", end="2026-06-01")

    strategies = {
        "Long/Short": add_signals(prices),
        "Long Only": add_signals(prices, long_only=True),
        "Buy the Dip": add_dip_signals(prices),
    }
    # First trading day of each month
    months = pd.period_range(FIRST_MONTH, LAST_MONTH, freq="M")
    starts = [prices.index[prices.index >= m.start_time][0] for m in months]

    results, table = {}, {}
    for name, signals in strategies.items():
        print(f"{name}: simulating {len(starts)} challenges...")
        df = pd.DataFrame([one_challenge(signals, d) for d in starts])
        slug = name.lower().replace("/", "_").replace(" ", "_")
        df.to_csv(RESULTS / f"phase9_challenges_{slug}.csv", index=False)
        results[name] = df
        table[name] = summarise(df)

    # By start period: do the results change over time?
    by_period = {}
    for name, df in results.items():
        years = pd.to_datetime(df["start"]).dt.year
        for label, mask in [("2005-2010", years <= 2010), ("2011-2016", (years >= 2011) & (years <= 2016)),
                            ("2017-2024", years >= 2017)]:
            by_period[(name, label)] = (df.loc[mask, "outcome"] == "funded").mean() * 100
    by_period = pd.Series(by_period).round(1).unstack().reindex(list(strategies))

    table = pd.DataFrame(table)
    table.to_csv(RESULTS / "phase9_summary.csv")
    by_period.to_csv(RESULTS / "phase9_by_period.csv")
    plot_rolling(prices, results, RESULTS / "phase9_rolling.png")

    print("\n=== FTMO CHALLENGE STARTED EVERY MONTH (2005-2024), OUTCOME WITHIN 24 MONTHS ===\n")
    print(table.to_string())
    print("\n=== % FUNDED BY START PERIOD ===\n")
    print(by_period.to_string())
    print("\nSaved to results/: phase9_summary.csv, phase9_by_period.csv, phase9_rolling.png, "
          "phase9_challenges_*.csv")


if __name__ == "__main__":
    main()
