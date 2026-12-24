"""Employment and education, from the MoSPI labour-force survey API."""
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

API_URL = "https://api.mospi.gov.in/api/plfs/getData"
OPENAPI_URL = "https://api.mospi.gov.in/layout/swagger_user_plfs.yaml"
RAW_DIR = catalog.ROOT / "data" / "raw" / "plfs_api"
MANIFEST = RAW_DIR / "manifest.json"
OLD_TIDY = catalog.ROOT / "data" / "tidy" / "plfs_api_old_design.parquet"
EDUCATION_TIDY = catalog.ROOT / "data" / "tidy" / "plfs_api_education.parquet"
CURRENT_TIDY = catalog.ROOT / "data" / "tidy" / "plfs_api_current.parquet"

OLD_ROUNDS = {
    "2017-18": 2018, "2018-19": 2019, "2019-20": 2020,
    "2020-21": 2021, "2021-22": 2022, "2022-23": 2023,
    "2023-24": 2024,
}

# A source revision must stop the pipeline for review rather than silently move
# E3/E5/E11 or their public data.
EXPECTED_OLD_VALUES = {
    "lfpr_person": {2018: 49.8, 2019: 50.2, 2020: 53.5, 2021: 54.9,
                    2022: 55.2, 2023: 57.9, 2024: 60.1},
    "lfpr_female": {2018: 23.3, 2019: 24.5, 2020: 30.0, 2021: 32.5,
                    2022: 32.8, 2023: 37.0, 2024: 41.7},
    "wpr_person": {2018: 46.8, 2019: 47.3, 2020: 50.9, 2021: 52.6,
                   2022: 52.9, 2023: 56.0, 2024: 58.2},
    "ur_person": {2018: 6.0, 2019: 5.8, 2020: 4.8, 2021: 4.2,
                  2022: 4.1, 2023: 3.2, 2024: 3.2},
    "plfs_regular_wage_share": {
        2018: 22.8, 2019: 23.8, 2020: 22.9, 2021: 21.1,
        2022: 21.5, 2023: 20.9, 2024: 21.7,
    },
}

INDICATORS = {
    1: ("lfpr", "LFPR (Labour Force Participation Rate, in per cent)"),
    2: ("wpr", "WPR (Worker Population Ratio, in per cent)"),
    3: ("unemployment_rate", "UR (Unemployment Rate, in per cent)"),
}

EXPECTED_CURRENT_ANNUAL = {
    ("lfpr", "female"): 40.0, ("lfpr", "male"): 79.1,
    ("lfpr", "person"): 59.3,
    ("wpr", "female"): 38.8, ("wpr", "male"): 76.6,
    ("wpr", "person"): 57.4,
    ("unemployment_rate", "female"): 3.1,
    ("unemployment_rate", "male"): 3.1,
    ("unemployment_rate", "person"): 3.1,
}

MONTH_ORDER = {
    month: index for index, month in enumerate(
        ("January", "February", "March", "April", "May", "June", "July",
         "August", "September", "October", "November", "December"), start=1)
}

