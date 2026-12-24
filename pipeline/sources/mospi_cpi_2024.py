"""Consumer prices on the 2024 base, from the MoSPI API."""
from __future__ import annotations

import hashlib
import json
from datetime import date

import pandas as pd
import requests

from .. import catalog
from ._mospi import open_session, refreshing


API = "https://api.mospi.gov.in/api/cpi/getCPIData"
RAW_DIR = catalog.ROOT / "data" / "raw" / "mospi_cpi_2024"
NEW_ROWS = RAW_DIR / "new_rows.json"
TIDY_PATH = catalog.ROOT / "data" / "tidy" / "mospi_cpi_2024_monthly.parquet"

# MoSPI's own linked back series, published 12 February 2026: the base-2012 record
# carried onto the 2024 base with a linking factor derived from the 2025 overlap year.
BACK_YEARS = tuple(range(2013, 2025))

# The API's own state codes, enumerated by walking `state_code` and reading back the
# `state` field it returns.
STATE_CODES = {
    1: "All India", 2: "Andaman And Nicobar Islands", 3: "Andhra Pradesh",
    4: "Arunachal Pradesh", 5: "Assam", 6: "Bihar", 7: "Chandigarh",
    8: "Chhattisgarh", 9: "Goa", 10: "Gujarat", 11: "Haryana",
    12: "Himachal Pradesh", 13: "Jammu And Kashmir", 14: "Jharkhand",
    15: "Karnataka", 16: "Kerala", 17: "Ladakh", 18: "Lakshadweep",
    19: "Madhya Pradesh", 20: "Maharashtra", 21: "Manipur", 22: "Meghalaya",
    23: "Mizoram", 24: "Nagaland", 25: "NCT of Delhi", 26: "Odisha",
    27: "Puducherry", 28: "Punjab", 29: "Rajasthan", 30: "Sikkim",
    31: "Tamil Nadu", 32: "Telangana",
    33: "The Dadra And Nagar Haveli And Daman And Diu", 34: "Tripura",
    35: "Uttar Pradesh", 36: "Uttarakhand", 37: "West Bengal",
}

SECTOR_CODES = {1: "Rural", 2: "Urban", 3: "Combined"}

# division_code 0 is the general index; 1-12 are the COICOP-2018 divisions.
DIVISION_CODES = tuple(range(0, 13))

MONTHS = {
    month: number for number, month in enumerate(
        ("January", "February", "March", "April", "May", "June", "July",
         "August", "September", "October", "November", "December"), start=1)
}


def _get(session: requests.Session, sector: int, year: int, **filters: str | int) -> list[dict]:
    """Return the first page of rows, leaving out the items inside a division."""
    response = session.get(API, timeout=60, params={
        "base_year": "2024", "series": "Current", "year": year, "sector_code": sector,
        # The API returns nothing if `limit` is below 100.
        "limit": 100, "Format": "JSON", **filters,
    })
    response.raise_for_status()
    payload = response.json()
    if payload.get("statusCode") is not True:
        raise RuntimeError(f"MoSPI API rejected {response.url}: {payload}")
    return [row for row in payload.get("data", []) if row.get("group") is None]


def _months_to_read(session: requests.Session) -> list[tuple[int, int]]:
    """Return the newest two months held, which may be revised, and every later month."""
    year, month = latest_month()
    first = (year, month - 1) if month > 1 else (year - 1, 12)
    published = [
        (int(row["year"]), MONTHS[row["month"]])
        for each in range(first[0], date.today().year + 1)
        for row in _get(session, 3, each, state_code=1, division_code=0)
    ]
    return sorted(period for period in published if period >= first)


def fetch() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if NEW_ROWS.exists() and not refreshing():
        return
    session = open_session()
    months = _months_to_read(session)
    rows: list[dict] = []
    for year, month in months:
        for sector in sorted(SECTOR_CODES):
            # Rows for whole divisions come before their items, so one page is enough.
            national = _get(session, sector, year, month_code=month, state_code=1,
                            division_code=",".join(map(str, DIVISION_CODES)))
            if len(national) != len(DIVISION_CODES):
                raise ValueError(f"{year}-{month:02d}: {len(national)} divisions")
            states = _get(session, sector, year, month_code=month, division_code=0)
            rows += national + [row for row in states if row["state"] != "All India"]
    canonical = json.dumps(rows, sort_keys=True, ensure_ascii=False).encode()
    NEW_ROWS.write_text(json.dumps({
        "url": API, "access_date": date.today().isoformat(),
        "sha256": hashlib.sha256(canonical).hexdigest(), "rows": rows,
    }, ensure_ascii=False))


def _new_rows() -> pd.DataFrame:
    raw = json.loads(NEW_ROWS.read_text())
    rows = []
    for row in raw["rows"]:
        if (row.get("base_year"), row.get("series")) != ("2024", "Current"):
            raise ValueError("the API returned a different base or series")
        if row.get("index") is None:
            continue
        rows.append({
            "year": int(row["year"]), "month": row["month"],
            "month_number": MONTHS[row["month"]],
            "state": row["state"], "sector": row["sector"], "division": row["division"],
            "series": row["series"],
            "division_code": None if row.get("code") is None else str(row["code"]),
            "index": float(row["index"]),
            # The first year on a new base has no figure for a year earlier.
            "inflation_yoy": (
                float(row["inflation"]) if row.get("inflation") is not None else None),
            "base_year": "2024", "source_ref": NEW_ROWS.name, "source_url": API,
            "access_date": raw["access_date"], "snapshot_sha256": raw["sha256"],
        })
    return pd.DataFrame(rows)


