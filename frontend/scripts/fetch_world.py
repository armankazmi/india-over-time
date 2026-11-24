"""Pull World Bank WDI/WGI and IMF WEO series for the World page.

Keeps every current lower-middle-income country, the six named peers, India,
and the World Bank lower-middle-income aggregate. Values are copied from the
publishers; nothing is interpolated or averaged here.
"""
from __future__ import annotations

import json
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

    # Added 2026-08-21. Section 4 carried two health-and-school measures and two
    # for air and energy, which is too thin to place India against anyone. Each
    # of these was checked for all seven named peers before being added; every
    # one has data for all seven.
    #
    # Deliberately left out, with reasons, so the next session does not re-add
    # them without reading this: SI.POV.GINI, because the World Bank's Gini is
    # income-based for some countries and consumption-based for others and the
    # two are not comparable across a peer chart; SE.PRM.CMPT.ZS, which has six
    # of the seven peers; and SE.COM.DURS, which is a statute rather than an
    # outcome.
    "SP.DYN.LE00.IN": ("Life expectancy at birth", "years", "social"),
    "SP.DYN.IMRT.IN": ("Infant mortality", "per 1,000 live births", "social"),
    "SH.DYN.MORT": ("Under-five mortality", "per 1,000 live births", "social"),
    "SH.STA.MMRT": ("Maternal mortality", "per 100,000 live births", "social"),
    "SH.XPD.OOPC.CH.ZS": ("Out-of-pocket health spending", "% of health spending", "social"),
    "SH.STA.STNT.ZS": ("Child stunting", "% of children under five", "social"),
    "SE.ADT.LITR.ZS": ("Adult literacy", "% of people aged 15+", "social"),
    "SE.SEC.ENRR": ("Secondary school enrolment", "% gross", "social"),

    "NY.GDP.PCAP.KD": ("Output per person", "constant 2015 US$", "economy"),
    "NE.GDI.TOTL.ZS": ("Investment", "% of GDP", "economy"),
    "NE.EXP.GNFS.ZS": ("Exports", "% of GDP", "economy"),
    "SL.TLF.CACT.FE.ZS": ("Female labour-force participation", "% of women aged 15+", "economy"),
    "IT.NET.USER.ZS": ("People using the internet", "% of population", "economy"),

    "EN.GHG.CO2.PC.CE.AR5": ("Carbon dioxide per person", "tonnes a year", "environment"),
    "EG.USE.PCAP.KG.OE": ("Energy use per person", "kg of oil equivalent", "environment"),

    "EG.ELC.ACCS.ZS": ("Access to electricity", "% of population", "living"),
    "SH.H2O.BASW.ZS": ("Basic drinking water", "% of population", "living"),
    "SH.STA.BASS.ZS": ("Basic sanitation", "% of population", "living"),
    "SP.URB.TOTL.IN.ZS": ("People living in towns and cities", "% of population", "living"),
}

WEO = {
    "GGXWDG_NGDP": ("General government gross debt", "% of GDP", "economy"),
    "GGXCNL_NGDP": ("General government net lending/borrowing", "% of GDP", "economy"),
    "BCA_NGDPD": ("Current account balance", "% of GDP", "economy"),
    # Added 2026-08-21. All four were already catalogued and tidied and had
    # never reached the page. `rev` is deliberately last: the datamapper serves
    # it from a *different* IMF database (see IMF_DATASETS below).
    "NGDP_RPCH": ("Real GDP growth", "% a year", "economy"),
    "PCPIPCH": ("CPI inflation, period average", "% a year", "economy"),
    "LUR": ("Unemployment rate (national definition)", "% of labour force", "economy"),
    "rev": ("General government revenue", "% of GDP", "economy"),
}

