"""Monthly GST collections, from PIB releases and GST portal PDFs."""
from __future__ import annotations

import json
import re
import html as html_
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from .. import catalog

RAW_DIR = catalog.ROOT / "data" / "raw" / "gst"
MANIFEST = RAW_DIR / "manifest.json"
TIDY = catalog.ROOT / "data" / "tidy" / "gst_monthly.parquet"
TIDY_STATE = catalog.ROOT / "data" / "tidy" / "gst_state_monthly.parquet"

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
MON_NUM = {m: i + 1 for i, m in enumerate(MONTHS)}

# PIB new-site releases (self-describing: month/figure parsed from the page).
PIB_PRIDS = [
    1530774, 1534062, 1540999, 1544734, 1548032, 1551479, 1554392, 1558060,
    1562405, 1563556, 1569911, 1571397, 1573094, 1576485, 1581093, 1583793,
    1589950, 1594406, 1598153, 1601435, 1604798, 1609919, 1635572, 1642870,
    1650411, 1660608, 1669239, 1677332, 1685332, 1693779, 1701723, 1708930,
    1715314, 1724696, 1733074, 1741231, 1751048, 1759881, 1768437, 1776730,
    1786774, 1793877, 1802040, 1812315, 1838523, 1846881, 1855967, 1864082,
    1872591, 1880243, 1887876, 1895180, 1903336, 1912850, 1921186, 1929031,
    1936636, 1954077, 1962701, 1973731, 1981642, 1992123, 2000957, 2010615,
    2016802, 2019262, 2022459,
]
# Feb-2019 and Sep-2019 releases exist only on the old PIB site.
PIB_RELIDS = [189126, 193544]
# Months whose PIB page is gone; GST Council mirrors the release PDF.
GSTCOUNCIL = {
    "gstcouncil_apr2022.pdf": "https://gstcouncil.gov.in/sites/default/files/2024-02/gst_revenue_collection_april2022.pdf",
    "gstcouncil_may2022.pdf": "https://gstcouncil.gov.in/sites/default/files/2024-02/gst_revenue_collection_may2022.pdf",
    "gstcouncil_jul2023.pdf": "https://gstcouncil.gov.in/sites/default/files/2024-02/revenue-collection-july-2023.pdf",
}
# GST-portal era: (year, month) -> filename on tutorial.gst.gov.in/downloads/news/
PORTAL_PDFS = {
    (2024, 6): "revenue_report_jun24.pdf",
    (2024, 7): "approved_monthly_gst_data_for_publishing_july_2024.pdf",
    (2024, 8): "revenue_report_aug24.pdf",
    (2024, 9): "revenue_report_sep24.pdf",
    (2024, 10): "revenue_report_oct24.pdf",
    (2024, 11): "approved_monthly_gst_data_for_publishing_nov_2024.pdf",
    (2024, 12): "approved_monthly_gst_data_for_publishing_dec_2024.pdf",
    (2025, 1): "approved_monthly_gst_data_for_publishing_jan_2025.pdf",
    (2025, 2): "approved_monthly_gst_data_for_publishing_feb%202025.pdf",
    (2025, 3): "approved_monthly_gst_data_for_publishing_mar_2025.pdf",
    (2025, 4): "approved_monthly_gst_data_for_publishing_apr_2025.pdf",
    (2025, 5): "approved_monthly_gst_data_for_publishing_may_2025.pdf",
    (2025, 6): "approved_monthly_gst_data_for_publishing_june_2025.pdf",
    (2025, 7): "approved_monthly_gst_data_for_publishing_july_2025.pdf",
    (2025, 8): "approved_monthly_gst_data_for_publishing_aug_2025.pdf",
    (2025, 9): "approved_monthly_gst_data_for_publishing_sep_2025.pdf",
    (2025, 10): "net_revvenue_gst_oct_2025.pdf",
    (2025, 11): "approved_monthly_gst_revenue_data_for_publishing_nov_2025_final.pdf",
    (2025, 12): "monthly_gst_data_for_publishing_dec_2025_final_01jan2026.pdf",
    (2026, 1): "final_approved_monthly_gst_data_for_publishing_jan_2026_01022026.pdf",
    (2026, 2): "final_approved_monthly_gst_data_for_website_feb_2026_01032026.pdf",
    (2026, 3): "monthly_gst_data_for_mar_2026_for_publishing_final.pdf",
    (2026, 4): "for_publishing_monthly_gst_data_for_apr_2026.pdf",
    (2026, 5): "final_monthly_gst_data_for_may_2026_for_publishing.pdf",
}
SERIES_START, SERIES_END = (2017, 8), max(PORTAL_PDFS)


