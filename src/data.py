"""
data.py — Download and clean daily price data.

Two ways to get the data:
1. load_yahoo(): downloads daily prices from Yahoo Finance. The default is the gold
   future (GC=F). NOTE: this is a future, not the OANDA XAU/USD spot used in the thesis,
   so backtest numbers will NOT match TradingView exactly.
2. load_csv(): loads a CSV exported from TradingView (or another source) with
   time/open/high/low/close columns. Use it to replicate the thesis OANDA data exactly.

The result is always a pandas DataFrame with:
index = date, columns = open, high, low, close.
"""

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    """Standardise column names and drop empty or duplicated rows."""
    df = df.copy()
    df.columns = [str(c).lower() for c in df.columns]
    df = df[["open", "high", "low", "close"]].astype(float)
    df = df.dropna()
    df = df[~df.index.duplicated(keep="first")]
    df = df.sort_index()
    df.index.name = "date"
    return df


def load_yahoo(ticker: str = "GC=F", start: str = "2021-01-01",
               end: str = "2026-06-01", use_cache: bool = True) -> pd.DataFrame:
    """Download daily prices from Yahoo Finance and cache them in data/.

    The default start (January 2021) is well before the thesis period (May 2022)
    because moving averages need history before they can be computed:
    the SMA 200 used by Buy the Dip needs 200 trading days (about 10 months).
    """
    cache = DATA_DIR / f"{ticker.replace('=', '_')}_{start}_{end}.csv"
    if use_cache and cache.exists():
        return load_csv(cache)

    import yfinance as yf  # imported here: only needed for the download

    raw = yf.download(ticker, start=start, end=end, interval="1d",
                      auto_adjust=False, progress=False)
    if raw.empty:
        raise RuntimeError(f"No data downloaded for {ticker}. Check your connection.")

    # yfinance sometimes returns two-level columns, e.g. ('Close', 'GC=F')
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)

    df = _clean(raw)
    DATA_DIR.mkdir(exist_ok=True)
    df.to_csv(cache)
    return df


def load_csv(path) -> pd.DataFrame:
    """Load a CSV with a date column (time/date) and open/high/low/close columns.

    Also works with TradingView exports, where 'time' is a Unix timestamp in seconds.
    """
    df = pd.read_csv(path)
    df.columns = [c.lower() for c in df.columns]
    date_col = "time" if "time" in df.columns else "date"

    if pd.api.types.is_numeric_dtype(df[date_col]):
        df[date_col] = pd.to_datetime(df[date_col], unit="s")
    else:
        df[date_col] = pd.to_datetime(df[date_col])

    df = df.set_index(date_col)
    df.index = df.index.tz_localize(None) if df.index.tz is not None else df.index
    df.index = df.index.normalize()
    return _clean(df)


# ─── QUICK CHECK ──────────────────────────────────────────────
# "python -m src.data" from the project folder downloads the data and prints a summary.
if __name__ == "__main__":
    prices = load_yahoo()
    print(f"Rows downloaded: {len(prices)}")
    print(f"From {prices.index[0].date()} to {prices.index[-1].date()}")
    print("\nFirst 5 rows:")
    print(prices.head())
    print("\nLast 5 rows:")
    print(prices.tail())
