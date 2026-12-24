"""National Family Health Survey, rounds 3 to 6.

Rounds 4 and 5 come from the MoSPI API, and the others from published reports.
"""
from __future__ import annotations

import html
import hashlib
import json
import re
import ssl
from datetime import date
from pathlib import Path

import pandas as pd
import pdfplumber
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .. import catalog

RAW_DIR = catalog.ROOT / "data" / "raw" / "nfhs"
MANIFEST = RAW_DIR / "manifest.json"
NFHS6_PDF = RAW_DIR / "nfhs6_fact_sheets.pdf"
ACCESS_TIDY = catalog.ROOT / "data" / "tidy" / "nfhs_access.parquet"
NUTRITION_TIDY = catalog.ROOT / "data" / "tidy" / "nfhs_nutrition.parquet"
CLAIMS_TIDY = catalog.ROOT / "data" / "tidy" / "household_access_claims.parquet"
HEALTH_TIDY = catalog.ROOT / "data" / "tidy" / "nfhs_health.parquet"
INDICATORS_TIDY = catalog.ROOT / "data" / "tidy" / "nfhs_indicators.parquet"
GOVERNMENT_USE_TIDY = (
    catalog.ROOT / "data" / "tidy" / "nfhs_government_facility_use.parquet"
)

API_URL = "https://api.mospi.gov.in/api/nfhs/getNfhsRecords"
NFHS6_URL = (
    "https://www.nfhsiips.in/nfhsuser/assets/National%20Family%20Health%20Survey%20"
    "%28NFHS-6%29%202023-2024%20Fact%20Sheets.pdf"
)
NFHS3_URL = "https://dhsprogram.com/pubs/pdf/frind3/frind3-vol1andvol2.pdf"
NFHS4_URL = "https://dhsprogram.com/pubs/pdf/FR339/FR339.pdf"
NFHS5_URL = "https://dhsprogram.com/pubs/pdf/FR375/FR375.pdf"

# The detailed national table is not part of the API/key-indicator layer, so all three
# final reports are fixed here by hash, page count and table-bearing page.
FACILITY_USE_REPORTS = {
    3: {
        "filename": "nfhs3_final_report.pdf", "url": NFHS3_URL,
        "sha256": "c1fb9db3227ef6dea264bd5babdbbd9fabcb5a80c640bfdfb12c9d070d3a270f",
        "pages": 765, "page0": 486, "table": "Table 13.13",
    },
    4: {
        "filename": "nfhs4_final_report.pdf", "url": NFHS4_URL,
        "sha256": "ae829501207767caf54c935f696bb4a39c4ee763f2261d2c1a87ded89cc1e19d",
        "pages": 671, "page0": 408, "table": "Table 11.17",
    },
    5: {
        "filename": "nfhs5_final_report.pdf", "url": NFHS5_URL,
        "sha256": "ce1fa5e3c93e5f0019583688e0431c9ec1c2c028b624a4dd76f07c5f5e81128a",
        "pages": 715, "page0": 513, "table": "Table 11.17",
    },
}

SCHEME_SOURCES = {
    "saubhagya": "https://www.pib.gov.in/Pressreleaseshare.aspx?PRID=1907728",
    "pmuy": "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2273017&lang=1&reg=1",
    "jjm": "https://www.pib.gov.in/PressNoteDetails.aspx?ModuleId=3&NoteId=152025&lang=1&reg=20",
    "sbm": "https://www.pib.gov.in/Pressreleaseshare.aspx?PRID=2114291",
}

# Current Census-style state/UT codes, with legacy entities retained for NFHS-4. IN is
# the national aggregate and is deliberately not a state code.
STATE_CODES = {
    "All India": "IN", "India": "IN", "Jammu & Kashmir": "01",
    "Jammu and Kashmir": "01", "Himachal Pradesh": "02", "Punjab": "03",
    "Chandigarh": "04", "Uttarakhand": "05", "Haryana": "06",
    "NCT of Delhi": "07", "Delhi": "07", "Rajasthan": "08",
    "Uttar Pradesh": "09", "Bihar": "10", "Sikkim": "11",
    "Arunachal Pradesh": "12", "Nagaland": "13", "Manipur": "14",
    "Mizoram": "15", "Tripura": "16", "Meghalaya": "17", "Assam": "18",
    "West Bengal": "19", "Jharkhand": "20", "Odisha": "21",
    "Orissa": "21", "Chhattisgarh": "22", "Madhya Pradesh": "23",
    "Gujarat": "24", "Daman and Diu": "25", "Daman & Diu": "25",
    "Dadra & Nagar Haveli": "26",
    "Dadra and Nagar Haveli": "26",
    "Dadra & Nagar Haveli and Daman & Diu": "26",
    "Dadra and Nagar Haveli and Daman and Diu": "26", "Maharashtra": "27",
    "Andhra Pradesh": "28", "Karnataka": "29", "Goa": "30",
    "Lakshadweep": "31", "Kerala": "32", "Tamil Nadu": "33",
    "Puducherry": "34", "Puduchery": "34", "Andaman & Nicobar Islands": "35",
    "Andaman & N. Islands": "35",
    "Andaman and Nicobar Islands": "35", "Telangana": "36", "Ladakh": "37",
}

