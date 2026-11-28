"""
montecarlo.py — Simulazione Monte Carlo della challenge FTMO (tesi, cap. 3.1).

DOMANDA: con un certo win rate e un certo rapporto rischio/rendimento,
qual è la probabilità di superare la challenge?

COME FUNZIONA:
si simulano migliaia di challenge. In ognuna il trader apre un'operazione dopo
l'altra; ogni operazione è vinta con probabilità = win rate (come lanciare una
moneta truccata). La challenge finisce quando:
- il conto raggiunge il profit target  → SUPERATA
- il conto perde il 10%                → FALLITA
- si arriva al numero massimo di trade → NON CONCLUSA (FTMO non ha limiti di tempo,
  ma un limite serve per far finire la simulazione)
La probabilità di successo = challenge superate / challenge simulate.

Parametri della tesi (Tabelle 7 e 8): conto 200.000 $, rischio 1% a trade (2.000 $),
target +10% (fase 1, Challenge) e +5% (fase 2, Verification), perdita massima 10%,
fee 1.080 $. Il limite giornaliero del 5% non viene simulato: con una sola operazione
al giorno e rischio 1%, non può mai scattare.

Tre usi:
1. Strategie X e Y della tesi (win rate IPOTIZZATI: 43,75% e 55%)
2. Stessa Strategia X ma con i win rate REALI usciti dai backtest
3. Bootstrap: invece di "vinto/perso", si ripescano a caso i risultati veri delle
   operazioni del backtest, riportati al rischio di 2.000 $ a trade
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class Challenge:
    conto: float = 200_000.0
    rischio_pct: float = 0.01        # 1% del conto a operazione
    target_pct: float = 0.10         # fase 1: +10% (fase 2: +5%)
    perdita_max_pct: float = 0.10    # -10%
    max_trade: int = 1_000
    fee: float = 1_080.0


def simula(esiti_r: np.ndarray, ch: Challenge = Challenge(), compounding: bool = False) -> dict:
    """Simula le challenge a partire da una matrice di esiti in multipli di R.

    esiti_r: matrice (n_simulazioni x max_trade). Ogni cella è il risultato di un
    trade in "R", cioè in multipli del rischio: +3 = take profit con RR 1:3,
    -1 = stop loss. Così la stessa funzione vale per ogni strategia.

    compounding=False: rischio fisso = 1% del conto iniziale (2.000 $)
    compounding=True : rischio = 1% del conto attuale (cresce e cala con il conto)
    """
    if compounding:
        # Ogni trade moltiplica il conto per (1 + 1% x R)
        conto = ch.conto * np.cumprod(1 + ch.rischio_pct * esiti_r, axis=1)
    else:
        conto = ch.conto + np.cumsum(ch.rischio_pct * ch.conto * esiti_r, axis=1)

    target = ch.conto * (1 + ch.target_pct)
    limite = ch.conto * (1 - ch.perdita_max_pct)
    n_trade = esiti_r.shape[1]

    # Primo trade in cui si tocca il target / la perdita massima (n_trade = mai)
    tocca_target = conto >= target
    tocca_limite = conto <= limite
    primo_target = np.where(tocca_target.any(axis=1), tocca_target.argmax(axis=1), n_trade)
    primo_limite = np.where(tocca_limite.any(axis=1), tocca_limite.argmax(axis=1), n_trade)

    superata = primo_target < primo_limite
    fallita = primo_limite < primo_target
    p = float(superata.mean())

    return {
        "P(superata) %": round(p * 100, 2),
        "P(fallita) %": round(float(fallita.mean()) * 100, 2),
        "P(non conclusa) %": round(float((~superata & ~fallita).mean()) * 100, 2),
        "Trade medi per superarla": round(float((primo_target[superata] + 1).mean()), 1) if superata.any() else np.nan,
        "Tentativi attesi": round(1 / p, 1) if p > 0 else float("inf"),
        "Costo atteso in fee $": round(ch.fee / p) if p > 0 else float("inf"),
    }


def esiti_bernoulli(win_rate: float, rr: float, n_sim: int, max_trade: int, rng) -> np.ndarray:
    """Trade che vincono +RR con probabilità win_rate, altrimenti perdono -1."""
    vinti = rng.random((n_sim, max_trade)) < win_rate
    return np.where(vinti, rr, -1.0)


def esiti_bootstrap(r_reali: np.ndarray, n_sim: int, max_trade: int, rng) -> np.ndarray:
    """Ripesca a caso (con reinserimento) i risultati veri dei trade del backtest."""
    return rng.choice(r_reali, size=(n_sim, max_trade), replace=True)


def challenge_completa(esiti_fn, ch: Challenge = Challenge(), n_sim: int = 10_000,
                       seed: int = 42, compounding: bool = False) -> dict:
    """Fase 1 (Challenge, +10%) e fase 2 (Verification, +5%), entrambe da superare.

    Le due fasi partono ognuna da un conto nuovo, quindi sono indipendenti:
    P(entrambe) = P(fase 1) x P(fase 2).
    """
    rng = np.random.default_rng(seed)
    f1 = simula(esiti_fn(n_sim, ch.max_trade, rng), ch, compounding)
    ch2 = Challenge(**{**ch.__dict__, "target_pct": 0.05})
    f2 = simula(esiti_fn(n_sim, ch.max_trade, rng), ch2, compounding)
    p = f1["P(superata) %"] / 100 * f2["P(superata) %"] / 100
    return {
        "P(fase 1) %": f1["P(superata) %"],
        "P(fase 2) %": f2["P(superata) %"],
        "P(entrambe) %": round(p * 100, 2),
        "Trade medi fase 1": f1["Trade medi per superarla"],
        "Tentativi attesi": round(1 / p, 1) if p > 0 else float("inf"),
        "Costo atteso in fee $": round(ch.fee / p) if p > 0 else float("inf"),
    }


def griglia_probabilita(win_rates, rrs, ch: Challenge = Challenge(), n_sim: int = 4_000,
                        seed: int = 42) -> pd.DataFrame:
    """Probabilità di superare la fase 1 per ogni combinazione win rate x RR."""
    rng = np.random.default_rng(seed)
    righe = {}
    for rr in rrs:
        righe[rr] = [simula(esiti_bernoulli(w, rr, n_sim, ch.max_trade, rng), ch)["P(superata) %"]
                     for w in win_rates]
    return pd.DataFrame(righe, index=[round(w * 100) for w in win_rates]).T


def plot_heatmap(griglia: pd.DataFrame, punti: dict = None, path=None):
    """Heatmap della probabilità di superare la fase 1, con la soglia di pareggio."""
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(12, 5.5))
    wr = griglia.columns.values
    rr = griglia.index.values
    im = ax.pcolormesh(wr, rr, griglia.values, cmap="RdYlGn", vmin=0, vmax=100, shading="nearest")
    fig.colorbar(im, ax=ax, label="Probabilità di superare la fase 1 (%)")

    # Soglia di pareggio: win rate = 1 / (1 + RR). A sinistra si perde in media.
    rr_fine = np.linspace(rr.min(), rr.max(), 100)
    ax.plot(100 / (1 + rr_fine), rr_fine, "k--", linewidth=1.5, label="Soglia di pareggio (valore atteso = 0)")

    # Etichette alternate sopra/sotto il punto, così non si sovrappongono
    for i, (nome, (w, r)) in enumerate((punti or {}).items()):
        ax.scatter(w, r, s=90, color="black", zorder=3)
        ax.annotate(nome, (w, r), textcoords="offset points",
                    xytext=(6, 9) if i % 2 == 0 else (6, -16), fontsize=9,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.75))

    ax.set_xlabel("Win rate (%)")
    ax.set_ylabel("Rapporto rischio/rendimento (1:x)")
    ax.set_title("Probabilità di superare la challenge FTMO (fase 1, +10%) — rischio 1% a trade")
    ax.legend(loc="upper right")
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
    return fig


# ─── PROVA RAPIDA ─────────────────────────────────────────────
# "python -m src.montecarlo": scenari della tesi, win rate reali dei backtest,
# bootstrap dei trade reali, heatmap in results/.
if __name__ == "__main__":
    from pathlib import Path

    from src.backtest import Config, run_backtest
    from src.data import load_yahoo
    from src.strategy import add_dip_signals, add_signals

    results_dir = Path(__file__).resolve().parent.parent / "results"
    ch = Challenge()
    N = 10_000

    # 1) Backtest reali: win rate e risultati in multipli di R
    prezzi = load_yahoo()
    strategie = {
        "Bidirezionale": add_signals(prezzi),
        "Long Only": add_signals(prezzi, long_only=True),
        "Buy the Dip": add_dip_signals(prezzi),
    }
    reali = {}
    for nome, segnali in strategie.items():
        t, _ = run_backtest(segnali)
        rischio_trade = t["prezzo_entrata"] * Config().stop_loss_pct * t["qty"]
        reali[nome] = {"win_rate": (t["pnl"] > 0).mean(), "R": (t["pnl"] / rischio_trade).values}

    # 2) Scenari
    scenari = {
        "Strategia X tesi (WR 43,75%, 1:3)": lambda n, m, g: esiti_bernoulli(0.4375, 3, n, m, g),
        "Strategia Y tesi (WR 55%, 1:1)": lambda n, m, g: esiti_bernoulli(0.55, 1, n, m, g),
    }
    for nome, d in reali.items():
        wr = d["win_rate"]
        scenari[f"{nome}: WR reale {wr:.1%}, 1:3"] = (lambda w: lambda n, m, g: esiti_bernoulli(w, 3, n, m, g))(wr)
    for nome, d in reali.items():
        scenari[f"{nome}: bootstrap trade reali"] = (lambda r: lambda n, m, g: esiti_bootstrap(r, n, m, g))(d["R"])

    risultati = pd.DataFrame({nome: challenge_completa(fn, ch, N) for nome, fn in scenari.items()}).T
    pd.set_option("display.width", 200)
    print(risultati.to_string())
    risultati.to_csv(results_dir / "montecarlo_scenari.csv")

    # 3) Heatmap win rate x RR
    win_rates = np.arange(0.15, 0.61, 0.025)
    rrs = [1, 1.5, 2, 2.5, 3, 3.5, 4]
    griglia = griglia_probabilita(win_rates, rrs, ch)
    punti = {"X tesi": (43.75, 3), "Y tesi": (55, 1)}
    for nome, d in reali.items():
        punti[nome] = (d["win_rate"] * 100, 3)
    plot_heatmap(griglia, punti, path=results_dir / "montecarlo_heatmap.png")
    print("\nSalvati in results/: montecarlo_scenari.csv, montecarlo_heatmap.png")
