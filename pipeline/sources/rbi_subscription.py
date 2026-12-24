"""Selected RBI tables, read from files placed in data/raw/rbi_subscription/."""
from __future__ import annotations

import re
from datetime import date as calendar_date
from pathlib import Path

import pandas as pd

from .. import catalog

RAW_DIR = catalog.ROOT / "data" / "raw" / "rbi_subscription"
TIDY_DIR = catalog.ROOT / "data" / "tidy"

PATHS = {
    "inventory": TIDY_DIR / "rbi_subscription_inventory.parquet",
    "fiscal": TIDY_DIR / "rbi_subscription_fiscal.parquet",
    "asset_quality": TIDY_DIR / "rbi_asset_quality.parquet",
    "fiscal_ratios": TIDY_DIR / "rbi_fiscal_ratios.parquet",
    "bank_growth": TIDY_DIR / "rbi_bank_growth.parquet",
    "foreign_investment": TIDY_DIR / "rbi_foreign_investment.parquet",
    "merchandise_trade": TIDY_DIR / "rbi_merchandise_trade.parquet",
    "credit_deployment": TIDY_DIR / "rbi_credit_deployment.parquet",
    "population_group_banking": TIDY_DIR / "rbi_population_group_banking.parquet",
    "bank_branches": TIDY_DIR / "rbi_bank_branches.parquet",
    "exports_commodity": TIDY_DIR / "rbi_exports_commodity.parquet",
    "core_cpi": TIDY_DIR / "rbi_core_cpi_monthly.parquet",
    "upi": TIDY_DIR / "rbi_upi_monthly.parquet",
    "bop": TIDY_DIR / "rbi_bop_quarterly.parquet",
    "state_income": TIDY_DIR / "rbi_state_income.parquet",
    "policy": TIDY_DIR / "rbi_policy_weekly.parquet",
    "reserves": TIDY_DIR / "rbi_forex_weekly.parquet",
}

TABLES = {
    ("HBS", "50"): "asset_quality",
    ("HBS", "237"): "fiscal_ratios",
    ("HBS", "232"): "bank_growth",
    ("HBS", "143"): "foreign_investment",
    ("HBS", "193"): "merchandise_trade",
    ("HBS", "168"): "credit_deployment",
    ("HBS", "47"): "population_group_banking",
    ("HBS", "52"): "bank_branches",
    ("HBS", "113"): "exports_commodity",
    ("HBS", "87"): "fiscal_receipts",
    ("HBS", "89"): "fiscal_expenditure",
    ("HBS", "09"): "state_income",
    ("RBIB", "19"): "core_cpi",
    ("RBIB", "40"): "bop",
    ("RBIB", "45"): "upi",
    ("WSS", "05"): "policy",
    ("WSS", "02"): "reserves",
}


BANK_GROUPS = {
    "Scheduled Commercial Banks": "Scheduled Commercial Banks",
    "Public Sector Banks": "Public Sector Banks",
    "Old Private Sector Banks": "Old Private Sector Banks",
    "Private Sector Banks *": "Private Sector Banks",
    "Foreign Banks In India": "Foreign Banks in India",
    "Small Finance Banks": "Small Finance Banks",
}


def _path(family: str, number: str) -> Path | None:
    """Return the supplied file for a table, or None if it was not supplied."""
    found = [
        path for path in RAW_DIR.rglob("*.xlsx")
        if re.match(rf"\s*{family} Table No\. {number}\b", path.name)
    ]
    if len(found) > 1:
        raise ValueError(f"{family} table {number} was supplied more than once")
    return found[0] if found else None


def _supplied() -> dict[str, list[tuple[str, str]]]:
    """Return the tables that can be built from the supplied files."""
    needed: dict[str, list[tuple[str, str]]] = {}
    for (family, number), name in TABLES.items():
        output = "fiscal" if name.startswith("fiscal_") and name != "fiscal_ratios" else name
        needed.setdefault(output, []).append((family, number))
    return {
        output: files for output, files in needed.items()
        if all(_path(*file) for file in files)
    }


