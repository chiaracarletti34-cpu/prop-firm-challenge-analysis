"""
fase7_sizing.py — Le strategie con le regole vere della challenge FTMO.

Limiti della tesi affrontati:
- il backtest in tesi usava 1 oncia fissa su 20.000 $: rischio di circa 15-100 $ a
  trade, quindi il target del +10% non era raggiungibile in nessun caso;
- la Strategia Y (SL 1%, TP 1%) era stata simulata solo in Excel, mai su dati reali;
- non c'erano costi di transazione.

Qui ogni strategia viene testata sul conto FTMO da 200.000 $ con:
- sizing della Strategia X: ogni trade rischia 2.000 $ (1% del conto);
- regole X (SL 1%, TP 3%) e Y (SL 1%, TP 1%);
- senza costi e con costi stimati (spread + commissioni).

IPOTESI SUI COSTI: 0,02% del valore della posizione, andata e ritorno.
Sull'oro lo spread tipico di un broker CFD è di circa 0,2-0,4 $ l'oncia
(0,01% circa con l'oro a 2.000-4.000 $), più eventuali commissioni.
È una stima: il parametro si può cambiare in COSTO_PCT.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import pandas as pd

from src.backtest import config_ftmo, run_backtest
from src.data import load_yahoo
from src.metrics import compute_metrics, plot_equity
from src.strategy import add_dip_signals, add_signals

RESULTS = Path(__file__).resolve().parent.parent / "results"
COSTO_PCT = 0.0002   # 0,02% andata e ritorno

RIGHE = ["Operazioni", "Win rate %", "Win rate di pareggio %", "P&L netto $", "P&L netto %",
         "Profit factor", "Max perdite consecutive", "Max drawdown %", "Esito challenge", "Data esito"]


def main():
    RESULTS.mkdir(exist_ok=True)
    pd.set_option("display.width", 250)
    prezzi = load_yahoo()

    strategie = {
        "Bidirezionale": add_signals(prezzi),
        "Long Only": add_signals(prezzi, long_only=True),
        "Buy the Dip": add_dip_signals(prezzi),
    }
    regole = {"X (1:3)": 0.03, "Y (1:1)": 0.01}
    costi = {"senza costi": 0.0, "con costi": COSTO_PCT}

    tabella, curve_x = {}, {}
    for nome, segnali in strategie.items():
        for nome_regola, tp in regole.items():
            for nome_costi, costo in costi.items():
                cfg = config_ftmo(take_profit_pct=tp, costo_pct=costo)
                trades, equity = run_backtest(segnali, cfg)
                m = compute_metrics(trades, equity, prezzi, cfg)
                tabella[(nome, nome_regola, nome_costi)] = {k: m[k] for k in RIGHE}
                if nome_regola.startswith("X") and costo > 0:
                    curve_x[nome] = equity

    tabella = pd.DataFrame(tabella)
    tabella.columns.names = ["Strategia", "Regola", "Costi"]
    tabella.to_csv(RESULTS / "fase7_sizing_ftmo.csv")
    print("=== CHALLENGE FTMO 200.000 $ — RISCHIO 2.000 $ A TRADE (06/05/2022 - 05/05/2026) ===\n")
    for nome in strategie:
        print(f"--- {nome} ---")
        print(tabella[nome].to_string(), "\n")

    plot_equity(curve_x, path=RESULTS / "fase7_equity_ftmo.png", cfg=config_ftmo(),
                titolo="Challenge FTMO 200.000 \\$ — Strategia X, rischio 2.000 \\$ a trade, con costi",
                linee_soglia=True)
    print("Salvati in results/: fase7_sizing_ftmo.csv, fase7_equity_ftmo.png")


if __name__ == "__main__":
    main()
