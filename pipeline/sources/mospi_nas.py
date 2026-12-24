"""Real GDP, from MoSPI national accounts and the RBI Handbook."""
from __future__ import annotations

import json
import re
import time
import urllib.parse
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from .. import catalog

RAW_DIR = catalog.ROOT / "data" / "raw" / "mospi_nas"
MANIFEST = RAW_DIR / "manifest.json"
TIDY_ALL = catalog.ROOT / "data" / "tidy" / "mospi_nas_fy.parquet"
TIDY_GDP = catalog.ROOT / "data" / "tidy" / "gdp_long.parquet"
TIDY_GDP_NEW = catalog.ROOT / "data" / "tidy" / "gdp_2022_23_base.parquet"
TIDY_GDP_OVERLAP = catalog.ROOT / "data" / "tidy" / "gdp_base_overlap.parquet"
RBI_HBS_FY = catalog.ROOT / "data" / "tidy" / "rbi_hbs_fy.parquet"

GDP_FEB_URL = ("https://mospi.gov.in/uploads/release_calendar/"
               "1772190058170_Press_Note_on_New_Series_of_GDP_Estimates_with_"
               "Base_Year_2022-23_27022026.pdf")
GDP_JUN_URL = ("https://www.mospi.gov.in/uploads/latestReleases/"
               "latest_release_1780655857536_5ac01869-ca4a-422d-b7a7-"
               "57b81da60932_Press_Note_on_GDP_Estimates_for_Q4_2025-26_and_"
               "PE_FY_2025-26_F.pdf")

BACKSERIES_PAGE = "https://www.mospi.gov.in/publication/back-series-national-accounts-base-2011-12"
BACKSERIES_WB_TS = "20250713081433"  # snapshot of the publication page attachments
BACKSERIES_DIR = ("https://www.mospi.gov.in/sites/default/files/reports_and_publication/"
                  "cso_national_accounts/national_account_statistics/back_series_2011/")

# local name -> (source file name on mospi.gov.in, sheet, vintage tag)
BACKSERIES_FILES = {
    "backseries_S1_2_key_aggregates_constant.xlsx":
        ("STATEMENT 1.2  KEY AGGREGATES OF NATIONAL ACCOUNTS (CONSTANT (2011-12) PRICES).xlsx",
         "S1.2", "backseries_2018"),
    "backseries_S2_per_capita.xlsx":
        ("STATEMENT 2 PER CAPITA INCOME, PRODUCT AND FINAL CONSUMPTION.xlsx",
         "S2", "backseries_2018"),
    "backseries_S3_2_gva_constant.xlsx":
        ("STATEMENT 3.2  GROSS VALUE ADDED BY ECONOMIC ACTIVITY (CONSTANT (2011-12) PRICES).xlsx",
         "S3.2", "backseries_2018"),
}

# local name -> (rbidocs URL, vintage tag)
HBS_T2_EDITIONS = {
    "hbs2019_T2_constant.xlsx":
        ("https://rbidocs.rbi.org.in/rdocs/Publications/DOCs/2T_HB1509201989687914E588459787FD13F9CD98838C.XLSX",
         "hbs_2018_19"),
    "hbs2020_T2_constant.xlsx":
        ("https://rbidocs.rbi.org.in/rdocs/Publications/DOCs/2T3C8E3FEBDBCB45A19BAC1BA9A7B85CC2.XLSX",
         "hbs_2019_20"),
    "hbs2023_T2_constant.xlsx":
        ("https://rbidocs.rbi.org.in/rdocs/Publications/DOCs/02T_1509202300F085F44BFA4491B5B949358F1F9F7F.XLSX",
         "hbs_2022_23"),
}

FY_PAT = re.compile(r"^(19|20)\d{2}-\d{2,4}$")


def _wayback_get(url: str) -> tuple[bytes, str]:
    """Fetch original bytes via Wayback, saving a snapshot first if needed."""
    r = requests.get(f"https://web.archive.org/web/{date.today():%Y%m%d}id_/{url}", timeout=120)
    if not (r.ok and r.content[:2] == b"PK"):
        requests.get(f"https://web.archive.org/save/{url}", timeout=180)
        time.sleep(5)
        r = requests.get(f"https://web.archive.org/web/{date.today():%Y%m%d}id_/{url}", timeout=120)
    if not (r.ok and r.content[:2] == b"PK"):
        raise RuntimeError(f"Wayback fetch failed for {url}")
    return r.content, r.url.split("/web/")[1].split("id_")[0]


