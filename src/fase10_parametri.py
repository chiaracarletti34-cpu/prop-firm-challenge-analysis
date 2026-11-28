"""
fase10_parametri.py — Sensibilità ai parametri e validazione walk-forward.

Limiti della tesi affrontati (par. 3.2.3):
- "i risultati sono inoltre sensibili alla scelta dei parametri (medie mobili a 14 e 28
  periodi, soglie di stop loss e take profit)";
- "la procedura non include test di validazione out-of-sample o walk-forward ...
  rischio di overfitting".

PARTE 1 — SENSIBILITÀ
Le strategie vengono rifatte con molte combinazioni di parametri (oro 2005-2026,
rischio 2.000 $ a trade, costi). Per ognuna si misura l'R medio per trade
(il guadagno medio in multipli del rischio: > 0 guadagna, < 0 perde).
Lo scopo NON è trovare la combinazione migliore, ma vedere se i parametri della tesi
sono "speciali" o se il risultato è simile per tutte le scelte ragionevoli.

PARTE 2 — WALK-FORWARD (cosa succede a chi ottimizza)
Ogni anno dal 2010 si fa quello che farebbe un trader che ottimizza:
1. guarda i 5 anni precedenti e sceglie la combinazione che avrebbe guadagnato di più;
2. la usa nell'anno successivo, che non ha mai visto (out-of-sample).
Il risultato si confronta con:
- i parametri fissi della tesi negli stessi anni;
- la combinazione "migliore col senno di poi" sugli stessi anni: è il numero che
  mostrerebbe un backtest ottimizzato, cioè quello che si vede nelle pubblicità.
Se il walk-forward rende molto meno del "senno di poi", l'ottimizzazione è overfitting.
"""

from itertools import product
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd

from src.backtest import Config, run_backtest
from src.data import load_yahoo
from src.fase8_storico import CFG, RISCHIO, p_almeno
from src.strategy import add_dip_signals, add_signals

RESULTS = Path(__file__).resolve().parent.parent / "results"

SMA_FAST = [5, 10, 14, 20, 30]
SMA_SLOW = [20, 28, 50, 100, 200]
SL_LIST = [0.005, 0.01, 0.015, 0.02]
RR_LIST = [1, 2, 3, 4]
DIP_LIST = [2.0, 3.0, 4.0, 5.0]
LOOKBACK_LIST = [10, 20, 40, 60]
ANNI_TRAIN = 5
PRIMO_TEST, ULTIMO_TEST = 2010, 2026


def trades_R(segnali: pd.DataFrame, cfg: Config = CFG) -> pd.DataFrame:
    trades, _ = run_backtest(segnali, cfg)
    trades["R"] = trades["pnl"] / RISCHIO
    trades["anno"] = pd.to_datetime(trades["data_entrata"]).dt.year
    return trades


def statistiche(trades: pd.DataFrame, rr: float) -> dict:
    n, k = len(trades), int((trades["R"] > 0).sum())
    pareggio = 1 / (1 + rr)
    return {"Operazioni": n, "Win rate %": round(k / n * 100, 1) if n else np.nan,
            "Pareggio %": round(pareggio * 100, 1),
            "R medio": round(trades["R"].mean(), 3) if n else np.nan,
            "R totale": round(trades["R"].sum(), 1),
            "p sopra pareggio": round(p_almeno(k, n, pareggio), 4) if n else np.nan}


# ─── PARTE 1: SENSIBILITÀ ────────────────────────────────────

def griglia_sma(prezzi, long_only=False, cfg: Config = CFG):
    righe, trades_per_combo = [], {}
    for fast, slow in product(SMA_FAST, SMA_SLOW):
        if fast >= slow:
            continue
        t = trades_R(add_signals(prezzi, fast=fast, slow=slow, long_only=long_only), cfg)
        trades_per_combo[(fast, slow)] = t
        righe.append({"SMA veloce": fast, "SMA lenta": slow, **statistiche(t, 3)})
    return pd.DataFrame(righe), trades_per_combo


def griglia_uscite(prezzi, cfg_base: Config = CFG):
    segnali = add_signals(prezzi)
    righe = []
    for sl, rr in product(SL_LIST, RR_LIST):
        cfg = Config(**{**cfg_base.__dict__, "stop_loss_pct": sl, "take_profit_pct": sl * rr})
        t = trades_R(segnali, cfg)
        righe.append({"Stop loss %": sl * 100, "Rischio/rendimento 1:": rr, **statistiche(t, rr)})
    return pd.DataFrame(righe)