def fetch() -> None:
    """Check that there are files to read. RBI tables cannot be downloaded by script."""
    if not _supplied():
        raise FileNotFoundError(f"Put the RBI Excel files in {RAW_DIR}")


def _grid(family: str, number: str, sheet=0) -> pd.DataFrame:
    return pd.read_excel(_path(family, number), sheet_name=sheet, header=None)


def _num(value):
    if pd.isna(value) or str(value).strip() in {"", "-", "..", "…"}:
        return None
    return float(str(value).replace(",", "").strip())


def _fy(value) -> int | None:
    match = re.match(r"^(19|20)(\d{2})-(\d{2,4})", str(value).strip())
    return int(match.group(1) + match.group(2)) + 1 if match else None


def _period(value) -> str | None:
    value = str(value).strip()
    return value if re.match(r"^\d{4}-\d{2}:Q[1-4]$", value) else None


def _clean_title(value: str) -> str:
    """Repair the one mojibake rupee glyph present in RBI's delivery index."""
    return value.replace("â‚¹", "₹")


def _fiscal() -> pd.DataFrame:
    specs = [
        ("87", "CENTRAL GOVERNMENT RECEIPTS - M", {
            2: "Tax revenue (net)", 3: "Direct tax (net)",
            6: "Indirect tax", 10: "Non-tax revenue", 12: "Revenue receipts",
        }),
        ("89", "MAJOR HEADS OF EXPENDITURE OF T", {
            2: "Revenue expenditure", 4: "Interest payments",
            6: "Capital expenditure", 10: "Total expenditure",
        }),
    ]
    rows = []
    for number, sheet, columns in specs:
        grid = _grid("HBS", number, sheet)
        assert "2024-25" in str(grid.iat[10, 1])
        for i in range(8, len(grid)):
            fy = _fy(grid.iat[i, 1])
            if not fy:
                continue
            status = "actual" if fy <= 2025 else ("revised estimate" if fy == 2026 else "budget estimate")
            for column, item in columns.items():
                value = _num(grid.iat[i, column])
                if value is not None:
                    rows.append({"fy": fy, "item": item, "value": value,
                                 "estimate_status": status, "table": int(number)})
    out = pd.DataFrame(rows)
    assert out.query("fy == 2025 and item == 'Direct tax (net)'").value.iloc[0] == 1407508.43
    return out.sort_values(["fy", "item"]).reset_index(drop=True)


def _asset_quality() -> pd.DataFrame:
    """HBS Table 50 stacks one panel per bank group; keep them apart."""
    grid = _grid("HBS", "50", "Report 1")
    assert "Bank Group-Wise" in str(grid.iat[1, 1])
    metrics = {5: "gross_npa_ratio", 8: "net_npa_ratio"}
    rows, group = [], None
    for i in range(len(grid)):
        label = str(grid.iat[i, 1]).strip()
        if label in BANK_GROUPS:
            group = BANK_GROUPS[label]
            continue
        fy = _fy(label)
        if not fy or group is None:
            continue
        for column, metric in metrics.items():
            value = _num(grid.iat[i, column])
            if value is not None:
                rows.append({"fy": fy, "bank_group": group,
                             "metric": metric, "value": value})
    out = pd.DataFrame(rows).sort_values(
        ["bank_group", "metric", "fy"]).reset_index(drop=True)
    scb = out.query("bank_group == 'Scheduled Commercial Banks' "
                    "and metric == 'gross_npa_ratio'")
    assert scb.fy.min() == 1997 and scb.fy.max() >= 2025
    assert len(scb) == scb.fy.nunique() >= 29
    assert round(scb.query("fy == 2025").value.iloc[0], 5) == 2.21926
    assert set(out.bank_group) == set(BANK_GROUPS.values())
    return out


