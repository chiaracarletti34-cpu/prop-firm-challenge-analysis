# Oro — analisi completa

Dati: `GC=F` (Yahoo Finance), giornalieri. Storico analizzato dal 2005-01-05 al 2026-05-05.
Rischio 2.000 $ a trade (1% di un conto FTMO da 200.000 $), costi stimati 0.020% a operazione.
"% fissa" = SL 1% / TP 3% (regola della tesi); "ATR" = SL 1 ATR(14) / TP 3 ATR.
File generato automaticamente da `src/fase11b_completa.py`.

## A. Periodo della tesi (06/05/2022 - 05/05/2026), regole FTMO

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Operazioni | 39 | 38 | 20 | 20 | 35 | 21 |
| Win rate % | 20.51 | 23.68 | 25.0 | 25.0 | 34.29 | 38.1 |
| Win rate di pareggio % | 24.28 | 24.77 | 24.42 | 24.54 | 25.95 | 24.62 |
| P&L netto $ | -11873.23 | -3290.45 | 924.46 | 740.24 | 22206.74 | 22558.42 |
| P&L netto % | -5.94 | -1.65 | 0.46 | 0.37 | 11.1 | 11.28 |
| Profit factor | 0.805 | 0.943 | 1.032 | 1.025 | 1.489 | 1.885 |
| Max drawdown % | 9.9 | 8.94 | 5.07 | 5.07 | 7.42 | 4.98 |
| Esito challenge | Non conclusa | Non conclusa | Non conclusa | Non conclusa | Superata | Superata |
| Data esito | - | - | - | - | 2024-05-28 | 2024-08-01 |

![Equity](A_equity_periodo_tesi.png)

## B. Buy & Hold con le regole FTMO (200.000 $ di Oro comprati il 06/05/2022)

Variazione di Oro nel periodo: +143.3%. Esito della challenge (fase 1 + fase 2): **fallita**.

## C. Storico completo: tutte le operazioni (senza regole di challenge)

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Operazioni | 198 | 189 | 103 | 100 | 501 | 233 |
| Win rate % | 27.3 | 29.1 | 29.1 | 32.0 | 32.3 | 35.2 |
| IC 95% | 22-34% | 23-36% | 21-39% | 24-42% | 28-37% | 29-42% |
| R medio | 0.105 | 0.165 | 0.174 | 0.308 | 0.23 | 0.355 |
| R totale | 20.7 | 31.2 | 17.9 | 30.8 | 115.4 | 82.7 |
| p: WR sotto 43,75% | 0.0 | 0.0 | 0.0016 | 0.0109 | 0.0 | 0.0048 |
| p: WR sopra pareggio | 0.2533 | 0.1128 | 0.1953 | 0.0693 | 0.0001 | 0.0003 |

![Storico](C_storico.png)

Risultati per regime di mercato e anno per anno: `C_storico_per_regime.csv`, `C_storico_per_anno_R.csv`.

## D. Monte Carlo: probabilità di superare entrambe le fasi (bootstrap dei trade reali)

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| P(fase 1) % | 65.92 | 74.08 | 76.72 | 87.88 | 81.48 | 90.2 |
| P(fase 2) % | 74.6 | 80.18 | 81.22 | 89.42 | 86.68 | 91.42 |
| P(entrambe) % | 49.18 | 59.4 | 62.31 | 78.58 | 70.63 | 82.46 |
| Trade medi fase 1 | 34.0 | 32.7 | 33.1 | 27.1 | 31.7 | 25.5 |
| Tentativi attesi | 2.0 | 1.7 | 1.6 | 1.3 | 1.4 | 1.2 |
| Costo atteso in fee $ | 2196.0 | 1818.0 | 1733.0 | 1374.0 | 1529.0 | 1310.0 |

## E. Una challenge iniziata ogni mese, esito entro 24 mesi

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR | Buy & Hold - |
|---|---|---|---|---|---|---|---|
| Challenge | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 |
| Funded 24 mesi % | 4.7 | 3.9 | 0.0 | 0.0 | 54.9 | 26.2 | 53.2 |
| Funded 12 mesi % | 0.0 | 0.0 | 0.0 | 0.0 | 22.7 | 3.4 | 48.5 |
| Fallite % | 9.4 | 2.6 | 0.0 | 0.0 | 12.0 | 3.4 | 44.6 |
| Non concluse % | 85.8 | 93.6 | 100.0 | 100.0 | 33.0 | 70.4 | 2.1 |
| Fee attese per un funded $ | 22876.0 | 27960.0 | inf | inf | 1966.0 | 4125.0 | 2029.0 |

## F. Sensibilità ai parametri e walk-forward (regola della tesi)

| | SMA long/short | SMA long only | Uscite (SMA 14/28) | Buy the Dip |
|---|---|---|---|---|
| Combinazioni | 22.0 | 22.0 | 16.0 | 16.0 |
| Con R medio > 0 % | 54.5 | 81.8 | 62.5 | 100.0 |
| Con vantaggio significativo (p < 0,05) % | 4.5 | 13.6 | 0.0 | 100.0 |
| R medio mediano | 0.012 | 0.188 | 0.028 | 0.228 |
| R medio minimo | -0.452 | -0.359 | -0.141 | 0.193 |
| R medio massimo | 0.96 | 0.817 | 0.223 | 0.293 |

![Sensibilità](F_sensibilita.png)

| | SMA long/short | Buy the Dip |
|---|---|---|
| Walk-forward (out-of-sample) | -2.2 | 64.3 |
| Parametri della tesi | 17.0 | 86.5 |
| Migliore col senno di poi | 26.6 | 95.6 |
|   quale combinazione | SMA 5/20 | dip 2% / max 40 g |
| Combinazioni diverse scelte negli anni | 12 | 9 |

![Walk-forward](F_walkforward.png)
