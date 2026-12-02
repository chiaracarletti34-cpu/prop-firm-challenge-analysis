"""
ctrader_challenges.py — the prop firm challenges listed on cTrader (ctrader.com/prop-challenges).

cTrader has no public API for this list. The page itself carries the full list
(about 700 challenges from 30+ prop firms) in the data it sends to the browser, so:
- load_live() downloads the page and reads that data (when the site is reachable);
- load_snapshot() reads the copy saved in data/ctrader/ (date in the file name),
  used when the site cannot be reached.

Each challenge gives: account size, number of phases (steps), profit target of each
phase, maximum daily loss, maximum loss, profit split, list price and promotional price.
Not in the list, so to be checked on the prop firm's site: whether the maximum loss is
trailing (assumed only when the program name says "Trailing"), best-day / consistency
rules, fee refund, minimum trading days.
"""

import json
import re
import urllib.request
from pathlib import Path

import pandas as pd

from src.contract_evaluator import Contract

URL = "https://ctrader.com/prop-challenges"
SNAPSHOT_DIR = Path(__file__).resolve().parent.parent / "data" / "ctrader"
COLUMNS = ["firm", "program", "steps", "account", "target1", "target2", "target3",
           "daily_loss", "max_loss", "split", "price", "promo_price", "min_days"]
PHASES = {"Instant": 0, "1 Step": 1, "2 Steps": 2, "3 Steps": 3}


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    for c in COLUMNS[3:]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df[df["steps"].isin(list(PHASES))].copy()
    df["firm"] = df["firm"].str.strip()
    df["program"] = df["program"].str.strip()
    return df.sort_values(["firm", "program", "account"]).reset_index(drop=True)


def load_snapshot():
    """(challenges, date of the snapshot) from the most recent file in data/ctrader/."""
    files = sorted(SNAPSHOT_DIR.glob("ctrader_prop_challenges_*.psv"))
    if not files:
        raise FileNotFoundError("No cTrader snapshot in data/ctrader/.")
    date = files[-1].stem.rsplit("_", 1)[-1]
    return _clean(pd.read_csv(files[-1], sep="|", dtype=str)), date


def load_live(timeout: float = 15.0):
    """(challenges, 'live') read from the cTrader page now."""
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0", "Accept": "text/html"})
    html = urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", errors="replace")
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise ValueError("The cTrader page has changed: challenge data not found.")
    data = json.loads(m.group(1))["props"]["pageProps"]["initialState"]["challengeList"]["data"]
    rows = [[x.get("brokerTitle"), x.get("brokerSteps"), x.get("steps"), x.get("accountSize"),
             x.get("profitTarget1"), x.get("profitTarget2"), x.get("profitTarget3"),
             x.get("dailyLossLimit"), x.get("maxLossLimit"), x.get("profitSplit"),
             x.get("price"), x.get("promoPrice"), x.get("minDays")] for x in data]
    df = _clean(pd.DataFrame(rows, columns=COLUMNS).astype(str).replace({"None": "", "nan": ""}))
    if len(df) < 50:
        raise ValueError("The cTrader page returned too few challenges.")
    return df, "live"


def load():
    """Live list if the site answers, otherwise the saved snapshot."""
    try:
        return load_live()
    except Exception:  # noqa: BLE001 - offline, blocked or page changed
        return load_snapshot()


def to_contract(row) -> Contract:
    """Contract with the rules listed on cTrader. Missing values: no daily limit
    (daily loss 0), 80% split; the fee is the promotional price when there is one."""
    n = PHASES[row["steps"]]
    targets = tuple(float(row[f"target{k}"]) / 100 for k in range(1, n + 1)
                    if pd.notna(row[f"target{k}"]) and row[f"target{k}"] > 0)
    fee = row["promo_price"] if pd.notna(row["promo_price"]) and row["promo_price"] > 0 else row["price"]
    return Contract(
        account=float(row["account"]),
        targets=targets,
        daily_loss=float(row["daily_loss"]) / 100 if pd.notna(row["daily_loss"]) else 0.0,
        max_loss=float(row["max_loss"]) / 100 if pd.notna(row["max_loss"]) else 0.10,
        trailing="trailing" in str(row["program"]).lower(),
        consistency=False,
        fee=float(fee) if pd.notna(fee) else 0.0,
        refund=False,
        split=float(row["split"]) / 100 if pd.notna(row["split"]) else 0.80,
        min_days=int(row["min_days"]) if pd.notna(row["min_days"]) else 0,
    )
