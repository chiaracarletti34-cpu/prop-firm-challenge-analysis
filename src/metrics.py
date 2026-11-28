"""
metrics.py — Metriche di performance e curva dell'equity.

Calcola, a partire dalle operazioni e dall'equity prodotte da backtest.py,
le stesse metriche che TradingView mostra nel "Performance Summary"
e che sono riportate in tesi (cap. 3.2):
P&L, win rate, profit factor, vincita/perdita media, drawdown massimo,
soglia di pareggio del win rate, confronto con il Buy and Hold.

Le metriche sono uguali per tutte le strategie, così il confronto è corretto.
"""

import pandas as pd

from src.backtest import Config


def max_drawdown(equity: pd.Series) -> tuple[float, float]:
    """Massima perdita dal picco precedente, in dollari e in % del picco.

    Esempio: se l'equity sale a 20.100 $ e poi scende a 19.800 $,
    il drawdown è 300 $ (1,49% di 20.100).
    """
    picco = equity.cummax()                 # il massimo raggiunto fino a quel giorno
    dd = equity - picco                     # quanto si è sotto il massimo (<= 0)
    dd_pct = dd / picco
    return float(-dd.min()), float(-dd_pct.min() * 100)


def max_perdite_consecutive(pnl: pd.Series) -> int:
    """Numero massimo di operazioni perse di fila."""
    massimo = attuale = 0
    for p in pnl:
        attuale = attuale + 1 if p <= 0 else 0
        massimo = max(massimo, attuale)
    return massimo


def compute_metrics(trades: pd.DataFrame, equity: pd.Series, prezzi: pd.DataFrame,
                    cfg: Config = Config()) -> dict:
    """Tutte le metriche in un dizionario (una strategia)."""
    cap = cfg.capitale_iniziale
    pnl = trades["pnl"]
    vinte, perse = pnl[pnl > 0], pnl[pnl <= 0]

    # Rendimento di ogni trade in % del prezzo di entrata (+3% / -1% in teoria)
    segno = trades["side"].map({"long": 1, "short": -1})
    rend_pct = segno * (trades["prezzo_uscita"] / trades["prezzo_entrata"] - 1) * 100

    vincita_media = float(vinte.mean()) if len(vinte) else 0.0
    perdita_media = float(perse.mean()) if len(perse) else 0.0

    # Soglia di pareggio: win rate minimo per non perdere soldi.
    # Con vincita media = 3 x perdita media → 1 / (1 + 3) = 25%
    pareggio = (abs(perdita_media) / (vincita_media + abs(perdita_media)) * 100
                if vincita_media and perdita_media else float("nan"))

    # Equity solo nel periodo del backtest
    eq = equity.loc[cfg.inizio:]
    dd_usd, dd_pct = max_drawdown(eq)

    # Esito della challenge: cosa succede per primo, target o perdita massima?
    sopra = eq[eq >= cap + cfg.profit_target]
    sotto = eq[eq <= cap - cfg.perdita_massima]
    if len(sopra) and (not len(sotto) or sopra.index[0] < sotto.index[0]):
        esito, data_esito = "Superata", str(sopra.index[0].date())
    elif len(sotto):
        esito, data_esito = "Fallita", str(sotto.index[0].date())
    else:
        esito, data_esito = "Non conclusa", "-"

    # Buy and Hold "libero": 1 oncia comprata all'inizio e tenuta fino alla fine,
    # senza le regole della prop firm (che la farebbero uscire al target)
    periodo = prezzi.loc[cfg.inizio:cfg.fine]
    bh_usd = float(periodo["close"].iloc[-1] - periodo["open"].iloc[0])
    bh_pct = float((periodo["close"].iloc[-1] / periodo["open"].iloc[0] - 1) * 100)

    def r(x, n=2):
        return round(float(x), n)

    return {
        "Operazioni": len(trades),
        "Long / Short": f"{(trades['side'] == 'long').sum()} / {(trades['side'] == 'short').sum()}",
        "Vinte / Perse": f"{len(vinte)} / {len(perse)}",
        "Win rate %": r(len(vinte) / len(trades) * 100) if len(trades) else 0,
        "Win rate di pareggio %": r(pareggio),
        "P&L netto $": r(pnl.sum()),
        "P&L netto %": r(pnl.sum() / cap * 100),
        "Profitto lordo $": r(vinte.sum()),
        "Perdita lorda $": r(perse.sum()),
        "Profit factor": r(vinte.sum() / abs(perse.sum()), 3) if perse.sum() else float("inf"),
        "P&L medio per trade $": r(pnl.mean()),
        "Vincita media $": r(vincita_media),
        "Vincita media %": r(rend_pct[pnl > 0].mean()) if len(vinte) else 0,
        "Perdita media $": r(perdita_media),
        "Perdita media %": r(rend_pct[pnl <= 0].mean()) if len(perse) else 0,
        "Max perdite consecutive": max_perdite_consecutive(pnl),
        "Max drawdown $": r(dd_usd),
        "Max drawdown %": r(dd_pct),
        "P&L long $": r(pnl[trades["side"] == "long"].sum()),
        "P&L short $": r(pnl[trades["side"] == "short"].sum()),
        "Esito challenge": esito,
        "Data esito": data_esito,
        "Buy & Hold senza regole prop $": r(bh_usd),
        "Buy & Hold senza regole prop %": r(bh_pct),
    }


