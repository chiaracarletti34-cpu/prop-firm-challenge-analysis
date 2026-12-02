"""
Evaluate your prop firm contract — Streamlit app.

Run locally from the project folder:
    streamlit run app/streamlit_app.py
"""

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.contract_evaluator import (CUSTOM, STRATEGIES, TEMPLATES, Contract, Strategy,  # noqa: E402
                                    Trader, evaluate, instrument_data)
from src.ctrader_challenges import load as load_ctrader, to_contract  # noqa: E402
from src.custom_strategy import as_key, read_trades  # noqa: E402
from src.more_strategies import CATALOGUE  # noqa: E402
from src.phase11_instruments import INSTRUMENTS  # noqa: E402

st.set_page_config(page_title="Evaluate your prop firm contract (demo)", page_icon="📊", layout="wide")

REPO = "https://github.com/chiaracarletti34-cpu/prop-firm-challenge-analysis"


@st.cache_resource(show_spinner="Downloading prices and running the backtests (first time only)...")
def load(name):
    return instrument_data(name)


@st.cache_data(show_spinner="Simulating a challenge every month...")
def run(name, strategy, contract, trader):
    load(name)
    return evaluate(name, strategy, contract, trader)


@st.cache_data(ttl=24 * 3600, show_spinner="Reading the cTrader list of prop firm challenges...")
def ctrader_list():
    return load_ctrader()


def money(x):
    return f"-${abs(x):,.0f}" if x < 0 else f"${x:,.0f}"


# ─── Sidebar: the contract ─────────────────────────────────

st.sidebar.header("1. The challenge")
source = st.sidebar.radio("Rules from", ["Templates", "cTrader prop firms"], horizontal=True,
                          help="Templates: the four designs of the paper. cTrader prop firms: the challenges "
                               "listed on ctrader.com/prop-challenges.")
