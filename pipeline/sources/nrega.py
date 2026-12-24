"""MGNREGA work, wages and payment timing, from the NREGASoft portal."""
from __future__ import annotations

import html
import json
import re
from datetime import date
from urllib.parse import parse_qs, urlparse

import pandas as pd
import requests

from .. import catalog

RAW = catalog.ROOT / "data" / "raw" / "nrega"
MANIFEST = RAW / "manifest.json"
TIDY = catalog.ROOT / "data" / "tidy" / "nrega_national.parquet"
LIABILITIES = catalog.ROOT / "data" / "tidy" / "nrega_liabilities.parquet"

FILES = {
    "at_a_glance.html": "https://mnregaweb4.dord.gov.in/netnrega/nrega_ataglance/national_dashboard_detail.aspx",
    "rs_au1902.pdf": "https://sansad.in/getFile/annex/251/AU1902.pdf?source=pqars",
    "rs_au1699.pdf": "https://sansad.in/getFile/annex/258/AU1699.pdf?source=pqars",
    "rs_au1577.pdf": "https://sansad.in/getFile/annex/269/AU1577_6no1wJ.pdf?source=pqars",
    "regime_break.html": "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2279995&lang=1&reg=48",
}

# Values are transcribed from the two official Parliament tables and verified against
# their PDF text during tidy().
DEMAND_OFFERED = {
    2015: (464.64, 463.76, "rs_au1902.pdf"),
    2016: (534.82, 533.39, "rs_au1902.pdf"),
    2017: (569.30, 567.66, "rs_au1902.pdf"),
    2018: (573.16, 571.79, "rs_au1902.pdf"),
    2019: (587.67, 583.23, "rs_au1902.pdf"),
    2020: (617.00, 615.00, "rs_au1699.pdf"),
    2021: (853.92, 852.96, "rs_au1577.pdf"),
    2022: (805.13, 801.50, "rs_au1577.pdf"),
    2023: (690.34, 689.21, "rs_au1577.pdf"),
    2024: (651.61, 650.65, "rs_au1577.pdf"),
    2025: (632.66, 631.62, "rs_au1577.pdf"),
}

METRICS = {
    "16.Women Persondays out of Total (%)": "women_persondays_pct",
    "17.Average days of employment provided per Household": "avg_days_per_worked_hh",
    "19.Total No of HHs completed 100 Days of Wage Employment": "completed_100_hh",
    "20.Total Households Worked[In Cr]": "worked_hh_crore",
    "30.Total center release(In Cr.)": "centre_release_crore",
    "31.Total Availability(In Cr.)": "available_funds_crore",
    "34.Wages[In Cr]": "wages_crore",
    "35.Material and skilled Wages[In Cr]": "material_skilled_crore",
    "37.Total Adm Expenditure[In Cr]": "admin_expenditure_crore",
    "41.% payments generated within 15 days": "timely_payments_pct",
}


def fetch() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    session = requests.Session()
    session.headers["User-Agent"] = "India-Since-2005 evidence pipeline"
    for name, url in FILES.items():
        out = RAW / name
        if not out.exists():
            response = session.get(url, timeout=120)
            response.raise_for_status()
            if name.endswith(".pdf"):
                assert response.content[:4] == b"%PDF", f"{name}: not PDF"
                out.write_bytes(response.content)
            else:
                assert len(response.content) > 5000, f"{name}: suspicious response"
                out.write_bytes(response.content)
        manifest[name] = {"url": url, "access_date": date.today().isoformat()}
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")


def _pdf_text(name: str) -> str:
    import pdfplumber
    with pdfplumber.open(RAW / name) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def _metric_history(page: str) -> dict[str, dict[int, float]]:
    result: dict[str, dict[int, float]] = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, flags=re.S | re.I):
        plain = html.unescape(re.sub(r"<[^>]+>", " ", row))
        plain = re.sub(r"\s+", " ", plain).strip()
        href = re.search(r'href="([^"]*rptCounter_national_lvl[^\"]+)"', row, re.I)
        if not href:
            continue
        label = re.sub(r"\s+", " ", plain).strip()
        label = next((key for key in METRICS if key in label), "")
        if not label:
            continue
        query = parse_qs(urlparse(html.unescape(href.group(1))).query)
        values: dict[int, float] = {}
        pairs = [(query.get("Cfin_year", [""])[0], query.get("Vc", [""])[0])]
        for i in range(1, 15):
            pairs.append((query.get(f"{i}pfin_year", [""])[0], query.get(f"V{i}", [""])[0]))
        for fy_label, value in pairs:
            if not fy_label or not value:
                continue
            match = re.search(r"(\d{4})-(\d{4})", fy_label)
            if not match:
                continue
            fy = int(match.group(2))
            if fy in values:
                # Each link carries 15 slots but only 14 distinct years.
                break
            values[fy] = float(value.replace(",", ""))
        result[METRICS[label]] = values
    missing = set(METRICS.values()) - set(result)
    assert not missing, f"At-a-Glance metrics missing: {sorted(missing)}"
    early = {name: min(values) for name, values in result.items() if min(values) < 2015}
    assert not early, f"Pre-FY2015 years are label-shifted, not usable: {early}"
    return result


def _verify_parliament_tables() -> None:
    early = re.sub(r"[\s,]+", " ", _pdf_text("rs_au1902.pdf"))
    middle = re.sub(r"[\s,]+", " ", _pdf_text("rs_au1699.pdf"))
    late = re.sub(r"[\s,]+", " ", _pdf_text("rs_au1577.pdf"))
    for fy, (demanded, offered, source) in DEMAND_OFFERED.items():
        text = {"rs_au1902.pdf": early, "rs_au1699.pdf": middle,
                "rs_au1577.pdf": late}[source]
        candidates = [(f"{demanded:.2f}", f"{offered:.2f}"),
                      (f"{demanded / 100:.2f}", f"{offered / 100:.2f}")]
        assert any(a in text and b in text for a, b in candidates), f"FY{fy}: Parliament values missing"


