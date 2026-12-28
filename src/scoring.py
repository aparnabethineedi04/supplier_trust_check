"""The points score. Three facts, each free to look up in the company register."""

from datetime import date

import numpy as np
import pandas as pd

UP_TO_DATE = "Up to date"
TOO_NEW = "Under 2 years, none yet"
ONE_LATE = "One year behind"
TWO_LATE = "Two years behind"
SILENT = "Three or more years behind"
NEVER = "Never filed"
FILING_ORDER = [UP_TO_DATE, TOO_NEW, ONE_LATE, TWO_LATE, SILENT, NEVER]
NO_RECENT_ACCOUNTS = [SILENT, NEVER]  # asked for accounts by rule, whatever the points say

LAKH = 100_000
CRORE = 100 * LAKH
CAPITAL_LIMITS = [1 * LAKH, 10 * LAKH, 1 * CRORE]
CAPITAL_ORDER = ["Up to ₹1 lakh", "₹1 to 10 lakh", "₹10 lakh to 1 crore", "Above ₹1 crore"]

# These points are the result of step 3. One point stands for about twice the odds of closing.
FILING_POINTS = {UP_TO_DATE: 0, TOO_NEW: 1, ONE_LATE: 2, TWO_LATE: 3, SILENT: 0, NEVER: 0}
CAPITAL_POINTS = dict(zip(CAPITAL_ORDER, [3, 2, 1, 0]))
YOUNG_YEARS = 10
YOUNG_POINTS = 1
MOST_POINTS = 7

BAND_ORDER = ["Low", "Medium", "High"]
MEDIUM_FROM = 3
HIGH_FROM = 5


def last_due_year_end(check_date: date) -> date:
    """Accounts to 31 March are due by the end of November of the same year."""
    year = check_date.year if check_date.month == 12 else check_date.year - 1
    return date(year, 3, 31)


def years_behind(last_accounts: pd.Series, check_date: date) -> pd.Series:
    """Whole years between the newest filed accounts and the newest accounts that were due."""
    gap = (pd.Timestamp(last_due_year_end(check_date)) - last_accounts).dt.days
    return (gap // 365).clip(lower=0)


def filing_status(last_accounts: pd.Series, registered: pd.Series, check_date: date) -> pd.Series:
    behind = years_behind(last_accounts, check_date)
    new = registered > pd.Timestamp(check_date) - pd.DateOffset(years=2)
    status = np.select(
        [behind == 0, behind == 1, behind == 2, behind >= 3, new],
        [UP_TO_DATE, ONE_LATE, TWO_LATE, SILENT, TOO_NEW],
        default=NEVER,
    )
    return pd.Series(status, index=last_accounts.index)


def capital_group(paid_up: pd.Series) -> pd.Series:
    limits = [-np.inf, *CAPITAL_LIMITS, np.inf]
    return pd.cut(paid_up, limits, labels=CAPITAL_ORDER).astype(str)


def add_points(companies: pd.DataFrame, filing_points=None, capital_points=None, young_points=None):
    """Needs the columns filing, capital and age. Without other points the final score is used."""
    filing_points = FILING_POINTS if filing_points is None else filing_points
    capital_points = CAPITAL_POINTS if capital_points is None else capital_points
    young_points = YOUNG_POINTS if young_points is None else young_points
    return (
        companies["filing"].map(filing_points)
        + companies["capital"].map(capital_points)
        + (companies["age"] < YOUNG_YEARS) * young_points
    ).astype(int)


def risk_band(points: pd.Series) -> pd.Series:
    names = np.select([points >= HIGH_FROM, points >= MEDIUM_FROM], ["High", "Medium"], "Low")
    return pd.Series(names, index=points.index)
