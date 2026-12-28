# Supplier Trust Check

**Can we trust this new supplier, and which suppliers should we check first?**

Tools: Python, SQL, Power BI, Excel. Data: 1.16 million Indian companies, followed from January 2020 to October 2026.

![Overview page of the Power BI report](images/powerbi_1_overview.png)

## The problem

A company takes on new suppliers all the time and often pays an advance. Some of these suppliers no longer exist a few years later: India [struck off 185,350 companies](https://taxguru.in/?p=1005794) between April 2021 and July 2025. Since April 2021 a buyer must even [name struck off companies it deals with](https://www.taxmann.com/post/blog/disclosure-in-financial-statements-relationship-with-struck-off-companies/) in its own annual accounts.

Checking every supplier closely takes time, so buyers often go by simple signs. A shared address looks bad, a Gmail address looks bad, "Active" in the company register looks good.

This project tests such signs against what really happened and turns the ones that work into a score from three free facts.

## The test

![How the test works](images/01_the_test.png)

Every company is scored with facts from an old copy of the register. A new copy, 6.7 years later, shows who closed. The score was built on one half of the companies and tested on the other half.

**Closed** means struck off the register or in the process of being struck off. It does not mean fraud or unpaid bills.

## Results

| Question | Answer |
|:--|:--|
| How many companies closed? | **147,496 of 1,162,811**, or 12.7% |
| What are the real warning signs? | **Late accounts and little capital.** With accounts two years behind 46% closed, with accounts up to date 7% |
| Which signs do not count? | Shared address, shared building, free email address, one person company, and even "never filed accounts" |
| Is "Active" a proof? | No. **154,905** companies (13%) were called active in 2020 without accounts for two or more years |
| Does the score work? | **4%** of the low risk companies closed, 13% of the medium and **28%** of the high risk ones |
| What does it find? | Among 1,000 suppliers, 100 checks find **32** of 127 later closures. Random checks find 13 |
| Is machine learning better? | Usually yes, in nine of ten tests on a new registration year. For 2017 it was worse than a coin toss |
| When does a check pay off? | From 4 points, if ₹1 lakh is at risk, a check costs ₹1,000 and saves half of the loss. That is half of the suppliers with 77% of the closures |

![Example list of 1,000 suppliers](images/02_supplier_list.png)

## What is in this project

| Folder | Content |
|:--|:--|
| `powerbi/` | `supplier_risk_report.pbix`: four pages, 28 measures, all data inside |
| `excel/` | `supplier_check.xlsx`: enter three facts per supplier, get points, risk and next step |
| `sql/` | Ten business questions, answers in `outputs/sql/` |
| `src/` | Ten Python steps from the two register copies to the report |
| `docs/` | Business requirements, decision memo, data dictionary |
| `outputs/` | Every result table behind this page |
| `tests/` | 22 automatic checks |

## The data

| Copy | Source | Rows |
|:--|:--|--:|
| January 2020 | [All Indian companies registration data](https://www.kaggle.com/datasets/rowhitswami/all-indian-companies-registration-data-1900-2019) on Kaggle | 1,992,170 |
| October 2026 | [India companies, official register](https://www.kaggle.com/datasets/companiesdirectory/india-companies-official) on Kaggle | 3,192,604 |

Both are copies of the register of the Ministry of Corporate Affairs, published by others. Checks before any analysis:

* No company number appears twice in either copy.
* Of the companies active in 2020, 95.7% were found by the same number. Another 2.9% had a new number, for example after a change of business, and were found by state, year and serial number. 1.5% were not found and are left out.
* The share of struck off companies was compared with [published figures](https://simplysetup.com/statistics/struck-off-companies/) for 35 registration years. The average gap is 0.7 percentage points, the largest is 4.1.
* Government companies, foreign companies and companies not limited by shares are left out, because they are rarely new suppliers.

Names, numbers, addresses and email addresses of companies are not published here.

## How it works

### Step 1. Look at the accounts

Every company has to file accounts each year, and the date of the newest balance sheet is public.

![Closed companies by state of accounts](images/03_accounts_and_closure.png)

Part of this link comes from the law: the registrar may strike off a company that has done no business for two years, and missing accounts are a typical trace of that. The sign is still useful, because the register called all these companies active when it showed.

The two grey bars mislead. Companies silent for three years or more look safe only because few of them are removed. The 27% for "never filed" has another reason.

### Step 2. Find the odd year

![Closed companies by accounts and registration year](images/05_clean_up_2017.png)

Companies registered in 2017 that never filed accounts closed in 70% of the cases. In the other years from 2010 to 2018 it was 6 to 24%, before 2010 about 1%. A removal wave hit one group, and nobody can know which group is next.

**The first version of the score fell into this trap.** It gave points to "never filed" because the average looked so clear. It looked better on paper, but only because it had learned the wave of 2017.

### Step 3. Measure every sign year by year

So each sign is measured in up to 20 registration years separately, among companies with the same accounts and capital. The median of the years counts, so one odd year cannot decide.

![Warning signs, plain and fair comparison](images/04_warning_signs.png)

* Late accounts and little capital raise the odds of closing in almost every year.
* One person companies closed more than twice as often as others (28% against 12%). Most of that disappears next to companies with the same accounts, capital and year.
* A shared address, a shared building and a Gmail address say nothing useful.
* "Never filed" jumps between years, from almost no closures to more than 20 times the odds.
* Two signs have a weaker basis. "Under 2 years old, no accounts yet" can be measured in two years only, and age is a comparison between older and newer registration years.

### Step 4. Turn the signs into points

One point stands for twice the odds of closing. Signs that do not reach half a point get none.

| Accounts | Points | Paid up capital | Points | Age | Points |
|:--|--:|:--|--:|:--|--:|
| Two years behind | 3 | Up to ₹1 lakh | 3 | Under 10 years | 1 |
| One year behind | 2 | ₹1 to 10 lakh | 2 | 10 years or more | 0 |
| Under 2 years old, none yet | 1 | ₹10 lakh to 1 crore | 1 | | |
| All others | 0 | Above ₹1 crore | 0 | | |

0 to 2 points is low risk, 3 and 4 medium, 5 or more high.

![Closed companies by points](images/06_score_and_closure.png)

The order low, medium, high holds in all 24 states, 13 activities and 18 registration years that have enough companies.

Closures found with 100 checks among 1,000 suppliers:

| Suppliers | All closures | Final score | Score from a plain average | Random |
|:--|--:|--:|--:|--:|
| All | 127 | 32 | 38 | 13 |
| All except registration year 2017 | 109 | **31** | 27 | 11 |
| 3 years or older, filed before | 91 | **34** | 34 | 9 |
| Capital above ₹10 lakh | 37 | 13 | 13 | 4 |

The plain average wins only where the wave of 2017 is part of the test.

One rule stands next to the score: a supplier that never filed, or not for three years, is always asked for its accounts, even with few points.

### Step 5. Compare with machine learning

New suppliers come from registration years that no old data covers. So each year from 2010 to 2019 was left out once, and both the model and the points were built again without it.

![Ranking quality on registration years left out](images/07_unseen_years.png)

| Registration year left out | Machine learning, 12 facts | Points score, 3 facts |
|:--|--:|--:|
| Ranking quality, typical year | 0.76 | 0.71 |
| Ranking quality, worst year | 0.46 | 0.55 |
| Closures in the riskiest tenth, typical year | 38% | 33% |

Typical means the median of the ten years. Ranking quality is the area under the ROC curve: 0.5 is a coin toss, 1 is perfect.

Machine learning is better in nine of the ten years. The score was chosen because a buyer can work it out by hand, explain it to a supplier and use it without the full register. A company that can keep a model up to date should use both.

The score needs some history. For companies older than three years its ranking quality is 0.74, for younger ones only 0.55. So a young supplier is asked for a bank reference and gets a small first advance.

### Step 6. Decide who gets a check

![Closures found by number of checks](images/08_checks_and_finds.png)

A check pays off when `closed per year × money at risk × part of the loss it saves` is higher than its cost. With ₹1,000 per check and half of the loss saved:

| Money at risk per supplier | Check from | Suppliers to check | Later closures among them |
|--:|--:|--:|--:|
| ₹50,000 | 6 points | 5% | 16% |
| ₹75,000 | 5 points | 19% | 41% |
| ₹1 lakh | 4 points | 49% | 77% |
| ₹2.5 lakh | 2 points | 82% | 97% |

The rupee values are assumptions and can be changed in the report and in the workbook. Every closure counts as a loss here, so the values are on the high side.

## Power BI report

**Warning signs:** the plain and the fair comparison, and the odd year.

![Warning signs page](images/powerbi_2_warning_signs.png)

**Who to check:** choose the money at risk, the cost of a check and the loss it saves. The decision follows.

![Who to check page](images/powerbi_3_who_to_check.png)

**Does it hold up:** registration years left out, number of checks, all states.

![Does it hold up page](images/powerbi_4_does_it_hold_up.png)

All tables and DAX measures are described in the [data dictionary](docs/data_dictionary.md).

## Excel supplier check

Enter the date of incorporation, the newest balance sheet and the paid up capital. The sheet returns points, risk, expected loss and the next step, and says so when an entry makes no sense. The suppliers in the picture are invented.

![Excel supplier check](images/excel_supplier_check.png)

A second sheet compares three policies. For 1,000 new suppliers a year with ₹1 lakh at risk each, checking everybody gains ₹46,000 a year and checking by points ₹3.3 lakh.

## SQL

`sql/business_questions.sql` uses joins, window functions, running totals, ranking, `ROLLUP` and `QUALIFY`. Three of the ten answers:

| Question | Answer |
|:--|:--|
| Which mix of accounts and capital is the riskiest? | Two years behind with up to ₹1 lakh: 56% closed |
| Which large state closes more companies than their facts explain? | Karnataka: 17.0% closed, 14.9% expected. Kerala is the opposite: 12.5% against 14.3% |
| How many struck off companies came back? | 5,372 of 688,765, or 0.8% |

## Limits

* The score ranks suppliers, it does not judge them. Seven in ten high risk companies did not close.
* A closure is a warning, not a loss. Some companies [ask to be removed](https://taxguru.in/?p=975895) after paying their debts, and the register copies do not show which.
* The test covers all companies in the register. Many of them may never have sold anything.
* It says little about companies younger than three years, which are 30% of the test.
* It does not see insolvency. Even with 0 points, 2.1% became insolvent, against 0.5% of all companies.
* It says nothing about late deliveries, quality or fraud.
* The period includes the pandemic. Closure rates will change, and another removal wave can hit any group.
* "Never filed" means that the register shows no balance sheet date. For old companies the date may simply be missing.
* 6,787 of the companies followed show a capital of 0. They count as the smallest group.
* Proprietorships, partnerships and LLPs are not covered.
* The method has not been used by a real buying team.

## Run it

1. Download both files from Kaggle (links above) and put the two zips into `data/raw/`. The names do not matter.
2. With Python 3.12 or newer, run:

```
pip install -r requirements.txt
python run_all.py
pytest
```

It takes about three minutes and needs 8 GB of memory. The workbook is rebuilt without saved values, so open and save it once in Excel before running the last two tests. The report opens in Power BI Desktop, which is free.

## Sources and licence

* 2020 copy: Rowhit Swami on Kaggle, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) with contents under DbCL 1.0.
* 2026 copy: [companies.directory](https://companies.directory), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), built from the open data of the Ministry of Corporate Affairs.
* Figures for the comparison: [SimplySetup](https://simplysetup.com/statistics/struck-off-companies/), register of June 2026.
* The tables in `powerbi/data/`, the report and the workbook are derived from the two copies and are shared under ODbL 1.0.
* Code: MIT licence.