NFHS6_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka",
    "Kerala", "Madhya Pradesh", "Maharashtra", "Meghalaya", "Mizoram",
    "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu",
    "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Andaman & Nicobar Islands", "Chandigarh",
    "Dadra & Nagar Haveli and Daman & Diu", "Jammu & Kashmir", "Ladakh",
    "Lakshadweep", "NCT of Delhi", "Puducherry",
]

FIELDWORK = {
    3: "Dec 2005-Aug 2006", 4: "Jan 2015-Dec 2016",
    5: "Jun 2019-Apr 2021", 6: "May 2023-Dec 2024",
}
ROUND_LABELS = {3: "NFHS-3", 4: "NFHS-4", 5: "NFHS-5", 6: "NFHS-6"}

# The API is keyed by topic group, and each group returns many sub-indicators. Codes
# 1-21 are the published groups; 22+ return no data.
API_INDICATOR_GROUPS = tuple(range(1, 22))

# NFHS-6 fact sheets: three indicator pages per entity, values right-aligned in four
# columns (NFHS-6 Urban/Rural/Total, then NFHS-5 Total).
FACT_SHEET_PAGES = 3
LABEL_COLUMN_RIGHT = 400.0
SECTION_HEADING_LEFT = 31.5
# A published cell: a number, a parenthesised number (publisher's flag for a small
# denominator) or '*' (not shown).
VALUE_TOKEN = re.compile(r"^(?:\*|\(?\d{1,3}(?:,\d{3})?(?:\.\d+)?\)?)$")
ROW_TOLERANCE = 5.0
# Fact-sheet units that are not per cent; anything else is a percentage.
NON_PCT_UNITS = (
    ("children per woman", "children per woman"),
    ("per 1000 live births", "per 1,000 live births"),
    ("per 1,000 live births", "per 1,000 live births"),
    ("females per 1,000 males", "females per 1,000 males"),
    ("mm of hg", "%"),
)

# Final-report national estimates. These provide only pre-period context and are
# asserted against well-known report table values in tests.
NFHS3_NATIONAL = {
    "stunting": 48.0, "wasting": 19.8, "underweight": 42.5,
    "child_anaemia": 69.4, "women_anaemia": 55.3,
}


class _LegacySSLAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        context.options |= 0x4
        kwargs["ssl_context"] = context
        return super().init_poolmanager(*args, **kwargs)


def _session() -> requests.Session:
    session = requests.Session()
    session.headers["User-Agent"] = "India-Since-2005 evidence pipeline"
    session.verify = False
    retry = Retry(total=3, backoff_factor=0.6, status_forcelist=[429, 500, 502, 503, 504])
    session.mount("https://", _LegacySSLAdapter(max_retries=retry))
    return session


def _save_response(session: requests.Session, url: str, out: Path,
                   params: dict | None = None) -> None:
    if out.exists():
        return
    response = session.get(url, params=params, timeout=120)
    response.raise_for_status()
    out.write_bytes(response.content)


def fetch() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    session = _session()
    today = date.today().isoformat()
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}

    for indicator in API_INDICATOR_GROUPS:
        for survey in (2, 3):  # API codes 2/3 correspond to NFHS-4/5.
            name = f"api_indicator_{indicator}_survey_{survey}.json"
            params = {"indicator_code": indicator, "survey_code": survey,
                      "limit": 10000, "page": 1, "Format": "JSON"}
            _save_response(session, API_URL, RAW_DIR / name, params)
            payload = json.loads((RAW_DIR / name).read_text())
            assert payload.get("statusCode") is True and payload.get("data"), name
            manifest[name] = {"url": API_URL, "params": params, "access_date": today}

    _save_response(session, NFHS6_URL, NFHS6_PDF)
    assert NFHS6_PDF.read_bytes()[:4] == b"%PDF"
    manifest[NFHS6_PDF.name] = {"url": NFHS6_URL, "access_date": today}

    # Detailed final reports: NFHS-3 is also provenance for the contextual nutrition
    # constants; all three own D8's national facility-use table.
    for report in FACILITY_USE_REPORTS.values():
        path = RAW_DIR / report["filename"]
        _save_response(session, report["url"], path)
        assert hashlib.sha256(path.read_bytes()).hexdigest() == report["sha256"]
        with pdfplumber.open(path) as pdf:
            assert len(pdf.pages) == report["pages"]
        manifest[report["filename"]] = {
            "url": report["url"], "access_date": today,
            "sha256": report["sha256"],
        }

    for source, url in SCHEME_SOURCES.items():
        name = f"{source}_official.html"
        _save_response(session, url, RAW_DIR / name)
        manifest[name] = {"url": url, "access_date": today}
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")


def _canonical_state(name: str) -> str:
    clean = re.sub(r"\s+", " ", name).strip()
    assert clean in STATE_CODES, f"unmapped state/UT: {clean!r}"
    return STATE_CODES[clean]


