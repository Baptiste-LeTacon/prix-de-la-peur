"""Second study: a better hedge and a real margin account. See docs/PROTOCOLE_2.md.

python studies/run_margin.py            every ticker
python studies/run_margin.py SPY        only the trades of one ticker (parallel runs)
python studies/run_margin.py --summary  only the statistics, from saved trades
"""

from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd
from run import END, RESULTS, SPLIT, START, TICKERS
from scipy import stats as st

from prix_de_la_peur import account, calendars, data, hedge, stats, tilt
from prix_de_la_peur.book import Library

SIZES = (1, 2, 3, 5, 8, 10, 15, 20)
POSITIONS = {"straddle": hedge.straddle, "protected": hedge.protected_straddle}
FIRST = pd.Timestamp("2009-01-01")


def ticker_study(ticker: str) -> None:
    prices, quotes = data.yahoo(ticker), data.options(ticker)
    library = Library(quotes, prices, data.short_rate())
    first, last = quotes["date"].min(), quotes["date"].max()
    cycle = calendars.monthly_cycle(prices.index[prices.index <= last], START, END)
    moments = tilt.daily_moments(library)
    rows, paths, fitted = [], [], []
    for entry, expiry in cycle:
        if entry < first:
            continue
        book = library.get(expiry)
        row = None if book is None else book.row(entry)
        if row is None:
            continue
        rules = {"black": None, "slope": tilt.smile_slope}
        coefficients = tilt.fit(moments, entry)
        if coefficients is not None:
            rules["minimum"] = tilt.minimum_variance(coefficients)
            fitted.append([entry, *coefficients])
        for name, choose in POSITIONS.items():
            legs = choose(book, row)
            if legs is None:
                continue
            for rule, reaction in rules.items():
                trade = hedge.run(book, row, legs, prices, tilt=reaction)
                share = trade.daily / trade.spot
                key = {"position": name, "hedge": rule, "entry": entry}
                rows.append(
                    key
                    | {
                        "expiry": expiry,
                        "net": trade.net / trade.spot * 100,
                        "squares": float((share**2).sum() * 1e4),
                    }
                )
                if ticker == "SPY" and rule != "slope":
                    table = (trade.margin / trade.spot).reindex([entry, *share.index])
                    table["gain"] = np.r_[0.0, share.cumsum()]
                    paths.append(table.assign(**key).rename_axis("day").reset_index())
    pd.DataFrame(rows).to_csv(RESULTS / f"hedges_{ticker}.csv.gz", index=False, float_format="%.6g")
    pd.DataFrame(fitted, columns=["entry", "a", "b", "c"]).to_csv(
        RESULTS / f"reaction_{ticker}.csv", index=False, float_format="%.5g"
    )
    if paths:
        pd.concat(paths).to_csv(RESULTS / "account_SPY.csv.gz", index=False, float_format="%.6g")
    print(ticker, len(rows), "trades")


def market_return(entries: pd.DatetimeIndex, expiries: pd.Series, ticker: str) -> pd.Series:
    """Return of the underlying over each trade, above the risk-free rate, in %."""
    prices = data.yahoo(ticker)
    total = np.exp(data.log_returns(prices).cumsum())
    rate = data.short_rate().reindex(prices.index).ffill()
    gain = total.loc[expiries].to_numpy() / total.loc[entries].to_numpy() - 1
    days = np.asarray((pd.DatetimeIndex(expiries) - entries).days)
    return pd.Series((gain - rate.loc[entries].to_numpy() * days / 365) * 100, index=entries)


