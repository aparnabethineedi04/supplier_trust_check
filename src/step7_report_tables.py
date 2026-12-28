"""Step 7. Small tables for Power BI. No company name, number, email or address leaves this project."""

import numpy as np
import pandas as pd

from config import COMPANIES, OUTPUTS, POWERBI_DATA, SEED
from scoring import (
    BAND_ORDER,
    CAPITAL_ORDER,
    CAPITAL_POINTS,
    FILING_ORDER,
    FILING_POINTS,
    HIGH_FROM,
    MEDIUM_FROM,
    MOST_POINTS,
)
from step6_worth_checking import MONEY_AT_RISK

STATE_NAMES = {
    "Orissa": "Odisha",
    "Chattisgarh": "Chhattisgarh",
    "Uttaranchal": "Uttarakhand",
    "Pondicherry": "Puducherry",
}
SMALLEST_STATE = 1000  # smaller states and territories are shown together

ACTIVITY_NAMES = {
    "Real estate renting and business activities": "Business services and real estate",
    "Manufacturing": "Manufacturing",
    "Wholesale and retail trade": "Wholesale and retail trade",
    "Construction": "Construction",
    "Financial intermediation": "Finance",
    "Agriculture & allied": "Agriculture",
    "Transport storage and communications": "Transport and storage",
    "Health and social work": "Health",
    "Hotels and restaurants": "Hotels and restaurants",
    "Education": "Education",
}
AGES = {
    "Under 2 years": 2,
    "2 to 5 years": 5,
    "5 to 10 years": 10,
    "10 to 20 years": 20,
    "20 years or more": 999,
}


def activity_name(text: str) -> str:
    return next((name for start, name in ACTIVITY_NAMES.items() if text.startswith(start)), "Other")


def lookup(values: list, name: str, **more) -> pd.DataFrame:
    return pd.DataFrame({f"{name}_id": range(1, len(values) + 1), name: values, **more})


def save(table: pd.DataFrame, name: str):
    table.to_csv(POWERBI_DATA / f"{name}.csv", index=False)
    print(f"{name:20} {len(table):>7,} rows")


def example_list(c: pd.DataFrame) -> pd.DataFrame:
    """1,000 companies drawn at random from the test half, without anything that names them."""
    rng = np.random.default_rng(SEED)
    s = c[~c["learning"]].sample(1000, random_state=SEED).reset_index(drop=True)
    s = s.iloc[np.lexsort((rng.random(len(s)), -s["points"]))].reset_index(drop=True)
    return pd.DataFrame(
        {
            "check_first": range(1, len(s) + 1),
            "supplier": [f"Supplier {n:04d}" for n in rng.permutation(len(s)) + 1],
            "state_id": s["state_id"],
            "accounts": s["filing"],
            "paid_up_capital": s["capital"],
            "age_years": s["age"].astype(int),
            "points": s["points"],
            "closed": s["closed"].astype(int),
            "status_2026": np.select(
                [s["closed"], s["insolvent"], s["status_2026"] == "Active"],
                ["Closed", "Insolvent", "Active"],
                "Other",
            ),
        }
    )


if __name__ == "__main__":
    c = pd.read_parquet(COMPANIES)
    c["state"] = c["state"].replace(STATE_NAMES)
    size = c["state"].value_counts()
    c["state"] = c["state"].where(c["state"].map(size) >= SMALLEST_STATE, "Other")
    work_names = {a: activity_name(a) for a in c["activity"].dropna().unique()}
    c["activity"] = c["activity"].map(work_names).fillna("Other")
    c["age_group"] = pd.cut(c["age"], [-1, *AGES.values()], right=False, labels=list(AGES)).astype(
        str
    )
    c["still_active"] = c["status_2026"] == "Active"

    order = [s for s in c["state"].value_counts().index if s != "Other"] + ["Other"]
    states = lookup(order, "state")
    work = [a for a in c["activity"].value_counts().index if a != "Other"] + ["Other"]
    activities = lookup(work, "activity")
    filing = lookup(
        FILING_ORDER, "accounts", accounts_points=[FILING_POINTS[f] for f in FILING_ORDER]
    )
    capital = lookup(
        CAPITAL_ORDER, "capital", capital_points=[CAPITAL_POINTS[k] for k in CAPITAL_ORDER]
    )
    ages = lookup(list(AGES), "age_group")
    for table, column in ((states, "state"), (activities, "activity"), (ages, "age_group")):
        c[f"{column}_id"] = c[column].map(table.set_index(column)[f"{column}_id"])
    c["accounts_id"] = c["filing"].map(filing.set_index("accounts")["accounts_id"])
    c["capital_id"] = c["capital"].map(capital.set_index("capital")["capital_id"])

    save(states, "dim_state")
    save(activities, "dim_activity")
    save(filing, "dim_accounts")
    save(capital, "dim_capital")
    save(ages, "dim_age")
    points = pd.DataFrame({"points": range(MOST_POINTS + 1)})
    points["band"] = np.select(
        [points["points"] >= HIGH_FROM, points["points"] >= MEDIUM_FROM], ["High", "Medium"], "Low"
    )
    points["band_order"] = points["band"].map(BAND_ORDER.index) + 1
    save(points, "dim_points")

    sums = dict(
        companies=("closed", "size"),
        closed=("closed", "sum"),
        insolvent=("insolvent", "sum"),
        still_active=("still_active", "sum"),
    )
    keys = ["state_id", "activity_id", "accounts_id", "capital_id", "age_group_id", "points"]
    save(c.groupby(keys).agg(**sums).reset_index(), "fact_companies")

    recent = c[c["registration_year"].between(2010, 2019)]
    by_year = recent.groupby(["state_id", "accounts_id", "registration_year"]).agg(
        companies=("closed", "size"), closed=("closed", "sum")
    )
    save(by_year.reset_index(), "fact_registration_year")

    test = c[~c["learning"]]
    tested = test.groupby(["state_id", "points"]).agg(
        companies=("closed", "size"), closed=("closed", "sum")
    )
    save(tested.reset_index(), "fact_score_test")
    save(example_list(c), "supplier_list")

    signs = pd.read_csv(OUTPUTS / "warning_signs.csv")
    signs = signs[~signs["sign"].str.startswith("Building")]  # says the same as the address
    save(signs.assign(sign_order=range(1, len(signs) + 1)), "warning_signs")

    models = pd.read_csv(OUTPUTS / "model_comparison.csv")
    models = models[models["test"].str.endswith("left out") & (models["model"] != "Capital only")]
    models.insert(0, "registration_year", models["test"].str[:4])
    save(models.drop(columns="test"), "model_test")

    lists = pd.read_csv(OUTPUTS / "supplier_lists.csv")
    lists = lists[
        (lists["suppliers"] == "Any company") & (lists["method"] != "Points from a plain average")
    ]
    lists = lists.drop(columns="suppliers")
    save(lists, "list_test")

    save(pd.DataFrame({"money_at_risk": MONEY_AT_RISK}), "choice_money")
    save(pd.DataFrame({"cost_of_check": [500, 1_000, 2_000, 5_000]}), "choice_cost")
    save(pd.DataFrame({"share_saved": [0.25, 0.5, 0.75]}), "choice_saved")

    example = pd.read_csv(POWERBI_DATA / "supplier_list.csv")
    print(
        "example list:",
        example["closed"].sum(),
        "closed,",
        example["closed"][:100].sum(),
        "in the first 100",
    )
