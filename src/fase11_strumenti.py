"""
fase11_strumenti.py — Le stesse analisi su altri strumenti.

Limite della tesi affrontato (par. 3.2.3): "l'analisi è circoscritta a un solo
sottostante (XAU/USD) ... Lo stesso schema potrebbe essere esteso ad altri strumenti
e contesti, coppie valutarie, indici azionari, criptovalute".

STRUMENTI (i più tradati nelle prop firm, con comportamenti diversi):
oro, EUR/USD, GBP/USD, S&P 500, DAX, petrolio Brent, Bitcoin.
Dati giornalieri da Yahoo Finance, dal 2005 o dalla data più vecchia disponibile.

DUE VERSIONI PER OGNI STRATEGIA
1. "% fissa": SL 1% / TP 3%, la regola della tesi, identica per tutti gli strumenti.
2. "ATR": SL = 1 x ATR(14), TP = 3 x ATR, cioè stop e target adattati a quanto si
   muove ogni strumento (vedi add_atr_stops in strategy.py).
Se le conclusioni reggono in entrambe le versioni, non dipendono da questa scelta.

PER OGNI COMBINAZIONE
- tutte le operazioni sull'intero periodo (come la fase 8): win rate, R medio, test;
- una challenge FTMO iniziata ogni mese (come la fase 9): % di trader funded entro 24 mesi.

COSTI DI TRANSAZIONE (stime, andata e ritorno, in % del valore della posizione):
spread tipici di un broker CFD, più alti dove il mercato è meno liquido.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd

from src.data import load_yahoo
from src.fase8_storico import CFG, RISCHIO, p_al_massimo, p_almeno
from src.fase9_finestre import una_challenge
from src.backtest import Config, run_backtest
from src.strategy import add_atr_stops, add_dip_signals, add_signals

RESULTS = Path(__file__).resolve().parent.parent / "results"
FINE = "2026-05-05"
ULTIMO_INIZIO_CHALLENGE = "2024-05"

# nome: (ticker Yahoo, costo andata e ritorno)
STRUMENTI = {
    "Oro": ("GC=F", 0.0002),
    "EUR/USD": ("EURUSD=X", 0.0001),
    "GBP/USD": ("GBPUSD=X", 0.00015),
    "S&P 500": ("^GSPC", 0.0002),
    "DAX": ("^GDAXI", 0.0002),
    "Brent": ("BZ=F", 0.0005),
    "Bitcoin": ("BTC-USD", 0.001),
}


def carica(ticker: str) -> pd.DataFrame:
    """Scarica i prezzi e corregge le candele incoerenti (capita nei dati forex di Yahoo):
    il massimo non può essere sotto apertura/chiusura, il minimo non può essere sopra.
    Toglie i giorni senza nessun movimento (apertura = massimo = minimo = chiusura)."""
    df = load_yahoo(ticker=ticker, start="2004-01-01", end="2026-06-01")
    df["high"] = df[["open", "high", "close"]].max(axis=1)
    df["low"] = df[["open", "low", "close"]].min(axis=1)
    fermo = (df["high"] == df["low"])
    return df[~fermo & (df["close"] > 0)]


def statistiche(trades: pd.DataFrame) -> dict:
    n, k = len(trades), int((trades["R"] > 0).sum())
    return {"Operazioni": n,
            "Win rate %": round(k / n * 100, 1) if n else np.nan,
            "R medio": round(trades["R"].mean(), 3) if n else np.nan,
            "p: WR sotto 43,75%": round(p_al_massimo(k, n, 0.4375), 4) if n else np.nan,
            "p: WR sopra pareggio 25%": round(p_almeno(k, n, 0.25), 4) if n else np.nan}


def challenge_mensili(segnali: pd.DataFrame, primo: pd.Timestamp, costo: float) -> dict:
    mesi = pd.period_range(primo.to_period("M"), ULTIMO_INIZIO_CHALLENGE, freq="M")
    inizi = [segnali.index[segnali.index >= m.start_time][0] for m in mesi]
    esiti = pd.DataFrame([una_challenge(segnali, d, costo) for d in inizi])
    funded = esiti["esito"] == "funded"
    p = funded.mean()
    return {"Challenge": len(esiti),
            "Funded 24 mesi %": round(p * 100, 1),
            "Fallite %": round((esiti["esito"] == "fallita").mean() * 100, 1),
            "Non concluse %": round((esiti["esito"] == "non conclusa").mean() * 100, 1),
            "Fee attese per un funded $": round(1_080 / p) if p > 0 else np.inf}


def plot_riepilogo(tabella: pd.DataFrame, path):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(14, 9))
    pannelli = [("R medio", "% fissa", "R medio per trade — SL 1% / TP 3%"),
                ("R medio", "ATR", "R medio per trade — SL 1 ATR / TP 3 ATR"),
                ("Funded 24 mesi %", "% fissa", "% challenge funded entro 24 mesi — SL 1% / TP 3%"),
                ("Funded 24 mesi %", "ATR", "% challenge funded entro 24 mesi — SL/TP ATR")]
    for ax, (metrica, versione, titolo) in zip(axes.flat, pannelli):
        tab = tabella.xs(versione, level="Versione")[metrica].unstack("Strategia")
        tab = tab[["Bidirezionale", "Long Only", "Buy the Dip"]].reindex(list(STRUMENTI))
        if metrica == "R medio":
            lim = 0.4
            im = ax.imshow(tab.values, cmap="RdYlGn", vmin=-lim, vmax=lim, aspect="auto")
            fmt = "{:+.2f}"
        else:
            im = ax.imshow(tab.values, cmap="RdYlGn", vmin=0, vmax=100, aspect="auto")
            fmt = "{:.0f}%"
        ax.set_xticks(range(tab.shape[1]), tab.columns)
        ax.set_yticks(range(tab.shape[0]), tab.index)
        ax.set_title(titolo, fontsize=10)
        for i in range(tab.shape[0]):
            for j in range(tab.shape[1]):
                v = tab.values[i, j]
                if not np.isnan(v):
                    ax.text(j, i, fmt.format(v), ha="center", va="center", fontsize=9)
        fig.colorbar(im, ax=ax, shrink=0.8)
    fig.suptitle("Strategie della tesi su 7 strumenti (dal 2005 o dalla prima data disponibile), rischio 2.000 \\$ a trade, con costi")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    return fig


def main():
    RESULTS.mkdir(exist_ok=True)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 100)

    righe = {}
    for nome, (ticker, costo) in STRUMENTI.items():
        prezzi = carica(ticker)
        # Inizio: 2005, oppure un anno dopo il primo dato (serve storico per la SMA 200)
        inizio = max(pd.Timestamp("2005-01-03"), prezzi.index[0] + pd.DateOffset(years=1))
        inizio = prezzi.index[prezzi.index >= inizio][0]
        print(f"{nome} ({ticker}): dati dal {prezzi.index[0].date()}, analisi dal {inizio.date()} ...")

        base = {"Bidirezionale": add_signals(prezzi),
                "Long Only": add_signals(prezzi, long_only=True),
                "Buy the Dip": add_dip_signals(prezzi)}
        for strategia, segnali in base.items():
            for versione, s in [("% fissa", segnali), ("ATR", add_atr_stops(segnali))]:
                cfg = Config(**{**CFG.__dict__, "costo_pct": costo, "inizio": str(inizio.date()), "fine": FINE})
                trades, _ = run_backtest(s, cfg)
                trades["R"] = trades["pnl"] / RISCHIO
                riga = {"Dal": str(inizio.date()), **statistiche(trades),
                        **challenge_mensili(s, inizio, costo)}
                righe[(nome, strategia, versione)] = riga

    tabella = pd.DataFrame(righe).T
    tabella.index.names = ["Strumento", "Strategia", "Versione"]
    for col in tabella.columns.drop("Dal"):
        tabella[col] = pd.to_numeric(tabella[col])
    tabella.to_csv(RESULTS / "fase11_strumenti.csv")
    plot_riepilogo(tabella, RESULTS / "fase11_strumenti.png")

    print("\n=== 7 STRUMENTI x 3 STRATEGIE x 2 VERSIONI (rischio 2.000 $, con costi) ===\n")
    print(tabella.to_string())
    print("\nSalvati in results/: fase11_strumenti.csv, fase11_strumenti.png")


if __name__ == "__main__":
    main()
