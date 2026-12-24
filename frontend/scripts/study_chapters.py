"""Prepare the figures for each study chapter from the scored findings.

The words are in frontend/src/content/study.js. A figure has rows of points, and each
point says whether it falls after 2014.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from export_overview import fiscal_year

DECADES = ("2004-05 to 2013-14", "2014-15 to 2023-24")
CALENDAR_DECADES = ("2005–2014", "2015–2024")
LAKH = 100_000


def to(value: float, decimals: int) -> float:
    """Round halves up, as a reader would, so 9.35 becomes 9.4."""
    return float(Decimal(str(value)).quantize(Decimal(1).scaleb(-decimals), ROUND_HALF_UP))


def row(name: str, before: list, after: list, unit: str = "%", decimals: int = 1) -> dict:
    points = [[period, to(value, decimals), False] for period, value in before]
    points += [[period, to(value, decimals), True] for period, value in after]
    return {"name": name, "unit": unit, "decimals": decimals, "points": points}


def rounds(name: str, values: dict, before: tuple, after: tuple) -> dict:
    return row(name, [(year, values[year]) for year in before], [(year, values[year]) for year in after])


def decades(name: str, metric: dict, side: str = "statistic") -> dict:
    labels = DECADES if metric["basis"] == "FY" else CALENDAR_DECADES
    return row(name, [(labels[0], metric["earlier"][side])], [(labels[1], metric["later"][side])])


def without_covid(name: str, metric: dict) -> dict:
    return row(name, [(DECADES[0], metric["earlier"]["statistic"])],
               [(DECADES[1], metric["sensitivity_ex_covid"]["later_statistic"])])


def ordered(bars: list) -> list:
    return sorted(bars, key=lambda bar: -bar[1])


def prices(found: dict, fixed: dict, _: dict) -> dict:
    pay = found["E6"]
    labels = {"health": "Health", "education": "Education", "food": "Food", "fuel_light": "Fuel and light"}
    first, last = map(fiscal_year, pay["scored_window"])
    items = pay["essentials_vs_headline"]
    basket = [[labels[key], to(item["cumulative_pct"], 1), False] for key, item in items.items()]
    basket.append(["All prices", to(pay["headline_general_cumulative_pct"], 1), True])
    rise = (pay["wage_nominal_latest_rs"] / pay["wage_nominal_first_rs"] - 1) * 100
    bars = [["Farm workers’ daily pay", to(rise, 1), True]]
    bars += [[labels[key], to(item["essential_cumulative_pct"], 1), False]
             for key, item in pay["wage_vs_rural_essentials"].items()]
    bars.append(["All rural prices", to(pay["rural_headline_cumulative_pct"], 1), False])
    world = fixed["peer_FP.CPI.TOTL.ZG"]
    return {
        "inflation": {"rows": [decades("Average rise in prices a year", fixed["cpi_iw_inflation"])]},
        "countries": {"rows": [
            decades("India", world, "india_mean"),
            decades("Typical other country", world, "peer_median_mean"),
        ]},
        "essentials": {"bars": ordered(basket), "period": f"{first} to {last}"},
        "pay": {"bars": ordered(bars), "period": f"{first} to {last}"},
    }


def government_money(found: dict, fixed: dict, _: dict) -> dict:
    assets, interest, tax = found["E2"], found["E7"], found["E10"]
    last = fiscal_year(assets["latest_actuals_fy"])
    debt, share = interest["union_debt_to_gdp"], tax["direct_share_by_fy"]
    deficit = fixed["fiscal_deficit_pct_gdp"]
    return {
        "deficit": {"rows": [
            decades("Every year counted", deficit),
            without_covid("Without the COVID years", deficit),
        ]},
        "assets": {"rows": [decades("Share of spending", fixed["capex_share"])]},
        "wider": {"rows": [row("Share of spending, including grants for assets", [], [
            ("2019-20", assets["effective_capex_share_fy2020_pct"]),
            (last, assets["effective_capex_share_latest_pct"])])]},
        "targets": {
            "head": ["Year", "Planned", "Actual"],
            "table": [[fiscal_year(int(year)), planned, actual]
                      for year, (actual, planned) in assets["fd_actual_vs_be_pct_gdp"].items()],
        },
        "interest": {"rows": [
            decades("Interest, out of every ₹100 of income", fixed["interest_to_revenue"]),
            row("Debt, compared with GDP", [("2013-14", debt["fy2014_pct"])],
                [("2019-20", debt["fy2020_pct"]), (fiscal_year(debt["latest_fy"]), debt["latest_pct"])]),
        ]},
        "burden": {"rows": [
            row("Interest, out of every ₹100 of income", [], [
                ("2019-20", interest["interest_to_revenue_fy2020_pct"]),
                (last, interest["interest_to_revenue_latest_pct"])]),
            row("Tax collected, compared with GDP", [], [
                ("2019-20", interest["tax_to_gdp_fy2020_pct"]), (last, interest["tax_to_gdp_latest_pct"])]),
        ]},
        "taxes": {"rows": [row(
            "Direct taxes, share of tax revenue", [("2013-14", tax["direct_share_baseline_pct"])],
            [("2020-21", share["2021"]), (fiscal_year(tax["scored_fy"]), tax["direct_share_latest_pct"])])]},
    }


def work(found: dict, _: dict, __: dict) -> dict:
    people, salaried, security = found["E5"], found["E11"], found["E12"]
    wages, formal = found["E4"], found["E3"]["signals"]
    groups = {"rural_male": "Men in villages", "rural_female": "Women in villages",
              "urban_male": "Men in towns", "urban_female": "Women in towns"}
    lacking = {"no_written_contract": "No written contract", "no_paid_leave": "No paid leave",
               "no_social_security": "No provident fund, pension or similar"}
    before, after = ("2004-05", "2011-12"), ("2017-18", "2023-24")
    whole = salaried["all_india_share_pct"]
    pay = wages["occupations"]

    def registered(name: str, key: str) -> dict:
        signal = formal[key]
        return row(name, [], [(fiscal_year(signal["first_fy"]), signal["first"] / LAKH),
                              (fiscal_year(signal["latest_fy"]), signal["latest"] / LAKH)], " lakh")
    return {
        "working": {"rows": [
            rounds("Working or looking for work", people["lfpr_pct"], before, after),
            rounds("Working", people["wpr_pct"], before, after),
            rounds("Women working or looking for work", people["female_lfpr_pct"], before, after),
        ]},
        "salaried": {"rows": [
            *(rounds(name, salaried["regular_salaried_share_pct"][key], ("2011-12",), ("2023-24",))
              for key, name in groups.items()),
            rounds("All workers", whole, (), ("2017-18", "2023-24")),
        ]},
        "security": {"rows": [
            rounds(name, security["share_without_pct"][key], ("2011-12",), ("2017-18", "2023-24"))
            for key, name in lacking.items()
        ]},
        "wages": {
            "bars": [
                ["Income per person", to(wages["real_pc_gdp_cagr_pct"], 1), True],
                ["Farm workers’ pay", to(pay["agricultural"]["real_cagr_pct"], 1), False],
                ["Other rural workers’ pay", to(pay["non_agricultural"]["real_cagr_pct"], 1), False],
            ],
            "period": " to ".join(map(fiscal_year, wages["scored_window"])),
        },
        "formal": {"rows": [
            registered("Businesses registered for GST", "gst_taxpayer_base"),
            registered("Net new provident fund members in the year", "epfo_net_payroll"),
        ]},
    }


def health(found: dict, _: dict, names: dict) -> dict:
    care, lives, spending = found["D4"]["components"], found["D5"]["components"], found["D6"]
    cover, use = found["D7"], found["D8"]

    def outcome(name: str, key: str, unit: str, decimals: int, is_after: bool = False) -> dict:
        first, last = care[key]["baseline"], care[key]["latest"]
        start = [("2015-16" if is_after else first["period"], first["value"])]
        end = [("2023-24" if is_after else last["period"], last["value"])]
        return row(name, [] if is_after else start, [*(start if is_after else []), *end], unit, decimals)

    def gain(name: str, key: str) -> dict:
        return row(name, [("2004 to 2014", lives[key]["earlier_years"])],
                   [("2014 to 2024", lives[key]["later_years"])], " years")

    def survey(name: str, values: dict) -> dict:
        return row(name, [], [("2015-16", values["nfhs4"]), ("2019-21", values["nfhs5"]), ("2023-24", values["nfhs6"])])

    def visits(name: str, values: dict) -> dict:
        return row(name, [("2005-06", values["nfhs3"])], [("2015-16", values["nfhs4"]), ("2019-21", values["nfhs5"])])

    change, year = spending["components"], spending["latest_year"]
    levels = {"IND": spending["india_level_pct_gdp"], **spending["peer_levels_pct_gdp"]}
    return {
        "survival": {"rows": [
            outcome("Infant deaths, per 1,000 births", "srs_infant_mortality", "", 0),
            outcome("Mothers’ deaths, per 1 lakh births", "srs_maternal_mortality", "", 0),
            outcome("Life expectancy", "srs_life_expectancy", " years", 1),
            outcome("Births in a hospital or clinic", "nfhs_institutional_births", "%", 1, True),
            outcome("Children fully vaccinated", "nfhs_full_vaccination", "%", 1, True),
        ]},
        "gains": {"rows": [
            gain("Men: years of life gained", "male"),
            gain("Women: years of life gained", "female"),
            row("How much longer women live", [("2010-14", lives["gap"]["gap_years_at_boundary"])],
                [("2020-24", lives["gap"]["gap_years_latest"])], " years"),
        ]},
        "spending": {"rows": [
            row("India", [("2004 to 2014", change["india_earlier_change"])],
                [(f"2014 to {year}", change["india_later_change"])], " points", 2),
            row("Typical other country", [], [(f"2014 to {year}", change["peer_median_change"])], " points", 2),
        ]},
        "levels": {
            "bars": ordered([[names[code], to(value, 1), code == "IND"] for code, value in levels.items()]),
            "period": str(year),
        },
        "insurance": {"rows": [
            survey("All homes", cover["national_pct"]), survey("Villages", cover["rural_pct"]),
            survey("Towns and cities", cover["urban_pct"]),
        ]},
        "clinics": {"rows": [visits("Homes that do not usually use one", use["non_use_pct"])]},
        "reasons": {"rows": [
            visits(reason["label"], reason) for reason in use["reported_reasons_among_non_users_pct"].values()
        ]},
    }


def learning(found: dict, _: dict, __: dict) -> dict:
    def test(name: str, key: str) -> dict:
        result = found["D3c"]["aser"][key]
        return row(name, [(result["baseline_period"], result["first"])],
                   [(result["trough_period"], result["trough"]), (result["latest_period"], result["latest"])])
    return {"skills": {"rows": [
        test("Can read a Class 2 story", "std5_read_std2"), test("Can do division", "std5_division"),
    ]}}


def government(found: dict, _: dict, __: dict) -> dict:
    scores = found["G3"]["indicators"].values()
    vacancies, appeals = found["G1"]["judge_vacancy_rate_pct"], found["G1"]["cic_pending"]
    return {
        "scores": {"rows": [
            row(item["name"], [(CALENDAR_DECADES[0], item["india_earlier_decade_average"])],
                [(CALENDAR_DECADES[1], item["india_later_decade_average"])], "") for item in scores
        ]},
        "changes": {
            "head": ["Change in points", "India", "Typical other country"],
            "table": [[item["name"], to(item["india_decade_shift"], 1), to(item["peer_median_decade_shift"], 1)]
                      for item in scores],
        },
        "vacancies": {"rows": [
            row("Judges’ posts that are empty", [("2014", vacancies["2014"])], [("2024", vacancies["2024"])]),
            row("Information appeals waiting", [], [("2015", appeals["2015"]), ("2026", appeals["2026"])], "", 0),
        ]},
    }


def air(found: dict, _: dict, names: dict) -> dict:
    dust = found["R1"]
    first, last = str(dust["baseline_year"]), str(dust["scored_year"])
    changes = {"IND": dust["india_change"], **dust["peer_changes"]}
    return {
        "dust": {"rows": [
            row("Fine dust in the air", [(first, dust["india_baseline"])], [(last, dust["india_latest"])], " µg"),
        ]},
        "countries": {
            "head": [f"Change from {first} to {last}", "µg per cubic metre"],
            "table": [[names[code], to(value, 1)]
                      for code, value in sorted(changes.items(), key=lambda item: item[1])],
        },
    }


HANDBOOK = "Reserve Bank of India, Handbook of Statistics"
STATES_HANDBOOK = "Reserve Bank of India, Handbook of Statistics on Indian States"
LABOUR_SURVEY = "Statistics ministry, labour force surveys"
FAMILY_SURVEY = "National Family Health Survey"
CENSUS_OFFICE = "Registrar General of India, Sample Registration System"

# chapter: (figures, findings it reports, series behind its figures)
CHAPTERS = {
    "prices": (prices, ["E6"], {
        "rbi_hbs.cpi_annual": HANDBOOK,
        "mospi.cpi_monthly": "Statistics ministry, consumer prices",
        "rbi_states.rural_wages": STATES_HANDBOOK,
        "wdi.FP.CPI.TOTL.ZG": "World Bank, consumer prices",
    }),
    "government-money": (government_money, ["E2", "E7", "E10"], {
        "budget_cga.deficits": "Union Budget",
        "rbi_hbs.centre_fiscal_ratios": HANDBOOK,
        "rbi_subscription.fiscal": "Reserve Bank of India, central government accounts",
    }),
    "work-and-pay": (work, ["E5", "E11", "E12", "E4", "E3"], {
        "mospi.plfs_participation": LABOUR_SURVEY,
        "mospi.plfs_job_quality": f"{LABOUR_SURVEY}, job tables",
        "rbi_states.rural_wages": STATES_HANDBOOK,
        "mospi_nas.hbs_t2_vintages": "Statistics ministry, national accounts",
        "gstn.taxpayer_base": "Goods and Services Tax Network",
        "epfo.net_payroll": "Employees’ Provident Fund Organisation",
    }),
    "health": (health, ["D4", "D5", "D6", "D7", "D8"], {
        "orgi.srs_primary_vitals": f"{CENSUS_OFFICE}, births and deaths",
        "orgi.srs_life_expectancy": f"{CENSUS_OFFICE}, life tables",
        "nfhs.key_indicators": FAMILY_SURVEY,
        "nfhs.government_facility_use": f"{FAMILY_SURVEY}, final report",
        "wdi.SH.XPD.GHED.GD.ZS": "World Bank, government health spending",
    }),
    "learning": (learning, ["D3c"], {"aser.rural_learning": "ASER Centre"}),
    "government": (government, ["G3", "G1"], {
        "wdi.GOV_WGI_CC.SC": "World Bank, Worldwide Governance Indicators",
        "justice.institutional_capacity": "Department of Justice and Central Information Commission",
    }),
    "air": (air, ["R1"], {"wdi.EN.ATM.PM25.MC.M3": "World Bank, fine dust"}),
}


def build_chapters(dashboard: dict, world: dict) -> dict:
    verdicts = {verdict["id"]: verdict for verdict in dashboard["verdicts"]}
    found = {id_: verdict["statistics"] for id_, verdict in verdicts.items()}
    fixed = {metric["id"]: metric for metric in dashboard["two_decades"]["metrics"]}
    catalog = {entry["series_id"]: entry for entry in dashboard["catalog"]}
    names = {country["iso"]: country["name"] for country in world["countries"]}

    def source(key: str, name: str) -> dict:
        url = catalog[key]["source_url"]
        if key.startswith("wdi."):
            url = f"https://data.worldbank.org/indicator/{key.removeprefix('wdi.')}"
        return {"name": name, "url": url, "accessed": catalog[key]["access_date"]}

    return {
        id_: {
            "figures": figures(found, fixed, names),
            "findings": {key: {"verdict": verdicts[key]["verdict"], "confidence": verdicts[key]["confidence"]}
                         for key in findings},
            "sources": [source(key, name) for key, name in sources.items()],
        }
        for id_, (figures, findings, sources) in CHAPTERS.items()
    }


def unanswered(dashboard: dict) -> list[str]:
    return [verdict["id"] for verdict in dashboard["verdicts"] if verdict["verdict"] == "Data insufficient"]