def _fiscal_ratios() -> pd.DataFrame:
    """HBS 237 — Centre's deficits as a share of GDP. The table leads with the two
    years its own note calls Revised and Budget Estimates.
    """
    grid = _grid("HBS", "237")
    note = " ".join(str(grid.iat[i, 1]) for i in range(len(grid) - 4, len(grid)))
    assert "Revised Estimates" in note and "Budget Estimates" in note
    columns = {2: "gross_fiscal_deficit", 4: "gross_primary_deficit",
               6: "revenue_deficit"}
    rows = []
    for i in range(6, len(grid)):
        fy = _fy(grid.iat[i, 1])
        if not fy:
            continue
        status = ("budget estimate" if fy == 2027
                  else "revised estimate" if fy == 2026 else "actual")
        for column, item in columns.items():
            value = _num(grid.iat[i, column])
            if value is not None:
                rows.append({"fy": fy, "item": item, "value": value,
                             "estimate_status": status})
    out = pd.DataFrame(rows).sort_values(["fy", "item"]).reset_index(drop=True)
    latest = out.query("estimate_status == 'actual'").fy.max()
    assert latest == 2025, latest
    assert round(out.query("fy == 2025 and item == 'gross_fiscal_deficit'"
                           ).value.iloc[0], 6) == 4.761171
    return out


def _bank_growth() -> pd.DataFrame:
    """HBS 232 — year-on-year growth of scheduled commercial bank aggregates."""
    grid = _grid("HBS", "232")
    assert str(grid.iat[5, 12]).strip() == "Bank Credit"
    assert str(grid.iat[5, 4]).strip() == "Aggregate Deposits"
    columns = {12: "bank_credit", 4: "aggregate_deposits", 11: "non_food_credit"}
    rows = []
    for i in range(7, len(grid)):
        fy = _fy(grid.iat[i, 1])
        if not fy:
            continue
        for column, item in columns.items():
            value = _num(grid.iat[i, column])
            if value is not None:
                rows.append({"fy": fy, "item": item, "growth_pct": value})
    out = pd.DataFrame(rows).sort_values(["fy", "item"]).reset_index(drop=True)
    assert out.fy.max() >= 2026 and out.fy.min() == 1952
    assert round(out.query("fy == 2025 and item == 'bank_credit'"
                           ).growth_pct.iloc[0], 6) == 11.025988
    return out


def _foreign_investment() -> pd.DataFrame:
    """HBS 143 — direct and portfolio inflows."""
    grid = _grid("HBS", "143")
    assert str(grid.iat[5, 2]).strip().startswith("A. Direct investment")
    columns = {3: "direct_investment", 5: "portfolio_investment", 7: "total"}
    rows = []
    for i in range(7, len(grid)):
        fy = _fy(grid.iat[i, 1])
        if not fy or _num(grid.iat[i, 7]) is None:
            continue
        for column, item in columns.items():
            value = _num(grid.iat[i, column])
            if value is not None:
                rows.append({"fy": fy, "item": item, "value_usd_mn": value})
    out = pd.DataFrame(rows).sort_values(["fy", "item"]).reset_index(drop=True)
    assert out.fy.min() == 1991 and out.fy.max() >= 2023
    return out


def _paired_totals(frame: pd.DataFrame) -> pd.DataFrame:
    """Total a flow only where both of its components are present. A total is oil
    plus non-oil.
    """
    counts = frame.groupby(["fy", "month", "flow"]).split.nunique()
    whole = counts[counts == 2].index
    if not len(whole):
        return frame.iloc[:0].assign(split="total")
    paired = frame.set_index(["fy", "month", "flow"]).loc[whole].reset_index()
    totals = paired.groupby(["fy", "month", "flow"], as_index=False).value_usd_mn.sum()
    totals["split"] = "total"
    return totals


def complete_trade_years(frame: pd.DataFrame) -> list:
    """Financial years where every flow and split reports all twelve months."""
    by_series = frame.groupby(["fy", "flow", "split"]).month.nunique()
    short = {fy for (fy, _, _), months in by_series.items() if months != 12}
    return sorted(set(frame.fy.unique()) - short)