note = None
if source == "cTrader prop firms":
    ctr, when = ctrader_list()
    firm = st.sidebar.selectbox("Prop firm", sorted(ctr["firm"].unique()),
                                index=sorted(ctr["firm"].unique()).index("FTMO") if "FTMO" in set(ctr["firm"]) else 0)
    sub = ctr[ctr["firm"] == firm]
    program = st.sidebar.selectbox("Program", sorted(sub["program"].unique()))
    sub = sub[sub["program"] == program]
    sizes = sorted(sub["account"].unique())
    size = st.sidebar.selectbox("Account size", sizes, index=len(sizes) // 2, format_func=lambda x: f"${x:,.0f}")
    row = sub[sub["account"] == size].iloc[0]
    base = to_contract(row)
    key = f"ct{firm}{program}{size}"
    price = f"${row['price']:,.0f}" + (f" (promo ${row['promo_price']:,.0f})"
                                         if pd.notna(row["promo_price"]) and row["promo_price"] > 0 else "")
    note = (f"cTrader list ({'live' if when == 'live' else 'saved on ' + when}): {row['steps']}, price {price}. "
            "Trailing loss, best-day rule and fee refund are not in the list: check them on the firm's site "
            "and set them below.")
    st.sidebar.caption(note)
else:
    template = st.sidebar.selectbox("Start from", list(TEMPLATES) + ["Custom"], index=0,
                                    help="Rule templates used in section 5.4 of the paper. Pick one and edit any field.")
    base = TEMPLATES.get(template, Contract())
    key = template  # widgets reset when the template changes

account = st.sidebar.number_input("Account size ($)", 500, 2_000_000, int(base.account), 500, key=f"acc{key}")
phases = st.sidebar.radio("Phases", [0, 1, 2, 3], index=min(len(base.targets), 3), horizontal=True, key=f"ph{key}",
                          help="0 = instant funding: the funded account starts right after paying the fee.")
targets = []
for k in range(phases):
    default = base.targets[k] if k < len(base.targets) else 0.05
    targets.append(st.sidebar.number_input(f"Profit target, phase {k + 1} (%)", 0.5, 30.0, default * 100, 0.5,
                                           key=f"t{k}{key}") / 100)
daily = st.sidebar.number_input("Maximum daily loss (%)", 0.0, 20.0, base.daily_loss * 100, 0.5, key=f"dl{key}",
                                help="0 = no daily loss limit.")
maxl = st.sidebar.number_input("Maximum loss (%)", 0.5, 30.0, base.max_loss * 100, 0.5, key=f"ml{key}")
trailing = st.sidebar.checkbox("Trailing maximum loss (end of day)", base.trailing, key=f"tr{key}",
                               help="The loss limit rises with the highest end-of-day balance and never falls.")
consistency = st.sidebar.checkbox("Best-day rule (best day ≤ 50% of profit)", base.consistency, key=f"co{key}",
                                  help="To pass, the best single day must not exceed half of the total profit.")
fee = st.sidebar.number_input("Fee ($)", 0, 30_000, int(round(base.fee)), 10, key=f"fee{key}")
min_days = st.sidebar.number_input("Minimum trading days per phase", 0, 60, int(base.min_days), 1, key=f"md{key}",
                                   help="A phase cannot be passed before this many trading days, even if the "
                                        "target is reached (0 = no minimum).")
refund = st.sidebar.checkbox("Fee refunded with the first payout", base.refund, key=f"rf{key}")
intraday = st.sidebar.checkbox("Check the loss limits during the day", True, key=f"in{key}",
                               help="Prop firms check the loss limits in real time. With this on, every open "
                                    "position is also marked at the worst price of the day (daily low for a long, "
                                    "high for a short, never beyond its stop loss). With it off, only the "
                                    "end-of-day balance is checked, as in the paper: results are more optimistic.")
split = st.sidebar.slider("Profit split to the trader (%)", 50, 100, int(round(base.split * 100)), 5, key=f"sp{key}")

contract = Contract(account=float(account), targets=tuple(targets),
                    daily_loss=daily / 100, max_loss=maxl / 100, trailing=trailing,
                    consistency=consistency, fee=float(fee), refund=refund, split=split / 100,
                    intraday=intraday, min_days=int(min_days))

# ─── Main area ─────────────────────────────────────────────

st.title("Evaluate your prop firm contract")
st.info("**Demo.** A research tool built on the author's bachelor's thesis and its follow-up analysis "
        f"([project and paper]({REPO})). It replays history with simplified rules and daily prices: results are "
        "a historical simulation, not a forecast, and not financial advice. Rules of real prop firms change "
        "often and include conditions not modelled here.", icon="🧪")
st.markdown(
    "Choose the rules of a challenge, a market and a strategy. The app replays **a challenge started "
    "on the first trading day of every month** (from 2005, or the years you choose) on real daily prices, "
    "and follows the trader through repeated attempts, fees, the funded account and the payouts. It then compares the "
    "result with investing the same money in a personal account.")

c1, c2 = st.columns(2)
instrument = c1.selectbox("2. Market", list(INSTRUMENTS), index=0)
strategy = c2.selectbox("3. Strategy", STRATEGIES, index=2,
                        help="The thesis strategies, some well-known classics, Buy & Hold, or your own "
                             "strategy or real trades from TradingView, MetaTrader or cTrader (Custom).")

params, stop, rr, long_only, swap, risk_pct, trades = (), 0.01, 3.0, False, 0.0, 1.0, ()
if strategy == CUSTOM:
    with st.container(border=True):
        st.markdown("**Test your own strategy or your real trades.** Export the list of closed trades from "
                    "your platform, on the **same market chosen here**, and upload it. The format is "
                    "recognised automatically.")
        tv, mt4, mt5, ct = st.tabs(["TradingView", "MetaTrader 4", "MetaTrader 5", "cTrader"])
        tv.markdown("Build or open a strategy in the [Pine Editor](https://www.tradingview.com/pine-editor/) "
                    "on a **daily chart** with as much history as possible. Then **Strategy Tester → "
                    "List of trades → Export** (CSV).")
        mt4.markdown("Real or demo account: **Terminal → Account History** → right click → "
                     "**Save as Detailed Report** (HTML).  \nStrategy Tester (expert advisor): **Report** "
                     "tab → right click → **Save as Report** (HTML).")
        mt5.markdown("Real or demo account: **Toolbox → History** → right click → **Report** → HTML or "
                     "Open XML (Excel).  \nStrategy Tester: **Backtest** tab → right click → "
                     "**Report** → HTML or Open XML.")
        ct.markdown("Account: **History** tab → export (CSV or Excel).  \ncBot backtest in "
                    "[cTrader Algo](https://ctrader.com/algo/): **History** tab of the backtest → export.")
        up = st.file_uploader("Trade list", type=["csv", "txt", "xlsx", "xls", "htm", "html"])
        u1, u2 = st.columns(2)
        stop = u1.number_input("Stop loss used by the strategy (% of price)", 0.1, 20.0, 1.0, 0.1,
                               help="Each trade is sized so that a move equal to this stop costs the risk "
                                    "per trade. Use the stop loss of your strategy.") / 100
        risk_pct = u2.number_input("Risk per trade (% of account)", 0.1, 5.0, 1.0, 0.25)
        st.caption("The app uses the entry and exit of each trade from your file and the daily closes of the "
                   "market chosen here for the days in between, so results are close to, not identical to, "
                   "a full backtest. Only the period covered by your trades is simulated.")
        if up is None:
            st.info("Upload a trade list to see the results.")
            st.stop()
        try:
            table = read_trades(up.getvalue(), up.name)
        except Exception as e:  # noqa: BLE001
            st.error(f"Could not read the file: {e}")
            st.stop()
        trades = as_key(table)
        st.success(f"{table.attrs['source'][0].upper() + table.attrs['source'][1:]}: {len(table)} closed trades, from "
                   f"{table['entry_date'].min():%d %b %Y} to {table['exit_date'].max():%d %b %Y} "
                   f"({(table['direction'] > 0).sum()} long, {(table['direction'] < 0).sum()} short).")
elif strategy == "Buy & Hold":
    swap = st.slider("Financing cost of the position (% a year)", 0.0, 8.0, 3.0, 0.5,
                     help="Holding a leveraged CFD position has a daily cost (swap).")
else:
    func, defaults, can_short = CATALOGUE[strategy]
    with st.expander("Strategy settings", expanded=False):
        cols = st.columns(max(len(defaults), 1))
        values = {}
        for col, (k, v) in zip(cols, defaults.items()):
            values[k] = col.number_input(k.capitalize(), value=v, step=1 if isinstance(v, int) else 0.5,
                                         key=f"{strategy}{k}")
        params = tuple(sorted(values.items()))
        s1, s2, s3, s4 = st.columns(4)
        stop = s1.number_input("Stop loss (% of price)", 0.1, 10.0, 1.0, 0.1) / 100
        rr = s2.number_input("Take profit / stop loss", 0.5, 10.0, 3.0, 0.5,
                             help="3 means the take profit is three times the stop loss (1:3, as in the thesis).")
        long_only = s3.checkbox("Long only", value=not can_short, disabled=not can_short)
        risk_pct = s4.number_input("Risk per trade (% of account)", 0.1, 5.0, 1.0, 0.25,
                                   help="The position is sized so that a stop loss costs this share of the account.")

with st.expander("Time horizon and trader assumptions"):
    h1, h2 = st.columns([2, 1])
    years = h1.slider("Years in which the challenges start", 2005, 2026, (2005, 2026))
    challenge_m = h2.number_input("Months to complete a challenge", 3, 60, 24)
    a1, a2, a3 = st.columns(3)
    attempts = a1.number_input("Maximum attempts", 1, 10, 5)
    months = a2.number_input("Months available for the attempts", 3, 120, 36)
    funded_m = a3.number_input("Months on the funded account", 1, 60, 12)
    st.caption("A new trader starts on the first trading day of every month in the chosen years, as long as "
               "the whole path (attempts + funded months) ends before the data do (May 2026). A challenge "
               "that reaches neither the target nor the loss limit in time counts as not concluded, and the "
               "trader starts a new one.")

trader = Trader(risk=account * risk_pct / 100, max_attempts=int(attempts), attempt_months=int(months),
                challenge_months=int(challenge_m), funded_months=int(funded_m), swap=swap / 100,
                first_year=years[0], last_year=years[1])
strat = Strategy(strategy, params, stop, rr, long_only, trades)

res = run(instrument, strat, contract, trader)
if res is None:
    st.warning("No trader fits in these years with this horizon: start earlier or shorten the months"
               + (" (with Custom, only the period covered by your trades counts: export more history)."
                  if strategy == CUSTOM else "."))
    st.stop()
df = res["paths"]

# ─── Results ───────────────────────────────────────────────

st.subheader(f"{strategy} on {instrument}: {len(df)} traders, one starting every month "
             f"from {df['start'].iloc[0]:%b %Y} to {df['start'].iloc[-1]:%b %Y}")

# The finding in plain words, before the numbers
yearly = df.assign(year=df["start"].dt.year).groupby("year")["net"].mean()
lines = [f"**{res['losing']:.0%} of traders lose money** with this contract"
         + (", mostly the fees of challenges they never passed." if res["funded_any"] < 0.5 and res["losing"] >= 0.5
            else ".")]
if res["mean_net"] > 0 > res["median_net"]:
    lines.append(f"The average result is positive ({money(res['mean_net'])}) only because a few traders win big: "
                 f"the typical trader (median) ends at {money(res['median_net'])}.")
else:
    lines.append(f"Average result {money(res['mean_net'])}, typical trader (median) {money(res['median_net'])}.")
if len(yearly) >= 3 and yearly.max() - yearly.min() > 500:
    lines.append(f"Timing decides a lot: traders who started in {yearly.idxmax()} averaged {money(yearly.max())}, "
                 f"those who started in {yearly.idxmin()} {money(yearly.min())}.")
lines.append(f"Trading the same strategy on a personal account with the money spent on fees would have done "
             f"better in {1 - res['prop_better']:.0%} of cases.")
b = res["blocks"]
if len(b) >= 2 and b["losing"].max() - b["losing"].min() >= 0.05:
    lo, hi = b["losing"].idxmin(), b["losing"].idxmax()
    lines.insert(1, f"How uncertain this is: depending on the period, between {b.loc[lo, 'losing']:.0%} "
                    f"(traders starting {b.loc[lo, 'first']:%Y}–{b.loc[lo, 'last']:%Y}) and {b.loc[hi, 'losing']:.0%} "
                    f"({b.loc[hi, 'first']:%Y}–{b.loc[hi, 'last']:%Y}) lose money. Challenges started in "
                    "nearby months overlap, so the traders are not independent cases.")
(st.error if res["losing"] >= 0.5 else st.warning if res["losing"] >= 0.25 else st.success)("  \n".join(lines))

m1, m2, m3, m4 = st.columns(4)
m1.metric(f"One challenge: funded in {challenge_m} months", f"{res['funded_first']:.0%}",
          help="Share of challenges started in a given month that pass every phase in time.")
m2.metric("Traders who lose money", f"{res['losing']:.0%}",
          help=f"After all attempts, fees, payouts and the fee refund, over {months + funded_m} months.")
m3.metric("Average net result", money(res["mean_net"]), help=f"Median: {money(res['median_net'])}")
m4.metric(f"Personal account (${res['deposit']:,.0f})", money(res["mean_personal"]),
          help="Same strategy and period on a personal account funded with the maximum spent on fees "
               "(risk 1% per trade; Buy & Hold: the money is invested without leverage).")

st.markdown(
    f"- Expected fees to obtain one funded account: **{money(res['fees_per_funded'])}**"
    if np.isfinite(res["fees_per_funded"]) else "- No challenge reached the funded account in time.")
st.markdown(f"- Traders who reach the funded account, with up to {attempts} attempts: **{res['funded_any']:.0%}**")
if res["trades"] is not None and strategy != CUSTOM:
    st.markdown(f"- The strategy makes about **{res['trades'] / ((load(instrument)[0].index[-1] - load(instrument)[0].index[0]).days / 365.25):.0f} trades a year** on this market.")

left, right = st.columns(2)
with left:
    st.markdown("**Outcome of the challenge, by start month**")
    out = df.assign(year=df["start"].dt.year).pivot_table(
        index="year", columns="challenge", values="net", aggfunc="count", fill_value=0)
    out = out.reindex(columns=["funded", "failed", "not concluded"], fill_value=0)
    st.bar_chart(out, color=["#2ca02c", "#d62728", "#bbbbbb"], height=320)
with right:
    st.markdown(f"**Net result of each trader after {months + funded_m} months ($)**")
    chart = df.set_index("start")[["net", "personal"]].rename(
        columns={"net": "Prop firm", "personal": "Personal account"})
    st.line_chart(chart, color=["#1f77b4", "#ff7f0e"], height=320)

with st.expander("All the paths"):
    show = df.assign(start=df["start"].dt.strftime("%Y-%m"))[
        ["start", "challenge", "attempts", "fees", "received", "net", "personal"]]
    st.dataframe(show.rename(columns={"challenge": "first challenge", "received": "payouts"}),
                 hide_index=True, width="stretch")

st.divider()
st.caption(
    "**This is a historical simulation, not a forecast, and not financial advice.** Results describe how "
    "often a challenge would have succeeded in the past with these rules; challenges started in nearby "
    "months share most of their prices, so the percentages are not precise probabilities. Rules are "
    "checked on daily closing prices; transaction costs are estimated; a trade already open on the start "
    "day is kept, so numbers may differ slightly from the paper. Prices: Yahoo Finance (gold: GC=F future). "
    f"Method and code: [GitHub repository]({REPO}).")
