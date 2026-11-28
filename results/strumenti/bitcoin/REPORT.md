# Bitcoin — analisi completa

Dati: `BTC-USD` (Yahoo Finance), giornalieri. Storico analizzato dal 2015-09-17 al 2026-05-05.
Rischio 2.000 $ a trade (1% di un conto FTMO da 200.000 $), costi stimati 0.100% a operazione.
"% fissa" = SL 1% / TP 3% (regola della tesi); "ATR" = SL 1 ATR(14) / TP 3 ATR.
File generato automaticamente da `src/fase11b_completa.py`.

## A. Periodo della tesi (06/05/2022 - 05/05/2026), regole FTMO

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Operazioni | 56 | 5 | 31 | 28 | 34 | 11 |
| Win rate % | 23.21 | 80.0 | 25.81 | 25.0 | 35.29 | 54.55 |
| Win rate di pareggio % | 28.09 | 27.11 | 28.45 | 26.68 | 27.48 | 28.55 |
| P&L netto $ | -21418.76 | 20055.62 | -6337.93 | -3649.55 | 21279.86 | 20634.63 |
| P&L netto % | -10.71 | 10.03 | -3.17 | -1.82 | 10.64 | 10.32 |
| Profit factor | 0.774 | 10.757 | 0.875 | 0.916 | 1.44 | 3.003 |
| Max drawdown % | 12.35 | 1.3 | 6.28 | 10.56 | 7.61 | 5.45 |
| Esito challenge | Fallita | Superata | Non conclusa | Non conclusa | Superata | Superata |
| Data esito | 2025-12-21 | 2022-10-29 | - | - | 2023-04-10 | 2023-03-23 |

![Equity](A_equity_periodo_tesi.png)

## B. Buy & Hold con le regole FTMO (200.000 $ di Bitcoin comprati il 06/05/2022)

Variazione di Bitcoin nel periodo: +121.3%. Esito della challenge (fase 1 + fase 2): **fallita**.

## C. Storico completo: tutte le operazioni (senza regole di challenge)

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Operazioni | 147 | 122 | 74 | 70 | 1188 | 264 |
| Win rate % | 28.6 | 31.1 | 29.7 | 35.7 | 30.0 | 35.6 |
| IC 95% | 22-36% | 24-40% | 21-41% | 26-47% | 27-33% | 30-42% |
| R medio | 0.041 | 0.212 | 0.085 | 0.384 | 0.092 | 0.398 |
| R totale | 6.0 | 25.8 | 6.3 | 26.9 | 108.7 | 105.1 |
| p: WR sotto 43,75% | 0.0001 | 0.003 | 0.0094 | 0.1078 | 0.0 | 0.0043 |
| p: WR sopra pareggio | 0.182 | 0.074 | 0.208 | 0.0299 | 0.0001 | 0.0001 |

![Storico](C_storico.png)

Risultati per regime di mercato e anno per anno: `C_storico_per_regime.csv`, `C_storico_per_anno_R.csv`.

## D. Monte Carlo: probabilità di superare entrambe le fasi (bootstrap dei trade reali)

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| P(fase 1) % | 56.14 | 79.82 | 64.08 | 92.76 | 64.08 | 93.18 |
| P(fase 2) % | 67.66 | 84.44 | 72.82 | 93.48 | 74.34 | 94.04 |
| P(entrambe) % | 37.98 | 67.4 | 46.66 | 86.71 | 47.64 | 87.63 |
| Trade medi fase 1 | 35.1 | 32.8 | 35.0 | 25.4 | 34.9 | 24.0 |
| Tentativi attesi | 2.6 | 1.5 | 2.1 | 1.2 | 2.1 | 1.1 |
| Costo atteso in fee $ | 2843.0 | 1602.0 | 2314.0 | 1246.0 | 2267.0 | 1233.0 |

## E. Una challenge iniziata ogni mese, esito entro 24 mesi

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR | Buy & Hold - |
|---|---|---|---|---|---|---|---|
| Challenge | 105.0 | 105.0 | 105.0 | 105.0 | 105.0 | 105.0 | 105.0 |
| Funded 24 mesi % | 0.0 | 3.8 | 0.0 | 0.0 | 74.3 | 75.2 | 49.5 |
| Funded 12 mesi % | 0.0 | 0.0 | 0.0 | 0.0 | 62.9 | 54.3 | 49.5 |
| Fallite % | 13.3 | 1.9 | 6.7 | 0.0 | 25.7 | 3.8 | 50.5 |
| Non concluse % | 86.7 | 94.3 | 93.3 | 100.0 | 0.0 | 21.0 | 0.0 |
| Fee attese per un funded $ | inf | 28350.0 | inf | inf | 1454.0 | 1435.0 | 2181.0 |

## F. Sensibilità ai parametri e walk-forward (regola della tesi)

| | SMA long/short | SMA long only | Uscite (SMA 14/28) | Buy the Dip |
|---|---|---|---|---|
| Combinazioni | 22.0 | 22.0 | 16.0 | 16.0 |
| Con R medio > 0 % | 59.1 | 81.8 | 50.0 | 100.0 |
| Con vantaggio significativo (p < 0,05) % | 22.7 | 18.2 | 0.0 | 100.0 |
| R medio mediano | 0.069 | 0.17 | -0.002 | 0.092 |
| R medio minimo | -0.442 | -0.673 | -0.184 | 0.069 |
| R medio massimo | 1.144 | 2.03 | 0.163 | 0.116 |

![Sensibilità](F_sensibilita.png)

| | SMA long/short | Buy the Dip |
|---|---|---|
| Walk-forward (out-of-sample) | 27.8 | 16.6 |
| Parametri della tesi | -7.7 | 27.2 |
| Migliore col senno di poi | 31.0 | 41.8 |
|   quale combinazione | SMA 14/100 | dip 3% / max 10 g |
| Combinazioni diverse scelte negli anni | 2 | 3 |

![Walk-forward](F_walkforward.png)
