"""A seller with a finite capital and a broker who can close the position."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

ENTRY_BUFFER = 1.10


@dataclass
class Result:
    capital: pd.Series  # after each trade, starting from 1
    closed: pd.DataFrame  # one row per forced sale
    reduced: int  # trades entered at a smaller size than wanted

    def as_dict(self, per_year: float = 12) -> dict:
        path = np.r_[1.0, self.capital.to_numpy()]
        end = path[-1]
        return {
            "yearly_growth": float(end ** (per_year / len(self.capital)) - 1) if end > 0 else -1.0,
            "drawdown": float((1 - path / np.maximum.accumulate(path)).max()),
            "worst": float(np.nanmin(path[1:] / np.where(path[:-1] > 0, path[:-1], np.nan) - 1)),
            "forced": len(self.closed),
            "reduced": self.reduced,
        }


def run(trades: list[pd.DataFrame], size: float, rule: str | None) -> Result:
    """Play the trades in order, each covering `size` times the capital of the moment.

    Each table has one row per close, from entry to expiry, as a share of the entry price:
    `gain` so far after costs, `closing` cost, and the money required under each rule. When
    the capital left is below the requirement the broker closes at once, at that close.
    `rule=None` ignores margin.
    """
    capital, history, closed, reduced = 1.0, {}, [], 0
    for table in trades:
        gain, need = table["gain"].to_numpy(), None
        level = size
        if rule is not None:
            need = table[rule].to_numpy()
            allowed = 1 / (ENTRY_BUFFER * need[0])
            reduced += allowed < size
            level = min(size, allowed)
        result = gain[-1]
        if need is not None:
            # The last row is the expiry itself: nothing is left to guarantee.
            short = np.flatnonzero(1 + level * gain[1:-1] < level * need[1:-1])
            if len(short):
                day = short[0] + 1
                result = gain[day] - table["closing"].to_numpy()[day]
                closed.append(
                    {
                        "entry": table.index[0],
                        "day": table.index[day],
                        "level": level,
                        "closed_at": result,
                        "if_held": gain[-1],
                    }
                )
        capital = max(capital * (1 + level * result), 0.0)
        history[table.index[-1]] = capital
    return Result(pd.Series(history), pd.DataFrame(closed), int(reduced))
