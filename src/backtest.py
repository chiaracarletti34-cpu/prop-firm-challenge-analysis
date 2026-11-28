"""
backtest.py — Motore di backtest della Strategia X (tesi, cap. 3.2).

Replica la logica del Pine Script usato in tesi su TradingView:
- capitale iniziale 20.000 $ (= drawdown massimo del conto FTMO da 200.000 $)
- entrata sul segnale SMA 14/28 (calcolato in strategy.py)
- stop loss -1% e take profit +3% calcolati sul prezzo di chiusura del giorno del segnale
- una sola posizione aperta alla volta
- quantità fissa di 1 oncia (come in tesi)
- blocco dopo la perdita giornaliera massima, chiusura forzata al profit target

COME FUNZIONA, GIORNO PER GIORNO (come il "broker emulator" di TradingView):
1. All'apertura del giorno si eseguono gli ordini decisi il giorno prima
   (nuova entrata oppure chiusura forzata).
2. Durante il giorno si controlla se il prezzo ha toccato stop loss o take profit.
   Con candele giornaliere non sappiamo cosa è successo prima, quindi si usa la stessa
   regola di TradingView: se il massimo è più vicino all'apertura del minimo, il prezzo
   è andato prima su (apertura → massimo → minimo → chiusura), altrimenti prima giù.
3. Alla chiusura si aggiornano equity e regole della prop firm e, se c'è un segnale
   e nessuna posizione aperta, si prepara l'entrata per l'apertura del giorno dopo.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.strategy import DATA_FINE, DATA_INIZIO


@dataclass
class Config:
    """Tutti i parametri del backtest in un posto solo (valori della tesi)."""
    capitale_iniziale: float = 20_000.0
    stop_loss_pct: float = 0.01        # -1%
    take_profit_pct: float = 0.03      # +3%
    perdita_giornaliera: float = 1_000.0   # 5% di 20.000 $ (Tabella 10 della tesi)
    perdita_massima: float = 2_000.0       # 10% di 20.000 $ (Tabella 10 della tesi)
    profit_target: float = 2_000.0         # +10% di 20.000 $
    qty: float = 1.0                   # once d'oro per operazione (tesi: 1)
    inizio: str = DATA_INIZIO
    fine: str = DATA_FINE
    # Fase 7 — se impostato, la quantità non è fissa: si calcola per rischiare
    # questa cifra se scatta lo stop loss (es. 2.000 $ = 1% di 200.000 $, Strategia X)
    rischio_per_trade: float | None = None
    # Fase 7 — costi di transazione (spread + commissioni) andata e ritorno,
    # in % del valore della posizione (es. 0.0003 = 0,03%)
    costo_pct: float = 0.0


def config_ftmo(**modifiche) -> Config:
    """Le regole vere della challenge FTMO da 200.000 $ (tesi, Tabella 7), con il
    sizing della Strategia X: rischio di 2.000 $ (1% del conto) a operazione.

    Con 1 oncia e 20.000 $ (impostazione della tesi) il rischio per trade era di
    circa 15-100 $, quindi il target del +10% non era raggiungibile.
    """
    base = dict(capitale_iniziale=200_000.0, perdita_giornaliera=10_000.0,
                perdita_massima=20_000.0, profit_target=20_000.0, rischio_per_trade=2_000.0)
    base.update(modifiche)
    return Config(**base)


def _prezzo_uscita(side, apertura, massimo, minimo, sl, tp):
    """Controlla se nella candela vengono toccati SL o TP.

    Restituisce (prezzo, motivo) oppure (None, None) se la posizione resta aperta.
    """
    # Gap: il prezzo apre già oltre lo stop o il target → esecuzione all'apertura
    if side == "long":
        if apertura <= sl:
            return apertura, "SL"
        if apertura >= tp:
            return apertura, "TP"
    else:
        if apertura >= sl:
            return apertura, "SL"
        if apertura <= tp:
            return apertura, "TP"

    # Percorso dentro la candela (regola di TradingView)
    prima_su = (massimo - apertura) <= (apertura - minimo)
    livelli_su = tp if side == "long" else sl     # livello che si tocca salendo
    livelli_giu = sl if side == "long" else tp    # livello che si tocca scendendo
    tocca_su = massimo >= livelli_su
    tocca_giu = minimo <= livelli_giu

    if prima_su:
        if tocca_su:
            return livelli_su, ("TP" if side == "long" else "SL")
        if tocca_giu:
            return livelli_giu, ("SL" if side == "long" else "TP")
    else:
        if tocca_giu:
            return livelli_giu, ("SL" if side == "long" else "TP")
        if tocca_su:
            return livelli_su, ("TP" if side == "long" else "SL")
    return None, None


def run_backtest(df: pd.DataFrame, cfg: Config = Config()):
    """Esegue il backtest su una tabella con prezzi e segnali (output di add_signals).

    Restituisce:
    - trades: tabella con un'operazione per riga
    - equity: serie con l'equity giornaliera (capitale + P&L aperto)
    """
    inizio = pd.Timestamp(cfg.inizio)
    fine = pd.Timestamp(cfg.fine)

    capitale = cfg.capitale_iniziale     # saldo: si aggiorna solo quando si chiude un trade
    posizione = None                     # dict con i dati del trade aperto, oppure None
    ordine_entrata = None                # entrata decisa ieri, da eseguire all'apertura di oggi
    chiusura_forzata = None              # motivo della chiusura da eseguire all'apertura
    bloccato_oggi = False
    target_raggiunto = False
    conto_perso = False
    equity_ieri = cfg.capitale_iniziale

    trades, equity = [], {}

    def chiudi(data, prezzo, motivo):
        nonlocal capitale, posizione
        segno = 1 if posizione["side"] == "long" else -1
        pnl = segno * (prezzo - posizione["prezzo_entrata"]) * posizione["qty"]
        pnl -= cfg.costo_pct * posizione["prezzo_entrata"] * posizione["qty"]  # costi
        capitale += pnl
        trades.append({**posizione, "data_uscita": data, "prezzo_uscita": prezzo,
                       "motivo": motivo, "pnl": pnl})
        posizione = None

    for data, r in df.iterrows():
        o, h, l, c = r["open"], r["high"], r["low"], r["close"]
        bloccato_oggi = False  # ogni giorno il limite giornaliero riparte

        # ── 1. ORDINI ALL'APERTURA ──────────────────────────────
        if chiusura_forzata and posizione:
            chiudi(data, o, chiusura_forzata)
        chiusura_forzata = None

        if ordine_entrata and posizione is None:
            posizione = {"side": ordine_entrata["side"], "data_entrata": data,
                         "prezzo_entrata": o, "qty": ordine_entrata["qty"],
                         "sl": ordine_entrata["sl"], "tp": ordine_entrata["tp"]}
        ordine_entrata = None

        # ── 2. STOP LOSS / TAKE PROFIT DURANTE IL GIORNO ────────
        if posizione:
            prezzo, motivo = _prezzo_uscita(posizione["side"], o, h, l,
                                            posizione["sl"], posizione["tp"])
            if prezzo is not None:
                chiudi(data, prezzo, motivo)

        # ── 3. CHIUSURA: EQUITY E REGOLE PROP FIRM ──────────────
        pnl_aperto = 0.0
        if posizione:
            segno = 1 if posizione["side"] == "long" else -1
            pnl_aperto = segno * (c - posizione["prezzo_entrata"]) * posizione["qty"]
        eq = capitale + pnl_aperto
        equity[data] = eq

        if eq - equity_ieri <= -cfg.perdita_giornaliera:
            bloccato_oggi = True
        if eq <= cfg.capitale_iniziale - cfg.perdita_massima:
            conto_perso = True
        if eq >= cfg.capitale_iniziale + cfg.profit_target:
            target_raggiunto = True
        equity_ieri = eq

        if posizione and (target_raggiunto or conto_perso):
            chiusura_forzata = "TARGET" if target_raggiunto else "MAX LOSS"
        if posizione and data > fine:
            chiusura_forzata = "FINE PERIODO"

        # Nuovo segnale: solo nel periodo, senza posizioni aperte e senza blocchi
        puo_operare = (inizio <= data <= fine and posizione is None
                       and not bloccato_oggi and not target_raggiunto and not conto_perso)
        # Stop loss e take profit in %: fissi (tesi) oppure, se i segnali hanno la colonna
        # "sl_pct" (fase 11, versione adattata alla volatilità), diversi per ogni giorno.
        # Il rapporto rischio/rendimento resta sempre quello di cfg (es. 1:3).
        sl_pct = r.get("sl_pct", np.nan)
        if not sl_pct or np.isnan(sl_pct):
            sl_pct = cfg.stop_loss_pct
        tp_pct = sl_pct * cfg.take_profit_pct / cfg.stop_loss_pct

        # Quantità: fissa (tesi) oppure calcolata per rischiare cfg.rischio_per_trade.
        # Si usa la chiusura di oggi: il prezzo vero di entrata (apertura di domani)
        # non si conosce ancora, come nella realtà.
        if cfg.rischio_per_trade:
            qty = cfg.rischio_per_trade / (c * sl_pct)
        else:
            qty = cfg.qty
        if puo_operare and r["long_signal"]:
            ordine_entrata = {"side": "long", "qty": qty, "sl": c * (1 - sl_pct),
                              "tp": c * (1 + tp_pct)}
        elif puo_operare and r["short_signal"]:
            ordine_entrata = {"side": "short", "qty": qty, "sl": c * (1 + sl_pct),
                              "tp": c * (1 - tp_pct)}

    # Se i dati finiscono con una posizione ancora aperta, la chiudo all'ultimo prezzo
    if posizione:
        chiudi(df.index[-1], df["close"].iloc[-1], "FINE DATI")
        equity[df.index[-1]] = capitale

    # Colonne sempre presenti, anche se la strategia non ha fatto nessuna operazione
    colonne = ["side", "data_entrata", "prezzo_entrata", "qty", "sl", "tp",
               "data_uscita", "prezzo_uscita", "motivo", "pnl"]
    trades = pd.DataFrame(trades, columns=colonne)
    equity = pd.Series(equity, name="equity")
    return trades, equity


def riepilogo(trades: pd.DataFrame, cfg: Config = Config()) -> dict:
    """Numeri principali del backtest (le metriche complete arriveranno in metrics.py)."""
    if trades.empty:
        return {"operazioni": 0}
    vinte = trades[trades["pnl"] > 0]
    perse = trades[trades["pnl"] <= 0]
    return {
        "operazioni": len(trades),
        "long": int((trades["side"] == "long").sum()),
        "short": int((trades["side"] == "short").sum()),
        "vinte": len(vinte),
        "perse": len(perse),
        "win_rate_%": round(len(vinte) / len(trades) * 100, 2),
        "pnl_netto_$": round(float(trades["pnl"].sum()), 2),
        "pnl_netto_%": round(float(trades["pnl"].sum()) / cfg.capitale_iniziale * 100, 2),
        "profit_factor": round(float(vinte["pnl"].sum() / abs(perse["pnl"].sum())), 3)
                         if len(perse) and perse["pnl"].sum() != 0 else float("inf"),
    }


# ─── PROVA RAPIDA ─────────────────────────────────────────────
# "python -m src.backtest": esegue le due varianti e mostra i risultati principali.
if __name__ == "__main__":
    from pathlib import Path

    from src.data import load_yahoo
    from src.strategy import add_signals

    prezzi = load_yahoo()
    results_dir = Path(__file__).resolve().parent.parent / "results"

    for nome, long_only in [("Bidirezionale", False), ("Long Only", True)]:
        segnali = add_signals(prezzi, long_only=long_only)
        trades, equity = run_backtest(segnali)

        print(f"\n===== {nome.upper()} =====")
        for voce, valore in riepilogo(trades).items():
            print(f"  {voce:<15} {valore}")

        file = results_dir / f"trades_{nome.lower().replace(' ', '_')}.csv"
        trades.to_csv(file, index=False)
        print(f"Elenco operazioni salvato in: {file.name}")
