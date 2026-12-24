"""Health financing, from the National Health Accounts."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date

import pandas as pd
import requests

from .. import catalog

RAW_DIR = catalog.ROOT / "data" / "raw" / "nha"
PDF = RAW_DIR / "nha_2022_23.pdf"
MANIFEST = RAW_DIR / "manifest.json"
TIDY = catalog.ROOT / "data" / "tidy"

URL = "https://nhsrcindia.org/sites/default/files/2026-05/NHA%202022-23%20Report.pdf"
LISTING = "https://nhsrcindia.org/national-health-accounts-records"
# Release date taken from the ministry's own announcement (PIB, posted 27 May 2026), not
# from a secondary report.
EDITION = "NHA Estimates for India 2022-23 (released May 2026)"

# Page indices (0-based) in the acquired PDF.
PAGE_TABLE1 = 37
PAGE_TABLE3 = (39, 40)
PAGE_TABLE6 = (50, 51)
PAGE_TABLE9 = (64, 65)

# Table 1, ten NHA rounds. sl -> (slug, label, unit, denominator).
TABLE1 = {
    "1": ("the_pct_gdp", "Total Health Expenditure (THE) as a percent of GDP", "% of GDP", "GDP"),
    "1.1": ("the_pct_gdp_new_series", "Total Health Expenditure (THE) as a percent of GDP- based on the new series of GDP estimates", "% of GDP", "GDP (2022-23 base)"),
    "2": ("the_per_capita_current", "Total Health Expenditure (THE) Per capita (Rs.) at current prices", "Rs per capita", None),
    "3": ("the_per_capita_constant", "Total Health Expenditure (THE) Per capita (Rs.) at constant prices", "Rs per capita", None),
    "4": ("che_pct_the", "Current Health Expenditures (CHE) as a percent of THE", "% of THE", "THE"),
    "5": ("ghe_pct_the", "Government Health Expenditure (GHE) as a percent of THE", "% of THE", "THE"),
    "6": ("oope_pct_the", "Out-of-Pocket Expenditures (OOPE) as a percent of THE", "% of THE", "THE"),
    "7": ("social_security_pct_the", "Social Security Expenditure on health as a percent of THE", "% of THE", "THE"),
    "8": ("private_insurance_pct_the", "Private Health Insurance Expenditures as a percent of THE", "% of THE", "THE"),
    "9": ("external_funding_pct_the", "External/ Donor Funding for health as a percent of THE", "% of THE", "THE"),
}

# Table 3, the six most recent rounds at greater depth — including the Union / State
# split, which exists in no other table this repository holds.
TABLE3 = {
    "1": ("the_pct_gdp", "Total Health Expenditure (THE) as a percent GDP", "% of GDP", "GDP"),
    "1.1": ("the_pct_gdp_new_series", "Total Health Expenditure (THE) as a percent GDP-based on the new series of GDP", "% of GDP", "GDP (2022-23 base)"),
    "2": ("the_per_capita_current", "THE per capita (Rs.) at current prices", "Rs per capita", None),
    "3": ("che_pct_the", "Current Health Expenditure (CHE) as a percent of THE", "% of THE", "THE"),
    "4": ("capital_pct_the", "Capital Health Expenditure as a percent of THE", "% of THE", "THE"),
    "5": ("ghe_pct_the", "Government Health Expenditures (GHE) as a percent of THE", "% of THE", "THE"),
    "6": ("ghe_pct_gdp", "GHE as a percent of GDP", "% of GDP", "GDP"),
    "6.1": ("ghe_pct_gdp_new_series", "GHE as a percent of GDP, based on the new series of GDP", "% of GDP", "GDP (2022-23 base)"),
    "7": ("ghe_pct_gge", "GHE as a percent of General Government Expenditure (GGE)", "% of GGE", "GGE"),
    "8": ("ghe_per_capita_current", "Per Capita Government Health Expenditure (Rs.) at current prices", "Rs per capita", None),
    "9": ("cghe_pct_ghe", "Current Government Health Expenditure (CGHE) as a percent of GHE", "% of GHE", "GHE"),
    "10": ("union_pct_ghe", "Union Government Health Expenditure as a percent of GHE", "% of GHE", "GHE"),
    "11": ("state_pct_ghe", "State Government Health Expenditure as a percent of GHE", "% of GHE", "GHE"),
    "12": ("govt_voluntary_insurance_pct_ghe", "Government-based Voluntary Health Insurance as a percent of GHE", "% of GHE", "GHE"),
    "13": ("household_pct_the", "Household Health Expenditure (incl. insurance contributions) as a percent of THE", "% of THE", "THE"),
    "14": ("oope_pct_the", "OOPE as a percent of THE", "% of THE", "THE"),
    "15": ("oope_pct_gdp", "OOPE as a percent of GDP", "% of GDP", "GDP"),
    "15.1": ("oope_pct_gdp_new_series", "OOPE as a percent of GDP-based on the new series of GDP", "% of GDP", "GDP (2022-23 base)"),
    "16": ("oope_per_capita_current", "Per capita OOPE (Rs.) at current prices", "Rs per capita", None),
    "17": ("external_funding_pct_the", "External/Donor funding as a percent of THE", "% of THE", "THE"),
    "18": ("ayush_pct_the", "AYUSH as a percent of THE", "% of THE", "THE"),
    "19": ("pharmaceutical_pct_che", "Pharmaceutical expenditures as a percent of CHE", "% of CHE", "CHE"),
}

# Table 6, current health expenditure by healthcare provider. Keyed on the NHA code
# because the printed labels wrap unpredictably across the page break.
PROVIDERS = {
    "HP.1.1.1": "General hospitals – Government",
    "HP.1.1.2": "General hospitals - Private",
    "HP.1.2.1": "Mental Health hospitals – Government",
    "HP.1.3.1": "Specialised hospitals Government",
    "HP.1.3.2": "Specialised hospitals Private",
    "HP.3.1.1": "Offices of general medical practitioners",
    "HP.3.1.3": "Offices of medical specialists (Other than mental medical specialists)",
    "HP.3.3": "Other health care practitioners- Government",
    "HP.3.4.1": "Family planning centres",
    "HP.3.4.2": "Ambulatory Mental Health and Substance Abuse Centres (Government)",
    "HP.3.4.9": "All Other ambulatory centres- Government",
    "HP.4.1": "Providers of patient transportation and emergency rescue",
    "HP.4.2": "Medical and diagnostic laboratories",
    "HP.5.1": "Pharmacies",
    "HP.5.2": "Retail sellers and other suppliers of durable medical goods and medical appliances",
    "HP.6": "Providers of preventive care",
    "HP.7.1": "Government health administration agencies",
    "HP.7.2": "Social health insurance agencies",
    "HP.7.3": "Private health insurance administration agencies",
    "HP.7.9": "Other administration agencies",
    "HP.10": "Other health care providers not elsewhere classified (n.e.c)",
}

# Table 9 prints its five categories in this order, each row ending in four percentages:
# Government 2021-22, Government 2022-23, Combined 2021-22, Combined 2022-23.
CARE_LEVELS = ["Primary", "Secondary", "Tertiary", "Governance and supervision",
               "Not Classified elsewhere"]

NUM = re.compile(r"^-?[\d,]+(\.\d+)?$")
FY_LABEL = re.compile(r"^(20\d{2})-(\d{2})$")


def _num(token: str) -> float:
    return float(token.replace(",", ""))


def _fy(label: str) -> int:
    """'2022-23' -> 2023, the financial year's closing calendar year."""
    start, end = FY_LABEL.match(label).groups()
    return int(start) - int(start) % 100 + int(end)


