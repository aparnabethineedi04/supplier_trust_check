# Data dictionary

All tables are in `powerbi/data/` and inside the Power BI file. They hold counts and codes, no names, numbers or addresses of companies.

## dim_state

One row per state or union territory. States with fewer than 1,000 companies are shown as Other.

| Column | Meaning |
|:--|:--|
| state_id | Sorts the states by number of companies |
| state | Name |

## dim_activity

One row per main activity, from the register.

| Column | Meaning |
|:--|:--|
| activity_id | Sorts the activities by number of companies |
| activity | Short name |

## dim_accounts

State of the accounts on 31 January 2020, by the date of the newest balance sheet.

| Column | Meaning |
|:--|:--|
| accounts_id | Order |
| accounts | Up to date; under 2 years old and none yet; one year behind; two years behind; three or more years behind; never filed although 2 years or older |
| accounts_points | Points for this state |

## dim_capital

Paid up capital in four groups. 1 lakh is 100,000 and 1 crore is 10,000,000.

| Column | Meaning |
|:--|:--|
| capital_id | Order |
| capital | Group |
| capital_points | Points for this group |

## dim_age

Age on 31 January 2020.

| Column | Meaning |
|:--|:--|
| age_group_id | Order |
| age_group | Group |

## dim_points

One row per number of points.

| Column | Meaning |
|:--|:--|
| points | 0 to 7 |
| band | Low (0 to 2), Medium (3 and 4), High (5 or more) |
| band_order | Sorts the risk |

## fact_companies

All companies, counted by group.

| Column | Meaning |
|:--|:--|
| state_id, activity_id, accounts_id, capital_id, age_group_id | Links to the tables above |
| points | Points of the score |
| companies | Companies active on 31 January 2020 |
| closed | Of these, struck off or in the process by 18 October 2026 |
| insolvent | Of these, in an insolvency process or liquidation |
| still_active | Of these, still active |

## fact_registration_year

Companies registered from 2010 to 2019.

| Column | Meaning |
|:--|:--|
| state_id, accounts_id | Links |
| registration_year | Year of registration |
| companies, closed | As above |

## fact_score_test

Only the test half: companies that were not used to build the score.

| Column | Meaning |
|:--|:--|
| state_id, points | Links |
| companies, closed | As above |

## supplier_list

1,000 companies of the test half, drawn at random, without anything that names them.

| Column | Meaning |
|:--|:--|
| check_first | Order by points, equal points in random order |
| supplier | Invented label |
| state_id | Link |
| accounts, paid_up_capital, age_years, points | Facts of January 2020 and the points |
| closed | 1 if closed by October 2026 |
| status_2026 | Active, Closed, Insolvent or Other |

## warning_signs

One row per sign, measured on the learning half.

| Column | Meaning |
|:--|:--|
| sign | Name |
| sign_order | Order by fair odds |
| companies_with_sign | Companies that show the sign |
| closed_with_sign | Closed share with the sign |
| closed_without_sign | Closed share without it. Accounts are compared with accounts up to date, capital with more than ₹1 crore |
| plain_odds | How many times higher the odds of closing are with the sign |
| fair_odds | The same among companies alike in accounts, capital and registration year. Median over the years that can be measured, at most 20. Age compares registration years 2000 to 2009 with 2010 to 2019 |

## model_test

Ranking on registration years that were left out when the model and the points were built.

| Column | Meaning |
|:--|:--|
| registration_year | Year left out and used as the test |
| model | Method |
| companies, closure_rate | Size and closed share of the test |
| ranking_quality | Area under the ROC curve |
| found_in_top_10 | Share of closures among the riskiest 10% |

## list_test

Average of 2,000 random lists with 1,000 suppliers each.

| Column | Meaning |
|:--|:--|
| method | Order in which suppliers are checked |
| checks | Number of checks |
| closures_found | Average number of later closures among them |
| low, high | Range that holds 90% of the lists |
| closures_in_list | Closures in the whole list |

## choice_money, choice_cost, choice_saved

Values for the three choices on the page Who to check. They are not linked to other tables.

| Column | Meaning |
|:--|:--|
| money_at_risk | Usual advance or unpaid delivery per supplier in rupees |
| cost_of_check | Cost of one check in rupees |
| share_saved | Part of the loss a check saves |

## Links between the tables

Every fact table is linked to its dim tables by the columns that end in `_id` and by `points`. One dim row belongs to many fact rows, filters run from dim to fact.

## Measures

### Closure

