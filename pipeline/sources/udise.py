"""Yearly school figures for India, from the education ministry's UDISE+ press release.

The full reports changed their school stages in 2022-23, so nothing here is joined to an
earlier edition.
"""
from __future__ import annotations

import re
from datetime import date
from html import unescape

import pandas as pd
import requests

from .. import catalog

URL = "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2282141&reg=48&lang=1"
PAGE = catalog.ROOT / "data" / "raw" / "udise" / "press_release.html"
TIDY = catalog.ROOT / "data" / "tidy" / "udise_national.parquet"

# metric: (heading of the table, name of the row)
TABLES = {
    "retention_secondary": ("Retention Rate (%)", "Secondary"),
    "ger_secondary": ("Gross Enrolment Ratio (GER) (%)", "Secondary"),
    "schools_computer": ("Schools with Computer Access (in %)", "Computer"),
    "schools_internet": ("Schools with Internet Facility (in %)", "Internet"),
    "schools_electricity": ("Schools with basic infrastructure (in %)", "Electricity"),
    "schools_drinking_water": ("Schools with basic infrastructure (in %)", "Drinking water"),
    "schools_girls_toilet": ("Schools with basic infrastructure (in %)", "Girls Toilets"),
}
YEARS = re.compile(r"\b20\d\d-\d\d(?: 20\d\d-\d\d){3}\b")


def fetch() -> None:
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    response = requests.get(URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
    response.raise_for_status()
    PAGE.write_text(response.text, encoding="utf-8")


def _rows(text: str) -> list[dict]:
    years = YEARS.search(text)[0].split()
    if set(YEARS.findall(text)) != {" ".join(years)}:
        raise ValueError("the tables cover different years")
    rows = []
    for metric, (heading, label) in TABLES.items():
        table = text[text.index(heading):]
        numbers = re.search(rf"{label} ((?:\d+\.\d ){{4}})", table)
        if not numbers or numbers.start() > 400:
            raise ValueError(f"no {label!r} row under {heading!r}")
        rows += [
            {"period": year, "metric": metric, "value": float(value)}
            for year, value in zip(years, numbers[1].split(), strict=True)
        ]
    return rows


def tidy() -> None:
    page = unescape(re.sub(r"<[^>]+>", " ", PAGE.read_text(encoding="utf-8")))
    table = pd.DataFrame(_rows(re.sub(r"\s+", " ", page)))
    table.to_parquet(TIDY, index=False)


def register() -> None:
    latest = pd.read_parquet(TIDY).period.max()
    catalog.register({
        "series_id": "udise.national_trends",
        "name": "School facilities, enrolment and retention, national, 2022-23 onwards",
        "pillar": "social",
        "source": "Ministry of Education UDISE+, press release",
        "source_class": "admin-mis",
        "source_url": URL,
        "access_date": date.today().isoformat(),
        "last_updated": f"UDISE+ {latest}",
        "reporting_lag": "Annual administrative school census",
        "coverage": "national",
        "revision_policy": "Each release restates the three earlier years",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["admin-mis"],
        "caveats": ["Schools report these figures themselves.",
                    "A comparable FY2015 infrastructure baseline was not acquired."],
        "unit": "%",
        "fy_or_cy": "FY",
        "frequency": "annual",
        "reconstructed": False,
    })
