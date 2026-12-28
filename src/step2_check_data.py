"""Step 2. Check both files and compare the 2026 copy with published figures."""

import duckdb
import pandas as pd

from config import CHECK_DATE, INTERIM, OUTPUTS, REFERENCE

# the 21 states and union territories covered by the publication
COVERED = [
    "Andaman and Nicobar Islands",
    "Andhra Pradesh",
    "Assam",
    "Bihar",
    "Chandigarh",
    "Delhi",
    "Gujarat",
    "Haryana",
    "Jammu & Kashmir",
    "Jharkhand",
    "Karnataka",
    "Kerala",
    "Madhya Pradesh",
    "Maharashtra",
    "Orissa",
    "Punjab",
    "Rajasthan",
    "Tamil Nadu",
    "Uttar Pradesh",
    "Uttarakhand",
    "West Bengal",
]


def quality_checks(con) -> pd.DataFrame:
    checks = {
        "2020 copy, rows": "SELECT count(*) FROM old_copy",
        "2020 copy, repeated company numbers": """
            SELECT count(*) - count(DISTINCT company_number) FROM old_copy""",
        "2020 copy, registration date missing": """
            SELECT count(*) FROM old_copy WHERE registered IS NULL""",
        f"2020 copy, registration date after {CHECK_DATE}": f"""
            SELECT count(*) FROM old_copy WHERE registered > DATE '{CHECK_DATE}'""",
        f"2020 copy, accounts dated after {CHECK_DATE}": f"""
            SELECT count(*) FROM old_copy WHERE last_accounts > DATE '{CHECK_DATE}'""",
        "2020 copy, active company with paid up capital of 0": """
            SELECT count(*) FROM old_copy WHERE status = 'ACTV' AND paid_up = 0""",
        "2020 copy, active company without any accounts": """
            SELECT count(*) FROM old_copy WHERE status = 'ACTV' AND last_accounts IS NULL""",
        "2026 copy, rows": "SELECT count(*) FROM new_copy",
        "2026 copy, repeated company numbers": """
            SELECT count(*) - count(DISTINCT company_number) FROM new_copy""",
        "2026 copy, status missing": "SELECT count(*) FROM new_copy WHERE status IS NULL",
        "Struck off in 2020 but active in 2026": """
            SELECT count(*) FROM old_copy o JOIN new_copy n USING (company_number)
            WHERE o.status = 'STOF' AND n.status = 'Active'""",
    }
    rows = [(name, con.execute(query).fetchone()[0]) for name, query in checks.items()]
    return pd.DataFrame(rows, columns=["check", "result"])


def compare_with_publication(con) -> pd.DataFrame:
    published = pd.read_csv(REFERENCE / "struck_off_by_year.csv")
    mine = con.execute(
        """
        SELECT substr(company_number, 9, 4)::INT AS registration_year, count(*) AS companies,
               100 * avg((status ILIKE 'strike off%'
                          OR status = 'Under process of striking off')::INT) AS struck_off_percent
        FROM new_copy
        WHERE length(company_number) = 21 AND list_contains($states, state)
        GROUP BY ALL""",
        {"states": COVERED},
    ).df()
    table = published.merge(mine, on="registration_year")
    table["difference"] = table["struck_off_percent"] - table["published_struck_off_percent"]
    return table.round(1)


if __name__ == "__main__":
    con = duckdb.connect()
    for name in ("old_copy", "new_copy"):
        con.execute(f"CREATE VIEW {name} AS SELECT * FROM '{INTERIM / name}.parquet'")
    checks = quality_checks(con)
    checks.to_csv(OUTPUTS / "data_checks.csv", index=False)
    print(checks.to_string(index=False))

    table = compare_with_publication(con)
    table.to_csv(OUTPUTS / "comparison_with_publication.csv", index=False)
    gap = table["difference"].abs()
    print(f"\n{len(table)} registration years, average gap {gap.mean():.1f} points,", end=" ")
    print(f"largest {gap.max():.1f} points in {table.loc[gap.idxmax(), 'registration_year']}")
