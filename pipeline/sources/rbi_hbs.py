"""RBI Handbook of Statistics on the Indian Economy."""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

import pandas as pd

from .. import catalog

RAW_DIR = catalog.ROOT / "data" / "raw" / "rbi_hbs"
MANIFEST = RAW_DIR / "manifest.json"
TIDY_FY = catalog.ROOT / "data" / "tidy" / "rbi_hbs_fy.parquet"
TIDY_MONTHLY = catalog.ROOT / "data" / "tidy" / "rbi_hbs_monthly.parquet"

LISTING_URL = (
    "https://www.rbi.org.in/scripts/AnnualPublications.aspx"
    "?head=Handbook+of+Statistics+on+Indian+Economy"
    "&fromdate=08/28/2025&todate=08/31/2025"
)
EDITION = "HBS 2024-25 (released 29 Aug 2025)"

# table number -> slug; orientation: 'year_col' (items x years) | 'year_row'
TABLES = {
    2: ("macro_constant", "year_col"),
    3: ("gva_components", "year_col"),
    13: ("gcf", "year_col_item2"),
    37: ("cpi_annual", "year_row"),
    44: ("scb_aggregates", "year_row"),
    89: ("centre_deficits", "year_row"),
    90: ("centre_receipts", "year_row"),
    92: ("centre_expenditure", "year_row"),
    95: ("centre_capex_budgetary", "year_row"),
    107: ("centre_liabilities", "year_row"),
    236: ("centre_fiscal_ratios", "year_row"),
    239: ("govt_debt_ratios", "year_row"),
    135: ("inr_rates", "year_row_cy"),
    147: ("forex_reserves", "year_row"),
    162: ("cpi_monthly", "monthly_panels"),
    226: ("growth_rates_constant", "year_col"),
}

FY_PAT = re.compile(r"^(19|20)\d{2}-\d{2,4}$")
CY_PAT = re.compile(r"^(19|20)\d{2}$")
MONTHS = ["Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar"]


def _path(n: int) -> Path:
    return RAW_DIR / f"T{n:03d}_{TABLES[n][0]}.xlsx"


def fetch() -> None:
    """Check that the Handbook files are present. They cannot be downloaded by script."""
    missing = [_path(number).name for number in TABLES if not _path(number).exists()]
    if missing:
        raise FileNotFoundError(f"Put these files in {RAW_DIR}: {', '.join(missing)}")


def _clean(v) -> str:
    return re.sub(r"\s+", " ", str(v)).strip()


