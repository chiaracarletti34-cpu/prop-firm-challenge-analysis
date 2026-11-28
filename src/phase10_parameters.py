"""
phase10_parameters.py — Parameter sensitivity and walk-forward validation.

Thesis limitations addressed (§3.2.3):
- "the results are sensitive to the choice of parameters (14- and 28-period moving
  averages, stop loss and take profit levels)";
- "the procedure does not include out-of-sample or walk-forward validation ...
  risk of overfitting".

PART 1 — SENSITIVITY
The strategies are rerun with many parameter combinations (gold 2005-2026, $2,000 risk
per trade, costs). For each one the average R per trade is measured (average gain in
multiples of the risk: > 0 makes money, < 0 loses money).
The goal is NOT to find the best combination, but to see whether the thesis parameters
are "special" or whether the result is similar for all reasonable choices.

PART 2 — WALK-FORWARD (what happens to someone who optimises)
Every year from 2010 the code does what an optimising trader would do:
1. look at the previous 5 years and pick the combination that would have earned most;
2. use it in the following year, which it has never seen (out-of-sample).
The result is compared with:
- the fixed thesis parameters in the same years;
- the "best with hindsight" combination over the same years: the number an optimised
  backtest would show, i.e. the one seen in advertisements.
If walk-forward earns much less than hindsight, the optimisation is overfitting.
"""

from itertools import product
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd

from src.backtest import Config, run_backtest
from src.data import load_yahoo
from src.phase8_history import CFG, RISK, p_at_least
from src.strategy import add_dip_signals, add_signals

RESULTS = Path(__file__).resolve().parent.parent / "results"

SMA_FAST = [5, 10, 14, 20, 30]
SMA_SLOW = [20, 28, 50, 100, 200]
SL_LIST = [0.005, 0.01, 0.015, 0.02]
RR_LIST = [1, 2, 3, 4]
DIP_LIST = [2.0, 3.0, 4.0, 5.0]
LOOKBACK_LIST = [10, 20, 40, 60]
TRAIN_YEARS = 5
FIRST_TEST, LAST_TEST = 2010, 2026


def trades_r(signals: pd.DataFrame, cfg: Config = CFG) -> pd.DataFrame:
    trades, _ = run_backtest(signals, cfg)
    trades["R"] = trades["pnl"] / RISK
    trades["year"] = pd.to_datetime(trades["entry_date"]).dt.year
    return trades


def stats(trades: pd.DataFrame, rr: float) -> dict:
    n, k = len(trades), int((trades["R"] > 0).sum())
    breakeven = 1 / (1 + rr)
    return {"Trades": n, "Win rate %": round(k / n * 100, 1) if n else np.nan,
            "Break-even %": round(breakeven * 100, 1),
            "Average R": round(trades["R"].mean(), 3) if n else np.nan,
            "Total R": round(trades["R"].sum(), 1),
            "p above break-even": round(p_at_least(k, n, breakeven), 4) if n else np.nan}


# ─── PART 1: SENSITIVITY ─────────────────────────────────────

def sma_grid(prices, long_only=False, cfg: Config = CFG):
    rows, trades_by_combo = [], {}
    for fast, slow in product(SMA_FAST, SMA_SLOW):
        if fast >= slow:
            continue
        t = trades_r(add_signals(prices, fast=fast, slow=slow, long_only=long_only), cfg)
        trades_by_combo[(fast, slow)] = t
        rows.append({"Fast SMA": fast, "Slow SMA": slow, **stats(t, 3)})
    return pd.DataFrame(rows), trades_by_combo


def exit_grid(prices, cfg_base: Config = CFG):
    signals = add_signals(prices)
    rows = []
    for sl, rr in product(SL_LIST, RR_LIST):
        cfg = Config(**{**cfg_base.__dict__, "stop_loss_pct": sl, "take_profit_pct": sl * rr})
        t = trades_r(signals, cfg)
        rows.append({"Stop loss %": sl * 100, "Risk/reward 1:": rr, **stats(t, rr)})
    return pd.DataFrame(rows)