def _metric(sub_indicator: str) -> str | None:
    s = sub_indicator.lower()
    if "households with electricity" in s:
        return "electricity"
    if "improved drinking-water source" in s:
        return "improved_drinking_water"
    if "improved sanitation facility" in s:
        return "improved_sanitation"
    if "clean fuel for cooking" in s:
        return "clean_cooking_fuel"
    if "who are stunted" in s:
        return "stunting"
    if "who are wasted" in s and "severely" not in s:
        return "wasting"
    if "who are underweight" in s:
        return "underweight"
    if "children age 6-59 months" in s and "anaemi" in s:
        return "child_anaemia"
    if "women age 15-49 years" in s and "anaemi" in s:
        return "women_anaemia"
    return None


def _api_rows() -> tuple[list[dict], list[dict]]:
    access, nutrition = [], []
    for path in sorted(RAW_DIR.glob("api_indicator_*_survey_*.json")):
        for row in json.loads(path.read_text())["data"]:
            metric = _metric(row["sub_indicator"])
            if metric is None:
                continue
            round_no = 4 if row["survey"].lower() == "nfhs-4" else 5
            value = pd.to_numeric(row["value"], errors="coerce")
            if pd.isna(value):
                continue
            state_code = _canonical_state(row["state"])
            # Do not connect pre-reorganisation NFHS-4 geographies to their successor
            # entities merely because they share a Census code.
            if round_no == 4 and row["state"].strip() in {
                "Jammu & Kashmir", "Daman & Diu", "Dadra & Nagar Haveli"}:
                state_code += "-legacy"
            item = {
                "round": round_no, "round_label": ROUND_LABELS[round_no],
                "fieldwork": FIELDWORK[round_no], "state": row["state"].strip(),
                "state_code": state_code,
                "sector": row["sector"].replace("Rural + Urban (Combined)", "Combined"),
                "metric": metric, "value_pct": float(value),
                "provisional": False, "source_ref": path.name,
            }
            (access if metric in {"electricity", "improved_drinking_water",
                                  "improved_sanitation", "clean_cooking_fuel"}
             else nutrition).append(item)
    return access, nutrition


def _health_metric(sub_indicator: str) -> tuple[str, str] | None:
    s = sub_indicator.lower()
    if "institutional births" in s and "public facility" not in s:
        return "institutional_births", "%"
    if "fully vaccinated based on information from either" in s or "fully immunized" in s:
        return "full_vaccination", "%"
    if "under-five mortality rate" in s:
        return "under_five_mortality", "per 1,000 live births"
    return None


def _health_api_rows() -> list[dict]:
    rows = []
    for path in sorted(RAW_DIR.glob("api_indicator_*_survey_*.json")):
        for row in json.loads(path.read_text())["data"]:
            if row["state"].strip() not in ("India", "All India"):
                continue
            hit = _health_metric(row["sub_indicator"])
            if hit is None:
                continue
            metric, unit = hit
            value = pd.to_numeric(row["value"], errors="coerce")
            if pd.isna(value):
                continue
            round_no = 4 if row["survey"].lower() == "nfhs-4" else 5
            rows.append({
                "round": round_no, "round_label": ROUND_LABELS[round_no],
                "fieldwork": FIELDWORK[round_no],
                "sector": row["sector"].replace("Rural + Urban (Combined)", "Combined"),
                "metric": metric, "value": float(value), "unit": unit,
                "provisional": False, "source_ref": path.name,
            })
    return rows


def _nfhs6_health_rows() -> list[dict]:
    # India fact-sheet indicators: 35 institutional births (page one), 44 fully
    # vaccinated, card or recall (page two).
    rows = []
    with pdfplumber.open(NFHS6_PDF) as pdf:
        for page0, number, metric in ((25, 35, "institutional_births"),
                                      (26, 44, "full_vaccination")):
            urban, rural, total, _previous = _extract_numbered(pdf.pages[page0], number)
            for sector, value in (("Urban", urban), ("Rural", rural), ("Combined", total)):
                if value is None:
                    continue
                rows.append({
                    "round": 6, "round_label": "NFHS-6", "fieldwork": FIELDWORK[6],
                    "sector": sector, "metric": metric, "value": value, "unit": "%",
                    "provisional": True,
                    "source_ref": f"nfhs6_fact_sheets.pdf#page={page0 + 1}",
                })
    return rows


def _extract_numbered(page, number: int) -> tuple[float | None, float | None, float | None, float | None]:
    text = page.extract_text(x_tolerance=1, y_tolerance=3) or ""
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines)
                  if re.match(rf"\s*{number}\.\s", line)), None)
    assert start is not None, f"indicator {number} missing on PDF page"
    joined = lines[start]
    tail = joined.rsplit("(%)", 1)[-1]
    values = re.findall(r"\*|\(?\d{1,3}\.\d\)?", tail)
    cursor = start + 1
    while len(values) < 4 and cursor < len(lines):
        if re.match(r"\s*\d+\.\s", lines[cursor]):
            break
        joined += " " + lines[cursor]
        tail = joined.rsplit("(%)", 1)[-1]
        values = re.findall(r"\*|\(?\d{1,3}\.\d\)?", tail)
        cursor += 1
    assert len(values) >= 4, f"indicator {number}: values missing in {joined!r}"
    return tuple(None if v == "*" else float(v.strip("()")) for v in values[:4])


