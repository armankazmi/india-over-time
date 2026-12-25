"""Work out each finding from the prepared tables, using the rules in
data/question_registry.json. Each function returns one finding.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from pipeline import catalog

TIDY = catalog.ROOT / "data" / "tidy"

PEERS = ["CHN", "IDN", "VNM", "BGD", "BRA", "ZAF"]


def _sensitivity(registered_verdict: str, alternatives: list[dict],
                 empty_reason: str | None = None) -> dict:
    """Disclosure only — never changes a verdict. Each alternative varies one
    discretionary choice the question's own rule already makes.
    """
    for alt in alternatives:
        alt["verdict_changes"] = bool(alt["verdict"] != registered_verdict)
    return {
        "registered_verdict": registered_verdict,
        "alternatives": alternatives,
        "robust": not any(alt["verdict_changes"] for alt in alternatives),
        "empty_reason": empty_reason if not alternatives else None,
    }


def _insufficient(hid: str, pillar: str, question: str, pending: list[str],
                  note: str) -> dict:
    return {
        "id": hid, "pillar": pillar, "question": question,
        "verdict": "Data insufficient", "confidence": None,
        "headline": None, "statistics": {}, "counter_metric": None,
        "narrative": note, "series_ids": [], "computed": False,
        "pending_inputs": pending,
    }


def e1() -> dict:
    old = pd.read_parquet(TIDY / "gdp_long.parquet").set_index("fy")
    new = pd.read_parquet(TIDY / "gdp_2022_23_base.parquet").set_index("fy")
    overlap = pd.read_parquet(TIDY / "gdp_base_overlap.parquet")
    # Do not join constant-price levels across base years. Official annual rates use the
    # 2011-12 base through FY2023 and the 2022-23 base from FY2024.
    growth = pd.concat([old.loc[:2023, "growth_pct"], new.loc[2024:, "growth_pct"]])

    def geometric_mean(years: list[int]) -> float:
        rates = growth.loc[years]
        return (np.exp(np.log1p(rates / 100).mean()) - 1) * 100

    latest = int(new.index.max())
    stage = new.loc[latest, "estimate_stage"].replace("_", " ")
    pre = geometric_mean(list(range(2005, 2015)))
    post_years = list(range(2015, latest + 1))
    ex_years = [y for y in post_years if y not in (2021, 2022)]
    post_ex = geometric_mean(ex_years)
    post_incl = geometric_mean(post_years)

    diff = post_ex - pre
    def e1_verdict(gap: float) -> str:
        return ("Supported" if gap >= 0 else
                "Partially supported" if gap > -0.5 else "Not supported")
    verdict = e1_verdict(diff)

    pre_ex_gfc = geometric_mean([y for y in range(2005, 2015) if y != 2009])
    sensitivity = _sensitivity(verdict, [
        {"id": "include_covid_years",
         "label": "Include FY2021 and FY2022 rather than excluding them",
         "statistic": f"{post_incl:.2f}% vs {pre:.2f}%",
         "gap_pp": round(post_incl - pre, 2),
         "verdict": e1_verdict(post_incl - pre)},
        {"id": "symmetric_crisis_exclusion",
         "label": "Also exclude the earlier decade's crisis year (FY2009)",
         "statistic": f"{post_ex:.2f}% vs {pre_ex_gfc:.2f}%",
         "gap_pp": round(post_ex - pre_ex_gfc, 2),
         "verdict": e1_verdict(post_ex - pre_ex_gfc)},
    ])
    return {
        "id": "E1", "pillar": "economy",
        "question": "Has post-2014 real GDP growth matched or exceeded the 2004–2014 average?",
        "verdict": verdict, "confidence": "Medium",
        "headline": {"label": f"Real GDP growth, FY2015–FY{latest} ex-COVID vs FY2005–FY2014",
                     "value": f"{post_ex:.1f}% vs {pre:.1f}%",
                     "unit": "geometric mean of official annual growth rates"},
        "statistics": {
            "pre2014_geomean_pct": round(pre, 2),
            "post2014_geomean_ex_covid_pct": round(post_ex, 2),
            "post2014_geomean_incl_all_pct": round(post_incl, 2),
            "latest_fy": latest, "excluded_years": [2021, 2022],
            "growth_rate_splice": {"old_base_through_fy": 2023,
                                   "new_base_from_fy": 2024},
            "overlap_revisions_pp": {
                int(r.fy): round(float(r.revision_pp), 1) for r in overlap.itertuples()},
            "latest_estimate_status": f"{stage.capitalize()} estimate",
        },
        "sensitivity": sensitivity,
        "counter_metric": None,
        "narrative": (
            f"Excluding the FY2021 COVID collapse and FY2022 rebound, official real-GDP growth "
            f"rates average {post_ex:.1f}% geometrically over FY2015–FY{latest}, against "
            f"{pre:.1f}% over FY2005–FY2014 — a gap of {diff:+.1f} percentage points. The "
            f"calculation uses 2011-12-base annual rates through FY2023 and 2022-23-base rates "
            f"from FY2024; constant-price levels are never joined. The new base changes "
            + " and ".join(
                f"FY{int(row.fy)} growth from {row.old_base_growth_pct}% to {row.new_base_growth_pct}%"
                for row in overlap.itertuples())
            + ". "
            f"Including all years gives {post_incl:.1f}%. FY{latest} is a {stage} estimate "
            f"and the new base has no figures before FY2023, so confidence remains Medium."),
        "series_ids": ["mospi_nas.gdp_long_stitched", "mospi_nas.backseries_key_aggregates",
                       "mospi_nas.gdp_2022_23_base", "mospi_nas.gdp_base_overlap"],
        "computed": True, "pending_inputs": [],
    }


def e2() -> dict:
    bag = pd.read_parquet(TIDY / "budget_bag.parquet")
    w = bag.pivot_table(index=["fy", "estimate"], columns="item", values="value")
    act = w.xs("actual", level="estimate")
    eff_capex_share = ((act.capital_expenditure + act.grants_capital_assets)
                       / act.total_expenditure * 100)
    latest = int(act.index.max())
    a_2020, a_latest = eff_capex_share[2020], eff_capex_share[latest]
    part_a = (a_latest - a_2020) >= 5

    fd = bag[bag.item == "fiscal_deficit_pct_gdp"].pivot_table(
        index="fy", columns="estimate", values="value")
    tgt_years = [y for y in range(2022, latest + 1) if y in fd.index]
    hits = {int(y): bool(fd.loc[y, "actual"] <= fd.loc[y, "be"] + 0.3) for y in tgt_years
            if pd.notna(fd.loc[y, "actual"]) and pd.notna(fd.loc[y, "be"])}
    part_b = sum(hits.values()) >= len(hits) / 2

    def e2_verdict(a: bool, b: bool) -> str:
        return ("Supported" if a and b else
                "Not supported" if not (a or b) else "Partially supported")
    verdict = e2_verdict(part_a, part_b)

    # Part (a) reads the pre-COVID FY2020 baseline and is unaffected.
    hits_ex_covid = {y: ok for y, ok in hits.items() if y != 2022}
    part_b_ex = sum(hits_ex_covid.values()) >= len(hits_ex_covid) / 2
    sensitivity = _sensitivity(verdict, [
        {"id": "exclude_covid_target_year",
         "label": "Drop FY2022 from the budget-target comparison",
         "statistic": f"{sum(hits_ex_covid.values())} of {len(hits_ex_covid)} years met target",
         "verdict": e2_verdict(part_a, part_b_ex)},
    ])
    interest_share = (act.interest_payments / act.revenue_receipts * 100)
    return {
        "id": "E2", "pillar": "economy",
        "question": "Has the post-FY21 capex push shifted the spending mix, and have deficit targets been met?",
        "verdict": verdict, "confidence": "Medium",
        "headline": {"label": f"Effective capex share of total expenditure, FY2020 → FY{latest}",
                     "value": f"{a_2020:.1f}% → {a_latest:.1f}%", "unit": "% of total expenditure"},
        "statistics": {
            "effective_capex_share_fy2020_pct": round(a_2020, 1),
            "effective_capex_share_latest_pct": round(a_latest, 1),
            "latest_actuals_fy": latest,
            "part_a_pass_5pp": bool(part_a),
            "fiscal_deficit_target_hits": hits,
            "part_b_pass_half_within_0p3pp": bool(part_b),
            "fd_actual_vs_be_pct_gdp": {int(y): [round(fd.loc[y, "actual"], 1), round(fd.loc[y, "be"], 1)]
                                        for y in tgt_years},
        },
        "sensitivity": sensitivity,
        "counter_metric": {
            "label": "Interest payments as % of revenue receipts (actuals)",
            "fy2014": round(interest_share[2014], 1),
            "latest": round(interest_share[latest], 1),
            "note": "Debt servicing still absorbs roughly the same share of revenue as in "
                    "FY2014; general-government debt-to-GDP (IMF WEO) is shown on the drill-down.",
        },
        "narrative": (
            f"The Centre's effective capital expenditure (capex plus grants for capital-asset "
            f"creation) rose from {a_2020:.1f}% of total expenditure in FY2020 to "
            f"{a_latest:.1f}% in FY{latest} — a shift of {a_latest - a_2020:.1f} percentage "
            f"points, well beyond the 5-point rubric threshold. Fiscal-deficit outcomes have "
            f"tracked the glide path: in {sum(hits.values())} of {len(hits)} years from FY2022 "
            f"the audited deficit ratio landed within 0.3 points of that year's budget "
            f"target. The counter-metric tempers the picture: interest payments absorb "
            f"{interest_share[latest]:.0f}% of revenue receipts against "
            f"{interest_share[2014]:.0f}% in FY2014, and the FY2021 deficit (9.2% of GDP against "
            f"a 3.5% target) remains in the debt stock."),
        "series_ids": ["budget_cga.expenditure_mix", "budget_cga.deficits", "weo.GGXWDG_NGDP"],
        "computed": True, "pending_inputs": [],
    }


def e3() -> dict:
    data = pd.read_parquet(TIDY / "formalization.parquet")
    stats = {}
    rose = 0
    for metric in ("gst_taxpayer_base", "epfo_net_payroll", "plfs_regular_wage_share"):
        series = data[data.metric == metric].sort_values("fy")
        first, latest = series.iloc[0], series.iloc[-1]
        direction = bool(latest.value > first.value)
        rose += direction
        stats[metric] = {"first_fy": int(first.fy), "first": round(float(first.value), 2),
                         "latest_fy": int(latest.fy), "latest": round(float(latest.value), 2),
                         "rose": direction}
    verdict = "Supported" if rose == 3 else "Partially supported" if rose == 2 else "Not supported"
    sensitivity = _sensitivity(verdict, [], empty_reason=(
        "The rule reads the direction between the FY2018 and latest endpoints, both "
        "non-COVID years. No other treatment is registered and the path between the "
        "endpoints is not scored, so no alternative can bind."))
    return {
        "id": "E3", "pillar": "economy",
        "question": "Is formalization rising — do GST base, EPFO enrollment and PLFS regular-wage share point the same direction?",
        "verdict": verdict, "confidence": "Medium",
        "headline": {"label": "Formalization signals rising over their comparable windows",
                     "value": f"{rose} of 3", "unit": "independent indicators"},
        "statistics": {"signals": stats, "plfs_scored_window": [2018, 2024],
                       "plfs_2025_redesign_excluded": True},
        "sensitivity": sensitivity,
        "counter_metric": {"label": "PLFS regular-wage/salaried share",
                           "first": stats["plfs_regular_wage_share"]["first"],
                           "latest": stats["plfs_regular_wage_share"]["latest"],
                           "note": "The household-survey employment-quality signal fell even as administrative registrations rose."},
        "narrative": (
            "The GST taxpayer base rose from 66.5 lakh in 2017 to 1.51 crore in 2025, and "
            "EPFO's annual net-payroll total was higher in FY2024 than FY2019. The PLFS signal "
            "does not agree: regular wage or salaried workers fell from 22.8% of employment in "
            "FY2018 to 21.7% in FY2024. Two of three registered signals therefore rise, producing "
            "a Partially supported verdict. EPFO net payroll is provisional, includes exits and "
            "re-joiners, and is not equivalent to new jobs. The redesigned CY2025 PLFS series is "
            "shown as a break and excluded from this FY comparison."),
        "series_ids": ["gstn.taxpayer_base", "epfo.net_payroll", "mospi.plfs_regular_wage"],
        "computed": True, "pending_inputs": [],
    }


def e4() -> dict:
    wages = pd.read_parquet(TIDY / "rural_wages.parquet")
    india = wages[wages.state == "ALL INDIA"].pivot(
        index="fy", columns="occupation", values="wage_rs_per_day")
    hbs = pd.read_parquet(TIDY / "rbi_hbs_fy.parquet")
    cpi_al = hbs[(hbs.table == "cpi_annual") & (hbs.item == "AL")].set_index("fy").value
    nas = pd.read_parquet(TIDY / "mospi_nas_fy.parquet")
    pc = (nas[(nas.statement == "HBS_T2") & (nas.item == "Per Capita GDP (₹)")]
          .sort_values("vintage").groupby("fy").last().value)

    first, last = 2015, int(india.index.max())
    span = last - first
    cpi_ratio = cpi_al[last] / cpi_al[first]
    pc_cagr = ((pc[last] / pc[first]) ** (1 / span) - 1) * 100

    def tier(cagr: float) -> str:
        if cagr <= 0:
            return "Not supported"
        return "Supported" if cagr >= pc_cagr / 2 else "Partially supported"

    per_occ = {}
    for occ in ("agricultural", "non_agricultural"):
        nominal = india[occ][last] / india[occ][first]
        real_cagr = ((nominal / cpi_ratio) ** (1 / span) - 1) * 100
        per_occ[occ] = {
            "nominal_first_rs": round(float(india[occ][first]), 1),
            "nominal_latest_rs": round(float(india[occ][last]), 1),
            "real_cagr_pct": round(real_cagr, 2),
            "tier": tier(real_cagr),
        }
    order = ["Not supported", "Partially supported", "Supported"]
    verdict = min((per_occ[o]["tier"] for o in per_occ), key=order.index)

    # Rescore the same nominal wages against New CPI Rural from the same table.
    cpi_rural = hbs[(hbs.table == "cpi_annual")
                    & (hbs.item == "New CPI Rural")].set_index("fy").value
    alternatives = []
    if first in cpi_rural.index and last in cpi_rural.index:
        alt_ratio = cpi_rural[last] / cpi_rural[first]
        alt_tiers, alt_cagrs = [], []
        for occ in ("agricultural", "non_agricultural"):
            nominal = india[occ][last] / india[occ][first]
            alt_cagr = ((nominal / alt_ratio) ** (1 / span) - 1) * 100
            alt_cagrs.append(alt_cagr)
            alt_tiers.append(tier(alt_cagr))
        alternatives = [{
            "id": "alternative_rural_deflator",
            "label": "Deflate by New CPI Rural instead of CPI-AL",
            "statistic": f"{alt_cagrs[0]:.2f}% & {alt_cagrs[1]:.2f}% a year vs "
                         f"{pc_cagr:.2f}% per-capita GDP",
            "verdict": min(alt_tiers, key=order.index)}]
    sensitivity = _sensitivity(verdict, alternatives, empty_reason=(
        "New CPI Rural does not cover both endpoints of the registered window."))
    agri, nonagri = per_occ["agricultural"], per_occ["non_agricultural"]
    return {
        "id": "E4", "pillar": "economy",
        "question": "Have rural real wages grown alongside GDP?",
        "verdict": verdict, "confidence": "Medium",
        "headline": {"label": f"Real rural wage growth vs per-capita GDP growth, FY{first}–FY{last}",
                     "value": f"{agri['real_cagr_pct']:.1f}% & {nonagri['real_cagr_pct']:.1f}% "
                              f"vs {pc_cagr:.1f}%",
                     "unit": "CAGR, CPI-AL-deflated wages vs real per-capita GDP"},
        "statistics": {
            "scored_window": [first, last],
            "occupations": per_occ,
            "cpi_al_inflation_cagr_pct": round((cpi_ratio ** (1 / span) - 1) * 100, 2),
            "real_pc_gdp_cagr_pct": round(pc_cagr, 2),
            "supported_threshold_pct": round(pc_cagr / 2, 2),
            "pc_gdp_base": "2011-12 constant, continuous series (no splice); "
                           "2022-23-base revisions shown as context on the chart",
            "fy2021_partial_months": True,
        },
        "sensitivity": sensitivity,
        "counter_metric": {
            "label": "Real per-capita GDP CAGR over the same window",
            "latest": round(pc_cagr, 1),
            "note": "Rural wage purchasing power grew far slower than average incomes.",
        },
        "narrative": (
            f"Labour Bureau wage rates (via RBI's States handbook, Amendment 7) show men's "
            f"all-India daily wages rising from ₹{agri['nominal_first_rs']:.0f} to "
            f"₹{agri['nominal_latest_rs']:.0f} (agricultural) and ₹{nonagri['nominal_first_rs']:.0f} "
            f"to ₹{nonagri['nominal_latest_rs']:.0f} (non-agricultural) over FY{first}–FY{last}. "
            f"Deflated by CPI-AL, that is {agri['real_cagr_pct']:.1f}% and "
            f"{nonagri['real_cagr_pct']:.1f}% a year in real terms — positive, but well below "
            f"half of the {pc_cagr:.1f}% real per-capita GDP growth rate the rubric requires "
            f"for Supported. Both occupations therefore score Partially supported: rural wage "
            f"purchasing power roughly held its ground while average incomes rose much faster. "
            f"FY2021 wage averages omit COVID-lockdown months, and the per-capita comparison "
            f"uses the continuous 2011-12-base series."),
        "series_ids": ["rbi_states.rural_wages", "rbi_hbs.cpi_annual", "mospi_nas.hbs_t2_vintages"],
        "computed": True, "pending_inputs": [],
    }


def e7() -> dict:
    # Scored from CGA-audited Union "Budget at a Glance" actuals (budget_cga.*).
    bag = pd.read_parquet(TIDY / "budget_bag.parquet")
    act = bag[bag.estimate == "actual"].pivot_table(index="fy", columns="item", values="value")
    latest = int(act.index.max())
    base = 2020

    interest_to_rev = (act.interest_payments / act.revenue_receipts * 100)
    nominal_gdp = act.fiscal_deficit / (act.fiscal_deficit_pct_gdp / 100)
    tax_to_gdp = (act.tax_revenue_net / nominal_gdp * 100)

    itr_base, itr_latest = interest_to_rev[base], interest_to_rev[latest]
    ttg_base, ttg_latest = tax_to_gdp[base], tax_to_gdp[latest]
    part_a = (itr_latest - itr_base) <= 2.0          # servicing burden not materially higher
    part_b = ttg_latest >= ttg_base                  # revenue base at least held
    verdict = ("Supported" if part_a and part_b else
               "Not supported" if not (part_a or part_b) else "Partially supported")

    # The scored statistic reads only the FY2020 baseline and the latest actual;
    # FY2021-22 never enter either side, so their treatment cannot bind.
    assert base not in (2021, 2022) and latest not in (2021, 2022)
    sensitivity = _sensitivity(verdict, [], empty_reason=(
        f"The scored comparison reads only the FY{base} baseline and FY{latest} actual. "
        "The excluded COVID years FY2021-22 never enter either side, so their treatment "
        "cannot change the verdict. Budget estimates are not scored, so no later endpoint "
        "is available as an alternative."))

    # Centre-only perimeter; the IMF WEO line below is general government (Centre +
    # states) and is retained as cross-country context only.
    hbs = pd.read_parquet(TIDY / "rbi_hbs_fy.parquet")
    union_debt = (hbs[(hbs.table == "govt_debt_ratios")
                      & (hbs.item == "Total Liabilities of the Centre (2+3)")]
                  .set_index("fy").value.sort_index())
    ud_2014, ud_base = float(union_debt[2014]), float(union_debt[base])
    ud_latest_fy = int(union_debt.index.max())
    ud_latest = float(union_debt[ud_latest_fy])
    ud_covid_peak_fy = int(union_debt.loc[2021:2022].idxmax())
    ud_covid_peak = float(union_debt[ud_covid_peak_fy])

    weo = pd.read_parquet(TIDY / "benchmarks_weo.parquet")
    debt = weo[(weo.iso3 == "IND") & (weo.indicator == "GGXWDG_NGDP") & (~weo.projection)].sort_values("year")
    debt_2014 = float(debt[debt.year == 2014].value.iloc[0])
    debt_2020 = float(debt[debt.year == 2020].value.iloc[0])
    debt_latest_row = debt.iloc[-1]
    debt_latest = float(debt_latest_row.value)

    covid = {int(y): round(float(interest_to_rev[y]), 1) for y in (2021, 2022) if y in interest_to_rev}
    return {
        "id": "E7", "pillar": "economy",
        "question": "Is the government's debt-servicing burden staying manageable as it borrows and spends more?",
        "verdict": verdict, "confidence": "Medium",
        "headline": {"label": f"Interest payments as % of revenue receipts, FY{base} → FY{latest}",
                     "value": f"{itr_base:.1f}% → {itr_latest:.1f}%",
                     "unit": "% of revenue receipts (CGA-audited actuals)"},
        "statistics": {
            "baseline_fy": base, "latest_actuals_fy": latest,
            "interest_to_revenue_fy2020_pct": round(itr_base, 1),
            "interest_to_revenue_latest_pct": round(itr_latest, 1),
            "interest_to_revenue_covid_pct": covid,
            "part_a_pass_within_2pp": bool(part_a),
            "tax_to_gdp_fy2020_pct": round(ttg_base, 1),
            "tax_to_gdp_latest_pct": round(ttg_latest, 1),
            "part_b_pass_base_or_above": bool(part_b),
            "nominal_gdp_basis": "budget document's own per-year GDP assumption (matches E2 deficit ratios)",
            "union_debt_to_gdp": {"basis": "RBI HBS Table 239, Total Liabilities of the Centre, % of GDP (fiscal year)",
                                  "fy2014_pct": round(ud_2014, 1), f"fy{base}_pct": round(ud_base, 1),
                                  "covid_peak_fy": ud_covid_peak_fy, "covid_peak_pct": round(ud_covid_peak, 1),
                                  "latest_fy": ud_latest_fy, "latest_pct": round(ud_latest, 1)},
            "debt_stock_context": {"basis": "IMF WEO general government gross debt, % of GDP (calendar year) "
                                            "- wider Centre-plus-states perimeter, context only",
                                   "cy2014_pct": round(debt_2014, 1), "cy2020_pct": round(debt_2020, 1),
                                   "latest_cy": int(debt_latest_row.year), "latest_pct": round(debt_latest, 1)},
        },
        "sensitivity": sensitivity,
        "counter_metric": {
            "label": "Union government debt-to-GDP (RBI)",
            "latest": round(ud_latest, 1),
            "note": f"The debt *level* is higher than before the pandemic: the Centre's total "
                    f"liabilities were {ud_latest:.1f}% of GDP in FY{ud_latest_fy}, against "
                    f"{ud_base:.1f}% in FY{base} and {ud_2014:.1f}% in FY2014, after peaking at "
                    f"{ud_covid_peak:.1f}% in FY{ud_covid_peak_fy}. This is RBI's published "
                    f"Centre-only series; the IMF WEO figure shown on the chart covers the wider "
                    f"Centre-plus-states perimeter and is not comparable in level.",
        },
        "narrative": (
            f"Interest payments absorbed {itr_latest:.1f}% of the Centre's revenue receipts in "
            f"FY{latest}, against {itr_base:.1f}% in FY{base} — within the 2-point rubric band, "
            f"so the debt-servicing burden did not materially worsen despite the post-FY21 "
            f"borrowing surge (it did spike to {covid.get(2021, float('nan')):.1f}% in the FY2021 "
            f"COVID year before easing back). The revenue base also strengthened: net tax "
            f"revenue rose from {ttg_base:.1f}% to {ttg_latest:.1f}% of GDP. Both scored parts "
            f"pass, so the servicing burden is judged manageable. The balancing measure is the "
            f"debt *level* itself: on RBI's published Centre-only basis, the Union government's "
            f"total liabilities were {ud_latest:.1f}% of GDP in FY{ud_latest_fy}, above the "
            f"{ud_base:.1f}% of FY{base} and the {ud_2014:.1f}% of FY2014, having peaked at "
            f"{ud_covid_peak:.1f}% in FY{ud_covid_peak_fy}. So the burden of servicing the debt is "
            f"being carried, but on a larger stock than before the pandemic. Confidence stays "
            f"capped at Medium because the budget documents and RBI's Handbook draw on the same "
            f"government accounts rather than forming two independent dataset classes."),
        "series_ids": ["budget_cga.receipts", "budget_cga.expenditure_mix",
                       "budget_cga.deficits", "rbi_hbs.govt_debt_ratios",
                       "rbi_hbs.centre_liabilities", "weo.GGXWDG_NGDP"],
        "computed": True, "pending_inputs": [],
    }


# The three employment questions read the statements in which MoSPI itself places the
# NSS quinquennial rounds beside PLFS, so each can compare 2023-24 against a genuine
# pre-2014 reference round.
PLFS_REFERENCE = "2011-12"      # last round before the boundary
PLFS_EARLIEST = "2004-05"       # earliest round on the same published statement
PLFS_LATEST = "2023-24"
PLFS_FIRST_PLFS_ROUND = "2017-18"

LOW_CONFIDENCE_REASON = (
    "The comparison crosses the 2017-18 replacement of the NSS Employment-Unemployment "
    "survey by PLFS — a methodology break in a load-bearing input, which is the SCOPE §5 "
    "definition of Low. MoSPI publishes the rounds in one statement and attaches its own "
    "note on comparability; this project honours that note rather than reading past it.")

UR_EXCLUSION_REASON = (
    "The unemployment rate is not scored in any of these rules. Across the same break, "
    "rural male unemployment in usual status reads 1.7% in 2011-12 and 5.8% in 2017-18; "
    "comparing that across instruments would measure the questionnaire, not the labour "
    "market. It is displayed within PLFS only.")


def _plfs(table: str, **filters):
    frame = pd.read_parquet(TIDY / f"{table}.parquet")
    for column, value in filters.items():
        frame = frame[frame[column] == value]
    return frame.set_index("round").value


def e5() -> dict:
    # LFPR and WPR at 15+, all-India, usual status (ps+ss), scored against two
    # registered reference rounds.
    lfpr = _plfs("plfs_participation", metric="lfpr", category="15+",
                 sector="rural+urban", sex="person")
    wpr = _plfs("plfs_participation", metric="wpr", category="15+",
                sector="rural+urban", sex="person")
    female = _plfs("plfs_participation", metric="lfpr", category="15+",
                   sector="rural+urban", sex="female")

    def verdict_for(reference: str) -> str:
        at_or_above_ref = (lfpr[PLFS_LATEST] >= lfpr[reference]
                           and wpr[PLFS_LATEST] >= wpr[reference])
        at_or_above_earliest = (lfpr[PLFS_LATEST] >= lfpr[PLFS_EARLIEST]
                                and wpr[PLFS_LATEST] >= wpr[PLFS_EARLIEST])
        if at_or_above_earliest:
            return "Supported"
        return "Partially supported" if at_or_above_ref else "Not supported"

    verdict = verdict_for(PLFS_REFERENCE)
    within_plfs = ("Supported"
                   if (lfpr[PLFS_LATEST] >= lfpr[PLFS_FIRST_PLFS_ROUND]
                       and wpr[PLFS_LATEST] >= wpr[PLFS_FIRST_PLFS_ROUND])
                   else "Not supported")
    sensitivity = _sensitivity(verdict, [
        {"id": "within_plfs_only",
         "label": "Compare within PLFS only, 2017-18 to 2023-24, avoiding the survey break",
         "statistic": (f"LFPR {lfpr[PLFS_FIRST_PLFS_ROUND]:.1f}% → {lfpr[PLFS_LATEST]:.1f}%, "
                       f"WPR {wpr[PLFS_FIRST_PLFS_ROUND]:.1f}% → {wpr[PLFS_LATEST]:.1f}%"),
         "verdict": within_plfs},
        {"id": "earliest_round_as_reference",
         "label": "Use 2009-10 as the pre-2014 reference round instead of 2011-12",
         "statistic": (f"LFPR {lfpr['2009-10']:.1f}% and WPR {wpr['2009-10']:.1f}% "
                       f"in 2009-10"),
         "verdict": verdict_for("2009-10")},
    ])
    return {
        "id": "E5", "pillar": "economy",
        "question": "Are as many people in the labour force and in work as before 2014?",
        "verdict": verdict, "confidence": "Low",
        "headline": {"label": "Labour-force participation rate (15+), 2004-05 → 2023-24",
                     "value": f"LFPR {lfpr[PLFS_LATEST]:.1f}% vs {lfpr[PLFS_EARLIEST]:.1f}% in 2004-05",
                     "unit": "% of population aged 15+, usual status (ps+ss)"},
        "statistics": {
            "scored_rounds": [PLFS_EARLIEST, PLFS_REFERENCE, PLFS_LATEST],
            "lfpr_pct": {r: round(float(lfpr[r]), 1) for r in lfpr.index},
            "wpr_pct": {r: round(float(wpr[r]), 1) for r in wpr.index},
            "female_lfpr_pct": {r: round(float(female[r]), 1) for r in female.index},
            "at_or_above_2011_12": bool(lfpr[PLFS_LATEST] >= lfpr[PLFS_REFERENCE]
                                        and wpr[PLFS_LATEST] >= wpr[PLFS_REFERENCE]),
            "at_or_above_2004_05": bool(lfpr[PLFS_LATEST] >= lfpr[PLFS_EARLIEST]
                                        and wpr[PLFS_LATEST] >= wpr[PLFS_EARLIEST]),
            "instrument_break": "NSS-EUS rounds to 2011-12; PLFS from 2017-18",
            "unemployment_not_scored": UR_EXCLUSION_REASON,
        },
        "sensitivity": sensitivity,
        "counter_metric": {
            "label": "Female labour-force participation (15+), against 2004-05",
            "first": round(float(female[PLFS_EARLIEST]), 1),
            "latest": round(float(female[PLFS_LATEST]), 1),
            "note": "Women's participation is where almost all of the movement is, in both "
                    "directions. It fell from 42.7% in 2004-05 to 23.3% by 2017-18 and has "
                    "risen steeply since — and it is still below where the record begins.",
        },
        "narrative": (
            f"Labour-force participation among people aged 15 and above was "
            f"{lfpr[PLFS_LATEST]:.1f}% in 2023-24, against {lfpr[PLFS_REFERENCE]:.1f}% in 2011-12 "
            f"and {lfpr[PLFS_EARLIEST]:.1f}% in 2004-05; the worker-population ratio was "
            f"{wpr[PLFS_LATEST]:.1f}%, against {wpr[PLFS_REFERENCE]:.1f}% and "
            f"{wpr[PLFS_EARLIEST]:.1f}%. Both are clearly above their 2011-12 levels and both "
            f"remain below 2004-05, so the registered rule returns {verdict.lower()}. "
            f"Women's participation carries almost all of the movement: "
            f"{female[PLFS_EARLIEST]:.1f}% in 2004-05, {female[PLFS_FIRST_PLFS_ROUND]:.1f}% in "
            f"2017-18 and {female[PLFS_LATEST]:.1f}% in 2023-24. Confidence is capped at Low "
            f"because the comparison crosses the 2017-18 survey redesign, and the unemployment "
            f"rate is deliberately excluded from the rule for the same reason."),
        "series_ids": ["mospi.plfs_participation", "mospi.plfs_employment"],
        "computed": True, "pending_inputs": [],
    }


def e11() -> dict:
    # The publisher's long run has no all-India persons column before 2017-18, so the
    # rule scores the four cells it does publish rather than weighting them into one
    # this source never prints.
    cells = [("rural", "male"), ("rural", "female"), ("urban", "male"), ("urban", "female")]
    share = {f"{sector}_{sex}": _plfs("plfs_job_quality", metric="employment_status_share",
                                      category="regular_wage_salaried", sector=sector, sex=sex)
             for sector, sex in cells}
    form = pd.read_parquet(TIDY / "formalization.parquet")
    all_india = form[form.metric == "plfs_regular_wage_share"].set_index("fy").value

    def rose_against(reference: str) -> int:
        return sum(series[PLFS_LATEST] > series[reference] for series in share.values())

    def verdict_for(count: int) -> str:
        return ("Supported" if count == 4 else
                "Partially supported" if count >= 2 else "Not supported")

    risen = int(rose_against(PLFS_REFERENCE))
    verdict = verdict_for(risen)
    sensitivity = _sensitivity(verdict, [
        {"id": "within_plfs_only",
         "label": "Compare within PLFS only, 2017-18 to 2023-24, avoiding the survey break",
         "statistic": f"{int(rose_against(PLFS_FIRST_PLFS_ROUND))} of 4 cells rose",
         "verdict": verdict_for(rose_against(PLFS_FIRST_PLFS_ROUND))},
        {"id": "earliest_round_as_reference",
         "label": "Use 2004-05 as the reference round instead of 2011-12",
         "statistic": f"{int(rose_against(PLFS_EARLIEST))} of 4 cells rose",
         "verdict": verdict_for(rose_against(PLFS_EARLIEST))},
    ])
    return {
        "id": "E11", "pillar": "economy",
        "question": "Is a larger share of workers in regular salaried jobs than before 2014?",
        "verdict": verdict, "confidence": "Low",
        "headline": {"label": "Regular salaried share of workers, 2011-12 → 2023-24",
                     "value": f"{risen} of 4 published groups rose",
                     "unit": "rural and urban, men and women"},
        "statistics": {
            "scored_rounds": [PLFS_REFERENCE, PLFS_LATEST],
            "regular_salaried_share_pct": {
                cell: {r: round(float(series[r]), 1) for r in series.index}
                for cell, series in share.items()},
            "cells_risen_against_2011_12": int(risen),
            "all_india_share_pct": {"2017-18": round(float(all_india[2018]), 1),
                                    "2023-24": round(float(all_india[2024]), 1)},
            "instrument_break": "NSS-EUS rounds to 2011-12; PLFS from 2017-18",
            "no_all_india_column_before_2017_18": True,
        },
        "sensitivity": sensitivity,
        "counter_metric": {
            "label": "All-India regular salaried share of workers (PLFS only)",
            "first": round(float(all_india[2018]), 1),
            "latest": round(float(all_india[2024]), 1),
            "note": "Every published group rose, and the all-India share still fell — from "
                    "22.8% to 21.7%. Both are true: employment shifted toward the groups where "
                    "the salaried share is lowest, chiefly rural women. Neither figure is shown "
                    "without the other.",
        },
        "narrative": (
            f"The share of workers in regular wage or salaried jobs rose against 2011-12 in "
            f"{risen} of the 4 groups MoSPI publishes on this basis: rural men "
            f"{share['rural_male'][PLFS_REFERENCE]:.1f}% → {share['rural_male'][PLFS_LATEST]:.1f}%, "
            f"rural women {share['rural_female'][PLFS_REFERENCE]:.1f}% → "
            f"{share['rural_female'][PLFS_LATEST]:.1f}%, urban men "
            f"{share['urban_male'][PLFS_REFERENCE]:.1f}% → {share['urban_male'][PLFS_LATEST]:.1f}%, "
            f"urban women {share['urban_female'][PLFS_REFERENCE]:.1f}% → "
            f"{share['urban_female'][PLFS_LATEST]:.1f}%. The registered rule therefore returns "
            f"{verdict.lower()}. It has to be read with its counter-metric: the all-India "
            f"salaried share fell from {all_india[2018]:.1f}% to {all_india[2024]:.1f}% over the "
            f"PLFS rounds, because employment shifted toward the groups with the lowest salaried "
            f"shares. Confidence is capped at Low: the comparison crosses the 2017-18 survey "
            f"redesign."),
        "series_ids": ["mospi.plfs_job_quality", "mospi.plfs_regular_wage"],
        "computed": True, "pending_inputs": [],
    }


def e12() -> dict:
    # A different population from E5 and E11: regular salaried employees in non-
    # agriculture only, who are about a fifth of all workers.
    conditions = ["no_written_contract", "no_paid_leave", "no_social_security"]
    series = {c: _plfs("plfs_job_quality", metric="employment_condition", category=c,
                       sector="rural+urban", sex="person") for c in conditions}
    form = pd.read_parquet(TIDY / "formalization.parquet")
    salaried_share = float(form[form.metric == "plfs_regular_wage_share"]
                           .set_index("fy").value[2024])

    def fell_against(reference: str) -> int:
        return sum(s[PLFS_LATEST] < s[reference] for s in series.values())

    def verdict_for(count: int) -> str:
        return ("Supported" if count == 3 else
                "Partially supported" if count >= 1 else "Not supported")

    improved = int(fell_against(PLFS_REFERENCE))
    verdict = verdict_for(improved)
    sensitivity = _sensitivity(verdict, [
        {"id": "within_plfs_only",
         "label": "Compare within PLFS only, 2017-18 to 2023-24, avoiding the survey break",
         "statistic": f"{int(fell_against(PLFS_FIRST_PLFS_ROUND))} of 3 measures improved",
         "verdict": verdict_for(fell_against(PLFS_FIRST_PLFS_ROUND))},
        {"id": "earliest_round_as_reference",
         "label": "Use 2004-05 as the reference round instead of 2011-12",
         "statistic": f"{int(fell_against(PLFS_EARLIEST))} of 3 measures improved",
         "verdict": verdict_for(fell_against(PLFS_EARLIEST))},
    ])
    return {
        "id": "E12", "pillar": "economy",
        "question": "Are salaried jobs more secure than before 2014?",
        "verdict": verdict, "confidence": "Low",
        "headline": {"label": "Job-security measures improving, 2011-12 → 2023-24",
                     "value": f"{improved} of 3 measures improved",
                     "unit": "contract, paid leave, social security",
                     },
        "statistics": {
            "scored_rounds": [PLFS_REFERENCE, PLFS_LATEST],
            "share_without_pct": {c: {r: round(float(s[r]), 1) for r in s.index}
                                  for c, s in series.items()},
            "measures_improved_against_2011_12": int(improved),
            "population_covered": "regular wage/salaried employees in non-agriculture",
            "salaried_share_of_all_workers_pct": round(salaried_share, 1),
            "instrument_break": "NSS-EUS rounds to 2011-12; PLFS from 2017-18",
        },
        "sensitivity": sensitivity,
        "counter_metric": {
            "label": "Share of all workers this question describes",
            "first": None, "latest": round(salaried_share, 1),
            "note": "These three questions are put only to regular salaried employees outside "
                    "agriculture. They are 21.7% of workers, and the survey asks the "
                    "self-employed and casual labourers nothing equivalent — so no figure here "
                    "describes the other 78%.",
        },
        "narrative": (
            f"Among regular wage or salaried employees in non-agriculture, "
            f"{improved} of the 3 published job-security measures improved against 2011-12: the "
            f"share with no written contract fell from "
            f"{series['no_written_contract'][PLFS_REFERENCE]:.1f}% to "
            f"{series['no_written_contract'][PLFS_LATEST]:.1f}%, with no paid leave from "
            f"{series['no_paid_leave'][PLFS_REFERENCE]:.1f}% to "
            f"{series['no_paid_leave'][PLFS_LATEST]:.1f}%, and with no social-security benefit "
            f"from {series['no_social_security'][PLFS_REFERENCE]:.1f}% to "
            f"{series['no_social_security'][PLFS_LATEST]:.1f}%. The registered rule returns "
            f"{verdict.lower()}. Two boundaries bound how far it reaches: it describes only the "
            f"{salaried_share:.1f}% of workers who are salaried employees outside agriculture, "
            f"and more than half of even that group still has no written contract. Confidence is "
            f"capped at Low because the comparison crosses the 2017-18 survey redesign."),
        "series_ids": ["mospi.plfs_job_quality"],
        "computed": True, "pending_inputs": [],
    }


ESSENTIALS = {
    "food": "Consumer Food Price-Overall",
    "fuel_light": "Fuel and Light-Overall",
    "health": "Health",
    "education": "Education",
}


def _cpi_fy_index(sector: str) -> pd.DataFrame:
    """Fiscal-year (Apr-Mar) average CPI by subgroup, 2012=100 base, all-India."""
    df = pd.read_parquet(TIDY / "mospi_cpi_monthly.parquet")
    d = df[(df.state == "All India") & (df.base_year == "2012")
           & (df.sector == sector)].copy()
    d["fy"] = d.year + (d.month >= 4).astype(int)
    # Keep only fiscal years with all 12 months present, so a partial trailing year
    # (FY2026 stops at Dec 2025) can never enter the comparison.
    wide = d.pivot_table(index="fy", columns="subgroup", values="index", aggfunc="mean")
    counts = d.pivot_table(index="fy", columns="subgroup", values="index", aggfunc="size")
    return wide.where(counts == 12)


def e6() -> dict:
    # Scored from already-ingested CPI (mospi.cpi_monthly) and Labour Bureau rural wages
    # (rbi_states.rural_wages).
    combined = _cpi_fy_index("Combined")
    rural = _cpi_fy_index("Rural")
    urban = _cpi_fy_index("Urban")

    wages = pd.read_parquet(TIDY / "rural_wages.parquet")
    india = wages[wages.state == "ALL INDIA"].pivot(
        index="fy", columns="occupation", values="wage_rs_per_day")

    first = 2015
    last = int(min(combined.dropna(how="all").index.max(), india.index.max()))
    span = last - first

    def cum_pct(frame: pd.DataFrame, subgroup: str) -> float:
        return float(frame[subgroup][last] / frame[subgroup][first] - 1) * 100

    headline = cum_pct(combined, "General-Overall")

    # Part A: essentials vs headline, Combined sector.
    part_a_detail = {}
    for key, subgroup in ESSENTIALS.items():
        pct = cum_pct(combined, subgroup)
        part_a_detail[key] = {
            "cumulative_pct": round(pct, 1),
            "vs_headline_pp": round(pct - headline, 1),
            "at_or_below_headline": bool(pct <= headline),
        }
    n_at_or_below = sum(v["at_or_below_headline"] for v in part_a_detail.values())
    part_a = n_at_or_below >= 3

    # Part B: nominal agricultural rural wage vs every rural essential.
    wage_ratio = float(india["agricultural"][last] / india["agricultural"][first])
    part_b_detail = {}
    for key, subgroup in ESSENTIALS.items():
        ratio = float(rural[subgroup][last] / rural[subgroup][first])
        real_cagr = ((wage_ratio / ratio) ** (1 / span) - 1) * 100
        part_b_detail[key] = {
            "essential_cumulative_pct": round((ratio - 1) * 100, 1),
            "real_wage_cagr_pct": round(real_cagr, 2),
            "wage_kept_pace": bool(real_cagr >= 0),
        }
    part_b = all(v["wage_kept_pace"] for v in part_b_detail.values())
    worst_key = min(part_b_detail, key=lambda k: part_b_detail[k]["real_wage_cagr_pct"])
    worst = part_b_detail[worst_key]

    verdict = ("Supported" if part_a and part_b else
               "Not supported" if not (part_a or part_b) else "Partially supported")

    fastest_key = max(part_a_detail, key=lambda k: part_a_detail[k]["cumulative_pct"])
    fastest = part_a_detail[fastest_key]
    label = {"food": "food", "fuel_light": "fuel and light",
             "health": "health", "education": "education"}
    rural_headline = cum_pct(rural, "General-Overall")
    urban_headline = cum_pct(urban, "General-Overall")
    housing_urban = cum_pct(urban, "Housing-Overall")

    sensitivity = _sensitivity(verdict, [], empty_reason=(
        "Housing is excluded because CPI Housing is collected for urban areas only and "
        "cannot enter a rural deflator or an all-sector comparison; including it would "
        "breach a definitional boundary. FY2026 is incomplete and cannot be an endpoint."))
    return {
        "id": "E6", "pillar": "economy",
        "question": "Are wages keeping pace with the cost of essentials?",
        "verdict": verdict, "confidence": "Medium",
        "headline": {"label": f"Cost of {label[fastest_key]} vs headline inflation, FY{first}–FY{last}",
                     "value": f"{fastest['cumulative_pct']:.0f}% vs {headline:.0f}%",
                     "unit": "cumulative change in CPI sub-index (2012=100 base)"},
        "statistics": {
            "scored_window": [first, last],
            "headline_general_cumulative_pct": round(headline, 1),
            "essentials_vs_headline": part_a_detail,
            "essentials_at_or_below_headline": int(n_at_or_below),
            "part_a_pass_3_of_4": bool(part_a),
            "wage_nominal_first_rs": round(float(india["agricultural"][first]), 1),
            "wage_nominal_latest_rs": round(float(india["agricultural"][last]), 1),
            "wage_vs_rural_essentials": part_b_detail,
            "part_b_pass_all_four": bool(part_b),
            "rural_headline_cumulative_pct": round(rural_headline, 1),
            "urban_headline_cumulative_pct": round(urban_headline, 1),
            "housing_urban_only_cumulative_pct": round(housing_urban, 1),
            "housing_excluded_from_scoring": "CPI Housing is collected for urban areas only",
            "base_year": "2012=100 only; no base splice",
            "composite_basket_constructed": False,
        },
        "sensitivity": sensitivity,
        "counter_metric": {
            "label": f"Real rural wage growth against {label[worst_key]} costs",
            "latest": worst["real_wage_cagr_pct"],
            "note": f"Measured against the fastest-rising essential ({label[worst_key]}, "
                    f"+{worst['essential_cumulative_pct']:.0f}% over the window), rural wage "
                    f"purchasing power grew {worst['real_wage_cagr_pct']:+.1f}% a year.",
        },
        "narrative": (
            f"Over FY{first}–FY{last}, headline CPI rose {headline:.0f}%. Among the four "
            f"essential sub-indices published for every sector, {label[fastest_key]} rose "
            f"fastest at {fastest['cumulative_pct']:.0f}% "
            f"({fastest['vs_headline_pp']:+.0f} points against headline), and "
            f"{n_at_or_below} of 4 rose no faster than headline — so Part A "
            f"{'passes' if part_a else 'fails'}. Nominal agricultural wages rose from "
            f"₹{float(india['agricultural'][first]):.0f} to ₹{float(india['agricultural'][last]):.0f} "
            f"a day; deflated by rural {label[worst_key]} costs, the toughest of the four, that is "
            f"{worst['real_wage_cagr_pct']:+.1f}% a year in real terms, so Part B "
            f"{'passes' if part_b else 'fails'}. Rural headline inflation ran "
            f"{rural_headline:.0f}% against {urban_headline:.0f}% urban. Housing is excluded "
            f"from scoring because CPI collects it for urban areas only "
            f"(+{housing_urban:.0f}% urban over the window). No weighted 'essentials basket' is "
            f"constructed — each sub-index is compared as published. Household consumption and "
            f"income growth are absent (the HCES 2022-24 design is not comparable to CES 2011-12, "
            f"gap `hces_consumption_growth`) and core inflation is not a published CPI group "
            f"(gap `cpi_core_official`), so this question measures wage purchasing power against "
            f"the cost of essentials, not household income overall, and confidence is capped at "
            f"Medium. The wage series covers rural men only."),
        "series_ids": ["mospi.cpi_monthly", "rbi_states.rural_wages"],
        "computed": True, "pending_inputs": [],
    }


def e9() -> dict:
    """Confidence is capped at Low: no load-bearing input spans the window."""
    social = pd.read_parquet(TIDY / "context_social.parquet")

    def gini(sector):
        rows = social[social.metric == f"consumption_gini_{sector}"].set_index("period").value
        return {"pre_break_2011_12": float(rows["2011-12"]),
                "hces_2022_23": float(rows["2022-23"]),
                "hces_2023_24": float(rows["2023-24"]),
                "change": round(float(rows["2023-24"] - rows["2022-23"]), 3)}

    MATERIAL = 0.005  # HCES fact-sheet precision; movements below this are unchanged
    gini_rows = {sector: gini(sector) for sector in ("rural", "urban")}
    for row in gini_rows.values():
        row["rose"] = bool(row["change"] > MATERIAL)
    part_a = not any(row["rose"] for row in gini_rows.values())

    mpi = social[social.metric == "multidimensional_poverty_headcount"].set_index("period").value
    mpi_first, mpi_latest = float(mpi["2015-16"]), float(mpi["2019-21"])
    part_b = bool(mpi_latest < mpi_first)

    passes = int(part_a) + int(part_b)
    rural, urban = gini_rows["rural"], gini_rows["urban"]
    return {
        "id": "E9", "pillar": "economy",
        "question": "Is growth being shared, or is inequality and deprivation widening?",
        "verdict": "Data insufficient", "confidence": None,
        "headline": {"label": "Available short-window indicators moving in a favourable direction",
                     "value": f"{passes} of 2", "unit": "independent components"},
        "statistics": {
            "consumption_gini": gini_rows,
            "gini_materiality_threshold": MATERIAL,
            "gini_scored_pair": ["2022-23", "2023-24"],
            "part_a_pass_gini_not_rising": part_a,
            "mpi_headcount_pct": {"2015-16": mpi_first, "2019-21": mpi_latest},
            "part_b_pass_mpi_fell": part_b,
            "window_covered_by_evidence": "Part A: one year. Part B: 2015-16 to 2019-21.",
        },
        "counter_metric": {
            "label": "Years of the FY2014-FY2025 window the inequality evidence actually covers",
            "latest": 1,
            "note": ("The consumption series breaks between CES 2011-12 and HCES 2022-23, so only "
                     "the 2022-23 to 2023-24 pair is comparable. That cannot answer a post-FY2014 "
                     "sharing-of-growth question.")},
        "narrative": (
            f"Two independent indicators move in a favourable direction, but neither can answer "
            f"the period in the question. Consumption inequality: "
            f"the rural Gini moved {rural['hces_2022_23']:.3f} to {rural['hces_2023_24']:.3f} and the "
            f"urban {urban['hces_2022_23']:.3f} to {urban['hces_2023_24']:.3f} between HCES 2022-23 "
            f"and 2023-24 — the only comparable pair. Multidimensional deprivation: NITI's National MPI "
            f"headcount moved from {mpi_first:.2f}% in 2015-16 to {mpi_latest:.2f}% in 2019-21, so "
            "deprivation fell over that earlier sub-period. Amendment 19 changes the finding to "
            "Data insufficient: confidence labelling cannot repair a mismatch between the claimed "
            "period and the evidence. The Gini measures one year, because the HCES 2022-24 design is not a "
            "continuation of CES 2011-12 and the two are never joined; the 2011-12 rural Gini of "
            f"{rural['pre_break_2011_12']:.3f} is shown as pre-break context only. Part B stops at "
            "2019-21, with no later MPI round. Gini and MPI measure different things and are never "
            "combined, no poverty line is derived, and income and wealth inequality are not measured "
            "here at all."),
        "series_ids": ["mospi.hces_inequality", "niti.multidimensional_poverty"],
        "computed": False,
        "pending_inputs": ["comparable_consumption_inequality_window", "updated_mpi_round"],
    }


E10_MATERIALITY_BAND_PP = 2.0  # RUBRICS E10/E7 registered band


def e10() -> dict:
    """Centre-only, net of devolution."""
    table = pd.read_parquet(TIDY / "rbi_subscription_fiscal.parquet")
    receipts = table[table.estimate_status == "actual"].pivot(
        index="fy", columns="item", values="value")
    direct, total = receipts["Direct tax (net)"], receipts["Tax revenue (net)"]
    share = (direct / total * 100).dropna()

    baseline_fy, scored_fy = 2014, 2025
    baseline, latest = float(share.loc[baseline_fy]), float(share.loc[scored_fy])
    change_pp = latest - baseline
    # The band is E7's registered 2 points, unchanged; what changed is that a within-
    # band result now has its own verdict instead of borrowing the word used where
    # evidence conflicts.
    if abs(change_pp) <= E10_MATERIALITY_BAND_PP:
        verdict = "Broadly unchanged"
    elif change_pp > 0:
        verdict = "Supported"
    else:
        verdict = "Not supported"

    assert baseline_fy not in (2021, 2022) and scored_fy not in (2021, 2022)
    sensitivity = _sensitivity(verdict, [], empty_reason=(
        f"Baseline FY{baseline_fy} and endpoint FY{scored_fy} are both non-COVID audited "
        "actuals, so excluding FY2021-22 cannot bind. Substituting the FY2026 budget "
        "estimate is prohibited by the rule, not an alternative treatment."))
    covid = {str(fy): round(float(share.loc[fy]), 1) for fy in (2021, 2022)}
    return {
        "id": "E10", "pillar": "economy",
        "question": "Has the Centre's tax mix stayed at least as direct-weighted as in FY2014?",
        "verdict": verdict, "confidence": "Medium",
        "headline": {"label": f"Direct-tax share of the Centre's net tax revenue, FY{baseline_fy} to FY{scored_fy}",
                     "value": f"{baseline:.1f}% → {latest:.1f}%", "unit": "net central tax revenue"},
        "statistics": {
            "baseline_fy": baseline_fy, "scored_fy": scored_fy,
            "direct_share_baseline_pct": round(baseline, 1),
            "direct_share_latest_pct": round(latest, 1),
            "change_pp": round(change_pp, 1),
            # FY2005+ : the scored window plus the prior decade as baseline context
            # (SCOPE's "pre-2014 shown as context where series are comparable").
            "direct_share_by_fy": {str(fy): round(float(v), 1)
                                   for fy, v in share.items() if fy >= 2005},
            "covid_years_excluded": covid,
            "fy2026_is_budget_estimate": True,
        },
        "sensitivity": sensitivity,
        "counter_metric": {
            "label": f"Indirect-tax share of the Centre's net tax revenue, FY{scored_fy}",
            "latest": round(100 - latest, 1),
            "note": ("Centre-only and net of devolution: state VAT/SGST sit outside this table, "
                     "so this is not India's total tax mix and says nothing about who ultimately "
                     "bears the burden.")},
        "narrative": (
            f"The mix has barely moved. Direct taxes were {baseline:.1f}% of the Centre's net tax "
            f"revenue in FY{baseline_fy} and {latest:.1f}% in FY{scored_fy}, a change of "
            f"{change_pp:+.1f} percentage points — too small to read as a shift in either direction, "
            f"so the registered test returns {verdict}: the move is inside the rule's own "
            f"{E10_MATERIALITY_BAND_PP:.0f}-point materiality band (Amendment 26). That is a finding, not a "
            "gap — the mix did not move materially — and it is not a claim that the mix held "
            f"steady: the share fell to {share.loc[2017]:.1f}% in FY2017 and {share.loc[2021]:.1f}% in "
            "FY2021 before recovering, and the full annual series is published below. "
            f"Indirect taxes account for the remaining "
            f"{100 - latest:.1f}%. Read this as composition, not incidence: a more direct-weighted "
            "mix is associated with progressivity, but cess and surcharge design, exemptions and "
            "household consumption patterns all determine who actually pays, and none of them is in "
            "this series. The perimeter is the Centre only — state VAT and SGST are outside the "
            "table — and both components are net of devolution to the states. GST subsumed several "
            "central indirect taxes from FY2018, so only the aggregate indirect line is continuous "
            "and scored; excise, customs and service tax are context and are never spliced across "
            f"that change. FY2021 ({covid['2021']}%) and FY2022 ({covid['2022']}%) are shown but used "
            "as neither baseline nor endpoint, and FY2026 is a budget estimate, not an actual."),
        "series_ids": ["rbi_subscription.fiscal"], "computed": True, "pending_inputs": [],
    }


def r1() -> dict:
    """Strict direction tests — no materiality band is registered. Lower is better
    throughout.
    """
    PEERS = ("CHN", "IDN", "VNM", "BGD", "BRA", "ZAF")
    WHO_GUIDELINE = 5.0  # WHO 2021 annual-mean guideline, µg/m³
    wdi = pd.read_parquet(TIDY / "benchmarks_wdi.parquet")
    pm = wdi[wdi.indicator == "EN.ATM.PM25.MC.M3"].dropna(subset=["value"])

    baseline_year = 2014
    scored_year = int(pm[pm.iso3 == "IND"].year.max())

    def change(iso3):
        rows = pm[pm.iso3 == iso3].set_index("year").value
        if baseline_year not in rows or scored_year not in rows:
            return None
        return float(rows[scored_year] - rows[baseline_year])

    india = pm[pm.iso3 == "IND"].set_index("year").value
    baseline, latest = float(india[baseline_year]), float(india[scored_year])
    india_change = latest - baseline
    peer_changes = {iso3: change(iso3) for iso3 in PEERS}
    peer_median = float(pd.Series([v for v in peer_changes.values() if v is not None]).median())

    part_a = bool(latest <= baseline)
    part_b = bool(india_change <= peer_median)

    def r1_verdict(a: bool, b: bool) -> str:
        return {2: "Supported", 1: "Partially supported"}.get(int(a) + int(b), "Not supported")
    verdict = r1_verdict(part_a, part_b)

    # Smooth both endpoints to three-year means, symmetrically for India and every peer,
    # and rescore.
    def mean3(iso3, end_year):
        rows = pm[pm.iso3 == iso3].set_index("year").value
        window = [y for y in range(end_year - 2, end_year + 1) if y in rows.index]
        return float(rows.loc[window].mean()) if len(window) == 3 else None

    ind_base3, ind_late3 = mean3("IND", baseline_year), mean3("IND", scored_year)
    peer3 = [(mean3(p, scored_year), mean3(p, baseline_year)) for p in PEERS]
    peer3_changes = [late - base for late, base in peer3 if late is not None and base is not None]
    smoothed = []
    if ind_base3 is not None and ind_late3 is not None and peer3_changes:
        ind_change3 = ind_late3 - ind_base3
        peer_median3 = float(pd.Series(peer3_changes).median())
        smoothed = [{
            "id": "three_year_average_endpoints",
            "label": f"Compare {baseline_year - 2}-{baseline_year} and "
                     f"{scored_year - 2}-{scored_year} three-year means",
            "statistic": f"{ind_base3:.1f} → {ind_late3:.1f} µg/m³ "
                         f"(peer median change {peer_median3:+.1f})",
            "gap_pp": round(ind_change3, 2),
            "verdict": r1_verdict(bool(ind_late3 <= ind_base3),
                                  bool(ind_change3 <= peer_median3))}]
    sensitivity = _sensitivity(verdict, smoothed)
    who_multiple = round(latest / WHO_GUIDELINE, 1)
    return {
        "id": "R1", "pillar": "environment",
        "question": "Has exposure to harmful air pollution declined?",
        "verdict": verdict, "confidence": "Medium",
        "headline": {"label": f"Population-weighted PM2.5 exposure, {baseline_year} to {scored_year}",
                     "value": f"{baseline:.1f} → {latest:.1f}", "unit": "micrograms per cubic metre"},
        "statistics": {
            "baseline_year": baseline_year, "scored_year": scored_year,
            "india_baseline": round(baseline, 1), "india_latest": round(latest, 1),
            "india_change": round(india_change, 1),
            "peer_changes": {k: (None if v is None else round(v, 1)) for k, v in peer_changes.items()},
            "peer_median_change": round(peer_median, 1),
            "part_a_pass_at_or_below_baseline": part_a,
            "part_b_pass_at_or_below_peer_median": part_b,
            "who_guideline_ug_m3": WHO_GUIDELINE,
            "multiple_of_who_guideline": who_multiple,
            "india_series": {str(int(y)): round(float(v), 1) for y, v in india.sort_index().items()},
        },
        "sensitivity": sensitivity,
        "counter_metric": {
            "label": f"Exposure as a multiple of the WHO guideline, {scored_year}",
            "latest": who_multiple,
            "note": (f"The WHO 2021 annual-mean guideline is {WHO_GUIDELINE:.0f} µg/m³. This question "
                     "scores direction only; a verdict here never means the air is safe.")},
        "narrative": (
            f"Population-weighted PM2.5 exposure was {baseline:.1f} µg/m³ in {baseline_year} and "
            f"{latest:.1f} in {scored_year}, a change of {india_change:+.1f}, so the domestic "
            f"direction test {'passes' if part_a else 'fails'} — exposure has risen, not fallen. "
            f"Against the fixed peer group the median change was {peer_median:+.1f}, so the "
            f"peer-relative test {'passes' if part_b else 'fails'}. The verdict is {verdict}. "
            f"Read the level as well as the direction: at {latest:.1f} µg/m³ the average person is "
            f"breathing air about {who_multiple:.0f} times the WHO guideline of "
            f"{WHO_GUIDELINE:.0f} µg/m³, which is why the counter-metric is mandatory here. This is "
            "a modelled population-weighted estimate — what the average person is exposed to — not "
            "a reading from any monitoring station, and it is not comparable with CPCB station or "
            "city figures. India's own network is unacquired and registered as an open gap rather "
            "than substituted. The figure is national and supports no claim about any city or state."),
        "series_ids": ["wdi.EN.ATM.PM25.MC.M3"], "computed": True, "pending_inputs": [],
    }


def s1() -> dict:
    path = TIDY / "nrega_national.parquet"
    if not path.exists():
        return _insufficient(
            "S1", "schemes", "Has MGNREGA employment provided tracked demand, and funding "
            "tracked employment?", ["nrega"], "Requires the MGNREGA MIS series.")
    data = pd.read_parquet(path).sort_values("fy")
    liabilities = pd.read_parquet(TIDY / "nrega_liabilities.parquet")
    max_unmet = float(data.unmet_demand_pct.max())
    part_a = bool((data.unmet_demand_pct <= 10).all())
    latest = data.iloc[-1]
    first = data.iloc[0]
    trough_metrics = [column for column in
                      ("worked_hh", "avg_days_per_worked_hh", "timely_payments_pct")
                      if int(data.loc[data[column].idxmin(), "fy"]) == int(first.fy)]
    liability_rows = [{
        "fy": int(row.fy), "as_of": row.as_of,
        "pending_total_crore": round(float(row.pending_total_crore), 2),
        "pending_pct_available": round(float(row.pending_pct_available), 2),
        "year_end_comparable": bool(row.year_end_comparable),
    } for row in liabilities.itertuples()]
    return {
        "id": "S1", "pillar": "schemes",
        "question": "Has MGNREGA employment provided tracked demand, and funding tracked employment?",
        "verdict": "Data insufficient", "confidence": None,
        "headline": {"label": "Highest registered demand-to-offer gap, FY2015–FY2025",
                     "value": f"{max_unmet:.1f}%", "unit": "households demanding work"},
        "statistics": {
            "scored_window": [2015, 2025],
            "unmet_demand_pct_by_fy": {int(r.fy): round(float(r.unmet_demand_pct), 2)
                                         for r in data.itertuples()},
            "part_a_pass_all_years_le_10pct": part_a,
            "pending_liability_observations": liability_rows,
            "part_b_pass_latest_3yr_le_first_3yr": None,
            "latest_100_day_completion_share_pct": round(float(latest.completed_100_share_pct), 2),
            "latest_women_persondays_pct": round(float(latest.women_persondays_pct), 2),
            "latest_timely_payment_generation_pct": round(float(latest.timely_payments_pct), 2),
            "successor_regime": {"name": "VB-G RAM G Act, 2025",
                                 "effective": "2026-07-01", "guaranteed_days": 125},
        },
        "counter_metric": {
            "label": "Employed households completing 100 days in FY2025",
            "latest": round(float(latest.completed_100_share_pct), 1),
            "note": "Context only under the registered rubric; it does not change the verdict."},
        "narrative": (
            f"NREGASoft and Parliament records show a maximum registered demand-to-offer gap of "
            f"{max_unmet:.1f}% over FY2015–FY2025, so the rubric's first test (no year above "
            f"10%) passes. This measures recorded demand and offers, not the larger gap between "
            f"offers and households that ultimately worked. ABPS transition and job-card deletion "
            f"may suppress registered demand. The funding test cannot be scored: the official "
            f"liability record located is a dated snapshot mixing FY2025-26 pending material with "
            f"FY2024-25 actuals, rather than a continuous year-end FY2015–FY2025 series. In FY2025, "
            f"{latest.completed_100_share_pct:.1f}% of working households completed 100 days and "
            f"women generated {latest.women_persondays_pct:.1f}% of person-days. The successor "
            f"VB-G RAM G Act took effect on 1 July 2026 and is not merged into this score. "
            f"Read the window's start with care: FY{int(first.fy)} is the lowest year of "
            f"FY{int(first.fy)}–FY{int(latest.fy)} on "
            f"{'all three' if len(trough_metrics) == 3 else f'{len(trough_metrics)} of three'} "
            f"implementation measures — households worked ({first.worked_hh / 1e7:.2f} crore), "
            f"average days per household ({first.avg_days_per_worked_hh:.1f}) and payments "
            f"generated within 15 days ({first.timely_payments_pct:.1f}%) — so gains measured "
            f"from the window's start are measured from its trough. Whether the preceding year "
            f"was higher is not scored here: the MIS chart history carries pre-FY{int(first.fy)} "
            f"values under shifted year labels, and no corroborating official source was "
            f"acquired (acquisition gap nrega_fy2014_baseline)."),
        "series_ids": ["nrega.demand", "nrega.implementation", "nrega.finance",
                       "nrega.payment_timeliness", "nrega.pending_liabilities"],
        "computed": False, "pending_inputs": ["continuous_year_end_pending_liabilities"],
    }


def s2() -> dict:
    pm = pd.read_parquet(TIDY / "pmkisan_state.parquet")
    sas = pd.read_parquet(TIDY / "sas_2019_state.parquet")
    joined = pm.merge(sas, on="state_code", suffixes=("_pm", "_sas"))
    joined["saturation"] = joined.beneficiaries / joined.agricultural_households
    cv = float(joined.saturation.std(ddof=0) / joined.saturation.mean())
    national_beneficiaries, national_sas = 98_842_900, 93_093_500
    national_gap_pct = (national_beneficiaries / national_sas - 1) * 100
    return {
        "id": "S2", "pillar": "schemes",
        "question": "Does PM-KISAN reach its intended base with low leakage?",
        "verdict": "Data insufficient", "confidence": None,
        "headline": {"label": "19th-installment beneficiaries vs SAS 2019 agricultural households",
                     "value": f"{national_beneficiaries/1e7:.2f} vs {national_sas/1e7:.2f} crore",
                     "unit": "national households/beneficiaries"},
        "statistics": {"national_gap_pct": round(national_gap_pct, 2),
                       "state_saturation_cv": round(cv, 3), "matched_states": int(len(joined)),
                       "comparison_is_descriptive_only": True,
                       "state_saturation": {r.state_code: round(float(r.saturation), 3)
                                            for r in joined.itertuples()}},
        "counter_metric": {"label": "State saturation dispersion", "latest": round(cv, 2),
                           "note": "Descriptive only: SAS agricultural households are not PM-KISAN-eligible families."},
        "narrative": (
            f"The 19th PM-KISAN installment reached 9.88 crore beneficiaries, {national_gap_pct:.1f}% "
            "above the SAS 2019 estimate of 9.31 crore agricultural households; the state-level "
            f"ratio has a coefficient of variation of {cv:.2f}. Those are descriptive comparisons, "
            "not reach or leakage estimates. PM-KISAN eligibility is defined around cultivable-"
            "landholding farmer families and categorical exclusions, while SAS agricultural "
            "households are a broader survey population. Amendment 19 therefore changes the finding "
            "to Data insufficient. The 19th-installment table is also a dated state snapshot rather "
            "than the latest national installment. A current, state-level count of eligible families "
            "after exclusions is required before reach or leakage can be scored."),
        "series_ids": ["pmkisan.beneficiaries", "mospi.sas_agricultural_households"],
        "computed": False, "pending_inputs": ["pmkisan_eligible_families_by_state"],
    }


def s3() -> dict:
    data = pd.read_parquet(TIDY / "pmjay_state.parquet")
    vay = pd.read_parquet(TIDY / "pmjay_vay.parquet").iloc[0]
    raw_rho = float(data.cards_lakh.rank().corr(data.admissions_lakh.rank()))
    top5 = float(data.nlargest(5, "admissions_lakh").admissions_lakh.sum() / data.admissions_lakh.sum() * 100)
    return {
        "id": "S3", "pillar": "schemes",
        "question": "Does PM-JAY coverage translate into utilization across states?",
        "verdict": "Data insufficient", "confidence": None,
        "headline": {"label": "States in official cards/admissions table", "value": str(len(data)),
                     "unit": "implementing states/UTs"},
        "statistics": {"raw_cards_admissions_spearman": round(raw_rho, 3),
                       "raw_top5_admission_share_pct": round(top5, 1),
                       "raw_context_not_scored": True,
                       "vay_vandana": {"cards": int(vay.cards), "admissions": int(vay.admissions),
                                       "as_of": vay.as_of}},
        "counter_metric": {"label": "Raw top-five admissions share", "latest": round(top5, 1),
                           "note": "Context only because the official state table combines eligibility pools."},
        "narrative": (
            f"The 31 December 2025 Parliament table covers {len(data)} implementing states and "
            f"shows a raw cards-to-admissions rank correlation of {raw_rho:.2f}; the top five "
            f"states account for {top5:.1f}% of admissions. Neither is scored. The state table "
            "combines the SECC-based pool, state-funded expansions and the universal 70+ tier, "
            "while Amendment 5 requires SECC-only eligible-capita denominators. Vay Vandana is "
            f"kept separately at {vay.cards/1e7:.2f} crore cards and {vay.admissions/1e5:.2f} lakh "
            "admissions as of 28 February 2026. A tier-disaggregated state table and eligible "
            "denominators are required before S3 can be scored."),
        "series_ids": ["pmjay.cards_admissions", "pmjay.vay_vandana"], "computed": False,
        "pending_inputs": ["secc_only_state_cards_admissions", "state_eligible_capita"],
    }


def d1() -> dict:
    claims_path = TIDY / "household_access_claims.parquet"
    if not claims_path.exists():
        return _insufficient(
            "D1", "social", "Are access gains (electricity, LPG, tap water, sanitation) "
            "confirmed by usage data, not just connection counts?", ["nfhs", "scheme_portals"],
            "Requires NFHS household indicators and official scheme coverage claims.")
    claims = pd.read_parquet(claims_path)
    comparable = claims[claims.definitionally_comparable & claims.gap_pp.notna()]
    median_gap = None if comparable.empty else round(float(comparable.gap_pp.median()), 2)
    stats = {
        "required_services": 4,
        "comparable_services": int(len(comparable)),
        "median_gap_available_services_pp": median_gap,
        "services": {
            row.service: {
                "admin_claim_pct": round(float(row.admin_claim_pct), 2),
                "survey_round": int(row.survey_round),
                "survey_value_pct": round(float(row.survey_value_pct), 2),
                "gap_pp": None if pd.isna(row.gap_pp) else round(float(row.gap_pp), 2),
                "definitionally_comparable": bool(row.definitionally_comparable),
                "caveat": row.caveat,
            } for row in claims.itertuples()
        },
    }
    return {
        "id": "D1", "pillar": "social",
        "question": "Are access gains (electricity, LPG, tap water, sanitation) confirmed "
                    "by usage data, not just connection counts?",
        "verdict": "Data insufficient", "confidence": None,
        "headline": {"label": "Definitionally comparable service gaps available",
                     "value": f"{len(comparable)} of 4", "unit": "administrative claim − survey use"},
        "statistics": stats,
        "counter_metric": None,
        "narrative": (
            "The four administrative claims and their closest household-survey measures are shown "
            "side by side, but none is a like-for-like percentage-point gap. Saubhagya counts "
            "connections to willing households; PMUY is connection density while NFHS asks about "
            "primary cooking fuel; JJM counts functional household tap connections while NFHS uses "
            "the broader improved-source definition; and SBM toilet coverage is not the same as "
            "survey-reported improved-facility use. Amendment 19 corrects the earlier comparability "
            "flags. The four-service median is not computed and the question remains Data insufficient."),
        "series_ids": ["nfhs.household_access", "saubhagya.household_electrification",
                       "pmuy.lpg_coverage", "jjm.tap_water_coverage",
                       "sbm.sanitation_coverage"],
        "computed": False, "pending_inputs": ["nfhs_piped_tap_water_indicator"],
    }


def _d2_pace_sentence(per_metric: dict) -> str:
    """Name which available measures sped up and which nearly stopped."""
    faster, slower = [], []
    for metric, stats in per_metric.items():
        prior = stats["nfhs4_to_5_annual_improvement_pp"]
        current = stats["nfhs5_to_6_annual_improvement_pp"]
        if prior is None or current is None:
            continue
        (faster if current >= prior else slower).append(
            f"{metric.replace('_', ' ')} ({current:.2f} against {prior:.2f} percentage "
            "points a year)")
    parts = []
    if faster:
        parts.append(f"{_join(faster)} improved faster than between NFHS-4 and NFHS-5")
    if slower:
        parts.append(f"{_join(slower)} improved more slowly")
    return "; ".join(parts) + "." if parts else ""


def _join(items: list[str]) -> str:
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]


def d2() -> dict:
    path = TIDY / "nfhs_nutrition.parquet"
    if not path.exists():
        return _insufficient(
            "D2", "social", "Did nutrition indicators improve at a pace consistent with the "
            "prior trend?", ["nfhs"], "Requires NFHS-3/4/5/6 nutrition indicators.")
    data = pd.read_parquet(path)
    national = data[(data.state_code == "IN") & (data.sector == "Combined")]
    pivot = national.pivot_table(index="metric", columns="round", values="value_pct")
    metrics = ["stunting", "wasting", "underweight", "child_anaemia", "women_anaemia"]
    per_metric = {}
    current_available = 0
    improved = 0
    kept_pace = 0
    for metric in metrics:
        values = {int(r): round(float(pivot.loc[metric, r]), 2)
                  for r in pivot.columns if metric in pivot.index and pd.notna(pivot.loc[metric, r])}
        prior_rate = ((values[4] - values[5]) / 4) if 4 in values and 5 in values else None
        current_rate = ((values[5] - values[6]) / 4) if 5 in values and 6 in values else None
        if current_rate is not None:
            current_available += 1
            improved += current_rate > 0
            kept_pace += prior_rate is not None and current_rate >= prior_rate
        per_metric[metric] = {
            "values_pct": values,
            "nfhs4_to_5_annual_improvement_pp": None if prior_rate is None else round(prior_rate, 3),
            "nfhs5_to_6_annual_improvement_pp": None if current_rate is None else round(current_rate, 3),
            "improved_nfhs5_to_6": None if current_rate is None else bool(current_rate > 0),
            "kept_or_exceeded_prior_pace": None if current_rate is None or prior_rate is None
                                           else bool(current_rate >= prior_rate),
        }
    return {
        "id": "D2", "pillar": "social",
        "question": "Did nutrition indicators improve at a pace consistent with the prior trend?",
        "verdict": "Data insufficient", "confidence": None,
        "headline": {"label": "NFHS-6 nutrition indicators available for the 5-measure rubric",
                     "value": f"{current_available} of 5", "unit": "national indicators"},
        "statistics": {
            "available_nfhs6_indicators": current_available,
            "improved_available_indicators": int(improved),
            "kept_pace_available_indicators": int(kept_pace),
            "metrics": per_metric,
            "manipur_excluded_nfhs6": True,
        },
        "counter_metric": None,
        "narrative": (
            f"All {current_available} nutrition indicators published in the NFHS-6 fact sheets "
            f"improved nationally from NFHS-5: stunting, wasting and underweight. But they did "
            f"not improve alike, and the registered rule is about pace: {_d2_pace_sentence(per_metric)} "
            f"{kept_pace} of the three therefore matched or exceeded its NFHS-4→5 annual pace. "
            "The registered D2 rule also requires anaemia among children 6–59 months and women "
            "15–49. Neither appears in the NFHS-6 fact sheets, so a five-indicator verdict "
            "cannot be derived in either direction. The available trends are displayed without "
            "substituting another measure; Manipur is absent from all NFHS-6 state comparisons."),
        "series_ids": ["nfhs.nutrition"], "computed": False,
        "pending_inputs": ["nfhs6_child_anaemia", "nfhs6_women_anaemia"],
    }


def _le_by_sex() -> pd.Series:
    """SRS life expectancy at birth, indexed by (sex, window end year)."""
    srs = pd.read_parquet(TIDY / "srs_vitals.parquet")
    rows = srs[(srs.metric == "life_expectancy") & (srs.sex.isin(["male", "female"]))]
    return rows.set_index(["sex", "end_year"]).value.sort_index()


def _d5_components(le: pd.Series, earlier_start: int, boundary: int,
                   later_end: int) -> dict:
    """RUBRICS D5: annualized male, female and gap movements for two periods."""
    def rate(sex, start, end):
        return (float(le.loc[(sex, end)]) - float(le.loc[(sex, start)])) / (end - start)

    def gap(year):
        return float(le.loc[("female", year)]) - float(le.loc[("male", year)])

    components = {}
    for sex in ("male", "female"):
        earlier = rate(sex, earlier_start, boundary)
        later = rate(sex, boundary, later_end)
        components[sex] = {
            "earlier_gain_per_year": round(earlier, 3),
            "later_gain_per_year": round(later, 3),
            "later_years": round(float(le.loc[(sex, later_end)]) - float(le.loc[(sex, boundary)]), 1),
            "earlier_years": round(float(le.loc[(sex, boundary)]) - float(le.loc[(sex, earlier_start)]), 1),
            "kept_or_exceeded_prior_pace": bool(later >= earlier),
            "rose": bool(le.loc[(sex, later_end)] > le.loc[(sex, boundary)]),
        }
    earlier_gap = (gap(boundary) - gap(earlier_start)) / (boundary - earlier_start)
    later_gap = (gap(later_end) - gap(boundary)) / (later_end - boundary)
    components["gap"] = {
        "earlier_widening_per_year": round(earlier_gap, 3),
        "later_widening_per_year": round(later_gap, 3),
        "gap_years_at_boundary": round(gap(boundary), 1),
        "gap_years_latest": round(gap(later_end), 1),
        "no_worse_than_before": bool(later_gap <= earlier_gap),
    }
    return components


def _d5_verdict(components: dict) -> str:
    if not (components["male"]["rose"] and components["female"]["rose"]):
        return "Not supported"
    passed = (components["male"]["kept_or_exceeded_prior_pace"]
              and components["female"]["kept_or_exceeded_prior_pace"]
              and components["gap"]["no_worse_than_before"])
    return "Supported" if passed else "Partially supported"


def d5() -> dict:
    """Distinct from D4, which scores total-persons life expectancy as one of five
    components: a total can rise while one sex stalls, so it cannot answer whether
    a gain was shared.
    """
    le = _le_by_sex()
    years = sorted({year for _sex, year in le.index})
    if not {2004, 2014}.issubset(years):
        return _insufficient(
            "D5", "social", "Are men's and women's life expectancy improving together?",
            ["srs_life_expectancy_by_sex"],
            "Requires SRS life-expectancy windows ending 2004 and 2014 for both sexes.")
    latest = max(years)
    components = _d5_components(le, 2004, 2014, latest)
    verdict = _d5_verdict(components)
    gap_series = {year: round(float(le.loc[("female", year)]) - float(le.loc[("male", year)]), 1)
                  for year in years}
    narrowest_year = min(gap_series, key=gap_series.get)
    later_gaps = {year: value for year, value in gap_series.items() if 2014 <= year <= latest}
    narrowest_later = min(later_gaps, key=later_gaps.get)

    # The last window containing no COVID year, for the registered alternative.
    ex_covid_end = max(year for year in years if year <= 2019)
    alternatives = [
        {"id": "exclude_covid_windows",
         "label": f"End the later period at the {ex_covid_end} window, the last with no COVID year",
         "statistic": None, "verdict": None},
        {"id": "equal_length_periods",
         "label": "Make both periods nine years, starting the earlier one at the 2005 window",
         "statistic": None, "verdict": None},
    ]
    ex_covid = _d5_components(le, 2004, 2014, ex_covid_end)
    alternatives[0]["statistic"] = (
        f"male {ex_covid['male']['later_gain_per_year']:+.3f}/yr, female "
        f"{ex_covid['female']['later_gain_per_year']:+.3f}/yr, gap "
        f"{ex_covid['gap']['later_widening_per_year']:+.3f}/yr")
    alternatives[0]["verdict"] = _d5_verdict(ex_covid)
    equal = _d5_components(le, 2005, 2014, latest)
    alternatives[1]["statistic"] = (
        f"earlier male {equal['male']['earlier_gain_per_year']:+.3f}/yr, female "
        f"{equal['female']['earlier_gain_per_year']:+.3f}/yr")
    alternatives[1]["verdict"] = _d5_verdict(equal)
    sensitivity = _sensitivity(verdict, alternatives)

    male, female, gap = components["male"], components["female"], components["gap"]
    return {
        "id": "D5", "pillar": "social",
        "question": "Are men's and women's life expectancy improving together?",
        "verdict": verdict, "confidence": "Medium",
        "headline": {
            "label": f"Life-expectancy gain per year, 2014→{latest} vs 2004→2014",
            "value": (f"male {male['later_gain_per_year']:.2f} vs {male['earlier_gain_per_year']:.2f}; "
                      f"female {female['later_gain_per_year']:.2f} vs {female['earlier_gain_per_year']:.2f}"),
            "unit": "years of life expectancy per year",
        },
        "statistics": {
            "components": components,
            "gap_years_by_window": gap_series,
            "narrowest_gap_year": narrowest_year,
            "narrowest_gap_years": gap_series[narrowest_year],
            "narrowest_gap_year_after_boundary": narrowest_later,
            "narrowest_gap_years_after_boundary": later_gaps[narrowest_later],
        },
        "sensitivity": sensitivity,
        "counter_metric": {
            "label": f"Female−male life-expectancy gap, {latest} window",
            "latest": gap["gap_years_latest"],
            "note": (f"Years. Against {gap['gap_years_at_boundary']:.1f} in the 2010-14 window and a "
                     f"published minimum of {gap_series[narrowest_year]:.1f} in {narrowest_year}. "
                     "The widest gap in the published series, so the rate test must not be read as "
                     "meaning the gap is narrow."),
        },
        "narrative": (
            f"Life expectancy rose for both sexes after 2014, but more slowly than in the decade "
            f"before it. Men gained {male['later_years']:.1f} years against {male['earlier_years']:.1f} "
            f"before ({male['later_gain_per_year']:.3f} a year against {male['earlier_gain_per_year']:.3f}), "
            f"and women {female['later_years']:.1f} against {female['earlier_years']:.1f} "
            f"({female['later_gain_per_year']:.3f} against {female['earlier_gain_per_year']:.3f}). The "
            f"female−male gap widened {gap['later_widening_per_year']:.3f} years a year against "
            f"{gap['earlier_widening_per_year']:.3f} before, reaching {gap['gap_years_latest']:.1f} years "
            f"— the widest in the published series. Read the path, not just the endpoints: after 2014 "
            f"the gap first narrowed to {later_gaps[narrowest_later]:.1f} years in the {narrowest_later} "
            "window and only then widened, so this is a reversal of an improving trend rather than a "
            "steady divergence. "
            "Ending the later period before the pandemic turns two of the three components the other "
            "way without changing the verdict. Confidence is capped at Medium: SRS is a single "
            "measurement system with no independent second estimate, and its five-year windows spread "
            "any shock across five published observations. The comparison describes what changed; the "
            "gap between the sexes has large non-governmental determinants and no cause is asserted."),
        "series_ids": ["rbi_states.srs_vitals", "orgi.srs_life_expectancy"],
        "computed": True, "pending_inputs": [],
    }


def d6() -> dict:
    """The peer set and the median rule are inherited unchanged from G3 and R1 rather
    than chosen here, which is the mitigation on record.
    """
    PEERS = ("CHN", "IDN", "VNM", "BGD", "BRA", "ZAF")
    LMIC = "XN"  # World Bank lower-middle-income aggregate
    wdi = pd.read_parquet(TIDY / "benchmarks_wdi.parquet")
    spend = wdi[wdi.indicator == "SH.XPD.GHED.GD.ZS"].dropna(subset=["value"])
    series = {iso3: spend[spend.iso3 == iso3].set_index("year").value
              for iso3 in ("IND", LMIC, *PEERS)}
    india = series["IND"]
    earlier_start, boundary = 2004, 2014
    latest = int(india.index.max())
    if not {earlier_start, boundary, latest}.issubset(india.index) or any(
            not {boundary, latest}.issubset(series[p].index) for p in PEERS):
        return _insufficient(
            "D6", "social",
            "Is India putting more public money into health, and is it closing the gap with its peers?",
            ["ghed_peer_endpoints"],
            "Requires 2004, 2014 and latest observations for India and all six fixed peers.")

    def rate(rows, start, end):
        return (float(rows[end]) - float(rows[start])) / (end - start)

    def score(start, end, mean_years=None):
        """Both components under one endpoint treatment, applied symmetrically."""
        def value(rows, year):
            if mean_years is None:
                return float(rows[year])
            window = [y for y in range(year - mean_years + 1, year + 1) if y in rows.index]
            return float(rows.loc[window].mean()) if len(window) == mean_years else None

        india_later = value(india, end) - value(india, boundary)
        india_earlier = value(india, boundary) - value(india, start)
        peer_shifts = {p: value(series[p], end) - value(series[p], boundary) for p in PEERS}
        peer_median = float(pd.Series(list(peer_shifts.values())).median())
        own = bool(india_later / (end - boundary) >= india_earlier / (boundary - start))
        peer = bool(india_later >= peer_median)
        return {
            "india_later_change": round(india_later, 3),
            "india_earlier_change": round(india_earlier, 3),
            "india_later_per_year": round(india_later / (end - boundary), 4),
            "india_earlier_per_year": round(india_earlier / (boundary - start), 4),
            "peer_shifts": {p: round(v, 3) for p, v in peer_shifts.items()},
            "peer_median_change": round(peer_median, 3),
            "faster_than_own_past": own, "met_peer_median": peer,
            "verdict": {2: "Supported", 1: "Partially supported"}.get(int(own) + int(peer),
                                                                      "Not supported"),
        }

    registered = score(earlier_start, latest)
    verdict = registered["verdict"]
    smoothed = score(earlier_start + 2, latest, mean_years=3)
    equal = score(boundary - (latest - boundary), latest)
    sensitivity = _sensitivity(verdict, [
        {"id": "three_year_average_endpoints",
         "label": f"Use {boundary - 2}-{boundary} and {latest - 2}-{latest} three-year means "
                  "for India and every peer",
         "statistic": f"India {smoothed['india_later_change']:+.3f} vs peer median "
                      f"{smoothed['peer_median_change']:+.3f} points of GDP",
         "verdict": smoothed["verdict"]},
        {"id": "equal_length_periods",
         "label": f"Make both periods {latest - boundary} years by starting the earlier one "
                  f"at {boundary - (latest - boundary)}",
         "statistic": f"India's earlier pace becomes {equal['india_earlier_per_year']:+.4f} "
                      "points of GDP a year",
         "verdict": equal["verdict"]},
    ])

    level = float(india[latest])
    peer_levels = {p: round(float(series[p][latest]), 3) for p in PEERS}
    peer_median_level = float(pd.Series(list(peer_levels.values())).median())
    lmic_level = float(series[LMIC][latest]) if latest in series[LMIC].index else None
    ranked = sorted([("IND", level), *peer_levels.items()], key=lambda row: row[1])
    india_rank = [iso for iso, _ in ranked].index("IND") + 1

    return {
        "id": "D6", "pillar": "social",
        "question": "Is India putting more public money into health, and is it closing the gap with its peers?",
        "verdict": verdict, "confidence": "Medium",
        "headline": {
            "label": f"Government health spending, change {boundary}→{latest} vs {earlier_start}→{boundary}",
            "value": (f"{registered['india_later_change']:+.2f} vs "
                      f"{registered['india_earlier_change']:+.2f} points of GDP "
                      f"(peer median {registered['peer_median_change']:+.2f})"),
            "unit": "% of GDP",
        },
        "statistics": {
            "components": registered,
            "latest_year": latest,
            "india_level_pct_gdp": round(level, 3),
            "peer_levels_pct_gdp": peer_levels,
            "peer_median_level_pct_gdp": round(peer_median_level, 3),
            "lower_middle_income_level_pct_gdp": None if lmic_level is None else round(lmic_level, 3),
            "india_rank_of_seven_lowest_first": india_rank,
        },
        "sensitivity": sensitivity,
        "counter_metric": {
            "label": f"India's government health spending, {latest}",
            "latest": round(level, 2),
            "note": (f"% of GDP — the {_ordinal(india_rank)}-lowest of the seven countries compared, "
                     f"against a fixed-peer median of {peer_median_level:.2f}%"
                     + (f" and a lower-middle-income average of {lmic_level:.2f}%, which India sits "
                        "below" if lmic_level is not None and level < lmic_level else "")
                     + ". The rise is real; the level is not high."),
        },
        "narrative": (
            f"India's government health spending rose from {float(india[boundary]):.2f}% of GDP in "
            f"{boundary} to {level:.2f}% in {latest}, a gain of "
            f"{registered['india_later_change']:+.2f} points against "
            f"{registered['india_earlier_change']:+.2f} over the preceding decade — so it is rising "
            f"markedly faster than it did before 2014, and the first registered component passes. The "
            f"second does not: the six fixed peers moved by a median of "
            f"{registered['peer_median_change']:+.2f} points over the same years, so India increased "
            f"spending faster than its own past but not faster than the typical peer. The registered "
            f"counter-metric is the level, and it is the harder fact: at {level:.2f}% of GDP India is "
            f"the {_ordinal(india_rank)}-lowest of the seven, against a peer median of "
            f"{peer_median_level:.2f}%. Confidence is capped at Medium — one source class, and this "
            "measures money committed, not care delivered or health produced. A share of GDP also "
            "moves with the denominator: India's grew quickly, so a flat share would already imply "
            "rising real spending, while the 2020-21 step up partly reflects GDP contracting, for "
            "every country here alike."),
        "series_ids": ["wdi.SH.XPD.GHED.GD.ZS"],
        "computed": True, "pending_inputs": [],
    }


def d7() -> dict:
    """Scored at the all-India level by registered restriction, not by preference."""
    SLUG = "households with any usual member covered under a health insurance financing scheme"
    path = TIDY / "nfhs_indicators.parquet"
    if not path.exists():
        return _insufficient(
            "D7", "social",
            "Has household health-insurance coverage widened, and did it reach rural households?",
            ["nfhs_insurance_coverage"],
            "Requires the widened NFHS indicator table (expansion plan phase 1).")
    rows = pd.read_parquet(path)
    national = rows[(rows.indicator_slug == SLUG) & (rows.state_code == "IN")]
    coverage = national.set_index(["round", "sector"]).value
    needed = [(4, "Combined"), (6, "Combined"), (4, "Rural"), (6, "Rural"),
              (4, "Urban"), (6, "Urban")]
    if any(key not in coverage.index for key in needed):
        return _insufficient(
            "D7", "social",
            "Has household health-insurance coverage widened, and did it reach rural households?",
            ["nfhs_insurance_coverage"],
            "Requires NFHS-4 and NFHS-6 national coverage for both sectors.")

    def value(round_no, sector):
        return round(float(coverage.loc[(round_no, sector)]), 2)

    def mid(sector):
        key = (5, sector)
        return value(5, sector) if key in coverage.index else None

    base, latest = value(4, "Combined"), value(6, "Combined")
    rural_base, rural_latest = value(4, "Rural"), value(6, "Rural")
    urban_base, urban_latest = value(4, "Urban"), value(6, "Urban")
    rural_gain, urban_gain = rural_latest - rural_base, urban_latest - urban_base

    def verdict_for(reach: bool) -> str:
        return {2: "Supported", 1: "Partially supported"}.get(
            int(bool(latest > base)) + int(reach), "Not supported")

    verdict = verdict_for(rural_gain >= urban_gain)
    rural_ratio, urban_ratio = rural_latest / rural_base, urban_latest / urban_base
    sensitivity = _sensitivity(verdict, [{
        "id": "relative_rather_than_percentage_point_gain",
        "label": "Score the rural-reach component as a ratio rather than a difference",
        "statistic": f"rural ×{rural_ratio:.2f} against urban ×{urban_ratio:.2f}",
        "verdict": verdict_for(rural_ratio >= urban_ratio),
    }])

    # Registered counter-metric: a different source over different years, shown beside
    # the finding and never subtracted from it.
    oop = pd.read_parquet(TIDY / "context_counters.parquet")
    oop = oop[oop.metric == "out_of_pocket_share_the"].sort_values("period")
    oop_latest = oop.iloc[-1]
    oop_base = oop.iloc[0]
    # Only the movement between the two held observations may be described.
    oop_prev = oop.iloc[-2]
    oop_rose = bool(oop_latest.value > oop_prev.value)

    # The state divergence the rule exists to avoid, published as a statistic.
    combined = rows[(rows.indicator_slug == SLUG) & (rows.sector == "Combined")]
    five = combined[combined["round"] == 5].set_index("state_code").value
    six = combined[combined["round"] == 6].set_index("state_code")
    diffs = {code: round(float(row.nfhs5_reprinted) - float(five[code]), 2)
             for code, row in six.iterrows()
             if pd.notna(row.nfhs5_reprinted) and code in five.index}
    worst = max(diffs, key=lambda code: abs(diffs[code]))

    return {
        "id": "D7", "pillar": "social",
        "question": "Has household health-insurance coverage widened, and did it reach rural households?",
        "verdict": verdict, "confidence": "Medium",
        "headline": {
            "label": "Households with any member covered by a health insurance or financing scheme, NFHS-4 → NFHS-6",
            "value": f"{base:.1f}% → {latest:.1f}%",
            "unit": "% of households",
        },
        "statistics": {
            # NFHS-5 is carried for display only.
            "national_pct": {"nfhs4": base, "nfhs5": mid("Combined"), "nfhs6": latest,
                             "gain_pp": round(latest - base, 2)},
            "rural_pct": {"nfhs4": rural_base, "nfhs5": mid("Rural"), "nfhs6": rural_latest,
                          "gain_pp": round(rural_gain, 2), "ratio": round(rural_ratio, 3)},
            "urban_pct": {"nfhs4": urban_base, "nfhs5": mid("Urban"), "nfhs6": urban_latest,
                          "gain_pp": round(urban_gain, 2), "ratio": round(urban_ratio, 3)},
            "rural_gain_at_least_urban": bool(rural_gain >= urban_gain),
            "nfhs5_source_divergence_pp": {
                "national": diffs.get("IN"),
                "largest_state_gap": diffs[worst],
                "largest_state": str(six.loc[worst, "state"]),
                "states_compared": len(diffs),
            },
            "state_comparison_published": False,
        },
        "sensitivity": sensitivity,
        "counter_metric": {
            "label": f"Out-of-pocket share of total health expenditure, {oop_latest.period}",
            "latest": float(oop_latest.value),
            "note": (f"% of total health spending, against {float(oop_base.value):.1f}% in "
                     f"{oop_base.period} (National Health Accounts). Across the decade the fall "
                     "is large, but the latest movement is "
                     + (f"the other way — up from {float(oop_prev.value):.1f}% in "
                        f"{oop_prev.period}. "
                        if oop_rose else
                        f"also downward, from {float(oop_prev.value):.1f}% in "
                        f"{oop_prev.period}. ")
                     + "The level is the constraint either way: households still finance more "
                     "than two-fifths of all health spending directly, so wider insurance cover "
                     "is not the same as financial protection. A different source over different "
                     "years, shown beside this finding and never subtracted from it."),
        },
        "narrative": (
            f"The share of households reporting that any usual member is covered by a health "
            f"insurance or financing scheme rose from {base:.1f}% at NFHS-4 (2015-16) to "
            f"{latest:.1f}% at NFHS-6 (2023-24), a gain of {latest - base:.1f} points, and the "
            f"rise was not carried by towns: rural coverage went from {rural_base:.1f}% to "
            f"{rural_latest:.1f}% (+{rural_gain:.1f} points) against urban {urban_base:.1f}% to "
            f"{urban_latest:.1f}% (+{urban_gain:.1f}). Both registered components pass. Read it "
            "narrowly. This is self-reported coverage by any scheme, public or private — not use, "
            "not adequacy and not financial protection, and the registered counter-metric is the "
            f"reason: out-of-pocket spending was still {float(oop_latest.value):.1f}% of total "
            f"health expenditure in {oop_latest.period}"
            + (f", up from {float(oop_prev.value):.1f}% the year before, even as the "
               f"decade-long fall from {float(oop_base.value):.1f}% stands. "
               if oop_rose else ". ")
            + "'Any usual member covered' is measured "
            "per household, so it is an upper bound on the share of individuals covered, and the "
            "question does not speak to PM-JAY's eligibility-matched reach, which S1 to S3 "
            "handle. The result is national by registered restriction: the two official sources "
            f"for NFHS-5 differ by up to {abs(diffs[worst]):.1f} points at state level while "
            "agreeing to 0.01 nationally, so no state comparison is published here. NFHS-6 "
            "excludes Manipur."),
        "series_ids": ["nfhs.key_indicators", "mohfw.health_accounts"],
        "computed": True, "pending_inputs": [],
    }


def d8() -> dict:
    """Openly post-exposure. The rule scores the publisher's all-household non-use
    share.
    """
    path = TIDY / "nfhs_government_facility_use.parquet"
    question = "Did household reliance on government health facilities increase?"
    if not path.exists():
        return _insufficient(
            "D8", "social", question, ["nfhs_government_facility_use"],
            "Requires the national NFHS-3/4/5 final-report facility-use tables.")
    rows = pd.read_parquet(path)
    values = rows.set_index(["metric", "round"]).value_pct
    required = {(metric, round_no) for metric in (
        "households_not_generally_using", "no_nearby_facility",
        "facility_timing_not_convenient", "health_personnel_often_absent",
        "waiting_time_too_long", "poor_quality_of_care")
                for round_no in (3, 4, 5)}
    if not required.issubset(values.index):
        return _insufficient(
            "D8", "social", question, ["nfhs_government_facility_use"],
            "Requires all six national measures in NFHS-3, NFHS-4 and NFHS-5.")

    def value(metric: str, round_no: int) -> float:
        return round(float(values.loc[(metric, round_no)]), 1)

    def verdict_for(change_pp: float, band_pp: float) -> str:
        if change_pp < -band_pp:
            return "Supported"
        if change_pp > band_pp:
            return "Not supported"
        return "Broadly unchanged"

    base = value("households_not_generally_using", 3)
    middle = value("households_not_generally_using", 4)
    latest = value("households_not_generally_using", 5)
    change = round(latest - base, 1)
    verdict = verdict_for(change, 5.0)
    recent_change = round(latest - middle, 1)
    sensitivity = _sensitivity(verdict, [
        {
            "id": "two_point_materiality_band",
            "label": "Use a 2-point rather than 5-point materiality band",
            "statistic": f"non-use changed {change:+.1f} percentage points",
            "verdict": verdict_for(change, 2.0),
        },
        {
            "id": "ten_point_materiality_band",
            "label": "Use a 10-point rather than 5-point materiality band",
            "statistic": f"non-use changed {change:+.1f} percentage points",
            "verdict": verdict_for(change, 10.0),
        },
        {
            "id": "nfhs4_available_baseline",
            "label": "Use NFHS-4 (2015-16) rather than NFHS-3 as the available baseline",
            "statistic": f"non-use changed {recent_change:+.1f} percentage points",
            "verdict": verdict_for(recent_change, 5.0),
        },
    ])

    reason_labels = {
        "no_nearby_facility": "No nearby facility",
        "facility_timing_not_convenient": "Facility timing not convenient",
        "health_personnel_often_absent": "Health personnel often absent",
        "waiting_time_too_long": "Waiting time too long",
        "poor_quality_of_care": "Poor quality of care",
    }
    diagnostics = {
        metric: {
            "label": label,
            "nfhs3": value(metric, 3),
            "nfhs4": value(metric, 4),
            "nfhs5": value(metric, 5),
        }
        for metric, label in reason_labels.items()
    }
    waiting = diagnostics["waiting_time_too_long"]
    quality = diagnostics["poor_quality_of_care"]
    nearby = diagnostics["no_nearby_facility"]
    timing = diagnostics["facility_timing_not_convenient"]
    absent = diagnostics["health_personnel_often_absent"]

    return {
        "id": "D8", "pillar": "social", "question": question,
        "verdict": verdict, "confidence": "Medium",
        "headline": {
            "label": "Households not generally using a government health facility, NFHS-3 → NFHS-5",
            "value": f"{base:.1f}% → {latest:.1f}%",
            "unit": "% of households; lower indicates greater reliance",
        },
        "statistics": {
            "non_use_pct": {"nfhs3": base, "nfhs4": middle, "nfhs5": latest,
                            "change_pp": change},
            "reported_reasons_among_non_users_pct": diagnostics,
            "reason_denominator": "households_not_generally_using_government_facility",
            "reasons_are_multiple_response": True,
            "latest_available_round": "NFHS-5 (2019-21)",
            "state_comparison_published": False,
        },
        "sensitivity": sensitivity,
        "counter_metric": {
            "label": "Non-user households reporting that waiting time is too long, NFHS-5",
            "latest": waiting["nfhs5"],
            "note": (f"% among households whose members do not generally use a government "
                     f"facility, against {waiting['nfhs3']:.1f}% in NFHS-3. This is a "
                     "conditional, multiple-response perception measure, not observed elapsed "
                     "waiting time and not a share of all households."),
        },
        "narrative": (
            f"Household reliance on government health facilities increased on the survey's "
            f"own general-use measure: the share not generally using one fell from {base:.1f}% "
            f"in NFHS-3 (2005-06) to {middle:.1f}% in NFHS-4 (2015-16) and {latest:.1f}% "
            f"in NFHS-5 (2019-21), a {abs(change):.1f}-point fall. That clears the registered "
            "5-point materiality band and remains Supported under the 2-point and 10-point "
            "bands and an NFHS-4 baseline. The reasons show why this is not a finding that "
            f"clinical quality improved. Among the shrinking group of non-user households, "
            f"poor quality was reported by {quality['nfhs3']:.1f}% then {quality['nfhs5']:.1f}%, "
            f"and no nearby facility by {nearby['nfhs3']:.1f}% then {nearby['nfhs5']:.1f}%; but "
            f"waiting time rose from {waiting['nfhs3']:.1f}% to {waiting['nfhs5']:.1f}%, "
            f"inconvenient timing from {timing['nfhs3']:.1f}% to {timing['nfhs5']:.1f}% and "
            f"personnel absence from {absent['nfhs3']:.1f}% to {absent['nfhs5']:.1f}%. Reasons "
            "are conditional and multiple-response, so they neither sum to 100 nor decompose "
            "all households. Confidence is Medium: one survey system, self-reported general "
            "behaviour and perceptions, a changing non-user denominator, and no published "
            "NFHS-6 endpoint. Provider choice also reflects private supply, household resources "
            "and expectations; no government or programme is credited with the change."),
        "series_ids": ["nfhs.government_facility_use"],
        "computed": True, "pending_inputs": [],
    }


def _ordinal(n: int) -> str:
    return {1: "lowest", 2: "second", 3: "third", 4: "fourth",
            5: "fifth", 6: "sixth", 7: "highest"}.get(n, str(n))


def _udise_latest() -> dict:
    data = pd.read_parquet(TIDY / "education_outcomes.parquet")
    return {r.metric: float(r.value) for r in data[data.source == "UDISE+"].itertuples()}


def d3a() -> dict:
    """Blocked on the same missing FY2015 UDISE+ baseline (gap udise_baseline)."""
    latest = _udise_latest()
    return {
        "id": "D3a", "pillar": "social",
        "question": "Are children reaching and staying in school?",
        "verdict": "Data insufficient", "confidence": None,
        "headline": {"label": "Higher-secondary GER, 2023-24",
                     "value": f"{latest['higher_secondary_ger']:.1f}%", "unit": "eligible-age children"},
        "statistics": {"higher_secondary_ger_2023_24": latest["higher_secondary_ger"],
                       "baseline_available": False},
        "counter_metric": None,
        "narrative": (
            f"UDISE+ reports a higher-secondary gross enrolment ratio of "
            f"{latest['higher_secondary_ger']:.1f}% in 2023-24. Gross enrolment counts students "
            "regardless of age against the official-age population, so it cannot be inverted into "
            "the share of higher-secondary-age children who are not enrolled. The registered "
            "test is direction from a comparable FY2015 baseline, and that baseline was not "
            "acquired (acquisition gap udise_baseline), so the level is reported without a "
            "direction and the question stays Data insufficient."),
        "series_ids": ["udise.school_education"], "computed": False,
        "pending_inputs": ["udise_fy2015_comparable_baseline"],
    }


def d3b() -> dict:
    """Scored as one composite of three indicators, as originally registered."""
    schools = pd.read_parquet(TIDY / "udise_national.parquet")
    period = schools.period.max()
    latest = schools[schools.period == period].set_index("metric").value
    indicators = {key: float(latest[key]) for key in
                  ("schools_electricity", "schools_girls_toilet", "schools_internet")}
    return {
        "id": "D3b", "pillar": "social",
        "question": "Do schools have the facilities to teach in?",
        "verdict": "Data insufficient", "confidence": None,
        "headline": {"label": f"Schools with internet access, {period}",
                     "value": f"{latest['schools_internet']:.1f}%", "unit": "schools"},
        "statistics": {"period": period, "facilities": indicators, "baseline_available": False,
                       "scored_as": "one composite of three indicators"},
        "counter_metric": None,
        "narrative": (
            f"UDISE+ reports electricity in {latest['schools_electricity']:.1f}% of "
            f"schools, a girls' toilet in {latest['schools_girls_toilet']:.1f}% and "
            f"internet access in {latest['schools_internet']:.1f}% in {period} — near-universal "
            "on the first two, but about two-thirds on connectivity. The registered test is the "
            "direction of the three-indicator composite from a comparable FY2015 baseline, which "
            "was not acquired (acquisition gap udise_baseline), so these are levels without a "
            "direction and the question stays Data insufficient."),
        "series_ids": ["udise.national_trends"], "computed": False,
        "pending_inputs": ["udise_fy2015_comparable_baseline"],
    }


def d3c() -> dict:
    """Thresholds are D3's originals: both non-declining = Supported, one =
    Partially.
    """
    data = pd.read_parquet(TIDY / "education_outcomes.parquet")
    aser = data[data.source == "ASER"]
    trends = {}
    for metric in ("std5_read_std2", "std5_division"):
        rows = aser[aser.metric == metric].sort_values("period")
        first, latest_row = rows.iloc[0], rows.iloc[-1]
        trough = rows.loc[rows.value.idxmin()]
        trends[metric] = {
            "baseline_period": str(first.period), "first": float(first.value),
            "latest_period": str(latest_row.period), "latest": float(latest_row.value),
            "change_pp": round(float(latest_row.value - first.value), 1),
            "trough_period": str(trough.period), "trough": float(trough.value),
            "nondeclining": bool(latest_row.value >= first.value),
        }
    nondeclining = sum(row["nondeclining"] for row in trends.values())
    verdict = {2: "Supported", 1: "Partially supported"}.get(nondeclining, "Not supported")
    reading = trends["std5_read_std2"]
    division = trends["std5_division"]
    sensitivity = _sensitivity(verdict, [], empty_reason=(
        "The rule tests non-decline between the ASER 2014 baseline and the latest round. "
        "Choosing any other round would be selecting a comparison point against the data "
        "rather than varying a registered treatment; the 2022 trough is already the "
        "published counter-metric."))
    return {
        "id": "D3c", "pillar": "social",
        "question": "Are rural learning outcomes improving?",
        "verdict": verdict, "confidence": "Medium",
        "headline": {"label": f"ASER Std-V outcomes at/above {reading['baseline_period']}",
                     "value": f"{nondeclining} of 2", "unit": "rural learning measures"},
        "statistics": {"aser": trends, "nondeclining_components": nondeclining},
        "sensitivity": sensitivity,
        "counter_metric": {
            "label": f"Std-V reading change, {reading['baseline_period']}–{reading['latest_period']}",
            "latest": reading["change_pp"],
            "note": (f"Percentage points. The rule asks only for non-declining, so it returns "
                     f"{verdict} on this margin; reading also fell to {reading['trough']:.1f}% in "
                     f"{reading['trough_period']} before recovering.")},
        "narrative": (
            f"ASER's all-rural Std-V reading measure is {reading['latest']:.1f}% in "
            f"{reading['latest_period']} against {reading['first']:.1f}% in "
            f"{reading['baseline_period']}, and division is {division['latest']:.1f}% against "
            f"{division['first']:.1f}%. Both are non-declining, which is what the registered rule "
            f"tests, so the verdict is {verdict}. Read it narrowly: reading gained "
            f"{reading['change_pp']:.1f} percentage points across a decade and fell to "
            f"{reading['trough']:.1f}% in {reading['trough_period']} before recovering, so this is "
            "a finding about the absence of decline, not about substantial improvement. Roughly "
            "half of rural Std-V children still cannot read a Std-II text. ASER covers rural "
            "children only, and NAS rounds are not comparable across years, so neither is "
            "substituted for the other."),
        "series_ids": ["aser.rural_learning"], "computed": True, "pending_inputs": [],
    }


def d4() -> dict:
    """SRS calendar years and NFHS fieldwork windows are never joined."""
    srs = pd.read_parquet(TIDY / "srs_vitals.parquet")
    nfhs = pd.read_parquet(TIDY / "nfhs_health.parquet")
    combined = nfhs[nfhs.sector == "Combined"].set_index(["metric", "round"]).value

    def annual(metric):
        rows = srs[(srs.metric == metric) & (srs.sex == "total")].set_index("end_year").value
        return rows.sort_index()

    imr = annual("infant_mortality_rate")
    imr_latest_year = int(imr.index.max())
    mmr = srs[srs.metric == "maternal_mortality_ratio"].sort_values("end_year")
    mmr_latest = mmr.iloc[-1]
    le = srs[(srs.metric == "life_expectancy") & (srs.sex == "total")].sort_values("end_year")
    le_base = le[le.period == "2010-14"].iloc[0]
    le_latest = le.iloc[-1]
    tfr = annual("total_fertility_rate")

    def nfhs_pair(metric):
        latest_round = int(max(r for m, r in combined.index if m == metric))
        return latest_round, float(combined.loc[(metric, 4)]), float(combined.loc[(metric, latest_round)])

    inst_round, inst_base, inst_latest = nfhs_pair("institutional_births")
    vacc_round, vacc_base, vacc_latest = nfhs_pair("full_vaccination")

    components = {
        "srs_infant_mortality": {
            "baseline": {"period": "2014", "value": float(imr.loc[2014])},
            "latest": {"period": str(imr_latest_year), "value": float(imr.loc[imr_latest_year])},
            "improved": bool(imr.loc[imr_latest_year] < imr.loc[2014]),
            "unit": "per 1,000 live births",
        },
        "srs_maternal_mortality": {
            "baseline": {"period": "2014-16", "value": float(
                mmr[mmr.period == "2014-16"].iloc[0].value)},
            "latest": {"period": mmr_latest.period, "value": float(mmr_latest.value)},
            "improved": bool(mmr_latest.value < mmr[mmr.period == "2014-16"].iloc[0].value),
            "unit": "per 100,000 live births",
        },
        "srs_life_expectancy": {
            "baseline": {"period": "2010-14", "value": float(le_base.value)},
            "latest": {"period": le_latest.period, "value": float(le_latest.value)},
            "improved": bool(le_latest.value > le_base.value),
            "unit": "years",
        },
        "nfhs_institutional_births": {
            "baseline": {"period": "NFHS-4 (2015-16)", "value": inst_base},
            "latest": {"period": f"NFHS-{inst_round}", "value": inst_latest},
            "improved": bool(inst_latest > inst_base),
            "unit": "% births",
        },
        "nfhs_full_vaccination": {
            "baseline": {"period": "NFHS-4 (2015-16)", "value": vacc_base},
            "latest": {"period": f"NFHS-{vacc_round}", "value": vacc_latest},
            "improved": bool(vacc_latest > vacc_base),
            "unit": "% children 12-23 months",
        },
    }
    improved = sum(c["improved"] for c in components.values())
    verdict = ("Supported" if improved >= 4
               else "Partially supported" if improved == 3 else "Not supported")

    pace_prior = (float(imr.loc[2005]) - float(imr.loc[2014])) / 9
    pace_current = (float(imr.loc[2014]) - float(imr.loc[imr_latest_year])) / (imr_latest_year - 2014)
    u5mr = {int(r): round(float(combined.loc[("under_five_mortality", r)]), 2)
            for m, r in combined.index if m == "under_five_mortality"}
    srs_child = {}
    for metric in ("under_five_mortality_rate", "neonatal_mortality_rate"):
        values = annual(metric)
        assert {2014, 2024}.issubset(values.index), f"{metric}: primary SRS endpoints"
        srs_child[metric] = {str(year): float(values.loc[year]) for year in (2014, 2024)}

    sensitivity = _sensitivity(verdict, [], empty_reason=(
        "Excluding the two provisional NFHS-6 components is a genuine question, but the "
        "threshold is defined over exactly five registered components. Dropping them "
        "leaves three and no registered threshold for a three-component set, and "
        "inventing one is prohibited. The set is empty because the rule cannot express "
        "the alternative, not because none exists."))
    return {
        "id": "D4", "pillar": "social",
        "question": "Are mortality and primary-health outcomes improving?",
        "verdict": verdict, "confidence": "High",
        "headline": {"label": "Health components improved since the FY2014-era baseline",
                     "value": f"{improved} of 5", "unit": "registered components"},
        "statistics": {
            "components": components,
            "imr_decline_per_year_2005_2014": round(pace_prior, 2),
            "imr_decline_per_year_2014_latest": round(pace_current, 2),
            "context_not_scored": {
                "srs_total_fertility_rate": {"2014": float(tfr.loc[2014]),
                                             str(int(tfr.index.max())): float(tfr.loc[tfr.index.max()])},
                "srs_under_five_mortality": srs_child["under_five_mortality_rate"],
                "srs_neonatal_mortality": srs_child["neonatal_mortality_rate"],
                "nfhs_under_five_mortality": u5mr,
            },
        },
        "sensitivity": sensitivity,
        "counter_metric": {
            "label": f"IMR decline per year, 2014→{imr_latest_year} vs 2005→2014",
            "latest": round(pace_current, 2),
            "note": (f"Slower than the {pace_prior:.2f}-point annual decline of 2005–2014: "
                     "improvement continued but did not accelerate."),
        },
        "narrative": (
            f"{improved} of the five registered components improved against their FY2014-era baselines. "
            f"SRS infant mortality moved from {imr.loc[2014]:.0f} to {imr.loc[imr_latest_year]:.0f} per 1,000 live "
            f"births ({imr_latest_year}), maternal mortality from "
            f"{components['srs_maternal_mortality']['baseline']['value']:.0f} (2014-16) to "
            f"{mmr_latest.value:.0f} per 100,000 ({mmr_latest.period}), and life expectancy rose from "
            f"{le_base.value:.1f} (2010-14) to {le_latest.value:.1f} years ({le_latest.period}). On the "
            f"survey side, institutional births rose from {inst_base:.1f}% to {inst_latest:.1f}% and full "
            f"child vaccination from {vacc_base:.1f}% to {vacc_latest:.1f}% (NFHS-4→6; NFHS-6 provisional). "
            f"The registered counter-metric cuts the other way: IMR fell {pace_current:.2f} points a year "
            f"after 2014 against {pace_prior:.2f} before it, so the improvement is continuing, not "
            "accelerating. Confidence is High because the SRS and NFHS are independent measurement "
            "systems and both contribute scored components; SRS windows overlapping 2020-21 include "
            "COVID mortality and are shown with their native period labels."),
        "series_ids": ["rbi_states.srs_vitals", "orgi.srs_primary_vitals",
                       "orgi.srs_life_expectancy",
                       "nfhs.health_outcomes", "mohfw.immunization"],
        "computed": True, "pending_inputs": [],
    }


def g1() -> dict:
    data = pd.read_parquet(TIDY / "institutional_capacity.parquet")
    def endpoints(metric):
        rows = data[(data.metric == metric) & data.comparable].sort_values("period")
        return float(rows.iloc[0].value), float(rows.iloc[-1].value)
    judge_first, judge_latest = endpoints("judge_vacancy_rate")
    cic_first, cic_latest = endpoints("cic_pending")
    judge_improved, cic_improved = judge_latest < judge_first, cic_latest < cic_first
    wins = int(judge_improved) + int(cic_improved)
    # Two confirmed improvements are sufficient for the registered >=2-of-3 rule
    # regardless of the unresolved police direction.
    verdict = "Supported" if wins >= 2 else "Partially supported" if wins == 1 else "Data insufficient"
    sensitivity = _sensitivity(verdict, [], empty_reason=(
        "The rule scores the two indicators that have a comparable pair. The third, "
        "civil police vacancy, is a registered missing input published as such, and a "
        "missing input is not an alternative treatment."))
    return {
        "id": "G1", "pillar": "governance",
        "question": "Have institutional-capacity indicators (judicial/police vacancies, CIC pendency) improved?",
        "verdict": verdict, "confidence": "Medium",
        "headline": {"label": "Capacity indicators confirmed improving", "value": f"{wins} of 3",
                     "unit": "registered indicators"},
        "statistics": {"judge_vacancy_rate_pct": {"2014": round(judge_first, 1), "2024": round(judge_latest, 1),
                                                    "improved": judge_improved},
                       "cic_pending": {"2015": int(cic_first), "2026": int(cic_latest),
                                       "improved": cic_improved},
                       "police_vacancy_direction": None,
                       "police_gap": "latest comparable civil-police table not acquired"},
        "sensitivity": sensitivity,
        "counter_metric": {"label": "Latest comparable police-vacancy direction", "latest": None,
                           "note": "The acquired 2014 total-police table is not compared with a civil-only latest figure."},
        "narrative": (
            f"The combined High Court and district-judiciary vacancy rate fell from {judge_first:.1f}% "
            f"in 2014 to {judge_latest:.1f}% in 2024, while CIC appeals and complaints pending fell "
            f"from {int(cic_first):,} to {int(cic_latest):,}. Those are two confirmed improvements, "
            "which is enough for the registered ≥2-of-3 Supported rule even without assuming the "
            "police result. The BPRD host was unreachable and the acquired 2014 MHA table covers "
            "total police rather than the rubric's civil-police definition, so it is not joined to "
            "a differently defined latest figure. Confidence remains Medium because each component "
            "comes from a single administrative source."),
        "series_ids": ["justice.institutional_capacity"], "computed": True,
        "pending_inputs": ["latest_comparable_civil_police_vacancy"],
    }


def g2() -> dict:
    data = pd.read_parquet(TIDY / "parliament_scrutiny.parquet")
    referrals = data[data.metric == "committee_referral_pct"].set_index("lok_sabha").value
    return {
        "id": "G2", "pillar": "governance",
        "question": "Has parliamentary scrutiny been maintained?",
        "verdict": "Data insufficient", "confidence": None,
        "headline": {"label": "Bills referred to committees, 17th Lok Sabha", "value": "16%",
                     "unit": "introduced bills"},
        "statistics": {"committee_referral_pct": {str(int(k)): float(v) for k, v in referrals.items()},
                       "seventeenth_sitting_days": 274, "eighteenth_term_complete": False,
                       "sitting_days_comparison_complete": False, "ordinance_comparison_complete": False},
        "counter_metric": None,
        "narrative": (
            "PRS's term compilation records 274 sittings in the 17th Lok Sabha and committee "
            "referrals of 16%, down from 71% in the 15th and 27% in the 16th. The registered "
            "verdict, however, compares both the 17th and 18th terms with the 15th/16th averages "
            "across sitting days, committee referrals and ordinances per year. The 18th Lok Sabha "
            "is still in progress, and complete comparable ordinance and official cross-check "
            "tables were not acquired. G2 therefore remains Data insufficient rather than treating "
            "a partial term as a full-term observation."),
        "series_ids": ["prs.parliament_scrutiny"], "computed": False,
        "pending_inputs": ["complete_18th_lok_sabha", "ordinances_by_term", "official_term_crosscheck"],
    }


def g3() -> dict:
    wdi = pd.read_parquet(TIDY / "benchmarks_wdi.parquet")
    wgi = wdi[wdi.indicator.str.startswith("GOV_WGI")]
    earlier_years = list(range(2005, 2015))
    later_years = list(range(2015, 2025))
    latest = later_years[-1]
    countries = ["IND", *PEERS]
    indicator_names = {
        "GOV_WGI_CC.SC": "Control of Corruption",
        "GOV_WGI_GE.SC": "Government Effectiveness",
        "GOV_WGI_PV.SC": "Political Stability",
        "GOV_WGI_RL.SC": "Rule of Law",
        "GOV_WGI_RQ.SC": "Regulatory Quality",
        "GOV_WGI_VA.SC": "Voice and Accountability",
    }
    per_ind = {}
    decade_wins = 0
    decade_wins_ex_covid = 0
    anchor_point_wins = 0
    anchor_robust_wins = 0
    lagging_dimensions = []
    for ind in sorted(wgi.indicator.unique()):
        rows = wgi[wgi.indicator.eq(ind)]
        country_stats = {}
        for iso3 in countries:
            annual = rows[rows.iso3.eq(iso3)].set_index("year")
            earlier = annual.reindex(earlier_years)["value"].dropna()
            later = annual.reindex(later_years)["value"].dropna()
            if len(earlier) != 10 or len(later) != 10:
                raise ValueError(
                    f"G3 requires 10 annual WGI observations in both periods: {ind}/{iso3}")
            earlier_mean = float(earlier.mean())
            later_mean = float(later.mean())
            country_stats[iso3] = {
                "earlier_mean": earlier_mean,
                "later_mean": later_mean,
                "shift": later_mean - earlier_mean,
            }

        india = country_stats["IND"]
        peer_shift = float(np.median([country_stats[peer]["shift"] for peer in PEERS]))
        decade_ge = bool(india["shift"] >= peer_shift)
        decade_wins += decade_ge

        def shift_ex_covid(iso3):
            annual = rows[rows.iso3.eq(iso3)].set_index("year")
            earlier = annual.reindex(earlier_years)["value"].dropna()
            later_ex = annual.reindex(
                [y for y in later_years if y not in (2020, 2021)])["value"].dropna()
            return float(later_ex.mean() - earlier.mean())

        india_shift_ex = shift_ex_covid("IND")
        peer_shift_ex = float(np.median([shift_ex_covid(peer) for peer in PEERS]))
        decade_wins_ex_covid += bool(india_shift_ex >= peer_shift_ex)
        if not decade_ge:
            lagging_dimensions.append(indicator_names[ind])
        india_earlier_display = round(india["earlier_mean"], 2)
        india_later_display = round(india["later_mean"], 2)

        def anchor_change_bounds(iso3):
            annual = rows[rows.iso3.eq(iso3)].set_index("year")
            point = float(annual.loc[latest, "value"] - annual.loc[2014, "value"])
            lower = float(annual.loc[latest, "value_lb"] - annual.loc[2014, "value_ub"])
            upper = float(annual.loc[latest, "value_ub"] - annual.loc[2014, "value_lb"])
            return point, lower, upper

        india_point, india_lower, india_upper = anchor_change_bounds("IND")
        peer_bounds = [anchor_change_bounds(peer) for peer in PEERS]
        peer_point = float(np.median([row[0] for row in peer_bounds]))
        peer_lower = float(np.median([row[1] for row in peer_bounds]))
        peer_upper = float(np.median([row[2] for row in peer_bounds]))
        point_ge = bool(india_point >= peer_point)
        robust_ge = bool(india_lower >= peer_upper)
        anchor_point_wins += point_ge
        anchor_robust_wins += robust_ge
        per_ind[ind] = {
            "name": indicator_names[ind],
            "india_earlier_decade_average": india_earlier_display,
            "india_later_decade_average": india_later_display,
            "india_decade_shift": round(
                india_later_display - india_earlier_display, 2),
            "peer_median_decade_shift": round(peer_shift, 2),
            "india_ge_peer_median_decade_shift": decade_ge,
            "peer_country_decade_shifts": {
                peer: round(country_stats[peer]["shift"], 2) for peer in PEERS},
            "annual_coverage": {
                "earlier": {iso3: 10 for iso3 in countries},
                "later": {iso3: 10 for iso3 in countries},
            },
            "anchor_2014_2024": {
                "india_change": round(india_point, 2),
                "india_change_interval_90": [round(india_lower, 2), round(india_upper, 2)],
                "peer_median_change": round(peer_point, 2),
                "peer_median_change_interval_90": [round(peer_lower, 2), round(peer_upper, 2)],
                "india_ge_peer_median_point_estimate": point_ge,
                "india_robustly_ge_peer_median": robust_ge,
            },
        }
    def g3_verdict(wins: int) -> str:
        return ("Supported" if wins >= 4 else
                "Partially supported" if wins == 3 else "Not supported")
    verdict = g3_verdict(decade_wins)
    sensitivity = _sensitivity(verdict, [
        {"id": "exclude_covid_years",
         "label": "Exclude 2020 and 2021 from the later decade, India and all peers",
         "statistic": f"{decade_wins_ex_covid} of 6 dimensions meet or exceed the peer median",
         "verdict": g3_verdict(decade_wins_ex_covid)},
    ])
    return {
        "id": "G3", "pillar": "governance",
        "question": "Has India's WGI trajectory improved relative to its income-peer group across the two decades?",
        "verdict": verdict, "confidence": "Medium",
        "headline": {"label": "WGI dimensions where India's decade-average shift met or exceeded the peer median",
                     "value": f"{decade_wins} of 6", "unit": "CY2005–14 vs CY2015–24"},
        "statistics": {"periods": {"earlier": [2005, 2014], "later": [2015, 2024]},
                       "indicators": per_ind,
                       "decade_average_wins": decade_wins,
                       "anchor_2014_2024_point_estimate_wins": anchor_point_wins,
                       "anchor_2014_2024_uncertainty_robust_wins": anchor_robust_wins,
                       "peer_set": PEERS},
        "sensitivity": sensitivity,
        "counter_metric": {
            "label": "WGI dimensions where India's decade-average shift trailed the peer median",
            "latest": len(lagging_dimensions),
            "unit": "of 6",
            "note": f"{', '.join(lagging_dimensions)}. The positive finding does not apply to every dimension.",
        },
        "narrative": (
            f"Across the World Bank's six Worldwide Governance Indicators, India's change from "
            f"its CY2005–14 average to its CY2015–24 average met or exceeded the median shift of "
            f"China, Indonesia, Vietnam, Bangladesh, Brazil and South Africa on {decade_wins} of "
            f"six dimensions. The four are Control of Corruption, Government Effectiveness, "
            f"Political Stability and Regulatory Quality. India trailed the peer median on "
            f"{' and '.join(lagging_dimensions)}. Amendment 20 therefore returns Supported under "
            f"the registered four-of-six rule. This is a descriptive comparison of published "
            f"period averages, not a formal significance or causal claim. WGI's annual 90% "
            f"uncertainty bands remain shown; no confidence interval is inferred for a decade "
            f"mean because cross-year covariance is not published. "
            f"Third-party indices (RSF, V-Dem and Freedom House) are displayed separately with the "
            f"government's stated objections and do not enter this score."),
        "series_ids": ["wdi.GOV_WGI_CC.SC", "wdi.GOV_WGI_GE.SC", "wdi.GOV_WGI_PV.SC", "wdi.GOV_WGI_RQ.SC", "wdi.GOV_WGI_RL.SC", "wdi.GOV_WGI_VA.SC"],
        "computed": True, "pending_inputs": [],
    }


ALL = [e1, e2, e3, e4, e7, e5, e6, e9, e10, e11, e12, s1, s2, s3, d1, d2, d3a, d3b, d3c,
       d4, d5, d6, d7, d8, g1, g2, g3, r1]
