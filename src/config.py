"""Paths and settings shared by every step."""

from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
REFERENCE = ROOT / "data" / "reference"
INTERIM = ROOT / "data" / "interim"
OUTPUTS = ROOT / "outputs"
IMAGES = ROOT / "images"
POWERBI_DATA = ROOT / "powerbi" / "data"
for folder in (INTERIM, OUTPUTS, IMAGES, POWERBI_DATA):
    folder.mkdir(parents=True, exist_ok=True)

COMPANIES = INTERIM / "companies.parquet"

# The two copies of the company register
CHECK_DATE = date(2020, 1, 31)  # newest registration in the old copy
RESULT_DATE = date(2026, 10, 18)  # date of the new copy, given by its publisher
YEARS_BETWEEN = (RESULT_DATE - CHECK_DATE).days / 365.25

SEED = 11

# colours: ocean = low risk, honey = medium, berry = high risk or closed
NAVY = "#16384C"
OCEAN = "#2A78A8"
BERRY = "#A3264A"
HONEY = "#DDA02B"
INK = "#23292D"
GREY = "#6B7780"
MID = "#A9B6BD"
LIGHT = "#E1E7EA"
