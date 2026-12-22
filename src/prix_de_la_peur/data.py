"""Read the raw data: option quotes, daily prices, volatility indices and interest rates.

Raw option quotes are never copied into this repository. `fetch_options` clones the public
mirror; everything else comes from Yahoo Finance and is cached on disk.
"""

from __future__ import annotations

import json
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "raw"
CACHE = ROOT / "cache"
OPTIONS_MIRROR = "https://github.com/anahatsingh-ui/options-dataset-hist"
MAX_DAYS = 100
YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/"


def fetch_options() -> Path:
    """Folder of the option dataset (1.6 GB), cloned once."""
    folder = RAW / "options"
    if not folder.exists():
        subprocess.run(["git", "clone", "--depth", "1", OPTIONS_MIRROR, str(folder)], check=True)
    return folder


def options(ticker: str) -> pd.DataFrame:
    """Every quote up to 100 days from expiry: date, expiry, strike, is_call, bid, ask."""
    path = CACHE / f"options_{ticker}.parquet"
    if not path.exists():
        CACHE.mkdir(exist_ok=True)
        source = fetch_options() / ticker.lower() / "options_*.parquet"
        duckdb.sql(
            f"""
            copy (
              select date::date as date, expiration::date as expiry, strike,
                     type = 'call' as is_call, max(bid) as bid, max(ask) as ask,
                     max(implied_volatility) as file_vol, max(delta) as file_delta
              from '{source}'
              where expiration::date - date::date between 0 and {MAX_DAYS}
              group by all order by expiry, date, strike, is_call
            ) to '{path}' (format parquet)
            """
        )
    frame = pd.read_parquet(path)
    for column in ("date", "expiry"):
        frame[column] = frame[column].astype("datetime64[ns]")
    return frame


def yahoo(symbol: str) -> pd.DataFrame:
    """Daily open, high, low, close, adjusted close and cash dividend."""
    path = CACHE / f"yahoo_{symbol.strip('^')}.parquet"
    if not path.exists():
        CACHE.mkdir(exist_ok=True)
        query = f"?period1=-2208988800&period2={int(time.time())}&interval=1d&events=div"
        request = urllib.request.Request(
            YAHOO + urllib.parse.quote(symbol) + query, headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            result = json.load(response)["chart"]["result"][0]
        parse_yahoo(result).to_parquet(path)
    return pd.read_parquet(path)


def parse_yahoo(result: dict) -> pd.DataFrame:
    zone = result["meta"]["exchangeTimezoneName"]

    def days(stamps):
        index = pd.to_datetime(list(stamps), unit="s", utc=True).tz_convert(zone)
        return index.normalize().tz_localize(None).astype("datetime64[ns]")

    quote = result["indicators"]["quote"][0]
    index = days(result["timestamp"])
    frame = pd.DataFrame({k: quote[k] for k in ("open", "high", "low", "close")}, index=index)
    adjusted = result["indicators"].get("adjclose", [{"adjclose": quote["close"]}])
    frame["adjusted"] = adjusted[0]["adjclose"]
    frame["dividend"] = 0.0
    paid = result.get("events", {}).get("dividends", {}).values()
    if paid:
        cash = pd.Series([d["amount"] for d in paid], index=days(d["date"] for d in paid))
        frame["dividend"] = cash.groupby(level=0).sum().reindex(index).fillna(0.0)
    frame = frame.astype(float)
    return frame[~frame.index.duplicated(keep="last")].dropna(subset=["close"]).sort_index()


def log_returns(prices: pd.DataFrame) -> pd.Series:
    """Close-to-close log return with the dividend added back on the day it is detached."""
    return np.log((prices["close"] + prices["dividend"]) / prices["close"].shift())


def short_rate() -> pd.Series:
    """Three-month Treasury bill yield, continuously compounded."""
    discount = yahoo("^IRX")["close"] / 100
    return -np.log(1 - discount * 91 / 360) * 365 / 91
