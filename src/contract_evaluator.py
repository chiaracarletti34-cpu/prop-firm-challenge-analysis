"""
contract_evaluator.py — fast engine for the "evaluate your contract" app.

The app lets a trader pick or edit the rules of a prop firm challenge and see how the
thesis strategies (and Buy & Hold) would have done under those rules, starting a new
challenge every month since 2005. It reuses the logic of phases 9, 12, 12b and 16, but
it must answer in a few seconds, so it does not re-run the backtest for every start date.

How it is made fast:
- for each instrument and strategy the backtest is run ONCE over the whole history,
  with a fixed risk of $1 per trade and no rule stops. Because the position size is
  fixed in dollars, the P&L scales exactly with the risk chosen by the user;
- a challenge started on day s uses the change in that equity from s onwards.
  Approximation: a trade already open on day s is kept (in phases 9-16 a new
  backtest started on s, flat). Results are therefore close to, not identical to,
  those of phase 16 (see validate() at the bottom);
- Buy & Hold is computed directly from prices: a long position equal to the account
  size, opened at the start of each phase, with an optional yearly financing cost.

Rules are checked on the daily closing equity, as in phase 16.
"""

from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np
import pandas as pd

from src.backtest import ftmo_config, run_backtest
from src.phase11_instruments import INSTRUMENTS, analysis_start, load_instrument
from src.strategy import add_dip_signals, add_signals

STRATEGIES = ["SMA crossover long/short", "SMA crossover long only", "Buy the Dip", "Buy & Hold"]
LAST_START = "2022-05"   # last month in which a 48-month trader path can start


@dataclass(frozen=True)
class Contract:
    account: float = 200_000.0
    targets: tuple = (0.10, 0.05)     # profit target of each phase, fraction of the account
    daily_loss: float = 0.05
    max_loss: float = 0.10
    trailing: bool = False            # end-of-day trailing maximum loss
    consistency: bool = False         # best day <= 50% of total profit to pass
    fee: float = 1_080.0
    refund: bool = True
    split: float = 0.90


@dataclass(frozen=True)
class Trader:
    risk: float = 2_000.0             # risk per trade in $ (active strategies)
    max_attempts: int = 5
    attempt_months: int = 36
    challenge_months: int = 24
    funded_months: int = 12
    swap: float = 0.0                 # yearly financing cost of Buy & Hold, fraction of the position


TEMPLATES = {
    "FTMO 2-Step": Contract(),
    "FTMO 1-Step": Contract(targets=(0.10,), daily_loss=0.03, trailing=True, consistency=True,
                            fee=999.0, refund=False),
    "2-Step 8%/5% (The5ers High Stakes, FundingPips 2-Step)": Contract(targets=(0.08, 0.05), fee=1_060.0, split=0.80),
    "1-Step, 6% max loss (The5ers Hyper Growth, FundingPips 1-Step)": Contract(
        targets=(0.10,), daily_loss=0.03, max_loss=0.06, fee=1_000.0, refund=False, split=0.80),
}


# ─── Data, computed once per instrument ─────────────────────

@lru_cache(maxsize=None)
def instrument_data(name: str):
    """Prices and, for each active strategy, the daily equity change per $1 of risk."""
    ticker, cost = INSTRUMENTS[name]
    prices = load_instrument(ticker)
    sigs = {"SMA crossover long/short": add_signals(prices),
            "SMA crossover long only": add_signals(prices, long_only=True),
            "Buy the Dip": add_dip_signals(prices)}
    curves = {}
    for s, df in sigs.items():
        cfg = ftmo_config(cost_pct=cost, risk_per_trade=1.0, initial_capital=0.0,
                          profit_target=1e12, max_loss=1e12, daily_loss_limit=1e12,
                          start=str(df.index[0].date()), end=str(df.index[-1].date()))
        _, eq = run_backtest(df, cfg)
        curves[s] = eq.reindex(prices.index).ffill().fillna(0.0).values
    return prices, curves, analysis_start(prices)


