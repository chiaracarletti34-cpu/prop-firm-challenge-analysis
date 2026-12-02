"""
phase9b_mc_vs_real.py — Why the Monte Carlo (86%) and the rolling challenges (52%) differ.

The two numbers answer different questions:
- Monte Carlo (section 2): the 136 Buy the Dip trades of the thesis period (May 2022 -
  May 2026) are drawn at random, with no time limit (up to 1,000 trades per phase).
- Rolling challenges (phase 9): the real price sequence, a challenge started every month
  from 2005 to 2024, outcome within 24 months, FTMO daily loss included.

Here the gap is split into its parts by changing one assumption at a time:
1. same Monte Carlo, but drawing from all the trades 2005-2026 (phase 8);
2. plus the 24-month limit, measured in trades (the strategy makes about 23 trades a year)
   and the daily loss limit (a single trade losing 5R or more ends the challenge);
3. the real sequence (phase 9).

Phase 1 (+10%) and phase 2 (+5%) are played one after the other on the same sequence of
draws, so the 24 months cover both phases as in phase 9.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from src.backtest import Config
from src.montecarlo import bootstrap_outcomes, full_challenge, real_trades_r

RESULTS = Path(__file__).resolve().parent.parent / "results"
N_SIM = 20_000
SEED = 42


def sequential(r: np.ndarray, max_trades: int, daily_r: float | None, n_sim: int = N_SIM,
               seed: int = SEED) -> dict:
    """Both phases on one sequence of random draws, at most `max_trades` trades in total."""
    rng = np.random.default_rng(seed)
    counts = {"funded": 0, "failed": 0, "not concluded": 0}
    for _ in range(n_sim):
        draws = rng.choice(r, max_trades)
        account, phase, result = 0.0, 0, "not concluded"
        for x in draws:
            if daily_r is not None and x <= -daily_r:
                result = "failed"
                break
            account += x
            if account <= -10:                       # maximum loss: 10% = 10R
                result = "failed"
                break
            if account >= (10, 5)[phase]:            # +10% then +5% (in R, $2,000 = 1%)
                if phase == 1:
                    result = "funded"
                    break
                phase, account = 1, 0.0
        counts[result] += 1
    return {k: round(v / n_sim * 100, 1) for k, v in counts.items()}


def main():
    thesis = pd.read_csv(RESULTS / "trades_buy_the_dip.csv", parse_dates=["entry_date"])
    r_thesis = real_trades_r(thesis, Config().stop_loss_pct)["R"]
    full = pd.read_csv(RESULTS / "phase8_trades_buy_the_dip.csv", parse_dates=["entry_date"])
    r_full = full["R"].values
    years = (full["entry_date"].max() - full["entry_date"].min()).days / 365.25
    per_24m = int(round(len(full) / years * 2))
    rolling = pd.read_csv(RESULTS / "phase9_challenges_buy_the_dip.csv")["outcome"].value_counts(normalize=True) * 100

    draw = lambda r: (lambda n, m, g: bootstrap_outcomes(r, n, m, g))
    rows = {
        "Monte Carlo, thesis trades 2022-26, no time limit (section 2)":
            {"funded": full_challenge(draw(r_thesis))["P(both) %"]},
        "Monte Carlo, all trades 2005-26, no time limit":
            {"funded": full_challenge(draw(r_full))["P(both) %"]},
        f"Monte Carlo, all trades 2005-26, 24 months (~{per_24m} trades), daily loss":
            sequential(r_full, per_24m, 5.0),
        "Real price sequence, 24 months, daily loss (phase 9)":
            {k: round(rolling.get(k, 0.0), 1) for k in ("funded", "failed", "not concluded")},
    }
    table = pd.DataFrame(rows).T.reindex(columns=["funded", "failed", "not concluded"])
    table.columns = ["Funded %", "Failed %", "Not concluded %"]
    table.to_csv(RESULTS / "phase9b_mc_vs_real.csv")
    print("=== BUY THE DIP: MONTE CARLO VS REAL SEQUENCE ===\n")
    print(table.to_string())
    print("\nSaved to results/: phase9b_mc_vs_real.csv")


if __name__ == "__main__":
    main()
