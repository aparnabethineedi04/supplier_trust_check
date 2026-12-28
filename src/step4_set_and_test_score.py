"""Step 4. Turn the weights into points and test them on the half that was never used."""

import numpy as np
import pandas as pd

from config import COMPANIES, OUTPUTS, SEED, YEARS_BETWEEN
from scoring import (
    BAND_ORDER,
    CAPITAL_POINTS,
    FILING_POINTS,
    NEVER,
    NO_RECENT_ACCOUNTS,
    ONE_LATE,
    TWO_LATE,
    YOUNG_POINTS,
    add_points,
)
from weights import YEARS, average_weights, to_points, typical_weights, weights_by_year

LIST_SIZE = 1000
LISTS = 2000
CHECKS = [50, 100, 150, 200, 300, 400, 500]


def summary(c: pd.DataFrame, by: str) -> pd.DataFrame:
    table = c.groupby(by).agg(
        companies=("closed", "size"),
        closed=("closed", "sum"),
        closure_rate=("closed", "mean"),
        insolvency_rate=("insolvent", "mean"),
    )
    table["yearly_rate"] = 1 - (1 - table["closure_rate"]) ** (1 / YEARS_BETWEEN)
    table["share_of_companies"] = table["companies"] / table["companies"].sum()
    table["share_of_closures"] = table["closed"] / table["closed"].sum()
    return table


def supplier_lists(c: pd.DataFrame, orders: dict, rng) -> pd.DataFrame:
    """Draw many lists of 1,000 suppliers, check the riskiest first and count the closures found."""
    closed = c["closed"].to_numpy()
    orders = {name: np.asarray(risk, dtype=float) for name, risk in orders.items()}
    found = {name: [] for name in orders}
    in_list = []
    for _ in range(LISTS):
        pick = rng.integers(0, len(c), LIST_SIZE)
        tie = rng.random(LIST_SIZE)  # equal risks are checked in random order
        in_list.append(closed[pick].sum())
        for name, risk in orders.items():
            order = pick[np.lexsort((tie, -risk[pick]))]
            found[name].append(closed[order].cumsum()[np.array(CHECKS) - 1])
    parts = []
    for name, counts in found.items():
        low, high = np.percentile(counts, [5, 95], axis=0)
        part = {"method": name, "checks": CHECKS, "closures_found": np.mean(counts, axis=0)}
        parts.append(pd.DataFrame({**part, "low": low, "high": high}))
    return pd.concat(parts).assign(closures_in_list=np.mean(in_list))


def set_points(learning: pd.DataFrame) -> tuple[dict, dict]:
    """Points from the typical year, and what a plain average over all companies would give."""
    by_year = weights_by_year(learning)
    chosen, average = to_points(typical_weights(by_year)), to_points(average_weights(learning))
    changed = [
        year for year in YEARS if to_points(typical_weights(by_year.drop(columns=year))) != chosen
    ]
    print("points change when this year is left out:", changed or "none")
    return chosen, average


if __name__ == "__main__":
    companies = pd.read_parquet(COMPANIES)
    learning = companies[companies["learning"]]
    test = companies[~companies["learning"]]

    chosen, average = set_points(learning)
    final = (FILING_POINTS, CAPITAL_POINTS, YOUNG_POINTS)
    assert tuple(chosen.values()) == final, "scoring.py does not hold the measured points"
    print("points for never filed:", chosen["filing_points"][NEVER], "| with a plain average:",
          average["filing_points"][NEVER])  # fmt: skip

    by_points = summary(test, "points")
    by_points.round(6).to_csv(OUTPUTS / "score_by_points.csv")
    by_band = summary(test, "band").reindex(BAND_ORDER)
    by_band.round(6).to_csv(OUTPUTS / "score_by_band.csv")
    print("\n", by_points.round(3).to_string(), "\n\n", by_band.round(3).to_string())

    # does the order low, medium, high hold everywhere?
    for column in ("state", "activity", "registration_year"):
        table = test.pivot_table(
            index=column, columns="band", values="closed", aggfunc=["mean", "size"]
        )
        rate = table["mean"][BAND_ORDER][(table["size"] >= 200).all(axis=1)]
        rate.round(4).to_csv(OUTPUTS / f"score_by_{column}.csv")
        ordered = (rate["Low"] < rate["Medium"]) & (rate["Medium"] < rate["High"])
        print(f"\n{column}: order holds in {ordered.sum()} of {len(rate)}")
        if not ordered.all():
            print(rate[~ordered].round(3).to_string())

    groups = {
        "Any company": test,
        "Any company, without the year 2017": test[test["registration_year"] != 2017],
        "3 years or older, filed before": test[(test["age"] >= 3) & test["last_accounts"].notna()],
        "Capital above ₹10 lakh": test[test["paid_up"] > 1_000_000],
    }
    rng = np.random.default_rng(SEED)
    lists = []
    for name, group in groups.items():
        orders = {
            "Points score": group["points"],
            "Points from a plain average": add_points(group, **average),
            "Late accounts first": group["filing"].map({ONE_LATE: 1, TWO_LATE: 2}).fillna(0),
            "Smallest capital first": -group["paid_up"],
            "Random": np.zeros(len(group)),
        }
        lists.append(supplier_lists(group, orders, rng).assign(suppliers=name))
    lists = pd.concat(lists)
    lists.round(2).to_csv(OUTPUTS / "supplier_lists.csv", index=False)
    print("\n", lists[lists["checks"] == 100].round(1).to_string(index=False))

    silent = companies[companies["filing"].isin(NO_RECENT_ACCOUNTS + [TWO_LATE])]
    print(f"\nactive in 2020 without accounts for two or more years: {len(silent):,}")
