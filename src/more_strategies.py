"""
more_strategies.py — well-known strategies for the "evaluate your contract" app.

Every function returns the prices with two boolean columns, long_signal and
short_signal, computed on the close: the backtest opens the trade at the next open,
with the stop loss and take profit chosen in the app. Signals are events (the day the
condition starts), so a strategy does not re-enter every day while the condition holds.
"""

import numpy as np
import pandas as pd


def _events(df, long_cond, short_cond, long_only):
    df = df.copy()
    df["long_signal"] = (long_cond & ~long_cond.shift(1, fill_value=False)).fillna(False)
    short = (short_cond & ~short_cond.shift(1, fill_value=False)).fillna(False)
    df["short_signal"] = False if long_only else short
    return df


def sma_cross(prices, fast=14, slow=28, long_only=False):
    """Moving-average crossover (the thesis uses 14/28; the 'golden cross' is 50/200)."""
    f, s = prices["close"].rolling(fast).mean(), prices["close"].rolling(slow).mean()
    return _events(prices, f > s, f < s, long_only)


def rsi(prices, period=14, low=30, high=70, long_only=False):
    """RSI mean reversion: buy when RSI falls below `low`, sell when it rises above `high`."""
    d = prices["close"].diff()
    up = d.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    down = (-d.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    r = 100 - 100 / (1 + up / down.replace(0, np.nan))
    return _events(prices, r < low, r > high, long_only)


def bollinger(prices, period=20, width=2.0, long_only=False):
    """Bollinger bands mean reversion: buy below the lower band, sell above the upper band."""
    m = prices["close"].rolling(period).mean()
    sd = prices["close"].rolling(period).std()
    return _events(prices, prices["close"] < m - width * sd, prices["close"] > m + width * sd, long_only)


def donchian(prices, period=20, long_only=False):
    """Donchian / Turtle breakout: buy on a new `period`-day high, sell on a new low."""
    hi = prices["high"].rolling(period).max().shift(1)
    lo = prices["low"].rolling(period).min().shift(1)
    return _events(prices, prices["close"] > hi, prices["close"] < lo, long_only)


def macd(prices, fast=12, slow=26, signal=9, long_only=False):
    """MACD: buy when the MACD line crosses above its signal line, sell when it crosses below."""
    line = prices["close"].ewm(span=fast, adjust=False).mean() - prices["close"].ewm(span=slow, adjust=False).mean()
    sig = line.ewm(span=signal, adjust=False).mean()
    return _events(prices, line > sig, line < sig, long_only)


def buy_the_dip(prices, dip=3.0, lookback=20, trend=200, long_only=True):
    """Thesis Buy the Dip: buy when the price is `dip`% below its `lookback`-day high
    and above its `trend`-day moving average."""
    high = prices["high"].rolling(lookback).max()
    dip_pct = (high - prices["close"]) / high * 100
    cond = (dip_pct >= dip) & (prices["close"] > prices["close"].rolling(trend).mean())
    df = prices.copy()
    df["long_signal"] = cond.fillna(False)
    df["short_signal"] = False
    return df


# name -> (function, {parameter: default}, can trade short?)
CATALOGUE = {
    "SMA crossover 14/28 (thesis)": (sma_cross, {"fast": 14, "slow": 28}, True),
    "Golden cross 50/200": (sma_cross, {"fast": 50, "slow": 200}, True),
    "Buy the Dip (thesis)": (buy_the_dip, {"dip": 3.0, "lookback": 20, "trend": 200}, False),
    "RSI mean reversion": (rsi, {"period": 14, "low": 30, "high": 70}, True),
    "Bollinger bands": (bollinger, {"period": 20, "width": 2.0}, True),
    "Donchian breakout (Turtle)": (donchian, {"period": 20}, True),
    "MACD crossover": (macd, {"fast": 12, "slow": 26, "signal": 9}, True),
}
