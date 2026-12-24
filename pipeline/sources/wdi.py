"""World Bank development indicators. wgi.py uses the same code for governance.

Covers India, six peers and the lower-middle-income average (XN), by calendar year.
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

# code: (name, unit, extra caveats)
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

DEVELOPMENT = tuple(INDICATORS)
ENVIRONMENT_CODES = {"EN.ATM.PM25.MC.M3"}

_WGI_CAVEATS = [
    "WGI now publishes a 0-100 governance score (successor to the percentile rank used in "
    "RUBRICS G3); rank-vs-peer-median comparison unaffected.",
    "Composite of underlying perception sources; annual 90% confidence bounds and source counts "
    "are stored beside each point estimate.",
]

# Governance scores from 0 to 100, with 90% confidence bounds and source counts.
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
        # Stored with the .SC series, not catalogued separately.
        INDICATORS[_code + _suffix] = (_name + f" ({_suffix[1:]})", "governance score 0-100", [])
    _source_code = _code.removesuffix(".SC") + ".SR"
    INDICATORS[_source_code] = (_name + " (number of sources)", "count", [])

API = "https://api.worldbank.org/v2/country/{countries}/indicator/{code}"
DATE_RANGE = f"2000:{date.today().year}"


def _raw_path(code: str) -> Path:
    return RAW_DIR / f"{code}.json"


def _get_with_retry(url: str, params: dict, attempts: int = 4) -> requests.Response:
    """Fetch a URL, retrying because the API sometimes returns errors."""
    last = None
    for i in range(attempts):
        resp = requests.get(url, params=params, timeout=60)
        if resp.ok and resp.text.lstrip().startswith("["):
            return resp
        last = resp
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"WB API failed after {attempts} attempts: {url} -> {last.status_code}")


def fetch(codes: tuple[str, ...] = DEVELOPMENT) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    countries = ";".join(COUNTRIES)
    for code in codes:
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


def tidy(codes: tuple[str, ...] = DEVELOPMENT) -> None:
    """Replace the rows for these indicators and keep the others."""
    frames = []
    for code in codes:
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
    # Add the bounds and source counts to the .SC rows.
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
    out = out.astype({"value_lb": float, "value_ub": float, "source_count": float})
    held = pd.read_parquet(TIDY_PATH)
    out = pd.concat([held[~held.indicator.isin(out.indicator)], out], ignore_index=True)
    out = out.sort_values("indicator", key=lambda names: names.map(list(INDICATORS).index),
                          kind="stable", ignore_index=True)
    # Stop if the format has changed.
    assert set(out.columns) == {
        "iso3", "country", "year", "indicator", "value",
        "value_lb", "value_ub", "source_count"}
    assert out["value"].dtype.kind == "f", "values must be float"
    assert out["year"].between(2000, date.today().year).all()
    missing = {"IND"} - set(out["iso3"])
    assert not missing, f"India missing from tidy output: {missing}"
    out.to_parquet(TIDY_PATH, index=False)


def register(codes: tuple[str, ...] = DEVELOPMENT) -> None:
    for code in codes:
        name, unit, extra_caveats = INDICATORS[code]
        if code.endswith(("_LB", "_UB", ".SR")):
            continue  # stored with the .SC series
        meta, _ = _load_raw(code)
        doc = json.loads(_raw_path(code).read_text())
        is_wgi = code.startswith("GOV_WGI_")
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
