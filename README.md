# Prop Firm Challenge Analysis

🇮🇹 [Versione italiana](README.it.md)

**Is a retail prop firm challenge worth it for the trader? Can a systematic strategy with sound risk management pass it?**

This repository extends the empirical part of my bachelor's thesis in Business Economics at the University of Perugia (2026), *"Prop Firms e Trading Retail: modelli di business, regolamentazione e profili di rischio per l'investitore"* (supervisor: Prof. Alberto Burchi). The thesis ran its backtests in Pine Script on TradingView and its Monte Carlo simulation in Excel, on one instrument over four years. Here the analysis is rebuilt in Python, reproducible with one command, and extended to address the limitations stated in the thesis itself: 21 years of data, seven instruments, statistical tests, parameter sensitivity, walk-forward validation, and the full economics of the trader.

## Key findings

1. **The win rate assumed in the thesis simulation (43.75%) is never observed.** Across 7 instruments, 3 strategies and two stop rules, the highest win rate is 38.5%; on gold over 21 years the assumption is statistically rejected (p < 0.01). [§4, §7]
2. **The SMA crossover strategies have no robust edge.** On gold only 1 of 22 moving-average pairs shows a significant edge, about what chance would produce, and the same holds on the other markets. Optimising parameters does not help out of sample. [§4, §6]
3. **Passing a challenge depends mostly on the market trend after the start date, not on the strategy.** With a challenge started every month since 2005, simply buying and holding the S&P 500, the DAX or gold gets funded in about half of the months, more than any active strategy on those markets. [§5, §8]
4. **For most traders the prop firm is a cost.** Including retries, fees, a 90% profit split and the fee refund, in 18 of 21 instrument–strategy combinations at least 80% of traders lose money; with the thesis strategy on gold, 91% do. The prop firm pays off only with an edge on a strongly rising asset (gold, Bitcoin), through leverage. [§9]
5. **A simulation is only as good as the period it is built on, and optimised backtests overstate the chances.** A Monte Carlo built on the 2022–2026 trades, with no time limit, gives one strategy an 86% chance of passing; challenges started every month since 2005 on the real price sequence, closed within 24 months, give 52%. The two numbers are not comparable: with the same trades and the same 24-month limit the Monte Carlo gives 39%, so the gap comes from the period (2022–2026 was a strong gold bull market) and the time limit, not from drawing trades at random. An optimised backtest overstates what a trader gets on unseen data by 17–45%. [§2, §5, §6]
6. **The price of a challenge depends on the account size and on the firm.** The thesis pricing regression is replicated exactly (R² 0.78); in logs the model explains 93% of prices, with a 1% larger account costing about 0.75% more. For identical contract terms, FTMO charges more than twice the average firm and FundingPips about 40% less; with only 7 firms, the profit-split effect becomes borderline. [§10]
7. **The results hold beyond FTMO 2-Step.** The same analyses (a challenge started every month and the trader's full economics) were repeated under three other challenge designs used by FTMO, The5ers and FundingPips: a one-phase challenge with an end-of-day trailing drawdown, a two-phase challenge with an 8% first target, and a one-phase challenge with a 6% maximum loss. Under every design, in at least 15 of 21 instrument–strategy combinations four traders in five or more lose money. [§11]

These results confirm and strengthen the conclusion of the thesis: strategies that look sound in a favourable simulation do not reliably pass a challenge in real markets, and retail traders should weigh the fees and the market risk, not the nominal capital, when assessing a prop firm.

## Documents

| Document | Language | |
|---|---|---|
| Bachelor's thesis, with an addendum on the Python analysis | Italian (original) | [PDF](docs/Tesi%20di%20laurea%20-%20Chiara%20Carletti.pdf) |
| Paper: *Do prop firm challenges pay off for retail traders? An empirical test on 21 years of data and seven instruments* | English (translation of the Italian original) | [PDF](docs/Paper%20-%20Chiara%20Carletti%20%28English%29.pdf) |
| Paper: *Le challenge delle prop firm convengono al trader retail?* | Italian (original) | [PDF](docs/Paper%20-%20Chiara%20Carletti%20%28italiano%29.pdf) |
| Original Pine Script strategies of the thesis (XAU/USD, SMA 14/28, long/short and long only) | Pine Script v6 | [pine/](pine/) |

The paper contains the full analysis of this repository, with all tables and charts. The thesis is reproduced as defended; only the addendum at the end was added afterwards.

### The bachelor's thesis (in Italian)

**Carletti, C. (2026), *Prop Firms e Trading Retail: modelli di business, regolamentazione e profili di rischio per l'investitore*** (Prop firms and retail trading: business models, regulation and risk profiles for investors). Bachelor's thesis in Business Economics, University of Perugia, academic year 2025/2026, supervisor Prof. Alberto Burchi. The thesis is written in Italian; the summary below is in English.

The thesis studies retail prop firms: companies that sell individual traders a paid "challenge" and, if the trader passes it, give them access to a funded trading account and a share of the profits. It asks whether this model is economically sustainable, whether a retail trader can realistically pass a challenge with a systematic strategy, and what drives the price of a challenge.

- **Chapter 1 – Business model.** It traces the move from institutional proprietary trading to retail prop firms, describes how they operate (revenue from fees, simulated accounts, internal risk management, conflicts of interest) and estimates a regression on the price of 89 challenge contracts from seven prop firms. Account size and profit split are the main price drivers, and part of the price appears to depend on the firm itself.
- **Chapter 2 – Regulation and investor protection.** It analyses transparency and marketing, the collapses of My Forex Funds, True Forex Funds and SurgeTrader, and the US (Volcker Rule, SEC, CFTC) and EU frameworks. Retail prop firms sit in a regulatory grey area, with gamification and finfluencer marketing as key concerns.
- **Chapter 3 – Can the trader profit?** A Monte Carlo simulation in Excel, with an assumed 44% win rate and a 1:3 risk/reward ratio, suggests the challenge is passed almost always. A Pine Script backtest of a 14/28 SMA crossover on gold (XAU/USD, May 2022 – May 2026) instead gives a win rate of about 20% and a negative equity curve.

**Conclusion.** Retail prop trading is not a scam, but it is risky and poorly understood by many retail investors: favourable simulations can be used as misleading advertising, and the leverage that multiplies gains in good periods turns the fee into a near-certain loss in bad ones. The thesis calls for clear rules on conflicts of interest and on the nature of the capital offered, rather than an outright ban.

The empirical analyses of chapters 1 and 3 are extended in this repository and in the paper *Do prop firm challenges pay off for retail traders? An empirical test on 21 years of data and seven instruments*, an English translation of the Italian original.

---

## Try it: evaluate your prop firm contract (demo)

**▶ Open the app: [prop-firm-contract.streamlit.app](https://prop-firm-contract.streamlit.app/)**

A web app (`app/streamlit_app.py`) applies the method of this project to any contract: choose the rules of a challenge, from templates or from the ~700 challenges of 30+ prop firms listed on cTrader, and edit them (0 to 3 phases, targets, daily and maximum loss, trailing, best-day rule, fee, refund, split), a market and a strategy (the thesis strategies, well-known classics such as golden cross, RSI, Bollinger, Donchian and MACD with editable settings, Buy & Hold, or your own strategy or real trades uploaded as a trade list from TradingView, MetaTrader 4/5 or cTrader). The app replays a challenge started every month on real daily prices and shows how often traders reach the funded account, how many end up losing money and how the result compares with a personal account. It also runs locally with `streamlit run app/streamlit_app.py`.

**This is a demo**, built to show the method of the research, not a finished product: it uses daily prices and simplified rules, and the rules of real prop firms change often. It is a historical simulation, not a forecast, and not financial advice.

## Contents

| | |
|---|---|
| [§1–3](#1-backtest--none-of-the-active-strategies-passes-the-challenge) | Replication of the thesis on gold 2022–2026, Monte Carlo, real FTMO rules and Strategy Y |
| [§4](#4-gold-20052026--the-thesis-win-rate-is-rejected-and-results-depend-on-the-market-regime) | Gold 2005–2026: market regimes and statistical tests |
| [§5](#5-a-challenge-started-every-month-since-2005--timing-decides-more-than-skill) | A challenge started every month since 2005 |
| [§6](#6-parameters-and-walk-forward--the-sma-strategies-have-no-robust-edge-and-optimising-does-not-create-one) | Parameter sensitivity and walk-forward validation |
| [§7–8](#7-seven-instruments--the-conclusions-do-not-depend-on-gold) | Seven instruments, one [report per instrument](results/instruments/) |
| [§9](#9-is-it-worth-it-for-the-retail-trader-the-full-economics) | The trader's full economics: prop firm vs personal account |
| [§10](#10-what-drives-the-price-of-a-challenge) | What drives the price of a challenge: regression on 89 contracts |
| [§11](#11-do-the-conclusions-depend-on-ftmo-other-rules-and-other-prop-firms) | Other rules and other prop firms: 1-Step, trailing drawdown, tighter limits |
| [Documents](#documents) · [Limitations](#limitations) · [Run it](#run-it) | |

> Code, comments, charts and tables are in English. An Italian summary is in [README.it.md](README.it.md).

---

## Setup (sections 1–3)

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

**Comparison with the thesis (Pine Script on OANDA data).** Run on TradingView with OANDA spot prices, the original Pine Script reproduces the thesis exactly: long/short 39 trades, 8 winners, −$217.42; long only 20 trades, 6 winners, +$174.68. The Python version uses Yahoo gold futures instead, whose prices differ slightly from spot, so the moving averages cross on different days: it also finds 39 long/short trades with 8 winners, but **not the same trades**, and the long-only variant wins 5 trades instead of 6. The conclusion is the same with both data sources: about one trade in five wins and no strategy reaches the target. The 39 TradingView trades are in [`data/tradingview/`](data/tradingview/thesis_trades_long_short_oanda.csv).

<details>
<summary>Trades of each strategy</summary>

![Long/Short trades](results/trades_long_short.png)
![Long Only trades](results/trades_long_only.png)
![Buy the Dip trades](results/trades_buy_the_dip.png)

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
- **Position sizing changes the picture.** With 1 ounce per trade (the thesis setup), the risk per trade is about $15–100, roughly 0.1–0.5% of the $20,000 capital, so the +10% target is out of reach for every active strategy. With $2,000 per trade, as assumed in Strategy X, Buy the Dip passes in 86% of simulations (trades of 2022–2026 only, no time limit: section 5 compares this number with the real price sequence). The 1-ounce backtest therefore answers *"is the strategy profitable?"*, while the Monte Carlo answers *"would it pass the challenge with the sizing of Strategy X?"*.

### 3. With the real FTMO rules — only Buy the Dip passes, after two years

The thesis backtest used 1 ounce on $20,000, so each trade risked only $15–100. Here every strategy runs on the actual $200,000 FTMO account, risking **$2,000 per trade** (the Strategy X sizing), with the real limits ($10,000 daily loss, $20,000 maximum loss, $20,000 target). As at FTMO, a day closing $10,000 or more below the previous close ends the challenge. Strategy Y (stop loss 1%, take profit 1%), which the thesis only simulated in Excel, is tested on real data for the first time. Every case is run with and without estimated transaction costs (0.02% per round trip).

| | Rule | Win rate | Break-even | Net P&L (with costs) | Outcome |
|---|---|---|---|---|---|
| Long/Short | X (1:3) | 20.5% | 24.3% | −$11,873 (−5.9%) | Not concluded |
| Long/Short | Y (1:1) | 45.0% | 48.2% | −$5,082 (−2.5%) | Not concluded |
| Long Only | X (1:3) | 25.0% | 24.4% | +$924 (+0.5%) | Not concluded |
| Long Only | Y (1:1) | 45.0% | 47.8% | −$2,245 (−1.1%) | Not concluded |
| Buy the Dip | X (1:3) | 34.3% | 26.0% | target reached | **Passed** on 28 May 2024 |
| Buy the Dip | Y (1:1) | 57.0% | 51.1% | target reached | **Passed** on 21 Nov 2024 |

![Equity with FTMO rules](results/phase7_ftmo_equity.png)

- **Strategy Y does not hold on real data either**: the SMA crossover wins 45% of trades, not the 55% assumed in the thesis, which is below the 48% needed to break even after costs.
- The **long/short** crossover loses almost $12,000. Its lowest point is about $186,000, roughly $6,000 (three losing trades) above the $180,000 limit at which FTMO closes the account.
- **Buy the Dip** passes in all four cases, but it needs **two years** (May 2022 → May 2024) and, in March 2023, it drops to about −7.5%, close to the −10% limit. It also benefits directly from gold's bull market: whether it survives a falling market is tested in section 4 (gold 2011–2015).
- Transaction costs reduce results by roughly $800–1,600 over four years: they matter less than the choice of strategy.

---

### 4. Gold 2005–2026 — the thesis win rate is rejected, and results depend on the market regime

The thesis tested 4 years and 39 trades, too few for statistical tests, all in a bull market. Here the same strategies run on **21 years** of gold, including the 2008 crisis and the 2013 and 2015 bear years, with $2,000 risk per trade and costs. Results are in **R** (multiples of the risk: +3R = take profit, −1R = stop loss). The strategies run over the whole period without challenge rules, to collect as many trades as possible; the challenge itself is simulated in section 5.

| | Long/Short | Long Only | Buy the Dip |
|---|---|---|---|
| Trades | 204 | 108 | 487 |
| Win rate (95% CI) | 27.9% (22.2–34.5%) | 31.5% (23.5–40.7%) | 32.9% (28.8–37.1%) |
| Average R per trade | +0.14 | +0.28 | +0.22 |
| p-value: win rate below the thesis 43.75% | < 0.001 | 0.006 | < 0.001 |
| p-value: win rate above break-even (25%) | 0.19 | 0.08 | **< 0.001** |

| Win rate by gold regime | Long/Short | Long Only | Buy the Dip |
|---|---|---|---|
| Bull years (gold ≥ +10%) | 24.1% (112 trades), −2.7R | 36.7% (60), +29.9R | 34.4% (343), +87.6R |
| Sideways years | 29.6% (71), +12.7R | 25.0% (36), −1.6R | 29.6% (142), +20.9R |
| Bear years (gold ≤ −10%) | 42.9% (21), +18.2R | 25.0% (12), +2.0R | — (2 trades) |

![Gold 2005-2026](results/phase8_gold_history.png)

- **The 43.75% win rate assumed in the thesis is statistically rejected** for every strategy over 21 years (p < 0.01). This removes the main caveat of the thesis, the small number of trades.
- Over the long run the two SMA strategies are slightly positive, but their win rate **cannot be distinguished from break-even** (p = 0.19 and 0.08): statistically, they have no proven edge. Their losses in 2022–2026 (sections 1 and 3) are part of this noise rather than an exception.
- **Only Buy the Dip has a statistically significant edge** (p < 0.001), and it comes almost entirely from bull years. In the bear years its SMA 200 filter keeps it out of the market (2 trades): the filter protects it, but it also means the strategy simply does not work when gold falls.
- **The regime matters, as the thesis suspected**: the long/short crossover loses in bull years and earns in bear years, when its short trades pay off.
- Even Buy the Dip goes through drawdowns well above 10R (for example in 2006 and 2012–2015). On an FTMO account, **10R = $20,000 = the maximum loss**: a challenge started at the wrong moment would have failed. How often that happens is the subject of section 5.

### 5. A challenge started every month since 2005 — timing decides more than skill

A new FTMO challenge is started on the first trading day of every month from January 2005 to May 2024 (233 challenges per strategy), on the **actual price sequence** from that month onwards. Each challenge follows the full FTMO 2-Step rules: phase 1 (+10% target, −10% maximum loss, −5% daily loss), then phase 2 on a fresh account (+5% target). A trader is **funded** after passing both. If neither the target nor a loss limit is hit within 24 months, the challenge is counted as *not concluded*. Strategy X rules, $2,000 risk per trade, costs included.

| | Long/Short | Long Only | Buy the Dip |
|---|---|---|---|
| Funded within 24 months | 9.4% | 5.6% | **51.9%** (121 of 233) |
| Funded within 12 months | 0.0% | 0.0% | 18.9% (44 of 233) |
| Failed (maximum or daily loss hit) | 8.6% | 0.0% | 14.6% |
| Not concluded after 24 months | 82.0% | 94.4% | 33.5% |
| Median months to funded | 21.2 | 19.6 | 13.8 |
| Expected attempts / fees for one funded account | 10.6 / $11,438 | 17.9 / $19,357 | 1.9 / $2,080 |

| Funded within 24 months, by start period | 2005–2010 | 2011–2016 | 2017–2024 |
|---|---|---|---|
| Long/Short | 5.6% | 25.0% | 0.0% |
| Long Only | 18.1% | 0.0% | 0.0% |
| Buy the Dip | 73.6% | 30.6% | 51.7% |

![Rolling challenges](results/phase9_rolling.png)

- With the SMA strategies, **nine challenges out of ten go nowhere** in two years: the account neither reaches the target nor hits the maximum loss. A trader would need on average 10–18 attempts, and $11,000–19,000 in fees, for one funded account.
- Even the best strategy, Buy the Dip, gets funded in **about half** of the starting months, and in fewer than one in five within a year.
- **The start date matters as much as the strategy.** Buy the Dip started in 2005 or in 2012 fails; started in 2007–2010 or 2016 it is funded. With the same rules and the same strategy, the outcome depends on what the market does next, which the trader cannot know in advance.
- **The 86% of section 2 and the 52% here answer different questions.** The Monte Carlo draws the 136 trades of 2022–2026 (a strong gold bull market) with no time limit; here challenges start every month since 2005 and must end within 24 months. Changing one assumption at a time (`phase9b_mc_vs_real.py`):

  | Buy the Dip | Funded | Failed | Not concluded |
  |---|---|---|---|
  | Monte Carlo, trades 2022–2026, no time limit (section 2) | 86.5% | – | – |
  | Monte Carlo, all trades 2005–2026, no time limit | 67.9% | – | – |
  | Monte Carlo, all trades 2005–2026, 24 months (about 46 trades), daily loss | 39.4% | 29.6% | 31.1% |
  | Real price sequence, 24 months, daily loss (this section) | 51.9% | 14.6% | 33.5% |

  On like-for-like terms the Monte Carlo does not overstate the chances: most of the gap comes from the period and the time limit. Random draws do change the shape of the result, with more failures and fewer funded accounts, because they scatter the large losses that in reality cluster in a few periods. The trader economics in section 9 use the real price sequence.
- Challenges starting in neighbouring months share most of their price history, so these are not 233 independent experiments: the figures describe how often a challenge would have succeeded across history, not precise probabilities.

### 6. Parameters and walk-forward — the SMA strategies have no robust edge, and optimising does not create one

The thesis noted that results depend on the chosen parameters and that no out-of-sample or walk-forward test had been done. Here each strategy is rerun on gold 2005–2026 with **76 parameter combinations** ($2,000 risk per trade, costs included). The goal is not to find the best one, but to see whether the thesis parameters are special.

| | Long/Short SMA | Long Only SMA | Exits (SMA 14/28) | Buy the Dip |
|---|---|---|---|---|
| Combinations tested | 22 | 22 | 16 | 16 |
| With positive average R | 64% | 82% | 56% | 100% |
| With a statistically significant edge (p < 0.05) | **5%** | 32% | **0%** | **100%** |
| Median average R per trade | +0.03 | +0.24 | +0.02 | +0.21 |

![Parameter sensitivity](results/phase10_sensitivity.png)

- **The thesis parameters were not unlucky.** SMA 14/28 sits close to the middle of the range. Out of 22 moving-average pairs for the long/short crossover, only one shows a significant edge, about what chance alone would produce. Changing stop loss and risk/reward does not help either: no combination is significant.
- **Buy the Dip is robust to its parameters**: all 16 combinations are profitable and significant. Its edge does not come from a lucky choice of numbers. It is, however, a long-only strategy on an asset that rose about tenfold over the period, which is why other instruments are tested next. The long-only crossover shows the same effect on a smaller scale.

**Walk-forward.** Every year from 2010, a simulated trader picks the parameters that performed best over the previous five years and uses them in the following year, which the optimisation has not seen. This is compared with the fixed thesis parameters and with the best combination *with hindsight*, which is the number an optimised backtest, or an advertisement, would show.

| Total R in the test years 2010–2026 | Long/Short SMA | Buy the Dip |
|---|---|---|
| Best combination with hindsight | 43.8 | 90.3 |
| Fixed thesis parameters | 18.5 | 85.0 |
| Walk-forward (re-optimised every year) | 37.3 | **62.4** |
| Different combinations chosen over the years | 6 | 8 |

![Walk-forward](results/phase10_walkforward.png)

- **An optimised backtest overstates what a trader actually gets**: the hindsight results are 17% (long/short) and 45% (Buy the Dip) higher than what yearly re-optimisation delivers on unseen data.
- For **Buy the Dip, optimising makes things worse**: the fixed, simple thesis parameters beat yearly re-optimisation (85.0R vs 62.4R). The optimiser chases the noise of past years. This is the overfitting the thesis warned about.
- For the long/short crossover, re-optimisation does better than the fixed parameters, but it switches between six different moving-average pairs, and the strategy has no significant edge in any configuration (see above). The gain is not something a trader could rely on.

### 7. Seven instruments — the conclusions do not depend on gold

The thesis tested a single instrument. Here the same three strategies run on the seven markets most traded in prop firm challenges: **gold, EUR/USD, GBP/USD, S&P 500, DAX, Brent crude and Bitcoin**, from 2005 (Brent from 2008, Bitcoin from 2015). Each strategy is tested in two versions: the thesis rule (stop loss 1%, take profit 3%) and a volatility-adjusted rule (stop loss = 1 × ATR(14), take profit = 3 × ATR), since 1% is a large move for EUR/USD and a small one for Bitcoin. Costs are estimated per instrument (0.01% for EUR/USD up to 0.1% for Bitcoin). For each combination: statistics on all trades, and a full FTMO challenge started every month (as in section 5).

![Seven instruments](results/phase11_instruments.png)

| Across 42 combinations (7 instruments × 3 strategies × 2 stop rules) | |
|---|---|
| Highest win rate observed | 38.5% (never 43.75%) |
| Combinations where the 43.75% assumption cannot be statistically rejected | 4, all with fewer than 90 trades |
| Combinations never funded in about 200 monthly challenges | **24 of 42** |
| Median share of challenges funded within 24 months | **0%** |

| By strategy | Significant edge (p < 0.05) | Funded in ≥ 20% of challenges |
|---|---|---|
| Long/Short SMA | 1 of 14 | 0 of 14 |
| Long Only SMA | 3 of 14 | 0 of 14 |
| Buy the Dip | 9 of 14 | 4 of 14 (gold and Bitcoin) |

- **No instrument reaches the win rate assumed in the thesis.** The conclusion of the thesis holds on forex, equity indices, oil and crypto, with either stop rule.
- The **long/short crossover** has no edge on any market: one significant result out of 14 is what chance alone would produce.
- The **long-only crossover** is often profitable but **is never funded**: with about five trades a year it cannot reach +10% in two years. A positive expected value is not enough; frequency matters, as the thesis suggested.
- **Buy the Dip** passes the challenge regularly only on **gold and Bitcoin**, the two assets with the strongest long-term rise in the sample. On EUR/USD, GBP/USD, the S&P 500, the DAX and Brent it is funded in at most one challenge in five. Its success depends on the asset's trend more than on the strategy itself.
- The stop rule changes the details, not the picture: with fixed or volatility-adjusted stops, the same strategies fail and the same ones pass.
- Gold results differ slightly from sections 4–5 because this section removes days with no price range from all series for consistency (Yahoo forex data contain several).

### 8. The full analysis on every instrument — buy-and-hold beats every strategy on most markets

Every analysis done on gold (thesis-period backtest with FTMO rules, history by year and market regime, Monte Carlo, monthly challenges, parameter sensitivity and walk-forward) is repeated for each of the seven instruments. Each one has its own folder in `results/instruments/` with tables, charts and a **report** (links below). A **Buy & Hold** benchmark is added under the same FTMO rules: buy $200,000 of the instrument and hold it, passing if the account gains 10% (then 5%) before losing 10% overall or 5% in a single day (FTMO daily loss limit).

Share of monthly challenges funded within 24 months (stop rule: fixed 1%/3% / ATR):

| Instrument | Long/Short SMA | Long Only SMA | Buy the Dip | Buy & Hold |
|---|---|---|---|---|
| [Gold](results/instruments/gold/REPORT.md) | 4.7% / 3.9% | 0.0% / 0.0% | 54.9% / 26.2% | **52.4%** |
| [EUR/USD](results/instruments/eurusd/REPORT.md) | 0.0% / 0.0% | 0.0% / 0.0% | 9.4% / 8.2% | **14.6%** |
| [GBP/USD](results/instruments/gbpusd/REPORT.md) | 0.0% / 5.2% | 0.0% / 0.0% | 0.0% / 0.0% | **7.7%** |
| [S&P 500](results/instruments/sp500/REPORT.md) | 0.0% / 0.0% | 0.0% / 0.0% | 2.1% / 10.7% | **52.8%** |
| [DAX](results/instruments/dax/REPORT.md) | 0.0% / 0.4% | 0.0% / 0.0% | 17.2% / 9.0% | **50.2%** |
| [Brent](results/instruments/brent/REPORT.md) | 0.0% / 8.4% | 0.0% / 0.0% | 19.4% / 10.5% | **22.5%** |
| [Bitcoin](results/instruments/bitcoin/REPORT.md) | 0.0% / 3.8% | 0.0% / 0.0% | 74.3% / 75.2% | **39.0%** |

- **On the S&P 500, the DAX and gold, simply buying and holding gets funded in about half of the months**, more than any active strategy on the same market (the only exception being Buy the Dip on gold, at a similar level). On the S&P 500 and the DAX, the best strategy reaches 17%.
- Only on **Bitcoin** does Buy the Dip clearly beat buy-and-hold (75% vs 39%): it is the most volatile market in the sample and the one with the strongest rise.
- On the **currencies**, which have no long-term trend, nothing works: the best result is 15% (buy-and-hold on EUR/USD).
- **A single four-year backtest can tell the wrong story.** In 2022–2026 the long-only crossover passes the challenge on the S&P 500 and the DAX, yet across monthly starts it is never funded within 24 months: in that window it needed more than two years. A buy-and-hold on gold, which rose 143% in the period, fails the 2022 challenge because gold first fell 10%. This is why the thesis result needed to be tested on many start dates.
- Overall, **passing a challenge depends mostly on the market trend in the months after the start**, which the trader cannot control, rather than on the strategy.

### 9. Is it worth it for the retail trader? The full economics

The thesis Excel simulation (§3.1) assumed that the trader passes at the first attempt, gets the fee refunded and is certainly paid, with a 43.75% win rate. Here those assumptions are removed one by one, and every path uses the **real price sequence**. A trader starts in a given month (every month from 2005 to 2022) and:

1. pays the $1,080 fee and attempts the challenge (phase 1 +10%, phase 2 +5%);
2. if they fail, or nothing happens within 24 months, pays again and retries, up to 5 attempts within 36 months;
3. once funded, trades the $200,000 account for 12 months, withdrawing profits monthly with a **90% profit split**; the fee is refunded with the first payout, and the account is lost at −10%.

The alternative is a **personal account**: the same trader deposits $5,400 (the maximum spent on five fees) and runs the same strategy for the same 48 months, risking 1% per trade, as in the thesis.

| 21 combinations (7 instruments × 3 strategies) | |
|---|---|
| Positive average net result with the prop firm | **3 of 21** (Buy the Dip on gold, Bitcoin, DAX) |
| Positive *median* net result | **2 of 21** (Buy the Dip on gold and Bitcoin) |
| Combinations where at least 80% of traders lose money | **18 of 21** |
| Typical outcome elsewhere | two fees paid (−$2,160) and nothing received |

| Selected results | Funded | Net (mean / median) | Traders losing money | If the firm fails to pay in 10% of cases | Personal account, mean |
|---|---|---|---|---|---|
| Gold — Long/Short SMA (thesis) | 8.6% | −$1,064 / −$2,160 | 91% | −$1,172 | +$322 |
| Gold — Buy the Dip | 86.6% | +$12,364 / +$9,971 | 24% | +$10,960 | +$969 |
| Bitcoin — Buy the Dip | 100% | +$24,405 / +$16,707 | 12% | +$21,809 | +$2,099 |
| DAX — Buy the Dip | 36.4% | +$591 / −$2,160 | 80% | +$320 | +$587 |
| Brent — Buy the Dip | 46.7% | −$1,541 / −$2,160 | 90% | −$1,648 | −$761 |
| S&P 500 — Buy the Dip | 4.8% | −$1,756 / −$2,160 | 95% | −$1,794 | +$490 |

![Prop firm vs personal account](results/phase12_economics.png)

- **For most traders the prop firm is a cost, not an opportunity.** In 18 of 21 combinations at least four traders in five lose money, and the typical result is simply the fees paid. With the thesis strategy on gold, 91% of traders lose money, while the same strategy on a personal account is slightly positive.
- **Getting funded does not mean getting paid.** Buy the Dip on Brent reaches a funded account in 47% of paths, yet 90% of traders end up losing money: the funded account is lost before it produces enough profit to cover the fees.
- **When the prop firm works, it works because of leverage on a favourable trend.** Where the strategy has an edge on a strongly rising asset (gold, Bitcoin), the $2,000 risk per trade multiplies gains far beyond what a $5,400 personal account can produce. This is exactly the amplification effect described in the thesis (§3.1): the same mechanism that multiplies profits in favourable phases makes the fees a sure loss in unfavourable ones.
- **Payout risk** (§2.2, My Forex Funds and True Forex Funds) reduces the expected result by about 10% where profits exist; it does not change which cases are profitable.
- The comparison with the personal account is deliberately simple: the prop firm offers about 37 times more risk per trade ($2,000 vs $54) without risking more than the fees, which is its whole commercial appeal.

**And with a simple Buy & Hold?** The same path is repeated buying $200,000 of the instrument and holding it (the account is lost at −10% or with a loss of more than 5% in a single day), with a financing cost (swap) of 0%, 3% or 6% a year on the position ([`phase12b_buy_and_hold.py`](src/phase12b_buy_and_hold.py)). On FTMO, holding positions over the weekend on a funded account requires the Swing account type.

| Buy & Hold, 48 months | Prop firm, mean net (swap 0% / 3% / 6%) | Traders losing money, prop firm (swap 6%) | $5,400 personal account, mean | Prop firm beats personal account (swap 6%) |
|---|---|---|---|---|
| Gold | +$19,754 / +$18,769 / +$15,719 | 41% | +$2,513 | 59% |
| S&P 500 | +$15,341 / +$11,795 / +$8,839 | 30% | +$2,234 | 66% |
| DAX | +$12,798 / +$9,801 / +$7,784 | 37% | +$1,725 | 61% |
| Brent | +$11,635 / +$10,514 / +$10,528 | 50% | +$584 | 53% |
| EUR/USD | −$813 / −$1,209 / −$1,800 | 85% | −$211 | 15% |
| GBP/USD | −$20 / −$2,329 / −$3,860 | 100% | −$438 | 0% |
| Bitcoin | +$3,568 / +$3,495 / +$2,921 | 75% | +$51,665 | 6% |

- **With Buy & Hold on rising markets the result reverses**: on gold, the S&P 500 and the DAX the prop firm earns four to six times the personal account on average, even with a 6% annual financing cost, and beats it in about six cases out of ten. On currencies both lose. On Bitcoin the personal account is far better: the price rose enormously, but a $200,000 position loses more than 5% in a day often enough to break the daily loss limit.
- **This confirms what the prop firm really sells: leverage, not an edge.** It amplifies the direction of the market: profitable when the market rises during the challenge, a near-certain loss of fees when it does not.

---

### 10. What drives the price of a challenge?

Chapter 1 of the thesis regressed the price of **89 challenge contracts from 7 prop firms** (Alpha Capital, FTMO, BrightFunded, FundingPips, FoxxFunded, OneFunded, The5ers; cTrader Store and official websites, 2024–2025) on their characteristics, in Excel. The dataset is in [`data/pricing/`](data/pricing/prop_firm_challenges.csv). The thesis itself pointed out two problems: strong multicollinearity, and observations that are not independent, because every firm sells many contracts. Here the regression is replicated and then extended.

**Replication.** The Python estimate matches the thesis exactly: R² = 0.784, adjusted R² = 0.760, F = 31.93, account size +$36 per $10,000 (p < 0.001), profit split −$10.3 per point (p < 0.001), all other variables not significant. Profit target (VIF 10.5), rating (8.5), steps (8.2), leverage (7.2), daily loss (7.0) and maximum loss (6.4) are all above the usual threshold of 5.

**Three extensions.**

1. **Inference with 7 firms.** The 89 contracts are 7 clusters, not 89 independent observations. With standard errors clustered by firm and p-values from a wild cluster bootstrap (designed for few clusters), account size stays significant (p = 0.005) but **the profit split is only borderline (p = 0.06)**; in the thesis's reduced model (account size, profit split, firm age) it is **no longer significant at all** (p = 0.84, against p = 0.017 in the thesis). Rating and firm age take only seven distinct values, so their effect cannot be estimated reliably.
2. **Log-log model.** Prices grow less than proportionally with the account: a 1% larger account costs about **0.75%** more, so doubling the account raises the price by about 68%. The R² rises from 0.78 to **0.93**: the linear model of the thesis is mis-specified.
3. **Firm fixed effects.** Comparing contracts with the same terms across firms isolates what each firm charges beyond its contract terms. R² = 0.965.

| Log-log model with firm fixed effects (R² 0.965) | Effect on price | Wild bootstrap p |
|---|---|---|
| Account size +1% | +0.75% | < 0.001 |
| Profit target +1 point | −9.6% | 0.06 |
| Profit split +1 point | −5.0% | 0.06 |
| Steps, daily loss, maximum loss, leverage | not significant | 0.12–0.96 |

| Firm | Median price per $1,000 of account | Price vs the average firm, **same contract terms** | Trustpilot rating | Age |
|---|---|---|---|---|
| FTMO | $7.85 | **+124%** | 4.8 | 11 years |
| FoxxFunded | $14.21 | **+75%** | 3.4 | 1 year |
| OneFunded | $4.68 | −9% | 4.4 | 2 years |
| The5ers | $7.80 | −18% | 4.8 | 10 years |
| Alpha Capital | $5.70 | −19% | 4.7 | 4 years |
| BrightFunded | $5.83 | −26% | 4.5 | 2 years |
| FundingPips | $4.62 | −43% | 4.5 | 3 years |

![Challenge pricing](results/phase15_pricing.png)

- **Account size explains most of the price, with a volume discount**: larger accounts cost less per dollar of nominal capital.
- **The firm matters as much as the contract.** For identical terms, FTMO charges more than twice as much as the average firm, and FundingPips about 40% less. This is the brand component the thesis suggested (§1.4) but could not measure.
- **The premium is not simply reputation.** FTMO (oldest, rating 4.8) has the highest premium, but FoxxFunded, one year old with the lowest rating (3.4), is second; The5ers, as old and as well rated as FTMO, is below average. With only 7 firms, the premium cannot be attributed to rating, age or marketing.
- A higher profit target and a higher profit split are both associated with lower prices, in line with the thesis: firms that are less generous on the split also charge more for the challenge. Both effects are borderline once the 7-firm structure is taken into account, and the profit split varies within only two firms (FundingPips and The5ers).
- Results do not depend on a single firm: dropping each firm in turn, the account-size elasticity stays between 0.74 and 0.77 (`results/phase15_leave_one_firm_out.csv`).

---

### 11. Do the conclusions depend on FTMO? Other rules and other prop firms

Every result so far uses FTMO 2-Step. Here the same trader ($2,000 of risk per trade on a $200,000 account) and the same three strategies are run on the seven instruments under four challenge designs ([`phase16_rules.py`](src/phase16_rules.py)):

| Design | Phases | Daily loss | Maximum loss | Fee ($200K) | Split |
|---|---|---|---|---|---|
| FTMO 2-Step (baseline) | +10%, then +5% | 5% | 10% static | 1,080, refunded | 90% |
| FTMO 1-Step | +10%, best day ≤ 50% of profit | 3% | 10% **end-of-day trailing** | 999, not refunded | 90% |
| 2-Step 8%/5% (The5ers High Stakes, FundingPips 2-Step) | +8%, then +5% | 5% | 10% static | about 1,060 | 80% |
| Tight 1-Step (The5ers Hyper Growth, FundingPips 1-Step) | +10% | 3% | **6%** static | about 1,000, not refunded | 80% |

The trailing limit rises with the highest end-of-day balance and never falls. Fees for the last two designs are the published $100K prices scaled to $200K or assumed; refund terms are simplified.

| 21 instrument–strategy combinations | FTMO 2-Step | FTMO 1-Step | 2-Step 8%/5% | Tight 1-Step |
|---|---|---|---|---|
| Median share funded within 24 months | 0% | 8.6% | 0.4% | 9.4% |
| Average share of challenges failed | 9.6% | 19.3% | 10.2% | 27.6% |
| Combinations where ≥ 80% of traders lose money | **18** | **15** | **16** | **15** |
| Median share of traders losing money | 100% | 91% | 99.5% | 90% |
| Combinations with a positive mean result | 3 | 6 | 4 | 7 |

![Other rules](results/phase16_rules.png)

- **The conclusion does not depend on FTMO 2-Step.** Under every design, in at least 15 of 21 combinations four traders in five or more lose money.
- **One-phase challenges are easier to pass, and easier to fail.** With a single +10% target the SMA strategies reach a funded account more often (gold long/short: 30% instead of 5%), but two to three times as many challenges hit the loss limit, and the fee is not refunded.
- **Trailing and tight drawdowns punish the strategies that work.** Buy the Dip on Bitcoin goes from 12% of traders losing money under FTMO 2-Step to 32% under FTMO 1-Step, and on gold the mean result falls from +$12,300 to +$10,900 (trailing) and +$9,200 (6% limit). The lower 8% first target helps them slightly.

---

## Limitations

- **Data**: `GC=F` is a gold future, not the OANDA spot XAU/USD used in the thesis. Prices differ slightly, so individual trades differ from the Pine Script backtest even though the totals are close (section 1). A trade-by-trade check of the engine on OANDA prices was not possible: TradingView data export requires a paid plan.
- **Daily candles**: when a candle touches both stop loss and take profit, the order of the two is unknown. The engine uses TradingView's convention: if the high is closer to the open than the low, price is assumed to go up first.
- **Transaction costs** are a rough estimate (0.02% per round trip, section 3) and overnight swaps are not modelled.
- **One bull market** (sections 1–3): gold rose about 140% from 2022 to 2026. Section 4 extends the test to 2005–2026, but gold rose overall in that period too, and there are only two bear years.
- **Continuous futures**: `GC=F` and `BZ=F` roll from one contract to the next, which can create small artificial price jumps on roll dates. Yahoo forex series (`EURUSD=X`, `GBPUSD=X`) contain some inconsistent candles, corrected or removed in section 7.
- **Transaction costs per instrument** (section 7) are rough estimates of typical CFD spreads.
- **The bootstrap assumes independent trades** drawn from this single period. It shows what *would* happen if the future looked like this sample, which is exactly the assumption the thesis warns against.
- The Monte Carlo of section 2 has no time limit (FTMO has none) and does not simulate the daily loss limit. With one trade at a time and 1% risk the limit is rarely hit, but a price gap through the stop loss can do it: in 2006 two Buy the Dip trades on gold lost $11,000 and $12,800 in a day. The real-sequence simulations (sections 5, 9, 11) and the comparison in section 5 include the daily limit.
- Other prop firms (§11) are modelled as rule designs, not exact copies of every program: limits are checked on daily closing equity, and fees and refund terms for the non-FTMO designs are approximations of published prices.
- Parameters (SMA 14/28, 3% dip, 20-day high) are taken from the thesis and are not optimised; section 6 shows how results change with other parameters.

---

## Next steps

- Run the engine on OANDA spot prices to match the Pine Script backtest trade by trade.
- Extend the pricing dataset to more prop firms and to current prices.
- Publish the thesis, the original Pine Script code and a full write-up of this analysis in this repository.


---

## Notes

AI tools were used to assist with writing the code and translating the documents. The research design, the choice of analyses, the interpretation of the results and the conclusions are the author's.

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
  data.py                    download and clean daily prices (Yahoo Finance or CSV)
  strategy.py                entry signals: SMA 14/28 crossover, Buy the Dip, ATR stops
  backtest.py                backtest engine: SL/TP, one position at a time, prop firm rules,
                             fixed or risk-based sizing, transaction costs
  metrics.py                 performance metrics and equity curve
  montecarlo.py              Monte Carlo simulation of the FTMO challenge
  plots.py                   trade charts
  phase7_sizing.py           FTMO rules with $2,000 risk per trade, strategies X and Y, costs
  phase8_history.py          gold 2005-2026, market regimes, statistical tests
  phase9_rolling.py          a full FTMO challenge started every month since 2005
  phase9b_mc_vs_real.py      why the Monte Carlo and the real price sequence give different numbers
  phase10_parameters.py      parameter sensitivity and walk-forward validation
  phase11_instruments.py     the same tests on seven instruments, fixed and ATR stops
  phase11b_full_analysis.py  the full analysis for each instrument, with a report each
  phase12_economics.py       the trader's full economics: fees, retries, payouts, personal account
  phase12b_buy_and_hold.py   the same economics with a simple Buy & Hold and financing costs
  phase15_pricing.py         regression on the price of 89 challenge contracts (thesis ch. 1)
  phase16_rules.py           the same analyses under other challenge rules and prop firms
  run_all.py                 reproduces every result with one command
  contract_evaluator.py      engine of the web app: any contract, market and strategy
  more_strategies.py         the strategies of the app (thesis strategies and classics)
  custom_strategy.py         reads trade lists from TradingView, MetaTrader 4/5 and cTrader
  ctrader_challenges.py      the prop firm challenges listed on cTrader (live or saved copy)
app/streamlit_app.py         the web app (online at prop-firm-contract.streamlit.app)
results/                     tables (.csv) and charts (.png)
results/instruments/         one folder and REPORT.md per instrument
data/                        daily prices of the seven instruments (Yahoo Finance)
data/pricing/                the 89 challenge contracts collected for the thesis
data/ctrader/                the cTrader list of prop firm challenges (2 December 2026)
docs/                        the thesis and the paper (PDF, Italian and English)
pine/                        the TradingView Pine Script strategies of the thesis
```

---

*Chiara Carletti — BSc Business Economics, University of Perugia. This is an academic project, not investment advice.*
