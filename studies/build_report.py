"""Fill studies/report_template.html with the results and write docs/index.html.

Every number quoted in the text comes from studies/results, so the page cannot drift from
the study. `[[tests.harvest.value|2+]]` means: that entry, 2 decimals, with its sign.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "studies" / "results"
CRASHES = {
    "2008-09-19": "September and October 2008",
    "2020-02-21": "February and March 2020",
    "2025-03-21": "March and April 2025",
}
FALLS = {
    0.98: "More than 2%",
    0.95: "More than 5%",
    0.90: "More than 10%",
    0.85: "More than 15%",
}
RULES = {
    "main": "Protocol rule",
    "at mid prices": "No costs at all",
    "costs doubled": "Costs doubled",
    "hedged one day late": "Hedged one day late",
    "never hedged": "Never hedged",
    "entry every Friday": "One sale every Friday",
    "without Oct 2008 and Mar 2020": "Without October 2008 and March 2020",
}


def number(value: float, form: str) -> str:
    decimals = int(form.rstrip("+") or 0)
    text = f"{value:+.{decimals}f}" if form.endswith("+") else f"{value:.{decimals}f}"
    return text.replace("-", "−")


def fill(template: str, values: dict) -> str:
    def replace(match: re.Match) -> str:
        path, _, form = match.group(1).partition("|")
        value = values
        for key in path.split("."):
            value = value[key]
        return number(value, form or "0")

    return re.sub(r"\[\[([^\]]+)\]\]", replace, template)


def daily_paths(name: str) -> list[dict]:
    """What the broker sees at each close, in thousandths of a % of the amount covered."""
    paths = pd.read_csv(RESULTS / "account_SPY.csv.gz")
    paths = paths[(paths["position"] == name) & (paths["hedge"] == "black")]
    keys = {"g": "gain", "m": "minimal", "s": "strict", "c": "closing"}
    result = []
    for _, table in paths.groupby("entry"):
        inside = table.iloc[1:-1]  # from the day after entry to the day before expiry
        line = {k: (inside[v] * 1e5).round().astype(int).tolist() for k, v in keys.items()}
        line["need"] = [round(table[k].iloc[0], 5) for k in ("minimal", "strict")]
        result.append(line)
    return result


def trade_list(trades: pd.DataFrame, name: str) -> list[dict]:
    chosen = trades[trades["name"] == name]
    gain = (chosen["net"] / chosen["spot"] * 100).round(4)
    return [
        {"a": a, "b": b, "g": g}
        for a, b, g in zip(chosen["entry"], chosen["expiry"], gain, strict=True)
    ]


def main() -> None:
    study = json.loads((RESULTS / "study.json").read_text())
    margin = json.loads((RESULTS / "margin.json").read_text())
    trades = pd.read_csv(RESULTS / "trades_SPY.csv.gz")
    months = pd.read_csv(RESULTS / "months_SPY.csv")
    daily = pd.read_csv(RESULTS / "daily_SPY.csv.gz").set_index("date") * 100
    implied, realised = np.sqrt(months["implied"]) * 100, np.sqrt(months["realised"]) * 100
    gain = (months["implied"] - months["realised"]) / (2 * np.sqrt(months["implied"])) * 100

    crashes = []
    for entry, name in CRASHES.items():
        expiry = months.set_index("entry").loc[entry, "expiry"]
        path = daily.loc[entry:expiry].iloc[1:]
        crashes.append(
            {
                "name": name,
                "days": [entry, *path.index],
                "straddle": path["straddle"].round(3).tolist(),
                "protected": path["protected"].round(3).tolist(),
            }
        )
    fear = {row["level"]: row for row in study["fear"]}
    rules = {"main": study["tests"]["harvest"]} | study["robustness"]
    page = {
        "months": [
            {"a": a, "b": b, "v": round(v, 1), "r": round(r, 1), "p": round(p, 1)}
            if p == p
            else {"a": a, "b": b, "p": None}
            for a, b, v, r, p in zip(
                months["entry"], months["expiry"], implied, realised, gain, strict=True
            )
        ],
        "straddle": trade_list(trades, "straddle"),
        "protected": trade_list(trades, "protected"),
        "paths": {name: daily_paths(name) for name in ("straddle", "protected")},
        "crashes": crashes,
        "fear": [
            {"name": name, "priced": fear[k]["priced"], "happened": fear[k]["happened"]}
            for k, name in sorted(FALLS.items())
        ],
        "elsewhere": [
            {"name": name} | {k: e[k] for k in ("value", "low", "high", "from", "won", "worst")}
            for name, e in study["elsewhere"].items()
        ],
        "robust": [
            {"name": n, "value": rules[k]["value"], "t": rules[k]["t"]} for k, n in RULES.items()
        ],
    }
    harvest, insured = study["tests"]["harvest"]["value"], study["tests"]["insured"]["value"]
    alpha = study["risk"]["straddle_market_only"]["coefficients"]["alpha"]["value"]
    better = margin["hedge"]["SPY"]["straddle"]["minimum"]
    ten = next(x for x in margin["account"]["straddle_black"]["sizes"] if x["size"] == 10)
    five = next(x for x in margin["account"]["straddle_black"]["sizes"] if x["size"] == 5)
    values = study | {
        "better": better,
        "better_holm": margin["holm"],
        "other": {t: margin["hedge"][t]["straddle"]["minimum"] for t in ("QQQ", "IWM")},
        "ten_free": ten["ignored"]["yearly_growth"] * 100,
        "ten_minimal": ten["minimal"]["yearly_growth"] * 100,
        "ten_forced": ten["minimal"]["forced"],
        "ten_helped": ten["minimal"]["helped"] * 100,
        "ten_effect": ten["minimal"]["mean_effect"],
        "five_free": five["ignored"]["yearly_growth"] * 100,
        "five_strict": five["strict"]["yearly_growth"] * 100,
        "five_forced": five["strict"]["forced"],
        "pct_months": float((gain.dropna() > 0).mean() * 100),
        "median_points": float(gain.median()),
        "worst_points": float(-gain.min()),
        "months_erased": float(-gain.min() / gain.median()),
        "market_share": (1 - alpha / harvest) * 100,
        "insurance_share": (1 - insured / harvest) * 100,
        "half_lost_10": next(r for r in study["leverage"]["straddle"] if r["level"] == 10)[
            "half_lost"
        ]
        * 100,
        "count10": fear[0.9]["count"],
        "n10": fear[0.9]["n"],
        "t10": fear[0.9]["gap"]["t"],
        "since10": fear[0.9]["since_1928"] * 100,
        "n_trades": len(page["straddle"]),
    }
    template = (ROOT / "studies" / "report_template.html").read_text()
    data = json.dumps(page, ensure_ascii=False, separators=(",", ":"))
    output = ROOT / "docs" / "index.html"
    output.write_text(fill(template, values).replace("/*DATA*/", data))
    print(output, f"{output.stat().st_size / 1000:.0f} kB")


if __name__ == "__main__":
    main()
