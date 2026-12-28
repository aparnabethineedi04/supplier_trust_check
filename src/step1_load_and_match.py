"""Step 1. Read both copies of the register, follow every company and build one clean table."""

import zipfile

import duckdb
import pandas as pd

from config import CHECK_DATE, COMPANIES, INTERIM, OUTPUTS, RAW
from scoring import add_points, capital_group, filing_status, risk_band, years_behind

OLD_FILE = "registered_companies.csv"
NEW_FILE = "in-companies-official.csv"

# The new copy spells a company number the same way unless the company moved, was listed or
# changed its business. State, year and serial number stay the same in most of those cases.
MATCH = """
CREATE TABLE followed AS
WITH new_only AS (
    SELECT substr(company_number, 7, 2) AS state_code, substr(company_number, 9, 4) AS year,
           right(company_number, 6) AS serial, min(status) AS status
    FROM new_copy
    WHERE length(company_number) = 21
      AND company_number NOT IN (SELECT company_number FROM old_copy)
    GROUP BY ALL
    HAVING count(*) = 1
)
SELECT o.company_number,
       coalesce(n.status, m.status) AS status_2026,
       CASE WHEN n.status IS NOT NULL THEN 'same number'
            WHEN m.status IS NOT NULL THEN 'changed number'
            ELSE 'not found' END AS found_by
FROM old_copy o
LEFT JOIN new_copy n USING (company_number)
LEFT JOIN new_only m
       ON n.status IS NULL
      AND length(o.company_number) = 21
      AND m.state_code = substr(o.company_number, 7, 2)
      AND m.year = substr(o.company_number, 9, 4)
      AND m.serial = right(o.company_number, 6)
"""

CLOSED = """(status_2026 ILIKE 'strike off%' OR status_2026 = 'Under process of striking off')"""
INSOLVENT = """status_2026 IN ('Under CIRP', 'Under Liquidation', 'Dissolved (Liquidated)',
                               'Dissolved under section 54')"""


def unpack(name: str):
    """Find the zip that holds the file, whatever the zip is called."""
    target = INTERIM / name
    if target.exists():
        return target
    for path in sorted(RAW.glob("*.zip")):
        with zipfile.ZipFile(path) as archive:
            if name in archive.namelist():
                archive.extract(name, INTERIM)
                return target
    raise FileNotFoundError(f"No zip in {RAW} holds {name}. See data/README.md")


def load(con):
    con.execute(f"""
        CREATE TABLE old_copy AS
        SELECT trim(CORPORATE_IDENTIFICATION_NUMBER) AS company_number,
               trim(COMPANY_STATUS) AS status,
               trim(COMPANY_CLASS) AS company_class,
               trim(COMPANY_CATEGORY) AS category,
               trim(COMPANY_SUB_CATEGORY) AS sub_category,
               try_strptime(trim(DATE_OF_REGISTRATION), '%d-%m-%Y')::DATE AS registered,
               trim(REGISTERED_STATE) AS state,
               PAIDUP_CAPITAL::DOUBLE AS paid_up,
               AUTHORIZED_CAP::DOUBLE AS authorised,
               trim(PRINCIPAL_BUSINESS_ACTIVITY_AS_PER_CIN) AS activity,
               upper(coalesce(REGISTERED_OFFICE_ADDRESS, '')) AS address,
               lower(trim(EMAIL_ADDR)) AS email,
               try_strptime(trim(LATEST_YEAR_FINANCIAL_STATEMENT), '%d-%m-%Y')::DATE AS last_accounts
        FROM read_csv('{unpack(OLD_FILE)}', all_varchar = true, header = true, quote = '"')""")
    con.execute(f"""
        CREATE TABLE new_copy AS
        SELECT trim(reg_number_raw) AS company_number, trim(status) AS status,
               trim(addr_region) AS state
        FROM read_csv('{unpack(NEW_FILE)}', all_varchar = true, header = true, quote = '"')""")


def add_neighbours(con):
    """Count companies at the same address and with the same email, closed ones included."""
    con.execute(r"""
        CREATE TABLE addresses AS
        SELECT company_number, state, status,
               regexp_replace(address, '[^A-Z0-9]', '', 'g') AS exact_key,
               regexp_replace(regexp_replace(address,
                   '\b(FLAT|ROOM|SHOP|UNIT|OFFICE|SUITE|CABIN|DOOR|PLOT|BLOCK)\s*(NO)?[\s.:\-]*[A-Z0-9/\-]*'
                   || '|\b[0-9]+\s*(ST|ND|RD|TH)\s*(FLOOR|FLR|FL)\b'
                   || '|\b(GROUND|FIRST|SECOND|THIRD|FOURTH|FIFTH|TOP)\s*(FLOOR|FLR|FL)\b', ' ', 'g'),
                   '[^A-Z0-9]', '', 'g') AS building_key
        FROM old_copy""")
    for key in ("exact_key", "building_key"):
        con.execute(f"""
            CREATE TABLE {key}_counts AS
            SELECT state, {key}, count(*) AS companies,
                   count(*) FILTER (status = 'STOF') AS struck_off
            FROM addresses
            WHERE length({key}) >= 12 AND regexp_matches({key}, '[0-9]')
            GROUP BY ALL""")
    con.execute("""
        CREATE TABLE email_counts AS
        SELECT email, count(*) AS companies FROM old_copy
        WHERE email IS NOT NULL AND status = 'ACTV' GROUP BY ALL""")


