"""Monthly GST collections, from the PDF that the GST portal publishes each month."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

import pandas as pd
import pdfplumber
import requests

from .. import catalog

NEWS = "https://www.gst.gov.in/fomessage/newsupdates/"
FILES = "https://tutorial.gst.gov.in/downloads/news/"
RAW_DIR = catalog.ROOT / "data" / "raw" / "gst"
MANIFEST = RAW_DIR / "manifest.json"
TIDY = catalog.ROOT / "data" / "tidy" / "gst_monthly.parquet"
TIDY_STATE = catalog.ROOT / "data" / "tidy" / "gst_state_monthly.parquet"

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
TITLE = re.compile(rf"GST revenue collections for the month of ({'|'.join(MONTHS)}),? (\d{{4}})", re.I)
STATE_ROW = re.compile(r"^([A-Z][A-Za-z .&]+?) ([\d,]+) ([\d,]+) (-?[\d.]+%)$")


def _newest(table: pd.DataFrame) -> tuple[int, int]:
    return max(zip(table.year.astype(int), table.month.astype(int)))


def fetch() -> None:
    """Download the PDF for every month after the newest one held."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers["User-Agent"] = "India-Since-2005 evidence pipeline"
    response = session.get(NEWS, timeout=60)
    response.raise_for_status()
    held = _newest(pd.read_parquet(TIDY))
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    for item in response.json()["data"]:
        title = TITLE.search(item["title"])
        link = re.search(rf'{re.escape(FILES)}[^"<\s]+\.pdf', item["content"])
        if not title or not link:
            continue
        year, month = int(title[2]), MONTHS.index(title[1].title()) + 1
        path = RAW_DIR / f"gstportal_{year}_{month:02d}.pdf"
        if (year, month) <= held or path.exists():
            continue
        pdf = session.get(link[0], timeout=60)
        pdf.raise_for_status()
        if not pdf.content.startswith(b"%PDF"):
            raise ValueError(f"{link[0]} is not a PDF")
        path.write_bytes(pdf.content)
        manifest[path.name] = {"url": link[0], "access_date": date.today().isoformat()}
    MANIFEST.write_text(json.dumps(manifest, indent=1))


def _num(value: str) -> float:
    return float(value.replace(",", "").replace(" ", ""))


def _amounts(text: str, label: str) -> list[float]:
    """Return the figures in the row that starts with a label."""
    for line in text.splitlines():
        if line.startswith(label):
            # The PDF text can split one number in two, as in "2 ,03,521".
            joined = re.sub(r"(?<!\S)(\d{1,2}) (?=[\d,]*,)", r"\1", line[len(label):])
            return [_num(part) for part in joined.split() if re.fullmatch(r"[\d,]{4,}", part)]
    raise ValueError(f"no row called {label!r}")


def _read_pdf(path: Path) -> tuple[dict[str, float], dict[str, float]]:
    """Return the national totals and each state's collections, in crore rupees."""
    with pdfplumber.open(path) as pdf:
        pages = [page.extract_text() or "" for page in pdf.pages]
    year_ago, gross = _amounts(pages[0], "Total Gross GST Revenue")[:2]
    domestic = _amounts(pages[0], "Gross Domestic Revenue")[1]
    net = _amounts(pages[0], "Total Net GST Revenue")[1]

    table = next(page for page in pages if "State-wise growth of GST Revenues" in page)
    table = table[table.index("State-wise growth of GST Revenues"):]
    states = {}
    for line in table.splitlines():
        if row := STATE_ROW.match(line):
            states[row[1]] = _num(row[3])
            if row[1] == "Grand Total":
                break
    # The states are rounded to whole crore, so their sum can be slightly off.
    total = sum(value for name, value in states.items() if name != "Grand Total")
    if states.get("Grand Total") != domestic or abs(total - domestic) > len(states):
        raise ValueError(f"{path.name}: the states do not add up to the national total")
    return {"year_ago": year_ago, "gross": gross, "net": net}, states


