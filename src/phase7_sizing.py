"""
phase7_sizing.py — The strategies under the real FTMO challenge rules.

Thesis limitations addressed:
- the thesis backtest used a fixed 1 ounce on $20,000: about $15-100 of risk per
  trade, so the +10% target could never be reached;
- Strategy Y (SL 1%, TP 1%) was only simulated in Excel, never on real data;
- there were no transaction costs.

Here every strategy is tested on the $200,000 FTMO account with:
- Strategy X sizing: each trade risks $2,000 (1% of the account);
- rules X (SL 1%, TP 3%) and Y (SL 1%, TP 1%);
- with and without estimated costs (spread + commissions).

COST ASSUMPTION: 0.02% of position value, round trip.
On gold the typical CFD spread is about $0.2-0.4 per ounce (about 0.01% with gold at
$2,000-4,000), plus any commission. It is an estimate: change COST_PCT to test others.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import pandas as pd

from src.backtest import ftmo_config, run_backtest
from src.data import load_yahoo
from src.metrics import compute_metrics, plot_equity
from src.strategy import add_dip_signals, add_signals

RESULTS = Path(__file__).resolve().parent.parent / "results"
COST_PCT = 0.0002   # 0.02% round trip

ROWS = ["Trades", "Win rate %", "Break-even win rate %", "Net P&L $", "Net P&L %",
        "Profit factor", "Max consecutive losses", "Max drawdown %", "Challenge outcome", "Outcome date"]


def main():
    RESULTS.mkdir(exist_ok=True)
    pd.set_option("display.width", 250)
    prices = load_yahoo()

    strategies = {
        "Long/Short": add_signals(prices),
        "Long Only": add_signals(prices, long_only=True),
        "Buy the Dip": add_dip_signals(prices),
    }
    rules = {"X (1:3)": 0.03, "Y (1:1)": 0.01}
    costs = {"no costs": 0.0, "with costs": COST_PCT}

    table, curves_x = {}, {}
    for name, signals in strategies.items():
        for rule_name, tp in rules.items():
            for cost_name, cost in costs.items():
                cfg = ftmo_config(take_profit_pct=tp, cost_pct=cost)
                trades, equity = run_backtest(signals, cfg)
                m = compute_metrics(trades, equity, prices, cfg)
                table[(name, rule_name, cost_name)] = {k: m[k] for k in ROWS}
                if rule_name.startswith("X") and cost > 0:
                    curves_x[name] = equity

    table = pd.DataFrame(table)
    table.columns.names = ["Strategy", "Rule", "Costs"]
    table.to_csv(RESULTS / "phase7_ftmo_sizing.csv")
    print("=== FTMO CHALLENGE $200,000 — $2,000 RISK PER TRADE (06/05/2022 - 05/05/2026) ===\n")
    for name in strategies:
        print(f"--- {name} ---")
        print(table[name].to_string(), "\n")

    plot_equity(curves_x, path=RESULTS / "phase7_ftmo_equity.png", cfg=ftmo_config(),
                title="FTMO challenge, $200,000 account — Strategy X, \\$2,000 risk per trade, with costs",
                threshold_lines=True)
    print("Saved to results/: phase7_ftmo_sizing.csv, phase7_ftmo_equity.png")


if __name__ == "__main__":
    main()
