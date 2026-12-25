"""Prepare the list of questions and countries for the World page.

The page reads the figures of the chosen measure from data/world, so they are not repeated here.
"""
from __future__ import annotations

import json

import world_data
from export_overview import GROUPS
from export_pages import WORLD_CODES
from fetch_world import GROUP_NAMES, TOTALS, WEO, release_of
from world_measures import COUNTRY_NAMES, COUNTRY_SETS, MEASURES, MOST_PEOPLE

OUTPUT = world_data.DATA / "world.json"
INDIA = "IND"
WGI_PAGE = "https://www.worldbank.org/en/publication/worldwide-governance-indicators"


def source(code: str, metric: dict) -> tuple[str, str]:
    if code in WEO:
        return metric["source"], f"https://www.imf.org/external/datamapper/{code}"
    if release_of(code) == "wgi":
        return "World Bank, Worldwide Governance Indicators", WGI_PAGE
    return "World Bank, World Development Indicators", f"https://data.worldbank.org/indicator/{code}"


def most_people(series: dict) -> list[str]:
    ranked = sorted(series, key=lambda iso: series[iso][-1][1], reverse=True)
    return [iso for iso in ranked[:MOST_PEOPLE] if iso != INDIA]


def build() -> dict:
    world = world_data.load()
    overview = json.loads((world_data.DATA / "overview.json").read_text())["measures"]
    own_pages = {code: id_ for id_, code in WORLD_CODES.items()}
    own_pages |= {row["world"]: row["id"] for row in overview if "world" in row}
    countries = [
        {"id": row["iso"], "name": COUNTRY_NAMES.get(row["iso"], row["name"])}
        for row in world["countries"] if row["group"] != "aggregate"
    ]
    measures = []
    for code, measure in MEASURES.items():
        metric = world["metrics"][code]
        name, url = source(code, metric)
        measures.append({
            "id": code, **measure._asdict(), "isTotal": code in TOTALS,
            "forecastFrom": metric.get("projection_from"),
            "source": name, "sourceUrl": url, "accessed": metric["fetched"],
            "ownPage": own_pages.get(code),
        })
    return {
        "groups": [
            {"id": group, "label": label} for group, label in GROUPS
            if any(measure.group == group for measure in MEASURES.values())
        ],
        "countries": sorted(countries, key=lambda row: row["name"]),
        "averages": [{"id": iso, "name": name} for iso, name in GROUP_NAMES.items()],
        "sets": [
            {"id": id_, "label": label, "countries": members or most_people(world["metrics"]["SP.POP.TOTL"]["series"])}
            for id_, label, members in COUNTRY_SETS
        ],
        "measures": measures,
    }


def main() -> None:
    world_data.write(OUTPUT, build())
    print(f"Wrote {OUTPUT.name} ({OUTPUT.stat().st_size / 1024:.0f} KiB)")


if __name__ == "__main__":
    main()
