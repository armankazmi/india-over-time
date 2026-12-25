"""Download World Bank and IMF series for the world page.

    python frontend/scripts/fetch_world.py              # every measure
    python frontend/scripts/fetch_world.py wdi wgi weo  # only these publishers' releases
    python frontend/scripts/fetch_world.py SH.MED.PHYS.ZS  # only this measure

Covers every country the World Bank lists, the world and the lower-middle-income group.
Values are saved as published.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import world_data

PEERS = {
    "IND": "India",
    "CHN": "China",
    "IDN": "Indonesia",
    "VNM": "Vietnam",
    "BGD": "Bangladesh",
    "BRA": "Brazil",
    "ZAF": "South Africa",
}

WDI = {
    "NY.GDP.MKTP.KD.ZG": ("GDP growth", "% y/y, constant prices"),
    "FP.CPI.TOTL.ZG": ("CPI inflation", "% y/y"),
    "NV.IND.MANF.ZS": ("Manufacturing share of GDP", "% of GDP"),
    "GC.TAX.TOTL.GD.ZS": ("Tax revenue", "% of GDP"),
    "SL.UEM.TOTL.ZS": ("Unemployment rate (ILO modeled)", "% of labour force"),
    "SH.XPD.GHED.GD.ZS": ("Government health expenditure", "% of GDP"),
    "SE.XPD.TOTL.GD.ZS": ("Government education expenditure", "% of GDP"),
    "EN.ATM.PM25.MC.M3": ("PM2.5 exposure", "micrograms per cubic metre"),
    "EG.ELC.RNEW.ZS": ("Renewable electricity output share", "% of generation"),
    "GOV_WGI_CC.SC": ("Control of corruption", "governance score (0–100)"),
    "GOV_WGI_GE.SC": ("Government effectiveness", "governance score (0–100)"),
    "GOV_WGI_PV.SC": ("Political stability", "governance score (0–100)"),
    "GOV_WGI_RL.SC": ("Rule of law", "governance score (0–100)"),
    "GOV_WGI_RQ.SC": ("Regulatory quality", "governance score (0–100)"),
    "GOV_WGI_VA.SC": ("Voice and accountability", "governance score (0–100)"),

    # Not added: SI.POV.GINI mixes income and consumption surveys, SE.PRM.CMPT.ZS
    # lacks one peer, and SE.COM.DURS records a law rather than an outcome.
    "SP.DYN.LE00.IN": ("Life expectancy at birth", "years"),
    "SP.DYN.IMRT.IN": ("Infant mortality", "per 1,000 live births"),
    "SH.DYN.MORT": ("Under-five mortality", "per 1,000 live births"),
    "SH.STA.MMRT": ("Maternal mortality", "per 100,000 live births"),
    "SH.XPD.OOPC.CH.ZS": ("Out-of-pocket health spending", "% of health spending"),
    "SH.STA.STNT.ZS": ("Child stunting", "% of children under five"),
    "SE.ADT.LITR.ZS": ("Adult literacy", "% of people aged 15+"),
    "SE.SEC.ENRR": ("Secondary school enrolment", "% gross"),
    "SE.TER.ENRR": ("College and university enrolment", "% gross"),
    "SP.DYN.TFRT.IN": ("Fertility rate", "births per woman"),
    "SH.TBS.INCD": ("New tuberculosis cases", "per 100,000 people"),
    "SH.IMM.IDPT": ("Children vaccinated with DPT", "% of children aged 12-23 months"),
    "SH.ANM.ALLW.ZS": ("Anaemia among women", "% of women aged 15-49"),
    "SN.ITK.DEFC.ZS": ("Undernourishment", "% of population"),
    "SP.POP.TOTL": ("Population", "people"),

    "NY.GDP.PCAP.KD": ("Output per person", "constant 2015 US$"),
    "NE.GDI.TOTL.ZS": ("Investment", "% of GDP"),
    "NE.EXP.GNFS.ZS": ("Exports", "% of GDP"),
    "SL.TLF.CACT.FE.ZS": ("Female labour-force participation", "% of women aged 15+"),
    "IT.NET.USER.ZS": ("People using the internet", "% of population"),
    "AG.YLD.CREL.KG": ("Cereal yield", "kg per hectare"),
    "GB.XPD.RSDV.GD.ZS": ("Research and development spending", "% of GDP"),
    "BX.TRF.PWKR.DT.GD.ZS": ("Money sent home from abroad", "% of GDP"),
    "BX.KLT.DINV.WD.GD.ZS": ("Foreign direct investment", "% of GDP"),
    "SL.AGR.EMPL.ZS": ("Employment in agriculture (ILO modeled)", "% of employment"),

    "EN.GHG.CO2.PC.CE.AR5": ("Carbon dioxide per person", "tonnes a year"),
    "EG.USE.PCAP.KG.OE": ("Energy use per person", "kg of oil equivalent"),
    "EG.USE.ELEC.KH.PC": ("Electricity use per person", "kWh a year"),
    "EG.ELC.LOSS.ZS": ("Electricity lost in supply", "% of output"),
    "AG.LND.FRST.ZS": ("Forest area", "% of land area"),

    "EG.ELC.ACCS.ZS": ("Access to electricity", "% of population"),
    "SH.H2O.BASW.ZS": ("Basic drinking water", "% of population"),
    "SH.STA.BASS.ZS": ("Basic sanitation", "% of population"),
    "EG.CFT.ACCS.ZS": ("Clean fuels for cooking", "% of population"),
    "FX.OWN.TOTL.ZS": ("Adults with a bank or mobile-money account", "% of people aged 15+"),
    "SP.URB.TOTL.IN.ZS": ("People living in towns and cities", "% of population"),

    "SG.GEN.PARL.ZS": ("Women in the national parliament", "% of seats"),
    "VC.IHR.PSRC.P5": ("Homicides", "per 100,000 people"),

    # Military spending is not added: its publisher does not allow open reuse.
    "NY.GDP.MKTP.CD": ("Size of the economy", "current US$"),
    "NY.GDP.PCAP.PP.KD": ("Output per person at purchasing power parity", "constant 2021 international $"),
    "NE.IMP.GNFS.ZS": ("Imports", "% of GDP"),
    "NV.AGR.TOTL.ZS": ("Agriculture share of GDP", "% of GDP"),
    "NV.SRV.TOTL.ZS": ("Services share of GDP", "% of GDP"),
    "NY.GNS.ICTR.ZS": ("Gross savings", "% of GDP"),
    "TX.VAL.TECH.MF.ZS": ("High-technology exports", "% of manufactured exports"),
    "FI.RES.TOTL.CD": ("Total reserves, including gold", "current US$"),
    "FS.AST.PRVT.GD.ZS": ("Credit to the private sector", "% of GDP"),
    "FB.AST.NPER.ZS": ("Bank non-performing loans", "% of total loans"),

    "SH.MED.PHYS.ZS": ("Physicians", "per 1,000 people"),
    "SH.MED.NUMW.P3": ("Nurses and midwives", "per 1,000 people"),
    "SH.MED.BEDS.ZS": ("Hospital beds", "per 1,000 people"),
    "SH.STA.BRTC.ZS": ("Births attended by skilled health staff", "% of births"),
    "SH.DYN.NMRT": ("Neonatal mortality", "per 1,000 live births"),
    "SH.IMM.MEAS": ("Children vaccinated against measles", "% of children aged 12-23 months"),
    "SH.STA.WAST.ZS": ("Child wasting", "% of children under five"),
    "SH.STA.OWAD.ZS": ("Overweight adults", "% of adults"),
    "SH.PRV.SMOK": ("Current tobacco use", "% of adults"),
    "SH.XPD.CHEX.GD.ZS": ("Current health expenditure", "% of GDP"),

    "SE.PRM.ENRL.TC.ZS": ("Pupils per teacher in primary school", "pupils per teacher"),
    "SE.ADT.LITR.FE.ZS": ("Adult literacy among women", "% of women aged 15+"),
    "SE.ADT.1524.LT.ZS": ("Youth literacy", "% of people aged 15-24"),
    "SE.SEC.CMPT.LO.ZS": ("Lower secondary completion", "% of the relevant age group"),
    "SE.TER.CUAT.BA.ZS": ("Adults with a bachelor's degree or higher", "% of people aged 25+"),

    "SL.UEM.1524.ZS": ("Youth unemployment (ILO modeled)", "% of labour force aged 15-24"),
    "SL.UEM.NEET.ZS": ("Young people not in work, school or training", "% of people aged 15-24"),
    "SL.TLF.CACT.MA.ZS": ("Male labour-force participation", "% of men aged 15+"),
    "SL.EMP.SELF.ZS": ("Self-employment (ILO modeled)", "% of employment"),
    "SL.SRV.EMPL.ZS": ("Employment in services (ILO modeled)", "% of employment"),
    "SL.GDP.PCAP.EM.KD": ("Output per worker at purchasing power parity", "constant 2021 PPP $"),

    "SI.POV.DDAY": ("Extreme poverty", "% of people below $3.00 a day, 2021 PPP"),
    "SH.H2O.SMDW.ZS": ("Safely managed drinking water", "% of population"),
    "SH.STA.ODFC.ZS": ("Open defecation", "% of population"),
    "IT.CEL.SETS.P2": ("Mobile phone subscriptions", "per 100 people"),
    "IT.NET.BBND.P2": ("Fixed broadband subscriptions", "per 100 people"),

    "EG.ELC.COAL.ZS": ("Electricity from coal", "% of generation"),
    "EG.IMP.CONS.ZS": ("Net energy imports", "% of energy use"),
    "EN.GHG.ALL.PC.CE.AR5": ("Greenhouse gases per person", "tonnes of CO2 equivalent a year"),
    "EN.GHG.CO2.MT.CE.AR5": ("Carbon dioxide emissions", "million tonnes a year"),
    "ER.LND.PTLD.ZS": ("Protected land", "% of land area"),
    "ER.H2O.FWST.ZS": ("Freshwater withdrawal", "% of available freshwater"),

    "SP.POP.GROW": ("Population growth", "% a year"),
    "SP.POP.0014.TO.ZS": ("Population aged 0-14", "% of population"),
    "SP.POP.65UP.TO.ZS": ("Population aged 65 and over", "% of population"),
    "EN.POP.DNST": ("Population density", "people per square kilometre"),
    "SP.ADO.TFRT": ("Births to teenage women", "per 1,000 women aged 15-19"),
}
# The World Bank adds these up for a group of countries, so its figure is not an average.
TOTALS = {"SP.POP.TOTL", "NY.GDP.MKTP.CD", "FI.RES.TOTL.CD", "EN.GHG.CO2.MT.CE.AR5"}
WORLD = "WLD"
MIDDLE_INCOME = "XN"
GROUP_NAMES = {WORLD: "World", MIDDLE_INCOME: "Lower-middle-income average"}
# The published figures for groups jump between -1% and 15% as countries stop reporting.
NO_GROUP_FIGURES = {"EG.IMP.CONS.ZS"}
# A share of GDP above this is an error. The World Bank holds some figures in currency by
# mistake, such as research spending in Venezuela, and they spoil the group figures too.
# Timor-Leste's tax really passed 100%, because its oil income is not part of its GDP.
HIGHEST_POSSIBLE = {"GB.XPD.RSDV.GD.ZS": 100, "GC.TAX.TOTL.GD.ZS": 200, "FS.AST.PRVT.GD.ZS": 1000}

WEO = {
    "GGXWDG_NGDP": ("General government gross debt", "% of GDP"),
    "GGXCNL_NGDP": ("General government net lending/borrowing", "% of GDP"),
    "BCA_NGDPD": ("Current account balance", "% of GDP"),
    # `rev` comes from a different IMF database. See IMF_DATASETS.
    "NGDP_RPCH": ("Real GDP growth", "% a year"),
    "PCPIPCH": ("CPI inflation, period average", "% a year"),
    "LUR": ("Unemployment rate (national definition)", "% of labour force"),
    "rev": ("General government revenue", "% of GDP"),
}

# DataMapper serves several IMF databases, and `rev` is not from the WEO.
IMF_DATASETS = {"WEO": "IMF World Economic Outlook"}
INDICATOR_META = "https://www.imf.org/external/datamapper/api/v1/indicators"
WDI_META = "https://api.worldbank.org/v2/indicator/{code}?format=json"


def wdi_metadata(code: str) -> dict:
    """Return the World Bank's definition of an indicator, or an empty string."""
    try:
        payload = get_json(WDI_META.format(code=urllib.parse.quote(code, safe=".")))
    except Exception as exc:  # noqa: BLE001 - definitions are optional
        print(f"  metadata unavailable for {code}: {exc}")
        return {}
    rows = payload[1] if len(payload) > 1 else None
    row = (rows or [{}])[0] or {}
    return {
        "officialName": (row.get("name") or "").strip() or None,
        "definition": (row.get("sourceNote") or "").strip() or None,
        "compiledBy": (row.get("sourceOrganization") or "").strip() or None,
        "dataset": ((row.get("source") or {}).get("value") or "").strip() or None,
    }

