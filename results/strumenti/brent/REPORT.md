# Brent — analisi completa

Dati: `BZ=F` (Yahoo Finance), giornalieri. Storico analizzato dal 2008-07-30 al 2026-05-05.
Rischio 2.000 $ a trade (1% di un conto FTMO da 200.000 $), costi stimati 0.050% a operazione.
"% fissa" = SL 1% / TP 3% (regola della tesi); "ATR" = SL 1 ATR(14) / TP 3 ATR.
File generato automaticamente da `src/fase11b_completa.py`.

## A. Periodo della tesi (06/05/2022 - 05/05/2026), regole FTMO

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Operazioni | 40 | 7 | 20 | 19 | 25 | 31 |
| Win rate % | 22.5 | 71.43 | 30.0 | 36.84 | 16.0 | 25.81 |
| Win rate di pareggio % | 22.99 | 29.91 | 26.09 | 25.32 | 28.37 | 25.14 |
| P&L netto $ | -1593.82 | 20648.38 | 5943.84 | 17325.85 | -20482.39 | 1660.53 |
| P&L netto % | -0.8 | 10.32 | 2.97 | 8.66 | -10.24 | 0.83 |
| Profit factor | 0.972 | 5.857 | 1.214 | 1.721 | 0.481 | 1.036 |
| Max drawdown % | 12.71 | 2.26 | 4.93 | 3.46 | 10.55 | 11.0 |
| Esito challenge | Non conclusa | Superata | Non conclusa | Non conclusa | Fallita | Non conclusa |
| Data esito | - | 2023-04-12 | - | - | 2022-07-12 | - |

![Equity](A_equity_periodo_tesi.png)

## B. Buy & Hold con le regole FTMO (200.000 $ di Brent comprati il 06/05/2022)

Variazione di Brent nel periodo: -1.2%. Esito della challenge (fase 1 + fase 2): **funded**.

## C. Storico completo: tutte le operazioni (senza regole di challenge)

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Operazioni | 151 | 135 | 76 | 72 | 694 | 194 |
| Win rate % | 23.8 | 26.7 | 31.6 | 31.9 | 25.5 | 27.8 |
| IC 95% | 18-31% | 20-35% | 22-43% | 22-43% | 22-29% | 22-35% |
| R medio | 0.02 | 0.068 | 0.339 | 0.313 | -0.111 | 0.06 |
| R totale | 3.0 | 9.1 | 25.8 | 22.6 | -76.8 | 11.7 |
| p: WR sotto 43,75% | 0.0 | 0.0 | 0.0204 | 0.0274 | 0.0 | 0.0 |
| p: WR sopra pareggio | 0.659 | 0.3586 | 0.1181 | 0.1121 | 0.3937 | 0.2023 |

![Storico](C_storico.png)

Risultati per regime di mercato e anno per anno: `C_storico_per_regime.csv`, `C_storico_per_anno_R.csv`.

## D. Monte Carlo: probabilità di superare entrambe le fasi (bootstrap dei trade reali)

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| P(fase 1) % | 51.88 | 60.6 | 90.24 | 89.62 | 30.7 | 57.74 |
| P(fase 2) % | 64.76 | 71.72 | 91.7 | 91.44 | 48.56 | 70.98 |
| P(entrambe) % | 33.6 | 43.46 | 82.75 | 81.95 | 14.91 | 40.98 |
| Trade medi fase 1 | 38.1 | 35.9 | 27.1 | 27.8 | 37.2 | 34.4 |
| Tentativi attesi | 3.0 | 2.3 | 1.2 | 1.2 | 6.7 | 2.4 |
| Costo atteso in fee $ | 3215.0 | 2485.0 | 1305.0 | 1318.0 | 7244.0 | 2635.0 |

## E. Una challenge iniziata ogni mese, esito entro 24 mesi

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR | Buy & Hold - |
|---|---|---|---|---|---|---|---|
| Challenge | 191.0 | 191.0 | 191.0 | 191.0 | 191.0 | 191.0 | 191.0 |
| Funded 24 mesi % | 0.0 | 8.4 | 0.0 | 0.0 | 19.4 | 10.5 | 29.3 |
| Funded 12 mesi % | 0.0 | 0.0 | 0.0 | 0.0 | 6.8 | 4.7 | 29.3 |
| Fallite % | 2.6 | 11.5 | 0.0 | 0.0 | 62.3 | 16.8 | 70.7 |
| Non concluse % | 97.4 | 80.1 | 100.0 | 100.0 | 18.3 | 72.8 | 0.0 |
| Fee attese per un funded $ | inf | 12892.0 | inf | inf | 5575.0 | 10314.0 | 3684.0 |

## F. Sensibilità ai parametri e walk-forward (regola della tesi)

| | SMA long/short | SMA long only | Uscite (SMA 14/28) | Buy the Dip |
|---|---|---|---|---|
| Combinazioni | 22.0 | 22.0 | 16.0 | 16.0 |
| Con R medio > 0 % | 31.8 | 40.9 | 56.2 | 0.0 |
| Con vantaggio significativo (p < 0,05) % | 0.0 | 0.0 | 0.0 | 0.0 |
| R medio mediano | -0.07 | -0.026 | 0.014 | -0.102 |
| R medio minimo | -0.474 | -0.705 | -0.117 | -0.129 |
| R medio massimo | 0.235 | 0.355 | 0.12 | -0.059 |

![Sensibilità](F_sensibilita.png)

| | SMA long/short | Buy the Dip |
|---|---|---|
| Walk-forward (out-of-sample) | 10.0 | -45.0 |
| Parametri della tesi | 5.4 | -53.3 |
| Migliore col senno di poi | 35.3 | -26.3 |
|   quale combinazione | SMA 20/28 | dip 5% / max 40 g |
| Combinazioni diverse scelte negli anni | 5 | 6 |

![Walk-forward](F_walkforward.png)
