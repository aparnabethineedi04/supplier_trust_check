-- Ten business questions, written for DuckDB. Run them with: python src/step8_run_sql.py
-- companies: one row per company that was active on 31 January 2020, with its status in October 2026
-- old_copy, new_copy: the two copies of the register

-- Q01 | What happened to the companies that were active in January 2020?
SELECT CASE WHEN closed THEN 'Closed'
            WHEN insolvent THEN 'Insolvent'
            WHEN status_2026 = 'Active' THEN 'Active'
            WHEN status_2026 ILIKE '%amalgamat%' THEN 'Merged'
            WHEN status_2026 ILIKE '%LLP%' THEN 'Changed into an LLP'
            ELSE 'Other' END AS situation_2026,
       count(*) AS companies,
       round(100.0 * count(*) / sum(count(*)) OVER (), 2) AS share_percent
FROM companies
GROUP BY situation_2026
ORDER BY companies DESC;

-- Q02 | How much does the state of the accounts say about closure?
WITH rates AS (
    SELECT filing AS accounts_in_2020, count(*) AS companies,
           100.0 * avg(closed::INT) AS closed_percent
    FROM companies
    GROUP BY filing
)
SELECT accounts_in_2020, companies,
       round(closed_percent, 1) AS closed_percent,
       round(closed_percent / max(closed_percent) FILTER (accounts_in_2020 = 'Up to date') OVER (), 1)
           AS times_the_rate_of_up_to_date
FROM rates
ORDER BY closed_percent;

-- Q03 | Which mix of accounts and capital is the riskiest?
SELECT filing AS accounts, capital, count(*) AS companies,
       round(100.0 * avg(closed::INT), 1) AS closed_percent,
       rank() OVER (ORDER BY avg(closed::INT) DESC) AS risk_rank
FROM companies
GROUP BY filing, capital
HAVING count(*) >= 500
QUALIFY risk_rank <= 8
ORDER BY risk_rank;

-- Q04 | In which states do more companies close than their accounts, capital and age explain?
WITH alike AS (
    SELECT state, closed,
           avg(closed::INT) OVER (PARTITION BY filing, capital, registration_year) AS expected
    FROM companies
)
SELECT state, count(*) AS companies,
       round(100.0 * avg(closed::INT), 1) AS closed_percent,
       round(100.0 * avg(expected), 1) AS expected_percent,
       round(100.0 * (avg(closed::INT) - avg(expected)), 1) AS difference
FROM alike
GROUP BY state
HAVING count(*) >= 20000
ORDER BY difference DESC;

-- Q05 | What share of the closures comes from the newest companies?
SELECT registration_year, count(*) AS companies,
       round(100.0 * avg(closed::INT), 1) AS closed_percent,
       round(100.0 * sum(count(*) FILTER (closed)) OVER newest_first
             / sum(count(*) FILTER (closed)) OVER (), 1) AS share_of_closures_so_far_percent
FROM companies
GROUP BY registration_year
WINDOW newest_first AS (ORDER BY registration_year DESC)
QUALIFY registration_year >= 2005
ORDER BY registration_year DESC;

-- Q06 | Did every company that never filed accounts face the same risk?
SELECT registration_year, count(*) AS never_filed,
       round(100.0 * avg(closed::INT), 1) AS closed_percent,
       round(100.0 * (avg(closed::INT) - lag(avg(closed::INT)) OVER (ORDER BY registration_year)), 1)
           AS change_from_year_before
FROM companies
WHERE filing = 'Never filed' AND registration_year BETWEEN 2010 AND 2018
GROUP BY registration_year
ORDER BY registration_year;

-- Q07 | How many active companies had no accounts for two or more years, and where are they in 2026?
SELECT coalesce(filing, 'All three groups') AS accounts_in_2020,
       count(*) AS active_in_2020,
       count(*) FILTER (status_2026 = 'Active') AS active_in_2026,
       count(*) FILTER (closed) AS closed_by_2026
FROM companies
WHERE filing IN ('Never filed', 'Two years behind', 'Three or more years behind')
GROUP BY ROLLUP (filing)
ORDER BY active_in_2020;

-- Q08 | Is an address shared by many companies a bad sign?
SELECT CASE WHEN same_address = 1 THEN 'Alone'
            WHEN same_address <= 3 THEN '2 to 3 companies'
            WHEN same_address <= 9 THEN '4 to 9 companies'
            WHEN same_address <= 49 THEN '10 to 49 companies'
            ELSE '50 or more' END AS companies_at_address,
       count(*) AS companies,
       round(100.0 * avg(closed::INT), 1) AS closed_percent,
       round(100.0 * avg((filing = 'Up to date')::INT), 1) AS accounts_up_to_date_percent
FROM companies
GROUP BY companies_at_address
ORDER BY min(same_address);

-- Q09 | How many struck off companies came back?
SELECT count(*) AS struck_off_in_2020,
       count(*) FILTER (n.status = 'Active') AS active_in_2026,
       round(100.0 * avg((n.status = 'Active')::INT), 2) AS came_back_percent
FROM old_copy AS o
JOIN new_copy AS n USING (company_number)
WHERE o.status = 'STOF';

-- Q10 | How many closures are found when the riskiest companies are checked first?
SELECT points, count(*) AS companies, count(*) FILTER (closed) AS closed,
       round(100.0 * sum(count(*)) OVER riskiest_first / sum(count(*)) OVER (), 1)
           AS checked_so_far_percent,
       round(100.0 * sum(count(*) FILTER (closed)) OVER riskiest_first
             / sum(count(*) FILTER (closed)) OVER (), 1) AS found_so_far_percent
FROM companies
GROUP BY points
WINDOW riskiest_first AS (ORDER BY points DESC)
ORDER BY points DESC;
