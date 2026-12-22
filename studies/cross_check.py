"""Recompute every monthly gain a second way, without the project's own engine.

Raw quotes, textbook Black-Scholes on the spot, one root search per day. Only the trade
dates are shared with the study. The two lists of gains should agree closely, not exactly:
this version ignores share costs, commissions and interest.

python studies/cross_check.py
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "raw" / "options" / "spy"


def value(spot, strike, years, vol, call):
    d1 = (np.log(spot / strike) + vol**2 * years / 2) / (vol * np.sqrt(years))
    d2 = d1 - vol * np.sqrt(years)
    if call:
        return spot * norm.cdf(d1) - strike * norm.cdf(d2)
    return strike * norm.cdf(-d2) - spot * norm.cdf(-d1)


def main() -> None:
    dates = ["entry", "expiry"]
    trades = pd.read_csv(ROOT / "studies/results/trades_SPY.csv.gz", parse_dates=dates)
    trades = trades[trades["name"] == "straddle"]
    prices = duckdb.sql(
        f"select date, close, dividend_amount from '{SOURCE}/underlying_prices.parquet'"
    ).df()
    prices = prices.set_index(pd.to_datetime(prices["date"])).sort_index()
    base = duckdb.connect()
    base.register("t", trades[dates])
    quotes = base.sql(
        f"""
        select o.date::timestamp as day, t.entry, strike, type, bid, ask
        from '{SOURCE}/options_*.parquet' o
        join (select entry, expiry, expiry::date + shift as listed
              from t, (values (0), (1), (2)) later(shift)) t  -- Saturday listings
          on o.expiration = t.listed::varchar
        where o.date::date between t.entry and t.expiry and bid > 0
        """
    ).df()
    groups = dict(list(quotes.groupby("entry")))
    second, first = [], []
    for trade in trades.itertuples():
        rows = groups[trade.entry]
        start = rows[rows["day"] == trade.entry]
        bids = start.pivot_table(index="strike", columns="type", values="bid").dropna()
        if bids.empty:
            continue
        path = prices.loc[trade.entry : trade.expiry]
        spot = path["close"].to_numpy()
        strike = min(bids.index, key=lambda k: abs(k - spot[0] * 1.001))
        rows = rows[rows["strike"] == strike].assign(mid=lambda q: (q["bid"] + q["ask"]) / 2)
        mid = rows.pivot_table(index="day", columns="type", values="mid")
        gain, vol = bids.loc[strike].sum() - abs(spot[-1] - strike), 0.2
        for i, day in enumerate(path.index[:-1]):
            years = (trade.expiry - day).days / 365
            call = strike >= spot[i]
            quote = mid["call" if call else "put"].get(day, np.nan)
            try:
                vol = brentq(lambda v: value(spot[i], strike, years, v, call) - quote, 0.01, 5)  # noqa: B023
            except ValueError:
                pass  # no usable quote: keep yesterday's volatility
            d1 = (np.log(spot[i] / strike) + vol**2 * years / 2) / (vol * np.sqrt(years))
            dividend = path["dividend_amount"].iloc[i + 1]
            gain += (2 * norm.cdf(d1) - 1) * (spot[i + 1] - spot[i] + dividend)
        second.append(gain / spot[0] * 100)
        first.append(trade.net / trade.spot * 100)
    print(f"{len(first)} trades, correlation {np.corrcoef(first, second)[0, 1]:.3f}")
    print(f"mean gain {np.mean(first):.3f} % in the study, {np.mean(second):.3f} % here")


if __name__ == "__main__":
    main()
