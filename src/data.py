"""
data.py — Scarica e prepara i prezzi giornalieri dell'oro.

Due modi per ottenere i dati:
1. load_yahoo(): scarica da Yahoo Finance il future sull'oro (GC=F).
   ATTENZIONE: è un future, non lo spot XAU/USD di OANDA usato nella tesi,
   quindi i numeri del backtest NON saranno identici a quelli di TradingView.
2. load_csv(): carica un CSV esportato da TradingView (o da altre fonti)
   con colonne time/open/high/low/close. Serve per replicare esattamente
   i dati OANDA della tesi.

Il risultato è sempre una tabella pandas (DataFrame) con:
indice = data, colonne = open, high, low, close.
"""

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    """Uniforma i nomi delle colonne e toglie righe vuote o duplicate."""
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
    """Scarica i prezzi giornalieri da Yahoo Finance e li salva in data/.

    Si parte da gennaio 2021, molto prima del periodo della tesi (maggio 2022),
    perché le medie mobili hanno bisogno di storico prima di essere calcolabili:
    la SMA 200 della Buy the Dip richiede 200 giorni di borsa (circa 10 mesi).
    """
    cache = DATA_DIR / f"{ticker.replace('=', '_')}_{start}_{end}.csv"
    if use_cache and cache.exists():
        return load_csv(cache)

    import yfinance as yf  # importato qui: serve solo per il download

    raw = yf.download(ticker, start=start, end=end, interval="1d",
                      auto_adjust=False, progress=False)
    if raw.empty:
        raise RuntimeError(f"Nessun dato scaricato per {ticker}. Controlla la connessione.")

    # yfinance a volte restituisce colonne su due livelli (es. ('Close', 'GC=F'))
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)

    df = _clean(raw)
    DATA_DIR.mkdir(exist_ok=True)
    df.to_csv(cache)
    return df


def load_csv(path) -> pd.DataFrame:
    """Carica un CSV con colonna data (time/date) e colonne open/high/low/close.

    Funziona anche con l'export di TradingView, dove la colonna 'time'
    è un timestamp Unix in secondi.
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


# ─── PROVA RAPIDA ─────────────────────────────────────────────
# Lanciando "python -m src.data" dalla cartella del progetto,
# scarica i dati e mostra un riepilogo per controllare che sia tutto a posto.
if __name__ == "__main__":
    prezzi = load_yahoo()
    print(f"Righe scaricate: {len(prezzi)}")
    print(f"Dal {prezzi.index[0].date()} al {prezzi.index[-1].date()}")
    print("\nPrime 5 righe:")
    print(prezzi.head())
    print("\nUltime 5 righe:")
    print(prezzi.tail())
