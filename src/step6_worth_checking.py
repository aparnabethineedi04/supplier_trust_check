"""Step 6. Decide who is worth a check. The rupee values are assumptions and can be changed."""

import pandas as pd

from config import OUTPUTS

COST_OF_CHECK = 1_000  # rupees for one supplier: about an hour of work and a few documents
SHARE_SAVED = 0.5  # part of the loss that a check prevents
MONEY_AT_RISK = [25_000, 50_000, 75_000, 100_000, 250_000, 500_000]  # usual advance per supplier


def value_of_check(yearly_rate, money_at_risk):
    """Loss avoided in one year minus the cost of the check."""
    return yearly_rate * money_at_risk * SHARE_SAVED - COST_OF_CHECK


if __name__ == "__main__":
    score = pd.read_csv(OUTPUTS / "score_by_points.csv")
    value = score[["points", "companies", "yearly_rate"]].copy()
    for money in MONEY_AT_RISK:
        value[f"at_risk_{money}"] = value_of_check(score["yearly_rate"], money)
    value.round(4).to_csv(OUTPUTS / "value_of_check.csv", index=False)

    rows = []
    for money in MONEY_AT_RISK:
        worth = score[value_of_check(score["yearly_rate"], money) > 0]
        rows.append(
            {
                "money_at_risk": money,
                "check_from_points": worth["points"].min() if len(worth) else None,
                "share_of_suppliers": worth["share_of_companies"].sum(),
                "share_of_closures": worth["share_of_closures"].sum(),
            }
        )
    decision = pd.DataFrame(rows)
    decision.round(4).to_csv(OUTPUTS / "who_to_check.csv", index=False)
    print(value.round(3).to_string(index=False), "\n\n", decision.round(3).to_string(index=False))
