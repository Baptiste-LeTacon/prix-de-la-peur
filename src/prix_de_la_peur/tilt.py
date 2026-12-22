"""How volatility reacts to the price, so that the hedge can cover that reaction too.

Black's delta assumes that volatility stays put when the price moves. On equity indices it
rises when the price falls. Each function here returns the expected change of volatility for
a 100 % move of the price, in the form that `hedge.run` accepts as `tilt`.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import black
from .book import Book, Library

SHORTEST, LONGEST = 14 / 365, 100 / 365


def daily_moments(library: Library) -> pd.DataFrame:
    """Sums needed to fit Hull and White (2017) on any window, one row per day.

    The part of an option's move that Black does not explain with yesterday's volatility is
    regressed on vega / sqrt(T) x return x (1, delta, delta^2). Everything is divided by the
    price, so that years with a high index do not dominate.
    """
    total: dict[pd.Timestamp, np.ndarray] = {}
    sessions = library.prices.index
    for expiry in library.expiries:
        book = library.get(expiry)
        for i in range(len(book.days) - 1):
            now, later = book.days[i], book.days[i + 1]
            if not (SHORTEST <= book.years[i] <= LONGEST):
                continue
            if sessions.get_loc(later) != sessions.get_loc(now) + 1:
                continue
            delta = book.deltas(i)
            call = book.strikes >= book.forward[i]
            value = np.where(call, book.mid[1, i + 1], book.mid[0, i + 1])
            expected = black.price(
                book.forward[i + 1],
                book.strikes,
                book.years[i + 1],
                book.vol[i],
                np.where(call, 1.0, -1.0),
            )
            surprise = (value - expected / book.growth[i + 1]) / book.spot[i]
            vega = black.vega(book.forward[i], book.strikes, book.years[i], book.vol[i])
            scale = vega / book.growth[i] / book.spot[i] / np.sqrt(book.years[i])
            scale = scale * (book.spot[i + 1] / book.spot[i] - 1)
            use = (delta >= 0.05) & (delta <= 0.95) & ~np.isnan(surprise)
            if not use.any():
                continue
            x = scale[use, None] * np.stack([np.ones(use.sum()), delta[use], delta[use] ** 2], 1)
            row = np.r_[(x.T @ x).ravel(), x.T @ surprise[use]]
            total[later] = total.get(later, 0.0) + row
    return pd.DataFrame(total).T.sort_index()


def fit(moments: pd.DataFrame, day: pd.Timestamp, months: int = 36, least: int = 12):
    """Coefficients (a, b, c) from the months before a day; None if too few are available."""
    past = moments.loc[day - pd.DateOffset(months=months) : day]
    if moments.index[0] > day - pd.DateOffset(months=least) + pd.Timedelta(days=7):
        return None
    total = past.sum().to_numpy()
    return np.linalg.solve(total[:9].reshape(3, 3), total[9:])


def minimum_variance(coefficients: np.ndarray):
    """Hull and White's reaction: (a + b delta + c delta^2) / sqrt(T)."""
    a, b, c = coefficients

    def tilt(book, rows, positions, deltas, years):
        return (a + b * deltas + c * deltas**2) / np.sqrt(years)[:, None]

    return tilt


def smile_slope(book: Book, rows, positions, deltas, years) -> np.ndarray:
    """Volatility slides along today's smile: its slope in log-strike, near each option."""
    result = np.zeros((len(rows), len(positions)))
    for i, row in enumerate(rows):
        known = ~np.isnan(book.vol[row])
        k, vol = np.log(book.strikes[known]), book.vol[row][known]
        if len(k) < 5:
            continue
        for j, position in enumerate(positions):
            distance = np.abs(k - np.log(book.strikes[position]))
            level = vol[np.argmin(distance)]
            close = distance <= max(level * np.sqrt(years[i]) / 2, np.sort(distance)[4])
            result[i, j] = np.polyfit(k[close], vol[close], 1)[0]
    return result
