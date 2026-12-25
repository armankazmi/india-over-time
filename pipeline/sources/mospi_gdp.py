"""GDP growth by year and by quarter, from the MoSPI national accounts API."""
from __future__ import annotations

import hashlib
import json
from datetime import date

import pandas as pd

from .. import catalog
from ._mospi import open_session, refreshing

API_URL = "https://api.mospi.gov.in/api/nas/getNASData"
PAGE_URL = "https://esankhyiki.mospi.gov.in/macroindicators?product=nas"
RAW_DIR = catalog.ROOT / "data" / "raw" / "mospi_gdp"
YEARLY = catalog.ROOT / "data" / "tidy" / "gdp_2022_23_base.parquet"
OVERLAP = catalog.ROOT / "data" / "tidy" / "gdp_base_overlap.parquet"
QUARTERLY = catalog.ROOT / "data" / "tidy" / "gdp_quarterly_growth.parquet"

OLD_BASE, NEW_BASE = "2011-12", "2022-23"
FIRST_YEAR = 2023
OVERLAP_YEARS = [2024, 2025]
QUERIES = {
    "yearly_level": (5, "Annually", "Gross Domestic Product"),
    "yearly_growth": (22, "Annually", "GDP Growth Rate"),
    "quarterly_growth": (22, "Quarterly", "GDP Growth Rate"),
}
# Oldest to newest. The API keeps earlier estimates of a year beside the current one.
STAGES = {
    "Provisional Estimates": "provisional",
    "First Revised Estimates": "first_revised",
    "Second Revised Estimates": "second_revised",
    "Third Revised Estimates": "third_revised",
    "Additional Revision": "additional_revised",
    "Final Estimates": "final",
}
# Made before the year is over, so they are forecasts.
ADVANCE = {"First Advance Estimates", "Second Advance Estimates"}


def _download(session, indicator: int, frequency: str) -> list[dict]:
    rows, page = [], 1
    while True:
        response = session.get(API_URL, timeout=120, params={
            "series": "Current", "frequency_code": frequency, "indicator_code": indicator,
            "limit": 200, "page": page, "Format": "JSON",
        })
        response.raise_for_status()
        payload = response.json()
        if payload.get("statusCode") is not True or not payload.get("data"):
            raise RuntimeError(f"national accounts API returned no data for indicator {indicator}")
        rows += payload["data"]
        if page >= payload["meta_data"]["totalPages"]:
            break
        page += 1
    if len(rows) != payload["meta_data"]["totalRecords"]:
        raise ValueError(f"national accounts API returned {len(rows)} rows for indicator {indicator}")
    return rows


def fetch() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    session = open_session()
    for name, (indicator, frequency, _label) in QUERIES.items():
        path = RAW_DIR / f"{name}.json"
        if refreshing() or not path.exists():
            rows = _download(session, indicator, frequency)
            path.write_text(json.dumps(
                {"access_date": date.today().isoformat(), "rows": rows}, ensure_ascii=False, indent=1))


def _load(name: str) -> tuple[pd.DataFrame, dict]:
    raw = json.loads((RAW_DIR / f"{name}.json").read_text())
    table = pd.DataFrame(raw["rows"])
    label = QUERIES[name][2]
    if set(table.indicator) != {label}:
        raise ValueError(f"{name}: expected only {label!r}")
    digest = hashlib.sha256(json.dumps(raw["rows"], sort_keys=True).encode()).hexdigest()
    return table, {
        "source_url": API_URL, "access_date": raw["access_date"], "snapshot_sha256": digest,
    }


def _fiscal_year(year: pd.Series) -> pd.Series:
    return year.str[:4].astype(int) + 1


def newest_estimates(table: pd.DataFrame) -> pd.DataFrame:
    """Keep the newest estimate of each year and leave out years that are not over."""
    table = table[~table.revision.isin(ADVANCE)]
    if unknown := set(table.revision) - set(STAGES):
        raise ValueError(f"unknown GDP estimates: {sorted(map(str, unknown))}")
    order = table.revision.map(list(STAGES).index)
    table = table.assign(fy=_fiscal_year(table.year), order=order).sort_values(["fy", "order"])
    return table.drop_duplicates(["base_year", "fy"], keep="last").reset_index(drop=True)


