"""Prepare the state pages from the tables in data/tidy.

A figure from an earlier survey is kept only when the survey asked in the same way and the
state had the same boundary.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import NamedTuple

import pandas as pd
from export_overview import GROUPS, MONTHS, NFHS_YEARS, PUBLISHERS, fiscal_year
from questions import fill, rounded
from state_measures import MEASURES, StateMeasure

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "frontend" / "src" / "data" / "states.json"
OVERVIEW = OUTPUT.with_name("overview.json")

STATES = [
    "Andaman & Nicobar Islands", "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chandigarh",
    "Chhattisgarh", "Dadra & Nagar Haveli and Daman & Diu", "Delhi", "Goa", "Gujarat", "Haryana",
    "Himachal Pradesh", "Jammu & Kashmir", "Jharkhand", "Karnataka", "Kerala", "Ladakh", "Lakshadweep",
    "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Puducherry",
    "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand",
    "West Bengal",
]
INDIA = "india"
INDIA_NAMES = {"all-india", "india", "all-india-per-capita-nni"}
SPELLINGS = {
    "andaman-and-n-islands": "andaman-and-nicobar-islands",
    "nct-of-delhi": "delhi",
    "puduchery": "puducherry",
    "the-dadra-and-nagar-haveli-and-daman-and-diu": "dadra-and-nagar-haveli-and-daman-and-diu",
}
# Rows that are not a state of today: groups of states, tax offices and two former territories.
NOT_STATES = {
    "center-jurisdiction", "other-territory", "grand-total", "daman-and-diu", "dadra-and-nagar-haveli",
    "eag-and-assam-subtotal", "south-subtotal", "other-subtotal", "other-states",
}
LADAKH_LEFT = {"jammu-and-kashmir", "ladakh"}
TELANGANA_LEFT = {"andhra-pradesh", "telangana"}
OTHER_PUBLISHERS = {
    "pmkisan": "Ministry of Agriculture, answer in Parliament",
    "pmjay": "National Health Authority, answer in Parliament",
}

SURVEY_NUMBERS = {
    "hospital-births": 35, "caesareans": 38, "vaccination": 44, "overweight-women": 76, "tobacco-men": 99,
    "women-schooling": 12, "men-schooling": 13, "girls-ever-at-school": 9, "preschool": 11,
    "bank-accounts": 8, "women-phone": 93, "women-internet": 14, "men-internet": 15, "women-property": 10,
    "child-marriage": 16, "violence-at-home": 95, "older-people": 3,
}
# measure: (table, metric, newest round that asked the question)
SURVEY_TRENDS = {
    "child-stunting": ("nfhs_nutrition", "stunting", 6),
    "child-underweight": ("nfhs_nutrition", "underweight", 6),
    "child-wasting": ("nfhs_nutrition", "wasting", 6),
    "child-anaemia": ("nfhs_nutrition", "child_anaemia", 5),
    "anaemia": ("nfhs_nutrition", "women_anaemia", 5),
    "electricity": ("nfhs_access", "electricity", 6),
    "drinking-water": ("nfhs_access", "improved_drinking_water", 6),
    "sanitation": ("nfhs_access", "improved_sanitation", 5),
    "clean-cooking": ("nfhs_access", "clean_cooking_fuel", 5),
}
EARLIER_ROUND = 4
# measure: (metric, newest period, earlier period)
DEATHS_AND_BIRTHS = {
    "life-expectancy": ("life_expectancy", "2020-24", None),
    "infant-deaths": ("infant_mortality_rate", "2024", None),
    "first-month-deaths": ("neonatal_mortality_rate", "2024", "2014"),
    "under-five-deaths": ("under_five_mortality_rate", "2024", "2014"),
    "maternal-deaths": ("maternal_mortality_ratio", "2022-24", None),
    "births-per-woman": ("total_fertility_rate", "2024", None),
}
# The 2024 report marks these rows as averages of 2022 to 2024.
THREE_YEARS = "2022-24"
AVERAGED = {"infant-deaths", "first-month-deaths", "under-five-deaths"}
AVERAGED_STATE = "himachal-pradesh"
JOB_METRICS = {
    "unemployment": ("unemployment", "person"),
    "youth-unemployment": ("youth_unemployment", "person"),
    "women-in-work": ("labour_force", "female"),
    "monthly-pay": ("regular_pay", "person"),
}
TOTALS = {
    "ayushman-cards": ("pmjay_state", "cards_lakh", "31 December 2025"),
    "ayushman-hospital-stays": ("pmjay_state", "admissions_lakh", "31 December 2025"),
    "farming-families": ("sas_2019_state", "agricultural_households", "2019"),
    "pm-kisan": ("pmkisan_state", "beneficiaries", "19th instalment"),
}
SMALL_SURVEY_AREAS = "The publisher gives this figure only for the bigger states and union territories."
NOT_IN_TABLE = "The published table has no figure."


class Figures(NamedTuple):
    period: str
    values: dict[str, float]
    gap: str = NOT_IN_TABLE
    earlier_period: str | None = None
    earlier: dict[str, float] = {}
    # States whose figure is for another period than the rest.
    other_periods: dict[str, str] = {}


def state_id(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower().replace("&", "and")).strip("-")
    return INDIA if slug in INDIA_NAMES else SPELLINGS.get(slug, slug)


STATE_IDS = {state_id(name): name for name in STATES}


def table(name: str) -> pd.DataFrame:
    return pd.read_parquet(ROOT / "data" / "tidy" / f"{name}.parquet")


def by_state(rows: pd.DataFrame, value: str = "value", name: str = "state") -> dict[str, float]:
    figures = {}
    for label, figure in zip(rows[name], rows[value]):
        id_ = state_id(label)
        if id_ in NOT_STATES or pd.isna(figure):
            continue
        if id_ not in STATE_IDS and id_ != INDIA:
            raise ValueError(f"Unknown state: {label}")
        if id_ in figures:
            raise ValueError(f"Two figures for {label}")
        figures[id_] = float(figure)
    return figures


def without(figures: dict[str, float], states: set[str]) -> dict[str, float]:
    return {id_: value for id_, value in figures.items() if id_ not in states}


def survey(id_: str) -> Figures:
    """National Family Health Survey, villages and towns together."""
    if id_ in SURVEY_NUMBERS:
        rows = table("nfhs_indicators")
        rows = rows[rows["round"].eq(6) & rows.number.eq(SURVEY_NUMBERS[id_]) & rows.sector.eq("Combined")]
        return Figures(NFHS_YEARS[6], by_state(rows), gap_in_survey(6))
    name, metric, newest = SURVEY_TRENDS[id_]
    rows = table(name)
    rows = rows[rows.metric.eq(metric) & rows.sector.eq("Combined")]
    newer, older = (
        by_state(rows[rows["round"].eq(number)], "value_pct") for number in (newest, EARLIER_ROUND))
    return Figures(NFHS_YEARS[newest], newer, gap_in_survey(newest),
                   NFHS_YEARS[EARLIER_ROUND], without(older, LADAKH_LEFT))


def gap_in_survey(survey_round: int) -> str:
    return "The 2023-24 survey did not cover Manipur." if survey_round == 6 else NOT_IN_TABLE


def deaths_and_births(id_: str) -> Figures:
    metric, newest, earlier = DEATHS_AND_BIRTHS[id_]
    rows = table("srs_state_outcomes")
    rows = rows[rows.metric.eq(metric) & rows.residence.eq("total") & rows.sex.eq("total")]
    values = by_state(rows[rows.period.eq(newest)], name="entity")
    averaged = {AVERAGED_STATE: THREE_YEARS} if id_ in AVERAGED else {}
    if id_ == "infant-deaths":
        smaller = by_state(rows[rows.period.eq(THREE_YEARS) & rows.source_table.eq("Statement 46")], name="entity")
        averaged |= dict.fromkeys(smaller, THREE_YEARS)
        values |= smaller
    older = by_state(rows[rows.period.eq(earlier)], name="entity") if earlier else {}
    return Figures(newest, values, SMALL_SURVEY_AREAS, earlier,
                   without(older, {*LADAKH_LEFT, *TELANGANA_LEFT, *averaged}), averaged)


def inflation() -> Figures:
    rows = table("mospi_cpi_2024_monthly")
    rows = rows[rows.sector.eq("Combined") & rows.division.eq("CPI (General)") & rows.series.eq("Current")]
    year, month = max(zip(rows.year, rows.month_number))
    rows = rows[rows.year.eq(year) & rows.month_number.eq(month)]
    return Figures(f"{MONTHS[month - 1]} {year}", by_state(rows, "inflation_yoy"))


def output_per_person() -> Figures:
    rows = table("rbi_state_income")
    covered = rows.groupby("fy").state.nunique()
    # The newest year is filled in state by state, so use the last one that most states have.
    newest = int(covered[covered >= 30].index.max())
    return Figures(fiscal_year(newest), by_state(rows[rows.fy.eq(newest)], "value_rupees"),
                   f"The Reserve Bank’s table has no figure for {fiscal_year(newest)}.")


def spending(sector: str) -> Figures:
    rows = table("hces_api_states")
    newest = rows.year.max()
    rows = rows[rows.year.eq(newest) & rows.sector.eq(sector) & rows.imputation_type.eq("Without Imputation")]
    return Figures(newest, by_state(rows))


def gst() -> Figures:
    rows = table("gst_state_monthly")
    year, month = max(zip(rows.year, rows.month))
    rows = rows[rows.year.eq(year) & rows.month.eq(month)]
    return Figures(f"{MONTHS[month - 1]} {year}", by_state(rows, "gross_domestic_crore"))


def jobs(id_: str) -> Figures:
    metric, gender = JOB_METRICS[id_]
    rows = table("plfs_api_states")
    newest = rows.year.max()
    return Figures(str(newest), by_state(
        rows[rows.metric.eq(metric) & rows.gender.eq(gender) & rows.year.eq(newest)]))


def farm_pay() -> Figures:
    rows = table("rural_wages")
    newest = int(rows.fy.max())
    return Figures(fiscal_year(newest), by_state(
        rows[rows.occupation.eq("agricultural") & rows.fy.eq(newest)], "wage_rs_per_day"),
        "The published table covers 19 states.")


def figures(id_: str) -> Figures:
    if id_ in SURVEY_NUMBERS or id_ in SURVEY_TRENDS:
        return survey(id_)
    if id_ in DEATHS_AND_BIRTHS:
        return deaths_and_births(id_)
    if id_ in JOB_METRICS:
        return jobs(id_)
    if id_ in TOTALS:
        name, column, period = TOTALS[id_]
        return Figures(period, by_state(table(name), column, "state_name"))
    return {
        "inflation": inflation, "output-per-person": output_per_person, "gst": gst, "farm-pay": farm_pay,
        "village-spending": lambda: spending("Rural"), "town-spending": lambda: spending("Urban"),
    }[id_]()


def sentence(measure: StateMeasure, value: float, period: str) -> dict:
    """The values for the measure's answer. `share` replaces "about 100" and "about 0 out of 100"."""
    values = fill(measure.answer, value, measure.decimals, period=period)["values"]
    if "{whole} out of 100" in measure.answer and value > 0:
        whole = rounded(value, 0)
        if whole == 100 > rounded(value, measure.decimals):
            values["share"] = "Almost all"
        elif whole == 0:
            values["share"] = "Fewer than 1 out of 100"
    return values