def _num(v):
    s = _clean(v).replace(",", "")
    s = re.sub(r"[#*@$£†]+$", "", s)
    if s in ("", "-", "–", "..", "...", "nan", "NaN", "n.a.", "NA"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _grid(n: int) -> pd.DataFrame:
    return pd.read_excel(_path(n), header=None)


def _find_year_header_row(g: pd.DataFrame) -> int:
    """Row index whose cells (from col 2 on) are mostly FY labels -> year-col table."""
    for i in range(min(8, len(g))):
        cells = [_clean(c) for c in g.iloc[i, 1:].tolist()]
        if sum(bool(FY_PAT.match(c)) for c in cells) >= 3:
            return i
    raise AssertionError("no year header row found (format drift?)")


# A section label inside the body of a year-col sheet.
_PRICE_BASIS = re.compile(r"\b((?:Constant|Current) Prices)\b", re.I)
# Rows that look like a section label but are not one.
_NOT_A_SECTION = re.compile(r"^\(|Amount in|^Items?\s*/\s*Year$|^\(?Per cent\)?$", re.I)


def _section_label(text: str) -> str | None:
    if not text or _NOT_A_SECTION.search(text):
        return None
    m = _PRICE_BASIS.search(text)
    return m.group(1).title() if m else text


def _parse_year_col(n: int, item_col: int = 1, grid: pd.DataFrame | None = None) -> pd.DataFrame:
    g = _grid(n) if grid is None else grid
    hr = _find_year_header_row(g)
    years, ycols = [], []
    for j in range(item_col + 1, g.shape[1]):
        c = _clean(g.iat[hr, j])
        if FY_PAT.match(c):
            years.append(int(c[:4]) + 1)
            ycols.append(j)
    # The first panel's label usually sits in the title block above the year header, so
    # seed from there; later panels label themselves in the body.
    section = None
    for i in range(hr):
        m = _PRICE_BASIS.search(_clean(g.iat[i, item_col]))
        if m:
            section = m.group(1).title()
    rows = []
    for i in range(hr + 1, len(g)):
        item = _clean(g.iat[i, item_col])
        if not item or item in ("1", "2", "nan") or item.startswith(("Note", "Source", "#", "*")):
            continue
        values = [(fy, _num(g.iat[i, j])) for fy, j in zip(years, ycols)]
        if not any(v is not None for _, v in values):
            # No figures on this row: either a panel label or a repeated header.
            label = _section_label(item)
            if label:
                section = label
            continue
        for fy, v in values:
            if v is not None:
                rows.append({"fy": fy, "item": item, "value": v, "section": section})
    out = pd.DataFrame(rows)
    assert not out.empty, f"T{n}: no data parsed"
    # Qualify only when the body actually holds more than one panel.
    if out.section.nunique(dropna=False) > 1:
        out["item"] = out.section.fillna("") + " | " + out.item
        out["item"] = out.item.str.lstrip(" |")
    return out.drop(columns="section")


def _parse_year_row(n: int, cy: bool = False, grid: pd.DataFrame | None = None) -> pd.DataFrame:
    g = _grid(n) if grid is None else grid
    pat = CY_PAT if cy else FY_PAT
    # First data row = first row whose col-1 matches the year pattern.
    data_rows = [i for i in range(len(g)) if pat.match(_clean(g.iat[i, 1]))]
    assert data_rows, f"T{n}: no year rows found"
    first = data_rows[0]
    # Header rows: everything between the units line and the first data row, excluding
    # the '1 2 3' column-number line.
    header_rows = [i for i in range(first)
                   if not all(_clean(c) in ("", "nan") or _clean(c).isdigit()
                              for c in g.iloc[i, 1:].tolist())][-2:]
    names = {}
    for j in range(2, g.shape[1]):
        parts = []
        for i in header_rows:
            c = _clean(g.iat[i, j])
            if c not in ("", "nan") and not c.isdigit():
                parts.append(c)
        names[j] = " | ".join(parts) if parts else f"col{j}"
    # Merged group headers span several columns but carry their text in only the first,
    # so a sub-column inherits nothing and two different measures can end up with the
    # same name.
    owner = {}
    carried = None
    for j in range(2, g.shape[1]):
        c = _clean(g.iat[header_rows[0], j])
        if c not in ("", "nan") and not c.isdigit() and c.lower() != "of which":
            carried = c
        owner[j] = carried
    ambiguous = {name for name, count in Counter(names.values()).items() if count > 1}
    for j, name in names.items():
        if name in ambiguous and owner[j] and owner[j] != name:
            names[j] = f"{owner[j]} | {name}"
    rows = []
    for i in data_rows:
        ylabel = _clean(g.iat[i, 1])
        fy = int(ylabel) if cy else int(ylabel[:4]) + 1
        for j in range(2, g.shape[1]):
            v = _num(g.iat[i, j])
            if v is not None:
                rows.append({"fy": fy, "item": names[j], "value": v})
    out = pd.DataFrame(rows)
    assert not out.empty, f"T{n}: no data parsed"
    return out


def _parse_cpi_monthly(n: int = 162, grid: pd.DataFrame | None = None) -> pd.DataFrame:
    """Panels (CPI Rural / Urban / Combined), each: FY rows x month columns Apr..Mar."""
    g = _grid(n) if grid is None else grid
    # Month header row
    mh = None
    for i in range(min(6, len(g))):
        cells = [_clean(c).rstrip(".") for c in g.iloc[i, 2:].tolist()]
        if "Apr" in cells and "Mar" in cells:
            mh = i
            break
    assert mh is not None, "T162: month header not found"
    mcols = {}
    for j in range(2, g.shape[1]):
        c = _clean(g.iat[mh, j]).rstrip(".")
        if c in MONTHS:
            mcols[j] = c
    panel = None
    rows = []
    for i in range(mh + 1, len(g)):
        c1 = _clean(g.iat[i, 1])
        if c1.startswith("CPI") or (c1.startswith("-") and panel):
            panel = c1  # keep the full panel title; sub-panels ('- ...') replace it
            continue
        if FY_PAT.match(c1) and panel:
            fy = int(c1[:4]) + 1
            for j, mon in mcols.items():
                v = _num(g.iat[i, j])
                if v is not None:
                    # Apr-Dec belong to fy-1 calendar year; Jan-Mar to fy.
                    cal_year = fy - 1 if mon in MONTHS[:9] else fy
                    rows.append({"fy": fy, "year": cal_year,
                                 "month": MONTHS.index(mon) + 4 if mon in MONTHS[:9]
                                 else MONTHS.index(mon) - 8,
                                 "panel": panel, "value": v})
    out = pd.DataFrame(rows)
    assert not out.empty and "Combined" in " ".join(out.panel.unique()), "T162: parse failed"
    return out


def _check_no_colliding_keys(fy_df: pd.DataFrame) -> None:
    """One (table, item, fy) must name one number."""
    grouped = fy_df.groupby(["table", "item", "fy"])["value"].nunique()
    clashes = grouped[grouped > 1]
    if len(clashes):
        sample = clashes.head(5).index.tolist()
        raise AssertionError(
            f"{len(clashes)} (table, item, fy) keys hold more than one value - "
            f"a column header was flattened away. Examples: {sample}")


def tidy() -> None:
    frames = []
    for n, (slug, kind) in TABLES.items():
        if kind == "monthly_panels":
            continue
        if kind == "year_col":
            df = _parse_year_col(n)
        elif kind == "year_col_item2":
            df = _parse_year_col(n, item_col=2)
        elif kind == "year_row_cy":
            df = _parse_year_row(n, cy=True)
        else:
            df = _parse_year_row(n)
        df["table"] = slug
        frames.append(df)
    fy_df = pd.concat(frames, ignore_index=True)[["table", "item", "fy", "value"]]
    assert fy_df.fy.between(1900, 2030).all()
    _check_no_colliding_keys(fy_df)
    # Spot invariants against the published handbook (fail loudly on drift):
    gdp25 = fy_df.query("table=='macro_constant' and fy==2025 and item=='Gross Domestic Product'")
    assert not gdp25.empty, "FY2025 GDP missing from T2"
    TIDY_FY.parent.mkdir(parents=True, exist_ok=True)
    fy_df.to_parquet(TIDY_FY, index=False)

    monthly = _parse_cpi_monthly()
    monthly.to_parquet(TIDY_MONTHLY, index=False)


SERIES = {
    "rbi_hbs.macro_constant": ("Macro aggregates, constant 2011-12 prices (FY2019+)", "₹ crore",
                               ["2011-12 base; FY2023+ superseded by the 2022-23-base series for headline use."]),
    "rbi_hbs.gva_components": (
        "GVA by sector, at constant and current prices (FY2019+)", "₹ crore",
        ["The sheet prints two panels under one table number - the same sectors at "
         "2011-12 constant prices and again at current prices - so every item is "
         "prefixed with its price basis. Until 2026-08-01 the two were stored under "
         "one name and a reader of this series could not tell which basis a figure "
         "was on. The two are never compared or combined."]),
    "rbi_hbs.gcf": ("Gross capital formation by institutional sector", "₹ crore", []),
    "rbi_hbs.growth_rates_constant": (
        "Growth rates and investment ratios (FY2019+)", "%",
        ["The sheet holds two blocks that share a per-cent unit and mean different "
         "things: annual growth rates, and capital formation as a share of GDP. "
         "Each item carries its block, because 'Gross Capital Formation = 37.35' "
         "is a ratio to GDP and reads as a growth rate without it."]),
    "rbi_hbs.cpi_annual": (
        "CPI annual averages (IW/AL/New CPI), long series (FY1994+)", "index",
        ["Not a continuous index. The published series carries base changes inside "
         "it and the level resets at each: CPI-AL at FY1996 (1960-61 to 1986-87 "
         "base), CPI-IW at FY2006 (1982 to 2001) and again at FY2021 (2001 to "
         "2016). A year-on-year change computed across a reset is meaningless, and "
         "no linking factor is applied here to bridge one."]),
    "rbi_hbs.cpi_monthly": ("CPI monthly index by Rural/Urban/Combined panels", "index (2012=100)",
                            ["HBS shows recent years only (~FY2022+); the full monthly CPI-C series "
                             "for the inflation-band test comes from the mospi module."]),
    "rbi_hbs.scb_aggregates": ("Scheduled commercial banks: deposits, credit (FY1966+)", "₹ crore", []),
    "rbi_hbs.centre_deficits": ("Centre's key deficit indicators (FY1987+)", "₹ crore", []),
    "rbi_hbs.centre_capex_budgetary": (
        "Gross capital formation from the Centre's budgetary resources (FY1982-FY2018)",
        "₹ crore",
        ["This table has not been extended in the current Handbook edition: it ends "
         "at FY2018, whose figures are the Budget Estimates and whose FY2017 "
         "figures are Revised Estimates, per RBI's own note. It cannot describe "
         "anything after FY2018.",
         "Both halves of the sheet carry a column called Total - capital formation "
         "by the Centre, and financial assistance for capital formation - so each "
         "is prefixed with the half it belongs to."]),
    "rbi_hbs.centre_receipts": (
        "Centre's receipts: net tax (direct/indirect), non-tax and revenue receipts (FY1979+)",
        "₹ crore", []),
    "rbi_hbs.centre_expenditure": (
        "Centre's expenditure: revenue, capital, interest payments and subsidies (FY1987+)",
        "₹ crore", []),
    "rbi_hbs.centre_liabilities": (
        "Outstanding liabilities of the Central Government, by component (FY1997+)",
        "₹ crore",
        ["Internal debt includes Market Stabilisation Scheme liabilities for FY2005-FY2013, and "
         "includes Extra-Budgetary Resources borrowings from FY2017 onward (RBI's own notes to "
         "the table). Comparisons spanning either boundary are not like-for-like."]),
    "rbi_hbs.govt_debt_ratios": (
        "Centre, state and combined government liabilities as a percentage of GDP (FY1985+)",
        "% of GDP",
        ["The Centre-only and combined Centre-plus-states lines are different perimeters and are "
         "never joined; neither is comparable in level with IMF WEO general-government debt.",
         "Each year's ratio uses the GDP measure current when it was published, so the series "
         "spans successive GDP base revisions rather than being restated on one base."]),
    "rbi_hbs.centre_fiscal_ratios": (
        "Centre's select fiscal indicators as a percentage of GDP (FY1984+)",
        "% of GDP",
        ["Each year's ratio uses the GDP measure current when it was published, so the series "
         "spans successive GDP base revisions (2004-05 and 2011-12 among them) rather than "
         "being restated on one base. Ratios are comparable to contemporaneous official "
         "reporting; treat cross-base level comparisons as bridged, not direct."]),
    "rbi_hbs.inr_rates": ("INR exchange rates, CY annual averages", "₹ per unit", []),
    "rbi_hbs.forex_reserves": (
        "Foreign exchange reserves by component, end-FY (FY1968+)", "₹ crore / US$ mn",
        ["Each component is published in both rupees and US dollars, and every item "
         "names both its component and its currency. Until 2026-08-01 the five "
         "dollar columns shared a single name, so gold, foreign currency assets, "
         "SDRs, the reserve tranche position and the total were indistinguishable "
         "from one another in dollars.",
         "The two currency series are not a conversion of one another at any single "
         "rate: each is RBI's own published figure, and the rupee series moves with "
         "the exchange rate as well as with the reserve position."]),
}


def register() -> None:
    manifest = json.loads(MANIFEST.read_text())
    wayback = sorted({e.get("wayback_ts", "")[:8] for e in manifest.values() if e.get("wayback_ts")})
    access = max(e.get("access_date", "2026-07-18") for e in manifest.values())
    base_caveats = [
        "Official RBI XLSX retrieved via Internet Archive snapshot(s) "
        f"({', '.join(wayback)}) because rbidocs blocks scripted downloads; "
        "artifact bytes are RBI's own (XLSX magic verified).",
    ]
    for sid, (name, unit, extra) in SERIES.items():
        catalog.register({
            "series_id": sid,
            "name": name,
            "pillar": "economy",
            "source": f"RBI Handbook of Statistics ({EDITION})",
            "source_class": "national-accounts-rbi",
            "source_url": LISTING_URL,
            "access_date": access,
            "last_updated": EDITION,
            "reporting_lag": "Annual edition; data through FY2025",
            "coverage": "national",
            "revision_policy": "Restated in each annual HBS edition",
            "evidence_strength": catalog.SOURCE_CLASS_RATINGS["national-accounts-rbi"],
            "caveats": base_caveats + extra,
            "unit": unit,
            "fy_or_cy": "CY" if sid == "rbi_hbs.inr_rates" else "FY",
            "frequency": "monthly" if sid == "rbi_hbs.cpi_monthly" else "annual",
            "reconstructed": False,
        })
