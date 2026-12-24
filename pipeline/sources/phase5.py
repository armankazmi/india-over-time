"""Scheme coverage, formal jobs, learning and institutions, from official reports."""
from __future__ import annotations

import json
import re
from datetime import date

import pandas as pd

from .. import catalog
from . import plfs_api

RAW = catalog.ROOT / "data/raw/phase5"
MANIFEST = RAW / "manifest.json"
TIDY = catalog.ROOT / "data/tidy"

FILES = {
    "gst_taxpayer_base.html": "https://www.pib.gov.in/PressNoteDetails.aspx?ModuleId=3&NoteId=155151&id=155151&lang=2&reg=48",
    "epfo_payroll_dec2024.pdf": "https://www.epfindia.gov.in/site_docs/exmpted_est/Payroll_Data_EPFO_December_2024.pdf",
    "plfs_2017_18.pdf": "https://mospi.gov.in/sites/default/files/publication_reports/Annual%20Report%2C%20PLFS%202017-18_31052019.pdf",
    "plfs_2023_24.pdf": "https://www.mospi.gov.in/sites/default/files/publication_reports/AnnualReport_PLFS2023-24L2.pdf",
    "pmkisan_19th.pdf": "https://sansad.in/getFile/loksabhaquestions/annex/184/AU2875_gQXB8h.pdf?source=pqals",
    "sas_2019.pdf": "https://mospi.gov.in/sites/default/files/publication_reports/Report_587m_0.pdf",
    "pmjay_state_2025.pdf": "https://sansad.in/getFile/loksabhaquestions/annex/187/AU1374_8wDvnA.pdf?source=pqals",
    "pmjay_vay_2026.pdf": "https://sansad.in/getFile/loksabhaquestions/annex/187/AS316_t6KY6V.pdf?source=pqals",
    "udise_2023_24.pdf": "https://dashboard.udiseplus.gov.in/report-new-v.6-demo2025/static/media/UDISE%2B2023_24_Booklet_existing.309eabf9e4889db93bcb.pdf",
    "aser_2014.pdf": "https://img.asercentre.org/docs/Publications/ASER%20Reports/ASER%202014/fullaser2014mainreport_1.pdf",
    "aser_2024.pdf": "https://asercentre.org/wp-content/uploads/2022/12/ASER_2024_Final-Report_13_2_24-1.pdf",
    "doj_2024.pdf": "https://www.doj.gov.in/static/uploads/2025/09/04d247ddf5a1a6df49e2e61b32b58f15.pdf",
    "cic_2014_15.pdf": "https://www.cic.gov.in/sites/default/files/Reports/AR2014-15E.pdf",
    "cic_2024_25.pdf": "https://cic.gov.in/sites/default/files/Reports/AR2024-25E.pdf",
    "mha_police_2014.pdf": "https://www.mha.gov.in/MHA1/Par2017/pdfs/par2015-pdfs/rs-091215/1168.pdf",
    "prs_17th.pdf": "https://prsindia.org/files/parliament/session_track/2024/vital_stats/Functioning-17th_Lok_Sabha.pdf",
}

REQUIRED_LOCAL = set(FILES) - {"epfo_payroll_dec2024.pdf"}

STATE_CODES = {
    "Andaman And Nicobar Islands": "AN", "Andhra Pradesh": "AP", "Arunachal Pradesh": "AR",
    "Assam": "AS", "Bihar": "BR", "Chandigarh": "CH", "Chhattisgarh": "CG", "Delhi": "DL",
    "Goa": "GA", "Gujarat": "GJ", "Haryana": "HR", "Himachal Pradesh": "HP",
    "Jammu And Kashmir": "JK_2014", "Jharkhand": "JH", "Karnataka": "KA", "Kerala": "KL",
    "Ladakh": "LA", "Lakshadweep": "LD", "Madhya Pradesh": "MP", "Maharashtra": "MH",
    "Manipur": "MN", "Meghalaya": "ML", "Mizoram": "MZ", "Nagaland": "NL", "Odisha": "OD",
    "Puducherry": "PY", "Punjab": "PB", "Rajasthan": "RJ", "Sikkim": "SK",
    "Tamil Nadu": "TN", "Telangana": "TS", "Tripura": "TR", "Uttar Pradesh": "UP",
    "Uttarakhand": "UK", "West Bengal": "WB",
}