def _merchandise_trade() -> pd.DataFrame:
    """HBS 193 — monthly merchandise trade split into oil and non-oil. Exports and
    imports are published separately.
    """
    grid = _grid("HBS", "193")
    assert str(grid.iat[5, 3]).strip() == "Exports"
    assert str(grid.iat[5, 5]).strip() == "Imports"
    columns = {3: ("exports", "oil"), 4: ("exports", "non_oil"),
               5: ("imports", "oil"), 6: ("imports", "non_oil")}
    rows, fy = [], None
    for i in range(8, len(grid)):
        fy = _fy(grid.iat[i, 1]) or fy
        month = str(grid.iat[i, 2]).strip()
        if not fy or month in {"", "nan"}:
            continue
        for column, (flow, split) in columns.items():
            value = _num(grid.iat[i, column])
            if value is not None:
                rows.append({"fy": fy, "month": month, "flow": flow,
                             "split": split, "value_usd_mn": value})
    frame = pd.DataFrame(rows)
    totals = _paired_totals(frame)
    wide = totals.pivot(index=["fy", "month"], columns="flow",
                        values="value_usd_mn").reset_index()
    wide = wide.dropna(subset=["exports", "imports"])
    balance = pd.DataFrame({
        "fy": wide.fy, "month": wide.month, "flow": "balance", "split": "total",
        "value_usd_mn": wide.exports - wide.imports})
    out = pd.concat([frame, totals, balance], ignore_index=True).sort_values(
        ["fy", "flow", "split"]).reset_index(drop=True)
    assert out.fy.max() >= 2027 and out.fy.min() == 1998
    assert set(out.flow) == {"exports", "imports", "balance"}
    parts = frame.groupby(["fy", "month", "flow"]).split.nunique()
    totalled = out.query("split == 'total' and flow != 'balance'")
    assert len(totalled) == int((parts == 2).sum()), "a total was built from one component"
    assert round(out.query("fy == 2027 and month == 'May' and flow == 'exports' "
                           "and split == 'oil'").value_usd_mn.iloc[0], 6) == 8404.650556
    return out


POPULATION_GROUPS = ("Rural", "Semi-urban", "Urban", "Metropolitan")


def _fy_of(date: pd.Timestamp) -> int:
    """India's financial year ends in March, so April starts the next one."""
    return date.year + 1 if date.month >= 4 else date.year


def _credit_deployment() -> pd.DataFrame:
    """HBS 168 — bank credit by major sector, dates across the columns."""
    grid = _grid("HBS", "168")
    assert str(grid.iat[5, 2]).strip() == "Sector"
    wanted = {"1": "Agriculture and allied", "2": "Industry",
              "3": "Services", "4": "Personal loans", "I": "All bank credit"}
    dates = {}
    for column in range(3, grid.shape[1]):
        try:
            dates[column] = pd.to_datetime(grid.iat[6, column])
        except (TypeError, ValueError):
            continue
    assert len(dates) > 150, len(dates)
    rows = []
    for i in range(6, len(grid)):
        serial = str(grid.iat[i, 1]).strip()
        if serial not in wanted:
            continue
        for column, date in dates.items():
            value = _num(grid.iat[i, column])
            if value is not None:
                rows.append({"date": date.strftime("%Y-%m-%d"), "fy": _fy_of(date),
                             "sector": wanted[serial], "value_rupees_crore": value})
    out = pd.DataFrame(rows)
    # Mark the last reported date in each financial year, so a reader of the annual view
    # is selecting published rows rather than averaging them.
    last = out.groupby("fy").date.transform("max")
    out["fy_end"] = out.date == last
    out = out.sort_values(["fy", "date", "sector"]).reset_index(drop=True)
    assert set(out.sector) == set(wanted.values())
    assert out.fy.min() == 2008 and out.fy.max() >= 2021
    return out


def _population_group_banking() -> pd.DataFrame:
    """HBS 47 — deposits and credit by population group."""
    grid = _grid("HBS", "47")
    rows, block = [], None
    for i in range(len(grid)):
        heading = str(grid.iat[i, 2]).strip()
        if heading in {"Deposits", "Credit"}:
            block = heading.lower()
            continue
        year = str(grid.iat[i, 1]).strip()
        if not re.fullmatch(r"(19|20)\d{2}", year) or block is None:
            continue
        for index, group in enumerate(POPULATION_GROUPS):
            accounts = _num(grid.iat[i, 2 + index * 2])
            amount = _num(grid.iat[i, 3 + index * 2])
            if accounts is None and amount is None:
                continue
            rows.append({"fy": int(year), "measure": block, "population_group": group,
                         "accounts_thousand": accounts, "amount_rupees_crore": amount})
    out = pd.DataFrame(rows).sort_values(
        ["measure", "fy", "population_group"]).reset_index(drop=True)
    assert set(out.measure) == {"deposits", "credit"}
    assert set(out.population_group) == set(POPULATION_GROUPS)
    assert out.fy.min() == 1980 and out.fy.max() >= 2026
    metro = out.query("measure == 'deposits' and population_group == 'Metropolitan' and fy == 2026")
    assert round(metro.amount_rupees_crore.iloc[0], 4) == 13869866.9557
    return out