def _frame() -> pd.DataFrame:
    """Add the new rows to the months already held."""
    key = ["year", "month_number", "state", "sector", "division", "series"]
    new = _new_rows()
    if new.duplicated(key).any():
        raise ValueError("base-2024 CPI has repeated observations")
    frame = pd.concat([_read(), new], ignore_index=True).drop_duplicates(key, keep="last")

    current = frame[frame.series.eq("Current")]
    headline = current[current.state.eq("All India") & current.sector.eq("Combined")
                       & current.division.eq("CPI (General)")].sort_values(
                         ["year", "month_number"])
    for year, chunk in headline.groupby("year"):
        observed = sorted(chunk.month_number)
        if observed != list(range(1, max(observed) + 1)):
            raise ValueError(f"base-2024 CPI has a monthly hole in {year}: {observed}")
    if int(headline.iloc[0].year) != 2025 or int(headline.iloc[0].month_number) != 1:
        raise ValueError("base-2024 CPI should start in January 2025")
    states = current[current.division.eq("CPI (General)")]
    missing = set(STATE_CODES.values()) - set(states.state)
    if missing:
        raise ValueError(f"base-2024 CPI is missing states: {sorted(missing)}")
    # One documented sector gap, pinned so a future silent drop still fails: the 2024
    # base publishes no Rural index for Chandigarh, where the 2012 base did.
    expected_gaps = {("Chandigarh", "Rural")}
    observed_gaps = {
        (state, sector)
        for sector in SECTOR_CODES.values()
        for state in set(STATE_CODES.values())
                     - set(states[states.sector.eq(sector)].state)
    }
    if observed_gaps != expected_gaps:
        raise ValueError(f"base-2024 CPI sector coverage changed: {sorted(observed_gaps)}")
    national = current[current.state.eq("All India")]
    if national.division.nunique() != 13:
        raise ValueError("base-2024 CPI should carry the general index and 12 divisions")
    # The linked back series, checked against what the publisher says it is: all-India
    # only, general index only, three sectors, January 2013 to December 2024.
    back = frame[frame.series.eq("Back")]
    if set(back.state) != {"All India"}:
        raise ValueError("the back series is published for All India only")
    if set(back.division) != {"CPI (General)"}:
        raise ValueError("the back series is published at the general level only")
    if set(back.sector) != set(SECTOR_CODES.values()):
        raise ValueError("the back series should carry all three sectors")
    for sector, chunk in back.groupby("sector"):
        months = sorted(zip(chunk.year, chunk.month_number))
        if len(months) != len(BACK_YEARS) * 12:
            raise ValueError(f"back series {sector} is not month-complete")
        if (months[0], months[-1]) != ((2013, 1), (2024, 12)):
            raise ValueError(f"back series {sector} does not span 2013-2024")
    # The publisher's linking factor, checked rather than assumed: the FAQ puts the
    # combined factor at 0.5267 against the base-2012 record.
    combined = back[back.sector.eq("Combined")].set_index(["year", "month_number"])
    if round(float(combined.loc[(2013, 12), "index"]), 2) != 60.30:
        raise ValueError("back series December 2013 fixed-value check failed")
    if round(float(combined.loc[(2024, 12), "index"]), 2) != 102.90:
        raise ValueError("back series December 2024 fixed-value check failed")
    return frame.sort_values(["state", "sector", "division", "year", "month_number"])


def latest_month(frame: pd.DataFrame | None = None) -> tuple[int, int]:
    frame = _read() if frame is None else frame
    row = frame[frame.state.eq("All India") & frame.sector.eq("Combined")
                & frame.division.eq("CPI (General)")].sort_values(
                    ["year", "month_number"]).iloc[-1]
    return int(row.year), int(row.month_number)


def _read() -> pd.DataFrame:
    return pd.read_parquet(TIDY_PATH)


def tidy() -> None:
    TIDY_PATH.parent.mkdir(parents=True, exist_ok=True)
    _frame().to_parquet(TIDY_PATH, index=False)


def register() -> None:
    access = json.loads(NEW_ROWS.read_text())["access_date"]
    year, month = latest_month()
    stamp = f"{[m for m, n in MONTHS.items() if n == month][0]} {year} (provisional)"
    catalog.register({
        "series_id": "mospi.cpi_2024_full",
        "name": "CPI base 2024=100 — divisions, state general index and the publisher's linked back series",
        "pillar": "economy", "source": "MoSPI CPI API (eSankhyiki)",
        "source_class": "national-accounts-rbi", "source_url": API,
        "access_date": access, "last_updated": stamp,
        "reporting_lag": "~2 weeks after the reference month",
        "coverage": "state",
        "revision_policy": "Latest month provisional; preceding month finalized in the next release",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["national-accounts-rbi"],
        "caveats": [
            "Held as current unscored evidence; no registered rule reads this series.",
            "Base 2024=100 changes the basket, the weights and the classification: "
            "spending is grouped into COICOP-2018 divisions, not the 2012 base's "
            "groups. It is never spliced into the base-2012 CPI that E6 reads.",
            "MoSPI publishes a linked back series on this base (series `Back`, "
            "released 12 February 2026): the base-2012 record carried onto 2024=100 "
            "with a linking factor derived from the 2025 overlap year, 0.5267 for "
            "Combined. It is all-India only, general index only, January 2013 to "
            "December 2024, and it is stored beside the compiled `Current` series, "
            "never merged into it.",
            "A linked value is the old basket rescaled, not the new basket priced "
            "backwards: no division, group or item history exists before January 2025, "
            "and none is derived here.",
            "Year-on-year inflation begins with January 2026, the first month with "
            "a same-month figure on this base. The 2025 months carry an index only.",
            "The API does not expose a provisional/final status field per row.",
        ],
        "unit": "index (2024=100) / % y/y", "fy_or_cy": "CY",
        "frequency": "monthly", "reconstructed": False,
    })
