# Roadmap

Obiettivo: replicare in Python l'analisi empirica della tesi e verificare se le sue
conclusioni reggono in periodi, strumenti e regimi di mercato diversi.

Regola valida per tutte le fasi: **i parametri delle strategie non si ottimizzano**
(SMA 14/28, dip 3% su massimo a 20 giorni, filtro SMA 200, SL 1% / TP 3%).
Restano quelli della tesi, così ogni periodo e strumento nuovo è un test fuori campione.

---

## Parte A — Replica della tesi ✅

| Fase | Cosa | Stato |
|---|---|---|
| 0 | Setup: ambiente, struttura, repo | ✅ |
| 1 | Dati: prezzi giornalieri dell'oro (`data.py`) | ✅ |
| 2 | Strategia SMA 14/28 crossover (`strategy.py`) | ✅ |
| 3 | Motore di backtest con regole prop firm (`backtest.py`) | ✅ |
| 4 | Metriche e curva dell'equity (`metrics.py`) | ✅ |
| 4b | Buy the Dip e Buy & Hold come benchmark | ✅ |
| 5 | Monte Carlo della challenge FTMO (`montecarlo.py`) | ✅ |
| 6 | Grafici, comando unico `run_all`, README | ✅ |

## Parte B — Robustezza: le conclusioni reggono fuori dal campione?

| Fase | Cosa | Dettaglio | Domanda a cui risponde |
|---|---|---|---|
| 7 | **Sizing a rischio fisso e costi di transazione** | Quantità calcolata per rischiare una cifra fissa a trade (come la Strategia X), invece di 1 oncia; spread e commissioni. Prerequisito per confrontare strumenti diversi. | Le strategie superano la challenge con il sizing della Strategia X, al netto dei costi? |
| 8 | **Storico lungo sull'oro (2005-2026) e regimi di mercato** | Include la crisi 2008, il ribasso dell'oro 2011-2015 (circa −45%), il Covid 2020, il rialzo dei tassi 2022. Risultati per anno e per regime (rialzista, ribassista, laterale). | Le strategie funzionano solo quando l'oro sale? |
| 9 | **Challenge a finestre mobili** | Una challenge nuova che parte ogni mese dal 2005 a oggi (circa 240): percentuale storica di superamento, tempo medio, andamento nel tempo. Usa la sequenza vera dei prezzi, non un campionamento casuale. | Quante challenge sarebbero state superate davvero, e in quali periodi? |
| 10 | **Altri strumenti** | Stesse analisi su EUR/USD, S&P 500, DAX, Brent, Bitcoin (oltre all'oro): gli strumenti più usati nelle prop firm, con regimi diversi (laterale, trend, alta volatilità). | Le conclusioni dipendono dall'oro o valgono in generale? |
| 11 | **Monte Carlo avanzato ed economia del trader** | Block bootstrap (mantiene le sequenze di trade buoni e cattivi), tentativi ripetuti, fee, profit split del 90%: guadagno netto atteso per il trader rispetto a un conto personale. | Conviene davvero al trader retail? (collegamento con tesi, par. 3.1) |
| 12 | **Sintesi e README finale** | Sezione "robustezza" nel README, tabella riassuntiva strumento × strategia, conclusioni. | Qual è la risposta finale alla domanda di ricerca? |

## Parte C — Tesi e verifica

| Fase | Cosa |
|---|---|
| 13 | Pubblicazione della tesi (PDF) e del codice Pine Script nel repo (dopo aver avvisato il relatore) |
| 14 | Verifica con i dati OANDA esportati da TradingView: i numeri Python devono coincidere con quelli della tesi |
