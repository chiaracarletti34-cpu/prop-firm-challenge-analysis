"""
custom_strategy.py — a strategy built by the user on TradingView, read from its trade list.

Accepted files (CSV, Excel or HTML), recognised automatically:
- TradingView: Strategy Tester -> List of trades -> Export;
- MetaTrader 4: account history (Detailed statement) or Strategy Tester report;
- MetaTrader 5: account history report (Positions) or Strategy Tester report (Deals);
- cTrader: History tab or backtest history, exported.
The app replays the trades under the rules of the chosen prop firm contract.

How the trades are turned into an equity curve:
- each trade risks the same amount: the position is sized so that a move equal to
  the stop loss (in % of the entry price, set by the user) costs exactly the risk;
- the result of the trade comes from its entry and exit prices, minus the same
  transaction cost used for the other strategies on that market;
- while the trade is open, its value follows the daily closes of the market chosen
  in the app (rescaled so that the entry day opens at the trade's entry price), so
  the daily and maximum loss limits are checked day by day as for the other strategies. On the exit day the
  trade closes exactly at its exit price.

A simple CSV with side, entry_date, entry_price, exit_date, exit_price also works.
"""

import io

import numpy as np
import pandas as pd


# ─── Reading the file ─────────────────────────────────────────

def _norm(c) -> str:
    return " ".join(str(c).replace("\xa0", " ").replace("/", " ").replace("_", " ").split()).lower()


def _num(x: pd.Series) -> pd.Series:
    """Numbers as written by trading platforms: '1 234.56', '1,234.56', '1234,56'."""
    t = x.astype(str).str.replace("\xa0", "").str.replace(" ", "").str.strip()
    both = t.str.contains(",") & t.str.contains(r"\.")
    t = t.where(~both, t.str.replace(",", ""))
    t = t.where(both | ~t.str.contains(","), t.str.replace(",", "."))
    return pd.to_numeric(t, errors="coerce")


def _dates(x: pd.Series) -> pd.Series:
    t = x.astype(str).str.strip().str.replace(r"^(\d{4})\.(\d{1,2})\.(\d{1,2})", r"\1-\2-\3", regex=True)
    dayfirst = t.str.contains(r"^\d{1,2}[/.]\d{1,2}[/.]\d{4}").mean() > 0.5
    t = t.str.replace(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})", r"\1/\2/\3", regex=True)
    d = pd.to_datetime(t, errors="coerce", dayfirst=dayfirst, format="mixed")
    if getattr(d.dt, "tz", None) is not None:
        d = d.dt.tz_localize(None)
    return d


def _tables(data: bytes, filename: str) -> list:
    """Every table in the file, with no header assumed (row 0 = first row of the table)."""
    name = (filename or "").lower()
    if name.endswith((".xlsx", ".xls")):
        return list(pd.read_excel(io.BytesIO(data), sheet_name=None, header=None, dtype=str).values())
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = data.decode("utf-16")
    else:
        text = data.decode("utf-8-sig", errors="replace")
    if name.endswith((".htm", ".html")) or "<table" in text[:200000].lower():
        return pd.read_html(io.StringIO(text), header=None, flavor="lxml")
    first = text.splitlines()[0] if text else ""
    sep = max([",", ";", "\t"], key=first.count)
    return [pd.read_csv(io.StringIO(text), sep=sep, header=None, dtype=str, engine="python")]


def _blocks(table: pd.DataFrame):
    """Split a table into (header, rows) blocks: a header is a row whose cells look like
    column names (a report can hold several sections, e.g. Orders, Deals, Positions)."""
    t = table.astype(str).replace({"nan": "", "None": ""})
    keys = ("time", "date", "price", "type", "direction", "side", "trade", "ticket",
            "position", "deal", "order", "symbol", "profit", "volume", "size")
    heads = [i for i in range(len(t))
             if sum(any(k in _norm(v) for k in keys) for v in t.iloc[i] if v) >= 3]
    for n, h in enumerate(heads):
        end = heads[n + 1] if n + 1 < len(heads) else len(t)
        body = t.iloc[h + 1:end]
        body = body[(body != "").sum(axis=1) >= 3]          # drop section titles and totals
        cols, seen = [], {}
        for v in t.iloc[h]:
            k = _norm(v)
            seen[k] = seen.get(k, 0) + 1
            cols.append(k if seen[k] == 1 else f"{k} {seen[k]}")
        if len(body):
            yield pd.DataFrame(body.values, columns=cols)


def _find(cols, *names):
    for name in names:
        for c in cols:
            if c == name or c.startswith(name):
                return c
    return None


