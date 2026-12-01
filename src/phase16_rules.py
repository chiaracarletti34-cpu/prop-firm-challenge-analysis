"""
phase16_rules.py — Do the conclusions depend on FTMO 2-Step? Other rules, other prop firms.

Until phase 12 every challenge followed FTMO 2-Step. Prop firms sell several other
designs. Four are simulated here, all on a $200,000 account with the same trader
($2,000 = 1% of risk per trade) and the same strategies:

  1. FTMO 2-Step (baseline): +10% then +5%, daily loss 5%, maximum loss 10% static,
     fee 1,080, refunded with the first reward, 90% split.
  2. FTMO 1-Step: +10% in one phase, daily loss 3%, maximum loss 10% END-OF-DAY
     TRAILING (the limit rises with the highest end-of-day balance and never falls),
     consistency rule (the best day must not exceed 50% of total profit: the trader
     keeps trading until it holds), fee 999 NOT refunded, 90% split.
  3. 2-Step with an 8% first target, as in The5ers High Stakes and FundingPips 2-Step:
     +8% then +5%, daily loss 5%, maximum loss 10% static, 80% split. Fee 1,060
     (the published $100K price, about $530, scaled to $200K), refunded with the first
     reward (simplifying assumption).
  4. Tight 1-Step, as in The5ers Hyper Growth and FundingPips 1-Step: +10% in one phase,
     daily loss 3%, maximum loss only 6% static, 80% split, fee 1,000 (assumed, in line
     with FTMO 1-Step), not refunded.

Rules are applied to the daily closing equity of the account (with daily candles the
intraday path is unknown). The daily loss counts as a breach when the close-to-close
loss exceeds the limit.

For each design:
  A. a challenge started every month since 2005 (as in phase 9): share funded within 24 months;
  B. the trader's full economics (as in phase 12): up to 5 attempts in 36 months,
     12 months on the funded account with monthly withdrawals.

Results: results/phase16_rules_challenges.csv, results/phase16_rules_economics.csv,
results/phase16_rules.png
"""

from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd

from src.backtest import ftmo_config, run_backtest
from src.phase11_instruments import INSTRUMENTS, analysis_start, load_instrument
from src.strategy import add_dip_signals, add_signals

RESULTS = Path(__file__).resolve().parent.parent / "results"
CAPITAL = 200_000.0
UNLIMITED = 1e12
LAST_CHALLENGE = "2024-05"
LAST_PATH = "2022-05"
MAX_MONTHS, MAX_ATTEMPTS, ATTEMPT_MONTHS, FUNDED_MONTHS = 24, 5, 36, 12


@dataclass(frozen=True)
class Rules:
    name: str
    targets: tuple          # profit target of each phase, as a fraction of capital
    daily_loss: float       # fraction of capital
    max_loss: float         # fraction of capital
    trailing: bool          # end-of-day trailing maximum loss
    consistency: bool       # best day <= 50% of total profit to pass
    fee: float
    refund: bool            # fee refunded with the first reward
    split: float


DESIGNS = [
    Rules("FTMO 2-Step", (0.10, 0.05), 0.05, 0.10, False, False, 1_080.0, True, 0.90),
    Rules("FTMO 1-Step", (0.10,), 0.03, 0.10, True, True, 999.0, False, 0.90),
    Rules("2-Step 8%/5% (The5ers, FundingPips)", (0.08, 0.05), 0.05, 0.10, False, False, 1_060.0, True, 0.80),
    Rules("Tight 1-Step 10%, max loss 6%", (0.10,), 0.03, 0.06, False, False, 1_000.0, False, 0.80),
]


# ─── Rule evaluation on an equity path ─────────────────────

