"""World Bank WDI + WGI: international benchmarking series (docs/SCOPE.md §4)
and Pillar-4 governance indicators (G3).

India + six named peers + the lower-middle-income aggregate (XN), annual,
CY. The API reports its own `lastupdated` vintage, which becomes the
catalog's last_updated field.
"""
from __future__ import annotations

import json
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from .. import catalog

RAW_DIR = catalog.ROOT / "data" / "raw" / "wdi"
TIDY_PATH = catalog.ROOT / "data" / "tidy" / "benchmarks_wdi.parquet"

COUNTRIES = {
    "IND": "India",
    "CHN": "China",
    "IDN": "Indonesia",
    "VNM": "Vietnam",
    "BGD": "Bangladesh",
    "BRA": "Brazil",
    "ZAF": "South Africa",
    "XN": "Lower middle income (average)",
}

# indicator code -> (short name, unit, extra caveats)
INDICATORS = {
    "NY.GDP.MKTP.KD.ZG": ("GDP growth", "% y/y, constant prices", []),
    "FP.CPI.TOTL.ZG": ("CPI inflation", "% y/y", []),
    "SL.UEM.TOTL.ZS": ("Unemployment rate", "% of labour force", [
        "ILO modeled estimate used for cross-country comparability; differs from national PLFS figures.",
    ]),
    "SH.XPD.GHED.GD.ZS": ("Government health expenditure", "% of GDP", [
        "Domestic general government health expenditure only (excludes private/out-of-pocket).",
    ]),
    "SE.XPD.TOTL.GD.ZS": ("Government education expenditure", "% of GDP", [
        "Reporting-year gaps for several countries; latest values can lag 2-3 years.",
    ]),
    "NV.IND.MANF.ZS": ("Manufacturing share of GDP", "% of GDP, value added", []),
    "GC.TAX.TOTL.GD.ZS": ("Tax revenue", "% of GDP", [
        "Central/general government per country's reporting basis; India figure is Centre-only "
        "and understates the combined Centre+states tax take.",
    ]),
    "EN.ATM.PM25.MC.M3": ("PM2.5 air-pollution exposure", "micrograms per cubic metre", [
        "Population-weighted modelled exposure (WHO/IHME inputs), not a reading from any monitoring "
        "station: it estimates what the average person breathes, which is the quantity health "
        "outcomes respond to. It is not comparable with CPCB station or city averages and must "
        "never be presented as one.",
        "India's own CPCB/NCAP station network is the aspirational primary source and is registered "
        "as an open acquisition gap (ncap_station_pm25); it is not substituted here.",
        "Annual to 2023; 2024 not yet published.",
    ]),
    "EG.ELC.RNEW.ZS": ("Renewable electricity output share", "% of total generation", [
        "Proxy for renewable capacity per capita (SCOPE §4); IRENA installed-capacity data is the "
        "aspirational upgrade.",
    ]),
}

ENVIRONMENT_CODES = {"EN.ATM.PM25.MC.M3"}

_WGI_CAVEATS = [
    "WGI now publishes a 0-100 governance score (successor to the percentile rank used in "
    "RUBRICS G3); rank-vs-peer-median comparison unaffected.",
    "Composite of underlying perception sources; annual 90% confidence bounds and source counts "
    "are stored beside each point estimate.",
]

# WGI six dimensions: 0-100 governance score, with lower/upper 90% CI bounds
# and number of underlying sources fetched alongside and pivoted into the same
# tidy rows.
WGI = {
    "GOV_WGI_CC.SC": "WGI: Control of Corruption",
    "GOV_WGI_GE.SC": "WGI: Government Effectiveness",
    "GOV_WGI_PV.SC": "WGI: Political Stability",
    "GOV_WGI_RQ.SC": "WGI: Regulatory Quality",
    "GOV_WGI_RL.SC": "WGI: Rule of Law",
    "GOV_WGI_VA.SC": "WGI: Voice and Accountability",
}
for _code, _name in WGI.items():
    INDICATORS[_code] = (_name, "governance score 0-100", _WGI_CAVEATS)
    for _suffix in ("_LB", "_UB"):
        # bounds fetched but not separately cataloged; folded into the .SC series
        INDICATORS[_code + _suffix] = (_name + f" ({_suffix[1:]})", "governance score 0-100", [])
    _source_code = _code.removesuffix(".SC") + ".SR"
    INDICATORS[_source_code] = (_name + " (number of sources)", "count", [])

API = "https://api.worldbank.org/v2/country/{countries}/indicator/{code}"
DATE_RANGE = "2000:2026"


def _raw_path(code: str) -> Path:
    return RAW_DIR / f"{code}.json"


