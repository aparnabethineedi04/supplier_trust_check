# Data

Put the two downloaded zips into `data/raw/`. The names of the zips do not matter, the first step looks inside.

| Copy | File inside the zip | Download |
|:--|:--|:--|
| January 2020 | `registered_companies.csv` | [All Indian companies registration data](https://www.kaggle.com/datasets/rowhitswami/all-indian-companies-registration-data-1900-2019) |
| October 2026 | `in-companies-official.csv` | [India companies, official register](https://www.kaggle.com/datasets/companiesdirectory/india-companies-official) |

`data/interim/` is filled by the scripts and can be deleted at any time. It holds company numbers and stays on your computer (see `.gitignore`).

`data/reference/struck_off_by_year.csv` holds the published share of struck off companies per registration year, taken from [SimplySetup](https://simplysetup.com/statistics/struck-off-companies/) (register of June 2026). It is only used to check the data.
