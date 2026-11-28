"""
fase11b_completa.py — L'analisi completa fatta sull'oro, ripetuta per ogni strumento.

Per ognuno dei 7 strumenti (oro, EUR/USD, GBP/USD, S&P 500, DAX, Brent, Bitcoin)
si rifanno TUTTE le analisi delle fasi precedenti:

  A. Backtest nel periodo della tesi (06/05/2022 - 05/05/2026) con le regole FTMO
     (rischio 2.000 $ a trade, costi): metriche, esito della challenge, curva dell'equity
     (fasi 4 e 7)
  B. Buy & Hold con le regole FTMO: si comprano 200.000 $ di strumento e si tengono
     (termine di confronto)
  C. Storico completo (dal 2005 o dalla prima data disponibile): risultati per anno e
     per regime di mercato dello strumento, test statistici (fase 8)
  D. Monte Carlo: probabilità di superare entrambe le fasi ripescando a caso i trade
     reali (fase 5)
  E. Una challenge iniziata ogni mese, con esito entro 24 mesi, compreso il Buy & Hold
     (fase 9)
  F. Sensibilità ai parametri e walk-forward (fase 10)

Ogni strategia è testata con le due regole di stop della fase 11:
"% fissa" (SL 1% / TP 3%, regola della tesi) e "ATR" (SL 1 ATR / TP 3 ATR).
La sensibilità (F) usa la regola della tesi: la griglia degli stop loss (0,5%-2%)
mostra già come cambiano i risultati con stop diversi.

I risultati di ogni strumento vanno in results/strumenti/<nome>/, con un REPORT.md
che li riassume. Il confronto tra strumenti va in results/fase11b_confronto.csv.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd

from src.backtest import Config, config_ftmo, run_backtest
from src.fase8_storico import RISCHIO, p_al_massimo, p_almeno, wilson
from src.fase9_finestre import una_challenge
from src.fase10_parametri import (griglia_dip, griglia_sma, griglia_uscite, plot_sensibilita,
                                  plot_walk_forward, sintesi, walk_forward)
from src.fase11_strumenti import STRUMENTI, carica
from src.metrics import compute_metrics, plot_equity
from src.montecarlo import Challenge, challenge_completa, esiti_bootstrap
from src.strategy import DATA_FINE, DATA_INIZIO, add_atr_stops, add_dip_signals, add_signals

RESULTS = Path(__file__).resolve().parent.parent / "results"
FINE = "2026-05-05"
ULTIMO_INIZIO = "2024-05"
ILLIMITATO = 1e12
STRATEGIE = ["Bidirezionale", "Long Only", "Buy the Dip"]
VERSIONI = ["% fissa", "ATR"]


def cartella(nome: str) -> Path:
    slug = nome.lower().replace("/", "").replace("&", "").replace(" ", "_").replace("__", "_")
    d = RESULTS / "strumenti" / slug
    d.mkdir(parents=True, exist_ok=True)
    return d


def segnali_strategie(prezzi) -> dict:
    base = {"Bidirezionale": add_signals(prezzi),
            "Long Only": add_signals(prezzi, long_only=True),
            "Buy the Dip": add_dip_signals(prezzi)}
    return {(s, v): (seg if v == "% fissa" else add_atr_stops(seg)) for s, seg in base.items() for v in VERSIONI}


# ─── B. Buy & Hold con le regole FTMO ───────────────────────────

def buy_and_hold_challenge(prezzi: pd.DataFrame, inizio: pd.Timestamp, mesi: int = 24) -> dict:
    """Compra 200.000 $ di strumento all'apertura del giorno `inizio` e li tiene.

    Fase 1: superata se il conto sale del 10% prima di scendere del 10% (sulle chiusure).
    Fase 2: conto nuovo dal giorno dopo, target +5%. Esito entro `mesi` mesi.
    """
    scadenza = inizio + pd.DateOffset(months=mesi)

    def fase(da, target):
        p = prezzi.loc[da:scadenza]
        if len(p) == 0:
            return "non conclusa", None
        rapporto = p["close"] / p["open"].iloc[0]
        su = rapporto[rapporto >= 1 + target]
        giu = rapporto[rapporto <= 0.90]
        if len(su) and (not len(giu) or su.index[0] < giu.index[0]):
            return "superata", su.index[0]
        if len(giu):
            return "fallita", giu.index[0]
        return "non conclusa", None

    e1, d1 = fase(inizio, 0.10)
    if e1 != "superata":
        return {"esito": e1, "mesi": np.nan, "fase 1": e1}
    dopo = prezzi.index[prezzi.index > d1]
    if len(dopo) == 0:
        return {"esito": "non conclusa", "mesi": np.nan, "fase 1": e1}
    e2, d2 = fase(dopo[0], 0.05)
    if e2 == "superata":
        return {"esito": "funded", "mesi": round((d2 - inizio).days / 30.44, 1), "fase 1": e1}
    return {"esito": e2, "mesi": np.nan, "fase 1": e1}


def riepilogo_challenge(df: pd.DataFrame) -> dict:
    funded = df["esito"] == "funded"
    p = funded.mean()
    return {"Challenge": len(df),
            "Funded 24 mesi %": round(p * 100, 1),
            "Funded 12 mesi %": round((funded & (df["mesi"] <= 12)).mean() * 100, 1),
            "Fallite %": round((df["esito"] == "fallita").mean() * 100, 1),
            "Non concluse %": round((df["esito"] == "non conclusa").mean() * 100, 1),
            "Fee attese per un funded $": round(1_080 / p) if p > 0 else np.inf}


# ─── C. Regimi di mercato dello strumento ──────────────────────

def regimi(prezzi, inizio) -> pd.DataFrame:
    p = prezzi.loc[inizio:FINE, "close"]
    g = p.groupby(p.index.year)
    anni = pd.DataFrame({"Rendimento %": (g.last() / g.first() - 1) * 100})
    anni["Regime"] = np.select([anni["Rendimento %"] >= 10, anni["Rendimento %"] <= -10],
                               ["rialzista", "ribassista"], "laterale")
    return anni


def stat_trades(t: pd.DataFrame) -> dict:
    n, k = len(t), int((t["R"] > 0).sum())
    lo, hi = wilson(k, n)
    return {"Operazioni": n, "Win rate %": round(k / n * 100, 1) if n else np.nan,
            "IC 95%": f"{lo * 100:.0f}-{hi * 100:.0f}%" if n else "-",
            "R medio": round(t["R"].mean(), 3) if n else np.nan,
            "R totale": round(t["R"].sum(), 1),
            "p: WR sotto 43,75%": round(p_al_massimo(k, n, 0.4375), 4) if n else np.nan,
            "p: WR sopra pareggio": round(p_almeno(k, n, 0.25), 4) if n else np.nan}


def plot_storico(prezzi, inizio, curve, anni, nome, path):
    import matplotlib.pyplot as plt
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8), sharex=True, gridspec_kw={"height_ratios": [1, 1.3]})
    p = prezzi.loc[inizio:FINE, "close"]
    ax1.plot(p.index, p.values, color="#555555", linewidth=1.1)
    ax1.set_yscale("log")
    ax1.set_ylabel(nome)
    ax1.set_title(f"{nome}: prezzo e R cumulati delle strategie (SL 1% / TP 3%, 1R = 2.000 \\$ di rischio)")
    colori = {"Bidirezionale": "#d62728", "Long Only": "#2ca02c", "Buy the Dip": "#1f77b4"}
    for s, serie in curve.items():
        ax2.plot(serie.index, serie.values, label=s, color=colori[s], linewidth=1.6)
    ax2.axhline(0, color="gray", linewidth=1, linestyle=":")
    ax2.set_ylabel("R cumulati")
    ax2.legend(loc="upper left")
    for anno, r in anni.iterrows():
        colore = {"ribassista": "#f4cccc", "rialzista": "#d9ead3"}.get(r["Regime"])
        if colore:
            for ax in (ax1, ax2):
                ax.axvspan(pd.Timestamp(f"{anno}-01-01"), pd.Timestamp(f"{anno}-12-31"),
                           color=colore, alpha=0.6, linewidth=0)
    ax2.text(0.99, 0.02, f"Sfondo verde: anni con {nome} >= +10%  |  rosso: <= -10%",
             transform=ax2.transAxes, ha="right", fontsize=9, color="gray")
    for ax in (ax1, ax2):
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


# ─── Analisi completa di uno strumento ─────────────────────────

def analizza(nome: str, ticker: str, costo: float) -> dict:
    import matplotlib.pyplot as plt

    d = cartella(nome)
    prezzi = carica(ticker)
    inizio = max(pd.Timestamp("2005-01-03"), prezzi.index[0] + pd.DateOffset(years=1))
    inizio = prezzi.index[prezzi.index >= inizio][0]
    print(f"\n### {nome} ({ticker}) — dati dal {prezzi.index[0].date()}, storico dal {inizio.date()}")
    segnali = segnali_strategie(prezzi)
    conf = {"Strumento": nome, "Storico dal": str(inizio.date())}

    # A. Periodo della tesi con regole FTMO
    tabA, curve = {}, {}
    for (s, v), seg in segnali.items():
        cfg = config_ftmo(costo_pct=costo)
        t, eq = run_backtest(seg, cfg)
        m = compute_metrics(t, eq, prezzi, cfg)
        tabA[(s, v)] = {k: m[k] for k in ["Operazioni", "Win rate %", "Win rate di pareggio %", "P&L netto $",
                                          "P&L netto %", "Profit factor", "Max drawdown %",
                                          "Esito challenge", "Data esito"]}
        if v == "% fissa":
            curve[s] = eq
        conf[f"Tesi 2022-26 {s} ({v})"] = m["Esito challenge"]
    tabA = pd.DataFrame(tabA)
    tabA.to_csv(d / "A_periodo_tesi_ftmo.csv")
    fig = plot_equity(curve, path=d / "A_equity_periodo_tesi.png", cfg=config_ftmo(),
                      titolo=f"{nome} — challenge FTMO 06/05/2022-05/05/2026, SL 1% / TP 3%, con costi",
                      linee_soglia=True)
    plt.close(fig)

    # B. Buy & Hold nel periodo della tesi
    primo = prezzi.index[prezzi.index >= pd.Timestamp(DATA_INIZIO)][0]
    bh = buy_and_hold_challenge(prezzi, primo, mesi=48)
    var = (prezzi.loc[:DATA_FINE, "close"].iloc[-1] / prezzi.loc[primo, "open"] - 1) * 100
    conf["Tesi 2022-26 Buy & Hold"] = bh["esito"]
    conf["Variazione strumento 2022-26 %"] = round(var, 1)

    # C. Storico completo: per anno e per regime
    anni = regimi(prezzi, inizio)
    cfg_c = Config(capitale_iniziale=200_000.0, perdita_giornaliera=ILLIMITATO, perdita_massima=ILLIMITATO,
                   profit_target=ILLIMITATO, rischio_per_trade=RISCHIO, costo_pct=costo,
                   inizio=str(inizio.date()), fine=FINE)
    totali, per_regime, per_anno, curve_R, R_reali = {}, {}, {}, {}, {}
    for (s, v), seg in segnali.items():
        t, _ = run_backtest(seg, cfg_c)
        t["R"] = t["pnl"] / RISCHIO
        t["anno"] = pd.to_datetime(t["data_entrata"]).dt.year
        t["regime"] = t["anno"].map(anni["Regime"])
        totali[(s, v)] = stat_trades(t)
        for reg, g in t.groupby("regime"):
            per_regime[(s, v, reg)] = stat_trades(g)
        per_anno[(s, v)] = t.groupby("anno")["R"].sum().round(1)
        R_reali[(s, v)] = t["R"].values
        if v == "% fissa":
            curve_R[s] = t.set_index(pd.to_datetime(t["data_uscita"]))["R"].cumsum()
        conf[f"WR {s} ({v}) %"] = totali[(s, v)]["Win rate %"]
        conf[f"p sopra pareggio {s} ({v})"] = totali[(s, v)]["p: WR sopra pareggio"]
    pd.DataFrame(totali).to_csv(d / "C_storico_totali.csv")
    pd.DataFrame(per_regime).to_csv(d / "C_storico_per_regime.csv")
    per_anno = pd.DataFrame(per_anno).reindex(anni.index)
    per_anno.insert(0, ("Strumento", "Regime"), anni["Regime"])
    per_anno.insert(0, ("Strumento", "Rendimento %"), anni["Rendimento %"].round(1))
    per_anno.to_csv(d / "C_storico_per_anno_R.csv")
    plot_storico(prezzi, inizio, curve_R, anni, nome, d / "C_storico.png")

    # D. Monte Carlo (bootstrap dei trade reali, entrambe le fasi)
    mc = {}
    for key, R in R_reali.items():
        if len(R) >= 10:
            mc[key] = challenge_completa(lambda n, m, g, R=R: esiti_bootstrap(R, n, m, g), Challenge(), 5_000)
    mc = pd.DataFrame(mc)
    mc.to_csv(d / "D_montecarlo_bootstrap.csv")

    # E. Challenge mensili (compreso il Buy & Hold)
    mesi = pd.period_range(inizio.to_period("M"), ULTIMO_INIZIO, freq="M")
    inizi = [prezzi.index[prezzi.index >= m.start_time][0] for m in mesi]
    tabE = {}
    for (s, v), seg in segnali.items():
        tabE[(s, v)] = riepilogo_challenge(pd.DataFrame([una_challenge(seg, i, costo) for i in inizi]))
        conf[f"Funded 24m {s} ({v}) %"] = tabE[(s, v)]["Funded 24 mesi %"]
    tabE[("Buy & Hold", "-")] = riepilogo_challenge(pd.DataFrame([buy_and_hold_challenge(prezzi, i) for i in inizi]))
    conf["Funded 24m Buy & Hold %"] = tabE[("Buy & Hold", "-")]["Funded 24 mesi %"]
    tabE = pd.DataFrame(tabE)
    tabE.to_csv(d / "E_challenge_mensili.csv")

    # F. Sensibilità e walk-forward (regola della tesi)
    g_bi, t_bi = griglia_sma(prezzi, cfg=cfg_c)
    g_lo, _ = griglia_sma(prezzi, long_only=True, cfg=cfg_c)
    g_usc = griglia_uscite(prezzi, cfg_c)
    g_dip, t_dip = griglia_dip(prezzi, cfg_c)
    sens = pd.DataFrame({"SMA long/short": sintesi(g_bi), "SMA long only": sintesi(g_lo),
                         "Uscite (SMA 14/28)": sintesi(g_usc), "Buy the Dip": sintesi(g_dip)}, dtype=object)
    sens.to_csv(d / "F_sensibilita.csv")
    fig = plot_sensibilita(g_bi, g_lo, g_usc, g_dip, d / "F_sensibilita.png",
                           sottotitolo=f"{nome} {inizio.year}-2026")
    plt.close(fig)
    primo_test = inizio.year + 5
    wf_bi, tot_bi = walk_forward(t_bi, (14, 28), lambda c: f"SMA {int(c[0])}/{int(c[1])}", primo_test)
    wf_dip, tot_dip = walk_forward(t_dip, (3.0, 20), lambda c: f"dip {c[0]:g}% / max {int(c[1])} g", primo_test)
    wf = pd.DataFrame({"SMA long/short": pd.Series(tot_bi), "Buy the Dip": pd.Series(tot_dip)}, dtype=object)
    wf.to_csv(d / "F_walkforward.csv")
    fig = plot_walk_forward({"SMA crossover long/short": wf_bi, "Buy the Dip": wf_dip},
                            d / "F_walkforward.png", sottotitolo=f" — {nome}")
    plt.close(fig)
    conf["Combinazioni SMA L/S con vantaggio significativo %"] = sens.loc["Con vantaggio significativo (p < 0,05) %", "SMA long/short"]
    conf["Combinazioni Buy the Dip con vantaggio significativo %"] = sens.loc["Con vantaggio significativo (p < 0,05) %", "Buy the Dip"]
    conf["WF Buy the Dip: ottimizzato / parametri tesi / senno di poi (R)"] = (
        f"{tot_dip['Walk-forward (out-of-sample)']} / {tot_dip['Parametri della tesi']} / {tot_dip['Migliore col senno di poi']}")

    scrivi_report(d, nome, ticker, costo, inizio, tabA, bh, var, pd.DataFrame(totali), mc, tabE, sens, wf)
    return conf


def _md(df: pd.DataFrame) -> str:
    """Tabella in formato markdown, senza librerie aggiuntive."""
    df = df.copy()
    df.columns = [" ".join(map(str, c)) if isinstance(c, tuple) else str(c) for c in df.columns]
    righe = ["| | " + " | ".join(df.columns) + " |", "|---" * (len(df.columns) + 1) + "|"]
    for idx, r in df.iterrows():
        righe.append(f"| {idx} | " + " | ".join("" if pd.isna(x) else str(x) for x in r.values) + " |")
    return "\n".join(righe)


def scrivi_report(d, nome, ticker, costo, inizio, tabA, bh, var, totali, mc, tabE, sens, wf):
    testo = f"""# {nome} — analisi completa

