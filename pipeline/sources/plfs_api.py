"""Monthly employment figures, from the MoSPI labour-force survey API.

The API no longer returns yearly results, so the yearly rows and tables already in
data/tidy are kept as they are.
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

API_URL = "https://api.mospi.gov.in/api/plfs/getData"
OPENAPI_URL = "https://api.mospi.gov.in/layout/swagger_user_plfs.yaml"
RAW_DIR = catalog.ROOT / "data" / "raw" / "plfs_api"
MANIFEST = RAW_DIR / "manifest.json"
OLD_TIDY = catalog.ROOT / "data" / "tidy" / "plfs_api_old_design.parquet"
EDUCATION_TIDY = catalog.ROOT / "data" / "tidy" / "plfs_api_education.parquet"
CURRENT_TIDY = catalog.ROOT / "data" / "tidy" / "plfs_api_current.parquet"

INDICATORS = {
    1: ("lfpr", "LFPR (Labour Force Participation Rate, in per cent)"),
    2: ("wpr", "WPR (Worker Population Ratio, in per cent)"),
    3: ("unemployment_rate", "UR (Unemployment Rate, in per cent)"),
}

MONTH_ORDER = {
    month: index for index, month in enumerate(
        ("January", "February", "March", "April", "May", "June", "July",
         "August", "September", "October", "November", "December"), start=1)
}

def _query_id(kind: str, **parts: object) -> str:
    suffix = "_".join(f"{key}-{value}" for key, value in parts.items())
    return f"{kind}_{suffix}"


def _specs() -> list[dict]:
    return [
        {
            "id": _query_id("current_monthly", indicator=indicator, year=year, gender="person"),
            "indicator": indicator,
            "params": {
                "indicator_code": indicator, "year": year,
                "frequency_code": 3, "state_code": 99,
                "gender_code": 3, "sector_code": 3, "age_code": 1,
                "Format": "JSON",
            },
        }
        for year in range(2025, date.today().year + 1) for indicator in INDICATORS
    ]


def _raw_path(spec: dict) -> Path:
    return RAW_DIR / f"{spec['id']}.json"


def _fetch_one(session: requests.Session, spec: dict) -> dict:
    rows: list[dict] = []
    page = 1
    total_pages = total_records = None
    while True:
        params = {**spec["params"], "page": page}
        response = session.get(API_URL, params=params, timeout=120)
        response.raise_for_status()
        payload = response.json()
        if payload.get("error"):
            raise RuntimeError(f"PLFS API rejected {spec['id']}: {payload['error']}")
        if payload.get("statusCode") is not True:
            raise RuntimeError(f"PLFS API returned an invalid payload for {spec['id']}: {payload}")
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
        "url": API_URL, "params": spec["params"],
        "access_date": date.today().isoformat(),
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "page_count": total_pages, "row_count": total_records,
        "sha256": hashlib.sha256(canonical).hexdigest(), "rows": rows,
    }


def fetch() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    session = open_session("MOSPI_PLFS_API_TOKEN")
    manifest = {}
    force_refresh = refreshing()
    for spec in _specs():
        path = _raw_path(spec)
        stale_query = False
        if path.exists():
            stale_query = json.loads(path.read_text()).get("params") != spec["params"]
        if force_refresh or not path.exists() or stale_query:
            path.write_text(json.dumps(_fetch_one(session, spec), indent=2,
                                       ensure_ascii=False) + "\n")
        raw = json.loads(path.read_text())
        manifest[path.name] = {
            key: raw[key] for key in
            ("url", "params", "access_date", "page_count", "row_count", "sha256")
        }
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")


def _load(spec: dict) -> dict:
    return json.loads(_raw_path(spec).read_text())


def _current_frame() -> pd.DataFrame:
    held = pd.read_parquet(CURRENT_TIDY)
    out = []
    for spec in _specs():
        raw = _load(spec)
        metric, label = INDICATORS[spec["indicator"]]
        for row in raw["rows"]:
            if any(row.get(field) is not None for field in
                   ("religion", "socialGroup", "General_Education", "weekly_status")):
                raise ValueError(f"{spec['id']}: redesigned monthly dimensions changed")
            if row.get("indicator") != label:
                raise ValueError(f"{spec['id']}: indicator label changed")
            month = row.get("month")
            if month not in MONTH_ORDER:
                raise ValueError(f"{spec['id']}: unknown month {month!r}")
            out.append({
                "metric": metric, "year": int(row["year"]),
                "frequency": "monthly", "month": month,
                "gender": row["gender"], "sector": row["sector"],
                "age_band": row["AgeGroup"], "status": "CWS",
                "education_level": "all", "value": float(row["value"]),
                "unit": row["unit"],
                "survey_design": "plfs_redesign_calendar_2025_onward",
                "source_ref": _raw_path(spec).name, "source_url": API_URL,
                "access_date": raw["access_date"], "snapshot_sha256": raw["sha256"],
            })
    frame = pd.concat([held[held.frequency.eq("annual")], pd.DataFrame(out)], ignore_index=True)
    key = ["metric", "year", "frequency", "month", "gender", "sector",
           "age_band", "status", "education_level", "survey_design"]
    conflicts = frame.groupby(key, dropna=False).value.nunique()
    if (conflicts > 1).any():
        raise ValueError("PLFS current API rows contain conflicting duplicate keys")
    # The API has returned some months twice.
    frame = frame.drop_duplicates(key)
    frame["month_number"] = frame.month.map(MONTH_ORDER)
    frame = frame.sort_values(
        ["frequency", "year", "metric", "gender", "education_level",
         "month_number"], na_position="last").drop(columns="month_number").reset_index(drop=True)

    monthly = frame[frame.frequency == "monthly"]
    if set(monthly.metric) != {metric for metric, _label in INDICATORS.values()}:
        raise ValueError("PLFS redesigned monthly panel is missing a headline metric")
    for (metric, year), group in monthly.groupby(["metric", "year"]):
        observed = sorted(group.month.map(MONTH_ORDER))
        if observed != list(range(min(observed), max(observed) + 1)):
            raise ValueError(f"PLFS monthly coverage has a hole for {metric} {year}: {observed}")
    latest_by_metric = {
        metric: max(zip(group.year, group.month.map(MONTH_ORDER)))
        for metric, group in monthly.groupby("metric")
    }
    if len(set(latest_by_metric.values())) != 1:
        raise ValueError(f"PLFS monthly headline metrics end in different months: {latest_by_metric}")
    return frame


def tidy() -> None:
    _current_frame().to_parquet(CURRENT_TIDY, index=False)


def register() -> None:
    manifest = json.loads(MANIFEST.read_text())
    access = max(row["access_date"] for row in manifest.values())
    current = pd.read_parquet(CURRENT_TIDY)
    year = int(current[current.frequency.eq("annual")].year.max())
    months = current[current.frequency.eq("monthly")]
    newest = months.loc[(months.year * 12 + months.month.map(MONTH_ORDER)).idxmax()]
    month = f"{newest.month} {newest.year}"
    catalog.register({
        "series_id": "mospi.plfs_current",
        "name": "PLFS redesigned calendar-year and monthly employment updates",
        "pillar": "economy", "source": "MoSPI PLFS API (eSankhyiki)",
        "source_class": "large-survey", "source_url": API_URL,
        "access_date": access, "last_updated": f"Calendar year {year}; monthly through {month}",
        "reporting_lag": "Monthly, quarterly and annual PLFS releases",
        "coverage": "national",
        "revision_policy": "API snapshots are content-hashed; later source revisions require review",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["large-survey"],
        "caveats": [
            "Held as unscored evidence; no registered rule reads this series.",
            "January 2025 introduced a redesigned calendar-year PLFS. These observations are stored separately and are never appended to the 2017-18–2023-24 annual survey series.",
            "Monthly estimates use current weekly status; annual estimates use usual status (principal plus subsidiary). They are separate reference periods and are never averaged, spliced or compared as one series.",
            "The live API returned exact duplicate March 2026 rows for each monthly headline metric on 2026-08-02. The transform collapses identical duplicate keys and fails on conflicting values.",
            "The redesigned 2025 annual API response does not publish the old-design education breakdown; education-to-employment evidence therefore ends at 2023-24.",
            "The API's 2025 worker-distribution response is not integrated: its redesigned fields are null and the returned regular-salaried value is not comparable with the old-design share.",
            "The public API currently works without a token although its OpenAPI schema declares authorization; authentication behavior may change.",
        ],
        "unit": "%", "fy_or_cy": "CY", "frequency": "monthly",
        "reconstructed": False,
    })
    catalog.register({
        "series_id": "mospi.plfs_api_education",
        "name": "PLFS national labour-force participation, work and unemployment by educational attainment",
        "pillar": "economy", "source": "MoSPI PLFS API (eSankhyiki)",
        "source_class": "large-survey", "source_url": API_URL,
        "access_date": pd.read_parquet(EDUCATION_TIDY).access_date.max(), "last_updated": "PLFS annual survey 2023-24",
        "reporting_lag": "Annual PLFS release", "coverage": "national",
        "revision_policy": "API snapshots are content-hashed; later source revisions require review",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["large-survey"],
        "caveats": [
            "Held as unscored evidence; no registered rule reads this series.",
            "All-India persons aged 15+, usual status (ps+ss), annual 2017-18 through 2023-24; rural/urban and sex detail remains in the annual-report evidence tables.",
            "Educational attainment is an employment stratifier, not a measure of enrollment, school facilities, instructional quality or learning outcomes; it cannot substitute for UDISE+ or ASER.",
            "The January 2025 redesign is not appended because its annual API response does not carry the same education breakdown.",
        ],
        "unit": "%", "fy_or_cy": "FY", "frequency": "annual",
        "reconstructed": False,
    })
