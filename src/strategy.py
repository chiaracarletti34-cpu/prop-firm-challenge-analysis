"""
strategy.py — Segnali della strategia SMA 14/28 crossover.

È la stessa logica del Pine Script della tesi:
- SMA 14 = media dei prezzi di chiusura degli ultimi 14 giorni (media "veloce")
- SMA 28 = media dei prezzi di chiusura degli ultimi 28 giorni (media "lenta")
- Segnale LONG  quando la SMA 14 incrocia la SMA 28 verso l'ALTO  (ta.crossover)
- Segnale SHORT quando la SMA 14 incrocia la SMA 28 verso il BASSO (ta.crossunder)

Qui calcoliamo SOLO i segnali. Cosa succede dopo il segnale
(entrata, stop loss, take profit, regole della prop firm) lo gestisce backtest.py.
"""

import pandas as pd

# Periodo analizzato nella tesi
DATA_INIZIO = "2022-05-06"
DATA_FINE = "2026-05-05"


def add_signals(prezzi: pd.DataFrame, fast: int = 14, slow: int = 28,
                long_only: bool = False) -> pd.DataFrame:
    """Aggiunge alla tabella dei prezzi le medie mobili e i segnali.

    Parametri
    ---------
    prezzi    : tabella con almeno la colonna 'close'
    fast      : giorni della media veloce (14 nella tesi)
    slow      : giorni della media lenta (28 nella tesi)
    long_only : se True, i segnali short vengono spenti (variante Long Only)

    Restituisce una COPIA della tabella con 4 colonne in più:
    sma_fast, sma_slow, long_signal, short_signal (True/False)
    """
    df = prezzi.copy()

    # rolling(n).mean() = media mobile semplice sugli ultimi n giorni.
    # I primi n-1 giorni restano vuoti (NaN): non ci sono abbastanza dati.
    df["sma_fast"] = df["close"].rolling(fast).mean()
    df["sma_slow"] = df["close"].rolling(slow).mean()

    # shift(1) = il valore del giorno PRIMA.
    # Incrocio verso l'alto: oggi veloce > lenta, ieri veloce <= lenta.
    # È esattamente la definizione di ta.crossover in Pine Script.
    sopra_oggi = df["sma_fast"] > df["sma_slow"]
    sotto_oggi = df["sma_fast"] < df["sma_slow"]
    sopra_ieri = df["sma_fast"].shift(1) > df["sma_slow"].shift(1)
    sotto_ieri = df["sma_fast"].shift(1) < df["sma_slow"].shift(1)

    df["long_signal"] = sopra_oggi & ~sopra_ieri
    df["short_signal"] = sotto_oggi & ~sotto_ieri

    # Nei giorni in cui le medie non esistono ancora non c'è nessun segnale
    medie_mancanti = df["sma_fast"].shift(1).isna() | df["sma_slow"].shift(1).isna()
    df.loc[medie_mancanti, ["long_signal", "short_signal"]] = False

    if long_only:
        df["short_signal"] = False

    return df


def add_dip_signals(prezzi: pd.DataFrame, dip_pct: float = 3.0, lookback: int = 20,
                    sma_len: int = 200) -> pd.DataFrame:
    """Segnali della strategia Buy the Dip (estensione della tesi, par. 3.2.3).

    Regola (stessi parametri del Pine Script preparato a giugno 2026):
    - massimo recente = prezzo massimo degli ultimi `lookback` giorni (20)
    - Dip% = (massimo recente - chiusura) / massimo recente x 100
    - segnale LONG quando Dip% >= `dip_pct` (3%) E la chiusura è sopra la SMA 200,
      cioè si compra una correzione solo se il trend di fondo è ancora rialzista
    - nessun segnale short

    Le colonne prodotte hanno gli stessi nomi di add_signals,
    così backtest.py funziona senza modifiche.

    Differenza con il crossover: questo NON è un incrocio (un evento di un giorno)
    ma una condizione che può restare vera per più giorni di fila.
    Dato che si tiene una sola posizione alla volta, se la condizione è ancora
    vera quando un trade si chiude, il giorno dopo se ne apre subito un altro.
    """
    df = prezzi.copy()
    df["massimo_recente"] = df["high"].rolling(lookback).max()
    df["dip_pct"] = (df["massimo_recente"] - df["close"]) / df["massimo_recente"] * 100
    df["sma_trend"] = df["close"].rolling(sma_len).mean()

    df["long_signal"] = (df["dip_pct"] >= dip_pct) & (df["close"] > df["sma_trend"])
    df["short_signal"] = False
    return df