def griglia_dip(prezzi, cfg: Config = CFG):
    righe, trades_per_combo = [], {}
    for dip, lb in product(DIP_LIST, LOOKBACK_LIST):
        t = trades_R(add_dip_signals(prezzi, dip_pct=dip, lookback=lb), cfg)
        trades_per_combo[(dip, lb)] = t
        righe.append({"Dip %": dip, "Massimo su giorni": lb, **statistiche(t, 3)})
    return pd.DataFrame(righe), trades_per_combo


def sintesi(griglia: pd.DataFrame) -> dict:
    return {"Combinazioni": len(griglia),
            "Con R medio > 0 %": round((griglia["R medio"] > 0).mean() * 100, 1),
            "Con vantaggio significativo (p < 0,05) %": round((griglia["p sopra pareggio"] < 0.05).mean() * 100, 1),
            "R medio mediano": round(griglia["R medio"].median(), 3),
            "R medio minimo": round(griglia["R medio"].min(), 3),
            "R medio massimo": round(griglia["R medio"].max(), 3)}


# ─── PARTE 2: WALK-FORWARD ───────────────────────────────────

def walk_forward(trades_per_combo: dict, parametri_tesi, etichetta,
                 primo_test: int = PRIMO_TEST) -> tuple[pd.DataFrame, dict]:
    """Ogni anno: sceglie la combinazione migliore sui 5 anni prima, la usa nell'anno dopo.

    etichetta: funzione che trasforma una combinazione in testo leggibile (es. "SMA 14/28").
    """
    R_anno = pd.DataFrame({etichetta(combo): t.groupby("anno")["R"].sum()
                           for combo, t in trades_per_combo.items()}).fillna(0)
    tesi = etichetta(parametri_tesi)
    anni_test = [a for a in range(primo_test, ULTIMO_TEST + 1) if a in R_anno.index]
    righe = []
    for anno in anni_test:
        train = R_anno.loc[anno - ANNI_TRAIN: anno - 1].sum()
        scelta = train.idxmax()
        righe.append({"anno": anno, "parametri scelti": scelta,
                      "R walk-forward": round(R_anno.loc[anno, scelta], 1),
                      "R parametri tesi": round(R_anno.loc[anno, tesi], 1)})
    wf = pd.DataFrame(righe).set_index("anno")
    senno = R_anno.loc[anni_test].sum().idxmax()
    wf["R migliore col senno di poi"] = R_anno.loc[anni_test, senno].round(1)
    totali = {"Walk-forward (out-of-sample)": round(wf["R walk-forward"].sum(), 1),
              "Parametri della tesi": round(wf["R parametri tesi"].sum(), 1),
              "Migliore col senno di poi": round(wf["R migliore col senno di poi"].sum(), 1),
              "  quale combinazione": senno,
              "Combinazioni diverse scelte negli anni": wf["parametri scelti"].nunique()}
    return wf, totali


# ─── GRAFICI ─────────────────────────────────────────────────

def _heatmap(ax, griglia, righe, colonne, titolo, evidenzia, lim):
    tab = griglia.pivot(index=righe, columns=colonne, values="R medio")
    im = ax.imshow(tab.values, cmap="RdYlGn", vmin=-lim, vmax=lim, aspect="auto")
    ax.set_xticks(range(len(tab.columns)), [str(c) for c in tab.columns])
    ax.set_yticks(range(len(tab.index)), [str(i) for i in tab.index])
    ax.set_xlabel(colonne)
    ax.set_ylabel(righe)
    ax.set_title(titolo, fontsize=10)
    for i in range(tab.shape[0]):
        for j in range(tab.shape[1]):
            v = tab.values[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:+.2f}", ha="center", va="center", fontsize=8)
    if evidenzia in [(r, c) for r in tab.index for c in tab.columns]:
        i, j = list(tab.index).index(evidenzia[0]), list(tab.columns).index(evidenzia[1])
        ax.add_patch(__import__("matplotlib").patches.Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False,
                                                                 edgecolor="black", linewidth=2.5))
    return im