SAS_HUNDREDS = {
    "Andhra Pradesh": 31587, "Arunachal Pradesh": 1524, "Assam": 30999, "Bihar": 70123,
    "Chhattisgarh": 29851, "Gujarat": 40369, "Haryana": 19062, "Himachal Pradesh": 10280,
    "Jammu And Kashmir": 12557, "Jharkhand": 28080, "Karnataka": 42501, "Kerala": 14667,
    "Madhya Pradesh": 72738, "Maharashtra": 72941, "Manipur": 2412, "Meghalaya": 3647,
    "Mizoram": 764, "Nagaland": 1918, "Odisha": 48153, "Punjab": 14671,
    "Rajasthan": 70378, "Sikkim": 652, "Tamil Nadu": 25825, "Telangana": 26557,
    "Tripura": 2893, "Uttarakhand": 9844, "Uttar Pradesh": 177583, "West Bengal": 66890,
}


def _text(name: str, pages: list[int] | None = None) -> str:
    import pdfplumber
    with pdfplumber.open(RAW / name) as pdf:
        selected = pdf.pages if pages is None else [pdf.pages[i] for i in pages]
        return "\n".join(page.extract_text() or "" for page in selected)


def fetch() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    missing = sorted(name for name in REQUIRED_LOCAL if not (RAW / name).exists())
    if missing:
        raise FileNotFoundError(
            "Phase 5 primary artifacts are missing; acquire the URLs in FILES first: " + ", ".join(missing))
    today = date.today().isoformat()
    records = {}
    for name, url in FILES.items():
        records[name] = {
            "url": url, "access_date": today,
            "status": "acquired" if (RAW / name).exists() else "official_host_unreachable",
        }
    records["labour_bureau_wages"] = {
        "url": "https://labourbureau.gov.in/wage-rates-in-rural-india-1",
        "access_date": today, "status": "official_host_unreachable",
        "attempts": ["official index", "official 2024-25 PDF", "www host"],
    }
    records["bprd_2023"] = {
        "url": "https://bprd.nic.in/page/dopo", "access_date": today,
        "status": "official_host_unreachable",
        "note": "2014 MHA/BPRD total-police table acquired; comparable latest civil-police table not acquired.",
    }
    records["g2_official_crosscheck"] = {
        "url": "https://sansad.in/ls/knowledge-centre", "access_date": today,
        "status": "partial",
        "note": "PRS 17th-term compilation acquired; 18th Lok Sabha is incomplete and a term-level official cross-check is not yet available.",
    }
    MANIFEST.write_text(json.dumps(records, indent=2) + "\n")


def _formalization() -> None:
    gst = (RAW / "gst_taxpayer_base.html").read_text(errors="ignore")
    assert "66.5" in gst and "1.51" in gst
    # EPFO totals are transcribed from page 1 of the official December 2024 payroll
    # release.
    epfo = {2019: 6112223, 2020: 7858394, 2021: 7708375, 2022: 12234625,
            2023: 13851689, 2024: 13148204}
    api = pd.read_parquet(plfs_api.OLD_TIDY)
    plfs = api[api.metric == "plfs_regular_wage_share"].copy()
    rows = [
        {"metric": "gst_taxpayer_base", "fy": 2018, "value": 6.65e6, "unit": "taxpayers",
         "source_ref": "gst_taxpayer_base.html", "acquisition_status": "acquired"},
        {"metric": "gst_taxpayer_base", "fy": 2025, "value": 15.1e6, "unit": "taxpayers",
         "source_ref": "gst_taxpayer_base.html", "acquisition_status": "acquired"},
    ]
    rows += [{"metric": "epfo_net_payroll", "fy": fy, "value": value, "unit": "subscribers",
              "source_ref": "epfo_payroll_dec2024.pdf", "acquisition_status": "official_host_unreachable"}
             for fy, value in epfo.items()]
    rows += [{"metric": "plfs_regular_wage_share", "fy": int(row.fy),
              "value": float(row.value), "unit": "% workers",
              "source_ref": row.source_ref, "acquisition_status": "acquired_api"}
             for row in plfs.itertuples()]
    pd.DataFrame(rows).to_parquet(TIDY / "formalization.parquet", index=False)


