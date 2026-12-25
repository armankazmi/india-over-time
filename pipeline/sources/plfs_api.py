"""Monthly employment figures, yearly pay and yearly state figures, from the MoSPI labour-force survey API.

The yearly employment rows and tables already in data/tidy are kept as they are.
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
YOUTH_TIDY = catalog.ROOT / "data" / "tidy" / "plfs_api_youth.parquet"
PAY_TIDY = catalog.ROOT / "data" / "tidy" / "plfs_api_pay.parquet"
STATES_TIDY = catalog.ROOT / "data" / "tidy" / "plfs_api_states.parquet"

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


def _youth_specs() -> list[dict]:
    return [
        {
            "id": _query_id("youth_monthly", year=year), "indicator": 3,
            "params": {
                "indicator_code": 3, "year": year, "frequency_code": 3, "state_code": 99,
                "age_code": 2, "limit": 200, "Format": "JSON",
            },
        }
        for year in range(2025, date.today().year + 1)
    ]


PAY_SPEC = {
    "id": "yearly_pay", "indicator": 6,
    "params": {
        "indicator_code": 6, "frequency_code": 1, "state_code": 99, "limit": 200, "Format": "JSON",
    },
}
PAY_LABEL = ("Average wage/salary earnings (Rs. 0.00) during the preceding calendar month "
             "from regular wage/salaried employment")

# metric: (indicator, publisher's age group or None, unit)
STATE_METRICS = {
    "labour_force": (1, "15 years and above", "%"),
    "unemployment": (3, "15 years and above", "%"),
    "youth_unemployment": (3, "15-29 years", "%"),
    "regular_pay": (6, None, "₹ a month"),
}
AGE_CODES = {"15 years and above": 1, "15-29 years": 2}
STATES_AND_INDIA = 37
# Yearly results before 2025 come from the earlier survey design.
FIRST_REDESIGNED_YEAR = 2025


def _state_specs() -> dict[str, dict]:
    specs = {}
    for metric, (indicator, age, _unit) in STATE_METRICS.items():
        params = {"indicator_code": indicator, "frequency_code": 1, "sector_code": 3,
                  "gender_code": "1,2,3", "limit": 200, "Format": "JSON"}
        if age:
            params |= {"age_code": AGE_CODES[age], "weekly_status_code": 1}
        specs[metric] = {"id": f"states_{metric}", "indicator": indicator, "params": params}
    return specs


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
    for spec in (*_specs(), *_youth_specs(), PAY_SPEC, *_state_specs().values()):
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


def _rows(spec: dict, label: str) -> pd.DataFrame:
    raw = _load(spec)
    table = pd.DataFrame(raw["rows"])
    if set(table.indicator) != {label} or set(table.state) != {"All India"}:
        raise ValueError(f"{spec['id']}: unexpected indicator or state")
    return table.assign(
        value=table.value.astype(float), source_ref=_raw_path(spec).name, source_url=API_URL,
        access_date=raw["access_date"], snapshot_sha256=raw["sha256"])


def _unique(table: pd.DataFrame, key: list[str], columns: list[str]) -> pd.DataFrame:
    """Drop rows the API returned twice, and stop if two of them disagree."""
    if (table.groupby(key).value.nunique() > 1).any():
        raise ValueError(f"conflicting values for the same {', '.join(key)}")
    provenance = ["source_ref", "source_url", "access_date", "snapshot_sha256"]
    return table.drop_duplicates(key)[[*columns, *provenance]].reset_index(drop=True)


def _youth_frame() -> pd.DataFrame:
    table = pd.concat([_rows(spec, INDICATORS[3][1]) for spec in _youth_specs()], ignore_index=True)
    if set(table.AgeGroup) != {"15-29 years"}:
        raise ValueError("youth unemployment covers other ages")
    table["year"] = table.year.astype(int)
    table["month_number"] = table.month.map(MONTH_ORDER)
    table = table.sort_values(["gender", "sector", "year", "month_number"])
    key = ["gender", "sector", "year", "month"]
    table = _unique(table, key, [*key, "month_number", "value"])
    for (gender, sector), rows in table.groupby(["gender", "sector"]):
        months = (rows.year * 12 + rows.month_number).tolist()
        if months != list(range(months[0], months[0] + len(months))):
            raise ValueError(f"a month of youth unemployment is missing for {gender}, {sector}")
    return table


def _pay_frame() -> pd.DataFrame:
    table = _rows(PAY_SPEC, PAY_LABEL)
    if set(table.year_type) != {"Calendar Year"}:
        raise ValueError("yearly pay no longer covers calendar years")
    table["year"] = table.year.str.removeprefix("PLFS ").astype(int)
    key = ["gender", "sector", "year"]
    table = _unique(table.sort_values(key), key, [*key, "value"])
    years = sorted(table.year.unique())
    if years != list(range(years[0], years[-1] + 1)) or len(table) != 9 * len(years):
        raise ValueError("yearly pay has a gap")
    return table


def _states_frame(pay: pd.DataFrame) -> pd.DataFrame:
    """Yearly figures for each state and all India, for villages and towns together."""
    tables = []
    breakdowns = ["religion", "socialGroup", "General_Education"]
    for metric, spec in _state_specs().items():
        _indicator, age, unit = STATE_METRICS[metric]
        raw = _load(spec)
        table = pd.DataFrame(raw["rows"])
        for column in set(breakdowns) & set(table):
            table = table[table[column].isna() | table[column].eq("all")]
        if age and (set(table.AgeGroup) != {age} or set(table.weekly_status) != {"PS+SS"}):
            raise ValueError(f"{spec['id']}: the age group or work status changed")
        if set(table.year_type) != {"Calendar Year"} or set(table.sector) != {"rural + urban"}:
            raise ValueError(f"{spec['id']}: the year type or area changed")
        tables.append(table.assign(
            metric=metric, unit=unit, value=table.value.astype(float),
            year=table.year.str.removeprefix("PLFS ").astype(int),
            source_ref=_raw_path(spec).name, source_url=API_URL,
            access_date=raw["access_date"], snapshot_sha256=raw["sha256"]))
    frame = pd.concat(tables, ignore_index=True)
    frame = frame[frame.year >= FIRST_REDESIGNED_YEAR]
    key = ["metric", "year", "gender", "state"]
    frame = _unique(frame.sort_values(key), key, [*key, "value", "unit"])
    if not frame.groupby(["metric", "year", "gender"]).state.nunique().eq(STATES_AND_INDIA).all():
        raise ValueError("yearly state figures do not cover every state")
    india = frame[frame.metric.eq("regular_pay") & frame.state.eq("All India")]
    national = pay[pay.sector.eq("rural + urban")].set_index(["year", "gender"]).value
    if any(national[row.year, row.gender] != row.value for row in india.itertuples()):
        raise ValueError("pay for all India differs between the state and national tables")
    return frame


def tidy() -> None:
    current, youth = _current_frame(), _youth_frame()
    monthly = current[current.frequency.eq("monthly")]
    newest = max(zip(monthly.year, monthly.month.map(MONTH_ORDER)))
    if newest != max(zip(youth.year, youth.month_number)):
        raise ValueError("youth unemployment and the headline figures end in different months")
    pay = _pay_frame()
    states = _states_frame(pay)
    current.to_parquet(CURRENT_TIDY, index=False)
    youth.to_parquet(YOUTH_TIDY, index=False)
    pay.to_parquet(PAY_TIDY, index=False)
    states.to_parquet(STATES_TIDY, index=False)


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
    pay_year = int(pd.read_parquet(PAY_TIDY).year.max())
    states_year = int(pd.read_parquet(STATES_TIDY).year.max())
    for series_id, name, updated, frequency, unit, caveats in (
        ("mospi.plfs_youth", "Unemployment among people aged 15-29, by month",
         f"Monthly through {month}", "monthly", "%",
         ["Uses work status in the past seven days, so it is not comparable with yearly rates "
          "based on usual status.",
          "The survey was redesigned in January 2025, and monthly figures start in April 2025."]),
        ("mospi.plfs_yearly_pay", "Average monthly earnings from regular wage or salaried work",
         f"Calendar year {pay_year}", "annual", "₹ a month",
         ["Rupees of each year, not adjusted for price rises.",
          "The survey was redesigned in January 2025, so 2025 onwards is a separate series.",
          "Leaves out casual workers and the self-employed."]),
        ("mospi.plfs_states", "Labour force, unemployment and regular pay in each state, by year",
         f"Calendar year {states_year}", "annual", "%; ₹ a month",
         ["Uses usual work status over a year, so it is not comparable with monthly figures.",
          "Starts in 2025, when the survey was redesigned. Earlier years are a separate series.",
          "Figures for small states come from small samples and move more from year to year."]),
    ):
        catalog.register({
            "series_id": series_id, "name": name,
            "pillar": "economy", "source": "MoSPI PLFS API (eSankhyiki)",
            "source_class": "large-survey", "source_url": API_URL,
            "access_date": access, "last_updated": updated,
            "reporting_lag": "Monthly and annual PLFS releases",
            "coverage": "state" if series_id == "mospi.plfs_states" else "national",
            "revision_policy": "API snapshots are content-hashed; later source revisions require review",
            "evidence_strength": catalog.SOURCE_CLASS_RATINGS["large-survey"],
            "caveats": ["Held as unscored evidence; no registered rule reads this series.", *caveats],
            "unit": unit, "fy_or_cy": "CY", "frequency": frequency, "reconstructed": False,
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
