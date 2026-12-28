"""Step 3. Test the warning signs people use. Only the learning half of the companies is used.

Plain comparison: companies with the sign against companies without it.
Fair comparison: companies with the same accounts and capital in the same registration year.
"""

import numpy as np
import pandas as pd

from config import COMPANIES, OUTPUTS
from scoring import CAPITAL_ORDER, FILING_ORDER, UP_TO_DATE, YOUNG_YEARS
from weights import CAPITAL_SIGNS, FILING_SIGNS, YOUNG, main_signs, typical_weights, weights_by_year


def other_signs(c: pd.DataFrame) -> dict:
    return {
        "One person company": c["one_person"],
        "Free email address such as Gmail": c["free_email"],
        "A closed company at the same address": c["closed_at_address"] > 0,
        "Address shared with 10 or more others": c["same_address"] > 10,
        "Building shared with 10 or more others": c["same_building"] > 10,
    }


def odds(closed: pd.Series) -> float:
    return closed.mean() / (1 - closed.mean())


def compare(c: pd.DataFrame, extra: dict, by_year: pd.DataFrame) -> pd.DataFrame:
    """Accounts are compared with accounts up to date, capital with the largest group."""
    signs = main_signs(c).assign(**extra, **{YOUNG: c["age"] < YOUNG_YEARS})
    typical = typical_weights(by_year)
    rows = []
    for name in signs:
        without = ~signs[name]
        if name in FILING_SIGNS.values():
            without = c["filing"] == UP_TO_DATE
        elif name in CAPITAL_SIGNS.values():
            without = c["capital"] == CAPITAL_ORDER[-1]
        closed_with, closed_without = c.loc[signs[name], "closed"], c.loc[without, "closed"]
        rows.append(
            {
                "sign": name,
                "companies_with_sign": len(closed_with),
                "closed_with_sign": closed_with.mean(),
                "closed_without_sign": closed_without.mean(),
                "plain_odds": odds(closed_with) / odds(closed_without),
                "fair_odds": np.exp(typical[name]),
            }
        )
    return pd.DataFrame(rows).sort_values("fair_odds", ascending=False)


def closure_by_fact(c: pd.DataFrame) -> pd.DataFrame:
    age = (c["age"] < YOUNG_YEARS).map({True: "Under 10 years", False: "10 years or more"})
    facts = {
        "Accounts": (c["filing"], FILING_ORDER),
        "Paid up capital": (c["capital"], CAPITAL_ORDER),
        "Age": (age, ["10 years or more", "Under 10 years"]),
    }
    parts = []
    for fact, (group, order) in facts.items():
        part = c.groupby(group)["closed"].agg(companies="size", closed="mean").reindex(order)
        parts.append(part.rename_axis("group").reset_index().assign(fact=fact))
    return pd.concat(parts)[["fact", "group", "companies", "closed"]]


if __name__ == "__main__":
    companies = pd.read_parquet(COMPANIES)
    learning = companies[companies["learning"]]

    extra = other_signs(learning)
    by_year = weights_by_year(learning, extra)
    by_year.round(4).to_csv(OUTPUTS / "weights_by_year.csv", index_label="sign")
    signs = compare(learning, extra, by_year)
    signs.round(4).to_csv(OUTPUTS / "warning_signs.csv", index=False)
    print(signs.round(2).to_string(index=False))

    facts = closure_by_fact(learning)
    facts.round(4).to_csv(OUTPUTS / "closure_by_fact.csv", index=False)
    print("\n", facts.round(3).to_string(index=False))

    recent = companies[companies["registration_year"].between(2010, 2019)]
    table = recent.pivot_table(
        index="filing", columns="registration_year", values="closed", aggfunc=["mean", "size"]
    ).reindex(FILING_ORDER)
    share = table["mean"].where(table["size"] >= 100)
    share.round(4).to_csv(OUTPUTS / "closure_by_filing_and_year.csv")
    print("\n", share.astype(float).round(2).to_string())