def _plfs_employment() -> None:
    # E5: headline PLFS employment indicators, all-India, usual status (ps+ss), persons
    # aged 15+, acquired from the official PLFS API.
    api = pd.read_parquet(plfs_api.OLD_TIDY)
    frame = api[api.metric.isin(
        ["lfpr_person", "lfpr_female", "wpr_person", "ur_person"])]
    frame = frame[["metric", "fy", "value", "unit", "source_ref",
                   "acquisition_status"]].sort_values(["metric", "fy"])
    assert len(frame) == 28, "PLFS API headline panel must retain all 28 fixed cells"
    frame.to_parquet(TIDY / "plfs_employment.parquet", index=False)


def _pmkisan() -> None:
    text = _text("pmkisan_19th.pdf")
    assert "9,88,42,900" in text
    rows = []
    for line in text.splitlines():
        match = re.match(r"\s*\d+\s+([A-Z][A-Z &]+?)\s+([\d,]+|-)$", line)
        if not match:
            continue
        name = match.group(1).strip().title().replace(" And ", " And ")
        aliases = {"Jammu And Kashmir": "Jammu And Kashmir", "Uttar Pradesh": "Uttar Pradesh"}
        name = aliases.get(name, name)
        if name not in STATE_CODES or match.group(2) == "-":
            continue
        rows.append({"state_code": STATE_CODES[name], "state_name": name,
                     "beneficiaries": int(match.group(2).replace(",", "")), "installment": 19})
    frame = pd.DataFrame(rows).drop_duplicates("state_code")
    assert int(frame.beneficiaries.sum()) <= 98_842_900
    frame.to_parquet(TIDY / "pmkisan_state.parquet", index=False)
    sas_text = _text("sas_2019.pdf", [129])
    assert "9,30,935" in sas_text and "Andhra Pradesh" in sas_text
    sas = pd.DataFrame([
        {"state_code": STATE_CODES[name], "state_name": name,
         "agricultural_households": value * 100}
        for name, value in SAS_HUNDREDS.items()
    ])
    sas.to_parquet(TIDY / "sas_2019_state.parquet", index=False)


def _pmjay() -> None:
    text = _text("pmjay_state_2025.pdf")
    assert "410.83" in text and "31.12.2025" in text
    rows = []
    pattern = re.compile(r"^([A-Za-z][A-Za-z &]+?)\s+(\d+\.\d+)\s+(\d+\.\d+)$")
    for line in text.splitlines():
        match = pattern.match(re.sub(r"\s+", " ", line).strip())
        if not match:
            continue
        name = match.group(1).strip()
        if name in STATE_CODES:
            rows.append({"state_code": STATE_CODES[name], "state_name": name,
                         "cards_lakh": float(match.group(2)), "admissions_lakh": float(match.group(3))})
    frame = pd.DataFrame(rows).drop_duplicates("state_code")
    assert len(frame) >= 30
    frame["tier"] = "combined_secc_state_expansions_and_70plus"
    frame.to_parquet(TIDY / "pmjay_state.parquet", index=False)
    vay = _text("pmjay_vay_2026.pdf")
    assert "1.14 crore" in vay and "12.48 lakh" in vay
    pd.DataFrame([{"as_of": "2026-02-28", "cards": 11_400_000, "admissions": 1_248_000,
                   "tier": "universal_70plus"}]).to_parquet(TIDY / "pmjay_vay.parquet", index=False)


def _education() -> None:
    udise = _text("udise_2023_24.pdf", [27])
    for token in ("57.9", "91.8", "97.2", "53.9"):
        assert token in udise
    rows = [
        {"source": "UDISE+", "period": "2023-24", "metric": "higher_secondary_ger", "value": 57.9},
        {"source": "UDISE+", "period": "2023-24", "metric": "schools_electricity", "value": 91.8},
        {"source": "UDISE+", "period": "2023-24", "metric": "schools_girls_toilet", "value": 97.2},
        {"source": "UDISE+", "period": "2023-24", "metric": "schools_internet", "value": 53.9},
    ]
    aser = _text("aser_2024.pdf", [23, 24])
    for token in ("48.0", "48.8", "26.1", "30.7"):
        assert token in aser
    rows += [
        {"source": "ASER", "period": str(year), "metric": metric, "value": value}
        for metric, values in {
            "std5_read_std2": {2014: 48.0, 2016: 47.9, 2018: 50.5, 2022: 42.8, 2024: 48.8},
            "std5_division": {2014: 26.1, 2016: 26.0, 2018: 27.9, 2022: 25.6, 2024: 30.7},
        }.items() for year, value in values.items()
    ]
    pd.DataFrame(rows).to_parquet(TIDY / "education_outcomes.parquet", index=False)


