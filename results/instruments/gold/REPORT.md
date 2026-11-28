# Gold — full analysis

Data: `GC=F` (Yahoo Finance), daily. History analysed from 2005-01-05 to 2026-05-05.
$2,000 risk per trade (1% of a $200,000 FTMO account), estimated costs 0.020% per trade.
"fixed %" = SL 1% / TP 3% (thesis rule); "ATR" = SL 1 ATR(14) / TP 3 ATR.
Generated automatically by `src/phase11b_full_analysis.py`.

## A. Thesis period (06/05/2022 - 05/05/2026), FTMO rules

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Trades | 39 | 38 | 20 | 20 | 35 | 21 |
| Win rate % | 20.51 | 23.68 | 25.0 | 25.0 | 34.29 | 38.1 |
| Break-even win rate % | 24.28 | 24.77 | 24.42 | 24.54 | 25.95 | 24.62 |
| Net P&L $ | -11873.23 | -3290.45 | 924.46 | 740.24 | 22206.74 | 22558.42 |
| Net P&L % | -5.94 | -1.65 | 0.46 | 0.37 | 11.1 | 11.28 |
| Profit factor | 0.805 | 0.943 | 1.032 | 1.025 | 1.489 | 1.885 |
| Max drawdown % | 9.9 | 8.94 | 5.07 | 5.07 | 7.42 | 4.98 |
| Challenge outcome | Not concluded | Not concluded | Not concluded | Not concluded | Passed | Passed |
| Outcome date | - | - | - | - | 2024-05-28 | 2024-08-01 |

![Equity](A_equity_thesis_period.png)

## B. Buy & Hold with FTMO rules ($200,000 of Gold bought on 06/05/2022)

Change of Gold over the period: +143.3%. Challenge outcome (phase 1 + phase 2): **failed**.

## C. Full history: all trades (no challenge rules)

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| Trades | 198 | 189 | 103 | 100 | 501 | 233 |
| Win rate % | 27.3 | 29.1 | 29.1 | 32.0 | 32.3 | 35.2 |
| 95% CI | 22-34% | 23-36% | 21-39% | 24-42% | 28-37% | 29-42% |
| Average R | 0.105 | 0.165 | 0.174 | 0.308 | 0.23 | 0.355 |
| Total R | 20.7 | 31.2 | 17.9 | 30.8 | 115.4 | 82.7 |
| p: WR below 43.75% | 0.0 | 0.0 | 0.0016 | 0.0109 | 0.0 | 0.0048 |
| p: WR above break-even | 0.2533 | 0.1128 | 0.1953 | 0.0693 | 0.0001 | 0.0003 |

![History](C_history.png)

Results by market regime and year by year: `C_history_by_regime.csv`, `C_history_by_year_R.csv`.

## D. Monte Carlo: probability of passing both phases (bootstrap of real trades)

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR |
|---|---|---|---|---|---|---|
| P(phase 1) % | 65.92 | 74.08 | 76.72 | 87.88 | 81.48 | 90.2 |
| P(phase 2) % | 74.6 | 80.18 | 81.22 | 89.42 | 86.68 | 91.42 |
| P(both) % | 49.18 | 59.4 | 62.31 | 78.58 | 70.63 | 82.46 |
| Average trades phase 1 | 34.0 | 32.7 | 33.1 | 27.1 | 31.7 | 25.5 |
| Expected attempts | 2.0 | 1.7 | 1.6 | 1.3 | 1.4 | 1.2 |
| Expected fee cost $ | 2196.0 | 1818.0 | 1733.0 | 1374.0 | 1529.0 | 1310.0 |

## E. A challenge started every month, outcome within 24 months

| | Long/Short fixed % | Long/Short ATR | Long Only fixed % | Long Only ATR | Buy the Dip fixed % | Buy the Dip ATR | Buy & Hold - |
|---|---|---|---|---|---|---|---|
| Challenges | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 | 233.0 |
| Funded 24 months % | 4.7 | 3.9 | 0.0 | 0.0 | 54.9 | 26.2 | 53.2 |
| Funded 12 months % | 0.0 | 0.0 | 0.0 | 0.0 | 22.7 | 3.4 | 48.5 |
| Failed % | 9.4 | 2.6 | 0.0 | 0.0 | 12.0 | 3.4 | 44.6 |
| Not concluded % | 85.8 | 93.6 | 100.0 | 100.0 | 33.0 | 70.4 | 2.1 |
| Expected fees per funded account $ | 22876.0 | 27960.0 | inf | inf | 1966.0 | 4125.0 | 2029.0 |

## F. Parameter sensitivity and walk-forward (thesis rule)

| | SMA long/short | SMA long only | Exits (SMA 14/28) | Buy the Dip |
|---|---|---|---|---|
| Combinations | 22.0 | 22.0 | 16.0 | 16.0 |
| With average R > 0 % | 54.5 | 81.8 | 62.5 | 100.0 |
| With a significant edge (p < 0.05) % | 4.5 | 13.6 | 0.0 | 100.0 |
| Median average R | 0.012 | 0.188 | 0.028 | 0.228 |
| Lowest average R | -0.452 | -0.359 | -0.141 | 0.193 |
| Highest average R | 0.96 | 0.817 | 0.223 | 0.293 |

![Sensitivity](F_sensitivity.png)

| | SMA long/short | Buy the Dip |
|---|---|---|
| Walk-forward (out-of-sample) | -2.2 | 64.3 |
| Thesis parameters | 17.0 | 86.5 |
| Best with hindsight | 26.6 | 95.6 |
|   which combination | SMA 5/20 | dip 2% / 40-day high |
| Different combinations chosen over the years | 12 | 9 |

![Walk-forward](F_walkforward.png)
