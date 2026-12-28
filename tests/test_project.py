"""Checks on the score and on the saved results. Run with: pytest"""

import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from scoring import (  # noqa: E402
    BAND_ORDER,
    CAPITAL_POINTS,
    FILING_POINTS,
    NEVER,
    NO_RECENT_ACCOUNTS,
    ONE_LATE,
    SILENT,
    TOO_NEW,
    TWO_LATE,
    UP_TO_DATE,
    YOUNG_POINTS,
    add_points,
    capital_group,
    filing_status,
    last_due_year_end,
    risk_band,
)
from step6_worth_checking import value_of_check  # noqa: E402
from weights import CAPITAL_SIGNS, FILING_SIGNS, START, to_points, typical_weights  # noqa: E402

REPORT = ROOT / "powerbi" / "data"
OUT = ROOT / "outputs"
CHECK = date(2020, 1, 31)


def status(last, registered):
    dates = [pd.Series(pd.to_datetime([value])) for value in (last, registered)]
    return filing_status(*dates, CHECK).iloc[0]


def test_accounts_are_due_from_december():
    assert last_due_year_end(date(2026, 11, 30)) == date(2025, 3, 31)
    assert last_due_year_end(date(2026, 12, 1)) == date(2026, 3, 31)


@pytest.mark.parametrize(
    "last, registered, expected",
    [
        ("2019-03-31", "2001-05-01", UP_TO_DATE),
        ("2018-03-31", "2001-05-01", ONE_LATE),
        ("2017-03-31", "2001-05-01", TWO_LATE),
        ("2015-03-31", "2001-05-01", SILENT),
        (None, "2019-06-01", TOO_NEW),
        (None, "2016-06-01", NEVER),
    ],
)
def test_state_of_the_accounts(last, registered, expected):
    assert status(last, registered) == expected


def test_capital_limits_belong_to_the_lower_group():
    groups = capital_group(pd.Series([0, 100_000, 100_001, 1_000_000, 10_000_000, 10_000_001]))
    assert groups.tolist() == [
        "Up to ₹1 lakh",
        "Up to ₹1 lakh",
        "₹1 to 10 lakh",
        "₹1 to 10 lakh",
        "₹10 lakh to 1 crore",
        "Above ₹1 crore",
    ]


def test_points_and_bands_of_three_known_companies():
    three = pd.DataFrame(
        {
            "filing": [UP_TO_DATE, TWO_LATE, NEVER],
            "capital": ["Above ₹1 crore", "Up to ₹1 lakh", "₹1 to 10 lakh"],
            "age": [25.0, 3.0, 12.0],
        }
    )
    points = add_points(three)
    assert points.tolist() == [0, 7, 2]
    assert risk_band(points).tolist() == ["Low", "High", "Low"]


def test_one_odd_year_cannot_decide_a_point():
    years = range(2000, 2020)
    weights = pd.DataFrame(
        0.0, index=[*FILING_SIGNS.values(), *CAPITAL_SIGNS.values(), START], columns=years
    )
    weights.loc["Never filed accounts", 2017] = 3.1
    assert to_points(typical_weights(weights))["filing_points"][NEVER] == 0
    weights.loc["Never filed accounts"] = 3.1
    assert to_points(typical_weights(weights))["filing_points"][NEVER] == 4


def test_published_points_follow_from_the_measured_weights():
    by_year = pd.read_csv(OUT / "weights_by_year.csv", index_col="sign").rename(columns=int)
    points = to_points(typical_weights(by_year))
    assert points["filing_points"] == FILING_POINTS
    assert points["capital_points"] == CAPITAL_POINTS
    assert points["young_points"] == YOUNG_POINTS


def test_a_check_pays_off_only_when_the_loss_is_large_enough():
    assert value_of_check(0.05, 100_000) > 0 > value_of_check(0.01, 100_000)


def test_no_company_number_appears_twice():
    checks = pd.read_csv(OUT / "data_checks.csv").set_index("check")["result"]
    assert checks["2020 copy, repeated company numbers"] == 0
    assert checks["2026 copy, repeated company numbers"] == 0


def test_register_agrees_with_published_figures():
    gap = pd.read_csv(OUT / "comparison_with_publication.csv")["difference"].abs()
    assert len(gap) == 35 and gap.mean() < 1 and gap.max() < 5


def test_report_tables_agree_with_each_other_and_with_sql():
    companies = pd.read_csv(REPORT / "fact_companies.csv")
    selected = pd.read_csv(OUT / "company_selection.csv")["left"].iloc[-1]
    q01 = pd.read_csv(OUT / "sql" / "q01.csv").set_index("situation_2026")["companies"]
    assert companies["companies"].sum() == selected == q01.sum()
    assert companies["closed"].sum() == q01["Closed"]
    assert companies["insolvent"].sum() == q01["Insolvent"]
    tested = (
        pd.read_csv(REPORT / "fact_score_test.csv").groupby("points")[["companies", "closed"]].sum()
    )
    score = pd.read_csv(OUT / "score_by_points.csv").set_index("points")[["companies", "closed"]]
    assert tested.equals(score)


def test_more_points_mean_more_closures():
    rates = pd.read_csv(OUT / "score_by_points.csv").sort_values("points")["closure_rate"]
    assert rates.is_monotonic_increasing


@pytest.mark.parametrize("column", ["state", "activity", "registration_year"])
def test_risk_order_holds_everywhere(column):
    rates = pd.read_csv(OUT / f"score_by_{column}.csv")[BAND_ORDER]
    assert (rates["Low"] < rates["Medium"]).all() and (rates["Medium"] < rates["High"]).all()


def test_report_holds_nothing_that_names_a_company():
    for path in REPORT.glob("*.csv"):
        text = path.read_text(encoding="utf-8")
        assert "@" not in text
        assert not pd.Series([text]).str.contains(r"[LU]\d{5}[A-Z]{2}\d{4}[A-Z]{3}\d{6}").any()


def workbook():
    book = load_workbook(ROOT / "excel" / "supplier_check.xlsx", data_only=True)
    if book["Supplier check"]["H4"].value is None:
        pytest.skip("open and save the workbook once in Excel, then run this test again")
    return book


def test_excel_tool_gives_the_same_points_as_python():
    sheet = workbook()["Supplier check"]
    names = ["start", "last", "paid", "money", "filing", "capital", "points", "band"]
    t = pd.DataFrame([[c.value for c in row] for row in sheet["C13:J19"]], columns=names)
    day = sheet["D4"].value.date()
    start = pd.to_datetime(t["start"])
    facts = pd.DataFrame(
        {
            "filing": filing_status(pd.to_datetime(t["last"]), start, day),
            "capital": capital_group(t["paid"].astype(float)),
            "age": (pd.Timestamp(day) - start).dt.days / 365.25,
        }
    )
    points = add_points(facts)
    assert facts["filing"].tolist() == t["filing"].tolist()
    assert facts["capital"].tolist() == t["capital"].tolist()
    assert points.tolist() == t["points"].tolist()
    known = ~facts["filing"].isin(NO_RECENT_ACCOUNTS)
    assert risk_band(points)[known].tolist() == t["band"][known].tolist()
    assert set(t["band"][~known]) == {"Unknown"}


def test_excel_tool_has_no_errors():
    book = workbook()
    for sheet in book:
        for row in sheet.iter_rows(values_only=True):
            assert not any(isinstance(v, str) and v.startswith("#") for v in row)
    assert [book["Checks"][f"D{r}"].value for r in range(5, 10)] == ["OK"] * 5
