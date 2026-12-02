# Prop Firm Challenge Analysis

🇬🇧 [English version](README.md)

**A un trader retail conviene una challenge di una prop firm? Una strategia sistematica con una buona gestione del rischio riesce a superarla?**

Questo repository estende la parte empirica della mia tesi triennale in Economia Aziendale all'Università degli Studi di Perugia (2026), *"Prop Firms e Trading Retail: modelli di business, regolamentazione e profili di rischio per l'investitore"* (relatore: Prof. Alberto Burchi).

Nella tesi i backtest erano stati fatti in Pine Script su TradingView e la simulazione Monte Carlo in Excel, su un solo strumento e su quattro anni. Qui l'analisi è stata rifatta da capo in Python, si può riprodurre con un solo comando ed è stata estesa per superare i limiti indicati nella tesi stessa (par. 3.2.3): 21 anni di dati, sette strumenti, test statistici, sensibilità ai parametri, validazione walk-forward e il conto economico completo del trader.

## Risultati principali

1. **Il win rate ipotizzato nella simulazione della tesi (43,75%) non si osserva mai.** Su 7 strumenti, 3 strategie e due regole di stop, il win rate più alto è il 38,5%. Sull'oro, in 21 anni, l'ipotesi è respinta statisticamente (p < 0,01).
2. **Le strategie SMA crossover non hanno un vantaggio robusto.** Sull'oro solo 1 delle 22 coppie di medie mobili testate risulta significativa, cioè circa quanto ci si aspetterebbe per puro caso, e lo stesso vale sugli altri mercati. Ottimizzare i parametri non aiuta sui dati mai visti.
3. **Superare la challenge dipende soprattutto da cosa fa il mercato dopo l'inizio, non dalla strategia.** Con una challenge iniziata ogni mese dal 2005, comprare e tenere S&P 500, DAX o oro porta al conto funded in circa metà dei mesi, più di qualsiasi strategia attiva su quei mercati.
4. **Per la maggior parte dei trader la prop firm è un costo.** Considerando tentativi ripetuti, fee, profit split del 90% e rimborso della fee, in 18 combinazioni strumento-strategia su 21 almeno l'80% dei trader perde soldi. Con la strategia della tesi sull'oro li perde il 91%. La prop firm conviene solo con un vantaggio su un asset in forte rialzo (oro, Bitcoin), grazie alla leva.
5. **Simulazioni e backtest ottimizzati sovrastimano le probabilità.** Un Monte Carlo che ripesca i trade a caso dava a una strategia l'86% di probabilità di superare la challenge; con la sequenza vera dei prezzi si scende al 52%. Un backtest ottimizzato promette il 17-45% in più di quello che un trader ottiene su dati nuovi.
6. **Il prezzo di una challenge dipende dalla dimensione del conto e dalla prop firm.** La regressione della tesi è replicata esattamente (R² 0,78). In scala logaritmica il modello spiega il 93% del prezzo: un conto più grande dell'1% costa circa lo 0,75% in più. A parità di condizioni del contratto FTMO costa più del doppio della media e FundingPips circa il 40% in meno; con solo 7 prop firm l'effetto del profit split diventa al limite della significatività.
7. **I risultati non dipendono da FTMO 2-Step.** Le stesse analisi (una challenge iniziata ogni mese e il conto economico completo del trader) sono state ripetute con altri tre tipi di challenge usati da FTMO, The5ers e FundingPips: una challenge in una sola fase con perdita massima trailing di fine giornata, una in due fasi con obiettivo iniziale dell'8% e una in una sola fase con perdita massima del 6%. Con qualsiasi regola, in almeno 15 combinazioni strumento-strategia su 21 perdono denaro almeno quattro trader su cinque.

Questi risultati confermano e rafforzano la conclusione della tesi: strategie che sembrano solide in una simulazione favorevole non superano con regolarità una challenge sui mercati reali. Nel valutare una prop firm, il trader retail dovrebbe considerare le fee e il rischio di mercato, non il capitale nominale offerto.

## Documenti

