# Brent — full analysis

Data: `BZ=F` (Yahoo Finance), daily. History analysed from 2008-07-30 to 2026-05-05.
$2,000 risk per trade (1% of a $200,000 FTMO account), estimated costs 0.050% per trade.
"fixed %" = SL 1% / TP 3% (thesis rule); "ATR" = SL 1 ATR(14) / TP 3 ATR.
Generated automatically by `src/phase11b_full_analysis.py`.

## A. Thesis period (06/05/2022 - 05/05/2026), FTMO rules

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Trades | 40 | 7 | 20 | 19 | 25 | 31 |
| Win rate % | 22.5 | 71.43 | 30.0 | 36.84 | 16.0 | 25.81 |
| Break-even win rate % | 22.99 | 29.91 | 26.09 | 25.32 | 28.37 | 25.14 |
| Net P&L $ | -1593.82 | 20648.38 | 5943.84 | 17325.85 | -20482.39 | 1660.53 |
| Net P&L % | -0.8 | 10.32 | 2.97 | 8.66 | -10.24 | 0.83 |
| Profit factor | 0.972 | 5.857 | 1.214 | 1.721 | 0.481 | 1.036 |
| Max drawdown % | 12.71 | 2.26 | 4.93 | 3.46 | 10.55 | 11.0 |
| Challenge outcome | Not concluded | Passed | Not concluded | Not concluded | Failed | Not concluded |
| Outcome date | - | 2023-04-12 | - | - | 2022-07-12 | - |

![Equity](A_equity_thesis_period.png)

## B. Buy & Hold with FTMO rules ($200,000 of Brent bought on 06/05/2022)

Change of Brent over the period: -1.2%. Challenge outcome (phase 1 + phase 2): **funded**.

## C. Full history: all trades (no challenge rules)

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Trades | 151 | 135 | 76 | 72 | 694 | 194 |
| Win rate % | 23.8 | 26.7 | 31.6 | 31.9 | 25.5 | 27.8 |
| 95% CI | 18-31% | 20-35% | 22-43% | 22-43% | 22-29% | 22-35% |
| Average R | 0.02 | 0.068 | 0.339 | 0.313 | -0.111 | 0.06 |
| Total R | 3.0 | 9.1 | 25.8 | 22.6 | -76.8 | 11.7 |
| p: WR below 43.75% | 0.0 | 0.0 | 0.0204 | 0.0274 | 0.0 | 0.0 |
| p: WR above break-even | 0.659 | 0.3586 | 0.1181 | 0.1121 | 0.3937 | 0.2023 |

![History](C_history.png)

Results by market regime and year by year: `C_history_by_regime.csv`, `C_history_by_year_R.csv`.

## D. Monte Carlo: probability of passing both phases (bootstrap of real trades)

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| P(phase 1) % | 51.88 | 60.6 | 90.24 | 89.62 | 30.7 | 57.74 |
| P(phase 2) % | 64.76 | 71.72 | 91.7 | 91.44 | 48.56 | 70.98 |
| P(both) % | 33.6 | 43.46 | 82.75 | 81.95 | 14.91 | 40.98 |
| Average trades phase 1 | 38.1 | 35.9 | 27.1 | 27.8 | 37.2 | 34.4 |
| Expected attempts | 3.0 | 2.3 | 1.2 | 1.2 | 6.7 | 2.4 |
| Expected fee cost $ | 3215.0 | 2485.0 | 1305.0 | 1318.0 | 7244.0 | 2635.0 |

## E. A challenge started every month, outcome within 24 months

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR | Buy & Hold - |
|---|---|---|---|---|---|---|---|
| Challenges | 191.0 | 191.0 | 191.0 | 191.0 | 191.0 | 191.0 | 191.0 |
| Funded 24 months % | 0.0 | 8.4 | 0.0 | 0.0 | 19.4 | 10.5 | 29.3 |
| Funded 12 months % | 0.0 | 0.0 | 0.0 | 0.0 | 6.8 | 4.7 | 29.3 |
| Failed % | 2.6 | 11.5 | 0.0 | 0.0 | 62.3 | 16.8 | 70.7 |
| Not concluded % | 97.4 | 80.1 | 100.0 | 100.0 | 18.3 | 72.8 | 0.0 |
| Expected fees per funded account $ | inf | 12892.0 | inf | inf | 5575.0 | 10314.0 | 3684.0 |

## F. Parameter sensitivity and walk-forward (thesis rule)

| | SMA long/short | SMA long only | Exits (SMA 14/28) | Buy the Dip |
|---|---|---|---|---|
| Combinations | 22.0 | 22.0 | 16.0 | 16.0 |
| With average R > 0 % | 31.8 | 40.9 | 56.2 | 0.0 |
| With a significant edge (p < 0.05) % | 0.0 | 0.0 | 0.0 | 0.0 |
| Median average R | -0.07 | -0.026 | 0.014 | -0.102 |
| Lowest average R | -0.474 | -0.705 | -0.117 | -0.129 |
| Highest average R | 0.235 | 0.355 | 0.12 | -0.059 |

![Sensitivity](F_sensitivity.png)

| | SMA long/short | Buy the Dip |
|---|---|---|
| Walk-forward (out-of-sample) | 10.0 | -45.0 |
| Thesis parameters | 5.4 | -53.3 |
| Best with hindsight | 35.3 | -26.3 |
|   which combination | SMA 20/28 | dip 5% / 40-day high |
| Different combinations chosen over the years | 5 | 6 |

![Walk-forward](F_walkforward.png)
