"""Artificial markets where the right answer is known, to test the machine itself."""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import black
from .book import Book


def market(
    true_vol: float,
    sold_vol: float,
    *,
    seed: int,
    sessions: int = 20,
    rate: float = 0.03,
    drift: float = 0.0,
    half_spread: float = 0.0,
    spot: float = 100.0,
    link: float = 0.0,
) -> tuple[Book, pd.DataFrame]:
    """One expiry whose options are priced at `sold_vol` while the price moves at `true_vol`.

    With a `link` of -1, the sold volatility gains one point when the price loses 1 %.
    """
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2020-01-03", periods=sessions + 1)
    elapsed = np.diff(np.asarray((days - days[0]).days)) / 365
    noise = rng.standard_normal(sessions) * true_vol * np.sqrt(elapsed)
    growth = (rate + drift - true_vol**2 / 2) * elapsed
    close = spot * np.exp(np.r_[0.0, np.cumsum(noise + growth)])
    prices = pd.DataFrame({"close": close, "dividend": 0.0}, index=days)
    strikes = np.arange(70.0, 131.0)
    years = np.asarray((days[-1] - days).days, dtype=float) / 365
    forward = close * np.exp(rate * years)
    quoted_vol = (sold_vol + link * np.log(close / spot))[:, None]
    mid = np.stack(
        [
            np.exp(-rate * years)[:, None]
            * black.price(forward[:, None], strikes, years[:, None], quoted_vol, sign)
            for sign in (-1.0, 1.0)
        ]
    )
    tiny = np.maximum(half_spread, 1e-9)
    book = Book(
        expiry=days[-1],
        days=days,
        strikes=strikes,
        bid=mid - tiny,
        ask=mid + tiny,
        spot=close.copy(),
        rate=np.full(len(days), rate),
    )
    return book, prices