# The family label shown on the card. Every code above is fetched from the same
# datamapper endpoint, but they are not all from the same publication: the API's
# own metadata files `rev` under the Public Finances in Modern History Database
# (dataset `FPP`), not the World Economic Outlook. Calling it WEO on the page
# would attribute it to a publication it does not come from, so the label is
# taken from the publisher's `dataset` field rather than assumed.
IMF_DATASETS = {"WEO": "IMF World Economic Outlook"}
INDICATOR_META = "https://www.imf.org/external/datamapper/api/v1/indicators"
WDI_META = "https://api.worldbank.org/v2/indicator/{code}?format=json"


def wdi_metadata(code: str) -> dict:
    """The World Bank's own wording for an indicator, or empty if it has none.

    Section 4 renders a definition on every card. A metric added without one
    is a visibly thinner card than its neighbours, and writing the definition
    here would put this project's words where the publisher's belong. The
    governance indicators return blank notes, which is why every field is
    guarded rather than assumed present.
    """
    try:
        payload = get_json(WDI_META.format(code=urllib.parse.quote(code, safe=".")))
    except Exception as exc:  # noqa: BLE001 — metadata is additive, values are not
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

# Ask for everything and take what comes, rather than encoding a belief about
# where each publisher's record starts. The World Bank returns nothing before
# 1960 for any indicator here — checked, not assumed — and the IMF's revenue
# series reaches 1861. Section 4 shows 2000 onward by default and offers the
# full record behind a control, so the file has to carry it.
DATE_RANGE = "1900:2026"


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
        except Exception as exc:  # noqa: BLE001 — retry then raise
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
    """Series by country, and the first year that is a projection rather than an
    outturn.

    The datamapper does not flag projections, so the first projected year is
    inferred as next calendar year — but only for a series that actually
    reaches it. `rev` comes from a historical database that stops at 2024, and
    inferring from today's date alone labelled it as carrying projections from
    2027: a claim about eight years the series does not contain. The value is
    read from the data, and is null where there is nothing to project.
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
    first_projection = date.today().year + 1
    return series, (first_projection if last_year >= first_projection else None)


def main():
    countries, names, keep = load_countries()
    keep_set = set(keep)
    metrics = {}
    for code, (name, unit, cluster) in WDI.items():
        print("WDI", code)
        series = fetch_wdi(code, keep_set, names)
        # country/all omits income aggregates; LMC is filed as XN.
        encoded = urllib.parse.quote(code, safe=".")
        query = urllib.parse.urlencode({
            # Not 100: the API returns one row per year in range, nulls
            # included, so a widened range pushes the oldest years off the
            # first page and they disappear without an error.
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
    # One call for every indicator's published metadata, so a definition on the
    # page is the publisher's own words rather than something written here.
    try:
        indicator_meta = get_json(INDICATOR_META).get("indicators", {})
    except Exception as exc:  # noqa: BLE001 — metadata is additive, values are not
        print("indicator metadata unavailable, continuing without it:", exc)
        indicator_meta = {}
    for code, (name, unit, cluster) in WEO.items():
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
    previous = json.loads(OUT.read_text()) if OUT.exists() else {}
    old_metrics = previous.get("metrics", {})
    for code, metric in metrics.items():
        prior = old_metrics.get(code, {})
        # Held text wins, so an existing card's wording does not churn on every
        # refresh. Where nothing is held — a metric being added for the first
        # time — the publisher's own metadata fills the gap instead of the card
        # rendering without a definition.
        published = metric.pop("publisherMeta", {}) or {}
        for key in ("officialName", "definition", "compiledBy", "dataset", "scaleNote", "unitNote"):
            if prior.get(key) and not metric.get(key):
                metric[key] = prior[key]
            elif not metric.get(key) and published.get(key):
                metric[key] = published[key]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "fetched": date.today().isoformat(),
        "named_peers": list(PEERS),
        "countries": countries,
        "lmic": previous.get("lmic"),
        "metrics": metrics,
    }, separators=(",", ":")))
    print("wrote", OUT, "countries", len(countries), "metrics", len(metrics))


if __name__ == "__main__":
    main()
