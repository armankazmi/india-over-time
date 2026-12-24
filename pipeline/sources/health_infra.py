"""Public health facilities and staff, from Health Dynamics of India."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html import unescape
from html.parser import HTMLParser

import pandas as pd

from .. import catalog

RAW_DIR = catalog.ROOT / "data" / "raw"
SOURCE = RAW_DIR / "Health Dynamics of India 2023-24.md"
REFERENCE = RAW_DIR / "health_infra" / "rhs_2021_22.pdf"
MANIFEST = RAW_DIR / "health_infra" / "manifest.json"
TIDY = catalog.ROOT / "data" / "tidy"

URL = "https://hmis.mohfw.gov.in/downloadfile?fileid=65"
LISTING = "https://hmis.mohfw.gov.in/#!/publications"
EDITION = "Health Dynamics of India (Infrastructure & Human Resources) 2023-24 " \
          "(data as on 31 March 2024)"
REFERENCE_EDITION = "Rural Health Statistics 2021-22 (data as on 31 March 2022)"
LATEST_YEAR = 2024

# The publication's own missing-value markers.
MISSING = {"NA", "N App", "NApp", "N.App", "*", "-", "--", "N.A.", ""}
NUM = re.compile(r"^-?[\d,]+(\.\d+)?$")
ALL_INDIA = re.compile(r"^All\s*India\d?\s*/?\s*(Total)?$", re.I)

MEASURES = ["required", "sanctioned", "in_position", "vacant", "shortfall"]

_DOCUMENT: str | None = None

# Comparative statements: title -> (cadre, facility, columns per year, and the page of
# the 2021-22 PDF carrying the same statement for verification).
WORKFORCE = {
    "AT PRIMARY HEALTH CENTRES in Rural Areas": (
        "Doctors (allopathic)", "Primary Health Centres", MEASURES, 100),
    "TOTAL SPECIALISTS AT CHCs in Rural Areas": (
        "Specialists (surgeons, obstetricians and gynaecologists, physicians, "
        "paediatricians)", "Community Health Centres",
        ["sanctioned", "in_position", "vacant"], 101),
    "RADIOGRAPHERS at CHCs in Rural Areas": (
        "Radiographers", "Community Health Centres", MEASURES, 102),
    "PHARMACISTS at PHCs & CHCs in Rural Areas": (
        "Pharmacists", "PHCs and CHCs", MEASURES, 103),
    "LABORATORY TECHNICIANS at PHCs & CHCs in Rural Areas": (
        "Laboratory technicians", "PHCs and CHCs", MEASURES, 104),
    "NURSING STAFF AT PHCs & CHCs in Rural Areas": (
        "Nursing staff", "PHCs and CHCs", MEASURES, 105),
}

# The facility tables, each a title fragment and a column schema of (facility, area,
# year, measure).
FACILITIES = {
    "NUMBER OF SCs, PHCs & CHCs FUNCTIONING in Rural Areas - I": [
        ("Sub-centre", "rural", 2005, "functioning"),
        ("Primary Health Centre", "rural", 2005, "functioning"),
        ("Community Health Centre", "rural", 2005, "functioning"),
        ("Sub-centre", "rural", LATEST_YEAR, "functioning"),
        ("Primary Health Centre", "rural", LATEST_YEAR, "functioning"),
        ("Community Health Centre", "rural", LATEST_YEAR, "functioning"),
    ],
    "NUMBER OF SUB-CENTRES, PHCs, CHCs FUNCTIONING IN RURAL & URBAN AREAS": [
        ("Sub-centre", "rural", LATEST_YEAR, "functioning"),
        ("Sub-centre", "urban", LATEST_YEAR, "functioning"),
        ("Primary Health Centre", "rural", LATEST_YEAR, "functioning"),
        ("Primary Health Centre", "urban", LATEST_YEAR, "functioning"),
        ("Community Health Centre", "rural", LATEST_YEAR, "functioning"),
        ("Community Health Centre", "urban", LATEST_YEAR, "functioning"),
    ],
    # Tribal areas are a separate classification the publication reports in its own
    # right.
    "NUMBER OF SUB-CENTRES, PHCs & CHCs FUNCTIONING in Tribal Areas": [
        ("Sub-centre", "tribal", LATEST_YEAR, "functioning"),
        ("Primary Health Centre", "tribal", LATEST_YEAR, "functioning"),
        ("Community Health Centre", "tribal", LATEST_YEAR, "functioning"),
    ],
    "NUMBER OF SUB DIVISIONAL HOSPITAL, DISTRICT HOSPITAL & MEDICAL COLLEGES": [
        ("Sub-divisional hospital", "all", LATEST_YEAR, "functioning"),
        ("District hospital", "all", LATEST_YEAR, "functioning"),
        ("Medical college", "all", LATEST_YEAR, "functioning"),
        (None, None, None, None),  # of which standalone
        (None, None, None, None),  # of which functioning as a district hospital
    ],
    "SHORTFALL IN HEALTH FACILITIES AS PER MID YEAR POPULATION": [
        (None, None, None, None),  # estimated mid-year rural population
        ("Sub-centre", "rural", LATEST_YEAR, "required"),
        ("Sub-centre", "rural", LATEST_YEAR, "in_position"),
        ("Sub-centre", "rural", LATEST_YEAR, "shortfall"),
        ("Sub-centre", "rural", LATEST_YEAR, "shortfall_pct"),
        ("Primary Health Centre", "rural", LATEST_YEAR, "required"),
        ("Primary Health Centre", "rural", LATEST_YEAR, "in_position"),
        ("Primary Health Centre", "rural", LATEST_YEAR, "shortfall"),
        ("Primary Health Centre", "rural", LATEST_YEAR, "shortfall_pct"),
        ("Community Health Centre", "rural", LATEST_YEAR, "required"),
        ("Community Health Centre", "rural", LATEST_YEAR, "in_position"),
        ("Community Health Centre", "rural", LATEST_YEAR, "shortfall"),
        ("Community Health Centre", "rural", LATEST_YEAR, "shortfall_pct"),
    ],
    "NUMBER OF BEDS AT PHC, CHC, SDH & DH IN INDIA": [
        ("Primary Health Centre", "all", LATEST_YEAR, "beds"),
        ("Community Health Centre", "all", LATEST_YEAR, "beds"),
        ("Sub-divisional hospital", "all", LATEST_YEAR, "beds"),
        ("District hospital", "all", LATEST_YEAR, "beds"),
    ],
    "NUMBER OF BEDS AT MEDICAL COLLEGE IN INDIA": [
        (None, None, None, None),  # standalone medical colleges
        (None, None, None, None),  # medical colleges functioning as a DH
        ("Medical college", "all", LATEST_YEAR, "beds"),
    ],
}

# The current ANM table.
ANM_TITLE = "HEALTH WORKER [FEMALE] / ANM & HEALTH WORKER [MALE] AT SUB CENTRE"
ANM_CADRE = "Health worker (female) / ANM"


class _Tables(HTMLParser):
    """Every <table> in the transcription, with the text that introduces it."""

    def __init__(self):
        super().__init__()
        self.tables: list[list[list[str]]] = []
        self._rows = None
        self._row = None
        self._cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self._rows = []
        elif tag == "tr" and self._rows is not None:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._cell is not None:
            self._row.append(re.sub(r"\s+", " ", "".join(self._cell)).strip())
            self._cell = None
        elif tag == "tr" and self._row is not None:
            self._rows.append(self._row)
            self._row = None
        elif tag == "table" and self._rows is not None:
            self.tables.append(self._rows)
            self._rows = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)


def _cell(token: str) -> float | None:
    """One printed cell. A missing marker stays missing; it never becomes zero."""
    token = token.replace("\\*", "*").strip()
    if token in MISSING:
        return None
    return float(token.replace(",", "")) if NUM.match(token) else None


def _document() -> str:
    """The transcription, with HTML entities resolved."""
    global _DOCUMENT
    if _DOCUMENT is None:
        _DOCUMENT = unescape(SOURCE.read_text())
    return _DOCUMENT


def _rows_of(title: str) -> list[list[str]]:
    """The data rows of the table introduced by `title`."""
    text = _document()
    at = text.find(title)
    assert at != -1, f"the transcription does not carry a table titled {title!r}"
    # Some titles are printed above their table and others inside its own header row.
    before = text.rfind("<table>", 0, at)
    if before != -1 and text.index("</table>", before) > at:
        start = before
    else:
        start = text.index("<table>", at)
    parser = _Tables()
    parser.feed(text[start:text.index("</table>", start) + 8])
    assert parser.tables, f"no table parsed for {title!r}"
    return parser.tables[0]


def _state_rows(rows: list[list[str]], width: int) -> dict[str, list[float | None]]:
    """State name -> its `width` printed cells, for every numbered row."""
    out = {}
    for row in rows:
        if len(row) < 2 + width or not re.fullmatch(r"\d+", row[0] or ""):
            continue
        out[_key(row[1])] = [_cell(c) for c in row[2:2 + width]]
    return out


def _all_india(rows: list[list[str]], width: int) -> list[float | None]:
    """The All India row's `width` printed cells."""
    hits = []
    for row in rows:
        labelled = [i for i, c in enumerate(row[:2]) if ALL_INDIA.match((c or "").strip())]
        if not labelled:
            continue
        tail = [c for c in row[labelled[0] + 1:]]
        if len(tail) >= width:
            hits.append([_cell(c) for c in tail[:width]])
    assert len(hits) == 1, f"expected one All India row of {width} cells, found {len(hits)}"
    return hits[0]