def build(con) -> pd.DataFrame:
    return con.execute(f"""
        SELECT o.company_number, o.company_class, o.sub_category, o.category, o.registered,
               o.state, o.activity, o.paid_up, o.authorised, f.status_2026, f.found_by,
               CASE WHEN o.last_accounts <= DATE '{CHECK_DATE}' THEN o.last_accounts END AS last_accounts,
               date_diff('day', o.registered, DATE '{CHECK_DATE}') / 365.25 AS age,
               o.company_class = 'Private(One Person Company)' AS one_person,
               regexp_matches(coalesce(o.email, ''),
                   '@(gmail|yahoo|ymail|rediffmail|hotmail|outlook|live)\\.') AS free_email,
               coalesce(e.companies, 0) AS same_email,
               coalesce(x.companies, 1) AS same_address,
               coalesce(x.struck_off, 0) AS closed_at_address,
               coalesce(b.companies, 1) AS same_building,
               -- companies at one address always land in the same half
               ('0x' || left(md5(CASE WHEN length(a.exact_key) >= 12 THEN a.state || a.exact_key
                                      ELSE o.company_number END), 6))::BIGINT % 2 = 0 AS learning,
               {CLOSED} AS closed,
               {INSOLVENT} AS insolvent
        FROM old_copy o
        JOIN followed f USING (company_number)
        JOIN addresses a USING (company_number)
        LEFT JOIN exact_key_counts x ON x.state = a.state AND x.exact_key = a.exact_key
        LEFT JOIN building_key_counts b ON b.state = a.state AND b.building_key = a.building_key
        LEFT JOIN email_counts e ON e.email = o.email
        WHERE o.status = 'ACTV'
        ORDER BY o.company_number""").df()


def keep_suppliers(companies: pd.DataFrame):
    """Keep ordinary companies limited by shares and note how many each rule removes."""
    funnel = [("Active companies on 31 January 2020", len(companies))]
    government = companies["sub_category"].isin(["State Govt company", "Union Govt company"])
    rules = [
        ("Indian company with a valid number", companies["company_number"].str.len() == 21),
        ("Limited by shares", companies["category"] == "Company limited by Shares"),
        ("Not owned by the government", ~government),
        (
            "Valid registration date",
            companies["registered"].between("1857-01-01", pd.Timestamp(CHECK_DATE)),
        ),
        ("Found again in the 2026 copy", companies["status_2026"].notna()),
    ]
    keep = pd.Series(True, index=companies.index)
    for name, rule in rules:
        keep &= rule
        funnel.append((name, int(keep.sum())))
    return companies[keep].reset_index(drop=True), pd.DataFrame(funnel, columns=["rule", "left"])


if __name__ == "__main__":
    con = duckdb.connect()
    load(con)
    con.execute(MATCH)
    add_neighbours(con)

    companies, funnel = keep_suppliers(build(con))
    companies["filing"] = filing_status(
        companies["last_accounts"], companies["registered"], CHECK_DATE
    )
    companies["years_behind"] = years_behind(companies["last_accounts"], CHECK_DATE)
    companies["capital"] = capital_group(companies["paid_up"])
    companies["registration_year"] = companies["registered"].dt.year
    companies["points"] = add_points(companies)
    companies["band"] = risk_band(companies["points"])
    companies.drop(columns=["category", "sub_category"]).to_parquet(COMPANIES, index=False)
    funnel.to_csv(OUTPUTS / "company_selection.csv", index=False)

    followed = con.execute("""
        SELECT o.status AS status_2020, f.found_by, count(*) AS companies
        FROM old_copy o JOIN followed f USING (company_number)
        GROUP BY ALL ORDER BY companies DESC, status_2020, found_by""").df()
    followed.to_csv(OUTPUTS / "matching.csv", index=False)
    con.execute(f"COPY old_copy TO '{INTERIM / 'old_copy.parquet'}' (FORMAT parquet)")
    con.execute(f"COPY new_copy TO '{INTERIM / 'new_copy.parquet'}' (FORMAT parquet)")

    print(funnel.to_string(index=False))
    print(followed[followed["status_2020"] == "ACTV"].to_string(index=False))
    print(f"closed by 2026: {companies['closed'].sum():,} ({companies['closed'].mean():.1%})")