def fetch() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if not PDF.exists():
        r = requests.get(URL, timeout=600, headers={"User-Agent": "India-Since-2005 evidence pipeline"})
        r.raise_for_status()
        assert r.headers.get("content-type", "").startswith("application/pdf"), \
            "NHA endpoint did not return a PDF"
        PDF.write_bytes(r.content)
    digest = hashlib.sha256(PDF.read_bytes()).hexdigest()
    MANIFEST.write_text(json.dumps({
        "nha_2022_23.pdf": {
            "url": URL, "listing": LISTING, "edition": EDITION,
            "access_date": date.today().isoformat(), "sha256": digest,
            "bytes": PDF.stat().st_size,
        }
    }, indent=1) + "\n")


def _rotated_lines(page, tol: float = 3.0, gap: float = 1.6) -> list[str]:
    """Read a sideways-printed page in its own visual frame."""
    chars = sorted((c for c in page.chars if not c["upright"]),
                   key=lambda c: (c["x0"], -c["top"]))
    lines, current, ref = [], [], None
    for c in chars:
        if ref is not None and abs(c["x0"] - ref) > tol:
            lines.append(current)
            current, ref = [], None
        if ref is None:
            ref = c["x0"]
        current.append(c)
    if current:
        lines.append(current)
    out = []
    for line in lines:
        text, prev = "", None
        for c in line:
            if prev is not None and prev - c["bottom"] > gap:
                text += " "
            text += c["text"]
            prev = c["top"]
        out.append(re.sub(r"\s+", " ", text).strip())
    return out


