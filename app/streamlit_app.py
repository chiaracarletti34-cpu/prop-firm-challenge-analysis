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

# Streamlit reloads this page when it changes, but not the engine in src/. Reload the engine
# modules whose file changed since they were loaded, so an update never needs a restart.
import importlib  # noqa: E402

_ENGINE = ["src.custom_strategy", "src.more_strategies", "src.contract_evaluator", "src.ctrader_challenges"]
_changed = False
for _name in _ENGINE:                      # in dependency order: reload what depends on a reloaded module too
    _mod = sys.modules.get(_name)
    if _mod is None:
        continue
    _mt = Path(_mod.__file__).stat().st_mtime
    if _changed or getattr(_mod, "_loaded_mtime", None) != _mt:
        _mod = importlib.reload(_mod)
        _changed = True
    _mod._loaded_mtime = _mt
if _changed:
    st.cache_data.clear()
    st.cache_resource.clear()

from src.contract_evaluator import (CUSTOM, STRATEGIES, TEMPLATES, Contract, Strategy,  # noqa: E402
                                    Trader, evaluate, instrument_data)
from src.ctrader_challenges import load as load_ctrader, to_contract  # noqa: E402
from src.custom_strategy import as_key, read_trades  # noqa: E402
from src.more_strategies import CATALOGUE  # noqa: E402
from src.phase11_instruments import INSTRUMENTS  # noqa: E402

for _name in _ENGINE:                      # remember the version just imported
    _m = sys.modules[_name]
    if not hasattr(_m, "_loaded_mtime"):
        _m._loaded_mtime = Path(_m.__file__).stat().st_mtime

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

st.title("Evaluate your prop firm contract :gray-badge[Demo]")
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

st.subheader(f"{strategy} on {instrument}")
st.caption(f"{len(df)} traders, one starting every month from {df['start'].iloc[0]:%b %Y} to "
           f"{df['start'].iloc[-1]:%b %Y}. Hover on ? for details.")

yearly = df.assign(year=df["start"].dt.year).groupby("year")["net"].mean()
blocks = res["blocks"]

roi = df["net"] / df["fees"].where(df["fees"] > 0)
worst10 = df["net"].quantile(0.10)
period = ""
if len(blocks) >= 2:
    lo, hi = blocks["losing"].idxmin(), blocks["losing"].idxmax()
    period = (f" By period: from {blocks.loc[lo, 'losing']:.0%} ({blocks.loc[lo, 'first']:%Y}–{blocks.loc[lo, 'last']:%Y}) "
              f"to {blocks.loc[hi, 'losing']:.0%} ({blocks.loc[hi, 'first']:%Y}–{blocks.loc[hi, 'last']:%Y}).")
best = (f" Best start year {yearly.idxmax()} ({money(yearly.max())} on average), worst {yearly.idxmin()} "
        f"({money(yearly.min())}).") if len(yearly) >= 3 else ""

m1, m2, m3, m4 = st.columns(4, border=True)
m1.metric("Pass the challenge", f"{res['funded_first']:.0%}",
          help=f"Share of single challenges that pass every phase within {challenge_m} months. "
               f"With up to {attempts} attempts, {res['funded_any']:.0%} of traders get a funded account.")
m2.metric("Traders who lose money", f"{res['losing']:.0%}",
          help=f"After all attempts, fees, payouts and the fee refund, over {months + funded_m} months." + period)
m3.metric("Typical result", money(res["median_net"]),
          help=f"Median trader after {months + funded_m} months. Average: {money(res['mean_net'])}." + best)
m4.metric("Worst 10% of traders", money(worst10),
          help=f"One trader in ten ends at this result or below. The most a trader can lose is the fees: "
               f"up to {money(contract.fee * trader.max_attempts)} with {trader.max_attempts} attempts.")

n1, n2, n3 = st.columns(3, border=True)
n1.metric("Cost to get funded", money(res["fees_per_funded"]) if np.isfinite(res["fees_per_funded"]) else "never",
          help="Fees paid on average for each funded account obtained.")
n2.metric("Return on fees", f"{roi.median():+.0%}" if roi.notna().any() else "–",
          help=f"Typical trader: net result divided by the fees paid (the only money the trader puts in). "
               f"Average: {roi.mean():+.0%}." if roi.notna().any() else None)
n3.metric("Better than a personal account", f"{res['prop_better']:.0%}",
          help=f"Share of traders for whom the prop firm beat trading the same strategy on a personal account "
               f"of {money(res['deposit'])} (the most spent on fees; risk 1% per trade; Buy & Hold without "
               f"leverage). Personal account, average: {money(res['mean_personal'])}.")

with st.expander("More statistics"):
    tdays = lambda x: f"{x:.0f} trading days (about {x / 21:.0f} months)" if pd.notna(x) else "–"
    won, lost = df[df["challenge"] == "funded"], df[df["challenge"] == "failed"]
    rows = [
        ("Single challenge", "Passed", f"{res['funded_first']:.0%}"),
        ("", "Failed (loss limit hit)", f"{res['failed_first']:.0%}"),
        ("", f"Not concluded in {challenge_m} months", f"{res['open_first']:.0%}"),
        ("", "Time to pass (median)", tdays(won["days"].median())),
        ("", "Fastest 25% of passes: within", tdays(won["days"].quantile(0.25)) if len(won) else "–"),
        ("", "Time to fail (median)", tdays(lost["days"].median())),
        ("", "Deepest drawdown (median)", f"{df['drawdown'].median():.1%} of the account"),
        ("", "Deepest drawdown (worst case)", f"{df['drawdown'].min():.1%} of the account"),
        ("Trader, all attempts", f"Gets a funded account (up to {attempts} attempts)", f"{res['funded_any']:.0%}"),
        ("", "Attempts used (average)", f"{df['attempts'].mean():.1f}"),
        ("", "Fees paid (average)", money(df["fees"].mean())),
        ("", "Average result", money(res["mean_net"])),
        ("", "Best 10% of traders", f"{money(df['net'].quantile(0.9))} or more"),
        ("", "Most a trader can lose", f"{money(contract.fee * trader.max_attempts)} (fees of {trader.max_attempts} attempts)"),
        ("", "Personal account (average)", money(res["mean_personal"])),
    ]
    if len(blocks) >= 2:
        for n, (_, r) in enumerate(blocks.iterrows()):
            rows.append(("By period" if n == 0 else "", f"Traders losing money, start {r['first']:%Y}–{r['last']:%Y}", f"{r['losing']:.0%}"))
    if len(yearly) >= 3:
        rows.append(("", "Best start year", f"{yearly.idxmax()} ({money(yearly.max())} on average)"))
        rows.append(("", "Worst start year", f"{yearly.idxmin()} ({money(yearly.min())} on average)"))
    if res["trades"] is not None and strategy != CUSTOM:
        span = (load(instrument)[0].index[-1] - load(instrument)[0].index[0]).days / 365.25
        rows.append(("Strategy", "Trades per year on this market", f"{res['trades'] / span:.0f}"))
    st.dataframe(pd.DataFrame(rows, columns=["", "Statistic", "Value"]), hide_index=True, width="stretch")
    st.caption("Drawdown: the lowest point of the account during the challenge, from its starting value. "
               "Challenges started in nearby months overlap, so the traders are not independent cases.")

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