def dip_grid(prices, cfg: Config = CFG):
    rows, trades_by_combo = [], {}
    for dip, lb in product(DIP_LIST, LOOKBACK_LIST):
        t = trades_r(add_dip_signals(prices, dip_pct=dip, lookback=lb), cfg)
        trades_by_combo[(dip, lb)] = t
        rows.append({"Dip %": dip, "High over days": lb, **stats(t, 3)})
    return pd.DataFrame(rows), trades_by_combo


def grid_summary(grid: pd.DataFrame) -> dict:
    return {"Combinations": len(grid),
            "With average R > 0 %": round((grid["Average R"] > 0).mean() * 100, 1),
            "With a significant edge (p < 0.05) %": round((grid["p above break-even"] < 0.05).mean() * 100, 1),
            "Median average R": round(grid["Average R"].median(), 3),
            "Lowest average R": round(grid["Average R"].min(), 3),
            "Highest average R": round(grid["Average R"].max(), 3)}


# ─── PART 2: WALK-FORWARD ────────────────────────────────────

def walk_forward(trades_by_combo: dict, thesis_params, label,
                 first_test: int = FIRST_TEST) -> tuple[pd.DataFrame, dict]:
    """Every year: pick the best combination over the previous 5 years, use it next year.

    label: function turning a combination into readable text (e.g. "SMA 14/28").
    """
    r_year = pd.DataFrame({label(combo): t.groupby("year")["R"].sum()
                           for combo, t in trades_by_combo.items()}).fillna(0)
    thesis = label(thesis_params)
    test_years = [y for y in range(first_test, LAST_TEST + 1) if y in r_year.index]
    rows = []
    for year in test_years:
        train = r_year.loc[year - TRAIN_YEARS: year - 1].sum()
        chosen = train.idxmax()
        rows.append({"year": year, "chosen parameters": chosen,
                     "R walk-forward": round(r_year.loc[year, chosen], 1),
                     "R thesis parameters": round(r_year.loc[year, thesis], 1)})
    wf = pd.DataFrame(rows).set_index("year")
    hindsight = r_year.loc[test_years].sum().idxmax()
    wf["R best with hindsight"] = r_year.loc[test_years, hindsight].round(1)
    totals = {"Walk-forward (out-of-sample)": round(wf["R walk-forward"].sum(), 1),
              "Thesis parameters": round(wf["R thesis parameters"].sum(), 1),
              "Best with hindsight": round(wf["R best with hindsight"].sum(), 1),
              "  which combination": hindsight,
              "Different combinations chosen over the years": wf["chosen parameters"].nunique()}
    return wf, totals


# ─── CHARTS ──────────────────────────────────────────────────

def _heatmap(ax, grid, rows, cols, title, highlight, lim):
    tab = grid.pivot(index=rows, columns=cols, values="Average R")
    im = ax.imshow(tab.values, cmap="RdYlGn", vmin=-lim, vmax=lim, aspect="auto")
    ax.set_xticks(range(len(tab.columns)), [str(c) for c in tab.columns])
    ax.set_yticks(range(len(tab.index)), [str(i) for i in tab.index])
    ax.set_xlabel(cols)
    ax.set_ylabel(rows)
    ax.set_title(title, fontsize=10)
    for i in range(tab.shape[0]):
        for j in range(tab.shape[1]):
            v = tab.values[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:+.2f}", ha="center", va="center", fontsize=8)
    if highlight in [(r, c) for r in tab.index for c in tab.columns]:
        i, j = list(tab.index).index(highlight[0]), list(tab.columns).index(highlight[1])
        ax.add_patch(__import__("matplotlib").patches.Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False,
                                                                 edgecolor="black", linewidth=2.5))
    return im


def plot_sensitivity(g_ls, g_lo, g_exit, g_dip, path, subtitle: str = "gold 2005-2026"):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    # Same colour scale for all four panels, so they can be compared
    lim = max(0.3, max(np.nanmax(np.abs(g["Average R"])) for g in (g_ls, g_lo, g_exit, g_dip)))
    _heatmap(axes[0, 0], g_ls, "Fast SMA", "Slow SMA", "SMA crossover long/short — SL 1%, TP 3%", (14, 28), lim)
    _heatmap(axes[0, 1], g_lo, "Fast SMA", "Slow SMA", "SMA crossover long only — SL 1%, TP 3%", (14, 28), lim)
    _heatmap(axes[1, 0], g_exit, "Stop loss %", "Risk/reward 1:", "Long/short SMA 14/28 — different exits", (1.0, 3), lim)
    im = _heatmap(axes[1, 1], g_dip, "Dip %", "High over days", "Buy the Dip — SL 1%, TP 3%", (3.0, 20), lim)
    fig.suptitle(f"Average R per trade, {subtitle} (green = profit, red = loss; black box = thesis parameters)")
    fig.colorbar(im, ax=axes, shrink=0.6, label="Average R per trade")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    return fig