EDUCATION = {
    "all": "all",
    "1.not literate": "not_literate",
    "2.literate & upto primary": "literate_up_to_primary",
    "3.middle": "middle",
    "4.secondary": "secondary",
    "5.higher secondary": "higher_secondary",
    "6.diploma/ certificate course": "diploma_certificate",
    "7.graduate": "graduate",
    "8.post graduate & above": "postgraduate_and_above",
    "9.secondary & above": "secondary_and_above",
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
    token = os.getenv("MOSPI_PLFS_API_TOKEN")
    if token:
        session.headers["Authorization"] = token
    return session


def _query_id(kind: str, **parts: object) -> str:
    suffix = "_".join(f"{key}-{value}" for key, value in parts.items())
    return f"{kind}_{suffix}"


def _old_specs() -> list[dict]:
    specs = []
    measures = [
        ("lfpr_person", 1, 3), ("lfpr_female", 1, 2),
        ("wpr_person", 2, 3), ("ur_person", 3, 3),
    ]
    for round_label in OLD_ROUNDS:
        for metric, indicator, gender in measures:
            specs.append({
                "id": _query_id("old", metric=metric, year=round_label),
                "kind": "old_headline", "metric": metric,
                "params": {
                    "indicator_code": indicator, "year": round_label,
                    "state_code": 99, "gender_code": gender, "sector_code": 3,
                    "age_code": 1, "weekly_status_code": 1, "Format": "JSON",
                },
            })
        specs.append({
            "id": _query_id("old", metric="regular_share", year=round_label),
            "kind": "old_regular_share", "metric": "plfs_regular_wage_share",
            "params": {
                "indicator_code": 4, "year": round_label, "state_code": 99,
                "gender_code": 3, "sector_code": 3, "weekly_status_code": 1,
                "broad_status_employment_code": 4, "Format": "JSON",
            },
        })
    return specs


def _current_specs() -> list[dict]:
    specs = []
    for indicator in INDICATORS:
        for gender in (1, 2, 3):
            specs.append({
                "id": _query_id("latest_annual", indicator=indicator, gender=gender),
                "kind": "latest_education", "indicator": indicator,
                "params": {
                    "indicator_code": indicator, "year": 2025,
                    "frequency_code": 1, "state_code": 99,
                    "gender_code": gender, "sector_code": 3, "age_code": 1,
                    "weekly_status_code": 1, "Format": "JSON",
                },
            })
    for year in (2025, 2026):
        for indicator in INDICATORS:
            specs.append({
                "id": _query_id("current_monthly", indicator=indicator, year=year,
                                gender="person"),
                "kind": "current_monthly", "indicator": indicator,
                "params": {
                    "indicator_code": indicator, "year": year,
                    "frequency_code": 3, "state_code": 99,
                    "gender_code": 3, "sector_code": 3, "age_code": 1,
                    "Format": "JSON",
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
    session = _session()
    manifest = {}
    force_refresh = os.getenv("PLFS_API_REFRESH") == "1"
    for spec in _old_specs() + _current_specs():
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


def _all_demographic_dimensions(row: dict) -> bool:
    return (row.get("religion") == "all" and row.get("socialGroup") == "all"
            and row.get("General_Education") == "all")


def _all_worker_dimensions(row: dict) -> bool:
    return (row.get("broad_industry_work") == "all"
            and row.get("enterprise_size") in ("all", None)
            and row.get("enterprise_type") in ("all", None)
            and row.get("industry_section") in ("All", None)
            and row.get("nco_division") in ("all", None)
            and row.get("nic_group") in ("all", None))


def _single(rows: list[dict], predicate, spec_id: str) -> dict:
    matches = [row for row in rows if predicate(row)]
    if len(matches) != 1:
        raise ValueError(f"{spec_id}: expected one canonical row, found {len(matches)}")
    return matches[0]


def _load(spec: dict) -> dict:
    return json.loads(_raw_path(spec).read_text())


def _old_frame() -> pd.DataFrame:
    out = []
    for spec in _old_specs():
        raw = _load(spec)
        row = _single(raw["rows"],
                      _all_demographic_dimensions if spec["kind"] == "old_headline"
                      else _all_worker_dimensions, spec["id"])
        round_label = str(row["year"])
        fy = OLD_ROUNDS[round_label]
        out.append({
            "metric": spec["metric"], "round": round_label, "fy": fy,
            "value": float(row["value"]), "unit": row["unit"],
            "survey_design": "plfs_annual_july_june_2017_2024",
            "source_ref": _raw_path(spec).name,
            "source_url": API_URL, "acquisition_status": "acquired_api",
            "access_date": raw["access_date"], "snapshot_sha256": raw["sha256"],
        })
    frame = pd.DataFrame(out).sort_values(["metric", "fy"]).reset_index(drop=True)
    actual = {metric: group.set_index("fy").value.to_dict()
              for metric, group in frame.groupby("metric")}
    if actual != EXPECTED_OLD_VALUES:
        raise ValueError("PLFS API old-design values moved from the 35-cell migration fixture")
    return frame


def _current_frame() -> pd.DataFrame:
    out = []
    for spec in _current_specs():
        raw = _load(spec)
        if spec["kind"] == "latest_education":
            metric, label = INDICATORS[spec["indicator"]]
            for row in raw["rows"]:
                if row.get("religion") != "all" or row.get("socialGroup") != "all":
                    continue
                if row.get("indicator") != label:
                    raise ValueError(f"{spec['id']}: indicator label changed")
                education = row.get("General_Education")
                if education not in EDUCATION:
                    raise ValueError(f"{spec['id']}: unknown education category {education!r}")
                out.append({
                    "metric": metric, "year": 2025, "frequency": "annual",
                    "month": None, "gender": row["gender"], "sector": row["sector"],
                    "age_band": row["AgeGroup"], "status": row["weekly_status"],
                    "education_level": EDUCATION[education],
                    "value": float(row["value"]), "unit": row["unit"],
                    "survey_design": "plfs_redesign_calendar_2025_onward",
                    "source_ref": _raw_path(spec).name,
                    "source_url": API_URL, "access_date": raw["access_date"],
                    "snapshot_sha256": raw["sha256"],
                })
        elif spec["kind"] == "current_monthly":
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
    frame = pd.DataFrame(out)
    key = ["metric", "year", "frequency", "month", "gender", "sector",
           "age_band", "status", "education_level", "survey_design"]
    conflicts = frame.groupby(key, dropna=False).value.nunique()
    if (conflicts > 1).any():
        raise ValueError("PLFS current API rows contain conflicting duplicate keys")
    # The live endpoint currently repeats March 2026 byte-for-byte.
    frame = frame.drop_duplicates(key)
    frame["month_number"] = frame.month.map(MONTH_ORDER)
    frame = frame.sort_values(
        ["frequency", "year", "metric", "gender", "education_level",
         "month_number"], na_position="last").drop(columns="month_number").reset_index(drop=True)

    annual = frame[(frame.frequency == "annual") & (frame.education_level == "all")]
    actual_annual = annual.set_index(["metric", "gender"]).value.to_dict()
    if actual_annual != EXPECTED_CURRENT_ANNUAL:
        raise ValueError("PLFS redesigned annual values moved from the 2025 fixture")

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


def _education_frame() -> pd.DataFrame:
    """National old-design employment outcomes by educational attainment."""
    out = []
    metric_map = {
        "lfpr_person": "lfpr", "wpr_person": "wpr",
        "ur_person": "unemployment_rate",
    }
    for spec in _old_specs():
        if spec["metric"] not in metric_map:
            continue
        raw = _load(spec)
        for row in raw["rows"]:
            if row.get("religion") != "all" or row.get("socialGroup") != "all":
                continue
            education = row.get("General_Education")
            if education not in EDUCATION:
                raise ValueError(f"{spec['id']}: unknown education category {education!r}")
            round_label = str(row["year"])
            out.append({
                "metric": metric_map[spec["metric"]], "round": round_label,
                "fy": OLD_ROUNDS[round_label], "gender": row["gender"],
                "sector": row["sector"], "age_band": row["AgeGroup"],
                "status": row["weekly_status"],
                "education_level": EDUCATION[education],
                "value": float(row["value"]), "unit": row["unit"],
                "survey_design": "plfs_annual_july_june_2017_2024",
                "source_ref": _raw_path(spec).name, "source_url": API_URL,
                "access_date": raw["access_date"], "snapshot_sha256": raw["sha256"],
            })
    frame = pd.DataFrame(out).sort_values(
        ["fy", "metric", "education_level"]).reset_index(drop=True)
    expected_categories = set(EDUCATION.values())
    if len(frame) != len(OLD_ROUNDS) * len(metric_map) * len(expected_categories):
        raise ValueError(f"PLFS education API panel has {len(frame)} rows, expected 210")
    if set(frame.education_level) != expected_categories:
        raise ValueError("PLFS education API categories changed")
    return frame


def tidy() -> None:
    OLD_TIDY.parent.mkdir(parents=True, exist_ok=True)
    _old_frame().to_parquet(OLD_TIDY, index=False)
    _education_frame().to_parquet(EDUCATION_TIDY, index=False)
    _current_frame().to_parquet(CURRENT_TIDY, index=False)


def register() -> None:
    manifest = json.loads(MANIFEST.read_text())
    access = max(row["access_date"] for row in manifest.values())
    # One-time identifier migration: the series no longer ends in 2025. Do it in the
    # generator so a future pipeline run cannot resurrect the stale id.
    current_catalog = catalog.load()
    current_catalog["series"] = [
        row for row in current_catalog["series"]
        if row["series_id"] != "mospi.plfs_2025"
    ]
    catalog.save(current_catalog)
    catalog.register({
        "series_id": "mospi.plfs_current",
        "name": "PLFS redesigned calendar-year and monthly employment updates",
        "pillar": "economy", "source": "MoSPI PLFS API (eSankhyiki)",
        "source_class": "large-survey", "source_url": API_URL,
        "access_date": access, "last_updated": "Calendar year 2025; monthly through June 2026",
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
        "access_date": access, "last_updated": "PLFS annual survey 2023-24",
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