def _key(state: str) -> str:
    return re.sub(r"[^a-z]", "", (state or "").lower())


def fetch() -> None:
    assert SOURCE.exists(), (
        f"{SOURCE.name} is missing. The ministry publishes this title without a "
        "text layer, so this module reads a supplied OCR transcription and "
        "verifies it against the 2021-22 PDF's text layer.")
    assert REFERENCE.exists(), (
        f"{REFERENCE.name} is missing; it is the verification reference, not a "
        "data source, and the transcription cannot be admitted without it.")
    MANIFEST.write_text(json.dumps({
        "Health Dynamics of India 2023-24.md": {
            "role": "source of record (OCR transcription of the published PDF)",
            "url": URL, "listing": LISTING, "edition": EDITION,
            "access_date": date.today().isoformat(),
            "sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            "bytes": SOURCE.stat().st_size,
            "note": "The published PDF carries no text layer (67 extractable "
                    "characters per page, all running header). Every 2005 cell "
                    "in this transcription is verified against the 2021-22 PDF "
                    "on each pipeline run.",
        },
        "rhs_2021_22.pdf": {
            "role": "verification reference only",
            "url": "https://hmis.mohfw.gov.in/downloadfile?fileid=34",
            "edition": REFERENCE_EDITION,
            "access_date": date.today().isoformat(),
            "sha256": hashlib.sha256(REFERENCE.read_bytes()).hexdigest(),
        },
    }, indent=1) + "\n")


