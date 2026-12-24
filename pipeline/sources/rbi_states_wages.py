"""Rural wages, from the RBI Handbook of Statistics on Indian States."""
from __future__ import annotations

import html as html_
import json
import re

import pandas as pd

from .. import catalog

RAW_DIR = catalog.ROOT / "data" / "raw" / "rbi_states_wages"
MANIFEST = RAW_DIR / "manifest.json"
TIDY = catalog.ROOT / "data" / "tidy" / "rural_wages.parquet"

LISTING_URL = ("https://www.rbi.org.in/scripts/AnnualPublications.aspx"
               "?head=Handbook%20of%20Statistics%20on%20Indian%20States")
EDITION = "Handbook of Statistics on Indian States (table vintage 11 Dec 2025)"

# occupation -> (PublicationsView id, table title fragment asserted on fetch)
TABLES = {
    "agricultural": (23562, "General Agricultural Labourers"),
    "non_agricultural": (23564, "Non-Agricultural Labourers"),
}

FY_PAT = re.compile(r"^(19|20)\d{2}-\d{2}$")


def _path(occupation: str):
    return RAW_DIR / f"{occupation}.html"


def fetch() -> None:
    """Check that the saved pages are present. They cannot be downloaded by script."""
    missing = [_path(occupation).name for occupation in TABLES if not _path(occupation).exists()]
    if missing:
        raise FileNotFoundError(f"Save these pages in {RAW_DIR}: {', '.join(missing)}")


def _rows(text: str) -> list[list[str]]:
    out = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", text, re.S):
        cells = [html_.unescape(re.sub(r"<[^>]+>", " ", c))
                 for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]
        out.append([re.sub(r"\s+", " ", c).strip() for c in cells])
    return out


def tidy() -> None:
    frames = []
    for occupation in TABLES:
        rows = _rows(_path(occupation).read_text())
        header = next(r for r in rows if sum(bool(FY_PAT.match(c)) for c in r) >= 3)
        years = {j: int(c[:4]) + 1 for j, c in enumerate(header) if FY_PAT.match(c)}
        started = False
        for r in rows:
            if r == header:
                started = True
                continue
            if not started or not r or not r[0] or r[0].startswith(("Notes", "Source")):
                continue
            for j, fy in years.items():
                if j < len(r):
                    v = r[j].replace(",", "")
                    if re.fullmatch(r"\d+(\.\d+)?", v):
                        frames.append({"occupation": occupation, "state": r[0],
                                       "fy": fy, "wage_rs_per_day": float(v)})
    df = pd.DataFrame(frames)
    # Both occupations must carry the full ALL INDIA FY2015-FY2025 series the E4 rubric
    # scores, at plausible daily-wage levels.
    for occupation in TABLES:
        india = df[(df.occupation == occupation) & (df.state == "ALL INDIA")]
        assert sorted(india.fy) == list(range(2015, 2026)), f"{occupation}: ALL INDIA years"
    assert df.wage_rs_per_day.between(50, 2000).all()
    TIDY.parent.mkdir(parents=True, exist_ok=True)
    df.sort_values(["occupation", "state", "fy"]).to_parquet(TIDY, index=False)


def register() -> None:
    manifest = json.loads(MANIFEST.read_text())
    access = max(e["access_date"] for e in manifest.values())
    catalog.register({
        "series_id": "rbi_states.rural_wages",
        "name": "Average daily wage rates in rural India (men): agricultural and "
                "non-agricultural labourers, FY2015-FY2025",
        "pillar": "economy",
        "source": f"Labour Bureau (Indian Labour Journal) via RBI {EDITION}",
        "source_class": "national-accounts-rbi",
        "source_url": LISTING_URL,
        "access_date": access,
        "last_updated": EDITION,
        "reporting_lag": "Annual handbook table; data through FY2025",
        "coverage": "state",
        "revision_policy": "Restated in each annual States handbook edition",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["national-accounts-rbi"],
        "caveats": [
            "Underlying data are the Labour Bureau's Indian Labour Journal wage "
            "rates (NSSO-collected quotations); acquired from RBI's statutory "
            "republication because the Labour Bureau host is unreachable "
            "(docs/RUBRICS.md Amendment 7).",
            "FY2021 averages omit COVID-lockdown months (April 2020 for the "
            "all-India row; April-May 2020 for states) per RBI's published notes.",
            "Men's wage rates only; the published table set does not carry a "
            "comparable all-India series for women across the window.",
        ],
        "unit": "₹ per day",
        "fy_or_cy": "FY",
        "frequency": "annual",
        "reconstructed": False,
    })
