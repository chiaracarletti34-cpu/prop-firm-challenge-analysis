# Prop Firm Challenge Analysis

**Can a systematic strategy with sound risk management pass a retail prop firm challenge?**

This repository is the Python implementation of the empirical part of my bachelor's thesis in Business Economics at the University of Perugia (2026), *"Prop Firms e Trading Retail: modelli di business, regolamentazione e profili di rischio per l'investitore"* (supervisor: Prof. Alberto Burchi).

The thesis ran its backtests in Pine Script on TradingView and its Monte Carlo simulation in Excel. Here the whole analysis is rebuilt from scratch in Python, so it is reproducible with one command. It also covers three things the thesis left out:

1. the **Buy the Dip** strategy, which the thesis mentions as a possible extension but does not test;
2. **Buy & Hold under the same prop firm rules**, used as a benchmark;
3. a **Monte Carlo simulation fed with the real backtest trades**, not only with the win rates assumed in the thesis.

> Code comments and chart labels are in Italian, the language of the thesis.

---

## Setup

| | |
|---|---|
| Underlying | Gold, daily candles (`GC=F` futures from Yahoo Finance as a proxy for XAU/USD spot) |
| Period | 6 May 2022 – 5 May 2026 |
| Capital | $20,000, the maximum loss (10%) allowed on a $200,000 FTMO account, which is the capital the trader actually risks |
| Exits | Stop loss −1%, take profit +3% (risk/reward 1:3, "Strategy X" in the thesis) |
| Prop firm rules | Daily loss limit, maximum loss −10%, profit target +10% |
| Position | 1 ounce per trade, one position at a time (as in the thesis) |

**Strategies**

- **SMA crossover, long/short**: long when SMA 14 crosses above SMA 28, short when it crosses below (thesis §3.2.1).
- **SMA crossover, long only**: same entry rule, longs only (thesis §3.2.2).
- **Buy the Dip**: long when price is at least 3% below its 20-day high *and* above the SMA 200 (extension, thesis §3.2.3).
- **Buy & Hold**: buy 1 ounce on day one and hold it, exiting only if a prop firm rule is hit.

---

## Results

### 1. Backtest — none of the active strategies passes the challenge

| | Long/Short | Long Only | Buy the Dip | Buy & Hold |
|---|---|---|---|---|
| Trades | 39 (19 L / 20 S) | 20 | 136 | 1 |
| Win rate | 20.5% | 25.0% | 35.3% | — |
| Break-even win rate | 25.4% | 23.7% | 26.6% | — |
| Net P&L | −$179.92 (−0.90%) | +$27.31 (+0.14%) | +$1,411.22 (+7.06%) | +$2,015.20 (+10.08%) |
| Profit factor | 0.76 | 1.08 | 1.50 | — |
| Max drawdown | $288 (1.43%) | $154 (0.77%) | $440 (2.05%) | $252 (1.26%) |
| **+10% target reached** | **No** | **No** | **No** | **Yes** (Oct 2025) |

![Equity curve](results/equity_curve.png)

- The **SMA crossover** wins only one trade in five, below the 25% needed to break even with a 1:3 risk/reward and far below the 44% assumed in the thesis simulation. The moving-average signal arrives late: by the time the averages cross, much of the move has already happened. Shorts lose money in a market where gold rose about 140%.
- **Long Only** removes the losing shorts but trades only once every two months, too rarely to build a meaningful return.
- **Buy the Dip** is the best active strategy, yet it does not reach the target either.
- **Buy & Hold**, bought on 6 May 2022 at $1,877.50, reaches the +10% target on 2 October 2025 and so passes the challenge. **Respecting the risk limits is necessary, but it does not make a strategy effective.**

<details>
<summary>Trades of each strategy</summary>

![Long/Short trades](results/operazioni_bidirezionale.png)
![Long Only trades](results/operazioni_long_only.png)
![Buy the Dip trades](results/operazioni_buy_the_dip.png)

</details>

### 2. Monte Carlo — probability of passing the FTMO challenge

