# DAX — full analysis

Data: `^GDAXI` (Yahoo Finance), daily. History analysed from 2005-01-03 to 2026-05-05.
$2,000 risk per trade (1% of a $200,000 FTMO account), estimated costs 0.020% per trade.
"fixed %" = SL 1% / TP 3% (thesis rule); "ATR" = SL 1 ATR(14) / TP 3 ATR.
Generated automatically by `src/phase11b_full_analysis.py`.

## A. Thesis period (06/05/2022 - 05/05/2026), FTMO rules

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Trades | 41 | 38 | 11 | 7 | 20 | 22 |
| Win rate % | 21.95 | 21.05 | 63.64 | 71.43 | 45.0 | 40.91 |
| Break-even win rate % | 29.15 | 28.23 | 37.62 | 33.79 | 32.42 | 29.45 |
| Net P&L $ | -20526.56 | -20266.61 | 19975.9 | 19617.84 | 19604.09 | 20497.64 |
| Net P&L % | -10.26 | -10.13 | 9.99 | 9.81 | 9.8 | 10.25 |
| Profit factor | 0.684 | 0.678 | 2.902 | 4.899 | 1.705 | 1.659 |
| Max drawdown % | 14.05 | 14.66 | 4.06 | 1.73 | 6.0 | 4.36 |
| Challenge outcome | Failed | Failed | Passed | Passed | Passed | Passed |
| Outcome date | 2026-02-23 | 2025-11-12 | 2024-05-10 | 2023-07-28 | 2024-07-23 | 2024-09-17 |

![Equity](A_equity_thesis_period.png)

## B. Buy & Hold with FTMO rules ($200,000 of DAX bought on 06/05/2022)

Change of DAX over the period: +76.4%. Challenge outcome (phase 1 + phase 2): **failed**.

## C. Full history: all trades (no challenge rules)

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Trades | 195 | 192 | 99 | 98 | 408 | 238 |
| Win rate % | 24.6 | 22.9 | 30.3 | 31.6 | 32.1 | 34.5 |
| 95% CI | 19-31% | 18-29% | 22-40% | 23-41% | 28-37% | 29-41% |
| Average R | -0.066 | -0.117 | 0.059 | 0.178 | 0.175 | 0.278 |
| Total R | -12.9 | -22.4 | 5.8 | 17.4 | 71.4 | 66.1 |
| p: WR below 43.75% | 0.0 | 0.0 | 0.0042 | 0.0095 | 0.0 | 0.0022 |
| p: WR above break-even | 0.5767 | 0.7715 | 0.1358 | 0.0832 | 0.0007 | 0.0007 |

![History](C_history.png)

Results by market regime and year by year: `C_history_by_regime.csv`, `C_history_by_year_R.csv`.

## D. Monte Carlo: probability of passing both phases (bootstrap of real trades)

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| P(phase 1) % | 36.34 | 28.2 | 58.36 | 75.1 | 76.54 | 85.8 |
| P(phase 2) % | 53.5 | 47.9 | 70.92 | 82.22 | 82.74 | 89.78 |
| P(both) % | 19.44 | 13.51 | 41.39 | 61.75 | 63.33 | 77.03 |
| Average trades phase 1 | 38.1 | 35.1 | 38.5 | 32.6 | 33.9 | 29.1 |
| Expected attempts | 5.1 | 7.4 | 2.4 | 1.6 | 1.6 | 1.3 |
| Expected fee cost $ | 5555.0 | 7995.0 | 2609.0 | 1749.0 | 1705.0 | 1402.0 |

## E. A challenge started every month, outcome within 24 months

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR | Buy & Hold - |
|---|---|---|---|---|---|---|---|
| Challenges | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 |
| Funded 24 months % | 0.0 | 0.4 | 0.0 | 0.0 | 17.2 | 9.0 | 50.2 |
| Funded 12 months % | 0.0 | 0.0 | 0.0 | 0.0 | 3.0 | 1.3 | 47.2 |
| Failed % | 11.2 | 16.7 | 0.0 | 0.0 | 9.9 | 1.3 | 49.8 |
| Not concluded % | 88.8 | 82.8 | 100.0 | 100.0 | 73.0 | 89.7 | 0.0 |
| Expected fees per funded account $ | inf | 251640.0 | inf | inf | 6291.0 | 11983.0 | 2151.0 |

## F. Parameter sensitivity and walk-forward (thesis rule)

| | SMA long/short | SMA long only | Exits (SMA 14/28) | Buy the Dip |
|---|---|---|---|---|
| Combinations | 22.0 | 22.0 | 16.0 | 16.0 |
| With average R > 0 % | 59.1 | 72.7 | 25.0 | 100.0 |
| With a significant edge (p < 0.05) % | 0.0 | 13.6 | 12.5 | 93.8 |
| Median average R | 0.025 | 0.1 | -0.074 | 0.174 |
| Lowest average R | -0.436 | -0.779 | -0.169 | 0.07 |
| Highest average R | 0.207 | 0.378 | 0.162 | 0.214 |

![Sensitivity](F_sensitivity.png)

| | SMA long/short | Buy the Dip |
|---|---|---|
| Walk-forward (out-of-sample) | -4.2 | 37.6 |
| Thesis parameters | -10.8 | 49.7 |
| Best with hindsight | 39.0 | 63.2 |
|   which combination | SMA 14/20 | dip 3% / 60-day high |
| Different combinations chosen over the years | 7 | 6 |

![Walk-forward](F_walkforward.png)
