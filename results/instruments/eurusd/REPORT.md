# EUR/USD — full analysis

Data: `EURUSD=X` (Yahoo Finance), daily. History analysed from 2005-01-03 to 2026-05-05.
$2,000 risk per trade (1% of a $200,000 FTMO account), estimated costs 0.010% per trade.
"fixed %" = SL 1% / TP 3% (thesis rule); "ATR" = SL 1 ATR(14) / TP 3 ATR.
Generated automatically by `src/phase11b_full_analysis.py`.

## A. Thesis period (06/05/2022 - 05/05/2026), FTMO rules

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Trades | 23 | 16 | 16 | 17 | 5 | 6 |
| Win rate % | 34.78 | 18.75 | 37.5 | 23.53 | 80.0 | 50.0 |
| Break-even win rate % | 24.74 | 35.29 | 24.3 | 27.98 | 33.55 | 24.78 |
| Net P&L $ | 17120.68 | -17573.26 | 14057.52 | -5326.47 | 20817.28 | 10334.2 |
| Net P&L % | 8.56 | -8.79 | 7.03 | -2.66 | 10.41 | 5.17 |
| Profit factor | 1.622 | 0.423 | 1.869 | 0.792 | 7.922 | 3.035 |
| Max drawdown % | 7.39 | 13.39 | 5.17 | 9.11 | 1.6 | 3.74 |
| Challenge outcome | Not concluded | Failed | Not concluded | Not concluded | Passed | Not concluded |
| Outcome date | - | 2024-06-12 | - | - | 2025-09-09 | - |

![Equity](A_equity_thesis_period.png)

## B. Buy & Hold with FTMO rules ($200,000 of EUR/USD bought on 06/05/2022)

Change of EUR/USD over the period: +10.9%. Challenge outcome (phase 1 + phase 2): **not concluded**.

## C. Full history: all trades (no challenge rules)

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Trades | 168 | 185 | 100 | 101 | 52 | 47 |
| Win rate % | 28.0 | 28.6 | 29.0 | 27.7 | 38.5 | 31.9 |
| 95% CI | 22-35% | 23-36% | 21-39% | 20-37% | 26-52% | 20-46% |
| Average R | 0.03 | 0.027 | 0.11 | 0.047 | 0.575 | 0.334 |
| Total R | 5.1 | 5.0 | 11.0 | 4.7 | 29.9 | 15.7 |
| p: WR below 43.75% | 0.0 | 0.0 | 0.0017 | 0.0007 | 0.2661 | 0.0669 |
| p: WR above break-even | 0.2098 | 0.1446 | 0.2075 | 0.2978 | 0.022 | 0.1759 |

![History](C_history.png)

Results by market regime and year by year: `C_history_by_regime.csv`, `C_history_by_year_R.csv`.

## D. Monte Carlo: probability of passing both phases (bootstrap of real trades)

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| P(phase 1) % | 53.76 | 54.14 | 69.56 | 57.9 | 96.22 | 89.14 |
| P(phase 2) % | 65.7 | 67.02 | 77.72 | 69.48 | 96.98 | 91.08 |
| P(both) % | 35.32 | 36.28 | 54.06 | 40.23 | 93.31 | 81.19 |
| Average trades phase 1 | 38.8 | 36.9 | 39.4 | 38.6 | 19.2 | 27.3 |
| Expected attempts | 2.8 | 2.8 | 1.8 | 2.5 | 1.1 | 1.2 |
| Expected fee cost $ | 3058.0 | 2976.0 | 1998.0 | 2685.0 | 1157.0 | 1330.0 |

## E. A challenge started every month, outcome within 24 months

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR | Buy & Hold - |
|---|---|---|---|---|---|---|---|
| Challenges | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 |
| Funded 24 months % | 0.0 | 0.0 | 0.0 | 0.0 | 9.4 | 8.2 | 14.6 |
| Funded 12 months % | 0.0 | 0.0 | 0.0 | 0.0 | 4.3 | 1.3 | 6.9 |
| Failed % | 12.0 | 15.5 | 0.0 | 0.0 | 7.7 | 2.6 | 43.8 |
| Not concluded % | 88.0 | 84.5 | 100.0 | 100.0 | 82.8 | 89.3 | 41.6 |
| Expected fees per funded account $ | inf | inf | inf | inf | 11438.0 | 13244.0 | 7401.0 |

## F. Parameter sensitivity and walk-forward (thesis rule)

| | SMA long/short | SMA long only | Exits (SMA 14/28) | Buy the Dip |
|---|---|---|---|---|
| Combinations | 22.0 | 22.0 | 16.0 | 16.0 |
| With average R > 0 % | 27.3 | 40.9 | 62.5 | 81.2 |
| With a significant edge (p < 0.05) % | 0.0 | 0.0 | 12.5 | 12.5 |
| Median average R | -0.113 | -0.043 | 0.032 | 0.2 |
| Lowest average R | -0.323 | -0.313 | -0.06 | -0.123 |
| Highest average R | 0.138 | 0.278 | 0.242 | 1.187 |

![Sensitivity](F_sensitivity.png)

| | SMA long/short | Buy the Dip |
|---|---|---|
| Walk-forward (out-of-sample) | -28.6 | 6.0 |
| Thesis parameters | 5.0 | 3.4 |
| Best with hindsight | 7.7 | 4.8 |
|   which combination | SMA 5/200 | dip 5% / 60-day high |
| Different combinations chosen over the years | 9 | 8 |

![Walk-forward](F_walkforward.png)
