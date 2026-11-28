"""
montecarlo.py — Monte Carlo simulation of the FTMO challenge (thesis, ch. 3.1).

QUESTION: given a win rate and a risk/reward ratio, what is the probability of
passing the challenge?

HOW IT WORKS:
thousands of challenges are simulated. In each one the trader opens one trade after
another; each trade wins with probability = win rate (like tossing a loaded coin).
The challenge ends when:
- the account reaches the profit target   -> PASSED
- the account loses 10%                   -> FAILED
- the maximum number of trades is reached -> NOT CONCLUDED (FTMO has no time limit,
  but a limit is needed to end the simulation)
Probability of success = passed challenges / simulated challenges.

Thesis parameters (Tables 7 and 8): $200,000 account, 1% risk per trade ($2,000),
target +10% (phase 1, Challenge) and +5% (phase 2, Verification), maximum loss 10%,
fee $1,080. The 5% daily limit is not simulated: with one trade a day and 1% risk it
can never be hit.

Three uses:
1. Thesis strategies X and Y (ASSUMED win rates: 43.75% and 55%)
2. Strategy X with the REAL win rates from the backtests
3. Bootstrap: instead of win/lose, the real results of the backtest trades are drawn
   at random, rescaled to a $2,000 risk per trade
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class Challenge:
    account: float = 200_000.0
    risk_pct: float = 0.01         # 1% of the account per trade
    target_pct: float = 0.10       # phase 1: +10% (phase 2: +5%)
    max_loss_pct: float = 0.10     # -10%
    max_trades: int = 1_000
    fee: float = 1_080.0


def simulate(outcomes_r: np.ndarray, ch: Challenge = Challenge(), compounding: bool = False) -> dict:
    """Simulate challenges from a matrix of trade outcomes in R multiples.

    outcomes_r: matrix (n_simulations x max_trades). Each cell is a trade result in
    "R", i.e. in multiples of the risk: +3 = take profit with 1:3, -1 = stop loss.
    This way the same function works for every strategy.

    compounding=False: fixed risk = 1% of the initial account ($2,000)
    compounding=True : risk = 1% of the current account (grows and shrinks with it)
    """
    if compounding:
        # Each trade multiplies the account by (1 + 1% x R)
        account = ch.account * np.cumprod(1 + ch.risk_pct * outcomes_r, axis=1)
    else:
        account = ch.account + np.cumsum(ch.risk_pct * ch.account * outcomes_r, axis=1)

    target = ch.account * (1 + ch.target_pct)
    limit = ch.account * (1 - ch.max_loss_pct)
    n_trades = outcomes_r.shape[1]

    # First trade at which the target / maximum loss is reached (n_trades = never)
    hits_target = account >= target
    hits_limit = account <= limit
    first_target = np.where(hits_target.any(axis=1), hits_target.argmax(axis=1), n_trades)
    first_limit = np.where(hits_limit.any(axis=1), hits_limit.argmax(axis=1), n_trades)

    passed = first_target < first_limit
    failed = first_limit < first_target
    p = float(passed.mean())

    return {
        "P(passed) %": round(p * 100, 2),
        "P(failed) %": round(float(failed.mean()) * 100, 2),
        "P(not concluded) %": round(float((~passed & ~failed).mean()) * 100, 2),
        "Average trades to pass": round(float((first_target[passed] + 1).mean()), 1) if passed.any() else np.nan,
        "Expected attempts": round(1 / p, 1) if p > 0 else float("inf"),
        "Expected fee cost $": round(ch.fee / p) if p > 0 else float("inf"),
    }


def bernoulli_outcomes(win_rate: float, rr: float, n_sim: int, max_trades: int, rng) -> np.ndarray:
    """Trades that win +RR with probability win_rate and otherwise lose -1."""
    wins = rng.random((n_sim, max_trades)) < win_rate
    return np.where(wins, rr, -1.0)


def bootstrap_outcomes(real_r: np.ndarray, n_sim: int, max_trades: int, rng) -> np.ndarray:
    """Draw the real backtest trade results at random (with replacement)."""
    return rng.choice(real_r, size=(n_sim, max_trades), replace=True)


def full_challenge(outcomes_fn, ch: Challenge = Challenge(), n_sim: int = 10_000,
                   seed: int = 42, compounding: bool = False) -> dict:
    """Phase 1 (Challenge, +10%) and phase 2 (Verification, +5%), both to be passed.

    Each phase starts from a new account, so they are independent:
    P(both) = P(phase 1) x P(phase 2).
    """
    rng = np.random.default_rng(seed)
    f1 = simulate(outcomes_fn(n_sim, ch.max_trades, rng), ch, compounding)
    ch2 = Challenge(**{**ch.__dict__, "target_pct": 0.05})
    f2 = simulate(outcomes_fn(n_sim, ch.max_trades, rng), ch2, compounding)
    p = f1["P(passed) %"] / 100 * f2["P(passed) %"] / 100
    return {
        "P(phase 1) %": f1["P(passed) %"],
        "P(phase 2) %": f2["P(passed) %"],
        "P(both) %": round(p * 100, 2),
        "Average trades phase 1": f1["Average trades to pass"],
        "Expected attempts": round(1 / p, 1) if p > 0 else float("inf"),
        "Expected fee cost $": round(ch.fee / p) if p > 0 else float("inf"),
    }


def probability_grid(win_rates, rrs, ch: Challenge = Challenge(), n_sim: int = 4_000,
                     seed: int = 42) -> pd.DataFrame:
    """Probability of passing phase 1 for each win rate x risk/reward combination."""
    rng = np.random.default_rng(seed)
    rows = {}
    for rr in rrs:
        rows[rr] = [simulate(bernoulli_outcomes(w, rr, n_sim, ch.max_trades, rng), ch)["P(passed) %"]
                    for w in win_rates]
    return pd.DataFrame(rows, index=[round(w * 100) for w in win_rates]).T


def plot_heatmap(grid: pd.DataFrame, points: dict = None, path=None):
    """Heatmap of the probability of passing phase 1, with the break-even line."""
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(12, 5.5))
    wr = grid.columns.values
    rr = grid.index.values
    im = ax.pcolormesh(wr, rr, grid.values, cmap="RdYlGn", vmin=0, vmax=100, shading="nearest")
    fig.colorbar(im, ax=ax, label="Probability of passing phase 1 (%)")

    # Break-even line: win rate = 1 / (1 + RR). To its left, the strategy loses on average.
    rr_fine = np.linspace(rr.min(), rr.max(), 100)
    ax.plot(100 / (1 + rr_fine), rr_fine, "k--", linewidth=1.5, label="Break-even (expected value = 0)")

    # Labels alternate above/below the point so they do not overlap
    for i, (name, (w, r)) in enumerate((points or {}).items()):
        ax.scatter(w, r, s=90, color="black", zorder=3)
        ax.annotate(name, (w, r), textcoords="offset points",
                    xytext=(6, 9) if i % 2 == 0 else (6, -16), fontsize=9,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.75))

    ax.set_xlabel("Win rate (%)")
    ax.set_ylabel("Risk/reward ratio (1:x)")
    ax.set_title("Probability of passing the FTMO challenge (phase 1, +10%) — 1% risk per trade")
    ax.legend(loc="upper right")
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
    return fig


def real_trades_r(trades: pd.DataFrame, stop_loss_pct: float) -> dict:
    """Win rate and R multiples of real trades (1 ounce): R = P&L / dollar risk."""
    risk = trades["entry_price"] * stop_loss_pct * trades["qty"]
    return {"win_rate": (trades["pnl"] > 0).mean(), "R": (trades["pnl"] / risk).values}


# ─── QUICK CHECK ──────────────────────────────────────────────
# "python -m src.montecarlo": thesis scenarios, real win rates, bootstrap of real
# trades, heatmap in results/.
if __name__ == "__main__":
    from pathlib import Path

    from src.backtest import Config, run_backtest
    from src.data import load_yahoo
    from src.strategy import add_dip_signals, add_signals

    results_dir = Path(__file__).resolve().parent.parent / "results"
    ch = Challenge()
    N = 10_000

    # 1) Real backtests: win rates and results in R multiples
    prices = load_yahoo()
    strategies = {
        "Long/Short": add_signals(prices),
        "Long Only": add_signals(prices, long_only=True),
        "Buy the Dip": add_dip_signals(prices),
    }
    real = {}
    for name, signals in strategies.items():
        t, _ = run_backtest(signals)
        real[name] = real_trades_r(t, Config().stop_loss_pct)

    # 2) Scenarios
    scenarios = {
        "Thesis Strategy X (WR 43.75%, 1:3)": lambda n, m, g: bernoulli_outcomes(0.4375, 3, n, m, g),
        "Thesis Strategy Y (WR 55%, 1:1)": lambda n, m, g: bernoulli_outcomes(0.55, 1, n, m, g),
    }
    for name, d in real.items():
        wr = d["win_rate"]
        scenarios[f"{name}: real WR {wr:.1%}, 1:3"] = (lambda w: lambda n, m, g: bernoulli_outcomes(w, 3, n, m, g))(wr)
    for name, d in real.items():
        scenarios[f"{name}: bootstrap of real trades"] = (lambda r: lambda n, m, g: bootstrap_outcomes(r, n, m, g))(d["R"])

    results = pd.DataFrame({name: full_challenge(fn, ch, N) for name, fn in scenarios.items()}).T
    pd.set_option("display.width", 200)
    print(results.to_string())
    results.to_csv(results_dir / "montecarlo_scenarios.csv")

    # 3) Win rate x risk/reward heatmap
    win_rates = np.arange(0.15, 0.61, 0.025)
    rrs = [1, 1.5, 2, 2.5, 3, 3.5, 4]
    grid = probability_grid(win_rates, rrs, ch)
    points = {"Thesis X": (43.75, 3), "Thesis Y": (55, 1)}
    for name, d in real.items():
        points[name] = (d["win_rate"] * 100, 3)
    plot_heatmap(grid, points, path=results_dir / "montecarlo_heatmap.png")
    print("\nSaved to results/: montecarlo_scenarios.csv, montecarlo_heatmap.png")