def evaluate(eq: pd.Series, rules: Rules, target: float | None,
             prev0: float = CAPITAL, high0: float = CAPITAL):
    """First event on a daily equity path starting at CAPITAL.

    Returns ("passed" | "failed" | "not concluded", date). With target=None only the
    loss rules are checked (funded account). prev0 is the balance of the day before the
    path and high0 the highest end-of-day balance so far: on the funded account, checked
    one month at a time, they carry the daily loss and the trailing limit across months."""
    if len(eq) == 0:
        return "not concluded", None
    values = eq.values
    prev = np.r_[prev0, values[:-1]]
    # maximum loss limit: static, or trailing on the highest previous end-of-day balance
    if rules.trailing:
        high = np.maximum.accumulate(np.r_[max(high0, prev0), values[:-1]])
        limit = np.maximum(high, CAPITAL) - rules.max_loss * CAPITAL
    else:
        limit = np.full(len(values), CAPITAL * (1 - rules.max_loss))
    breach = (values <= limit) | (values - prev <= -rules.daily_loss * CAPITAL)
    if target is None:
        idx = np.argmax(breach) if breach.any() else None
        return ("failed", eq.index[idx]) if idx is not None else ("not concluded", None)
    reached = values >= CAPITAL * (1 + target)
    if rules.consistency:
        gains = values - prev
        best = np.maximum.accumulate(np.maximum(gains, 0))
        reached &= best <= 0.5 * (values - CAPITAL)
    first_breach = np.argmax(breach) if breach.any() else len(values)
    first_pass = np.argmax(reached) if reached.any() else len(values)
    if first_pass < first_breach:
        return "passed", eq.index[first_pass]
    if first_breach < len(values):
        return "failed", eq.index[first_breach]
    return "not concluded", None


def equity_from(signals, since: pd.Timestamp, until: pd.Timestamp, cost: float) -> pd.Series:
    """Daily equity of a new $200,000 account trading from `since` (no rule stops)."""
    cfg = ftmo_config(cost_pct=cost, profit_target=UNLIMITED, max_loss=UNLIMITED,
                      daily_loss_limit=UNLIMITED, start=str(since.date()), end=str(until.date()))
    before = signals.index[signals.index < since]
    window = signals.loc[(before[-1] if len(before) else since): until + pd.Timedelta(days=10)]
    _, eq = run_backtest(window, cfg)
    return eq.loc[since:until]


def challenge(signals, start, rules: Rules, cost):
    """All phases of a challenge from `start`, within 24 months. Returns (outcome, date)."""
    deadline = start + pd.DateOffset(months=MAX_MONTHS)
    day = start
    for target in rules.targets:
        out, date = evaluate(equity_from(signals, day, deadline, cost), rules, target)
        if out != "passed":
            return out, (date if date is not None else deadline)
        nxt = signals.index[signals.index > date]
        if len(nxt) == 0 or nxt[0] > deadline:
            return "not concluded", deadline
        day = nxt[0]
    return "funded", date


def funded_account(signals, since, rules: Rules, cost):
    """12 months funded with monthly withdrawals. Returns (profit received, withdrawals)."""
    end = since + pd.DateOffset(months=FUNDED_MONTHS)
    pnl = equity_from(signals, since, end, cost) - CAPITAL   # cumulative profit since funding
    received, withdrawals, base = 0.0, 0, 0.0
    prev, high = CAPITAL, CAPITAL                  # carried from one month to the next
    for _, days in pnl.groupby(pnl.index.to_period("M")):
        account = CAPITAL + days - base            # the account restarts at $200,000 after each withdrawal
        out, _ = evaluate(account, rules, None, prev0=prev, high0=high)
        if out == "failed":
            return received, withdrawals
        prev, high = account.iloc[-1], max(high, account.max())
        if account.iloc[-1] > CAPITAL:
            received += rules.split * (account.iloc[-1] - CAPITAL)
            withdrawals += 1
            base = days.iloc[-1]
            prev, high = CAPITAL, CAPITAL           # after the withdrawal the balance is back at $200,000
    return received, withdrawals


def trader_path(signals, start, rules: Rules, cost) -> float:
    limit = start + pd.DateOffset(months=ATTEMPT_MONTHS)
    day, attempts = start, 0
    while attempts < MAX_ATTEMPTS and day < limit:
        attempts += 1
        out, date = challenge(signals, day, rules, cost)
        if out == "funded":
            nxt = signals.index[signals.index > date]
            received, withdrawals = funded_account(signals, nxt[0], rules, cost)
            refund = rules.fee if (rules.refund and withdrawals) else 0.0
            return received + refund - attempts * rules.fee
        nxt = signals.index[signals.index > date]
        if len(nxt) == 0:
            break
        day = nxt[0]
    return -attempts * rules.fee