def _nfhs6_rows() -> tuple[list[dict], list[dict]]:
    access, nutrition = [], []
    with pdfplumber.open(NFHS6_PDF) as pdf:
        # Zero-based pages: India table begins at 25; each state table begins at 30 +
        # four-page state index.
        entities = [("India", 25)] + [
            (name, 30 + 4 * i + (2 if i >= 27 else 0))
            for i, name in enumerate(NFHS6_STATES)
        ]
        for state, page0 in entities:
            code = _canonical_state(state)
            for number, metric in ((4, "electricity"), (5, "improved_drinking_water")):
                urban, rural, total, previous = _extract_numbered(pdf.pages[page0], number)
                for sector, value in (("Urban", urban), ("Rural", rural), ("Combined", total)):
                    if value is None:
                        continue
                    access.append({
                        "round": 6, "round_label": "NFHS-6", "fieldwork": FIELDWORK[6],
                        "state": "All India" if state == "India" else state,
                        "state_code": code, "sector": sector, "metric": metric,
                        "value_pct": value, "provisional": True,
                        "source_ref": f"nfhs6_fact_sheets.pdf#page={page0 + 1}",
                    })
            for number, metric in ((69, "stunting"), (70, "wasting"),
                                   (72, "underweight")):
                urban, rural, total, previous = _extract_numbered(pdf.pages[page0 + 1], number)
                for sector, value in (("Urban", urban), ("Rural", rural), ("Combined", total)):
                    if value is None:
                        continue
                    nutrition.append({
                        "round": 6, "round_label": "NFHS-6", "fieldwork": FIELDWORK[6],
                        "state": "All India" if state == "India" else state,
                        "state_code": code, "sector": sector, "metric": metric,
                        "value_pct": value, "provisional": True,
                        "source_ref": f"nfhs6_fact_sheets.pdf#page={page0 + 2}",
                    })
    assert not any(r["state_code"] == "14" for r in access + nutrition)
    return access, nutrition


