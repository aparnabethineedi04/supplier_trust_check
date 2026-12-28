"""Step 5. Compare the points score with machine learning, also on registration years it never saw.

New suppliers will come from registration years that no old data covers. So every year from 2010 to
2019 is left out once. The model is trained again and the points are set again without that year.
"""

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from config import COMPANIES, OUTPUTS, SEED
from scoring import CAPITAL_ORDER, CAPITAL_POINTS, FILING_POINTS, YOUNG_POINTS, add_points
from weights import to_points, typical_weights, weights_by_year

TEST_YEARS = range(2010, 2020)
TOP = 0.10
MACHINE, POINTS = "Machine learning", "Points score"
FINAL = {
    "filing_points": FILING_POINTS,
    "capital_points": CAPITAL_POINTS,
    "young_points": YOUNG_POINTS,
}

COLUMNS = [
    "filing",
    "years_behind",
    "age",
    "paid_up",
    "authorised",
    "company_class",
    "activity",
    "state",
    "free_email",
    "same_email",
    "same_address",
    "closed_at_address",
]


def machine_learning(learn: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
    model = lgb.LGBMClassifier(
        n_estimators=300,
        learning_rate=0.06,
        num_leaves=63,
        min_child_samples=200,
        subsample=0.8,
        subsample_freq=1,
        colsample_bytree=0.8,
        random_state=SEED,
        deterministic=True,
        force_row_wise=True,
        verbose=-1,
    )
    model.fit(learn[COLUMNS], learn["closed"])
    return model.predict_proba(test[COLUMNS])[:, 1]


def all_risks(test: pd.DataFrame, machine: np.ndarray, points: dict) -> dict:
    only_accounts = points | {"capital_points": dict.fromkeys(CAPITAL_ORDER, 0), "young_points": 0}
    return {
        MACHINE: machine,
        POINTS: add_points(test, **points).to_numpy(),
        "Accounts only": add_points(test, **only_accounts).to_numpy(),
        "Capital only": -test["paid_up"].to_numpy(),
    }


def share_found(closed: np.ndarray, risk: np.ndarray, rng) -> float:
    """Share of all closures among the riskiest 10%. Equal risks are drawn at random."""
    order = np.lexsort((rng.random(len(closed)), -risk))
    return closed[order[: int(len(closed) * TOP)]].sum() / closed.sum()


def rate(name: str, test: pd.DataFrame, risks: dict, rng, keep=None) -> list:
    keep = np.ones(len(test), dtype=bool) if keep is None else keep
    closed = test["closed"].to_numpy()[keep]
    return [
        {
            "test": name,
            "model": model,
            "companies": len(closed),
            "closure_rate": closed.mean(),
            "ranking_quality": roc_auc_score(closed, risk[keep]),
            "found_in_top_10": share_found(closed, risk[keep], rng),
        }
        for model, risk in risks.items()
    ]


if __name__ == "__main__":
    companies = pd.read_parquet(COMPANIES)
    text = companies[["filing", "capital"]]
    for column in ("filing", "company_class", "activity", "state"):
        companies[column] = companies[column].astype("category")
    learning, test = companies[companies["learning"]], companies[~companies["learning"]]
    by_year = weights_by_year(learning.assign(**text.loc[learning.index]))
    rng = np.random.default_rng(SEED)

    risks = all_risks(test.assign(**text.loc[test.index]), machine_learning(learning, test), FINAL)
    year = test["registration_year"].to_numpy()
    rows = rate("All companies", test, risks, rng)
    rows += rate("All companies without 2017", test, risks, rng, year != 2017)
    for y in TEST_YEARS:
        rows += rate(f"{y} known", test, risks, rng, year == y)
        rest, new = learning[learning["registration_year"] != y], test[year == y]
        points = to_points(typical_weights(by_year.drop(columns=y)))
        machine = machine_learning(rest, new)
        rows += rate(
            f"{y} left out", new, all_risks(new.assign(**text.loc[new.index]), machine, points), rng
        )
        print(f"registration year {y} done", flush=True)
    young = (test["age"] < 3).to_numpy()
    rows += rate("Younger than 3 years", test, risks, rng, young)
    rows += rate("3 years or older", test, risks, rng, ~young)
    results = pd.DataFrame(rows)
    results.round(4).to_csv(OUTPUTS / "model_comparison.csv", index=False)

    quality = results.pivot(index="test", columns="model", values="ranking_quality")
    known, left_out = quality.filter(like="known", axis=0), quality.filter(like="left out", axis=0)
    overall = pd.DataFrame(
        {
            "all_companies": quality.loc["All companies"],
            "typical_year_known": known.median(),
            "typical_year_left_out": left_out.median(),
            "worst_year_left_out": left_out.min(),
        }
    ).sort_values("all_companies", ascending=False)
    overall.round(4).to_csv(OUTPUTS / "model_summary.csv")
    print("\n", left_out.round(2).to_string(), "\n\n", overall.round(3).to_string())
    print(
        "\n",
        results.pivot(index="test", columns="model", values="found_in_top_10").round(2).to_string(),
    )
