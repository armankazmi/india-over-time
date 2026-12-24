"""Current consumer prices and industrial production, from the MoSPI API.

Kept apart from the 2012-base price record.
"""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from .. import catalog
from ._mospi import open_session, refreshing


CPI_API = "https://api.mospi.gov.in/api/cpi/getCPIData"
IIP_MONTHLY_API = "https://api.mospi.gov.in/api/iip/getIIPMonthly"
IIP_ANNUAL_API = "https://api.mospi.gov.in/api/iip/getIIPAnnual"
LIBRARY_URL = "https://github.com/nso-india/mospi-esankhyiki"
RAW_DIR = catalog.ROOT / "data" / "raw" / "mospi_current_pulse"
MANIFEST = RAW_DIR / "manifest.json"
CPI_TIDY = catalog.ROOT / "data" / "tidy" / "mospi_cpi_2024_current.parquet"
IIP_TIDY = catalog.ROOT / "data" / "tidy" / "mospi_iip_2022_23_current.parquet"

MONTHS = {
    month: number for number, month in enumerate(
        ("January", "February", "March", "April", "May", "June", "July",
         "August", "September", "October", "November", "December"), start=1)
}


def _specs() -> list[dict]:
    specs = []
    for year in range(2025, date.today().year + 1):
        specs.append({
            "id": f"cpi_current_{year}", "kind": "cpi", "url": CPI_API,
            "params": {
                "base_year": "2024", "series": "Current", "year": year,
                "state_code": 1, "sector_code": 3, "division_code": 0,
                "limit": 100, "Format": "JSON",
            },
        })
    for year in range(2023, date.today().year + 1):
        specs.append({
            "id": f"iip_monthly_{year}", "kind": "iip_monthly",
            "url": IIP_MONTHLY_API,
            "params": {
                "base_year": "2022-23", "year": year,
                "category_code": 4, "type": "General", "limit": 100,
                "Format": "JSON",
            },
        })
    specs.append({
        "id": "iip_annual", "kind": "iip_annual", "url": IIP_ANNUAL_API,
        "params": {
            "base_year": "2022-23", "category_code": 4,
            "type": "General", "limit": 100, "Format": "JSON",
        },
    })
    return specs


def _raw_path(spec: dict) -> Path:
    return RAW_DIR / f"{spec['id']}.json"


def _fetch_one(session: requests.Session, spec: dict) -> dict:
    rows: list[dict] = []
    page = 1
    total_pages = total_records = None
    while True:
        response = session.get(spec["url"], params={**spec["params"], "page": page},
                               timeout=120)
        response.raise_for_status()
        payload = response.json()
        if payload.get("statusCode") is not True:
            raise RuntimeError(f"MoSPI API rejected {spec['id']}: {payload}")
        meta = payload.get("meta_data") or {}
        if page == 1:
            total_pages = int(meta.get("totalPages", 1))
            total_records = int(meta.get("totalRecords", len(payload.get("data", []))))
        rows.extend(payload.get("data", []))
        if page >= total_pages:
            break
        page += 1
    if len(rows) != total_records:
        raise ValueError(
            f"{spec['id']}: fetched {len(rows)} rows but API reports {total_records}")
    canonical = json.dumps(rows, sort_keys=True, ensure_ascii=False,
                           separators=(",", ":")).encode()
    return {
        "url": spec["url"], "params": spec["params"],
        "access_date": date.today().isoformat(),
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "page_count": total_pages, "row_count": total_records,
        "sha256": hashlib.sha256(canonical).hexdigest(), "rows": rows,
    }


def fetch() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    session = open_session()
    manifest = {}
    refresh = refreshing()
    for spec in _specs():
        path = _raw_path(spec)
        stale = path.exists() and (
            json.loads(path.read_text()).get("params") != spec["params"]
            or json.loads(path.read_text()).get("url") != spec["url"])
        if refresh or not path.exists() or stale:
            path.write_text(json.dumps(_fetch_one(session, spec), indent=2,
                                       ensure_ascii=False) + "\n")
        raw = json.loads(path.read_text())
        manifest[path.name] = {
            key: raw[key] for key in
            ("url", "params", "access_date", "page_count", "row_count", "sha256")
        }
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")


def _provenance(spec: dict, raw: dict) -> dict:
    return {
        "source_ref": _raw_path(spec).name, "source_url": spec["url"],
        "access_date": raw["access_date"], "snapshot_sha256": raw["sha256"],
    }


def _deduplicate(frame: pd.DataFrame, key: list[str], label: str) -> pd.DataFrame:
    conflicts = frame.groupby(key, dropna=False)[["index", "growth_yoy"]].nunique()
    if (conflicts > 1).any(axis=None):
        raise ValueError(f"{label} contains conflicting duplicate observation keys")
    return frame.drop_duplicates(key).reset_index(drop=True)


def _cpi_frame() -> pd.DataFrame:
    rows = []
    for spec in _specs():
        if spec["kind"] != "cpi":
            continue
        raw = json.loads(_raw_path(spec).read_text())
        for row in raw["rows"]:
            if (row.get("base_year"), row.get("series"), row.get("state"),
                    row.get("sector"), row.get("division")) != (
                    "2024", "Current", "All India", "Combined", "CPI (General)"):
                raise ValueError(f"{spec['id']}: CPI headline filter drifted")
            month = row.get("month")
            if month not in MONTHS:
                raise ValueError(f"{spec['id']}: unknown CPI month {month!r}")
            rows.append({
                "metric": "headline_cpi", "year": int(row["year"]),
                "month": month, "month_number": MONTHS[month],
                "index": float(row["index"]),
                # The current table begins in January 2025 and leaves that first year's
                # y/y field null.
                "growth_yoy": (float(row["inflation"])
                               if row.get("inflation") is not None else None),
                "base_year": "2024", "geography": "All India",
                "sector": "Combined", **_provenance(spec, raw),
            })
    frame = pd.DataFrame(rows).sort_values(["year", "month_number"])
    frame = _deduplicate(frame, ["metric", "year", "month_number", "base_year",
                                 "geography", "sector"], "CPI 2024 current")
    for year, group in frame.groupby("year"):
        observed = sorted(group.month_number)
        if observed != list(range(min(observed), max(observed) + 1)):
            raise ValueError(f"CPI 2024 current has a monthly hole in {year}: {observed}")
    return frame