def _government_facility_use_rows() -> list[dict]:
    """Parse the All-India row of the report-owned D8 table, rounds 3-5. The column
    order is identical across the three reports.
    """
    metrics = (
        "households_not_generally_using",
        "no_nearby_facility",
        "facility_timing_not_convenient",
        "health_personnel_often_absent",
        "waiting_time_too_long",
        "poor_quality_of_care",
    )
    rows = []
    for round_no, report in FACILITY_USE_REPORTS.items():
        path = RAW_DIR / report["filename"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == report["sha256"]
        with pdfplumber.open(path) as pdf:
            assert len(pdf.pages) == report["pages"]
            page = pdf.pages[report["page0"]]
            text = page.extract_text(x_tolerance=1, y_tolerance=3) or ""
        assert report["table"] in text, f"{report['filename']}: table moved"
        india = next((line for line in text.splitlines()
                      if re.match(r"^India\s+\d", line.strip())), None)
        assert india is not None, f"{report['filename']}: India row missing"
        values = [float(value) for value in re.findall(r"\d+\.\d", india)]
        assert len(values) >= len(metrics), (report["filename"], india)
        for metric, value in zip(metrics, values[:len(metrics)]):
            is_reason = metric != "households_not_generally_using"
            rows.append({
                "round": round_no, "round_label": ROUND_LABELS[round_no],
                "fieldwork": FIELDWORK[round_no], "metric": metric,
                "value_pct": value,
                "denominator": ("households_not_generally_using_government_facility"
                                if is_reason else "all_households"),
                "multiple_response": is_reason,
                "source_ref": (f"{report['filename']}#page={report['page0'] + 1}; "
                               f"{report['table']}"),
            })
    return rows


def _slug(label: str) -> str:
    """Publisher label -> a join key, by normalization only."""
    s = label.lower()
    for marker, _unit in NON_PCT_UNITS:
        s = s.replace(marker, " ")
    s = s.replace("(%)", " ")
    s = re.sub(r"(?<=[a-z\)])\d+(?=\s|$|,|\))", " ", s)  # footnote markers
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _unit_of(label: str) -> str:
    low = label.lower()
    for marker, unit in NON_PCT_UNITS:
        if marker in low:
            return unit
    return "%"


def _cluster_rows(words: list[dict]) -> list[list[dict]]:
    """Group words into typeset rows by baseline, left to right."""
    rows: list[list[dict]] = []
    for word in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if not rows or word["top"] - rows[-1][-1]["top"] > ROW_TOLERANCE:
            rows.append([])
        rows[-1].append(word)
    return [sorted(row, key=lambda w: w["x0"]) for row in rows]


def _fact_sheet_blocks(page) -> list[dict]:
    """One entry per numbered indicator on a fact-sheet page. Reads word coordinates
    rather than extracted lines.
    """
    words = page.extract_words(x_tolerance=1, y_tolerance=3)

    blocks: list[dict] = []
    current: dict | None = None
    section: str | None = None
    for line in _cluster_rows([w for w in words if w["x1"] <= LABEL_COLUMN_RIGHT]):
        text = " ".join(w["text"] for w in line)
        numbered = re.match(r"(\d{1,3})\.(?:$|\s)", text)
        if numbered:
            current = {"number": int(numbered.group(1)), "section": section,
                       "label": re.sub(r"^\d{1,3}\.\s*", "", text), "values": []}
            blocks.append(current)
        elif min(w["x0"] for w in line) <= SECTION_HEADING_LEFT:
            current = None                    # section heading or a footnote
            # Footnotes begin with their marker digit run into the first word
            # ('15Excludes'); a heading does not, and it is the fact sheet's analogue of
            # the API's topic group.
            if not re.match(r"^\d+[A-Za-z]", text):
                section = text
        elif current is not None:
            current["label"] += " " + text                      # wrapped label

    value_rows = [[w["text"] for w in sorted(row, key=lambda w: w["x1"])]
                  for row in _cluster_rows(
                      [w for w in words if w["x0"] > LABEL_COLUMN_RIGHT
                       and VALUE_TOKEN.match(w["text"])])
                  if len(row) == 4]

    # A value row is not always inside its own indicator's label rows: where a label
    # wraps, the values can be typeset above the numbered line.
    assert len(blocks) == len(value_rows), (
        f"page has {len(blocks)} indicators but {len(value_rows)} value rows")
    for block, values in zip(blocks, value_rows):
        block["values"] = values
    return blocks


def _fact_sheet_label(raw: str) -> str:
    """Trim a wrapped neighbour's words off the tail of a label."""
    label = re.sub(r"\s+", " ", raw).strip()
    for terminator in ("(%)", "(children per woman)", "(per 1000 live births)",
                       "(females per 1,000 males)"):
        if terminator in label:
            return label[:label.index(terminator) + len(terminator)]
    return label


def _fact_sheet_entities() -> list[tuple[str, int]]:
    # Zero-based first indicator page per entity, matching _nfhs6_rows: India at 25,
    # then each state four pages apart with a two-page UT section cover after the 27
    # state sheets.
    return [("India", 25)] + [
        (name, 30 + 4 * i + (2 if i >= 27 else 0))
        for i, name in enumerate(NFHS6_STATES)
    ]


def _nfhs6_indicator_rows() -> tuple[list[dict], dict[int, str]]:
    """Every numbered fact-sheet indicator, for every published entity."""
    rows: list[dict] = []
    labels: dict[int, str] = {}
    sections: dict[int, str | None] = {}
    previous: dict[tuple[str, int], float] = {}
    with pdfplumber.open(NFHS6_PDF) as pdf:
        for entity, page0 in _fact_sheet_entities():
            state = "All India" if entity == "India" else entity
            code = _canonical_state(state)
            for offset in range(FACT_SHEET_PAGES):
                for block in _fact_sheet_blocks(pdf.pages[page0 + offset]):
                    number = block["number"]
                    if entity == "India":
                        labels[number] = _fact_sheet_label(block["label"])
                        sections[number] = block["section"]
                    assert len(block["values"]) == 4, (
                        f"{entity} indicator {number}: expected 4 values, "
                        f"got {block['values']}")
                    label = labels.get(number)
                    if label is None:
                        continue
                    cells = block["values"]
                    for sector, cell in zip(("Urban", "Rural", "Combined"), cells[:3]):
                        if cell == "*":                 # publisher: not shown
                            continue
                        rows.append({
                            "round": 6, "round_label": "NFHS-6", "fieldwork": FIELDWORK[6],
                            "group": sections.get(number), "number": number,
                            "indicator": label,
                            "indicator_slug": _slug(label), "state": state,
                            "state_code": code, "sector": sector,
                            "value": float(cell.strip("()")),
                            "unit": _unit_of(label),
                            "small_sample": cell.startswith("("),
                            "provisional": True,
                            "source_ref": f"nfhs6_fact_sheets.pdf#page={page0 + offset + 1}",
                        })
                    if cells[3] != "*":
                        previous[(code, number)] = float(cells[3].strip("()"))

    _qualify_ambiguous_slugs(rows, labels, sections)
    return rows, previous


def _qualify_ambiguous_slugs(rows: list[dict], labels: dict[int, str],
                             sections: dict[int, str | None]) -> None:
    """Make `indicator_slug` a key again, qualifying only where it is not one."""
    numbers_per_slug: dict[str, set[int]] = {}
    for number, label in labels.items():
        numbers_per_slug.setdefault(_slug(label), set()).add(number)
    ambiguous = {slug for slug, numbers in numbers_per_slug.items() if len(numbers) > 1}
    if not ambiguous:
        return
    for row in rows:
        if row["indicator_slug"] not in ambiguous:
            continue
        section = sections.get(row["number"])
        assert section, (
            f"indicator {row['number']} has an ambiguous label and no heading "
            "to disambiguate it")
        row["indicator_slug"] = f"{row['indicator_slug']} {_slug(section)}"
        row["indicator"] = f"{row['indicator']} — {section}"


def _api_indicator_rows() -> list[dict]:
    """Every sub-indicator of every downloaded API group, unfiltered."""
    rows = []
    for path in sorted(RAW_DIR.glob("api_indicator_*_survey_*.json")):
        for row in json.loads(path.read_text())["data"]:
            value = pd.to_numeric(row["value"], errors="coerce")
            if pd.isna(value):
                continue
            round_no = 4 if row["survey"].lower() == "nfhs-4" else 5
            state = row["state"].strip()
            code = _canonical_state(state)
            if round_no == 4 and state in {
                    "Jammu & Kashmir", "Daman & Diu", "Dadra & Nagar Haveli"}:
                code += "-legacy"
            label = re.sub(r"\s+", " ", row["sub_indicator"]).strip()
            rows.append({
                "round": round_no, "round_label": ROUND_LABELS[round_no],
                "fieldwork": FIELDWORK[round_no], "group": row["indicator"],
                "number": None, "indicator": label, "indicator_slug": _slug(label),
                "state": "All India" if state in ("India", "All India") else state,
                "state_code": code,
                "sector": row["sector"].replace("Rural + Urban (Combined)", "Combined"),
                "value": float(value), "unit": _unit_of(label), "small_sample": False,
                "provisional": False, "source_ref": path.name,
            })
    return rows


def _indicators() -> pd.DataFrame:
    api = _api_indicator_rows()
    six, previous = _nfhs6_indicator_rows()
    # Keyed on the publisher's own identifier: the fact-sheet number for round 6, the
    # sub-indicator wording for the API rounds.
    frame = pd.DataFrame(api + six).drop_duplicates(
        ["round", "state_code", "sector", "indicator", "number"], keep="last")

    # Cross-source check, and the only one available on this table.
    frame["nfhs5_reprinted"] = pd.NA
    api5 = frame[(frame["round"] == 5) & (frame.sector == "Combined")].set_index(
        ["state_code", "indicator_slug"]).value
    numbers = frame[frame["round"] == 6].drop_duplicates("number").set_index(
        "number").indicator_slug
    six_combined = (frame["round"] == 6) & (frame.sector == "Combined")
    index = frame[six_combined].set_index(["state_code", "number"]).index
    frame.loc[six_combined, "nfhs5_reprinted"] = [
        previous.get(key) for key in index]

    checked = agreed = 0
    for (code, number), printed in previous.items():
        slug = numbers.get(number)
        if slug is None or (code, slug) not in api5.index:
            continue
        checked += 1
        agreed += abs(float(api5.loc[(code, slug)]) - printed) <= 0.55
    assert checked >= 500, f"too few NFHS-5 cross-checks resolved ({checked})"
    assert agreed / checked >= 0.85, (
        f"only {agreed}/{checked} NFHS-5 pairs agree — expected a parsing fault, "
        "not a publisher revision, below this rate")
    _classify(frame)
    return frame


SCORED_SLUGS = (
    "households with any usual member covered under a health insurance financing scheme",
)


def _classify(frame: pd.DataFrame) -> None:
    """Mark every indicator trend-capable and/or already scored by a rule."""
    earlier = set(frame.loc[frame["round"] < 6, "indicator_slug"])
    six = set(frame.loc[frame["round"] == 6, "indicator_slug"])
    both = earlier & six
    frame["trend_capable"] = frame.indicator_slug.isin(both)

    scored_labels = {
        label for label in frame.indicator.unique()
        if _metric(label) is not None or _health_metric(label) is not None
    }
    frame["scored_elsewhere"] = (
        frame.indicator.isin(scored_labels)
        | frame.indicator_slug.isin(SCORED_SLUGS)
    )
    # A rule reads a measure, not a wording: if any wording of an indicator is scored,
    # every round's wording of it is.
    scored_slugs = set(frame.loc[frame.scored_elsewhere, "indicator_slug"])
    frame["scored_elsewhere"] = frame.indicator_slug.isin(scored_slugs)


def _assert_scheme_artifacts() -> None:
    checks = {
        "saubhagya": [r"100% household electrification", r"2\.86 crore"],
        "pmuy": [r"107\.2%", r"LPG coverage"],
        "jjm": [r"77\.98%", r"15\.07 crore"],
        "sbm": [r"100%", r"sanitation coverage"],
    }
    for source, patterns in checks.items():
        raw = (RAW_DIR / f"{source}_official.html").read_text(errors="ignore")
        text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw)))
        for pattern in patterns:
            assert re.search(pattern, text, re.I), f"{source}: official claim {pattern!r} missing"


