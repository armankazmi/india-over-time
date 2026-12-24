"""Consumer prices on the 2024 base, from the MoSPI API."""
from __future__ import annotations

import hashlib
import json
import os
import ssl
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .. import catalog


API = "https://api.mospi.gov.in/api/cpi/getCPIData"
RAW_DIR = catalog.ROOT / "data" / "raw" / "mospi_cpi_2024"
MANIFEST = RAW_DIR / "manifest.json"
TIDY_PATH = catalog.ROOT / "data" / "tidy" / "mospi_cpi_2024_monthly.parquet"

YEARS = (2025, 2026)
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


class _LegacyTLSAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        context = ssl.create_default_context()
        context.options |= getattr(ssl, "OP_LEGACY_SERVER_CONNECT", 0x4)
        kwargs["ssl_context"] = context
        return super().init_poolmanager(*args, **kwargs)


def _session() -> requests.Session:
    retry = Retry(total=3, backoff_factor=0.6,
                  status_forcelist=[429, 500, 502, 503, 504])
    session = requests.Session()
    session.mount("https://", _LegacyTLSAdapter(max_retries=retry))
    session.headers["User-Agent"] = "India-Since-2005 evidence pipeline"
    token = os.getenv("MOSPI_API_TOKEN")
    if token:
        session.headers["Authorization"] = token
    return session


def _query(state_code: int, sector_code: int, division_code: int, year: int,
           series: str = "Current") -> dict:
    # `limit` below 100 is rejected by the API with an empty payload rather than an
    # error, which is why every query here carries the same page size.
    return {
        "base_year": "2024", "series": series, "year": year,
        "state_code": state_code, "sector_code": sector_code,
        "division_code": division_code, "limit": 100, "Format": "JSON",
    }


def _groups() -> list[dict]:
    """The archived raw files, each one a named batch of API queries."""
    groups = []
    for year in YEARS:
        groups.append({
            "id": f"divisions_{year}", "kind": "divisions", "year": year,
            "queries": [_query(1, sector, division, year)
                        for sector in sorted(SECTOR_CODES)
                        for division in DIVISION_CODES],
        })
        groups.append({
            "id": f"states_{year}", "kind": "states", "year": year,
            "queries": [_query(state, sector, 0, year)
                        for state in sorted(STATE_CODES) if state != 1
                        for sector in sorted(SECTOR_CODES)],
        })
    groups.append({
        "id": "back_series", "kind": "back", "year": None,
        "queries": [_query(1, sector, 0, year, series="Back")
                    for year in BACK_YEARS
                    for sector in sorted(SECTOR_CODES)],
    })
    return groups


def _raw_path(group: dict) -> Path:
    return RAW_DIR / f"{group['id']}.json"


def _fetch_query(session: requests.Session, params: dict) -> list[dict]:
    rows: list[dict] = []
    page, total_pages, total_records = 1, None, None
    while True:
        response = session.get(API, params={**params, "page": page}, timeout=120)
        response.raise_for_status()
        payload = response.json()
        if payload.get("statusCode") is not True:
            raise RuntimeError(f"MoSPI API rejected {params}: {payload}")
        meta = payload.get("meta_data") or {}
        if page == 1:
            total_pages = int(meta.get("totalPages", 1) or 1)
            total_records = int(meta.get("totalRecords", len(payload.get("data", []))))
        rows.extend(payload.get("data", []))
        if page >= total_pages:
            break
        page += 1
    if len(rows) != total_records:
        raise ValueError(
            f"{params}: fetched {len(rows)} rows but API reports {total_records}")
    return rows


def _fetch_group(session: requests.Session, group: dict) -> dict:
    rows: list[dict] = []
    for params in group["queries"]:
        # A division query returns the whole COICOP tree beneath it: the division row,
        # then its groups, classes, sub-classes and the priced items themselves.
        keep_tree = group["kind"] == "divisions"
        for row in _fetch_query(session, params):
            if keep_tree or row.get("group") is None:
                rows.append(row)
    canonical = json.dumps(rows, sort_keys=True, ensure_ascii=False,
                           separators=(",", ":")).encode()
    return {
        "url": API, "queries": group["queries"],
        "access_date": date.today().isoformat(),
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "query_count": len(group["queries"]), "row_count": len(rows),
        "sha256": hashlib.sha256(canonical).hexdigest(), "rows": rows,
    }


def fetch() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    session = _session()
    manifest = {}
    refresh = os.getenv("MOSPI_CPI_2024_REFRESH") == "1"
    for group in _groups():
        path = _raw_path(group)
        stale = path.exists() and (
            json.loads(path.read_text()).get("queries") != group["queries"])
        if refresh or not path.exists() or stale:
            path.write_text(json.dumps(_fetch_group(session, group), indent=2,
                                       ensure_ascii=False) + "\n")
        raw = json.loads(path.read_text())
        manifest[path.name] = {
            key: raw[key] for key in
            ("url", "access_date", "query_count", "row_count", "sha256")
        }
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")


