# GBP/USD — analisi completa

Dati: `GBPUSD=X` (Yahoo Finance), giornalieri. Storico analizzato dal 2005-01-03 al 2026-05-05.
Rischio 2.000 $ a trade (1% di un conto FTMO da 200.000 $), costi stimati 0.015% a operazione.
"% fissa" = SL 1% / TP 3% (regola della tesi); "ATR" = SL 1 ATR(14) / TP 3 ATR.
File generato automaticamente da `src/fase11b_completa.py`.

## A. Periodo della tesi (06/05/2022 - 05/05/2026), regole FTMO

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Operazioni | 14 | 13 | 19 | 19 | 8 | 8 |
| Win rate % | 57.14 | 53.85 | 42.11 | 42.11 | 12.5 | 12.5 |
| Win rate di pareggio % | 34.47 | 33.04 | 33.09 | 33.26 | 21.12 | 26.09 |
| P&L netto $ | 22092.17 | 19218.49 | 12101.12 | 12778.87 | -5882.58 | -6577.93 |
| P&L netto % | 11.05 | 9.61 | 6.05 | 6.39 | -2.94 | -3.29 |
| Profit factor | 2.535 | 2.364 | 1.471 | 1.46 | 0.534 | 0.405 |
| Max drawdown % | 4.74 | 4.51 | 4.29 | 5.12 | 6.31 | 5.55 |
| Esito challenge | Superata | Superata | Non conclusa | Non conclusa | Non conclusa | Non conclusa |
| Data esito | 2024-02-05 | 2023-11-22 | - | - | - | - |

![Equity](A_equity_periodo_tesi.png)

## B. Buy & Hold con le regole FTMO (200.000 $ di GBP/USD comprati il 06/05/2022)

Variazione di GBP/USD nel periodo: +9.4%. Esito della challenge (fase 1 + fase 2): **fallita**.

## C. Storico completo: tutte le operazioni (senza regole di challenge)

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Operazioni | 154 | 169 | 94 | 96 | 54 | 49 |
| Win rate % | 26.6 | 32.0 | 27.7 | 32.3 | 29.6 | 30.6 |
| IC 95% | 20-34% | 25-39% | 20-37% | 24-42% | 19-43% | 20-45% |
| R medio | -0.019 | 0.143 | 0.02 | 0.193 | 0.307 | 0.227 |
| R totale | -2.9 | 24.2 | 1.9 | 18.6 | 16.6 | 11.1 |
| p: WR sotto 43,75% | 0.0 | 0.0011 | 0.001 | 0.0145 | 0.0238 | 0.042 |
| p: WR sopra pareggio | 0.35 | 0.025 | 0.3116 | 0.0656 | 0.2598 | 0.2253 |

![Storico](C_storico.png)

Risultati per regime di mercato e anno per anno: `C_storico_per_regime.csv`, `C_storico_per_anno_R.csv`.

## D. Monte Carlo: probabilità di superare entrambe le fasi (bootstrap dei trade reali)

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| P(fase 1) % | 45.46 | 70.3 | 53.6 | 77.74 | 87.84 | 80.38 |
| P(fase 2) % | 61.18 | 77.82 | 65.4 | 83.08 | 90.64 | 85.18 |
| P(entrambe) % | 27.81 | 54.71 | 35.05 | 64.59 | 79.62 | 68.47 |
| Trade medi fase 1 | 36.3 | 32.9 | 39.9 | 33.2 | 27.3 | 30.1 |
| Tentativi attesi | 3.6 | 1.8 | 2.9 | 1.5 | 1.3 | 1.5 |
| Costo atteso in fee $ | 3883.0 | 1974.0 | 3081.0 | 1672.0 | 1356.0 | 1577.0 |

## E. Una challenge iniziata ogni mese, esito entro 24 mesi

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR | Buy & Hold - |
|---|---|---|---|---|---|---|---|
| Challenge | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 |
| Funded 24 mesi % | 0.0 | 5.2 | 0.0 | 0.0 | 0.0 | 0.0 | 7.7 |
| Funded 12 mesi % | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 2.1 |
| Fallite % | 17.2 | 24.0 | 0.0 | 0.0 | 0.0 | 0.0 | 57.9 |
| Non concluse % | 82.8 | 70.8 | 100.0 | 100.0 | 100.0 | 100.0 | 34.3 |
| Fee attese per un funded $ | inf | 20970.0 | inf | inf | inf | inf | 13980.0 |

## F. Sensibilità ai parametri e walk-forward (regola della tesi)

| | SMA long/short | SMA long only | Uscite (SMA 14/28) | Buy the Dip |
|---|---|---|---|---|
| Combinazioni | 22.0 | 22.0 | 16.0 | 16.0 |
| Con R medio > 0 % | 59.1 | 63.6 | 31.2 | 93.8 |
| Con vantaggio significativo (p < 0,05) % | 13.6 | 0.0 | 12.5 | 25.0 |
| R medio mediano | 0.032 | 0.081 | -0.041 | 0.428 |
| R medio minimo | -0.209 | -0.248 | -0.272 | -0.004 |
| R medio massimo | 0.43 | 0.704 | 0.125 | 2.67 |

![Sensibilità](F_sensibilita.png)

| | SMA long/short | Buy the Dip |
|---|---|---|
| Walk-forward (out-of-sample) | 14.6 | 4.2 |
| Parametri della tesi | 5.0 | 0.4 |
| Migliore col senno di poi | 25.7 | 13.8 |
|   quale combinazione | SMA 5/100 | dip 4% / max 60 g |
| Combinazioni diverse scelte negli anni | 8 | 4 |

![Walk-forward](F_walkforward.png)
