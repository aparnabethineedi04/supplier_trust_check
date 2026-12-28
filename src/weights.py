"""Measure how much every sign counts, one registration year at a time.

A logistic regression per registration year gives each sign a weight (natural logarithm of the odds
ratio) next to the state of the accounts and the paid up capital. The typical weight is the median
over the years, so a single unusual year cannot decide it.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from scoring import (
    CAPITAL_ORDER,
    NEVER,
    ONE_LATE,
    SILENT,
    TOO_NEW,
    TWO_LATE,
    UP_TO_DATE,
    YOUNG_YEARS,
)

YEARS = range(2000, 2020)
SMALLEST_GROUP = 100  # companies with the sign in one registration year
START = "Accounts up to date, capital above ₹1 crore"

FILING_SIGNS = {
    ONE_LATE: "Accounts one year behind",
    TWO_LATE: "Accounts two years behind",
    SILENT: "Accounts three or more years behind",
    NEVER: "Never filed accounts",
    TOO_NEW: "Under 2 years old, no accounts yet",
}
CAPITAL_SIGNS = {
    CAPITAL_ORDER[0]: "Paid up capital up to ₹1 lakh",
    CAPITAL_ORDER[1]: "Paid up capital ₹1 to 10 lakh",
    CAPITAL_ORDER[2]: "Paid up capital ₹10 lakh to 1 crore",
}
YOUNG = "Younger than 10 years"


def main_signs(c: pd.DataFrame) -> pd.DataFrame:
    """One column per sign, True for the companies that show it."""
    columns = {name: c["filing"] == state for state, name in FILING_SIGNS.items()}
    columns |= {name: c["capital"] == group for group, name in CAPITAL_SIGNS.items()}
    return pd.DataFrame(columns, index=c.index)


def fit(signs: pd.DataFrame, closed: pd.Series) -> pd.Series:
    """Weights of all signs that enough companies show."""
    used = signs.loc[:, signs.sum() >= SMALLEST_GROUP].astype(float)
    model = LogisticRegression(C=10, max_iter=1000).fit(used, closed.astype(int))
    return pd.Series({START: model.intercept_[0], **dict(zip(used.columns, model.coef_[0]))})


def weights_by_year(c: pd.DataFrame, extra: dict | None = None) -> pd.DataFrame:
    """Rows are signs, columns are registration years. Extra signs are added one at a time."""
    table = {}
    for year in YEARS:
        part = c[c["registration_year"] == year]
        if part.empty:
            continue
        signs = main_signs(part)
        table[year] = fit(signs, part["closed"]).to_dict()
        for name, has_sign in (extra or {}).items():
            with_extra = fit(signs.assign(**{name: has_sign[part.index]}), part["closed"])
            table[year][name] = with_extra.get(name, np.nan)
    return pd.DataFrame(table)


def typical_weights(by_year: pd.DataFrame) -> pd.Series:
    """Median over the years. Age is the difference between the starting levels."""
    typical = by_year.median(axis=1)
    start = by_year.loc[START]
    young = start.index > max(YEARS) - YOUNG_YEARS
    typical[YOUNG] = start[young].median() - start[~young].median()
    return typical.drop(START)


def average_weights(c: pd.DataFrame) -> pd.Series:
    """The usual way: one regression on all companies together."""
    signs = main_signs(c).assign(**{YOUNG: c["age"] < YOUNG_YEARS})
    return fit(signs, c["closed"]).drop(START)


def to_points(weights: pd.Series) -> dict:
    """One point for every doubling of the odds, nothing for signs that lower them."""
    points = (weights / np.log(2)).round().clip(lower=0).astype(int)
    return {
        "filing_points": {UP_TO_DATE: 0}
        | {state: int(points.get(name, 0)) for state, name in FILING_SIGNS.items()},
        "capital_points": {CAPITAL_ORDER[3]: 0}
        | {group: int(points[name]) for group, name in CAPITAL_SIGNS.items()},
        "young_points": int(points[YOUNG]),
    }