def _get(url: str, sess: requests.Session) -> requests.Response:
    r = sess.get(url, timeout=60)
    r.raise_for_status()
    return r


def fetch() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    s = requests.Session()
    s.headers["User-Agent"] = "India-Since-2005 evidence pipeline"
    today = date.today().isoformat()

    def need(local: str, url: str, pdf: bool = False) -> None:
        out = RAW_DIR / local
        if not out.exists():
            r = _get(url, s)
            if pdf:
                assert r.content[:4] == b"%PDF", f"{local}: not a PDF"
                out.write_bytes(r.content)
            else:
                assert len(r.text) > 5000, f"{local}: suspiciously small page"
                out.write_text(r.text)
        manifest.setdefault(local, {"url": url, "access_date": today})

    for prid in PIB_PRIDS:
        need(f"pib_{prid}.html", f"https://pib.gov.in/Pressreleaseshare.aspx?PRID={prid}")
    for relid in PIB_RELIDS:
        need(f"pib_relid_{relid}.html",
             f"https://archive.pib.gov.in/newsite/PrintRelease.aspx?relid={relid}")
    for local, url in GSTCOUNCIL.items():
        need(local, url, pdf=True)
    for (y, m), name in PORTAL_PDFS.items():
        need(f"gstportal_{y}_{m:02d}.pdf",
             f"https://tutorial.gst.gov.in/downloads/news/{name}", pdf=True)
    MANIFEST.write_text(json.dumps(manifest, indent=1))


def _num(s: str) -> float:
    return float(s.replace(",", "").replace(" ", ""))


def _body(text: str) -> str:
    return re.sub(r"\s+", " ", html_.unescape(re.sub(r"<[^>]+>", " ", text)))


AMT = r"[₹R][sS]?\.? {0,3}([\d][\d, ]{4,10}) ?crore"
MONTH_PAT = "|".join(MONTHS)


def _parse_release_text(body: str) -> tuple[int, int, float] | None:
    """(year, month, gross ₹ crore) from a PIB-release-style text, handling the
    phrasing drift across 2018-2024.
    """
    pats = [
        rf"gross GST [Rr]evenue collected (?:in|during|for) (?:the month of )?"
        rf"({MONTH_PAT})[’',]? ?(\d{{4}}).{{0,40}}?{AMT}",
        rf"{AMT} (?:of )?gross GST [Rr]evenue collected (?:for|in) (?:the month of )?"
        rf"({MONTH_PAT})[’',]? ?(\d{{4}})",
        rf"GST [Rr]evenue collection of ?{AMT} for the month of ({MONTH_PAT}),? (\d{{4}})",
        rf"[Gg]ross GST revenue collected for ({MONTH_PAT})[’',]? ?(\d{{4}}) is {AMT}",
    ]
    for i, pat in enumerate(pats):
        m = re.search(pat, body, re.IGNORECASE)
        if m:
            g = m.groups()
            mon, yr, amt = (g[0], g[1], g[2]) if g[0].title() in MONTHS else (g[1], g[2], g[0])
            return int(yr), MON_NUM[mon.title()], _num(amt)
    # Fallback: month from the title, gross = sum of the first CGST/SGST/IGST/ Cess
    # breakdown (2024-era releases lead with a rounded lakh-crore figure).
    tm = (re.search(rf"Breakdown of ({MONTH_PAT}),? ?(\d{{4}})", body)
          or re.search(rf"({MONTH_PAT})[’',]? ?(\d{{4}})", body[:600]))
    comp = re.search(
        rf"\(CGST\):? ?{AMT}.{{0,80}}?\(SGST\):? ?{AMT}.{{0,80}}?"
        rf"\(IGST\):? ?{AMT}.{{0,120}}?Cess:? ?{AMT}", body)
    if tm and comp:
        return (int(tm.group(2)), MON_NUM[tm.group(1)],
                sum(_num(x) for x in comp.groups()))
    return None


def _parse_ls_table(body: str) -> list[dict]:
    """PRID 1563556: Lok Sabha answer with the FY2017-18 / FY2018-19 month table (the
    only official per-month record of the pre-May-2018 era).
    """
    seg = body[body.find("Month-Wise"):]
    rows = []
    for mon in MONTHS[3:] + MONTHS[:3]:  # April..March order in the table
        m = re.search(rf"{mon} (--|[\d,]+) (--|[\d,]+)", seg)
        assert m, f"1563556: month row {mon} missing"
        fy_month = MON_NUM[mon]
        for col, fy_start in ((1, 2017), (2, 2018)):
            v = m.group(col)
            if v != "--":
                cal_year = fy_start if fy_month >= 4 else fy_start + 1
                rows.append({"year": cal_year, "month": fy_month,
                             "gross_crore": _num(v), "source_ref": "pib_1563556"})
    return rows


