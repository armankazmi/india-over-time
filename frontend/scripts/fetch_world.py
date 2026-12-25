"""Download World Bank and IMF series for the world page.

    python frontend/scripts/fetch_world.py              # every measure
    python frontend/scripts/fetch_world.py wdi wgi weo  # only these publishers' releases

Covers India, the named peers and every lower-middle-income country. Values are
saved as published.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "src" / "data" / "worldSeries.json"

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
    "NY.GDP.MKTP.KD.ZG": ("GDP growth", "% y/y, constant prices", "economy"),
    "FP.CPI.TOTL.ZG": ("CPI inflation", "% y/y", "economy"),
    "NV.IND.MANF.ZS": ("Manufacturing share of GDP", "% of GDP", "economy"),
    "GC.TAX.TOTL.GD.ZS": ("Tax revenue", "% of GDP", "economy"),
    "SL.UEM.TOTL.ZS": ("Unemployment rate (ILO modeled)", "% of labour force", "economy"),
    "SH.XPD.GHED.GD.ZS": ("Government health expenditure", "% of GDP", "social"),
    "SE.XPD.TOTL.GD.ZS": ("Government education expenditure", "% of GDP", "social"),
    "EN.ATM.PM25.MC.M3": ("PM2.5 exposure", "micrograms per cubic metre", "environment"),
    "EG.ELC.RNEW.ZS": ("Renewable electricity output share", "% of generation", "environment"),
    "GOV_WGI_CC.SC": ("Control of corruption", "governance score (0–100)", "governance"),
    "GOV_WGI_GE.SC": ("Government effectiveness", "governance score (0–100)", "governance"),
    "GOV_WGI_PV.SC": ("Political stability", "governance score (0–100)", "governance"),
    "GOV_WGI_RL.SC": ("Rule of law", "governance score (0–100)", "governance"),
    "GOV_WGI_RQ.SC": ("Regulatory quality", "governance score (0–100)", "governance"),
    "GOV_WGI_VA.SC": ("Voice and accountability", "governance score (0–100)", "governance"),

    # Not added: SI.POV.GINI mixes income and consumption surveys, SE.PRM.CMPT.ZS
    # lacks one peer, and SE.COM.DURS records a law rather than an outcome.
    "SP.DYN.LE00.IN": ("Life expectancy at birth", "years", "social"),
    "SP.DYN.IMRT.IN": ("Infant mortality", "per 1,000 live births", "social"),
    "SH.DYN.MORT": ("Under-five mortality", "per 1,000 live births", "social"),
    "SH.STA.MMRT": ("Maternal mortality", "per 100,000 live births", "social"),
    "SH.XPD.OOPC.CH.ZS": ("Out-of-pocket health spending", "% of health spending", "social"),
    "SH.STA.STNT.ZS": ("Child stunting", "% of children under five", "social"),
    "SE.ADT.LITR.ZS": ("Adult literacy", "% of people aged 15+", "social"),
    "SE.SEC.ENRR": ("Secondary school enrolment", "% gross", "social"),
    "SE.TER.ENRR": ("College and university enrolment", "% gross", "social"),
    "SP.DYN.TFRT.IN": ("Fertility rate", "births per woman", "social"),
    "SH.TBS.INCD": ("New tuberculosis cases", "per 100,000 people", "social"),
    "SH.IMM.IDPT": ("Children vaccinated with DPT", "% of children aged 12-23 months", "social"),
    "SH.ANM.ALLW.ZS": ("Anaemia among women", "% of women aged 15-49", "social"),
    "SN.ITK.DEFC.ZS": ("Undernourishment", "% of population", "social"),
    "SP.POP.TOTL": ("Population", "people", "social"),

    "NY.GDP.PCAP.KD": ("Output per person", "constant 2015 US$", "economy"),
    "NE.GDI.TOTL.ZS": ("Investment", "% of GDP", "economy"),
    "NE.EXP.GNFS.ZS": ("Exports", "% of GDP", "economy"),
    "SL.TLF.CACT.FE.ZS": ("Female labour-force participation", "% of women aged 15+", "economy"),
    "IT.NET.USER.ZS": ("People using the internet", "% of population", "economy"),
    "AG.YLD.CREL.KG": ("Cereal yield", "kg per hectare", "economy"),
    "GB.XPD.RSDV.GD.ZS": ("Research and development spending", "% of GDP", "economy"),
    "BX.TRF.PWKR.DT.GD.ZS": ("Money sent home from abroad", "% of GDP", "economy"),
    "BX.KLT.DINV.WD.GD.ZS": ("Foreign direct investment", "% of GDP", "economy"),
    "SL.AGR.EMPL.ZS": ("Employment in agriculture (ILO modeled)", "% of employment", "economy"),

    "EN.GHG.CO2.PC.CE.AR5": ("Carbon dioxide per person", "tonnes a year", "environment"),
    "EG.USE.PCAP.KG.OE": ("Energy use per person", "kg of oil equivalent", "environment"),
    "EG.USE.ELEC.KH.PC": ("Electricity use per person", "kWh a year", "environment"),
    "EG.ELC.LOSS.ZS": ("Electricity lost in supply", "% of output", "environment"),
    "AG.LND.FRST.ZS": ("Forest area", "% of land area", "environment"),

    "EG.ELC.ACCS.ZS": ("Access to electricity", "% of population", "living"),
    "SH.H2O.BASW.ZS": ("Basic drinking water", "% of population", "living"),
    "SH.STA.BASS.ZS": ("Basic sanitation", "% of population", "living"),
    "EG.CFT.ACCS.ZS": ("Clean fuels for cooking", "% of population", "living"),
    "FX.OWN.TOTL.ZS": ("Adults with a bank or mobile-money account", "% of people aged 15+", "living"),
    "SP.URB.TOTL.IN.ZS": ("People living in towns and cities", "% of population", "living"),

    "SG.GEN.PARL.ZS": ("Women in the national parliament", "% of seats", "governance"),
    "VC.IHR.PSRC.P5": ("Homicides", "per 100,000 people", "governance"),
}

WEO = {
    "GGXWDG_NGDP": ("General government gross debt", "% of GDP", "economy"),
    "GGXCNL_NGDP": ("General government net lending/borrowing", "% of GDP", "economy"),
    "BCA_NGDPD": ("Current account balance", "% of GDP", "economy"),
    # `rev` comes from a different IMF database. See IMF_DATASETS.
    "NGDP_RPCH": ("Real GDP growth", "% a year", "economy"),
    "PCPIPCH": ("CPI inflation, period average", "% a year", "economy"),
    "LUR": ("Unemployment rate (national definition)", "% of labour force", "economy"),
    "rev": ("General government revenue", "% of GDP", "economy"),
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
    names = dict(PEERS)
    income_of = {}
    keep = []
    for row in rows:
        iso = row["id"]
        name = row["name"]
        income = row.get("incomeLevel", {}).get("id")
        region = row.get("region", {}).get("id")
        if region in ("NA", "", None):
            if iso in ("LMC", "XN"):
                names["XN"] = "Lower-middle-income average"
            continue
        names[iso] = name
        income_of[iso] = INCOME_GROUP.get(income, "other")
        keep.append(iso)
    keep = sorted(set(keep) | {"XN"})
    countries = []
    for iso in keep:
        if iso == "XN":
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
            "income": "lmic" if iso == "XN" else income_of.get(iso, "aggregate"),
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


def release_of(code: str) -> str:
    return "weo" if code in WEO else "wgi" if code.startswith("GOV_WGI_") else "wdi"


def main(releases: set[str]):
    previous = json.loads(OUT.read_text()) if OUT.exists() else {}
    old_metrics = previous.get("metrics", {})
    countries, names, keep = load_countries()
    keep_set = set(keep)
    metrics = {}
    for code, (name, unit, cluster) in WDI.items():
        if release_of(code) not in releases:
            continue
        print("WDI", code)
        series = fetch_wdi(code, keep_set, names)
        # country/all leaves out income groups, so request XN separately.
        encoded = urllib.parse.quote(code, safe=".")
        query = urllib.parse.urlencode({
            # Years without data count towards the page size. If it is too small, the
            # oldest years are dropped without an error.
            "format": "json", "per_page": "20000", "date": DATE_RANGE,
        })
        agg = get_json(
            f"https://api.worldbank.org/v2/country/LMC/indicator/{encoded}?{query}"
        )
        points = []
        for row in (agg[1] or []):
            if row.get("value") is None:
                continue
            points.append([int(row["date"]), round(float(row["value"]), 3)])
        if points:
            series["XN"] = sorted(points)
        metrics[code] = {
            "name": name,
            "unit": unit,
            "cluster": cluster,
            "source": "World Bank WDI / WGI",
            "series_id": f"wdi.{code}",
            "series": series,
            "publisherMeta": wdi_metadata(code),
        }
        time.sleep(0.4)
    # Fetch the publisher's definitions in one call.
    try:
        indicator_meta = get_json(INDICATOR_META).get("indicators", {})
    except Exception as exc:  # noqa: BLE001 - definitions are optional
        print("indicator metadata unavailable, continuing without it:", exc)
        indicator_meta = {}
    for code, (name, unit, cluster) in WEO.items():
        if "weo" not in releases:
            continue
        print("WEO", code)
        series, projection_from = fetch_weo(code, keep_set)
        meta = indicator_meta.get(code, {})
        dataset = meta.get("dataset")
        metrics[code] = {
            "name": name,
            "unit": unit,
            "cluster": cluster,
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
    # Keep the order of the measures, and the ones that were not downloaded.
    metrics = {
        code: metrics.get(code) or old_metrics[code]
        for code in (*WDI, *WEO) if code in metrics or code in old_metrics
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "named_peers": list(PEERS),
        "countries": countries,
        "lmic": previous.get("lmic"),
        "metrics": metrics,
    }, separators=(",", ":")))
    print("wrote", OUT, "countries", len(countries), "metrics", len(metrics))


if __name__ == "__main__":
    main(set(sys.argv[1:]) or {"wdi", "wgi", "weo"})
