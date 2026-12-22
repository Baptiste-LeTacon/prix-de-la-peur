"""Inference for short, skewed and possibly autocorrelated series."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from scipy import stats as st


@dataclass
class Estimate:
    value: float
    error: float
    t: float
    p: float
    low: float  # bootstrap interval, 95 %
    high: float
    n: int
    detectable: float  # smallest effect found 80 % of the time by a 5 % test

    def as_dict(self) -> dict:
        return asdict(self)


def newey_west_error(x: np.ndarray, lags: int) -> float:
    """Standard error of a mean, allowing neighbours to resemble each other."""
    x = np.asarray(x, dtype=float)
    e = x - x.mean()
    n = len(e)
    variance = e @ e / n
    for lag in range(1, min(lags, n - 1) + 1):
        variance += 2 * (1 - lag / (lags + 1)) * (e[lag:] @ e[:-lag]) / n
    return float(np.sqrt(max(variance, 0.0) / (n - 1)))


def block_means(x: np.ndarray, draws: int = 10_000, block: float = 6, seed: int = 0) -> np.ndarray:
    """Means of stationary-bootstrap samples (Politis and Romano, 1994)."""
    x = np.asarray(x, dtype=float)
    rng = np.random.default_rng(seed)
    n = len(x)
    position = rng.integers(n, size=draws)
    total = np.zeros(draws)
    for _ in range(n):
        total += x[position]
        jump = rng.random(draws) < 1 / block
        position = np.where(jump, rng.integers(n, size=draws), (position + 1) % n)
    return total / n


def mean(x, lags: int = 3) -> Estimate:
    """Mean with a Newey-West test and a block-bootstrap interval."""
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    error = newey_west_error(x, lags)
    t = x.mean() / error
    low, high = np.quantile(block_means(x), [0.025, 0.975])
    return Estimate(
        value=float(x.mean()),
        error=error,
        t=float(t),
        p=float(2 * st.t.sf(abs(t), len(x) - 1)),
        low=float(low),
        high=float(high),
        n=len(x),
        detectable=float((1.96 + 0.84) * error),
    )


def holm(p_values: dict[str, float]) -> dict[str, float]:
    """Holm-adjusted p-values: the price of asking several questions at once."""
    order = sorted(p_values, key=p_values.get)
    adjusted, running = {}, 0.0
    for rank, name in enumerate(order):
        running = max(running, min(1.0, (len(order) - rank) * p_values[name]))
        adjusted[name] = running
    return adjusted


def regression(y, columns: dict[str, np.ndarray], lags: int = 3) -> dict:
    """Least squares with Newey-West errors; the constant is called 'alpha'."""
    y = np.asarray(y, dtype=float)
    x = np.column_stack([np.ones(len(y)), *columns.values()])
    inverse = np.linalg.inv(x.T @ x)
    beta = inverse @ x.T @ y
    residual = y - x @ beta
    score = x * residual[:, None]
    middle = score.T @ score
    for lag in range(1, lags + 1):
        cross = score[lag:].T @ score[:-lag]
        middle += (1 - lag / (lags + 1)) * (cross + cross.T)
    error = np.sqrt(np.diag(inverse @ middle @ inverse) * len(y) / (len(y) - x.shape[1]))
    r2 = 1 - residual @ residual / np.sum((y - y.mean()) ** 2)
    names = ["alpha", *columns]
    table = {
        name: {"value": float(b), "error": float(e), "t": float(b / e)}
        for name, b, e in zip(names, beta, error, strict=True)
    }
    return {"coefficients": table, "r2": float(r2), "n": len(y)}