Dati: `{ticker}` (Yahoo Finance), giornalieri. Storico analizzato dal {inizio.date()} al {FINE}.
Rischio 2.000 $ a trade (1% di un conto FTMO da 200.000 $), costi stimati {costo * 100:.3f}% a operazione.
"% fissa" = SL 1% / TP 3% (regola della tesi); "ATR" = SL 1 ATR(14) / TP 3 ATR.
File generato automaticamente da `src/fase11b_completa.py`.

## A. Periodo della tesi (06/05/2022 - 05/05/2026), regole FTMO

{_md(tabA)}

![Equity](A_equity_periodo_tesi.png)

## B. Buy & Hold con le regole FTMO (200.000 $ di {nome} comprati il 06/05/2022)

Variazione di {nome} nel periodo: {var:+.1f}%. Esito della challenge (fase 1 + fase 2): **{bh['esito']}**.

## C. Storico completo: tutte le operazioni (senza regole di challenge)

{_md(totali)}

![Storico](C_storico.png)

Risultati per regime di mercato e anno per anno: `C_storico_per_regime.csv`, `C_storico_per_anno_R.csv`.

## D. Monte Carlo: probabilità di superare entrambe le fasi (bootstrap dei trade reali)

{_md(mc)}

## E. Una challenge iniziata ogni mese, esito entro 24 mesi

{_md(tabE)}

## F. Sensibilità ai parametri e walk-forward (regola della tesi)

{_md(sens)}

![Sensibilità](F_sensibilita.png)

{_md(wf)}

![Walk-forward](F_walkforward.png)
"""
    (d / "REPORT.md").write_text(testo, encoding="utf-8")


def main():
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 60)
    confronto = []
    for nome, (ticker, costo) in STRUMENTI.items():
        confronto.append(analizza(nome, ticker, costo))
    confronto = pd.DataFrame(confronto).set_index("Strumento").T
    confronto.to_csv(RESULTS / "fase11b_confronto.csv")
    print("\n=== CONFRONTO TRA STRUMENTI ===\n")
    print(confronto.to_string())
    print("\nSalvati: results/fase11b_confronto.csv e una cartella per strumento in results/strumenti/ "
          "(con REPORT.md)")


if __name__ == "__main__":
    main()
