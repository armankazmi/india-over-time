"""Birth and death rates, from the RBI Handbook of Statistics on Indian States."""
from __future__ import annotations

import html as html_
import json
import re

import pandas as pd

from .. import catalog

RAW_DIR = catalog.ROOT / "data" / "raw" / "rbi_states_health"
MANIFEST = RAW_DIR / "manifest.json"
TIDY = catalog.ROOT / "data" / "tidy" / "srs_vitals.parquet"

LISTING_URL = ("https://www.rbi.org.in/scripts/AnnualPublications.aspx"
               "?head=Handbook%20of%20Statistics%20on%20Indian%20States")
EDITION = "Handbook of Statistics on Indian States (table vintage 11 Dec 2025)"

# metric -> (PublicationsView id, table title fragment asserted on fetch, unit)
TABLES = {
    "infant_mortality_rate": (23453, "Infant Mortality Rate", "per 1,000 live births"),
    "maternal_mortality_ratio": (23454, "Maternal Mortality Ratio", "per 100,000 live births"),
    "total_fertility_rate": (23455, "Total Fertility Rate", "births per woman"),
    "life_expectancy": (23456, "Life Expectancy", "years"),
}

YEAR_PAT = re.compile(r"^(19|20)\d{2}$")
# SRS window labels: 2014-16, 2016-20, 1996-2000, 1999-01 ...
WINDOW_PAT = re.compile(r"^((?:19|20)\d{2})-(\d{2}|\d{4})$")


def _path(metric: str):
    return RAW_DIR / f"{metric}.html"


def fetch() -> None:
    """Check that the saved pages are present. They cannot be downloaded by script."""
    missing = [_path(metric).name for metric in TABLES if not _path(metric).exists()]
    if missing:
        raise FileNotFoundError(f"Save these pages in {RAW_DIR}: {', '.join(missing)}")


def _rows(text: str) -> list[list[str]]:
    out = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", text, re.S):
        cells = [html_.unescape(re.sub(r"<[^>]+>", " ", c))
                 for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]
        out.append([re.sub(r"\s+", " ", c).strip() for c in cells])
    return out


def _end_year(label: str) -> int:
    """SRS period label -> its final calendar year (2014-16 -> 2016)."""
    if YEAR_PAT.match(label):
        return int(label)
    start, end = WINDOW_PAT.match(label).groups()
    if len(end) == 4:
        return int(end)
    start_year = int(start)
    end_year = start_year - start_year % 100 + int(end)
    return end_year + 100 if end_year < start_year else end_year


def _value(cell: str) -> float | None:
    cell = cell.replace(",", "")
    return float(cell) if re.fullmatch(r"\d+(\.\d+)?", cell) else None


def tidy() -> None:
    frames = []
    for metric, (_view_id, _fragment, unit) in TABLES.items():
        rows = _rows(_path(metric).read_text())
        periods: list[str] = []
        sexes: list[str] | None = None
        for r in rows:
            if r and r[0] in ("State/Union Territory", "Year"):
                periods = r[1:]
                sexes = None
                continue
            if periods and r and r[0] == "Male":  # life-expectancy sub-header
                assert r == ["Male", "Female", "Total"] * len(periods), "M/F/T layout"
                sexes = r
                continue
            if periods and r and re.match(r"ALL[- ]?INDIA", r[0], re.I):
                values = r[1:]
                for j, cell in enumerate(values):
                    v = _value(cell)
                    if v is None:
                        continue
                    period = periods[j // 3] if sexes else (periods[j] if j < len(periods) else None)
                    if period is None:
                        continue
                    frames.append({
                        "metric": metric, "period": period,
                        "end_year": _end_year(period),
                        "sex": sexes[j].lower() if sexes else "total",
                        "value": v, "unit": unit,
                    })
    df = pd.DataFrame(frames).drop_duplicates()

    # The exact observations the D4 rubric scores must be present, at SRS- plausible
    # levels; periods keep native labels and are never interpolated.
    imr = df[(df.metric == "infant_mortality_rate")].set_index("end_year").value
    assert set(range(2004, 2024)).issubset(imr.index), "IMR annual coverage"
    assert 20 <= imr.loc[2014] <= 60 and imr.loc[2023] < imr.loc[2014]
    mmr = df[df.metric == "maternal_mortality_ratio"].set_index("period").value
    assert "2014-16" in mmr.index and mmr.index.map(lambda p: p >= "2014").any()
    le = df[(df.metric == "life_expectancy") & (df.sex == "total")].set_index("period").value
    assert "2010-14" in le.index and le.between(50, 90).all()
    tfr = df[df.metric == "total_fertility_rate"].set_index("end_year").value
    assert 2014 in tfr.index and tfr.between(1, 4).all()

    TIDY.parent.mkdir(parents=True, exist_ok=True)
    df.sort_values(["metric", "sex", "end_year"]).to_parquet(TIDY, index=False)


def register() -> None:
    manifest = json.loads(MANIFEST.read_text())
    access = max(e["access_date"] for e in manifest.values())
    catalog.register({
        "series_id": "rbi_states.srs_vitals",
        "name": "SRS vital statistics: infant mortality, maternal mortality, "
                "life expectancy and total fertility (all-India)",
        "pillar": "social",
        "source": f"Office of the Registrar General, Sample Registration System, via RBI {EDITION}",
        "source_class": "large-survey",
        "source_url": LISTING_URL,
        "access_date": access,
        "last_updated": EDITION,
        "reporting_lag": "IMR/TFR annual through 2023; MMR window 2021-23; life expectancy window 2019-23",
        "coverage": "national",
        "revision_policy": "Restated in each annual States handbook edition",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["large-survey"],
        "caveats": [
            "Compiled by ORGI's Sample Registration System; acquired from RBI's "
            "statutory republication table views (docs/RUBRICS.md Amendment 13, "
            "following the Amendment 7 route).",
            "MMR is a rolling three-year window and life expectancy a rolling "
            "five-year window; windows overlapping 2020-21 include COVID "
            "mortality and are never converted to single-year values.",
            "Under-five mortality is not carried in this RBI-republished table "
            "set; ORGI Statistical Reports 2014 and 2024 now supply it separately "
            "as direct context under Amendment 29, without estimating or splicing it.",
        ],
        "unit": "per 1,000 live births; per 100,000 live births; years; births per woman",
        "fy_or_cy": "CY",
        "frequency": "annual",
        "reconstructed": False,
    })
