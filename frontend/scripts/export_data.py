"""Build frontend/src/data/dashboard.json from the tables in data/."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.sources.rbi_subscription import complete_trade_years  # noqa: E402

DATA = ROOT / "data"
OUTPUT = ROOT / "frontend" / "src" / "data" / "dashboard.json"

AVAILABILITY = {"available", "partial", "unavailable"}
DEFINITION_MATCH = {"match", "partial_match", "mismatch"}


def evidence_completeness(question: dict) -> dict:
    """Apply the registered completeness contract without inferring partial credit."""
    required = [row for row in question["inputs"] if row["required"]]
    critical = [row for row in question["inputs"] if row["critical"]]

    def credit(row: dict) -> float:
        if not row["scoring_usable"] or row["definition_match"] == "mismatch":
            return 0.0
        if row["availability"] == "available":
            return 1.0
        if row["availability"] == "partial":
            return float(row["partial_credit"])
        return 0.0

    required_credit = sum(credit(row) for row in required)
    completed_critical = sum(
        row["availability"] == "available"
        and row["scoring_usable"]
        and row["definition_match"] != "mismatch"
        for row in critical
    )
    required_count = len(required)
    critical_count = len(critical)
    return {
        "required_inputs": required_count,
        "required_credit": round(required_credit, 2),
        "coverage_pct": round(required_credit / required_count * 100, 1) if required_count else 100.0,
        "critical_inputs": critical_count,
        "critical_inputs_complete": completed_critical,
        "critical_completion_pct": round(completed_critical / critical_count * 100, 1) if critical_count else 100.0,
        "all_critical_complete": completed_critical == critical_count,
    }


def validate_registry(registry: dict, verdicts: dict) -> None:
    questions = registry["questions"]
    verdict_rows = verdicts["hypotheses"]
    if registry["schema_version"] != "1.0.0":
        raise ValueError("Unsupported question-registry schema")
    if {q["id"] for q in questions} != {v["id"] for v in verdict_rows}:
        raise ValueError("Question registry and computed verdict IDs differ")
    gaps = set(registry["gap_categories"])
    attributions = set(registry["attribution_categories"])
    verdict_by_id = {row["id"]: row for row in verdict_rows}
    for question in questions:
        if question["attribution"] not in attributions:
            raise ValueError(f"{question['id']}: invalid attribution")
        primary = question["gap_reasons"]["primary"]
        if primary is not None and primary not in gaps:
            raise ValueError(f"{question['id']}: invalid primary gap")
        if not verdict_by_id[question["id"]]["computed"] and primary is None:
            raise ValueError(f"{question['id']}: open question needs one primary gap")
        for row in question["inputs"]:
            if row["availability"] not in AVAILABILITY:
                raise ValueError(f"{question['id']}/{row['id']}: invalid availability")
            if row["definition_match"] not in DEFINITION_MATCH:
                raise ValueError(f"{question['id']}/{row['id']}: invalid definition match")
            if row["availability"] == "partial" and "partial_credit" not in row:
                raise ValueError(f"{question['id']}/{row['id']}: partial credit required")
            if "partial_credit" in row and not 0 <= row["partial_credit"] <= 1:
                raise ValueError(f"{question['id']}/{row['id']}: partial credit out of range")


def records(frame: pd.DataFrame, columns: list[str]) -> list[dict]:
    clean = frame[columns].copy().astype(object)
    clean = clean.where(pd.notna(clean), None)
    return clean.to_dict(orient="records")


def build() -> dict:
    verdicts = json.loads((DATA / "verdicts.json").read_text())
    benchmarks = json.loads((DATA / "benchmarks.json").read_text())
    gaps = json.loads((DATA / "gaps.json").read_text())
    catalog = json.loads((DATA / "catalog.json").read_text())
    registry = json.loads((DATA / "question_registry.json").read_text())
    validate_registry(registry, verdicts)
    questions = []
    gap_backlog = []
    for specification in registry["questions"]:
        related_events = [event for event in registry["events"]
                          if specification["id"] in event["question_ids"]]
        questions.append({
            **specification,
            "evidence_completeness": evidence_completeness(specification),
            "change_log": [{
                "date_or_period": event["period"],
                "change": event["label"],
                "reason": event["effect"],
                "finding_changed": specification["id"] == "E4" and event["id"] == "rural_wages_acquired",
            } for event in related_events],
        })
        for input_row in specification["inputs"]:
            if input_row["availability"] == "available" and input_row["scoring_usable"]:
                continue
            gap_backlog.append({
                "gap_id": f"{specification['id']}_{input_row['id']}".upper(),
                "question_id": specification["id"],
                "input_id": input_row["id"],
                "type": specification["gap_reasons"]["primary"],
                "importance": "critical" if input_row["critical"] else "supporting",
                "status": "open",
                "would_unlock_finding": input_row["critical"],
                "expected_resolution": specification["next_update_trigger"],
                "alternative_sources_reviewed": [],
            })

    gdp = pd.read_parquet(DATA / "tidy" / "gdp_long.parquet")
    gdp = gdp[gdp.fy >= 2004].sort_values("fy")
    gdp_new = pd.read_parquet(DATA / "tidy" / "gdp_2022_23_base.parquet")
    gdp_overlap = pd.read_parquet(DATA / "tidy" / "gdp_base_overlap.parquet")
    gdp_quarterly = pd.read_parquet(DATA / "tidy" / "gdp_quarterly_growth.parquet")
    old_growth = gdp[gdp.fy <= 2023][["fy", "growth_pct"]].assign(base_year="2011-12")
    new_growth = gdp_new[gdp_new.fy >= 2024][["fy", "growth_pct"]].assign(base_year="2022-23")
    gdp_growth = pd.concat([old_growth, new_growth], ignore_index=True).sort_values("fy")

    budget = pd.read_parquet(DATA / "tidy" / "budget_bag.parquet")
    budget = budget[budget.fy >= 2014].sort_values(["fy", "estimate", "item"])

    # Effective capex is the comparable output-side measure used by E2.
    capex = budget[budget.item.isin(["effective_capital_expenditure", "total_expenditure"])]
    capex = capex.pivot_table(index=["fy", "estimate"], columns="item", values="value").reset_index()
    capex["share_pct"] = capex.effective_capital_expenditure / capex.total_expenditure * 100
    capex = capex.dropna(subset=["share_pct"])

    deficit = budget[budget.item.eq("fiscal_deficit_pct_gdp")]

    gst = pd.read_parquet(DATA / "tidy" / "gst_monthly.parquet").sort_values(["year", "month"])
    gst["date"] = pd.to_datetime(dict(year=gst.year, month=gst.month, day=1)).dt.strftime("%Y-%m")
    gst["rolling_12m"] = gst.gross_crore.rolling(12, min_periods=6).mean()

    cpi = pd.read_parquet(DATA / "tidy" / "mospi_cpi_monthly.parquet")
    cpi = cpi[
        cpi.state.eq("All India")
        & cpi.sector.eq("Combined")
        & cpi.group.eq("General")
        & cpi.subgroup.eq("General-Overall")
    ].copy()
    cpi["date"] = pd.to_datetime(dict(year=cpi.year, month=cpi.month, day=1)).dt.strftime("%Y-%m")
    cpi = cpi.sort_values("date").drop_duplicates("date", keep="last")

    # These new-base tables are exported under their own keys and never substituted for
    # the base-2012 CPI that E6 reads.
    cpi_current = pd.read_parquet(
        DATA / "tidy" / "mospi_cpi_2024_current.parquet").sort_values(
            ["year", "month_number"])
    iip_current = pd.read_parquet(
        DATA / "tidy" / "mospi_iip_2022_23_current.parquet")
    hces = pd.read_parquet(DATA / "tidy" / "hces_api.parquet").sort_values(
        ["metric", "year", "sector", "imputation_type"])
    rbi_inventory = pd.read_parquet(
        DATA / "tidy" / "rbi_subscription_inventory.parquet")
    rbi_asset_quality = pd.read_parquet(DATA / "tidy" / "rbi_asset_quality.parquet")
    rbi_fiscal_ratios = pd.read_parquet(DATA / "tidy" / "rbi_fiscal_ratios.parquet")
    rbi_bank_growth = pd.read_parquet(DATA / "tidy" / "rbi_bank_growth.parquet")
    rbi_foreign_investment = pd.read_parquet(DATA / "tidy" / "rbi_foreign_investment.parquet")
    rbi_merchandise_trade = pd.read_parquet(DATA / "tidy" / "rbi_merchandise_trade.parquet")
    # Annual trade totals are built here, at the export boundary, and only for financial
    # years the publisher has reported all twelve months of.
    _complete = complete_trade_years(
        rbi_merchandise_trade[rbi_merchandise_trade.split != "total"])
    rbi_trade_annual = (rbi_merchandise_trade[
        rbi_merchandise_trade.fy.isin(_complete)]
        .groupby(["fy", "flow", "split"], as_index=False).value_usd_mn.sum())
    rbi_credit_deployment = pd.read_parquet(DATA / "tidy" / "rbi_credit_deployment.parquet")
    rbi_population_banking = pd.read_parquet(DATA / "tidy" / "rbi_population_group_banking.parquet")
    rbi_bank_branches = pd.read_parquet(DATA / "tidy" / "rbi_bank_branches.parquet")
    rbi_exports_commodity = pd.read_parquet(DATA / "tidy" / "rbi_exports_commodity.parquet")
    rbi_core_cpi = pd.read_parquet(DATA / "tidy" / "rbi_core_cpi_monthly.parquet")
    rbi_upi = pd.read_parquet(DATA / "tidy" / "rbi_upi_monthly.parquet")
    rbi_bop = pd.read_parquet(DATA / "tidy" / "rbi_bop_quarterly.parquet")
    rbi_state_income = pd.read_parquet(DATA / "tidy" / "rbi_state_income.parquet")
    rbi_policy = pd.read_parquet(DATA / "tidy" / "rbi_policy_weekly.parquet")
    rbi_forex_weekly = pd.read_parquet(DATA / "tidy" / "rbi_forex_weekly.parquet")

    nfhs_access = pd.read_parquet(DATA / "tidy" / "nfhs_access.parquet")
    nfhs_nutrition = pd.read_parquet(DATA / "tidy" / "nfhs_nutrition.parquet")
    nfhs_government_use = pd.read_parquet(
        DATA / "tidy" / "nfhs_government_facility_use.parquet")
    access_claims = pd.read_parquet(DATA / "tidy" / "household_access_claims.parquet")
    nrega = pd.read_parquet(DATA / "tidy" / "nrega_national.parquet")
    nrega_liabilities = pd.read_parquet(DATA / "tidy" / "nrega_liabilities.parquet")
    formalization = pd.read_parquet(DATA / "tidy" / "formalization.parquet")
    pmkisan = pd.read_parquet(DATA / "tidy" / "pmkisan_state.parquet")
    sas = pd.read_parquet(DATA / "tidy" / "sas_2019_state.parquet")
    pmjay = pd.read_parquet(DATA / "tidy" / "pmjay_state.parquet")
    pmjay_vay = pd.read_parquet(DATA / "tidy" / "pmjay_vay.parquet")
    education = pd.read_parquet(DATA / "tidy" / "education_outcomes.parquet")
    schools = pd.read_parquet(DATA / "tidy" / "udise_national.parquet")
    capacity = pd.read_parquet(DATA / "tidy" / "institutional_capacity.parquet")
    parliament = pd.read_parquet(DATA / "tidy" / "parliament_scrutiny.parquet")
    context_social = pd.read_parquet(DATA / "tidy" / "context_social.parquet")
    srs_vitals = pd.read_parquet(DATA / "tidy" / "srs_vitals.parquet")
    srs_state_outcomes = pd.read_parquet(DATA / "tidy" / "srs_state_outcomes.parquet")
    nfhs_health = pd.read_parquet(DATA / "tidy" / "nfhs_health.parquet")

    survey = pd.read_parquet(DATA / "tidy" / "nfhs_indicators.parquet")
    survey = survey[(survey.state == "All India") & (~survey.scored_elsewhere)]
    survey = survey[(survey["round"] == 6) | survey.trend_capable]
    assert not survey.scored_elsewhere.any(), "a scored measure reached the survey modules"
    assert survey.group.notna().all(), "an unheaded indicator reached the survey modules"

    six = survey[survey["round"] == 6]
    health_today = six.loc[six.groupby(["group", "sector"]).number.idxmin()]
    assert health_today.groupby("sector").size().nunique() == 1, "sectors disagree on the set"
    assert (health_today[health_today.sector == "Combined"].group.nunique()
            == six.group.nunique()), "a topic group has no descriptive level"
    # National only; every figure is the publisher's own printed value and nothing here
    # is differenced, indexed or rated.
    nha_financing = pd.read_parquet(DATA / "tidy" / "nha_financing.parquet")
    nha_care_level = pd.read_parquet(DATA / "tidy" / "nha_care_level.parquet")
    nha_providers = pd.read_parquet(DATA / "tidy" / "nha_providers.parquet")
    health_facilities = pd.read_parquet(DATA / "tidy" / "health_facilities.parquet")
    health_workforce = pd.read_parquet(DATA / "tidy" / "health_workforce.parquet")
    assert nha_financing[nha_financing.source_table == "Table 1"].fy.nunique() == 10, \
        "the NHA annual series lost a round on the way to the payload"
    for frame, name in ((health_facilities, "facilities"), (health_workforce, "workforce")):
        assert set(frame.entity) == {"All India"}, \
            f"a state row reached the {name} module; only All India is published"

    context_governance = pd.read_parquet(DATA / "tidy" / "context_governance.parquet")
    context_counters = pd.read_parquet(DATA / "tidy" / "context_counters.parquet")
    rural_wages = pd.read_parquet(DATA / "tidy" / "rural_wages.parquet")
    rural_wages = rural_wages[rural_wages.state == "ALL INDIA"].sort_values(["occupation", "fy"])
    hbs = pd.read_parquet(DATA / "tidy" / "rbi_hbs_fy.parquet")
    cpi_al = hbs[(hbs.table == "cpi_annual") & (hbs.item == "AL")].set_index("fy").value
    nas = pd.read_parquet(DATA / "tidy" / "mospi_nas_fy.parquet")
    pc_gdp = (nas[(nas.statement == "HBS_T2") & (nas.item == "Per Capita GDP (₹)")]
              .sort_values("vintage").groupby("fy").last().value)
    wages_wide = rural_wages.pivot(index="fy", columns="occupation", values="wage_rs_per_day")
    real_rows = []
    for fy in wages_wide.index:
        deflator = cpi_al[fy] / cpi_al[2015]
        real_rows.append({
            "fy": int(fy),
            "agricultural_real": float(wages_wide.agricultural[fy] / wages_wide.agricultural[2015]
                                       / deflator * 100),
            "non_agricultural_real": float(wages_wide.non_agricultural[fy]
                                           / wages_wide.non_agricultural[2015] / deflator * 100),
            "pc_gdp_real": float(pc_gdp[fy] / pc_gdp[2015] * 100),
        })
    rural_wages_real = pd.DataFrame(real_rows)
    gst_state = pd.read_parquet(DATA / "tidy" / "gst_state_monthly.parquet")
    gst_state = gst_state[gst_state.state != "Grand Total"].copy()
    gst_state["date"] = pd.to_datetime(
        dict(year=gst_state.year, month=gst_state.month, day=1)).dt.strftime("%Y-%m")

    budget_act = budget[budget.estimate == "actual"].pivot_table(
        index="fy", columns="item", values="value")
    ds_rows = []
    for fy in budget_act.index:
        nominal_gdp = budget_act.fiscal_deficit[fy] / (budget_act.fiscal_deficit_pct_gdp[fy] / 100)
        ds_rows.append({
            "fy": int(fy),
            "interest_to_revenue_pct": round(
                float(budget_act.interest_payments[fy] / budget_act.revenue_receipts[fy] * 100), 1),
            "tax_to_gdp_pct": round(float(budget_act.tax_revenue_net[fy] / nominal_gdp * 100), 1),
        })
    debt_sustainability = pd.DataFrame(ds_rows).sort_values("fy")

    # The CGA "Budget at a Glance" tables above start at FY2012, which cannot show
    # FY2005-14.
    hbs_long = pd.read_parquet(DATA / "tidy" / "rbi_hbs_fy.parquet")
    subscription_fiscal = pd.read_parquet(
        DATA / "tidy" / "rbi_subscription_fiscal.parquet")

    def _hbs(table, item):
        rows = hbs_long[(hbs_long.table == table) & (hbs_long.item == item)]
        return rows.set_index("fy")["value"]

    def _subscription_item(item):
        return subscription_fiscal[
            (subscription_fiscal.item == item)
            & (subscription_fiscal.estimate_status == "actual")
        ].set_index("fy")["value"]

    receipts_net = _subscription_item("Tax revenue (net)")
    direct_net = _subscription_item("Direct tax (net)")
    revenue_receipts = _subscription_item("Revenue receipts")
    interest_paid = _subscription_item("Interest payments")
    capital_exp = _subscription_item("Capital expenditure")
    total_exp = _subscription_item("Total expenditure")
    centre_long = pd.DataFrame({
        "direct_tax_share_pct": (direct_net / receipts_net * 100),
        "interest_to_revenue_pct": (interest_paid / revenue_receipts * 100),
        "capex_share_pct": (capital_exp / total_exp * 100),
    }).dropna(how="all")
    centre_long = centre_long[centre_long.index <= 2025].reset_index().rename(
        columns={"index": "fy"})
    centre_long["fy"] = centre_long["fy"].astype(int)
    # Four RBI Handbook series that reach far further back than this site's narrative
    # period and that no rule reads.
    def _hbs_wide(table, items, index="fy"):
        rows = hbs_long[(hbs_long.table == table) & (hbs_long.item.isin(items))]
        wide = rows.pivot(index="fy", columns="item", values="value").reset_index()
        return wide.rename(columns={k: v for k, v in items.items()}).rename(
            columns={"fy": index})

    forex_long = _hbs_wide("forex_reserves", {
        "Total | US $ Million": "total",
        "Foreign Currency Assets* | US $ Million": "currency_assets",
        "Gold # | US $ Million": "gold"})
    # T135 is a calendar-year table; the tidy layer keys it on the calendar year itself,
    # so the column is named for what it is and never labelled FY.
    inr_long = _hbs_wide("inr_rates", {"US Dollar": "usd"}, index="year")
    debt_long = _hbs_wide("govt_debt_ratios", {
        "Total Liabilities of the Centre (2+3)": "centre",
        "Total Liabilities of the States": "states",
        "Combined Total Liabilities of Centre & States": "combined"})
    deposits_long = _hbs_wide("scb_aggregates", {
        "Aggregate Deposits (2+3)": "aggregate",
        "Demand Deposits": "demand",
        "Time Deposits": "time"})

    weo_debt = pd.read_parquet(DATA / "tidy" / "benchmarks_weo.parquet")
    debt_context = weo_debt[(weo_debt.iso3 == "IND")
                            & (weo_debt.indicator == "GGXWDG_NGDP")].sort_values("year")
    # Centre-only perimeter - charted alongside, never merged with, the IMF general-
    # government line above, which consolidates Centre and states.
    hbs_fy = pd.read_parquet(DATA / "tidy" / "rbi_hbs_fy.parquet")
    union_debt = (hbs_fy[(hbs_fy.table == "govt_debt_ratios")
                         & (hbs_fy.item == "Total Liabilities of the Centre (2+3)")]
                  [["fy", "value"]].sort_values("fy"))
    union_debt = union_debt[union_debt.fy >= 2005].rename(columns={"value": "union_debt_pct_gdp"})

    # E5 PLFS headline employment indicators (15+, ps+ss), old-design panel
    # 2017-18→2023-24, plus the regular wage/salaried quality share.
    plfs_emp = (pd.read_parquet(DATA / "tidy" / "plfs_employment.parquet")
                .pivot(index="fy", columns="metric", values="value").reset_index())
    rw_share = pd.read_parquet(DATA / "tidy" / "formalization.parquet")
    rw_share = rw_share[rw_share.metric == "plfs_regular_wage_share"][["fy", "value"]].rename(
        columns={"value": "regular_salaried_share"})
    plfs_emp = plfs_emp.merge(rw_share, on="fy", how="left").sort_values("fy")

    # PLFS/NSS summary-of-findings evidence (pipeline/sources/plfs_summary.py).
    def plfs(table: str, **filters) -> pd.DataFrame:
        frame = pd.read_parquet(DATA / "tidy" / f"{table}.parquet")
        for column, value in filters.items():
            frame = frame[frame[column].isin(value) if isinstance(value, (list, tuple))
                          else frame[column].eq(value)]
        return frame.sort_values(["round_end_year", "metric", "category", "sex"])

    plfs_participation = plfs("plfs_participation", sector="rural+urban",
                              category=["15+", "15-29", "all ages"])
    plfs_unemployment = plfs("plfs_unemployment",
                             sector=["rural", "urban", "rural+urban"],
                             metric="unemployment_rate")
    plfs_job_quality = plfs("plfs_job_quality")
    plfs_industry = plfs("plfs_industry")
    plfs_education = plfs("plfs_education", sector=["rural+urban", "rural", "urban"])
    plfs_earnings = plfs("plfs_earnings", sector=["rural", "urban", "rural+urban"])
    # Social and religious group outcomes.
    plfs_social_groups = pd.read_parquet(DATA / "tidy" / "plfs_social_groups.parquet").sort_values(
        ["metric", "group_type", "group", "round_end_year", "sector", "sex"])
    plfs_api_education = pd.read_parquet(
        DATA / "tidy" / "plfs_api_education.parquet")
    plfs_api_current = pd.read_parquet(DATA / "tidy" / "plfs_api_current.parquet")
    plfs_youth = pd.read_parquet(DATA / "tidy" / "plfs_api_youth.parquet")
    plfs_pay = pd.read_parquet(DATA / "tidy" / "plfs_api_pay.parquet")

    # The base-2012 cost-of-living panels.
    LEGACY_SUBGROUPS = {
        "General-Overall": "general",
        "Consumer Food Price-Overall": "food",
        "Fuel and Light-Overall": "fuel_light",
        "Health": "health",
        "Education": "education",
        "Housing-Overall": "housing",
    }
    cpi_all = pd.read_parquet(DATA / "tidy" / "mospi_cpi_monthly.parquet")
    cpi_all = cpi_all[cpi_all.state.eq("All India") & cpi_all.base_year.eq("2012")].copy()
    # Three rows in the whole record carry an index of exactly 0, including two Rural
    # "Housing" rows for a series the publisher does not otherwise print.
    cpi_all = cpi_all[cpi_all["index"] > 0]
    cpi_legacy = cpi_all[cpi_all.subgroup.isin(LEGACY_SUBGROUPS)].copy()
    cpi_legacy["measure"] = cpi_legacy.subgroup.map(LEGACY_SUBGROUPS)
    cpi_legacy["date"] = (cpi_legacy.year.astype(str) + "-"
                          + cpi_legacy.month.astype(int).astype(str).str.zfill(2))
    cpi_legacy = cpi_legacy.sort_values(
        ["sector", "measure", "year", "month"]).drop_duplicates(
            ["sector", "measure", "date"], keep="last")

    # The base-2012 record ends with December 2025 — MoSPI moved the index to a 2024
    # base and publishes no linked back-series.
    month_names = ["January", "February", "March", "April", "May", "June", "July",
                   "August", "September", "October", "November", "December"]

    def month_label(date: str) -> str:
        return f"{month_names[int(date[5:]) - 1]} {date[:4]}"

    cpi_legacy_span = {
        "first": cpi.date.min(), "latest": cpi.date.max(),
        "first_month": month_label(cpi.date.min()),
        "latest_month": month_label(cpi.date.max()),
    }

    # The state record, monthly and as published.
    cpi_states = pd.read_parquet(DATA / "tidy" / "mospi_cpi_monthly.parquet")
    cpi_states = cpi_states[
        cpi_states["index"].gt(0)
        & cpi_states.base_year.eq("2012")
        & cpi_states.sector.eq("Combined")
        & cpi_states.subgroup.eq("General-Overall")
        & ~cpi_states.state.eq("All India")
    ].copy()
    cpi_states_monthly = cpi_states.copy()
    cpi_states_monthly["date"] = (
        cpi_states_monthly.year.astype(str) + "-"
        + cpi_states_monthly.month.astype(int).astype(str).str.zfill(2))
    cpi_states_monthly = cpi_states_monthly.sort_values(
        ["state", "year", "month"]).drop_duplicates(["state", "date"], keep="last")

    # The base-2024 record: all-India by COICOP division, and the general index for
    # every state and UT.
    cpi_2024 = pd.read_parquet(DATA / "tidy" / "mospi_cpi_2024_monthly.parquet")
    # The publisher's own linked back series, kept apart from the compiled rows by its
    # `series` value.
    cpi_2024_back = cpi_2024[cpi_2024.series.eq("Back")].copy()
    cpi_2024 = cpi_2024[cpi_2024.series.eq("Current")]
    cpi_2024["date"] = (cpi_2024.year.astype(str) + "-"
                        + cpi_2024.month_number.astype(int).astype(str).str.zfill(2))
    cpi_2024_back["date"] = (cpi_2024_back.year.astype(str) + "-"
                             + cpi_2024_back.month_number.astype(int).astype(str).str.zfill(2))
    cpi_2024_back = cpi_2024_back.sort_values(["sector", "year", "month_number"])
    cpi_2024_national = cpi_2024[cpi_2024.state.eq("All India")].sort_values(
        ["sector", "division_code", "year", "month_number"], na_position="first")
    cpi_2024_states = cpi_2024[
        ~cpi_2024.state.eq("All India") & cpi_2024.division.eq("CPI (General)")
    ].sort_values(["state", "sector", "year", "month_number"])
    latest_2024 = cpi_2024_national[
        cpi_2024_national.sector.eq("Combined")
        & cpi_2024_national.division.eq("CPI (General)")].iloc[-1]
    first_2024 = cpi_2024_national.sort_values(["year", "month_number"]).iloc[0]
    cpi_2024_span = {
        "first": cpi_2024_national.date.min(),
        "first_month": f"{first_2024.month} {int(first_2024.year)}",
        "latest": str(latest_2024.date),
        "latest_month": f"{latest_2024.month} {int(latest_2024.year)}",
        "first_inflation_month": cpi_2024_national.loc[
            cpi_2024_national.inflation_yoy.notna(), "date"].min(),
        "first_inflation_label": month_label(cpi_2024_national.loc[
            cpi_2024_national.inflation_yoy.notna(), "date"].min()),
    }

    return {
        "meta": {
            "schema_version": registry["schema_version"],
            "generated": verdicts["generated"],
            "series_count": len(catalog["series"]),
            "computed_count": len(verdicts["computed"]),
            "hypothesis_count": len(verdicts["hypotheses"]),
        },
        # The two consumer-price records, described rather than joined.
        "cpi_bases": {
            "legacy": {
                "id": "legacy", "base_label": "2012 = 100",
                "name": "Base 2012 consumer price index",
                "series_id": "mospi.cpi_monthly",
                "first": cpi_legacy_span["first"], "latest": cpi_legacy_span["latest"],
                "first_month": cpi_legacy_span["first_month"],
                "latest_month": cpi_legacy_span["latest_month"],
                "status": "closed",
                "note": "MoSPI compiled this base from January 2013 to December 2025 "
                        "and issues no month on it after that. Its general index is "
                        "carried onto the 2024 base as a linked back series.",
            },
            "current": {
                "id": "current", "base_label": "2024 = 100",
                "name": "Base 2024 consumer price index",
                "series_id": "mospi.cpi_2024_full",
                "first": cpi_2024_span["first"], "latest": cpi_2024_span["latest"],
                "first_month": cpi_2024_span["first_month"],
                "latest_month": cpi_2024_span["latest_month"],
                "first_inflation_month": cpi_2024_span["first_inflation_month"],
                "first_inflation_label": cpi_2024_span["first_inflation_label"],
                "status": "current",
                "linked_back": {
                    "first": "2013-01", "latest": "2024-12",
                    "scope": "All India, general index, Rural/Urban/Combined",
                    "released": "12 February 2026",
                    "note": "MoSPI's own linked back series: the base-2012 index "
                            "carried onto this base with a linking factor from the "
                            "2025 overlap year. Published for prices as a whole only "
                            "— no division, group or item is carried back.",
                },
                "note": "The current base, from January 2025. Its divisions follow "
                        "COICOP-2018 and are not the 2012 base's groups renamed. "
                        "The publisher links the older record onto this base at the "
                        "general index only, so the compiled category detail begins "
                        "in January 2025 and no category is carried back.",
            },
        },
        "verdicts": verdicts["hypotheses"],
        "two_decades": json.loads((DATA / "two_decades.json").read_text()),
        "questions": questions,
        "gap_backlog": gap_backlog,
        "registry": {
            "gap_categories": registry["gap_categories"],
            "attribution_categories": registry["attribution_categories"],
            "freshness_policies": registry["freshness_policies"],
            "events": registry["events"],
        },
        "benchmarks": benchmarks,
        "gaps": gaps,
        "catalog": catalog["series"],
        "series": {
            "gdp": records(gdp.round(2), ["fy", "value", "growth_pct", "vintage"]),
            "gdp_growth": records(gdp_growth.round(2), ["fy", "growth_pct", "base_year"]),
            "gdp_2022_23_base": records(gdp_new.round(2), [
                "fy", "value", "growth_pct", "base_year", "estimate_stage"]),
            "gdp_quarterly_growth": records(gdp_quarterly, ["period", "base_year", "growth_pct"]),
            "gdp_base_overlap": records(gdp_overlap.round(2), [
                "fy", "old_base_growth_pct", "new_base_growth_pct", "revision_pp"]),
            "capex": records(capex.round(2), ["fy", "estimate", "share_pct"]),
            "deficit": records(deficit.round(2), ["fy", "estimate", "value"]),
            "gst": records(gst.round(2), ["date", "fy", "gross_crore", "net_crore", "rolling_12m"]),
            "cpi": records(cpi.round(2), ["date", "inflation_yoy", "status"]),
            "cpi_current": records(cpi_current.round(2), [
                "year", "month", "month_number", "index", "growth_yoy", "base_year"]),
            "iip_current": records(iip_current.round(2), [
                "frequency", "period", "year", "month", "month_number",
                "index", "growth_yoy", "base_year"]),
            "hces": records(hces.round(3), [
                "metric", "year", "state", "sector", "imputation_type",
                "value", "unit"]),
            "nfhs_access": records(nfhs_access.round(2), [
                "round", "round_label", "fieldwork", "state", "state_code", "sector",
                "metric", "value_pct", "provisional"]),
            "nfhs_nutrition": records(nfhs_nutrition.round(2), [
                "round", "round_label", "fieldwork", "state", "state_code", "sector",
                "metric", "value_pct", "provisional"]),
            "nfhs_government_facility_use": records(nfhs_government_use.round(1), [
                "round", "round_label", "fieldwork", "metric", "value_pct",
                "denominator", "multiple_response"]),
            "household_access_claims": records(access_claims.round(2), [
                "service", "scheme", "admin_claim_pct", "claim_date", "survey_round",
                "survey_sector", "survey_metric", "survey_value_pct", "gap_pp",
                "definitionally_comparable", "caveat"]),
            "nrega": records(nrega.round(2), [
                "fy", "regime", "demanded_hh", "offered_hh", "worked_hh",
                "unmet_demand_pct", "persondays_crore", "persondays_reconstructed",
                "completed_100_hh", "completed_100_share_pct", "women_persondays_pct",
                "avg_days_per_worked_hh", "centre_release_crore", "available_funds_crore",
                "expenditure_crore", "timely_payments_pct", "demand_source_ref"]),
            "nrega_liabilities": records(nrega_liabilities.round(2), [
                "fy", "as_of", "pending_wage_crore", "pending_material_crore",
                "pending_total_crore", "pending_pct_available", "year_end_comparable",
                "source_ref"]),
            "formalization": records(formalization.round(2), [
                "metric", "fy", "value", "unit", "acquisition_status"]),
            "pmkisan": records(pmkisan, ["state_code", "state_name", "beneficiaries", "installment"]),
            "sas_2019": records(sas, ["state_code", "state_name", "agricultural_households"]),
            "pmjay": records(pmjay.round(2), [
                "state_code", "state_name", "cards_lakh", "admissions_lakh", "tier"]),
            "pmjay_vay": records(pmjay_vay, ["as_of", "cards", "admissions", "tier"]),
            "education": records(education.round(2), ["source", "period", "metric", "value"]),
            "schools": records(schools, ["period", "metric", "value"]),
            "institutional_capacity": records(capacity.round(2), [
                "metric", "period", "value", "comparable", "source_ref"]),
            "parliament_scrutiny": records(parliament.round(2), [
                "lok_sabha", "metric", "value", "complete_term"]),
            "context_social": records(context_social.round(3), [
                "source", "period", "metric", "value", "unit"]),
            "srs_vitals": records(srs_vitals.round(2), [
                "metric", "period", "end_year", "sex", "value", "unit"]),
            "srs_state_outcomes": records(srs_state_outcomes.round(2), [
                "metric", "entity", "entity_type", "period", "end_year",
                "residence", "sex", "value", "unit", "source_report",
                "source_table", "published_change_pct", "comparison_eligible",
                "boundary_status", "source_geography"]),
            "nfhs_health": records(nfhs_health.round(2), [
                "round", "round_label", "fieldwork", "sector", "metric", "value",
                "unit", "provisional"]),
            "survey_record": records(survey.round(2), [
                "round", "round_label", "fieldwork", "group", "number",
                "indicator", "indicator_slug", "sector", "value", "unit",
                "small_sample", "trend_capable"]),
            "health_today": records(health_today.round(2), [
                "round_label", "fieldwork", "group", "number", "indicator",
                "indicator_slug", "sector", "value", "unit", "small_sample",
                "trend_capable"]),
            "nha_financing": records(nha_financing.round(2), [
                "source_table", "indicator_slug", "indicator", "fy_label", "fy",
                "value", "unit", "denominator"]),
            "nha_care_level": records(nha_care_level.round(1), [
                "category", "scope", "fy_label", "fy", "share_pct"]),
            "nha_providers": records(nha_providers.round(2), [
                "nha_code", "provider", "fy_label", "amount_rs_crore", "share_pct"]),
            "health_facilities": records(health_facilities.round(1), [
                "facility", "area", "year", "measure", "value", "unit"]),
            "health_workforce": records(health_workforce.round(1), [
                "cadre", "facility", "year", "measure", "value", "unit"]),
            "context_governance": records(context_governance.round(3), [
                "source", "period", "metric", "value", "unit"]),
            "context_counters": records(context_counters.round(2), [
                "source", "period", "metric", "value", "unit"]),
            "rural_wages": records(rural_wages.round(1), [
                "occupation", "fy", "wage_rs_per_day"]),
            "rural_wages_real": records(rural_wages_real.round(1), [
                "fy", "agricultural_real", "non_agricultural_real", "pc_gdp_real"]),
            "gst_state": records(gst_state.round(1), [
                "date", "fy", "state", "gross_domestic_crore", "basis"]),
            "centre_fiscal_long": records(centre_long.round(2), [
                "fy", "direct_tax_share_pct", "interest_to_revenue_pct", "capex_share_pct"]),
            "rbi_inventory": records(rbi_inventory, [
                "family", "number", "title", "sheets"]),
            "rbi_asset_quality": records(rbi_asset_quality.round(3), [
                "fy", "bank_group", "metric", "value"]),
            "rbi_fiscal_ratios": records(rbi_fiscal_ratios.round(3), [
                "fy", "item", "value", "estimate_status"]),
            "rbi_bank_growth": records(rbi_bank_growth.round(2), [
                "fy", "item", "growth_pct"]),
            "rbi_foreign_investment": records(rbi_foreign_investment.round(0), [
                "fy", "item", "value_usd_mn"]),
            "rbi_merchandise_trade": records(rbi_merchandise_trade.round(2), [
                "fy", "month", "flow", "split", "value_usd_mn"]),
            "rbi_trade_annual": records(rbi_trade_annual.round(2), [
                "fy", "flow", "split", "value_usd_mn"]),
            "rbi_credit_deployment": records(
                rbi_credit_deployment[rbi_credit_deployment.fy_end].round(2), [
                    "date", "fy", "sector", "value_rupees_crore"]),
            "rbi_population_banking": records(rbi_population_banking.round(2), [
                "fy", "measure", "population_group", "accounts_thousand",
                "amount_rupees_crore"]),
            "rbi_bank_branches": records(rbi_bank_branches, [
                "fy", "population_group", "branches"]),
            "rbi_exports_commodity": records(rbi_exports_commodity.round(2), [
                "fy", "commodity", "value_usd_mn", "rank"]),
            "rbi_core_cpi": records(rbi_core_cpi.round(2), [
                "date", "sector", "index", "inflation_yoy", "status", "base"]),
            "rbi_upi": records(rbi_upi.round(2), [
                "date", "volume_lakh", "value_rupees_crore", "format"]),
            "rbi_bop": records(rbi_bop.round(2), [
                "period", "current_account_usd_mn", "overall_balance_usd_mn"]),
            "rbi_state_income": records(rbi_state_income.round(0), [
                "fy", "state", "value_rupees", "price_basis", "base"]),
            "rbi_policy": records(rbi_policy.round(2), ["date", "policy_repo_rate"]),
            "rbi_forex_weekly": records(rbi_forex_weekly.round(2), [
                "date", "total_usd_mn"]),
            "debt_sustainability": records(debt_sustainability, [
                "fy", "interest_to_revenue_pct", "tax_to_gdp_pct"]),
            "debt_to_gdp_context": records(debt_context.round(1), [
                "year", "value", "projection"]),
            "union_debt_to_gdp": records(union_debt.round(1), [
                "fy", "union_debt_pct_gdp"]),
            "plfs_employment": records(plfs_emp.round(1), [
                "fy", "lfpr_person", "lfpr_female", "wpr_person", "ur_person",
                "regular_salaried_share"]),
            "plfs_participation": records(plfs_participation.round(1), [
                "metric", "round", "instrument", "round_end_year", "sex", "category", "value"]),
            "plfs_unemployment": records(plfs_unemployment.round(1), [
                "metric", "round", "instrument", "round_end_year", "sector", "status",
                "sex", "category", "value"]),
            "plfs_job_quality": records(plfs_job_quality.round(1), [
                "metric", "round", "instrument", "round_end_year", "sector", "sex",
                "category", "value"]),
            "plfs_industry": records(plfs_industry.round(1), [
                "metric", "round", "instrument", "round_end_year", "sector", "sex",
                "category", "value"]),
            "plfs_education": records(plfs_education.round(1), [
                "metric", "round", "instrument", "round_end_year", "sector", "sex",
                "category", "age_band", "value"]),
            "plfs_earnings": records(plfs_earnings.round(0), [
                "metric", "round", "quarter", "sector", "sex", "value", "unit"]),
            "plfs_social_groups": records(plfs_social_groups.round(1), [
                "metric", "round", "instrument", "round_end_year", "sector", "sex",
                "group_type", "group", "value", "unit"]),
            "plfs_api_education": records(plfs_api_education.round(1), [
                "metric", "round", "fy", "gender", "sector", "age_band", "status",
                "education_level", "value", "unit", "survey_design"]),
            "plfs_current": records(plfs_api_current.round(1), [
                "metric", "year", "frequency", "month", "gender", "sector",
                "age_band", "status", "education_level", "value", "unit",
                "survey_design"]),
            "plfs_youth": records(plfs_youth, [
                "year", "month", "month_number", "gender", "sector", "value"]),
            "plfs_pay": records(plfs_pay, ["year", "gender", "sector", "value"]),
            "cpi_legacy_national": records(cpi_legacy.round(2), [
                "date", "year", "month", "sector", "measure", "index",
                "inflation_yoy", "base_year", "status"]),
            "long_forex_reserves": records(forex_long.round(0), [
                "fy", "total", "currency_assets", "gold"]),
            "long_inr_usd": records(inr_long.round(2), ["year", "usd"]),
            "long_govt_debt": records(debt_long.round(2), [
                "fy", "centre", "states", "combined"]),
            "long_bank_deposits": records(deposits_long.round(0), [
                "fy", "aggregate", "demand", "time"]),
            "cpi_2024_national": records(cpi_2024_national.round(2), [
                "date", "year", "month", "month_number", "sector", "division",
                "division_code", "index", "inflation_yoy", "base_year"]),
            "cpi_2024_states": records(cpi_2024_states.round(2), [
                "date", "year", "month", "month_number", "state", "sector",
                "index", "inflation_yoy", "base_year"]),
            "cpi_2024_back": records(cpi_2024_back.round(2), [
                "date", "year", "month", "month_number", "sector",
                "index", "inflation_yoy", "base_year", "series"]),
            "cpi_state_monthly_legacy": records(cpi_states_monthly.round(2), [
                "date", "state", "index", "inflation_yoy", "base_year"]),
        },
    }


def main() -> None:
    payload = build()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"Wrote {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size / 1024:.1f} KiB)")


if __name__ == "__main__":
    main()
