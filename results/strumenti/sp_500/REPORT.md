# S&P 500 — analisi completa

Dati: `^GSPC` (Yahoo Finance), giornalieri. Storico analizzato dal 2005-01-03 al 2026-05-05.
Rischio 2.000 $ a trade (1% di un conto FTMO da 200.000 $), costi stimati 0.020% a operazione.
"% fissa" = SL 1% / TP 3% (regola della tesi); "ATR" = SL 1 ATR(14) / TP 3 ATR.
File generato automaticamente da `src/fase11b_completa.py`.

## A. Periodo della tesi (06/05/2022 - 05/05/2026), regole FTMO

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Operazioni | 29 | 28 | 9 | 8 | 18 | 35 |
| Win rate % | 20.69 | 28.57 | 55.56 | 62.5 | 16.67 | 31.43 |
| Win rate di pareggio % | 21.72 | 24.09 | 16.64 | 20.17 | 31.33 | 27.93 |
| P&L netto $ | -2374.76 | 9887.36 | 22074.84 | 22284.04 | -20544.37 | 8790.78 |
| P&L netto % | -1.19 | 4.94 | 11.04 | 11.14 | -10.27 | 4.4 |
| Profit factor | 0.94 | 1.26 | 6.261 | 6.598 | 0.438 | 1.183 |
| Max drawdown % | 9.89 | 6.2 | 2.41 | 1.62 | 10.51 | 4.53 |
| Esito challenge | Non conclusa | Non conclusa | Superata | Superata | Fallita | Non conclusa |
| Data esito | - | - | 2024-05-15 | 2024-05-15 | 2024-04-19 | - |

![Equity](A_equity_periodo_tesi.png)

## B. Buy & Hold con le regole FTMO (200.000 $ di S&P 500 comprati il 06/05/2022)

Variazione di S&P 500 nel periodo: +75.8%. Esito della challenge (fase 1 + fase 2): **fallita**.

## C. Storico completo: tutte le operazioni (senza regole di challenge)

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Operazioni | 170 | 165 | 89 | 87 | 246 | 183 |
| Win rate % | 24.7 | 26.1 | 33.7 | 37.9 | 31.7 | 35.5 |
| IC 95% | 19-32% | 20-33% | 25-44% | 28-48% | 26-38% | 29-43% |
| R medio | 0.0 | 0.035 | 0.342 | 0.501 | 0.177 | 0.364 |
| R totale | 0.1 | 5.7 | 30.4 | 43.6 | 43.5 | 66.6 |
| p: WR sotto 43,75% | 0.0 | 0.0 | 0.0346 | 0.1621 | 0.0001 | 0.0144 |
| p: WR sopra pareggio | 0.5646 | 0.4056 | 0.0411 | 0.0052 | 0.0105 | 0.001 |

![Storico](C_storico.png)

Risultati per regime di mercato e anno per anno: `C_storico_per_regime.csv`, `C_storico_per_anno_R.csv`.

## D. Monte Carlo: probabilità di superare entrambe le fasi (bootstrap dei trade reali)

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| P(fase 1) % | 46.74 | 54.24 | 89.78 | 95.84 | 75.82 | 91.72 |
| P(fase 2) % | 62.46 | 67.38 | 91.86 | 96.0 | 82.46 | 93.36 |
| P(entrambe) % | 29.19 | 36.55 | 82.47 | 92.01 | 62.52 | 85.63 |
| Trade medi fase 1 | 39.5 | 36.3 | 25.9 | 20.7 | 33.1 | 25.7 |
| Tentativi attesi | 3.4 | 2.7 | 1.2 | 1.1 | 1.6 | 1.2 |
| Costo atteso in fee $ | 3699.0 | 2955.0 | 1310.0 | 1174.0 | 1727.0 | 1261.0 |

## E. Una challenge iniziata ogni mese, esito entro 24 mesi

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR | Buy & Hold - |
|---|---|---|---|---|---|---|---|
| Challenge | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 |
| Funded 24 mesi % | 0.0 | 0.0 | 0.0 | 0.0 | 2.1 | 10.7 | 53.6 |
| Funded 12 mesi % | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 40.8 |
| Fallite % | 3.0 | 6.4 | 0.0 | 0.0 | 8.2 | 0.0 | 43.8 |
| Non concluse % | 97.0 | 93.6 | 100.0 | 100.0 | 89.7 | 89.3 | 2.6 |
| Fee attese per un funded $ | inf | inf | inf | inf | 50328.0 | 10066.0 | 2013.0 |

## F. Sensibilità ai parametri e walk-forward (regola della tesi)

| | SMA long/short | SMA long only | Uscite (SMA 14/28) | Buy the Dip |
|---|---|---|---|---|
| Combinazioni | 22.0 | 22.0 | 16.0 | 16.0 |
| Con R medio > 0 % | 81.8 | 90.9 | 50.0 | 100.0 |
| Con vantaggio significativo (p < 0,05) % | 13.6 | 40.9 | 0.0 | 68.8 |
| R medio mediano | 0.146 | 0.356 | 0.006 | 0.187 |
| R medio minimo | -0.1 | -0.098 | -0.12 | 0.008 |
| R medio massimo | 0.588 | 1.223 | 0.268 | 0.216 |

![Sensibilità](F_sensibilita.png)

| | SMA long/short | Buy the Dip |
|---|---|---|
| Walk-forward (out-of-sample) | 32.0 | 39.4 |
| Parametri della tesi | -1.9 | 33.8 |
| Migliore col senno di poi | 46.4 | 67.6 |
|   quale combinazione | SMA 5/20 | dip 2% / max 40 g |
| Combinazioni diverse scelte negli anni | 8 | 5 |

![Walk-forward](F_walkforward.png)