def plot_sensibilita(g_bi, g_lo, g_usc, g_dip, path, sottotitolo: str = "oro 2005-2026"):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    # Stessa scala di colori per tutti e quattro i grafici, così sono confrontabili
    lim = max(0.3, max(np.nanmax(np.abs(g["R medio"])) for g in (g_bi, g_lo, g_usc, g_dip)))
    _heatmap(axes[0, 0], g_bi, "SMA veloce", "SMA lenta", "SMA crossover long/short — SL 1%, TP 3%", (14, 28), lim)
    _heatmap(axes[0, 1], g_lo, "SMA veloce", "SMA lenta", "SMA crossover long only — SL 1%, TP 3%", (14, 28), lim)
    _heatmap(axes[1, 0], g_usc, "Stop loss %", "Rischio/rendimento 1:", "Long/short SMA 14/28 — uscite diverse", (1.0, 3), lim)
    im = _heatmap(axes[1, 1], g_dip, "Dip %", "Massimo su giorni", "Buy the Dip — SL 1%, TP 3%", (3.0, 20), lim)
    fig.suptitle(f"R medio per trade, {sottotitolo} (verde = guadagna, rosso = perde; riquadro nero = parametri della tesi)")
    fig.colorbar(im, ax=axes, shrink=0.6, label="R medio per trade")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    return fig


def plot_walk_forward(risultati: dict, path, sottotitolo: str = ""):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, len(risultati), figsize=(14, 5), sharey=True)
    for ax, (nome, wf) in zip(axes, risultati.items()):
        ax.plot(wf.index, wf["R migliore col senno di poi"].cumsum(), color="#9e9e9e", linestyle="--",
                linewidth=2, label="Migliore col senno di poi (backtest ottimizzato)")
        ax.plot(wf.index, wf["R parametri tesi"].cumsum(), color="#1f77b4", linewidth=2, label="Parametri della tesi")
        ax.plot(wf.index, wf["R walk-forward"].cumsum(), color="#d62728", linewidth=2, label="Walk-forward (ottimizzato ogni anno)")
        ax.axhline(0, color="gray", linewidth=1, linestyle=":")
        ax.set_title(nome)
        ax.set_xlabel("Anno")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8, loc="upper left")
    axes[0].set_ylabel("R cumulati negli anni di test")
    fig.suptitle(f"Walk-forward{sottotitolo}: parametri scelti sui {ANNI_TRAIN} anni precedenti e usati nell'anno dopo")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    return fig


def main():
    RESULTS.mkdir(exist_ok=True)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 20)
    prezzi = load_yahoo(start="2004-01-01", end="2026-06-01")

    print("Sensibilità: calcolo le griglie di parametri (può richiedere un minuto)...")
    g_bi, t_bi = griglia_sma(prezzi)
    g_lo, _ = griglia_sma(prezzi, long_only=True)
    g_usc = griglia_uscite(prezzi)
    g_dip, t_dip = griglia_dip(prezzi)

    for nome, g in [("sma_bidirezionale", g_bi), ("sma_long_only", g_lo), ("uscite", g_usc), ("buy_the_dip", g_dip)]:
        g.to_csv(RESULTS / f"fase10_griglia_{nome}.csv", index=False)
    sint = pd.DataFrame({"SMA long/short": sintesi(g_bi), "SMA long only": sintesi(g_lo),
                         "Uscite (SMA 14/28)": sintesi(g_usc), "Buy the Dip": sintesi(g_dip)}, dtype=object)
    sint.to_csv(RESULTS / "fase10_sensibilita.csv")
    plot_sensibilita(g_bi, g_lo, g_usc, g_dip, RESULTS / "fase10_sensibilita.png")

    wf_bi, tot_bi = walk_forward(t_bi, (14, 28), lambda c: f"SMA {int(c[0])}/{int(c[1])}")
    wf_dip, tot_dip = walk_forward(t_dip, (3.0, 20), lambda c: f"dip {c[0]:g}% / max {int(c[1])} g")
    wf_bi.to_csv(RESULTS / "fase10_walkforward_sma.csv")
    wf_dip.to_csv(RESULTS / "fase10_walkforward_dip.csv")
    totali = pd.DataFrame({"SMA long/short": pd.Series(tot_bi), "Buy the Dip": pd.Series(tot_dip)}).astype(object)
    totali.to_csv(RESULTS / "fase10_walkforward_totali.csv")
    plot_walk_forward({"SMA crossover long/short": wf_bi, "Buy the Dip": wf_dip},
                      RESULTS / "fase10_walkforward.png")

    print("\n=== SENSIBILITÀ AI PARAMETRI (oro 2005-2026, R medio per trade) ===\n")
    print(sint.to_string())
    print("\n=== WALK-FORWARD 2010-2026: R TOTALI NEGLI ANNI DI TEST ===\n")
    print(totali.to_string())
    print("\nParametri scelti ogni anno:")
    print(pd.concat({"SMA long/short": wf_bi, "Buy the Dip": wf_dip}, axis=1).to_string())
    print("\nSalvati in results/: fase10_sensibilita.csv/.png, fase10_walkforward*.csv/.png, fase10_griglia_*.csv")


if __name__ == "__main__":
    main()