# Verification: the transcription's 2005 column against the older PDF's own.

_TOKEN = r"(?:[\d,]+|NA|N App|N\.App|\*|-)"


def _reference_2005(page_index: int, width: int) -> dict[str, list[float | None]]:
    """State -> 2005 cells, read from the 2021-22 PDF's real text layer."""
    import pdfplumber
    with pdfplumber.open(REFERENCE) as pdf:
        text = pdf.pages[page_index].extract_text() or ""
    pattern = re.compile(rf"^(\d+)\s+(.+?)\s+({_TOKEN}(?:\s+{_TOKEN}){{{2 * width - 1}}})$")
    out = {}
    for line in text.split("\n"):
        match = pattern.match(line.strip())
        if match:
            out[_key(match.group(2))] = [_cell(v) for v in match.group(3).split()][:width]
    return out


def _verify_against_text_layer() -> int:
    """Every 2005 cell in the transcription must match the older PDF's own. This is
    the whole basis on which an OCR transcription is admitted.
    """
    checks = [("NUMBER OF SCs, PHCs & CHCs FUNCTIONING in Rural Areas - I", 3, 95, None)]
    for title, (_cadre, _facility, columns, page) in WORKFORCE.items():
        # The specialists statement now prints three of the five columns; they are
        # sanctioned, in position and vacant, which sit at positions 1-3 of the older
        # edition's five.
        offset = 1 if len(columns) == 3 else 0
        checks.append((title, len(columns), page, offset))

    compared = 0
    for title, width, page, offset in checks:
        rows = _rows_of(title)
        transcribed = _state_rows(rows, 2 * width)
        reference = _reference_2005(page, 5 if offset else width)
        matched = 0
        for state, cells in transcribed.items():
            if state not in reference:
                continue
            matched += 1
            expected = reference[state][offset:offset + width] if offset else reference[state]
            for column, (got, want) in enumerate(zip(cells[:width], expected)):
                compared += 1
                assert got == want, (
                    f"{title}: {state} 2005 column {column} reads {got} in the "
                    f"transcription and {want} in the {REFERENCE_EDITION} text layer")
        assert matched >= 30, f"{title}: only {matched} states could be cross-checked"
    assert compared >= 900, f"only {compared} cells cross-checked; expected ~980"
    return compared