class Path:
    """Account equity from any start day, as a fast slice of a precomputed curve."""

    def __init__(self, name: str, strategy: str, contract: Contract, trader: Trader):
        prices, curves, self.first = instrument_data(name)
        self.index = prices.index
        self.contract, self.trader = contract, trader
        if strategy == "Buy & Hold":
            self.close = prices["close"].values
            self.open = prices["open"].values
            self.curve = None
        else:
            self.curve = curves[strategy] * trader.risk

    def equity(self, i: int, j: int) -> np.ndarray:
        """Equity on days i..j-1 of an account opened at the start of day i."""
        a = self.contract.account
        if self.curve is None:   # Buy & Hold: position = account, bought at the open of day i
            days = (self.index[i:j] - self.index[i]).days.values
            return a * self.close[i:j] / self.open[i] - a * self.trader.swap * days / 365
        base = self.curve[i - 1] if i > 0 else 0.0
        return a + self.curve[i:j] - base

    def day(self, ts) -> int:
        return int(self.index.searchsorted(ts))


def first_event(eq: np.ndarray, c: Contract, target: float | None, prev0=None, high0=None):
    """("passed" | "failed" | "open", position) on an equity path starting at c.account.
    prev0 / high0: balance of the previous day and highest balance so far (funded account)."""
    a = c.account
    if len(eq) == 0:
        return "open", 0
    prev0 = a if prev0 is None else prev0
    high0 = a if high0 is None else high0
    prev = np.r_[prev0, eq[:-1]]
    if c.trailing:
        limit = np.maximum(np.maximum.accumulate(np.r_[max(prev0, high0), eq[:-1]]), a) - c.max_loss * a
    else:
        limit = a * (1 - c.max_loss)
    breach = (eq <= limit) | (eq - prev <= -c.daily_loss * a)
    nb = int(np.argmax(breach)) if breach.any() else len(eq)
    if target is None:
        return ("failed", nb) if nb < len(eq) else ("open", len(eq))
    reached = eq >= a * (1 + target)
    if c.consistency:
        best = np.maximum.accumulate(np.maximum(eq - prev, 0))
        reached &= best <= 0.5 * (eq - a)
    npass = int(np.argmax(reached)) if reached.any() else len(eq)
    if npass < nb:
        return "passed", npass
    if nb < len(eq):
        return "failed", nb
    return "open", len(eq)


def challenge(p: Path, i: int):
    """All phases from day i. Returns (outcome, index of the day it ended)."""
    deadline = p.day(p.index[i] + pd.DateOffset(months=p.trader.challenge_months))
    for target in p.contract.targets:
        out, k = first_event(p.equity(i, deadline), p.contract, target)
        if out != "passed":
            return ("failed", i + k) if out == "failed" else ("not concluded", deadline)
        i = i + k + 1
        if i >= deadline:
            return "not concluded", deadline
    return "funded", i - 1


def funded(p: Path, i: int):
    """Funded account from day i with monthly withdrawals. Returns (profit received, withdrawals)."""
    c = p.contract
    end = p.day(p.index[i] + pd.DateOffset(months=p.trader.funded_months))
    if p.curve is None:
        return _funded_buy_and_hold(p, i, end)
    eq = p.equity(i, end) - c.account
    months = p.index[i:end].to_period("M")
    received, n, base = 0.0, 0, 0.0
    prev = high = c.account
    for m in months.unique():
        sel = np.where(months == m)[0]
        acct = c.account + eq[sel] - base
        if first_event(acct, c, None, prev, high)[0] == "failed":
            break
        prev, high = acct[-1], max(high, acct.max())
        if acct[-1] > c.account:
            received += c.split * (acct[-1] - c.account)
            n += 1
            base = eq[sel[-1]]
            prev = high = c.account
    return received, n


def _funded_buy_and_hold(p: Path, i: int, end: int):
    """Buy & Hold on the funded account, as in phase 12b: after each withdrawal the
    position is reset to the account size (otherwise it would keep growing with the price)."""
    c, t = p.contract, p.trader
    months = p.index[i:end].to_period("M")
    entry_price, entry_day = p.open[i], p.index[i]
    received, n = 0.0, 0
    prev = high = c.account
    for m in months.unique():
        sel = i + np.where(months == m)[0]
        days = (p.index[sel] - entry_day).days.values
        acct = c.account * p.close[sel] / entry_price - c.account * t.swap * days / 365
        if first_event(acct, c, None, prev, high)[0] == "failed":
            break
        prev, high = acct[-1], max(high, acct.max())
        if acct[-1] > c.account:
            received += c.split * (acct[-1] - c.account)
            n += 1
            entry_price, entry_day = p.close[sel[-1]], p.index[sel[-1]]
            prev = high = c.account
    return received, n


