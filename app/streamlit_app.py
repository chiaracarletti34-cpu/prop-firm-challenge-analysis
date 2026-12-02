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


# ─── One page: the contract, then market and strategy ─────────

st.title("Evaluate your prop firm contract :gray-badge[Demo]")
st.markdown(
    "Choose the rules of a challenge, a market and a strategy. The app replays **a challenge started "
    "on the first trading day of every month** (from 2005, or the years you choose) on real daily prices, "
    "and follows the trader through repeated attempts, fees, the funded account and the payouts. It then compares the "
    "result with investing the same money in a personal account.")

st.subheader("The challenge")
with st.container(border=True):
    r1, r2 = st.columns([1, 2])
    source = r1.radio("Rules from", ["Templates", "cTrader prop firms"],
                      help="Templates: the four designs of the paper. cTrader prop firms: the challenges "
                           "listed on ctrader.com/prop-challenges.")
    note = None
    if source == "cTrader prop firms":
        ctr, when = ctrader_list()
        f1, f2, f3 = r2.columns(3)
        firms = sorted(ctr["firm"].unique())
        firm = f1.selectbox("Prop firm", firms, index=firms.index("FTMO") if "FTMO" in firms else 0)
        sub = ctr[ctr["firm"] == firm]
        program = f2.selectbox("Program", sorted(sub["program"].unique()))
        sub = sub[sub["program"] == program]
        sizes = sorted(sub["account"].unique())
        size = f3.selectbox("Account size", sizes, index=len(sizes) // 2, format_func=lambda x: f"${x:,.0f}")
        row = sub[sub["account"] == size].iloc[0]
        base = to_contract(row)
        key = f"ct{firm}{program}{size}"
        price = f"${row['price']:,.0f}" + (f" (promo ${row['promo_price']:,.0f})"
                                             if pd.notna(row["promo_price"]) and row["promo_price"] > 0 else "")
        r2.caption(f"cTrader list ({'live' if when == 'live' else 'saved on ' + when}): {row['steps']}, price {price}. "
                   "Trailing loss, best-day rule and fee refund are not in the list: check them on the firm's "
                   "site and set them in Other rules.")
    else:
        template = r2.selectbox("Start from", list(TEMPLATES) + ["Custom"], index=0,
                                help="Rule templates used in the paper. Pick one and edit any field.")
        base = TEMPLATES.get(template, Contract())
        key = template  # fields reset when the template changes

    a1, a2, a3, a4 = st.columns(4)
    account = a1.number_input("Account size ($)", 500, 2_000_000, int(base.account), 500, key=f"acc{key}")
    phases = a2.selectbox("Phases", [0, 1, 2, 3], index=min(len(base.targets), 3), key=f"ph{key}",
                          help="0 = instant funding: the funded account starts right after paying the fee.")
    fee = a3.number_input("Fee ($)", 0, 30_000, int(round(base.fee)), 10, key=f"fee{key}")
    split = a4.number_input("Profit split to the trader (%)", 50, 100, int(round(base.split * 100)), 5, key=f"sp{key}")

    cols = st.columns(max(phases, 1) + 2)
    targets = []
    for k in range(phases):
        default = base.targets[k] if k < len(base.targets) else 0.05
        targets.append(cols[k].number_input(f"Target, phase {k + 1} (%)", 0.5, 30.0, default * 100, 0.5,
                                            key=f"t{k}{key}") / 100)
    if phases == 0:
        cols[0].markdown("**Instant funding**  \nno target to reach")
    daily = cols[-2].number_input("Max daily loss (%)", 0.0, 20.0, base.daily_loss * 100, 0.5, key=f"dl{key}",
                                  help="0 = no daily loss limit.")
    maxl = cols[-1].number_input("Max loss (%)", 0.5, 30.0, base.max_loss * 100, 0.5, key=f"ml{key}")

    with st.expander("Other rules"):
        o1, o2 = st.columns(2)
        trailing = o1.checkbox("Trailing maximum loss (end of day)", base.trailing, key=f"tr{key}",
                               help="The loss limit rises with the highest end-of-day balance and never falls.")
        consistency = o1.checkbox("Best-day rule (best day ≤ 50% of profit)", base.consistency, key=f"co{key}",
                                  help="To pass, the best single day must not exceed half of the total profit.")
        refund = o1.checkbox("Fee refunded with the first payout", base.refund, key=f"rf{key}")
        intraday = o2.checkbox("Check the loss limits during the day", True, key=f"in{key}",
                               help="Prop firms check the loss limits in real time. With this on, every open "
                                    "position is also marked at the worst price of the day (daily low for a long, "
                                    "high for a short, never beyond its stop loss). With it off, only the "
                                    "end-of-day balance is checked, as in the paper: results are more optimistic.")
        min_days = o2.number_input("Minimum trading days per phase", 0, 60, int(base.min_days), 1, key=f"md{key}",
                                   help="A phase cannot be passed before this many trading days, even if the "
                                        "target is reached (0 = no minimum).")

contract = Contract(account=float(account), targets=tuple(targets),
                    daily_loss=daily / 100, max_loss=maxl / 100, trailing=trailing,
                    consistency=consistency, fee=float(fee), refund=refund, split=split / 100,
                    intraday=intraday, min_days=int(min_days))

st.subheader("Market and strategy")
c1, c2 = st.columns(2)
instrument = c1.selectbox("Market", list(INSTRUMENTS), index=0)
strategy = c2.selectbox("Strategy", STRATEGIES, index=STRATEGIES.index("Buy the Dip"),
                        help="Well-known strategies (their settings can be changed below), Buy & Hold, or your own "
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

import altair as alt  # noqa: E402

st.subheader(f"{strategy} on {instrument}")
st.caption(f"{len(df)} traders, one starting every month from {df['start'].iloc[0]:%b %Y} to "
           f"{df['start'].iloc[-1]:%b %Y}, each followed for {months + funded_m} months. "
           "Hover on ? for how each number is computed.")

won = df[df["challenge"] == "funded"]
roi = df["net"] / df["fees"].where(df["fees"] > 0)
yearly = df.assign(year=df["start"].dt.year).groupby("year")["net"].mean()
blocks = res["blocks"]
total_months = months + funded_m
max_loss = contract.fee * trader.max_attempts

# Four questions a trader asks, two numbers each
q1, q2, q3, q4 = st.columns(4, border=True)
with q1:
    st.markdown("**Will I pass?**")
    st.metric("Pass a challenge", f"{res['funded_first']:.0%}",
              help=f"Share of single challenges that pass every phase within {challenge_m} months. "
                   f"With up to {attempts} attempts, {res['funded_any']:.0%} of traders get a funded account.")
    st.metric("Time to pass", f"{won['days'].median() / 21:.0f} months" if len(won) else "–",
              help="Typical (median) time of the challenges that pass, in months of trading days.")
with q2:
    st.markdown("**Can I lose money?**")
    st.metric("Traders who lose money", f"{res['losing']:.0%}",
              help=f"Net result below zero after {total_months} months: fees of all attempts, minus payouts "
                   "and the fee refund.")
    st.metric("Most I can lose", money(-max_loss),
              help=f"With a prop firm you can only lose the fees: {attempts} attempts × {money(contract.fee)}.")
with q3:
    st.markdown("**What can I earn?**")
    st.metric("Typical result", money(res["median_net"]),
              help=f"Median trader after {total_months} months. Average: {money(res['mean_net'])}.")
    st.metric("Best 10% of traders", money(df["net"].quantile(0.9)),
              help="One trader in ten earns this much or more.")
with q4:
    st.markdown("**Is it worth it?**")
    st.metric(f"Own account ({money(res['deposit'])})", f"{'+' if res['median_personal'] > 0 else ''}{money(res['median_personal'])}",
              help=f"Typical (median) result of trading the same strategy with your own {money(res['deposit'])} "
                   "(the most spent on fees; risk 1% per trade; Buy & Hold without leverage), "
                   f"over the same {total_months} months. Average: {money(res['mean_personal'])}.")
    st.metric("Prop firm does better", f"{res['prop_better']:.0%}",
              help="Share of traders who end with more money using the prop firm than using their own account.")

# ─── One chart: each trader's result, with the market on the same dates ─────
prices = load(instrument)[0]["close"]
first_day = df["start"].iloc[0]
px = prices.loc[first_day:]
mret = (px / px.iloc[0] - 1).reindex(df["start"], method="ffill").values
mdd = (px / px.cummax() - 1).reindex(df["start"], method="ffill").values
plot = pd.DataFrame({"start": df["start"], "With the prop firm": df["net"], "With my own money": df["personal"],
                     "market_return": mret, "market_dd": mdd})
long = plot.melt(id_vars=["start", "market_return", "market_dd"], var_name="Trader", value_name="result")
hover = alt.selection_point(fields=["start"], nearest=True, on="pointerover", empty=False)
base = alt.Chart(long).encode(x=alt.X("start:T", title="Start month"))
lines = base.mark_line(strokeWidth=2.5).encode(
    y=alt.Y("result:Q", title="$"),
    color=alt.Color("Trader:N", scale=alt.Scale(domain=["With the prop firm", "With my own money"],
                                                 range=["#E8B64C", "#60A5FA"]),
                    legend=alt.Legend(orient="top", title=None)))
zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color="#888", strokeDash=[4, 4]).encode(y="y:Q")
wide = plot.rename(columns={"With the prop firm": "prop", "With my own money": "own"})
rule = alt.Chart(wide).mark_rule(color="#aaa").encode(
    x="start:T", opacity=alt.condition(hover, alt.value(0.7), alt.value(0)),
    tooltip=[alt.Tooltip("start:T", title="Trader starting in", format="%b %Y"),
             alt.Tooltip("prop:Q", title="Prop firm, net result", format="$,.0f"),
             alt.Tooltip("own:Q", title="Own money, net result", format="$,.0f"),
             alt.Tooltip("market_return:Q", title=f"{instrument} since {first_day:%Y}", format="+.0%"),
             alt.Tooltip("market_dd:Q", title=f"{instrument} below its peak", format=".0%")]).add_params(hover)
dots = base.mark_circle(size=70).encode(y="result:Q", color="Trader:N",
                                        opacity=alt.condition(hover, alt.value(1), alt.value(0)))
left, right = st.columns(2)
with left:
    st.markdown("**Outcome of the first challenge, by start year**")
    out = df.assign(year=df["start"].dt.year.astype(str)).pivot_table(
        index="year", columns="challenge", values="net", aggfunc="count", fill_value=0)
    out = out.reindex(columns=["funded", "failed", "not concluded"], fill_value=0).rename(
        columns={"funded": "passed", "not concluded": "out of time"})
    st.bar_chart(out, color=["#30A46C", "#E5484D", "#9aa0a6"], height=360)
with right:
    st.markdown(f"**Net result of each trader after {total_months} months**")
    st.altair_chart(alt.layer(zero, lines, dots, rule).properties(height=360), width="stretch")
st.caption(f"Hover on the right chart: result of the trader who started that month, with and without the prop firm, "
           f"and where {instrument} was: return since {first_day:%Y} and distance from its previous peak "
           "(the market risk at that moment).")

with st.expander("More details"):
    tm = lambda x: f"{x / 21:.0f} months" if pd.notna(x) else "–"
    lost_first = df[df["challenge"] == "failed"]

    st.markdown("##### 1 · The challenge")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Passed", f"{res['funded_first']:.0%}", help=f"Single challenge, all phases within {challenge_m} months.")
    c2.metric("Failed", f"{res['failed_first']:.0%}", help="A loss limit (daily or total) was hit.")
    c3.metric("Out of time", f"{res['open_first']:.0%}",
              help=f"Neither the target nor a loss limit within {challenge_m} months: the fee is lost anyway.")
    c4.metric("Attempts used, average", f"{df['attempts'].mean():.1f}", help=f"Up to {attempts} per trader.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Time to pass, typical", tm(won["days"].median()), help="Median of the challenges that pass.")
    c2.metric("Fastest 25% pass within", tm(won["days"].quantile(0.25)) if len(won) else "–")
    c3.metric("Time to fail, typical", tm(lost_first["days"].median()), help="Median of the challenges that fail.")
    c4.metric("Funded, with all attempts", f"{res['funded_any']:.0%}")

    st.markdown("##### 2 · Risk during the challenge")
    c1, c2, c3 = st.columns(3)
    c1.metric("Deepest drawdown, typical", f"{df['drawdown'].median():.1%}",
              help="Lowest point of the account during the first challenge, from its starting value (median trader).")
    c2.metric("Deepest drawdown, worst case", f"{df['drawdown'].min():.1%}",
              help="Can go beyond the loss limit when the price jumps past it on the day it is hit.")
    c3.metric("Loss limit", f"−{contract.max_loss:.0%}" + (f" · daily −{contract.daily_loss:.0%}" if contract.daily_loss else ""))
    ddh = pd.DataFrame({"dd": df["drawdown"] * 100})
    st.altair_chart(alt.Chart(ddh).mark_bar(color="#E5484D", opacity=0.8).encode(
        x=alt.X("dd:Q", bin=alt.Bin(step=1), title="Deepest drawdown during the challenge (% of the account)"),
        y=alt.Y("count():Q", title="Traders")).properties(height=200), width="stretch")

    st.markdown("##### 3 · Money")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Fees paid, average", money(df["fees"].mean()))
    c2.metric("Payouts received, average", money(df["received"].mean()),
              help="Profit share withdrawn from the funded account, over all traders (zero for those never funded).")
    c3.metric("Fees for one funded account", money(res["fees_per_funded"]) if np.isfinite(res["fees_per_funded"]) else "never")
    c4.metric("Average result", money(res["mean_net"]), help="Higher than the typical result when a few traders earn a lot.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Worst 10% of traders", money(df["net"].quantile(0.1)))
    c2.metric("Typical result", money(res["median_net"]))
    c3.metric("Best 10% of traders", money(df["net"].quantile(0.9)))
    c4.metric("Return on fees, typical", f"{roi.median():+.0%}" if roi.notna().any() else "–",
              help="Net result divided by the fees paid, the only money the trader puts in.")
    step = max(500, round((df["net"].max() - df["net"].min()) / 30 / 500) * 500)
    nh = df.assign(side=np.where(df["net"] < 0, "lose money", "make money"))
    st.altair_chart(alt.Chart(nh).mark_bar().encode(
        x=alt.X("net:Q", bin=alt.Bin(step=step), title=f"Net result after {total_months} months ($)"),
        y=alt.Y("count():Q", title="Traders"),
        color=alt.Color("side:N", scale=alt.Scale(domain=["lose money", "make money"], range=["#E5484D", "#30A46C"]),
                        legend=alt.Legend(orient="top", title=None))).properties(height=220), width="stretch")

    st.markdown("##### 4 · Timing")
    c1, c2, c3 = st.columns(3)
    if len(yearly) >= 2:
        c1.metric("Best year to start", f"{yearly.idxmax()}", help=f"Average result {money(yearly.max())}.")
        c2.metric("Worst year to start", f"{yearly.idxmin()}", help=f"Average result {money(yearly.min())}.")
    if len(blocks) >= 2:
        c3.metric("Losing traders, by 5-year period",
                  f"{blocks['losing'].min():.0%} – {blocks['losing'].max():.0%}",
                  help="Lowest and highest share across periods of five start years.")
    by_year = df.assign(year=df["start"].dt.year.astype(str)).groupby("year")["net"].apply(lambda x: (x < 0).mean())
    st.markdown("**Traders who lose money, by start year**")
    st.bar_chart(by_year.rename("losing"), color="#E5484D", height=220, y_label="share")
    if res["trades"] is not None and strategy != CUSTOM:
        span = (load(instrument)[0].index[-1] - load(instrument)[0].index[0]).days / 365.25
        st.caption(f"The strategy makes about {res['trades'] / span:.0f} trades a year on this market. "
                   "Challenges started in nearby months overlap, so the traders are not independent cases.")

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
