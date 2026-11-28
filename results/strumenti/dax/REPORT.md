# DAX — analisi completa

Dati: `^GDAXI` (Yahoo Finance), giornalieri. Storico analizzato dal 2005-01-03 al 2026-05-05.
Rischio 2.000 $ a trade (1% di un conto FTMO da 200.000 $), costi stimati 0.020% a operazione.
"% fissa" = SL 1% / TP 3% (regola della tesi); "ATR" = SL 1 ATR(14) / TP 3 ATR.
File generato automaticamente da `src/fase11b_completa.py`.

## A. Periodo della tesi (06/05/2022 - 05/05/2026), regole FTMO

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Operazioni | 41 | 38 | 11 | 7 | 20 | 22 |
| Win rate % | 21.95 | 21.05 | 63.64 | 71.43 | 45.0 | 40.91 |
| Win rate di pareggio % | 29.15 | 28.23 | 37.62 | 33.79 | 32.42 | 29.45 |
| P&L netto $ | -20526.56 | -20266.61 | 19975.9 | 19617.84 | 19604.09 | 20497.64 |
| P&L netto % | -10.26 | -10.13 | 9.99 | 9.81 | 9.8 | 10.25 |
| Profit factor | 0.684 | 0.678 | 2.902 | 4.899 | 1.705 | 1.659 |
| Max drawdown % | 14.05 | 14.66 | 4.06 | 1.73 | 6.0 | 4.36 |
| Esito challenge | Fallita | Fallita | Superata | Superata | Superata | Superata |
| Data esito | 2026-02-23 | 2025-11-12 | 2024-05-10 | 2023-07-28 | 2024-07-23 | 2024-09-17 |

![Equity](A_equity_periodo_tesi.png)

## B. Buy & Hold con le regole FTMO (200.000 $ di DAX comprati il 06/05/2022)

Variazione di DAX nel periodo: +76.4%. Esito della challenge (fase 1 + fase 2): **fallita**.

## C. Storico completo: tutte le operazioni (senza regole di challenge)

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Operazioni | 195 | 192 | 99 | 98 | 408 | 238 |
| Win rate % | 24.6 | 22.9 | 30.3 | 31.6 | 32.1 | 34.5 |
| IC 95% | 19-31% | 18-29% | 22-40% | 23-41% | 28-37% | 29-41% |
| R medio | -0.066 | -0.117 | 0.059 | 0.178 | 0.175 | 0.278 |
| R totale | -12.9 | -22.4 | 5.8 | 17.4 | 71.4 | 66.1 |
| p: WR sotto 43,75% | 0.0 | 0.0 | 0.0042 | 0.0095 | 0.0 | 0.0022 |
| p: WR sopra pareggio | 0.5767 | 0.7715 | 0.1358 | 0.0832 | 0.0007 | 0.0007 |

![Storico](C_storico.png)

Risultati per regime di mercato e anno per anno: `C_storico_per_regime.csv`, `C_storico_per_anno_R.csv`.

## D. Monte Carlo: probabilità di superare entrambe le fasi (bootstrap dei trade reali)

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| P(fase 1) % | 36.34 | 28.2 | 58.36 | 75.1 | 76.54 | 85.8 |
| P(fase 2) % | 53.5 | 47.9 | 70.92 | 82.22 | 82.74 | 89.78 |
| P(entrambe) % | 19.44 | 13.51 | 41.39 | 61.75 | 63.33 | 77.03 |
| Trade medi fase 1 | 38.1 | 35.1 | 38.5 | 32.6 | 33.9 | 29.1 |
| Tentativi attesi | 5.1 | 7.4 | 2.4 | 1.6 | 1.6 | 1.3 |
| Costo atteso in fee $ | 5555.0 | 7995.0 | 2609.0 | 1749.0 | 1705.0 | 1402.0 |

## E. Una challenge iniziata ogni mese, esito entro 24 mesi

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR | Buy & Hold - |
|---|---|---|---|---|---|---|---|
| Challenge | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 |
| Funded 24 mesi % | 0.0 | 0.4 | 0.0 | 0.0 | 17.2 | 9.0 | 51.9 |
| Funded 12 mesi % | 0.0 | 0.0 | 0.0 | 0.0 | 3.0 | 1.3 | 48.9 |
| Fallite % | 11.2 | 16.7 | 0.0 | 0.0 | 9.9 | 1.3 | 48.1 |
| Non concluse % | 88.8 | 82.8 | 100.0 | 100.0 | 73.0 | 89.7 | 0.0 |
| Fee attese per un funded $ | inf | 251640.0 | inf | inf | 6291.0 | 11983.0 | 2080.0 |

## F. Sensibilità ai parametri e walk-forward (regola della tesi)

| | SMA long/short | SMA long only | Uscite (SMA 14/28) | Buy the Dip |
|---|---|---|---|---|
| Combinazioni | 22.0 | 22.0 | 16.0 | 16.0 |
| Con R medio > 0 % | 59.1 | 72.7 | 25.0 | 100.0 |
| Con vantaggio significativo (p < 0,05) % | 0.0 | 13.6 | 12.5 | 93.8 |
| R medio mediano | 0.025 | 0.1 | -0.074 | 0.174 |
| R medio minimo | -0.436 | -0.779 | -0.169 | 0.07 |
| R medio massimo | 0.207 | 0.378 | 0.162 | 0.214 |

![Sensibilità](F_sensibilita.png)

| | SMA long/short | Buy the Dip |
|---|---|---|
| Walk-forward (out-of-sample) | -4.2 | 37.6 |
| Parametri della tesi | -10.8 | 49.7 |
| Migliore col senno di poi | 39.0 | 63.2 |
|   quale combinazione | SMA 14/20 | dip 3% / max 60 g |
| Combinazioni diverse scelte negli anni | 7 | 6 |

![Walk-forward](F_walkforward.png)
