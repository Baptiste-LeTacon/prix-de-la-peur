"""Sell options, hedge them with shares every day, and count every cent.

A position is a list of legs. Gains are in excess of the risk-free rate: cash received is
invested, shares are financed, dividends are paid on the shares held. A position is kept to
expiry, where each option is worth its intrinsic value.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import black
from .book import Book

COMMISSION = 0.65 / 100  # dollars per share of underlying, one contract covering 100 shares
SHARE_COST = 1e-4
# Price shocks replayed by the broker; the position must be able to pay the worst one.
SHOCKS = {"minimal": np.linspace(-0.08, 0.06, 10), "strict": np.linspace(-0.15, 0.15, 10)}
MARGIN_FLOOR = 0.375  # dollars per share of underlying, for each option sold


@dataclass(frozen=True)
class Leg:
    strike: int  # position in book.strikes
    sign: int  # +1 call, -1 put
    quantity: float  # negative when sold


@dataclass
class Trade:
    """Outcome in dollars per share of underlying."""

    entry: pd.Timestamp
    expiry: pd.Timestamp
    spot: float
    premium: float  # mid value received at entry
    vega: float  # of the options sold, per 1.00 of volatility
    vol: float  # implied volatility sold, weighted by vega
    gross: float  # gain at mid prices, no cost
    option_cost: float
    share_cost: float
    daily: pd.Series  # gain after costs, day by day
    margin: pd.DataFrame  # at each close before expiry: money required, cost of closing

    @property
    def net(self) -> float:
        return self.gross - self.option_cost - self.share_cost


def nearest_delta(book: Book, row: int, sign: int, target: float, low: float, high: float):
    """Out-of-the-money strike whose delta is closest to a target; None if none is in range."""
    deltas = book.deltas(row)
    size = np.abs(deltas if sign > 0 else deltas - 1)
    side = 1 if sign > 0 else 0
    out = book.strikes >= book.forward[row] if sign > 0 else book.strikes < book.forward[row]
    usable = out & ~np.isnan(book.mid[side, row]) & (size >= low) & (size <= high)
    if not usable.any():
        return None
    return int(np.argmin(np.where(usable, np.abs(size - target), np.inf)))


def at_the_money(book: Book, row: int):
    """Strike closest to the forward where both the put and the call are quoted."""
    quoted = ~np.isnan(book.mid[:, row]).any(axis=0) & ~np.isnan(book.vol[row])
    if not quoted.any():
        return None
    gap = np.where(quoted, np.abs(book.strikes - book.forward[row]), np.inf)
    best = int(np.argmin(gap))
    return best if gap[best] < 0.02 * book.forward[row] else None


def straddle(book: Book, row: int):
    strike = at_the_money(book, row)
    return None if strike is None else [Leg(strike, 1, -1.0), Leg(strike, -1, -1.0)]


def single(book: Book, row: int, sign: int, target: float, low: float, high: float):
    strike = nearest_delta(book, row, sign, target, low, high)
    return None if strike is None else [Leg(strike, sign, -1.0)]


def protected_straddle(book: Book, row: int):
    """Straddle sold, with a put and a call near 10 delta bought as insurance."""
    core = straddle(book, row)
    wings = [nearest_delta(book, row, s, 0.10, 0.05, 0.15) for s in (1, -1)]
    if core is None or None in wings:
        return None
    return core + [Leg(wings[0], 1, 1.0), Leg(wings[1], -1, 1.0)]


def run(
    book: Book,
    row: int,
    legs: list[Leg],
    prices: pd.DataFrame,
    *,
    delay: int = 0,
    hedged: bool = True,
    option_cost: float = 1.0,
    share_cost: float = SHARE_COST,
    tilt: Callable | None = None,
) -> Trade:
    """Hold the legs from `row` to expiry, adjusting the shares at every close.

    `delay=1` trades today's shares with yesterday's delta. `option_cost` multiplies the
    half-spread and the commission. `tilt(book, rows, positions, call_deltas, years)` says how
    much each volatility should move for a 100 % move of the price; the hedge then covers it.
    """
    path = prices.loc[book.days[row] : book.expiry]
    days, spot = path.index, path["close"].to_numpy()
    steps = len(days) - 1
    years = np.asarray((book.expiry - days).days, dtype=float) / 365
    rows = book.days.get_indexer(days, method="ffill")
    quoted = np.isin(days, book.days)
    rate = book.rate[rows]
    # On a day without quotes, carry the last forward premium and volatility.
    basis = book.forward[rows] / (book.spot[rows] * book.growth[rows])
    forward = spot * basis * np.exp(rate * years)

    positions = [leg.strike for leg in legs]
    strikes = book.strikes[positions]
    signs = np.array([leg.sign for leg in legs], dtype=float)
    quantity = np.array([leg.quantity for leg in legs])
    vol = pd.DataFrame(book.vol[rows][:, positions]).ffill().to_numpy()

    model = np.exp(-rate * years)[:, None] * black.price(
        forward[:, None], strikes, years[:, None], vol, signs
    )
    mids = np.stack([book.mid[int(leg.sign > 0), rows, leg.strike] for leg in legs], axis=1)
    value = np.where(quoted[:, None] & ~np.isnan(mids), mids, model)
    value[-1] = np.maximum(signs * (spot[-1] - strikes), 0.0)

    deltas = black.delta(forward[:-1, None], strikes, years[:-1, None], vol[:-1], signs)
    to_spot = (np.exp(-rate * years) * forward / spot)[:-1]
    exposure = (deltas @ quantity) * to_spot
    if tilt is not None:
        call_deltas = np.where(signs > 0, deltas, deltas + 1)
        reaction = tilt(book, rows[:-1], positions, call_deltas, years[:-1])
        vegas = black.vega(forward[:-1, None], strikes, years[:-1, None], vol[:-1])
        vegas = np.exp(-rate * years)[:-1, None] * vegas
        exposure += (vegas * reaction) @ quantity / spot[:-1]
    shares = -exposure * float(hedged)
    if delay:
        shares = np.r_[np.full(delay, shares[0]), shares[:-delay]]

    worth = value @ quantity
    elapsed = -np.diff(years)
    financing = rate[:-1] * elapsed
    dividends = path["dividend"].to_numpy()[1:]
    gain = np.diff(worth) - worth[:-1] * financing
    gain += shares * (np.diff(spot) + dividends - spot[:-1] * financing)

    sides = [int(leg.sign > 0) for leg in legs]
    wide = np.stack(
        [
            (book.ask - book.bid)[side, rows, k] / 2
            for side, k in zip(sides, positions, strict=True)
        ],
        axis=1,
    )
    half_spread = pd.DataFrame(np.where(wide > 0, wide, np.nan)).ffill().to_numpy()
    closing = np.abs(quantity) @ (half_spread + COMMISSION).T
    paid_options = option_cost * closing[0]
    traded = np.abs(np.diff(np.r_[0.0, shares, 0.0]))
    paid_shares = share_cost * traded * spot
    daily = gain - paid_shares[1:]
    daily[0] -= paid_shares[0] + paid_options

    sold = quantity < 0
    margin = {"closing": closing[:-1] + share_cost * np.abs(shares) * spot[:-1]}
    discount = np.exp(-rate * years)[:-1, None, None]
    for name, shocks in SHOCKS.items():
        shocked = forward[:-1, None, None] * (1 + shocks[None, :, None])
        after = discount * black.price(
            shocked, strikes, years[:-1, None, None], vol[:-1, None, :], signs
        )
        change = (after - model[:-1, None, :]) @ quantity
        change += shares[:, None] * spot[:-1, None] * shocks
        margin[name] = np.maximum(-change.min(axis=1), MARGIN_FLOOR * -quantity[sold].sum())
    vegas = np.exp(-rate[0] * years[0]) * black.vega(forward[0], strikes, years[0], vol[0])
    total_vega = float(-vegas[sold] @ quantity[sold])
    return Trade(
        entry=days[0],
        expiry=book.expiry,
        spot=float(spot[0]),
        premium=float(-worth[0]),
        vega=total_vega,
        vol=float(-(vegas * vol[0])[sold] @ quantity[sold] / total_vega),
        gross=float(gain.sum()),
        option_cost=float(paid_options),
        share_cost=float(paid_shares.sum()),
        daily=pd.Series(daily, index=days[1 : steps + 1]),
        margin=pd.DataFrame(margin, index=days[:-1]),
    )
