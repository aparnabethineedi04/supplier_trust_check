"""Step 8. Run every question in sql/business_questions.sql and save the answers."""

import re

import duckdb

from config import COMPANIES, INTERIM, OUTPUTS, ROOT

if __name__ == "__main__":
    folder = OUTPUTS / "sql"
    folder.mkdir(exist_ok=True)
    con = duckdb.connect()
    con.execute(f"CREATE VIEW companies AS SELECT * FROM '{COMPANIES}'")
    for copy in ("old_copy", "new_copy"):
        con.execute(f"CREATE VIEW {copy} AS SELECT * FROM '{INTERIM / copy}.parquet'")
    text = (ROOT / "sql" / "business_questions.sql").read_text(encoding="utf-8")
    for number, title, query in re.findall(r"-- (Q\d\d) \| (.+?)\n(.+?;)\n", text, flags=re.S):
        answer = con.execute(query).df()
        answer.to_csv(folder / f"{number.lower()}.csv", index=False)
        print(f"\n{number}  {title}\n{answer.to_string(index=False)}")
