# Roadmap

Obiettivo: replicare in Python l'analisi empirica della tesi e superare, uno per uno,
i limiti dichiarati nella tesi stessa (par. 3.2.3 e Conclusioni), per rispondere alla
domanda: **a un trader retail conviene una prop firm?**

---

## I limiti della tesi e dove vengono affrontati

| Limite dichiarato in tesi | Fase |
|---|---|
| Pochi trade (39 e 20): niente test di significatività statistica | 8 ✅, 11 ✅ |
| Un solo sottostante (XAU/USD) | 11 ✅ |
| Un solo intervallo temporale (2022-2026), in una fase rialzista | 8 ✅, 9 ✅ |
| Risultati sensibili ai parametri (SMA 14/28, stop loss, take profit) | 10 ✅ |
| Nessuna validazione out-of-sample o walk-forward: rischio di overfitting | 10 ✅ |
| Strategia Y mai testata su dati reali | 7 ✅ |
| Buy the Dip indicata come estensione non sviluppata | 4b ✅ |
| Monte Carlo su ipotesi favorevoli: challenge superata al primo tentativo, fee rimborsata, payout certo (par. 3.1) | 12 ✅, 12b ✅ |
| Regressione sul pricing: 89 contratti di sole 7 prop firm, osservazioni correlate (cap. 1) | 15 ✅ |
| Un solo broker (OANDA): dati Yahoo da confrontare con quelli della tesi | 14 ✅ |
| Una sola prop firm (FTMO 2-Step) con regole semplificate | 16 |
| Backtest con 1 oncia fissa: non usa il sizing della Strategia X; drawdown massimo non implementato nel Pine Script | 7 ✅ |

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

## Parte B — Superare i limiti della tesi

| Fase | Cosa | Domanda a cui risponde |
|---|---|---|
| 7 ✅ | **Sizing a rischio fisso, costi, Strategia Y.** Quantità calcolata per rischiare una cifra fissa a trade (come la Strategia X) invece di 1 oncia; spread e commissioni; Strategia Y (SL 1%, TP 1%) testata sui dati reali. | Con il sizing e i costi realistici, le strategie X e Y superano la challenge? |
| 8 ✅ | **Oro dal 2005 e regimi di mercato.** Crisi 2008, ribasso 2011-2015 (circa −45%), Covid 2020, rialzo tassi 2022. Risultati per anno e per regime. Con centinaia di trade: test statistici sul win rate (è davvero sotto la soglia di pareggio? è compatibile con il 44% ipotizzato?). | Le strategie funzionano solo quando l'oro sale? I risultati sono statisticamente significativi? |
| 9 ✅ | **Challenge a finestre mobili.** Una challenge nuova che parte ogni mese dal 2005 a oggi (circa 240), sulla sequenza vera dei prezzi. | Quante challenge sarebbero state superate davvero, e in quali periodi? |
| 10 ✅ | **Sensibilità ai parametri, out-of-sample e walk-forward.** Risultati su una griglia di parametri (per mostrarne la dipendenza, non per scegliere il migliore); parametri scelti su un periodo e verificati su quello successivo. | Le conclusioni dipendono dalla scelta 14/28, 1%/3%? Una strategia "ottimizzata" regge nel periodo dopo? |
| 11 ✅ | **Altri strumenti.** EUR/USD, GBP/USD, S&P 500, DAX, Brent, Bitcoin, oltre all'oro. SL/TP in percentuale fissa (regola della tesi) e in versione adattata alla volatilità di ogni strumento (ATR). | Le conclusioni dipendono dall'oro o valgono per gli strumenti più tradati nelle prop firm? |
| 11b ✅ | **Analisi completa per ogni strumento.** Tutte le analisi fatte sull'oro (periodo della tesi, storico e regimi, Monte Carlo, challenge mensili, sensibilità e walk-forward) ripetute per i 7 strumenti, più il Buy & Hold con le regole FTMO. Un report per strumento in `results/instruments/`. | Le conclusioni sull'oro valgono strumento per strumento? Una strategia batte il semplice Buy & Hold? |
| 12 ✅ | **Conviene al trader?** Percorsi sulla sequenza vera dei prezzi (più realistici del block bootstrap, vedi fase 9), tentativi ripetuti e fee, profit split, rischio di mancato payout; confronto con un conto personale. Le ipotesi favorevoli del par. 3.1 vengono tolte una alla volta. | Quanto guadagna o perde in media un trader retail che paga la challenge? |
| 12b ✅ | **Buy & Hold con le regole FTMO e costi di swap.** Stesso percorso del trader della fase 12, comprando e tenendo lo strumento; confronto con il conto personale. | La prop firm conviene se il trader si limita a comprare e tenere? |
| 13 ✅ | **Sintesi e README finale.** Tabella strumento × strategia, risposta finale alla domanda di ricerca. | Qual è la risposta finale? |

Regola: per le conclusioni si usano i parametri della tesi. La griglia della fase 10 serve a mostrare
quanto i risultati dipendono dai parametri, non a cercare la combinazione migliore (overfitting).

## Parte C — Verifica e pubblicazione

| Fase | Cosa |
|---|---|
| 14 ✅ | Confronto con TradingView/OANDA: Pine Script riproduce la tesi; Python (dati Yahoo) dà gli stessi totali ma operazioni diverse per via dei dati. Confronto operazione per operazione sui prezzi OANDA non possibile (export a pagamento) |
| 15 ✅ | Regressione sul pricing delle challenge (cap. 1 della tesi) in Python, con errori standard per cluster e, se possibile, più prop firm |
| 16 | Altre regole e altre prop firm: FTMO 1-Step, trailing drawdown (soglia di perdita che segue i profitti), prop firm del dataset sul pricing |
| 17 | Pubblicazione nel repo della tesi, del codice Pine Script, del paper con l'analisi completa e dell'addendum alla tesi (dopo aver avvisato il relatore) |
| 18 | Versione inglese della tesi e del paper |
