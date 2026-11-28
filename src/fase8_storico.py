"""
fase8_storico.py — Oro dal 2005 al 2026: regimi di mercato e test statistici.

Limiti della tesi affrontati (par. 3.2.3):
- "un solo intervallo temporale (2022-2026) ... in una fase di mercato complessivamente
  rialzista": qui si usano 21 anni, che comprendono la crisi del 2008, il ribasso
  dell'oro 2011-2015 (circa -45%), il Covid 2020 e il rialzo dei tassi 2022;
- "la numerosità ridotta delle operazioni ... non consente test di significatività":
  con 21 anni le operazioni diventano centinaia e si possono fare i test.

COME È IMPOSTATO
Qui non si simula una singola challenge (lo fa la fase 9): si fanno girare le strategie
per tutto il periodo, senza fermarsi al target o alla perdita massima, per raccogliere
il maggior numero possibile di operazioni. Ogni trade rischia 2.000 $ (Strategia X)
e paga i costi (0,02%). I risultati sono espressi in "R", cioè in multipli del rischio:
+3R = take profit pieno, -1R = stop loss.

REGIMI DI MERCATO (definizione semplice e verificabile)
Ogni anno viene classificato in base al rendimento dell'oro in quell'anno:
rialzista se >= +10%, ribassista se <= -10%, laterale altrimenti.

TEST STATISTICI SUL WIN RATE
- Intervallo di confidenza al 95% (metodo di Wilson).
- Test binomiale a una coda, tre domande:
  1. il win rate vero è più basso del 43,75% ipotizzato in tesi?
  2. è più basso della soglia di pareggio (25% con rapporto 1:3)?
  3. è più alto della soglia di pareggio?
  Se il p-value è piccolo (< 0,05) la risposta è "sì" con buona sicurezza statistica;
  se è grande, i dati non permettono di dirlo (il che non significa che la risposta sia "no").
"""

from math import exp, lgamma, log, sqrt
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd

from src.backtest import Config, run_backtest
from src.data import load_yahoo
from src.strategy import add_dip_signals, add_signals

RESULTS = Path(__file__).resolve().parent.parent / "results"
INIZIO, FINE = "2005-01-03", "2026-05-05"
RISCHIO = 2_000.0
ILLIMITATO = 1e12  # nessuna regola prop firm: si vuole tutta la serie di operazioni

CFG = Config(capitale_iniziale=200_000.0, perdita_giornaliera=ILLIMITATO,
             perdita_massima=ILLIMITATO, profit_target=ILLIMITATO,
             rischio_per_trade=RISCHIO, costo_pct=0.0002, inizio=INIZIO, fine=FINE)


# ─── Statistica (senza librerie esterne, per trasparenza) ─────