# The five levels the API returns, deepest first.
LEVELS = ("item", "sub_class", "class", "group")


def _level_of(row: dict) -> str:
    for field in LEVELS:
        if row.get(field):
            return "class" if field == "class" else field
    return "division"


def _name_of(row: dict) -> str:
    for field in LEVELS:
        if row.get(field):
            return row[field]
    return row["division"]


def _frame() -> pd.DataFrame:
    rows = []
    for group in _groups():
        raw = json.loads(_raw_path(group).read_text())
        for row in raw["rows"]:
            expected_series = "Back" if group["kind"] == "back" else "Current"
            if (row.get("base_year"), row.get("series")) != ("2024", expected_series):
                raise ValueError(f"{group['id']}: base/series filter drifted")
            month = row.get("month")
            if month not in MONTHS:
                raise ValueError(f"{group['id']}: unknown month {month!r}")
            if row.get("index") is None:
                continue
            rows.append({
                "year": int(row["year"]), "month": month,
                "month_number": MONTHS[month],
                "state": row["state"], "sector": row["sector"],
                "division": row["division"],
                "group": row.get("group"),
                "class_name": row.get("class"),
                "sub_class": row.get("sub_class"),
                "item": row.get("item"),
                "level": _level_of(row),
                "name": _name_of(row),
                # `Current` is the index MoSPI compiles on the 2024 basket.
                "series": row["series"],
                # The publisher's COICOP code for whichever level this row is.
                "division_code": (None if row.get("code") is None
                                  else str(row["code"])),
                "index": float(row["index"]),
                # January-to-December 2025 is the base year's own first run and carries
                # no y/y field.
                "inflation_yoy": (float(row["inflation"])
                                  if row.get("inflation") is not None else None),
                "base_year": "2024",
                "source_ref": _raw_path(group).name, "source_url": API,
                "access_date": raw["access_date"],
                "snapshot_sha256": raw["sha256"],
            })
    frame = pd.DataFrame(rows)
    key = ["year", "month_number", "state", "sector", "division", "level", "name",
           "series"]
    conflicts = frame.groupby(key, dropna=False)[["index", "inflation_yoy"]].nunique()
    if (conflicts > 1).any(axis=None):
        raise ValueError("base-2024 CPI has conflicting duplicate observations")
    frame = frame.drop_duplicates(key).reset_index(drop=True)

    current = frame[frame.series.eq("Current")]
    headline = current[current.state.eq("All India") & current.sector.eq("Combined")
                       & current.division.eq("CPI (General)")
                       & current.level.eq("division")].sort_values(
                         ["year", "month_number"])
    for year, chunk in headline.groupby("year"):
        observed = sorted(chunk.month_number)
        if observed != list(range(1, max(observed) + 1)):
            raise ValueError(f"base-2024 CPI has a monthly hole in {year}: {observed}")
    if int(headline.iloc[0].year) != 2025 or int(headline.iloc[0].month_number) != 1:
        raise ValueError("base-2024 CPI should start in January 2025")
    states = current[current.division.eq("CPI (General)") & current.level.eq("division")]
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
    if national[national.level.eq("division")].division.nunique() != 13:
        raise ValueError("base-2024 CPI should carry the general index and 12 divisions")
    # Every level below the division must be present, or the tree was filtered somewhere
    # between the API and here.
    observed = set(national.level)
    if observed != {"division", "group", "class", "sub_class", "item"}:
        raise ValueError(f"base-2024 CPI is missing COICOP levels: {sorted(observed)}")
    # Every row below the division names the division it sits under, so a reader can
    # always see which headline a priced item belongs to.
    if national[~national.level.eq("division")].division.isna().any():
        raise ValueError("a sub-division row has lost its division")

    # The linked back series, checked against what the publisher says it is: all-India
    # only, general index only, three sectors, January 2013 to December 2024.
    back = frame[frame.series.eq("Back")]
    if set(back.state) != {"All India"}:
        raise ValueError("the back series is published for All India only")
    if set(back.level) != {"division"} or set(back.name) != {"CPI (General)"}:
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
                & frame.division.eq("CPI (General)")
                & frame.level.eq("division")].sort_values(
                    ["year", "month_number"]).iloc[-1]
    return int(row.year), int(row.month_number)


def _read() -> pd.DataFrame:
    return pd.read_parquet(TIDY_PATH)


def tidy() -> None:
    TIDY_PATH.parent.mkdir(parents=True, exist_ok=True)
    _frame().to_parquet(TIDY_PATH, index=False)


def register() -> None:
    manifest = json.loads(MANIFEST.read_text())
    access = max(row["access_date"] for row in manifest.values())
    year, month = latest_month()
    stamp = f"{[m for m, n in MONTHS.items() if n == month][0]} {year} (provisional)"
    catalog.register({
        "series_id": "mospi.cpi_2024_full",
        "name": "CPI base 2024=100 — the COICOP tree, state general index and the publisher's linked back series",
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
