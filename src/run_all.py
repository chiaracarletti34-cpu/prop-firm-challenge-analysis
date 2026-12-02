"""
run_all.py — Regenerates ALL the project's results with one command:

    python -m src.run_all

1. downloads gold prices (data.py)
2. computes the signals of the three strategies (strategy.py)
3. runs the backtests, including Buy & Hold (backtest.py)
4. computes the metrics and the equity curve (metrics.py)
5. runs the Monte Carlo simulations (montecarlo.py)
6. phase 7: FTMO challenge with risk-based sizing, costs, Strategy Y
7. phase 8: gold since 2005, market regimes and statistical tests
8. phase 9: an FTMO challenge started every month since 2005
   phase 9b: why the Monte Carlo and the real sequence give different numbers
9. phase 10: parameter sensitivity and walk-forward
10. phase 11: the same analyses on 7 instruments
11. phase 11b: full analysis for each instrument, with a report
12. phase 12: is it worth it for the trader? fees, retries, payouts, personal account
12b. phase 12b: the same trader path with a simple Buy & Hold, with financing costs
13. phase 15: what drives the price of a challenge? (regression on 89 contracts)
14. phase 16: other challenge rules and other prop firms (1-Step, trailing drawdown)
All tables and charts are saved to the results/ folder. The full run takes 20-30 minutes.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # save charts to files without opening windows

import numpy as np
import pandas as pd

from src.backtest import Config, run_backtest
from src.data import load_yahoo
from src.metrics import buy_and_hold_signals, compute_metrics, plot_equity
from src.montecarlo import (Challenge, bernoulli_outcomes, bootstrap_outcomes, full_challenge,
                            plot_heatmap, probability_grid, real_trades_r)
from src.phase7_sizing import main as phase7
from src.phase8_history import main as phase8
from src.phase9_rolling import main as phase9
from src.phase9b_mc_vs_real import main as phase9b
from src.phase10_parameters import main as phase10
from src.phase11_instruments import main as phase11
from src.phase11b_full_analysis import main as phase11b
from src.phase12_economics import main as phase12
from src.phase12b_buy_and_hold import main as phase12b
from src.phase15_pricing import main as phase15
from src.phase16_rules import main as phase16
from src.plots import plot_trades
from src.strategy import add_dip_signals, add_signals, plot_signals

RESULTS = Path(__file__).resolve().parent.parent / "results"
pd.set_option("display.width", 200)


def main():
    RESULTS.mkdir(exist_ok=True)
    prices = load_yahoo()
    print(f"Prices: {len(prices)} days, from {prices.index[0].date()} to {prices.index[-1].date()}")

    # ── Strategies and backtests (thesis setup, 1 ounce) ─────
    strategies = {
        "Long/Short": add_signals(prices),
        "Long Only": add_signals(prices, long_only=True),
        "Buy the Dip": add_dip_signals(prices),
    }
    plot_signals(strategies["Long/Short"], path=RESULTS / "sma_signals.png")

    metrics, curves, results = {}, {}, {}
    for name, signals in strategies.items():
        trades, equity = run_backtest(signals)
        results[name] = trades
        metrics[name] = compute_metrics(trades, equity, prices)
        curves[name] = equity
        slug = name.lower().replace("/", "_").replace(" ", "_")
        trades.to_csv(RESULTS / f"trades_{slug}.csv", index=False)
        plot_trades(signals, trades, name, path=RESULTS / f"trades_{slug}.png")

    # Buy & Hold with the prop firm rules (see metrics.py)
    bh, cfg_bh = buy_and_hold_signals(prices, Config().start)
    trades, equity = run_backtest(bh, cfg_bh)
    metrics["Buy & Hold"] = compute_metrics(trades, equity, prices)
    curves["Buy & Hold"] = equity

    metrics = pd.DataFrame(metrics)
    metrics.to_csv(RESULTS / "metrics.csv")
    plot_equity(curves, path=RESULTS / "equity_curve.png")
    print("\n=== BACKTEST METRICS (1 ounce per trade) ===")
    print(metrics.to_string())

    # ── Monte Carlo ──────────────────────────────────────────
    ch = Challenge()
    real = {name: real_trades_r(t, Config().stop_loss_pct) for name, t in results.items()}

    scenarios = {
        "Thesis Strategy X (WR 43.75%, 1:3)": lambda n, m, g: bernoulli_outcomes(0.4375, 3, n, m, g),
        "Thesis Strategy Y (WR 55%, 1:1)": lambda n, m, g: bernoulli_outcomes(0.55, 1, n, m, g),
    }
    for name, d in real.items():
        scenarios[f"{name}: bootstrap of real trades"] = (
            lambda r: lambda n, m, g: bootstrap_outcomes(r, n, m, g))(d["R"])

    mc = pd.DataFrame({name: full_challenge(fn, ch) for name, fn in scenarios.items()}).T
    mc.to_csv(RESULTS / "montecarlo_scenarios.csv")
    print("\n=== MONTE CARLO: $200,000 FTMO CHALLENGE, $2,000 RISK PER TRADE ===")
    print(mc.to_string())

    points = {"Thesis X": (43.75, 3), "Thesis Y": (55, 1)}
    for name, d in real.items():
        points[name] = (d["win_rate"] * 100, 3)
    grid = probability_grid(np.arange(0.15, 0.61, 0.025), [1, 1.5, 2, 2.5, 3, 3.5, 4], ch)
    plot_heatmap(grid, points, path=RESULTS / "montecarlo_heatmap.png")

    # ── Phases 7-15 ──────────────────────────────────────────
    for phase in (phase7, phase8, phase9, phase9b, phase10, phase11, phase11b, phase12, phase12b, phase15, phase16):
        print()
        phase()

    print(f"\nAll results are in: {RESULTS}")


if __name__ == "__main__":
    main()
