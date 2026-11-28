# EUR/USD — analisi completa

Dati: `EURUSD=X` (Yahoo Finance), giornalieri. Storico analizzato dal 2005-01-03 al 2026-05-05.
Rischio 2.000 $ a trade (1% di un conto FTMO da 200.000 $), costi stimati 0.010% a operazione.
"% fissa" = SL 1% / TP 3% (regola della tesi); "ATR" = SL 1 ATR(14) / TP 3 ATR.
File generato automaticamente da `src/fase11b_completa.py`.

## A. Periodo della tesi (06/05/2022 - 05/05/2026), regole FTMO

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Operazioni | 23 | 16 | 16 | 17 | 5 | 6 |
| Win rate % | 34.78 | 18.75 | 37.5 | 23.53 | 80.0 | 50.0 |
| Win rate di pareggio % | 24.74 | 35.29 | 24.3 | 27.98 | 33.55 | 24.78 |
| P&L netto $ | 17120.68 | -17573.26 | 14057.52 | -5326.47 | 20817.28 | 10334.2 |
| P&L netto % | 8.56 | -8.79 | 7.03 | -2.66 | 10.41 | 5.17 |
| Profit factor | 1.622 | 0.423 | 1.869 | 0.792 | 7.922 | 3.035 |
| Max drawdown % | 7.39 | 13.39 | 5.17 | 9.11 | 1.6 | 3.74 |
| Esito challenge | Non conclusa | Fallita | Non conclusa | Non conclusa | Superata | Non conclusa |
| Data esito | - | 2024-06-12 | - | - | 2025-09-09 | - |

![Equity](A_equity_periodo_tesi.png)

## B. Buy & Hold con le regole FTMO (200.000 $ di EUR/USD comprati il 06/05/2022)

Variazione di EUR/USD nel periodo: +10.9%. Esito della challenge (fase 1 + fase 2): **non conclusa**.

## C. Storico completo: tutte le operazioni (senza regole di challenge)

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Operazioni | 168 | 185 | 100 | 101 | 52 | 47 |
| Win rate % | 28.0 | 28.6 | 29.0 | 27.7 | 38.5 | 31.9 |
| IC 95% | 22-35% | 23-36% | 21-39% | 20-37% | 26-52% | 20-46% |
| R medio | 0.03 | 0.027 | 0.11 | 0.047 | 0.575 | 0.334 |
| R totale | 5.1 | 5.0 | 11.0 | 4.7 | 29.9 | 15.7 |
| p: WR sotto 43,75% | 0.0 | 0.0 | 0.0017 | 0.0007 | 0.2661 | 0.0669 |
| p: WR sopra pareggio | 0.2098 | 0.1446 | 0.2075 | 0.2978 | 0.022 | 0.1759 |

![Storico](C_storico.png)

Risultati per regime di mercato e anno per anno: `C_storico_per_regime.csv`, `C_storico_per_anno_R.csv`.

## D. Monte Carlo: probabilità di superare entrambe le fasi (bootstrap dei trade reali)

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| P(fase 1) % | 53.76 | 54.14 | 69.56 | 57.9 | 96.22 | 89.14 |
| P(fase 2) % | 65.7 | 67.02 | 77.72 | 69.48 | 96.98 | 91.08 |
| P(entrambe) % | 35.32 | 36.28 | 54.06 | 40.23 | 93.31 | 81.19 |
| Trade medi fase 1 | 38.8 | 36.9 | 39.4 | 38.6 | 19.2 | 27.3 |
| Tentativi attesi | 2.8 | 2.8 | 1.8 | 2.5 | 1.1 | 1.2 |
| Costo atteso in fee $ | 3058.0 | 2976.0 | 1998.0 | 2685.0 | 1157.0 | 1330.0 |

## E. Una challenge iniziata ogni mese, esito entro 24 mesi

| | Bidirezionale % fissa | Bidirezionale ATR | Long Only % fissa | Long Only ATR | Buy the Dip % fissa | Buy the Dip ATR | Buy & Hold - |
|---|---|---|---|---|---|---|---|
| Challenge | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 |
| Funded 24 mesi % | 0.0 | 0.0 | 0.0 | 0.0 | 9.4 | 8.2 | 15.5 |
| Funded 12 mesi % | 0.0 | 0.0 | 0.0 | 0.0 | 4.3 | 1.3 | 7.7 |
| Fallite % | 6.4 | 8.2 | 0.0 | 0.0 | 7.7 | 2.6 | 42.9 |
| Non concluse % | 93.6 | 91.8 | 100.0 | 100.0 | 82.8 | 89.3 | 41.6 |
| Fee attese per un funded $ | inf | inf | inf | inf | 11438.0 | 13244.0 | 6990.0 |

## F. Sensibilità ai parametri e walk-forward (regola della tesi)

| | SMA long/short | SMA long only | Uscite (SMA 14/28) | Buy the Dip |
|---|---|---|---|---|
| Combinazioni | 22.0 | 22.0 | 16.0 | 16.0 |
| Con R medio > 0 % | 27.3 | 40.9 | 62.5 | 81.2 |
| Con vantaggio significativo (p < 0,05) % | 0.0 | 0.0 | 12.5 | 12.5 |
| R medio mediano | -0.113 | -0.043 | 0.032 | 0.2 |
| R medio minimo | -0.323 | -0.313 | -0.06 | -0.123 |
| R medio massimo | 0.138 | 0.278 | 0.242 | 1.187 |

![Sensibilità](F_sensibilita.png)

| | SMA long/short | Buy the Dip |
|---|---|---|
| Walk-forward (out-of-sample) | -28.6 | 6.0 |
| Parametri della tesi | 5.0 | 3.4 |
| Migliore col senno di poi | 7.7 | 4.8 |
|   quale combinazione | SMA 5/200 | dip 5% / max 60 g |
| Combinazioni diverse scelte negli anni | 9 | 8 |

![Walk-forward](F_walkforward.png)