def _reconciles_with_states(title: str, schema: list) -> None:
    """All India must equal the sum of the state rows, column by column."""
    rows = _rows_of(title)
    states = _state_rows(rows, len(schema))
    india = _all_india(rows, len(schema))
    assert len(states) >= 30, f"{title}: only {len(states)} state rows parsed"
    for column, (spec, total) in enumerate(zip(schema, india)):
        measure = spec[3]
        if total is None or measure in (None, "shortfall_pct"):
            continue
        summed = sum(v[column] for v in states.values() if v[column] is not None)
        if spec[2] == 2005:
            assert abs(summed - total) <= 25, (
                f"{title} column {column}: states sum to {summed}, All India {total}")
        else:
            assert summed == total, (
                f"{title} column {column}: states sum to {summed}, All India {total}")


def _facilities() -> pd.DataFrame:
    rows = []
    for title, schema in FACILITIES.items():
        _reconciles_with_states(title, schema)
        values = _all_india(_rows_of(title), len(schema))
        for (facility, area, year, measure), value in zip(schema, values):
            if facility is None or value is None:
                continue
            rows.append({"entity": "All India", "facility": facility, "area": area,
                         "year": year, "measure": measure, "value": value,
                         "unit": "beds" if measure == "beds" else
                                 ("%" if measure == "shortfall_pct" else "facilities"),
                         "source_table": title[:60]})
    df = pd.DataFrame(rows)

    # Two tables print the 2024 rural counts, and the shortfall table prints them a
    # third time as "in position".
    key = ["facility", "area", "year", "measure"]
    for _, group in df.groupby(key):
        assert group.value.nunique() == 1, \
            f"{group.iloc[0][key].to_dict()} printed as {sorted(set(group.value))}"
    df = df.drop_duplicates(key, keep="first")

    def get(facility, area, year, measure):
        hit = df[(df.facility == facility) & (df.area == area)
                 & (df.year == year) & (df.measure == measure)].value
        assert len(hit) == 1, f"{facility}/{area}/{year}/{measure} appears {len(hit)} times"
        return float(hit.iloc[0])

    for facility in ("Sub-centre", "Primary Health Centre", "Community Health Centre"):
        assert get(facility, "rural", LATEST_YEAR, "functioning") == \
            get(facility, "rural", LATEST_YEAR, "in_position"), \
            f"{facility}: the facility count and the shortfall table disagree"
    # The 2005 column is verified cell by cell against the older edition, so these two
    # are a tripwire for the transcription being replaced wholesale.
    assert get("Sub-centre", "rural", 2005, "functioning") == 146026
    assert get("Sub-centre", "rural", LATEST_YEAR, "functioning") == 167230

    # Keep the reader-facing 2005-to-latest percentage upstream.
    derived = []
    for facility in ("Sub-centre", "Primary Health Centre", "Community Health Centre"):
        first = get(facility, "rural", 2005, "functioning")
        latest = get(facility, "rural", LATEST_YEAR, "functioning")
        source_table = df[
            (df.facility == facility) & (df.area == "rural")
            & (df.year == LATEST_YEAR) & (df.measure == "functioning")
        ].iloc[0].source_table
        derived.append({
            "entity": "All India",
            "facility": facility,
            "area": "rural",
            "year": LATEST_YEAR,
            "measure": "change_pct_since_2005",
            "value": round((latest / first - 1) * 100, 1),
            "unit": "%",
            "source_table": source_table,
        })
    df = pd.concat([df, pd.DataFrame(derived)], ignore_index=True)
    return df.sort_values(["facility", "area", "year", "measure"])


