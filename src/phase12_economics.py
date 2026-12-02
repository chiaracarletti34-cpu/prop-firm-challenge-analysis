"""
phase12_economics.py — Is it worth it for the retail trader? The full economics.

Thesis limitation addressed (§3.1): the Excel simulation assumed favourable conditions:
challenge passed at the first attempt, fee refunded, payout certain, 43.75% win rate.
Here the favourable assumptions are removed and the REAL price sequence is used (as in
phase 9), for every start month from 2005.

A TRADER'S PATH (one path per start month)
1. Pays the fee ($1,080) and attempts the FTMO challenge (phase 1 +10%, phase 2 +5%).
2. If they fail, or nothing happens within 24 months, they pay another fee and retry,
   up to 5 attempts within 36 months of the start.
3. Once funded, they trade the $200,000 account for 12 months:
   - every month, if the account is above $200,000, they withdraw the profit and
     receive the profit split (90%, as in the thesis); the account resets to $200,000;
   - with the first withdrawal FTMO refunds the fee of the successful challenge;
   - if the account falls to $180,000 (-10%) it is lost and the path ends.
4. Net result = profits received + refund - fees paid.

COMPARISON: PERSONAL ACCOUNT
Instead of paying fees, the same trader deposits $5,400 (the most they could spend on
5 fees) in a personal account and runs the same strategy for the same time (48 months),
risking 1% of capital per trade ($54), as in the thesis.

RISK OF NON-PAYMENT (thesis, ch. 2: My Forex Funds, True Forex Funds)
Extra scenario: with some probability the prop firm does not pay the profits (it closes,
fails, or disputes the account). The expected result is shown with 0% and 10%.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd

from src.backtest import Config, ftmo_config, run_backtest
from src.phase8_history import RISK
from src.phase9_rolling import one_challenge
from src.phase11_instruments import INSTRUMENTS, analysis_start, load_instrument
from src.strategy import add_dip_signals, add_signals

RESULTS = Path(__file__).resolve().parent.parent / "results"
FEE = 1_080.0
SPLIT = 0.90
MAX_ATTEMPTS = 5
ATTEMPT_MONTHS = 36
FUNDED_MONTHS = 12
PERSONAL_CAPITAL = MAX_ATTEMPTS * FEE      # $5,400
LAST_START = "2022-05"                     # 36 + 12 months must fit in the data
P_NON_PAYMENT = 0.10


def funded_account(signals, since: pd.Timestamp, cost: float) -> tuple[float, int, bool]:
    """12 months on the funded account. Returns (profit received, n. withdrawals, account lost?)."""
    end = since + pd.DateOffset(months=FUNDED_MONTHS)
    cfg = ftmo_config(cost_pct=cost, profit_target=1e12, max_loss=1e12,
                      start=str(since.date()), end=str(end.date()))
    window = signals.loc[signals.index[signals.index < since][-1]: end + pd.Timedelta(days=10)]
    _, eq = run_backtest(window, cfg)
    pnl = eq.loc[since:end] - cfg.initial_capital      # cumulative profit since funding

    # Monthly withdrawals: the account resets to $200,000 after each one
    received, withdrawals, base, prev_close = 0.0, 0, 0.0, 0.0
    for month, days in pnl.groupby(pnl.index.to_period("M")):
        account = days - base                          # profit since the last withdrawal
        daily = days.diff().fillna(days.iloc[0] - prev_close)
        prev_close = days.iloc[-1]
        if (account <= -20_000).any() or (daily <= -10_000).any():   # maximum or daily loss: account lost
            return received, withdrawals, True
        if account.iloc[-1] > 0:
            received += SPLIT * account.iloc[-1]
            withdrawals += 1
            base = days.iloc[-1]
    return received, withdrawals, False


def trader_path(signals, start: pd.Timestamp, cost: float) -> dict:
    limit = start + pd.DateOffset(months=ATTEMPT_MONTHS)
    day, attempts = start, 0
    while attempts < MAX_ATTEMPTS and day < limit:
        attempts += 1
        r = one_challenge(signals, day, cost)
        if r["outcome"] == "funded":
            funded_on = pd.Timestamp(r["phase 2 date"])
            after = signals.index[signals.index > funded_on]
            received, withdrawals, lost = funded_account(signals, after[0], cost)
            refund = FEE if withdrawals > 0 else 0.0
            return {"attempts": attempts, "funded": True, "profit received": received,
                    "refund": refund, "fees paid": attempts * FEE, "account lost": lost,
                    "net": received + refund - attempts * FEE,
                    "net if the firm does not pay": -attempts * FEE}
        # Failed or not concluded: restart the day after the outcome (or after the deadline)
        if r["outcome"] == "failed":
            end = r["phase 2 date"] if r["phase 2"] == "failed" else r["phase 1 date"]
            day = pd.Timestamp(end)
        else:
            day = day + pd.DateOffset(months=24)
        upcoming = signals.index[signals.index > day]
        if len(upcoming) == 0:
            break
        day = upcoming[0]
    return {"attempts": attempts, "funded": False, "profit received": 0.0, "refund": 0.0,
            "fees paid": attempts * FEE, "account lost": False,
            "net": -attempts * FEE, "net if the firm does not pay": -attempts * FEE}


def personal_account(trades_r: pd.DataFrame, start: pd.Timestamp) -> float:
    """Same strategy on a $5,400 personal account, 1% ($54) risk per trade, 48 months."""
    end = start + pd.DateOffset(months=ATTEMPT_MONTHS + FUNDED_MONTHS)
    dates = pd.to_datetime(trades_r["entry_date"])
    r = trades_r.loc[(dates >= start) & (dates < end), "R"].sum()
    return r * 0.01 * PERSONAL_CAPITAL


def summarise(df: pd.DataFrame) -> dict:
    expected = df["net"].mean()
    # With probability P the firm does not pay: profits and refund are lost
    expected_risk = (1 - P_NON_PAYMENT) * df["net"].mean() + P_NON_PAYMENT * df["net if the firm does not pay"].mean()
    return {
        "Paths simulated": len(df),
        "Reach funded %": round(df["funded"].mean() * 100, 1),
        "Average attempts": round(df["attempts"].mean(), 2),
        "Average fees paid $": round(df["fees paid"].mean()),
        "Average profit received $": round(df["profit received"].mean()),
        "Mean net, prop firm $": round(expected),
        "Median net, prop firm $": round(df["net"].median()),
        "Traders losing money, prop firm %": round((df["net"] < 0).mean() * 100, 1),
        f"Mean net if the firm fails to pay in {P_NON_PAYMENT:.0%} of cases $": round(expected_risk),
        "Mean net, $5,400 personal account": round(df["personal"].mean()),
        "Traders losing money, personal account %": round((df["personal"] < 0).mean() * 100, 1),
    }


def plot_economics(tab: pd.DataFrame, path):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(15, 6), sharey=False)
    for ax, strategy in zip(axes, ["SMA long/short", "Buy the Dip"]):
        t = tab.xs(strategy, level="Strategy")
        x = np.arange(len(t))
        ax.bar(x - 0.2, t["Mean net, prop firm $"], 0.4, label="Prop firm (mean net)", color="#d62728")
        ax.bar(x + 0.2, t["Mean net, $5,400 personal account"], 0.4,
               label="\\$5,400 personal account", color="#1f77b4")
        ax.axhline(0, color="black", linewidth=1)
        ax.set_xticks(x, t.index, rotation=30)
        ax.set_title(f"{strategy}: trader's mean net result over 48 months ($)")
        ax.grid(alpha=0.3, axis="y")
        ax.legend()
    fig.suptitle("Prop firm or personal account? Up to 5 fees of \\$1,080, 90% profit split, 12 months funded")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    return fig


def main():
    RESULTS.mkdir(exist_ok=True)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    rows, details = {}, []
    for name, (ticker, cost) in INSTRUMENTS.items():
        prices = load_instrument(ticker)
        first = analysis_start(prices)
        months = pd.period_range(first.to_period("M"), LAST_START, freq="M")
        starts = [prices.index[prices.index >= m.start_time][0] for m in months]
        for strategy, signals in [("SMA long/short", add_signals(prices)),
                                  ("SMA long only", add_signals(prices, long_only=True)),
                                  ("Buy the Dip", add_dip_signals(prices))]:
            print(f"{name} — {strategy}: {len(starts)} paths...")
            cfg_p = Config(initial_capital=200_000.0, daily_loss_limit=1e12, max_loss=1e12,
                           profit_target=1e12, risk_per_trade=RISK, cost_pct=cost,
                           start=str(starts[0].date()), end="2026-05-05")
            tr, _ = run_backtest(signals, cfg_p)
            tr["R"] = tr["pnl"] / RISK
            df = pd.DataFrame([trader_path(signals, d, cost) for d in starts])
            df["personal"] = [personal_account(tr, d) for d in starts]
            df["start"] = [d.date() for d in starts]
            df["instrument"], df["strategy"] = name, strategy
            details.append(df)
            rows[(name, strategy)] = summarise(df)

    tab = pd.DataFrame(rows).T
    tab.index.names = ["Instrument", "Strategy"]
    tab.to_csv(RESULTS / "phase12_economics.csv")
    pd.concat(details).to_csv(RESULTS / "phase12_paths.csv", index=False)
    plot_economics(tab, RESULTS / "phase12_economics.png")
    print("\n=== IS IT WORTH IT FOR THE TRADER? (paths started every month, 2005-2022) ===\n")
    print(tab.to_string())
    print("\nSaved to results/: phase12_economics.csv, phase12_paths.csv, phase12_economics.png")


if __name__ == "__main__":
    main()