def tidy() -> None:
    page = (RAW / "at_a_glance.html").read_text(errors="ignore")
    histories = _metric_history(page)
    persondays_direct: dict[int, float] = {}
    pd_row = re.search(r"11\.Persondays of Central Liability.*?</tr>", page, re.S)
    if pd_row:
        cells = re.findall(r'<td[^>]*align="right"[^>]*>([\d,.]+)</td>', pd_row.group(0))
        for fy, value in zip((2027, 2026, 2025, 2024, 2023, 2022), cells):
            persondays_direct[fy] = float(value.replace(",", ""))
    _verify_parliament_tables()
    rows = []
    for fy in range(2015, 2026):
        demanded_lakh, offered_lakh, source_ref = DEMAND_OFFERED[fy]
        row = {name: values.get(fy) for name, values in histories.items()}
        row.update({
            "fy": fy,
            "regime": "MGNREGA 2005",
            "demanded_hh": int(round(demanded_lakh * 100_000)),
            "offered_hh": int(round(offered_lakh * 100_000)),
            "unmet_demand_pct": (demanded_lakh - offered_lakh) / demanded_lakh * 100,
            "demand_source_ref": source_ref,
        })
        row["worked_hh"] = int(round(row.pop("worked_hh_crore") * 10_000_000))
        row["persondays_crore"] = persondays_direct.get(
            fy, row["avg_days_per_worked_hh"] * row["worked_hh"] / 10_000_000)
        row["persondays_reconstructed"] = fy not in persondays_direct
        row["completed_100_hh"] = int(round(row["completed_100_hh"]))
        row["completed_100_share_pct"] = row["completed_100_hh"] / row["worked_hh"] * 100
        row["expenditure_crore"] = (
            row.pop("wages_crore") + row.pop("material_skilled_crore")
            + row.pop("admin_expenditure_crore")
        )
        rows.append(row)
    frame = pd.DataFrame(rows).sort_values("fy")
    assert frame.fy.tolist() == list(range(2015, 2026))
    assert frame.unmet_demand_pct.between(0, 10).all()
    frame.to_parquet(TIDY, index=False)

    liability_text = _pdf_text("rs_au1577.pdf")
    for token in ("7863.37", "1340.07", "05.12.2025"):
        assert token in liability_text, f"liability evidence missing: {token}"
    liabilities = pd.DataFrame([
        {"fy": 2025, "as_of": "2025-12-05", "pending_wage_crore": 1340.07,
         "pending_material_crore": 7863.37, "pending_total_crore": 9203.44,
         "source_ref": "rs_au1577.pdf"},
    ])
    available = frame.set_index("fy").available_funds_crore
    liabilities["pending_pct_available"] = liabilities.apply(
        lambda r: r.pending_total_crore / available.loc[r.fy] * 100, axis=1)
    liabilities["year_end_comparable"] = False
    liabilities.to_parquet(LIABILITIES, index=False)


def register() -> None:
    common = dict(
        pillar="schemes", source="MGNREGA NREGASoft and Parliament records",
        source_class="admin-mis", source_url=FILES["at_a_glance.html"],
        access_date=date.today().isoformat(), last_updated="18 July 2026 live MIS; FY2025 scored cutoff",
        reporting_lag="Live MIS; Parliament corroboration varies", coverage="national",
        revision_policy="NREGASoft historical values may be revised",
        evidence_strength=4, fy_or_cy="FY", frequency="annual", reconstructed=False,
    )
    entries = [
        ("demand", "Households demanding and offered employment", "households",
         ["Offered employment is used for unmet demand; availed/ worked is retained separately.",
          "ABPS transition and job-card deletion may suppress registered demand."]),
        ("implementation", "MGNREGA employment implementation", "mixed",
         ["FY2015-FY2025 only; the successor regime is not merged."]),
        ("finance", "MGNREGA funds and expenditure", "₹ crore",
         ["Expenditure is reconstructed as wages plus material/skilled wages plus administration."]),
        ("payment_timeliness", "MGNREGA payments generated within 15 days", "%",
         ["MIS measures FTO/payment generation, not the worker's final bank-credit date."]),
    ]
    for suffix, name, unit, caveats in entries:
        catalog.register({"series_id": f"nrega.{suffix}", "name": name, "unit": unit,
                          "caveats": caveats, **common})
    catalog.register({
        "series_id": "nrega.pending_liabilities", "name": "MGNREGA pending liabilities",
        "pillar": "schemes", "source": "Rajya Sabha Unstarred Question 1577",
        "source_class": "parliament-answer", "source_url": FILES["rs_au1577.pdf"],
        "access_date": date.today().isoformat(), "last_updated": "5 December 2025 observation",
        "reporting_lag": "Irregular committee snapshots", "coverage": "national",
        "revision_policy": "As reported at each committee evidence date", "evidence_strength": 4,
        "caveats": ["The available national total is not a year-end series: material includes FY2025-26 pending amounts and FY2024-25 actuals.",
                    "West Bengal's separately reported, verification-subject liability is excluded from the published total.",
                    "A continuous FY2015-FY2025 year-end trend was not located, so the registered trend cannot be scored."],
        "unit": "₹ crore", "fy_or_cy": "FY", "frequency": "irregular", "reconstructed": True,
    })


def main() -> None:
    fetch(); tidy(); register()


if __name__ == "__main__":
    main()
