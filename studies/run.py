"""Run the whole study described in docs/PROTOCOL.md and save tables in studies/results.

python studies/run.py            every ticker, a few minutes
python studies/run.py SPY        only the option trades of one ticker (parallel runs)
python studies/run.py --summary  only the statistics, from saved trades
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from prix_de_la_peur import calendars, data, forecast, hedge, smile, stats, strip
from prix_de_la_peur.book import Library

RESULTS = Path(__file__).resolve().parent / "results"
TICKERS = {"SPY": "^VIX", "QQQ": "^VXN", "IWM": None}
START, END = "2007-12-01", "2025-12-31"
SPLIT = pd.Timestamp("2017-01-01")
LEVELS = (0.85, 0.90, 0.95, 0.98, 1.02, 1.05)
DELTAS = (0.05, 0.10, 0.25, 0.40)
RANGES = {0.05: (0.03, 0.075), 0.10: (0.05, 0.15), 0.25: (0.20, 0.30), 0.40: (0.35, 0.45)}
WEEKLY = ("week", 7, 5, 9), ("quarter", 91, 77, 100)
ELSEWHERE = {
    "S&P 500": ("^VIX", "^GSPC"),
    "Nasdaq 100": ("^VXN", "^NDX"),
    "Dow Jones": ("^VXD", "^DJI"),
    "Gold": ("^GVZ", "GLD"),
    "Oil": ("^OVX", "USO"),
    "20-year bonds": ("^VXTLT", "TLT"),
    "Apple": ("^VXAPL", "AAPL"),
    "Amazon": ("^VXAZN", "AMZN"),
    "Alphabet": ("^VXGOG", "GOOGL"),
    "Goldman Sachs": ("^VXGS", "GS"),
    "IBM": ("^VXIBM", "IBM"),
}


# ---------------------------------------------------------------- option trades


def realised_variance(returns: pd.Series, entry, expiry) -> float:
    window = returns.loc[entry:expiry].iloc[1:]
    return float((window**2).sum() / ((expiry - entry).days / 365))


def legs_for(book, row) -> dict[str, list | None]:
    result = {
        "straddle": hedge.straddle(book, row),
        "protected": hedge.protected_straddle(book, row),
    }
    for sign, side in ((-1, "put"), (1, "call")):
        for target in DELTAS:
            result[f"{side}{round(target * 100):02d}"] = hedge.single(
                book, row, sign, target, *RANGES[target]
            )
    return result


def record(trade: hedge.Trade, name: str) -> dict:
    return {
        "name": name,
        "entry": trade.entry,
        "expiry": trade.expiry,
        "spot": trade.spot,
        "vol": trade.vol,
        "premium": trade.premium,
        "vega": trade.vega,
        "gross": trade.gross,
        "net": trade.net,
        "option_cost": trade.option_cost,
        "share_cost": trade.share_cost,
    }


def one_month(library: Library, returns: pd.Series, entry, expiry):
    """Everything that is measured on one monthly option: trades, variance, probabilities."""
    book = library.get(expiry)
    row = None if book is None else book.row(entry)
    if row is None:
        return [], [], None
    prices = library.prices
    trades, daily = [], []
    for name, legs in legs_for(book, row).items():
        if legs is None:
            continue
        trade = hedge.run(book, row, legs, prices)
        trades.append(record(trade, name))
        if name in ("straddle", "protected"):
            daily.append((trade.daily / trade.spot).rename(name))
        if name == "straddle":
            trades.append(record(hedge.run(book, row, legs, prices, delay=1), "straddle_late"))
            double = dict(option_cost=2.0, share_cost=2 * hedge.SHARE_COST)
            trades.append(record(hedge.run(book, row, legs, prices, **double), "straddle_double"))
            trades.append(
                record(hedge.run(book, row, legs, prices, hedged=False), "straddle_naked")
            )
    fitted = smile.fit(book, row)
    move = prices["close"].loc[expiry] / book.forward[row]
    month = {
        "entry": entry,
        "expiry": expiry,
        "years": book.years[row],
        "implied": strip.strip_variance(book, row),
        "realised": realised_variance(returns, entry, expiry),
        "move": move,
    }
    if fitted is not None:
        parameters, error = fitted
        month["smile_error"] = error
        month["rank"] = float(smile.probability_below(parameters, move))
        for level in LEVELS:
            month[f"below_{level}"] = float(smile.probability_below(parameters, level))
    return trades, daily, month


def ladder(library: Library, sessions, name: str, target: int, low: int, high: int) -> list[dict]:
    """Straddle sold every Friday on the expiry closest to `target` days."""
    trades = []
    fridays = [s for s in sessions if s.weekday() == 4]
    for day in fridays:
        left = np.asarray((library.expiries - day).days)
        near = np.flatnonzero((left >= low) & (left <= high))
        for i in near[np.argsort(np.abs(left[near] - target), kind="stable")][:3]:
            book = library.get(library.expiries[i])
            row = book.row(day)
            legs = None if row is None else hedge.straddle(book, row)
            if legs is not None:
                trades.append(record(hedge.run(book, row, legs, library.prices), name))
                break
    return trades


def option_study(ticker: str) -> None:
    prices, rate = data.yahoo(ticker), data.short_rate()
    quotes = data.options(ticker)
    library = Library(quotes, prices, rate)
    sessions = pd.DatetimeIndex(quotes["date"].unique()).sort_values()
    sessions = sessions[sessions.isin(prices.index)]
    returns = data.log_returns(prices)
    cycle = calendars.monthly_cycle(prices.index[prices.index <= sessions[-1]], START, END)
    cycle = [(a, b) for a, b in cycle if a >= sessions[0]]

    trades, daily, months, skipped = [], [], [], []
    for entry, expiry in cycle:
        some_trades, some_daily, month = one_month(library, returns, entry, expiry)
        if month is None:
            skipped.append(str(entry.date()))
            continue
        trades += some_trades
        daily += some_daily
        months.append(month)
    trades += ladder(library, sessions, "straddle_weekly", 30, 21, 45)
    for name, target, low, high in WEEKLY:
        trades += ladder(library, sessions, f"straddle_{name}", target, low, high)

    RESULTS.mkdir(exist_ok=True)
    pd.DataFrame(trades).to_csv(
        RESULTS / f"trades_{ticker}.csv.gz", index=False, float_format="%.6g"
    )
    pd.DataFrame(months).to_csv(RESULTS / f"months_{ticker}.csv", index=False, float_format="%.6g")
    path = pd.DataFrame(
        {
            name: pd.concat([d for d in daily if d.name == name])
            for name in ("straddle", "protected")
        }
    )
    path.rename_axis("date").to_csv(RESULTS / f"daily_{ticker}.csv.gz", float_format="%.6g")
    index = strip.rebuild_index(library, sessions) * 100
    official = TICKERS[ticker]
    table = pd.DataFrame({"rebuilt": index})
    if official:
        table["official"] = data.yahoo(official)["close"].reindex(index.index)
    table.rename_axis("date").to_csv(RESULTS / f"index_{ticker}.csv.gz", float_format="%.5g")
    note = {"planned": len(cycle), "without_quotes": skipped}
    (RESULTS / f"coverage_{ticker}.json").write_text(json.dumps(note, indent=1))
    print(ticker, note)


# ---------------------------------------------------------------- statistics


def load(ticker: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    dates = ["entry", "expiry"]
    trades = pd.read_csv(RESULTS / f"trades_{ticker}.csv.gz", parse_dates=dates)
    months = pd.read_csv(RESULTS / f"months_{ticker}.csv", parse_dates=dates)
    return trades, months.set_index("entry")


def in_points(implied, realised) -> pd.Series:
    """Gain of a variance seller in volatility points: (implied - realised) / (2 vol)."""
    return (implied - realised) / (2 * np.sqrt(implied)) * 100


def percent(trades: pd.DataFrame, name: str, column: str = "net") -> pd.Series:
    chosen = trades[trades["name"] == name].set_index("entry")
    return chosen[column] / chosen["spot"] * 100


def points(trades: pd.DataFrame, name: str, column: str = "gross") -> pd.Series:
    chosen = trades[trades["name"] == name].set_index("entry")
    return chosen[column] / chosen["vega"] * 100


def halves(x: pd.Series) -> dict:
    return {
        "2008-2016": stats.mean(x[x.index < SPLIT]).as_dict(),
        "2017-2025": stats.mean(x[x.index >= SPLIT]).as_dict(),
    }


def change(parts: dict) -> dict:
    """Second half minus first half, treated as independent samples."""
    before, after = parts["2008-2016"], parts["2017-2025"]
    error = float(np.hypot(before["error"], after["error"]))
    value = after["value"] - before["value"]
    return {"value": value, "error": error, "t": value / error}


def shape(x: pd.Series, per_year: float = 12) -> dict:
    """Risk of a series of trade gains, in the unit of the series."""
    curve = x.cumsum()
    worst = np.sort(x)[: max(1, round(len(x) * 0.05))]
    return {
        "mean": float(x.mean()),
        "median": float(x.median()),
        "sd": float(x.std()),
        "sharpe": float(x.mean() / x.std() * np.sqrt(per_year)),
        "skew": float(x.skew()),
        "won": float((x > 0).mean()),
        "worst": float(x.min()),
        "worst_entry": str(x.idxmin().date()),
        "worst_5pct": float(worst.mean()),
        "drawdown": float((curve.cummax().clip(lower=0) - curve).max()),
        "n": len(x),
    }


def forecasts(months: pd.DataFrame) -> pd.DataFrame:
    """Variance per session until expiry: what happened, and what each model expected."""
    prices = data.yahoo("SPY")
    returns = data.log_returns(prices)
    target = forecast.future_variance(returns)
    vix = data.yahoo("^VIX")["close"].reindex(prices.index).ffill()
    har = forecast.har_features(forecast.daily_variance(prices))
    option = pd.DataFrame({"vix": 2 * np.log(vix)})
    origins = months.index
    count = [len(returns.loc[a:b]) - 1 for a, b in zip(origins, months["expiry"], strict=True)]
    table = pd.DataFrame(index=origins)
    table["realised"] = months["realised"] * months["years"] / count
    table["har"] = forecast.expanding_forecast(har, target, origins)
    table["vix"] = forecast.expanding_forecast(option, target, origins)
    table["both"] = forecast.expanding_forecast(har.join(option), target, origins)
    table["raw_vix"] = (vix / 100).loc[origins] ** 2 / 252
    table["last_month"] = (returns**2).rolling(21).mean().loc[origins]
    return table


def main_tests(trades: pd.DataFrame, months: pd.DataFrame) -> dict[str, pd.Series]:
    put, call = points(trades, "put25"), points(trades, "call25")
    return {
        "premium": in_points(months["implied"], months["realised"]).dropna(),
        "harvest": percent(trades, "straddle"),
        "downside": (put - call).dropna(),
        "insured": percent(trades, "protected"),
    }


def rolling_gap(name: str, symbol: str) -> pd.Series:
    """Volatility index against what followed over 30 days, once a month, from the start."""
    index, prices = data.yahoo(name)["close"] / 100, data.yahoo(symbol)
    returns = data.log_returns(prices)
    result = {}
    for entry, _ in calendars.monthly_cycle(prices.index, index.index[0], prices.index[-1]):
        stop = calendars.last_session(entry + pd.Timedelta(days=30), prices.index)
        if entry in index.index and entry + pd.Timedelta(days=30) <= prices.index[-1]:
            window = (returns.loc[entry:stop].iloc[1:] ** 2).sum() / (30 / 365)
            result[entry] = in_points(index[entry] ** 2, window)
    return pd.Series(result)


def leverage_table(x: pd.Series, levels=(1, 2, 3, 5, 8, 10, 15, 20)) -> list[dict]:
    """Wealth when each trade covers `level` times the capital; bootstrap over 10 years."""
    gains = x.to_numpy() / 100
    rng = np.random.default_rng(0)
    draws, months, block = 5000, 120, 6
    position = rng.integers(len(gains), size=draws)
    picks = np.empty((months, draws), dtype=int)
    for m in range(months):
        picks[m] = position
        jump = rng.random(draws) < 1 / block
        position = np.where(jump, rng.integers(len(gains), size=draws), (position + 1) % len(gains))
    result = []
    for level in levels:
        history = np.cumprod(np.maximum(1 + level * gains, 0))
        peak = np.maximum.accumulate(np.r_[1.0, history])
        fall = 1 - np.r_[1.0, history] / peak
        paths = np.cumprod(np.maximum(1 + level * gains[picks], 0), axis=0)
        result.append(
            {
                "level": level,
                "yearly_growth": float(history[-1] ** (12 / len(gains)) - 1),
                "drawdown": float(fall.max()),
                "half_lost": float((paths.min(axis=0) < 0.5).mean()),
            }
        )
    return result


def fear_table(months: pd.DataFrame) -> list[dict]:
    """Probability of a fall in option prices, against how often it happened."""
    index = data.yahoo("^GSPC")["close"]
    long_ago = index.loc[:"2007-12-31"]
    ahead = long_ago.shift(-21) / long_ago
    result = []
    for level in LEVELS:
        priced = months[f"below_{level}"].dropna()
        happened = (months.loc[priced.index, "move"] < level).astype(float)
        gap = stats.mean(priced - happened)
        result.append(
            {
                "level": level,
                "priced": float(priced.mean()),
                "happened": float(happened.mean()),
                "count": int(happened.sum()),
                "n": len(priced),
                "since_1928": float((ahead.dropna() < level).mean()),
                "gap": gap.as_dict(),
            }
        )
    return result


def summary() -> None:
    out: dict = {"tests": {}, "replication": {}, "risk": {}, "robustness": {}}
    trades, months = load("SPY")
    series = main_tests(trades, months)
    table = forecasts(months)
    loss = {m: forecast.qlike(table["realised"], table[m]) for m in table.columns[1:]}
    series["knowledge"] = pd.Series(loss["har"] - loss["vix"], index=table.index)

    p_values = {}
    for name, x in series.items():
        estimate = stats.mean(x)
        p_values[name] = estimate.p
        out["tests"][name] = estimate.as_dict() | {"halves": halves(x)}
        out["tests"][name]["change"] = change(out["tests"][name]["halves"])
    for name, p in stats.holm(p_values).items():
        test = out["tests"][name]
        test["holm"] = p
        same = all(h["value"] > 0 for h in test["halves"].values())
        test["yes"] = bool(p < 0.05 and test["value"] > 0 and same)

    for ticker in ("QQQ", "IWM"):
        other = main_tests(*load(ticker))
        out["replication"][ticker] = {k: stats.mean(x).as_dict() for k, x in other.items()}

    out["forecast"] = {m: float(np.mean(v)) for m, v in loss.items()}
    out["forecast_both_vs_har"] = stats.mean(loss["har"] - loss["both"]).as_dict()
    out["forecast_both_vs_vix"] = stats.mean(loss["vix"] - loss["both"]).as_dict()
    table.to_csv(RESULTS / "forecasts.csv", float_format="%.6g")

    for name in ("straddle", "protected"):
        out["risk"][name] = shape(percent(trades, name))
    market = data.yahoo("SPY")
    total = np.exp(data.log_returns(market).cumsum())
    chosen = trades[trades["name"] == "straddle"].set_index("entry")
    rate = data.short_rate().reindex(market.index).ffill()
    days = np.asarray((chosen["expiry"] - chosen.index).dt.days)
    excess = total.loc[chosen["expiry"]].to_numpy() / total.loc[chosen.index].to_numpy() - 1
    excess = (excess - rate.loc[chosen.index].to_numpy() * days / 365) * 100
    out["risk"]["market"] = shape(pd.Series(excess, index=chosen.index))
    for name in ("straddle", "protected"):
        y = percent(trades, name)
        x = pd.Series(excess, index=chosen.index).reindex(y.index)
        factors = {"market": x.to_numpy(), "fall": np.maximum(-x, 0).to_numpy()}
        out["risk"][f"{name}_market_only"] = stats.regression(y, {"market": x.to_numpy()})
        out["risk"][f"{name}_with_falls"] = stats.regression(y, factors)
    out["leverage"] = {n: leverage_table(percent(trades, n)) for n in ("straddle", "protected")}
    out["fear"] = fear_table(months)

    # Price of each strike, in volatility points and as a share of the premium
    out["strikes"] = {}
    for name in [f"put{d:02d}" for d in (5, 10, 25, 40)] + [
        f"call{d:02d}" for d in (40, 25, 10, 5)
    ]:
        chosen_leg = trades[trades["name"] == name].set_index("entry")
        out["strikes"][name] = {
            "points": stats.mean(points(trades, name)).as_dict(),
            "points_net": stats.mean(points(trades, name, "net")).as_dict(),
            "share_of_premium": float(chosen_leg["gross"].sum() / chosen_leg["premium"].sum()),
        }

    # Timing rules fixed in the protocol
    straddle = percent(trades, "straddle")
    vix = data.yahoo("^VIX")["close"]
    vix3m = data.yahoo("^VIX3M")["close"]
    dear = (table["raw_vix"] > table["har"]).reindex(straddle.index)
    calm = (vix < vix3m.reindex(vix.index)).reindex(straddle.index)
    out["timing"] = {}
    for name, rule in (("above_forecast", dear), ("below_3_months", calm)):
        kept = straddle.where(rule, 0.0)
        difference = straddle[rule].mean() - straddle[~rule].mean()
        out["timing"][name] = {
            "months": int(rule.sum()),
            "kept": shape(kept),
            "in": stats.mean(straddle[rule]).as_dict(),
            "out": stats.mean(straddle[~rule]).as_dict(),
            "difference": float(difference),
        }

    checks = out["robustness"]
    checks["at mid prices"] = stats.mean(percent(trades, "straddle", "gross")).as_dict()
    checks["hedged one day late"] = stats.mean(percent(trades, "straddle_late")).as_dict()
    checks["costs doubled"] = stats.mean(percent(trades, "straddle_double")).as_dict()
    checks["never hedged"] = stats.mean(percent(trades, "straddle_naked")).as_dict()
    checks["entry every Friday"] = stats.mean(percent(trades, "straddle_weekly"), lags=8).as_dict()
    hit = [
        (straddle.index <= day) & (chosen["expiry"].reindex(straddle.index) > day)
        for day in (pd.Timestamp("2008-10-10"), pd.Timestamp("2020-03-10"))
    ]
    checks["without Oct 2008 and Mar 2020"] = stats.mean(straddle[~(hit[0] | hit[1])]).as_dict()
    out["durations"] = {
        name: {
            "percent": stats.mean(percent(trades, f"straddle_{name}"), lags=lags).as_dict(),
            "gross": stats.mean(percent(trades, f"straddle_{name}", "gross"), lags=lags).as_dict(),
            "points": stats.mean(points(trades, f"straddle_{name}"), lags=lags).as_dict(),
        }
        for name, lags in (("week", 3), ("weekly", 8), ("quarter", 18))
    }

    out["elsewhere"], long_series = {}, None
    for name, (index, symbol) in ELSEWHERE.items():
        x = rolling_gap(index, symbol)
        if name == "S&P 500":
            long_series = x
        out["elsewhere"][name] = stats.mean(x).as_dict() | {
            "from": str(x.index[0].date()),
            "won": float((x > 0).mean()),
            "worst": float(x.min()),
        }
    out["history"] = {
        "1990-2007": stats.mean(long_series.loc[:"2007-12-31"]).as_dict(),
        "2008-2025": stats.mean(long_series.loc["2008":"2025-12-15"]).as_dict(),
        "2026": stats.mean(long_series.loc["2025-12-16":]).as_dict(),
        "all": stats.mean(long_series).as_dict(),
    }
    long_series.rename("points").rename_axis("entry").to_csv(
        RESULTS / "history.csv", float_format="%.5g"
    )

    out["machine"] = {}
    for ticker in ("SPY", "QQQ"):
        both = pd.read_csv(RESULTS / f"index_{ticker}.csv.gz").dropna()
        gap = both["rebuilt"] - both["official"]
        out["machine"][ticker] = {
            "days": len(both),
            "correlation": float(both["rebuilt"].corr(both["official"])),
            "median_gap": float(gap.abs().median()),
            "mean_gap": float(gap.mean()),
        }
    out["machine"]["smile_error"] = float(months["smile_error"].median())
    out["machine"]["trades"] = (
        trades[trades["name"].isin(["straddle", "protected", "put25", "call25"])]["name"]
        .value_counts()
        .to_dict()
    )
    (RESULTS / "study.json").write_text(json.dumps(out, indent=1))
    show(out)


def show(out: dict) -> None:
    for name, e in out["tests"].items():
        print(
            f"{name:10s} {e['value']:8.3f}  t {e['t']:5.2f}  Holm {e['holm']:.4f}  yes={e['yes']}"
        )


def main() -> None:
    wanted = sys.argv[1:]
    if wanted != ["--summary"]:
        for ticker in wanted or TICKERS:
            option_study(ticker)
    if not wanted or wanted == ["--summary"]:
        summary()


if __name__ == "__main__":
    main()
