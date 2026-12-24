"""Union Budget at a Glance, Table 1."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from .. import catalog

RAW_DIR = catalog.ROOT / "data" / "raw" / "budget_cga"
MANIFEST = RAW_DIR / "manifest.json"
TIDY = catalog.ROOT / "data" / "tidy" / "budget_bag.parquet"

IB = "https://www.indiabudget.gov.in/"
SOURCE_PAGE = IB + "previous_union_budget.php"

# In stacking order: later files override earlier ones per (fy, estimate, item). local
# name -> (url, wayback_ts or None)
FILES = {
    "bag1_2013_14.xls": ("http://indiabudget.gov.in/budget2013-2014/ub2013-14/bag/bag1.xls", "20180112143727"),
    "bag1_2014_15.xls": (IB + "budget_archive/ub2014-15/bag/bag1.xls", None),
    "bag1_2015_16.xls": (IB + "budget_archive/ub2015-16/bag/bag1.xls", None),
    "bag1_2016_17.xls": (IB + "budget_archive/ub2016-17/bag/bag1.xls", None),
    "bag1_2017_18.xlsx": ("http://www.indiabudget.gov.in:80/budget2017-2018/ub2017-18/bag/bag1.xlsx", "20180305032808"),
    "bag1_2018_19.xlsx": ("https://www.indiabudget.gov.in/budget2018-2019/ub2018-19/bag/bag1.xlsx", "20240623163852"),
    "bag1_2019_20.xlsx": (IB + "budget2019-20/doc/Budget_at_Glance/bag1.xlsx", None),
    "bag1_2020_21.xlsx": (IB + "budget2020-21/doc/Budget_at_Glance/bag1.xlsx", None),
    "bag1_2021_22.xls": (IB + "budget2021-22/doc/Budget_at_Glance/bag1.xls", None),
    "bag1_2022_23.xls": (IB + "budget2022-23/doc/Budget_at_Glance/bag1.xls", None),
    "bag1_2023_24.xls": (IB + "budget2023-24/doc/Budget_at_Glance/bag1.xls", None),
    # The 2024-25 xls files are dead links (never archived) - PDF parsed instead.
    "bag1_2024_25.pdf": (IB + "budget2024-25/doc/Budget_at_Glance/bag1.pdf", None),
    "bag1_2025_26.xlsx": (IB + "budget2025-26/doc/Budget_at_Glance/bag1.xlsx", None),
    "bag_2026_27.xlsx": (IB + "doc/Budget_at_Glance/budget_at_a_glance.xlsx", None),
}

FY_PAT = re.compile(r"^(19|20)\d{2}-\d{2,4}")

# (item_id, regex on the cleaned, de-numbered English label).
ITEM_PATTERNS = [
    ("effective_revenue_deficit", r"^Effective Revenue( Deficit)?"),
    ("revenue_deficit", r"^Revenue Deficit"),
    ("fiscal_deficit", r"^Fiscal Deficit"),
    ("primary_deficit", r"^Primary Deficit"),
    ("revenue_expenditure", r"^Revenue Expenditure"),
    ("capital_expenditure", r"^Capital Expenditure"),
    ("effective_capital_expenditure", r"^Effective Capital Expenditure"),
    ("revenue_expenditure", r"^On Revenue Account"),
    ("capital_expenditure", r"^On Capital Account"),
    ("interest_payments", r"^(Of [Ww]hich, )?Interest Payments"),
    ("grants_capital_assets", r"^(Of [Ww]hich, )?Grants.{0,12}for [Cc]rea"),
    ("total_expenditure", r"^Total Expenditure"),
    ("revenue_receipts", r"^Revenue Receipts"),
    ("tax_revenue_net", r"^Tax Revenue"),
    ("non_tax_revenue", r"^Non.?Tax Revenue"),
    ("capital_receipts", r"^Capital Receipts"),
    ("recovery_of_loans", r"^Recover(y|ies) of Loans"),
    ("other_receipts", r"^Other Receipts"),
    ("borrowings", r"^Borrowings and [Oo]ther"),
]
DEFICIT_ITEMS = {"revenue_deficit", "effective_revenue_deficit",
                 "fiscal_deficit", "primary_deficit"}


def fetch() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    for local, (url, ts) in FILES.items():
        out = RAW_DIR / local
        magic = (b"%P",) if local.endswith(".pdf") else (b"PK", b"\xd0\xcf")
        if out.exists() and out.read_bytes()[:2] in magic:
            manifest.setdefault(local, {"url": url, "access_date": date.today().isoformat(),
                                        **({"wayback_ts": ts} if ts else {})})
            continue
        u = f"http://web.archive.org/web/{ts}id_/{url}" if ts else url
        r = requests.get(u, headers={"User-Agent": "India-Since-2005 evidence pipeline"}, timeout=120)
        if not (r.ok and r.content[:2] in magic):
            raise RuntimeError(f"bag1 fetch failed: {local} ({r.status_code})")
        out.write_bytes(r.content)
        manifest[local] = {"url": url, "access_date": date.today().isoformat(),
                           **({"wayback_ts": ts} if ts else {})}
    MANIFEST.write_text(json.dumps(manifest, indent=1))


def _clean(v) -> str:
    return re.sub(r"\s+", " ", str(v)).strip()


def _label(v) -> str:
    """Cleaned cell text with the '12.' style numbering stripped."""
    return re.sub(r"^\d+\.?\s*", "", _clean(v))


def _value_pct(cell) -> tuple[float | None, float | None]:
    """Parse a value cell; returns (value, pct_gdp) - pct from '591062 (3.5)' or a
    bare '(3.5)' continuation cell.
    """
    s = _clean(cell).replace(",", "")
    m = re.match(r"^(-?\d+(?:\.\d+)?)\s*\((-?\d+(?:\.\d+)?)\)$", s)
    if m:
        return float(m.group(1)), abs(float(m.group(2)))
    m = re.match(r"^\((-?\d+(?:\.\d+)?)\)$", s)
    if m:
        return None, abs(float(m.group(1)))
    if s in ("", "-", "..", "...", "nan", "NA"):
        return None, None
    try:
        return float(s), None
    except ValueError:
        return None, None


def _year_columns(g: pd.DataFrame) -> list[tuple[int, int, str]]:
    """(col, fy, estimate) from the header block: a column whose top rows hold an FY
    label plus Actuals/Revised/Budget wording (English or spread over several
    rows).
    """
    header_depth = min(10, len(g))
    out = []
    for j in range(g.shape[1]):
        cells = [_clean(g.iat[i, j]) for i in range(header_depth)]
        fy = next((int(c[:4]) + 1 for c in cells if FY_PAT.match(c)), None)
        if fy is None:
            continue
        blob = " ".join(cells)
        if "Actual" in blob:
            est = "actual"
        elif "Revised" in blob:
            est = "re"
        elif "Budget" in blob:
            est = "be"
        else:
            continue
        out.append((j, fy, est))
    assert len(out) >= 4, f"only {len(out)} year columns found"
    return out


def _parse_bag1(path: Path, sheet=0) -> pd.DataFrame:
    g = pd.read_excel(path, sheet_name=sheet, header=None)
    ycols = _year_columns(g)
    year_js = {j for j, _, _ in ycols}

    def row_label(i: int) -> str | None:
        for j in range(g.shape[1]):
            if j in year_js or pd.isna(g.iat[i, j]):
                continue
            lab = _label(g.iat[i, j])
            if re.search(r"[A-Za-z]{3}", lab):
                return lab
        return None

    labels = {i: row_label(i) for i in range(len(g))}
    # Account" rows only in editions without totals.
    has_totals = any(l and re.match(r"^Revenue Expenditure", l) for l in labels.values())
    patterns = [(it, pat) for it, pat in ITEM_PATTERNS
                if not (has_totals and pat.startswith("^On "))]

    # Map item -> value row. First match wins, except the "On ...
    item_vrow: dict[str, int] = {}
    for i in range(len(g)):
        label = labels[i]
        if not label:
            continue
        matched = [(it, pat) for it, pat in patterns if re.match(pat, label)]
        if not matched:
            continue
        item, pat = matched[0]
        if item in item_vrow and not pat.startswith("^On "):
            continue
        # Values are on the label row, or - when the label wraps in the old editions -
        # on the continuation row below it.
        vrow = next((r for r in (i, i + 1)
                     if r < len(g) and any(_value_pct(g.iat[r, j])[0] is not None
                                           for j, _, _ in ycols)), None)
        if vrow is not None:
            item_vrow[item] = vrow

    # The actuals column is always the BE year minus two; fix header typos (the 2017-18
    # edition labels its actuals column "2016-2016").
    be_fy = max(fy for _, fy, est in ycols if est == "be")
    ycols = [(j, be_fy - 2 if est == "actual" else fy, est) for j, fy, est in ycols]

    rows = []
    for item, vrow in item_vrow.items():
        for j, fy, est in ycols:
            v, pct = _value_pct(g.iat[vrow, j])
            if v is None:
                continue
            rows.append({"fy": fy, "estimate": est, "item": item, "value": v})
            if item in DEFICIT_ITEMS:
                if pct is None and vrow + 1 < len(g):  # % of GDP on the next row
                    p, pp = _value_pct(g.iat[vrow + 1, j])
                    pct = pp if pp is not None else (
                        abs(p) if p is not None and abs(p) < 25 else None)
                if pct is not None:
                    rows.append({"fy": fy, "estimate": est,
                                 "item": f"{item}_pct_gdp", "value": pct})
    out = pd.DataFrame(rows)
    need = {"fiscal_deficit", "revenue_expenditure", "capital_expenditure",
            "total_expenditure", "fiscal_deficit_pct_gdp"}
    missing = need - set(out.item.unique() if not out.empty else [])
    assert not missing, f"{path.name}: items not parsed: {missing}"
    return out


def _parse_bag1_pdf(path: Path) -> pd.DataFrame:
    """The 2024-25 full-budget bag1, PDF-only."""
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        text = next(p.extract_text() for p in pdf.pages
                    if "Revenue Receipts" in (p.extract_text() or "")
                    and "Actual" in p.extract_text())
    cols = [(2023, "actual"), (2024, "be"), (2024, "re"), None, (2025, "be")]
    lines = text.splitlines()
    # English fragment of each line = drop Devanagari and numbering.
    def english(line: str) -> str:
        s = re.sub(r"[ऀ-ॿ]+", " ", line)
        s = re.sub(r"^[\s\d.()+\-]*", "", s)
        return _clean(s)

    seen: set[str] = set()
    rows = []
    for li, line in enumerate(lines):
        label = english(line)
        item = next((it for it, pat in ITEM_PATTERNS
                     if it not in seen and re.match(pat.lstrip("^"), label)), None)
        if item is None:
            continue
        vals = re.findall(r"(?<![\d.])\d{4,}(?!\d)", line)
        if len(vals) != len(cols):
            continue
        seen.add(item)
        for v, c in zip(vals, cols):
            if c:
                rows.append({"fy": c[0], "estimate": c[1], "item": item,
                             "value": float(v)})
        if item in DEFICIT_ITEMS and li + 1 < len(lines):
            pcts = re.findall(r"\((\d+\.\d)\)", lines[li + 1])
            if len(pcts) == len(cols):
                for p, c in zip(pcts, cols):
                    if c:
                        rows.append({"fy": c[0], "estimate": c[1],
                                     "item": f"{item}_pct_gdp", "value": float(p)})
    out = pd.DataFrame(rows)
    assert {"fiscal_deficit", "capital_expenditure", "revenue_expenditure",
            "fiscal_deficit_pct_gdp"} <= set(out.item.unique()), f"{path.name}: PDF parse incomplete"
    return out


def tidy() -> None:
    frames = []
    for order, local in enumerate(FILES):
        if local.endswith(".pdf"):
            df = _parse_bag1_pdf(RAW_DIR / local)
        else:
            sheet = "BAAG" if local == "bag_2026_27.xlsx" else 0
            df = _parse_bag1(RAW_DIR / local, sheet)
        df["source_file"] = local
        df["order"] = order
        frames.append(df)
    alldf = pd.concat(frames, ignore_index=True)
    # Later editions override earlier ones (interim BE -> full-budget BE, etc.)
    alldf = (alldf.sort_values("order").groupby(["fy", "estimate", "item"])
             .last().reset_index().drop(columns="order"))
    assert alldf.fy.between(2012, 2027).all()
    # Every FY2014-FY2027 must have a BE fiscal-deficit target, and every FY2012-FY2025
    # audited actuals for the capex/revex mix.
    for fy in range(2014, 2028):
        assert not alldf.query("fy==@fy and estimate=='be' and item=='fiscal_deficit'").empty, fy
    for fy in range(2012, 2026):
        assert not alldf.query("fy==@fy and estimate=='actual' and item=='capital_expenditure'").empty, fy
    # Accounting identity: revex + capex == total expenditure (rounding slack).
    w = alldf.pivot_table(index=["fy", "estimate"], columns="item", values="value")
    gap = (w.revenue_expenditure + w.capital_expenditure - w.total_expenditure).abs()
    assert (gap.dropna() < w.total_expenditure * 0.001).all(), "rev+cap != total"
    TIDY.parent.mkdir(parents=True, exist_ok=True)
    alldf.to_parquet(TIDY, index=False)


SERIES = {
    "budget_cga.expenditure_mix": (
        "Centre's expenditure: revenue vs capital account, actuals/BE/RE (FY2012-FY2027BE)",
        "₹ crore",
        ["Pre-FY2018 figures are the harmonized Revenue/Capital Expenditure totals the "
         "budget itself published alongside the then Plan/Non-Plan split, so the mix is "
         "comparable across the 2017 abolition of Plan/Non-Plan."]),
    "budget_cga.deficits": (
        "Centre's deficits (fiscal/revenue/primary/effective-revenue), ₹ crore and % GDP, "
        "actuals/BE/RE (FY2012-FY2027BE)",
        "₹ crore / % of GDP",
        ["% of GDP uses the GDP assumption of each budget document, not later GDP "
         "revisions - matches how targets were set and reported."]),
    "budget_cga.receipts": (
        "Centre's receipts: revenue (tax/non-tax) and capital (loans/other/borrowings), "
        "actuals/BE/RE (FY2012-FY2027BE)",
        "₹ crore", []),
}


def register() -> None:
    manifest = json.loads(MANIFEST.read_text())
    access = max(e["access_date"] for e in manifest.values())
    wayback = sorted({e["wayback_ts"][:8] for e in manifest.values() if "wayback_ts" in e})
    base_caveats = [
        "Stacked from 14 'Budget at a Glance' Table-1 editions (2013-14 to 2026-27); "
        "per FY the latest edition wins: actuals are CGA-audited figures printed two "
        "budgets later; BE is the original target from the year's own (or next) edition.",
        f"Editions missing from indiabudget.gov.in retrieved via Internet Archive "
        f"({', '.join(wayback)}); the 2024-25 full-budget xls is a dead link on the "
        "live site and was never archived, so that edition (source of FY2023 audited "
        "actuals) is parsed from its official PDF instead.",
    ]
    for sid, (name, unit, extra) in SERIES.items():
        catalog.register({
            "series_id": sid,
            "name": name,
            "pillar": "economy",
            "source": "Union Budget - Budget at a Glance (indiabudget.gov.in)",
            "source_class": "national-accounts-rbi",
            "source_url": SOURCE_PAGE,
            "access_date": access,
            "last_updated": "Budget 2026-27 edition (Feb 2026)",
            "reporting_lag": "BE at presentation; RE +1 year; audited actuals +2 years",
            "coverage": "national",
            "revision_policy": "BE/RE fixed once printed; actuals final (CGA-audited)",
            "evidence_strength": catalog.SOURCE_CLASS_RATINGS["national-accounts-rbi"],
            "caveats": base_caveats + extra,
            "unit": unit,
            "fy_or_cy": "FY",
            "frequency": "annual",
            "reconstructed": False,
        })