def _governance() -> None:
    assert "25741" in _text("doj_2024.pdf", [159]) and "5262" in _text("doj_2024.pdf", [159])
    assert "37323" in _text("cic_2014_15.pdf", [21])
    assert "2283646" in _text("mha_police_2014.pdf", [2])
    assert "274" in _text("prs_17th.pdf", [0])
    capacity = pd.DataFrame([
        {"metric": "judge_vacancy_rate", "period": "2014", "value": (345 + 4403) / (984 + 19518) * 100,
         "comparable": True, "source_ref": "doj_2014_baseline_and_doj_2024.pdf"},
        {"metric": "judge_vacancy_rate", "period": "2024", "value": (368 + 5262) / (1122 + 25741) * 100,
         "comparable": True, "source_ref": "doj_2024.pdf"},
        {"metric": "police_vacancy_rate", "period": "2014", "value": 560860 / 2283646 * 100,
         "comparable": False, "source_ref": "mha_police_2014.pdf"},
        {"metric": "cic_pending", "period": "2015-04-01", "value": 37323,
         "comparable": True, "source_ref": "cic_2014_15.pdf"},
        {"metric": "cic_pending", "period": "2026-02-01", "value": 29034 + 3577,
         "comparable": True, "source_ref": "PIB PRID 2226915"},
    ])
    capacity.to_parquet(TIDY / "institutional_capacity.parquet", index=False)
    parliament = pd.DataFrame([
        {"lok_sabha": 15, "metric": "committee_referral_pct", "value": 71.0, "complete_term": True},
        {"lok_sabha": 16, "metric": "committee_referral_pct", "value": 27.0, "complete_term": True},
        {"lok_sabha": 17, "metric": "committee_referral_pct", "value": 16.0, "complete_term": True},
        {"lok_sabha": 17, "metric": "total_sitting_days", "value": 274.0, "complete_term": True},
        {"lok_sabha": 18, "metric": "term_complete", "value": 0.0, "complete_term": False},
    ])
    parliament.to_parquet(TIDY / "parliament_scrutiny.parquet", index=False)


def tidy() -> None:
    _formalization()
    _plfs_employment()
    _pmkisan()
    _pmjay()
    _education()
    _governance()


