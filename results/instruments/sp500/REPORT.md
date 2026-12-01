# S&P 500 — full analysis

Data: `^GSPC` (Yahoo Finance), daily. History analysed from 2005-01-03 to 2026-05-05.
$2,000 risk per trade (1% of a $200,000 FTMO account), estimated costs 0.020% per trade.
"fixed %" = SL 1% / TP 3% (thesis rule); "ATR" = SL 1 ATR(14) / TP 3 ATR.
Generated automatically by `src/phase11b_full_analysis.py`.

## A. Thesis period (06/05/2022 - 05/05/2026), FTMO rules

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Trades | 29 | 28 | 9 | 8 | 18 | 35 |
| Win rate % | 20.69 | 28.57 | 55.56 | 62.5 | 16.67 | 31.43 |
| Break-even win rate % | 21.72 | 24.09 | 16.64 | 20.17 | 31.33 | 27.93 |
| Net P&L $ | -2374.76 | 9887.36 | 22074.84 | 22284.04 | -20544.37 | 8790.78 |
| Net P&L % | -1.19 | 4.94 | 11.04 | 11.14 | -10.27 | 4.4 |
| Profit factor | 0.94 | 1.26 | 6.261 | 6.598 | 0.438 | 1.183 |
| Max drawdown % | 9.89 | 6.2 | 2.41 | 1.62 | 10.51 | 4.53 |
| Challenge outcome | Not concluded | Not concluded | Passed | Passed | Failed | Not concluded |
| Outcome date | - | - | 2024-05-15 | 2024-05-15 | 2024-04-19 | - |

![Equity](A_equity_thesis_period.png)

## B. Buy & Hold with FTMO rules ($200,000 of S&P 500 bought on 06/05/2022)

Change of S&P 500 over the period: +75.8%. Challenge outcome (phase 1 + phase 2): **failed**.

## C. Full history: all trades (no challenge rules)

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Trades | 170 | 165 | 89 | 87 | 246 | 183 |
| Win rate % | 24.7 | 26.1 | 33.7 | 37.9 | 31.7 | 35.5 |
| 95% CI | 19-32% | 20-33% | 25-44% | 28-48% | 26-38% | 29-43% |
| Average R | 0.0 | 0.035 | 0.342 | 0.501 | 0.177 | 0.364 |
| Total R | 0.1 | 5.7 | 30.4 | 43.6 | 43.5 | 66.6 |
| p: WR below 43.75% | 0.0 | 0.0 | 0.0346 | 0.1621 | 0.0001 | 0.0144 |
| p: WR above break-even | 0.5646 | 0.4056 | 0.0411 | 0.0052 | 0.0105 | 0.001 |

![History](C_history.png)

Results by market regime and year by year: `C_history_by_regime.csv`, `C_history_by_year_R.csv`.

## D. Monte Carlo: probability of passing both phases (bootstrap of real trades)

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| P(phase 1) % | 46.74 | 54.24 | 89.78 | 95.84 | 75.82 | 91.72 |
| P(phase 2) % | 62.46 | 67.38 | 91.86 | 96.0 | 82.46 | 93.36 |
| P(both) % | 29.19 | 36.55 | 82.47 | 92.01 | 62.52 | 85.63 |
| Average trades phase 1 | 39.5 | 36.3 | 25.9 | 20.7 | 33.1 | 25.7 |
| Expected attempts | 3.4 | 2.7 | 1.2 | 1.1 | 1.6 | 1.2 |
| Expected fee cost $ | 3699.0 | 2955.0 | 1310.0 | 1174.0 | 1727.0 | 1261.0 |

## E. A challenge started every month, outcome within 24 months

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR | Buy & Hold - |
|---|---|---|---|---|---|---|---|
| Challenges | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 |
| Funded 24 months % | 0.0 | 0.0 | 0.0 | 0.0 | 2.1 | 10.7 | 52.8 |
| Funded 12 months % | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 39.9 |
| Failed % | 3.0 | 6.4 | 0.0 | 0.0 | 8.2 | 0.0 | 44.6 |
| Not concluded % | 97.0 | 93.6 | 100.0 | 100.0 | 89.7 | 89.3 | 2.6 |
| Expected fees per funded account $ | inf | inf | inf | inf | 50328.0 | 10066.0 | 2046.0 |

## F. Parameter sensitivity and walk-forward (thesis rule)

| | SMA long/short | SMA long only | Exits (SMA 14/28) | Buy the Dip |
|---|---|---|---|---|
| Combinations | 22.0 | 22.0 | 16.0 | 16.0 |
| With average R > 0 % | 81.8 | 90.9 | 50.0 | 100.0 |
| With a significant edge (p < 0.05) % | 13.6 | 40.9 | 0.0 | 68.8 |
| Median average R | 0.146 | 0.356 | 0.006 | 0.187 |
| Lowest average R | -0.1 | -0.098 | -0.12 | 0.008 |
| Highest average R | 0.588 | 1.223 | 0.268 | 0.216 |

![Sensitivity](F_sensitivity.png)

| | SMA long/short | Buy the Dip |
|---|---|---|
| Walk-forward (out-of-sample) | 32.0 | 39.4 |
| Thesis parameters | -1.9 | 33.8 |
| Best with hindsight | 46.4 | 67.6 |
|   which combination | SMA 5/20 | dip 2% / 40-day high |
| Different combinations chosen over the years | 8 | 5 |

![Walk-forward](F_walkforward.png)
