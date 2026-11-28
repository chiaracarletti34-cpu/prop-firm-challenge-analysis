# Bitcoin — full analysis

Data: `BTC-USD` (Yahoo Finance), daily. History analysed from 2015-09-17 to 2026-05-05.
$2,000 risk per trade (1% of a $200,000 FTMO account), estimated costs 0.100% per trade.
"fixed %" = SL 1% / TP 3% (thesis rule); "ATR" = SL 1 ATR(14) / TP 3 ATR.
Generated automatically by `src/phase11b_full_analysis.py`.

## A. Thesis period (06/05/2022 - 05/05/2026), FTMO rules

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Trades | 56 | 5 | 31 | 28 | 34 | 11 |
| Win rate % | 23.21 | 80.0 | 25.81 | 25.0 | 35.29 | 54.55 |
| Break-even win rate % | 28.09 | 27.11 | 28.45 | 26.68 | 27.48 | 28.55 |
| Net P&L $ | -21418.76 | 20055.62 | -6337.93 | -3649.55 | 21279.86 | 20634.63 |
| Net P&L % | -10.71 | 10.03 | -3.17 | -1.82 | 10.64 | 10.32 |
| Profit factor | 0.774 | 10.757 | 0.875 | 0.916 | 1.44 | 3.003 |
| Max drawdown % | 12.35 | 1.3 | 6.28 | 10.56 | 7.61 | 5.45 |
| Challenge outcome | Failed | Passed | Not concluded | Not concluded | Passed | Passed |
| Outcome date | 2025-12-21 | 2022-10-29 | - | - | 2023-04-10 | 2023-03-23 |

![Equity](A_equity_thesis_period.png)

## B. Buy & Hold with FTMO rules ($200,000 of Bitcoin bought on 06/05/2022)

Change of Bitcoin over the period: +121.3%. Challenge outcome (phase 1 + phase 2): **failed**.

## C. Full history: all trades (no challenge rules)

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Trades | 147 | 122 | 74 | 70 | 1188 | 264 |
| Win rate % | 28.6 | 31.1 | 29.7 | 35.7 | 30.0 | 35.6 |
| 95% CI | 22-36% | 24-40% | 21-41% | 26-47% | 27-33% | 30-42% |
| Average R | 0.041 | 0.212 | 0.085 | 0.384 | 0.092 | 0.398 |
| Total R | 6.0 | 25.8 | 6.3 | 26.9 | 108.7 | 105.1 |
| p: WR below 43.75% | 0.0001 | 0.003 | 0.0094 | 0.1078 | 0.0 | 0.0043 |
| p: WR above break-even | 0.182 | 0.074 | 0.208 | 0.0299 | 0.0001 | 0.0001 |

![History](C_history.png)

Results by market regime and year by year: `C_history_by_regime.csv`, `C_history_by_year_R.csv`.

## D. Monte Carlo: probability of passing both phases (bootstrap of real trades)

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| P(phase 1) % | 56.14 | 79.82 | 64.08 | 92.76 | 64.08 | 93.18 |
| P(phase 2) % | 67.66 | 84.44 | 72.82 | 93.48 | 74.34 | 94.04 |
| P(both) % | 37.98 | 67.4 | 46.66 | 86.71 | 47.64 | 87.63 |
| Average trades phase 1 | 35.1 | 32.8 | 35.0 | 25.4 | 34.9 | 24.0 |
| Expected attempts | 2.6 | 1.5 | 2.1 | 1.2 | 2.1 | 1.1 |
| Expected fee cost $ | 2843.0 | 1602.0 | 2314.0 | 1246.0 | 2267.0 | 1233.0 |

## E. A challenge started every month, outcome within 24 months

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR | Buy & Hold - |
|---|---|---|---|---|---|---|---|
| Challenges | 105.0 | 105.0 | 105.0 | 105.0 | 105.0 | 105.0 | 105.0 |
| Funded 24 months % | 0.0 | 3.8 | 0.0 | 0.0 | 74.3 | 75.2 | 49.5 |
| Funded 12 months % | 0.0 | 0.0 | 0.0 | 0.0 | 62.9 | 54.3 | 49.5 |
| Failed % | 13.3 | 1.9 | 6.7 | 0.0 | 25.7 | 3.8 | 50.5 |
| Not concluded % | 86.7 | 94.3 | 93.3 | 100.0 | 0.0 | 21.0 | 0.0 |
| Expected fees per funded account $ | inf | 28350.0 | inf | inf | 1454.0 | 1435.0 | 2181.0 |

## F. Parameter sensitivity and walk-forward (thesis rule)

| | SMA long/short | SMA long only | Exits (SMA 14/28) | Buy the Dip |
|---|---|---|---|---|
| Combinations | 22.0 | 22.0 | 16.0 | 16.0 |
| With average R > 0 % | 59.1 | 81.8 | 50.0 | 100.0 |
| With a significant edge (p < 0.05) % | 22.7 | 18.2 | 0.0 | 100.0 |
| Median average R | 0.069 | 0.17 | -0.002 | 0.092 |
| Lowest average R | -0.442 | -0.673 | -0.184 | 0.069 |
| Highest average R | 1.144 | 2.03 | 0.163 | 0.116 |

![Sensitivity](F_sensitivity.png)

| | SMA long/short | Buy the Dip |
|---|---|---|
| Walk-forward (out-of-sample) | 27.8 | 16.6 |
| Thesis parameters | -7.7 | 27.2 |
| Best with hindsight | 31.0 | 41.8 |
|   which combination | SMA 14/100 | dip 3% / 10-day high |
| Different combinations chosen over the years | 2 | 3 |

![Walk-forward](F_walkforward.png)