| Documento | Lingua | |
|---|---|---|
| Tesi di laurea triennale, con addendum sull'analisi in Python | Italiano (originale) | [PDF](docs/Tesi_Prop_Firms_Carletti_2026_IT.pdf) |
| Paper: *Le challenge delle prop firm convengono al trader retail? Una verifica empirica su 21 anni di dati e sette strumenti* | Italiano (originale) | [PDF](docs/Paper_Prop_firm_challenge_verifica_empirica_IT.pdf) |
| Paper: *Do prop firm challenges pay off for retail traders?* | Inglese (traduzione) | [PDF](docs/Paper_Prop_firm_challenges_empirical_test_EN.pdf) |
| Script Pine Script originali della tesi (XAU/USD, SMA 14/28, long/short e long only) | Pine Script v6 | [pine/](pine/) |

Il paper contiene l'analisi completa di questo repository, con tutte le tabelle e i grafici. La tesi è riprodotta così come è stata discussa; è stato aggiunto solo l'addendum finale.

## Prova: valuta il tuo contratto (demo)

**▶ Apri l'app: [prop-firm-challenge-analysis-bsfphzggepwjnvkdzcwtch.streamlit.app](https://prop-firm-challenge-analysis-bsfphzggepwjnvkdzcwtch.streamlit.app/)**

Una web app (`app/streamlit_app.py`) applica il metodo del progetto a qualsiasi contratto: scegli le regole della challenge, da modelli pronti o tra le circa 700 challenge di oltre 30 prop firm elencate su cTrader, e le modifichi (da 0 a 3 fasi, obiettivi, perdita giornaliera e massima, trailing, regola della giornata migliore, fee, rimborso, split), il mercato e la strategia (quelle della tesi, classiche come golden cross, RSI, Bollinger, Donchian e MACD con parametri modificabili, Buy & Hold, oppure una tua strategia o le tue operazioni reali caricate come elenco di trade da TradingView, MetaTrader 4/5 o cTrader). L'app ripete una challenge iniziata ogni mese su prezzi giornalieri reali e mostra quanto spesso si arriva al conto finanziato, quanti trader finiscono in perdita e il confronto con un conto personale. Si può anche avviare in locale con `streamlit run app/streamlit_app.py`.

**È una demo**, costruita per mostrare il metodo della ricerca, non un prodotto finito: usa prezzi giornalieri e regole semplificate, e le regole reali delle prop firm cambiano spesso. È una simulazione storica, non una previsione, e non è consulenza finanziaria.

## Cosa contiene il progetto

| Sezione (nel README in inglese) | Contenuto | Limite della tesi affrontato |
|---|---|---|
| §1-3 | Replica della tesi sull'oro 2022-2026, Monte Carlo, regole FTMO vere e Strategia Y | Sizing a 1 oncia, Strategia Y mai testata |
| §4 | Oro 2005-2026: regimi di mercato e test statistici | Pochi trade, un solo periodo rialzista |
| §5 | Una challenge iniziata ogni mese dal 2005 | Un solo periodo |
| §6 | Sensibilità ai parametri e walk-forward | Parametri, overfitting, nessun test out-of-sample |
| §7-8 | Sette strumenti, con un [report per strumento](results/instruments/) | Un solo sottostante |
| §9 | Conto economico del trader: prop firm o conto personale | Ipotesi favorevoli della simulazione (par. 3.1) |
| §10 | Regressione sul prezzo delle challenge (89 contratti, 7 prop firm) | Osservazioni non indipendenti, multicollinearità (cap. 1) |
| §11 | Le stesse analisi con altre regole e altre prop firm (1-Step, trailing drawdown, perdita massima 6%) | Una sola prop firm (FTMO 2-Step) |


## Come eseguirlo

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python -m src.run_all             # scarica i dati, esegue tutte le analisi, salva in results/
```

Su Windows, `setup.bat` crea l'ambiente e installa le librerie.

---

*Chiara Carletti — Laurea triennale in Economia Aziendale, Università degli Studi di Perugia. Progetto accademico, non costituisce consulenza finanziaria.*

## Note

Per scrivere il codice e tradurre i documenti sono stati usati strumenti di intelligenza artificiale. L'impostazione della ricerca, la scelta delle analisi, l'interpretazione dei risultati e le conclusioni sono dell'autrice.

**Correzioni (1 dicembre 2026).** Le simulazioni del Buy & Hold applicano ora anche il limite di perdita giornaliera di FTMO (5% in un giorno), che era stato omesso; nel conto funded del confronto tra regole (§11) i limiti di perdita giornaliera e trailing ora proseguono da un mese all'altro. Le conclusioni principali non cambiano; i numeri interessati sono aggiornati nel README, nel paper e nell'addendum.