def _get_with_retry(url: str, params: dict, attempts: int = 4) -> requests.Response:
    """The WB API intermittently returns 400/5xx 'Request Error' pages; retry."""
    last = None
    for i in range(attempts):
        resp = requests.get(url, params=params, timeout=60)
        if resp.ok and resp.text.lstrip().startswith("["):
            return resp
        last = resp
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"WB API failed after {attempts} attempts: {url} -> {last.status_code}")


def fetch() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    countries = ";".join(COUNTRIES)
    for code in INDICATORS:
        url = API.format(countries=countries, code=code)
        resp = _get_with_retry(
            url, {"format": "json", "per_page": "5000", "date": DATE_RANGE}
        )
        payload = resp.json()
        if len(payload) != 2 or not isinstance(payload[1], list):
            raise RuntimeError(f"WDI {code}: unexpected response shape: {str(payload)[:200]}")
        _raw_path(code).write_text(json.dumps(
            {"url": resp.url, "access_date": date.today().isoformat(), "payload": payload},
            indent=1,
        ))


def _load_raw(code: str) -> tuple[dict, list]:
    doc = json.loads(_raw_path(code).read_text())
    meta, rows = doc["payload"]
    return meta, rows


def tidy() -> None:
    frames = []
    for code in INDICATORS:
        _, rows = _load_raw(code)
        df = pd.DataFrame(
            [
                {
                    "iso3": r["countryiso3code"] or r["country"]["id"],
                    "country": COUNTRIES.get(r["countryiso3code"] or r["country"]["id"],
                                             r["country"]["value"]),
                    "year": int(r["date"]),
                    "indicator": code,
                    "value": r["value"],
                }
                for r in rows
                if r["value"] is not None
            ]
        )
        if df.empty:
            raise RuntimeError(f"WDI {code}: no observations parsed — format drift?")
        frames.append(df)
    out = pd.concat(frames, ignore_index=True)
    # Fold WGI confidence bounds and source counts into their parent .SC rows.
    is_ancillary = out["indicator"].str.endswith(("_LB", "_UB", ".SR"))
    ancillary = out[is_ancillary].copy()
    out = out[~is_ancillary].copy()
    for suffix, col in (("_LB", "value_lb"), ("_UB", "value_ub")):
        b = ancillary[ancillary["indicator"].str.endswith(suffix)].copy()
        b["indicator"] = b["indicator"].str.removesuffix(suffix)
        b = b.rename(columns={"value": col})[["iso3", "year", "indicator", col]]
        out = out.merge(b, on=["iso3", "year", "indicator"], how="left")
    sources = ancillary[ancillary["indicator"].str.endswith(".SR")].copy()
    sources["indicator"] = sources["indicator"].str.replace(r"\.SR$", ".SC", regex=True)
    sources = sources.rename(columns={"value": "source_count"})[
        ["iso3", "year", "indicator", "source_count"]]
    out = out.merge(sources, on=["iso3", "year", "indicator"], how="left")
    # Schema assertions: fail loudly on drift.
    assert set(out.columns) == {
        "iso3", "country", "year", "indicator", "value",
        "value_lb", "value_ub", "source_count"}
    assert out["value"].dtype.kind == "f", "values must be float"
    assert out["year"].between(2000, 2026).all()
    missing = {"IND"} - set(out["iso3"])
    assert not missing, f"India missing from tidy output: {missing}"
    TIDY_PATH.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(TIDY_PATH, index=False)


def register() -> None:
    for code, (name, unit, extra_caveats) in INDICATORS.items():
        if code.endswith(("_LB", "_UB", ".SR")):
            continue  # ancillary WGI fields live inside their parent .SC series
        meta, _ = _load_raw(code)
        doc = json.loads(_raw_path(code).read_text())
        is_wgi = code.startswith("GOV_WGI_")
        # Fifth pillar (Environment, Infrastructure and Resilience), authorized
        # 2026-07-21; see docs/SCOPE.md §9.
        is_environment = code in ENVIRONMENT_CODES
        catalog.register({
            "series_id": f"wdi.{code}",
            "name": f"{name} — India + peers + LMIC",
            "pillar": ("governance" if is_wgi else
                       "environment" if is_environment else "benchmark"),
            "source": "World Bank WGI" if is_wgi else "World Bank WDI",
            "source_class": "intl-institution",
            "source_url": doc["url"],
            "access_date": doc["access_date"],
            "last_updated": meta.get("lastupdated", "unknown"),
            "reporting_lag": "1-2 years (annual API refresh)",
            "coverage": "international",
            "revision_policy": "Revised continuously as member countries restate",
            "evidence_strength": catalog.SOURCE_CLASS_RATINGS["intl-institution"],
            "caveats": [
                "Cross-country harmonized series; may differ from Indian national sources.",
                *extra_caveats,
            ],
            "unit": unit,
            "fy_or_cy": "CY",
            "frequency": "annual",
            "reconstructed": False,
        })