def _claims(access: pd.DataFrame) -> pd.DataFrame:
    _assert_scheme_artifacts()
    survey = access[(access.state_code == "IN")].set_index(
        ["round", "sector", "metric"])["value_pct"]
    rows = [
        ("electricity", "Saubhagya", 100.0, "2021-03-31", 6, "Combined",
         "electricity", False, "Saubhagya counts connections to willing households; NFHS is a later household access measure. The denominators and dates are not equivalent."),
        ("lpg", "PMUY / national LPG coverage", 107.2, "2026-04-01", 5, "Combined",
         "clean_cooking_fuel", False, "Connection-density coverage can exceed 100%; NFHS measures primary cooking fuel. NFHS-6 does not publish this indicator."),
        ("tap_water", "Jal Jeevan Mission", 77.98, "2024-08-12", 6, "Rural",
         "improved_drinking_water", False, "FHTC is not comparable to NFHS's broader improved-source definition; gap intentionally not computed."),
        ("sanitation", "Swachh Bharat Mission (Grameen)", 100.0, "2019-10-02", 5, "Rural",
         "improved_sanitation", False, "Administrative rural toilet coverage is not equivalent to household-reported improved-facility use; NFHS-6 omits sanitation."),
    ]
    out = []
    for service, scheme, claim, claim_date, rnd, sector, metric, comparable, caveat in rows:
        value = float(survey.loc[(rnd, sector, metric)])
        out.append({
            "service": service, "scheme": scheme, "admin_claim_pct": claim,
            "claim_date": claim_date, "survey_round": rnd, "survey_sector": sector,
            "survey_metric": metric, "survey_value_pct": value,
            "gap_pp": round(claim - value, 2) if comparable else None,
            "definitionally_comparable": comparable, "caveat": caveat,
            "source_ref": f"{dict(electricity='saubhagya', lpg='pmuy', tap_water='jjm', sanitation='sbm')[service]}_official.html",
        })
    return pd.DataFrame(out)