# Request the full record. The IMF revenue series starts in 1861.
DATE_RANGE = f"1900:{date.today().year}"


def get_json(url: str, attempts: int = 4):
    last = None
    for i in range(attempts):
        try:
            with urllib.request.urlopen(url, timeout=90) as resp:
                raw = resp.read().decode()
            if url.startswith("https://api.worldbank.org") and not raw.lstrip().startswith("["):
                last = raw[:180]
                time.sleep(2 * (i + 1))
                continue
            return json.loads(raw)
        except Exception as exc:  # noqa: BLE001 - retried, then raised
            last = exc
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"Failed {url}: {last}")


INCOME_GROUP = {
    "LMC": "lmic",
    "UMC": "umic",
    "HIC": "hic",
    "LIC": "lic",
}


def load_countries():
    meta, rows = get_json("https://api.worldbank.org/v2/country?format=json&per_page=400")
    if not rows:
        raise RuntimeError(f"empty country list: {meta}")
    names = PEERS | GROUP_NAMES
    income_of = {}
    keep = []
    for row in rows:
        iso = row["id"]
        name = row["name"]
        income = row.get("incomeLevel", {}).get("id")
        region = row.get("region", {}).get("id")
        if region in ("NA", "", None):
            continue
        names[iso] = name
        income_of[iso] = INCOME_GROUP.get(income, "other")
        keep.append(iso)
    keep = sorted({*keep, *GROUP_NAMES})
    countries = []
    for iso in keep:
        if iso in GROUP_NAMES:
            group = "aggregate"
        elif iso == "IND":
            group = "india"
        elif iso in PEERS:
            group = "named"
        else:
            group = income_of.get(iso, "other")
        countries.append({
            "iso": iso,
            "name": names.get(iso, iso),
            "group": group,
            "income": "lmic" if iso == MIDDLE_INCOME else income_of.get(iso, "aggregate"),
        })
    countries.sort(key=lambda row: (0 if row["iso"] == "IND" else 1, row["name"]))
    return countries, names, keep