def add_atr_stops(segnali: pd.DataFrame, n: int = 14, multiplo: float = 1.0) -> pd.DataFrame:
    """Stop loss adattato alla volatilità di ogni strumento (fase 11).

    ATR (Average True Range) = escursione media giornaliera degli ultimi `n` giorni,
    tenendo conto anche dei salti di apertura. Lo stop loss diventa `multiplo` x ATR,
    espresso in % del prezzo (colonna "sl_pct"); il take profit resta 3 volte lo stop.

    Perché: SL 1% / TP 3% vanno bene per l'oro, che si muove circa dell'1% al giorno,
    ma su EUR/USD (circa 0,5% al giorno) un take profit del 3% richiede settimane,
    mentre su Bitcoin (circa 3-4% al giorno) uno stop dell'1% scatta quasi subito.
    """
    df = segnali.copy()
    chiusura_ieri = df["close"].shift(1)
    true_range = pd.concat([df["high"] - df["low"],
                            (df["high"] - chiusura_ieri).abs(),
                            (df["low"] - chiusura_ieri).abs()], axis=1).max(axis=1)
    df["sl_pct"] = multiplo * true_range.rolling(n).mean() / df["close"]
    return df


def plot_signals(df: pd.DataFrame, path=None, inizio: str = DATA_INIZIO,
                 fine: str = DATA_FINE):
    """Grafico del prezzo con le due medie e i segnali (frecce)."""
    import matplotlib.pyplot as plt

    d = df.loc[inizio:fine]
    fig, ax = plt.subplots(figsize=(13, 6))
    ax.plot(d.index, d["close"], color="#9aa0a6", linewidth=1, label="Prezzo di chiusura")
    ax.plot(d.index, d["sma_fast"], color="orange", linewidth=1.5, label="SMA 14")
    ax.plot(d.index, d["sma_slow"], color="#1f77b4", linewidth=1.5, label="SMA 28")

    lg = d[d["long_signal"]]
    sh = d[d["short_signal"]]
    ax.scatter(lg.index, lg["close"], marker="^", s=70, color="green", label="Segnale long", zorder=3)
    ax.scatter(sh.index, sh["close"], marker="v", s=70, color="red", label="Segnale short", zorder=3)

    ax.set_title("Oro — SMA 14/28 crossover e segnali")
    ax.set_ylabel("USD per oncia")
    ax.legend(loc="upper left")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
    return fig


# ─── PROVA RAPIDA ─────────────────────────────────────────────
# Lanciando "python -m src.strategy" dalla cartella del progetto:
# calcola i segnali, li conta e salva il grafico in results/.
if __name__ == "__main__":
    from pathlib import Path

    from src.data import load_yahoo

    prezzi = load_yahoo()
    segnali = add_signals(prezzi)
    periodo = segnali.loc[DATA_INIZIO:DATA_FINE]

    n_long = int(periodo["long_signal"].sum())
    n_short = int(periodo["short_signal"].sum())
    print(f"Periodo: {DATA_INIZIO} - {DATA_FINE}")
    print(f"Segnali long:  {n_long}")
    print(f"Segnali short: {n_short}")
    print(f"Totale:        {n_long + n_short}")

    print("\nPrimi 10 segnali:")
    lista = periodo[periodo["long_signal"] | periodo["short_signal"]]
    for data, riga in lista.head(10).iterrows():
        tipo = "LONG " if riga["long_signal"] else "SHORT"
        print(f"  {data.date()}  {tipo}  chiusura {riga['close']:.2f}")

    out = Path(__file__).resolve().parent.parent / "results" / "sma_segnali.png"
    plot_signals(segnali, path=out)
    print(f"\nGrafico salvato in: {out}")