def tidy() -> None:
    api_access, api_nutrition = _api_rows()
    six_access, six_nutrition = _nfhs6_rows()
    for metric, value in NFHS3_NATIONAL.items():
        api_nutrition.append({
            "round": 3, "round_label": "NFHS-3", "fieldwork": FIELDWORK[3],
            "state": "All India", "state_code": "IN", "sector": "Combined",
            "metric": metric, "value_pct": value, "provisional": False,
            "source_ref": "nfhs3_final_report.pdf (national tables)",
        })

    access = pd.DataFrame(api_access + six_access).drop_duplicates(
        ["round", "state_code", "sector", "metric"], keep="last")
    nutrition = pd.DataFrame(api_nutrition + six_nutrition).drop_duplicates(
        ["round", "state_code", "sector", "metric"], keep="last")
    assert set(access[access["round"] == 6].metric) == {
        "electricity", "improved_drinking_water"}
    assert set(nutrition[(nutrition["round"] == 6) & (nutrition.state_code == "IN")].metric) == {
        "stunting", "wasting", "underweight"}
    assert "14" not in set(access.loc[access["round"] == 6, "state_code"])
    assert access.value_pct.between(0, 100).all()
    assert nutrition.value_pct.between(0, 100).all()

    # Combined-sector values are what D4 scores.
    health = pd.DataFrame(_health_api_rows() + _nfhs6_health_rows()).drop_duplicates(
        ["round", "sector", "metric"], keep="last")
    combined = health[health.sector == "Combined"].set_index(["metric", "round"]).value
    for metric in ("institutional_births", "full_vaccination"):
        assert {4, 5, 6}.issubset({r for m, r in combined.index if m == metric}), metric
        assert combined.loc[metric].between(40, 100).all(), metric
    assert {4, 5}.issubset({r for m, r in combined.index if m == "under_five_mortality"})

    indicators = _indicators()
    government_use = pd.DataFrame(_government_facility_use_rows())
    assert government_use.shape == (18, 8)
    assert government_use.value_pct.between(0, 100).all()
    assert government_use.groupby("round").metric.nunique().eq(6).all()

    ACCESS_TIDY.parent.mkdir(parents=True, exist_ok=True)
    indicators.sort_values(
        ["indicator_slug", "round", "state_code", "sector"]).to_parquet(
        INDICATORS_TIDY, index=False)
    access.sort_values(["state_code", "metric", "round", "sector"]).to_parquet(
        ACCESS_TIDY, index=False)
    nutrition.sort_values(["state_code", "metric", "round", "sector"]).to_parquet(
        NUTRITION_TIDY, index=False)
    health.sort_values(["metric", "round", "sector"]).to_parquet(HEALTH_TIDY, index=False)
    government_use.sort_values(["metric", "round"]).to_parquet(
        GOVERNMENT_USE_TIDY, index=False)
    _claims(access).to_parquet(CLAIMS_TIDY, index=False)


def _entry(series_id: str, name: str, source: str, source_class: str,
           source_url: str, last_updated: str, coverage: str, caveats: list[str],
           frequency: str = "survey-round", reconstructed: bool = False,
           reporting_lag: str = "Provisional NFHS-6 fact sheets released 29 May 2026",
           revision_policy: str = "Survey-round releases; NFHS-6 values are provisional") -> dict:
    access_date = max(v["access_date"] for v in json.loads(MANIFEST.read_text()).values())
    return {
        "series_id": series_id, "name": name, "pillar": "social", "source": source,
        "source_class": source_class, "source_url": source_url,
        "access_date": access_date, "last_updated": last_updated,
        "reporting_lag": reporting_lag,
        "coverage": coverage,
        "revision_policy": revision_policy,
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS[source_class],
        "caveats": caveats, "unit": "%", "fy_or_cy": "CY",
        "frequency": frequency, "reconstructed": reconstructed,
    }