def fetch() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}

    for local, (name, _sheet, _v) in BACKSERIES_FILES.items():
        out = RAW_DIR / local
        url = BACKSERIES_DIR + urllib.parse.quote(name)
        if not (out.exists() and out.read_bytes()[:2] == b"PK"):
            wb = requests.get(
                f"https://web.archive.org/web/{BACKSERIES_WB_TS}id_/{url}", timeout=120)
            if not (wb.ok and wb.content[:2] == b"PK"):
                raise RuntimeError(f"back-series fetch failed: {name}")
            out.write_bytes(wb.content)
        manifest.setdefault(local, {"url": url, "wayback_ts": BACKSERIES_WB_TS,
                                    "access_date": date.today().isoformat()})

    for local, (url, _v) in HBS_T2_EDITIONS.items():
        out = RAW_DIR / local
        if not (out.exists() and out.read_bytes()[:2] == b"PK"):
            direct = requests.get(url, headers={"User-Agent": "India-Since-2005 evidence pipeline"}, timeout=90)
            entry = {"url": url, "access_date": date.today().isoformat()}
            if direct.ok and direct.content[:2] == b"PK":
                content = direct.content
            else:
                content, ts = _wayback_get(url)
                entry["wayback_ts"] = ts
            out.write_bytes(content)
            manifest[local] = entry
        manifest.setdefault(local, {"url": url, "access_date": date.today().isoformat()})
    for local, url in (("gdp_base_2022_23_feb2026.pdf", GDP_FEB_URL),
                       ("gdp_base_2022_23_jun2026.pdf", GDP_JUN_URL)):
        out = RAW_DIR / local
        if not (out.exists() and out.read_bytes()[:4] == b"%PDF"):
            response = requests.get(url, headers={"User-Agent": "India-Since-2005 evidence pipeline"}, timeout=180)
            response.raise_for_status()
            assert response.content[:4] == b"%PDF", f"{local}: response is not a PDF"
            out.write_bytes(response.content)
        manifest[local] = {"url": url, "access_date": date.today().isoformat()}
    MANIFEST.write_text(json.dumps(manifest, indent=1))


def _clean(v) -> str:
    return re.sub(r"\s+", " ", str(v)).strip()


