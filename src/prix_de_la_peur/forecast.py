"""Forecast the variance of the coming month from past prices, or from the VIX."""

from __future__ import annotations

import numpy as np
import pandas as pd

HORIZON = 21


def daily_variance(prices: pd.DataFrame) -> pd.Series:
    """Night jump squared plus the Garman-Klass estimate of the day, from open/high/low/close.

    Far less noisy than one squared return: a day that swings and closes flat is not calm.
    """
    previous = prices["close"].shift() - prices["dividend"]
    night = np.log(prices["open"] / previous) ** 2
    wide = np.log(prices["high"] / prices["low"]) ** 2 / 2
    drift = (2 * np.log(2) - 1) * np.log(prices["close"] / prices["open"]) ** 2
    return (night + wide - drift).clip(lower=1e-8)


def har_features(variance: pd.Series) -> pd.DataFrame:
    """Corsi (2009): risk has a daily, a weekly and a monthly memory."""
    return pd.DataFrame(
        {name: np.log(variance.rolling(n).mean()) for name, n in (("d", 1), ("w", 5), ("m", 21))}
    )


def future_variance(returns: pd.Series, horizon: int = HORIZON) -> pd.Series:
    """Mean squared return over the next `horizon` sessions, known only once they are over."""
    return (returns**2).rolling(horizon).mean().shift(-horizon)


def expanding_forecast(
    features: pd.DataFrame, target: pd.Series, origins: pd.DatetimeIndex, horizon: int = HORIZON
) -> pd.Series:
    """Variance per session forecast at each origin, fitted on windows already finished.

    The regression is in logarithms; the mean of the exponentiated residuals (Duan, 1983)
    brings the forecast back to a variance without bias.
    """
    table = features.assign(target=np.log(target)).replace([np.inf, -np.inf], np.nan)
    index = table.index
    x = np.column_stack([np.ones(len(table)), table[features.columns].to_numpy()])
    y = table["target"].to_numpy()
    usable = ~np.isnan(x).any(axis=1) & ~np.isnan(y)
    result = {}
    for origin in origins:
        now = index.get_loc(origin)
        past = np.flatnonzero(usable[: max(now - horizon + 1, 0)])
        beta, *_ = np.linalg.lstsq(x[past], y[past], rcond=None)
        smear = np.exp(y[past] - x[past] @ beta).mean()
        result[origin] = np.exp(x[now] @ beta) * smear
    return pd.Series(result)


def qlike(realised, forecast):
    """Loss that is zero for a perfect forecast and punishes underestimating risk most."""
    ratio = np.asarray(realised) / np.asarray(forecast)
    return ratio - np.log(ratio) - 1
