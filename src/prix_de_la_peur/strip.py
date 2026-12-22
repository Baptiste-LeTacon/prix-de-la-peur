"""Variance implied by a whole strip of options, with the Cboe VIX formula."""

from __future__ import annotations

from itertools import islice

import numpy as np
import pandas as pd

from .book import Book, Library

MONTH = 30 / 365


def strip_variance(book: Book, row: int) -> float:
    """Annual variance that the options of one day imply up to their expiry.

    sigma^2 T = 2 exp(rT) sum(dK / K^2 Q(K)) - (F / K0 - 1)^2, on out-of-the-money options,
    moving away from the money until two strikes in a row have no bid.
    """
    years, forward, growth = book.years[row], book.forward[row], book.growth[row]
    put, call = book.mid[0, row], book.mid[1, row]
    below = np.flatnonzero(book.strikes <= forward)
    if years <= 0 or len(below) == 0:
        return np.nan
    centre = below[-1]
    if np.isnan(put[centre]) or np.isnan(call[centre]):
        return np.nan
    listed = ~np.isnan(book.bid[:, row])
    puts = _walk(put, listed[0], range(centre - 1, -1, -1))
    calls = _walk(call, listed[1], range(centre + 1, len(book.strikes)))
    if len(puts) < 3 or len(calls) < 3:
        return np.nan
    chosen = np.array(puts[::-1] + [centre] + calls)
    strikes = book.strikes[chosen]
    value = np.r_[put[puts[::-1]], (put[centre] + call[centre]) / 2, call[calls]]
    total = 2 * growth * np.sum(np.gradient(strikes) / strikes**2 * value)
    return (total - (forward / book.strikes[centre] - 1) ** 2) / years


def _walk(mid: np.ndarray, listed: np.ndarray, positions) -> list[int]:
    """Usable strikes in order. A strike not listed that day is skipped, not counted as empty."""
    kept, missing = [], 0
    for i in positions:
        if not listed[i]:
            continue
        if np.isnan(mid[i]):
            missing += 1
            if missing == 2:
                break
        else:
            missing = 0
            kept.append(i)
    return kept


def rebuild_index(library: Library, sessions: pd.DatetimeIndex) -> pd.Series:
    """30-day implied volatility each day, interpolated between the two nearest expiries."""
    expiries, result = library.expiries, {}
    for day in sessions:
        left = np.asarray((expiries - day).days)

        def usable(positions, day=day):
            for i in positions:
                book = library.get(expiries[i])
                row = book.row(day)
                variance = np.nan if row is None else strip_variance(book, row)
                if variance > 0:
                    yield book.years[row], variance

        near = list(islice(usable(np.flatnonzero((left >= 7) & (left <= 30))[::-1]), 1))
        far = list(islice(usable(np.flatnonzero((left > 30) & (left <= 95))), 2 - len(near)))
        if len(near) + len(far) < 2 or not far:
            continue
        (t1, v1), (t2, v2) = near + far
        # Total variance is linear in time; with two later expiries the line is extended back.
        total = t1 * v1 + (MONTH - t1) * (t2 * v2 - t1 * v1) / (t2 - t1)
        if total > 0:
            result[day] = np.sqrt(total / MONTH)
    return pd.Series(result, dtype=float)