def _iip_frame() -> pd.DataFrame:
    rows = []
    for spec in _specs():
        if not spec["kind"].startswith("iip"):
            continue
        raw = json.loads(_raw_path(spec).read_text())
        for row in raw["rows"]:
            if (row.get("base_year"), row.get("type"), row.get("category")) != (
                    "2022-23", "General", "General"):
                raise ValueError(f"{spec['id']}: IIP headline filter drifted")
            if spec["kind"] == "iip_monthly":
                month = row.get("month")
                if month not in MONTHS:
                    raise ValueError(f"{spec['id']}: unknown IIP month {month!r}")
                period = str(row["year"])
                month_number = MONTHS[month]
            else:
                month = None
                month_number = None
                period = str(row["year"])
            rows.append({
                "metric": "headline_iip", "frequency": (
                    "monthly" if spec["kind"] == "iip_monthly" else "annual"),
                "period": period, "year": (
                    int(row["year"]) if spec["kind"] == "iip_monthly" else None),
                "month": month, "month_number": month_number,
                "index": float(row["index"]),
                "growth_yoy": float(row["growth_rate"]),
                "base_year": "2022-23", **_provenance(spec, raw),
            })
    frame = pd.DataFrame(rows)
    key = ["metric", "frequency", "period", "month_number", "base_year"]
    frame = _deduplicate(frame, key, "IIP 2022-23 current")
    monthly = frame[frame.frequency == "monthly"].sort_values(["year", "month_number"])
    for year, group in monthly.groupby("year"):
        observed = sorted(group.month_number.astype(int))
        if observed != list(range(min(observed), max(observed) + 1)):
            raise ValueError(f"IIP current has a monthly hole in {year}: {observed}")
    return frame.sort_values(["frequency", "period", "month_number"], na_position="last")


def tidy() -> None:
    CPI_TIDY.parent.mkdir(parents=True, exist_ok=True)
    _cpi_frame().to_parquet(CPI_TIDY, index=False)
    _iip_frame().to_parquet(IIP_TIDY, index=False)


def register() -> None:
    manifest = json.loads(MANIFEST.read_text())
    access = max(row["access_date"] for row in manifest.values())
    cpi = pd.read_parquet(CPI_TIDY).sort_values(["year", "month_number"]).iloc[-1]
    iip = pd.read_parquet(IIP_TIDY)
    iip_month = iip[iip.frequency.eq("monthly")].sort_values(["year", "month_number"]).iloc[-1]
    iip_label = f"{iip_month.month} {int(iip_month.year)}"
    iip_year = iip[iip.frequency.eq("annual")].period.max()
    catalog.register({
        "series_id": "mospi.cpi_2024_current",
        "name": "CPI headline current series (base 2024=100)",
        "pillar": "economy", "source": "MoSPI CPI API (eSankhyiki)",
        "source_class": "national-accounts-rbi", "source_url": CPI_API,
        "access_date": access, "last_updated": f"{cpi.month} {cpi.year} (provisional)",
        "reporting_lag": "~2 weeks after the reference month",
        "coverage": "national",
        "revision_policy": "Latest month provisional; preceding month finalized in the next release",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["national-accounts-rbi"],
        "caveats": [
            "Held as current unscored evidence; no registered rule reads this series.",
            "Base 2024=100 changes the basket, weights and classification. It is stored separately from the base-2012 CPI used by E6 and is never spliced into that scored series.",
            "The API supplies monthly index and year-on-year inflation but no official current annual observation; the public card therefore has no annual toggle.",
            "The API response does not expose provisional/final status as a row field; the latest status is checked against the corresponding official monthly release.",
        ],
        "unit": "index (2024=100) / % y/y", "fy_or_cy": "CY",
        "frequency": "monthly", "reconstructed": False,
    })
    catalog.register({
        "series_id": "mospi.iip_2022_23_current",
        "name": "Index of Industrial Production current series (base 2022-23=100)",
        "pillar": "economy", "source": "MoSPI IIP API (eSankhyiki)",
        "source_class": "national-accounts-rbi", "source_url": IIP_MONTHLY_API,
        "access_date": access, "last_updated": f"{iip_label} quick estimate; FY{iip_year} annual",
        "reporting_lag": "~4 weeks after the reference month",
        "coverage": "national",
        "revision_policy": "Monthly quick estimate followed by revisions; API snapshots are content-hashed",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["national-accounts-rbi"],
        "caveats": [
            "Held as current unscored evidence; no registered rule reads this series.",
            "Base 2022-23=100 changes the item basket, weights and sectoral coverage; this current pulse is not spliced into an older IIP series.",
            "Monthly IIP levels are seasonal and should be read against the same month a year earlier; the public chart therefore emphasizes the API's published year-on-year growth rate.",
            f"The API does not expose a per-row revision-status field. {iip_label} is labelled as the quick estimate; the annual toggle identifies the API's FY{iip_year} observation without inferring a status.",
        ],
        "unit": "index (2022-23=100) / % y/y", "fy_or_cy": "FY",
        "frequency": "monthly", "reconstructed": False,
    })