def prepare(measure: StateMeasure, catalog: dict, explained: set[str]) -> dict:
    data = figures(measure.id)
    entry = catalog[measure.source]
    publisher = measure.source.split(".")[0]
    def exact(value: float) -> float:
        return float(rounded(value, measure.decimals))
    states = {}
    for id_ in STATE_IDS:
        if id_ not in data.values:
            continue
        period = data.other_periods.get(id_, data.period)
        states[id_] = {
            "value": exact(data.values[id_]), "answer": sentence(measure, data.values[id_], period),
            **({"period": period} if period != data.period else {}),
            **({"earlier": exact(data.earlier[id_])} if id_ in data.earlier else {}),
        }
    everyone = [exact(value) for value in data.values.values()]
    share = measure.shown == "{}%" and measure.id != "inflation"
    return {
        "id": measure.id, "group": measure.group, "question": measure.question,
        "answer": measure.answer, "shown": measure.shown,
        "decimals": measure.decimals, "period": data.period, "note": measure.note, "gap": data.gap,
        "source": PUBLISHERS.get(publisher) or OTHER_PUBLISHERS[publisher],
        "sourceUrl": entry["source_url"], "accessed": entry["access_date"],
        "explained": measure.id in explained, "isTotal": measure.is_total,
        # The figure that fills the whole bar. There are no bars where a figure can fall below zero.
        "full": None if measure.is_total or min(everyone) < 0 else 100 if share else max(everyone),
        "india": exact(data.values[INDIA]) if INDIA in data.values else None,
        "indiaAnswer": sentence(measure, data.values[INDIA], data.period) if INDIA in data.values else None,
        "earlierPeriod": data.earlier_period,
        "states": states,
    }


def build() -> dict:
    catalog = {entry["series_id"]: entry
               for entry in json.loads((ROOT / "data" / "catalog.json").read_text())["series"]}
    explained = {measure["id"] for measure in json.loads(OVERVIEW.read_text())["measures"]}
    measures = [prepare(measure, catalog, explained) for measure in MEASURES]
    used = {measure["group"] for measure in measures}
    return {
        "states": [{"id": id_, "name": name} for id_, name in STATE_IDS.items()],
        "groups": [{"id": id_, "label": label} for id_, label in GROUPS if id_ in used],
        "measures": measures,
    }


def main() -> None:
    OUTPUT.write_text(json.dumps(build(), ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"Wrote {OUTPUT.name} ({OUTPUT.stat().st_size // 1024} KiB)")


if __name__ == "__main__":
    main()
