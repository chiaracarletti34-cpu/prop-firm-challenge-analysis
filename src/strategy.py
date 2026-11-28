"""
strategy.py — Entry signals.

SMA 14/28 crossover (same logic as the thesis Pine Script):
- SMA 14 = average of the last 14 closes ("fast" average)
- SMA 28 = average of the last 28 closes ("slow" average)
- LONG signal  when SMA 14 crosses ABOVE SMA 28 (Pine Script ta.crossover)
- SHORT signal when SMA 14 crosses BELOW SMA 28 (Pine Script ta.crossunder)

Buy the Dip (extension of the thesis, §3.2.3): see add_dip_signals.

This module computes signals ONLY. What happens after a signal (entry, stop loss,
take profit, prop firm rules) is handled by backtest.py.
"""

import pandas as pd

# Period analysed in the thesis
THESIS_START = "2022-05-06"
THESIS_END = "2026-05-05"


def add_signals(prices: pd.DataFrame, fast: int = 14, slow: int = 28,
                long_only: bool = False) -> pd.DataFrame:
    """Add moving averages and crossover signals to a price table.

    Parameters
    ----------
    prices    : table with at least a 'close' column
    fast      : length of the fast average (14 in the thesis)
    slow      : length of the slow average (28 in the thesis)
    long_only : if True, short signals are switched off (Long Only variant)

    Returns a COPY of the table with 4 extra columns:
    sma_fast, sma_slow, long_signal, short_signal (True/False)
    """
    df = prices.copy()

    # rolling(n).mean() = simple moving average over the last n days.
    # The first n-1 days stay empty (NaN): there is not enough data yet.
    df["sma_fast"] = df["close"].rolling(fast).mean()
    df["sma_slow"] = df["close"].rolling(slow).mean()

    # shift(1) = the previous day's value.
    # Upward cross: today fast > slow, yesterday fast <= slow.
    # This is exactly the definition of ta.crossover in Pine Script.
    above_today = df["sma_fast"] > df["sma_slow"]
    below_today = df["sma_fast"] < df["sma_slow"]
    above_yesterday = df["sma_fast"].shift(1) > df["sma_slow"].shift(1)
    below_yesterday = df["sma_fast"].shift(1) < df["sma_slow"].shift(1)

    df["long_signal"] = above_today & ~above_yesterday
    df["short_signal"] = below_today & ~below_yesterday

    # No signal on days when the averages do not exist yet
    missing = df["sma_fast"].shift(1).isna() | df["sma_slow"].shift(1).isna()
    df.loc[missing, ["long_signal", "short_signal"]] = False

    if long_only:
        df["short_signal"] = False

    return df


def add_dip_signals(prices: pd.DataFrame, dip_pct: float = 3.0, lookback: int = 20,
                    sma_len: int = 200) -> pd.DataFrame:
    """Buy the Dip signals (extension of the thesis, §3.2.3).

    Rule (same parameters as the Pine Script prepared in June 2026):
    - recent high = highest price of the last `lookback` days (20)
    - dip % = (recent high - close) / recent high x 100
    - LONG signal when dip % >= `dip_pct` (3%) AND the close is above the SMA 200,
      i.e. buy a correction only while the long-term trend is still up
    - no short signals

    Output columns have the same names as add_signals, so backtest.py works unchanged.

    Unlike the crossover, this is NOT a one-day event but a condition that can stay
    true for several days. Since only one position is held at a time, if the condition
    is still true when a trade closes, a new trade opens the next day.
    """
    df = prices.copy()
    df["recent_high"] = df["high"].rolling(lookback).max()
    df["dip_pct"] = (df["recent_high"] - df["close"]) / df["recent_high"] * 100
    df["sma_trend"] = df["close"].rolling(sma_len).mean()

    df["long_signal"] = (df["dip_pct"] >= dip_pct) & (df["close"] > df["sma_trend"])
    df["short_signal"] = False
    return df


def add_atr_stops(signals: pd.DataFrame, n: int = 14, multiple: float = 1.0) -> pd.DataFrame:
    """Stop loss adapted to each instrument's volatility (phase 11).

    ATR (Average True Range) = average daily range over the last `n` days, including
    opening gaps. The stop loss becomes `multiple` x ATR, as a % of price (column
    "sl_pct"); the take profit stays 3 times the stop.

    Why: SL 1% / TP 3% suit gold, which moves about 1% a day, but on EUR/USD (about
    0.5% a day) a 3% take profit takes weeks, while on Bitcoin (3-4% a day) a 1% stop
    is hit almost immediately.
    """
    df = signals.copy()
    prev_close = df["close"].shift(1)
    true_range = pd.concat([df["high"] - df["low"],
                            (df["high"] - prev_close).abs(),
                            (df["low"] - prev_close).abs()], axis=1).max(axis=1)
    df["sl_pct"] = multiple * true_range.rolling(n).mean() / df["close"]
    return df


def plot_signals(df: pd.DataFrame, path=None, start: str = THESIS_START,
                 end: str = THESIS_END):
    """Price chart with the two averages and the signals (arrows)."""
    import matplotlib.pyplot as plt

    d = df.loc[start:end]
    fig, ax = plt.subplots(figsize=(13, 6))
    ax.plot(d.index, d["close"], color="#9aa0a6", linewidth=1, label="Close")
    ax.plot(d.index, d["sma_fast"], color="orange", linewidth=1.5, label="SMA 14")
    ax.plot(d.index, d["sma_slow"], color="#1f77b4", linewidth=1.5, label="SMA 28")

    lg = d[d["long_signal"]]
    sh = d[d["short_signal"]]
    ax.scatter(lg.index, lg["close"], marker="^", s=70, color="green", label="Long signal", zorder=3)
    ax.scatter(sh.index, sh["close"], marker="v", s=70, color="red", label="Short signal", zorder=3)

    ax.set_title("Gold — SMA 14/28 crossover signals")
    ax.set_ylabel("USD per ounce")
    ax.legend(loc="upper left")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
    return fig


# ─── QUICK CHECK ──────────────────────────────────────────────
# "python -m src.strategy": computes the signals, counts them and saves the chart.
if __name__ == "__main__":
    from pathlib import Path

    from src.data import load_yahoo

    prices = load_yahoo()
    signals = add_signals(prices)
    period = signals.loc[THESIS_START:THESIS_END]

    n_long = int(period["long_signal"].sum())
    n_short = int(period["short_signal"].sum())
    print(f"Period: {THESIS_START} - {THESIS_END}")
    print(f"Long signals:  {n_long}")
    print(f"Short signals: {n_short}")
    print(f"Total:         {n_long + n_short}")

    print("\nFirst 10 signals:")
    rows = period[period["long_signal"] | period["short_signal"]]
    for day, row in rows.head(10).iterrows():
        kind = "LONG " if row["long_signal"] else "SHORT"
        print(f"  {day.date()}  {kind}  close {row['close']:.2f}")

    out = Path(__file__).resolve().parent.parent / "results" / "sma_signals.png"
    plot_signals(signals, path=out)
    print(f"\nChart saved to: {out}")
