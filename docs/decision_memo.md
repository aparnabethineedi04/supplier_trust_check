# Decision memo

**To:** Head of buying
**Subject:** Check new suppliers by score, not by feeling

## Recommendation

Look up three facts for every new supplier and add up the points. Check a supplier before the first order when the points reach the limit for the money at risk.

| Usual advance | Check from | Share of suppliers to check |
|--:|--:|--:|
| ₹50,000 | 6 points | 5% |
| ₹75,000 | 5 points | 19% |
| ₹1 lakh | 4 points | 49% |
| ₹2.5 to 5 lakh | 2 points | 82% |

These limits assume ₹1,000 per check and half of the loss saved. The workbook recalculates them for other values.

## Why

* In a test on 581,625 companies, 4% of the low risk group and 28% of the high risk group closed within 6.7 years.
* Among 1,000 suppliers, 100 checks chosen by score find 32 later closures. Random checks find 13.
* Late accounts and little capital are the real signs. A shared address or a Gmail address says nothing useful.
* The order low, medium, high was the same in every state, activity and registration year that could be tested.

## Two rules besides the score

1. **No recent accounts:** 11% of all active companies had never filed or not for three years. Their closure rate jumps from year to year, so the points say little. Always ask for the accounts.
2. **Company younger than two years:** there is little history, and the score is only slightly better than a coin toss. Ask for a bank reference and keep the first advance small.

## What the score does not see

* Insolvency. Even with 0 points, 2.1% became insolvent. For large advances, also ask for a credit report.
* Whether a closed company left unpaid bills. The rupee values count every closure as a loss, so they are on the high side.
* Seven in ten high risk companies stayed open. The score is a reason to ask, not a reason to refuse.

## Why not machine learning

It finds more: in a typical registration year it had not seen, 38% of the closures were in its riskiest tenth, against 33% for the score. It also needs the full register, twelve facts and someone who keeps it up to date, and it was worse than a coin toss for companies registered in 2017. The points can be worked out by hand and explained to a supplier. Machine learning is a possible second step.

## Decision needed

1. The usual advance and the cost of a check, from finance.
2. A person who looks up the three facts for every new supplier.
3. A date in one year to repeat the test with a new copy of the register.