| Measure | Meaning | DAX |
|:--|:--|:--|
| Companies | Companies that were active on 31 January 2020. | `SUM(fact_companies[companies])` |
| Closed companies | Struck off the register, or in the process, by 18 October 2026. | `SUM(fact_companies[closed])` |
| Closed share | Share of companies that closed by October 2026. | `DIVIDE([Closed companies], [Companies])` |
| Closed share, low risk | Closed share of companies with 0 to 2 points. | `CALCULATE([Closed share], dim_points[band] = "Low")` |
| Closed share, high risk | Closed share of companies with 5 points or more. | `CALCULATE([Closed share], dim_points[band] = "High")` |
| Insolvent share | Share of companies in an insolvency process or liquidation. | `DIVIDE(SUM(fact_companies[insolvent]), [Companies])` |
| No accounts for 2 years | Companies the register called active in January 2020 although it had no accounts for the last two or more years. | `CALCULATE([Companies], dim_accounts[accounts] IN {"Never filed", "Two years behind", "Three or more years behind"})` |

### Warning signs

| Measure | Meaning | DAX |
|:--|:--|:--|
| Plain odds | How many times higher the odds of closing are with the sign than without it. | `AVERAGE(warning_signs[plain_odds])` |
| Fair odds | The same among companies alike in accounts, capital and registration year. Median over the years that can be measured, at most 20. | `AVERAGE(warning_signs[fair_odds])` |
| Closed share by year | Closed share by registration year. Empty for groups below 100 companies. | `IF(SUM(fact_registration_year[companies]) >= 100, DIVIDE(SUM(fact_registration_year[closed]), SUM(fact_registration_year[companies])))` |

### Who to check

| Measure | Meaning | DAX |
|:--|:--|:--|
| Money at risk | Chosen usual advance per supplier in rupees. | `SELECTEDVALUE(choice_money[money_at_risk], 100000)` |
| Cost of a check | Chosen cost of one check in rupees. | `SELECTEDVALUE(choice_cost[cost_of_check], 1000)` |
| Loss saved by a check | Chosen part of the loss that a check prevents. | `SELECTEDVALUE(choice_saved[share_saved], 0.5)` |
| Tested companies | Companies of the test half. | `SUM(fact_score_test[companies])` |
| Tested closed | Closed companies of the test half. | `SUM(fact_score_test[closed])` |
| Tested closed share | Closed share in the test half. | `DIVIDE([Tested closed], [Tested companies])` |
| Closed per year | Closed share turned into a yearly rate. The two copies are 2,452 days apart. | `IF([Tested companies] > 0, 1 - (1 - [Tested closed share]) ^ (365.25 / 2452))` |
| Expected loss | Average loss per supplier and year in rupees. | `[Closed per year] * [Money at risk]` |
| Value of a check | Loss saved in one year minus the cost of the check. | `IF([Tested companies] > 0, [Expected loss] * [Loss saved by a check] - [Cost of a check])` |
| Decision | Check when the value is above zero. | `IF([Tested companies] > 0, IF([Value of a check] > 0, "Check", "No check"))` |
| Check from points | Lowest number of points for which a check pays off. | `VAR lowest = MINX(FILTER(VALUES(dim_points[points]), [Value of a check] > 0), dim_points[points]) RETURN IF(ISBLANK(lowest), "Nobody", lowest & " points")` |
| Suppliers to check | Share of suppliers for which a check pays off. | `DIVIDE(SUMX(FILTER(VALUES(dim_points[points]), [Value of a check] > 0), [Tested companies]), [Tested companies]) + 0` |
| Closures among them | Share of all later closures in that group. | `DIVIDE(SUMX(FILTER(VALUES(dim_points[points]), [Value of a check] > 0), [Tested closed]), [Tested closed]) + 0` |
| Gain by points | Loss saved minus cost for 1,000 suppliers in one year, when only worthwhile checks are made. | `1000 * DIVIDE(SUMX(FILTER(VALUES(dim_points[points]), [Value of a check] > 0), [Tested companies] * [Value of a check]), [Tested companies]) + 0` |
| Gain, everybody checked | Loss saved minus cost for 1,000 suppliers in one year, when everybody is checked. | `1000 * DIVIDE(SUMX(VALUES(dim_points[points]), [Tested companies] * [Value of a check]), [Tested companies])` |

### Test

| Measure | Meaning | DAX |
|:--|:--|:--|
| Ranking quality | Area under the ROC curve. 0.5 is a coin toss, 1 is perfect. | `AVERAGE(model_test[ranking_quality])` |
| Closures found | Average number of later closures found in a list of 1,000 suppliers. | `AVERAGE(list_test[closures_found])` |
| Example suppliers | Suppliers in the example list. | `COUNTROWS(supplier_list)` |