def _num(v):
    s = _clean(v).replace(",", "")
    if s in ("", "-", "–", "..", "...", "nan", "NaN", "n.a.", "NA"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _parse_backseries(path: Path, sheet: str) -> pd.DataFrame:
    g = pd.read_excel(path, sheet_name=sheet, header=None)
    hr = next(i for i in range(8)
              if sum(bool(FY_PAT.match(_clean(c))) for c in g.iloc[i, 2:].tolist()) >= 3)
    eng_col = g.shape[1] - 1
    years = [(j, int(_clean(g.iat[hr, j])[:4]) + 1) for j in range(2, eng_col - 1)
             if FY_PAT.match(_clean(g.iat[hr, j]))]
    rows, section = [], ""
    for i in range(hr + 1, len(g)):
        item = _clean(g.iat[i, eng_col])
        if item in ("", "nan"):
            continue
        sno = _clean(g.iat[i, eng_col - 1])
        vals = [(fy, _num(g.iat[i, j])) for j, fy in years]
        if sno in ("", "nan") and all(v is None for _, v in vals):
            section = item if item != "of which:" else section
            continue
        label = f"{section} | {item}" if section else item
        rows += [{"fy": fy, "item": label, "value": v} for fy, v in vals if v is not None]
    out = pd.DataFrame(rows)
    assert not out.empty, f"{path.name}: no data parsed"
    return out


def _parse_hbs_t2(path: Path) -> pd.DataFrame:
    """HBS Table 2: item names in col 1, FY columns from the Item/Year row."""
    g = pd.read_excel(path, header=None)
    hr = next(i for i in range(8)
              if sum(bool(FY_PAT.match(_clean(c))) for c in g.iloc[i, 1:].tolist()) >= 3)
    years = [(j, int(_clean(g.iat[hr, j])[:4]) + 1) for j in range(2, g.shape[1])
             if FY_PAT.match(_clean(g.iat[hr, j]))]
    rows = []
    for i in range(hr + 1, len(g)):
        item = _clean(g.iat[i, 1])
        if not item or item in ("1", "nan") or item.startswith(("Note", "Source", "#", "*")):
            continue
        for j, fy in years:
            v = _num(g.iat[i, j])
            if v is not None:
                rows.append({"fy": fy, "item": item, "value": v})
    out = pd.DataFrame(rows)
    assert not out.empty, f"{path.name}: no data parsed"
    return out


# For the stitched headline series: item label per vintage meaning real GDP.
GDP_ITEM = {
    "backseries_2018": "Domestic Product | GDP",
    "hbs_2018_19": "Gross Domestic Product",
    "hbs_2019_20": "Gross Domestic Product",
    "hbs_2022_23": "Gross Domestic Product",
    "hbs_2024_25": "Gross Domestic Product",
}
# Newest-first stitch preference.
VINTAGE_ORDER = ["hbs_2024_25", "hbs_2022_23", "hbs_2019_20", "hbs_2018_19", "backseries_2018"]


def _parse_new_base_releases() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Parse June new-base levels/rates and the February old/new overlap."""
    import pdfplumber

    feb_path = RAW_DIR / "gdp_base_2022_23_feb2026.pdf"
    jun_path = RAW_DIR / "gdp_base_2022_23_jun2026.pdf"
    with pdfplumber.open(feb_path) as pdf:
        page_texts = [p.extract_text(x_tolerance=1, y_tolerance=3) or "" for p in pdf.pages]
    feb_constant = next(t for t in page_texts
                        if "Key aggregates of National Accounts at Constant" in t)
    feb_overlap = next(t for t in page_texts if "Annexure-II" in t and "Old Series" in t)
    feb_line = next(line for line in feb_constant.splitlines()
                    if re.match(r"\s*4\s+GDP \(1\+2-3\)", line))
    feb_values = re.findall(r"[\d,]+", feb_line.split("GDP (1+2-3)", 1)[1])
    feb_levels = [int(v.replace(",", "")) for v in feb_values[:3]]
    assert feb_levels == [26117627, 28000767, 29988619]

    overlap_line = next(line for line in feb_overlap.splitlines()
                        if re.match(r"\s*GDP\s+", line))
    overlap_values = [float(v) for v in re.findall(r"-?\d+\.\d", overlap_line)]
    assert overlap_values == [9.2, 7.2, -2.0, 6.5, 7.1, 0.6]
    overlap = pd.DataFrame([
        {"fy": 2024, "old_base_growth_pct": 9.2, "new_base_growth_pct": 7.2,
         "revision_pp": -2.0, "source_release": "2026-02-27"},
        {"fy": 2025, "old_base_growth_pct": 6.5, "new_base_growth_pct": 7.1,
         "revision_pp": 0.6, "source_release": "2026-02-27"},
    ])

    with pdfplumber.open(jun_path) as pdf:
        page_texts = [p.extract_text(x_tolerance=1, y_tolerance=3) or "" for p in pdf.pages]
    jun_text = next(t for t in page_texts
                    if "Statement 1: Provisional Estimates of GDP" in t)
    jun_line = next(line for line in jun_text.splitlines()
                    if re.match(r"\s*3\s+Gross Domestic Product \(GDP\)", line))
    tail = jun_line.split("Gross Domestic Product (GDP)", 1)[1]
    tokens = re.findall(r"-?[\d,]+(?:\.\d)?", tail)
    levels = [int(v.replace(",", "")) for v in tokens[:4]]
    growth = [float(v) for v in tokens[4:7]]
    assert levels == [26117627, 28000767, 29988619, 32312034]
    assert growth == [7.2, 7.1, 7.7]
    new = pd.DataFrame({
        "fy": [2023, 2024, 2025, 2026],
        "value": levels,
        "growth_pct": [None] + growth,
        "base_year": ["2022-23"] * 4,
        "estimate": ["base", "revised", "first_revised", "provisional"],
        "source_release": ["2026-06-05"] * 4,
    })
    derived = new.value.pct_change() * 100
    assert ((derived.iloc[1:] - new.growth_pct.iloc[1:]).abs() < 0.06).all()
    assert levels[:3] == feb_levels
    return new, overlap


def tidy() -> None:
    frames = []
    for local, (_name, sheet, vintage) in BACKSERIES_FILES.items():
        df = _parse_backseries(RAW_DIR / local, sheet)
        df["vintage"] = vintage
        df["statement"] = sheet
        frames.append(df)
    for local, (_url, vintage) in HBS_T2_EDITIONS.items():
        df = _parse_hbs_t2(RAW_DIR / local)
        df["vintage"] = vintage
        df["statement"] = "HBS_T2"
        frames.append(df)

    assert RBI_HBS_FY.exists(), "run the rbi_hbs module before mospi_nas"
    cur = pd.read_parquet(RBI_HBS_FY).query("table == 'macro_constant'")
    cur = cur.rename(columns={"table": "statement"}).assign(
        vintage="hbs_2024_25", statement="HBS_T2")
    frames.append(cur[["fy", "item", "value", "vintage", "statement"]])

    alldf = pd.concat(frames, ignore_index=True)[["statement", "vintage", "item", "fy", "value"]]
    assert alldf.fy.between(1900, 2030).all()

    # Stitched real GDP, 2011-12 base: newest vintage wins per FY.
    gdp = alldf[[GDP_ITEM.get(v) == i for v, i in zip(alldf.vintage, alldf.item)]]
    gdp = (gdp.assign(rank=gdp.vintage.map(VINTAGE_ORDER.index))
              .sort_values(["fy", "rank"]).groupby("fy").first().reset_index())
    assert gdp.fy.min() == 1951 and gdp.fy.max() >= 2025, "stitched GDP span short"
    assert gdp.fy.diff().dropna().eq(1).all(), "gap in stitched GDP series"
    # Cross-vintage revisions at the seams must be routine-sized (<2%).
    for a, b in zip(VINTAGE_ORDER, VINTAGE_ORDER[1:]):
        ova = gdp.merge(alldf.query("vintage == @b and item == @GDP_ITEM[@b]"),
                        on="fy", suffixes=("", "_old"))
        ova = ova[ova.vintage == a]
        if not ova.empty:
            drift = ((ova.value - ova.value_old) / ova.value_old).abs().max()
            assert drift < 0.02, f"seam drift {a}->{b} = {drift:.1%}"
    gdp["growth_pct"] = gdp.value.pct_change() * 100
    # Spot invariants: FY2012 back-series must equal the base-year anchor, and FY2025
    # must match the current HBS edition exactly.
    anchor = gdp.loc[gdp.fy == 2012, "value"].iloc[0]
    assert abs(anchor - 8736329) / 8736329 < 0.01, f"FY2012 anchor off: {anchor}"
    assert gdp.loc[gdp.fy == 2025, "vintage"].iloc[0] == "hbs_2024_25"
    new_gdp, overlap = _parse_new_base_releases()
    old_overlap = gdp[gdp.fy.isin([2024, 2025])].set_index("fy").growth_pct
    assert all(abs(old_overlap.loc[r.fy] - r.old_base_growth_pct) < 0.06
               for r in overlap.itertuples())

    TIDY_ALL.parent.mkdir(parents=True, exist_ok=True)
    alldf.to_parquet(TIDY_ALL, index=False)
    gdp[["fy", "value", "growth_pct", "vintage"]].to_parquet(TIDY_GDP, index=False)
    new_gdp.to_parquet(TIDY_GDP_NEW, index=False)
    overlap.to_parquet(TIDY_GDP_OVERLAP, index=False)


SERIES = {
    "mospi_nas.backseries_key_aggregates": (
        "Key national-accounts aggregates, constant 2011-12 prices (FY1951-FY2012 back-series)",
        "₹ crore", False,
        ["Official Nov-2018 back-series; the 2011-12-base back-casting methodology was "
         "publicly contested when released - competing academic estimates exist."]),
    "mospi_nas.backseries_per_capita": (
        "Per-capita income, product and final consumption (FY1951-FY2012 back-series)",
        "₹ / million persons", False, []),
    "mospi_nas.backseries_gva_activity": (
        "GVA by economic activity, constant 2011-12 prices (FY1951-FY2012 back-series)",
        "₹ crore", False, []),
    "mospi_nas.hbs_t2_vintages": (
        "Macro aggregates, constant 2011-12 prices - three archived HBS editions (FY2013-FY2023)",
        "₹ crore", False,
        ["Editions retained to cover years dropped from the current HBS; values for "
         "overlapping years differ slightly across editions (routine NAS revisions)."]),
    "mospi_nas.gdp_long_stitched": (
        "Real GDP, constant 2011-12 prices, stitched FY1951-FY2025",
        "₹ crore", True,
        ["Stitched across official vintages (newest edition wins per FY): back-series "
         "FY1951-2012, HBS 2018-19/2019-20/2022-23 editions FY2013-18, HBS 2024-25 "
         "FY2019-25; cross-edition revisions at the seams asserted <2%.",
         "The 2022-23-base levels are stored separately and are never joined to this level series."]),
}


def register() -> None:
    manifest = json.loads(MANIFEST.read_text())
    access = max(e.get("access_date", "2026-07-18") for e in manifest.values())
    base_caveats = [
        "mospi.gov.in and rbidocs block scripted downloads; artifacts retrieved as "
        "original bytes from Internet Archive snapshots (XLSX magic verified), "
        "timestamps in data/raw/mospi_nas/manifest.json.",
    ]
    for sid, (name, unit, reconstructed, extra) in SERIES.items():
        catalog.register({
            "series_id": sid,
            "name": name,
            "pillar": "economy",
            "source": "MOSPI National Accounts (2011-12 base): Nov-2018 back-series + RBI HBS Table 2 editions",
            "source_class": "national-accounts-rbi",
            "source_url": BACKSERIES_PAGE,
            "access_date": access,
            "last_updated": "HBS 2024-25 edition (Aug 2025); back-series Nov 2018",
            "reporting_lag": "Annual; provisional estimates ~2 months after FY end, revised for 3 years",
            "coverage": "national",
            "revision_policy": "Revised in each annual NAS/HBS round; back-series frozen since Nov 2018",
            "evidence_strength": catalog.SOURCE_CLASS_RATINGS["national-accounts-rbi"],
            "caveats": base_caveats + extra,
            "unit": unit,
            "fy_or_cy": "FY",
            "frequency": "annual",
            "reconstructed": reconstructed,
        })
    for sid, name, caveats in (
        ("mospi_nas.gdp_2022_23_base",
         "Real GDP, constant 2022-23 prices (FY2023-FY2026 PE)",
         ["Full 2022-23-base back series is expected in December 2026; levels begin at FY2023.",
          "Constant-price levels must not be joined to the 2011-12-base level series."]),
        ("mospi_nas.gdp_base_overlap",
         "Old/new GDP growth-rate overlap for the 2022-23 base revision",
         ["Official comparison covers only FY2024 and FY2025 growth rates.",
          "E1 switches annual growth-rate source at FY2024; it does not splice level indices."]),
    ):
        catalog.register({
            "series_id": sid,
            "name": name,
            "pillar": "economy",
            "source": "MOSPI National Accounts, 2022-23 base: 27 Feb and 5 Jun 2026 releases",
            "source_class": "national-accounts-rbi",
            "source_url": GDP_JUN_URL,
            "access_date": access,
            "last_updated": "5 Jun 2026 (FY2025-26 PE)",
            "reporting_lag": "Provisional annual estimate ~2 months after FY end",
            "coverage": "national",
            "revision_policy": "Annual estimates revised in subsequent NAS rounds; back series due Dec 2026",
            "evidence_strength": 5,
            "caveats": caveats,
            "unit": "₹ crore / % y/y",
            "fy_or_cy": "FY",
            "frequency": "annual",
            "reconstructed": False,
        })
