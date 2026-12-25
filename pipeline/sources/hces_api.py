"""Household spending and inequality from the MoSPI API.

Covers the 2022-23 and 2023-24 rounds. Do not join them to 2011-12, which used a
different survey design.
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


API = "https://api.mospi.gov.in/api/hces/getHcesRecords"
LIBRARY_URL = "https://github.com/nso-india/mospi-esankhyiki"
RAW_DIR = catalog.ROOT / "data" / "raw" / "hces_api"
MANIFEST = RAW_DIR / "manifest.json"
TIDY = catalog.ROOT / "data" / "tidy" / "hces_api.parquet"
STATES_TIDY = catalog.ROOT / "data" / "tidy" / "hces_api_states.parquet"

MPCE = "Average monthly per capita consumption expenditure (MPCE)"
GINI = "Gini Coefficient for Per Capita Consumption Expenditure"


def _specs() -> list[dict]:
    return [
        {"id": "mpce", "metric": "mpce", "indicator": MPCE},
        {"id": "gini", "metric": "gini", "indicator": GINI},
    ]


STATES_SPEC = {"id": "mpce_states", "metric": "mpce", "indicator": MPCE, "every_state": True}
STATES_AND_INDIA = 37


def _params(spec: dict) -> dict:
    params = {"indicator_code": spec["indicator"], "limit": 100, "Format": "JSON"}
    return params if spec.get("every_state") else {**params, "state_code": 99}


def _raw_path(spec: dict) -> Path:
    return RAW_DIR / f"hces_{spec['id']}.json"


def _fetch_one(session: requests.Session, spec: dict) -> dict:
    params = _params(spec)
    rows: list[dict] = []
    page = 1
    total_pages = total_records = None
    while True:
        response = session.get(API, params={**params, "page": page}, timeout=120)
        response.raise_for_status()
        payload = response.json()
        if payload.get("statusCode") is not True:
            raise RuntimeError(f"MoSPI HCES API rejected {spec['id']} on page {page}")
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
            f"HCES {spec['id']}: fetched {len(rows)} rows but API reports {total_records}")
    canonical = json.dumps(rows, sort_keys=True, ensure_ascii=False,
                           separators=(",", ":")).encode()
    return {
        "url": API, "params": params,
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
    for spec in (*_specs(), STATES_SPEC):
        path = _raw_path(spec)
        expected = _params(spec)
        stale = path.exists() and (
            json.loads(path.read_text()).get("params") != expected
            or json.loads(path.read_text()).get("url") != API)
        if refresh or not path.exists() or stale:
            path.write_text(json.dumps(_fetch_one(session, spec), indent=2,
                                       ensure_ascii=False) + "\n")
        raw = json.loads(path.read_text())
        manifest[path.name] = {
            key: raw[key] for key in
            ("url", "params", "access_date", "page_count", "row_count", "sha256")
        }
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")


def _frame() -> pd.DataFrame:
    rows = []
    for spec in _specs():
        raw = json.loads(_raw_path(spec).read_text())
        if raw["row_count"] != 8:
            raise ValueError(f"HCES {spec['id']} expected 8 All-India rows")
        for row in raw["rows"]:
            if row.get("indicator") != spec["indicator"]:
                raise ValueError(f"HCES {spec['id']} indicator filter drifted")
            if row.get("state") != "All India":
                raise ValueError(f"HCES {spec['id']} contains a non-national row")
            rows.append({
                "metric": spec["metric"], "year": row["year"],
                "state": row["state"], "sector": row["sector"],
                "imputation_type": row["imputation_type"],
                "value": float(row["value"]),
                "unit": "₹ per person per month" if spec["metric"] == "mpce"
                        else "Gini coefficient",
                "source_ref": _raw_path(spec).name, "source_url": API,
                "access_date": raw["access_date"],
                "snapshot_sha256": raw["sha256"],
            })
    frame = pd.DataFrame(rows)
    key = ["metric", "year", "state", "sector", "imputation_type"]
    conflicts = frame.groupby(key, dropna=False).value.nunique()
    if (conflicts > 1).any():
        raise ValueError("HCES API contains conflicting duplicate observation keys")
    frame = frame.drop_duplicates(key).sort_values(key).reset_index(drop=True)
    if set(frame.year) != {"2022-23", "2023-24"}:
        raise ValueError("HCES API survey-round coverage changed")
    if set(frame.sector) != {"Rural", "Urban"}:
        raise ValueError("HCES API sector coverage changed")
    if set(frame.imputation_type) != {"With Imputation", "Without Imputation"}:
        raise ValueError("HCES API imputation labels changed")

    indexed = frame.set_index(["metric", "year", "sector", "imputation_type"]).value
    expected = {
        ("gini", "2022-23", "Rural", "Without Imputation"): .266,
        ("gini", "2022-23", "Urban", "Without Imputation"): .314,
        ("gini", "2023-24", "Rural", "Without Imputation"): .237,
        ("gini", "2023-24", "Urban", "Without Imputation"): .284,
        ("mpce", "2022-23", "Rural", "With Imputation"): 3860,
        ("mpce", "2022-23", "Urban", "With Imputation"): 6521,
        ("mpce", "2023-24", "Rural", "With Imputation"): 4247,
        ("mpce", "2023-24", "Urban", "With Imputation"): 7078,
        ("mpce", "2023-24", "Rural", "Without Imputation"): 4122,
        ("mpce", "2023-24", "Urban", "Without Imputation"): 6996,
    }
    for observation, value in expected.items():
        if indexed.loc[observation] != value:
            raise ValueError(f"HCES fixed-value check failed for {observation}")
    return frame


def _states_frame(national: pd.DataFrame) -> pd.DataFrame:
    raw = json.loads(_raw_path(STATES_SPEC).read_text())
    table = pd.DataFrame(raw["rows"])
    if set(table.indicator) != {MPCE}:
        raise ValueError("HCES state indicator filter drifted")
    key = ["year", "state", "sector", "imputation_type"]
    frame = table.assign(
        value=table.value.astype(float), unit="₹ per person per month",
        source_ref=_raw_path(STATES_SPEC).name, source_url=API,
        access_date=raw["access_date"], snapshot_sha256=raw["sha256"],
    ).drop_duplicates([*key, "value"]).sort_values(key).reset_index(drop=True)
    if frame.duplicated(key).any():
        raise ValueError("HCES state rows disagree for the same state")
    if not frame.groupby(["year", "sector", "imputation_type"]).state.nunique().eq(STATES_AND_INDIA).all():
        raise ValueError("HCES state rows do not cover every state")
    india = frame[frame.state.eq("All India")].set_index(["year", "sector", "imputation_type"]).value
    expected = national[national.metric.eq("mpce")].set_index(["year", "sector", "imputation_type"]).value
    if not india.sort_index().equals(expected.sort_index()):
        raise ValueError("spending for all India differs between the state and national tables")
    return frame[[*key, "value", "unit", "source_ref", "source_url", "access_date", "snapshot_sha256"]]


def tidy() -> None:
    TIDY.parent.mkdir(parents=True, exist_ok=True)
    national = _frame()
    states = _states_frame(national)
    national.to_parquet(TIDY, index=False)
    states.to_parquet(STATES_TIDY, index=False)


def register() -> None:
    manifest = json.loads(MANIFEST.read_text())
    access = max(row["access_date"] for row in manifest.values())
    shared_caveats = [
        "HCES 2022-23 and 2023-24 use the current survey design and are not joined to CES 2011-12; no decade-long consumption growth or inequality trend is inferred.",
        "Rural and urban estimates are publisher-defined sectors and are retained separately; no synthetic combined national value is calculated.",
        "With-imputation estimates add assigned values for specified items received free through social-welfare programmes; free health and education services are not imputed.",
    ]
    catalog.register({
        "series_id": "mospi.hces_inequality",
        "name": "HCES consumption inequality",
        "pillar": "social", "source": "MoSPI HCES API (eSankhyiki)",
        "source_class": "large-survey", "source_url": API,
        "access_date": access, "last_updated": "HCES 2023-24",
        "reporting_lag": "Annual publication for the current survey round",
        "coverage": "national", "revision_policy": "Publication-specific; API snapshots are content-hashed",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["large-survey"],
        "caveats": [
            "API-primary migration parity-checked against the four without-imputation Gini values previously transcribed from the HCES fact sheet.",
            *shared_caveats,
            "No updated official poverty line, consumption-poverty headcount, income inequality or wealth inequality is inferred.",
        ],
        "unit": "Gini coefficient", "fy_or_cy": "FY",
        "frequency": "annual", "reconstructed": False,
    })
    catalog.register({
        "series_id": "mospi.hces_mpce",
        "name": "HCES average monthly per-capita consumption expenditure",
        "pillar": "economy", "source": "MoSPI HCES API (eSankhyiki)",
        "source_class": "large-survey", "source_url": API,
        "access_date": access, "last_updated": "HCES 2023-24",
        "reporting_lag": "Annual publication for the current survey round",
        "coverage": "national", "revision_policy": "Publication-specific; API snapshots are content-hashed",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["large-survey"],
        "caveats": [
            "Held as current household-resources context; no registered rule reads this series.",
            *shared_caveats,
            "MPCE is nominal rupees per person per month over an annual survey round; it is not a monthly time series and is not household income.",
        ],
        "unit": "₹ per person per month", "fy_or_cy": "FY",
        "frequency": "annual", "reconstructed": False,
    })
    catalog.register({
        "series_id": "mospi.hces_states",
        "name": "Average monthly spending per person in each state, villages and towns",
        "pillar": "economy", "source": "MoSPI HCES API (eSankhyiki)",
        "source_class": "large-survey", "source_url": API,
        "access_date": access, "last_updated": "HCES 2023-24",
        "reporting_lag": "Annual publication for the current survey round",
        "coverage": "state", "revision_policy": "Publication-specific; API snapshots are content-hashed",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["large-survey"],
        "caveats": [
            "Held as unscored evidence; no registered rule reads this series.",
            *shared_caveats,
            "Rupees of the survey year, not adjusted for differences in prices between states.",
        ],
        "unit": "₹ per person per month", "fy_or_cy": "FY",
        "frequency": "annual", "reconstructed": False,
    })