def _parse_portal_pdf(path: Path) -> tuple[float, float | None, float]:
    """(gross current month, net current month, gross same month last year) from a
    GST-portal monthly PDF.
    """
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        text = pdf.pages[0].extract_text()
    def row(label: str) -> list[float] | None:
        for line in text.splitlines():
            if line.startswith(label):
                raw = line[len(label):].split()
                # Repair extraction glitches that split a number ("1 ,88,172", "1
                # 2,74,442"): a 1-2 digit token followed by a comma-bearing token is a
                # broken prefix, not a column of its own.
                toks: list[str] = []
                for t in raw:
                    if toks and "," in t and re.fullmatch(r"\d{1,2}", toks[-1]):
                        toks[-1] += t
                    else:
                        toks.append(t)
                vals = [_num(t) for t in toks
                        if "%" not in t and re.fullmatch(r"[\d,]{4,}", t)]
                if len(vals) >= 2:
                    return vals
        return None
    gross = row("Total Gross GST Revenue")
    assert gross, f"{path.name}: gross row not found"
    net = row("Total Net GST Revenue")
    return gross[1], (net[1] if net else None), gross[0]


STATE_ROW = re.compile(r"^([A-Z][A-Za-z .&]+?) ([\d,]+) ([\d,]+) (-?[\d.]+%)$")


def _parse_state_page(path: Path) -> list[tuple[str, float, float]] | None:
    """[(state, same month last year, current month)] from the 'State-wise growth of
    GST Revenues' table, or None when the edition does not carry it.
    """
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if "State-wise growth of GST Revenues" not in text:
                continue
            rows = [m.groups() for line in text.splitlines()
                    if (m := STATE_ROW.match(line))]
            if not rows:  # heading present but not the 3-column gross layout
                return None
            out = [(name, _num(prev), _num(cur)) for name, prev, cur, _ in rows]
            names = [n for n, *_ in out]
            assert "Grand Total" in names and len(out) >= 35, f"{path.name}: short state table"
            total = dict((n, c) for n, _, c in out)["Grand Total"]
            state_sum = sum(c for n, _, c in out if n != "Grand Total")
            assert abs(state_sum - total) / total < 0.01, f"{path.name}: state sum mismatch"
            return out
    return None


