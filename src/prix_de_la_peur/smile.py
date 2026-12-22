"""Fit one smile with SVI and read the probabilities it contains."""

from __future__ import annotations

import numpy as np
from scipy.optimize import least_squares

from . import black
from .book import Book


def svi(k: np.ndarray, a, b, rho, m, s) -> np.ndarray:
    """Total variance at log-moneyness k (Gatheral, 2004)."""
    return a + b * (rho * (k - m) + np.sqrt((k - m) ** 2 + s**2))


def fit(book: Book, row: int) -> tuple[np.ndarray, float] | None:
    """SVI parameters and the root mean square error in volatility points."""
    forward, years = book.forward[row], book.years[row]
    k = np.log(book.strikes / forward)
    vol = book.vol[row]
    call = book.strikes >= forward
    spread = np.where(
        call, book.ask[1, row] - book.bid[1, row], book.ask[0, row] - book.bid[0, row]
    )
    width = np.nanmedian(vol) * np.sqrt(years)
    keep = ~np.isnan(vol) & (np.abs(k) < 8 * width)
    if keep.sum() < 8:
        return None
    k, vol = k[keep], vol[keep]
    noise = spread[keep] / 2 / black.vega(forward, forward * np.exp(k), years, vol)
    weight = 1 / np.maximum(noise, 0.002)
    weight /= weight.max()
    scale = float(np.interp(0, k, vol)) ** 2 * years

    def error(p):
        total = svi(k, p[0] * scale, *p[1:])
        return weight * (np.sqrt(np.maximum(total, 1e-10) / years) - vol)

    low = [-5, 1e-6, -0.999, -1.0, 1e-4]
    high = [5, 2.0, 0.999, 1.0, 2.0]
    starts = [[0.5, scale / width, r, 0.0, s * width] for r in (-0.7, -0.3) for s in (0.5, 1.5)]
    fits = [least_squares(error, np.clip(p, low, high), bounds=(low, high)) for p in starts]
    best = min(fits, key=lambda f: f.cost).x
    parameters = np.r_[best[0] * scale, best[1:]]
    fitted = np.sqrt(np.maximum(svi(k, *parameters), 1e-10) / years)
    return parameters, float(np.sqrt(np.average((fitted - vol) ** 2, weights=weight)) * 100)


def probability_below(parameters: np.ndarray, moves, step: float = 1e-4) -> np.ndarray:
    """Risk-neutral probability that price / forward ends below each level.

    It is the slope of the put price in the strike (Breeden and Litzenberger, 1978).
    """
    moves = np.asarray(moves, dtype=float)

    def put(level):
        total_vol = np.sqrt(np.maximum(svi(np.log(level), *parameters), 1e-10))
        return black.price(1.0, level, 1.0, total_vol, -1.0)

    return (put(moves * (1 + step)) - put(moves * (1 - step))) / (2 * step * moves)
