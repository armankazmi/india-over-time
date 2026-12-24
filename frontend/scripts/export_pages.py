"""Prepare the full measure pages and the study chapters.

Run it after export_overview.py. Every average, ratio and difference that these pages
show is calculated here.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from export_overview import fiscal_year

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
INFANT_DEATHS_ABROAD = ["IND", "PAK", "BGD", "NPL", "LKA", "CHN", "IDN", "VNM", "BRA", "ZAF"]

COVID_YEARS = [2021, 2022]
CRISIS_YEAR = 2009
NEW_BASE_FROM = 2024


def one_in(rate: float) -> int:
    return round(1000 / rate)


def infant_deaths(dashboard: dict, world: dict) -> dict:
    national = sorted(
        (row["period"], row["value"]) for row in dashboard["series"]["srs_vitals"]
        if row["metric"] == "infant_mortality_rate" and row["sex"] == "total"
    )
    year, latest = national[-1]
    earlier_year = str(int(year) - 10)
    earlier = dict(national)[earlier_year]
    detail = [row for row in dashboard["series"]["srs_state_outcomes"]
              if row["metric"] == "infant_mortality_rate" and row["period"] == year]

    def india(residence: str, sex: str) -> float:
        return next(row["value"] for row in detail if row["entity_type"] == "national"
                    and row["residence"] == residence and row["sex"] == sex)

    states = sorted(
        ([row["entity"], row["value"]] for row in detail
         if row["entity_type"] == "state_or_ut" and row["entity"] not in THREE_YEAR_AVERAGE
         and (row["residence"], row["sex"]) == ("total", "total")),
        key=lambda row: (row[1], row[0]),
    )
    abroad = world["metrics"]["SP.DYN.IMRT.IN"]
    names = {country["iso"]: country["name"] for country in world["countries"]}
    return {
        "year": year, "value": latest, "oneIn": one_in(latest),
        "earlierYear": earlier_year, "earlier": earlier, "earlierOneIn": one_in(earlier),
        "fewer": earlier - latest,
        "first": list(national[0]),
        "groups": [
            ["Villages", india("rural", "total")], ["Towns and cities", india("urban", "total")],
            ["Boys", india("total", "male")], ["Girls", india("total", "female")],
        ],
        "states": states,
        "countries": sorted(
            ([names[code], dict(map(tuple, abroad["series"][code]))[int(year)], code == "IND"]
             for code in INFANT_DEATHS_ABROAD),
            key=lambda row: row[1],
        ),
        "countriesAccessed": abroad["fetched"],
        "bulletin": SRS_BULLETINS.get(year),
    }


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
    return {
        "measures": {"infant-deaths": infant_deaths(dashboard, world)},
        "study": {"economic-growth": economic_growth(dashboard, world)},
    }


def main() -> None:
    for name, content in build().items():
        OUTPUTS[name].write_text(json.dumps(content, ensure_ascii=False, separators=(",", ":")) + "\n")
        print(f"Wrote {OUTPUTS[name].name}")


if __name__ == "__main__":
    main()