def plot_walk_forward(results: dict, path, subtitle: str = ""):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, len(results), figsize=(14, 5), sharey=True)
    for ax, (name, wf) in zip(axes, results.items()):
        ax.plot(wf.index, wf["R best with hindsight"].cumsum(), color="#9e9e9e", linestyle="--",
                linewidth=2, label="Best with hindsight (optimised backtest)")
        ax.plot(wf.index, wf["R thesis parameters"].cumsum(), color="#1f77b4", linewidth=2, label="Thesis parameters")
        ax.plot(wf.index, wf["R walk-forward"].cumsum(), color="#d62728", linewidth=2, label="Walk-forward (re-optimised yearly)")
        ax.axhline(0, color="gray", linewidth=1, linestyle=":")
        ax.set_title(name)
        ax.set_xlabel("Year")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8, loc="upper left")
    axes[0].set_ylabel("Cumulative R in the test years")
    fig.suptitle(f"Walk-forward{subtitle}: parameters chosen on the previous {TRAIN_YEARS} years and used in the next year")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    return fig


def main():
    RESULTS.mkdir(exist_ok=True)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 20)
    prices = load_yahoo(start="2004-01-01", end="2026-06-01")

    print("Sensitivity: computing the parameter grids (may take a minute)...")
    g_ls, t_ls = sma_grid(prices)
    g_lo, _ = sma_grid(prices, long_only=True)
    g_exit = exit_grid(prices)
    g_dip, t_dip = dip_grid(prices)

    for name, g in [("sma_long_short", g_ls), ("sma_long_only", g_lo), ("exits", g_exit), ("buy_the_dip", g_dip)]:
        g.to_csv(RESULTS / f"phase10_grid_{name}.csv", index=False)
    summary = pd.DataFrame({"SMA long/short": grid_summary(g_ls), "SMA long only": grid_summary(g_lo),
                            "Exits (SMA 14/28)": grid_summary(g_exit), "Buy the Dip": grid_summary(g_dip)},
                           dtype=object)
    summary.to_csv(RESULTS / "phase10_sensitivity.csv")
    plot_sensitivity(g_ls, g_lo, g_exit, g_dip, RESULTS / "phase10_sensitivity.png")

    wf_ls, tot_ls = walk_forward(t_ls, (14, 28), lambda c: f"SMA {int(c[0])}/{int(c[1])}")
    wf_dip, tot_dip = walk_forward(t_dip, (3.0, 20), lambda c: f"dip {c[0]:g}% / {int(c[1])}-day high")
    wf_ls.to_csv(RESULTS / "phase10_walkforward_sma.csv")
    wf_dip.to_csv(RESULTS / "phase10_walkforward_dip.csv")
    totals = pd.DataFrame({"SMA long/short": pd.Series(tot_ls), "Buy the Dip": pd.Series(tot_dip)}).astype(object)
    totals.to_csv(RESULTS / "phase10_walkforward_totals.csv")
    plot_walk_forward({"SMA crossover long/short": wf_ls, "Buy the Dip": wf_dip},
                      RESULTS / "phase10_walkforward.png")

    print("\n=== PARAMETER SENSITIVITY (gold 2005-2026, average R per trade) ===\n")
    print(summary.to_string())
    print("\n=== WALK-FORWARD 2010-2026: TOTAL R IN THE TEST YEARS ===\n")
    print(totals.to_string())
    print("\nParameters chosen each year:")
    print(pd.concat({"SMA long/short": wf_ls, "Buy the Dip": wf_dip}, axis=1).to_string())
    print("\nSaved to results/: phase10_sensitivity.csv/.png, phase10_walkforward*.csv/.png, phase10_grid_*.csv")


if __name__ == "__main__":
    main()
