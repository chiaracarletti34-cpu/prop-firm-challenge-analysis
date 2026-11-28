"""
fase12_convenienza.py — Conviene al trader retail? Il conto economico completo.

Limite della tesi affrontato (par. 3.1): la simulazione Excel ipotizzava condizioni
favorevoli: challenge superata al primo tentativo, fee rimborsata, payout certo,
win rate del 43,75%. Qui le ipotesi favorevoli vengono tolte e si usa la sequenza
VERA dei prezzi (come nella fase 9), per ogni mese di inizio dal 2005.

IL PERCORSO DI UN TRADER (un percorso per ogni mese di inizio)
1. Paga la fee (1.080 $) e tenta la challenge FTMO (fase 1 +10%, fase 2 +5%).
2. Se fallisce, o se dopo 24 mesi non ha concluso, paga un'altra fee e riprova,
   fino a un massimo di 5 tentativi e di 36 mesi dall'inizio.
3. Se arriva al funded, opera sul conto da 200.000 $ per 12 mesi:
   - ogni mese, se il conto è sopra 200.000 $, preleva i profitti e riceve il
     profit split (90%, come in tesi); il conto torna a 200.000 $;
   - al primo prelievo FTMO rimborsa la fee della challenge superata;
   - se il conto scende a 180.000 $ (-10%) lo perde e il percorso finisce.
4. Risultato netto = profitti ricevuti + rimborso - fee pagate.

CONFRONTO: CONTO PERSONALE
Lo stesso trader, invece di pagare fee, mette 5.400 $ (cioè il massimo che può spendere
in 5 fee) su un conto personale e usa la stessa strategia per lo stesso tempo (48 mesi),
rischiando l'1% del capitale a operazione (54 $), come nella tesi.

RISCHIO DI MANCATO PAGAMENTO (tesi, cap. 2: My Forex Funds, True Forex Funds)
Scenario aggiuntivo: con una certa probabilità la prop firm non paga i profitti
(chiude, fallisce, contesta il conto). Si mostra il risultato atteso con 0% e 10%.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd

from src.backtest import Config, config_ftmo, run_backtest
from src.fase8_storico import RISCHIO
from src.fase9_finestre import una_challenge
from src.fase11_strumenti import STRUMENTI, carica
from src.strategy import add_dip_signals, add_signals

RESULTS = Path(__file__).resolve().parent.parent / "results"
FEE = 1_080.0
SPLIT = 0.90
MAX_TENTATIVI = 5
MESI_TENTATIVI = 36
MESI_FUNDED = 12
CAPITALE_PERSONALE = MAX_TENTATIVI * FEE      # 5.400 $
ULTIMO_INIZIO = "2022-05"                     # 36 + 12 mesi devono stare nei dati
P_MANCATO_PAGAMENTO = 0.10


def conto_funded(segnali, da: pd.Timestamp, costo: float) -> tuple[float, int, bool]:
    """12 mesi sul conto funded. Restituisce (profitti ricevuti, n. prelievi, conto perso?)."""
    fine = da + pd.DateOffset(months=MESI_FUNDED)
    cfg = config_ftmo(costo_pct=costo, profit_target=1e12, perdita_massima=1e12,
                      inizio=str(da.date()), fine=str(fine.date()))
    finestra = segnali.loc[segnali.index[segnali.index < da][-1]: fine + pd.Timedelta(days=10)]
    _, eq = run_backtest(finestra, cfg)
    pnl = eq.loc[da:fine] - cfg.capitale_iniziale      # profitto cumulato dall'inizio del funded

    # Prelievi mensili: il conto riparte da 200.000 $ dopo ogni prelievo
    ricevuto, prelievi, base = 0.0, 0, 0.0
    for mese, giorni in pnl.groupby(pnl.index.to_period("M")):
        conto = giorni - base                          # profitto dall'ultimo prelievo
        if (conto <= -20_000).any():                   # perdita massima: conto perso
            return ricevuto, prelievi, True
        if conto.iloc[-1] > 0:
            ricevuto += SPLIT * conto.iloc[-1]
            prelievi += 1
            base = giorni.iloc[-1]
    return ricevuto, prelievi, False


def percorso(segnali, inizio: pd.Timestamp, costo: float) -> dict:
    limite = inizio + pd.DateOffset(months=MESI_TENTATIVI)
    data, tentativi = inizio, 0
    while tentativi < MAX_TENTATIVI and data < limite:
        tentativi += 1
        r = una_challenge(segnali, data, costo)
        if r["esito"] == "funded":
            funded_il = pd.Timestamp(r["data fase 2"])
            dopo = segnali.index[segnali.index > funded_il]
            ricevuto, prelievi, perso = conto_funded(segnali, dopo[0], costo)
            rimborso = FEE if prelievi > 0 else 0.0
            return {"tentativi": tentativi, "funded": True, "profitti ricevuti": ricevuto,
                    "rimborso": rimborso, "fee pagate": tentativi * FEE, "conto perso": perso,
                    "netto": ricevuto + rimborso - tentativi * FEE,
                    "netto se la firm non paga": -tentativi * FEE}
        # Fallita o non conclusa: si riparte dal giorno dopo l'esito (o dalla scadenza)
        if r["esito"] == "fallita":
            fine = r["data fase 2"] if r["fase 2"] == "fallita" else r["data fase 1"]
            data = pd.Timestamp(fine)
        else:
            data = data + pd.DateOffset(months=24)
        prossimi = segnali.index[segnali.index > data]
        if len(prossimi) == 0:
            break
        data = prossimi[0]
    return {"tentativi": tentativi, "funded": False, "profitti ricevuti": 0.0, "rimborso": 0.0,
            "fee pagate": tentativi * FEE, "conto perso": False,
            "netto": -tentativi * FEE, "netto se la firm non paga": -tentativi * FEE}


def conto_personale(trades_R: pd.DataFrame, inizio: pd.Timestamp) -> float:
    """Stessa strategia su un conto personale di 5.400 $, rischio 1% (54 $) a trade, 48 mesi."""
    fine = inizio + pd.DateOffset(months=MESI_TENTATIVI + MESI_FUNDED)
    date = pd.to_datetime(trades_R["data_entrata"])
    R = trades_R.loc[(date >= inizio) & (date < fine), "R"].sum()
    return R * 0.01 * CAPITALE_PERSONALE


def riassunto(df: pd.DataFrame) -> dict:
    atteso_senza = df["netto"].mean()
    # Con probabilità P la firm non paga: si perdono profitti e rimborso
    atteso_con = (1 - P_MANCATO_PAGAMENTO) * df["netto"].mean() + P_MANCATO_PAGAMENTO * df["netto se la firm non paga"].mean()
    return {
        "Percorsi simulati": len(df),
        "Arrivano al funded %": round(df["funded"].mean() * 100, 1),
        "Tentativi medi": round(df["tentativi"].mean(), 2),
        "Fee pagate in media $": round(df["fee pagate"].mean()),
        "Profitti ricevuti in media $": round(df["profitti ricevuti"].mean()),
        "Netto medio prop firm $": round(atteso_senza),
        "Netto mediano prop firm $": round(df["netto"].median()),
        "Trader in perdita con la prop firm %": round((df["netto"] < 0).mean() * 100, 1),
        f"Netto medio se la firm non paga nel {P_MANCATO_PAGAMENTO:.0%} dei casi $": round(atteso_con),
        "Netto medio conto personale 5.400 $": round(df["personale"].mean()),
        "Trader in perdita con il conto personale %": round((df["personale"] < 0).mean() * 100, 1),
    }


def plot_convenienza(tab: pd.DataFrame, path):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(15, 6), sharey=False)
    for ax, strategia in zip(axes, ["SMA long/short", "Buy the Dip"]):
        t = tab.xs(strategia, level="Strategia")
        x = np.arange(len(t))
        ax.bar(x - 0.2, t["Netto medio prop firm $"], 0.4, label="Prop firm (netto medio)", color="#d62728")
        ax.bar(x + 0.2, t["Netto medio conto personale 5.400 $"], 0.4,
               label="Conto personale da 5.400 \\$", color="#1f77b4")
        ax.axhline(0, color="black", linewidth=1)
        ax.set_xticks(x, t.index, rotation=30)
        ax.set_title(f"{strategia}: risultato netto medio del trader in 48 mesi ($)")
        ax.grid(alpha=0.3, axis="y")
        ax.legend()
    fig.suptitle("Prop firm o conto personale? Fino a 5 fee da 1.080 \\$, profit split 90%, 12 mesi di conto funded")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    return fig


def main():
    RESULTS.mkdir(exist_ok=True)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    righe, dettagli = {}, []
    for nome, (ticker, costo) in STRUMENTI.items():
        prezzi = carica(ticker)
        inizio_dati = max(pd.Timestamp("2005-01-03"), prezzi.index[0] + pd.DateOffset(years=1))
        mesi = pd.period_range(inizio_dati.to_period("M"), ULTIMO_INIZIO, freq="M")
        inizi = [prezzi.index[prezzi.index >= m.start_time][0] for m in mesi]
        for strategia, segnali in [("SMA long/short", add_signals(prezzi)),
                                   ("SMA long only", add_signals(prezzi, long_only=True)),
                                   ("Buy the Dip", add_dip_signals(prezzi))]:
            print(f"{nome} — {strategia}: {len(inizi)} percorsi...")
            cfg_p = Config(capitale_iniziale=200_000.0, perdita_giornaliera=1e12, perdita_massima=1e12,
                           profit_target=1e12, rischio_per_trade=RISCHIO, costo_pct=costo,
                           inizio=str(inizi[0].date()), fine="2026-05-05")
            tr, _ = run_backtest(segnali, cfg_p)
            tr["R"] = tr["pnl"] / RISCHIO
            df = pd.DataFrame([percorso(segnali, d, costo) for d in inizi])
            df["personale"] = [conto_personale(tr, d) for d in inizi]
            df["inizio"] = [d.date() for d in inizi]
            df["strumento"], df["strategia"] = nome, strategia
            dettagli.append(df)
            righe[(nome, strategia)] = riassunto(df)

    tab = pd.DataFrame(righe).T
    tab.index.names = ["Strumento", "Strategia"]
    tab.to_csv(RESULTS / "fase12_convenienza.csv")
    pd.concat(dettagli).to_csv(RESULTS / "fase12_percorsi.csv", index=False)
    plot_convenienza(tab, RESULTS / "fase12_convenienza.png")
    print("\n=== CONVIENE AL TRADER? (percorsi iniziati ogni mese, 2005-2022) ===\n")
    print(tab.to_string())
    print("\nSalvati in results/: fase12_convenienza.csv, fase12_percorsi.csv, fase12_convenienza.png")


if __name__ == "__main__":
    main()