def tidy() -> None:
    """Add the downloaded months to those already held. Figures stay as first published."""
    national, states = pd.read_parquet(TIDY), pd.read_parquet(TIDY_STATE)
    held = national.set_index(["year", "month"]).gross_crore
    names = set(states[states.source_ref.eq(states.source_ref.iloc[-1])].state)
    for path in sorted(RAW_DIR.glob("gstportal_*.pdf")):
        year, month = map(int, path.stem.split("_")[1:])
        newest = _newest(national)
        if (year, month) <= newest:
            continue
        if (year, month) != (newest[0] + newest[1] // 12, newest[1] % 12 + 1):
            raise ValueError(f"the month after {newest[0]}-{newest[1]:02d} is missing")
        totals, by_state = _read_pdf(path)
        # The file restates the same month a year earlier. Figures before November 2025
        # included the compensation cess, so they do not match.
        if (year, month) >= (2026, 11):
            before = held[(year - 1, month)]
            if abs(before - totals["year_ago"]) / before > 0.02:
                raise ValueError(f"{path.name}: the year-ago figure differs from the one held")
        if set(by_state) != names:
            raise ValueError(f"{path.name}: states changed: {set(by_state) ^ names}")
        period = {"fy": year + (month >= 4), "year": year, "month": month}
        national = pd.concat([national, pd.DataFrame([{
            **period, "gross_crore": totals["gross"], "net_crore": totals["net"],
            "source_ref": path.stem,
        }])], ignore_index=True)
        states = pd.concat([states, pd.DataFrame([{
            **period, "state": state, "gross_domestic_crore": value, "basis": "ex_cess",
            "source_ref": path.stem,
        } for state, value in sorted(by_state.items())])], ignore_index=True)
    national.to_parquet(TIDY, index=False)
    states.to_parquet(TIDY_STATE, index=False)


def register() -> None:
    files = json.loads(MANIFEST.read_text())
    year, month = _newest(pd.read_parquet(TIDY))
    latest = f"{MONTHS[month - 1]} {year}"
    source = files.get(f"gstportal_{year}_{month:02d}.pdf")
    if source is None:
        return
    access = source["access_date"]
    catalog.register({
        "series_id": "gst.monthly_gross",
        "name": f"Gross GST collections, monthly (August 2017 to {latest}); net of refunds from June 2024",
        "pillar": "economy",
        "source": "Ministry of Finance / CBIC: PIB monthly releases, Lok Sabha answer, GST-portal monthly PDFs",
        "source_class": "admin-mis",
        "source_url": "https://pib.gov.in/Pressreleaseshare.aspx?PRID=1563556",
        "access_date": access,
        "last_updated": f"{latest} (GST portal PDF)",
        "reporting_lag": "~1 day after month end",
        "coverage": "national",
        "revision_policy": "Figures as first published; later releases occasionally restate prior months",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["admin-mis"],
        "caveats": [
            "Gross collections (state-wise figures elsewhere are gross collection, not "
            "settlement); net-of-refund revenue available only from Jun 2024 when the "
            "GST portal PDFs began publishing it.",
            "Series starts Aug 2017: Jul 2017 was the GST transition month with no "
            "comparable monthly figure; Aug 2017 - Mar 2018 from a Lok Sabha written "
            "answer, Apr/May 2020 from the Jun 2020 release (COVID - no standalone "
            "releases), 3 months from GST Council mirrors of vanished PIB pages.",
            "Assembled from ~95 ministry artifacts; portal PDFs' restated year-ago "
            "figures cross-checked against the series (<2% drift tolerated).",
            "Definitional break: compensation cess abolished in the Sep-2025 GST "
            "reform - months from late 2025 are effectively ex-cess while earlier "
            "months include cess; volatility/level comparisons across Sep 2025 must "
            "note this (the reform also cut rates, shifting the level).",
        ],
        "unit": "₹ crore",
        "fy_or_cy": "FY",
        "frequency": "monthly",
        "reconstructed": True,
    })
    catalog.register({
        "series_id": "gst.state_monthly_gross",
        "name": "State-wise gross domestic GST collections, monthly (July 2024 to October 2025; "
                f"ex-cess basis May to {latest})",
        "pillar": "economy",
        "source": "GST portal monthly 'Gross and Net Collections' PDFs (tutorial.gst.gov.in)",
        "source_class": "admin-mis",
        "source_url": source["url"],
        "access_date": access,
        "last_updated": f"{latest} (GST portal PDF)",
        "reporting_lag": "~1 day after month end",
        "coverage": "state",
        "revision_policy": "Year-ago month restated in each edition; cross-checked on ingest",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["admin-mis"],
        "caveats": [
            "Domestic collections only - excludes GST on import of goods, so state "
            "values do not sum to the national gross series.",
            "Publication gap: the Nov 2025 - Apr 2026 editions replaced the gross "
            "state table with SGST-settlement views; the panel resumes May 2026 on "
            "an ex-cess basis (compensation cess abolished Sep 2025) and the two "
            "bases are not comparable across that break.",
            "Values as first published in each month's own edition.",
        ],
        "unit": "₹ crore",
        "fy_or_cy": "FY",
        "frequency": "monthly",
        "reconstructed": False,
    })