def _bank_branches() -> pd.DataFrame:
    """HBS 52 — number of bank branches by population group."""
    grid = _grid("HBS", "52")
    assert [str(grid.iat[5, c]).strip() for c in range(2, 6)] == list(POPULATION_GROUPS)
    rows = []
    for i in range(6, len(grid)):
        year = str(grid.iat[i, 1]).strip()
        if not re.fullmatch(r"(19|20)\d{2}", year):
            continue
        for index, group in enumerate(POPULATION_GROUPS):
            value = _num(grid.iat[i, 2 + index])
            if value is not None:
                rows.append({"fy": int(year), "population_group": group,
                             "branches": int(value)})
    out = pd.DataFrame(rows).sort_values(
        ["fy", "population_group"]).reset_index(drop=True)
    assert out.fy.min() == 1969 and out.fy.max() >= 2026
    assert out.query("fy == 2026 and population_group == 'Rural'").branches.iloc[0] == 57154
    return out


def _exports_commodity() -> pd.DataFrame:
    """HBS 113 — merchandise exports by commodity."""
    grid = _grid("HBS", "113")
    labels = {}
    for column in range(2, grid.shape[1]):
        label = str(grid.iat[5, column]).strip()
        if label and label != "nan":
            labels[column] = re.sub(r"^\d+\.\s*", "", label)
    assert labels[max(labels)] == "Total Exports"
    rows = []
    for i in range(6, len(grid)):
        fy = _fy(grid.iat[i, 1])
        if not fy:
            continue
        for column, label in labels.items():
            value = _num(grid.iat[i, column])
            if value is not None:
                rows.append({"fy": fy, "commodity": label, "value_usd_mn": value})
    out = pd.DataFrame(rows)
    # `Total Exports` is the sum of the rest and `Other Commodities` is the publisher's
    # residual: neither is a commodity, so neither is ranked.
    latest = out[out.fy == out.fy.max()].set_index("commodity").value_usd_mn
    out["rank"] = out.commodity.map(
        latest.drop(["Total Exports", "Other Commodities"])
        .rank(ascending=False, method="first")).astype("Int64")
    out = out.sort_values(["fy", "rank"]).reset_index(drop=True)
    assert out.fy.min() == 2010 and out.fy.max() >= 2026
    assert out.query("fy == 2010 and commodity == 'Tea'").value_usd_mn.iloc[0] == 620.43
    for residual in ("Total Exports", "Other Commodities"):
        assert out.query("commodity == @residual")["rank"].isna().all(), residual
    return out


def _core_cpi() -> pd.DataFrame:
    grid = _grid("RBIB", "19", "CPI Core - 2024=100 (All India)")
    rows = []
    for i in range(7, len(grid)):
        try:
            date = pd.to_datetime(str(grid.iat[i, 1]), format="%b-%Y")
        except (TypeError, ValueError):
            continue
        for sector, index_col, inflation_col in (("Rural", 3, 4), ("Urban", 5, 6), ("Combined", 7, 8)):
            index, inflation = _num(grid.iat[i, index_col]), _num(grid.iat[i, inflation_col])
            if index is not None:
                rows.append({"date": date.strftime("%Y-%m"), "sector": sector,
                             "index": index, "inflation_yoy": inflation,
                             "status": str(grid.iat[i, 2]).strip(), "base": "2024=100"})
    out = pd.DataFrame(rows).sort_values(["date", "sector"]).reset_index(drop=True)
    latest = out.query("sector == 'Combined'").iloc[-1]
    assert latest.date >= "2026-06"
    return out