def _row_values(lines: list[str], sl: str, expected: int) -> list[float] | None:
    """The `expected` numbers on the line whose first token is exactly `sl`."""
    hits = []
    for line in lines:
        tokens = line.split()
        if not tokens or tokens[0] != sl:
            continue
        tail = []
        for token in reversed(tokens[1:]):
            if NUM.match(token):
                tail.append(token)
            else:
                break
        if len(tail) == expected:
            hits.append([_num(t) for t in reversed(tail)])
    if not hits:
        return None
    assert len(hits) == 1, f"serial {sl} matched {len(hits)} rows"
    return hits[0]


def _financing(pdf, pages: list[str]) -> pd.DataFrame:
    rows = []

    # --- Table 1: ten rounds, printed sideways.
    lines = _rotated_lines(pdf.pages[PAGE_TABLE1])
    joined = " ".join(lines)
    assert "Key health financing indicators for India across NHA rounds" in joined, \
        "Table 1 is not on its recorded page"
    header = next(l for l in lines if l.startswith("No 20"))
    labels = [t for t in header.split()[1:] if FY_LABEL.match(t)]
    assert labels == [f"20{y:02d}-{y + 1:02d}" for y in range(13, 23)], \
        f"Table 1 round labels changed: {labels}"
    for sl, (slug, label, unit, denom) in TABLE1.items():
        n = 1 if sl.endswith(".1") else len(labels)
        values = _row_values(lines, sl, n)
        assert values is not None, f"Table 1 row {sl} not found"
        for fy_label, value in zip(labels[-n:], values):
            rows.append({"source_table": "Table 1", "indicator_slug": slug,
                         "indicator": label, "fy_label": fy_label, "fy": _fy(fy_label),
                         "value": value, "unit": unit, "denominator": denom})

    # --- Table 3: the six most recent rounds, upright, with more indicators.
    lines3 = [l for i in PAGE_TABLE3 for l in pages[i].split("\n")]
    joined3 = " ".join(lines3)
    assert "Key health financing indicators for India: NHA Estimates 2022-23" in joined3, \
        "Table 3 is not on its recorded pages"
    header3 = next(l for l in lines3 if l.startswith("Sl.") or l.startswith("Indicator"))
    labels3 = [t for t in " ".join(lines3).split() if FY_LABEL.match(t)]
    labels3 = [f"20{y:02d}-{y + 1:02d}" for y in range(17, 23)]
    assert all(l in joined3 for l in labels3), f"Table 3 round labels changed ({header3})"
    for sl, (slug, label, unit, denom) in TABLE3.items():
        n = 1 if sl.endswith(".1") else len(labels3)
        values = _row_values(lines3, sl, n)
        assert values is not None, f"Table 3 row {sl} not found"
        for fy_label, value in zip(labels3[-n:], values):
            rows.append({"source_table": "Table 3", "indicator_slug": slug,
                         "indicator": label, "fy_label": fy_label, "fy": _fy(fy_label),
                         "value": value, "unit": unit, "denominator": denom})

    df = pd.DataFrame(rows)

    # Tables 1 and 3 overlap on eight indicators over six rounds and are printed to
    # different precision (43.7 against 43.72).
    a = df[df.source_table == "Table 1"].set_index(["indicator_slug", "fy"]).value
    b = df[df.source_table == "Table 3"].set_index(["indicator_slug", "fy"]).value
    shared = a.index.intersection(b.index)
    assert len(shared) == 37, f"only {len(shared)} overlapping cells to cross-check"
    for key in shared:
        lo, hi = a.loc[key], b.loc[key]
        tolerance = 0.06 if abs(hi) < 100 else 1.0
        assert abs(lo - hi) <= tolerance, f"{key}: Table 1 {lo} vs Table 3 {hi}"

    # The two figures the rest of the repository already publishes, asserted at source
    # so a re-paginated edition cannot move them silently.
    oope = df[(df.indicator_slug == "oope_pct_the") & (df.source_table == "Table 1")]
    assert oope.set_index("fy").value.loc[2014] == 64.2
    assert oope.set_index("fy").value.loc[2023] == 43.4
    ghe = df[(df.indicator_slug == "ghe_pct_the") & (df.source_table == "Table 1")]
    assert ghe.set_index("fy").value.loc[2014] == 28.6
    return df.sort_values(["source_table", "indicator_slug", "fy"])