def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Intervallo di confidenza al 95% per una proporzione (k successi su n)."""
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    centro = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    margine = z * sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return centro - margine, centro + margine


def _pmf(i: int, n: int, p: float) -> float:
    """Probabilità binomiale di esattamente i successi su n (in forma logaritmica)."""
    return exp(lgamma(n + 1) - lgamma(i + 1) - lgamma(n - i + 1) + i * log(p) + (n - i) * log(1 - p))


def p_al_massimo(k: int, n: int, p: float) -> float:
    """P(successi <= k) se il win rate vero fosse p. Piccola = il vero win rate è più basso di p."""
    return min(1.0, sum(_pmf(i, n, p) for i in range(0, k + 1)))


def p_almeno(k: int, n: int, p: float) -> float:
    """P(successi >= k) se il win rate vero fosse p. Piccola = il vero win rate è più alto di p."""
    return min(1.0, sum(_pmf(i, n, p) for i in range(k, n + 1)))


# ─── Analisi ─────────────────────────────────────────────────

def regime_per_anno(prezzi: pd.DataFrame) -> pd.DataFrame:
    chiusure = prezzi["close"].loc[INIZIO:FINE].groupby(prezzi.loc[INIZIO:FINE].index.year)
    anni = pd.DataFrame({"Oro inizio": chiusure.first(), "Oro fine": chiusure.last()})
    anni["Rendimento oro %"] = (anni["Oro fine"] / anni["Oro inizio"] - 1) * 100
    anni["Regime"] = np.select([anni["Rendimento oro %"] >= 10, anni["Rendimento oro %"] <= -10],
                               ["rialzista", "ribassista"], "laterale")
    return anni


def riassunto(trades: pd.DataFrame, tp_r: float = 3.0) -> dict:
    """Win rate, R medio, intervallo di confidenza e test binomiali."""
    n = len(trades)
    k = int((trades["R"] > 0).sum())
    lo, hi = wilson(k, n)
    pareggio = 1 / (1 + tp_r)
    return {
        "Operazioni": n,
        "Vinte": k,
        "Win rate %": round(k / n * 100, 2) if n else np.nan,
        "IC 95% win rate": f"{lo * 100:.1f}% - {hi * 100:.1f}%" if n else "-",
        "R medio per trade": round(trades["R"].mean(), 3) if n else np.nan,
        "R totale": round(trades["R"].sum(), 1),
        # p piccolo (< 0,05) = differenza statisticamente significativa
        "p: WR sotto il 43,75% della tesi": round(p_al_massimo(k, n, 0.4375), 4) if n else np.nan,
        f"p: WR sotto il pareggio ({pareggio:.0%})": round(p_al_massimo(k, n, pareggio), 4) if n else np.nan,
        f"p: WR sopra il pareggio ({pareggio:.0%})": round(p_almeno(k, n, pareggio), 4) if n else np.nan,
    }


def plot_storico(prezzi: pd.DataFrame, curve: dict, anni: pd.DataFrame, path):
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8), sharex=True,
                                   gridspec_kw={"height_ratios": [1, 1.3]})
    p = prezzi.loc[INIZIO:FINE, "close"]
    ax1.plot(p.index, p.values, color="#b8860b", linewidth=1.2)
    ax1.set_ylabel("Oro (USD/oncia)")
    ax1.set_yscale("log")
    ax1.set_title("Oro 2005-2026 e risultato cumulato delle strategie (in R, 1R = 2.000 $ di rischio)")

    colori = {"Bidirezionale": "#d62728", "Long Only": "#2ca02c", "Buy the Dip": "#1f77b4"}
    for nome, serie in curve.items():
        ax2.plot(serie.index, serie.values, label=nome, color=colori[nome], linewidth=1.6)
    ax2.axhline(0, color="gray", linewidth=1, linestyle=":")
    ax2.set_ylabel("R cumulati")
    ax2.legend(loc="upper left")

    # Anni ribassisti in rosso chiaro, rialzisti in verde chiaro, su entrambi i grafici
    for anno, r in anni.iterrows():
        colore = {"ribassista": "#f4cccc", "rialzista": "#d9ead3"}.get(r["Regime"])
        if colore:
            for ax in (ax1, ax2):
                ax.axvspan(pd.Timestamp(f"{anno}-01-01"), pd.Timestamp(f"{anno}-12-31"),
                           color=colore, alpha=0.6, linewidth=0)
    ax2.text(0.99, 0.02, "Sfondo verde: anni con oro >= +10%  |  rosso: oro <= -10%",
             transform=ax2.transAxes, ha="right", fontsize=9, color="gray")
    for ax in (ax1, ax2):
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    return fig


def main():
    RESULTS.mkdir(exist_ok=True)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)

    # Dati dal 2004: la SMA 200 ha bisogno di circa un anno di storico prima del 2005
    prezzi = load_yahoo(start="2004-01-01", end="2026-06-01")
    anni = regime_per_anno(prezzi)

    strategie = {
        "Bidirezionale": add_signals(prezzi),
        "Long Only": add_signals(prezzi, long_only=True),
        "Buy the Dip": add_dip_signals(prezzi),
    }

    totale, per_anno, per_regime, curve = {}, {}, {}, {}
    for nome, segnali in strategie.items():
        trades, _ = run_backtest(segnali, CFG)
        trades["R"] = trades["pnl"] / RISCHIO
        trades["anno"] = pd.to_datetime(trades["data_entrata"]).dt.year
        trades["regime"] = trades["anno"].map(anni["Regime"])
        trades.to_csv(RESULTS / f"fase8_trades_{nome.lower().replace(' ', '_')}.csv", index=False)

        totale[nome] = riassunto(trades)
        for regime, gruppo in trades.groupby("regime"):
            per_regime[(nome, regime)] = riassunto(gruppo)
        g = trades.groupby("anno")
        per_anno[(nome, "Trade")] = g.size()
        per_anno[(nome, "Win rate %")] = (g["R"].apply(lambda r: (r > 0).mean() * 100)).round(1)
        per_anno[(nome, "R")] = g["R"].sum().round(1)
        curve[nome] = trades.set_index(pd.to_datetime(trades["data_uscita"]))["R"].cumsum()

    totale = pd.DataFrame(totale)
    per_regime = pd.DataFrame(per_regime)
    per_anno = pd.DataFrame(per_anno).reindex(anni.index)
    per_anno.insert(0, ("Oro", "Regime"), anni["Regime"])
    per_anno.insert(0, ("Oro", "Rendimento %"), anni["Rendimento oro %"].round(1))

    totale.to_csv(RESULTS / "fase8_test_statistici.csv")
    per_regime.to_csv(RESULTS / "fase8_per_regime.csv")
    per_anno.to_csv(RESULTS / "fase8_per_anno.csv")
    plot_storico(prezzi, curve, anni, RESULTS / "fase8_storico_oro.png")

    print(f"=== ORO {INIZIO[:4]}-{FINE[:4]} — STRATEGIA X (1:3), RISCHIO 2.000 $, CON COSTI ===\n")
    print(totale.to_string())
    print("\n=== PER REGIME DI MERCATO ===\n")
    print(per_regime.loc[["Operazioni", "Win rate %", "R medio per trade", "R totale"]].to_string())
    print("\n=== ANNO PER ANNO ===\n")
    print(per_anno.to_string())
    print("\nSalvati in results/: fase8_test_statistici.csv, fase8_per_regime.csv, "
          "fase8_per_anno.csv, fase8_storico_oro.png, fase8_trades_*.csv")


if __name__ == "__main__":
    main()
