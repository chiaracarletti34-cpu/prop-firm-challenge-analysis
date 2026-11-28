"""
run_all.py — Rigenera TUTTI i risultati del progetto con un solo comando:

    python -m src.run_all

1. scarica i prezzi dell'oro (data.py)
2. calcola i segnali delle tre strategie (strategy.py)
3. esegue i backtest, compreso il Buy & Hold (backtest.py)
4. calcola le metriche e la curva dell'equity (metrics.py)
5. esegue le simulazioni Monte Carlo (montecarlo.py)
6. fase 7: challenge FTMO con sizing a rischio fisso, costi, Strategia Y (fase7_sizing.py)
7. fase 8: oro dal 2005, regimi di mercato e test statistici (fase8_storico.py)
8. fase 9: una challenge FTMO iniziata ogni mese dal 2005 (fase9_finestre.py)
9. fase 10: sensibilità ai parametri e walk-forward (fase10_parametri.py)
10. fase 11: le stesse analisi su 7 strumenti (fase11_strumenti.py)
11. fase 11b: analisi completa per ogni strumento, con report (fase11b_completa.py)
12. fase 12: conviene al trader? fee, tentativi, payout, confronto con un conto personale
13. salva tabelle e grafici nella cartella results/
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # salva i grafici su file senza aprire finestre

import numpy as np
import pandas as pd

from src.backtest import Config, run_backtest
from src.data import load_yahoo
from src.metrics import compute_metrics, plot_equity
from src.montecarlo import (Challenge, challenge_completa, esiti_bernoulli, esiti_bootstrap,
                            griglia_probabilita, plot_heatmap)
from src.fase7_sizing import main as fase7
from src.fase8_storico import main as fase8
from src.fase9_finestre import main as fase9
from src.fase10_parametri import main as fase10
from src.fase11_strumenti import main as fase11
from src.fase11b_completa import main as fase11b
from src.fase12_convenienza import main as fase12
from src.plots import plot_trades
from src.strategy import add_dip_signals, add_signals, plot_signals

RESULTS = Path(__file__).resolve().parent.parent / "results"
pd.set_option("display.width", 200)


def main():
    RESULTS.mkdir(exist_ok=True)
    prezzi = load_yahoo()
    print(f"Prezzi: {len(prezzi)} giorni, dal {prezzi.index[0].date()} al {prezzi.index[-1].date()}")

    # ── Strategie e backtest ─────────────────────────────────
    strategie = {
        "Bidirezionale": add_signals(prezzi),
        "Long Only": add_signals(prezzi, long_only=True),
        "Buy the Dip": add_dip_signals(prezzi),
    }
    plot_signals(strategie["Bidirezionale"], path=RESULTS / "sma_segnali.png")

    metriche, curve, risultati = {}, {}, {}
    for nome, segnali in strategie.items():
        trades, equity = run_backtest(segnali)
        risultati[nome] = trades
        metriche[nome] = compute_metrics(trades, equity, prezzi)
        curve[nome] = equity
        file = nome.lower().replace(" ", "_")
        trades.to_csv(RESULTS / f"trades_{file}.csv", index=False)
        plot_trades(segnali, trades, nome, path=RESULTS / f"operazioni_{file}.png")

    # Buy & Hold con le regole della prop firm (vedi metrics.py)
    bh = prezzi.copy()
    bh["long_signal"], bh["short_signal"] = False, False
    giorno_prima = bh.index[bh.index < pd.Timestamp(Config().inizio)][-1]
    bh.loc[giorno_prima, "long_signal"] = True
    trades, equity = run_backtest(bh, Config(inizio=str(giorno_prima.date()),
                                             stop_loss_pct=0.99, take_profit_pct=100.0))
    metriche["Buy & Hold"] = compute_metrics(trades, equity, prezzi)
    curve["Buy & Hold"] = equity

    metriche = pd.DataFrame(metriche)
    metriche.to_csv(RESULTS / "metriche.csv")
    plot_equity(curve, path=RESULTS / "equity_curve.png")
    print("\n=== METRICHE DEL BACKTEST (1 oncia per operazione) ===")
    print(metriche.to_string())

    # ── Monte Carlo ──────────────────────────────────────────
    ch = Challenge()
    reali = {}
    for nome, t in risultati.items():
        rischio = t["prezzo_entrata"] * Config().stop_loss_pct * t["qty"]
        reali[nome] = {"win_rate": (t["pnl"] > 0).mean(), "R": (t["pnl"] / rischio).values}

    scenari = {
        "Strategia X tesi (WR 43,75%, 1:3)": lambda n, m, g: esiti_bernoulli(0.4375, 3, n, m, g),
        "Strategia Y tesi (WR 55%, 1:1)": lambda n, m, g: esiti_bernoulli(0.55, 1, n, m, g),
    }
    for nome, d in reali.items():
        scenari[f"{nome}: bootstrap trade reali"] = (
            lambda r: lambda n, m, g: esiti_bootstrap(r, n, m, g))(d["R"])

    mc = pd.DataFrame({nome: challenge_completa(fn, ch) for nome, fn in scenari.items()}).T
    mc.to_csv(RESULTS / "montecarlo_scenari.csv")
    print("\n=== MONTE CARLO: CHALLENGE FTMO 200.000 $, RISCHIO 2.000 $ A TRADE ===")
    print(mc.to_string())

    punti = {"X tesi": (43.75, 3), "Y tesi": (55, 1)}
    for nome, d in reali.items():
        punti[nome] = (d["win_rate"] * 100, 3)
    griglia = griglia_probabilita(np.arange(0.15, 0.61, 0.025), [1, 1.5, 2, 2.5, 3, 3.5, 4], ch)
    plot_heatmap(griglia, punti, path=RESULTS / "montecarlo_heatmap.png")

    # ── Fase 7 ───────────────────────────────────────────────
    print()
    fase7()

    # ── Fase 8 ───────────────────────────────────────────────
    print()
    fase8()

    # ── Fase 9 ───────────────────────────────────────────────
    print()
    fase9()

    # ── Fase 10 ──────────────────────────────────────────────
    print()
    fase10()

    # ── Fase 11 ──────────────────────────────────────────────
    print()
    fase11()

    # ── Fase 11b ─────────────────────────────────────────────
    print()
    fase11b()

    # ── Fase 12 ──────────────────────────────────────────────
    print()
    fase12()

    print(f"\nTutti i risultati sono in: {RESULTS}")


if __name__ == "__main__":
    main()
