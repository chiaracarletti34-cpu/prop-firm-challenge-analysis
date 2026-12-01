"""
phase12b_buy_and_hold.py — Prop firm or personal account with a simple Buy & Hold?

Phase 12 showed that, with the strategies of the thesis, most traders lose their fees.
Here the same trader path is repeated with the simplest possible approach: buy $200,000
of the instrument and hold it.

TRADER'S PATH (one per start month, 2005-2022, same rules as phase 12)
1. Pays the $1,080 fee and buys $200,000 of the instrument at the start of each phase:
   phase 1 is passed at +10%, phase 2 (new account) at +5%; the account fails at -10%.
   Each attempt lasts at most 24 months; up to 5 attempts within 36 months.
2. Once funded, holds $200,000 for 12 months; at the end of each month, if the account is
   in profit, withdraws it with a 90% split and resets the position to $200,000. The fee is
   refunded with the first withdrawal; the account is lost at -10% since the last withdrawal
   or with a 5% loss in a single day (FTMO daily loss limit).

FINANCING COST (swap). Holding a $200,000 CFD position for months has a daily financing
cost. It is modelled as an annual cost on the position value, in three scenarios: 0%, 3%, 6%.
(On FTMO, holding positions over the weekend on a funded account requires the Swing account.)

COMPARISON: the same $5,400 (five fees) invested in the instrument without leverage for
48 months, with no financing cost.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from src.phase11_instruments import INSTRUMENTS, analysis_start, load_instrument

RESULTS = Path(__file__).resolve().parent.parent / "results"
FEE, SPLIT = 1_080.0, 0.90
MAX_ATTEMPTS, ATTEMPT_MONTHS, FUNDED_MONTHS = 5, 36, 12
POSITION, MAX_LOSS, DAILY_LOSS = 200_000.0, 20_000.0, 10_000.0
PERSONAL_CAPITAL = MAX_ATTEMPTS * FEE
LAST_START = "2022-05"
COSTS = (0.0, 0.03, 0.06)


def account_pnl(p: pd.DataFrame, entry_price: float, entry_day: pd.Timestamp, cost: float) -> np.ndarray:
    """P&L of a $200,000 long position since entry, net of the financing cost."""
    days = (p.index - entry_day).days.values
    return POSITION * (p["close"].values / entry_price - 1) - POSITION * cost * days / 365


def challenge(prices, start, cost, months=24):
    """Buy & Hold FTMO 2-Step challenge. Returns (outcome, date)."""
    deadline = start + pd.DateOffset(months=months)

    def phase(since, target):
        p = prices.loc[since:deadline]
        if len(p) == 0:
            return "not concluded", deadline
        a = pd.Series(account_pnl(p, p["open"].iloc[0], p.index[0], cost), index=p.index)
        daily = a - a.shift(1).fillna(0.0)
        up, down = a[a >= POSITION * target], a[(a <= -MAX_LOSS) | (daily <= -DAILY_LOSS)]
        if len(up) and (not len(down) or up.index[0] < down.index[0]):
            return "passed", up.index[0]
        if len(down):
            return "failed", down.index[0]
        return "not concluded", deadline

    o1, d1 = phase(start, 0.10)
    if o1 != "passed":
        return o1, d1
    after = prices.index[prices.index > d1]
    if len(after) == 0:
        return "not concluded", deadline
    o2, d2 = phase(after[0], 0.05)
    return ("funded", d2) if o2 == "passed" else (o2, d2)


def funded_account(prices, since, cost):
    """12 months of Buy & Hold on the funded account. Returns (profit received, withdrawals)."""
    p = prices.loc[since: since + pd.DateOffset(months=FUNDED_MONTHS)]
    entry_price, entry_day = p["open"].iloc[0], p.index[0]
    received, withdrawals, last = 0.0, 0, 0.0
    for _, g in p.groupby(p.index.to_period("M")):
        a = account_pnl(g, entry_price, entry_day, cost)
        daily = np.diff(np.r_[last, a])
        last = a[-1]
        if (a <= -MAX_LOSS).any() or (daily <= -DAILY_LOSS).any():
            return received, withdrawals
        if a[-1] > 0:
            received += SPLIT * a[-1]
            withdrawals += 1
            entry_price, entry_day = g["close"].iloc[-1], g.index[-1]
            last = 0.0
    return received, withdrawals


def trader_path(prices, start, cost) -> float:
    limit = start + pd.DateOffset(months=ATTEMPT_MONTHS)
    day, attempts = start, 0
    while attempts < MAX_ATTEMPTS and day < limit:
        attempts += 1
        outcome, date = challenge(prices, day, cost)
        if outcome == "funded":
            received, withdrawals = funded_account(prices, prices.index[prices.index > date][0], cost)
            return received + (FEE if withdrawals else 0.0) - attempts * FEE
        upcoming = prices.index[prices.index > date]
        if len(upcoming) == 0:
            break
        day = upcoming[0]
    return -attempts * FEE


def main():
    RESULTS.mkdir(exist_ok=True)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    rows = {}
    for name, (ticker, _) in INSTRUMENTS.items():
        prices = load_instrument(ticker)
        first = analysis_start(prices)
        months = pd.period_range(first.to_period("M"), LAST_START, freq="M")
        starts = [prices.index[prices.index >= m.start_time][0] for m in months]
        print(f"{name}: {len(starts)} paths...")
        personal = np.array([PERSONAL_CAPITAL * (prices.loc[s: s + pd.DateOffset(months=48), "close"].iloc[-1]
                                                 / prices.loc[s, "open"] - 1) for s in starts])
        row = {"Paths": len(starts), "Personal account mean $": round(personal.mean()),
               "Personal account losing %": round((personal < 0).mean() * 100, 1)}
        for c in COSTS:
            net = np.array([trader_path(prices, s, c) for s in starts])
            row[f"Prop mean $ (swap {c:.0%})"] = round(net.mean())
            row[f"Prop median $ (swap {c:.0%})"] = round(np.median(net))
            row[f"Prop losing % (swap {c:.0%})"] = round((net < 0).mean() * 100, 1)
            row[f"Prop better than personal % (swap {c:.0%})"] = round((net > personal).mean() * 100, 1)
        rows[name] = row
    tab = pd.DataFrame(rows).T
    tab.to_csv(RESULTS / "phase12b_buy_and_hold.csv")
    print("\n=== BUY & HOLD: PROP FIRM OR $5,400 PERSONAL ACCOUNT? (paths started every month, 2005-2022) ===\n")
    print(tab.to_string())
    print("\nSaved: results/phase12b_buy_and_hold.csv")


if __name__ == "__main__":
    main()
