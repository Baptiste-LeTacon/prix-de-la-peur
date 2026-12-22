"""Draw the README charts from studies/results. Run studies/run.py first."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "studies" / "results"
IMAGES = ROOT / "docs" / "img"
SURFACE, INK, MUTED, GRID = "#ffe9e1", "#1a1817", "#5f514b", "#e3bfb2"
GAIN, LOSS = "#0d7680", "#990f3d"

plt.rcParams.update(
    {
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "font.size": 11,
        "text.color": INK,
        "axes.labelcolor": MUTED,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "axes.edgecolor": GRID,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.bottom": False,
        "axes.spines.left": False,
        "axes.axisbelow": True,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
    }
)


def months_chart() -> None:
    months = pd.read_csv(RESULTS / "months_SPY.csv", parse_dates=["entry"]).dropna()
    gain = (months["implied"] - months["realised"]) / (2 * np.sqrt(months["implied"])) * 100
    fig, ax = plt.subplots(figsize=(10, 4.6), layout="constrained")
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.bar(months["entry"], gain, width=23, color=np.where(gain > 0, GAIN, LOSS))
    ax.axhline(0, color=INK, lw=1)
    for entry, name, side in (
        ("2008-09-19", "Octobre 2008", 1),
        ("2020-02-21", "Mars 2020", -1),
        ("2025-03-21", "Avril 2025", -1),
    ):
        day = pd.Timestamp(entry)
        low = gain[months["entry"] == day].iloc[0]
        ax.annotate(
            f"{name}\n{low:.0f} points".replace("-", "−"),
            (day, low),
            xytext=(8 * side, 6),
            textcoords="offset points",
            ha="left" if side > 0 else "right",
            fontweight="bold",
        )
    ax.set_ylabel("points de volatilité")
    fig.savefig(IMAGES / "mois.png", dpi=170)


def wealth_chart(level: int = 5) -> None:
    trades = pd.read_csv(RESULTS / "trades_SPY.csv.gz", parse_dates=["entry", "expiry"])
    fig, ax = plt.subplots(figsize=(10, 4), layout="constrained")
    ax.grid(axis="y", color=GRID, lw=0.8)
    for name, label, color in (
        ("straddle", "sans assurance", LOSS),
        ("protected", "avec assurance", GAIN),
    ):
        chosen = trades[trades["name"] == name]
        wealth = 100 * (1 + level * chosen["net"] / chosen["spot"]).cumprod()
        ax.plot([chosen["entry"].iloc[0], *chosen["expiry"]], [100, *wealth], color=color, lw=2)
        ax.annotate(
            f" {label}", (chosen["expiry"].iloc[-1], wealth.iloc[-1]), va="center", color=INK
        )
    ax.set_yscale("log")
    ax.set_yticks([100, 200, 500, 1000], ["100 €", "200 €", "500 €", "1 000 €"])
    ax.minorticks_off()
    ax.set_xlim(right=trades["expiry"].max() + pd.Timedelta(days=900))
    fig.savefig(IMAGES / "capital.png", dpi=170)


if __name__ == "__main__":
    IMAGES.mkdir(parents=True, exist_ok=True)
    months_chart()
    wealth_chart()
