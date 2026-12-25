"""Prepare the full measure pages and the study chapters.

Run it after export_overview.py. Every average, ratio and difference that these pages
show is calculated here.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from export_overview import SCALES, fiscal_year
from questions import rounded
from study_chapters import build_chapters, unanswered

DATA = Path(__file__).resolve().parents[1] / "src" / "data"
OUTPUTS = {"measures": DATA / "measurePages.json", "study": DATA / "study.json"}

# Printed in the SRS Bulletin for the year: Tables 3 and 6. Add an entry with each new
# edition. The page leaves these facts out for a year that has none.
SRS_BULLETINS = {
    "2024": {
        "range": [23, 26],
        "stateExample": {"name": "Chhattisgarh", "range": [28, 45]},
        "sampleUnits": 8839,
        "peopleCovered": 8_981_000,
        "url": "https://censusindia.mha.gov.in/nada/index.php/catalog/47150",
        "accessed": "2026-12-25",
    },
}
# The bulletin gives this state a three-year average, unlike the others in the 2024 rows.
THREE_YEAR_AVERAGE = {"Himachal Pradesh"}
COUNTRIES = ["IND", "PAK", "BGD", "NPL", "LKA", "CHN", "IDN", "VNM", "BRA", "ZAF"]
MIN_COUNTRIES = 7

# World Bank indicators close enough to an Indian measure to show beside it. Measures that
# come from the World Bank carry their own code.
WORLD_CODES = {
    "gdp-growth": "NY.GDP.MKTP.KD.ZG", "inflation": "FP.CPI.TOTL.ZG",
    "unemployment": "SL.UEM.TOTL.ZS", "women-in-work": "SL.TLF.CACT.FE.ZS",
    "infant-deaths": "SP.DYN.IMRT.IN", "maternal-deaths": "SH.STA.MMRT",
    "life-expectancy": "SP.DYN.LE00.IN", "out-of-pocket": "SH.XPD.OOPC.CH.ZS",
}

# measure: (table, metric, survey round, years of the survey)
FAMILY_SURVEY = {
    "child-stunting": ("nfhs_nutrition", "stunting", 6, "2023-24"),
    "electricity": ("nfhs_access", "electricity", 6, "2023-24"),
    "drinking-water": ("nfhs_access", "improved_drinking_water", 6, "2023-24"),
    "sanitation": ("nfhs_access", "improved_sanitation", 5, "2019-21"),
    "clean-cooking": ("nfhs_access", "clean_cooking_fuel", 5, "2019-21"),
}
STATE_NAMES = {
    "NCT of Delhi": "Delhi",
    "Andaman And Nicobar Islands": "Andaman & Nicobar Islands",
    "Jammu And Kashmir": "Jammu & Kashmir",
    "The Dadra And Nagar Haveli And Daman And Diu": "Dadra & Nagar Haveli and Daman & Diu",
}

COVID_YEARS = [2021, 2022]
CRISIS_YEAR = 2009
NEW_BASE_FROM = 2024


def one_in(rate: float) -> int:
    return round(1000 / rate)


def ranked(rows: list[tuple]) -> list[list]:
    return [[STATE_NAMES.get(name, name), value]
            for name, value in sorted(rows, key=lambda row: (row[1], row[0]))]


def family_survey(series: dict, catalog: dict, id_: str) -> tuple[dict, dict]:
    """The state list, and the village and town figures, from the National Family Health Survey."""
    table, metric, survey_round, years = FAMILY_SURVEY[id_]
    rows = [row for row in series[table] if (row["metric"], row["round"]) == (metric, survey_round)]
    india = {row["sector"]: float(rounded(row["value_pct"], 1)) for row in rows if row["state"] == "All India"}
    states = ranked([(row["state"], float(rounded(row["value_pct"], 1))) for row in rows
                     if row["sector"] == "Combined" and row["state"] != "All India"])
    source = catalog["nfhs.nutrition" if table == "nfhs_nutrition" else "nfhs.household_access"]
    return (
        {"period": years, "rows": states, "national": india["Combined"],
         "source": {"url": source["source_url"], "accessed": source["access_date"]}},
        {"period": years, "rows": [["Villages", india["Rural"]], ["Towns and cities", india["Urban"]]]},
    )


def survey_deaths(series: dict, metric: str, period: str) -> list[tuple]:
    """States only: the tables also hold subtotals for groups of states."""
    return [(row["entity"], row["value"]) for row in series["srs_state_outcomes"]
            if (row["metric"], row["period"], row["residence"], row["sex"]) == (metric, period, "total", "total")
            and row["entity_type"] == "state_or_ut"
            and "SUBTOTAL" not in row["entity"] and row["entity"] != "Other states"]


def states_and_groups(series: dict, catalog: dict, id_: str, latest: list) -> dict:
    if id_ in FAMILY_SURVEY:
        states, groups = family_survey(series, catalog, id_)
        return {"states": states, "groups": groups}
    if id_ == "infant-deaths":
        year = latest[1]
        def india(residence: str, sex: str) -> float:
            return next(row["value"] for row in series["srs_state_outcomes"]
                        if (row["metric"], row["period"], row["entity_type"], row["residence"], row["sex"])
                        == ("infant_mortality_rate", year, "national", residence, sex))
        rows = [row for row in survey_deaths(series, "infant_mortality_rate", year)
                if row[0] not in THREE_YEAR_AVERAGE]
        return {
            "states": {"period": year, "rows": ranked(rows)},
            "groups": {"period": year, "rows": [
                ["Villages", india("rural", "total")], ["Towns and cities", india("urban", "total")],
                ["Boys", india("total", "male")], ["Girls", india("total", "female")],
            ]},
        }
    if id_ == "maternal-deaths":
        return {"states": {"period": latest[1], "rows": ranked(
            survey_deaths(series, "maternal_mortality_ratio", latest[1]))}}
    if id_ == "life-expectancy":
        by_sex = {row["sex"]: row["value"] for row in series["srs_vitals"]
                  if (row["metric"], row["period"]) == ("life_expectancy", latest[1])}
        return {"groups": {"period": latest[1], "rows": [["Men", by_sex["male"]], ["Women", by_sex["female"]]]}}
    if id_ == "inflation":
        rows = series["cpi_2024_states"]
        month = max(row["date"] for row in rows)
        newest = next(row for row in rows if row["date"] == month)
        return {"states": {"period": f"{newest['month']} {newest['year']}", "rows": ranked(
            [(row["state"], row["inflation_yoy"]) for row in rows
             if (row["date"], row["sector"]) == (month, "Combined") and row["inflation_yoy"] is not None])}}
    if id_ in ("youth-unemployment", "monthly-pay"):
        rows = series["plfs_youth" if id_ == "youth-unemployment" else "plfs_pay"]
        year, month = int(latest[0]), latest[1].split()[0]
        value = {(row["gender"], row["sector"]): row["value"] for row in rows
                 if row["year"] == year and row.get("month", month) == month}
        return {"groups": {"period": latest[1], "rows": [
            ["Men", value["male", "rural + urban"]], ["Women", value["female", "rural + urban"]],
            ["Villages", value["person", "rural"]], ["Towns and cities", value["person", "urban"]]]}}
    if id_ == "school-internet":
        values = {row["metric"]: row["value"] for row in series["schools"] if row["period"] == latest[1]}
        return {"groups": {"period": latest[1], "rows": [
            [label, values[metric]] for label, metric in (
                ("Internet", "schools_internet"), ("Computers", "schools_computer"),
                ("Electricity", "schools_electricity"), ("Girls’ toilet", "schools_girls_toilet"),
                ("Drinking water", "schools_drinking_water"))]}}
    return {}


def abroad(world: dict, code: str) -> dict:
    """The newest year with a figure for India and for most of the other countries."""
    metric = world["metrics"][code]
    names = {country["iso"]: country["name"] for country in world["countries"]}
    scale = SCALES.get(code, 1)
    values = {iso: {year: value / scale for year, value in metric["series"].get(iso, []) if value is not None}
              for iso in COUNTRIES}
    year = max(year for year in values["IND"]
               if sum(year in values[iso] for iso in COUNTRIES) >= MIN_COUNTRIES)
    return {
        "code": code, "year": year, "accessed": metric["fetched"],
        "rows": sorted(([names[iso], values[iso][year], iso == "IND"] for iso in COUNTRIES if year in values[iso]),
                       key=lambda row: row[1]),
        "missing": [names[iso] for iso in COUNTRIES if year not in values[iso]],
    }


def measure_page(measure: dict, dashboard: dict, world: dict) -> dict:
    id_, latest = measure["id"], measure["latest"]
    catalog = {entry["series_id"]: entry for entry in dashboard["catalog"]}
    page = states_and_groups(dashboard["series"], catalog, id_, latest)
    if code := measure.get("world") or WORLD_CODES.get(id_):
        page["countries"] = abroad(world, code)
    if id_ == "infant-deaths":
        page["oneIn"] = {"latest": one_in(latest[2]), "earlier": one_in(measure["change"]["from"])}
        if latest[1] in SRS_BULLETINS:
            page["bulletin"] = SRS_BULLETINS[latest[1]]
    return page


def steady_rate(rates: list[float]) -> float:
    """The one yearly rate that gives the same total growth as these yearly rates."""
    return (math.exp(math.fsum(math.log1p(rate / 100) for rate in rates) / len(rates)) - 1) * 100


def economic_growth(dashboard: dict, world: dict) -> dict:
    growth = {row["fy"]: row["growth_pct"] for row in dashboard["series"]["gdp_growth"]
              if row["fy"] >= 2005}
    last = max(growth)
    catalog = {entry["series_id"]: entry for entry in dashboard["catalog"]}
    fixed = {metric["id"]: metric for metric in dashboard["two_decades"]["metrics"]}

    def compare(id_: str, label: str, left_out: list[int]) -> dict:
        def average(start: int, end: int) -> float:
            return steady_rate([growth[fy] for fy in range(start, end + 1) if fy not in left_out])
        before, after = average(2005, 2014), average(2015, last)
        return {
            "id": id_, "label": label, "leftOut": left_out,
            "before": round(before, 1), "after": round(after, 1),
            "gap": round(round(after, 1) - round(before, 1), 1),
        }

    ways = [
        compare("all", "Count every year", []),
        compare("covid", "Leave out the COVID years", COVID_YEARS),
        compare("crises", "Leave out COVID and 2008-09", [CRISIS_YEAR, *COVID_YEARS]),
    ]
    peers = fixed["peer_NY.GDP.MKTP.KD.ZG"]
    rates = world["metrics"]["NY.GDP.MKTP.KD.ZG"]["series"]
    names = {country["iso"]: country["name"] for country in world["countries"]}

    def mean(code: str, start: int) -> float:
        values = dict(map(tuple, rates[code]))
        return round(math.fsum(values[year] for year in range(start, start + 10)) / 10, 1)

    gdp, person = fixed["real_gdp_growth"], fixed["real_per_capita_gdp_growth"]
    return {
        "years": [
            {"label": fiscal_year(fy), "fy": fy, "value": round(rate, 1), "after": fy >= 2015}
            for fy, rate in sorted(growth.items())
        ],
        "newMethodFrom": fiscal_year(NEW_BASE_FROM),
        "last": fiscal_year(last),
        "ways": ways,
        "doubling": {
            side: round(math.log(2) / math.log1p(ways[0][side] / 100)) for side in ("before", "after")
        },
        "tenYears": [
            {"measure": name, "before": round(metric["earlier"]["statistic"], 1),
             "after": round(metric["later"]["statistic"], 1),
             "afterWithoutCovid": round(metric["sensitivity_ex_covid"]["later_statistic"], 1)}
            for name, metric in (("Whole economy", gdp), ("Per person", person))
        ],
        "countries": [
            [names[code], mean(code, 2005), mean(code, 2015), code == "IND"]
            for code in ["IND", *peers["earlier"]["peers_used"]]
        ],
        "typical": {
            side: {"others": round(peers[window]["peer_median_mean"], 1),
                   "lead": round(peers[window]["india_minus_peer_median"], 1)}
            for side, window in (("before", "earlier"), ("after", "later"))
        },
        "revisions": [
            {"label": fiscal_year(row["fy"]), "old": row["old_base_growth_pct"], "new": row["new_base_growth_pct"]}
            for row in dashboard["series"]["gdp_base_overlap"]
        ],
        "sources": [
            {"name": name, "url": catalog[id_]["source_url"], "accessed": catalog[id_]["access_date"]}
            for id_, name in (
                ("mospi_nas.gdp_long_stitched", "Growth up to 2022-23: statistics ministry, national accounts, 2011-12 base"),
                ("mospi_nas.gdp_2022_23_base", "Growth from 2023-24: statistics ministry, national accounts, 2022-23 base"),
            )
        ],
        "worldAccessed": world["metrics"]["NY.GDP.MKTP.KD.ZG"]["fetched"],
    }


def build() -> dict:
    dashboard = json.loads((DATA / "dashboard.json").read_text())
    world = json.loads((DATA / "worldSeries.json").read_text())
    measures = json.loads((DATA / "overview.json").read_text())["measures"]
    return {
        "measures": {measure["id"]: measure_page(measure, dashboard, world) for measure in measures},
        "study": {
            "economic-growth": economic_growth(dashboard, world),
            "chapters": build_chapters(dashboard, world),
            "unanswered": unanswered(dashboard),
        },
    }


def main() -> None:
    for name, content in build().items():
        OUTPUTS[name].write_text(json.dumps(content, ensure_ascii=False, separators=(",", ":")) + "\n")
        print(f"Wrote {OUTPUTS[name].name}")


if __name__ == "__main__":
    main()
