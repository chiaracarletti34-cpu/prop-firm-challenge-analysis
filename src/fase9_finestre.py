"""
fase9_finestre.py — Challenge a finestre mobili: una challenge nuova ogni mese, 2005-2024.

DOMANDA: se un trader avesse iniziato la challenge FTMO in un mese qualsiasi
degli ultimi 20 anni, con queste strategie, l'avrebbe superata?

Differenza con il Monte Carlo (fase 5): qui non si mescolano i trade a caso,
si usa la sequenza VERA dei prezzi. Ogni challenge vede il mercato esattamente
come si è presentato da quel mese in avanti, con i suoi periodi buoni e cattivi.

REGOLE (FTMO 2-Step, conto da 200.000 $, tesi Tabella 7):
- Fase 1 (Challenge): target +10%, perdita massima -10%, perdita giornaliera -5%
- Fase 2 (Verification): parte il giorno dopo il superamento della fase 1,
  su un conto nuovo, con target +5%
- "Funded" = entrambe le fasi superate
- Rischio 2.000 $ a trade (Strategia X, SL 1% / TP 3%), costi 0,02%
- Tempo massimo: 24 mesi dall'inizio (FTMO non ha limiti di tempo, ma un trader
  reale difficilmente aspetta di più). Se nessuna regola scatta entro 24 mesi,
  la challenge è "non conclusa".

ATTENZIONE: le challenge che partono in mesi vicini si sovrappongono quasi del
tutto, quindi NON sono 230 esperimenti indipendenti. Il risultato va letto come
"in quale percentuale di momenti storici sarebbe andata bene", non come una
probabilità statistica precisa.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd

from src.backtest import config_ftmo, run_backtest
from src.data import load_yahoo
from src.strategy import add_dip_signals, add_signals

RESULTS = Path(__file__).resolve().parent.parent / "results"
PRIMO_MESE, ULTIMO_MESE = "2005-01", "2024-05"   # l'ultima finestra di 24 mesi finisce a maggio 2026
MESI_MAX = 24
COSTO = 0.0002
FEE = 1_080.0


def esito(equity: pd.Series, cap: float, target: float, perdita_max: float):
    """Cosa succede per primo: target o perdita massima? Restituisce (esito, data)."""
    sopra = equity[equity >= cap + target]
    sotto = equity[equity <= cap - perdita_max]
    if len(sopra) and (not len(sotto) or sopra.index[0] < sotto.index[0]):
        return "superata", sopra.index[0]
    if len(sotto):
        return "fallita", sotto.index[0]
    return "non conclusa", None


def una_challenge(segnali: pd.DataFrame, inizio: pd.Timestamp, costo: float = COSTO) -> dict:
    """Fase 1 e, se superata, fase 2 a partire da `inizio` (costo = costi di transazione)."""
    scadenza = inizio + pd.DateOffset(months=MESI_MAX)
    giorno_prima = segnali.index[segnali.index < inizio][-1]

    # Fase 1: target +10%. Si passa al motore solo la finestra che serve (più veloce).
    cfg1 = config_ftmo(costo_pct=costo, inizio=str(inizio.date()), fine=str(scadenza.date()))
    finestra = segnali.loc[giorno_prima: scadenza + pd.Timedelta(days=10)]
    _, eq1 = run_backtest(finestra, cfg1)
    eq1 = eq1.loc[inizio:scadenza]
    e1, d1 = esito(eq1, cfg1.capitale_iniziale, cfg1.profit_target, cfg1.perdita_massima)

    riga = {"inizio": inizio.date(), "fase 1": e1, "data fase 1": d1.date() if d1 is not None else None,
            "fase 2": "-", "data fase 2": None, "esito": e1 if e1 != "superata" else None, "mesi": np.nan}

    if e1 == "superata":
        # Fase 2: conto nuovo dal giorno di borsa successivo, target +5%, stessa scadenza
        dopo = segnali.index[segnali.index > d1]
        if len(dopo) == 0 or dopo[0] > scadenza:
            riga.update({"fase 2": "non conclusa", "esito": "non conclusa"})
            return riga
        inizio2 = dopo[0]
        cfg2 = config_ftmo(costo_pct=costo, profit_target=10_000.0,
                           inizio=str(inizio2.date()), fine=str(scadenza.date()))
        finestra2 = segnali.loc[d1: scadenza + pd.Timedelta(days=10)]
        _, eq2 = run_backtest(finestra2, cfg2)
        eq2 = eq2.loc[inizio2:scadenza]
        e2, d2 = esito(eq2, cfg2.capitale_iniziale, cfg2.profit_target, cfg2.perdita_massima)
        riga.update({"fase 2": e2, "data fase 2": d2.date() if d2 is not None else None})
        if e2 == "superata":
            riga.update({"esito": "funded", "mesi": round((d2 - inizio).days / 30.44, 1)})
        else:
            riga["esito"] = "fallita" if e2 == "fallita" else "non conclusa"
    return riga


def riepilogo(df: pd.DataFrame) -> dict:
    n = len(df)
    funded = df["esito"] == "funded"
    p = funded.mean()
    return {
        "Challenge simulate": n,
        "Funded entro 24 mesi %": round(p * 100, 1),
        "  di cui entro 12 mesi %": round((funded & (df["mesi"] <= 12)).mean() * 100, 1),
        "Fallite %": round((df["esito"] == "fallita").mean() * 100, 1),
        "Non concluse %": round((df["esito"] == "non conclusa").mean() * 100, 1),
        "Fase 1 superata %": round((df["fase 1"] == "superata").mean() * 100, 1),
        "Mesi mediani per il funded": df.loc[funded, "mesi"].median(),
        "Tentativi attesi": round(1 / p, 1) if p > 0 else float("inf"),
        "Fee attese per un funded $": round(FEE / p) if p > 0 else float("inf"),
    }


def plot_finestre(prezzi: pd.DataFrame, risultati: dict, path):
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 6.5), sharex=True,
                                   gridspec_kw={"height_ratios": [1.2, 1]})
    p = prezzi.loc[f"{PRIMO_MESE}-01":, "close"]
    ax1.plot(p.index, p.values, color="#b8860b", linewidth=1.2)
    ax1.set_yscale("log")
    ax1.set_ylabel("Oro (USD/oncia)")
    ax1.set_title("Challenge FTMO iniziata ogni mese, 2005-2024: esito entro 24 mesi (Strategia X, rischio 2.000 $)")
    ax1.grid(alpha=0.3)

    colori = {"funded": "#2ca02c", "fallita": "#d62728", "non conclusa": "#bdbdbd"}
    nomi = list(risultati)
    for y, nome in enumerate(nomi):
        df = risultati[nome]
        date = pd.to_datetime(df["inizio"])
        ax2.scatter(date, [y] * len(df), c=df["esito"].map(colori), marker="s", s=22)
    ax2.set_yticks(range(len(nomi)))
    ax2.set_yticklabels(nomi)
    ax2.set_ylim(-0.6, len(nomi) - 0.4)
    ax2.set_xlabel("Mese di inizio della challenge")
    for etichetta, colore in colori.items():
        ax2.scatter([], [], c=colore, marker="s", s=40, label=etichetta)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, frameon=False)
    ax2.grid(alpha=0.3, axis="x")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    return fig


def main():
    RESULTS.mkdir(exist_ok=True)
    pd.set_option("display.width", 250)
    prezzi = load_yahoo(start="2004-01-01", end="2026-06-01")

    strategie = {
        "Bidirezionale": add_signals(prezzi),
        "Long Only": add_signals(prezzi, long_only=True),
        "Buy the Dip": add_dip_signals(prezzi),
    }
    # Primo giorno di borsa di ogni mese
    mesi = pd.period_range(PRIMO_MESE, ULTIMO_MESE, freq="M")
    inizi = [prezzi.index[prezzi.index >= m.start_time][0] for m in mesi]

    risultati, tabella = {}, {}
    for nome, segnali in strategie.items():
        print(f"{nome}: simulo {len(inizi)} challenge...")
        df = pd.DataFrame([una_challenge(segnali, d) for d in inizi])
        df.to_csv(RESULTS / f"fase9_challenge_{nome.lower().replace(' ', '_')}.csv", index=False)
        risultati[nome] = df
        tabella[nome] = riepilogo(df)

    # Per decennio di inizio: i risultati cambiano nel tempo?
    per_periodo = {}
    for nome, df in risultati.items():
        anni = pd.to_datetime(df["inizio"]).dt.year
        for etichetta, maschera in [("2005-2010", anni <= 2010), ("2011-2016", (anni >= 2011) & (anni <= 2016)),
                                    ("2017-2024", anni >= 2017)]:
            per_periodo[(nome, etichetta)] = (df.loc[maschera, "esito"] == "funded").mean() * 100
    per_periodo = pd.Series(per_periodo).round(1).unstack().reindex(list(strategie))

    tabella = pd.DataFrame(tabella)
    tabella.to_csv(RESULTS / "fase9_riepilogo.csv")
    per_periodo.to_csv(RESULTS / "fase9_per_periodo.csv")
    plot_finestre(prezzi, risultati, RESULTS / "fase9_finestre.png")

    print("\n=== CHALLENGE FTMO INIZIATA OGNI MESE (2005-2024), ESITO ENTRO 24 MESI ===\n")
    print(tabella.to_string())
    print("\n=== % FUNDED PER PERIODO DI INIZIO ===\n")
    print(per_periodo.to_string())
    print("\nSalvati in results/: fase9_riepilogo.csv, fase9_per_periodo.csv, fase9_finestre.png, "
          "fase9_challenge_*.csv")


if __name__ == "__main__":
    main()