def _upi() -> pd.DataFrame:
    grid = _grid("RBIB", "45", "New Format")
    assert "UPI" in str(grid.iat[5, 36])
    rows = []
    for i in range(7, len(grid)):
        try:
            date = pd.to_datetime(str(grid.iat[i, 1]), format="%b-%Y")
        except (TypeError, ValueError):
            continue
        volume, value = _num(grid.iat[i, 36]), _num(grid.iat[i, 37])
        if volume is not None and value is not None:
            rows.append({"date": date.strftime("%Y-%m"), "volume_lakh": volume,
                         "value_rupees_crore": value, "format": "New Format"})
    out = pd.DataFrame(rows).sort_values("date").reset_index(drop=True)
    assert out.iloc[0].date == "2019-11" and out.iloc[-1].date >= "2026-05"
    return out


def _bop() -> pd.DataFrame:
    rows = []
    for sheet in ("1990-91 Q1 to 1999-00 Q4", "2000-01 Q1 Onwards"):
        grid = _grid("RBIB", "40", sheet)
        period = None
        for i in range(6, len(grid)):
            period = _period(grid.iat[i, 1]) or period
            if not period or str(grid.iat[i, 2]).strip().lower() != "net":
                continue
            current = _num(grid.iat[i, 4])
            overall = _num(grid.iat[i, 3])
            if current is not None:
                rows.append({"period": period, "current_account_usd_mn": current,
                             "overall_balance_usd_mn": overall})
    out = pd.DataFrame(rows).drop_duplicates("period").sort_values("period").reset_index(drop=True)
    assert out.iloc[0].period == "1990-91:Q1" and out.iloc[-1].period >= "2025-26:Q4"
    return out


def _state_income() -> pd.DataFrame:
    grid = _grid("HBS", "09")
    states = {j: str(grid.iat[7, j]).strip() for j in range(2, grid.shape[1])
              if pd.notna(grid.iat[7, j])}
    rows = []
    for i in range(9, len(grid)):
        fy = _fy(grid.iat[i, 1])
        if not fy or fy < 2012:  # stay wholly inside the printed 2011-12 base
            continue
        for j, state in states.items():
            value = _num(grid.iat[i, j])
            if value is not None:
                rows.append({"fy": fy, "state": state, "value_rupees": value,
                             "price_basis": "current prices", "base": "2011-12"})
    # RBI prints 2011-12 twice, first on this base and then on the 2004-05 base.
    out = pd.DataFrame(rows).drop_duplicates(["fy", "state"], keep="first")
    out = out.sort_values(["fy", "state"]).reset_index(drop=True)
    national = out[out.state.eq("All-India per capita NNI")].set_index("fy").value_rupees
    assert national[2012] == 63_462
    assert out.fy.min() == 2012 and out.fy.max() >= 2026
    return out


def _policy() -> pd.DataFrame:
    grid = _grid("WSS", "05", "Weekly")
    rows = []
    for i in range(7, len(grid)):
        date = pd.to_datetime(grid.iat[i, 1], errors="coerce")
        value = _num(grid.iat[i, 4])
        if pd.notna(date) and value is not None:
            rows.append({"date": date.strftime("%Y-%m-%d"), "policy_repo_rate": value})
    out = pd.DataFrame(rows).sort_values("date").reset_index(drop=True)
    assert out.date.is_unique
    return out


def _reserves() -> pd.DataFrame:
    grid = _grid("WSS", "02", "Report 1")
    rows = []
    for i in range(10, len(grid)):
        date = pd.to_datetime(grid.iat[i, 1], errors="coerce")
        usd = _num(grid.iat[i, 3])
        if pd.notna(date) and usd is not None:
            rows.append({"date": date.strftime("%Y-%m-%d"), "total_usd_mn": usd})
    out = pd.DataFrame(rows)
    # Later files can leave out a week that RBI has already published, so keep it.
    held = pd.read_parquet(PATHS["reserves"])
    out = pd.concat([held[~held.date.isin(out.date)], out])
    out = out.sort_values("date").reset_index(drop=True)
    assert out.date.is_unique
    return out