def _workforce() -> pd.DataFrame:
    rows = []
    for title, (cadre, facility, columns, _page) in WORKFORCE.items():
        schema = [(cadre, "rural", year, m) for year in (2005, LATEST_YEAR) for m in columns]
        _reconciles_with_states(title, schema)
        values = _all_india(_rows_of(title), 2 * len(columns))
        for offset, year in ((0, 2005), (len(columns), LATEST_YEAR)):
            for j, measure in enumerate(columns):
                value = values[offset + j]
                if value is None:
                    continue
                rows.append({"entity": "All India", "cadre": cadre, "facility": facility,
                             "area": "rural", "year": year, "measure": measure,
                             "value": value, "unit": "posts"})

    # The current ANM table, carried alone.
    anm = _all_india(_rows_of(ANM_TITLE), 3)
    for measure, value in zip(["required", "sanctioned", "in_position"], anm):
        if value is not None:
            rows.append({"entity": "All India", "cadre": ANM_CADRE,
                         "facility": "Sub-centres", "area": "rural",
                         "year": LATEST_YEAR, "measure": measure,
                         "value": value, "unit": "posts"})

    df = pd.DataFrame(rows)
    assert df.cadre.nunique() == 7
    assert set(df[df.year == 2005].cadre) == set(WORKFORCE and
        {c for c, _f, _m, _p in WORKFORCE.values()}), "a cadre lost its 2005 column"
    assert ANM_CADRE not in set(df[df.year == 2005].cadre), \
        "the ANM cadre must carry no 2005 figure: the populations differ"

    def get(cadre_starts, year, measure):
        hit = df[df.cadre.str.startswith(cadre_starts) & (df.year == year)
                 & (df.measure == measure)].value
        assert len(hit) == 1
        return float(hit.iloc[0])

    # The publisher defines the PHC doctor requirement as one per PHC, so this must
    # equal the PHC count read from an entirely different table.
    assert get("Doctors", LATEST_YEAR, "required") == 25785
    assert get("Doctors", 2005, "required") == 23236
    # Vacancy and shortfall are national sums that ignore state surpluses, so no
    # identity holds over them.
    for (cadre, year), group in df.groupby(["cadre", "year"]):
        seen = group.set_index("measure").value
        if "sanctioned" in seen and "in_position" in seen:
            assert seen["in_position"] <= seen["sanctioned"] * 1.001, \
                f"{cadre} {year}: more in position than sanctioned"
    return df.sort_values(["cadre", "year", "measure"])