def plot_equity(curve: dict, path=None, cfg: Config = Config(), titolo: str = None,
                linee_soglia: bool = False):
    """Curva dell'equity di una o più strategie, con le soglie della prop firm.

    linee_soglia=True disegna target e perdita massima come linee orizzontali
    (utile quando l'equity ci arriva vicino, cioè con il sizing a rischio fisso).
    """
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(13, 6))
    colori = ["#d62728", "#2ca02c", "#1f77b4", "#ff7f0e"]
    for (nome, eq), colore in zip(curve.items(), colori):
        eq = eq.loc[cfg.inizio:cfg.fine]
        ax.plot(eq.index, eq.values, label=nome, color=colore, linewidth=1.6)

    cap = cfg.capitale_iniziale
    ax.axhline(cap, color="gray", linewidth=1, linestyle=":", label="Capitale iniziale")
    if linee_soglia:
        ax.axhline(cap + cfg.profit_target, color="green", linewidth=1.2, linestyle="--",
                   label="Target challenge (+10%)")
        ax.axhline(cap - cfg.perdita_massima, color="black", linewidth=1.2, linestyle="--",
                   label="Perdita massima (-10%)")
    ax.set_title(titolo or "Curva dell'equity — capitale nel tempo (1 oncia per operazione)")
    ax.set_ylabel("Equity ($)")
    ax.legend(loc="upper left")
    ax.grid(alpha=0.3)

    # Nota: il target (+2.000 $) e la perdita massima (-2.000 $) sono lontanissimi
    # dall'equity con 1 oncia, quindi li scriviamo invece di disegnarli
    if not linee_soglia:
        # "\$" invece di "$": due "$" nello stesso testo matplotlib li legge come formula
        ax.text(0.99, 0.02,
                f"Target challenge: {cap + cfg.profit_target:,.0f} \\$  |  "
                f"Perdita massima: {cap - cfg.perdita_massima:,.0f} \\$",
                transform=ax.transAxes, ha="right", fontsize=9, color="gray")
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
    return fig


# ─── PROVA RAPIDA ─────────────────────────────────────────────
# "python -m src.metrics": backtest delle tre strategie, tabella delle
# metriche affiancate e grafico della curva dell'equity in results/.
if __name__ == "__main__":
    from pathlib import Path

    from src.backtest import Config, run_backtest
    from src.data import load_yahoo
    from src.strategy import add_dip_signals, add_signals

    results_dir = Path(__file__).resolve().parent.parent / "results"
    prezzi = load_yahoo()

    tabella, curve = {}, {}
    strategie = {
        "Bidirezionale": add_signals(prezzi),
        "Long Only": add_signals(prezzi, long_only=True),
        "Buy the Dip": add_dip_signals(prezzi),
    }
    for nome, segnali in strategie.items():
        trades, equity = run_backtest(segnali)
        tabella[nome] = compute_metrics(trades, equity, prezzi)
        curve[nome] = equity

    # Buy & Hold come quarta "strategia", con le stesse regole della prop firm:
    # un solo acquisto di 1 oncia il primo giorno del periodo, nessuno stop loss
    # né take profit (li mettiamo irraggiungibili). Esce solo se raggiunge il target
    # o la perdita massima, oppure a fine periodo.
    bh = prezzi.copy()
    bh["long_signal"] = False
    bh["short_signal"] = False
    giorno_prima = bh.index[bh.index < pd.Timestamp(Config().inizio)][-1]
    bh.loc[giorno_prima, "long_signal"] = True   # segnale ieri → acquisto all'apertura di oggi
    cfg_bh = Config(inizio=str(giorno_prima.date()), stop_loss_pct=0.99, take_profit_pct=100.0)
    trades, equity = run_backtest(bh, cfg_bh)
    tabella["Buy & Hold"] = compute_metrics(trades, equity, prezzi)
    curve["Buy & Hold"] = equity
    uscita = trades.iloc[0]
    print(f"Buy & Hold: acquisto il {uscita['data_entrata'].date()} a {uscita['prezzo_entrata']:.2f} $, "
          f"uscita il {uscita['data_uscita'].date()} a {uscita['prezzo_uscita']:.2f} $ ({uscita['motivo']})\n")

    tabella = pd.DataFrame(tabella)
    pd.set_option("display.width", 200)   # tabella su una riga anche nel terminale
    print(tabella.to_string())

    tabella.to_csv(results_dir / "metriche.csv")
    plot_equity(curve, path=results_dir / "equity_curve.png")
    print("\nSalvati in results/: metriche.csv, equity_curve.png")
