"""Consumer prices on the 2012 base, from the MoSPI API."""
from __future__ import annotations

import json
import ssl
from datetime import date
from pathlib import Path

import pandas as pd
import requests
from requests.adapters import HTTPAdapter

from .. import catalog


class _LegacyTLSAdapter(HTTPAdapter):
    """api.mospi.gov.in requires legacy TLS renegotiation (OpenSSL 3 blocks it)."""

    def init_poolmanager(self, *args, **kwargs):
        ctx = ssl.create_default_context()
        ctx.options |= getattr(ssl, "OP_LEGACY_SERVER_CONNECT", 0x4)
        kwargs["ssl_context"] = ctx
        return super().init_poolmanager(*args, **kwargs)


def _session() -> requests.Session:
    s = requests.Session()
    s.mount("https://", _LegacyTLSAdapter())
    s.headers["User-Agent"] = "India-Since-2005 evidence pipeline"
    return s

RAW_DIR = catalog.ROOT / "data" / "raw" / "mospi_cpi"
TIDY_PATH = catalog.ROOT / "data" / "tidy" / "mospi_cpi_monthly.parquet"

API = "https://api.mospi.gov.in/api/cpi/getCPIIndex"
YEARS = range(2013, date.today().year + 1)
MONTH_NUM = {m: i + 1 for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June",
     "July", "August", "September", "October", "November", "December"])}


def _raw_path(year: int) -> Path:
    return RAW_DIR / f"cpi_{year}.json"


def fetch() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    current = date.today().year
    sess = _session()
    for year in YEARS:
        out = _raw_path(year)
        if out.exists() and year < current:  # closed years are stable
            continue
        rows, page = [], 1
        while True:
            resp = sess.get(API, params={"format": "json", "year": year,
                                         "limit": 20000, "page": page},
                            timeout=180)
            resp.raise_for_status()
            payload = resp.json()
            rows.extend(payload["data"])
            total_pages = payload.get("meta_data", {}).get("totalPages", 1)
            if page >= total_pages:
                break
            page += 1
        out.write_text(json.dumps(
            {"url": API, "year": year, "access_date": date.today().isoformat(),
             "rows": rows}))


def tidy() -> None:
    frames = []
    for year in YEARS:
        doc = json.loads(_raw_path(year).read_text())
        df = pd.DataFrame(doc["rows"])
        if df.empty:
            continue
        frames.append(df)
    raw = pd.concat(frames, ignore_index=True)
    out = pd.DataFrame({
        "year": raw["year"].astype(int),
        "month": raw["month"].map(MONTH_NUM),
        "state": raw["state"],
        "sector": raw["sector"],
        "group": raw["group"],
        "subgroup": raw["subgroup"],
        "base_year": raw["baseyear"],
        "index": pd.to_numeric(raw["index"], errors="coerce"),
        "inflation_yoy": pd.to_numeric(raw["inflation"], errors="coerce"),
        "status": raw["status"],  # P=provisional, F=final
    }).dropna(subset=["month"])
    out = out.dropna(subset=["index", "inflation_yoy"], how="all")
    # Early-2013 months appear twice on the 2012 base (with/without the ministry's
    # linked y/y figure): prefer the row with inflation populated.
    key = ["year", "month", "state", "sector", "group", "subgroup", "base_year"]
    out = (out.sort_values("inflation_yoy", na_position="last")
              .drop_duplicates(key, keep="first"))
    # Schema/coverage assertions:
    assert set(out.columns) >= {"year", "month", "state", "sector", "group", "index"}
    headline = out[(out.state == "All India") & (out.sector == "Combined")
                   & (out.group.str.contains("General", case=False, na=False))]
    assert headline.year.min() <= 2014, "headline CPI-C should start by 2014"
    assert headline.year.max() >= date.today().year - 1, "headline CPI-C not current"
    TIDY_PATH.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(TIDY_PATH, index=False)


def register() -> None:
    access = max(json.loads(_raw_path(y).read_text())["access_date"] for y in YEARS)
    catalog.register({
        "series_id": "mospi.cpi_monthly",
        "name": "CPI monthly (base 2012=100), all-India + state-wise, with y/y inflation",
        "pillar": "economy",
        "source": "MOSPI CPI API (eSankhyiki)",
        "source_class": "national-accounts-rbi",
        "source_url": API,
        "access_date": access,
        "last_updated": "December 2025 (final month of the 2012 base)",
        "reporting_lag": "~2 weeks (monthly release, 12th of following month)",
        "coverage": "state",
        "revision_policy": "Provisional (P) revised to Final (F) next month",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["national-accounts-rbi"],
        "caveats": [
            "Undocumented public API; server-side filters ignored, filtered client-side.",
            "Base 2012=100 series starts Jan 2013; no comparable earlier CPI-C.",
            "Ministry's own y/y inflation figures retained rather than recomputed.",
            "This base is closed. The API's last month on it is December 2025 and every "
            "2026 query returns no rows, because MOSPI moved the index to a 2024 base. "
            "FY2024-25 is therefore the last complete financial year compiled on this "
            "basket.",
            "MOSPI does publish a linked back series on the new base (2013-2024, "
            "all-India general index only, linking factor 0.5267 for Combined, released "
            "12 February 2026). That is this series rescaled, not the 2024 basket priced "
            "backwards, and it is held with the new-base table as mospi.cpi_2024_full "
            "rather than appended here.",
            "The base-2024 successor is held separately as mospi.cpi_2024_full and "
            "mospi.cpi_2024_current; neither compiled series is spliced into this one.",
        ],
        "unit": "index (2012=100) / % y/y",
        "fy_or_cy": "CY",
        "frequency": "monthly",
        "reconstructed": False,
    })