def iso_of(row: dict) -> str:
    return row.get("countryiso3code") or row.get("country", {}).get("id") or ""


def fetch_wdi(code: str, keep: set[str], names: dict):
    query = urllib.parse.urlencode({
        "format": "json",
        "per_page": "20000",
        "date": DATE_RANGE,
    })
    encoded = urllib.parse.quote(code, safe=".")
    url = f"https://api.worldbank.org/v2/country/all/indicator/{encoded}?{query}"
    payload = get_json(url)
    if len(payload) != 2 or not isinstance(payload[1], list):
        raise RuntimeError(f"WDI {code}: unexpected shape {str(payload)[:200]}")
    series = {}
    for row in payload[1]:
        if row.get("value") is None:
            continue
        iso = iso_of(row)
        if iso not in keep:
            continue
        year = int(row["date"])
        series.setdefault(iso, []).append([year, round(float(row["value"]), 3)])
    for iso in series:
        series[iso].sort()
        names.setdefault(iso, series and payload[1][0]["country"]["value"])
    return series


def fetch_weo(code: str, keep: set[str]):
    """Return the series by country and the first projected year.

    The IMF does not mark projections, so the current year is taken as the first one,
    as in pipeline/sources/weo.py. It is None if the series ends before then.
    """
    payload = get_json(f"https://www.imf.org/external/datamapper/api/v1/{code}")
    values = payload["values"][code]
    series = {}
    last_year = 0
    for iso, years in values.items():
        if iso not in keep:
            continue
        points = []
        for year_str, value in years.items():
            year = int(year_str)
            if value is None:
                continue
            points.append([year, round(float(value), 3)])
        if points:
            points.sort()
            series[iso] = points
            last_year = max(last_year, points[-1][0])
    first_projection = date.today().year
    return series, (first_projection if last_year >= first_projection else None)


