"""Supporting figures, and the list of known data gaps."""
from __future__ import annotations

import json
import zipfile
from datetime import date

import pandas as pd

from .. import catalog

RAW = catalog.ROOT / "data/raw/phase6"
TIDY = catalog.ROOT / "data/tidy"
GAPS = catalog.ROOT / "data/source_gaps.json"
AUDITS = catalog.ROOT / "data/audit_findings.json"

URLS = {
    "srs": "https://censusindia.gov.in/nada/index.php/catalog/47152",
    "hmis": "https://www.mohfw.gov.in/sites/default/files/Annual%20Report%202023%2024%20DoHFW%20English_0.pdf",
    "sdg": "https://www.niti.gov.in/sites/default/files/2024-07/SDA_INDIA_0.pdf",
    "mpi": "https://www.niti.gov.in/sites/default/files/2023-07/National-Multidimentional-Poverty-Index-2023-Final-17th-July.pdf",
    "hces": "https://www.mospi.gov.in/sites/default/files/publication_reports/HCES%20FactSheet%202023-24.pdf",
    "prisons": "https://www.mha.gov.in/MHA1/Par2017/pdfs/par2026-pdfs/LS24032026/5115.pdf",
    "crime": "https://www.mha.gov.in/sites/default/files/AnnualReport_27122024.pdf",
    "rsf": "https://rsf.org/en/country/india",
    "vdem": "https://www.v-dem.net/media/datasets/V-Dem-CY-Core-v15_csv.zip",
    "freedom_house": "https://freedomhouse.org/country/india/freedom-world/2025",
    "government_objection": "https://sansad.in/getFile/loksabhaquestions/annex/1712/AS272.pdf?source=pqals",
    "rbi_fraud": "https://www.rbi.org.in/scripts/AnnualReportPublications.aspx?Id=1436",
    "road_safety": "https://morth.nic.in/sites/default/files/Road-Accident-in-India-2023-Publications.pdf",
    "health_accounts": "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2265816&lang=1&reg=3",
    "pmjay_audit": "https://cag.gov.in/en/audit-report/details/119060",
}

REQUIRED = ["hces_2023_24.pdf", "sdg_2023_24.pdf", "mpi_2023.pdf",
            "press_freedom_answer_2023.pdf", "vdem_v15.zip"]