def register() -> None:
    today = date.today().isoformat()
    def add(series_id, name, pillar, source, source_class, source_url, unit, coverage,
            last_updated, reporting_lag, fy_or_cy="FY", frequency="annual", caveats=None,
            reconstructed=False):
        catalog.register({
            "series_id": series_id, "name": name, "pillar": pillar, "source": source,
            "source_class": source_class, "source_url": source_url, "access_date": today,
            "last_updated": last_updated, "reporting_lag": reporting_lag,
            "coverage": coverage, "revision_policy": "Source revisions replace provisional observations",
            "evidence_strength": catalog.SOURCE_CLASS_RATINGS[source_class], "caveats": caveats or [],
            "unit": unit, "fy_or_cy": fy_or_cy, "frequency": frequency, "reconstructed": reconstructed,
        })
    current = catalog.load()
    current["series"] = [row for row in current["series"] if not row["series_id"].startswith("phase5.")]
    catalog.save(current)

    add("gstn.taxpayer_base", "GST taxpayer base", "economy", "GST Network / Press Information Bureau",
        "admin-mis", FILES["gst_taxpayer_base.html"], "taxpayers", "national",
        "GST taxpayer endpoints, 2017 and 2025", "Administrative count; publication-specific")
    add("epfo.net_payroll", "EPFO annual net payroll", "economy", "Employees' Provident Fund Organisation",
        "admin-mis", FILES["epfo_payroll_dec2024.pdf"], "subscribers", "national",
        "EPFO Payroll Data, December 2024 release", "Monthly release; annual totals compiled after year end",
        caveats=["Net payroll is provisional, includes exits and re-joiners, and is not net job creation.",
                 "The official file host was unreachable; transcribed official-table values retain an acquisition flag."])
    add("mospi.plfs_regular_wage", "PLFS regular wage or salaried employment share", "economy",
        "MoSPI PLFS API (eSankhyiki)", "large-survey", plfs_api.API_URL, "% workers", "national",
        "PLFS annual survey through 2023-24", "Annual PLFS release",
        caveats=["API-primary from 2017-18 through 2023-24; all seven values match the annual-report transcription exactly.",
                 "The redesigned CY2025 PLFS series is held separately and excluded from the FY2018-FY2024 score."])
    add("mospi.plfs_employment", "PLFS headline employment indicators (LFPR, female LFPR, WPR, unemployment)", "economy",
        "MoSPI PLFS API (eSankhyiki)", "large-survey", plfs_api.API_URL, "%", "national",
        "PLFS annual survey through 2023-24", "Annual PLFS release",
        caveats=["API-primary for the 2017-18–2023-24 panel; all 28 values match the annual-report transcription exactly.",
                 "All-India, usual status (ps+ss), persons aged 15+.",
                 "The redesigned CY2025 PLFS series is excluded from the FY2018-FY2024 (old-design) score.",
                 "Rising participation is substantially self-employment and unpaid family work, especially for women; it is not read as salaried-job growth."])
    add("pmkisan.beneficiaries", "PM-KISAN 19th-installment beneficiaries", "schemes",
        "Ministry of Agriculture, Lok Sabha Unstarred Question 2875", "parliament-answer", FILES["pmkisan_19th.pdf"], "beneficiaries", "state",
        "PM-KISAN 19th installment, 2025", "Installment-specific Parliament disclosure")
    add("mospi.sas_agricultural_households", "SAS 2019 agricultural households", "schemes", "MoSPI NSS Report 587",
        "large-survey", FILES["sas_2019.pdf"], "households", "state",
        "Situation Assessment Survey, January-December 2019", "Five-yearly/irregular survey publication",
        caveats=["SAS agricultural households are broader than PM-KISAN's eligible landholding-family definition."])
    add("pmjay.cards_admissions", "PM-JAY cards and admissions", "schemes", "National Health Authority, Lok Sabha Starred Question 1374",
        "parliament-answer", FILES["pmjay_state_2025.pdf"], "lakh", "state",
        "State cards and admissions as of 31 December 2025", "Dated cumulative administrative totals",
        caveats=["The state table combines SECC, state expansions and the 70+ tier; it is not scored as SECC-only."])
    add("pmjay.vay_vandana", "Ayushman Vay Vandana cards and admissions", "schemes",
        "National Health Authority, Lok Sabha Starred Question 316", "parliament-answer", FILES["pmjay_vay_2026.pdf"], "people", "national",
        "Vay Vandana totals as of 28 February 2026", "Dated cumulative administrative totals")
    add("udise.school_education", "UDISE+ enrollment and school infrastructure", "social", "Ministry of Education UDISE+",
        "admin-mis", FILES["udise_2023_24.pdf"], "%", "national",
        "UDISE+ 2023-24", "Annual administrative school census",
        caveats=["A comparable FY2015 infrastructure baseline was not acquired."])
    add("aser.rural_learning", "ASER rural learning outcomes", "social", "ASER Centre",
        "independent-survey", FILES["aser_2024.pdf"], "% children", "national", fy_or_cy="CY",
        last_updated="ASER 2024", reporting_lag="Survey-year report",
        caveats=["ASER covers rural children; NAS rounds are context only and are not substituted."])
    add("justice.institutional_capacity", "Judicial, police and CIC capacity", "governance",
        "Department of Justice, MHA/BPRD and CIC", "admin-mis", FILES["doj_2024.pdf"], "mixed", "national",
        "Judiciary 2024; CIC 1 February 2026; police baseline 2014", "Irregular official publications",
        frequency="irregular", caveats=["Latest comparable civil-police vacancy table was not acquired."])
    add("prs.parliament_scrutiny", "Lok Sabha scrutiny indicators", "governance", "PRS Legislative Research, Vital Stats",
        "legislative-research", FILES["prs_17th.pdf"], "mixed", "national", fy_or_cy="CY",
        last_updated="17th Lok Sabha term, 2019-2024", reporting_lag="Published after term completion",
        frequency="irregular", caveats=["The 18th Lok Sabha is an incomplete term; G2 is not scored yet."], reconstructed=True)