def drop_errors(code: str, series: dict) -> None:
    """Leave out published figures that cannot be right."""
    limit = HIGHEST_POSSIBLE.get(code)
    for iso in list(series):
        if limit:
            series[iso] = [point for point in series[iso] if point[1] <= limit]
        if iso in GROUP_NAMES and code in NO_GROUP_FIGURES or not series[iso]:
            del series[iso]
    # Energy figures for groups include a newest year in which few countries have reported.
    if code.startswith("EG."):
        reported = Counter(year for iso, points in series.items() if iso not in GROUP_NAMES for year, _ in points)
        for iso in GROUP_NAMES.keys() & series.keys():
            newest = series[iso][-1][0]
            if 2 * reported[newest] < reported[newest - 1]:
                series[iso].pop()


def release_of(code: str) -> str:
    return "weo" if code in WEO else "wgi" if code.startswith("GOV_WGI_") else "wdi"


def world_bank_metric(code: str, keep: set[str], names: dict) -> dict:
    print("WDI", code)
    name, unit = WDI[code]
    series = fetch_wdi(code, keep, names)
    if code in TOTALS:
        for group in GROUP_NAMES:
            series.pop(group, None)
    else:
        # country/all leaves out income groups, so request this one separately.
        encoded = urllib.parse.quote(code, safe=".")
        query = urllib.parse.urlencode({
            # Years without data count towards the page size. If it is too small, the
            # oldest years are dropped without an error.
            "format": "json", "per_page": "20000", "date": DATE_RANGE,
        })
        rows = get_json(f"https://api.worldbank.org/v2/country/LMC/indicator/{encoded}?{query}")[1]
        points = [[int(row["date"]), round(float(row["value"]), 3)]
                  for row in rows or [] if row.get("value") is not None]
        if points:
            series[MIDDLE_INCOME] = sorted(points)
    drop_errors(code, series)
    return {
        "name": name,
        "unit": unit,
        "source": "World Bank WDI / WGI",
        "series_id": f"wdi.{code}",
        "series": series,
        "publisherMeta": wdi_metadata(code),
    }