def trader_net(p: Path, i: int) -> dict:
    limit = p.day(p.index[i] + pd.DateOffset(months=p.trader.attempt_months))
    c, attempts = p.contract, 0
    while attempts < p.trader.max_attempts and i < limit:
        attempts += 1
        out, k = challenge(p, i)
        if out == "funded":
            received, n = funded(p, k + 1)
            refund = c.fee if (c.refund and n) else 0.0
            return {"net": received + refund - attempts * c.fee, "funded": True, "attempts": attempts,
                    "fees": attempts * c.fee, "received": received}
        i = k + 1
        if i >= len(p.index):
            break
    return {"net": -attempts * c.fee, "funded": False, "attempts": attempts,
            "fees": attempts * c.fee, "received": 0.0}


def personal_net(p: Path, i: int, deposit: float) -> float:
    """Same strategy on a personal account of `deposit` dollars for the same 48 months,
    risking 1% of the deposit per trade (Buy & Hold: the deposit is invested, no leverage)."""
    t = p.trader
    j = p.day(p.index[i] + pd.DateOffset(months=t.attempt_months + t.funded_months))
    if p.curve is None:
        return deposit * (p.close[j - 1] / p.open[i] - 1)
    per_dollar = p.curve / t.risk
    return 0.01 * deposit * (per_dollar[j - 1] - (per_dollar[i - 1] if i else 0.0))


def month_starts(p: Path, last: str):
    months = pd.period_range(p.first.to_period("M"), last, freq="M")
    return [p.day(m.start_time) for m in months]


def evaluate(name: str, strategy: str, contract: Contract, trader: Trader = Trader()) -> dict:
    """Everything the app shows, for one instrument, strategy and contract."""
    p = Path(name, strategy, contract, trader)
    starts = month_starts(p, LAST_START)
    deposit = trader.max_attempts * contract.fee
    rows = []
    for i in starts:
        ch, _ = challenge(p, i)
        r = trader_net(p, i)
        rows.append({"start": p.index[i], "challenge": ch, **r, "personal": personal_net(p, i, deposit)})
    df = pd.DataFrame(rows)
    funded_share = (df["challenge"] == "funded").mean()
    return {
        "paths": df,
        "deposit": deposit,
        "funded_first": funded_share,
        "failed_first": (df["challenge"] == "failed").mean(),
        "open_first": (df["challenge"] == "not concluded").mean(),
        "funded_any": df["funded"].mean(),
        "fees_per_funded": contract.fee / funded_share if funded_share else np.inf,
        "mean_net": df["net"].mean(),
        "median_net": df["net"].median(),
        "losing": (df["net"] < 0).mean(),
        "mean_personal": df["personal"].mean(),
        "prop_better": (df["net"] > df["personal"]).mean(),
    }


def validate():
    """Compare with phase 16 (exact backtest restarted on every start date)."""
    ref = pd.read_csv("results/phase16_rules_economics.csv")
    names = dict(zip(["FTMO 2-Step", "FTMO 1-Step", "2-Step 8%/5% (The5ers, FundingPips)",
                      "Tight 1-Step 10%, max loss 6%"], TEMPLATES))
    strat = {"SMA long/short": "SMA crossover long/short", "SMA long only": "SMA crossover long only",
             "Buy the Dip": "Buy the Dip"}
    out = []
    for _, r in ref.iterrows():
        res = evaluate(r["Instrument"], strat[r["Strategy"]], TEMPLATES[names[r["Rules"]]])
        out.append({"Instrument": r["Instrument"], "Strategy": r["Strategy"], "Rules": r["Rules"][:12],
                    "losing ph16": r["Traders losing money %"], "losing app": round(res["losing"] * 100, 1),
                    "mean ph16": r["Mean net $"], "mean app": round(res["mean_net"])})
    return pd.DataFrame(out)


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    v = validate()
    print(v.to_string())
    print("mean abs diff losing pp:", (v["losing ph16"] - v["losing app"]).abs().mean())
