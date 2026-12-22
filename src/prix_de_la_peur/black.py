"""Black (1976) prices, sensitivities and implied volatility, written on the forward.

Everything here is undiscounted: the caller multiplies by exp(-r T) when a price today is
needed. Inputs broadcast like numpy arrays. `sign` is +1 for a call and -1 for a put.
"""

from __future__ import annotations

import numpy as np
from scipy.special import ndtr

SQRT_2PI = np.sqrt(2 * np.pi)
VOL_MIN, VOL_MAX = 1e-4, 10.0


def _d1_d2(forward, strike, total_vol):
    with np.errstate(divide="ignore", invalid="ignore"):
        d1 = np.log(forward / strike) / total_vol + total_vol / 2
    return d1, d1 - total_vol


def price(forward, strike, years, vol, sign):
    """Undiscounted option value; at zero volatility it is the intrinsic value."""
    forward, strike, sign = np.broadcast_arrays(*map(np.asarray, (forward, strike, sign)))
    total_vol = np.asarray(vol) * np.sqrt(years)
    d1, d2 = _d1_d2(forward, strike, total_vol)
    value = sign * (forward * ndtr(sign * d1) - strike * ndtr(sign * d2))
    intrinsic = np.maximum(sign * (forward - strike), 0.0)
    return np.where(total_vol > 0, value, intrinsic)


def delta(forward, strike, years, vol, sign):
    """Sensitivity of the undiscounted value to the forward."""
    d1, _ = _d1_d2(np.asarray(forward), strike, np.asarray(vol) * np.sqrt(years))
    return sign * ndtr(sign * d1)


def vega(forward, strike, years, vol):
    """Sensitivity of the undiscounted value to a volatility of 1.00 (100 points)."""
    d1, _ = _d1_d2(np.asarray(forward), strike, np.asarray(vol) * np.sqrt(years))
    return forward * np.exp(-(d1**2) / 2) / SQRT_2PI * np.sqrt(years)


def implied_vol(value, forward, strike, years, sign, iterations: int = 60):
    """Volatility that gives back an undiscounted value; NaN outside no-arbitrage bounds.

    Newton steps are kept inside a shrinking bracket, so the search cannot diverge for
    options far from the money, where vega is almost zero.
    """
    value, forward, strike, years, sign = np.broadcast_arrays(
        *(np.asarray(x, dtype=float) for x in (value, forward, strike, years, sign))
    )
    floor = np.maximum(sign * (forward - strike), 0.0)
    ceiling = np.where(sign > 0, forward, strike)
    valid = (value > floor) & (value < ceiling) & (years > 0)
    low = np.full(value.shape, VOL_MIN)
    high = np.full(value.shape, VOL_MAX)
    vol = np.full(value.shape, 0.3)
    with np.errstate(all="ignore"):
        for _ in range(iterations):
            gap = price(forward, strike, years, vol, sign) - value
            high = np.where(gap > 0, vol, high)
            low = np.where(gap > 0, low, vol)
            step = vol - gap / vega(forward, strike, years, vol)
            inside = (step > low) & (step < high)
            new = np.where(inside, step, (low + high) / 2)
            if np.nanmax(np.where(valid, np.abs(new - vol), 0.0), initial=0.0) < 1e-9:
                vol = new
                break
            vol = new
    at_bound = (vol <= VOL_MIN * 1.01) | (vol >= VOL_MAX * 0.99)
    return np.where(valid & ~at_bound, vol, np.nan)
