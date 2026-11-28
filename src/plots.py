"""
plots.py — Grafico delle operazioni di ogni strategia.

Per ogni strategia: prezzo dell'oro, indicatori usati per entrare
(SMA 14/28 oppure SMA 200 e massimo recente) e tutte le operazioni:
triangolo all'entrata, pallino all'uscita, verde se in profitto, rosso se in perdita.
"""

import pandas as pd

from src.strategy import DATA_FINE, DATA_INIZIO


def plot_trades(segnali: pd.DataFrame, trades: pd.DataFrame, titolo: str, path=None,
                inizio: str = DATA_INIZIO, fine: str = DATA_FINE):
    import matplotlib.pyplot as plt

    d = segnali.loc[inizio:fine]
    fig, ax = plt.subplots(figsize=(14, 6.5))
    ax.plot(d.index, d["close"], color="#9aa0a6", linewidth=1, label="Prezzo di chiusura")

    # Indicatori: dipendono dalla strategia
    if "sma_fast" in d:
        ax.plot(d.index, d["sma_fast"], color="orange", linewidth=1.2, label="SMA 14")
        ax.plot(d.index, d["sma_slow"], color="#1f77b4", linewidth=1.2, label="SMA 28")
    if "sma_trend" in d:
        ax.plot(d.index, d["sma_trend"], color="#9467bd", linewidth=1.5, label="SMA 200 (filtro trend)")

    for _, t in trades.iterrows():
        colore = "#2ca02c" if t["pnl"] > 0 else "#d62728"
        marker = "^" if t["side"] == "long" else "v"
        ax.scatter(t["data_entrata"], t["prezzo_entrata"], marker=marker, s=45, color=colore, zorder=3)
        ax.scatter(t["data_uscita"], t["prezzo_uscita"], marker="o", s=18, color=colore, zorder=3)
        ax.plot([t["data_entrata"], t["data_uscita"]], [t["prezzo_entrata"], t["prezzo_uscita"]],
                color=colore, linewidth=1, alpha=0.7)

    # Voci della legenda per i trade
    ax.scatter([], [], marker="^", color="#2ca02c", label="Trade in profitto (▲ long, ▼ short)")
    ax.scatter([], [], marker="^", color="#d62728", label="Trade in perdita")

    vinte = (trades["pnl"] > 0).sum()
    ax.set_title(f"{titolo} — {len(trades)} operazioni, {vinte} vinte "
                 f"({vinte / len(trades):.1%}), P&L {trades['pnl'].sum():+,.2f} $")
    ax.set_ylabel("USD per oncia")
    ax.legend(loc="upper left", fontsize=9)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
    return fig
