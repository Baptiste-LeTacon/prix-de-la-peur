"""Quotes of one expiry arranged as [day x strike] tables, with forward and volatility."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import black
from .calendars import last_session

DAYS_PER_YEAR = 365.0
PARITY_STRIKES = 6


@dataclass
class Book:
    """All quotes of one expiry. Index 0 of `bid` and `ask` is the put, index 1 the call."""

    expiry: pd.Timestamp
    days: pd.DatetimeIndex
    strikes: np.ndarray
    bid: np.ndarray  # [2, day, strike]
    ask: np.ndarray
    spot: np.ndarray
    rate: np.ndarray
    years: np.ndarray = field(init=False)
    forward: np.ndarray = field(init=False)
    vol: np.ndarray = field(init=False)

    def __post_init__(self) -> None:
        self.years = np.asarray((self.expiry - self.days).days, dtype=float) / DAYS_PER_YEAR
        valid = (self.bid > 0) & (self.ask > self.bid)
        self.mid = np.where(valid, (self.bid + self.ask) / 2, np.nan)
        self.growth = np.exp(self.rate * self.years)
        self.forward = self._forward()
        self.vol = self._vol()

    def _forward(self) -> np.ndarray:
        """Put-call parity, F = K + exp(rT)(C - P), median of the strikes nearest the spot."""
        parity = self.strikes + self.growth[:, None] * (self.mid[1] - self.mid[0])
        distance = np.where(np.isnan(parity), np.inf, np.abs(self.strikes - self.spot[:, None]))
        count = min(PARITY_STRIKES, len(self.strikes))
        nearest = np.argsort(distance, axis=1)[:, :count]
        chosen = np.take_along_axis(parity, nearest, axis=1)
        forward = self.spot * self.growth
        some = ~np.isnan(chosen).all(axis=1)
        forward[some] = np.nanmedian(chosen[some], axis=1)
        return forward

    def _vol(self) -> np.ndarray:
        """One volatility per strike, from the option out of the money."""
        forward = self.forward[:, None]
        call = self.strikes >= forward
        value = np.where(call, self.mid[1], self.mid[0]) * self.growth[:, None]
        sign = np.where(call, 1.0, -1.0)
        return black.implied_vol(value, forward, self.strikes, self.years[:, None], sign)

    def row(self, day: pd.Timestamp) -> int | None:
        position = self.days.searchsorted(day)
        found = position < len(self.days) and self.days[position] == day
        return int(position) if found else None

    def deltas(self, row: int) -> np.ndarray:
        """Forward delta of the call at every strike."""
        return black.delta(self.forward[row], self.strikes, self.years[row], self.vol[row], 1.0)


def build(quotes: pd.DataFrame, expiry, prices: pd.DataFrame, rate: pd.Series) -> Book:
    """Book from the rows of one expiry, as returned by `data.options`."""
    days = pd.DatetimeIndex(quotes["date"].unique()).sort_values()
    days = days[days.isin(prices.index)]
    quotes = quotes[quotes["date"].isin(days)]
    strikes = np.sort(quotes["strike"].unique())
    shape = (2, len(days), len(strikes))
    where = (
        quotes["is_call"].to_numpy().astype(int),
        days.get_indexer(quotes["date"]),
        np.searchsorted(strikes, quotes["strike"].to_numpy()),
    )
    bid, ask = np.full(shape, np.nan), np.full(shape, np.nan)
    bid[where], ask[where] = quotes["bid"].to_numpy(), quotes["ask"].to_numpy()
    spot = prices["close"].reindex(days).to_numpy().copy()
    return Book(
        expiry, days, strikes, bid, ask, spot, rate.reindex(days, method="ffill").to_numpy()
    )


class Library:
    """Books of one underlying, built on demand and keyed by last trading session."""

    def __init__(self, quotes: pd.DataFrame, prices: pd.DataFrame, rate: pd.Series):
        self.prices, self.rate = prices, rate
        bounds = quotes["expiry"].to_numpy()
        starts = np.flatnonzero(np.r_[True, bounds[1:] != bounds[:-1]])
        stops = np.r_[starts[1:], len(bounds)]
        self._rows: dict[pd.Timestamp, list[slice]] = {}
        for start, stop in zip(starts, stops, strict=True):
            listed = pd.Timestamp(bounds[start])
            if listed <= prices.index[-1]:
                key = last_session(listed, prices.index)
                self._rows.setdefault(key, []).append(slice(start, stop))
        self._quotes = quotes
        self._books: dict[pd.Timestamp, Book] = {}
        self.expiries = pd.DatetimeIndex(sorted(self._rows))

    def get(self, expiry: pd.Timestamp) -> Book | None:
        if expiry not in self._rows:
            return None
        if expiry not in self._books:
            # Two listings can share a last session (Friday and Saturday); keep the fuller one.
            rows = max(self._rows[expiry], key=lambda s: s.stop - s.start)
            self._books[expiry] = build(self._quotes.iloc[rows], expiry, self.prices, self.rate)
        return self._books[expiry]
