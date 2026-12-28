# Business requirements: first check of new suppliers

## Goal

Give the buying team an order in which to check new suppliers, based on facts anyone can look up for free. Spend the checks where they save the most money.

## Who uses it

| User | Needs |
|:--|:--|
| Buyer | One answer per supplier: points, risk, next step |
| Head of buying | A rule for who gets a check, and what it costs |
| Finance | Expected loss on advances, and the assumptions behind it |
| Audit | A score that can be repeated by hand and explained |

## User stories

1. As a buyer I enter three facts about a supplier and see the next step at once, so that I can decide before the first order.
2. As a buyer I see the suppliers with the largest expected loss first, so that I use my time well.
3. As head of buying I change the cost of a check and the money at risk, so that the rule fits our business.
4. As an auditor I can follow every point back to one fact in the register, so that no supplier is refused without a reason.

## Functional requirements

| No. | Requirement | Accepted when |
|:--|:--|:--|
| F1 | The score uses only facts known on the day of the check | All inputs come from the register copy of January 2020 |
| F2 | More points mean more risk | The closure rate rises with every point in the test half |
| F3 | The order low, medium, high does not depend on place, trade or age | True in every state, activity and registration year with at least 200 companies per group |
| F4 | The points are stable | The points stay within one point when any year is left out |
| F5 | The score works on registration years it was not built with | Better than a coin toss in each of the ten years left out |
| F6 | The rule for checks follows from money | A check is advised only when the loss it saves is larger than its cost |
| F7 | The workbook and the Python code give the same points | Automatic test |
| F8 | No names, numbers, addresses or email addresses are published | The report tables hold only counts and codes, automatic test for company numbers and email addresses |

## Data needed for one supplier

Date of incorporation, date of the newest balance sheet, paid up capital. All three are in the company master data of the Ministry of Corporate Affairs.

## How success is measured

| Measure | Reference | Target for a pilot |
|:--|:--|:--|
| Advances lost to closed suppliers | Last two years | Lower at the same number of checks |
| Share of checks that change a decision | Not known | Higher among high risk suppliers than among low risk ones |
| Suppliers refused without a check | Not known | None |

## Not included

Insolvency, court cases, tax status, quality, delivery times, and suppliers that are not companies.

## Risks

| Risk | Answer |
|:--|:--|
| The score is read as an accusation | No text calls a supplier fake or a fraud. The next step is always to ask or to check |
| A removal wave changes the closure rates | Repeat the test once a year with a new copy of the register |
| A supplier files late accounts just to look good | The accounts themselves are part of the check |