def _side(x: pd.Series) -> pd.Series:
    t = x.astype(str).str.lower()
    return pd.Series(np.select([t.str.contains("buy|long"), t.str.contains("sell|short")], [1, -1], 0),
                     index=x.index)


def _from_positions(df: pd.DataFrame):
    """One row per trade: open time and price, close time and price, direction.
    MetaTrader 4 account statements, MetaTrader 5 'Positions', cTrader history, simple CSV."""
    c = list(df.columns)
    ot = _find(c, "open time", "opening time", "entry time", "entry date", "open date", "time", "date")
    ct = _find(c, "close time", "closing time", "exit time", "exit date", "close date", "time 2", "date 2")
    op = _find(c, "open price", "opening price", "entry price", "price")
    cp = _find(c, "close price", "closing price", "exit price", "price 2")
    side = _find(c, "opening direction", "direction", "side", "type", "trade type")
    if None in (ot, ct, op, cp, side) or ot == ct or op == cp:
        return None
    d = _side(df[side])
    out = pd.DataFrame({"direction": d, "entry_date": _dates(df[ot]), "entry_price": _num(df[op]),
                        "exit_date": _dates(df[ct]), "exit_price": _num(df[cp])})
    return out[d != 0]


def _from_tradingview(df: pd.DataFrame):
    c = list(df.columns)
    n, typ, date, price = _find(c, "trade #", "trade"), _find(c, "type"), _find(c, "date time", "date"), _find(c, "price")
    sig = _find(c, "signal")
    if None in (n, typ, date, price):
        return None
    t = df[typ].astype(str).str.lower()
    if not t.str.startswith(("entry", "exit")).any():
        return None
    rows = []
    for _, g in df.assign(_t=t, _d=_dates(df[date]), _p=_num(df[price])).groupby(n, sort=False):
        e, x = g[g["_t"].str.startswith("entry")], g[g["_t"].str.startswith("exit")]
        if e.empty or x.empty or (sig and str(x[sig].iloc[0]).strip().lower() == "open"):
            continue                                      # trade still open at the end of the data
        rows.append({"direction": -1 if "short" in e["_t"].iloc[0] else 1,
                     "entry_date": e["_d"].iloc[0], "entry_price": e["_p"].iloc[0],
                     "exit_date": x["_d"].iloc[0], "exit_price": x["_p"].iloc[0]})
    return pd.DataFrame(rows)


def _from_mt5_deals(df: pd.DataFrame):
    """MetaTrader 5 Strategy Tester report, 'Deals' table: one row per deal, 'in' opens
    a position and 'out' closes it (positions matched in order, per symbol)."""
    c = list(df.columns)
    time, typ, dirn, price = _find(c, "time"), _find(c, "type"), _find(c, "direction"), _find(c, "price")
    sym = _find(c, "symbol")
    if None in (time, typ, dirn, price):
        return None
    dd = df[dirn].astype(str).str.lower().str.strip()
    if not dd.isin(["in", "out", "in/out", "out by"]).any():
        return None
    syms = df[sym].astype(str) if sym else pd.Series("", index=df.index)
    open_, rows = {}, []
    for d, p, s, dr, sy in zip(_dates(df[time]), _num(df[price]), _side(df[typ]), dd, syms):
        if s == 0:
            continue                                      # balance, deposit, credit rows
        q = open_.setdefault(sy, [])
        if dr in ("out", "out by", "in/out") and q:
            e = q.pop(0)
            rows.append({"direction": e[0], "entry_date": e[1], "entry_price": e[2],
                         "exit_date": d, "exit_price": p})
        if dr in ("in", "in/out"):
            q.append((s, d, p))
    return pd.DataFrame(rows)


def _from_mt4_tester(df: pd.DataFrame):
    """MetaTrader 4 Strategy Tester 'Results': rows buy/sell open an order, rows
    s/l, t/p, close or close at stop close the same order number."""
    c = list(df.columns)
    time, typ, order, price = _find(c, "time"), _find(c, "type"), _find(c, "order"), _find(c, "price")
    if None in (time, typ, order, price):
        return None
    t = df[typ].astype(str).str.lower().str.strip()
    if not t.isin(["s/l", "t/p", "close", "close at stop"]).any():
        return None
    df = df.assign(_t=t, _d=_dates(df[time]), _p=_num(df[price]))
    rows = []
    for _, g in df.groupby(order, sort=False):
        e = g[g["_t"].isin(["buy", "sell"])]
        x = g[g["_t"].isin(["s/l", "t/p", "close", "close at stop"])]
        if len(e) and len(x):
            rows.append({"direction": 1 if e["_t"].iloc[0] == "buy" else -1,
                         "entry_date": e["_d"].iloc[0], "entry_price": e["_p"].iloc[0],
                         "exit_date": x["_d"].iloc[0], "exit_price": x["_p"].iloc[0]})
    return pd.DataFrame(rows)