BUILDERS = {
    "fiscal": _fiscal, "asset_quality": _asset_quality, "fiscal_ratios": _fiscal_ratios,
    "bank_growth": _bank_growth, "foreign_investment": _foreign_investment,
    "merchandise_trade": _merchandise_trade, "credit_deployment": _credit_deployment,
    "population_group_banking": _population_group_banking, "bank_branches": _bank_branches,
    "exports_commodity": _exports_commodity, "core_cpi": _core_cpi, "upi": _upi, "bop": _bop,
    "state_income": _state_income, "policy": _policy, "reserves": _reserves,
}


def tidy() -> None:
    """Rebuild the tables whose files were supplied, and leave the others as they are."""
    TIDY_DIR.mkdir(parents=True, exist_ok=True)
    for name in _supplied():
        frame = BUILDERS[name]()
        assert not frame.empty, name
        frame.to_parquet(PATHS[name], index=False)


SERIES = {
    "rbi_subscription.fiscal": ("Central government receipts and expenditure", "₹ crore", "FY", "annual", "national"),
    "rbi_subscription.asset_quality": ("Gross NPA ratio of scheduled commercial banks", "% of gross advances", "FY", "annual", "national"),
    "rbi_subscription.fiscal_ratios": ("Central government deficits as a share of GDP", "% of GDP", "FY", "annual", "national"),
    "rbi_subscription.bank_growth": ("Growth of scheduled commercial bank credit and deposits", "% y/y", "FY", "annual", "national"),
    "rbi_subscription.foreign_investment": ("Direct and portfolio foreign investment inflows", "US$ million", "FY", "annual", "national"),
    "rbi_subscription.merchandise_trade": ("Merchandise exports and imports, oil and non-oil", "US$ million", "FY", "monthly", "national"),
    "rbi_subscription.credit_deployment": ("Bank credit by major sector", "₹ crore outstanding", "FY", "monthly", "national"),
    "rbi_subscription.population_group_banking": ("Bank deposits and credit by population group", "₹ crore / thousand accounts", "FY", "annual", "national"),
    "rbi_subscription.bank_branches": ("Bank branches by population group", "number", "FY", "annual", "national"),
    "rbi_subscription.exports_commodity": ("Merchandise exports by commodity", "US$ million", "FY", "annual", "national"),
    "rbi_subscription.core_cpi": ("CPI excluding food and fuel, base 2024", "index / % y/y", "CY", "monthly", "national"),
    "rbi_subscription.upi": ("Unified Payments Interface transactions", "lakh / ₹ crore", "CY", "monthly", "national"),
    "rbi_subscription.bop": ("India quarterly balance of payments", "US$ million", "FY", "quarterly", "national"),
    "rbi_subscription.state_income": ("Per-capita net state domestic product", "₹ at current prices", "FY", "annual", "state"),
    "rbi_subscription.policy": ("RBI policy repo rate", "%", "CY", "irregular", "national"),
    "rbi_subscription.reserves": ("Foreign exchange reserves, weekly", "US$ million", "CY", "irregular", "national"),
}


def register() -> None:
    supplied = _supplied()
    today = calendar_date.today()
    for series_id, (name, unit, basis, frequency, coverage) in SERIES.items():
        if series_id.removeprefix("rbi_subscription.") not in supplied:
            continue
        catalog.register({
            "series_id": series_id, "name": name, "pillar": "economy",
            "source": "Reserve Bank of India DBIE/CIMS subscription",
            "source_class": "national-accounts-rbi",
            "source_url": "https://data.rbi.org.in/DBIE/",
            "access_date": today.isoformat(),
            "last_updated": f"RBI tables read on {today.day} {today:%b %Y}",
            "reporting_lag": "Varies by table",
            "coverage": coverage,
            "revision_policy": "Revisions are compared with the published values before they are used",
            "evidence_strength": 5,
            "caveats": ["Updated from RBI files by hand; it cannot be downloaded on a schedule.",
                        "Frequencies and format generations remain separate."],
            "unit": unit, "fy_or_cy": basis, "frequency": frequency,
            "reconstructed": False,
        })
