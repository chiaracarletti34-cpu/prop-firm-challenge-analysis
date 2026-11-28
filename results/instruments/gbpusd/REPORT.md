# GBP/USD — full analysis

Data: `GBPUSD=X` (Yahoo Finance), daily. History analysed from 2005-01-03 to 2026-05-05.
$2,000 risk per trade (1% of a $200,000 FTMO account), estimated costs 0.015% per trade.
"fixed %" = SL 1% / TP 3% (thesis rule); "ATR" = SL 1 ATR(14) / TP 3 ATR.
Generated automatically by `src/phase11b_full_analysis.py`.

## A. Thesis period (06/05/2022 - 05/05/2026), FTMO rules

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Trades | 14 | 13 | 19 | 19 | 8 | 8 |
| Win rate % | 57.14 | 53.85 | 42.11 | 42.11 | 12.5 | 12.5 |
| Break-even win rate % | 34.47 | 33.04 | 33.09 | 33.26 | 21.12 | 26.09 |
| Net P&L $ | 22092.17 | 19218.49 | 12101.12 | 12778.87 | -5882.58 | -6577.93 |
| Net P&L % | 11.05 | 9.61 | 6.05 | 6.39 | -2.94 | -3.29 |
| Profit factor | 2.535 | 2.364 | 1.471 | 1.46 | 0.534 | 0.405 |
| Max drawdown % | 4.74 | 4.51 | 4.29 | 5.12 | 6.31 | 5.55 |
| Challenge outcome | Passed | Passed | Not concluded | Not concluded | Not concluded | Not concluded |
| Outcome date | 2024-02-05 | 2023-11-22 | - | - | - | - |

![Equity](A_equity_thesis_period.png)

## B. Buy & Hold with FTMO rules ($200,000 of GBP/USD bought on 06/05/2022)

Change of GBP/USD over the period: +9.4%. Challenge outcome (phase 1 + phase 2): **failed**.

## C. Full history: all trades (no challenge rules)

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Trades | 154 | 169 | 94 | 96 | 54 | 49 |
| Win rate % | 26.6 | 32.0 | 27.7 | 32.3 | 29.6 | 30.6 |
| 95% CI | 20-34% | 25-39% | 20-37% | 24-42% | 19-43% | 20-45% |
| Average R | -0.019 | 0.143 | 0.02 | 0.193 | 0.307 | 0.227 |
| Total R | -2.9 | 24.2 | 1.9 | 18.6 | 16.6 | 11.1 |
| p: WR below 43.75% | 0.0 | 0.0011 | 0.001 | 0.0145 | 0.0238 | 0.042 |
| p: WR above break-even | 0.35 | 0.025 | 0.3116 | 0.0656 | 0.2598 | 0.2253 |

![History](C_history.png)

Results by market regime and year by year: `C_history_by_regime.csv`, `C_history_by_year_R.csv`.

## D. Monte Carlo: probability of passing both phases (bootstrap of real trades)

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| P(phase 1) % | 45.46 | 70.3 | 53.6 | 77.74 | 87.84 | 80.38 |
| P(phase 2) % | 61.18 | 77.82 | 65.4 | 83.08 | 90.64 | 85.18 |
| P(both) % | 27.81 | 54.71 | 35.05 | 64.59 | 79.62 | 68.47 |
| Average trades phase 1 | 36.3 | 32.9 | 39.9 | 33.2 | 27.3 | 30.1 |
| Expected attempts | 3.6 | 1.8 | 2.9 | 1.5 | 1.3 | 1.5 |
| Expected fee cost $ | 3883.0 | 1974.0 | 3081.0 | 1672.0 | 1356.0 | 1577.0 |

## E. A challenge started every month, outcome within 24 months

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR | Buy & Hold - |
|---|---|---|---|---|---|---|---|
| Challenges | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 |
| Funded 24 months % | 0.0 | 5.2 | 0.0 | 0.0 | 0.0 | 0.0 | 7.7 |
| Funded 12 months % | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 2.1 |
| Failed % | 17.2 | 24.0 | 0.0 | 0.0 | 0.0 | 0.0 | 57.9 |
| Not concluded % | 82.8 | 70.8 | 100.0 | 100.0 | 100.0 | 100.0 | 34.3 |
| Expected fees per funded account $ | inf | 20970.0 | inf | inf | inf | inf | 13980.0 |

## F. Parameter sensitivity and walk-forward (thesis rule)

| | SMA long/short | SMA long only | Exits (SMA 14/28) | Buy the Dip |
|---|---|---|---|---|
| Combinations | 22.0 | 22.0 | 16.0 | 16.0 |
| With average R > 0 % | 59.1 | 63.6 | 31.2 | 93.8 |
| With a significant edge (p < 0.05) % | 13.6 | 0.0 | 12.5 | 25.0 |
| Median average R | 0.032 | 0.081 | -0.041 | 0.428 |
| Lowest average R | -0.209 | -0.248 | -0.272 | -0.004 |
| Highest average R | 0.43 | 0.704 | 0.125 | 2.67 |

![Sensitivity](F_sensitivity.png)

| | SMA long/short | Buy the Dip |
|---|---|---|
| Walk-forward (out-of-sample) | 14.6 | 4.2 |
| Thesis parameters | 5.0 | 0.4 |
| Best with hindsight | 25.7 | 13.8 |
|   which combination | SMA 5/100 | dip 4% / 60-day high |
| Different combinations chosen over the years | 8 | 4 |

![Walk-forward](F_walkforward.png)