def fetch() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    missing = [name for name in REQUIRED if not (RAW / name).exists()]
    if missing:
        raise FileNotFoundError("Missing Phase 6 artifacts: " + ", ".join(missing))
    manifest = {
        "access_date": date.today().isoformat(), "sources": URLS,
        "acquisition_notes": {
            "srs": "Current national values are parsed by the fixed-hash ORGI NADA primary route; this module derives its context rows from that tidy series.",
            "road_safety": "Official PDF endpoint returned an HTML wrapper; 2023 headline values cross-checked to the official indexed publication.",
            "labour_bureau": "Official index, PDF and www host remained unreachable after Phase 5 attempts.",
            "bprd": "Latest comparable civil-police table remained unreachable.",
        },
    }
    (RAW / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def _vdem() -> list[dict]:
    with zipfile.ZipFile(RAW / "vdem_v15.zip") as archive:
        with archive.open("V-Dem-CY-Core-v15.csv") as stream:
            rows = pd.read_csv(
                stream, usecols=["country_text_id", "year", "v2x_polyarchy", "v2x_libdem"])
    rows = rows[(rows.country_text_id == "IND") & rows.year.isin([2014, 2024])]
    assert rows.year.tolist() == [2014, 2024]
    return [
        {"source": "V-Dem", "period": str(int(row.year)), "metric": metric,
         "value": float(getattr(row, column)), "unit": "0-1 index"}
        for row in rows.itertuples()
        for metric, column in (("electoral_democracy", "v2x_polyarchy"),
                               ("liberal_democracy", "v2x_libdem"))
    ]


# The SRS context rows are DERIVED from the parsed series, not transcribed beside it.
SRS_CONTEXT = {
    # metric -> (baseline period, first end_year of the recent trail, unit)
    "infant_mortality_rate": ("2014", 2018, "per 1,000 live births"),
    "maternal_mortality_ratio": ("2014-16", 2020, "per 100,000 live births"),
    "total_fertility_rate": ("2014", 2020, "births per woman"),
}


def _srs_context() -> list[dict]:
    vitals = pd.read_parquet(TIDY / "srs_vitals.parquet")
    rows = []
    for metric, (baseline, trail_from, unit) in SRS_CONTEXT.items():
        series = vitals[(vitals.metric == metric) & (vitals.sex == "total")]
        assert baseline in set(series.period), f"{metric}: baseline {baseline} absent"
        keep = series[(series.period == baseline) | (series.end_year >= trail_from)]
        rows += [
            {"source": "SRS", "period": row.period, "metric": metric,
             "value": float(row.value), "unit": unit}
            for row in keep.sort_values("end_year").itertuples()
        ]
    return rows


# The rule reads the first and last rows of this table.
OOP_PERIODS = ("2013-14", "2021-22", "2022-23")


def _out_of_pocket() -> list[dict]:
    """D7's counter-metric, read from the parsed NHA series rather than typed. It is
    derived for the same reason.
    """
    nha = pd.read_parquet(TIDY / "nha_financing.parquet")
    series = nha[(nha.indicator_slug == "oope_pct_the") & (nha.source_table == "Table 1")]
    by_period = series.set_index("fy_label").value
    missing = [p for p in OOP_PERIODS if p not in by_period.index]
    assert not missing, f"NHA out-of-pocket series is missing {missing}"
    return [
        {"source": "National Health Accounts", "period": period,
         "metric": "out_of_pocket_share_the", "value": float(by_period[period]),
         "unit": "% total health expenditure"}
        for period in OOP_PERIODS
    ]


def _srs_last_updated() -> str:
    """Catalog vintage for the SRS context, read from the data rather than typed."""
    rows = pd.DataFrame(_srs_context())
    latest = {
        metric: group.sort_values("period").period.iloc[-1]
        for metric, group in rows.groupby("metric")
    }
    return (f"IMR through {latest['infant_mortality_rate']}; "
            f"MMR {latest['maternal_mortality_ratio']}; "
            f"TFR through {latest['total_fertility_rate']}")


def tidy() -> None:
    social = _srs_context()
    social += [
        {"source": source, "period": period, "metric": "full_immunization", "value": value, "unit": "% children"}
        for source, period, value in (("NFHS", "2015-16", 62.0), ("NFHS", "2019-21", 76.4),
                                      ("HMIS", "2022-23", 94.0), ("HMIS", "2023-24", 93.0))
    ]
    social += [
        {"source": "NITI SDG India Index", "period": period, "metric": "sdg_composite", "value": value, "unit": "0-100 score"}
        for period, value in (("2020-21", 66), ("2023-24", 71))
    ]
    social += [
        {"source": "NITI National MPI", "period": period, "metric": "multidimensional_poverty_headcount", "value": value, "unit": "% population"}
        for period, value in (("2015-16", 24.85), ("2019-21", 14.96))
    ]
    # CES 2011-12 remains fact-sheet context on the far side of the redesign.
    social += [
        {"source": "HCES fact sheet", "period": "2011-12",
         "metric": f"consumption_gini_{sector}", "value": value,
         "unit": "Gini coefficient"}
        for sector, value in (("rural", .283), ("urban", .363))
    ]
    hces = pd.read_parquet(TIDY / "hces_api.parquet")
    hces_gini = hces[
        hces.metric.eq("gini") & hces.imputation_type.eq("Without Imputation")
    ]
    social += [
        {"source": "HCES API", "period": row.year,
         "metric": f"consumption_gini_{row.sector.lower()}",
         "value": row.value, "unit": "Gini coefficient"}
        for row in hces_gini.itertuples()
    ]
    pd.DataFrame(social).to_parquet(TIDY / "context_social.parquet", index=False)

    governance = [
        {"source": "NCRB/Parliament", "period": "2023", "metric": "convicted_prisoners", "value": 135536, "unit": "people"},
        {"source": "NCRB/Parliament", "period": "2023", "metric": "undertrial_prisoners", "value": 389910, "unit": "people"},
        {"source": "NCRB/MHA", "period": "2020", "metric": "ipc_conviction_rate", "value": 59.2, "unit": "% completed trials"},
        {"source": "NCRB/MHA", "period": "2022", "metric": "ipc_conviction_rate", "value": 54.2, "unit": "% completed trials"},
        {"source": "NCRB/MHA", "period": "2020", "metric": "sll_conviction_rate", "value": 87.5, "unit": "% completed trials"},
        {"source": "NCRB/MHA", "period": "2022", "metric": "sll_conviction_rate", "value": 77.3, "unit": "% completed trials"},
        {"source": "RSF", "period": "2025", "metric": "press_freedom_score", "value": 32.96, "unit": "0-100 score"},
        {"source": "Freedom House", "period": "2025", "metric": "freedom_score", "value": 63.0, "unit": "0-100 score"},
    ] + _vdem()
    pd.DataFrame(governance).to_parquet(TIDY / "context_governance.parquet", index=False)

    counters = [
        {"source": "RBI Annual Report", "period": period, "metric": metric, "value": value, "unit": unit}
        for period, count, amount in (("2022-23", 6699, 278), ("2023-24", 29082, 1457), ("2024-25", 13516, 520))
        for metric, value, unit in (("card_internet_fraud_count", count, "cases"),
                                    ("card_internet_fraud_amount", amount, "₹ crore"))
    ]
    counters += [
        {"source": "MoRTH", "period": "2023", "metric": "road_accidents", "value": 480583, "unit": "accidents"},
        {"source": "MoRTH", "period": "2023", "metric": "road_fatalities", "value": 172890, "unit": "people killed"},
    ]
    counters += _out_of_pocket()
    pd.DataFrame(counters).to_parquet(TIDY / "context_counters.parquet", index=False)

    resolved = {
        "cpi_core": (
            "Resolved 2026-08-29: RBIB Table 19 contains RBI's own separate CPI excluding "
            "food and fuel series on base 2024=100, January 2025 to June 2026. It is held "
            "separately from headline CPI and never enters E6."),
        "gnpa_ratio": (
            "Resolved 2026-08-29: HBS Table 50's all-scheduled-commercial-bank panel "
            "publishes the gross NPA ratio from FY1997 through FY2025."),
        "rbi_cab": (
            "Resolved 2026-08-29: RBIB Table 40 supplies RBI-native quarterly current-account "
            "balances in US dollars from FY1991 Q1 through FY2026 Q4."),
        "upi_volume": (
            "Resolved 2026-08-29: RBIB Table 45's New Format panel supplies UPI volume and "
            "value from November 2019 through May 2026; it is not joined to the old format."),
        "state_domestic_product": (
            "Resolved 2026-08-29: HBS Table 9 supplies per-capita NSDP at current prices. "
            "Across states uses FY2025 actuals on the printed 2011-12 base and makes no "
            "cross-boundary historical comparison."),
        "srs_u5mr": (
            "Resolved 2026-08-15: ORGI's SRS "
            "Statistical Reports 2014 and 2024 are ingested from the Census "
            "of India NADA catalog. Statement 53 supplies the same national "
            "measure at both endpoints (45 to 28 deaths before age five per "
            "1,000 live births), by sex and residence, with the publisher's "
            "state panels retained. It remains context and is not inserted "
            "into D4's registered five-component rule."),
        "srs_state_vitals": (
            "Resolved 2026-08-15. Every selected ORGI state row "
            "is retained, but comparisons crossing reorganisation exclude "
            "Andhra Pradesh/Telangana and Jammu & Kashmir/Ladakh; no predecessor "
            "geography is split, backcast, summed or interpolated. The public "
            "comparison uses ORGI Statement 47's own 2012-14 and 2022-24 IMR "
            "averages and printed percentage changes, while current-period "
            "levels remain available for reorganized geographies."),
        "health_dynamics_text_layer": (
            "Resolved 2026-08-15: the facilities and workforce layer now reads "
            "*Health Dynamics of India (Infrastructure & Human Resources) "
            "2023-24*, data as on 31 March 2024. The ministry still publishes "
            "this title without a machine-readable text layer, so the figures "
            "come from a full transcription of the published pages - admitted "
            "only because it is checkable rather than because it is trusted. "
            "Every 2005 cell in it is verified against the 2021-22 edition's "
            "own text layer, state by state, on each pipeline run (1,085 cells "
            "across seven statements), and every additive 2024 column is "
            "verified against the sum of its thirty-six state rows. Both checks "
            "are pipeline assertions, so a transcription that disagrees with "
            "the publisher cannot reach the tidy layer. What the newer edition "
            "stopped printing is carried as an absence, not filled from the "
            "older one: there is no 2005 comparison for ANMs, and the "
            "specialists statement no longer carries a requirement or a "
            "shortfall."),
        "rural_real_wages": (
            "Resolved 2026-07-19: Labour Bureau wage series (agricultural and "
            "non-agricultural men, FY2015-FY2025) acquired via RBI's Handbook of "
            "Statistics on Indian States republication (rbi_states_wages module); "
            "E4 is now computed."),
        "gst_state_collections": (
            "Resolved 2026-07-19: state-wise gross domestic collections parsed "
            "from the GST-portal monthly PDFs (Jul 2024 - Oct 2025, plus May 2026 "
            "ex-cess; Nov 2025 - Apr 2026 editions did not publish the table)."),
        "union_debt_stock": (
            "Resolved 2026-07-20: the RBI Handbook table named in this record does "
            "exist and is now ingested - Table 107 (outstanding liabilities of the "
            "Central Government, ₹ crore, FY1997+) and Table 239 (liabilities as a "
            "percentage of GDP, FY1985+). E7's counter-metric is now RBI's published "
            "Centre-only debt-to-GDP series instead of the IMF WEO general-government "
            "stand-in (RUBRICS Amendment 12). E7's confidence stays capped at Medium: "
            "the debt stock is integrated, but RBI's Handbook and the Union Budget "
            "documents compile from the same government accounts, so this is not a "
            "second independent dataset class."),
    }
    gaps = [
        {"id": gap_id,
         "status": "resolved" if gap_id in resolved else "documented_gap",
         "attempted_source": source, "reason": reason,
         **({"resolution": resolved[gap_id]} if gap_id in resolved else {})}
        for gap_id, source, reason in (
            ("nas_quarterly_sectoral", "MOSPI NAS", "No validated quarterly source table was integrated; annual sectoral GVA remains available."),
            ("cpi_core", "MOSPI/RBI", "No official ready-made core series; a weighted exclusion index was not reconstructed without weights. Also the reason E6 scores published sub-indices individually rather than a derived core or composite 'essentials' index."),
            ("gnpa_ratio", "RBI FSR/DBIE", "FSR table acquisition and vintage reconciliation remain unresolved."),
            ("rbi_cab", "RBI DBIE", "IMF WEO CAB context exists; an RBI-native comparable series was not acquired."),
            ("rbi_investment_intentions", "RBI", "Private corporate investment-intentions table not acquired; paywalled CMIE is not substituted."),
            ("rural_real_wages", "Labour Bureau", "Official host unreachable after index, PDF and alternate-host attempts."),
            ("plfs_labour_disaggregation", "MoSPI PLFS", "Regular-wage share is validated; the full residence/sex unemployment-LFPR-WPR panel was not integrated."),
            ("gst_state_collections", "GST Council/CBIC", "National monthly series is validated; state gross-collection panel was not integrated."),
            ("nrega_year_end_liabilities", "NREGASoft/Parliament", "Continuous implementation exists, but only a mixed-period liability snapshot was acquired."),
            ("nrega_fy2014_baseline", "NREGASoft MIS / MoRD Annual Report", "S1 is scored from FY2015, which is the trough of its own window on households worked, average days and timely payments, so the window start flatters the trend. An FY2014 baseline exists in the At-a-Glance chart history but under shifted year labels: each link carries 15 slots for 14 distinct years, and every slot from the repeated FY label onward is one year out (the second '2014-2015' holds FY2014, '2013-2014' holds FY2013). The parser now stops at the repeat rather than emitting a mislabelled year. Corroboration was attempted 2026-07-21 and failed on every route: the MIS ignores the fin_year parameter and returns the current dashboard, the Wayback CDX index holds no 2014-2016 snapshot of the page, the PIB MGNREGA FAQ carries no year-wise table, and rural.nic.in (MoRD Annual Report 2015-16) does not resolve. The shifted values are not ingested on inference alone; an official year-labelled source is required first."),
            ("pmkisan_longitudinal_exclusions", "PM-KISAN/Parliament", "19th installment and SAS saturation are validated; continuous exclusions/rejections history is unavailable."),
            ("pmjay_secc_empanelment", "NHA/Parliament", "Combined cards/admissions and 70+ tier exist; SECC-only denominators and empanelment mix are unavailable."),
            ("nfhs6_anaemia", "IIPS NFHS-6", "Child and women anaemia were not published in the fact sheets."),
            ("udise_baseline", "UDISE+", "Latest infrastructure snapshot exists; definitionally comparable FY2015 baseline was not acquired."),
            ("njdg_pendency_panel", "NJDG/Department of Justice", "Vacancy endpoints exist; a versioned national pendency panel was not integrated."),
            ("parliament_complete_term", "Parliament/PRS", "17th term context exists; 18th term is incomplete and ordinances remain unavailable."),
            ("upi_volume", "NPCI/RBI", "RBI fraud context is validated, but a versioned UPI volume contract was not integrated. Re-attempted 2026-07-19: NPCI statistics pages refuse scripted access (HTTP 403) and RBI mirrors are challenge-blocked; third-party mirrors are not substituted."),
            ("nas_learning", "Ministry of Education NAS", "2017/2021 rounds are not definitionally comparable; no direction is computed."),
            ("prison_occupancy", "NCRB Prison Statistics", "Undertrial/convict counts acquired, but capacity denominator not validated."),
            ("cic_disposal_vacancies", "CIC", "Pendency acquired; consistent disposal and vacancy history not parsed."),
            ("gst_refund_pendency", "CBIC/Parliament", "Net collections exist from June 2024; a continuous refund-pendency series was not found."),
            ("highway_fatalities_per_vkm", "MoRTH", "Fatalities acquired; a consistent vehicle-km denominator is unavailable."),
            ("electricity_hours_discom", "PRAAPTI/REC", "No stable archived national hours-of-supply and discom-loss panel was acquired."),
            ("pmjay_empanelment_oop_link", "NHA/NHA PM-JAY", "OOPE trend acquired nationally; it cannot be causally attributed to PM-JAY."),
            ("ncap_station_pm25", "CPCB CAAQMS / NCAP PRANA portal", "The fifth pillar's first series is WDI's population-weighted *modelled* PM2.5 exposure (`wdi.EN.ATM.PM25.MC.M3`), which is what health outcomes respond to but is not a monitoring reading. India's own station network is the aspirational primary source and was not acquired on 2026-07-21: cpcb.nic.in times out and airquality.cpcb.gov.in fails TLS verification from the build environment; the PRANA portal responds but publishes no versioned national series in a machine-readable form. Station data and modelled exposure are never substituted for one another in either direction (docs/SCOPE.md §7.1 admission rule 2), so no station value is inferred and no city average is presented as national exposure."),
            ("cag_action_taken", "CAG/PAC", "Selected audit finding acquired; systematic action-taken pendency is unstructured/RTI-dependent."),
            ("union_debt_stock", "RBI Status Paper on Government Debt / RBI HBS central-government liabilities table", "E7 scores the debt-servicing burden (interest-to-revenue) and revenue base (tax-to-GDP) from ingested Union Budget actuals, but the outstanding general/Union government debt-to-GDP stock is not yet integrated. Only flow deficits are ingested; the debt level is not estimated from cumulative borrowings, per the no-estimation rule. Registered as an optional context input to E7 and as the next acquisition for the debt-sustainability question."),
            ("hces_consumption_growth", "MoSPI HCES 2022-23/2023-24 vs NSS CES 2011-12", "E6 scores wage purchasing power against published CPI sub-indices, but household consumption/income growth is not available on a comparable basis. API-primary MPCE and Gini estimates are held for HCES 2022-23 and 2023-24, with rural/urban and imputation definitions retained, but the current design is not a continuation of CES 2011-12. The designs are not joined and no decade growth rate is inferred, so E6 still measures the cost of essentials against wages rather than household income overall."),
            ("srs_u5mr", "ORGI SRS Statistical Reports 2014 and 2024 (Census of India NADA catalog)", "D4's registered rule has five components and does not score under-five mortality. The missing SRS context series was acquired directly from ORGI Statements 53 for 2014 and 2024; it is retained by sex, residence and publisher-defined state panel, and no NFHS value is substituted into the SRS series. See the resolution."),
            ("srs_state_vitals", "ORGI SRS primary reports and RBI States-handbook republication", "The state tables were held from 2026-07-21 but deliberately not tidied until a geography policy existed. Phase 4 adopts one: source rows and measure-specific panels are retained; missing values stay absent; Andhra Pradesh/Telangana and Jammu & Kashmir/Ladakh are barred from comparisons crossing reorganisation; no predecessor geography is reconstructed. ORGI's own printed IMR period comparison is now published. See the resolution."),
            ("pmjay_annual_utilisation", "National Health Authority / Parliament answers, year-by-year PM-JAY totals", "S3 asks whether PM-JAY coverage translates into utilisation, and every figure held for it is a cumulative cross-section: cards and admissions as of a single date, with no year-by-year series. A since-launch trajectory therefore cannot be drawn and the card states the absence instead (docs/NARRATIVE_FRAMEWORK.md §4.1). Annual cards issued and admissions authorised would fill it. This is one of several S3 inputs that are open together — see `pmjay_secc_empanelment` for the eligibility-matched denominator, which is the input the registered rule actually scores."),
            ("nfhs3_state_tables", "IIPS NFHS-3 (2005-06) state fact sheets", "NFHS rounds 4-6 are held state-wise, but round 3 is held for All India only (one entity), so every NFHS measure has a state baseline no earlier than 2015-16. Acquiring the NFHS-3 state tables would give the whole NFHS family a state-level 2005-06 baseline and would convert the state cuts of D1 and D2 — the only two questions whose registered rules already permit a state comparison. Round-3 to round-4 change would still span the FY2014 boundary and could not be allocated to one window (docs/TWO_DECADES_RUBRICS.md §6)."),
            ("state_domestic_product", "MOSPI state-wise GSDP / per-capita NSDP series", "Section 6 of the public spine has no economic axis at all: every state-dimensioned table held is a survey, a price index or a scheme snapshot. A state domestic-product series would provide one. It serves the state section only and clears no pending input of any registered question, which is why it is ranked below the three acquisitions that do."),
            ("health_dynamics_text_layer", "MoHFW Health Dynamics of India (Infrastructure and Human Resources) 2023-24", "The ministry publishes this title without a machine-readable text layer: every page of the PDF yields 67 extractable characters, all of them the running header, and the tables are drawn as vector outlines. The facilities and workforce layer was therefore first ingested from *Rural Health Statistics 2021-22* — data as on 31 March 2022, the last edition with readable text — because an OCR'd figure could not be checked against the publisher's own words, which is the standard every other PDF source here meets. See the resolution."),
            ("pmkisan_instalment_series", "PM-KISAN portal, instalment-wise release data", "S2 uses the since-launch card type, whose defining element is the trajectory after launch, and PM-KISAN holds a single instalment snapshot. The card states this absence rather than showing a trajectory; instalment-by-instalment beneficiary counts would fill it (docs/NARRATIVE_FRAMEWORK.md §4.1). **Narrowed 2026-08-15:** this record also carried S3's missing year-by-year PM-JAY admissions, under a PM-KISAN name, which hid a health gap inside an income-support one. That half is now `pmjay_annual_utilisation`."),
        )
    ]
    GAPS.write_text(json.dumps({"generated": date.today().isoformat(), "gaps": gaps}, indent=2) + "\n")
    AUDITS.write_text(json.dumps({"findings": [{
        "scheme": "PM-JAY", "report": "CAG Union Report 11 of 2023",
        "audit_period": "September 2018 to March 2021", "source_url": URLS["pmjay_audit"],
        "treatment": "Qualitative audit layer only; observations do not alter utilization counts or imply current prevalence.",
    }]}, indent=2) + "\n")


def register() -> None:
    today = date.today().isoformat()
    def add(series_id, name, pillar, source, source_class, url, unit, last_updated,
            reporting_lag, coverage="national", caveats=None):
        catalog.register({
            "series_id": series_id, "name": name, "pillar": pillar, "source": source,
            "source_class": source_class, "source_url": url, "access_date": today,
            "last_updated": last_updated, "reporting_lag": reporting_lag,
            "coverage": coverage, "revision_policy": "Publication-specific; vintages retained",
            "evidence_strength": catalog.SOURCE_CLASS_RATINGS[source_class], "caveats": caveats or [],
            "unit": unit, "fy_or_cy": "CY", "frequency": "irregular", "reconstructed": False,
        })
    current = catalog.load()
    current["series"] = [row for row in current["series"] if not row["series_id"].startswith("phase6.") and row["series_id"] != "phase5.formalization"]
    catalog.save(current)

    add("orgi.srs_health", "SRS fertility and mortality context", "social", "Office of the Registrar General, Sample Registration System", "large-survey", URLS["srs"], "mixed", _srs_last_updated(), "Annual or rolling multi-year publication")
    add("mohfw.immunization", "NFHS and HMIS full immunization coverage", "social", "Ministry of Health and Family Welfare", "admin-mis", URLS["hmis"], "% children", "NFHS-5 2019-21; HMIS through 2023-24", "Survey-round and annual administrative publications", caveats=["HMIS administrative coverage exceeds NFHS survey coverage and is not substituted for it."])
    add("niti.sdg_index", "SDG India Index composite", "social", "NITI Aayog", "admin-mis", URLS["sdg"], "0-100 score", "SDG India Index 2023-24", "Irregular index edition", caveats=["Indicator composition changed between editions."])
    add("niti.multidimensional_poverty", "National multidimensional poverty headcount", "social", "NITI Aayog / NFHS", "large-survey", URLS["mpi"], "% population", "National MPI Progress Review 2023 (NFHS 2019-21)", "Survey-round publication")
    add("ncrb.prisoners", "NCRB undertrial and convicted prisoners", "governance", "Ministry of Home Affairs / NCRB Parliament answer", "parliament-answer", URLS["prisons"], "people", "Prison Statistics 2023; Parliament answer 24 March 2026", "Annual statistics with later Parliament disclosure", caveats=["Occupancy requires a separately validated capacity denominator."])
    add("ncrb.crime_disposal", "NCRB IPC/SLL conviction context", "governance", "Ministry of Home Affairs / NCRB", "admin-mis", URLS["crime"], "% completed trials", "NCRB through 2022; MHA Annual Report 2023-24", "Annual publication", caveats=["Conviction rate is conditional on completed trials and is not an incidence measure."])
    add("civic.rsf_vdem_freedom_house", "RSF, V-Dem and Freedom House indicators", "governance", "RSF / V-Dem / Freedom House", "third-party-index", URLS["vdem"], "mixed", "V-Dem v15 through 2024; RSF and Freedom House 2025", "Annual index editions", caveats=["Methodologies and constructs differ; trends are shown separately.", "Government objections to the RSF sample and methodology are linked alongside the index."])
    add("rbi.digital_fraud", "Card and internet fraud cases and amounts", "economy", "Reserve Bank of India Annual Report", "national-accounts-rbi", URLS["rbi_fraud"], "cases / ₹ crore", "RBI Annual Report 2024-25", "Annual publication")
    add("morth.road_safety", "Road accidents and fatalities", "economy", "Ministry of Road Transport and Highways", "admin-mis", URLS["road_safety"], "counts", "Road Accidents in India 2023", "Annual publication")
    add("mohfw.health_accounts", "Out-of-pocket health expenditure share", "social", "National Health Accounts, MoHFW", "admin-mis", URLS["health_accounts"], "% total health expenditure", "National Health Accounts 2022-23 (released 28 May 2026)", "Approximately three-year publication lag")
    add("cag.pmjay_audit", "CAG PM-JAY performance audit layer", "schemes", "Comptroller and Auditor General of India", "statutory-audit", URLS["pmjay_audit"], "qualitative findings", "CAG Union Report 11 of 2023", "Audit period September 2018-March 2021")
    current = catalog.load()
    current["series"] = [row for row in current["series"] if row["series_id"] != "phase5.formalization"]
    catalog.save(current)