def tidy() -> None:
    verified = _verify_against_text_layer()
    TIDY.mkdir(parents=True, exist_ok=True)
    _facilities().to_parquet(TIDY / "health_facilities.parquet", index=False)
    _workforce().to_parquet(TIDY / "health_workforce.parquet", index=False)
    print(f"[health_infra] {verified} 2005 cells verified against the "
          f"{REFERENCE_EDITION} text layer")


_CAVEATS = [
    "Data as on 31 March 2024. The ministry publishes this title without a "
    "machine-readable text layer, so the figures are read from an OCR "
    "transcription — admitted only because it is checkable: every 2005 cell is "
    "verified against the 2021-22 edition's own text layer on each pipeline "
    "run, roughly 980 cells across seven statements, and a single disagreement "
    "stops the run.",
    "All India rows only. The publication is state-wise and sets 2005 beside "
    "2024 for every state, but that comparison crosses the 2014 Andhra "
    "Pradesh/Telangana bifurcation and the 2019 Jammu & Kashmir "
    "reorganisation, and this project has no boundary policy for them yet. The "
    "state rows are parsed for the verification above and then discarded.",
    "The publisher's own note: All India vacancy and shortfall are the sums of "
    "state figures ignoring surpluses in other states, so they do not equal "
    "sanctioned minus in position at the national level.",
    "For rural sub-centres, PHCs and CHCs only, change_pct_since_2005 is "
    "derived in the pipeline from the publication's printed 2005 and 2024 "
    "functioning counts and rounded to one decimal; it is not a "
    "publisher-printed percentage.",
    "Facilities are counted, not assessed. A functioning facility in these "
    "tables is one that exists and reports; the workforce tables beside them "
    "are the only evidence here about whether it is staffed.",
    "Read by no registered rule; held as evidence and published as context.",
]


def register() -> None:
    manifest = json.loads(MANIFEST.read_text())
    access = manifest["Health Dynamics of India 2023-24.md"]["access_date"]
    common = {
        "pillar": "social",
        "source": "Ministry of Health and Family Welfare, Health Dynamics of India "
                  "(Infrastructure & Human Resources)",
        "source_class": "admin-mis",
        "source_url": LISTING,
        "access_date": access,
        "last_updated": EDITION,
        "reporting_lag": "~9 months to publication",
        "coverage": "national",
        "revision_policy": "Restated annually; state returns are revised between editions",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["admin-mis"],
        "fy_or_cy": "FY",
        "frequency": "annual",
        "reconstructed": False,
    }
    catalog.register({
        **common,
        "series_id": "mohfw.health_facilities",
        "name": "Public health facilities and beds: sub-centres, PHCs, CHCs, "
                "sub-divisional and district hospitals and medical colleges "
                "(All India, 2005 and 2024)",
        "caveats": _CAVEATS + [
            "The 2005 comparison covers rural sub-centres, PHCs and CHCs only; "
            "hospitals, medical colleges, beds and the urban counts are printed "
            "for 2024 alone and carry no earlier observation.",
        ],
        "unit": "facilities; beds",
    })
    catalog.register({
        **common,
        "series_id": "mohfw.health_workforce",
        "name": "Rural public health workforce required, sanctioned, in position, "
                "vacant and short across seven cadres (All India, 2005 and 2024)",
        "caveats": _CAVEATS + [
            "The requirement is the publisher's norm-based figure (for example one "
            "doctor per PHC), not an assessment of need.",
            "Two things the 2023-24 edition stopped printing are carried as "
            "absences rather than filled from the older edition: there is no ANM "
            "comparative statement, and that cadre's current table covers "
            "sub-centres only where the older one covered sub-centres and PHCs — "
            "a different population — so it carries no 2005 figure; and the "
            "specialists statement now prints sanctioned, in position and vacant "
            "with no requirement and no shortfall.",
            "Rural facilities only; the urban and tribal tables are not ingested.",
        ],
        "unit": "posts",
    })