def compare(trades: pd.DataFrame, ticker: str, position: str, rule: str, since=None) -> dict:
    """One improved hedge against Black's, on the months that both cover."""
    chosen = trades[trades["position"] == position]
    old = chosen[chosen["hedge"] == "black"].set_index("entry")
    new = chosen[chosen["hedge"] == rule].set_index("entry")
    if since is not None:
        new = new[new.index >= since]
    old = old.loc[new.index]
    market = market_return(new.index, new["expiry"], ticker)
    x = {"market": market.to_numpy()}
    slopes = {
        name: stats.regression(table["net"], x)["coefficients"]
        for name, table in (("black", old), (rule, new))
    }
    # Positive when the new hedge is less exposed, whatever the sign of the old exposure.
    sign = np.sign(slopes["black"]["market"]["value"])
    moved = stats.regression(sign * (old["net"] - new["net"]), x)["coefficients"]["market"]
    return {
        "months": len(new),
        "risk_removed": 1 - new["squares"].sum() / old["squares"].sum(),
        "risk_test": stats.mean(old["squares"] - new["squares"]).as_dict(),
        "exposure": {k: v["market"] for k, v in slopes.items()},
        "exposure_test": moved,
        "alpha": {k: v["alpha"] for k, v in slopes.items()},
        "gain_black": stats.mean(old["net"]).as_dict(),
        "gain": stats.mean(new["net"]).as_dict(),
        "halves": {
            "to_2016": stats.mean(new["net"][new.index < SPLIT]).as_dict(),
            "from_2017": stats.mean(new["net"][new.index >= SPLIT]).as_dict(),
        },
        "sd": {"black": float(old["net"].std()), rule: float(new["net"].std())},
        "worst": {"black": float(old["net"].min()), rule: float(new["net"].min())},
    }


def two_sided(t: float, n: int) -> float:
    return float(2 * st.t.sf(abs(t), n - 2))


def forced_sales(sales: pd.DataFrame) -> dict:
    """Did the broker's sale cost money, compared with waiting for the expiry?"""
    if sales.empty:
        return {}
    saved = (sales["closed_at"] - sales["if_held"]) * 100
    return {"mean_effect": float(saved.mean()), "helped": float((saved > 0).mean())}


def accounts() -> dict:
    paths = pd.read_csv(RESULTS / "account_SPY.csv.gz", parse_dates=["day", "entry"])
    result, sales = {}, []
    for (position, rule), group in paths.groupby(["position", "hedge"]):
        trades = [t.set_index("day") for _, t in group.groupby("entry")]
        block = {"entry_need": {}, "sizes": []}
        for name in hedge.SHOCKS:
            need = pd.Series([t[name].iloc[0] for t in trades])
            block["entry_need"][name] = {
                "median": float(need.median()),
                "largest_size": float((1 / (account.ENTRY_BUFFER * need)).median()),
                "smallest_size": float((1 / (account.ENTRY_BUFFER * need)).min()),
            }
        for size in SIZES:
            line = {"size": size}
            for name in (None, *hedge.SHOCKS):
                outcome = account.run(trades, size, name)
                effect = forced_sales(outcome.closed)
                line[name or "ignored"] = outcome.as_dict() | effect
                if effect:
                    key = {"position": position, "hedge": rule, "size": size, "rule": name}
                    sales.append(outcome.closed.assign(**key))
            block["sizes"].append(line)
        result[f"{position}_{rule}"] = block
    pd.concat(sales).to_csv(RESULTS / "forced_sales.csv.gz", index=False, float_format="%.6g")
    return result


def summary() -> None:
    out: dict = {"hedge": {}, "reaction": {}}
    for ticker in TICKERS:
        trades = pd.read_csv(RESULTS / f"hedges_{ticker}.csv.gz", parse_dates=["entry", "expiry"])
        out["hedge"][ticker] = {
            position: {
                "minimum": compare(trades, ticker, position, "minimum", FIRST),
                "slope": compare(trades, ticker, position, "slope"),
            }
            for position in POSITIONS
        }
        fitted = pd.read_csv(RESULTS / f"reaction_{ticker}.csv")
        middle = fitted["a"] + fitted["b"] / 2 + fitted["c"] / 4
        out["reaction"][ticker] = {
            "median": float(middle.median()),
            "low": float(middle.min()),
            "high": float(middle.max()),
        }
    main_case = out["hedge"]["SPY"]["straddle"]["minimum"]
    p_values = {
        "less_risk": main_case["risk_test"]["p"],
        "less_market": two_sided(main_case["exposure_test"]["t"], main_case["months"]),
        "gain_stays": main_case["gain"]["p"],
    }
    out["holm"] = stats.holm(p_values)
    out["account"] = accounts()
    (RESULTS / "margin.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out["holm"]))


def main() -> None:
    wanted = sys.argv[1:]
    if wanted != ["--summary"]:
        for ticker in wanted or TICKERS:
            ticker_study(ticker)
    if not wanted or wanted == ["--summary"]:
        summary()


if __name__ == "__main__":
    main()