PARSERS = [("TradingView trade list", _from_tradingview),
           ("MetaTrader 5 report (deals)", _from_mt5_deals),
           ("MetaTrader 4 Strategy Tester report", _from_mt4_tester),
           ("trade history (MetaTrader, cTrader or other platform)", _from_positions)]


def read_trades(data, filename: str = "trades.csv") -> pd.DataFrame:
    """Trade list from TradingView, MetaTrader 4/5 or cTrader (CSV, Excel or HTML report)
    -> one row per closed trade: direction (+1 long, -1 short), entry_date, entry_price,
    exit_date, exit_price. The attribute .attrs['source'] says which format was found."""
    if hasattr(data, "read"):
        data = data.read()
    best, source = None, None
    for table in _tables(bytes(data), filename):
        for block in _blocks(table):
            for name, parse in PARSERS:
                try:
                    out = parse(block)
                except Exception:  # noqa: BLE001 - a block in another format
                    out = None
                if out is not None and len(out) and (best is None or len(out) > len(best)):
                    best, source = out, name
                    break
    if best is None or best.empty:
        raise ValueError("No closed trades found. Upload the trade list exported from TradingView "
                         "(List of trades), MetaTrader 4/5 (account history or Strategy Tester report) "
                         "or cTrader (History).")
    out = best.dropna().copy()
    for c in ("entry_date", "exit_date"):
        out[c] = out[c].dt.normalize()
    out = out[(out["entry_price"] > 0) & (out["exit_price"] > 0) & (out["exit_date"] >= out["entry_date"])]
    out = out.sort_values("entry_date").reset_index(drop=True)
    out.attrs["source"] = source
    return out


def as_key(trades: pd.DataFrame) -> tuple:
    """Hashable version of the trades, so that results can be cached."""
    return tuple((int(r.direction), str(r.entry_date.date()), float(r.entry_price),
                  str(r.exit_date.date()), float(r.exit_price)) for r in trades.itertuples())


class CustomCurves:
    """Daily equity per $1 of risk for any start day, with the account flat at the start:
    only trades opened on or after the start day count."""

    def __init__(self, index: pd.DatetimeIndex, open_: np.ndarray, high: np.ndarray, low: np.ndarray,
                 close: np.ndarray, trades: tuple,
                 stop: float, cost_pct: float):
        self.n = len(index)
        self.parts = []                                    # (entry day, cumulative P&L from entry day on)
        for direction, ed, ep, xd, xp in trades:
            d0 = index.searchsorted(pd.Timestamp(ed))
            d1 = min(index.searchsorted(pd.Timestamp(xd)), self.n - 1)
            if d0 >= self.n:
                continue
            d1 = max(d1, d0)
            units = 1.0 / (ep * stop)                      # position size for $1 of risk
            k = ep / open_[d0]                             # market rescaled to the trade's prices
            path = direction * (close[d0:d1] * k - ep) * units
            final = direction * (xp - ep) * units - cost_pct / stop
            # worst point of each day: the day's low (long) or high (short), not beyond the stop
            sl = ep * (1 - direction * stop)
            ref = np.r_[close[d0:d1] * k, xp]
            if direction > 0:
                worst = np.maximum(low[d0:d1 + 1] * k, sl)
            else:
                worst = np.minimum(high[d0:d1 + 1] * k, sl)
            adj = np.minimum(direction * (worst - ref) * units, 0.0)
            self.parts.append((d0, d1, np.r_[path, final], adj))
        self.entries = np.array([p[0] for p in self.parts], dtype=int)
        self.first_day = int(self.entries.min()) if len(self.entries) else self.n
        self.last_day = max((p[1] for p in self.parts), default=0)
        self._cache, self._adj = {}, {}

    def fresh(self, i: int) -> np.ndarray:
        if i not in self._cache:
            out, step = np.zeros(self.n), np.zeros(self.n + 1)
            for d0, d1, vals, _ in self.parts:
                if d0 >= i:
                    out[d0:d1 + 1] += vals
                    step[d1 + 1] += vals[-1]            # the result stays after the exit
            self._cache[i] = out + np.cumsum(step[:-1])
        return self._cache[i]

    def fresh_adj(self, i: int) -> np.ndarray:
        """Worst point of each day relative to the end of the day (<= 0), same trades as fresh(i)."""
        if i not in self._adj:
            out = np.zeros(self.n)
            for d0, d1, _, adj in self.parts:
                if d0 >= i:
                    out[d0:d1 + 1] += adj
            self._adj[i] = out
        return self._adj[i]
