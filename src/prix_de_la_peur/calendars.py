"""Dates of the monthly option cycle."""

from __future__ import annotations

import pandas as pd


def third_friday(year: int, month: int) -> pd.Timestamp:
    first = pd.Timestamp(year, month, 1)
    return first + pd.Timedelta(days=(4 - first.weekday()) % 7 + 14)


def last_session(day: pd.Timestamp, sessions: pd.DatetimeIndex) -> pd.Timestamp:
    """Last trading session on or before a day.

    Before 2015 monthly options were listed with a Saturday expiry; their last trading
    session, the one that matters here, was the Friday before.
    """
    return sessions[sessions.searchsorted(day, side="right") - 1]


def monthly_cycle(sessions: pd.DatetimeIndex, start, end) -> list[tuple]:
    """Back-to-back (entry, expiry) pairs: enter when the previous monthly option expires."""
    months = pd.period_range(start, end, freq="M")
    days = [third_friday(m.year, m.month) for m in months]
    expiries = [last_session(d, sessions) for d in days if sessions[0] <= d <= sessions[-1]]
    return list(zip(expiries[:-1], expiries[1:], strict=True))