def main(wanted: set[str]):
    old_metrics = world_data.load()["metrics"] if world_data.COUNTRIES.exists() else {}
    countries, names, keep = load_countries()
    keep_set = set(keep)
    codes = [code for code in WDI if {code, release_of(code)} & wanted]
    with ThreadPoolExecutor(4) as pool:
        metrics = dict(zip(codes, pool.map(lambda code: world_bank_metric(code, keep_set, names), codes)))
    # Fetch the publisher's definitions in one call.
    try:
        indicator_meta = get_json(INDICATOR_META).get("indicators", {})
    except Exception as exc:  # noqa: BLE001 - definitions are optional
        print("indicator metadata unavailable, continuing without it:", exc)
        indicator_meta = {}
    for code, (name, unit) in WEO.items():
        if not {code, "weo"} & wanted:
            continue
        print("WEO", code)
        series, projection_from = fetch_weo(code, keep_set)
        meta = indicator_meta.get(code, {})
        dataset = meta.get("dataset")
        metrics[code] = {
            "name": name,
            "unit": unit,
            "source": IMF_DATASETS.get(dataset, f"IMF {meta.get('source') or dataset or 'data'}"),
            "series_id": f"weo.{code}",
            "projection_from": projection_from,
            "series": series,
            "publisherMeta": {
                "officialName": meta.get("label"),
                "definition": meta.get("description"),
                "compiledBy": meta.get("source"),
                "unitNote": meta.get("unit"),
            },
        }
    for row in countries:
        row["name"] = names.get(row["iso"], row["name"])
    today = date.today().isoformat()
    for code, metric in metrics.items():
        metric["fetched"] = today
        prior = old_metrics.get(code, {})
        # Keep existing text so that wording does not change on every refresh.
        published = metric.pop("publisherMeta", {}) or {}
        for key in ("officialName", "definition", "compiledBy", "dataset", "scaleNote", "unitNote"):
            if prior.get(key) and not metric.get(key):
                metric[key] = prior[key]
            elif not metric.get(key) and published.get(key):
                metric[key] = published[key]
    world_data.save(countries, metrics)
    print("wrote", len(metrics), "measures for", len(countries), "countries")


if __name__ == "__main__":
    main(set(sys.argv[1:]) or {"wdi", "wgi", "weo"})