def tidy() -> None:
    rows: list[dict] = []
    for f in sorted(RAW_DIR.glob("pib_*.html")):
        body = _body(f.read_text(errors="ignore"))
        if "1563556" in f.name:
            rows += _parse_ls_table(body)
            continue
        parsed = _parse_release_text(body)
        assert parsed, f"{f.name}: no gross-collection sentence found"
        y, m, v = parsed
        rows.append({"year": y, "month": m, "gross_crore": v, "source_ref": f.stem})
        if "1635572" in f.name:  # June-2020 release carries the COVID months
            for mon, num in (("April", 4), ("May", 5)):
                mm = re.search(rf"month of {mon} was Rs\.? ?([\d,]+) ?crore", body)
                assert mm, f"1635572: {mon} 2020 figure missing"
                rows.append({"year": 2020, "month": num,
                             "gross_crore": _num(mm.group(1)), "source_ref": f.stem})

    import pdfplumber
    for local in GSTCOUNCIL:
        with pdfplumber.open(RAW_DIR / local) as pdf:
            text = re.sub(r"\s+", " ", " ".join(p.extract_text() or "" for p in pdf.pages))
        parsed = _parse_release_text(text)
        assert parsed, f"{local}: no gross-collection sentence found"
        y, m, v = parsed
        rows.append({"year": y, "month": m, "gross_crore": v, "source_ref": local})

    prev_checks = []
    for (y, m), _name in sorted(PORTAL_PDFS.items()):
        gross, net, prev = _parse_portal_pdf(RAW_DIR / f"gstportal_{y}_{m:02d}.pdf")
        rows.append({"year": y, "month": m, "gross_crore": gross,
                     "net_crore": net, "source_ref": f"gstportal_{y}_{m:02d}"})
        # From the Nov-2025 edition the PDFs restate the year-ago month ex-cess
        # (compensation cess abolished Sep 2025) - not comparable.
        if (y, m) < (2025, 11):
            prev_checks.append(((y - 1, m), prev))

    df = pd.DataFrame(rows)
    # A month can appear in several releases (its own + year-to-date ones); values must
    # agree, then keep one.
    dup = df.groupby(["year", "month"]).gross_crore.agg(["min", "max", "count"])
    disagree = dup[(dup["max"] - dup["min"]) > dup["max"] * 0.001]
    assert disagree.empty, f"conflicting duplicates:\n{disagree}"
    df = (df.sort_values("source_ref").groupby(["year", "month"], as_index=False).last())

    # Continuity Aug 2017 - May 2026, values in a sane band.
    idx = set(zip(df.year, df.month))
    y, m = SERIES_START
    while (y, m) <= SERIES_END:
        assert (y, m) in idx, f"gap in GST series at {y}-{m:02d}"
        m += 1
        if m == 13:
            y, m = y + 1, 1
    assert df.gross_crore.between(30_000, 300_000).all()
    # The portal PDFs restate the same month last year - cross-check ours (small
    # revisions tolerated).
    ser = {(r.year, r.month): r.gross_crore for r in df.itertuples()}
    for key, prev in prev_checks:
        if key in ser and prev:
            assert abs(ser[key] - prev) / prev < 0.02, f"prev-year mismatch at {key}"

    df["fy"] = df.year + (df.month >= 4)
    df = df.sort_values(["year", "month"])[
        ["fy", "year", "month", "gross_crore", "net_crore", "source_ref"]]
    TIDY.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(TIDY, index=False)

    # State-wise gross domestic collections (excludes GST on imports) from the same
    # portal PDFs.
    state_rows: list[dict] = []
    prev_state: dict[tuple[int, int, str], float] = {}
    for (y, m), _name in sorted(PORTAL_PDFS.items()):
        parsed = _parse_state_page(RAW_DIR / f"gstportal_{y}_{m:02d}.pdf")
        if parsed is None:
            continue
        basis = "ex_cess" if (y, m) >= (2025, 11) else "incl_cess"
        for state, prev, cur in parsed:
            state_rows.append({"year": y, "month": m, "state": state,
                               "gross_domestic_crore": cur, "basis": basis,
                               "source_ref": f"gstportal_{y}_{m:02d}"})
            if basis == "incl_cess":
                prev_state[(y - 1, m, state)] = prev
    sdf = pd.DataFrame(state_rows)
    # Same-basis cross-check: a month restated in the next year's edition must match
    # what that month's own edition published (small revisions tolerated).
    cur_map = {(r.year, r.month, r.state): r.gross_domestic_crore
               for r in sdf[sdf.basis == "incl_cess"].itertuples()}
    checked = 0
    for key, prev in prev_state.items():
        if key in cur_map and prev and cur_map[key] > 50:
            assert abs(cur_map[key] - prev) / prev < 0.05, f"state prev-year mismatch at {key}"
            checked += 1
    # Jul-Oct 2025 editions restate Jul-Oct 2024, the only same-basis overlap.
    assert checked > 100, f"too few state cross-checks ({checked})"
    months = sorted(set(zip(sdf.year, sdf.month)))
    assert months[0] == (2024, 7) and (2025, 10) in months, "state panel coverage drift"
    sdf["fy"] = sdf.year + (sdf.month >= 4)
    sdf = sdf.sort_values(["year", "month", "state"])[
        ["fy", "year", "month", "state", "gross_domestic_crore", "basis", "source_ref"]]
    sdf.to_parquet(TIDY_STATE, index=False)


def register() -> None:
    manifest = json.loads(MANIFEST.read_text())
    access = max(e["access_date"] for e in manifest.values())
    catalog.register({
        "series_id": "gst.monthly_gross",
        "name": "Gross GST collections, monthly (Aug 2017 - May 2026); net-of-refunds from Jun 2024",
        "pillar": "economy",
        "source": "Ministry of Finance / CBIC: PIB monthly releases, Lok Sabha answer, GST-portal monthly PDFs",
        "source_class": "admin-mis",
        "source_url": "https://pib.gov.in/Pressreleaseshare.aspx?PRID=1563556",
        "access_date": access,
        "last_updated": "May 2026 (GST portal PDF, published 1 Jun 2026)",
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
        "name": "State-wise gross domestic GST collections, monthly (Jul 2024 - Oct 2025; "
                "ex-cess basis from May 2026)",
        "pillar": "economy",
        "source": "GST portal monthly 'Gross and Net Collections' PDFs (tutorial.gst.gov.in)",
        "source_class": "admin-mis",
        "source_url": "https://tutorial.gst.gov.in/downloads/news/"
                      + PORTAL_PDFS[(2025, 10)],
        "access_date": access,
        "last_updated": "May 2026 (GST portal PDF, published 1 Jun 2026)",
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
            "Values as first published in each month's own edition; the following "
            "year's restated figures are used only as a <5% cross-check.",
        ],
        "unit": "₹ crore",
        "fy_or_cy": "FY",
        "frequency": "monthly",
        "reconstructed": False,
    })
