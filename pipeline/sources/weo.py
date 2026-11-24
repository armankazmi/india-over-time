"""Fetch IMF WEO benchmarks and projections from DataMapper.

DataMapper does not supply the WEO edition name. Record the retrieval date
and retain the publisher's projection flags.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from .. import catalog
from .wdi import COUNTRIES  # same peer set; LMIC aggregate "XN" absent in IMF data

RAW_DIR = catalog.ROOT / "data" / "raw" / "weo"
TIDY_PATH = catalog.ROOT / "data" / "tidy" / "benchmarks_weo.parquet"

ISO3 = [c for c in COUNTRIES if c != "XN"]

INDICATORS = {
    "NGDP_RPCH": ("Real GDP growth (incl. IMF projections)", "% y/y", []),
    "PCPIPCH": ("CPI inflation, period average (incl. projections)", "% y/y", []),
    "LUR": ("Unemployment rate (national definition)", "% of labour force", [
        "IMF republishes national definitions; not cross-country comparable (use WDI ILO series for that).",
    ]),
    "GGXWDG_NGDP": ("General government gross debt", "% of GDP", [
        "General government = Centre + states; the E2 counter-metric.",
    ]),
    "GGXCNL_NGDP": ("General government net lending/borrowing", "% of GDP", []),
    "BCA_NGDPD": ("Current account balance", "% of GDP", []),
    "rev": ("General government revenue", "% of GDP", [
        "Complements WDI tax-to-GDP (which is Centre-only for India).",
    ]),
}

API = "https://www.imf.org/external/datamapper/api/v1/{code}"


def _raw_path(code: str) -> Path:
    return RAW_DIR / f"{code}.json"


def fetch() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for code in INDICATORS:
        resp = requests.get(API.format(code=code), timeout=60)
        resp.raise_for_status()
        payload = resp.json()
        if "values" not in payload or code not in payload["values"]:
            raise RuntimeError(f"WEO {code}: unexpected response: {str(payload)[:200]}")
        _raw_path(code).write_text(json.dumps(
            {"url": resp.url, "access_date": date.today().isoformat(), "payload": payload},
            indent=1,
        ))


def tidy() -> None:
    current_year = date.today().year
    rows = []
    for code in INDICATORS:
        doc = json.loads(_raw_path(code).read_text())
        series = doc["payload"]["values"][code]
        for iso3 in ISO3:
            for year_str, value in series.get(iso3, {}).items():
                year = int(year_str)
                if 2000 <= year <= current_year + 3 and value is not None:
                    rows.append({
                        "iso3": iso3,
                        "country": COUNTRIES[iso3],
                        "year": year,
                        "indicator": code,
                        "value": float(value),
                        "projection": year >= current_year,  # IMF projection years
                    })
    out = pd.DataFrame(rows)
    assert set(out.columns) == {"iso3", "country", "year", "indicator", "value", "projection"}
    assert not out.empty and "IND" in set(out["iso3"])
    got = set(out["indicator"])
    assert got == set(INDICATORS), f"missing indicators: {set(INDICATORS) - got}"
    TIDY_PATH.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(TIDY_PATH, index=False)


def register() -> None:
    for code, (name, unit, extra_caveats) in INDICATORS.items():
        doc = json.loads(_raw_path(code).read_text())
        catalog.register({
            "series_id": f"weo.{code}",
            "name": f"{name} — India + peers",
            "pillar": "benchmark",
            "source": "IMF WEO (DataMapper)",
            "source_class": "intl-institution",
            "source_url": doc["url"],
            "access_date": doc["access_date"],
            "last_updated": f"as served {doc['access_date']} (edition unspecified by DataMapper)",
            "reporting_lag": "Updated at WEO editions (Apr/Oct) + interim updates",
            "coverage": "international",
            "revision_policy": "Fully restated each WEO edition; projections marked",
            "evidence_strength": catalog.SOURCE_CLASS_RATINGS["intl-institution"],
            "caveats": [
                "Years >= current year are IMF projections (flagged in the 'projection' column).",
                "India values follow the Apr-Mar fiscal year labeled by starting calendar year (IMF convention).",
                *extra_caveats,
            ],
            "unit": unit,
            "fy_or_cy": "CY",
            "frequency": "annual",
            "reconstructed": False,
        })