10,000 simulated challenges per scenario. The account is $200,000 with $2,000 (1%) risked per trade. Phase 1 has a +10% target and phase 2 a +5% target; the maximum loss is 10% and the entry fee is $1,080.

| Scenario | P(pass both phases) | Expected attempts | Expected fee cost |
|---|---|---|---|
| Strategy X, thesis assumption (win rate 43.75%, 1:3) | 98.2% | 1.0 | $1,100 |
| Strategy Y, thesis assumption (win rate 55%, 1:1) | 79.9% | 1.3 | $1,352 |
| Long/Short — bootstrap of real trades | **11.6%** | **8.6** | **$9,277** |
| Long Only — bootstrap of real trades | 38.4% | 2.6 | $2,814 |
| Buy the Dip — bootstrap of real trades | 86.5% | 1.2 | $1,249 |

![Monte Carlo heatmap](results/montecarlo_heatmap.png)

The heatmap shows the probability of passing phase 1 for each combination of win rate and risk/reward. The dashed line is the break-even win rate. The thesis assumption (X) sits deep in the green area; the real SMA strategies sit below or on the break-even line.

- With the **assumed** win rate the challenge looks almost certain. With the **real** trades of the long/short strategy, a trader needs on average 8.6 attempts and about $9,300 in fees to get a funded account. Repeated attempts erode the gain, as argued in thesis §3.1.
- **Position sizing changes the picture.** With 1 ounce per trade (the thesis setup), the risk per trade is about $15–100, roughly 0.1–0.5% of the $20,000 capital, so the +10% target is out of reach for every active strategy. With $2,000 per trade, as assumed in Strategy X, Buy the Dip passes in 86% of simulations. The 1-ounce backtest therefore answers *"is the strategy profitable?"*, while the Monte Carlo answers *"would it pass the challenge with the sizing of Strategy X?"*.

---

## Limitations

- **Data**: `GC=F` is a gold future, not the OANDA spot XAU/USD used in the thesis, so prices differ slightly. The long/short backtest still reproduces the same 39 trades as the thesis (19 long / 20 short, 8 winners). A full comparison with the Pine Script results is planned.
- **Daily candles**: when a candle touches both stop loss and take profit, the order of the two is unknown. The engine uses TradingView's convention: if the high is closer to the open than the low, price is assumed to go up first.
- **No transaction costs**: spreads, commissions and overnight swaps are not modelled.
- **One bull market**: gold rose about 140% over the period. Buy the Dip and Buy & Hold benefit directly from this trend, so their results should not be extended to sideways or falling markets.
- **The bootstrap assumes independent trades** drawn from this single period. It shows what *would* happen if the future looked like this sample, which is exactly the assumption the thesis warns against.
- The Monte Carlo has no time limit (FTMO has none) and does not simulate the daily loss limit, which cannot be hit with one trade a day at 1% risk.
- Parameters (SMA 14/28, 3% dip, 20-day high) are taken from the thesis and are not optimised.

---

## Next steps

The analysis is being extended to test whether the conclusions hold outside this sample: risk-based position sizing and transaction costs, gold since 2005 (including the 2011–2015 bear market), a rolling challenge started every month, parameter sensitivity and walk-forward validation, and other instruments (EUR/USD, GBP/USD, S&P 500, DAX, Brent, Bitcoin) — addressing one by one the limitations stated in the thesis. See [ROADMAP.md](ROADMAP.md).

---

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python -m src.run_all             # downloads data, runs everything, saves results/
```

On Windows, `setup.bat` creates the environment and installs the dependencies.

## Structure

```
src/
  data.py        download and clean daily gold prices
  strategy.py    entry signals: SMA 14/28 crossover, Buy the Dip
  backtest.py    backtest engine: SL/TP, one position at a time, prop firm rules
  metrics.py     performance metrics and equity curve
  montecarlo.py  Monte Carlo simulation of the FTMO challenge
  plots.py       trade charts
  run_all.py     reproduces every result with one command
results/         tables (.csv) and charts (.png)
```

---

*Chiara Carletti — BSc Business Economics, University of Perugia. This is an academic project, not investment advice.*
