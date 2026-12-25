"""Prepare the dashboard page from dashboard.json and the world figures.

A measure can have several runs. A new run starts where the publisher changed the base
year, survey or definition, and changes are only calculated within one run.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import world_data
from questions import QUESTIONS, answer, picture

DATA = Path(__file__).resolve().parents[1] / "src" / "data"
OUTPUT = DATA / "overview.json"

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
YEARS_BACK = 10
NFHS_YEARS = {3: "2005-06", 4: "2015-16", 5: "2019-21", 6: "2023-24"}

# Listed in the order the dashboard shows them.
GROUPS = [
    ("economy", "Prices and growth"),
    ("finance", "Government and banks"),
    ("health", "Health"),
    ("education", "Education"),
    ("work", "Jobs and pay"),
    ("living", "Home"),
    ("society", "People and safety"),
    ("environment", "Energy and nature"),
]


PUBLISHERS = {
    "mospi": "Ministry of Statistics and Programme Implementation",
    "mospi_nas": "Ministry of Statistics and Programme Implementation",
    "rbi_subscription": "Reserve Bank of India",
    "rbi_hbs": "Reserve Bank of India",
    "rbi_states": "Labour Bureau, published by the Reserve Bank of India",
    "gst": "Goods and Services Tax Network",
    "budget_cga": "Union Budget",
    "orgi": "Registrar General of India, Sample Registration System",
    "nfhs": "National Family Health Survey",
    "nha": "National Health Accounts",
    "aser": "ASER Centre",
    "niti": "NITI Aayog",
    "udise": "Ministry of Education, UDISE+",
}


def fiscal_year(fy: int) -> str:
    return f"{fy - 1}-{fy % 100:02d}"


def by_fy(rows: list[dict], field: str = "value") -> list[tuple]:
    return sorted((row["fy"], fiscal_year(row["fy"]), row[field]) for row in rows)


def by_month(rows: list[dict], field: str) -> list[tuple]:
    """Read the month from `date`, or from `year` and `month_number`."""
    points = []
    for row in rows:
        year, month = (
            map(int, row["date"].split("-")) if "date" in row
            else (int(row["year"]), int(row["month_number"]))
        )
        points.append((round(year + (month - 1) / 12, 4), f"{MONTHS[month - 1]} {year}", row[field]))
    return sorted(points, key=lambda point: point[0])


def by_day(rows: list[dict], field: str) -> list[tuple]:
    points = []
    for row in rows:
        day = date.fromisoformat(row["date"])
        when = day.year + (day.timetuple().tm_yday - 1) / 366
        points.append((round(when, 4), f"{day.day} {MONTHS[day.month - 1]} {day.year}", row[field]))
    return sorted(points)


def by_quarter(rows: list[dict], field: str) -> list[tuple]:
    """Read a quarter of the financial year, such as 2026-27:Q2 for July to September 2026."""
    points = []
    for row in rows:
        quarter = int(row["period"][-1])
        year, start = int(row["period"][:4]) + quarter // 4, quarter * 3 % 12
        label = f"{MONTHS[start]} to {MONTHS[start + 2]} {year}"
        points.append((round(year + start / 12, 4), label, row[field]))
    return sorted(points)


def where(rows: list[dict], **match) -> list[dict]:
    return [row for row in rows if all(row[key] == value for key, value in match.items())]


def national(series: dict, catalog: dict) -> list[dict]:
    """The measures that come from Indian publishers."""
    def measure(id_, group, title, what, unit, runs, source, **extra):
        entry = catalog[source]
        return {
            "id": id_, "group": group, "title": title, "what": what, "unit": unit,
            "runs": runs, "source": PUBLISHERS[source.split(".")[0]], "sourceUrl": entry["source_url"],
            "accessed": entry["access_date"], **extra,
        }

    def vital(metric):
        rows = where(series["srs_vitals"], metric=metric, sex="total")
        return sorted((row["end_year"], row["period"], row["value"]) for row in rows)

    def school(metric):
        rows = where(series["schools"], metric=metric)
        return sorted((int(row["period"][:4]) + 1, row["period"], row["value"]) for row in rows)

    growth = series["gdp_growth"]
    plfs = series["plfs_current"]
    jobless = [row for row in where(plfs, metric="unemployment_rate", frequency="monthly", gender="person")]
    months = {name: number for number, name in enumerate(MONTHS, 1)}
    jobless = [{**row, "month_number": months[row["month"]]} for row in jobless]
    gst = series["gst"]
    out_of_pocket = {
        row["fy"]: row for row in where(series["nha_financing"], indicator_slug="oope_pct_the")
    }
    youth = where(series["plfs_youth"], gender="person", sector="rural + urban")
    pay = sorted((row["year"], str(row["year"]), row["value"])
                 for row in where(series["plfs_pay"], gender="person", sector="rural + urban"))
    food = where(series["cpi_legacy_national"], measure="food", sector="Combined")
    food_now = where(series["cpi_2024_national"], division="Food and beverages", sector="Combined")
    quarters = series["gdp_quarterly_growth"]
    women = where(series["plfs_participation"], metric="lfpr", sex="female", category="15+")
    women_now = where(plfs, metric="lfpr", frequency="annual", gender="female")

    return [
        measure(
            "gdp-growth", "economy", "Economic growth",
            "How much more the economy produced than the year before, after removing price rises.",
            "%", [by_fy(where(growth, base_year="2011-12"), "growth_pct"),
                  by_fy(where(growth, base_year="2022-23"), "growth_pct")],
            "mospi_nas.gdp_2022_23_base", decimals=1, provisional=True,
            breakNote="The line is split where the ministry moved to a newer method, with 2022-23 as its base year.",
        ),
        measure(
            "quarterly-growth", "economy", "Economic growth by quarter",
            "How much more the economy produced in three months than in the same months a year earlier.",
            "%", [by_quarter([r for r in where(quarters, base_year="2011-12") if r["period"] < "2023-24"], "growth_pct"),
                  by_quarter(where(quarters, base_year="2022-23"), "growth_pct")],
            "mospi_nas.gdp_quarterly_growth", decimals=1, provisional=True,
            breakNote="The line is split where the ministry moved to a newer method, with 2022-23 as its base year.",
        ),
        measure(
            "inflation", "economy", "Inflation",
            "How much more a typical basket of goods and services cost than a year earlier.",
            "%", [by_month(series["cpi"], "inflation_yoy"),
                  by_month([r for r in series["cpi_current"] if r["growth_yoy"] is not None], "growth_yoy")],
            "mospi.cpi_2024_current", decimals=2, provisional=True,
            breakNote="The line is split where a new basket, with 2024 as its base year, replaced the old one in January 2026.",
        ),
        measure(
            "food-prices", "economy", "Rise in food prices",
            "How much more a typical basket of food and drinks cost than a year earlier.",
            "%", [by_month([r for r in rows if r["inflation_yoy"] is not None], "inflation_yoy")
                  for rows in (food, food_now)],
            "mospi.cpi_2024_full", decimals=2, provisional=True,
            breakNote="The line is split where a new basket, with 2024 as its base year, replaced the old one in January 2026.",
        ),
        measure(
            "industrial-output", "economy", "Industrial output growth",
            "Change in what factories, mines and power plants produced, against the same month a year earlier.",
            "%", [by_month([r for r in series["iip_current"]
                            if r["frequency"] == "monthly" and r["growth_yoy"] is not None], "growth_yoy")],
            "mospi.iip_2022_23_current", decimals=1, provisional=True,
        ),
        measure(
            "upi", "economy", "UPI payments",
            "Payments made through India’s instant mobile payment system in a month.",
            "crore payments",
            [[(t, label, value / 100) for t, label, value in by_month(series["rbi_upi"], "volume_lakh")]],
            "rbi_subscription.upi", decimals=0, relative=True,
        ),
        measure(
            "reserves", "economy", "Foreign exchange reserves",
            "Foreign currency, gold and IMF assets held by the Reserve Bank.",
            "US$ billion",
            [[(t, label, value / 1000) for t, label, value
              in by_day(series["rbi_forex_weekly"], "total_usd_mn")]],
            "rbi_subscription.reserves", decimals=1, relative=True,
        ),
        measure(
            "gst", "finance", "GST collected",
            "Goods and Services Tax collected in the month, before refunds.",
            "₹ lakh crore",
            [[(t, label, value / 1e5) for t, label, value in by_month(rows, "gross_crore")]
             for rows in ([r for r in gst if r["date"] < "2025-11"], [r for r in gst if r["date"] >= "2025-11"])],
            "gst.monthly_gross", decimals=2, relative=True, provisional=True,
            breakNote="The line is split in November 2025. Collections before then included a compensation cess, which has since ended.",
        ),
        measure(
            "fiscal-deficit", "finance", "Central government deficit",
            "How much more the central government spent than it received, not counting borrowing.",
            "% of GDP", [by_fy(where(series["deficit"], estimate="actual"))],
            "budget_cga.deficits", decimals=1,
        ),
        measure(
            "government-debt", "finance", "Central government debt",
            "What the central government owes, compared with the size of the economy.",
            "% of GDP", [by_fy(series["union_debt_to_gdp"], "union_debt_pct_gdp")],
            "rbi_hbs.govt_debt_ratios", decimals=1,
        ),
        measure(
            "bad-loans", "finance", "Bad loans at banks",
            "Loans that borrowers have stopped repaying, as a share of all bank lending.",
            "% of loans",
            [by_fy(where(series["rbi_asset_quality"], bank_group="Scheduled Commercial Banks",
                         metric="gross_npa_ratio"))],
            "rbi_subscription.asset_quality", decimals=1,
        ),
        measure(
            "unemployment", "work", "Unemployment",
            "People looking for work in the past week, as a share of those working or looking.",
            "% of workforce", [by_month(jobless, "value")],
            "mospi.plfs_current", decimals=1,
        ),
        measure(
            "youth-unemployment", "work", "Unemployment among young people",
            "People aged 15 to 29 looking for work in the past week, as a share of those working or looking.",
            "% of young workforce", [by_month(youth, "value")],
            "mospi.plfs_youth", decimals=1,
        ),
        measure(
            "monthly-pay", "work", "Monthly pay in regular jobs",
            "Average earnings of people with a regular wage or salary. Price rises are not removed.",
            "₹ a month",
            [[point for point in pay if point[0] < 2025], [point for point in pay if point[0] >= 2025]],
            "mospi.plfs_yearly_pay", decimals=0, relative=True,
            breakNote="The line is split where the survey was redesigned in 2025.",
        ),
        measure(
            "women-in-work", "work", "Women working or looking for work",
            "Women aged 15 and over who had a job or wanted one during the year.",
            "% of women",
            [sorted((r["round_end_year"], r["round"], r["value"]) for r in women if r["instrument"] == "NSS-EUS"),
             sorted((r["round_end_year"], r["round"], r["value"]) for r in women if r["instrument"] == "PLFS"),
             [(r["year"], str(r["year"]), r["value"]) for r in women_now]],
            "mospi.plfs_current", decimals=1,
            breakNote="The line is split where the survey was replaced in 2017 and redesigned in 2025.",
        ),
        measure(
            "farm-wages", "work", "Farm wages after inflation",
            "Average daily pay for men in farm work, adjusted for rural prices.",
            "index, 2014-15 = 100", [by_fy(series["rural_wages_real"], "agricultural_real")],
            "rbi_states.rural_wages", decimals=1, relative=True,
        ),
        measure(
            "infant-deaths", "health", "Infant deaths",
            "Babies who die before their first birthday.",
            "per 1,000 births", [vital("infant_mortality_rate")],
            "orgi.srs_primary_vitals", decimals=0,
        ),
        measure(
            "maternal-deaths", "health", "Mothers’ deaths",
            "Women who die from causes linked to pregnancy or childbirth.",
            "per 1 lakh births", [vital("maternal_mortality_ratio")],
            "orgi.srs_primary_vitals", decimals=0,
        ),
        measure(
            "life-expectancy", "health", "Life expectancy",
            "Years a baby born now would live if today’s death rates stayed the same.",
            "years", [vital("life_expectancy")],
            "orgi.srs_life_expectancy", decimals=1,
        ),
        measure(
            "child-stunting", "health", "Children too short for their age",
            "Children under five whose height shows long-term undernutrition.",
            "% of children",
            [sorted((2000 + int(r["fieldwork"][-2:]), NFHS_YEARS[r["round"]], round(r["value_pct"], 1))
                    for r in where(series["nfhs_nutrition"], metric="stunting", state="All India", sector="Combined"))],
            "nfhs.nutrition", decimals=1, provisional=True,
        ),
        measure(
            "out-of-pocket", "health", "Health costs paid by families",
            "Share of all health spending that households pay themselves.",
            "% of health spending", [by_fy(list(out_of_pocket.values()))],
            "nha.financing_indicators", decimals=1,
        ),
        measure(
            "reading", "education", "Children who can read a simple story",
            "Rural children in Class 5 who can read a Class 2 text.",
            "% of children",
            [sorted((int(r["period"]), r["period"], r["value"])
                    for r in where(series["education"], metric="std5_read_std2"))],
            "aser.rural_learning", decimals=1,
        ),
        measure(
            "school-retention", "education", "Pupils who stay until Class 12",
            "Pupils still in school at the end of secondary, out of those who started Class 1.",
            "% of pupils", [school("retention_secondary")],
            "udise.national_trends", decimals=1,
        ),
        measure(
            "school-internet", "education", "Schools with internet",
            "Schools that report having an internet connection.",
            "% of schools", [school("schools_internet")],
            "udise.national_trends", decimals=1,
        ),
        measure(
            "poverty", "living", "People in multidimensional poverty",
            "People who lack several basics at once, such as schooling, nutrition, fuel or a toilet.",
            "% of people",
            [sorted((int(r["period"][:4]), r["period"], r["value"]) for r in
                    where(series["context_social"], metric="multidimensional_poverty_headcount"))],
            "niti.multidimensional_poverty", decimals=1,
        ),
    ]


# code: (id, group, title, what, unit, decimals)
WORLD = {
    "NY.GDP.PCAP.KD": ("output-per-person", "economy", "Output per person",
                       "The size of the economy divided by the population, after removing price rises.",
                       "US$ at 2015 prices", 0),
    "NE.GDI.TOTL.ZS": ("investment", "economy", "Investment",
                       "Spending on buildings, machines, roads and stocks of goods.", "% of GDP", 1),
    "NE.EXP.GNFS.ZS": ("exports", "economy", "Exports",
                       "Goods and services sold to other countries.", "% of GDP", 1),
    "NV.IND.MANF.ZS": ("manufacturing", "economy", "Manufacturing",
                       "What factories and workshops add to the economy.", "% of GDP", 1),
    "BX.KLT.DINV.WD.GD.ZS": ("foreign-investment", "economy", "Foreign investment",
                             "Money that foreign companies put into businesses in India, minus what they took out.",
                             "% of GDP", 1),
    "BX.TRF.PWKR.DT.GD.ZS": ("money-from-abroad", "economy", "Money sent home from abroad",
                             "Money sent to families in India, and pay earned abroad for a short time.",
                             "% of GDP", 1),
    "AG.YLD.CREL.KG": ("grain-harvest", "economy", "Grain harvest",
                       "Rice, wheat, maize and other grains harvested from each hectare of land.",
                       "kg per hectare", 0),
    "SL.AGR.EMPL.ZS": ("farm-jobs", "work", "Workers in farming",
                       "Estimated share of working people whose job is in farming, forestry or fishing.",
                       "% of workers", 1),
    "SE.XPD.TOTL.GD.ZS": ("education-spending", "education", "Government spending on education",
                          "Spending by central, state and local governments.", "% of GDP", 1),
    "SH.XPD.GHED.GD.ZS": ("health-spending", "health", "Government spending on health",
                          "Spending by central, state and local governments.", "% of GDP", 1),
    "SH.IMM.IDPT": ("vaccination", "health", "Vaccinated children",
                    "One-year-olds who had three doses of the vaccine against diphtheria, whooping cough and tetanus.",
                    "% of children", 0),
    "SH.ANM.ALLW.ZS": ("anaemia", "health", "Women with anaemia",
                       "Estimated share of women aged 15 to 49 with too little haemoglobin in their blood.",
                       "% of women", 1),
    "SN.ITK.DEFC.ZS": ("undernourishment", "health", "People who do not get enough food",
                       "Estimated share of people who regularly eat less than a healthy life needs.",
                       "% of people", 1),
    "GB.XPD.RSDV.GD.ZS": ("research", "education", "Spending on research",
                          "Public and private spending on research and development.", "% of GDP", 2),
    "SH.TBS.INCD": ("tuberculosis", "health", "New tuberculosis cases",
                    "Estimated new and relapse cases in a year.", "per 1 lakh people", 0),
    "SE.ADT.LITR.ZS": ("literacy", "education", "Adults who can read and write",
                       "People aged 15 and over who can read and write a short statement.",
                       "% of adults", 1),
    "SE.SEC.ENRR": ("secondary-school", "education", "Secondary school enrolment",
                    "Pupils of any age in secondary school, against the number of secondary-age children.",
                    "% (gross)", 1),
    "SE.TER.ENRR": ("college", "education", "College enrolment",
                    "Students of any age in higher education, against the number of college-age people.",
                    "% (gross)", 1),
    "EG.ELC.ACCS.ZS": ("electricity", "living", "Homes with electricity",
                       "People living in a home with an electricity supply.", "% of people", 1),
    "SH.STA.BASS.ZS": ("sanitation", "living", "Basic toilets",
                       "People with a hygienic toilet that is not shared with other households.",
                       "% of people", 1),
    "SH.H2O.BASW.ZS": ("drinking-water", "living", "Basic drinking water",
                       "People with a protected water source within a 30-minute round trip.",
                       "% of people", 1),
    "EG.CFT.ACCS.ZS": ("clean-cooking", "living", "Clean cooking fuel",
                       "People who cook mainly with gas, electricity or another clean fuel.",
                       "% of people", 1),
    "IT.NET.USER.ZS": ("internet", "living", "People using the internet",
                       "People who used the internet in the past three months.", "% of people", 1),
    "FX.OWN.TOTL.ZS": ("bank-accounts", "living", "Adults with an account",
                       "People aged 15 and over with a bank or mobile-money account.", "% of adults", 1),
    "EN.ATM.PM25.MC.M3": ("air-pollution", "environment", "Fine dust in the air",
                          "Average yearly exposure to PM2.5, particles small enough to enter the lungs.",
                          "µg per cubic metre", 1),
    "EG.ELC.RNEW.ZS": ("renewables", "environment", "Electricity from renewables",
                       "Share of electricity made from water, wind, sun and other renewable sources.",
                       "% of electricity", 1),
    "EN.GHG.CO2.PC.CE.AR5": ("carbon", "environment", "Carbon dioxide per person",
                             "Emissions from fuel and industry divided by the population.",
                             "tonnes a year", 2),
    "EG.USE.ELEC.KH.PC": ("electricity-use", "environment", "Electricity used per person",
                          "Electricity used by homes, farms, offices and factories, divided by the population.",
                          "units (kWh) a year", 0),
    "EG.ELC.LOSS.ZS": ("electricity-losses", "environment", "Electricity lost in supply",
                       "Electricity that is made but lost in the wires or stolen on the way to users.",
                       "% of electricity", 1),
    "AG.LND.FRST.ZS": ("forest", "environment", "Forest area",
                       "Land under natural or planted trees, not counting orchards and city parks.",
                       "% of land", 1),
    "VC.IHR.PSRC.P5": ("homicides", "society", "Homicides",
                       "People killed on purpose by another person.", "per 1 lakh people", 2),
    "SG.GEN.PARL.ZS": ("women-in-parliament", "society", "Women in the Lok Sabha",
                       "Share of seats in the lower house of parliament held by women.", "% of seats", 1),
    "SP.POP.TOTL": ("population", "society", "Population",
                    "Estimated number of people living in India in the middle of the year.", "crore people", 1),
    "SP.DYN.TFRT.IN": ("births-per-woman", "society", "Births per woman",
                       "Children a woman would have in her life at today’s birth rates.", "children", 2),
    "SP.URB.TOTL.IN.ZS": ("urban", "society", "People living in towns and cities",
                          "Share of the population living in places classed as urban.", "% of people", 1),
}


# Measures whose change is given in per cent, because the figure itself is not a share.
RELATIVE = {"NY.GDP.PCAP.KD", "SP.POP.TOTL", "EG.USE.ELEC.KH.PC", "AG.YLD.CREL.KG"}
# Divide the published figure by this to get the unit shown.
SCALES = {"SP.POP.TOTL": 1e7}


def international(metrics: dict) -> list[dict]:
    """The measures that come from the World Bank."""
    rows = []
    for code, (id_, group, title, what, unit, decimals) in WORLD.items():
        metric = metrics[code]
        points = [(year, str(year), value / SCALES.get(code, 1)) for year, value in metric["series"]["IND"] if value is not None]
        rows.append({
            "id": id_, "group": group, "title": title, "what": what, "unit": unit,
            "runs": [points], "decimals": decimals, "relative": code in RELATIVE,
            "source": f"World Bank, {metric['dataset']}", "sourceUrl": f"https://data.worldbank.org/indicator/{code}?locations=IN",
            "accessed": metric["fetched"], "world": code,
        })
    return rows


def change(run: list, decimals: int, relative: bool) -> dict | None:
    """Compare the newest value with an earlier one in the same run.

    Monthly and weekly figures use a year earlier, or the previous figure when the run is
    shorter. Yearly figures use about ten years earlier.
    """
    latest = run[-1]
    earlier = [point for point in run[:-1] if point[2] is not None]
    if not earlier:
        return None
    frequent = len(run) > 1 and run[-1][0] - run[-2][0] < 0.5
    target = latest[0] - (1 if frequent else YEARS_BACK)
    base = min(earlier, key=lambda point: abs(point[0] - target))
    if frequent and abs(base[0] - target) > 0.05:
        base = earlier[-1]
    if relative:
        amount, unit = round((latest[2] / base[2] - 1) * 100, 1), "%"
    else:
        amount, unit = round(round(latest[2], decimals) - round(base[2], decimals), decimals), "points"
    return {"amount": amount, "kind": unit, "since": base[1], "from": base[2]}


def build() -> dict:
    dashboard = json.loads((DATA / "dashboard.json").read_text())
    world = world_data.load()
    catalog = {entry["series_id"]: entry for entry in dashboard["catalog"]}
    measures = national(dashboard["series"], catalog) + international(world["metrics"])
    order = [group for group, _ in GROUPS]
    questions = list(QUESTIONS)
    measures.sort(key=lambda row: (order.index(row["group"]), questions.index(row["id"])))
    for row in measures:
        row["runs"] = [
            [[when, label, None if value is None else round(value, 6)] for when, label, value in run]
            for run in row["runs"]
        ]
        row["latest"] = row["runs"][-1][-1]
        row["change"] = change(row["runs"][-1], row["decimals"], row.pop("relative", False))
        row["question"] = QUESTIONS[row["id"]].text
        row["answer"] = answer(row)
        row["picture"] = picture(row)
    return {
        "generated": max(row["accessed"] for row in measures),
        "groups": [{"id": group, "label": label} for group, label in GROUPS],
        "measures": measures,
        # Wording that a later figure could need, so that it is translated in time.
        "otherAnswers": [text for row in QUESTIONS.values() for text in (row.answer, row.almost_all, row.fall)
                         if text and text not in {measure["answer"]["text"] for measure in measures}],
    }


def main() -> None:
    OUTPUT.write_text(json.dumps(build(), ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"Wrote {OUTPUT.name} ({OUTPUT.stat().st_size / 1024:.0f} KiB)")


if __name__ == "__main__":
    main()