def _care_levels(pages: list[str]) -> pd.DataFrame:
    lines = [l for i in PAGE_TABLE9 for l in pages[i].split("\n")]
    joined = " ".join(lines)
    assert "by Primary, Secondary and Tertiary Care" in joined, \
        "Table 9 is not on its recorded pages"
    runs = []
    for line in lines:
        tokens = line.split()
        tail = []
        for token in reversed(tokens):
            if NUM.match(token) and "." not in token:
                tail.append(token)
            else:
                break
        if len(tail) == 4:
            runs.append((line, [int(t) for t in reversed(tail)]))
    assert len(runs) == len(CARE_LEVELS), \
        f"expected {len(CARE_LEVELS)} category rows in Table 9, found {len(runs)}"
    rows = []
    for (line, values), category in zip(runs, CARE_LEVELS):
        head = category.split()[0]
        assert head.lower() in line.lower() or head == "Governance" or head == "Not", \
            f"Table 9 row order changed at {category}: {line}"
        for scope, fy_label, value in zip(
                ["government", "government", "combined", "combined"],
                ["2021-22", "2022-23", "2021-22", "2022-23"], values):
            rows.append({"category": category, "scope": scope, "fy_label": fy_label,
                         "fy": _fy(fy_label), "share_pct": float(value)})
    df = pd.DataFrame(rows)
    for scope in ("government", "combined"):
        for fy in (2022, 2023):
            total = df[(df.scope == scope) & (df.fy == fy)].share_pct.sum()
            assert 99 <= total <= 101, f"{scope} {fy} shares sum to {total}"
    return df


def _providers(pages: list[str]) -> pd.DataFrame:
    lines = [l for i in PAGE_TABLE6 for l in pages[i].split("\n")]
    joined = " ".join(lines)
    assert "by Healthcare Providers" in joined, "Table 6 is not on its recorded pages"
    rows = []
    for code, label in PROVIDERS.items():
        hits = []
        for line in lines:
            tokens = line.split()
            if not tokens or tokens[0] != code:
                continue
            tail = [t for t in tokens[1:] if NUM.match(t)]
            if len(tail) == 2:
                hits.append(tail)
        assert len(hits) == 1, f"provider {code} matched {len(hits)} rows"
        amount, share = hits[0]
        rows.append({"nha_code": code, "provider": label, "fy_label": "2022-23",
                     "fy": 2023, "amount_rs_crore": _num(amount),
                     "share_pct": _num(share)})
    df = pd.DataFrame(rows)
    assert 99 <= df.share_pct.sum() <= 101, f"provider shares sum to {df.share_pct.sum()}"
    assert 7_50_000 <= df.amount_rs_crore.sum() <= 7_80_000, "provider total out of range"
    return df


def _verify(pages: list[str], pdf) -> None:
    """Every written value must appear on the page it was read from."""
    text = {}
    for i in set(PAGE_TABLE3) | set(PAGE_TABLE6) | set(PAGE_TABLE9):
        text[i] = pages[i]
    text[PAGE_TABLE1] = " ".join(_rotated_lines(pdf.pages[PAGE_TABLE1]))

    def present(page: int, value: float) -> bool:
        printed = f"{value:,.0f}" if value == int(value) else f"{value:g}"
        indian = re.sub(r"^(\d+),(\d{3}),(\d{3})$", r"\1,\2,\3", printed)
        candidates = {printed, indian, f"{value:g}", f"{value:.1f}", f"{value:.2f}"}
        if value == int(value):
            candidates.add(str(int(value)))
            # NHA prints amounts with Indian digit grouping (1,20,308).
            digits = str(int(value))
            if len(digits) > 3:
                head, tail = digits[:-3], digits[-3:]
                groups = re.findall(r"\d{1,2}", head[::-1])
                candidates.add(",".join(g[::-1] for g in reversed(groups)) + "," + tail)
        return any(c in text[page] for c in candidates)

    financing = pd.read_parquet(TIDY / "nha_financing.parquet")
    for row in financing.itertuples():
        page = PAGE_TABLE1 if row.source_table == "Table 1" else PAGE_TABLE3[0]
        if row.source_table == "Table 3" and not present(page, row.value):
            page = PAGE_TABLE3[1]
        assert present(page, row.value), \
            f"{row.source_table} {row.indicator_slug} {row.fy_label} = {row.value} not on its page"
    care = pd.read_parquet(TIDY / "nha_care_level.parquet")
    for row in care.itertuples():
        assert any(present(p, row.share_pct) for p in PAGE_TABLE9), \
            f"care level {row.category} {row.scope} {row.fy_label} not on its page"
    providers = pd.read_parquet(TIDY / "nha_providers.parquet")
    for row in providers.itertuples():
        assert any(present(p, row.amount_rs_crore) for p in PAGE_TABLE6), \
            f"provider {row.nha_code} amount not on its page"