def register() -> None:
    catalog.register(_entry(
        "nfhs.household_access", "NFHS household access indicators, rounds 4-6",
        "MoHFW/IIPS NFHS; MoSPI eSankhyiki API and NFHS-6 fact sheets", "large-survey",
        NFHS6_URL, "NFHS-6 (2023-24 fieldwork; provisional)", "state",
        ["NFHS-6 excludes Manipur.", "NFHS-6 fact sheets omit clean cooking fuel and sanitation.",
         "Improved drinking-water source is broader than a functional household tap connection.",
         "Pre-reorganisation Jammu & Kashmir, Dadra & Nagar Haveli, and Daman & Diu are retained as legacy geographies and never joined to successor entities."]))
    catalog.register(_entry(
        "nfhs.nutrition", "NFHS child nutrition and anaemia indicators, rounds 3-6",
        "MoHFW/IIPS NFHS; MoSPI eSankhyiki API and official reports", "large-survey",
        NFHS6_URL, "NFHS-6 (2023-24 fieldwork; provisional)", "state",
        ["NFHS-6 excludes Manipur.",
         "NFHS-6 fact sheets publish stunting, wasting and underweight but not the two anaemia indicators required by D2.",
         "NFHS-3 is national context only because historical state boundaries are not harmonized."]))
    catalog.register(_entry(
        "nfhs.health_outcomes", "NFHS health outcomes: institutional births, full "
        "vaccination and under-five mortality, rounds 4-6 (all-India)",
        "MoHFW/IIPS NFHS; MoSPI eSankhyiki API and NFHS-6 fact sheets", "large-survey",
        NFHS6_URL, "NFHS-6 (2023-24 fieldwork; provisional)", "national",
        ["NFHS-4's headline is worded 'fully immunized' where NFHS-5/6 say 'fully "
         "vaccinated (card or recall)'; the publisher's fact sheets present these as "
         "the comparable headline series (docs/RUBRICS.md Amendment 13).",
         "Under-five mortality is not published in the NFHS-6 fact sheets, so the "
         "series ends at NFHS-5 and is context only for D4.",
         "National (all-India) values only; state rows are deliberately not tidied "
         "for this series."]))

    catalog.register(_entry(
        "nfhs.key_indicators", "NFHS full published indicator set, rounds 4-6 "
        "(all-India and states, by sector)",
        "MoHFW/IIPS NFHS; MoSPI eSankhyiki API (21 topic groups) and NFHS-6 fact sheets",
        "large-survey", NFHS6_URL, "NFHS-6 (2023-24 fieldwork; provisional)", "state",
        ["Evidence held, not scored: no registered question reads this series. It "
         "exists so that a future rubric does not have to re-acquire what has "
         "already been downloaded.",
         "NFHS-6 excludes Manipur.",
         "Rounds 4-5 carry the API's sub-indicator wording; round 6 carries the "
         "fact sheet's, keyed by the publisher's own indicator number. The two are "
         "joined only where the publisher used the same words, which links 35 of "
         "95 round-6 indicators — the rest were reworded or redefined between "
         "rounds and are deliberately left unjoined rather than mapped by hand.",
         "The NFHS-6 fact sheet reprints an NFHS-5 total beside each value; it is "
         "carried as nfhs5_reprinted and is NOT ingested as an NFHS-5 observation. "
         "About 92% of pairs agree to the rounding step, but four indicators "
         "diverge materially — second-dose MCV most sharply, then health "
         "insurance, full vaccination and first-dose MCV. Any rule using those "
         "must state which round-5 figure it means.",
         "Parenthesised published values (small denominator) are flagged by "
         "small_sample; values the publisher suppressed as '*' are absent, never "
         "imputed."]))
    catalog.register(_entry(
        "nfhs.government_facility_use",
        "NFHS household reliance on government health facilities and reported barriers, rounds 3-5",
        "MoHFW/IIPS National Family Health Survey final reports", "large-survey",
        NFHS5_URL, "NFHS-5 (2019-21 fieldwork)", "national",
        ["NFHS-6 fact sheets do not publish this table and NFHS-6 microdata are not currently available; the series therefore ends at NFHS-5.",
         "The five reasons are asked only among households whose members do not generally use a government health facility; the denominator changes as non-use changes.",
         "Reasons are multiple-response and do not sum to 100%.",
         "The measure records household-reported general use and perceptions, not observed clinical quality or elapsed waiting time.",
         "National row only; no state comparison is ingested or authorized."],
        reporting_lag="Latest published detailed table is NFHS-5 (2019-21); omitted from NFHS-6 fact sheets",
        revision_policy="Final national-report tables; fixed artifact hashes"))

    scheme_meta = [
        ("saubhagya.household_electrification", "Saubhagya reported household electrification", "saubhagya", "31 Mar 2021", ["Claim covers willing households; later-arising households are outside the closed scheme's denominator."]),
        ("pmuy.lpg_coverage", "PMUY / national LPG connection coverage", "pmuy", "Apr 2026", ["Connection density can exceed 100% and is not equivalent to LPG as primary cooking fuel."]),
        ("jjm.tap_water_coverage", "Jal Jeevan Mission rural FHTC coverage", "jjm", "12 Aug 2024", ["State-reported FHTC is not equivalent to NFHS improved drinking-water source."]),
        ("sbm.sanitation_coverage", "SBM(G) reported rural sanitation coverage", "sbm", "2 Oct 2019", ["Administrative toilet coverage does not itself establish household use or facility quality."]),
    ]
    for sid, name, source, updated, caveats in scheme_meta:
        catalog.register(_entry(
            sid, name, "Implementing ministry official record / Parliament answer",
            "admin-mis", SCHEME_SOURCES[source], updated, "national", caveats,
            frequency="irregular", reconstructed=True,
            reporting_lag="Irregular official record; closest claim date retained",
            revision_policy="Cumulative administrative claim; no stable historical revision series"))