# ─── Main ──────────────────────────────────────────────────

def strategies(prices):
    return {"SMA long/short": add_signals(prices), "SMA long only": add_signals(prices, long_only=True),
            "Buy the Dip": add_dip_signals(prices)}


def month_starts(prices, first, last):
    months = pd.period_range(first.to_period("M"), last, freq="M")
    return [prices.index[prices.index >= m.start_time][0] for m in months]


def plot_rules(tab_a, tab_b, path):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    colors = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd"]
    for ax, (tab, col, title) in zip(axes, [
            (tab_a, "Funded within 24 months %", "Challenges funded within 24 months (%)"),
            (tab_b, "Traders losing money %", "Traders losing money over 48 months (%)")]):
        pivot = tab[col].unstack("Rules")[[d.name for d in DESIGNS]]
        pivot.index = [f"{i} – {s}" for i, s in pivot.index]
        y = np.arange(len(pivot))
        h = 0.2
        for k, d in enumerate(pivot.columns):
            ax.barh(y + (k - 1.5) * h, pivot[d].values, h, label=d, color=colors[k])
        ax.set_yticks(y, pivot.index, fontsize=8)
        ax.invert_yaxis()
        ax.set_title(title)
        ax.grid(alpha=0.3, axis="x")
    axes[0].legend(fontsize=8, loc="lower right")
    fig.suptitle("Same trader, same strategies, different challenge rules")
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    return fig


def main():
    RESULTS.mkdir(exist_ok=True)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    rows_a, rows_b = {}, {}
    for name, (ticker, cost) in INSTRUMENTS.items():
        prices = load_instrument(ticker)
        first = analysis_start(prices)
        starts_a = month_starts(prices, first, LAST_CHALLENGE)
        starts_b = month_starts(prices, first, LAST_PATH)
        for sname, signals in strategies(prices).items():
            for rules in DESIGNS:
                print(f"{name} – {sname} – {rules.name}")
                res = [challenge(signals, s, rules, cost)[0] for s in starts_a]
                funded = np.mean([r == "funded" for r in res])
                rows_a[(name, sname, rules.name)] = {
                    "Challenges": len(res),
                    "Funded within 24 months %": round(funded * 100, 1),
                    "Failed %": round(np.mean([r == "failed" for r in res]) * 100, 1),
                    "Expected fees per funded account $": round(rules.fee / funded) if funded else np.inf}
                net = np.array([trader_path(signals, s, rules, cost) for s in starts_b])
                rows_b[(name, sname, rules.name)] = {
                    "Paths": len(net), "Mean net $": round(net.mean()), "Median net $": round(np.median(net)),
                    "Traders losing money %": round((net < 0).mean() * 100, 1)}
    tab_a = pd.DataFrame(rows_a).T
    tab_b = pd.DataFrame(rows_b).T
    for t in (tab_a, tab_b):
        t.index.names = ["Instrument", "Strategy", "Rules"]
    tab_a.to_csv(RESULTS / "phase16_rules_challenges.csv")
    tab_b.to_csv(RESULTS / "phase16_rules_economics.csv")
    plot_rules(tab_a, tab_b, RESULTS / "phase16_rules.png")

    print("\n=== SHARE FUNDED WITHIN 24 MONTHS (%) ===")
    print(tab_a["Funded within 24 months %"].unstack("Rules")[[d.name for d in DESIGNS]].to_string())
    print("\n=== TRADERS LOSING MONEY OVER 48 MONTHS (%) ===")
    print(tab_b["Traders losing money %"].unstack("Rules")[[d.name for d in DESIGNS]].to_string())
    print("\n=== MEAN NET RESULT ($) ===")
    print(tab_b["Mean net $"].unstack("Rules")[[d.name for d in DESIGNS]].to_string())


if __name__ == "__main__":
    main()
