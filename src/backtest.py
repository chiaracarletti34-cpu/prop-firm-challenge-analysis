"""
backtest.py — Backtest engine for Strategy X (thesis, ch. 3.2).

Replicates the logic of the Pine Script used in the thesis on TradingView:
- initial capital $20,000 (= maximum loss of a $200,000 FTMO account)
- entry on the SMA 14/28 signal (computed in strategy.py)
- stop loss -1% and take profit +3%, computed on the close of the signal day
- one open position at a time
- fixed quantity of 1 ounce (as in the thesis)
- trading blocked after the daily loss limit (with ftmo_config the daily loss ends the
  challenge, as at FTMO), positions closed at the profit target

HOW IT WORKS, DAY BY DAY (like TradingView's "broker emulator"):
1. At the open, orders decided the day before are filled (new entry or forced exit).
2. During the day the engine checks whether the price hit the stop loss or the take
   profit. With daily candles the order of events is unknown, so it uses TradingView's
   rule: if the high is closer to the open than the low, price is assumed to go up
   first (open -> high -> low -> close), otherwise down first.
3. At the close, equity and prop firm rules are updated; if there is a signal and no
   open position, an entry is prepared for the next day's open.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.strategy import THESIS_END, THESIS_START


@dataclass
class Config:
    """All backtest parameters in one place (thesis values)."""
    initial_capital: float = 20_000.0
    stop_loss_pct: float = 0.01        # -1%
    take_profit_pct: float = 0.03      # +3%
    daily_loss_limit: float = 1_000.0  # 5% of $20,000 (thesis, Table 10)
    max_loss: float = 2_000.0          # 10% of $20,000 (thesis, Table 10)
    profit_target: float = 2_000.0     # +10% of $20,000
    qty: float = 1.0                   # ounces per trade (thesis: 1)
    start: str = THESIS_START
    end: str = THESIS_END
    # Phase 7 — if set, quantity is not fixed: it is sized to lose this amount if the
    # stop loss is hit (e.g. $2,000 = 1% of $200,000, Strategy X)
    risk_per_trade: float | None = None
    # Phase 7 — round-trip transaction costs (spread + commissions)
    # as a % of position value (e.g. 0.0003 = 0.03%)
    cost_pct: float = 0.0
    # FTMO rule: a daily loss at or beyond the limit ends the challenge (no more trades).
    # False keeps TradingView's behaviour used in the thesis replication: trading is only
    # blocked for the rest of that day.
    daily_loss_ends: bool = False


def ftmo_config(**overrides) -> Config:
    """The real rules of the $200,000 FTMO challenge (thesis, Table 7), with Strategy X
    sizing: $2,000 risk (1% of the account) per trade.

    With 1 ounce and $20,000 (the thesis setup) the risk per trade was about $15-100,
    so the +10% target could not be reached.
    """
    base = dict(initial_capital=200_000.0, daily_loss_limit=10_000.0,
                max_loss=20_000.0, profit_target=20_000.0, risk_per_trade=2_000.0,
                daily_loss_ends=True)
    base.update(overrides)
    return Config(**base)


def _exit_price(side, open_, high, low, sl, tp):
    """Check whether the candle hits SL or TP.

    Returns (price, reason), or (None, None) if the position stays open.
    """
    # Gap: the price opens beyond the stop or target -> filled at the open
    if side == "long":
        if open_ <= sl:
            return open_, "SL"
        if open_ >= tp:
            return open_, "TP"
    else:
        if open_ >= sl:
            return open_, "SL"
        if open_ <= tp:
            return open_, "TP"

    # Path inside the candle (TradingView's rule)
    up_first = (high - open_) <= (open_ - low)
    level_up = tp if side == "long" else sl      # level reached going up
    level_down = sl if side == "long" else tp    # level reached going down
    hits_up = high >= level_up
    hits_down = low <= level_down

    if up_first:
        if hits_up:
            return level_up, ("TP" if side == "long" else "SL")
        if hits_down:
            return level_down, ("SL" if side == "long" else "TP")
    else:
        if hits_down:
            return level_down, ("SL" if side == "long" else "TP")
        if hits_up:
            return level_up, ("TP" if side == "long" else "SL")
    return None, None


def run_backtest(df: pd.DataFrame, cfg: Config = Config()):
    """Run the backtest on a table of prices and signals (output of add_signals).

    Returns:
    - trades: one trade per row
    - equity: daily equity (balance + open P&L)
    """
    start = pd.Timestamp(cfg.start)
    end = pd.Timestamp(cfg.end)

    balance = cfg.initial_capital   # updated only when a trade closes
    position = None                 # dict describing the open trade, or None
    entry_order = None              # entry decided yesterday, filled at today's open
    forced_exit = None              # reason for an exit to fill at the open
    blocked_today = False
    target_hit = False
    account_lost = False
    equity_yesterday = cfg.initial_capital

    trades, equity = [], {}

    def close(day, price, reason):
        nonlocal balance, position
        sign = 1 if position["side"] == "long" else -1
        pnl = sign * (price - position["entry_price"]) * position["qty"]
        pnl -= cfg.cost_pct * position["entry_price"] * position["qty"]  # costs
        balance += pnl
        trades.append({**position, "exit_date": day, "exit_price": price,
                       "reason": reason, "pnl": pnl})
        position = None

    for day, r in df.iterrows():
        o, h, l, c = r["open"], r["high"], r["low"], r["close"]
        blocked_today = False  # the daily limit resets every day

        # ── 1. ORDERS AT THE OPEN ───────────────────────────────
        if forced_exit and position:
            close(day, o, forced_exit)
        forced_exit = None

        if entry_order and position is None:
            position = {"side": entry_order["side"], "entry_date": day,
                        "entry_price": o, "qty": entry_order["qty"],
                        "sl": entry_order["sl"], "tp": entry_order["tp"]}
        entry_order = None

        # ── 2. STOP LOSS / TAKE PROFIT DURING THE DAY ───────────
        if position:
            price, reason = _exit_price(position["side"], o, h, l,
                                        position["sl"], position["tp"])
            if price is not None:
                close(day, price, reason)

        # ── 3. AT THE CLOSE: EQUITY AND PROP FIRM RULES ─────────
        open_pnl = 0.0
        if position:
            sign = 1 if position["side"] == "long" else -1
            open_pnl = sign * (c - position["entry_price"]) * position["qty"]
        eq = balance + open_pnl
        equity[day] = eq

        if eq - equity_yesterday <= -cfg.daily_loss_limit:
            blocked_today = True
            if cfg.daily_loss_ends:
                account_lost = True
        if eq <= cfg.initial_capital - cfg.max_loss:
            account_lost = True
        if eq >= cfg.initial_capital + cfg.profit_target:
            target_hit = True
        equity_yesterday = eq

        if position and (target_hit or account_lost):
            forced_exit = "TARGET" if target_hit else "LOSS LIMIT"
        if position and day > end:
            forced_exit = "END OF PERIOD"

        # New signal: only inside the period, with no open position and no blocks
        can_trade = (start <= day <= end and position is None
                     and not blocked_today and not target_hit and not account_lost)
        # Stop loss and take profit in %: fixed (thesis) or, if the signals have an
        # "sl_pct" column (phase 11, volatility-adjusted version), different every day.
        # The risk/reward ratio always stays the one in cfg (e.g. 1:3).
        sl_pct = r.get("sl_pct", np.nan)
        if not sl_pct or np.isnan(sl_pct):
            sl_pct = cfg.stop_loss_pct
        tp_pct = sl_pct * cfg.take_profit_pct / cfg.stop_loss_pct

        # Quantity: fixed (thesis) or sized to risk cfg.risk_per_trade.
        # Today's close is used: the real entry price (tomorrow's open) is not known
        # yet, as in reality.
        if cfg.risk_per_trade:
            qty = cfg.risk_per_trade / (c * sl_pct)
        else:
            qty = cfg.qty
        if can_trade and r["long_signal"]:
            entry_order = {"side": "long", "qty": qty, "sl": c * (1 - sl_pct),
                           "tp": c * (1 + tp_pct)}
        elif can_trade and r["short_signal"]:
            entry_order = {"side": "short", "qty": qty, "sl": c * (1 + sl_pct),
                           "tp": c * (1 - tp_pct)}

    # If the data end with a position still open, close it at the last price
    if position:
        close(df.index[-1], df["close"].iloc[-1], "END OF DATA")
        equity[df.index[-1]] = balance

    # Columns are always present, even if the strategy made no trades
    columns = ["side", "entry_date", "entry_price", "qty", "sl", "tp",
               "exit_date", "exit_price", "reason", "pnl"]
    trades = pd.DataFrame(trades, columns=columns)
    equity = pd.Series(equity, name="equity")
    return trades, equity


def summary(trades: pd.DataFrame, cfg: Config = Config()) -> dict:
    """Headline backtest numbers (the full metrics are in metrics.py)."""
    if trades.empty:
        return {"trades": 0}
    wins = trades[trades["pnl"] > 0]
    losses = trades[trades["pnl"] <= 0]
    return {
        "trades": len(trades),
        "long": int((trades["side"] == "long").sum()),
        "short": int((trades["side"] == "short").sum()),
        "won": len(wins),
        "lost": len(losses),
        "win_rate_%": round(len(wins) / len(trades) * 100, 2),
        "net_pnl_$": round(float(trades["pnl"].sum()), 2),
        "net_pnl_%": round(float(trades["pnl"].sum()) / cfg.initial_capital * 100, 2),
        "profit_factor": round(float(wins["pnl"].sum() / abs(losses["pnl"].sum())), 3)
                         if len(losses) and losses["pnl"].sum() != 0 else float("inf"),
    }


# ─── QUICK CHECK ──────────────────────────────────────────────
# "python -m src.backtest": runs both SMA variants and prints the headline results.
if __name__ == "__main__":
    from pathlib import Path

    from src.data import load_yahoo
    from src.strategy import add_signals

    prices = load_yahoo()
    results_dir = Path(__file__).resolve().parent.parent / "results"

    for name, long_only in [("Long/Short", False), ("Long Only", True)]:
        signals = add_signals(prices, long_only=long_only)
        trades, equity = run_backtest(signals)

        print(f"\n===== {name.upper()} =====")
        for key, value in summary(trades).items():
            print(f"  {key:<15} {value}")

        file = results_dir / f"trades_{name.lower().replace('/', '_').replace(' ', '_')}.csv"
        trades.to_csv(file, index=False)
        print(f"Trade list saved to: {file.name}")