def _yearly() -> tuple[pd.DataFrame, pd.DataFrame]:
    levels, source = _load("yearly_level")
    rates, _ = _load("yearly_growth")
    levels, rates = newest_estimates(levels), newest_estimates(rates)
    growth = rates.set_index(["base_year", "fy"]).constant_price.dropna().astype(float)

    table = levels[levels.base_year.eq(NEW_BASE)]
    table = pd.DataFrame({
        "fy": table.fy.to_numpy(),
        "value": table.constant_price.astype("int64").to_numpy(),
        "growth_pct": growth[NEW_BASE].reindex(table.fy).to_numpy(),
        "base_year": NEW_BASE,
        "estimate_stage": table.revision.map(STAGES).to_numpy(),
        **source,
    })
    if table.fy.tolist() != list(range(FIRST_YEAR, FIRST_YEAR + len(table))):
        raise ValueError(f"GDP years are not continuous: {table.fy.tolist()}")
    calculated = table.value.pct_change() * 100
    if not ((calculated - table.growth_pct).abs().iloc[1:] < 0.06).all():
        raise ValueError("GDP growth rates do not follow from the GDP levels")

    old, new = (growth[base].loc[OVERLAP_YEARS] for base in (OLD_BASE, NEW_BASE))
    overlap = pd.DataFrame({
        "fy": OVERLAP_YEARS,
        "old_base_growth_pct": old.to_numpy(),
        "new_base_growth_pct": new.to_numpy(),
        "revision_pp": (new - old).round(1).to_numpy(),
        **source,
    })
    return table, overlap


def _quarterly() -> pd.DataFrame:
    table, source = _load("quarterly_growth")
    table = table[table.constant_price.notna()]
    table = pd.DataFrame({
        "period": table.year + ":" + table.quarter,
        "base_year": table.base_year,
        "growth_pct": table.constant_price.astype(float),
    }).sort_values(["base_year", "period"], ignore_index=True)
    if table.duplicated(["base_year", "period"]).any():
        raise ValueError("the same quarter was returned twice")
    for base, rows in table.groupby("base_year"):
        quarters = [int(period[:4]) * 4 + int(period[-1]) for period in rows.period]
        if quarters != list(range(quarters[0], quarters[0] + len(quarters))):
            raise ValueError(f"a quarter is missing on the {base} base")
    return table.assign(**source)


def tidy() -> None:
    yearly, overlap = _yearly()
    yearly.to_parquet(YEARLY, index=False)
    overlap.to_parquet(OVERLAP, index=False)
    _quarterly().to_parquet(QUARTERLY, index=False)


def register() -> None:
    yearly, quarterly = pd.read_parquet(YEARLY), pd.read_parquet(QUARTERLY)
    last = yearly.iloc[-1]
    newest = quarterly[quarterly.base_year.eq(NEW_BASE)].period.max()
    updated = (f"FY{last.fy} {last.estimate_stage.replace('_', ' ')} estimate; "
               f"quarters through {newest.replace(':', ' ')}")
    advance = "Advance estimates are left out, because they are made before the year is over."
    for series_id, name, frequency, unit, caveats in (
        ("mospi_nas.gdp_2022_23_base",
         f"Real GDP, constant 2022-23 prices (FY{FIRST_YEAR}-FY{last.fy})", "annual", "₹ crore / % y/y",
         ["Levels begin at FY2023, until the ministry publishes a longer series on this base.",
          "Constant-price levels must not be joined to the 2011-12-base level series.", advance]),
        ("mospi_nas.gdp_base_overlap",
         "Old/new GDP growth-rate overlap for the 2022-23 base revision", "annual", "% y/y",
         ["Covers only FY2024 and FY2025, the complete years published on both bases.",
          "The new-base rates follow the ministry's later revisions."]),
        ("mospi_nas.gdp_quarterly_growth",
         "Real GDP growth by quarter, from the same quarter a year earlier", "quarterly", "% y/y",
         ["The 2011-12-base and 2022-23-base rates are separate series and are never joined.",
          "Recent quarters are revised several times."]),
    ):
        catalog.register({
            "series_id": series_id,
            "name": name,
            "pillar": "economy",
            "source": "MoSPI National Accounts Statistics API (eSankhyiki)",
            "source_class": "national-accounts-rbi",
            "source_url": PAGE_URL,
            "access_date": yearly.access_date.max(),
            "last_updated": updated,
            "reporting_lag": "About two months after the quarter or year ends",
            "coverage": "national",
            "revision_policy": "Quarterly and annual estimates are revised in later releases",
            "evidence_strength": catalog.SOURCE_CLASS_RATINGS["national-accounts-rbi"],
            "caveats": caveats,
            "unit": unit,
            "fy_or_cy": "FY",
            "frequency": frequency,
            "reconstructed": False,
        })
