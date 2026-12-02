"""
custom_strategy.py — a strategy built by the user on TradingView, read from its trade list.

On TradingView: open the strategy on a daily chart, then Strategy Tester ->
List of trades -> Export (CSV). The app reads that file and replays the trades
under the rules of the chosen prop firm contract.

How the trades are turned into an equity curve:
- each trade risks the same amount: the position is sized so that a move equal to
  the stop loss (in % of the entry price, set by the user) costs exactly the risk;
- the result of the trade comes from its entry and exit prices, minus the same
  transaction cost used for the other strategies on that market;
- while the trade is open, its value follows the daily closes of the market chosen
  in the app (rescaled so that the entry day opens at the trade's entry price), so
  the daily and maximum loss limits are checked day by day as for the other strategies. On the exit day the
  trade closes exactly at its exit price.

Also accepted: a simple CSV with the columns side, entry_date, entry_price,
exit_date, exit_price (side = long/short), like data/tradingview/.
"""

import io

import numpy as np
import pandas as pd


def _col(df, *starts):
    for c in df.columns:
        if any(str(c).strip().lower().startswith(s) for s in starts):
            return c
    return None


def read_trades(data) -> pd.DataFrame:
    """TradingView 'List of trades' export (or the simple format) -> one row per closed trade:
    direction (+1 long, -1 short), entry_date, entry_price, exit_date, exit_price."""
    if isinstance(data, (bytes, bytearray)):
        data = io.BytesIO(data)
    raw = pd.read_csv(data, sep=None, engine="python", encoding="utf-8-sig")
    raw.columns = [str(c).strip() for c in raw.columns]

    if {"side", "entry_date", "entry_price", "exit_date", "exit_price"} <= set(raw.columns):
        out = pd.DataFrame({
            "direction": np.where(raw["side"].str.lower().str.startswith("s"), -1, 1),
            "entry_date": pd.to_datetime(raw["entry_date"]),
            "entry_price": raw["entry_price"].astype(float),
            "exit_date": pd.to_datetime(raw["exit_date"]),
            "exit_price": raw["exit_price"].astype(float),
        })
    else:
        n, typ, date, price = (_col(raw, "trade"), _col(raw, "type"),
                               _col(raw, "date"), _col(raw, "price"))
        sig = _col(raw, "signal")
        if None in (n, typ, date, price):
            raise ValueError("This does not look like a TradingView 'List of trades' export: "
                             "the columns Trade #, Type, Date/Time and Price are needed.")
        df = raw[[n, typ, date, price] + ([sig] if sig else [])].copy()
        df.columns = ["n", "type", "date", "price"] + (["signal"] if sig else [])
        df["type"] = df["type"].astype(str).str.lower()
        df["date"] = pd.to_datetime(df["date"])
        df["price"] = pd.to_numeric(df["price"].astype(str).str.replace(",", ""), errors="coerce")
        rows = []
        for _, g in df.groupby("n", sort=False):
            entry = g[g["type"].str.startswith("entry")]
            exit_ = g[g["type"].str.startswith("exit")]
            if entry.empty or exit_.empty:
                continue
            if "signal" in g and str(exit_["signal"].iloc[0]).strip().lower() == "open":
                continue                                  # trade still open at the end of the data
            rows.append({
                "direction": -1 if "short" in entry["type"].iloc[0] else 1,
                "entry_date": entry["date"].iloc[0], "entry_price": entry["price"].iloc[0],
                "exit_date": exit_["date"].iloc[0], "exit_price": exit_["price"].iloc[0],
            })
        out = pd.DataFrame(rows)

    if out.empty:
        raise ValueError("No closed trades found in the file.")
    for c in ("entry_date", "exit_date"):
        out[c] = out[c].dt.tz_localize(None) if out[c].dt.tz is not None else out[c]
        out[c] = out[c].dt.normalize()
    out = out.dropna().sort_values("entry_date").reset_index(drop=True)
    return out


def as_key(trades: pd.DataFrame) -> tuple:
    """Hashable version of the trades, so that results can be cached."""
    return tuple((int(r.direction), str(r.entry_date.date()), float(r.entry_price),
                  str(r.exit_date.date()), float(r.exit_price)) for r in trades.itertuples())


class CustomCurves:
    """Daily equity per $1 of risk for any start day, with the account flat at the start:
    only trades opened on or after the start day count."""

    def __init__(self, index: pd.DatetimeIndex, open_: np.ndarray, close: np.ndarray, trades: tuple,
                 stop: float, cost_pct: float):
        self.n = len(index)
        self.parts = []                                    # (entry day, cumulative P&L from entry day on)
        for direction, ed, ep, xd, xp in trades:
            d0 = index.searchsorted(pd.Timestamp(ed))
            d1 = min(index.searchsorted(pd.Timestamp(xd)), self.n - 1)
            if d0 >= self.n:
                continue
            d1 = max(d1, d0)
            units = 1.0 / (ep * stop)                      # position size for $1 of risk
            k = ep / open_[d0]                             # market rescaled to the trade's prices
            path = direction * (close[d0:d1] * k - ep) * units
            final = direction * (xp - ep) * units - cost_pct / stop
            self.parts.append((d0, d1, np.r_[path, final]))
        self.entries = np.array([p[0] for p in self.parts], dtype=int)
        self.first_day = int(self.entries.min()) if len(self.entries) else self.n
        self.last_day = max((p[1] for p in self.parts), default=0)
        self._cache = {}

    def fresh(self, i: int) -> np.ndarray:
        if i not in self._cache:
            out, step = np.zeros(self.n), np.zeros(self.n + 1)
            for d0, d1, vals in self.parts:
                if d0 >= i:
                    out[d0:d1 + 1] += vals
                    step[d1 + 1] += vals[-1]            # the result stays after the exit
            self._cache[i] = out + np.cumsum(step[:-1])
        return self._cache[i]