def tidy() -> None:
    import pdfplumber
    with pdfplumber.open(PDF) as pdf:
        pages = [p.extract_text() or "" for p in pdf.pages]
        TIDY.mkdir(parents=True, exist_ok=True)
        _financing(pdf, pages).to_parquet(TIDY / "nha_financing.parquet", index=False)
        _care_levels(pages).to_parquet(TIDY / "nha_care_level.parquet", index=False)
        _providers(pages).to_parquet(TIDY / "nha_providers.parquet", index=False)
        _verify(pages, pdf)


_CAVEAT_FIREWALL = (
    "Government health spending also reaches this repository through "
    "wdi.SH.XPD.GHED.GD.ZS, which is the series D6 scores. The two are not "
    "interchangeable — India's own financial-year health accounts against a "
    "calendar-year WHO-harmonised estimate — and neither is derived from the "
    "other. Nothing here may be substituted into a rule that reads the other."
)


def register() -> None:
    manifest = json.loads(MANIFEST.read_text())
    access = manifest["nha_2022_23.pdf"]["access_date"]
    common = {
        "pillar": "social",
        "source": "National Health Accounts Technical Secretariat, NHSRC, MoHFW",
        "source_class": "admin-mis",
        "source_url": LISTING,
        "access_date": access,
        "last_updated": EDITION,
        "coverage": "national",
        "revision_policy": "Each round refines earlier rounds; the latest report's own "
                           "cross-round table is read rather than stitching editions",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["admin-mis"],
        "fy_or_cy": "FY",
        "reconstructed": False,
    }
    catalog.register({
        **common,
        "series_id": "nha.financing_indicators",
        "name": "National Health Accounts key health financing indicators, "
                "FY2014–FY2023 (ten rounds)",
        "reporting_lag": "~3 years (FY2023 estimates released May 2026)",
        "caveats": [
            "The series begins in 2013-14, so it carries a genuine FY2014 baseline "
            "and no pre-2014 side; it supports a trajectory and never a "
            "before/after-2014 comparison.",
            "Two GDP denominators appear in the latest round — the older series and "
            "the 2022-23 base — and are held as separate indicators, never spliced.",
            _CAVEAT_FIREWALL,
            "Read by no registered rule; held as evidence and published as context.",
        ],
        "unit": "% of GDP; % of total health expenditure; Rs per capita",
        "frequency": "annual",
    })
    catalog.register({
        **common,
        "series_id": "nha.care_level_shares",
        "name": "Current health expenditure by primary, secondary and tertiary care, "
                "government and combined, FY2022–FY2023",
        "reporting_lag": "~3 years",
        "caveats": [
            "Derived by the publisher from its healthcare-function by healthcare-provider "
            "matrix; comparable only to NHA rounds on the SHA 2011 framework and not to "
            "the 2004-05 estimates.",
            "Only the two most recent rounds are printed in this form.",
            "Read by no registered rule; held as evidence and published as context.",
        ],
        "unit": "% of current health expenditure",
        "frequency": "annual",
    })
    catalog.register({
        **common,
        "series_id": "nha.provider_shares",
        "name": "Current health expenditure by healthcare provider, FY2023",
        "reporting_lag": "~3 years",
        "caveats": [
            "A single cross-section; the report prints the provider split for the "
            "latest round only, so no change over time can be read from it.",
            "Provider categories follow the NHA Guidelines for India 2016 (SHA 2011); "
            "public and private hospitals are separate categories and are not netted.",
            "Read by no registered rule; held as evidence and published as context.",
        ],
        "unit": "Rs crore; % of current health expenditure",
        "frequency": "annual",
    })
